"""Tests for the runner's sub-call error recording (kernel/run_rlm.py, since 2026-10-27). No model, no network.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/test_subcall_errors.py
1. socket-level failure (REPL -> handler): socket_request raises -> every prompt returns "Error: Request failed: ...";
   the record carries the exception type and text.
2. server failure via tools/mock_openai.py with MOCK_FAIL_SUB=1 (HTTP 500 on every sub-call): per-prompt
   "Error: llm() call failed - ..." strings, exceptions noted in client.acompletion.
3. success: no error fields.
Recorded texts are checked to contain no prompt text.
"""
import importlib.util, os, socket, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

import rlm.core.comms_utils as cu
from rlm.clients.openai import OpenAIClient
from rlm.core.lm_handler import LMHandler
from rlm.environments.local_repl import LocalREPL

PROMPTS = [f"secret-prompt-{i}" for i in range(5)]
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS" if ok else "FAIL"), name, detail)


def no_prompt_text(rec):
    blob = repr(rec.get("error_strings")) + repr(rec.get("error_exceptions"))
    return "secret-prompt" not in blob


# 1. socket-level failure
orig_sock = cu.socket_request
def boom(*a, **k):
    raise ConnectionResetError("connection reset by handler (test)")
cu.socket_request = boom
env = LocalREPL(lm_handler_address=("127.0.0.1", 9), context_payload="x", depth=1)
with r.instrument_subcalls(block=False, split=True) as calls, r.subcall_error_capture():
    out = env._llm_query_batched(PROMPTS)
cu.socket_request = orig_sock
rec = calls[-1]
check("socket failure: all prompts failed", rec["failed"] == 5 and all(o.startswith("Error:") for o in out), rec.get("failed"))
check("socket failure: exception type and text recorded",
      rec.get("error_exceptions") and rec["error_exceptions"][0]["exc_type"] == "ConnectionResetError"
      and rec["error_exceptions"][0]["where"] == "socket_request" and rec["error_exceptions"][0]["count"] == 1, rec.get("error_exceptions"))
check("socket failure: returned strings recorded (one distinct, count 5)",
      rec.get("error_strings") and rec["error_strings"][0]["count"] == 5 and rec["error_strings"][0]["text"].startswith("Error: Request failed"), rec.get("error_strings"))
check("socket failure: no prompt text in the record", no_prompt_text(rec))

# 2./3. mock server, real handler and client
def run_mock(fail):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    envv = dict(os.environ, MOCK_KEEPALIVE="1", **({"MOCK_FAIL_SUB": "1"} if fail else {}))
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_openai.py"), str(port), os.devnull], env=envv,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    client = OpenAIClient(api_key="EMPTY", model_name="mock", base_url=f"http://127.0.0.1:{port}/v1", max_retries=0,
                          default_headers={"Connection": "close"})
    h = LMHandler(client); h.start()
    e = LocalREPL(lm_handler_address=(h.host, h.port), context_payload="x", depth=1)
    with r.instrument_subcalls(block=False, split=True) as calls, r.subcall_error_capture():
        out = e._llm_query_batched(PROMPTS)
        one = e._llm_query("secret-prompt-single")
    h.stop(); srv.terminate()
    return calls, out, one

calls, out, one = run_mock(fail=True)
b, s1 = calls[0], calls[1]
check("HTTP 500: batched prompts failed", b["failed"] == 5, b.get("failed"))
acomp = [x for x in b.get("error_exceptions", []) if x["where"] == "client.acompletion"]
check("HTTP 500: batched exceptions noted in client.acompletion (5, InternalServerError)",
      sum(x["count"] for x in acomp) == 5 and all(x["exc_type"] == "InternalServerError" for x in acomp), acomp)
# Library behaviour found with this test (rlm @ d04208a): when every prompt of a batch fails and the sub-client has had
# no successful call, LMHandler._handle_batched raises in client.get_last_usage(); the whole request then fails with
# that error, and the per-prompt errors are not returned to the REPL.
hb = [x for x in b.get("error_exceptions", []) if x["where"] == "handler.batched"]
check("HTTP 500: whole-batch handler error recorded (AttributeError in get_last_usage)",
      len(hb) == 1 and hb[0]["exc_type"] == "AttributeError" and "last_prompt_tokens" in hb[0]["text"], hb)
check("HTTP 500: returned strings carry the handler error", all("last_prompt_tokens" in x["text"] for x in b.get("error_strings", [])),
      b.get("error_strings"))
check("HTTP 500: single call failed with exception noted in client.completion",
      s1["failed"] == 1 and any(x["where"] == "client.completion" for x in s1.get("error_exceptions", [])), s1.get("error_exceptions"))
check("HTTP 500: texts at most 200 characters, no prompt text",
      all(len(x["text"]) <= 200 for c in calls for x in c.get("error_strings", []) + c.get("error_exceptions", []))
      and no_prompt_text(b) and no_prompt_text(s1))
calls, out, one = run_mock(fail=False)
check("success: no error fields", all("error_strings" not in c and "error_exceptions" not in c for c in calls)
      and calls[0]["completed"] == 5 and calls[1]["completed"] == 1)
check("wrappers restored", cu.socket_request is orig_sock)
print(f"{13 - fails} passed, {fails} failed")
sys.exit(1 if fails else 0)
