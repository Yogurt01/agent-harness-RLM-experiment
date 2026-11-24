"""GPU-hour estimate of the clean depth-0 baseline sessions (family "clean baseline"; 2026-11-25) from MEASURED per-run
times. Reads only run_id, depth, arm, seed, status and wall_secs of outputs/v5/results.jsonl (arms P and L),
outputs/attr/attr/results.jsonl (H1, H2) and outputs/stepA/results.jsonl (depth 1), and the setup stages of
outputs/attr/timings.json (no score, no response).

Assumptions [Hyp]:
  - an L0 run takes as long as the v5 arm-L run of the same task and seed (point model); sensitivity: as long as the
    slowest of the four measured depth-0 arms (P, L, H1, H2) of the same task and seed ("max" model);
  - a sampled run takes its own measured time (L: v5; d1: Step A);
  - session GPU-h = (setup + sum of run times + 300 s saving) / 3600; setup = version 16's measured setup (install,
    download, vLLM start, sanity: 933.3 s), the largest of the 16K sessions;
  - resampling: for each of the 160 task-seed positions in run order one measured block (the L0 time and, in the
    fallback sessions, the d1 and L times of one task-seed) is drawn with replacement; the sampled runs of a position keep
    their own times; 100,000 repetitions, seed 20261125; times scaled by 1.0, 1.5 or 2.0. The worker starts no run within
    1,020 s (900 s task cap + 120 s) of its deadline (cap - setup - 300 s); later runs are skipped (re-run step).
Sessions: cb-main (cap 28,800 s), cb-full-d1 and cb-full-d1-L (registered fallbacks; cap 41,400 s each).
Checks (exit 1 if one fails): for cb-main, the resampled 99th percentile is below the cap and every run starts in >= 99%
of repetitions both with the point model at x1.5 and with the max model at x1.0; for cb-full-d1, the same with the
point model at x1.0. (cb-full-d1-L may skip runs; they go to the re-run step of the data rules.)

Usage (from experiments/rlm-repro/): python3 -I -B tools/cb_cost.py [--reps 100000]
"""
import argparse, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "outputs")
SEEDS = ("1", "2", "3", "4")
CAPS = {"cb-main": 28800.0, "cb-full-d1": 41400.0, "cb-full-d1-L": 41400.0}
SAVE, GUARD = 300.0, 1020.0


def times(path, depth, arm):
    out = {}
    for line in open(path):
        d = json.loads(line)
        if str(d.get("depth")) == depth and str(d.get("arm")) == arm and str(d.get("seed")) in SEEDS \
                and d.get("status") not in (None, "", "skipped_budget"):
            out.setdefault((str(d["task_id"]), str(d["seed"])), float(d["wall_secs"]))
    return out


def setup_secs():
    t = json.load(open(os.path.join(OUT, "attr", "timings.json")))
    return sum(r["secs"] for r in t if not str(r["stage"]).startswith("worker"))


def pctl(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=100000)
    a = ap.parse_args(argv)
    v5 = os.path.join(OUT, "v5", "results.jsonl")
    P, L = times(v5, "0", "P"), times(v5, "0", "L")
    H1 = times(os.path.join(OUT, "attr", "attr", "results.jsonl"), "0", "H1")
    H2 = times(os.path.join(OUT, "attr", "attr", "results.jsonl"), "0", "H2")
    D1 = times(os.path.join(OUT, "stepA", "results.jsonl"), "1", "lib")
    keys = sorted(L, key=lambda k: (list(dict.fromkeys(x[0] for x in L)).index(k[0]), k[1]))
    if not all(len(x) == 160 for x in (P, L, H1, H2, D1)) or any(k not in x for k in keys for x in (P, H1, H2, D1)):
        raise SystemExit("measured times incomplete")
    runs = json.load(open(os.path.join(HERE, "cb_runs.json")))
    key_of = lambda rid: (rid.split("_d")[0], rid.split("_s")[1].split("_")[0])
    sL = {key_of(x) for x in runs["determinism_sample_L"]}
    sD = {key_of(x) for x in runs["determinism_sample_d1"]}
    setup = setup_secs()
    l0 = {"point": {k: L[k] for k in keys}, "max": {k: max(P[k], L[k], H1[k], H2[k]) for k in keys}}
    print(f"measured: setup {setup:.1f} s; per run mean P {sum(P.values()) / 160:.1f}, L {sum(L.values()) / 160:.1f}, "
          f"H1 {sum(H1.values()) / 160:.1f}, H2 {sum(H2.values()) / 160:.1f}, d1 {sum(D1.values()) / 160:.1f} s; max over "
          f"the four depth-0 arms per task-seed: mean {sum(l0['max'].values()) / 160:.1f}, largest {max(l0['max'].values()):.1f} s")

    def plan(session, model, k):
        """Run times of one task-seed position (in worker order: L, L0, d1)."""
        x = []
        if (session == "cb-main" and k in sL) or session == "cb-full-d1-L":
            x.append(L[k])
        x.append(l0[model][k])
        if (session == "cb-main" and k in sD) or session != "cb-main":
            x.append(D1[k])
        return x

    checks = {}
    rng = random.Random(20261125)
    for session, cap in CAPS.items():
        window = cap - setup - SAVE
        for model in ("point", "max"):
            central = sum(sum(plan(session, model, k)) for k in keys)
            n_runs = sum(len(plan(session, model, k)) for k in keys)
            for scale in (1.0, 1.5, 2.0):
                point = (setup + scale * central + SAVE) / 3600
                gh, sk_all, all_start = [], [], 0
                for _ in range(a.reps):
                    t, sk = 0.0, 0
                    for k in keys:
                        draw = rng.choice(keys)
                        # the position's sampled runs keep their own times; the other runs take the drawn block's
                        xs = []
                        if (session == "cb-main" and k in sL) or session == "cb-full-d1-L":
                            xs.append(L[k] if session == "cb-main" else L[draw])
                        xs.append(l0[model][draw])
                        if session == "cb-main" and k in sD:
                            xs.append(D1[k])
                        elif session != "cb-main":
                            xs.append(D1[draw])
                        for x in xs:
                            if t + GUARD > window:
                                sk += 1
                            else:
                                t += scale * x
                    gh.append(min(cap, setup + t + SAVE) / 3600)
                    sk_all.append(sk)
                    all_start += sk == 0
                share = all_start / a.reps
                print(f"{session} (cap {cap:.0f} s = {cap / 3600:.1f} h), L0 {model} model, x{scale}: runs {n_runs}; point "
                      f"{point:.2f} GPU-h; resampled p50 {pctl(gh, .5):.2f}, p90 {pctl(gh, .9):.2f}, p99 {pctl(gh, .99):.2f}, "
                      f"max {max(gh):.2f}; all runs start in {100 * share:.1f}% (skipped p99 {pctl(sk_all, .99)})")
                if session == "cb-main" and (model, scale) in (("point", 1.5), ("max", 1.0)):
                    checks[f"cb-main {model} x{scale}: p99 < cap, every run starts in >= 99%"] = \
                        pctl(gh, .99) * 3600 < cap and share >= .99
                if session == "cb-full-d1" and model == "point" and scale == 1.0:
                    checks["cb-full-d1 point x1.0: p99 < cap, every run starts in >= 99%"] = pctl(gh, .99) * 3600 < cap and share >= .99
    for name, ok in checks.items():
        print(f"check {name}: {int(ok)}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
