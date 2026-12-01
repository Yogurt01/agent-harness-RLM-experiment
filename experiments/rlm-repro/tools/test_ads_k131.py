"""Tests of tools/ads_k131_confirm.py on SYNTHETIC data only (made-up labels and units; no real reply).
  C1 decide: each of the three conditions at and beyond its boundary.
  C2 boot_lower: reproducible with the seed; equal differences give that value; the lower bound is not above the mean;
     B = 10,000 and index floor(0.025 B).
  C3 sim_task equals ads_sim.simulate for every policy (correct, asks, calls) on a synthetic world; P1 = P0 counted 0;
     early-stop counts consistent (wrong where P0 right + right where P0 wrong <= differs <= early).
  C4 primary: cost ratio as a ratio of summed mean asks, Delta as the mean of per-task differences in points.
  C5 read_rows: lines with another prefix are skipped without parsing (a malformed line of the other set is ignored);
     unknown and duplicate keys refused; an error row gives no labels.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_ads_k131.py
"""
import importlib.machinery, importlib.util, json, os, random, sys, tempfile
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


K = load("ads_k131_confirm", os.path.join(HERE, "ads_k131_confirm.py"))
S = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
OPS = SimpleNamespace(answer_of=sra.answer_of, in_scope=sra.in_scope)
LABS = ["alpha", "bravo", "charlie", "delta"]
results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")


def fails(f, exc):
    try:
        f()
    except exc:
        return True
    return False


# C1
check("C1 decide: GO at the boundaries; STOP beyond each one",
      K.decide(0.70, -2.0, -5.0)[0] == "GO" and K.decide(0.7001, 0.0, 0.0)[0] == "STOP"
      and K.decide(0.5, -2.01, 0.0)[0] == "STOP" and K.decide(0.5, 0.0, -5.01)[0] == "STOP"
      and "cost ratio" in K.decide(0.8, 0.0, 0.0)[1] and "Delta" in K.decide(0.5, -3.0, 0.0)[1]
      and "lower bound" in K.decide(0.5, 0.0, -6.0)[1])

# C2
rng4 = random.Random(4)
d = [rng4.uniform(-10, 5) for _ in range(25)]
lb1, lb2 = K.boot_lower(d), K.boot_lower(d)
check("C2 boot_lower: reproducible, equal differences give the value, not above the mean, B and index as registered",
      lb1 == lb2 and K.boot_lower([-1.5] * 10) == -1.5 and lb1 <= sum(d) / len(d) and K.BOOT_B == 10000
      and K.BOOT_SEED == 20261202 and K.boot_lower(d, b=100, seed=1) != K.boot_lower(d, b=100, seed=2))

# C3
rng = random.Random(9)
units = [f"u{i:03d}" for i in range(40)]
gold = {u: rng.choice(LABS) for u in units}
line_units = units + [rng.choice(units) for _ in range(12)]
rng.shuffle(line_units)
lines = [(None, str(i % 5), u) for i, u in enumerate(line_units)]
tasks = []
for i, (kind, nc) in enumerate([("compare_two", 2), ("argmax", 3), ("argmin", 3), ("count_one", 1)] * 3):
    rule = {"kind": kind, "candidates": rng.sample(LABS, nc), "scope": ("all",)}
    t = {"id": f"c{i}", "rule": rule, "lines": lines}
    t["gold"] = sra.answer_of(rule, [(u, gold[unit]) for _, u, unit in lines])
    if t["gold"] is not None:
        tasks.append(t)
seqs = {u: [None if rng.random() < 0.05 else (gold[u] if rng.random() > 0.3 else rng.choice(LABS))
            for _ in S.REPLY_ORDER] for u in units}
ref = S.simulate(tasks, seqs, OPS, n_orders=30)
ok3 = True
for t in tasks:
    r, early, p1_bad = K.sim_task(S, t, seqs, OPS, n_orders=30)
    ok3 = ok3 and r == ref[t["id"]] and p1_bad == 0
    for name in S.policy_names():
        if name.startswith(("P2", "P4")):
            e = early.get((name, "early"), 0)
            dif = early.get((name, "differs"), 0)
            ok3 = ok3 and early.get((name, "wrong_p0_right"), 0) + early.get((name, "right_p0_wrong"), 0) <= dif <= e
check("C3 sim_task equals ads_sim.simulate for every policy; P1 = P0; early-stop counts consistent",
      len(tasks) >= 8 and ok3)

# C4
pt = {"a": {"policies": {"P0": {"asks": 100, "correct": 1.0}, K.primary_name(): {"asks": 50, "correct": 0.9}}},
      "b": {"policies": {"P0": {"asks": 300, "correct": 0.0}, K.primary_name(): {"asks": 150, "correct": 0.2}}}}
r4, dl4, d4 = K.primary(pt)
check("C4 primary: ratio of summed mean asks; Delta = mean of per-task differences in points",
      abs(r4 - 0.5) < 1e-12 and abs(dl4 - 5.0) < 1e-9 and [round(x, 9) for x in d4] == [-10.0, 20.0])

# C5
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "r.jsonl")
    keys = {"K131_W1|b000|2": {"arm": "K131_W1", "seed": 1002, "units": ["x", "y"]},
            "K131_W0|b001|1": {"arm": "K131_W0", "seed": 1001, "units": ["z"]}}
    with open(p, "w") as f:
        f.write('{"key": "S1_W0|b000|1", this line is not json\n')
        f.write(json.dumps({"key": "K131_W1|b000|2", "reply": "1: alpha\n2: nonsense", "error": None}) + "\n")
        f.write(json.dumps({"key": "K131_W0|b001|1", "reply": None, "error": "boom"}) + "\n")
    got, n = K.read_rows(p, K.K131_PREFIX, keys, LABS, an.parse_r1, sa.parse_label)
    with open(p, "a") as f:
        f.write(json.dumps({"key": "K131_W0|b001|1", "reply": "1: alpha", "error": None}) + "\n")
    dup = fails(lambda: K.read_rows(p, K.K131_PREFIX, keys, LABS, an.parse_r1, sa.parse_label), K.Fail)
    unk = fails(lambda: K.read_rows(p, K.K131_PREFIX, {k: v for k, v in keys.items() if k != "K131_W0|b001|1"},
                                    LABS, an.parse_r1, sa.parse_label), K.Fail)
check("C5 read_rows: other-prefix lines skipped unparsed; error row gives no label; unknown and duplicate keys refused",
      n == 2 and got == {("x", 1, 1002): "alpha", ("y", 1, 1002): None, ("z", 0, 1001): None} and dup and unk)

bad = [nm for nm, ok in results if not ok]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
