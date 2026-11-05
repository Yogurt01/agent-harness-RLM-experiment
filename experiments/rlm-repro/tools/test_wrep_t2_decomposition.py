"""Tests of tools/wrep_t2_decomposition.py on SYNTHETIC data only (invented questions, labels, responses and code; no
dataset text). Part A checks the pure functions; part B runs the script end to end on a synthetic results file,
synthetic trajectories, a synthetic shard and a synthetic window pick in a temporary folder.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_wrep_t2_decomposition.py
"""
import importlib.util, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "wrep_t2_decomposition.py")
FAILS = []
Q1 = "synthetic question one about an invented item"
Q2 = "synthetic question two about another invented item"


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def mod():
    spec = importlib.util.spec_from_file_location("t2", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def part_a(m):
    check("A1 static sub-call detection: names, attributes, unparsable code, no false hit on text",
          m.code_calls_llm("x = llm_query('a')") and m.code_calls_llm("r = env.llm_query_batched(ps)")
          and m.code_calls_llm("for p in ps: rlm_query(p") and not m.code_calls_llm("print('llm_query is off')")
          and not m.code_calls_llm("def f():\n    return 1"))
    check("A2 first divergence: identical, differing, one run longer",
          m.first_divergence(["a", "b"], ["a", "b"]) is None and m.first_divergence(["a", "b"], ["a", "c"]) == 2
          and m.first_divergence(["a"], ["a", "b"]) == 2)
    base = {"fc_L": 0, "fc_d1": 0, "att_L": 0, "att_d1": 0, "single_d1": False, "sig_L": (1,), "sig_d1": (1,),
            "resp_L": ["x", "y"], "resp_d1": ["x", "y"], "sub_L": None, "sub_d1": None, "dataset": "dsA"}
    c = lambda **k: m.classify({**base, **k})
    check("A3 classes and outcomes",
          c() == ("a", "identical") and c(sig_d1=(2,)) == ("a", "violation") and c(resp_d1=["x", "z"]) == ("a", "violation")
          and c(att_L=1, sub_L=2, resp_d1=["x", "y", "w"]) == ("b2", "diverges after the first sub-call iteration")
          and c(att_d1=1, single_d1=True, sub_d1=1, resp_d1=["z"]) == ("b1", m.UNEXPECTED)
          and c(att_L=1, sub_L=2, resp_d1=["z", "y"]) == ("b2", "violation")
          and c(att_L=1, sub_L=1) == ("b2", "no divergence") and c(att_L=1, resp_d1=["z"]) == ("b2", "no sub-call iteration found")
          and c(resp_L=None) == ("a", "no trajectory"))
    pairs = [{**base, "fc_d1": 1}, {**base, "att_L": 2, "sub_L": 1, "single_d1": True, "att_d1": 1, "sub_d1": 1, "resp_d1": ["x", "q"], "fc_L": 1},
             {**base, "att_d1": 3, "sub_d1": 1, "resp_d1": ["x", "q"], "fc_d1": 1, "dataset": "dsB"}, {**base}]
    tab, b, per_ds, t2 = m.decompose(pairs)
    check("A4 contributions add up to T2 exactly; per-class better / worse / tied; per-dataset table of (b)",
          t2 == 25 and tab["a"]["contribution"] == 25 and tab["b1"]["contribution"] == -25 and tab["b2"]["contribution"] == 25
          and tab["a"]["contribution"] + tab["b1"]["contribution"] + tab["b2"]["contribution"] == t2
          and (tab["a"]["d1_better"], tab["a"]["tied"], tab["b1"]["d1_worse"]) == (1, 1, 1)
          and b["pairs"] == 2 and b["contribution"] == 0 and sorted(per_ds) == ["dsA", "dsB"] and per_ds["dsB"]["contribution"] == 25)


def part_a_diag(m):
    mk = lambda aL, ad, st=None, rt=None: {"att_L": aL, "att_d1": ad, "static_d1": st, "runtime_d1": rt}
    dg = m.diagnostics([mk(0, 0), mk(2, 0), mk(0, 3, 2, 2), mk(1, 1, 1, 2), mk(1, 1, 3, 2), mk(1, 1, None, 1), mk(4, 4, 2, None)])
    check("A5 diagnostics: one-sided attempts, runs with an attempt per arm, static vs runtime in d1",
          dg["one_sided_attempt_pairs"] == 2 and dg["runs_with_attempt"] == {"L": 5, "d1": 5}
          and dg["d1_runs_with_completed_subcall"] == 4
          and dg["static_vs_runtime_d1"] == {"equal": 1, "static earlier": 1, "static later": 1, "no static call found": 1})
    r = m.run_profile([{"response": "a", "code_blocks": [{"code": "x = 1", "result": {"rlm_calls": [{"prompt": "p"}]}}]},
                       {"response": "b", "code_blocks": [{"code": "llm_query('q')", "result": {}}]}], True)
    check("A6 run_profile: runtime before static (call through an alias) gives first 1, static 2, runtime 1",
          r[1] == 1 and r[3] == 2 and r[4] == 1 and m.run_profile(None, True) == (None, None, [], None, None))


def write_case(base):
    """8 synthetic pairs: 2 tasks x 4 seeds. Returns the command arguments."""
    res = os.path.join(base, "res")
    os.makedirs(os.path.join(res, "trajectories"))
    import pyarrow as pa, pyarrow.parquet as pq
    ctx = f"Date: Jan 01, 2001 || User: 1 || Instance: {Q1}\nDate: Jan 02, 2001 || User: 2 || Instance: {Q2}"
    lab = f"Date: Jan 01, 2001 || User: 1 || Instance: {Q1} || Label: alpha\nDate: Jan 02, 2001 || User: 2 || Instance: {Q2} || Label: beta"
    shard = os.path.join(base, "shard.parquet")
    pq.write_table(pa.table({"id": [1, 2], "dataset": ["synA", "synA"], "context_window_text": [ctx, ctx],
                             "context_window_text_with_labels": [lab, lab]}), shard)
    pick = os.path.join(base, "pick.json")
    json.dump({"windows": [{"dataset": "synA", "window_id": 1, "task_ids": [1, 2]}]}, open(pick, "w"))
    it = lambda resp, code="print(1)", calls=None: {"type": "iteration", "response": resp,
                                                    "code_blocks": [{"code": code, "result": {"rlm_calls": calls or []}}]}
    sub = "r = llm_query(context[:50])\nprint(r)"
    single = [{"prompt": "Label this: " + Q1, "response": "alpha"}]
    double = [{"prompt": "Label these: " + Q1 + " and " + Q2, "response": "alpha, beta"}]
    # (task, seed): (L score, d1 score, L attempted, d1 attempted, L iterations, d1 iterations)
    cases = {
        ("oolong_1", "1"): (0.0, 0.0, 0, 0, [it("r1"), it("r2")], [it("r1"), it("r2")]),                          # (a) identical
        ("oolong_1", "2"): (1.0, 1.0, 0, 0, [it("s1")], [it("s1")]),                                              # (a) identical
        ("oolong_1", "3"): (0.0, 1.0, 0, 0, [it("u1")], [it("u9")]),                                              # (a) violation
        ("oolong_1", "4"): (0.0, 1.0, 1, 1, [it("v1"), it("v2", sub), it("v3")],
                            [it("v1"), it("v2", sub, single), it("v4")]),                                         # (b1) after
        ("oolong_2", "1"): (1.0, 0.0, 1, 1, [it("w1"), it("w2", sub), it("w3")],
                            [it("w1"), it("w2", sub, double), it("w5")]),                                         # (b2) after
        ("oolong_2", "2"): (0.0, 1.0, 1, 1, [it("x1"), it("x2"), it("x3", sub)],
                            [it("x1"), it("x7"), it("x3", sub, double)]),                                         # (b2) violation
        ("oolong_2", "3"): (0.0, 0.0, 1, 0, [it("y1"), it("y2", sub)], [it("y1"), it("y8")]),                     # (b2) same iteration
        ("oolong_2", "4"): (1.0, 1.0, 1, 1, [it("z1", sub)], [it("z1", sub, double)]),                            # (b2) no divergence
    }
    with open(os.path.join(res, "results.jsonl"), "w") as f:
        for (t, s), (sl, sd, al, ad, il, idd) in cases.items():
            for depth, arm, sc, att, its, resp in ((0, "L", sl, al, il, "final " + t + s), (1, "lib", sd, ad, idd, "final " + t + s)):
                rid = f"{t}_d{depth}_L20000_s{s}" + ("_L" if depth == 0 else "")
                f.write(json.dumps({"run_id": rid, "task_id": t, "seed": int(s), "depth": depth, "arm": arm, "status": "ok",
                                    "score": sc, "response": resp, "iterations": len(its), "subcalls_attempted": att}) + "\n")
                d = os.path.join(res, "trajectories", rid)
                os.makedirs(d)
                with open(os.path.join(d, "t.jsonl"), "w") as g:
                    g.write(json.dumps({"type": "metadata"}) + "\n")
                    for k, x in enumerate(its, 1):
                        g.write(json.dumps({**x, "iteration": k}) + "\n")
    return res, ["--results", os.path.join(res, "results.jsonl"), "--shards", shard, "--pick", pick, "--expect-pairs", "8"]


def run(args):
    r = subprocess.run([sys.executable, "-I", "-B", SCRIPT, *args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def part_b():
    with tempfile.TemporaryDirectory() as base:
        res, args = write_case(base)
        code, out = run(args + ["--expect-t2", "25"])
        lines = {l.split(" | ")[0]: l for l in out.splitlines() if " | " in l}
        check("B1 end to end: exit 0, T2 +25, contributions (a) +12.5, (b) +12.5, (b1) +12.5, (b2) 0, sum equals T2",
              code == 0 and "T2 = d1 - L = +25.0000" in out and "equals T2: True" in out
              and " | 3 | 1 | +12.5000 | 1 / 0 / 2 |" in lines.get("(a) no sub-call", "")
              and " | 5 | 1 | +12.5000 | 2 / 1 / 2 |" in lines.get("(b) any sub-call", "")
              and " | 1 | 0 | +12.5000 | 1 / 0 / 0 |" in lines.get("  (b1) single-question sub-call in d1", "")
              and " | 4 | 1 | +0.0000 | 1 / 1 / 2 |" in lines.get("  (b2) other", ""))
        b2 = lines.get("  (b2) other", "")
        check("B2 determinism outcomes of (b2): after 1, violation 1, same iteration 1, no divergence 1",
              all(x in b2 for x in ("'diverges after the first sub-call iteration': 1", "'violation': 1",
                                    "'" + "unexpected (the root response is generated before the code runs)" + "': 1", "'no divergence': 1")))
        check("B3 single-question rule: the one-question prompt makes (b1), the two-question prompt does not",
              "  (b1) single-question sub-call in d1 | 1 |" in out and "  synA | 5 |" in out)
        check("B9 diagnostics end to end: 1 one-sided pair; runs with an attempt L 5, d1 4; static vs runtime equal 4",
              "diagnostic one-sided attempts: 1 pairs" in out and "runs with >= 1 attempt: L 5, d1 4" in out
              and "(d1 runs with a completed sub-call: 4): equal 4, static earlier 0, static later 0, no static call found 0" in out)
        check("B4 no synthetic question, response or code is printed",
              not any(x in out for x in (Q1, Q2, "final oolong", "llm_query(context", "alpha", "v4", "w5")))
        code, out = run(args + ["--expect-t2", "4.375"])
        check("B5 wrong expected T2: exit 1, CHECK FAILED", code == 1 and "CHECK FAILED: T2" in out)
        code, out = run(args[:-2] + ["--expect-pairs", "160", "--expect-t2", "25"])
        check("B6 wrong pair count: exit 1", code == 1 and "CHECK FAILED: 8 pairs, expected 160" in out)
        os.rename(os.path.join(res, "trajectories", "oolong_1_d1_L20000_s1"), os.path.join(base, "moved"))
        code, out = run(args + ["--expect-t2", "25"])
        check("B7 a run without trajectory: exit 1", code == 1 and "runs without trajectory: L 0, d1 1" in out)
        code, out = run(["--results", os.path.join(res, "results.jsonl"), "--shards", os.path.join(base, "none.parquet"),
                         "--pick", args[5]])
        check("B8 missing shard file: exit 2 (input error)", code == 2 and "input error" in out)


def main():
    m = mod()
    part_a(m)
    part_a_diag(m)
    part_b()
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
