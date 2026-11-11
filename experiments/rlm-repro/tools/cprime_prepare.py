"""Pilot task list of the second-model redesign (c'): Qwen3-8B at 16K with an enforced task limit
(docs/gap1-go-stop-rules.md, "Second model, redesign (c')"; PROPOSED 2026-11-09). The rule below is fixed before the
draw; the sha256 of this file is recorded in LOG.md before it is run. Reads ONLY ids and process fields (run_id, status,
subcalls_completed, wall_secs) of outputs/wrep/wrep/results.jsonl; never scores, context text, questions, labels or
model text.

Rule (an extension of tools/m8b_prepare.py item 1, whose 3 drawn tasks tools/m8b_pilot.json lists; EXCLUDED from every
analysis; no scores):
  Candidates and eligible tasks exactly as in tools/m8b_prepare.py item 1: the 40 window-replication tasks (wrep40;
  none in h40, none of the 10 trec_coarse 16K tasks held out for Phase 2); eligible = those whose version-15 depth-1
  run at seed 1 has subcalls_completed >= 1.
  Draw: random.Random(20261106).sample(sorted eligible ids, 5), the same generator and seed as the earlier draw of 3.
  For a population of 9 the first 3 of this sample equal the earlier draw (Python's sample picks one position at a time);
  the script refuses if they do not equal tools/m8b_pilot.json "task_ids", in order.
  Pilot runs, seed 1: depth 0 arms P and L for the FIRST drawn task only (as before), and depth 1 for each of the
  5 drawn tasks: 7 run ids in the worker's task-major order (per task P, L, then d1).
  Why 5 depth-1 runs: the pilot cap is 2.0 GPU-h (7,200 s). With the version-17 setup (301.7 s), the two depth-0 runs
  (223.0 s measured in version 17), the stress phase's reserve (1,200 s), the 300 s save margin and the start guard of
  the redesign (1,320 s), the n-th depth-1 run starts in time when 223.0 + (n - 1) x 920 <= 7,200 - 301.7 - 300 - 1,200
  - 1,320 = 4,078.3, i.e. n <= 5, assuming every depth-1 run lasts about 920 s (900 s limit + about one sub-call);
  the pre-registration gives the cost table.
  The version-15 (Qwen3-4B) wall_secs of the 7 run ids are written next to them (denominators of the time ratios).

Writes tools/cprime_pilot.json (ids, counts and times only).

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/cprime_prepare.py [--write]
"""
import argparse, importlib.util, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEED, N_TASKS = 20261106, 5


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wrep", default=os.path.join(HERE, "..", "outputs", "wrep", "wrep", "results.jsonl"))
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    mp = load("m8b_prepare", os.path.join(HERE, "m8b_prepare.py"))  # first_rows and runner(), unchanged
    r = mp.runner()
    rows = mp.first_rows(a.wrep)
    ids = sorted(r.OOLONG_IDS_WREP)
    eligible = [i for i in ids if rows.get(f"oolong_{i}_d1_L20000_s1", {}).get("subcalls_completed", 0) >= 1]
    if len(eligible) < N_TASKS:
        print(f"only {len(eligible)} eligible tasks; refusing"); return 1
    drawn = random.Random(SEED).sample(eligible, N_TASKS)
    old = json.load(open(os.path.join(HERE, "m8b_pilot.json")))["task_ids"]
    if drawn[:3] != old:
        print("the first 3 drawn tasks differ from tools/m8b_pilot.json; refusing"); return 1
    h40 = set(r.TASK_SETS["h40"])
    if any(t in h40 for t in drawn):
        print("a drawn task is in h40; refusing"); return 1
    runs = [x for k, t in enumerate(drawn) for x in ((f"oolong_{t}_d0_L20000_s1_P", f"oolong_{t}_d0_L20000_s1_L") if k == 0 else ())
            + (f"oolong_{t}_d1_L20000_s1",)]
    if any(rows.get(x, {}).get("status") is None for x in runs):
        print("a pilot run id has no executed version-15 row; refusing"); return 1
    times = {x: rows[x]["wall_secs"] for x in runs}
    pilot = {"purpose": "second-model redesign (c') pilot (Qwen3-8B, 2026-11-09): EXCLUDED from every analysis; no scores "
                        "computed or read", "rule": "tools/cprime_prepare.py docstring", "seed": SEED, "candidates": len(ids),
             "eligible": len(eligible), "task_ids": drawn, "first_3_equal_m8b_pilot": True, "seed_per_run": 1,
             "run_ids": runs, "qwen3_4b_wall_secs_version15": times}
    print(f"pilot (c'): {len(eligible)} of {len(ids)} wrep40 tasks eligible; drawn {len(drawn)} tasks (first 3 = the "
          f"earlier draw), {len(runs)} runs; version-15 seconds: d0 {sum(v for k, v in times.items() if '_d0_' in k):.1f}, "
          f"d1 {sum(v for k, v in times.items() if '_d1_' in k):.1f}, max d1 {max(v for k, v in times.items() if '_d1_' in k):.1f}")
    if a.write:
        json.dump(pilot, open(os.path.join(HERE, "cprime_pilot.json"), "w"), indent=1)
        print("written: tools/cprime_pilot.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
