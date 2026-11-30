"""Tests of "Full-coverage replay for answer-driven sub-calls (data collection)" (2026-11-30): tools/fc_prepare.py,
tools/fc_gate.py, tools/fc_build.py and the kernel template kernel_labelcheck/fc_src.py.

Synthetic parts (made-up labels "alpha", "bravo", "charlie", made-up items; no dataset text):
  T1 window_units and check_lines: one unit per distinct (window, question); a repeated question maps every line to the
     same unit; a line without a unit and a unit on no line are refused.
  T2 requests and kernel input: arms S1_W0..S1_W3 then K131_W0..K131_W3, repetition-major, keys; prompts equal
     sf_prepare.r1_prompt with each set's units; text inside an item never filled; a unit in both sets refused.
  T3 builder and kernel: helpers and prompt functions inserted, cap filled, input embedded; the kernel's load_spec
     rebuilds exactly the request-list bytes; refusals: template, request-list or kernel-input sha256; a kernel input
     that does not rebuild the request list; a size above the limit; a kernel whose SPEC_SHA256 differs; metadata.
  T4 kernel against a mock server: phase_4b sends the 8 arms in order and in full; rows keyed; the server is handed to
     the caller; kernel_file hashes the file.
  T5 gate counts: a missing row, an error row and unreadable items counted; the gate passes only with every request
     answered and >= 80% parsable; no label is returned.
End to end (real windows from the local shards, synthetic session rows in a temporary folder that is deleted):
  E1 inputs: S1 776 units on 776 lines, K131 5,075 units on 6,364 lines, every line mapped; batches 78 and 508 per way;
     every unit once per way and the 4 ways different; 11,720 requests; request list and kernel input as tools/
     fc_units.json; the earlier 747 and 4,944 units included.
  E2 fc_gate.py with every item readable: 8 gates pass; with K131_W2 unreadable: its gate fails; the output holds no
     label name; refusals: an existing --out, a row with a key outside the spec.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_fc.py
"""
import contextlib, glob, hashlib, http.server, importlib.machinery, importlib.util, io, json, os, shutil, sys, tempfile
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


fcp = load("fc_prepare", os.path.join(HERE, "fc_prepare.py"))
fg = load("fc_gate", os.path.join(HERE, "fc_gate.py"))
bld = load("fc_build", os.path.join(HERE, "fc_build.py"))
sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
vtp = load("vt_prepare", os.path.join(HERE, "vt_prepare.py"))
an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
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


# T1
def fake_parse(text, with_labels):
    return [(None, str(i), q, A) for i, q in enumerate(text.split("|"))]


uid = lambda w, q: hashlib.sha256(f"{w}\x1f{q}".encode()).hexdigest()[:20]
units, lines = fcp.window_units({"w1": "q a|q b|q a", "w2": "q a|q c"}, fake_parse, uid)
check("T1 window_units: one unit per distinct (window, question); repeated lines share a unit; check_lines refuses a "
      "line without a unit and a unit on no line",
      len(units) == 4 and lines["w1"][0] == lines["w1"][2] and lines["w1"][0] != lines["w2"][0]
      and sum(len(v) for v in lines.values()) == 5 and fcp.check_lines(units, lines) is None
      and fails(lambda: fcp.check_lines({k: v for k, v in list(units.items())[1:]}, lines), fcp.Fail)
      and fails(lambda: fcp.check_lines({**units, "extra": ("w9", "q z")}, lines), fcp.Fail))

# T2
tj = {"r1_template": "Label {k} items as {labels}:\n{items}\nGive {k} lines."}
ids1 = [f"a{i:03d}" for i in range(13)]
ids2 = [f"b{i:03d}" for i in range(21)]
sets = {"S1": {"units": {u: ("w1", f"item {u} {{labels}}") for u in ids1}},
        "K131": {"units": {u: ("w3", f"other {u}") for u in ids2}}}
for S, ids in (("S1", ids1), ("K131", ids2)):
    sets[S]["ways"] = vtp.batchings(ids, sfp, rkp)
req = fcp.requests(sfp, tj, LABELS, sets)
cnt = Counter(x["arm"] for x in req)
kin = fcp.kernel_input(tj, LABELS, sets, sfp, {"temperature": 0.7})
x0 = [x for x in req if x["arm"] == "K131_W2"][0]
check("T2 requests: 8 arms in order, repetition-major, keys, prompts as sf_prepare.r1_prompt per set, item text never "
      "filled; kernel input indices; a unit in both sets refused",
      [x["arm"] for x in req] == sorted([x["arm"] for x in req], key=list(fcp.ARMS).index)
      and cnt == Counter({**{f"S1_W{i}": 10 for i in range(4)}, **{f"K131_W{i}": 15 for i in range(4)}})
      and len({x["key"] for x in req}) == len(req) and req[0]["key"] == "S1_W0|b000|1"
      and x0["prompt"] == sfp.r1_prompt(tj, LABELS, [sets["K131"]["units"][u][1] for u in sets["K131"]["ways"]["W2"][0]])
      and "{labels}" in req[0]["prompt"] and kin["units"] == sorted(ids1) + sorted(ids2)
      and [kin["units"][i] for i in kin["arms"]["K131_W1"][0]] == sets["K131"]["ways"]["W1"][0]
      and fails(lambda: fcp.kernel_input(tj, LABELS, {"S1": sets["S1"], "K131": sets["S1"]}, sfp, {}), fcp.Fail))

tmp = tempfile.mkdtemp(prefix="test-fc-")
try:
    # T3
    sampling = {"temperature": 0.7, "max_tokens": 64}
    spec = fcp.spec_bytes(req, sampling)
    kinb = fcp.serialise(fcp.kernel_input(tj, LABELS, sets, sfp, sampling))
    sp, kp_, up = (os.path.join(tmp, n) for n in ("spec.json", "kin.json", "units.json"))
    open(sp, "wb").write(spec)
    open(kp_, "wb").write(kinb)
    json.dump({"spec_sha256": hashlib.sha256(spec).hexdigest(), "kinput_sha256": hashlib.sha256(kinb).hexdigest()},
              open(up, "w"))
    src_path = os.path.join(HERE, "..", "kernel_labelcheck", "fc_src.py")
    src_sha = hashlib.sha256(open(src_path, "rb").read()).hexdigest()
    built = bld.build(kp_, sp, up, src_path, src_sha)
    bad_src = fails(lambda: bld.build(kp_, sp, up, src_path, "0" * 64), bld.Fail)
    json.dump({"spec_sha256": "0" * 64, "kinput_sha256": hashlib.sha256(kinb).hexdigest()},
              open(os.path.join(tmp, "b1.json"), "w"))
    bad_spec = fails(lambda: bld.build(kp_, sp, os.path.join(tmp, "b1.json"), src_path, src_sha), bld.Fail)
    json.dump({"spec_sha256": hashlib.sha256(spec).hexdigest(), "kinput_sha256": "0" * 64},
              open(os.path.join(tmp, "b2.json"), "w"))
    bad_kin = fails(lambda: bld.build(kp_, sp, os.path.join(tmp, "b2.json"), src_path, src_sha), bld.Fail)
    ko = json.loads(kinb)
    ko["texts"][0] += " changed"
    kin2 = fcp.serialise(ko)
    open(os.path.join(tmp, "kin2.json"), "wb").write(kin2)
    json.dump({"spec_sha256": hashlib.sha256(spec).hexdigest(), "kinput_sha256": hashlib.sha256(kin2).hexdigest()},
              open(os.path.join(tmp, "b3.json"), "w"))
    try:
        bld.build(os.path.join(tmp, "kin2.json"), sp, os.path.join(tmp, "b3.json"), src_path, src_sha)
        bad_rebuild = False
    except bld.Fail as e:
        bad_rebuild = e.code == 5
    mb = bld.MAX_BYTES
    bld.MAX_BYTES = 1000
    too_big = fails(lambda: bld.build(kp_, sp, up, src_path, src_sha), bld.Fail)
    bld.MAX_BYTES = mb
    kpath = os.path.join(tmp, "fc_vllm.py")
    open(kpath, "w").write(built)
    os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
    k = load("fc_vllm", kpath)
    sp_obj = k.load_spec()
    k_sha = k.SPEC_SHA256
    k.SPEC_SHA256 = "0" * 64
    refused_load = fails(k.load_spec, RuntimeError)
    k.SPEC_SHA256 = k_sha
    check("T3 builder and kernel: exact rebuild of the request-list bytes; refusals (template, request list, kernel "
          "input, rebuild, size, SPEC_SHA256); metadata",
          bad_src and bad_spec and bad_kin and bad_rebuild and too_big and refused_load
          and "def start_vllm" in built and "def r1_prompt" in built and "__CAP__" not in built
          and "def r2_diag" not in built and src_sha == bld.SRC_SHA and k.spec_bytes(sp_obj) == spec
          and sp_obj["requests"] == req and k.BUDGET_S == {"1": bld.TIMEOUT} and k.ARMS == list(fcp.ARMS)
          and bld.METADATA["id"] == "bnnguynhu/rlm-fullcover-replay" and bld.METADATA["is_private"] == "true"
          and bld.METADATA["machine_shape"] == "NvidiaTeslaT4" and bld.METADATA["code_file"] == "fc_vllm.py"
          and bld.TIMEOUT == 14400 and bld.MAX_BYTES == 1048576)

    # T4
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
        k.serve = lambda mk, venv, tp, tm, env, start=0: ("proc", "q4", 0)
        k.PORT = srv.server_address[1]
        out = Path(tmp) / "phase"
        (out / "labelcheck").mkdir(parents=True)
        k.OUT = out
        env, held = {"phases": {}}, {}
        k.phase_4b(sp_obj, sp_obj["requests"], Path(tmp), 2, k.Timings(Path(tmp) / "tm.json"), env, 1e12, held)
        rows = [json.loads(l) for l in open(out / "labelcheck" / "replies.jsonl")]
        order = [r["arm"] for r in rows]
        check("T4 phase_4b: the 8 arms in order and in full, rows keyed; server handed to the caller; kernel_file",
              Counter(order) == cnt and order == sorted(order, key=list(fcp.ARMS).index)
              and sorted(r["key"] for r in rows) == sorted(x["key"] for x in req)
              and list(env["phases"]["4b"]) == list(fcp.ARMS) and held == {"proc": "proc", "served": "q4"}
              and k.kernel_file()["sha256"] == hashlib.sha256(open(kpath, "rb").read()).hexdigest())
    finally:
        srv.shutdown()

    # T5
    xs = [{"key": "k1", "units": ["a", "b", "c"]}, {"key": "k2", "units": ["d", "e"]}, {"key": "k3", "units": ["f"]}]
    got = {"k1": {"reply": "1: alpha\n2: bravo\n3: nonsense", "error": None, "attempts": 1, "finish_reason": "stop"},
           "k2": {"reply": None, "error": "boom", "attempts": 2}}
    g, c, fin = fg.counts(xs, got, LABELS, an.parse_r1, sa.parse_label, an.r1_detail, an.gate)
    got_ok = {x["key"]: {"reply": "\n".join(f"{i}: alpha" for i in range(1, len(x["units"]) + 1)), "error": None,
                         "attempts": 1, "finish_reason": "stop"} for x in xs}
    g2, c2, _ = fg.counts(xs, got_ok, LABELS, an.parse_r1, sa.parse_label, an.r1_detail, an.gate)
    check("T5 gate counts: missing and error rows, unreadable items; gate passes only when complete and parsable; no "
          "label returned",
          g["passed"] == 0 and c["rows"] == 2 and c["errors"] == 1 and c["answered"] == 1 and c["items"] == 6
          and c["parsable_items"] == 2 and c["items_unreadable"] == 1 and fin == {"stop": 1}
          and g2["passed"] == 1 and c2["parsable_items"] == 6
          and not any(l in json.dumps([g, c, fin, g2, c2]) for l in LABELS))

    # E
    if not glob.glob(SHARDS):
        check("E shards found for the end-to-end tests", False)
    else:
        Bd = fcp.build_all(SHARDS)
        rec = json.load(open(os.path.join(HERE, "fc_units.json")))
        S1, K = Bd["sets"]["S1"], Bd["sets"]["K131"]
        once = all(sorted(u for b in X["ways"][W] for u in b) == sorted(X["units"]) for X in (S1, K) for W in fcp.WAYS)
        differ = all(len({json.dumps(rkp.as_sets(X["ways"][W])) for W in fcp.WAYS}) == 4 for X in (S1, K))
        mapped = all(u in X["units"] for X in (S1, K) for ids in X["lines"].values() for u in ids)
        check("E1 inputs: 776 / 5,075 units on 776 / 6,364 lines, every line mapped; 78 / 508 batches per way; every unit "
              "once per way, 4 ways different; 11,720 requests; sha256 as registered; earlier units included",
              len(S1["units"]) == 776 and len(K["units"]) == 5075 and sum(map(len, S1["lines"].values())) == 776
              and sum(map(len, K["lines"].values())) == 6364 and mapped and once and differ
              and all(len(S1["ways"][W]) == 78 and len(K["ways"][W]) == 508 for W in fcp.WAYS)
              and len(Bd["req"]) == 11720 and hashlib.sha256(Bd["spec"]).hexdigest() == rec["spec_sha256"]
              and hashlib.sha256(Bd["kinput"]).hexdigest() == rec["kinput_sha256"]
              and Bd["earlier"] == {"S1": 747, "K131": 4944})
        L = Bd["labels"]

        def write(folder, bad_arm=None):
            d = Path(tmp) / folder
            d.mkdir()
            with open(d / "replies.jsonl", "w") as f:
                for x in Bd["req"]:
                    lab = "unsure" if x["arm"] == bad_arm else L[0]
                    rep = "\n".join(f"{i}: {lab}" for i in range(1, len(x["units"]) + 1))
                    f.write(json.dumps({"key": x["key"], "arm": x["arm"], "reply": rep, "error": None, "attempts": 1,
                                        "finish_reason": "stop"}) + "\n")
            return d

        def gate_run(d, name):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                code = fg.main(["--shards", SHARDS, "--replies", str(d / "replies.jsonl"), "--out",
                                os.path.join(tmp, name)], built=Bd)
            return code, buf.getvalue()

        d1 = write("ok")
        c1, t1 = gate_run(d1, "g1.txt")
        d2 = write("bad", "K131_W2")
        c2, t2 = gate_run(d2, "g2.txt")
        c3, _ = gate_run(d1, "g1.txt")
        with open(d2 / "replies.jsonl", "a") as f:
            f.write(json.dumps({"key": "S1_W0|b999|1", "arm": "S1_W0", "reply": "x", "error": None}) + "\n")
        c4, _ = gate_run(d2, "g4.txt")
        check("E2 fc_gate.py: 8 gates pass; K131_W2 unreadable fails its gate; no label name in the output; refusals",
              c1 == 0 and t1.count('"passed": 1') == 8 and "S1: every gate passed (1 = yes): 1" in t1
              and "K131: every gate passed (1 = yes): 1" in t1 and c2 == 0 and t2.count('"passed": 1') == 7
              and "K131: every gate passed (1 = yes): 0" in t2 and not any(l in t1.lower() for l in L)
              and c3 == 2 and c4 == 2 and not os.path.exists(os.path.join(tmp, "g4.txt")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

bad = [n for n, ok_ in results if not ok_]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
