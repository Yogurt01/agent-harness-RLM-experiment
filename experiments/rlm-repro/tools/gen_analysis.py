"""Generalization G (registered 2026-12-10; docs/gap1-go-stop-rules.md, "Generalization G: HA against d1 on agnews, yahoo
and spam (16K)"): label codes after session 1 and the analysis after session 2. Written and registered BEFORE any run.
Offline, no network (every new connection is refused and counted). Prints and writes aggregates only: no context line,
question, label name, gold answer, plan, prompt or reply; gold codes g0-g9, "u" = no label.

Subcommand "codes" (after session 1): reads the labelling replies (OUT/labelcheck/replies.jsonl of bnnguynhu/rlm-gen-
labelling), parses them with the REGISTERED parser (sf_analysis.parse_r1 + strategy_analysis.parse_label, whole-word
match; not parser 2) and writes --out (kernel_labelcheck/gen_codes.json, git-ignored: model labels of dataset lines)
= {"W0".."W3": {window sha256: one code per data line}}, plus the labelling gate: at most 5% of the 512 requests with
an error, no reply or finish_reason "length" (else GATE FAIL: no runner is built, no analysis is read).
Subcommand "analyse" (after session 2): --codes, the session-2 output folder (gen_ha, gen_d1_s1, gen_d1_s2), --shards,
the session-1 output folder (for cost), --out (refuses to overwrite).
  Infrastructure: every HA row (not skipped) must have status "ok" and ha_label_ok 1; else INVALID (no test read).
    Unreadable plans, labels outside the set and operation "other" answer nothing and count as wrong.
  HA per run: the stored plan (operation, label codes, users) executed by the built runner's ha_execute on each of the 4
    label sets W0-W3 (self-check: on W0 it gives the runner's stored score in every run).
  Per task: HA_t = share fully correct over 4 planner seeds x 4 label sets; d1_t = share over d1 seeds 1-2 (any status
    except skipped; a failed run counts as wrong); d_t = HA_t - d1_t.
  Data rule: a comparison task enters iff it has its 4 HA rows and both d1 seeds; if seed 2 is missing for some task but
    every one of the 79 tasks has seed 1, d1_t uses seed 1 for EVERY task; if more than 8 of the 79 tasks are then
    still incomplete, or a dataset has no complete primary task -> INCOMPLETE (no decision).
  Task sets (amended 2026-12-10, before any run; tools/gen_units.json): PRIMARY = the comparison tasks whose scope is all
    lines or users (agnews 19, yahoo 44, spam 6 = 69), because HA's plan has no date scope; SECONDARY (intention to
    treat, reported in full, no decision) = all 79 comparison tasks; the 10 date-scoped tasks (spam) are also described
    alone.
  PRIMARY statistic T = (1/3) x sum over agnews, yahoo, spam of the mean d_t of the dataset's primary tasks.
  Test: exact sign-flip, two-sided, signs flipped per task (weights 1/(3 n_dataset)); exact distribution by integer
    convolution; p = P(|T*| >= |T|). alpha = 0.05.
  GO iff (i) p < 0.05, (ii) T > 0, (iii) mean d_t >= 0 in at least 2 of the 3 datasets; otherwise STOP.
  Descriptive (no decision): per dataset (mean d, exact sign-flip p, tasks up / down / tied); per line set and component
    (mean d); T per label set W0-W3; HA count_one (fully correct share, mean score); plan status; label accuracy against
    gold per set, share "u", confusion per gold code; E3-type structure over the 4 sets (lines by w = sets wrong: 0, 1,
    2-3, 4; share of wrong labels on lines with w = 4 and its Binomial(4, p) reference p^3; consistency of the wrong
    code); cost as D1 (labelling requests, completion tokens and seconds per window; planner tokens and seconds per run;
    d1 seconds per run; (i) not shared, (ii) shared per window; break-even questions per window against the mean and the
    median d1 run); sensitivity (T, p and the GO conditions on the primary set) without the 9 yahoo comparison tasks
    of the window replication (d1 results seen). Per dataset, per label set and the sensitivity use the primary set;
    line sets use every complete comparison task, flagged primary or not. The secondary (79 tasks) and the date-scoped
    tasks alone (HA and d1 fully correct, mean d, up / down / tied) are reported in full.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/gen_analysis.py codes --replies <S1>/labelcheck/replies.jsonl \\
      --kinput kernel_labelcheck/gl_kinput.json --spec kernel_labelcheck/gl_spec.json --out kernel_labelcheck/gen_codes.json
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/gen_analysis.py analyse --codes kernel_labelcheck/gen_codes.json \\
      --s2 <S2 output folder> --s1 <S1 output folder> --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/gen_analysis.txt
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, math, os, statistics, sys, tempfile
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
DATASETS = ("agnews", "yahoo", "spam")
WAYS = ("W0", "W1", "W2", "W3")
HA_SEEDS = (1, 2, 3, 4)
D1_SEEDS = (1, 2)
ALPHA = 0.05
GATE_MAX = 0.05
MAX_INCOMPLETE = 8


class Fail(Exception):
    pass


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: tools/test_gen.py)
def signflip_p(values):
    """values: [(weight, d)] as Fractions; T = sum w d; exact two-sided p = P(|sum w s d| >= |T|) over all sign vectors."""
    terms = [w * d for w, d in values]
    nz = [abs(x) for x in terms if x != 0]
    if not nz:
        return 1.0
    den = math.lcm(*[x.denominator for x in nz])
    a = [int(x * den) for x in nz]
    t0 = abs(int(sum(terms) * den))
    if t0 == 0:
        return 1.0
    m, S = len(a), sum(a)
    B = m + 2
    P = 1
    for x in a:
        P += P << (x * B)
    mod = (1 << B) - 1
    lo_u = -(-(S + t0) // 2)  # U >= ceil((S + t0) / 2)
    hi_l = (S - t0) // 2  # U <= floor((S - t0) / 2)
    upper = (P >> (lo_u * B)) % mod if lo_u <= S else 0
    lower = (P & ((1 << ((hi_l + 1) * B)) - 1)) % mod if hi_l >= 0 else 0
    return min(1.0, (upper + lower) / 2 ** m)


def statistic(d, groups):
    """d {task: Fraction}; groups {dataset: [tasks]} -> (T, [(weight, d)])."""
    vals, T = [], Fraction(0)
    k = len(groups)
    for ds, ts in groups.items():
        w = Fraction(1, k * len(ts))
        for t in ts:
            vals.append((w, d[t]))
            T += w * d[t]
    return T, vals


def decide(T, p, ds_means):
    up = sum(m >= 0 for m in ds_means.values())
    go = p < ALPHA and T > 0 and up >= 2
    return ("GO" if go else "STOP"), {"p_lt_alpha": p < ALPHA, "T_gt_0": T > 0, "datasets_ge_0": up}


def w_levels(wrong):
    """wrong: [w per line] (w = sets wrong of 4) -> counts at 0, 1, 2-3, 4."""
    c = Counter("0" if w == 0 else "1" if w == 1 else "2-3" if w <= 3 else "4" for w in wrong)
    return {k: c.get(k, 0) for k in ("0", "1", "2-3", "4")}


def fc_share(scores):
    return Fraction(sum(s == 1.0 for s in scores), len(scores))


# ---------------------------------------------------------------- subcommand codes
def parse_codes(replies_lines, spec, kin, rec, sfa, st):
    """(codes {way: {window sha: codes}}, gate counts) from the reply rows (registered parser)."""
    gp = load("gen_prepare", os.path.join(HERE, "gen_prepare.py"))
    req = {x["key"]: x for x in spec["requests"]}
    rows = [json.loads(l) for l in replies_lines]
    if any(r["key"] not in req for r in rows) or len({r["key"] for r in rows}) != len(rows):
        raise Fail("reply rows with a key outside the request list, or twice")
    got = {r["key"]: r for r in rows}
    bad = sum(1 for k in req if k not in got or got[k].get("error") is not None or got[k].get("reply") is None
              or got[k].get("finish_reason") == "length")
    lab = {W: {} for W in WAYS}
    for k, x in req.items():
        ds, W = x["arm"].rsplit("_", 1)
        r = got.get(k)
        n = len(x["units"])
        # deviation 2026-12-10 (registration "Amendment"): the label list is lower-cased as the parser lower-cases the reply
        labs = sfa.parse_r1(r["reply"], n, [l.lower() for l in kin["labels"][ds]], st.parse_label) \
            if r is not None and r.get("error") is None and r.get("reply") is not None else [None] * n
        for u, l in zip(x["units"], labs):
            lab[W][u] = l
    codes = {W: {} for W in WAYS}
    for s, v in rec["windows"].items():
        for W in WAYS:
            codes[W][s] = gp.line_codes(v["line_units"], lab[W], kin["labels"][v["dataset"]])
    gate = {"requests": len(req), "bad": bad, "bad_share": round(bad / len(req), 4), "pass": bad <= GATE_MAX * len(req),
            "unknown_lines": {W: sum(c.count("u") for c in codes[W].values()) for W in WAYS}}
    return codes, gate


def cmd_codes(a):
    rec = json.load(open(os.path.join(HERE, "gen_units.json")))
    kb, sb = open(a.kinput, "rb").read(), open(a.spec, "rb").read()
    if sha(kb) != rec["kinput_sha256"] or sha(sb) != rec["spec_sha256"]:
        raise Fail("kernel input or request list differs from tools/gen_units.json")
    sfa = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    codes, gate = parse_codes(open(a.replies).read().splitlines(), json.loads(sb), json.loads(kb), rec, sfa, st)
    with open(a.out, "w") as f:
        json.dump({**codes, "gate": gate}, f, sort_keys=True)
    print(f"labelling gate: {json.dumps(gate)}" + ("" if gate["pass"] else "  GATE FAIL: no runner build, no analysis"))
    return 0 if gate["pass"] else 3


# ---------------------------------------------------------------- subcommand analyse
def read_rows(path):
    out = []
    for p in sorted(glob.glob(os.path.join(path, "results.jsonl"))):
        out += [json.loads(l) for l in open(p) if l.strip()]
    return out


def cmd_analyse(a):
    p2k = load("parser2_k131", os.path.join(HERE, "parser2_k131.py"))
    p2k.block_network()
    gb = load("gen_build", os.path.join(HERE, "gen_build.py"))
    gp = load("gen_prepare", os.path.join(HERE, "gen_prepare.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    dep = load("dep_unread_descr", os.path.join(HERE, "dep_unread_descr.py"))
    rec = json.load(open(os.path.join(HERE, "gen_units.json")))
    cj = json.load(open(a.codes))
    if not cj["gate"]["pass"]:
        raise Fail("labelling gate failed: no analysis")
    codes = {W: cj[W] for W in WAYS}
    try:
        text = gb.build_runner(a.shards, codes["W0"])
    except gb.Fail as e:
        raise Fail(f"runner build: {e}")
    hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
    with tempfile.TemporaryDirectory() as tmp:
        R = hgb.load_text(text, tmp, "gen_runner")
    local = ",".join(sorted(glob.glob(a.shards)))
    comp = rec["comparison_order"]
    c1 = rec["count_one_order"]
    tasks = {t["task_id"]: t for t in R.load_oolong_tasks(local, comp + c1)}
    ds_of = {f"oolong_{i}": ds for ds in DATASETS for k in ("comparison", "count_one") for i in rec["tasks"][ds][k]}
    out = {"note": "Generalization G (16K): aggregates only; codes g0-g9, u.", "labelling_gate": cj["gate"]}
    # infrastructure
    ha_rows = [r for r in read_rows(os.path.join(a.s2, "gen_ha")) if r.get("arm") == "HA"]
    d1_rows = read_rows(os.path.join(a.s2, "gen_d1_s1")) + read_rows(os.path.join(a.s2, "gen_d1_s2"))
    d1_rows = [r for r in d1_rows if r.get("arm") != "HA" and str(r.get("depth")) == "1"]
    live = [r for r in ha_rows if r.get("status") != "skipped_budget"]
    infra = {"ha_rows": len(ha_rows), "ha_live": len(live), "ha_status_not_ok": sum(r.get("status") != "ok" for r in live),
             "ha_label_not_ok": sum(r.get("ha_label_ok") != 1 for r in live),
             "plan_status": dict(Counter(r.get("plan_status") for r in live)), "d1_rows": len(d1_rows),
             "d1_skipped": sum(r.get("status") == "skipped_budget" for r in d1_rows),
             "d1_status": dict(Counter(r.get("status") for r in d1_rows))}
    out["infrastructure"] = infra
    if infra["ha_status_not_ok"] or infra["ha_label_not_ok"]:
        out["result"] = "INVALID: an HA run without a planner reply or a labelled window (no test read)"
        return out
    # HA executed on the 4 sets
    ha = {}
    selfcheck = 0
    for r in live:
        t = tasks[r["task_id"]]
        labels = R.ha_window_labels(t["prompt"])
        canon = sorted(l.lower() for l in labels)
        sc = {}
        for W in WAYS:
            if r.get("plan_status") != "ok":
                sc[W] = 0.0
                continue
            plan = {"operation": r["plan_operation"], "labels": [canon[c] for c in r["plan_label_codes"]],
                    "users": r["plan_users"]}
            ans, _ = R.ha_execute(t["prompt"], plan, codes[W])
            sc[W] = R.oolong_synth_score(t["datapoint"], "" if ans is None else f"Answer: {ans}")
        selfcheck += sc["W0"] != r["score"]
        ha[(r["task_id"], int(r["seed"]))] = sc
    if selfcheck:
        raise Fail(f"self-check: W0 execution differs from the runner's stored score in {selfcheck} runs")
    d1 = {(r["task_id"], int(r["seed"])): r for r in d1_rows if r.get("status") != "skipped_budget"}
    cmp_ids = [f"oolong_{i}" for i in comp]
    seeds = D1_SEEDS
    if any((t, 2) not in d1 for t in cmp_ids) and all((t, 1) in d1 for t in cmp_ids):
        seeds = (1,)
    complete = [t for t in cmp_ids if all((t, s) in ha for s in HA_SEEDS) and all((t, s) in d1 for s in seeds)]
    excl = [t for t in cmp_ids if t not in complete]
    out["data"] = {"d1_seeds_used": list(seeds), "comparison_complete": len(complete), "excluded": len(excl),
                   "excluded_by_dataset": dict(Counter(ds_of[t] for t in excl))}
    if len(excl) > MAX_INCOMPLETE:
        out["result"] = "INCOMPLETE: more than 8 comparison tasks without complete data (no decision)"
        return out
    HA_t = {t: fc_share([ha[(t, s)][W] for s in HA_SEEDS for W in WAYS]) for t in complete}
    D1_t = {t: fc_share([d1[(t, s)]["score"] for s in seeds]) for t in complete}
    d = {t: HA_t[t] - D1_t[t] for t in complete}
    prim_ids = {f"oolong_{i}" for ds in DATASETS for i in rec["primary_comparison"][ds]}
    date_ids = {f"oolong_{i}" for ds in DATASETS for i in rec["date_scoped_comparison"][ds]}
    if prim_ids | date_ids != set(cmp_ids) or prim_ids & date_ids:
        raise Fail("the primary and date-scoped sets do not split the 79 comparison tasks")
    groups_itt = {ds: [t for t in complete if ds_of[t] == ds] for ds in DATASETS}
    groups = {ds: [t for t in ts if t in prim_ids] for ds, ts in groups_itt.items()}
    out["data"]["primary_complete"] = {ds: len(ts) for ds, ts in groups.items()}
    if not all(groups.values()):
        out["result"] = "INCOMPLETE: a dataset without a complete primary task (no decision)"
        return out

    def test(dd, gg):
        T, vals = statistic(dd, gg)
        p = signflip_p(vals)
        means = {ds: sum(dd[t] for t in ts) / len(ts) for ds, ts in gg.items()}
        res, cond = decide(T, p, means)
        return {"T_points": round(100 * float(T), 2), "p_exact": round(p, 6), "dataset_mean_d_points":
                {k: round(100 * float(v), 2) for k, v in means.items()}, "conditions": cond, "result": res}

    prim = test(d, groups)
    out["primary"] = {**prim, "HA_fc_pct": {ds: round(100 * float(sum(HA_t[t] for t in ts) / len(ts)), 2) for ds, ts in groups.items()},
                      "d1_fc_pct": {ds: round(100 * float(sum(D1_t[t] for t in ts) / len(ts)), 2) for ds, ts in groups.items()}}
    out["result"] = prim["result"]
    itt = test(d, groups_itt)
    out["secondary_intention_to_treat"] = {**itt, "note": "all 79 comparison tasks; reported in full; does not change the "
                                           "decision", "tasks": {ds: len(ts) for ds, ts in groups_itt.items()},
                                           "HA_fc_pct": {ds: round(100 * float(sum(HA_t[t] for t in ts) / len(ts)), 2)
                                                         for ds, ts in groups_itt.items()},
                                           "d1_fc_pct": {ds: round(100 * float(sum(D1_t[t] for t in ts) / len(ts)), 2)
                                                         for ds, ts in groups_itt.items()}}
    dt = [t for t in complete if t in date_ids]
    out["date_scoped_descriptive"] = {"tasks": len(dt), "by_dataset": dict(Counter(ds_of[t] for t in dt)),
                                      "HA_fc_pct": round(100 * float(sum(HA_t[t] for t in dt) / len(dt)), 2) if dt else None,
                                      "d1_fc_pct": round(100 * float(sum(D1_t[t] for t in dt) / len(dt)), 2) if dt else None,
                                      "mean_d_points": round(100 * float(sum(d[t] for t in dt) / len(dt)), 2) if dt else None,
                                      "up": sum(d[t] > 0 for t in dt), "down": sum(d[t] < 0 for t in dt),
                                      "tied": sum(d[t] == 0 for t in dt)}
    # descriptive
    desc = {}
    desc["per_dataset"] = {ds: {"tasks": len(ts), "mean_d_points": round(100 * float(sum(d[t] for t in ts) / len(ts)), 2),
                                "p_exact": round(signflip_p([(Fraction(1, len(ts)), d[t]) for t in ts]), 6),
                                "up": sum(d[t] > 0 for t in ts), "down": sum(d[t] < 0 for t in ts),
                                "tied": sum(d[t] == 0 for t in ts)} for ds, ts in groups.items()}
    per_way = {}
    for W in WAYS:
        dw = {t: fc_share([ha[(t, s)][W] for s in HA_SEEDS]) - D1_t[t] for t in complete}
        per_way[W] = test(dw, groups)["T_points"]
    desc["T_per_label_set_points"] = per_way
    scopes = {}
    # line sets from the gold scope rule (labelled windows read once)
    import pyarrow.parquet as pq
    lw = {}
    for p in sorted(glob.glob(a.shards)):
        for x in pq.read_table(p, columns=["id", "dataset", "context_len", "context_window_id", "context_window_text",
                                            "context_window_text_with_labels", "question", "task", "answer_type"],
                               filters=[("id", "in", comp + c1)]).to_pylist():
            lw[f"oolong_{x['id']}"] = x
    low = {ds: sorted(l.lower() for l in R.ha_window_labels(tasks[next(t for t in complete if ds_of[t] == ds)]["prompt"]))
           for ds in DATASETS if groups_itt[ds]}
    date_scoped = set()
    for t in complete:
        x = lw[t]
        ru = sra.scope_rule(x["question"], x["task"], x["answer_type"], low[ds_of[t]])
        if ru["scope"][0] in ("month", "range"):
            date_scoped.add(t)
            if t not in date_ids:
                raise Fail("a task scoped by date outside the recorded date-scoped set")
        pl = sra.parse_lines(x["context_window_text_with_labels"], True)
        scopes[t] = (x["context_window_id"], frozenset(i for i, (dd_, u, q_, lb) in enumerate(pl) if sra.in_scope(ru, dd_, u)))
    cl, co = dep.clusters(scopes)
    desc["line_sets_note"] = "all complete comparison tasks (primary and date-scoped)"
    desc["per_line_set"] = sorted([{"primary": c[0] in prim_ids, "dataset": ds_of[c[0]], "tasks": len(c), "lines": len(scopes[c[0]][1]),
                                    "mean_d_points": round(100 * float(sum(d[t] for t in c) / len(c)), 2)} for c in cl],
                                  key=lambda z: (z["dataset"], -z["tasks"]))
    desc["per_component"] = sorted([{"dataset": ds_of[c[0]], "tasks": len(c),
                                     "mean_d_points": round(100 * float(sum(d[t] for t in c) / len(c)), 2)} for c in co],
                                   key=lambda z: (z["dataset"], -z["tasks"]))
    c1_ids = [f"oolong_{i}" for i in c1]
    c1_ok = [t for t in c1_ids if all((t, s) in ha for s in HA_SEEDS)]
    desc["count_one_HA"] = {"tasks": len(c1_ok), "fc_pct": round(100 * statistics.mean(
        float(fc_share([ha[(t, s)][W] for s in HA_SEEDS for W in WAYS])) for t in c1_ok), 2) if c1_ok else None,
        "mean_score": round(statistics.mean(ha[(t, s)][W] for t in c1_ok for s in HA_SEEDS for W in WAYS), 4) if c1_ok else None}
    # labels
    gold = {}
    for t, x in lw.items():
        s_ = sha(x["context_window_text"])
        if s_ in gold:
            continue
        canon = sorted(l.lower() for l in R.ha_window_labels(x["context_window_text"]))
        gold[s_] = [str(canon.index(lb.lower())) for _, _, _, lb in sra.parse_lines(x["context_window_text_with_labels"], True)]
    if set(gold) != set(codes["W0"]):
        raise Fail("windows of the codes differ from the task windows")
    acc, unk, conf, wl = {}, {}, Counter(), []
    for W in WAYS:
        n = sum(len(v) for v in gold.values())
        acc[W] = round(100 * sum(c == g for s_, gs in gold.items() for c, g in zip(codes[W][s_], gs)) / n, 2)
        unk[W] = round(100 * sum(c == "u" for s_ in gold for c in codes[W][s_]) / n, 2)
    E3 = {}
    for ds in DATASETS:
        ws = [s_ for s_, v in rec["windows"].items() if v["dataset"] == ds]
        wrong, cons, nwrong, n = [], [], 0, 0
        for s_ in ws:
            for i, g in enumerate(gold[s_]):
                labs = [codes[W][s_][i] for W in WAYS]
                w = sum(c != g for c in labs)
                wrong.append(w)
                nwrong += w
                n += 4
                for c in labs:
                    conf[(ds, "g" + g, "u" if c == "u" else "g" + c)] += 1
                if w >= 2:
                    wc = Counter(c for c in labs if c != g)
                    cons.append(wc.most_common(1)[0][1] / w)
        p_err = nwrong / n
        E3[ds] = {"lines": len(wrong), "w_levels": w_levels(wrong), "error_pct": round(100 * p_err, 2),
                  "wrong_from_w4_pct": round(100 * 4 * sum(w == 4 for w in wrong) / nwrong, 2) if nwrong else None,
                  "binomial_reference_pct": round(100 * p_err ** 3, 2),
                  "wrong_code_consistency_w_ge_2": round(statistics.mean(cons), 4) if cons else None}
    desc["labels"] = {"accuracy_pct": acc, "unknown_pct": unk, "systematic_E3": E3,
                      "confusion": {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in sorted(conf.items())}}
    # cost
    tm = json.load(open(os.path.join(a.s1, "timings.json")))
    stages = tm if isinstance(tm, list) else tm.get("stages", [])
    secs = {s_.get("stage"): s_.get("secs") for s_ in stages if isinstance(s_, dict)}
    reps = [json.loads(l) for l in open(os.path.join(a.s1, "labelcheck", "replies.jsonl"))]
    spec_req = {}
    for x in json.loads(open(os.path.join(HERE, "..", "kernel_labelcheck", "gl_spec.json"), "rb").read())["requests"]:
        spec_req[x["key"]] = x
    unit_win = {}
    for s_, v in rec["windows"].items():
        for u in v["line_units"]:
            unit_win.setdefault(u, s_)
    per_win = {s_: {"requests": 0, "completion_tokens": 0} for s_ in rec["windows"]}
    for r in reps:
        x = spec_req[r["key"]]
        if x["arm"].endswith("_W0"):
            share = Counter(unit_win[u] for u in x["units"])
            for s_, k in share.items():
                per_win[s_]["requests"] += k / len(x["units"])
                per_win[s_]["completion_tokens"] += (r.get("completion_tokens") or 0) * k / len(x["units"])
    arm_secs = {arm: next((v for k, v in secs.items() if k and k.lower().startswith(arm.lower() + "_requests")), None)
                for arm in [f"{ds}_W0" for ds in DATASETS]}
    arm_req = Counter(spec_req[k]["arm"] for k in spec_req)
    for s_, v in per_win.items():
        ds = rec["windows"][s_]["dataset"]
        sec = arm_secs[f"{ds}_W0"]
        v["seconds"] = round(sec * v["requests"] / arm_req[f"{ds}_W0"], 1) if sec else None
        v["requests"] = round(v["requests"], 2)
        v["completion_tokens"] = round(v["completion_tokens"])
    d1_secs = [r.get("wall_secs") for r in d1_rows if r.get("wall_secs") is not None and r.get("status") != "skipped_budget"]
    pl_secs = [r.get("wall_secs") for r in live if r.get("wall_secs") is not None]
    pl_tok = [(r.get("planner_prompt_tokens") or 0) + (r.get("planner_completion_tokens") or 0) for r in live]
    q_per_win = Counter(sha(tasks[r["task_id"]]["prompt"]) for r in live if int(r["seed"]) == 1)
    cost = {"labelling_per_window": {f"{rec['windows'][s_]['dataset']}#{i}": v for i, (s_, v) in enumerate(sorted(per_win.items()))},
            "planner_secs_mean": round(statistics.mean(pl_secs), 2) if pl_secs else None,
            "planner_tokens_mean": round(statistics.mean(pl_tok), 1) if pl_tok else None,
            "d1_secs_mean": round(statistics.mean(d1_secs), 1) if d1_secs else None,
            "d1_secs_median": round(statistics.median(d1_secs), 1) if d1_secs else None}
    if d1_secs and pl_secs:
        be = {}
        for s_, v in sorted(per_win.items()):
            name = f"{rec['windows'][s_]['dataset']}#{sorted(per_win).index(s_)}"
            if v["seconds"] is None:
                continue
            ns = v["seconds"] + cost["planner_secs_mean"]
            sh = v["seconds"] / max(1, q_per_win[s_]) + cost["planner_secs_mean"]
            be[name] = {"not_shared_secs_per_question": round(ns, 1), "shared_secs_per_question": round(sh, 1),
                        "questions_in_window": q_per_win[s_],
                        "break_even_questions_vs_mean": None if cost["d1_secs_mean"] <= cost["planner_secs_mean"] else
                        math.ceil(v["seconds"] / (cost["d1_secs_mean"] - cost["planner_secs_mean"])),
                        "break_even_questions_vs_median": None if cost["d1_secs_median"] <= cost["planner_secs_mean"] else
                        math.ceil(v["seconds"] / (cost["d1_secs_median"] - cost["planner_secs_mean"]))}
        cost["per_window"] = be
    desc["cost"] = cost
    seen = {f"oolong_{i}" for i in rec["wrep_yahoo_in_comparison"]}
    g2 = {ds: [t for t in ts if t not in seen] for ds, ts in groups.items()}
    desc["sensitivity_without_seen_yahoo"] = {"dropped": len([t for t in complete if t in seen]),
                                              **test({t: d[t] for ds in g2 for t in g2[ds]}, g2)}
    out["descriptive"] = desc
    if p2k.CALLS["n"]:
        raise Fail("a network call was attempted")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("codes")
    c.add_argument("--replies", required=True)
    c.add_argument("--kinput", required=True)
    c.add_argument("--spec", required=True)
    c.add_argument("--out", required=True)
    n = sub.add_parser("analyse")
    n.add_argument("--codes", required=True)
    n.add_argument("--s2", required=True)
    n.add_argument("--s1", required=True)
    n.add_argument("--shards", required=True)
    n.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (refusing to overwrite)", file=sys.stderr)
        return 2
    try:
        if a.cmd == "codes":
            return cmd_codes(a)
        res = cmd_analyse(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"RESULT {res['result']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
