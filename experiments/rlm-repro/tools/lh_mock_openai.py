"""Scripted OpenAI-compatible server for the mock dry run of the labelling-helper runner (tools/test_lh.py; no model).

Root calls (system prompt present): turn 1 runs LH_TURN (synthetic items and labels only, never the context): it
reports whether the REPL has label_lines, calls it on 33 synthetic items (duplicates, a line break, a case variant) with
four arbitrary labels, prints the result as JSON, checks two refused calls and an empty call; turn 2 submits.
Sub-calls (single user message): an R1-keyed prompt ("Classify each of the <k> numbered questions ...") gets a numbered
reply built by reply_for() from each item's text (labels chosen and formatted by a sha256 rule: missing line, unknown
label, bold, "i)", upper case, two labels, plain); any other sub-call gets "sub-answer".
MOCK_LOG=<path>: one JSON line per request: kind; root: sha256 prefix and length of the system prompt; sub: the prompt
(synthetic text only in this script).
Usage: python -I tools/lh_mock_openai.py <port> <seen.json>
"""
import hashlib
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LABELS = ["Red Fox", "blue", "Green-ish", "delta value"]
ITEMS_EXPR = '[f"synthetic item {i % 23}" for i in range(31)] + ["line one\\nline two", "Synthetic Item 3"]'
LH_TURN = """Label synthetic items.
```repl
import json
try:
    f = label_lines
except NameError:
    f = None
print("HAS_TOOL", f is not None)
if f is not None:
    items = __ITEMS__
    res = label_lines(items, __LABELS__)
    print("LH_RESULT " + json.dumps(res))
    try:
        label_lines("not a list", ["a", "b"])
    except TypeError:
        print("REFUSED_STR")
    try:
        label_lines(items, ["same", "SAME"])
    except ValueError:
        print("REFUSED_DUP")
    print("EMPTY " + json.dumps(label_lines([], ["a", "b"])))
```""".replace("__ITEMS__", ITEMS_EXPR).replace("__LABELS__", json.dumps(LABELS))
SUBMIT = """Submit.
```repl
answer["content"] = "mock"
answer["ready"] = True
```"""
R1_HEAD = re.compile(r"^Classify each of the (\d+) numbered questions below into exactly one of these categories: (.*)\.\n\n",
                     re.S)


def rule(text, labels):
    """(format code 0-7, label) of one item: 0 missing line, 1 unknown label, 2 bold, 3 "i)", 4 upper case,
    5 two labels, 6-7 plain."""
    h = hashlib.sha256(text.encode()).hexdigest()
    return int(h[:2], 16) % 8, labels[int(h[2:4], 16) % len(labels)]


def reply_for(prompt):
    """Numbered reply to an R1-keyed prompt, or None if the prompt is not one."""
    m = R1_HEAD.match(prompt)
    if not m:
        return None
    k = int(m.group(1))
    labels = m.group(2).split(", ")
    body = prompt[m.end():].split("\n\nReply with exactly", 1)[0]
    items = [re.sub(r"^\d+\. ", "", l, count=1) for l in body.split("\n")]
    if len(items) != k:
        return "malformed"
    out = ["Here are the labels:"]
    for i, it in enumerate(items, 1):
        code, lab = rule(it, labels)
        other = labels[(labels.index(lab) + 1) % len(labels)]
        line = {0: None, 1: f"{i}: unknown", 2: f"**{i}**: **{lab}**", 3: f"{i}) {lab}", 4: f"{i}: {lab.upper()}",
                5: f"{i}: {lab} or {other}"}.get(code, f"{i}: {lab}")
        if line is not None:
            out.append(line)
    return "\n".join(out)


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
                                    "system_chars": len(sys_txt),
                                    **({} if is_root else {"prompt": msgs[-1]["content"]})}) + "\n")
        if is_root:
            n_assistant = sum(m["role"] == "assistant" for m in msgs)
            text = LH_TURN if n_assistant == 0 else SUBMIT
        else:
            text = reply_for(msgs[-1]["content"] or "") or "sub-answer"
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
