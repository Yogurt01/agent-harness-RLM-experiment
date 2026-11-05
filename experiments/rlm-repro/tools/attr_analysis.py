"""Pre-registered analysis of the one-feature prompt variants H1 and H2 at 16K (family "attribution";
docs/gap1-go-stop-rules.md, "One-feature prompt variants H1 and H2"; PROPOSED 2026-11-05, written before any H1/H2 run).
Reuses tools/stepa_analysis.py and tools/oracle_analysis.py without modifying them. Prints AGGREGATES and anonymous task
indices only (never context text, questions, gold answers, responses or prompts).

Usage (from experiments/rlm-repro/):
    python -I tools/attr_analysis.py --v5 outputs/v5/results.jsonl --attr outputs/attr/attr/results.jsonl \
        [--shard <validation-00003-of-00009.parquet>] [--after-rerun] [--full]
    (re-run rows: --attr <session file>,<re-run file>; the first executed copy of a run id is used)
Dry runs (output meaningless by construction):
    ... --attr outputs/v5/results.jsonl --h1-arm L --h2-arm P   (stand-ins: H1 := v5 L, H2 := v5 P; the sampled runs are
                                                                 v5's own rows, so the determinism check passes trivially)
    ... --attr <mock>/attr/results.jsonl                         (mock output: refused, incomplete)

Arms (depth 0; the 40 option-H tasks x seeds 1-4): P and L = v5 (Kaggle version 5); H1 = P + the library's read-budget
paragraph; H2 = L without the orchestrator addendum. Controls: v5's P and L rows are reused only if the determinism sample
passes: each of the 20 sampled runs (tools/attr_runs.json; 10 P, 10 L), re-run in the H1/H2 session, is identical to its
v5 run at the results level (final response, iterations, attempted sub-calls, score) and at the trajectory level (every
root response). If any sampled run fails or is missing after the re-run session, the script refuses (exit 3); the rule is
then to run all 160 P and 160 L runs in a further session (approval needed) and to analyse with --full, which takes P and
L from the H1/H2 session files only and requires all 160 per arm.

Confirmatory family "attribution" (separate from every other family): A1 = H1 - P and A2 = L - H2. Per task, fully
correct averaged over the 4 seeds; exact two-sided paired sign-flip test with the task as the unit; mean score secondary
(Monte Carlo, 200,000 flips, seed 20261026). Holm over {A1, A2}: the smaller p at 0.025, the other at 0.05 only if the
first is rejected. A detected test is read by its sign (increase / decrease); otherwise "not detected".
Exploratory (no confirmatory claim, uncorrected): H2 - P and L - H1; process measures per arm (turns, ran out of turns,
characters printed per turn, blocked sub-call attempts, seconds per run); the share of REPL code blocks whose last
statement is a bare expression (not a print(...) call; parsed with ast) per arm; results per context window (with
--shard: the id and context_window_id columns only).
Data rules: a run counts with its recorded score whatever its status; the first executed copy of a run id is used; listed
runs not executed are re-run in one further session (approval needed) before the analysis, which then uses --after-rerun;
without it the script refuses incomplete data (exit 2); tasks still incomplete are excluded and reported; the analysis
runs once.
"""
import argparse, ast, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
oa = load("oracle_analysis", os.path.join(HERE, "oracle_analysis.py"))
SEEDS = sa.SEEDS
FAMILY = ["A1", "A2"]


def read_many(paths, depth, arm):
    """sa.read over several files in order; the first executed copy of a (task, seed) wins. Also returns the raw rows
    and, per (task, seed), the results file the row came from (for its trajectory)."""
    runs, raw, src, dup = {}, {}, {}, 0
    for p in paths:
        r, d = sa.read(p, depth, arm)
        rr = oa.run_rows(p, depth, arm)
        dup += d
        for k, v in r.items():
            if k in runs:
                dup += 1
                continue
            runs[k], raw[k], src[k] = v, rr[k], p
    return runs, raw, src, dup


def key_of(run_id):
    """v5-style run id -> ((task, seed), arm)."""
    t, rest = run_id.split("_d0_", 1)
    s, arm = rest.split("_s", 1)[1].split("_", 1)
    return (t, s), arm


def traj_hash(path, run_id):
    its = oa.traj_iters(path, run_id)
    return hashlib.sha256(json.dumps([str(i.get("response")) for i in its]).encode()).hexdigest() if its else None


def bare_blocks(path, run_id):
    """(code blocks, blocks whose last statement is a bare expression other than a print(...) call, unparsable)."""
    n = bare = bad = 0
    for it in oa.traj_iters(path, run_id) or []:
        for cb in it.get("code_blocks") or []:
            code = cb.get("code") if isinstance(cb, dict) else None
            if not isinstance(code, str):
                continue
            n += 1
            try:
                body = ast.parse(code).body
            except SyntaxError:
                bad += 1
                continue
            last = body[-1] if body else None
            if isinstance(last, ast.Expr) and not (isinstance(last.value, ast.Call) and isinstance(last.value.func, ast.Name)
                                                   and last.value.func.id == "print"):
                bare += 1
    return n, bare, bad


def bare_summary(raw, src, keys):
    tot = [bare_blocks(src[k], raw[k]["run_id"]) for k in keys]
    blocks, bare, bad = (sum(x[i] for x in tot) for i in range(3))
    per_run = [x[1] / x[0] for x in tot if x[0]]
    return {"code_blocks": blocks, "bare_expression_blocks": bare, "unparsable_blocks": bad,
            "share_of_blocks_pct": round(100 * bare / blocks, 1) if blocks else None,
            "mean_share_per_run_pct": round(100 * sum(per_run) / len(per_run), 1) if per_run else None,
            "runs_with_bare_block": sum(x[1] > 0 for x in tot), "runs_without_trajectory": sum(x[0] == 0 for x in tot)}


def strip(c):
    return {**{k: v for k, v in c.items() if not k.startswith("_")}, "p_exact": round(c["p_exact"], 6)}


def reading(name, c, h):
    if not h["rejected"]:
        return "NOT DETECTED (no effect >= the MDE detected; not 'no effect')"
    up = c["effect_fc_points"] > 0
    if name == "A1":
        return "DETECTED " + ("INCREASE (the read-budget paragraph raises the depth-0 score)" if up else "DECREASE (reported as such)")
    return "DETECTED " + ("INCREASE (L > H2: the orchestrator addendum contributes at depth 0)" if up
                          else "DECREASE (H2 > L: the addendum lowers the depth-0 score)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v5", required=True)
    ap.add_argument("--attr", required=True, help="results.jsonl of the H1/H2 session (re-run files appended with commas)")
    ap.add_argument("--h1-arm", default="H1")
    ap.add_argument("--h2-arm", default="H2")
    ap.add_argument("--runs", default=os.path.join(HERE, "attr_runs.json"))
    ap.add_argument("--shard", default=None)
    ap.add_argument("--after-rerun", action="store_true")
    ap.add_argument("--full", action="store_true", help="determinism check failed; all 160 P and 160 L runs were run in-session")
    ap.add_argument("--json")
    a = ap.parse_args()
    attr = [p for p in a.attr.split(",") if p]
    lists = json.load(open(a.runs))
    sample = [key_of(x) for x in lists["determinism_sample"]]

    P5, d_p5 = sa.read(a.v5, "0", "P")
    L5, d_l5 = sa.read(a.v5, "0", "L")
    RP5, RL5 = oa.run_rows(a.v5, "0", "P"), oa.run_rows(a.v5, "0", "L")
    H1, rawH1, srcH1, d_h1 = read_many(attr, "0", a.h1_arm)
    H2, rawH2, srcH2, d_h2 = read_many(attr, "0", a.h2_arm)
    SP_, rawSP, srcSP, d_sp = read_many(attr, "0", "P")
    SL_, rawSL, srcSL, d_sl = read_many(attr, "0", "L")
    tasks_all = sorted({k[0] for k in P5} | {k[0] for k in L5})
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    keys_all = [(t, s) for t in tasks_all for s in SEEDS]
    missing = {"H1": sum(k not in H1 for k in keys_all), "H2": sum(k not in H2 for k in keys_all),
               "sample": sum(k not in (SP_ if arm == "P" else SL_) for k, arm in sample)}
    if a.full:
        missing.update({"P_in_session": sum(k not in SP_ for k in keys_all), "L_in_session": sum(k not in SL_ for k in keys_all)})
    dups = {"v5_P": d_p5, "v5_L": d_l5, "H1": d_h1, "H2": d_h2, "P_session": d_sp, "L_session": d_sl}
    if sum(missing.values()) and not a.after_rerun:
        print(json.dumps({"refused": "incomplete H1/H2 data; re-run the missing listed runs first (data rule), then use --after-rerun",
                          "runs_missing": missing, "duplicates": dups}, indent=1))
        return 2

    # determinism check: the sampled v5 runs re-run in the H1/H2 session
    sig = lambda d: (d.get("response"), d.get("iterations"), d.get("subcalls_attempted"), d.get("score"))
    det = {"P": {"sampled": 0, "present": 0, "results_identical": 0, "trajectory_identical": 0},
           "L": {"sampled": 0, "present": 0, "results_identical": 0, "trajectory_identical": 0}}
    for k, arm in sample:
        raw, src, ref = (rawSP, srcSP, RP5) if arm == "P" else (rawSL, srcSL, RL5)
        det[arm]["sampled"] += 1
        if k not in raw or k not in ref:
            continue
        det[arm]["present"] += 1
        det[arm]["results_identical"] += sig(raw[k]) == sig(ref[k])
        th = traj_hash(src[k], raw[k]["run_id"])
        det[arm]["trajectory_identical"] += th is not None and th == traj_hash(a.v5, ref[k]["run_id"])
    det_ok = all(v["sampled"] == v["present"] == v["results_identical"] == v["trajectory_identical"] == 10 for v in det.values())
    if not det_ok and not a.full:
        print(json.dumps({"refused": "determinism check failed: per the pre-registered rule all 160 P and 160 L runs must be run "
                                     "in a further session (approval needed); then analyse with --full",
                          "determinism_check": det}, indent=1))
        return 3
    P, L = (SP_, SL_) if a.full else (P5, L5)
    rawP, srcP = (rawSP, srcSP) if a.full else (RP5, {k: a.v5 for k in RP5})
    rawL, srcL = (rawSL, srcSL) if a.full else (RL5, {k: a.v5 for k in RL5})

    complete = [t for t in tasks_all if all((t, s) in r for r in (P, L, H1, H2) for s in SEEDS)]
    if not complete:
        print("no complete tasks")
        return 1
    A1 = sa.compare(P, H1, complete)   # H1 − P
    A2 = sa.compare(H2, L, complete)   # L − H2
    for c in (A1, A2):
        c["mean_score_p_mc"] = round(sa.mc_p(c["_E"]), 6)
    holm = oa.holm([("A1", A1["p_exact"]), ("A2", A2["p_exact"])])
    arms = {"P": P, "L": L, "H1": H1, "H2": H2}
    keys = [(t, s) for t in complete for s in SEEDS]
    out = {
        "data": {"tasks_complete": len(complete), "tasks_excluded": [anon[t] for t in tasks_all if t not in complete],
                 "runs_missing": missing, "duplicates": dups, "after_rerun": a.after_rerun, "full": a.full,
                 "controls": "in-session P and L (--full)" if a.full else "v5 P and L (reused)"},
        "determinism_check": {**det, "passed": det_ok},
        "fully_correct_points": {n: sa.fc_points(r, complete) for n, r in arms.items()},
        "fully_correct_per_seed": {n: [sum(r[(t, s)]["score"] == 1.0 for t in complete) for s in SEEDS] for n, r in arms.items()},
        "confirmatory": {"A1 = H1 - P": {**strip(A1), "holm": holm["A1"], "reading": reading("A1", A1, holm["A1"])},
                         "A2 = L - H2": {**strip(A2), "holm": holm["A2"], "reading": reading("A2", A2, holm["A2"])}},
        "per_task_fc_diff_A1": {anon[t]: d for t, d in zip(complete, A1["_D"])},
        "per_task_fc_diff_A2": {anon[t]: d for t, d in zip(complete, A2["_D"])},
        "exploratory": {
            "H2 - P": strip(sa.compare(P, H2, complete)),
            "L - H1": strip(sa.compare(H1, L, complete)),
            "L - P (v5, recomputed)": strip(sa.compare(P, L, complete)),
            "process": {n: sa.process(r, complete) for n, r in arms.items()},
            "bare_expression_blocks": {"P": bare_summary(rawP, srcP, keys), "L": bare_summary(rawL, srcL, keys),
                                       "H1": bare_summary(rawH1, srcH1, keys), "H2": bare_summary(rawH2, srcH2, keys)},
        },
    }
    if a.shard:
        import pyarrow.parquet as pq
        tab = pq.read_table(a.shard, columns=["id", "context_window_id"]).to_pylist()
        win = {f"oolong_{r['id']}": str(r["context_window_id"]) for r in tab}
        per = {}
        for w in sorted({win.get(t) for t in complete}, key=str):
            ts = [t for t in complete if win.get(t) == w]
            per[f"window {w}"] = {"tasks": len(ts), **{n: sa.fc_points(r, ts) for n, r in arms.items()},
                                  "A1 = H1 - P": strip(sa.compare(P, H1, ts)), "A2 = L - H2": strip(sa.compare(H2, L, ts))}
        out["exploratory"]["per_window"] = per
    print(json.dumps(out, indent=1))
    for name, key in (("A1", "A1 = H1 - P"), ("A2", "A2 = L - H2")):
        c, hh = out["confirmatory"][key], holm[name]
        print(f"{key} ({len(complete)} tasks x 4 seeds): {c['effect_fc_points']:+.1f} points, {c['tasks_up']} up / "
              f"{c['tasks_down']} down / {c['tasks_tied']} tied, exact p = {c['p_exact']:.6f}, Holm alpha {hh['alpha']:.3g} -> "
              f"{c['reading']}; mean score {c['effect_mean_score_points']:+.1f}, p = {c['mean_score_p_mc']:.6f}")
    print(f"determinism check: {'passed' if det_ok else 'FAILED'}; controls: {out['data']['controls']}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
