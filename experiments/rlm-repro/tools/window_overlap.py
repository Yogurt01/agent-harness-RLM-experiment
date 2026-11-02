"""Instance overlap between OOLONG-synth trec_coarse context windows (2026-11-03): COUNTS ONLY.

For every validation trec_coarse row of the given shards (local copies, sha256 checked by the caller), the instance text of
each "|| Instance:" line of context_window_text is hashed in memory (sha256); per (context length, window id) the set of
hashes is kept. Prints per window the number of instance lines and distinct instances, and for every pair of windows at
the given lengths the number of shared distinct instances. Never prints, saves or returns text or hashes.

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/window_overlap.py --lengths 8192,16384,32768,65536,131072 <shard.parquet> ...
"""
import argparse, hashlib, json, sys
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lengths", required=True)
    ap.add_argument("shards", nargs="+")
    a = ap.parse_args()
    import pyarrow.parquet as pq

    lengths = {int(x) for x in a.lengths.split(",")}
    inst, lines, tasks = defaultdict(set), defaultdict(int), defaultdict(int)
    seen_rows = set()
    for p in a.shards:
        t = pq.read_table(p, columns=["id", "dataset", "context_len", "context_window_id", "context_window_text"])
        for r in t.to_pylist():
            if r["dataset"] != "trec_coarse" or int(r["context_len"]) not in lengths:
                continue
            k = (int(r["context_len"]), int(r["context_window_id"]))
            tasks[k] += 1
            if (k, r["id"]) in seen_rows or tasks[k] > 1 and k in lines:
                continue  # all tasks of a window share one context; hash it once
            seen_rows.add((k, r["id"]))
            for ln in (r["context_window_text"] or "").splitlines():
                if "|| Instance:" in ln:
                    lines[k] += 1
                    inst[k].add(hashlib.sha256(ln.split("|| Instance:", 1)[1].strip().encode()).hexdigest())
    keys = sorted(inst)
    out = {"windows": [{"context_len": L, "window_id": w, "tasks": tasks[(L, w)], "instance_lines": lines[(L, w)],
                        "distinct_instances": len(inst[(L, w)])} for L, w in keys],
           "shared_distinct_instances": [{"a": f"{L1}/{w1}", "b": f"{L2}/{w2}", "shared": len(inst[(L1, w1)] & inst[(L2, w2)])}
                                         for i, (L1, w1) in enumerate(keys) for (L2, w2) in keys[i + 1:]]}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
