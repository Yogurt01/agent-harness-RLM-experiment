"""Task selection for the 131K prompt-effect experiment on new windows (docs/gap1-go-stop-rules.md, "131K prompt effect
on new windows"; written 2026-11-06 BEFORE the draw, after the cost estimate of tools/b131k_cost.py). COUNTS AND IDS
ONLY: reads tools/oolong_inventory.json (counts, used windows, shard list and LFS sha256 at the pinned revision
81d2f8d9...) and the metadata columns id, dataset, context_len, context_window_id and answer_type of the local shard
copies that hold the 131K rows of the four datasets (each sha256-checked against the inventory; a mismatch or a missing
shard is fatal; no text column is read). Writes dataset names, window ids, task ids and answer-type counts only.

Selection rule (fixed in this docstring before the draw; the file's sha256 is recorded in LOG.md before it is run):
1. Context length 131,072 tokens. Eligible answer types: COMPARISON, LABEL, NUMERIC, USER (DATE and MONTH_YEAR are
   excluded, as in tools/window_pick.py).
2. Datasets: the four datasets of the window replication, FIXED (not drawn again): app_reviews, formality, negation,
   yahoo (tools/window_pick.json). A window is a (split, dataset, context_window_id) group at 131,072 tokens.
3. Each of the four datasets must have exactly 2 windows at 131,072 tokens, neither used by an earlier task set
   (`used_by_task_sets` in the inventory, and no task id of the runner's current TASK_SETS in the window), each with
   >= 5 tasks of the eligible answer types. If any dataset fails, the script stops without a draw (no substitute
   dataset).
4. rng = random.Random(20261107). For each dataset in sorted name order and each of its 2 windows in ascending window id:
   rng.sample(sorted ids of that window's eligible tasks, 5). 4 datasets x 2 windows x 5 tasks = 40 tasks.
5. Task order of the task set (run order; a budget cut then leaves the windows balanced): position 1 of every window
   (windows in the order of step 4), then position 2 of every window, ..., position 5; "position" = order of the draw.
Nothing else (answer-type balance, shard, split) enters the draw.

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/b131k_pick.py --out tools/b131k_pick.json <shard.parquet> ...
Prints the four datasets with per-window answer-type counts and the draw (ids only); refuses to overwrite.
"""
import argparse, hashlib, importlib.util, json, os, random, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
LENGTH = 131072
TYPES = ("COMPARISON", "LABEL", "NUMERIC", "USER")
DATASETS = ("app_reviews", "formality", "negation", "yahoo")
SEED, N_PER_WINDOW = 20261107, 5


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

    spec = importlib.util.spec_from_file_location("run_rlm", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    used_ids = {int(i) for ids in runner.TASK_SETS.values() for i in ids}
    inv = json.load(open(a.inventory))
    groups = [g for g in inv["groups"] if g["context_len"] == LENGTH and g["dataset"] in DATASETS]
    if sorted(g["dataset"] for g in groups) != sorted(DATASETS):
        sys.exit("a dataset has no 131K group in the inventory; stopping without a draw")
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
            if int(x["context_len"]) == LENGTH and x["dataset"] in DATASETS:
                key = f"{split}/{x['dataset']}/{LENGTH}/{int(x['context_window_id'])}"
                types_of.setdefault(key, {})[int(x["id"])] = str(x["answer_type"]).replace("ANSWER_TYPE.", "")
    for g in groups:  # the metadata must agree with the inventory's counts
        for w in g["windows_detail"]:
            key = f"{g['split']}/{g['dataset']}/{LENGTH}/{w['window_id']}"
            if dict(sorted(Counter(types_of[key].values()).items())) != w["answer_types"]:
                sys.exit(f"answer-type counts of {key} differ from the inventory")
    report = {"rule": "tools/b131k_pick.py docstring", "revision": inv["revision"], "context_len": LENGTH,
              "eligible_types": list(TYPES), "rng_seed": SEED, "datasets": {}}
    ok_all = True
    for g in sorted(groups, key=lambda g: g["dataset"]):
        per = []
        for w in g["windows_detail"]:
            key = f"{g['split']}/{g['dataset']}/{LENGTH}/{w['window_id']}"
            n_el = sum(c for t, c in w["answer_types"].items() if t in TYPES)
            used = bool(w["used_by_task_sets"]) or bool(set(types_of[key]) & used_ids)
            per.append({"window_id": w["window_id"], "tasks": w["tasks"], "answer_types": w["answer_types"],
                        "eligible_tasks": n_el, "used": used})
        ok = len(per) == 2 and all(not p["used"] and p["eligible_tasks"] >= N_PER_WINDOW for p in per)
        report["datasets"][g["dataset"]] = {"split": g["split"], "windows": per, "eligible": ok}
        ok_all &= ok
    for ds, d in report["datasets"].items():
        print(f"  {d['split']:5s} {ds:12s} eligible={d['eligible']}: " +
              "; ".join(f"w{p['window_id']} {p['eligible_tasks']}/{p['tasks']} eligible {p['answer_types']}"
                        + (" USED" if p["used"] else "") for p in d["windows"]))
    if not ok_all:
        sys.exit("not every dataset has 2 unused 131K windows with >= 5 eligible tasks; stopping without a draw")
    rng = random.Random(SEED)
    windows = []
    for ds in sorted(DATASETS):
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
    report.update({"datasets_fixed": list(DATASETS), "windows": windows, "task_order": order, "tasks": len(order),
                   "answer_types_total": dict(sorted(Counter(t for w in windows for t, c in w["answer_types"].items()
                                                             for _ in range(c)).items()))})
    with open(a.out, "w") as f:
        json.dump(report, f, indent=1)
    for w in windows:
        print(f"  {w['split']}/{w['dataset']}/w{w['window_id']}: {sorted(w['task_ids'])} {w['answer_types']} {w['shards']}")
    print(f"40-task order written to {a.out}; answer types {report['answer_types_total']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
