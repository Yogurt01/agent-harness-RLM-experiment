"""Tests of "Generalization G: HA against d1 on agnews, yahoo and spam (16K)" (registered 2026-12-10): tools/gen_prepare.py,
tools/gen_build.py, tools/gen_analysis.py, tools/gen_mde.py (functions only) and kernel_labelcheck/gl_src.py.

Synthetic parts (made-up labels and items; no dataset text):
  N1 list line and order: the list line is read back by the header rule form; a quote in a name is refused; round robin;
     line codes (index in the sorted lower-case set, "u" for no label).
  N2 requests: arms dataset x W0-W3 in order, each with its dataset's label list; keys unique.
  N3 labelling build: the kernel's load_spec rebuilds exactly the request-list bytes; refusals (template sha256, request
     list sha256, size); constants (12 arms, cap 3,600 s).
  N4 analysis functions: exact sign-flip p equals brute force over all sign vectors (200 random cases); the statistic's
     weights 1/(3 n); every branch of decide; w levels; parse_codes (gate counts with a missing, an error and a
     truncated row; codes per line).
  N5 (deviation 2026-12-10, run after E2 because it needs the built runner): made-up labels with capitals, "&", "/" and
     several words: parse_codes reads them (the call before the deviation reads none); the planner's plan in any case
     is mapped to codes, executed and scored case-insensitively.
End to end (real windows from the local shards; nothing printed but counts and PASS/FAIL):
  E1 inputs: 19 / 44 / 16 comparison and 12 / 5 / 12 count_one tasks; the label list is in the context of agnews and
     yahoo, not spam; request list and kernel input as tools/gen_units.json; the real labelling build.
  E2 runner (placeholder codes): phases gen_ha (432 runs), gen_d1_s1, gen_d1_s2 (79 each); d1's instruction holds the
     list line for spam only; the planner's user message holds it once for every dataset; the executor, given the
     correct plan and the gold codes, gives the gold answer in every task whose scope is all lines or users (and the
     date-scoped tasks are counted); the record's primary set is exactly the comparison tasks scoped to all lines or
     users (19 / 44 / 6) and its date-scoped set the other 10.
  E3 analysis on a synthetic session (gold codes in all 4 sets, correct plans, d1 always wrong): runs end to end, the
     W0 self-check holds; the primary set is the 69 tasks scoped to all lines or users (19 / 44 / 6) with T = 100 points
     and GO; the secondary has all 79; the 10 date-scoped tasks are described; the output holds no label name.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_gen.py
"""
import contextlib, glob, hashlib, importlib.machinery, importlib.util, io, itertools, json, os, random, shutil, sys
import tempfile
from collections import Counter
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
SHARDS = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")
KL = os.path.join(HERE, "..", "kernel_labelcheck")


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


gp = load("gen_prepare", os.path.join(HERE, "gen_prepare.py"))
gb = load("gen_build", os.path.join(HERE, "gen_build.py"))
ga = load("gen_analysis", os.path.join(HERE, "gen_analysis.py"))
sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
sfa = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
results = []
h = lambda b: hashlib.sha256(b).hexdigest()


def check(name, cond):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")


def fails(f, exc):
    try:
        f()
    except exc:
        return True
    return False


rng = random.Random(20261210)
fake = ["".join(rng.choice("abcdefghij") for _ in range(6)) for _ in range(5)]
LAB = {"d1x": fake[:2], "d2x": fake[2:5]}

# N1
import re
if True:
    hdr_rx = re.compile(r"(\d+) categories: ((?:'[^']*'(?:, )?)+)\.")
ll = gp.list_line(["Zeta", "alpha", "Mid Word"])
m = hdr_rx.findall(ll)
canon = sorted(l.lower() for l in LAB["d2x"])
check("N1 list line, round robin, line codes",
      len(m) == 1 and m[0][0] == "3" and re.findall(r"'([^']*)'", m[0][1]) == ["Zeta", "alpha", "Mid Word"]
      and fails(lambda: gp.list_line(["it's", "b"]), gp.Fail)
      and gp.round_robin([[1, 2, 3], [10], [20, 21]]) == [1, 10, 20, 2, 21, 3]
      and gp.line_codes(["u1", "u2", "u1", "u3"], {"u1": LAB["d2x"][2].upper(), "u2": None, "u3": LAB["d2x"][0]},
                        LAB["d2x"]) == f"{canon.index(LAB['d2x'][2])}u{canon.index(LAB['d2x'][2])}{canon.index(LAB['d2x'][0])}")

# N2
TPL = "Classify each of the {k} numbered questions below into exactly one of these categories: {labels}.\n\n{items}\n\nReply with {k} lines."
ids = [f"u{i:03d}" for i in range(25)]
kin = {"format": "gl-1", "sampling": {"temperature": 0.7}, "k_batch": 10, "seeds": [1001], "labels": LAB,
       "template": TPL, "units": ids, "texts": [f"item {u}" for u in ids], "arms_order": [f"{d}_W{j}" for d in LAB for j in range(4)],
       "arms": {f"{d}_W{j}": [[0, 1, 2], [3]] if d == "d1x" else [[5, 6], [7, 8, 9]] for d in LAB for j in range(4)}}
spec = gp.requests(kin, sfp.r1_prompt)
req = spec["requests"]
check("N2 requests: arms in order, the dataset's labels in each prompt, keys",
      [x["arm"] for x in req][:3] == ["d1x_W0", "d1x_W0", "d1x_W1"] and len(req) == 16
      and all(", ".join(LAB[x["arm"].rsplit("_", 1)[0]]) in x["prompt"] for x in req)
      and len({x["key"] for x in req}) == 16 and req[0]["key"] == "d1x_W0|b000|1")

# N3
with tempfile.TemporaryDirectory() as tmp:
    ser = lambda o: json.dumps(o, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
    kin3 = {**kin, "arms_order": gb.GL_ARMS, "labels": {"agnews": fake[:2], "yahoo": fake[2:4], "spam": fake[3:5]},
            "arms": {a: [[0, 1], [2]] for a in gb.GL_ARMS}}
    sp3 = gp.requests(kin3, sfp.r1_prompt)
    sb, kb = gp.spec_bytes(sp3), ser(kin3)
    paths = {n: os.path.join(tmp, n) for n in ("s.json", "k.json", "r.json", "r2.json")}
    open(paths["s.json"], "wb").write(sb)
    open(paths["k.json"], "wb").write(kb)
    json.dump({"spec_sha256": h(sb), "kinput_sha256": h(kb)}, open(paths["r.json"], "w"))
    json.dump({"spec_sha256": "0" * 64, "kinput_sha256": h(kb)}, open(paths["r2.json"], "w"))
    src = os.path.join(KL, "gl_src.py")
    built = gb.build_labelling(paths["k.json"], paths["s.json"], paths["r.json"], src)
    bad_src = fails(lambda: gb.build_labelling(paths["k.json"], paths["s.json"], paths["r.json"], src, "0" * 64), gb.Fail)
    bad_spec = fails(lambda: gb.build_labelling(paths["k.json"], paths["s.json"], paths["r2.json"], src), gb.Fail)
    mb = gb.MAX_BYTES
    gb.MAX_BYTES = 1000
    too_big = fails(lambda: gb.build_labelling(paths["k.json"], paths["s.json"], paths["r.json"], src), gb.Fail)
    gb.MAX_BYTES = mb
    kp = os.path.join(tmp, "gl_vllm.py")
    open(kp, "w").write(built)
    os.environ["RLM_OUT"], os.environ["RLM_TMP"] = tmp, os.path.join(tmp, "t")
    k = load("gl_vllm", kp)
    check("N3 labelling build: exact rebuild; refusals (template, request list, size); constants",
          k.spec_bytes(k.load_spec()) == sb and bad_src and bad_spec and too_big and k.ARMS == gb.GL_ARMS
          and k.BUDGET_S == {"1": 3600} and "def r1_prompt" in built and gb.GL_METADATA["is_private"] == "true")

# N4
ok_bf = True
for _ in range(200):
    n = rng.randint(1, 9)
    vals = [(F(1, rng.randint(1, 5)), F(rng.randint(-4, 4), 4)) for _ in range(n)]
    T = sum(w * d for w, d in vals)
    cnt = sum(abs(sum(s * w * d for s, (w, d) in zip(sg, vals))) >= abs(T) for sg in itertools.product((1, -1), repeat=n))
    ok_bf &= abs(ga.signflip_p(vals) - cnt / 2 ** n) < 1e-12
T, vals = ga.statistic({"a": F(1), "b": F(0), "c": F(-1, 2)}, {"x": ["a", "b"], "y": ["c"]})
spec4 = {"requests": [{"key": "d1x_W0|b000|1", "arm": "d1x_W0", "units": ["u1", "u2"]},
                      {"key": "d1x_W1|b000|1", "arm": "d1x_W1", "units": ["u1", "u2"]},
                      {"key": "d1x_W2|b000|1", "arm": "d1x_W2", "units": ["u1", "u2"]},
                      {"key": "d1x_W3|b000|1", "arm": "d1x_W3", "units": ["u2", "u1"]}]}
rows4 = [json.dumps({"key": "d1x_W0|b000|1", "reply": f"1: {LAB['d1x'][1]}\n2: nonsense", "error": None, "finish_reason": "stop"}),
         json.dumps({"key": "d1x_W1|b000|1", "reply": None, "error": "boom"}),
         json.dumps({"key": "d1x_W2|b000|1", "reply": f"1: {LAB['d1x'][0]}", "error": None, "finish_reason": "length"})]
rec4 = {"windows": {"s1": {"dataset": "d1x", "line_units": ["u1", "u2", "u1"]}}}
c4, g4 = ga.parse_codes(rows4, spec4, {"labels": LAB}, rec4, sfa, st)
cn = sorted(l.lower() for l in LAB["d1x"])
check("N4 analysis functions: exact p = brute force; weights; decide; w levels; parse_codes gate and codes",
      ok_bf and T == F(1, 4) * 1 + F(1, 2) * F(-1, 2) and [w for w, _ in vals] == [F(1, 4), F(1, 4), F(1, 2)]
      and ga.decide(F(1, 10), 0.01, {"a": 0, "b": -1, "c": 1})[0] == "GO"
      and ga.decide(F(1, 10), 0.01, {"a": -1, "b": -1, "c": 1})[0] == "STOP"
      and ga.decide(F(-1, 10), 0.01, {"a": 1, "b": 1, "c": 1})[0] == "STOP"
      and ga.decide(F(1, 10), 0.05, {"a": 1, "b": 1, "c": 1})[0] == "STOP"
      and ga.w_levels([0, 0, 1, 2, 3, 4]) == {"0": 2, "1": 1, "2-3": 2, "4": 1}
      and g4["bad"] == 3 and g4["requests"] == 4 and not g4["pass"]
      and c4["W0"]["s1"] == f"{cn.index(LAB['d1x'][1].lower())}u{cn.index(LAB['d1x'][1].lower())}"
      and c4["W1"]["s1"] == "uuu" and c4["W2"]["s1"] == f"{cn.index(LAB['d1x'][0].lower())}u{cn.index(LAB['d1x'][0].lower())}")

# E1
rec = json.load(open(os.path.join(HERE, "gen_units.json")))
with contextlib.redirect_stdout(io.StringIO()):
    kin_r, spec_r, rec_r, labels, list_lines = gp.build_inputs(SHARDS)
ser = lambda o: json.dumps(o, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
real = gb.build_labelling(os.path.join(KL, "gl_kinput.json"), os.path.join(KL, "gl_spec.json"),
                          os.path.join(HERE, "gen_units.json"), os.path.join(KL, "gl_src.py"))
check("E1 inputs: task counts, label list in context (agnews, yahoo; not spam), sha256 as tools/gen_units.json; build",
      {d: [len(rec_r["tasks"][d]["comparison"]), len(rec_r["tasks"][d]["count_one"])] for d in gp.DATASETS}
      == {"agnews": [19, 12], "yahoo": [44, 5], "spam": [16, 12]}
      and rec_r["list_in_context"] == {"agnews": True, "yahoo": True, "spam": False}
      and rec_r["list_line_added_to_d1"] == ["spam"] and h(ser(kin_r)) == rec["kinput_sha256"]
      and h(gp.spec_bytes(spec_r)) == rec["spec_sha256"] and len(spec_r["requests"]) == 512
      and len(real.encode()) < gb.MAX_BYTES)

# E2
with contextlib.redirect_stdout(io.StringIO()):
    text = gb.build_runner(SHARDS, None)
with tempfile.TemporaryDirectory() as tmp:
    R = hgb.load_text(text, tmp, "gen_runner_t")
local = ",".join(sorted(glob.glob(SHARDS)))
with contextlib.redirect_stdout(io.StringIO()):
    tasks = {t["task_id"]: t for t in R.load_oolong_tasks(local, rec["comparison_order"] + rec["count_one_order"])}
import pyarrow.parquet as pq
lw = {}
for p in sorted(glob.glob(SHARDS)):
    for x in pq.read_table(p, columns=["id", "dataset", "context_len", "context_window_text", "context_window_text_with_labels",
                                        "question", "task", "answer_type", "answer"],
                           filters=[("id", "in", rec["comparison_order"] + rec["count_one_order"])]).to_pylist():
        lw[f"oolong_{x['id']}"] = x
gold_codes, plans, n_ok, n_date, instr_ok, planner_ok = {}, {}, 0, 0, True, True
for t, x in lw.items():
    labs = R.ha_window_labels(x["context_window_text"])
    canon = sorted(l.lower() for l in labs)
    s = h(x["context_window_text"].encode())
    gold_codes[s] = "".join(str(canon.index(lb.lower())) for _, _, _, lb in sra.parse_lines(x["context_window_text_with_labels"], True))
    ru = sra.scope_rule(x["question"], x["task"], x["answer_type"], canon)
    plan = {"operation": ru["kind"], "labels": list(ru["candidates"]),
            "users": sorted(ru["scope"][1]) if ru["scope"][0] == "users" else []}
    plans[t] = (plan, ru)
    ans, _ = R.ha_execute(x["context_window_text"], plan, gold_codes)
    if ru["scope"][0] in ("month", "range"):
        n_date += 1
    else:
        n_ok += R.oolong_synth_score(tasks[t]["datapoint"], "" if ans is None else f"Answer: {ans}") == 1.0
    ds = x["dataset"]
    has = list_lines.get(ds, gp.list_line(labels[ds])) in tasks[t]["root_prompt"]
    instr_ok &= has == (ds == "spam")
    pu = R.gen_planner_user(tasks[t]["root_prompt"], labs)
    planner_ok &= pu.count(gp.list_line(labels[ds])) == 1
prim_ok = all(sorted(rec["primary_comparison"][ds] + rec["date_scoped_comparison"][ds]) == rec["tasks"][ds]["comparison"]
              for ds in gp.DATASETS) and {ds: len(v) for ds, v in rec["primary_comparison"].items()} == \
    {"agnews": 19, "yahoo": 44, "spam": 6} and all(
    (plans[f"oolong_{i}"][1]["scope"][0] in ("all", "users")) == (i in rec["primary_comparison"][ds])
    for ds in gp.DATASETS for i in rec["tasks"][ds]["comparison"])
check("E2 runner: phases; list line in d1's instruction for spam only; once in every planner message; executor with "
      "the correct plan and gold codes gives the gold answer in every task scoped to all lines or users",
      [len(p["only"]) for p in R.PHASES] == [432, 79, 79] and [p["out"] for p in R.PHASES] == ["gen_ha", "gen_d1_s1", "gen_d1_s2"]
      and R.LH_D1_ARMS == ["lib", "HA"] and R.KAGGLE_BUDGET_S == 41400 and instr_ok and planner_ok
      and n_ok + n_date == 108 and n_date == 16 and prim_ok and 'gen_planner_user(task["root_prompt"], labels)' in text
      and len(text.encode()) < gb.MAX_BYTES)

# N5 (deviation 2026-12-10): made-up labels with capitals, "&", "/" and several words
FL = ["Alpha & Beta", "Gamma/Delta", "Epsilon Zeta Eta", "THETA"]
fcn = sorted(l.lower() for l in FL)
rep5 = "1: ALPHA & BETA\n2: gamma/delta\n3: Epsilon Zeta Eta\n4: Theta"
spec5 = {"requests": [{"key": f"dmx_W{j}|b000|1", "arm": f"dmx_W{j}", "units": ["u1", "u2", "u3", "u4"]} for j in range(4)]}
rows5 = [json.dumps({"key": f"dmx_W{j}|b000|1", "reply": rep5, "error": None, "finish_reason": "stop"}) for j in range(4)]
rec5 = {"windows": {"s5": {"dataset": "dmx", "line_units": ["u4", "u3", "u2", "u1", "u1"]}}}
c5, g5 = ga.parse_codes(rows5, spec5, {"labels": {"dmx": FL}}, rec5, sfa, st)
want5 = "".join(str(fcn.index(FL[i].lower())) for i in (3, 2, 1, 0, 0))
unfixed = sfa.parse_r1(rep5, 4, FL, st.parse_label)  # the registered call before the deviation
text5 = "\n".join(f"Date: Jan 0{1 + i % 3}, 2020 || User: {100 + i % 2} || Instance: x{i}" for i in range(7))
sha5 = h(text5.encode())
R.HA_WINDOW_LABELS[sha5] = FL
codes5 = {sha5: "".join(str(fcn.index(FL[i].lower())) for i in (2, 2, 2, 3, 0, 1, 0))}
st1, pl1 = R.ha_parse_plan('{"operation": "argmax", "labels": ["epsilon zeta eta", "THETA", "Alpha & Beta"], "users": []}', FL)
st2, pl2 = R.ha_parse_plan('{"operation": "compare_two", "labels": ["gamma/delta", "ALPHA & BETA"], "users": ["101"]}', FL)
st3, _ = R.ha_parse_plan('{"operation": "count_one", "labels": ["Alpha and Beta"]}', FL)
a1, f1 = R.ha_execute(text5, pl1, codes5)
a2, f2 = R.ha_execute(text5, pl2, codes5)
sc1 = R.oolong_synth_score({"answer": "['Epsilon Zeta Eta']", "answer_type": "ANSWER_TYPE.LABEL"}, f"Answer: {a1}")
check("N5 mixed-case labels with '&', '/' and several words: parse_codes gives every code (the unfixed call gives none); "
      "planner plan -> codes -> executor -> score, case-insensitive",
      c5["W0"]["s5"] == want5 and all(c5[W]["s5"] == want5 for W in ("W1", "W2", "W3")) and g5["bad"] == 0
      and unfixed == [None] * 4
      and st1 == "ok" and pl1["labels"] == ["epsilon zeta eta", "theta", "alpha & beta"] and a1 == "epsilon zeta eta"
      and f1["ha_in_scope_lines"] == 7 and sc1 == 1.0
      and st2 == "ok" and f2["ha_in_scope_lines"] == 3 and a2 == "more common than" and st3 == "invalid")

# E3
tmp = tempfile.mkdtemp(prefix="test-gen-e3-")
try:
    s1, s2 = os.path.join(tmp, "s1"), os.path.join(tmp, "s2")
    os.makedirs(os.path.join(s1, "labelcheck"))
    json.dump([{"stage": f"{a.lower()}_requests:q", "secs": 30.0, "ok": True} for a in gb.GL_ARMS],
              open(os.path.join(s1, "timings.json"), "w"))
    with open(os.path.join(s1, "labelcheck", "replies.jsonl"), "w") as f:
        for x in spec_r["requests"]:
            f.write(json.dumps({"key": x["key"], "reply": "x", "error": None, "completion_tokens": 20,
                                "finish_reason": "stop"}) + "\n")
    cp = os.path.join(tmp, "codes.json")
    json.dump({**{W: gold_codes for W in ga.WAYS}, "gate": {"pass": True, "bad": 0}}, open(cp, "w"))
    for out, rows in (("gen_ha", [(t, s) for t in [f"oolong_{i}" for i in rec["comparison_order"] + rec["count_one_order"]]
                                  for s in (1, 2, 3, 4)]),
                      ("gen_d1_s1", [(f"oolong_{i}", 1) for i in rec["comparison_order"]]),
                      ("gen_d1_s2", [(f"oolong_{i}", 2) for i in rec["comparison_order"]])):
        os.makedirs(os.path.join(s2, out))
        with open(os.path.join(s2, out, "results.jsonl"), "w") as f:
            for t, s in rows:
                if out == "gen_ha":
                    plan, ru = plans[t]
                    canon = sorted(l.lower() for l in R.ha_window_labels(tasks[t]["prompt"]))
                    ans, _ = R.ha_execute(tasks[t]["prompt"], plan, gold_codes)
                    row = {"task_id": t, "seed": s, "arm": "HA", "depth": 1, "status": "ok", "ha_label_ok": 1,
                           "plan_status": "ok", "plan_operation": plan["operation"],
                           "plan_label_codes": [canon.index(l) for l in plan["labels"]], "plan_users": plan["users"],
                           "score": R.oolong_synth_score(tasks[t]["datapoint"], "" if ans is None else f"Answer: {ans}"),
                           "wall_secs": 1.0, "planner_prompt_tokens": 300, "planner_completion_tokens": 30}
                else:
                    row = {"task_id": t, "seed": s, "arm": "lib", "depth": 1, "status": "ok", "score": 0.0, "wall_secs": 80.0}
                f.write(json.dumps(row) + "\n")
    op = os.path.join(tmp, "out.json")
    with contextlib.redirect_stdout(io.StringIO()):
        rc = ga.main(["analyse", "--codes", cp, "--s2", s2, "--s1", s1, "--shards", SHARDS, "--out", op])
    o = json.load(open(op)) if rc == 0 else {}
    txt = open(op).read().lower() if rc == 0 else ""
    names = {l.lower() for v in labels.values() for l in v} - set(gp.DATASETS)  # a label may equal a dataset name
    check("E3 analysis on a synthetic session: end to end, W0 self-check, GO on the 69 primary tasks (19 / 44 / 6); "
          "secondary on 79; the 10 date-scoped tasks described; no label name",
          rc == 0 and o["result"] == "GO" and o["data"]["comparison_complete"] == 79
          and o["data"]["primary_complete"] == {"agnews": 19, "yahoo": 44, "spam": 6}
          and o["primary"]["T_points"] == 100.0 and o["secondary_intention_to_treat"]["tasks"]["spam"] == 16
          and o["date_scoped_descriptive"]["tasks"] == 10 and o["date_scoped_descriptive"]["d1_fc_pct"] == 0.0
          and o["descriptive"]["labels"]["accuracy_pct"] == {W: 100.0 for W in ga.WAYS}
          and not any(re.search(r"\b" + re.escape(n) + r"\b", txt) for n in names))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"{sum(ok for _, ok in results)}/{len(results)} PASS")
sys.exit(0 if all(ok for _, ok in results) else 1)
