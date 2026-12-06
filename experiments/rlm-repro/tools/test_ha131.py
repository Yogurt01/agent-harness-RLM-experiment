"""Tests of "Planner + harness executor: replication at 131K" (registered 2026-12-07): tools/ha131_build.py, the built runner,
tools/ha131_analysis.py and tools/ha131_cost.py. Reads the local shards and the replay replies; prints counts only (no
label name, question, plan, reply or answer).

B1  the runner is the registered ha-a runner (version 32) with only the edits K1 (HA_CODES line -> HA_SET_CODES + HA_CODES =
    set 0), K2 (the session block of edit A5) and K3 (20-set executor lines in ha_run_one); planner prompt, parser,
    executor and scorer identical; compiles; below 1 MiB; builds twice byte-identical; sha256 = ha131_build.EXPECTED.
B2  session ha131-a: run ids <id>_d1_L20000_s<seed>_HA for the 39 h131k tasks with a counting rule (recomputed with
    scope_rule) x seeds 1-4 = 156; arms ["HA"]; output ha131/; task set h131k; cap = tools/ha131_cost.py's cap < 12 h.
B3  usage history: B-all used replies 0-7 (max 8 in-scope lines of one unit); index 8 = W0 seed 1003 marked as the
    draft's proposal; 20 sets.
U1  HA_SET_CODES: 20 sets x 2 windows x 3,182 characters from "012345u", keyed by the windows' sha256 (REPLY_ORDER);
    every line of a repeated unit has its unit's code in every set; HA_CODES = set 0; header rule 6 labels.
T1  20-set task score on synthetic data: ha_task_means / d1_task_means / compare_means (means, effect, up / down / tied,
    exact p on the 1/80 grid, checked by hand: diffs 40, 0, 1 / 80 -> p 0.5; a binary-only case equals stepa_analysis.compare).
S1  tools/ha131_analysis.py --self-check-only passes (d1 totals; codes; executor on gold 39 / 37 / 2; K131 W0 s1001 = P0
    19 / 25; S1 20-set table: W0 = 72 x 5, total 1,396).
S2  full analysis on 156 synthetic HA rows (correct plans; set scores from the built runner): exit 0, a DECISION line,
    the rows' set scores re-executed in 156 of 156 runs, harness-only agreement in every (run, set).
M1  mock dry run (tools/ha_mock_openai.py; one worker; local 131K shard) of 5 runs: correct plans (compare_two with users,
    count_one without "users", argmax), broken JSON, operation "other": rows ok, ha_label_ok 1, ha_sets_label_ok 1, the
    expected plan status; ha_set_scores = the executor on each of the 20 sets (compared, not printed); ha_set_status; the
    others 20 zeros and "n" x 20; one request per run with the planner prompt, the root prompt and the run's seed.
M2  the same runner with one window removed from set 5 only (test only): row status infra_error, ha_label_ok 0.
C1  tools/ha131_cost.py: 156 runs; point < upper < cap < 12 h; cap = ha131_build.CAP_S.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_ha131.py
"""
import difflib, hashlib, importlib.machinery, importlib.util, json, os, shutil, socket, subprocess, sys, tempfile, time
from collections import defaultdict
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data")
SHARDS = os.path.join(DATA, "*.parquet")
SHARD131 = os.path.join(DATA, "validation-00007-of-00009.parquet")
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
hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
han = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
cost = load("ha131_cost", os.path.join(HERE, "ha131_cost.py")).estimate(4 * len(hb.HA131_TASKS))
text = hb.build_text("ha131-a", SHARDS)
base = hab.build_text("ha-a")
tmpd = tempfile.mkdtemp()
rp = os.path.join(tmpd, "runner_ha131.py")
open(rp, "w").write(text)
m = load("runner_ha131", rp)

# B1
dl = [l for l in difflib.unified_diff(base.split("\n"), text.split("\n"), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
i, j = base.find(hb.K2_START), base.find(hb.K2_END)
allowed_old = set(base[i:j].split("\n")) | set((hb.K3_A_OLD + hb.K3_B_OLD).split("\n")) | {l for l in base.split("\n") if hb.K3_C_OLD in l}
old = [l[1:] for l in dl if l.startswith("-")]
ok = all(l.startswith("HA_CODES = ") or l in allowed_old for l in old)
ok = ok and sum(l.startswith("-HA_CODES = ") for l in dl) == 1 and sum(l.startswith("+HA_SET_CODES = ") for l in dl) == 1
ok = ok and m.HA_PLANNER_PROMPT == hab.HA_PLANNER_PROMPT and m.HA_PLANNER_SHA256 == sha(hab.HA_PLANNER_PROMPT)
for fn in ("ha_label_set", "ha_lines", "ha_parse_plan", "ha_answer", "ha_execute", "oolong_synth_score"):
    import inspect
    src_b = base[base.find(f"def {fn}("):]
    src_t = text[text.find(f"def {fn}("):]
    ok = ok and src_b[:src_b.find("\ndef ", 5)] == src_t[:src_t.find("\ndef ", 5)]
ok = ok and len(text.encode()) < 2 ** 20 and hb.build_text("ha131-a", SHARDS) == text
ok = ok and (not hb.EXPECTED or hb.EXPECTED.get("ha131-a") == sha(text))
check("B1 runner = ha-a runner with only K1, K2, K3; planner prompt, parser, executor and scorer identical; < 1 MiB; "
      "identical builds; EXPECTED matches once pinned", ok)

# B2
B, L, K, rows = hb.k131(SHARDS)
kinds = hb.task_kinds(rows, L, B["sra"])
t39 = hb.counting_tasks(kinds)
ph = m.PHASES[0]
check("B2 session ha131-a: 156 run ids (39 counting-rule h131k tasks x seeds 1-4, suffix _HA); arms ['HA']; output ha131/; "
      "task set h131k; cap = ha131_cost cap < 12 h",
      t39 == sorted(hb.HA131_TASKS) and len(t39) == 39 and m.HA_SESSION == "ha131-a" and len(m.PHASES) == 1
      and ph["out"] == "ha131" and ph["task_set"] == "h131k"
      and ph["only"] == [f"oolong_{t}_d1_L20000_s{s}_HA" for t in t39 for s in (1, 2, 3, 4)] and len(set(ph["only"])) == 156
      and m.LH_D1_ARMS == ["HA"] and m.KAGGLE_BUDGET_S == hb.CAP_S == cost["cap_s"] < 12 * 3600)

# B3
hist, m_max = hb.usage_history(rows, L, B["sra"], B["prep"], ads)
keys = list(hist)
check("B3 usage history: replies 0-7 used as line labels (max 8 lines of a unit); index 8 = W0 s1003 = the draft's proposal",
      m_max == 8 and len(hist) == 20 and keys == [(f"W{w}", s) for w, s in ads.REPLY_ORDER]
      and all(len(hist[k]) > 1 for k in keys[:8]) and keys[8] == ("W0", 1003)
      and any("proposed" in u for u in hist[keys[8]]) and all(len(hist[k]) == 1 for k in keys[9:]))

# U1
win = hb.k131_windows(rows)
ok = len(m.HA_SET_CODES) == 20 and m.HA_CODES == m.HA_SET_CODES[0]
for codes in m.HA_SET_CODES:
    ok = ok and sorted(codes) == sorted(sha(t) for t in win.values()) and all(len(c) == 3182 and set(c) <= set("012345u") for c in codes.values())
    for w, t in win.items():
        by_unit = defaultdict(set)
        for u, ch in zip(K["lines"][w], codes[sha(t)]):
            by_unit[u].add(ch)
        ok = ok and all(len(v) == 1 for v in by_unit.values())
ok = ok and all(len(m.ha_lines(t)) == 3182 and len(m.ha_label_set(t) or []) == 6 for t in win.values())
ok = ok and len({json.dumps(c, sort_keys=True) for c in m.HA_SET_CODES}) == 20
check("U1 HA_SET_CODES: 20 distinct sets x 2 windows x 3,182 from '012345u', keyed by the windows' sha256; repeated units share a "
      "code in every set; HA_CODES = set 0; header rule 6 labels", ok)

# T1
ss = {("a", s): [1.0] * 20 for s in han.SEEDS}
ss.update({("b", s): [1.0] * 10 + [0.0] * 10 for s in han.SEEDS})
ss.update({("c", s): [0.0] * 20 for s in han.SEEDS})
ss[("c", "3")] = [0.0] * 7 + [1.0] + [0.0] * 12
d1 = {("a", "1"): 1.0, ("a", "2"): 1.0, ("a", "3"): 0.0, ("a", "4"): 0.0, ("b", "1"): 0.0, ("b", "2"): 1.0, ("b", "3"): 1.0,
      ("b", "4"): 0.0, ("c", "1"): 0.0, ("c", "2"): 0.0, ("c", "3"): 0.0, ("c", "4"): 0.0}
d1 = {k: {"score": v} for k, v in d1.items()}
hm, dm = han.ha_task_means(ss, ["a", "b", "c"]), han.d1_task_means(d1, ["a", "b", "c"])
r = han.compare_means(hm, dm, ["a", "b", "c"], sa)
ok = hm == {"a": 1, "b": Fraction(1, 2), "c": Fraction(1, 80)} and dm == {"a": Fraction(1, 2), "b": Fraction(1, 2), "c": 0}
ok = ok and abs(r["effect_fc_points"] - 100 * (0.5 + 0 + 1 / 80) / 3) < 1e-9 and (r["tasks_up"], r["tasks_down"], r["tasks_tied"]) == (2, 0, 1)
ok = ok and r["p_exact"] == 0.5 and r["unit"] == "1/80"
bin_ss = {k: [v["score"]] for k, v in d1.items()}
bin_ha = {(t, s): [1.0 if (t, s) in (("c", "1"), ("c", "2"), ("b", "4")) else 0.0] for t, s in d1}
r2 = han.compare_means(han.ha_task_means(bin_ha, ["a", "b", "c"]), dm, ["a", "b", "c"], sa)
r3 = sa.compare(d1, {k: {"score": v[0]} for k, v in bin_ha.items()}, ["a", "b", "c"])
ok = ok and r2["p_exact"] == r3["p_exact"] and abs(r2["effect_fc_points"] - r3["effect_fc_points"]) < 0.051
ok = ok and (r2["tasks_up"], r2["tasks_down"], r2["tasks_tied"]) == (r3["tasks_up"], r3["tasks_down"], r3["tasks_tied"])
check("T1 20-set task score on synthetic data: means 1, 1/2, 1/80 vs 1/2, 1/2, 0; effect +17.0833; 2 / 0 / 1; exact p 0.5 on the "
      "1/80 grid; one set = stepa_analysis.compare", ok)

# S1
an = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "ha131_analysis.py"), "--shards", SHARDS, "--self-check-only"],
                    capture_output=True, text=True, cwd=os.path.join(HERE, ".."))
check("S1 ha131_analysis --self-check-only passes (incl. S1 total 1396 and K131 P0 19 / 25)",
      an.returncode == 0 and "SELF-CHECK-ONLY" in an.stdout and "total 1396" in an.stdout and "19 of 25 comparison" in an.stdout)

# S2
sra = B["sra"]
rules = {i: sra.scope_rule(rows[f"oolong_{i}"]["question"], rows[f"oolong_{i}"]["task"], rows[f"oolong_{i}"]["answer_type"], L) for i in t39}
plan = lambda i: {"operation": rules[i]["kind"], "labels": list(rules[i]["candidates"]),
                  "users": sorted(rules[i]["scope"][1]) if rules[i]["scope"][0] == "users" else []}
syn = os.path.join(tmpd, "syn_results.jsonl")
with open(syn, "w") as f:
    for i in t39:
        t = f"oolong_{i}"
        x = rows[t]
        g = {"answer": str(x["answer"]), "answer_type": x["answer_type"]}
        sc = [m.oolong_synth_score(g, (lambda a_: "" if a_ is None else f"Answer: {a_}")(m.ha_execute(x["context_window_text"], plan(i), c)[0]))
              for c in m.HA_SET_CODES]
        for s in (1, 2, 3, 4):
            f.write(json.dumps({"run_id": f"{t}_d1_L20000_s{s}_HA", "task_id": t, "seed": s, "arm": "HA", "status": "ok",
                                "ha_label_ok": 1, "ha_sets_label_ok": 1, "ha_set_scores": sc, "score": sc[0], "plan_status": "ok",
                                "plan_operation": plan(i)["operation"], "plan_label_codes": [L.index(l) for l in plan(i)["labels"]],
                                "plan_users": plan(i)["users"], "planner_prompt_tokens": 400, "planner_completion_tokens": 25,
                                "wall_secs": 0.8}) + "\n")
an2 = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "ha131_analysis.py"), "--shards", SHARDS, "--ha", syn],
                     capture_output=True, text=True, cwd=os.path.join(HERE, ".."))
o2 = an2.stdout
agree_ok = all(ln.split(": ")[-1].split(" of ")[0] == ln.split(" of ")[-1] for ln in o2.splitlines() if ln.startswith("HA answer = harness-only"))
check("S2 full analysis on 156 synthetic rows: exit 0, DECISION line, set scores re-executed in 156 of 156, harness-only agreement "
      "in every (run, set)", an2.returncode == 0 and "DECISION " in o2 and "in 156 of 156 runs" in o2 and agree_ok
      and sum(ln.startswith("HA answer = harness-only") for ln in o2.splitlines()) == 2)


# M1, M2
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
        cmd = [cmd[0], "-I"] + cmd[1:] + ["--only-run-ids", ",".join(only_ids), "--oolong-parquet", SHARD131, "--resume-glob", ""]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        open(os.path.join(out, "worker_stderr.txt"), "w").write(proc.stderr[-4000:])
    finally:
        srv.terminate()
        srv.wait(10)
    res = os.path.join(out, "ha131", "results.jsonl")
    rws = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
    reqs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    wl = os.path.join(out, "ha131", "worker.log")
    return proc.returncode, rws, reqs, open(wl).read() if os.path.exists(wl) else ""


pick = lambda k, sc: next(i for i in t39 if rules[i]["kind"] == k and rules[i]["scope"][0] == sc)
A, C, X, D, F = pick("compare_two", "users"), pick("count_one", "all"), pick("argmax", "all"), pick("compare_two", "all"), \
    [i for i in t39 if rules[i]["kind"] == "count_one"][1]
root_prompt = lambda i: f"{m.question_instruction('trec_coarse')}\n\nQuestion: {rows[f'oolong_{i}']['question']}"
replies = {sha(root_prompt(A)): json.dumps(plan(A)), sha(root_prompt(C)): json.dumps({k: v for k, v in plan(C).items() if k != "users"}),
           sha(root_prompt(X)): json.dumps(plan(X)), sha(root_prompt(D)): '{"operation": "compare_two", "labels": [',
           sha(root_prompt(F)): '{"operation": "other", "labels": []}'}
ids = [f"oolong_{A}_d1_L20000_s1_HA", f"oolong_{C}_d1_L20000_s2_HA", f"oolong_{X}_d1_L20000_s3_HA",
       f"oolong_{D}_d1_L20000_s4_HA", f"oolong_{F}_d1_L20000_s1_HA"]
want = ["ok", "ok", "ok", "unparsable", "other"]
code, rws, reqs, wlog = run_worker(rp, m, os.path.join(tmpd, "m1"), ids, replies)
by = {r_["run_id"]: r_ for r_ in rws}
ok = code == 0 and sorted(by) == sorted(ids) and all(by[i]["status"] == "ok" and by[i]["ha_label_ok"] == 1 and by[i]["ha_sets_label_ok"] == 1
                                                     and by[i]["plan_status"] == s for i, s in zip(ids, want))
for i in ids[:3]:
    t = int(i.split("_")[1])
    x = rows[f"oolong_{t}"]
    g = {"answer": str(x["answer"]), "answer_type": x["answer_type"]}
    ans = [m.ha_execute(x["context_window_text"], plan(t), c)[0] for c in m.HA_SET_CODES]
    ok = ok and by[i]["ha_set_scores"] == [m.oolong_synth_score(g, "" if a_ is None else f"Answer: {a_}") for a_ in ans]
    ok = ok and by[i]["ha_set_status"] == "".join("t" if a_ is None else "o" for a_ in ans)
    ok = ok and by[i]["response"] == ("" if ans[0] is None else f"Answer: {ans[0]}")
ok = ok and all(by[i]["response"] == "" and by[i]["score"] == 0.0 and by[i]["ha_set_scores"] == [0.0] * 20
                and by[i]["ha_set_status"] == "n" * 20 for i in ids[3:])
check("M1 mock rows: 5 rows ok, ha_label_ok 1, ha_sets_label_ok 1, plan status ok / ok (no 'users') / ok / unparsable / other; "
      "set scores = the executor on each of the 20 sets; the others 20 zeros, 'n' x 20", ok)
ok = len(reqs) == 5 and all(q["messages"] == 2 and q["system_sha"] == sha(hab.HA_PLANNER_PROMPT)[:16] and q["temperature"] == 0.7
                            and q["top_k"] == 20 and q["enable_thinking"] is False for q in reqs)
ok = ok and sorted(q["seed"] for q in reqs) == [1, 1, 2, 3, 4]
ok = ok and sorted(q["user_chars"] for q in reqs) == sorted(len(root_prompt(int(i.split("_")[1]))) for i in ids)
ok = ok and wlog.count("planner check: status=ok") == 5 and wlog.count("sets_full=") == 5
check("M1 mock requests: one per run, 2 messages, planner prompt, root prompt (no context), the run's seed and settings", ok)
wsha = sha(rows[f"oolong_{A}"]["context_window_text"])
key = json.dumps(wsha) + ": "
pos = -1
for _ in range(6):
    pos = text.find(key, pos + 1)
bad = text[:pos] + json.dumps("0" * 64) + ": " + text[pos + len(key):]
p2 = os.path.join(tmpd, "runner_ha131_2.py")
open(p2, "w").write(bad)
m2 = load("runner_ha131_2", p2)
code2, rws2, _, wlog2 = run_worker(p2, m2, os.path.join(tmpd, "m2"), ids[:1], replies)
r2_ = rws2[0] if rws2 else {}
check("M2 one window removed from set 5 only: row status infra_error, ha_label_ok 0, ha_sets_label_ok 0",
      bad != text and wsha not in m2.HA_SET_CODES[5] and wsha in m2.HA_SET_CODES[0] and code2 == 0
      and r2_.get("status") == "infra_error" and r2_.get("ha_label_ok") == 0 and r2_.get("ha_sets_label_ok") == 0 and "label_ok=0" in wlog2)

# C1
check("C1 cost: 156 runs; point < upper < cap < 12 h; cap = ha131_build.CAP_S",
      cost["runs"] == 156 and cost["point_s"] < cost["upper_s"] < cost["cap_s"] < 12 * 3600 and cost["cap_s"] == hb.CAP_S)

shutil.rmtree(tmpd)
bad_n = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad_n)} of {len(results)} PASS")
sys.exit(1 if bad_n else 0)
