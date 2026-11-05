"""Cost model of the 131K prompt-effect experiment on new windows (docs/gap1-go-stop-rules.md, "131K prompt effect on
new windows"; PROPOSED 2026-11-06). Written and run BEFORE the window and task draw: it uses no property of the drawn
tasks. Reads only run_id, task_id, seed, depth, arm, status and wall_secs (no scores).

Measured basis [Src]:
- Qwen3-4B depth-0 per-run times at 131,072 tokens (trec_coarse, the 40 H-131K tasks x seeds 1-4): arm P' ("Pc") and
  arm L from version 10 (outputs/h131k/results.jsonl) and its fill-in runs (version 11, outputs/h131k_fillin/), first
  executed copy, version-10 rows first. One block = the P' and L runs of one task and seed (run back to back).
- Session overhead from version 16 (outputs/attr/timings.json, env.json): env + internet 0.6 s, install 788.8 s,
  download 32.8 s, vLLM start 110.0 s (version 10 at --max-model-len 65536: 100.0 s), sanity 1.1 s = SETUP 933.3 s
  before the worker, 4.0 s after it; plus DATA 20 s in the worker for the new shards (about 227 MB; the 72 MB trec_coarse
  131K shard took 2.4 s to download and check in version 10).
Session model (as the runner): the worker's deadline is cap - SETUP - 300 s; no run starts within 1,020 s (900 s task cap
+ 120 s) of it; later runs are skipped (they go to the single re-run session). GPU-h = min(cap, SETUP + DATA + executed
run time + 4.0 s) / 3600.
Scenarios: run times x m (m = 1.0, 1.5, 2.0); and the 16K dataset factors of the window replication (other datasets vs
trec_coarse at depth 0: P x 1.12, L x 0.90), applied to P' and L.
Resampling: 160 blocks drawn with replacement from the 160 measured blocks, REPS repetitions, RNG seed 20261107.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/b131k_cost.py [--cap 41400] [--reps 100000]
"""
import argparse, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = ("1", "2", "3", "4")
SETUP, DATA, AFTER, SAVE, GUARD = 0.6 + 788.8 + 32.8 + 110.0 + 1.1, 20.0, 4.0, 300.0, 1020.0
F_P, F_L = 1.12, 0.90


def times(paths, depth, arm):
    out = {}
    for p in paths:
        for line in open(p):
            d = json.loads(line)
            if str(d.get("depth")) == depth and str(d.get("arm")) == arm and str(d.get("seed")) in SEEDS \
                    and d.get("status") not in (None, "", "skipped_budget"):
                out.setdefault((d["task_id"], str(d["seed"])), float(d["wall_secs"]))
    return out


def pctl(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def session(blocks, mp, ml, cap):
    window, t, sk = cap - SETUP - SAVE, DATA, 0
    for p, l in blocks:
        for x, f in ((p, mp), (l, ml)):
            if t + GUARD > window:
                sk += 1
            else:
                t += f * x
    return min(cap, SETUP + t + AFTER), sk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, default=41400.0)
    ap.add_argument("--reps", type=int, default=100000)
    a = ap.parse_args()
    out = os.path.join(HERE, "..", "outputs")
    paths = [os.path.join(out, "h131k", "results.jsonl"), os.path.join(out, "h131k_fillin", "results.jsonl")]
    P, L = times(paths, "0", "Pc"), times(paths, "0", "L")
    keys = sorted(set(P) & set(L))
    blocks = [(P[k], L[k]) for k in keys]
    sp, sl = sum(b[0] for b in blocks), sum(b[1] for b in blocks)
    print(f"measured blocks {len(blocks)} (P' runs {len(P)}, L runs {len(L)}); sums P' {sp:.1f} s, L {sl:.1f} s; "
          f"means {sp / len(blocks):.1f} / {sl / len(blocks):.1f} s; max P' {max(b[0] for b in blocks):.1f}, L {max(b[1] for b in blocks):.1f}")
    print(f"overhead: setup {SETUP:.1f} s + data {DATA} s + {AFTER} s after = {SETUP + DATA + AFTER:.1f} s; cap {a.cap:.0f} s")
    rng = random.Random(20261107)
    for name, mp, ml in (("x1.0", 1.0, 1.0), ("x1.5", 1.5, 1.5), ("x2.0", 2.0, 2.0), ("16K dataset factors", F_P, F_L),
                         ("16K factors x1.5", 1.5 * F_P, 1.5 * F_L)):
        point, sk0 = session(blocks, mp, ml, a.cap)
        sims, skips, allstart = [], [], 0
        for _ in range(a.reps):
            s, sk = session([rng.choice(blocks) for _ in blocks], mp, ml, a.cap)
            sims.append(s)
            skips.append(sk)
            allstart += sk == 0
        print(f"{name}: point {point / 3600:.2f} GPU-h (skipped {sk0}); resampled p50 / p90 / p99 {pctl(sims, .5) / 3600:.2f} / "
              f"{pctl(sims, .9) / 3600:.2f} / {pctl(sims, .99) / 3600:.2f}, max {max(sims) / 3600:.2f}; all 320 runs start in "
              f"{100 * allstart / a.reps:.1f}%; skipped p50 / p90 / max {pctl(skips, .5)} / {pctl(skips, .9)} / {max(skips)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
