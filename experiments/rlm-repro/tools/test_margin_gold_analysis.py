"""Tests of tools/margin_gold_analysis.py on synthetic tasks (no dataset text), with the real helper modules
(label_check_analysis.errors_only_answer, subcall_repeat_analysis.k_min / answer_of / in_scope / relevant). Run:
env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_margin_gold_analysis.py (from experiments/rlm-repro/)."""
import importlib.machinery, importlib.util, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


mg = load("margin_gold_analysis", os.path.join(HERE, "margin_gold_analysis.py"))
lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
A, B, C, O = "alpha", "bravo", "charlie", "other"
results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")


def task(kind, cands, golds, runs, prefix):
    rule = {"kind": kind, "candidates": cands, "scope": ("all",), "reason": ""}
    gl = [(None, "1", f"{prefix}{i}", g) for i, g in enumerate(golds)]
    g_ans = sra.answer_of(rule, [(u, lab) for _, u, _, lab in gl])
    pr_runs = [(f"{prefix}|{s}", {f"{prefix}{i}": lab for i, lab in pr.items()}) for s, pr in runs]
    return (kind, rule, gl, g_ans, pr_runs, {f"{prefix}{i}": f"u{prefix}{i}" for i in range(len(golds))})


# compare_two: gold alpha 3, bravo 2 -> "more common than"
T_cmp = task("compare_two", [A, B], [A, A, A, B, B, O], [
    (1, {0: B, 3: B}),                       # one alpha read as bravo: 2 vs 3, differs; observed 0 vs 2 -> k 1
    (2, {0: A, 1: A, 2: A, 3: B, 4: B, 5: O}),  # all right; observed 3 vs 2 -> k 1
    (3, {5: B}),                             # other read as bravo: 3 vs 3, differs
    (4, {0: O, 5: A}),                       # offsetting errors: alpha->other and other->alpha, answer right
    (5, {}),                                 # no single-question label: not a run of the answer level
], "c")
# count_one: gold alpha 2
T_cnt = task("count_one", [A], [A, A, O], [(1, {0: O})], "n")
# argmax over 3 candidates: gold alpha 4, bravo 1, charlie 1 -> alpha
T_max = task("argmax", [A, B, C], [A, A, A, A, B, C], [
    (1, {0: B, 1: B}),                       # alpha 2, bravo 3: differs; observed gap 2 -> k 1
    (2, {0: A, 1: A, 2: A, 3: A, 4: B, 5: C}),  # right; observed gap 3 -> k 2
], "m")
TQ = [T_cmp, T_cnt, T_max]
items = mg.items_of(TQ)
key = {it["key"]: it for it in items}

check("T1 runs without labels are left out", len(items) == 7 and "c|5" not in key)
check("T2 observed margin k", [mg.observed_k(sra, key[k]) for k in ("c|1", "c|2", "n|1", "m|1", "m|2")] == [1, 1, 1, 1, 2])
check("T3 M2 selects only labels parsed as a candidate (misses not checked)",
      mg.select("M2", key["c|4"]) == {"c5"} and mg.select("M1", key["c|4"]) == {"c0", "c5"}
      and mg.select("M2", key["n|1"]) == set())
o1, o3 = [it["key"] for it in mg.order(sra, "M1", items)], [it["key"] for it in mg.order(sra, "M3", items)]
check("T4a M1 order: margin, then fewer labels", o1.index("m|2") == 6 and o1.index("c|3") < o1.index("c|2"))
check("T4b M3 puts count_one runs last", o3[-1] == "n|1" and sorted(o1) == sorted(o3))
check("T5a whole-run check fixes a differing run and never breaks",
      all(mg.effect(lca, sra, it, set(it["pr"])) == (0 if lca.errors_only_answer(sra, it["rule"], it["gl"], it["pr"],
          it["g_ans"]) else 1, 0) for it in items))
check("T5b partial check can break (offsetting errors)", mg.effect(lca, sra, key["c|4"], mg.select("M2", key["c|4"])) == (0, 1))
pts = [{"checks": c, "fixed": f, "broken": b, "kind": "compare_two", "dfix": df, "dbrk": 0, "dchk": dc}
       for c, f, b, df, dc in [(5, 1, 0, 1, 5), (9, 2, 0, 1, 4), (20, 3, 0, 1, 11)]]
s = mg.summary(pts, budget=10, net_min=3)
check("T6 budget stops at the first run that does not fit", s["runs"] == 2 and s["checks"] == 9 and s["net"] == 2
      and s["decision"] == "STOP" and s["checks_to_net_min"] == 20 and s["by_kind"]["compare_two"]["fixed"] == 2)
check("T6b GO at the threshold", mg.summary(pts, budget=20, net_min=3)["decision"] == "GO")
check("T7a O checks only relevant wrong labels on in-scope lines",
      mg.oracle_wrong(sra, key["c|1"]) == {"c0"} and mg.oracle_wrong(sra, key["c|3"]) == {"c5"}
      and mg.oracle_wrong(sra, key["c|4"]) == {"c0", "c5"})
oc = mg.oracle_curve(lca, sra, items)
check("T7b O fixes every differing run, cheapest first, no break",
      [p["fixed"] for p in oc] == [1, 2, 3, 4] and oc[-1]["broken"] == 0 and oc[-1]["checks"] == 1 + 1 + 1 + 2)
n_all = sum(len(it["pr"]) for it in items)
r_all, r_0 = mg.random_effect(lca, sra, items, n_all), mg.random_effect(lca, sra, items, 0)
check("T8 random control: all labels = every differing run fixed; none = nothing",
      (r_all["fixed"], r_all["broken"], r_0["fixed"], r_0["broken"]) == (4, 0, 0, 0)
      and mg.random_effect(lca, sra, items, 3) == mg.random_effect(lca, sra, items, 3))
text, res = mg.analyse(lca, sra, TQ, budget=100, net_min=1)
text2, res2 = mg.analyse(lca, sra, TQ, budget=100, net_min=10)
check("T9 the M1 decision allows GO and STOP", res["M1"][1]["decision"] == "GO" and res2["M1"][1]["decision"] == "STOP"
      and "M1: DECISION GO (primary rule" in text and "M1: DECISION STOP (primary rule" in text2)
check("T9b only M1 decides; M2 and M3 are descriptive", mg.PRIMARY == "M1" and text.count("DECISION") == 1
      and text2.count("DECISION") == 1 and "M2: descriptive, no decision" in text
      and "M3: descriptive, no decision" in text)
s1, r1 = res["M1"][1], mg.random_effect(lca, sra, items, res["M1"][1]["checks"])
check("T9c M1 against R at the same checks is printed",
      f"M1 fixed {s1['fixed']}, broken {s1['broken']}, net {s1['net']}; R fixed {r1['fixed']}, broken {r1['broken']}, "
      f"net {r1['net']} ({s1['checks']} checks each)" in text)
check("T10 output has no label name or question", sra.output_scan(text, {A, B, C, O}, {"c0", "n0", "m0"}) == (0, 0))


def fails(f):
    try:
        f()
    except mg.Fail:
        return True
    return False


check("T11 self-check stops when the recorded counts are not reproduced", fails(lambda: mg.self_check(lca, sra, TQ)))
check("T12 unexpected task kind stops", fails(lambda: mg.items_of([("two_user",) + T_cnt[1:]])))
with tempfile.NamedTemporaryFile() as tmp:
    check("T13 an existing --out stops the run (runs once)", mg.main(["--shards", "x", "--out", tmp.name]) == 2)

bad = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
