"""Analysis of "Helper compliance pilot" (registered 2026-12-03; docs/gap1-go-stop-rules.md, "Helper compliance
pilot"). Runs once, after the session; prints aggregates only (no context lines, questions, label names, answers, prompts
or model text).

Arm H2 (the library's default depth-1 prompt with label_lines in its custom-tools section, and the bound REPL helper;
the new session, output hc/) on the 24 comparison tasks x seed 1. No test of fully correct.
Infrastructure rule: the pilot is read only if all 24 registered run ids are present, none skipped, and every run has
label_lines_present = 1 (the runner's presence check); else INVALID (infrastructure), no gate reading.
GATE (pre-registered): runs with >= 1 call of label_lines (label_lines_calls >= 1, refused calls included)
  >= 12 of 24 -> PROPOSE A FULL RUN (it needs its own registration and approval);
  <  12 of 24 -> STOP THIS DIRECTION (report back).
Descriptive (no decision): runs with a call and with a call that held >= 1 item; calls per run; items and the share
returned as None; the helper's errors (refused calls, error replies); main strategy (tools/kb_root_behaviour rules, with
"label_lines" first, as tools/lh_analysis.py); completed sub-calls and sub-call tokens per run; fully correct H2 against
the seed-1 d1 runs of versions 27/28 on the same tasks (another session; counts only); process measures.
Self-checks (stop on failure, exit 2, nothing written): pinned files; HC_TASKS recomputed from the shard (the comparison
tasks of h40: compare_two 21, argmax 1, argmin 2); the seed-1 d1 runs of versions 27/28 on these tasks reproduce
REF_D1_S1 fully correct; the seed-1 H runs of version 29 on these tasks hold 0 label_lines calls.
Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hc_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --h2 outputs/hc/hc/results.jsonl --out outputs/hc_analysis.txt      [--self-check-only]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # registered values (2026-12-03)
    "tools/hc_build.py": "e4a061bdb2296d0658245e71859c40603c95fdb325be6ab8308c3846343166b6",
    "tools/lh_analysis.py": "052b5656cfb96e0cab605c982ca487c3fb283a134b245a48b930c4c8360fd1c3",
    "tools/lh_build.py": "9e559b809c1f46dd414c346fad546e35f6ca4cf299cf00fcdabc4fcf9554bee5",
    "tools/kb_analysis.py": "8323e605bf014120a30557809b260efcfcbc363e5ca103cb94a5ee783471e37f",
    "tools/kb_root_behaviour.py": "7728b5bb153aa9e5ccec59b8fa9a18e0bb2e4f2e8cc5d3ddd9a06f28675cfcd0",
    "tools/decomposition_analysis.py": "3ef26562e115bf95ff38655db195f4f5fa12fd0741d6e3b3d0c6d3a9ca3830e0",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
KB_FILES = ["outputs/kb/kb/results.jsonl", "outputs/kb2/kb2/results.jsonl"]
LH_FILE = "outputs/lh/lh/results.jsonl"
GATE_MIN, N_RUNS = 12, 24
REF_D1_S1 = 11  # fully correct of the seed-1 d1 runs of versions 27/28 on the 24 comparison tasks (known data)
KIND_COUNTS = {"argmax": 1, "argmin": 2, "compare_two": 21}
MAIN = ("label_lines", "numbered_batches", "per_question", "passages", "self_labelled", "no_subcall", "other")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: tools/test_hc.py)
def expected_ids(tasks):
    return [f"oolong_{t}_d1_L20000_s1_H2" for t in sorted(tasks)]


def gate(rows, tasks):
    """rows: the H2 rows of the session (any status). Returns (reading, details)."""
    want = expected_ids(tasks)
    ids = [r.get("run_id") for r in rows]
    by = {r["run_id"]: r for r in rows if r.get("run_id") in want}
    det = {"registered": len(want), "missing": sorted(set(want) - set(ids)), "extra": sorted(set(ids) - set(want)),
           "duplicates": sorted(k for k, v in Counter(ids).items() if v > 1),
           "skipped": sorted(k for k, r in by.items() if r.get("status") == "skipped_budget"),
           "helper_missing": sorted(k for k, r in by.items() if r.get("status") != "skipped_budget"
                                    and (r.get("status") == "infra_error" or r.get("label_lines_present") != 1))}
    if any(det[k] for k in ("missing", "extra", "duplicates", "skipped", "helper_missing")):
        return "INVALID (infrastructure): no gate reading", det
    det["runs_with_call"] = sum(by[k].get("label_lines_calls", 0) >= 1 for k in want)
    if det["runs_with_call"] >= GATE_MIN:
        return f"PROPOSE A FULL RUN ({det['runs_with_call']} of {len(want)} runs called label_lines; >= {GATE_MIN})", det
    return f"STOP THIS DIRECTION ({det['runs_with_call']} of {len(want)} runs called label_lines; < {GATE_MIN})", det


def mean(xs):
    return round(sum(xs) / len(xs), 1) if xs else None


# ---------------------------------------------------------------- analysis
def run(a):
    for rel, h in PINNED.items():
        if hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest() != h:
            raise Fail(f"pinned file changed: {rel}")
    la = load("lh_analysis", os.path.join(HERE, "lh_analysis.py"))
    ka = load("kb_analysis", os.path.join(HERE, "kb_analysis.py"))
    kr = load("kb_root_behaviour", os.path.join(HERE, "kb_root_behaviour.py"))
    da = load("decomposition_analysis", os.path.join(HERE, "decomposition_analysis.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    strat = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    hcb = load("hc_build", os.path.join(HERE, "hc_build.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    import pyarrow.parquet as pq
    paths = sra.load_shards(a.shards)
    d1 = {}
    for p in KB_FILES:
        got, _ = sa.read(os.path.join(ROOT, p), "1", "lib")
        d1.update(got)
    tasks40 = sorted({t for t, _ in d1})
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        paths[ka.SHARD], columns=["id", "context_window_text", "context_window_text_with_labels", "task", "question",
                                  "answer_type"], filters=[("id", "in", [int(t.split("_")[1]) for t in tasks40])]).to_pylist()}
    labels = sorted(l.lower() for l in r.oracle_label_set(paths[ka.SHARD], "trec_coarse"))
    kinds = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], labels)["kind"] for t in tasks40}
    comp = [t for t in tasks40 if kinds[t] in ka.COMPARISON]
    if sorted(int(t.split("_")[1]) for t in comp) != sorted(hcb.HC_TASKS) or \
            dict(sorted(Counter(kinds[t] for t in comp).items())) != KIND_COUNTS:
        raise Fail("self-check: HC_TASKS differs from the comparison tasks recomputed from the shard")
    fc_d1 = sum(d1[(t, "1")]["score"] == 1.0 for t in comp)
    if fc_d1 != REF_D1_S1:
        raise Fail("self-check: the seed-1 d1 runs of versions 27/28 do not reproduce REF_D1_S1")
    lh_s1 = [json.loads(l) for l in open(os.path.join(ROOT, LH_FILE))]
    lh_s1 = [x for x in lh_s1 if x.get("arm") == "H" and str(x["task_id"]) in comp and str(x["seed"]) == "1"]
    if len(lh_s1) != N_RUNS or sum(x.get("label_lines_calls", 0) for x in lh_s1) != 0:
        raise Fail("self-check: the seed-1 H runs of version 29 on the comparison tasks are not 24 runs with 0 calls")
    out = ["Helper compliance pilot (arm H2, 24 comparison tasks x seed 1)", "", "## Self-checks",
           f"pinned files: {len(PINNED)} of {len(PINNED)} equal",
           f"HC_TASKS recomputed from the shard: 24 comparison tasks {KIND_COUNTS}: equal",
           f"d1 of versions 27/28, seed 1, these tasks: fully correct {fc_d1} of 24: reproduced",
           "H of version 29, seed 1, these tasks: 24 runs, 0 label_lines calls: reproduced"]
    if a.self_check_only:
        out.append("SELF-CHECK-ONLY: no row of the H2 session read")
        return "\n".join(out)
    raw = [json.loads(l) for l in open(os.path.join(ROOT, a.h2)) if l.strip()]
    h2rows = [x for x in raw if x.get("arm") == "H2" and x.get("depth") == 1]
    reading, det = gate(h2rows, [int(t.split("_")[1]) for t in comp])
    out += ["", "## Data and infrastructure", json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in det.items()}),
            f"other rows in the file: {len(raw) - len(h2rows)}", "", "## GATE", f"GATE {reading}"]
    if reading.startswith("INVALID"):
        return "\n".join(out)
    by = {x["run_id"]: x for x in h2rows}
    hr = [by[k] for k in expected_ids(int(t.split("_")[1]) for t in comp)]
    out += ["", "## Descriptive (no decision)",
            "H2: label_lines use " + json.dumps(la.helper_use(hr)) + "; runs with a call holding >= 1 item "
            + str(sum(x.get("label_lines_items", 0) > 0 for x in hr)) + "; calls per run "
            + json.dumps({**sra.dist([x.get("label_lines_calls", 0) for x in hr]), "mean": mean([x.get("label_lines_calls", 0) for x in hr])})
            + "; errors " + json.dumps(la.helper_errors(hr))]
    ctx = {}
    for t in comp:
        T = r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"])
        allq = {l.split(da.MARK, 1)[1].strip() for l in rows[t]["context_window_text"].splitlines() if da.MARK in l} - {""}
        ctx[t] = {"T": T, "allq": allq, "labels": labels, "nq": len(T.questions)}
    for name, arm, files in (("H2", "H2", [a.h2]), ("d1 (v27/28, seed 1)", "lib", KB_FILES)):
        nc, tk, mains = [], [], []
        for p in files:
            base = os.path.dirname(os.path.join(ROOT, p))
            for line in open(os.path.join(ROOT, p)):
                x = json.loads(line)
                if x.get("depth") != 1 or x.get("arm") != arm or str(x["task_id"]) not in comp or str(x["seed"]) != "1":
                    continue
                t = str(x["task_id"])
                traj = os.path.join(base, "trajectories", x["run_id"])
                calls = sra.traj_calls(traj, strat.cov) or []
                nc.append(len(calls))
                tk.append(ka.subcall_tokens(calls))
                dec = da.process_run({"task": t, "seed": "1", "row": x, "traj": traj}, ctx[t], sra, strat, strat.cov, False)
                T, allq = ctx[t]["T"], ctx[t]["allq"]
                n_nb = sum(ka.is_numbered_batch(T.prompt_text(c.get("prompt")), T.hits, T.questions, allq, da.item_lines)[0]
                           for c in calls if len(T.hits(T.prompt_text(c.get("prompt")))) >= 2)
                codes = "\n".join(cb.get("code") or "" for it in strat.cov.traj_lines(traj)[1:] for cb in it.get("code_blocks") or [])
                selfl = dec["strategy"].startswith("iv_") and len(kr.quoted_labels(codes, labels)) >= 2
                mains.append((x.get("score") == 1.0, la.main_with_helper(x, kr.main_strategy(dec["strategy"], n_nb, selfl)),
                              x.get("status"), x.get("iterations") or 0, x.get("ended_by") == "default_answer"))
        out.append(f"{name}: runs {len(mains)}; fully correct {sum(m[0] for m in mains)}; completed sub-calls per run "
                   f"{json.dumps({**sra.dist(nc), 'mean': mean(nc)})}; sub-call tokens per run {json.dumps({**sra.dist(tk), 'mean': mean(tk)})}")
        out.append(f"{name} main strategy: " + "; ".join(
            f"{k} {sum(m[1] == k for m in mains)} (fc {sum(m[0] for m in mains if m[1] == k)})" for k in MAIN))
        out.append(f"{name}: process " + json.dumps({"status": dict(Counter(m[2] for m in mains)), "mean_turns": mean([m[3] for m in mains]),
                                                      "ran_out_of_turns": sum(m[4] for m in mains)}))
    text = "\n".join(out)
    hits = sra.output_scan(text, set(labels), {q for x in ctx.values() for q in x["T"].questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--h2", default="outputs/hc/hc/results.jsonl")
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
