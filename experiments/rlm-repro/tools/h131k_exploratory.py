"""EXPLORATORY binding counts for H-131K (2026-10-28, after the confirmatory analysis; the confirmatory results of
tools/h131k_analysis.py stay as reported). Numeric fields only; no scores are read.

Usage (from experiments/rlm-repro/):
    python -I tools/h131k_exploratory.py outputs/h131k/results.jsonl [more results.jsonl ...]

Per arm (depth 0, seeds 1-4), on the tasks complete in both arms: tasks and runs where a cut of c characters
(c = 2,000 / 5,000 / 8,192 / 20,000) removes MORE THAN 10 characters of stdout in at least one turn, and, for comparison,
where the raw stdout exceeds c at all. The library keeps the first c characters of the formatted block ("\\n" + stdout + ...),
so a block whose stdout has n characters loses about n - (c - 1) of them. The runs used the 20,000 cut; a seeded run with
cut c is identical up to and including the first turn whose output exceeds c. G4 reading per cut: >= 3 tasks.
"""
import json, sys
from collections import defaultdict

SEEDS = {"1", "2", "3", "4"}
CUTS = (2000, 5000, 8192, 20000)
MIN_REMOVED = 10
G4_MIN_TASKS = 3


def main():
    runs = {}
    for path in sys.argv[1:]:
        for line in open(path):
            d = json.loads(line)
            key = (d.get("task_id"), d.get("arm"), str(d.get("seed")))
            if str(d.get("depth")) != "0" or key[2] not in SEEDS or d.get("status") in (None, "", "skipped_budget") or key in runs:
                continue
            runs[key] = [max(t.get("stdout_chars") or [0]) for t in d.get("turn_outputs") or []]
    arms = sorted({k[1] for k in runs})
    have = defaultdict(set)
    for t, a, s in runs:
        have[t].add((a, s))
    complete = sorted(t for t, v in have.items() if len(v) == len(arms) * len(SEEDS))
    out = {"tasks_complete": len(complete), "arms": {}}
    for a in arms:
        rs = {k: v for k, v in runs.items() if k[1] == a and k[0] in complete}
        arm = {"runs": len(rs)}
        for c in CUTS:
            sub = [k for k, v in rs.items() if any(n - (c - 1) > MIN_REMOVED for n in v)]
            raw = [k for k, v in rs.items() if any(n > c for n in v)]
            tasks = len({k[0] for k in sub})
            arm[str(c)] = {"tasks_removes_over_10": tasks, "runs_removes_over_10": len(sub),
                           "tasks_raw_over_c": len({k[0] for k in raw}), "runs_raw_over_c": len(raw),
                           "g4_binds_in_>=3_tasks": tasks >= G4_MIN_TASKS}
        out["arms"][a] = arm
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
