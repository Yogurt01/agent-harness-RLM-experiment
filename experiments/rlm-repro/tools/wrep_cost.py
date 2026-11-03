"""GPU-hour estimate for the window-replication session (2026-11-03) from MEASURED per-run times; reads only run_id,
task_id, seed, depth, arm, status and wall_secs (no scores).

Per-run times: v5 arm P and arm L (depth 0) and Step A (depth 1) at 16K, the 40 option-H tasks x seeds 1-4 (first
executed copy). One "block" = the P, L and d1 runs of one task and seed (run back to back, as in the window-replication
session). Session model (calibrated earlier against measured sessions): GPU-h = (overhead + sum of run times) / 3600,
overhead 600 s (setup and saving). Resampling: 160 blocks drawn with replacement from the 160 measured blocks,
100,000 repetitions, seed 20261103, times scaled by 1.0, 1.5 or 2.0 (the new datasets' run times are unknown). The
worker starts no run within 1,020 s (900 s task cap + 120 s) of its deadline, which is the cap minus setup (460 s, the
longer of v5 and Step A) minus 300 s for saving. Runs that would start later are skipped (they go to the re-run step).

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/wrep_cost.py [--cap 41400]
"""
import argparse, json, random, statistics as st, sys

SEEDS = ("1", "2", "3", "4")


def times(path, depth, arm):
    out = {}
    for line in open(path):
        d = json.loads(line)
        if str(d.get("depth")) == depth and str(d.get("arm")) == arm and str(d.get("seed")) in SEEDS \
                and d.get("status") not in (None, "", "skipped_budget"):
            out.setdefault((d["task_id"], str(d["seed"])), float(d["wall_secs"]))
    return out


def pctl(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, default=41400.0)
    ap.add_argument("--reps", type=int, default=100000)
    a = ap.parse_args()
    P = times("outputs/v5/results.jsonl", "0", "P")
    L = times("outputs/v5/results.jsonl", "0", "L")
    D = times("outputs/stepA/results.jsonl", "1", "lib")
    keys = sorted(set(P) & set(L) & set(D))
    blocks = [(P[k], L[k], D[k]) for k in keys]
    print(f"measured blocks: {len(blocks)}; mean s/run P {st.mean(P[k] for k in keys):.1f}, L {st.mean(L[k] for k in keys):.1f}, "
          f"d1 {st.mean(D[k] for k in keys):.1f}; sum of 480 runs {sum(map(sum, blocks)):.0f} s")
    overhead, setup, save, guard = 600.0, 460.0, 300.0, 1020.0
    window = a.cap - setup - save
    rng = random.Random(20261103)
    for scale in (1.0, 1.5, 2.0):
        point = (overhead + scale * sum(map(sum, blocks))) / 3600
        gh, skipped, all_start = [], [], 0
        for _ in range(a.reps):
            t, sk = 0.0, 0
            for _ in range(160):
                for x in rng.choice(blocks):
                    if t + guard > window:
                        sk += 1
                    else:
                        t += scale * x
            gh.append(min(a.cap, overhead + t) / 3600)
            skipped.append(sk)
            all_start += sk == 0
        print(f"x{scale}: point estimate {point:.2f} GPU-h; resampled GPU-h p50 {pctl(gh, .5):.2f}, p90 {pctl(gh, .9):.2f}, "
              f"p99 {pctl(gh, .99):.2f}, max {max(gh):.2f} (cap {a.cap / 3600:.2f}); all 480 runs start in "
              f"{100 * all_start / a.reps:.1f}% of repetitions; skipped runs p50 {pctl(skipped, .5)}, p90 {pctl(skipped, .9)}, "
              f"max {max(skipped)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
