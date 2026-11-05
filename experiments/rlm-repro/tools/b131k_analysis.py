"""Pre-registered analysis of the 131K prompt-effect experiment on new windows (docs/gap1-go-stop-rules.md, "131K prompt
effect on new windows"; PROPOSED 2026-11-06, written before any run). Prints AGGREGATES, anonymous task indices and the
window / dataset ids of tools/b131k_pick.json only (never context text, questions, labels, gold answers, prompts,
replies or model text).

Usage (from experiments/rlm-repro/), after the run:
    .venv/bin/python -I tools/b131k_analysis.py --results outputs/b131k/b131k/results.jsonl \
        --shards <the six 131K test shards> [--after-rerun] [--json <path>]
--pick (default tools/b131k_pick.json) gives the windows and their tasks. Several results files may be given
comma-separated (session rows first, then re-run rows); the first executed copy of a run id is used. --expect-model
(default qwen3-4b-instruct-2507): every executed row must carry this model name, otherwise the script refuses (exit 4).

Arms (stepa_analysis.read): P' = depth 0 arm "Pc", L = depth 0 arm "L"; seeds 1-4.
Confirmatory family "long-input window replication" (one test, alpha = 0.05, no Holm): C1 = L - P'. Per task, fully
correct summed (= averaged) over the 4 seeds; exact two-sided paired sign-flip permutation test with the task as the unit
(stepa_analysis.compare / exact_p). Mean score secondary (Monte Carlo, 200,000 sign flips, RNG seed 20261026).
Pre-registered secondary (not part of the family's decision): C1 at the WINDOW level (per window the mean over its
complete tasks of the seed-averaged fully-correct difference; exact two-sided sign-flip test over the windows, 2^n
patterns), and the number of windows with the sign of the H-131K result (L - P' = +10.0 points, positive), with the
numbers of opposite-sign and zero windows.
Data rules (as for the window replication): a run counts with its recorded score whatever its status; the first
executed copy of a run id is used; a task is complete if all 8 runs (2 arms x 4 seeds) were executed. If any of the 320
runs is missing (no row or skipped_budget), the script refuses (exit 2) unless --after-rerun is given (the single re-run
session is finished); incomplete tasks are then excluded and reported. Rows of tasks outside the pick: refused (exit 2).
The analysis runs once.
EXPLORATORY (no confirmatory claim; uncorrected): per-dataset and per-window effects; base rates per arm (fully correct
per seed and seed-averaged, mean score); process measures per arm (stepa_analysis.process) with context overflows and
root calls at the 2,048-token cap; scorer sensitivity: C1 without the LABEL tasks whose gold label is a substring of
another label of its dataset (count only); G4 binding counts per arm (as tools/h131k_exploratory.py: tasks and runs in
which a cut of 2,000 / 5,000 / 8,192 / 20,000 characters removes more than 10 characters of stdout in >= 1 turn,
n - (c - 1) > 10 for a block with n stdout characters; >= 3 tasks = testable); and, descriptive only, the H-131K
result (+10.0 points on 35 tasks) and the window replication's 16K L - P per dataset next to C1 per dataset.
"""
import argparse, ast, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
wa = load("wrep_analysis", os.path.join(HERE, "wrep_analysis.py"))
SEEDS = sa.SEEDS
REF_H131K = 10.0  # H-131K, L - P' (35 tasks), fully correct points
CUTS, MIN_REMOVED, G4_MIN_TASKS = (2000, 5000, 8192, 20000), 10, 3


def model_check(paths, expect):
    bad, n = Counter(), 0
    for p in paths:
        for line in open(p):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("status") in (None, "", "skipped_budget"):
                continue
            n += 1
            if d.get("model") != expect:
                bad[str(d.get("model"))] += 1
    return n, bad


def raw_rows(paths, tasks):
    """First executed copy per run id: stdout lengths per turn and process flags (numeric fields only)."""
    seen, out = set(), {}
    for p in paths:
        for line in open(p):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("status") in (None, "", "skipped_budget") or d["run_id"] in seen or d.get("task_id") not in tasks:
                continue
            seen.add(d["run_id"])
            out[(d["task_id"], str(d.get("arm")), str(d.get("seed")))] = {
                "stdout": [max(t.get("stdout_chars") or [0]) for t in d.get("turn_outputs") or []],
                "overflow": bool(d.get("context_overflow")), "at_cap": (d.get("root_calls_at_max_tokens") or 0) > 0}
    return out


def binding(raw, complete):
    out = {}
    for arm in ("Pc", "L"):
        rs = {k: v for k, v in raw.items() if k[1] == arm and k[0] in complete}
        a = {"runs": len(rs), "context_overflow_runs": sum(v["overflow"] for v in rs.values()),
             "runs_with_root_call_at_max_tokens": sum(v["at_cap"] for v in rs.values())}
        for c in CUTS:
            sub = [k for k, v in rs.items() if any(n - (c - 1) > MIN_REMOVED for n in v["stdout"])]
            raw_over = [k for k, v in rs.items() if any(n > c for n in v["stdout"])]
            t = len({k[0] for k in sub})
            a[str(c)] = {"tasks_removes_over_10": t, "runs_removes_over_10": len(sub),
                         "tasks_raw_over_c": len({k[0] for k in raw_over}), "runs_raw_over_c": len(raw_over),
                         "g4_binds_in_>=3_tasks": t >= G4_MIN_TASKS}
        out["P'" if arm == "Pc" else "L"] = a
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--pick", default=os.path.join(HERE, "b131k_pick.json"))
    ap.add_argument("--wrep", default=os.path.join(HERE, "..", "outputs", "wrep", "wrep", "results.jsonl"))
    ap.add_argument("--wrep-pick", default=os.path.join(HERE, "window_pick.json"))
    ap.add_argument("--expect-model", default="qwen3-4b-instruct-2507")
    ap.add_argument("--after-rerun", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    paths = a.results.split(",")
    pick = json.load(open(a.pick))
    windows = [(f"{w['dataset']}/w{w['window_id']}", w["dataset"], [f"oolong_{i}" for i in w["task_ids"]]) for w in pick["windows"]]
    tasks_all = sorted(t for _, _, ts in windows for t in ts)
    if len(tasks_all) != 40 or len(set(tasks_all)) != 40:
        print("pick must list 40 distinct tasks"); return 1
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    ds_of = {t: ds for _, ds, ts in windows for t in ts}

    n_rows, bad = model_check(paths, a.expect_model)
    print(f"executed rows {n_rows}; rows with another model than {a.expect_model}: {sum(bad.values())} {dict(bad)}")
    if bad:
        print("rows of another model; refusing"); return 4
    Pp, dP = wa.read_all(paths, "0", "Pc")
    L, dL = wa.read_all(paths, "0", "L")
    arms = {"P'": Pp, "L": L}
    missing = {n: sum((t, s) not in r for t in tasks_all for s in SEEDS) for n, r in arms.items()}
    complete = [t for t in tasks_all if all((t, s) in r for r in arms.values() for s in SEEDS)]
    incomplete = [anon[t] for t in tasks_all if t not in complete]
    outside = sorted({k[0] for r in arms.values() for k in r} - set(tasks_all))
    print(f"runs missing per arm {missing}; complete tasks {len(complete)} of 40; rows of tasks outside the pick: {len(outside)}")
    if outside:
        print("results contain tasks outside the pre-registered 40; refusing"); return 2
    if sum(missing.values()) and not a.after_rerun:
        print("incomplete data: the data rule requires the single re-run session first (then --after-rerun); refusing")
        return 2
    if not complete:
        print("no complete tasks"); return 1

    c1 = sa.compare(Pp, L, complete)
    p_mean = sa.mc_p(c1["_E"])
    rejected = c1["p_exact"] < 0.05
    strip = lambda c: {k: (round(v, 6) if k == "p_exact" else v) for k, v in c.items() if not k.startswith("_")}

    # window level (pre-registered secondary)
    D_of, E_of = dict(zip(complete, c1["_D"])), dict(zip(complete, c1["_E"]))
    win_rows, win_means = [], []
    for w, ds, ts in windows:
        tt = [t for t in ts if t in complete]
        row = {"window": w, "dataset": ds, "tasks_complete": len(tt)}
        if tt:
            m = 100 * sum(D_of[t] for t in tt) / (len(SEEDS) * len(tt))
            row.update({"P'_fc_points": sa.fc_points(Pp, tt), "L_fc_points": sa.fc_points(L, tt), "L - P' fc_points": round(m, 1),
                        "L - P' mean_score_points": round(100 * sum(E_of[t] for t in tt) / len(tt), 1)})
            win_means.append(m)
        win_rows.append(row)
    win = {"windows": len(win_means), "mean_of_window_means_points": round(sum(win_means) / len(win_means), 1),
           "p_exact_windows": wa.exact_p_float(win_means), "windows_same_sign_as_h131k": sum(m > 0 for m in win_means),
           "windows_opposite_sign": sum(m < 0 for m in win_means), "windows_zero": sum(abs(m) < 1e-12 for m in win_means),
           "sign_h131k": "+"}

    # exploratory: per dataset, with the 16K window replication's L - P on the same datasets (descriptive)
    wrep16 = {}
    if os.path.exists(a.wrep) and os.path.exists(a.wrep_pick):
        wp = json.load(open(a.wrep_pick))
        ds16 = {f"oolong_{i}": w["dataset"] for w in wp["windows"] for i in w["task_ids"]}
        P16, _ = sa.read(a.wrep, "0", "P")
        L16, _ = sa.read(a.wrep, "0", "L")
        for ds in sorted(set(ds_of.values())):
            tt = [t for t, d in ds16.items() if d == ds and all((t, s) in P16 and (t, s) in L16 for s in SEEDS)]
            if tt:
                wrep16[ds] = {"tasks": len(tt), "L - P fc_points_16k": sa.compare(P16, L16, tt)["effect_fc_points"]}
    per_ds = {}
    for ds in sorted(set(ds_of.values())):
        tt = [t for t in complete if ds_of[t] == ds]
        if tt:
            per_ds[ds] = {"tasks": len(tt), "P'": sa.fc_points(Pp, tt), "L": sa.fc_points(L, tt),
                          "L - P'": strip(sa.compare(Pp, L, tt)), "window_replication_16k": wrep16.get(ds)}

    # exploratory: scorer sensitivity (shards read in memory; counts only)
    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    import pyarrow.parquet as pq
    ids = [int(t.split("_")[1]) for t in tasks_all]
    rows, labels_ds = {}, {}
    for p in a.shards.split(","):
        for x in pq.read_table(p, filters=[("id", "in", ids)], columns=["id", "dataset", "answer_type", "answer"]).to_pylist():
            rows[f"oolong_{x['id']}"] = x
        for ds in sorted(set(ds_of.values())):
            labels_ds.setdefault(ds, set()).update(r.oracle_label_set(p, ds))
    if sorted(rows) != tasks_all or any(rows[t]["dataset"] != ds_of[t] for t in tasks_all):
        print("shards do not hold the 40 tasks with the pick's datasets; refusing"); return 1
    collide = []
    for t in tasks_all:
        if rows[t]["answer_type"] == "ANSWER_TYPE.LABEL":
            g = str(ast.literal_eval(str(rows[t]["answer"]))[0]).lower()
            if any(g != l.lower() and g in l.lower() for l in labels_ds[ds_of[t]]):
                collide.append(t)
    rows.clear()
    keep = [t for t in complete if t not in collide]
    sens = {"label_tasks_with_substring_collision": len(collide), "tasks_used": len(keep), "L - P'": strip(sa.compare(Pp, L, keep))}

    rep = {
        "model": a.expect_model, "runs_missing_per_arm": missing, "tasks_complete": len(complete), "tasks_incomplete": incomplete,
        "duplicate_runs_ignored": {"P'": dP, "L": dL}, "after_rerun": a.after_rerun,
        "fully_correct_points_seed_averaged": {"P'": sa.fc_points(Pp, complete), "L": sa.fc_points(L, complete)},
        "fully_correct_per_seed": {n: {s: sum(x[(t, s)]["score"] == 1.0 for t in complete) for s in SEEDS} for n, x in arms.items()},
        "mean_score_points": {n: round(100 * sum(x[(t, s)]["score"] for t in complete for s in SEEDS) / (4 * len(complete)), 1)
                              for n, x in arms.items()},
        "confirmatory_C1_L_minus_Pprime": {**strip(c1), "p_mean_score_monte_carlo": round(p_mean, 6), "alpha": 0.05,
                                           "family": "long-input window replication (one test, no Holm)", "detected": rejected},
        "secondary_window_level": {"test": win, "windows": win_rows},
        "mde_caveat": sa.MDE_NOTE.replace("depth-1 noise is unknown (no reliable earlier depth-1 data); if it equals depth-0 noise, the",
                                          "the noise at 131K on these datasets is unknown; if it equals 16K depth-0 noise, the"),
        "exploratory": {"per_dataset": per_ds, "process_P'": sa.process(Pp, complete), "process_L": sa.process(L, complete),
                        "g4_binding_counts": binding(raw_rows(paths, set(complete)), set(complete)),
                        "scorer_sensitivity_without_label_substring_collisions": sens,
                        "h131k_reference": {"L - P' fc_points": REF_H131K, "tasks": 35, "note": "trec_coarse, upstream instruction; descriptive only"}},
    }
    print(json.dumps(rep, indent=1))
    print()
    print(f"C1 L - P' ({len(complete)} tasks x 4 seeds): {c1['effect_fc_points']:+.1f} points, {c1['tasks_up']} up / "
          f"{c1['tasks_down']} down / {c1['tasks_tied']} tied, exact p = {c1['p_exact']:.6f}, alpha 0.05 -> "
          + ("DETECTED" if rejected else "NOT DETECTED (no effect >= the MDE detected; not 'no effect')")
          + f"; mean score {c1['effect_mean_score_points']:+.1f}, p = {p_mean:.6f}")
    print(f"window level: mean of {win['windows']} window means {win['mean_of_window_means_points']:+.1f}, exact p = "
          f"{win['p_exact_windows']:.4f}; {win['windows_same_sign_as_h131k']} same sign as H-131K (+), "
          f"{win['windows_opposite_sign']} opposite, {win['windows_zero']} zero")
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
