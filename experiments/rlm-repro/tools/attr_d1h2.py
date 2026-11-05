"""Exploratory contrast d1 - H2 (planned in LOG.md, commit 70c7071, before any version-16 output was downloaded):
d1 = Step A depth-1 runs (outputs/stepA/results.jsonl), H2 = version-16 arm-H2 runs; the 40 h40 tasks, seeds 1-4.
Per task fully correct averaged over the seeds; exact two-sided paired sign-flip test (task = unit); mean score secondary
(Monte Carlo, 200,000 flips, seed 20261026, as in tools/stepa_analysis.py). Data rules as tools/stepa_analysis.py (its
read() is used unchanged). Uncorrected, in no family, no decision rule. AGGREGATES ONLY.

Usage (from experiments/rlm-repro/): python -I tools/attr_d1h2.py --stepa outputs/stepA/results.jsonl --attr outputs/attr/attr/results.jsonl --v5 outputs/v5/results.jsonl
"""
import argparse, importlib.util, json, os, sys

ap = argparse.ArgumentParser()
ap.add_argument("--stepa", required=True)
ap.add_argument("--attr", required=True)
ap.add_argument("--v5", required=True)
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("stepa_analysis", os.path.join("tools", "stepa_analysis.py"))
sa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sa)
D1, dd1 = sa.read(a.stepa, "1", "lib")
H2, dh2 = sa.read(a.attr, "0", "H2")
L5, dl5 = sa.read(a.v5, "0", "L")
R = json.load(open(os.path.join("tools", "attr_runs.json")))
tasks = sorted({x.split("_d0_")[0] for x in R["new_runs"]})
complete = [t for t in tasks if all((t, s) in r for r in (D1, H2) for s in sa.SEEDS)]
c = sa.compare(H2, D1, complete)  # D1 minus H2
c["mean_score_p_mc"] = sa.mc_p(c["_E"])
n = len(complete)
out = {"tasks": len(tasks), "tasks_complete": n, "tasks_excluded": len(tasks) - n, "duplicates": {"d1": dd1, "H2": dh2},
       "fully_correct_points": {"d1": sa.fc_points(D1, complete), "H2": sa.fc_points(H2, complete)},
       "d1 - H2": {"effect_fc_points": c["effect_fc_points"], "effect_fc_points_unrounded": 100 * sum(c["_D"]) / (4 * n),
                   "tasks_up": c["tasks_up"], "tasks_down": c["tasks_down"], "tasks_tied": c["tasks_tied"],
                   "p_exact": c["p_exact"], "effect_mean_score_points": c["effect_mean_score_points"],
                   "effect_mean_score_points_unrounded": 100 * sum(c["_E"]) / n, "mean_score_p_mc": c["mean_score_p_mc"]}}
# arithmetic identity check (per task, fully correct counts): (d1 - H2) = (d1 - L) + (L - H2), L = v5 arm L
if all((t, s) in L5 for t in complete for s in sa.SEEDS):
    dl = sa.compare(L5, D1, complete)["_D"]
    lh = sa.compare(H2, L5, complete)["_D"]
    out["identity_check"] = {"holds_per_task": all(x == y + z for x, y, z in zip(c["_D"], dl, lh)),
                             "Delta_L_points": round(100 * sum(dl) / (4 * n), 1), "L_minus_H2_points": round(100 * sum(lh) / (4 * n), 1)}
print(json.dumps(out, indent=1))
