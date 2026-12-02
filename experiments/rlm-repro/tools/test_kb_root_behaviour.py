"""Tests of the pure functions of tools/kb_root_behaviour.py (synthetic code and labels only).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_kb_root_behaviour.py
"""
import importlib.machinery, importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("kb_root_behaviour", os.path.join(HERE, "kb_root_behaviour.py"))
kr = importlib.util.module_from_spec(importlib.util.spec_from_loader("kb_root_behaviour", loader))
loader.exec_module(kr)
LABELS = ["alpha", "beta gamma", "delta"]
RESULTS = []


def check(name, cond):
    RESULTS.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name)


def t_batching_code():
    numbered = 'ps = ["\\n".join(f"{i+1}: {q}" for i, q in enumerate(b)) for b in batches]\nr = llm_query_batched(ps)'
    check("numbered prompts sent with llm_query_batched", kr.batching_code(numbered))
    check("no llm_query_batched", not kr.batching_code('ps = [f"{i}: {q}" for i, q in enumerate(xs)]'))
    check("llm_query_batched without numbering", not kr.batching_code("r = llm_query_batched([q for q in xs])"))
    check("empty code", not kr.batching_code(""))


def t_exception_type():
    err = "Traceback (most recent call last):\n  File \"<x>\", line 1\nValueError: bad\nDuring handling\nIndexError: list index"
    check("last exception line wins", kr.exception_type(err) == "IndexError")
    check("dotted type reduced", kr.exception_type("json.decoder.JSONDecodeError: x") == "JSONDecodeError")
    check("no exception", kr.exception_type("warning only\n") is None and kr.exception_type(None) is None)


def t_quoted_labels():
    code = "if 'alpha' in s: c['beta'] += 1\nx = \"DELTA\"\ny = alpha_count"
    check("quoted full label, first word and case", kr.quoted_labels(code, LABELS) == {"alpha", "beta gamma", "delta"})
    check("unquoted names ignored", kr.quoted_labels("alpha = delta + 1", LABELS) == set())


def t_main_strategy():
    check("numbered batches first", kr.main_strategy("i_per_question", 2, True) == "numbered_batches")
    check("per question", kr.main_strategy("i_per_question", 0, False) == "per_question")
    check("passages", all(kr.main_strategy(s, 0, False) == "passages" for s in ("ii_lines", "ii_counts", "iii_whole_context")))
    check("self-labelled", kr.main_strategy("iv_a_no_subcall", 0, True) == "self_labelled")
    check("no sub-call", kr.main_strategy("iv_a_no_subcall", 0, False) == "no_subcall")
    check("other", kr.main_strategy("combined", 0, False) == "other" and kr.main_strategy("iv_b_no_context_subcalls_only", 0, False) == "other")


def t_abandon_cause():
    check("no batching code", kr.abandon_cause([(False, "SyntaxError")], 0, 0) is None)
    check("batch sent", kr.abandon_cause([(True, None)], 3, 0) is None)
    check("exception of the first batching block", kr.abandon_cause([(False, None), (True, "SyntaxError"), (True, None)], 0, 0) == "SyntaxError")
    check("failed sub-calls", kr.abandon_cause([(True, None)], 0, 5) == "failed sub-calls")
    check("no exception", kr.abandon_cause([(True, None)], 0, 0) == "no exception")


for f in (t_batching_code, t_exception_type, t_quoted_labels, t_main_strategy, t_abandon_cause):
    f()
n_ok = sum(ok for _, ok in RESULTS)
print(f"{n_ok} / {len(RESULTS)} pass")
sys.exit(0 if n_ok == len(RESULTS) else 1)
