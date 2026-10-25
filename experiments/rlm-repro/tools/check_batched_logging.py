"""Local check (mock server, no GPU): do repeated llm_query_batched calls in one REPL block all get logged?

Mimics v3's pattern (388 prompts in 20-prompt batches inside one block) against tools/mock_openai.py,
using the unmodified library's LMHandler + LocalREPL + OpenAIClient, and reports per-batch errors and
how many calls end up in REPLResult.rlm_calls.

Usage: python tools/check_batched_logging.py <port of a running mock_openai.py> [batch_size] [n_prompts]
"""

import sys

from rlm.clients.openai import OpenAIClient
from rlm.core.lm_handler import LMHandler
from rlm.environments.local_repl import LocalREPL

port = int(sys.argv[1])
batch = int(sys.argv[2]) if len(sys.argv) > 2 else 20
n = int(sys.argv[3]) if len(sys.argv) > 3 else 388

client = OpenAIClient(api_key="EMPTY", model_name="mock", base_url=f"http://127.0.0.1:{port}/v1")
handler = LMHandler(client)
handler.start()
env = LocalREPL(lm_handler_address=(handler.host, handler.port), context_payload="x", depth=1)
code = f"""
qs = [f"Classify question {{i}}" for i in range({n})]
res, per_batch = [], []
for i in range(0, {n}, {batch}):
    out = llm_query_batched(qs[i:i + {batch}])
    per_batch.append(sum(o.startswith("Error") for o in out))
    res += out
errs = [o for o in res if o.startswith("Error")]
print("attempted", len(res), "errors", len(errs))
print("errors per batch", per_batch)
print("distinct errors", sorted(set(e[:120] for e in errs))[:3])
"""
r = env.execute_code(code)
print(r.stdout, r.stderr)
print("logged rlm_calls:", len(r.rlm_calls))
handler.stop()
