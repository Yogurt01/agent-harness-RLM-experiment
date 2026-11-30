"""Tests of tools/rk_exploratory.py on synthetic data (no dataset text). Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_rk_exploratory.py
"""
import importlib.machinery, importlib.util, math, os, random, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


X = load("rk_exploratory", os.path.join(HERE, "rk_exploratory.py"))
SRA = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
TESTS = []


def test(f):
    TESTS.append(f)
    return f


def close(a, b, tol=1e-9):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


@test
def t1_exact_recovery():
    """Predictions generated from a known C with exact expected counts: C^-1 mu returns the gold counts."""
    n = [40, 30, 20, 10, 50, 25]
    # C[i][j] = P(pred i | gold j), columns chosen so that n_j * C[i][j] is an integer
    cols = [[30, 4, 2, 2, 1, 1], [3, 21, 3, 1, 1, 1], [2, 2, 14, 1, 1, 0], [1, 1, 1, 6, 1, 0],
            [5, 5, 5, 0, 30, 5], [0, 2, 3, 0, 0, 20]]  # counts per gold class j (sum = n_j)
    assert [sum(c) for c in cols] == n
    pairs = [(i, j) for j, c in enumerate(cols) for i, k in enumerate(c) for _ in range(k)]
    C = X.estimate_C(pairs, 6)
    mu = [sum(cols[j][i] for j in range(6)) for i in range(6)]
    q = X.bbse(C, mu)
    assert close(q, n, 1e-9), q
    assert X.usable(C)[0]


@test
def t2_random_recovery():
    """Labels sampled from a known C on a large sample: the estimate is close to the gold counts."""
    rng = random.Random(7)
    C = [[0.7, 0.1, 0.1], [0.2, 0.8, 0.1], [0.1, 0.1, 0.8]]
    n = [6000, 3000, 1000]
    def draw(j):
        r, acc = rng.random(), 0.0
        for i in range(3):
            acc += C[i][j]
            if r < acc:
                return i
        return 2
    mu = [0, 0, 0]
    for j, k in enumerate(n):
        for _ in range(k):
            mu[draw(j)] += 1
    q = X.bbse(C, mu)
    assert all(abs(a - b) / b < 0.05 for a, b in zip(q, n)), q


@test
def t3_identity_and_clip():
    I = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    assert X.bbse(I, [3, 0, 2]) == [3.0, 0.0, 2.0]
    C = [[0.5, 0.5, 0.0], [0.5, 0.5, 0.0], [0.0, 0.0, 1.0]]
    assert X.solve(C, [1, 1, 1]) is None  # singular
    C2 = [[0.9, 0.3], [0.1, 0.7]]
    q = X.solve(C2, [0, 4])  # gives a negative component
    assert q[0] < 0
    r = X.bbse(C2, [0, 4])
    assert r[0] == 0.0 and abs(sum(r) - 4) < 1e-12


@test
def t4_condition_numbers():
    assert abs(X.cond2([[2, 0], [0, 0.5]]) - 4) < 1e-9
    assert abs(X.cond2([[1, 1], [0, 1]]) - (3 + math.sqrt(5)) / 2) < 1e-9
    assert abs(X.cond2([[1.0 if i == j else 0.0 for j in range(6)] for i in range(6)]) - 1) < 1e-12
    assert math.isinf(X.cond2([[1, 1], [1, 1]]))
    rng = random.Random(3)
    for _ in range(20):  # cond of an orthogonal-times-diagonal matrix = ratio of the diagonal
        d = [rng.uniform(0.1, 5) for _ in range(4)]
        a = rng.uniform(0, math.pi)
        R = [[math.cos(a), -math.sin(a), 0, 0], [math.sin(a), math.cos(a), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
        M = [[R[i][j] * d[j] for j in range(4)] for i in range(4)]
        assert abs(X.cond2(M) - max(d) / min(d)) < 1e-7 * max(d) / min(d)


@test
def t5_usable_refusals():
    assert X.estimate_C([(0, 0), (1, 0)], 2) is None  # gold class 1 without units
    assert X.usable(None)[0] is False
    bad = [[1.0, 0.999], [0.0, 0.001]]  # cond about 2,000
    ok, k, why = X.usable(bad)
    assert not ok and k > 1e3 and "condition" in why
    assert X.usable([[0.9, 0.2], [0.1, 0.8]])[0]


@test
def t6_answer_rule_equals_answer_of():
    """On integer counts the float rule gives subcall_repeat_analysis.answer_of's answer."""
    rng = random.Random(11)
    labs = ["a", "b", "c", "d"]
    for kind, cands in (("count_one", ["b"]), ("compare_two", ["a", "c"]), ("argmax", ["a", "b", "d"]),
                        ("argmin", ["b", "c", "d"])):
        rule = {"kind": kind, "candidates": cands, "scope": ("all",)}
        for _ in range(300):
            lines = [(str(i), rng.choice(labs + [None])) for i in range(rng.randint(0, 12))]
            cnt = Counter({l: float(v) for l, v in Counter(l for _, l in lines if l is not None).items()})
            assert X.answer_from_float(rule, cnt) == SRA.answer_of(rule, lines), (kind, lines)
    assert X.answer_from_float({"kind": "count_one", "candidates": ["a"]}, {"a": 2.5}) == "3"
    assert X.answer_from_float({"kind": "count_one", "candidates": ["a"]}, {"a": 2.49}) == "2"
    assert X.answer_from_float({"kind": "compare_two", "candidates": ["a", "b"]}, {"a": 1.0, "b": 1.0 + 1e-12}) \
        == "same frequency as"
    assert X.answer_from_float({"kind": "argmax", "candidates": ["a", "b"]}, {"a": 2.0, "b": 2.0}) is None


@test
def t7_run_counts_and_identity():
    """run_counts: asked parsable lines in mu, the rest at gold; identity C gives the errors-only counts."""
    L = ["a", "b", "c"]
    rule = {"kind": "count_one", "candidates": ["a"], "scope": ("all",)}
    gl = [(None, "1", "q1", "a"), (None, "1", "q2", "b"), (None, "2", "q3", "a"), (None, "2", "q4", "c")]
    pr = {"q1": "b", "q2": None, "q3": "a"}
    mu, base = X.run_counts(SRA, rule, gl, pr, L)
    assert mu == [1, 1, 0] and base == Counter({"b": 1, "c": 1})
    I = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    assert X.corrected_answer(SRA, rule, gl, pr, L, I) == ("1", 1)
    assert X.corrected_answer(SRA, rule, gl, pr, L, None) == ("1", 0)


@test
def t8_binom():
    assert abs(X.binom_exact(10, 3) - 2 * 378 / 2 ** 13) < 1e-15
    assert X.binom_exact(0, 0) == 1.0


def main():
    fails = 0
    for f in TESTS:
        try:
            f()
            print(f"PASS {f.__name__}")
        except Exception as e:
            fails += 1
            print(f"FAIL {f.__name__}: {type(e).__name__} {e}")
    print(f"{len(TESTS) - fails} / {len(TESTS)} pass")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
