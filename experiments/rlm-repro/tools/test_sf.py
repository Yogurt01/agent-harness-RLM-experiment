"""Tests of "sub-call formats" (DRAFT 2026-11-27): tools/sf_prepare.py, tools/sf_analysis.py, tools/sf_build.py and the
kernel template kernel_labelcheck/sf_src.py.

Synthetic parts (made-up labels "alpha", "bravo", "charlie", made-up questions; no dataset text):
  P1 template filling: each slot exactly once ({k} twice in R1), the question filled last, refusal of a missing slot;
     definitions must cover the label set.
  P2 R1 batches: fixed by sha256, sizes, every unit once; request counts, key formats, kernel order; deterministic
     spec bytes; units record refuses units that differ from the pilot's record.
  A1 parse_r1: numbered formats, bold and bracketed numbers, a missing item, a repeated number (first kept), an
     unreadable item, numbers outside 1..n ignored.
  A2 p_yes, argmax_label ties; answer_from_counts equals subcall_repeat_analysis.answer_of on one-hot labels.
  A3 r2_answer: one-hot vectors equal the label path for count_one, compare_two and argmax; independent counts for
     compare_two (a line counted for both labels, or for none); asked lines without a vector keep the run's label.
  A4 r2_answer_level fixed / broken on a synthetic task; gate; signed count error.
  A5 (added at registration) the descriptive measures: R1-keyed numbered lines returned and numbers missing; R2
     recall, false-positive rate and mean p per label; recall and FPR gaps of a label pair; tied maxima.
  B1 builder: helpers and parse_label inserted, spec embedded, constants and metadata checked; refusals.
  K1 kernel against a mock server: R2 rows score "yes" and "no" as whole replies; the scoring sanity check fails on a
     server that does not prefer the right answer; R1 rows carry the batch; with a failed sanity check R2 is not sent
     and R3 and R1 still run; a passed deadline skips requests.
End to end (real units from the local shards, synthetic session rows in a temporary folder that is deleted):
  E1 every arm answering gold: gates pass, each arm fixes 32 of 32 and breaks 0, GO for all three; the descriptive
     lines (R1-keyed counts 0; R2 recall 100% and FPR 0% for every label, pair gaps 0, no tie, no multi-label unit).
  E2 R3 replies unreadable: R3's gate fails, R3 incomplete (p = 1, STOP); R1 and R2 decided as before.
  E3 refusals: an existing --out; a row with a key outside the spec.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_sf.py
"""
import hashlib, http.server, importlib.machinery, importlib.util, json, math, os, shutil, sys, tempfile, threading
from collections import Counter
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SHARDS = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
bld = load("sf_build", os.path.join(HERE, "sf_build.py"))
lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
A, B, C = "alpha", "bravo", "charlie"
LABELS = [A, B, C]
results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")


def fails(f, exc):
    try:
        f()
    except exc:
        return True
    return False


TJ = {"definitions": {A: "first kind.", B: "second kind.", C: "third kind."},
      "r3_template": "Pick one:\n{definitions}\nQ: {item}\nName only.",
      "r2_template": "Kinds: {labels}.\nQ: {item}\nIs it \"{label}\"? yes or no.",
      "r1_template": "Label the {k} items ({labels}).\n{items}\nWrite {k} lines."}
units = {f"u{i:02d}": ("w1", f"made-up question number {i} {{label}} here?", A, "p", 1, A) for i in range(23)}

# P1
p3 = sfp.r3_prompt(TJ, LABELS, units["u00"][1])
check("P1 slots filled once, question last (a slot name inside the question stays text), definitions listed",
      "{label}" in p3 and p3.count("- alpha: first kind.") == 1 and "{definitions}" not in p3
      and sfp.r2_prompt(TJ, LABELS, "q?", B).endswith("Is it \"bravo\"? yes or no.")
      and sfp.r1_prompt(TJ, LABELS, ["x?", "y?"]).startswith("Label the 2 items (alpha, bravo, charlie).\n1. x?\n2. y?")
      and fails(lambda: sfp.r3_prompt({**TJ, "r3_template": "no slot {item}"}, LABELS, "q"), sfp.Fail)
      and fails(lambda: sfp.check_templates({**TJ, "definitions": {A: "x"}}, LABELS), sfp.Fail))

# P2
req, batches = sfp.requests(units, LABELS, TJ)
cnt = Counter(x["arm"] for x in req)
flat = [u for b in batches for u in b]
check("P2 batches by sha256 (sizes 10, 10, 3; every unit once); counts R2 = units x labels, R3 = units x 5, "
      "R1 = batches x 5; key formats; kernel order R2, R3, R1; deterministic spec bytes",
      [len(b) for b in batches] == [10, 10, 3] and sorted(flat) == sorted(units)
      and flat == sorted(units, key=lambda u: hashlib.sha256((sfp.R1_SALT + "\x1f" + u).encode()).hexdigest())
      and cnt == {"R2": 69, "R3": 115, "R1": 15}
      and req[0]["key"] == "R2|u00|0" and req[69]["key"] == "R3|u00|1" and req[-1]["key"] == "R1|b002|5"
      and [x["arm"] for x in req] == ["R2"] * 69 + ["R3"] * 115 + ["R1"] * 15
      and req[-1]["seed"] == 1005 and req[-1]["units"] == batches[2]
      and sfp.spec_bytes(req, LABELS, {"t": 1}) == sfp.spec_bytes(req, LABELS, {"t": 1})
      and fails(lambda: sfp.units_record(units, req, batches, "s", "t", {"units": [["other"]]}, {}), sfp.Fail))

# A1
pl = sa.parse_label
check("A1 parse_r1 formats, missing, repeated, unreadable and out-of-range items",
      an.parse_r1("1: alpha\n2. Bravo\n**3**: charlie\n(4) alpha\n5 - bravo", 5, LABELS, pl) == [A, B, C, A, B]
      and an.parse_r1("2: alpha\n2: bravo\n7: charlie\n1: maybe", 3, LABELS, pl) == [None, A, None]
      and an.parse_r1("alpha\nbravo", 2, LABELS, pl) == [None, None] and an.parse_r1(None, 2, LABELS, pl) == [None, None])

# A2
check("A2 p_yes softmax, argmax ties to the first label; counts as subcall_repeat_analysis.answer_of",
      abs(an.p_yes([math.log(0.75), math.log(0.25)]) - 0.75) < 1e-12 and an.p_yes([0.0, 0.0]) == 0.5
      and an.argmax_label([0.2, 0.9, 0.9], LABELS) == B
      and all(an.answer_from_counts({"kind": "count_one", "candidates": [A]}, Counter(labs)) ==
              sra.answer_of({"kind": "count_one", "candidates": [A], "scope": ("all",)}, [("1", l) for l in labs])
              for labs in ([A, A, B], [], [C]))
      and all(an.answer_from_counts({"kind": "compare_two", "candidates": [A, B]}, Counter(labs)) ==
              sra.answer_of({"kind": "compare_two", "candidates": [A, B], "scope": ("all",)}, [("1", l) for l in labs])
              for labs in ([A, A, B], [A, B], [B], [C])))

# A3
gl = [(None, "1", "q1", A), (None, "1", "q2", A), (None, "2", "q3", B), (None, "2", "q4", C)]
onehot = lambda lab: [1.0 if x == lab else 0.0 for x in LABELS]
r_c1 = {"kind": "count_one", "candidates": [A], "scope": ("all",)}
r_c2 = {"kind": "compare_two", "candidates": [A, B], "scope": ("all",)}
r_am = {"kind": "argmax", "candidates": [A, B, C], "scope": ("all",)}
pr = {"q1": B, "q2": A, "q3": None}
same = True
for rule in (r_c1, r_c2, r_am):
    new = {"q1": C, "q2": A, "q3": B}
    pq = {q: onehot(l) for q, l in new.items()}
    lines = [(u, new[q] if q in new else g) for _, u, q, g in gl]
    same = same and an.r2_answer(sra, rule, gl, pr, pq, LABELS) == sra.answer_of(rule, lines)
both = {"q1": [0.9, 0.8, 0.0], "q2": [0.1, 0.05, 0.2]}  # q1 counted for A and B, q2 for none (argmax: A, C)
single = {q: onehot(an.argmax_label(v, LABELS)) for q, v in both.items()}
check("A3 one-hot R2 vectors equal the label path (count_one, compare_two, argmax); compare_two counts A and B "
      "independently (q1 for both: A 1, B 1 + q3's gold = 2; with argmax labels A 1, B 1); asked lines without a "
      "vector keep the run's label (unparsable: gold), unasked lines keep gold",
      same and an.r2_answer(sra, r_c2, gl, pr, both, LABELS) == "less common than"
      and an.r2_answer(sra, r_c2, gl, pr, single, LABELS) == "same frequency as"
      and an.r2_answer(sra, r_c1, gl, pr, both, LABELS) == "1"
      and an.r2_answer(sra, r_c1, gl, {"q1": B}, {}, LABELS) == "1"
      and fails(lambda: an.r2_answer(sra, {"kind": "two_user", "candidates": [A], "scope": ("all",)}, gl, pr, {},
                                     LABELS), an.Fail))

# A4
tq = [("count_one", r_c1, gl, "2", [("t|1", {"q1": B}), ("t|2", {"q2": A}), ("t|3", {})], {"q1": "U1", "q2": "U2"})]
lv = an.r2_answer_level(sra, lca, tq, {"U1": onehot(A), "U2": onehot(B)}, LABELS)["count_one"]
g_ok = an.gate(10, 10, 8, 10)
g_low = an.gate(10, 10, 7, 10)
g_miss = an.gate(10, 9, 9, 9)
check("A4 R2 answer level (run 1 fixed, run 2 broken, a run without labels skipped); gate (complete and >= 80%); "
      "signed count error",
      lv == Counter({"runs": 2, "differ_before": 1, "fixed": 1, "broken": 1})
      and g_ok["passed"] == 1 and g_low["passed"] == 0 and g_miss["passed"] == 0
      and an.gate(5, 5, 0, 0, need_parse=False)["passed"] == 1
      and an.signed_count_error([[0], [0, 1], []], [0, 1, 2], 3) == [1, 0, -1])

# A5 descriptive measures added at registration
pv = {"u1": [0.9, 0.6, 0.1], "u2": [0.2, 0.7, 0.7], "u3": [0.4, 0.3, 0.2], "u4": [0.8, 0.1, 0.6]}
gd = {"u1": 0, "u2": 1, "u3": 0, "u4": 2}
rt = an.r2_rates(pv, gd, 3)
gaps = an.pair_gaps(rt, {(0, 1): 3})
check("A5 r1_detail (lines returned, numbers missing); R2 recall / FPR / mean p per label; pair gaps; tied maxima",
      an.r1_detail("1: a\n3: b\n3: c\n9: d\nnote", 3) == (4, 1) and an.r1_detail(None, 2) == (0, 2)
      and rt[0]["recall"] == 0.5 and rt[0]["fpr"] == 0.5 and rt[1]["recall"] == 1.0 and abs(rt[1]["fpr"] - 1 / 3) < 1e-12
      and abs(rt[0]["mean_p_gold_c"] - 0.65) < 1e-12 and abs(rt[2]["mean_p_gold_not_c"] - (0.1 + 0.7 + 0.2) / 3) < 1e-12
      and gaps == {"g0 vs g1": {"tasks": 3, "recall_gap_points": -50.0, "fpr_gap_points": 16.7}}
      and [an.tied_max(v) for v in pv.values()] == [0, 1, 0, 0])

tmp = tempfile.mkdtemp(prefix="test-sf-")
try:
    # B1
    spec = sfp.spec_bytes(req, LABELS, {"temperature": 0.7, "max_tokens": 64, "seed_note": 1})
    sp, upath = os.path.join(tmp, "spec.json"), os.path.join(tmp, "units.json")
    open(sp, "wb").write(spec)
    json.dump({"spec_sha256": hashlib.sha256(spec).hexdigest()}, open(upath, "w"))
    src = os.path.join(HERE, "..", "kernel_labelcheck", "sf_src.py")
    src_sha = hashlib.sha256(open(src, "rb").read()).hexdigest()
    built = bld.build(sp, upath, src, src_sha)
    bad_src = fails(lambda: bld.build(sp, upath, src, "0" * 64), bld.Fail)
    json.dump({"spec_sha256": "0" * 64}, open(os.path.join(tmp, "bad.json"), "w"))
    bad_spec = fails(lambda: bld.build(sp, os.path.join(tmp, "bad.json"), src, src_sha), bld.Fail)
    kp = os.path.join(tmp, "sf_vllm.py")
    open(kp, "w").write(built)
    os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
    k = load("sf_vllm", kp)
    sp_obj = k.load_spec()
    check("B1 builder: helpers and parse_label inserted, spec embedded, constants and metadata; refusals",
          bad_src and bad_spec and "def start_vllm" in built and "def parse_label" in built
          and sp_obj["labels"] == LABELS and sp_obj["r2_candidates"] == ["yes", "no"]
          and k.SESSIONS == {"1": ["4b"]} and k.BUDGET_S == {"1": 10800} and k.PHASE_END_S == {"r2": 3600}
          and k.K_CONCURRENCY == 2 and bld.METADATA["id"] == "bnnguynhu/rlm-subcall-formats"
          and bld.METADATA["is_private"] == "true" and k.parse_label("it is alpha.", LABELS) == A)

    # K1 mock server: char-level tokenizer; log-probability of token t = -0.1 * (t % 5 + 1)
    state = {"chat_reply": "1: alpha"}

    def render(messages, gen):
        return "".join(f"<{m['role']}>{m['content']}</{m['role']}>" for m in messages) + ("<assistant>" if gen else "")

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/tokenize":
                msgs = body["messages"]
                if msgs[-1]["role"] == "assistant":
                    s = render(msgs[:-1], True) + msgs[-1]["content"] + "</assistant>"
                else:
                    s = render(msgs, body["add_generation_prompt"])
                out = {"tokens": [ord(c) for c in s], "count": len(s)}
            elif self.path == "/v1/completions":
                out = {"choices": [{"index": i, "text": "x", "prompt_logprobs": [None] + [
                    {str(t): {"logprob": -0.1 * (t % 5 + 1), "rank": 1}} for t in ids[1:]]}
                    for i, ids in enumerate(body["prompt"])]}
            else:
                out = {"choices": [{"message": {"content": state["chat_reply"]}, "finish_reason": "stop"}],
                       "usage": {"completion_tokens": 3}}
            b = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        lp = lambda text: sum(-0.1 * (ord(c) % 5 + 1) for c in text)
        r2req = [x for x in sp_obj["requests"] if x["arm"] == "R2"][:3]
        o2 = Path(tmp) / "s.jsonl"
        d2 = k.run_requests("q4", r2req, {}, o2, 1e12, base, cands=["yes", "no"], workers=k.K_CONCURRENCY)
        rows2 = [json.loads(l) for l in open(o2)]
        want = [lp("yes</assistant>"), lp("no</assistant>")]
        try:
            k.scoring_sanity("q4", base, ["yes", "no"])
            san_failed = False
        except RuntimeError:
            san_failed = True
        r1req = [x for x in sp_obj["requests"] if x["arm"] == "R1"][:2]
        o1 = Path(tmp) / "r.jsonl"
        d1 = k.run_requests("q4", r1req, sp_obj["sampling"], o1, 1e12, base)
        rows1 = [json.loads(l) for l in open(o1)]
        skip = k.run_requests("q4", r1req, sp_obj["sampling"], Path(tmp) / "late.jsonl", 0, base)
        check("K1 R2 scores 'yes' and 'no' as whole replies (label and end-of-turn tokens); sanity fails on a server "
              "that prefers the same reply for both checks; R1 rows carry the batch, no unit; a passed deadline skips",
              d2["sent"] == 3 and d2["errors"] == 0 and all(r["arm"] == "R2" and "label_index" in r for r in rows2)
              and all(abs(a - b) < 1e-9 for r in rows2 for a, b in zip(r["scores"], want))
              and san_failed and d1["sent"] == 2 and all("batch" in r and "unit" not in r and r["reply"] == "1: alpha"
                                                          for r in rows1)
              and skip == {"sent": 0, "skipped_deadline": 2, "errors": 0})
        # phase_4b with a failed sanity check: R2 not sent, R3 and R1 sent (serve stubbed; requests go to the mock)
        k.serve = lambda mk, venv, tp, tm, env, start=0: ("proc", "q4", 0)
        k.PORT = srv.server_address[1]
        out = Path(tmp) / "phase"
        (out / "labelcheck").mkdir(parents=True)
        k.OUT = out
        env, held = {"phases": {}}, {}
        sub = [x for x in sp_obj["requests"] if x["arm"] in ("R2", "R3", "R1")]
        k.phase_4b(sp_obj, sub, Path(tmp), 2, k.Timings(Path(tmp) / "tm.json"), env, 0.0, 1e12, held)
        rows = [json.loads(l) for l in open(out / "labelcheck" / "replies.jsonl")]
        check("K2 phase_4b: failed scoring sanity -> R2 not sent, R3 and R1 sent in full, server handed to the caller",
              env["r2_sanity"]["passed"] == 0 and "R2" not in env["phases"]["4b"]
              and not (out / "labelcheck" / "sf_scores.jsonl").exists()
              and Counter(r["arm"] for r in rows) == Counter({"R3": cnt["R3"], "R1": cnt["R1"]})
              and held == {"proc": "proc", "served": "q4"})
    finally:
        srv.shutdown()

    # E: end to end with the real units and synthetic session rows
    if not __import__("glob").glob(SHARDS):
        check("E shards found for the end-to-end tests", False)
    else:
        inp, tj, tsha, rq, bt, b, prep = sfp.build_all(SHARDS)
        L, U = inp["labels"], inp["units"]
        units_path = os.path.join(tmp, "sf_units.json")
        json.dump({"spec_sha256": hashlib.sha256(b).hexdigest(), "templates_sha256": tsha}, open(units_path, "w"))

        def write_session(folder, r3_unreadable=False):
            d = Path(tmp) / folder
            d.mkdir()
            with open(d / "scores.jsonl", "w") as f:
                for x in rq:
                    if x["arm"] == "R2":
                        yes = L[x["label_index"]] == U[x["unit"]][2]
                        f.write(json.dumps({"key": x["key"], "arm": "R2", "unit": x["unit"],
                                            "label_index": x["label_index"], "scores": [-0.1, -3.0] if yes else [-3.0, -0.1],
                                            "error": None}) + "\n")
            with open(d / "replies.jsonl", "w") as f:
                for x in rq:
                    if x["arm"] == "R3":
                        rep = "unsure" if r3_unreadable else U[x["unit"]][2]
                        f.write(json.dumps({"key": x["key"], "arm": "R3", "reply": rep, "error": None}) + "\n")
                    elif x["arm"] == "R1":
                        rep = "\n".join(f"{i}: {U[u][2]}" for i, u in enumerate(x["units"], 1))
                        f.write(json.dumps({"key": x["key"], "arm": "R1", "reply": rep, "error": None}) + "\n")
            json.dump({"r2_sanity": {"passed": 1}}, open(d / "env.json", "w"))
            return d

        def analyse(d, out_name):
            args = ["--shards", SHARDS, "--units", units_path, "--scores", str(d / "scores.jsonl"), "--replies",
                    str(d / "replies.jsonl"), "--env", str(d / "env.json"), "--out", os.path.join(tmp, out_name)]
            import contextlib, io
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = an.main(args)
            return code, buf.getvalue()

        d1 = write_session("gold")
        code1, t1 = analyse(d1, "o1.txt")
        check("E1 every arm answering gold: gates pass; each arm fixes 32 and breaks 0; GO for R1-keyed, R2 and R3; "
              "output without label names",
              code1 == 0 and t1.count('"passed": 1') == 3
              and all(f"{n}: answer level fixed 32, broken 0, net 32 of 50 runs" in t1 for n in ("R1-keyed", "R2", "R3"))
              and all(f"{n}: DECISION GO" in t1 for n in ("R1-keyed", "R2", "R3"))
              and "replies whose numbered lines differ in number from the batch's questions 0" in t1
              and "of which not readable 0 (no line for the number 0)" in t1
              and t1.count('"recall_pct": 100.0, "fpr_pct": 0.0') == 6
              and '"recall_gap_points": 0.0, "fpr_gap_points": 0.0' in t1 and '"recall_gap_points": 1' not in t1
              and "R2 ties of argmax_c p_c (broken by the label order): units 0 of 747" in t1
              and "for >= 2 labels 0, for none (every p_c <= 0.5) 0" in t1
              and not any(l in t1.lower() for l in L))
        d2 = write_session("r3bad", r3_unreadable=True)
        code2, t2 = analyse(d2, "o2.txt")
        check("E2 R3 replies unreadable: R3 gate fails, p = 1, STOP (incomplete); R1-keyed and R2 still GO",
              code2 == 0 and "R3: exact binomial test p = 1.000000" in t2 and "R3: DECISION STOP (incomplete" in t2
              and "R1-keyed: DECISION GO" in t2 and "R2: DECISION GO" in t2)
        code3, _ = analyse(d1, "o1.txt")
        with open(d2 / "replies.jsonl", "a") as f:
            f.write(json.dumps({"key": "R3|nosuchunit|1", "arm": "R3", "reply": "x", "error": None}) + "\n")
        code4, _ = analyse(d2, "o4.txt")
        check("E3 refusals: existing --out; a row with a key outside the spec (exit 2, nothing written)",
              code3 == 2 and code4 == 2 and not os.path.exists(os.path.join(tmp, "o4.txt")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

bad = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
