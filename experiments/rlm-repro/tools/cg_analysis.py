"""Registered analysis of "Coverage gate" (docs/coverage-gate.md). Offline: no model call, no network. Prints and writes
aggregates only (counts, shares, points, p-values; task codes); no context, question, label name, answer, prompt or code.

Arms: B1 = the stored d1 runs (library prompt; S1: versions 27/28 arm "lib", outputs/kb/kb and outputs/kb2/kb2; CodeQA:
the CodeQA d1 kernels k1/k2), B2 = the paper's prompt 1d adapted (tools/cg_prompt.py), CF = B2 + the coverage gate.
Order of the run (any failure: exit 2, nothing after it is computed):
  1. pins (PINS) of the reused tools; JSON check of every results line;
  2. reproduction (before any test): B1 S1 official partial-credit mean = 40.330 and fully correct = 38.125 (61 of
     160), B1 CodeQA accuracy = 35.53 (27 of 76, official reading); else STOP (exit 2);
  3. completeness: every arm has a row with a status other than skipped_budget for each of its runs (160 S1, 76 CodeQA);
     else INCOMPLETE (exit 0, no test, no decision; the missing runs go to a continuation kernel, docs/coverage-gate.md);
  4. T1 = CF - B2 and T2 = B2 - B1 on S1 (primary scale, revision of 2026-12-14: the official OOLONG score with partial
     credit, oolong_synth_score as stored in the rows): per task D = sum over the 4 seeds of the score, difference;
     exact two-sided paired sign-flip over all 2^n sign vectors of the nonzero D (exact_p_cont: rational arithmetic on
     the stored values, counted by meet-in-the-middle; equal to tools/stepa_analysis.exact_p on integer D), unit = task
     (40); Holm over {T1, T2} at 0.05;
  5. DECISION GO iff (c1) T1 rejected under Holm, (c2) T1's mean difference > 0, (c3) CodeQA accuracy CF - B2 >= -5
     points; else STOP;
  6. descriptive (no test): fully correct share (secondary measure; d1 = 38.125) per arm, and T1 / T2 on it with
     tools/stepa_analysis.exact_p (no Holm, no decision); per question type (official and fully correct); gate records (prompts, coverage before /
     after, answer changed); stage diagnosis with the existing tools, definitions unchanged (S1: stage_diagnosis +
     stage_followup1 per run: levels W0-W3, line coverage, H flags, no sub-call; CodeQA: cqd1_analysis.diag_run);
     cost per arm; CodeQA CF - B2 and B2 - B1 with a paired task bootstrap CI (B = 10,000, seed 20261214);
  7. sensitivity (no data): minimum number of tasks up for p1 <= 0.025 and <= 0.05 at 40 tasks (tools/def_sensitivity's
     method: k tasks in one direction -> p = 2 / 2^k; k up and m down with equal magnitudes by enumeration, m = 0..5).
     The table assumes equal magnitudes; with a continuous score p also depends on each task's magnitude.
Guard: while RUN is False the script exits 3 before reading any file, except --reproduce-only, --cost-only and
--sensitivity-only, which read only B1 data (already analysed) or nothing. The run file differs from the registered file
only in the line `RUN = False` -> `RUN = True`.
Usage (from experiments/rlm-repro/; the full run once, after the approval and all four kernels):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cg_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --data ../../../analysis-raw/longbench-v2/data.json --cqd1 ../../../analysis-raw/codeqa-d1/k1 ../../../analysis-raw/codeqa-d1/k2 \\
      --b2-oolong <dir> --cf-oolong <dir> --b2-codeqa <dir> --cf-codeqa <dir> --out outputs/cg_analysis.json
  ... --reproduce-only | --cost-only | --sensitivity-only (no --out needed; prints)
"""
import argparse, bisect, collections, glob, hashlib, importlib.machinery, importlib.util, itertools, json, math, os, random, statistics, sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = False
PINS = {
    "stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "cqd1_analysis.py": "aba05de1301b32a548139815f93b4e5d64910aa804dc22667595042ff3258daa",
    "cqd1_score.py": "ff90ca1df29122b471937f19788ca05f7873558840bec88c4ed2c48b105f02ee",
    "stage_followup1.py": "4c79c70a5770f9422351f6644254e4aecd40fd895e6bec71fba7425f060ea8ef",
    "subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
}
SEEDS = (1, 2, 3, 4)
ALPHA = 0.05
CQ_MARGIN = -5.0  # points; c3
B1_S1 = {"official_mean": 40.330, "fc_points": 38.125, "fc_runs": 61}  # primary: official mean; secondary: fully correct
B1_CQ = {"acc_points": 35.53, "correct": 27, "runs": 76}
B1_S1_FILES = ["outputs/kb/kb/results.jsonl", "outputs/kb2/kb2/results.jsonl"]
N_S1, N_CQ = 40, 19
BOOT_B, BOOT_SEED = 10000, 20261214
SETUP_S, GUARD_S, CAP_S = 230.0, 930.0, 39600.0  # kernel start-up (k1/k2 of CodeQA: 230-237 s); 900 s + guard grace


class Fail(Exception):
    pass


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load(name, pin=True):
    path = os.path.join(HERE, name)
    if pin and sha_file(path) != PINS[name]:
        raise Fail(f"{name} differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader(name[:-3], path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name[:-3], loader))
    loader.exec_module(m)
    return m


def jsonl(path):
    out = []
    for k, l in enumerate(open(path)):
        if not l.strip():
            continue
        try:
            out.append(json.loads(l))
        except ValueError:
            raise Fail(f"{os.path.basename(path)}: line {k + 1} is not JSON")
    return out


# ------------------------------------------------------------------ rows
def oolong_rows(paths, arm):
    """{(task_id, seed): row} of one arm at depth 1 (B1: arm "lib", run ids without suffix; B2 / CF: suffix _<arm>)."""
    suffix = "" if arm == "lib" else f"_{arm}"
    rows = {}
    for p in paths:
        for r in jsonl(p):
            if r.get("depth") != 1 or r.get("arm") != arm or r.get("status") in (None, "", "skipped_budget"):
                continue
            k = (str(r["task_id"]), int(r["seed"]))
            if r["run_id"] != f"{r['task_id']}_d1_L20000_s{r['seed']}{suffix}":
                raise Fail("a run id does not match its arm")
            rows.setdefault(k, r)
    return rows


def codeqa_rows(paths, arm):
    """{run_id: row}; B1 rows have no suffix (arm "lib"), B2 / CF rows the suffix _<arm>."""
    rows = {}
    for p in paths:
        for r in jsonl(p):
            if r.get("arm") != arm or r.get("status") in (None, "", "skipped_budget"):
                continue
            rows.setdefault(r["run_id"], r)
    return rows


def fc(r):
    return r is not None and r.get("score") == 1.0


def s1_tasks(rows):
    return sorted({t for t, _ in rows})


def complete_s1(rows, tasks):
    return all((t, s) in rows for t in tasks for s in SEEDS)


def fc_points(rows, tasks):
    return 100 * sum(fc(rows.get((t, s))) for t in tasks for s in SEEDS) / (len(SEEDS) * len(tasks))


def official_mean(rows, tasks):
    return 100 * sum((rows[(t, s)].get("score") or 0.0) for t in tasks for s in SEEDS) / (len(SEEDS) * len(tasks))


def cq_scores(rows, tasks, gold, sc, suffix):
    """{task id: [score per seed]} with the official reading (LongBench-v2's extract_answer); a missing or failed run
    scores 0 (as tools/cqd1_analysis)."""
    out = {}
    for t in tasks:
        v = []
        for s in SEEDS:
            r = rows.get(f"codeqa_{t}_d1_L20000_s{s}{suffix}")
            ok = r is not None and r.get("status") in ("ok", "timeout")
            v.append(sc.score(sc.official(r.get("response")), gold[t]) if ok else 0)
        out[t] = v
    return out


def cq_acc(scores):
    n = sum(len(v) for v in scores.values())
    return 100 * sum(sum(v) for v in scores.values()) / n


# ------------------------------------------------------------------ tests and rule
def official(r):
    """The run's official OOLONG score (partial credit) as an exact rational of the stored value; missing = 0."""
    return Fraction(r.get("score") or 0.0) if r is not None else Fraction(0)


def exact_p_cont(D):
    """Exact two-sided paired sign-flip p for any real D: share of the 2^n sign vectors of the nonzero |D| with
    |sum| >= |sum(D)|. Rational arithmetic (scaled to integers), counted by meet-in-the-middle (n <= 40)."""
    F = [abs(Fraction(x)) for x in D if x]
    T = abs(sum((Fraction(x) for x in D), Fraction(0)))
    if not F or T == 0:
        return 1.0
    den = 1
    for f in F + [T]:
        den = math.lcm(den, f.denominator)
    v = [int(f * den) for f in F]
    t = int(T * den)

    def sums(xs):
        out = [0]
        for x in xs:
            out = [y + x for y in out] + [y - x for y in out]
        return out
    SA, SB = sums(v[:len(v) // 2]), sorted(sums(v[len(v) // 2:]))
    nb = len(SB)
    cnt = sum(nb - bisect.bisect_left(SB, t - x) + bisect.bisect_right(SB, -t - x) for x in SA)
    return min(1.0, cnt / 2 ** len(v))


def paired(a, b, tasks, exact_p=None):
    """Primary: b - a per task in the sum over seeds of the official score; exact two-sided sign-flip (exact_p_cont)."""
    D = [sum((official(b.get((t, s))) for s in SEEDS), Fraction(0)) - sum((official(a.get((t, s))) for s in SEEDS), Fraction(0))
         for t in tasks]
    return {"effect_points": float(100 * sum(D, Fraction(0)) / (len(SEEDS) * len(tasks))), "p": exact_p_cont(D),
            "up": sum(x > 0 for x in D), "down": sum(x < 0 for x in D), "tied": sum(x == 0 for x in D), "D": [float(x) for x in D]}


def paired_fc(a, b, tasks, exact_p):
    """Secondary (descriptive): b - a per task in fully correct seeds; tools/stepa_analysis.exact_p."""
    D = [sum(fc(b.get((t, s))) for s in SEEDS) - sum(fc(a.get((t, s))) for s in SEEDS) for t in tasks]
    return {"effect_points": 100 * sum(D) / (len(SEEDS) * len(tasks)), "p": exact_p(D), "up": sum(x > 0 for x in D),
            "down": sum(x < 0 for x in D), "tied": sum(x == 0 for x in D), "D": D}


def holm(ps, alpha=ALPHA):
    """{name: p} -> {name: rejected}; step-down (as tools/label_check_analysis.holm)."""
    order = sorted(ps, key=lambda k: (ps[k], k))
    rej, m = {k: False for k in ps}, len(ps)
    for i, k in enumerate(order):
        if ps[k] <= alpha / (m - i):
            rej[k] = True
        else:
            break
    return rej


def go_rule(p1, effect1, p2, cq_diff):
    """The registered decision; every condition reported separately."""
    rej = holm({"T1": p1, "T2": p2})
    c = {"c1_T1_rejected_holm": rej["T1"], "c2_T1_effect_positive": effect1 > 0,
         "c3_codeqa_cf_minus_b2_ge_minus5": cq_diff >= CQ_MARGIN}
    return {**c, "T2_rejected_holm": rej["T2"], "decision": "GO" if all(c.values()) else "STOP"}


def boot_diff(xa, xb, tasks, b=BOOT_B, seed=BOOT_SEED):
    """Paired task bootstrap of mean(b) - mean(a) in points (percentile 95% CI)."""
    d = [statistics.mean(xb[t]) - statistics.mean(xa[t]) for t in tasks]
    rng, n = random.Random(seed), len(d)
    vals = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n * 100 for _ in range(b))
    return {"diff_points": round(100 * sum(d) / n, 2), "ci": [round(vals[int(0.025 * b)], 2), round(vals[int(0.975 * b) - 1], 2)]}


# ------------------------------------------------------------------ sensitivity (no data)
def brute_p(D):
    D = [x for x in D if x]
    if not D:
        return 1.0
    t = abs(sum(D))
    return sum(abs(sum(s * x for s, x in zip(sg, D))) >= t for sg in itertools.product((1, -1), repeat=len(D))) / 2 ** len(D)


def sensitivity(exact_p, n=N_S1, mmax=5, levels=(0.025, 0.05)):
    """Minimum number of tasks up (all others tied) for p1 <= level: p = 2 / 2^k (checked by exact_p on random
    magnitudes and by enumeration up to k = 12); with m tasks down, equal magnitudes, by enumeration (m = 0..mmax)."""
    rng = random.Random(20261214)
    same = []
    for k in range(1, 13):
        ps = {exact_p([rng.randint(1, 4) for _ in range(k)] + [0] * (n - k)) for _ in range(20)}
        same.append({"k": k, "formula": 2 / 2 ** k, "exact_set": sorted(ps), "brute": brute_p([rng.randint(1, 4) for _ in range(k)])})
    if not all(r["exact_set"] == [r["formula"]] and r["brute"] == r["formula"] for r in same):
        raise Fail("sensitivity: p = 2 / 2^k does not hold")
    down = []
    for m in range(mmax + 1):
        row = {"down": m}
        for lv in levels:
            k = next(k for k in range(1, n - m + 1) if exact_p([1] * k + [-1] * m + [0] * (n - k - m)) <= lv)
            row[f"min_up_p_le_{lv}"] = k
            row[f"p_at_k_{lv}"] = round(brute_p([1] * k + [-1] * m), 6)
        down.append(row)
    return {"tasks": n, "holm": "T1 rejected iff p1 <= 0.025, or p1 <= 0.05 and p2 <= 0.025",
            "note": "equal magnitudes assumed; with the continuous official score p also depends on each task's magnitude",
            "same_direction_min_k": {str(lv): next(r["k"] for r in same if r["formula"] <= lv) for lv in levels},
            "with_tasks_down": down}


# ------------------------------------------------------------------ gate and cost (descriptive)
def gate_stats(rows):
    g = [r.get("coverage_gate") for r in rows]
    have = [x for x in g if x]
    pr = [x for x in have if x["prompts"]]
    before = [c for x in have for c in x["cov_before_prompt"] if c is not None]
    after = [c for x in have for c in x["cov_after_prompt"] if c is not None]
    ch = [c for x in have for c in x["answer_changed_after_prompt"]]
    first = [x["checks"][0].get("cov_any") for x in have if x["checks"] and x["checks"][0].get("cov_any") is not None]
    end = [x["end"]["cov_any"] for x in have if x.get("end")]
    return {"runs": len(rows), "with_record": len(have), "runs_answered": sum(bool(x["checks"]) for x in have),
            "prompts_per_run": dict(collections.Counter(x["prompts"] for x in have)), "runs_prompted": len(pr),
            "actions": dict(collections.Counter(c["action"] for x in have for c in x["checks"])),
            "cov_first_answer_mean": round(statistics.mean(first), 4) if first else None,
            "cov_first_answer_below_threshold": sum(c < 0.90 for c in first),
            "cov_before_prompt_mean": round(statistics.mean(before), 4) if before else None,
            "cov_after_prompt_mean": round(statistics.mean(after), 4) if after else None,
            "cov_after_prompt_ge_threshold": sum(c >= 0.90 for c in after),
            "answer_changed": sum(c is True for c in ch), "answer_same": sum(c is False for c in ch),
            "answer_no_later_check": sum(c is None for c in ch), "cov_end_mean": round(statistics.mean(end), 4) if end else None,
            "gate_errors": sum(x["errors"] for x in have), "gate_secs_total": round(sum(x["secs"] for x in have), 1)}


def toks(us):
    v = [(x.get("total_input_tokens") or 0, x.get("total_output_tokens") or 0)
         for x in ((us or {}).get("model_usage_summaries") or {}).values() if isinstance(x, dict)]
    return (sum(a for a, _ in v), sum(b for _, b in v)) if v else (None, None)


def traj_sub_tokens(row, tdir):
    """(input, output) tokens of the completed sub-calls in the run's trajectory."""
    i = o = 0
    for f in sorted(glob.glob(os.path.join(tdir, str(row["run_id"]), "*.jsonl"))):
        for l in open(f):
            if not l.strip():
                continue
            x = json.loads(l)
            for cb in x.get("code_blocks") or []:
                for c in (cb.get("result") or {}).get("rlm_calls") or []:
                    a, b = toks(c.get("usage_summary"))
                    i, o = i + (a or 0), o + (b or 0)
        break
    return i, o


def cost(rows, tdir=None):
    """Sub-calls, tokens (total from the usage summary; sub-calls from the trajectory; root = total - sub) and time."""
    w = [r.get("wall_secs") or 0.0 for r in rows]
    out = {"runs": len(rows), "subcalls_attempted": sum(r.get("subcalls_attempted") or 0 for r in rows),
           "subcalls_completed": sum(r.get("subcalls_completed") or 0 for r in rows),
           "subcalls_failed": sum(r.get("subcalls_failed") or 0 for r in rows),
           "wall_sum_s": round(sum(w), 1), "wall_mean_s": round(statistics.mean(w), 1) if w else None,
           "wall_median_s": round(statistics.median(w), 1) if w else None, "wall_max_s": max(w) if w else None,
           "timeouts": sum(r.get("status") == "timeout" for r in rows)}
    ti = [toks(r.get("usage")) for r in rows]
    out["tokens_total_in"] = sum(a or 0 for a, _ in ti)
    out["tokens_total_out"] = sum(b or 0 for _, b in ti)
    if tdir is not None:
        sub = [traj_sub_tokens(r, tdir) for r in rows]
        out["tokens_sub_in"], out["tokens_sub_out"] = sum(a for a, _ in sub), sum(b for _, b in sub)
        ri = [(t[0] or 0) - s[0] for t, s in zip(ti, sub)]
        ro = [(t[1] or 0) - s[1] for t, s in zip(ti, sub)]
        out["tokens_root_in"], out["tokens_root_out"] = sum(ri), sum(ro)
        out["root_not_separable_runs"] = sum(a < 0 or b < 0 for a, b in zip(ri, ro))
    return out


def estimate(walls, n=None):
    """GPU-h of one kernel (2 x T4 = 1 GPU-h per hour of kernel time): point = start-up + the B1 runs' time; high =
    start-up + every run at min(2 x its B1 time, 930 s) [Hyp: the gate adds at most about one more pass per prompt];
    upper = start-up + every run at 930 s, bounded by the cap (runs beyond it are skipped)."""
    n = n or len(walls)
    point = SETUP_S + sum(walls)
    high = SETUP_S + sum(min(2 * w, GUARD_S) for w in walls)
    upper = SETUP_S + n * GUARD_S
    return {"runs": n, "point_h": round(point / 3600, 2), "high_h": round(high / 3600, 2),
            "upper_unbounded_h": round(upper / 3600, 2), "upper_h": round(min(upper, CAP_S) / 3600, 2),
            "cap_h": CAP_S / 3600, "runs_fitting_cap_at_930s": int((CAP_S - SETUP_S) // GUARD_S)}


# ------------------------------------------------------------------ B1 and reproduction
def b1_s1(root=os.path.join(HERE, "..")):
    rows = oolong_rows([os.path.join(root, p) for p in B1_S1_FILES], "lib")
    return rows, s1_tasks(rows)


def b1_cq(cqd1_dirs, data_path, sc, cq_tasks):
    data = {x["_id"]: x for x in json.load(open(data_path))}
    gold = {t: data[t]["answer"] for t in cq_tasks}
    rows = codeqa_rows([os.path.join(d, "codeqa_d1", "results.jsonl") for d in cqd1_dirs], "lib")
    return rows, gold


def reproduce(cqd1_dirs, data_path, sc, cq_tasks):
    rows, tasks = b1_s1()
    s1 = {"tasks": len(tasks), "runs": len(rows), "fc_runs": sum(fc(r) for r in rows.values()),
          "fc_points": round(fc_points(rows, tasks), 3), "official_mean": round(official_mean(rows, tasks), 3)}
    cr, gold = b1_cq(cqd1_dirs, data_path, sc, cq_tasks)
    sco = cq_scores(cr, cq_tasks, gold, sc, "")
    cq = {"tasks": len(cq_tasks), "runs": len(cr), "correct": sum(sum(v) for v in sco.values()),
          "acc_points": round(cq_acc(sco), 2)}
    ok = (s1["tasks"] == N_S1 and s1["runs"] == 160 and s1["fc_runs"] == B1_S1["fc_runs"] and s1["fc_points"] == B1_S1["fc_points"]
          and s1["official_mean"] == B1_S1["official_mean"] and cq["runs"] == 76 and cq["correct"] == B1_CQ["correct"]
          and cq["acc_points"] == B1_CQ["acc_points"])
    return {"S1": s1, "CodeQA": cq, "ok": ok}


def cq_task_ids():
    return [t["id"] for t in json.load(open(os.path.join(HERE, "cqd1_tasks.json")))["tasks"]]


# ------------------------------------------------------------------ stage diagnosis (existing tools, unchanged)
def diag_s1(rows, tdir, shards):
    import pyarrow.parquet as pq
    fu = load("stage_followup1.py")
    sd = fu.load_sv().load_sd()
    sra = load("subcall_repeat_analysis.py")
    ids = sorted({int(t.split("_")[1]) for t, _ in rows})
    shard = {}
    for path in sorted(glob.glob(shards)):
        for x in pq.read_table(path, columns=["id", "dataset", "context_window_text_with_labels", "question", "task",
                                              "answer_type", "answer"], filters=[("id", "in", ids)]).to_pylist():
            shard[f"oolong_{x['id']}"] = x
    labels_of = {}
    for x in shard.values():
        labels_of.setdefault(x["dataset"], set()).update(g.lower() for *_, g in sra.parse_lines(x["context_window_text_with_labels"], True) if g)
    recs, cov, not_diag, no_traj, qtype = [], [], 0, 0, {}
    for (t, s), r in sorted(rows.items()):
        x = shard[t]
        labels = sorted(labels_of[x["dataset"]])
        qtype[t] = sra.scope_rule(x["question"], x["task"], x["answer_type"], labels)["kind"]
        task = sd.make_task(x, labels, sra)
        run = sd.load_run(r, tdir)
        if task is None:
            not_diag += 1
        elif run is None:
            no_traj += 1
        else:
            recs.append(fu.per_run(sd, r, task, run))
            cov.append(sd.diagnose(run, task)["coverage"])
    out = fu.summarize(recs)
    out.update({"not_diagnosable": not_diag, "no_trajectory": no_traj,
                "line_coverage_mean": round(statistics.mean(cov), 4) if cov else None})
    text = json.dumps(out)
    hits = sra.output_scan(text, set().union(*labels_of.values()), [x["question"] for x in shard.values()])
    if hits[0] or hits[1]:
        raise Fail("output scan: label names or questions in the S1 diagnosis")
    return out, qtype


def diag_cq(rows, tdir, data_path, suffix, cq_tasks):
    ca = load("cqd1_analysis.py")
    fu, sd, sc = ca.load_all()
    data = {x["_id"]: x for x in json.load(open(data_path))}
    per = []
    for t in cq_tasks:
        for s in SEEDS:
            r = rows.get(f"codeqa_{t}_d1_L20000_s{s}{suffix}")
            if r is None:
                continue
            run = ca.load_traj(r, tdir)
            if run is not None:
                per.append(ca.diag_run(sd, fu, sc, r, run, data[t]["context"]))
    n = len(per) or 1
    return {"runs": len(per), "levels": dict(collections.Counter(x["level"] for x in per)),
            "cov_any_mean": round(sum(x["cov_any"] for x in per) / n, 4), "cov_sub_mean": round(sum(x["cov_sub"] for x in per) / n, 4),
            "never_written": sum(x["never_written"] for x in per), "scan": sum(x["scan"] for x in per),
            "flags": {f: sum(x["flags"][f] for x in per) for f in (per[0]["flags"] if per else {})}}


# ------------------------------------------------------------------ full run
def analyse(a):
    sa = load("stepa_analysis.py")
    sc = load("cqd1_score.py")
    cq_tasks = cq_task_ids()
    rep = reproduce(a.cqd1, a.data, sc, cq_tasks)
    if not rep["ok"]:
        raise Fail("reproduction of B1 failed; no analysis")
    b1, tasks = b1_s1()
    res = lambda d: glob.glob(os.path.join(d, "*", "results.jsonl")) or [os.path.join(d, "results.jsonl")]
    b2 = oolong_rows(res(a.b2_oolong), "B2")
    cf = oolong_rows(res(a.cf_oolong), "CF")
    b1c, gold = b1_cq(a.cqd1, a.data, sc, cq_tasks)
    b2c = codeqa_rows(res(a.b2_codeqa), "B2")
    cfc = codeqa_rows(res(a.cf_codeqa), "CF")
    miss = {"B2_S1": 160 - sum((t, s) in b2 for t in tasks for s in SEEDS),
            "CF_S1": 160 - sum((t, s) in cf for t in tasks for s in SEEDS),
            "B2_CodeQA": 76 - sum(f"codeqa_{t}_d1_L20000_s{s}_B2" in b2c for t in cq_tasks for s in SEEDS),
            "CF_CodeQA": 76 - sum(f"codeqa_{t}_d1_L20000_s{s}_CF" in cfc for t in cq_tasks for s in SEEDS)}
    out = {"reproduction": rep, "missing_runs": miss}
    if any(miss.values()):
        out["result"] = "INCOMPLETE"
        return out
    t1 = paired(b2, cf, tasks)
    t2 = paired(b1, b2, tasks)
    f1, f2 = paired_fc(b2, cf, tasks, sa.exact_p), paired_fc(b1, b2, tasks, sa.exact_p)
    s_b1, s_b2, s_cf = (cq_scores(x, cq_tasks, gold, sc, sfx) for x, sfx in ((b1c, ""), (b2c, "_B2"), (cfc, "_CF")))
    cq = {"acc": {"B1": round(cq_acc(s_b1), 2), "B2": round(cq_acc(s_b2), 2), "CF": round(cq_acc(s_cf), 2)},
          "CF_minus_B2": boot_diff(s_b2, s_cf, cq_tasks), "B2_minus_B1": boot_diff(s_b1, s_b2, cq_tasks)}
    cq_diff = cq_acc(s_cf) - cq_acc(s_b2)
    out["primary_official_mean"] = {arm: round(official_mean(r, tasks), 3) for arm, r in (("B1", b1), ("B2", b2), ("CF", cf))}
    out["secondary_fully_correct"] = {arm: round(fc_points(r, tasks), 3) for arm, r in (("B1", b1), ("B2", b2), ("CF", cf))}
    out["secondary_fc_T1_T2_no_decision"] = {"T1": {k: v for k, v in f1.items() if k != "D"}, "T2": {k: v for k, v in f2.items() if k != "D"}}
    out["T1_CF_minus_B2"] = {k: v for k, v in t1.items() if k != "D"}
    out["T2_B2_minus_B1"] = {k: v for k, v in t2.items() if k != "D"}
    out["codeqa"] = cq
    out["decision"] = go_rule(t1["p"], t1["effect_points"], t2["p"], cq_diff)
    tdir = lambda d: (glob.glob(os.path.join(d, "*", "trajectories")) or [os.path.join(d, "trajectories")])[0]
    out["gate"] = {"B2_S1": gate_stats(list(b2.values())), "CF_S1": gate_stats(list(cf.values())),
                   "B2_CodeQA": gate_stats(list(b2c.values())), "CF_CodeQA": gate_stats(list(cfc.values()))}
    out["cost"] = {"B2_S1": cost(list(b2.values()), tdir(a.b2_oolong)), "CF_S1": cost(list(cf.values()), tdir(a.cf_oolong)),
                   "B2_CodeQA": cost(list(b2c.values()), tdir(a.b2_codeqa)), "CF_CodeQA": cost(list(cfc.values()), tdir(a.cf_codeqa))}
    d_b2, qtype = diag_s1(b2, tdir(a.b2_oolong), a.shards)
    d_cf, _ = diag_s1(cf, tdir(a.cf_oolong), a.shards)
    code = {t: f"S{i + 1:02d}" for i, t in enumerate(tasks)}
    out["by_question_type"] = {k: {f"{arm}_{m}": round(fn(r, [t for t in tasks if qtype[t] == k]), 2) for arm, r in
                                   (("B1", b1), ("B2", b2), ("CF", cf)) for m, fn in (("official", official_mean), ("fc", fc_points))}
                               | {"tasks": sum(qtype[t] == k for t in tasks)} for k in sorted(set(qtype.values()))}
    out["per_task_D"] = {"T1": {code[t]: round(d, 6) for t, d in zip(tasks, t1["D"])},
                         "T2": {code[t]: round(d, 6) for t, d in zip(tasks, t2["D"])}}
    out["diagnosis"] = {"B2_S1": d_b2, "CF_S1": d_cf,
                        "B2_CodeQA": diag_cq(b2c, tdir(a.b2_codeqa), a.data, "_B2", cq_tasks),
                        "CF_CodeQA": diag_cq(cfc, tdir(a.cf_codeqa), a.data, "_CF", cq_tasks)}
    out["sensitivity"] = sensitivity(sa.exact_p)
    out["result"] = out["decision"]["decision"]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", default=None)
    ap.add_argument("--data", default=None)
    ap.add_argument("--cqd1", nargs=2, default=None)
    for k in ("b2-oolong", "cf-oolong", "b2-codeqa", "cf-codeqa"):
        ap.add_argument(f"--{k}", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--reproduce-only", action="store_true")
    ap.add_argument("--cost-only", action="store_true")
    ap.add_argument("--sensitivity-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.sensitivity_only:
            print(json.dumps(sensitivity(load("stepa_analysis.py").exact_p), indent=1))
            return 0
        if a.reproduce_only:
            r = reproduce(a.cqd1, a.data, load("cqd1_score.py"), cq_task_ids())
            print(json.dumps(r, indent=1))
            return 0 if r["ok"] else 2
        if a.cost_only:
            rows, _ = b1_s1()
            cr = codeqa_rows([os.path.join(d, "codeqa_d1", "results.jsonl") for d in a.cqd1], "lib")
            ws = [r.get("wall_secs") or 0.0 for r in rows.values()]
            wc = [r.get("wall_secs") or 0.0 for r in cr.values()]
            print(json.dumps({"S1_B1_runs": cost(list(rows.values())), "CodeQA_B1_runs": cost(list(cr.values())),
                              "kernel_S1": estimate(ws), "kernel_CodeQA": estimate(wc)}, indent=1))
            return 0
        if not RUN:
            print("NOT APPROVED: RUN is False; nothing is read or computed", file=sys.stderr)
            return 3
        if not a.out or os.path.exists(a.out):
            raise Fail("--out missing or exists")
        out = analyse(a)
        text = json.dumps(out, indent=1, sort_keys=True)
        open(a.out, "w").write(text + "\n")
        print(text)
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
