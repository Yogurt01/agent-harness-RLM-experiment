"""Follow-up 1 of the stage diagnosis (docs/stage-diagnosis-scheme.md, "Follow-up 1"; ordered 2026-12-11). Offline,
descriptive: no test, no decision. Uses tools/stage_diagnosis.py and tools/stage_validation.py unchanged (sha256 pinned
below) on the 458 diagnosable primary d1 runs. Prints and writes aggregates only (counts, shares; dataset codes ag / ya /
sp; no label name, question, line, answer, prompt or code).
  1  correct / wrong from the REGISTERED score of each run (score == 1.0), not from the tool's answer form; primary stage
     by the rule of the scheme (H -> A -> P -> D -> unknown) on the tool's detectors; flags in correct and wrong runs.
     Check: where both sources agree, the stage equals stage_diagnosis' stage (else FAIL).
  2  D counterfactual: read set = context lines in any completed sub-call prompt (lines_in), all lines if the run labels
     by keyword / regex in code (D_keyword), and the in-scope lines too short to match (< MIN_TEXT characters) when every
     matchable in-scope line was read. Gold labels on the read in-scope lines, aggregated by the question's rule
     (answer_of; counts only over the read lines, no scaling). Wrong runs: read nothing in scope / read-set answer
     wrong (reading insufficient) / read-set answer right (error after reading); by set and question kind.
     Sensitivity: read set plus the lines shown in REPL output (stdout).
  3  accuracy (registered) by workflow level and question kind (comparison = compare_two, count_one, other):
     W0 no context sub-call and no keyword labelling; W1 keyword labelling, no context sub-call; W2 context sub-calls,
     coverage < 1; W3 context sub-calls, coverage = 1 (context sub-call = completed sub-call whose prompt holds >= 1
     context line). Coverage groups 0 / (0, 0.5) / [0.5, 1) / 1. Chance per cell: uniform over the valid answers (mean
     over runs of 1 / number of valid answers) and the most frequent gold answer of the cell (share).
  4  runs without a completed sub-call in the trajectory (S_none): cause from the results row and the code: completed
     per row but not in the trajectory; failed (timeout / other exception) with none completed; attempted but neither
     completed nor failed (abandoned); written in code but never attempted; never written.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/stage_followup1.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --gen-run <G session-2 output folder> --main outputs/stage_diagnosis.json --out outputs/stage_followup1.json
"""
import argparse, collections, hashlib, importlib.machinery, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SV_SHA = "2a10585c735b2a75c5a851481e36c6edc444597852f59bafaf293f3820693a1a"  # tools/stage_validation.py
STAGES = ("H", "A", "P", "D", "unknown")
KINDS = ("comparison", "count_one", "other")
LEVELS = ("W0", "W1", "W2", "W3")
COV_GROUPS = ("0", "(0,0.5)", "[0.5,1)", "1")
CALL_RE = re.compile(r"\b(llm_query|llm_query_batched|rlm_query|rlm_query_batched)\s*\(")
CAUSES = ("completed_not_in_trajectory", "failed_timeout", "failed_other", "abandoned", "written_not_attempted", "never_written")


class Fail(Exception):
    pass


def load_sv(path=os.path.join(HERE, "stage_validation.py")):
    if hashlib.sha256(open(path, "rb").read()).hexdigest() != SV_SHA:
        raise Fail("tools/stage_validation.py differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader("stage_validation", path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("stage_validation", loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 1
def registered_correct(row):
    s = row.get("score")
    return isinstance(s, (int, float)) and s >= 1.0


def stage_reg(d, correct):
    """The scheme's rule on the tool's detectors, with correctness from the registered score."""
    f = d["flags"]
    if correct:
        return "correct"
    if d["repl_correct"]:
        return "H"
    if f["A_cf_correct"]:
        return "A"
    if f["P_wrong_in_scope"]:
        return "P"
    if f["D_coverage_lt_1"] or f["D_keyword"]:
        return "D"
    return "unknown"


# ---------------------------------------------------------------- 2
def read_set(sd, run, task, keyword, with_stdout=False):
    read = set()
    for _, prompt, _ in sd.calls_of(run):
        read |= set(sd.lines_in(prompt, task)[0])
    if with_stdout:
        for b in run["blocks"]:
            read |= set(sd.lines_in(b.get("stdout") or "", task)[0])
    if keyword:
        read = set(range(len(task["lines"])))
    scope = task["in_scope"]
    match = [i for i in scope if len(task["lines"][i]["text"]) >= sd.MIN_TEXT]
    if all(i in read for i in match):
        read |= set(scope)
    return read


def d_counterfactual(sd, run, task, keyword, with_stdout=False):
    """'read_none' / 'read_wrong' / 'read_right' for the gold aggregation over the read in-scope lines."""
    read = read_set(sd, run, task, keyword, with_stdout)
    ins = [i for i in task["in_scope"] if i in read]
    if not ins:
        return "read_none"
    ans = sd.answer_of(task["rule"], [(task["lines"][i]["user"], task["lines"][i]["gold"]) for i in ins])
    return "read_right" if ans is not None and ans == task["gold"] else "read_wrong"


# ---------------------------------------------------------------- 3
def kind_of(task):
    k = task["rule"]["kind"]
    return "comparison" if k == "compare_two" else "count_one" if k == "count_one" else "other"


def level(d):
    ctx = len(d["lines_per_call"])
    if ctx and d["coverage"] >= 1:
        return "W3"
    if ctx:
        return "W2"
    return "W1" if d["flags"]["D_keyword"] else "W0"


def cov_group(c):
    return "0" if c <= 0 else "(0,0.5)" if c < 0.5 else "[0.5,1)" if c < 1 else "1"


def n_valid(task):
    r = task["rule"]
    k = r["kind"]
    if k == "compare_two":
        return 3
    if k == "count_one":
        return len(task["in_scope"]) + 1
    if k in ("argmax", "argmin"):
        return max(1, len(r["candidates"]))
    if k == "two_user":
        return max(1, len(r["scope"][1]))
    return max(1, len({task["lines"][i]["user"] for i in task["in_scope"]}))


def cell(items):
    """items: [(correct, task)] -> runs, correct, accuracy, uniform chance, majority-gold chance."""
    n = len(items)
    if not n:
        return {"runs": 0}
    ok = sum(c for c, _ in items)
    golds = collections.Counter(t["gold"] for _, t in items)
    return {"runs": n, "correct": ok, "acc": round(ok / n, 4),
            "chance_uniform": round(sum(1 / n_valid(t) for _, t in items) / n, 4),
            "chance_majority": round(max(golds.values()) / n, 4)}


# ---------------------------------------------------------------- 4
def no_subcall_cause(row, run):
    a, c, f = row.get("subcalls_attempted") or 0, row.get("subcalls_completed") or 0, row.get("subcalls_failed") or 0
    if a > 0 and c > 0:
        return "completed_not_in_trajectory"
    if a > 0 and f > 0:
        exc = [e for e in row.get("subcall_error_exceptions") or []] + [e for e in row.get("subcall_error_strings") or []]
        return "failed_timeout" if any("timeout" in str(e.get("exc_type") or "").lower() or "timed out" in str(e.get("text") or "").lower()
                                       for e in exc) else "failed_other"
    if a > 0:
        return "abandoned"
    if any(CALL_RE.search(b.get("code") or "") for b in run["blocks"]):
        return "written_not_attempted"
    return "never_written"


# ---------------------------------------------------------------- aggregation
def per_run(sd, row, task, run):
    d = sd.diagnose(run, task)
    correct = registered_correct(row)
    tool_correct = d["stage"] == "correct"
    st = stage_reg(d, correct)
    if tool_correct == correct and st != d["stage"]:
        raise Fail("stage_reg differs from stage_diagnosis where both correctness sources agree")
    kw = d["flags"]["D_keyword"]
    rec = {"correct": correct, "tool_correct": tool_correct, "stage": st, "flags": d["flags"], "kind": kind_of(task),
           "level": level(d), "cov": cov_group(d["coverage"]), "task": task, "status": row.get("status")}
    if not correct:
        rec["dcf"] = d_counterfactual(sd, run, task, kw)
        rec["dcf_stdout"] = d_counterfactual(sd, run, task, kw, with_stdout=True)
    if d["flags"]["S_none"]:
        rec["cause"] = no_subcall_cause(row, run)
        rec["blocked"] = row.get("subcalls_blocked") or 0
        rec["exc_types"] = sorted({str(e.get("exc_type")) for e in row.get("subcall_error_exceptions") or []})
    return rec


def summarize(recs):
    wrong = [r for r in recs if not r["correct"]]
    flags = sorted(recs[0]["flags"]) if recs else []
    out = {"runs": len(recs), "correct": len(recs) - len(wrong), "wrong": len(wrong),
           "tool_disagree": {"reg_correct_tool_wrong": sum(r["correct"] and not r["tool_correct"] for r in recs),
                             "reg_wrong_tool_correct": sum(not r["correct"] and r["tool_correct"] for r in recs)},
           "primary": {s: sum(r["stage"] == s for r in wrong) for s in STAGES},
           "flags_correct": {f: sum(r["flags"][f] for r in recs if r["correct"]) for f in flags},
           "flags_wrong": {f: sum(r["flags"][f] for r in wrong) for f in flags}}
    out["d_cf"] = {k: {c: sum(r["dcf"] == c for r in wrong if r["kind"] == k) for c in ("read_none", "read_wrong", "read_right")}
                   for k in KINDS}
    out["d_cf"]["all"] = {c: sum(r["dcf"] == c for r in wrong) for c in ("read_none", "read_wrong", "read_right")}
    out["d_cf_by_stage"] = {s: {c: sum(r["dcf"] == c for r in wrong if r["stage"] == s) for c in ("read_none", "read_wrong", "read_right")}
                            for s in STAGES}
    out["d_cf_with_stdout"] = {c: sum(r["dcf_stdout"] == c for r in wrong) for c in ("read_none", "read_wrong", "read_right")}
    out["levels"] = {k: {w: cell([(r["correct"], r["task"]) for r in recs if r["kind"] == k and r["level"] == w]) for w in LEVELS}
                     for k in KINDS}
    out["levels"]["all"] = {w: cell([(r["correct"], r["task"]) for r in recs if r["level"] == w]) for w in LEVELS}
    out["levels_keyword_in_W2_W3"] = sum(r["level"] in ("W2", "W3") and r["flags"]["D_keyword"] for r in recs)
    out["levels_W0_with_noncontext_subcalls"] = sum(r["level"] == "W0" and not r["flags"]["S_none"] for r in recs)
    out["coverage_groups"] = {k: {g: cell([(r["correct"], r["task"]) for r in recs if r["kind"] == k and r["cov"] == g]) for g in COV_GROUPS}
                              for k in KINDS}
    out["coverage_groups"]["all"] = {g: cell([(r["correct"], r["task"]) for r in recs if r["cov"] == g]) for g in COV_GROUPS}
    out["kinds"] = {k: cell([(r["correct"], r["task"]) for r in recs if r["kind"] == k]) for k in KINDS}
    out["other_subkinds"] = dict(collections.Counter(r["task"]["rule"]["kind"] for r in recs if r["kind"] == "other"))
    ns = [r for r in recs if r["flags"]["S_none"]]
    out["no_subcall"] = {"runs": len(ns), "causes": {c: sum(r["cause"] == c for r in ns) for c in CAUSES},
                         "blocked_runs": sum(r["blocked"] > 0 for r in ns),
                         "exception_types": dict(collections.Counter(t for r in ns for t in r["exc_types"])),
                         "run_status": dict(collections.Counter(str(r["status"]) for r in ns)),
                         "correct": sum(r["correct"] for r in ns)}
    return out


def run(a):
    sv = load_sv()
    sd = sv.load_sd()
    main_out = json.load(open(a.main))
    by_key, labels_of, questions, sra = sv.load_primary(sd, a)
    out, pooled = {"sets": {}}, []
    for key in sorted(by_key):
        recs = [per_run(sd, r, task, rn) for r, task, rn in by_key[key]]
        if len(recs) != main_out[key]["runs"]:
            raise Fail(f"{key}: run count differs from the stage-diagnosis output")
        out["sets"][key] = summarize(recs)
        pooled += recs
    out["pooled"] = summarize(pooled)
    text = json.dumps(out, indent=1, sort_keys=True)
    hits = sra.output_scan(text, set().union(*labels_of.values()), questions)
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--gen-run", required=True)
    ap.add_argument("--main", required=True)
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
