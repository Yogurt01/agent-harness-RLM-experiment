"""Task selection for the window-replication experiment (option C, 8 windows; written 2026-11-03 BEFORE the draw).
COUNTS AND IDS ONLY: reads tools/oolong_inventory.json (counts, used windows, shard list and LFS sha256 at the pinned
revision 81d2f8d9...) and the metadata columns id, dataset, context_len, context_window_id and answer_type of the local
shard copies that hold the 16K rows (each sha256-checked against the inventory; a mismatch or a missing shard is fatal;
no text column is read). Writes dataset names, window ids, task ids and answer-type counts only.

Selection rule (fixed in this docstring before the draw; the file's sha256 is recorded in LOG.md before it is run):
1. Context length 16,384 tokens, every split. Eligible answer types: COMPARISON, LABEL, NUMERIC, USER (DATE and
   MONTH_YEAR are excluded because the runner's scorer handles them in an unverified way).
2. A window is a (split, dataset, context_window_id) group at that length. A window used by any earlier task set of
   the runner (`used_by_task_sets` in the inventory, i.e. the runner's TASK_SETS) is not eligible.
3. A dataset is eligible iff it has exactly 2 windows at 16,384 tokens, neither of them used, and each of them has
   >= 5 tasks of the eligible answer types. (trec_coarse is therefore not eligible: both its 16K windows are used.)
4. rng = random.Random(20261103). Draw 4 datasets: rng.sample(sorted eligible dataset names, 4).
5. Then, with the same rng, for each drawn dataset in sorted name order and each of its 2 windows in ascending window
   id: rng.sample(sorted ids of that window's eligible tasks, 5). 4 datasets x 2 windows x 5 tasks = 40 tasks.
6. Task order of the task set (run order; a budget cut then leaves the windows balanced): position 1 of every window
   (windows in the order of step 5), then position 2 of every window, ..., position 5; "position" = order of the draw.
Nothing else (answer-type balance, shard, split) enters the draw.

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/window_pick.py --out tools/window_pick.json <shard.parquet> ...
Prints the eligible datasets with per-window answer-type counts and the draw (ids only); refuses to overwrite.
"""
import argparse, hashlib, json, os, random, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
LENGTH = 16384
TYPES = ("COMPARISON", "LABEL", "NUMERIC", "USER")
SEED, N_DATASETS, N_PER_WINDOW = 20261103, 4, 5


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", default=os.path.join(HERE, "oolong_inventory.json"))
    ap.add_argument("--out", required=True)
    ap.add_argument("shards", nargs="+")
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    import pyarrow.parquet as pq

    inv = json.load(open(a.inventory))
    groups = [g for g in inv["groups"] if g["context_len"] == LENGTH]
    need = {s["path"]: s["lfs_sha256"] for g in groups for s in g["shards"]}
    local = {}
    for p in a.shards:
        name = "data/" + os.path.basename(p)
        if name in need:
            if sha256(p) != need[name]:
                sys.exit(f"sha256 mismatch for {name}")
            local[name] = p
    missing = sorted(set(need) - set(local))
    if missing:
        sys.exit(f"missing shards: {missing}")
    types_of = {}  # "split/dataset/length/window" -> {task id: answer type}
    for name, p in sorted(local.items()):
        split = os.path.basename(p).split("-")[0]
        t = pq.read_table(p, columns=["id", "dataset", "context_len", "context_window_id", "answer_type"])
        for x in t.to_pylist():
            if int(x["context_len"]) == LENGTH:
                key = f"{split}/{x['dataset']}/{LENGTH}/{int(x['context_window_id'])}"
                types_of.setdefault(key, {})[int(x["id"])] = str(x["answer_type"]).replace("ANSWER_TYPE.", "")
    for g in groups:  # the metadata must agree with the inventory's counts
        for w in g["windows_detail"]:
            key = f"{g['split']}/{g['dataset']}/{LENGTH}/{w['window_id']}"
            if dict(sorted(Counter(types_of[key].values()).items())) != w["answer_types"]:
                sys.exit(f"answer-type counts of {key} differ from the inventory")
    report = {"rule": "tools/window_pick.py docstring", "revision": inv["revision"], "context_len": LENGTH,
              "eligible_types": list(TYPES), "rng_seed": SEED, "datasets": {}}
    eligible = []
    for g in sorted(groups, key=lambda g: g["dataset"]):
        ws = g["windows_detail"]
        per = []
        for w in ws:
            n_el = sum(c for t, c in w["answer_types"].items() if t in TYPES)
            per.append({"window_id": w["window_id"], "tasks": w["tasks"], "answer_types": w["answer_types"],
                        "eligible_tasks": n_el, "used": bool(w["used_by_task_sets"])})
        ok = len(ws) == 2 and all(not p["used"] and p["eligible_tasks"] >= N_PER_WINDOW for p in per)
        report["datasets"][g["dataset"]] = {"split": g["split"], "windows": per, "eligible": ok}
        if ok:
            eligible.append(g["dataset"])
    rng = random.Random(SEED)
    drawn = rng.sample(sorted(eligible), N_DATASETS)
    windows = []
    for ds in sorted(drawn):
        g = next(g for g in groups if g["dataset"] == ds)
        for w in sorted(g["windows_detail"], key=lambda w: w["window_id"]):
            key = f"{g['split']}/{ds}/{LENGTH}/{w['window_id']}"
            types = types_of[key]
            ids = sorted(i for i, t in types.items() if t in TYPES)
            pick = rng.sample(ids, N_PER_WINDOW)
            windows.append({"split": g["split"], "dataset": ds, "window_id": w["window_id"], "task_ids": pick,
                            "answer_types": dict(sorted(Counter(types[i] for i in pick).items())),
                            "shards": [s["path"] for s in g["shards"]]})
    order = [w["task_ids"][k] for k in range(N_PER_WINDOW) for w in windows]
    report.update({"eligible_datasets": eligible, "drawn_datasets_in_draw_order": drawn, "windows": windows,
                   "task_order": order, "tasks": len(order),
                   "answer_types_total": dict(sorted(Counter(t for w in windows for t, c in w["answer_types"].items()
                                                             for _ in range(c)).items()))})
    with open(a.out, "w") as f:
        json.dump(report, f, indent=1)
    print(f"eligible datasets ({len(eligible)}): {eligible}")
    for ds, d in report["datasets"].items():
        print(f"  {d['split']:10s} {ds:12s} eligible={d['eligible']}: " +
              "; ".join(f"w{p['window_id']} {p['eligible_tasks']}/{p['tasks']} eligible {p['answer_types']}"
                        + (" USED" if p["used"] else "") for p in d["windows"]))
    print(f"drawn (draw order): {drawn}")
    for w in windows:
        print(f"  {w['split']}/{w['dataset']}/w{w['window_id']}: {sorted(w['task_ids'])} {w['answer_types']} {w['shards']}")
    print(f"40-task order written to {a.out}; answer types {report['answer_types_total']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
