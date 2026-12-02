"""Analysis of "Labelling helper in the REPL" (option A; registered 2026-12-02; docs/gap1-go-stop-rules.md, "Labelling
helper in the REPL"). Runs once, after the session; prints aggregates only (no context lines, questions, label names,
answers, prompts or model text).

Arms: H (the d1 prompt + one paragraph, and the REPL global label_lines; the new session, output lh/) against d1 (arm
"lib", version 26's prompt) = the d1 runs of versions 27/28 (outputs/kb, outputs/kb2; another session; their results were
known when this rule was fixed, the H results were not).
Tests: per task fully correct summed over the 4 seeds; exact two-sided sign-flip test (tools/stepa_analysis.compare);
intention to treat (every run of each arm).
  PRIMARY   "H - d1 (comparison)" on the 24 comparison tasks (compare_two + argmax + argmin);
  SECONDARY "H - d1 (all)" on all complete tasks; Holm over the two at ALPHA (tools/label_check_analysis.holm).
  GO iff the primary test is rejected under Holm with H above d1; else STOP.
Data rule: a task enters a test only with all 4 seeds of both arms (status other than skipped); excluded tasks listed.
Session-drift check (descriptive, not a gate): the 10 d1 runs of the H session (tools/lh_build.LH_D1_SAMPLE) against the
d1 runs of versions 27/28 of the same (task, seed): runs with the same fully correct status.
Descriptive (no decision): label_lines use (runs with a call, calls per run, items, None share, refused calls, error
replies); completed sub-calls and sub-call tokens per run (median, mean, p10, p90, max) per arm; fully correct by
question type per arm; main strategy per arm and group (tools/kb_root_behaviour.main_strategy, with the group
"label_lines" first: a run whose label_lines calls hold >= 1 item); H - d1 on count_one; process measures.
Self-checks (stop on failure, exit 2, nothing written): pinned files; version 26 reproduced (tools/kb_analysis.py
--self-check-only path, unchanged); the d1 runs of versions 27/28 reproduce their recorded totals (fully correct 61 of
160, comparison 47 of 96) and equal version 26's d1 in 158 of 160 runs (fully correct status).
Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/lh_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --h outputs/lh/lh/results.jsonl --out outputs/lh_analysis.txt      [--self-check-only]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # registered values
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
REF = {"fc": 61, "fc_comparison": 47, "same_as_v26": 158}
ALPHA = 0.05
TESTS = ("H - d1 (comparison)", "H - d1 (all)")
GROUPS = ("comparison", "count_one", "label_independent")
MAIN = ("label_lines", "numbered_batches", "per_question", "passages", "self_labelled", "no_subcall", "other")
READINGS = {("H - d1 (comparison)", "up"): "INCREASE on the comparison tasks",
            ("H - d1 (comparison)", "down"): "DECREASE on the comparison tasks",
            ("H - d1 (comparison)", "none"): "NOT DETECTED on the comparison tasks: no difference >= the MDE (not 'no effect')",
            ("H - d1 (all)", "up"): "INCREASE on all tasks", ("H - d1 (all)", "down"): "DECREASE on all tasks",
            ("H - d1 (all)", "none"): "NOT DETECTED on all tasks: no difference >= the MDE (not 'no effect')"}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: tools/test_lh.py)
def decide(primary, rejected):
    if not rejected:
        return "STOP", "primary test not rejected under Holm"
    if primary["effect_fc_points"] <= 0:
        return "STOP", "primary test rejected with H below d1"
    return "GO", "primary test rejected under Holm with H above d1"


def helper_use(rows):
    items = sum(r.get("label_lines_items", 0) for r in rows)
    none = sum(r.get("label_lines_none_items", 0) for r in rows)
    return {"runs": len(rows), "runs_with_call": sum(r.get("label_lines_calls", 0) > 0 for r in rows), "items": items,
            "none_items": none, "none_share_pct": round(100 * none / items, 1) if items else None}


def helper_errors(rows):
    return {"refused_calls": sum(r.get("label_lines_refused", 0) for r in rows),
            "runs_with_refused_call": sum(r.get("label_lines_refused", 0) > 0 for r in rows),
            "error_replies": sum(r.get("label_lines_error_replies", 0) for r in rows),
            "runs_with_error_reply": sum(r.get("label_lines_error_replies", 0) > 0 for r in rows)}


def main_with_helper(row, base_main):
    """'label_lines' if the run's label_lines calls held >= 1 item, else the kb_root_behaviour main strategy."""
    return "label_lines" if row.get("label_lines_items", 0) > 0 else base_main


def drift(sample_rows, ref_rows):
    """(pairs found, pairs with the same fully correct status) of the in-session d1 sample against versions 27/28."""
    found = [k for k in sample_rows if k in ref_rows]
    return len(found), sum((sample_rows[k]["score"] == 1.0) == (ref_rows[k]["score"] == 1.0) for k in found)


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
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    try:  # step 1: version 26 reproduced (kb_analysis self-check path, unchanged)
        v26 = ka.run(argparse.Namespace(shards=a.shards, self_check_only=True, s1=None, s2=None))
    except ka.Fail as e:
        raise Fail(f"kb_analysis self-check: {e}")
    out = ["Labelling helper in the REPL (H - d1), option A: H from the new session, d1 from versions 27/28", "",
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
                                  "answer_type"], filters=[("id", "in", [int(t.split("_")[1]) for t in tasks40])]).to_pylist()}
    labels = sorted(l.lower() for l in r.oracle_label_set(paths[ka.SHARD], "trec_coarse"))
    kinds = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], labels)["kind"] for t in tasks40}
    group = {t: "comparison" if kinds[t] in ka.COMPARISON else kinds[t] for t in tasks40}
    comp40 = [t for t in tasks40 if group[t] == "comparison"]
    fc = lambda rr, ts: sum(rr[(t, s)]["score"] == 1.0 for t in ts for s in sa.SEEDS)
    same = sum((d1[k]["score"] == 1.0) == (v26_d1[k]["score"] == 1.0) for k in d1 if k in v26_d1)
    if (fc(d1, tasks40), fc(d1, comp40), same) != (REF["fc"], REF["fc_comparison"], REF["same_as_v26"]):
        raise Fail("self-check: the d1 runs of versions 27/28 do not reproduce their recorded totals")
    want_sample = lhb.lh_sample({int(t.split("_")[1]): k for t, k in kinds.items()})
    if want_sample != lhb.LH_D1_SAMPLE:
        raise Fail("self-check: the d1 sample recomputed from the shard differs from tools/lh_build.LH_D1_SAMPLE")
    out.append(f"d1 of versions 27/28: fully correct {fc(d1, tasks40)} of 160 (comparison {fc(d1, comp40)} of 96); same fully "
               f"correct status as version 26's d1 in {same} of 160 runs: reproduced")
    out.append("d1 sample recomputed from the shard equals tools/lh_build.LH_D1_SAMPLE (10 pairs, 2 per question type)")
    if a.self_check_only:
        out.append("SELF-CHECK-ONLY: no row of the H session read")
        return "\n".join(out)
    # step 2: data
    h, _ = sa.read(os.path.join(ROOT, a.h), "1", "H")
    samp, _ = sa.read(os.path.join(ROOT, a.h), "1", "lib")
    tasks, excluded = ka.complete_tasks({"H": h, "d1": d1})
    comp = [t for t in tasks if group[t] == "comparison"]
    c1 = [t for t in tasks if group[t] == "count_one"]
    out += ["", "## Data", f"tasks complete {len(tasks)} (comparison {len(comp)}, count_one {len(c1)}); excluded "
            f"{excluded or 'none'}; d1 = versions 27/28 (another session)"]
    # step 3: tests
    res = {TESTS[0]: sa.compare(d1, h, comp), TESTS[1]: sa.compare(d1, h, tasks)}
    rej = lca.holm({n: v["p_exact"] for n, v in res.items()}, ALPHA)
    out += ["", f"## Tests (exact sign-flip per task; Holm over the two at {ALPHA})",
            f"fully correct: comparison H {fc(h, comp)} / d1 {fc(d1, comp)} of {4 * len(comp)}; all H {fc(h, tasks)} / d1 "
            f"{fc(d1, tasks)} of {4 * len(tasks)}"]
    for n, ts in zip(TESTS, (comp, tasks)):
        v = res[n]
        rd = READINGS[(n, "none" if not rej[n] else "up" if v["effect_fc_points"] > 0 else "down")]
        dd = fc(h, ts) - fc(d1, ts)
        out.append(f"{n}: {100 * dd / (4 * len(ts)):+.4f} points (= {dd} / {4 * len(ts)} runs), {v['tasks_up']} up / "
                   f"{v['tasks_down']} down / {v['tasks_tied']} tied, exact p = {v['p_exact']:.6f}, Holm rejected (1 = yes) "
                   f"{rej[n]} -> {rd}")
    d, why = decide(res[TESTS[0]], rej[TESTS[0]])
    out.append(f"DECISION {d} ({why})")
    # step 4: session drift (descriptive)
    n_found, n_same = drift(samp, d1)
    sample_keys = {(f"oolong_{t}", str(s)) for t, s in lhb.LH_D1_SAMPLE}
    out += ["", "## Session drift (descriptive, not a gate)",
            f"d1 sample in the H session: {len(samp)} runs ({len(set(samp) & sample_keys)} of the 10 sampled pairs); same fully "
            f"correct status as versions 27/28 in {n_same} of {n_found}"]
    # step 5: descriptive
    out += ["", "## Descriptive (no decision)"]
    v = sa.compare(d1, h, c1)
    out.append(f"H - d1 on count_one ({len(c1)} tasks; no Holm): {v['effect_fc_points']:+.4f} points, {v['tasks_up']} / "
               f"{v['tasks_down']} / {v['tasks_tied']}, exact p = {v['p_exact']:.6f}")
    hrows = [h[k] for k in h if k[0] in tasks]
    out.append("H: label_lines use " + json.dumps(helper_use(hrows)) + "; calls per run "
               + json.dumps({**sra.dist([x.get("label_lines_calls", 0) for x in hrows]),
                             "mean": mean([x.get("label_lines_calls", 0) for x in hrows])})
               + "; errors " + json.dumps(helper_errors(hrows)))
    ctx = {}
    for t in tasks:
        T = r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"])
        allq = {l.split(da.MARK, 1)[1].strip() for l in rows[t]["context_window_text"].splitlines() if da.MARK in l} - {""}
        ctx[t] = {"T": T, "allq": allq, "labels": labels, "nq": len(T.questions)}
    for name, arm, files in (("H", "H", [a.h]), ("d1", "lib", KB_FILES)):
        nc, tk, mains = [], [], []
        for p in files:
            base = os.path.dirname(os.path.join(ROOT, p))
            for line in open(os.path.join(ROOT, p)):
                x = json.loads(line)
                if x.get("depth") != 1 or x.get("arm") != arm or str(x["task_id"]) not in tasks:
                    continue
                t = str(x["task_id"])
                traj = os.path.join(base, "trajectories", x["run_id"])
                calls = sra.traj_calls(traj, strat.cov) or []
                nc.append(len(calls))
                tk.append(ka.subcall_tokens(calls))
                dec = da.process_run({"task": t, "seed": str(x["seed"]), "row": x, "traj": traj}, ctx[t], sra, strat,
                                     strat.cov, False)
                T, allq = ctx[t]["T"], ctx[t]["allq"]
                n_nb = sum(ka.is_numbered_batch(T.prompt_text(c.get("prompt")), T.hits, T.questions, allq, da.item_lines)[0]
                           for c in calls if len(T.hits(T.prompt_text(c.get("prompt")))) >= 2)
                codes = "\n".join(cb.get("code") or "" for it in strat.cov.traj_lines(traj)[1:] for cb in it.get("code_blocks") or [])
                selfl = dec["strategy"].startswith("iv_") and len(kr.quoted_labels(codes, labels)) >= 2
                mains.append((group[t], x["score"] == 1.0, main_with_helper(x, kr.main_strategy(dec["strategy"], n_nb, selfl))))
        out.append(f"{name}: completed sub-calls per run {json.dumps({**sra.dist(nc), 'mean': mean(nc)})}; sub-call tokens "
                   f"per run {json.dumps({**sra.dist(tk), 'mean': mean(tk)})}")
        rr = h if name == "H" else d1
        by = defaultdict(list)
        for t in tasks:
            by[str(rows[t]["task"]).split(".")[-1]] += [rr[(t, s)]["score"] == 1.0 for s in sa.SEEDS]
        out.append(f"{name}: fully correct % by question type " + json.dumps(
            {ty: round(100 * sum(x) / len(x), 1) for ty, x in sorted(by.items())}))
        for g in GROUPS + ("all",):
            ms = [m for m in mains if g == "all" or m[0] == g]
            out.append(f"{name} main strategy {g}: " + "; ".join(
                f"{k} {sum(m[2] == k for m in ms)} (fc {sum(m[1] for m in ms if m[2] == k)})" for k in MAIN))
        out.append(f"{name}: process {json.dumps(sa.process(rr, tasks))}")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(labels), {q for x in ctx.values() for q in x["T"].questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--h", default="outputs/lh/lh/results.jsonl")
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
