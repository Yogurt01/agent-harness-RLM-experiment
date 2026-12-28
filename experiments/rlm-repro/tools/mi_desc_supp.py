"""Supplementary descriptive counts for results/mi.md (no test, no decision); aggregates only.
Budget: tools/mi_budget.py via mi_analysis.run_info (pinned); p90 as tools/mi_budget.py line 145 (sorted[int(0.9 n)]).
Stage diagnosis: cg_analysis.diag_s1 (pinned; has its own output scan) and b1r_analysis.diag_view."""
import collections, importlib.machinery, importlib.util, json, os, shutil, statistics, sys


def mod(path, name):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


tools, raw, tok, shards, out_path = sys.argv[1:6]
ma = mod(os.path.join(tools, "mi_analysis.py"), "mi_analysis")
b1r = mod(os.path.join(tools, "b1r_analysis.py"), "b1r_analysis")
cg = ma.load("cg_analysis.py")
bud = ma.load("mi_budget.py")
cnt = bud.Count(tok)


def arm_rows(kernels, arm):
    rows = {}
    for k in kernels:
        want, _ = ma.registered(k)
        got, _ = ma.merge_rows(raw, k)
        rows.update({i: got[i] for i in want if i in got and i.endswith("_" + arm)})
    return rows


sets = {"S1": {"MI": arm_rows(ma.MAIN["s1"], "MI"), "NEU": arm_rows(ma.NEU_KERNELS, "NEU"),
               "B1'": ma.stored_rows(raw, ma.COMP["s1"], "B1R")},
        "CodeQA": {"MI": arm_rows(ma.MAIN["cq"], "MI"), "B1R": ma.stored_rows(raw, ma.COMP["cq"], "B1R")},
        "S-NIAH": {"MI": arm_rows(ma.MAIN["sn"], "MI"), "B1R": ma.stored_rows(raw, ma.COMP["sn"], "B1R")}}


def bucket(t):
    return t if t in ("BadRequestError", "AttributeError") else "other"


res = {}
for b, arms in sets.items():
    for arm, rows in arms.items():
        info = [ma.run_info(bud, cnt, r, td) for r, td in rows.values()]
        tot = sorted(x["budget"] for x in info)
        n = len(tot)
        exc_n, exc_runs = collections.Counter(), collections.Counter()
        for r, _ in rows.values():
            seen = set()
            for x in r.get("subcall_error_exceptions") or []:
                exc_n[bucket(x.get("exc_type"))] += x.get("count") or 1
                seen.add(bucket(x.get("exc_type")))
            for s in seen:
                exc_runs[s] += 1
        comp = 0
        for i, (r, td) in rows.items():
            rep = ma.first_reply(td, r["run_id"])
            comp += bool(rep is not None and ma.complies(rep))
        res[f"{b}|{arm}"] = {
            "runs": n, "budget_mean": round(statistics.mean(tot), 1), "budget_median": round(statistics.median(tot), 1),
            "budget_p90": tot[int(0.90 * n)], "over_b_star": sum(x > ma.B_STAR for x in tot),
            "status": dict(collections.Counter(str(r.get("status")) for r, _ in rows.values())),
            "ended_by": dict(collections.Counter(str(r.get("ended_by")) for r, _ in rows.values())),
            "subcalls_failed_sum": sum(r.get("subcalls_failed") or 0 for r, _ in rows.values()),
            "runs_with_failed_subcall": sum(bool(r.get("subcalls_failed")) for r, _ in rows.values()),
            "exc_count_by_type": dict(exc_n), "exc_runs_by_type": dict(exc_runs),
            "runs_with_any_exc": sum(bool(r.get("subcall_error_exceptions")) for r, _ in rows.values()),
            "plan_compliance": comp}

diag = {}
for arm, rows in sets["S1"].items():
    keyed = ma.s1_keyed(rows)
    by = collections.defaultdict(list)
    for (r, td) in keyed.values():
        by[td].append(r)
    tmp = b1r.linked(list(by.items()))
    try:
        diag[arm] = b1r.diag_view(cg.diag_s1({k: r for k, (r, _) in keyed.items()}, tmp, shards)[0])
    finally:
        shutil.rmtree(tmp)
json.dump({"sets": res, "diag_s1": diag}, open(out_path, "w"), indent=1)
print("written", len(res), len(diag))
