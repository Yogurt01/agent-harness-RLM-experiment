"""Tests of "Harness-labelled context" (registered 2026-12-04): tools/hl_prepare.py, tools/hl_build.py, the built runner (label
field, "unknown", data entry in the prompt, d1 unchanged), tools/hl_analysis.py and tools/hl_cost.py. Synthetic text in
the unit tests; the checks on the real windows and the mock dry runs read the local 16K shard and the replay replies and
print counts only.

B1  the entry line: <= 200 characters, no braces, no word of the task's label names; the final HL prompt (the library's
    build_rlm_system_prompt with custom_tools) = version 26's d1 prompt (5,357 characters, 64ba1c0e...) with only the
    custom-tools section inserted at the empty slot (character 1,333); the runner is built on the lh-a runner of version
    29, compiles, is below 1 MiB and builds twice byte-identical.
B2  session hl-a: 170 run ids = 160 <id>_d1_L20000_s<seed>_HL (40 h40 tasks x seeds 1-4) + the 10 d1 ids of
    LH_D1_SAMPLE, each d1 right before its pair's HL run; arms ["lib", "HL"]; output hl/; cap = tools/hl_cost.py's cap,
    below 12 h.
B3  codes: 2 windows x 388 codes from "012345u", keyed by the sha256 of the windows' unlabelled text in the shard;
    unknown 43 + 48 = 91 (tools/hl_prepare.py).
U1  hl_label_context on synthetic text: every data line ends with " || Label: <label>" (label order = sorted
    case-insensitively, header spelling kept), code "u" -> "unknown"; other lines unchanged; refused (None, ok 0) for an
    unknown window, a missing or inconsistent header, a different number of data lines, a line already labelled, or a
    bad code.
U2  on the real windows: 388 labelled lines each, unknown 43 and 48, 6 labels by the header rule; the unlabelled text
    is recovered by removing the field (nothing else changed).
M1  mock dry run (tools/hl_mock_openai.py; one worker) of one sampled pair, d1 then HL: both rows ok (arms lib, HL); the
    d1 root requests carry version 26's d1 prompt unchanged and the HL requests the final HL prompt; in the REPL, HL sees
    388 lines with the field (unknown as expected, <= 7 distinct values) and label_field = " || Label: "; d1 sees 0 lines
    with the field and no label_field; row fields hl_label_ok 1, hl_lines 388; one "label check" line in worker.log,
    none in a prompt.
M2  the same pair with the window's codes cut by one (test only): HL row status infra_error, hl_label_ok 0, log ok=0.
A1  hl_analysis: decide; infra (a row without hl_label_ok 1 -> invalid); uses_field; main_with_field; root_chars;
    agrees / agreement (the runner's scorer with the harness-only answer as gold; None without one).
C1  tools/hl_cost.py: 170 runs; point < upper < cap < 12 h; cap = hl_build.CAP_S.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_hl.py
"""
import glob, hashlib, importlib.machinery, importlib.util, json, os, re, socket, subprocess, sys, tempfile, time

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
hb = load("hl_build", os.path.join(HERE, "hl_build.py"))
fin, lib, section, at = hb.final_prompt()
text = hb.build_text("hl-a")
codes = hb.codes()
runner = load("runner_cb", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
labels_task = sorted(l.lower() for l in runner.oracle_label_set(SHARD, "trec_coarse"))

# B1
line = hb.entry_line()
words = {w for l in labels_task for w in {l, l.split()[0]}}
check("B1 entry line <= 200 characters, no braces, no word of the task's label names",
      len(line) <= 200 and "{" not in line and "}" not in line
      and not any(re.search(r"\b" + re.escape(w) + r"\b", line.lower()) for w in words))
a0, a1 = lib.index("Available in the REPL:\n"), lib.index("REPL outputs over")
check("B1 final HL prompt = version 26's d1 prompt (5,357 characters) with only the custom-tools section inserted at "
      "character 1,333",
      len(lib) == 5357 and sha(lib).startswith("64ba1c0e") and fin == lib[:at] + section + lib[at:] and at == 1333
      and a0 < at < a1 and section == "\n6. Custom tools and data available in the REPL:\n" + line
      and len(fin) == 5357 + len(section))
check("B1 the runner holds the entry, the final prompt's sha256 and the codes; built on version 29's lh-a runner; "
      "compiles; below 1 MiB; two builds byte-identical; EXPECTED empty (draft) or equal",
      json.dumps(hb.HL_DESCRIPTION) in text and json.dumps(sha(fin)) in text and "def hl_check_prompt" in text
      and all(json.dumps(c) in text for c in codes.values()) and len(text.encode()) < 1 << 20
      and hb.build_text("hl-a") == text and hb.EXPECTED.get("hl-a") in (None, sha(text))
      and sha(hb.load_lh_build().build_text("lh-a")) == hb.LH_A_SHA256)

# B2
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "runner_hla.py")
    open(p, "w").write(text)
    mod = load("runner_hla", p)
ph, cap, arms = mod.hl_session_phases("hl-a")
ids = ph[0]["only"]
lhb = hb.load_lh_build()
tasks40 = sorted(mod.TASK_SETS["h40"])
hcost = load("hl_cost", os.path.join(HERE, "hl_cost.py")).estimate()
d1_ids = [f"oolong_{t}_d1_L20000_s{s}" for t, s in lhb.LH_D1_SAMPLE]
ok = len(ids) == 170 and sum(i.endswith("_HL") for i in ids) == 160 and sorted(i for i in ids if not i.endswith("_HL")) == sorted(d1_ids)
ok = ok and all(ids[ids.index(i) + 1] == i + "_HL" for i in d1_ids) and len(tasks40) == 40
ok = ok and {i for i in ids if i.endswith("_HL")} == {f"oolong_{t}_d1_L20000_s{s}_HL" for t in tasks40 for s in (1, 2, 3, 4)}
ok = ok and arms == ["lib", "HL"] and ph[0]["out"] == "hl" and cap == hb.CAP_S == hcost["cap_s"] < 12 * 3600
ok = ok and mod.PHASES == ph and mod.LH_D1_ARMS == ["lib", "HL"] and mod.M8B_SESSION == "hl-a"
check("B2 session hl-a: 160 HL ids (40 tasks x 4 seeds) + 10 d1 ids of LH_D1_SAMPLE, each d1 right before its pair; arms "
      "lib, HL; output hl/; cap = hl_cost cap < 12 h", ok)

# B3
import pyarrow.parquet as pq
win = {}
for x in pq.read_table(SHARD, columns=["id", "context_window_id", "context_window_text"],
                       filters=[("id", "in", tasks40)]).to_pylist():
    win.setdefault(x["context_window_id"], x["context_window_text"])
check("B3 codes: 2 windows x 388 from '012345u', keyed by the sha256 of the windows' unlabelled text; unknown 91",
      len(win) == 2 and sorted(codes) == sorted(sha(t) for t in win.values())
      and all(len(c) == 388 and set(c) <= set("012345u") for c in codes.values())
      and sorted(c.count("u") for c in codes.values()) == [43, 48])

# U1 synthetic
hdr = "Synthetic header with 3 categories: 'Alpha', 'beta', 'Gamma Ray'."
data = [f"Date: Jan 0{i}, 2020 || User: {i} || Instance: synthetic item {i}" for i in range(1, 6)]
syn = "\n".join([hdr, ""] + data + ["", "Synthetic trailer."])
cb = {sha(syn): "0u21u"}
out, f = mod.hl_label_context(syn, cb)
want = [hdr, ""] + [d + " || Label: " + lab for d, lab in zip(data, ["Alpha", "unknown", "Gamma Ray", "beta", "unknown"])] + ["", "Synthetic trailer."]
ok = out == "\n".join(want) and f == {"hl_label_ok": 1, "hl_lines": 5, "hl_unknown": 2, "hl_context_chars": len(out)}
bad_cases = [(syn, {}), (syn.replace("3 categories", "4 categories"), {sha(syn.replace("3 categories", "4 categories")): "0u21u"}),
             (syn, {sha(syn): "0u21"}), (syn, {sha(syn): "0u29u"}),
             (syn + "\nx || Label: y", {sha(syn + "\nx || Label: y"): "0u21u"})]
ok = ok and all(mod.hl_label_context(t, c)[0] is None and mod.hl_label_context(t, c)[1]["hl_label_ok"] == 0 for t, c in bad_cases)
check("U1 synthetic: field at the end of every data line (sorted case-insensitively, header spelling), 'u' -> unknown, other "
      "lines unchanged; refused for unknown window, bad header, line count, already labelled, bad code", ok)

# U2 real windows (counts only)
ok = True
for t in win.values():
    out, f = mod.hl_label_context(t)
    labs = mod.hl_label_set(t)
    ok = ok and f["hl_label_ok"] == 1 and f["hl_lines"] == 388 and labs is not None and len(labs) == 6
    ok = ok and out.replace(" || Label: unknown", "") .count(" || Label: ") == 388 - f["hl_unknown"]
    ok = ok and re.sub(r" \|\| Label: [^\n]*", "", out) == t and out.count(" || Label: ") == 388
check("U2 real windows: 388 labelled lines each, unknown 43 / 48, 6 labels by the header rule; removing the field gives "
      "the unlabelled text back", ok and sorted(mod.hl_label_context(t)[1]["hl_unknown"] for t in win.values()) == [43, 48])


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
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "hl_mock_openai.py"), str(port),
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
    f = glob.glob(os.path.join(out, "hl", "trajectories", run_id, "*.jsonl"))
    tr = [json.loads(l) for l in open(f[0])] if f else []
    return "\n".join((cb.get("result") or {}).get("stdout") or "" for it in tr[1:] for cb in it.get("code_blocks") or [])


def counts(so):
    a = next((l.split()[1:] for l in so.splitlines() if l.startswith("HL_COUNTS ")), None)
    b = next((l.split()[1] for l in so.splitlines() if l.startswith("HL_FIELD ")), None)
    return (list(map(int, a)) if a else None), b


sig = lambda s: (sha(s)[:16], len(s))
t0, s0 = lhb.LH_D1_SAMPLE[0]
rid_d1 = f"oolong_{t0}_d1_L20000_s{s0}"
rid_hl = rid_d1 + "_HL"
wtext = pq.read_table(SHARD, columns=["id", "context_window_text"], filters=[("id", "=", t0)]).to_pylist()[0]["context_window_text"]
unk = codes[sha(wtext)].count("u")
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "runner_hl1.py")
    open(p, "w").write(text)
    m1 = load("runner_hl1_m", p)
    code, rows, reqs, wlog = run_worker(p, m1, os.path.join(tmp, "m1"), [rid_d1, rid_hl])
    by = {r["run_id"]: r for r in rows}
    root = [q for q in reqs if q["kind"] == "root"]
    check("M1 mock dry run: two rows ok (d1 arm lib, then HL arm HL); root requests carry either the unchanged d1 prompt or "
          "the final HL prompt, both seen",
          code == 0 and [(r["run_id"], r["arm"], r["status"]) for r in rows] == [(rid_d1, "lib", "ok"), (rid_hl, "HL", "ok")]
          and {(q["system_sha"], q["system_chars"]) for q in root} == {sig(fin), sig(lib)})
    c_hl, f_hl = counts(stdout_of(os.path.join(tmp, "m1"), rid_hl))
    c_d1, f_d1 = counts(stdout_of(os.path.join(tmp, "m1"), rid_d1))
    n_lines = wtext.count("\n") + 1
    check("M1 REPL: HL context has 388 lines with the field, unknown as expected, <= 7 distinct values, label_field = ' || "
          "Label: '; d1 context has 0 such lines and no label_field",
          c_hl is not None and c_hl[0] == n_lines and c_hl[1] == 388 and c_hl[2] == unk and c_hl[3] <= 7
          and f_hl == "True" and c_d1 is not None and c_d1[0] == n_lines and c_d1[1] == 0 and f_d1 == "None")
    r = by.get(rid_hl, {})
    check("M1 HL row: hl_label_ok 1, hl_lines 388, hl_unknown as expected; d1 row has no hl fields; one label-check line in "
          "worker.log, none in a prompt",
          r.get("hl_label_ok") == 1 and r.get("hl_lines") == 388 and r.get("hl_unknown") == unk
          and "hl_label_ok" not in by.get(rid_d1, {}) and wlog.count("label check: data lines labelled=388") == 1
          and "label check" not in json.dumps(reqs))
    # M2: codes cut by one for this window (test only)
    bad = text.replace(json.dumps(codes[sha(wtext)]), json.dumps(codes[sha(wtext)][:-1]), 1)
    p2 = os.path.join(tmp, "runner_hl2.py")
    open(p2, "w").write(bad)
    m2 = load("runner_hl2_m", p2)
    code2, rows2, _, wlog2 = run_worker(p2, m2, os.path.join(tmp, "m2"), [rid_hl])
    r2 = rows2[0] if rows2 else {}
    check("M2 codes cut by one: HL row status infra_error, hl_label_ok 0; log line ok=0",
          bad != text and code2 == 0 and r2.get("status") == "infra_error" and r2.get("hl_label_ok") == 0 and "ok=0" in wlog2)

# A1
ha = load("hl_analysis", os.path.join(HERE, "hl_analysis.py"))
check("A1 decide: not rejected -> STOP; rejected with HL below -> STOP; rejected with HL above -> GO",
      ha.decide({"effect_fc_points": 5}, False)[0] == "STOP" and ha.decide({"effect_fc_points": -5}, True)[0] == "STOP"
      and ha.decide({"effect_fc_points": 5}, True)[0] == "GO")
check("A1 infra: all rows labelled -> valid; one row without hl_label_ok 1 or with infra_error -> invalid; no row -> invalid",
      ha.infra([{"hl_label_ok": 1, "status": "ok"}] * 3)[0] and not ha.infra([{"hl_label_ok": 1}, {"hl_label_ok": 0}])[0]
      and not ha.infra([{"hl_label_ok": 1, "status": "infra_error"}])[0] and not ha.infra([])[0])
check("A1 uses_field / main_with_field / root_chars",
      ha.uses_field("x.split(' || Label: ')") and ha.uses_field("label_field") and not ha.uses_field("print('Label: x')")
      and ha.main_with_field("y = label_field", "other") == "label_field" and ha.main_with_field("", "other") == "other"
      and ha.root_chars([{"prompt": [{"content": "abc"}, {"content": "de"}], "response": "f"}]) == 6)

sc = runner.oolong_synth_score
check("A1 agrees / agreement: scored with the harness answer as gold; None without a harness answer; per-scope counts",
      ha.agrees("The answer is: more common than", "more common than", "ANSWER_TYPE.COMPARISON", sc) is True
      and ha.agrees("The answer is: less common than", "more common than", "ANSWER_TYPE.COMPARISON", sc) is False
      and ha.agrees("Answer: 7", "7", "ANSWER_TYPE.NUMERIC", sc) is True and ha.agrees("Answer: 8", "7", "ANSWER_TYPE.NUMERIC", sc) is False
      and ha.agrees("x", None, "ANSWER_TYPE.NUMERIC", sc) is None
      and ha.agreement([("comparison", True), ("comparison", False), ("count_one", True), ("label_independent", None)], ha.GROUPS)
      == {"comparison": {"runs": 2, "with_harness_answer": 2, "agree": 1}, "all": {"runs": 4, "with_harness_answer": 3, "agree": 2}})

# C1
check("C1 cost: 170 runs; point < upper < cap < 12 h; cap = hl_build.CAP_S",
      hcost["runs"] == 170 and hcost["point_s"] < hcost["upper_s"] < hcost["cap_s"] < 12 * 3600 and hcost["cap_s"] == hb.CAP_S)

bad_n = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad_n)} of {len(results)} PASS")
sys.exit(1 if bad_n else 0)
