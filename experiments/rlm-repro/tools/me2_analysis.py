"""Analysis of the "Map-extract pilot v2" (docs/map-extract-pilot-v2.md). PILOT, descriptive, run once; no test, no
p-value. Offline: no model call, no network. Writes aggregates only (counts, shares, points; task codes; question-kind
codes of subcall_repeat_analysis.scope_rule); no context, question, label name, answer, prompt, reply or code.

Arms: B1 = the stored d1 runs of seed 1 (as v1: S1 outputs/kb/kb + outputs/kb2/kb2, 40 runs; CodeQA d1 kernel k1, 19
runs); ME v2 = tools/me2_build.py, seed 1; ME v1 = the v1 kernels (for the v1 / v2 comparison only).
Reuses tools/me_analysis.py (run version of 2026-12-16, pinned; only its functions are used) and tools/cg_analysis.py.
Order of the full run (any failure: exit 2, nothing after it is computed):
  1. pins; reproduction of B1 seed 1 (S1 official 39.590, fully correct 37.5 = 15 / 40; CodeQA 31.58 = 6 / 19); else
     exit 2;
  2. configuration: every ME v2 record has chunk_tokens_max 4000 and max_tokens 4096; else exit 2;
  3. completeness: a row with a status other than skipped_budget for each of the 40 + 19 runs; else INCOMPLETE (a kernel
     that reached its cap; the missing runs go to a continuation kernel of the same run_rlm.py sha256, approved
     separately; --me-oolong / --me-codeqa are then given once per session, first session first, and the first row
     of a run is kept);
  4. VALIDITY (before any score is computed): per benchmark, replies cut at max_tokens (finish "length") / replies
     received (ok) <= 0.10 on S1 AND on CodeQA; else INVALID (no FULL / STOP);
  5. DECISION (fixed, as v1): FULL iff ME v2 - B1 >= +5 points (S1 official) AND >= -5 points (CodeQA accuracy); else
     STOP;
  6. descriptive (also after INVALID, without a decision): fully correct; per-task differences (codes); up / down /
     tied (rounded to 6 decimals, and with |difference| >= 0.01); by question kind (kind of each task kept in the
     tool); W0-W3, coverage, H flags, runs without a root sub-call (cg_analysis.diag_s1 / diag_cq, unchanged);
     `evidence` use; extraction and run cost; v1 / v2 comparison (parts, requests, cut share, NONE share, `evidence`
     use, scores).
Guard: while RUN is False the script exits 3 before reading any file, except --reproduce-only and --cost-only. The run
file differs from the committed file only in the line `RUN = False` -> `RUN = True`.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/me2_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --data ../../../analysis-raw/longbench-v2/data.json --cqd1 ../../../analysis-raw/codeqa-d1/k1 \\
      --me1-oolong ../../../analysis-raw/me/oolong-s1 --me1-codeqa ../../../analysis-raw/me/codeqa-s1 \\
      --me-oolong <dir> --me-codeqa <dir> --out outputs/me2_analysis.json
  ... --reproduce-only | --cost-only --tokenizer ../../../analysis-raw/qwen3-tokenizer/tokenizer.json
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = False
PINS = {"me_analysis.py": "d8b4edd36c06c265bd7e9c1dcecee2270da41c2578b807fb17e1fda64e6bf05a"}  # run version, 2026-12-16
CUT_MAX = 0.10  # validity: share of extraction replies cut at max_tokens, per benchmark
CHUNK_TOKENS, EXTRACT_MAX_TOKENS = 4000, 4096
# cost estimate (before the run) [Hyp]
SETUP_S, ROOT_CAP_S, ME_BUDGET_S, PREFILL_TPS, GEN_TPS_POINT, GEN_TPS_HIGH = 230.0, 930.0, 600.0, 3000.0, 60.0, 32.0
OUT_POINT = {"S1": 1365, "CodeQA": 100}  # tokens per reply: S1 = mean of tools/me2_select.py for (4000; 4096); CodeQA above v1 mean
OUT_HIGH = EXTRACT_MAX_TOKENS


class Fail(Exception):
    pass


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load_pinned(name):
    path = os.path.join(HERE, name)
    if sha_file(path) != PINS[name]:
        raise Fail(f"{name} differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader(name[:-3] + "_v1", path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name[:-3] + "_v1", loader))
    loader.exec_module(m)
    return m


def validity(s1_rows, cq_rows):
    """Cut share per benchmark from the map_extract records (no score read)."""
    out = {}
    for name, rows in (("S1", s1_rows), ("CodeQA", cq_rows)):
        m = [r.get("map_extract") or {} for r in rows]
        ok = sum(x.get("ok") or 0 for x in m)
        cut = sum(x.get("finish_length") or 0 for x in m)
        share = cut / ok if ok else 1.0
        out[name] = {"replies_ok": ok, "replies_cut": cut, "cut_share": round(share, 4), "valid": share <= CUT_MAX}
    out["valid"] = out["S1"]["valid"] and out["CodeQA"]["valid"]
    return out


def config_ok(rows):
    return all((r.get("map_extract") or {}).get("chunk_tokens_max") == CHUNK_TOKENS
               and (r.get("map_extract") or {}).get("max_tokens") == EXTRACT_MAX_TOKENS for r in rows)


def updown(d, thr=0.0):
    return {"up": sum(x > thr for x in d.values()), "down": sum(x < -thr for x in d.values()),
            "tied": sum(-thr <= x <= thr for x in d.values())}


def by_kind(kind, tasks, arms):
    """{kind: {tasks, <arm>_official, <arm>_fc, up/down/tied of the last arm minus the first}} (official score)."""
    out = {}
    names = list(arms)
    for k in sorted(set(kind[t] for t in tasks)):
        ts = [t for t in tasks if kind[t] == k]
        sc = lambda rows, t: (rows[t].get("score") or 0.0) if t in rows else 0.0
        row = {"tasks": len(ts)}
        for n in names:
            row[f"{n}_official"] = round(100 * sum(sc(arms[n], t) for t in ts) / len(ts), 2)
            row[f"{n}_fc"] = round(100 * sum(sc(arms[n], t) == 1.0 for t in ts) / len(ts), 2)
        d = {t: sc(arms[names[-1]], t) - sc(arms[names[0]], t) for t in ts}
        row.update({f"{names[-1]}_minus_{names[0]}": updown(d)})
        out[k] = row
    return out


def res(d):
    return (glob.glob(os.path.join(d, "*", "results.jsonl")) or [os.path.join(d, "results.jsonl")])[0]


def tdir(d):
    return (glob.glob(os.path.join(d, "*", "trajectories")) or [os.path.join(d, "trajectories")])[0]


def merged(ma, dirs, load_rows):
    """Rows of one or more sessions (first session first; the first row of a run is kept) and one trajectory folder."""
    rows, by_dir = {}, []
    for d in dirs:
        kept = []
        for k, v in load_rows(res(d)).items():
            if k not in rows:
                rows[k] = v
                kept.append(v)
        by_dir.append((tdir(d), kept))
    return rows, ma.linked_tdir(by_dir)


def summary(ma, rows_s1, rows_cq, tdir_s1, tdir_cq):
    e1, e2 = ma.extraction_cost(rows_s1), ma.extraction_cost(rows_cq)
    f = lambda e: {"parts": e["parts"], "calls": e["calls"], "ok": e["ok"], "none": e["none"],
                   "none_share": round(e["none"] / e["ok"], 4) if e["ok"] else None, "cut": e["finish_length"],
                   "cut_share": round(e["finish_length"] / e["ok"], 4) if e["ok"] else None, "errors": e["errors"],
                   "prompt_tokens": e["prompt_tokens"], "completion_tokens": e["completion_tokens"], "secs_sum": e["secs_sum"]}
    return {"S1": {**f(e1), "evidence_use": ma.evidence_use(rows_s1, tdir_s1)},
            "CodeQA": {**f(e2), "evidence_use": ma.evidence_use(rows_cq, tdir_cq)}}


def analyse(a):
    ma = load_pinned("me_analysis.py")
    rep = ma.reproduce(a.cqd1, a.data)
    if not rep["ok"]:
        raise Fail("reproduction of B1 seed 1 failed; no analysis")
    can = ma.load("cg_analysis.py")
    sc = can.load("cqd1_score.py")
    b1, tasks = ma.s1_rows_b1(can)
    me, tme = merged(ma, a.me_oolong, lambda p: ma.s1_rows_me(p, can))
    cq_tasks = can.cq_task_ids()
    mec, tmc = merged(ma, a.me_codeqa, lambda p: ma.cq_rows([p], "ME", can))
    if not config_ok(list(me.values()) + list(mec.values())):
        raise Fail("a ME v2 record does not carry chunk_tokens_max 4000 and max_tokens 4096")
    miss = {"ME_S1": ma.N_S1 - sum(t in me for t in tasks),
            "ME_CodeQA": ma.N_CQ - sum(f"codeqa_{t}_d1_L20000_s{ma.SEED}_ME" in mec for t in cq_tasks)}
    out = {"reproduction": rep, "missing_runs": miss}
    if any(miss.values()):
        out["result"] = "INCOMPLETE"
        return out
    val = validity(list(me.values()), list(mec.values()))  # before any score
    out["validity"] = val
    data = {x["_id"]: x for x in json.load(open(a.data))}
    gold = {t: data[t]["answer"] for t in cq_tasks}
    b1c = ma.cq_rows([os.path.join(a.cqd1, "codeqa_d1", "results.jsonl")], "lib", can)
    s1_diff = ma.s1_official(me, tasks) - ma.s1_official(b1, tasks)
    v_b1, v_me = ma.cq_correct(b1c, cq_tasks, gold, sc, ""), ma.cq_correct(mec, cq_tasks, gold, sc, "_ME")
    cq_diff = 100 * (sum(v_me.values()) - sum(v_b1.values())) / ma.N_CQ
    if val["valid"]:
        out["decision"] = ma.rule(s1_diff, cq_diff)
        out["result"] = out["decision"]["decision"]
    else:
        out["decision"] = None
        out["result"] = "INVALID"
    code = {t: f"S{i + 1:02d}" for i, t in enumerate(tasks)}
    sc1 = lambda rows, t: rows[t].get("score") or 0.0
    d = {code[t]: sc1(me, t) - sc1(b1, t) for t in tasks}
    out["s1_official_mean"] = {"B1": round(ma.s1_official(b1, tasks), 3), "ME2": round(ma.s1_official(me, tasks), 3)}
    out["s1_me2_minus_b1"] = {"points": s1_diff, **updown({k: round(v, 6) for k, v in d.items()}),
                              "abs_ge_0.01": updown(d, 0.01 - 1e-12)}
    out["s1_fully_correct"] = {"B1": round(ma.s1_fc(b1, tasks), 3), "ME2": round(ma.s1_fc(me, tasks), 3)}
    out["codeqa_accuracy"] = {"B1": round(100 * sum(v_b1.values()) / ma.N_CQ, 2), "ME2": round(100 * sum(v_me.values()) / ma.N_CQ, 2)}
    out["codeqa_me2_minus_b1"] = {"points": round(cq_diff, 2), "up": sum(v_me[t] > v_b1[t] for t in cq_tasks),
                                  "down": sum(v_me[t] < v_b1[t] for t in cq_tasks),
                                  "tied": sum(v_me[t] == v_b1[t] for t in cq_tasks)}
    out["per_task_diff_s1"] = {k: round(v, 6) for k, v in d.items()}
    # v1 rows (comparison only)
    me1 = ma.s1_rows_me(res(a.me1_oolong), can)
    me1c = ma.cq_rows([res(a.me1_codeqa)], "ME", can)
    v_me1 = ma.cq_correct(me1c, cq_tasks, gold, sc, "_ME")
    t1s, t1c = tdir(a.me1_oolong), tdir(a.me1_codeqa)
    kb_dirs = [os.path.join(HERE, "..", os.path.dirname(p), "trajectories") for p in can.B1_S1_FILES]
    b1_tdir = ma.linked_tdir([(k, list(b1.values())) for k in kb_dirs])
    k1_tdir = os.path.join(a.cqd1, "codeqa_d1", "trajectories")
    rows_b1 = {(t, ma.SEED): r for t, r in b1.items()}
    rows_me = {(t, ma.SEED): r for t, r in me.items()}
    d_b1, kind = can.diag_s1(rows_b1, b1_tdir, a.shards)
    d_me, kind2 = can.diag_s1(rows_me, tme, a.shards)
    if kind != kind2 or set(kind) != set(tasks):
        raise Fail("question kinds differ between arms")
    out["kind_of_task"] = {code[t]: kind[t] for t in tasks}
    out["s1_by_kind"] = by_kind(kind, tasks, {"B1": b1, "ME1": me1, "ME2": me})
    status = lambda rows: {"status": dict(collections.Counter(r.get("status") for r in rows)),
                           "ended_by": dict(collections.Counter(r.get("ended_by") for r in rows)),
                           "guard_stops": sum(bool(r.get("guard_stop")) for r in rows)}
    out["runs"] = {"ME2_S1": status(list(me.values())), "ME2_CodeQA": status(list(mec.values()))}
    out["extraction"] = {"ME2_S1": ma.extraction_cost(list(me.values())), "ME2_CodeQA": ma.extraction_cost(list(mec.values()))}
    out["cost"] = {"B1_S1": ma.whole_cost(list(b1.values()), b1_tdir, can), "ME2_S1": ma.whole_cost(list(me.values()), tme, can),
                   "B1_CodeQA": ma.whole_cost(list(b1c.values()), k1_tdir, can),
                   "ME2_CodeQA": ma.whole_cost(list(mec.values()), tmc, can)}
    out["diagnosis"] = {"B1_S1": d_b1, "ME2_S1": d_me,
                        "B1_CodeQA": can.diag_cq(b1c, k1_tdir, a.data, "", cq_tasks),
                        "ME2_CodeQA": can.diag_cq(mec, tmc, a.data, "_ME", cq_tasks)}
    v1 = summary(ma, list(me1.values()), list(me1c.values()), t1s, t1c)
    v2 = summary(ma, list(me.values()), list(mec.values()), tme, tmc)
    v1["S1"]["official_mean"], v2["S1"]["official_mean"] = round(ma.s1_official(me1, tasks), 3), out["s1_official_mean"]["ME2"]
    v1["S1"]["fully_correct"], v2["S1"]["fully_correct"] = round(ma.s1_fc(me1, tasks), 3), out["s1_fully_correct"]["ME2"]
    v1["CodeQA"]["accuracy"] = round(100 * sum(v_me1.values()) / ma.N_CQ, 2)
    v2["CodeQA"]["accuracy"] = out["codeqa_accuracy"]["ME2"]
    out["v1_vs_v2"] = {"ME1": v1, "ME2": v2}
    return out


# ------------------------------------------------------------------ cost estimate (before the run)
def cost_only(a):
    import time
    from contextlib import contextmanager
    from tokenizers import Tokenizer
    import pyarrow.parquet as pq
    ma = load_pinned("me_analysis.py")
    can = ma.load("cg_analysis.py")
    sys.path.insert(0, HERE)
    import me2_build as m2
    mb = m2.mb
    ns = {"json": json, "time": time, "contextmanager": contextmanager}
    exec(m2.me_src(), ns)
    if ns["ME_CHUNK_TOKENS"] != CHUNK_TOKENS or ns["ME_MAX_TOKENS"] != EXTRACT_MAX_TOKENS:
        raise Fail("me2_build constants differ")
    tok = Tokenizer.from_file(a.tokenizer)
    count = lambda t: len(tok.encode(t, add_special_tokens=False).ids)

    def parts(items):
        pt, pr = [], []
        for c, q in items:
            ps = ns["me_chunks"](c, count)
            pr.append(len(ps))
            pt.append([count(ns["me_prompt"](c, q, i, len(ps), s, e)) for i, (s, e, _) in enumerate(ps)])
        return pt, pr
    b1, tasks = ma.s1_rows_b1(can)
    ids = [int(t.split("_")[1]) for t in tasks]
    ctx = {}
    for p in sorted(glob.glob(a.shards)):
        for x in pq.read_table(p, columns=["id", "context_window_text", "question", "dataset"], filters=[("id", "in", ids)]).to_pylist():
            ctx[x["id"]] = x
    hab = mb.load("ha_build", os.path.join(HERE, "ha_build.py"))
    hgb = mb.load("hg_build", os.path.join(HERE, "hg_build.py"))
    with tempfile.TemporaryDirectory() as tmp:
        qi = hgb.load_text(hab.build_text("ha-a"), tmp, "me2_cost_runner").question_instruction
    s1_items = [(ctx[i]["context_window_text"], f"{qi(ctx[i]['dataset'])}\n\nQuestion: {ctx[i]['question']}") for i in ids]
    cb = mb.load("cqd1_build", os.path.join(HERE, "cqd1_build.py"), mb.CQD1_BUILD_SHA)
    rns = {}
    exec(cb.ROOT_FN_SRC, rns)
    data = {x["_id"]: x for x in json.load(open(a.data))}
    cq_tasks = can.cq_task_ids()
    cq_items = [(data[t]["context"], rns["codeqa_root_prompt"](data[t])) for t in cq_tasks]
    cr = ma.cq_rows([os.path.join(a.cqd1, "codeqa_d1", "results.jsonl")], "lib", can)
    w = {"S1": [r.get("wall_secs") or 0.0 for r in b1.values()], "CodeQA": [r.get("wall_secs") or 0.0 for r in cr.values()]}
    out = {"assumptions": {"setup_s": SETUP_S, "prefill_tokens_per_s": PREFILL_TPS, "gen_tokens_per_s_point": GEN_TPS_POINT,
                           "gen_tokens_per_s_high": GEN_TPS_HIGH, "out_tokens_point": OUT_POINT, "out_tokens_high": OUT_HIGH,
                           "me_budget_s": ME_BUDGET_S, "root_cap_s": ROOT_CAP_S}}
    for name, items in (("S1", s1_items), ("CodeQA", cq_items)):
        pt, pr = parts(items)
        flat = [x for p in pt for x in p]
        pre = [sum(p) / PREFILL_TPS for p in pt]
        point = SETUP_S + sum(pre) + sum(pr) * OUT_POINT[name] / GEN_TPS_POINT + sum(w[name])
        high = SETUP_S + sum(min(p + n * OUT_HIGH / GEN_TPS_HIGH, ME_BUDGET_S) for p, n in zip(pre, pr)) \
            + sum(min(2 * x, ROOT_CAP_S) for x in w[name])
        upper = SETUP_S + len(pr) * (ME_BUDGET_S + ROOT_CAP_S)
        out[name] = {"runs": len(pr), "parts": sum(pr), "parts_per_run": dict(sorted(collections.Counter(pr).items())),
                     "prompt_tokens": sum(flat), "max_prompt_tokens": max(flat), "b1_root_secs": round(sum(w[name]), 1),
                     "point_h": round(point / 3600, 2), "high_h": round(high / 3600, 2), "upper_h": round(upper / 3600, 2)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("--shards", "--data", "--cqd1", "--me1-oolong", "--me1-codeqa", "--tokenizer", "--out"):
        ap.add_argument(k, default=None)
    for k in ("--me-oolong", "--me-codeqa"):  # once per session (continuation kernel after an INCOMPLETE)
        ap.add_argument(k, action="append", default=None)
    ap.add_argument("--reproduce-only", action="store_true")
    ap.add_argument("--cost-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.reproduce_only:
            r = load_pinned("me_analysis.py").reproduce(a.cqd1, a.data)
            print(json.dumps(r, indent=1))
            return 0 if r["ok"] else 2
        if a.cost_only:
            print(json.dumps(cost_only(a), indent=1))
            return 0
        if not RUN:
            print("NOT APPROVED: RUN is False; nothing is read or computed", file=sys.stderr)
            return 3
        if not a.out or os.path.exists(a.out) or not a.me_oolong or not a.me_codeqa:
            raise Fail("--out missing or exists, or --me-oolong / --me-codeqa missing")
        out = analyse(a)
        text = json.dumps(out, indent=1, sort_keys=True)
        open(a.out, "w").write(text + "\n")
        print(text)
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
