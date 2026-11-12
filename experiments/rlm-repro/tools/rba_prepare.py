"""Run lists of the amended read-budget sessions (docs/gap1-go-stop-rules.md, "Amendment (2026-11-13): enforced depth-1
limit and data rules after session 1"). IDS AND PROCESS FIELDS ONLY: reads run_id, status and wall_secs of session 1
(never a score, a response or any other field), and timings.json / env.json of session 1.

Rule (fixed before any amended session):
  - remaining runs = the 336 listed runs of tools/rb_runs.json (both halves: 16 sampled + 320 new) in the registered order
    (the worker's order over h131k tasks 0:40: per task, cut 2,000 seeds 1-4 then 20,000 seeds 1-4, depth 0 then 1),
    minus the run ids that have a row (status not skipped_budget) in outputs/rb_s1/rb/results.jsonl;
  - expected time per run = 1.3 x the mean wall_secs of its arm in session 1 (L-2k, d1-2k, sampled L, sampled d1), except
    the d1-2k run that did not end in session 1 (oolong_17000224_d1_L2000_s3), counted at the full limit, 5,400 s;
  - work budget per session W = 41,400 s cap - setup of session 1 (timings.json stages before the worker) - time after
    the worker in session 1 (env.json total_secs - setup - worker) - 300 s save margin - 6,000 s start guard;
  - sessions: in the registered order, a run goes into the current session while the session's expected work stays
    <= W; otherwise it opens the next session. Expected GPU-h of a session = (setup + after + expected work) / 3600.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/rba_prepare.py [--write]   (writes tools/rba_runs.json;
refuses to overwrite it)
"""
import argparse, json, os, statistics, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
S1 = os.path.join(ROOT, "outputs", "rb_s1")
CAP, SAVE, GUARD, LIMIT, FACTOR = 41400.0, 300.0, 6000.0, 5400.0, 1.3
STUCK = "oolong_17000224_d1_L2000_s3"


def arm(rid):
    if "_L20000_" in rid:
        return "sampled L" if rid.endswith("_L") else "sampled d1"
    return "L-2k" if rid.endswith("_L") else "d1-2k"


def registered_order(runs):
    tasks = runs["halves"]["1"]["tasks"] + runs["halves"]["2"]["tasks"]
    listed = {x for h in ("1", "2") for k in ("determinism_sample", "new_runs") for x in runs["halves"][h][k]}
    order = [f"oolong_{t}_d{d}_L{c}_s{s}" + ("_L" if d == 0 else "") for t in tasks
             for c, s in [(2000, k) for k in (1, 2, 3, 4)] + [(20000, k) for k in (1, 2, 3, 4)] for d in (0, 1)]
    out = [x for x in order if x in listed]
    assert len(out) == len(listed) == 336
    return out


def build():
    runs = json.load(open(os.path.join(HERE, "rb_runs.json")))
    done, secs = set(), {}
    for line in open(os.path.join(S1, "rb", "results.jsonl")):
        d = json.loads(line)
        if d.get("status") not in (None, "", "skipped_budget"):
            done.add(d["run_id"])
            secs.setdefault(arm(d["run_id"]), []).append(float(d["wall_secs"]))
    means = {a: round(statistics.mean(v), 2) for a, v in sorted(secs.items())}
    tim = json.load(open(os.path.join(S1, "timings.json")))
    env = json.load(open(os.path.join(S1, "env.json")))
    setup = round(sum(s["secs"] for s in tim if not s["stage"].startswith("worker")), 1)
    worker = sum(s["secs"] for s in tim if s["stage"].startswith("worker"))
    after = round(env["total_secs"] - setup - worker, 1)
    W = CAP - setup - after - SAVE - GUARD
    remaining = [x for x in registered_order(runs) if x not in done]
    if not remaining or remaining[0] != STUCK:
        raise SystemExit("the run that did not end is not the first remaining run")
    sessions, cur, t = [], [], 0.0
    for rid in remaining:
        x = LIMIT if rid == STUCK else FACTOR * means[arm(rid)]
        if cur and t + x > W:
            sessions.append((cur, t))
            cur, t = [], 0.0
        cur.append(rid)
        t += x
    sessions.append((cur, t))
    k = len(sessions)
    return {"rule": "tools/rba_prepare.py docstring", "means_session1_s": means, "factor": FACTOR, "limit_s": LIMIT,
            "start_guard_s": GUARD, "setup_s": setup, "after_s": after, "work_budget_s": round(W, 1),
            "remaining": len(remaining), "remaining_by_arm": dict(Counter(map(arm, remaining))),
            "sessions": [{"name": f"rba-{i}-of-{k}", "run_ids": c, "by_arm": dict(Counter(map(arm, c))),
                          "expected_work_s": round(t, 1), "expected_gpu_h": round((setup + after + t) / 3600, 2)}
                         for i, (c, t) in enumerate(sessions, 1)]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    out = build()
    print(f"remaining {out['remaining']} {out['remaining_by_arm']}; means (s) {out['means_session1_s']}; "
          f"setup {out['setup_s']} s, after {out['after_s']} s, work budget {out['work_budget_s']} s per session")
    for s in out["sessions"]:
        print(f"{s['name']}: {len(s['run_ids'])} runs {s['by_arm']}; expected work {s['expected_work_s']} s, "
              f"{s['expected_gpu_h']} GPU-h")
    if a.write:
        p = os.path.join(HERE, "rba_runs.json")
        if os.path.exists(p):
            print("refusing to overwrite tools/rba_runs.json"); return 2
        with open(p, "w") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print("written tools/rba_runs.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
