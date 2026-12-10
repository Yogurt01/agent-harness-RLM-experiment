"""Exact sensitivity of the registered T1 test of "Label definitions in the 4B prompt (DEF)" (registered 2026-12-10).
No data, no model call: properties of the exact two-sided paired sign-flip test (tools/stepa_analysis.exact_p) on 25
tasks with Holm over {T1, T2} at 0.05. T1 is rejected iff p1 <= 0.025, or p1 <= 0.05 and p2 <= 0.025.
  (1) k tasks changed, all in the same direction, the other 25 - k tied (difference 0): p1 = 2 / 2^k for ANY magnitudes,
      because only the two all-same-sign vectors reach |sum| >= the observed sum; checked by exact_p on random
      magnitudes (grid 1/80) and by full enumeration up to k = 12.
  (2) k tasks up and m down with equal magnitudes (sign-test case): the smallest k with p1 <= 0.025 and <= 0.05, by full
      enumeration of the 2^(k+m) sign vectors (m = 0..5).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/def_sensitivity.py --out outputs/def_sensitivity.txt
"""
import argparse, importlib.machinery, importlib.util, itertools, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
N_TASKS, LEVELS = 25, (0.025, 0.05)


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def brute_p(D):
    D = [x for x in D if x]
    t = abs(sum(D))
    if not D:
        return 1.0
    return sum(abs(sum(s * x for s, x in zip(sg, D))) >= t for sg in itertools.product((1, -1), repeat=len(D))) / 2 ** len(D)


def same_direction(exact_p, kmax=12, draws=30, seed=20261210):
    rng = random.Random(seed)
    rows = []
    for k in range(1, N_TASKS + 1):
        ps = {exact_p([rng.randint(1, 80) for _ in range(k)] + [0] * (N_TASKS - k)) for _ in range(draws)}
        bf = brute_p([rng.randint(1, 80) for _ in range(k)]) if k <= kmax else None
        rows.append({"k": k, "p_exact_set": sorted(ps), "formula": 2 / 2 ** k, "brute": bf})
    return rows


def with_down(exact_p, mmax=5):
    out = []
    for m in range(0, mmax + 1):
        row = {"down": m}
        for a in LEVELS:
            k = next(k for k in range(1, N_TASKS - m + 1) if exact_p([1] * k + [-1] * m + [0] * (N_TASKS - k - m)) <= a)
            row[f"min_up_for_p_le_{a}"] = k
            row[f"p_at_that_k_{a}"] = round(brute_p([1] * k + [-1] * m), 6)
        out.append(row)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: output exists", file=sys.stderr)
        return 2
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    sd = same_direction(sa.exact_p)
    ok = all(r["p_exact_set"] == [r["formula"]] and (r["brute"] is None or r["brute"] == r["formula"]) for r in sd)
    if not ok:
        print("FAIL: p = 2 / 2^k does not hold", file=sys.stderr)
        return 2
    mink = {str(lv): next(r["k"] for r in sd if r["formula"] <= lv) for lv in LEVELS}
    out = {"tasks": N_TASKS, "holm": "T1 rejected iff p1 <= 0.025, or p1 <= 0.05 and p2 <= 0.025",
           "same_direction_p_equals_2_over_2_to_k": ok,
           "same_direction_p_by_k": {str(r["k"]): r["formula"] for r in sd if r["k"] <= 10},
           "min_tasks_same_direction": mink,
           "equal_magnitudes_with_opposite_tasks": with_down(sa.exact_p)}
    text = json.dumps(out, indent=1)
    print(text)
    open(a.out, "w").write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
