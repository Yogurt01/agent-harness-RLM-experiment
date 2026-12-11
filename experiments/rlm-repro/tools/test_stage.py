"""Tests of tools/stage_diagnosis.py on synthetic traces made at run time (made-up labels "alpha", "beta", "gamma" and
made-up lines; no real trace, shard or dataset text is read).
  T1  correct run (per-line sub-calls, FINAL_VAR) -> "correct"
  T2  H branch: the correct value printed in the REPL, final answer wrong -> H; flag H_answer_ne_code
  T3  A branch (per-line): correct sub-call labels, wrong sum in code -> A; flag A_code_ne_cf
  T4  A branch (counts) with numbers copied by hand into code -> A; flags A_hand_copied, A_code_ne_cf
  T5  P branch (per-line): a wrong in-scope label, prompts without the label list -> P; flags P_wrong_in_scope,
      S_no_label_list, S_per_line
  T6  P branch (counts): a chunk count differs from the chunk's gold counts -> P
  T7  D branch (coverage): sub-calls cover half of the lines -> D; flag D_coverage_lt_1
  T8  D branch (keyword): no sub-call, keyword labelling in code -> D; flags D_keyword, S_none
  T9  unknown: full coverage, replies not evaluable, no counterfactual -> "unknown"; flag P_not_evaluable
  T10 H-type flags: default_answer, truncated output, out of turns, repeated sub-call phase, plan as answer,
      FINAL misuse, FINAL_VAR misuse, exact repeats
  T11 detectors: label definitions present / absent; label list; keyword dict; hand-copy negatives; answer forms
  T12 user-scoped task (two_user): counterfactual from per-line labels; counts cannot aggregate a user scope
  T13 summarize: stage and flag counts
  T14 guard: RUN = False exits 3 and reads nothing
  T16 answer-dict submission (pinned library): content = variable -> code value; content typed as a literal while the
      REPL held the correct value -> H with H_answer_typed; content = a variable's name as a string -> H_answer_dict_misuse;
      ready without content -> H_answer_dict_misuse
  T15 real-data path on synthetic files: make_task (tools/subcall_repeat_analysis rules) on a made-up labelled window
      and load_run on a made-up trajectory file in the runner's format -> the same stage as the in-memory trace
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_stage.py
"""
import importlib.machinery, importlib.util, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("stage_diagnosis", os.path.join(HERE, "stage_diagnosis.py"))
sd = importlib.util.module_from_spec(importlib.util.spec_from_loader("stage_diagnosis", loader))
loader.exec_module(sd)
RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


L = ["alpha", "beta", "gamma"]
GOLD = ["alpha", "beta", "alpha", "gamma", "alpha", "beta", "beta", "alpha", "gamma", "alpha"]  # alpha 5
USERS = ["11", "22", "11", "22", "11", "22", "33", "22", "33", "11"]
TEXT = [f"synthetic line {i:02d} asks something" for i in range(10)]


def task(kind="count_one", cands=("alpha",), scope=("all",)):
    lines = [{"text": sd.norm_text(t), "user": u, "date": None, "gold": g} for t, u, g in zip(TEXT, USERS, GOLD)]
    by_text = {}
    for i, x in enumerate(lines):
        by_text.setdefault(x["text"], []).append(i)
    rule = {"kind": kind, "candidates": list(cands), "scope": scope}
    ins = [i for i, x in enumerate(lines) if scope[0] == "all" or x["user"] in scope[1]]
    gold = sd.answer_of(rule, [(lines[i]["user"], lines[i]["gold"]) for i in ins])
    return {"labels": L, "rule": rule, "lines": lines, "by_text": by_text, "in_scope": ins, "gold": gold}


LIST = "Classify the question into one of: alpha, beta, gamma."


def p_line(i, with_list=True):
    return (LIST + "\n" if with_list else "Classify this question.\n") + "Question: " + TEXT[i]


def p_chunk(idx, with_list=True):
    return (LIST if with_list else "Classify each.") + "\n" + "\n".join(f"{k + 1}. {TEXT[i]}" for k, i in enumerate(idx))


def block(code="", stdout="", calls=(), loc=None):
    return {"code": code, "stdout": stdout, "locals": loc or {}, "calls": [{"prompt": p, "reply": r} for p, r in calls]}


def run(blocks, answer, responses=("```repl\ncode\n```",), ended_by="answer_ready", iterations=3, max_iterations=10, trunc=0):
    return {"answer": answer, "ended_by": ended_by, "iterations": iterations, "max_iterations": max_iterations,
            "iters_with_trunc": trunc, "responses": list(responses), "blocks": list(blocks)}


per_line_ok = [(p_line(i), GOLD[i]) for i in range(10)]
T = task()

# T1
r1 = run([block("labels = [llm_query(p) for p in ps]\nanswer = labels.count('alpha')", "", per_line_ok, {"answer": 5})],
         "5", responses=("```repl\n...\n```", "FINAL_VAR(answer)"))
d1 = sd.diagnose(r1, T)
check("T1 correct run -> correct; coverage 1; 10 sub-calls; per-line accuracy 10/10",
      d1["stage"] == "correct" and d1["coverage"] == 1 and d1["n_calls"] == 10 and d1["label_eval"] == (10, 10)
      and not d1["flags"]["H_final_var_misuse"] and d1["flags"]["A_cf_correct"])

# T2
r2 = run([block("print(sum(x == 'alpha' for x in labels))", "5", per_line_ok)], "7", responses=("x", "FINAL(7)"))
d2 = sd.diagnose(r2, T)
check("T2 correct value in the REPL, answer wrong -> H; H_answer_ne_code", d2["stage"] == "H" and d2["flags"]["H_answer_ne_code"])

# T3
r3 = run([block("print(len(labels))", "10", per_line_ok)], "10", responses=("x", "FINAL(10)"))
d3 = sd.diagnose(r3, T)
check("T3 correct sub-call labels, wrong aggregation in code -> A; A_code_ne_cf", d3["stage"] == "A" and d3["flags"]["A_code_ne_cf"]
      and not d3["flags"]["P_wrong_in_scope"])

# T4
c4 = [(p_chunk([0, 1, 2, 3, 4]), "alpha: 3\nbeta: 1\ngamma: 1"), (p_chunk([5, 6, 7, 8, 9]), "alpha: 2\nbeta: 2\ngamma: 1")]
r4 = run([block("rs = llm_query_batched(chunks)", "", c4), block("print(3 + 2 + 2)", "7")], "7", responses=("x", "y", "FINAL(7)"))
d4 = sd.diagnose(r4, T)
check("T4 count chunks right, numbers copied by hand, wrong sum -> A; A_hand_copied; chunks exact 2/2",
      d4["stage"] == "A" and d4["flags"]["A_hand_copied"] and d4["flags"]["A_code_ne_cf"] and d4["chunk_eval"] == (2, 2))

# T5
bad = [(p_line(i, False), ("beta" if i == 0 else GOLD[i])) for i in range(10)]
r5 = run([block("print(labels.count('alpha'))", "4", bad)], "4", responses=("x", "FINAL(4)"))
d5 = sd.diagnose(r5, T)
check("T5 a wrong in-scope label -> P; P_wrong_in_scope, S_no_label_list, S_per_line; accuracy 9/10",
      d5["stage"] == "P" and d5["flags"]["P_wrong_in_scope"] and d5["flags"]["S_no_label_list"] and d5["flags"]["S_per_line"]
      and d5["label_eval"] == (10, 9))

# T6
c6 = [(p_chunk([0, 1, 2, 3, 4]), "alpha: 2\nbeta: 2\ngamma: 1"), (p_chunk([5, 6, 7, 8, 9]), "alpha: 2\nbeta: 2\ngamma: 1")]
r6 = run([block("rs = llm_query_batched(chunks)\nprint(total)", "4", c6)], "4", responses=("x", "FINAL(4)"))
d6 = sd.diagnose(r6, T)
check("T6 a wrong chunk count -> P; chunks exact 1/2", d6["stage"] == "P" and d6["chunk_eval"] == (2, 1))

# T7
half = [(p_line(i), GOLD[i]) for i in range(5)]
r7 = run([block("print(labels.count('alpha'))", "3", half)], "3", responses=("x", "FINAL(3)"))
d7 = sd.diagnose(r7, T)
check("T7 coverage 0.5 with right labels -> D; D_coverage_lt_1; no counterfactual",
      d7["stage"] == "D" and d7["flags"]["D_coverage_lt_1"] and d7["coverage"] == 0.5 and not d7["cf"])

# T8
kw = "n = 0\nfor q in lines:\n    if 'what' in q.lower():\n        lab = 'alpha'\n        n += 1\nprint(n)"
r8 = run([block(kw, "2")], "2", responses=("x", "FINAL(2)"))
d8 = sd.diagnose(r8, T)
check("T8 no sub-call, keyword labelling -> D; D_keyword, S_none; coverage 0",
      d8["stage"] == "D" and d8["flags"]["D_keyword"] and d8["flags"]["S_none"] and d8["coverage"] == 0)

# T9
free = [(p_chunk(list(range(10))), "These look like a mix of topics; hard to say.")]
r9 = run([block("print(r)", "hard to say", free)], "I could not determine it", responses=("x", "FINAL(I could not determine it)"))
d9 = sd.diagnose(r9, T)
check("T9 full coverage, reply not evaluable, no counterfactual -> unknown; P_not_evaluable",
      d9["stage"] == "unknown" and d9["flags"]["P_not_evaluable"] and d9["coverage"] == 1 and not d9["cf"])

# T10
dup = per_line_ok + [per_line_ok[0]]
r10a = run([block("a", "", dup), block("b", "x" * sd.TRUNC, per_line_ok)], "```repl\nfor x in context: llm_query(x)\n```",
           responses=("x",), ended_by="default_answer", iterations=10, max_iterations=10)
f10a = sd.diagnose(r10a, T)["flags"]
r10b = run([block("answer = 5", "5", loc={"answer": 5})], "answer", responses=("x", "FINAL(answer)"))
f10b = sd.diagnose(r10b, T)["flags"]
r10c = run([block("answer = 5", "5", loc={"answer": 5})], "5", responses=("x", "FINAL_VAR(5)"))
f10c = sd.diagnose(r10c, T)["flags"]
r10d = run([block("a", "", per_line_ok)], "Step 1: label each line.\nStep 2: count.\nStep 3: answer.", responses=("x",))
f10d = sd.diagnose(r10d, T)["flags"]
check("T10 H flags: default_answer, truncated, out of turns, repeated phase, plan as answer, exact repeats; FINAL misuse; "
      "FINAL_VAR misuse; numbered plan as answer",
      f10a["H_default_answer"] and f10a["H_truncated"] and f10a["H_out_of_turns"] and f10a["H_repeat_phase"]
      and f10a["H_plan_as_answer"] and f10a["S_repeats"] and f10b["H_final_misuse"] and not f10b["H_final_var_misuse"]
      and f10c["H_final_var_misuse"] and f10d["H_plan_as_answer"] and not f10d["H_repeat_phase"])

# T11
defs = "Labels:\n- alpha: questions that ask about one thing\n- beta: questions that ask about another thing\nQuestion: x"
check("T11 detectors: definitions found / not found; label list; keyword dict; hand-copy negatives; answer forms",
      sd.has_definitions(defs, L) and not sd.has_definitions(LIST, L) and sd.has_label_list(LIST, L)
      and not sd.has_label_list("alpha or beta", L)
      and sd.keyword_labelling("kw = {'alpha': ['what', 'which'], 'beta': ['who', 'whom']}", L)
      and not sd.keyword_labelling("labels = [llm_query(p) for p in ps]\nprint(labels.count('alpha'))", L)
      and not sd.keyword_labelling("this is not python (", L)
      and not sd.hand_copied("for i in range(20):\n    print(x[3])", {20, 3}) and not sd.hand_copied("print(3 + 9)", {3})
      and sd.norm_answer("Answer: alpha is more common than beta", {"kind": "compare_two", "candidates": L[:2]}) == "more common than"
      and sd.norm_answer("The answer is Gamma.", {"kind": "argmax", "candidates": L}) == "gamma"
      and sd.norm_answer("User 22", {"kind": "two_user", "candidates": ["alpha"]}) == "22"
      and sd.norm_answer("none", {"kind": "count_one", "candidates": ["alpha"]}) is None)

# T12
TU = task("two_user", ("alpha",), ("users", ("11", "22")))
r12 = run([block("print(best)", "33", per_line_ok)], "User 33", responses=("x", "FINAL(User 33)"))
d12 = sd.diagnose(r12, TU)
c12 = [(p_chunk(list(range(10))), "alpha: 5\nbeta: 3\ngamma: 2")]
d12b = sd.diagnose(run([block("print(1)", "1", c12)], "User 33"), TU)
check("T12 user scope: counterfactual from per-line labels -> A (gold user 11); counts cannot aggregate a user scope",
      TU["gold"] == "11" and d12["stage"] == "A" and d12["cf"] and not d12b["cf"])

# T13
s = sd.summarize([d1, d2, d3, d4, d5, d6, d7, d8, d9])
check("T13 summarize: 9 runs, 1 correct; primary H 1, A 2, P 2, D 2, unknown 1",
      s["runs"] == 9 and s["correct"] == 1 and s["primary"] == {"H": 1, "A": 2, "P": 2, "D": 2, "unknown": 1}
      and s["flags_wrong"]["D_coverage_lt_1"] == 2)

# T14
with tempfile.TemporaryDirectory() as tmp:
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "stage_diagnosis.py"), "--shards", os.path.join(tmp, "x"),
                        "--gen-run", os.path.join(tmp, "y"), "--out", os.path.join(tmp, "o.json")], capture_output=True, text=True)
    check("T14 guard: RUN = False exits 3 and reads nothing",
          sd.RUN is False and r.returncode == 3 and "NOT APPROVED" in r.stderr and not os.path.exists(os.path.join(tmp, "o.json")))

# T15
import json
sra_l = importlib.machinery.SourceFileLoader("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
sra = importlib.util.module_from_spec(importlib.util.spec_from_loader("subcall_repeat_analysis", sra_l))
sra_l.exec_module(sra)
window = "\n".join(f"Date: Jan {i + 1:02d}, 2020 || User: {u} || Instance: {t} || Label: {g}" for i, (t, u, g) in enumerate(zip(TEXT, USERS, GOLD)))
row = {"question": "In the above data, how many data points should be classified as label 'alpha'?",
       "task": "TASK_TYPE.NUMERIC_ONE_CLASS", "answer_type": "ANSWER_TYPE.NUMERIC", "answer": "[5]",
       "context_window_text_with_labels": window}
tk = sd.make_task(row, L, sra)
with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, "run_x"))
    recs = [{"type": "metadata", "max_iterations": 10},
            {"type": "iteration", "iteration": 1, "response": "```repl\n...\n```",
             "code_blocks": [{"code": "print(len(labels))", "result": {"stdout": "10", "stderr": "", "locals": {},
                              "rlm_calls": [{"prompt": p_, "response": r_} for p_, r_ in per_line_ok], "final_answer": None}}]},
            {"type": "iteration", "iteration": 2, "response": "FINAL(10)", "code_blocks": [], "final_answer": "10"}]
    with open(os.path.join(tmp, "run_x", "rlm_x.jsonl"), "w") as f:
        for x in recs:
            f.write(json.dumps(x) + "\n")
    rr = sd.load_run({"run_id": "run_x", "response": "10", "ended_by": "answer_ready", "iterations": 2, "iters_with_trunc": 0}, tmp)
    none = sd.load_run({"run_id": "missing"}, tmp)
d15 = sd.diagnose(rr, tk)
check("T15 make_task + load_run on synthetic files: count_one, 10 in-scope lines, gold 5; stage A as T3; missing trajectory -> None",
      tk["rule"]["kind"] == "count_one" and len(tk["in_scope"]) == 10 and tk["gold"] == "5" and rr["max_iterations"] == 10
      and len(rr["blocks"]) == 1 and d15["stage"] == "A" and d15["coverage"] == 1 and none is None)

# T16
r16a = run([block("total = labels.count('alpha')\nanswer['content'] = total\nanswer['ready'] = True", "", per_line_ok, {"total": 5})], "5")
d16a = sd.diagnose(r16a, T)
r16b = run([block("print(total)", "5", per_line_ok, {"total": 5}), block("answer['content'] = '7'\nanswer['ready'] = True")], "7")
d16b = sd.diagnose(r16b, T)
r16c = run([block("total = 5", "", per_line_ok, {"total": 5}), block("answer['content'] = 'total'\nanswer['ready'] = True")], "total")
d16c = sd.diagnose(r16c, T)
r16d = run([block("answer['ready'] = True", "", per_line_ok)], "")
d16d = sd.diagnose(r16d, T)
check("T16 answer dict: variable -> correct, code value 5; typed literal over a correct REPL value -> H, H_answer_typed; "
      "variable name as string -> H_answer_dict_misuse; ready without content -> H_answer_dict_misuse",
      d16a["stage"] == "correct" and sd.code_value(r16a) == "5" and not d16a["flags"]["H_answer_typed"]
      and d16b["stage"] == "H" and d16b["flags"]["H_answer_typed"] and not d16b["flags"]["H_answer_dict_misuse"]
      and d16c["flags"]["H_answer_dict_misuse"] and d16d["flags"]["H_answer_dict_misuse"]
      and sd.answer_assignments("answer['content'] = f(x)") == [("expr", None)] and sd.answer_assignments("nonsense (") == [])

print(f"{sum(RES)}/{len(RES)} PASS")
sys.exit(0 if all(RES) else 1)
