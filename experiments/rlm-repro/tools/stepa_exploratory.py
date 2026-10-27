"""EXPLORATORY analyses of Step A (2026-10-27, after the confirmatory analysis; the confirmatory results of
tools/stepa_analysis.py stay as reported). Reuses that script's reading and test functions without modifying it.

Usage (from experiments/rlm-repro/):
    python -I tools/stepa_exploratory.py --v5 outputs/v5/results.jsonl --stepa outputs/stepA/results.jsonl

a. 95% confidence intervals for Δ_L = d1 − d0(L) and Δ_P = d1 − d0(P) (fully correct, seed-averaged per task, in points):
   paired percentile bootstrap over tasks (100,000 resamples, RNG seed 20261027).
b. Sensitivity: Δ_L and Δ_P with the run t26 seed 2 (the run with 20 failed sub-calls) treated as missing; that task's
   d1 is averaged over its remaining 3 seeds; exact two-sided sign-flip test on the per-task differences.
c. Δ_L and Δ_P by answer type and by context window (counts, effects, exact p; exploratory).
Output: aggregates and anonymous task indices only.
"""
import argparse, importlib.util, json, os, random, sys
from collections import defaultdict
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
sa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sa)
SEEDS = sa.SEEDS


def fc_avg(r, t, seeds):
    return Fraction(sum(r[(t, s)]["score"] == 1.0 for s in seeds), len(seeds))


def exact_p_fractions(diffs):
    den = 1
    for d in diffs:
        den = den * d.denominator // __import__("math").gcd(den, d.denominator)
    return sa.exact_p([int(d * den) for d in diffs])


def summarize(diffs):
    n = len(diffs)
    return {"tasks": n, "effect_points": round(float(100 * sum(diffs) / n), 1), "up": sum(d > 0 for d in diffs),
            "down": sum(d < 0 for d in diffs), "tied": sum(d == 0 for d in diffs), "p_exact": round(exact_p_fractions(diffs), 4)}


def bootstrap_ci(diffs, B=100000, seed=20261027):
    rng, n = random.Random(seed), len(diffs)
    x = [float(d) for d in diffs]
    means = sorted(sum(x[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    lo, hi = means[int(0.025 * B)], means[int(0.975 * B) - 1]
    return [round(100 * lo, 1), round(100 * hi, 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v5", required=True)
    ap.add_argument("--stepa", required=True)
    ap.add_argument("--meta", default=os.path.join(HERE, "oolong_val_meta.json"))
    a = ap.parse_args()
    P, _ = sa.read(a.v5, "0", "P")
    L, _ = sa.read(a.v5, "0", "L")
    D1, _ = sa.read(a.stepa, "1", "lib")
    tasks = sorted({k[0] for k in list(P) + list(L) + list(D1)})
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks)}
    tasks = [t for t in tasks if all((t, s) in r for r in (P, L, D1) for s in SEEDS)]
    dL = [fc_avg(D1, t, SEEDS) - fc_avg(L, t, SEEDS) for t in tasks]
    dP = [fc_avg(D1, t, SEEDS) - fc_avg(P, t, SEEDS) for t in tasks]
    out = {"note": "EXPLORATORY; the confirmatory results stay as reported by tools/stepa_analysis.py"}
    # a. bootstrap CIs
    out["a_ci95_paired_percentile_bootstrap_over_tasks"] = {
        "method": "paired percentile bootstrap over the 40 tasks, 100,000 resamples, RNG seed 20261027; fully correct, seed-averaged per task, points",
        "delta_L": {"estimate": summarize(dL)["effect_points"], "ci95": bootstrap_ci(dL)},
        "delta_P": {"estimate": summarize(dP)["effect_points"], "ci95": bootstrap_ci(dP)}}
    # b. sensitivity: the run with failed sub-calls treated as missing
    bad = []
    for line in open(a.stepa):
        d = json.loads(line)
        if str(d.get("depth")) == "1" and (d.get("subcalls_failed") or 0) > 0:
            bad.append((str(d["task_id"]), str(d["seed"])))
    def d1_avg(t):
        seeds = [s for s in SEEDS if (t, s) not in bad]
        return fc_avg(D1, t, seeds)
    out["b_sensitivity_failed_run_missing"] = {
        "excluded_runs": [f"{anon[t]} seed {s}" for t, s in bad],
        "delta_L": summarize([d1_avg(t) - fc_avg(L, t, SEEDS) for t in tasks]),
        "delta_P": summarize([d1_avg(t) - fc_avg(P, t, SEEDS) for t in tasks])}
    # c. by answer type and by context window
    meta = json.load(open(a.meta))
    recs = meta if isinstance(meta, list) else list(meta.values())
    info = {f"oolong_{int(r['id'])}": (str(r["answer_type"]).replace("ANSWER_TYPE.", ""), r["context_window_id"]) for r in recs
            if r.get("dataset") == "trec_coarse" and str(r.get("context_len")) == "16384"}
    wins = sorted({info[t][1] for t in tasks}, key=str)
    wlabel = {w: f"window {i + 1}" for i, w in enumerate(wins)}
    groups = defaultdict(list)
    for t, l_, p_ in zip(tasks, dL, dP):
        groups[("answer_type", info[t][0])].append((l_, p_))
        groups[("context_window", wlabel[info[t][1]])].append((l_, p_))
    out["c_by_group"] = {f"{k[0]}: {k[1]}": {"delta_L": summarize([x for x, _ in v]), "delta_P": summarize([y for _, y in v])}
                         for k, v in sorted(groups.items())}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
