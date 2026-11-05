"""Pre-registered analysis of the second-model experiment (Qwen3-8B at 16K; docs/gap1-go-stop-rules.md, "Second
model"; PROPOSED 2026-11-06, written before any second-model run). Prints AGGREGATES and anonymous task indices only
(never context text, questions, labels, gold answers, prompts, replies or model text).

Usage (from experiments/rlm-repro/), after the main sessions:
    .venv/bin/python -I tools/m8b_analysis.py --results <session 1 results.jsonl>,<session 2 ...>[,<re-run rows>] \
        --shard <validation-00003-of-00009.parquet> [--after-rerun] [--json <path>]
Several results files may be given comma-separated (session rows in session order, then re-run rows); the first executed
copy of a run id is used. --v5 and --stepa (defaults outputs/v5/results.jsonl, outputs/stepA/results.jsonl) are read for
the exploratory comparison with Qwen3-4B only. --expect-model (default qwen3-8b): every executed row must carry this
model name, otherwise the script refuses (exit 4); the dry runs with Qwen3-4B stand-ins pass qwen3-4b-instruct-2507.

Arms (stepa_analysis.read): P = depth 0 arm "P", L = depth 0 arm "L", d1 = depth 1 arm "lib"; seeds 1-4; the 40 h40 tasks.
Confirmatory family "second model" (Holm over its two tests: the smaller p at 0.025, the other at 0.05 only if the first
is rejected): T1 = L - P and T2 = d1 - L. Per task, fully correct summed (= averaged) over the 4 seeds; exact two-sided
paired sign-flip permutation test with the task as the unit (stepa_analysis.compare / exact_p). Mean score secondary
(Monte Carlo, 200,000 sign flips, stepa_analysis.mc_p, RNG seed 20261026).
G3 (as for Step A): T2 is read as a recursion effect only if >= 5 of the 40 tasks have >= 1 completed sub-call in >= 2
of the 4 d1 seeds; otherwise "availability, not use".
REGISTERED READING of T2 (not a test): the 8B's single-question sub-call accuracy a (as tools/wrep_analysis.py: completed
d1 sub-calls whose prompt contains exactly one context question with a gold label, the runner's OracleTable rule; reply
parsed with strategy_analysis.parse_label to trec_coarse's label set, lower-cased; accuracy among parsable replies) is
placed on the Qwen3-4B dose-response of the noisy-oracle experiment (fully correct, 16K, h40: L 41.9; d1 with the 4B
sub-model 38.1 at 72.0% accuracy; bare labels at q = 0.73 41.9, q = 0.90 43.1, q = 1 50.6). Bands: a < 80% "sub-model
like" (4B analogue of T2 from -3.8 to 0.0 points); 80% <= a < 95% "between" (0.0 to +1.2); a >= 95% "near the oracle"
(up to +8.7). No band if fewer than 30 parsable replies. The analogue assumes the 4B's root behaviour and its L baseline.
Data rules (as for the window replication): a run counts with its recorded score whatever its status; the first executed
copy of a run id is used; a task is complete if all 12 runs (3 arms x 4 seeds) were executed. If any of the 480 runs is
missing (no row or skipped_budget), the script refuses (exit 2) unless --after-rerun is given (the single re-run session
is finished); incomplete tasks are then excluded and reported. Rows of other tasks: refused (exit 2). The analysis runs
once.
EXPLORATORY (no confirmatory claim; uncorrected): d1 - P; process measures per arm (stepa_analysis.process) with context
overflows, depth-0 root calls at the 2,048-token cap, think-tag counts; results per context window (2 windows) and per
half of h40 (the 20 tasks of v2-v4 / the 20 added for option H); the sub-call accuracy per window; the comparison with
Qwen3-4B on the same tasks and seeds (v5 and Step A): per-task difference of the two models' T1 and of their T2, exact
sign-flip p. The exact T2 (a fraction) is printed for tools/wrep_t2_decomposition.py --expect-t2.
"""
import argparse, importlib.util, json, os, sys
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
wa = load("wrep_analysis", os.path.join(HERE, "wrep_analysis.py"))
SEEDS = sa.SEEDS
REF_4B = {"L": 41.9, "d1": 38.1, "q073": 41.9, "q090": 43.1, "oracle": 50.6, "subcall_accuracy_pct": 72.0}
BANDS = [(80.0, "sub-model like", (-3.8, 0.0)), (95.0, "between", (0.0, 1.2)), (1000.0, "near the oracle", (None, 8.7))]
MIN_PARSABLE = 30


def band_of(acc_pct, parsable):
    if acc_pct is None or parsable < MIN_PARSABLE:
        return None
    for hi, name, rng in BANDS:
        if acc_pct < hi:
            return {"band": name, "four_b_analogue_T2_points": rng}


def reading(band, t2_rejected, t2_effect, g3_pass):
    if not g3_pass:
        return "G3 failed: availability, not use; no recursion reading and no accuracy reading"
    if band is None:
        return "no accuracy reading (fewer than 30 parsable single-question replies)"
    b = band["band"]
    if not t2_rejected:
        if b == "near the oracle":
            return ("T2 not detected; the 4B analogue (+8.7 points) is also below the MDE (~13), so the accuracy "
                    "mechanism is not tested by T2 at this power")
        return f"T2 not detected; consistent with the 4B mechanism (band {b}: the 4B analogue is below the MDE)"
    if t2_effect > 0:
        if b == "near the oracle":
            return "T2 detected increase; consistent with the accuracy mechanism of the 4B noisy-oracle experiment"
        return (f"T2 detected increase at band {b}; not explained by single-question accuracy as in the 4B; other "
                "differences between the models (root strategy, share of delegating runs) are candidates [Syn]")
    return "T2 detected decrease; reported as such (the 4B mechanism predicts at most -3.8 points at sub-model-like accuracy)"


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


def extra_process(paths, tasks):
    """Counts of process fields that stepa_analysis.read does not keep (first executed copy per run id)."""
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
            arm = "d1" if str(d.get("depth")) == "1" else str(d.get("arm"))
            o = out.setdefault(arm, Counter())
            o["runs"] += 1
            o["context_overflow_runs"] += bool(d.get("context_overflow"))
            o["runs_with_root_call_at_max_tokens"] += (d.get("root_calls_at_max_tokens") or 0) > 0
            o["root_responses_checked"] += d.get("root_responses_checked") or 0
            o["root_responses_with_think_tag"] += d.get("root_responses_with_think_tag") or 0
            o["subcall_responses_checked"] += d.get("subcall_responses_checked") or 0
            o["subcall_responses_with_think_tag"] += d.get("subcall_responses_with_think_tag") or 0
            o["status_" + str(d.get("status"))] += 1
    return {k: dict(v) for k, v in sorted(out.items())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--shard", required=True)
    ap.add_argument("--v5", default=os.path.join(HERE, "..", "outputs", "v5", "results.jsonl"))
    ap.add_argument("--stepa", default=os.path.join(HERE, "..", "outputs", "stepA", "results.jsonl"))
    ap.add_argument("--traj-dirs", default="")
    ap.add_argument("--expect-model", default="qwen3-8b")
    ap.add_argument("--after-rerun", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    paths = a.results.split(",")
    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    tasks_all = sorted(f"oolong_{i}" for i in r.TASK_SETS["h40"])
    order = [f"oolong_{i}" for i in r.TASK_SETS["h40"]]
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}

    n_rows, bad = model_check(paths, a.expect_model)
    print(f"executed rows {n_rows}; rows with another model than {a.expect_model}: {sum(bad.values())} {dict(bad)}")
    if bad:
        print("rows of another model; refusing"); return 4
    P, dP = wa.read_all(paths, "0", "P")
    L, dL = wa.read_all(paths, "0", "L")
    D1, dD = wa.read_all(paths, "1", "lib")
    arms = {"P": P, "L": L, "d1": D1}
    missing = {n: sum((t, s) not in x for t in tasks_all for s in SEEDS) for n, x in arms.items()}
    complete = [t for t in tasks_all if all((t, s) in x for x in arms.values() for s in SEEDS)]
    incomplete = [anon[t] for t in tasks_all if t not in complete]
    outside = sorted({k[0] for x in arms.values() for k in x} - set(tasks_all))
    print(f"runs missing per arm {missing}; complete tasks {len(complete)} of 40; rows of tasks outside h40: {len(outside)}")
    if outside:
        print("results contain tasks outside h40; refusing"); return 2
    if sum(missing.values()) and not a.after_rerun:
        print("incomplete data: the data rule requires the single re-run session first (then --after-rerun); refusing")
        return 2
    if not complete:
        print("no complete tasks"); return 1

    t1, t2 = sa.compare(P, L, complete), sa.compare(L, D1, complete)
    fam = wa.holm([("L - P", t1["p_exact"]), ("d1 - L", t2["p_exact"])])
    p1_mean, p2_mean = sa.mc_p(t1["_E"]), sa.mc_p(t2["_E"])
    g3_tasks = [t for t in complete if sum(D1[(t, s)]["completed"] > 0 for s in SEEDS) >= 2]
    g3_pass = len(g3_tasks) >= 5
    t2_exact = Fraction(100 * sum(t2["_D"]), len(SEEDS) * len(complete))
    strip = lambda c: {k: (round(v, 6) if k == "p_exact" else v) for k, v in c.items() if not k.startswith("_")}

    # sub-call accuracy (shard read in memory; counts only)
    import pyarrow.parquet as pq
    ids = [int(t.split("_")[1]) for t in tasks_all]
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(a.shard, filters=[("id", "in", ids)]).to_pylist()}
    if sorted(rows) != tasks_all or any(rows[t]["dataset"] != "trec_coarse" for t in tasks_all):
        print("the shard does not hold the 40 h40 trec_coarse tasks; refusing"); return 1
    labels = sorted(r.oracle_label_set(a.shard, "trec_coarse"))
    parse_label = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py")).parse_label
    tables = {t: r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"]) for t in complete}
    win_of = {t: rows[t]["context_window_id"] for t in tasks_all}
    rows.clear()
    rid = wa.run_ids(paths, "1", "lib")
    acc = wa.subcall_accuracy(r, parse_label, [d for d in a.traj_dirs.split(",") if d], rid, tables,
                              {t: labels for t in complete}, complete)
    tables.clear()
    pct = lambda x, y: round(100 * x / y, 1) if y else None

    def agg(tt):
        s = [sum(acc[t][i] for t in tt) for i in range(5)]
        return {"single_question_subcalls_with_gold": s[0], "parsable": s[1], "correct": s[2],
                "parsable_pct": pct(s[1], s[0]), "accuracy_pct_among_parsable": pct(s[2], s[1]),
                "d1_runs_with_single_question_subcall": s[3], "d1_runs_without_trajectory": s[4]}
    acc_all = agg(complete)
    band = band_of(acc_all["accuracy_pct_among_parsable"], acc_all["parsable"])

    # exploratory: windows, halves, comparison with Qwen3-4B
    per_win = {}
    for w in sorted(set(win_of.values())):
        tt = [t for t in complete if win_of[t] == w]
        if tt:
            per_win[f"window {w}"] = {"tasks": len(tt), "P": sa.fc_points(P, tt), "L": sa.fc_points(L, tt), "d1": sa.fc_points(D1, tt),
                                      "L - P": strip(sa.compare(P, L, tt)), "d1 - L": strip(sa.compare(L, D1, tt)),
                                      "subcall_accuracy": agg(tt)}
    halves = {}
    for name, tt0 in (("v2-v4 20", order[:20]), ("option-H 20", order[20:])):
        tt = [t for t in tt0 if t in complete]
        if tt:
            halves[name] = {"tasks": len(tt), "L - P": strip(sa.compare(P, L, tt)), "d1 - L": strip(sa.compare(L, D1, tt))}
    cmp4 = None
    if os.path.exists(a.v5) and os.path.exists(a.stepa):
        P4, _ = sa.read(a.v5, "0", "P")
        L4, _ = sa.read(a.v5, "0", "L")
        D4, _ = sa.read(a.stepa, "1", "lib")
        tt = [t for t in complete if all((t, s) in x for x in (P4, L4, D4) for s in SEEDS)]
        fc = lambda x, t: sum(x[(t, s)]["score"] == 1.0 for s in SEEDS)
        dd1 = [(fc(L, t) - fc(P, t)) - (fc(L4, t) - fc(P4, t)) for t in tt]
        dd2 = [(fc(D1, t) - fc(L, t)) - (fc(D4, t) - fc(L4, t)) for t in tt]
        cmp4 = {"tasks": len(tt), "four_b": {"P": sa.fc_points(P4, tt), "L": sa.fc_points(L4, tt), "d1": sa.fc_points(D4, tt)},
                "T1_8b_minus_4b_points": round(100 * sum(dd1) / (len(SEEDS) * len(tt)), 1), "T1_p_exact": round(sa.exact_p(dd1), 6),
                "T2_8b_minus_4b_points": round(100 * sum(dd2) / (len(SEEDS) * len(tt)), 1), "T2_p_exact": round(sa.exact_p(dd2), 6)}

    rep = {
        "model": a.expect_model, "runs_missing_per_arm": missing, "tasks_complete": len(complete), "tasks_incomplete": incomplete,
        "duplicate_runs_ignored": {"P": dP, "L": dL, "d1": dD}, "after_rerun": a.after_rerun,
        "fully_correct_points_seed_averaged": {"P": sa.fc_points(P, complete), "L": sa.fc_points(L, complete),
                                               "d1": sa.fc_points(D1, complete)},
        "fully_correct_per_seed": {n: {s: sum(x[(t, s)]["score"] == 1.0 for t in complete) for s in SEEDS} for n, x in arms.items()},
        "confirmatory_T1_L_minus_P": {**strip(t1), "p_mean_score_monte_carlo": round(p1_mean, 6)},
        "confirmatory_T2_d1_minus_L": {**strip(t2), "p_mean_score_monte_carlo": round(p2_mean, 6), "exact_points": str(t2_exact)},
        "holm_family_second_model": fam,
        "G3": {"tasks_with_completed_subcall_in_ge_2_of_4_seeds": len(g3_tasks), "threshold": 5, "passed": g3_pass,
               "reading_of_T2": "recursion effect" if g3_pass else "availability, not use"},
        "registered_reading_T2_by_subcall_accuracy": {"subcall_accuracy_d1": acc_all, "band": band, "reference_4b": REF_4B,
                                                      "min_parsable": MIN_PARSABLE,
                                                      "reading": reading(band, fam["d1 - L"]["rejected"], t2["effect_fc_points"], g3_pass)},
        "mde_caveat": sa.MDE_NOTE + " Qwen3-8B noise is unknown.",
        "exploratory": {"d1 - P": strip(sa.compare(P, D1, complete)),
                        "process_P": sa.process(P, complete), "process_L": sa.process(L, complete), "process_d1": sa.process(D1, complete),
                        "process_extra": extra_process(paths, set(complete)), "per_window": per_win, "per_half": halves,
                        "comparison_with_qwen3_4b": cmp4},
    }
    print(json.dumps(rep, indent=1))
    print()
    for name, c, pm in (("T1 L - P", t1, p1_mean), ("T2 d1 - L", t2, p2_mean)):
        h = fam[name.split(" ", 1)[1]]
        print(f"{name} ({len(complete)} tasks x 4 seeds): {c['effect_fc_points']:+.1f} points, {c['tasks_up']} up / "
              f"{c['tasks_down']} down / {c['tasks_tied']} tied, exact p = {c['p_exact']:.6f}, Holm alpha {h['alpha']} -> "
              + ("DETECTED" if h["rejected"] else "NOT DETECTED (no effect >= the MDE detected; not 'no effect')")
              + f"; mean score {c['effect_mean_score_points']:+.1f}, p = {pm:.6f}")
    print(f"T2 exact: {t2_exact} points (for tools/wrep_t2_decomposition.py --expect-t2)")
    print(f"G3: {len(g3_tasks)} tasks -> " + ("recursion effect" if g3_pass else "availability, not use"))
    print(f"single-question sub-call accuracy: {acc_all['accuracy_pct_among_parsable']}% of {acc_all['parsable']} parsable "
          f"({acc_all['single_question_subcalls_with_gold']} with gold); band {band['band'] if band else None}; "
          f"reading: {rep['registered_reading_T2_by_subcall_accuracy']['reading']}")
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
