"""Pre-registered analysis of Step A (docs/gap1-go-stop-rules.md, "Step A pre-registration"; written 2026-10-27 before
any Step A run).

Usage (from experiments/rlm-repro/):
    python -I tools/stepa_analysis.py --v5 outputs/v5/results.jsonl --stepa outputs/stepA/results.jsonl
Dry run (checks that the script runs; the output is meaningless): arm L of v5 as a stand-in for depth 1:
    python -I tools/stepa_analysis.py --v5 outputs/v5/results.jsonl --stepa outputs/v5/results.jsonl --stepa-depth 0 --stepa-arm L

Confirmatory test 2: Δ_L = d1 − d0(L), d0(L) = arm L of v5 (same 40 tasks, seeds 1–4). Per task, fully correct averaged
over the seeds; exact two-sided paired sign-flip permutation test of the sum of per-task differences. Multiplicity: Holm
over the two confirmatory tests (G2 = v5 L − P, recomputed here from v5; Step A): the smaller p is tested at 0.025, the
other at 0.05 (only if the first is rejected). Secondary: the same with mean score (Monte Carlo, 200,000 sign flips).
G3 (approved): Δ_L is read as a recursion effect only if >= 5 of the 40 tasks have >= 1 completed sub-call in >= 2 of the
4 seeds; otherwise it is reported as "availability, not use".
Exploratory (no confirmatory claim): Δ_P = d1 − d0(P) (Δ_P − Δ_L = d0(L) − d0(P) = +16.9 by construction); process
measures per depth; sub-call statistics per task and seed; per-subset results (original 20 / new 20 tasks).
Data rules (as for option H): only run_id, task_id, depth, status, arm, seed, score and numeric process fields are read;
a run counts with its recorded score whatever its status (a timeout counts as recorded); runs not executed (missing or
skipped_budget) make the task incomplete and it is excluded and reported; the first executed copy of a duplicated run id
is used. Output: aggregates and anonymous task indices (t01.. by sorted task id) only.
"""
import argparse, json, math, random, sys
from collections import defaultdict

SEEDS = ["1", "2", "3", "4"]
MDE_NOTE = ("MDE caveat: depth-1 noise is unknown (no reliable earlier depth-1 data); if it equals depth-0 noise, the "
            "model-based MDE at 40 tasks x 4 seeds is ~13 points (results/power-mde-16k.md). A non-significant result means "
            "\"no effect >= the MDE detected\", not \"no effect\".")


def read(path, depth, arm):
    runs, dup = {}, 0
    for line in open(path):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if str(d.get("depth")) != depth or str(d.get("arm")) != arm or str(d.get("seed")) not in SEEDS:
            continue
        if d.get("status") in (None, "", "skipped_budget"):
            continue
        key = (str(d["task_id"]), str(d["seed"]))
        if key in runs:
            dup += 1
            continue
        printed = [sum(t.get("block_chars", [])) for t in (d.get("turn_outputs") or [])]
        runs[key] = {"score": float(d.get("score") or 0.0), "status": d.get("status"),
                     "attempted": d.get("subcalls_attempted") or 0, "completed": d.get("subcalls_completed") or 0,
                     "failed": d.get("subcalls_failed") or 0, "blocked": d.get("subcalls_blocked") or 0,
                     "turns": d.get("iterations") or 0, "ran_out": d.get("ended_by") == "default_answer",
                     "timeout": d.get("status") == "TimeoutExceededError", "secs": d.get("wall_secs") or 0.0,
                     "chars": sum(printed) / len(printed) if printed else 0.0,
                     "tb_removed": d.get("eventloop_tracebacks_removed") or 0, "tb_kept": d.get("eventloop_tracebacks_kept") or 0}
    return runs, dup


def exact_p(D):
    t = abs(sum(D))
    dist = {0: 1.0}
    for m in (abs(x) for x in D if x):
        nd = defaultdict(float)
        for s, p in dist.items():
            nd[s + m] += p / 2
            nd[s - m] += p / 2
        dist = nd
    return min(1.0, sum(p for s, p in dist.items() if abs(s) >= t))


def mc_p(E, perms=200000, seed=20261026):
    e = [x for x in E if abs(x) > 1e-12]
    if not e:
        return 1.0
    rng, t, ge = random.Random(seed), abs(sum(e)) - 1e-12, 0
    for _ in range(perms):
        ge += abs(sum(x if rng.random() < 0.5 else -x for x in e)) >= t
    return (1 + ge) / (perms + 1)


def compare(a, b, tasks):
    """Seed-averaged fully correct and mean score, b minus a, per task; exact test on fully correct."""
    D = [sum(b[(t, s)]["score"] == 1.0 for s in SEEDS) - sum(a[(t, s)]["score"] == 1.0 for s in SEEDS) for t in tasks]
    E = [(sum(b[(t, s)]["score"] for s in SEEDS) - sum(a[(t, s)]["score"] for s in SEEDS)) / len(SEEDS) for t in tasks]
    n = len(tasks)
    return {"effect_fc_points": round(100 * sum(D) / (len(SEEDS) * n), 1), "tasks_up": sum(x > 0 for x in D),
            "tasks_down": sum(x < 0 for x in D), "tasks_tied": sum(x == 0 for x in D), "p_exact": exact_p(D),
            "effect_mean_score_points": round(100 * sum(E) / n, 1), "_D": D, "_E": E}


def fc_points(r, tasks):
    return round(100 * sum(r[(t, s)]["score"] == 1.0 for t in tasks for s in SEEDS) / (len(SEEDS) * len(tasks)), 1)


def process(r, tasks):
    v = [r[(t, s)] for t in tasks for s in SEEDS]
    n = len(v)
    return {"runs": n, "status_not_ok": sum(x["status"] != "ok" for x in v), "mean_turns": round(sum(x["turns"] for x in v) / n, 2),
            "timeouts": sum(x["timeout"] for x in v), "ran_out_of_turns": sum(x["ran_out"] for x in v),
            "mean_chars_printed_per_turn": round(sum(x["chars"] for x in v) / n, 1),
            "mean_secs_per_run": round(sum(x["secs"] for x in v) / n, 1), "max_secs_per_run": max(x["secs"] for x in v),
            "subcalls_attempted": sum(x["attempted"] for x in v), "subcalls_completed": sum(x["completed"] for x in v),
            "subcalls_failed": sum(x["failed"] for x in v), "subcalls_blocked": sum(x["blocked"] for x in v),
            "runs_with_completed_subcall": sum(x["completed"] > 0 for x in v),
            "eventloop_tracebacks_removed": sum(x["tb_removed"] for x in v), "eventloop_tracebacks_kept": sum(x["tb_kept"] for x in v)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v5", required=True)
    ap.add_argument("--stepa", required=True)
    ap.add_argument("--stepa-depth", default="1")
    ap.add_argument("--stepa-arm", default="lib")
    ap.add_argument("--pick", default="tools/oolong_pick_v5.json")
    ap.add_argument("--json")
    a = ap.parse_args()
    P, dP = read(a.v5, "0", "P")
    L, dL = read(a.v5, "0", "L")
    D1, d1 = read(a.stepa, a.stepa_depth, a.stepa_arm)
    tasks_all = sorted({k[0] for k in list(P) + list(L) + list(D1)})
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    complete = [t for t in tasks_all if all((t, s) in r for r in (P, L, D1) for s in SEEDS)]
    incomplete = [anon[t] for t in tasks_all if t not in complete]
    if not complete:
        print("no complete tasks"); return 1

    g2 = compare(P, L, complete)        # confirmatory test 1 (G2), recomputed from v5
    sa = compare(L, D1, complete)       # confirmatory test 2: Δ_L = d1 − d0(L)
    # Holm over the two confirmatory tests
    tests = sorted([("G2", g2["p_exact"]), ("StepA", sa["p_exact"])], key=lambda x: x[1])
    holm, alive = {}, True
    for i, (name, p) in enumerate(tests):
        alpha_i = 0.05 / (2 - i)
        rej = alive and p < alpha_i
        holm[name] = {"p": round(p, 6), "alpha": alpha_i, "rejected": rej}
        alive = rej
    sa_mean_p = mc_p(sa["_E"])
    # G3: tasks with >= 1 completed sub-call in >= 2 of 4 seeds
    g3_tasks = [t for t in complete if sum(D1[(t, s)]["completed"] > 0 for s in SEEDS) >= 2]
    g3_pass = len(g3_tasks) >= 5
    # exploratory
    dp = compare(P, D1, complete)
    pick = json.load(open(a.pick))
    subsets = {"original_20": {f"oolong_{i}" for i in pick["current_20"]}, "new_20": {f"oolong_{i}" for i in pick["new_20"]}}
    per_subset = {}
    for name, ts in subsets.items():
        tt = [t for t in complete if t in ts]
        if tt:
            c = compare(L, D1, tt)
            per_subset[name] = {"tasks": len(tt), "d0_L_points": fc_points(L, tt), "d1_points": fc_points(D1, tt),
                                "delta_L_points": c["effect_fc_points"], "up": c["tasks_up"], "down": c["tasks_down"]}
    subcalls_per_task_seed = {anon[t]: {s: [D1[(t, s)]["attempted"], D1[(t, s)]["completed"], D1[(t, s)]["failed"]] for s in SEEDS}
                              for t in complete}
    strip = lambda c: {k: (round(v, 6) if k == "p_exact" else v) for k, v in c.items() if not k.startswith("_")}
    rep = {
        "tasks_complete": len(complete), "tasks_incomplete": incomplete,
        "duplicate_runs_ignored": {"v5_P": dP, "v5_L": dL, "stepA": d1},
        "fully_correct_points_seed_averaged": {"d0_P (v5)": fc_points(P, complete), "d0_L (v5)": fc_points(L, complete),
                                               "d1 (Step A)": fc_points(D1, complete)},
        "fully_correct_per_seed_d1": {s: sum(D1[(t, s)]["score"] == 1.0 for t in complete) for s in SEEDS},
        "confirmatory_test_2_delta_L": {**strip(sa), "p_mean_score_monte_carlo": round(sa_mean_p, 6),
                                        "tasks_up_ids": [anon[t] for t, d in zip(complete, sa["_D"]) if d > 0],
                                        "tasks_down_ids": [anon[t] for t, d in zip(complete, sa["_D"]) if d < 0]},
        "confirmatory_test_1_G2_recomputed": strip(g2),
        "holm": holm,
        "G3": {"tasks_with_completed_subcall_in_ge_2_of_4_seeds": len(g3_tasks), "threshold": 5, "passed": g3_pass,
               "reading": "recursion effect" if g3_pass else "availability, not use"},
        "mde_caveat": MDE_NOTE,
        "exploratory": {"delta_P = d1 - d0(P)": strip(dp),
                        "identity_check_deltaP_minus_deltaL_points": round(dp["effect_fc_points"] - sa["effect_fc_points"], 1),
                        "process_d0_P": process(P, complete), "process_d0_L": process(L, complete), "process_d1": process(D1, complete),
                        "per_subset": per_subset,
                        "subcalls_per_task_seed_[attempted,completed,failed]": subcalls_per_task_seed},
    }
    print(json.dumps(rep, indent=1))
    detected = holm["StepA"]["rejected"]
    print(f"\nConfirmatory test 2 (Δ_L = d1 − d0(L), {len(complete)} tasks x 4 seeds): effect {sa['effect_fc_points']:+.1f} points, "
          f"exact p = {sa['p_exact']:.4f}, Holm alpha {holm['StepA']['alpha']} -> "
          + ("EFFECT DETECTED" if detected else "NOT DETECTED (no effect >= the MDE detected; not 'no effect')")
          + f"; G3: {len(g3_tasks)} tasks -> " + ("recursion effect" if g3_pass else "availability, not use"))
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
