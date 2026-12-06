"""Analysis of "Planner + harness executor: replication at 131K" (registered 2026-12-07; docs/gap1-go-stop-rules.md,
"Planner + harness executor: replication at 131K"). Runs once, after the session; prints aggregates only (no context
lines, questions, label names, answers, prompts, replies or plans).

Arms: HA (the registered planner prompt, parser and executor of version 32; the executor runs on each of the 20 K131
label sets of the full-coverage replay with the same plan: row field ha_set_scores; session ha131-a, output ha131/)
against d1 = the Step A-131K depth-1 runs of versions 11 and 12 (outputs/stepA131k, outputs/stepA131k_rerun; library
prompt, cut 20,000, max-model-len 65,536; another session and configuration; runs stopped by the soft timeout count with
their recorded score, intention to treat).
Task score: HA = mean of fully correct (score 1.0) over 20 sets x 4 planner seeds (80 values); d1 = mean of fully correct
over its 4 seeds. Difference per task = HA - d1, a multiple of 1/80.
Scope: the 39 131K tasks with a counting rule are run; the tests leave out the 2 argmin tasks whose gold answer the rule
does not reproduce (a tie under the gold labels), as the K131 confirmation did: 25 comparison tasks (compare_two 21,
argmax 3, argmin 1) and 37 tasks with a counting rule (+ count_one 12). The label_independent task is not run.
Infrastructure rule (as version 32): every HA row must have status "ok", ha_label_ok = 1 and 20 set scores; any other HA
row -> INVALID, no test is read. Unreadable plans, labels outside the set and operation "other" count as wrong (ITT).
Tests: exact two-sided sign-flip test with the task as the unit on the per-task differences (exact: the differences are
integers in units of 1/80; tools/stepa_analysis.exact_p).
  PRIMARY   "HA - d1 (25 comparison)";  SECONDARY "HA - d1 (37 tasks)"; Holm over the two at ALPHA
  (tools/label_check_analysis.holm). GO iff the primary test is rejected under Holm with HA above d1; else STOP.
MDE (reference, conservative): 18.0 points at 25 x 4 and 13.3 at 37 x 4 (tools/ha131_mde.py, binary fully correct per
run); the 20-set mean has another variance.
Data rule: a task enters a test only with all 4 seeds of both arms; excluded tasks listed.
Descriptive (no decision): per set (as the 16K robustness table): comparison fully correct /100, count_one /48, HA - d1
points with its exact sign-flip p (binary per run); W0 seed 1003 (proposed in the draft as the single set); min / median /
max; sets with HA - d1 >= the MDE; HA - d1 on count_one and on the 27 / 39 tasks with the 2 tie tasks; plan status and
plan correctness against the task type (metadata, no gold); agreement with the harness-only answer of the same set;
harness-only by kind; planner tokens and wall time; d1 sub-calls and wall time; the labelling cost per window (replay
rows, mean over the 20 sets); fully correct by kind.
Self-checks (stop on failure, exit 2, nothing written): pinned files; the d1 runs reproduce 55 / 160 (40 tasks), 51 / 100
(25 comparison tasks) and 0 / 48 (count_one); the tasks equal tools/ha131_build.HA131_TASKS and the runner's HA_TASKS;
the runner's HA_SET_CODES equal the 20 K131 sets rebuilt from the replay; the executor of the built runner with the
correct plan on the gold labels gives answer_of on the gold labels in 39 of 39 tasks (gold 37, tie 2); K131 set W0 seed
1001 with the correct plans gives P0: 19 of 25 comparison, 0 of 12 count_one; S1: version 32's plans on the 20 S1 sets
reproduce the 16K robustness table (W0 = 72 of 96 at all 5 seeds, 1,396 over the 20 sets; W0 seed 1001 = version 32's
score in 144 of 144 runs), computed with the same 20-set functions as the main analysis.
Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha131_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --ha outputs/ha131/ha131/results.jsonl --out outputs/ha131_analysis.txt      [--self-check-only]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, statistics, sys, tempfile
from collections import Counter, defaultdict
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # registered 2026-12-07
    "tools/ha_build.py": "e789ec78ee1339a164d716b9af3b56902437cbb7a059ef836d4939304828278d",
    "tools/ha_analysis.py": "23f542a4ebed0eb5ae93486335f84ea25c490b81a3f80c6bcbda2ad2e7c752a0",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/kb_analysis.py": "8323e605bf014120a30557809b260efcfcbc363e5ca103cb94a5ee783471e37f",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
    "tools/ha131_build.py": "fda8585b9ba8024be0d47c88819cb9f04ba7dbf2bf5a382f4e9add3a06b42ec6",
    "tools/ha131_cost.py": "50a70a2d667be8189aed344bb94137a1337b9d5544c4055ef72ab73a01e54a13",
    "tools/ha131_mde.py": "55f40fb51bde720f0c46fcb8c6a604b3316de720414a16e1a24633f350748147",
}
D1_FILES = ["outputs/stepA131k/results.jsonl", "outputs/stepA131k_rerun/results.jsonl"]
S1_PLANS = "outputs/ha/ha/results.jsonl"  # version 32 (16K)
REF = {"fc40": 55, "fc_comp25": 51, "fc_c1": 0, "w0_comp25": 19, "w0_c1": 0, "s1_w0": 72, "s1_total": 1396}
ALPHA = 0.05
MDE = {"comp": 18.0, "all": 13.3}
N_SETS, SEEDS = 20, ("1", "2", "3", "4")
TESTS = ("HA - d1 (25 comparison)", "HA - d1 (37 tasks)")
COMPARISON = ("compare_two", "argmax", "argmin")
PLAN_STATUS = ("ok", "unparsable", "invalid", "other", "no_reply")
READINGS = {(TESTS[0], "up"): "INCREASE on the comparison tasks", (TESTS[0], "down"): "DECREASE on the comparison tasks",
            (TESTS[0], "none"): "NOT DETECTED on the comparison tasks: no difference >= the MDE (not 'no effect')",
            (TESTS[1], "up"): "INCREASE on the 37 tasks", (TESTS[1], "down"): "DECREASE on the 37 tasks",
            (TESTS[1], "none"): "NOT DETECTED on the 37 tasks: no difference >= the MDE (not 'no effect')"}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def mean(xs):
    return round(sum(xs) / len(xs), 1) if xs else None


def plan_of(rule):
    return {"operation": rule["kind"], "labels": list(rule["candidates"]),
            "users": sorted(rule["scope"][1]) if rule["scope"][0] == "users" else []}


def row_plan(x, L):
    """The row's parsed plan (None unless plan_status is ok)."""
    if x.get("plan_status") != "ok":
        return None
    return {"operation": x["plan_operation"], "labels": [L[i] for i in x["plan_label_codes"]], "users": x["plan_users"]}


def ha_task_means(set_scores, tasks):
    """{task: Fraction}: mean of fully correct over all (seed, set) values; set_scores {(task, seed): [scores of the sets]}."""
    out = {}
    for t in tasks:
        v = [sc == 1.0 for s in SEEDS for sc in set_scores[(t, s)]]
        out[t] = Fraction(sum(v), len(v))
    return out


def d1_task_means(d1, tasks):
    return {t: Fraction(sum(d1[(t, s)]["score"] == 1.0 for s in SEEDS), len(SEEDS)) for t in tasks}


def compare_means(ha_m, d1_m, tasks, sa):
    """HA - d1 on task means: effect (points), tasks up / down / tied, exact two-sided sign-flip p (integers in units of
    the common denominator)."""
    diffs = [ha_m[t] - d1_m[t] for t in tasks]
    den = 1
    for d in diffs:
        den = den * d.denominator // __import__("math").gcd(den, d.denominator)
    D = [int(d * den) for d in diffs]
    if any(Fraction(x, den) != d for x, d in zip(D, diffs)):
        raise Fail("differences are not on the common grid")
    eff = float(100 * sum(diffs) / len(diffs))
    return {"effect_fc_points": eff, "tasks_up": sum(x > 0 for x in D), "tasks_down": sum(x < 0 for x in D),
            "tasks_tied": sum(x == 0 for x in D), "p_exact": sa.exact_p(D), "unit": f"1/{den}"}


def set_scores_of(rows_by_ts, texts, gold, L, runner, codes_list):
    """{(task, seed): [score on each set]}: the row's plan executed by the runner's own ha_execute on each set's codes."""
    out = {}
    for (t, s), x in rows_by_ts.items():
        plan = row_plan(x, L)
        v = []
        for codes in codes_list:
            ans = None
            if plan is not None:
                ans, f = runner.ha_execute(texts[t], plan, codes)
                if f.get("ha_label_ok") != 1:
                    raise Fail("a window without codes")
            v.append(runner.oolong_synth_score(gold[t], "" if ans is None else f"Answer: {ans}"))
        out[(t, s)] = v
    return out


def per_set_table(set_scores, d1, comp, c1, sa, n_sets):
    """Rows of the per-set table: comparison fully correct, count_one fully correct, HA - d1 (binary per run) on comp."""
    res = []
    fc = lambda rr, ts: sum(rr[(t, s)]["score"] == 1.0 for t in ts for s in SEEDS)
    for k in range(n_sets):
        got = {ts: {"score": v[k]} for ts, v in set_scores.items()}
        v = sa.compare(d1, got, comp)
        dd = fc(got, comp) - fc(d1, comp)
        res.append({"k": k, "comp": fc(got, comp), "c1": fc(got, c1) if c1 else None, "dd": dd,
                    "diff": 100 * dd / (len(SEEDS) * len(comp)), "up": v["tasks_up"], "down": v["tasks_down"],
                    "tied": v["tasks_tied"], "p": v["p_exact"]})
    return res


def s1_self_check(a, B, hb, runner, sra, L):
    """Version 32's plans on the 20 S1 sets: (comparison fully correct per set in REPLY_ORDER, rows equal to v32 on set 0)."""
    import pyarrow.parquet as pq
    plans = [json.loads(l) for l in open(os.path.join(ROOT, S1_PLANS))]
    tasks = sorted({str(x["task_id"]) for x in plans})
    shard = sra.load_shards(a.shards)[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text", "question", "task", "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks])]).to_pylist()}
    win = {}
    for t in tasks:
        win.setdefault(rows[t]["context_window_id"], rows[t]["context_window_text"])
    codes = hb.all_codes(B, "S1", win)
    by = {(str(x["task_id"]), str(x["seed"])): x for x in plans}
    texts = {t: rows[t]["context_window_text"] for t in tasks}
    gold = {t: {"answer": str(rows[t]["answer"]), "answer_type": rows[t]["answer_type"]} for t in tasks}
    ss = set_scores_of(by, texts, gold, L, runner, codes)
    same = sum(ss[k][0] == x["score"] for k, x in by.items())
    rules = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], L) for t in tasks}
    comp = [t for t in tasks if rules[t]["kind"] in COMPARISON]
    per = [sum(ss[(t, s)][k] == 1.0 for t in comp for s in SEEDS) for k in range(N_SETS)]
    m = ha_task_means(ss, comp)
    return per, same, len(by), sum(m.values()) * len(SEEDS) * N_SETS


def run(a):
    for rel, h in PINNED.items():
        if h is not None and hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest() != h:
            raise Fail(f"pinned file changed: {rel}")
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    han = load("ha_analysis", os.path.join(HERE, "ha_analysis.py"))
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    try:
        B, L, K, rows = hb.k131(a.shards)
        text_rt = hb.build_text("ha131-a", a.shards)
        k_codes = hb.all_codes(B, "K131", hb.k131_windows(rows))
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    sra = B["sra"]
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "ha131_runner.py")
        open(p, "w").write(text_rt)
        hr = load("ha131_runner", p)
    if hr.HA_SET_CODES != k_codes or hr.HA_CODES != k_codes[0]:
        raise Fail("self-check: the runner's codes differ from the 20 sets rebuilt from the replay")
    set_names = [f"W{w} s{s}" for w, s in ads.REPLY_ORDER]
    kinds = hb.task_kinds(rows, L, sra)
    t39 = [t for t in sorted(rows) if kinds[t][0] in COMPARISON + ("count_one",)]
    if sorted(int(t.split("_")[1]) for t in t39) != sorted(hb.HA131_TASKS) or sorted(hr.HA_TASKS) != sorted(hb.HA131_TASKS):
        raise Fail("self-check: the tasks with a counting rule differ from HA131_TASKS")
    rules = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], L) for t in t39}
    comp27 = [t for t in t39 if kinds[t][0] in COMPARISON]
    c1 = [t for t in t39 if kinds[t][0] == "count_one"]
    comp25 = [t for t in comp27 if kinds[t][1]]
    t37 = [t for t in t39 if kinds[t][1]]
    if (len(comp25), len(t37), len(c1)) != (25, 37, 12):
        raise Fail("self-check: task counts")
    d1 = {}
    for f in D1_FILES:
        d1.update(sa.read(os.path.join(ROOT, f), "1", "lib")[0])
    fc = lambda rr, ts: sum(rr[(t, s)]["score"] == 1.0 for t in ts for s in SEEDS)
    all40 = sorted({t for t, _ in d1})
    if (fc(d1, all40), fc(d1, comp25), fc(d1, c1)) != (REF["fc40"], REF["fc_comp25"], REF["fc_c1"]):
        raise Fail("self-check: the Step A-131K d1 runs do not reproduce their recorded totals")
    out = ["Planner + harness executor at 131K (HA - d1): HA from session ha131-a (20 label sets), d1 from Step A-131K "
           "(versions 11-12)", "", "## Self-checks",
           f"Step A-131K d1: fully correct {fc(d1, all40)} of 160 (40 tasks), {fc(d1, comp25)} of 100 (25 comparison), "
           f"{fc(d1, c1)} of 48 (count_one): reproduced",
           "runner: HA_SET_CODES = the 20 K131 sets rebuilt from the replay (REPLY_ORDER), HA_CODES = set 0: checked"]
    texts = {t: rows[t]["context_window_text"] for t in t39}
    gold = {t: {"answer": str(rows[t]["answer"]), "answer_type": rows[t]["answer_type"]} for t in t39}
    eq_gold, eq_answer, ties = 0, 0, 0
    for t in t39:
        x = rows[t]
        gl = sra.parse_lines(x["context_window_text_with_labels"], True)
        g = {hashlib.sha256(x["context_window_text"].encode()).hexdigest(): "".join(str(L.index(lb.lower())) for d, u, q, lb in gl)}
        ans, f = hr.ha_execute(x["context_window_text"], plan_of(rules[t]), g)
        ref = sra.answer_of(rules[t], [(u, lb.lower()) for d, u, q, lb in gl if sra.in_scope(rules[t], d, u)])
        eq_gold += f.get("ha_label_ok") == 1 and ans == ref
        eq_answer += ans is not None and ans == sra.norm_answer(x["answer"])
        ties += ans is None
    if (eq_gold, eq_answer, ties) != (39, 37, 2):
        raise Fail(f"self-check: executor on gold labels {eq_gold} / {eq_answer} / {ties}")
    out.append(f"executor of the built runner, correct plan, gold labels: = answer_of in {eq_gold} of 39 tasks, = gold answer in "
               f"{eq_answer}, tie in {ties}: checked")
    ok_w0 = Counter()
    for t in t37:
        ans, _ = hr.ha_execute(texts[t], plan_of(rules[t]), k_codes[0])
        ok_w0["comp" if t in comp25 else "c1"] += ans is not None and ans == sra.norm_answer(rows[t]["answer"])
    if (ok_w0["comp"], ok_w0["c1"]) != (REF["w0_comp25"], REF["w0_c1"]):
        raise Fail("self-check: the K131 W0 seed-1001 set does not reproduce P0 of the K131 confirmation")
    out.append(f"K131 W0 s1001 (P0's set), correct plans: {ok_w0['comp']} of 25 comparison, {ok_w0['c1']} of 12 count_one = P0: "
               "reproduced")
    per, same, n_s1, tot_mean = s1_self_check(a, B, hb, hr, sra, L)
    if per[:1] + [per[i] for i, (w, s) in enumerate(ads.REPLY_ORDER) if w == 0] != [REF["s1_w0"]] * 6 or sum(per) != REF["s1_total"] \
            or tot_mean != REF["s1_total"] or same != n_s1 or n_s1 != 144:
        raise Fail(f"self-check: S1 20-set table not reproduced ({per}, {same}/{n_s1})")
    out.append(f"S1 (version 32's plans, 20 S1 sets, same 20-set functions): comparison fully correct per set {json.dumps(dict(zip(set_names, per)))}; "
               f"W0 = 72 at all 5 seeds; total {sum(per)} (= 20-set task means x 80: {tot_mean}); set 0 = version 32's score in "
               f"{same} of {n_s1} runs: reproduced")
    if a.self_check_only:
        out.append("SELF-CHECK-ONLY: no row of the HA session read")
        return "\n".join(out)
    # step 2: infrastructure and data
    raw = [json.loads(l) for l in open(os.path.join(ROOT, a.ha))]
    ha_raw = [x for x in raw if x.get("arm") == "HA" and x.get("status") != "skipped_budget"]
    valid, ic = han.infra(ha_raw)
    bad_sets = sum(len(x.get("ha_set_scores") or []) != N_SETS or x.get("ha_sets_label_ok") != 1 for x in ha_raw)
    out += ["", "## Infrastructure", json.dumps({**ic, "rows_without_20_set_scores": bad_sets})]
    if not valid or bad_sets:
        out.append("INVALID: an HA run without a planner reply, a labelled window or 20 set scores (no test read)")
        return "\n".join(out)
    by = {}
    for x in ha_raw:
        k = (str(x["task_id"]), str(x["seed"]))
        if k in by:
            raise Fail("duplicate HA run")
        by[k] = x
    tasks = [t for t in t39 if all((t, s) in by for s in SEEDS) and all((t, s) in d1 for s in SEEDS)]
    excluded = [t for t in t39 if t not in tasks]
    ss = {k: [float(v) for v in x["ha_set_scores"]] for k, x in by.items() if k[0] in tasks}
    re_ss = set_scores_of({k: x for k, x in by.items() if k[0] in tasks}, texts, gold, L, hr, k_codes)
    if re_ss != ss:
        raise Fail("the rows' set scores differ from the plans re-executed on the 20 sets")
    out += ["", "## Data", f"tasks complete {len(tasks)} of 39; excluded {excluded or 'none'}; rows' set scores = plans re-executed "
            f"on the 20 sets in {len(re_ss)} of {len(ss)} runs; d1 = Step A-131K (another session)"]
    ha_m, d1_m = ha_task_means(ss, tasks), d1_task_means(d1, tasks)
    # step 3: tests
    scopes = ([t for t in comp25 if t in tasks], [t for t in t37 if t in tasks])
    res = {k: compare_means(ha_m, d1_m, ts, sa) for k, ts in zip(TESTS, scopes)}
    rej = lca.holm({k: v["p_exact"] for k, v in res.items()}, ALPHA)
    out += ["", f"## Tests (task score: HA = mean over 20 sets x 4 seeds, d1 = mean over 4 seeds; exact sign-flip per task; "
            f"Holm over the two at {ALPHA})"]
    for k, ts in zip(TESTS, scopes):
        v = res[k]
        rd = READINGS[(k, "none" if not rej[k] else "up" if v["effect_fc_points"] > 0 else "down")]
        out.append(f"{k}: tasks {len(ts)}; HA {100 * float(sum(ha_m[t] for t in ts)) / len(ts):.4f} / d1 "
                   f"{100 * float(sum(d1_m[t] for t in ts)) / len(ts):.4f} points; difference {v['effect_fc_points']:+.4f} points; "
                   f"{v['tasks_up']} up / {v['tasks_down']} down / {v['tasks_tied']} tied; exact p = {v['p_exact']:.6f} "
                   f"(unit {v['unit']}); Holm rejected (1 = yes) {rej[k]} -> {rd}")
    d, why = han.decide(res[TESTS[0]], rej[TESTS[0]])
    out.append(f"DECISION {d} ({why}); MDE reference 18.0 / 13.3 points (binary model, conservative)")
    # step 4: descriptive
    out += ["", "## Descriptive (no decision)"]
    for name, ts in (("count_one (12)", [t for t in c1 if t in tasks]), ("27 comparison incl. the 2 tie tasks", [t for t in comp27 if t in tasks]),
                     ("39 tasks incl. the 2 tie tasks", tasks)):
        v = compare_means(ha_m, d1_m, ts, sa)
        out.append(f"HA - d1 on {name} (no Holm): {v['effect_fc_points']:+.4f} points, {v['tasks_up']} / {v['tasks_down']} / "
                   f"{v['tasks_tied']}, exact p = {v['p_exact']:.6f}")
    c1t = [t for t in c1 if t in tasks]
    tab = per_set_table(ss, d1, scopes[0], c1t, sa, N_SETS)
    out.append(f"per set (binary per run; d1 comparison {fc(d1, scopes[0])} of {4 * len(scopes[0])}): set | comparison fully "
               f"correct /{4 * len(scopes[0])} | count_one /{4 * len(c1t)} | HA - d1 comparison points (= runs) | up / down / tied | exact p")
    for r in tab:
        out.append(f"{set_names[r['k']]} | {r['comp']} | {r['c1']} | {r['diff']:+.4f} ({r['dd']:+d}) | {r['up']} / {r['down']} / "
                   f"{r['tied']} | {r['p']:.6f}")
    w3 = tab[set_names.index("W0 s1003")]
    out.append(f"W0 s1003 (proposed in the draft as the single set): comparison {w3['comp']}, HA - d1 {w3['diff']:+.4f} points, "
               f"p = {w3['p']:.6f}")
    for key, name in (("comp", "comparison fully correct"), ("diff", "HA - d1 points"), ("p", "exact p")):
        xs = [r[key] for r in tab]
        out.append(f"{name} over the 20 sets: min {min(xs):g}, median {statistics.median(xs):g}, max {max(xs):g}")
    out.append(f"sets with HA - d1 >= {MDE['comp']} points: {sum(r['diff'] >= MDE['comp'] for r in tab)} of 20; with HA above d1: "
               f"{sum(r['dd'] > 0 for r in tab)} of 20; with exact p < 0.05: {sum(r['p'] < 0.05 for r in tab)} of 20")
    st, parts, by_plan, ptok, ctok, wall = Counter(), defaultdict(Counter), defaultdict(Counter), [], [], []
    agree, ho = Counter(), Counter()
    h_ans = {t: [hr.ha_execute(texts[t], plan_of(rules[t]), c)[0] for c in k_codes] for t in tasks}
    for (t, s), x in by.items():
        if t not in tasks:
            continue
        g = "comparison" if t in comp27 else "count_one"
        st[(g, x.get("plan_status"))] += 1
        o, l, u = han.plan_parts(x, han.correct_plan(rules[t], L))
        for key, okk in (("operation", o), ("labels", l), ("users", u), ("all three", o and l and u)):
            parts[g][key] += okk
        by_plan[(g, bool(o and l and u))]["runs"] += 1
        by_plan[(g, bool(o and l and u))]["set_runs_full"] += sum(v == 1.0 for v in ss[(t, s)])
        plan = row_plan(x, L)
        for k, c in enumerate(k_codes):
            a_ = hr.ha_execute(texts[t], plan, c)[0] if plan is not None else None
            if h_ans[t][k] is not None:
                agree[(g, "with harness answer")] += 1
                agree[(g, "agree")] += a_ == h_ans[t][k]
        ptok.append(x.get("planner_prompt_tokens") or 0)
        ctok.append(x.get("planner_completion_tokens") or 0)
        wall.append(x.get("wall_secs") or 0.0)
    for g in ("comparison", "count_one"):
        out.append(f"plan status, {g}: " + "; ".join(f"{s} {st[(g, s)]}" for s in PLAN_STATUS))
        out.append(f"plan correct against the task type (metadata, no gold), {g}: " + "; ".join(
            f"{k} {parts[g][k]}" for k in ("operation", "labels", "users", "all three")))
        out.append(f"fully correct (run x set) by plan, {g}: correct plan {by_plan[(g, True)]['set_runs_full']} of "
                   f"{20 * by_plan[(g, True)]['runs']}; wrong or no plan {by_plan[(g, False)]['set_runs_full']} of {20 * by_plan[(g, False)]['runs']}")
        out.append(f"HA answer = harness-only answer of the same set, {g} (run x set with a harness answer): "
                   f"{agree[(g, 'agree')]} of {agree[(g, 'with harness answer')]}")
    for t in tasks:
        k_ = kinds[t][0]
        ho[(k_, "n")] += N_SETS
        ho[(k_, "ok")] += sum(a_ is not None and a_ == sra.norm_answer(rows[t]["answer"]) for a_ in h_ans[t])
    out.append("harness-only (correct plan), correct (task x set) by kind: " + "; ".join(
        f"{k} {ho[(k, 'ok')]} of {ho[(k, 'n')]}" for k in COMPARISON + ("count_one",)))
    out.append(f"planner prompt tokens per run {json.dumps({**sra.dist(ptok), 'mean': mean(ptok)})}; completion tokens per run "
               f"{json.dumps({**sra.dist(ctok), 'mean': mean(ctok)})}; wall seconds per run {json.dumps({**sra.dist(wall), 'mean': mean(wall)})}")
    dsub = [d1[(t, s)].get("completed") or 0 for t in tasks for s in SEEDS]
    dsec = [d1[(t, s)].get("secs") or 0.0 for t in tasks for s in SEEDS]
    out.append(f"d1 (Step A-131K) completed sub-calls per run {json.dumps({**sra.dist(dsub), 'mean': mean(dsub)})}; wall seconds "
               f"per run {json.dumps({**sra.dist(dsec), 'mean': mean(dsec)})}")
    cost = defaultdict(Counter)
    for w, s in ads.REPLY_ORDER:
        _, c = hb.set_labels(B, "K131", f"W{w}", s, with_cost=True)
        for win_id, cc in c.items():
            if win_id != "all":
                for kk, vv in cc.items():
                    cost[win_id][kk] += vv / N_SETS
    out.append("labelling cost per window, mean over the 20 sets (replay rows; not spent in the session) " + json.dumps(
        {f"window {i + 1}": {k: round(v, 1) for k, v in cost[w].items()} for i, w in enumerate(sorted(cost))}))
    by_ty = defaultdict(lambda: [0, 0, 0, 0])
    for t in tasks:
        k_ = kinds[t][0]
        by_ty[k_][0] += sum(d1[(t, s)]["score"] == 1.0 for s in SEEDS)
        by_ty[k_][1] += 4
        by_ty[k_][2] += sum(v == 1.0 for s in SEEDS for v in ss[(t, s)])
        by_ty[k_][3] += 80
    out.append("fully correct by kind: " + "; ".join(f"{k} d1 {v[0]} / {v[1]}, HA {v[2]} / {v[3]}" for k, v in sorted(by_ty.items())))
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), B["questions"])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--ha", default="outputs/ha131/ha131/results.jsonl")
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
