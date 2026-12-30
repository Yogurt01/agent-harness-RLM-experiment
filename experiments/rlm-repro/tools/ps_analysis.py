"""Analysis of PS (prompt sensitivity; registration docs/ps.md). Writes counts and aggregates only (no context,
question, label name, answer, prompt, reply or code text). Committed with RUN = False before any PS run; RUN is set
True only for the single analysis run, after all kernels are COMPLETE, on a separate order (else exit 3).

Registered rules (docs/ps.md):
  Run measure   1 if the row's subcalls_completed = 0 (no completed sub-call), else 0; every main row counts.
  Task measure  mean of the run measure over seeds 1 and 2.
  Primary       D_t = NEU-A (arm NEU) - B1' (arm B1R) per task over the 40 tasks of ps40; exact two-sided paired
                sign-flip (cg_analysis.exact_p_cont); alpha 0.05. The only test.
  Label         CONFIRMED iff p < 0.05 and mean D > 0; NOT CONFIRMED otherwise.
  Order         INCOMPLETE, then INVALID, then the label.
  INCOMPLETE    a registered run id (240 main + 4 determinism) has no row other than skipped_budget.
  INVALID       (1) fewer than 3 of the 4 determinism re-runs with a response identical to the original (the main B1R
                row of the same id in the other kernel); (2) status other than ok / timeout in > 5% of the 240 main
                runs; (3) preflight: a data_versions.json shard sha256 not matched, the pulled kernel source not equal
                to the registered sha256, a NEU / NEUB row without mi.inserted = 1, a B1R row with an mi field, or a
                main row without an integer subcalls_completed; (4) a run id twice within a kernel's folders.
  Descriptive   NEU-B - B1' on the same measure (exact p printed, descriptive); delegation flips per arm and direction;
                official and ceiling score (b* = 74,216; budget = offline count of tools/mi_budget.py, else
                usage_live.total, else infinite) per arm; mean completed sub-calls; budget mean / median and ratio to
                B1'; runs without a completed sub-call; mean wall time.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ps_analysis.py --raw ../../../analysis-raw \\
      --tokenizer ../../../analysis-raw/qwen3-tokenizer/tokenizer.json --out outputs/ps_analysis.json
Raw folders (relative to --raw): ps/<kernel>/ (kernel output), ps/<kernel>-cont<N>/ (continuation kernels, merged by
run id) and ps/<kernel>-pulled/ (kernels pull -m).
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, statistics, sys, tempfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = False  # set True only for the single analysis run, then back to False
PINS = {"cg_analysis.py": "bc88397d7a5713df50d1f4897c325a24eb2665f4b9818d120251ea0dff4800b6",
        "mi_budget.py": "47a75cccfb6832ec11697fd9a61aeeb18250e523afc80c212787e7c0c2358410"}
ALPHA, BAD_STATUS_MAX, DET_MIN, B_STAR = 0.05, 0.05, 3, 74216
ARMS = ("B1R", "NEU", "NEUB")


class Fail(Exception):
    pass


def load(name, pin=True):
    path = os.path.join(HERE, name)
    if pin and name in PINS and hashlib.sha256(open(path, "rb").read()).hexdigest() != PINS[name]:
        raise Fail(f"tools/{name} differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader(name.replace(".py", "").replace("-", "_"), path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(m)
    return m


# ------------------------------------------------------------------ reading
def results_files(d):
    return sorted(glob.glob(os.path.join(d, "*", "results.jsonl")) + glob.glob(os.path.join(d, "results.jsonl")))


def merge_rows(dirs):
    """Rows of a kernel and its continuation kernels, merged by run id: ({run_id: (row, tdir)}, duplicates)."""
    out, dup = {}, 0
    for d in dirs:
        for p in results_files(d):
            for l in open(p):
                if not l.strip():
                    continue
                r = json.loads(l)
                if r.get("status") == "skipped_budget":
                    continue
                if r["run_id"] in out:
                    dup += 1
                    continue
                out[r["run_id"]] = (r, os.path.join(os.path.dirname(p), "trajectories"))
    return out, dup


def preflight(raw, kernel, sha):
    dv = [json.load(open(p)) for p in glob.glob(os.path.join(raw, "ps", kernel, "**", "data_versions.json"), recursive=True)]
    flags = []
    for d in dv:
        flags += [s.get("sha256_matches") for s in d.get("shards") or []]
        if "sha256_matches" in d:
            flags.append(d["sha256_matches"])
    pulled = glob.glob(os.path.join(raw, "ps", kernel + "-pulled", "*.py"))
    src_ok = bool(pulled) and all(hashlib.sha256(open(p, "rb").read()).hexdigest() == sha for p in pulled)
    return {"data_versions_files": len(dv), "sha_flags": len(flags), "sha_all_true": bool(flags) and all(f is True for f in flags),
            "pulled_source_files": len(pulled), "pulled_source_sha_ok": src_ok}


def registered(kernel):
    pb = load("ps_build.py", pin=False)
    t = pb.build(kernel)
    sha = hashlib.sha256(t.encode()).hexdigest()
    if sha != pb.EXPECTED.get(kernel):
        raise Fail(f"{kernel}: rebuilt runner differs from the registered sha256")
    hgb = load("hg_build.py", pin=False)
    with tempfile.TemporaryDirectory() as tmp:
        want = pb.check_module(hgb.load_text(t, tmp, f"ps_an_{kernel.replace('-', '_')}"), kernel)
    return want, sha, pb.KERNELS[kernel], pb.ps_tasks()[0]


# ------------------------------------------------------------------ measures
def no_sub(row):
    return 1 if row.get("subcalls_completed") == 0 else 0


def task_measure(main, tasks, arm):
    return {t: Fraction(sum(no_sub(main[(t, s, arm)]) for s in (1, 2)), 2) for t in tasks}


def contrast(cg, main, tasks, arm):
    xa, xb = task_measure(main, tasks, arm), task_measure(main, tasks, "B1R")
    D = [xa[t] - xb[t] for t in tasks]
    mean = sum(D, Fraction(0)) / len(D)
    return {"mean_difference_share": float(mean), "mean_difference_points": float(100 * mean), "p": cg.exact_p_cont(D),
            "up": sum(x > 0 for x in D), "down": sum(x < 0 for x in D), "tied": sum(x == 0 for x in D),
            "arm_share_no_subcall": float(sum(xa.values(), Fraction(0)) / len(tasks)),
            "b1r_share_no_subcall": float(sum(xb.values(), Fraction(0)) / len(tasks))}


def flips(main, tasks, arm):
    c = collections.Counter((no_sub(main[(t, s, "B1R")]) == 0, no_sub(main[(t, s, arm)]) == 0) for t in tasks for s in (1, 2))
    return {"b1r_delegated_arm_not": c[(True, False)], "arm_delegated_b1r_not": c[(False, True)],
            "both_delegated": c[(True, True)], "neither": c[(False, False)]}


def summ(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0}
    fin = [x for x in xs if x != float("inf")]
    return {"n": len(xs), "infinite": len(xs) - len(fin), "mean": round(statistics.mean(xs), 1) if len(fin) == len(xs) else None,
            "median": round(statistics.median(xs), 1) if len(fin) == len(xs) else None}


def arm_desc(main, info, tasks, arm):
    keys = [(t, s, arm) for t in tasks for s in (1, 2)]
    sc = [main[k].get("score") or 0.0 for k in keys]
    ceil = [(main[k].get("score") or 0.0) if info[k]["budget"] <= B_STAR else 0.0 for k in keys]
    subs = [main[k].get("subcalls_completed") for k in keys]
    return {"runs": len(keys), "official_points": round(100 * statistics.mean(sc), 3),
            "ceiling_points": round(100 * statistics.mean(ceil), 3),
            "fully_correct": sum(x == 1.0 for x in sc), "runs_without_subcall": sum(no_sub(main[k]) for k in keys),
            "subcalls_mean": round(statistics.mean(x for x in subs if x is not None), 2) if any(x is not None for x in subs) else None,
            "budget": summ([info[k]["budget"] for k in keys]),
            "budget_source": dict(collections.Counter(info[k]["src"] for k in keys)),
            "wall_mean": round(statistics.mean(main[k].get("wall_secs") or 0 for k in keys), 1)}


def mean_budget(info, keys):
    v = [info[k]["budget"] for k in keys]
    return statistics.mean(v) if v and all(x != float("inf") for x in v) else float("inf")


# ------------------------------------------------------------------ the registered analysis
def analyse(cg, kernels, info_fn):
    """kernels: {name: {"want": [...], "seeds": (main, det), "rows": {run_id: (row, tdir)}, "dup": int, "pre": dict}};
    tasks from the first kernel's "tasks". info_fn(row, tdir) -> {"budget", "src"}. Pure: no file is read here."""
    out = {"b_star": B_STAR}
    tasks = next(iter(kernels.values()))["tasks"]
    missing = sum(i not in k["rows"] for k in kernels.values() for i in k["want"])
    main, det = {}, {}
    for name, k in kernels.items():
        s_main, s_det = k["seeds"]
        for i in k["want"]:
            if i not in k["rows"]:
                continue
            r, td = k["rows"][i]
            if f"_s{s_main}_" in i:
                main[(int(i.split("_")[1]), s_main, i.rsplit("_", 1)[1])] = (r, td)
            else:
                det[i] = (name, r)
    out["registered_runs"] = sum(len(k["want"]) for k in kernels.values())
    out["missing_runs"] = missing
    out["main_rows"], out["determinism_rows"] = len(main), len(det)
    out["complete"] = missing == 0 and len(main) == 240 and len(det) == 4
    if not out["complete"]:
        out["label"] = "INCOMPLETE"
        return out
    rows = {k: r for k, (r, _) in main.items()}
    by_id = {r["run_id"]: r for r in rows.values()}
    same = sum((r.get("response") or "") == (by_id[i].get("response") or "") for i, (_, r) in det.items() if i in by_id)
    st = collections.Counter(r.get("status") for r in rows.values())
    bad = sum(n for s, n in st.items() if s not in ("ok", "timeout"))
    ins_bad = sum((r.get("mi") or {}).get("inserted") != 1 for (t, s, a), r in rows.items() if a in ("NEU", "NEUB"))
    b1_mi = sum("mi" in r for (t, s, a), r in rows.items() if a == "B1R") + sum("mi" in r for _, r in det.values())
    no_field = sum(not isinstance(r.get("subcalls_completed"), int) for r in rows.values())
    pre_ok = all(k["pre"].get("sha_all_true") and k["pre"].get("pulled_source_sha_ok") for k in kernels.values())
    dup = sum(k["dup"] for k in kernels.values())
    out["validity"] = {
        "determinism": {"runs": len(det), "identical": same, "ok": same >= DET_MIN},
        "status_counts": {str(k): v for k, v in sorted(st.items(), key=lambda x: str(x[0]))},
        "bad_status_share": round(bad / len(rows), 4), "bad_status_ok": bad <= BAD_STATUS_MAX * len(rows),
        "preflight": {name: k["pre"] for name, k in kernels.items()},
        "preflight_ok": pre_ok and ins_bad == 0 and b1_mi == 0 and no_field == 0,
        "insert_missing": ins_bad, "b1r_rows_with_mi": b1_mi, "rows_without_subcalls_field": no_field, "duplicates": dup}
    v = out["validity"]
    out["valid"] = v["determinism"]["ok"] and v["bad_status_ok"] and v["preflight_ok"] and dup == 0
    if not out["valid"]:
        out["label"] = "INVALID"
        return out
    prim = contrast(cg, rows, tasks, "NEU")
    out["primary_neu_a_minus_b1r"] = prim
    out["label"] = "CONFIRMED" if prim["p"] < ALPHA and prim["mean_difference_share"] > 0 else "NOT CONFIRMED"
    info = {k: info_fn(r, td) for k, (r, td) in main.items()}
    b1_keys = [(t, s, "B1R") for t in tasks for s in (1, 2)]
    out["descriptive"] = {
        "neu_b_minus_b1r": contrast(cg, rows, tasks, "NEUB"),
        "flips": {a: flips(rows, tasks, a) for a in ("NEU", "NEUB")},
        "arms": {a: arm_desc(rows, info, tasks, a) for a in ARMS},
        "budget_ratio_to_b1r": {a: (round(mean_budget(info, [(t, s, a) for t in tasks for s in (1, 2)]) / mean_budget(info, b1_keys), 4)
                                    if mean_budget(info, b1_keys) not in (0, float("inf")) else None) for a in ("NEU", "NEUB")}}
    return out


def run_info(bud, cnt, row, tdir):
    b = bud.run_budget(cnt, row, tdir)
    live = (row.get("usage_live") or {}).get("total")
    if b is not None:
        return {"budget": b["total"], "src": "offline"}
    if live:
        return {"budget": live, "src": "live"}
    return {"budget": float("inf"), "src": "none"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not RUN:
        print("RUN = False: the registered analysis runs once, on a separate order", file=sys.stderr)
        return 3
    try:
        cg, bud = load("cg_analysis.py"), load("mi_budget.py")
        cnt = bud.Count(a.tokenizer)
        kernels = {}
        for name in ("ps-a", "ps-b"):
            want, sha, seeds, tasks = registered(name)
            base = os.path.join(a.raw, "ps", name)
            rows, dup = merge_rows([base] + sorted(d for d in glob.glob(base + "-cont*") if os.path.isdir(d)))
            kernels[name] = {"want": want, "seeds": seeds, "rows": rows, "dup": dup, "pre": preflight(a.raw, name, sha), "tasks": tasks}
        out = analyse(cg, kernels, lambda r, td: run_info(bud, cnt, r, td))
        with open(a.out, "x") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print(f"label {out['label']}")
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 5


if __name__ == "__main__":
    sys.exit(main())
