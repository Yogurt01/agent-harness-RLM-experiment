"""Analysis of the missing-information plan (arm MI; registration docs/mi.md). Writes counts and aggregates only
(no context, question, label name, answer, prompt, reply, plan or code text). Scores are never read or computed in
the pilot mode.

Modes:
  --pilot   validity of the pilot kernels mi-pilot-s1 and mi-pilot-cq (approved 2026-12-23):
            the five INVALID conditions, the determinism sample, plan compliance (NOT DELIVERED), preflight.
  (default) the main part: not written yet (written before the main part is put up for approval); exits 3.

Registered rules (docs/mi.md, section "Pilot"):
  INVALID if any of:
    1 an MI row without mi.inserted = 1;
    2 runs with a status other than ok or timeout > 5% of the MI runs on either benchmark;
    3 MI mean wall time > 2 x the comparator's on either benchmark (comparator: the stored seed-1 runs,
      S1 B1' of b1r-s12, CodeQA B1R of so-cq-a + so-cq-a2);
    4 median of offline budget / usage_live.total over the MI runs outside [0.97, 1.03] (offline budget: the pinned
      counter tools/mi_budget.py; runs without a readable trajectory or without a live total are left out and counted);
    5 fewer than 2 of the 3 determinism runs (B1R re-runs in the MI kernels) with a response identical to the stored run.
  NOT DELIVERED (not INVALID) if plan compliance < 50% of the MI runs on S1 or on CodeQA. Compliance: the turn-1 reply
    (response of the first iteration record of the trajectory) contains, before its first code block ("```"), at
    least 2 lines beginning (after leading spaces) with "-", "*" or a number followed by "." or ")".
  INCOMPLETE if a registered run id has no row or only a skipped_budget row. Rows with unregistered run ids are counted
    ("extra") and reported; they are not used.
  VALID otherwise. Order of checks: INCOMPLETE, INVALID, NOT DELIVERED, VALID.
  Preflight (reported; the runner aborts before any run if a data sha256 differs): data_versions.json with every
    sha256 match true, and the pulled kernel source (kernels pull -m) equal to the registered sha256.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/mi_analysis.py --pilot --raw ../../../analysis-raw \\
      --tokenizer ../../../analysis-raw/qwen3-tokenizer/tokenizer.json --out outputs/mi_pilot_validity.json
Raw folders (relative to --raw): mi/<kernel>/ (kernels output) and mi/<kernel>-pulled/ (kernels pull -m).
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, re, statistics, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT_RUN = True   # pilot approved 2026-12-23 (decision-log)
MAIN_RUN = False   # main part not approved
PINS = {"mi_budget.py": "47a75cccfb6832ec11697fd9a61aeeb18250e523afc80c212787e7c0c2358410"}
BAD_STATUS_MAX, WALL_RATIO_MAX, LIVE_LO, LIVE_HI, DET_MIN, COMPLIANCE_MIN = 0.05, 2.0, 0.97, 1.03, 2, 0.50
PILOTS = {"mi-pilot-s1": ("s1", ["b1r-s12"]), "mi-pilot-cq": ("cq", ["so/so-cq-a", "so/so-cq-a2"])}
LIST_LINE = re.compile(r"^\s*(-|\*|\d+[.)])")


class Fail(Exception):
    pass


def load(name):
    path = os.path.join(HERE, name)
    if name in PINS and hashlib.sha256(open(path, "rb").read()).hexdigest() != PINS[name]:
        raise Fail(f"tools/{name} differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader(name.replace(".py", ""), path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(m)
    return m


def results_files(d):
    return sorted(glob.glob(os.path.join(d, "*", "results.jsonl")) + glob.glob(os.path.join(d, "results.jsonl")))


def read_rows(d):
    """{run_id: (row, trajectories folder)}; a run id with two rows other than skipped_budget raises."""
    out = {}
    for p in results_files(d):
        for l in open(p):
            if not l.strip():
                continue
            r = json.loads(l)
            if r.get("status") == "skipped_budget":
                continue
            if r["run_id"] in out:
                raise Fail(f"run id present twice in {os.path.basename(d)}")
            out[r["run_id"]] = (r, os.path.join(os.path.dirname(p), "trajectories"))
    return out


def registered(kernel):
    """The registered run list of a pilot kernel, from its rebuilt runner (sha256 must equal EXPECTED)."""
    mb = load("mi_build.py")
    try:
        t = mb.build(kernel)
    except Exception as e:  # mi_build's own Fail or a missing base file
        raise Fail(f"{kernel}: rebuild failed ({type(e).__name__})")
    if hashlib.sha256(t.encode()).hexdigest() != mb.EXPECTED.get(kernel):
        raise Fail(f"{kernel}: rebuilt runner differs from the registered sha256")
    hgb = mb.cb.load("hg_build", os.path.join(HERE, "hg_build.py"))
    with tempfile.TemporaryDirectory() as tmp:
        return mb.check_module(hgb.load_text(t, tmp, f"mi_an_{kernel.replace('-', '_')}"), kernel), mb.EXPECTED[kernel]


def first_reply(tdir, run_id):
    files = glob.glob(os.path.join(tdir, run_id, "*.jsonl"))
    if not files:
        return None
    try:
        recs = [json.loads(l) for l in open(files[0]) if l.strip()]
    except ValueError:
        return None
    it = [x for x in recs if x.get("type") == "iteration"]
    return (it[0].get("response") or "") if it else None


def complies(reply):
    head = reply.split("```", 1)[0]
    return sum(bool(LIST_LINE.match(x)) for x in head.splitlines()) >= 2


def preflight(raw, kernel, sha):
    dv = [json.load(open(p)) for p in glob.glob(os.path.join(raw, "mi", kernel, "**", "data_versions.json"), recursive=True)]
    flags = []
    for d in dv:
        flags += [s.get("sha256_matches") for s in d.get("shards") or []]
        if "sha256_matches" in d:
            flags.append(d["sha256_matches"])
    pulled = glob.glob(os.path.join(raw, "mi", kernel + "-pulled", "*.py"))
    src_ok = bool(pulled) and all(hashlib.sha256(open(p, "rb").read()).hexdigest() == sha for p in pulled)
    return {"data_versions_files": len(dv), "sha_flags": len(flags), "sha_all_true": bool(flags) and all(f is True for f in flags),
            "pulled_source_files": len(pulled), "pulled_source_sha_ok": src_ok}


def pilot(a):
    bud = load("mi_budget.py")
    cnt = bud.Count(a.tokenizer)
    out, det_total, det_same = {"mode": "pilot"}, 0, 0
    labels = []
    for kernel, (bench, comp_dirs) in PILOTS.items():
        want, sha = registered(kernel)
        rows = read_rows(os.path.join(a.raw, "mi", kernel))
        missing = [i for i in want if i not in rows]
        extra = [i for i in rows if i not in want]
        mi = {k: v for k, v in rows.items() if k.endswith("_MI") and k in want}
        det = {k: v for k, v in rows.items() if k.endswith("_B1R") and k in want}
        stored = {}
        for d in comp_dirs:
            for k, v in read_rows(os.path.join(a.raw, d)).items():
                stored.setdefault(k, v)
        comp_walls = [r.get("wall_secs") or 0 for k, (r, _) in stored.items() if k.endswith("_s1_B1R") and r.get("depth") == 1]
        st = collections.Counter(r.get("status") for r, _ in mi.values())
        bad = sum(n for s, n in st.items() if s not in ("ok", "timeout"))
        not_inserted = sum((r.get("mi") or {}).get("inserted") != 1 for r, _ in mi.values())
        walls = [r.get("wall_secs") or 0 for r, _ in mi.values()]
        ratio = statistics.mean(walls) / statistics.mean(comp_walls) if walls and comp_walls else None
        lr, no_traj, no_live = [], 0, 0
        comp_n, reply_missing = 0, 0
        for k, (r, tdir) in mi.items():
            b = bud.run_budget(cnt, r, tdir)
            live = (r.get("usage_live") or {}).get("total") or 0
            if b is None:
                no_traj += 1
            elif not live:
                no_live += 1
            else:
                lr.append(b["total"] / live)
            rep = first_reply(tdir, k)
            if rep is None:
                reply_missing += 1
            elif complies(rep):
                comp_n += 1
        same = 0
        for k, (r, _) in det.items():
            det_total += 1
            if k in stored and (r.get("response") or "") == (stored[k][0].get("response") or ""):
                same += 1
        det_same += same
        med = statistics.median(lr) if lr else None
        share = comp_n / len(mi) if mi else 0.0
        v = {"registered_runs": len(want), "rows": len(rows), "missing": len(missing), "extra": len(extra),
             "mi_runs": len(mi), "status_counts": dict(sorted(st.items(), key=lambda x: str(x[0]))), "bad_status": bad,
             "c1_rows_without_insert": not_inserted, "c2_bad_status_share": round(bad / max(len(mi), 1), 4),
             "c3_wall_mean": round(statistics.mean(walls), 1) if walls else None,
             "c3_comparator_wall_mean": round(statistics.mean(comp_walls), 1) if comp_walls else None,
             "c3_comparator_runs": len(comp_walls), "c3_wall_ratio": round(ratio, 3) if ratio is not None else None,
             "c4_median_offline_over_live": round(med, 4) if med is not None else None, "c4_runs": len(lr),
             "c4_no_trajectory": no_traj, "c4_no_live_total": no_live,
             "det_runs": len(det), "det_identical": same,
             "compliance_runs": comp_n, "compliance_share": round(share, 4), "compliance_no_reply": reply_missing,
             "preflight": preflight(a.raw, kernel, sha)}
        v["invalid"] = [c for c, bad_c in (("c1", not_inserted > 0), ("c2", bad > BAD_STATUS_MAX * len(mi)),
                                           ("c3", ratio is None or ratio > WALL_RATIO_MAX),
                                           ("c4", med is None or not LIVE_LO <= med <= LIVE_HI)) if bad_c]
        v["not_delivered"] = share < COMPLIANCE_MIN
        out[bench] = v
    out["c5_determinism"] = {"runs": det_total, "identical": det_same, "ok": det_same >= DET_MIN}
    s1, cq = out["s1"], out["cq"]
    if s1["missing"] or cq["missing"]:
        out["label"] = "INCOMPLETE"
    elif s1["invalid"] or cq["invalid"] or not out["c5_determinism"]["ok"]:
        out["label"] = "INVALID"
    elif s1["not_delivered"] or cq["not_delivered"]:
        out["label"] = "NOT DELIVERED"
    else:
        out["label"] = "VALID"
    out["preflight_ok"] = all(x["preflight"]["sha_all_true"] and x["preflight"]["pulled_source_sha_ok"] for x in (s1, cq))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--raw", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    if not a.pilot or not PILOT_RUN:
        print("NOT APPROVED: only the pilot mode is approved; the main mode is not written", file=sys.stderr)
        return 3
    try:
        out = pilot(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 5
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"label": out["label"], "preflight_ok": out["preflight_ok"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
