"""Tests of "Label definitions in the 4B prompt (DEF)" (registered 2026-12-10): tools/def_prepare.py, tools/def_build.py,
kernel_labelcheck/def_src.py and tools/def_sensitivity.py. Prints PASS / FAIL and counts only (no prompt, label or text).
  D1 inputs: tools/def_units.json sha256 = the git-ignored kernel input and request list; 11,720 requests (K131 10,160,
     S1 1,560) in the replay's order, keys, units and seeds; every prompt holds the definitions block once; removing the
     block gives exactly the replay's prompt of the same key.
  D2 build: two builds give the same bytes; refusals (template sha256, size); constants; below 1 MiB.
  D3 kernel paths against a local mock server (no model): send records prompt_tokens and completion_tokens;
     count_tokens writes one row per request with both counts; original_prompts gives the replay's prompts by key.
  D4 sensitivity: p = 2 / 2^k for k same-direction tasks (any magnitudes; brute force up to k = 10); 7 and 6 tasks.
  D5 decision rule of tools/def_analysis.py on synthetic task means (25 tasks, line sets 9 / 8 / 6 / 2), cases from the
     registered sensitivity table: 7 up / 0 down -> T1 rejected, GO; 6 up / 0 down with a large p2 -> not rejected, STOP;
     6 up / 0 down with p2 <= 0.025 -> rejected at Holm's second step, GO; 9 up / 1 down (equal sizes) -> rejected at
     0.025, GO; each GO condition failing alone -> STOP; the INCOMPLETE share.
  D6 guard: with RUN = False the file exits 3 and reads nothing; the run file differs only in the RUN line.
  D7 reproduction on the real stored data (read only): HA-original 131K 1,276 (registered parser) and 1,220 = 61.0
     (parser 2), d1 51 of 100 = 51.0; 16K 1,396 / 1,528, d1 47 of 96.
  D8 end to end on a synthetic DEF output made at run time from the replay's own rows (so HA-DEF = HA-original): T1
     +0.0000 with 25 tied, STOP; token and time lines present; no label name in the output (the file's own scan).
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

# D5
da = load("def_analysis", os.path.join(HERE, "def_analysis.py"))
mva = load("mv_analysis", os.path.join(HERE, "mv_analysis.py"))
lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
T = [f"t{i:02d}" for i in range(25)]
G = [T[0:9], T[9:17], T[17:23], T[23:25]]
F = __import__("fractions").Fraction
base = {t: F(1, 2) for t in T}


def case(diff, p2_small=False):
    new = {t: base[t] + diff.get(t, 0) for t in T}
    d1 = {t: new[t] - (F(1, 80) if p2_small else F(1, 80) * (1 if i % 2 else -1)) for i, t in enumerate(T)}
    if not p2_small:
        d1[T[24]] = new[T[24]]  # 24 alternating signs (12 / 12) and one tie: p2 = 1
    res = {da.TESTS[0]: mva.compare(new, base, T, sa), da.TESTS[1]: mva.compare(new, d1, T, sa)}
    dec, why, rej = da.decide(res, lca.holm, da.line_set_changes(G, new, base))
    return dec, rej[da.TESTS[0]], res[da.TESTS[0]]["p"], res[da.TESTS[1]]["p"]


u = F(1, 80)
c7 = case({t: u for t in T[0:7]})
c6 = case({t: u for t in T[0:6]})
c6s = case({t: u for t in T[0:6]}, p2_small=True)
c91 = case({**{t: u for t in T[0:9]}, T[9]: -u})
cii = case({t: -u for t in T[0:7]})  # (ii) fails alone: rejected, mean < 0, 3 of 4 line sets >= 0
ciii = case({**{t: 10 * u for t in T[0:9]}, T[9]: -u, T[17]: -u})  # (iii) fails alone: 2 of 4 line sets >= 0
check("D5 decision rule: 7/0 GO (p1 0.015625); 6/0 with large p2 STOP; 6/0 with p2 <= 0.025 GO; 9/1 GO (p1 0.021484); "
      "(i), (ii), (iii) failing alone STOP; INCOMPLETE share",
      c7[:2] == ("GO", True) and c7[2] == 0.015625 and c6[:2] == ("STOP", False) and c6[2] == 0.03125 and c6[3] > 0.05
      and c6s[:2] == ("GO", True) and c6s[3] <= 0.025 and c91[:2] == ("GO", True) and abs(c91[2] - 0.021484375) < 1e-12
      and cii[:2] == ("STOP", True) and ciii[:2] == ("STOP", True)
      and da.answered_share([{"key": "a", "error": None, "reply": "x"}, {"key": "b", "error": "e", "reply": None}],
                            ["a", "b", "c", "d"]) == 0.25)

# D6
import subprocess
with tempfile.TemporaryDirectory() as tmp:
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "def_analysis.py"), "--def-out", os.path.join(tmp, "none"),
                        "--shards", os.path.join(tmp, "none"), "--out", os.path.join(tmp, "o.txt")], capture_output=True, text=True)
    pre = open(os.path.join(HERE, "def_analysis.py")).read()
    post = pre.replace("\nRUN = False\n", "\nRUN = True\n", 1)
    diff = [(a_, b_) for a_, b_ in zip(pre.splitlines(), post.splitlines()) if a_ != b_]
check("D6 guard: RUN = False exits 3 and reads nothing; the run file differs only in the RUN line",
      r.returncode == 3 and "NOT APPROVED" in r.stderr and not os.path.exists(os.path.join(tmp, "o.txt"))
      and diff == [("RUN = False", "RUN = True")] and len(pre.splitlines()) == len(post.splitlines()))

# D7
SH = "../../../rlm-cache/shards19/data/*.parquet"
SH = os.path.join(HERE, "..", SH)
da.check_pinned()
E = da.setup(SH)
O, got, replay = da.reproduce(E)
check("D7 reproduction (stored data, read only): 131K 1,276 / 1,220 (61.0) of 2,000, d1 51 of 100 (51.0); "
      "16K 1,396 / 1,528 of 1,920, d1 47 of 96",
      got == {"k131_reg": 1276, "k131_p2": 1220, "d1_131": 51, "s1_reg": 1396, "s1_p2": 1528, "d1_16": 47}
      and got["k131_p2"] / 20 == 61.0 and got["d1_131"] == 51)

# D8
with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, "labelcheck"))
    with open(os.path.join(tmp, "labelcheck", "replies.jsonl"), "w") as f:
        for l in replay:
            x = json.loads(l)
            x["prompt_tokens"] = 450
            f.write(json.dumps(x) + "\n")
    with open(os.path.join(tmp, "labelcheck", "tokens.jsonl"), "w") as f:
        for l in replay:
            f.write(json.dumps({"key": json.loads(l)["key"], "def_prompt_tokens": 460, "r1_prompt_tokens": 205,
                                "error": None}) + "\n")
    json.dump({"kernel_file": {"sha256": da.KERNEL_SHA}}, open(os.path.join(tmp, "env.json"), "w"))
    json.dump(json.load(open(os.path.join(HERE, "..", "outputs/labelcheck/fc/timings.json"))), open(os.path.join(tmp, "timings.json"), "w"))
    real_setup = da.setup
    da.setup = lambda shards: E
    try:
        text = da.run(__import__("argparse").Namespace(def_out=tmp, shards=SH))
    finally:
        da.setup = real_setup
lines = text.splitlines()
t1 = next(l for l in lines if l.startswith(da.TESTS[0]))
check("D8 end to end (synthetic DEF output from the replay's rows): T1 +0.0000, 0 up / 0 down / 25 tied, STOP; "
      "HA-DEF = HA-original = 61.0; token, time, 16K and count_one lines present",
      "DECISION STOP" in lines and t1.startswith(da.TESTS[0] + ": +0.0000 points") and "0 up / 0 down / 25 tied" in t1
      and any(l.startswith("HA-DEF (parser 2) 61.0000; HA-original (parser 2) 61.0000; d1 51.0000") for l in lines)
      and sum(l.startswith("tokens K131_") or l.startswith("tokens S1_") for l in lines) == 2
      and any("ratio 2.244" in l for l in lines) and any(l.startswith("16K (S1, 24 comparison") for l in lines)
      and sum("count_one fully correct" in l for l in lines) == 2
      and "model or network calls made by this analysis: 0" in lines)

print(f"{sum(RES)}/{len(RES)} PASS")
sys.exit(0 if all(RES) else 1)
