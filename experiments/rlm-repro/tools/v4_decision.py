"""Apply the v4 decision rule (fixed in LOG.md before the run) to outputs/v4/metrics.csv.

Usage: python tools/v4_decision.py outputs/v4/metrics.csv [--v3 outputs/v3/metrics.csv]

Primary outcome: exact-correct (score == 1) per task. The 20K "range" in criterion 1 is the two
seeded 20K runs of v4; v3 depth 0 (unseeded, other session) is printed only as context.
"""

import argparse
import csv
from collections import defaultdict
from math import comb

BASE = 20000


def sign_test_p(k: int, n: int) -> float:
    """Two-sided exact binomial (p=0.5) test for k successes out of n."""
    if n == 0:
        return 1.0
    tail = sum(comb(n, j) for j in range(max(k, n - k), n + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def load(path: str) -> list[dict]:
    rows = [r for r in csv.DictReader(open(path)) if r.get("skipped") != "True" and r.get("status") != "skipped_budget"]
    for r in rows:
        r["exact"] = float(r["score"]) == 1.0
        r["trunc_limit"] = int(r.get("trunc_limit") or BASE)
        r["seed"] = int(r["seed"]) if r.get("seed") not in (None, "", "None") else 0
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("metrics")
    ap.add_argument("--v3")
    a = ap.parse_args()
    rows = [r for r in load(a.metrics) if r["depth"] == "0"]
    cfg = defaultdict(dict)  # (limit, seed) -> task -> row
    for r in rows:
        cfg[(r["trunc_limit"], r["seed"])][r["task_id"]] = r
    tasks = sorted(set.intersection(*[set(v) for v in cfg.values()]))  # tasks covered by every config
    print(f"tasks covered by all {len(cfg)} configs: {len(tasks)}")

    def exact_count(key):
        return sum(cfg[key][t]["exact"] for t in tasks)

    print("\n| limit | seed | exact | mean score | turns (mean) | ran out | timeouts | tasks cut | turns cut "
          "| blocks cut | chars printed/turn | chars shown/turn | 'Label:' runs | 'Answer:' runs |")
    print("|" + "---|" * 14)
    for key in sorted(cfg):
        g = [cfg[key][t] for t in tasks]
        n = len(g)
        shown = [float(r["mean_chars_shown_per_turn"]) for r in g if r.get("mean_chars_shown_per_turn") not in ("", None)]
        print(f"| {key[0]} | {key[1]} | {exact_count(key)}/{n} | {100 * sum(float(r['score']) for r in g) / n:.1f} "
              f"| {sum(int(r['turns']) for r in g) / n:.1f} | {sum(r['ran_out_of_turns'] == 'True' for r in g)} "
              f"| {sum(r['timed_out'] == 'True' for r in g)} | {sum(int(r['turns_truncated']) > 0 for r in g)} "
              f"| {sum(int(r['turns_truncated']) for r in g)} | {sum(int(r['blocks_truncated']) for r in g)} "
              f"| {sum(float(r['mean_chars_printed_per_turn']) for r in g) / n:.0f} "
              f"| {(sum(shown) / len(shown)) if shown else float('nan'):.0f} "
              f"| {sum(r['label_search'] == 'True' for r in g)} | {sum(r['answer_search'] == 'True' for r in g)} |")

    if a.v3:
        v3 = {r["task_id"]: r for r in load(a.v3) if r["depth"] == "0"}
        if all(t in v3 for t in tasks):
            print(f"\nv3 depth 0 (unseeded, other session) on the same tasks: exact {sum(v3[t]['exact'] for t in tasks)}/{len(tasks)}")

    b1, b2 = (BASE, 1), (BASE, 2)
    e1, e2 = exact_count(b1), exact_count(b2)
    gap = abs(e1 - e2)
    flips20 = [t for t in tasks if cfg[b1][t]["exact"] != cfg[b2][t]["exact"]]
    lo, hi = min(e1, e2), max(e1, e2)
    base_avg = {t: (cfg[b1][t]["exact"] + cfg[b2][t]["exact"]) / 2 for t in tasks}
    print(f"\nNoise (20K seed 1 vs seed 2): exact {e1} vs {e2} (gap {gap}); tasks flipping: {len(flips20)} {flips20}")
    threshold = max(2 * gap, 3)
    print(f"Criterion 2 threshold: |diff| >= max(2*{gap}, 3) = {threshold} tasks")

    for lim in sorted({k[0] for k in cfg} - {BASE}):
        s1, s2 = (lim, 1), (lim, 2)
        if s1 not in cfg or s2 not in cfg:
            continue
        cut = [t for t in tasks if int(cfg[s1][t]["turns_truncated"]) > 0 or int(cfg[s2][t]["turns_truncated"]) > 0]
        l1, l2 = exact_count(s1), exact_count(s2)
        c1 = (l1 > hi and l2 > hi) or (l1 < lo and l2 < lo)
        diff = (l1 + l2) / 2 - (e1 + e2) / 2
        c2 = abs(diff) >= threshold
        lim_avg = {t: (cfg[s1][t]["exact"] + cfg[s2][t]["exact"]) / 2 for t in tasks}
        up = [t for t in tasks if lim_avg[t] > base_avg[t]]
        down = [t for t in tasks if lim_avg[t] < base_avg[t]]
        p = sign_test_p(len(up), len(up) + len(down))
        c3 = p < 0.05
        print(f"\nlimit {lim}: tasks cut {len(cut)} {cut}")
        for s in (s1, s2):
            gains = [t for t in tasks if cfg[s][t]["exact"] and not cfg[b1][t]["exact"] and not cfg[b2][t]["exact"]]
            losses = [t for t in tasks if not cfg[s][t]["exact"] and cfg[b1][t]["exact"] and cfg[b2][t]["exact"]]
            print(f"  seed {s[1]}: exact {exact_count(s)}; vs both 20K runs: gains {len(gains)} {gains}, losses {len(losses)} {losses}")
        print(f"  seed-averaged per task vs 20K: up {len(up)}, down {len(down)}, sign-test p = {p:.3f}")
        print(f"  C1 both seeds outside 20K range [{lo},{hi}] same side: {c1}; C2 |diff| {abs(diff):.1f} >= {threshold}: {c2}; C3 p<0.05: {c3}")
        if len(cut) < 3:
            verdict = "UNTESTED (fewer than 3 tasks cut)"
        elif c1 and c2 and c3:
            verdict = "CHANGES RESULTS"
        else:
            verdict = "no change detected (within noise)"
        print(f"  verdict: {verdict}")


if __name__ == "__main__":
    main()
