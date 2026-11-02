"""EXPLORATORY "information access" analysis (2026-11-02; after all confirmatory analyses, which stay as reported).
Reads trajectories and results.jsonl of existing runs locally; prints AGGREGATES ONLY (no context lines, questions,
answers, prompts or model text). No pre-registered script is modified or imported.

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/coverage_analysis.py [--workers 8] [--shard131k <validation-00007-of-00009.parquet>]

Arms: 16K = P and L (outputs/v5), P' (outputs/pclean), d1 (outputs/stepA); 131K = P' and L (outputs/h131k +
outputs/h131k_fillin), d1 (outputs/stepA131k + outputs/stepA131k_rerun). First executed copy of a run id; seeds 1-4.

Context lines of a task: the lines of the REPL variable `context` (serialized in the trajectory's `locals`; identical
in every run of a task, checked) that contain "|| Instance:" and are at least 40 characters long after stripping
whitespace; duplicates counted once.
Per run coverage (fraction of the task's context lines):
  a. root: a line counts if its exact text (stripped) occurs as a contiguous substring of what the root model was
     shown: the user messages of the root prompts of all turns (system prompt excluded). These hold the REPL output
     after the library's per-block cut (20,000 characters), so a line cut at the boundary does not count; the output
     of the last turn, which the root never saw, is not included.
  b. sub-call (depth 1 only): the exact line text occurs in the prompt of at least one completed sub-call (the
     `rlm_calls` of the trajectory, which hold completed calls only; checked against `subcalls_completed`).
  c. total: union of a and b (= a at depth 0).
Matching is exact-substring, anchored at "|| Instance:" for speed (equivalent to a plain substring search, checked
with --validate on sample runs). A secondary, looser measure counts a line when its instance text alone (the part
after "|| Instance:", stripped, >= 20 characters) occurs, e.g. inside a per-question sub-call prompt.
Statistics (EXPLORATORY): per arm mean / median coverage; fully-correct rate by coverage bins (quartile thresholds
of the arm's own values, ties kept together); within-arm association and arm comparisons at matched coverage with
conditional logistic regression (task = stratum, exact conditional likelihood, Newton-Raphson, Wald 95% CI);
coverage enters per 1 percentage point (root coverage is mostly below 5%). Pooled-quartile bins for the arm comparisons.
"""
import argparse, hashlib, itertools, json, math, os, statistics, sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "outputs")
SEEDS = ("1", "2", "3", "4")
MARKER = "|| Instance:"
MIN_LINE, MIN_INST = 40, 20
ARMS = [  # (length, label, results folders, depth, arm field)
    ("16K", "P", ["v5"], "0", "P"), ("16K", "P'", ["pclean"], "0", "Pc"), ("16K", "L", ["v5"], "0", "L"),
    ("16K", "d1", ["stepA"], "1", "lib"),
    ("131K", "P'", ["h131k", "h131k_fillin"], "0", "Pc"), ("131K", "L", ["h131k", "h131k_fillin"], "0", "L"),
    ("131K", "d1", ["stepA131k", "stepA131k_rerun"], "1", "lib"),
]
CTX = {}  # task id -> (context lines, instance texts, sha256 of the context); filled before the worker pool forks


def runs_of(folders, depth, arm):
    out = {}
    for f in folders:
        for line in open(os.path.join(OUT, f, "results.jsonl")):
            d = json.loads(line)
            k = (str(d["task_id"]), str(d["seed"]))
            if str(d.get("depth")) != depth or d.get("arm") != arm or k[1] not in SEEDS or k in out:
                continue
            if d.get("status") in (None, "", "skipped_budget"):
                continue
            out[k] = {"run_id": d["run_id"], "correct": d.get("score") == 1.0, "completed": d.get("subcalls_completed") or 0,
                      "traj": os.path.join(OUT, f, "trajectories", d["run_id"])}
    return out


def traj_lines(path):
    """Parsed JSON lines of the run's trajectory; lines that are not JSON are skipped (two downloaded files hold an
    HTML error page instead of a trajectory; such runs have no iteration records and are excluded and counted)."""
    (f,) = os.listdir(path)
    out = []
    for l in open(os.path.join(path, f)):
        try:
            out.append(json.loads(l))
        except json.JSONDecodeError:
            pass
    return out


def context_of(traj):
    for it in traj[1:]:
        for cb in it.get("code_blocks") or []:
            c = (cb.get("result") or {}).get("locals", {}).get("context")
            if isinstance(c, str):
                return c
    return None


def split_context(ctx):
    lines = sorted({l.strip() for l in ctx.splitlines() if MARKER in l and len(l.strip()) >= MIN_LINE})
    inst = [l.split(MARKER, 1)[1].strip() for l in lines]
    return lines, inst


def index_lines(lines, keylen=24):
    """{key length: {key: [(line id, offset of the marker in the line)]}} with key = text from the marker on."""
    idx = {}
    for i, l in enumerate(lines):
        a = l.find(MARKER)
        key = l[a:a + len(MARKER) + keylen]
        idx.setdefault(len(key), {}).setdefault(key, []).append((i, a))
    return idx


def match_lines(lines, idx, text):
    """Ids of lines that occur in text as exact substrings (every occurrence contains its first marker)."""
    hit, p = set(), text.find(MARKER)
    while p >= 0:
        for kl, d in idx.items():
            for i, a in d.get(text[p:p + kl], ()):
                if i not in hit and p >= a and text.startswith(lines[i], p - a):
                    hit.add(i)
        p = text.find(MARKER, p + 1)
    return hit


def match_plain(lines, text):
    return {i for i, l in enumerate(lines) if l in text}


def match_inst(inst, text):
    return {i for i, q in enumerate(inst) if len(q) >= MIN_INST and q in text}


def msg_text(m):
    c = m.get("content") if isinstance(m, dict) else m
    return c if isinstance(c, str) else json.dumps(c)


def seen_and_sub(traj):
    seen, sub, n_calls = [], [], 0
    got = set()
    for it in traj[1:]:
        for m in it.get("prompt") or []:
            if isinstance(m, dict) and m.get("role") == "user":
                t = msg_text(m)
                if t not in got:
                    got.add(t); seen.append(t)
        for cb in it.get("code_blocks") or []:
            for c in (cb.get("result") or {}).get("rlm_calls") or []:
                n_calls += 1
                p = c.get("prompt")
                sub.append("\n".join(msg_text(x) for x in p) if isinstance(p, list) else msg_text({"content": p}))
    sep = "\n\x00\n"
    return sep.join(seen), sep.join(sub), n_calls


def worker(job):
    length, label, task, seed, run = job
    traj = traj_lines(run["traj"])
    if not any(isinstance(x, dict) and "iteration" in x for x in traj):
        return {"length": length, "arm": label, "task": task, "seed": seed, "no_trajectory": True}
    lines, inst, sha = CTX[task]
    own = context_of(traj)
    seen, sub, n_calls = seen_and_sub(traj)
    idx = index_lines(lines)
    ra, rb = match_lines(lines, idx, seen), match_lines(lines, idx, sub)
    ia, ib = match_inst(inst, seen), match_inst(inst, sub)
    n = len(lines)
    return {"length": length, "arm": label, "task": task, "seed": seed, "correct": run["correct"], "n_lines": n,
            "a": len(ra) / n, "b": len(rb) / n, "c": len(ra | rb) / n,
            "inst_a": len(ia) / n, "inst_b": len(ib) / n, "inst_c": len(ia | ib) / n,
            "ctx_same": own is None or hashlib.sha256(own.encode()).hexdigest() == sha, "ctx_found": own is not None,
            "calls_logged": n_calls, "calls_completed": run["completed"]}


# ---------- statistics (pure Python) ----------
def rnd(x, k=3):
    return None if x is None else round(x, k)


def bins_by(values, rows, key):
    """Quartile thresholds of `values`; bins (lo, hi] with ties kept together. Returns list of dicts."""
    v = sorted(values)
    q = [v[int(round(f * (len(v) - 1)))] for f in (0.25, 0.5, 0.75)]
    edges = [-1.0] + q + [2.0]
    out = []
    for j in range(4):
        lo, hi = edges[j], edges[j + 1]
        rs = [r for r in rows if lo < r[key] <= hi]
        if j > 0 and hi == edges[j]:
            continue
        out.append({"bin": f"Q{j + 1}", "range": [rnd(max(lo, v[0])), rnd(min(hi, v[-1]))], "rows": rs})
    return out


def solve(H, g):
    n = len(g)
    M = [list(H[i]) + [g[i]] for i in range(n)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        if abs(M[c][c]) < 1e-12:
            raise ZeroDivisionError
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def inverse(H):
    n = len(H)
    cols = [solve(H, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def clogit(strata, names):
    """strata: list of lists of (x vector, y). Exact conditional logistic regression, Newton-Raphson."""
    p = len(names)
    inf = [s for s in strata if 0 < sum(y for _, y in s) < len(s)]
    if not inf:
        return {"informative_strata": 0}
    beta = [0.0] * p

    def stats(beta):
        ll, g, H = 0.0, [0.0] * p, [[0.0] * p for _ in range(p)]
        for s in inf:
            k = sum(y for _, y in s)
            xs = [x for x, _ in s]
            obs = [sum(x[j] for x, y in s if y) for j in range(p)]
            ws, ss = [], []
            for S in itertools.combinations(range(len(s)), k):
                v = [sum(xs[i][j] for i in S) for j in range(p)]
                ss.append(v); ws.append(sum(b * a for b, a in zip(beta, v)))
            m = max(ws)
            e = [math.exp(w - m) for w in ws]
            Z = sum(e)
            mean = [sum(ei * v[j] for ei, v in zip(e, ss)) / Z for j in range(p)]
            ll += sum(b * a for b, a in zip(beta, obs)) - (m + math.log(Z))
            for j in range(p):
                g[j] += obs[j] - mean[j]
                for l in range(p):
                    H[j][l] -= sum(ei * (v[j] - mean[j]) * (v[l] - mean[l]) for ei, v in zip(e, ss)) / Z
        return ll, g, H

    for it in range(100):
        ll, g, H = stats(beta)
        try:
            step = solve(H, g)
        except ZeroDivisionError:
            return {"informative_strata": len(inf), "note": "singular information matrix"}
        beta = [b - s for b, s in zip(beta, step)]
        if max(abs(b) for b in beta) > 30:
            return {"informative_strata": len(inf), "note": "not estimable (separation)"}
        if max(abs(s) for s in step) < 1e-9:
            break
    ll, g, H = stats(beta)
    V = inverse([[-h for h in row] for row in H])
    res = {"informative_strata": len(inf), "runs_in_informative_strata": sum(len(s) for s in inf)}
    for j, nm in enumerate(names):
        se = math.sqrt(V[j][j])
        z = beta[j] / se
        res[nm] = {"odds_ratio": rnd(math.exp(beta[j])), "ci95": [rnd(math.exp(beta[j] - 1.96 * se)), rnd(math.exp(beta[j] + 1.96 * se))],
                   "p_wald": rnd(math.erfc(abs(z) / math.sqrt(2)), 4)}
    return res


def fc(rows):
    return {"runs": len(rows), "fully_correct_pct": rnd(100 * sum(r["correct"] for r in rows) / len(rows), 1) if rows else None}


def summarize(rows, keys):
    out = {}
    for k in keys:
        v = [r[k] for r in rows]
        out[k] = {"mean_pct": rnd(100 * statistics.mean(v), 1), "median_pct": rnd(100 * statistics.median(v), 1),
                  "runs_at_0": sum(x == 0 for x in v), "runs_at_100": sum(x >= 1 - 1e-12 for x in v)}
    return out


def within_arm(rows, key):
    by = {}
    for r in rows:
        by.setdefault(r["task"], []).append(([100 * r[key]], int(r["correct"])))
    return clogit(list(by.values()), ["coverage_per_1_point"])


def compare_arms(ra, rb, label_b, key):
    """Arm b vs arm a: pooled-quartile bins of coverage, and clogit correct ~ arm_b (+ coverage), strata = task."""
    pooled = [r[key] for r in ra + rb]
    bins = []
    for b in bins_by(pooled, ra + rb, key):
        A = [r for r in b["rows"] if r in ra]
        B = [r for r in b["rows"] if r in rb]
        bins.append({"bin": b["bin"], "range_pct": [rnd(100 * x, 1) for x in b["range"]],
                     "a": fc(A), "b": fc(B)})
    by = {}
    for r in ra + rb:
        by.setdefault(r["task"], []).append((int(r in rb), 100 * r[key], int(r["correct"])))
    unadj = clogit([[([x], y) for x, _, y in s] for s in by.values()], [f"arm_{label_b}"])
    adj = clogit([[([x, c], y) for x, c, y in s] for s in by.values()], [f"arm_{label_b}", "coverage_per_1_point"])
    return {"pooled_bins": bins, "clogit_arm_only": unadj, "clogit_arm_plus_coverage": adj}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--shard131k", default=None, help="optional: check the 131K context lines against the shard")
    ap.add_argument("--validate", type=int, default=6, help="sample runs for the matching cross-check")
    a = ap.parse_args()
    arms = {(ln, lb): runs_of(f, dp, ar) for ln, lb, f, dp, ar in ARMS}
    tasks = {}
    for (ln, _), runs in arms.items():
        for (t, s), run in runs.items():
            tasks.setdefault(t, []).append(run["traj"])
    for t, paths in tasks.items():
        for p in sorted(paths):
            c = context_of(traj_lines(p))
            if c is not None:
                lines, inst = split_context(c)
                CTX[t] = (lines, inst, hashlib.sha256(c.encode()).hexdigest())
                break
    rep = {"note": "EXPLORATORY; aggregates only; confirmatory results unchanged",
           "rule": {"marker": MARKER, "min_line_chars": MIN_LINE, "min_instance_chars": MIN_INST}}
    # validation of the source and of the matcher
    val = {"tasks_with_context": len(CTX), "tasks": len(tasks),
           "context_lines_per_task": {ln: sorted({len(CTX[t][0]) for (l2, _), rs in arms.items() if l2 == ln for t, _ in rs})
                                      for ln in ("16K", "131K")}}
    if a.shard131k:
        import pyarrow.parquet as pq
        rows = pq.read_table(a.shard131k, columns=["id", "context_window_text"]).to_pylist()
        sh = {f"oolong_{r['id']}": r["context_window_text"] for r in rows}
        t131 = sorted({t for (ln, _), rs in arms.items() if ln == "131K" for t, _ in rs})
        val["131K_context_equals_shard"] = {"tasks": len(t131),
                                            "lines_equal": sum(split_context(sh[t])[0] == CTX[t][0] for t in t131 if t in sh),
                                            "text_equal": sum(hashlib.sha256(sh[t].encode()).hexdigest() == CTX[t][2] for t in t131 if t in sh)}
    jobs = [(ln, lb, t, s, run) for (ln, lb), runs in arms.items() for (t, s), run in sorted(runs.items())]
    with Pool(a.workers) as pool:
        res = pool.map(worker, jobs, chunksize=1)
    val["runs_without_readable_trajectory_excluded"] = [f"{r['length']} {r['arm']}" for r in res if r.get("no_trajectory")]
    res = [r for r in res if not r.get("no_trajectory")]
    val["runs"] = len(res)
    val["runs_context_found_in_own_trajectory"] = sum(r["ctx_found"] for r in res)
    val["runs_context_differs_from_task_context"] = sum(not r["ctx_same"] for r in res)
    val["d1_runs_logged_calls_equal_subcalls_completed"] = [sum(r["calls_logged"] == r["calls_completed"] for r in res if r["arm"] == "d1"),
                                                           sum(r["arm"] == "d1" for r in res)]
    # matcher cross-check on sample runs: anchored vs plain substring vs exact whole-line set membership
    sample = [j for j in jobs if j[1] in ("L", "d1")][:: max(1, len([j for j in jobs if j[1] in ("L", "d1")]) // max(1, a.validate))][: a.validate]
    checks = []
    for ln, lb, t, s, run in sample:
        traj = traj_lines(run["traj"])
        lines = CTX[t][0]
        seen, sub, _ = seen_and_sub(traj)
        txt = seen + "\n\x00\n" + sub
        whole = {x.strip() for x in txt.splitlines()}
        checks.append({"length": ln, "arm": lb, "lines": len(lines), "anchored": len(match_lines(lines, index_lines(lines), txt)),
                       "plain_substring": len(match_plain(lines, txt)), "whole_line_exact": sum(l in whole for l in lines)})
    val["matcher_crosscheck_sample_runs"] = checks
    rep["validation"] = val
    # per arm
    per = {}
    for ln, lb, *_ in ARMS:
        rows = [r for r in res if r["length"] == ln and r["arm"] == lb]
        keys = ["a", "b", "c", "inst_a", "inst_b", "inst_c"] if lb == "d1" else ["a", "inst_a"]
        e = {"runs": len(rows), "tasks": len({r["task"] for r in rows}), **fc(rows), "coverage": summarize(rows, keys)}
        for k in (["c", "a"] if lb == "d1" else ["a"]):
            e[f"fully_correct_by_quartile_of_{k}"] = [
                {"bin": b["bin"], "range_pct": [rnd(100 * x, 1) for x in b["range"]], **fc(b["rows"])}
                for b in bins_by([r[k] for r in rows], rows, k)]
            e[f"within_arm_clogit_{k}"] = within_arm(rows, k)
        per[f"{ln} {lb}"] = e
    rep["per_arm"] = per
    # arm comparisons at matched coverage (total coverage c; a for d0 arms equals c)
    for r in res:
        if r["arm"] != "d1":
            r["c"] = r["a"]
    cmp_ = {}
    for ln, A, B in [("16K", "P", "L"), ("16K", "P'", "L"), ("16K", "L", "d1"), ("131K", "P'", "L"), ("131K", "L", "d1")]:
        ra = [r for r in res if r["length"] == ln and r["arm"] == A]
        rb = [r for r in res if r["length"] == ln and r["arm"] == B]
        out = compare_arms(ra, rb, B, "c")
        for b in out["pooled_bins"]:
            b[A], b[B] = b.pop("a"), b.pop("b")
        cmp_[f"{ln}: {B} vs {A}"] = out
        if B == "d1":
            o2 = compare_arms(ra, rb, B, "a")
            cmp_[f"{ln}: {B} vs {A} (root coverage a)"] = {"clogit_arm_plus_coverage": o2["clogit_arm_plus_coverage"]}
    rep["arm_comparisons_total_coverage_c"] = cmp_
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
