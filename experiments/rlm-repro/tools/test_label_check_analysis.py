"""Tests of the label-check pilot tools on synthetic data (no dataset text, no model text). PROPOSED 2026-11-19;
updated for Amendment 1 (PROPOSED 2026-11-20).

T1  checked label: unique plurality wins; a tie for the top keeps the original; no parsable reply keeps the original;
    unparsable replies do not vote.
T2  gate: 48 of 50 matches passes, 47 fails; unparsable equal to unparsable counts as a match; a missing re-sent
    reply fails the gate even with 49 matches; a gate of another size fails.
T3  exact binomial (McNemar) test: b = 10, c = 0 gives 2/1024; b = c gives 1; b + c = 0 gives 1; symmetric; b = 15,
    c = 3 gives the binomial value computed with fractions.
T4  Holm: step-down at 0.05/m, ..., 0.05; stops at the first non-rejection (3 and 4 hypotheses).
T5  label measures on 6 hand-built units (all values by hand), including the descriptive McNemar p.
T6  answer level on a synthetic count_one task (rule functions of tools/subcall_repeat_analysis.py, unchanged): a run
    whose wrong label is corrected is fixed, a run whose correct label is replaced by a wrong one is broken, a unit
    without a unique plurality keeps the run's label, an empty run is skipped; important errors corrected and
    introduced counted with the relevance rule (an error with neither label among the named labels is not counted).
T7  decision (Amendment 1): GO only with net fixed runs >= 14, Holm rejection and fixed > broken; 13 net runs is STOP;
    no rejection is STOP; an incomplete check (requests without a reply, gate8b or gate D failed) is STOP.
T8  prepare: gate draws fixed, of size 50, different between the models; {proposed} rules of fill_template; E uses
    template_no_proposed for an unparsable original and the proposed label otherwise; request counts of a synthetic
    60-unit input (session 1: gate4b 50, A 300, E 300; session 2: gate8b 50, C 300, D 300), no B, unique keys, the
    original seed on gate requests and seeds 1001-1005 elsewhere; deterministic spec; no prompt text in the record.
T9  kernel build and request path: session 1 and 2 kernels build from the template with the pinned runner's helpers
    and differ only in the session line; the embedded spec decodes to the input bytes; a spec whose sha256 differs is
    refused (exit 4) and so is session 4 (exit 2); the built kernel's run_requests sends the 4B requests with
    temperature 0.7, top_p 0.8, top_k 20, max_tokens 1024, enable_thinking false and the request's seed, and the D
    requests with the same sampling but without chat_template_kwargs; every reply row records the served model.
T10 analyse, gate4b passes, gate8b fails: A, D and E are read; C is STOP as incomplete with p = 1 and no answer-level
    line; parse rates printed for every check; G printed; exit 0.
T11 analyse, gate4b fails (47 of 50): only the gate lines, no measure, no decision and no G line, exit 3.
T12 analyse, all gates pass: net 14 GO, net 13 STOP; the most-fixable count of the baseline is printed.
T13 analyse, gate D: D replies 79% parsable fail the gate (D STOP as incomplete; A, C and E read); 80% pass.
T15 Amendment 2, kernel stop: stop_server ends a server's whole process tree (a parent with two worker children,
    real processes, reparenting-safe), then waits for the GPU memory (mock nvidia-smi: busy twice, then free) and logs
    the reading; a mock that stays busy raises InfraError after GPU_WAIT_S; the session 3 kernel builds (D only).
T16 Amendment 2, no start on busy GPUs: serve() with GPU memory not free never calls start_vllm (InfraError); after a
    failed start of the primary whose memory is not released, the fallback is not started; with free memory both
    starts are tried in order (primary, then fallback) and each start is preceded by a logged GPU check.
T14 G on a synthetic task: G-all checks every label and fixes the run; G-named checks only labels among the named
    labels; G-random checks as many labels as G-named, chosen deterministically by sha256; a run with two offsetting
    errors is broken when only one of them is checked.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_label_check_analysis.py
"""
import base64, importlib.machinery, importlib.util, json, os, shutil, socket, subprocess, sys, tempfile, time, zlib
from collections import Counter
from fractions import Fraction as F
from math import comb
from pathlib import Path as Path_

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
    b = m.binom_exact
    exp = float(min(F(1), 2 * F(sum(comb(18, i) for i in range(4)), 2 ** 18)))
    check("T3 exact binomial test values", abs(b(10, 0) - 2 / 1024) < 1e-15 and b(7, 7) == 1.0 and b(0, 0) == 1.0
          and b(3, 15) == b(15, 3) and abs(b(15, 3) - exp) < 1e-15 and m.mcnemar_exact is m.binom_exact)

    # T4
    h = m.holm
    check("T4 Holm step-down (3 and 4 hypotheses)",
          h({"A": 0.01, "B": 0.02, "C": 0.04}) == {"A": 1, "B": 1, "C": 1}
          and h({"A": 0.01, "B": 0.06, "C": 0.001}) == {"A": 1, "B": 0, "C": 1}
          and h({"A": 0.03, "B": 0.03, "C": 0.02}) == {"A": 0, "B": 0, "C": 0}
          and h({"A": 0.012, "C": 0.5, "D": 0.016, "E": 0.02}) == {"A": 1, "C": 0, "D": 1, "E": 1}
          and h({"A": 0.013, "C": 0.5, "D": 0.016, "E": 0.02}) == {"A": 0, "C": 0, "D": 0, "E": 0})

    # T5 (gold g for every unit)
    items = [("g", "g", ["g", "g", "g"]), ("g", "w", ["g", "g", "w"]), ("g", "g", ["w", "w", "g"]),
             ("g", "w", ["w", "w", None]), ("g", None, ["g", "w", None]), ("g", "w", [None, None, None])]
    r = m.label_measures(items)
    check("T5 label measures by hand",
          r["units"] == 6 and r["orig_correct"] == 2 and r["checked_correct"] == 2 and r["fixes"] == 1
          and r["breaks"] == 1 and r["fix_rate_pct"] == 25.0 and r["break_rate_pct"] == 50.0
          and r["acc_orig_pct"] == 33.3 and r["acc_checked_pct"] == 33.3 and r["mcnemar_p_descriptive"] == 1.0
          and r["p_reply_wrong_given_orig_correct_pct"] == 33.3 and r["p_reply_wrong_given_orig_wrong_pct"] == 57.1
          and r["orig_parsable_wrong"] == 3 and r["replies_repeating_orig_wrong_label_pct"] == 60.0
          and r["checked_equals_orig_wrong"] == 2 and r["checked_tie"] == 1 and r["checked_none"] == 1
          and r["replies_unparsable"] == 5 and r["replies_unparsable_pct"] == 27.8)

    # T6: count_one over label "x"; gold lines: q1 x, q2 y, q3 x, q4 z -> gold answer "2"
    rule = {"kind": "count_one", "candidates": ["x"], "scope": ("all",)}
    gl = [(None, "1", "q1", "x"), (None, "1", "q2", "y"), (None, "2", "q3", "x"), (None, "2", "q4", "z")]
    uid = {"q1": "U1", "q2": "U2", "q3": "U3", "q4": "U4"}
    runs = [("r1", {"q1": "y"}),   # relevant error (gold x named) corrected by U1 -> x: fixed, important fixed
            ("r2", {"q2": "y"}),   # correct; U2 -> x (wrong, x named): broken, important introduced
            ("r3", {"q3": "z"}),   # relevant error; U3 has no plurality: unchanged
            ("r4", {"q4": "y"}),   # error with neither label named (z -> y): not important; U4 -> z corrects it
            ("r5", {})]            # no single-question sub-call: skipped
    out = m.answer_level(sra, [("count_one", rule, gl, "2", runs, uid)], {"U1": "x", "U2": "x", "U4": "z"})
    base = m.answer_level(sra, [("count_one", rule, gl, "2", runs, uid)], {})
    check("T6 answer level: fixed, broken, unchanged, empty run skipped, important errors",
          dict(out["count_one"]) == {"runs": 4, "differ_before": 2, "fixed": 1, "broken": 1,
                                     "important_fixed": 1, "important_broken": 1}
          and base["count_one"]["fixed"] == 0 and base["count_one"]["broken"] == 0
          and base["count_one"]["differ_before"] == 2)

    # T7
    d = m.decide
    check("T7 decision rule (Amendment 1)", m.NET_RUNS_MIN == 14 and d(1, 20, 6)[0] == "GO"
          and d(1, 19, 6)[0] == "STOP" and "13 < 14" in d(1, 19, 6)[1]
          and d(0, 30, 10)[0] == "STOP" and "not rejected" in d(0, 30, 10)[1]
          and d(1, 30, 10, "requests without a reply")[0] == "STOP"
          and "incomplete (gate8b failed)" in d(1, 30, 10, "gate8b failed")[1]
          and "incomplete (gate D failed)" in d(1, 30, 10, "gate D failed")[1])

    # T8
    uids = sorted(prep.unit_id(1 + i % 2, f"synthetic question number {i}") for i in range(60))
    g4, g8 = prep.gate_pick(uids, "4b"), prep.gate_pick(uids, "8b")
    bad = 0
    for t, pr_ in (("no slots", None), ("{item} only", None), ("{item} {labels} {item}", None),
                   ("{item} {labels}", "a"), ("{item} {labels} {proposed}", None)):
        try:
            prep.fill_template(t, "i", ["a", "b"], pr_)
        except prep.Fail:
            bad += 1
    tj = {"template": "L={labels} I={item} P={proposed}", "template_no_proposed": "L={labels} I={item} none"}
    e1 = prep.e_prompt(tj, "item {proposed} text", ["a", "b"], "b")
    e0 = prep.e_prompt(tj, "item text", ["a", "b"], None)
    inp = {"units": {u: (1, f"item {k}", "a", f"original prompt {k}", 1 + k % 4, (None if k % 10 == 0 else "b"))
                     for k, u in enumerate(uids)},
           "gate8b": {u: (1, "x", "a", f"eight b prompt {k}", 2, "a") for k, u in enumerate(g8)},
           "template_e": tj, "labels": ["a", "b"], "templates_sha256": "0" * 64}
    req = prep.requests(inp)
    cnt = Counter((x["session"], x["model"], x["arm"]) for x in req)
    rec = prep.units_record(inp, req, prep.sha(prep.spec_bytes(req)))
    rec_text = json.dumps(rec)
    e_req = [x for x in req if x["arm"] == "E"]
    e_ok = all(x["prompt"] == prep.e_prompt(tj, inp["units"][x["unit"]][1], ["a", "b"], inp["units"][x["unit"]][5])
               for x in e_req)
    check("T8 prepare: gates, {proposed} rules, E variants, request counts by session, seeds, spec, record",
          len(g4) == 50 and g4 == prep.gate_pick(list(reversed(uids)), "4b") and g4 != g8 and bad == 5
          and e1 == "L=a, b I=item {proposed} text P=b" and e0 == "L=a, b I=item text none" and e_ok
          and sum("none" in x["prompt"] for x in e_req) == 5 * 6
          and cnt == {(1, "4b", "gate4b"): 50, (1, "4b", "A"): 300, (1, "4b", "E"): 300,
                      (2, "8b", "gate8b"): 50, (2, "8b", "C"): 300, (2, "x", "D"): 300}
          and not any(x["arm"] == "B" for x in req) and len({x["key"] for x in req}) == len(req)
          and all(x["seed"] == inp["units"][x["unit"]][4] for x in req if x["arm"] == "gate4b")
          and all(x["seed"] == 2 for x in req if x["arm"] == "gate8b")
          and {x["seed"] for x in req if x["arm"] in ("A", "C", "D", "E")} == set(prep.SEEDS_NEW)
          and prep.spec_bytes(req) == prep.spec_bytes(prep.requests(inp))
          and "prompt" not in rec_text and "item " not in rec_text and rec["requests"] == 1300
          and rec["e_units_without_proposed"] == 6)

    # T9
    tmp = tempfile.mkdtemp(prefix="labelcheck-test-")
    try:
        sub = [x for x in req if x["arm"] in ("A", "D")][:20] + [x for x in req if x["arm"] == "D"][:20]
        spec = prep.spec_bytes(sub)
        sp, up = os.path.join(tmp, "spec.json"), os.path.join(tmp, "units.json")
        open(sp, "wb").write(spec)
        json.dump({"spec_sha256": prep.sha(spec)}, open(up, "w"))
        src = os.path.join(HERE, "..", "kernel_labelcheck", "labelcheck_src.py")
        t1, t2 = bld.build(sp, up, src, "1"), bld.build(sp, up, src, "2")
        diff = [(a_, b_) for a_, b_ in zip(t1.splitlines(), t2.splitlines()) if a_ != b_]
        b64 = t1.split('SPEC_B64 = "', 1)[1].split('"', 1)[0]
        decoded = zlib.decompress(base64.b64decode(b64)) == spec
        try:
            bld.build(sp, up, src, "4")
            bad_session = False
        except bld.Fail as e:
            bad_session = e.code == 2
        json.dump({"spec_sha256": "0" * 64}, open(up, "w"))
        try:
            bld.build(sp, up, src, "1")
            refused = False
        except bld.Fail as e:
            refused = e.code == 4
        kp = os.path.join(tmp, "labelcheck_vllm.py")
        open(kp, "w").write(t2)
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
            r4 = [x for x in sp_obj["requests"] if x["model"] == "4b"]
            rx = [x for x in sp_obj["requests"] if x["model"] == "x"]
            done4 = k.run_requests("qwen3-4b-instruct-2507", r4, k.sampling_for(sp_obj, "4b"),
                                   os.path.join(tmp, "replies.jsonl"), time.time() + 60, f"http://127.0.0.1:{port}")
            seen4 = json.load(open(os.path.join(tmp, "seen.json")))
            donex = k.run_requests(k.MODELS["x"][0][1], rx, k.sampling_for(sp_obj, "x"),
                                   os.path.join(tmp, "replies.jsonl"), time.time() + 60, f"http://127.0.0.1:{port}")
            seenx = json.load(open(os.path.join(tmp, "seen.json")))
        finally:
            mock.terminate()
            mock.wait(10)
        logs = [json.loads(l) for l in open(log)]
        rows = [json.loads(l) for l in open(os.path.join(tmp, "replies.jsonl"))]
        base_ok = lambda s: (s.get("temperature") == 0.7 and s.get("top_p") == 0.8 and s.get("top_k") == 20
                             and s.get("max_tokens") == 1024)
        check("T9 two session kernels, refusals, request path for 4B and D (mock), served model recorded",
              decoded and refused and bad_session and len(diff) == 1 and diff[0] == ('LC_SESSION = "1"', 'LC_SESSION = "2"')
              and done4["sent"] == len(r4) and donex["sent"] == len(rx) and done4["errors"] == donex["errors"] == 0
              and all(base_ok(s) and s.get("chat_template_kwargs") == {"enable_thinking": False} for s in seen4)
              and all(base_ok(s) and "chat_template_kwargs" not in s for s in seenx)
              and sorted(x["seed"] for x in logs) == sorted(x["seed"] for x in r4 + rx)
              and len(rows) == len(r4) + len(rx)
              and {r["served"] for r in rows if r["model"] == "x"} == {"mistral-7b-instruct-v0.3"}
              and all(r["session"] == 2 for r in rows if r["model"] == "x"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # T10-T13: analyse on synthetic units (labels "g" gold, "w" wrong; no dataset text)
    units = {f"v{i:03d}": (1, "q", "g", "p", 1, ("w" if i < 60 else "g")) for i in range(200)}
    uids2 = sorted(units)
    refs = {"gate4b": {u: units[u][5] for u in uids2[:50]}, "gate8b": {u: units[u][5] for u in uids2[50:100]}}
    req2 = [{"arm": n, "unit": u, "rep": 0, "key": f"{n}|{u}|0"} for n in refs for u in refs[n]]
    req2 += [{"arm": X, "unit": u, "rep": j, "key": f"{X}|{u}|{j}"} for X in ("A", "C", "D", "E")
             for j in range(1, 6) for u in uids2]

    def replies(gate8_ok=True, gate4_ok=True, d_unparsable=0.0):
        got, n_d = {}, 0
        for x in req2:
            u = x["unit"]
            if x["arm"] in ("gate4b", "gate8b"):
                bad_ = (x["arm"] == "gate8b" and not gate8_ok) or (x["arm"] == "gate4b" and not gate4_ok
                                                                    and uids2.index(u) < 3)
                rep = "x" if bad_ else units[u][5]
            elif x["arm"] == "D" and n_d < round(d_unparsable * 1000):
                rep, n_d = None, n_d + 1
            else:
                rep = "g" if uids2.index(u) < 40 else units[u][5]
            got[x["key"]] = {"reply": rep, "error": None, "served": "mistral-7b-instruct-v0.3"}
        return got

    def ans(net):
        def fn(checks):
            if not checks:
                return {"count_one": Counter(runs=50, differ_before=32, fixed=0, broken=0)}
            return {"count_one": Counter(runs=50, differ_before=32, fixed=net + 1, broken=1, important_fixed=5,
                                         important_broken=1)}
        return fn

    g_fn = lambda: {"G-all": Counter(runs=50, labels=900, checks=900, differ_before=32, fixed=32, broken=0)}
    lab2 = lambda r: r["reply"]
    lines, code = m.analyse(units, refs, req2, replies(gate8_ok=False), lab2, ans(20), g_fn)
    txt = "\n".join(lines)
    check("T10 gate8b fails, gate4b passes: A, D, E read; C STOP as incomplete with p = 1; parse rates; G printed",
          code == 0 and "A: DECISION GO" in txt and "D: DECISION GO" in txt and "E: DECISION GO" in txt
          and "C: DECISION STOP (incomplete (gate8b failed))" in txt
          and "C: exact binomial test of fixed against broken p = 1.000000" in txt and "C: answer level" not in txt
          and all(f"{X}: parse rate of replies 100.0%" in txt for X in "ACDE") and "G-all: runs 50" in txt
          and "D served model(s): mistral-7b-instruct-v0.3" in txt)
    lines, code = m.analyse(units, refs, req2, replies(gate4_ok=False), lab2, ans(20), g_fn)
    txt = "\n".join(lines)
    check("T11 gate4b fails: gate lines only, exit 3", code == 3 and "matches 47" in txt and "DECISION" not in txt
          and "label level" not in txt and "G-all" not in txt)
    l14, c14 = m.analyse(units, refs, req2, replies(), lab2, ans(14), g_fn)
    l13, c13 = m.analyse(units, refs, req2, replies(), lab2, ans(13), g_fn)
    t14, t13 = "\n".join(l14), "\n".join(l13)
    check("T12 all gates pass: net 14 GO, net 13 STOP; most-fixable count printed",
          c14 == 0 and c13 == 0 and t14.count("DECISION GO") == 4 and t13.count("DECISION STOP") == 4
          and "most runs a check can fix) 32" in t14 and "net 14 of 50 runs (at most 32 can be fixed)" in t14
          and "important errors corrected 5, introduced 1" in t14)
    l79, _ = m.analyse(units, refs, req2, replies(d_unparsable=0.21), lab2, ans(20), g_fn)
    l80, _ = m.analyse(units, refs, req2, replies(d_unparsable=0.20), lab2, ans(20), g_fn)
    t79, t80 = "\n".join(l79), "\n".join(l80)
    check("T13 gate D: 79% parsable fails (D STOP, others read), 80% passes",
          "(79.0%); passed (1 = yes) 0" in t79 and "D: DECISION STOP (incomplete (gate D failed))" in t79
          and "A: DECISION GO" in t79 and "C: DECISION GO" in t79 and "E: DECISION GO" in t79
          and "(80.0%); passed (1 = yes) 1" in t80 and "D: DECISION GO" in t80)

    # T14: G on compare_two of "x" against "y": gold lines q1 x, q2 x, q3 y -> "more common than"
    rule2 = {"kind": "compare_two", "candidates": ["x", "y"], "scope": ("all",)}
    gl2 = [(None, "1", "q1", "x"), (None, "1", "q2", "x"), (None, "1", "q3", "y"), (None, "1", "q4", "z")]
    uid2 = {q: "U" + q for q in ("q1", "q2", "q3", "q4")}
    runs2 = [("t|1", {"q1": "y", "q2": "y", "q4": "x"}),  # x1 y3 -> less; G-named checks q1, q2, q4 -> fixed
             ("t|2", {"q1": "z", "q2": "z"}),             # x0 y1 -> less; z not named: G-named checks nothing
             ("t|3", {"q3": "x", "q4": "y"})]             # x3 y1... offsetting? x: q1,q2,q3 -> 3; y: q4 -> 1: more
    gout = m.g_checker(sra, [("compare_two", rule2, gl2, "more common than", runs2, uid2)])
    named = {key: m.g_select(rule2, pr, uid2, key, "G-named") for key, pr in runs2}
    rand = {key: m.g_select(rule2, pr, uid2, key, "G-random") for key, pr in runs2}
    # offsetting errors: count_one of x, gold q1 x, q2 y; run labels q1 y (x lost), q2 x (x gained) -> answer "1" = gold
    rule3 = {"kind": "count_one", "candidates": ["x"], "scope": ("all",)}
    gl3 = [(None, "1", "q1", "x"), (None, "1", "q2", "y")]
    runs3 = [("u|1", {"q1": "y", "q2": "x"})]
    sel3 = m.g_select(rule3, runs3[0][1], {"q1": "Uq1", "q2": "Uq2"}, "u|1", "G-named")
    g3 = m.g_checker(sra, [("count_one", rule3, gl3, "1", runs3, {"q1": "Uq1", "q2": "Uq2"})])
    check("T14 G-all, G-named, G-random selection and counts; offsetting errors can be broken by a partial check",
          dict(gout["G-all"]) == {"runs": 3, "checks": 7, "labels": 7, "differ_before": 2, "fixed": 2, "broken": 0}
          and named == {"t|1": {"q1", "q2", "q4"}, "t|2": set(), "t|3": {"q3", "q4"}}
          and all(len(rand[k]) == len(named[k]) and rand[k] <= set(dict(runs2)[k]) for k in rand)
          and rand == {key: m.g_select(rule2, pr, uid2, key, "G-random") for key, pr in runs2}
          and gout["G-named"]["checks"] == 5 and gout["G-random"]["checks"] == 5
          and sel3 == {"q2"} and g3["G-named"]["broken"] == 1 and g3["G-all"]["broken"] == 0
          and g3["G-all"]["differ_before"] == 0)

    # T15-T16: Amendment 2 (kernel stop and GPU checks), on a session-3 kernel built from a synthetic spec
    tmp = tempfile.mkdtemp(prefix="labelcheck-test2-")
    try:
        spec = prep.spec_bytes([x for x in req if x["arm"] == "D"][:10])
        sp, up = os.path.join(tmp, "spec.json"), os.path.join(tmp, "units.json")
        open(sp, "wb").write(spec)
        json.dump({"spec_sha256": prep.sha(spec)}, open(up, "w"))
        t3 = bld.build(sp, up, os.path.join(HERE, "..", "kernel_labelcheck", "labelcheck_src.py"), "3")
        kp = os.path.join(tmp, "k3.py")
        open(kp, "w").write(t3)
        os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
        k = load("labelcheck_k3", kp)
        k.GPU_POLL_S, k.GPU_WAIT_S, k.STOP_GRACE_S = 0.05, 0.5, 5
        # a server stand-in: a parent that starts two children which ignore nothing and sleep (like TP workers)
        code = ("import subprocess, sys, time; "
                "c = [subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)']) for _ in range(2)]; "
                "time.sleep(600)")
        proc = subprocess.Popen([sys.executable, "-c", code])
        time.sleep(1.0)
        tree = k.process_tree(proc.pid)
        readings = iter([[11650, 11650], [5000, 0], [0, 0]])
        k.gpu_memory_used = lambda: next(readings, [0, 0])
        env = {}
        k.stop_server(proc, env, "server")
        time.sleep(0.2)
        all_gone = len(tree) == 3 and not any(k.alive(p) for p in tree)
        logged = env["gpu_checks"][-1]["used_mib"] == [0, 0] and env["stops"][0]["processes"] == 3
        k.gpu_memory_used = lambda: [0, 11650]
        try:
            k.wait_gpu_free("after stopping x", {})
            timed_out = False
        except k.InfraError as e:
            timed_out = "not released" in str(e)
        check("T15 stop_server ends the whole process tree, waits for GPU memory, InfraError on timeout; session 3 builds",
              all_gone and logged and timed_out and 'LC_SESSION = "3"' in t3 and k.SESSIONS["3"] == ["x"]
              and k.BUDGET_S["3"] == 10800)

        calls = []

        class P:
            pid = 999999999
            def poll(self): return None
            def wait(self, timeout=None): return 0

        def fake_start(*a, **kw):
            calls.append(a[2])
            raise RuntimeError("vLLM exited with code 1")
        k.start_vllm, k.run = fake_start, (lambda *a, **kw: None)
        k.sanity_check = lambda served: {}
        Tm = k.Timings(Path_(tmp) / "timings.json")
        k.gpu_memory_used = lambda: [0, 11650]          # busy before the first start
        try:
            k.serve("x", Path_(tmp), 2, Tm, {})
            busy_blocked = False
        except k.InfraError:
            busy_blocked = calls == []
        free_then_busy = iter([[0, 0]])                   # free before the primary, then never released
        k.gpu_memory_used = lambda: next(free_then_busy, [0, 11650])
        calls.clear()
        k.stop_server = (lambda proc, env, what, _orig=k.stop_server: _orig(None, env, what))
        try:
            k.serve("x", Path_(tmp), 2, Tm, {})
            no_fallback = False
        except k.InfraError:
            no_fallback = calls == ["mistral-7b-instruct-v0.3"]
        k.gpu_memory_used = lambda: [0, 0]
        calls.clear()
        env2 = {}
        res = k.serve("x", Path_(tmp), 2, Tm, env2)
        both_tried = (res == (None, None) and calls == ["mistral-7b-instruct-v0.3", "olmo-2-1124-7b-instruct"]
                      and [c["when"] for c in env2["gpu_checks"]][:2] == ["before starting mistral-7b-instruct-v0.3",
                                                                       "after stopping mistral-7b-instruct-v0.3"])
        check("T16 no start on busy GPUs; no fallback start when memory is not released; with free memory both tried",
              busy_blocked and no_fallback and both_tried)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
