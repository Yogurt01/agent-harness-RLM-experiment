"""Cost model of the read-budget x depth experiment at 128K (docs/gap1-go-stop-rules.md, "Read budget x depth at 128K";
PROPOSED 2026-11-12). Reads only run_id, task_id, seed, depth, arm, status and wall_secs (no scores). Reuses
tools/b131k_cost.py (times, pctl) unchanged.

Measured basis [Src]:
- Per-run times at 131,072 tokens, the 40 H-131K tasks x seeds 1-4, 20,000-character cut, first executed copy:
  arm L at depth 0 (outputs/h131k/, then outputs/h131k_fillin/; mean 82.0 s) and depth 1 (outputs/stepA131k/, then
  outputs/stepA131k_rerun/; mean 279.6 s). Run time at the 2,000 cut is UNKNOWN [Unv]: the model uses the 20,000-cut
  time of the same task and seed for L-2k and d1-2k, and scales it (x1.0 central, x1.5).
- Session overhead of version 18 (outputs/cppilot/timings.json): env 0.5, internet 0.2, install 366.2, download 64.9,
  vLLM start 160.0, sanity 1.9 = SETUP 593.7 s before the worker; 5.0 s after the workers (session 2,096.9 s minus
  593.7, 1,318.5 and 179.7). The 131K shard took 2.4 s in version 10 (DATA).
Session model (as the runner): one phase; the worker's deadline is cap - SETUP - 300 s; no run starts within the start
guard (4,500 s) of it; later runs are written as skipped_budget (they go to the single re-run session). Run order as the
worker: per task of the half, per (cut, seed) in the order 2,000 s1-s4 then 20,000 s1-s4, depth 0 then depth 1; only the
listed runs (the 160 new runs of the half and its 8 sampled reference runs at their measured times x m).
GPU-h = min(cap, SETUP + DATA + executed run time + AFTER) / 3600 per session (T4 x2 counted as one GPU-h per hour, as
kaggle quota reports it).
Resampling: per session, every new block (L-2k, d1-2k of one task and seed) drawn with replacement from the half's 80
measured (L, d1) pairs; REPS repetitions, RNG seed 20261112. "All start" = no run skipped.
80-task option (reference only, not registered) [Hyp]: 40 further 131K tasks at the H-131K mean times, all four arms
new (L-2k, d1-2k, L, d1: no reference exists), point estimate only.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/rb_cost.py [--cap 41400] [--reps 20000] [--guard 4500]
(--guard: sensitivity only; the registered start guard is 4,500 s)
"""
import argparse, importlib.util, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "outputs")
SETUP, DATA, AFTER, SAVE, GUARD = 0.5 + 0.2 + 366.2 + 64.9 + 160.0 + 1.9, 2.4, 5.0, 300.0, 4500.0


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def session(order, cap):
    """order = list of run times in worker order; returns (GPU seconds, skipped runs)."""
    window, t, sk = cap - SETUP - SAVE, DATA, 0
    for x in order:
        if t + GUARD > window:
            sk += 1
        else:
            t += x
    return min(cap, SETUP + t + AFTER), sk


def order_of(half_tasks, sample, blocks, L, D, m):
    """Worker order: per task, the 4 new blocks (L-2k, d1-2k per seed), then the task's sampled reference runs."""
    out = []
    for i, t in enumerate(half_tasks):
        for s in range(4):
            l, d = blocks[4 * i + s]
            out += [m * l, m * d]
        for rid in sample:
            if rid.startswith(t + "_"):
                seed = rid.split("_s")[1].split("_")[0]
                out.append(m * (L[(t, seed)] if rid.endswith("_L") else D[(t, seed)]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, default=41400.0)
    ap.add_argument("--reps", type=int, default=20000)
    ap.add_argument("--guard", type=float, default=GUARD, help="start guard (s); 4,500 as version 12 (registered)")
    a = ap.parse_args(argv)
    globals()["GUARD"] = a.guard
    bc = load("b131k_cost", os.path.join(HERE, "b131k_cost.py"))
    runs = json.load(open(os.path.join(HERE, "rb_runs.json")))
    L = bc.times([os.path.join(OUT, "h131k", "results.jsonl"), os.path.join(OUT, "h131k_fillin", "results.jsonl")], "0", "L")
    D = bc.times([os.path.join(OUT, "stepA131k", "results.jsonl"), os.path.join(OUT, "stepA131k_rerun", "results.jsonl")], "1", "lib")
    print(f"measured: L {len(L)} runs, mean {sum(L.values()) / len(L):.1f} s, max {max(L.values()):.1f}; d1 {len(D)} runs, "
          f"mean {sum(D.values()) / len(D):.1f} s, max {max(D.values()):.1f}")
    print(f"overhead: setup {SETUP:.1f} s + data {DATA} s + {AFTER} s after; save margin {SAVE:.0f} s; start guard {GUARD:.0f} s; "
          f"cap {a.cap:.0f} s (last start at worker time {a.cap - SETUP - SAVE - GUARD:.0f} s)")
    rng = random.Random(20261112)
    tot = {}
    for h in ("1", "2"):
        v = runs["halves"][h]
        tasks = [f"oolong_{x}" for x in v["tasks"]]
        own = [(L[(t, s)], D[(t, s)]) for t in tasks for s in ("1", "2", "3", "4")]
        samp = sum(L[(r.split("_d")[0], r.split("_s")[1].split("_")[0])] if r.endswith("_L") else
                   D[(r.split("_d")[0], r.split("_s")[1].split("_")[0])] for r in v["determinism_sample"])
        print(f"session {h} (tasks {v['task_range']}): 160 new runs, measured 20,000-cut sum {sum(x + y for x, y in own):.0f} s "
              f"(L {sum(x for x, _ in own):.0f}, d1 {sum(y for _, y in own):.0f}); 8 sampled reference runs {samp:.0f} s")
        for name, m in (("x1.0 (central)", 1.0), ("x1.5", 1.5)):
            point, sk0 = session(order_of(tasks, v["determinism_sample"], own, L, D, m), a.cap)
            sims, skips, allstart = [], [], 0
            for _ in range(a.reps):
                s, sk = session(order_of(tasks, v["determinism_sample"], [rng.choice(own) for _ in own], L, D, m), a.cap)
                sims.append(s)
                skips.append(sk)
                allstart += sk == 0
            tot.setdefault(name, []).append((point, sims))
            print(f"  {name}: point {point / 3600:.2f} GPU-h (skipped {sk0}); resampled p50 / p90 / p99 "
                  f"{bc.pctl(sims, .5) / 3600:.2f} / {bc.pctl(sims, .9) / 3600:.2f} / {bc.pctl(sims, .99) / 3600:.2f}; "
                  f"all 168 runs start in {100 * allstart / a.reps:.1f}%; skipped p50 / p90 / max "
                  f"{bc.pctl(skips, .5)} / {bc.pctl(skips, .9)} / {max(skips)}")
    for name, v in tot.items():
        print(f"two sessions, {name}: point {sum(p for p, _ in v) / 3600:.2f} GPU-h; sum of session p90 "
              f"{sum(bc.pctl(s, .9) for _, s in v) / 3600:.2f}")
    print(f"cap: two sessions at most {2 * a.cap / 3600:.2f} GPU-h; with the one possible re-run session at most {3 * a.cap / 3600:.2f}")
    ml, md = sum(L.values()) / len(L), sum(D.values()) / len(D)
    extra = 40 * 4 * 2 * (ml + md)
    n_sess = -(-extra // (a.cap - SETUP - SAVE - GUARD))
    print(f"80-task option [Hyp] (40 further 131K tasks, all four arms new, H-131K mean times x1.0): {40 * 4 * 4} further runs, "
          f"{extra:.0f} s of run time, at least {int(n_sess)} further sessions, about {(extra + n_sess * (SETUP + DATA + AFTER)) / 3600:.1f} "
          f"further GPU-h (x1.5: {(1.5 * extra + n_sess * (SETUP + DATA + AFTER)) / 3600:.1f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
