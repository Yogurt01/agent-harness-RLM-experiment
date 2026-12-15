"""Analysis of the "Map-extract pilot" (docs/map-extract-pilot.md). PILOT, descriptive, run once; no test, no p-value.
Offline: no model call, no network. Prints and writes aggregates only (counts, shares, points; task codes); no context,
question, label name, answer, prompt, reply or code.

Arms: B1 = the stored d1 runs of seed 1 (S1: versions 27/28 arm "lib", outputs/kb/kb and outputs/kb2/kb2, 40 runs;
CodeQA: the CodeQA d1 kernel k1, 19 runs; other sessions than ME), ME = map-extract (tools/me_build.py), seed 1.
Order of the full run (any failure: exit 2, nothing after it is computed):
  1. pins of the reused tools (tools/cg_analysis.py, which pins its own); JSON check of every results line;
  2. reproduction of B1 seed 1 (before ME is read): S1 official mean (partial credit) and fully correct share, CodeQA
     accuracy (official reading); must equal the registered values; else STOP (exit 2);
  3. completeness: ME has a row with a status other than skipped_budget for each of its 40 + 19 runs; else INCOMPLETE
     (exit 0, no decision);
  4. DECISION (fixed): FULL (register the full experiment) iff ME - B1 on the S1 official score >= +5 points AND ME - B1
     on CodeQA accuracy >= -5 points; else STOP. No p-value;
  5. descriptive: fully correct share; per-task differences (codes); W0-W3, coverage, H flags, runs without a sub-call
     (existing tools, definitions unchanged: tools/cg_analysis.diag_s1 / diag_cq) for ME and B1 seed 1; share of ME
     runs whose root code uses `evidence`; cost of the extraction step (row field map_extract) and of the whole run.
Guard: while RUN is False the script exits 3 before reading any file, except --reproduce-only (B1 data only) and
--cost-only (B1 wall times, contexts for the part counts; prints counts only). The run file differs from the committed
file only in the line `RUN = False` -> `RUN = True`.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/me_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --data ../../../analysis-raw/longbench-v2/data.json --cqd1 ../../../analysis-raw/codeqa-d1/k1 \\
      --me-oolong <dir> --me-codeqa <dir> --out outputs/me_analysis.json
  ... --reproduce-only | --cost-only --tokenizer ../../../analysis-raw/qwen3-tokenizer/tokenizer.json
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, re, statistics, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = False
PINS = {
    "cg_analysis.py": "bc88397d7a5713df50d1f4897c325a24eb2665f4b9818d120251ea0dff4800b6",  # run version of 2026-12-15
}
SEED = 1
FULL_S1_MIN, FULL_CQ_MIN = 5.0, -5.0  # points; the fixed rule
B1_S1 = {"runs": 40, "official_mean": 39.59, "fc_points": 37.5, "fc_runs": 15}  # reproduced 2026-12-16 (--reproduce-only)
B1_CQ = {"runs": 19, "correct": 6, "acc_points": 31.58}  # = results/codeqa-d1.md, seed 1
N_S1, N_CQ = 40, 19
SETUP_S, ROOT_CAP_S = 230.0, 930.0  # kernel start-up (CodeQA k1/k2: 230-237 s); 900 s + guard grace
ME_BUDGET_S, PREFILL_TPS, GEN_TPS_POINT, GEN_TPS_HIGH, OUT_POINT, OUT_HIGH = 600.0, 3000.0, 60.0, 32.0, 300, 1024
EVIDENCE_RE = re.compile(r"\bevidence\b")


class Fail(Exception):
    pass


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load(name):
    path = os.path.join(HERE, name)
    if sha_file(path) != PINS[name]:
        raise Fail(f"{name} differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader(name[:-3], path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name[:-3], loader))
    loader.exec_module(m)
    return m


# ------------------------------------------------------------------ rows and measures (seed 1)
def s1_rows_b1(can):
    rows = can.oolong_rows([os.path.join(HERE, "..", p) for p in can.B1_S1_FILES], "lib")
    tasks = can.s1_tasks(rows)
    return {t: rows[(t, SEED)] for t in tasks if (t, SEED) in rows}, tasks


def s1_rows_me(path, can):
    rows = {}
    for r in can.jsonl(path):
        if r.get("depth") != 1 or r.get("arm") != "ME" or r.get("status") in (None, "", "skipped_budget"):
            continue
        if r["run_id"] != f"{r['task_id']}_d1_L20000_s{SEED}_ME" or int(r["seed"]) != SEED:
            raise Fail("a run id does not match arm ME, seed 1")
        rows.setdefault(str(r["task_id"]), r)
    return rows


def s1_official(rows, tasks):
    return 100 * sum((rows[t].get("score") or 0.0) if t in rows else 0.0 for t in tasks) / len(tasks)


def s1_fc(rows, tasks):
    return 100 * sum(t in rows and rows[t].get("score") == 1.0 for t in tasks) / len(tasks)


def cq_rows(paths, arm, can):
    out = {}
    for rid, r in can.codeqa_rows(paths, arm).items():
        if int(r.get("seed") or 0) == SEED:
            out[rid] = r
    return out


def cq_correct(rows, tasks, gold, sc, suffix):
    """{task: 0/1} with the official reading (LongBench-v2 extract_answer); a missing or failed run scores 0."""
    v = {}
    for t in tasks:
        r = rows.get(f"codeqa_{t}_d1_L20000_s{SEED}{suffix}")
        ok = r is not None and r.get("status") in ("ok", "timeout")
        v[t] = sc.score(sc.official(r.get("response")), gold[t]) if ok else 0
    return v


def rule(s1_diff, cq_diff):
    c = {"s1_me_minus_b1_ge_plus5": s1_diff >= FULL_S1_MIN, "codeqa_me_minus_b1_ge_minus5": cq_diff >= FULL_CQ_MIN}
    return {**c, "decision": "FULL" if all(c.values()) else "STOP"}


# ------------------------------------------------------------------ reproduction
def reproduce(cqd1_k1, data_path):
    can = load("cg_analysis.py")
    sc = can.load("cqd1_score.py")
    b1, tasks = s1_rows_b1(can)
    s1 = {"tasks": len(tasks), "runs": len(b1), "official_mean": round(s1_official(b1, tasks), 3),
          "fc_points": round(s1_fc(b1, tasks), 3), "fc_runs": sum(r.get("score") == 1.0 for r in b1.values())}
    cq_tasks = can.cq_task_ids()
    data = {x["_id"]: x for x in json.load(open(data_path))}
    gold = {t: data[t]["answer"] for t in cq_tasks}
    cr = cq_rows([os.path.join(cqd1_k1, "codeqa_d1", "results.jsonl")], "lib", can)
    v = cq_correct(cr, cq_tasks, gold, sc, "")
    cq = {"tasks": len(cq_tasks), "runs": len(cr), "correct": sum(v.values()), "acc_points": round(100 * sum(v.values()) / len(cq_tasks), 2)}
    want_s1 = {k: v for k, v in B1_S1.items() if v is not None}
    want_cq = {k: v for k, v in B1_CQ.items() if v is not None}
    ok = (s1["tasks"] == N_S1 and all(s1[k] == want_s1[k] for k in want_s1)
          and cq["tasks"] == N_CQ and all(cq[k] == want_cq[k] for k in want_cq) and len(want_s1) == 4 and len(want_cq) == 3)
    return {"S1": s1, "CodeQA": cq, "ok": ok}


# ------------------------------------------------------------------ descriptive
def evidence_use(rows, tdir):
    """Runs whose root wrote code naming `evidence` (any code block of any turn); code is scanned, never stored."""
    used = 0
    for r in rows:
        hit = False
        for f in sorted(glob.glob(os.path.join(tdir, str(r["run_id"]), "*.jsonl"))):
            for l in open(f):
                if not l.strip():
                    continue
                x = json.loads(l)
                if any(EVIDENCE_RE.search(cb.get("code") or "") for cb in x.get("code_blocks") or []):
                    hit = True
                    break
            break
        used += hit
    return {"runs": len(rows), "runs_using_evidence": used, "share": round(used / len(rows), 4) if rows else None}


def extraction_cost(rows):
    m = [r.get("map_extract") or {} for r in rows]
    secs = [x.get("secs") or 0.0 for x in m]
    errs = collections.Counter()
    for x in m:
        errs.update(x.get("errors") or {})
    return {"runs": len(rows), "runs_with_record": sum(bool(x) for x in m), "parts": sum(x.get("parts") or 0 for x in m),
            "calls": sum(x.get("calls") or 0 for x in m), "ok": sum(x.get("ok") or 0 for x in m),
            "none": sum(x.get("none") or 0 for x in m), "errors": dict(errs),
            "prompt_too_long": sum(x.get("prompt_too_long") or 0 for x in m),
            "finish_length": sum(x.get("finish_length") or 0 for x in m),
            "chunk_errors": sum(x.get("chunk_error") is not None for x in m if x),
            "parts_full_coverage": sum(x.get("covered_chars") == x.get("context_chars") for x in m if x),
            "evidence_injected_runs": sum((x.get("evidence_injected") or 0) > 0 for x in m),
            "sentence_added_runs": sum((x.get("sentence_added") or 0) > 0 for x in m),
            "prompt_tokens": sum(x.get("prompt_tokens") or 0 for x in m),
            "completion_tokens": sum(x.get("completion_tokens") or 0 for x in m),
            "secs_sum": round(sum(secs), 1), "secs_mean": round(statistics.mean(secs), 1) if secs else None,
            "secs_max": max(secs) if secs else None}


def whole_cost(rows, tdir, can):
    c = can.cost(rows, tdir)
    e = extraction_cost(rows)
    c["run_plus_extraction_secs_sum"] = round(c["wall_sum_s"] + e["secs_sum"], 1)
    c["tokens_in_with_extraction"] = c["tokens_total_in"] + e["prompt_tokens"]
    c["tokens_out_with_extraction"] = c["tokens_total_out"] + e["completion_tokens"]
    c["no_root_subcall_runs"] = sum((r.get("subcalls_attempted") or 0) == 0 for r in rows)
    return c


def linked_tdir(rows_by_dir):
    """One temporary folder with links to the trajectory folders of the given runs (B1 S1 runs live in two outputs)."""
    tmp = tempfile.mkdtemp(prefix="me-b1-traj-")
    for tdir, rows in rows_by_dir:
        for r in rows:
            src = os.path.join(tdir, str(r["run_id"]))
            if os.path.isdir(src) and not os.path.exists(os.path.join(tmp, str(r["run_id"]))):
                os.symlink(os.path.abspath(src), os.path.join(tmp, str(r["run_id"])))
    return tmp


# ------------------------------------------------------------------ cost estimate (before the run)
def estimate(walls, part_tokens, parts_per_run):
    """GPU-h of one kernel (2 x T4 = 1 GPU-h per kernel hour) [Hyp]: point = start-up + prefill of all extraction
    prompts at PREFILL_TPS + OUT_POINT tokens per part at GEN_TPS_POINT + the B1 seed-1 root time; high = start-up +
    per run min(prefill + OUT_HIGH tokens per part at GEN_TPS_HIGH, ME_BUDGET_S) + per run min(2 x B1 time, 930 s);
    upper = start-up + every run at ME_BUDGET_S + 930 s."""
    pre = [t / PREFILL_TPS for t in part_tokens]
    point = SETUP_S + sum(pre) + sum(parts_per_run) * OUT_POINT / GEN_TPS_POINT + sum(walls)
    per_run_pre = []
    i = 0
    for n in parts_per_run:
        per_run_pre.append(sum(pre[i:i + n]))
        i += n
    high = SETUP_S + sum(min(p + n * OUT_HIGH / GEN_TPS_HIGH, ME_BUDGET_S) for p, n in zip(per_run_pre, parts_per_run)) \
        + sum(min(2 * w, ROOT_CAP_S) for w in walls)
    upper = SETUP_S + len(parts_per_run) * (ME_BUDGET_S + ROOT_CAP_S)
    return {"runs": len(parts_per_run), "parts": sum(parts_per_run), "prompt_tokens": sum(part_tokens),
            "b1_root_secs": round(sum(walls), 1), "point_h": round(point / 3600, 2), "high_h": round(high / 3600, 2),
            "upper_h": round(upper / 3600, 2)}


def cost_only(a):
    import time
    from contextlib import contextmanager
    from tokenizers import Tokenizer
    import pyarrow.parquet as pq
    can = load("cg_analysis.py")
    mb_path = os.path.join(HERE, "me_build.py")
    loader = importlib.machinery.SourceFileLoader("me_build", mb_path)
    mb = importlib.util.module_from_spec(importlib.util.spec_from_loader("me_build", loader))
    loader.exec_module(mb)
    ns = {"json": json, "time": time, "contextmanager": contextmanager}
    exec(mb.me_src(), ns)
    tok = Tokenizer.from_file(a.tokenizer)

    def count(t):
        return len(tok.encode(t, add_special_tokens=False).ids)

    def parts(items):
        pt, pr = [], []
        for c, q in items:
            ps = ns["me_chunks"](c, count)
            pr.append(len(ps))
            pt += [count(ns["me_prompt"](c, q, i, len(ps), s, e)) for i, (s, e, _) in enumerate(ps)]
        return pt, pr
    b1, tasks = s1_rows_b1(can)
    ids = [int(t.split("_")[1]) for t in tasks]
    ctx = {}
    for p in sorted(glob.glob(a.shards)):
        for x in pq.read_table(p, columns=["id", "context_window_text", "question", "dataset"], filters=[("id", "in", ids)]).to_pylist():
            ctx[x["id"]] = x
    # the S1 root prompt as the runner builds it: question_instruction(dataset) + question (text never printed)
    hab = mb.load("ha_build", os.path.join(HERE, "ha_build.py"))
    hgb = mb.load("hg_build", os.path.join(HERE, "hg_build.py"))
    with tempfile.TemporaryDirectory() as tmp:
        runner = hgb.load_text(hab.build_text("ha-a"), tmp, "me_cost_runner")
        qi = runner.question_instruction
    s1_items = [(ctx[i]["context_window_text"], f"{qi(ctx[i]['dataset'])}\n\nQuestion: {ctx[i]['question']}")
                for i in ids]
    cb = mb.load("cqd1_build", os.path.join(HERE, "cqd1_build.py"), mb.CQD1_BUILD_SHA)
    rns = {}
    exec(cb.ROOT_FN_SRC, rns)
    data = {x["_id"]: x for x in json.load(open(a.data))}
    cq_tasks = can.cq_task_ids()
    cq_items = [(data[t]["context"], rns["codeqa_root_prompt"](data[t])) for t in cq_tasks]
    pt1, pr1 = parts(s1_items)
    pt2, pr2 = parts(cq_items)
    cr = cq_rows([os.path.join(a.cqd1, "codeqa_d1", "results.jsonl")], "lib", can)
    w1 = [r.get("wall_secs") or 0.0 for r in b1.values()]
    w2 = [r.get("wall_secs") or 0.0 for r in cr.values()]
    return {"assumptions": {"setup_s": SETUP_S, "prefill_tokens_per_s": PREFILL_TPS, "gen_tokens_per_s_point": GEN_TPS_POINT,
                            "gen_tokens_per_s_high": GEN_TPS_HIGH, "out_tokens_point": OUT_POINT, "out_tokens_high": OUT_HIGH,
                            "me_budget_s": ME_BUDGET_S, "root_cap_s": ROOT_CAP_S},
            "parts_per_run_S1": dict(collections.Counter(pr1)), "parts_per_run_CodeQA": sorted(pr2),
            "max_prompt_tokens": max(pt1 + pt2),
            "kernel_S1": estimate(w1, pt1, pr1), "kernel_CodeQA": estimate(w2, pt2, pr2)}


# ------------------------------------------------------------------ full run
def analyse(a):
    rep = reproduce(a.cqd1, a.data)
    if not rep["ok"]:
        raise Fail("reproduction of B1 seed 1 failed; no analysis")
    can = load("cg_analysis.py")
    sc = can.load("cqd1_score.py")
    b1, tasks = s1_rows_b1(can)
    res = lambda d: (glob.glob(os.path.join(d, "*", "results.jsonl")) or [os.path.join(d, "results.jsonl")])[0]
    tdir = lambda d: (glob.glob(os.path.join(d, "*", "trajectories")) or [os.path.join(d, "trajectories")])[0]
    me = s1_rows_me(res(a.me_oolong), can)
    cq_tasks = can.cq_task_ids()
    data = {x["_id"]: x for x in json.load(open(a.data))}
    gold = {t: data[t]["answer"] for t in cq_tasks}
    b1c = cq_rows([os.path.join(a.cqd1, "codeqa_d1", "results.jsonl")], "lib", can)
    mec = cq_rows([res(a.me_codeqa)], "ME", can)
    miss = {"ME_S1": N_S1 - sum(t in me for t in tasks),
            "ME_CodeQA": N_CQ - sum(f"codeqa_{t}_d1_L20000_s{SEED}_ME" in mec for t in cq_tasks)}
    out = {"reproduction": rep, "missing_runs": miss}
    if any(miss.values()):
        out["result"] = "INCOMPLETE"
        return out
    s1 = {"B1": round(s1_official(b1, tasks), 3), "ME": round(s1_official(me, tasks), 3)}
    s1_diff = s1_official(me, tasks) - s1_official(b1, tasks)
    v_b1, v_me = cq_correct(b1c, cq_tasks, gold, sc, ""), cq_correct(mec, cq_tasks, gold, sc, "_ME")
    cq = {"B1": round(100 * sum(v_b1.values()) / N_CQ, 2), "ME": round(100 * sum(v_me.values()) / N_CQ, 2)}
    cq_diff = 100 * (sum(v_me.values()) - sum(v_b1.values())) / N_CQ
    code = {t: f"S{i + 1:02d}" for i, t in enumerate(tasks)}
    d = {code[t]: round((me[t].get("score") or 0.0) - (b1[t].get("score") or 0.0), 6) for t in tasks}
    out["s1_official_mean"] = s1
    out["s1_me_minus_b1"] = {"points": s1_diff, "up": sum(x > 0 for x in d.values()), "down": sum(x < 0 for x in d.values()),
                             "tied": sum(x == 0 for x in d.values())}
    out["s1_fully_correct"] = {"B1": round(s1_fc(b1, tasks), 3), "ME": round(s1_fc(me, tasks), 3)}
    out["codeqa_accuracy"] = cq
    out["codeqa_me_minus_b1"] = {"points": round(cq_diff, 2), "up": sum(v_me[t] > v_b1[t] for t in cq_tasks),
                                 "down": sum(v_me[t] < v_b1[t] for t in cq_tasks)}
    out["decision"] = rule(s1_diff, cq_diff)
    out["per_task_diff_s1"] = d
    tme, tmc = tdir(a.me_oolong), tdir(a.me_codeqa)
    kb_dirs = [os.path.join(HERE, "..", os.path.dirname(p), "trajectories") for p in can.B1_S1_FILES]
    b1_tdir = linked_tdir([(k, list(b1.values())) for k in kb_dirs])
    k1_tdir = os.path.join(a.cqd1, "codeqa_d1", "trajectories")
    status = lambda rows: {"status": dict(collections.Counter(r.get("status") for r in rows)),
                           "ended_by": dict(collections.Counter(r.get("ended_by") for r in rows)),
                           "guard_stops": sum(bool(r.get("guard_stop")) for r in rows)}
    out["runs"] = {"ME_S1": status(list(me.values())), "ME_CodeQA": status(list(mec.values()))}
    out["evidence_use"] = {"ME_S1": evidence_use(list(me.values()), tme), "ME_CodeQA": evidence_use(list(mec.values()), tmc)}
    out["extraction"] = {"ME_S1": extraction_cost(list(me.values())), "ME_CodeQA": extraction_cost(list(mec.values()))}
    out["cost"] = {"B1_S1": whole_cost(list(b1.values()), b1_tdir, can), "ME_S1": whole_cost(list(me.values()), tme, can),
                   "B1_CodeQA": whole_cost(list(b1c.values()), k1_tdir, can), "ME_CodeQA": whole_cost(list(mec.values()), tmc, can)}
    rows_b1 = {(t, SEED): r for t, r in b1.items()}
    rows_me = {(t, SEED): r for t, r in me.items()}
    d_b1, _ = can.diag_s1(rows_b1, b1_tdir, a.shards)
    d_me, _ = can.diag_s1(rows_me, tme, a.shards)
    out["diagnosis"] = {"B1_S1": d_b1, "ME_S1": d_me,
                        "B1_CodeQA": can.diag_cq(b1c, k1_tdir, a.data, "", cq_tasks),
                        "ME_CodeQA": can.diag_cq(mec, tmc, a.data, "_ME", cq_tasks)}
    out["result"] = out["decision"]["decision"]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", default=None)
    ap.add_argument("--data", default=None)
    ap.add_argument("--cqd1", default=None, help="the CodeQA d1 kernel k1 output (seeds 1-2)")
    ap.add_argument("--me-oolong", default=None)
    ap.add_argument("--me-codeqa", default=None)
    ap.add_argument("--tokenizer", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--reproduce-only", action="store_true")
    ap.add_argument("--cost-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.reproduce_only:
            r = reproduce(a.cqd1, a.data)
            print(json.dumps(r, indent=1))
            return 0 if r["ok"] else 2
        if a.cost_only:
            print(json.dumps(cost_only(a), indent=1))
            return 0
        if not RUN:
            print("NOT APPROVED: RUN is False; nothing is read or computed", file=sys.stderr)
            return 3
        if not a.out or os.path.exists(a.out):
            raise Fail("--out missing or exists")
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
