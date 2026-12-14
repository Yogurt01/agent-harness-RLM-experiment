"""Tests of tools/cqd1_analysis.py on synthetic data made at run time (made-up contexts of random words, made-up
questions, answers and trajectories; no real trace, reply or LongBench file is read).
  A1  find_runs: a 300-character context slice in a prompt is found, a 150-character one is not; a repeated block is
      covered at both places; coverage = 300 / context length
  A2  shown output: a slice inside the first 20,000 characters of a block's output counts, one after the cut does not
  A3  whole-context scan: re.findall(p, context), context.splitlines(), "x" in context -> yes; context[:9].find, a
      search on another name -> no
  A4  levels W0-W3 from (context sub-calls, sub-call coverage, scan)
  A5  failed sub-calls by cause (returned text, exception fallback, HTTP 400 without the phrase, other) and their
      prompt characters (exact for llm_query, batch mean for batched)
  A6  H flags on synthetic runs: answer != code value, plan as answer, repeated phase, default answer, out of turns,
      truncated output, timeout
  A7  segment proxy: one covered run in the second of three segments -> 1/3
  A8  no sub-call written vs written but not attempted
  A9  end to end (3 tasks x 4 seeds in two folders, one row missing): primary, compensated and lenient accuracy as
      computed by hand; answer forms; by seed and difficulty; bootstrap interval reproducible and around the score;
      levels and flags counted; output holds no question or choice text
  A10 pins and guards: a changed copy of cqd1_score.py is refused; run() refuses a data file with another sha256; the
      output scan finds a planted question text
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_cqd1_analysis.py
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, random, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("cqd1_analysis", os.path.join(HERE, "cqd1_analysis.py"))
ca = importlib.util.module_from_spec(importlib.util.spec_from_loader("cqd1_analysis", loader))
loader.exec_module(ca)
MODS = ca.load_all()
fu, sd, sc = MODS
RES = []
rng = random.Random(7)
WORDS = ["alpha", "beta", "gamma", "delta", "omega", "sigma", "kappa", "theta", "lambda", "zeta", "def", "return",
         "self", "value", "index", "item", "node", "tree", "list", "map"]


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


def words(n):
    return " ".join(rng.choice(WORDS) + str(rng.randrange(1000)) for _ in range(n))


def ctx_of(n):
    s = ""
    while len(s) < n:
        s += words(12) + "\n"
    return s[:n]


JUNK = "#" * 40  # '#' never occurs in the synthetic contexts

# A1
ctx = ctx_of(5000)
text = JUNK + ctx[1000:1300] + JUNK + ctx[2000:2150] + JUNK
runs = ca.find_runs(ctx, [text])
cov = ca.mark(len(ctx), runs)
dup_block = ctx[600:850]
ctx2 = ctx[:3500] + dup_block + ctx[3750:]
runs2 = ca.find_runs(ctx2, [JUNK + dup_block + JUNK])
c2 = ca.mark(len(ctx2), runs2)
check("A1 300-char slice found, 150-char slice not; repeated block covered twice",
      cov.count(1) == 300 and all(cov[i] for i in range(1000, 1300)) and not any(cov[2000:2150])
      and all(c2[600:850]) and all(c2[3500:3750]) and c2.count(1) == 500)

# A2
blk_in = {"stdout": ctx[100:400] + JUNK * 600, "stderr": ""}
blk_out = {"stdout": JUNK * 600 + ctx[3000:3400], "stderr": ""}
r_in = ca.find_runs(ctx, [ca.shown_output(blk_in)])
r_out = ca.find_runs(ctx, [ca.shown_output(blk_out)])
check("A2 output slice before the 20,000-character cut counts, after it does not",
      ca.mark(len(ctx), r_in).count(1) == 300 and r_out == [])

# A3
yes = ["import re\nhits = re.findall(r'class \\w+', context)", "for l in context.splitlines():\n    pass",
       "print('needle' in context)", "n = context.count('def')"]
no = ["print(context[:9].find('x'))", "t = text.split('\\n')", "x = re.findall('a', other)", "print(len(context))"]
check("A3 whole-context scan detected on 4 forms, not on 4 others (sliced / other names / len)",
      all(ca.whole_scan(c) for c in yes) and not any(ca.whole_scan(c) for c in no)
      and ca.whole_scan("broken (\nre.search('a', context)"))

# A4
check("A4 levels: (0, 0, no) W0; (0, 0, scan) W1; (2, 0.5) W2; (3, 0.995) W3",
      ca.level(0, 0, False) == "W0" and ca.level(0, 0, True) == "W1" and ca.level(2, 0.5, True) == "W2"
      and ca.level(3, 0.995, False) == "W3")

# A5
row = {"subcall_records": [
    {"kind": "llm_query", "n": 1, "prompt_chars": 130000, "failed": 1, "completed": 0,
     "error_strings": [{"where": "returned", "text": "Error: maximum context length is 32768 tokens", "count": 1}]},
    {"kind": "llm_query_batched", "n": 4, "prompt_chars": 400000, "failed": 2, "completed": 2,
     "error_strings": [{"where": "returned", "text": "Error: Error code: 400 - truncated", "count": 2}],
     "error_exceptions": [{"where": "client.acompletion", "exc_type": "BadRequestError", "text": "max_model_len exceeded", "count": 2}]},
    {"kind": "llm_query", "n": 1, "prompt_chars": 900, "failed": 1, "completed": 0,
     "error_strings": [{"where": "returned", "text": "Error: Error code: 400 - bad request", "count": 1}]},
    {"kind": "llm_query", "n": 1, "prompt_chars": 800, "failed": 1, "completed": 0,
     "error_strings": [{"where": "returned", "text": "Error: LM query failed - timed out", "count": 1}]},
    {"kind": "llm_query", "n": 1, "prompt_chars": 50, "failed": 0, "completed": 1}]}
ex, mean = ca.failed_prompt_chars(row)
check("A5 causes: context_length 3 (text 1 + exception fallback 2), other_400 1, other 1; chars exact / batch mean",
      ca.error_causes(row) == {"context_length": 3, "other_400": 1, "other": 1}
      and sorted(ex) == [800, 900, 130000] and mean == [100000.0, 100000.0])


# synthetic trajectories
def call(prompt, reply="ok", tok=100):
    return {"prompt": prompt, "response": reply,
            "usage_summary": {"model_usage_summaries": {"m": {"total_calls": 1, "total_input_tokens": tok, "total_output_tokens": 3}}}}


def traj(iters, max_it=12):
    recs = [{"type": "metadata", "max_iterations": max_it}]
    for i, blocks in enumerate(iters):
        recs.append({"iteration": i + 1, "response": "thinking",
                     "code_blocks": [{"code": code, "result": {"stdout": out, "stderr": "", "locals": {}, "rlm_calls": calls}}
                                     for code, out, calls in blocks]})
    return recs


def write_run(folder, rid, row, recs):
    os.makedirs(os.path.join(folder, "codeqa_d1", "trajectories", rid), exist_ok=True)
    with open(os.path.join(folder, "codeqa_d1", "results.jsonl"), "a") as f:
        f.write(json.dumps(row) + "\n")
    if recs is not None:
        with open(os.path.join(folder, "codeqa_d1", "trajectories", rid, "rlm_x.jsonl"), "w") as f:
            for r in recs:
                f.write(json.dumps(r) + "\n")


def as_run(row, recs, tmp):
    write_run(tmp, row["run_id"], row, recs)
    return ca.load_traj(row, os.path.join(tmp, "codeqa_d1", "trajectories"))


def base_row(rid, resp, **k):
    r = {"run_id": rid, "status": "ok", "response": resp, "ended_by": "answer_ready", "iterations": 3,
         "iters_with_trunc": 0, "subcalls_attempted": 0, "subcalls_completed": 0, "subcalls_failed": 0,
         "subcall_records": [], "wall_secs": 10.0, "guard_stop": None}
    r.update(k)
    return r


tmp = tempfile.mkdtemp(prefix="cqd1test_")
try:
    # A6
    p1 = "Summarise:\n" + ctx[0:2500]
    runA = as_run(base_row("a1", "The correct answer is (C)", subcalls_attempted=2, subcalls_completed=2),
                  traj([[("r = llm_query(p)", "", [call(p1)])], [("r = llm_query(p)", "", [call(p1)])],
                        [("print(best)", "The correct answer is (B)", [])]]), tmp)
    dA = ca.diag_run(sd, fu, sc, base_row("a1", "The correct answer is (C)"), runA, ctx)
    runP = as_run(base_row("a2", "First read the files\n```repl\nx = 1\n```\nthen decide", ended_by="default_answer",
                           iterations=12, iters_with_trunc=1, status="timeout"),
                  traj([[("print(context[:100])", ctx[:100], [])]]), tmp)
    dP = ca.diag_run(sd, fu, sc, base_row("a2", runP["answer"], ended_by="default_answer", status="timeout"), runP, ctx)
    fa, fp = dA["flags"], dP["flags"]
    check("A6 flags: answer != code, repeated phase (run 1); plan, default, out of turns, truncated, timeout (run 2)",
          fa["H_answer_ne_code"] and fa["H_repeat_phase"] and not fa["H_plan_as_answer"] and not fa["H_timeout"]
          and fp["H_plan_as_answer"] and fp["H_default_answer"] and fp["H_out_of_turns"] and fp["H_truncated"]
          and fp["H_timeout"] and not fp["H_answer_ne_code"] and not fp["H_repeat_phase"]
          and dA["level"] == "W2" and abs(dA["cov_sub"] - 0.5) < 1e-9 and dA["ctx_calls"] == 2 and dP["level"] == "W0")

    # A7
    ctx3 = ctx_of(30000)
    runS = as_run(base_row("a3", "B", subcalls_attempted=1, subcalls_completed=1),
                  traj([[("y = llm_query(context[12000:12300])", "", [call(ctx3[12000:12300])])]]), tmp)
    dS = ca.diag_run(sd, fu, sc, base_row("a3", "B"), runS, ctx3)
    check("A7 segment proxy: 1 of 3 segments touched; half-covered 0", abs(dS["seg_any"] - 1 / 3) < 1e-9
          and dS["seg_half_any"] == 0 and abs(dS["cov_sub"] - 0.01) < 1e-9)

    # A8
    runN = as_run(base_row("a4", "A"), traj([[("print(len(context))", "30000", [])]]), tmp)
    dN = ca.diag_run(sd, fu, sc, base_row("a4", "A"), runN, ctx)
    runW = as_run(base_row("a5", "A"), traj([[("def f(x):\n    return llm_query(x)", "", [])]]), tmp)
    dW = ca.diag_run(sd, fu, sc, base_row("a5", "A"), runW, ctx)
    check("A8 never written (cause never_written) vs written but not attempted",
          dN["never_written"] and dN["cause"] == "never_written" and not dW["never_written"]
          and dW["cause"] == "written_not_attempted")

    # A9 end to end
    tasks, data = [], {}
    gold = ["A", "B", "C"]
    for i in range(3):
        tid = f"{i:024x}"
        c = ctx_of(6000)
        tasks.append({"id": tid, "context_sha256": hashlib.sha256(c.encode()).hexdigest(),
                      "difficulty": "easy" if i == 0 else "hard", "length": "short"})
        data[tid] = {"_id": tid, "context": c, "answer": gold[i], "question": f"Synthetic question number {i} about code?",
                     "choice_A": "first synthetic choice", "choice_B": "second synthetic choice",
                     "choice_C": "third synthetic choice", "choice_D": "fourth synthetic choice"}
    # responses: task 0 seeds 1-4: right(official), wrong(official), none, lenient-right
    # task 1: right x2, missing row (seed 3), right; task 2: wrong, none, right, right(lenient only "(C)")
    resp = {(0, 1): "The correct answer is (A)", (0, 2): "The correct answer is (B)", (0, 3): "I cannot tell",
            (0, 4): "Answer: A", (1, 1): "The correct answer is B", (1, 2): "The correct answer is (B)",
            (1, 4): "The correct answer is (B)", (2, 1): "The correct answer is (D)", (2, 2): "no idea",
            (2, 3): "The correct answer is (C)", (2, 4): "I pick (C)"}
    k1, k2 = os.path.join(tmp, "k1"), os.path.join(tmp, "k2")
    for (i, s), r in resp.items():
        tid = tasks[i]["id"]
        rid = f"codeqa_{tid}_d1_L20000_s{s}"
        c = data[tid]["context"]
        if (i, s) == (2, 3):  # a context sub-call over the whole context -> W3
            recs = traj([[("y = llm_query(context)", "", [call(c)])]])
            row = base_row(rid, r, subcalls_attempted=1, subcalls_completed=1)
        elif (i, s) == (0, 2):  # a whole-context scan -> W1
            recs = traj([[("import re\nprint(re.findall('def', context)[:3])", "['def']", [])]])
            row = base_row(rid, r)
        else:
            recs = traj([[("print(len(context))", "6000", [])]])
            row = base_row(rid, r)
        write_run(k1 if s in (1, 2) else k2, rid, row, recs)
    text = ca.analyse(tasks, data, [k1, k2], MODS)
    o = json.loads(text)
    # by hand: primary per task: t0 1/4, t1 3/4 (missing = 0), t2 1/4 -> mean 5/12
    # compensated: t0 (1 + 0 + .25 + .25)/4 = .375; t1 .75; t2 (0 + .25 + 1 + .25)/4 = .375 -> 1.5/3 = .5
    # lenient: t0 (1 + 0 + 0 + 1)/4 = .5; t1 .75; t2 (0 + 0 + 1 + 1)/4 = .5 -> 1.75/3
    acc = o["accuracy"]
    ci = acc["ci95_bootstrap_tasks"]
    text2 = ca.analyse(tasks, data, [k1, k2], MODS)
    check("A9 end to end: accuracies by hand, forms, missing row, seeds, difficulty, CI reproducible, levels",
          abs(acc["primary"] - 100 * 5 / 12) < 0.01 and abs(acc["compensated"] - 50.0) < 0.01
          and abs(acc["lenient"] - 100 * 1.75 / 3) < 0.01 and o["missing_or_error"] == 1 and o["executed"] == 11
          and o["answer_forms"] == {"official": 7, "none": 2, "lenient": 2})
    by_seed_ok = abs(o["by_seed"]["3"]["primary"] - 33.33) < 0.01 and abs(o["by_seed"]["1"]["primary"] - 66.67) < 0.01
    check("A9b by seed (s1 2/3, s3 1/3), difficulty (easy 25.0, hard 50.0), CI reproducible and around the score, "
          "levels W1 1 / W3 1 / W0 9, no question text",
          by_seed_ok and o["by_difficulty"]["easy"]["primary"] == 25.0 and o["by_difficulty"]["hard"]["primary"] == 50.0
          and text == text2 and ci[0] <= acc["primary"] <= ci[1] and 0 <= ci[0] and ci[1] <= 100
          and o["diagnosis"]["levels"]["W1"]["runs"] == 1 and o["diagnosis"]["levels"]["W3"]["runs"] == 1
          and o["diagnosis"]["levels"]["W0"]["runs"] == 9 and "Synthetic question" not in text
          and "synthetic choice" not in text and o["diagnosis"]["P"] == "not evaluable")

    # A10
    bad = os.path.join(tmp, "cqd1_score.py")
    shutil.copy(os.path.join(HERE, "cqd1_score.py"), bad)
    with open(bad, "a") as f:
        f.write("\n# changed\n")
    try:
        ca.load_mod("x", bad, ca.SCORE_SHA)
        refused = False
    except ca.Fail:
        refused = True
    dpath = os.path.join(tmp, "data.json")
    json.dump(list(data.values()), open(dpath, "w"))
    try:
        ca.run(argparse.Namespace(data=dpath, runs=[k1, k2], out="x"))
        refused2 = False
    except ca.Fail:
        refused2 = True
    hits, longs = ca.scan_output(json.dumps({"a": 1, "b": "Synthetic question number 1 about code?"}),
                                 ["Synthetic question number 1 about code?"])
    check("A10 changed cqd1_score.py refused; data.json with another sha256 refused; planted question found",
          refused and refused2 and hits == 1)
finally:
    shutil.rmtree(tmp)

print(f"{sum(RES)} of {len(RES)} PASS")
sys.exit(0 if all(RES) else 1)
