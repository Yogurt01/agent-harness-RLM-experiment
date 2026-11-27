"""Decomposition strategies of depth-1 roots (2026-11-27).

POST HOC / DESCRIPTIVE: no test, no p-value, no confirmatory claim. Plan: docs/gap1-go-stop-rules.md, "Decomposition
strategies (post hoc, descriptive)", and LOG.md, "Decomposition strategy analysis planned" (committed before the run).
Reads existing outputs and the OOLONG shards locally; prints AGGREGATES ONLY: no context lines, questions, label
names, answers, prompts or model text. Tasks appear only as counts; question types as the shard's task-type names.

Sources (depth-1 rows, arm "lib", first executed copy per (task, seed), as tools/subcall_repeat_analysis.py):
  S1 outputs/stepA/results.jsonl                 Qwen3-4B-Instruct-2507, trec_coarse 16K, Step A (version 7)   primary
  S4 outputs/cb2/cb2/results.jsonl               Qwen3-4B-Instruct-2507, trec_coarse 16K, cb-full-d1 (version 26)
  S2 outputs/wrep/wrep/results.jsonl             Qwen3-4B-Instruct-2507, four datasets, 8 windows (version 15)  secondary
  S3 outputs/m8b2_s{1,2,3}/m8b2/results.jsonl    Qwen3-8B, trec_coarse 16K (versions 22-24)                    secondary
Every source is reported on its own; nothing is pooled. S4 repeats S1's configuration (checked and printed); 152 of
its 160 runs equal S1's runs (response, iterations, sub-calls attempted; counted 2026-11-27 before the plan, without
scores), so S1 and S4 are not independent samples.

Rules (fixed before any score was read; hand-checked on a sample of runs, structure only):
- Completed sub-call: a trajectory `rlm_calls` entry. q = number of distinct context questions (>= 20 characters) in
  its prompt (kernel/run_rlm.py OracleTable.hits, the rule of tools/strategy_analysis.py); nq = the task's count.
  Kind: per_question (q = 1), per_chunk (2 <= q < 0.9 nq), whole_context (q >= 0.9 nq), no_context_question (q = 0).
- Run strategy, from the kinds of its completed sub-calls (no_context_question calls ignored):
  iv  no context sub-call: iv_a no completed sub-call; iv_b only no_context_question sub-calls (root reads by code);
  i   per_question only;  ii  per_chunk only;  iii  whole_context only;  combined  two or more of the three kinds.
  ii is split by its chunk replies: ii_lines if more than half of its chunk sub-calls return per-line labels,
  else ii_counts (counts or summaries).
- Reply type of a sub-call with q >= 2: "lines" if the reply holds >= q / 2 label mentions (label_mentions: the full
  label, or its first word when no other label shares it; case-insensitive; bounded by non-alphanumerics; no overlap),
  else "counts" (counts or summaries). The runner's enforced-limit text (S3) is not a sub-model reply: kind counted,
  reply excluded from every accuracy.
- Sensitivity: the 20-character rule is kept (it reproduces the recorded counts); no_context_question sub-calls whose
  prompt holds item lines of short questions only are counted, with the iv_b runs that have one.
- Item lines of a prompt: lines holding a context question (>= 20 characters, or, after removing an enumeration,
  quotes and a trailing comma, a context question of any length; for full data lines, the text after the instance
  marker). A line with >= 2 long questions makes the prompt not alignable.
- Line labels of a "lines" reply: aligned only if no reply line holds >= 2 label mentions and the reply lines with
  exactly one mention are as many as the item lines (>= 2); pairs in order. Accuracy over items with a gold label.
- Count pairs of a "counts" reply: a bare integer reply with exactly one label named in the prompt's non-item lines;
  else every reply line (enumeration removed) with exactly one label and exactly one integer. Gold count: item lines
  with that gold label; undefined if an item line has no gold. Error = reported - gold.
- Per-question accuracy: tools/strategy_analysis.parse_label on the lower-cased reply against the lower-cased label set
  (enforced-limit text excluded); the recorded counts (limit text counted as unparsable) are a self-check.
- Errors-only answer (commit 822da80, tools/subcall_repeat_analysis.py): in rule-resolved tasks whose rule
  reproduces the shard's answer, gold labels on every in-scope line except the run's wrong labels (per-question
  parsed labels and aligned line labels; first label per question, an unparsable first replaced by a later parsable
  one). Reported: runs with line labels, runs whose errors-only answer differs from gold, and the fully-correct
  count in each group.
- Fully correct: score == 1.0; mean score: mean of `score`.
- Within task: tasks whose four seeds use >= 2 coarse strategies (iv, i, ii, iii, combined); for each pair of
  strategies present in a task, the difference of their mean fully correct (points) and mean score; per pair: tasks,
  mean difference, tasks higher / lower / equal. S1 vs S4: the runs that differ between the two sessions.

Usage (from experiments/rlm-repro/; the analysis runs once):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/decomposition_analysis.py \
      --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/decomposition_analysis.txt
  --self-check-only: structural recorded numbers and an output-vocabulary scan; no gold label, no score read.
  --hand-check N: structure of N sampled S1 runs (masked reply shapes; no text), for the hand check.
Exit codes: 0 done; 2 self-check failed or input error (nothing written).
"""
import argparse, glob, hashlib, importlib.util, itertools, json, os, random, re, statistics, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")  # experiments/rlm-repro: pinned code
DATA_ROOT = ROOT  # results files (tests point it at synthetic data)
PINNED = {  # reused modules, unchanged
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/coverage_analysis.py": "9782f597dddf13bf9384f00380d99d536fc899a4a211796aeaa52bab8c1b63e6",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
VAL3 = ["data/validation-00003-of-00009.parquet"]
SOURCES = {  # name: (results files, shards, description)
    "S1": (["outputs/stepA/results.jsonl"], VAL3, "Qwen3-4B, trec_coarse 16K, Step A (version 7)"),
    "S4": (["outputs/cb2/cb2/results.jsonl"], VAL3, "Qwen3-4B, trec_coarse 16K, cb-full-d1 (version 26)"),
    "S2": (["outputs/wrep/wrep/results.jsonl"],
           ["data/test-00003-of-00041.parquet", "data/test-00008-of-00041.parquet",
            "data/test-00016-of-00041.parquet", "data/test-00020-of-00041.parquet"],
           "Qwen3-4B, four other datasets, 8 windows 16K (version 15)"),
    "S3": ([f"outputs/m8b2_s{i}/m8b2/results.jsonl" for i in (1, 2, 3)], VAL3, "Qwen3-8B, trec_coarse 16K (versions 22-24)"),
}
ROLE = {"S1": "primary", "S4": "primary (repeat of S1's configuration)", "S2": "secondary", "S3": "secondary"}
EXPECT_RUNS, EXPECT_TASKS = 160, 40
SEEDS = ("1", "2", "3", "4")
WHOLE = 0.9
KINDS = ("per_question", "per_chunk", "whole_context", "no_context_question")
STRATS = ("iv_a_no_subcall", "iv_b_no_context_subcalls_only", "i_per_question", "ii_lines", "ii_counts",
          "iii_whole_context", "combined")
COARSE = {"iv_a_no_subcall": "iv", "iv_b_no_context_subcalls_only": "iv", "i_per_question": "i", "ii_lines": "ii",
          "ii_counts": "ii", "iii_whole_context": "iii", "combined": "combined"}
COARSE_ORDER = ("iv", "i", "ii", "iii", "combined")
RECORDED = {  # outputs/strategy_analysis.txt ("16K d1"); outputs/subcall_repeat_analysis.txt; outputs/cb_analysis.txt
    "S1_runs_by_kind": {"per_question": 51, "per_chunk": 19, "whole_context": 12, "no_context_question": 61},
    "S1_prompts_by_kind": {"per_question": 10476, "per_chunk": 202, "whole_context": 21, "no_context_question": 1661},
    "S4_subcalls_completed": 13734, "S4_runs_with_completed_subcall": 87, "S4_runs_identical_to_S1": 152,
    "single": {"S1": (10476, 9992, None, 72.0), "S2": (5789, 5756, 4361, 75.8), "S3": (13089, 7903, 6181, 78.2)},
    "limit_S3": 1567,
    "errors_only": {"S1": (50, 32), "S2": (28, 9), "S3": (31, 19)},  # runs with single-question labels, answer differs
}
CONFIG_FIELDS = ("model", "trunc_limit", "depth1_patches", "kind", "answer_type", "context_chars")
STATUS = "POST HOC / DESCRIPTIVE: no test, no p-value, no confirmatory claim; strategies are chosen by the root."
ENUM = re.compile(r"^\s*(?:\(?\d+\s*[\.\):\]]|\[\d+\]|[-*•])?\s*")
INT = re.compile(r"(?<![0-9A-Za-z_.])\d+(?![0-9A-Za-z_]|\.\d)")
BARE = re.compile(r"\s*[*`\"']*\s*(\d+)\s*[*`\"']*\s*\.?\s*")
MARK = "|| Instance:"


class Fail(Exception):
    pass


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def pct(a, b, nd=1):
    return round(100 * a / b, nd) if b else "n/a"


def mean(xs, scale=1.0, nd=1):
    return round(scale * sum(xs) / len(xs), nd) if xs else "n/a"


# ---------------------------------------------------------------- pure functions (tests: tools/test_decomposition_analysis.py)
def label_mentions(text, labels):
    """Labels mentioned in text, in order: the full label, or its first word when no other label shares that first
    word; case-insensitive; bounded by non-alphanumerics; no overlapping matches (longer forms first)."""
    t = text.lower()
    firsts = Counter(l.split()[0] for l in labels)
    forms = [(l, l) for l in sorted(labels, key=len, reverse=True)]
    forms += [(l.split()[0], l) for l in labels if firsts[l.split()[0]] == 1 and l.split()[0] != l]
    taken, hits = [], []
    for w, lab in forms:
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", t):
            if not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append((m.start(), m.end()))
                hits.append((m.start(), lab))
    return [lab for _, lab in sorted(hits)]


def call_kind(q, nq):
    return "per_question" if q == 1 else "no_context_question" if q == 0 else "whole_context" if q >= WHOLE * nq else "per_chunk"


def reply_type(reply, q, labels):
    return "lines" if len(label_mentions(reply, labels)) >= q / 2 else "counts"


def item_lines(prompt, hits_of, questions, allq):
    """(item question per item line in order, index set of item lines, lines holding >= 2 long questions)."""
    items, idx, multi = [], set(), 0
    for i, line in enumerate(prompt.splitlines()):
        h = hits_of(line)
        if len(h) >= 2:
            multi += 1
            idx.add(i)
            continue
        if len(h) == 1:
            items.append(questions[h[0]]); idx.add(i)
            continue
        s = line.split(MARK, 1)[1] if MARK in line else ENUM.sub("", line, count=1)
        s = s.strip().rstrip(",").strip().strip("\"'`").strip()
        if s and s in allq:
            items.append(s); idx.add(i)
    return items, idx, multi


def align(items, multi, reply, labels):
    """Pairs (item question, label) in order, or None if the reply cannot be aligned with the item lines."""
    if multi or len(items) < 2:
        return None
    per = [label_mentions(l, labels) for l in reply.splitlines()]
    if any(len(x) >= 2 for x in per):
        return None
    seq = [x[0] for x in per if len(x) == 1]
    return list(zip(items, seq)) if len(seq) == len(items) else None


def count_pairs(reply, prompt_lines, item_idx, labels):
    """(label, reported count) pairs of a counts reply (first pair per label)."""
    m = BARE.fullmatch(reply or "")
    if m:
        named = {l for i, line in enumerate(prompt_lines) if i not in item_idx for l in label_mentions(line, labels)}
        return [(named.pop(), int(m.group(1)))] if len(named) == 1 else []
    out, seen = [], set()
    for line in (reply or "").splitlines():
        s = ENUM.sub("", line, count=1)
        labs, ints = set(label_mentions(s, labels)), INT.findall(s)
        if len(labs) == 1 and len(ints) == 1:
            lab = labs.pop()
            if lab not in seen:
                seen.add(lab); out.append((lab, int(ints[0])))
    return out


def strategy(kinds, chunk_types):
    """Run strategy from its sub-call kind counts and the reply types of its chunk sub-calls (limit text excluded)."""
    present = [k for k in ("per_question", "per_chunk", "whole_context") if kinds.get(k)]
    if not present:
        return "iv_b_no_context_subcalls_only" if kinds.get("no_context_question") else "iv_a_no_subcall"
    if len(present) > 1:
        return "combined"
    k = present[0]
    if k == "per_question":
        return "i_per_question"
    if k == "whole_context":
        return "iii_whole_context"
    return "ii_lines" if sum(t == "lines" for t in chunk_types) > len(chunk_types) / 2 else "ii_counts"


def add_label(pr, q, lab):
    """First label per question; an unparsable first (None) is replaced by a later parsable one."""
    if q not in pr or (pr[q] is None and lab is not None):
        pr[q] = lab


def errors_only_differs(sra, rule, glines, pr, g_ans):
    """1 if the errors-only answer differs from the gold answer (822da80 definition), else 0."""
    eo = []
    for d, u, q, lab in glines:
        if sra.in_scope(rule, d, u):
            p = pr.get(q)
            eo.append((u, p if (p is not None and p != lab) else lab))
    return int(sra.answer_of(rule, eo) != g_ans)


def within_task(runs):
    """runs: list of (task, coarse strategy, fully correct 0/1, score). Per strategy pair (A, B) in COARSE_ORDER:
    tasks, mean difference A - B of fully correct (points) and of mean score (points), tasks A higher / B higher /
    equal (fully correct). Also the number of tasks with >= 2 strategies."""
    by = defaultdict(lambda: defaultdict(list))
    for t, s, fc, sc in runs:
        by[t][s].append((fc, sc))
    comparable = [t for t in by if len(by[t]) >= 2]
    pairs = {}
    for a, b in itertools.combinations(COARSE_ORDER, 2):
        d_fc, d_sc = [], []
        for t in comparable:
            if a in by[t] and b in by[t]:
                A, B = by[t][a], by[t][b]
                d_fc.append(sum(x[0] for x in A) / len(A) - sum(x[0] for x in B) / len(B))
                d_sc.append(sum(x[1] for x in A) / len(A) - sum(x[1] for x in B) / len(B))
        if d_fc:
            pairs[f"{a} - {b}"] = {"tasks": len(d_fc), "fully_correct_diff_points": mean(d_fc, 100),
                                   "mean_score_diff_points": mean(d_sc, 100), "tasks_higher": sum(d > 0 for d in d_fc),
                                   "tasks_lower": sum(d < 0 for d in d_fc), "tasks_equal": sum(d == 0 for d in d_fc)}
    return len(by), len(comparable), pairs


def dist(xs):
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    return {"n": len(s), "median": statistics.median(s), "p10": s[int(0.1 * (len(s) - 1))],
            "p90": s[int(0.9 * (len(s) - 1))], "min": s[0], "max": s[-1]}


def mask(text, labels):
    """Shape of a reply for the hand check: label mentions as <L>, digits as 9, words as w; no text kept."""
    t = text.lower()
    for w in sorted({l for l in labels} | {l.split()[0] for l in labels}, key=len, reverse=True):
        t = re.sub(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", "<L>", t)
    t = re.sub(r"<l>", "<L>", t)
    t = re.sub(r"[a-z]+", "w", re.sub(r"\d+", "9", t))
    return re.sub(r"(?:w[\s,'\-]*)+", "w ", t)


# ---------------------------------------------------------------- data
def read_runs(files):
    runs, seen = [], set()
    for f in files:
        base = os.path.dirname(f)
        for line in open(os.path.join(DATA_ROOT, f)):
            d = json.loads(line)
            k = (str(d["task_id"]), str(d["seed"]))
            if d.get("depth") != 1 or d.get("arm") != "lib" or k[1] not in SEEDS or k in seen \
                    or d.get("status") in (None, "", "skipped_budget"):
                continue
            seen.add(k)
            runs.append({"task": k[0], "seed": k[1], "row": d,
                         "traj": os.path.join(DATA_ROOT, base, "trajectories", d["run_id"])})
    return runs


def load_shards(pattern):
    inv = json.load(open(os.path.join(HERE, "oolong_inventory.json")))
    paths = {"data/" + os.path.basename(p): p for p in sorted(glob.glob(pattern))}
    for rel in sorted({s for v in SOURCES.values() for s in v[1]}):
        if rel not in paths:
            raise Fail(f"shard missing: {rel}")
        b = open(paths[rel], "rb").read()
        if len(b) != inv["shards"][rel]["size"] or hashlib.sha256(b).hexdigest() != inv["shards"][rel]["lfs_sha256"]:
            raise Fail(f"shard size or sha256 differs: {rel}")
    return paths


def config_check():
    """S1 vs S4: equal (task, seed) sets, per-run fields, freezes, shard and model records. Returns a dict of 0/1."""
    a = {(r["task"], r["seed"]): r["row"] for r in read_runs(SOURCES["S1"][0])}
    b = {(r["task"], r["seed"]): r["row"] for r in read_runs(SOURCES["S4"][0])}
    out = {"same_task_seed_set": int(set(a) == set(b))}
    out["per_run_fields_equal"] = int(set(a) == set(b) and all(
        json.dumps(a[k].get(f), sort_keys=True) == json.dumps(b[k].get(f), sort_keys=True) for k in a for f in CONFIG_FIELDS))
    for fz in ("freeze_rlm-env.txt", "freeze_vllm-env.txt"):
        out[fz.replace(".txt", "") + "_identical"] = int(
            open(os.path.join(DATA_ROOT, "outputs/stepA", fz), "rb").read() == open(os.path.join(DATA_ROOT, "outputs/cb2", fz), "rb").read())
    da = json.load(open(os.path.join(DATA_ROOT, "outputs/stepA/data_versions.json")))
    db = json.load(open(os.path.join(DATA_ROOT, "outputs/cb2/cb2/data_versions.json")))
    for k in ("shard", "shard_sha256", "revision", "models"):
        out[f"data_versions_{k}_equal"] = int(da.get(k) == db.get(k))
    out["runs_identical_response_iterations_subcalls"] = sum(
        a[k].get("response") == b[k].get("response") and a[k].get("iterations") == b[k].get("iterations")
        and a[k].get("subcalls_attempted") == b[k].get("subcalls_attempted") for k in a if k in b)
    return out, a, b


# ---------------------------------------------------------------- per run
def process_run(run, ctx, sra, sa, cov, gold_on):
    """Structure (and, with gold_on, accuracy) of one run. ctx: dict(T, allq, labels, nq)."""
    T, allq, labels, nq = ctx["T"], ctx["allq"], ctx["labels"], ctx["nq"]
    calls = sra.traj_calls(run["traj"], cov)
    if calls is None:
        raise Fail("a run has no readable trajectory")
    rec = {"kinds": Counter(), "chunk_types": [], "reply_types": Counter(), "rec": [0, 0, 0], "limit": 0,
           "q1": [], "aligned": {"per_chunk": [0, 0, 0, 0], "whole_context": [0, 0, 0, 0]},
           "counts": {"per_chunk": [0, 0, []], "whole_context": [0, 0, []]}, "pr_q1": {}, "pr_all": {}, "shapes": [],
           "q0_with_items": 0}
    for c in calls:
        prompt = T.prompt_text(c.get("prompt"))
        h = T.hits(prompt)
        q = len(h)
        kind = call_kind(q, nq)
        rec["kinds"][kind] += 1
        reply = c.get("response") if isinstance(c.get("response"), str) else ""
        limit = reply == sra.LIMIT_TEXT
        if kind == "no_context_question":
            rec["q0_with_items"] += bool(item_lines(prompt, T.hits, T.questions, allq)[0])
        if kind == "per_question":
            if not gold_on:
                continue
            g = T.gold.get(T.questions[h[0]])
            if g is None:
                continue
            lab = sa.parse_label(reply.lower(), labels)
            rec["rec"][0] += 1; rec["rec"][1] += lab is not None; rec["rec"][2] += lab is not None and lab == g.lower()
            rec["limit"] += limit  # self-check: enforced-limit replies of single-question sub-calls with gold (as recorded)
            if limit:
                continue
            rec["q1"].append((g.lower(), lab))
            add_label(rec["pr_q1"], T.questions[h[0]], lab)
            add_label(rec["pr_all"], T.questions[h[0]], lab)
        elif kind in ("per_chunk", "whole_context"):
            if limit:
                rec["reply_types"]["limit_text"] += 1
                continue
            rt = reply_type(reply, q, labels)
            rec["reply_types"][f"{kind}:{rt}"] += 1
            if kind == "per_chunk":
                rec["chunk_types"].append(rt)
            items, idx, multi = item_lines(prompt, T.hits, T.questions, allq)
            rec["shapes"].append((kind, q, len(items), multi, rt))
            if not gold_on:
                continue
            if rt == "lines":
                a = rec["aligned"][kind]
                a[0] += 1
                pairs = align(items, multi, reply, labels)
                if pairs is None:
                    continue
                a[1] += 1
                for qq, lab in pairs:
                    g = T.gold.get(qq)
                    if g is None:
                        continue
                    a[2] += 1; a[3] += lab == g.lower()
                    add_label(rec["pr_all"], qq, lab)
            else:
                cnt = rec["counts"][kind]
                cnt[0] += 1
                pairs = count_pairs(reply, prompt.splitlines(), idx, labels)
                if not pairs or multi or not items or any(T.gold.get(x) is None for x in items):
                    continue
                cnt[1] += 1
                gl = Counter(T.gold[x].lower() for x in items)
                cnt[2] += [n - gl[lab] for lab, n in pairs]
    rec["strategy"] = strategy(rec["kinds"], rec["chunk_types"])
    return rec


# ---------------------------------------------------------------- analysis
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out")
    ap.add_argument("--self-check-only", action="store_true")
    ap.add_argument("--hand-check", type=int, default=0)
    a = ap.parse_args(argv)
    try:
        for rel, h in PINNED.items():
            if sha(os.path.join(ROOT, rel)) != h:
                raise Fail(f"pinned module differs: {rel}")
        full = not a.self_check_only and not a.hand_check
        if full:
            if not a.out:
                raise Fail("--out is required")
            if os.path.exists(a.out):
                raise Fail("--out exists: the analysis runs once")
        text = run(a, full)
    except Fail as e:
        print(f"SELF-CHECK FAILED: {e}; nothing written")
        return 2
    print(text)
    if a.out and not a.self_check_only and not a.hand_check:
        with open(a.out, "w") as f:
            f.write(text + "\n")
    return 0


def prepare(a, gold_on):
    import pyarrow.parquet as pq
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    paths = load_shards(a.shards)
    srcs = {}
    for S, (files, shards, desc) in SOURCES.items():
        runs = read_runs(files)
        tasks = sorted({x["task"] for x in runs})
        if len(runs) != EXPECT_RUNS or len(tasks) != EXPECT_TASKS:
            raise Fail(f"{S}: {len(runs)} depth-1 runs, {len(tasks)} tasks (expected {EXPECT_RUNS}, {EXPECT_TASKS})")
        ids = [int(t.split("_")[1]) for t in tasks]
        cols = ["id", "dataset", "context_window_text", "question", "task", "answer_type"] + \
               (["context_window_text_with_labels", "answer"] if gold_on else [])
        rows, labs = {}, defaultdict(set)
        for rel in shards:
            for x in pq.read_table(paths[rel], columns=cols, filters=[("id", "in", ids)]).to_pylist():
                rows[f"oolong_{x['id']}"] = x
        if sorted(rows) != tasks:
            raise Fail(f"{S}: shards do not hold the source's tasks")
        for rel in shards:
            for ds in sorted({x["dataset"] for x in rows.values()}):
                labs[ds].update(l.lower() for l in r.oracle_label_set(paths[rel], ds))
        ctx = {}
        for t in tasks:
            x = rows[t]
            T = r.OracleTable(x["context_window_text"], x.get("context_window_text_with_labels") or "")
            allq = {l.split(MARK, 1)[1].strip() for l in x["context_window_text"].splitlines() if MARK in l} - {""}
            ctx[t] = {"T": T, "allq": allq, "labels": sorted(labs[x["dataset"]]), "nq": len(T.questions)}
        srcs[S] = {"runs": runs, "tasks": tasks, "rows": rows, "ctx": ctx, "desc": desc, "labels": labs}
    return r, sra, sa, srcs


def run(a, full):
    r, sra, sa, srcs = prepare(a, gold_on=full)
    cov = sa.cov
    all_labels = {l for s in srcs.values() for v in s["labels"].values() for l in v}
    if a.hand_check:
        return hand_check(a, sra, sa, cov, srcs)
    recs = {S: [(run_, process_run(run_, s["ctx"][run_["task"]], sra, sa, cov, full)) for run_ in s["runs"]]
            for S, s in srcs.items()}
    # ---- structural self-checks (no gold, no score)
    rk, pk = Counter(), Counter()
    for _, x in recs["S1"]:
        pk.update(x["kinds"])
        rk.update(k for k in KINDS if x["kinds"][k])
    if dict(rk) != RECORDED["S1_runs_by_kind"] or dict(pk) != RECORDED["S1_prompts_by_kind"]:
        raise Fail("S1: recorded sub-call kinds not reproduced")
    s4 = [run_["row"] for run_, _ in recs["S4"]]
    if sum(x.get("subcalls_completed") or 0 for x in s4) != RECORDED["S4_subcalls_completed"] \
            or sum((x.get("subcalls_completed") or 0) > 0 for x in s4) != RECORDED["S4_runs_with_completed_subcall"]:
        raise Fail("S4: recorded sub-call counts not reproduced")
    cfg, _, _ = config_check()
    if cfg["runs_identical_response_iterations_subcalls"] != RECORDED["S4_runs_identical_to_S1"]:
        raise Fail("S4: recorded identity with S1 not reproduced")
    out = [STATUS, ""]
    out.append("## Self-checks")
    out.append(f"S1 runs by sub-call kind {json.dumps(dict(sorted(rk.items())))} and completed sub-calls by kind "
               f"{json.dumps(dict(sorted(pk.items())))}: reproduced (outputs/strategy_analysis.txt, 16K d1)")
    out.append(f"S4 completed sub-calls {RECORDED['S4_subcalls_completed']}, runs with a completed sub-call "
               f"{RECORDED['S4_runs_with_completed_subcall']}: reproduced (outputs/cb_analysis.txt)")
    out.append(f"S1 vs S4 configuration (1 = equal): {json.dumps(cfg)}")
    if not full:
        vocab = vocabulary(srcs)
        lab_hits, _ = sra.output_scan("\n".join(out) + "\n" + vocab, all_labels, set())
        if lab_hits:
            raise Fail(f"output vocabulary scan: {lab_hits} label names")
        out.append(f"output vocabulary scan (headers, keys, strategy and task-type names): 0 label names")
        out.append("SELF-CHECK-ONLY: no gold label and no score used; nothing computed beyond the lines above")
        return "\n".join(out)
    # ---- recorded accuracy and errors-only self-checks (gold read)
    rules, repro = {}, {}
    for S, s in srcs.items():
        for t in s["tasks"]:
            x = s["rows"][t]
            rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], s["ctx"][t]["labels"])
            rules[(S, t)] = rule
            if rule["kind"] in ("excluded", "label_independent"):
                continue
            gl = sra.parse_lines(x["context_window_text_with_labels"], True)
            g_ans = sra.answer_of(rule, [(u, lab.lower()) for d, u, _, lab in gl if sra.in_scope(rule, d, u)])
            if g_ans is not None and g_ans == sra.norm_answer(x["answer"]):
                repro[(S, t)] = (rule, [(d, u, q, lab.lower()) for d, u, q, lab in gl], g_ans)
    for S in ("S1", "S2", "S3"):
        rec = [sum(x["rec"][i] for _, x in recs[S]) for i in range(3)]
        limit = sum(x["limit"] for _, x in recs[S])
        w = RECORDED["single"][S]
        if rec[0] != w[0] or rec[1] != w[1] or (w[2] is not None and rec[2] != w[2]) or pct(rec[2], rec[1]) != w[3] \
                or (S == "S3" and limit != RECORDED["limit_S3"]) or (S != "S3" and limit):
            raise Fail(f"{S}: recorded single-question counts not reproduced")
        n = d_ = 0
        for run_, x in recs[S]:
            if (S, run_["task"]) in repro and x["pr_q1"]:
                rule, gl, g_ans = repro[(S, run_["task"])]
                n += 1
                d_ += errors_only_differs(sra, rule, gl, x["pr_q1"], g_ans)
        if (n, d_) != RECORDED["errors_only"][S]:
            raise Fail(f"{S}: recorded errors-only counts not reproduced")
        out.append(f"{S} single-question sub-calls with gold {rec[0]}, parsable {rec[1]}, accuracy {pct(rec[2], rec[1])}%; "
                   f"errors-only: runs {n}, answer differs {d_}: reproduced (outputs/subcall_repeat_analysis.txt)")
    out.append("")
    out.append(LIMITS)
    for S, s in srcs.items():
        out.append("")
        out += report_source(S, s, recs[S], repro, sra)
    out.append("")
    out += cross_source(recs)
    text = "\n".join(out)
    qs = {q for s in srcs.values() for c in s["ctx"].values() for q in c["T"].questions}
    lab_hits, q_hits = sra.output_scan(text, all_labels, qs)
    if lab_hits or q_hits:
        raise Fail(f"output scan: {lab_hits} label names, {q_hits} question texts")
    return text


LIMITS = ("Limits: post hoc; the strategy is chosen by the root (confounded with task difficulty); 2 context windows "
          "(S1, S4, S3); one model per source; S4 repeats S1 (152 of 160 runs identical); within-task contrasts are "
          "small and unadjusted; no p-values.")


def ttype(x):
    return str(x["task"]).split(".")[-1]


def report_source(S, s, recs, repro, sra):
    out = [f"## {S}: {s['desc']} ({ROLE[S]})"]
    sra_runs = recs  # list of (run, record)
    by = defaultdict(list)
    for run_, x in sra_runs:
        by[x["strategy"]].append((run_, x))
    groups = [(st, by[st]) for st in STRATS] + [(f"coarse {c}", [y for st in STRATS if COARSE[st] == c for y in by[st]])
                                                 for c in ("iv", "ii")] + [("all runs", list(sra_runs))]
    out.append("strategy | runs | tasks | fully correct % | mean score (points) | completed sub-calls by kind | "
               "chunk / whole replies by type | per-question label accuracy | aligned line labels | count errors | "
               "errors-only answer")
    for name, rs in groups:
        sc = [float(run_["row"]["score"]) for run_, _ in rs]
        fc = [v == 1.0 for v in sc]
        kinds = Counter()
        rt = Counter()
        for _, x in rs:
            kinds.update(x["kinds"]); rt.update(x["reply_types"])
        q1 = [p for _, x in rs for p in x["q1"]]
        q1p = [p for p in q1 if p[1] is not None]
        per_run = [sum(g == l for g, l in x["q1"] if l is not None) / n for _, x in rs
                   for n in [sum(l is not None for _, l in x["q1"])] if n >= 10]
        q1s = {"with_gold": len(q1), "parsable_pct": pct(len(q1p), len(q1)),
               "accuracy_pct_among_parsable": pct(sum(g == l for g, l in q1p), len(q1p)),
               "runs_ge10_parsed": len(per_run), "per_run_median_pct": round(100 * statistics.median(per_run), 1) if per_run else "n/a"}
        al = {}
        for k in ("per_chunk", "whole_context"):
            v = [sum(x["aligned"][k][i] for _, x in rs) for i in range(4)]
            al[k] = {"lines_replies": v[0], "aligned": v[1], "items_with_gold": v[2], "accuracy_pct": pct(v[3], v[2])}
        ce = {}
        for k in ("per_chunk", "whole_context"):
            errs = [e for _, x in rs for e in x["counts"][k][2]]
            ce[k] = {"counts_replies": sum(x["counts"][k][0] for _, x in rs),
                     "with_pairs_and_gold": sum(x["counts"][k][1] for _, x in rs), "pairs": len(errs),
                     "exact_pct": pct(sum(e == 0 for e in errs), len(errs)),
                     "abs_error": dist([abs(e) for e in errs]), "mean_signed_error": mean(errs, 1, 2)}
        eo = [0, 0, 0, 0]  # runs with line labels, differs, fully correct among differs, fully correct among same
        for run_, x in rs:
            if (S, run_["task"]) in repro and x["pr_all"]:
                rule, gl, g_ans = repro[(S, run_["task"])]
                dff = errors_only_differs(sra, rule, gl, x["pr_all"], g_ans)
                ok = float(run_["row"]["score"]) == 1.0
                eo[0] += 1; eo[1] += dff; eo[2] += dff and ok; eo[3] += (not dff) and ok
        eos = {"runs_with_line_labels_rule_resolved": eo[0], "answer_differs": eo[1],
               "fully_correct_when_differs": eo[2], "fully_correct_when_same": eo[3]}
        out.append(f"{name} | {len(rs)} | {len({run_['task'] for run_, _ in rs})} | {pct(sum(fc), len(fc))} | "
                   f"{mean(sc, 100)} | {json.dumps(dict(sorted(kinds.items())))} | {json.dumps(dict(sorted(rt.items())))} | "
                   f"{json.dumps(q1s)} | {json.dumps(al)} | {json.dumps(ce)} | {json.dumps(eos)}")
    # combined: composition
    comp = Counter("+".join(k for k in ("per_question", "per_chunk", "whole_context") if x["kinds"][k])
                   for _, x in by["combined"])
    out.append(f"{S} combined runs by kinds present: {json.dumps(dict(sorted(comp.items())))}")
    q0 = sum(x["kinds"]["no_context_question"] for _, x in sra_runs)
    q0i = sum(x["q0_with_items"] for _, x in sra_runs)
    iv_b = [x for _, x in by["iv_b_no_context_subcalls_only"]]
    out.append(f"{S} sensitivity (short questions): no_context_question sub-calls {q0}, of which holding item lines of "
               f"questions under 20 characters only {q0i}; iv_b runs with such a sub-call "
               f"{sum(x['q0_with_items'] > 0 for x in iv_b)} of {len(iv_b)}")
    # by question type
    out.append(f"{S} by question type (task type | coarse strategy: runs, fully correct %, mean score):")
    tt = defaultdict(lambda: defaultdict(list))
    for run_, x in sra_runs:
        tt[ttype(s["rows"][run_["task"]])][COARSE[x["strategy"]]].append(float(run_["row"]["score"]))
    for t in sorted(tt):
        cells = []
        for c in COARSE_ORDER + ("all",):
            v = [y for cc in COARSE_ORDER for y in tt[t][cc]] if c == "all" else tt[t][c]
            if v:
                cells.append(f"{c}: {len(v)}, {pct(sum(y == 1.0 for y in v), len(v))}, {mean(v, 100)}")
        out.append(f"  {t} (tasks {len({run_['task'] for run_, _ in sra_runs if ttype(s['rows'][run_['task']]) == t})}) | "
                   + " | ".join(cells))
    # within task
    n_t, n_c, pairs = within_task([(run_["task"], COARSE[x["strategy"]], int(float(run_["row"]["score"]) == 1.0),
                                    float(run_["row"]["score"])) for run_, x in sra_runs])
    out.append(f"{S} within task: tasks {n_t}, tasks whose seeds use >= 2 coarse strategies {n_c}")
    for k, v in pairs.items():
        out.append(f"  {k}: {json.dumps(v)}")
    return out


def cross_source(recs):
    a = {(run_["task"], run_["seed"]): (run_["row"], x) for run_, x in recs["S1"]}
    b = {(run_["task"], run_["seed"]): (run_["row"], x) for run_, x in recs["S4"]}
    diff = [k for k in a if k in b and not (a[k][0].get("response") == b[k][0].get("response") and a[k][0].get(
        "iterations") == b[k][0].get("iterations") and a[k][0].get("subcalls_attempted") == b[k][0].get("subcalls_attempted"))]
    same_strat = sum(a[k][1]["strategy"] == b[k][1]["strategy"] for k in diff)
    moves = Counter(f"{COARSE[a[k][1]['strategy']]} -> {COARSE[b[k][1]['strategy']]}" for k in diff)
    fc = Counter(f"S1 {int(float(a[k][0]['score']) == 1.0)}, S4 {int(float(b[k][0]['score']) == 1.0)}" for k in diff)
    ident = [k for k in a if k in b and k not in diff]
    ident_same = sum(a[k][1]["strategy"] == b[k][1]["strategy"] and a[k][0]["score"] == b[k][0]["score"] for k in ident)
    return ["## S1 vs S4 (same tasks and seeds; S4 repeats S1's configuration)",
            f"identical runs {len(ident)} (same strategy and score: {ident_same}); differing runs {len(diff)}: same "
            f"coarse strategy {same_strat}; strategy moves {json.dumps(dict(sorted(moves.items())))}; fully correct "
            f"(1 = yes) {json.dumps(dict(sorted(fc.items())))}"]


def vocabulary(srcs):
    """Fixed strings the full output can contain (for the self-check-only scan)."""
    words = [STATUS, LIMITS, "strategy | runs | tasks | fully correct % | mean score (points) | completed sub-calls by "
             "kind | chunk / whole replies by type | per-question label accuracy | aligned line labels | count errors | "
             "errors-only answer", "n/a", "lines", "counts", "limit_text", "with_gold", "parsable_pct",
             "accuracy_pct_among_parsable", "runs_ge10_parsed", "per_run_median_pct", "lines_replies", "aligned",
             "items_with_gold", "accuracy_pct", "counts_replies", "with_pairs_and_gold", "pairs", "exact_pct",
             "abs_error", "mean_signed_error", "median", "p10", "p90", "min", "max",
             "runs_with_line_labels_rule_resolved", "answer_differs", "fully_correct_when_differs",
             "fully_correct_when_same", "combined runs by kinds present", "sensitivity (short questions): no_context_question "
             "sub-calls, of which holding item lines of questions under 20 characters only; iv_b runs with such a sub-call", "by question type", "within task",
             "tasks_higher", "tasks_lower", "tasks_equal", "fully_correct_diff_points", "mean_score_diff_points",
             "identical runs", "differing runs", "strategy moves", "coarse", "all runs", "all"]
    words += list(STRATS) + list(KINDS) + list(COARSE_ORDER) + list(ROLE.values())
    words += [s["desc"] for s in srcs.values()] + [ttype(x) for s in srcs.values() for x in s["rows"].values()]
    return "\n".join(words)


def hand_check(a, sra, sa, cov, srcs):
    """Structure of a sample of S1 runs (2 per strategy where available; random.Random(20261127)): per chunk or whole
    sub-call: kind, q, item lines found, lines with several questions, reply type, masked reply shape. No text, no
    gold, no score."""
    s = srcs["S1"]
    recs = [(run_, process_run(run_, s["ctx"][run_["task"]], sra, sa, cov, False)) for run_ in s["runs"]]
    rng = random.Random(20261127)
    out = ["HAND CHECK (structure only; no gold label, no score)"]
    by = defaultdict(list)
    for i, (run_, x) in enumerate(recs):
        by[x["strategy"]].append(i)
    pick = []
    for st in STRATS:
        pick += sorted(rng.sample(by[st], min(2, len(by[st]))))
    for n, i in enumerate(pick[: a.hand_check], 1):
        run_, x = recs[i]
        out.append(f"-- h{n:02d}: strategy {x['strategy']}; kinds {json.dumps(dict(sorted(x['kinds'].items())))}")
        calls = sra.traj_calls(run_["traj"], cov)
        T, labels = s["ctx"][run_["task"]]["T"], s["ctx"][run_["task"]]["labels"]
        shown = 0
        for c in calls:
            prompt = T.prompt_text(c.get("prompt"))
            q = len(T.hits(prompt))
            if q < 2 or shown >= 3:
                continue
            shown += 1
            reply = c.get("response") if isinstance(c.get("response"), str) else ""
            items, idx, multi = item_lines(prompt, T.hits, T.questions, s["ctx"][run_["task"]]["allq"])
            out.append(f"   {call_kind(q, s['ctx'][run_['task']]['nq'])} q {q} items {len(items)} multi {multi} "
                       f"prompt lines {len(prompt.splitlines())} reply {reply_type(reply, q, labels)} mentions "
                       f"{len(label_mentions(reply, labels))} aligned {int(align(items, multi, reply, labels) is not None)} "
                       f"shape: {mask(reply, labels)[:160]!r}")
    return "\n".join(out)


if __name__ == "__main__":
    sys.exit(main())
