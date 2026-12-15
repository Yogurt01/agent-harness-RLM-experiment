"""Map-extract pilot v2, parameter selection (docs/map-extract-pilot-v2.md): counts only — share of repeated lines in
the v1 S1 extraction replies, by reply class (no text printed).
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/me2_rep.py
"""
import sys, os, json, glob, re, statistics as st
T = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # experiments/rlm-repro
os.chdir(T)
import pyarrow.parquet as pq
R = "../../../analysis-raw/me"  # downloaded v1 outputs (raw, outside the repository)
rows = {json.loads(l)["run_id"]: json.loads(l) for l in open(f"{R}/oolong-s1/me/results.jsonl") if l.strip()}
ids = sorted({int(r["task_id"].split("_")[1]) for r in rows.values()}); ctx = {}
for p in sorted(glob.glob("../../../rlm-cache/shards19/data/*.parquet")):
    for x in pq.read_table(p, columns=["id", "context_window_text"], filters=[("id", "in", ids)]).to_pylist():
        ctx[f"oolong_{x['id']}"] = x["context_window_text"]
res = {"stop": [], "cut_ref": [], "cut_noref": []}
for rid, r in rows.items():
    c = ctx[r["task_id"]]; ev = json.load(open(f"{R}/oolong-s1/me/map_extract/{rid}.json"))["evidence"]
    for (s, e, t), pp in zip(ev, r["map_extract"]["per_part"]):
        ls, le = c.count("\n", 0, s) + 1, c.count("\n", 0, max(s, e - 1)) + 1
        k = "stop" if pp["finish"] == "stop" else ("cut_ref" if [x for x in re.findall(r"[Ll]ines?\s*(\d+)", t or "") if ls <= int(x) <= le] else "cut_noref")
        L = [x.strip() for x in (t or "").split("\n") if x.strip()]
        res[k].append((1 - len(set(L)) / len(L)) if L else 0.0)
for k, v in res.items():
    print(k, "n", len(v), "repeated-line share median", round(st.median(v), 3), "| replies with >50% repeated lines", sum(x > 0.5 for x in v))
