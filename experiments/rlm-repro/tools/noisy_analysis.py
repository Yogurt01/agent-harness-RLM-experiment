"""Analysis of the noisy-oracle dose-response experiment (docs/gap1-go-stop-rules.md, "Noisy-oracle dose-response
experiment"; PROPOSED 2026-11-02, written before any noisy-oracle run). Reuses tools/stepa_analysis.py and
tools/oracle_analysis.py without modifying them.

Usage (from experiments/rlm-repro/):
    python -I tools/noisy_analysis.py --stepa outputs/stepA/results.jsonl --oracle outputs/oracle/results.jsonl \
        --noisy073 outputs/noisy/noisy073/results.jsonl --noisy090 outputs/noisy/noisy090/results.jsonl [--after-rerun] [--full]
Dry runs (output meaningless by construction):
    ... --noisy073 outputs/stepA/results.jsonl --noisy073-arm lib --noisy090 outputs/oracle/results.jsonl --noisy090-arm oracle
                         (stand-ins: q = 0.73 := Step A, q = 0.90 := the oracle run)
    ... --noisy073 <mock>/noisy073/results.jsonl --noisy090 <mock>/noisy090/results.jsonl   (mock output: refused)

Arms (per task and seed; 40 option-H tasks x seeds 1-4): d1 = Step A (version 7); oracle = version 13 (q = 1);
noisy073 / noisy090 = the noisy-oracle runs (q = 0.73 / 0.90). Cost-saving rule: only the runs of tools/noisy_runs.json
are executed per condition (the 51 "affected" Step A runs with >= 1 completed single-question sub-call with gold, and a
"determinism sample" of 10 of the other 109); every other run of a noisy arm is the Step A row of the same task and seed
(reused). Reuse is allowed only if every sampled run of both conditions passes the determinism check: identical to the
Step A run at the results level (final response, iterations, attempted sub-calls, score) and at the trajectory level
(every root response), with 0 oracle-answered sub-calls. If any sampled run fails, the script refuses (exit 3); the rule
is then to run all 160 runs of both conditions (the remaining 99 per condition, in a further session that needs the
project lead's approval) and to analyse with --full, which uses only noisy rows (no reuse) and requires all 160 per arm.

Primary test (family "mechanism"): oracle − noisy073, per task fully correct averaged over the 4 seeds, exact two-sided
paired sign-flip test with the task as the unit; mean score secondary (Monte Carlo). Holm over the family {oracle test
(d1_oracle − d1, recomputed on all 40 tasks from the two files; recorded p = 6.1e-05), noisy primary}.
Secondary (not part of the family's decision): noisy073 − d1 (format at roughly matched accuracy), reported with Holm over
{primary, secondary}.
Use condition (as for the oracle): >= 5 tasks with >= 1 oracle-answered sub-call in >= 2 of 4 seeds in arm noisy073;
otherwise "noisy oracle rarely used", no reading.
Exploratory: the dose-response curve (fully correct of d1, noisy073, noisy090, oracle: over all 40 tasks, over the 18 tasks
of tools/oracle_secondary_tasks.json, and over the 51 affected runs); pairwise exact tests noisy090 − noisy073,
oracle − noisy090, noisy090 − d1 (uncorrected); realised share of wrong oracle replies per condition; oracle use;
determinism details (sample and affected runs vs Step A; affected runs vs the oracle run); process measures.
Data rules: a run counts with its recorded score whatever its status; the first executed copy of a run id is used; listed
runs not executed are re-run in one further session (approval needed) before the analysis, which then uses --after-rerun;
without it the script refuses incomplete data; tasks still incomplete are excluded and reported; the analysis runs once.
Output: aggregates and anonymous task indices only (no dataset text).
"""
import argparse, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
oa = load("oracle_analysis", os.path.join(HERE, "oracle_analysis.py"))
SEEDS = sa.SEEDS
ORACLE_P_RECORDED = 6.1e-05  # outputs/oracle_analysis.txt (rounded); the recomputed value is used and cross-checked
FAMILY = ["oracle", "noisy_primary"]  # family "mechanism"


def wrong_counts(path, depth, arm):
    """(task, seed) -> (oracle-answered, of which wrong), first executed copy."""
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
        out[k] = (d.get("subcalls_oracle") or 0, d.get("subcalls_oracle_wrong") or 0)
    return out


def key_of(run_id):
    """Step A run id -> (task, seed)."""
    t, rest = run_id.split("_d1_", 1)
    return t, rest.split("_s", 1)[1].split("_", 1)[0]


def traj_hash(path, run_id):
    its = oa.traj_iters(path, run_id)
    return hashlib.sha256(json.dumps([str(i.get("response")) for i in its]).encode()).hexdigest() if its else None


def strip(c):
    return {**{k: v for k, v in c.items() if not k.startswith("_")}, "p_exact": round(c["p_exact"], 6)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stepa", required=True)
    ap.add_argument("--oracle", required=True)
    ap.add_argument("--noisy073", required=True)
    ap.add_argument("--noisy090", required=True)
    ap.add_argument("--noisy073-arm", default="noisy073")
    ap.add_argument("--noisy090-arm", default="noisy090")
    ap.add_argument("--noisy-depth", default="1")
    ap.add_argument("--runs", default=os.path.join(HERE, "noisy_runs.json"))
    ap.add_argument("--secondary-tasks", default=os.path.join(HERE, "oracle_secondary_tasks.json"))
    ap.add_argument("--after-rerun", action="store_true")
    ap.add_argument("--full", action="store_true", help="determinism check failed and all 160 runs per condition were run")
    ap.add_argument("--json")
    a = ap.parse_args()
    lists = json.load(open(a.runs))
    affected = [key_of(x) for x in lists["affected"]]
    sample = [key_of(x) for x in lists["determinism_sample"]]
    listed = set(affected) | set(sample)

    D1, d_d1 = sa.read(a.stepa, "1", "lib")
    OR, d_or = sa.read(a.oracle, "1", "oracle")
    RS = oa.run_rows(a.stepa, "1", "lib")
    tasks_all = sorted({k[0] for k in D1})
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(tasks_all)}
    keys_all = [(t, s) for t in tasks_all for s in SEEDS]
    arms, raw, counts, dups, missing = {}, {}, {}, {}, {}
    for name, path, arm in (("noisy073", a.noisy073, a.noisy073_arm), ("noisy090", a.noisy090, a.noisy090_arm)):
        N, dups[name] = sa.read(path, a.noisy_depth, arm)
        raw[name], counts[name] = oa.run_rows(path, a.noisy_depth, arm), wrong_counts(path, a.noisy_depth, arm)
        need = keys_all if a.full else sorted(listed)
        missing[name] = [k for k in need if k not in N]
        arms[name] = N if a.full else {k: (N[k] if k in listed else D1[k]) for k in keys_all if k in N or k not in listed}
    n_missing = sum(len(v) for v in missing.values())
    if n_missing and not a.after_rerun:
        print(json.dumps({"refused": "incomplete noisy-oracle data; re-run the missing listed runs first (data rule), then use --after-rerun",
                          "runs_missing": {k: len(v) for k, v in missing.items()},
                          "runs_found": {k: len(raw[k]) for k in raw}}, indent=1))
        return 2

    # determinism check on the sampled runs (decides whether Step A rows may be reused)
    sig = lambda d: (d.get("response"), d.get("iterations"), d.get("subcalls_attempted"), d.get("score"))
    det = {}
    for name in ("noisy073", "noisy090"):
        res_id = traj_id = no_reply = present = 0
        for k in sample:
            if k not in raw[name]:
                continue
            present += 1
            res_id += sig(raw[name][k]) == sig(RS[k])
            th = traj_hash(getattr(a, name), raw[name][k]["run_id"])
            traj_id += th is not None and th == traj_hash(a.stepa, RS[k]["run_id"])
            no_reply += counts[name].get(k, (0, 0))[0] == 0
        det[name] = {"sampled_runs_present": present, "results_identical": res_id, "trajectory_identical": traj_id,
                     "without_oracle_replies": no_reply, "passed": present == len(sample) and res_id == traj_id == no_reply == present}
    det_ok = all(v["passed"] for v in det.values())
    if not det_ok and not a.full:
        print(json.dumps({"refused": "determinism check failed: per the pre-registered rule all 160 runs of both conditions "
                                     "must be run (further session, approval needed); then analyse with --full",
                          "determinism_check": det}, indent=1))
        return 3

    complete = [t for t in tasks_all if all((t, s) in r for r in (D1, OR, arms["noisy073"], arms["noisy090"]) for s in SEEDS)]
    incomplete = [anon[t] for t in tasks_all if t not in complete]
    if not complete:
        print("no complete tasks"); return 1
    N73, N90 = arms["noisy073"], arms["noisy090"]

    full40 = [t for t in tasks_all if all((t, s) in D1 and (t, s) in OR for s in SEEDS)]
    p_oracle = sa.compare(D1, OR, full40)["p_exact"]
    prim = sa.compare(N73, OR, complete)          # primary: oracle − noisy073
    fam = oa.holm([("oracle", p_oracle), ("noisy_primary", prim["p_exact"])])
    sec = sa.compare(D1, N73, complete)           # secondary: noisy073 − d1
    h2 = oa.holm([("primary", prim["p_exact"]), ("secondary", sec["p_exact"])])

    oc = counts["noisy073"]
    use_tasks = [t for t in complete if sum(oc.get((t, s), (0, 0))[0] > 0 for s in SEEDS) >= 2]
    use_ok = len(use_tasks) >= 5
    if not use_ok:
        reading = "noisy oracle rarely used: no reading"
    elif fam["noisy_primary"]["rejected"] and prim["effect_fc_points"] > 0:
        reading = ("primary detected increase (oracle > noisy073): label accuracy matters at a fixed bare-label format; lowering "
                   "accuracy from 1 to about the sub-model's level removes a detectable part of the oracle effect")
    elif fam["noisy_primary"]["rejected"]:
        reading = "primary detected decrease (noisy073 > oracle): not anticipated; reported as such"
    else:
        reading = ("primary not detected: no difference >= the MDE between perfect and sub-model-level accuracy at a fixed "
                   "bare-label format; only the affected runs can differ (51 of 160), so the effect is diluted; accuracy "
                   "alone is not shown to explain the oracle effect")
    if not use_ok:
        sec_reading = "no reading (use condition not met)"
    elif h2["secondary"]["rejected"] and sec["effect_fc_points"] > 0:
        sec_reading = ("secondary detected increase (noisy073 > d1): the bare-label format helps at roughly matched accuracy "
                       "(the sub-model's errors are structured and 4.6% of its replies unparsable, so accuracy is only roughly matched)")
    elif h2["secondary"]["rejected"]:
        sec_reading = "secondary detected decrease (d1 > noisy073): bare labels at q = 0.73 do worse than the sub-model's own replies"
    else:
        sec_reading = "secondary not detected: no format effect >= the MDE detected at roughly matched accuracy"

    # exploratory
    sec_ids = set(json.load(open(a.secondary_tasks))["task_ids"])
    t18 = [t for t in complete if int(t.split("_")[1]) in sec_ids]
    aff = [k for k in affected if k[0] in set(complete)]
    def fc_runs(r, ks):
        return round(100 * sum(r[k]["score"] == 1.0 for k in ks) / len(ks), 1) if ks else None
    curve = {"d1 (Step A; sub-model, 72.0% of parsable single-question replies correct)": D1, "noisy073 (q = 0.73)": N73,
             "noisy090 (q = 0.90)": N90, "oracle (q = 1)": OR}
    expl = {
        "dose_response_fully_correct_points": {
            "all_complete_tasks": {k: sa.fc_points(v, complete) for k, v in curve.items()},
            "18_secondary_tasks": {k: sa.fc_points(v, t18) for k, v in curve.items()} if t18 else None,
            "affected_runs_pct": {k: fc_runs(v, aff) for k, v in curve.items()},
            "affected_runs": len(aff)},
        "noisy090_minus_noisy073": strip(sa.compare(N73, N90, complete)),
        "oracle_minus_noisy090": strip(sa.compare(N90, OR, complete)),
        "noisy090_minus_d1": strip(sa.compare(D1, N90, complete)),
        "18_tasks_oracle_minus_noisy073": strip(sa.compare(N73, OR, t18)) if t18 else None,
        "18_tasks_noisy073_minus_d1": strip(sa.compare(D1, N73, t18)) if t18 else None,
    }
    for name in ("noisy073", "noisy090"):
        c = counts[name]
        ans, wr = sum(v[0] for v in c.values()), sum(v[1] for v in c.values())
        touched = [k for k in c if c[k][0] > 0]
        det_aff = [k for k in aff if k in raw[name]]
        expl[f"oracle_use_{name}"] = {
            "executed_runs": len(raw[name]), "oracle_answered": ans, "of_which_wrong": wr,
            "wrong_share_pct": round(100 * wr / ans, 1) if ans else None, "runs_touched": len(touched),
            "affected_runs_touched": sum(k in set(touched) for k in aff),
            "tasks_with_reply_in_ge_2_of_4_seeds": sum(sum(c.get((t, s), (0, 0))[0] > 0 for s in SEEDS) >= 2 for t in complete),
            "affected_runs_results_identical_to_stepA": sum(sig(raw[name][k]) == sig(RS[k]) for k in det_aff),
        }
    expl["process"] = {k: sa.process(v, complete) for k, v in (("d1", D1), ("noisy073", N73), ("noisy090", N90), ("oracle", OR))}
    rep = {
        "tasks_complete": len(complete), "tasks_incomplete": incomplete,
        "duplicate_runs_ignored": {"stepA": d_d1, "oracle": d_or, **dups},
        "runs_missing": {k: len(v) for k, v in missing.items()},
        "reuse": "none (--full)" if a.full else f"Step A rows for the {160 - len(listed)} runs not listed",
        "determinism_check": {**det, "passed": det_ok},
        "fully_correct_points_seed_averaged": {k: sa.fc_points(v, complete) for k, v in curve.items()},
        "primary_oracle_minus_noisy073": {**strip(prim), "p_mean_score_monte_carlo": round(sa.mc_p(prim["_E"]), 6),
                                          "tasks_up_ids": [anon[t] for t, d in zip(complete, prim["_D"]) if d > 0],
                                          "tasks_down_ids": [anon[t] for t, d in zip(complete, prim["_D"]) if d < 0]},
        "oracle_test_p_recomputed": round(p_oracle, 6), "oracle_test_p_recorded": ORACLE_P_RECORDED,
        "oracle_test_p_matches_record": round(p_oracle, 6) == ORACLE_P_RECORDED or abs(p_oracle - ORACLE_P_RECORDED) < 5e-7,
        "holm_family_mechanism": fam,
        "secondary_noisy073_minus_d1": {**strip(sec), "p_mean_score_monte_carlo": round(sa.mc_p(sec["_E"]), 6),
                                        "holm_over_primary_and_secondary": h2,
                                        "note": "secondary: not part of the family's decision; accuracy only roughly matched"},
        "use_condition": {"tasks_with_oracle_reply_in_ge_2_of_4_seeds_noisy073": len(use_tasks), "threshold": 5, "met": use_ok},
        "reading_primary": reading, "reading_secondary": sec_reading, "mde_caveat": oa.MDE_NOTE,
        "scope": "upper-bound analysis of single-question sub-calls only, not a method",
        "exploratory": expl,
    }
    print(json.dumps(rep, indent=1))
    print(f"\nPrimary (family mechanism): oracle − noisy073 = {prim['effect_fc_points']:+.1f} points ({len(complete)} tasks x 4 seeds), "
          f"exact p = {prim['p_exact']:.4f}, Holm alpha {fam['noisy_primary']['alpha']} -> "
          + ("DETECTED" if fam["noisy_primary"]["rejected"] else "NOT DETECTED") + f"; {reading}")
    print(f"Secondary: noisy073 − d1 = {sec['effect_fc_points']:+.1f} points, exact p = {sec['p_exact']:.4f}, Holm over primary and "
          f"secondary: alpha {h2['secondary']['alpha']} -> " + ("DETECTED" if h2["secondary"]["rejected"] else "NOT DETECTED")
          + f"; {sec_reading}")
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
