"""Keyed batches with a root: analysis (DRAFT 2026-11-28, revised 2026-11-29 and 2026-12-02; family "keyed batches";
docs/gap1-go-stop-rules.md, "Keyed batches with a root"). Runs ONCE after both sessions are downloaded. Prints AGGREGATES
ONLY (labels as indices g0..g5; output scanned for label names and questions).

Arms (Qwen3-4B-Instruct-2507, trec_coarse 16K, the 40 option-H tasks x seeds 1-4, depth 1, sub-calls served):
  K   the depth-1 prompt + the guidance "numbered batches of 10, one label per line, count in code" (tools/kb_build.py);
  d1  the depth-1 prompt of arm "lib" (version 26's runner text), RE-RUN in the same sessions, interleaved with K in
      every (task, seed) (d1 first).
Sessions: kb-1 (output kb/) and kb-2 (kb2/) each run both arms on one half of the 40 tasks (tools/kb_build.KB_HALVES,
stratified by question type); every K or d1 row must come from its task's session.
Order (fixed; nothing later is computed when an earlier step fails):
  1. Self-checks on version 26 (stop on failure): d1 fully correct 38.1 points, per seed 15 / 15 / 12 / 19; T1 = d1 - L0
     0.0 points, 12 up / 13 down / 15 tied, exact p = 1.0; 51 per-question runs and single-question accuracy 72.1% of
     10,461 (tools/decomposition_analysis); pinned files unchanged; the halves recomputed from the shard equal
     tools/kb_build.KB_HALVES.
  2. Data: tasks with all 4 seeds of K and d1 (status other than skipped); the rest excluded and listed.
  3. Tests: per task, fully correct summed over the 4 seeds; exact two-sided sign-flip test (tools/stepa_analysis.
     compare); PRIMARY "K - d1 (comparison)" on the comparison tasks (compare_two + argmax + argmin; 24 of 40);
     SECONDARY "K - d1 (all)" on all complete tasks; Holm over the two at ALPHA (tools/label_check_analysis.holm). Mean
     score reported, not tested. Readings: increase / decrease / not detected.
  4. Decision: GO iff the primary test is rejected under Holm with K above d1; STOP otherwise (the reason printed).
  5. Secondary measures (cost; no test): per arm, completed sub-calls per run and sub-call tokens per run (input +
     output of every completed sub-call, from the trajectories' usage summaries): distribution and the per-run
     medians of K and d1.
  6. Descriptive: per arm, format use (runs with >= 1 numbered batch: a completed sub-call whose prompt holds >= 2
     item lines of context questions, >= 2 of them numbered), numbered batches per run and their sizes, runs without a
     completed sub-call, runs per strategy (tools/decomposition_analysis.strategy), single-question label accuracy,
     aligned line-label accuracy, signed net count errors, fully correct by question type, process measures; K - d1 on
     the count_one tasks (sign-flip, no Holm, no decision); version 26's d1 on the same tasks as a reference.

Usage (from experiments/rlm-repro/; once):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/kb_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --s1 outputs/kb/kb/results.jsonl --s2 outputs/kb2/kb2/results.jsonl --out outputs/kb_analysis.txt
  --self-check-only: step 1 only (version 26); no K or new d1 row read.
Exit codes: 0 done; 2 input or self-check error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DATA_ROOT = ROOT
PINNED = {  # draft values; re-checked at registration
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/decomposition_analysis.py": "3ef26562e115bf95ff38655db195f4f5fa12fd0741d6e3b3d0c6d3a9ca3830e0",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
    "tools/kb_build.py": "ebe4b4d47c4e7c1b3962104bcc8fb1c9c0d4bb494e36bafdc2bc07e9fc30e9c8",
}
COMPARISON = ("compare_two", "argmax", "argmin")
D1_FILE = "outputs/cb2/cb2/results.jsonl"
SHARD = "data/validation-00003-of-00009.parquet"
RECORDED = {"d1_fc": 38.1, "d1_per_seed": [15, 15, 12, 19], "T1": (0.0, 12, 13, 15, 1.0),
            "d1_per_question_runs": 51, "d1_single": (10461, 72.1)}
ALPHA, USE_MIN_TASKS, USE_MIN_SEEDS = 0.05, 5, 2
TESTS = ("K - d1 (comparison)", "K - d1 (all)")
PRIMARY = TESTS[0]
KB_MDE_NOTE = ("MDE (tools/kb_mde.py, the model of tools/power_mde.py, depth-0 noise): about 18.3 points at 24 tasks x 4 "
               "seeds (primary), about 13 at 40 x 4 (secondary); not detected means no effect >= the MDE detected, not "
               "'no effect'.")
NUMBERED = re.compile(r"^\s*[\(\[]?\d+\s*[.):\]]")
STATUS = ("Keyed batches with a root (family \"keyed batches\"): Qwen3-4B, trec_coarse 16K (2 context windows), 40 tasks "
          "x 4 seeds, depth 1; K and d1 in the same sessions; K - d1 on the comparison tasks (primary) and on all tasks "
          "(secondary), Holm over the two.")
READINGS = {
    (TESTS[0], "up"): "DETECTED INCREASE on the comparison tasks: the guidance (numbered batches of 10, counting in code) "
                      "scores higher than the library prompt alone",
    (TESTS[0], "down"): "DETECTED DECREASE on the comparison tasks against the library prompt alone",
    (TESTS[0], "none"): "NOT DETECTED on the comparison tasks: no difference >= the MDE (not 'no effect')",
    (TESTS[1], "up"): "DETECTED INCREASE on all tasks against the library prompt alone",
    (TESTS[1], "down"): "DETECTED DECREASE on all tasks against the library prompt alone",
    (TESTS[1], "none"): "NOT DETECTED on all tasks: no difference >= the MDE (not 'no effect')",
}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- pure functions (tests: tools/test_kb.py)
def is_numbered_batch(prompt, hits_of, questions, allq, item_lines):
    """>= 2 item lines of context questions in the prompt, >= 2 of them numbered. Returns (flag, item lines)."""
    items, idx, multi = item_lines(prompt, hits_of, questions, allq)
    lines = prompt.splitlines()
    numbered = sum(bool(NUMBERED.match(lines[i])) for i in idx)
    return int(len(items) >= 2 and numbered >= 2), len(items)


def use_condition(flags, tasks):
    """flags: {(task, seed): 0/1}; tasks with >= USE_MIN_SEEDS flagged seeds; met iff >= USE_MIN_TASKS such tasks."""
    n = sum(sum(flags.get((t, s), 0) for s in ("1", "2", "3", "4")) >= USE_MIN_SEEDS for t in tasks)
    return n, int(n >= USE_MIN_TASKS)


def complete_tasks(arms):
    """Tasks with all 4 seeds in every arm; and the excluded ones."""
    tasks = sorted({t for r in arms.values() for t, _ in r})
    ok = [t for t in tasks if all((t, s) in r for r in arms.values() for s in ("1", "2", "3", "4"))]
    return ok, [t for t in tasks if t not in ok]


def reading(name, c, rejected):
    if not rejected:
        return READINGS[(name, "none")]
    return READINGS[(name, "up" if c["effect_fc_points"] > 0 else "down")]


def decide(primary, rejected):
    """GO iff the primary test is rejected under Holm with K above d1."""
    if not rejected:
        return "STOP", "primary test not rejected under Holm"
    if primary["effect_fc_points"] <= 0:
        return "STOP", "primary test rejected with K below d1"
    return "GO", "primary test rejected under Holm with K above d1"


def subcall_tokens(calls):
    """Input + output tokens of the completed sub-calls of a run (usage summaries of the trajectory's rlm_calls)."""
    n = 0
    for c in calls:
        for v in ((c.get("usage_summary") or {}).get("model_usage_summaries") or {}).values():
            n += (v.get("total_input_tokens") or 0) + (v.get("total_output_tokens") or 0)
    return n


def group_tasks(kinds, tasks):
    """The tasks of the comparison group (compare_two, argmax, argmin) and of count_one, in task order."""
    return {"comparison": [t for t in tasks if kinds[t] in COMPARISON],
            "count_one": [t for t in tasks if kinds[t] == "count_one"]}


def pct(a, b):
    return round(100 * a / b, 1) if b else "n/a"


def signed_errors(pairs, labels):
    """pairs: (gold label, judged label) per (run, question) with a parsed label; judged - gold per label index."""
    err = [0] * len(labels)
    for g, j in pairs:
        err[labels.index(j)] += 1
        err[labels.index(g)] -= 1
    return err


# ---------------------------------------------------------------- analysis
def run(a):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    da = load("decomposition_analysis", os.path.join(HERE, "decomposition_analysis.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    strat = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    kbb = load("kb_build", os.path.join(HERE, "kb_build.py"))
    import pyarrow.parquet as pq
    paths = sra.load_shards(a.shards)
    d1, _ = sa.read(os.path.join(DATA_ROOT, D1_FILE), "1", "lib")
    l0, _ = sa.read(os.path.join(DATA_ROOT, D1_FILE), "0", "L0")
    tasks40 = sorted({t for t, _ in d1})
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        paths[SHARD], columns=["id", "context_window_text", "context_window_text_with_labels", "task", "question",
                               "answer_type"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks40])]).to_pylist()}
    labels = sorted(l.lower() for l in r.oracle_label_set(paths[SHARD], "trec_coarse"))
    kinds = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], labels)["kind"]
             for t in tasks40}
    halves = kbb.kb_halves({int(t.split("_")[1]): k for t, k in kinds.items()})
    if halves != kbb.KB_HALVES:
        raise Fail("self-check: the task halves recomputed from the shard differ from tools/kb_build.KB_HALVES")
    session_of = {f"oolong_{t}": s for s, ts in halves.items() for t in ts}
    ctx = {}
    for t in tasks40:
        T = r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"])
        allq = {l.split(da.MARK, 1)[1].strip() for l in rows[t]["context_window_text"].splitlines() if da.MARK in l} - {""}
        ctx[t] = {"T": T, "allq": allq, "labels": labels, "nq": len(T.questions)}

    def records(paths, arm):
        out = {}
        seen = set()
        for path in paths:
            base = os.path.dirname(os.path.join(DATA_ROOT, path))
            for line in open(os.path.join(DATA_ROOT, path)):
                d = json.loads(line)
                k = (str(d["task_id"]), str(d["seed"]))
                if d.get("depth") != 1 or d.get("arm") != arm or k in seen \
                        or d.get("status") in (None, "", "skipped_budget"):
                    continue
                seen.add(k)
                run_ = {"task": k[0], "seed": k[1], "row": d, "traj": os.path.join(base, "trajectories", d["run_id"])}
                rec = da.process_run(run_, ctx[k[0]], sra, strat, strat.cov, True)
                calls = sra.traj_calls(run_["traj"], strat.cov) or []
                T = ctx[k[0]]["T"]
                nb = [is_numbered_batch(T.prompt_text(c.get("prompt")), T.hits, T.questions, ctx[k[0]]["allq"],
                                        da.item_lines)
                      for c in calls if len(T.hits(T.prompt_text(c.get("prompt")))) >= 2]
                rec["numbered"] = [n for f, n in nb if f]
                rec["n_calls"] = len(calls)
                rec["sub_tokens"] = subcall_tokens(calls)
                out[k] = rec
        return out

    # ---- step 1: self-checks on version 26
    t1 = sa.compare(l0, d1, tasks40)
    per_seed = [sum(d1[(t, s)]["score"] == 1.0 for t in tasks40) for s in sa.SEEDS]
    rd1 = records([D1_FILE], "lib")
    q1 = [p for x in rd1.values() for p in x["q1"]]
    q1p = [p for p in q1 if p[1] is not None]
    acc = round(100 * sum(g == l for g, l in q1p) / len(q1p), 1) if q1p else None
    n_pq = sum(x["strategy"] == "i_per_question" for x in rd1.values())
    if sa.fc_points(d1, tasks40) != RECORDED["d1_fc"] or per_seed != RECORDED["d1_per_seed"] \
            or (t1["effect_fc_points"], t1["tasks_up"], t1["tasks_down"], t1["tasks_tied"], round(t1["p_exact"], 6)) \
            != RECORDED["T1"] or n_pq != RECORDED["d1_per_question_runs"] or (len(q1), acc) != RECORDED["d1_single"]:
        raise Fail("self-check: version 26's recorded results not reproduced")
    out = [STATUS, "", "## Self-checks (version 26)",
           f"d1 fully correct {sa.fc_points(d1, tasks40)} points, per seed {per_seed}; T1 = d1 - L0 "
           f"{t1['effect_fc_points']} points, {t1['tasks_up']} / {t1['tasks_down']} / {t1['tasks_tied']}, p = "
           f"{t1['p_exact']:.6f}; per-question runs {n_pq}; single-question sub-calls {len(q1)}, accuracy {acc}%: "
           f"reproduced",
           f"task halves recomputed from the shard equal tools/kb_build.KB_HALVES: " + json.dumps(
               {s: dict(sorted(Counter(kinds[f"oolong_{t}"] for t in ts).items())) for s, ts in halves.items()})]
    if a.self_check_only:
        out.append("SELF-CHECK-ONLY: no K or new d1 row read")
        return "\n".join(out)
    # ---- step 2: data (both arms from both sessions; each row from its task's session)
    sess = {"kb-1": a.s1, "kb-2": a.s2}
    arms = {}
    for arm, row_arm in (("K", "K"), ("d1", "lib")):
        arms[arm] = {}
        for s_, path in sess.items():
            got, _ = sa.read(path, "1", row_arm)
            if any(session_of.get(t) != s_ for t, _ in got) or set(got) & set(arms[arm]):
                raise Fail(f"arm {arm}: a row outside its task's session or in both sessions")
            arms[arm].update(got)
    k, dn = arms["K"], arms["d1"]
    tasks, excluded = complete_tasks({"K": k, "d1": dn})
    rel = [os.path.relpath(p, DATA_ROOT) for p in sess.values()]
    rk, rdn = records(rel, "K"), records(rel, "lib")
    groups = group_tasks(kinds, tasks)
    out += ["", "## Data", f"tasks complete {len(tasks)} (comparison {len(groups['comparison'])}, count_one "
                           f"{len(groups['count_one'])}); excluded {excluded or 'none'}"]
    # ---- steps 3-4: tests
    res = {TESTS[0]: sa.compare(dn, k, groups["comparison"]), TESTS[1]: sa.compare(dn, k, tasks)}
    rej = lca.holm({n: v["p_exact"] for n, v in res.items()}, ALPHA)
    out += ["", f"## Tests (exact sign-flip per task; Holm over the two at {ALPHA})",
            f"fully correct points: comparison tasks K {sa.fc_points(k, groups['comparison'])}, d1 "
            f"{sa.fc_points(dn, groups['comparison'])}; all tasks K {sa.fc_points(k, tasks)}, d1 {sa.fc_points(dn, tasks)}"]
    for n in TESTS:
        v = res[n]
        out.append(f"{n}: {v['effect_fc_points']:+.1f} points, {v['tasks_up']} up / {v['tasks_down']} down / "
                   f"{v['tasks_tied']} tied, exact p = {v['p_exact']:.6f}, Holm rejected (1 = yes) {rej[n]}; mean score "
                   f"{v['effect_mean_score_points']:+.1f} -> {reading(n, v, rej[n])}")
    d, why = decide(res[PRIMARY], rej[PRIMARY])
    out += [f"DECISION {d} ({why})", KB_MDE_NOTE]
    # ---- step 5: secondary measures (cost)
    out += ["", "## Secondary measures (cost; no test)"]
    for name, rec in (("K", rk), ("d1", rdn)):
        rs = [rec[key] for key in rec if key[0] in tasks]
        out.append(f"{name}: completed sub-calls per run {json.dumps(sra.dist([x['n_calls'] for x in rs]))}; sub-call "
                   f"tokens per run {json.dumps(sra.dist([x['sub_tokens'] for x in rs]))}")
    # ---- step 6: descriptive
    out += ["", "## Descriptive (no decision)"]
    v = sa.compare(dn, k, groups["count_one"])
    out.append(f"K - d1 on the count_one tasks ({len(groups['count_one'])}; descriptive, no Holm, no decision): "
               f"{v['effect_fc_points']:+.1f} points, {v['tasks_up']} up / {v['tasks_down']} down / {v['tasks_tied']} tied, "
               f"exact p = {v['p_exact']:.6f}")
    out.append(f"reference, version 26's d1 (another session) on the same tasks: fully correct {sa.fc_points(d1, tasks)} "
               f"points (comparison {sa.fc_points(d1, groups['comparison'])})")
    for name, rec, rr in (("K", rk, k), ("d1", rdn, dn)):
        rs = [rec[key] for key in rec if key[0] in tasks]
        nbs = [n for x in rs for n in x["numbered"]]
        n_nb, n_pq = sum(bool(x["numbered"]) for x in rs), sum(x["kinds"]["per_question"] > 0 for x in rs)
        n_none = sum(x["n_calls"] == 0 for x in rs)
        out.append(f"{name}: format use: runs with >= 1 numbered batch {n_nb} of {len(rs)} ({pct(n_nb, len(rs))}%), "
                   f"runs with >= 1 single-question sub-call {n_pq} of {len(rs)} ({pct(n_pq, len(rs))}%), runs without a "
                   f"completed sub-call {n_none} of {len(rs)} ({pct(n_none, len(rs))}%); numbered batches per run "
                   f"{json.dumps(sra.dist([len(x['numbered']) for x in rs]))}")
        out.append(f"{name}: completed sub-calls per run {json.dumps(sra.dist([x['n_calls'] for x in rs]))}; numbered "
                   f"batch sizes (items: batches) {json.dumps(dict(sorted(Counter(nbs).items())))}")
        q1 = [p for x in rs for p in x["q1"] if p[1] is not None]
        al = [sum(x["aligned"][kk][i] for x in rs for kk in ("per_chunk", "whole_context")) for i in range(4)]
        pairs = []
        for key in rec:
            if key[0] not in tasks:
                continue
            T = ctx[key[0]]["T"]
            pairs += [(T.gold[q].lower(), lab) for q, lab in rec[key]["pr_all"].items()
                      if lab is not None and T.gold.get(q) is not None]
        out.append(f"{name}: runs {len(rs)}; strategies {json.dumps(dict(sorted(Counter(x['strategy'] for x in rs).items())))}; "
                   f"runs with numbered batches {sum(bool(x['numbered']) for x in rs)}, numbered batches {len(nbs)} "
                   f"(of exactly 10 items {sum(n == 10 for n in nbs)}); single-question labels parsed {len(q1)}, accuracy "
                   f"{round(100 * sum(g == l for g, l in q1) / len(q1), 1) if q1 else 'n/a'}%; aligned line labels "
                   f"{al[2]}, accuracy {round(100 * al[3] / al[2], 1) if al[2] else 'n/a'}%")
        out.append(f"{name}: signed net count error per label index over (run, question) labels (judged - gold): "
                   f"{signed_errors(pairs, labels)}")
        by = defaultdict(list)
        for t in tasks:
            by[str(rows[t]["task"]).split(".")[-1]] += [rr[(t, s)]["score"] == 1.0 for s in sa.SEEDS]
        out.append(f"{name}: fully correct % by question type " + json.dumps(
            {ty: round(100 * sum(v) / len(v), 1) for ty, v in sorted(by.items())}))
        out.append(f"{name}: process {json.dumps(sa.process(rr, tasks))}")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(labels), {q for x in ctx.values() for q in x["T"].questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--s1", default=os.path.join(DATA_ROOT, "outputs/kb/kb/results.jsonl"))
    ap.add_argument("--s2", default=os.path.join(DATA_ROOT, "outputs/kb2/kb2/results.jsonl"))
    ap.add_argument("--out", default="")
    ap.add_argument("--self-check-only", action="store_true")
    a = ap.parse_args(argv)
    if not a.self_check_only:
        if not a.out:
            print("FAIL: --out is required", file=sys.stderr)
            return 2
        if os.path.exists(a.out):
            print("FAIL: --out exists (the analysis runs once)", file=sys.stderr)
            return 2
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    if not a.self_check_only:
        with open(a.out, "w") as f:
            f.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
