"""Build the aggregate tables in results/tables/ from the saved Kaggle outputs (read-only).

Usage (from the repository root): python3 -I results/tables/build_tables.py

Writes configurations_v1_v4.csv (one row per run x task type x depth x truncation limit x seed, from
outputs/v*/metrics.csv) and replay_r1_turns.csv (one row per replayed turn, from replay_results.jsonl).
Only counts, means and sums are written: no task text, gold answers, model responses or prompts.
"""
import csv, json, os
from collections import OrderedDict

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "..", "..", "experiments", "rlm-repro", "outputs")


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def flag(x):
    return str(x).strip().lower() in ("true", "1", "yes")


def configurations():
    rows_out = []
    for v in ["v1", "v2", "v3", "v4"]:
        groups = OrderedDict()
        for r in csv.DictReader(open(os.path.join(OUT, v, "metrics.csv"))):
            kind = "needle" if "needle" in r["run_id"] else "oolong"
            key = (v, kind, r["depth"], r.get("trunc_limit") or "20000", r.get("seed") or "none")
            groups.setdefault(key, []).append(r)
        for (run, kind, depth, limit, seed), rs in groups.items():
            n = len(rs)
            has_trunc = "turns_truncated" in rs[0]
            rows_out.append(OrderedDict(
                run=run, tasks=kind, depth=depth, trunc_limit=limit, seed=seed, n_runs=n,
                fully_correct=sum(num(r["score"]) == 1.0 for r in rs),
                mean_score_x100=round(100 * sum(num(r["score"]) for r in rs) / n, 1),
                ran_out_of_turns=sum(flag(r["ran_out_of_turns"]) for r in rs),
                timeouts=sum(flag(r.get("timed_out")) or r["status"] == "TimeoutExceededError" for r in rs),
                runs_status_not_ok=sum(r["status"] != "ok" for r in rs),
                runs_with_logged_subcalls=sum(num(r["subcalls"]) > 0 for r in rs),
                subcalls_logged=int(sum(num(r["subcalls"]) for r in rs)),
                subcalls_blocked=int(sum(num(r["subcalls_blocked"]) for r in rs)),
                label_search_runs=sum(flag(r["label_search"]) for r in rs),
                label_or_answer_search_runs=sum(flag(r["label_search"]) or flag(r["answer_search"]) for r in rs),
                tasks_cut=sum(num(r["turns_truncated"]) > 0 for r in rs) if has_trunc else "",
                turns_cut=int(sum(num(r["turns_truncated"]) for r in rs)) if has_trunc else "",
                chars_printed_per_turn=round(sum(num(r["mean_chars_printed_per_turn"]) for r in rs) / n) if has_trunc else "",
                mean_turns=round(sum(num(r["turns"]) for r in rs) / n, 1),
                mean_secs_per_run=round(sum(num(r["secs"]) for r in rs) / n, 1),
                tok_root_in=int(sum(num(r["tok_root_in"]) for r in rs)),
                tok_root_out=int(sum(num(r["tok_root_out"]) for r in rs)),
                tok_sub_in=int(sum(num(r["tok_sub_in"]) for r in rs)),
                tok_sub_out=int(sum(num(r["tok_sub_out"]) for r in rs)),
            ))
    return rows_out


def replay():
    rows_out = []
    for line in open(os.path.join(OUT, "replay_v1", "replay_results.jsonl")):
        d = json.loads(line)
        c = d.get("vllm_log_counts", {})
        rows_out.append(OrderedDict(
            run_id=d["run_id"].replace("oolong_", "").replace("_d1", ""), turn=d["turn"], rep=d["rep"],
            workaround_connection_close=d["workaround"], attempted=d["attempted"], errors=d["errors"],
            logged=d["logged"], vllm_received=c.get("Received request", ""), vllm_completed_200=c.get("POST 200", ""),
            stderr_traceback=bool(d.get("stderr")), secs=d["secs"],
            v3_attempted=d["v3_attempted"], v3_logged=d["v3_logged"],
        ))
    return rows_out


def write(name, rows):
    with open(os.path.join(ROOT, name), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows), "rows")


if __name__ == "__main__":
    write("configurations_v1_v4.csv", configurations())
    write("replay_r1_turns.csv", replay())
