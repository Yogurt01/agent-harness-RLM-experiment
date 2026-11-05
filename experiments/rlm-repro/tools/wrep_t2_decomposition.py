"""Post-hoc, exploratory decomposition of T2 = d1 - L of the window replication (Kaggle version 15) by pair class
(LOG.md, "T2 decomposition planned (post-hoc, exploratory; written before the decomposition was computed)").
DESCRIPTIVE ONLY: no p-values, no tests, no confirmatory claim. Prints aggregates only (counts, points, dataset
names); never context text, questions, labels, gold answers, prompts, replies or model text.

Data (rules as in tools/wrep_analysis.py): outputs/wrep/wrep/results.jsonl and the trajectories folder next to it;
arms L (depth 0, arm "L") and d1 (depth 1, arm "lib"); seeds 1-4; the 40 tasks of tools/window_pick.json; the first
executed copy of a run id (skipped_budget = not executed); the recorded score whatever the status; fully correct =
score 1.0. The four test shards are read in memory only, for the runner's OracleTable (kernel/run_rlm.py).

Pair = one task and seed (its L run and its d1 run). Classes:
  (a)  no sub-call in either run: subcalls_attempted is 0 in both rows;
  (b)  at least one sub-call attempted, in d1 or blocked in L;
  (b1) within (b): d1 has >= 1 completed single-question sub-call, i.e. a call in the d1 trajectory's rlm_calls whose
       prompt contains exactly one context question that has a gold label (the OracleTable rule, as used by
       tools/wrep_analysis.py for the sub-call accuracy);
  (b2) the rest of (b).
Determinism checks (L and d1 share the system prompt and the seed, so they should agree up to the first sub-call):
  (a) the two runs must be identical: final response, iterations, subcalls_attempted, score, and the root response of
      every trajectory iteration (the noisy-oracle rule); a pair that is not identical is a violation;
  (b) first divergence = the first iteration (1-based, in iteration order) whose root response differs or that exists
      in one run only; first sub-call iteration = the earliest iteration, in either run, whose code calls llm_query,
      llm_query_batched, rlm_query or rlm_query_batched (static: ast, or a regex if the code does not parse) or, in d1,
      has a completed sub-call (rlm_calls). A violation is a divergence BEFORE the first sub-call iteration. A
      divergence IN that iteration is counted separately as "unexpected (the root response is generated before the
      code runs)"; a consistent divergence starts in the next iteration. Pairs without divergence and pairs without a
      detected sub-call iteration are also counted separately.
Diagnostics (reported separately; the pairs stay in their classes): one-sided attempts = pairs in which exactly one
arm has >= 1 attempted sub-call (0 expected if determinism holds, since the first call sits in the same code), and the
number of runs with >= 1 attempt per arm; static vs runtime in d1 = for every d1 run with a completed sub-call, the
first iteration whose code calls a sub-LM function (static) compared with the first iteration with completed
rlm_calls (runtime): equal, static earlier, static later, no static call found.
Per class: pairs; violations; contribution to T2 = 100 x (sum over the class's pairs of fc_d1 - fc_L) / (number of
all pairs); pairs with d1 better / worse / tied. The contributions must add up exactly to T2 (exact fractions);
--expect-t2 (default 4.375, version 15) must equal T2. Class (b) also per dataset.

Usage (from experiments/rlm-repro/):
  .venv/bin/python -I -B tools/wrep_t2_decomposition.py --results outputs/wrep/wrep/results.jsonl \
      --shards <test-00003>,<test-00008>,<test-00016>,<test-00020>
Exit 0 = done and every check passed; 1 = a check failed (sum, expected T2, pair count, missing runs, missing
trajectories); 2 = input error.
"""
import argparse, ast, importlib.util, json, os, re, sys
from collections import Counter, defaultdict
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = ("1", "2", "3", "4")
LLM_FUNCS = frozenset({"llm_query", "llm_query_batched", "rlm_query", "rlm_query_batched"})
LLM_RE = re.compile(r"\b(?:llm_query|llm_query_batched|rlm_query|rlm_query_batched)\s*\(")
CLASSES = ("a", "b1", "b2")
UNEXPECTED = "unexpected (the root response is generated before the code runs)"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def first_rows(path, depth, arm):
    """(task, seed) -> raw row of the first executed copy (as oracle_analysis.run_rows / wrep_analysis)."""
    out = {}
    for line in open(path):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        k = (str(d.get("task_id")), str(d.get("seed")))
        if str(d.get("depth")) != depth or str(d.get("arm")) != arm or k[1] not in SEEDS or k in out:
            continue
        if d.get("status") in (None, "", "skipped_budget"):
            continue
        out[k] = d
    return out


def traj_iterations(results_path, run_id):
    """Iteration records of a run's trajectory in iteration order (non-JSON lines skipped); None without trajectory."""
    tdir = os.path.join(os.path.dirname(os.path.abspath(results_path)), "trajectories", run_id)
    its = []
    for fn in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
        for line in open(os.path.join(tdir, fn), errors="replace"):
            try:
                it = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(it, dict) and "iteration" in it:
                its.append(it)
    if not its:
        return None
    if all(isinstance(it.get("iteration"), int) for it in its):
        its.sort(key=lambda it: it["iteration"])
    return its


def code_calls_llm(code):
    """True if the code calls one of the sub-LM functions (static)."""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return bool(LLM_RE.search(code))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            if (isinstance(f, ast.Name) and f.id in LLM_FUNCS) or (isinstance(f, ast.Attribute) and f.attr in LLM_FUNCS):
                return True
    return False


def run_profile(its, is_d1):
    """(root responses, first sub-call iteration or None, rlm_calls of all iterations, first static-call iteration,
    first iteration with completed rlm_calls). The first sub-call iteration is the earlier of the two (rlm_calls
    counted for d1 only)."""
    if its is None:
        return None, None, [], None, None
    resp, calls, static_first, runtime_first = [], [], None, None
    for k, it in enumerate(its, 1):
        resp.append(str(it.get("response")))
        for cb in it.get("code_blocks") or []:
            if static_first is None and code_calls_llm(cb.get("code") or ""):
                static_first = k
            rc = (cb.get("result") or {}).get("rlm_calls") or []
            if rc and runtime_first is None:
                runtime_first = k
            calls.extend(rc)
    firsts = [x for x in (static_first, runtime_first if is_d1 else None) if x is not None]
    return resp, (min(firsts) if firsts else None), calls, static_first, runtime_first


def first_divergence(a, b):
    """1-based first iteration whose root response differs or exists in one run only; None if identical."""
    for k, (x, y) in enumerate(zip(a, b), 1):
        if x != y:
            return k
    return None if len(a) == len(b) else min(len(a), len(b)) + 1


def classify(p):
    """p: fc_L, fc_d1 (0/1), att_L, att_d1 (attempted sub-calls), single_d1 (bool), sig_L, sig_d1, resp_L, resp_d1
    (lists or None), sub_L, sub_d1 (first sub-call iteration or None). Returns (class, determinism outcome)."""
    if p["resp_L"] is None or p["resp_d1"] is None:
        outcome = "no trajectory"
    else:
        outcome = None
    if p["att_L"] == 0 and p["att_d1"] == 0:
        if outcome is None:
            same = p["sig_L"] == p["sig_d1"] and p["resp_L"] == p["resp_d1"]
            outcome = "identical" if same else "violation"
        return "a", outcome
    cls = "b1" if p["single_d1"] else "b2"
    if outcome is None:
        div = first_divergence(p["resp_L"], p["resp_d1"])
        subs = [x for x in (p["sub_L"], p["sub_d1"]) if x is not None]
        first_sub = min(subs) if subs else None
        if div is None:
            outcome = "no divergence"
        elif first_sub is None:
            outcome = "no sub-call iteration found"
        elif div < first_sub:
            outcome = "violation"
        elif div == first_sub:
            outcome = UNEXPECTED
        else:
            outcome = "diverges after the first sub-call iteration"
    return cls, outcome


def decompose(pairs):
    """pairs: list of dicts as for classify, plus dataset. Returns the per-class table, per-dataset table of (b), T2."""
    n = len(pairs)
    t2 = Fraction(100 * sum(p["fc_d1"] - p["fc_L"] for p in pairs), n) if n else Fraction(0)
    tab = {c: {"pairs": 0, "diff_sum": 0, "d1_better": 0, "d1_worse": 0, "tied": 0, "outcomes": Counter()} for c in CLASSES}
    per_ds = defaultdict(lambda: {"pairs": 0, "diff_sum": 0, "d1_better": 0, "d1_worse": 0, "tied": 0})
    for p in pairs:
        cls, outcome = classify(p)
        d = p["fc_d1"] - p["fc_L"]
        for row in ([tab[cls]] + ([per_ds[p["dataset"]]] if cls in ("b1", "b2") else [])):
            row["pairs"] += 1
            row["diff_sum"] += d
            row["d1_better" if d > 0 else "d1_worse" if d < 0 else "tied"] += 1
        tab[cls]["outcomes"][outcome] += 1
    for row in list(tab.values()) + list(per_ds.values()):
        row["contribution"] = Fraction(100 * row["diff_sum"], n) if n else Fraction(0)
    b = {k: sum(tab[c][k] for c in ("b1", "b2")) for k in ("pairs", "diff_sum", "d1_better", "d1_worse", "tied")}
    b["contribution"] = tab["b1"]["contribution"] + tab["b2"]["contribution"]
    b["outcomes"] = tab["b1"]["outcomes"] + tab["b2"]["outcomes"]
    return tab, b, dict(per_ds), t2


def diagnostics(pairs):
    """One-sided attempts and static vs runtime first sub-call iteration in d1 (counts only)."""
    one_sided = sum((p["att_L"] > 0) != (p["att_d1"] > 0) for p in pairs)
    runs_with_attempt = {"L": sum(p["att_L"] > 0 for p in pairs), "d1": sum(p["att_d1"] > 0 for p in pairs)}
    svr = Counter()
    for p in pairs:
        rt, st = p.get("runtime_d1"), p.get("static_d1")
        if rt is None:
            continue
        svr["no static call found" if st is None else "equal" if st == rt else "static earlier" if st < rt else "static later"] += 1
    return {"one_sided_attempt_pairs": one_sided, "runs_with_attempt": runs_with_attempt,
            "d1_runs_with_completed_subcall": sum(svr.values()),
            "static_vs_runtime_d1": {k: svr[k] for k in ("equal", "static earlier", "static later", "no static call found")}}


def fmt(fr):
    return f"{float(fr):+.4f}"


def report(tab, b, per_ds, t2, n):
    print(f"pairs: {n}; T2 = d1 - L = {fmt(t2)} points (exact {t2})")
    print("class | pairs | determinism violations | contribution to T2 (points) | d1 better / worse / tied | determinism outcomes")
    rows = [("(a) no sub-call", tab["a"]), ("(b) any sub-call", b), ("  (b1) single-question sub-call in d1", tab["b1"]),
            ("  (b2) other", tab["b2"])]
    for name, r in rows:
        print(f"{name} | {r['pairs']} | {r['outcomes']['violation']} | {fmt(r['contribution'])} | "
              f"{r['d1_better']} / {r['d1_worse']} / {r['tied']} | {dict(sorted(r['outcomes'].items()))}")
    total = tab["a"]["contribution"] + tab["b1"]["contribution"] + tab["b2"]["contribution"]
    print(f"sum of the class contributions: {fmt(total)} (exact {total}); equals T2: {total == t2}")
    print("class (b) per dataset | pairs | contribution to T2 (points) | d1 better / worse / tied")
    for ds in sorted(per_ds):
        r = per_ds[ds]
        print(f"  {ds} | {r['pairs']} | {fmt(r['contribution'])} | {r['d1_better']} / {r['d1_worse']} / {r['tied']}")
    return total == t2


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--shards", required=True, help="comma-separated test shards (for the OracleTable rule)")
    ap.add_argument("--pick", default=os.path.join(HERE, "window_pick.json"))
    ap.add_argument("--expect-t2", default="4.375")
    ap.add_argument("--expect-pairs", type=int, default=160)
    a = ap.parse_args(argv)
    try:
        pick = json.load(open(a.pick))
        windows = [(w["dataset"], [f"oolong_{i}" for i in w["task_ids"]]) for w in pick["windows"]]
        ds_of = {t: ds for ds, ts in windows for t in ts}
        tasks = sorted(ds_of)
        L, D1 = first_rows(a.results, "0", "L"), first_rows(a.results, "1", "lib")
        import pyarrow.parquet as pq
        ids = [int(t.split("_")[1]) for t in tasks]
        shard_rows = {}
        for p in [x for x in a.shards.split(",") if x]:
            for x in pq.read_table(p, filters=[("id", "in", ids)]).to_pylist():
                shard_rows[f"oolong_{x['id']}"] = x
        runner = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    except (OSError, KeyError, ValueError) as e:
        print(f"input error: {type(e).__name__}")
        return 2
    ok = True
    missing = [(t, s) for t in tasks for s in SEEDS if (t, s) not in L or (t, s) not in D1]
    if missing:
        print(f"CHECK FAILED: {len(missing)} pairs lack an executed L or d1 run"); ok = False
    if sorted(shard_rows) != tasks or any(shard_rows[t]["dataset"] != ds_of[t] for t in tasks):
        print("CHECK FAILED: the shards do not hold exactly the picked tasks with their datasets"); return 1
    tables = {t: runner.OracleTable(shard_rows[t]["context_window_text"], shard_rows[t]["context_window_text_with_labels"]) for t in tasks}
    sig = lambda d: (d.get("response"), d.get("iterations"), d.get("subcalls_attempted"), d.get("score"))
    pairs, no_traj = [], Counter()
    for t in tasks:
        for s in SEEDS:
            if (t, s) not in L or (t, s) not in D1:
                continue
            l, d = L[(t, s)], D1[(t, s)]
            rl, fl, _, _, _ = run_profile(traj_iterations(a.results, l["run_id"]), False)
            rd, fd, calls, sd, td = run_profile(traj_iterations(a.results, d["run_id"]), True)
            no_traj["L"] += rl is None; no_traj["d1"] += rd is None
            T = tables[t]
            single = False
            for c in calls:
                h = T.hits(T.prompt_text(c.get("prompt")))
                if len(h) == 1 and T.gold.get(T.questions[h[0]]) is not None:
                    single = True
                    break
            pairs.append({"fc_L": int(float(l.get("score") or 0.0) == 1.0), "fc_d1": int(float(d.get("score") or 0.0) == 1.0),
                          "att_L": l.get("subcalls_attempted") or 0, "att_d1": d.get("subcalls_attempted") or 0,
                          "single_d1": single, "sig_L": sig(l), "sig_d1": sig(d), "resp_L": rl, "resp_d1": rd,
                          "sub_L": fl, "sub_d1": fd, "static_d1": sd, "runtime_d1": td, "dataset": ds_of[t]})
    tables.clear(); shard_rows.clear()
    tab, b, per_ds, t2 = decompose(pairs)
    print("post-hoc, exploratory; descriptive only (no p-values, no tests)")
    print(f"tasks {len(tasks)}; pairs with both runs {len(pairs)}; runs without trajectory: L {no_traj['L']}, d1 {no_traj['d1']}")
    ok &= report(tab, b, per_ds, t2, len(pairs))
    dg = diagnostics(pairs)
    print(f"diagnostic one-sided attempts: {dg['one_sided_attempt_pairs']} pairs with >= 1 attempted sub-call in exactly one arm "
          f"(0 expected if determinism holds); runs with >= 1 attempt: L {dg['runs_with_attempt']['L']}, d1 {dg['runs_with_attempt']['d1']}")
    print(f"diagnostic static vs runtime (d1 runs with a completed sub-call: {dg['d1_runs_with_completed_subcall']}): "
          + ", ".join(f"{k} {v}" for k, v in dg["static_vs_runtime_d1"].items()))
    if len(pairs) != a.expect_pairs:
        print(f"CHECK FAILED: {len(pairs)} pairs, expected {a.expect_pairs}"); ok = False
    if a.expect_t2 and t2 != Fraction(a.expect_t2):
        print(f"CHECK FAILED: T2 {t2} differs from the expected {a.expect_t2}"); ok = False
    if no_traj["L"] or no_traj["d1"]:
        print("CHECK FAILED: runs without trajectory"); ok = False
    print("RESULT: " + ("all checks passed" if ok else "CHECK FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
