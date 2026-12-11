"""Stage diagnosis of depth-1 (d1) runs: where does the 4B model fail in the generic RLM harness?
Scheme: docs/stage-diagnosis-scheme.md (written 2026-12-11, before any run on real traces). DESCRIPTIVE: no test, no
decision. Prints and writes aggregates only: counts per stage and flag; no context line, question, label name, answer,
prompt, code or model text.

Five stages, automatic detectors (operational definitions in the scheme; functions below):
  D  decomposition of the context   coverage of in-scope lines by sub-call prompts; keyword / regex labelling in code;
                                    lines per sub-call
  S  sub-calls                      none; number; lines per call; one line per call; exact repeats; label list in the
                                    prompt; label definitions in the prompt
  P  semantic processing            sub-call outputs against gold: per-line labels (accuracy), per-chunk counts
                                    (against the chunk's gold counts), or "not evaluable"
  A  aggregation                    counterfactual: the correct aggregation of the run's own sub-call outputs; the
                                    code's value against it; numbers copied by hand into code
  H  answer                         final answer against the code's last value; FINAL / FINAL_VAR misuse (paper
                                    prompt) and answer-dict submission (`answer["content"]`, `answer["ready"]`;
                                    the pinned library's mechanism): answer typed as a literal, dict misuse;
                                    default_answer; cut output; out of turns; repeated sub-call phase; plan as answer
Attribution of a wrong run (fixed order, backwards from the end of the pipeline; one primary stage per run):
  H if the correct value was in the REPL and the final answer is wrong; else A if the correct aggregation of the run's
  sub-call outputs gives the correct answer; else P if the sub-call outputs are wrong on in-scope lines (flag
  S_no_label_list when a context sub-call prompt lacks the label list); else D if coverage < 100% or keyword labelling;
  else "unknown". Every other detector that fires is a secondary flag.
Guard: while RUN is False the script exits 3 before reading any file. Tests: tools/test_stage.py (synthetic traces made
at run time; no real trace is read).
Usage (from experiments/rlm-repro/; only after the project lead's approval):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/stage_diagnosis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --gen-run <G session-2 output folder> --out outputs/stage_diagnosis.json
"""
import argparse, ast, glob, importlib.machinery, importlib.util, json, os, re, statistics, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
RUN = False
MIN_TEXT = 8  # shorter line texts are not matched (they occur inside other text)
TRUNC = 20000  # REPL output cut of the library (kernel/run_rlm.py REPL_TRUNCATION_CHARS)
COMPARE_PHRASES = ("more common than", "less common than", "same frequency as")
ANSWER_NAMES = {"answer", "ans", "result", "final", "final_answer"}
STAGES = ("H", "A", "P", "D", "unknown")
# G datasets by neutral codes in the output (amendment of 2026-12-11, before any run: the key "G:<dataset>" holds a
# label name for one dataset and would trip the output scan).
G_CODES = {"agnews": "ag", "yahoo": "ya", "spam": "sp"}
# Sets of d1 runs (arm "lib", depth 1; first row per (task, seed); rows skipped by the budget are not runs).
SETS = {
    "S1_16K": ["outputs/kb/kb/results.jsonl", "outputs/kb2/kb2/results.jsonl"],
    "K131": ["outputs/stepA131k/results.jsonl", "outputs/stepA131k_rerun/results.jsonl"],
    "G": ["{gen}/gen_d1_s1/results.jsonl", "{gen}/gen_d1_s2/results.jsonl"],
    "stepA_16K": ["outputs/stepA/results.jsonl"],
    "wrep_16K": ["outputs/wrep/wrep/results.jsonl"],
}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- text helpers
def norm_text(s):
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def find_labels(text, labels):
    """Labels named in text (whole words, case-insensitive, longest first, non-overlapping), in order of position
    (the rule of tools/subcall_repeat_analysis.find_labels)."""
    t, hits, taken = (text or "").lower(), [], []
    for lab in sorted(labels, key=len, reverse=True):
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(lab.lower()) + r"(?![a-z0-9])", t):
            if not any(m.start() < e and s < m.end() for s, e in taken):
                taken.append((m.start(), m.end()))
                hits.append((m.start(), lab.lower()))
    out = []
    for _, lab in sorted(hits):
        if lab not in out:
            out.append(lab)
    return out


def norm_answer(text, rule):
    """The answer named in a text, in the form of answer_of: count -> digits; comparison -> phrase; label -> label;
    user -> digits. None if the text names none."""
    if text is None:
        return None
    t = str(text)
    k = rule["kind"]
    if k == "count_one":
        m = re.search(r"-?\d+", t)
        return str(int(m.group())) if m else None
    if k == "compare_two":
        tl = t.lower()
        pos = [(tl.find(p), p) for p in COMPARE_PHRASES if p in tl]
        return min(pos)[1] if pos else None
    if k in ("argmax", "argmin"):
        f = find_labels(t, rule["candidates"])
        return f[0] if f else None
    if k in ("two_user", "most_user_label"):
        m = re.search(r"\d+", t)
        return m.group() if m else None
    return None


def answer_from_counts(rule, cnt):
    """answer_of on label counts (scope 'all' kinds only)."""
    k, c = rule["kind"], rule["candidates"]
    if k == "count_one":
        return str(cnt.get(c[0], 0))
    if k == "compare_two":
        a, b = cnt.get(c[0], 0), cnt.get(c[1], 0)
        return COMPARE_PHRASES[0] if a > b else COMPARE_PHRASES[1] if a < b else COMPARE_PHRASES[2]
    if k in ("argmax", "argmin"):
        vals = {lab: cnt.get(lab, 0) for lab in c}
        best = (max if k == "argmax" else min)(vals.values())
        top = [lab for lab, v in vals.items() if v == best]
        return top[0] if len(top) == 1 else None
    return None


def answer_of(rule, pairs):
    """Answer from (user, label) pairs of the in-scope lines (tools/subcall_repeat_analysis.answer_of)."""
    k, c = rule["kind"], rule["candidates"]
    if k in ("count_one", "compare_two", "argmax", "argmin"):
        return answer_from_counts(rule, Counter(l for _, l in pairs if l is not None))
    if k in ("two_user", "most_user_label"):
        per = Counter(u for u, l in pairs if l == c[0])
        users = list(rule["scope"][1]) if k == "two_user" else sorted({u for u, _ in pairs})
        vals = {u: per[u] for u in users}
        if not vals:
            return None
        best = max(vals.values())
        top = [u for u, v in vals.items() if v == best]
        return top[0] if len(top) == 1 else None
    return None


# ---------------------------------------------------------------- trace model
def calls_of(run):
    """Completed sub-calls in order: (block index, prompt, reply)."""
    return [(bi, c.get("prompt") or "", c.get("reply") or "") for bi, b in enumerate(run["blocks"]) for c in b["calls"]]


def lines_in(prompt, task):
    """Indices of context lines whose full text (lower-case, whitespace collapsed; at least MIN_TEXT characters)
    occurs in the prompt, in order of first position (duplicated texts: every line with that text)."""
    p = norm_text(prompt)
    pos = []
    for text, idx in task["by_text"].items():
        if len(text) < MIN_TEXT:
            continue
        j = p.find(text)
        if j >= 0:
            pos.append((j, idx))
    return [i for _, idx in sorted(pos) for i in idx], [idx for _, idx in sorted(pos)]


def has_label_list(prompt, labels):
    return len(find_labels(prompt, labels)) == len(labels)


ENUM = re.compile(r"^\s*(?:\d+[.):]|[-*•])\s*")
DEF_LINE = re.compile(r"^\s*(?:[-*•]|\d+[.)])?\s*\"?(?P<lab>[^:=\n\-–—]{1,60}?)\"?\s*(?::|=|\s[-–—]\s)\s*(?P<rest>.+)$")


def has_definitions(prompt, labels):
    """Label definitions: at least half of the labels (rounded up) each open a line followed by ':', '=' or a dash and
    at least 3 more words."""
    labs = {l.lower() for l in labels}
    seen = set()
    for line in (prompt or "").splitlines():
        m = DEF_LINE.match(line)
        if m and m.group("lab").strip().lower() in labs and len(m.group("rest").split()) >= 3:
            seen.add(m.group("lab").strip().lower())
    return len(seen) >= -(-len(labs) // 2)


def keyword_labelling(code, labels):
    """Keyword / regex labelling in code: (a) an `if` whose test has a string membership test or a re.* call and whose
    body names a label (or a label's first word) as a string; or (b) a dict literal with >= 2 label keys whose values are
    lists / tuples of strings (keyword lists)."""
    labs = {l.lower() for l in labels} | {l.lower().split()[0] for l in labels if l.split()}
    try:
        tree = ast.parse(code or "")
    except SyntaxError:
        return False

    def str_test(node):
        for n in ast.walk(node):
            if isinstance(n, ast.Compare) and any(isinstance(o, (ast.In, ast.NotIn)) for o in n.ops):
                if isinstance(n.left, ast.Constant) and isinstance(n.left.value, str):
                    return True
                if any(isinstance(x, (ast.List, ast.Tuple, ast.Set)) for x in n.comparators):
                    return True
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) \
                    and n.func.value.id == "re":
                return True
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "any":
                return True
        return False

    def names_label(nodes):
        return any(isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.strip().lower() in labs
                   for b in nodes for n in ast.walk(b))

    for n in ast.walk(tree):
        if isinstance(n, ast.If) and str_test(n.test) and names_label(n.body):
            return True
        if isinstance(n, ast.Dict):
            keys = [k.value.strip().lower() for k in n.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
            lists = [v for v in n.values if isinstance(v, (ast.List, ast.Tuple)) and v.elts
                     and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in v.elts)]
            if sum(k in labs for k in keys) >= 2 and len(lists) >= 2:
                return True
    return False


def hand_copied(code, prior_numbers):
    """Numbers copied by hand: the code holds >= 2 distinct integer literals >= 2 (outside range(), indexing and
    slicing) and every one of them occurred in an earlier sub-call reply or REPL output of the run."""
    try:
        tree = ast.parse(code or "")
    except SyntaxError:
        return False
    skip = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("range", "enumerate", "round"):
            skip |= {id(x) for a in n.args for x in ast.walk(a)}
        if isinstance(n, ast.Subscript):
            skip |= {id(x) for x in ast.walk(n.slice)}
    ints = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and type(n.value) is int
            and n.value >= 2 and id(n) not in skip}
    return len(ints) >= 2 and ints <= prior_numbers


def final_calls(text):
    """FINAL(...) / FINAL_VAR(...) uses in a root response outside code fences: [(kind, argument)]."""
    t = re.sub(r"```.*?```", "", text or "", flags=re.S)
    return [(m.group(1), m.group(2).strip()) for m in re.finditer(r"\b(FINAL_VAR|FINAL)\(([^()]*)\)", t)]


def answer_assignments(code):
    """Submissions through the pinned library's answer dict (third_party/rlm d04208a has no FINAL / FINAL_VAR):
    [(kind, value)] for `answer["content"] = ...` (kind 'name' with the variable name, 'literal' with the constant,
    'expr') and `answer["ready"] = True` (kind 'ready')."""
    try:
        tree = ast.parse(code or "")
    except SyntaxError:
        return []
    out = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Assign):
            continue
        for t in n.targets:
            if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id == "answer" \
                    and isinstance(t.slice, ast.Constant):
                if t.slice.value == "content":
                    v = n.value
                    out.append(("name", v.id) if isinstance(v, ast.Name) else
                               ("literal", v.value) if isinstance(v, ast.Constant) else ("expr", None))
                elif t.slice.value == "ready" and isinstance(n.value, ast.Constant) and n.value.value is True:
                    out.append(("ready", True))
    return out


# ---------------------------------------------------------------- per-run diagnosis
def subcall_outputs(run, task):
    """Per-line labels and per-chunk counts from the run's context sub-calls.
    Returns (labels {line: label}, chunks [(lines, {label: n})], per-call records)."""
    labels, chunks, recs = {}, [], []
    L = task["labels"]
    for bi, prompt, reply in calls_of(run):
        lines, groups = lines_in(prompt, task)
        rec = {"block": bi, "lines": lines, "label_list": has_label_list(prompt, L), "definitions": has_definitions(prompt, L),
               "type": None}
        if not lines:
            rec["type"] = "no_context"
            recs.append(rec)
            continue
        items, cnt = [], {}
        for line in reply.splitlines():
            body = ENUM.sub("", line, count=1)
            labs, ints = find_labels(body, L), re.findall(r"\b\d+\b", body)
            if len(labs) == 1 and not ints:
                items.append(labs[0])
            elif len(labs) == 1 and len(ints) == 1 and labs[0] not in cnt:
                cnt[labs[0]] = int(ints[0])
        if len(groups) == 1 and len(find_labels(reply, L)) == 1 and not cnt:
            rec["type"] = "lines"
            for i in groups[0]:
                labels.setdefault(i, find_labels(reply, L)[0])
        elif len(groups) >= 2 and not cnt and len(items) == len(groups):
            rec["type"] = "lines"
            for g, lab in zip(groups, items):
                for i in g:
                    labels.setdefault(i, lab)
        elif cnt:
            rec["type"] = "counts"
            chunks.append((set(lines), cnt))
        else:
            rec["type"] = "not_evaluable"
        recs.append(rec)
    return labels, chunks, recs


def counterfactual(task, labels, chunks):
    """Correct aggregation of the run's own sub-call outputs: per-line labels where every in-scope line has one;
    else, for scope 'all' kinds, per-line labels outside disjoint count chunks plus the chunks' counts when together
    they cover every line once. None if not computable."""
    rule, scope = task["rule"], task["in_scope"]
    if all(i in labels for i in scope):
        return answer_of(rule, [(task["lines"][i]["user"], labels[i]) for i in scope])
    if rule["scope"][0] != "all" or rule["kind"] not in ("count_one", "compare_two", "argmax", "argmin") or not chunks:
        return None
    covered = set()
    for ls, _ in chunks:
        if covered & ls:
            return None
        covered |= ls
    rest = set(scope) - covered
    if not all(i in labels for i in rest):
        return None
    cnt = Counter(labels[i] for i in rest)
    for _, c in chunks:
        cnt.update(c)
    return answer_from_counts(rule, cnt)


def code_value(run):
    """The code's last value: the variable given to FINAL_VAR (its value in the block's locals), else the last
    non-empty line of the last REPL output."""
    for resp in reversed(run["responses"]):
        for kind, arg in reversed(final_calls(resp)):
            if kind == "FINAL_VAR":
                for b in reversed(run["blocks"]):
                    if arg in (b.get("locals") or {}):
                        return str(b["locals"][arg])
    for bi in range(len(run["blocks"]) - 1, -1, -1):
        names = [v for k, v in answer_assignments(run["blocks"][bi].get("code")) if k == "name"]
        if names:
            for b in run["blocks"][bi:]:
                if names[-1] in (b.get("locals") or {}):
                    return str(b["locals"][names[-1]])
    for b in reversed(run["blocks"]):
        out = [l for l in (b.get("stdout") or "").splitlines() if l.strip()]
        if out:
            return out[-1]
    return None


def diagnose(run, task):
    """One run: detector values, flags and the primary stage ('correct' for a fully correct run)."""
    rule, L, scope = task["rule"], task["labels"], task["in_scope"]
    gold = task["gold"]
    labels, chunks, recs = subcall_outputs(run, task)
    ctx = [r for r in recs if r["type"] != "no_context"]
    seen = set().union(*[set(r["lines"]) for r in ctx]) if ctx else set()
    matchable = [i for i in scope if len(task["lines"][i]["text"]) >= MIN_TEXT]
    cov = (sum(i in seen for i in matchable) / len(matchable)) if matchable else 1.0
    keyword = any(keyword_labelling(b.get("code"), L) for b in run["blocks"])
    sizes = [len(r["lines"]) for r in ctx]
    prompts = [p for _, p, _ in calls_of(run)]
    dup = len(prompts) - len(set(prompts))
    # P: per-line accuracy and chunk counts on in-scope lines
    ins = set(scope)
    lab_eval = [(task["lines"][i]["gold"], labels[i]) for i in labels if i in ins]
    lab_wrong = sum(g != p for g, p in lab_eval)
    chunk_eval = []
    for ls, c in chunks:
        if ls & ins:
            gc = Counter(task["lines"][i]["gold"] for i in ls)
            chunk_eval.append(all(gc.get(k, 0) == v for k, v in c.items()))
    p_wrong = lab_wrong > 0 or any(not ok for ok in chunk_eval)
    # A
    cf = counterfactual(task, labels, chunks)
    cv = code_value(run)
    cv_n = norm_answer(cv, rule)
    prior, manual = set(), False
    for b in run["blocks"]:
        if prior and hand_copied(b.get("code"), prior):
            manual = True
        for c in b["calls"]:
            prior |= {int(x) for x in re.findall(r"\b\d+\b", c.get("reply") or "")}
        prior |= {int(x) for x in re.findall(r"\b\d+\b", b.get("stdout") or "")}
    # H
    ans = norm_answer(run["answer"], rule)
    repl_vals = [cv_n] + [norm_answer(v, rule) for b in run["blocks"] for k, v in (b.get("locals") or {}).items()
                          if k.lower() in ANSWER_NAMES and isinstance(v, (str, int, float))]
    repl_correct = gold in [v for v in repl_vals if v is not None]
    fin = [f for r in run["responses"] for f in final_calls(r)]
    names = set().union(*[set((b.get("locals") or {}).keys()) for b in run["blocks"]]) if run["blocks"] else set()
    fv_misuse = any(k == "FINAL_VAR" and (not re.fullmatch(r"[A-Za-z_]\w*", a) or a not in names) for k, a in fin)
    f_misuse = any(k == "FINAL" and re.fullmatch(r"[A-Za-z_]\w*", a or "") and a in names for k, a in fin)
    subs = [x for b in run["blocks"] for x in answer_assignments(b.get("code"))]
    typed = any(k == "literal" for k, _ in subs)
    dict_misuse = any(k == "literal" and isinstance(v, str) and v in names - {"answer"} for k, v in subs) \
        or (any(k == "ready" for k, _ in subs) and not any(k in ("name", "literal", "expr") for k, _ in subs))
    sent, repeat_phase = set(), False
    for b in run["blocks"]:
        ps = {c.get("prompt") or "" for c in b["calls"]}
        if ps and sent and ps <= sent:
            repeat_phase = True
        sent |= ps
    a_txt = run["answer"] or ""
    plan = ("```" in a_txt or "llm_query" in a_txt or bool(re.match(r"\s*(step\s*1\b|1\.\s|first[,:]? )", a_txt, re.I))
            or (sum(1 for l in a_txt.splitlines() if l.strip()) >= 3 and ans is None))
    trunc = (run.get("iters_with_trunc") or 0) > 0 or any(len(b.get("stdout") or "") >= TRUNC for b in run["blocks"])
    flags = {
        "D_coverage_lt_1": cov < 1, "D_keyword": keyword,
        "S_none": not calls_of(run), "S_per_line": bool(sizes) and max(sizes) == 1, "S_repeats": dup > 0,
        "S_no_label_list": any(not r["label_list"] for r in ctx), "S_no_definitions": bool(ctx) and not any(r["definitions"] for r in ctx),
        "P_wrong_in_scope": p_wrong, "P_not_evaluable": any(r["type"] == "not_evaluable" for r in ctx),
        "A_cf_correct": cf is not None and cf == gold, "A_code_ne_cf": cf is not None and cv_n is not None and cv_n != cf,
        "A_hand_copied": manual,
        "H_answer_ne_code": cv_n is not None and ans != cv_n, "H_final_misuse": f_misuse, "H_final_var_misuse": fv_misuse,
        "H_answer_typed": typed, "H_answer_dict_misuse": dict_misuse,
        "H_default_answer": run.get("ended_by") == "default_answer", "H_truncated": trunc,
        "H_out_of_turns": (run.get("iterations") or 0) >= (run.get("max_iterations") or 10 ** 9) and run.get("ended_by") != "answer_ready",
        "H_repeat_phase": repeat_phase, "H_plan_as_answer": plan,
    }
    correct = ans is not None and ans == gold
    if correct:
        stage = "correct"
    elif repl_correct:
        stage = "H"
    elif flags["A_cf_correct"]:
        stage = "A"
    elif p_wrong:
        stage = "P"
    elif cov < 1 or keyword:
        stage = "D"
    else:
        stage = "unknown"
    return {"stage": stage, "flags": {k: bool(v) for k, v in flags.items()}, "coverage": cov, "n_calls": len(prompts),
            "lines_per_call": sizes, "repeats": dup, "label_eval": (len(lab_eval), len(lab_eval) - lab_wrong),
            "chunk_eval": (len(chunk_eval), sum(chunk_eval)), "not_evaluable": sum(r["type"] == "not_evaluable" for r in ctx),
            "cf": cf is not None, "repl_correct": repl_correct}


def summarize(diags):
    """Aggregates of a set: stages of wrong runs, flag counts among wrong runs, detector means."""
    wrong = [d for d in diags if d["stage"] != "correct"]
    out = {"runs": len(diags), "correct": len(diags) - len(wrong), "wrong": len(wrong),
           "primary": {s: sum(d["stage"] == s for d in wrong) for s in STAGES},
           "flags_wrong": dict(sorted(Counter(k for d in wrong for k, v in d["flags"].items() if v).items())),
           "flags_correct": dict(sorted(Counter(k for d in diags if d["stage"] == "correct" for k, v in d["flags"].items() if v).items()))}
    if diags:
        out["coverage_mean"] = round(statistics.mean(d["coverage"] for d in diags), 4)
        out["calls_median"] = statistics.median(d["n_calls"] for d in diags)
        sizes = [s for d in diags for s in d["lines_per_call"]]
        out["lines_per_call_median"] = statistics.median(sizes) if sizes else None
        le = [d["label_eval"] for d in diags]
        out["subcall_label_accuracy"] = round(sum(b for _, b in le) / sum(a for a, _ in le), 4) if sum(a for a, _ in le) else None
        ce = [d["chunk_eval"] for d in diags]
        out["subcall_chunk_exact"] = round(sum(b for _, b in ce) / sum(a for a, _ in ce), 4) if sum(a for a, _ in ce) else None
        out["calls_not_evaluable"] = sum(d["not_evaluable"] for d in diags)
    return out


# ---------------------------------------------------------------- real data (only with RUN = True)
def make_task(row, labels, sra):
    """Task record from a shard row: context lines (text, user, gold label), scope rule, in-scope lines, gold answer."""
    rule = sra.scope_rule(row["question"], row["task"], row["answer_type"], labels)
    if rule["kind"] in (None, "excluded", "label_independent"):
        return None
    lines, by_text = [], {}
    for i, (d, u, q, g) in enumerate(sra.parse_lines(row["context_window_text_with_labels"], True)):
        lines.append({"text": norm_text(q), "user": u, "date": d, "gold": (g or "").lower()})
        by_text.setdefault(norm_text(q), []).append(i)
    scope = [i for i, x in enumerate(lines) if sra.in_scope(rule, x["date"], x["user"])]
    return {"labels": [l.lower() for l in labels], "rule": {**rule, "candidates": [c.lower() for c in rule["candidates"]]},
            "lines": lines, "by_text": by_text, "in_scope": scope, "gold": sra.norm_answer(row["answer"])}


def load_run(row, traj_dir):
    """Run record from a results row and its trajectory (first file with iteration records)."""
    files = sorted(glob.glob(os.path.join(traj_dir, str(row["run_id"]), "*.jsonl")))
    for f in files:
        recs = [json.loads(l) for l in open(f) if l.strip()]
        its = [x for x in recs if isinstance(x, dict) and "iteration" in x]
        if not its:
            continue
        meta = recs[0] if recs and "iteration" not in recs[0] else {}
        blocks = []
        for it in its:
            for cb in it.get("code_blocks") or []:
                res = cb.get("result") or {}
                blocks.append({"code": cb.get("code") or "", "stdout": res.get("stdout") or "", "locals": res.get("locals") or {},
                               "calls": [{"prompt": c.get("prompt") if isinstance(c.get("prompt"), str) else json.dumps(c.get("prompt")),
                                          "reply": c.get("response") if isinstance(c.get("response"), str) else ""}
                                         for c in res.get("rlm_calls") or []]})
        return {"answer": row.get("response"), "ended_by": row.get("ended_by"), "iterations": row.get("iterations"),
                "max_iterations": meta.get("max_iterations"), "iters_with_trunc": row.get("iters_with_trunc"),
                "responses": [it.get("response") or "" for it in its], "blocks": blocks}
    return None


def run(a):
    import pyarrow.parquet as pq
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    rows_by_set = {}
    for name, files in SETS.items():
        rows, seen = [], set()
        for f in files:
            p = f.format(gen=a.gen_run) if "{gen}" in f else os.path.join(ROOT, f)
            for r in map(json.loads, open(p)):
                if r.get("depth") != 1 or r.get("arm") not in ("lib", None) or r.get("status") == "skipped_budget":
                    continue
                k = (str(r["task_id"]), str(r["seed"]))
                if k not in seen:
                    seen.add(k)
                    rows.append((r, os.path.join(os.path.dirname(p), "trajectories")))
        rows_by_set[name] = rows
    ids = sorted({int(str(r["task_id"]).split("_")[1]) for rs in rows_by_set.values() for r, _ in rs})
    shard_rows = {}
    for path in sorted(glob.glob(a.shards)):
        for x in pq.read_table(path, columns=["id", "dataset", "context_window_text_with_labels", "question", "task",
                                              "answer_type", "answer"], filters=[("id", "in", ids)]).to_pylist():
            shard_rows[f"oolong_{x['id']}"] = x
    labels_of = {}
    for x in shard_rows.values():
        labels_of.setdefault(x["dataset"], set()).update(g.lower() for *_, g in sra.parse_lines(x["context_window_text_with_labels"], True) if g)
    out = {}
    for name, rows in rows_by_set.items():
        by_ds = {}
        for r, tdir in rows:
            x = shard_rows.get(str(r["task_id"]))
            if x is None:
                raise Fail(f"{name}: a task is missing from the shards")
            task = make_task(x, sorted(labels_of[x["dataset"]]), sra)
            rn = load_run(r, tdir)
            key = f"{name}:{G_CODES[x['dataset']]}" if name == "G" else name
            d = by_ds.setdefault(key, {"diags": [], "not_diagnosable": 0, "no_trajectory": 0})
            if task is None:
                d["not_diagnosable"] += 1
            elif rn is None:
                d["no_trajectory"] += 1
            else:
                d["diags"].append(diagnose(rn, task))
        for key, d in by_ds.items():
            out[key] = {**summarize(d["diags"]), "not_diagnosable": d["not_diagnosable"], "no_trajectory": d["no_trajectory"]}
    text = json.dumps(out, indent=1, sort_keys=True)
    lab_names = set().union(*labels_of.values()) if labels_of else set()
    hits = sra.output_scan(text, lab_names, [x["question"] for x in shard_rows.values()])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--gen-run", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not RUN:
        print("NOT APPROVED: RUN is False; nothing is read or computed", file=sys.stderr)
        return 3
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
