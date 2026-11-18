"""Tests of tools/subcall_repeat_analysis.py on synthetic fixtures (made-up labels "alpha", "beta", "gamma", made-up
questions in our own wording, made-up users and dates; no dataset text, no model text).

R1 collapse: repeats of a (question, prompt, seed) collapse to the first; counts of collapsed calls and of groups with
   differing parsed labels.
R2 same_prompt: the prompt with the most seeds is chosen, ties by the smaller hash; one sample per seed.
R3 agreement and repeated errors on hand-computed cases.
R4 plurality (ties), vote of 3 (exact enumeration; drawn subsets when there are more than 200).
R5 scope rule for every kind (users, month, range, two users, label-independent, excluded) and find_labels order.
R6 answer_of and k_min for every kind; relevance; norm_answer.
R7 output scan catches a label name (whole word) and a question text; a bool word in an output is caught.
R8 main refuses an existing --out and a pinned module that differs (exit 2, nothing written).

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_subcall_repeat_analysis.py
"""
import contextlib, importlib.util, io, os, random, sys, tempfile
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


spec = importlib.util.spec_from_file_location("sra", os.path.join(HERE, "subcall_repeat_analysis.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
LABS = ["alpha", "beta", "gamma"]

# R1
calls = [("q1", "p1", "1", "alpha"), ("q1", "p1", "1", "alpha"), ("q1", "p1", "1", "beta"), ("q1", "p2", "1", "beta"),
         ("q1", "p1", "2", None), ("q2", "p3", "3", "gamma")]
s, col, diff = m.collapse(calls)
check("R1 samples per question", sorted(s["q1"]) == [("p1", "1", "alpha"), ("p1", "2", None), ("p2", "1", "beta")]
      and s["q2"] == [("p3", "3", "gamma")])
check("R1 collapsed calls and differing groups", col == 2 and diff == 1)

# R2
smp = [("pb", "1", "alpha"), ("pb", "2", "beta"), ("pa", "1", "alpha"), ("pa", "3", "alpha"), ("pc", "4", "gamma")]
check("R2 tie broken by the smaller hash", m.same_prompt(smp) == [("pa", "1", "alpha"), ("pa", "3", "alpha")])
smp2 = smp + [("pb", "4", "gamma")]
check("R2 most seeds wins", [x[1] for x in m.same_prompt(smp2)] == ["1", "2", "4"])
check("R2 empty", m.same_prompt([]) == [])

# R3
ag, allag = m.agreement(["alpha", "alpha", "beta"])
check("R3 agreement 1/3, not all agree", abs(ag - 1 / 3) < 1e-12 and not allag)
check("R3 all agree", m.agreement(["beta", "beta"]) == (1.0, True))
check("R3 repeated wrong label, one wrong label, majority wrong", m.repeated_errors(["beta", "beta", "alpha"], "alpha") == (True, True, True))
check("R3 two different wrong labels, not majority", m.repeated_errors(["beta", "gamma", "alpha", "alpha", "alpha"], "alpha") == (False, False, False))
check("R3 half wrong is not majority", m.repeated_errors(["beta", "alpha"], "alpha") == (False, True, False))

# R4
check("R4 plurality winner", m.plurality(["a", "b", "a"]) == ("label", "a"))
check("R4 plurality tie", m.plurality(["a", "b"]) == ("tie", ["a", "b"]))
rng = random.Random(1)
check("R4 vote of 3, all subsets of 4", abs(m.vote_of_3(["a", "a", "b", "b"], "a", rng) - 0.5) < 1e-12)
check("R4 vote of 3 with 3 samples", m.vote_of_3(["a", "b", "c"], "a", rng) == 0.0)
big = ["a"] * 10 + ["b"] * 2  # C(12, 3) = 220 > 200: drawn subsets
v = m.vote_of_3(big, "a", random.Random(m.VOTE3_SEED))
check("R4 drawn subsets deterministic and plausible", v == m.vote_of_3(big, "a", random.Random(m.VOTE3_SEED)) and 0.9 < v <= 1.0)

# R5 (our own wording; only the structural anchors the rule reads)
U = "ANSWER_TYPE.USER"
r = m.scope_rule("Within user IDs 11, 22 only: does alpha outnumber beta?", "TASK_TYPE.RELATIVE_FREQ", "ANSWER_TYPE.COMPARISON", LABS)
check("R5 users scope, compare_two, order", r["kind"] == "compare_two" and r["candidates"] == ["alpha", "beta"]
      and r["scope"] == ("users", ("11", "22")))
r = m.scope_rule("Rows that occur in March of any year: count gamma.", "TASK_TYPE.NUMERIC_ONE_CLASS", "ANSWER_TYPE.NUMERIC", LABS)
check("R5 month scope, count_one", r["kind"] == "count_one" and r["scope"] == ("month", 3) and r["candidates"] == ["gamma"])
r = m.scope_rule("Rows between Jan 05, 2020 and Feb 01, 2021, inclusive: rarest of alpha, beta?", "TASK_TYPE.LEAST_FREQ", "ANSWER_TYPE.LABEL", LABS)
check("R5 range scope, argmin", r["kind"] == "argmin" and r["scope"] == ("range", "2020-01-05", "2021-02-01"))
r = m.scope_rule("Most frequent of alpha, beta, gamma?", "TASK_TYPE.MOST_FREQ", "ANSWER_TYPE.LABEL", LABS)
check("R5 argmax over all", r["kind"] == "argmax" and r["scope"] == ("all",) and len(r["candidates"]) == 3)
r = m.scope_rule("Only option: alpha. Most frequent?", "TASK_TYPE.MOST_FREQ", "ANSWER_TYPE.LABEL", LABS)
check("R5 one listed option is label-independent", r["kind"] == "label_independent")
r = m.scope_rule("More alpha: User 7 or User 9?", "TASK_TYPE.RELATIVE_FREQ", U, LABS)
check("R5 two_user", r["kind"] == "two_user" and r["scope"] == ("users", ("7", "9")) and r["candidates"] == ["alpha"])
r = m.scope_rule("Which person has the most beta rows?", "TASK_TYPE.MOST_FREQ", U, LABS)
check("R5 most_user_label", r["kind"] == "most_user_label" and r["candidates"] == ["beta"])
r = m.scope_rule("Which person appears most?", "TASK_TYPE.MOST_FREQ", U, LABS)
check("R5 user answer without a label", r["kind"] == "label_independent")
check("R5 represented n times", m.scope_rule("Dates seen 3 times?", "TASK_TYPE.REPRESENTED_N_TIMES", "ANSWER_TYPE.NUMERIC", LABS)["kind"] == "label_independent")
check("R5 before/after excluded", m.scope_rule("alpha before 2020-01-01 vs after?", "TASK_TYPE.RELATIVE_FREQ", "ANSWER_TYPE.COMPARISON", LABS)["kind"] == "excluded")
check("R5 periods excluded", m.scope_rule("For how many periods is alpha above beta?", "TASK_TYPE.RELATIVE_FREQ", "ANSWER_TYPE.NUMERIC", LABS)["kind"] == "excluded")
check("R5 unresolved label excluded", m.scope_rule("Count something.", "TASK_TYPE.NUMERIC_ONE_CLASS", "ANSWER_TYPE.NUMERIC", LABS)["kind"] == "excluded")
check("R5 longest label first, no overlap", m.find_labels("x beta gamma y alpha", ["alpha", "beta gamma", "gamma"]) == ["beta gamma", "alpha"])
check("R5 whole words only", m.find_labels("alphabet", LABS) == [])
rr = {"scope": ("month", 3)}
check("R5 in_scope month", m.in_scope(rr, date(2020, 3, 9), "1") and not m.in_scope(rr, date(2020, 4, 9), "1") and not m.in_scope(rr, None, "1"))
rr = {"scope": ("range", "2020-01-05", "2020-01-31")}
check("R5 in_scope range inclusive", m.in_scope(rr, date(2020, 1, 5), "1") and m.in_scope(rr, date(2020, 1, 31), "1") and not m.in_scope(rr, date(2020, 2, 1), "1"))

# R6
lines = [("1", "alpha")] * 5 + [("2", "beta")] * 3 + [("2", "alpha")] + [("3", "gamma")]
cmp_ = {"kind": "compare_two", "candidates": ["alpha", "beta"], "scope": ("all",)}
check("R6 compare_two answer and k_min", m.answer_of(cmp_, lines) == "more common than" and m.k_min(cmp_, lines) == 2)
check("R6 compare_two same frequency", m.answer_of(cmp_, [("1", "alpha"), ("1", "beta")]) == "same frequency as"
      and m.k_min(cmp_, [("1", "alpha"), ("1", "beta")]) == 1)
c1 = {"kind": "count_one", "candidates": ["alpha"], "scope": ("all",)}
check("R6 count_one", m.answer_of(c1, lines) == "6" and m.k_min(c1, lines) == 1)
check("R6 count_one ignores unparsed lines", m.answer_of(c1, lines + [("4", None)]) == "6")
amx = {"kind": "argmax", "candidates": ["alpha", "beta", "gamma"], "scope": ("all",)}
check("R6 argmax and k_min", m.answer_of(amx, lines) == "alpha" and m.k_min(amx, lines) == 2)
amn = {"kind": "argmin", "candidates": ["alpha", "beta", "gamma"], "scope": ("all",)}
check("R6 argmin and k_min", m.answer_of(amn, lines) == "gamma" and m.k_min(amn, lines) == 1)
check("R6 argmax tie is None", m.answer_of(amx, [("1", "alpha"), ("1", "beta")]) is None)
tu = {"kind": "two_user", "candidates": ["alpha"], "scope": ("users", ("1", "2"))}
check("R6 two_user", m.answer_of(tu, lines) == "1" and m.k_min(tu, lines) == 4)
mu = {"kind": "most_user_label", "candidates": ["beta"], "scope": ("all",)}
check("R6 most_user_label", m.answer_of(mu, lines) == "2" and m.k_min(mu, lines) == 3)
check("R6 relevance", m.relevant(cmp_, "alpha", "gamma") and m.relevant(cmp_, "gamma", "beta") and not m.relevant(cmp_, "gamma", "gamma2"))
check("R6 norm_answer", m.norm_answer("['More common than']") == "more common than" and m.norm_answer("[12]") == "12"
      and m.norm_answer("plain") == "plain")

# R7
check("R7 output scan label", m.output_scan("result g0: 5 alpha", LABS, set()) == (1, 0))
check("R7 output scan not inside words", m.output_scan("alphabetical", LABS, set()) == (0, 0))
check("R7 output scan question", m.output_scan("x a made-up question text of some length y", LABS, {"a made-up question text of some length"}) == (0, 1))
check("R7 bool word caught when it is a label", m.output_scan("rules equal: True", ["true", "false"], set()) == (1, 0))

# R8
with tempfile.TemporaryDirectory() as d:
    outp = os.path.join(d, "out.txt")
    open(outp, "w").write("x")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = m.main(["--shards", os.path.join(d, "*.parquet"), "--out", outp])
    check("R8 existing --out refused", code == 2 and "runs once" in buf.getvalue() and open(outp).read() == "x")
    old = dict(m.PINNED)
    m.PINNED["tools/strategy_analysis.py"] = "0" * 64
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = m.main(["--shards", os.path.join(d, "*.parquet"), "--out", os.path.join(d, "new.txt")])
    m.PINNED.clear(); m.PINNED.update(old)
    check("R8 pinned module differs", code == 2 and "pinned module differs" in buf.getvalue() and not os.path.exists(os.path.join(d, "new.txt")))

# R9 end to end on a synthetic window, 5 tasks x 4 seeds, the same data as S1, S2 and S3 (hand-computed values below)
def e2e():
    import json
    import pyarrow as pa, pyarrow.parquet as pq
    d = tempfile.mkdtemp()
    qs = [f"synthetic placeholder item {i:02d} for testing only" for i in range(12)]
    gold = ["alpha"] * 7 + ["beta"] * 5
    users = ["11"] * 4 + ["22"] * 4 + ["33"] * 4
    dates = ["Jan 05, 2020"] * 4 + ["Feb 05, 2020"] * 4 + ["Mar 05, 2020"] * 4
    plain = "\n".join(["header"] * 4 + [f"Date: {dates[i]} || User: {users[i]} || Instance: {qs[i]}" for i in range(12)])
    lab = "\n".join(["header"] * 4 + [f"Date: {dates[i]} || User: {users[i]} || Instance: {qs[i]} || Label: {gold[i]}" for i in range(12)])
    tasks = [  # id, question, task, group, answer type, answer
        (101, "How many rows carry alpha?", "TASK_TYPE.NUMERIC_ONE_CLASS", "counting", "ANSWER_TYPE.NUMERIC", "[7]"),
        (102, "Is alpha more or less frequent than beta?", "TASK_TYPE.RELATIVE_FREQ", "counting", "ANSWER_TYPE.COMPARISON", "['more common than']"),
        (103, "Within user IDs 11 only: most frequent among alpha, beta?", "TASK_TYPE.MOST_FREQ", "user", "ANSWER_TYPE.LABEL", "['alpha']"),
        (104, "More alpha: User 11 or User 22?", "TASK_TYPE.RELATIVE_FREQ", "user", "ANSWER_TYPE.USER", "[11]"),
        (105, "Which person appears most?", "TASK_TYPE.MOST_FREQ", "user", "ANSWER_TYPE.USER", "[11]"),
    ]
    cols = {k: [] for k in ("id", "dataset", "context_window_id", "context_window_text", "context_window_text_with_labels",
                            "question", "task", "task_group", "answer_type", "answer")}
    for tid, q, t, g, at, ans in tasks:
        for k, v in zip(cols, (tid, "synthds", 7, plain, lab, q, t, g, at, ans)):
            cols[k].append(v)
    shard = os.path.join(d, "shard.parquet")
    pq.write_table(pa.table(cols), shard)
    rows = []
    for tid, *_ in tasks:
        for seed in (1, 2, 3, 4):
            rid = f"oolong_{tid}_d1_s{seed}"
            calls = []
            for i, q in enumerate(qs):
                reply = gold[i]
                if i == 7:
                    reply = "alpha"
                if i == 8 and seed == 1:
                    reply = "alpha"
                if i == 9 and seed == 2:
                    reply = "unsure"
                calls.append({"prompt": f"Classify: {q}", "response": f"The answer is {reply}."})
            calls.append({"prompt": f"Classify: {qs[0]}", "response": "alpha"})
            calls.append({"prompt": "two at once: " + qs[1] + " " + qs[2], "response": "alpha beta"})
            td = os.path.join(d, "src", "trajectories", rid)
            os.makedirs(td)
            with open(os.path.join(td, "t.jsonl"), "w") as f:
                f.write(json.dumps({"meta": 1}) + "\n")
                f.write(json.dumps({"iteration": 1, "code_blocks": [{"code": "x", "result": {"rlm_calls": calls}}]}) + "\n")
            rows.append({"run_id": rid, "task_id": f"oolong_{tid}", "seed": seed, "depth": 1, "arm": "lib", "status": "ok"})
            rows.append({"run_id": rid + "_P", "task_id": f"oolong_{tid}", "seed": seed, "depth": 0, "arm": "P", "status": "ok"})
    with open(os.path.join(d, "src", "results.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(x) for x in rows) + "\n")
    saved = {k: getattr(m, k) for k in ("DATA_ROOT", "EXPECT_RUNS", "EXPECT_TASKS", "SOURCES", "SHARDS", "RECORDED",
                                         "LIMIT_RECORDED_S3", "load_shards")}
    try:
        m.DATA_ROOT, m.EXPECT_RUNS, m.EXPECT_TASKS = d, 20, 5
        m.SOURCES = {S: (["src/results.jsonl"], "synthetic") for S in ("S1", "S2", "S3")}
        m.SHARDS = {S: ["data/x.parquet"] for S in ("S1", "S2", "S3")}
        m.RECORDED = {S: (260, 255, 230, 90.2) for S in ("S1", "S2", "S3")}
        m.LIMIT_RECORDED_S3 = 0
        m.load_shards = lambda pattern: {"data/x.parquet": shard}
        outp = os.path.join(d, "out.txt")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = m.main(["--shards", "unused", "--out", outp])
        text = buf.getvalue()
        check("R9 exit 0 and --out written", code == 0 and os.path.exists(outp) and open(outp).read().strip() == text.strip())
        check("R9 status sentence first", text.startswith(m.STATUS))
        check("R9 self-check line", "single-question sub-calls with gold 260, parsable 255 (98.1%), accuracy among parsable 90.2%" in text)
        check("R9 samples and collapsed", "sub-model calls used 260; samples 48; collapsed repeats 212; collapsed groups with differing parsed labels 0; questions 12" in text)
        check("R9 same-prompt subset counts", "S1: questions with one prompt under >= 2 seeds 12, >= 3 seeds 12" in text)
        m4 = ('"m2_questions_ge2_parsable": 12, "m2_mean_pairwise_agreement_pct": 95.8, "m2_all_agree_pct": 91.7, '
              '"m3_questions_with_error": 2, "m3_wrong_label_repeated_pct": 50.0, "m3_all_wrong_same_label_pct": 100.0, '
              '"m3_majority_wrong_pct": 50.0, "m4_questions_ge3_parsable": 12, "m4_single_answer_accuracy_pct": 89.6, '
              '"m4_plurality_correct": 11, "m4_plurality_wrong": 1, "m4_plurality_tie": 0, '
              '"m4_plurality_accuracy_ties_wrong_pct": 91.7, "m4_plurality_accuracy_ties_first_sample_pct": 91.7, '
              '"m4_vote_of_3_accuracy_pct": 91.7')
        check("R9 Q-a measures (same-prompt, >= 3 seeds)", ">= 3 seeds (measures 2-4): {\"questions\": 12, " + m4 in text)
        check("R9 limit sentences", text.count(m.QA_LIMIT) >= 4 and m.SP_NOTE in text)
        check("R9 rules and gold reproduced", 'S1 rules: {"argmax": 1, "compare_two": 1, "count_one": 1, "label_independent": 1, "two_user": 1}; gold reproduced 4 of 4' in text)
        check("R9 count_one relevance", "S1 count_one: tasks 1; runs with single-question sub-calls 4; errors 5: relevant 5 (100.0%), "
              "irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 4; runs with relevant errors >= k_min 4; "
              "runs whose errors-only answer differs from gold 4" in text)
        check("R9 compare_two unchanged", "S1 compare_two: tasks 1; runs with single-question sub-calls 4; errors 5: relevant 5 (100.0%), "
              "irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 4; runs with relevant errors >= k_min 4; "
              "runs whose errors-only answer differs from gold 0" in text)
        check("R9 argmax out of scope", "S1 argmax: tasks 1; runs with single-question sub-calls 4; errors 5: relevant 0 (0.0%), "
              "irrelevant out of scope 5" in text)
        check("R9 two_user tie after errors", "S1 two_user: tasks 1; runs with single-question sub-calls 4; errors 5: relevant 4 (80.0%), "
              "irrelevant out of scope 1, irrelevant label 0; runs with >= 1 relevant error 4; runs with relevant errors >= k_min 4; "
              "runs whose errors-only answer differs from gold 4" in text)
        check("R9 label-independent", "S1 label_independent: tasks whose answer no labelling error can change; wrong parsed labels on their windows' lines 5" in text)
        check("R9 implied sentence above every 5.5 table", text.count(m.IMPLIED) == 1 + 4 * 3 + 1)
        check("R9 implied results", "S1 count_one: runs 4; implied answer equals gold 0" in text and "S1 compare_two: runs 4; implied answer equals gold 4" in text
              and "S1 argmax: runs 4; implied answer equals gold 4" in text and "S1 two_user: runs 4; implied answer equals gold 0; tie 4" in text)
        check("R9 confusion calls", "S1 synthds (calls): g0: [160, 0, 0]; g1: [25, 70, 5]" in text)
        check("R9 confusion samples", "S1 synthds (samples): g0: [28, 0, 0]; g1: [5, 14, 1]" in text)
        check("R9 no label names in the output", m.output_scan(text, ["alpha", "beta"], set(qs)) == (0, 0))
        buf = io.StringIO()
        m.RECORDED = {S: (261, 255, 230, 90.2) for S in ("S1", "S2", "S3")}
        with contextlib.redirect_stdout(buf):
            code = m.main(["--shards", "unused", "--out", os.path.join(d, "out2.txt")])
        check("R9 recorded mismatch: exit 2, nothing written", code == 2 and not os.path.exists(os.path.join(d, "out2.txt")))
    finally:
        for k, v in saved.items():
            setattr(m, k, v)


e2e()
print(f"\n{len(FAILS)} failed" if FAILS else "\nALL PASSED")
sys.exit(1 if FAILS else 0)
