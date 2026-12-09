"""Tests of "Majority labels in the harness (offline)" (registered 2026-12-09): tools/mv_analysis.py and tools/mv_mde.py on
SYNTHETIC data only (no shard, no replay reply, no result row is read). Prints counts only.

V1  majority(): plurality over readable labels; ties for the top and all-unknown give None.
V2  majority_set(): per-unit majority over 4 synthetic sets; tie / all-unknown / unknown counts; sets with other units refused.
V3  V4 codes: synthetic windows ("|| Instance:" lines of made-up text) and a synthetic label structure through the
    registered tools/ha131_build.window_codes; a repeated unit gets one code on each of its lines.
T1  task_means / compare on synthetic scores: V4 (1 set x 4 seeds, grid 1/4) against HA (20 sets x 4 seeds, grid 1/80):
    effect, up / down / tied, p = brute-force enumeration of the 2^n sign assignments (n = 10).
T2  compare: all differences positive and equal -> p = 2 / 2^n; V4 = HA -> effect 0, p 1.
D1  decide(): Holm over {T1, T2} only: T1 rejected with V4 above HA -> GO; below -> STOP; not rejected -> STOP (p 0.03
    with T2 p 0.5: 0.03 > 0.025 -> STOP; p 0.03 with T2 p 0.01: both rejected -> GO); another family refused;
    holm_adjusted() = hand values.
L1  line_measures(): unknown and correct lines against synthetic gold; describe(): one line per input set and V4, the
    labelling cost summed over 4 synthetic cost dicts (requests, errors, per-window requests and completion tokens).
R1  the run file = this file with only `DRAFT = True` -> `DRAFT = False` changed (one line).
S1  check_refs(): the recorded numbers (16K total 1,396 over the 20 sets; 131K 1,276 of 2,000 cells = 63.8 points; d1
    47 / 96 and 51 / 100; set 0 = version 32 in 144) pass; each changed value fails.
E1  end to end on synthetic data: 4 synthetic label sets -> majority -> codes -> tools/ha131_analysis.set_scores_of with a
    synthetic counting executor -> task means -> compare -> decide; the V4 answers equal a direct count on the majority.
G1  DRAFT guard (pre-run file): main() without --self-check-only exits 3 and reads nothing.
M1  tools/mv_mde.exact_p equals tools/stepa_analysis.exact_p on 300 random integer vectors.
M2  tools/mv_mde.simulate at delta 0 (300 replicates, 131K setting): T1 mean near 0 (|mean| < 3 points); share rejected
    at 0.05 with V4 above HA <= 0.06; mv_mde.LEVELS = (0.025, 0.05).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_mv.py
"""
import importlib.machinery, importlib.util, itertools, os, random, sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def check(name, ok):
    results.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {name}")


mv = load("mv_analysis", os.path.join(HERE, "mv_analysis.py"))
mm = load("mv_mde", os.path.join(HERE, "mv_mde.py"))
sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))

# V1
a, b, c = "g0", "g1", "g2"
cases = [([a, a, b, c], a), ([a, a, b, b], None), ([a, None, None, None], a), ([None] * 4, None), ([a, b, None, None], None),
         ([a, a, a, None], a), ([b, a, b, None], b), ([a, b, c, None], None)]
check("V1 majority: plurality over readable labels; top tie and all-unknown -> unknown",
      all(mv.majority(x) == y for x, y in cases))

# V2
sets = [{1: a, 2: a, 3: None, 4: a}, {1: a, 2: b, 3: None, 4: b}, {1: b, 2: b, 3: None, 4: None}, {1: a, 2: None, 3: None, 4: c}]
maj, st = mv.majority_set(sets)
try:
    mv.majority_set([{1: a}, {2: a}])
    refused = False
except mv.Fail:
    refused = True
check("V2 majority_set: per-unit result, ties 1 / all-unknown 1 / unknown 2, other units refused",
      maj == {1: a, 2: b, 3: None, 4: None} and st == {"ties": 1, "all_unknown": 1, "unknown": 2} and refused)

# V3: synthetic structure for window_codes (labels g0-g5; window w1 with 4 lines, units 10, 11, 10, 12)
L = ["g0", "g1", "g2", "g3", "g4", "g5"]
Bsyn = {"labels": L, "sets": {"SYN": {"lines": {"w1": [10, 11, 10, 12]}}}}
text = "\n".join(f"Date: d{i} || User: {i} || Instance: synthetic item {i}" for i in range(4))
lab4 = [{10: "g1", 11: "g2", 12: None}, {10: "g1", 11: "g3", 12: None}, {10: "g0", 11: "g2", 12: None},
        {10: "g1", 11: "g3", 12: "g5"}]
mj, _ = mv.majority_set(lab4)
codes = hb.window_codes(Bsyn, "SYN", mj, {"w1": text})
check("V3 V4 codes through ha131_build.window_codes: unit majority on each of its lines, tie and single label handled",
      codes == {hb.sha(text): "1u15"})

# T1
rng = random.Random(7)
n = 10
tasks = [f"t{i}" for i in range(n)]
v4s = {(t, s): [float(rng.random() < 0.6)] for t in tasks for s in mv.SEEDS}
has = {(t, s): [float(rng.random() < 0.5) for _ in range(20)] for t in tasks for s in mv.SEEDS}
mv4, mha = mv.task_means(v4s, tasks), mv.task_means(has, tasks)
r = mv.compare(mv4, mha, tasks, sa)
diffs = [mv4[t] - mha[t] for t in tasks]
obs = abs(sum(diffs))
brute = sum(abs(sum(sg * abs(d) for sg, d in zip(signs, diffs))) >= obs
            for signs in itertools.product((1, -1), repeat=n)) / 2 ** n
check("T1 task means (grids 1/4 and 1/80), effect, up / down / tied, exact p = brute-force enumeration",
      all(mv4[t].denominator in (1, 2, 4) and (80 % mha[t].denominator == 0) for t in tasks)
      and r["effect"] == 100 * sum(diffs) / n and r["up"] + r["down"] + r["tied"] == n
      and r["up"] == sum(d > 0 for d in diffs) and abs(r["p"] - brute) < 1e-12)

# T2
m1 = {t: Fraction(3, 4) for t in tasks}
m0 = {t: Fraction(1, 2) for t in tasks}
r2 = mv.compare(m1, m0, tasks, sa)
r3 = mv.compare(m0, m0, tasks, sa)
check("T2 all differences equal and positive -> p = 2 / 2^n; equal arms -> effect 0, p 1",
      abs(r2["p"] - 2 / 2 ** n) < 1e-12 and r2["effect"] == 25 and r3["effect"] == 0 and r3["p"] == 1.0)

# D1
def res_of(effects, ps):
    return {k: {"effect": Fraction(e), "effect_points": float(e), "p": p} for k, e, p in zip(mv.TESTS, effects, ps)}
ok = mv.decide(res_of([6, 1], [0.001, 0.5]), lca.holm)[0] == "GO"
ok = ok and mv.decide(res_of([-6, 1], [0.001, 0.5]), lca.holm)[0] == "STOP"
ok = ok and mv.decide(res_of([6, 1], [0.03, 0.5]), lca.holm)[0] == "STOP"
ok = ok and mv.decide(res_of([6, 1], [0.03, 0.01]), lca.holm)[0] == "GO"
try:
    mv.decide({**res_of([6, 1], [0.001, 0.5]), "T3": {"effect": Fraction(1), "effect_points": 1.0, "p": 0.5}}, lca.holm)
    ok = False
except mv.Fail:
    pass
adj = mv.holm_adjusted({"a": 0.01, "b": 0.04})
ok = ok and abs(adj["a"] - 0.02) < 1e-12 and abs(adj["b"] - 0.04) < 1e-12
adj = mv.holm_adjusted({"a": 0.175276, "b": 0.227936})
ok = ok and abs(adj["a"] - 0.350552) < 1e-12 and abs(adj["b"] - 0.350552) < 1e-12
check("D1 decide: Holm over {T1, T2} with direction; other family refused; holm_adjusted hand values", ok)

# L1
lines = {"w1": [1, 2, 1], "w2": [3]}
goldl = {"w1": ["g0", "g1", "g0"], "w2": ["g2"]}
labs = {1: "g0", 2: None, 3: "g1"}
m_ok = mv.line_measures(labs, lines, goldl) == (1, 2, 4)
ss_syn = {("t1", s_): [1.0, 0.0, 1.0, 0.0] for s_ in mv.SEEDS}
v4_syn = {("t1", s_): [1.0] for s_ in mv.SEEDS}
costs = [{"all": {"requests": 3, "errors": 0}, "w1": {"requests": 2.0, "completion_tokens": 10.0, "prompt_chars": 1},
          "w2": {"requests": 1.0, "completion_tokens": 5.0, "prompt_chars": 1}} for _ in range(4)]
d = mv.describe("SYN", lines, goldl, [labs] * 4, labs, {"ties": 0, "all_unknown": 0, "unknown": 1}, ss_syn, v4_syn,
                ["t1"], [], costs)
check("L1 line_measures and describe on synthetic structures (rows, counts, cost sums)",
      m_ok and len(d) == 8 and d[2].startswith("W0 s1001 | 1 of 4") and "| 4 | 0" in d[2] and "| 0 | 0" in d[3]
      and d[6].startswith("V4 | 1 of 4 (25.00%) | 2 (50.00%) | 4 | 0")
      and d[7].startswith("SYN labelling cost of the 4 input sets: 12 requests (0 errors)")
      and "window 1 8.0 requests, 40.0 completion tokens" in d[7] and "window 2 4.0 requests, 20.0" in d[7])

# R1
src = open(os.path.join(HERE, "mv_analysis.py")).read()
run_src = src.replace("\nDRAFT = True\n", "\nDRAFT = False\n", 1)
diff = [(x, y) for x, y in zip(src.splitlines(), run_src.splitlines()) if x != y]
check("R1 the run file differs only in the DRAFT line", src.count("\nDRAFT = True\n") == 1 and diff == [("DRAFT = True", "DRAFT = False")])

# S1
good = dict(mv.REF)
ok = good == {"ha131_comp_cells": 1276, "d1_131_comp": 51, "s1_total": 1396, "s1_same": 144, "d1_16_comp": 47}
ok = ok and Fraction(1276, 2000) * 100 == Fraction(638, 10)
try:
    mv.check_refs(good)
except mv.Fail:
    ok = False
for k in good:
    bad = dict(good, **{k: good[k] + 1})
    try:
        mv.check_refs(bad)
        ok = False
    except mv.Fail:
        pass
check("S1 check_refs: 1,396 (16K), 1,276 / 2,000 = 63.8 (131K), d1 47 and 51, 144 pass; each changed value fails", ok)

# E1: synthetic end to end (a synthetic counting executor stands in for ha_execute; the registered one is tested by test_ha131)
class SynRunner:
    @staticmethod
    def ha_execute(text, plan, codes):
        cs = codes.get(hb.sha(text))
        if cs is None:
            return None, {"ha_label_ok": 0}
        cnt = {lb: cs.count(str(L.index(lb))) for lb in plan["labels"]}
        if plan["operation"] == "argmax":
            top = max(cnt.values())
            w = [k for k, v in cnt.items() if v == top]
            return (w[0] if len(w) == 1 else None), {"ha_label_ok": 1}
        return None, {"ha_label_ok": 1}

    @staticmethod
    def oolong_synth_score(gold, response):
        return 1.0 if response == f"Answer: {gold['answer']}" else 0.0

rng = random.Random(11)
syn_tasks = [f"oolong_{i}" for i in range(6)]
nl = 40
Bs = {"labels": L, "sets": {"SYN": {"lines": {"w1": list(range(nl))}}}}
txt = "\n".join(f"Date: d{i} || User: {i} || Instance: synthetic item {i}" for i in range(nl))
four = [{u: rng.choice(L[:3] + [None]) for u in range(nl)} for _ in range(4)]
mj, _ = mv.majority_set(four)
v4codes = hb.window_codes(Bs, "SYN", mj, {"w1": txt})
rows_by_ts = {(t, s): {"plan_status": "ok", "plan_operation": "argmax", "plan_label_codes": [0, 1, 2], "plan_users": []}
              for t in syn_tasks for s in mv.SEEDS}
cnt = {lb: sum(v == lb for v in mj.values()) for lb in L[:3]}
top = max(cnt.values())
direct = [k for k, v in cnt.items() if v == top]
gold = {t: {"answer": (direct[0] if len(direct) == 1 and i % 2 == 0 else "g5"), "answer_type": "LABEL"}
        for i, t in enumerate(syn_tasks)}
ss = an.set_scores_of(rows_by_ts, {t: txt for t in syn_tasks}, gold, L, SynRunner, [v4codes])
mv4 = mv.task_means(ss, syn_tasks)
want = {t: Fraction(int(len(direct) == 1 and i % 2 == 0)) for i, t in enumerate(syn_tasks)}
rr = mv.compare(mv4, {t: Fraction(1, 2) for t in syn_tasks}, syn_tasks, sa)
dec = mv.decide({k: rr for k in mv.TESTS}, lca.holm)
check("E1 end to end on synthetic data: majority -> codes -> set_scores_of -> task means -> compare -> decide",
      mv4 == want and dec[0] in ("GO", "STOP") and rr["up"] + rr["down"] + rr["tied"] == len(syn_tasks))

# G1
import io, contextlib
err = io.StringIO()
with contextlib.redirect_stderr(err):
    code = mv.main(["--shards", "/nonexistent/*.parquet"])
check("G1 DRAFT guard: no --self-check-only -> exit 3, nothing read", code == 3 and mv.DRAFT and "DRAFT" in err.getvalue())

# M1
rng = random.Random(3)
bad = 0
for _ in range(300):
    D = [rng.randint(-20, 20) for _ in range(rng.randint(0, 25))]
    bad += abs(mm.exact_p(D) - sa.exact_p(D)) > 1e-12
check("M1 mv_mde.exact_p = stepa_analysis.exact_p on 300 random vectors", bad == 0)

# M2
sim = mm.simulate(25, 0.638, 0.51, 1.0, 0.0, random.Random(5), reps=300)
mean_t1 = sum(x[0] for x in sim) / len(sim)
rej = sum(x[1] <= 0.05 and x[0] > 0 for x in sim) / len(sim)
check("M2 mv_mde.simulate at delta 0: T1 mean near 0, one-sided false rejection share <= 0.06; levels 0.025 / 0.05",
      abs(mean_t1) < 3 and rej <= 0.06 and mm.LEVELS == (0.025, 0.05))

bad_n = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad_n)} of {len(results)} PASS")
sys.exit(1 if bad_n else 0)
