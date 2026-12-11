"""Tests of tools/stage_validation.py on synthetic traces made at run time (made-up labels "alpha", "beta", "gamma" and
made-up lines; no real trace, shard or dataset text is read).
  V1  oracle repair H: the code's value is right, the answer wrong -> H rescues (A too: cf right; P False: final step broken)
  V2  oracle repair A: right sub-call labels, wrong sum in code -> A rescues; H not; P needs a rerun
  V3  oracle repair P: one wrong sub-call label, the code counts its outputs correctly, answer = code -> P rescues
  V4  oracle repair P not evaluable: sub-calls cover half of the lines -> P needs a rerun; nothing rescues
  V5  part2: cross table, match rate, points
  V6  mutations M1-M5 on a correct run: each flags its detector, the original does not, the original is unchanged
  V7  mutations not applicable: a run without sub-calls -> M1 and M4 give None
  V8  part3 counts: tp / fn / fp / tn, precision, recall on synthetic items; part1 with / without arithmetic
  V9  pin: load_sd accepts the pinned file (also with RUN = True) and refuses a changed copy
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_stage_validation.py
"""
import importlib.machinery, importlib.util, io, os, random, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("stage_validation", os.path.join(HERE, "stage_validation.py"))
sv = importlib.util.module_from_spec(importlib.util.spec_from_loader("stage_validation", loader))
loader.exec_module(sv)
sd = sv.load_sd()
RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


L = ["alpha", "beta", "gamma"]
GOLD = ["alpha", "beta", "alpha", "gamma", "alpha", "beta", "beta", "alpha", "gamma", "alpha"]  # alpha 5
USERS = ["11", "22", "11", "22", "11", "22", "33", "22", "33", "11"]
TEXT = [f"synthetic line {i:02d} asks something" for i in range(10)]
LIST = "Classify the question into one of: alpha, beta, gamma."


def task():
    lines = [{"text": sd.norm_text(t), "user": u, "date": None, "gold": g} for t, u, g in zip(TEXT, USERS, GOLD)]
    by_text = {}
    for i, x in enumerate(lines):
        by_text.setdefault(x["text"], []).append(i)
    rule = {"kind": "count_one", "candidates": ["alpha"], "scope": ("all",)}
    return {"labels": L, "rule": rule, "lines": lines, "by_text": by_text, "in_scope": list(range(10)), "gold": str(GOLD.count("alpha"))}


def block(code="", stdout="", calls=(), loc=None):
    return {"code": code, "stdout": stdout, "locals": loc or {}, "calls": [{"prompt": p, "reply": r} for p, r in calls]}


def run(blocks, answer):
    return {"answer": answer, "ended_by": "answer_ready", "iterations": 3, "max_iterations": 12, "iters_with_trunc": 0,
            "responses": ["```repl\ncode\n```"], "blocks": list(blocks)}


def p_line(i):
    return LIST + "\nQuestion: " + TEXT[i]


T = task()
ok_calls = [(p_line(i), GOLD[i]) for i in range(10)]

# V1
d, v = sv.detail(sd, run([block("print(labels.count('alpha'))", "5", ok_calls)], "7"), T)
r = sv.repairs(v)
check("V1 H repair rescues; A too (cf right); P False (code = cf, final step broken); first repair H",
      d["stage"] == "H" and r["H"] is True and r["A"] is True and r["P"] is False and sv.first_repair(r) == "H")
# (cf = gold = code value, answer wrong: the P repair passes the gold answer through a broken final step -> False)

# V2
d2, v2 = sv.detail(sd, run([block("print(len(labels))", "10", ok_calls)], "10"), T)
r2 = sv.repairs(v2)
check("V2 A repair rescues; H not; P needs a rerun (code != cf)",
      d2["stage"] == "A" and r2 == {"H": False, "A": True, "P": "rerun"} and sv.first_repair(r2) == "A")

# V3
bad = [(p_line(i), ("beta" if i == 0 else GOLD[i])) for i in range(10)]
d3, v3 = sv.detail(sd, run([block("print(labels.count('alpha'))", "4", bad)], "4"), T)
r3 = sv.repairs(v3)
check("V3 P repair rescues (code = cf = 4, answer = code); H and A not",
      d3["stage"] == "P" and r3 == {"H": False, "A": False, "P": True} and sv.first_repair(r3) == "P")

# V4
half = [(p_line(i), GOLD[i]) for i in range(5)]
d4, v4 = sv.detail(sd, run([block("print(3)", "3", half)], "3"), T)
r4 = sv.repairs(v4)
check("V4 coverage 1/2 -> D; P needs a rerun; nothing rescues",
      d4["stage"] == "D" and r4 == {"H": False, "A": False, "P": "rerun"} and sv.first_repair(r4) == "P_rerun")

# V5
items = [(d, v, None), (d2, v2, None), (d3, v3, None), (d4, v4, None)]
p2 = sv.part2(items + [(sv.detail(sd, run([block("print(labels.count('alpha'))", "5", ok_calls)], "5"), T) + (None,))])
check("V5 part2: 5 runs, 4 wrong; rescued H 1 / A 2 / P 1; rerun 2; cross; match 3 of 3; points",
      p2["runs"] == 5 and p2["wrong"] == 4 and p2["rescued"] == {"H": 1, "A": 2, "P": 1} and p2["P_needs_rerun"] == 2
      and p2["cross"]["H"]["H"] == 1 and p2["cross"]["A"]["A"] == 1 and p2["cross"]["P"]["P"] == 1 and p2["cross"]["D"]["P_rerun"] == 1
      and p2["match"] == {"n": 3, "own_repair_rescues": 3, "first_repair_equals_stage": 3} and p2["points"]["A"] == 40.0)

# V6
good = run([block("labels = [llm_query(p) for p in ps]\nanswer['content'] = str(labels.count('alpha'))", "5", ok_calls),
            block("print(5)", "5")], "5")
before = repr(good)
dg = sd.diagnose(good, T)
rng = random.Random(1)
ok6 = dg["stage"] == "correct"
for kind, flag in sv.MUTATIONS.items():
    m = sv.mutate(sd, kind, good, T, rng)
    dm = sd.diagnose(m, T)
    ok6 = ok6 and m is not None and dm["flags"][flag] and not dg["flags"][flag]
    if kind == "typed_answer":
        ok6 = ok6 and dm["flags"]["H_answer_ne_code"] and dm["stage"] != "correct"
check("V6 M1-M5 each flag their detector on a correct run; the original does not; original unchanged",
      ok6 and repr(good) == before)

# V7
nocall = run([block("print(5)", "5")], "5")
check("V7 a run without sub-calls: M1 and M4 not applicable",
      sv.mutate(sd, "repeat_phase", nocall, T, rng) is None and sv.mutate(sd, "no_label_list", nocall, T, rng) is None)

# V8
sink = io.StringIO()
p3 = sv.part3(sd, [(dg, None, (good, T, "X")), (sd.diagnose(nocall, T), None, (nocall, T, "X")), (d2, v2, (None, T, "X"))],
              random.Random(2), sink)
w = sv.with_without([dg, d2, d3], "S_no_label_list")
check("V8 part3: wrong runs skipped; M1 applied 1 / n.a. 1, tp 1; plan tp 2 fp 0, precision 1, recall 1; 8 mutants; "
      "with/without arithmetic",
      p3["repeat_phase"]["applied"] == 1 and p3["repeat_phase"]["not_applicable"] == 1 and p3["repeat_phase"]["tp"] == 1
      and p3["plan_as_answer"]["tp"] == 2 and p3["plan_as_answer"]["fp"] == 0 and p3["plan_as_answer"]["precision"] == 1.0
      and p3["plan_as_answer"]["recall"] == 1.0 and len(sink.getvalue().splitlines()) == 8
      and w["with"] == 0 and w["without"] == 3 and w["without_correct"] == 1)

# V9
tmp = tempfile.mkdtemp()
try:
    src = os.path.join(HERE, "stage_diagnosis.py")
    t = open(src).read()
    p_true = os.path.join(tmp, "a.py")
    open(p_true, "w").write(t.replace("\nRUN = False\n", "\nRUN = True\n", 1))
    p_bad = os.path.join(tmp, "b.py")
    open(p_bad, "w").write(t.replace("MIN_TEXT = 8", "MIN_TEXT = 9", 1))
    ok_true = sv.load_sd(p_true).RUN is True
    try:
        sv.load_sd(p_bad)
        refused = False
    except sv.Fail:
        refused = True
    check("V9 pin: RUN = True accepted, a changed copy refused", ok_true and refused)
finally:
    shutil.rmtree(tmp)

print(f"{sum(RES)}/{len(RES)} PASS")
sys.exit(0 if all(RES) else 1)
