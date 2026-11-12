"""Tests of the read-budget x depth runner variants (tools/rb_build.py; docs/gap1-go-stop-rules.md, "Read budget x depth
at 128K"; PROPOSED 2026-11-12). Local only: a mock server (tools/mock_openai.py), no GPU, no network.
COUNTS, IDS AND HASHES ONLY: never prints prompts, replies, context text or labels.

B1 both variants build from commit 5015be1 with their pinned sha256; they differ only in the RB_SESSION line; removing
   the block gives back the registered runner byte for byte; tools/build_push_dir.py registers the same sha256 with
   --timeout 41400.
B2 constants of each variant (loaded module): M8B_SESSION = the variant; Qwen3-4B-Instruct-2507 at cdbee75 only;
   --max-model-len 65536; R9 off (client timeout 600 s, socket 300 s recorded); no thinking control; cap 41,400 s; one
   phase: output rb, configs 2,000 s1-s4 then 20,000 s1-s4, depths 0 and 1, arm L, task set h131k, task range 0:20 /
   20:40, scored, start guard 4,500 s, run list = the half's 8 sampled ids (tools/rb_runs.json) + its 160 new ids
   (= rb_runs.json "new_runs"); the two sessions' new ids are the 320 distinct ids of 40 tasks x 4 seeds x 2 depths at
   the 2,000 cut; every listed id is one the worker generates for its task range (none would be silently dropped); the
   worker command carries --task-range, --only-run-ids and --start-guard-s 4500; task set h131k equals
   tools/oolong_pick_h131k.json.
E  Equivalence on the mock (MOCK_LOG_BODY=1; task 17000206, seed 1; the default mock script prints 30,000 characters of
   the context, so both cuts bind, and calls llm_query once): the rb runner and the runner that produced the reference
   data send byte-identical request bodies (root calls in order, sub-calls as a multiset) and record identical rows
   (except wall_secs and the fields added after that runner, listed: counts and timeout settings):
   E1 depth 0, arm L, cut 20,000 and 2,000 against the H-131K runner (f5652cb, version 10; it has no --only-run-ids,
      so it runs the first task of h131k, which is task 17000206, with --n-oolong 1);
   E2 depth 1, cut 20,000 and 2,000 against the Step A-131K re-run runner (f95684f, version 12);
   E3 depth 1, cut 2,000, MOCK_SCRIPT=batched (llm_query_batched of 20, 20, 45, 20, then 20, 30 prompts: the chunking
      patch) against f95684f;
   E4 E1 and E2 against the version-11 runner (29f9f29; the H-131K fill-in runs and the first 78 Step A-131K runs).
D  Scaled-down mock dry run of session rb-1-of-2: the variant's own worker command, with its run list restricted to the
   new runs of the half's first 4 tasks and the sampled runs of those tasks (33 runs): exactly those ids executed, in
   the worker's task-major order (per task: 2,000 s1-s4, depth 0 then 1, then the sampled 20,000 run), once each, status
   ok, model qwen3-4b-instruct-2507, trunc_limit as in the id; tools/rb_analysis.py's reader finds 16 L-2k and 16 d1-2k
   rows and the 2,000 cut binds in all 4 tasks of both arms. D2 the start guard is 4,500 s, not the default 1,020 s: with
   the deadline 4,490 s away every listed run is written as skipped_budget; 4,800 s away all run.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_rb_runner.py --shard131k <validation-00007>
    --out <new scratch folder>
"""
import argparse, glob, hashlib, importlib.util, json, os, socket, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
GIT_ROOT = os.path.abspath(os.path.join(ROOT, "..", ".."))
FAILS = []
TASK = 17000206
REF_D0, REF_D1 = "f5652cb", "f95684f"  # H-131K (version 10) and Step A-131K re-run (version 12) runners
REF_V11 = "29f9f29"  # version 11: H-131K fill-in runs and the first 78 Step A-131K runs
M4B = [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]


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


def run_worker(tc, runner_path, mod, out, phase, only, env_extra=None, deadline=None, first_task=False):
    """The runner's own worker command for `phase` (mock server, local shard), restricted to `only` (and, for the
    H-131K runner, which has no --only-run-ids yet, to the first task of the set with --n-oolong 1)."""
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
        cmd = mod.worker_cmd(phase, sys.executable, runner_path, f"http://127.0.0.1:{port}/v1", mod.MODELS[0][1],
                             deadline or time.time() + 10 ** 6)
        cmd = [cmd[0], "-I"] + cmd[1:] + (["--n-oolong", "1"] if first_task else ["--only-run-ids", ",".join(only)]) + \
            ["--oolong-parquet", A.shard131k, "--resume-glob", ""]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    finally:
        srv.terminate()
        srv.wait(10)
    res = os.path.join(out, phase["out"], "results.jsonl")
    rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
    reqs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    return p.returncode, rows, reqs


def bodies(reqs):
    """Root request bodies in order; sub-call bodies as a sorted list (sub-calls of a batch are sent concurrently, so
    their order at the server varies)."""
    return [q["body_sha"] for q in reqs if q.get("kind") == "root"], sorted(q["body_sha"] for q in reqs if q.get("kind") != "root")


def compare(tc, a, b):
    """(identical except wall_secs and added keys?, added keys, differing common keys, requests, exit codes)"""
    (ca, ra, qa), (cb, rb, qb) = a, b
    added, diff = set(), set()
    for x, y in zip(map(tc.norm_row, ra), map(tc.norm_row, rb)):
        added |= set(x) - set(y)
        diff |= {k for k in set(x) & set(y) if x[k] != y[k]}
    ok = ca == cb == 0 and len(ra) == len(rb) > 0 and [r["run_id"] for r in ra] == [r["run_id"] for r in rb] \
        and bodies(qa) == bodies(qb) and len(qa) > 0 and not set().union(*[set(y) - set(x) for x, y in zip(ra, rb)]) \
        and diff <= {"wall_secs"} and all(r["status"] == "ok" for r in ra)
    return ok, sorted(added), sorted(diff), len(qa), (ca, cb)


def main():
    global A
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard131k", required=True)
    ap.add_argument("--out", required=True)
    A = ap.parse_args()
    if os.path.exists(A.out):
        print("refusing to reuse --out"); return 2
    os.makedirs(A.out)
    b = load("rb_build", os.path.join(HERE, "rb_build.py"))
    bp = load("build_push_dir", os.path.join(HERE, "build_push_dir.py"))
    tc = load("test_cprime_runner", os.path.join(HERE, "test_cprime_runner.py"))
    runs = json.load(open(os.path.join(HERE, "rb_runs.json")))["halves"]
    src = b.source_text()
    texts = {v: b.build_text(v) for v in b.VARIANTS}
    shas = {v: hashlib.sha256(t.encode()).hexdigest() for v, t in texts.items()}
    l1, l2 = texts["rb-1-of-2"].split("\n"), texts["rb-2-of-2"].split("\n")
    back = texts["rb-1-of-2"].replace(b.block(), "")
    check(f"B1 both variants build from 5015be1 with the pinned sha256 {[s[:16] for s in shas.values()]}; they differ only in "
          "the RB_SESSION line; removing the block gives the registered runner byte for byte; build_push_dir registers "
          "the same sha256 with --timeout 41400",
          shas == b.EXPECTED and len(l1) == len(l2) and sum(x != y for x, y in zip(l1, l2)) == 1 and back == src
          and all(bp.REGISTRY[v]["sha256"] == shas[v] and bp.REGISTRY[v]["timeout"] == 41400 for v in b.VARIANTS))

    paths, mods = {}, {}
    for v, t in list(texts.items()) + [(REF_D0, None), (REF_D1, None), (REF_V11, None)]:
        if t is None:
            t = subprocess.run(["git", "-C", GIT_ROOT, "show", f"{v}:experiments/rlm-repro/kernel/run_rlm.py"],
                               capture_output=True, text=True, check=True).stdout
        d = os.path.join(A.out, "runner_" + v)
        os.makedirs(d)
        paths[v] = os.path.join(d, "run_rlm.py")
        open(paths[v], "w").write(t)
        mods[v] = load("runner_" + v.replace("-", "_"), paths[v])
    pick = json.load(open(os.path.join(HERE, "oolong_pick_h131k.json")))["h131k_40"]
    ok, new_all = True, []
    for i, v in enumerate(b.VARIANTS, 1):
        r = mods[v]
        ph = r.PHASES
        lo, hi = (0, 20) if i == 1 else (20, 40)
        h = runs[str(i)]
        gen = [f"oolong_{t}_d{dep}_L{c}_s{s}" + ("_L" if dep == 0 else "") for t in r.TASK_SETS["h131k"][lo:hi]
               for c, s in [(2000, k) for k in (1, 2, 3, 4)] + [(20000, k) for k in (1, 2, 3, 4)] for dep in (0, 1)]
        cmd = r.worker_cmd(ph[0], "py", "run_rlm.py", "u", "m", 1.0)
        ok &= (r.M8B_SESSION == v and r.MODELS == M4B and r.MAX_MODEL_LEN == 65536 and r.R9_ON is False
               and r.CLIENT_TIMEOUT_S == 600.0 and r.SOCKET_TIMEOUT_RECORDED == 300 and r.THINK_CONTROL is False
               and r.KAGGLE_BUDGET_S == 41400 and len(ph) == 1 and ph[0]["out"] == "rb"
               and ph[0]["configs"] == "2000:1,2000:2,2000:3,2000:4,20000:1,20000:2,20000:3,20000:4"
               and ph[0]["depths"] == "0,1" and ph[0]["arms"] == "L" and ph[0]["task_set"] == "h131k"
               and ph[0]["task_range"] == f"{lo}:{hi}" and ph[0]["no_score"] is False and ph[0]["start_guard_s"] == 4500
               and ph[0]["only"] == h["determinism_sample"] + h["new_runs"] and h["new_runs"] == r.rb_new_runs(lo, hi)
               and set(ph[0]["only"]) <= set(gen) and len(set(ph[0]["only"])) == 168
               and cmd[cmd.index("--task-range") + 1] == f"{lo}:{hi}" and cmd[cmd.index("--start-guard-s") + 1] == "4500"
               and cmd[cmd.index("--only-run-ids") + 1] == ",".join(ph[0]["only"]) and r.TASK_SETS["h131k"] == pick)
        new_all += h["new_runs"]
    full = {f"oolong_{t}_d{dep}_L2000_s{s}" + ("_L" if dep == 0 else "") for t in pick for s in (1, 2, 3, 4) for dep in (0, 1)}
    check("B2 constants of both variants (4B, 65536, R9 off, no thinking control, cap 41,400 s, phase rb, configs, depths, "
          "arm L, h131k, task ranges, start guard 4,500 s, run lists = sample + new ids, all generated by the worker); "
          "the two sessions' new ids are the 320 distinct ids", ok and len(new_all) == 320 and set(new_all) == full)

    rb = "rb-1-of-2"
    base = {"out": "x", "depths": "0", "arms": "L", "task_set": "h131k", "no_score": False, "reserve_s": 0}
    d0 = [f"oolong_{TASK}_d0_L20000_s1_L", f"oolong_{TASK}_d0_L2000_s1_L"]
    ph_rb = {**base, "configs": "20000:1,2000:1"}
    res = {v: run_worker(tc, paths[v], mods[v], os.path.join(A.out, "e1_" + v), ph_rb, d0, first_task=v == REF_D0)
           for v in (rb, REF_D0)}
    ok, added, diff, n, codes = compare(tc, res[rb], res[REF_D0])
    check(f"E1 depth 0 arm L at 20,000 and 2,000 vs the H-131K runner (task {TASK} = the first of h131k): {n} request bodies "
          f"identical; rows identical except wall_secs; added fields {added}; exits {codes}",
          ok and mods[REF_D0].TASK_SETS["h131k"][0] == TASK)
    d1 = [f"oolong_{TASK}_d1_L20000_s1", f"oolong_{TASK}_d1_L2000_s1"]
    ph1 = {**base, "depths": "1", "configs": "20000:1,2000:1"}
    res = {v: run_worker(tc, paths[v], mods[v], os.path.join(A.out, "e2_" + v), ph1, d1) for v in (rb, REF_D1)}
    ok, added, diff, n, codes = compare(tc, res[rb], res[REF_D1])
    check(f"E2 depth 1 at 20,000 and 2,000 vs the Step A-131K re-run runner: {n} request bodies identical; rows identical "
          f"except wall_secs; added fields {added}; exits {codes}", ok)
    res = {v: run_worker(tc, paths[v], mods[v], os.path.join(A.out, "e3_" + v), {**ph1, "configs": "2000:1"}, d1[1:],
                         {"MOCK_SCRIPT": "batched", "MOCK_ECHO": "1"}) for v in (rb, REF_D1)}
    ok, added, diff, n, codes = compare(tc, res[rb], res[REF_D1])
    att = [r.get("subcalls_attempted") for r in res[rb][1]]
    check(f"E3 depth 1, batched sub-calls (attempted {att}) vs the Step A-131K re-run runner: {n} request bodies identical "
          f"(root in order, sub-calls as a multiset); rows identical except wall_secs; added fields {added}; exits {codes}",
          ok and att == [155])

    ok4, msgs = True, []
    for name, ph_x, only_x in (("depth 0", ph_rb, d0), ("depth 1", ph1, d1)):
        res = {v: run_worker(tc, paths[v], mods[v], os.path.join(A.out, f"e4_{name[-1]}_" + v), ph_x, only_x) for v in (rb, REF_V11)}
        ok, added, diff, n, codes = compare(tc, res[rb], res[REF_V11])
        ok4 &= ok
        msgs.append(f"{name}: {n} bodies, exits {codes}")
    check(f"E4 depth 0 arm L and depth 1, cuts 20,000 and 2,000, vs the version-11 runner (fill-in runs, first 78 Step A-131K "
          f"runs): request bodies and rows identical except wall_secs and the added fields ({'; '.join(msgs)})", ok4)

    r = mods[rb]
    ph = r.PHASES[0]
    first4 = [f"oolong_{t}" for t in r.TASK_SETS["h131k"][:4]]
    only = [x for x in ph["only"] if x.split("_d")[0] in first4]
    code, rows, _ = run_worker(tc, paths[rb], r, os.path.join(A.out, "d"), ph, only)
    expect = [x for t in first4 for x in
              [f"{t}_d{dep}_L2000_s{s}" + ("_L" if dep == 0 else "") for s in (1, 2, 3, 4) for dep in (0, 1)]
              + [y for y in ph["only"] if y.startswith(t + "_") and "_L20000_" in y]]
    ids = [x["run_id"] for x in rows]
    ra = load("rb_analysis", os.path.join(HERE, "rb_analysis.py"))
    sa, s131 = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py")), load("stepa131k_analysis", os.path.join(HERE, "stepa131k_analysis.py"))
    res_p = os.path.join(A.out, "d", "rb", "results.jsonl")
    tasks = set(first4)
    a0, a1 = ra.Arm(sa, s131, [res_p], "0", "L", 2000, tasks), ra.Arm(sa, s131, [res_p], "1", "lib", 2000, tasks)
    bind = (s131.binding(a0.rows)["2000"]["tasks"], s131.binding(a1.rows)["2000"]["tasks"])
    check(f"D scaled-down session rb-1-of-2 (4 tasks): {len(ids)} runs executed (expected {len(expect)}), order as the worker, "
          f"statuses {sorted({x['status'] for x in rows})}; reader rows L-2k {len(a0.runs)}, d1-2k {len(a1.runs)}; 2,000 cut "
          f"binding in {bind} tasks",
          code == 0 and ids == expect and len(expect) == 33 and len(set(ids)) == len(ids)
          and all(x["status"] == "ok" and x["model"] == "qwen3-4b-instruct-2507"
                  and x["run_id"].split("_L")[1].startswith(str(x["trunc_limit"]) + "_") for x in rows)
          and len(a0.runs) == len(a1.runs) == 16 and bind == (4, 4))
    code, rows, _ = run_worker(tc, paths[rb], r, os.path.join(A.out, "d2a"), ph, only[:5], deadline=time.time() + 4490)
    st_a = [x["status"] for x in rows]
    code2, rows, _ = run_worker(tc, paths[rb], r, os.path.join(A.out, "d2b"), ph, only[:5], deadline=time.time() + 4800)
    st_b = [x["status"] for x in rows]
    check(f"D2 start guard 4,500 s (not the default 1,020 s): deadline 4,490 s away -> {st_a}; 4,800 s away -> {st_b}",
          code == code2 == 0 and st_a == ["skipped_budget"] * 5 and st_b == ["ok"] * 5)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
