"""Tests of tools/stage_8b.py on synthetic rows only (no real trace or dataset file is read).
  P1  pins: stage_followup1 (sha256), which loads stage_validation and stage_diagnosis through their own pins
  G1  RUN = False exits 3 with "NOT APPROVED"
  S1  row selection as stage_diagnosis.run: depth 1 only, arm lib / None only, skipped_budget dropped, first copy of a
      (task, seed) kept, trajectory folder next to the results file
  S2  scores: official mean = 100 x mean registered score (missing / non-numeric score = 0), fully correct = score >= 1.0,
      sub-call sums, status counts
  H1  H flag counts over all and over wrong runs; a flag missing from a record counts as False
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_stage_8b.py
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stage_8b as s8  # noqa: E402

RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


def main():
    fu = s8.load_fu()
    sd = fu.load_sv().load_sd()
    check("P1 pins: stage_followup1 -> stage_validation -> stage_diagnosis load", hasattr(sd, "diagnose") and hasattr(fu, "per_run"))
    g = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "stage_8b.py"), "--shards", "x", "--out",
                        os.path.join(tempfile.mkdtemp(), "o.json")], capture_output=True, text=True)
    check("G1 RUN = False exits 3", g.returncode == 3 and "NOT APPROVED" in g.stderr)
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "a", "results.jsonl")
        os.makedirs(os.path.dirname(p))
        rows = [{"task_id": "oolong_1", "seed": 1, "depth": 1, "arm": "lib", "status": "ok", "n": 1},
                {"task_id": "oolong_1", "seed": 1, "depth": 1, "arm": "lib", "status": "ok", "n": 2},
                {"task_id": "oolong_1", "seed": 2, "depth": 0, "arm": "L", "status": "ok", "n": 3},
                {"task_id": "oolong_1", "seed": 3, "depth": 1, "arm": "K", "status": "ok", "n": 4},
                {"task_id": "oolong_2", "seed": 1, "depth": 1, "arm": "lib", "status": "skipped_budget", "n": 5},
                {"task_id": "oolong_2", "seed": 1, "depth": 1, "arm": None, "status": "TimeoutExceededError", "n": 6}]
        open(p, "w").write("".join(json.dumps(r) + "\n" for r in rows) + "\n")
        sel = s8.select([p])
        check("S1 selection: depth 1, arm lib / None, no skipped_budget, first copy kept",
              [r["n"] for r, _ in sel] == [1, 6] and all(t == os.path.join(tmp, "a", "trajectories") for _, t in sel))
    sc = s8.scores([({"score": 1.0, "subcalls_attempted": 3, "subcalls_completed": 2, "status": "ok"}, ""),
                    ({"score": 0.5, "status": "ok"}, ""), ({"score": None, "status": "TimeoutExceededError"}, ""),
                    ({"status": "ok"}, "")])
    check("S2 scores: official mean, fully correct, sums, status",
          sc == {"runs": 4, "official_mean": 37.5, "fully_correct": 1, "fully_correct_share": 0.25, "subcalls_attempted": 3,
                 "subcalls_completed": 2, "status": {"ok": 3, "TimeoutExceededError": 1}})
    recs = [{"correct": True, "flags": {"H_truncated": True, "H_repeat_phase": False}},
            {"correct": False, "flags": {"H_truncated": True, "H_plan_as_answer": True}},
            {"correct": False, "flags": {}}]
    h = s8.h_counts(recs)
    check("H1 H flag counts (all / wrong; missing = False)",
          h["H_truncated"] == {"all": 2, "wrong": 1} and h["H_plan_as_answer"] == {"all": 1, "wrong": 1}
          and h["H_repeat_phase"] == {"all": 0, "wrong": 0} and set(h) == set(s8.H_FLAGS))
    print(f"{sum(RES)}/{len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
