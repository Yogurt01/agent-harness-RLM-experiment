"""Pre-registered analysis of the window-replication experiment (docs/gap1-go-stop-rules.md, "Window replication";
PROPOSED 2026-11-03, written before any window-replication run). Prints AGGREGATES, anonymous task indices and the
window / dataset ids of tools/window_pick.json only (never context text, questions, labels, gold answers, prompts,
replies or model text).

Usage (from experiments/rlm-repro/), after the run:
    .venv/bin/python -I tools/wrep_analysis.py --results outputs/wrep/results.jsonl \
        --shards <test-00003>,<test-00008>,<test-00016>,<test-00020> [--after-rerun] [--json <path>]
--pick (default tools/window_pick.json) gives the windows and their tasks; --traj-dirs (default: the trajectories/
folder next to each results file) the depth-1 trajectories for the sub-call accuracy. Several results files may be given
comma-separated (session rows first, then re-run rows); the first executed copy of a run id is used.

Arms (stepa_analysis.read): P = depth 0 arm "P", L = depth 0 arm "L", d1 = depth 1 arm "lib"; seeds 1-4.
Confirmatory family "window replication" (Holm over its two tests: the smaller p at 0.025, the other at 0.05 only if the
first is rejected): T1 = L - P and T2 = d1 - L. Per task, fully correct summed (= averaged) over the 4 seeds; exact
two-sided paired sign-flip permutation test with the task as the unit (stepa_analysis.compare / exact_p). Mean score
secondary (Monte Carlo, 200,000 sign flips, stepa_analysis.mc_p, RNG seed 20261026).
Pre-registered secondary (not part of the family's decision): the same two contrasts at the WINDOW level (per window the
mean over its complete tasks of the seed-averaged fully-correct difference; exact two-sided sign-flip test over the
windows, 2^n patterns; Holm over the two window-level tests reported), and the number of windows with the sign of the
16K result (L - P: +16.9 points, positive; d1 - L: -3.8 points, negative), with the numbers of opposite-sign and zero
windows.
G3 (as for Step A): T2 is read as a recursion effect only if >= 5 of the 40 tasks have >= 1 completed sub-call in >= 2
of the 4 d1 seeds; otherwise "availability, not use".
Data rules (as before): a run counts with its recorded score whatever its status; the first executed copy of a run id
is used; a task is complete if all 12 runs (3 arms x 4 seeds) were executed. If any of the 480 runs is missing (no row
or skipped_budget), the script refuses (exit 2) unless --after-rerun is given (the single re-run session of the data
rule is finished); incomplete tasks are then excluded and reported. The analysis runs once.
EXPLORATORY (no confirmatory claim): per-dataset and per-window effects (uncorrected exact p); d1 - P; process measures
per arm; scorer sensitivity: T1 and T2 without the LABEL tasks whose gold label is a substring of another label of its
dataset (the upstream scorer's substring rule can then score a wrong label 1; count only); per-dataset and per-window
sub-call label accuracy of depth 1 (completed sub-calls whose prompt contains exactly one context question with a gold
label, the runner's OracleTable rule = tools/strategy_analysis.py's; reply parsed with strategy_analysis.parse_label to
the dataset's label set, read from the shards, lower-cased; accuracy among parsable replies, as in
results/mechanism-analysis.md) and its association with the window d1 - L (Spearman rank correlation over the windows
with >= 1 parsable reply, exact two-sided permutation p over all orderings).
"""
import argparse, importlib.util, itertools, json, math, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
SEEDS = sa.SEEDS
REF_16K = {"L - P": 16.9, "d1 - L": -3.8}  # G2 and Step A at 16K (trec_coarse), fully correct points


def read_all(paths, depth, arm):
    runs, dup = {}, 0
    for p in paths:
        r, d = sa.read(p, depth, arm)
        dup += d + sum(k in runs for k in r)
        for k, v in r.items():
            runs.setdefault(k, v)
    return runs, dup


def run_ids(paths, depth, arm):
    """(task, seed) -> run id of the first executed copy (for the trajectory lookup)."""
    out = {}
    for p in paths:
        for line in open(p):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if str(d.get("depth")) != depth or str(d.get("arm")) != arm or str(d.get("seed")) not in SEEDS:
                continue
            if d.get("status") in (None, "", "skipped_budget"):
                continue
            out.setdefault((str(d["task_id"]), str(d["seed"])), (d["run_id"], os.path.dirname(os.path.abspath(p))))
    return out


def exact_p_float(m):
    """Exact two-sided sign-flip p over all 2^n patterns of real-valued unit means."""
    m = [x for x in m if abs(x) > 1e-12]
    if not m:
        return 1.0
    t = abs(sum(m)) - 1e-9
    hits = sum(abs(sum(s * x for s, x in zip(signs, m))) >= t for signs in itertools.product((1, -1), repeat=len(m)))
    return hits / 2 ** len(m)


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    sy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return sxy / (sx * sy) if sx and sy else None


def spearman_exact_p(x, y):
    rho = spearman(x, y)
    if rho is None:
        return None, None
    hits = n = 0
    for perm in itertools.permutations(y):
        r = spearman(x, list(perm))
        n += 1
        hits += r is not None and abs(r) >= abs(rho) - 1e-12
    return rho, hits / n


def holm(tests):
    out, alive = {}, True
    for i, (name, p) in enumerate(sorted(tests, key=lambda x: x[1])):
        alpha = 0.05 / (len(tests) - i)
        rej = alive and p < alpha
        out[name] = {"p": round(p, 6), "alpha": alpha, "rejected": rej}
        alive = rej
    return out


def subcall_accuracy(r, parse_label, traj_dirs, rid, tables, labels, tasks):
    """Per task: [single-question sub-calls with gold, parsable, correct, d1 runs with >= 1 such call, runs without trajectory]."""
    cov = load("coverage_analysis", os.path.join(HERE, "coverage_analysis.py"))
    out = {}
    for t in tasks:
        T, labs = tables[t], [l.lower() for l in labels[t]]
        acc = [0, 0, 0, 0, 0]
        for s in SEEDS:
            run_id, base = rid[(t, s)]
            path = next((p for p in [os.path.join(d, run_id) for d in traj_dirs + [os.path.join(base, "trajectories")]]
                         if os.path.isdir(p)), None)
            traj = cov.traj_lines(path) if path else []
            if not any(isinstance(x, dict) and "iteration" in x for x in traj):
                acc[4] += 1
                continue
            n_run = 0
            for it in traj[1:]:
                for cb in it.get("code_blocks") or []:
                    for c in (cb.get("result") or {}).get("rlm_calls") or []:
                        h = T.hits(T.prompt_text(c.get("prompt")))
                        if len(h) != 1:
                            continue
                        gold = T.gold.get(T.questions[h[0]])
                        if gold is None:
                            continue
                        n_run += 1
                        reply = c.get("response") if isinstance(c.get("response"), str) else ""
                        lab = parse_label(reply.lower(), labs)
                        acc[1] += lab is not None
                        acc[2] += lab is not None and lab == gold.lower()
            acc[0] += n_run
            acc[3] += n_run > 0
        out[t] = acc
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--pick", default=os.path.join(HERE, "window_pick.json"))
    ap.add_argument("--traj-dirs", default="")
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
    win_of = {t: w for w, _, ts in windows for t in ts}
    ds_of = {t: ds for _, ds, ts in windows for t in ts}

    P, dP = read_all(paths, "0", "P")
    L, dL = read_all(paths, "0", "L")
    D1, dD = read_all(paths, "1", "lib")
    arms = {"P": P, "L": L, "d1": D1}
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

    t1, t2 = sa.compare(P, L, complete), sa.compare(L, D1, complete)
    fam = holm([("L - P", t1["p_exact"]), ("d1 - L", t2["p_exact"])])
    p1_mean, p2_mean = sa.mc_p(t1["_E"]), sa.mc_p(t2["_E"])
    g3_tasks = [t for t in complete if sum(D1[(t, s)]["completed"] > 0 for s in SEEDS) >= 2]
    g3_pass = len(g3_tasks) >= 5

    # window level (pre-registered secondary)
    D_of = {"L - P": dict(zip(complete, t1["_D"])), "d1 - L": dict(zip(complete, t2["_D"]))}
    E_of = {"L - P": dict(zip(complete, t1["_E"])), "d1 - L": dict(zip(complete, t2["_E"]))}
    win_rows, win_means = [], {"L - P": [], "d1 - L": []}
    for w, ds, ts in windows:
        tt = [t for t in ts if t in complete]
        row = {"window": w, "dataset": ds, "tasks_complete": len(tt)}
        if tt:
            row.update({f"{n}_fc_points": fc for n, fc in (("P", sa.fc_points(P, tt)), ("L", sa.fc_points(L, tt)), ("d1", sa.fc_points(D1, tt)))})
            for c in ("L - P", "d1 - L"):
                m = 100 * sum(D_of[c][t] for t in tt) / (len(SEEDS) * len(tt))
                row[f"{c} fc_points"] = round(m, 1)
                row[f"{c} mean_score_points"] = round(100 * sum(E_of[c][t] for t in tt) / len(tt), 1)
                win_means[c].append(m)
        win_rows.append(row)
    win_tests = {}
    for c in ("L - P", "d1 - L"):
        ms = win_means[c]
        ref = REF_16K[c]
        win_tests[c] = {"windows": len(ms), "mean_of_window_means_points": round(sum(ms) / len(ms), 1),
                        "p_exact_windows": exact_p_float(ms),
                        "windows_same_sign_as_16k": sum((m > 0) if ref > 0 else (m < 0) for m in ms),
                        "windows_opposite_sign": sum((m < 0) if ref > 0 else (m > 0) for m in ms),
                        "windows_zero": sum(abs(m) < 1e-12 for m in ms), "sign_16k": "+" if ref > 0 else "-"}
    win_holm = holm([(c, win_tests[c]["p_exact_windows"]) for c in win_tests])

    # exploratory: per dataset
    strip = lambda c: {k: (round(v, 6) if k == "p_exact" else v) for k, v in c.items() if not k.startswith("_")}
    per_ds = {}
    for ds in sorted(set(ds_of.values())):
        tt = [t for t in complete if ds_of[t] == ds]
        if tt:
            per_ds[ds] = {"tasks": len(tt), "P": sa.fc_points(P, tt), "L": sa.fc_points(L, tt), "d1": sa.fc_points(D1, tt),
                          "L - P": strip(sa.compare(P, L, tt)), "d1 - L": strip(sa.compare(L, D1, tt))}

    # exploratory: scorer sensitivity and sub-call accuracy (shards read in memory; counts only)
    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    import pyarrow.parquet as pq

    ids = [int(t.split("_")[1]) for t in tasks_all]
    rows, labels_ds = {}, {}
    for p in a.shards.split(","):
        for x in pq.read_table(p, filters=[("id", "in", ids)]).to_pylist():
            rows[f"oolong_{x['id']}"] = x
        for ds in sorted(set(ds_of.values())):
            labels_ds.setdefault(ds, set()).update(r.oracle_label_set(p, ds))
    if sorted(rows) != tasks_all or any(rows[t]["dataset"] != ds_of[t] for t in tasks_all):
        print("shards do not hold the 40 tasks with the pick's datasets; refusing"); return 1
    import ast
    collide = []
    for t in tasks_all:
        if rows[t]["answer_type"] == "ANSWER_TYPE.LABEL":
            g = str(ast.literal_eval(str(rows[t]["answer"]))[0]).lower()
            if any(g != l.lower() and g in l.lower() for l in labels_ds[ds_of[t]]):
                collide.append(t)
    keep = [t for t in complete if t not in collide]
    sens = {"label_tasks_with_substring_collision": len(collide), "tasks_used": len(keep),
            "L - P": strip(sa.compare(P, L, keep)), "d1 - L": strip(sa.compare(L, D1, keep))}

    parse_label = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py")).parse_label
    tables = {t: r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"]) for t in complete}
    rid = run_ids(paths, "1", "lib")
    acc = subcall_accuracy(r, parse_label, [d for d in a.traj_dirs.split(",") if d], rid, tables,
                           {t: sorted(labels_ds[ds_of[t]]) for t in complete}, complete)
    pct = lambda x, y: round(100 * x / y, 1) if y else None

    def agg(tt):
        s = [sum(acc[t][i] for t in tt) for i in range(5)]
        return {"single_question_subcalls_with_gold": s[0], "parsable": s[1], "correct": s[2],
                "parsable_pct": pct(s[1], s[0]), "accuracy_pct_among_parsable": pct(s[2], s[1]),
                "d1_runs_with_single_question_subcall": s[3], "d1_runs_without_trajectory": s[4]}
    acc_ds = {ds: agg([t for t in complete if ds_of[t] == ds]) for ds in per_ds}
    acc_win = {w: agg([t for t in ts if t in complete]) for w, _, ts in windows}
    xs, ys, used = [], [], []
    for (w, _, ts), m in zip([x for x in windows if any(t in complete for t in x[2])], win_means["d1 - L"]):
        if acc_win[w]["accuracy_pct_among_parsable"] is not None:
            xs.append(acc_win[w]["accuracy_pct_among_parsable"]); ys.append(m); used.append(w)
    rho, rho_p = spearman_exact_p(xs, ys) if len(xs) >= 3 else (None, None)

    rep = {
        "runs_missing_per_arm": missing, "tasks_complete": len(complete), "tasks_incomplete": incomplete,
        "duplicate_runs_ignored": {"P": dP, "L": dL, "d1": dD}, "after_rerun": a.after_rerun,
        "fully_correct_points_seed_averaged": {"P": sa.fc_points(P, complete), "L": sa.fc_points(L, complete),
                                               "d1": sa.fc_points(D1, complete)},
        "fully_correct_per_seed": {n: {s: sum(rr[(t, s)]["score"] == 1.0 for t in complete) for s in SEEDS} for n, rr in arms.items()},
        "confirmatory_T1_L_minus_P": {**strip(t1), "p_mean_score_monte_carlo": round(p1_mean, 6)},
        "confirmatory_T2_d1_minus_L": {**strip(t2), "p_mean_score_monte_carlo": round(p2_mean, 6)},
        "holm_family_window_replication": fam,
        "G3": {"tasks_with_completed_subcall_in_ge_2_of_4_seeds": len(g3_tasks), "threshold": 5, "passed": g3_pass,
               "reading_of_T2": "recursion effect" if g3_pass else "availability, not use"},
        "secondary_window_level": {"tests": win_tests, "holm_over_the_two_window_tests": win_holm, "windows": win_rows},
        "mde_caveat": sa.MDE_NOTE,
        "exploratory": {
            "per_dataset": per_ds,
            "d1 - P": strip(sa.compare(P, D1, complete)),
            "process_P": sa.process(P, complete), "process_L": sa.process(L, complete), "process_d1": sa.process(D1, complete),
            "scorer_sensitivity_without_label_substring_collisions": sens,
            "subcall_label_accuracy_d1": {"label_set_sizes": {ds: len(v) for ds, v in sorted(labels_ds.items())},
                                          "per_dataset": acc_ds, "per_window": acc_win, "all": agg(complete)},
            "association_window_accuracy_vs_window_d1_minus_L": {"windows_used": used, "spearman_rho": None if rho is None else round(rho, 3),
                                                                 "p_exact_permutation": None if rho_p is None else round(rho_p, 4)},
        },
    }
    print(json.dumps(rep, indent=1))
    print()
    for name, c, pm in (("T1 L - P", t1, p1_mean), ("T2 d1 - L", t2, p2_mean)):
        h = fam[name.split(" ", 1)[1]]
        print(f"{name} ({len(complete)} tasks x 4 seeds): {c['effect_fc_points']:+.1f} points, {c['tasks_up']} up / "
              f"{c['tasks_down']} down / {c['tasks_tied']} tied, exact p = {c['p_exact']:.6f}, Holm alpha {h['alpha']} -> "
              + ("DETECTED" if h["rejected"] else "NOT DETECTED (no effect >= the MDE detected; not 'no effect')")
              + f"; mean score {c['effect_mean_score_points']:+.1f}, p = {pm:.6f}")
    print(f"G3: {len(g3_tasks)} tasks -> " + ("recursion effect" if g3_pass else "availability, not use"))
    for c, w in win_tests.items():
        print(f"window level {c}: mean of {w['windows']} window means {w['mean_of_window_means_points']:+.1f}, exact p = "
              f"{w['p_exact_windows']:.4f} (Holm {'rejected' if win_holm[c]['rejected'] else 'not rejected'}); "
              f"{w['windows_same_sign_as_16k']} same sign as 16K ({w['sign_16k']}), {w['windows_opposite_sign']} opposite, {w['windows_zero']} zero")
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
