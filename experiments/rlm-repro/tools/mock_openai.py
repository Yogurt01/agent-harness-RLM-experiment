"""Scripted OpenAI-compatible server for a free local dry run of kernel/run_rlm.py (no real model).

Root calls (system prompt present) get a 2-turn script: probe + oversized print + one llm_query,
then submit via answer[...]. Sub-calls (single user message) get a fixed reply.

Optional (environment variables; default behaviour unchanged):
  MOCK_SCRIPT=batched  root script with two turns of llm_query_batched calls (batch sizes 20, 20, 45, 20,
                       then 20, 30), each turn printing attempted / errors / order check, then submit.
  MOCK_ECHO=1          sub-call reply = "sub-answer:" + the prompt (lets the script check result order).
  MOCK_FAIL_SUB=1      answer every sub-call request with HTTP 500 (tests the runner's error recording).
  MOCK_LOG=<path>      append one JSON line per request: kind (root/sub), seed, Connection header, and for root
                       calls the sha256 prefix and length of the system prompt.
  MOCK_LOG_MSG1=1      with MOCK_LOG, also log the full second message of root calls (the metadata user message;
                       may contain task text, so write the log to a scratch folder only).
  MOCK_SCRIPT=long     root script printing 1,500 / 4,000 / 30,000 characters of the context in turns 2-4 (after a
                       short probe), then submit (tests the per-turn stdout records of the long-input pilot).
  MOCK_SCRIPT=oracle   root script for the oracle sub-call experiment (2026-11-02): 5 llm_query calls with one context
                       question each, one llm_query_batched call of 45 prompts (one context line each, every third
                       prompt two lines), one llm_query without a context question; prints only counts and an order
                       check (with MOCK_ECHO=1), never a reply; then submit.
  MOCK_MAX_MODEL_LEN=N report prompt_tokens = message characters // 3 and, like vLLM, answer HTTP 400 "maximum
                       context length" when prompt_tokens + max_tokens > N (tests the overflow records).
Second-model checks (2026-11-06; each off by default):
  MOCK_SANITY=1        the runner's sanity prompt (17 + 25) gets "42"; with chat_template_kwargs.enable_thinking true
                       the reply is "<think>" + "\nmock\n" + "</think>" + "\n\n42" (the positive control).
  MOCK_NO_THINK_CONTROL=1  with MOCK_SANITY, the enable_thinking-true reply carries no tag (control failure).
  MOCK_THINK=1         every chat reply starts with an empty think block (tests the think-tag counters).
  MOCK_METRICS=1       GET /metrics answers a small Prometheus text (requests running = in flight, waiting 0, swapped 0,
                       KV-cache use 0.05 per request in flight, preemptions 0, prompt and generation token totals), GET
                       /health answers 200, and completion_tokens = the request's min_tokens if given (else 5).
  MOCK_LOG_EXTRA=1     with MOCK_LOG, also log enable_thinking, min_tokens, max_tokens and top_k of every request.
Second-model redesign (c') checks (2026-11-09; each off by default):
  MOCK_SCRIPT=loop     root turn 1 sends 200 single llm_query calls one after another (as the 8B root did in version 17)
                       and prints only counts (replies from the sub-model / equal to the limit text); then submit.
  MOCK_SCRIPT=loopbatch root turn 1 sends one llm_query_batched call of 60 prompts (split by the runner into 3 chunks
                       of 20) and prints counts (with MOCK_ECHO=1: replies in order / equal to the limit text); then submit.
  MOCK_SUB_DELAY=x     latency (s) of sub-call requests only (MOCK_DELAY applies to every request).
  MOCK_LOG_BODY=1      with MOCK_LOG, also log the sha256 of the whole request body (canonical JSON; a hash only).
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

_BATCH_TURN = """Batched sub-calls.
```repl
import re
qs = [f"item {{i}}" for i in range({total})]
res, pos, per_batch = [], 0, []
for n in {sizes}:
    out = llm_query_batched(qs[pos:pos + n])
    per_batch.append(sum(o.startswith("Error") for o in out))
    res += out
    pos += n
errs = sum(o.startswith("Error") for o in res)
order_ok = all(o == "sub-answer:" + q for o, q in zip(res, qs) if not o.startswith("Error"))
print("BATCHTURN attempted", len(res), "errors", errs, "order_ok", order_ok, "per_batch", per_batch)
```"""
ORACLE_TURN = """Oracle test.
```repl
import re
lines = [l for l in context.splitlines() if "|| Instance:" in l]
single = []
for i in range(5):
    single.append(llm_query("Classify this question into one category. Question: " + lines[i].split("|| Instance:", 1)[1].strip()))
mixed = []
for i in range(5, 50):
    if i % 3 == 0:
        mixed.append("Classify these two lines:\\n" + lines[i] + "\\n" + lines[i + 100])
    else:
        mixed.append("Classify this line: " + lines[i])
out = llm_query_batched(mixed)
other = llm_query("Summarize: no context question in this prompt")
order_ok = True
n_sub = 0
for o, p in zip(out, mixed):
    if o.startswith("sub-answer"):
        n_sub += 1
        order_ok = order_ok and o == "sub-answer:" + p
for o in single:
    n_sub += o.startswith("sub-answer")
print("ORACLETURN single", len(single), "batched", len(out), "sub_model_replies", n_sub, "order_ok", order_ok,
      "other_from_sub_model", other.startswith("sub-answer"))
```"""
LONG_TURNS = ["Probe.\n```repl\nimport re\nprint(len(context))\n```"] + [
    f"Read.\n```repl\nprint(context[:{n}])\n```" for n in (1500, 4000, 30000)]
LIMIT_TEXT = "Error: task time limit reached; this sub-call was not sent."
LOOP_TURN = """Loop of single sub-calls.
```repl
outs = []
for i in range(200):
    outs.append(llm_query(f"item {i}"))
print("LOOPTURN calls", len(outs), "sub_model", sum(o.startswith("sub-answer") for o in outs),
      "limit_text", sum(o == "%s" for o in outs))
```""" % LIMIT_TEXT
LOOPBATCH_TURN = """One batch of 60 prompts.
```repl
qs = [f"item {i}" for i in range(60)]
out = llm_query_batched(qs)
ok = [o == "sub-answer:" + q for o, q in zip(out, qs)]
lim = [o == "%s" for o in out]
print("LOOPBATCHTURN prompts", len(out), "sub_model_in_order", sum(ok), "limit_text", sum(lim),
      "other", len(out) - sum(ok) - sum(lim))
```""" % LIMIT_TEXT
BATCH_TURNS = [_BATCH_TURN.format(total=105, sizes=[20, 20, 45, 20]), _BATCH_TURN.format(total=50, sizes=[20, 30])]

SEEN = []
import threading as _threading
_STATE = {"in_flight": 0, "prompt_tokens": 0, "generation_tokens": 0}
_LOCK = _threading.Lock()
THINK_OPEN, THINK_CLOSE = "<" + "think>", "</" + "think>"


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        env = __import__("os").environ
        if not env.get("MOCK_METRICS") or self.path not in ("/metrics", "/health"):
            self.send_response(404)
            self.end_headers()
            return
        with _LOCK:
            st = dict(_STATE)
        text = "" if self.path == "/health" else (
            "# HELP mock metrics\n"
            f'vllm:num_requests_running{{model_name="m"}} {float(st["in_flight"])}\n'
            f'vllm:num_requests_waiting{{model_name="m"}} 0.0\n'
            f'vllm:num_requests_swapped{{model_name="m"}} 0.0\n'
            f'vllm:gpu_cache_usage_perc{{model_name="m"}} {min(1.0, 0.05 * st["in_flight"])}\n'
            f'vllm:num_preemptions_total{{model_name="m"}} 0.0\n'
            f'vllm:prompt_tokens_total{{model_name="m"}} {float(st["prompt_tokens"])}\n'
            f'vllm:generation_tokens_total{{model_name="m"}} {float(st["generation_tokens"])}\n')
        data = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        with _LOCK:
            _STATE["in_flight"] += 1
        try:
            self._post()
        finally:
            with _LOCK:
                _STATE["in_flight"] -= 1

    def _post(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        lo, _, hi = __import__("os").environ.get("MOCK_DELAY", "0").partition(",")  # latency (s): "x" or "lo,hi"
        delay = __import__("random").uniform(float(lo), float(hi)) if hi else float(lo)
        if delay:
            __import__("time").sleep(delay)
        msgs = body["messages"]
        if msgs[0]["role"] != "system" and __import__("os").environ.get("MOCK_SUB_DELAY"):
            __import__("time").sleep(float(__import__("os").environ["MOCK_SUB_DELAY"]))
        SEEN.append({k: v for k, v in body.items() if k != "messages"})
        env = __import__("os").environ
        is_root = msgs[0]["role"] == "system"
        if env.get("MOCK_LOG"):
            with open(env["MOCK_LOG"], "a") as f:
                sys_txt = msgs[0]["content"] if is_root else ""
                f.write(json.dumps({"kind": "root" if is_root else "sub", "seed": body.get("seed"),
                                    "connection": self.headers.get("Connection"),
                                    "system_sha": __import__("hashlib").sha256(sys_txt.encode()).hexdigest()[:16]
                                    if is_root else None, "system_chars": len(sys_txt),
                                    **({"msg1": msgs[1]["content"]} if is_root and env.get("MOCK_LOG_MSG1") and len(msgs) > 1 else {}),
                                    **({"enable_thinking": (body.get("chat_template_kwargs") or {}).get("enable_thinking"),
                                        "min_tokens": body.get("min_tokens"), "top_k": body.get("top_k"),
                                        "max_tokens": body.get("max_tokens") or body.get("max_completion_tokens")}
                                       if env.get("MOCK_LOG_EXTRA") else {}),
                                    **({"body_sha": __import__("hashlib").sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()}
                                       if env.get("MOCK_LOG_BODY") else {})})
                        + "\n")
        if not is_root and env.get("MOCK_FAIL_SUB"):
            data = json.dumps({"error": {"message": "mock failure for testing", "type": "server_error"}}).encode()
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        prompt_tokens = 10
        if env.get("MOCK_MAX_MODEL_LEN"):
            n_max = int(env["MOCK_MAX_MODEL_LEN"])
            prompt_tokens = sum(len(m["content"] or "") for m in msgs) // 3
            k = int(body.get("max_tokens") or body.get("max_completion_tokens") or 0)
            if prompt_tokens + k > n_max:
                data = json.dumps({"object": "error", "type": "BadRequestError", "code": 400, "message": (
                    f"This model's maximum context length is {n_max} tokens. However, you requested "
                    f"{prompt_tokens + k} tokens ({prompt_tokens} in the messages, "
                    f"{k} in the completion). Please reduce the length of the messages or completion.")}).encode()
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
        if is_root:
            n_assistant = sum(m["role"] == "assistant" for m in msgs)
            if env.get("MOCK_SCRIPT") == "long":
                text = LONG_TURNS[n_assistant] if n_assistant < len(LONG_TURNS) else TURN2
            elif env.get("MOCK_SCRIPT") == "oracle":
                text = ORACLE_TURN if n_assistant == 0 else TURN2
            elif env.get("MOCK_SCRIPT") == "loop":
                text = LOOP_TURN if n_assistant == 0 else TURN2
            elif env.get("MOCK_SCRIPT") == "loopbatch":
                text = LOOPBATCH_TURN if n_assistant == 0 else TURN2
            elif env.get("MOCK_SCRIPT") == "batched":
                text = BATCH_TURNS[n_assistant] if n_assistant < len(BATCH_TURNS) else TURN2
            else:
                text = TURN1 if n_assistant == 0 else TURN2
        else:
            text = "sub-answer:" + msgs[-1]["content"] if env.get("MOCK_ECHO") else "sub-answer"
        if env.get("MOCK_SANITY") and not is_root and "17 + 25" in (msgs[-1]["content"] or ""):
            thinking = (body.get("chat_template_kwargs") or {}).get("enable_thinking")
            text = (THINK_OPEN + "\nmock\n" + THINK_CLOSE + "\n\n42") if thinking and not env.get("MOCK_NO_THINK_CONTROL") else "42"
        if env.get("MOCK_THINK"):
            text = THINK_OPEN + "\n\n" + THINK_CLOSE + "\n\n" + text
        completion_tokens = int(body.get("min_tokens") or 5) if env.get("MOCK_METRICS") else 5
        if env.get("MOCK_METRICS"):
            with _LOCK:
                _STATE["prompt_tokens"] += prompt_tokens
                _STATE["generation_tokens"] += completion_tokens
        out = {
            "id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
                      "total_tokens": prompt_tokens + completion_tokens},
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
