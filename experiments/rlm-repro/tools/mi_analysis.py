"""Analysis of the missing-information plan (arm MI; registration docs/mi.md). Writes counts and aggregates only
(no context, question, label name, answer, prompt, reply, plan or code text). Scores are never read or computed in
the pilot mode.

Modes:
  --pilot   validity of the pilot kernels mi-pilot-s1 and mi-pilot-cq (approved 2026-12-23):
            the five INVALID conditions, the determinism sample, plan compliance (NOT DELIVERED), preflight.
  (default) the main part (MI kernels mi-s1-a/b, mi-cq-a/b, mi-sniah): INCOMPLETE / INVALID checks, the primary test
            (ceiling score MI - B1' on S1, exact sign-flip), c1-c5, label GO / STOP, and the registered descriptive part.
  --neu     the NEU part (mi-neu-a/b): descriptive only (NEU - B1', MI - NEU, budget ratios, curve); no label of its own.
  The main and NEU modes need MAIN_RUN = True (set only for the single analysis run of each part); else exit 3.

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
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/mi_analysis.py [--neu] --raw ../../../analysis-raw \\
      --tokenizer ../../../analysis-raw/qwen3-tokenizer/tokenizer.json --data <LongBench-v2 data.json> \\
      [--sniah-spec <spec.json>] [--shards '<OOLONG shards glob>'] --out outputs/mi_main_analysis.json
Raw folders (relative to --raw): mi/<kernel>/ (kernels output), mi/<kernel>-cont<N>/ (continuation kernels, rows merged
by run id) and mi/<kernel>-pulled/ (kernels pull -m). Without --shards, coverage v2.1 (descriptive) is not computed.

Registered rules of the main part (docs/mi.md, sections "Main part" and "INCOMPLETE, INVALID and continuation"):
  INCOMPLETE  a registered run id of an MI kernel has no row other than skipped_budget.
  INVALID     pilot conditions 1, 2 or 4 fail on any benchmark (MI runs); condition 5 with >= 13 of the 14 determinism
              runs identical; a run id present twice across a kernel's folders; or the stored comparator is not
              reproduced from its rows (B1' S1 official 40.329, fully correct 38.125, budget mean 31,436.2 +-0.5%).
  Budget      offline count (tools/mi_budget.py) of the run's trajectory; without a readable trajectory the live count
              (usage_live.total); with neither, infinite. Ceiling score = official score if budget <= b* (74,216), else 0.
  Primary     MI - B1' on S1, per task the sum over the 4 seeds of the ceiling score, exact two-sided sign-flip
              (cg_analysis.paired), 40 tasks.
  GO          c1 p < 0.05; c2 effect > 0; c3 CodeQA accuracy MI - B1R >= -5 points; c4 S-NIAH MI - B1R >= -4 points;
              c5 mean budget MI <= 1.10 x the comparator's on S1, CodeQA and S-NIAH separately. STOP otherwise.
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, re, statistics, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT_RUN = True   # pilot approved 2026-12-23 (decision-log)
MAIN_RUN = False   # set True only for the single analysis run of the main part, then of the NEU part
PINS = {"mi_budget.py": "47a75cccfb6832ec11697fd9a61aeeb18250e523afc80c212787e7c0c2358410",
        "cg_analysis.py": "bc88397d7a5713df50d1f4897c325a24eb2665f4b9818d120251ea0dff4800b6",
        "cqd1_score.py": "ff90ca1df29122b471937f19788ca05f7873558840bec88c4ed2c48b105f02ee",
        "so_analysis.py": "a3335a80ccc6999ae15f40c900511790dc817766b96fe8821efffe12abc607c0",
        "coverage_v2.py": "3569b872064c3af3f53425a40efb40ab327e903351dd55ce411341c15466cf63",
        "cf_failure.py": "d3fc5ca6a40bf72d0eabb55b3b83bbcef810c99801cd61c1dc9e309ac885fab6"}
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


# ------------------------------------------------------------------ main part (registered in docs/mi.md, d88e94b)
B_STAR = 74216
CURVE = (("p50", 14641), ("p75", 43165), ("p90", 74216), ("max", 203990), ("none", float("inf")))
ALPHA, CQ_HARM_MIN, SNIAH_MIN, BUDGET_RATIO_MAX, DET_MIN_MAIN, DET_N_MAIN = 0.05, -5.0, -4.0, 1.10, 13, 14
STORED = {"official": 40.329, "fc": 38.125, "budget_mean": 31436.2, "budget_tol": 0.005}
SEEDS = (1, 2, 3, 4)
MAIN = {"s1": ["mi-s1-a", "mi-s1-b"], "cq": ["mi-cq-a", "mi-cq-b"], "sn": ["mi-sniah"]}
NEU_KERNELS = ["mi-neu-a", "mi-neu-b"]
COMP = {"s1": ["b1r-s12", "b1r-s34"], "cq": ["so/so-cq-a", "so/so-cq-a2", "so/so-cq-b"], "sn": ["so/so-sniah"]}


def kernel_dirs(raw, kernel):
    base = os.path.join(raw, "mi", kernel)
    return [base] + sorted(d for d in glob.glob(base + "-cont*") if os.path.isdir(d))


def merge_rows(raw, kernel):
    """Rows of a kernel and its continuation kernels, merged by run id: ({run_id: (row, tdir)}, duplicates)."""
    out, dup = {}, 0
    for d in kernel_dirs(raw, kernel):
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


def stored_rows(raw, dirs, arm):
    """{run_id: (row, tdir)} of one arm at depth 1 in stored kernels (first row of a run kept, as tools/so_analysis)."""
    out = {}
    for d in dirs:
        for p in results_files(os.path.join(raw, d)):
            for l in open(p):
                if l.strip():
                    r = json.loads(l)
                    if r.get("arm") == arm and r.get("depth") == 1 and r.get("status") not in (None, "", "skipped_budget"):
                        out.setdefault(r["run_id"], (r, os.path.join(os.path.dirname(p), "trajectories")))
    return out


def run_info(bud, cnt, row, tdir):
    """Budget (offline; else live; else infinite), its source, sub-calls completed, wall time."""
    b = bud.run_budget(cnt, row, tdir)
    live = (row.get("usage_live") or {}).get("total")
    if b is not None:
        tot, src, subs = b["total"], "offline", b["subcalls"]
    elif live:
        tot, src, subs = live, "live", row.get("subcalls_completed")
    else:
        tot, src, subs = float("inf"), "none", row.get("subcalls_completed")
    return {"budget": tot, "src": src, "subcalls": subs, "wall": row.get("wall_secs") or 0,
            "live_ratio": (b["total"] / live) if (b is not None and live) else None}


def summ(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0}
    fin = [x for x in xs if x != float("inf")]
    return {"n": len(xs), "infinite": len(xs) - len(fin), "mean": round(statistics.mean(xs), 1) if len(fin) == len(xs) else None,
            "median": round(statistics.median(xs), 1) if len(fin) == len(xs) else None}


def capped(rows, info, cap):
    """{key: {"score": official score if budget <= cap else 0}} (keys (task, seed) of S1)."""
    return {k: {"score": (r.get("score") or 0.0) if info[k]["budget"] <= cap else 0.0} for k, r in rows.items()}


def s1_keyed(rows):
    return {(str(r["task_id"]), int(r["seed"])): (r, td) for r, td in rows.values()}


def sniah_ids():
    return [f"sniah_{t['index']:02d}" for t in json.load(open(os.path.join(HERE, "sniah_tasks.json")))["tasks"]]


def contexts(a, s1_tasks, cq_ids, spec):
    """{task id: context} for coverage v2.1 (descriptive); built as tools/coverage_v2.analyse; None without --shards."""
    if not a.shards:
        return None
    import pyarrow.parquet as pq
    ctx = {}
    want = sorted(int(t.split("_")[1]) for t in s1_tasks)
    for path in sorted(glob.glob(a.shards)):
        for x in pq.read_table(path, columns=["id", "context_window_text"], filters=[("id", "in", want)]).to_pylist():
            ctx[f"oolong_{x['id']}"] = x["context_window_text"]
    for x in json.load(open(a.data)):
        if x["_id"] in set(cq_ids):
            ctx["codeqa_" + x["_id"]] = x["context"]
    meta = {t["index"]: t for t in json.load(open(os.path.join(HERE, "sniah_tasks.json")))["tasks"]}
    hay = "The grass is green. The sky is blue. The sun is yellow. Here we go. There and back again."  # as coverage_v2
    for x in spec:
        lines = [hay] * x["n_lines"]
        lines[x["needle_line"]] = f"One of the special magic numbers for {x['key']} is: {x['value']}."
        c = "\n".join(lines)
        if hashlib.sha256(c.encode()).hexdigest() != meta[x["index"]]["context_sha256"]:
            raise Fail("S-NIAH context sha256 differs")
        ctx[f"sniah_{x['index']:02d}"] = c
    return ctx


def coverage_of(sets, ctx):
    """Coverage v2.1 at the first answer and at the end of each run: {set name: {"first": summ, "end": summ}}."""
    if ctx is None:
        return None
    cv = load("coverage_v2.py")
    cf = load("cf_failure.py")
    ca = cf.load("cqd1_analysis.py")
    out = {}
    cache = {}
    for name, rows in sets.items():
        first, end, unread = [], [], 0
        for rid, (r, td) in sorted(rows.items(), key=lambda x: x[1][0]["task_id"]):
            tid = r["task_id"]
            if tid not in cache:
                cache.clear()
                cache[tid] = cv.Ctx(ctx[tid])
            try:
                turns = cf.turns_of(r, td)
            except (ValueError, cf.Fail):
                turns = None
            if not turns:
                unread += 1
                continue
            end.append(cv.measure(cache[tid], turns, len(turns), ca)["coverage"])
            ch = cf.checks_of(r, turns)
            if ch:
                first.append(cv.measure(cache[tid], turns, ch[0]["turn"], ca)["coverage"])
        out[name] = {"runs": len(rows), "unreadable": unread, "end": cv.summ(end), "first_answer": cv.summ(first)}
    return out


def arm_desc(info, rows, comply=True):
    """Descriptive counts of one arm on one benchmark."""
    d = {"runs": len(info), "budget": summ([v["budget"] for v in info.values()]),
         "budget_source": dict(collections.Counter(v["src"] for v in info.values())),
         "runs_without_subcall": sum(v["subcalls"] == 0 for v in info.values()),
         "subcalls_mean": round(statistics.mean(v["subcalls"] for v in info.values() if v["subcalls"] is not None), 2)
         if any(v["subcalls"] is not None for v in info.values()) else None,
         "wall_mean": round(statistics.mean(v["wall"] for v in info.values()), 1) if info else None}
    if comply:
        n = 0
        for k, (r, td) in rows.items():
            rep = first_reply(td, r["run_id"])
            n += bool(rep is not None and complies(rep))
        d["plan_compliance"] = {"runs": n, "share": round(n / len(rows), 4) if rows else None}
    return d


def delegation(info_a, info_b, keys):
    c = collections.Counter((bool(info_a[k]["subcalls"]), bool(info_b[k]["subcalls"])) for k in keys)
    return {"both": c[(True, True)], "neither": c[(False, False)], "only_comparator": c[(True, False)], "only_arm": c[(False, True)]}


def ratio(x, y):
    """x / y; None if either is missing, y is 0 or y is infinite (then no condition on the ratio can hold)."""
    if x is None or y is None or not y or y == float("inf"):
        return None
    return round(x / y, 4) if x != float("inf") else float("inf")


def mean_budget(info):
    v = [x["budget"] for x in info.values()]
    return statistics.mean(v) if v and all(x != float("inf") for x in v) else float("inf")


def validity_main(bench_rows, bench_info):
    """Pilot conditions 1, 2 and 4 on the MI runs of one benchmark."""
    st = collections.Counter(r.get("status") for r, _ in bench_rows.values())
    bad = sum(n for s, n in st.items() if s not in ("ok", "timeout"))
    no_ins = sum((r.get("mi") or {}).get("inserted") != 1 for r, _ in bench_rows.values())
    lr = [v["live_ratio"] for v in bench_info.values() if v["live_ratio"] is not None]
    med = statistics.median(lr) if lr else None
    v = {"runs": len(bench_rows), "status_counts": dict(sorted(st.items(), key=lambda x: str(x[0]))),
         "c1_rows_without_insert": no_ins, "c2_bad_status_share": round(bad / max(len(bench_rows), 1), 4),
         "c4_median_offline_over_live": round(med, 4) if med is not None else None, "c4_runs": len(lr)}
    v["failed"] = [c for c, f in (("c1", no_ins > 0), ("c2", bad > BAD_STATUS_MAX * len(bench_rows)),
                                  ("c4", med is None or not LIVE_LO <= med <= LIVE_HI)) if f]
    return v


def load_arm(a, kernels, arm, out_missing):
    """MI or NEU rows of the given kernels (registered lists), plus their B1R determinism rows."""
    rows, det, dup, miss, pre = {}, {}, 0, 0, {}
    for k in kernels:
        want, sha = registered(k)
        got, d = merge_rows(a.raw, k)
        dup += d
        miss += sum(i not in got for i in want)
        rows.update({i: got[i] for i in want if i in got and i.endswith("_" + arm)})
        det.update({i: got[i] for i in want if i in got and i.endswith("_B1R")})
        pre[k] = preflight(a.raw, k, sha)
    out_missing[arm] = out_missing.get(arm, 0) + miss
    return rows, det, dup, pre


def main_part(a, neu=False):
    cg, sc, sa = load("cg_analysis.py"), load("cqd1_score.py"), load("so_analysis.py")
    bud = load("mi_budget.py")
    cnt = bud.Count(a.tokenizer)
    cq_ids = [t["id"] for t in json.load(open(os.path.join(HERE, "cqd1_tasks.json")))["tasks"]]
    sn_ids = sniah_ids()
    out = {"mode": "neu" if neu else "main", "b_star": B_STAR}
    # stored comparators
    comp = {b: stored_rows(a.raw, COMP[b], "B1R") for b in COMP}
    b1 = s1_keyed(comp["s1"])
    tasks = sorted({t for t, _ in b1})
    b1_info = {k: run_info(bud, cnt, r, td) for k, (r, td) in b1.items()}
    b1_rows = {k: r for k, (r, _) in b1.items()}
    rep = {"tasks": len(tasks), "runs": len(b1), "official": round(cg.official_mean(b1_rows, tasks), 3) if len(tasks) == 40 else None,
           "fc": round(cg.fc_points(b1_rows, tasks), 3) if len(tasks) == 40 else None,
           "budget_mean": round(mean_budget(b1_info), 1)}
    rep["reproduced"] = (len(tasks) == 40 and cg.complete_s1(b1_rows, tasks) and rep["official"] == STORED["official"]
                         and rep["fc"] == STORED["fc"]
                         and abs(rep["budget_mean"] - STORED["budget_mean"]) <= STORED["budget_tol"] * STORED["budget_mean"])
    out["stored_comparator"] = rep
    missing = {}
    if neu:
        return neu_part(a, out, cg, bud, cnt, tasks, b1, b1_info, b1_rows, missing)
    arms = {b: load_arm(a, MAIN[b], "MI", missing) for b in MAIN}
    out["missing_runs"] = missing.get("MI", 0)
    out["duplicates"] = sum(x[2] for x in arms.values())
    out["preflight"] = {k: v for b in arms for k, v in arms[b][3].items()}
    out["preflight_ok"] = all(v["sha_all_true"] and v["pulled_source_sha_ok"] for v in out["preflight"].values())
    mi = {b: arms[b][0] for b in arms}
    mi_s1 = s1_keyed(mi["s1"])
    info = {"s1": {k: run_info(bud, cnt, r, td) for k, (r, td) in mi_s1.items()},
            "cq": {k: run_info(bud, cnt, r, td) for k, (r, td) in mi["cq"].items()},
            "sn": {k: run_info(bud, cnt, r, td) for k, (r, td) in mi["sn"].items()}}
    cinfo = {"s1": b1_info, "cq": {k: run_info(bud, cnt, r, td) for k, (r, td) in comp["cq"].items()},
             "sn": {k: run_info(bud, cnt, r, td) for k, (r, td) in comp["sn"].items()}}
    # validity
    val = {"s1": validity_main(mi["s1"], info["s1"]), "cq": validity_main(mi["cq"], info["cq"]),
           "sn": validity_main(mi["sn"], info["sn"])}
    det_rows = {k: v for b in arms for k, v in arms[b][1].items()}
    stored_all = {k: v for b in comp for k, v in comp[b].items()}
    same = sum(k in stored_all and (r.get("response") or "") == (stored_all[k][0].get("response") or "")
               for k, (r, _) in det_rows.items())
    val["c5_determinism"] = {"runs": len(det_rows), "identical": same, "ok": same >= DET_MIN_MAIN}
    out["validity"] = val
    out["complete"] = out["missing_runs"] == 0 and len(mi_s1) == 160 and len(mi["cq"]) == 76 and len(mi["sn"]) == 50
    out["valid"] = (not any(val[b]["failed"] for b in ("s1", "cq", "sn")) and val["c5_determinism"]["ok"]
                    and out["duplicates"] == 0 and rep["reproduced"])
    if not out["complete"]:
        out["label"] = "INCOMPLETE"
        return out
    if not out["valid"]:
        out["label"] = "INVALID"
        return out
    mi_rows = {k: r for k, (r, _) in mi_s1.items()}
    # primary
    prim = {k: v for k, v in cg.paired(capped(b1_rows, b1_info, B_STAR), capped(mi_rows, info["s1"], B_STAR), tasks).items() if k != "D"}
    prim["mi_ceiling"] = round(cg.official_mean(capped(mi_rows, info["s1"], B_STAR), tasks), 3)
    prim["b1_ceiling"] = round(cg.official_mean(capped(b1_rows, b1_info, B_STAR), tasks), 3)
    out["primary"] = prim
    # CodeQA and S-NIAH
    gold = {x["_id"]: x["answer"] for x in json.load(open(a.data)) if x["_id"] in set(cq_ids)}
    s_mi = cg.cq_scores({k: r for k, (r, _) in mi["cq"].items()}, cq_ids, gold, sc, "_MI")
    s_b1 = cg.cq_scores({k: r for k, (r, _) in comp["cq"].items()}, cq_ids, gold, sc, "_B1R")
    d = [statistics.mean(s_mi[i]) - statistics.mean(s_b1[i]) for i in cq_ids]
    cq = {"mi_acc": round(cg.cq_acc(s_mi), 3), "b1r_acc": round(cg.cq_acc(s_b1), 3),
          "diff": round(cg.cq_acc(s_mi) - cg.cq_acc(s_b1), 3), "ci95_descriptive": cg.boot_diff(s_b1, s_mi, cq_ids)["ci"],
          "tasks_up": sum(x > 0 for x in d), "tasks_down": sum(x < 0 for x in d)}
    spec = {f"sniah_{x['index']:02d}": x["value"] for x in json.load(open(a.sniah_spec))}
    a_mi = [sa.sniah_score((mi["sn"].get(f"{t}_d1_L20000_s1_MI") or ({}, None))[0].get("response"), spec[t]) for t in sn_ids]
    a_b1 = [sa.sniah_score((comp["sn"].get(f"{t}_d1_L20000_s1_B1R") or ({}, None))[0].get("response"), spec[t]) for t in sn_ids]
    sn = {"mi_acc": round(statistics.mean(a_mi), 3), "b1r_acc": round(statistics.mean(a_b1), 3),
          "diff": round(statistics.mean(a_mi) - statistics.mean(a_b1), 3),
          "tasks_up": sum(x > y for x, y in zip(a_mi, a_b1)), "tasks_down": sum(x < y for x, y in zip(a_mi, a_b1))}
    out["cq"], out["sniah"] = cq, sn
    br = {b: {"mi_mean": round(mean_budget(info[b]), 1), "comparator_mean": round(mean_budget(cinfo[b]), 1),
              "ratio": ratio(mean_budget(info[b]), mean_budget(cinfo[b]))} for b in info}
    out["budget"] = br
    c = {"c1_p_lt_0.05": prim["p"] < ALPHA, "c2_effect_gt_0": prim["effect_points"] > 0,
         "c3_cq_diff_ge_minus5": cq["diff"] >= CQ_HARM_MIN, "c4_sniah_diff_ge_minus4": sn["diff"] >= SNIAH_MIN,
         "c5_budget_ratio_le_1.10": all(br[b]["ratio"] is not None and br[b]["ratio"] <= BUDGET_RATIO_MAX for b in br)}
    out["conditions"] = c
    out["label"] = "GO" if all(c.values()) else "STOP"
    # descriptive (no decision)
    unc = {k: v for k, v in cg.paired(b1_rows, mi_rows, tasks).items() if k != "D"}
    desc = {"s1_uncapped": {"mi_official": round(cg.official_mean(mi_rows, tasks), 3), "b1_official": rep["official"],
                            "mi_fc": round(cg.fc_points(mi_rows, tasks), 3), "b1_fc": rep["fc"],
                            "paired_descriptive": unc},
            "curve": {lab: {"mi": round(cg.official_mean(capped(mi_rows, info["s1"], cap), tasks), 3),
                            "b1": round(cg.official_mean(capped(b1_rows, b1_info, cap), tasks), 3)} for lab, cap in CURVE}}
    keys = sorted(mi_rows)
    cm, cb_ = capped(mi_rows, info["s1"], B_STAR), capped(b1_rows, b1_info, B_STAR)
    desc["s1_discordant_pairs"] = {"ceiling_up": sum(cm[k]["score"] > cb_[k]["score"] for k in keys),
                                   "ceiling_down": sum(cm[k]["score"] < cb_[k]["score"] for k in keys),
                                   "ceiling_tied": sum(cm[k]["score"] == cb_[k]["score"] for k in keys),
                                   "delegation": delegation(b1_info, info["s1"], keys)}
    desc["cq_delegation"] = delegation(cinfo["cq"], {k.replace("_MI", "_B1R"): v for k, v in info["cq"].items()},
                                       [k.replace("_MI", "_B1R") for k in info["cq"]])
    desc["sniah_delegation"] = delegation(cinfo["sn"], {k.replace("_MI", "_B1R"): v for k, v in info["sn"].items()},
                                          [k.replace("_MI", "_B1R") for k in info["sn"]])
    desc["arms"] = {"s1": {"MI": arm_desc(info["s1"], mi_s1), "B1'": arm_desc(b1_info, b1, comply=False)},
                    "cq": {"MI": arm_desc(info["cq"], mi["cq"]), "B1R": arm_desc(cinfo["cq"], comp["cq"], comply=False)},
                    "sn": {"MI": arm_desc(info["sn"], mi["sn"]), "B1R": arm_desc(cinfo["sn"], comp["sn"], comply=False)}}
    for b in ("s1", "cq", "sn"):
        desc["arms"][b]["wall_ratio_mi_over_comparator"] = ratio(desc["arms"][b]["MI"]["wall_mean"],
                                                                 list(desc["arms"][b].values())[1]["wall_mean"])
    ctx = contexts(a, tasks, cq_ids, json.load(open(a.sniah_spec)))
    desc["coverage_v2_1"] = coverage_of({"S1_MI": mi["s1"], "S1_B1'": comp["s1"], "CQ_MI": mi["cq"], "CQ_B1R": comp["cq"],
                                         "SN_MI": mi["sn"], "SN_B1R": comp["sn"]}, ctx)
    out["descriptive"] = desc
    return out


def neu_part(a, out, cg, bud, cnt, tasks, b1, b1_info, b1_rows, missing):
    """NEU (descriptive only): validity counts, NEU - B1', MI - NEU (if the MI S1 rows are complete), budget ratio, curve."""
    rows, _, dup, pre = load_arm(a, NEU_KERNELS, "NEU", missing)
    neu = s1_keyed(rows)
    info = {k: run_info(bud, cnt, r, td) for k, (r, td) in neu.items()}
    out.update({"missing_runs": missing.get("NEU", 0), "duplicates": dup, "preflight": pre,
                "validity": validity_main(rows, info)})
    out["validity"].pop("failed")
    out["complete"] = out["missing_runs"] == 0 and len(neu) == 160
    out["label"] = "COMPLETE (descriptive)" if out["complete"] and dup == 0 else "INCOMPLETE"
    if out["label"] == "INCOMPLETE":
        return out
    n_rows = {k: r for k, (r, _) in neu.items()}
    d = {"neu_minus_b1_ceiling": {k: v for k, v in cg.paired(capped(b1_rows, b1_info, B_STAR), capped(n_rows, info, B_STAR), tasks).items() if k != "D"},
         "neu_minus_b1_uncapped": {k: v for k, v in cg.paired(b1_rows, n_rows, tasks).items() if k != "D"},
         "budget_ratio_neu_over_b1": ratio(mean_budget(info), mean_budget(b1_info)),
         "curve": {lab: {"neu": round(cg.official_mean(capped(n_rows, info, cap), tasks), 3),
                         "b1": round(cg.official_mean(capped(b1_rows, b1_info, cap), tasks), 3)} for lab, cap in CURVE},
         "arm": arm_desc(info, neu), "delegation_vs_b1": delegation(b1_info, info, sorted(n_rows))}
    mrows, _, mdup, _ = load_arm(a, MAIN["s1"], "MI", {})
    mi = s1_keyed(mrows)
    if len(mi) == 160 and mdup == 0:
        minfo = {k: run_info(bud, cnt, r, td) for k, (r, td) in mi.items()}
        m_rows = {k: r for k, (r, _) in mi.items()}
        d["mi_minus_neu_ceiling"] = {k: v for k, v in cg.paired(capped(n_rows, info, B_STAR), capped(m_rows, minfo, B_STAR), tasks).items() if k != "D"}
        d["mi_minus_neu_uncapped"] = {k: v for k, v in cg.paired(n_rows, m_rows, tasks).items() if k != "D"}
        d["budget_ratio_mi_over_neu"] = ratio(mean_budget(minfo), mean_budget(info))
    else:
        d["mi_minus_neu_ceiling"] = None
    out["descriptive"] = d
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--neu", action="store_true")
    ap.add_argument("--raw", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--data", default=None, help="LongBench-v2 data.json (CodeQA gold and contexts; main mode)")
    ap.add_argument("--sniah-spec", default=os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "sniah", "spec.json"))
    ap.add_argument("--shards", default=None, help="OOLONG shards glob (coverage v2.1, descriptive)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    if a.pilot:
        if not PILOT_RUN:
            print("NOT APPROVED", file=sys.stderr)
            return 3
    elif not MAIN_RUN:
        print("NOT APPROVED: MAIN_RUN = False (set only for the single analysis run of an approved part)", file=sys.stderr)
        return 3
    elif not a.neu and not a.data:
        print("FAIL: --data is required in the main mode", file=sys.stderr)
        return 2
    try:
        out = pilot(a) if a.pilot else main_part(a, neu=a.neu)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 5
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"label": out["label"], "preflight_ok": out.get("preflight_ok")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
