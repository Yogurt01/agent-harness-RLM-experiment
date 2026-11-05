"""Mock dry run of the 131K prompt-effect session ("b131k"; docs/gap1-go-stop-rules.md, "131K prompt effect on new
windows"; PROPOSED 2026-11-06): runs the bootstrap's own worker command (worker_cmd of the runner's phase) with an appended
--task-range 0:8 (the first task of each window: 8 tasks x 4 seeds x P', L = 64 runs) against tools/mock_openai.py
(MOCK_SCRIPT=long: prints of 1,500 / 4,000 / 30,000 characters; MOCK_MAX_MODEL_LEN=65536; MOCK_LOG with MOCK_LOG_EXTRA
and MOCK_LOG_MSG1, written to the scratch --out folder only, because the metadata message holds task text) and checks the
outputs. COUNTS, IDS AND HASH PREFIXES ONLY: never prints prompts, replies, context text or labels.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/b131k_mock_check.py --out <scratch folder>
    --test-shards <the six 131K test shards>
"""
import argparse, glob, json, os, socket, subprocess, sys, time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SYS_P, SYS_L = "25241076648a8d40", "64ba1c0e5543f4f4"
SUBCALL_SENTENCE = "Each sub-LLM call can handle roughly ~100k tokens at once."
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--test-shards", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_rlm", os.path.join(ROOT, "kernel", "run_rlm.py"))
    r = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r)
    r.OUT = __import__("pathlib").Path(a.out)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    log = os.path.join(a.out, "mock_requests.jsonl")
    env = {**os.environ, "MOCK_SCRIPT": "long", "MOCK_MAX_MODEL_LEN": "65536", "MOCK_LOG": log, "MOCK_LOG_EXTRA": "1",
           "MOCK_LOG_MSG1": "1"}
    p = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_openai.py"), str(port), os.path.join(a.out, "seen.json")], env=env)
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        cmd = r.worker_cmd(r.PHASES[0], sys.executable, os.path.join(ROOT, "kernel", "run_rlm.py"), f"http://127.0.0.1:{port}/v1",
                           r.MODELS[0][1], time.time() + 10 ** 6)
        cmd = [cmd[0], "-I"] + cmd[1:] + ["--task-range", "0:8", "--oolong-parquet", a.test_shards, "--resume-glob", ""]
        code = subprocess.run(cmd, capture_output=True, text=True, timeout=3600).returncode
    finally:
        p.terminate()
        p.wait(10)
    out = os.path.join(a.out, "b131k")
    rows = [json.loads(l) for l in open(os.path.join(out, "results.jsonl"))]
    reqs = [json.loads(l) for l in open(log)]
    first8 = r.TASK_SETS["b131k"][:8]
    exp = [f"oolong_{t}_d0_L20000_s{s}_{arm}" for t in first8 for s in (1, 2, 3, 4) for arm in ("Pc", "L")]
    check("M1 worker exit 0; 64 runs in the expected order (per task and seed P' then L), all ok and scored, model qwen3-4b-instruct-2507",
          code == 0 and [x["run_id"] for x in rows] == exp and all(x["status"] == "ok" and isinstance(x["score"], float)
                                                                   and x["model"] == "qwen3-4b-instruct-2507" for x in rows))
    check("M2 R9 off recorded on every run (client 600 s, socket 300 s); depth 0; no oracle fields; think-tag counters 0",
          all(x["client_timeout_s"] == 600.0 and x["subcall_socket_timeout_s"] == 300 and x["depth"] == 0
              and "subcalls_oracle" not in x and x["root_responses_with_think_tag"] == 0 for x in rows))
    dv = json.load(open(os.path.join(out, "data_versions.json")))
    check("M3 data: the 6 shards of the 8 windows loaded, every sha256 as the reference",
          len(dv["shards"]) == 6 and all(s["sha256_matches"] for s in dv["shards"]))
    roots = [q for q in reqs if q["kind"] == "root"]
    check("M4 every request: enable_thinking false, Connection close, a seed 1-4, max_tokens 2048",
          len(roots) == len(reqs) > 0 and all(q["enable_thinking"] is False and q["connection"] == "close"
                                              and q["seed"] in (1, 2, 3, 4) and q["max_tokens"] == 2048 for q in reqs))
    sysc = Counter(q["system_sha"] for q in roots)
    # requests are sequential and in run order: assign them to runs by the iteration counts of the rows
    k, per_run = 0, []
    for x in rows:
        per_run.append((x["arm"], roots[k:k + x["iterations"]]))
        k += x["iterations"]
    ok_sys = k == len(roots) and all(all(q["system_sha"] == (SYS_P if arm == "Pc" else SYS_L) for q in qs) for arm, qs in per_run)
    ok_meta = all(all((SUBCALL_SENTENCE in q.get("msg1", "")) == (arm == "L") for q in qs) for arm, qs in per_run)
    check("M5 system prompts: P' = P's (25241076648a8d40), L = 64ba1c0e5543f4f4; the metadata message holds the sub-LLM "
          "sentence for L and not for P'", ok_sys and ok_meta and set(sysc) == {SYS_P, SYS_L})
    ins = {ds: r.question_instruction(ds) for ds in r.B131K_DATASETS}
    trec = r.question_instruction("trec_coarse")
    hits_neutral = hits_trec = 0
    for x in rows:
        ds = next(d for d, v in r.B131K_DATASETS.items() if int(x["task_id"].split("_")[1]) in v)
        txt = "".join(open(f, errors="ignore").read() for f in glob.glob(os.path.join(out, "trajectories", x["run_id"], "*.jsonl")))
        hits_neutral += ins[ds] in txt
        hits_trec += trec in txt
    check("M6 the dataset-neutral instruction is in all 64 trajectories, the trec_coarse instruction in none",
          hits_neutral == 64 and hits_trec == 0)
    mx = max(max(t.get("stdout_chars") or [0]) for x in rows for t in x.get("turn_outputs") or [{}])
    check("M7 per-turn stdout records present (binding counts); the 30,000-character print recorded; sub-calls blocked",
          mx >= 30000 and all(x["subcalls_blocked"] == x["subcalls_attempted"] for x in rows))
    print(f"counts: runs {len(rows)}, requests {len(reqs)}, root calls by system prefix {dict(sysc)}, max stdout per turn {mx}")
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
