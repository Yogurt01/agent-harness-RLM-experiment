"""Pre-registered analysis of option H (docs/gap1-go-stop-rules.md G1/G2; written 2026-10-26, before any run).

Usage (from experiments/rlm-repro/):
    python -I tools/h_analysis.py outputs/v5/results.jsonl [more results.jsonl ...]
        [--arm-key arm --control P --treat L --seeds 1,2,3,4 --depth 0 --perms 200000 --json out.json]
Dry run on v4 data (truncation limit as the "arm"):
    python -I tools/h_analysis.py outputs/v4/metrics.csv --arm-key trunc_limit --control 20000 --treat 500 --seeds 1,2

Confirmatory test (G2, the single confirmatory test of Gap 1 at 16K):
    per task i, fc_i(arm) = mean over seeds of 1[score == 1.0]; d_i = fc_i(treat) - fc_i(control);
    exact two-sided paired sign-flip permutation test of sum_i d_i (all 2^n sign patterns of the non-zero d_i,
    computed exactly by convolution); effect detected iff p < 0.05.
Secondary: the same with per-task seed-averaged mean score; Monte Carlo sign flips (fixed RNG seed 20261026).
Data rules: only the fields run_id, task_id, depth, status, arm / trunc_limit, seed, score are read. A run
counts with its recorded score whatever its status (an error is a run outcome). Runs never executed
(missing or status skipped_budget) make the task incomplete; incomplete tasks are excluded and reported.
If a run id appears more than once, the first executed copy is used and the duplicates are reported.
Output: aggregates and anonymous task indices only (t01.. by sorted task id); no task text, answers or prompts.
"""
import argparse, csv, json, math, random, sys
from collections import defaultdict

FIELDS = ("run_id", "task_id", "depth", "status", "arm", "trunc_limit", "seed", "score")
MDE_NOTE = ("model-based MDE at 40 tasks x 4 seeds: ~13 points (exact permutation, 80% power, two-sided 0.05; "
            "results/power-mde-16k.md). A non-significant result means \"no effect >= ~13 points detected\", "
            "not \"no effect\".")


def read_rows(path):
    if path.endswith(".csv"):
        with open(path, newline="") as fh:
            rd = csv.reader(fh)
            hdr = next(rd)
            idx = {k: hdr.index(k) for k in FIELDS if k in hdr}
            for r in rd:
                yield {k: r[i] for k, i in idx.items()}
    else:
        for line in open(path):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            yield {k: d.get(k) for k in FIELDS}


def exact_signflip_p(int_diffs):
    """P(|T| >= |t_obs|) under random sign flips of the integer differences (two-sided, exact)."""
    t = abs(sum(int_diffs))
    dist = {0: 1.0}
    for m in (abs(x) for x in int_diffs if x):
        nd = defaultdict(float)
        for s, p in dist.items():
            nd[s + m] += p / 2
            nd[s - m] += p / 2
        dist = nd
    return min(1.0, sum(p for s, p in dist.items() if abs(s) >= t))


def mc_signflip_p(diffs, perms, seed=20261026):
    d = [x for x in diffs if abs(x) > 1e-12]
    if not d:
        return 1.0, 0.0
    rng = random.Random(seed)
    t = abs(sum(d)) - 1e-12
    ge = 0
    for _ in range(perms):
        if abs(sum(x if rng.random() < 0.5 else -x for x in d)) >= t:
            ge += 1
    p = (1 + ge) / (perms + 1)
    return p, math.sqrt(p * (1 - p) / perms)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--arm-key", default="arm")
    ap.add_argument("--control", default="P")
    ap.add_argument("--treat", default="L")
    ap.add_argument("--seeds", default="1,2,3,4")
    ap.add_argument("--depth", default="0")
    ap.add_argument("--perms", type=int, default=200000)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--json")
    a = ap.parse_args()
    seeds = [s.strip() for s in a.seeds.split(",")]
    arms = (a.control, a.treat)

    runs, dup = {}, 0
    for path in a.paths:
        for r in read_rows(path):
            if str(r.get("depth")) != a.depth or str(r.get(a.arm_key)) not in arms:
                continue
            if str(r.get("seed")) not in seeds or r.get("status") in (None, "", "skipped_budget"):
                continue
            key = (str(r["task_id"]), str(r[a.arm_key]), str(r["seed"]))
            if key in runs:
                dup += 1
                continue
            runs[key] = {"score": float(r["score"] or 0.0), "status": r["status"]}
    tasks = sorted({k[0] for k in runs})
    complete = [t for t in tasks if all((t, arm, s) in runs for arm in arms for s in seeds)]
    incomplete = [t for t in tasks if t not in complete]
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks)}
    n, S = len(complete), len(seeds)
    if n == 0:
        print("no complete tasks"); return 1

    fc = {(t, arm): sum(runs[(t, arm, s)]["score"] == 1.0 for s in seeds) for t in complete for arm in arms}
    sc = {(t, arm): sum(runs[(t, arm, s)]["score"] for s in seeds) / S for t in complete for arm in arms}
    D = [fc[(t, a.treat)] - fc[(t, a.control)] for t in complete]          # integer: S x seed-averaged diff
    p_fc = exact_signflip_p(D)
    effect_fc = 100 * sum(D) / (S * n)
    E = [sc[(t, a.treat)] - sc[(t, a.control)] for t in complete]
    p_sc, se_sc = mc_signflip_p(E, a.perms)
    effect_sc = 100 * sum(E) / n
    per_seed = {arm: {s: sum(runs[(t, arm, s)]["score"] == 1.0 for t in complete) for s in seeds} for arm in arms}
    errors = {arm: sum(runs[(t, arm, s)]["status"] != "ok" for t in complete for s in seeds) for arm in arms}
    up = [anon[t] for t, d in zip(complete, D) if d > 0]
    down = [anon[t] for t, d in zip(complete, D) if d < 0]

    rep = {
        "design": {"arm_key": a.arm_key, "control": a.control, "treat": a.treat, "seeds": seeds, "depth": a.depth},
        "tasks_complete": n, "tasks_incomplete": [anon[t] for t in incomplete], "duplicate_runs_ignored": dup,
        "runs_with_status_not_ok": errors,
        "fully_correct_per_seed": per_seed,
        "fully_correct_points_seed_averaged": {arm: round(100 * sum(fc[(t, arm)] for t in complete) / (S * n), 1)
                                               for arm in arms},
        "primary": {"outcome": "fully correct (seed-averaged per task)", "effect_points_treat_minus_control":
                    round(effect_fc, 1), "tasks_up": len(up), "tasks_down": len(down),
                    "tasks_tied": n - len(up) - len(down), "p_exact_two_sided": round(p_fc, 6),
                    "detected": p_fc < a.alpha, "tasks_up_ids": up, "tasks_down_ids": down},
        "secondary": {"outcome": "mean score (seed-averaged per task)", "effect_points": round(effect_sc, 1),
                      "p_monte_carlo_two_sided": round(p_sc, 6), "mc_se": round(se_sc, 6), "perms": a.perms},
        "mde_reminder": MDE_NOTE,
    }
    print(json.dumps(rep, indent=1))
    verdict = ("EFFECT DETECTED (p < %.2f)" % a.alpha) if p_fc < a.alpha else \
        "NOT DETECTED: no effect >= ~13 points detected (not 'no effect')"
    print(f"\nG2 confirmatory test ({a.treat} - {a.control}, {n} tasks x {S} seeds): "
          f"effect {effect_fc:+.1f} points, exact p = {p_fc:.4f} -> {verdict}")
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
