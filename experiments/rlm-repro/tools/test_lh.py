"""Tests of "Labelling helper in the REPL" (option A; registered 2026-12-02): tools/lh_build.py, the label_lines function of the built
runner, tools/lh_analysis.py and tools/lh_cost.py. Synthetic items and labels only; the mock dry runs read the local 16K
shard for the task (as tools/test_kb.py) and print nothing from it.

B1  builder: the paragraph of arm H (<= 350 characters, no braces, no label name of the task's label set); the final H
    prompt = version 26's d1 prompt (5,357 characters, unchanged) + "\n\n" + the paragraph; the runner compiles, is
    below 1 MiB and builds twice byte-identical.
B2  session lh-a: 170 run ids = 160 H (40 tasks x 4 seeds, suffix _H) + 10 d1 (version 26's ids) of LH_D1_SAMPLE, each
    right before the H run of its pair; arms ["lib", "H"]; cap 41,400 s. LH_D1_SAMPLE = lh_sample() of the question
    types recomputed from the shard: 10 distinct pairs, 2 per type, the second from another task when the type has one.
U1  label_lines with a recording llm_query_batched: one batched call; batches of 10 in first-occurrence order of the
    distinct items; prompts = tools/sf_prepare.r1_prompt with the R1-keyed template and the given labels; numbering 1..k;
    one label per item in input order, duplicates share the label; None for a missing, unknown or ambiguous line; labels
    returned as given (case, several words); records (items, unique, batches, None, error replies).
U2  edge cases: an empty list makes no sub-call; a string, an empty or duplicate label list are refused (recorded);
    an "Error..." reply gives None for its items and is counted; a line break inside an item is sent as a space.
U3  the template equals kernel_labelcheck/sf_templates.json "r1_template" (local file); the runner's parser equals
    tools/sf_analysis.parse_r1 with tools/strategy_analysis.parse_label on synthetic replies.
M1  mock dry run (tools/lh_mock_openai.py; one worker) of lh-a on the first sampled pair, as d1 then H:
    rows ok with run ids <id> / <id>_H and arms lib / H; d1's root requests carry version 26's d1 prompt, H's carry
    it + the paragraph; in H the REPL has label_lines and its result equals the mock's rule through the parser; both
    refusals and the empty call behave; every sub-call is one R1-keyed prompt of <= 10 numbered items (3 prompts for
    25 distinct items); the row's label_lines counts; in d1 the REPL has no label_lines and the row has no such fields.
M2  mock dry run of lh-a on a pair outside the sample: <id>_H, arm H (the run list is the --only-run-ids override
    of the test; the session's own list is checked in B2).
A1  tools/lh_analysis.py on synthetic rows: decision (GO only when the primary test is rejected with H above d1),
    label_lines use and None share, errors, the "label_lines" strategy group, the session-drift count.
C1  tools/lh_cost.py: one session of 170 runs; upper bound below the cap and the cap below 12 h.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_lh.py
"""
import glob, hashlib, importlib.machinery, importlib.util, json, math, os, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
SHARD = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "validation-00003-of-00009.parquet")
results = []


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def check(name, cond):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name)


lh = load("lh_build", os.path.join(HERE, "lh_build.py"))
kb = lh.load_kb_build()
cbb = kb.load_cb_build()
rlm_p, add = kb.library_prompts(cbb)
fin, lib = lh.final_prompt(rlm_p, add)
texts = {v: lh.build_text(v) for v in lh.VARIANTS}
runner = load("runner_cb", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
labels_task = sorted(l.lower() for l in runner.oracle_label_set(SHARD, "trec_coarse"))

# B1
g = lh.LH_GUIDANCE
check("B1 paragraph <= 350 characters, no braces, no label name of the task's label set",
      len(g) <= 350 and "{" not in g and "}" not in g
      and not any(w in g.lower() for l in labels_task for w in {l, l.split()[0]}))
check("B1 final H prompt = version 26's d1 prompt (5,357 characters) + blank line + the paragraph",
      len(lib) == 5357 and fin == lib + "\n\n" + g and len(fin) == 5357 + 2 + len(g))
sizes = {v: len(t.encode()) for v, t in texts.items()}
check("B1 the runner compiles (in build_text), is below 1 MiB and builds twice byte-identical",
      lh.VARIANTS == ("lh-a",) and all(s < 1 << 20 for s in sizes.values())
      and all(lh.build_text(v) == t for v, t in texts.items()))

# B2
mods = {}
with tempfile.TemporaryDirectory() as tmp:
    for v, t in texts.items():
        p = os.path.join(tmp, f"runner_{v}.py")
        open(p, "w").write(t)
        mods[v] = load(f"runner_{v.replace('-', '_')}", p)
pa, ca, aa = mods["lh-a"].lh_session_phases("lh-a")
ids_a = pa[0]["only"]
samp = [tuple(x) for x in lh.LH_D1_SAMPLE]
h_ids = [x for x in ids_a if x.endswith("_H")]
d_ids = [x for x in ids_a if not x.endswith("_H")]
ok = len(ids_a) == 170 and len(set(ids_a)) == 170 and len(h_ids) == 160 and aa == ["lib", "H"] and ca == lh.CAP_S
ok = ok and sorted(d_ids) == sorted(f"oolong_{t}_d1_L20000_s{s}" for t, s in samp) and pa[0]["out"] == "lh"
ok = ok and all(ids_a[ids_a.index(x) + 1] == x + "_H" for x in d_ids) and pa[0]["depths"] == "1"
ok = ok and sorted({x.split("_")[1] for x in h_ids}) == sorted(str(t) for t in kb.KB_HALVES["kb-1"] + kb.KB_HALVES["kb-2"])
check("B2 session lh-a: 170 run ids = 160 H + the 10 sampled d1 runs (version 26's ids), each right before its pair's H "
      "run; arms lib, H; output lh/; cap 41,400 s", ok)
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
import pyarrow.parquet as pq
ids40 = sorted(kb.KB_HALVES["kb-1"] + kb.KB_HALVES["kb-2"])
shrows = {x["id"]: x for x in pq.read_table(SHARD, columns=["id", "task", "question", "answer_type"],
                                            filters=[("id", "in", ids40)]).to_pylist()}
kinds = {t: sra.scope_rule(shrows[t]["question"], shrows[t]["task"], shrows[t]["answer_type"], labels_task)["kind"] for t in ids40}
per = {}
for t, s in samp:
    per.setdefault(kinds[t], []).append((t, s))
ok = lh.lh_sample(kinds) == lh.LH_D1_SAMPLE and len(set(samp)) == 10 and sorted(per) == sorted(set(kinds.values()))
ok = ok and all(len(v) == 2 for v in per.values())
ok = ok and all(v[0][0] != v[1][0] for k, v in per.items() if sum(x == k for x in kinds.values()) > 1)
check("B2 LH_D1_SAMPLE = lh_sample() of the question types recomputed from the shard: 10 distinct pairs, 2 per type "
      "(" + ", ".join(f"{k} {len(v)}" for k, v in sorted(per.items())) + "), the second from another task where possible", ok)

# U1, U2 (the function of the built runner)
rm = mods["lh-a"]
sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
sfa = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
stra = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
mock = load("lh_mock_openai", os.path.join(HERE, "lh_mock_openai.py"))
tj_path = os.path.join(HERE, "..", "kernel_labelcheck", "sf_templates.json")
tj = json.load(open(tj_path)) if os.path.exists(tj_path) else {"r1_template": None}


class Rec:
    def __init__(self, reply=mock.reply_for):
        self.calls, self.reply = [], reply

    def __call__(self, prompts):
        self.calls.append(list(prompts))
        return [self.reply(p) for p in prompts]


def expected(items, labels):
    """Labels the mock's rule implies through the parser (None for codes 0, 1 and 5)."""
    out = {}
    for q in dict.fromkeys(items):
        code, lab = mock.rule(" ".join(q.split()), labels)
        out[q] = None if code in (0, 1, 5) else lab
    return [out[q] for q in items]


items = eval(mock.ITEMS_EXPR)
L = mock.LABELS
rm._LH_CALLS.clear()
rec = Rec()
res = rm.make_label_lines(rec)(items, L)
uniq = list(dict.fromkeys(items))
batches = [uniq[i:i + 10] for i in range(0, len(uniq), 10)]
tpl_ok = tj["r1_template"] == lh.LH_R1_TEMPLATE
want_prompts = [sfp.r1_prompt({"r1_template": lh.LH_R1_TEMPLATE}, L, [" ".join(q.split()) for q in b]) for b in batches]
check("U1 one llm_query_batched call; batches of 10 distinct items in first-occurrence order; prompts = sf_prepare.r1_prompt "
      "with the R1-keyed template and the given labels",
      len(rec.calls) == 1 and rec.calls[0] == want_prompts and [len(b) for b in batches] == [10, 10, 5])
check("U1 numbering 1..k in each prompt",
      all([l.split(". ", 1)[0] for l in p.split("\n\n")[1].split("\n")] == [str(i) for i in range(1, len(b) + 1)]
          for p, b in zip(rec.calls[0], batches)))
want = expected(items, L)
codes = {mock.rule(" ".join(q.split()), L)[0] for q in uniq}
check("U1 one label per item in input order, duplicates share their label, None for missing / unknown / two labels, "
      "labels as given (the synthetic items cover format codes " + ",".join(map(str, sorted(codes))) + ")",
      res == want and len(res) == len(items) and None in res and any(x is not None for x in res)
      and all(x is None or x in L for x in res) and len(codes) >= 6)
r0 = rm._LH_CALLS[-1]
check("U1 records: items 33, unique 25, batches 3, None counts, no error reply",
      r0 == {"items": 33, "unique": 25, "batches": 3, "none_unique": sum(want[items.index(q)] is None for q in uniq),
             "none_items": sum(x is None for x in want), "error_replies": 0, "refused": 0})
rec2 = Rec()
f2 = rm.make_label_lines(rec2)
e = f2([], ["a", "b"])
ok = e == [] and rec2.calls == []
for bad_items, bad_labels, exc in (("text", ["a", "b"], TypeError), (["x"], [], TypeError), (["x"], "ab", TypeError),
                                   (["x"], ["a", "A"], ValueError), (["x"], ["a", " "], ValueError)):
    try:
        f2(bad_items, bad_labels)
        ok = False
    except exc:
        ok = ok and rm._LH_CALLS[-1]["refused"] == 1
check("U2 an empty list makes no sub-call; a string, an empty label list, a string of labels, duplicate or blank labels "
      "are refused and recorded", ok and rec2.calls == [])
rec3 = Rec(lambda p: "Error: sub-call failed")
r3 = rm.make_label_lines(rec3)(["one item", "two item"], ["a", "b"])
check("U2 an 'Error...' reply gives None for its items and is counted",
      r3 == [None, None] and rm._LH_CALLS[-1]["error_replies"] == 1 and rm._LH_CALLS[-1]["none_items"] == 2)
rec4 = Rec()
rm.make_label_lines(rec4)(["line one\nline two"], ["a", "b"])
check("U2 a line break inside an item is sent as a space", "1. line one line two\n" in rec4.calls[0][0])

# U3
check("U3 the runner's template equals kernel_labelcheck/sf_templates.json r1_template", tpl_ok)
corpus = [mock.reply_for(p) for p in want_prompts]
corpus += ["1: blue\n2: BLUE\n2: red fox", "**1**: green-ish\n3) delta", "1. category: blue\n2 - answer is red", "",
           "1: red fox and blue\n2: **blue** (not red fox)\n3: label = delta value", "10: blue\n11: blue", "x: blue"]
low = [x.lower() for x in L]
ok = all(rm.lh_parse_r1(r, n, low) == sfa.parse_r1(r, n, low, stra.parse_label) for r in corpus for n in (1, 3, 10))
low_t = labels_task
ok = ok and all(rm.lh_parse_r1(r, 10, low_t) == sfa.parse_r1(r, 10, low_t, stra.parse_label)
                for r in ["\n".join(f"{i}: {low_t[i % len(low_t)]}" for i in range(1, 11)), "1: " + low_t[0] + " or " + low_t[1]])
check("U3 the runner's parser equals sf_analysis.parse_r1 + strategy_analysis.parse_label on synthetic replies "
      "(arbitrary labels and the task's label set)", ok)


# M1, M2 mock dry runs
def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def run_worker(runner_path, mod, out, only):
    os.makedirs(out, exist_ok=True)
    port = free_port()
    log = os.path.join(out, "mock_requests.jsonl")
    env = {**os.environ, "MOCK_LOG": log}
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "lh_mock_openai.py"), str(port),
                            os.path.join(out, "seen.json")], env=env)
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        mod.OUT = __import__("pathlib").Path(out)
        cmd = mod.worker_cmd(mod.PHASES[0], sys.executable, runner_path, f"http://127.0.0.1:{port}/v1", mod.MODELS[0][1],
                             time.time() + 10 ** 6)
        cmd = [cmd[0], "-I"] + cmd[1:] + ["--only-run-ids", ",".join(only), "--oolong-parquet", SHARD, "--resume-glob", ""]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        open(os.path.join(out, "worker_stderr.txt"), "w").write(proc.stderr[-4000:])
    finally:
        srv.terminate()
        srv.wait(10)
    res = glob.glob(os.path.join(out, mod.PHASES[0]["out"], "results.jsonl"))
    rows = [json.loads(l) for l in open(res[0])] if res else []
    reqs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    return proc.returncode, rows, reqs


def stdout_of(out, phase_out, run_id):
    f = glob.glob(os.path.join(out, phase_out, "trajectories", run_id, "*.jsonl"))
    tr = [json.loads(l) for l in open(f[0])] if f else []
    return "\n".join((cb.get("result") or {}).get("stdout") or "" for it in tr[1:] for cb in it.get("code_blocks") or [])


sig = lambda s: (hashlib.sha256(s.encode()).hexdigest()[:16], len(s))
with tempfile.TemporaryDirectory() as tmp:
    t0, s0 = lh.LH_D1_SAMPLE[0]
    base = f"oolong_{t0}_d1_L20000_s{s0}"
    p = os.path.join(tmp, "runner_lha1.py")
    open(p, "w").write(texts["lh-a"])
    m1 = load("runner_lha1_m", p)
    code, rows, reqs = run_worker(p, m1, os.path.join(tmp, "b1"), [base, base + "_H"])
    root = [q for q in reqs if q["kind"] == "root"]
    subs = [q["prompt"] for q in reqs if q["kind"] == "sub"]
    seq = [(q["system_sha"], q["system_chars"]) for q in root]
    first_h = seq.index(sig(fin)) if sig(fin) in seq else -1
    ok = code == 0 and [r["run_id"] for r in rows] == [base, base + "_H"] and [r["arm"] for r in rows] == ["lib", "H"]
    ok = ok and all(r["status"] == "ok" for r in rows) and first_h > 0
    ok = ok and set(seq[:first_h]) == {sig(lib)} and set(seq[first_h:]) == {sig(fin)}
    check("M1 lh-a mock dry run on a sampled pair: d1 then H, rows ok, ids <id> / <id>_H, arms lib / H; d1 root requests "
          "carry version 26's d1 prompt, H's carry it + the paragraph", ok)
    so_h = stdout_of(os.path.join(tmp, "b1"), "lh", base + "_H")
    so_d = stdout_of(os.path.join(tmp, "b1"), "lh", base)
    got = next((json.loads(l[len("LH_RESULT "):]) for l in so_h.splitlines() if l.startswith("LH_RESULT ")), None)
    check("M1 in H the REPL has label_lines; its result equals the mock's rule through the parser; both refusals and the "
          "empty call behave",
          "HAS_TOOL True" in so_h and got == expected(items, L) and "REFUSED_STR" in so_h and "REFUSED_DUP" in so_h
          and "EMPTY []" in so_h)
    ok = len(subs) == 3 and all(mock.R1_HEAD.match(s) for s in subs) and sorted(subs) == sorted(want_prompts)
    check("M1 every sub-call is one R1-keyed prompt of <= 10 numbered items: 3 prompts for 25 distinct items, equal to "
          "sf_prepare.r1_prompt (requests are concurrent, so compared as a set)", ok)
    rh = rows[1] if len(rows) == 2 else {}
    ok = rh.get("label_lines_calls") == 4 and rh.get("label_lines_items") == 33 and rh.get("label_lines_unique") == 25
    ok = ok and rh.get("label_lines_batches") == 3 and rh.get("label_lines_refused") == 2
    ok = ok and rh.get("label_lines_none_items") == sum(x is None for x in expected(items, L))
    ok = ok and rh.get("subcalls_completed") == 3 and rh.get("subcalls_failed") == 0
    check("M1 H row: label_lines calls 4, items 33, distinct 25, batches 3, refused 2, None items as expected; 3 sub-calls "
          "completed", ok)
    check("M1 in d1 the REPL has no label_lines and the row has no label_lines fields",
          "HAS_TOOL False" in so_d and len(rows) == 2 and not any(k.startswith("label_lines") for k in rows[0]))
    t1, s1 = next((t, s) for t in ids40 for s in (1, 2, 3, 4) if (t, s) not in samp)
    base2 = f"oolong_{t1}_d1_L20000_s{s1}"
    p = os.path.join(tmp, "runner_lha2.py")
    open(p, "w").write(texts["lh-a"])
    m2 = load("runner_lha2_m", p)
    code2, rows2, _ = run_worker(p, m2, os.path.join(tmp, "a"), [base2 + "_H"])
    check("M2 lh-a mock dry run on a pair outside the sample: <id>_H runs as arm H, ok, label_lines used (the "
          "session list itself is checked in B2)",
          code2 == 0 and [(r["run_id"], r["arm"], r["status"]) for r in rows2] == [(base2 + "_H", "H", "ok")]
          and rows2[0].get("label_lines_calls") == 4)

# A1 (analysis functions)
la = load("lh_analysis", os.path.join(HERE, "lh_analysis.py"))
check("A1 decision: GO only if the primary test is rejected with H above d1",
      la.decide({"effect_fc_points": 5.0}, 1)[0] == "GO" and la.decide({"effect_fc_points": -5.0}, 1)[0] == "STOP"
      and la.decide({"effect_fc_points": 5.0}, 0)[0] == "STOP")
rows_syn = [{"label_lines_calls": 2, "label_lines_items": 30, "label_lines_none_items": 3},
            {"label_lines_calls": 0, "label_lines_items": 0, "label_lines_none_items": 0},
            {"label_lines_calls": 1, "label_lines_items": 10, "label_lines_none_items": 1}]
check("A1 label_lines use: runs with a call 2 of 3; None share 4 of 40 items",
      la.helper_use(rows_syn) == {"runs": 3, "runs_with_call": 2, "items": 40, "none_items": 4, "none_share_pct": 10.0})
err_syn = [{"label_lines_refused": 2, "label_lines_error_replies": 0}, {"label_lines_refused": 0, "label_lines_error_replies": 3}, {}]
check("A1 label_lines errors: refused calls 2 in 1 run, error replies 3 in 1 run",
      la.helper_errors(err_syn) == {"refused_calls": 2, "runs_with_refused_call": 1, "error_replies": 3, "runs_with_error_reply": 1})
check("A1 strategy group 'label_lines' first only when a call held >= 1 item",
      la.main_with_helper({"label_lines_items": 5}, "per_question") == "label_lines"
      and la.main_with_helper({"label_lines_items": 0, "label_lines_calls": 2}, "per_question") == "per_question"
      and la.main_with_helper({}, "no_subcall") == "no_subcall")
sr = {("t1", "1"): {"score": 1.0}, ("t2", "3"): {"score": 0.2}, ("t3", "2"): {"score": 1.0}}
rf = {("t1", "1"): {"score": 1.0}, ("t2", "3"): {"score": 1.0}, ("t3", "2"): {"score": 1.0}, ("t4", "1"): {"score": 0.0}}
check("A1 session drift: 3 sampled pairs found, 2 with the same fully correct status", la.drift(sr, rf) == (3, 2))

# C1 (cost)
lc = load("lh_cost", os.path.join(HERE, "lh_cost.py"))
est = lc.estimate()
check("C1 cost: one session of 170 runs; the upper bound below the cap (41,400 s) and the cap below 12 h",
      est["runs"] == 170 and est["point_s"] < est["upper_s"] < lh.CAP_S < 12 * 3600)

bad = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
