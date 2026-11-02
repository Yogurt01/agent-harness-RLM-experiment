"""EXPLORATORY follow-up of the noisy-oracle experiment (Kaggle version 14; 2026-11-03), written after the pre-registered
analysis (tools/noisy_analysis.py, outputs/noisy_analysis.txt) was run and seen. No confirmatory claim; no correction for
multiplicity; the confirmatory results are unchanged. Prints AGGREGATES ONLY: counts, points, p-values, answer-type names
and anonymous task indices; never dataset text, gold answers, labels, prompts or replies.

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/noisy_exploratory.py --stepa outputs/stepA/results.jsonl --oracle outputs/oracle/results.jsonl \
        --noisy073 outputs/noisy/noisy073/results.jsonl --noisy090 outputs/noisy/noisy090/results.jsonl

Arms as in tools/noisy_analysis.py: d1 = Step A; noisy073 / noisy090 = the listed noisy rows plus the Step A rows of the
99 unlisted runs (reuse allowed: the determinism check passed); oracle = version 13. Rows are read with
stepa_analysis.read (first executed copy, recorded score whatever the status).
a. Dose-response with mean score (partial credit; points = 100 x mean of the recorded score) next to fully correct, over
   the 40 tasks, the 18 tasks of tools/oracle_secondary_tasks.json and the 51 affected runs of tools/noisy_runs.json;
   adjacent steps d1 -> 0.73 -> 0.90 -> 1 with the exact test (fully correct) and the Monte Carlo test (mean score).
b. The same curve split by the task's answer type (the results field answer_type), over all tasks of the type and over
   the affected runs of the type; per type the steps 0.90 -> 1 and 0.73 -> 1 with the exact test (small groups).
"""
import argparse, importlib.util, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
SEEDS = sa.SEEDS
ARMS = ["d1", "noisy073", "noisy090", "oracle"]


def answer_types(path):
    t = {}
    for line in open(path):
        d = json.loads(line)
        t.setdefault(str(d["task_id"]), str(d.get("answer_type")).replace("ANSWER_TYPE.", ""))
    return t


def key_of(run_id):
    task, rest = run_id.split("_d1_", 1)
    return task, rest.split("_s", 1)[1].split("_", 1)[0]


def curve(A, keys):
    """Fully correct (% of runs) and mean score (points) per arm over the given (task, seed) keys."""
    return {arm: {"fully_correct": round(100 * sum(A[arm][k]["score"] == 1.0 for k in keys) / len(keys), 1),
                  "mean_score": round(100 * sum(A[arm][k]["score"] for k in keys) / len(keys), 1)} for arm in ARMS}


def step(A, a, b, tasks, mc=True):
    c = sa.compare(A[a], A[b], tasks)
    out = {k: (round(v, 6) if isinstance(v, float) else v) for k, v in c.items() if not k.startswith("_")}
    if mc:
        out["p_mean_score_monte_carlo"] = round(sa.mc_p(c["_E"]), 6)
    return out


def main():
    ap = argparse.ArgumentParser()
    for x in ("stepa", "oracle", "noisy073", "noisy090"):
        ap.add_argument(f"--{x}", required=True)
    a = ap.parse_args()
    D1, _ = sa.read(a.stepa, "1", "lib")
    OR, _ = sa.read(a.oracle, "1", "oracle")
    A = {"d1": D1, "oracle": OR}
    for arm in ("noisy073", "noisy090"):
        N, _ = sa.read(getattr(a, arm), "1", arm)
        A[arm] = {**D1, **N}
    tasks = sorted({t for t, _ in D1})
    assert len(tasks) == 40 and all(len(A[arm]) == 160 for arm in ARMS), "incomplete arms"
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks)}
    sec = [f"oolong_{i}" for i in json.load(open(os.path.join(HERE, "oracle_secondary_tasks.json")))["task_ids"]]
    aff = sorted(key_of(x) for x in json.load(open(os.path.join(HERE, "noisy_runs.json")))["affected"])
    assert len(sec) == 18 and len(aff) == 51 and set(sec) <= set(tasks)
    allk = [(t, s) for t in tasks for s in SEEDS]
    out = {"status": "EXPLORATORY (written after the pre-registered analysis was seen; no correction; no confirmatory claim)",
           "arms": "d1 = Step A; noisy073 / noisy090 = listed noisy rows + Step A rows of the 99 unlisted runs; oracle = version 13",
           "a_dose_response": {
               "all_40_tasks": curve(A, allk),
               "18_secondary_tasks": curve(A, [(t, s) for t in sec for s in SEEDS]),
               "51_affected_runs": curve(A, aff)},
           "a_steps_40_tasks": {f"{b} - {x}": step(A, x, b, tasks) for x, b in
                                (("d1", "noisy073"), ("noisy073", "noisy090"), ("noisy090", "oracle"))},
           "a_steps_18_tasks": {f"{b} - {x}": step(A, x, b, sec) for x, b in
                                (("d1", "noisy073"), ("noisy073", "noisy090"), ("noisy090", "oracle"))}}
    at = answer_types(a.stepa)
    by = {}
    for typ in sorted({at[t] for t in tasks}):
        tt = [t for t in tasks if at[t] == typ]
        ak = [k for k in aff if at[k[0]] == typ]
        g = {"tasks": len(tt), "secondary_tasks": sum(t in sec for t in tt), "affected_runs": len(ak),
             "affected_tasks": len({t for t, _ in ak}),
             "all_runs": curve(A, [(t, s) for t in tt for s in SEEDS])}
        if ak:
            g["affected_runs_curve"] = curve(A, ak)
        g["tasks_of_type_oracle_minus_noisy090"] = step(A, "noisy090", "oracle", tt, mc=False)
        g["tasks_of_type_oracle_minus_noisy073"] = step(A, "noisy073", "oracle", tt, mc=False)
        g["tasks_up_ids_oracle_minus_noisy090"] = [anon[t] for t, d in zip(tt, sa.compare(A["noisy090"], A["oracle"], tt)["_D"]) if d > 0]
        by[typ] = g
    out["b_by_answer_type"] = by
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
