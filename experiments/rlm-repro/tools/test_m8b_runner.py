"""Checks of the runner for the second-model experiment (Qwen3-8B at 16K, family "second model"; PROPOSED 2026-11-06).
COUNTS, IDS AND HASHES ONLY: never prints prompts, context text, questions, labels or replies.

A. Constants (no data): MODELS (Qwen3-8B at b968826d, one entry, no fallback); the session variants (M8B_SESSION "pilot"
   in the file; "main-i-of-k" for k = 2, 3): phases, caps, worker commands, task ranges; the union of the main sessions'
   run ids = the 480 h40 runs (P, L, d1 x seeds 1-4) without overlap, in the run-id format of v5 and Step A; the pilot
   task set and runs = tools/m8b_pilot.json (wrep40 tasks, none in h40 or the 10 held-out tasks; 4B times = version 15);
   R9 constants and the library defaults they replace; stress constants.
B. R9 on the library's own path (installed rlms @ d04208a; LMHandler + OpenAIClient + tools/mock_openai.py with a 2 s
   delay): a socket timeout below the delay fails every prompt of a chunk, one above it succeeds; single requests alike;
   an explicit caller timeout is kept; the library names are restored after the context (also after an exception);
   below the threshold the replies are identical with and without R9.
C. Thinking checks: sanity_check against the mock (no tag in the reply, a tag in the positive control, only counts of the
   control kept); a think tag in the reply or a control without tag is fatal; THINK_CONTROL False sends no control;
   think_tag_counts on synthetic trajectories.
D. Stress batch against the mock (/metrics on, 2 s delay): 20 prompts, sizes from the calibration, 20 completed,
   min_tokens 1,024 and enable_thinking false on all 20 requests, Connection close, seed 1, generation-token delta
   20 x 1,024, metrics sampled; with failing sub-calls: 20 failed and recorded, no exception; without /metrics: recorded
   as unavailable; stress.json holds no string longer than 300 characters.
E. Data (local sha256-checked shards): the h40 tasks and the 3 pilot tasks load identically with the version-16 runner
   (commit 66c839a, sha256 c37b7676a05f6cfd...): prompt, root prompt, datapoint, gold.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/test_m8b_runner.py --shard16k <validation-00003 parquet>
    --test-shards <test-00003>,<test-00016> [--wrep outputs/wrep/wrep/results.jsonl]
"""
import argparse, hashlib, importlib.util, inspect, json, os, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FAILS = []
V16_COMMIT, V16_SHA = "66c839a", "c37b7676a05f6cfd7a41a12f5ebae9d705660d8025976bab73d07b9a1da6eafe"


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Mock:
    def __init__(self, tmp, **env):
        self.port, self.log = free_port(), os.path.join(tmp, f"mock_{time.time_ns()}.jsonl")
        e = {**os.environ, "MOCK_LOG": self.log, "MOCK_LOG_EXTRA": "1", **{k: str(v) for k, v in env.items()}}
        self.p = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_openai.py"), str(self.port),
                                   os.path.join(tmp, "seen.json")], env=e)
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", self.port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)

    def requests(self):
        return [json.loads(l) for l in open(self.log)] if os.path.exists(self.log) else []

    def stop(self):
        self.p.terminate()
        self.p.wait(10)


def worker_loop_ids(r, ph):
    """The worker's loop and run-id expression (worker() in the runner), applied to the task ids without loading data."""
    ids = r.TASK_SETS[ph["task_set"]]
    lo, _, hi = (ph.get("task_range") or "").partition(":")
    ids = ids[int(lo or 0): int(hi) if hi else len(ids)]
    configs = [(int(c.split(":")[0]), int(c.split(":")[1])) for c in ph["configs"].split(",") if c]
    arms = [a for a in ph["arms"].split(",") if a]
    out = []
    for t in ids:
        for limit, seed in configs:
            for d in [int(x) for x in ph["depths"].split(",")]:
                for a in (arms if d == 0 else ["lib"]):
                    tag = f"_L{limit}_s{seed}" + (f"_{a}" if arms != ["P"] and d == 0 else "")
                    rid = f"oolong_{t}_d{d}{tag}"
                    if not ph.get("only") or rid in ph["only"]:
                        out.append(rid)
    return out


def part_a(r, wrep):
    pilot = json.load(open(os.path.join(HERE, "m8b_pilot.json")))
    held = set(json.load(open(os.path.join(HERE, "oolong_pick_v5.json")))["held_out_10"])
    check("A1 MODELS: only Qwen/Qwen3-8B, served qwen3-8b, revision b968826d9c46dd6066d109eabc6255188de91218 (no fallback)",
          r.MODELS == [("Qwen/Qwen3-8B", "qwen3-8b", "b968826d9c46dd6066d109eabc6255188de91218")])
    ph, cap = r.m8b_session_phases("pilot")
    check("A2 file state: M8B_SESSION 'pilot', PHASES and cap = the pilot session (5,400 s)",
          r.M8B_SESSION == "pilot" and r.PHASES == ph and r.KAGGLE_BUDGET_S == cap == 5400)
    check("A3 pilot phase 1: out pilot8b, seed 1, depths 0,1, arms P,L, task set pilot8b, no scores, the 5 listed runs, "
          "reserve STRESS_RESERVE_S; phase 2: stress, out pilot8b_stress",
          len(ph) == 2 and ph[0]["out"] == "pilot8b" and ph[0]["configs"] == "20000:1" and ph[0]["depths"] == "0,1"
          and ph[0]["arms"] == "P,L" and ph[0]["task_set"] == "pilot8b" and ph[0]["no_score"] is True
          and ph[0]["only"] == pilot["run_ids"] and ph[0]["reserve_s"] == r.STRESS_RESERVE_S == 1200
          and not ph[0].get("oracle") and ph[1]["out"] == "pilot8b_stress" and ph[1].get("stress") is True and ph[1]["reserve_s"] == 0)
    order = worker_loop_ids(r, ph[0])
    check("A4 pilot run order (worker loop): P, L and d1 of the first drawn task, then d1, d1",
          order == pilot["run_ids"] and len(order) == 5)
    t = r.TASK_SETS["pilot8b"]
    check("A5 pilot tasks = tools/m8b_pilot.json, all in wrep40, none in h40 or the 10 held-out 16K tasks",
          t == pilot["task_ids"] and set(t) <= set(r.OOLONG_IDS_WREP) and not set(t) & set(r.TASK_SETS["h40"]) and not set(t) & held)
    if wrep:
        rows = {}
        for line in open(wrep):
            d = json.loads(line)
            rows.setdefault(d["run_id"], d)
        check("A6 every pilot run id is an ok version-15 run (Qwen3-4B) and its wall_secs equals the json",
              all(rows.get(x, {}).get("status") == "ok" and rows[x]["wall_secs"] == pilot["qwen3_4b_wall_secs_version15"][x]
                  and rows[x].get("model") == "qwen3-4b-instruct-2507" for x in pilot["run_ids"]))
    cmd1 = r.worker_cmd(ph[0], "py", "s.py", "http://x/v1", "qwen3-8b", 1.0)
    cmd2 = r.worker_cmd(ph[1], "py", "s.py", "http://x/v1", "qwen3-8b", 1.0)
    check("A7 pilot worker commands: phase 1 --no-score and the 5 ids, no --stress; phase 2 --stress --no-score",
          "--no-score" in cmd1 and len(cmd1[cmd1.index("--only-run-ids") + 1].split(",")) == 5 and "--stress" not in cmd1
          and "--stress" in cmd2 and "--no-score" in cmd2 and "--only-run-ids" not in cmd2 and "--task-range" not in cmd1 + cmd2)
    all_runs, ok = [], True
    h40 = r.TASK_SETS["h40"]
    for k in (2, 3):
        rng = r.m8b_task_ranges(k)
        ok &= rng[0][0] == 0 and rng[-1][1] == 40 and all(a[1] == b[0] for a, b in zip(rng, rng[1:]))
        runs_k = []
        for i in range(1, k + 1):
            p, c = r.m8b_session_phases(f"main-{i}-of-{k}")
            q = p[0]
            ok &= (len(p) == 1 and c == 41400 and q["out"] == "m8b" and q["task_set"] == "h40" and q["depths"] == "0,1"
                   and q["arms"] == "P,L" and q["configs"] == "20000:1,20000:2,20000:3,20000:4" and q["no_score"] is False
                   and q["task_range"] == f"{rng[i - 1][0]}:{rng[i - 1][1]}" and not q.get("only") and not q.get("oracle")
                   and not q.get("start_guard_s") and q["reserve_s"] == 0 and not q.get("stress"))
            cmd = r.worker_cmd(q, "py", "s.py", "http://x/v1", "qwen3-8b", 1.0)
            ok &= (cmd[cmd.index("--task-range") + 1] == q["task_range"] and not {"--no-score", "--oracle", "--only-run-ids",
                                                                                   "--start-guard-s", "--stress"} & set(cmd))
            runs_k += worker_loop_ids(r, q)
        expect = [f"oolong_{t}_d{d}_L20000_s{s}" + (f"_{a}" if d == 0 else "") for t in h40 for s in (1, 2, 3, 4)
                  for d, a in ((0, "P"), (0, "L"), (1, None))]
        ok &= runs_k == expect and len(set(runs_k)) == 480
        all_runs.append(runs_k)
    check("A8 main sessions (k = 2: 20/20, k = 3: 14/13/13 tasks): h40, seeds 1-4, P, L, d1, scored, cap 41,400 s, "
          "default start guard, --task-range in the command; each k covers the 480 runs once, in v5 / Step A id format",
          ok and r.m8b_task_ranges(2) == [(0, 20), (20, 40)] and r.m8b_task_ranges(3) == [(0, 14), (14, 27), (27, 40)])
    bad = False
    try:
        r.m8b_session_phases("main-3-of-2")
    except ValueError:
        bad = True
    check("A9 unknown or impossible session names are refused", bad and r.M8B_SESSIONS == (
        "pilot", "main-1-of-2", "main-2-of-2", "main-1-of-3", "main-2-of-3", "main-3-of-3"))
    import rlm.core.comms_utils as cu
    check("A10 R9 constants 900 s / 900.0 s; library defaults 300 s (socket_request, send_lm_request, send_lm_request_batched)",
          r.SUBCALL_SOCKET_TIMEOUT_S == 900 and r.CLIENT_TIMEOUT_S == 900.0
          and all(inspect.signature(f).parameters["timeout"].default == 300
                  for f in (cu.socket_request, cu.send_lm_request, cu.send_lm_request_batched)))
    check("A11 unchanged settings: MAX_MODEL_LEN 32768, patches on, batch chunks <= 20, 20,000-character cut; "
          "THINK_CONTROL on; stress 16,000 + 19 x 2,700 tokens, min_tokens 1,024",
          r.MAX_MODEL_LEN == 32768 and r.DEPTH1_PATCHES and r.SUBCALL_BATCH_MAX == 20 and r.REPL_TRUNCATION_CHARS == 20000
          and r.THINK_CONTROL and r.STRESS_PROMPT_TOKENS == [16000] + [2700] * 19 and r.STRESS_MIN_TOKENS == 1024)


def part_b(r, tmp):
    from rlm.clients import get_client
    from rlm.core.comms_utils import LMRequest
    from rlm.core.lm_handler import LMHandler
    import rlm.core.comms_utils as cu
    import rlm.environments.local_repl as lr

    def handler(port):
        c = get_client("vllm", {"model_name": "qwen3-8b", "base_url": f"http://127.0.0.1:{port}/v1", "api_key": "EMPTY",
                                "timeout": 60.0, "default_headers": {"Connection": "close"},
                                "sampling_args": {"max_tokens": 8, "extra_body": {"chat_template_kwargs": {"enable_thinking": False}}}})
        h = LMHandler(c)
        h.start()
        return h

    slow = Mock(tmp, MOCK_DELAY="2", MOCK_ECHO="1")
    try:
        h = handler(slow.port)
        with r.subcall_timeouts(1):
            short = lr.send_lm_request_batched(h.address, ["a", "b", "c"], depth=1)
            short1 = lr.send_lm_request(h.address, LMRequest(prompt="a", depth=1))
        with r.subcall_timeouts(8):
            long_ = lr.send_lm_request_batched(h.address, ["a", "b", "c"], depth=1)
            long1 = lr.send_lm_request(h.address, LMRequest(prompt="a", depth=1))
            kept = lr.send_lm_request_batched(h.address, ["a"], timeout=1, depth=1)
        h.stop()
    finally:
        slow.stop()
    check("B1 batched chunk: socket timeout 1 s < 2 s delay -> every prompt fails 'timed out'; 8 s -> every prompt succeeds",
          all((not x.success) and "timed out" in (x.error or "") for x in short) and all(x.success for x in long_)
          and [x.chat_completion.response for x in long_] == ["sub-answer:a", "sub-answer:b", "sub-answer:c"])
    check("B2 single request: 1 s fails, 8 s succeeds", (not short1.success) and long1.success)
    check("B3 an explicit caller timeout is kept inside the context", all(not x.success for x in kept))
    restored = lr.send_lm_request is cu.send_lm_request and lr.send_lm_request_batched is cu.send_lm_request_batched
    try:
        with r.subcall_timeouts(5):
            raise KeyError("x")
    except KeyError:
        pass
    check("B4 library names restored after the context, also after an exception",
          restored and lr.send_lm_request is cu.send_lm_request and lr.send_lm_request_batched is cu.send_lm_request_batched)
    fast = Mock(tmp, MOCK_ECHO="1")
    try:
        h = handler(fast.port)
        plain = [x.chat_completion.response for x in lr.send_lm_request_batched(h.address, ["p", "q"], depth=1)]
        with r.subcall_timeouts():
            patched = [x.chat_completion.response for x in lr.send_lm_request_batched(h.address, ["p", "q"], depth=1)]
        h.stop()
    finally:
        fast.stop()
    check("B5 below the threshold the replies are identical with and without R9", plain == patched == ["sub-answer:p", "sub-answer:q"])


def part_c(r, tmp):
    m = Mock(tmp, MOCK_SANITY="1")
    try:
        out = r.sanity_check("qwen3-8b", port=m.port)
        reqs = m.requests()
    finally:
        m.stop()
    check("C1 sanity: reply 42 without think tag; positive control shows tags; control keeps counts and usage only; "
          "two requests (enable_thinking false, then true)",
          out["reply"] == "42" and out["think_tags_reply"] == 0 and out["think_control"]["think_tags"] >= 1
          and set(out["think_control"]) == {"think_tags", "usage"} and [q["enable_thinking"] for q in reqs] == [False, True])
    for name, env, needle in (("C2 a think tag in the non-thinking reply is fatal", {"MOCK_SANITY": "1", "MOCK_THINK": "1"}, "think tag"),
                              ("C3 a positive control without tag is fatal", {"MOCK_SANITY": "1", "MOCK_NO_THINK_CONTROL": "1"}, "positive control")):
        m = Mock(tmp, **env)
        try:
            try:
                r.sanity_check("qwen3-8b", port=m.port)
                raised = ""
            except RuntimeError as e:
                raised = str(e)
        finally:
            m.stop()
        check(name, needle in raised)
    m = Mock(tmp, MOCK_SANITY="1")
    try:
        r.THINK_CONTROL = False
        out = r.sanity_check("qwen3-8b", port=m.port)
        reqs = m.requests()
    finally:
        r.THINK_CONTROL = True
        m.stop()
    check("C4 THINK_CONTROL False: one request, no control", len(reqs) == 1 and "think_control" not in out)
    o, c = "<" + "think>", "</" + "think>"
    traj = {"iterations": [
        {"response": "plain", "code_blocks": [{"result": {"rlm_calls": [{"response": "x"}, {"response": o + "y" + c}]}}]},
        {"response": o + "\n\n" + c + "\n\ncode", "code_blocks": [{"result": {}}]},
        {"response": None, "code_blocks": [{"result": {"rlm_calls": [{"prompt": "p"}]}}]}]}
    check("C5 think_tag_counts: 2 root responses checked (1 with a tag), 2 sub-call responses (1 with a tag); empty input",
          r.think_tag_counts(traj) == {"root_responses_checked": 2, "root_responses_with_think_tag": 1,
                                       "subcall_responses_checked": 2, "subcall_responses_with_think_tag": 1}
          and r.think_tag_counts(None)["root_responses_checked"] == 0 and r.think_tag_count(o + c + c) == 3)


def stress_run(tmp, env, tag):
    m = Mock(tmp, MOCK_MAX_MODEL_LEN="1000000000", **env)
    out = os.path.join(tmp, f"stress_{tag}")
    try:
        p = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "kernel", "run_rlm.py"), "--worker", "--stress",
                            "--base-url", f"http://127.0.0.1:{m.port}/v1", "--model", "qwen3-8b", "--out", out],
                           capture_output=True, text=True, timeout=300)
        reqs = m.requests()
    finally:
        m.stop()
    rep = json.load(open(os.path.join(out, "stress.json"))) if os.path.exists(os.path.join(out, "stress.json")) else {}
    return p.returncode, rep, reqs


def part_d(r, tmp):
    code, rep, reqs = stress_run(tmp, {"MOCK_METRICS": "1", "MOCK_DELAY": "2"}, "ok")
    sub = [q for q in reqs if q["max_tokens"] == 1024]
    ratio = rep.get("calibration", {}).get("chars_per_token", 0)
    check("D1 stress: exit 0; 20 prompts with sizes int(tokens x calibrated chars per token); 20 completed, 0 failed",
          code == 0 and rep.get("prompts") == 20 and rep.get("completed") == 20 and rep.get("failed") == 0
          and rep["prompt_chars_target"] == [int(n * (rep["calibration"]["chars"] / rep["calibration"]["prompt_tokens"]))
                                             for n in r.STRESS_PROMPT_TOKENS]
          and all(t - 1 <= x <= t for x, t in zip(rep["prompt_chars_sent"], rep["prompt_chars_target"])) and ratio > 0
          and not rep["calibration"].get("fallback"))
    check("D2 stress requests: 20 with min_tokens 1,024, max_tokens 1,024, enable_thinking false, Connection close, seed 1",
          len(sub) == 20 and all(q["min_tokens"] == 1024 and q["enable_thinking"] is False and q["connection"] == "close"
                                 and q["seed"] == 1 and q["top_k"] == 20 for q in sub))
    check("D3 stress metrics: available, sampled, running max >= 1, generation-token delta 20 x 1,024, latency and R9 recorded",
          rep.get("metrics_available") and rep.get("samples", 0) >= 1 and (rep["metrics_max"]["running"] or 0) >= 1
          and rep["metrics_delta"].get("generation_tokens") == 20 * 1024 and rep["chunk_latency_s"] > 0
          and rep["subcall_socket_timeout_s"] == 900 and rep["batch_max_concurrent"] == 16 and rep["replies_with_think_tag"] == 0)
    longest = max((len(v) for v in json.dumps(rep).split('"')), default=0)
    check("D4 stress.json holds no string longer than 300 characters (no prompt or reply text)", longest <= 300)
    code, rep, _ = stress_run(tmp, {"MOCK_METRICS": "1", "MOCK_FAIL_SUB": "1"}, "fail")
    check("D5 failing sub-calls (the calibration fails too): exit 0, calibration error recorded with the fixed ratio, "
          "20 failed with their error text recorded",
          code == 0 and rep.get("failed") == 20 and rep.get("completed") == 0 and sum(e["count"] for e in rep["errors"]) == 20
          and rep["calibration"].get("fallback") is True and rep["calibration"]["chars_per_token"] == 3.0)
    code, rep, _ = stress_run(tmp, {}, "nometrics")
    check("D6 without /metrics: completes, metrics_available false", code == 0 and rep.get("completed") == 20
          and rep.get("metrics_available") is False)


def part_e(r, shard16k, test_shards):
    src = subprocess.run(["git", "show", f"{V16_COMMIT}:experiments/rlm-repro/kernel/run_rlm.py"], capture_output=True,
                         cwd=ROOT, check=True).stdout
    check("E0 version-16 runner from git has sha256 c37b7676a05f6cfd...", hashlib.sha256(src).hexdigest() == V16_SHA)
    with tempfile.NamedTemporaryFile("wb", suffix=".py", delete=False) as f:
        f.write(src)
    try:
        old = load("run_rlm_v16", f.name)
    finally:
        os.unlink(f.name)
    key = lambda t: (t["task_id"], t["prompt"], t["root_prompt"], json.dumps(t["datapoint"], sort_keys=True, default=str), str(t["gold"]))
    a = [key(t) for t in r.load_oolong_tasks(shard16k, r.TASK_SETS["h40"])]
    b = [key(t) for t in old.load_oolong_tasks(shard16k, old.TASK_SETS["h40"])]
    check("E1 h40 loads identically with the version-16 runner (40 tasks)", len(a) == 40 and a == b)
    paths = ",".join(test_shards)
    a = [key(t) for t in r.load_oolong_tasks(paths, r.TASK_SETS["pilot8b"])]
    b = [key(t) for t in old.load_oolong_tasks(paths, r.TASK_SETS["pilot8b"])]
    check("E2 the 3 pilot tasks load identically with the version-16 runner", len(a) == 3 and a == b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard16k", required=True)
    ap.add_argument("--test-shards", required=True)
    ap.add_argument("--wrep", default=os.path.join(ROOT, "outputs", "wrep", "wrep", "results.jsonl"))
    a = ap.parse_args()
    r = load("run_rlm", os.path.join(ROOT, "kernel", "run_rlm.py"))
    with tempfile.TemporaryDirectory() as tmp:
        part_a(r, a.wrep if os.path.exists(a.wrep) else None)
        part_b(r, tmp)
        part_c(r, tmp)
        part_d(r, tmp)
        part_e(r, a.shard16k, a.test_shards.split(","))
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
