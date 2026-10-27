"""Report of the depth-1 pilot at 131,072 tokens (2026-10-27; pre-registered as EXCLUDED from every analysis; written
before the push). No task scores are read, computed or printed.

Usage (from experiments/rlm-repro/):
    python -I tools/pilot_d1_131k_report.py outputs/pilot_d1_131k/results.jsonl

Reports only: per-run seconds (mean, max); sub-calls attempted, completed, failed, with the recorded error records
(exception type or returned error string, at most 200 characters each, never the prompt); timeouts; context overflows
(root: HTTP 400 "maximum context length"; sub-calls: error records with that text); ran out of turns.
Output: aggregates only.
"""
import json, sys
from collections import Counter

OVERFLOW = "maximum context length"


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    rs = [r for r in rows if r.get("status") != "skipped_budget"]
    secs = [r["wall_secs"] for r in rs]
    errs, n_sub_overflow = Counter(), 0
    for r in rs:
        for e in (r.get("subcall_error_exceptions") or []) + (r.get("subcall_error_strings") or []):
            text = e.get("text") or ""
            key = (e.get("where", ""), e.get("exc_type", ""), text[:200])
            errs[key] += e.get("count", 1)
            n_sub_overflow += e.get("count", 1) if OVERFLOW in text else 0
    out = {"runs_total": len(rows), "runs_executed": len(rs), "runs_skipped_budget": len(rows) - len(rs),
           "statuses": dict(sorted(Counter(r["status"] for r in rs).items())),
           "depth1_patches_on": sorted({bool(r.get("depth1_patches")) for r in rs}),
           "secs_per_run": {"mean": round(sum(secs) / len(secs), 1), "max": max(secs)} if secs else None,
           "subcalls": {"attempted": sum(r.get("subcalls_attempted") or 0 for r in rs),
                        "completed": sum(r.get("subcalls_completed") or 0 for r in rs),
                        "failed": sum(r.get("subcalls_failed") or 0 for r in rs),
                        "runs_with_failed": sum((r.get("subcalls_failed") or 0) > 0 for r in rs),
                        "runs_with_completed": sum((r.get("subcalls_completed") or 0) > 0 for r in rs)},
           "subcall_error_records": [{"where": w, "exc_type": t, "text": x, "count": n} for (w, t, x), n in sorted(errs.items())],
           "timeouts": sum(r["status"] == "TimeoutExceededError" for r in rs),
           "context_overflows": {"root_runs": sum(bool(r.get("context_overflow")) for r in rs), "subcall_errors": n_sub_overflow},
           "ran_out_of_turns": sum(r.get("ended_by") == "default_answer" for r in rs),
           "eventloop_tracebacks": {"removed": sum(r.get("eventloop_tracebacks_removed") or 0 for r in rs),
                                    "kept": sum(r.get("eventloop_tracebacks_kept") or 0 for r in rs)}}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
