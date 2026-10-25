"""Find verbatim OOLONG text in project files (read-only). Usage: python tools/scan_dataset_text.py <shard.parquet>

Per file: full context lines ("Date: … || User: … || Instance: …", >= 40 chars), single instance questions
(>= 20 chars, the part after "|| Instance:"), aggregate task questions (first 80 chars of the 20 used tasks'
`question`), and gold-answer fields (`"gold"` keys / `gold` columns / `gold=` in digests; plus `answer` values in
tools/oolong_val_meta.json). Trajectory folders are summarised per folder.
"""
import csv, glob, json, os, sys
import pyarrow.parquet as pq

shard = sys.argv[1]
rows = pq.read_table(shard, columns=["id", "context_window_text", "question", "answer"]).to_pylist()
ctx_lines, inst_q = set(), set()
for r in rows:
    for ln in (r["context_window_text"] or "").splitlines():
        if "|| Instance:" in ln:
            if len(ln.strip()) >= 40:
                ctx_lines.add(ln.strip())
            q = ln.split("|| Instance:", 1)[1].strip()
            if len(q) >= 20:
                inst_q.add(q)
src = open("kernel/run_rlm.py").read()
ids = json.loads(src.split("OOLONG_IDS = ")[1].split("]")[0].replace("\n", "") + "]")
agg_q = {r["question"].strip()[:80] for r in rows if r["id"] in ids}

def scan(text):
    has_inst = "Instance:" in text or "Question:" in text or "question" in text
    c = sum(l in text for l in ctx_lines) if "|| Instance:" in text else 0
    q = sum(x in text for x in inst_q) if has_inst or "?" in text else 0
    a = sum(x in text for x in agg_q)
    g = text.count('"gold"') + text.count("gold=")
    return c, q, a, g

files = [f for f in sorted(glob.glob("**/*", recursive=True))
         if os.path.isfile(f) and not f.startswith((".venv/", "rlm/", "rlm-minimal/")) and "__pycache__" not in f]
traj = {}
for f in files:
    if os.path.getsize(f) > 200_000_000:
        continue
    try:
        t = open(f, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    c, q, a, g = scan(t)
    if f.endswith(".csv") and "gold" in t.split("\n", 1)[0]:
        g = max(g, sum(1 for _ in csv.DictReader(open(f))))
    if "/trajectories/" in f:
        k = f.split("/trajectories/")[0]
        s = traj.setdefault(k, [0, 0, 0, 0, 0])
        s[0] += 1; s[1] += c > 0 or q > 0 or a > 0; s[2] += c; s[3] += q; s[4] += a
        continue
    if c or q or a or g:
        print(f"{f}: context_lines={c} instance_questions={q} task_questions={a} gold_fields={g}")
for k, (n, w, c, q, a) in traj.items():
    print(f"{k}/trajectories/: {w} of {n} files with dataset text; context_lines(sum over files)={c} instance_questions={q} task_questions={a}")
