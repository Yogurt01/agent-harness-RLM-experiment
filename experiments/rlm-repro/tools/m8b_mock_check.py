"""Mock dry run of the second-model sessions (docs/gap1-go-stop-rules.md, "Second model"; PROPOSED 2026-11-06): runs the
bootstrap's own worker commands (worker_cmd of the runner's session phases) against tools/mock_openai.py and checks
the outputs. COUNTS, IDS AND HASH PREFIXES ONLY: never prints prompts, replies, context text or labels.

Runs (into --out, a scratch folder):
  pilot   phase 1 of M8B_SESSION "pilot" (the 5 listed runs; test shards 00003 and 00016) and phase 2 (the stress batch);
  main    phase of "main-1-of-2", restricted with an appended --task-range 0:2 (2 tasks x 4 seeds x P, L, d1 = 24 runs;
          shard validation-00003);
  think   negative control: one pilot d1 run with MOCK_THINK=1 (every mock reply starts with an empty think block).
Mock settings: MOCK_SCRIPT=oracle (single-question sub-calls at depth 1), MOCK_ECHO=1, MOCK_METRICS=1,
MOCK_MAX_MODEL_LEN=10^9 (prompt tokens = characters // 3), MOCK_LOG with MOCK_LOG_EXTRA=1.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/m8b_mock_check.py --out <scratch folder>
    --shard16k <validation-00003 parquet> --test-shards <test-00003>,<test-00016>
"""
import argparse, json, os, socket, subprocess, sys, time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SYS_P, SYS_L = "25241076648a8d40", "64ba1c0e5543f4f4"  # v5 / Step A system-prompt sha256 prefixes
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load_runner():
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_rlm", os.path.join(ROOT, "kernel", "run_rlm.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def with_mock(out, tag, env_extra, cmds):
    port, log = free_port(), os.path.join(out, f"mock_{tag}.jsonl")
    env = {**os.environ, "MOCK_SCRIPT": "oracle", "MOCK_ECHO": "1", "MOCK_METRICS": "1", "MOCK_MAX_MODEL_LEN": "1000000000",
           "MOCK_LOG": log, "MOCK_LOG_EXTRA": "1", **env_extra}
    p = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_openai.py"), str(port), os.path.join(out, "seen.json")], env=env)
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        codes = []
        for c in cmds:
            c = [x.replace("http://MOCK/v1", f"http://127.0.0.1:{port}/v1") for x in c]
            codes.append(subprocess.run(c, capture_output=True, text=True, timeout=1800).returncode)
    finally:
        p.terminate()
        p.wait(10)
    return codes, [json.loads(l) for l in open(log)] if os.path.exists(log) else []


def rows(path):
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--shard16k", required=True)
    ap.add_argument("--test-shards", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    r = load_runner()
    r.OUT = __import__("pathlib").Path(a.out)
    py, script, dl = sys.executable, os.path.join(ROOT, "kernel", "run_rlm.py"), time.time() + 10 ** 6
    pilot_ph, _ = r.m8b_session_phases("pilot")
    main_ph, _ = r.m8b_session_phases("main-1-of-2")
    cmd = lambda ph, extra: [py, "-I"] + r.worker_cmd(ph, py, script, "http://MOCK/v1", "qwen3-8b", dl)[1:] + extra
    pilot_cmds = [cmd(pilot_ph[0], ["--oolong-parquet", a.test_shards, "--resume-glob", ""]),
                  cmd(pilot_ph[1], ["--resume-glob", ""])]
    main_cmds = [cmd(main_ph[0], ["--task-range", "0:2", "--oolong-parquet", a.shard16k, "--resume-glob", ""])]
    think_ph = {**pilot_ph[0], "out": "think_control", "only": [r.M8B_PILOT_RUNS[-1]]}
    think_cmds = [cmd(think_ph, ["--oolong-parquet", a.test_shards, "--resume-glob", ""])]
    (pc, preq), (mc, mreq), (tc, treq) = (with_mock(a.out, "pilot", {}, pilot_cmds), with_mock(a.out, "main", {}, main_cmds),
                                          with_mock(a.out, "think", {"MOCK_THINK": "1"}, think_cmds))
    check("M1 worker exit codes 0 (pilot runs, stress, main, think control)", pc == [0, 0] and mc == [0] and tc == [0])

    pr = rows(os.path.join(a.out, "pilot8b", "results.jsonl"))
    check("M2 pilot: exactly the 5 listed run ids in order, all ok, model qwen3-8b, no score, R9 900 / 900.0 recorded",
          [x["run_id"] for x in pr] == r.M8B_PILOT_RUNS and all(x["status"] == "ok" and x["model"] == "qwen3-8b"
                                                                and x["score"] is None and x["subcall_socket_timeout_s"] == 900
                                                                and x["client_timeout_s"] == 900.0 for x in pr))
    d1 = [x for x in pr if x["depth"] == 1]
    check("M3 pilot d1 runs: sub-calls attempted = completed + 0 failed, logged in the trajectories; depth-0 runs blocked",
          all(x["subcalls_attempted"] == x["subcalls_completed"] > 0 and x["subcalls_failed"] == 0 for x in d1)
          and all(x["subcalls_blocked"] == x["subcalls_attempted"] > 0 for x in pr if x["depth"] == 0))
    check("M4 think-tag counters 0 in every pilot run, with root and sub-call responses checked",
          all(x["root_responses_with_think_tag"] == 0 and x["subcall_responses_with_think_tag"] == 0 for x in pr)
          and sum(x["root_responses_checked"] for x in pr) > 0 and sum(x["subcall_responses_checked"] for x in d1) > 0)
    st = json.load(open(os.path.join(a.out, "pilot8b_stress", "stress.json")))
    check("M5 stress phase: 20 of 20 completed, 0 failed, metrics available, generation-token delta 20,480, no tagged reply",
          st["completed"] == 20 and st["failed"] == 0 and st["metrics_available"] and st["metrics_delta"]["generation_tokens"] == 20480
          and st["replies_with_think_tag"] == 0 and not st["calibration"].get("fallback"))
    run_req = [q for q in preq if q.get("min_tokens") is None and q.get("max_tokens") != 1]
    check("M6 pilot requests: enable_thinking false and Connection close on every request; seed 1 on every run request",
          all(q["enable_thinking"] is False and q["connection"] == "close" for q in preq) and all(q["seed"] == 1 for q in run_req))
    sys_sha = Counter(q["system_sha"] for q in preq + mreq if q["kind"] == "root")
    check("M7 system prompts: only the v5 / Step A prefixes (P 25241076648a8d40; L and d1 64ba1c0e5543f4f4)",
          set(sys_sha) == {SYS_P, SYS_L})

    mr = rows(os.path.join(a.out, "m8b", "results.jsonl"))
    exp = [f"oolong_{t}_d{d}_L20000_s{s}" + (f"_{arm}" if d == 0 else "") for t in r.TASK_SETS["h40"][:2] for s in (1, 2, 3, 4)
           for d, arm in ((0, "P"), (0, "L"), (1, None))]
    check("M8 main (first 2 tasks): 24 runs in the expected order (per task and seed P, L, d1), all ok, scored, model qwen3-8b",
          [x["run_id"] for x in mr] == exp and all(x["status"] == "ok" and isinstance(x["score"], float) and x["model"] == "qwen3-8b" for x in mr))
    check("M9 main requests: enable_thinking false, Connection close, a seed on every request; think tags 0",
          all(q["enable_thinking"] is False and q["connection"] == "close" and q["seed"] in (1, 2, 3, 4) for q in mreq)
          and all(x["root_responses_with_think_tag"] == 0 and x["subcall_responses_with_think_tag"] == 0 for x in mr))
    tr = rows(os.path.join(a.out, "think_control", "results.jsonl"))
    check("M10 negative control (MOCK_THINK): the counters see the tags in root and sub-call responses",
          len(tr) == 1 and tr[0]["root_responses_with_think_tag"] == tr[0]["root_responses_checked"] > 0
          and tr[0]["subcall_responses_with_think_tag"] == tr[0]["subcall_responses_checked"] > 0)
    print(f"counts: pilot runs {len(pr)}, pilot requests {len(preq)}, main runs {len(mr)}, main requests {len(mreq)}, "
          f"root calls by system prefix {dict(sys_sha)}, pilot d1 sub-calls completed {sum(x['subcalls_completed'] for x in d1)}, "
          f"main d1 sub-calls completed {sum(x['subcalls_completed'] for x in mr if x['depth'] == 1)}, stress chunk "
          f"{st['chunk_latency_s']} s")
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
