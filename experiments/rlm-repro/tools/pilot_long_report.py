"""Report of the long-input depth-0 pilot (2026-10-27; pre-registered as EXCLUDED from every analysis; written before
the push). No task scores are read, computed or printed.

Usage (from experiments/rlm-repro/):
    python -I tools/pilot_long_report.py outputs/pilot_long/results.jsonl [--timings outputs/pilot_long/timings.json]

Per context length: runs and statuses; per-run seconds (mean, max); turns per run (mean, max); timeouts; context-overflow
errors; largest root prompt (tokens) and runs whose root prompt + 2,048 completion tokens would exceed 32,768.
Per length and cut c in {2,000, 5,000, 20,000}: tasks with >= 1 turn whose RAW stdout (largest block of the turn) exceeds
c. The pilot ran with the 20,000-character cut; a seeded run with cut c is identical up to and including the first turn
whose output exceeds c, so these counts say where c would bind. Secondary: the same count on the formatted block (stdout,
stderr and REPL variable names), which is what the library cuts.
G4 criterion (1) per length: every cut binds in >= 3 tasks; (2) no context overflow on the RLM path at the server's
--max-model-len (env.json).
Output: aggregates only.
"""
import argparse, json, os, sys
from collections import Counter, defaultdict

CUTS = (2000, 5000, 20000)
G4_MIN_TASKS = 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--env", default=None, help="env.json of the session (default: next to results)")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.results)]
    env_path = a.env or os.path.join(os.path.dirname(a.results), "env.json")
    env = json.load(open(env_path)) if os.path.exists(env_path) else {}
    by_len = defaultdict(list)
    for r in rows:
        by_len[r.get("context_len_tokens")].append(r)
    out = {"max_model_len": env.get("max_model_len"), "runs_total": len(rows), "lengths": {}}
    for L in sorted(by_len, key=lambda x: x or 0):
        rs = [r for r in by_len[L] if r.get("status") != "skipped_budget"]
        rep = {"runs_executed": len(rs), "runs_skipped_budget": len(by_len[L]) - len(rs),
               "tasks": len({r["task_id"] for r in rs}),
               "statuses": dict(sorted(Counter(r["status"] for r in rs).items()))}
        if not rs:
            out["lengths"][str(L)] = rep
            continue
        secs = [r["wall_secs"] for r in rs]
        turns = [r.get("iterations") or 0 for r in rs]
        rep["secs_per_run"] = {"mean": round(sum(secs) / len(secs), 1), "max": max(secs)}
        rep["turns_per_run"] = {"mean": round(sum(turns) / len(turns), 2), "max": max(turns)}
        rep["timeouts"] = sum(r["status"] == "TimeoutExceededError" for r in rs)
        rep["ran_out_of_turns"] = sum(r.get("ended_by") == "default_answer" for r in rs)
        rep["context_overflow_errors"] = sum(bool(r.get("context_overflow")) for r in rs)
        pt = [r.get("max_root_prompt_tokens") or 0 for r in rs]
        rep["max_root_prompt_tokens"] = max(pt)
        rep["runs_that_would_overflow_at_max_model_len_32768"] = sum(p + 2048 > 32768 or bool(r.get("context_overflow"))
                                                                    for p, r in zip(pt, rs))
        binds = {}
        for c in CUTS:
            raw = {r["task_id"] for r in rs for t in r.get("turn_outputs") or [] if max(t.get("stdout_chars") or [0]) > c}
            fmt = {r["task_id"] for r in rs for t in r.get("turn_outputs") or [] if max(t.get("block_chars") or [0]) > c}
            binds[str(c)] = {"tasks_raw_stdout_over_c": len(raw), "tasks_formatted_block_over_c": len(fmt)}
        rep["cut_binds"] = binds
        crit1 = all(binds[str(c)]["tasks_raw_stdout_over_c"] >= G4_MIN_TASKS for c in CUTS)
        crit2 = rep["context_overflow_errors"] == 0
        rep["G4"] = {"criterion_1_every_cut_binds_in_>=3_tasks": crit1, "criterion_2_no_context_overflow": crit2,
                     "verdict": "truncation testable at this length" if crit1 and crit2 else
                     "not testable at this length" + ("" if crit1 else " (a cut binds in < 3 tasks)") +
                     ("" if crit2 else " (context overflow)")}
        out["lengths"][str(L)] = rep
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
