"""Map-extract pilot v2, parameter selection (docs/map-extract-pilot-v2.md): counts only — lines of the v1 S1 parts
by reply class (stopped; cut with an in-range "Line N" reference; cut without one) and their part index. No text printed.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/me2_dbg.py
"""
import sys, os, json, glob, re, statistics as st
T = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # experiments/rlm-repro
sys.path.insert(0, T + "/tools"); os.chdir(T)
import pyarrow.parquet as pq
R = "../../../analysis-raw/me"  # downloaded v1 outputs (raw, outside the repository)
rows = {json.loads(l)["run_id"]: json.loads(l) for l in open(f"{R}/oolong-s1/me/results.jsonl") if l.strip()}
ids = sorted({int(r["task_id"].split("_")[1]) for r in rows.values()}); ctx = {}
for p in sorted(glob.glob("../../../rlm-cache/shards19/data/*.parquet")):
    for x in pq.read_table(p, columns=["id", "context_window_text"], filters=[("id", "in", ids)]).to_pylist():
        ctx[f"oolong_{x['id']}"] = x["context_window_text"]
grp = {"stop": [], "cut_ref": [], "cut_noref": []}; part_idx = {"stop": [], "cut_ref": [], "cut_noref": []}
for rid, r in rows.items():
    c = ctx[r["task_id"]]; ev = json.load(open(f"{R}/oolong-s1/me/map_extract/{rid}.json"))["evidence"]
    for i, ((s, e, t), pp) in enumerate(zip(ev, r["map_extract"]["per_part"])):
        n = c.count("\n", s, e) + 1; ls, le = c.count("\n", 0, s) + 1, c.count("\n", 0, max(s, e - 1)) + 1
        k = "stop" if pp["finish"] == "stop" else ("cut_ref" if [x for x in re.findall(r"[Ll]ines?\s*(\d+)", t or "") if ls <= int(x) <= le] else "cut_noref")
        grp[k].append(n); part_idx[k].append(i + 1)
for k in grp:
    print(k, "count", len(grp[k]), "lines min/median/max", min(grp[k]), st.median(grp[k]), max(grp[k]), "part 1/2", part_idx[k].count(1), part_idx[k].count(2))
