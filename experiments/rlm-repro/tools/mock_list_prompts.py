"""Mock reproduction of the two new Step A-131K sub-call error types (2026-11-01; no model, no network beyond 127.0.0.1).

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/mock_list_prompts.py
Call sequence of the affected run (t26 seed 2, version 12), with placeholder prompts: llm_query_batched with a list of
160 lists of prompt strings; one successful llm_query; the same list-of-lists call; a correct flat 20-prompt call.
Real LMHandler and OpenAIClient (rlm @ d04208a) against tools/mock_openai.py; the runner's sub-call wrappers are imported
unchanged from kernel/run_rlm.py. Run with R6 splitting on and off; prints the per-call records (counts and error
types only). Recorded in the version-12 run: call 1 = 160 ValueError + 8 AttributeError, 160 AttributeError strings;
call 3 = 160 ValueError, 160 "llm() call failed" strings (results/stepA131k.md, "Error records and cause analysis")."""
import importlib.util, os, socket, subprocess, sys, time, json
RR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")  # experiments/rlm-repro
spec = importlib.util.spec_from_file_location("runner", os.path.join(RR, "kernel", "run_rlm.py"))
r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
from rlm.clients.openai import OpenAIClient
from rlm.core.lm_handler import LMHandler
from rlm.environments.local_repl import LocalREPL

def summary(rec):
    ex = {(x["where"], x["exc_type"], x["text"][:60]): x["count"] for x in rec.get("error_exceptions", [])}
    st = {x["text"][:60]: x["count"] for x in rec.get("error_strings", [])}
    return {"n": rec["n"], "chunks": rec.get("chunks"), "failed": rec.get("failed"), "completed": rec.get("completed"),
            "exceptions": {" | ".join(k): v for k, v in ex.items()}, "returned": st}

def run(split):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(RR, "tools", "mock_openai.py"), str(port), os.devnull],
                           env=dict(os.environ, MOCK_KEEPALIVE="1"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    client = OpenAIClient(api_key="EMPTY", model_name="mock", base_url=f"http://127.0.0.1:{port}/v1", max_retries=0,
                          default_headers={"Connection": "close"})
    h = LMHandler(client); h.start()
    e = LocalREPL(lm_handler_address=(h.host, h.port), context_payload="x", depth=1)
    nested = [[f"p{i}-{j}" for j in range(20)] for i in range(160)]
    with r.instrument_subcalls(block=False, split=split) as calls, r.subcall_error_capture():
        e._llm_query_batched(nested)
        e._llm_query("single")
        e._llm_query_batched(nested)
        e._llm_query_batched(nested[0])
    h.stop(); srv.terminate()
    return [summary(c) for c in calls]

for split in (True, False):
    print("split =", split)
    for i, c in enumerate(run(split)):
        print(" call", i + 1, json.dumps(c))
