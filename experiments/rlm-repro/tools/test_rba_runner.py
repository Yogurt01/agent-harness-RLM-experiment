"""Tests of the amended read-budget runner variants (tools/rba_build.py; docs/gap1-go-stop-rules.md, "Amendment
(2026-11-13): enforced depth-1 limit and data rules after session 1"). Local only: mock server, no GPU, no network.
COUNTS, IDS AND HASHES ONLY: never prints prompts, replies, context text or labels. Reads no score of any run.

B1 both variants build with the pinned sha256 and differ only in the RBA_SESSION line; removing the block and undoing
   the two run_one edits gives variant rb-1-of-2 byte for byte; tools/build_push_dir.py registers the same sha256 with
   --timeout 41400.
B2 constants: model, revision, 65536, R9 off, no thinking control, max_tokens and task timeout as rb-1-of-2;
   DEPTH1_LIMIT_S 5400; start guard 6,000 s; one phase (rb/, task range 0:40, arm L, depths 0 and 1, both cuts, scored);
   cap 41,400 s; inside the patch with a deadline RLM._check_timeout is the library's own (the gate is installed),
   the block neither imports rlm.core.rlm nor assigns RLM._check_timeout, and with deadline None the patch leaves the
   library's handler methods as they are (restored after use).
P  (d) the run lists of the sessions are, in order, exactly the runs of tools/rb_runs.json without a row in
   outputs/rb_s1/rb/results.jsonl (recomputed here from run ids and status only), 239 runs, no duplicate, nothing
   missing, in the registered order, the run that did not end first; every listed id is one the worker generates.
M1 (a) normal runs (task 17000206, seed 1): depth 0 arm L and depth 1 at 2,000 and 20,000 (default mock script), and
   depth 1 at 2,000 with batched sub-calls: request bodies identical to rb-1-of-2's (root in order, sub-calls as a
   multiset) and rows identical except wall_secs and the two new fields (subcalls_limit_blocked 0; depth1_limit_s 5400
   at depth 1, None at depth 0).
M2 (b) a long loop of single sub-calls (MOCK_SCRIPT=loop: 200 calls, 0.05 s each) with the limit scaled to 3 s (a scratch
   copy with the one line DEPTH1_LIMIT_S changed): with task timeout 2 s the run stops at the library's next check after
   the limit (TimeoutExceededError, wall <= 5 s), the calls after the limit are answered at once (completed + blocked =
   200, blocked > 0); with task timeout 900 s the library's own clock is untouched, so the run is NOT stopped by the
   limit: it goes on to its next iteration and ends normally (status ok), still with blocked > 0 and wall < 9 s;
   rb-1-of-2 on the same script answers all 200 (wall >= 9 s).
M3 (c) a batch cut part-way (MOCK_SCRIPT=loopbatch: 60 prompts = 3 chunks of 20, 1.5 s per prompt; limit scaled to 4 s):
   some prompts answered by the sub-model, the rest at once with the limit text, the cut inside a chunk (blocked not a
   multiple of 20); the root sees the answered prompts in order and the others as non-sub-model replies.
M4 depth 0 untouched at the scaled limit: d0 L at 2,000 with the 3 s copy gives the same bodies and rows as rb-1-of-2.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_rba_runner.py --shard131k <validation-00007>
    --out <new scratch folder>
"""
import argparse, glob, hashlib, importlib.util, json, os, re, socket, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FAILS = []
TASK = 17000206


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


def run_worker(tc, shard, runner_path, mod, out, phase, only, env_extra=None, extra=()):
    """The runner's own worker command for `phase` against the mock, restricted to `only`, plus `extra` flags."""
    os.makedirs(out, exist_ok=True)
    port = tc.free_port()
    log = os.path.join(out, "mock_requests.jsonl")
    env = {**os.environ, "MOCK_LOG": log, "MOCK_LOG_BODY": "1", **(env_extra or {})}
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
        cmd = mod.worker_cmd(phase, sys.executable, runner_path, f"http://127.0.0.1:{port}/v1", mod.MODELS[0][1], time.time() + 10 ** 6)
        cmd = [cmd[0], "-I"] + cmd[1:] + ["--only-run-ids", ",".join(only), "--oolong-parquet", shard, "--resume-glob", "", *extra]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    finally:
        srv.terminate()
        srv.wait(10)
    res = os.path.join(out, phase["out"], "results.jsonl")
    rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
    reqs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    return p.returncode, rows, reqs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard131k", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        print("refusing to reuse --out"); return 2
    os.makedirs(a.out)
    tr = load("test_rb_runner", os.path.join(HERE, "test_rb_runner.py"))  # compare, bodies (unchanged)
    tc = load("test_cprime_runner", os.path.join(HERE, "test_cprime_runner.py"))
    b = load("rba_build", os.path.join(HERE, "rba_build.py"))
    bp = load("build_push_dir", os.path.join(HERE, "build_push_dir.py"))
    base = b.base_text()
    vs = b.variants()
    texts = {v: b.build_text(v) for v in vs}
    shas = {v: hashlib.sha256(t.encode()).hexdigest() for v, t in texts.items()}
    l1, l2 = texts[vs[0]].split("\n"), texts[vs[1]].split("\n")
    back = texts[vs[0]].replace(b.block(), "").replace(b.NEW_E2, b.ANCHOR_E2).replace(b.NEW_E3, b.ANCHOR_E3)
    check(f"B1 {len(vs)} variants build with the pinned sha256 {[s[:16] for s in shas.values()]}; they differ only in the "
          "session line; undoing the edits gives rb-1-of-2 byte for byte; build_push_dir registers the same sha256, --timeout 41400",
          shas == b.EXPECTED and len(l1) == len(l2) and sum(x != y for x, y in zip(l1, l2)) == 1 and back == base
          and all(bp.REGISTRY[v]["sha256"] == shas[v] and bp.REGISTRY[v]["timeout"] == 41400 for v in vs))

    paths, mods = {}, {}
    scaled = {}
    for v, t in [(vs[0], texts[vs[0]]), ("rb-1-of-2", base)] + [(f"lim{x}", None) for x in (3, 4)]:
        if t is None:
            x = int(v[3:])
            assert texts[vs[0]].count("\nDEPTH1_LIMIT_S = 5400\n") == 1
            t = texts[vs[0]].replace("\nDEPTH1_LIMIT_S = 5400\n", f"\nDEPTH1_LIMIT_S = {x}\n")
        d = os.path.join(a.out, "runner_" + v)
        os.makedirs(d)
        paths[v] = os.path.join(d, "run_rlm.py")
        open(paths[v], "w").write(t)
        mods[v] = load("runner_" + v.replace("-", "_"), paths[v])
    r, r0 = mods[vs[0]], mods["rb-1-of-2"]
    import rlm.core.lm_handler as lh
    before = (lh.LMHandler.get_client, lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched)
    import rlm.core.rlm as rc
    ct0 = rc.RLM._check_timeout
    with r.depth1_subcall_limit(None) as cnt:
        inside = (lh.LMHandler.get_client, lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched)
    with r.depth1_subcall_limit(time.time() + 60):
        ct_inside, gated = rc.RLM._check_timeout, lh.LMHandler.get_client is not before[0]
    after = (lh.LMHandler.get_client, lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched)
    blk = b.block()
    ph = r.PHASES[0]
    same = all(getattr(r, k) == getattr(r0, k) for k in ("MODELS", "MAX_MODEL_LEN", "R9_ON", "CLIENT_TIMEOUT_S",
                                                           "SOCKET_TIMEOUT_RECORDED", "THINK_CONTROL", "TASK_SETS"))
    check("B2 constants as rb-1-of-2 (model, 65536, R9 off, no thinking control, task sets); limit 5,400 s; start guard "
          "6,000 s; phase rb/, 0:40, arm L, both cuts, scored; cap 41,400 s; RLM._check_timeout not patched; deadline None = "
          "no patch",
          same and r.DEPTH1_LIMIT_S == 5400 and ph["start_guard_s"] == 6000 and ph["task_range"] == "0:40" and ph["out"] == "rb"
          and ph["arms"] == "L" and ph["depths"] == "0,1" and ph["no_score"] is False and r.KAGGLE_BUDGET_S == 41400
          and ph["configs"] == r0.PHASES[0]["configs"] and "RLM._check_timeout =" not in blk and "import rlm.core.rlm" not in blk
          and ct_inside is ct0 and gated and inside == before == after and cnt == {"blocked": 0} and r.M8B_SESSION == vs[0])

    rb_runs = json.load(open(os.path.join(HERE, "rb_runs.json")))
    tasks = rb_runs["halves"]["1"]["tasks"] + rb_runs["halves"]["2"]["tasks"]
    listed = {x for h in ("1", "2") for k in ("determinism_sample", "new_runs") for x in rb_runs["halves"][h][k]}
    order = [f"oolong_{t}_d{d}_L{c}_s{s}" + ("_L" if d == 0 else "") for t in tasks
             for c, s in [(2000, k) for k in (1, 2, 3, 4)] + [(20000, k) for k in (1, 2, 3, 4)] for d in (0, 1)]
    done = {json.loads(l)["run_id"] for l in open(os.path.join(ROOT, "outputs", "rb_s1", "rb", "results.jsonl"))
            if json.loads(l).get("status") not in (None, "", "skipped_budget")}
    expect = [x for x in order if x in listed and x not in done]
    got = [x for v in vs for x in r.RBA_RUNS[v]]
    phs = [mods[vs[0]].rba_session_phases(v)[0][0]["only"] for v in vs]
    check(f"P (d) the session lists ({[len(x) for x in phs]}) are exactly the {len(expect)} runs without a row, in the "
          f"registered order, no duplicate, nothing missing, the run that did not end first",
          got == expect == [x for p in phs for x in p] and len(expect) == 239 and len(set(got)) == 239
          and got[0] == "oolong_17000224_d1_L2000_s3" and set(got) <= set(order))

    rb = vs[0]
    base_ph = {"out": "x", "arms": "L", "task_set": "h131k", "no_score": False, "reserve_s": 0}
    ok1, msgs = True, []
    for name, ph_x, only_x, env in (
            ("d0", {**base_ph, "depths": "0", "configs": "20000:1,2000:1"}, [f"oolong_{TASK}_d0_L20000_s1_L", f"oolong_{TASK}_d0_L2000_s1_L"], {}),
            ("d1", {**base_ph, "depths": "1", "configs": "20000:1,2000:1"}, [f"oolong_{TASK}_d1_L20000_s1", f"oolong_{TASK}_d1_L2000_s1"], {}),
            ("d1b", {**base_ph, "depths": "1", "configs": "2000:1"}, [f"oolong_{TASK}_d1_L2000_s1"], {"MOCK_SCRIPT": "batched", "MOCK_ECHO": "1"})):
        res = {v: run_worker(tc, a.shard131k, paths[v], mods[v], os.path.join(a.out, f"m1_{name}_" + v), ph_x, only_x, env)
               for v in (rb, "rb-1-of-2")}
        ok, added, diff, n, codes = tr.compare(tc, res[rb], res["rb-1-of-2"])
        new_ok = sorted(added) == ["depth1_limit_s", "subcalls_limit_blocked"] and all(
            x["subcalls_limit_blocked"] == 0 and x["depth1_limit_s"] == (5400 if x["depth"] == 1 else None) for x in res[rb][1])
        ok1 &= ok and new_ok
        msgs.append(f"{name}: {n} bodies, added {added}")
    check(f"M1 (a) normal runs identical to rb-1-of-2 except wall_secs and the two new fields ({'; '.join(msgs)})", ok1)

    loop = {"MOCK_SCRIPT": "loop", "MOCK_SUB_DELAY": "0.05"}
    d1 = [f"oolong_{TASK}_d1_L2000_s1"]
    ph1 = {**base_ph, "depths": "1", "configs": "2000:1"}

    def one(v, out, env, timeout):
        x = run_worker(tc, a.shard131k, paths[v], mods[v], os.path.join(a.out, out), ph1, d1, env, extra=["--task-timeout", str(timeout)])
        return x[0], (x[1] or [{}])[0]
    c1, x = one("lim3", "m2a", loop, 2)
    c2, y = one("lim3", "m2b", loop, 900)
    c3, z = one("rb-1-of-2", "m2c", loop, 900)
    check(f"M2 (b) loop of 200 single sub-calls, limit 3 s: timeout 2 s -> {x.get('status')}, {x.get('wall_secs')} s, "
          f"completed {x.get('subcalls_completed')} + blocked {x.get('subcalls_limit_blocked')}; timeout 900 s -> "
          f"{y.get('status')}, {y.get('wall_secs')} s, blocked {y.get('subcalls_limit_blocked')}, iterations {y.get('iterations')}; "
          f"rb-1-of-2 -> {z.get('status')}, {z.get('wall_secs')} s, completed {z.get('subcalls_completed')}",
          c1 == c2 == c3 == 0 and x.get("status") == "TimeoutExceededError" and x.get("wall_secs", 99) <= 5.0
          and x.get("subcalls_attempted") == 200 and x.get("subcalls_limit_blocked", 0) > 0
          and x.get("subcalls_completed", 0) + x.get("subcalls_limit_blocked", 0) == 200
          and y.get("status") == "ok" and y.get("subcalls_limit_blocked", 0) > 0 and y.get("wall_secs", 99) < 9.0
          and y.get("iterations", 0) >= 2 and z.get("subcalls_completed") == 200 and z.get("wall_secs", 0) >= 9.0)

    batch = {"MOCK_SCRIPT": "loopbatch", "MOCK_ECHO": "1", "MOCK_SUB_DELAY": "1.5"}
    c, x = one("lim4", "m3", batch, 900)
    blocked, done_n = x.get("subcalls_limit_blocked", -1), x.get("subcalls_completed", -1)
    traj = "".join(open(f, errors="ignore").read() for f in glob.glob(os.path.join(a.out, "m3", "x", "trajectories", "*", "*.jsonl")))
    m = re.search(r"LOOPBATCHTURN prompts (\d+) sub_model_in_order (\d+) limit_text (\d+) other (\d+)", traj)
    seen = tuple(map(int, m.groups())) if m else None
    check(f"M3 (c) batch of 60 cut part-way: sub-model {done_n}, limit-blocked {blocked} (root saw prompts / in order / "
          f"(c') text / other = {seen}); status {x.get('status')}",
          c == 0 and done_n > 0 and blocked > 0 and done_n + blocked == 60 and blocked % 20 != 0
          and seen == (60, done_n, 0, blocked))

    d0 = [f"oolong_{TASK}_d0_L2000_s1_L"]
    ph0 = {**base_ph, "depths": "0", "configs": "2000:1"}
    res = {v: run_worker(tc, a.shard131k, paths[v], mods[v], os.path.join(a.out, "m4_" + v), ph0, d0, {"MOCK_DELAY": "1.0"})
           for v in ("lim3", "rb-1-of-2")}
    ok, added, diff, n, codes = tr.compare(tc, res["lim3"], res["rb-1-of-2"])
    check(f"M4 depth 0 untouched at a 3 s limit (root calls 1 s each): {n} bodies identical, rows identical except the new "
          f"fields {added}", ok and all(x["subcalls_limit_blocked"] == 0 and x["depth1_limit_s"] is None for x in res["lim3"][1]))
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
