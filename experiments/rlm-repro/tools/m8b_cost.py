"""Cost model and session rule of the second-model experiment (Qwen3-8B at 16K; docs/gap1-go-stop-rules.md, "Second
model"; PROPOSED 2026-11-06). Reads only run_id, task_id, seed, depth, arm, status and wall_secs (no scores).

Measured basis [Src]:
- Qwen3-4B per-run times on the same 480 runs: v5 arm P and arm L (depth 0) and Step A (depth 1), h40 x seeds 1-4, first
  executed copy; one block = the P, L and d1 runs of one task and seed (run back to back, as in the main sessions).
- Session overhead from version 16 (outputs/attr/timings.json, env.json) with the 8B's own download and start (v2,
  outputs/v2/timings.json): env + internet 0.6 s, install 788.8 s (version 16), download 78.6 s and vLLM start 165.0 s
  (Qwen3-8B, v2), sanity 1.1 s plus 1.1 s for the positive control = SETUP 1,035.2 s before the worker; 4.0 s after it
  (version 16). The 600 s of the earlier cost models is not used.
- Speed ratio 8B / 4B at depth 0: 1.37 (v2 1,234 s vs v3 899 s, the same 20 tasks, prompt and settings). The depth-1
  ratio is unknown (v2's depth-1 times are not used: batching bug).
- Degenerate turns: in v2 one of the 20 depth-0 runs had 4 turns that ran to the 2,048-token cap, 383 s in all
  (iteration_time > 60 s; the v3 4B runs of the same tasks had none). Modelled as an extra DEGEN_S = 383 s added to a
  run with probability p (independently per run, any arm). The 1.37 ratio already contains that one run, so p > 0 on
  top of r0 = 1.37 counts it twice (deliberately pessimistic).
Session model (as the runner): the worker's deadline is cap - SETUP - 300 s; no run starts within 1,020 s (900 s task
cap + 120 s) of it; runs that would start later are skipped (they go to the single re-run session). GPU-h of a session =
min(cap, SETUP + executed run time + 4.0 s) / 3600. Main sessions: k contiguous ranges of h40 (k = 2: 20/20 tasks;
k = 3: 14/13/13), cap 41,400 s each.
Per run: 8B time = r(depth) x 4B time (x the multiplier m), plus DEGEN_S with probability p.
Resampling (per session): the session's own blocks (its tasks x 4 seeds) drawn with replacement, as many as it has,
REPS repetitions, RNG seed 20261106 (the two halves of h40 differ in measured time, so the pool of all 160 blocks would
understate the slower session).

RULE after the pilot (fixed before the pilot; applied by tools/pilot8b_report.py, never chosen afterwards):
  r0 = max(1.37, pilot ratio at depth 0), r1 = max(1.37, pilot ratio at depth 1), each ratio = the sum of the 8B pilot
  runs' wall_secs at that depth over the sum of the same run ids' version-15 (4B) wall_secs; p = 0.05; m = 1.0.
  k = the smallest of 2, 3 for which every session has a resampled 90th percentile of its session time <= the cap and
  all its runs start in >= 90% of repetitions. STOP and report if neither k qualifies, or if the point estimate of the
  k sessions together exceeds 20 GPU-h.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/m8b_cost.py [--reps 20000]   (pre-registration tables)
"""
import argparse, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = ("1", "2", "3", "4")
SETUP = 0.6 + 788.8 + 78.6 + 165.0 + 1.1 + 1.1  # 1,035.2 s before the worker
AFTER = 4.0
SAVE, GUARD, CAP_MAIN, CAP_PILOT = 300.0, 1020.0, 41400.0, 5400.0
R0_PRIOR = 1.37
DEGEN_S, P_RULE = 383.0, 0.05
STOP_GPU_H = 20.0
SEED = 20261106


def times(path, depth, arm):
    out = {}
    for line in open(path):
        d = json.loads(line)
        if str(d.get("depth")) == depth and str(d.get("arm")) == arm and str(d.get("seed")) in SEEDS \
                and d.get("status") not in (None, "", "skipped_budget"):
            out.setdefault((d["task_id"], str(d["seed"])), float(d["wall_secs"]))
    return out


def blocks_h40(root):
    """Per h40 task (in task-set order): its 4 blocks (P, L, d1) of measured 4B seconds."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_rlm", os.path.join(root, "kernel", "run_rlm.py"))
    r = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r)
    P = times(os.path.join(root, "outputs", "v5", "results.jsonl"), "0", "P")
    L = times(os.path.join(root, "outputs", "v5", "results.jsonl"), "0", "L")
    D = times(os.path.join(root, "outputs", "stepA", "results.jsonl"), "1", "lib")
    order = [f"oolong_{i}" for i in r.TASK_SETS["h40"]]  # the runner's order, as in the main sessions
    return [[(P[(t, s)], L[(t, s)], D[(t, s)]) for s in SEEDS] for t in order]


def ranges(k, n=40):
    out, lo = [], 0
    for i in range(k):
        hi = lo + n // k + (i < n % k)
        out.append((lo, hi))
        lo = hi
    return out


def pctl(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def session_time(blocks, r0, r1, p, m, cap, rng=None):
    """(session seconds, skipped runs) for one sequence of blocks; degenerate turns drawn with rng (or expected if None)."""
    window, t, sk = cap - SETUP - SAVE, 0.0, 0
    for b in blocks:
        for j, x in enumerate(b):
            if t + GUARD > window:
                sk += 1
                continue
            t += m * (r1 if j == 2 else r0) * x
            t += (DEGEN_S if rng.random() < p else 0.0) if rng is not None else p * DEGEN_S
    return min(cap, SETUP + t + AFTER), sk


def evaluate(per_task, k, r0, r1, p, m=1.0, reps=20000, seed=SEED, cap=CAP_MAIN):
    rng = random.Random(seed)
    out = []
    for lo, hi in ranges(k, len(per_task)):
        own = [b for bl in per_task[lo:hi] for b in bl]
        point, sk0 = session_time(own, r0, r1, p, m, cap)
        sims, skips, allstart = [], [], 0
        for _ in range(reps):
            s, sk = session_time([rng.choice(own) for _ in own], r0, r1, p, m, cap, rng)
            sims.append(s)
            skips.append(sk)
            allstart += sk == 0
        out.append({"tasks": hi - lo, "runs": 3 * len(own), "point_gpu_h": round(point / 3600, 2), "point_skipped": sk0,
                    "p50_gpu_h": round(pctl(sims, .5) / 3600, 2), "p90_gpu_h": round(pctl(sims, .9) / 3600, 2),
                    "p99_gpu_h": round(pctl(sims, .99) / 3600, 2), "p90_s": pctl(sims, .9),
                    "all_start_share": round(allstart / reps, 3), "skipped_p50": pctl(skips, .5), "skipped_p90": pctl(skips, .9)})
    return out


def plan(per_task, r0_hat, r1_hat, reps=100000):
    """The pre-registered rule (see the docstring). Returns a dict with k (or None) and the decision."""
    r0, r1 = max(R0_PRIOR, r0_hat), max(R0_PRIOR, r1_hat)
    res = {"r0_used": round(r0, 4), "r1_used": round(r1, 4), "p": P_RULE, "k": None, "sessions": None, "stop": []}
    for k in (2, 3):
        ev = evaluate(per_task, k, r0, r1, P_RULE, 1.0, reps)
        if all(s["p90_s"] <= CAP_MAIN and s["all_start_share"] >= 0.9 for s in ev):
            res.update(k=k, sessions=ev, point_total_gpu_h=round(sum(s["point_gpu_h"] for s in ev), 2),
                       p90_total_gpu_h=round(sum(s["p90_gpu_h"] for s in ev), 2))
            break
    if res["k"] is None:
        res["stop"].append("no k in {2, 3} meets the p90 and start-share conditions")
    elif res["point_total_gpu_h"] > STOP_GPU_H:
        res["stop"].append(f"point estimate {res['point_total_gpu_h']} GPU-h > {STOP_GPU_H}")
    return res


def pilot_estimate(pilot, r0, r1, stress_s):
    t4 = pilot["qwen3_4b_wall_secs_version15"]
    runs = sum((r1 if "_d1_" in k else r0) * v for k, v in t4.items())
    return (SETUP + runs + 5.0 + stress_s + AFTER) / 3600


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20000)
    a = ap.parse_args()
    root = os.path.join(HERE, "..")
    per_task = blocks_h40(root)
    flat = [b for bl in per_task for b in bl]
    sP, sL, sD = (sum(b[j] for b in flat) for j in range(3))
    print(f"measured 4B blocks: {len(flat)}; sums P {sP:.1f} s, L {sL:.1f} s, d1 {sD:.1f} s, all {sP + sL + sD:.1f} s; "
          f"means {sP / 160:.1f} / {sL / 160:.1f} / {sD / 160:.1f}")
    print(f"session overhead: setup {SETUP:.1f} s + {AFTER} s after the worker = {SETUP + AFTER:.1f} s")
    pilot = json.load(open(os.path.join(HERE, "m8b_pilot.json")))
    t4 = pilot["qwen3_4b_wall_secs_version15"]
    print(f"pilot: 5 runs, 4B seconds d0 {sum(v for k, v in t4.items() if '_d0_' in k):.1f}, "
          f"d1 {sum(v for k, v in t4.items() if '_d1_' in k):.1f}")
    for r1 in (1.37, 2.0, 3.0):
        print(f"  pilot GPU-h at r0 1.37, r1 {r1}: stress 300 s -> {pilot_estimate(pilot, 1.37, r1, 300):.2f}; "
              f"stress at the 900 s socket timeout -> {pilot_estimate(pilot, 1.37, r1, 900):.2f} (cap {CAP_PILOT / 3600:.1f})")
    print("\nTable 1: base model (r0 = r1 = 1.37, p = 0) times the multiplier m; k = 2 sessions of 20 tasks")
    for m in (1.0, 1.5, 2.0):
        ev = evaluate(per_task, 2, R0_PRIOR, R0_PRIOR, 0.0, m, a.reps)
        print(f"  x{m}: " + "; ".join(f"session {i + 1}: point {s['point_gpu_h']} (skipped {s['point_skipped']}), p50 / p90 / p99 "
                                      f"{s['p50_gpu_h']} / {s['p90_gpu_h']} / {s['p99_gpu_h']}, all start {100 * s['all_start_share']:.1f}%, "
                                      f"skipped p50 / p90 {s['skipped_p50']} / {s['skipped_p90']}" for i, s in enumerate(ev))
              + f"; total point {sum(s['point_gpu_h'] for s in ev):.2f}")
    print("\nTable 2: scenarios (r0 = 1.37; depth-1 ratio r1; degenerate-turn probability p per run, +383 s), m = 1.0")
    for r1 in (1.37, 2.0, 3.0):
        for p in (0.0, 0.05, 0.15):
            row = []
            for k in (2, 3):
                ev = evaluate(per_task, k, R0_PRIOR, r1, p, 1.0, a.reps)
                ok = all(s["p90_s"] <= CAP_MAIN and s["all_start_share"] >= 0.9 for s in ev)
                row.append(f"k={k}: point {sum(s['point_gpu_h'] for s in ev):.2f}, max session p90 {max(s['p90_gpu_h'] for s in ev):.2f}, "
                           f"min all-start {100 * min(s['all_start_share'] for s in ev):.1f}%{' (qualifies)' if ok else ''}")
            print(f"  r1 {r1}, p {p}: " + " | ".join(row))
    print("\nRule check at the prior (pilot ratios <= 1.37):")
    pl = plan(per_task, 0.0, 0.0, reps=a.reps)
    print("  " + json.dumps({k: v for k, v in pl.items() if k != "sessions"}) + "; sessions " +
          json.dumps([{x: s[x] for x in ("tasks", "point_gpu_h", "p90_gpu_h", "all_start_share")} for s in (pl["sessions"] or [])]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
