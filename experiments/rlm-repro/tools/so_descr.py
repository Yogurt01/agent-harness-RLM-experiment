"""Descriptive part of the SO main analysis (registration docs/structured-output.md, "Descriptive only"). No test and
no decision: the label comes from tools/so_analysis.py alone. Offline, stored rows and trajectories only. Writes
aggregates only (counts, shares, means; no context, question, label name, answer, prompt, reply or code).
Reuses unchanged functions: tools/cg_analysis.py (pinned; fc_points, cost, toks, traj_sub_tokens, diag_s1) and
tools/b1r_analysis.py (merged, diag_view); the folders are RAW of tools/so_analysis.py.
Per benchmark and arm: runs, status, ended_by, guard stops, default answers, sub-calls per run, runs with no completed
sub-call and runs that never wrote a sub-call (row fields subcalls_completed == 0 and code_mentions_llm_query == 0),
wall time and tokens (root / sub split where the trajectory is readable), SO record counts; on S1 also fully correct
points and the stage diagnosis (W0-W3, H flags, no-sub-call causes, line coverage) of B1' and SO.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/so_descr.py --shards '<glob>' --raw ../../../analysis-raw --out outputs/so_descr.json
"""
import argparse, collections, importlib.machinery, importlib.util, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def mod(name):
    loader = importlib.machinery.SourceFileLoader("m_" + name.replace(".py", ""), os.path.join(HERE, name))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(m)
    return m


def rows_tdirs(sa, b1, raw, key, arm):
    """[(row, trajectory folder)] of one arm (first row of a run kept; skipped_budget dropped)."""
    out, seen = [], set()
    for d in sa.RAW[key]:
        p = sa.res(os.path.join(raw, d))
        td = b1.tdir(os.path.join(raw, d))
        for l in open(p):
            if l.strip():
                r = json.loads(l)
                if r.get("arm") == arm and r.get("depth") == 1 and r.get("status") not in (None, "", "skipped_budget") \
                        and r["run_id"] not in seen:
                    seen.add(r["run_id"])
                    out.append((r, td))
    return out


def describe(cg, pairs):
    rows = [r for r, _ in pairs]
    n = len(rows)
    comp = [r.get("subcalls_completed") or 0 for r in rows]
    c = cg.cost(rows)
    sub_i = sub_o = root_i = root_o = 0
    unreadable = 0
    for r, td in pairs:
        try:
            si, so = cg.traj_sub_tokens(r, td)
        except ValueError:
            unreadable += 1
            continue
        ti, to = cg.toks(r.get("usage"))
        sub_i, sub_o, root_i, root_o = sub_i + si, sub_o + so, root_i + (ti or 0) - si, root_o + (to or 0) - so
    st = collections.Counter()
    hist = collections.Counter()
    for r in rows:
        s = r.get("structured") or {}
        for k in ("calls", "valid", "retried", "invalid_final", "request_errors", "relevant_true", "relevant_false"):
            st[k] += s.get(k) or 0
        for k, v in (s.get("items_hist") or {}).items():
            hist[str(k)] += v
    out = {"runs": n,
           "status": dict(collections.Counter(str(r.get("status")) for r in rows)),
           "ended_by": dict(collections.Counter(str(r.get("ended_by")) for r in rows)),
           "guard_stops": sum(bool(r.get("guard_stop")) for r in rows),
           "default_answer_runs": sum(r.get("ended_by") == "default_answer" for r in rows),
           "subcalls_completed_mean": round(statistics.mean(comp), 2) if n else None,
           "subcalls_attempted_mean": round(statistics.mean(r.get("subcalls_attempted") or 0 for r in rows), 2) if n else None,
           "no_completed_subcall_runs": sum(x == 0 for x in comp),
           "never_wrote_subcall_runs": sum((r.get("code_mentions_llm_query") or 0) == 0 for r in rows),
           "wall_mean_s": c["wall_mean_s"], "wall_median_s": c["wall_median_s"], "wall_max_s": c["wall_max_s"],
           "wall_sum_s": c["wall_sum_s"], "timeouts": c["timeouts"],
           "tokens_in_mean": round(c["tokens_total_in"] / n, 1) if n else None,
           "tokens_out_mean": round(c["tokens_total_out"] / n, 1) if n else None,
           "tokens_split_runs": n - unreadable, "tokens_split_unreadable_runs": unreadable,
           "tokens_root_in": root_i, "tokens_root_out": root_o, "tokens_sub_in": sub_i, "tokens_sub_out": sub_o}
    if st["calls"]:
        out["structured"] = {**dict(st), "records_per_call": round(st["valid"] / st["calls"], 4),
                             "relevant_false_share": round(st["relevant_false"] / st["valid"], 4) if st["valid"] else None,
                             "items_hist": dict(sorted(hist.items(), key=lambda kv: int(kv[0])))}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    sa = mod("so_analysis.py")
    cg = sa.load("cg_analysis.py")  # sha256 pinned in so_analysis.PINS
    b1 = mod("b1r_analysis.py")
    out = {}
    sets = {"S1": [("B1R", "b1r"), ("SO", "so-s1")], "CodeQA": [("B1R", "so-cq"), ("SO", "so-cq")],
            "S-NIAH": [("B1R", "so-sniah"), ("SO", "so-sniah")]}
    for bench, arms in sets.items():
        out[bench] = {}
        for arm, key in arms:
            out[bench]["B1'" if bench == "S1" and arm == "B1R" else arm] = describe(cg, rows_tdirs(sa, b1, a.raw, key, arm))
    # S1: fully correct points and the stage diagnosis (definitions unchanged)
    for arm, key in (("B1R", "b1r"), ("SO", "so-s1")):
        rows, td = b1.merged(cg, [os.path.join(a.raw, d) for d in sa.RAW[key]], arm)
        tasks = sorted({t for t, _ in rows})
        name = "B1'" if arm == "B1R" else arm
        out["S1"][name]["fully_correct_points"] = round(cg.fc_points(rows, tasks), 3)
        out["S1"][name]["diagnosis"] = b1.diag_view(cg.diag_s1(rows, td, a.shards)[0])
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
