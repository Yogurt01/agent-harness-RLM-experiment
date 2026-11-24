"""Tests of tools/aac_analysis.py on SYNTHETIC data only (no shard, no trajectory, no reply, no K score of the real
units). Uses the pinned helper modules for the task rules (subcall_repeat_analysis), the errors-only answer
(label_check_analysis), whole-run and pair effects (margin_gold_analysis, csc_analysis).

Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_aac_analysis.py
"""
import importlib.machinery, importlib.util, itertools, os, random, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS, NAMES = [], []


def check(name, ok):
    NAMES.append(name)
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name):
    loader = importlib.machinery.SourceFileLoader(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


A = load("aac_analysis")
sra, lca, mg, csc = load("subcall_repeat_analysis"), load("label_check_analysis"), load("margin_gold_analysis"), \
    load("csc_analysis")
LABS = [f"lab{i}" for i in range(6)]


def item(key, kind, cand, gold_lines, parsed, users=None):
    """gold_lines: [gold label] per line (question q<i>); parsed: {i: parsed label or None} for the asked lines."""
    rule = {"kind": kind, "candidates": cand, "scope": ("all",), "reason": ""}
    gl = [(None, (users or {}).get(i, "1"), f"{key}-q{i}", g) for i, g in enumerate(gold_lines)]
    g_ans = sra.answer_of(rule, [(u, lab) for _, u, _, lab in gl])
    pr = {f"{key}-q{i}": p for i, p in parsed.items()}
    return {"key": key, "kind": kind, "rule": rule, "gl": gl, "g_ans": g_ans, "pr": pr,
            "uid": {q: "u-" + q for _, _, q, _ in gl}, "gold_of": {q: lab for _, _, q, lab in gl}}


def kkt_ok(Amat, o, t, tol=1e-6):
    """Optimality of t for min ||A t - o||^2, t >= 0, sum t = sum o: gradient g; some lambda with g_i = -lambda on the
    support and g_i >= -lambda off it."""
    r = [sum(Amat[j][i] * t[i] for i in range(6)) - o[j] for j in range(6)]
    g = [2 * sum(Amat[j][i] * r[j] for j in range(6)) for i in range(6)]
    sup = [i for i in range(6) if t[i] > 1e-9]
    lam = -sum(g[i] for i in sup) / len(sup)
    return (abs(sum(t) - sum(o)) < tol and min(t) >= -1e-12 and all(abs(g[i] + lam) < tol for i in sup)
            and all(g[i] + lam >= -tol for i in range(6) if i not in sup))


def brute(lines, rule):
    """Exact risk and contributions by enumerating every labelling (small n only)."""
    labs = LABS
    obs = sra.answer_of(rule, [(None, l) for _, l in lines])

    def risk(fixed):
        tot = 0.0
        choices = [[l] if i == fixed else labs for i, (_, l) in enumerate(lines)]
        for combo in itertools.product(*choices):
            p = 1.0
            for i, c in enumerate(combo):
                if i != fixed:
                    p *= lines[i][0][c]
            tot += p * (sra.answer_of(rule, [(None, c) for c in combo]) != obs)
        return tot
    r = risk(None)
    return r, [r - risk(i) for i in range(len(lines))]


def rand_dist(rng):
    w = [rng.random() ** 3 for _ in LABS]
    s = sum(w)
    return {l: x / s for l, x in zip(LABS, w)}


def main():
    rng = random.Random(7)
    # ------------------------------------------------ T1-T4: the constrained least squares and the matrix
    I = [[float(i == j) for i in range(6)] for j in range(6)]
    o = [5, 0, 3, 0, 1, 2]
    check("T1 identity matrix: the corrected counts equal the observed counts", A.nnls_sum(I, o) == [float(x) for x in o])
    M = [[0.0] * 6 for _ in range(6)]
    for i in range(6):
        for j in range(6):
            M[j][i] = 0.7 if i == j else 0.06
    true = [10, 4, 0, 6, 0, 0]
    obs = [sum(M[j][i] * true[i] for i in range(6)) for j in range(6)]
    t = A.nnls_sum(M, obs)
    check("T2 an exact mixture is recovered (max error < 1e-9)", max(abs(a - b) for a, b in zip(t, true)) < 1e-9)
    ok = True
    for _ in range(300):
        Mr = [[0.0] * 6 for _ in range(6)]
        for i in range(6):
            col = [rng.random() + (3 if j == i else 0) for j in range(6)]
            s = sum(col)
            for j in range(6):
                Mr[j][i] = col[j] / s
        orand = [rng.randint(0, 9) for _ in range(6)]
        tt = A.nnls_sum(Mr, orand)
        ok &= tt is not None and kkt_ok(Mr, orand, tt)
    check("T3 300 random matrices and counts: every solution is optimal (KKT), >= 0, with the observed total", ok)
    pc = {"u1": {("lab0", "lab0"): 3, ("lab0", "lab1"): 1}, "u2": {("lab2", "lab2"): 2}}
    Am = A.matrix(pc, ["u1", "u2"], LABS)
    check("T4 add-one smoothing: every column of A sums to 1; A[lab1][lab0] = (1 + 1) / (4 + 6); an unseen row is uniform",
          all(abs(sum(Am[j][i] for j in range(6)) - 1) < 1e-12 for i in range(6)) and abs(Am[1][0] - 0.2) < 1e-12
          and all(abs(Am[j][5] - 1 / 6) < 1e-12 for j in range(6)))

    # ------------------------------------------------ T5-T7: C1 on synthetic runs
    # compare_two lab0 vs lab1: gold 300 lab0 and 250 lab1; the sub-model reads 100 lab0 lines as lab1, so the observed
    # comparison flips; a second run without errors (gold 30 vs 20) must stay right after the correction (large counts,
    # so that the add-one smoothing is small, as with the real matrix)
    gold = ["lab0"] * 300 + ["lab1"] * 250
    parsed = {i: ("lab1" if i < 100 else g) for i, g in enumerate(gold)}
    it_fix = item("r1", "compare_two", ["lab0", "lab1"], gold, parsed)
    gold2 = ["lab0"] * 30 + ["lab1"] * 20
    it_ok = item("r2", "compare_two", ["lab0", "lab1"], gold2, {i: g for i, g in enumerate(gold2)})
    items = [it_fix, it_ok]
    pcs, runs = A.c1_prepare(sra, items, LABS)
    allu = sorted({u for it in items for u in it["uid"].values()})
    by = A.c1_effect(lca, sra, runs, A.matrix(pcs, sorted(it_fix["uid"].values()), LABS), LABS)
    tot = A.total(by)
    check(f"T5 C1 with the matrix of the erring run's questions: that run is fixed and the clean run is not broken "
          f"({tot})", tot["fixed"] == 1 and tot["broken"] == 0)
    byI = A.c1_effect(lca, sra, runs, I, LABS)
    check("T6 C1 with the identity matrix reproduces the errors-only answer (nothing fixed or broken)",
          A.total(byI)["fixed"] == 0 and A.total(byI)["broken"] == 0)
    res, extra = A.c1_all(lca, sra, items, allu, LABS, draws=3, m_grid=(5, 200, len(allu)))
    same = all(res[len(allu)][d][0] == res[len(allu)][0][0] for d in range(3))
    lines, mean = A.c1_lines(res, extra, 3)
    check(f"T7 C1 report: nested draws, the all-questions point is the same in every draw, the decision line follows the "
          f"threshold (mean net {mean:.2f} -> STOP)", same and "DECISION STOP" in lines[-1] and mean < A.NET_MIN)

    # ------------------------------------------------ T7b-T7d: substitution of the checked questions; the D-1 rule
    wrong_units = frozenset(it_fix["uid"][f"r1-q{i}"] for i in range(100))
    by_s = A.c1_effect(lca, sra, runs, I, LABS, wrong_units)
    by_n = A.c1_effect(lca, sra, runs, I, LABS, frozenset())
    _, obs1, _ = runs[0]
    check("T7b C1 substitution: with the identity matrix, checking the 100 wrongly labelled questions of the erring run "
          "fixes it (their lines take the gold label and leave the corrected counts); checking nothing changes nothing",
          A.total(by_s)["fixed"] == 1 and A.total(by_s)["broken"] == 0 and A.total(by_n)["fixed"] == 0
          and sum(u in wrong_units for u, _, _ in obs1) == 100)
    pc_one = A.matrix(pcs, sorted(wrong_units)[:1], LABS)
    pc_all = A.matrix(pcs, sorted(wrong_units), LABS)
    full = len(allu)
    check(f"T7c C1 matrix from the checked questions only (one checked question: A[lab1][lab0] = {pc_one[1][0]:.3f}; 100: "
          f"{pc_all[1][0]:.3f}); with every question checked every run equals gold (fixed {res[full][0][0]['fixed']}, "
          f"broken {res[full][0][0]['broken']}) and the pairs replaced equal all pairs; the cost is m questions",
          abs(pc_one[1][0] - 2 / 7) < 1e-12 and abs(pc_all[1][0] - 101 / 106) < 1e-12
          and res[full][0][0] == {"fixed": 1, "broken": 0, "changed": 1}
          and extra["covered"][full][0] == sum(len(it["pr"]) for it in items) and extra["covered"][5][0] == 5)
    d_go = A.c1_decide([15] * 960 + [-1] * 40)
    d_p5 = A.c1_decide([20] * 940 + [-1] * 60)
    d_lo = A.c1_decide([13] * 1000)
    check(f"T7d C1 rule D-1: mean >= 14 and 5th percentile >= 0 -> GO {d_go}; mean >= 14 but 5th percentile < 0 -> STOP "
          f"{d_p5}; mean < 14 -> STOP {d_lo}", d_go[2] and not d_p5[2] and d_p5[0] >= 14 and not d_lo[2])
    nets = [15] * 960 + [-1] * 40
    e_go = A.c1_decide(nets, [1] * 1000)
    e_m0 = A.c1_decide(nets, [0] * 1000)
    e_p5 = A.c1_decide(nets, [3] * 940 + [-1] * 60)
    e_ii = A.c1_decide([20] * 940 + [-1] * 60, [2] * 1000)
    check(f"T7e C1 amended rule (iii): (i) and (ii) met and d > 0 throughout -> GO {e_go[2]}; (i) and (ii) met but mean d "
          f"= 0 -> STOP {e_m0[2]}; (i) and (ii) met, mean d {e_p5[3]:.2f} > 0 but 5th percentile of d {e_p5[4]} < 0 -> STOP "
          f"{e_p5[2]}; (i) and (iii) met but (ii) not -> STOP {e_ii[2]}",
          e_go[2] and not e_m0[2] and not e_p5[2] and e_p5[3] > 0 and not e_ii[2] and e_ii[3] > 0)
    check("T7f C1 report: the d line and the three conditions in the decision line",
          any(l.startswith("C1: d = net(C1) - net(substitution only)") for l in lines) and "(iii) mean d" in lines[-1])

    # ------------------------------------------------ T8-T10: B1 risks and contributions against brute force
    ok1 = ok2 = True
    for _ in range(4):
        ln = [(rand_dist(rng), rng.choice(LABS)) for _ in range(5)]
        r, cs = A.b1_count_one(ln, "lab0")
        rb, cb = brute(ln, {"kind": "count_one", "candidates": ["lab0"], "scope": ("all",)})
        ok1 &= abs(r - rb) < 1e-9 and max(abs(x - y) for x, y in zip(cs, cb)) < 1e-9
        r, cs = A.b1_compare_two(ln, "lab0", "lab1")
        rb, cb = brute(ln, {"kind": "compare_two", "candidates": ["lab0", "lab1"], "scope": ("all",)})
        ok2 &= abs(r - rb) < 1e-9 and max(abs(x - y) for x, y in zip(cs, cb)) < 1e-9
    check("T8 count_one: exact risk and per-line contributions equal brute-force enumeration (4 random runs, 5 lines)", ok1)
    check("T9 compare_two: exact risk and contributions equal brute force (4 random runs, 5 lines)", ok2)
    ln = [(rand_dist(rng), rng.choice(LABS)) for _ in range(5)]
    r, cs = A.b1_arg(ln, "argmax", ["lab0", "lab1", "lab2"], "seed-x", draws=20000)
    rb, cb = brute(ln, {"kind": "argmax", "candidates": ["lab0", "lab1", "lab2"], "scope": ("all",)})
    r2, _ = A.b1_arg(ln, "argmax", ["lab0", "lab1", "lab2"], "seed-x", draws=20000)
    check(f"T10 argmax Monte Carlo: risk {r:.3f} against exact {rb:.3f} (within 0.02), contributions within 0.03, "
          f"same seed same result", abs(r - rb) < 0.02 and max(abs(x - y) for x, y in zip(cs, cb)) < 0.03 and r == r2)

    # ------------------------------------------------ T11-T13: B1 order, decision and report
    # three runs: compare_two with a near tie (high risk), count_one far from risk, unparsable lines
    g2 = ["lab0"] * 10 + ["lab1"] * 9 + ["lab2"] * 5
    p2 = {i: g for i, g in enumerate(g2)}
    p2[0] = "lab1"  # one wrong label flips the comparison: the run differs from gold
    p2[23] = None
    it_a = item("ra", "compare_two", ["lab0", "lab1"], g2, p2)
    it_b = item("rb", "count_one", ["lab3"], ["lab3"] * 5 + ["lab4"] * 5, {i: ("lab3" if i < 5 else "lab4") for i in range(10)})
    its = [it_a, it_b]
    tab = {}
    for it in its:
        for q in it["pr"]:
            g = it["gold_of"][q]
            tab[it["uid"][q]] = {"p": {l: (0.55 if l == g else 0.09) for l in LABS}}
    tab[it_a["uid"]["ra-q0"]]["p"] = {l: (0.5 if l in ("lab0", "lab1") else 0.0) for l in LABS}
    contrib, risks = A.b1_scores(sra, its, tab)
    pairs = A.b1_order(csc, its, contrib)
    first = pairs[0]
    unp = [i for i, p in enumerate(pairs) if p[1] == "ra-q23"][0]
    cvals = [contrib.get((p[0], p[1]), 0.0) for p in pairs]
    check(f"T11 B1 order: contributions non-increasing along the order (first {cvals[0]:.3f}, the line whose K "
          f"distribution is split between the two candidates); the unparsable line has no contribution and comes after "
          f"every one above 0; run risks {risks['ra']:.3f} / {risks['rb']:.3f}",
          all(a >= b for a, b in zip(cvals, cvals[1:])) and first == ("ra", "ra-q0", it_a["uid"]["ra-q0"])
          and contrib.get(("ra", "ra-q23")) is None and all(v <= 1e-12 for v in cvals[unp:]))
    runs_w = csc.whole_runs(lca, sra, mg, its)
    bl, s = A.b1_lines(mg, lca, sra, csc, its, pairs, risks, runs_w, contrib)
    check(f"T12 B1 report: fixed {s['fixed']} after the first check of the near-tie run; the decision line follows the "
          f"threshold (net {s['net']} < 14 -> STOP)", s["fixed"] >= 1 and "DECISION STOP" in bl[-1]
          and s["curve"][0][0] == 1)
    check(f"T12b B1 amended rule: net 15 > W 95th percentile 14 -> GO {A.b1_decide(15, 14)}; net 15 = W 95th percentile "
          f"-> STOP {A.b1_decide(15, 15)}; net 20 below W 95th percentile 22 -> STOP {A.b1_decide(20, 22)}; net 13 -> "
          f"STOP {A.b1_decide(13, 5)}; the decision line states both conditions",
          A.b1_decide(15, 14) and not A.b1_decide(15, 15) and not A.b1_decide(20, 22) and not A.b1_decide(13, 5)
          and "(ii) net" in bl[-1] and "W's 95th percentile" in bl[-1])
    text = A.report(mg, lca, sra, csc, its, sorted({u for it in its for u in it["uid"].values()}), LABS, tab, draws=3)
    check("T13 report on synthetic runs: both decision lines, exactly two decisions, the limits line",
          text.count("DECISION") == 2 and "C1: DECISION" in text and "B1: DECISION" in text and "Limits:" in text)

    # ------------------------------------------------ T14-T15: guards
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "x.txt")
        open(out, "w").write("x")
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "aac_analysis.py"), "--shards", "none",
                            "--out", out], capture_output=True, text=True)
        bad = os.path.join(d, "scores.jsonl")
        open(bad, "w").write("{}\n")
        p2 = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "aac_analysis.py"), "--shards", "none",
                             "--scores", bad, "--out", os.path.join(d, "y.txt")], capture_output=True, text=True)
    check("T14 run-once guard: an existing --out is refused (exit 2)", p.returncode == 2 and "runs once" in p.stderr)
    check("T15 a K scores file other than the recorded one is refused before any input is read (exit 2, nothing written)",
          p2.returncode == 2 and "K scores file differs" in p2.stderr)

    # ------------------------------------------------ T16: timing on a synthetic set of the real size
    big = []
    for r in range(50):
        kind = ["count_one", "compare_two", "argmax", "argmin"][0 if r < 16 else 1 if r < 45 else 2 if r < 47 else 3]
        cand = ["lab0"] if kind == "count_one" else ["lab0", "lab1"] if kind == "compare_two" else ["lab0", "lab1", "lab2"]
        g = [rng.choice(LABS) for _ in range(380)]
        par = {i: (gg if rng.random() < .75 else rng.choice(LABS)) for i, gg in enumerate(g) if rng.random() < .5}
        big.append(item(f"b{r}", kind, cand, g, par))
    t0 = time.time()
    _, runs_b = A.c1_prepare(sra, big, LABS)
    allb = sorted({u for it in big for u in it["uid"].values()})
    for d in range(3):
        order = sorted(allb, key=lambda u: A.sha(f"x{d}{u}"))
        A.c1_effect(lca, sra, runs_b, A.matrix(A.c1_prepare(sra, big, LABS)[0], order[:200], LABS), LABS)
    c1_s = (time.time() - t0) / 3
    tabb = {u: {"p": rand_dist(rng)} for u in allb}
    t0 = time.time()
    A.b1_scores(sra, big, tabb)
    b1_s = time.time() - t0
    est = c1_s * A.DRAWS * (len(A.M_GRID) - 1) + b1_s
    print(f"INFO timing on 50 synthetic runs (about 190 asked lines each): C1 {c1_s:.2f} s per draw and m; B1 {b1_s:.1f} s; "
          f"full analysis about {est / 60:.0f} min")
    check("T16 the full analysis fits in 4 hours on this machine (estimate from synthetic data of the real size)",
          est < 4 * 3600)
    print(f"{'ALL PASS' if not FAILS else 'FAILED: ' + str(len(FAILS))} ({len(NAMES) - len(FAILS)} / {len(NAMES)})")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
