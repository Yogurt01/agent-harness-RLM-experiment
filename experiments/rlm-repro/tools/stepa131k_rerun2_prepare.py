"""Prepare session 2 of the Step A-131K re-run (docs/gap1-go-stop-rules.md, amendment of 2026-10-28: at most two
re-run sessions, both before the single analysis). Reads only the run_id and status fields of session 1's
results.jsonl (never scores or text), lists the ids of tools/stepa131k_rerun_runs.json that session 1 did not execute
(status missing, empty or skipped_budget, or no row at all), in list order, and prints counts only.

Usage (from experiments/rlm-repro/):
    python -I tools/stepa131k_rerun2_prepare.py --session1 outputs/stepA131k_rerun/results.jsonl          # check only
    python -I tools/stepa131k_rerun2_prepare.py --session1 outputs/stepA131k_rerun/results.jsonl --write  # session 2
With --write and at least one id left: writes tools/stepa131k_rerun2_runs.json and, in kernel/run_rlm.py, sets
RERUN_SESSION = 2 and fills RERUN2_RUNS_STEPA131K (each edit must match exactly once; nothing else is changed).
With no id left nothing is written: there is no session 2 and the analysis runs on complete data.
Exit codes: 0 ok, 2 session 1's output does not fit the re-run list (nothing written).
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NOT_EXECUTED = (None, "", "skipped_budget")


def remaining_ids(listed, session1_path):
    rows = []
    for line in open(session1_path):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        rows.append((d.get("run_id"), d.get("status")))
    executed = [i for i, s in rows if s not in NOT_EXECUTED]
    rep = {"rows": len(rows), "executed": len(executed), "executed_distinct": len(set(executed)),
           "skipped_budget": sum(s == "skipped_budget" for _, s in rows),
           "listed_without_row": sum(i not in {r for r, _ in rows} for i in listed),
           "rows_outside_list": sum(i not in set(listed) for i, _ in rows)}
    left = [i for i in listed if i not in set(executed)]
    rep["left_for_session2"] = len(left)
    rep["tasks_touched_by_session2"] = len({i.split("_d1")[0] for i in left})
    return left, rep


def write_runner(runner, left):
    src = open(runner).read()
    old_s, old_l = "\nRERUN_SESSION = 1\n", "\nRERUN2_RUNS_STEPA131K: list[str] = []\n"
    if src.count(old_s) != 1 or src.count(old_l) != 1:
        raise SystemExit("runner is not in its session-1 state (RERUN_SESSION = 1 and an empty RERUN2 list); nothing written")
    body = ",\n".join(f'    "{i}"' for i in left)
    src = src.replace(old_s, "\nRERUN_SESSION = 2\n").replace(
        old_l, f"\nRERUN2_RUNS_STEPA131K: list[str] = [  # tools/stepa131k_rerun2_runs.json\n{body}\n]\n")
    open(runner, "w").write(src)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session1", required=True, help="results.jsonl of re-run session 1")
    ap.add_argument("--list", default=os.path.join(HERE, "stepa131k_rerun_runs.json"))
    ap.add_argument("--runner", default=os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    ap.add_argument("--json-out", default=os.path.join(HERE, "stepa131k_rerun2_runs.json"))
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    listed = json.load(open(a.list))["run_ids"]
    left, rep = remaining_ids(listed, a.session1)
    ok = rep["rows_outside_list"] == 0 and rep["executed"] == rep["executed_distinct"]
    rep["fits_rerun_list"] = ok
    if not ok:
        print(json.dumps(rep, indent=1)); return 2
    if not left:
        rep["action"] = "none: session 1 executed every listed run; no session 2, the analysis runs on complete data"
    elif a.write:
        json.dump({"purpose": "Step A-131K re-run session 2: the ids of stepa131k_rerun_runs.json not executed in "
                              "session 1 (docs/gap1-go-stop-rules.md, amendment of 2026-10-28)",
                   "source": "run_id and status of session 1's results.jsonl (tools/stepa131k_rerun2_prepare.py)",
                   "count": len(left), "run_ids": left}, open(a.json_out, "w"), indent=1)
        open(a.json_out, "a").write("\n")
        write_runner(a.runner, left)
        rep["action"] = f"wrote {os.path.basename(a.json_out)}; runner set to RERUN_SESSION = 2 with {len(left)} ids"
    else:
        rep["action"] = "check only (use --write to prepare session 2)"
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
