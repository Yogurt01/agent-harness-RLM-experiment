"""EXPLORATORY confidence intervals for arm P' (2026-10-27, after the confirmatory analysis; the confirmatory results
of tools/pclean_analysis.py stay as reported). Reuses functions of tools/stepa_exploratory.py without modifying it.

Usage (from experiments/rlm-repro/):
    python -I tools/pclean_exploratory.py --v5 outputs/v5/results.jsonl --pclean outputs/pclean/results.jsonl

95% confidence intervals for P' − P and L − P' (fully correct, seed-averaged per task, in points): paired percentile
bootstrap over tasks (100,000 resamples, RNG seed 20261027). The 40 tasks share 2 context windows; a task-level
bootstrap ignores that clustering, so the intervals may be too narrow.
Output: aggregates only.
"""
import argparse, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("stepa_exploratory", os.path.join(HERE, "stepa_exploratory.py"))
se = importlib.util.module_from_spec(spec)
spec.loader.exec_module(se)
sa, SEEDS = se.sa, se.SEEDS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v5", required=True)
    ap.add_argument("--pclean", required=True)
    a = ap.parse_args()
    P, _ = sa.read(a.v5, "0", "P")
    L, _ = sa.read(a.v5, "0", "L")
    PC, _ = sa.read(a.pclean, "0", "Pc")
    tasks = sorted({k[0] for r in (P, L, PC) for k in r})
    tasks = [t for t in tasks if all((t, s) in r for r in (P, L, PC) for s in SEEDS)]
    out = {"note": "EXPLORATORY; the confirmatory results stay as reported by tools/pclean_analysis.py",
           "method": "paired percentile bootstrap over the tasks, 100,000 resamples, RNG seed 20261027; fully correct, "
                     "seed-averaged per task, points; ignores the 2-window clustering of the tasks (CIs may be too narrow)"}
    for name, (x, y) in {"Pclean_minus_P": (P, PC), "L_minus_Pclean": (PC, L)}.items():
        d = [se.fc_avg(y, t, SEEDS) - se.fc_avg(x, t, SEEDS) for t in tasks]
        out[name] = {**se.summarize(d), "ci95": se.bootstrap_ci(d)}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
