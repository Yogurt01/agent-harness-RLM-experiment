"""Exploratory process measures per arm for option H (NOT part of the confirmatory test; LOG.md 2026-10-26).

Usage (from experiments/rlm-repro/): python -I tools/h_exploratory.py outputs/v5/results.jsonl [--seeds 1,2,3,4]

Per arm (depth-0 runs with status other than skipped_budget; first copy of a duplicated run id):
  runs; runs with status other than ok; blocked sub-call attempts (sum, runs with >= 1);
  turns per run (mean of `iterations`); timeouts (status TimeoutExceededError);
  ran-out-of-turn runs (`ended_by` == "default_answer", the runner's definition);
  chars printed per turn (per run: mean over turns of the summed formatted block lengths before truncation,
  as in compare.py; then mean over runs); mean wall-clock seconds per run.
Reads only numeric/status fields; prints aggregates only.
"""
import argparse, json, sys
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--seeds", default="1,2,3,4")
    a = ap.parse_args()
    seeds = set(a.seeds.split(","))
    seen, by_arm = set(), defaultdict(list)
    for path in a.paths:
        for line in open(path):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if str(r.get("depth")) != "0" or r.get("status") in (None, "skipped_budget") or str(r.get("seed")) not in seeds:
                continue
            if r["run_id"] in seen:
                continue
            seen.add(r["run_id"])
            printed = [sum(t.get("block_chars", [])) for t in (r.get("turn_outputs") or [])]
            by_arm[r.get("arm")].append({
                "not_ok": r.get("status") != "ok",
                "blocked": r.get("subcalls_blocked") or 0,
                "turns": r.get("iterations") or 0,
                "timeout": r.get("status") == "TimeoutExceededError",
                "ran_out": r.get("ended_by") == "default_answer",
                "chars": sum(printed) / len(printed) if printed else 0.0,
                "secs": r.get("wall_secs") or 0.0,
            })
    out = {}
    for arm, rs in sorted(by_arm.items()):
        n = len(rs)
        out[arm] = {
            "runs": n,
            "runs_status_not_ok": sum(x["not_ok"] for x in rs),
            "blocked_subcall_attempts": sum(x["blocked"] for x in rs),
            "runs_with_blocked_attempts": sum(x["blocked"] > 0 for x in rs),
            "mean_turns": round(sum(x["turns"] for x in rs) / n, 2),
            "timeouts": sum(x["timeout"] for x in rs),
            "ran_out_of_turns": sum(x["ran_out"] for x in rs),
            "mean_chars_printed_per_turn": round(sum(x["chars"] for x in rs) / n, 1),
            "mean_secs_per_run": round(sum(x["secs"] for x in rs) / n, 1),
        }
    print(json.dumps({"exploratory_not_confirmatory": out}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
