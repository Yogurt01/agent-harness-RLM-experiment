"""Tests of tools/decomposition_analysis.py on synthetic fixtures (made-up labels "alpha", "beta", "gamma", made-up
questions in our own wording, made-up users and dates, a synthetic parquet shard; no dataset text, no model text).

D1 label_mentions: full labels, unique first words, word bounds (underscore), no overlap, order.
D2 call_kind and reply_type at the boundaries (q = 0, 1, 2, 0.9 nq; q / 2 mentions).
D3 item_lines: enumerations, bullets, quotes, data lines with the instance marker, short questions, lines with two
   long questions; align: equal counts, a line with two labels, a count mismatch.
D4 count_pairs: bare integer with one label named outside the item lines, two labels named (none), per-line pairs,
   enumeration numbers ignored, first pair per label.
D5 strategy for every class (iv_a, iv_b, i, ii_lines, ii_counts on a tie, iii, combined); add_label.
D6 errors_only_differs on a count rule (wrong relevant label changes the answer; a wrong label outside the counted
   label does not).
D7 within_task on hand-computed runs.
D8 end to end on synthetic sources S1-S4 (full run): strategy table, aligned accuracy, count errors, errors-only,
   within-task pairs, the S1-S4 cross-check, the sensitivity line, output written once.
D9 refusals (exit 2, nothing written): existing --out, a pinned module that differs, a recorded number not
   reproduced, a label name in the output (self-check-only vocabulary scan).
D10 (added 2026-11-27 with the self-check fix) S3 has enforced-limit text also on a chunk and a no-context sub-call:
   the self-check compares only single-question sub-calls with gold (recorded 1), so the run passes; the chunk's
   limit reply is counted as such and excluded from the reply types.

Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_decomposition_analysis.py
"""
import contextlib, copy, importlib.util, io, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m = load("decomposition_analysis", os.path.join(HERE, "decomposition_analysis.py"))
sra = load("sra", os.path.join(HERE, "subcall_repeat_analysis.py"))
LABS = ["alpha", "beta", "gamma"]
QS = ["Where did the imaginary parade start this year?", "Which invented river flows past the paper town?",
      "How tall is the pretend tower near the square?", "Who painted the fictional mural on the old wall?",
      "When does the made-up ferry leave the small harbour?", "Why did the sketched kite drift over the meadow?"]
GOLD = ["alpha", "beta", "alpha", "gamma", "alpha", "beta"]

# D1
check("D1 full labels in order", m.label_mentions("Beta then ALPHA, gamma.", LABS) == ["beta", "alpha", "gamma"])
check("D1 underscore is a bound, letters are not", m.label_mentions("alpha_count alphabet", LABS) == ["alpha"])
two = ["red fox", "red hen", "blue jay"]
check("D1 first word only when unique; no overlap",
      m.label_mentions("red; blue; red fox; blue jay", two) == ["blue jay", "red fox", "blue jay"])

# D2
check("D2 kinds", [m.call_kind(q, 10) for q in (0, 1, 2, 8, 9, 10)] ==
      ["no_context_question", "per_question", "per_chunk", "per_chunk", "whole_context", "whole_context"])
check("D2 reply type at q / 2", m.reply_type("alpha beta", 4, LABS) == "lines" and m.reply_type("alpha 3", 4, LABS) == "counts")

# D3
allq = set(QS) | {"Short one?"}


class T0:
    questions = sorted(QS)

    def hits(self, text):
        return sorted(i for i, q in enumerate(self.questions) if q in text)


T = T0()
prompt = "Label each line:\n1. " + QS[0] + "\n- '" + QS[1] + "',\nDate: Jan 01, 2020 || User: 1 || Instance: Short one?\n" \
         "(4) " + QS[2] + "\nTwo at once: " + QS[3] + " " + QS[4]
items, idx, multi = m.item_lines(prompt, T.hits, T.questions, allq)
check("D3 item lines (enumeration, bullet, quotes, data line, short question)",
      items == [QS[0], QS[1], "Short one?", QS[2]] and idx == {1, 2, 3, 4, 5} and multi == 1)
items2, _, multi2 = m.item_lines("x\n1. " + QS[0] + "\n2. " + QS[1], T.hits, T.questions, allq)
check("D3 align equal counts", m.align(items2, multi2, "alpha\nbeta", LABS) == [(QS[0], "alpha"), (QS[1], "beta")])
check("D3 align refuses two labels on a line", m.align(items2, multi2, "alpha or beta\nbeta", LABS) is None)
check("D3 align refuses a count mismatch", m.align(items2, multi2, "alpha\nbeta\ngamma", LABS) is None)
check("D3 align refuses a prompt line with two questions", m.align(items, 1, "alpha\nbeta\nalpha\nbeta", LABS) is None)

# D4
pl = ["Count the alpha items:", "1. " + QS[0], "2. " + QS[1]]
check("D4 bare integer with one label named", m.count_pairs(" 7. ", pl, {1, 2}, LABS) == [("alpha", 7)])
check("D4 bare integer with two labels named", m.count_pairs("7", ["Count alpha and beta", "1. x"], {1}, LABS) == [])
check("D4 per-line pairs, enumeration ignored, first per label",
      m.count_pairs("1. alpha: 3\n2. beta - 12\n3. alpha: 9\ngamma 1 or 2", pl, {1, 2}, LABS) == [("alpha", 3), ("beta", 12)])

# D5
C = lambda **k: {**{x: 0 for x in m.KINDS}, **k}
check("D5 strategies", [m.strategy(C(), []), m.strategy(C(no_context_question=2), []),
                        m.strategy(C(per_question=3, no_context_question=1), []),
                        m.strategy(C(per_chunk=3), ["lines", "lines", "counts"]), m.strategy(C(per_chunk=2), ["lines", "counts"]),
                        m.strategy(C(whole_context=1), []), m.strategy(C(per_question=1, whole_context=1), [])] ==
      ["iv_a_no_subcall", "iv_b_no_context_subcalls_only", "i_per_question", "ii_lines", "ii_counts",
       "iii_whole_context", "combined"])
pr = {}
m.add_label(pr, "q", None); m.add_label(pr, "q", "beta"); m.add_label(pr, "q", "gamma")
check("D5 add_label keeps the first parsable", pr == {"q": "beta"})

# D6
rule = {"kind": "count_one", "candidates": ["alpha"], "scope": ("all",), "reason": ""}
gl = [(None, "1", q, g) for q, g in zip(QS, GOLD)]
check("D6 relevant wrong label changes the answer", m.errors_only_differs(sra, rule, gl, {QS[0]: "beta"}, "3") == 1)
check("D6 wrong label outside the counted label does not", m.errors_only_differs(sra, rule, gl, {QS[1]: "gamma"}, "3") == 0)

# D7
n_t, n_c, pairs = m.within_task([("a", "iv", 1, 1.0), ("a", "iv", 0, 0.5), ("a", "i", 0, 0.0), ("b", "iv", 1, 1.0),
                                  ("c", "i", 1, 1.0), ("c", "ii", 1, 1.0)])
check("D7 within task", n_t == 3 and n_c == 2 and pairs["iv - i"] == {
    "tasks": 1, "fully_correct_diff_points": 50.0, "mean_score_diff_points": 75.0, "tasks_higher": 1, "tasks_lower": 0,
    "tasks_equal": 0} and pairs["i - ii"]["tasks_equal"] == 1 and "iv - ii" not in pairs)


# D8 synthetic sources
def ctx_text(labelled):
    return "Header line of the synthetic window\n" + "\n".join(
        f"Date: Jan 0{i + 1}, 2020 || User: {i % 2 + 1} || Instance: {q}" + (f" || Label: {g}" if labelled else "")
        for i, (q, g) in enumerate(zip(QS, GOLD)))


def build(tmp, s3_limit=False):
    import pyarrow as pa, pyarrow.parquet as pq
    os.makedirs(os.path.join(tmp, "data"))
    pq.write_table(pa.table({"id": [9001], "dataset": ["synthdata"], "context_window_text": [ctx_text(False)],
                             "context_window_text_with_labels": [ctx_text(True)],
                             "question": ["In the data above, how many data points should be classified as label 'alpha'?"],
                             "task": ["TASK_TYPE.NUMERIC_ONE_CLASS"], "answer_type": ["ANSWER_TYPE.NUMERIC"],
                             "answer": ["[3]"]}), os.path.join(tmp, "data", "syn.parquet"))
    pq_one = lambda q: f"Classify this question with one label: {q}"
    chunk_lines = "Label each line:\n1. " + QS[0] + "\n2. " + QS[1] + "\n3. " + QS[2]
    chunk_counts = "Count per label:\n- " + QS[3] + "\n- " + QS[4] + "\n- " + QS[5]
    whole = "Count the alpha items:\n" + ctx_text(False).split("\n", 1)[1]
    replies2 = ["alpha", "beta", "beta", "gamma", "alpha", "beta"]
    runs = {"1": ([], 1.0), "2": ([(pq_one(q), r) for q, r in zip(QS, replies2)], 0.0),
            "3": ([(chunk_lines, "alpha\nbeta\nalpha")], 1.0),
            "4": ([(chunk_counts, "alpha: 1"), (whole, "2"), ("Say hello", "hello")], 0.5)}

    def write(folder, variant):
        os.makedirs(os.path.join(tmp, folder, "trajectories"), exist_ok=True)
        with open(os.path.join(tmp, folder, "results.jsonl"), "w") as f:
            for seed, (calls, score) in runs.items():
                calls = list(calls)
                if variant == "S3" and seed == "2" and s3_limit:
                    calls[5] = (calls[5][0], sra.LIMIT_TEXT)
                if variant == "S3" and seed == "4" and s3_limit:  # D10: limit text on a chunk and a no-context sub-call
                    calls[0] = (calls[0][0], sra.LIMIT_TEXT)
                    calls[2] = (calls[2][0], sra.LIMIT_TEXT)
                rid = f"r{seed}"
                resp = "final " + seed + ("x" if variant == "S4" and seed == "4" else "")
                f.write(json.dumps({"task_id": "oolong_9001", "seed": int(seed), "depth": 1, "arm": "lib", "status": "ok",
                                    "run_id": rid, "score": score, "response": resp, "iterations": 2,
                                    "subcalls_attempted": len(calls), "subcalls_completed": len(calls),
                                    "model": "m", "trunc_limit": 20000, "depth1_patches": True, "kind": "oolong",
                                    "answer_type": "ANSWER_TYPE.NUMERIC", "context_chars": 100}) + "\n")
                d = os.path.join(tmp, folder, "trajectories", rid)
                os.makedirs(d)
                with open(os.path.join(d, "t.jsonl"), "w") as g:
                    g.write(json.dumps({"meta": 1}) + "\n")
                    g.write(json.dumps({"iteration": 1, "code_blocks": [{"code": "x", "result": {
                        "rlm_calls": [{"prompt": p, "response": r} for p, r in calls]}}]}) + "\n")
    write("outputs/stepA", "S1"); write("outputs/cb2/cb2", "S4"); write("outputs/s2", "S2"); write("outputs/s3", "S3")
    for fz in ("freeze_rlm-env.txt", "freeze_vllm-env.txt"):
        for d in ("outputs/stepA", "outputs/cb2"):
            open(os.path.join(tmp, d, fz), "w").write("pkg==1\n")
    for d in ("outputs/stepA", "outputs/cb2/cb2"):
        json.dump({"shard": "data/syn.parquet", "shard_sha256": "0", "revision": "r", "models": {"m": 1}},
                  open(os.path.join(tmp, d, "data_versions.json"), "w"))


def setup(tmp):
    m.DATA_ROOT = tmp
    m.SOURCES = {"S1": (["outputs/stepA/results.jsonl"], ["data/syn.parquet"], "synthetic one"),
                 "S4": (["outputs/cb2/cb2/results.jsonl"], ["data/syn.parquet"], "synthetic repeat"),
                 "S2": (["outputs/s2/results.jsonl"], ["data/syn.parquet"], "synthetic two"),
                 "S3": (["outputs/s3/results.jsonl"], ["data/syn.parquet"], "synthetic three")}
    m.load_shards = lambda pattern: {"data/syn.parquet": os.path.join(tmp, "data", "syn.parquet")}
    m.EXPECT_RUNS, m.EXPECT_TASKS = 4, 1
    m.RECORDED = {"S1_runs_by_kind": {"per_question": 1, "per_chunk": 2, "whole_context": 1, "no_context_question": 1},
                  "S1_prompts_by_kind": {"per_question": 6, "per_chunk": 2, "whole_context": 1, "no_context_question": 1},
                  "S4_subcalls_completed": 10, "S4_runs_with_completed_subcall": 3, "S4_runs_identical_to_S1": 3,
                  "single": {"S1": (6, 6, 5, 83.3), "S2": (6, 6, 5, 83.3), "S3": (6, 5, 4, 80.0)}, "limit_S3": 1,
                  "errors_only": {"S1": (1, 1), "S2": (1, 1), "S3": (1, 1)}}


def run_main(args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = m.main(args)
    return code, buf.getvalue()


ORIG = (m.DATA_ROOT, copy.deepcopy(m.SOURCES), m.load_shards, m.EXPECT_RUNS, m.EXPECT_TASKS, copy.deepcopy(m.RECORDED),
        dict(m.PINNED))
with tempfile.TemporaryDirectory() as tmp:
    build(tmp, s3_limit=True)
    setup(tmp)
    out = os.path.join(tmp, "out.txt")
    code, text = run_main(["--shards", "x", "--out", out])
    check("D8 full run exit 0 and output written", code == 0 and os.path.exists(out) and open(out).read() == text)
    rows = {l.split(" | ")[0]: l.split(" | ") for l in text.splitlines() if " | " in l}

    def cell(name, i):
        return json.loads(rows[name][i]) if rows[name][i].startswith("{") else rows[name][i]

    # S1 is the first table; rows of later sources overwrite the dict, but all sources are built the same except S3/S4
    s1 = text.split("## S1:")[1].split("## S4:")[0]
    r1 = {l.split(" | ")[0]: l.split(" | ") for l in s1.splitlines() if " | " in l}
    check("D8 strategy rows", [r1[k][1] for k in ("iv_a_no_subcall", "i_per_question", "ii_lines", "combined", "all runs")]
          == ["1", "1", "1", "1", "4"] and r1["iv_b_no_context_subcalls_only"][1] == "0")
    check("D8 fully correct and mean score", r1["all runs"][3:5] == ["50.0", "62.5"] and r1["combined"][3:5] == ["0.0", "50.0"])
    q1 = json.loads(r1["i_per_question"][7])
    check("D8 per-question accuracy", q1["with_gold"] == 6 and q1["accuracy_pct_among_parsable"] == 83.3)
    al = json.loads(r1["ii_lines"][8])
    check("D8 aligned line labels", al["per_chunk"] == {"lines_replies": 1, "aligned": 1, "items_with_gold": 3, "accuracy_pct": 100.0})
    ce = json.loads(r1["combined"][9])
    check("D8 count errors", ce["per_chunk"]["pairs"] == 1 and ce["per_chunk"]["exact_pct"] == 100.0
          and ce["whole_context"]["pairs"] == 1 and ce["whole_context"]["mean_signed_error"] == -1.0)
    eo_i, eo_ii = json.loads(r1["i_per_question"][10]), json.loads(r1["ii_lines"][10])
    check("D8 errors-only", eo_i == {"runs_with_line_labels_rule_resolved": 1, "answer_differs": 1,
                                     "fully_correct_when_differs": 0, "fully_correct_when_same": 0}
          and eo_ii["answer_differs"] == 0 and eo_ii["fully_correct_when_same"] == 1)
    check("D8 within task", "S1 within task: tasks 1, tasks whose seeds use >= 2 coarse strategies 1" in s1
          and '"iv - combined": ' not in s1 and 'iv - combined: {"tasks": 1, "fully_correct_diff_points": 100.0, '
                                                   '"mean_score_diff_points": 50.0' in s1)
    check("D8 question type line", "NUMERIC_ONE_CLASS (tasks 1) | iv: 1, 100.0, 100.0" in s1)
    check("D8 sensitivity line", "S1 sensitivity (short questions): no_context_question sub-calls 1, of which" in s1)
    s3 = text.split("## S3:")[1].split("## S1 vs S4")[0]
    r3 = {l.split(" | ")[0]: l.split(" | ") for l in s3.splitlines() if " | " in l}
    check("D8 S3 limit text excluded from the new accuracy", json.loads(r3["i_per_question"][7])["with_gold"] == 5)
    check("D10 limit text on chunk and no-context sub-calls: self-check passes on the single-question count",
          code == 0 and json.loads(r3["combined"][6]) == {"limit_text": 1, "whole_context:counts": 1}
          and json.loads(r3["combined"][5]) == {"no_context_question": 1, "per_chunk": 1, "whole_context": 1})
    check("D8 S1 vs S4", "identical runs 3 (same strategy and score: 3); differing runs 1: same coarse strategy 1" in text)
    check("D8 output has no label name or question", not any(w in text.lower() for w in LABS) and not any(q in text for q in QS))
    code2, text2 = run_main(["--shards", "x", "--out", out])
    check("D9 existing --out refused", code2 == 2 and "runs once" in text2)
    out2 = os.path.join(tmp, "out2.txt")
    m.RECORDED["errors_only"]["S2"] = (1, 0)
    code3, text3 = run_main(["--shards", "x", "--out", out2])
    check("D9 recorded number not reproduced", code3 == 2 and not os.path.exists(out2) and "errors-only" in text3)
    setup(tmp)
    m.SOURCES["S2"] = (m.SOURCES["S2"][0], m.SOURCES["S2"][1], "synthetic alpha")
    code4, text4 = run_main(["--shards", "x", "--self-check-only"])
    check("D9 label name in the output vocabulary", code4 == 2 and "label names" in text4)
    setup(tmp)
    m.PINNED = {**ORIG[6], "tools/strategy_analysis.py": "0" * 64}
    code5, text5 = run_main(["--shards", "x", "--out", out2])
    check("D9 pinned module differs", code5 == 2 and not os.path.exists(out2) and "pinned" in text5)
(m.DATA_ROOT, m.SOURCES, m.load_shards, m.EXPECT_RUNS, m.EXPECT_TASKS, m.RECORDED, m.PINNED) = ORIG

print("ALL PASS" if not FAILS else "FAILED: " + ", ".join(FAILS))
sys.exit(1 if FAILS else 0)
