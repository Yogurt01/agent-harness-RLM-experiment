"""EXPLORATORY analyses of Step A at 131K (2026-11-01, after the single confirmatory analysis; the confirmatory results
of tools/stepa131k_analysis.py stay as reported). Reuses that script's and tools/stepa_analysis.py's reading functions
without modifying them.

Usage (from experiments/rlm-repro/):
    python -I tools/stepa131k_exploratory.py --d0 outputs/h131k/results.jsonl,outputs/h131k_fillin/results.jsonl \
        --d1 outputs/stepA131k/results.jsonl,outputs/stepA131k_rerun/results.jsonl

a. Sensitivity: Δ_L = d1 − d0(L) and Δ_P' = d1 − d0(P') with the d1 runs that carry either new sub-call error type
   ("Invalid prompt type" or "no attribute 'last_prompt_tokens'") treated as missing; that task's d1 is averaged over
   its remaining seeds, d0 keeps its 4 seeds (as in tools/stepa_exploratory.py b). Variant a2: the same seed is also
   dropped from both d0 arms of that task (seed-matched).
b. Δ_L and Δ_P' and the fully-correct levels of the three arms by context window (2 windows; window labels by sorted
   context_window_id, as in tools/oolong_pick_h131k.json), on the complete data.
Fully correct, seed-averaged per task, in points; exact two-sided paired sign-flip test on the per-task differences.
Output: aggregates and anonymous task indices (t01–t40, as in tools/stepa131k_analysis.py) only.
"""
import argparse, importlib.util, json, math, os, sys
from collections import defaultdict
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("stepa131k_analysis", os.path.join(HERE, "stepa131k_analysis.py"))
an = importlib.util.module_from_spec(spec)
spec.loader.exec_module(an)
sa, SEEDS = an.sa, an.SEEDS
NEW_ERRORS = ("Invalid prompt type", "no attribute 'last_prompt_tokens'")


def fc_avg(r, t, seeds):
    return Fraction(sum(r[(t, s)]["score"] == 1.0 for s in seeds), len(seeds))


def summarize(diffs):
    den = 1
    for d in diffs:
        den = den * d.denominator // math.gcd(den, d.denominator)
    n = len(diffs)
    return {"tasks": n, "effect_points": round(float(100 * sum(diffs) / n), 1), "up": sum(d > 0 for d in diffs),
            "down": sum(d < 0 for d in diffs), "tied": sum(d == 0 for d in diffs),
            "p_exact": round(sa.exact_p([int(d * den) for d in diffs]), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--d0", required=True)
    ap.add_argument("--d1", required=True, help="comma-separated, version-11 rows first, then the re-run rows")
    ap.add_argument("--pick", default=os.path.join(HERE, "oolong_pick_h131k.json"))
    ap.add_argument("--meta", default=os.path.join(HERE, "oolong_val_meta.json"))
    a = ap.parse_args()
    d0, d1 = [p for p in a.d0.split(",") if p], [p for p in a.d1.split(",") if p]
    tasks_all = [f"oolong_{i}" for i in sorted(json.load(open(a.pick))["h131k_40"])]
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    L, _ = an.read_many(d0, "0", "L")
    PC, _ = an.read_many(d0, "0", "Pc")
    D1, _ = an.read_many(d1, "1", "lib")
    tasks = [t for t in tasks_all if all((t, s) in r for r in (L, PC, D1) for s in SEEDS)]
    out = {"note": "EXPLORATORY; the confirmatory results stay as reported by tools/stepa131k_analysis.py",
           "tasks_complete_all_three_arms": len(tasks)}
    # a. sensitivity: runs with the new error types treated as missing
    rows = an.rows_of(d1, "1", "lib", set(tasks))
    bad = sorted(k for k, d in rows.items()
                 if any(x in (e.get("text") or "") for e in (d.get("subcall_error_exceptions") or [])
                        + (d.get("subcall_error_strings") or []) for x in NEW_ERRORS))
    keep = lambda t: [s for s in SEEDS if (t, s) not in bad]
    out["a_sensitivity_new_error_runs_missing"] = {
        "excluded_runs": [f"{anon[t]} seed {s}" for t, s in bad],
        "delta_L": summarize([fc_avg(D1, t, keep(t)) - fc_avg(L, t, SEEDS) for t in tasks]),
        "delta_Pclean": summarize([fc_avg(D1, t, keep(t)) - fc_avg(PC, t, SEEDS) for t in tasks]),
        "a2_seed_matched": {
            "delta_L": summarize([fc_avg(D1, t, keep(t)) - fc_avg(L, t, keep(t)) for t in tasks]),
            "delta_Pclean": summarize([fc_avg(D1, t, keep(t)) - fc_avg(PC, t, keep(t)) for t in tasks])}}
    # b. by context window
    meta = json.load(open(a.meta))
    recs = meta if isinstance(meta, list) else list(meta.values())
    win = {f"oolong_{int(r['id'])}": r["context_window_id"] for r in recs
           if r.get("dataset") == "trec_coarse" and str(r.get("context_len")) == "131072"}
    wlabel = {w: f"window {i + 1}" for i, w in enumerate(sorted({win[t] for t in tasks_all}, key=str))}
    groups = defaultdict(list)
    for t in tasks:
        groups[wlabel[win[t]]].append(t)
    pts = lambda r, ts: round(float(100 * sum(fc_avg(r, t, SEEDS) for t in ts) / len(ts)), 1)
    out["b_by_context_window"] = {
        w: {"tasks": len(ts),
            "fully_correct_points": {"d0(P')": pts(PC, ts), "d0(L)": pts(L, ts), "d1": pts(D1, ts)},
            "delta_L": summarize([fc_avg(D1, t, SEEDS) - fc_avg(L, t, SEEDS) for t in ts]),
            "delta_Pclean": summarize([fc_avg(D1, t, SEEDS) - fc_avg(PC, t, SEEDS) for t in ts])}
        for w, ts in sorted(groups.items())}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
