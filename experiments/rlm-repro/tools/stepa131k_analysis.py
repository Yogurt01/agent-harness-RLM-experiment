"""Pre-registered analysis of Step A at 131,072 tokens (docs/gap1-go-stop-rules.md, "Step A at 131K"; written
2026-10-28 before any Step A-131K run). Reuses functions of tools/stepa_analysis.py and tools/h131k_exploratory.py
logic without modifying them.

Usage (from experiments/rlm-repro/):
    python -I tools/stepa131k_analysis.py --d0 outputs/h131k/results.jsonl,outputs/h131k_fillin/results.jsonl \
        --d1 outputs/stepA131k/results.jsonl [--after-rerun]
Dry run (checks that the script runs; output meaningless): H-131K arm L as d0, its arm P' as a stand-in for depth 1:
    python -I tools/stepa131k_analysis.py --d0 outputs/h131k/results.jsonl --d1 outputs/h131k/results.jsonl \
        --d1-depth 0 --d1-arm Pc --after-rerun

Confirmatory test Step A-131K: Δ_L = d1 − d0(L) at 131K, the 40 H-131K tasks (tools/oolong_pick_h131k.json), seeds 1–4;
d0(L) = arm L of H-131K plus the fill-in runs. Per task, fully correct averaged over the 4 seeds; exact two-sided paired
sign-flip permutation test; mean score secondary (Monte Carlo, 200,000 flips).
Multiplicity: Holm over the "long input" family {H-131K (p = 0.104832, fixed: the confirmatory 35-task result),
Step A-131K}. Step A-131K is detected only if p < 0.025 (rank 1); otherwise nothing is rejected.
G3 (approved): Δ_L is read as a recursion effect only if >= 5 of the 40 tasks have >= 1 completed sub-call in >= 2 of the
4 seeds; otherwise "availability, not use".
Data rule: runs not executed are re-run in the next session BEFORE any Step A-131K analysis; the analysis runs once, on
complete data or after that single re-run (--after-rerun); remaining incomplete tasks are excluded and reported. Without
--after-rerun the script refuses to analyse incomplete data. A run counts with its recorded score whatever its status;
the first executed copy of a run id is used (files are read in the order given).
Exploratory: Δ_P' = d1 − d0(P'); process measures; sub-call statistics and error records; raw-stdout binding counts
(cuts that remove more than 10 characters in >= 1 turn).
Output: aggregates and anonymous task indices (t01–t40 over the 40 pre-registered tasks, by sorted id) only.
"""
import argparse, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
sa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sa)
SEEDS = sa.SEEDS
P_H131K = 0.104832  # confirmatory H-131K (35 tasks), results/h131k.md
G3_MIN_TASKS, G3_MIN_SEEDS = 5, 2
CUTS = (2000, 5000, 8192, 20000)
MIN_REMOVED = 10


def read_many(paths, depth, arm):
    runs, dup = {}, 0
    for p in paths:
        r, d = sa.read(p, depth, arm)
        dup += d
        for k, v in r.items():
            if k in runs:
                dup += 1
            else:
                runs[k] = v
    return runs, dup


def rows_of(paths, depth, arm, tasks):
    """First executed row per (task, seed); numeric and record fields only are used by the callers."""
    out = {}
    for p in paths:
        for line in open(p):
            d = json.loads(line)
            k = (str(d.get("task_id")), str(d.get("seed")))
            if str(d.get("depth")) != depth or str(d.get("arm")) != arm or k[1] not in SEEDS or k[0] not in tasks:
                continue
            if d.get("status") in (None, "", "skipped_budget") or k in out:
                continue
            out[k] = d
    return out


def binding(rows):
    res = {}
    for c in CUTS:
        hit = [k for k, d in rows.items()
               if any(max(t.get("stdout_chars") or [0]) - (c - 1) > MIN_REMOVED for t in d.get("turn_outputs") or [])]
        res[str(c)] = {"tasks": len({k[0] for k in hit}), "runs": len(hit)}
    return res


def subcall_stats(rows, tasks):
    errs = Counter()
    for d in rows.values():
        for e in (d.get("subcall_error_exceptions") or []) + (d.get("subcall_error_strings") or []):
            errs[(e.get("where", ""), e.get("exc_type", ""), (e.get("text") or "")[:200])] += e.get("count", 1)
    per_run = sorted(d.get("subcalls_attempted") or 0 for d in rows.values())
    return {"attempted": sum(d.get("subcalls_attempted") or 0 for d in rows.values()),
            "completed": sum(d.get("subcalls_completed") or 0 for d in rows.values()),
            "failed": sum(d.get("subcalls_failed") or 0 for d in rows.values()),
            "runs_with_completed": sum((d.get("subcalls_completed") or 0) > 0 for d in rows.values()),
            "runs_with_failed": sum((d.get("subcalls_failed") or 0) > 0 for d in rows.values()),
            "attempted_per_run": {"median": per_run[len(per_run) // 2] if per_run else 0, "max": per_run[-1] if per_run else 0},
            "tasks_never_subcalling": sum(all((rows.get((t, s)) or {}).get("subcalls_attempted", 0) == 0 for s in SEEDS) for t in tasks),
            "context_overflow_runs": sum(bool(d.get("context_overflow")) for d in rows.values()),
            "error_records": [{"where": w, "exc_type": x, "text": t, "count": n} for (w, x, t), n in sorted(errs.items())]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--d0", required=True, help="comma-separated results.jsonl of H-131K and the fill-in runs")
    ap.add_argument("--d1", required=True)
    ap.add_argument("--d1-depth", default="1")
    ap.add_argument("--d1-arm", default="lib")
    ap.add_argument("--pick", default=os.path.join(HERE, "oolong_pick_h131k.json"))
    ap.add_argument("--after-rerun", action="store_true", help="the single re-run of unexecuted runs has been done")
    a = ap.parse_args()
    d0 = [p for p in a.d0.split(",") if p]
    tasks_all = [f"oolong_{i}" for i in sorted(json.load(open(a.pick))["h131k_40"])]
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    L, dL = read_many(d0, "0", "L")
    PC, dPC = read_many(d0, "0", "Pc")
    D1, dD1 = read_many([a.d1], a.d1_depth, a.d1_arm)
    complete = [t for t in tasks_all if all((t, s) in r for r in (L, D1) for s in SEEDS)]
    missing = {"d1": sum((t, s) not in D1 for t in tasks_all for s in SEEDS),
               "d0_L": sum((t, s) not in L for t in tasks_all for s in SEEDS),
               "d0_Pclean": sum((t, s) not in PC for t in tasks_all for s in SEEDS)}
    incomplete = [anon[t] for t in tasks_all if t not in complete]
    if incomplete and not a.after_rerun:
        print(json.dumps({"refused": "incomplete data; re-run the unexecuted runs first (data rule), then use --after-rerun",
                          "runs_missing": missing, "tasks_incomplete": incomplete}, indent=1))
        return 2
    if not complete:
        print("no complete tasks"); return 1
    strip = lambda c: {k: (round(v, 6) if k == "p_exact" else v) for k, v in c.items() if not k.startswith("_")}

    t = sa.compare(L, D1, complete)  # confirmatory Step A-131K: d1 − d0(L)
    tests = sorted([("H131K", P_H131K), ("StepA131K", t["p_exact"])], key=lambda x: x[1])
    holm, alive = {}, True
    for i, (name, p) in enumerate(tests):
        alpha_i = 0.05 / (2 - i)
        rej = alive and p < alpha_i
        holm[name] = {"p": round(p, 6), "rank": i + 1, "alpha": round(alpha_i, 6), "rejected": rej}
        alive = rej
    detected = holm["StepA131K"]["rejected"]
    g3_tasks = sum(sum(D1[(x, s)]["completed"] > 0 for s in SEEDS) >= G3_MIN_SEEDS for x in complete)
    g3 = g3_tasks >= G3_MIN_TASKS
    kind = "recursion effect" if g3 else "availability, not use"
    reading = (f"detected ({'d1 > L' if t['effect_fc_points'] > 0 else 'd1 < L'}), read as {kind}" if detected
               else f"not detected (no effect >= the MDE detected), read as {kind}")
    pc_complete = [x for x in complete if all((x, s) in PC for s in SEEDS)]
    dpc = sa.compare(PC, D1, pc_complete) if pc_complete else None
    rows_d1 = rows_of([a.d1], a.d1_depth, a.d1_arm, set(complete))
    rep = {
        "tasks_preregistered": len(tasks_all), "tasks_complete": len(complete), "tasks_incomplete": incomplete,
        "runs_missing": missing, "after_rerun": a.after_rerun,
        "duplicate_runs_ignored": {"d0_L": dL, "d0_Pclean": dPC, "d1": dD1},
        "fully_correct_points_seed_averaged": {"d0(P')": sa.fc_points(PC, pc_complete) if pc_complete else None,
                                               "d0(L)": sa.fc_points(L, complete), "d1": sa.fc_points(D1, complete)},
        "d1_fully_correct_per_seed": {s: sum(D1[(x, s)]["score"] == 1.0 for x in complete) for s in SEEDS},
        "confirmatory_StepA131K_d1_minus_L": {**strip(t), "p_mean_score_monte_carlo": round(sa.mc_p(t["_E"]), 6),
                                              "tasks_up_ids": [anon[x] for x, d in zip(complete, t["_D"]) if d > 0],
                                              "tasks_down_ids": [anon[x] for x, d in zip(complete, t["_D"]) if d < 0]},
        "holm_family_long_input": holm,
        "G3": {"tasks_with_completed_subcall_in_>=2_of_4_seeds": g3_tasks, "threshold": G3_MIN_TASKS, "passed": g3},
        "pre_registered_reading": {"detected": detected, "reading": reading},
        "mde_note": sa.MDE_NOTE,
        "exploratory": {
            "delta_Pclean = d1 - d0(P')": ({**strip(dpc), "tasks": len(pc_complete)} if dpc else None),
            "process_d0_Pclean": sa.process(PC, pc_complete) if pc_complete else None,
            "process_d0_L": sa.process(L, complete), "process_d1": sa.process(D1, complete),
            "subcalls_d1": subcall_stats(rows_d1, complete),
            "binding_removes_over_10_chars": {"d0_Pclean": binding(rows_of(d0, "0", "Pc", set(pc_complete))),
                                              "d0_L": binding(rows_of(d0, "0", "L", set(complete))),
                                              "d1": binding(rows_d1)}},
    }
    print(json.dumps(rep, indent=1))
    print(f"\nConfirmatory test Step A-131K (d1 - d0(L), {len(complete)} tasks x 4 seeds): effect {t['effect_fc_points']:+.1f} "
          f"points, exact p = {t['p_exact']:.4f}, Holm rank {holm['StepA131K']['rank']} alpha {holm['StepA131K']['alpha']:.4f} -> "
          + ("DETECTED" if detected else "NOT DETECTED") + f"; G3: {g3_tasks} tasks -> {kind}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
