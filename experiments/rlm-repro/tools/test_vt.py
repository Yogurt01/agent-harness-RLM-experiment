"""Tests of "Cross-partition voting on 131K data" (2026-11-30): tools/vt_prepare.py, tools/vt_analysis.py,
tools/vt_build.py and the kernel template kernel_labelcheck/vt_src.py.

Synthetic parts (made-up labels "alpha", "bravo", "charlie", made-up items; no dataset text):
  T1 batchings: W0 = the original procedure (sf_prepare.r1_batches), W1-W3 = the robustness procedure
     (rk_prepare.partition, seeds 1-3); every unit once, batches of 10 with a shorter last one; four different
     batchings; refused when two batchings are equal. On S1's 747 unit ids (committed records only) the procedures give
     exactly tools/sf_units.json's R1-keyed batches and tools/rk_units.json's P1-P3.
  T2 requests: W0..W3, repetition-major, keys, prompts equal sf_prepare.r1_prompt; text inside an item never filled.
  T3 builder and kernel: helpers and prompt functions inserted, cap filled, input embedded; the kernel's load_spec
     rebuilds exactly the request-list bytes; refusals: template, request-list or kernel-input sha256; a kernel input
     that does not rebuild the request list; a size above the limit; a kernel whose SPEC_SHA256 differs; metadata.
  T4 kernel against a mock server: phase_4b sends W0, W1, W2, W3 in that order and in full; rows keyed; the server is
     handed to the caller; kernel_file hashes the file.
  T5 decide: gate failed; net < 9; p >= 0.05; GO.
  T6 vote (pooled unique plurality, tie and no reply -> original label) and group_fixable.
End to end (real units from the local shards, synthetic session rows in a temporary folder that is deleted):
  E1 every item answering gold: gates pass, A131 fixes its 20 runs and breaks 0, GO; RB fixes its 18; output without
     label names.
  E2 W2's replies unreadable: W2's gate fails, STOP.
  E3 every item answering the unit's original label: gates pass, STOP (net 0 < 9).
  E4 refusals: an existing --out; a row with a key outside the spec.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_vt.py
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


vtp = load("vt_prepare", os.path.join(HERE, "vt_prepare.py"))
va = load("vt_analysis", os.path.join(HERE, "vt_analysis.py"))
bld = load("vt_build", os.path.join(HERE, "vt_build.py"))
sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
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
ids = [f"u{i:03d}" for i in range(23)]
ways = vtp.batchings(ids, sfp, rkp)
ways_b = vtp.batchings(list(reversed(ids)), sfp, rkp)
sf_rec = json.load(open(os.path.join(HERE, "sf_units.json")))
rk_rec = json.load(open(os.path.join(HERE, "rk_units.json")))
s1_ways = vtp.batchings(sorted(sf_rec["units"]), sfp, rkp)
check("T1 batchings: W0 original procedure, W1-W3 robustness procedure, deterministic, 10 / 10 / 3, all different; "
      "refused when equal; on S1's ids equal to the registered R1-keyed and P1-P3 batches",
      ways == ways_b and ways["W0"] == sfp.r1_batches(ids)
      and all(ways[W] == rkp.partition(ids, s, 10) for W, s in vtp.WAY_SEEDS.items())
      and all([len(b) for b in ways[W]] == [10, 10, 3] for W in vtp.WAYS)
      and len({json.dumps(rkp.as_sets(ways[W])) for W in vtp.WAYS}) == 4
      and fails(lambda: vtp.batchings(["only"], sfp, rkp), vtp.Fail)
      and s1_ways["W0"] == sf_rec["r1_batches"]
      and all(s1_ways[f"W{i}"] == rk_rec["batches"][f"P{i}"] for i in (1, 2, 3)))

# T2
tj = {"r1_template": "Label {k} items as {labels}:\n{items}\nGive {k} lines."}
units = {u: ("w", f"item {u} {{labels}}", A, B) for u in ids}
req = vtp.requests(sfp, tj, LABELS, units, ways)
cnt = Counter(x["arm"] for x in req)
first = req[0]
check("T2 requests: W0..W3 (3 batches x 5 seeds each), repetition-major, keys, prompts equal sf_prepare.r1_prompt, "
      "text inside an item never filled",
      [x["arm"] for x in req] == sorted([x["arm"] for x in req], key=list(vtp.WAYS).index)
      and cnt == Counter({W: 15 for W in vtp.WAYS}) and len({x["key"] for x in req}) == len(req)
      and first["key"] == "W0|b000|1" and first["seed"] == 1001 and first["units"] == ways["W0"][0]
      and first["prompt"] == sfp.r1_prompt(tj, LABELS, [units[u][1] for u in ways["W0"][0]])
      and "{labels}" in first["prompt"]
      and [x["rep"] for x in req if x["arm"] == "W1"] == [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 5])

tmp = tempfile.mkdtemp(prefix="test-vt-")
try:
    # T3
    sampling = {"temperature": 0.7, "max_tokens": 64}
    spec = vtp.spec_bytes(req, sampling)
    kin = vtp.serialise(vtp.kernel_input(tj, LABELS, units, ways, sfp, sampling))
    sp, kp_, up = (os.path.join(tmp, n) for n in ("spec.json", "kin.json", "units.json"))
    open(sp, "wb").write(spec)
    open(kp_, "wb").write(kin)
    json.dump({"spec_sha256": hashlib.sha256(spec).hexdigest(), "kinput_sha256": hashlib.sha256(kin).hexdigest()},
              open(up, "w"))
    src_path = os.path.join(HERE, "..", "kernel_labelcheck", "vt_src.py")
    src_sha = hashlib.sha256(open(src_path, "rb").read()).hexdigest()
    built = bld.build(kp_, sp, up, src_path, src_sha)
    bad_src = fails(lambda: bld.build(kp_, sp, up, src_path, "0" * 64), bld.Fail)
    json.dump({"spec_sha256": "0" * 64, "kinput_sha256": hashlib.sha256(kin).hexdigest()},
              open(os.path.join(tmp, "b1.json"), "w"))
    bad_spec = fails(lambda: bld.build(kp_, sp, os.path.join(tmp, "b1.json"), src_path, src_sha), bld.Fail)
    json.dump({"spec_sha256": hashlib.sha256(spec).hexdigest(), "kinput_sha256": "0" * 64},
              open(os.path.join(tmp, "b2.json"), "w"))
    bad_kin = fails(lambda: bld.build(kp_, sp, os.path.join(tmp, "b2.json"), src_path, src_sha), bld.Fail)
    kin_obj = json.loads(kin)
    kin_obj["texts"][0] = kin_obj["texts"][0] + " changed"
    kin2 = vtp.serialise(kin_obj)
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
    kpath = os.path.join(tmp, "vt_vllm.py")
    open(kpath, "w").write(built)
    os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
    k = load("vt_vllm", kpath)
    sp_obj = k.load_spec()
    k_sha = k.SPEC_SHA256
    k.SPEC_SHA256 = "0" * 64
    refused_load = fails(k.load_spec, RuntimeError)
    k.SPEC_SHA256 = k_sha
    check("T3 builder and kernel: helpers and prompt functions inserted, cap filled, input embedded; the kernel rebuilds "
          "the exact request-list bytes; refusals (template, request list, kernel input, rebuild, size, SPEC_SHA256); "
          "metadata",
          bad_src and bad_spec and bad_kin and bad_rebuild and too_big and refused_load
          and "def start_vllm" in built and "def r1_prompt" in built and "def fill" in built and "__CAP__" not in built
          and "__PROMPT_FNS__\n" not in built and "def r2_diag" not in built and src_sha == bld.SRC_SHA
          and k.spec_bytes(sp_obj) == spec and sp_obj["requests"] == req and k.BUDGET_S == {"1": bld.TIMEOUT}
          and k.ARMS == ["W0", "W1", "W2", "W3"] and bld.METADATA["id"] == "bnnguynhu/rlm-voting-131k"
          and bld.METADATA["is_private"] == "true" and bld.METADATA["machine_shape"] == "NvidiaTeslaT4"
          and bld.METADATA["code_file"] == "vt_vllm.py" and bld.TIMEOUT == 10800 and bld.MAX_BYTES == 1048576)

    # T4 mock server
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            out = {"choices": [{"message": {"content": "1: alpha"}, "finish_reason": "stop"}],
                   "usage": {"completion_tokens": 3}, "seed": body.get("seed")}
            b = json.dumps(out).encode()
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
        kf = k.kernel_file()
        check("T4 phase_4b: W0, W1, W2, W3 sent in that order and in full, rows keyed, no error; server handed to the "
              "caller; kernel_file hashes the file",
              Counter(order) == cnt and order == sorted(order, key=list(vtp.WAYS).index)
              and sorted(r["key"] for r in rows) == sorted(x["key"] for x in req)
              and all(r["error"] is None and r["reply"] == "1: alpha" for r in rows)
              and list(env["phases"]["4b"]) == list(vtp.WAYS) and held == {"proc": "proc", "served": "q4"}
              and kf["sha256"] == hashlib.sha256(open(kpath, "rb").read()).hexdigest())
    finally:
        srv.shutdown()

    # T5
    g_all = {W: 1 for W in vtp.WAYS}
    d_gate = va.decide({**g_all, "W2": 0}, 20, 0, 1e-6)
    d_net = va.decide(g_all, 10, 2, 0.04)
    d_p = va.decide(g_all, 14, 5, lca.binom_exact(14, 5))
    d_go = va.decide(g_all, 12, 2, lca.binom_exact(12, 2))
    check("T5 decide: gate failed, net < 9, p >= 0.05 -> STOP; net >= 9 with p < 0.05 and fixed > broken -> GO",
          d_gate[0] == "STOP" and "W2" in d_gate[1] and d_net[0] == "STOP" and "8 < 9" in d_net[1]
          and d_p[0] == "STOP" and lca.binom_exact(14, 5) >= 0.05 and "p" in d_p[1] and d_go[0] == "GO"
          and lca.binom_exact(12, 2) < 0.05)

    # T6
    per = {"compare_two": Counter(runs=29, differ_before=9), "argmax": Counter(runs=2, differ_before=2),
           "argmin": Counter(runs=2, differ_before=2), "count_one": Counter(runs=9, differ_before=7)}
    check("T6 vote: pooled unique plurality; tie and no parsable reply keep the original label; group_fixable",
          va.vote(C, [[A, None], [A, B], [B, A]], lca.checked_label) == (A, "plurality")
          and va.vote(C, [[A], [B]], lca.checked_label) == (C, "tie")
          and va.vote(C, [[None], []], lca.checked_label) == (C, "none")
          and va.group_fixable(per) == {"comparison": 13, "count_one": 7})

    # E: end to end with the real units and synthetic session rows
    if not glob.glob(SHARDS):
        check("E shards found for the end-to-end tests", False)
    else:
        RB_ = rkp.build_all(SHARDS)
        VB = vtp.build_all(SHARDS, sf=RB_["sf"])
        U, L = VB["units"], VB["labels"]

        def write(folder, mode):
            d = Path(tmp) / folder
            d.mkdir()
            with open(d / "replies.jsonl", "w") as f:
                for x in VB["req"]:
                    if mode == "original":
                        labs = [U[u][3] or "unsure" for u in x["units"]]
                    elif mode == "w2bad" and x["arm"] == "W2":
                        labs = ["unsure"] * len(x["units"])
                    else:
                        labs = [U[u][2] for u in x["units"]]
                    rep = "\n".join(f"{i}: {lab}" for i, lab in enumerate(labs, 1))
                    f.write(json.dumps({"key": x["key"], "arm": x["arm"], "reply": rep, "error": None}) + "\n")
            return d

        def analyse(d, out_name):
            args = ["--shards", SHARDS, "--replies", str(d / "replies.jsonl"), "--out", os.path.join(tmp, out_name)]
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                code = va.main(args, built=(RB_, VB))
            return code, buf.getvalue()

        d1 = write("gold", "gold")
        c1, t1 = analyse(d1, "o1.txt")
        check("E1 gold items: gates pass, A131 fixes 20 and breaks 0, GO; RB fixes 18; output without label names",
              c1 == 0 and t1.count('"passed": 1') == 4
              and "A131 A20: fixed 20, broken 0, net 20, unchanged 22 of 42 runs" in t1 and "DECISION GO (" in t1
              and "RB A20: fixed 18, broken 0, net 18 of 45 runs" in t1 and "A20: label accuracy 100.0%" in t1
              and "units whose checked label is the same under all four batchings (W0-W3): 4944 of 4944" in t1
              and not any(l in t1.lower() for l in L))
        d2 = write("w2bad", "w2bad")
        c2, t2 = analyse(d2, "o2.txt")
        check("E2 W2 unreadable: W2's gate fails, STOP", c2 == 0 and "DECISION STOP (gate failed for W2)" in t2)
        d3 = write("orig", "original")
        c3, t3 = analyse(d3, "o3.txt")
        check("E3 each unit's original label re-given: gates pass, STOP by the net (< 9)",
              c3 == 0 and t3.count('"passed": 1') == 4 and "DECISION STOP (fixed - broken " in t3)
        c4, _ = analyse(d1, "o1.txt")
        with open(d2 / "replies.jsonl", "a") as f:
            f.write(json.dumps({"key": "W0|b999|1", "arm": "W0", "reply": "x", "error": None}) + "\n")
        c5, _ = analyse(d2, "o5.txt")
        check("E4 refusals: existing --out; a row with a key outside the spec (exit 2, nothing written)",
              c4 == 2 and c5 == 2 and not os.path.exists(os.path.join(tmp, "o5.txt")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

bad = [n for n, ok_ in results if not ok_]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
