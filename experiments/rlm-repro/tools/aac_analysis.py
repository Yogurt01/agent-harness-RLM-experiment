"""Aggregate-aware correction (family "aggregate-aware correction"; PROPOSED 2026-11-25; offline, no GPU;
docs/gap1-go-stop-rules.md, "Aggregate-aware correction"). Two primary rules of two method directions, each with its own
decision; a gold checker; no statistical test.

Units and answer level (as the label-check pilot, the margin-targeted gold checks and "checker strength and
confidence"): the 50 S1 depth-1 runs (Step A, Qwen3-4B, trec_coarse 16K) with at least one single-question label; the
errors-only answer of commit 822da80 (in-scope lines: the run's parsed label where it asked the line's question with a
parsable reply, the gold label elsewhere) is the reference; 32 runs differ from gold. A run is FIXED if its answer
after the rule equals the gold answer and the errors-only answer did not, BROKEN in the opposite case.

C1 (direction (c), primary rule of that direction): gold checks of m questions plus count correction with a
confusion matrix.
  - Draw d (d = 0..999): the 747 questions (units) ordered by sha256(SALT_C1, d, unit); the first m are checked by gold
    (cost: m checks; one gold label per question, used in every run that asked it). Draws are nested across m.
  - Substitution: in every run, the label of a checked question is replaced by its gold label.
  - Confusion matrix from the checked questions: over every (run, question) pair of the 50 runs whose question was
    checked and whose parsed label exists, C[i][j] = pairs with gold label i and parsed label j (6 x 6, the sorted label
    set). Smoothing: add one to every cell; M[j | i] = (C[i][j] + 1) / (sum_j C[i][j] + 6).
  - Correction of the remaining lines, per run: o = counts of the parsed labels over the in-scope lines it asked with a
    parsable label whose question was NOT checked (n = their number). Estimated true counts t = argmin ||A t - o||^2
    subject to t >= 0 and sum(t) = n, with A[j][i] = M[j | i] (exact: the equality-constrained least-squares solution on
    every support of the 6 labels, the feasible one with the smallest residual; ties to the earlier support in a fixed
    order).
  - Corrected count of a label = t + the gold labels of the checked lines + the gold labels of the other in-scope lines
    (not asked, or asked without a parsable reply: exactly as in the errors-only answer). Each corrected count is
    rounded to the nearest integer (halves up); the task's rule (tools/subcall_repeat_analysis.answer_of) then gives
    the answer: count_one the rounded count; compare_two the comparison of the two rounded counts; argmax / argmin the
    unique top candidate (a tie gives no answer, which is wrong).
  - GO iff, over the 1,000 draws at m = M_C1 = 200: (i) the mean of (fixed - broken) is >= NET_MIN = 14; (ii) its 5th
    percentile (nearest rank: the 50th smallest of 1,000) is >= 0; (iii) for d = net(C1) - net(substitution only, the
    same m questions, no correction) per draw, the mean of d is > 0 and its 5th percentile is >= 0 (amendment of
    2026-11-25: the GO must come from the matrix correction, not only from the gold labels of the m questions); else
    STOP.
  - Descriptive: the same for m in (50, 100, 200, 400, 747) (747: every question checked, so every line is gold);
    5th / 50th / 95th percentiles of the net; by task kind at m = 200; runs whose result changed; the mean number of
    (run, question) pairs whose label the m checks replace; at m = 200 the substitution alone (no correction); the
    correction alone with the matrix of all 747 questions (no substitution; the "true matrix" bound).
B1 (direction (b), primary rule of that direction): checks targeted by the risk that the observed answer flips.
  - K-direct probabilities (the 747 units of "checker strength and confidence", outputs/labelcheck/csc/labelcheck/
    k_scores.jsonl, softmax over the 6 labels; tools/csc_analysis.k_table).
  - Observed lines of a run: the in-scope lines it asked with a parsable label (as M1's observed margin). Model: the
    label of each observed line is drawn independently from K's distribution of its question; the observed answer is
    the task's rule on the observed labels. Risk R(run) = P(the rule's answer on the drawn labels != the observed
    answer). Exact for count_one (Poisson-binomial count) and compare_two (distribution of the difference); Monte Carlo
    for argmax / argmin (MC_DRAWS samples, random.Random seeded by sha256(SALT_MC, run)).
  - Contribution of an observed line: R(run) - R(run with that line fixed at its observed label), computed exactly as
    above (argmax / argmin: the same samples with that line replaced). Lines that are not observed (out of scope, or
    without a parsable label) contribute 0.
  - Order: every (run, question) pair of the 50 runs (9,251) by contribution, largest first, ties by
    sha256(SALT_B1, run, unit). The first 3,066 pairs (BUDGET, the checks of G-named) get their gold label.
  - GO iff (i) fixed - broken >= 14 at 3,066 checks and (ii) that net is above the 95th percentile of W (whole runs in
    random order, 1,000 draws; tools/csc_analysis.w_dist) at the same checks (amendment of 2026-11-25: the GO must come
    from the choice of labels, unlike M1's); else STOP.
  - Descriptive: the curve on a grid, the checks needed for net >= 14 on the full order, by kind at the budget, R
    (random pairs, tools/margin_gold_analysis.random_effect) and W (whole runs in random order, 1,000 draws;
    tools/csc_analysis.w_at / w_dist) at the same checks.
Inputs and self-checks (stop on failure, exit 2, nothing written): pinned tools; the units and spec of the label-check
pilot (tools/labelcheck_prepare.build); the K scores file has the recorded sha256 and 747 valid rows; reproduced: the
recorded errors-only counts, the pilot's G results, M1 of the margin-targeted gold checks (26 runs, 2,944 checks, 17
fixed, 0 broken) and K1 of "checker strength and confidence" (3,066 checks, 10 fixed, 1 broken).
Output: aggregates only (scanned for label names and questions; a hit stops the script). Runs once: --out must not
exist.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/aac_analysis.py --shards '<scratch>/shards19/data/*.parquet' \\
      --out outputs/aac_analysis.txt
  --self-check-only: inputs and self-checks only (nothing written).
Exit codes: 0 done; 2 input or self-check error.
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, math, os, random, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
NET_MIN, BUDGET, M_C1, DRAWS, MC_DRAWS = 14, 3066, 200, 1000, 10000
M_GRID = (50, 100, 200, 400, 747)
SALT_C1, SALT_B1, SALT_MC = "aac C1 draw", "aac B1 order", "aac B1 mc"
KINDS = ("argmax", "argmin", "compare_two", "count_one")
GRID = (500, 1000, 1500, 2000, 2500, 3000, BUDGET, 4000, 5000, 6000, 7000, 8000, 9000)
SCORES = os.path.join(ROOT, "outputs", "labelcheck", "csc", "labelcheck", "k_scores.jsonl")
SCORES_SHA = "a613ef13b96c920caa71679f5cee7c2c2ec01a561337e920a85f16eecf13e563"  # BACKUP_MANIFEST.txt
RECORDED_K1 = {"checks": 3066, "fixed": 10, "broken": 1}  # outputs/csc_analysis.txt, line 17
PINNED = {"label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
          "margin_gold_analysis.py": "5d8cfd4e964ea82e2a876acf2d61dc4782d8d887f827e8e84686313ba0dd949e",
          "labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
          "subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
          "strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
          "csc_analysis.py": "2ced7123708cf5628306c11aa09bb1299ce4ac3a5b2be13aef52a8f16e8f8b59",
          "csc_prepare.py": "50ffaaf3e1c8df093d07dadee43265e72508acbfe206248a03c16131bd9e02b2"}
STATUS = ("Aggregate-aware correction (family \"aggregate-aware correction\"): offline, gold checker, the 50 S1 depth-1 "
          "runs; the answer level is the errors-only upper bound, not a run score; two primary rules (C1, direction (c); "
          "B1, direction (b)), each with its own decision.")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


# ---------------------------------------------------------------- shared
def observed(sra, it):
    """In-scope lines the run asked with a parsable label: [(question, parsed label)] in line order."""
    return [(q, it["pr"][q]) for d, u, q, _ in it["gl"] if sra.in_scope(it["rule"], d, u) and it["pr"].get(q) is not None]


def other_gold(sra, it):
    """Gold labels of the other in-scope lines (not asked, or asked without a parsable label)."""
    return Counter(lab for d, u, q, lab in it["gl"] if sra.in_scope(it["rule"], d, u) and it["pr"].get(q) is None)


def answer_from_counts(sra, rule, counts):
    lines = [(None, lab) for lab, n in counts.items() for _ in range(int(n))]
    return sra.answer_of(rule, lines)


def baseline(lca, sra, it):
    return lca.errors_only_answer(sra, it["rule"], it["gl"], it["pr"], it["g_ans"])


# ---------------------------------------------------------------- C1
def solve(mat, rhs):
    """Gaussian elimination with partial pivoting; None if singular."""
    n = len(mat)
    a = [row[:] + [rhs[i]] for i, row in enumerate(mat)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[p][c]) < 1e-12:
            return None
        a[c], a[p] = a[p], a[c]
        for r in range(c + 1, n):
            f = a[r][c] / a[c][c]
            if f:
                for k in range(c, n + 1):
                    a[r][k] -= f * a[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (a[r][n] - sum(a[r][k] * x[k] for k in range(r + 1, n))) / a[r][r]
    return x


SUPPORTS = sorted((tuple(i for i in range(6) if s >> i & 1) for s in range(1, 64)), key=lambda s: (-len(s), s))


def nnls_sum(A, o):
    """argmin ||A t - o||^2, t >= 0, sum t = sum o (A: 6 x 6 column-stochastic as a list of rows A[j][i])."""
    n = sum(o)
    if n == 0:
        return [0.0] * 6
    best, best_r = None, None
    for S in SUPPORTS:
        k = len(S)
        G = [[sum(A[j][S[a]] * A[j][S[b]] for j in range(6)) for b in range(k)] for a in range(k)]
        h = [sum(A[j][S[a]] * o[j] for j in range(6)) for a in range(k)]
        kkt = [[2 * G[a][b] for b in range(k)] + [1.0] for a in range(k)] + [[1.0] * k + [0.0]]
        sol = solve(kkt, [2 * x for x in h] + [float(n)])
        if sol is None or min(sol[:k]) < -1e-9:
            continue
        t = [0.0] * 6
        for a, i in enumerate(S):
            t[i] = max(0.0, sol[a])
        r = sum((sum(A[j][i] * t[i] for i in range(6)) - o[j]) ** 2 for j in range(6))
        if best_r is None or r < best_r - 1e-12:
            best, best_r = t, r
        if k == 6:  # the full support is feasible: it is the unconstrained optimum, nothing can be better
            break
    return best


def matrix(pair_counts, units, labels):
    """M[j | i] with add-one smoothing from the pairs of the given units; returned as A[j][i]."""
    C = [[0] * 6 for _ in range(6)]
    for u in units:
        for (g, p), n in pair_counts.get(u, {}).items():
            C[labels.index(g)][labels.index(p)] += n
    A = [[0.0] * 6 for _ in range(6)]
    for i in range(6):
        tot = sum(C[i]) + 6
        for j in range(6):
            A[j][i] = (C[i][j] + 1) / tot
    return A


def c1_prepare(sra, items, labels):
    """Pair counts per unit (for the matrix) and, per run, its observed lines (unit, parsed, gold) and the gold labels of
    its other in-scope lines."""
    pc = {}
    for it in items:
        for q, p in it["pr"].items():
            if p is not None:
                d = pc.setdefault(it["uid"][q], Counter())
                d[(it["gold_of"][q], p)] += 1
    runs = []
    for it in items:
        obs = [(it["uid"][q], p, it["gold_of"][q]) for q, p in observed(sra, it)]
        runs.append((it, obs, other_gold(sra, it)))
    return pc, runs


def c1_effect(lca, sra, runs, A, labels, checked=frozenset()):
    """Per kind: fixed, broken, changed. Lines of checked units take their gold label; the other observed lines are
    corrected with A."""
    out = {k: Counter() for k in KINDS}
    for it, obs, other in runs:
        known, rest = Counter(other), Counter()
        for u, p, g in obs:
            if u in checked:
                known[g] += 1
            else:
                rest[p] += 1
        t = nnls_sum(A, [rest[l] for l in labels])
        counts = {lab: math.floor(t[i] + known.get(lab, 0) + 0.5) for i, lab in enumerate(labels)}
        ans = answer_from_counts(sra, it["rule"], counts)
        before = baseline(lca, sra, it)
        after = ans is not None and ans == it["g_ans"]
        c = out[it["kind"]]
        c["fixed"] += (not before) and after
        c["broken"] += before and not after
        c["changed"] += before != after
    return out


def total(by):
    return {k: sum(by[x][k] for x in KINDS) for k in ("fixed", "broken", "changed")}


IDENTITY = [[float(i == j) for i in range(6)] for j in range(6)]


def c1_all(lca, sra, items, units, labels, draws=DRAWS, m_grid=M_GRID):
    """res[m] = [(totals, by kind) per draw]; plus the descriptive extras (substitution only at M_C1, pairs replaced,
    the correction alone with the all-gold matrix)."""
    pc, runs = c1_prepare(sra, items, labels)
    npairs = Counter(it["uid"][q] for it in items for q in it["pr"])
    res = {m: [] for m in m_grid}
    kinds = {k: Counter() for k in KINDS}
    sub_only, covered = [], {m: [] for m in m_grid}
    for d in range(draws):
        order = sorted(units, key=lambda u: sha(f"{SALT_C1}\x1f{d}\x1f{u}"))
        for m in m_grid:
            chk = frozenset(order[:m])
            covered[m].append(sum(npairs[u] for u in chk))
            if m >= len(units) and d > 0:
                res[m].append(res[m][0])  # every question checked: the same result in every draw
                continue
            by = c1_effect(lca, sra, runs, matrix(pc, order[:m], labels), labels, chk)
            res[m].append((total(by), by))
            if m == M_C1:
                for k in KINDS:
                    kinds[k].update(by[k])
                sub_only.append(total(c1_effect(lca, sra, runs, IDENTITY, labels, chk)))
    bound = total(c1_effect(lca, sra, runs, matrix(pc, units, labels), labels))
    return res, {"kinds": kinds, "sub_only": sub_only, "covered": covered, "bound": bound}


def c1_decide(nets, dvals=None):
    """Amended rule (2026-11-25): GO iff (i) mean net >= NET_MIN, (ii) 5th percentile of the net >= 0 and (iii) for
    d = net(C1) - net(substitution only) per draw, mean d > 0 and 5th percentile of d >= 0. Returns (mean, p05, go,
    mean d, p05 d)."""
    mean, p05 = sum(nets) / len(nets), pct(nets, .05)
    if dvals is None:
        return mean, p05, mean >= NET_MIN and p05 >= 0
    dm, dp = sum(dvals) / len(dvals), pct(dvals, .05)
    return mean, p05, mean >= NET_MIN and p05 >= 0 and dm > 0 and dp >= 0, dm, dp


def b1_decide(net, w_p95):
    """Amended rule (2026-11-25): GO iff net >= NET_MIN at the budget and net > the 95th percentile of W (whole runs in
    random order, 1,000 draws) at the same checks."""
    return net >= NET_MIN and net > w_p95


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, max(0, math.ceil(q * len(v)) - 1))]


# ---------------------------------------------------------------- B1
def pois_binom_prefix(ps):
    """Prefix distributions of sums of Bernoulli(ps[:i]) for i = 0..n."""
    out = [[1.0]]
    for a in ps:
        prev = out[-1]
        nxt = [0.0] * (len(prev) + 1)
        for k, v in enumerate(prev):
            nxt[k] += v * (1 - a)
            nxt[k + 1] += v * a
        out.append(nxt)
    return out


def b1_count_one(lines, c):
    """lines: [(dist, observed label)]; risk and per-line contributions (exact)."""
    ps = [d[c] for d, _ in lines]
    n_obs = sum(l == c for _, l in lines)
    pre = pois_binom_prefix(ps)
    suf = pois_binom_prefix(ps[::-1])[::-1]  # suf[i] = distribution of lines i..n-1
    full = pre[-1]
    risk = 1 - (full[n_obs] if n_obs < len(full) else 0.0)
    contrib = []
    for i, (_, l) in enumerate(lines):
        target = n_obs - (l == c)
        a, b = pre[i], suf[i + 1]
        p_eq = sum(a[k] * b[target - k] for k in range(len(a)) if 0 <= target - k < len(b))
        contrib.append(risk - (1 - p_eq))
    return risk, contrib


def tri_prefix(steps):
    """Prefix distributions (offset dicts as lists over -i..i) of sums of steps in {+1, -1, 0}."""
    out = [[1.0]]
    for up, dn in steps:
        prev = out[-1]
        nxt = [0.0] * (len(prev) + 2)
        for k, v in enumerate(prev):  # value k - (len(prev) - 1) // 2 -> index shift by 1
            nxt[k + 2] += v * up
            nxt[k] += v * dn
            nxt[k + 1] += v * (1 - up - dn)
        out.append(nxt)
    return out


def sign(x):
    return (x > 0) - (x < 0)


def b1_compare_two(lines, ca, cb):
    steps = [(d[ca], d[cb]) for d, _ in lines]
    d_obs = sum((l == ca) - (l == cb) for _, l in lines)
    s_obs = sign(d_obs)
    pre = tri_prefix(steps)
    suf = tri_prefix(steps[::-1])[::-1]
    full = pre[-1]
    off = (len(full) - 1) // 2
    risk = 1 - sum(v for k, v in enumerate(full) if sign(k - off) == s_obs)
    contrib = []
    for i, (_, l) in enumerate(lines):
        delta = (l == ca) - (l == cb)
        a, b = pre[i], suf[i + 1]
        oa, ob = (len(a) - 1) // 2, (len(b) - 1) // 2
        # cumulative of b over values
        cum = [0.0]
        for v in b:
            cum.append(cum[-1] + v)
        p_same = 0.0
        for k, va in enumerate(a):
            if not va:
                continue
            x = k - oa + delta  # D = x + y, y = j - ob
            if s_obs > 0:  # need y > -x  -> j > ob - x
                lo = max(0, ob - x + 1)
                p_same += va * (cum[len(b)] - cum[min(lo, len(b))])
            elif s_obs < 0:  # need y < -x -> j < ob - x
                hi = min(len(b), max(0, ob - x))
                p_same += va * cum[hi]
            else:  # y == -x
                j = ob - x
                p_same += va * (b[j] if 0 <= j < len(b) else 0.0)
        contrib.append(risk - (1 - p_same))
    return risk, contrib


def arg_answer(kind, cand, counts):
    best = (max if kind == "argmax" else min)(counts)
    top = [i for i, v in enumerate(counts) if v == best]
    return cand[top[0]] if len(top) == 1 else None


def b1_arg(lines, kind, cand, seed_key, draws=MC_DRAWS):
    rng = random.Random(int(sha(f"{SALT_MC}\x1f{seed_key}")[:16], 16))
    idx = {c: i for i, c in enumerate(cand)}
    obs = [idx.get(l, -1) for _, l in lines]
    oc = [0] * len(cand)
    for x in obs:
        if x >= 0:
            oc[x] += 1
    a_obs = arg_answer(kind, cand, oc)
    cdfs = []
    for d, _ in lines:
        acc, cdf = 0.0, []
        for c in cand:
            acc += d[c]
            cdf.append(acc)
        cdfs.append(cdf)
    flips, flips_fix = 0, [0] * len(lines)
    for _ in range(draws):
        s = []
        cnt = [0] * len(cand)
        for cdf in cdfs:
            r, x = rng.random(), -1
            for i, v in enumerate(cdf):
                if r < v:
                    x = i
                    break
            s.append(x)
            if x >= 0:
                cnt[x] += 1
        flips += arg_answer(kind, cand, cnt) != a_obs
        for i, x in enumerate(s):
            if x == obs[i]:
                flips_fix[i] += arg_answer(kind, cand, cnt) != a_obs
                continue
            c2 = cnt[:]
            if x >= 0:
                c2[x] -= 1
            if obs[i] >= 0:
                c2[obs[i]] += 1
            flips_fix[i] += arg_answer(kind, cand, c2) != a_obs
    risk = flips / draws
    return risk, [risk - f / draws for f in flips_fix]


def b1_scores(sra, items, tab):
    """{(run key, question): contribution}, {run key: risk}."""
    contrib, risks = {}, {}
    for it in items:
        obs = observed(sra, it)
        lines = [(tab[it["uid"][q]]["p"], l) for q, l in obs]
        kind, cand = it["kind"], it["rule"]["candidates"]
        if not lines:
            risks[it["key"]] = 0.0
            continue
        if kind == "count_one":
            r, cs = b1_count_one(lines, cand[0])
        elif kind == "compare_two":
            r, cs = b1_compare_two(lines, cand[0], cand[1])
        else:
            r, cs = b1_arg(lines, kind, list(cand), it["key"])
        risks[it["key"]] = r
        for (q, _), c in zip(obs, cs):
            contrib[(it["key"], q)] = c
    return contrib, risks


def b1_order(csc, items, contrib):
    pairs = [(it["key"], q, csc.unit_of(it, q)) for it in items for q in it["pr"]]
    return sorted(pairs, key=lambda x: (-contrib.get((x[0], x[1]), 0.0), sha(f"{SALT_B1}\x1f{x[0]}\x1f{x[2]}")))


# ---------------------------------------------------------------- report
def fmt_by(by):
    return "; ".join(f"{k} fixed {by[k]['fixed']}, broken {by[k]['broken']}" for k in KINDS)


def c1_lines(res, extra, draws):
    out = ["## C1: gold checks of m questions plus count correction with a confusion matrix (direction (c); primary rule "
           "of that direction)"]
    for m in sorted(res):
        nets = [x["fixed"] - x["broken"] for x, _ in res[m]]
        fx = [x["fixed"] for x, _ in res[m]]
        br = [x["broken"] for x, _ in res[m]]
        ch = [x["changed"] for x, _ in res[m]]
        cov = extra["covered"][m]
        tag = " (primary)" if m == M_C1 else (" (every question checked: every line gold, descriptive)" if m == 747
                                               else " (descriptive)")
        out.append(f"C1 m = {m}{tag}: over {draws} draws mean fixed {sum(fx) / len(fx):.2f}, broken "
                   f"{sum(br) / len(br):.2f}, net {sum(nets) / len(nets):.2f}; net 5th / 50th / 95th percentile "
                   f"{pct(nets, .05)} / {pct(nets, .5)} / {pct(nets, .95)}; runs whose result changed mean "
                   f"{sum(ch) / len(ch):.2f}; (run, question) pairs replaced by gold mean {sum(cov) / len(cov):.1f}")
    out.append(f"C1 m = {M_C1}, by kind (sums over the {draws} draws): " + fmt_by(extra["kinds"]))
    so = [x["fixed"] - x["broken"] for x in extra["sub_only"]]
    out.append(f"C1 m = {M_C1}, substitution only (the same draws, no correction; descriptive): mean fixed "
               f"{sum(x['fixed'] for x in extra['sub_only']) / len(so):.2f}, broken "
               f"{sum(x['broken'] for x in extra['sub_only']) / len(so):.2f}, net {sum(so) / len(so):.2f}; net 5th / 50th "
               f"/ 95th percentile {pct(so, .05)} / {pct(so, .5)} / {pct(so, .95)}")
    bd = extra["bound"]
    out.append(f"C1 correction only with the matrix of all 747 questions (no substitution; the 'true matrix' bound, "
               f"descriptive): fixed {bd['fixed']}, broken {bd['broken']}, net {bd['fixed'] - bd['broken']}")
    nets = [x["fixed"] - x["broken"] for x, _ in res[M_C1]]
    dvals = [n - s for n, s in zip(nets, so)]
    mean, p05, go, dm, dp = c1_decide(nets, dvals)
    out.append(f"C1: d = net(C1) - net(substitution only) per draw at m = {M_C1}: mean {dm:.2f}, 5th / 50th / 95th "
               f"percentile {dp} / {pct(dvals, .5)} / {pct(dvals, .95)}")
    out.append(f"C1: DECISION {'GO' if go else 'STOP'} (over {draws} draws at m = {M_C1}: (i) mean net {mean:.2f} "
               f"{'>=' if mean >= NET_MIN else '<'} {NET_MIN}; (ii) 5th percentile of the net {p05} "
               f"{'>=' if p05 >= 0 else '<'} 0; (iii) mean d {dm:.2f} {'>' if dm > 0 else '<='} 0 and 5th percentile of d "
               f"{dp} {'>=' if dp >= 0 else '<'} 0)")
    return out, mean


def b1_lines(mg, lca, sra, csc, items, pairs, risks, runs_w, contrib):
    s = csc.pair_summary(mg, lca, sra, items, pairs)
    out = ["## B1: checks targeted by the risk that the observed answer flips (direction (b); primary rule of that "
           "direction)"]
    rv = sorted(risks.values())
    out.append(f"B1: run risk (K-direct model) 5th / 50th / 95th percentile {pct(rv, .05):.3f} / {pct(rv, .5):.3f} / "
               f"{pct(rv, .95):.3f}; pairs with a contribution above 0 {sum(v > 1e-12 for v in contrib.values())} "
               f"of {len(pairs)}")
    out.append(f"B1: at the budget: checks {s['checks']}, fixed {s['fixed']}, broken {s['broken']}, net {s['net']}; "
               f"checks to reach net {NET_MIN} on the full order: "
               f"{s['checks_to_net_min'] if s['checks_to_net_min'] is not None else 'not reached'}")
    out.append("B1: by kind at the budget: " + "; ".join(
        f"{k} runs touched {s['by_kind'][k]['runs']}, checks {s['by_kind'][k]['checks']}, fixed {s['by_kind'][k]['fixed']}, "
        f"broken {s['by_kind'][k]['broken']}" for k in KINDS))
    cv = s["curve"]
    out.append("B1: curve (checks:fixed/broken) " + " ".join(f"{n}:{cv[n - 1][0]}/{cv[n - 1][1]}" for n in GRID
                                                             if n <= len(cv)))
    r = mg.random_effect(lca, sra, items, s["checks"])
    w0, wd = csc.w_at(runs_w, s["checks"], 0), csc.w_dist(runs_w, s["checks"])
    out.append(f"B1 against the controls at {s['checks']} checks (R descriptive; W's 95th percentile enters the "
               f"decision): R fixed {r['fixed']}, broken "
               f"{r['broken']}; W draw 0 runs {w0['runs']}, checks {w0['checks']}, fixed {w0['fixed']}; W over "
               f"{csc.W_DRAWS} draws net mean {wd['mean']}, 5th / 50th / 95th percentile {wd['p05']} / {wd['p50']} / "
               f"{wd['p95']}, share with net >= {NET_MIN} {wd['share_net_ge_14']}; K1 (recorded) fixed "
               f"{RECORDED_K1['fixed']}, broken {RECORDED_K1['broken']}")
    go = b1_decide(s["net"], wd["p95"])
    out.append(f"B1: DECISION {'GO' if go else 'STOP'} ((i) net {s['net']} {'>=' if s['net'] >= NET_MIN else '<'} "
               f"{NET_MIN} with {s['checks']} <= {BUDGET} checks; (ii) net {s['net']} "
               f"{'>' if s['net'] > wd['p95'] else '<='} W's 95th percentile {wd['p95']} at the same checks)")
    return out, s


LIMITS = ("Limits: errors-only upper bound (assumes the root aggregates exactly); 50 runs from 36 tasks over 2 context "
          "windows; post hoc motivation (after G, M1 and checker strength and confidence); K-direct has an AUROC of 0.655 "
          "for 'original label correct', and B1's independence model ignores the correlation of errors within a run; C1 "
          "uses gold labels to estimate the correction, and its matrix is estimated from the same runs it corrects; C1 "
          "counts a check per question (applied to every run that asked it), B1 per (run, question) pair; the checker is "
          "gold; two primary rules of two directions, each decided on its own, no statistical test.")


def self_check(mg, lca, sra, csc, tasks_qb, items, tab):
    csc.self_check(mg, lca, sra, tasks_qb, items)  # RECORDED_QB, G, M1
    s = csc.pair_summary(mg, lca, sra, items, csc.k1_order(items, tab))
    if {k: s[k] for k in RECORDED_K1} != RECORDED_K1:
        raise Fail("the recorded K1 result not reproduced")


def run(a):
    for f, want in PINNED.items():
        if sha_file(os.path.join(HERE, f)) != want:
            raise Fail(f"pinned file changed: {f}")
    if sha_file(a.scores) != SCORES_SHA:
        raise Fail("the K scores file differs from the recorded one")
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    mg = load("margin_gold_analysis", os.path.join(HERE, "margin_gold_analysis.py"))
    prep = load("labelcheck_prepare", os.path.join(HERE, "labelcheck_prepare.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    csc = load("csc_analysis", os.path.join(HERE, "csc_analysis.py"))
    try:
        inp = prep.build(a.shards)
    except prep.Fail as e:
        raise Fail(str(e))
    labels, units = inp["labels"], sorted(inp["units"])
    rows = [json.loads(l) for l in open(a.scores)]
    tab, why = csc.k_table([r for r in rows if r.get("arm") == "K"], units, labels)
    if tab is None:
        raise Fail(f"K scores: {why}")
    tasks_qb = lca.qb_tasks(inp, a.shards, prep, sra, sa)
    items = mg.items_of(tasks_qb)
    self_check(mg, lca, sra, csc, tasks_qb, items, tab)
    if a.self_check_only:
        return (f"self-check only: units {len(units)}; runs {len(items)}; K scores valid for {len(tab)}; recorded "
                f"errors-only counts, G, M1 and K1 reproduced\n")
    return report(mg, lca, sra, csc, items, units, labels, tab, inp)


def report(mg, lca, sra, csc, items, units, labels, tab, inp=None, draws=DRAWS):
    runs_w = csc.whole_runs(lca, sra, mg, items)
    out = [STATUS, f"units {len(units)}; runs {len(items)}, of which differ from gold {sum(r[2] for r in runs_w)}; "
                   f"single-question labels {sum(len(it['pr']) for it in items)}; GO needs net fixed runs >= {NET_MIN}", ""]
    res, extra = c1_all(lca, sra, items, units, labels, draws)
    cl, _ = c1_lines(res, extra, draws)
    contrib, risks = b1_scores(sra, items, tab)
    pairs = b1_order(csc, items, contrib)
    bl, _ = b1_lines(mg, lca, sra, csc, items, pairs, risks, runs_w, contrib)
    out += cl + [""] + bl + ["", LIMITS]
    text = "\n".join(out) + "\n"
    if inp is not None:
        hits = sra.output_scan(text, set(labels), {q for T in inp["s1"][3].values() for q in T.questions})
        if hits[0] or hits[1]:
            raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--scores", default=SCORES)
    ap.add_argument("--out", default="")
    ap.add_argument("--self-check-only", action="store_true")
    a = ap.parse_args(argv)
    if not a.self_check_only:
        if not a.out:
            print("FAIL: --out is required", file=sys.stderr)
            return 2
        if os.path.exists(a.out):
            print("FAIL: --out exists (the analysis runs once)", file=sys.stderr)
            return 2
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    if a.out and not a.self_check_only:
        with open(a.out, "w") as f:
            f.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
