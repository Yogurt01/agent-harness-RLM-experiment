"""Tests of the main and NEU modes of tools/mi_analysis.py on synthetic raw folders (no real run, no dataset text).
Checks: GO; STOP (no effect; CodeQA harm; S-NIAH harm; budget ratio > 1.10; effect removed by the ceiling b*);
INVALID (determinism 12 of 14; duplicate run id in a continuation folder; stored comparator not reproduced;
condition 1; live / offline ratio); INCOMPLETE; continuation folders merged; NEU descriptive; coverage plumbing;
refusal with MAIN_RUN = False.
The registered run lists come from the rebuilt runners (tools/mi_build.py build + check_module; sha256 not checked here,
because the main and NEU sha256 values are registered in a later commit).
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_mi_main.py
"""
import json, os, shutil, sys, tempfile
import importlib.machinery, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
TOK = os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "qwen3-tokenizer", "tokenizer.json")


def mod(name):
    l = importlib.machinery.SourceFileLoader(name[:-3], os.path.join(HERE, name))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name[:-3], l))
    l.exec_module(m)
    return m


ma = mod("mi_analysis.py")
bud = ma.load("mi_budget.py")
CNT = bud.Count(TOK)
mb = ma.load("mi_build.py")
hgb = mb.cb.load("hg_build", os.path.join(HERE, "hg_build.py"))
WANT = {}
for k in ma.MAIN["s1"] + ma.MAIN["cq"] + ma.MAIN["sn"] + ma.NEU_KERNELS:
    t = mb.build(k)
    with tempfile.TemporaryDirectory() as tmp:
        WANT[k] = (mb.check_module(hgb.load_text(t, tmp, f"t_{k.replace('-', '_')}"), k), __import__("hashlib").sha256(t.encode()).hexdigest())
ma.registered = lambda k: WANT[k]
ma.MAIN_RUN = True
PLAN = "- piece one: known\n- piece two: missing\n```repl\nx = 1\n```"
CQ_IDS = [t["id"] for t in json.load(open(os.path.join(HERE, "cqd1_tasks.json")))["tasks"]]
SN_IDS = ma.sniah_ids()
S1_TASKS = sorted({i.split("_d1_")[0] for i in WANT["mi-s1-a"][0]})


CTX = {}  # synthetic contexts for the coverage check (V1); 30 lines per task


def ctx_of(tid):
    return "\n".join(f"line {j} of task {tid} with some words" for j in range(30))


def traj(reply, user="u", tid=None):
    """One turn (no output shown); with tid (coverage check): turn 1 shows lines 0-14 of the task's context, turn 2 answers."""
    p = [{"role": "system", "content": "s"}, {"role": "user", "content": user}]
    if tid is None:
        return [{"type": "metadata"}, {"type": "iteration", "iteration": 1, "prompt": p, "response": reply, "code_blocks": [],
                                       "final_answer": None}]
    show = "\n".join(ctx_of(tid).split("\n")[:15])
    return [{"type": "metadata"},
            {"type": "iteration", "iteration": 1, "prompt": p, "response": reply,
             "code_blocks": [{"code": "print(context[:500])", "result": {"stdout": show}}], "final_answer": None},
            {"type": "iteration", "iteration": 2, "prompt": p, "response": "done", "code_blocks": [], "final_answer": "x"}]


def offline(reply, user, tid=None):
    t = tempfile.mkdtemp()
    os.makedirs(os.path.join(t, "x"))
    with open(os.path.join(t, "x", "t.jsonl"), "w") as f:
        for x in traj(reply, user, tid):
            f.write(json.dumps(x) + "\n")
    n = bud.run_budget(CNT, {"run_id": "x", "ended_by": "answer"}, t)["total"]
    shutil.rmtree(t)
    return n


def write(raw, folder, rows, cov=False):
    """rows: list of (row, reply or None (no trajectory), user text)."""
    d = os.path.join(raw, folder, "out")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "results.jsonl"), "a") as f:
        for r, _, _ in rows:
            f.write(json.dumps(r) + "\n")
    for r, reply, user in rows:
        if reply is None:
            continue
        td = os.path.join(d, "trajectories", r["run_id"])
        os.makedirs(td, exist_ok=True)
        with open(os.path.join(td, "t.jsonl"), "w") as f:
            for x in traj(reply, user, r["task_id"] if cov else None):
                f.write(json.dumps(x) + "\n")
    if folder.startswith("mi/"):
        json.dump({"sha256_matches": True}, open(os.path.join(d, "data_versions.json"), "w"))


def parse(rid):
    tid, rest = rid.split("_d1_L20000_s")
    seed, arm = rest.split("_", 1)
    return tid, int(seed), arm


def stored_resp(rid):
    return "The correct answer is (A)" if rid.startswith("codeqa_") else ("value 1234" if rid.startswith("sniah_") else "same")


class S:
    """A scenario: per-arm score functions and budget sizes; GO by default."""
    def __init__(self, **kw):
        self.b1_s1 = kw.get("b1_s1", lambda t, s: 0.5)
        self.mi_s1 = kw.get("mi_s1", lambda t, s: 1.0)
        self.neu_s1 = kw.get("neu_s1", lambda t, s: 0.5)
        self.mi_cq_ok = kw.get("mi_cq_ok", lambda t, s: True)
        self.mi_sn_ok = kw.get("mi_sn_ok", lambda t: True)
        self.mi_user = kw.get("mi_user", "u")
        self.mi_live = kw.get("mi_live", lambda rid, n: n)          # live total from the offline count
        self.mi_traj = kw.get("mi_traj", lambda rid: True)          # trajectory written?
        self.det_resp = kw.get("det_resp", stored_resp)
        self.dup = kw.get("dup", False)
        self.drop = kw.get("drop", None)
        self.no_insert = kw.get("no_insert", None)
        self.cov = kw.get("cov", False)


def build(sc):
    raw = tempfile.mkdtemp()
    cq_resp = lambda ok: "The correct answer is (A)" if ok else "The correct answer is (B)"
    # stored comparators (B1R rows; no usage_live)
    s1 = [({"run_id": f"{t}_d1_L20000_s{s}_B1R", "task_id": t, "seed": s, "arm": "B1R", "depth": 1, "status": "ok",
            "score": sc.b1_s1(t, s), "wall_secs": 10.0, "response": "same", "ended_by": "answer"}, PLAN, "u")
          for t in S1_TASKS for s in ma.SEEDS]
    write(raw, "b1r-s12", [x for x in s1 if x[0]["seed"] in (1, 2)], sc.cov)
    write(raw, "b1r-s34", [x for x in s1 if x[0]["seed"] in (3, 4)], sc.cov)
    cq = [({"run_id": f"codeqa_{i}_d1_L20000_s{s}_B1R", "task_id": f"codeqa_{i}", "seed": s, "arm": "B1R", "depth": 1,
            "status": "ok", "wall_secs": 10.0, "response": cq_resp(True), "ended_by": "answer"}, PLAN, "u")
          for i in CQ_IDS for s in ma.SEEDS]
    write(raw, "so/so-cq-a", [x for x in cq if x[0]["seed"] in (1, 2)], sc.cov)
    write(raw, "so/so-cq-b", [x for x in cq if x[0]["seed"] in (3, 4)], sc.cov)
    os.makedirs(os.path.join(raw, "so", "so-cq-a2"), exist_ok=True)
    sn = [({"run_id": f"{t}_d1_L20000_s1_B1R", "task_id": t, "seed": 1, "arm": "B1R", "depth": 1, "status": "ok",
            "wall_secs": 10.0, "response": "value 1234", "ended_by": "answer"}, PLAN, "u")
          for t in SN_IDS]
    write(raw, "so/so-sniah", sn, sc.cov)
    for b, ks in list(ma.MAIN.items()) + [("neu", ma.NEU_KERNELS)]:
        for k in ks:
            rows = []
            for rid in WANT[k][0]:
                if sc.drop == rid:
                    continue
                tid, seed, arm = parse(rid)
                r = {"run_id": rid, "task_id": tid, "seed": seed, "arm": arm, "depth": 1, "status": "ok", "wall_secs": 10.0,
                     "ended_by": "answer"}
                if arm == "B1R":
                    r["response"] = sc.det_resp(rid)
                    rows.append((r, PLAN, "u"))
                    continue
                r["mi"] = {"inserted": 0 if sc.no_insert == rid else 1}
                user = sc.mi_user if arm == "MI" else "u"
                if b == "s1":
                    r["score"] = sc.mi_s1(tid, seed)
                elif b == "neu":
                    r["score"] = sc.neu_s1(tid, seed)
                elif b == "cq":
                    r["response"] = cq_resp(sc.mi_cq_ok(tid, seed))
                else:
                    r["response"] = "value 1234" if sc.mi_sn_ok(tid) else "none"
                has = sc.mi_traj(rid)
                r["usage_live"] = {"total": sc.mi_live(rid, offline(PLAN, user, tid if sc.cov else None))}
                rows.append((r, PLAN if has else None, user))
            if sc.dup and k == "mi-s1-a":
                write(raw, f"mi/{k}-cont1", [rows[0]], sc.cov)
            write(raw, "mi/" + k, rows, sc.cov)
    data = [{"_id": i, "answer": "A"} for i in CQ_IDS]
    json.dump(data, open(os.path.join(raw, "data.json"), "w"))
    json.dump([{"index": int(t.split("_")[1]), "value": "1234"} for t in SN_IDS], open(os.path.join(raw, "spec.json"), "w"))
    return raw


def stored_for(raw, cov=False):
    """Set the stored comparator values to the synthetic comparator's (the real ones are 40.329 / 38.125 / 31,436.2)."""
    cg = ma.load("cg_analysis.py")
    rows = {(t, s): {"score": 0.5} for t in S1_TASKS for s in ma.SEEDS}
    n = sum(offline(PLAN, "u", t if cov else None) for t in S1_TASKS) / len(S1_TASKS)
    return {"official": round(cg.official_mean(rows, S1_TASKS), 3), "fc": round(cg.fc_points(rows, S1_TASKS), 3),
            "budget_mean": float(n), "budget_tol": 0.005}


REAL_STORED = dict(ma.STORED)


def run(sc, neu=False, stored=True, extra=()):
    raw = build(sc)
    ma.STORED = stored_for(raw, sc.cov) if stored else REAL_STORED
    out = os.path.join(raw, "out.json")
    args = (["--neu"] if neu else []) + ["--raw", raw, "--tokenizer", TOK, "--data", os.path.join(raw, "data.json"),
                                         "--sniah-spec", os.path.join(raw, "spec.json"), "--out", out, *extra]
    rc = ma.main(args)
    o = json.load(open(out)) if rc == 0 else None
    shutil.rmtree(raw)
    return rc, o


RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (f"  ({info})" if info else ""))


print("  registered runs:", {k: len(v[0]) for k, v in WANT.items()})
check("R1 registered lists: S1 84 + 84, CodeQA 40 + 40, S-NIAH 52, NEU 80 + 80; 14 determinism runs",
      [len(WANT[k][0]) for k in ma.MAIN["s1"] + ma.MAIN["cq"] + ma.MAIN["sn"] + ma.NEU_KERNELS] == [84, 84, 40, 40, 52, 80, 80]
      and sum(i.endswith("_B1R") for k in ma.MAIN["s1"] + ma.MAIN["cq"] + ma.MAIN["sn"] for i in WANT[k][0]) == 14)
rc, o = run(S())
check("G1 MI better on S1, no harm, same budget -> GO", rc == 0 and o["label"] == "GO" and all(o["conditions"].values())
      and o["primary"]["effect_points"] == 50.0 and o["primary"]["up"] == 40, o and (o["label"], o.get("conditions")))
check("G2 stored comparator reproduced; determinism 14 of 14; budget ratios 1.0",
      o["stored_comparator"]["reproduced"] and o["validity"]["c5_determinism"]["identical"] == 14
      and all(o["budget"][b]["ratio"] == 1.0 for b in ("s1", "cq", "sn")))
check("G3 descriptive: curve, discordant pairs, compliance 1.0, delegation counts, coverage None without --shards",
      set(o["descriptive"]["curve"]) == {"p50", "p75", "p90", "max", "none"} and o["descriptive"]["s1_discordant_pairs"]["ceiling_up"] == 160
      and o["descriptive"]["arms"]["s1"]["MI"]["plan_compliance"]["share"] == 1.0 and o["descriptive"]["coverage_v2_1"] is None)
rc, o = run(S(mi_s1=lambda t, s: 0.5))
check("T1 no effect -> STOP (c1, c2 false)", rc == 0 and o["label"] == "STOP" and not o["conditions"]["c1_p_lt_0.05"]
      and not o["conditions"]["c2_effect_gt_0"], o and o["label"])
rc, o = run(S(mi_cq_ok=lambda t, s: s != 1 or t.endswith(tuple(CQ_IDS[:14]))))
check("T2 CodeQA harm (-6.58 points) -> STOP (c3 only)", rc == 0 and o["label"] == "STOP" and not o["conditions"]["c3_cq_diff_ge_minus5"]
      and sum(not v for v in o["conditions"].values()) == 1, o and o["cq"]["diff"])
rc, o = run(S(mi_cq_ok=lambda t, s: s != 1 or t.endswith(tuple(CQ_IDS[:15]))))
check("T3 CodeQA -5.26 points -> STOP; -3.95 at the edge case below", rc == 0 and o["label"] == "STOP", o and o["cq"]["diff"])
rc, o = run(S(mi_cq_ok=lambda t, s: s != 1 or t.endswith(tuple(CQ_IDS[:16]))))
check("T4 CodeQA -3.95 points -> GO (c3 holds)", rc == 0 and o["label"] == "GO", o and o["cq"]["diff"])
rc, o = run(S(mi_sn_ok=lambda t: t not in SN_IDS[1:4]))
check("T5 S-NIAH harm (3 of 50 lost, -6 points) -> STOP (c4 only)", rc == 0 and o["label"] == "STOP"
      and not o["conditions"]["c4_sniah_diff_ge_minus4"] and sum(not v for v in o["conditions"].values()) == 1, o and o["sniah"])
rc, o = run(S(mi_sn_ok=lambda t: t not in SN_IDS[1:3]))
check("T6 S-NIAH 2 of 50 lost (-4 points) -> GO", rc == 0 and o["label"] == "GO", o and o["sniah"]["diff"])
rc, o = run(S(mi_user="u " * 12))
check("T7 MI budget > 1.10 x comparator -> STOP (c5 only)", rc == 0 and o["label"] == "STOP"
      and not o["conditions"]["c5_budget_ratio_le_1.10"] and sum(not v for v in o["conditions"].values()) == 1,
      o and {b: o["budget"][b]["ratio"] for b in o["budget"]})
over = set(i for i in WANT["mi-s1-a"][0] + WANT["mi-s1-b"][0] if i.endswith("_MI") and S1_TASKS.index(i.split("_d1_")[0]) >= 4)
rc, o = run(S(mi_traj=lambda rid: rid not in over, mi_live=lambda rid, n: 80000 if rid in over else n))
check("T8 MI runs above b* (live count, no trajectory) score 0 under the ceiling -> STOP; uncapped effect > 0",
      rc == 0 and o["label"] == "STOP" and o["primary"]["effect_points"] < 0
      and o["descriptive"]["s1_uncapped"]["paired_descriptive"]["effect_points"] > 0
      and o["descriptive"]["arms"]["s1"]["MI"]["budget_source"].get("live") == len(over),
      o and (o["primary"]["effect_points"], o["descriptive"]["s1_uncapped"]["paired_descriptive"]["effect_points"]))
d2 = set([i for i in WANT["mi-s1-a"][0] if i.endswith("_B1R")][:2])
rc, o = run(S(det_resp=lambda rid: "other" if rid in d2 else stored_resp(rid)))
check("I1 determinism 12 of 14 -> INVALID", rc == 0 and o["label"] == "INVALID" and o["validity"]["c5_determinism"]["identical"] == 12)
d1 = set([i for i in WANT["mi-s1-a"][0] if i.endswith("_B1R")][:1])
rc, o = run(S(det_resp=lambda rid: "other" if rid in d1 else stored_resp(rid)))
check("I2 determinism 13 of 14 -> not INVALID (GO)", rc == 0 and o["label"] == "GO")
rc, o = run(S(dup=True))
check("I3 run id twice across a kernel's folders -> INVALID", rc == 0 and o["label"] == "INVALID" and o["duplicates"] == 1)
rc, o = run(S(), stored=False)
check("I4 stored comparator not reproduced (real 40.329 / 38.125 / 31,436.2) -> INVALID", rc == 0 and o["label"] == "INVALID"
      and not o["stored_comparator"]["reproduced"])
rid0 = [i for i in WANT["mi-cq-b"][0] if i.endswith("_MI")][3]
rc, o = run(S(no_insert=rid0))
check("I5 one MI row without the insertion -> INVALID (c1, CodeQA)", rc == 0 and o["label"] == "INVALID" and o["validity"]["cq"]["failed"] == ["c1"])
rc, o = run(S(mi_live=lambda rid, n: int(n * 1.10) + 1 if rid.startswith("sniah_") else n))
check("I6 offline / live median outside [0.97, 1.03] on S-NIAH -> INVALID (c4)", rc == 0 and o["label"] == "INVALID"
      and o["validity"]["sn"]["failed"] == ["c4"], o and o["validity"]["sn"])
rc, o = run(S(drop=WANT["mi-sniah"][0][7]))
check("C1 one registered run missing -> INCOMPLETE", rc == 0 and o["label"] == "INCOMPLETE" and o["missing_runs"] == 1)
rc, o = run(S(), neu=True)
check("N1 NEU part: COMPLETE (descriptive); NEU - B1' 0; MI - NEU +50; budget ratios 1.0",
      rc == 0 and o["label"] == "COMPLETE (descriptive)" and o["descriptive"]["neu_minus_b1_ceiling"]["effect_points"] == 0.0
      and o["descriptive"]["mi_minus_neu_ceiling"]["effect_points"] == 50.0 and o["descriptive"]["budget_ratio_neu_over_b1"] == 1.0,
      o and o["label"])
rc, o = run(S(drop=WANT["mi-neu-b"][0][0]), neu=True)
check("N2 NEU part with a missing run -> INCOMPLETE", rc == 0 and o["label"] == "INCOMPLETE")
# coverage plumbing: synthetic contexts (20+ lines per task); the trajectories show no output and call no sub-call
ctxs = {t: ctx_of(t) for t in S1_TASKS + [f"codeqa_{i}" for i in CQ_IDS] + SN_IDS}
orig = ma.contexts
ma.contexts = lambda a, s1, cq, spec: ctxs
rc, o = run(S(cov=True))
ma.contexts = orig
cv = o and o["descriptive"]["coverage_v2_1"]
check("V1 coverage v2.1 per set (synthetic contexts; turn 1 shows 15 of 30 lines -> 0.5 at the first answer and the end)",
      rc == 0 and cv is not None and all(cv[n]["end"]["mean"] == 0.5 and cv[n]["first_answer"]["mean"] == 0.5 for n in cv)
      and cv["S1_MI"]["runs"] == 160 and cv["CQ_B1R"]["runs"] == 76 and cv["SN_MI"]["runs"] == 50, cv and cv.get("S1_MI"))
ma.MAIN_RUN = False
raw = build(S())
rc = ma.main(["--raw", raw, "--tokenizer", TOK, "--data", os.path.join(raw, "data.json"), "--out", os.path.join(raw, "o.json")])
shutil.rmtree(raw)
check("M1 MAIN_RUN = False -> exit 3, no output", rc == 3)
print(f"{sum(RESULTS)} / {len(RESULTS)} PASS")
sys.exit(0 if all(RESULTS) else 1)
