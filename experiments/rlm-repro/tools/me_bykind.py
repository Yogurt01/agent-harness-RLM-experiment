"""Map-extract pilot, supplementary descriptive table (not part of the registered tool `me_analysis.py`; written and run
once after it, 2026-12-16): S1 official score and fully correct share by question kind (`subcall_repeat_analysis.scope_rule`,
as in results/coverage-gate.md), B1 seed 1 vs ME; and up / down counts of ME - B1 with |difference| >= 0.01. Counts only;
the output is scanned for label names and questions.
Usage: me_bykind.py <ME S1 output folder> <shards glob>"""
import sys, os, glob, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); os.chdir(os.path.join(HERE, ".."))
import pyarrow.parquet as pq
import me_analysis as ma
can = ma.load("cg_analysis.py")
b1, tasks = ma.s1_rows_b1(can)
me = ma.s1_rows_me(os.path.join(sys.argv[1], "me", "results.jsonl"), can)
sra = can.load("subcall_repeat_analysis.py")
ids = sorted({int(t.split("_")[1]) for t in tasks}); shard = {}
for path in sorted(glob.glob(sys.argv[2])):
    for x in pq.read_table(path, columns=["id", "dataset", "context_window_text_with_labels", "question", "task", "answer_type"], filters=[("id", "in", ids)]).to_pylist():
        shard[f"oolong_{x['id']}"] = x
labels_of = {}
for x in shard.values():
    labels_of.setdefault(x["dataset"], set()).update(g.lower() for *_, g in sra.parse_lines(x["context_window_text_with_labels"], True) if g)
kind = {t: sra.scope_rule(shard[t]["question"], shard[t]["task"], shard[t]["answer_type"], sorted(labels_of[shard[t]["dataset"]]))["kind"] for t in tasks}
out = {}
for k in sorted(set(kind.values())):
    ts = [t for t in tasks if kind[t] == k]
    sc = lambda rows, t: rows[t].get("score") or 0.0
    d = [sc(me, t) - sc(b1, t) for t in ts]
    out[k] = {"tasks": len(ts), "B1_official": round(100 * sum(sc(b1, t) for t in ts) / len(ts), 2), "ME_official": round(100 * sum(sc(me, t) for t in ts) / len(ts), 2),
              "B1_fc": round(100 * sum(sc(b1, t) == 1.0 for t in ts) / len(ts), 2), "ME_fc": round(100 * sum(sc(me, t) == 1.0 for t in ts) / len(ts), 2),
              "up": sum(x > 0 for x in d), "down": sum(x < 0 for x in d), "tied": sum(x == 0 for x in d)}
d = [me[t].get("score", 0) - b1[t].get("score", 0) for t in tasks]
out["_all_abs_ge_0.01"] = {"up": sum(x >= 0.01 for x in d), "down": sum(x <= -0.01 for x in d), "small_nonzero": sum(0 < abs(x) < 0.01 for x in d), "zero": sum(x == 0 for x in d)}
fcd = [(me[t].get("score") == 1.0) - (b1[t].get("score") == 1.0) for t in tasks]
out["_fc_up_down_tied"] = {"up": fcd.count(1), "down": fcd.count(-1), "tied": fcd.count(0)}
text = json.dumps(out, indent=1)
hits = sra.output_scan(text, set().union(*labels_of.values()), [x["question"] for x in shard.values()])
assert not (hits[0] or hits[1]), "output scan hit"
print(text)
