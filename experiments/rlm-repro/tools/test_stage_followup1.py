"""Tests of tools/stage_followup1.py on synthetic traces made at run time (made-up labels "alpha", "beta", "gamma" and
made-up lines; no real trace, shard or dataset text is read).
  F1  correctness from the registered score; stage by the rule: a run the tool calls wrong but scored 1.0 -> correct;
      a run the tool calls correct but scored 0 -> H (correct value in the REPL)
  F2  D counterfactual, count: half the lines read, gold count on them differs from the full count -> read_wrong
      (no scaling); all lines read -> read_right; nothing read -> read_none
  F3  D counterfactual, comparison on the read lines can be right while coverage < 1; keyword labelling reads all lines
  F4  read set: short in-scope lines count as read only when every matchable in-scope line is read; stdout variant
  F5  workflow levels W0-W3 and coverage groups
  F6  chance: uniform (1/3 comparison, 1/(N+1) count) and majority gold share
  F7  causes of "no completed sub-call": completed not in trajectory, failed timeout / other, abandoned, written not
      attempted, never written
  F8  summarize: counts, disagreement counts, primary, D counterfactual table, levels, causes
  F9  pin: load_sv refuses a changed copy of tools/stage_validation.py
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_stage_followup1.py
"""
import importlib.machinery, importlib.util, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("stage_followup1", os.path.join(HERE, "stage_followup1.py"))
fu = importlib.util.module_from_spec(importlib.util.spec_from_loader("stage_followup1", loader))
loader.exec_module(fu)
sv = fu.load_sv()
sd = sv.load_sd()
RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


L = ["alpha", "beta", "gamma"]
GOLD = ["alpha", "beta", "alpha", "gamma", "alpha", "beta", "beta", "alpha", "gamma", "alpha"]  # alpha 5, beta 3
USERS = ["11", "22", "11", "22", "11", "22", "33", "22", "33", "11"]
TEXT = [f"synthetic line {i:02d} asks something" for i in range(10)]
LIST = "Classify the question into one of: alpha, beta, gamma."


def task(kind="count_one", cands=("alpha",), text=TEXT):
    lines = [{"text": sd.norm_text(t), "user": u, "date": None, "gold": g} for t, u, g in zip(text, USERS, GOLD)]
    by_text = {}
    for i, x in enumerate(lines):
        by_text.setdefault(x["text"], []).append(i)
    rule = {"kind": kind, "candidates": list(cands), "scope": ("all",)}
    g = sd.answer_of(rule, [(x["user"], x["gold"]) for x in lines])
    return {"labels": L, "rule": rule, "lines": lines, "by_text": by_text, "in_scope": list(range(10)), "gold": g}


def block(code="", stdout="", calls=(), loc=None):
    return {"code": code, "stdout": stdout, "locals": loc or {}, "calls": [{"prompt": p, "reply": r} for p, r in calls]}


def run(blocks, answer):
    return {"answer": answer, "ended_by": "answer_ready", "iterations": 3, "max_iterations": 12, "iters_with_trunc": 0,
            "responses": ["x"], "blocks": list(blocks)}


def p_line(i):
    return LIST + "\nQuestion: " + TEXT[i]


T = task()
N_ALPHA = GOLD.count("alpha")
ok_calls = [(p_line(i), GOLD[i]) for i in range(10)]
row = lambda s, **k: {"score": s, "subcalls_attempted": 0, "subcalls_completed": 0, "subcalls_failed": 0, **k}

# F1
wrong_tool = run([block("print(x)", str(N_ALPHA + 1), ok_calls)], str(N_ALPHA + 1))
r1 = fu.per_run(sd, row(1.0), T, wrong_tool)
right_tool = run([block("print(x)", str(N_ALPHA), ok_calls)], str(N_ALPHA))
r1b = fu.per_run(sd, row(0.0), T, right_tool)
check("F1 registered score decides: scored 1.0 -> correct; scored 0 with the right value in the REPL -> H",
      r1["correct"] and r1["stage"] == "correct" and not r1["tool_correct"] and not r1b["correct"] and r1b["stage"] == "H")

# F2
half = run([block("print(3)", "3", [(p_line(i), GOLD[i]) for i in range(5)])], "3")
full = run([block("print(len(labels))", "10", ok_calls)], "10")
none = run([block("print(1)", "1")], "1")
check("F2 count on half the lines -> read_wrong (no scaling); all lines -> read_right; none -> read_none",
      fu.d_counterfactual(sd, half, T, False) == "read_wrong" and fu.d_counterfactual(sd, full, T, False) == "read_right"
      and fu.d_counterfactual(sd, none, T, False) == "read_none")

# F3
TC = task("compare_two", ("alpha", "beta"))
part = run([block("", "", [(p_line(i), GOLD[i]) for i in (0, 2, 4, 1)])], "x")
check("F3 comparison on 4 read lines (alpha 3 > beta 1) equals the full answer -> read_right; keyword reads all",
      fu.d_counterfactual(sd, part, TC, False) == "read_right" and fu.read_set(sd, none, T, True) == set(range(10)))

# F4
short = list(TEXT)
short[9] = "tiny"
TS = task(text=short)
nine = run([block("", "", [(p_line(i), GOLD[i]) for i in range(9)])], "x")
eight = run([block("", "", [(p_line(i), GOLD[i]) for i in range(8)])], "x")
shown = run([block("print(lines)", TEXT[8] + "\n" + TEXT[7], [(p_line(i), GOLD[i]) for i in range(7)])], "x")
check("F4 short line read only when all matchable lines are read; stdout variant adds shown lines",
      fu.read_set(sd, nine, TS, False) == set(range(10)) and fu.read_set(sd, eight, TS, False) == set(range(8))
      and fu.read_set(sd, shown, T, False) == set(range(7)) and fu.read_set(sd, shown, T, False, True) == set(range(9)))

# F5
kw = run([block('KW = {"alpha": ["a b"], "beta": ["c d"]}\nprint(1)', "1")], "1")
lv = [fu.level(sd.diagnose(x, T)) for x in (none, kw, half, full)]
check("F5 levels W0 / W1 / W2 / W3; coverage groups", lv == ["W0", "W1", "W2", "W3"]
      and [fu.cov_group(c) for c in (0, 0.2, 0.5, 0.99, 1.0)] == ["0", "(0,0.5)", "[0.5,1)", "[0.5,1)", "1"])

# F6
c = fu.cell([(True, TC), (False, TC), (False, T)])
check("F6 chance: uniform mean of 1/3, 1/3, 1/11; majority gold share 2/3; accuracy 1/3",
      c["runs"] == 3 and c["correct"] == 1 and c["chance_uniform"] == round((1 / 3 + 1 / 3 + 1 / 11) / 3, 4)
      and c["chance_majority"] == round(2 / 3, 4) and c["acc"] == round(1 / 3, 4))

# F7
nc = run([block("print(1)", "1")], "1")
wr = run([block("r = llm_query_batched(ps)", "")], "1")
causes = [fu.no_subcall_cause(row(0, subcalls_attempted=2, subcalls_completed=2), nc),
          fu.no_subcall_cause(row(0, subcalls_attempted=2, subcalls_failed=2,
                                  subcall_error_exceptions=[{"exc_type": "ReadTimeout", "text": "x", "count": 2}]), nc),
          fu.no_subcall_cause(row(0, subcalls_attempted=1, subcalls_failed=1,
                                  subcall_error_exceptions=[{"exc_type": "BadRequestError", "text": "x", "count": 1}]), nc),
          fu.no_subcall_cause(row(0, subcalls_attempted=3), nc),
          fu.no_subcall_cause(row(0), wr), fu.no_subcall_cause(row(0), nc)]
check("F7 causes in order", causes == list(fu.CAUSES))

# F8
recs = [fu.per_run(sd, row(1.0), T, right_tool),
        fu.per_run(sd, row(0.0), T, half), fu.per_run(sd, row(0.0), T, none), fu.per_run(sd, row(0.0), T, kw)]
s = fu.summarize(recs)
check("F8 summarize: 4 runs, 1 correct; D counterfactual read_wrong 1 / read_none 1 / read_right 1 (keyword); "
      "levels; no-sub-call causes never_written 2",
      s["runs"] == 4 and s["correct"] == 1 and s["d_cf"]["all"] == {"read_none": 1, "read_wrong": 1, "read_right": 1}
      and s["levels"]["all"]["W3"]["runs"] == 1 and s["levels"]["all"]["W2"]["runs"] == 1
      and s["no_subcall"]["runs"] == 2 and s["no_subcall"]["causes"]["never_written"] == 2 and sum(s["primary"].values()) == 3)

# F9
tmp = tempfile.mkdtemp()
try:
    p = os.path.join(tmp, "sv.py")
    open(p, "w").write(open(os.path.join(HERE, "stage_validation.py")).read() + "\n# changed\n")
    try:
        fu.load_sv(p)
        refused = False
    except fu.Fail:
        refused = True
    check("F9 pin: a changed copy of stage_validation.py is refused", refused)
finally:
    shutil.rmtree(tmp)

print(f"{sum(RES)}/{len(RES)} PASS")
sys.exit(0 if all(RES) else 1)
