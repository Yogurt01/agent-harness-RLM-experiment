"""Tests of the label-check pilot tools on synthetic data (no dataset text, no model text). PROPOSED 2026-11-19.

T1  checked label: unique plurality wins; a tie for the top keeps the original; no parsable reply keeps the original;
    unparsable replies do not vote.
T2  gate: 48 of 50 matches passes, 47 fails; unparsable equal to unparsable counts as a match; a missing re-sent
    reply fails the gate even with 49 matches; a gate of another size fails.
T3  exact McNemar: b = 10, c = 0 gives 2/1024; b = c gives 1; b + c = 0 gives 1; symmetric in b and c; b = 15, c = 3
    gives the binomial value computed with fractions.
T4  Holm: step-down at 0.05/3, 0.05/2, 0.05; stops at the first non-rejection.
T5  label measures on 6 hand-built units: accuracies, fixes, breaks, rates, error overlap per reply, repeats of the
    original wrong label, ties and units without a parsable reply (all values by hand).
T6  answer level on a synthetic count_one task (rule functions of tools/subcall_repeat_analysis.py, unchanged):
    a run whose wrong label is corrected is fixed, a run whose correct label is replaced by a wrong one is broken, a
    unit without a unique plurality keeps the run's label, an empty run is skipped.
T7  decision: GO only with Holm rejection, fixes > breaks and net fixed runs >= 14 (13 is STOP); each single break
    gives STOP with its reason; an incomplete check (requests without a reply, or gate8b failed for C) is STOP.
T8  prepare: gate draws are fixed, of size 50 and differ between the models; a template needs {item} and {labels}
    once; the request list of a synthetic 60-unit input has the registered counts (gate4b 50, A 5 x 60, B 3 x 60,
    gate8b 50, C 5 x 60), unique keys, the original seed on gate requests and the new seeds elsewhere; the spec bytes
    are deterministic; the units record holds no prompt text.
T9  kernel build and request path: the template with the pinned runner's helpers compiles; the embedded spec decodes
    to the input bytes; a spec whose sha256 differs is refused (exit 4); the built kernel's run_requests sends every
    request to tools/mock_openai.py with temperature 0.7, top_p 0.8, top_k 20, max_tokens 1024, enable_thinking false
    and the request's seed, and writes one reply row per request.

T10 analyse, gate4b passes and gate8b fails: A and B are read (McNemar, answer level, decision); C is STOP as
    incomplete with p = 1 and no answer-level line; parse rates printed for every check; exit 0.
T11 analyse, gate4b fails (47 of 50): only the gate lines, no measure and no decision line, exit 3.
T12 analyse, both gates pass, a synthetic check that fixes 40 units and breaks 0 with net 14 runs at the answer
    level: GO; the same with net 13: STOP; the most-fixable count of the baseline is printed.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_label_check_analysis.py
"""
import base64, importlib.machinery, importlib.util, json, os, shutil, socket, subprocess, sys, tempfile, time, zlib
from fractions import Fraction as F
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def main():
    m = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    prep = load("labelcheck_prepare", os.path.join(HERE, "labelcheck_prepare.py"))
    bld = load("labelcheck_build", os.path.join(HERE, "labelcheck_build.py"))

    # T1
    c = m.checked_label
    check("T1 checked label: plurality, tie keeps original, none keeps original, None does not vote",
          c("x", ["y", "y", "z", None, None]) == ("y", "plurality") and c("x", ["y", "y", "z", "z", "w"]) == ("x", "tie")
          and c("x", [None, None]) == ("x", "none") and c(None, [None, "z"]) == ("z", "plurality")
          and c("x", []) == ("x", "none"))

    # T2
    ids = [f"u{i:02d}" for i in range(50)]
    orig = {u: ("a" if i % 7 else None) for i, u in enumerate(ids)}
    regen48 = {u: (orig[u] if i >= 2 else "b") for i, u in enumerate(ids)}
    regen47 = {u: (orig[u] if i >= 3 else "b") for i, u in enumerate(ids)}
    regen_missing = {u: orig[u] for u in ids[1:]}
    g48, g47, gm = m.gate(orig, regen48), m.gate(orig, regen47), m.gate(orig, regen_missing)
    g_small = m.gate({u: orig[u] for u in ids[:49]}, {u: orig[u] for u in ids[:49]})
    check("T2 gate: 48/50 passes, 47 fails, None == None matches, missing reply fails, wrong size fails",
          g48["passed"] == 1 and g48["matches"] == 48 and g47["passed"] == 0 and gm["passed"] == 0
          and gm["matches"] == 49 and g_small["passed"] == 0 and m.gate(orig, dict(orig))["matches"] == 50)

    # T3
    mc = m.mcnemar_exact
    exp = float(min(F(1), 2 * F(sum(comb(18, i) for i in range(4)), 2 ** 18)))
    check("T3 exact McNemar values", abs(mc(10, 0) - 2 / 1024) < 1e-15 and mc(7, 7) == 1.0 and mc(0, 0) == 1.0
          and mc(3, 15) == mc(15, 3) and abs(mc(15, 3) - exp) < 1e-15)

    # T4
    h = m.holm
    check("T4 Holm step-down", h({"A": 0.01, "B": 0.02, "C": 0.04}) == {"A": 1, "B": 1, "C": 1}
          and h({"A": 0.01, "B": 0.03, "C": 0.001}) == {"A": 1, "B": 1, "C": 1}
          and h({"A": 0.01, "B": 0.06, "C": 0.001}) == {"A": 1, "B": 0, "C": 1}
          and h({"A": 0.02, "B": 0.03, "C": 0.001}) == {"A": 1, "B": 1, "C": 1}
          and h({"A": 0.03, "B": 0.03, "C": 0.02}) == {"A": 0, "B": 0, "C": 0}
          and h({"A": 0.02, "B": 0.001, "C": 0.001}) == {"A": 1, "B": 1, "C": 1}
          and h({"A": 0.02, "B": 0.02, "C": 0.02}) == {"A": 0, "B": 0, "C": 0}
          and h({"A": 1.0, "B": 0.016, "C": 0.5}) == {"A": 0, "B": 1, "C": 0})

    # T5: gold g for all; units:
    # 1 orig g, replies g g g        -> stays correct
    # 2 orig w, replies g g w        -> fixed
    # 3 orig g, replies w w g        -> broken
    # 4 orig w, replies w w None     -> stays wrong, repeats w (2 of 2 parsable)
    # 5 orig None, replies g w None  -> tie: keeps None (wrong)
    # 6 orig w, replies None None None -> none: keeps w
    items = [("g", "g", ["g", "g", "g"]), ("g", "w", ["g", "g", "w"]), ("g", "g", ["w", "w", "g"]),
             ("g", "w", ["w", "w", None]), ("g", None, ["g", "w", None]), ("g", "w", [None, None, None])]
    r = m.label_measures(items)
    check("T5 label measures by hand",
          r["units"] == 6 and r["orig_correct"] == 2 and r["checked_correct"] == 2 and r["fixes"] == 1
          and r["breaks"] == 1 and r["fix_rate_pct"] == 25.0 and r["break_rate_pct"] == 50.0
          and r["acc_orig_pct"] == 33.3 and r["acc_checked_pct"] == 33.3
          # replies parsable: orig correct units 1,3: 6 replies, wrong 2 -> 33.3; orig wrong units 2,4,5,6: 3 + 2 + 2 + 0
          # = 7 replies, wrong: unit 2 one, unit 4 two, unit 5 one = 4 -> 57.1
          and r["p_reply_wrong_given_orig_correct_pct"] == 33.3 and r["p_reply_wrong_given_orig_wrong_pct"] == 57.1
          # orig parsable wrong: units 2, 4, 6 -> parsable replies 3 + 2 + 0 = 5, equal to w: 1 + 2 = 3 -> 60.0
          and r["orig_parsable_wrong"] == 3 and r["replies_repeating_orig_wrong_label_pct"] == 60.0
          and r["checked_equals_orig_wrong"] == 2 and r["checked_tie"] == 1 and r["checked_none"] == 1
          and r["replies_unparsable"] == 5 and r["replies_unparsable_pct"] == 27.8)

    # T6: count_one over label "x"; gold lines: q1 x, q2 y, q3 x  -> gold answer "2"
    rule = {"kind": "count_one", "candidates": ["x"], "scope": ("all",)}
    gl = [(None, "1", "q1", "x"), (None, "1", "q2", "y"), (None, "2", "q3", "x")]
    uid = {"q1": "U1", "q2": "U2", "q3": "U3"}
    runs = [{"q1": "y"},              # wrong on q1: errors-only answer "1" (differs); check U1 -> x: fixed
            {"q2": "y"},              # correct; check U2 -> x (wrong): broken
            {"q3": "z"},              # wrong on q3 (z not a candidate but gold x is): differs; U3 has no plurality: stays
            {}]                       # no single-question sub-call: skipped
    out = m.answer_level(sra, [("count_one", rule, gl, "2", runs, uid)], {"U1": "x", "U2": "x"})
    base = m.answer_level(sra, [("count_one", rule, gl, "2", runs, uid)], {})
    check("T6 answer level: fixed, broken, unchanged, empty run skipped",
          dict(out["count_one"]) == {"runs": 3, "differ_before": 2, "fixed": 1, "broken": 1}
          and dict(base["count_one"]) == {"runs": 3, "differ_before": 2, "fixed": 0, "broken": 0})

    # T7
    d = m.decide
    check("T7 decision rule", m.NET_RUNS_MIN == 14 and d(1, 30, 10, 14)[0] == "GO" and d(0, 30, 10, 20)[0] == "STOP"
          and d(1, 10, 30, 20)[0] == "STOP" and "worse" in d(1, 10, 30, 20)[1]
          and d(1, 30, 10, 13)[0] == "STOP" and "13 < 14" in d(1, 30, 10, 13)[1]
          and d(1, 30, 10, 20, "requests without a reply")[0] == "STOP"
          and "incomplete (gate8b failed)" in d(1, 30, 10, 20, "gate8b failed")[1])

    # T8
    uids = sorted(prep.unit_id(1 + i % 2, f"synthetic question number {i}") for i in range(60))
    g4, g8 = prep.gate_pick(uids, "4b"), prep.gate_pick(uids, "8b")
    bad = 0
    for t in ("no slots", "{item} only", "{item} {labels} {item}"):
        try:
            prep.fill_template(t, "i", ["a", "b"])
        except prep.Fail:
            bad += 1
    inp = {"units": {u: (1, f"item {k}", "a", f"original prompt {k}", 1 + k % 4, None) for k, u in enumerate(uids)},
           "gate8b": {u: (1, "x", "a", f"eight b prompt {k}", 2, "a") for k, u in enumerate(g8)},
           "templates": ["T1 {labels} / {item}", "T2 {item} | {labels}", "T3 {labels}: {item}"],
           "labels": ["a", "b"], "templates_sha256": "0" * 64}
    req = prep.requests(inp)
    cnt = {}
    for x in req:
        cnt[(x["model"], x["arm"])] = cnt.get((x["model"], x["arm"]), 0) + 1
    rec = prep.units_record(inp, req, prep.sha(prep.spec_bytes(req)))
    rec_text = json.dumps(rec)
    check("T8 prepare: gate draws, templates, request counts, seeds, deterministic spec, no text in the record",
          len(g4) == 50 and g4 == prep.gate_pick(list(reversed(uids)), "4b") and g4 != g8 and bad == 3
          and cnt == {("4b", "gate4b"): 50, ("4b", "A"): 300, ("4b", "B"): 180, ("8b", "gate8b"): 50, ("8b", "C"): 300}
          and len({x["key"] for x in req}) == len(req)
          and all(x["seed"] == inp["units"][x["unit"]][4] for x in req if x["arm"] == "gate4b")
          and all(x["seed"] == 2 for x in req if x["arm"] == "gate8b")
          and {x["seed"] for x in req if x["arm"] in ("A", "C")} == set(prep.SEEDS_NEW)
          and {x["seed"] for x in req if x["arm"] == "B"} == {prep.SEED_B}
          and prep.spec_bytes(req) == prep.spec_bytes(prep.requests(inp))
          and "prompt" not in rec_text and "item " not in rec_text and rec["requests"] == 880)

    # T9
    tmp = tempfile.mkdtemp(prefix="labelcheck-test-")
    try:
        spec = prep.spec_bytes(req[:40])
        sp, up = os.path.join(tmp, "spec.json"), os.path.join(tmp, "units.json")
        open(sp, "wb").write(spec)
        json.dump({"spec_sha256": prep.sha(spec)}, open(up, "w"))
        text = bld.build(sp, up, os.path.join(HERE, "..", "kernel_labelcheck", "labelcheck_src.py"))
        b64 = text.split('SPEC_B64 = "', 1)[1].split('"', 1)[0]
        decoded = zlib.decompress(base64.b64decode(b64)) == spec
        json.dump({"spec_sha256": "0" * 64}, open(up, "w"))
        try:
            bld.build(sp, up, os.path.join(HERE, "..", "kernel_labelcheck", "labelcheck_src.py"))
            refused = False
        except bld.Fail as e:
            refused = e.code == 4
        kp = os.path.join(tmp, "labelcheck_vllm.py")
        open(kp, "w").write(text)
        port, log = free_port(), os.path.join(tmp, "mock.jsonl")
        env = dict(os.environ, MOCK_LOG=log, MOCK_LOG_EXTRA="1", MOCK_LOG_BODY="1")
        mock = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_openai.py"), str(port),
                                 os.path.join(tmp, "seen.json")], env=env, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
        try:
            time.sleep(0.8)
            os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
            k = load("labelcheck_vllm", kp)
            sp_obj = k.load_spec()
            reqs = [x for x in sp_obj["requests"] if x["model"] == "4b"]
            done = k.run_requests("qwen3-4b-instruct-2507", reqs, sp_obj["sampling"],
                                  os.path.join(tmp, "replies.jsonl"), time.time() + 60, f"http://127.0.0.1:{port}")
        finally:
            mock.terminate()
            mock.wait(10)
        logs = [json.loads(l) for l in open(log)]
        seen = json.load(open(os.path.join(tmp, "seen.json")))
        rows = [json.loads(l) for l in open(os.path.join(tmp, "replies.jsonl"))]
        fields_ok = all(s.get("temperature") == 0.7 and s.get("top_p") == 0.8 and s.get("top_k") == 20
                        and s.get("max_tokens") == 1024 and s.get("chat_template_kwargs") == {"enable_thinking": False}
                        for s in seen)
        seeds_ok = sorted(x["seed"] for x in logs) == sorted(x["seed"] for x in reqs)
        check("T9 kernel build and request path (mock)",
              decoded and refused and done == {"sent": len(reqs), "skipped_deadline": 0, "errors": 0}
              and len(rows) == len(reqs) and {r["key"] for r in rows} == {x["key"] for x in reqs}
              and fields_ok and seeds_ok and all(x["kind"] == "sub" and x["enable_thinking"] is False for x in logs))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


    # T10-T12: analyse on synthetic units (labels "g" gold, "w" wrong; no dataset text)
    from collections import Counter as C_
    units = {f"v{i:03d}": (1, "q", "g", "p", 1, ("w" if i < 60 else "g")) for i in range(200)}
    uids2 = sorted(units)
    refs = {"gate4b": {u: units[u][5] for u in uids2[:50]}, "gate8b": {u: units[u][5] for u in uids2[50:100]}}
    req2 = [{"arm": n, "unit": u, "rep": 0, "key": f"{n}|{u}|0"} for n in refs for u in refs[n]]
    req2 += [{"arm": X, "unit": u, "rep": j, "key": f"{X}|{u}|{j}"} for X, k in (("A", 5), ("B", 3), ("C", 5))
             for j in range(1, k + 1) for u in uids2]

    def replies(gate8_ok=True, gate4_ok=True, fix=40):
        got = {}
        for x in req2:
            u = x["unit"]
            if x["arm"] in ("gate4b", "gate8b"):
                bad = (x["arm"] == "gate8b" and not gate8_ok) or (x["arm"] == "gate4b" and not gate4_ok
                                                                   and uids2.index(u) < 3)
                rep = ("x" if bad else units[u][5])
            else:  # the check fixes the first `fix` wrong units, keeps the rest
                rep = "g" if uids2.index(u) < fix else units[u][5]
            got[x["key"]] = {"reply": rep, "error": None}
        return got

    def ans(net):
        def fn(checks):
            if not checks:
                return {"count_one": C_(runs=50, differ_before=32, fixed=0, broken=0)}
            return {"count_one": C_(runs=50, differ_before=32, fixed=net + 1, broken=1)}
        return fn

    lab2 = lambda r: r["reply"]
    lines, code = m.analyse(units, refs, req2, replies(gate8_ok=False), lab2, ans(20))
    txt = "\n".join(lines)
    check("T10 gate8b fails, gate4b passes: A and B read, C STOP as incomplete with p = 1, parse rates printed",
          code == 0 and "A: DECISION GO" in txt and "B: DECISION GO" in txt
          and "C: DECISION STOP (incomplete (gate8b failed))" in txt and "C: exact McNemar b = 40, c = 0, p = 1.000000" in txt
          and "C: answer level" not in txt and all(f"{X}: parse rate of replies 100.0%" in txt for X in "ABC"))
    lines, code = m.analyse(units, refs, req2, replies(gate4_ok=False), lab2, ans(20))
    txt = "\n".join(lines)
    check("T11 gate4b fails: gate lines only, exit 3", code == 3 and "matches 47" in txt and "DECISION" not in txt
          and "measures" not in txt)
    l14, c14 = m.analyse(units, refs, req2, replies(), lab2, ans(14))
    l13, c13 = m.analyse(units, refs, req2, replies(), lab2, ans(13))
    t14, t13 = "\n".join(l14), "\n".join(l13)
    check("T12 both gates pass: net 14 GO, net 13 STOP; most-fixable count printed",
          c14 == 0 and c13 == 0 and t14.count("DECISION GO") == 3 and t13.count("DECISION STOP") == 3
          and "most runs a check can fix) 32" in t14 and "net 14 of 50 runs (at most 32 can be fixed)" in t14)

    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
