"""Answer-driven sub-calls: EXPLORATORY (post hoc) simulation on S1 (2026-12-02), for choosing a policy to pre-register on
the sealed K131 replies. No decision, no test. Uses tools/ads_sim.py UNCHANGED (sha256 ce3ca269..., committed in 6978423
before any real reply existed) with its committed policies and parameters (B-all, P0, P1, P2 alpha x n0, P3 k, P4;
200 orders per task with the committed salt).

Data: the S1 rows of the full-coverage replay (outputs/labelcheck/fc/labelcheck/replies.jsonl). SEAL: only rows whose raw
line starts with S1_PREFIX are parsed; K131 rows are skipped as raw text and never parsed. A unit's 20 replies follow
ads_sim.REPLY_ORDER (batching W0..W3 x seeds 1001..1005), each item read with tools/sf_analysis.parse_r1 as R1-keyed.
Tasks: the 40 S1 tasks (Step A's option-H set); the rule-resolved ones (tools/subcall_repeat_analysis.scope_rule, gold
answer reproduced by answer_of): every line of the task's window, each mapped to its unit (tools/fc_prepare).
Outputs (aggregates only; labels never printed):
  - per group (comparison = compare_two + argmax + argmin; count_one) and policy: correct share over task x order, mean
    asks and calls, asks relative to B-all (ads_sim.summarise);
  - early stops of P2 and P4 compared with P0 on the same order: answers after an early stop, answers that differ from
    P0's, wrong where P0 is right, right where P0 is wrong;
  - reference (i): the same simulation with gold replies (B-all, P0, P1, P3 must be 100%);
  - reference (ii), NOT the same measure: the current root, version 26's depth-1 runs on the same tasks: fully correct
    share (score 1.0) and the median number of completed sub-calls per run, by group.
Self-checks (stop on failure; exit 2): pinned files; every S1 request has a row; every line maps to a unit with 20
replies; 24 comparison and 12 count_one tasks; P1 = P0 on every task and order (ads_sim.self_check); gold replies give
100% for B-all, P0, P1 and P3; the output scan finds no label name and no question.

Usage (from experiments/rlm-repro/; once):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ads_s1_explore.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --replies outputs/labelcheck/fc/labelcheck/replies.jsonl --out outputs/ads_s1_explore.txt
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, multiprocessing, os, statistics, sys
from collections import Counter
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/ads_sim.py": "ce3ca269a26246945a74f694f7c40b79f6c35a32f72df81f1f1fed9ae7c64cf8",
    "tools/fc_prepare.py": "5b1eee9fbbf92f7e26b4816c7245e331812431be6d67dd1eec4748d41cc4ef0d",
    "tools/fc_units.json": "5ff155739e7faa42cb5593c7bf04c836f36d4a4c7d73b2e8b94fe2625af28087",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
}
S1_PREFIX = '{"key": "S1_'
V26 = "outputs/cb2/cb2/results.jsonl"
EXPECT = {"requests": 1560, "comparison": 24, "count_one": 12}
G = {}  # filled before the worker pool forks (tasks, seqs, ops, module)


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sim_task(i):
    """ads_sim.simulate on one task, and the early-stop comparison with P0 on the same orders."""
    S, ops, t = G["S"], G["ops"], G["tasks"][i]
    out = {}
    for name, seqs in (("replies", G["seqs"]), ("gold", G["gold_seqs"])):
        out[name] = S.simulate([t], seqs, ops)[t["id"]]
    seqs = G["seqs"]
    n_units = len({unit for _, unit in S.inscope(t, ops)})
    a0 = S.p0(t, seqs, ops)[0]
    ords = S.orders(t["id"], sorted({unit for _, unit in S.inscope(t, ops)}))
    ex = Counter()
    if S.group(t["rule"]["kind"]) == "comparison":
        for o in ords:
            for a in S.ALPHAS:
                for n0 in S.N0S:
                    a2, n2, e2 = S.p2(t, seqs, ops, o, a, n0)
                    early = len(e2["asked"]) < n_units
                    variants = [(f"P2 a={a} n0={n0}", a2)] + [
                        (f"P4 a={a} n0={n0} k={k}", S.p3(t, seqs, ops, k, base=(a2, n2, e2))[0]) for k in S.KS]
                    for name, ans in variants:
                        if early:
                            ex[(name, "early")] += 1
                            ex[(name, "early_differs_from_p0")] += ans != a0
                            ex[(name, "early_wrong_p0_right")] += ans != t["gold"] and a0 == t["gold"]
                            ex[(name, "early_right_p0_wrong")] += ans == t["gold"] and a0 != t["gold"]
    out["early"] = dict(ex)
    return t["id"], out


def run(a):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    S = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    fcp = load("fc_prepare", os.path.join(HERE, "fc_prepare.py"))
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    B = fcp.build_all(a.shards)
    sra, prep, L = B["sra"], B["prep"], B["labels"]
    X = B["sets"]["S1"]
    keys = {x["key"]: x for x in B["req"] if x["arm"].startswith("S1_")}
    replies, seen = {}, set()
    for line in open(a.replies):
        if not line.startswith(S1_PREFIX):
            continue  # K131 rows: sealed, skipped as raw text
        r = json.loads(line)
        x = keys.get(r["key"])
        if x is None or r["key"] in seen:
            raise Fail("unknown or duplicate S1 row")
        seen.add(r["key"])
        w = int(x["arm"].split("_W")[1])
        labs = an.parse_r1(r.get("reply"), len(x["units"]), L, sa.parse_label) if r.get("error") is None \
            else [None] * len(x["units"])
        for u, lab in zip(x["units"], labs):
            replies[(u, w, x["seed"])] = lab
    if len(seen) != EXPECT["requests"]:
        raise Fail(f"{len(seen)} S1 rows")
    try:
        seqs = S.reply_seqs(replies, sorted(X["units"]))
    except S.Fail as e:
        raise Fail(str(e))
    # tasks
    import pyarrow.parquet as pq
    inp = B["sf"][0]
    runs1, tasks1, rows1, tables1 = inp["s1"]
    paths = sra.load_shards(a.shards)
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        paths[prep.SHARD], columns=["id", "context_window_id", "context_window_text_with_labels", "question", "task",
                                    "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks1])]).to_pylist()}
    tasks, gold_unit, kinds = [], {}, Counter()
    for tid in tasks1:
        x = rows[tid]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        kinds[rule["kind"]] += 1
        if rule["kind"] in ("excluded", "label_independent"):
            continue
        gl = [(d, u, q, lb.lower()) for d, u, q, lb in sra.parse_lines(x["context_window_text_with_labels"], True)]
        g_ans = sra.answer_of(rule, [(u, lb) for d, u, q, lb in gl if sra.in_scope(rule, d, u)])
        if g_ans is None or g_ans != sra.norm_answer(x["answer"]):
            raise Fail("a rule-resolved task whose gold answer is not reproduced")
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
    gold_seqs = {u: [g] * len(S.REPLY_ORDER) for u, g in gold_unit.items()}
    S.self_check(tasks, seqs, ops)
    G.update(S=S, ops=ops, tasks=tasks, seqs=seqs, gold_seqs=gold_seqs)
    with multiprocessing.get_context("fork").Pool(min(14, len(tasks))) as pool:
        res = dict(pool.map(sim_task, range(len(tasks))))
    main_res = {tid: v["replies"] for tid, v in res.items()}
    gold_res = {tid: v["gold"] for tid, v in res.items()}
    summ, gsumm = S.summarise(main_res), S.summarise(gold_res)
    for g, rows_ in gsumm.items():
        for name, r in rows_.items():
            if name.split()[0] in ("B-all", "P0", "P1", "P3") and r["correct_pct"] != 100.0:
                raise Fail(f"gold replies: {name} not 100% ({g})")
    early = Counter()
    for v in res.values():
        early.update(v["early"])
    # reference (ii): version 26, depth-1 runs on the same tasks
    gid = {t["id"]: S.group(t["rule"]["kind"]) for t in tasks}
    ref = {g: {"runs": 0, "full": 0, "subcalls": []} for g in ("comparison", "count_one")}
    for line in open(os.path.join(ROOT, V26)):
        d = json.loads(line)
        if d.get("depth") == 1 and d.get("arm") == "lib" and d["task_id"] in gid:
            r_ = ref[gid[d["task_id"]]]
            r_["runs"] += 1
            r_["full"] += d.get("score") == 1.0
            r_["subcalls"].append(d.get("subcalls_completed") or 0)
    out = ["EXPLORATORY (post hoc) on S1; for choosing a policy to pre-register on the sealed K131 replies. No decision, "
           "no test. ads_sim.py unchanged (ce3ca269...); K131 rows not parsed.", "",
           f"S1: units {len(X['units'])}, lines {sum(len(v) for v in X['lines'].values())}; tasks by kind "
           f"{json.dumps(dict(sorted(kinds.items())))}; simulated: comparison {groups['comparison']}, count_one "
           f"{groups['count_one']}; orders per task {S.ORDERS}; P1 = P0 on every task and order: checked", "",
           S.report(summ, "## Policies x groups (S1 replies of the full-coverage replay)"), "",
           "## Early stops of P2 / P4 compared with P0 on the same order (comparison tasks; task x order)",
           "policy | answers after an early stop | differ from P0 | wrong where P0 right | right where P0 wrong"]
    for name in S.policy_names():
        if name.startswith(("P2", "P4")):
            out.append(f"{name} | {early[(name, 'early')]} | {early[(name, 'early_differs_from_p0')]} | "
                       f"{early[(name, 'early_wrong_p0_right')]} | {early[(name, 'early_right_p0_wrong')]}")
    out += ["", S.report(gsumm, "## Reference (i): the same simulation with gold replies (B-all, P0, P1, P3 must be 100%)"),
            "", "## Reference (ii), NOT the same measure: version 26's depth-1 runs on the same tasks (fully correct = "
                "score 1.0 of the whole run; sub-calls = completed sub-calls per run, of every kind)"]
    for g, r_ in ref.items():
        out.append(f"{g}: runs {r_['runs']}; fully correct {r_['full']} ({100 * r_['full'] / r_['runs']:.1f}%); median "
                   f"completed sub-calls per run {statistics.median(r_['subcalls'])}; mean "
                   f"{statistics.mean(r_['subcalls']):.1f}; runs with no completed sub-call "
                   f"{sum(s == 0 for s in r_['subcalls'])}")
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
        print("FAIL: --out exists (the script runs once)", file=sys.stderr)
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
