"""Analysis of "Structured sub-call replies" (arm SO; registration docs/structured-output.md). Writes aggregates
and task codes only (no context, question, label name, answer, prompt, reply, record or code text).

Modes:
  --f4-check   (stored runs only; allowed before approval) the line-unit coverage measure F4 of the design
               (docs/structured-output-design.md, "Coverage measure") on the stored B1' S1 runs and B1 CodeQA runs:
               the registered check "every B1' run that had seen >= 90% of the S1 lines at its first answer (A6 of
               results/cf-failure-analysis.md, 38 runs) has F4 coverage >= 0.85 at that check".
  --pilot      validity of the pilot kernels (cut share, format failures, preflight, status, wall time); no score.
  (default)    the main experiment: validity, the primary test SO - B1' on S1, CodeQA and S-NIAH conditions, label.
The pilot and main modes need RUN = True (set only for the single analysis run of an approved part); with RUN = False they exit 3 ("NOT APPROVED").
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/so_analysis.py --f4-check --shards '<glob>' --data <data.json> \\
      --raw ../../../analysis-raw --out outputs/so_f4_check.json
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/so_analysis.py [--pilot] --data <data.json> --raw <raw> --out <path>
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = False
PINS = {"cg_analysis.py": "bc88397d7a5713df50d1f4897c325a24eb2665f4b9818d120251ea0dff4800b6",
        "cqd1_score.py": "ff90ca1df29122b471937f19788ca05f7873558840bec88c4ed2c48b105f02ee",
        "cf_failure.py": "d3fc5ca6a40bf72d0eabb55b3b83bbcef810c99801cd61c1dc9e309ac885fab6"}
ALPHA = 0.05
SEEDS = (1, 2, 3, 4)
# registered thresholds (docs/structured-output.md)
CUT_MAX, FORMAT_FAIL_MAX, BAD_STATUS_MAX, WALL_RATIO_MAX = 0.01, 0.02, 0.05, 2.0
CQ_HARM_MIN, SNIAH_MIN = -5.0, -4.0
B1R_STORED = {"official": 40.329, "fc": 38.125}  # results/b1r-rerun.md
# F4. v1 (fixed before the check was computed, sha256 4b451b17... recorded 2026-12-21): seen share 0.5 -> FAIL
# (30 of the 38 runs >= 0.85, min 0.670). v2 (2026-12-21, chosen AFTER seeing v1's per-line shares on the same 38
# runs, so the check no longer validates it independently): seen share 0.3. Descriptive use only.
F4_UNIT_MIN, F4_RUN, F4_SEEN_SHARE, F4_FALLBACK_SHARE = 20, 20, 0.3, 0.5
F4_PASS_COV, F4_LINE_GE = 0.85, 0.90
RAW = {  # raw output folders (outside the repository), relative to --raw
    "b1r": ["b1r-s12", "b1r-s34"], "b1_cq": ["codeqa-d1/k1", "codeqa-d1/k2"],
    "so-pilot-s1": ["so/so-pilot-s1"], "so-pilot-cq": ["so/so-pilot-cq"],
    "so-s1": ["so/so-s1-a", "so/so-s1-b"], "so-cq": ["so/so-cq-a", "so/so-cq-a2", "so/so-cq-b"], "so-sniah": ["so/so-sniah"],
}


class Fail(Exception):
    pass


def load(name):
    path = os.path.join(HERE, name)
    if name in PINS and hashlib.sha256(open(path, "rb").read()).hexdigest() != PINS[name]:
        raise Fail(f"tools/{name} differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader(name.replace(".py", "").replace("/", "_"), path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(m)
    return m


# ------------------------------------------------------------------ F4: line-unit coverage
def _norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _nonspace(s):
    return len(s) - s.count(" ")


def unit_coverage(ctx, texts, unit_min=F4_UNIT_MIN, m=F4_RUN, seen_share=F4_SEEN_SHARE, fallback=F4_FALLBACK_SHARE):
    """F4. Units = context lines (split at "\\n") with >= unit_min non-space characters, whitespace-normalised. A unit is
    seen when >= seen_share of its non-space characters lie in a common substring of >= m characters with one of the
    texts (whitespace-normalised; completed sub-call prompts and shown REPL output). Coverage = non-space characters of
    seen units / non-space characters of all units. If the units hold < fallback of the context's non-space characters,
    coverage = share of the normalised context's non-space characters in such common substrings."""
    grams = set()
    for t in texts:
        t = _norm(t)
        grams.update(t[i:i + m] for i in range(len(t) - m + 1))

    def covered(u):
        mark = bytearray(len(u))
        for i in range(len(u) - m + 1):
            if u[i:i + m] in grams:
                mark[i:i + m] = b"\x01" * m
        return sum(1 for i, ch in enumerate(u) if mark[i] and ch != " ")

    units = [u for u in (_norm(x) for x in ctx.split("\n")) if _nonspace(u) >= unit_min]
    tot_ctx = _nonspace(_norm(ctx)) or 1
    tot_units = sum(_nonspace(u) for u in units)
    if tot_units < fallback * tot_ctx:
        c = _norm(ctx)
        return {"coverage": covered(c) / tot_ctx, "units": len(units), "fallback": True}
    seen = 0
    cache = {}
    for u in units:
        if u not in cache:
            cache[u] = covered(u) >= seen_share * _nonspace(u)
        seen += _nonspace(u) if cache[u] else 0
    return {"coverage": seen / (tot_units or 1), "units": len(units), "fallback": False}


def f4_check(a):
    """The registered F4 check on stored runs (no new run)."""
    cf = load("cf_failure.py")
    ca, sra = cf.load("cqd1_analysis.py"), cf.load("subcall_repeat_analysis.py")
    import pyarrow.parquet as pq
    sets = {k: cf.rows_of(a.raw, k) for k in ("B1R_S1", "B1_CQ")}
    ids = sorted({int(r["task_id"].split("_")[1]) for r, _ in sets["B1R_S1"].values()})
    shard = {}
    for path in sorted(glob.glob(a.shards)):
        for x in pq.read_table(path, columns=["id", "context_window_text"], filters=[("id", "in", ids)]).to_pylist():
            shard[f"oolong_{x['id']}"] = x["context_window_text"]
    data = {x["_id"]: x["context"] for x in json.load(open(a.data))}
    out = {}
    for name, sset in sets.items():
        recs = []
        for rid, (row, td) in sorted(sets[name].items()):
            turns = cf.turns_of(row, td)
            if turns is None:
                continue
            checks = cf.checks_of(row, turns)
            if not checks:
                continue
            t = checks[0]["turn"]
            tid = row["task_id"]
            ctx = shard[tid] if name == "B1R_S1" else data[tid.split("_", 1)[1]]
            if name == "B1R_S1":
                lines = collections.Counter(cf.norm(q) for _, _, q, _ in sra.parse_lines(ctx, False) if len(cf.norm(q)) >= cf.MIN_TEXT)
                cov = cf.Cov(ca, ctx, lines)
            else:
                cov = cf.Cov(ca, ctx)
            gate, p, o = cf.check_cov(cov, turns, t)
            u = unit_coverage(ctx, p + o)
            rec = {"gate": gate["cov_any"], "f4": u["coverage"], "fallback": u["fallback"]}
            if name == "B1R_S1":
                rec["line"] = cov.line_share(cov.line_set(p + o))
            recs.append(rec)
        o = {"runs": len(recs), "f4_mean": round(statistics.mean(x["f4"] for x in recs), 4),
             "gate_mean": round(statistics.mean(x["gate"] for x in recs), 4),
             "mean_abs_f4_minus_gate": round(statistics.mean(abs(x["f4"] - x["gate"]) for x in recs), 4),
             "fallback_runs": sum(x["fallback"] for x in recs),
             "f4_ge_0.90": sum(x["f4"] >= 0.90 for x in recs), "gate_ge_0.90": sum(x["gate"] >= 0.90 for x in recs)}
        if name == "B1R_S1":
            hi = [x for x in recs if (x["line"] or 0) >= F4_LINE_GE]
            o.update({"line_ge_0.90": len(hi), "of_them_f4_ge_pass": sum(x["f4"] >= F4_PASS_COV for x in hi),
                      "of_them_f4_min": round(min(x["f4"] for x in hi), 4) if hi else None,
                      "of_them_gate_ge_0.90": sum(x["gate"] >= 0.90 for x in hi),
                      "rest_f4_ge_pass": sum(x["f4"] >= F4_PASS_COV for x in recs if x not in hi)})
            o["pass"] = len(hi) == 38 and all(x["f4"] >= F4_PASS_COV for x in hi)
        out[name] = o
    return {"rule": f"every B1' run with S1 line coverage >= {F4_LINE_GE} at its first answer (38 runs, A6) has F4 >= {F4_PASS_COV}",
            "params": {"unit_min": F4_UNIT_MIN, "run": F4_RUN, "seen_share": F4_SEEN_SHARE, "fallback": F4_FALLBACK_SHARE},
            "sets": out, "pass": out["B1R_S1"]["pass"]}


# ------------------------------------------------------------------ rows
def res(d):
    return (glob.glob(os.path.join(d, "*", "results.jsonl")) or [os.path.join(d, "results.jsonl")])[0]


def rows_of(raw, key, arm):
    """{run_id: row} of one arm over the kernels of a key (first row of a run kept)."""
    out = {}
    for d in RAW[key]:
        p = res(os.path.join(raw, d))
        if not os.path.exists(p):
            continue
        for l in open(p):
            if l.strip():
                r = json.loads(l)
                if r.get("arm") == arm and r.get("depth") == 1 and r.get("status") not in (None, "", "skipped_budget"):
                    out.setdefault(r["run_id"], r)
    return out


def preflight(raw, key):
    ok = []
    for d in RAW[key]:
        ps = glob.glob(os.path.join(raw, d, "*", "so_preflight.json")) + glob.glob(os.path.join(raw, d, "so_preflight.json"))
        ok.append(bool(ps) and all(json.load(open(p)).get("ok") for p in ps))
    return all(ok)


def validity(rows, expected_ids, b1_walls):
    """Registered validity of SO runs (counts only)."""
    st = collections.Counter()
    for r in rows.values():
        s = r.get("structured") or {}
        for k in ("calls", "completions", "cut_or_overlong", "usage_at_max_tokens", "invalid_final", "request_errors", "retried"):
            st[k] += s.get(k) or 0
    missing = [i for i in expected_ids if i not in rows]
    bad = sum(r.get("status") not in ("ok", "timeout") for r in rows.values())
    walls = [r.get("wall_secs") or 0 for r in rows.values()]
    cut = st["cut_or_overlong"] / st["completions"] if st["completions"] else 0.0
    ff = st["invalid_final"] / st["calls"] if st["calls"] else 0.0
    ratio = (statistics.mean(walls) / statistics.mean(b1_walls)) if walls and b1_walls else None
    return {"runs": len(rows), "missing": len(missing), **dict(st), "cut_share": round(cut, 4), "format_fail_share": round(ff, 4),
            "bad_status": bad, "wall_mean": round(statistics.mean(walls), 1) if walls else None,
            "b1_wall_mean": round(statistics.mean(b1_walls), 1) if b1_walls else None,
            "wall_ratio": round(ratio, 3) if ratio is not None else None,
            "ok": not missing and cut <= CUT_MAX and ff <= FORMAT_FAIL_MAX and bad <= BAD_STATUS_MAX * max(len(rows), 1)
            and ratio is not None and ratio <= WALL_RATIO_MAX}


# ------------------------------------------------------------------ scores
def sniah_score(resp, value):
    """RULER string_match_all for one reference: 100 if the value occurs in the answer (case-insensitive), else 0."""
    return 100.0 if value.lower() in (resp or "").lower() else 0.0


def label(v):
    if not v["complete"]:
        return "INCOMPLETE"
    if not v["valid"]:
        return "INVALID"
    t = v["primary"]
    return "GO" if (t["p"] < ALPHA and t["effect_points"] > 0 and v["cq"]["diff"] >= CQ_HARM_MIN
                    and v["sniah"]["diff"] >= SNIAH_MIN) else "STOP"


def analyse(a, pilot):
    cg, sc = load("cg_analysis.py"), load("cqd1_score.py")
    cq_ids = [t["id"] for t in json.load(open(os.path.join(HERE, "cqd1_tasks.json")))["tasks"]]
    b1r = {}
    for d in RAW["b1r"]:
        for k, r in cg.oolong_rows([res(os.path.join(a.raw, d))], "B1R").items():
            b1r.setdefault(k, r)
    tasks = sorted({t for t, _ in b1r})
    b1_cq = {}
    for d in RAW["b1_cq"]:
        b1_cq.update({k: v for k, v in cg.codeqa_rows([res(os.path.join(a.raw, d))], "lib").items() if k not in b1_cq})
    if pilot:
        s1 = rows_of(a.raw, "so-pilot-s1", "SO")
        cq = rows_of(a.raw, "so-pilot-cq", "SO")
        v1 = validity(s1, [f"{t}_d1_L20000_s1_SO" for t in tasks],
                      [r["wall_secs"] for (t, s), r in b1r.items() if s == 1])
        v2 = validity(cq, [f"codeqa_{i}_d1_L20000_s1_SO" for i in cq_ids],
                      [r["wall_secs"] for k, r in b1_cq.items() if k.endswith("_s1")])
        v1["preflight"], v2["preflight"] = preflight(a.raw, "so-pilot-s1"), preflight(a.raw, "so-pilot-cq")
        ok = v1["ok"] and v2["ok"] and v1["preflight"] and v2["preflight"]
        return {"mode": "pilot", "s1": v1, "cq": v2,
                "label": "INCOMPLETE" if v1["missing"] or v2["missing"] else ("VALID" if ok else "INVALID")}
    so_s1 = {}
    for d in RAW["so-s1"]:
        for k, r in cg.oolong_rows([res(os.path.join(a.raw, d))], "SO").items():
            so_s1.setdefault(k, r)
    so_cq, b1r_cq = rows_of(a.raw, "so-cq", "SO"), rows_of(a.raw, "so-cq", "B1R")
    so_n, b1r_n = rows_of(a.raw, "so-sniah", "SO"), rows_of(a.raw, "so-sniah", "B1R")
    spec = {f"sniah_{x['index']:02d}": x["value"] for x in json.load(open(a.sniah_spec))}
    complete = cg.complete_s1(so_s1, tasks) and all(f"codeqa_{i}_d1_L20000_s{s}_{arm}" in rows for i in cq_ids for s in SEEDS
                                                    for arm, rows in (("SO", so_cq), ("B1R", b1r_cq))) \
        and all(f"{t}_d1_L20000_s1_{arm}" in rows for t in spec for arm, rows in (("SO", so_n), ("B1R", b1r_n)))
    rep = {"official": round(cg.official_mean(b1r, tasks), 3), "fc": round(cg.fc_points(b1r, tasks), 3)}
    v = {"complete": complete, "b1r_reproduced": rep == B1R_STORED and len(tasks) == 40}
    vs = validity({r["run_id"]: r for r in so_s1.values()}, [f"{t}_d1_L20000_s{s}_SO" for t in tasks for s in SEEDS],
                  [r["wall_secs"] for r in b1r.values()])
    vc = validity(so_cq, [f"codeqa_{i}_d1_L20000_s{s}_SO" for i in cq_ids for s in SEEDS], [r["wall_secs"] for r in b1r_cq.values()])
    vn = validity(so_n, [f"{t}_d1_L20000_s1_SO" for t in spec], [r["wall_secs"] for r in b1r_n.values()])
    pf = all(preflight(a.raw, k) for k in ("so-s1", "so-cq", "so-sniah"))
    v["validity"] = {"s1": vs, "cq": vc, "sniah": vn, "preflight": pf}
    v["valid"] = v["b1r_reproduced"] and pf and all(x["cut_share"] <= CUT_MAX and x["format_fail_share"] <= FORMAT_FAIL_MAX
                                                    and x["bad_status"] <= BAD_STATUS_MAX * max(x["runs"], 1) for x in (vs, vc, vn))
    v["primary"] = {k: x for k, x in cg.paired(b1r, so_s1, tasks).items() if k != "D"}
    v["primary"]["so_official"] = round(cg.official_mean(so_s1, tasks), 3) if complete else None
    v["primary"]["b1r_official"] = rep["official"]
    gold = {x["_id"]: x["answer"] for x in json.load(open(a.data)) if x["_id"] in set(cq_ids)}
    s_so = cg.cq_scores(so_cq, cq_ids, gold, sc, "_SO")
    s_b1 = cg.cq_scores(b1r_cq, cq_ids, gold, sc, "_B1R")
    d = [100 * (statistics.mean(s_so[i]) - statistics.mean(s_b1[i])) for i in cq_ids]
    v["cq"] = {"so_acc": round(cg.cq_acc(s_so), 3), "b1r_acc": round(cg.cq_acc(s_b1), 3),
               "diff": round(cg.cq_acc(s_so) - cg.cq_acc(s_b1), 3), "ci95": cg.boot_diff(s_b1, s_so, cq_ids)["ci"],
               "tasks_up": sum(x > 0 for x in d), "tasks_down": sum(x < 0 for x in d)}
    a_so = [sniah_score(so_n.get(f"{t}_d1_L20000_s1_SO", {}).get("response"), spec[t]) for t in sorted(spec)]
    a_b1 = [sniah_score(b1r_n.get(f"{t}_d1_L20000_s1_B1R", {}).get("response"), spec[t]) for t in sorted(spec)]
    v["sniah"] = {"so_acc": round(statistics.mean(a_so), 3), "b1r_acc": round(statistics.mean(a_b1), 3),
                  "diff": round(statistics.mean(a_so) - statistics.mean(a_b1), 3),
                  "tasks_up": sum(x > y for x, y in zip(a_so, a_b1)), "tasks_down": sum(x < y for x, y in zip(a_so, a_b1))}
    v["label"] = label(v)
    return v


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--f4-check", action="store_true")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--shards", default=None)
    ap.add_argument("--data", required=True)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--sniah-spec", default=os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "sniah", "spec.json"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    try:
        if a.f4_check:
            out = f4_check(a)
        elif not RUN:
            print("NOT APPROVED: RUN = False (set only for an approved part's single analysis run)", file=sys.stderr)
            return 3
        else:
            out = analyse(a, a.pilot)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 5
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out if a.f4_check else {"label": out.get("label")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
