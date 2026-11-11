"""Tests of the second-model redesign (c') runner (tools/cprime_build.py; docs/gap1-go-stop-rules.md, "Second model,
redesign (c')"; PROPOSED 2026-11-09). Local only: a mock server (tools/mock_openai.py), no GPU, no network.
COUNTS, IDS AND HASHES ONLY: never prints prompts, replies, context text or labels.

B1 every variant builds from commit 2b3c65c with its pinned sha256; the variants differ only in the CP_SESSION line;
   removing the three edits gives back the registered runner byte for byte.
B2 constants: cp-pilot = the 7 runs of tools/cprime_pilot.json, task set "cppilot" = its 5 tasks, cap 7,200 s, start
   guard 1,320 s, stress phase kept; main variants cover h40 exactly once for k = 2 and 3, cap 41,400 s, output m8b2;
   model, revision, R9 values, max_tokens and task timeout unchanged.
M1 normal runs (default mock script; d0 P, d0 L, d1 of one pilot task): the request bodies (sha256 of the canonical JSON,
   in order) and the result rows are identical to the registered runner's (2b3c65c, variant "pilot"), except wall_secs
   and the two new fields (subcalls_limit_blocked 0; task_limit_enforced_s 900 at depth 1, None at depth 0).
M2 a long loop of single sub-calls (MOCK_SCRIPT=loop: 200 calls, 0.05 s each) with the task timeout scaled to 3 s:
   the (c') run stops within the timeout plus one iteration (wall <= 6 s), status TimeoutExceededError, completed +
   limit-blocked = 200 attempted, limit-blocked > 0; the registered runner on the same script runs past it (>= 9 s).
M3 a batch cut part-way (MOCK_SCRIPT=loopbatch: 60 prompts = 3 chunks of 20, 1.5 s per prompt, timeout 4 s): some
   prompts answered by the sub-model, the rest answered with the fixed limit text, the cut falls inside a chunk
   (limit-blocked not a multiple of 20), the root sees the answered prompts in order and nothing else.
M4 depth 0 is untouched: with deadline None the patch changes nothing (RLM._check_timeout, LMHandler.get_client and the
   handler methods are the library's own inside the context); runs of P and L with a task timeout that binds (0.5 s,
   1 s per root call) give request bodies and result rows identical to the registered runner's (except the two new
   fields, wall_secs, and the runner's own file path and line numbers in the traceback), both stopped by the library's
   own check.
M5 the clock: in run_one one assignment t0 = time.time() serves both wall_secs and the limit's deadline (source check);
   in-process d1 runs on the mock (3 runs) recover t0 from the deadline and measure the offset between it and the
   library's own start of the run (time_start of RLM.completion); the offset is printed and must be >= 0 and < 5.6 s
   (900 s minus the longest Qwen3-4B depth-1 run at 16K, 894.4 s).

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_cprime_runner.py --test-shards <the four
    window-replication test shards, comma-separated> --out <new scratch folder>
"""
import argparse, glob, hashlib, importlib.util, json, os, re, socket, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FAILS = []
RUN = "oolong_414040039"


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(m)
    return m


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run_worker(runner_path, mod, out, env_extra, only, task_timeout, shards):
    """Start the mock server, run the runner's own phase-1 worker command restricted to `only`, return rows, log."""
    os.makedirs(out, exist_ok=True)
    port = free_port()
    log = os.path.join(out, "mock_requests.jsonl")
    env = {**os.environ, "MOCK_LOG": log, "MOCK_LOG_BODY": "1", **env_extra}
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_openai.py"), str(port), os.path.join(out, "seen.json")],
                           env=env)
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
        cmd = [cmd[0], "-I"] + cmd[1:] + ["--only-run-ids", ",".join(only), "--task-timeout", str(task_timeout),
                                          "--oolong-parquet", shards, "--resume-glob", ""]
        code = subprocess.run(cmd, capture_output=True, text=True, timeout=900).returncode
    finally:
        srv.terminate()
        srv.wait(10)
    res = glob.glob(os.path.join(out, mod.PHASES[0]["out"], "results.jsonl"))
    rows = [json.loads(l) for l in open(res[0])] if res else []
    reqs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    return code, rows, reqs


def norm_row(x):
    """A result row with the runner's own file path and line numbers masked in the traceback (the (c') runner has
    inserted code, so its line numbers differ; library frames are compared as they are), and the measured elapsed time
    masked in the library's timeout message ("... after iteration i: <x>s of <limit>s limit"; timing noise)."""
    y = dict(x)
    if isinstance(y.get("traceback"), str):
        y["traceback"] = re.sub(r'File "[^"]*run_rlm\.py", line \d+', 'File "run_rlm.py", line N', y["traceback"])
    for k in ("traceback", "error"):  # the library's timeout message quotes the measured elapsed time (timing noise)
        if isinstance(y.get(k), str):
            y[k] = re.sub(r"\d+\.\ds of (\d+\.\ds) limit", r"Xs of \1 limit", y[k])
    return y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-shards", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        print("refusing to reuse --out"); return 2
    os.makedirs(a.out)
    b = load("cprime_build", os.path.join(HERE, "cprime_build.py"))
    src = b.source_text()
    texts = {v: b.build_text(v) for v in b.VARIANTS}
    shas = {v: hashlib.sha256(t.encode()).hexdigest() for v, t in texts.items()}
    pinned = bool(b.EXPECTED) and all(b.EXPECTED.get(v) == s for v, s in shas.items())
    one_line = all(sum(x != y for x, y in zip(texts["cp-pilot"].split("\n"), t.split("\n"))) == 1 and
                   len(texts["cp-pilot"].split("\n")) == len(t.split("\n")) for v, t in texts.items() if v != "cp-pilot")
    back = texts["cp-pilot"].replace(b.BLOCK_E1, "").replace(b.NEW_E2, b.ANCHOR_E2).replace(b.NEW_E3, b.ANCHOR_E3)
    check(f"B1 {len(texts)} variants build from 2b3c65c with the pinned sha256; they differ only in the CP_SESSION line; "
          "removing the three edits gives the registered runner byte for byte", pinned and one_line and back == src)

    paths, mods = {}, {}
    for v, t in (("cp-pilot", texts["cp-pilot"]), ("registered", src)):
        d = os.path.join(a.out, "runner_" + v)
        os.makedirs(d)
        paths[v] = os.path.join(d, "run_rlm.py")
        open(paths[v], "w").write(t)
        mods[v] = load("runner_" + v.replace("-", "_"), paths[v])
    r, r0 = mods["cp-pilot"], mods["registered"]
    pilot = json.load(open(os.path.join(HERE, "cprime_pilot.json")))
    ph = r.PHASES
    mains_ok = True
    for k in (2, 3, 4):
        cover = []
        for i in range(1, k + 1):
            phs, cap = r.cp_session_phases(f"cp-main-{i}-of-{k}")
            lo, hi = map(int, phs[0]["task_range"].split(":"))
            cover += r.TASK_SETS["h40"][lo:hi]
            mains_ok &= cap == 41400 and phs[0]["out"] == "m8b2" and phs[0]["start_guard_s"] == 1320 and \
                phs[0]["depths"] == "0,1" and phs[0]["arms"] == "P,L" and phs[0]["configs"] == "20000:1,20000:2,20000:3,20000:4"
        mains_ok &= cover == r.TASK_SETS["h40"]
    check("B2 cp-pilot: the 7 runs and 5 tasks of tools/cprime_pilot.json, cap 7,200 s, start guard 1,320 s, stress phase "
          "kept; main variants cover h40 once for k = 2, 3 and 4 (cap 41,400 s, m8b2); model, revision, R9, max_tokens and "
          "task timeout as in 2b3c65c",
          r.CP_PILOT_RUNS == pilot["run_ids"] and r.TASK_SETS["cppilot"] == pilot["task_ids"] and r.KAGGLE_BUDGET_S == 7200
          and ph[0]["start_guard_s"] == 1320 and ph[0]["only"] == pilot["run_ids"] and ph[1].get("stress") is True
          and r.M8B_SESSION == "cp-pilot" and mains_ok and r.MODELS == r0.MODELS
          and (r.SUBCALL_SOCKET_TIMEOUT_S, r.CLIENT_TIMEOUT_S) == (r0.SUBCALL_SOCKET_TIMEOUT_S, r0.CLIENT_TIMEOUT_S) == (900, 900.0)
          and r.TASK_SETS["h40"] == r0.TASK_SETS["h40"])

    only = [f"{RUN}_d0_L20000_s1_P", f"{RUN}_d0_L20000_s1_L", f"{RUN}_d1_L20000_s1"]
    res = {}
    for v in ("cp-pilot", "registered"):
        res[v] = run_worker(paths[v], mods[v], os.path.join(a.out, "m1_" + v), {}, only, 900, a.test_shards)
    (c1, rows1, req1), (c0, rows0, req0) = res["cp-pilot"], res["registered"]
    new = {"subcalls_limit_blocked", "task_limit_enforced_s"}
    same_rows, diff_keys = len(rows1) == len(rows0) == 3, set()
    for x, y in zip(map(norm_row, rows1), map(norm_row, rows0)):
        diff_keys |= {k for k in set(x) | set(y) if x.get(k) != y.get(k)}
        same_rows &= set(x) - set(y) == new and set(y) - set(x) == set()
    same_rows &= diff_keys <= new | {"wall_secs"}
    extra_ok = [(x["subcalls_limit_blocked"], x["task_limit_enforced_s"]) for x in rows1] == [(0, None), (0, None), (0, 900.0)]
    bodies = ([q["body_sha"] for q in req1], [q["body_sha"] for q in req0])
    check(f"M1 normal runs: {len(bodies[0])} request bodies identical in order; result rows identical except wall_secs and "
          f"the two new fields (0 blocked; limit 900 s at depth 1, none at depth 0); differing keys {sorted(diff_keys)}",
          c1 == c0 == 0 and bodies[0] == bodies[1] and len(bodies[0]) > 0 and same_rows and extra_ok)

    loop = {"MOCK_SCRIPT": "loop", "MOCK_SUB_DELAY": "0.05"}
    (c1, rows1, _), (c0, rows0, _) = (run_worker(paths[v], mods[v], os.path.join(a.out, "m2_" + v), loop,
                                                 [f"{RUN}_d1_L20000_s1"], 3, a.test_shards) for v in ("cp-pilot", "registered"))
    x, y = (rows1 or [{}])[0], (rows0 or [{}])[0]
    check(f"M2 loop of 200 single sub-calls, timeout 3 s: (c') {x.get('wall_secs')} s, status {x.get('status')}, "
          f"completed {x.get('subcalls_completed')} + limit-blocked {x.get('subcalls_limit_blocked')} of "
          f"{x.get('subcalls_attempted')}; registered runner {y.get('wall_secs')} s",
          c1 == c0 == 0 and x.get("status") == "TimeoutExceededError" and x.get("wall_secs", 99) <= 6.0
          and x.get("subcalls_attempted") == 200 and x.get("subcalls_limit_blocked", 0) > 0
          and x.get("subcalls_completed", 0) + x.get("subcalls_limit_blocked", 0) == 200 and y.get("wall_secs", 0) >= 9.0)

    batch = {"MOCK_SCRIPT": "loopbatch", "MOCK_ECHO": "1", "MOCK_SUB_DELAY": "1.5"}
    c1, rows1, _ = run_worker(paths["cp-pilot"], r, os.path.join(a.out, "m3"), batch, [f"{RUN}_d1_L20000_s1"], 4, a.test_shards)
    x = (rows1 or [{}])[0]
    blocked, done = x.get("subcalls_limit_blocked", -1), x.get("subcalls_completed", -1)
    traj = "".join(open(f, errors="ignore").read() for f in glob.glob(os.path.join(a.out, "m3", "cppilot", "trajectories", "*", "*.jsonl")))
    m = re.search(r"LOOPBATCHTURN prompts (\d+) sub_model_in_order (\d+) limit_text (\d+) other (\d+)", traj)
    seen = tuple(map(int, m.groups())) if m else None
    check(f"M3 batch of 60 cut part-way: sub-model {done}, limit-blocked {blocked} (root saw {seen}); the cut falls inside "
          f"a chunk of 20; status {x.get('status')}",
          c1 == 0 and done > 0 and blocked > 0 and done + blocked == 60 and blocked % 20 != 0
          and seen == (60, done, blocked, 0))
    # M4: depth 0 untouched
    import rlm.core.rlm as rc, rlm.core.lm_handler as lh
    before = (rc.RLM._check_timeout, lh.LMHandler.get_client, lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched)
    with r.enforced_task_limit(None) as cnt:
        inside = (rc.RLM._check_timeout, lh.LMHandler.get_client, lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched)
    with r.enforced_task_limit(time.time() + 60):
        patched = rc.RLM._check_timeout is not before[0] and lh.LMHandler.get_client is not before[1]
    after = (rc.RLM._check_timeout, lh.LMHandler.get_client, lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched)
    unpatched_ok = inside == before == after and cnt == {"blocked": 0} and patched
    d0 = [f"{RUN}_d0_L20000_s1_P", f"{RUN}_d0_L20000_s1_L"]
    slow = {"MOCK_DELAY": "1.0"}
    (c1, rows1, req1), (c0, rows0, req0) = (run_worker(paths[v], mods[v], os.path.join(a.out, "m4_" + v), slow, d0, 0.5,
                                                       a.test_shards) for v in ("cp-pilot", "registered"))
    same = len(rows1) == len(rows0) == 2
    for x, y in zip(map(norm_row, rows1), map(norm_row, rows0)):
        same &= {k for k in set(x) | set(y) if x.get(k) != y.get(k)} <= new | {"wall_secs"} and set(x) - set(y) == new
    stat = [x.get("status") for x in rows1] + [y.get("status") for y in rows0]
    check(f"M4 depth 0 untouched: the patch with deadline None leaves the library's methods as they are; P and L with a "
          f"binding 0.5 s timeout: {len(req1)} request bodies identical, rows identical except the new fields, statuses {stat}",
          unpatched_ok and c1 == c0 == 0 and [q["body_sha"] for q in req1] == [q["body_sha"] for q in req0] and same
          and all(s == "TimeoutExceededError" for s in stat)
          and [(x["subcalls_limit_blocked"], x["task_limit_enforced_s"]) for x in rows1] == [(0, None), (0, None)])

    # M5: the clock
    srcs = r.inspect.getsource(r.run_one) if hasattr(r, "inspect") else __import__("inspect").getsource(r.run_one)
    src_ok = srcs.count("t0 = time.time()") == 1 and 'row["wall_secs"] = round(time.time() - t0, 1)' in srcs and \
        "enforced_task_limit(t0 + args.task_timeout if depth == 1 and TASK_LIMIT_ON else None)" in srcs and \
        srcs.index("t0 = time.time()") < srcs.index("enforced_task_limit(t0")
    port = free_port()
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_openai.py"), str(port), os.path.join(a.out, "m5_seen.json")],
                           env={**os.environ})
    offsets, walls = [], []
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        task = r.load_oolong_tasks(a.test_shards, [414040039])[0]
        args = __import__("argparse").Namespace(model=r.MODELS[0][1], base_url=f"http://127.0.0.1:{port}/v1", depth1_patches=True,
                                                max_iterations=12, task_timeout=900.0, root_max_tokens=2048, sub_max_tokens=1024,
                                                oracle=False, oracle_q=1.0, no_score=True)
        rec = {}
        orig_etl, orig_ct = r.enforced_task_limit, rc.RLM._check_timeout

        def etl(deadline):
            rec["t0"] = deadline - args.task_timeout
            return orig_etl(deadline)

        def ct(self, iteration, time_start):
            if "lib_start" not in rec:
                rec["lib_start"] = time.time() - (time.perf_counter() - time_start)
            return orig_ct(self, iteration, time_start)
        r.enforced_task_limit, rc.RLM._check_timeout = etl, ct
        try:
            for i in range(3):
                rec.clear()
                t_before = time.time()
                row = r.run_one(task, 1, args, __import__("pathlib").Path(a.out) / f"m5_{i}", 20000, 1, f"_L20000_s1_m5{i}", "lib")
                offsets.append(rec["lib_start"] - rec["t0"])
                walls.append((rec["t0"] - t_before, row["wall_secs"]))
        finally:
            r.enforced_task_limit, rc.RLM._check_timeout = orig_etl, orig_ct
    finally:
        srv.terminate()
        srv.wait(10)
    print(f"   M5 offsets library start - runner start (s): {[round(o, 4) for o in offsets]}; runner start - call time (s): "
          f"{[round(w[0], 4) for w in walls]}; wall_secs {[w[1] for w in walls]}")
    check(f"M5 one t0 serves wall_secs and the limit (source); measured offset of the library's start after it: max "
          f"{max(offsets):.4f} s (< 5.6 s)", src_ok and len(offsets) == 3 and all(0 <= o < 5.6 for o in offsets)
          and all(0 <= w[0] < 1.0 for w in walls))
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
