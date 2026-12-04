"""Scripted OpenAI-compatible server for the mock dry run of the planner + harness executor runner (tools/test_ha.py; no
model). registered 2026-12-04.

Every request: the reply is MOCK_REPLIES[sha256 of the last user message] (a JSON file {sha256: reply text}, written by the
test), else "no plan here". MOCK_LOG=<path>: one JSON line per request with counts and settings only: number of messages,
sha256 prefix and length of the system prompt, length of the user message, seed, temperature, top_p, top_k, max_tokens,
enable_thinking.
Usage: python -I tools/ha_mock_openai.py <port>
"""
import hashlib
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPLIES = json.load(open(os.environ["MOCK_REPLIES"])) if os.environ.get("MOCK_REPLIES") else {}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        msgs = body["messages"]
        sys_txt = msgs[0]["content"] if msgs and msgs[0]["role"] == "system" else ""
        user = msgs[-1]["content"] if msgs else ""
        if os.environ.get("MOCK_LOG"):
            with open(os.environ["MOCK_LOG"], "a") as f:
                f.write(json.dumps({"messages": len(msgs), "system_sha": hashlib.sha256(sys_txt.encode()).hexdigest()[:16],
                                    "system_chars": len(sys_txt), "user_chars": len(user), "seed": body.get("seed"),
                                    "temperature": body.get("temperature"), "top_p": body.get("top_p"),
                                    "top_k": body.get("top_k"), "max_tokens": body.get("max_tokens"),
                                    "enable_thinking": (body.get("chat_template_kwargs") or {}).get("enable_thinking")}) + "\n")
        text = REPLIES.get(hashlib.sha256(user.encode()).hexdigest(), "no plan here")
        out = {"id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
               "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text}}],
               "usage": {"prompt_tokens": 300, "completion_tokens": 20, "total_tokens": 320}}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
