"""Scoring and diagnosis of "CodeQA: d1 baseline" (docs/codeqa-d1.md, sections "Scoring", "Diagnosis" and "Diagnosis
details"). Offline, descriptive: no test, no decision. Written and committed before any CodeQA reply or trace was read;
run once on the 76 runs. Prints and writes aggregates only: counts, shares, means; task codes T01-T19 (the order of
tools/cqd1_tasks.json); no question, choice, context, answer letter of a task, reply, prompt, code or error text.

Scoring (tools/cqd1_score.py, sha256 pinned): primary = LongBench's extract_answer (no answer = wrong); secondary
"compensated" (no answer = 0.25) and "lenient" (official reading, else the lenient one). Run score 1 / 0; a missing
row, an error or skipped_budget = 0 (intention to treat), counted separately; a timeout run is scored on its answer.
Task score = mean over its 4 seeds; benchmark score = mean over the 19 tasks (%). 95% interval: percentile bootstrap
over tasks (19 drawn with replacement, B = 10,000, random.Random(20261213)), primary score only. Chance 25%.

Diagnosis: the detectors of the registration; reused unchanged (sha256 chain pinned): tools/stage_followup1.py
(no_subcall_cause), and through it tools/stage_validation.py and tools/stage_diagnosis.py (diagnose() on a pseudo task
without lines or labels: only H_default_answer, H_out_of_turns, H_truncated, H_repeat_phase and S_none are taken;
code_value()). P and A: "not evaluable" (no step-level gold).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cqd1_analysis.py --data <LongBench-v2 data.json> \\
      --runs ../../../analysis-raw/codeqa-d1/k1 ../../../analysis-raw/codeqa-d1/k2 --out outputs/cqd1_analysis.json
"""
import argparse, ast, bisect, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, random, re
import statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FU_SHA = "4c79c70a5770f9422351f6644254e4aecd40fd895e6bec71fba7425f060ea8ef"  # tools/stage_followup1.py
SCORE_SHA = "ff90ca1df29122b471937f19788ca05f7873558840bec88c4ed2c48b105f02ee"  # tools/cqd1_score.py
TASKS_SHA = "789d2d2958f65e4e303f4bbda5aaaba6f364efb280f6763bfc9ece65207dfe06"  # tools/cqd1_tasks.json
LB_SHA = "15d61c22d92c96900b3c4948b6aeea218d3214b676a65df48e7b8555604c7fe2"  # LongBench-v2 data.json
SEEDS = (1, 2, 3, 4)
MIN_RUN = 200  # characters of a verbatim context run (registration "Coverage")
K = 50  # aligned window length of the run finder (any common run of >= 2K - 1 characters holds an aligned window)
MAX_CANDS = 256  # text positions tried per context window (repetitive text); see find_runs
TRUNC = 20000  # REPL output shown to the root, per block (library format_iteration)
SEGMENT = 10000  # characters per segment of the file proxy (Diagnosis details (c))
FULL = 0.99  # W3 threshold of sub-call coverage
MAX_MODEL_LEN, SUB_MAX_TOKENS = 32768, 1024
CHAR_PER_TOKEN = 7114081 / 1896582  # characters per Qwen3 token over the 19 contexts (cqd1_tasks.json sums)
PROMPT_LIMIT_TOK = MAX_MODEL_LEN - SUB_MAX_TOKENS  # vLLM rejects prompt + max_tokens > max_model_len
PROMPT_LIMIT_CHARS = round(PROMPT_LIMIT_TOK * CHAR_PER_TOKEN)
B, BOOT_SEED, CHANCE = 10000, 20261213, 0.25
MENTION_RE = re.compile(r"\b(llm_query|llm_query_batched|rlm_query|rlm_query_batched)\b")
CTX_ERR_RE = re.compile(r"maximum context length|max_model_len|context length|longer than the maximum|too many tokens"
                        r"|exceeds? the model", re.I)
SCAN_METHODS = ("find", "count", "split", "splitlines")
LEVELS = ("W0", "W1", "W2", "W3")
H_FLAGS = ("H_answer_ne_code", "H_plan_as_answer", "H_repeat_phase", "H_default_answer", "H_out_of_turns",
           "H_truncated", "H_timeout")


class Fail(Exception):
    pass


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load_mod(name, path, sha):
    if sha is not None and sha_file(path) != sha:
        raise Fail(f"tools/{os.path.basename(path)} differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def load_all():
    fu = load_mod("stage_followup1", os.path.join(HERE, "stage_followup1.py"), FU_SHA)
    sd = fu.load_sv().load_sd()
    sc = load_mod("cqd1_score", os.path.join(HERE, "cqd1_score.py"), SCORE_SHA)
    return fu, sd, sc


# ---------------------------------------------------------------- coverage
def ext_right(a, i, b, j):
    """Length of the common prefix of a[i:] and b[j:]."""
    n, step = 0, 1024
    while step:
        while a[i + n:i + n + step] == b[j + n:j + n + step] and i + n + step <= len(a) and j + n + step <= len(b):
            n += step
        step //= 2
    return n


def ext_left(a, i, b, j):
    """Length of the common suffix of a[:i] and b[:j]."""
    n = 0
    while n < i and n < j and a[i - n - 1] == b[j - n - 1]:
        n += 1
    return n


def find_runs(ctx, texts, min_run=MIN_RUN):
    """Context intervals [s, e) of length >= min_run that occur verbatim in one of the texts, with the index of that
    text: [(s, e, text index)]. Every context position is scanned against aligned K-windows of the texts (joined by
    NUL, which the contexts do not hold), so every common run of >= 2K - 1 characters is found. A window with more
    than MAX_CANDS text positions (repetitive text) is tried on its first MAX_CANDS positions only."""
    texts = [t or "" for t in texts]
    if not any(len(t) >= min_run for t in texts):
        return []
    T = "\x00".join(texts)
    starts, pos = [], 0
    for t in texts:
        starts.append(pos)
        pos += len(t) + 1
    idx = {}
    for q in range(0, len(T) - K + 1, K):
        w = T[q:q + K]
        if "\x00" not in w:
            idx.setdefault(w, []).append(q)
    out, i, N = [], 0, len(ctx)
    while i <= N - K:
        cands = idx.get(ctx[i:i + K])
        if not cands:
            i += 1
            continue
        best = i + 1
        for q in cands[:MAX_CANDS]:
            r = K + ext_right(ctx, i + K, T, q + K)
            l = ext_left(ctx, i, T, q)
            if l + r >= min_run:
                out.append((i - l, i + r, bisect.bisect_right(starts, q) - 1))
                best = max(best, i + r)
        i = best if best > i + 1 else i + 1
    return out


def ctx_index(ctx):
    """Aligned K-windows of the context: {window: [positions]}."""
    idx = {}
    for p in range(0, len(ctx) - K + 1, K):
        idx.setdefault(ctx[p:p + K], []).append(p)
    return idx


def has_run(ctx, idx, text, min_run=MIN_RUN):
    """True if the text holds a verbatim context run of >= min_run characters (per-text test; find_runs attributes
    a run to one text only)."""
    text = text or ""
    j = 0
    while j <= len(text) - K:
        cands = idx.get(text[j:j + K])
        if cands:
            for p in cands[:MAX_CANDS]:
                if K + ext_right(text, j + K, ctx, p + K) + ext_left(text, j, ctx, p) >= min_run:
                    return True
        j += 1
    return False


def mark(n, intervals):
    cov = bytearray(n)
    for s, e, *_ in intervals:
        cov[s:e] = b"\x01" * (e - s)
    return cov


def shown_output(block):
    """The block's output as the root saw it (library format_execution_result without the variable list, cut at
    TRUNC characters)."""
    s = ""
    if block.get("stdout"):
        s += "\n" + block["stdout"]
    if block.get("stderr"):
        s += "\n" + block["stderr"]
    return s[:TRUNC]


def coverage(ctx, run):
    """Character coverage: (a) completed sub-call prompts, (b) shown REPL outputs, union; context sub-calls; segment
    proxy."""
    prompts = [c["prompt"] for b in run["blocks"] for c in b["calls"]]
    ra = find_runs(ctx, prompts)
    rb = find_runs(ctx, [shown_output(b) for b in run["blocks"]])
    ca, cb = mark(len(ctx), ra), mark(len(ctx), rb)
    cu = bytes(x | y for x, y in zip(ca, cb)) if rb else ca
    n = len(ctx) or 1
    idx = ctx_index(ctx) if ra else {}
    ctx_calls = [k for k, p in enumerate(prompts) if ra and has_run(ctx, idx, p)]
    segs = [(s, min(s + SEGMENT, len(ctx))) for s in range(0, len(ctx), SEGMENT)]

    def seg_share(c, frac):
        """Share of segments with any covered character (frac 0) or with >= frac of their characters covered."""
        if not segs:
            return 0.0
        if frac:
            return sum(c[s:e].count(1) >= frac * (e - s) for s, e in segs) / len(segs)
        return sum(c[s:e].count(1) > 0 for s, e in segs) / len(segs)

    return {"cov_sub": ca.count(1) / n, "cov_out": cb.count(1) / n, "cov_any": cu.count(1) / n,
            "ctx_calls": len(ctx_calls), "ctx_call_idx": ctx_calls,
            "seg_any": seg_share(cu, 0), "seg_sub": seg_share(ca, 0), "seg_out": seg_share(cb, 0),
            "seg_half_any": seg_share(cu, 0.5), "segments": len(segs)}


# ---------------------------------------------------------------- code detectors
def whole_scan(code):
    """A search on the unsliced `context`: re.<f>(..., context, ...), context.find / .count / .split / .splitlines,
    `... in context` (AST; regex fallback when the block does not parse)."""
    try:
        tree = ast.parse(code or "")
    except SyntaxError:
        c = code or ""
        return bool(re.search(r"\bre\.\w+\([^)]*\bcontext\b(?!\s*\[)", c)
                    or re.search(r"\bcontext\.(find|count|split|splitlines)\s*\(", c)
                    or re.search(r"\bin\s+context\b(?!\s*\[)", c))
    is_ctx = lambda n: isinstance(n, ast.Name) and n.id == "context"
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            f = n.func
            if isinstance(f.value, ast.Name) and f.value.id == "re" and \
                    any(is_ctx(a) for a in list(n.args) + [k.value for k in n.keywords]):
                return True
            if is_ctx(f.value) and f.attr in SCAN_METHODS:
                return True
        if isinstance(n, ast.Compare) and any(isinstance(o, (ast.In, ast.NotIn)) for o in n.ops) and \
                any(is_ctx(c) for c in n.comparators):
            return True
    return False


def level(n_ctx_calls, cov_sub, scan):
    if n_ctx_calls:
        return "W3" if cov_sub >= FULL else "W2"
    return "W1" if scan else "W0"


# ---------------------------------------------------------------- sub-call errors and sizes
def error_causes(row):
    """Failed sub-calls by cause: context_length (the returned error text, or failing that an exception of the same
    record, names the length limit), other_400 (HTTP 400 without that phrase), other."""
    out = collections.Counter()
    for rec in row.get("subcall_records") or []:
        f = rec.get("failed") or 0
        if not f:
            continue
        strs = rec.get("error_strings") or []
        exc = rec.get("error_exceptions") or []
        rec_ctx = any(CTX_ERR_RE.search(e.get("text") or "") for e in exc)
        left = f
        for e in strs:
            n = min(e.get("count", 1), left)
            t = e.get("text") or ""
            if CTX_ERR_RE.search(t) or rec_ctx:
                out["context_length"] += n
            elif "400" in t:
                out["other_400"] += n
            else:
                out["other"] += n
            left -= n
        if left > 0:
            if rec_ctx:
                out["context_length"] += left
            elif any("400" in (e.get("text") or "") for e in exc):
                out["other_400"] += left
            else:
                out["other"] += left
    return dict(out)


def failed_prompt_chars(row):
    """Prompt characters of failed sub-calls: exact for llm_query records; the batch mean for batched records."""
    exact, mean = [], []
    for rec in row.get("subcall_records") or []:
        f = rec.get("failed") or 0
        if not f:
            continue
        if rec.get("kind") == "llm_query":
            exact.append(rec.get("prompt_chars") or 0)
        else:
            mean += [(rec.get("prompt_chars") or 0) / max(1, rec.get("n") or 1)] * f
    return exact, mean


# ---------------------------------------------------------------- trajectories
def prompt_text(p):
    if isinstance(p, str):
        return p
    if isinstance(p, list):
        return "\n".join(m.get("content") if isinstance(m, dict) and isinstance(m.get("content"), str)
                         else json.dumps(m) for m in p)
    if isinstance(p, dict) and isinstance(p.get("content"), str):
        return p["content"]
    return json.dumps(p)


def in_tokens(c):
    us = (c.get("usage_summary") or {}).get("model_usage_summaries") or {}
    v = [x.get("total_input_tokens") for x in us.values() if isinstance(x, dict)]
    return sum(x for x in v if isinstance(x, int)) if v else None


def load_traj(row, tdir):
    """Run record in the form of stage_diagnosis.load_run, plus stderr and per-call input tokens."""
    for f in sorted(glob.glob(os.path.join(tdir, str(row["run_id"]), "*.jsonl"))):
        recs = [json.loads(l) for l in open(f) if l.strip()]
        its = [x for x in recs if isinstance(x, dict) and "iteration" in x]
        if not its:
            continue
        meta = recs[0] if recs and "iteration" not in recs[0] else {}
        blocks = []
        for it in its:
            for cb in it.get("code_blocks") or []:
                res = cb.get("result") or {}
                blocks.append({"code": cb.get("code") or "", "stdout": res.get("stdout") or "",
                               "stderr": res.get("stderr") or "", "locals": res.get("locals") or {},
                               "calls": [{"prompt": prompt_text(c.get("prompt")),
                                          "reply": c.get("response") if isinstance(c.get("response"), str) else "",
                                          "in_tok": in_tokens(c)} for c in res.get("rlm_calls") or []]})
        return {"answer": row.get("response"), "ended_by": row.get("ended_by"), "iterations": row.get("iterations"),
                "max_iterations": meta.get("max_iterations") or 12, "iters_with_trunc": row.get("iters_with_trunc"),
                "responses": [it.get("response") or "" for it in its], "blocks": blocks}
    return None


PSEUDO = {"labels": [], "rule": {"kind": "codeqa", "candidates": [], "scope": ("all",)}, "lines": [], "by_text": {},
          "in_scope": [], "gold": None}


def diag_run(sd, fu, sc, row, run, ctx):
    d = sd.diagnose(run, PSEUDO)
    cov = coverage(ctx, run)
    scan = any(whole_scan(b["code"]) for b in run["blocks"])
    ans = run["answer"] or ""
    a_letter = sc.read(ans)[0]
    cv = sd.code_value(run)
    c_letter = sc.read(cv)[0] if cv is not None else None
    plan = "```" in ans or "llm_query" in ans or (sum(1 for l in ans.splitlines() if l.strip()) >= 3 and a_letter is None)
    flags = {"H_answer_ne_code": a_letter is not None and c_letter is not None and a_letter != c_letter,
             "H_plan_as_answer": plan, "H_repeat_phase": d["flags"]["H_repeat_phase"],
             "H_default_answer": d["flags"]["H_default_answer"], "H_out_of_turns": d["flags"]["H_out_of_turns"],
             "H_truncated": d["flags"]["H_truncated"], "H_timeout": row.get("status") == "timeout"}
    calls = [c for b in run["blocks"] for c in b["calls"]]
    chars = [len(c["prompt"]) for c in calls]
    written = any(MENTION_RE.search(b["code"]) for b in run["blocks"])
    return {"flags": {k: bool(v) for k, v in flags.items()}, "scan": scan,
            "level": level(cov["ctx_calls"], cov["cov_sub"], scan),
            "cov_sub": cov["cov_sub"], "cov_out": cov["cov_out"], "cov_any": cov["cov_any"],
            "seg_any": cov["seg_any"], "seg_sub": cov["seg_sub"], "seg_out": cov["seg_out"],
            "seg_half_any": cov["seg_half_any"], "ctx_calls": cov["ctx_calls"], "completed_traj": len(calls),
            "chars": chars, "in_tok": [c["in_tok"] for c in calls if c["in_tok"] is not None],
            "never_written": not written, "s_none": d["flags"]["S_none"],
            "cause": fu.no_subcall_cause(row, run) if d["flags"]["S_none"] else None}


# ---------------------------------------------------------------- aggregation
def stats(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "mean": round(statistics.mean(xs), 4), "median": round(statistics.median(xs), 4),
            "min": round(min(xs), 4), "max": round(max(xs), 4)}


def bench(task_scores):
    return 100 * sum(task_scores) / len(task_scores) if task_scores else None


def bootstrap(task_scores, b=B, seed=BOOT_SEED):
    rng = random.Random(seed)
    n = len(task_scores)
    vals = sorted(sum(task_scores[rng.randrange(n)] for _ in range(n)) / n * 100 for _ in range(b))
    return round(vals[int(0.025 * b)], 2), round(vals[int(0.975 * b) - 1], 2)


def acc(recs, key="s"):
    return round(100 * sum(r[key] for r in recs) / len(recs), 2) if recs else None


def scan_output(text, forbidden):
    """No question or choice text (>= 12 characters) and no string value longer than 40 characters in the output."""
    hits = sum(1 for f in forbidden if len(f) >= 12 and f in text)
    obj = json.loads(text)
    long_vals = []

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and len(o) > 40:
            long_vals.append(o)
    walk(obj)
    return hits, len(long_vals)


def analyse(tasks, data, run_dirs, mods):
    """tasks: cqd1_tasks.json records; data: {id: LongBench record}; run_dirs: download folders."""
    fu, sd, sc = mods
    code = {t["id"]: f"T{i + 1:02d}" for i, t in enumerate(tasks)}
    for t in tasks:
        x = data.get(t["id"])
        if x is None or hashlib.sha256(x["context"].encode()).hexdigest() != t["context_sha256"]:
            raise Fail(f"{code[t['id']]}: context missing or sha256 differs")
    rows, bad, tdir_of = {}, 0, {}
    for rd in run_dirs:
        p = os.path.join(rd, "codeqa_d1", "results.jsonl")
        for l in open(p):
            if not l.strip():
                continue
            try:
                r = json.loads(l)
            except ValueError:
                bad += 1
                continue
            if r.get("run_id") not in rows:
                rows[r["run_id"]] = r
                tdir_of[r["run_id"]] = os.path.join(rd, "codeqa_d1", "trajectories")
    per, forms = [], collections.Counter()
    for t in tasks:
        x = data[t["id"]]
        gold = x["answer"]
        for s in SEEDS:
            rid = f"codeqa_{t['id']}_d1_L20000_s{s}"
            r = rows.get(rid)
            rec = {"task": code[t["id"]], "seed": s, "difficulty": t["difficulty"], "length": t["length"],
                   "has_row": r is not None}
            if r is None or r.get("status") in ("skipped_budget", "error") or r.get("status") not in ("ok", "timeout"):
                rec.update({"executed": False, "s": 0.0, "comp": 0.0, "len_s": 0.0, "form": "missing",
                            "status": None if r is None else r.get("status")})
                per.append(rec)
                continue
            p, form = sc.read(r.get("response"))
            off = sc.official(r.get("response"))
            rec.update({"executed": True, "status": r.get("status"), "form": form,
                        "s": sc.score(off, gold), "comp": sc.compensated(off, gold), "len_s": sc.score(p, gold),
                        "attempted": r.get("subcalls_attempted") or 0, "completed": r.get("subcalls_completed") or 0,
                        "failed": r.get("subcalls_failed") or 0, "causes": error_causes(r),
                        "failed_chars": failed_prompt_chars(r), "wall": r.get("wall_secs"),
                        "iterations": r.get("iterations"), "ended_by": r.get("ended_by"),
                        "guard_stop": r.get("guard_stop"), "guard_lag": r.get("guard_stop_lag_s"),
                        "guard_cap": bool(r.get("guard_cap_exceeded")), "guard_restart": bool(r.get("guard_worker_restarted"))})
            forms[form] += 1
            run = load_traj(r, tdir_of[rid])
            if run is not None:
                rec.update(diag_run(sd, fu, sc, r, run, x["context"]))
            per.append(rec)
    ex = [x for x in per if x["executed"]]
    dg = [x for x in ex if "flags" in x]
    by_task = collections.defaultdict(list)
    for x in per:
        by_task[x["task"]].append(x)
    ts = {k: sum(x["s"] for x in v) / len(v) for k, v in by_task.items()}
    tc = {k: sum(x["comp"] for x in v) / len(v) for k, v in by_task.items()}
    tl = {k: sum(x["len_s"] for x in v) / len(v) for k, v in by_task.items()}
    order = [code[t["id"]] for t in tasks]
    diff_of = {code[t["id"]]: t["difficulty"] for t in tasks}
    len_of = {code[t["id"]]: t["length"] for t in tasks}
    prim = [ts[k] for k in order]
    lo, hi = bootstrap(prim)
    out = {"planned": len(per), "rows": len(rows), "bad_json_rows": bad, "executed": len(ex), "diagnosed": len(dg),
           "missing_or_error": len(per) - len(ex),
           "status": dict(collections.Counter(str(x["status"]) for x in ex)),
           "ended_by": dict(collections.Counter(str(x["ended_by"]) for x in ex)),
           "answer_forms": dict(forms),
           "accuracy": {"primary": round(bench(prim), 2), "compensated": round(bench([tc[k] for k in order]), 2),
                        "lenient": round(bench([tl[k] for k in order]), 2), "chance": 100 * CHANCE,
                        "primary_minus_chance": round(bench(prim) - 100 * CHANCE, 2),
                        "ci95_bootstrap_tasks": [lo, hi], "ci_method": f"percentile, B={B}, seed={BOOT_SEED}",
                        "ci_excludes_chance": not (lo <= 100 * CHANCE <= hi),
                        "runs_correct": int(sum(x["s"] for x in per))},
           "by_task": {k: {"primary": round(100 * ts[k], 1), "compensated": round(100 * tc[k], 1),
                           "lenient": round(100 * tl[k], 1), "difficulty": diff_of[k], "length": len_of[k]} for k in order},
           "by_seed": {str(s): {"primary": acc([x for x in per if x["seed"] == s]),
                                "compensated": acc([x for x in per if x["seed"] == s], "comp"),
                                "lenient": acc([x for x in per if x["seed"] == s], "len_s")} for s in SEEDS},
           "by_difficulty": {d: {"tasks": sum(diff_of[k] == d for k in order),
                                 "primary": round(bench([ts[k] for k in order if diff_of[k] == d]), 2),
                                 "compensated": round(bench([tc[k] for k in order if diff_of[k] == d]), 2),
                                 "lenient": round(bench([tl[k] for k in order if diff_of[k] == d]), 2)}
                             for d in sorted(set(diff_of.values()))},
           "by_length": {g: {"tasks": sum(len_of[k] == g for k in order),
                             "primary": round(bench([ts[k] for k in order if len_of[k] == g]), 2)}
                         for g in sorted(set(len_of.values()))}}
    # diagnosis
    n = len(dg) or 1
    pooled_chars = [c for x in dg for c in x["chars"]]
    pooled_tok = [c for x in dg for c in x["in_tok"]]
    causes = collections.Counter()
    for x in ex:
        causes.update(x["causes"])
    f_exact = [c for x in ex for c in x["failed_chars"][0]]
    f_mean = [c for x in ex for c in x["failed_chars"][1]]
    out["diagnosis"] = {
        "P": "not evaluable", "A": "not evaluable",
        "never_written": {"runs": sum(x["never_written"] for x in dg), "share": round(sum(x["never_written"] for x in dg) / n, 4)},
        "no_completed_subcall": {"runs": sum(x["s_none"] for x in dg),
                                 "causes": dict(collections.Counter(x["cause"] for x in dg if x["cause"]))},
        "whole_context_scan": sum(x["scan"] for x in dg),
        "coverage_chars": {"any": stats([x["cov_any"] for x in dg]), "subcall": stats([x["cov_sub"] for x in dg]),
                           "output": stats([x["cov_out"] for x in dg]),
                           "runs_any_eq_0": sum(x["cov_any"] == 0 for x in dg),
                           "runs_subcall_ge_full": sum(x["cov_sub"] >= FULL for x in dg)},
        "coverage_segments_file_proxy": {"segment_chars": SEGMENT, "any": stats([x["seg_any"] for x in dg]),
                                         "subcall": stats([x["seg_sub"] for x in dg]), "output": stats([x["seg_out"] for x in dg]),
                                         "half_covered_any": stats([x["seg_half_any"] for x in dg])},
        "subcalls": {"attempted": stats([x["attempted"] for x in ex]), "completed": stats([x["completed"] for x in ex]),
                     "failed": stats([x["failed"] for x in ex]), "attempted_sum": sum(x["attempted"] for x in ex),
                     "completed_sum": sum(x["completed"] for x in ex), "failed_sum": sum(x["failed"] for x in ex),
                     "runs_with_failed": sum(x["failed"] > 0 for x in ex),
                     "completed_in_trajectories": sum(x["completed_traj"] for x in dg),
                     "context_subcalls": sum(x["ctx_calls"] for x in dg),
                     "chars_per_call_pooled": stats(pooled_chars),
                     "chars_per_call_run_mean": stats([statistics.mean(x["chars"]) for x in dg if x["chars"]]),
                     "chars_per_call_run_median": stats([statistics.median(x["chars"]) for x in dg if x["chars"]])},
        "failed_by_cause": dict(causes),
        "largest_input": {"limit_tokens": PROMPT_LIMIT_TOK, "max_model_len": MAX_MODEL_LEN,
                          "limit_chars_est": PROMPT_LIMIT_CHARS, "chars_per_token": round(CHAR_PER_TOKEN, 4),
                          "completed_max_chars": max(pooled_chars) if pooled_chars else None,
                          "completed_max_chars_share_of_limit": round(max(pooled_chars) / PROMPT_LIMIT_CHARS, 4) if pooled_chars else None,
                          "completed_max_in_tokens": max(pooled_tok) if pooled_tok else None,
                          "completed_max_in_tokens_share_of_max_model_len": round(max(pooled_tok) / MAX_MODEL_LEN, 4) if pooled_tok else None,
                          "per_run_max_chars": stats([max(x["chars"]) for x in dg if x["chars"]]),
                          "completed_over_limit_chars": sum(c > PROMPT_LIMIT_CHARS for c in pooled_chars),
                          "failed_exact_chars": stats(f_exact), "failed_batch_mean_chars": stats(f_mean),
                          "failed_over_limit_chars": sum(c > PROMPT_LIMIT_CHARS for c in f_exact + f_mean)},
        "levels": {w: {"runs": sum(x["level"] == w for x in dg), "share": round(sum(x["level"] == w for x in dg) / n, 4),
                       "accuracy": acc([x for x in dg if x["level"] == w])} for w in LEVELS},
        "h_flags": {f: {"runs": sum(x["flags"][f] for x in dg), "share": round(sum(x["flags"][f] for x in dg) / n, 4)}
                    for f in H_FLAGS},
        "by_correct": {g: {"runs": len(v), "coverage_any_mean": stats([x["cov_any"] for x in v]).get("mean"),
                           "subcalls_attempted_mean": stats([x["attempted"] for x in v]).get("mean"),
                           "never_written": sum(x["never_written"] for x in v),
                           "flags": {f: sum(x["flags"][f] for x in v) for f in H_FLAGS},
                           "levels": {w: sum(x["level"] == w for x in v) for w in LEVELS}}
                       for g, v in (("correct", [x for x in dg if x["s"] == 1]), ("wrong", [x for x in dg if x["s"] != 1]))},
        "guard": {"stops": dict(collections.Counter(str(x["guard_stop"]) for x in ex if x["guard_stop"])),
                  "lags": stats([x["guard_lag"] for x in ex if x["guard_stop"]]),
                  "hard_restarts": sum(x["guard_restart"] for x in ex), "cap_exceeded": sum(x["guard_cap"] for x in ex)},
        "cost": {"wall": stats([x["wall"] for x in ex]), "iterations": stats([x["iterations"] for x in ex])},
    }
    text = json.dumps(out, indent=1, sort_keys=True)
    forbidden = [data[t["id"]]["question"] for t in tasks] + \
                [data[t["id"]][f"choice_{c}"] for t in tasks for c in "ABCD" if data[t["id"]].get(f"choice_{c}")]
    hits, longs = scan_output(text, forbidden)
    if hits or longs:
        raise Fail(f"output scan: {hits} question/choice texts, {longs} long string values")
    return text


def run(a, lb_sha=LB_SHA, tasks_sha=TASKS_SHA, tasks_path=os.path.join(HERE, "cqd1_tasks.json")):
    if sha_file(a.data) != lb_sha:
        raise Fail("data.json differs from the pinned sha256")
    if sha_file(tasks_path) != tasks_sha:
        raise Fail("cqd1_tasks.json differs from the pinned sha256")
    tasks = json.load(open(tasks_path))["tasks"]
    ids = {t["id"] for t in tasks}
    data = {x["_id"]: x for x in json.load(open(a.data)) if x["_id"] in ids}
    return analyse(tasks, data, a.runs, load_all())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (refusing to overwrite)", file=sys.stderr)
        return 2
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    open(a.out, "w").write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
