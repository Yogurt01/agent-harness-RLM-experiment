"""GPU-hour estimate for the H1/H2 session (family "attribution"; 2026-11-05) from MEASURED per-run times; reads only
run_id, task_id, seed, depth, arm, status and wall_secs of outputs/v5/results.jsonl (no scores).

Assumption [Hyp]: an H1 run takes as long as the v5 arm-P run of the same task and seed (H1 = P plus one paragraph) and an
H2 run as long as the v5 arm-L run (H2 = L without the orchestrator addendum); the 20 sampled runs take their own v5 times.
Session model (as tools/wrep_cost.py, calibrated earlier against measured sessions): GPU-h = (overhead + sum of run times)
/ 3600, overhead 600 s. Resampling: for each of the 160 task-seed positions in run order, one measured (P, L) block is
drawn with replacement (H1, H2 times); the sampled P / L runs of that position keep their v5 times; 100,000 repetitions,
seed 20261105; times scaled by 1.0, 1.5 or 2.0. The worker starts no run within 1,020 s (900 s task cap + 120 s) of its
deadline, which is the cap minus setup (460 s) minus 300 s for saving; later runs are skipped (re-run step).

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/attr_cost.py [--cap 37800]
"""
import argparse, json, os, random, statistics as st, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = ("1", "2", "3", "4")


def times(path):
    out = {}
    for line in open(path):
        d = json.loads(line)
        if str(d.get("depth")) == "0" and d.get("status") not in (None, "", "skipped_budget"):
            out.setdefault(d["run_id"], float(d["wall_secs"]))
    return out


def pctl(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, default=37800.0)
    ap.add_argument("--reps", type=int, default=100000)
    a = ap.parse_args()
    T = times(os.path.join(HERE, "..", "outputs", "v5", "results.jsonl"))
    R = json.load(open(os.path.join(HERE, "attr_runs.json")))
    positions = sorted({x.rsplit("_", 1)[0] for x in R["new_runs"]}, key=[x.rsplit("_", 1)[0] for x in R["new_runs"]].index)
    blocks = [(T[p + "_P"], T[p + "_L"]) for p in positions]
    sample = {p: [T[x] for x in R["determinism_sample"] if x.rsplit("_", 1)[0] == p] for p in positions}
    n_runs = 2 * len(positions) + len(R["determinism_sample"])
    central = sum(map(sum, blocks)) + sum(map(sum, sample.values()))
    print(f"positions {len(positions)}; runs {n_runs}; mean s/run P {st.mean(b[0] for b in blocks):.1f}, L {st.mean(b[1] for b in blocks):.1f}; "
          f"sample {sum(map(sum, sample.values())):.0f} s; sum of all runs {central:.0f} s")
    overhead, setup, save, guard = 600.0, 460.0, 300.0, 1020.0
    window = a.cap - setup - save
    rng = random.Random(20261105)
    for scale in (1.0, 1.5, 2.0):
        point = (overhead + scale * central) / 3600
        gh, skipped, all_start = [], [], 0
        for _ in range(a.reps):
            t, sk = 0.0, 0
            for p in positions:
                for x in sample[p] + list(rng.choice(blocks)):
                    if t + guard > window:
                        sk += 1
                    else:
                        t += scale * x
            gh.append(min(a.cap, overhead + t) / 3600)
            skipped.append(sk)
            all_start += sk == 0
        print(f"x{scale}: point estimate {point:.2f} GPU-h; resampled GPU-h p50 {pctl(gh, .5):.2f}, p90 {pctl(gh, .9):.2f}, "
              f"p99 {pctl(gh, .99):.2f}, max {max(gh):.2f} (cap {a.cap / 3600:.2f}); all {n_runs} runs start in "
              f"{100 * all_start / a.reps:.1f}% of repetitions; skipped runs p50 {pctl(skipped, .5)}, p90 {pctl(skipped, .9)}, "
              f"max {max(skipped)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
