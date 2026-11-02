"""Analysis of the oracle sub-call experiment (docs/gap1-go-stop-rules.md, "Oracle sub-call experiment"; PROPOSED
2026-11-02, written before any oracle run). Reuses functions of tools/stepa_analysis.py without modifying it.

Usage (from experiments/rlm-repro/):
    python -I tools/oracle_analysis.py --stepa outputs/stepA/results.jsonl --oracle outputs/oracle/results.jsonl \
        --v5 outputs/v5/results.jsonl [--shard16k <validation-00003-of-00009.parquet>] [--after-rerun]
Dry runs (check that the script runs; output meaningless by construction):
    python -I tools/oracle_analysis.py --stepa outputs/stepA/results.jsonl --oracle outputs/v5/results.jsonl \
        --oracle-depth 0 --oracle-arm L --v5 outputs/v5/results.jsonl     (v5 arm L as a stand-in: mirrors Step A)
    python -I tools/oracle_analysis.py --stepa outputs/stepA/results.jsonl --oracle <mock results.jsonl> \
        --v5 outputs/v5/results.jsonl                                       (mock output: incomplete, refused)

Confirmatory test (family "mechanism"; Holm over the family, which has this one test, so alpha = 0.05):
d1_oracle − d1, with d1 = Step A (same 40 tasks, seeds 1–4). Per task, fully correct averaged over the 4 seeds; exact
two-sided paired sign-flip permutation test with the task as the unit (stepa_analysis.compare / exact_p); mean score
secondary (Monte Carlo, 200,000 flips, stepa_analysis.mc_p).
Oracle-use condition (analogue of G3): the result is read as being about sub-model accuracy only if >= 5 of the 40 tasks
have >= 1 oracle-answered sub-call in >= 2 of the 4 seeds; otherwise it is reported as "oracle rarely used" (no reading).
Pre-registered readings (oracle-use condition met; reading of "not detected" as amended 2026-11-02): detected increase
-> the sub-model's single-question label accuracy limits recursion's contribution on this task; not detected -> no
overall effect >= the MDE detected; because only about a third of runs can be affected (51 of 160 in Step A) and the rest
are expected to run almost unchanged under fixed seeds, the effect is diluted, so this does not rule out a sub-model
bottleneck in the affected runs; detected decrease -> not anticipated, reported as such.
Secondary (pre-registered 2026-11-02, before any oracle run; not part of the family's confirmatory decision): the same
test restricted to the 18 tasks of tools/oracle_secondary_tasks.json (Step A tasks with >= 1 completed single-question
sub-call in >= 2 of 4 seeds); reported with Holm over {confirmatory, secondary} (the confirmatory decision itself stays
at alpha = 0.05 within the family). Scope: the oracle covers only single-question sub-calls (about a third of Step A's runs
used them), so this is an upper-bound analysis of that sub-call type, not a method.
Exploratory (no confirmatory claim): d1_oracle − d0(L) (v5 arm L); share of sub-calls and of runs and tasks touched by the
oracle; fully correct among oracle runs with and without oracle replies, and (with --shard16k) among Step A runs with and
without completed single-question sub-calls (detected with the runner's OracleTable) and the reply length of Step A's
single-question sub-calls (the oracle's reply is a bare label: format changes as well as accuracy); process measures;
determinism check (added 2026-11-02): share of oracle runs identical to the Step A run of the same task and seed, at the
results level (same final response, iterations, attempted sub-calls and score) and at the trajectory level (every root
response identical), overall and for runs with / without oracle replies; root code that does not use sub-call replies
(added 2026-11-02, a heuristic lower bound, per arm): among runs whose code calls a sub-call function, the share in which
no reply is ever referenced (no sub-call result nested in another expression, and no later read of a name derived from
sub-call results, by the binding rules of tools/strategy_analysis.py, except as the receiver of append / extend).
Data rules (as for Step A and Step A-131K): a run counts with its recorded score whatever its status; runs not executed
(missing or skipped_budget) are re-run once before the analysis (--after-rerun); the analysis runs once, and without
--after-rerun the script refuses incomplete data; tasks still incomplete after the re-run are excluded and reported; the
first executed copy of a run id is used. Output: aggregates and anonymous task indices only (no dataset text).
"""
import argparse, ast, hashlib, importlib.util, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
SEEDS = sa.SEEDS
FAMILY = ["oracle"]  # family "mechanism"; later tests are appended here and Holm runs over all of them
MDE_NOTE = ("MDE caveat: ~13 points at 40 tasks x 4 seeds if depth-1 noise equals 16K depth-0 noise "
            "(results/power-mde-16k.md); depth-1 noise is unverified. Not detected means \"no effect >= the MDE detected\", "
            "not \"no effect\".")


def oracle_counts(path, depth, arm):
    """(task, seed) -> (oracle-answered sub-calls, single questions without gold), first executed copy."""
    out = {}
    for line in open(path):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        k = (str(d.get("task_id")), str(d.get("seed")))
        if str(d.get("depth")) != depth or str(d.get("arm")) != arm or k[1] not in SEEDS or k in out:
            continue
        if d.get("status") in (None, "", "skipped_budget"):
            continue
        out[k] = (d.get("subcalls_oracle") or 0, d.get("subcalls_oracle_no_gold") or 0)
    return out


def holm(tests, alpha=0.05):
    res, alive = {}, True
    for i, (name, p) in enumerate(sorted(tests, key=lambda x: x[1])):
        a_i = alpha / (len(tests) - i)
        rej = alive and p < a_i
        res[name] = {"p": round(p, 6), "alpha": a_i, "rejected": rej}
        alive = rej
    return res


ACCUM = ("append", "extend", "update", "add", "insert")


def traj_iters(results_path, run_id):
    """Iteration records of a run's trajectory (non-JSON lines skipped); None if there is no readable trajectory."""
    tdir = os.path.join(os.path.dirname(os.path.abspath(results_path)), "trajectories", run_id)
    its = []
    for fn in (os.listdir(tdir) if os.path.isdir(tdir) else []):
        for l in open(os.path.join(tdir, fn)):
            try:
                it = json.loads(l)
            except json.JSONDecodeError:
                continue
            if isinstance(it, dict) and "iteration" in it:
                its.append(it)
    return its or None


def run_rows(path, depth, arm):
    """(task, seed) -> raw row, first executed copy (fields read: run_id, response, iterations, subcalls_attempted, score)."""
    out = {}
    for line in open(path):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        k = (str(d.get("task_id")), str(d.get("seed")))
        if str(d.get("depth")) != depth or str(d.get("arm")) != arm or k[1] not in SEEDS or k in out:
            continue
        if d.get("status") in (None, "", "skipped_budget"):
            continue
        out[k] = d
    return out


def replies_unused(its, st):
    """None if the run's code makes no sub-call; else True if no sub-call reply is ever referenced (heuristic)."""
    trees = []
    for it in its:
        for cb in it.get("code_blocks") or []:
            try:
                trees.append(ast.parse(cb.get("code") or ""))
            except SyntaxError:
                pass
    state = st.State()
    for t in trees:
        st.bind(t, state)
    if not any(st.calls_llm(t, state.fn) for t in trees):
        return None
    for t in trees:
        parent = {c: n for n in ast.walk(t) for c in ast.iter_child_nodes(n)}
        for n in ast.walk(t):
            if isinstance(n, ast.Call) and st.calls_llm(n, state.fn) and not any(
                    isinstance(a, ast.Call) and a is not n and st.calls_llm(a, state.fn) for a in ast.walk(n)):
                p = parent.get(n)
                if isinstance(p, ast.Expr):
                    continue
                if isinstance(p, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and p.value is n and all(
                        st.targets(x) for x in (p.targets if isinstance(p, ast.Assign) else [p.target])):
                    continue
                if isinstance(p, ast.Call) and isinstance(p.func, ast.Attribute) and p.func.attr in ACCUM and n in p.args:
                    continue
                return False  # reply used directly inside another expression
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in state.sub:
                p = parent.get(n)
                if isinstance(p, ast.Attribute) and p.attr in ACCUM:
                    continue
                return False
    return True


def stepa_single_question_runs(stepa_path, shard):
    """Step A runs with >= 1 completed single-question sub-call, by the runner's own OracleTable (as the oracle would
    have seen them; completed sub-calls only, from the trajectories' rlm_calls)."""
    import pyarrow.parquet as pq

    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(shard, columns=["id", "dataset", "context_window_text",
                                                                          "context_window_text_with_labels"]).to_pylist()}
    base = os.path.dirname(os.path.abspath(stepa_path))
    tables, flag, no_traj, reply_chars = {}, {}, 0, []
    seen = set()
    for line in open(stepa_path):
        d = json.loads(line)
        k = (str(d["task_id"]), str(d["seed"]))
        if str(d.get("depth")) != "1" or d.get("arm") != "lib" or k[1] not in SEEDS or k in seen:
            continue
        if d.get("status") in (None, "", "skipped_budget"):
            continue
        seen.add(k)
        if k[0] not in tables:
            x = rows[k[0]]
            tables[k[0]] = r.OracleTable(x["context_window_text"], x["context_window_text_with_labels"])
        tdir = os.path.join(base, "trajectories", d["run_id"])
        n, it_found = 0, False
        for fn in (os.listdir(tdir) if os.path.isdir(tdir) else []):
            for l in open(os.path.join(tdir, fn)):
                try:
                    it = json.loads(l)
                except json.JSONDecodeError:
                    continue
                if "iteration" not in it:
                    continue
                it_found = True
                for cb in it.get("code_blocks") or []:
                    for c in (cb.get("result") or {}).get("rlm_calls") or []:
                        if tables[k[0]].answer(c.get("prompt"))[1] == "oracle":
                            n += 1
                            reply_chars.append(len(c.get("response") or "") if isinstance(c.get("response"), str) else 0)
        if not it_found:
            no_traj += 1
            continue
        flag[k] = n
    return flag, no_traj, reply_chars


def rate(runs, keys):
    keys = list(keys)
    return {"runs": len(keys), "fully_correct_pct": round(100 * sum(runs[k]["score"] == 1.0 for k in keys) / len(keys), 1) if keys else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stepa", required=True)
    ap.add_argument("--oracle", required=True)
    ap.add_argument("--v5", required=True)
    ap.add_argument("--oracle-depth", default="1")
    ap.add_argument("--oracle-arm", default="oracle")
    ap.add_argument("--shard16k")
    ap.add_argument("--after-rerun", action="store_true")
    ap.add_argument("--secondary-tasks", default=os.path.join(HERE, "oracle_secondary_tasks.json"))
    ap.add_argument("--json")
    a = ap.parse_args()
    D1, d_d1 = sa.read(a.stepa, "1", "lib")
    OR, d_or = sa.read(a.oracle, a.oracle_depth, a.oracle_arm)
    L, d_l = sa.read(a.v5, "0", "L")
    OC = oracle_counts(a.oracle, a.oracle_depth, a.oracle_arm)
    tasks_all = sorted({k[0] for k in list(D1) + list(L)})
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    missing = {t: [s for s in SEEDS if (t, s) not in OR] for t in tasks_all}
    n_missing = sum(len(v) for v in missing.values())
    if n_missing and not a.after_rerun:
        print(json.dumps({"refused": "incomplete oracle data; re-run the missing runs first (data rule), then use --after-rerun",
                          "oracle_runs_found": len(OR), "runs_missing": n_missing,
                          "tasks_incomplete": sum(bool(v) for v in missing.values())}, indent=1))
        return 2
    complete = [t for t in tasks_all if all((t, s) in r for r in (D1, OR, L) for s in SEEDS)]
    incomplete = [anon[t] for t in tasks_all if t not in complete]
    if not complete:
        print("no complete tasks"); return 1

    c = sa.compare(D1, OR, complete)   # confirmatory: d1_oracle − d1
    p_mean = sa.mc_p(c["_E"])
    fam = holm([("oracle", c["p_exact"])])
    sec_ids = json.load(open(a.secondary_tasks))["task_ids"]
    sec_tasks = [t for t in complete if int(t.split("_")[1]) in set(sec_ids)]
    c2 = sa.compare(D1, OR, sec_tasks) if sec_tasks else None
    sec = None
    if c2:
        h2 = holm([("confirmatory", c["p_exact"]), ("secondary", c2["p_exact"])])
        sec = {**{k: v for k, v in c2.items() if not k.startswith("_")}, "p_exact": round(c2["p_exact"], 6),
               "p_mean_score_monte_carlo": round(sa.mc_p(c2["_E"]), 6), "tasks_listed": len(sec_ids), "tasks_complete": len(sec_tasks),
               "fully_correct_points": {"d1 (Step A)": sa.fc_points(D1, sec_tasks), "d1_oracle": sa.fc_points(OR, sec_tasks)},
               "holm_over_confirmatory_and_secondary": h2,
               "note": "secondary: not part of the family's confirmatory decision"}
    use_tasks = [t for t in complete if sum(OC.get((t, s), (0, 0))[0] > 0 for s in SEEDS) >= 2]
    use_ok = len(use_tasks) >= 5
    detected = fam["oracle"]["rejected"]
    if not use_ok:
        reading = "oracle rarely used: no reading about sub-model accuracy"
    elif detected and c["effect_fc_points"] > 0:
        reading = "detected increase: single-question label accuracy of the sub-model limits recursion's contribution on this task"
    elif detected:
        reading = "detected decrease: not anticipated; correct single-question labels lowered accuracy"
    else:
        reading = ("not detected: no overall effect >= the MDE detected; because only about a third of runs can be affected "
                   "(51 of 160 in Step A) and the rest are expected to run almost unchanged under fixed seeds, the effect is "
                   "diluted, so this does not rule out a sub-model bottleneck in the affected runs")
    # exploratory
    cl = sa.compare(L, OR, complete)
    keys = [(t, s) for t in complete for s in SEEDS]
    att = sum(OR[k]["attempted"] for k in keys)
    orc = sum(OC.get(k, (0, 0))[0] for k in keys)
    touched = [k for k in keys if OC.get(k, (0, 0))[0] > 0]
    per_touched = sorted(OC[k][0] for k in touched)
    expl = {
        "d1_oracle_minus_d0_L (v5 arm L)": {**{k: v for k, v in cl.items() if not k.startswith("_")}, "p_exact": round(cl["p_exact"], 6)},
        "oracle_use": {"subcalls_attempted": att, "subcalls_oracle_answered": orc,
                       "share_of_subcalls_pct": round(100 * orc / att, 1) if att else None,
                       "subcalls_to_sub_model_completed": sum(OR[k]["completed"] for k in keys),
                       "subcalls_to_sub_model_failed": sum(OR[k]["failed"] for k in keys),
                       "single_question_without_gold_sent_on": sum(OC.get(k, (0, 0))[1] for k in keys),
                       "runs_touched": len(touched), "runs": len(keys),
                       "share_of_runs_pct": round(100 * len(touched) / len(keys), 1),
                       "tasks_touched_in_any_seed": len({k[0] for k in touched}),
                       "oracle_replies_per_touched_run_median_max": [statistics.median(per_touched), per_touched[-1]] if per_touched else None},
        "fully_correct_oracle_runs_with_oracle_replies": rate(OR, touched),
        "fully_correct_oracle_runs_without": rate(OR, [k for k in keys if k not in set(touched)]),
        "process_d1_stepA": sa.process(D1, complete), "process_d1_oracle": sa.process(OR, complete),
    }
    # determinism check and unused sub-call replies
    stx = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    RS, RO = run_rows(a.stepa, "1", "lib"), run_rows(a.oracle, a.oracle_depth, a.oracle_arm)
    det = {"with_oracle_replies": [0, 0, 0, 0], "without_oracle_replies": [0, 0, 0, 0]}  # runs, results-identical, traj-comparable, traj-identical
    unused = {"stepA": [0, 0, 0], "oracle": [0, 0, 0]}  # runs with readable code, runs with sub-calls in code, of which replies never referenced
    sig = lambda d: (d.get("response"), d.get("iterations"), d.get("subcalls_attempted"), d.get("score"))
    for k in keys:
        g = det["with_oracle_replies" if OC.get(k, (0, 0))[0] > 0 else "without_oracle_replies"]
        g[0] += 1
        g[1] += sig(RS[k]) == sig(RO[k])
        ts, to = traj_iters(a.stepa, RS[k]["run_id"]), traj_iters(a.oracle, RO[k]["run_id"])
        if ts and to:
            g[2] += 1
            h = lambda its: hashlib.sha256(json.dumps([str(i.get("response")) for i in its]).encode()).hexdigest()
            g[3] += h(ts) == h(to)
        for name, its in (("stepA", ts), ("oracle", to)):
            if its:
                u = replies_unused(its, stx)
                unused[name][0] += 1
                if u is not None:
                    unused[name][1] += 1
                    unused[name][2] += u
    expl["determinism_vs_stepA"] = {gname: {"runs": v[0], "results_identical": v[1],
                                            "results_identical_pct": round(100 * v[1] / v[0], 1) if v[0] else None,
                                            "trajectory_comparable": v[2], "trajectory_identical": v[3],
                                            "trajectory_identical_pct": round(100 * v[3] / v[2], 1) if v[2] else None}
                                    for gname, v in det.items()}
    expl["subcall_replies_never_referenced"] = {arm: {"runs_with_trajectory": v[0], "runs_with_subcalls_in_code": v[1],
                                                      "replies_never_referenced": v[2],
                                                      "pct": round(100 * v[2] / v[1], 1) if v[1] else None}
                                                for arm, v in unused.items()}
    if a.shard16k:
        flag, no_traj, reply_chars = stepa_single_question_runs(a.stepa, a.shard16k)
        if reply_chars:
            q = statistics.quantiles(reply_chars, n=10) if len(reply_chars) > 1 else [reply_chars[0]] * 9
            expl["stepA_single_question_reply_chars"] = {"subcalls": len(reply_chars), "median": statistics.median(reply_chars),
                                                         "p10": round(q[0], 1), "p90": round(q[8], 1),
                                                         "note": "the oracle reply is the bare label"}
        sq = [k for k in keys if flag.get(k, 0) > 0]
        expl["stepA_runs_with_single_question_subcalls"] = {**rate(D1, sq), "runs_without_trajectory_skipped": no_traj}
        expl["stepA_runs_without"] = rate(D1, [k for k in keys if k in flag and flag[k] == 0])
        both = [k for k in sq if k in set(touched)]
        expl["runs_touched_in_both_arms_(same_task_and_seed)"] = len(both)
    strip = {k: v for k, v in c.items() if not k.startswith("_")}
    rep = {
        "tasks_complete": len(complete), "tasks_incomplete": incomplete,
        "duplicate_runs_ignored": {"stepA": d_d1, "oracle": d_or, "v5_L": d_l},
        "fully_correct_points_seed_averaged": {"d0_L (v5)": sa.fc_points(L, complete), "d1 (Step A)": sa.fc_points(D1, complete),
                                               "d1_oracle": sa.fc_points(OR, complete)},
        "fully_correct_per_seed_d1_oracle": {s: sum(OR[(t, s)]["score"] == 1.0 for t in complete) for s in SEEDS},
        "confirmatory_d1_oracle_minus_d1": {**strip, "p_exact": round(c["p_exact"], 6), "p_mean_score_monte_carlo": round(p_mean, 6),
                                            "tasks_up_ids": [anon[t] for t, d in zip(complete, c["_D"]) if d > 0],
                                            "tasks_down_ids": [anon[t] for t, d in zip(complete, c["_D"]) if d < 0]},
        "holm_family_mechanism": fam,
        "secondary_18_tasks": sec,
        "oracle_use_condition": {"tasks_with_oracle_reply_in_ge_2_of_4_seeds": len(use_tasks), "threshold": 5, "met": use_ok},
        "reading": reading, "mde_caveat": MDE_NOTE,
        "scope": "upper-bound analysis of single-question sub-calls only, not a method",
        "exploratory": expl,
    }
    print(json.dumps(rep, indent=1))
    print(f"\nConfirmatory (family mechanism): d1_oracle − d1 = {c['effect_fc_points']:+.1f} points ({len(complete)} tasks x 4 seeds), "
          f"exact p = {c['p_exact']:.4f}, Holm alpha {fam['oracle']['alpha']} -> " + ("DETECTED" if detected else "NOT DETECTED")
          + f"; oracle use: {len(use_tasks)} tasks -> {reading}")
    if sec:
        print(f"Secondary (18 listed tasks, {sec['tasks_complete']} complete): d1_oracle − d1 = {sec['effect_fc_points']:+.1f} points, "
              f"exact p = {sec['p_exact']:.4f}, Holm over confirmatory and secondary: alpha "
              f"{sec['holm_over_confirmatory_and_secondary']['secondary']['alpha']} -> "
              + ("DETECTED" if sec["holm_over_confirmatory_and_secondary"]["secondary"]["rejected"] else "NOT DETECTED"))
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
