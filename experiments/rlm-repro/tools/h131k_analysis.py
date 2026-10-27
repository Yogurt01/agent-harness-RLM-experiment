"""Pre-registered analysis of option H at 131,072 tokens (docs/gap1-go-stop-rules.md, "Option H at 131K"; written
2026-10-27 before any H-131K run). Reuses functions of tools/stepa_analysis.py without modifying it.

Usage (from experiments/rlm-repro/):
    python -I tools/h131k_analysis.py --h131k outputs/h131k/results.jsonl
Dry run (checks that the script runs; output meaningless): v5 at 16K, arm P as a stand-in for P':
    python -I tools/h131k_analysis.py --h131k outputs/v5/results.jsonl --pclean-arm P

Confirmatory family "long input" (separate from the 16K family; Holm over its tests). Test H-131K = L − P' at depth 0,
131,072 tokens, the 40 trec_coarse 131K tasks not used in the long-input pilot, seeds 1–4: per task, fully correct
averaged over the 4 seeds; exact two-sided paired sign-flip permutation test; mean score secondary (Monte Carlo,
200,000 flips). The family has one test now; a Step A-131K test (d1 − L) is to be added to FAMILY before it runs.
Readings: detected -> the depth-0 prompt effect replicates at the papers' OOLONG length; not detected -> no effect >= the
MDE detected at 131K (model-based MDE ~13 points at 40 x 4 if the noise is as at 16K; the base rate at 131K is unknown).
Exploratory: process measures per arm; raw stdout lengths per arm; base rates per arm.
Data rules as for option H and Step A (stepa_analysis.read): a run counts with its recorded score whatever its status;
runs not executed (missing or skipped_budget) make the task incomplete (excluded and reported); the first copy of a
duplicated run id is used. Output: aggregates and anonymous task indices (t01.. by sorted task id) only.
"""
import argparse, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
sa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sa)
SEEDS = sa.SEEDS
FAMILY = ["H131K"]  # confirmatory family "long input"; Step A-131K is added here before it runs
CUTS = (2000, 5000, 8192, 20000)
MDE_NOTE = ("MDE: model-based, ~13 points at 40 tasks x 4 seeds if the noise is as at 16K (depth 0, exact permutation, "
            "80% power; results/power-mde-16k.md); the base rate and noise at 131K are unknown. Not detected means "
            "\"no effect >= the MDE detected at 131K\", not \"no effect\".")


def stdout_stats(path, arm, tasks):
    """Largest raw stdout per run (characters) and runs / tasks with >= 1 turn above each cut; numeric fields only."""
    seen, largest = set(), {}
    for line in open(path):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        key = (str(d.get("task_id")), str(d.get("seed")))
        if str(d.get("depth")) != "0" or str(d.get("arm")) != arm or key[1] not in SEEDS or key[0] not in tasks:
            continue
        if d.get("status") in (None, "", "skipped_budget") or key in seen:
            continue
        seen.add(key)
        largest[key] = max([max(t.get("stdout_chars") or [0]) for t in d.get("turn_outputs") or []] or [0])
    v = sorted(largest.values())
    if not v:
        return {"runs": 0}
    return {"runs": len(v), "largest_stdout_per_run_chars": {"median": v[len(v) // 2], "max": v[-1]},
            "runs_over_cut": {str(c): sum(x > c for x in v) for c in CUTS},
            "tasks_over_cut": {str(c): len({k[0] for k, x in largest.items() if x > c}) for c in CUTS}}


def base_rate(r, tasks):
    return {"fully_correct_points_seed_averaged": sa.fc_points(r, tasks),
            "fully_correct_per_seed": {s: sum(r[(t, s)]["score"] == 1.0 for t in tasks) for s in SEEDS},
            "mean_score_points": round(100 * sum(r[(t, s)]["score"] for t in tasks for s in SEEDS) / (len(SEEDS) * len(tasks)), 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--h131k", required=True)
    ap.add_argument("--pclean-arm", default="Pc")
    ap.add_argument("--l-arm", default="L")
    a = ap.parse_args()
    PC, dPC = sa.read(a.h131k, "0", a.pclean_arm)
    L, dL = sa.read(a.h131k, "0", a.l_arm)
    tasks_all = sorted({k[0] for r in (PC, L) for k in r})
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    complete = [t for t in tasks_all if all((t, s) in r for r in (PC, L) for s in SEEDS)]
    if not complete:
        print("no complete tasks"); return 1
    strip = lambda c: {k: (round(v, 6) if k == "p_exact" else v) for k, v in c.items() if not k.startswith("_")}

    t1 = sa.compare(PC, L, complete)  # confirmatory test H-131K: L − P'
    pvals = {"H131K": t1["p_exact"]}
    tests = sorted(((n, pvals[n]) for n in FAMILY), key=lambda x: x[1])
    holm, alive = {}, True
    for i, (name, p) in enumerate(tests):
        alpha_i = 0.05 / (len(tests) - i)
        rej = alive and p < alpha_i
        holm[name] = {"p": round(p, 6), "rank": i + 1, "alpha": round(alpha_i, 6), "rejected": rej}
        alive = rej
    detected = holm["H131K"]["rejected"]
    if not detected:
        reading = "not detected: no depth-0 prompt effect >= the MDE detected at 131K"
    elif t1["effect_fc_points"] > 0:
        reading = "detected, L > P': the depth-0 prompt effect replicates at the papers' OOLONG length (131K)"
    else:
        reading = "detected, L < P': opposite in sign to the 16K effect; not covered by the pre-registered readings; report as found"
    rep = {
        "tasks_complete": len(complete), "tasks_incomplete": [anon[t] for t in tasks_all if t not in complete],
        "duplicate_runs_ignored": {"Pclean": dPC, "L": dL},
        "confirmatory_H131K_L_minus_Pclean": {**strip(t1), "p_mean_score_monte_carlo": round(sa.mc_p(t1["_E"]), 6),
                                               "tasks_up_ids": [anon[t] for t, d in zip(complete, t1["_D"]) if d > 0],
                                               "tasks_down_ids": [anon[t] for t, d in zip(complete, t1["_D"]) if d < 0]},
        "holm_family_long_input": holm,
        "pre_registered_reading": {"detected": detected, "reading": reading},
        "mde_note": MDE_NOTE,
        "exploratory": {"base_rate_Pclean": base_rate(PC, complete), "base_rate_L": base_rate(L, complete),
                        "process_Pclean": sa.process(PC, complete), "process_L": sa.process(L, complete),
                        "raw_stdout_Pclean": stdout_stats(a.h131k, a.pclean_arm, set(complete)),
                        "raw_stdout_L": stdout_stats(a.h131k, a.l_arm, set(complete))},
    }
    print(json.dumps(rep, indent=1))
    print(f"\nConfirmatory test H-131K (L - P', {len(complete)} tasks x 4 seeds): effect {t1['effect_fc_points']:+.1f} points, "
          f"exact p = {t1['p_exact']:.4f}, Holm rank {holm['H131K']['rank']} alpha {holm['H131K']['alpha']:.4f} -> "
          + ("DETECTED" if detected else "NOT DETECTED") + f"; reading: {reading}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
