"""R1-keyed robustness: descriptive ceiling and independent-data counts (2026-11-30). DESCRIPTIVE ONLY: read-only, no
test, no decision, no registration; ordered by the project lead after the exploratory analysis (43797bf).

H1  Ceiling at the level of fully correct runs (an estimate for the present distribution of runs only), on the 160
    depth-1 runs of version 26 (cb-full-d1): assume that every fixable run (errors-only answer of 822da80 differs from
    gold) gets an errors-only answer equal to gold. Added fully correct runs (score 1.0) among the fixable runs not
    already fully correct (n - c): (i) r x (n - c), with r = observed share of fully correct runs among the runs whose
    errors-only answer equals gold (version 26; S1's share printed next to it); (ii) upper bound n - c. Split: comparison
    only (17 fixable runs), count_one only (15), both (32). In points over 160 runs; compared with the task-level MDE of
    13.0 points (results/power-mde-16k.md, 40 tasks x 4 seeds). A root using K/C would also change runs that make no
    sub-call, so this is not a tight upper bound.
H2  Independent data with the S1 label set (trec_coarse, Qwen3-4B, depth 1, library prompt) at 131,072 tokens: Step
    A-131K (versions 11-12) and read budget x depth (versions 19-21, 2,000-character cut; its 20,000-character reference
    runs counted apart). Per source: depth-1 runs, runs with a single-question sub-call with gold (detection as
    tools/label_check_analysis.qb_tasks; replies equal to the depth-1 limit text of tools/rba_build.py skipped and
    counted), distinct (window, question) units with gold, units shared with S1's 747, rule-resolved tasks (gold
    reproduced), runs whose errors-only answer differs from gold (comparison, count_one, other), and the cost of an
    R1-keyed replay in 4 batchings (as exploratory A: 4 x ceil(N / 10) batches x 5 seeds) from rk version 1's measured
    times. Units shared between the two sources are counted.
Prints aggregates only; the output is scanned for label names and questions (a hit stops the script).

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/rk_ceiling_data.py --shards '../../../rlm-cache/shards19/data/*.parquet'
"""
import argparse, glob, importlib.machinery, importlib.util, json, math, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
V26 = "outputs/cb2/cb2/results.jsonl"
S1_FILE = "outputs/stepA/results.jsonl"
SOURCES = {"Step A-131K (versions 11-12)": ["outputs/stepA131k/results.jsonl", "outputs/stepA131k_rerun/results.jsonl"],
           "read budget x depth (versions 19-21)": ["outputs/rb_s1/rb/results.jsonl", "outputs/rba_s1/rb/results.jsonl",
                                                    "outputs/rba_s2/rb/results.jsonl"]}
DEPTH1_LIMIT_TEXT = "Error: depth-1 time limit reached; this sub-call was not sent."  # tools/rba_build.py
RK_TIMINGS = "outputs/labelcheck/rk/timings.json"
RK_ENV = "outputs/labelcheck/rk/env.json"
MDE_POINTS = 13.0  # results/power-mde-16k.md, D1 at 40 tasks x 4 seeds
COMPARISON = ("compare_two", "argmax", "argmin")
STATUS = ("DESCRIPTIVE ONLY (read-only; no test, no decision); H1 is an estimate for the present distribution of runs "
          "only; labels never printed.")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def group(kind):
    return "comparison" if kind in COMPARISON else "count_one" if kind == "count_one" else "other"


def read_d1(files):
    """Depth-1 library-prompt runs that were executed, unique by run id."""
    runs, seen = [], set()
    for f in files:
        for line in open(os.path.join(ROOT, f)):
            d = json.loads(line)
            if d.get("depth") != 1 or d.get("arm") != "lib" or d.get("status") in (None, "", "skipped_budget"):
                continue
            if d["run_id"] in seen:
                raise Fail("duplicate run id")
            seen.add(d["run_id"])
            runs.append({"task": str(d["task_id"]), "seed": str(d["seed"]), "run_id": d["run_id"],
                         "trunc": d.get("trunc_limit"), "ctx": d.get("context_len_tokens"), "score": d.get("score"),
                         "traj": os.path.join(ROOT, os.path.dirname(f), "trajectories", d["run_id"])})
    return runs


def h1(a, B, lca, out):
    sra, sa = B["sra"], B["sa"]
    inp, prep = B["sf"][0], B["sf"][6]
    L = inp["labels"]
    runs1, tasks1, rows, tables = inp["s1"]
    runs4 = sra.read_runs([V26])
    if {(r["task"], r["seed"]) for r in runs4} != {(r["task"], r["seed"]) for r in runs1}:
        raise Fail("version 26: (task, seed) pairs differ from S1")
    tq = {"S1": lca.qb_tasks(inp, a.shards, prep, sra, sa),
          "v26": lca.qb_tasks({"labels": L, "s1": (runs4, tasks1, rows, tables)}, a.shards, prep, sra, sa)}
    score = {}
    for S, f in (("S1", S1_FILE), ("v26", V26)):
        for line in open(os.path.join(ROOT, f)):
            d = json.loads(line)
            if d.get("depth") == 1 and d.get("arm") == "lib":
                score[(S, f"{d['task_id']}|{d['seed']}")] = d.get("score")
    res = {}
    for S in tq:
        c = Counter()
        for kind, rule, gl, g_ans, runs, uid in tq[S]:
            for key, pr in runs:
                if not pr:
                    continue
                full = score[(S, key)] == 1.0
                eo = lca.errors_only_answer(sra, rule, gl, pr, g_ans)
                g = group(kind)
                c["runs"] += 1
                c["eo_gold"] += eo
                c["eo_gold_full"] += eo and full
                c[f"fix_{g}"] += not eo
                c[f"fix_{g}_full"] += (not eo) and full
        res[S] = c
    d1_26 = [json.loads(l) for l in open(os.path.join(ROOT, V26))]
    d1_26 = [d for d in d1_26 if d.get("depth") == 1 and d.get("arm") == "lib"]
    n_all = len(d1_26)
    full_all = sum(d.get("score") == 1.0 for d in d1_26)
    no_sub = sum(not (d.get("subcalls_completed") or 0) for d in d1_26)
    c = res["v26"]
    r = c["eo_gold_full"] / c["eo_gold"]
    r1 = res["S1"]["eo_gold_full"] / res["S1"]["eo_gold"]
    out += ["## H1: ceiling at the level of fully correct runs (estimate for the present distribution of runs only)",
            f"version 26 depth-1 runs {n_all}; fully correct {full_all} ({100 * full_all / n_all:.1f}%); runs without a "
            f"completed sub-call {no_sub}; runs with a single-question sub-call in rule-resolved tasks {c['runs']}",
            f"share fully correct among runs whose errors-only answer equals gold: version 26 {c['eo_gold_full']} / "
            f"{c['eo_gold']} = {r:.3f}; S1 {res['S1']['eo_gold_full']} / {res['S1']['eo_gold']} = {r1:.3f}"]
    for name, gs in (("comparison only", ("comparison",)), ("count_one only", ("count_one",)),
                     ("both", ("comparison", "count_one"))):
        n = sum(c[f"fix_{g}"] for g in gs)
        cf = sum(c[f"fix_{g}_full"] for g in gs)
        add_i, add_i1, add_ii = r * (n - cf), r1 * (n - cf), n - cf
        out.append(f"{name}: fixable {n}, of which already fully correct {cf}; added fully correct runs (i) r x {n - cf} "
                   f"= {add_i:.2f} ({100 * add_i / n_all:.2f} points; with S1's share {add_i1:.2f}, "
                   f"{100 * add_i1 / n_all:.2f} points); (ii) upper bound {add_ii} ({100 * add_ii / n_all:.2f} points); "
                   f"task-level MDE {MDE_POINTS} points")
    out.append("note: a root using K/C would also change runs that make no sub-call, so this is not a tight upper bound")
    out.append("")


def h2(a, B, lca, out):
    import pyarrow.parquet as pq
    sra, sa = B["sra"], B["sa"]
    inp, prep = B["sf"][0], B["sf"][6]
    L, U = inp["labels"], inp["units"]
    s1_q = {q for T in inp["s1"][3].values() for q in T.questions}  # every question of S1's windows
    s1_747 = {U[u][1] for u in U}  # the question texts of S1's 747 units
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    paths = sorted(glob.glob(a.shards))
    tm = {x["stage"]: x for x in json.load(open(os.path.join(ROOT, RK_TIMINGS)))}
    env = json.load(open(os.path.join(ROOT, RK_ENV)))
    p_secs = sum(tm[f"p{i}_requests:qwen3-4b-instruct-2507"]["secs"] for i in (1, 2, 3))
    per_req = p_secs / 1125
    fixed = tm["p1_requests:qwen3-4b-instruct-2507"]["start"] + (env["total_secs"] - (
        tm["s2_requests:qwen3-4b-instruct-2507"]["start"] + tm["s2_requests:qwen3-4b-instruct-2507"]["secs"]))
    out += ["## H2: independent data with the S1 label set at 131,072 tokens",
            f"cost basis (rk version 1): R1-keyed P1-P3 {p_secs:.1f} s for 1,125 requests = {per_req:.4f} s per request; "
            f"fixed part (start before P1 + end) {fixed:.1f} s"]
    units_of = {}
    for S, files in SOURCES.items():
        runs = read_d1(files)
        tasks = sorted({x["task"] for x in runs})
        rows, where = {}, {}
        for p in paths:
            for x in pq.read_table(p, columns=["id", "dataset", "context_window_id", "context_window_text",
                                               "context_window_text_with_labels", "question", "task", "answer_type",
                                               "answer"], filters=[("id", "in", [int(t.split("_")[1]) for t in tasks])]
                                   ).to_pylist():
                rows[f"oolong_{x['id']}"] = x
                where[f"oolong_{x['id']}"] = p
        if set(rows) != set(tasks) or {x["dataset"] for x in rows.values()} != {"trec_coarse"}:
            raise Fail(f"{S}: tasks not found once in the shards or not trec_coarse")
        for p in set(where.values()):
            if sorted(l.lower() for l in r.oracle_label_set(p, "trec_coarse")) != L:
                raise Fail(f"{S}: label set differs from S1's")
        tables = {t: r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"])
                  for t in tasks}
        windows = {rows[t]["context_window_id"] for t in tasks}
        for cfg in sorted({x["trunc"] for x in runs}):
            rs = [x for x in runs if x["trunc"] == cfg]
            per_run, n_calls, n_limit, units = {}, 0, 0, set()
            for run_ in rs:
                t = run_["task"]
                T, wk = tables[t], rows[t]["context_window_id"]
                pr = {}
                for it in sa.cov.traj_lines(run_["traj"])[1:]:
                    for cb in it.get("code_blocks") or []:
                        for c in (cb.get("result") or {}).get("rlm_calls") or []:
                            h = T.hits(T.prompt_text(c.get("prompt")))
                            if len(h) != 1 or T.gold.get(T.questions[h[0]]) is None:
                                continue
                            resp = c.get("response") if isinstance(c.get("response"), str) else ""
                            if resp == DEPTH1_LIMIT_TEXT:
                                n_limit += 1
                                continue
                            q = T.questions[h[0]]
                            n_calls += 1
                            units.add(prep.unit_id(wk, q))
                            lb = sa.parse_label(resp.lower(), L)
                            if q not in pr or (pr[q] is None and lb is not None):
                                pr[q] = lb
                per_run[run_["run_id"]] = (t, pr)
            units_of[(S, cfg)] = units
            kinds, c, rr_units, n_rr, n_gold_fail = Counter(), Counter(), set(), 0, 0
            for t in tasks:
                x = rows[t]
                rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
                if rule["kind"] in ("excluded", "label_independent"):
                    continue
                gl = [(d, u, q, lb.lower()) for d, u, q, lb in sra.parse_lines(x["context_window_text_with_labels"], True)]
                g_ans = sra.answer_of(rule, [(u, lb) for d, u, q, lb in gl if sra.in_scope(rule, d, u)])
                if g_ans is None or g_ans != sra.norm_answer(x["answer"]):
                    n_gold_fail += 1
                    continue
                n_rr += 1
                for rid, (tt, pr) in per_run.items():
                    if tt != t or not pr:
                        continue
                    eo = lca.errors_only_answer(sra, rule, gl, pr, g_ans)
                    g = group(rule["kind"])
                    c["runs"] += 1
                    c[f"runs_{g}"] += 1
                    c[f"fix_{g}"] += not eo
                    kinds[rule["kind"]] += 1
                    rr_units |= {prep.unit_id(rows[t]["context_window_id"], q) for q in pr}
            fix = c["fix_comparison"] + c["fix_count_one"] + c["fix_other"]
            n_b = math.ceil(len(rr_units) / 10)
            req = 4 * n_b * 5
            secs = fixed + req * per_req
            with_sq = sum(bool(pr) for _, pr in per_run.values())
            out.append(
                f"{S}, cut {cfg} characters: depth-1 runs {len(rs)} (tasks {len({x['task'] for x in rs})}, windows "
                f"{len({rows[x['task']]['context_window_id'] for x in rs})} of {len(windows)}); runs with a single-question "
                f"sub-call with gold {with_sq}; such sub-calls {n_calls} (depth-1 limit replies skipped {n_limit}); "
                f"distinct units {len(units)}, shared with S1's 747 {len(units & set(U))}; distinct question texts asked "
                f"{len({q for _, pr in per_run.values() for q in pr})}, of which equal to a question text of S1's 747 units "
                f"{len({q for _, pr in per_run.values() for q in pr} & s1_747)} (of S1's {len(s1_747)} distinct texts; any "
                f"question of S1's windows {len({q for _, pr in per_run.values() for q in pr} & s1_q)} of {len(s1_q)})")
            out.append(
                f"{S}, cut {cfg}: rule-resolved tasks {n_rr} (gold not reproduced {n_gold_fail}); runs with single-question "
                f"sub-calls in them {c['runs']} (comparison {c['runs_comparison']}, count_one {c['runs_count_one']}, other "
                f"{c['runs_other']}; by type {dict(sorted(kinds.items()))}); fixable {fix} (comparison {c['fix_comparison']}, "
                f"count_one {c['fix_count_one']}, other {c['fix_other']}); units asked in these runs {len(rr_units)}; "
                f"R1-keyed replay in 4 batchings: {n_b} batches x 4 x 5 seeds = {req} requests, about {secs:.0f} s = "
                f"{secs / 3600:.2f} GPU-h")
    keys = list(units_of)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            out.append(f"units shared between {keys[i][0]} cut {keys[i][1]} and {keys[j][0]} cut {keys[j][1]}: "
                       f"{len(units_of[keys[i]] & units_of[keys[j]])}")
    return out


def run(a):
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
    B = rkp.build_all(a.shards)
    out = [STATUS, ""]
    h1(a, B, lca, out)
    h2(a, B, lca, out)
    text = "\n".join(out)
    inp = B["sf"][0]
    hits = B["sra"].output_scan(text, set(inp["labels"]), {q for T in inp["s1"][3].values() for q in T.questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    a = ap.parse_args(argv)
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
