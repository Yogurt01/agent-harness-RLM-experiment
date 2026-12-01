"""Tests of "keyed batches with a root" (DRAFT 2026-11-28, revised 2026-11-29 and 2026-12-02: arms d1 and K in the same
sessions; arm C removed): tools/kb_build.py and tools/kb_analysis.py on synthetic data
(made-up labels "alpha", "beta", "gamma", made-up questions; no dataset text, no model text).

B1 builder: both variants build and compile on top of version 26's runner (sha256 checked inside build_text); the two
   differ only in the KB_SESSION line; every edit is present once; KB_D1_ARMS is assigned once at module level, by the
   session block, and kb_session_phases gives ["lib", "K"], 160 run ids (the session's 20 tasks x 4 seeds x d1 and K),
   depth 1 only, outputs kb / kb2, the cap; the halves are disjoint and cover the 40 tasks.
B2 kb_system_prompt (extracted from the built runner, run against the pinned library text): the final prompt is the
   library's depth-1 prompt + "\\n\\n" + the guidance and has the registered sha256; a changed library text aborts.
B3 guidance: no label names of the synthetic set, no braces; 613 characters (500 + the priority sentence of
   2026-12-02); only arm K has guidance; it ends with the priority sentence.
B4 kb_halves: stratified alternation continued across question types, independent of the input order; on the real
   shard the question types give KB_HALVES (20 / 20; compare_two 10 / 11, count_one 6 / 6).
A1 is_numbered_batch: numbered item lines, bullets (not numbered), one item only, numbering on non-item lines.
A2 use_condition thresholds; complete_tasks excludes a task with a missing seed in any arm.
A3 decide (primary not rejected; rejected with K below d1; GO); readings up / down / none.
A4 signed_errors.
A5 tests on synthetic rows: K above d1 in 10 tasks -> primary rejected under Holm, GO; equal arms -> STOP.
A8 subcall_tokens: input + output tokens summed over the completed sub-calls' usage summaries.
A6 main refuses an existing --out and a pinned file that differs (exit 2, nothing written).
A7 group_tasks: comparison (compare_two, argmax, argmin) and count_one; label_independent in neither.
M1 mock dry run (tools/test_cb.run_worker, the mock server, the local 16K shard): the built kb-1 runner runs the
   first task of its half, seed 1, in arms d1 and K (one worker, d1 first), and version 26's cb-full-d1 runner runs the
   same task and seed; rows, run ids and arms; the new d1's root system prompt equals version 26's d1 prompt and K's
   equals it + the guidance (sha256 prefix and length logged by the mock); metadata message and seed as d1.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_kb.py
"""
import ast, contextlib, hashlib, importlib.machinery, importlib.util, io, os, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def check(name, cond):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")


kb = load("kb_build", os.path.join(HERE, "kb_build.py"))
ka = load("kb_analysis", os.path.join(HERE, "kb_analysis.py"))
sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
da = load("decomposition_analysis", os.path.join(HERE, "decomposition_analysis.py"))

# B1
tK, tC = kb.build_text("kb-1"), kb.build_text("kb-2")
dl = [(a, b) for a, b in zip(tK.splitlines(), tC.splitlines()) if a != b]
tree = ast.parse(tK)
top = [n for n in tree.body if isinstance(n, ast.Assign)]
assigns = [n for n in top for t in n.targets if isinstance(t, ast.Tuple) and any(getattr(e, "id", None) == "KB_D1_ARMS"
                                                                                for e in t.elts)
           or getattr(t, "id", None) == "KB_D1_ARMS"]
fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "kb_session_phases")
hv = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "KB_HALVES")
H = kb.KB_HALVES
ns = {"TASK_SETS": {"h40": sorted(H["kb-1"] + H["kb-2"])}}
exec(compile(ast.Module(body=[hv, fn], type_ignores=[]), "x", "exec"), ns)
ph1, cap1, arms1 = ns["kb_session_phases"]("kb-1")
ph2, _, arms2 = ns["kb_session_phases"]("kb-2")
want = lambda half: sorted(f"oolong_{t}_d1_L20000_s{s}{a}" for t in half for s in (1, 2, 3, 4) for a in ("", "_K"))
ns_bad = {"TASK_SETS": {"h40": list(range(40))}}
exec(compile(ast.Module(body=[hv, fn], type_ignores=[]), "x", "exec"), ns_bad)
try:
    ns_bad["kb_session_phases"]("kb-1")
    refused = False
except ValueError:
    refused = True
check("B1 builder: both variants compile, differ only in KB_SESSION; edits once; KB_D1_ARMS assigned once at module "
      "level; phases: depth 1, 160 run ids (20 tasks x 4 seeds x d1, K), ['lib', 'K'], outputs kb / kb2, cap; halves a "
      "partition of the 40 tasks (else refused)",
      dl == [('KB_SESSION = "kb-1"', 'KB_SESSION = "kb-2"')] and len(tK.splitlines()) == len(tC.splitlines())
      and all(tK.count(new) == 1 for new in (kb.K2_NEW, kb.K3A_NEW, kb.K3B_NEW, kb.K4A_NEW, kb.K4B_NEW))
      and len(assigns) == 1 and arms1 == arms2 == ["lib", "K"] and cap1 == kb.CAP_S
      and sorted(ph1[0]["only"]) == want(H["kb-1"]) and sorted(ph2[0]["only"]) == want(H["kb-2"])
      and len(H["kb-1"]) == len(H["kb-2"]) == 20 and not set(H["kb-1"]) & set(H["kb-2"])
      and ph1[0]["depths"] == "1" and ph1[0]["out"] == "kb" and ph2[0]["out"] == "kb2" and refused
      and ns["KB_HALVES"] == H)

# B2
cbb = kb.load_cb_build()
rlm_p, add = kb.library_prompts(cbb)
fake = types.ModuleType("rlm.utils.prompts")
fake.RLM_SYSTEM_PROMPT, fake.ORCHESTRATOR_ADDENDUM = rlm_p, add
for name in ("rlm", "rlm.utils"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["rlm.utils.prompts"] = fake
keep = [n for n in tree.body if (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) in
                                 ("KB_GUIDANCE", "KB_FINAL_SHA256")) or (isinstance(n, ast.FunctionDef)
                                                                         and n.name == "kb_system_prompt")]
ns2 = {}
exec(compile(ast.Module(body=keep, type_ignores=[]), "x", "exec"), ns2)
pk = ns2["kb_system_prompt"]("K").format(custom_tools_section="")
lib = rlm_p.format(custom_tools_section="") + "\n\n" + add
fake.ORCHESTRATOR_ADDENDUM = add + " changed"
try:
    ns2["kb_system_prompt"]("K")
    aborted = False
except RuntimeError:
    aborted = True
fake.ORCHESTRATOR_ADDENDUM = add
check("B2 kb_system_prompt: library depth-1 prompt + blank line + guidance, registered sha256; a changed library "
      "text aborts the run",
      pk == lib + "\n\n" + kb.KB_GUIDANCE["K"] and hashlib.sha256(pk.encode()).hexdigest() == ns2["KB_FINAL_SHA256"]["K"]
      and aborted and list(ns2["KB_FINAL_SHA256"]) == ["K"])

# B3
g = kb.KB_GUIDANCE
check("B3 guidance: no synthetic label names, no braces, 613 characters ending with the priority sentence, only arm K",
      not any(w in g["K"].lower() for w in ("alpha", "beta", "gamma")) and "{" not in g["K"] and len(g["K"]) == 613
      and g["K"].endswith(" For this labelling, these small numbered prompts replace the advice above to pack each "
                          "prompt close to capacity.") and list(g) == ["K"])

# B4
syn = {1: "a", 2: "a", 3: "a", 4: "b", 5: "b", 6: "c"}
h1 = kb.kb_halves(syn)
h2 = kb.kb_halves(dict(reversed(list(syn.items()))))
order = lambda k: sorted((t for t in syn if syn[t] == k), key=lambda t: kb.sha(f"{kb.KB_SALT}\x1f{t}"))
joint = order("a") + order("b") + order("c")
import pyarrow.parquet as pq
SHARDS = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")
sra_ = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
run_ = load("runner_kinds", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
P = sra_.load_shards(SHARDS)["data/validation-00003-of-00009.parquet"]
h40 = run_.TASK_SETS["h40"]
rows_ = {x["id"]: x for x in pq.read_table(P, columns=["id", "question", "task", "answer_type"],
                                           filters=[("id", "in", h40)]).to_pylist()}
labs = sorted(l.lower() for l in run_.oracle_label_set(P, "trec_coarse"))
kinds = {t: sra_.scope_rule(rows_[t]["question"], rows_[t]["task"], rows_[t]["answer_type"], labs)["kind"] for t in h40}
from collections import Counter
cnt = {s: Counter(kinds[t] for t in kb.KB_HALVES[s]) for s in kb.VARIANTS}
check("B4 kb_halves: alternation across types, input order irrelevant; the real question types give KB_HALVES",
      h1 == h2 == {"kb-1": sorted(joint[0::2]), "kb-2": sorted(joint[1::2])} and len(h1["kb-1"]) == 3
      and kb.kb_halves(kinds) == kb.KB_HALVES and cnt["kb-1"]["compare_two"] == 10 and cnt["kb-2"]["compare_two"] == 11
      and cnt["kb-1"]["count_one"] == cnt["kb-2"]["count_one"] == 6)

# A1
QS = ["Where did the imaginary parade start this year?", "Which invented river flows past the paper town?",
      "How tall is the pretend tower near the square?"]


class T0:
    questions = sorted(QS)

    def hits(self, text):
        return sorted(i for i, q in enumerate(self.questions) if q in text)


T, allq = T0(), set(QS)
f = lambda p: ka.is_numbered_batch(p, T.hits, T.questions, allq, da.item_lines)
check("A1 numbered batches: numbered item lines yes; bullets no; one item no; numbers on non-item lines no",
      f("Label:\n1. " + QS[0] + "\n2. " + QS[1] + "\n3) " + QS[2]) == (1, 3)
      and f("Label:\n- " + QS[0] + "\n- " + QS[1])[0] == 0 and f("1. " + QS[0])[0] == 0
      and f("1. intro\n2. rules\n" + QS[0] + "\n" + QS[1])[0] == 0)

# A2
flags = {("t1", "1"): 1, ("t1", "2"): 1, ("t2", "1"): 1, ("t3", "3"): 1, ("t3", "4"): 1}
full = {(t, s): {"score": 1.0} for t in ("t1", "t2") for s in "1234"}
part = {k: v for k, v in full.items() if k != ("t2", "3")}
ok, ex = ka.complete_tasks({"K": full, "d1": part})
check("A2 use condition (2 of 3 tasks reach 2 seeds; met only when the minimum is 2) and task exclusion",
      ka.use_condition(flags, ["t1", "t2", "t3"]) == (2, 0) and ok == ["t1"] and ex == ["t2"])
ka.USE_MIN_TASKS, keep_min = 2, ka.USE_MIN_TASKS
check("A2b use condition met at the minimum", ka.use_condition(flags, ["t1", "t2", "t3"]) == (2, 1))
ka.USE_MIN_TASKS = 5

# A3
up, down = {"effect_fc_points": 5.0}, {"effect_fc_points": -5.0}
check("A3 decide: primary not rejected, rejected with K below d1, GO; readings",
      ka.decide(up, 0) == ("STOP", "primary test not rejected under Holm") and "below" in ka.decide(down, 1)[1]
      and ka.decide(up, 1)[0] == "GO" and ka.reading(ka.TESTS[0], up, 0).startswith("NOT DETECTED")
      and ka.reading(ka.TESTS[0], down, 1).startswith("DETECTED DECREASE")
      and ka.reading(ka.TESTS[1], up, 1).startswith("DETECTED INCREASE") and ka.PRIMARY == ka.TESTS[0])

# A4
check("A4 signed errors", ka.signed_errors([("alpha", "beta"), ("alpha", "alpha"), ("gamma", "beta")],
                                           ["alpha", "beta", "gamma"]) == [-1, 2, -1])

# A5
tasks = [f"t{i:02d}" for i in range(12)]
mk = lambda f: {(t, s): {"score": f(i, s)} for i, t in enumerate(tasks) for s in "1234"}
kk = mk(lambda i, s: 1.0 if i < 10 or s == "1" else 0.0)
cc = mk(lambda i, s: 1.0 if s == "1" else 0.0)
res = {ka.TESTS[0]: sa.compare(cc, kk, tasks), ka.TESTS[1]: sa.compare(cc, kk, tasks)}
rej = lca.holm({n: v["p_exact"] for n, v in res.items()}, ka.ALPHA)
same = sa.compare(cc, cc, tasks)
check("A5 K above d1 in 10 of 12 tasks: primary rejected under Holm, GO; equal arms: not rejected, STOP",
      res[ka.TESTS[0]]["tasks_up"] == 10 and rej[ka.TESTS[0]] == 1 and ka.decide(res[ka.TESTS[0]], rej[ka.TESTS[0]])[0] == "GO"
      and same["p_exact"] == 1.0 and ka.decide(same, 0)[0] == "STOP")

# A8
calls = [{"usage_summary": {"model_usage_summaries": {"m": {"total_input_tokens": 10, "total_output_tokens": 3}}}},
         {"usage_summary": {"model_usage_summaries": {"m": {"total_input_tokens": 5, "total_output_tokens": None}}}},
         {"prompt": "no usage"}]
check("A8 subcall_tokens: input + output over the usage summaries; missing values count 0",
      ka.subcall_tokens(calls) == 18 and ka.subcall_tokens([]) == 0)

# A6
with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, "o.txt")
    open(out, "w").write("x")
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        c1 = ka.main(["--shards", "x", "--out", out])
        old = dict(ka.PINNED)
        ka.PINNED = {**old, "tools/stepa_analysis.py": "0" * 64}
        out2 = os.path.join(tmp, "o2.txt")
        c2 = ka.main(["--shards", "x", "--out", out2])
        ka.PINNED = old
    check("A6 refusals: existing --out; a pinned file that differs (exit 2, nothing written)",
          c1 == 2 and c2 == 2 and not os.path.exists(out2) and "pinned" in buf.getvalue())

# A7
gk = {"t1": "compare_two", "t2": "count_one", "t3": "argmax", "t4": "label_independent", "t5": "argmin"}
check("A7 group_tasks: comparison = compare_two + argmax + argmin; count_one; label_independent in neither",
      ka.group_tasks(gk, ["t1", "t2", "t3", "t4", "t5"]) == {"comparison": ["t1", "t3", "t5"], "count_one": ["t2"]})

# M1 mock dry run of the built runners (tools/test_cb.run_worker; the mock server replaces the model; local shard)
SHARD = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "validation-00003-of-00009.parquet")
tcb = load("test_cb", os.path.join(HERE, "test_cb.py"))
cbb = kb.load_cb_build()
with tempfile.TemporaryDirectory() as tmp:
    t0 = kb.KB_HALVES["kb-1"][0]
    base_id = f"oolong_{t0}_d1_L20000_s1"
    path = os.path.join(tmp, "runner_kb1.py")
    open(path, "w").write(tK)
    mod = load("runner_kb1", path)
    code, rows, reqs = tcb.run_worker(path, mod, os.path.join(tmp, "kb1"), [base_id, base_id + "_K"], SHARD,
                                      {"MOCK_LOG_MSG1": "1"})
    path = os.path.join(tmp, "runner_d1.py")
    open(path, "w").write(cbb.build_text("cb-full-d1"))
    modd = load("runner_d1", path)
    modd.PHASES = [{**modd.PHASES[0], "depths": "1"}]
    code_d, rows_d, reqs_d = tcb.run_worker(path, modd, os.path.join(tmp, "d1"), [base_id], SHARD, {"MOCK_LOG_MSG1": "1"})
    fin_k = (rlm_p + "\n\n" + add.replace("{", "{{").replace("}", "}}") + "\n\n" + kb.KB_GUIDANCE["K"]) \
        .format(custom_tools_section="")
    sig_k = (hashlib.sha256(fin_k.encode()).hexdigest()[:16], len(fin_k))
    sig_d = (hashlib.sha256(lib.encode()).hexdigest()[:16], len(lib))
    root = [q for q in reqs if q["kind"] == "root"]
    root_d = [q for q in reqs_d if q["kind"] == "root"]
    seq = [(q["system_sha"], q["system_chars"]) for q in root]
    first_k = seq.index(sig_k) if sig_k in seq else -1
    ok = code == 0 and code_d == 0 and [r["run_id"] for r in rows] == [base_id, base_id + "_K"]
    ok = ok and [r["arm"] for r in rows] == ["lib", "K"] and all(r["status"] == "ok" for r in rows + rows_d)
    ok = ok and [r["run_id"] for r in rows_d] == [base_id] and rows_d[0]["arm"] == "lib" and mod.KB_D1_ARMS == ["lib", "K"]
    ok = ok and first_k > 0 and set(seq[:first_k]) == {sig_d} and set(seq[first_k:]) == {sig_k}
    ok = ok and all(q["msg1"] == root_d[0]["msg1"] and q["seed"] == root_d[0]["seed"] for q in (root[0], root[first_k]))
    ok = ok and {(q["system_sha"], q["system_chars"]) for q in root_d} == {sig_d} and len(lib) == 5357
    ok = ok and [(q["system_sha"], q["system_chars"]) for q in root[:first_k]] == [(q["system_sha"], q["system_chars"])
                                                                                  for q in root_d]
    check("M1 mock dry run: the kb-1 runner runs the first task of its half, seed 1, as d1 then K (one worker); version "
          "26's d1 runner the same run; rows ok with run ids <id> / <id>_K and arms lib / K; the new d1's root requests "
          "carry version 26's d1 system prompt (5,357 characters), K's carry it + the guidance; the same metadata "
          "message and seed as version 26's d1", ok)

bad = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
