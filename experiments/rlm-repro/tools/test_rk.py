"""Tests of "R1-keyed robustness" (DRAFT 2026-11-29): tools/rk_prepare.py, tools/rk_analysis.py, tools/rk_build.py and
the kernel template kernel_labelcheck/rk_src.py.

Synthetic parts (made-up labels "alpha", "bravo", "charlie", made-up items; no dataset text):
  P1 partition: deterministic, every unit once, batches of 10 with a shorter last one, the order differs from the
     original order key and between seeds.
  P2 requests: P1-P3 then S2, repetition-major, keys, the prompt equals tools/sf_prepare.r1_prompt with the batch's
     label set (S2: per dataset, one label set per batch); source batches per dataset by the original procedure.
  A1 arm_labels: a missing row, an error row, an unreadable item and a reply with too few lines counted as the gate
     and the details need.
  A2 decide_robust: gate failed; median net < 14; a partition with p >= 0.05; a partition with p < 0.05 but fixed <
     broken; robust.
  A3 by_group, same_share and kind_counts.
  B1 builder: helpers inserted, cap filled, spec embedded, constants and metadata checked; refusals.
  B2 (Amendment 1) compact spec: every distinct prompt stored once; the kernel's load_spec expands it to the registered
     spec bytes; a kernel whose SPEC_SHA256 differs refuses to load; a compact form that does not expand back is
     refused by the builder.
  K1 kernel against a mock server: the R2 diagnosis records greedy ids and strings, the first-token top list with
     detokenized ids, the prompt tail, the scored candidate ids and scores; kernel_file hashes the file; phase_4b
     sends P1, P2, P3, S2 in that order and still sends them when every diagnosis call fails.
End to end (real units from the local shards, synthetic session rows in a temporary folder that is deleted):
  E1 every item answering gold: gates pass, each partition fixes 32 and breaks 0, ROBUST; S2 and S3 lines present;
     output without label names or questions.
  E2 P2's replies unreadable: P2's gate fails, NOT ROBUST.
  E3 every item answering the unit's original label: gates pass, NOT ROBUST (median net below 14).
  E4 refusals: an existing --out; a row with a key outside the spec.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_rk.py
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


rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
ra = load("rk_analysis", os.path.join(HERE, "rk_analysis.py"))
bld = load("rk_build", os.path.join(HERE, "rk_build.py"))
sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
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


# P1
ids = [f"u{i:03d}" for i in range(23)]
p1, p1b, p2 = rkp.partition(ids, 1, 10), rkp.partition(list(reversed(ids)), 1, 10), rkp.partition(ids, 2, 10)
orig = sfp.r1_batches(ids)
check("P1 partition: deterministic, every unit once, 10 / 10 / 3, differs from the original order and between seeds",
      p1 == p1b and sorted(u for b in p1 for u in b) == ids and [len(b) for b in p1] == [10, 10, 3]
      and [u for b in p1 for u in b] != [u for b in orig for u in b] and p1 != p2
      and rkp.as_sets(p1) != rkp.as_sets(p2))

# P2
tj = {"r1_template": "Label {k} items as {labels}:\n{items}\nGive {k} lines."}
s1 = {"labels": LABELS, "units": {u: ("w", f"item {u} {{labels}}", A, None, 1, A) for u in ids}}
parts = {P: rkp.partition(ids, s, 10) for P, s in rkp.PARTITION_SEEDS.items()}
s2_units = {"x1": ("d1", "first {k}", A, None), "x2": ("d1", "second", B, A), "y1": ("d2", "third", "delta", None)}
src = {"S2": {"units": s2_units, "labels": {"d1": [A, B], "d2": ["delta", "echo"]},
              "batches": rkp.source_batches(s2_units, sfp)}}
req = rkp.requests(sfp, tj, s1, parts, src)
cnt = Counter(x["arm"] for x in req)
first_p1 = [x for x in req if x["arm"] == "P1"][0]
s2req = [x for x in req if x["arm"] == "S2"]
check("P2 requests: P1-P3 (3 batches x 5 seeds each) then S2 (2 batches x 5); keys; prompts equal sf_prepare.r1_prompt; "
      "S2 per dataset with its own labels; text inside an item never filled",
      [x["arm"] for x in req] == sorted([x["arm"] for x in req], key=["P1", "P2", "P3", "S2"].index)
      and cnt == Counter({"P1": 15, "P2": 15, "P3": 15, "S2": 10}) and len({x["key"] for x in req}) == len(req)
      and first_p1["key"] == "P1|b000|1" and first_p1["seed"] == 1001 and first_p1["units"] == parts["P1"][0]
      and first_p1["prompt"] == sfp.r1_prompt(tj, LABELS, [s1["units"][u][1] for u in parts["P1"][0]])
      and "{labels}" in first_p1["prompt"]
      and src["S2"]["batches"] == [("d1", sfp.r1_batches(["x1", "x2"])[0]), ("d2", ["y1"])]
      and s2req[0]["prompt"] == sfp.r1_prompt(tj, [A, B], [s2_units[u][1] for u in src["S2"]["batches"][0][1]])
      and s2req[1]["prompt"] == sfp.r1_prompt(tj, ["delta", "echo"], ["third"])
      and [x["rep"] for x in s2req] == [1, 1, 2, 2, 3, 3, 4, 4, 5, 5])

# A1
xs = [{"key": "k1", "units": ["a", "b", "c"]}, {"key": "k2", "units": ["d", "e"]}, {"key": "k3", "units": ["f"]},
      {"key": "k4", "units": ["g", "h"]}]
got = {"k1": {"reply": "1: alpha\n2: bravo\n3: nonsense", "error": None}, "k2": {"reply": None, "error": "boom"},
       "k4": {"reply": "1: charlie", "error": None}}
reps, listed, answered, par, items, det = ra.arm_labels(xs, got, lambda x: LABELS, an.parse_r1, sa.parse_label,
                                                        an.r1_detail)
g = an.gate(listed, answered, par, items)
check("A1 arm_labels: missing and error rows unanswered; unreadable and missing items unparsable; details",
      (listed, answered, par, items) == (4, 2, 3, 8) and dict(reps) == {"a": [A], "b": [B], "c": [None],
                                                                      "g": [C], "h": [None]}
      and det == Counter({"replies": 2, "replies_returned_count_differs": 1, "items_missing": 1,
                          "items_unreadable": 2}) and g["passed"] == 0)

# A2
ok = lambda f, b, p: {"passed": 1, "fixed": f, "broken": b, "p": p}
d_gate = ra.decide_robust({"P1": ok(15, 1, 0.001), "P2": {"passed": 0, "fixed": None, "broken": None, "p": None},
                           "P3": ok(15, 1, 0.001)})
d_med = ra.decide_robust({"P1": ok(20, 1, 1e-5), "P2": ok(13, 0, 2e-4), "P3": ok(12, 0, 5e-4)})
d_p = ra.decide_robust({"P1": ok(15, 1, 0.0005), "P2": ok(16, 2, 0.001), "P3": ok(20, 6, 0.06)})
d_dir = ra.decide_robust({"P1": ok(15, 1, 0.0005), "P2": ok(16, 2, 0.001), "P3": ok(0, 14, 1e-4)})
d_ok = ra.decide_robust({"P1": ok(15, 1, 0.0005), "P2": ok(14, 0, 1e-4), "P3": ok(16, 2, 0.001)})
check("A2 decide_robust: gate failed, median < 14, p >= 0.05, wrong direction -> NOT ROBUST; all met -> ROBUST",
      d_gate[0] == "NOT ROBUST" and "P2" in d_gate[1] and d_med[0] == "NOT ROBUST" and "median" in d_med[1]
      and d_p[0] == "NOT ROBUST" and "P3" in d_p[1] and d_dir[0] == "NOT ROBUST" and "P3" in d_dir[1]
      and d_ok[0] == "ROBUST")

# A3
per = {"compare_two": Counter(runs=29, differ_before=12, fixed=10, broken=1), "argmax": Counter(runs=2, differ_before=2,
       fixed=2), "argmin": Counter(runs=3, differ_before=3, fixed=2), "count_one": Counter(runs=16, differ_before=15,
       fixed=1, broken=0), "two_user": Counter()}
check("A3 by_group (comparison = compare_two + argmax + argmin), same_share, kind_counts drops types without runs",
      ra.by_group(per) == {"comparison": {"runs": 34, "fixable": 17, "fixed": 14, "broken": 1},
                           "count_one": {"runs": 16, "fixable": 15, "fixed": 1, "broken": 0}}
      and ra.same_share([{"a": A, "b": B}, {"a": A, "b": C}, {"a": A, "b": B}], ["a", "b"]) == 1
      and ra.kind_counts(per) == {"compare_two": (29, 12), "argmax": (2, 2), "argmin": (3, 3), "count_one": (16, 15)})

tmp = tempfile.mkdtemp(prefix="test-rk-")
try:
    # B1
    spec = rkp.spec_bytes(req, {"temperature": 0.7, "max_tokens": 64})
    sp, upath = os.path.join(tmp, "spec.json"), os.path.join(tmp, "units.json")
    open(sp, "wb").write(spec)
    json.dump({"spec_sha256": hashlib.sha256(spec).hexdigest()}, open(upath, "w"))
    src_path = os.path.join(HERE, "..", "kernel_labelcheck", "rk_src.py")
    src_sha = hashlib.sha256(open(src_path, "rb").read()).hexdigest()
    built = bld.build(sp, upath, src_path, src_sha)
    bad_src = fails(lambda: bld.build(sp, upath, src_path, "0" * 64), bld.Fail)
    json.dump({"spec_sha256": "0" * 64}, open(os.path.join(tmp, "bad.json"), "w"))
    bad_spec = fails(lambda: bld.build(sp, os.path.join(tmp, "bad.json"), src_path, src_sha), bld.Fail)
    kp = os.path.join(tmp, "rk_vllm.py")
    open(kp, "w").write(built)
    os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
    k = load("rk_vllm", kp)
    sp_obj = k.load_spec()
    check("B1 builder: helpers inserted, cap filled, spec embedded, constants and metadata (as rlm-subcall-formats but "
          "the id); refusals",
          bad_src and bad_spec and "def start_vllm" in built and "def parse_label" not in built and "__CAP__" not in built
          and src_sha == bld.SRC_SHA and sp_obj["requests"] == req and k.BUDGET_S == {"1": bld.TIMEOUT}
          and k.ARMS == ["P1", "P2", "P3", "S2"] and bld.METADATA["id"] == "bnnguynhu/rlm-r1keyed-robustness"
          and bld.METADATA["is_private"] == "true" and bld.METADATA["machine_shape"] == "NvidiaTeslaT4"
          and bld.METADATA["code_file"] == "rk_vllm.py")

    # B2
    cs = json.loads(bld.compact_spec(spec))
    k_sha = k.SPEC_SHA256
    k.SPEC_SHA256 = "0" * 64
    try:
        k.load_spec()
        refused_load = False
    except RuntimeError:
        refused_load = True
    k.SPEC_SHA256 = k_sha
    orig_ser = bld.serialise
    bld.serialise = lambda o: orig_ser(o) + (b" " if isinstance(o, dict) and "texts" not in o else b"")
    refused_build = fails(lambda: bld.compact_spec(spec), bld.Fail)
    bld.serialise = orig_ser
    check("B2 compact spec: distinct prompts once, requests by index; load_spec gives the registered bytes; a changed "
          "SPEC_SHA256 refuses to load; a compact form that does not expand back is refused",
          len(cs["texts"]) == len({x["prompt"] for x in req}) < len(req) and all("prompt" not in r for r in cs["requests"])
          and k.spec_bytes(k.load_spec()) == spec and k_sha == hashlib.sha256(spec).hexdigest()
          and refused_load and refused_build)

    # K1 mock server: char-level tokenizer (id = ord), log-probability of token t = -0.1 * (t % 5 + 1)
    state = {"broken": False, "chats": []}

    def render(messages, gen):
        return "".join(f"<{m['role']}>{m['content']}</{m['role']}>" for m in messages) + ("<assistant>" if gen else "")

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if state["broken"] and self.path != "/v1/chat/completions" or (state["broken"] and body.get("logprobs")):
                self.send_response(500)
                self.end_headers()
                return
            if self.path == "/tokenize":
                msgs = body["messages"]
                if msgs[-1]["role"] == "assistant":
                    s = render(msgs[:-1], True) + msgs[-1]["content"] + "</assistant>"
                else:
                    s = render(msgs, body["add_generation_prompt"])
                out = {"tokens": [ord(c) for c in s], "count": len(s)}
            elif self.path == "/detokenize":
                out = {"prompt": "".join(chr(t) for t in body["tokens"])}
            elif self.path == "/v1/completions":
                out = {"choices": [{"index": i, "text": "x", "prompt_logprobs": [None] + [
                    {str(t): {"logprob": -0.1 * (t % 5 + 1), "rank": 1}} for t in ids_[1:]]}
                    for i, ids_ in enumerate(body["prompt"])]}
            else:
                state["chats"].append(body)
                if body.get("logprobs"):
                    asid = body.get("return_tokens_as_token_ids")
                    tok = lambda c: f"token_id:{ord(c)}" if asid else c
                    out = {"choices": [{"message": {"content": "yes"}, "finish_reason": "stop", "logprobs": {"content": [
                        {"token": tok(c), "logprob": -0.01, "top_logprobs": [{"token": tok(c), "logprob": -0.01},
                                                                              {"token": tok("n"), "logprob": -4.0}]}
                        for c in "yes"]}}], "usage": {"prompt_tokens": 12, "completion_tokens": 3}}
                else:
                    out = {"choices": [{"message": {"content": "1: alpha"}, "finish_reason": "stop"}],
                           "usage": {"completion_tokens": 3}}
            b = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        lp = lambda text: sum(-0.1 * (ord(c) % 5 + 1) for c in text)
        dg = k.r2_diag("q4", base)
        y = dg["yn_true"]
        kf = k.kernel_file()
        check("K1 R2 diagnosis: greedy ids and strings, first-token top list with detokenized ids, prompt tail, scored "
              "candidate ids and scores; kernel_file hashes the file",
              sorted(dg) == ["k", "yn_false", "yn_true"] and y["greedy_ids"]["generated_ids"] == [ord(c) for c in "yes"]
              and y["greedy_ids"]["first_token_top"][0] == {"id": ord("y"), "logprob": -0.01, "text": "y"}
              and y["greedy_ids"]["first_token_top"][1]["text"] == "n"
              and y["greedy_strings"]["first_token_top"][0] == {"token": "y", "logprob": -0.01}
              and y["prompt"]["tail_text"] == "stant>" and y["prompt"]["tail_ids"] == [ord(c) for c in "stant>"]
              and [s["candidate"] for s in y["scored"]] == ["yes", "no"]
              and y["scored"][0]["scored_ids"] == [ord(c) for c in "yes</assistant>"]
              and abs(y["scored"][1]["score"] - lp("no</assistant>")) < 1e-9
              and dg["k"]["scored"][0]["candidate"] == "42"
              and all(c.get("temperature") == 0 and c.get("max_tokens") == 8 and c.get("top_logprobs") == 10
                      and "chat_template_kwargs" not in c for c in state["chats"])
              and kf["sha256"] == hashlib.sha256(open(kp, "rb").read()).hexdigest())
        k.serve = lambda mk, venv, tp, tm, env, start=0: ("proc", "q4", 0)
        k.PORT = srv.server_address[1]
        state["broken"] = True
        out = Path(tmp) / "phase"
        (out / "labelcheck").mkdir(parents=True)
        k.OUT = out
        env, held = {"phases": {}}, {}
        k.phase_4b(sp_obj, sp_obj["requests"], Path(tmp), 2, k.Timings(Path(tmp) / "tm.json"), env, 1e12, held)
        rows = [json.loads(l) for l in open(out / "labelcheck" / "replies.jsonl")]
        diag_errors = all("error" in v["greedy_ids"] and "error" in v["greedy_strings"] and "scored_error" in v
                          for v in env["r2_diag"].values())
        order = [r["arm"] for r in rows]
        check("K2 phase_4b: every diagnosis call failing is recorded and the arms still run; P1, P2, P3, S2 sent in "
              "that order, in full; server handed to the caller",
              diag_errors and Counter(order) == cnt and order == sorted(order, key=["P1", "P2", "P3", "S2"].index)
              and list(env["phases"]["4b"]) == ["P1", "P2", "P3", "S2"] and held == {"proc": "proc", "served": "q4"})
    finally:
        srv.shutdown()

    # E: end to end with the real units and synthetic session rows
    if not glob.glob(SHARDS):
        check("E shards found for the end-to-end tests", False)
    else:
        Bd = rkp.build_all(SHARDS)
        U, L, s2 = Bd["s1"]["units"], Bd["s1"]["labels"], Bd["src"]["S2"]["units"]

        def write(folder, mode):
            d = Path(tmp) / folder
            d.mkdir()
            with open(d / "replies.jsonl", "w") as f:
                for x in Bd["req"]:
                    if x["arm"] == "S2":
                        labs = [s2[u][2] for u in x["units"]]
                    elif mode == "original":
                        labs = [U[u][5] or "unsure" for u in x["units"]]
                    elif mode == "p2bad" and x["arm"] == "P2":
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
                code = ra.main(args)
            return code, buf.getvalue()

        d1 = write("gold", "gold")
        c1, t1 = analyse(d1, "o1.txt")
        check("E1 gold items: gates pass, each partition fixes 32 and breaks 0, ROBUST; S2 fixes its 9 differing runs; "
              "S3 lines present; output without label names",
              c1 == 0 and t1.count('"passed": 1') == 5  # 4 gates + the S2 descriptive line
              and all(f"{P}: fixed 32, broken 0, net 32 of 50 runs" in t1 for P in ("P1", "P2", "P3"))
              and "DECISION ROBUST (" in t1 and "label accuracy 100.0%" in t1
              and "units whose checked label is the same under all four batchings (original, P1, P2, P3): " in t1
              and "differs from gold (fixable) 9; fixed 9, broken 0" in t1 and "S3 (version 1 replies" in t1
              and "differs from gold (fixable) 19;" in t1 and not any(l in t1.lower() for l in L))
        d2 = write("p2bad", "p2bad")
        c2, t2 = analyse(d2, "o2.txt")
        check("E2 P2 unreadable: P2's gate fails, no answer-level result for P2, NOT ROBUST",
              c2 == 0 and "P2: gate failed; no answer-level result" in t2 and "DECISION NOT ROBUST (gate failed for P2)" in t2)
        d3 = write("orig", "original")
        c3, t3 = analyse(d3, "o3.txt")
        check("E3 each unit's original label re-given: gates pass, NOT ROBUST by the median net (< 14)",
              c3 == 0 and t3.count('"passed": 1') == 5
              and "DECISION NOT ROBUST (median of fixed - broken over the partitions " in t3)
        c4, _ = analyse(d1, "o1.txt")
        with open(d2 / "replies.jsonl", "a") as f:
            f.write(json.dumps({"key": "P1|b999|1", "arm": "P1", "reply": "x", "error": None}) + "\n")
        c5, _ = analyse(d2, "o5.txt")
        check("E4 refusals: existing --out; a row with a key outside the spec (exit 2, nothing written)",
              c4 == 2 and c5 == 2 and not os.path.exists(os.path.join(tmp, "o5.txt")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

bad = [n for n, ok_ in results if not ok_]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
