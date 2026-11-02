"""Inventory of oolongbench/oolong-synth at a pinned revision (2026-11-03): COUNTS AND IDS ONLY.

Reads only the metadata columns id, context_len, dataset, answer_type and context_window_id of every parquet shard
(range reads through HfFileSystem at the pinned commit; the text columns context_window_text,
context_window_text_with_labels, question and answer are never read). File sizes and LFS sha256 come from the HF API
tree listing at the same commit. Marks the context windows already used by this project (the runner's TASK_SETS).

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/oolong_inventory.py --out tools/oolong_inventory.json
Prints a summary (counts only) and writes the JSON (refuses to overwrite).
"""
import argparse, importlib.util, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "oolongbench/oolong-synth"
PIN = "81d2f8d9349f6ff329d695f9be494051e9f05cb9"
COLS = ["id", "context_len", "dataset", "answer_type", "context_window_id"]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    import pyarrow.parquet as pq
    from huggingface_hub import HfApi, HfFileSystem

    api, fs = HfApi(), HfFileSystem()
    head = api.list_repo_commits(REPO, repo_type="dataset")
    files = {f.path: f for f in api.list_repo_tree(REPO, repo_type="dataset", revision=PIN, recursive=True)
             if hasattr(f, "size") and f.path.endswith(".parquet")}
    rows = []
    for path in sorted(files):
        with fs.open(f"datasets/{REPO}@{PIN}/{path}", "rb") as f:
            t = pq.read_table(f, columns=COLS)
        split = os.path.basename(path).split("-")[0]
        for r in t.to_pylist():
            rows.append({**r, "split": split, "shard": path, "answer_type": str(r["answer_type"]).replace("ANSWER_TYPE.", "")})
    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    used_ids = {}
    for name, ids in r.TASK_SETS.items():
        for i in ids:
            used_ids.setdefault(int(i), []).append(name)
    groups = defaultdict(list)
    for x in rows:
        groups[(x["split"], x["dataset"], int(x["context_len"]))].append(x)
    inv, used_windows = [], set()
    for (split, ds, L), xs in sorted(groups.items()):
        win = defaultdict(list)
        for x in xs:
            win[int(x["context_window_id"])].append(x)
        wl = []
        for w, ws in sorted(win.items()):
            sets = sorted({n for x in ws for n in used_ids.get(int(x["id"]), [])})
            if sets:
                used_windows.add((split, ds, L, w))
            wl.append({"window_id": w, "tasks": len(ws), "answer_types": dict(sorted(Counter(x["answer_type"] for x in ws).items())),
                       "used_by_task_sets": sets})
        shards = sorted({x["shard"] for x in xs})
        inv.append({"split": split, "dataset": ds, "context_len": L, "tasks": len(xs), "windows": len(win),
                    "answer_types": dict(sorted(Counter(x["answer_type"] for x in xs).items())),
                    "windows_detail": wl,
                    "shards": [{"path": s, "size": files[s].size, "lfs_sha256": files[s].lfs.sha256 if files[s].lfs else None,
                                "rows_of_group": sum(x["shard"] == s for x in xs)} for s in shards]})
    out = {"note": "oolong-synth inventory: counts and ids only (metadata columns; no text read); tools/oolong_inventory.py",
           "repo": REPO, "revision": PIN, "main_head": head[0].commit_id, "commits_on_main": len(head),
           "newer_revision_exists": head[0].commit_id != PIN, "rows": len(rows),
           "shards": {p: {"size": f.size, "lfs_sha256": f.lfs.sha256 if f.lfs else None} for p, f in sorted(files.items())},
           "groups": inv}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(f"revision {PIN[:12]}; main head {head[0].commit_id[:12]} ({len(head)} commits); newer revision: {out['newer_revision_exists']}")
    print(f"{len(rows)} rows in {len(files)} shards")
    for g in inv:
        u = sum(bool(w["used_by_task_sets"]) for w in g["windows_detail"])
        print(f"{g['split']:10s} {g['dataset']:14s} {g['context_len']:>9,d}: {g['tasks']:4d} tasks, {g['windows']:3d} windows "
              f"(used {u}); per window {sorted(w['tasks'] for w in g['windows_detail'])}; {g['answer_types']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
