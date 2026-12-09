"""Tests of "Diagnosis S: systematic label errors" (registered 2026-12-10): tools/sd_prepare.py, tools/sd_build.py,
tools/sd_analysis.py and the kernel template kernel_labelcheck/sd_src.py.

Synthetic parts (made-up labels "alpha", "bravo", "charlie", made-up items; no dataset text):
  D1 definitions: the block is inserted once after the label sentence; a template without the anchor is refused;
     definitions that do not cover the label set are refused; r1def_prompt fills k twice, labels, definitions, items.
  D2 selection and batches: systematic = wrong in >= 15 of 20 sets, pool = wrong in 0; the control sample is seeded,
     reproducible, of the systematic size; a pool too small is refused; batches of 10 (last shorter), every unit once,
     the same for any input order.
  D3 requests: arms a, d, b, c in order, models 4b, 4b, 8b, 8b; seed-major inside an arm; the same batches in every
     arm; definitions only in d and c; keys unique.
  D4 builder and kernel: helpers and the three prompt functions inserted, cap filled; the kernel's load_spec rebuilds
     exactly the request-list bytes; refusals: template sha256, request-list sha256, a kernel input that does not
     rebuild, a size above the limit; constants (two models, 8B revision, arms, ARM_MODEL); metadata.
  D5 kernel against a mock server: phase("4b") sends arms a then d in full, phase("8b") arms b then c; rows keyed.
  D6 analysis: majority (>= 3 of 5, else none); old wrong code (ties in code order, u last); measures on a hand-made
     case (sys_right, sys_old, pair g2->g1, ctrl_broken, stability, per gold code); missing and error rows give u;
     every branch of decide (INCOMPLETE, METHOD_4B_DEFINITIONS, CASCADE, CEILING, NO_DECISION) and the BATCH_CONTEXT
     flag.
End to end (real windows from the local shards; nothing printed but counts and PASS/FAIL):
  E1 inputs: sd_prepare.build_inputs gives 87 + 87 (S1) and 742 + 742 (K131) units, 166 batches, 3,320 requests, and the
     kernel input and request list of tools/sd_units.json; the real build of kernel_labelcheck/sd_src.py rebuilds it.
  E2 analysis on synthetic replies (every unit answered with its gold label at every seed, in memory): sys_right 100,
     ctrl_broken 0 for every arm, decision METHOD_4B_DEFINITIONS with flag BATCH_CONTEXT; the output holds no label
     name.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_sd.py
"""
import contextlib, hashlib, http.server, importlib.machinery, importlib.util, io, json, os, shutil, sys, tempfile
import threading
from collections import Counter
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SHARDS = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


sdp = load("sd_prepare", os.path.join(HERE, "sd_prepare.py"))
bld = load("sd_build", os.path.join(HERE, "sd_build.py"))
sda = load("sd_analysis", os.path.join(HERE, "sd_analysis.py"))
sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
A, B, C = "alpha", "bravo", "charlie"
LABELS = [A, B, C]
results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")


def fails(f, exc):
    try:
        f()
    except exc:
        return True
    return False


TPL = ('Classify each of the {k} numbered questions below into exactly one of these categories: {labels}.\n\n{items}\n\n'
       'Reply with exactly {k} lines, one per question.')
DEFS = {A: "first made-up class.", B: "second made-up class.", C: "third made-up class."}

# D1
tdef = sdp.def_template(TPL)
dtext = sdp.defs_block(DEFS, LABELS)
p = sdp.r1def_prompt({"r1def_template": tdef}, LABELS, dtext, ["q one", "q two {labels}"])
check("D1 definitions block: inserted once; anchor and coverage refusals; r1def_prompt fills every slot",
      tdef.count("Category definitions:\n{definitions}") == 1 and tdef.replace("\n\nCategory definitions:\n{definitions}", "") == TPL
      and fails(lambda: sdp.def_template("no anchor {items}"), sdp.Fail)
      and fails(lambda: sdp.defs_block({A: "x"}, LABELS), sdp.Fail)
      and p.count("- alpha: first made-up class.") == 1 and "{k}" not in p and p.count(" 2 numbered") == 1
      and "2. q two {labels}" in p and p.index("Category definitions") < p.index("1. q one"))

# D2
w = {f"u{i:03d}": (20 if i < 7 else 15 if i < 9 else 14 if i < 12 else 0) for i in range(40)}
s1, pool1, c1 = sdp.select(w)
_, _, c2 = sdp.select(dict(reversed(list(w.items()))))
bs = sdp.batches(list(w))
bs2 = sdp.batches(list(reversed(list(w))))
check("D2 selection and batches: >= 15 systematic, 0 pool, seeded control of equal size; small pool refused; batches of "
      "10, every unit once, independent of input order",
      len(s1) == 9 and len(pool1) == 28 and len(c1) == 9 and set(c1) <= set(pool1) and c1 == c2
      and fails(lambda: sdp.select({"a": 20, "b": 20, "c": 0}), sdp.Fail)
      and [len(b) for b in bs] == [10, 10, 10, 10] and sorted(u for b in bs for u in b) == sorted(w) and bs == bs2
      and [len(b) for b in sdp.batches([f"x{i}" for i in range(23)])] == [10, 10, 3])

# D3
ids = [f"u{i:03d}" for i in range(23)]
kin = {"format": "sd-1", "sampling": {"temperature": 0.7, "max_tokens": 64}, "k_batch": 10, "seeds": list(sdp.SEEDS),
       "labels": LABELS, "template": TPL, "template_def": tdef, "definitions": dtext, "units": ids,
       "texts": [f"item {u}" for u in ids], "batches": [[ids.index(u) for u in b] for b in sdp.batches(ids)],
       "arms_order": sdp.ARMS_ORDER, "arms": {a: list(v) for a, v in sdp.ARMS.items()}}
spec = sdp.requests(kin, sfp.r1_prompt)
req = spec["requests"]
arms_seq = [x["arm"] for x in req]
check("D3 requests: arms a, d, b, c; models; seed-major; same batches in every arm; definitions only in d and c; keys",
      arms_seq == sorted(arms_seq, key="adbc".index) and Counter(arms_seq) == Counter({a: 15 for a in "adbc"})
      and {x["arm"]: x["model"] for x in req} == {"a": "4b", "d": "4b", "b": "8b", "c": "8b"}
      and [x["seed"] for x in req if x["arm"] == "b"] == [s for s in sdp.SEEDS for _ in range(3)]
      and all([x["units"] for x in req if x["arm"] == a] == [x["units"] for x in req if x["arm"] == "a"] for a in "dbc")
      and all(("Category definitions" in x["prompt"]) == (x["arm"] in "dc") for x in req)
      and len({x["key"] for x in req}) == len(req) and req[0]["key"] == "a|b000|1"
      and req[0]["prompt"] == sfp.r1_prompt({"r1_template": TPL}, LABELS, [f"item {u}" for u in sdp.batches(ids)[0]]))

tmp = tempfile.mkdtemp(prefix="test-sd-")
try:
    # D4
    ser = lambda o: json.dumps(o, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
    specb, kinb = sdp.spec_bytes(spec), ser(kin)
    sp, kp_, up = (os.path.join(tmp, n) for n in ("spec.json", "kin.json", "units.json"))
    open(sp, "wb").write(specb)
    open(kp_, "wb").write(kinb)
    h = lambda b: hashlib.sha256(b).hexdigest()
    json.dump({"spec_sha256": h(specb), "kinput_sha256": h(kinb)}, open(up, "w"))
    src_path = os.path.join(HERE, "..", "kernel_labelcheck", "sd_src.py")
    src_sha = h(open(src_path, "rb").read())
    built = bld.build(kp_, sp, up, src_path, src_sha)
    bad_src = fails(lambda: bld.build(kp_, sp, up, src_path, "0" * 64), bld.Fail)
    json.dump({"spec_sha256": "0" * 64, "kinput_sha256": h(kinb)}, open(os.path.join(tmp, "b1.json"), "w"))
    bad_spec = fails(lambda: bld.build(kp_, sp, os.path.join(tmp, "b1.json"), src_path, src_sha), bld.Fail)
    ko = json.loads(kinb)
    ko["definitions"] += " changed"
    kin2 = ser(ko)
    open(os.path.join(tmp, "kin2.json"), "wb").write(kin2)
    json.dump({"spec_sha256": h(specb), "kinput_sha256": h(kin2)}, open(os.path.join(tmp, "b3.json"), "w"))
    try:
        bld.build(os.path.join(tmp, "kin2.json"), sp, os.path.join(tmp, "b3.json"), src_path, src_sha)
        bad_rebuild = False
    except bld.Fail as e:
        bad_rebuild = e.code == 5
    mb = bld.MAX_BYTES
    bld.MAX_BYTES = 1000
    too_big = fails(lambda: bld.build(kp_, sp, up, src_path, src_sha), bld.Fail)
    bld.MAX_BYTES = mb
    kpath = os.path.join(tmp, "sd_vllm.py")
    open(kpath, "w").write(built)
    os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
    k = load("sd_vllm", kpath)
    sp_obj = k.load_spec()
    check("D4 builder and kernel: exact rebuild; refusals (template, request list, rebuild, size); constants; metadata",
          bad_src and bad_spec and bad_rebuild and too_big and k.spec_bytes(sp_obj) == specb
          and "def start_vllm" in built and "def r1_prompt" in built and "def r1def_prompt" in built
          and "__CAP__" not in built and src_sha == bld.SRC_SHA and k.BUDGET_S == {"1": bld.TIMEOUT}
          and k.SESSIONS == {"1": ["4b", "8b"]} and k.ARMS == ["a", "d", "b", "c"]
          and k.ARM_MODEL == {"a": "4b", "d": "4b", "b": "8b", "c": "8b"}
          and k.MODELS["8b"][0][2] == "b968826d9c46dd6066d109eabc6255188de91218"
          and k.MODELS["4b"][0][2] == "cdbee75f17c01a7cc42f958dc650907174af0554"
          and bld.METADATA["id"] == "bnnguynhu/rlm-diagnosis-s" and bld.METADATA["is_private"] == "true"
          and bld.METADATA["code_file"] == "sd_vllm.py" and bld.TIMEOUT == 7200 and bld.MAX_BYTES == 1048576)

    # D5
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            b = json.dumps({"choices": [{"message": {"content": "1: alpha"}, "finish_reason": "stop"}],
                            "usage": {"completion_tokens": 3}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        k.serve = lambda mk, venv, tp, tm, env, start=0: ("proc-" + mk, "q-" + mk, 0)
        k.PORT = srv.server_address[1]
        out = Path(tmp) / "phase"
        (out / "labelcheck").mkdir(parents=True)
        k.OUT = out
        env, held4, held8 = {"phases": {}}, {}, {}
        tm = k.Timings(Path(tmp) / "tm.json")
        k.phase("4b", sp_obj, [x for x in sp_obj["requests"] if x["model"] == "4b"], Path(tmp), 2, tm, env, 1e12, held4)
        n4 = sum(1 for _ in open(out / "labelcheck" / "replies.jsonl"))
        k.phase("8b", sp_obj, [x for x in sp_obj["requests"] if x["model"] == "8b"], Path(tmp), 2, tm, env, 1e12, held8)
        rows = [json.loads(l) for l in open(out / "labelcheck" / "replies.jsonl")]
        order = [r["arm"] for r in rows]
        check("D5 phases: 4B sends a then d in full, 8B b then c; rows keyed; servers handed to the caller",
              n4 == 30 and order == sorted(order, key="adbc".index) and Counter(order) == Counter(arms_seq)
              and sorted(r["key"] for r in rows) == sorted(x["key"] for x in req)
              and {r["served"] for r in rows if r["arm"] in "ad"} == {"q-4b"}
              and {r["served"] for r in rows if r["arm"] in "bc"} == {"q-8b"}
              and list(env["phases"]["4b"]) == ["a", "d"] and list(env["phases"]["8b"]) == ["b", "c"]
              and held4 == {"proc": "proc-4b", "served": "q-4b"} and held8 == {"proc": "proc-8b", "served": "q-8b"})
    finally:
        srv.shutdown()
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# D6
gold = {"s1": "g2", "s2": "g2", "s3": "g0", "s4": "g3", "c1": "g1", "c2": "g4"}
old = {"s1": "g1", "s2": "g1", "s3": "u", "s4": "g4"}
labs = {"s1": ["g2"] * 5, "s2": ["g1", "g1", "g1", "g2", "g2"], "s3": ["g0", "g1", "u", "g2", "g3"],
        "s4": ["g3", "g3", "g3", "g4", "g3"], "c1": ["g1"] * 5, "c2": ["g4", "g4", "g0", "g0", "u"]}
m = sda.measures(labs, gold, old, {"systematic": ["s1", "s2", "s3", "s4"], "control": ["c1", "c2"]})
reqs = {"k1": {"units": ["x", "y"], "seed": 1001}, "k2": {"units": ["x", "y"], "seed": 1002},
        "k3": {"units": ["x", "y"], "seed": 1003}}
al = sda.arm_labels([{"key": "k1", "reply": "r", "error": None}, {"key": "k2", "reply": "r", "error": "boom"}], reqs,
                    lambda r, n: [0, None])
base = {"sys_right_pct": 20.0, "ctrl_broken_pct": 1.0}
P = lambda **kw: {x: {**base, **kw.get(x, {})} for x in "adbc"}
full = {x: 100.0 for x in "adbc"}
check("D6 analysis: majority, old wrong code, measures, missing and error rows, every decision branch and the flag",
      sda.majority(["g1", "g1", "g1", "g2", "g2"]) == "g1" and sda.majority(["g1", "g1", "g2", "g2", "u"]) == "none"
      and sda.old_wrong(["g2"] * 5 + ["g1"] * 3 + ["u"] * 3, "g2") == "g1"
      and sda.old_wrong(["u"] * 3 + ["g4"] * 3, "g2") == "g4" and sda.old_wrong(["g2"] * 4, "g2") is None
      and m["sys_right_pct"] == 50.0 and m["sys_old_pct"] == 25.0 and m["pair_g2_g1_n"] == 2
      and m["pair_g2_g1_right_pct"] == 50.0 and m["ctrl_broken_pct"] == 50.0
      and m["stability_sys"]["mean_agreement"] == round((5 + 3 + 1 + 4) / 20, 4) and m["stability_sys"]["all5_pct"] == 25.0
      and m["per_gold"]["g2"] == {"sys_n": 2, "sys_right_pct": 50.0, "sys_old_pct": 50.0, "ctrl_n": 0, "ctrl_broken_pct": None}
      and al == {"x": ["g0", "u", "u", "u", "u"], "y": ["u"] * 5}
      and sda.decide(P(d={"sys_right_pct": 60.0}), {**full, "b": 94.9}) == ("INCOMPLETE", [])
      and sda.decide(P(d={"sys_right_pct": 50.0, "ctrl_broken_pct": 5.0}), full) == ("METHOD_4B_DEFINITIONS", [])
      and sda.decide(P(d={"sys_right_pct": 60.0, "ctrl_broken_pct": 6.0}, c={"sys_right_pct": 55.0}), full) == ("CASCADE", [])
      and sda.decide(P(b={"sys_right_pct": 29.99}), full) == ("CEILING", [])
      and sda.decide(P(c={"sys_right_pct": 30.0}), full) == ("NO_DECISION", [])
      and sda.decide(P(b={"sys_right_pct": 70.0, "ctrl_broken_pct": 9.0}), full) == ("NO_DECISION", [])
      and sda.decide(P(a={"sys_right_pct": 50.0, "ctrl_broken_pct": 20.0}), full) == ("NO_DECISION", ["BATCH_CONTEXT"]))

# E1
rec = json.load(open(os.path.join(HERE, "sd_units.json")))
with contextlib.redirect_stdout(io.StringIO()):
    kin_r, spec_r, groups_r, bs_r = sdp.build_inputs(SHARDS)
kb_r, sb_r = ser(kin_r), sdp.spec_bytes(spec_r)
real_built = bld.build(os.path.join(HERE, "..", "kernel_labelcheck", "sd_kinput.json"),
                       os.path.join(HERE, "..", "kernel_labelcheck", "sd_spec.json"), os.path.join(HERE, "sd_units.json"),
                       src_path, bld.SRC_SHA)
check("E1 real inputs: 87 + 87, 742 + 742 units, 166 batches, 3,320 requests, sha256 as tools/sd_units.json; real build",
      {S: {g: len(v) for g, v in d.items()} for S, d in groups_r.items()}
      == {"S1": {"systematic": 87, "control": 87}, "K131": {"systematic": 742, "control": 742}}
      and len(bs_r) == 166 and len(spec_r["requests"]) == 3320 and h(kb_r) == rec["kinput_sha256"]
      and h(sb_r) == rec["spec_sha256"] and groups_r == rec["groups"] and len(real_built.encode()) < bld.MAX_BYTES)

# E2
tmp = tempfile.mkdtemp(prefix="test-sd-e2-")
try:
    with contextlib.redirect_stdout(io.StringIO()):
        sets_r, gold_r, _, L, _ = sdp.parser2_sets(SHARDS)
    g = {u: c for S in gold_r for u, c in gold_r[S].items()}
    rp = os.path.join(tmp, "replies.jsonl")
    with open(rp, "w") as f:
        for x in spec_r["requests"]:
            f.write(json.dumps({"key": x["key"], "error": None, "finish_reason": "stop",
                                "reply": "\n".join(f"{i}: {L[g[u]]}" for i, u in enumerate(x["units"], 1))}) + "\n")
    op = os.path.join(tmp, "out.json")
    with contextlib.redirect_stdout(io.StringIO()):
        rc = sda.main(["--replies", rp, "--spec", os.path.join(HERE, "..", "kernel_labelcheck", "sd_spec.json"),
                       "--shards", SHARDS, "--out", op])
    o = json.load(open(op))
    txt = open(op).read().lower()
    check("E2 analysis on synthetic gold replies: sys_right 100, ctrl_broken 0, METHOD_4B_DEFINITIONS + BATCH_CONTEXT; no "
          "label name in the output",
          rc == 0 and all(o["parsers"][pn][x]["pooled"]["sys_right_pct"] == 100.0
                          and o["parsers"][pn][x]["pooled"]["ctrl_broken_pct"] == 0.0
                          for pn in ("parser2", "registered") for x in "adbc")
          and o["decision"]["result"] == "METHOD_4B_DEFINITIONS" and o["decision"]["flags"] == ["BATCH_CONTEXT"]
          and not any(l in txt for l in L))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"{sum(ok for _, ok in results)}/{len(results)} PASS")
sys.exit(0 if all(ok for _, ok in results) else 1)
