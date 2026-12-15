"""Map-extract pilot v2: parameter selection (docs/map-extract-pilot-v2.md, "Parameter selection (deviation)"). Counts only;
no score is read and no dataset text is printed. Offline: no model call, no network.
ME v2 parameter selection (counts only; no score read): projected cut share per (part tokens C, max_tokens M) from the
v1 output-length rates (tokens per context line), and GPU-h. Method as in the earlier projection:
  known rate, stop reply:  r = completion_tokens / lines of the v1 part
  known rate, cut reply with in-range "Line N" refs:  r = 1024 / (max ref - first line of the part + 1)
  unknown (cut, no usable ref): low bound r = 1024 / lines of the v1 part; upper bound: counted as cut
  projection: a v2 part with n lines is cut iff r * n > M; shares averaged over all (v1 part, v2 part) pairs.
  low = unknowns at their rate lower bound; point = known parts only; upper = unknowns counted as cut.
Rules (printed at the end): old rule (order of 2026-12-16, infeasible): upper <= 0.05 on both benchmarks, lowest point
GPU-h; new rule (deviation, project lead 2026-12-16): point < 0.05 on both benchmarks, lowest point GPU-h.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/me2_select.py
"""
import sys, os, json, glob, re, time, statistics as st, collections
T = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # experiments/rlm-repro
sys.path.insert(0, T + "/tools"); os.chdir(T)
import pyarrow.parquet as pq
from tokenizers import Tokenizer
from contextlib import contextmanager
import me_build as mb
ma = mb.load("me_analysis_v1", T + "/tools/me_analysis.py")
can = ma.load("cg_analysis.py")
tok = Tokenizer.from_file("../../../analysis-raw/qwen3-tokenizer/tokenizer.json")
cnt = lambda t: len(tok.encode(t, add_special_tokens=False).ids)
ns = {"json": json, "time": time, "contextmanager": contextmanager}; exec(mb.me_src(), ns)
R = "../../../analysis-raw/me"  # downloaded v1 outputs (raw, outside the repository)
rows = lambda b: {json.loads(l)["run_id"]: json.loads(l) for l in open(f"{R}/{b}/me/results.jsonl") if l.strip()}
b1, tasks = ma.s1_rows_b1(can)
ids = [int(t.split("_")[1]) for t in tasks]
s1 = {}
for p in sorted(glob.glob("../../../rlm-cache/shards19/data/*.parquet")):
    for x in pq.read_table(p, columns=["id", "context_window_text", "question", "dataset"], filters=[("id", "in", ids)]).to_pylist():
        s1[f"oolong_{x['id']}"] = x
hab = mb.load("ha_build", T + "/tools/ha_build.py"); hgb = mb.load("hg_build", T + "/tools/hg_build.py")
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    qi = hgb.load_text(hab.build_text("ha-a"), tmp, "sel_runner").question_instruction
data = {x["_id"]: x for x in json.load(open("../../../analysis-raw/longbench-v2/data.json"))}
cb = mb.load("cqd1_build", T + "/tools/cqd1_build.py", mb.CQD1_BUILD_SHA); rns = {}; exec(cb.ROOT_FN_SRC, rns)
cq_tasks = can.cq_task_ids()
items = {"S1": [(s1[t]["context_window_text"], f"{qi(s1[t]['dataset'])}\n\nQuestion: {s1[t]['question']}") for t in tasks],
         "CodeQA": [(data[t]["context"], rns["codeqa_root_prompt"](data[t])) for t in cq_tasks]}
ctx_of = {"S1": lambda tid: s1[tid]["context_window_text"], "CodeQA": lambda tid: data[tid.removeprefix("codeqa_")]["context"]}
cr = ma.cq_rows(["../../../analysis-raw/codeqa-d1/k1/codeqa_d1/results.jsonl"], "lib", can)
walls = {"S1": [r.get("wall_secs") or 0.0 for r in b1.values()], "CodeQA": [r.get("wall_secs") or 0.0 for r in cr.values()]}
# v1 rates
rates = {}
for b, d in (("S1", "oolong-s1"), ("CodeQA", "codeqa-s1")):
    known, unknown = [], []
    for rid, r in rows(d).items():
        c = ctx_of[b](r["task_id"]); ev = json.load(open(f"{R}/{d}/me/map_extract/{rid}.json"))["evidence"]
        for (s, e, t), pp in zip(ev, r["map_extract"]["per_part"]):
            n = c.count("\n", s, e) + 1; ls, le = c.count("\n", 0, s) + 1, c.count("\n", 0, max(s, e - 1)) + 1
            if pp["finish"] == "stop":
                known.append(pp["completion_tokens"] / n)
            else:
                refs = [int(x) for x in re.findall(r"[Ll]ines?\s*(\d+)", t or "") if ls <= int(x) <= le]
                if refs:
                    known.append(1024 / (max(refs) - ls + 1))
                else:
                    unknown.append(1024 / n)
    rates[b] = (known, unknown)
    print(b, "v1 parts", len(known) + len(unknown), "known rate", len(known), "unknown (cut, no usable ref)", len(unknown))
SETUP, PRE, GP, GH, BUD, RC = 230.0, 3000.0, 60.0, 32.0, 600.0, 930.0
out = {}
for C, M in ((4000, 2048), (4000, 4096), (3000, 3072), (2000, 2048)):
    row = {}
    for b in ("S1", "CodeQA"):
        nlines, ptoks, pr = [], [], []
        for c, q in items[b]:
            ps = ns["me_chunks"](c, cnt, C); pr.append(len(ps))
            nlines += [c.count("\n", s, e) + 1 for s, e, _ in ps]
            ptoks.append([cnt(ns["me_prompt"](c, q, i, len(ps), s, e)) for i, (s, e, _) in enumerate(ps)])
        known, unknown = rates[b]
        fr = lambda r: sum(r * n > M for n in nlines) / len(nlines)
        kf = sum(fr(r) for r in known); N = len(known) + len(unknown)
        low = (kf + sum(fr(r) for r in unknown)) / N; point = kf / len(known); high = (kf + len(unknown)) / N
        mean_out = st.mean(min(r * n, M) for r in known for n in nlines)
        pre = [sum(p) / PRE for p in ptoks]
        gp = SETUP + sum(pre) + sum(pr) * mean_out / GP + sum(walls[b])
        gh = SETUP + sum(min(p + n * M / GH, BUD) for p, n in zip(pre, pr)) + sum(min(2 * w, RC) for w in walls[b])
        mx = max(x for p in ptoks for x in p)
        row[b] = {"parts": sum(pr), "parts_per_run": (min(pr), st.median(pr), max(pr)), "lines_per_part_median": st.median(nlines),
                  "cut_low": round(low, 3), "cut_point": round(point, 3), "cut_upper": round(high, 3),
                  "mean_reply_tokens": round(mean_out), "max_prompt": mx, "max_prompt_plus_M": mx + M, "fits_32768": mx + M <= 32768,
                  "gpu_h_point": round(gp / 3600, 2), "gpu_s_point": round(gp, 1), "gpu_h_high": round(gh / 3600, 2)}
    row["passes_rule"] = all(row[b]["cut_upper"] <= 0.05 for b in ("S1", "CodeQA"))
    out[f"C{C}_M{M}"] = row
    print(json.dumps({f"C{C}_M{M}": row}))
old = [k for k, v in out.items() if all(v[b]["cut_upper"] <= 0.05 for b in ("S1", "CodeQA"))]
new = [k for k, v in out.items() if all(v[b]["cut_point"] < 0.05 for b in ("S1", "CodeQA"))]
gh = lambda k: round((out[k]["S1"]["gpu_s_point"] + out[k]["CodeQA"]["gpu_s_point"]) / 3600, 4)  # unrounded seconds
print("old rule (upper <= 0.05 on both): eligible", old, "-> chosen", min(old, key=gh) if old else None)
print("new rule (point < 0.05 on both): eligible", new, "point GPU-h", {k: gh(k) for k in new}, "-> chosen", min(new, key=gh) if new else None)
