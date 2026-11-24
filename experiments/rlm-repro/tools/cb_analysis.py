"""Pre-registered analysis of the clean depth-0 baseline at 16K (family "clean baseline"; docs/gap1-go-stop-rules.md,
"Clean depth-0 baseline"; PROPOSED 2026-11-25, written before any L0 run). Reuses tools/stepa_analysis.py and
tools/oracle_analysis.py (pinned, unchanged). Prints AGGREGATES and anonymous task indices only (never context text,
questions, gold answers, responses or prompts).

Arms (Qwen3-4B-Instruct-2507; the 40 option-H tasks x seeds 1-4; trec_coarse 16K; 20,000-character cut; 12 turns):
  d1 = Step A (Kaggle version 7; depth 1, library prompt, sub-calls served);
  L  = v5 arm L (version 5; depth 0, the same library prompt, sub-calls advertised but blocked by the runner);
  L0 = new (depth 0; arm L's prompt with every passage about sub-calls deleted, the metadata sub-LLM sentence removed,
       and a REPL without sub-call functions);
  P  = v5 arm P (exploratory comparison only).
Reuse of d1 and L: only if the determinism sample passes. Each of the 20 sampled runs (tools/cb_runs.json; 10 d1,
10 L), re-run in the L0 session, must be identical to its source run at the results level (final response, iterations,
attempted sub-calls, score) and at the trajectory level (every root response). If any sampled run fails or is missing,
the script refuses (exit 3) and names the fallback variant (a sampled run missing before the re-run step is first
refused as incomplete, exit 2). The registered fallback is then ONE further session
with all 160 d1 runs and all 160 L0 runs (variant cb-full-d1), plus all 160 L runs if the L sample failed (variant
cb-full-d1-L); its rows are passed with --cb2 and analysed with --full (and --full-L): every compared arm except P and,
without --full-L, L then comes from that session only.
Confirmatory family "clean baseline" (separate from every other family):
  T1 (primary)   = d1 - L0: recursion together with its sub-call text against no recursion (L0 differs from L only in
                   the text and functions tied to sub-calls);
  T2 (secondary) = L - L0: the cost (or benefit) of sub-calls that are advertised but blocked.
Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip test with the task as the unit;
mean score secondary (Monte Carlo, 200,000 flips, seed 20261026). Holm over {T1, T2}: the smaller p at 0.025, the other
at 0.05 only if the first is rejected.
Use condition (G3, as Step A): T1 is read as a recursion effect only if >= 5 of the 40 tasks have >= 1 completed
sub-call in >= 2 of the 4 seeds in the d1 rows used; otherwise "availability, not use".
Exploratory (no confirmatory claim, uncorrected): L0 - P; d1 - L recomputed (Step A's test 2, for reference); process
measures per arm; arm L0's attempts to call the absent functions (REPL code blocks and runs with a NameError for one of
them, and calls written in code); results per context window (with --shard: id and context_window_id columns only).
Data rules: a run counts with its recorded score whatever its status; the first executed copy of a run id is used;
listed runs not executed are re-run in one further session (approval needed) before the analysis, which then uses
--after-rerun (re-run files appended to --cb or --cb2 with commas); without it the script refuses incomplete data
(exit 2); tasks still incomplete are excluded and reported; the analysis runs once.

Usage (from experiments/rlm-repro/):
  python3 -I -B tools/cb_analysis.py --v5 outputs/v5/results.jsonl --stepa outputs/stepA/results.jsonl \\
      --cb outputs/cb/cb/results.jsonl [--shard <validation-00003-of-00009.parquet>] [--after-rerun]
  fallback: ... --cb2 outputs/cb2/cb2/results.jsonl --full [--full-L]
Dry run (stand-in, output meaningless): --cb outputs/v5/results.jsonl,outputs/stepA/results.jsonl --l0-arm P
Exit codes: 0 done; 1 no complete task; 2 incomplete data or usage; 3 determinism check failed.
"""
import argparse, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PINNED = {"stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
          "oracle_analysis.py": "511d81fc13d45e2747c309741dee846842772fe1ed1f2803416151a9526489d9"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


for _f, _want in PINNED.items():
    if hashlib.sha256(open(os.path.join(HERE, _f), "rb").read()).hexdigest() != _want:
        raise SystemExit(f"pinned file changed: {_f}")
sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
oa = load("oracle_analysis", os.path.join(HERE, "oracle_analysis.py"))
SEEDS = sa.SEEDS
STATUS = ("Clean depth-0 baseline (family \"clean baseline\"): Qwen3-4B, trec_coarse 16K (2 context windows), 40 tasks x 4 "
          "seeds; T1 = d1 - L0 (primary), T2 = L - L0 (secondary), Holm over both.")
G3_MIN_TASKS, G3_MIN_SEEDS = 5, 2


def read_many(paths, depth, arm):
    """sa.read over several files in order; the first executed copy of a (task, seed) wins. Also the raw rows and the
    results file of each row (for its trajectory)."""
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
    t, rest = run_id.split("_d", 1)
    return t, rest.split("_s", 1)[1].split("_", 1)[0]


def traj_hash(path, run_id):
    its = oa.traj_iters(path, run_id)
    return hashlib.sha256(json.dumps([str(i.get("response")) for i in its]).encode()).hexdigest() if its else None


def sig(d):
    return d.get("response"), d.get("iterations"), d.get("subcalls_attempted"), d.get("score")


def determinism(sample, raw_new, src_new, raw_ref, ref_path):
    out = {"sampled": len(sample), "present": 0, "results_identical": 0, "trajectory_identical": 0}
    for k in sample:
        if k not in raw_new or k not in raw_ref:
            continue
        out["present"] += 1
        out["results_identical"] += sig(raw_new[k]) == sig(raw_ref[k])
        th = traj_hash(src_new[k], raw_new[k]["run_id"])
        out["trajectory_identical"] += th is not None and th == traj_hash(ref_path, raw_ref[k]["run_id"])
    out["passed"] = out["sampled"] == out["present"] == out["results_identical"] == out["trajectory_identical"]
    return out


def g3(d1, tasks):
    n = sum(sum(d1[(t, s)]["completed"] > 0 for s in SEEDS) >= G3_MIN_SEEDS for t in tasks)
    return n, n >= G3_MIN_TASKS


def strip(c):
    return {**{k: v for k, v in c.items() if not k.startswith("_")}, "p_exact": round(c["p_exact"], 6)}


READINGS = {
    ("T1", "up"): ("DETECTED INCREASE: depth 1 (recursion together with its sub-call text: sub-calls available and "
                   "working, library prompt) scores higher than a depth-0 baseline whose prompt and REPL hold no sub-calls"),
    ("T1", "down"): ("DETECTED DECREASE: recursion together with its sub-call text scores lower than the depth-0 baseline "
                     "without sub-calls"),
    ("T1", "none"): ("NOT DETECTED: no difference >= the MDE between recursion (with its sub-call text) and a no-recursion "
                     "baseline (not 'no effect')"),
    ("T2", "up"): ("DETECTED INCREASE (L > L0): the prompt that advertises sub-calls, with the calls blocked, scores higher "
                   "than the clean prompt: the deleted text helps at depth 0 although no sub-call can run"),
    ("T2", "down"): ("DETECTED DECREASE (L < L0): advertising sub-calls that are blocked costs score at depth 0"),
    ("T2", "none"): ("NOT DETECTED: no cost or benefit >= the MDE from advertising blocked sub-calls (not 'no effect')"),
}


def reading(name, c, h, use_ok=True):
    if name == "T1" and not use_ok:
        return "USE CONDITION NOT MET: availability, not use (no reading as a recursion effect)"
    if not h["rejected"]:
        return READINGS[(name, "none")]
    return READINGS[(name, "up" if c["effect_fc_points"] > 0 else "down")]


def l0_attempts(raw, keys):
    v = [raw[k] for k in keys if k in raw]
    return {"runs": len(v),
            "runs_with_name_error": sum((d.get("subcall_name_error_blocks") or 0) > 0 for d in v),
            "name_error_code_blocks": sum(d.get("subcall_name_error_blocks") or 0 for d in v),
            "name_error_iterations": sum(d.get("subcall_name_error_iters") or 0 for d in v),
            "runs_with_subcall_call_in_code": sum((d.get("code_mentions_llm_query") or 0) > 0 for d in v),
            "subcall_calls_in_code": sum(d.get("code_mentions_llm_query") or 0 for d in v),
            "subcalls_attempted_recorded": sum(d.get("subcalls_attempted") or 0 for d in v),
            "rows_without_counter": sum("subcall_name_error_blocks" not in d for d in v)}


def analyse(a):
    cb = [p for p in a.cb.split(",") if p]
    cb2 = [p for p in (a.cb2 or "").split(",") if p]
    if a.full and not cb2:
        print("FAIL: --full needs --cb2 (the fallback session's rows)", file=sys.stderr)
        return 2, None
    runs = json.load(open(a.runs))
    sD = [key_of(x) for x in runs["determinism_sample_d1"]]
    sL = [key_of(x) for x in runs["determinism_sample_L"]]
    P5, d_p = sa.read(a.v5, "0", "P")
    L5, d_l = sa.read(a.v5, "0", "L")
    D1, d_d = sa.read(a.stepa, "1", "lib")
    RL5, RD1 = oa.run_rows(a.v5, "0", "L"), oa.run_rows(a.stepa, "1", "lib")
    sDn, rawDn, srcDn, _ = read_many(cb, "1", "lib")
    sLn, rawLn, srcLn, _ = read_many(cb, "0", "L")
    L0, rawL0, srcL0, d_l0 = read_many(cb, "0", a.l0_arm)
    tasks_all = sorted({k[0] for k in P5} | {k[0] for k in L5})
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    keys_all = [(t, s) for t in tasks_all for s in SEEDS]
    det = {"d1": determinism(sD, rawDn, srcDn, RD1, a.stepa), "L": determinism(sL, rawLn, srcLn, RL5, a.v5)}
    det_ok = det["d1"]["passed"] and det["L"]["passed"]
    out = {"status": STATUS, "determinism_check": {**det, "passed": det_ok}}
    if a.full:
        F_D1, rawF_D1, _, d_fd = read_many(cb2, "1", "lib")
        F_L0, rawF_L0, srcF_L0, d_fl0 = read_many(cb2, "0", a.l0_arm)
        F_L, _, _, d_fl = read_many(cb2, "0", "L") if a.full_L else ({}, {}, {}, 0)
        d1, l0, raw_l0 = F_D1, F_L0, rawF_L0
        L = F_L if a.full_L else L5
        same = sum(k in rawL0 and sig(rawL0[k]) == sig(rawF_L0[k]) for k in rawF_L0)
        out["fallback"] = {"d1_from": "fallback session", "L_from": "fallback session" if a.full_L else "v5 (sample passed)",
                           "L0_from": "fallback session",
                           "L0_session1_rows_identical_to_fallback_rows_results_level": f"{same} of {len(rawF_L0)}"}
        missing = {"d1": sum(k not in d1 for k in keys_all), "L0": sum(k not in l0 for k in keys_all),
                   "L": sum(k not in L for k in keys_all)}
        dups = {"d1": d_fd, "L0": d_fl0, "L": d_fl if a.full_L else d_l}
    else:
        d1, l0, raw_l0, L = D1, L0, rawL0, L5
        missing = {"L0": sum(k not in l0 for k in keys_all), "sample": sum(k not in rawDn for k in sD)
                   + sum(k not in rawLn for k in sL)}
        dups = {"d1": d_d, "L0": d_l0, "L": d_l}
    if sum(missing.values()) and not a.after_rerun:
        print(json.dumps({"refused": "incomplete data; re-run the missing listed runs first (data rule), then use "
                                     "--after-rerun", "runs_missing": missing, "duplicates": dups}, indent=1))
        return 2, None
    if not a.full and not det_ok:  # after the re-run step a sampled run still missing counts as failing
        fb = "cb-full-d1-L" if not det["L"]["passed"] else "cb-full-d1"
        print(json.dumps({"refused": "determinism check failed: per the pre-registered rule the fallback session runs "
                                     f"(variant {fb}); then analyse with --cb2 ... --full"
                                     + (" --full-L" if fb == "cb-full-d1-L" else ""),
                          "determinism_check": det}, indent=1))
        return 3, None
    complete = [t for t in tasks_all if all((t, s) in r for r in (P5, L, l0, d1) for s in SEEDS)]
    if not complete:
        print("no complete tasks")
        return 1, None
    T1, T2 = sa.compare(l0, d1, complete), sa.compare(l0, L, complete)  # d1 - L0, L - L0
    for c in (T1, T2):
        c["mean_score_p_mc"] = round(sa.mc_p(c["_E"]), 6)
    holm = oa.holm([("T1", T1["p_exact"]), ("T2", T2["p_exact"])])
    n_g3, use_ok = g3(d1, complete)
    arms = {"d1": d1, "L": L, "L0": l0, "P": P5}
    keys = [(t, s) for t in complete for s in SEEDS]
    out.update({
        "data": {"tasks_complete": len(complete), "tasks_excluded": [anon[t] for t in tasks_all if t not in complete],
                 "runs_missing": missing, "duplicates": dups, "after_rerun": a.after_rerun, "full": a.full,
                 "full_L": a.full_L, "l0_arm": a.l0_arm},
        "use_condition_G3": {"tasks_with_completed_subcall_in_ge_2_seeds": n_g3, "min_tasks": G3_MIN_TASKS,
                             "met": use_ok},
        "fully_correct_points": {n: sa.fc_points(r, complete) for n, r in arms.items()},
        "fully_correct_per_seed": {n: [sum(r[(t, s)]["score"] == 1.0 for t in complete) for s in SEEDS]
                                   for n, r in arms.items()},
        "confirmatory": {
            "T1 = d1 - L0": {**strip(T1), "holm": holm["T1"], "reading": reading("T1", T1, holm["T1"], use_ok)},
            "T2 = L - L0": {**strip(T2), "holm": holm["T2"], "reading": reading("T2", T2, holm["T2"])}},
        "mde_note": sa.MDE_NOTE,
        "per_task_fc_diff_T1": {anon[t]: d for t, d in zip(complete, T1["_D"])},
        "per_task_fc_diff_T2": {anon[t]: d for t, d in zip(complete, T2["_D"])},
        "exploratory": {"L0 - P": strip(sa.compare(P5, l0, complete)),
                        "d1 - L (Step A test 2, recomputed)": strip(sa.compare(L, d1, complete)),
                        "process": {n: sa.process(r, complete) for n, r in arms.items()},
                        "L0_attempts_at_absent_functions": l0_attempts(raw_l0, keys)},
    })
    if a.shard:
        import pyarrow.parquet as pq
        tab = pq.read_table(a.shard, columns=["id", "context_window_id"]).to_pylist()
        win = {f"oolong_{r['id']}": str(r["context_window_id"]) for r in tab}
        per = {}
        for i, w in enumerate(sorted({win.get(t) for t in complete}, key=str)):
            ts = [t for t in complete if win.get(t) == w]
            per[f"window {i + 1}"] = {"tasks": len(ts), **{n: sa.fc_points(r, ts) for n, r in arms.items()},
                                      "T1": strip(sa.compare(l0, d1, ts)), "T2": strip(sa.compare(l0, L, ts))}
        out["exploratory"]["per_window"] = per
    return 0, out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--v5", required=True)
    ap.add_argument("--stepa", required=True)
    ap.add_argument("--cb", required=True, help="results.jsonl of the L0 session (re-run files appended with commas)")
    ap.add_argument("--cb2", default="", help="fallback session rows (with --full)")
    ap.add_argument("--runs", default=os.path.join(HERE, "cb_runs.json"))
    ap.add_argument("--l0-arm", default="L0", help="dry runs only: a stand-in arm for L0")
    ap.add_argument("--shard", default=None)
    ap.add_argument("--after-rerun", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--full-L", dest="full_L", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    if a.full_L and not a.full:
        print("FAIL: --full-L needs --full", file=sys.stderr)
        return 2
    code, out = analyse(a)
    if out is None:
        return code
    print(json.dumps(out, indent=1))
    for name, key in (("T1", "T1 = d1 - L0"), ("T2", "T2 = L - L0")):
        c = out["confirmatory"][key]
        print(f"{key} ({out['data']['tasks_complete']} tasks x 4 seeds): {c['effect_fc_points']:+.1f} points, {c['tasks_up']} up "
              f"/ {c['tasks_down']} down / {c['tasks_tied']} tied, exact p = {c['p_exact']:.6f}, Holm alpha "
              f"{c['holm']['alpha']:.3g} -> {c['reading']}; mean score {c['effect_mean_score_points']:+.1f}, "
              f"p = {c['mean_score_p_mc']:.6f}")
    print(f"use condition (G3): {out['use_condition_G3']['tasks_with_completed_subcall_in_ge_2_seeds']} tasks "
          f"(>= {G3_MIN_TASKS} needed): {'met' if out['use_condition_G3']['met'] else 'NOT met'}; determinism check: "
          f"{'passed' if out['determinism_check']['passed'] else 'FAILED (fallback rows used)'}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
