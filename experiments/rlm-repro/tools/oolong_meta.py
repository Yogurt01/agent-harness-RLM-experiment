"""Read only metadata columns of oolong-synth validation shards (no context text) to pick tasks."""
import json, sys
import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

fs = HfFileSystem()
cols = ["id", "dataset", "context_len", "answer_type", "task", "question", "answer", "context_window_id"]
rows = []
for i in range(9):
    path = f"datasets/oolongbench/oolong-synth/data/validation-0000{i}-of-00009.parquet"
    with fs.open(path, "rb") as f:
        t = pq.read_table(f, columns=cols)
    for r in t.to_pylist():
        r["shard"] = path.split("/")[-1]
        rows.append(r)
json.dump(rows, open(sys.argv[1], "w"))
print(len(rows), "rows")
