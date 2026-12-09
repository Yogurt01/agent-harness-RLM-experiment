"""MDE of "Majority labels in the harness (offline)" (docs/gap1-go-stop-rules.md; registered 2026-12-09).
A simulation model with no data input: it uses only the recorded arm means (HA 20-set mean 63.8 and d1 51.0 points at
131K on 25 comparison tasks; 72.7083 and 48.9583 at 16K on 24), no row, plan, label or task value. Standard library only.

Model per task t (independent tasks):
  p_t ~ Beta(mu * kappa, (1 - mu) * kappa), mu = HA's recorded mean: the chance that one label set gives the correct answer;
  HA_t = Binomial(20, p_t) / 20 (20 sets, independent given p_t; the plan is correct in every run, so the 4 seeds agree);
  V4_t = Bernoulli(min(1, p_t + delta)) (one label set; the same answer at all 4 seeds);
  d1_t = Binomial(4, q_t) / 4, q_t ~ Beta(mu_d1 * kappa, (1 - mu_d1) * kappa), independent of p_t.
kappa in (0.5, 1, 2): small kappa = tasks mostly always right or always wrong. The true V4 is built from 4 of the 20 sets,
so V4 and HA are positively correlated; ignoring this makes the model's noise larger (conservative) [Hyp].
An MDE is reported as the mean simulated difference in points (V4 - HA for T1, V4 - d1 for T2) at the smallest delta of
the grid that reaches the power, not as delta. At delta = 0 the model's V4 - d1 is already about HA - d1.
Rule (registered): GO iff T1 (131K, V4 - HA) is rejected under Holm over {T1, T2} (131K) with V4 above HA. MDE = the
  smallest mean T1 difference with P(T1 rejected with V4 > HA) >= 0.80, at T1's Holm level between 0.05 / 2 (T1 tested
  first, worst case) and 0.05 (T1 tested second, best case); T2 (V4 - d1) likewise. 16K (T3, T4; descriptive only) is
  given for reference. Exact two-sided sign-flip test on the 1/20 grid (polynomial product packed in one integer; equal
  to tools/stepa_analysis.exact_p, checked by test_mv.py).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/mv_mde.py > outputs/mv_mde.txt
"""
import random, statistics, sys

SETTINGS = {"131K": {"n": 25, "mu": 0.638, "mu_d1": 0.51}, "16K": {"n": 24, "mu": 1396 / 1920, "mu_d1": 47 / 96}}
KAPPAS = (0.5, 1.0, 2.0)
DELTAS = tuple(round(0.025 * i, 3) for i in range(21))  # 0 to 0.5
REPS, SEED, POWER = 2000, 20261209, 0.80
LEVELS = (0.05 / 2, 0.05)
SLOT = 32  # bits per coefficient (counts up to 2^n, n <= 31)


def exact_p(D):
    """Two-sided exact sign-flip p of integer differences D: P(|signed sum of |D|| >= |sum D|), all 2^k signs of the
    k non-zero entries equally likely. prod (1 + x^(2m)) is built in one packed integer."""
    obs = abs(sum(int(x) for x in D))
    absD = [abs(int(x)) for x in D if x]
    k = len(absD)
    if not k:
        return 1.0
    if k >= SLOT:
        raise ValueError("too many non-zero differences for the packed slots")
    tot = sum(absD)
    P = 1
    for m in absD:
        P += P << (2 * m * SLOT)
    nbytes = (2 * tot + 1) * SLOT // 8
    raw = P.to_bytes(nbytes, "little")
    w = SLOT // 8
    hit = 0
    for e in range(2 * tot + 1):  # exponent e = tot + signed sum
        if abs(e - tot) >= obs:
            hit += int.from_bytes(raw[e * w:(e + 1) * w], "little")
    return min(1.0, hit / 2 ** k)


def binom(rng, n, p):
    return sum(rng.random() < p for _ in range(n))


def simulate(n, mu, mu_d1, kappa, delta, rng, reps=REPS):
    """Replicates: (T1 difference in points, T1 p, T2 difference, T2 p); differences on the 1/20 grid."""
    out = []
    for _ in range(reps):
        D1, D2 = [], []
        for _ in range(n):
            p = rng.betavariate(mu * kappa, (1 - mu) * kappa)
            ha20 = binom(rng, 20, p)
            v4 = int(rng.random() < min(1.0, p + delta))
            q = rng.betavariate(mu_d1 * kappa, (1 - mu_d1) * kappa)
            d1x5 = 5 * binom(rng, 4, q)
            D1.append(20 * v4 - ha20)
            D2.append(20 * v4 - d1x5)
        out.append((100 * sum(D1) / (20 * n), exact_p(D1), 100 * sum(D2) / (20 * n), exact_p(D2)))
    return out


def mde(table, ok, col=0):
    """Smallest mean difference (col 0 = T1, 2 = T2; points) over the delta grid with ok-share >= POWER."""
    for d in DELTAS:
        r = table[d]
        if sum(ok(x) for x in r) / len(r) >= POWER:
            return statistics.fmean(x[col] for x in r)
    return None


def main():
    rng = random.Random(SEED)
    lines = [__doc__.splitlines()[0], f"reps {REPS} per cell, seed {SEED}, power {POWER}, delta grid {DELTAS}", ""]
    fmt = lambda v: "not reached on the grid" if v is None else f"{v:.1f}"
    for name, st in SETTINGS.items():
        tabs = {k: {d: simulate(st["n"], st["mu"], st["mu_d1"], k, d, rng) for d in DELTAS} for k in KAPPAS}
        lines.append(f"## {name}: {st['n']} tasks; HA mean {100 * st['mu']:.4f}, d1 mean {100 * st['mu_d1']:.4f}"
                     + ("" if name == "131K" else " (T3, T4: descriptive only)"))
        for k in KAPPAS:
            z = tabs[k][0.0]
            fb = [sum(x[1] <= lv and x[0] > 0 for x in z) / REPS for lv in LEVELS]
            mb = [mde(tabs[k], lambda x, lv=lv: x[1] <= lv and x[0] > 0) for lv in LEVELS]
            m2 = [mde(tabs[k], lambda x, lv=lv: x[3] <= lv and x[2] > 0, col=2) for lv in LEVELS]
            lines.append(f"kappa {k}: mean V4 - HA at delta 0 {statistics.fmean(x[0] for x in z):+.2f}; false GO at delta 0 "
                         f"{fb[0]:.3f} (level 0.025) / {fb[1]:.3f} (0.05); MDE V4 - HA {fmt(mb[0])} (0.025) / {fmt(mb[1])} "
                         f"(0.05); MDE V4 - d1 {fmt(m2[0])} (0.025) / {fmt(m2[1])} (0.05)")
        lines.append("")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
