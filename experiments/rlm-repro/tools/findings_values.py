"""Unrounded values for the claims ledger of docs/findings-16k-outline.md (2026-11-09). Recomputes values that are
already reported; no new test and no p-value (p-values are taken from the results files).

Reads ONLY outputs/*/results.jsonl (the recorded per-run fields arm, task_id, seed, status, score, context_chars and
the sub-call counters). Prints AGGREGATES only: arm names, fractions, points, up / down / tied counts, run and task
counts. It never prints task ids, context, questions, labels, prompts, replies or any other text from a run.

Data rules (as in each experiment's pre-registered analysis): the first executed copy of a run id is used (rows with
status skipped_budget are not executed); a run counts with its recorded score whatever its status; fully correct =
score 1.0; per task, fully correct is summed (= averaged) over seeds 1-4; an effect is the mean over tasks of the
per-task difference. Fractions are exact (fractions.Fraction); points = 100 x fraction.

Derived groupings, all from results.jsonl:
  - context window = tasks with the same context_chars (every run of a task shares one context); windows are numbered
    by sorted context_chars (not by window id, so the numbering can differ from the results files) and never printed
    by value;
  - G3 = tasks with >= 1 completed sub-call (subcalls_completed) in >= 2 of 4 seeds;
  - oracle groups = (task, seed) pairs whose oracle-arm run has >= 1 oracle reply (subcalls_oracle); the 18-task
    secondary set = tasks with such a run in >= 2 of 4 seeds (the oracle-use condition), which equals the list fixed
    from Step A in tools/oracle_secondary_tasks.json (checked when this script was written, 2026-11-09);
  - T2 classes (a) / (b) = window-replication task-seed pairs without / with an attempted sub-call in L or d1
    (subcalls_attempted; blocked attempts count in L).

Usage (from experiments/rlm-repro/): python3 -I tools/findings_values.py > outputs/findings_values.txt
"""
import json, os, sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "outputs")
SEEDS = (1, 2, 3, 4)


def rows(*paths):
    seen, out = set(), []
    for p in paths:
        with open(os.path.join(OUT, p)) as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("status") == "skipped_budget" or r["run_id"] in seen:
                    continue
                seen.add(r["run_id"])
                out.append(r)
    return out


def arm(rs, name):
    return {(r["task_id"], r["seed"]): r for r in rs if r.get("arm") == name}


def fc(r):
    return 1 if r.get("score") == 1.0 else 0


def complete(*arms):
    ts = None
    for a in arms:
        t = {k[0] for k in a}
        c = {x for x in t if all((x, s) in a for s in SEEDS)}
        ts = c if ts is None else ts & c
    return sorted(ts)


def rate(a, ts):
    return F(sum(fc(a[(t, s)]) for t in ts for s in SEEDS), 4 * len(ts))


def pts(f):
    v = f * 100
    return str(v.numerator) if v.denominator == 1 else f"{float(v):.6f}".rstrip("0").rstrip(".")


def base(label, a, ts):
    f = rate(a, ts)
    print(f"base {label}: {f} = {pts(f)} points (tasks {len(ts)})")


def effect(label, a, b, ts):
    d = [sum(fc(a[(t, s)]) for s in SEEDS) - sum(fc(b[(t, s)]) for s in SEEDS) for t in ts]
    f = F(sum(d), 4 * len(ts))
    up, down = sum(x > 0 for x in d), sum(x < 0 for x in d)
    print(f"effect {label}: {f} = {pts(f)} points; up / down / tied {up} / {down} / {len(ts) - up - down} (tasks {len(ts)})")


def windows(a, ts):
    cc = {}
    for t in ts:
        cc.setdefault(a[(t, 1)]["context_chars"], []).append(t)
    return [cc[k] for k in sorted(cc)]


def g3(a, ts):
    return sum(1 for t in ts if sum((a[(t, s)].get("subcalls_completed") or 0) >= 1 for s in SEEDS) >= 2)


def main():
    print("findings_values.py: aggregates only; values recomputed from outputs/*/results.jsonl; no p-values")
    # --- 16K trec_coarse
    v5 = rows("v5/results.jsonl")
    P, L = arm(v5, "P"), arm(v5, "L")
    Pc = arm(rows("pclean/results.jsonl"), "Pc")
    d1 = arm(rows("stepA/results.jsonl"), "lib")
    orc = arm(rows("oracle/results.jsonl"), "oracle")
    n73 = dict(d1)
    n73.update(arm(rows("noisy/noisy073/results.jsonl"), "noisy073"))
    n90 = dict(d1)
    n90.update(arm(rows("noisy/noisy090/results.jsonl"), "noisy090"))
    at = rows("attr/attr/results.jsonl")
    H1, H2 = arm(at, "H1"), arm(at, "H2")
    T = complete(P, L, Pc, d1, orc, n73, n90, H1, H2)
    print(f"\n== 16K trec_coarse (tasks complete in all arms: {len(T)})")
    for lab, a in (("P", P), ("P'", Pc), ("L", L), ("d1", d1), ("d1_oracle", orc), ("noisy073", n73),
                   ("noisy090", n90), ("H1", H1), ("H2", H2)):
        base(lab, a, T)
    for lab, a, b in (("L - P (G2)", L, P), ("P' - P (test 3)", Pc, P), ("d1 - L (Step A)", d1, L),
                      ("d1 - P (Delta_P)", d1, P), ("d1_oracle - d1 (oracle)", orc, d1),
                      ("oracle - noisy073 (noisy primary)", orc, n73), ("noisy073 - d1 (noisy secondary)", n73, d1),
                      ("oracle - noisy090", orc, n90), ("H1 - P (A1)", H1, P), ("L - H2 (A2)", L, H2),
                      ("H2 - P", H2, P), ("L - H1", L, H1), ("d1 - H2", d1, H2)):
        effect(lab, a, b, T)
    print(f"G3 Step A: {g3(d1, T)} of {len(T)} tasks")
    blocked = [r.get("subcalls_blocked") or 0 for r in L.values()]
    print(f"arm L (v5) blocked sub-call attempts: {sum(blocked)} in {sum(b > 0 for b in blocked)} of {len(blocked)} runs")
    for i, w in enumerate(windows(P, T), 1):
        effect(f"L - P, trec_coarse window {i}", L, P, w)
    touched = {k for k, r in orc.items() if (r.get("subcalls_oracle") or 0) >= 1}
    other = [k for k in orc if k not in touched]
    print(f"oracle groups: runs with oracle replies {len(touched)} of {len(orc)}; fully correct Step A "
          f"{sum(fc(d1[k]) for k in touched)}/{len(touched)}, oracle {sum(fc(orc[k]) for k in touched)}/{len(touched)}; "
          f"other runs Step A {sum(fc(d1[k]) for k in other)}/{len(other)}, oracle {sum(fc(orc[k]) for k in other)}/{len(other)}")
    sec = sorted(t for t in T if sum((t, s) in touched for s in SEEDS) >= 2)
    print(f"oracle-use condition: {len(sec)} tasks")
    base("d1 (18-task secondary)", d1, sec)
    base("d1_oracle (18-task secondary)", orc, sec)
    effect("d1_oracle - d1 (18-task secondary)", orc, d1, sec)
    # --- window replication (8 windows, 16K, test split)
    w = rows("wrep/wrep/results.jsonl")
    WP, WL, Wd = arm(w, "P"), arm(w, "L"), arm(w, "lib")
    TW = complete(WP, WL, Wd)
    print(f"\n== window replication (tasks {len(TW)})")
    for lab, a in (("P", WP), ("L", WL), ("d1", Wd)):
        base(lab, a, TW)
    effect("L - P (T1)", WL, WP, TW)
    effect("d1 - L (T2)", Wd, WL, TW)
    effect("d1 - P", Wd, WP, TW)
    print(f"G3 window replication: {g3(Wd, TW)} of {len(TW)} tasks")
    ws = windows(WP, TW)
    for lab, a, b in (("L - P", WL, WP), ("d1 - L", Wd, WL)):
        means = [F(sum(sum(fc(a[(t, s)]) - fc(b[(t, s)]) for s in SEEDS) for t in x), 4 * len(x)) for x in ws]
        print(f"window level {lab}: windows {len(ws)} (tasks per window {sorted({len(x) for x in ws})}); mean of window means "
              f"{sum(means) / len(means)} = {pts(sum(means) / len(means))} points; window values (points, sorted) "
              f"{[pts(m) for m in sorted(means)]}; positive {sum(m > 0 for m in means)}, "
              f"negative {sum(m < 0 for m in means)}, zero {sum(m == 0 for m in means)}")
    pa = [k for k in WL if (WL[k].get("subcalls_attempted") or 0) == 0 and (Wd[k].get("subcalls_attempted") or 0) == 0]
    pb = [k for k in WL if k not in set(pa)]
    for lab, ks in (("(a) no attempted sub-call", pa), ("(b) attempted sub-call", pb)):
        d = [fc(Wd[k]) - fc(WL[k]) for k in ks]
        print(f"T2 class {lab}: pairs {len(ks)}; contribution {F(sum(d), 160)} = {pts(F(sum(d), 160))} points; "
              f"d1 better / worse / tied {sum(x > 0 for x in d)} / {sum(x < 0 for x in d)} / {sum(x == 0 for x in d)}")
    # --- 131,072 tokens
    h = rows("h131k/results.jsonl")
    hf = rows("h131k/results.jsonl", "h131k_fillin/results.jsonl")
    d131 = arm(rows("stepA131k/results.jsonl", "stepA131k_rerun/results.jsonl"), "lib")
    Pc35, L35, Pc40, L40 = arm(h, "Pc"), arm(h, "L"), arm(hf, "Pc"), arm(hf, "L")
    T35, T40 = complete(Pc35, L35), complete(Pc40, L40, d131)
    print(f"\n== 131,072 tokens (H-131K tasks complete: {len(T35)}; with fill-in and Step A-131K: {len(T40)})")
    base("P' (35 tasks)", Pc35, T35)
    base("L (35 tasks)", L35, T35)
    effect("L - P' (H-131K, 35 tasks)", L35, Pc35, T35)
    for lab, a in (("P' (40 tasks)", Pc40), ("L (40 tasks)", L40), ("d1 (40 tasks)", d131)):
        base(lab, a, T40)
    effect("L - P' (40 tasks, sensitivity)", L40, Pc40, T40)
    effect("d1 - L (Step A-131K)", d131, L40, T40)
    effect("d1 - P' (Delta_P')", d131, Pc40, T40)
    print(f"G3 Step A-131K: {g3(d131, T40)} of {len(T40)} tasks")
    for i, x in enumerate(windows(Pc40, T40), 1):
        effect(f"L - P' (40-task data), window {i}", L40, Pc40, x)


if __name__ == "__main__":
    sys.exit(main())
