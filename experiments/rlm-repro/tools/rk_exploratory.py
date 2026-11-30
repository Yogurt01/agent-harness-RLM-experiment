"""R1-keyed robustness: exploratory cross-partition voting and confusion-matrix correction (2026-11-30). POST HOC /
EXPLORATORY, for choosing candidates only: no decision, no GO / STOP, no Holm; p values descriptive. Ordered by the
project lead after the registered result (outputs/rk_analysis.txt, NOT ROBUST) was read; the rules were written in
results/r1keyed-robustness.md, "Exploratory (post hoc): cross-partition voting and confusion-matrix correction", before
anything was computed.

Common: the 747 S1 units, the 50 S1 depth-1 runs in rule-resolved tasks, the errors-only answer of 822da80; FIXED /
BROKEN against the run's original labels; per variant fixed, broken, net, exact two-sided binomial p, by question group
(comparison = compare_two + argmax + argmin, 17 fixable; count_one, 15 fixable).
  A    label = unique plurality of the 20 R1-keyed replies of a unit (original batching + P1-P3, 5 seeds each); tie or
       no readable reply: the original label (label_check_analysis.checked_label); a plurality replaces the run's label
       (label_check_analysis.answer_level). Control: the 15 replies of P1-P3. Label accuracy over the 747 units.
  B    BBSE (Lipton et al. 2018) for the sources R3, R1-keyed (original batching) and the original labels. For a run in
       window w: C[i, j] = P(yhat = i | y = j) from the units of the other window (cross-fit; unit-level label of the
       source: the checked label, else the original label; the original labels: the unit's original label; units with
       an unparsable label left out); mu = counts by predicted label of the in-scope lines the run asked with a parsable
       label (label in the run: the checked label when a plurality, else the run's own label); q = C^-1 mu, negatives
       clipped to 0 and rescaled to the number of asked lines; plus the gold counts of the other in-scope lines; then
       the task rule (count_one: rounded half up; compare_two: compared, equal within EPS; argmax / argmin: extreme
       candidate, a tie within EPS gives no answer). C singular or 2-norm condition number > COND_MAX: no correction.
       In-sample reference (not for choosing): C from the run's own window. Unit-level sum of absolute signed net count
       errors after correction (per window, all its units, cross-fit C; unparsable labels at gold), next to the same
       measure without correction.
Self-checks (stop on failure; exit 2): A with the 5 original-batching replies gives 15 / 1 and each partition alone the
registered P1-P3 (10 / 3, 16 / 2, 15 / 2); B with C = identity gives every run's errors-only answer and the totals R3
11 / 1, R1-keyed 15 / 1, original 0 / 0; the output scan finds no label name and no question. Synthetic tests:
tools/test_rk_exploratory.py. Pure Python (no numpy in the environment).

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/rk_exploratory.py --shards '../../../rlm-cache/shards19/data/*.parquet'
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, math, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/rk_prepare.py": "348071680eac17f39082184d4691c63dec31fa331669588140658566203f9108",
    "tools/rk_analysis.py": "f11c005aba125e48495503aa574c28aaf69133ddedd700f7cbf36e5d8d8478de",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "outputs/labelcheck/sf/labelcheck/replies.jsonl": "46032c60607a345f1e27cdb23b5b42acca71e61e5c44a95a36e4386eb7660764",
    "outputs/labelcheck/rk/labelcheck/replies.jsonl": "9281ec1fa05ad296e2ef9964f605ae46cb15b3a6c51ea0000b85c8ae33be33e4",
}
SF_REPLIES = "outputs/labelcheck/sf/labelcheck/replies.jsonl"
RK_REPLIES = "outputs/labelcheck/rk/labelcheck/replies.jsonl"
RECORDED = {"orig5": (15, 1), "P1": (10, 3), "P2": (16, 2), "P3": (15, 2),
            "id:R3": (11, 1), "id:R1-keyed": (15, 1), "id:original": (0, 0)}
COND_MAX, EPS = 1e3, 1e-9
COMPARISON = ("compare_two", "argmax", "argmin")
KINDS = ("count_one", "compare_two", "argmax", "argmin")
STATUS = ("POST HOC / EXPLORATORY (for choosing candidates only): no decision, no GO / STOP, no Holm; p descriptive; "
          "labels as indices g0..g5; windows as w1, w2 (sorted window keys).")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- pure functions (tests: tools/test_rk_exploratory.py)
def solve(C, b, tiny=1e-12):
    """x with C x = b (Gaussian elimination, partial pivoting); None when a pivot is below tiny (singular)."""
    n = len(C)
    M = [list(map(float, C[i])) + [float(b[i])] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < tiny:
            return None
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c and M[r][c] != 0.0:
                f = M[r][c] / M[c][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def sym_eigenvalues(A, sweeps=100):
    """Eigenvalues of a symmetric matrix (cyclic Jacobi rotations)."""
    n = len(A)
    A = [list(map(float, r)) for r in A]
    for _ in range(sweeps):
        off = sum(A[i][j] ** 2 for i in range(n) for j in range(n) if i != j)
        if off < 1e-30 * max(1.0, sum(A[i][i] ** 2 for i in range(n))):
            break
        for p in range(n):
            for q in range(p + 1, n):
                if abs(A[p][q]) < 1e-300:
                    continue
                th = (A[q][q] - A[p][p]) / (2 * A[p][q])
                t = (1.0 if th >= 0 else -1.0) / (abs(th) + math.sqrt(th * th + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):
                    akp, akq = A[k][p], A[k][q]
                    A[k][p], A[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):
                    apk, aqk = A[p][k], A[q][k]
                    A[p][k], A[q][k] = c * apk - s * aqk, s * apk + c * aqk
    return sorted(A[i][i] for i in range(n))


def cond2(C):
    """2-norm condition number sqrt(lambda_max / lambda_min) of C^T C; inf when singular."""
    n = len(C)
    CtC = [[sum(C[k][i] * C[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
    ev = sym_eigenvalues(CtC)
    if ev[0] <= ev[-1] * 1e-28 or ev[0] <= 0:
        return math.inf
    return math.sqrt(ev[-1] / ev[0])


def estimate_C(pairs, n):
    """pairs: (predicted index, gold index). C[i][j] = P(pred = i | gold = j); None when a gold class has no pair."""
    cnt = [[0] * n for _ in range(n)]
    col = [0] * n
    for i, j in pairs:
        cnt[i][j] += 1
        col[j] += 1
    if min(col) == 0:
        return None
    return [[cnt[i][j] / col[j] for j in range(n)] for i in range(n)]


def usable(C):
    """(usable, condition number, reason)."""
    if C is None:
        return False, math.inf, "a gold class without units"
    k = cond2(C)
    if not math.isfinite(k):
        return False, k, "singular"
    if k > COND_MAX:
        return False, k, f"condition number > {COND_MAX:g}"
    return True, k, ""


def bbse(C, mu):
    """q = C^-1 mu, negatives clipped to 0, rescaled to sum(mu). None when C cannot be solved."""
    n_asked = sum(mu)
    if n_asked == 0:
        return [0.0] * len(mu)
    q = solve(C, mu)
    if q is None:
        return None
    q = [max(0.0, x) for x in q]
    s = sum(q)
    return [x * n_asked / s for x in q] if s > 0 else None


def answer_from_float(rule, cnt):
    """The task rule on (possibly fractional) counts {label: count}; strings as subcall_repeat_analysis.answer_of."""
    k, c = rule["kind"], rule["candidates"]
    if k == "count_one":
        return str(int(math.floor(cnt.get(c[0], 0.0) + 0.5)))
    if k == "compare_two":
        a, b = cnt.get(c[0], 0.0), cnt.get(c[1], 0.0)
        return "same frequency as" if abs(a - b) <= EPS else "more common than" if a > b else "less common than"
    if k in ("argmax", "argmin"):
        vals = {lab: cnt.get(lab, 0.0) for lab in c}
        best = (max if k == "argmax" else min)(vals.values())
        top = [lab for lab, v in vals.items() if abs(v - best) <= EPS]
        return top[0] if len(top) == 1 else None
    raise ValueError(k)


def run_counts(sra, rule, gl, labels_run, L):
    """(mu over L of the asked in-scope lines with a parsable label, Counter of gold labels of the other in-scope
    lines)."""
    mu, base = [0] * len(L), Counter()
    for d, u, q, lab in gl:
        if not sra.in_scope(rule, d, u):
            continue
        p = labels_run.get(q)
        if p is not None:
            mu[L.index(p)] += 1
        else:
            base[lab] += 1
    return mu, base


def corrected_answer(sra, rule, gl, labels_run, L, C):
    """Answer after correction with C (None = keep uncorrected counts). Returns (answer, corrected 1/0)."""
    mu, base = run_counts(sra, rule, gl, labels_run, L)
    q = bbse(C, mu) if C is not None else None
    vec = q if q is not None else [float(x) for x in mu]
    cnt = Counter({lab: float(v) for lab, v in base.items()})
    for i, lab in enumerate(L):
        cnt[lab] += vec[i]
    return answer_from_float(rule, cnt), int(q is not None)


def binom_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def group_line(per):
    out = {}
    for g, kinds in (("comparison", COMPARISON), ("count_one", ("count_one",))):
        c = Counter()
        for k in kinds:
            c.update(per.get(k, {}))
        out[g] = {"fixable": c["differ"], "fixed": c["fixed"], "broken": c["broken"]}
    return out


def tot(per):
    t = Counter()
    for v in per.values():
        t.update(v)
    return t


# ---------------------------------------------------------------- analysis
def run(a):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    B = rkp.build_all(a.shards)
    sra, sa = B["sra"], B["sa"]
    inp, tj, tsha, req_sf, batches_sf, b_sf, prep = B["sf"]
    L, U = inp["labels"], inp["units"]
    ids = sorted(U)
    windows = sorted({U[u][0] for u in ids})
    if len(windows) != 2:
        raise Fail("S1 does not have two windows")
    wname = {w: f"w{i + 1}" for i, w in enumerate(windows)}
    tqb = lca.qb_tasks(inp, a.shards, prep, sra, sa)
    if {k for k, *_ in tqb} - set(KINDS):
        raise Fail("a question type outside count_one, compare_two, argmax, argmin")
    # ---- replies: R3 and the original batching (version 1), P1-P3 (this session)
    keys_sf = {x["key"]: x for x in req_sf}
    r3, orig = {u: [] for u in ids}, {u: [] for u in ids}
    for line in open(os.path.join(ROOT, SF_REPLIES)):
        r = json.loads(line)
        if r.get("error") is not None:
            continue
        if r.get("arm") == "R3":
            r3[r["unit"]].append(sa.parse_label((r.get("reply") or "").lower(), L))
        elif r.get("arm") == "R1":
            x = keys_sf[r["key"]]
            for u, lab in zip(x["units"], an.parse_r1(r.get("reply"), len(x["units"]), L, sa.parse_label)):
                orig[u].append(lab)
    keys_rk = {x["key"]: x for x in B["req"]}
    part = {P: {u: [] for u in ids} for P in rkp.PARTITIONS}
    for line in open(os.path.join(ROOT, RK_REPLIES)):
        r = json.loads(line)
        x = keys_rk[r["key"]]
        if x["arm"] in part and r.get("error") is None:
            for u, lab in zip(x["units"], an.parse_r1(r.get("reply"), len(x["units"]), L, sa.parse_label)):
                part[x["arm"]][u].append(lab)
    if any(len(orig[u]) != 5 or any(len(part[P][u]) != 5 for P in part) for u in ids):
        raise Fail("a unit without 5 replies per batching")

    def checked(reps):
        cl = {u: lca.checked_label(U[u][5], reps[u]) for u in ids}
        return {u: v[0] for u, v in cl.items()}, {u: v[0] for u, v in cl.items() if v[1] == "plurality"}

    def answer_level(check, C_of=None):
        """Per kind: runs, differ (before), fixed, broken, corrected; C_of: window -> C or None (B), else plain."""
        per = {}
        for kind, rule, gl, g_ans, runs, uid in tqb:
            a_ = per.setdefault(kind, Counter())
            for _, pr in runs:
                if not pr:
                    continue
                ws = {U[uid[q]][0] for q in pr}
                if len(ws) != 1:
                    raise Fail("a run with questions of two windows")
                w = ws.pop()
                before = lca.errors_only_answer(sra, rule, gl, pr, g_ans)
                new = {q: (check[uid[q]] if uid.get(q) in check else lab) for q, lab in pr.items()}
                if C_of is None:
                    after = lca.errors_only_answer(sra, rule, gl, new, g_ans)
                else:
                    ans, corr = corrected_answer(sra, rule, gl, new, L, C_of[w])
                    after = ans == g_ans
                    a_["corrected"] += corr
                a_["runs"] += 1
                a_["differ"] += not before
                a_["fixed"] += (not before) and after
                a_["broken"] += before and not after
        return per

    def row(name, per, extra=""):
        t = tot(per)
        p = binom_exact(t["fixed"], t["broken"])
        return (f"{name}: fixed {t['fixed']}, broken {t['broken']}, net {t['fixed'] - t['broken']} of {t['runs']} "
                f"runs; exact two-sided p = {p:.6f}; by group {json.dumps(group_line(per), sort_keys=True)}{extra}")

    out = [STATUS, ""]
    # ---- self-checks
    base = tot(answer_level({}))
    if (base["runs"], base["differ"]) != (50, 32):
        raise Fail("baseline: 50 runs / 32 differ not reproduced")
    sc = {"orig5": orig, **{P: part[P] for P in rkp.PARTITIONS}}
    for name, reps in sc.items():
        t = tot(answer_level(checked(reps)[1]))
        if (t["fixed"], t["broken"]) != RECORDED[name]:
            raise Fail(f"self-check A: {name} not reproduced")
    unit_lab = {"R3": checked(r3), "R1-keyed": checked(orig), "original": ({u: U[u][5] for u in ids}, {})}
    I6 = [[1.0 if i == j else 0.0 for j in range(len(L))] for i in range(len(L))]
    for S, (_, chk) in unit_lab.items():
        pid = answer_level(chk, {w: I6 for w in windows})
        plain = answer_level(chk)
        t = tot(pid)
        if (t["fixed"], t["broken"]) != RECORDED["id:" + S] or any(
                (pid[k]["fixed"], pid[k]["broken"]) != (plain[k]["fixed"], plain[k]["broken"]) for k in plain):
            raise Fail(f"self-check B: identity does not reproduce the uncorrected {S}")
    # run-by-run identity check
    for S, (_, chk) in unit_lab.items():
        for kind, rule, gl, g_ans, runs, uid in tqb:
            for _, pr in runs:
                if not pr:
                    continue
                new = {q: (chk[uid[q]] if uid.get(q) in chk else lab) for q, lab in pr.items()}
                if (corrected_answer(sra, rule, gl, new, L, I6)[0] == g_ans) != lca.errors_only_answer(
                        sra, rule, gl, new, g_ans):
                    raise Fail(f"self-check B: a run's identity answer differs from the errors-only answer ({S})")
    out += ["## Self-checks",
            "baseline: 50 runs, errors-only answer differs from gold in 32: reproduced",
            "A with the 5 replies of the original batching: 15 / 1; each partition alone: P1 10 / 3, P2 16 / 2, "
            "P3 15 / 2: reproduced",
            "B with C = identity: R3 11 / 1, R1-keyed 15 / 1, original labels 0 / 0, and every run's answer equal to "
            "its errors-only answer: reproduced", ""]
    # ---- A
    out.append("## A: voting across batchings (unique plurality, else the original label)")
    for name, Ps in (("A (20 replies: original + P1-P3)", ("orig",) + rkp.PARTITIONS),
                     ("A control (15 replies: P1-P3)", rkp.PARTITIONS)):
        reps = {u: [lab for P in Ps for lab in (orig[u] if P == "orig" else part[P][u])] for u in ids}
        lab, chk = checked(reps)
        acc = round(100 * sum(lab[u] == U[u][2] for u in ids) / len(ids), 1)
        n_pl = len(chk)
        out.append(row(name, answer_level(chk), f"; label accuracy {acc}%; units with a unique plurality {n_pl} of "
                                                f"{len(ids)}"))
    out.append("")
    # ---- B
    gold_idx = {u: L.index(U[u][2]) for u in ids}
    out.append(f"## B: count correction (BBSE); C[i, j] = P(pred = i | gold = j); no correction when C is singular or "
               f"its 2-norm condition number > {COND_MAX:g}")
    for S, (lab_u, chk) in unit_lab.items():
        C_est, info = {}, {}
        for w in windows:
            pairs = [(L.index(lab_u[u]), gold_idx[u]) for u in ids if U[u][0] == w and lab_u[u] is not None]
            C_est[w] = estimate_C(pairs, len(L))
            info[w] = usable(C_est[w])
        other = {windows[0]: windows[1], windows[1]: windows[0]}
        for mode, src_of in (("cross-fit", other), ("in-sample (reference, not for choosing)", {w: w for w in windows})):
            C_of = {w: (C_est[src_of[w]] if info[src_of[w]][0] else None) for w in windows}
            per = answer_level(chk, C_of)
            t = tot(per)
            # unit level: per window all units, corrected with C_of[w]
            err_c, err_u = [0.0] * len(L), [0.0] * len(L)
            for w in windows:
                uw = [u for u in ids if U[u][0] == w]
                mu = [0] * len(L)
                for u in uw:
                    j = L.index(lab_u[u]) if lab_u[u] is not None else gold_idx[u]
                    if lab_u[u] is not None:
                        mu[j] += 1
                    else:
                        err_c[j] += 1
                        err_u[j] += 1
                q = bbse(C_of[w], mu) if C_of[w] is not None else None
                for i in range(len(L)):
                    err_c[i] += (q[i] if q is not None else mu[i])
                    err_u[i] += mu[i]
            for u in ids:
                err_c[gold_idx[u]] -= 1
                err_u[gold_idx[u]] -= 1
            out.append(row(f"B {S}, {mode}", per,
                           f"; runs corrected {t['corrected']} of {t['runs']} (not corrected {t['runs'] - t['corrected']})"
                           f"; unit-level signed error after correction {[round(x, 1) for x in err_c]}, sum of absolute "
                           f"errors {round(sum(abs(x) for x in err_c), 1)} (without correction {sum(abs(x) for x in err_u):g})"))
        out.append(f"B {S}: C estimated on " + "; ".join(
            f"{wname[w]} (units {sum(1 for u in ids if U[u][0] == w and lab_u[u] is not None)}): condition number "
            f"{info[w][1]:.2f}" + (f", not usable ({info[w][2]})" if not info[w][0] else ", usable") for w in windows)
                   + "; a run in w1 uses the C of w2 (cross-fit) and the reverse")
    out.append("")
    out.append(f"units per window: " + ", ".join(f"{wname[w]} {sum(1 for u in ids if U[u][0] == w)}" for w in windows)
               + "; runs per window: " + ", ".join(
        f"{wname[w]} {sum(1 for kind, rule, gl, g, runs, uid in tqb for _, pr in runs if pr and U[uid[next(iter(pr))]][0] == w)}"
        for w in windows))
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), {q for T in inp["s1"][3].values() for q in T.questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    a = ap.parse_args(argv)
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
