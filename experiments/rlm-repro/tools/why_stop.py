"""Exploratory, post hoc (all results known): why the general-harness changes stopped, and how much room is left.

No test, no decision, no label changed. Stored rows and trajectories only (../analysis-raw, outputs/). Aggregates only:
the output holds counts, means, variances and task-free summaries; no task id, label, question, reply or context text.

Usage (from experiments/rlm-repro/):
  .venv/bin/python -I -B tools/why_stop.py --raw ../../../analysis-raw --tokenizer <tokenizer.json>
      --data <LongBench-v2 data.json> --shards '<shards glob>' --out <json>
Modules: tools/mi_analysis.py (loaders; pins cg_analysis, mi_budget, so_analysis, cqd1_score, coverage_v2, cf_failure).
"""
import argparse, collections, importlib.machinery, importlib.util, itertools, json, math, os, statistics, sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
Z = 1.959963984540054 + 0.8416212335729143  # two-sided alpha 0.05, power 0.80 (normal approximation, as docs/cf2-draft.md)


def mod(name):
    loader = importlib.machinery.SourceFileLoader(name.replace(".py", ""), os.path.join(HERE, name))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(m)
    return m


def sens(D, d_obs, n_tasks):
    """D: per-task differences (score fraction, mean over seeds). MDE at n_tasks and tasks needed for |d_obs|."""
    sd = statistics.stdev(D)
    return {"sd_per_task": round(sd, 4), "mde_points": round(100 * Z * sd / math.sqrt(n_tasks), 2),
            "observed_points": round(d_obs, 4),
            "tasks_needed_80pct": (math.ceil((Z * sd / abs(d_obs / 100)) ** 2) if d_obs else None)}


def var(xs):
    return statistics.variance(xs) if len(xs) > 1 else 0.0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    ma = mod("mi_analysis.py")
    cg = ma.load("cg_analysis.py")
    bud = ma.load("mi_budget.py")
    sa = ma.load("so_analysis.py")
    sc = ma.load("cqd1_score.py")
    cnt = bud.Count(a.tokenizer)
    raw = a.raw
    off = lambda r: float(cg.official(r))
    out = {}

    # ---------------------------------------------------------------- rows (S1 keyed (task, seed))
    b1r = ma.s1_keyed(ma.stored_rows(raw, ma.COMP["s1"], "B1R"))
    tasks = sorted({t for t, _ in b1r})

    def arm_rows(kernels, arm):
        rows = {}
        for k in kernels:
            want, _ = ma.registered(k)
            got, _ = ma.merge_rows(raw, k)
            rows.update({i: got[i] for i in want if i in got and i.endswith("_" + arm)})
        return ma.s1_keyed(rows)

    arms = {"SO": ma.s1_keyed(ma.stored_rows(raw, ["so/so-s1-a", "so/so-s1-b"], "SO")),
            "MI": arm_rows(ma.MAIN["s1"], "MI"), "NEU": arm_rows(ma.NEU_KERNELS, "NEU")}
    b2_path = os.path.join(raw, "cg", "b2-oolong", "cg_b2", "results.jsonl")
    cf_path = os.path.join(raw, "cg", "cf-oolong", "cg_cf", "results.jsonl")
    b2 = cg.oolong_rows([b2_path], "B2")
    cf = cg.oolong_rows([cf_path], "CF")
    b1, b1_tasks = cg.b1_s1()
    me = cg.oolong_rows([os.path.join(raw, "me", "oolong-s1", "me", "results.jsonl")], "ME")
    info = {"B1'": {k: ma.run_info(bud, cnt, r, td) for k, (r, td) in b1r.items()}}
    for n, rows in arms.items():
        info[n] = {k: ma.run_info(bud, cnt, r, td) for k, (r, td) in rows.items()}
    b2_td = os.path.join(raw, "cg", "b2-oolong", "cg_b2", "trajectories")
    info["B2"] = {k: ma.run_info(bud, cnt, r, b2_td) for k, r in b2.items()}
    out["rows"] = {"B1'": len(b1r), **{n: len(v) for n, v in arms.items()}, "B2": len(b2), "CF": len(cf), "B1": len(b1),
                   "ME": len(me), "tasks": len(tasks), "b1_tasks_equal": b1_tasks == tasks}

    # ---------------------------------------------------------------- 1. sensitivity
    S = cg.SEEDS
    def per_task(a_rows, b_rows, score=off, seeds=S):  # b - a, mean over seeds, fraction
        return [statistics.mean(score(b_rows.get((t, s))) - score(a_rows.get((t, s))) for s in seeds) for t in tasks]
    b1r_rows = {k: r for k, (r, _) in b1r.items()}
    mi_rows = {k: r for k, (r, _) in arms["MI"].items()}
    so_rows = {k: r for k, (r, _) in arms["SO"].items()}
    neu_rows = {k: r for k, (r, _) in arms["NEU"].items()}
    cap_b1 = ma.capped(b1r_rows, info["B1'"], ma.B_STAR)
    cap_mi = ma.capped(mi_rows, info["MI"], ma.B_STAR)
    cap_neu = ma.capped(neu_rows, info["NEU"], ma.B_STAR)
    capsc = lambda x: (x or {}).get("score", 0.0)
    D_cf = per_task(b2, cf)
    D_so = per_task(b1r_rows, so_rows)
    D_mi_c = per_task(cap_b1, cap_mi, score=capsc)
    D_mi_u = per_task(b1r_rows, mi_rows)
    D_me = per_task(b1, me, seeds=(1,))
    out["sensitivity"] = {
        "CF_minus_B2_official": sens(D_cf, 100 * statistics.mean(D_cf), 40),
        "SO_minus_B1R_official": sens(D_so, 100 * statistics.mean(D_so), 40),
        "MI_minus_B1R_ceiling": sens(D_mi_c, 100 * statistics.mean(D_mi_c), 40),
        "MI_minus_B1R_official": sens(D_mi_u, 100 * statistics.mean(D_mi_u), 40),
        "ME_minus_B1_official_seed1": sens(D_me, 100 * statistics.mean(D_me), 40),
        "B2_minus_B1R_official": sens(per_task(b1r_rows, b2), 100 * statistics.mean(per_task(b1r_rows, b2)), 40)}

    # ---------------------------------------------------------------- 2. noise from a prompt change (S1, official score)
    def within_var(rows):
        return statistics.mean(var([off(rows.get((t, s))) for s in S]) for t in tasks)
    seed_pairs = [off(b1r_rows[(t, s)]) - off(b1r_rows[(t, u)]) for t in tasks for s, u in itertools.combinations(S, 2)]
    ref = {"b1r_within_task_seed_variance": round(within_var(b1r_rows), 5),
           "b1r_seed_pair_diff_variance": round(var(seed_pairs), 5), "b1r_seed_pairs": len(seed_pairs),
           "b1r_seed_pairs_score_differs": sum(x != 0 for x in seed_pairs)}
    noise = {"reference_B1R_seeds": ref}
    for n, rows in (("SO", so_rows), ("MI", mi_rows), ("NEU", neu_rows), ("B2", b2)):
        pair = [off(rows.get(k)) - off(b1r_rows[k]) for k in sorted(b1r_rows)]
        D = per_task(b1r_rows, rows)
        exp = (within_var(rows) + within_var(b1r_rows)) / len(S)
        ia, ib = info[n], info["B1'"]
        keys = sorted(k for k in ib if k in ia)
        dl = collections.Counter((bool(ib[k]["subcalls"]), bool(ia[k]["subcalls"])) for k in keys)
        noise[n] = {"pairs": len(pair), "pair_diff_variance": round(var(pair), 5),
                    "pairs_score_differs": sum(x != 0 for x in pair),
                    "arm_within_task_seed_variance": round(within_var(rows), 5),
                    "task_diff_variance": round(var(D), 5), "task_diff_variance_expected_from_seeds": round(exp, 5),
                    "task_excess_variance": round(var(D) - exp, 5),
                    "delegation": {"both": dl[(True, True)], "neither": dl[(False, False)],
                                   "only_B1R": dl[(True, False)], "only_arm": dl[(False, True)],
                                   "flipped": dl[(True, False)] + dl[(False, True)]}}
    out["prompt_noise"] = noise

    # ---------------------------------------------------------------- 3. room on S1 with B1'
    ib = info["B1'"]
    by_task = collections.defaultdict(list)
    for (t, s), r in b1r_rows.items():
        by_task[t].append((off(r), bool(ib[(t, s)]["subcalls"]), cg.fc(r)))
    rep, rep_fc, replaced, no_deleg_task = [], [], 0, 0
    for t in tasks:
        runs = by_task[t]
        deleg = [x for x in runs if x[1]]
        if not deleg:
            no_deleg_task += 1
        best = max(deleg, key=lambda x: x[0]) if deleg else None
        for sco, d, f in runs:
            if not d and best is not None:
                rep.append(best[0]); rep_fc.append(best[2]); replaced += 1
            else:
                rep.append(sco); rep_fc.append(f)
    best_any = [max(x[0] for x in by_task[t]) for t in tasks]
    best_any_fc = [any(x[2] for x in by_task[t]) for t in tasks]
    room = {"b1r_official": round(100 * statistics.mean(off(r) for r in b1r_rows.values()), 3),
            "b1r_fc": round(100 * statistics.mean(cg.fc(r) for r in b1r_rows.values()), 3),
            "a_no_subcall_runs": sum(not v["subcalls"] for v in ib.values()), "a_runs_replaced": replaced,
            "a_tasks_without_delegating_run": no_deleg_task,
            "a_official_if_replaced": round(100 * statistics.mean(rep), 3), "a_fc_if_replaced": round(100 * statistics.mean(rep_fc), 3),
            "a_best_seed_per_task_official": round(100 * statistics.mean(best_any), 3),
            "a_best_seed_per_task_fc": round(100 * statistics.mean(best_any_fc), 3)}
    # (c) coverage v2.1 at the end of each B1' run
    ns = argparse.Namespace(shards=a.shards, data=a.data)
    ctx = ma.contexts(ns, tasks, [], [])
    cv, cf_ = ma.load("coverage_v2.py"), ma.load("cf_failure.py")
    ca = cf_.load("cqd1_analysis.py")
    cov, cache = {}, {}
    for k, (r, td) in sorted(b1r.items()):
        tid = r["task_id"]
        if tid not in cache:
            cache.clear()
            cache[tid] = cv.Ctx(ctx[tid])
        try:
            turns = cf_.turns_of(r, td)
        except (ValueError, cf_.Fail):
            turns = None
        if turns:
            cov[k] = cv.measure(cache[tid], turns, len(turns), ca)["coverage"]
    del ctx, cache
    hi = [k for k in cov if cov[k] >= 0.90]
    lo = [k for k in cov if cov[k] < 0.90]
    grp = lambda ks: {"runs": len(ks), "official": round(100 * statistics.mean(off(b1r_rows[k]) for k in ks), 3) if ks else None,
                      "fc": round(100 * statistics.mean(cg.fc(b1r_rows[k]) for k in ks), 3) if ks else None,
                      "with_subcall": sum(bool(ib[k]["subcalls"]) for k in ks),
                      "budget_mean": round(statistics.mean(ib[k]["budget"] for k in ks), 1) if ks else None}
    room["c_coverage_mean_check"] = round(statistics.mean(cov.values()), 4)
    room["c_cov_ge_090"] = grp(hi)
    room["c_cov_lt_090"] = grp(lo)
    room["c_tasks_with_a_cov_ge_090_run"] = len({k[0] for k in hi})
    # within task: tasks with both kinds of run; mean over those tasks of (mean high - mean low)
    both = sorted({k[0] for k in hi} & {k[0] for k in lo})
    def tmean(t, ks, f):
        v = [f(b1r_rows[k]) for k in ks if k[0] == t]
        return statistics.mean(v)
    wd = [tmean(t, hi, off) - tmean(t, lo, off) for t in both]
    wf = [tmean(t, hi, cg.fc) - tmean(t, lo, cg.fc) for t in both]
    room["c_within_task"] = {"tasks": len(both), "official_hi_minus_lo": round(100 * statistics.mean(wd), 3) if wd else None,
                             "fc_hi_minus_lo": round(100 * statistics.mean(wf), 3) if wf else None,
                             "tasks_hi_better": sum(x > 0 for x in wd), "tasks_hi_worse": sum(x < 0 for x in wd),
                             "tasks_equal": sum(x == 0 for x in wd)}
    out["room_s1"] = room

    # ---------------------------------------------------------------- 5A. inputs for a harness scan estimate
    cq_ids = [t["id"] for t in json.load(open(os.path.join(HERE, "cqd1_tasks.json")))["tasks"]]
    comp_cq = ma.stored_rows(raw, ma.COMP["cq"], "B1R")
    comp_sn = ma.stored_rows(raw, ma.COMP["sn"], "B1R")
    icq = {k: ma.run_info(bud, cnt, r, td) for k, (r, td) in comp_cq.items()}
    isn = {k: ma.run_info(bud, cnt, r, td) for k, (r, td) in comp_sn.items()}
    def ctx_len(rows):
        v = [r.get("context_len_tokens") for r, _ in rows.values() if r.get("context_len_tokens")]
        return {"runs": len(v), "mean": round(statistics.mean(v), 1), "median": statistics.median(v), "max": max(v)} if v else None
    def nosub_budget(inf):
        v = [x["budget"] for x in inf.values() if not x["subcalls"]]
        return {"runs": len(v), "mean": round(statistics.mean(v), 1), "median": statistics.median(v)} if v else None
    out["scan_inputs"] = {"context_len_tokens": {"S1": ctx_len(b1r), "CodeQA": ctx_len(comp_cq), "S-NIAH": ctx_len(comp_sn)},
                          "budget_mean_B1R": {"S1": round(ma.mean_budget(ib), 1), "CodeQA": round(ma.mean_budget(icq), 1),
                                              "S-NIAH": round(ma.mean_budget(isn), 1)},
                          "budget_runs_without_subcall_B1R": {"S1": nosub_budget(ib), "CodeQA": nosub_budget(icq),
                                                              "S-NIAH": nosub_budget(isn)}}

    # ---------------------------------------------------------------- 5B. delegating and correct B1' trajectories
    gold = {x["_id"]: x["answer"] for x in json.load(open(a.data)) if x["_id"] in set(cq_ids)}
    s_cq = cg.cq_scores({k: r for k, (r, _) in comp_cq.items()}, cq_ids, gold, sc, "_B1R")
    cq_ok = {f"codeqa_{t}_d1_L20000_s{s}_B1R": bool(v[i]) for t, v in s_cq.items() for i, s in enumerate(S)}
    spec = {f"sniah_{x['index']:02d}": x["value"] for x in json.load(open(os.path.join(raw, "sniah", "spec.json")))}
    sn_ok = {k: sa.sniah_score(r.get("response"), spec[str(r["task_id"])]) == 100.0 for k, (r, _) in comp_sn.items()}
    def lora(inf, ok):
        keys = [k for k in inf if k in ok]
        return {"runs": len(keys), "correct": sum(ok[k] for k in keys), "delegating": sum(bool(inf[k]["subcalls"]) for k in keys),
                "delegating_and_correct": sum(ok[k] and bool(inf[k]["subcalls"]) for k in keys),
                "tasks_with_one": len({k.split("_d1_")[0] if isinstance(k, str) else k[0] for k in keys
                                       if ok[k] and inf[k]["subcalls"]})}
    s1_ok = {k: cg.fc(r) for k, r in b1r_rows.items()}
    out["lora_data"] = {"S1_fully_correct": lora(ib, s1_ok), "CodeQA": lora(icq, cq_ok), "S-NIAH": lora(isn, sn_ok)}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
