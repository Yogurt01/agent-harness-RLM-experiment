"""Tests of "checker strength and confidence" (2026-11-23) on synthetic data (no dataset text): the analysis
(tools/csc_analysis.py, with the real helper modules), the builder (tools/csc_build.py) and the kernel template
(kernel_labelcheck/csc_src.py: K scoring against a mock server, the F probe and fallback, the server hand-over).
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_csc_analysis.py (from experiments/rlm-repro/)."""
import hashlib, http.server, importlib.machinery, importlib.util, json, math, os, shutil, sys, tempfile, threading
from collections import Counter
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


ca = load("csc_analysis", os.path.join(HERE, "csc_analysis.py"))
mg = load("margin_gold_analysis", os.path.join(HERE, "margin_gold_analysis.py"))
lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
cp = load("csc_prepare", os.path.join(HERE, "csc_prepare.py"))
bld = load("csc_build", os.path.join(HERE, "csc_build.py"))
A, B, C, O = "alpha", "bravo", "charlie", "other"
LABELS = sorted([A, B, C, O])
results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")


def fails(f, exc=ca.Fail):
    try:
        f()
    except exc:
        return True
    return False


def task(kind, cands, golds, runs, prefix):
    rule = {"kind": kind, "candidates": cands, "scope": ("all",), "reason": ""}
    gl = [(None, "1", f"{prefix}{i}", g) for i, g in enumerate(golds)]
    g_ans = sra.answer_of(rule, [(u, lab) for _, u, _, lab in gl])
    pr_runs = [(f"{prefix}|{s}", {f"{prefix}{i}": lab for i, lab in pr.items()}) for s, pr in runs]
    return (kind, rule, gl, g_ans, pr_runs, {f"{prefix}{i}": f"u{prefix}{i}" for i in range(len(golds))})


T_cmp = task("compare_two", [A, B], [A, A, A, B, B, O], [
    (1, {0: B, 3: B}), (2, {0: A, 1: A, 2: A, 3: B, 4: B, 5: O}), (3, {5: B}), (4, {0: O, 5: A})], "c")
T_cnt = task("count_one", [A], [A, A, O], [(1, {0: O}), (2, {0: A, 1: A, 2: O})], "n")
T_max = task("argmax", [A, B, C], [A, A, A, A, B, C], [(1, {0: B, 1: B}), (2, {0: A, 1: A, 2: A, 3: A, 4: B, 5: C})], "m")
TQ = [T_cmp, T_cnt, T_max]
items = mg.items_of(TQ)
key = {it["key"]: it for it in items}
GOLD = {f"u{q}": lab for T in TQ for _, _, q, lab in T[2]}
ORIG = {u: g for u, g in GOLD.items()}
ORIG.update({"uc0": B, "uc5": B, "un0": O})  # three wrong original labels
ORIG["um0"] = None  # one unparsable original
U = {u: ("w", u, GOLD[u], "p", 1, ORIG[u]) for u in sorted(GOLD)}
IDS = sorted(U)


def scores_for(top_of, margin=2.0):
    """K rows: per unit, the label top_of[u] gets the highest score (log space)."""
    rows = []
    for i, u in enumerate(IDS):
        sc = [-5.0 - 0.01 * j for j in range(len(LABELS))]
        sc[LABELS.index(top_of[u])] = -5.0 + margin + 0.001 * i
        rows.append({"key": f"K|{u}|0", "unit": u, "scores": sc, "error": None})
    return rows


# ---------------------------------------------------------------- analysis
tab, why = ca.k_table(scores_for({u: ORIG[u] or A for u in IDS}), IDS, LABELS)
check("T1 normalized probabilities, top label and margin; incomplete K detected",
      tab is not None and all(abs(sum(v["p"].values()) - 1) < 1e-9 and 0 <= v["margin"] <= 1 for v in tab.values())
      and tab["uc0"]["top"] == B
      and ca.k_table(scores_for({u: A for u in IDS})[1:], IDS, LABELS)[0] is None
      and ca.k_table([dict(r, error="x") if r["unit"] == "uc0" else r for r in scores_for({u: A for u in IDS})],
                     IDS, LABELS)[0] is None
      and ca.k_table([dict(r, scores=r["scores"][:3]) for r in scores_for({u: A for u in IDS})], IDS, LABELS)[0] is None
      and ca.k_table([dict(r, scores=[float("nan")] * 4) for r in scores_for({u: A for u in IDS})], IDS, LABELS)[0]
      is None)
kr_all = scores_for({u: A for u in IDS})
kr_pref = [dict(r, scores=None, error="ValueError: the prompt tokens are not a proper prefix of prompt + label")
           if r["unit"] == "uc0" else r for r in kr_all]
orig100 = {f"x{i:03d}": A for i in range(100)}
tab100 = {u: {"top": (A if i < 60 else B)} for i, u in enumerate(sorted(orig100))}
check("T2 gate K: sanity, every request answered, no prefix failure; no agreement threshold; agreement descriptive",
      ca.k_gate(True, kr_all, IDS, LABELS)["passed"] == 1 and ca.k_gate(False, kr_all, IDS, LABELS)["passed"] == 0
      and ca.k_gate(True, kr_all[1:], IDS, LABELS)["passed"] == 0
      and ca.k_gate(True, kr_pref, IDS, LABELS)["prefix_failures"] == 1
      and ca.k_gate(True, kr_pref, IDS, LABELS)["passed"] == 0
      and ca.agreement(tab100, orig100) == (60, 100) and ca.agreement(tab100, dict(orig100, x099=None)) == (60, 99)
      and not hasattr(ca, "K_GATE_MIN"))
check("T3 AUROC: separation 1, reversed 0, ties 1/2, Mann-Whitney example",
      ca.auroc([3, 4], [1, 2]) == 1.0 and ca.auroc([1, 2], [3, 4]) == 0.0 and ca.auroc([1], [1]) == 0.5
      and abs(ca.auroc([1, 3, 3], [2, 3]) - (0 + 0 + 1 + 0.5 + 1 + 0.5) / 6) < 1e-12 and ca.auroc([], [1]) is None)
# K1: margins make the pairs of uc0 / uc5 the least confident
marg = {u: (0.1 if u in ("uc0", "uc5") else 0.9 - 0.001 * i) for i, u in enumerate(IDS)}
tabm = {u: {"margin": marg[u], "p": {l: 0.25 for l in LABELS}} for u in IDS}
pairs = ca.k1_order(items, tabm)
first = {u for _, _, u in pairs[:4]}
s3 = ca.pair_summary(mg, lca, sra, items, pairs, budget=3, net_min=1)
check("T4 K1 order by question margin (applied to every run with the question), exact budget, curve",
      first <= {"uc0", "uc5"} and len(pairs) == sum(len(it["pr"]) for it in items) and s3["checks"] == 3
      and len(s3["curve"]) == len(pairs) and pairs == ca.k1_order(items, tabm)
      and s3["fixed"] - s3["broken"] == s3["net"] and sum(s3["by_kind"][k]["checks"] for k in ca.KINDS) == 3
      and fails(lambda: ca.k1_order(items, {u: v for u, v in tabm.items() if u != "uc0"})))
# a partial check that breaks: run c|4 has offsetting errors (q0 alpha->other, q5 other->alpha)
only5 = [("c|4", "c5", "uc5")]
check("T5 a pair-level check can break a run (offsetting errors); checks to net >= threshold",
      ca.pair_summary(mg, lca, sra, items, only5, budget=1, net_min=1)["broken"] == 1
      and ca.pair_summary(mg, lca, sra, items, pairs, budget=len(pairs), net_min=1)["checks_to_net_min"] is not None)
tabe = {u: {"margin": 0.5, "p": {l: (0.9 if l == GOLD[u] else 0.1 / 3) for l in LABELS}} for u in IDS}
o2 = [it["key"] for it in ca.k2_order(mg, sra, items, tabe)]
ks = {it["key"]: mg.observed_k(sra, it) for it in items}
check("T6 K2 order: observed margin first, then the run's expected error rate (largest first)",
      [ks[k] for k in o2] == sorted(ks[k] for k in o2)
      and abs(ca.run_error_rate(key["c|2"], tabe) - 0.1) < 1e-9 and ca.run_error_rate(key["c|1"], tabe) > 0.1)
runs_w = ca.whole_runs(lca, sra, mg, items)
w = ca.w_at(runs_w, 5, 0)
d = ca.w_dist(runs_w, 5, draws=50)
check("T7 W: whole runs in a sha256 order, stop at the first that does not fit, never broken; distribution",
      w["checks"] <= 5 and w["broken"] == 0 and w == ca.w_at(runs_w, 5, 0)
      and ca.w_at(runs_w, 10 ** 6, 3)["fixed"] == sum(r[2] for r in runs_w)
      and d["p05"] <= d["p50"] <= d["p95"] and 0 <= d["share_net_ge_14"] <= 1)
check("T8 F decision: GO at net 14 with p <= 0.05; STOP at 13, at p > 0.05, when fixed <= broken, when incomplete",
      ca.f_decide(None, 14, 0, 0.0001)[0] == "GO" and ca.f_decide(None, 13, 0, 0.0001)[0] == "STOP"
      and ca.f_decide(None, 20, 6, 0.06)[0] == "STOP" and ca.f_decide("gate F failed", 30, 0, 0.0)[0] == "STOP")

# F part on synthetic units (labels "g" gold, "w" wrong), as the pilot's tests
Uf = {f"v{i:03d}": (1, "q", "g", "p", 1, ("w" if i < 60 else "g")) for i in range(200)}
reqf = [{"arm": "F", "unit": u, "rep": j, "key": f"F|{u}|{j}"} for j in range(1, 6) for u in sorted(Uf)]


def frows(unparsable=0.0, served=("qwen2.5-32b-instruct-awq",)):
    got, n = {}, 0
    for i, x in enumerate(reqf):
        rep = None if n < round(unparsable * len(reqf)) else "g"
        n += rep is None
        got[x["key"]] = {"reply": rep, "error": None, "served": served[i % len(served)]}
    return got


def ans(net):
    def fn(checks):
        if not checks:
            return {"count_one": Counter(runs=50, differ_before=32, fixed=0, broken=0)}
        return {"count_one": Counter(runs=50, differ_before=32, fixed=net + 1, broken=1, important_fixed=5,
                                     important_broken=1)}
    return fn


lab = lambda r: r["reply"]
l79, r79 = ca.f_part(lca, Uf, reqf, frows(0.21), lab, ans(20))
l80, r80 = ca.f_part(lca, Uf, reqf, frows(0.20), lab, ans(20))
l13, r13 = ca.f_part(lca, Uf, reqf, frows(), lab, ans(13))
l2m, r2m = ca.f_part(lca, Uf, reqf, frows(served=("qwen2.5-32b-instruct-awq", "x")), lab, ans(20))
check("T9 F: gate 79% fails, 80% passes; net 13 STOP; two served models incomplete; no Holm",
      r79["decision"] == "STOP" and "gate F failed" in "\n".join(l79) and r80["decision"] == "GO"
      and "(level 0.05, no Holm)" in "\n".join(l80) and r13["decision"] == "STOP"
      and "net fixed runs 13 < 14" in "\n".join(l13) and r2m["decision"] == "STOP"
      and "not exactly one registered served model" in "\n".join(l2m))

# whole analysis on the synthetic tasks
reqa = [{"arm": "F", "unit": u, "rep": j, "key": f"F|{u}|{j}"} for j in range(1, 6) for u in IDS]
gota = {x["key"]: {"reply": GOLD[x["unit"]], "error": None, "served": "qwen2.5-32b-instruct-awq"} for x in reqa}
labA = lambda r: r["reply"]
ansA = lambda checks: lca.answer_level(sra, TQ, checks)
k_ok = scores_for({u: (ORIG[u] or A) for u in IDS})
kp_rows = [dict(r, key=f"KP|{r['unit']}|0", arm="KP") for r in scores_for({u: (ORIG[u] or A) for u in IDS})
           if ORIG[r["unit"]] is not None and r["unit"] != "uc5"]  # one unit without a K-prefix score
lines_ok, res_ok = ca.analyse(mg, lca, sra, U, LABELS, reqa, gota, k_ok + kp_rows, labA, ansA, TQ)
lines_bad, res_bad = ca.analyse(mg, lca, sra, U, LABELS, reqa, gota, k_ok + kp_rows, labA, ansA, TQ, sanity=False)
lines_inc, res_inc = ca.analyse(mg, lca, sra, U, LABELS, reqa, gota, k_ok[1:] + kp_rows, labA, ansA, TQ)
t_ok, t_bad, t_inc = ("\n".join(x) for x in (lines_ok, lines_bad, lines_inc))
check("T10 K read only after its gate: pass -> agreement (descriptive, with the 1.7% note), K1 decision, K2, AUROC, "
      "K-prefix; failed sanity or a missing request -> neither K nor K-prefix read, F and controls still printed",
      res_ok["K"]["read"] and "K1: DECISION" in t_ok and "K2 (descriptive" in t_ok and "AUROC" in t_ok
      and "(1.7%)" in t_ok and "no threshold" in t_ok and "## K-prefix" in t_ok and "KP-K1" in t_ok
      and f"scored {len(kp_rows)} units" in t_ok
      and not res_bad["K"]["read"] and "sanity 0" in t_bad and "K1: at the budget" not in t_bad
      and "AUROC" not in t_bad and "K-prefix" not in t_bad.split("gate K failed")[1].split("## Controls")[0].replace(
          "K (and K-prefix) is not read", "")
      and not res_inc["K"]["read"] and "answered 14" in t_inc and "F: DECISION" in t_inc
      and "## Controls" in t_bad and "O (gold-chosen reference)" in t_inc)
check("T10b F accuracy against 90% printed (descriptive)", "F: accuracy of the checked labels 100.0% (>= 90.0%: yes)"
      in t_ok)
check("T11 exactly two decisions printed (F and K1); output has no label name or question",
      t_ok.count("DECISION") == 2 and "F: DECISION" in t_ok
      and sra.output_scan(t_ok, set(LABELS), {"c0", "n0", "m0"}) == (0, 0))
check("T12 self-check stops when the recorded counts are not reproduced",
      fails(lambda: ca.self_check(mg, lca, sra, TQ, items)))
with tempfile.NamedTemporaryFile() as tmpf:
    check("T13 an existing --out stops the run (runs once); missing arguments stop it",
          ca.main(["--shards", "x", "--replies", "x", "--scores", "x", "--env", "x", "--out", tmpf.name]) == 2
          and ca.main(["--shards", "x", "--replies", "x", "--scores", "x", "--out", "y"]) == 2
          and ca.main(["--shards", "x", "--out", "y"]) == 2)

# ---------------------------------------------------------------- K-prefix cut (tools/csc_prepare.kp_cut)
cut = lambda r, ch: cp.kp_cut(r, LABELS, ch, sa)
check("T13b K-prefix cut follows parse_label's step: one label (first match), bold, intro (first match after the "
      "intro, not an earlier mention); white space moved out; capital recorded; no cut when unparsable, not the "
      "chosen label, or the lower-cased length differs",
      cut("I think it is Alpha here.", A) == ("I think it is", " ", True)
      and cut("Maybe alpha or bravo, so **bravo**.", B) == ("Maybe alpha or bravo, so **", "", False)
      and cut("Not alpha or charlie; label: bravo", B) == ("Not alpha or charlie; label:", " ", False)
      and cut("Either alpha or bravo. Answer is bravo", B) == ("Either alpha or bravo. Answer is", " ", False)
      and cut("alpha? charlie? the answer is: charlie", C) is None
      and cut("alpha", A) == ("", "", False) and cut("no label", None) is None and cut("bravo", A) is None
      and cut("\u0130 alpha", A) is None)

# ---------------------------------------------------------------- kernel: build, K scoring, F probe
tmp = tempfile.mkdtemp(prefix="csc-test-")
try:
    units_syn = {f"z{i:02d}": ("w", "q", A, f"Classify item {i}: choose one of {', '.join(LABELS)}.", 1, A)
                 for i in range(6)}
    cuts_syn = {"z00": ("The label is", " ", False), "z01": ("", "", True), "z02": ("**", "", False)}
    req_syn = cp.requests(units_syn, cuts_syn)
    spec = cp.spec_bytes(req_syn, LABELS)
    sp, up = os.path.join(tmp, "spec.json"), os.path.join(tmp, "units.json")
    open(sp, "wb").write(spec)
    json.dump({"spec_sha256": hashlib.sha256(spec).hexdigest()}, open(up, "w"))
    src = os.path.join(HERE, "..", "kernel_labelcheck", "csc_src.py")
    built = bld.build(sp, up, src)
    try:
        bld.build(sp, up, src, src_sha="0" * 64)
        bad_src = False
    except bld.Fail as e:
        bad_src = e.code == 4
    json.dump({"spec_sha256": "0" * 64}, open(os.path.join(tmp, "u2.json"), "w"))
    try:
        bld.build(sp, os.path.join(tmp, "u2.json"), src)
        bad_spec = False
    except bld.Fail as e:
        bad_spec = e.code == 4
    kp = os.path.join(tmp, "csc_vllm.py")
    open(kp, "w").write(built)
    os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
    k = load("csc_vllm", kp)
    sp_obj = k.load_spec()
    check("T14 builder: template, helpers and parse_label inserted; spec embedded; refusals; constants",
          bad_src and bad_spec and "__HELPERS__" not in built.split('"""', 2)[2] and "def parse_label" in built
          and "def start_vllm" in built and sp_obj["labels"] == LABELS and len(sp_obj["probe_keys"]) == 30
          and k.SESSIONS == {"1": ["4b", "f"]} and k.BUDGET_S == {"1": 28800} and k.K_CONCURRENCY == 2
          and [m[1] for m in k.MODELS["f"]] == list(ca.F_MODELS)
          and k.parse_label("it is alpha.", LABELS) == A and k.parse_label("alpha or bravo", LABELS) is None)

    # mock server: char-level tokenizer; prompt log-probability of token t = -0.1 * (t % 5 + 1)
    state = {"break_prefix": False, "chat_reply": "alpha"}

    def render(messages, gen):
        s = "".join(f"<{m['role']}>{m['content']}</{m['role']}>" for m in messages)
        if state["break_prefix"] and messages[-1]["role"] == "assistant":
            s = "!" + s
        return s + ("<assistant>" if gen else "")

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/tokenize":
                msgs = body["messages"]
                if body.get("continue_final_message"):  # the assistant message left open
                    s = render(msgs[:-1], True) + msgs[-1]["content"]
                elif msgs[-1]["role"] == "assistant":  # template of an assistant turn: open tag, content, close tag
                    s = render(msgs[:-1], True) + msgs[-1]["content"] + "</assistant>"
                    s = ("!" + s) if state["break_prefix"] else s
                else:
                    s = render(msgs, body["add_generation_prompt"])
                out = {"tokens": [ord(c) for c in s], "count": len(s)}
            elif self.path == "/v1/completions":
                state.setdefault("lists_per_request", set()).add(len(body["prompt"]))
                ch = []
                for i, ids in enumerate(body["prompt"]):
                    pl = [None] + [{str(t): {"logprob": -0.1 * (t % 5 + 1), "rank": 1}} for t in ids[1:]]
                    ch.append({"index": i, "text": "x", "prompt_logprobs": pl})
                out = {"choices": ch}
            else:
                out = {"choices": [{"message": {"content": state["chat_reply"]}, "finish_reason": "stop"}],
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
        kreq = [x for x in sp_obj["requests"] if x["arm"] == "K"]
        kpreq = [x for x in sp_obj["requests"] if x["arm"] == "KP"]
        kpout = Path(tmp) / "kp.jsonl"
        donep = k.run_requests("q4", kpreq, {}, kpout, 1e12, base, labels=LABELS, workers=k.K_CONCURRENCY)
        kprows = {r["unit"]: r for r in (json.loads(l) for l in open(kpout))}
        lp = lambda text: sum(-0.1 * (ord(c) % 5 + 1) for c in text)
        want0 = [lp(" " + lab) for lab in LABELS]
        want1 = [lp(lab[0].upper() + lab[1:]) for lab in LABELS]
        pre0 = len(f"<user>{units_syn['z00'][3]}</user><assistant>The label is")
        pre1 = len(f"<user>{units_syn['z01'][3]}</user><assistant>")
        kout = Path(tmp) / "k.jsonl"
        done = k.run_requests("q4", kreq, {}, kout, 1e12, base, labels=LABELS, workers=k.K_CONCURRENCY)
        rows = [json.loads(l) for l in open(kout)]
        r0 = next(r for r in rows if r["unit"] == kreq[0]["unit"])
        pre = [ord(c) for c in f"<user>{kreq[0]['prompt']}</user><assistant>"]
        want = [sum(-0.1 * (t % 5 + 1) for t in [ord(c) for c in lab + "</assistant>"]) for lab in LABELS]
        san = k.k_sanity("q4", base)
        state["break_prefix"] = True
        bad_row = k.k_row("q4", kreq[0], LABELS, base)
        state["break_prefix"] = False
        check("T15b K-prefix scoring: open assistant message, white space and label tokens only (no end-of-turn), "
              "capital first letter when cap, empty prefix = generation prompt, arm recorded",
              donep["sent"] == 3 and donep["errors"] == 0 and kprows["z00"]["arm"] == "KP"
              and kprows["z00"]["n_prompt_tokens"] == pre0 and kprows["z01"]["n_prompt_tokens"] == pre1
              and all(abs(a - b) < 1e-9 for a, b in zip(kprows["z00"]["scores"], want0))
              and all(abs(a - b) < 1e-9 for a, b in zip(kprows["z01"]["scores"], want1))
              and kprows["z00"]["n_label_tokens"] == [len(l) + 1 for l in LABELS])
        check("T15 K scoring: sum of the log-probabilities of the label and end-of-turn tokens, raw scores in label "
              "order, one token list per request, prefix check, sanity ranks 42 above 41",
              done["sent"] == 6 and done["errors"] == 0 and r0["n_prompt_tokens"] == len(pre)
              and all(abs(a - b) < 1e-9 for a, b in zip(r0["scores"], want))
              and r0["n_label_tokens"] == [len(l) + len("</assistant>") for l in LABELS]
              and san["scores"][0] > san["scores"][1] and bad_row["error"] and "prefix" in bad_row["error"]
              and bad_row["attempts"] == 2 and "reply" not in r0 and state["lists_per_request"] == {1})

        # F phase: probe, fallback, selection (serve / stop stubs; requests go to the mock)
        stopped, served_seq = [], []

        def fake_serve(mk, venv, tp, tm, env, start=0):
            if start >= len(k.MODELS[mk]):
                return None, None, None
            served_seq.append(k.MODELS[mk][start][1])
            state["chat_reply"] = replies_by_model[k.MODELS[mk][start][1]]
            return f"proc{start}", k.MODELS[mk][start][1], start

        k.serve = fake_serve
        k.stop_server = lambda proc, env, what: stopped.append(proc)
        k.PORT = srv.server_address[1]
        Tm = k.Timings(Path(tmp) / "timings.json")
        freq = [x for x in sp_obj["requests"] if x["arm"] == "F"]

        def run_f(case):
            out = Path(tmp) / case
            out.mkdir()
            (out / "labelcheck").mkdir()
            k.OUT = out
            env, held = {"phases": {}}, {}
            stopped.clear()
            served_seq.clear()
            k.phase_f(sp_obj, freq, Path(tmp), 2, Tm, env, 1e12, held)
            rows = [json.loads(l) for l in open(out / "labelcheck" / "replies.jsonl")] if \
                (out / "labelcheck" / "replies.jsonl").exists() else []
            return env, held, rows, out

        P0, P1 = k.MODELS["f"][0][1], k.MODELS["f"][1][1]
        replies_by_model = {P0: "alpha or bravo, it depends", P1: "alpha"}
        env1, held1, rows1, out1 = run_f("fallback")
        replies_by_model = {P0: "alpha", P1: "alpha"}
        env2, held2, rows2, out2 = run_f("primary")
        replies_by_model = {P0: "no idea", P1: "no idea"}
        env3, held3, rows3, out3 = run_f("lastkept")
        check("T16 F probe: primary failing the probe -> its probe replies set aside, server stopped, fallback serves "
              "every F request; primary passing -> kept; the last model kept whatever its rate",
              P0 == "qwen2.5-32b-instruct-awq" and P1 == "mistral-small-24b-instruct-2501-awq"
              and env1["f_selected"] == P1 and held1["proc"] == "proc1"
              and (out1 / "labelcheck" / f"f_probe_rejected_{P0}.jsonl").exists()
              and sorted(r["key"] for r in rows1) == sorted(x["key"] for x in freq)
              and {r["served"] for r in rows1} == {P1}
              and [p["passed"] for p in env1["f_probe"]] == [0, 1]
              and env2["f_selected"] == P0 and len(rows2) == len(freq)
              and served_seq == [P0, P1]
              and env3["f_selected"] == P1 and env3["f_probe"][-1]["passed"] == 0
              and len(rows3) == len(freq))
        # the stop of the rejected primary (run 1): recorded through the stub in phase_f
        k.stop_server = lambda proc, env, what: stopped.append(proc)
        replies_by_model = {P0: "alpha or bravo, it depends", P1: "alpha"}
        env4, held4, rows4, _ = run_f("stopcheck")
        stopped4 = list(stopped)
        k.MODELS["f"] = [(r, s, v, 10, a) for r, s, v, _, a in k.MODELS["f"]]  # max-model-len too small
        env5, held5, rows5, _ = run_f("toolong")
        check("T17 the rejected primary is stopped before the fallback starts; a prompt longer than the model's limit "
              "stops the phase before any request, the server handed back for its stop",
              stopped4 == ["proc0"] and held4["proc"] == "proc1"
              and "exceeds" in env5["phases"]["f"]["error"] and rows5 == [] and held5["proc"] == "proc0")
    finally:
        srv.shutdown()

    # K phase hands its server to the caller even when the scoring sanity check fails
    k.serve = lambda mk, venv, tp, tm, env, start=0: ("proc4b", "q4", 0)

    def bad_sanity(served, base):
        raise RuntimeError("K scoring sanity check failed")
    k.k_sanity = bad_sanity
    held, envk = {}, {"phases": {}}
    try:
        k.phase_k(sp_obj, [], Path(tmp), 2, Tm, envk, 1e12, held)
        raised = False
    except RuntimeError:
        raised = True
    check("T18 K phase: a failed scoring sanity check is recorded (passed 0), raises after the server is handed to the "
          "caller (to be stopped)",
          raised and held == {"proc": "proc4b", "served": "q4"} and envk["k_sanity"]["passed"] == 0)
    # Amendment-2 behaviour kept in the new serve(): no start on busy GPUs; the start index skips the primary
    k2 = load("csc_vllm_b", kp)
    k2.GPU_POLL_S, k2.GPU_WAIT_S = 0.01, 0.05
    calls = []

    def fake_start(*a, **kw):
        calls.append(a[2])
        raise RuntimeError("vLLM exited with code 1")
    k2.start_vllm, k2.run = fake_start, (lambda *a, **kw: None)
    Tm2 = k2.Timings(Path(tmp) / "timings2.json")
    k2.gpu_memory_used = lambda: [0, 11650]
    busy = fails(lambda: k2.serve("f", Path(tmp), 2, Tm2, {}), k2.InfraError) and calls == []
    k2.gpu_memory_used = lambda: [0, 0]
    env_b = {}
    both = k2.serve("f", Path(tmp), 2, Tm2, env_b) == (None, None, None) and calls == [m[1] for m in k2.MODELS["f"]]
    calls.clear()
    skip = k2.serve("f", Path(tmp), 2, Tm2, {}, start=1) == (None, None, None) and calls == [k2.MODELS["f"][1][1]]
    check("T19 serve(): no start on busy GPUs (InfraError); with free memory every entry tried in order; start index "
          "skips earlier entries", busy and both and skip
          and [c["when"] for c in env_b["gpu_checks"]][:2] == [f"before starting {k2.MODELS['f'][0][1]}",
                                                               f"after stopping {k2.MODELS['f'][0][1]}"])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

bad = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
