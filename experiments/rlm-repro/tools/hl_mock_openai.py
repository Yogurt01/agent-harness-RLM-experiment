"""Scripted OpenAI-compatible server for the mock dry run of the harness-labelled-context runner (tools/test_hl.py; no
model). Registered 2026-12-04.

Root calls (system prompt present): turn 1 runs HL_TURN, which prints COUNTS ONLY about the REPL variables (never a line
of the context): number of lines of `context`, lines with " || Label: ", lines ending in "unknown", number of distinct
label values, and whether `label_field` exists and equals " || Label: "; turn 2 submits "mock".
Sub-calls (single user message): "sub-answer".
MOCK_LOG=<path>: one JSON line per request: kind; root: sha256 prefix and length of the system prompt.
Usage: python -I tools/hl_mock_openai.py <port> <seen.json>
"""
import hashlib
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HL_TURN = """Count the label field.
```repl
lines = context.split("\\n")
tagged = [l for l in lines if " || Label: " in l]
print("HL_COUNTS", len(lines), len(tagged), sum(l.endswith(" || Label: unknown") for l in tagged),
      len({l.rsplit(" || Label: ", 1)[1] for l in tagged}))
try:
    print("HL_FIELD", label_field == " || Label: ")
except NameError:
    print("HL_FIELD", None)
```"""
SUBMIT = """Submit.
```repl
answer["content"] = "mock"
answer["ready"] = True
```"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        msgs = body["messages"]
        is_root = msgs[0]["role"] == "system"
        if os.environ.get("MOCK_LOG"):
            with open(os.environ["MOCK_LOG"], "a") as f:
                sys_txt = msgs[0]["content"] if is_root else ""
                f.write(json.dumps({"kind": "root" if is_root else "sub", "seed": body.get("seed"),
                                    "system_sha": hashlib.sha256(sys_txt.encode()).hexdigest()[:16] if is_root else None,
                                    "system_chars": len(sys_txt)}) + "\n")
        if is_root:
            text = HL_TURN if sum(m["role"] == "assistant" for m in msgs) == 0 else SUBMIT
        else:
            text = "sub-answer"
        out = {"id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
               "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text}}],
               "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
