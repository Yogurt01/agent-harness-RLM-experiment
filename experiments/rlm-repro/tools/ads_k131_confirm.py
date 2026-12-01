"""Answer-driven sub-calls: confirmation on K131 (2026-12-02; pre-registered, docs/gap1-go-stop-rules.md, "Answer-driven
sub-calls: confirmation on K131"). Runs ONCE on the sealed K131 replies of the full-coverage replay (gates passed:
outputs/fc_gate.txt). Uses tools/ads_sim.py UNCHANGED (sha256 ce3ca269..., committed before any real reply) with its
reply order and its 200 random orders per task.

Data: only rows whose raw line starts with K131_PREFIX are parsed (S1 rows skipped as raw text). Every line of the two
131K windows maps to its unit (tools/fc_prepare); the rule-resolved tasks (scope rule, gold answer reproduced by
answer_of) are simulated: 25 comparison (compare_two 21, argmax 3, argmin 3) and 12 count_one.
Primary test (comparison tasks): P2 with alpha = PRIMARY_ALPHA, n0 = PRIMARY_N0 (chosen post hoc from the S1 grid)
against P0. Per task t: c_P(t) = correct share over the 200 orders (P0: 0 or 1), a_P(t) = mean asks.
  cost ratio R = sum_t a_P2(t) / sum_t a_P0(t);
  Delta = mean over tasks of 100 x (c_P2(t) - c_P0(t)) (points);
  95% lower bound L: paired bootstrap over tasks, B = BOOT_B resamples of the comparison tasks with replacement
  (random.Random(BOOT_SEED)), each giving the mean of the resampled task differences; L = the value at 0-based index
  floor(0.025 x B) of the sorted means.
  GO iff R <= COST_MAX and Delta >= DELTA_MIN and L >= LOWER_MIN; else STOP (the failing conditions printed).
Descriptive (no decision): every policy of ads_sim (B-all, P0, P1, P2 grid, P3, P4) by group (ads_sim.summarise); the
effect of merging repeated questions (P0 against B-all: asks and correct share); early stops of P2 / P4 against P0 on the
same order; gold replies for the exact policies B-all, P0 and P3 (must be 100%); the current root at 131K, NOT the same
measure: Step A-131K's depth-1 runs (cut 20,000) on the same tasks, fully correct share and median completed sub-calls.
Self-checks (stop on failure; exit 2): pinned files; the gate file says every K131 gate passed; every K131 request has a
row; every line maps to a unit with 20 replies; 25 + 12 tasks; P1 gives P0's answer on every task and order; gold
replies give 100% for B-all, P0 and P3; the output scan finds no label name and no question.
Per-task rows are built with ads_sim's policy functions in the same way as ads_sim.simulate (tools/test_ads_k131.py
checks equality with ads_sim.simulate on synthetic data), so that P2 runs once per order and parameter.

Usage (from experiments/rlm-repro/; once):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ads_k131_confirm.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --replies outputs/labelcheck/fc/labelcheck/replies.jsonl --out outputs/ads_k131_confirm.txt
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, multiprocessing, os, random, statistics, sys
from collections import Counter
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/ads_sim.py": "ce3ca269a26246945a74f694f7c40b79f6c35a32f72df81f1f1fed9ae7c64cf8",
    "tools/fc_prepare.py": "5b1eee9fbbf92f7e26b4816c7245e331812431be6d67dd1eec4748d41cc4ef0d",
    "tools/fc_units.json": "5ff155739e7faa42cb5593c7bf04c836f36d4a4c7d73b2e8b94fe2625af28087",
    "tools/vt_prepare.py": "8c64bdafd68c6c672e942386d226e9b4405740a884b1e2be2c1396b16a7bea58",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "outputs/fc_gate.txt": "3066240b009f06e81d5d879a15e19f7c94e4927cd1720225e8beaee6d60cc932",
}
GATE_LINE = "K131: every gate passed (1 = yes): 1"
K131_PREFIX = '{"key": "K131_'
PRIMARY_ALPHA, PRIMARY_N0 = 0.1, 50
COST_MAX, DELTA_MIN, LOWER_MIN = 0.70, -2.0, -5.0
BOOT_B, BOOT_SEED = 10000, 20261202
EXPECT = {"requests": 10160, "comparison": 25, "count_one": 12}
STEPA131K = (["outputs/stepA131k/results.jsonl", "outputs/stepA131k_rerun/results.jsonl"], 20000)
G = {}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- pure functions (tests: tools/test_ads_k131.py)
def primary_name():
    return f"P2 a={PRIMARY_ALPHA} n0={PRIMARY_N0}"


def primary(per_task, name=None):
    """per_task: {task: {"policies": {...}}} of the comparison tasks. Returns (R, Delta, per-task differences)."""
    name = name or primary_name()
    ts = sorted(per_task)
    r = sum(per_task[t]["policies"][name]["asks"] for t in ts) / sum(per_task[t]["policies"]["P0"]["asks"] for t in ts)
    d = [100 * (per_task[t]["policies"][name]["correct"] - per_task[t]["policies"]["P0"]["correct"]) for t in ts]
    return r, sum(d) / len(d), d


def boot_lower(d, b=BOOT_B, seed=BOOT_SEED):
    rng = random.Random(seed)
    n = len(d)
    means = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(b))
    return means[int(0.025 * b)]


def decide(r, delta, lower):
    fails = []
    if not r <= COST_MAX:
        fails.append(f"cost ratio {r:.3f} > {COST_MAX}")
    if not delta >= DELTA_MIN:
        fails.append(f"Delta {delta:.2f} < {DELTA_MIN}")
    if not lower >= LOWER_MIN:
        fails.append(f"lower bound {lower:.2f} < {LOWER_MIN}")
    return ("GO", "all three conditions met") if not fails else ("STOP", "; ".join(fails))


def read_rows(path, prefix, keys, labels, parse_r1, parse_label):
    """{(unit, way, seed): label or None} from the rows whose raw line starts with prefix; other lines are skipped
    unparsed. Unknown or duplicate keys are refused."""
    out, seen = {}, set()
    for line in open(path):
        if not line.startswith(prefix):
            continue
        r = json.loads(line)
        x = keys.get(r["key"])
        if x is None or r["key"] in seen:
            raise Fail("unknown or duplicate row")
        seen.add(r["key"])
        w = int(x["arm"].split("_W")[1])
        labs = parse_r1(r.get("reply"), len(x["units"]), labels, parse_label) if r.get("error") is None \
            else [None] * len(x["units"])
        for u, lab in zip(x["units"], labs):
            out[(u, w, x["seed"])] = lab
    return out, len(seen)


def sim_task(S, t, seqs, ops, n_orders=None):
    """One task as ads_sim.simulate builds it, plus the P1 = P0 check and the early-stop counts against P0."""
    n_orders = S.ORDERS if n_orders is None else n_orders
    units = sorted({unit for _, unit in S.inscope(t, ops)})
    ords = S.orders(t["id"], units, n_orders)
    row, early, p1_bad = {}, Counter(), 0

    def put(name, outs):
        row[name] = {"correct": sum(a == t["gold"] for a, _, _ in outs) / len(outs),
                     "asks": sum(n for _, n, _ in outs) / len(outs),
                     "calls": sum(S.calls(n) for _, n, _ in outs) / len(outs)}

    put("B-all", [S.b_all(t, seqs, ops)])
    base0 = S.p0(t, seqs, ops)
    a0 = base0[0]
    put("P0", [base0])
    outs1 = [S.p1(t, seqs, ops, o) for o in ords]
    p1_bad = sum(a != a0 for a, _, _ in outs1)
    put("P1", outs1)
    comp = S.group(t["rule"]["kind"]) == "comparison"
    for a in S.ALPHAS:
        for n in S.N0S:
            outs2 = [S.p2(t, seqs, ops, o, a, n) for o in ords]
            put(f"P2 a={a} n0={n}", outs2)
            outs4 = {k: [S.p3(t, seqs, ops, k, base=b) for b in outs2] for k in S.KS}
            for k in S.KS:
                put(f"P4 a={a} n0={n} k={k}", outs4[k])
            if comp:
                for i, (a2, _, e2) in enumerate(outs2):
                    if len(e2["asked"]) < len(units):
                        for name, ans in [(f"P2 a={a} n0={n}", a2)] + [(f"P4 a={a} n0={n} k={k}", outs4[k][i][0])
                                                                       for k in S.KS]:
                            early[(name, "early")] += 1
                            early[(name, "differs")] += ans != a0
                            early[(name, "wrong_p0_right")] += ans != t["gold"] and a0 == t["gold"]
                            early[(name, "right_p0_wrong")] += ans == t["gold"] and a0 != t["gold"]
    for k in S.KS:
        put(f"P3 k={k}", [S.p3(t, seqs, ops, k, base=base0)])
    return {"group": S.group(t["rule"]["kind"]), "policies": row}, dict(early), p1_bad


def worker(i):
    S, t = G["S"], G["tasks"][i]
    res, early, p1_bad = sim_task(S, t, G["seqs"], G["ops"])
    gold = {}
    gs = G["gold_seqs"]
    gold["B-all"] = S.b_all(t, gs, G["ops"])[0] == t["gold"]
    gold["P0"] = S.p0(t, gs, G["ops"])[0] == t["gold"]
    for k in S.KS:
        gold[f"P3 k={k}"] = S.p3(t, gs, G["ops"], k)[0] == t["gold"]
    return t["id"], res, early, p1_bad, gold


# ---------------------------------------------------------------- analysis
def run(a):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    if GATE_LINE not in open(os.path.join(ROOT, "outputs/fc_gate.txt")).read():
        raise Fail("the K131 gates did not all pass")
    S = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    fcp = load("fc_prepare", os.path.join(HERE, "fc_prepare.py"))
    vtp = load("vt_prepare", os.path.join(HERE, "vt_prepare.py"))
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    B = fcp.build_all(a.shards)
    sra, prep, L = B["sra"], B["prep"], B["labels"]
    X = B["sets"]["K131"]
    keys = {x["key"]: x for x in B["req"] if x["arm"].startswith("K131_")}
    replies, n_rows = read_rows(a.replies, K131_PREFIX, keys, L, an.parse_r1, sa.parse_label)
    if n_rows != EXPECT["requests"]:
        raise Fail(f"{n_rows} K131 rows")
    try:
        seqs = S.reply_seqs(replies, sorted(X["units"]))
    except S.Fail as e:
        raise Fail(str(e))
    import pyarrow.parquet as pq
    tasks_k = sorted({x["task"] for files, cut in vtp.SETS.values() for x in vtp.read_d1(files, cut)})
    rows = {}
    for p in sorted(glob.glob(a.shards)):
        for x in pq.read_table(p, columns=["id", "context_window_id", "context_window_text_with_labels", "question",
                                           "task", "answer_type", "answer"],
                               filters=[("id", "in", [int(t.split("_")[1]) for t in tasks_k])]).to_pylist():
            rows[f"oolong_{x['id']}"] = x
    tasks, gold_unit, kinds, not_rep = [], {}, Counter(), 0
    for tid in tasks_k:
        x = rows[tid]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        kinds[rule["kind"]] += 1
        if rule["kind"] in ("excluded", "label_independent"):
            continue
        gl = [(d, u, q, lb.lower()) for d, u, q, lb in sra.parse_lines(x["context_window_text_with_labels"], True)]
        g_ans = sra.answer_of(rule, [(u, lb) for d, u, q, lb in gl if sra.in_scope(rule, d, u)])
        if g_ans is None or g_ans != sra.norm_answer(x["answer"]):
            not_rep += 1
            continue
        lines = []
        for d, u, q, lb in gl:
            unit = prep.unit_id(x["context_window_id"], q)
            if unit not in X["units"]:
                raise Fail("a line maps to no unit")
            if gold_unit.setdefault(unit, lb) != lb:
                raise Fail("a unit with two gold labels")
            lines.append((d, u, unit))
        task = {"id": tid, "rule": rule, "lines": lines}
        task["gold"] = g_ans
        tasks.append(task)
    groups = Counter(S.group(t["rule"]["kind"]) for t in tasks)
    if groups != Counter(comparison=EXPECT["comparison"], count_one=EXPECT["count_one"]):
        raise Fail(f"task groups {dict(groups)}")
    ops = SimpleNamespace(answer_of=sra.answer_of, in_scope=sra.in_scope)
    G.update(S=S, ops=ops, tasks=tasks, seqs=seqs, gold_seqs={u: [g] * len(S.REPLY_ORDER) for u, g in gold_unit.items()})
    order = sorted(range(len(tasks)), key=lambda i: -len(S.inscope(tasks[i], ops)))
    with multiprocessing.get_context("fork").Pool(min(14, len(tasks))) as pool:
        outs = pool.map(worker, order, chunksize=1)
    res, early, gold_ok = {}, Counter(), Counter()
    for tid, r, e, p1_bad, gold in outs:
        if p1_bad:
            raise Fail(f"P1 differs from P0 on task {tid}")
        if not all(gold.values()):
            raise Fail(f"gold replies not correct on task {tid}")
        res[tid] = r
        early.update(e)
        gold_ok.update({k: 1 for k in gold})
    comp = {t: v for t, v in res.items() if v["group"] == "comparison"}
    r, delta, d = primary(comp)
    lower = boot_lower(d)
    dec, why = decide(r, delta, lower)
    summ = S.summarise(res)
    # reference: Step A-131K depth-1 runs on the same tasks
    gid = {t["id"]: S.group(t["rule"]["kind"]) for t in tasks}
    ref = {g: {"runs": 0, "full": 0, "sub": []} for g in ("comparison", "count_one")}
    seen = set()
    for f in STEPA131K[0]:
        for line in open(os.path.join(ROOT, f)):
            dd = json.loads(line)
            if dd.get("depth") != 1 or dd.get("arm") != "lib" or dd.get("status") in (None, "", "skipped_budget") \
                    or dd.get("trunc_limit") != STEPA131K[1] or dd["task_id"] not in gid or dd["run_id"] in seen:
                continue
            seen.add(dd["run_id"])
            rr = ref[gid[dd["task_id"]]]
            rr["runs"] += 1
            rr["full"] += dd.get("score") == 1.0
            rr["sub"].append(dd.get("subcalls_completed") or 0)
    out = ["Answer-driven sub-calls: confirmation on K131 (pre-registered). ads_sim.py unchanged (ce3ca269...); S1 rows "
           "not parsed.", "",
           f"K131: units {len(X['units'])}, lines {sum(len(v) for v in X['lines'].values())}; tasks by kind "
           f"{json.dumps(dict(sorted(kinds.items())))}; gold answer not reproduced {not_rep}; simulated: comparison "
           f"{groups['comparison']}, count_one {groups['count_one']}; orders per task {S.ORDERS}", "",
           "## Self-checks",
           "K131 gates passed (outputs/fc_gate.txt); every K131 request has a row; every line maps to a unit with 20 "
           "replies; P1 = P0 in answer on every task and order; gold replies: B-all, P0, P3 correct on every task", "",
           f"## Primary test (comparison tasks; {primary_name()} against P0; GO iff cost ratio <= {COST_MAX}, Delta >= "
           f"{DELTA_MIN} points and the 95% lower bound >= {LOWER_MIN} points)",
           f"tasks {len(comp)}; mean asks P0 {sum(v['policies']['P0']['asks'] for v in comp.values()) / len(comp):.1f}, "
           f"{primary_name()} {sum(v['policies'][primary_name()]['asks'] for v in comp.values()) / len(comp):.1f}; cost "
           f"ratio {r:.4f}",
           f"correct % P0 {100 * sum(v['policies']['P0']['correct'] for v in comp.values()) / len(comp):.2f}, "
           f"{primary_name()} {100 * sum(v['policies'][primary_name()]['correct'] for v in comp.values()) / len(comp):.2f}; "
           f"Delta {delta:.2f} points; paired bootstrap over tasks (B = {BOOT_B}, seed {BOOT_SEED}) 95% lower bound "
           f"{lower:.2f} points; tasks with a negative / zero / positive difference "
           f"{sum(x < 0 for x in d)} / {sum(x == 0 for x in d)} / {sum(x > 0 for x in d)}",
           f"DECISION {dec} ({why})", "",
           S.report(summ, "## Descriptive: policies x groups (no decision)"), ""]
    out.append("## Merging repeated questions (P0 against B-all)")
    for g, rows_ in summ.items():
        out.append(f"{g}: asks B-all {rows_['B-all']['mean_asks']}, P0 {rows_['P0']['mean_asks']} (ratio "
                   f"{rows_['P0']['asks_vs_ball']}); correct % B-all {rows_['B-all']['correct_pct']}, P0 "
                   f"{rows_['P0']['correct_pct']}")
    out += ["", "## Early stops of P2 / P4 compared with P0 on the same order (comparison tasks; task x order)",
            "policy | answers after an early stop | differ from P0 | wrong where P0 right | right where P0 wrong"]
    for name in S.policy_names():
        if name.startswith(("P2", "P4")):
            out.append(f"{name} | {early[(name, 'early')]} | {early[(name, 'differs')]} | "
                       f"{early[(name, 'wrong_p0_right')]} | {early[(name, 'right_p0_wrong')]}")
    out += ["", f"## Gold replies (ceiling; exact policies): B-all, P0, P3 k=2, P3 k=4 correct on "
                f"{gold_ok['P0']} of {len(tasks)} tasks each", "",
            "## Reference, NOT the same measure: Step A-131K depth-1 runs (cut 20,000) on the same tasks (fully correct = "
            "score 1.0 of the whole run; sub-calls = completed sub-calls per run, of every kind)"]
    for g, rr in ref.items():
        out.append(f"{g}: runs {rr['runs']}; fully correct {rr['full']} ({100 * rr['full'] / rr['runs']:.1f}%); median "
                   f"completed sub-calls per run {statistics.median(rr['sub'])}; mean {statistics.mean(rr['sub']):.1f}; "
                   f"runs with no completed sub-call {sum(s == 0 for s in rr['sub'])}")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), B["questions"])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--replies", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (the analysis runs once)", file=sys.stderr)
        return 2
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.out, "w") as f:
        f.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
