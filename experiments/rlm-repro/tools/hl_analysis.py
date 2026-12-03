"""Analysis of "Harness-labelled context" (registered 2026-12-04; docs/gap1-go-stop-rules.md, "Harness-labelled context").
Runs once, after the session; prints aggregates only (no context lines, questions, label names, answers, prompts, replies
or model text).

Arms: HL (the d1 prompt with one data entry in the library's custom-tools section; the REPL context carries a label field
per data line, from the W0 seed-1001 replies of the full-coverage replay; the new session, output hl/) against d1 (arm
"lib", version 26's prompt) = the d1 runs of versions 27/28 (outputs/kb, outputs/kb2; another session; their results were
known when this rule was fixed, the HL results were not).
Reference without a root (offline, no test): the harness-only pipeline (tools/hl_prepare.py: tools/ads_sim.b_all on the
same labels), one answer per task.
Infrastructure rule: every HL row must have hl_label_ok = 1 (its context labelled: 388 data lines, codes matched); any
HL row without it -> INVALID, no test is read.
Tests: per task fully correct summed over the 4 seeds; exact two-sided sign-flip test (tools/stepa_analysis.compare);
intention to treat (every HL run).
  PRIMARY   "HL - d1 (comparison)" on the 24 comparison tasks (compare_two + argmax + argmin);
  SECONDARY "HL - d1 (all)" on all complete tasks; Holm over the two at ALPHA (tools/label_check_analysis.holm).
  GO iff the primary test is rejected under Holm with HL above d1; else STOP.
Data rule: a task enters a test only with all 4 seeds of both arms (status other than skipped); excluded tasks listed.
Session-drift check (descriptive, not a gate): the 10 d1 runs of the HL session (tools/lh_build.LH_D1_SAMPLE) against
the d1 runs of versions 27/28 of the same (task, seed).
Descriptive (no decision): fully correct by question type for d1, HL and harness-only; runs whose answer agrees with
the harness-only answer (the runner's scorer with that answer as gold; per run, on the 24 comparison tasks and on all
40; tasks without a harness answer counted apart), for HL and d1; per run: completed sub-calls and
sub-call tokens of the root, root characters (prompt messages + response per turn; proxy for root tokens), wall time; the harness's labelling cost per
window (W0 seed-1001 requests of the replay); runs whose root code uses the label field (code holding "|| Label" or
"label_field"); main strategy (tools/kb_root_behaviour.main_strategy, with the group "label_field" first); HL - d1 on
count_one; process measures; HL label rows (lines, unknown).
Self-checks (stop on failure, exit 2, nothing written): pinned files; version 26 reproduced (tools/kb_analysis.py
--self-check-only path, unchanged); the d1 runs of versions 27/28 reproduce 61 of 160 (comparison 47 of 96) and equal
version 26's d1 in 158 of 160 runs; the d1 sample recomputed from the shard equals LH_D1_SAMPLE; tools/hl_prepare.py
reproduces the harness-only 18 of 24 comparison tasks (B-all 75.0%) and 1 of 12 count_one; on the tasks where the
harness-only answer equals gold, the agreement measure equals fully correct in every d1 run of versions 27/28.
Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hl_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --hl outputs/hl/hl/results.jsonl --out outputs/hl_analysis.txt      [--self-check-only]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # registered values (2026-12-04)
    "tools/hl_prepare.py": "374b4db77733f55f2d5e217e90433cdd6f7bf1edc16f7aefc68c625a501ba9b0",
    "tools/hl_build.py": "8e5cb64ced3c32e95ad1f98fc583ccbe4cea65ac1f42b177c77fd570faa828ab",
    "tools/kb_analysis.py": "8323e605bf014120a30557809b260efcfcbc363e5ca103cb94a5ee783471e37f",
    "tools/kb_root_behaviour.py": "7728b5bb153aa9e5ccec59b8fa9a18e0bb2e4f2e8cc5d3ddd9a06f28675cfcd0",
    "tools/decomposition_analysis.py": "3ef26562e115bf95ff38655db195f4f5fa12fd0741d6e3b3d0c6d3a9ca3830e0",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
    "tools/lh_build.py": "9e559b809c1f46dd414c346fad546e35f6ca4cf299cf00fcdabc4fcf9554bee5",
}
KB_FILES = ["outputs/kb/kb/results.jsonl", "outputs/kb2/kb2/results.jsonl"]
REPLIES = "outputs/labelcheck/fc/labelcheck/replies.jsonl"
REF = {"fc": 61, "fc_comparison": 47, "same_as_v26": 158}
ALPHA = 0.05
TESTS = ("HL - d1 (comparison)", "HL - d1 (all)")
GROUPS = ("comparison", "count_one", "label_independent")
MAIN = ("label_field", "numbered_batches", "per_question", "passages", "self_labelled", "no_subcall", "other")
FIELD_MARKS = ("|| Label", "label_field")
READINGS = {("HL - d1 (comparison)", "up"): "INCREASE on the comparison tasks",
            ("HL - d1 (comparison)", "down"): "DECREASE on the comparison tasks",
            ("HL - d1 (comparison)", "none"): "NOT DETECTED on the comparison tasks: no difference >= the MDE (not 'no effect')",
            ("HL - d1 (all)", "up"): "INCREASE on all tasks", ("HL - d1 (all)", "down"): "DECREASE on all tasks",
            ("HL - d1 (all)", "none"): "NOT DETECTED on all tasks: no difference >= the MDE (not 'no effect')"}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: tools/test_hl.py)
def decide(primary, rejected):
    if not rejected:
        return "STOP", "primary test not rejected under Holm"
    if primary["effect_fc_points"] <= 0:
        return "STOP", "primary test rejected with HL below d1"
    return "GO", "primary test rejected under Holm with HL above d1"


def infra(rows):
    """(valid, counts) of the HL rows: every row must have hl_label_ok = 1 and status other than infra_error."""
    bad = [r for r in rows if r.get("hl_label_ok") != 1 or r.get("status") == "infra_error"]
    return not bad and bool(rows), {"hl_rows": len(rows), "not_labelled": len(bad),
                                    "lines": sorted({r.get("hl_lines") for r in rows}),
                                    "unknown_per_window": sorted({r.get("hl_unknown") for r in rows})}


def uses_field(code):
    return any(m in (code or "") for m in FIELD_MARKS)


def main_with_field(code, base_main):
    """'label_field' if the run's root code uses the label field, else the kb_root_behaviour main strategy."""
    return "label_field" if uses_field(code) else base_main


def root_chars(iterations):
    """Characters the root read and wrote: per turn, every prompt message plus the response, summed over turns. A proxy
    for root tokens: at depth 1 the row's usage summary merges root and sub-calls under one model name and is
    incomplete, and root calls are not logged per call."""
    n = 0
    for it in iterations:
        for m in it.get("prompt") or []:
            c = m.get("content") if isinstance(m, dict) else m
            n += len(c if isinstance(c, str) else json.dumps(c))
        n += len(it.get("response") or "")
    return n


def drift(sample_rows, ref_rows):
    found = [k for k in sample_rows if k in ref_rows]
    return len(found), sum((sample_rows[k]["score"] == 1.0) == (ref_rows[k]["score"] == 1.0) for k in found)


def agrees(response, h_answer, answer_type, score_fn):
    """True if the root's response would be fully correct if the harness-only answer were the gold answer (the runner's
    oolong_synth_score with that answer); None if the harness-only pipeline has no answer (tie or label_independent)."""
    if h_answer is None:
        return None
    return score_fn({"answer": repr([h_answer]), "answer_type": answer_type}, response or "") == 1.0


def agreement(runs, groups):
    """runs: [(group, agrees)] -> per scope (comparison, all): runs, runs with a harness answer, runs agreeing."""
    out = {}
    for scope in ("comparison", "all"):
        v = [x for g, x in runs if scope == "all" or g == scope]
        out[scope] = {"runs": len(v), "with_harness_answer": sum(x is not None for x in v), "agree": sum(x is True for x in v)}
    return out


def mean(xs):
    return round(sum(xs) / len(xs), 1) if xs else None


# ---------------------------------------------------------------- analysis
def run(a):
    for rel, h in PINNED.items():
        if hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest() != h:
            raise Fail(f"pinned file changed: {rel}")
    ka = load("kb_analysis", os.path.join(HERE, "kb_analysis.py"))
    kr = load("kb_root_behaviour", os.path.join(HERE, "kb_root_behaviour.py"))
    da = load("decomposition_analysis", os.path.join(HERE, "decomposition_analysis.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    strat = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    lhb = load("lh_build", os.path.join(HERE, "lh_build.py"))
    hp = load("hl_prepare", os.path.join(HERE, "hl_prepare.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    try:  # step 1: version 26 reproduced (kb_analysis self-check path, unchanged)
        v26 = ka.run(argparse.Namespace(shards=a.shards, self_check_only=True, s1=None, s2=None))
    except ka.Fail as e:
        raise Fail(f"kb_analysis self-check: {e}")
    try:
        P = hp.prepare(a.shards, os.path.join(ROOT, REPLIES))
    except hp.Fail as e:
        raise Fail(f"hl_prepare: {e}")
    out = ["Harness-labelled context (HL - d1): HL from the new session, d1 from versions 27/28", "",
           "## Self-checks", *[l for l in v26.splitlines() if l and not l.startswith(("Keyed", "##", "SELF-CHECK"))]]
    import pyarrow.parquet as pq
    paths = sra.load_shards(a.shards)
    v26_d1, _ = sa.read(os.path.join(ROOT, ka.D1_FILE), "1", "lib")
    d1 = {}
    for p in KB_FILES:
        got, _ = sa.read(os.path.join(ROOT, p), "1", "lib")
        d1.update(got)
    tasks40 = sorted({t for t, _ in v26_d1})
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        paths[ka.SHARD], columns=["id", "context_window_text", "context_window_text_with_labels", "task", "question",
                                  "answer_type", "answer"], filters=[("id", "in", [int(t.split("_")[1]) for t in tasks40])]).to_pylist()}
    labels = sorted(l.lower() for l in r.oracle_label_set(paths[ka.SHARD], "trec_coarse"))
    kinds = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], labels)["kind"] for t in tasks40}
    group = {t: "comparison" if kinds[t] in ka.COMPARISON else kinds[t] for t in tasks40}
    comp40 = [t for t in tasks40 if group[t] == "comparison"]
    fc = lambda rr, ts: sum(rr[(t, s)]["score"] == 1.0 for t in ts for s in sa.SEEDS)
    same = sum((d1[k]["score"] == 1.0) == (v26_d1[k]["score"] == 1.0) for k in d1 if k in v26_d1)
    if (fc(d1, tasks40), fc(d1, comp40), same) != (REF["fc"], REF["fc_comparison"], REF["same_as_v26"]):
        raise Fail("self-check: the d1 runs of versions 27/28 do not reproduce their recorded totals")
    if lhb.lh_sample({int(t.split("_")[1]): k for t, k in kinds.items()}) != lhb.LH_D1_SAMPLE:
        raise Fail("self-check: the d1 sample recomputed from the shard differs from tools/lh_build.LH_D1_SAMPLE")
    ho = P["harness_only"]
    out.append(f"d1 of versions 27/28: fully correct {fc(d1, tasks40)} of 160 (comparison {fc(d1, comp40)} of 96); same fully "
               f"correct status as version 26's d1 in {same} of 160 runs: reproduced")
    out.append("d1 sample recomputed from the shard equals tools/lh_build.LH_D1_SAMPLE (10 pairs, 2 per question type)")
    out.append(f"harness-only (tools/hl_prepare.py): comparison {ho['group:comparison']['correct']} of 24, count_one "
               f"{ho['group:count_one'].get('correct', 0)} of 12: reproduced")
    h_ans = P["_answers"]
    gold_n = {t: sra.norm_answer(rows[t]["answer"]) for t in tasks40}
    same_gold = {t for t in tasks40 if h_ans.get(t) is not None and h_ans[t] == gold_n[t]}
    chk = []
    for p in KB_FILES:
        for line in open(os.path.join(ROOT, p)):
            x = json.loads(line)
            if x.get("depth") == 1 and x.get("arm") == "lib" and str(x["task_id"]) in same_gold:
                t = str(x["task_id"])
                chk.append(agrees(x.get("response"), h_ans[t], rows[t]["answer_type"], r.oolong_synth_score) == (x.get("score") == 1.0))
    if not chk or not all(chk):
        raise Fail("self-check: agreement with the harness-only answer differs from fully correct where the two answers equal gold")
    out.append(f"agreement measure: on the {len(same_gold)} tasks where the harness-only answer equals gold, agreement equals "
               f"fully correct in {sum(chk)} of {len(chk)} d1 runs of versions 27/28: checked")
    if a.self_check_only:
        out.append("SELF-CHECK-ONLY: no row of the HL session read")
        return "\n".join(out)
    # step 2: infrastructure and data
    raw = [json.loads(l) for l in open(os.path.join(ROOT, a.hl))]
    hl_raw = [x for x in raw if x.get("arm") == "HL" and x.get("status") != "skipped_budget"]
    valid, ic = infra(hl_raw)
    out += ["", "## Infrastructure", json.dumps(ic)]
    if not valid:
        out.append("INVALID: an HL run without a labelled context (no test read)")
        return "\n".join(out)
    hl, _ = sa.read(os.path.join(ROOT, a.hl), "1", "HL")
    samp, _ = sa.read(os.path.join(ROOT, a.hl), "1", "lib")
    tasks, excluded = ka.complete_tasks({"HL": hl, "d1": d1})
    comp = [t for t in tasks if group[t] == "comparison"]
    c1 = [t for t in tasks if group[t] == "count_one"]
    out += ["", "## Data", f"tasks complete {len(tasks)} (comparison {len(comp)}, count_one {len(c1)}); excluded "
            f"{excluded or 'none'}; d1 = versions 27/28 (another session)"]
    # step 3: tests
    res = {TESTS[0]: sa.compare(d1, hl, comp), TESTS[1]: sa.compare(d1, hl, tasks)}
    rej = lca.holm({n: v["p_exact"] for n, v in res.items()}, ALPHA)
    out += ["", f"## Tests (exact sign-flip per task; Holm over the two at {ALPHA})",
            f"fully correct: comparison HL {fc(hl, comp)} / d1 {fc(d1, comp)} of {4 * len(comp)}; all HL {fc(hl, tasks)} / d1 "
            f"{fc(d1, tasks)} of {4 * len(tasks)}"]
    for n, ts in zip(TESTS, (comp, tasks)):
        v = res[n]
        rd = READINGS[(n, "none" if not rej[n] else "up" if v["effect_fc_points"] > 0 else "down")]
        dd = fc(hl, ts) - fc(d1, ts)
        out.append(f"{n}: {100 * dd / (4 * len(ts)):+.4f} points (= {dd} / {4 * len(ts)} runs), {v['tasks_up']} up / "
                   f"{v['tasks_down']} down / {v['tasks_tied']} tied, exact p = {v['p_exact']:.6f}, Holm rejected (1 = yes) "
                   f"{rej[n]} -> {rd}")
    d, why = decide(res[TESTS[0]], rej[TESTS[0]])
    out.append(f"DECISION {d} ({why})")
    # step 4: session drift (descriptive)
    n_found, n_same = drift(samp, d1)
    out += ["", "## Session drift (descriptive, not a gate)",
            f"d1 sample in the HL session: {len(samp)} runs; same fully correct status as versions 27/28 in {n_same} of {n_found}"]
    # step 5: descriptive
    out += ["", "## Descriptive (no decision)"]
    v = sa.compare(d1, hl, c1)
    out.append(f"HL - d1 on count_one ({len(c1)} tasks; no Holm): {v['effect_fc_points']:+.4f} points, {v['tasks_up']} / "
               f"{v['tasks_down']} / {v['tasks_tied']}, exact p = {v['p_exact']:.6f}")
    by_ty = {"harness-only": {k: round(100 * x.get("correct", 0) / x["tasks"], 1) for k, x in ho.items() if ":" not in k}}
    out.append("harness-only: not covered (label_independent, no rule) " + str(ho.get("kind:label_independent", {}).get("tasks", 0))
               + " tasks; labelling cost per window " + json.dumps([{k: c[k] for k in ("window", "requests", "completion_tokens",
                                                                                      "prompt_chars", "unknown")} for c in P["coverage"]]))
    ctx = {}
    for t in tasks:
        T = r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"])
        allq = {l.split(da.MARK, 1)[1].strip() for l in rows[t]["context_window_text"].splitlines() if da.MARK in l} - {""}
        ctx[t] = {"T": T, "allq": allq, "labels": labels, "nq": len(T.questions)}
    agree_out = {}
    for name, arm, files in (("HL", "HL", [a.hl]), ("d1", "lib", KB_FILES)):
        nc, tk, rt, wall, mains, field, ag = [], [], [], [], [], 0, []
        for p in files:
            base = os.path.dirname(os.path.join(ROOT, p))
            for line in open(os.path.join(ROOT, p)):
                x = json.loads(line)
                if x.get("depth") != 1 or x.get("arm") != arm or str(x["task_id"]) not in tasks or x.get("status") == "skipped_budget":
                    continue
                t = str(x["task_id"])
                traj = os.path.join(base, "trajectories", x["run_id"])
                calls = sra.traj_calls(traj, strat.cov) or []
                nc.append(len(calls))
                tk.append(ka.subcall_tokens(calls))
                rt.append(root_chars([it for it in strat.cov.traj_lines(traj)[1:] if isinstance(it, dict)]))
                wall.append(x.get("wall_secs") or 0.0)
                ag.append((group[t], agrees(x.get("response"), h_ans.get(t), rows[t]["answer_type"], r.oolong_synth_score)))
                dec = da.process_run({"task": t, "seed": str(x["seed"]), "row": x, "traj": traj}, ctx[t], sra, strat,
                                     strat.cov, False)
                T, allq = ctx[t]["T"], ctx[t]["allq"]
                n_nb = sum(ka.is_numbered_batch(T.prompt_text(c.get("prompt")), T.hits, T.questions, allq, da.item_lines)[0]
                           for c in calls if len(T.hits(T.prompt_text(c.get("prompt")))) >= 2)
                codes = "\n".join(cb.get("code") or "" for it in strat.cov.traj_lines(traj)[1:] for cb in it.get("code_blocks") or [])
                field += uses_field(codes)
                selfl = dec["strategy"].startswith("iv_") and len(kr.quoted_labels(codes, labels)) >= 2
                mains.append((group[t], x["score"] == 1.0, main_with_field(codes, kr.main_strategy(dec["strategy"], n_nb, selfl))))
        out.append(f"{name}: runs {len(nc)}; runs whose root code uses the label field {field}; completed sub-calls per run "
                   f"{json.dumps({**sra.dist(nc), 'mean': mean(nc)})}; sub-call tokens per run "
                   f"{json.dumps({**sra.dist(tk), 'mean': mean(tk)})}; root characters per run {json.dumps({**sra.dist(rt), 'mean': mean(rt)})}; "
                   f"wall seconds per run {json.dumps({**sra.dist(wall), 'mean': mean(wall)})}")
        rr = hl if name == "HL" else d1
        by = defaultdict(list)
        for t in tasks:
            by[str(rows[t]["task"]).split(".")[-1]] += [rr[(t, s)]["score"] == 1.0 for s in sa.SEEDS]
        by_ty[name] = {ty: round(100 * sum(x) / len(x), 1) for ty, x in sorted(by.items())}
        for g in GROUPS + ("all",):
            ms = [m for m in mains if g == "all" or m[0] == g]
            out.append(f"{name} main strategy {g}: " + "; ".join(
                f"{k} {sum(m[2] == k for m in ms)} (fc {sum(m[1] for m in ms if m[2] == k)})" for k in MAIN))
        out.append(f"{name}: process {json.dumps(sa.process(rr, tasks))}")
        agree_out[name] = agreement(ag, GROUPS)
    for name in ("d1", "HL"):
        out.append(f"runs whose answer agrees with the harness-only answer (scored as if it were gold), {name}: "
                   + json.dumps(agree_out[name]))
    for name in ("d1", "HL", "harness-only"):
        out.append(f"fully correct % by question type, {name}: " + json.dumps(by_ty[name]))
    text = "\n".join(out)
    hits = sra.output_scan(text, set(labels), {q for x in ctx.values() for q in x["T"].questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--hl", default="outputs/hl/hl/results.jsonl")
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
