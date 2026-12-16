"""Analysis of the "B1 re-run" (docs/b1-rerun.md). Offline: no model call, no network. Writes aggregates only (counts,
shares, points; task codes); no context, question, label name, answer, prompt, reply or code.
Arms: B1' = arm B1R of tools/b1r_build.py (kernels b1r-s12, b1r-s34; continuation kernels after an INCOMPLETE are given
as further --b1r folders, first session first; the first row of a run is kept); B2 = the coverage gate's stored arm B2
on S1 (kernel cg-b2-oolong, same runner); B1 = the stored B1 S1 runs (outputs/kb/kb, outputs/kb2/kb2; drift only).
Reuses tools/cg_analysis.py (run version, pinned by sha256; only its functions are used).
Order of the full run (any failure: exit 2, nothing after it is computed):
  1. pins; reproduction of the stored values: B1 official 40.330 / fully correct 38.125; B2 official 25.364 / fully
     correct 23.750 (tools/cg_analysis.py output); else exit 2;
  2. completeness: a B1' row (status other than skipped_budget) for each of the 40 tasks x 4 seeds; else INCOMPLETE
     (missing runs counted per seed; no test, no score);
  3. the single test: B2 - B1' on the OOLONG official score, per task the sum over seeds, exact two-sided paired
     sign-flip (cg_analysis.paired / exact_p_cont), 40 tasks, alpha 0.05: CONFIRMED iff p < 0.05 and the effect < 0;
     else NOT CONFIRMED;
  4. descriptive (no test): fully correct shares and B2 - B1' on them (with the exact p, labelled descriptive);
     B1' - B1 (drift between runs: means, per-task up / down / tied, no p); stage diagnosis (cg_analysis.diag_s1,
     definitions unchanged: runs without a sub-call and causes, line coverage, W0-W3 with accuracy, H flags) for B1',
     B2 and B1; run status, guard stops, cost (cg_analysis.cost).
Guard: while RUN is False the script exits 3 before reading any file, except --reproduce-only and --cost-only. The run
file differs from the committed file only in the line `RUN = False` -> `RUN = True`.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/b1r_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --b2 ../../../analysis-raw/cg/b2-oolong --b1r ../../../analysis-raw/b1r/s12 --b1r ../../../analysis-raw/b1r/s34 \\
      --out outputs/b1r_analysis.json
  ... --reproduce-only --b2 <dir>   |   --cost-only
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, statistics, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = False
CG_ANALYSIS_SHA = "bc88397d7a5713df50d1f4897c325a24eb2665f4b9818d120251ea0dff4800b6"  # run version of 2026-12-15
ALPHA = 0.05
SEEDS = (1, 2, 3, 4)
STORED = {"B1": {"official": 40.330, "fc": 38.125}, "B2": {"official": 25.364, "fc": 23.750}}
KERNEL_SEEDS = {"b1r-s12": (1, 2), "b1r-s34": (3, 4)}
H_FLAGS = ("H_answer_ne_code", "H_plan_as_answer", "H_repeat_phase", "H_default_answer", "H_out_of_turns", "H_truncated")
# cost estimate (before the run) [Hyp]: start-up + B1's stored wall time per run (point) / min(2x, 930 s) (high)
SETUP_S, ROOT_CAP_S = 230.0, 930.0


class Fail(Exception):
    pass


def load_cg():
    path = os.path.join(HERE, "cg_analysis.py")
    if hashlib.sha256(open(path, "rb").read()).hexdigest() != CG_ANALYSIS_SHA:
        raise Fail("tools/cg_analysis.py differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader("cg_analysis", path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("cg_analysis", loader))
    loader.exec_module(m)
    return m


def res(d):
    return (glob.glob(os.path.join(d, "*", "results.jsonl")) or [os.path.join(d, "results.jsonl")])[0]


def tdir(d):
    return (glob.glob(os.path.join(d, "*", "trajectories")) or [os.path.join(d, "trajectories")])[0]


def linked(by_dir):
    """One temporary folder with links to the trajectory folders of the given runs (rows of several sessions)."""
    tmp = tempfile.mkdtemp(prefix="b1r-traj-")
    for td, rows in by_dir:
        for r in rows:
            src = os.path.join(td, str(r["run_id"]))
            if os.path.isdir(src) and not os.path.exists(os.path.join(tmp, str(r["run_id"]))):
                os.symlink(os.path.abspath(src), os.path.join(tmp, str(r["run_id"])))
    return tmp


def merged(cg, dirs, arm):
    """{(task, seed): row} over sessions (first session first; first row of a run kept) and one trajectory folder."""
    rows, by_dir = {}, []
    for d in dirs:
        kept = []
        for k, r in cg.oolong_rows([res(d)], arm).items():
            if k not in rows:
                rows[k] = r
                kept.append(r)
        by_dir.append((tdir(d), kept))
    return rows, linked(by_dir)


def reproduce(cg, b2_dir):
    b1, tasks = cg.b1_s1()
    b2 = cg.oolong_rows([res(b2_dir)], "B2")
    got = {"B1": {"official": round(cg.official_mean(b1, tasks), 3), "fc": round(cg.fc_points(b1, tasks), 3)},
           "B2": {"official": round(cg.official_mean(b2, tasks), 3), "fc": round(cg.fc_points(b2, tasks), 3)}}
    return {"values": got, "tasks": len(tasks), "ok": got == STORED and len(tasks) == 40 and cg.complete_s1(b2, tasks)}


def label(t):
    return "CONFIRMED" if t["p"] < ALPHA and t["effect_points"] < 0 else "NOT CONFIRMED"


def missing(rows, tasks):
    return {f"seed_{s}": sum((t, s) not in rows for t in tasks) for s in SEEDS}


def runs_info(rows):
    rs = list(rows.values())
    return {"status": dict(collections.Counter(str(r.get("status")) for r in rs)),
            "ended_by": dict(collections.Counter(str(r.get("ended_by")) for r in rs)),
            "guard_stops": sum(bool(r.get("guard_stop")) for r in rs)}


def diag_view(d):
    lv = d["levels"]["all"]
    n = sum(c["runs"] for c in lv.values())
    return {"runs": d["runs"], "not_diagnosable": d["not_diagnosable"], "no_trajectory": d["no_trajectory"],
            "no_subcall_runs": d["no_subcall"]["runs"], "no_subcall_causes": d["no_subcall"]["causes"],
            "line_coverage_mean": d["line_coverage_mean"],
            "levels": {w: {"runs": c["runs"], "share": round(c["runs"] / n, 4) if n else None, "correct": c["correct"],
                           "acc": c["acc"]} for w, c in lv.items()},
            "h_flags": {f: {"correct": d["flags_correct"].get(f, 0), "wrong": d["flags_wrong"].get(f, 0)} for f in H_FLAGS},
            "primary_stage_wrong": d["primary"]}


def analyse(a):
    cg = load_cg()
    rep = reproduce(cg, a.b2)
    if not rep["ok"]:
        raise Fail("reproduction of the stored B1 / B2 values failed; no analysis")
    b1, tasks = cg.b1_s1()
    b2 = cg.oolong_rows([res(a.b2)], "B2")
    b1r, b1r_tdir = merged(cg, a.b1r, "B1R")
    out = {"reproduction": rep, "missing_runs": missing(b1r, tasks), "runs": {"B1R": runs_info(b1r)}}
    if any(out["missing_runs"].values()):
        out["result"] = "INCOMPLETE"
        return out
    t = cg.paired(b1r, b2, tasks)  # b - a = B2 - B1'
    out["test_B2_minus_B1R"] = {k: v for k, v in t.items() if k != "D"}
    out["result"] = label(t)
    code = {x: f"S{i + 1:02d}" for i, x in enumerate(tasks)}
    out["per_task_D_B2_minus_B1R"] = {code[x]: round(d, 6) for x, d in zip(tasks, t["D"])}
    out["official_mean"] = {"B1R": round(cg.official_mean(b1r, tasks), 3), "B2": round(cg.official_mean(b2, tasks), 3),
                            "B1": round(cg.official_mean(b1, tasks), 3)}
    out["fully_correct"] = {"B1R": round(cg.fc_points(b1r, tasks), 3), "B2": round(cg.fc_points(b2, tasks), 3),
                            "B1": round(cg.fc_points(b1, tasks), 3)}
    sa = cg.load("stepa_analysis.py")
    f = cg.paired_fc(b1r, b2, tasks, sa.exact_p)
    out["descriptive_fc_B2_minus_B1R"] = {k: v for k, v in f.items() if k != "D"}
    drift = cg.paired(b1, b1r, tasks)  # B1' - B1
    out["descriptive_drift_B1R_minus_B1"] = {"official_points": drift["effect_points"], "up": drift["up"],
                                             "down": drift["down"], "tied": drift["tied"],
                                             "fc_points": round(cg.fc_points(b1r, tasks) - cg.fc_points(b1, tasks), 3)}
    b1_tdir = linked([(os.path.join(HERE, "..", os.path.dirname(p), "trajectories"), list(b1.values())) for p in cg.B1_S1_FILES])
    out["diagnosis"] = {"B1R": diag_view(cg.diag_s1(b1r, b1r_tdir, a.shards)[0]),
                        "B2": diag_view(cg.diag_s1(b2, tdir(a.b2), a.shards)[0]),
                        "B1": diag_view(cg.diag_s1(b1, b1_tdir, a.shards)[0])}
    out["runs"].update({"B2": runs_info(b2), "B1": runs_info(b1)})
    out["cost"] = {"B1R": cg.cost(list(b1r.values()), b1r_tdir), "B2": cg.cost(list(b2.values()), tdir(a.b2)),
                   "B1": cg.cost(list(b1.values()), b1_tdir)}
    return out


def cost_only():
    """GPU-h per kernel from B1's stored wall times of the kernel's seeds (1 GPU-h per kernel hour)."""
    cg = load_cg()
    b1, tasks = cg.b1_s1()
    out = {"assumptions": {"setup_s": SETUP_S, "root_cap_s": ROOT_CAP_S}}
    for k, seeds in KERNEL_SEEDS.items():
        w = [(b1[(t, s)].get("wall_secs") or 0.0) for t in tasks for s in seeds]
        out[k] = {"runs": len(w), "b1_wall_sum_s": round(sum(w), 1), "b1_wall_max_s": max(w),
                  "point_h": round((SETUP_S + sum(w)) / 3600, 2),
                  "high_h": round((SETUP_S + sum(min(2 * x, ROOT_CAP_S) for x in w)) / 3600, 2),
                  "upper_h": round((SETUP_S + len(w) * ROOT_CAP_S) / 3600, 2)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", default=None)
    ap.add_argument("--b2", default=None)
    ap.add_argument("--b1r", action="append", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--reproduce-only", action="store_true")
    ap.add_argument("--cost-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.reproduce_only:
            r = reproduce(load_cg(), a.b2)
            print(json.dumps(r, indent=1))
            return 0 if r["ok"] else 2
        if a.cost_only:
            print(json.dumps(cost_only(), indent=1))
            return 0
        if not RUN:
            print("NOT APPROVED: RUN is False; nothing is read or computed", file=sys.stderr)
            return 3
        if not a.out or os.path.exists(a.out) or not a.b1r or not a.b2 or not a.shards:
            raise Fail("--out missing or exists, or --b1r / --b2 / --shards missing")
        out = analyse(a)
        text = json.dumps(out, indent=1, sort_keys=True)
        open(a.out, "w").write(text + "\n")
        print(text)
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
