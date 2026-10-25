"""Replay a run's exact sub-call sequence against tools/mock_openai.py (keep-alive) with the unmodified library.

One LMHandler + OpenAIClient for the whole run (as in RLM.completion), one LocalREPL.execute_code per REPL block.
Spec: JSON list of blocks; each block is a list of ["b", n] (one llm_query_batched of n prompts) or ["s", n]
(n sequential llm_query calls). Prints per-block attempted / errors / logged and the distinct error strings.

Usage: python tools/replay_batches.py <port> '<json spec>'
"""

import json
import sys

from rlm.clients.openai import OpenAIClient
from rlm.core.lm_handler import LMHandler
from rlm.environments.local_repl import LocalREPL

port, spec = int(sys.argv[1]), json.loads(sys.argv[2])
client = OpenAIClient(api_key="EMPTY", model_name="mock", base_url=f"http://127.0.0.1:{port}/v1")
handler = LMHandler(client)
handler.start()
env = LocalREPL(lm_handler_address=(handler.host, handler.port), context_payload="x", depth=1)
tot_att = tot_err = tot_log = 0
gap = float(__import__("os").environ.get("REPLAY_GAP", "0"))  # idle seconds between blocks (root LM turn time)
for bi, block in enumerate(spec):
    if bi and gap:
        __import__("time").sleep(gap)
    code = "res = []\n"
    for kind, n in block:
        if kind == "b":
            code += f"res += llm_query_batched([f'Classify {{i}}' for i in range({n})])\n"
        else:
            code += f"res += [llm_query(f'Classify {{i}}') for i in range({n})]\n"
    code += "errs = [o for o in res if o.startswith('Error')]\nprint(len(res), len(errs), sorted(set(e[:70] for e in errs)))\n"
    r = env.execute_code(code)
    att, err, kinds = r.stdout.strip().split(" ", 2)
    print(f"block {bi + 1}: attempted {att} errors {err} logged {len(r.rlm_calls)} {kinds} {r.stderr[-200:]}")
    tot_att += int(att); tot_err += int(err); tot_log += len(r.rlm_calls)
print(f"TOTAL attempted {tot_att} errors {tot_err} logged {tot_log}")
handler.stop()
