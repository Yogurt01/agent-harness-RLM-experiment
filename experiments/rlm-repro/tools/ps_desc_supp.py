"""Supplementary descriptive counts for results/ps.md (not registered; no test, no decision); aggregates only.
Asked by the project lead's order of 2026-12-31 after the registered analysis (outputs/ps_analysis.json):
budget p90 per arm and a split by dataset (imdb, metaphors, multinli). Reuses the functions of
tools/ps_analysis.py (rows, measures, budget of tools/mi_budget.py, pinned); p90 as tools/mi_budget.py line 145
(sorted[int(0.9 n)]). Per dataset: share of runs without a completed sub-call, the arm - B1' differences with
up / down / tied tasks (no p), official and ceiling score, mean completed sub-calls.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ps_desc_supp.py --raw ../../../analysis-raw \\
      --tokenizer ../../../analysis-raw/qwen3-tokenizer/tokenizer.json --out outputs/ps_desc_supp.json
"""
import argparse, json, os, statistics, sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps_analysis as pa  # noqa: E402


def p90(xs):
    s = sorted(xs)
    return s[int(0.9 * len(s))]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    bud = pa.load("mi_budget.py")
    cnt = bud.Count(a.tokenizer)
    pb = pa.load("ps_build.py", pin=False)
    tasks, picks = pb.ps_tasks()
    tasks = [int(t) for t in tasks]
    ds_of = {int(t): ds for ds, ids in picks.items() for t in ids}
    main_rows = {}
    for name in ("ps-a", "ps-b"):
        want, _, (s_main, _), _ = pa.registered(name)
        rows, _ = pa.merge_rows([os.path.join(a.raw, "ps", name)])
        for i in want:
            if f"_s{s_main}_" in i:
                main_rows[(int(i.split("_")[1]), s_main, i.rsplit("_", 1)[1])] = rows[i]
    if len(main_rows) != 240:
        print("FAIL: not 240 main rows", file=sys.stderr)
        return 5
    rows = {k: r for k, (r, _) in main_rows.items()}
    info = {k: pa.run_info(bud, cnt, r, td) for k, (r, td) in main_rows.items()}
    out = {"note": "supplementary descriptive, not registered; no test", "b_star": pa.B_STAR,
           "budget_p90": {arm: p90([info[(t, s, arm)]["budget"] for t in tasks for s in (1, 2)]) for arm in pa.ARMS},
           "by_dataset": {}}
    for ds in sorted(picks):
        ts = [t for t in tasks if ds_of[t] == ds]
        x = {arm: pa.task_measure(rows, ts, arm) for arm in pa.ARMS}
        d = {"tasks": len(ts), "runs_per_arm": 2 * len(ts)}
        for arm in pa.ARMS:
            ad = pa.arm_desc(rows, info, ts, arm)
            d[arm] = {"share_no_subcall": float(sum(x[arm].values(), Fraction(0)) / len(ts)),
                      "runs_without_subcall": ad["runs_without_subcall"], "official_points": ad["official_points"],
                      "ceiling_points": ad["ceiling_points"], "subcalls_mean": ad["subcalls_mean"],
                      "budget_mean": ad["budget"].get("mean")}
        for arm in ("NEU", "NEUB"):
            D = [x[arm][t] - x["B1R"][t] for t in ts]
            d[arm + "_minus_B1R"] = {"mean_difference_share": float(sum(D, Fraction(0)) / len(D)),
                                     "up": sum(v > 0 for v in D), "down": sum(v < 0 for v in D),
                                     "tied": sum(v == 0 for v in D)}
        out["by_dataset"][ds] = d
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
