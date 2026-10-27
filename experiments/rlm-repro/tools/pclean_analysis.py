"""Pre-registered analysis of arm P' ("P-clean"; docs/gap1-go-stop-rules.md, "Arm P' pre-registration"; written
2026-10-27 before any P' run). Reuses functions of tools/stepa_analysis.py without modifying it.

Usage (from experiments/rlm-repro/):
    python -I tools/pclean_analysis.py --v5 outputs/v5/results.jsonl --stepa outputs/stepA/results.jsonl \
        --pclean outputs/pclean/results.jsonl
Dry run (checks that the script runs; output meaningless): arm L of v5 as a stand-in for P':
    python -I tools/pclean_analysis.py --v5 outputs/v5/results.jsonl --stepa outputs/stepA/results.jsonl \
        --pclean outputs/v5/results.jsonl --pclean-arm L

Confirmatory test 3: P' − P (control = arm P of v5, same 40 tasks and seeds 1–4). Per task, fully correct averaged over
the 4 seeds; exact two-sided paired sign-flip permutation test; mean score secondary (Monte Carlo, 200,000 flips).
Multiplicity: Holm over the three confirmatory tests (G2 = L − P, Step A = d1 − d0(L), both recomputed here; P' − P).
Pre-registered reading: not detected -> the metadata sub-LLM sentence does not explain the L − P gap at >= ~13 points
(MDE; a smaller effect may go undetected); detected with P' > P -> the implementation detail contributes, P' becomes
the more faithful depth-0 baseline, and Δ_P' = d1 − d0(P') is reported as EXPLORATORY.
Exploratory: L − P', Δ_P' = d1 − d0(P'), process measures per arm (P, P', L, d1).
Data rules as for option H and Step A (stepa_analysis.read): a run counts with its recorded score whatever its status;
runs not executed make the task incomplete (excluded and reported); first copy of a duplicated run id is used.
Output: aggregates and anonymous task indices only.
"""
import argparse, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
sa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sa)
SEEDS = sa.SEEDS
MDE_NOTE = ("MDE: ~13 points at 40 tasks x 4 seeds (depth 0, exact permutation, 80% power; results/power-mde-16k.md); "
            "a smaller effect of the metadata sentence may go undetected. Not detected means \"no effect >= ~13 points "
            "detected\", not \"no effect\".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v5", required=True)
    ap.add_argument("--stepa", required=True)
    ap.add_argument("--pclean", required=True)
    ap.add_argument("--pclean-arm", default="Pc")
    a = ap.parse_args()
    P, dP = sa.read(a.v5, "0", "P")
    L, dL = sa.read(a.v5, "0", "L")
    D1, d1 = sa.read(a.stepa, "1", "lib")
    PC, dPC = sa.read(a.pclean, "0", a.pclean_arm)
    tasks_all = sorted({k[0] for r in (P, L, D1, PC) for k in r})
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    complete = [t for t in tasks_all if all((t, s) in r for r in (P, L, D1, PC) for s in SEEDS)]
    if not complete:
        print("no complete tasks"); return 1
    strip = lambda c: {k: (round(v, 6) if k == "p_exact" else v) for k, v in c.items() if not k.startswith("_")}

    t3 = sa.compare(P, PC, complete)          # confirmatory test 3: P' − P
    g2 = sa.compare(P, L, complete)           # confirmatory test 1 (recomputed)
    sta = sa.compare(L, D1, complete)         # confirmatory test 2 (recomputed)
    tests = sorted([("G2", g2["p_exact"]), ("StepA", sta["p_exact"]), ("Pclean", t3["p_exact"])], key=lambda x: x[1])
    holm, alive = {}, True
    for i, (name, p) in enumerate(tests):
        alpha_i = 0.05 / (3 - i)
        rej = alive and p < alpha_i
        holm[name] = {"p": round(p, 6), "rank": i + 1, "alpha": round(alpha_i, 6), "rejected": rej}
        alive = rej
    detected = holm["Pclean"]["rejected"]
    direction = "P' > P" if t3["effect_fc_points"] > 0 else ("P' < P" if t3["effect_fc_points"] < 0 else "none")
    if not detected:
        reading = "not detected: the metadata sub-LLM sentence does not explain the L - P gap at >= ~13 points"
    elif t3["effect_fc_points"] > 0:
        reading = "detected, P' > P: the implementation detail contributes; P' is the more faithful depth-0 baseline"
    else:
        reading = "detected, P' < P: not covered by the pre-registered readings; report as found"
    lp = sa.compare(PC, L, complete)          # exploratory: L − P'
    dpc = sa.compare(PC, D1, complete)        # exploratory: Δ_P' = d1 − d0(P')
    pick = json.load(open(os.path.join(HERE, "oolong_pick_v5.json")))
    subsets = {"original_20": {f"oolong_{i}" for i in pick["current_20"]}, "new_20": {f"oolong_{i}" for i in pick["new_20"]}}
    per_subset = {}
    for name, ts in subsets.items():
        tt = [t for t in complete if t in ts]
        c = sa.compare(P, PC, tt)
        per_subset[name] = {"tasks": len(tt), "P_points": sa.fc_points(P, tt), "Pclean_points": sa.fc_points(PC, tt),
                            "Pclean_minus_P": c["effect_fc_points"], "up": c["tasks_up"], "down": c["tasks_down"]}
    rep = {
        "tasks_complete": len(complete), "tasks_incomplete": [anon[t] for t in tasks_all if t not in complete],
        "duplicate_runs_ignored": {"v5_P": dP, "v5_L": dL, "stepA": d1, "pclean": dPC},
        "fully_correct_points_seed_averaged": {"P (v5)": sa.fc_points(P, complete), "P' (P-clean)": sa.fc_points(PC, complete),
                                               "L (v5)": sa.fc_points(L, complete), "d1 (Step A)": sa.fc_points(D1, complete)},
        "fully_correct_per_seed_Pclean": {s: sum(PC[(t, s)]["score"] == 1.0 for t in complete) for s in SEEDS},
        "confirmatory_test_3_Pclean_minus_P": {**strip(t3), "p_mean_score_monte_carlo": round(sa.mc_p(t3["_E"]), 6),
                                               "tasks_up_ids": [anon[t] for t, d in zip(complete, t3["_D"]) if d > 0],
                                               "tasks_down_ids": [anon[t] for t, d in zip(complete, t3["_D"]) if d < 0]},
        "recomputed": {"G2_L_minus_P": strip(g2), "StepA_d1_minus_L": strip(sta)},
        "holm_over_three": holm,
        "pre_registered_reading": {"detected": detected, "direction": direction, "reading": reading},
        "mde_note": MDE_NOTE,
        "exploratory": {"L_minus_Pclean": strip(lp), "delta_Pclean = d1 - d0(P')": strip(dpc),
                        "per_subset_Pclean_minus_P": per_subset,
                        "process_P": sa.process(P, complete), "process_Pclean": sa.process(PC, complete),
                        "process_L": sa.process(L, complete), "process_d1": sa.process(D1, complete)},
    }
    print(json.dumps(rep, indent=1))
    print(f"\nConfirmatory test 3 (P' - P, {len(complete)} tasks x 4 seeds): effect {t3['effect_fc_points']:+.1f} points, "
          f"exact p = {t3['p_exact']:.4f}, Holm rank {holm['Pclean']['rank']} alpha {holm['Pclean']['alpha']:.4f} -> "
          + ("DETECTED" if detected else "NOT DETECTED") + f"; reading: {reading}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
