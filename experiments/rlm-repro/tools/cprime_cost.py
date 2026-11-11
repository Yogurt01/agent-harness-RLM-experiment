"""Cost model and pilot -> main rule of the second-model redesign (c'): Qwen3-8B at 16K with an enforced task limit
(docs/gap1-go-stop-rules.md, "Second model, redesign (c')"; PROPOSED 2026-11-09). Reads only run_id, task_id, seed,
depth, arm, status and wall_secs (no scores). Reuses tools/m8b_cost.py (unchanged) for the measured 4B blocks of h40.

Measured basis [Src]:
- Qwen3-4B per-run times of the 480 h40 runs (v5 P and L, Step A d1), as in tools/m8b_cost.py.
- Session overhead of version 17 (outputs/pilot8b/timings.json, env.json): setup before the worker 301.7 s (env 0.5,
  internet 0.1, install 60.8, download 78.4, vLLM start 160.0, sanity and positive control 1.8); stress phase 203.8 s;
  4.3 s after the last phase.
- Depth-0 ratio prior 1.37 (v2 / v3, as before); degenerate turns p = 0.05 per run, +383 s (as before).
- A depth-1 run that reaches the enforced limit lasts LIMIT_RUN_S = 920 s (the 900 s limit plus about one sub-call in
  flight, 17.7 s per sequential call measured in version 17); a sensitivity of 1,123 s adds one root call at the
  2,048-token cap (about 205 s at 10 tokens/s, version 17).
Run model: depth 0: r0 x (4B time); depth 1: LIMIT_RUN_S with probability f (the limit is reached), otherwise
r1 x (4B time), and LIMIT_RUN_S whenever r1 x (4B time) >= 900 s; plus DEGEN_S with probability p for every run.
Session model (as the runner): worker window = cap - setup - 300 s (- the stress reserve of 1,200 s in the pilot); no
run starts within the start guard (1,320 s) of the window's end; GPU-h = (setup + run time + after) / 3600.

RULE after the pilot (fixed before the pilot; applied by tools/cprime_pilot_report.py, never chosen afterwards;
parameters set by the project lead on 2026-11-10):
  x = the number of the 5 pilot depth-1 runs that reached the limit (wall_secs >= 900 s, or a listed depth-1 run with no
  row); f = x / 5 (point estimate). The one-sided 80% Clopper-Pearson upper bound of x / 5 is printed for reference only
  and plays no part in the decision.
  r0 = max(1.37, pilot depth-0 ratio); r1 = max(1.37, ratio over the pilot depth-1 runs that did not reach the limit;
  1.37 if none); p = 0.05.
  k = the smallest of 2, 3, 4 for which every main session's resampled 90th percentile is <= the 11.5 h cap and all its
  runs start in >= 90% of repetitions; STOP if none, or if the point estimate of the k main sessions together exceeds
  STOP_GPU_H = 30. A GO does not authorise any push: every main session still needs the project lead's approval.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/cprime_cost.py [--reps 20000]
"""
import argparse, importlib.util, json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("m8b_cost", os.path.join(HERE, "m8b_cost.py"))
mc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mc)

SETUP_V17, STRESS_V17, AFTER_V17 = 301.7, 203.8, 4.3
SAVE, GUARD_CP, STRESS_RESERVE = 300.0, 1320.0, 1200.0
CAP_MAIN, CAP_PILOT = 41400.0, 7200.0
LIMIT_S, LIMIT_RUN_S, LIMIT_RUN_S_WORST = 900.0, 920.0, 1123.0
R_PRIOR, DEGEN_S, P_RULE = 1.37, 383.0, 0.05
CI_REF, STOP_GPU_H = 0.80, 30.0  # set by the project lead, 2026-11-10 (CI_REF: printed only)
KS = (2, 3, 4)
N_PILOT_D1 = 5
SEED = 20261109


def cp_upper(x: int, n: int, level: float) -> float:
    """One-sided Clopper-Pearson upper bound of a binomial proportion (exact; bisection on the binomial cdf)."""
    if x >= n:
        return 1.0
    def cdf(p):
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(x + 1))
    lo, hi = x / n, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) > 1 - level else (lo, mid)
    return hi


def d1_time(x4, r1, f, rng, run_s):
    if (rng.random() < f if rng is not None else False) or r1 * x4 >= LIMIT_S:
        return run_s
    return r1 * x4


def session_time(blocks, r0, r1, f, p, cap, rng=None, run_s=LIMIT_RUN_S):
    """(session seconds, skipped runs); rng None = expected values (f and p as expectations)."""
    window, t, sk = cap - SETUP_V17 - SAVE, 0.0, 0
    for b in blocks:
        for j, x4 in enumerate(b):
            if t + GUARD_CP > window:
                sk += 1
                continue
            if j == 2:
                t += d1_time(x4, r1, f, rng, run_s) if rng is not None else \
                    (run_s if r1 * x4 >= LIMIT_S else f * run_s + (1 - f) * r1 * x4)
            else:
                t += r0 * x4
            t += (DEGEN_S if rng.random() < p else 0.0) if rng is not None else p * DEGEN_S
    return min(cap, SETUP_V17 + t + AFTER_V17), sk


def evaluate(per_task, k, r0, r1, f, p=P_RULE, reps=20000, seed=SEED, run_s=LIMIT_RUN_S):
    rng = random.Random(seed)
    out = []
    for lo, hi in mc.ranges(k, len(per_task)):
        own = [b for bl in per_task[lo:hi] for b in bl]
        point, sk0 = session_time(own, r0, r1, f, p, CAP_MAIN, None, run_s)
        sims, allstart = [], 0
        for _ in range(reps):
            s, sk = session_time([rng.choice(own) for _ in own], r0, r1, f, p, CAP_MAIN, rng, run_s)
            sims.append(s)
            allstart += sk == 0
        out.append({"tasks": hi - lo, "point_gpu_h": round(point / 3600, 2), "point_skipped": sk0,
                    "p90_gpu_h": round(mc.pctl(sims, .9) / 3600, 2), "p90_s": mc.pctl(sims, .9),
                    "all_start_share": round(allstart / reps, 3)})
    return out


def plan(per_task, f, r0=R_PRIOR, r1=R_PRIOR, reps=20000, stop_gpu_h=STOP_GPU_H, run_s=LIMIT_RUN_S):
    res = {"f": round(f, 4), "r0": r0, "r1": r1, "k": None, "stop": []}
    for k in KS:
        ev = evaluate(per_task, k, r0, r1, f, P_RULE, reps, SEED, run_s)
        if all(s["p90_s"] <= CAP_MAIN and s["all_start_share"] >= 0.9 for s in ev):
            res.update(k=k, point_total=round(sum(s["point_gpu_h"] for s in ev), 2),
                       p90_total=round(sum(s["p90_gpu_h"] for s in ev), 2), sessions=ev)
            break
    if res["k"] is None:
        res["stop"].append("no k in {2, 3, 4}")
    elif res["point_total"] > stop_gpu_h:
        res["stop"].append(f"point {res['point_total']} > {stop_gpu_h} GPU-h")
    return res


def pilot_gpu_h(t4, r0, r1, f, run_s=LIMIT_RUN_S):
    d0 = sum(r0 * v for k, v in t4.items() if "_d0_" in k)
    d1 = sum(run_s if r1 * v >= LIMIT_S else f * run_s + (1 - f) * r1 * v for k, v in t4.items() if "_d1_" in k)
    return (SETUP_V17 + d0 + d1 + STRESS_V17 + AFTER_V17) / 3600


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20000)
    a = ap.parse_args()
    per_task = mc.blocks_h40(os.path.join(HERE, ".."))
    pilot = json.load(open(os.path.join(HERE, "cprime_pilot.json")))
    t4 = pilot["qwen3_4b_wall_secs_version15"]
    d0_8b = 78.4 + 144.6  # version 17, the same two depth-0 run ids
    print(f"overhead (version 17): setup {SETUP_V17} s, stress phase {STRESS_V17} s, after {AFTER_V17} s; start guard {GUARD_CP} s")
    window = CAP_PILOT - SETUP_V17 - SAVE - STRESS_RESERVE
    starts = d0_8b + (N_PILOT_D1 - 1) * LIMIT_RUN_S
    print(f"pilot cap {CAP_PILOT:.0f} s: worker window {window:.1f} s; worst case (every depth-1 run at {LIMIT_RUN_S:.0f} s) the "
          f"5th depth-1 run starts at {starts:.1f} s <= {window - GUARD_CP:.1f} s: {starts <= window - GUARD_CP}; "
          f"at {LIMIT_RUN_S_WORST:.0f} s: {d0_8b + (N_PILOT_D1 - 1) * LIMIT_RUN_S_WORST:.1f} s")
    print("\nPilot GPU-h (r0 = r1 = 1.37):")
    for f in (0.05, 0.25, 0.5, 1.0):
        print(f"  f {f:.2f}: {pilot_gpu_h(t4, R_PRIOR, R_PRIOR, f):.2f} (at {LIMIT_RUN_S_WORST:.0f} s per limited run: "
              f"{pilot_gpu_h(t4, R_PRIOR, R_PRIOR, f, LIMIT_RUN_S_WORST):.2f})")
    print("\nMain sessions by the share f of depth-1 runs that reach the limit (r0 = r1 = 1.37, p = 0.05):")
    for f in (0.0, 0.05, 0.25, 0.5):
        for run_s in (LIMIT_RUN_S, LIMIT_RUN_S_WORST):
            row = []
            for k in KS:
                ev = evaluate(per_task, k, R_PRIOR, R_PRIOR, f, P_RULE, a.reps, SEED, run_s)
                ok = all(s["p90_s"] <= CAP_MAIN and s["all_start_share"] >= 0.9 for s in ev)
                row.append(f"k={k}: point {sum(s['point_gpu_h'] for s in ev):.2f}, max p90 {max(s['p90_gpu_h'] for s in ev):.2f}, "
                           f"min all-start {100 * min(s['all_start_share'] for s in ev):.1f}%{' (qualifies)' if ok else ''}")
            print(f"  f {f:.2f}, {run_s:.0f} s per limited run: " + " | ".join(row))
    print(f"\nRule outcome by the pilot count x of {N_PILOT_D1} (f = x / {N_PILOT_D1}; r0 = r1 = 1.37; STOP above {STOP_GPU_H} GPU-h; "
          f"k in {KS}):")
    for x in range(N_PILOT_D1 + 1):
        f = x / N_PILOT_D1
        pl = plan(per_task, f, reps=a.reps)
        print(f"  x={x}: f {f:.2f} (80% upper bound, reference only: {cp_upper(x, N_PILOT_D1, CI_REF):.3f}); k {pl['k']}; "
              f"point {pl.get('point_total')} GPU-h; sum of session p90 {pl.get('p90_total')}; "
              + ("STOP (" + "; ".join(pl["stop"]) + ")" if pl["stop"] else "GO"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
