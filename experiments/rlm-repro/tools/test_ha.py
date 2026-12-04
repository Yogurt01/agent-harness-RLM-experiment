"""Tests of "Planner + harness executor" (registered 2026-12-04): tools/ha_build.py, the built runner (planner call, plan parser,
executor), tools/ha_analysis.py and tools/ha_cost.py. Synthetic text in the unit tests; the checks on the real windows and
the mock dry runs read the local 16K shard and the replay replies and print counts only.

B1  the runner is built on the lh-a runner of version 29, compiles, is below 1 MiB, builds twice byte-identical and has the
    sha256 pinned in tools/ha_build.EXPECTED; HA_CODES
    = tools/hl_build.codes() (arm HL's labels); the planner prompt names no label of the task's label set and no question,
    and its sha256 in the runner equals the builder's.
B2  session ha-a: 144 run ids = <id>_d1_L20000_s<seed>_HA for the 36 tasks with a counting rule (h40 without the 4
    label_independent tasks, recomputed with scope_rule) x seeds 1-4; arms ["HA"]; output ha/; cap = tools/ha_cost.py's
    cap, below 12 h.
U1  ha_parse_plan: valid JSON -> ok (labels lower-case, users as digit strings, sorted); JSON inside text or a code fence
    -> ok; a missing "users" -> ok with users [] (decision 2); broken JSON, no JSON, a missing "operation" or "labels" ->
    unparsable; unknown operation, a label outside the set, a repeated
    label, a wrong number of labels, a user without digits -> invalid; operation "other" -> other.
U2  ha_execute on a synthetic window: compare_two (more / less / same), argmax and argmin (tie -> None), count_one, the
    users filter, "u" counted for no label; refused (None, ha_label_ok 0) for an unknown window or a line-count mismatch.
U3  the 36 real tasks, the correct plan (scope_rule): the executor gives answer_of on the gold labels (= the gold answer)
    for every task and the harness-only answer (tools/hl_prepare.py) for every task with arm HL's codes.
U4  the same, scored by the runner's scorer on "Answer: <answer>": fully correct 18 of 24 comparison and 1 of 12 count_one
    (the harness-only reference).
M1  mock dry run (tools/ha_mock_openai.py; one worker) of 6 runs: a correct plan (two seeds), a correct plan inside a
    code fence with text, broken JSON, a label outside the set, operation "other": every row status ok, ha_label_ok 1, the
    expected plan status; the correct plans give the harness-only answer and its score; the others answer "" and score 0;
    exactly one request per run, 2 messages, system = the planner prompt, user = the task's root prompt (no context), the
    run's seed and the root's sampling settings; one "planner check" line per run in worker.log, none in a request.
M2  the same runner with one window's codes removed (test only): row status infra_error, ha_label_ok 0.
A1  ha_analysis: decide; infra; correct_plan / plan_parts.
C1  tools/ha_cost.py: 144 runs; point < upper < cap < 12 h; cap = ha_build.CAP_S.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_ha.py
"""
import glob, hashlib, importlib.machinery, importlib.util, json, os, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
SHARD = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "validation-00003-of-00009.parquet")
SHARDS = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")
REPLIES = os.path.join(HERE, "..", "outputs", "labelcheck", "fc", "labelcheck", "replies.jsonl")
results = []


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def check(name, cond):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name)


sha = lambda s: hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()
hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
hlb = load("hl_build", os.path.join(HERE, "hl_build.py"))
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
hp = load("hl_prepare", os.path.join(HERE, "hl_prepare.py"))
han = load("ha_analysis", os.path.join(HERE, "ha_analysis.py"))
hcost = load("ha_cost", os.path.join(HERE, "ha_cost.py")).estimate(set(hab.HA_TASKS))
base = load("runner_base", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
labels = sorted(l.lower() for l in base.oracle_label_set(SHARD, "trec_coarse"))
text = hab.build_text("ha-a")
tmpd = tempfile.mkdtemp()
rp = os.path.join(tmpd, "runner_ha.py")
open(rp, "w").write(text)
m = load("runner_ha", rp)

import pyarrow.parquet as pq
h40 = sorted(int(t) for t in m.TASK_SETS["h40"]) if not isinstance(next(iter(m.TASK_SETS["h40"])), str) else \
    sorted(int(str(t).split("_")[-1]) for t in m.TASK_SETS["h40"])
rows = {x["id"]: x for x in pq.read_table(SHARD, columns=["id", "context_window_text", "context_window_text_with_labels",
                                                          "question", "task", "answer_type", "answer"],
                                          filters=[("id", "in", h40)]).to_pylist()}
rules = {i: sra.scope_rule(x["question"], x["task"], x["answer_type"], labels) for i, x in rows.items()}

# B1
qs = {x["question"] for x in rows.values()}
check("B1 runner: built on the lh-a runner, compiles, < 1 MiB, byte-identical twice, sha256 = ha_build.EXPECTED; HA_CODES "
      "= hl_build.codes(); planner prompt names no label and no question; prompt sha256 in the runner = builder's",
      len(text.encode()) < 2 ** 20 and hab.EXPECTED.get("ha-a") == sha(text) and hab.build_text("ha-a") == text and m.HA_CODES == hlb.codes()
      and sra.find_labels(hab.HA_PLANNER_PROMPT, labels) == [] and not any(q in hab.HA_PLANNER_PROMPT for q in qs)
      and m.HA_PLANNER_SHA256 == sha(hab.HA_PLANNER_PROMPT) and m.HA_PLANNER_PROMPT == hab.HA_PLANNER_PROMPT)

# B2
t36 = sorted(i for i in h40 if rules[i]["kind"] != "label_independent")
ph = m.PHASES
only = ph[0]["only"]
check("B2 session ha-a: 144 run ids = 36 counting-rule tasks x seeds 1-4 with suffix _HA; arms ['HA']; output ha/; cap = "
      "ha_cost cap < 12 h",
      len(h40) == 40 and t36 == sorted(hab.HA_TASKS) and len(t36) == 36 and len(ph) == 1 and ph[0]["out"] == "ha"
      and only == [f"oolong_{t}_d1_L20000_s{s}_HA" for t in t36 for s in (1, 2, 3, 4)] and len(set(only)) == 144
      and m.LH_D1_ARMS == ["HA"] and m.HA_SESSION == "ha-a" and m.KAGGLE_BUDGET_S == hab.CAP_S == hcost["cap_s"] < 12 * 3600)

# U1
L3 = ["Alpha", "beta", "Gamma Ray"]
P = m.ha_parse_plan
ok = P('{"operation": "compare_two", "labels": ["ALPHA", "gamma ray"], "users": [12, "7"]}', L3) == \
    ("ok", {"operation": "compare_two", "labels": ["alpha", "gamma ray"], "users": ["12", "7"]})
ok = ok and P('Plan:\n```json\n{"operation": "argmax", "labels": ["beta", "alpha", "gamma ray"], "users": []}\n```', L3)[0] == "ok"
ok = ok and P('{"operation": "count_one", "labels": ["beta"], "users": []} done', L3)[0] == "ok"
ok = ok and P('{"operation": "count_one", "labels": ["Beta"]}', L3) == \
    ("ok", {"operation": "count_one", "labels": ["beta"], "users": []})  # missing "users" = all lines (decision 2)
ok = ok and P('{"operation": "compare_two", "labels": ["beta", "alpha"]}', L3)[1]["users"] == []
ok = ok and all(P(s, L3)[0] == "unparsable" for s in ('{"operation": "count_one", "labels": ["beta"], "users": [}', "no json",
                                                      '{"labels": ["beta"], "users": []}', '{"operation": "count_one", "users": []}',
                                                      '{"operation": "count_one"}', "", None))
ok = ok and all(P(s, L3)[0] == "invalid" for s in (
    '{"operation": "sum", "labels": ["beta"], "users": []}', '{"operation": "count_one", "labels": ["delta"], "users": []}',
    '{"operation": "compare_two", "labels": ["beta", "beta"], "users": []}',
    '{"operation": "compare_two", "labels": ["beta"], "users": []}', '{"operation": "argmin", "labels": ["beta"], "users": []}',
    '{"operation": "count_one", "labels": ["beta"], "users": ["abc"]}', '{"operation": "count_one", "labels": "beta", "users": []}'))
ok = ok and P('{"operation": "other", "labels": [], "users": []}', L3) == ("other", None)
check("U1 ha_parse_plan: ok (also in text / code fence); missing 'users' -> ok with users [] (decision 2); unparsable "
      "(broken, none, missing 'operation' or 'labels', empty); invalid (operation, label outside the set, repeated, count, "
      "user, type); other", ok)

# U2 synthetic window
hdr = "Synthetic header with 3 categories: 'Alpha', 'beta', 'Gamma Ray'."
data = [f"Date: Jan 0{i}, 2020 || User: {u} || Instance: synthetic item {i}" for i, u in zip(range(1, 8), "1121222")]
syn = "\n".join([hdr, ""] + data + ["", "Synthetic trailer."])
cb = {sha(syn): "0012u12"}  # sorted labels: alpha 0, beta 1, gamma ray 2 -> alpha 2, beta 2, gamma ray 2, unknown 1
E = lambda op, labs, users=(), c=cb: m.ha_execute(syn, {"operation": op, "labels": list(labs), "users": list(users)}, c)[0]
ok = E("compare_two", ["alpha", "beta"]) == "same frequency as" and E("compare_two", ["alpha", "beta"], ["1"]) == "more common than"
ok = ok and E("compare_two", ["gamma ray", "alpha"], ["2"]) == "more common than" and E("compare_two", ["alpha", "beta"], ["2"]) == "less common than"
ok = ok and E("argmax", ["alpha", "beta", "gamma ray"]) is None and E("argmax", ["alpha", "gamma ray"], ["1"]) == "alpha"
ok = ok and E("argmin", ["alpha", "gamma ray"], ["1"]) == "gamma ray" and E("count_one", ["beta"]) == "2" and E("count_one", ["beta"], ["1"]) == "0"
ok = ok and m.ha_execute(syn, {"operation": "count_one", "labels": ["beta"], "users": []}, {})[1] == {"ha_label_ok": 0}
ok = ok and m.ha_execute(syn, {"operation": "count_one", "labels": ["beta"], "users": []}, {sha(syn): "0012u1"})[1] == {"ha_label_ok": 0}
check("U2 ha_execute synthetic: compare_two more / less / same, argmax / argmin (tie -> None), count_one, users filter, "
      "'u' counted for no label; refused for an unknown window or a line-count mismatch", ok)

# U3, U4 real tasks
Pp = hp.prepare(SHARDS, REPLIES)
h_ans = {int(t.split("_")[1]): v for t, v in Pp["_answers"].items()}
rows_s = {f"oolong_{i}": x for i, x in rows.items()}
eq_h, eq_g, n = han.executor_checks(m, rows_s, [f"oolong_{i}" for i in t36], labels, sra,
                                    {f"oolong_{i}": v for i, v in h_ans.items()}, m.HA_CODES)
check("U3 the 36 real tasks, correct plan: executor = answer_of on the gold labels (= gold) in 36 of 36; = the harness-only "
      "answer with HL codes in 36 of 36", (eq_h, eq_g, n) == (36, 36, 36))
fcn = {"comparison": [0, 0], "count_one": [0, 0]}
for i in t36:
    x, ru = rows[i], rules[i]
    plan = {"operation": ru["kind"], "labels": list(ru["candidates"]), "users": sorted(ru["scope"][1]) if ru["scope"][0] == "users" else []}
    ans, _ = m.ha_execute(x["context_window_text"], plan)
    g = "count_one" if ru["kind"] == "count_one" else "comparison"
    fcn[g][0] += m.oolong_synth_score({"answer": str(x["answer"]), "answer_type": x["answer_type"]},
                                      "" if ans is None else f"Answer: {ans}") == 1.0
    fcn[g][1] += 1
check("U4 scored by the runner's scorer on 'Answer: <answer>': 18 of 24 comparison, 1 of 12 count_one (harness-only)",
      fcn == {"comparison": [18, 24], "count_one": [1, 12]})


# M1, M2 mock dry runs
def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def run_worker(runner_path, mod, out, only_ids, replies):
    os.makedirs(out, exist_ok=True)
    port, log, rf = free_port(), os.path.join(out, "mock_requests.jsonl"), os.path.join(out, "replies.json")
    json.dump(replies, open(rf, "w"))
    srv = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "ha_mock_openai.py"), str(port)],
                           env={**os.environ, "MOCK_LOG": log, "MOCK_REPLIES": rf})
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        mod.OUT = __import__("pathlib").Path(out)
        cmd = mod.worker_cmd(mod.PHASES[0], sys.executable, runner_path, f"http://127.0.0.1:{port}/v1", mod.MODELS[0][1],
                             time.time() + 10 ** 6)
        cmd = [cmd[0], "-I"] + cmd[1:] + ["--only-run-ids", ",".join(only_ids), "--oolong-parquet", SHARD, "--resume-glob", ""]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        open(os.path.join(out, "worker_stderr.txt"), "w").write(proc.stderr[-4000:])
    finally:
        srv.terminate()
        srv.wait(10)
    res = os.path.join(out, "ha", "results.jsonl")
    rws = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
    reqs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    wl = os.path.join(out, "ha", "worker.log")
    return proc.returncode, rws, reqs, open(wl).read() if os.path.exists(wl) else ""


def plan_json(i, fence=False):
    ru = rules[i]
    s = json.dumps({"operation": ru["kind"], "labels": list(ru["candidates"]),
                    "users": sorted(ru["scope"][1]) if ru["scope"][0] == "users" else []})
    return f"Here is the plan.\n```json\n{s}\n```\nDone." if fence else s


root_prompt = lambda i: f"{m.question_instruction('trec_coarse')}\n\nQuestion: {rows[i]['question']}"
by_kind = {}
for i in t36:
    by_kind.setdefault((rules[i]["kind"], rules[i]["scope"][0]), []).append(i)
A = by_kind[("compare_two", "users")][0]
B = by_kind[("argmax", "users")][0]
C, D, F = by_kind[("count_one", "all")][0], by_kind[("compare_two", "all")][0], by_kind[("count_one", "all")][1]
other_lab = next(l for l in labels if l not in rules[D]["candidates"])
replies = {sha(root_prompt(A)): plan_json(A), sha(root_prompt(B)): plan_json(B, fence=True),
           sha(root_prompt(C)): '{"operation": "count_one", "labels": [', sha(root_prompt(D)): json.dumps(
               {"operation": "compare_two", "labels": [rules[D]["candidates"][0], "not a label"], "users": []}),
           sha(root_prompt(F)): '{"operation": "other", "labels": [], "users": []}'}
ids = [f"oolong_{A}_d1_L20000_s1_HA", f"oolong_{A}_d1_L20000_s2_HA", f"oolong_{B}_d1_L20000_s1_HA",
       f"oolong_{C}_d1_L20000_s1_HA", f"oolong_{D}_d1_L20000_s1_HA", f"oolong_{F}_d1_L20000_s3_HA"]
want_st = ["ok", "ok", "ok", "unparsable", "invalid", "other"]
code, rws, reqs, wlog = run_worker(rp, m, os.path.join(tmpd, "m1"), ids, replies)
by = {r["run_id"]: r for r in rws}
ok = code == 0 and len(rws) == 6 and sorted(r["run_id"] for r in rws) == sorted(ids) and \
    all(by[i]["status"] == "ok" and by[i]["ha_label_ok"] == 1 and by[i]["arm"] == "HA" and by[i]["plan_status"] == s
        for i, s in zip(ids, want_st))
for i, s in zip(ids[:3], want_st[:3]):
    t = int(i.split("_")[1])
    h = h_ans[t]
    x = rows[t]
    exp_resp = "" if h is None else f"Answer: {h}"
    ok = ok and by[i]["response"] == exp_resp and by[i]["score"] == m.oolong_synth_score(
        {"answer": str(x["answer"]), "answer_type": x["answer_type"]}, exp_resp)
ok = ok and all(by[i]["response"] == "" and by[i]["score"] == 0.0 and by[i]["ha_answer_status"] == "no_plan" for i in ids[3:])
check("M1 mock rows: 6 rows ok, ha_label_ok 1, plan status ok / ok / ok (fence) / unparsable / invalid / other; correct plans "
      "give the harness-only answer and its score; the others answer '' and score 0", ok)
seeds = [int(i.split("_s")[1].split("_")[0]) for i in ids]
ok = len(reqs) == 6 and all(q["messages"] == 2 and q["system_sha"] == sha(hab.HA_PLANNER_PROMPT)[:16]
                            and q["system_chars"] == len(hab.HA_PLANNER_PROMPT) and q["temperature"] == 0.7 and q["top_p"] == 0.8
                            and q["top_k"] == 20 and q["enable_thinking"] is False and q["user_chars"] < 1500 for q in reqs)
ok = ok and sorted(q["seed"] for q in reqs) == sorted(seeds) and len({q["max_tokens"] for q in reqs}) == 1
ok = ok and sorted(q["user_chars"] for q in reqs) == sorted(len(root_prompt(int(i.split("_")[1]))) for i in ids)
ok = ok and wlog.count("planner check: status=ok") == 6 and "planner check" not in json.dumps(reqs)
check("M1 mock requests: one per run, 2 messages, system = planner prompt, user = the root prompt (no context), the run's "
      "seed, temperature 0.7, top_p 0.8, top_k 20, thinking off, one max_tokens; 6 'planner check' lines", ok)
w = sha(rows[A]["context_window_text"])
bad = text.replace(json.dumps(w) + ": ", json.dumps("0" * 64) + ": ", 1)
p2 = os.path.join(tmpd, "runner_ha2.py")
open(p2, "w").write(bad)
m2 = load("runner_ha2", p2)
code2, rws2, _, wlog2 = run_worker(p2, m2, os.path.join(tmpd, "m2"), ids[:1], replies)
r2 = rws2[0] if rws2 else {}
check("M2 one window's codes removed: row status infra_error, ha_label_ok 0; log label_ok=0",
      bad != text and code2 == 0 and r2.get("status") == "infra_error" and r2.get("ha_label_ok") == 0 and "label_ok=0" in wlog2)

# A1
check("A1 decide: not rejected -> STOP; rejected with HA below -> STOP; rejected with HA above -> GO",
      han.decide({"effect_fc_points": 5}, False)[0] == "STOP" and han.decide({"effect_fc_points": -5}, True)[0] == "STOP"
      and han.decide({"effect_fc_points": 5}, True)[0] == "GO")
check("A1 infra: all rows ok and labelled -> valid; one not ok or not labelled -> invalid; none -> invalid",
      han.infra([{"status": "ok", "ha_label_ok": 1}] * 3)[0] and not han.infra([{"status": "ok", "ha_label_ok": 0}])[0]
      and not han.infra([{"status": "APITimeoutError", "ha_label_ok": 1}])[0] and not han.infra([])[0])
want = {"operation": "argmax", "label_codes": [2, 0], "users": ["5"]}
check("A1 plan_parts: argmax labels as a set, compare_two in order; users; no plan -> all False",
      han.plan_parts({"plan_status": "ok", "plan_operation": "argmax", "plan_label_codes": [0, 2], "plan_users": ["5"]}, want) == (True, True, True)
      and han.plan_parts({"plan_status": "ok", "plan_operation": "compare_two", "plan_label_codes": [0, 2], "plan_users": []},
                         {"operation": "compare_two", "label_codes": [2, 0], "users": []}) == (True, False, True)
      and han.plan_parts({"plan_status": "invalid"}, want) == (False, False, False)
      and han.correct_plan({"kind": "count_one", "candidates": [labels[1]], "scope": ("all",)}, labels)
      == {"operation": "count_one", "label_codes": [1], "users": []})

# C1
check("C1 cost: 144 runs; point < upper < cap < 12 h; cap = ha_build.CAP_S",
      hcost["runs"] == 144 and hcost["point_s"] < hcost["upper_s"] < hcost["cap_s"] < 12 * 3600 and hcost["cap_s"] == hab.CAP_S)

import shutil
shutil.rmtree(tmpd)
bad_n = [nm for nm, ok in results if not ok]
print(f"{len(results) - len(bad_n)} of {len(results)} PASS")
sys.exit(1 if bad_n else 0)
