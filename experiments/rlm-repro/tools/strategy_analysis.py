"""EXPLORATORY mechanism analyses (2026-11-02; after all confirmatory analyses, which stay as reported): root code
strategies per run, and label accuracy of single-question sub-calls at depth 1. Reads trajectories, results.jsonl and
the two OOLONG shards locally; prints AGGREGATES ONLY (no context lines, questions, labels, answers, prompts or model
text). No pre-registered script is modified or imported; run selection and context lines come from
tools/coverage_analysis.py (exploratory, 2026-11-02).

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/strategy_analysis.py --shard16k <validation-00003-of-00009.parquet> \
        --shard131k <validation-00007-of-00009.parquet> [--workers 8]

A. Strategy categories (per run; a run can have several; rules applied to every root code block, parsed with `ast`;
   names keep their meaning across the blocks of a run because the REPL keeps its variables):
   - prints_context_text: a print() call whose arguments contain the context or a name derived from it (assigned from
     an expression that mentions `context` or another derived name, or a loop variable over one), outside len()/sum()/
     int()/float()/bool()/round(); covers printing slices and samples to inspect the structure.
   - Search operations: str.count/find/rfind/index/rindex/startswith/endswith with a literal argument; re.findall/
     search/match/finditer/fullmatch/sub/subn (or a compiled pattern) with a literal pattern; `"literal" in x`; a loop
     variable over a literal collection used in any of these. Targets named `answer` (the REPL answer dict) are ignored.
     A literal is checkable if it has >= 3 characters and a letter or digit (regex patterns: if they compile). It is
     judged against the task's data lines (the context lines containing "|| Instance:", not the context's header,
     which names the label set): "structural" if it occurs in >= 50% of the data lines, "present" if it occurs in at
     least one, "absent" if in none (case-insensitive; regex patterns: re.IGNORECASE, matched per line).
     Per code block, over the searches whose target is not derived from sub-call replies:
     - keyword_regex_search: at least one present, non-structural literal (keyword lists, regex counts);
     - absent_string_search: no present literal and at least one absent one (the block's searches can never match a
       data line, e.g. a search for a "label" field or for label names, which the data lines do not contain);
     - parses_structure: only structural literals (e.g. the line's field markers).
   - counts_subcall_replies: a search operation whose target is derived from sub-call replies (e.g. counting labels).
     Names are derived from sub-call replies if assigned from a call of llm_query/llm_query_batched/rlm_query* or of a
     function defined in the run whose body calls one of them, or from an expression using such a name.
   - subcall_per_question / per_chunk / whole_context / no_context_question: by the number q of context questions
     (question texts >= 20 characters) in each sub-call prompt: q = 1; 2 <= q < 90% of the task's questions; q >= 90%;
     q = 0. Depth 1: completed sub-calls (trajectory `rlm_calls`); depth 0: the blocked attempts recorded in
     results.jsonl (prompt text kept by the runner), reported as attempted.
   - code_as_final_answer: the final answer contains code tokens: `answer[`, `print(`, `import`, `def`, `llm_query(`
     or `context[` (a code fence alone does not count, since short answers are sometimes fenced), i.e. code that was
     submitted as the answer instead of being executed.
   - no_code_block: the run has no code block.
   Per arm: share of runs per category and fully-correct rate among them.
B. Sub-call label accuracy (depth 1): completed sub-calls whose prompt contains exactly one context question (q = 1).
   Gold = that line's label in the shard's labelled context (questions occurring twice with different labels are
   skipped). The reply is parsed to the task's label set (read from the shard): a label is found if the label or its
   first word occurs as a whole word (case-insensitive). Parsed label: the only label found; else the only label
   inside **bold** text; else the only label directly after "category / answer / label / classification" and ":",
   "=", "-" or "is". Otherwise the reply is unparsable. Per length: share
   parsable, accuracy among parsable; per run (>= 10 parsed single-question sub-calls): final fully correct among runs
   with accuracy >= 90% and < 90%, and by accuracy bins (< 60, 60-70, 70-80, 80-90, >= 90%).
"""
import argparse, ast, importlib.util, json, os, re, statistics, sys
from collections import Counter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("coverage_analysis", os.path.join(HERE, "coverage_analysis.py"))
cov = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cov)

MIN_Q, MIN_LIT, WHOLE = 20, 3, 0.9
SEARCH_ATTRS = {"count", "find", "rfind", "index", "rindex", "startswith", "endswith"}
RE_FUNCS = {"findall", "search", "match", "finditer", "fullmatch", "sub", "subn"}
LLM = {"llm_query", "llm_query_batched", "rlm_query", "rlm_query_batched"}
SCALAR = {"len", "sum", "int", "float", "bool", "round"}
CODE_ANSWER = re.compile(r"\banswer\[|\bprint\(|\bimport\s+\w|\bdef\s+\w+\(|llm_query\(|context\[")
CATS = ["prints_context_text", "parses_structure", "keyword_regex_search", "absent_string_search", "counts_subcall_replies",
        "subcall_per_question", "subcall_per_chunk", "subcall_whole_context", "subcall_no_context_question",
        "code_as_final_answer", "no_code_block"]
DATA = {}  # task -> dict(ctx, ctx_lower, questions, gold); LABELS; filled before the pool forks


# ---------- A. code rules ----------
def names_in(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def calls_llm(node, extra=frozenset()):
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if (isinstance(f, ast.Name) and (f.id in LLM or f.id in extra)) or (isinstance(f, ast.Attribute) and f.attr in LLM):
                return True
    return False


def targets(t):
    if isinstance(t, ast.Name):
        return [t.id]
    if isinstance(t, (ast.Tuple, ast.List)):
        return [x for e in t.elts for x in targets(e)]
    if isinstance(t, ast.Starred):
        return targets(t.value)
    return []


def str_collection(v):
    """String literals of a literal list/tuple/set, of a dict's keys and list values, or of a single string."""
    out = []
    if isinstance(v, (ast.List, ast.Tuple, ast.Set)):
        out = [e.value for e in v.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    elif isinstance(v, ast.Dict):
        for k, x in zip(v.keys, v.values):
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                out.append(k.value)
            out += str_collection(x)
    return out


def mentions(expr, names):
    """True if expr uses one of names outside a scalar call such as len()."""
    stack = [expr]
    while stack:
        n = stack.pop()
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in SCALAR:
            continue
        if isinstance(n, ast.Name) and n.id in names:
            return True
        stack.extend(ast.iter_child_nodes(n))
    return False


class State:
    def __init__(self):
        self.sub, self.ctx, self.strs, self.rx, self.fn = set(), {"context"}, {}, {}, set()


def bind(tree, st):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and calls_llm(node, st.fn):
            st.fn.add(node.name)
    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            pairs = []
            if isinstance(node, ast.Assign):
                pairs = [(t, node.value) for t in node.targets]
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign)) and node.value is not None:
                pairs = [(node.target, node.value)]
            elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
                pairs = [(node.target, node.iter)]
            elif isinstance(node, ast.NamedExpr):
                pairs = [(node.target, node.value)]
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) \
                    and node.func.attr in ("append", "extend", "update", "add", "insert"):
                pairs = [(node.func.value, a) for a in node.args]
            for t, v in pairs:
                tn = set(targets(t))
                if not tn:
                    continue
                if calls_llm(v, st.fn) or names_in(v) & st.sub:
                    if tn - st.sub:
                        st.sub |= tn; changed = True
                elif mentions(v, st.ctx) and tn - st.ctx:
                    st.ctx |= tn; changed = True
                lits = str_collection(v)
                if not lits and isinstance(v, ast.Name) and v.id in st.strs:
                    lits = st.strs[v.id]
                if not lits and isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr in ("items", "keys", "values") \
                        and isinstance(v.func.value, ast.Name) and v.func.value.id in st.strs:
                    lits = st.strs[v.func.value.id]
                for n in tn:  # literal collections only grow (union), so the fixpoint terminates
                    if lits and not set(lits) <= set(st.strs.get(n, ())):
                        st.strs[n] = sorted(set(st.strs.get(n, ())) | set(lits)); changed = True
                if isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == "compile" and v.args \
                        and isinstance(v.args[0], ast.Constant) and isinstance(v.args[0].value, str):
                    for n in tn:
                        st.rx[n] = v.args[0].value


def lits_of(arg, st):
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return [arg.value]
    if isinstance(arg, ast.Name) and arg.id in st.strs:
        return st.strs[arg.id]
    return []


def searches(tree, st):
    """(kind, literals, target) for every search operation: kind 'plain' or 'regex'."""
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            f = n.func
            if isinstance(f.value, ast.Name) and f.value.id == "re" and f.attr in RE_FUNCS and n.args:
                out.append(("regex", lits_of(n.args[0], st), n.args[1] if len(n.args) > 1 else None))
            elif isinstance(f.value, ast.Name) and f.value.id in st.rx and f.attr in RE_FUNCS:
                out.append(("regex", [st.rx[f.value.id]], n.args[0] if n.args else None))
            elif f.attr in SEARCH_ATTRS and n.args:
                out.append(("plain", lits_of(n.args[0], st), f.value))
        elif isinstance(n, ast.Compare) and any(isinstance(o, (ast.In, ast.NotIn)) for o in n.ops):
            out.append(("plain", lits_of(n.left, st), n.comparators[0]))
    return [(k, l, t) for k, l, t in out if l]


def literal_kind(kind, lit, data):
    """'structural' / 'present' / 'absent', or None if not checkable (cached per task)."""
    key = (kind, lit)
    if key in data["cache"]:
        return data["cache"][key]
    out = None
    if kind == "regex":
        try:
            rx = re.compile(lit, re.IGNORECASE)
        except re.error:
            rx = None
        if rx is not None and len(lit.strip()) >= MIN_LIT:  # matched per context line only (short strings)
            hits = sum(bool(rx.search(l)) for l in data["lines"])
            out = "absent" if hits == 0 else "structural" if hits >= 0.5 * len(data["lines"]) else "present"
    else:
        s = lit.strip().lower()
        if len(s) >= MIN_LIT and any(c.isalnum() for c in s):
            hits = sum(s in l for l in data["lines_lower"])
            out = "absent" if hits == 0 else "structural" if hits >= 0.5 * len(data["lines"]) else "present"
    data["cache"][key] = out
    return out


def classify_code(blocks, data):
    st, cats, unparsable = State(), set(), 0
    for code in blocks:
        try:
            tree = ast.parse(code)
        except SyntaxError:
            unparsable += 1
            continue
        bind(tree, st)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print":
                if any(mentions(a, st.ctx) for a in list(n.args) + [k.value for k in n.keywords]):
                    cats.add("prints_context_text")
        kinds = []
        for kind, lits, tgt in searches(tree, st):
            if tgt is not None and (isinstance(tgt, ast.Name) and tgt.id == "answer" or
                                    isinstance(tgt, ast.Subscript) and isinstance(tgt.value, ast.Name) and tgt.value.id == "answer"):
                continue
            if tgt is not None and (calls_llm(tgt, st.fn) or names_in(tgt) & st.sub):
                cats.add("counts_subcall_replies")
                continue
            kinds += [k for k in (literal_kind(kind, l, data) for l in lits) if k]
        if "present" in kinds:
            cats.add("keyword_regex_search")
        elif "absent" in kinds:
            cats.add("absent_string_search")
        elif kinds:
            cats.add("parses_structure")
    return cats, unparsable


KEY = 16


def q_index(qs):
    idx = {}
    for i, q in enumerate(qs):
        idx.setdefault(q[:KEY], []).append(i)
    return idx


def questions_in(prompt, qs, idx):
    """Ids of questions that occur in prompt (exact substring), via their first KEY characters."""
    hit = set()
    for p in range(len(prompt) - KEY + 1):
        for i in idx.get(prompt[p:p + KEY], ()):
            if i not in hit and prompt.startswith(qs[i], p):
                hit.add(i)
    return sorted(hit)


# ---------- B. reply parsing ----------
def labels_in(text, labels):
    return {lab for lab in labels for w in {lab, lab.split()[0]} if re.search(r"\b" + re.escape(w) + r"\b", text)}


def parse_label(reply, labels):
    """Exactly one label in the reply; else exactly one inside **bold**; else exactly one right after
    "category / answer / label / classification" followed by ":", "=", "-" or "is"."""
    r = reply.lower()
    found = labels_in(r, labels)
    if len(found) == 1:
        return found.pop()
    bold = set().union(*[labels_in(b, labels) for b in re.findall(r"\*\*(.+?)\*\*", r)] or [set()])
    if len(bold) == 1:
        return bold.pop()
    intro = {lab for lab in labels for w in {lab, lab.split()[0]}
             if re.search(r"\b(?:category|answer|label|classification)\b\s*(?:is|:|=|-)\s*[\"'*`]*\s*" + re.escape(w) + r"\b", r)}
    return intro.pop() if len(intro) == 1 else None


def worker(job):
    length, label, task, seed, run, response, blocked_prompts = job
    data = DATA[task]
    traj = cov.traj_lines(run["traj"])
    if not any(isinstance(x, dict) and "iteration" in x for x in traj):
        return {"length": length, "arm": label, "no_trajectory": True}
    blocks = [cb.get("code") or "" for it in traj[1:] for cb in it.get("code_blocks") or []]
    cats, unparsable = classify_code(blocks, data)
    if not blocks:
        cats.add("no_code_block")
    if CODE_ANSWER.search(response or ""):
        cats.add("code_as_final_answer")
    qs, nq = data["questions"], len(data["questions"])
    calls = [(c.get("prompt"), c.get("response")) for it in traj[1:] for cb in it.get("code_blocks") or []
             for c in (cb.get("result") or {}).get("rlm_calls") or []]
    prompts = [cov.msg_text({"content": p}) if not isinstance(p, list) else "\n".join(cov.msg_text(x) for x in p) for p, _ in calls]
    if label != "d1":
        prompts = list(blocked_prompts)
    kinds, single = Counter(), []
    for i, p in enumerate(prompts):
        hit = questions_in(p, qs, data["qidx"])
        q = len(hit)
        kinds["per_question" if q == 1 else "whole_context" if q >= WHOLE * nq else "per_chunk" if q >= 2 else "no_context_question"] += 1
        if q == 1 and label == "d1":
            gold = data["gold"].get(qs[hit[0]])
            reply = calls[i][1] if isinstance(calls[i][1], str) else ""
            single.append((gold, parse_label(reply, DATA["__labels__"])))
    for k in ("per_question", "per_chunk", "whole_context", "no_context_question"):
        if kinds[k]:
            cats.add(f"subcall_{k}")
    return {"length": length, "arm": label, "task": task, "seed": seed, "correct": run["correct"], "cats": sorted(cats),
            "blocks": len(blocks), "unparsable_blocks": unparsable, "subcall_kinds": dict(kinds), "single": single}


def load_rows(folders, depth, arm):
    """response and blocked sub-call prompts per (task, seed), first executed copy (as in coverage_analysis.runs_of)."""
    out = {}
    for f in folders:
        for line in open(os.path.join(cov.OUT, f, "results.jsonl")):
            d = json.loads(line)
            k = (str(d["task_id"]), str(d["seed"]))
            if str(d.get("depth")) != depth or d.get("arm") != arm or k[1] not in cov.SEEDS or k in out:
                continue
            if d.get("status") in (None, "", "skipped_budget"):
                continue
            out[k] = (d.get("response") or "", [p for r in d.get("subcall_records") or [] if r.get("blocked") for p in r.get("prompts") or []])
    return out


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard16k", required=True)
    ap.add_argument("--shard131k", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    import pyarrow.parquet as pq
    rows = {}
    for sh in (a.shard16k, a.shard131k):
        for r in pq.read_table(sh, columns=["id", "dataset", "context_window_text", "context_window_text_with_labels"]).to_pylist():
            if r["dataset"] == "trec_coarse":
                rows[f"oolong_{r['id']}"] = r
    arms = {(ln, lb): cov.runs_of(f, dp, ar) for ln, lb, f, dp, ar in cov.ARMS}
    extra = {(ln, lb): load_rows(f, dp, ar) for ln, lb, f, dp, ar in cov.ARMS}
    labels, amb = set(), 0
    for t in {t for rs in arms.values() for t, _ in rs}:
        r = rows[t]
        gold, seen = {}, {}
        for l in r["context_window_text_with_labels"].splitlines():
            if cov.MARKER in l and "|| Label:" in l:
                q = l.split(cov.MARKER, 1)[1].rsplit("|| Label:", 1)[0].strip()
                lab = l.rsplit("|| Label:", 1)[1].strip()
                labels.add(lab)
                if q in seen and seen[q] != lab:
                    gold[q] = None
                else:
                    seen[q] = lab; gold.setdefault(q, lab)
        amb += sum(v is None for v in gold.values())
        ctx = r["context_window_text"]
        qs = sorted({l.split(cov.MARKER, 1)[1].strip() for l in ctx.splitlines() if cov.MARKER in l} - {""})
        qs = [q for q in qs if len(q) >= MIN_Q]
        lines = [l for l in ctx.splitlines() if cov.MARKER in l]
        DATA[t] = {"ctx": ctx, "ctx_lower": ctx.lower(), "lines": lines, "lines_lower": [l.lower() for l in lines],
                   "questions": qs, "qidx": q_index(qs), "gold": gold, "cache": {}}
    DATA["__labels__"] = sorted(labels)
    jobs = [(ln, lb, t, s, run, *extra[(ln, lb)][(t, s)]) for (ln, lb), rs in arms.items() for (t, s), run in sorted(rs.items())]
    with Pool(a.workers) as pool:
        res = pool.map(worker, jobs, chunksize=1)
    excluded = [f"{r['length']} {r['arm']}" for r in res if r.get("no_trajectory")]
    res = [r for r in res if not r.get("no_trajectory")]
    rep = {"note": "EXPLORATORY; aggregates only; rule-based classification; confirmatory results unchanged",
           "label_set_size": len(labels), "questions_with_conflicting_gold_skipped": amb,
           "runs": len(res), "runs_without_readable_trajectory_excluded": excluded,
           "code_blocks": sum(r["blocks"] for r in res), "code_blocks_unparsable": sum(r["unparsable_blocks"] for r in res)}
    per = {}
    for ln, lb, *_ in cov.ARMS:
        rs = [r for r in res if r["length"] == ln and r["arm"] == lb]
        e = {"runs": len(rs), "fully_correct_pct": pct(sum(r["correct"] for r in rs), len(rs)), "categories": {}}
        for c in CATS:
            w = [r for r in rs if c in r["cats"]]
            wo = [r for r in rs if c not in r["cats"]]
            e["categories"][c] = {"runs": len(w), "share_pct": pct(len(w), len(rs)),
                                  "fully_correct_pct_with": pct(sum(r["correct"] for r in w), len(w)),
                                  "fully_correct_pct_without": pct(sum(r["correct"] for r in wo), len(wo))}
        k = Counter()
        for r in rs:
            k.update(r["subcall_kinds"])
        e["subcall_prompts_by_kind" + ("_completed" if lb == "d1" else "_attempted_blocked")] = dict(k)
        per[f"{ln} {lb}"] = e
    rep["strategies_per_arm"] = per
    acc = {}
    for ln in ("16K", "131K"):
        rs = [r for r in res if r["length"] == ln and r["arm"] == "d1"]
        allc = [x for r in rs for x in r["single"]]
        withgold = [x for x in allc if x[0] is not None]
        parsed = [x for x in withgold if x[1] is not None]
        runs = []
        for r in rs:
            p = [x for x in r["single"] if x[0] is not None and x[1] is not None]
            if len(p) >= 10:
                runs.append((sum(g == l for g, l in p) / len(p), r["correct"], len(p)))
        hi = [x for x in runs if x[0] >= 0.9]
        lo = [x for x in runs if x[0] < 0.9]
        acc[ln] = {"single_question_subcalls": len(allc), "with_unambiguous_gold": len(withgold),
                   "parsable_pct": pct(len(parsed), len(withgold)), "unparsable_pct": pct(len(withgold) - len(parsed), len(withgold)),
                   "label_accuracy_pct_among_parsable": pct(sum(g == l for g, l in parsed), len(parsed)),
                   "label_accuracy_pct_counting_unparsable_as_wrong": pct(sum(g == l for g, l in parsed), len(withgold)),
                   "runs_with_single_question_subcalls": sum(bool(r["single"]) for r in rs),
                   "runs_with_>=10_parsed": len(runs),
                   "per_run_accuracy_median_pct": round(100 * statistics.median([x[0] for x in runs]), 1) if runs else None,
                   "per_run_accuracy_max_pct": round(100 * max(x[0] for x in runs), 1) if runs else None,
                   "runs_by_accuracy_bin": {f"[{lo}, {hi})": {"runs": len(b), "fully_correct_pct": pct(sum(x[1] for x in b), len(b))}
                                            for lo, hi in ((0, 60), (60, 70), (70, 80), (80, 90), (90, 101))
                                            for b in [[x for x in runs if lo <= 100 * x[0] < hi]]},
                   "runs_accuracy_>=90": {"runs": len(hi), "fully_correct_pct": pct(sum(x[1] for x in hi), len(hi))},
                   "runs_accuracy_<90": {"runs": len(lo), "fully_correct_pct": pct(sum(x[1] for x in lo), len(lo))},
                   "d1_runs_without_single_question_subcalls": {"runs": sum(not r["single"] for r in rs),
                                                                "fully_correct_pct": pct(sum(r["correct"] for r in rs if not r["single"]), sum(not r["single"] for r in rs))}}
    rep["subcall_label_accuracy_d1"] = acc
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
