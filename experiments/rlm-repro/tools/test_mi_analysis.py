"""Tests of tools/mi_analysis.py --pilot on synthetic raw folders (no real run, no dataset text).
Checks: the registered run lists; each INVALID condition alone (c1-c5); NOT DELIVERED; INCOMPLETE; VALID; the
compliance rule; preflight; refusal of the main mode and of an existing --out.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_mi_analysis.py
"""
import copy, json, os, sys, tempfile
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
PLAN = "- piece one: known\n- piece two: missing\n```repl\nx = 1\n```"
NOPLAN = "Let me look.\n```repl\nx = 1\n```"
TRAJ = lambda reply: [{"type": "metadata"}, {"type": "iteration", "prompt": [{"role": "system", "content": "s"},
                      {"role": "user", "content": "u"}], "response": reply, "code_blocks": []}]
WANT = {k: ma.registered(k)[0] for k in ma.PILOTS}


def row(rid, wall=10.0, status="ok", inserted=1, live=None, resp="r"):
    r = {"run_id": rid, "arm": rid.rsplit("_", 1)[1], "depth": 1, "status": status, "wall_secs": wall, "response": resp,
         "ended_by": "answer"}
    if rid.endswith("_MI"):
        r["mi"] = {"inserted": inserted}
        r["usage_live"] = {"total": live}
    return r


def write(raw, folder, rows, replies=None, data=True):
    d = os.path.join(raw, folder, "mi" if folder.startswith("mi/") else "x")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "results.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    for r in rows:
        td = os.path.join(d, "trajectories", r["run_id"])
        os.makedirs(td, exist_ok=True)
        with open(os.path.join(td, "t.jsonl"), "w") as f:
            for x in TRAJ((replies or {}).get(r["run_id"], PLAN)):
                f.write(json.dumps(x) + "\n")
    if data and folder.startswith("mi/"):
        json.dump({"sha256_matches": True, "shards": [{"sha256_matches": True}]}, open(os.path.join(d, "data_versions.json"), "w"))


def scenario(change=None):
    """A VALID raw tree; change(kernel, rows, replies) mutates it."""
    raw = tempfile.mkdtemp()
    for k, (bench, comp) in ma.PILOTS.items():
        want = WANT[k]
        stored = [row(i) for i in want if i.endswith("_B1R")]
        stored += [row(i.replace("_d1_", "_d1_").replace("_s1_MI", "_s1_B1R"), wall=10.0)
                   for i in want if i.endswith("_MI")]
        seen = set()
        stored = [r for r in stored if not (r["run_id"] in seen or seen.add(r["run_id"]))]
        write(raw, comp[0], stored)
        rows, replies = [row(i) for i in want], {}
        if change:
            change(k, rows, replies)
        for r in rows:  # the live total = the offline count of the run's own trajectory (times live_factor)
            if r["run_id"].endswith("_MI") and r["usage_live"]["total"] is None:
                t = os.path.join(raw, "_t")
                os.makedirs(os.path.join(t, r["run_id"]), exist_ok=True)
                with open(os.path.join(t, r["run_id"], "t.jsonl"), "w") as f:
                    for x in TRAJ(replies.get(r["run_id"], PLAN)):
                        f.write(json.dumps(x) + "\n")
                n = bud.run_budget(CNT, {"run_id": r["run_id"], "ended_by": "answer"}, t)["total"]
                r["usage_live"]["total"] = int(n * r.pop("_live_factor", 1.0))
        write(raw, "mi/" + k, rows, replies)
        pd = os.path.join(raw, "mi", k + "-pulled")
        os.makedirs(pd, exist_ok=True)
        open(os.path.join(pd, "run_rlm.py"), "w").write(ma.load("mi_build.py").build(k))
    return raw


def run(raw):
    out = os.path.join(raw, "out.json")
    rc = ma.main(["--pilot", "--raw", raw, "--tokenizer", TOK, "--out", out])
    return rc, (json.load(open(out)) if rc == 0 else None)


RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (f"  ({info})" if info else ""))


def only_s1(f):
    return lambda k, rows, rep: f(rows, rep) if k == "mi-pilot-s1" else None


print("  registered runs:", {k: len(v) for k, v in WANT.items()})
check("R1 registered run lists: 42 (40 MI + 2 B1R) and 20 (19 MI + 1 B1R)",
      [len(WANT["mi-pilot-s1"]), len(WANT["mi-pilot-cq"])] == [42, 20]
      and sum(i.endswith("_B1R") for v in WANT.values() for i in v) == 3)
rc, o = run(scenario())
check("V1 valid tree -> VALID, preflight ok, c4 median 1.0, compliance 1.0", rc == 0 and o["label"] == "VALID" and o["preflight_ok"]
      and o["s1"]["c4_median_offline_over_live"] == 1.0 and o["cq"]["compliance_share"] == 1.0, o and o["label"])


def c1(rows, rep):
    rows[0]["mi"]["inserted"] = 0


def c2(rows, rep):
    for r in [r for r in rows if r["run_id"].endswith("_MI")][:3]:
        r["status"] = "error"


def c3(rows, rep):
    for r in rows:
        if r["run_id"].endswith("_MI"):
            r["wall_secs"] = 21.0


def c4(rows, rep):
    for r in rows:
        if r["run_id"].endswith("_MI"):
            r["_live_factor"] = 1.1


for name, f, cond in (("c1", c1, "c1"), ("c2", c2, "c2"), ("c3", c3, "c3"), ("c4", c4, "c4")):
    rc, o = run(scenario(only_s1(f)))
    check(f"I-{name} condition {name} alone -> INVALID", rc == 0 and o["label"] == "INVALID" and o["s1"]["invalid"] == [cond]
          and o["cq"]["invalid"] == [], o and (o["label"], o["s1"]["invalid"]))
rc, o = run(scenario(only_s1(lambda rows, rep: [r.update(status="error") for r in rows[:2] if r["run_id"].endswith("_MI")])))
check("I-c2b 2 of 40 bad (5%) -> not INVALID", rc == 0 and o["label"] == "VALID", o and o["s1"]["c2_bad_status_share"])


def det2(k, rows, rep):  # S1: first B1R differs; CodeQA: its B1R differs -> 1 of 3 identical
    for r in rows:
        if r["run_id"].endswith("_B1R") and (k == "mi-pilot-cq" or r is [x for x in rows if x["run_id"].endswith("_B1R")][0]):
            r["response"] = "other"


rc, o = run(scenario(lambda k, rows, rep: [r.update(response="other") for r in rows if r["run_id"].endswith("_B1R")] if k == "mi-pilot-cq" else None))
check("I-c5a 2 of 3 identical -> not INVALID", rc == 0 and o["label"] == "VALID" and o["c5_determinism"]["identical"] == 2)
rc, o = run(scenario(det2))
check("I-c5b 1 of 3 identical -> INVALID", rc == 0 and o["label"] == "INVALID" and o["c5_determinism"]["identical"] == 1)


def nd(rows, rep):
    mi = [r["run_id"] for r in rows if r["run_id"].endswith("_MI")]
    for i in mi[:21]:
        rep[i] = NOPLAN


rc, o = run(scenario(only_s1(nd)))
check("N1 19 of 40 comply -> NOT DELIVERED", rc == 0 and o["label"] == "NOT DELIVERED" and o["s1"]["compliance_runs"] == 19)
rc, o = run(scenario(only_s1(lambda rows, rep: [rep.__setitem__(i, NOPLAN) for i in [r["run_id"] for r in rows if r["run_id"].endswith("_MI")][:20]])))
check("N2 20 of 40 comply (50%) -> VALID", rc == 0 and o["label"] == "VALID" and o["s1"]["compliance_share"] == 0.5)
rc, o = run(scenario(only_s1(lambda rows, rep: rows.__setitem__(1, dict(rows[1], status="skipped_budget")))))
check("C1 a skipped_budget run -> INCOMPLETE", rc == 0 and o["label"] == "INCOMPLETE" and o["s1"]["missing"] == 1)
cases = {"- a\n- b": True, "1. a\n2) b": True, "  * a\n  - b\n```x```": True, "- a\n```\n- b": False, "a\nb": False,
         "10. a\n- b": True, "-a\n*b": True, "1 a\n2 b": False}
check("P1 compliance rule (list lines before the first code block)", all(ma.complies(k) == v for k, v in cases.items()))
raw = scenario()
open(os.path.join(raw, "mi", "mi-pilot-cq-pulled", "run_rlm.py"), "a").write("#\n")
rc, o = run(raw)
check("F1 changed pulled source -> preflight_ok false (label unchanged)", rc == 0 and not o["preflight_ok"] and o["label"] == "VALID")
raw = scenario()
open(os.path.join(raw, "out.json"), "w").write("{}")
check("M1 existing --out refused (2); main mode refused (3)",
      ma.main(["--pilot", "--raw", raw, "--tokenizer", TOK, "--out", os.path.join(raw, "out.json")]) == 2
      and ma.main(["--raw", raw, "--tokenizer", TOK, "--out", os.path.join(raw, "o2.json")]) == 3)
print(f"{sum(RESULTS)} / {len(RESULTS)} PASS")
sys.exit(0 if all(RESULTS) else 1)
