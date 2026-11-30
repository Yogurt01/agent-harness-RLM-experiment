"""Tests of tools/ads_sim.py on SYNTHETIC data only (made-up labels and units; no dataset text, no real reply).
  A1 replies = gold: B-all, P0, P1 and P3 answer every solvable task correctly (every order); P2 and P4 are correct
     whenever they asked every question; with an early sampling stop they can be wrong by sampling alone (counted and
     printed; not a failure: the stop is a statistical test on a subset).
  A2 P1 gives P0's answer on every task and order (noisy replies with unreadable ones); only the cost differs.
  A3 without repeated questions B-all and P0 give the same answer and cost; with repeated questions P0 asks less.
  A4 P2 with a very small alpha gives P0's answer and cost (it never stops early on these sizes).
  A5 P3 with re-ask replies = gold corrects the wrong label of a re-asked question; questions with an unimportant label
     are not re-asked; the cost adds k per re-asked question.
  A6 an unreadable reply costs an ask and gives no label (it counts for no label).
  A7 random orders are reproducible, differ between orders and between tasks.
  A8 helpers: REPLY_ORDER; one-sided binomial p; safe; pair; important (with and without ties); B-all beyond 20 lines
     of one question;
     a missing reply refused; summarise and report (B-all ratio 1; gold replies 100% for B-all, P0, P1, P3).
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_ads_sim.py
"""
import importlib.machinery, importlib.util, math, os, random, sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


S = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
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


def make_world(seed, n_tasks=24, n_units=30, dup=True, noise=0.3, unread=0.05):
    """Synthetic tasks over one window: units with gold labels, lines (some repeated), replies with noise."""
    rng = random.Random(seed)
    units = [f"u{seed}_{i:03d}" for i in range(n_units)]
    gold = {u: rng.choice(LABS) for u in units}
    line_units = list(units) + ([rng.choice(units) for _ in range(n_units // 3)] if dup else [])
    rng.shuffle(line_units)
    lines = [(None, str(i % 7), u) for i, u in enumerate(line_units)]
    kinds = [("compare_two", 2), ("argmax", 3), ("argmin", 3), ("count_one", 1)]
    tasks = []
    for i in range(n_tasks):
        kind, nc = kinds[i % 4]
        rule = {"kind": kind, "candidates": rng.sample(LABS, nc), "scope": ("all",)}
        g = sra.answer_of(rule, [(u, gold[unit]) for d, u, unit in lines])
        if g is not None:
            tasks.append({"id": f"t{seed}_{i}", "rule": rule, "lines": lines, "gold": g})
    noisy = {u: [None if rng.random() < unread else (gold[u] if rng.random() > noise else rng.choice(LABS))
                 for _ in S.REPLY_ORDER] for u in units}
    return tasks, gold, noisy, lines


def gold_check(t, seqs, n_orders=20):
    """(exact policies all correct, sampling-stop answers complete-and-wrong, early-stop wrong, early-stop runs)."""
    units = sorted({unit for _, unit in S.inscope(t, OPS)})
    exact = [S.b_all(t, seqs, OPS)[0], S.p0(t, seqs, OPS)[0]] + [S.p3(t, seqs, OPS, k)[0] for k in S.KS]
    full_wrong = early_wrong = early = 0
    for o in S.orders(t["id"], units, n_orders):
        exact.append(S.p1(t, seqs, OPS, o)[0])
        for a in S.ALPHAS:
            for n0 in S.N0S:
                a2, n2, ex2 = S.p2(t, seqs, OPS, o, a, n0)
                complete = len(ex2["asked"]) == len(units)
                answers = [a2] + [S.p4(t, seqs, OPS, o, a, n0, k)[0] for k in S.KS]
                for x in answers:
                    if complete:
                        full_wrong += x != t["gold"]
                    else:
                        early += 1
                        early_wrong += x != t["gold"]
    return all(x == t["gold"] for x in exact), full_wrong, early_wrong, early


# A1
tasks, gold, noisy, lines = make_world(1)
gseqs = {u: [g] * len(S.REPLY_ORDER) for u, g in gold.items()}
g1 = [gold_check(t, gseqs) for t in tasks]
print(f"A1 note: P2 / P4 answers after an early sampling stop with gold replies: {sum(x[3] for x in g1)}, of which "
      f"wrong by sampling {sum(x[2] for x in g1)}")
check("A1 replies = gold: B-all, P0, P1, P3 correct on every solvable task and order; P2, P4 correct whenever complete",
      len(tasks) >= 15 and all(x[0] for x in g1) and sum(x[1] for x in g1) == 0)

# A2
ok2 = True
for seed in (2, 3, 4):
    ts, _, ns, _ = make_world(seed)
    ok2 = ok2 and S.self_check(ts, ns, OPS, n_orders=50)
    for t in ts:
        a0, n_p0, _ = S.p0(t, ns, OPS)
        units = sorted({unit for _, unit in S.inscope(t, OPS)})
        for o in S.orders(t["id"], units, 50):
            a1, n1, _ = S.p1(t, ns, OPS, o)
            ok2 = ok2 and a1 == a0 and n1 <= n_p0
check("A2 P1 = P0 in answer on every task and order (noisy and unreadable replies); P1 never asks more", ok2)

# A3
ts_nd, _, ns_nd, _ = make_world(5, dup=False)
ts_d, _, ns_d, _ = make_world(6, dup=True)
same_nd = all(S.b_all(t, ns_nd, OPS)[:2] == S.p0(t, ns_nd, OPS)[:2] for t in ts_nd)
less_d = all(S.p0(t, ns_d, OPS)[1] < S.b_all(t, ns_d, OPS)[1] for t in ts_d)
check("A3 no repeated questions: B-all = P0 in answer and cost; repeated questions: P0 asks less than B-all",
      same_nd and less_d)

# A4
ts4, _, ns4, _ = make_world(7)
ok4 = True
for t in ts4:
    a0, n0_, _ = S.p0(t, ns4, OPS)
    units = sorted({unit for _, unit in S.inscope(t, OPS)})
    for o in S.orders(t["id"], units, 20):
        a2, n2, _ = S.p2(t, ns4, OPS, o, 1e-12, 20)
        ok4 = ok4 and a2 == a0 and n2 == n0_
check("A4 P2 with alpha 1e-12 gives P0's answer and cost", ok4)

# A5
lines5 = [(None, "1", "x"), (None, "2", "y"), (None, "3", "z"), (None, "4", "w"), (None, "5", "v")]
gold5 = {"x": "bravo", "y": "bravo", "z": "alpha", "w": "alpha", "v": "bravo"}
rule5 = {"kind": "compare_two", "candidates": ["alpha", "bravo"], "scope": ("all",)}
seqs5 = {u: [gold5[u]] * 20 for u in gold5}
seqs5["x"] = ["alpha"] + ["bravo"] * 19   # wrong first label (a candidate), re-asks gold
seqs5["v"] = ["charlie"] + ["bravo"] * 19  # gold bravo, first label not a candidate: not re-asked
by_counts = lambda rule, c: sra.answer_of(rule, [(str(i), lab) for i, lab in enumerate(l for l, n in c.items() for _ in range(n))])
t5 = {"id": "t5", "rule": rule5, "lines": lines5}
t5["gold"] = sra.answer_of(rule5, [(u, gold5[unit]) for _, u, unit in lines5])
first5 = __import__("collections").Counter(seqs5[unit][0] for _, _, unit in lines5)     # alpha 3, bravo 1, charlie 1
fixed5 = first5 - __import__("collections").Counter(alpha=1) + __import__("collections").Counter(bravo=1)  # x corrected
a0_5 = S.p0(t5, seqs5, OPS)[0]
a3_5, n3_5, ex5 = S.p3(t5, seqs5, OPS, 2)
check("A5 P3: the wrong label of a re-asked question corrected by gold re-asks; unimportant label not re-asked; cost "
      "(expected answers from the synthetic counts)",
      first5["alpha"] > first5["bravo"] and fixed5["alpha"] == fixed5["bravo"]
      and a0_5 == by_counts(rule5, first5) and a3_5 == by_counts(rule5, fixed5) and a0_5 != a3_5 != t5["gold"]
      and ex5["label_of"]["x"] == "bravo" and ex5["label_of"]["v"] == "charlie" and ex5["reasked"] == 4
      and n3_5 == 5 + 2 * 4)

# A6
rule6 = {"kind": "count_one", "candidates": ["alpha"], "scope": ("all",)}
gold6 = {"a": "alpha", "b": "alpha", "c": "bravo"}
t6 = {"id": "t6", "rule": rule6, "lines": [(None, "1", "a"), (None, "2", "b"), (None, "3", "c")]}
t6["gold"] = sra.answer_of(rule6, [(u, gold6[unit]) for _, u, unit in t6["lines"]])
seqs6 = {"a": ["alpha"] * 20, "b": [None] + ["alpha"] * 19, "c": ["bravo"] * 20}
a6, n6, ex6 = S.p0(t6, seqs6, OPS)
readable6 = [seqs6[unit][0] for _, _, unit in t6["lines"] if seqs6[unit][0] is not None]
check("A6 unreadable reply: counted as an ask, no label, counts for no label (expected count from the synthetic labels)",
      n6 == 3 and ex6["label_of"]["b"] is None and a6 == str(readable6.count("alpha")) and a6 != t6["gold"]
      and S.line_counts([(u, unit) for _, u, unit in t6["lines"]], ex6["label_of"]) == {"alpha": 1, "bravo": 1})

# A7
us = [f"q{i}" for i in range(15)]
o1, o2, o3 = S.orders("tx", us, 5), S.orders("tx", us, 5), S.orders("ty", us, 5)
check("A7 orders reproducible, differ between orders and between tasks, each a permutation",
      o1 == o2 and o1 != o3 and len({tuple(o) for o in o1}) == 5 and all(sorted(o) == sorted(us) for o in o1))

# A8
cnt = __import__("collections").Counter
r = {"kind": "argmin", "candidates": ["alpha", "bravo", "charlie"], "scope": ("all",)}
ra = {"kind": "argmax", "candidates": ["alpha", "bravo", "charlie"], "scope": ("all",)}
ln8 = [("1", "a"), ("2", "b"), ("3", "c"), ("4", "d"), ("5", "e")]
lab8 = {"a": "alpha", "b": "alpha", "c": "bravo", "d": "bravo", "e": "charlie"}
rule9 = {"kind": "count_one", "candidates": ["alpha"], "scope": ("all",)}
t9 = {"id": "t9", "rule": rule9, "lines": [(None, str(i), "q") for i in range(25)]}
t9["gold"] = sra.answer_of(rule9, [(u, "alpha") for _, u, _ in t9["lines"]])
seq9 = {"q": ["alpha"] * 10 + [None] * 10}
a9, n9, ex9 = S.b_all(t9, seq9, OPS)
used9 = [seq9["q"][m % 20] for m in range(25)]   # the m-th line takes reply m (cyclic beyond 20)
gsum = S.summarise(S.simulate(tasks, gseqs, OPS, n_orders=5))
rep = S.report(gsum, "synthetic")
check("A8 helpers: reply order, binomial p, safe, pair, important with ties, B-all cycling, missing reply refused, "
      "summary and report",
      len(S.REPLY_ORDER) == 20 and len(set(S.REPLY_ORDER)) == 20 and S.REPLY_ORDER[:5] == [(0, 1001), (1, 1001),
                                                                                         (2, 1001), (3, 1001), (0, 1002)]
      and abs(S.binom_one_sided(3, 3) - 1 / 8) < 1e-15 and S.binom_one_sided(0, 0) == 1.0
      and abs(S.binom_one_sided(2, 4) - 11 / 16) < 1e-15
      and S.safe({"kind": "compare_two", "candidates": ["alpha", "bravo"]}, cnt(alpha=5, bravo=1), 3)
      and not S.safe({"kind": "compare_two", "candidates": ["alpha", "bravo"]}, cnt(alpha=5, bravo=1), 4)
      and S.safe(r, cnt(alpha=1, bravo=5, charlie=6), 3) and not S.safe(r, cnt(alpha=1, bravo=4, charlie=6), 3)
      and S.pair(r, cnt(alpha=4, bravo=1, charlie=2)) == ("bravo", "charlie")
      and S.pair(ra, cnt(alpha=4, bravo=1, charlie=2)) == ("alpha", "charlie")
      and S.important(ra, lab8, ln8) == ["a", "b", "c", "d"] and S.important(r, lab8, ln8) == ["a", "b", "c", "d", "e"]
      and S.important(r, {**lab8, "f": "alpha"}, ln8 + [("6", "f")]) == ["c", "d", "e"]
      and n9 == 25 and ex9["cycled"] == 5 and a9 == str(used9.count("alpha")) and a9 != t9["gold"]
      and fails(lambda: S.reply_seqs({("u", 0, 1001): "alpha"}, ["u"]), S.Fail)
      and all(rows["B-all"]["asks_vs_ball"] == 1.0 for rows in gsum.values())
      and all(r_["correct_pct"] == 100.0 for rows in gsum.values() for n_, r_ in rows.items()
              if n_.split()[0] in ("B-all", "P0", "P1", "P3"))
      and "comparison | P4 a=0.2 n0=20 k=2 |" in rep and "count_one | P3 k=4 |" in rep
      and S.calls(0) == 0 and S.calls(10) == 1 and S.calls(11) == 2)

bad = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
