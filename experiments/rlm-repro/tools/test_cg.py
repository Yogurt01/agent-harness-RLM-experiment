"""Tests of "Coverage gate" (docs/coverage-gate.md): prompts, gate, decision rule, reproduction, kernels. No model, no
network (mock server on 127.0.0.1); synthetic traces made at run time; real d1 rows are read only for the reproduction.
Prints PASS / FAIL per check and counts only (no dataset text).
  P1  prompt 1a: the reconstruction meets the six line numbers of the 1d diff; every removed line of 1d occurs once
  P2  B2 = 1d + only the answer-dict edits and the two size edits; no FINAL / FINAL_VAR / 500K left; the library builds
      the system prompt from cg_system_prompt (format succeeds, context line filled, doubled braces resolved)
  P3  size check: 1d's ~100k chars exceeds 31,744 tokens at S1's 2.78 chars per token; 85k fits both benchmarks
  G1  gate, low coverage (CF): answer not accepted, final_answer cleared, answer["ready"] False, note queued
  G2  gate, coverage >= 0.90: accepted at once, no note
  G3  gate: at most 2 prompts per run, then accepted (accepted_cap); records before / after / changed
  G4  gate: last turn -> accepted without a prompt; B2 (passive) never changes the answer
  G5  note: fixed text; only numbers and context[a:b] ranges vary; no context text in it; at most 5 ranges
  G6  gate coverage = tools/cqd1_analysis.coverage (cov_sub, cov_out, cov_any) on synthetic texts
  G7  coverage_gate patches and restores RLM._completion_turn and rlm.core.rlm.format_iteration; note appended once
  R1  decision rule: GO when all three conditions hold; STOP when each fails alone; Holm boundaries
  R2  sensitivity at 40 tasks: 6 / 7 tasks one direction; same method as tools/def_sensitivity at 25 tasks
  R3  reproduction: B1 S1 official mean (primary) 40.330, fully correct (secondary) 38.125 (61 / 160); B1 CodeQA 35.53
      (27 / 76)
  R5  primary test on the official score: exact_p_cont = stepa_analysis.exact_p on integer D, = full enumeration on
      rational D (partial-credit values 0.75^k, tiny values), runs on 40 distinct magnitudes; paired() uses the official
      score (fully correct tied, official differs -> T1 sees it)
  R4  guard: RUN = False exits 3 and reads nothing
  K1  four kernels: byte-identical rebuild, compile, < 1 MiB, pairs differ only in the session lines, no dataset text
  K2  mock dry run, cg-cf-oolong (2 tasks): low-coverage task prompted twice then accepted; covering task accepted;
      note seen by the root only after a prompt; system prompt = cg_system_prompt; metadata sentence removed
  K3  mock dry run, cg-b2-oolong (same 2 tasks): no prompt, passive records, rows ok
  K4  mock dry run, cg-cf-codeqa (1 task): prompted twice, accepted, no gold in the row
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_cg.py <LongBench-v2 data.json> <CodeQA d1 k1> <CodeQA d1 k2>
"""
import difflib, glob, hashlib, json, os, random, re, subprocess, sys, tempfile, time
from contextlib import contextmanager
from types import SimpleNamespace as NS

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "third_party", "rlm"))
import cg_analysis as can
import cg_build as cb
import cg_prompt as cp
import test_deadline_guard as tdg

SHARDS = sorted(glob.glob(os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")))
RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


def gate_ns():
    src, tpl = cb.gate_src()
    ns = {"json": json, "time": time, "contextmanager": contextmanager}
    exec(src, ns)
    return ns, tpl


def block(stdout="", calls=(), final=None):
    return NS(code="", result=NS(stdout=stdout, stderr="", rlm_calls=[NS(prompt=p, error=None) for p in calls],
                                  final_answer=final))


def env_with(ready=True):
    return NS(locals={"answer": {"content": "x", "ready": ready}})


def ctx_text(n=20000, seed=1):
    rng = random.Random(seed)
    return "".join(rng.choice("abcdefghij klmnop\n") for _ in range(n))


def main():
    data_path, k1, k2 = sys.argv[1], sys.argv[2], sys.argv[3]
    # ---------------------------------------------------------------- prompts
    ln = cp.check_line_numbers()
    p1d = cp.apply_1d()
    check("P1 1a meets the six line numbers of the 1d diff; removed lines found once",
          all(o == g for o, g in ln) and len(ln) == 6
          and all(cp.P1A.splitlines().count(h[2][0]) == 1 for h in cp.HUNKS_1D if h[0] == "replace"))
    b2 = cp.b2_template()
    changed = [l for l in difflib.unified_diff(p1d.splitlines(), b2.splitlines(), lineterm="", n=0)
               if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    removed = [l[1:] for l in changed if l[0] == "-"]
    allowed_removed = {"FINAL_VAR(final_answer)", "In the next step, we can return FINAL_VAR(final_answer).",
                       cp._FIN_NEW, "1. Use FINAL(your final answer here) to provide the answer directly",
                       "2. Use FINAL_VAR(variable_name) to return a variable you have created in the REPL environment as your final output",
                       cp._LLM_NEW,
                       "# Suppose our context is ~1M chars, and we want each sub-LLM query to be ~0.1M chars so we split it into 5 chunks"}
    from rlm.core.types import QueryMetadata
    from rlm.utils.prompts import build_rlm_system_prompt
    ns, tpl = gate_ns()
    task = {"prompt": "y" * 38528}
    msgs = build_rlm_system_prompt(ns["cg_system_prompt"](task), QueryMetadata(task["prompt"]), orchestrator=False)
    sysm = msgs[0]["content"]
    check("P2 B2 = 1d + answer-dict and size edits only; no FINAL left; library builds the prompt (format, context line)",
          set(removed) <= allowed_removed and len(removed) == len(allowed_removed) and "FINAL" not in b2 and "500K" not in b2
          and "Your context is a str with 38528 total characters, and is broken up into chunks of char lengths: [38528]." in sysm
          and '{"content": "", "ready": False}' in sysm and "{{" not in sysm and "{chunk}" in sysm and tpl == b2)
    print(f"  diff 1d -> B2: {len(changed)} changed lines ({len(removed)} removed)")
    sz = cp.size_check()
    check("P3 size: ~100k chars over the limit at S1's ratio, 85k fits both; the other numbers fit",
          sz["prompt_limit_tokens"] == 31744 and sz["scaled_to"] == 85000 and 85000 / min(cp.RATIO.values()) <= 31744
          and [r["fits"] for r in sz["numbers"]] == [False, True, True, False, True])
    # ---------------------------------------------------------------- gate units
    CG = ns["CoverageGate"]
    ctx = ctx_text()
    rs = NS(max_iterations=12)
    g = CG(ctx, True)
    e = env_with()
    it = NS(code_blocks=[block(stdout="short", calls=["q1"], final="A")])
    g.after_turn(rs, it, e)
    check("G1 low coverage, CF: not accepted, final cleared, ready reset, note queued",
          it.code_blocks[0].result.final_answer is None and e.locals["answer"]["ready"] is False and g.note
          and g.checks[0]["action"] == "prompted" and g.checks[0]["cov_any"] == 0.0)
    g2 = CG(ctx, True)
    it2 = NS(code_blocks=[block(calls=[ctx[i:i + 5000] for i in range(0, len(ctx), 5000)], final="A")])
    g2.after_turn(rs, it2, env_with())
    check("G2 coverage >= 0.90: accepted, no note", it2.code_blocks[0].result.final_answer == "A" and g2.note is None
          and g2.checks[0]["action"] == "accepted" and g2.checks[0]["cov_any"] >= 0.9)
    g3 = CG(ctx, True)
    acts = []
    for k, ans in enumerate(["A", "A", "B"]):
        itk = NS(code_blocks=[block(stdout="ok", final=ans)])
        g3.after_turn(rs, itk, env_with())
        acts.append((g3.checks[-1]["action"], itk.code_blocks[0].result.final_answer))
        g3.note = None
    rec = g3.record()
    check("G3 at most 2 prompts, then accepted_cap; before / after / changed recorded",
          acts == [("prompted", None), ("prompted", None), ("accepted_cap", "B")] and rec["prompts"] == 2
          and rec["cov_before_prompt"] == [0.0, 0.0] and rec["cov_after_prompt"] == [0.0, 0.0]
          and rec["answer_changed_after_prompt"] == [False, True])
    g4 = CG(ctx, True)
    for _ in range(11):
        g4.after_turn(rs, NS(code_blocks=[block(stdout="x")]), env_with(False))
    it4 = NS(code_blocks=[block(final="A")])
    g4.after_turn(rs, it4, env_with())
    g5 = CG(ctx, False)
    it5 = NS(code_blocks=[block(final="A")])
    e5 = env_with()
    g5.after_turn(rs, it5, e5)
    check("G4 last turn accepted without a prompt; B2 passive keeps the answer",
          g4.checks[-1]["action"] == "accepted_last_turn" and it4.code_blocks[0].result.final_answer == "A"
          and g5.checks[0]["action"] == "passive" and it5.code_blocks[0].result.final_answer == "A"
          and e5.locals["answer"]["ready"] is True and g5.note is None and g5.record()["prompts"] == 0)
    half = CG(ctx, True)
    half.after_turn(rs, NS(code_blocks=[block(calls=[ctx[2000:7000], ctx[9000:12000]], final="A")]), env_with())
    note = half.note
    generic = re.sub(r"\d+(\.\d+)?", "N", re.sub(r"context\[\d+:\d+\]", "R", note))
    tmpl = re.sub(r"\{ranges\}", "R, R, R", re.sub(r"\{pct:\.1f\}|\{seen\}|\{total\}", "N", ns["CG_NOTE"]))
    leaks = sum(ctx[i:i + 12] in note for i in range(0, len(ctx) - 12, 7))
    nr = len(re.findall(r"context\[\d+:\d+\]", note))
    check("G5 note: fixed text, numbers and ranges only, no context text, <= 5 ranges",
          generic == tmpl and leaks == 0 and nr == 3 and "context[12000:20000]" in note and "context[0:2000]" in note)
    ca = can.load("cqd1_analysis.py")
    ok6 = True
    for sd in range(5):
        c = ctx_text(15000, sd)
        rng = random.Random(sd)
        ps = [c[a:a + rng.randint(150, 4000)] for a in (rng.randrange(14000) for _ in range(4))] + ["noise " * 50]
        outs = ["\n" + c[a:a + 3000] for a in (rng.randrange(12000) for _ in range(2))]
        mine = ns["cg_coverage"](c, ps, outs)
        run = {"blocks": [{"calls": [{"prompt": p} for p in ps], "stdout": o[1:], "stderr": ""} for o in outs]}
        ref = ca.coverage(c, run)
        ok6 &= all(abs(mine[k] - ref[k]) < 1e-12 for k in ("cov_sub", "cov_out", "cov_any"))
    check("G6 gate coverage equals tools/cqd1_analysis.coverage on synthetic texts", ok6)
    import rlm.core.rlm as core
    from rlm.core.rlm import RLM
    o_turn, o_fmt = RLM._completion_turn, core.format_iteration
    with ns["coverage_gate"](ctx, True) as gg:
        inside = RLM._completion_turn is not o_turn and core.format_iteration is not o_fmt
        gg.note = "NOTE"
        m1 = core.format_iteration(NS(response="r", code_blocks=[]))
        m2 = core.format_iteration(NS(response="r", code_blocks=[]))
    with ns["coverage_gate"](None, True) as none:
        pass
    check("G7 coverage_gate patches and restores; note appended once as a user message; None context = no patch",
          inside and RLM._completion_turn is o_turn and core.format_iteration is o_fmt and none is None
          and m1[-1] == {"role": "user", "content": "NOTE"} and len(m1) == len(m2) + 1)
    # ---------------------------------------------------------------- rule, sensitivity, reproduction, guard
    gr = can.go_rule
    base = gr(0.01, 5.0, 0.5, 0.0)
    f1 = gr(0.04, 5.0, 0.5, 0.0)
    f2 = gr(0.01, -2.0, 0.5, 0.0)
    f3 = gr(0.01, 5.0, 0.5, -5.3)
    edge = gr(0.04, 5.0, 0.02, -5.0)
    check("R1 GO only when all hold; each condition fails alone; Holm (0.04 with T2 0.02 rejected); -5.0 passes c3",
          base["decision"] == "GO" and f1["decision"] == "STOP" and not f1["c1_T1_rejected_holm"] and f1["c2_T1_effect_positive"]
          and f2["decision"] == "STOP" and not f2["c2_T1_effect_positive"] and f2["c1_T1_rejected_holm"]
          and f3["decision"] == "STOP" and not f3["c3_codeqa_cf_minus_b2_ge_minus5"] and f3["c1_T1_rejected_holm"]
          and edge["decision"] == "GO" and gr(0.04, 5.0, 0.03, 0)["decision"] == "STOP"
          and can.holm({"T1": 0.025, "T2": 0.9}) == {"T1": True, "T2": False})
    sa = can.load("stepa_analysis.py")
    s40 = can.sensitivity(sa.exact_p)
    ds = can.load("def_sensitivity.py", pin=False)
    s25 = can.sensitivity(sa.exact_p, n=25)
    ref25 = ds.with_down(sa.exact_p)
    check("R2 sensitivity: 40 tasks need 6 (p <= 0.05) / 7 (p <= 0.025) in one direction; equals DEF's method at 25",
          s40["same_direction_min_k"] == {"0.025": 7, "0.05": 6}
          and [(r["min_up_p_le_0.025"], r["min_up_p_le_0.05"]) for r in s25["with_tasks_down"]]
          == [(r["min_up_for_p_le_0.025"], r["min_up_for_p_le_0.05"]) for r in ref25])
    rep = can.reproduce([k1, k2], data_path, can.load("cqd1_score.py"), can.cq_task_ids())
    check("R3 reproduction: S1 official 40.330 (primary), fully correct 38.125 (61/160); CodeQA 35.53 (27/76)", rep["ok"])
    from fractions import Fraction
    rng = random.Random(20261214)
    ok5 = all(can.exact_p_cont(D) == sa.exact_p(D) for D in
              ([rng.randint(-4, 4) for _ in range(40)] for _ in range(30)))
    vals = [0.75 ** k for k in range(1, 40)] + [1.0, 0.5, 7.8e-37, 1e-9]

    def brute(D):
        F = [abs(Fraction(x)) for x in D if x]
        T = abs(sum((Fraction(x) for x in D), Fraction(0)))
        import itertools
        return sum(abs(sum(sg * f for sg, f in zip(signs, F))) >= T
                   for signs in itertools.product((1, -1), repeat=len(F))) / 2 ** len(F)
    for _ in range(40):
        D = [rng.choice([1, -1]) * sum(rng.choice(vals) for _ in range(rng.randint(0, 3))) for _ in range(rng.randint(1, 12))]
        ok5 &= can.exact_p_cont(D) == brute(D)
    t0 = time.monotonic()
    p40 = can.exact_p_cont([0.75 ** k for k in range(1, 41)])
    secs40 = time.monotonic() - t0
    rows_a = {(t, s): {"score": 0.0} for t in ("a", "b") for s in can.SEEDS}
    rows_b = {(t, s): {"score": 0.5625 if t == "a" else 0.0} for t in ("a", "b") for s in can.SEEDS}
    pr5 = can.paired(rows_a, rows_b, ["a", "b"])
    pf5 = can.paired_fc(rows_a, rows_b, ["a", "b"], sa.exact_p)
    ok5 &= (0 < p40 <= 1 and abs(pr5["effect_points"] - 28.125) < 1e-9 and pr5["up"] == 1 and pf5["effect_points"] == 0
            and pf5["tied"] == 2)
    check("R5 official-score test: exact_p_cont = exact_p on integers, = enumeration on rationals; paired uses official", ok5)
    print(f"  40 distinct magnitudes: {secs40:.1f} s")
    pr = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "cg_analysis.py"), "--out", os.path.join(tempfile.mkdtemp(), "x")],
                        capture_output=True, text=True)
    check("R4 guard: RUN = False exits 3", pr.returncode == 3 and "NOT APPROVED" in pr.stderr)
    # ---------------------------------------------------------------- kernels
    texts = {k: cb.build(k) for k in cb.KERNELS}
    again = {k: cb.build(k) for k in cb.KERNELS}

    def diff(a, b):
        return [l for l in difflib.unified_diff(texts[a].splitlines(), texts[b].splitlines(), lineterm="", n=0)
                if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    d1, d2 = diff("cg-b2-oolong", "cg-cf-oolong"), diff("cg-b2-codeqa", "cg-cf-codeqa")
    import pyarrow.parquet as pq
    h40 = None
    with tempfile.TemporaryDirectory() as tmp:
        m = __import__("hg_build").load_text(texts["cg-b2-oolong"], tmp, "cg_runner_check")
        h40 = list(m.TASK_SETS["h40"])
    s1ctx = {}
    for p in SHARDS:
        for x in pq.read_table(p, columns=["id", "context_window_text", "question"], filters=[("id", "in", h40)]).to_pylist():
            s1ctx[x["id"]] = (x["context_window_text"], x["question"])
    data = {x["_id"]: x for x in json.load(open(data_path))}
    cqs = [data[t] for t in can.cq_task_ids()]
    leaks = 0
    for t in texts.values():
        leaks += sum(c[i:i + 200] in t for c, _ in s1ctx.values() for i in range(0, len(c) - 200, 9000))
        leaks += sum(q.strip() in t for _, q in s1ctx.values() if len(q.strip()) >= 12)
        leaks += sum(x["context"][i:i + 200] in t for x in cqs for i in range(0, len(x["context"]) - 200, 90000))
        leaks += sum(x[k].strip() in t for x in cqs for k in ("question", "choice_A", "choice_B", "choice_C", "choice_D")
                     if len(x[k].strip()) >= 12)
    ok_k1 = (all(texts[k] == again[k] for k in texts) and all(len(t.encode()) < cb.MAX_BYTES for t in texts.values())
             and len(s1ctx) == 40 and leaks == 0 and len(d1) == 6 and len(d2) == 6
             and all("CG_SESSION" in l or "CG_ARM = " in l or "unknown CG_SESSION" in l or "if session != " in l for l in d1 + d2))
    for k, t in texts.items():
        compile(t, k, "exec")
        print(f"  {k}: sha256 {hashlib.sha256(t.encode()).hexdigest()}, {len(t.encode())} bytes")
    check("K1 four kernels: identical rebuild, compile, < 1 MiB, pairs differ only in session lines, no dataset text", ok_k1)
    print(f"  differing lines b2/cf oolong {len(d1)}, codeqa {len(d2)}; text matches {leaks}")

    tdg.SCRIPTS["cover"] = (0, [tdg.code("parts = [context[i:i + 5000] for i in range(0, len(context), 5000)]\n"
                                         "r = llm_query_batched(parts)\nprint(len(r))"),
                                tdg.code("answer['content'] = 'done'\nanswer['ready'] = True")])

    def dry(kernel, ids, order, extra):
        mock = tdg.Mock(order=order)
        seen, keys = [], {}

        def spy(msgs):  # one script per task: keyed by the metadata message (holds the task's root prompt)
            seen.append(msgs)
            k = hashlib.sha256(json.dumps(msgs[:2], sort_keys=True).encode()).hexdigest()
            if k not in keys:
                keys[k] = order[min(len(keys), len(order) - 1)]
            return keys[k]
        mock.script_of = spy
        tmp = tempfile.mkdtemp(prefix="cgtest-")
        pk = os.path.join(tmp, "run_rlm.py")
        open(pk, "w").write(texts[kernel])
        out = os.path.join(tmp, "out")
        cmd = [sys.executable, "-I", pk, "--worker", "--base-url", f"http://127.0.0.1:{mock.port}/v1", "--model", "mock",
               "--out", out, "--deadline", str(time.time() + 10 ** 6), "--configs", "20000:1", "--depths", "1",
               "--arms", "L", "--only-run-ids", ",".join(ids), "--resume-glob", ""] + extra
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        res = os.path.join(out, "results.jsonl")
        rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
        if proc.returncode or len(rows) != len(ids):
            print(proc.stderr[-3000:])
        return proc, rows, seen

    sh = ["--task-set", "h40", "--oolong-parquet", ",".join(SHARDS)]
    t1, t2 = h40[0], h40[1]
    ids_cf = [f"oolong_{t1}_d1_L20000_s1_CF", f"oolong_{t2}_d1_L20000_s1_CF"]
    proc, rows, seen = dry("cg-cf-oolong", ids_cf, ["normal", "cover"], sh)
    gs = [r.get("coverage_gate") or {} for r in rows]
    ctx1 = s1ctx[t1][0]
    want_sys = gate_ns()[0]["cg_system_prompt"]({"prompt": ctx1}).format(custom_tools_section="")  # as the library sends it
    mine = [m for m in seen if f"with {len(ctx1)} total characters" in m[0]["content"]]
    sys_ok = bool(mine) and all(m[0]["content"] == want_sys for m in mine)
    meta_ok = all("Each sub-LLM call can handle roughly ~100k tokens at once." not in m[1]["content"] for m in seen)
    notes = [sum("Coverage check by the harness" in (x.get("content") or "") for x in m) for m in seen]
    ok2 = (proc.returncode == 0 and [r["run_id"] for r in rows] == ids_cf and all(r["status"] == "ok" and r["arm"] == "CF" for r in rows)
           and gs[0].get("prompts") == 2 and [c["action"] for c in gs[0]["checks"]] == ["prompted", "prompted", "accepted_cap"]
           and gs[1].get("prompts") == 0 and [c["action"] for c in gs[1]["checks"]] == ["accepted"] and gs[1]["checks"][0]["cov_any"] >= 0.9
           and rows[0]["response"] == "final 4" and sys_ok and meta_ok and max(notes) == 2 and all(r["guard_on"] for r in rows))
    print(f"  K2 parts: response matches {bool(rows) and rows[0].get('response') == 'final 4'}, system prompt {sys_ok}, "
          f"metadata sentence removed {meta_ok}, guard on {all(r.get('guard_on') for r in rows)}")
    check("K2 dry run cg-cf-oolong: prompted twice then accepted; covering task accepted; note, system prompt, metadata", ok2)
    print(f"  rows {len(rows)}, statuses {[r.get('status') for r in rows]}, prompts {[g.get('prompts') for g in gs]}, "
          f"root calls {len(seen)}, max notes seen in one call {max(notes) if notes else None}")
    ids_b2 = [f"oolong_{t1}_d1_L20000_s1_B2", f"oolong_{t2}_d1_L20000_s1_B2"]
    proc, rows, seen = dry("cg-b2-oolong", ids_b2, ["normal", "cover"], sh)
    gs = [r.get("coverage_gate") or {} for r in rows]
    ok3 = (proc.returncode == 0 and [r["run_id"] for r in rows] == ids_b2 and all(r["status"] == "ok" and r["arm"] == "B2" for r in rows)
           and all(g.get("prompts") == 0 and [c["action"] for c in g["checks"]] == ["passive"] and g["active"] is False for g in gs)
           and not any("Coverage check by the harness" in (x.get("content") or "") for m in seen for x in m))
    check("K3 dry run cg-b2-oolong: passive records, no prompt, rows ok", ok3)
    first = can.cq_task_ids()[0]
    ids_cq = [f"codeqa_{first}_d1_L20000_s1_CF"]
    proc, rows, seen = dry("cg-cf-codeqa", ids_cq, ["normal"], ["--task-set", "codeqa", "--no-score", "--codeqa-json", data_path])
    gs = [r.get("coverage_gate") or {} for r in rows]
    ok4 = (proc.returncode == 0 and len(rows) == 1 and rows[0]["status"] == "ok" and rows[0]["gold"] == "" and rows[0]["arm"] == "CF"
           and gs[0].get("prompts") == 2 and gs[0]["checks"][-1]["action"] == "accepted_cap")
    check("K4 dry run cg-cf-codeqa: prompted twice, accepted, no gold", ok4)
    print(f"  gate seconds per check {[c.get('secs') for c in gs[0].get('checks', [])]}")
    print(f"{sum(RES)}/{len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
