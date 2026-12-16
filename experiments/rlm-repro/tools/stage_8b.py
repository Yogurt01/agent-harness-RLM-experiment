"""8B root (descriptive): stage diagnosis of the stored Qwen3-8B depth-1 runs beside the 4B depth-1 runs on the same tasks
(docs/stage-diagnosis-scheme.md, section "8B root (descriptive)"). Offline, no model, no network; no test, no p-value.
Uses the existing tools unchanged, pinned by sha256: tools/stage_followup1.py (which pins tools/stage_validation.py,
which pins tools/stage_diagnosis.py). Only their functions are called: make_task, load_run, diagnose, summarize
(stage_diagnosis) and per_run, summarize (stage_followup1). No detector, rule or definition is changed.
Sets (depth 1, arm "lib", rows skipped by the budget excluded, first copy of a (task, seed) kept; as stage_diagnosis.run):
  8B         outputs/m8b2_s{1,2,3}/m8b2 (versions 22-24, second model (c'); root and sub-calls Qwen3-8B)
  S1_16K     stage_diagnosis.SETS["S1_16K"] (versions 27/28; Qwen3-4B-Instruct-2507)  -- primary 4B comparison
  stepA_16K  stage_diagnosis.SETS["stepA_16K"] (version 7; Qwen3-4B-Instruct-2507)   -- secondary 4B comparison
Only tasks with runs in all three sets are used (else exit 2 if a set has a task the others lack: listed by count).
Checks (else exit 2, no output): the 4B summaries reproduce the stored outputs (outputs/stage_diagnosis.json for S1_16K
and stepA_16K; outputs/stage_followup1.json for S1_16K); output scan for label names and questions.
Per set: stage_diagnosis.summarize (tool-correctness stages, coverage mean, sub-call counts, sub-call label accuracy);
stage_followup1.summarize (registered-score stages and flags, W0-W3 with accuracy, runs without a sub-call and causes);
plus, over all rows of the set: OOLONG official score (mean of the registered score x 100), fully correct share,
completed and attempted sub-calls (rows), status counts.
Guard: while RUN is False the script exits 3 before reading any file. The run file differs from the committed file only
in the line `RUN = False` -> `RUN = True`.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/stage_8b.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --out outputs/stage_8b.json
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
RUN = False
FU_SHA = "4c79c70a5770f9422351f6644254e4aecd40fd895e6bec71fba7425f060ea8ef"  # tools/stage_followup1.py
SET_8B = ["outputs/m8b2_s1/m8b2/results.jsonl", "outputs/m8b2_s2/m8b2/results.jsonl", "outputs/m8b2_s3/m8b2/results.jsonl"]
SETS_4B = ("S1_16K", "stepA_16K")
H_FLAGS = ("H_answer_ne_code", "H_plan_as_answer", "H_repeat_phase", "H_default_answer", "H_out_of_turns", "H_truncated")


class Fail(Exception):
    pass


def load_fu(path=os.path.join(HERE, "stage_followup1.py")):
    if hashlib.sha256(open(path, "rb").read()).hexdigest() != FU_SHA:
        raise Fail("tools/stage_followup1.py differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader("stage_followup1", path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("stage_followup1", loader))
    loader.exec_module(m)
    return m


def select(paths):
    """Rows as stage_diagnosis.run selects them: depth 1, arm lib / None, not skipped_budget, first copy per (task, seed)."""
    rows, seen = [], set()
    for p in paths:
        for r in map(json.loads, (l for l in open(p) if l.strip())):
            if r.get("depth") != 1 or r.get("arm") not in ("lib", None) or r.get("status") == "skipped_budget":
                continue
            k = (str(r["task_id"]), str(r["seed"]))
            if k not in seen:
                seen.add(k)
                rows.append((r, os.path.join(os.path.dirname(p), "trajectories")))
    return rows


def scores(rows):
    s = [r.get("score") if isinstance(r.get("score"), (int, float)) else 0.0 for r, _ in rows]
    return {"runs": len(rows), "official_mean": round(100 * sum(s) / len(s), 3) if s else None,
            "fully_correct": sum(x >= 1.0 for x in s), "fully_correct_share": round(sum(x >= 1.0 for x in s) / len(s), 4) if s else None,
            "subcalls_attempted": sum(r.get("subcalls_attempted") or 0 for r, _ in rows),
            "subcalls_completed": sum(r.get("subcalls_completed") or 0 for r, _ in rows),
            "status": dict(collections.Counter(str(r.get("status")) for r, _ in rows))}


def h_counts(recs):
    return {f: {"all": sum(r["flags"].get(f, False) for r in recs), "wrong": sum(r["flags"].get(f, False) for r in recs if not r["correct"])}
            for f in H_FLAGS}


def run(a):
    import pyarrow.parquet as pq
    fu = load_fu()
    sd = fu.load_sv().load_sd()
    sra = sd.load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sets = {"8B": select([os.path.join(ROOT, p) for p in SET_8B])}
    for name in SETS_4B:
        sets[name] = select([os.path.join(ROOT, p) for p in sd.SETS[name]])
    tasks = {k: {str(r["task_id"]) for r, _ in v} for k, v in sets.items()}
    common = set.intersection(*tasks.values())
    out = {"tasks": {k: len(v) for k, v in tasks.items()}, "common_tasks": len(common),
           "only_in_one_set": {k: len(v - common) for k, v in tasks.items()}}
    if any(out["only_in_one_set"].values()):
        raise Fail(f"sets differ in tasks: {out['only_in_one_set']}")
    ids = sorted({int(t.split("_")[1]) for t in common})
    shard_rows = {}
    for path in sorted(glob.glob(a.shards)):
        for x in pq.read_table(path, columns=["id", "dataset", "context_window_text_with_labels", "question", "task",
                                              "answer_type", "answer"], filters=[("id", "in", ids)]).to_pylist():
            shard_rows[f"oolong_{x['id']}"] = x
    labels_of = {}
    for x in shard_rows.values():
        labels_of.setdefault(x["dataset"], set()).update(g.lower() for *_, g in sra.parse_lines(x["context_window_text_with_labels"], True) if g)
    out["sets"] = {}
    for name, rows in sets.items():
        diags, recs, not_diag, no_traj, calls = [], [], 0, 0, []
        for r, tdir in rows:
            x = shard_rows[str(r["task_id"])]
            task = sd.make_task(x, sorted(labels_of[x["dataset"]]), sra)
            rn = sd.load_run(r, tdir)
            if task is None:
                not_diag += 1
            elif rn is None:
                no_traj += 1
            else:
                d = sd.diagnose(rn, task)
                diags.append(d)
                calls.append(d["n_calls"])
                recs.append(fu.per_run(sd, r, task, rn))
        main = {**sd.summarize(diags), "not_diagnosable": not_diag, "no_trajectory": no_traj}
        follow = fu.summarize(recs)
        out["sets"][name] = {"stage_diagnosis": main, "followup1": follow, "h_flags": h_counts(recs),
                             "completed_context_subcalls_per_run": {"sum": sum(calls), "mean": round(statistics.mean(calls), 2) if calls else None,
                                                                    "median": statistics.median(calls) if calls else None},
                             "scores_all_rows": scores(rows),
                             "scores_diagnosable": scores([(r, t) for (r, t) in rows
                                                           if sd.make_task(shard_rows[str(r["task_id"])], sorted(labels_of[shard_rows[str(r["task_id"])]["dataset"]]), sra) is not None])}
    # checks against the stored outputs of the first runs (4B sets)
    stored_sd = json.load(open(os.path.join(ROOT, "outputs", "stage_diagnosis.json")))
    stored_fu = json.load(open(os.path.join(ROOT, "outputs", "stage_followup1.json")))
    for name in SETS_4B:
        if out["sets"][name]["stage_diagnosis"] != stored_sd[name]:
            raise Fail(f"{name}: stage_diagnosis summary differs from outputs/stage_diagnosis.json")
    if out["sets"]["S1_16K"]["followup1"] != stored_fu["sets"]["S1_16K"]:
        raise Fail("S1_16K: follow-up summary differs from outputs/stage_followup1.json")
    out["checks"] = {"stage_diagnosis_4B_reproduced": list(SETS_4B), "followup1_S1_16K_reproduced": True}
    text = json.dumps(out, indent=1, sort_keys=True)
    hits = sra.output_scan(text, set().union(*labels_of.values()), [x["question"] for x in shard_rows.values()])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not RUN:
        print("NOT APPROVED: RUN is False; nothing is read or computed", file=sys.stderr)
        return 3
    try:
        if os.path.exists(a.out):
            raise Fail("--out exists")
        text = run(a)
        open(a.out, "w").write(text + "\n")
        print(text)
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
