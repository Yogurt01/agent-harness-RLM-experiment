"""Scripted OpenAI-compatible server for a free local dry run of kernel/run_rlm.py (no real model).

Root calls (system prompt present) get a 2-turn script: probe + oversized print + one llm_query,
then submit via answer[...]. Sub-calls (single user message) get a fixed reply.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TURN1 = """Probe the context first.
```repl
import re
print(type(context), len(context))
print(context[:30000])
r = llm_query("Summarize: " + context[:200])
print("SUB:", r)
```"""

TURN2 = """Submit.
```repl
m = re.findall(r"SECRET_NUMBER=(\\d+)", context)
answer["content"] = m[0] if m else "Answer: description and abstract concept is less common than entity"
answer["ready"] = True
```"""

SEEN = []


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        lo, _, hi = __import__("os").environ.get("MOCK_DELAY", "0").partition(",")  # latency (s): "x" or "lo,hi"
        delay = __import__("random").uniform(float(lo), float(hi)) if hi else float(lo)
        if delay:
            __import__("time").sleep(delay)
        msgs = body["messages"]
        SEEN.append({k: v for k, v in body.items() if k != "messages"})
        if msgs[0]["role"] == "system":
            n_assistant = sum(m["role"] == "assistant" for m in msgs)
            text = TURN1 if n_assistant == 0 else TURN2
        else:
            text = "sub-answer"
        out = {
            "id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        }
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        with open(sys.argv[2], "w") as f:
            json.dump(SEEN[-5:], f)


if __name__ == "__main__":
    import os

    if os.environ.get("MOCK_KEEPALIVE"):  # HTTP/1.1 persistent connections, like vLLM's uvicorn server
        H.protocol_version = "HTTP/1.1"
    if os.environ.get("MOCK_IDLE_TIMEOUT"):  # close idle keep-alive connections, like vLLM's 5 s keep-alive
        H.timeout = float(os.environ["MOCK_IDLE_TIMEOUT"])
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
