"""Checks of the clean depth-0 baseline before any GPU run (family "clean baseline"; PROPOSED 2026-11-25). Local, no
network; the mock server replaces the model. Prints PASS / FAIL lines with aggregates only (hashes, lengths, counts).

  A  builder: every variant builds from the registered runner of 5015be1 with exactly the edits E0-E5 (reverting them
     gives the source back), the variants differ only in the CB_SESSION line, the sha256 equal the pinned EXPECTED
  B  constants of each loaded variant (model, 32768, R9 off, client timeout 600 s, no thinking control, cap, phase,
     run lists) and the worker's run order (simulated with its own loop): per task and seed L, L0, then d1
  C  arm L0's system prompt with the installed library (d04208a): registered sha256 and length; no sub-call term left
     (L0_FORBIDDEN), while arm L's prompt (sha256 prefix 64ba1c0e5543f4f4, 5,357 characters) has them; L0 equals L with
     exactly the listed passages deleted (everything else byte-identical); the metadata sentence removed; a changed
     library text aborts the run
  D  the REPL of arm L0: no sub-call function in its globals before and after a code block; a call gives a NameError
     that subcall_name_errors counts; a function the model defines itself works; the patch is undone on exit
  E  mock dry run (the built cb-main runner's own worker command, the mock server, the local 16K shard): one L, one L0
     and one d1 run of the first task; L and d1 rows and request bodies identical to those of the registered 5015be1
     runner; the L0 request carries the L0 system prompt and a metadata message without the sentence; the L0 row records
     0 sub-calls, the NameError counts and a score
  F  tools/cb_prepare.py rebuilds tools/cb_runs.json exactly
  G  tools/cb_analysis.py dry runs: stand-ins reproduce the recorded numbers; incomplete data, a failed determinism
     check and a bad --full are refused with the registered exit codes
  H  tools/cb_cost.py: every check passes

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_cb.py --shard <validation-00003-of-00009.parquet> --out <new
      scratch folder>
"""
import argparse, glob, hashlib, importlib.util, json, os, re, shutil, socket, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FAILS, NAMES = [], []
L_SHA_PREFIX, L_LEN = "64ba1c0e5543f4f4", 5357


def check(name, ok):
    NAMES.append(name)
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(m)
    return m


def H(s):
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run_worker(runner_path, mod, out, only, shard, env_extra=None):
    os.makedirs(out, exist_ok=True)
    port = free_port()
    log = os.path.join(out, "mock_requests.jsonl")
    env = {**os.environ, "MOCK_LOG": log, "MOCK_LOG_BODY": "1", **(env_extra or {})}
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_openai.py"), str(port),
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
        cmd = [cmd[0], "-I"] + cmd[1:] + ["--only-run-ids", ",".join(only), "--oolong-parquet", shard,
                                          "--resume-glob", ""]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        code = proc.returncode
        open(os.path.join(out, "worker_stderr.txt"), "w").write(proc.stderr[-4000:])
    finally:
        srv.terminate()
        srv.wait(10)
    res = glob.glob(os.path.join(out, mod.PHASES[0]["out"], "results.jsonl"))
    rows = [json.loads(l) for l in open(res[0])] if res else []
    reqs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    return code, rows, reqs


def norm_row(x):
    y = {k: v for k, v in x.items() if k != "wall_secs"}
    if isinstance(y.get("traceback"), str):
        y["traceback"] = re.sub(r'File "[^"]*run_rlm\.py", line \d+', 'File "run_rlm.py", line N', y["traceback"])
    return y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("--out exists")
    os.makedirs(a.out)
    b = load("cb_build", os.path.join(HERE, "cb_build.py"))

    # ---------------------------------------------------------------- A
    src = b.source_text()
    texts = {v: b.build_text(v) for v in b.VARIANTS}
    check("A1 every variant's sha256 equals the pinned EXPECTED value",
          all(H(texts[v]) == b.EXPECTED.get(v) for v in b.VARIANTS))
    t = texts["cb-main"]
    rev = t
    for old, new in ((b.E5_ANCHOR, b.E5_ANCHOR + b.block_e5()), (b.E4_OLD, b.E4_NEW), (b.E3_OLD, b.E3_NEW),
                     (b.E2_OLD, b.E2_NEW), (b.E1_ANCHOR, b.block_e1(b.L0_FINAL_SHA256) + b.E1_ANCHOR), (b.E0_OLD, b.E0_NEW)):
        rev = rev.replace(new, old, 1) if rev.count(new) == 1 else None
        if rev is None:
            break
    check("A2 reverting the edits E5..E0 of cb-main gives the registered runner of 5015be1 byte for byte", rev == src)
    diff_lines = lambda x, y: sum(1 for p, q in zip(x.splitlines(), y.splitlines()) if p != q)
    check("A3 the variants differ from cb-main in exactly one line (CB_SESSION)",
          all(diff_lines(texts[v], t) == 1 and len(texts[v].splitlines()) == len(t.splitlines()) for v in b.VARIANTS
              if v != "cb-main"))

    # ---------------------------------------------------------------- B
    paths, mods = {}, {}
    for v in b.VARIANTS:
        paths[v] = os.path.join(a.out, f"runner_{v}.py")
        open(paths[v], "w").write(texts[v])
        mods[v] = load("runner_" + v.replace("-", "_"), paths[v])
    import inspect
    runs = json.load(open(os.path.join(HERE, "cb_runs.json")))
    h40 = mods["cb-main"].TASK_SETS["h40"]
    all_ids = lambda d, suf: [f"oolong_{x}_d{d}_L20000_s{s}{suf}" for x in h40 for s in (1, 2, 3, 4)]
    want_only = {"cb-main": runs["determinism_sample_L"] + runs["determinism_sample_d1"] + all_ids(0, "_L0"),
                 "cb-full-d1": all_ids(0, "_L0") + all_ids(1, ""),
                 "cb-full-d1-L": all_ids(0, "_L") + all_ids(0, "_L0") + all_ids(1, "")}
    ok = True
    for v, m in mods.items():
        ph = m.PHASES
        ok &= (m.MODELS == [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507",
                             "cdbee75f17c01a7cc42f958dc650907174af0554")] and m.MAX_MODEL_LEN == 32768
               and inspect.signature(m.start_vllm).parameters["max_model_len"].default == 32768
               and m.R9_ON is False and m.CLIENT_TIMEOUT_S == 600.0 and m.SOCKET_TIMEOUT_RECORDED == 300
               and m.THINK_CONTROL is False and m.M8B_SESSION == v and m.KAGGLE_BUDGET_S == b.CAPS[v]
               and len(ph) == 1 and ph[0]["out"] == ("cb" if v == "cb-main" else "cb2") and ph[0]["arms"] == "L,L0"
               and ph[0]["depths"] == "0,1" and ph[0]["task_set"] == "h40" and ph[0]["no_score"] is False
               and ph[0]["configs"] == "20000:1,20000:2,20000:3,20000:4" and not ph[0].get("start_guard_s")
               and ph[0]["only"] == want_only[v] and len(set(ph[0]["only"])) == len(ph[0]["only"])
               and m.TASK_GROUPS[h40[0]] == ("validation", "trec_coarse", 16384)
               and m.DEPTH1_PATCHES)
    check("B1 constants of every variant: Qwen3-4B at cdbee75, 32768, R9 off (600 s / 300 s), no thinking control, "
          "cap, one phase (output, arms L,L0, depths 0,1, h40, scored, default start guard), run lists "
          "(180 / 320 / 480 ids)", ok and [len(m.PHASES[0]["only"]) for m in mods.values()] == [180, 320, 480])
    m = mods["cb-main"]
    order = []
    for x in h40:
        for s in (1, 2, 3, 4):
            for d in (0, 1):
                for arm in (["L", "L0"] if d == 0 else ["lib"]):
                    rid = f"oolong_{x}_d{d}_L20000_s{s}" + (f"_{arm}" if d == 0 else "")
                    if rid in set(m.PHASES[0]["only"]):
                        order.append(rid)
    pos = {r: i for i, r in enumerate(order)}
    ok = len(order) == 180 and all(pos[r] < pos[r + "0"] for r in runs["determinism_sample_L"]) \
        and all(pos[r.replace("_d1_", "_d0_") + "_L0"] < pos[r] for r in runs["determinism_sample_d1"]) \
        and [x.split("_d")[0] for x in order] == sorted([x.split("_d")[0] for x in order],
                                                        key=lambda k: h40.index(int(k.split("_")[1])))
    check("B2 run order (worker loop): 180 runs, task-major; per task and seed L before L0 before d1", ok)

    # ---------------------------------------------------------------- C
    from rlm.core.types import QueryMetadata
    import rlm.utils.prompts as pr
    qm = QueryMetadata("x" * 1000)
    Lmsgs = pr.build_rlm_system_prompt(pr.RLM_SYSTEM_PROMPT, qm, orchestrator=True)
    L0tmpl = m.l0_system_prompt()
    L0msgs = pr.build_rlm_system_prompt(L0tmpl, qm, orchestrator=False)
    Ls, L0s = Lmsgs[0]["content"], L0msgs[0]["content"]
    check(f"C1 arm L: system prompt sha256 prefix {H(Ls)[:16]}, {len(Ls)} characters (= v5 / Step A), "
          f"{len(m.L0_FORBIDDEN.findall(Ls))} sub-call terms", H(Ls)[:16] == L_SHA_PREFIX and len(Ls) == L_LEN
          and len(m.L0_FORBIDDEN.findall(Ls)) > 0)
    check(f"C2 arm L0: system prompt sha256 {H(L0s)[:16]}..., {len(L0s)} characters, equal to the registered "
          f"L0_FINAL_SHA256; 0 sub-call terms", H(L0s) == m.L0_FINAL_SHA256 == b.L0_FINAL_SHA256
          and not m.L0_FORBIDDEN.search(L0s))
    dels = [x.replace("{{", "{").replace("}}", "}") for x in m.L0_DELETE_TEMPLATE + m.L0_DELETE_ADDENDUM]
    rest = Ls
    for x in dels:
        rest = rest.replace(x, "", 1) if rest.count(x) == 1 else None
        if rest is None:
            break
    sizes = [len(x) for x in dels]
    check(f"C3 L0 = L with exactly the {len(dels)} listed passages deleted ({sum(sizes)} characters: "
          f"{', '.join(map(str, sizes))}); everything else byte-identical", rest == L0s and sum(sizes) == len(Ls) - len(L0s))
    with m.metadata_without_subcall_sentence(True):
        import rlm.core.rlm as core
        md = core.build_rlm_system_prompt(L0tmpl, qm, orchestrator=False)[1]["content"]
    md_l = Lmsgs[1]["content"]
    check(f"C4 metadata message of L0: the sentence removed ({len(md_l) - len(md)} characters), nothing else changed; "
          f"no sub-call term left", m.METADATA_SUBCALL_SENTENCE in md_l and md == md_l.replace(m.METADATA_SUBCALL_SENTENCE, "")
          and not m.L0_FORBIDDEN.search(md))
    orig = pr.RLM_SYSTEM_PROMPT
    try:
        pr.RLM_SYSTEM_PROMPT = orig.replace("sub-LLM completion", "sub-LLM call")
        try:
            m.l0_system_prompt()
            aborted = False
        except RuntimeError:
            aborted = True
    finally:
        pr.RLM_SYSTEM_PROMPT = orig
    check("C5 a changed library text aborts arm L0 (RuntimeError)", aborted)

    # ---------------------------------------------------------------- D
    from rlm.environments.local_repl import LocalREPL
    names = set(m.SUBCALL_NAMES)
    with m.no_subcall_functions(True):
        r = LocalREPL()
        before = names & set(r.globals)
        res1 = r.execute_code("x = 1\nprint('a')\nllm_query('hello')")
        after = names & set(r.globals)
        res2 = r.execute_code("def llm_query(p):\n    return 'own ' + p\nprint(llm_query('q'))")
        res3 = r.execute_code("print(rlm_query_batched(['q']))")
        r.cleanup()
    r2 = LocalREPL()
    present = names <= set(r2.globals)
    r2.cleanup()
    traj = {"iterations": [{"code_blocks": [{"result": {"stderr": res1.stderr}}, {"result": {"stderr": res2.stderr}}]},
                           {"code_blocks": [{"result": {"stderr": res3.stderr}}]}]}
    cnt = m.subcall_name_errors(traj)
    check(f"D1 L0 REPL: no sub-call function before or after a block; a call gives a NameError; counted "
          f"{cnt}; the model's own function works; without the patch all four names exist",
          not before and not after and "NameError" in res1.stderr and res2.stdout.strip() == "own q" and not res2.stderr
          and "NameError" in res3.stderr and cnt == {"subcall_name_error_blocks": 2, "subcall_name_error_iters": 2}
          and present and LocalREPL.setup.__name__ == "setup" and LocalREPL._restore_scaffold.__name__ == "_restore_scaffold")

    # ---------------------------------------------------------------- E
    reg = os.path.join(a.out, "runner_5015be1.py")
    open(reg, "w").write(src)
    mreg = load("runner_5015be1", reg)
    mreg.PHASES = [dict(m.PHASES[0], out="cb")]
    t0 = f"oolong_{h40[0]}"
    ids = [f"{t0}_d0_L20000_s1_L", f"{t0}_d0_L20000_s1_L0", f"{t0}_d1_L20000_s1"]
    env_x = {"MOCK_LOG_MSG1": "1"}
    c_new, rows_new, req_new = run_worker(paths["cb-main"], m, os.path.join(a.out, "mock_cb"), ids, a.shard, env_x)
    mreg.PHASES[0]["arms"] = "L"
    c_reg, rows_reg, req_reg = run_worker(reg, mreg, os.path.join(a.out, "mock_reg"), [ids[0], ids[2]], a.shard, env_x)
    by_new = {x["run_id"]: x for x in rows_new}
    same = all(norm_row(by_new.get(x["run_id"], {})) == norm_row(x) for x in rows_reg)
    bodies = lambda reqs: sorted(q.get("body_sha") for q in reqs)
    l0_req = [q for q in req_new if q.get("kind") == "root" and q.get("system_sha") == H(L0s)[:16]
              and q.get("system_chars") == len(L0s)]
    new_not_l0 = [q for q in req_new if q not in l0_req]
    check(f"E1 mock: exit codes {c_new}/{c_reg}; rows {[x['run_id'][-8:] for x in rows_new]}; the L and d1 rows equal "
          f"those of the registered 5015be1 runner (wall_secs aside)",
          c_new == c_reg == 0 and [x["run_id"] for x in rows_new] == ids and len(rows_reg) == 2 and same
          and all(x["status"] == "ok" for x in rows_new))
    check(f"E2 mock: request bodies of the L and d1 runs identical to the registered runner's ({len(req_reg)} requests)",
          bodies(new_not_l0) == bodies(req_reg) and len(req_reg) > 0)
    l_req = [q for q in req_new if q.get("kind") == "root" and q.get("system_sha") == L_SHA_PREFIX]
    check(f"E3 mock: {len(l0_req)} L0 root requests carry the L0 system prompt (sha256 prefix and length); the metadata "
          f"sentence is absent from them and present in the {len(l_req)} L and d1 root requests",
          len(l0_req) >= 1 and all(m.METADATA_SUBCALL_SENTENCE not in (q.get("msg1") or "") for q in l0_req)
          and len(l_req) >= 2 and all(m.METADATA_SUBCALL_SENTENCE in (q.get("msg1") or "") for q in l_req))
    l0row = by_new.get(ids[1], {})
    check(f"E4 mock L0 row: status {l0row.get('status')}, sub-calls attempted {l0row.get('subcalls_attempted')}, "
          f"NameError blocks {l0row.get('subcall_name_error_blocks')}, iterations with one "
          f"{l0row.get('subcall_name_error_iters')}, calls in code {l0row.get('code_mentions_llm_query')}, score "
          f"{'recorded' if l0row.get('score') is not None else 'missing'}",
          l0row.get("status") == "ok" and l0row.get("subcalls_attempted") == 0
          and (l0row.get("subcall_name_error_blocks") or 0) >= 1 and (l0row.get("code_mentions_llm_query") or 0) >= 1
          and l0row.get("score") is not None and l0row.get("arm") == "L0")

    # ---------------------------------------------------------------- F
    cp = load("cb_prepare", os.path.join(HERE, "cb_prepare.py"))
    check("F1 tools/cb_prepare.py rebuilds tools/cb_runs.json", cp.build() == runs)

    # ---------------------------------------------------------------- G
    py = [sys.executable, "-I", "-B", os.path.join(HERE, "cb_analysis.py"), "--v5", os.path.join(ROOT, "outputs/v5/results.jsonl"),
          "--stepa", os.path.join(ROOT, "outputs/stepA/results.jsonl")]
    v5, sa_ = os.path.join(ROOT, "outputs/v5/results.jsonl"), os.path.join(ROOT, "outputs/stepA/results.jsonl")
    p = subprocess.run(py + ["--cb", f"{v5},{sa_}", "--l0-arm", "P"], capture_output=True, text=True)
    last = p.stdout.strip().splitlines()[-3:]
    check("G1 stand-ins (L0 := v5 P; sampled rows = their own sources): exit 0; T1 = d1 - P +13.1 points, p = 0.010267 "
          "(Step A's recorded exploratory value); T2 = L - P +16.9, p = 0.000328 (G2); G3 31 tasks; determinism passed",
          p.returncode == 0 and "+13.1 points" in last[0] and "p = 0.010267" in last[0] and "+16.9 points" in last[1]
          and "p = 0.000328" in last[1] and "31 tasks" in last[2] and "passed" in last[2])
    p = subprocess.run(py + ["--cb", v5, "--l0-arm", "P"], capture_output=True, text=True)
    check("G2 incomplete data (the d1 sample missing): refused, exit 2", p.returncode == 2 and "refused" in p.stdout)
    bad = os.path.join(a.out, "stepa_copy")
    os.makedirs(bad)
    s0 = runs["determinism_sample_d1"][0]
    with open(os.path.join(bad, "results.jsonl"), "w") as f:
        for line in open(sa_):
            d = json.loads(line)
            if d["run_id"] == s0:
                d["iterations"] = (d.get("iterations") or 0) + 1
            f.write(json.dumps(d) + "\n")
    os.symlink(os.path.join(os.path.abspath(ROOT), "outputs/stepA/trajectories"), os.path.join(bad, "trajectories"))
    p = subprocess.run(py + ["--cb", f"{v5},{os.path.join(bad, 'results.jsonl')}", "--l0-arm", "P"], capture_output=True,
                       text=True)
    check("G3 one sampled d1 row changed: refused, exit 3, fallback variant cb-full-d1 named",
          p.returncode == 3 and "cb-full-d1" in p.stdout and "cb-full-d1-L" not in p.stdout)
    p = subprocess.run(py + ["--cb", f"{v5},{sa_}", "--l0-arm", "P", "--full"], capture_output=True, text=True)
    p2 = subprocess.run(py + ["--cb", f"{v5},{sa_}", "--l0-arm", "P", "--full-L"], capture_output=True, text=True)
    p3 = subprocess.run(py + ["--cb", f"{v5},{sa_}", "--cb2", f"{sa_},{v5}", "--l0-arm", "P", "--full"],
                        capture_output=True, text=True)
    check("G4 --full without --cb2 and --full-L without --full refused (exit 2); --full with stand-in fallback rows "
          "gives T1 +13.1, p = 0.010267", p.returncode == 2 and p2.returncode == 2 and p3.returncode == 0
          and "+13.1 points" in p3.stdout and "0.010267" in p3.stdout)

    # ---------------------------------------------------------------- H
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "cb_cost.py"), "--reps", "5000"], capture_output=True,
                       text=True)
    check("H1 tools/cb_cost.py: every check passes (5,000 repetitions)", p.returncode == 0
          and p.stdout.count("check ") == 3 and ": 0" not in "".join(l for l in p.stdout.splitlines() if l.startswith("check")))

    print(f"{'ALL PASS' if not FAILS else 'FAILED: ' + str(len(FAILS))} ({len(NAMES) - len(FAILS)} / {len(NAMES)})")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
