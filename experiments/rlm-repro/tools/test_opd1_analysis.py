"""Tests of tools/opd1_analysis.py on synthetic data made at run time (made-up labels "numex", "locax", "humax", made-up
lines and user IDs; no real trace, shard, question or gold file is read).
  O1  parse_pairs: order, duplicates, equal IDs, loose pattern
  O2  prf: F1, precision, recall; empty prediction or no overlap -> 0
  O3  build_pairs: a symmetric rule (query 1: both users have a numeric or location line) and an asymmetric rule
      (query 12: X has >= 2 numeric, Y has >= 1 location and >= 1 human), on made-up triples
  O4  date rule (query 4: every human line after the date)
  O5  diag_run on a synthetic run: per-line sub-calls on half the lines -> coverage 0.5, level W2, D counterfactual
      from the read lines, A counterfactual from the sub-call labels, label accuracy
  O6  pair forms of the H flags: plan text without pairs; code value with other pairs than the answer
  O7  pin: load_fu refuses a changed copy of tools/stage_followup1.py
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_opd1_analysis.py
"""
import importlib.machinery, importlib.util, os, shutil, sys, tempfile
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("opd1_analysis", os.path.join(HERE, "opd1_analysis.py"))
oa = importlib.util.module_from_spec(importlib.util.spec_from_loader("opd1_analysis", loader))
loader.exec_module(oa)
fu = oa.load_fu()
sd = fu.load_sv().load_sd()
RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


# O1
s = oa.parse_pairs("(5, 3)\n(3,5)\n( 7 , 9 )\n(4, 4)\n10, 11")
check("O1 parse: (3,5) once, (7,9); equal IDs dropped; loose adds (10,11)",
      s == {(3, 5), (7, 9)} and oa.parse_pairs("(5, 3) 10, 11", loose=True) == {(3, 5), (10, 11)})

# O2
f, p, r = oa.prf({(1, 2), (1, 3)}, {(1, 2), (2, 3), (3, 4), (1, 4)})
check("O2 prf: P 1/2, R 1/4, F1 1/3; empty or disjoint -> 0",
      abs(p - 0.5) < 1e-9 and abs(r - 0.25) < 1e-9 and abs(f - 1 / 3) < 1e-9
      and oa.prf(set(), {(1, 2)})[0] == 0 and oa.prf({(5, 6)}, {(1, 2)})[0] == 0)

# O3
d0 = date(2023, 2, 1)
trip = [("11", d0, "N"), ("22", d0, "L"), ("33", d0, "H"), ("44", d0, "N"), ("44", d0, "N"), ("55", d0, "L"), ("55", d0, "H")]
q1 = oa.build_pairs(1, trip)
q12 = oa.build_pairs(12, trip)
check("O3 query 1 pairs among users 11, 22, 44, 55; query 12: (44, 55) only",
      q1 == {(11, 22), (11, 44), (11, 55), (22, 44), (22, 55), (44, 55)} and q12 == {(44, 55)})

# O4
trip4 = [("11", date(2023, 1, 10), "H"), ("22", date(2023, 1, 2), "H"), ("33", date(2023, 3, 1), "L"),
         ("22", date(2023, 2, 2), "L")]
check("O4 query 4: user 22 has a human line before the date -> excluded; (11, 33) only",
      oa.build_pairs(4, trip4) == {(11, 33)})

# O5
L = ["numex", "locax", "humax"]
GOLD = ["numex", "locax", "numex", "humax", "locax", "numex", "humax", "locax"]
USERS = ["11", "22", "33", "44", "11", "22", "33", "44"]
TEXT = [f"synthetic line {i:02d} asks something" for i in range(8)]
lines_lab = [(d0, u, t, g) for u, t, g in zip(USERS, TEXT, GOLD)]
task = oa.make_task(sd, lines_lab)
LIST = "Classify the question into one of: numex, locax, humax."
calls = [{"prompt": LIST + "\nQuestion: " + TEXT[i], "reply": ("humax" if i == 0 else GOLD[i])} for i in range(4)]
run = {"answer": "(11, 22)", "ended_by": "answer_ready", "iterations": 3, "max_iterations": 12, "iters_with_trunc": 0,
       "responses": ["x"], "blocks": [{"code": "labs = [llm_query(p) for p in ps]", "stdout": "", "locals": {}, "calls": calls}]}
gold1 = oa.build_pairs(1, [(u, d0, oa.code_of(g)) for u, g in zip(USERS, GOLD)])
x = oa.diag_run(sd, fu, run, task, 1, gold1)
d_exp = oa.prf(oa.build_pairs(1, [(USERS[i], d0, oa.code_of(GOLD[i])) for i in range(4)]), gold1)[0]
a_exp = oa.prf(oa.build_pairs(1, [(USERS[i], d0, oa.code_of(calls[i]["reply"])) for i in range(4)]), gold1)[0]
check("O5 coverage 0.5, W2, read 4 lines, D and A counterfactual F1 as built by hand, label accuracy 3/4",
      x["coverage"] == 0.5 and x["level"] == "W2" and x["read_lines"] == 4 and abs(x["d_f1"] - d_exp) < 1e-9
      and abs(x["a_f1"] - a_exp) < 1e-9 and x["label_eval"] == (4, 3) and x["d_f1"] != x["a_f1"])

# O6
plan = dict(run, answer="First, split the context.\nThen label.\nThen pair.")
fl = oa.pairs_flags(sd, plan, sd.diagnose(plan, task))
other = dict(run, blocks=run["blocks"] + [{"code": "print(out)", "stdout": "(33, 44)", "locals": {}, "calls": []}])
fl2 = oa.pairs_flags(sd, other, sd.diagnose(other, task))
fl3 = oa.pairs_flags(sd, run, sd.diagnose(run, task))
check("O6 plan text -> H_plan_as_answer_pairs; code pairs differ -> H_answer_ne_code_pairs; a pair list is not a plan",
      fl["H_plan_as_answer_pairs"] and fl2["H_answer_ne_code_pairs"] and not fl3["H_plan_as_answer_pairs"]
      and not fl3["H_answer_ne_code_pairs"])

# O7
tmp = tempfile.mkdtemp()
try:
    p = os.path.join(tmp, "fu.py")
    open(p, "w").write(open(os.path.join(HERE, "stage_followup1.py")).read() + "\n# changed\n")
    try:
        oa.load_fu(p)
        refused = False
    except oa.Fail:
        refused = True
    check("O7 pin: a changed copy of stage_followup1.py is refused", refused)
finally:
    shutil.rmtree(tmp)

print(f"{sum(RES)}/{len(RES)} PASS")
sys.exit(0 if all(RES) else 1)
