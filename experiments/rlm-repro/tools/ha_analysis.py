"""Analysis of "Planner + harness executor" (registered 2026-12-04; docs/gap1-go-stop-rules.md, "Planner + harness executor").
Runs once, after the session; prints aggregates only (no context lines, questions, label names, answers, prompts, replies,
plans or model text).

Arms: HA (one planner call of Qwen3-4B with a fixed prompt and the task's root prompt, no context; a JSON plan; code counts
arm HL's labels and computes the answer; new session, output ha/) against d1 (arm "lib", version 26's prompt) = the d1 runs
of versions 27/28 (outputs/kb, outputs/kb2; another session; their results were known when this rule was fixed, the HA
results were not). References without a test: HL (version 31, outputs/hl) and the harness-only pipeline (tools/hl_prepare.py,
the correct plan by construction).
Scope: the 36 tasks with a counting rule (24 comparison + 12 count_one); the 4 label_independent tasks are outside HA's
scope and not scored.
Infrastructure rule: every HA row must have status "ok" and ha_label_ok = 1 (a planner reply received; the window's codes
matched); any HA row without it -> INVALID, no test is read. Unreadable plans, labels outside the set and operation
"other" are NOT infrastructure failures: those runs answer nothing and count as wrong (intention to treat).
Tests: per task fully correct summed over the 4 seeds; exact two-sided sign-flip test (tools/stepa_analysis.compare);
intention to treat (every HA run).
  PRIMARY   "HA - d1 (comparison)" on the 24 comparison tasks (compare_two + argmax + argmin);
  SECONDARY "HA - d1 (36 tasks)" on the 36 tasks; Holm over the two at ALPHA (tools/label_check_analysis.holm).
  GO iff the primary test is rejected under Holm with HA above d1; else STOP.
Data rule: a task enters a test only with all 4 seeds of both arms (status other than skipped); excluded tasks listed.
Descriptive (no decision): HA - HL on the 24 comparison tasks (sign-flip, no Holm); HA - d1 on count_one; HA - d1 on all
40 tasks with the 4 label_independent tasks counted as wrong for HA (decision 4 of 2026-12-04), next to HL - d1 on the
40 tasks (version 31's secondary test); plan status
(ok / unparsable / invalid / other / no reply); plan correctness against the task's type from the dataset's metadata
(tools/subcall_repeat_analysis.scope_rule on question, task and answer type; no gold answer): operation, labels (in order
for compare_two, as a set for argmax / argmin), users, all three; fully correct among runs with a correct and with a
wrong plan; runs whose answer agrees with the harness-only answer; per run: planner prompt and completion tokens, wall
time; the harness's labelling cost per window (tools/hl_prepare.py); fully correct % by question type for d1, HL, HA and
harness-only.
Self-checks (stop on failure, exit 2, nothing written): pinned files; version 26 reproduced (tools/kb_analysis.py
--self-check-only path, unchanged); the d1 runs of versions 27/28 reproduce 61 of 160 (comparison 47 of 96) and equal
version 26's d1 in 158 of 160 runs; the HL rows of version 31 reproduce 73 of 160 (comparison 57 of 96); tools/hl_prepare.py
reproduces the harness-only 18 of 24 and 1 of 12; the executor of the built runner (tools/ha_build.py), given the correct
plan of every one of the 36 tasks and arm HL's codes, gives the harness-only answer of every task, and given the gold
labels it gives answer_of on the gold labels (= the gold answer) for every task.
Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --ha outputs/ha/ha/results.jsonl --out outputs/ha_analysis.txt      [--self-check-only]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # registered values (2026-12-04)
    "tools/hl_prepare.py": "374b4db77733f55f2d5e217e90433cdd6f7bf1edc16f7aefc68c625a501ba9b0",
    "tools/hl_build.py": "8e5cb64ced3c32e95ad1f98fc583ccbe4cea65ac1f42b177c77fd570faa828ab",
    "tools/kb_analysis.py": "8323e605bf014120a30557809b260efcfcbc363e5ca103cb94a5ee783471e37f",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
    "tools/lh_build.py": "9e559b809c1f46dd414c346fad546e35f6ca4cf299cf00fcdabc4fcf9554bee5",
    "tools/ha_build.py": "e789ec78ee1339a164d716b9af3b56902437cbb7a059ef836d4939304828278d",
    "tools/ha_cost.py": "89d15f7be12d9710156f5d46cd7745afe7134a29e3fa3c792087bf53752b6b2e",
    "tools/ha_mde.py": "2de3019b46a8c6eab74c006447e4de3b3c2a95b54857da7ef19672e0fb572bec",
    "tools/power_mde.py": "cf4c8649ffb9e12939e3d1146a59c9d593842f615cb81784d84f07e144c6303c",
}
KB_FILES = ["outputs/kb/kb/results.jsonl", "outputs/kb2/kb2/results.jsonl"]
HL_FILE = "outputs/hl/hl/results.jsonl"
REPLIES = "outputs/labelcheck/fc/labelcheck/replies.jsonl"
REF = {"fc": 61, "fc_comparison": 47, "same_as_v26": 158, "hl_fc": 73, "hl_fc_comparison": 57}
ALPHA = 0.05
TESTS = ("HA - d1 (comparison)", "HA - d1 (36 tasks)")
COMPARISON = ("compare_two", "argmax", "argmin")
PLAN_STATUS = ("ok", "unparsable", "invalid", "other", "no_reply")
READINGS = {("HA - d1 (comparison)", "up"): "INCREASE on the comparison tasks",
            ("HA - d1 (comparison)", "down"): "DECREASE on the comparison tasks",
            ("HA - d1 (comparison)", "none"): "NOT DETECTED on the comparison tasks: no difference >= the MDE (not 'no effect')",
            ("HA - d1 (36 tasks)", "up"): "INCREASE on the 36 tasks", ("HA - d1 (36 tasks)", "down"): "DECREASE on the 36 tasks",
            ("HA - d1 (36 tasks)", "none"): "NOT DETECTED on the 36 tasks: no difference >= the MDE (not 'no effect')"}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: tools/test_ha.py)
def decide(primary, rejected):
    if not rejected:
        return "STOP", "primary test not rejected under Holm"
    if primary["effect_fc_points"] <= 0:
        return "STOP", "primary test rejected with HA below d1"
    return "GO", "primary test rejected under Holm with HA above d1"


def infra(rows):
    """(valid, counts) of the HA rows: every row must have status ok and ha_label_ok = 1."""
    bad = [r for r in rows if r.get("status") != "ok" or r.get("ha_label_ok") != 1]
    return not bad and bool(rows), {"ha_rows": len(rows), "not_ok": len(bad),
                                    "statuses": dict(Counter(str(r.get("status")) for r in rows))}


def correct_plan(rule, labels):
    """The plan that the task's type asks for (from scope_rule: kind, candidates, scope): operation, label codes (indices in
    the sorted label set), users. Only for the four operations."""
    return {"operation": rule["kind"], "label_codes": [labels.index(l) for l in rule["candidates"]],
            "users": sorted(rule["scope"][1]) if rule["scope"][0] == "users" else []}


def plan_parts(row, want):
    """(operation ok, labels ok, users ok) of the row's plan against the correct plan; labels in order for compare_two and
    count_one, as a set for argmax / argmin. All False without a plan."""
    if row.get("plan_status") != "ok":
        return False, False, False
    op = row.get("plan_operation") == want["operation"]
    got = row.get("plan_label_codes") or []
    lab = got == want["label_codes"] if want["operation"] in ("compare_two", "count_one") else \
        (sorted(got) == sorted(want["label_codes"]) and len(got) == len(want["label_codes"]))
    return op, op and lab, (row.get("plan_users") or []) == want["users"]


def agrees(response, h_answer, answer_type, score_fn):
    """As tools/hl_analysis.agrees: True if the response would be fully correct with the harness-only answer as gold."""
    if h_answer is None:
        return None
    return score_fn({"answer": repr([h_answer]), "answer_type": answer_type}, response or "") == 1.0


def mean(xs):
    return round(sum(xs) / len(xs), 1) if xs else None


def executor_checks(runner, rows, tasks, labels, sra, h_ans, codes):
    """(n equal to harness-only with HL codes, n equal to answer_of on gold labels, n tasks)."""
    eq_h = eq_g = 0
    for t in tasks:
        x = rows[t]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], labels)
        plan = {"operation": rule["kind"], "labels": list(rule["candidates"]),
                "users": sorted(rule["scope"][1]) if rule["scope"][0] == "users" else []}
        plain = x["context_window_text"]
        ans, f = runner.ha_execute(plain, plan, codes)
        eq_h += f.get("ha_label_ok") == 1 and ans == h_ans.get(t)
        gl = sra.parse_lines(x["context_window_text_with_labels"], True)
        gcodes = {hashlib.sha256(plain.encode()).hexdigest(): "".join(str(labels.index(g.lower())) for d, u, q, g in gl)}
        ga, _ = runner.ha_execute(plain, plan, gcodes)
        eq_g += ga is not None and ga == sra.answer_of(rule, [(u, g.lower()) for d, u, q, g in gl if sra.in_scope(rule, d, u)]) \
            == sra.norm_answer(x["answer"])
    return eq_h, eq_g, len(tasks)


# ---------------------------------------------------------------- analysis
def run(a):
    for rel, h in PINNED.items():
        if hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest() != h:
            raise Fail(f"pinned file changed: {rel}")
    ka = load("kb_analysis", os.path.join(HERE, "kb_analysis.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    hp = load("hl_prepare", os.path.join(HERE, "hl_prepare.py"))
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:  # the executor exactly as built into the HA runner
        p = os.path.join(tmp, "ha_runner.py")
        open(p, "w").write(hab.build_text("ha-a"))
        hr = load("ha_runner", p)
    try:  # step 1: version 26 reproduced (kb_analysis self-check path, unchanged)
        v26 = ka.run(argparse.Namespace(shards=a.shards, self_check_only=True, s1=None, s2=None))
    except ka.Fail as e:
        raise Fail(f"kb_analysis self-check: {e}")
    try:
        P = hp.prepare(a.shards, os.path.join(ROOT, REPLIES))
    except hp.Fail as e:
        raise Fail(f"hl_prepare: {e}")
    out = ["Planner + harness executor (HA - d1): HA from the new session, d1 from versions 27/28", "",
           "## Self-checks", *[l for l in v26.splitlines() if l and not l.startswith(("Keyed", "##", "SELF-CHECK"))]]
    import pyarrow.parquet as pq
    paths = sra.load_shards(a.shards)
    v26_d1, _ = sa.read(os.path.join(ROOT, ka.D1_FILE), "1", "lib")
    d1 = {}
    for p in KB_FILES:
        got, _ = sa.read(os.path.join(ROOT, p), "1", "lib")
        d1.update(got)
    hl, _ = sa.read(os.path.join(ROOT, HL_FILE), "1", "HL")
    tasks40 = sorted({t for t, _ in v26_d1})
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        paths[ka.SHARD], columns=["id", "context_window_text", "context_window_text_with_labels", "task", "question",
                                  "answer_type", "answer"], filters=[("id", "in", [int(t.split("_")[1]) for t in tasks40])]).to_pylist()}
    labels = sorted(l.lower() for l in r.oracle_label_set(paths[ka.SHARD], "trec_coarse"))
    rules = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], labels) for t in tasks40}
    group = {t: "comparison" if rules[t]["kind"] in COMPARISON else rules[t]["kind"] for t in tasks40}
    t36 = [t for t in tasks40 if group[t] in ("comparison", "count_one")]
    comp40 = [t for t in tasks40 if group[t] == "comparison"]
    if sorted(int(t.split("_")[1]) for t in t36) != sorted(hab.HA_TASKS):
        raise Fail("self-check: the 36 tasks with a counting rule differ from tools/ha_build.HA_TASKS")
    fc = lambda rr, ts: sum(rr[(t, s)]["score"] == 1.0 for t in ts for s in sa.SEEDS)
    same = sum((d1[k]["score"] == 1.0) == (v26_d1[k]["score"] == 1.0) for k in d1 if k in v26_d1)
    if (fc(d1, tasks40), fc(d1, comp40), same) != (REF["fc"], REF["fc_comparison"], REF["same_as_v26"]):
        raise Fail("self-check: the d1 runs of versions 27/28 do not reproduce their recorded totals")
    if (fc(hl, tasks40), fc(hl, comp40)) != (REF["hl_fc"], REF["hl_fc_comparison"]):
        raise Fail("self-check: the HL rows of version 31 do not reproduce their recorded totals")
    ho, h_ans = P["harness_only"], P["_answers"]
    out.append(f"d1 of versions 27/28: fully correct {fc(d1, tasks40)} of 160 (comparison {fc(d1, comp40)} of 96); same fully "
               f"correct status as version 26's d1 in {same} of 160 runs: reproduced")
    out.append(f"HL of version 31: fully correct {fc(hl, tasks40)} of 160 (comparison {fc(hl, comp40)} of 96): reproduced")
    out.append(f"harness-only (tools/hl_prepare.py): comparison {ho['group:comparison']['correct']} of 24, count_one "
               f"{ho['group:count_one'].get('correct', 0)} of 12: reproduced")
    eq_h, eq_g, n = executor_checks(hr, rows, t36, labels, sra, h_ans, hr.HA_CODES)
    if (eq_h, eq_g) != (n, n) or n != 36:
        raise Fail(f"self-check: executor with the correct plan: {eq_h} of {n} equal the harness-only answer, {eq_g} of {n} "
                   f"equal answer_of on the gold labels")
    out.append(f"executor of the built HA runner, correct plan: equals the harness-only answer in {eq_h} of {n} tasks (HL codes) "
               f"and the gold answer in {eq_g} of {n} (gold labels): checked")
    if a.self_check_only:
        out.append("SELF-CHECK-ONLY: no row of the HA session read")
        return "\n".join(out)
    # step 2: infrastructure and data
    raw = [json.loads(l) for l in open(os.path.join(ROOT, a.ha))]
    ha_raw = [x for x in raw if x.get("arm") == "HA" and x.get("status") != "skipped_budget"]
    valid, ic = infra(ha_raw)
    out += ["", "## Infrastructure", json.dumps(ic)]
    if not valid:
        out.append("INVALID: an HA run without a planner reply or a labelled window (no test read)")
        return "\n".join(out)
    ha, _ = sa.read(os.path.join(ROOT, a.ha), "1", "HA")
    tasks, excluded = ka.complete_tasks({"HA": ha, "d1": {k: v for k, v in d1.items() if k[0] in t36}})
    comp = [t for t in tasks if group[t] == "comparison"]
    c1 = [t for t in tasks if group[t] == "count_one"]
    out += ["", "## Data", f"tasks complete {len(tasks)} (comparison {len(comp)}, count_one {len(c1)}); excluded "
            f"{excluded or 'none'}; outside HA's scope (label_independent, not scored) {len(tasks40) - len(t36)}; "
            f"d1 = versions 27/28 (another session)"]
    # step 3: tests
    res = {TESTS[0]: sa.compare(d1, ha, comp), TESTS[1]: sa.compare(d1, ha, tasks)}
    rej = lca.holm({k: v["p_exact"] for k, v in res.items()}, ALPHA)
    out += ["", f"## Tests (exact sign-flip per task; Holm over the two at {ALPHA})",
            f"fully correct: comparison HA {fc(ha, comp)} / d1 {fc(d1, comp)} of {4 * len(comp)}; 36 tasks HA {fc(ha, tasks)} / "
            f"d1 {fc(d1, tasks)} of {4 * len(tasks)}"]
    for k, ts in zip(TESTS, (comp, tasks)):
        v = res[k]
        rd = READINGS[(k, "none" if not rej[k] else "up" if v["effect_fc_points"] > 0 else "down")]
        dd = fc(ha, ts) - fc(d1, ts)
        out.append(f"{k}: {100 * dd / (4 * len(ts)):+.4f} points (= {dd} / {4 * len(ts)} runs), {v['tasks_up']} up / "
                   f"{v['tasks_down']} down / {v['tasks_tied']} tied, exact p = {v['p_exact']:.6f}, Holm rejected (1 = yes) "
                   f"{rej[k]} -> {rd}")
    d, why = decide(res[TESTS[0]], rej[TESTS[0]])
    out.append(f"DECISION {d} ({why})")
    # step 4: descriptive
    out += ["", "## Descriptive (no decision)"]
    li = [t for t in tasks40 if group[t] == "label_independent"]
    ha40 = {**ha, **{(t, s): {"score": 0.0} for t in li for s in sa.SEEDS}}  # outside HA's scope: counted as wrong
    for name, base, arm, ts in (("HA - HL on the comparison tasks", hl, ha, comp), ("HA - d1 on count_one", d1, ha, c1),
                                ("HA - d1 on 40 tasks, the 4 label_independent tasks counted as wrong for HA", d1, ha40,
                                 sorted(tasks + li)),
                                ("HL - d1 on 40 tasks (version 31's secondary test, for comparison)", d1, hl, sorted(tasks + li))):
        v = sa.compare(base, arm, ts)
        dd = fc(arm, ts) - fc(base, ts)
        out.append(f"{name} ({len(ts)} tasks; no Holm): {100 * dd / (4 * len(ts)):+.4f} points (= {dd} / {4 * len(ts)}), "
                   f"{v['tasks_up']} / {v['tasks_down']} / {v['tasks_tied']}, exact p = {v['p_exact']:.6f}")
    st, parts, by_plan, ag, ptok, ctok, wall, ans_st = Counter(), defaultdict(Counter), defaultdict(Counter), [], [], [], [], Counter()
    for x in ha_raw:
        t = str(x["task_id"])
        if t not in tasks:
            continue
        g = group[t]
        st[(g, x.get("plan_status"))] += 1
        ans_st[x.get("ha_answer_status")] += 1
        o, l, u = plan_parts(x, correct_plan(rules[t], labels))
        for key, ok in (("operation", o), ("labels", l), ("users", u), ("all three", o and l and u)):
            parts[g][key] += ok
        by_plan[(g, o and l and u)]["runs"] += 1
        by_plan[(g, o and l and u)]["fully_correct"] += x.get("score") == 1.0
        ag.append((g, agrees(x.get("response"), h_ans.get(t), rows[t]["answer_type"], r.oolong_synth_score)))
        ptok.append(x.get("planner_prompt_tokens") or 0)
        ctok.append(x.get("planner_completion_tokens") or 0)
        wall.append(x.get("wall_secs") or 0.0)
    for g in ("comparison", "count_one"):
        nr = sum(v for (gg, _), v in st.items() if gg == g)
        out.append(f"plan status, {g} ({nr} runs): " + "; ".join(f"{s} {st[(g, s)]}" for s in PLAN_STATUS))
        out.append(f"plan correct against the task type (metadata, no gold), {g}: " + "; ".join(f"{k} {parts[g][k]}" for k in
                                                                                             ("operation", "labels", "users", "all three")))
        out.append(f"fully correct by plan, {g}: correct plan {by_plan[(g, True)]['fully_correct']} of {by_plan[(g, True)]['runs']}; "
                   f"wrong or no plan {by_plan[(g, False)]['fully_correct']} of {by_plan[(g, False)]['runs']}")
    out.append("answer status: " + json.dumps(dict(sorted(ans_st.items(), key=str))))
    for scope in ("comparison", "all"):
        v = [y for gg, y in ag if scope == "all" or gg == scope]
        out.append(f"HA runs whose answer agrees with the harness-only answer, {scope}: runs {len(v)}, with a harness answer "
                   f"{sum(y is not None for y in v)}, agree {sum(y is True for y in v)}")
    out.append(f"planner prompt tokens per run {json.dumps({**sra.dist(ptok), 'mean': mean(ptok)})}; completion tokens per run "
               f"{json.dumps({**sra.dist(ctok), 'mean': mean(ctok)})}; wall seconds per run {json.dumps({**sra.dist(wall), 'mean': mean(wall)})}")
    out.append("harness labelling cost per window (replay, not in the session) " + json.dumps(
        [{k: c[k] for k in ("window", "requests", "completion_tokens", "prompt_chars", "unknown")} for c in P["coverage"]]))
    by_ty = {"harness-only": {k: round(100 * x.get("correct", 0) / x["tasks"], 1) for k, x in ho.items()
                              if ":" not in k and x.get("not_covered", 0) < x["tasks"]}}
    for name, rr in (("d1", d1), ("HL", hl), ("HA", ha)):
        by = defaultdict(list)
        for t in tasks:
            by[str(rows[t]["task"]).split(".")[-1]] += [rr[(t, s)]["score"] == 1.0 for s in sa.SEEDS]
        by_ty[name] = {ty: round(100 * sum(x) / len(x), 1) for ty, x in sorted(by.items())}
    for name in ("d1", "HL", "HA", "harness-only"):
        out.append(f"fully correct % by question type (36 tasks), {name}: " + json.dumps(by_ty[name]))
    out.append(f"HA: process {json.dumps(sa.process(ha, tasks))}")
    text = "\n".join(out)
    qs = {l.split("|| Instance:", 1)[1].strip() for t in tasks40 for l in rows[t]["context_window_text"].splitlines()
          if "|| Instance:" in l} - {""}
    hits = sra.output_scan(text, set(labels), qs | {rows[t]["question"] for t in tasks40})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--ha", default="outputs/ha/ha/results.jsonl")
    ap.add_argument("--out")
    ap.add_argument("--self-check-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
