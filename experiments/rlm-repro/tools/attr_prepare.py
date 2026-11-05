"""Run list of the one-feature prompt variants H1 and H2 (family "attribution"; docs/gap1-go-stop-rules.md, PROPOSED
2026-11-05). IDS ONLY: reads no data file, only the runner's task set "h40".

Rule (fixed before the draw):
  - new runs: arms H1 and H2 at depth 0, the 40 tasks of task set "h40" (option H) x seeds 1-4 at the 20,000-character
    cut = 320 run ids "oolong_<id>_d0_L20000_s<k>_H1" / "..._H2";
  - determinism sample: random.Random(20261105); first rng.sample(sorted v5 arm-P run ids, 10), then, with the same RNG,
    rng.sample(sorted v5 arm-L run ids, 10). The v5 run ids are built from the same task set and seeds
    ("oolong_<id>_d0_L20000_s<k>_P" / "..._L"), exactly as the runner names them.

Usage (from experiments/rlm-repro/): python -I tools/attr_prepare.py [--write]   (writes tools/attr_runs.json)
"""
import argparse, importlib.util, json, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261105
SEEDS = (1, 2, 3, 4)


def runner():
    spec = importlib.util.spec_from_file_location("run_rlm", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_id(task, seed, arm):
    return f"oolong_{task}_d0_L20000_s{seed}_{arm}"


def build(tasks):
    new = [run_id(t, s, a) for t in tasks for s in SEEDS for a in ("H1", "H2")]
    rng = random.Random(SEED)
    sample = []
    for arm in ("P", "L"):
        sample += rng.sample(sorted(run_id(t, s, arm) for t in tasks for s in SEEDS), 10)
    return {"rule": "tools/attr_prepare.py docstring", "seed": SEED, "new_runs": new, "determinism_sample": sample}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    out = build(runner().TASK_SETS["h40"])
    print(f"new runs {len(out['new_runs'])}; determinism sample {len(out['determinism_sample'])} "
          f"(P {sum(x.endswith('_P') for x in out['determinism_sample'])}, L {sum(x.endswith('_L') for x in out['determinism_sample'])})")
    if a.write:
        with open(os.path.join(HERE, "attr_runs.json"), "w") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print("written tools/attr_runs.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
