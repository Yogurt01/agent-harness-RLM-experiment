"""Tests of "Helper compliance pilot" (registered 2026-12-03): tools/hc_build.py, the built runner (custom-tools entry, presence
check), tools/hc_analysis.py and tools/hc_cost.py. Synthetic items and labels only; the mock dry runs read the local 16K
shard for the task (as tools/test_lh.py) and print nothing from it.

B1  the description: no braces, no word of the task's label names; the example <= 300 characters, with invented items and
    labels; the final H2 prompt (the library's build_rlm_system_prompt with custom_tools) = version 26's d1 prompt with
    only the custom-tools section inserted at the empty slot, directly after the list of REPL functions; the runner is
    built on the lh-a runner of version 29, compiles, is below 1 MiB and builds twice byte-identical.
B2  session hc-p: 24 run ids <id>_d1_L20000_s1_H2 of the comparison tasks recomputed from the shard (compare_two 21,
    argmax 1, argmin 2); arms ["H2"]; output hc/; cap = tools/hc_cost.py's cap, below 12 h.
M1  mock dry run (tools/lh_mock_openai.py, unchanged; one worker) of one H2 run: row ok, arm H2; the root requests carry
    the final H2 prompt; the REPL has label_lines and its result equals the mock's rule through the parser; refusals and
    the empty call behave; 3 R1-keyed sub-calls; label_lines counts; presence fields 1 / 1; one presence line in
    worker.log ("listed through custom_tools=1, bound in the REPL namespace=1"), none in the prompt.
M2  the same with the binding removed from the built text (test only): the presence line says bound=0, the row has
    status infra_error and label_lines_present 0.
U1  hc_presence_fields: no REPL or any REPL without the helper -> infra_error; all REPLs with it -> present.
A1  hc_analysis.gate: 12 of 24 runs with a call -> PROPOSE A FULL RUN, 11 -> STOP; a refused call counts as a call; a
    missing, skipped or helper-missing run -> INVALID (infrastructure).
C1  tools/hc_cost.py: 24 runs; point < upper < cap < 12 h; cap = hc_build.CAP_S.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_hc.py
"""
import glob, hashlib, importlib.machinery, importlib.util, json, os, re, socket, subprocess, sys, tempfile, time
from collections import Counter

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


sha = lambda s: hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()
hc = load("hc_build", os.path.join(HERE, "hc_build.py"))
fin, lib, section, at = hc.final_prompt()
text = hc.build_text("hc-p")
runner = load("runner_cb", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
labels_task = sorted(l.lower() for l in runner.oracle_label_set(SHARD, "trec_coarse"))
mock = load("lh_mock_openai", os.path.join(HERE, "lh_mock_openai.py"))

# B1
d = hc.HC_DESCRIPTION
words = {w for l in labels_task for w in {l, l.split()[0]}}
check("B1 description: no braces, no word of the task's label names; example <= 300 characters, invented labels "
      "(not the task's)",
      "{" not in d and "}" not in d and not any(re.search(r"\b" + re.escape(w) + r"\b", d.lower()) for w in words)
      and len(hc.HC_EXAMPLE) <= 300 and d == hc.HC_CORE + " " + hc.HC_PRIORITY + " " + hc.HC_EXAMPLE
      and not any(x in labels_task for x in ("fruit", "vehicle")))
a0 = lib.index("Available in the REPL:\n")
a1 = lib.index("REPL outputs over")
check("B1 final H2 prompt = version 26's d1 prompt (5,357 characters) with only the custom-tools section inserted at the "
      "empty slot (character 1,333), after the list of REPL functions and before 'REPL outputs over'",
      len(lib) == 5357 and sha(lib).startswith("64ba1c0e") and fin == lib[:at] + section + lib[at:] and at == 1333
      and a0 < at < a1 and section == "\n6. Custom tools and data available in the REPL:\n- `label_lines`: " + d
      and len(fin) == 5357 + len(section))
check("B1 the runner holds the description and the final prompt's sha256 (hc_check_prompt)",
      json.dumps(d) in text and json.dumps(sha(fin)) in text and "def hc_check_prompt" in text)
check("B1 the runner is built on version 29's lh-a runner, compiles (in build_text), is below 1 MiB, builds twice "
      "byte-identical and equals the pinned sha256 (EXPECTED)",
      hc.VARIANTS == ("hc-p",) and len(text.encode()) < 1 << 20 and hc.build_text("hc-p") == text
      and hc.EXPECTED.get("hc-p") == sha(text)
      and sha(hc.load_lh_build().build_text("lh-a")) == hc.LH_A_SHA256)

# B2
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "runner_hcp.py")
    open(p, "w").write(text)
    mod = load("runner_hcp", p)
ph, cap, arms = mod.hc_session_phases("hc-p")
ids = ph[0]["only"]
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
kb = hc.load_lh_build().load_kb_build()
import pyarrow.parquet as pq
ids40 = sorted(kb.KB_HALVES["kb-1"] + kb.KB_HALVES["kb-2"])
shrows = {x["id"]: x for x in pq.read_table(SHARD, columns=["id", "task", "question", "answer_type"],
                                            filters=[("id", "in", ids40)]).to_pylist()}
kinds = {t: sra.scope_rule(shrows[t]["question"], shrows[t]["task"], shrows[t]["answer_type"], labels_task)["kind"] for t in ids40}
comp = sorted(t for t in ids40 if kinds[t] in ("compare_two", "argmax", "argmin"))
hcost = load("hc_cost", os.path.join(HERE, "hc_cost.py")).estimate()
ok = ids == [f"oolong_{t}_d1_L20000_s1_H2" for t in comp] == [f"oolong_{t}_d1_L20000_s1_H2" for t in sorted(hc.HC_TASKS)]
ok = ok and dict(Counter(kinds[t] for t in comp)) == {"compare_two": 21, "argmax": 1, "argmin": 2} and arms == ["H2"]
ok = ok and ph[0]["out"] == "hc" and ph[0]["configs"] == "20000:1" and ph[0]["depths"] == "1" and cap == hc.CAP_S == hcost["cap_s"]
ok = ok and mod.PHASES == ph and mod.LH_D1_ARMS == ["H2"] and mod.M8B_SESSION == "hc-p"
check("B2 session hc-p: 24 run ids <id>_d1_L20000_s1_H2 of the comparison tasks recomputed from the shard (compare_two 21, "
      "argmax 1, argmin 2); arms H2; output hc/; cap = hc_cost cap", ok)


# M1, M2 mock dry runs
def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def run_worker(runner_path, m, out, only):
    os.makedirs(out, exist_ok=True)
    port = free_port()
    log = os.path.join(out, "mock_requests.jsonl")
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "lh_mock_openai.py"), str(port),
                            os.path.join(out, "seen.json")], env={**os.environ, "MOCK_LOG": log})
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        m.OUT = __import__("pathlib").Path(out)
        cmd = m.worker_cmd(m.PHASES[0], sys.executable, runner_path, f"http://127.0.0.1:{port}/v1", m.MODELS[0][1],
                           time.time() + 10 ** 6)
        cmd = [cmd[0], "-I"] + cmd[1:] + ["--only-run-ids", ",".join(only), "--oolong-parquet", SHARD, "--resume-glob", ""]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        open(os.path.join(out, "worker_stderr.txt"), "w").write(proc.stderr[-4000:])
    finally:
        srv.terminate()
        srv.wait(10)
    res = glob.glob(os.path.join(out, m.PHASES[0]["out"], "results.jsonl"))
    rows = [json.loads(l) for l in open(res[0])] if res else []
    reqs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    wl = os.path.join(out, m.PHASES[0]["out"], "worker.log")
    return proc.returncode, rows, reqs, open(wl).read() if os.path.exists(wl) else ""


def stdout_of(out, run_id):
    f = glob.glob(os.path.join(out, "hc", "trajectories", run_id, "*.jsonl"))
    tr = [json.loads(l) for l in open(f[0])] if f else []
    return "\n".join((cb.get("result") or {}).get("stdout") or "" for it in tr[1:] for cb in it.get("code_blocks") or [])


def expected(items, labels):
    out = {}
    for q in dict.fromkeys(items):
        code, lab = mock.rule(" ".join(q.split()), labels)
        out[q] = None if code in (0, 1, 5) else lab
    return [out[q] for q in items]


sig = lambda s: (sha(s)[:16], len(s))
items, L = eval(mock.ITEMS_EXPR), mock.LABELS
rid = ids[0]
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "runner_hc1.py")
    open(p, "w").write(text)
    m1 = load("runner_hc1_m", p)
    code, rows, reqs, wlog = run_worker(p, m1, os.path.join(tmp, "m1"), [rid])
    root = [q for q in reqs if q["kind"] == "root"]
    subs = [q["prompt"] for q in reqs if q["kind"] == "sub"]
    check("M1 mock dry run: one row, ok, run id <id>_H2, arm H2; every root request carries the final H2 prompt",
          code == 0 and [(r["run_id"], r["arm"], r["status"]) for r in rows] == [(rid, "H2", "ok")]
          and root and {(q["system_sha"], q["system_chars"]) for q in root} == {sig(fin)})
    so = stdout_of(os.path.join(tmp, "m1"), rid)
    got = next((json.loads(l[len("LH_RESULT "):]) for l in so.splitlines() if l.startswith("LH_RESULT ")), None)
    check("M1 the REPL has label_lines; its result equals the mock's rule through the parser; refusals and the empty call "
          "behave", "HAS_TOOL True" in so and got == expected(items, L) and "REFUSED_STR" in so and "REFUSED_DUP" in so
          and "EMPTY []" in so)
    check("M1 3 sub-calls, each one R1-keyed prompt of <= 10 numbered items",
          len(subs) == 3 and all(mock.R1_HEAD.match(s) for s in subs))
    r = rows[0] if rows else {}
    check("M1 row: label_lines calls 4, items 33, distinct 25, batches 3, refused 2; presence fields 1 / 1",
          r.get("label_lines_calls") == 4 and r.get("label_lines_items") == 33 and r.get("label_lines_unique") == 25
          and r.get("label_lines_batches") == 3 and r.get("label_lines_refused") == 2 and r.get("label_lines_present") == 1
          and r.get("label_lines_repls") == 1 and "infra_error" not in r)
    line = "helper check: label_lines listed through custom_tools=1, bound in the REPL namespace=1"
    check("M1 one presence line in worker.log, and the check is not in the prompt",
          wlog.count(line) == 1 and "helper check" not in json.dumps(reqs))
    # M2: binding removed (test only)
    bad = text.replace('        self.globals["label_lines"] = f\n', "        pass\n", 1)
    p2 = os.path.join(tmp, "runner_hc2.py")
    open(p2, "w").write(bad)
    m2 = load("runner_hc2_m", p2)
    code2, rows2, _, wlog2 = run_worker(p2, m2, os.path.join(tmp, "m2"), [rid])
    r2 = rows2[0] if rows2 else {}
    check("M2 binding removed: presence line bound=0; row status infra_error, label_lines_present 0",
          bad != text and code2 == 0 and "listed through custom_tools=1, bound in the REPL namespace=0" in wlog2
          and r2.get("status") == "infra_error" and r2.get("label_lines_present") == 0)

# U1
check("U1 hc_presence_fields: no REPL or a REPL without the helper -> infra_error; all with it -> present",
      mod.hc_presence_fields([])["status"] == "infra_error" and mod.hc_presence_fields([1, 0])["status"] == "infra_error"
      and mod.hc_presence_fields([1]) == {"label_lines_present": 1, "label_lines_repls": 1})

# A1
ha = load("hc_analysis", os.path.join(HERE, "hc_analysis.py"))
T = list(range(24))
mk = lambda n, extra=None: [{"run_id": i, "label_lines_present": 1, "status": "ok",
                             "label_lines_calls": 1 if k < n else 0, **(extra or {})}
                            for k, i in enumerate(ha.expected_ids(T))]
rows12, rows11 = mk(12), mk(11)
refused = mk(11)
refused[20].update(label_lines_calls=1, label_lines_refused=1)
miss = mk(20)[:-1]
skip = mk(20)
skip[3]["status"] = "skipped_budget"
gone = mk(20)
gone[5].update(label_lines_present=0, status="infra_error")
check("A1 gate: 12 of 24 -> PROPOSE A FULL RUN; 11 -> STOP; a refused call counts; missing, skipped or helper-missing "
      "-> INVALID",
      ha.gate(rows12, T)[0].startswith("PROPOSE") and ha.gate(rows11, T)[0].startswith("STOP")
      and ha.gate(refused, T)[0].startswith("PROPOSE") and all(ha.gate(x, T)[0].startswith("INVALID") for x in (miss, skip, gone)))

# C1
check("C1 cost: 24 runs; point < upper < cap < 12 h; cap = hc_build.CAP_S",
      hcost["runs"] == 24 and hcost["point_s"] < hcost["upper_s"] < hcost["cap_s"] < 12 * 3600 and hcost["cap_s"] == hc.CAP_S)

bad_n = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad_n)} of {len(results)} PASS")
sys.exit(1 if bad_n else 0)
