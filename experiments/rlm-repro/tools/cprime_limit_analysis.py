"""Enforced-limit measures of the second-model redesign (c') main sessions (docs/gap1-go-stop-rules.md, "Second model,
redesign (c')"; PROPOSED, written before any run). Runs AFTER the pre-registered analysis (tools/m8b_analysis.py,
unchanged) and adds no test and no p-value. Prints AGGREGATES only (counts, fractions, points); never task ids,
context text, questions, labels, gold answers, prompts, replies or model text.

Data rules (as the pre-registered analysis): arms P and L (depth 0) and d1 (depth 1) of the h40 tasks, seeds 1-4; the
first executed copy of a run id (rows with status skipped_budget are not executed); a run counts with its recorded score
whatever its status; fully correct = score 1.0; a task is complete when all 12 runs are executed (incomplete tasks are
excluded and reported); every executed row must carry the model qwen3-8b (else exit 4).
Measures:
  h = the number of executed d1 runs with subcalls_limit_blocked >= 1 (out of the executed d1 runs, 160 with complete
      data), and the number of tasks with >= 1 such seed; also reported: d1 runs with wall_secs >= 900 s and d1 runs
      with status TimeoutExceededError (counts only).
  Reading line of T2 (pre-registered; printed in every case, with h): "T2 is the effect of depth 1 under the declared
      900 s budget; runs stopped by the limit count with their recorded score, like every other run (h = <h> of <n>
      depth-1 runs reached the limit, in <t> tasks)." If h > 16 (more than 10% of 160 depth-1 runs) it adds: "T2 for
      Qwen3-8B is read as depth 1 under the 900 s budget; its comparison with Qwen3-4B (0 of 160 depth-1 runs at the
      limit) is confounded by the time limit."
  EXPLORATORY, selected sample: T2 = d1 - L (per task fully correct averaged over the 4 seeds, mean over tasks; up /
      down / tied) on the complete tasks where no d1 seed reached the limit. The selection depends on how d1 behaved,
      so this estimate is biased; no p-value is computed.
Self-check: the script imports nothing from kernel/ or tools/ (PINNED is empty); it refuses (exit 2) if a pinned file
differs, naming the file only.

Usage (from experiments/rlm-repro/): python3 -I tools/cprime_limit_analysis.py --results <results.jsonl>[,<more>]
Exit 0 = done, 2 = input or self-check error, 4 = wrong model.
"""
import argparse, hashlib, json, os, sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
PINNED: dict[str, str] = {}  # files imported from kernel/ or tools/ (none)
SEEDS = (1, 2, 3, 4)
H_READ = 16
EXTRA = ("T2 for Qwen3-8B is read as depth 1 under the 900 s budget; its comparison with Qwen3-4B (0 of 160 depth-1 runs "
         "at the limit) is confounded by the time limit.")


def verify(pinned, root=os.path.join(HERE, "..")):
    bad = [p for p, s in pinned.items()
           if not os.path.exists(os.path.join(root, p)) or hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest() != s]
    return bad


def read(paths):
    rows = {}
    for p in paths:
        for line in open(p):
            d = json.loads(line)
            if d.get("status") in (None, "", "skipped_budget") or not d.get("run_id"):
                continue
            rows.setdefault(d["run_id"], d)
    return rows


def arm_of(d):
    return "d1" if d.get("depth") == 1 else d.get("arm")


def analyse(rows, expect_model="qwen3-8b"):
    """Returns a dict of aggregates; raises ValueError on a wrong model."""
    if any(d.get("model") != expect_model for d in rows.values()):
        raise ValueError("model")
    cell = {}
    for d in rows.values():
        a = arm_of(d)
        if a in ("P", "L", "d1") and d.get("seed") in SEEDS:
            cell[(d["task_id"], a, d["seed"])] = d
    tasks = sorted({k[0] for k in cell})
    complete = [t for t in tasks if all((t, a, s) in cell for a in ("P", "L", "d1") for s in SEEDS)]
    d1 = [d for k, d in cell.items() if k[1] == "d1"]
    lim = [d for d in d1 if (d.get("subcalls_limit_blocked") or 0) >= 1]
    lim_tasks = {d["task_id"] for d in lim}
    fc = lambda d: 1 if d.get("score") == 1.0 else 0
    clean = [t for t in complete if t not in lim_tasks]
    diffs = [sum(fc(cell[(t, "d1", s)]) - fc(cell[(t, "L", s)]) for s in SEEDS) for t in clean]
    eff = F(sum(diffs), 4 * len(clean)) if clean else None
    return {"tasks_complete": len(complete), "tasks_incomplete": len(tasks) - len(complete), "d1_runs": len(d1),
            "h": len(lim), "h_tasks": len(lim_tasks), "d1_wall_ge_900": sum((d.get("wall_secs") or 0) >= 900 for d in d1),
            "d1_timeout_status": sum(d.get("status") == "TimeoutExceededError" for d in d1),
            "clean_tasks": len(clean), "t2_clean": eff,
            "t2_clean_up_down_tied": (sum(x > 0 for x in diffs), sum(x < 0 for x in diffs), sum(x == 0 for x in diffs))}


def reading(res):
    line = (f"T2 is the effect of depth 1 under the declared 900 s budget; runs stopped by the limit count with their "
            f"recorded score, like every other run (h = {res['h']} of {res['d1_runs']} depth-1 runs reached the limit, in "
            f"{res['h_tasks']} tasks).")
    return line + (" " + EXTRA if res["h"] > H_READ else "")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--expect-model", default="qwen3-8b")
    a = ap.parse_args(argv)
    bad = verify(PINNED)
    if bad:
        print("self-check failed, file(s) differ from the pinned sha256: " + ", ".join(bad))
        return 2
    try:
        rows = read([p for p in a.results.split(",") if p])
    except (OSError, json.JSONDecodeError) as e:
        print(f"input error: {type(e).__name__}")
        return 2
    try:
        res = analyse(rows, a.expect_model)
    except ValueError:
        print(f"refused: a row does not carry the model {a.expect_model}")
        return 4
    print("second-model redesign (c'): enforced-limit measures (aggregates only; no test, no p-value)")
    print(f"tasks complete {res['tasks_complete']}, incomplete (excluded) {res['tasks_incomplete']}; depth-1 runs {res['d1_runs']}")
    print(f"h = {res['h']} depth-1 runs with >= 1 limit-blocked sub-call, in {res['h_tasks']} tasks; depth-1 runs with "
          f"wall_secs >= 900 s: {res['d1_wall_ge_900']}; with status TimeoutExceededError: {res['d1_timeout_status']}")
    print("reading of T2 (pre-registered): " + reading(res))
    e = res["t2_clean"]
    print(f"EXPLORATORY, selected sample (biased; no p-value): T2 = d1 - L on the {res['clean_tasks']} complete tasks "
          f"without a depth-1 seed at the limit: " + (f"{e} = {float(e) * 100:.4f} points; up / down / tied "
                                                       f"{res['t2_clean_up_down_tied']}" if e is not None else "no task"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
