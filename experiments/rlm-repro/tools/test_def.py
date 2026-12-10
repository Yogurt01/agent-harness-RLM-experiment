"""Tests of "Label definitions in the 4B prompt (DEF)" (registered 2026-12-10): tools/def_prepare.py, tools/def_build.py,
kernel_labelcheck/def_src.py and tools/def_sensitivity.py. Prints PASS / FAIL and counts only (no prompt, label or text).
  D1 inputs: tools/def_units.json sha256 = the git-ignored kernel input and request list; 11,720 requests (K131 10,160,
     S1 1,560) in the replay's order, keys, units and seeds; every prompt holds the definitions block once; removing the
     block gives exactly the replay's prompt of the same key.
  D2 build: two builds give the same bytes; refusals (template sha256, size); constants; below 1 MiB.
  D3 kernel paths against a local mock server (no model): send records prompt_tokens and completion_tokens;
     count_tokens writes one row per request with both counts; original_prompts gives the replay's prompts by key.
  D4 sensitivity: p = 2 / 2^k for k same-direction tasks (any magnitudes; brute force up to k = 10); 7 and 6 tasks.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_def.py
"""
import hashlib, http.server, importlib.machinery, importlib.util, json, os, random, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
KL = os.path.join(HERE, "..", "kernel_labelcheck")
RES = []


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def h(b):
    return hashlib.sha256(b).hexdigest()


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name)


dp = load("def_prepare", os.path.join(HERE, "def_prepare.py"))
db = load("def_build", os.path.join(HERE, "def_build.py"))
ds = load("def_sensitivity", os.path.join(HERE, "def_sensitivity.py"))
sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
rec = json.load(open(os.path.join(HERE, "def_units.json")))
kp, sp = os.path.join(KL, "def_kinput.json"), os.path.join(KL, "def_spec.json")
kb, sb = open(kp, "rb").read(), open(sp, "rb").read()

# D1
kin, spec = json.loads(kb), json.loads(sb)
fc = json.loads(open(dp.FC_KINPUT, "rb").read())
rspec = dp.replay_requests(fc, sfp.r1_prompt)
block = kin["template_def"]
cut = lambda p: p.replace("\n\nCategory definitions:\n" + kin["definitions"], "", 1)
same = all(x["key"] == y["key"] and x["units"] == y["units"] and x["seed"] == y["seed"]
           for x, y in zip(spec["requests"], rspec["requests"]))
check("D1 inputs: sha256 as tools/def_units.json; 11,720 requests in the replay's order; one definitions block per "
      "prompt; without it the replay's prompt",
      h(kb) == rec["kinput_sha256"] and h(sb) == rec["spec_sha256"] and len(spec["requests"]) == 11720
      and rec["request_counts"] == {"requests": 11720, "K131": 10160, "S1": 1560}
      and h(dp.spec_bytes(rspec)) == rec["fc_spec_sha256"] and same and len(rspec["requests"]) == 11720
      and all(x["prompt"].count("Category definitions:") == 1 for x in spec["requests"])
      and all(cut(x["prompt"]) == y["prompt"] for x, y in zip(spec["requests"], rspec["requests"])))

# D2
src = os.path.join(KL, "def_src.py")
units = os.path.join(HERE, "def_units.json")
t1 = db.build(kp, sp, units, src)
t2 = db.build(kp, sp, units, src)


def refuses(f):
    try:
        f()
    except db.Fail:
        return True
    return False


bad_src = refuses(lambda: db.build(kp, sp, units, src, "0" * 64))
mb = db.MAX_BYTES
db.MAX_BYTES = 1000
too_big = refuses(lambda: db.build(kp, sp, units, src))
db.MAX_BYTES = mb
check("D2 build: same bytes twice; refusals (template sha256, size); below 1 MiB; private metadata",
      t1 == t2 and bad_src and too_big and len(t1.encode()) < 1048576 and db.METADATA["is_private"] == "true"
      and db.METADATA["id"] == "bnnguynhu/rlm-def-labels" and db.TIMEOUT == 7200)

# D3
with tempfile.TemporaryDirectory() as tmp:
    os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
    k = db.load_built(t1)
    seen = {"chat": 0, "tok": 0}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/v1/chat/completions":
                seen["chat"] += 1
                out = {"choices": [{"message": {"content": "1: x"}, "finish_reason": "stop"}],
                       "usage": {"prompt_tokens": 11, "completion_tokens": 3}}
            elif self.path == "/tokenize":
                seen["tok"] += 1
                out = {"count": len(body["messages"][0]["content"]) // 4}
            else:
                self.send_response(404)
                self.end_headers()
                return
            b = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    kspec = k.load_spec()
    reqs = kspec["requests"][:5] + kspec["requests"][-5:]
    row = k.send("m", reqs[0], kspec["sampling"], base)
    tp = os.path.join(tmp, "tokens.jsonl")
    done = k.count_tokens("m", reqs, tp, time.time() + 600, base)
    rows = [json.loads(l) for l in open(tp)]
    orig = k.original_prompts()
    srv.shutdown()
    rp = {x["key"]: x["prompt"] for x in rspec["requests"]}
    check("D3 kernel paths (mock server): prompt_tokens in each row; tokenize counts of the DEF and the original prompt "
          "per request; original prompts = the replay's",
          row["prompt_tokens"] == 11 and row["completion_tokens"] == 3 and row["error"] is None
          and done == {"counted": 10, "skipped_deadline": 0, "errors": 0} and len(rows) == 10
          and all(r["def_prompt_tokens"] > r["r1_prompt_tokens"] > 0 and r["error"] is None for r in rows)
          and seen["tok"] == 20 and orig == rp)

# D4
rng = random.Random(7)
ok4 = all(sa.exact_p([rng.randint(1, 80) for _ in range(kk)] + [0] * (25 - kk)) == 2 / 2 ** kk for kk in range(1, 26))
ok4 &= all(ds.brute_p([rng.randint(1, 80) for _ in range(kk)]) == 2 / 2 ** kk for kk in range(1, 11))
wd = ds.with_down(sa.exact_p, 1)
check("D4 sensitivity: p = 2 / 2^k for k same-direction tasks; 7 tasks for p <= 0.025, 6 for p <= 0.05",
      ok4 and wd[0]["min_up_for_p_le_0.025"] == 7 and wd[0]["min_up_for_p_le_0.05"] == 6
      and wd[1]["min_up_for_p_le_0.025"] == 9)

print(f"{sum(RES)}/{len(RES)} PASS")
sys.exit(0 if all(RES) else 1)
