"""Task lists for the second-model experiment (Qwen3-8B at 16K; docs/gap1-go-stop-rules.md, "Second model";
PROPOSED 2026-11-06). The rule below is fixed before the draw; the sha256 of this file is recorded in LOG.md before it
is run. Reads ONLY ids and process fields (run_id, status, subcalls_completed, wall_secs); never scores, context text,
questions, labels or model text.

1. Pilot tasks (EXCLUDED from every analysis; no scores). Candidates: the 40 window-replication tasks (task set wrep40,
   kernel/run_rlm.py OOLONG_IDS_WREP; none of them is in h40, and none of the 10 trec_coarse 16K tasks held out for
   Phase 2 is touched). Eligible: the tasks whose version-15 depth-1 run at seed 1 (run id oolong_<id>_d1_L20000_s1 in
   outputs/wrep/wrep/results.jsonl, first executed copy) has subcalls_completed >= 1, so that every pilot task
   exercises the sub-call path at depth 1 for the 4B. Draw: random.Random(20261106).sample(sorted eligible ids, 3); if
   fewer than 3 are eligible, all eligible ids plus, with the same RNG, a sample of the others to make 3.
   Pilot runs (amended 2026-11-06 after the draw and before any GPU run, see LOG.md; the drawn tasks are unchanged):
   seed 1; depth 1 (arm d1) for each of the 3 drawn tasks, and depth 0 (arms P and L) for the FIRST drawn task only:
   5 run ids, in the worker's task-major order (per task P, L, then d1). The first version listed P, L and d1 for all 3
   tasks (9 runs), which exceeds the pilot's 0.56 GPU-h target at the measured version-16 session overhead. The
   version-15 wall_secs of the same run ids (Qwen3-4B) are written next to them: they are the denominators of the
   pilot's time ratios (gap1-go-stop-rules.md, "Pilot -> main session rules").
2. The h40 window file for tools/wrep_t2_decomposition.py (its --pick format): the 40 h40 tasks grouped by
   context_window_id (tools/oolong_val_meta.json: fields id, dataset, context_len, context_window_id only), dataset
   trec_coarse.

Writes tools/m8b_pilot.json and tools/m8b_pick_h40.json (ids, counts and times only).

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/m8b_prepare.py [--write]
"""
import argparse, importlib.util, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261106


def runner():
    spec = importlib.util.spec_from_file_location("run_rlm", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def first_rows(path):
    out = {}
    for line in open(path):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("status") in (None, "", "skipped_budget") or not d.get("run_id"):
            continue
        out.setdefault(d["run_id"], {"status": d["status"], "subcalls_completed": d.get("subcalls_completed") or 0,
                                     "wall_secs": d.get("wall_secs")})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wrep", default=os.path.join(HERE, "..", "outputs", "wrep", "wrep", "results.jsonl"))
    ap.add_argument("--meta", default=os.path.join(HERE, "oolong_val_meta.json"))
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    r = runner()
    rows = first_rows(a.wrep)
    ids = sorted(r.OOLONG_IDS_WREP)
    eligible = [i for i in ids if rows.get(f"oolong_{i}_d1_L20000_s1", {}).get("subcalls_completed", 0) >= 1]
    rng = random.Random(SEED)
    if len(eligible) >= 3:
        drawn = rng.sample(eligible, 3)
    else:
        drawn = list(eligible) + rng.sample([i for i in ids if i not in eligible], 3 - len(eligible))
    runs = [x for k, t in enumerate(drawn) for x in ((f"oolong_{t}_d0_L20000_s1_P", f"oolong_{t}_d0_L20000_s1_L") if k == 0 else ())
            + (f"oolong_{t}_d1_L20000_s1",)]
    if any(rows.get(x, {}).get("status") is None for x in runs):
        print("a pilot run id has no executed version-15 row; refusing"); return 1
    times = {x: rows[x]["wall_secs"] for x in runs}
    pilot = {"purpose": "second-model pilot (Qwen3-8B, 2026-11-06): EXCLUDED from every analysis; no scores computed or read",
             "rule": "tools/m8b_prepare.py docstring, item 1", "seed": SEED, "candidates": len(ids), "eligible": len(eligible),
             "task_ids": drawn, "seed_per_run": 1, "run_ids": runs, "qwen3_4b_wall_secs_version15": times}
    meta = json.load(open(a.meta))
    h40 = set(r.TASK_SETS["h40"])
    win = {}
    for m in meta:  # fields id, dataset, context_len, context_window_id only
        if m["id"] in h40:
            if m["dataset"] != "trec_coarse" or m["context_len"] != 16384:
                print("h40 metadata mismatch; refusing"); return 1
            win.setdefault(m["context_window_id"], []).append(m["id"])
    if sorted(i for v in win.values() for i in v) != sorted(h40):
        print("h40 windows incomplete; refusing"); return 1
    pick = {"purpose": "h40 grouped by context window, in the --pick format of tools/wrep_t2_decomposition.py (second-model experiment)",
            "rule": "tools/m8b_prepare.py docstring, item 2",
            "windows": [{"dataset": "trec_coarse", "window_id": w, "task_ids": sorted(v)} for w, v in sorted(win.items())]}
    print(f"pilot: {len(eligible)} of {len(ids)} wrep40 tasks eligible; drawn {len(drawn)} tasks, {len(runs)} runs; "
          f"version-15 seconds of these runs: {sum(times.values()):.1f}")
    print(f"h40 windows: {[(w['window_id'], len(w['task_ids'])) for w in pick['windows']]}")
    if a.write:
        json.dump(pilot, open(os.path.join(HERE, "m8b_pilot.json"), "w"), indent=1)
        json.dump(pick, open(os.path.join(HERE, "m8b_pick_h40.json"), "w"), indent=1)
        print("written: tools/m8b_pilot.json, tools/m8b_pick_h40.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
