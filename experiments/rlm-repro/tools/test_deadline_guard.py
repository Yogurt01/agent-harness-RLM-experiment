"""Tests of tools/deadline_guard.py on the ha-a runner of version 32 (tools/ha_build.build_text("ha-a"), the base of the
d1 baselines) with a scripted in-process OpenAI-compatible mock (no model, no dataset text in any reply; the worker test
reads two OOLONG rows of the local 16K shard but prints counts only).
  D1  apply(): anchors once, compiles, idempotence refused (a second apply fails), < 1 MiB
  D2  normal runs are unchanged: a 2-turn run that ends with answer["ready"] and a run that runs out of turns (default
      answer), each with single and batched sub-calls, give the same row (without wall_secs and guard_* fields) and the
      same request bodies (sha256, as a multiset: the prompts of one batched call reach the server concurrently, so their
      order differs between two runs of the old runner too) with the old and the guarded runner
  D3  stops inside a running block (task limit 8 s): endless llm_query, endless llm_query_batched, endless llm_query
      inside `except Exception`, inside a bare `except:`, a pure Python loop without sub-calls -> status "timeout",
      answer = the default answer, ended_by default_answer, stopped within 30 s of the limit
  D4  stops between calls (task limit 3 s): at a turn start, at a block start, during a root call that hangs
  D5  sub-call cap recorded only: cap 5 (test), 8 sub-calls -> status ok, 8 completed, cap passed, nothing blocked
  D6  every patched entry point is restored after the runs
  D7  hard stop through the real worker (subprocess; test-only arm override "lib"): a block that sleeps in C inside a bare
      `except:` loop -> row written by the watchdog (guard_stop "hard", lag 20-30 s, worker restarted); the restarted
      worker skips that run and finishes the next run normally
  D8  (--long) the order's test at the real limit: endless llm_query with task limit 900 s -> stopped within 900 + 30 s
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_deadline_guard.py [--long]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, socket, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SHARD = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "validation-00003-of-00009.parquet")
DEFAULT = "DEFAULT-ANSWER-MARKER"
RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def code(s):
    return "```repl\n" + s + "\n```"


SCRIPTS = {  # name -> (root delay s, [turn replies]); the last reply repeats
    "normal": (0, [code("a = llm_query('q1')\nb = llm_query('q2')\nc = llm_query_batched(['q3', 'q4', 'q5', 'q6'])\n"
                        "print(len(a), len(c))"),
                   code("answer['content'] = 'final ' + str(len(c))\nanswer['ready'] = True")]),
    "outofturns": (0, [code("x = llm_query('q')\nprint(len(x))"), code("y = llm_query_batched(['a', 'b'])\nprint(len(y))")]),
    "loop_single": (0, [code("i = 0\nwhile True:\n    r = llm_query('ping ' + str(i))\n    i += 1")]),
    "loop_batched": (0, [code("while True:\n    rs = llm_query_batched(['p'] * 4)")]),
    "loop_catch": (0, [code("while True:\n    try:\n        r = llm_query('p')\n    except Exception:\n        r = None")]),
    "loop_bare": (0, [code("while True:\n    try:\n        r = llm_query('p')\n    except:\n        pass")]),
    "busy": (0, [code("while True:\n    x = sum(range(1000))")]),
    "turn_start": (2, ["Thinking, no code yet."]),
    "block_start": (2, [code("x = 1")]),
    "root_hang": (0, [code("x = 1"), "HANG"]),
    "cap": (0, [code("rs = [llm_query('c' + str(i)) for i in range(8)]\nprint(len(rs))"),
                code("answer['content'] = 'done'\nanswer['ready'] = True")]),
    "hard": (0, [code("import time\nwhile True:\n    try:\n        time.sleep(1000)\n    except:\n        pass")]),
}


class Mock:
    def __init__(self, order=None):
        self.log, self.order, self.keys = [], order, {}
        mock = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                mock.log.append(hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest())
                msgs = body["messages"]
                if msgs[0]["role"] != "system":
                    time.sleep(0.01)
                    text = "sub-reply"
                elif msgs[-1]["role"] == "assistant" and msgs[-1]["content"].startswith("Please provide a final answer"):
                    text = DEFAULT
                else:
                    name = mock.script_of(msgs)
                    delay, turns = SCRIPTS[name]
                    k = sum(m["role"] == "assistant" for m in msgs)
                    text = turns[min(k, len(turns) - 1)]
                    if text == "HANG":
                        time.sleep(30)
                        text = "late"
                    elif delay:
                        time.sleep(delay)
                out = json.dumps({"id": "x", "object": "chat.completion", "created": 0, "model": body.get("model", "m"),
                                  "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                                               "finish_reason": "stop"}],
                                  "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18}}).encode()
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)
                except OSError:
                    pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def script_of(self, msgs):
        head = json.dumps(msgs[:3], sort_keys=True)
        if self.order is None:
            return next(n for n in SCRIPTS if f"SCRIPT:{n}." in head)
        k = hashlib.sha256(head.encode()).hexdigest()
        if k not in self.keys:
            self.keys[k] = self.order[min(len(self.keys), len(self.order) - 1)]
        return self.keys[k]


def task(name):
    ctx = "\n".join(f"synthetic line {i:04d} with filler text" for i in range(200))
    return {"task_id": f"t_{name}", "kind": "oolong", "prompt": ctx, "root_prompt": f"SCRIPT:{name}. Answer the question.",
            "datapoint": {"answer": "", "answer_type": ""}, "gold": "", "answer_type": "", "task": "",
            "context_len_tokens": 1000, "context_chars": len(ctx)}


def args_for(port, timeout, iters=12):
    return argparse.Namespace(depth1_patches=True, model="mock", base_url=f"http://127.0.0.1:{port}/v1", max_iterations=iters,
                              task_timeout=float(timeout), root_max_tokens=2048, sub_max_tokens=1024, oracle=False,
                              oracle_q=1.0, no_score=True)


def run(mod, mock, name, timeout, tmp, iters=12):
    out = os.path.join(tmp, f"{mod.__name__}_{name}")
    os.makedirs(out, exist_ok=True)
    mock.log.clear()
    t = time.monotonic()
    row = mod.run_one(task(name), 1, args_for(mock.port, timeout, iters), __import__("pathlib").Path(out), 20000, 1,
                      "_L20000_s1", "P")
    return row, list(mock.log), time.monotonic() - t


def strip(row):
    return {k: v for k, v in row.items() if k != "wall_secs" and not k.startswith("guard_")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--long", action="store_true")
    a = ap.parse_args()
    dg = load("deadline_guard", os.path.join(HERE, "deadline_guard.py"))
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    base = hab.build_text("ha-a")
    check("D0 base = the ha-a runner of version 32 (sha256 pinned in tools/ha_build.py)",
          hashlib.sha256(base.encode()).hexdigest() == hab.EXPECTED["ha-a"])
    text = dg.apply(base)
    try:
        dg.apply(text)
        twice = False
    except dg.Fail:
        twice = True
    compile(text, "guarded", "exec")
    check("D1 apply: compiles, < 1 MiB, a second apply is refused", twice and len(text.encode()) < 1048576)
    tmp = tempfile.mkdtemp(prefix="guardtest-")
    po, pn = os.path.join(tmp, "old_runner.py"), os.path.join(tmp, "new_runner.py")
    open(po, "w").write(base)
    open(pn, "w").write(text)
    old, new = load("old_runner", po), load("new_runner", pn)
    from rlm.core.lm_handler import LMHandler
    from rlm.core.rlm import RLM
    from rlm.environments.local_repl import LocalREPL
    import rlm.environments.local_repl as lr
    origs = (RLM._completion_turn, LocalREPL.execute_code, LMHandler.completion, lr.send_lm_request, lr.send_lm_request_batched)
    mock = Mock()

    # D2
    same = []
    for name, iters in (("normal", 12), ("outofturns", 3)):
        r0, l0, _ = run(old, mock, name, 900, tmp, iters)
        r1, l1, _ = run(new, mock, name, 900, tmp, iters)
        same.append(strip(r0) == strip(r1) and sorted(l0) == sorted(l1) and r1["guard_stop"] is None and r1["status"] == "ok")
        diff = sorted(k for k in set(strip(r0)) | set(strip(r1)) if strip(r0).get(k) != strip(r1).get(k))
        print(f"  {name}: rows equal {strip(r0) == strip(r1)} (differing keys {diff}), requests {len(l0)} vs {len(l1)} "
              f"equal as multisets {sorted(l0) == sorted(l1)}, ended_by {r1['ended_by']}, subcalls {r1['subcalls_completed']}")
    check("D2 normal runs unchanged (answer ready; out of turns -> default answer): same rows and request bodies", all(same))

    # D3
    ok3 = []
    for name in ("loop_single", "loop_batched", "loop_catch", "loop_bare", "busy"):
        r, _, secs = run(new, mock, name, 8, tmp)
        good = (r["status"] == "timeout" and r["response"] == DEFAULT and r["ended_by"] == "default_answer"
                and r["guard_stop"] in ("subcall", "poke") and r["guard_stop_lag_s"] <= 30 and secs <= 8 + 30)
        ok3.append(good)
        print(f"  {name}: status {r['status']} stop {r['guard_stop']} lag {r['guard_stop_lag_s']} s, run {secs:.1f} s, "
              f"pokes {r['guard_pokes']}, subcalls sent {r['guard_subcalls_sent']}, default answer {r['guard_default_answer_s']} s")
    check("D3 endless blocks (single, batched, except Exception, bare except, pure loop) stop within 30 s of the limit", all(ok3))

    # D4
    want = {"turn_start": "turn_start", "block_start": "block_start", "root_hang": "root_call"}
    ok4 = []
    for name, where in want.items():
        r, _, secs = run(new, mock, name, 3, tmp)
        ok4.append(r["status"] == "timeout" and r["guard_stop"] == where and r["response"] == DEFAULT and secs <= 3 + 30)
        print(f"  {name}: status {r['status']} stop {r['guard_stop']} lag {r['guard_stop_lag_s']} s, run {secs:.1f} s")
    check("D4 stops at a turn start, at a block start and during a hanging root call", all(ok4))

    # D5
    new.GUARD_SUBCALL_CAP = 5
    r, _, _ = run(new, mock, "cap", 900, tmp)
    new.GUARD_SUBCALL_CAP = 2000
    check("D5 cap recorded only: 8 sub-calls with cap 5 -> ok, 8 completed, cap passed",
          r["status"] == "ok" and r["subcalls_completed"] == 8 and r["guard_subcalls_sent"] == 8 and r["guard_cap_exceeded"]
          and r["guard_cap_exceeded_at_s"] is not None and r["guard_stop"] is None)

    # D6
    now = (RLM._completion_turn, LocalREPL.execute_code, LMHandler.completion, lr.send_lm_request, lr.send_lm_request_batched)
    check("D6 every patched entry point restored", now == origs)

    # D7
    anchor = '\nif __name__ == "__main__":\n'
    wtext = text.replace(anchor, '\nLH_D1_ARMS = ["lib"]  # test only (tools/test_deadline_guard.py D7)\n' + anchor, 1)
    pw = os.path.join(tmp, "worker_runner.py")
    open(pw, "w").write(wtext)
    wm = load("worker_runner", pw)
    import pyarrow.parquet as pq
    have = set(pq.read_table(SHARD, columns=["id"]).column("id").to_pylist())
    ids = [i for i in wm.TASK_SETS["v2"] if i in have][:2]
    run_ids = [f"oolong_{i}_d1_L20000_s1" for i in ids]
    wmock = Mock(order=["hard", "normal"])
    out = os.path.join(tmp, "worker_out")
    cmd = [sys.executable, "-I", pw, "--worker", "--base-url", f"http://127.0.0.1:{wmock.port}/v1", "--model", "mock",
           "--out", out, "--deadline", str(time.time() + 10 ** 6), "--configs", "20000:1", "--depths", "1", "--arms", "P",
           "--task-set", "v2", "--no-score", "--only-run-ids", ",".join(run_ids), "--oolong-parquet", SHARD,
           "--resume-glob", "", "--task-timeout", "6"]
    t = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    secs = time.monotonic() - t
    rows = [json.loads(l) for l in open(os.path.join(out, "results.jsonl"))] if os.path.exists(os.path.join(out, "results.jsonl")) else []
    wlog = open(os.path.join(out, "worker.log")).read() if os.path.exists(os.path.join(out, "worker.log")) else ""
    ok7 = (proc.returncode == 0 and len(rows) == 2 and len(ids) == 2 and [r["run_id"] for r in rows] == run_ids
           and rows[0]["status"] == "timeout" and rows[0]["guard_stop"] == "hard" and rows[0].get("guard_worker_restarted")
           and 20 <= rows[0]["guard_stop_lag_s"] <= 30 and rows[0]["response"] == DEFAULT and rows[0]["ended_by"] == "default_answer"
           and rows[1]["status"] == "ok" and rows[1]["guard_stop"] is None and wlog.count("restarting the worker") == 1
           and wlog.count(f"resume: skip {run_ids[0]}") == 1)
    print(f"  worker: exit {proc.returncode}, rows {len(rows)}, statuses {[r['status'] for r in rows]}, "
          f"stops {[r.get('guard_stop') for r in rows]}, lag {rows[0].get('guard_stop_lag_s') if rows else None} s, {secs:.1f} s")
    check("D7 hard stop: row by the watchdog, worker restarted, next run finished", ok7)

    # D8
    if a.long:
        r, _, secs = run(new, mock, "loop_single", 900, tmp)
        print(f"  long: status {r['status']} stop {r['guard_stop']} lag {r['guard_stop_lag_s']} s, run {secs:.1f} s "
              f"(default answer {r['guard_default_answer_s']} s), subcalls sent {r['guard_subcalls_sent']}")
        check("D8 endless llm_query at the real 900 s limit: stopped within 900 + 30 s",
              r["status"] == "timeout" and r["guard_stop_lag_s"] <= 30 and secs - (r["guard_default_answer_s"] or 0) <= 930
              and r["response"] == DEFAULT)
    print(f"{sum(RES)}/{len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
