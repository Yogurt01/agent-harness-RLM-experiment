"""Robustness: 95% confidence intervals across finished experiments (post-hoc, exploratory; LOG.md, "Robustness:
confidence intervals across finished experiments (post-hoc, exploratory; planned before computing)"). No new test and no
new p-value; no pre-registered reading changes. Prints AGGREGATES only (fractions, points, intervals, task and window
counts); never task ids, text, labels, prompts or replies.

Method (the one already used in the repository): paired task-level percentile bootstrap,
tools/stepa_exploratory.py bootstrap_ci (B = 100,000, RNG seed 20261027), on the per-task difference of fully correct
(score 1.0) averaged over seeds 1-4, tasks in sorted task-id order (as stepa_exploratory.py and pclean_exploratory.py).
The function returns the interval rounded to 1 decimal; full_ci() repeats its exact computation without the rounding,
and every interval is printed in both forms (the script exits 1 if rounding full_ci() differs from bootstrap_ci()).
The Wald intervals of tools/coverage_analysis.py are for odds ratios of a regression, another kind of quantity, and are
outside this analysis.

Data (reused, unchanged): tools/findings_values.py rows / arm / complete / windows build the arms of 16K trec_coarse
(v5 P and L, P', Step A d1, oracle, noisy073 = Step A rows updated by the noisy073 rows, H1, H2), of the window
replication and of 131K (H-131K P' and L, 35 tasks from version 10 and 40 with the fill-in, Step A-131K d1) by the
experiments' data rules (first executed copy, recorded score whatever the status, tasks with all 4 seeds of the arms).
The read-budget arms come from tools/rb_analysis.py Arm (rows selected by depth, arm and cut; first executed copy).
Checks, each giving exit 1 on a difference:
  C1 reproduction: the four intervals already printed are reproduced exactly: Step A d1 - L [-10.6, 2.5] and d1 - P
     [4.4, 22.5] (results/stepA-depth1.md), P' - P [-6.9, 10.6] and L - P' [3.1, 26.2] (results/pclean.md);
  C2 midpoints: every effect's fraction equals outputs/findings_values.txt (16K, window replication, 131K) or
     outputs/rb_followup.txt (read budget).
Sensitivity, window-level (window replication only, T1 and T2): the 8 windows (findings_values.windows, by context
length) are resampled with replacement, keeping the tasks of each window; statistic = mean of the per-task differences
of the resampled tasks; B = 100,000, seed 20261027, the percentile positions of bootstrap_ci. Not possible for the
trec_coarse settings (2 windows each); a line says so.
Self-check: before reading data, the sha256 of the modules used (PINNED) is compared; a difference gives exit 2.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/robustness_ci.py --out outputs/robustness_ci.txt
Exit 0 = done, 1 = a reproduction or midpoint check failed, 2 = self-check or input error.
"""
import argparse, hashlib, importlib.util, os, random, re, sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/stepa_exploratory.py": "1695a798570cc51cb2cf431f20ac960622dc50fd1c21ade3d71aa4022ad7d66f",
    "tools/findings_values.py": "049123a6bb33f157de1593bc6d404f5f851e0f85ae52179c245ac32f7c25447c",
    "tools/rb_analysis.py": "364145abc74184975e7357389013f07519eb3df7d99e2b58a324d49ab960ce27",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/stepa131k_analysis.py": "3afe7dca32283c1902575175be7d7e79c0edeb8948d2c04e29bed64191fc93bf",
    "outputs/findings_values.txt": "191104a2b07ca77dfb41edd2f0a292524445ceac1a349494ef38765d8e424fc7",
    "outputs/rb_followup.txt": "48338bc8b1b2a8e9d4191e24b085dceb028026e4c1413c5a4831b9518fb98858",
}
B, SEED = 100000, 20261027
STATEMENT = (
    "Post-hoc and exploratory. Intervals are 95% paired task-level percentile bootstrap intervals (B = 100,000, seed "
    "20261027), the method already used in the repository; they are not new tests and change no pre-registered reading. "
    "The task-level bootstrap ignores that tasks share context windows (2 windows in each trec_coarse setting; 8 windows "
    "of 5 tasks in the window replication), so the intervals may be too narrow. An interval that includes zero does not "
    "show that there is no effect, and no equivalence margin was set in advance.")
PRINTED = {"Step A d1 - L": [-10.6, 2.5], "Step A d1 - P": [4.4, 22.5], "P' - P": [-6.9, 10.6], "L - P'": [3.1, 26.2]}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def full_ci(diffs, b=None, seed=SEED):
    """stepa_exploratory.bootstrap_ci without the final rounding (same RNG calls, same order, same positions)."""
    b = b or B
    rng, n = random.Random(seed), len(diffs)
    x = [float(d) for d in diffs]
    means = sorted(sum(x[rng.randrange(n)] for _ in range(n)) / n for _ in range(b))
    return [100 * means[int(0.025 * b)], 100 * means[int(0.975 * b) - 1]]


def window_ci(groups, b=None, seed=SEED):
    """Window-level percentile bootstrap: groups = per-window lists of per-task differences, resampled with replacement."""
    b = b or B
    rng, k = random.Random(seed), len(groups)
    g = [[float(d) for d in grp] for grp in groups]
    stats = []
    for _ in range(b):
        pick = [g[rng.randrange(k)] for _ in range(k)]
        vals = [v for grp in pick for v in grp]
        stats.append(sum(vals) / len(vals))
    stats.sort()
    return [100 * stats[int(0.025 * b)], 100 * stats[int(0.975 * b) - 1]]


def diffs(fv, a, b, ts):
    """Per-task (b - a) of fully correct averaged over the 4 seeds, as Fractions, tasks in the given (sorted) order."""
    return [F(sum(fv.fc(b[(t, s)]) for s in fv.SEEDS) - sum(fv.fc(a[(t, s)]) for s in fv.SEEDS), 4) for t in ts]


def fmt_ci(full, rounded):
    return f"[{full[0]:+.4f}, {full[1]:+.4f}] (rounded [{rounded[0]:+.1f}, {rounded[1]:+.1f}])"


def recorded(path, label):
    """Fraction recorded for an effect label in findings_values.txt (\"effect <label>: <fraction> = ...\")."""
    for line in open(path):
        if line.startswith(f"effect {label}: "):
            try:
                return F(line.split(": ", 1)[1].split(" = ", 1)[0])
            except ValueError:
                return None
    return None


def recorded_rb(path, name):
    for line in open(path):
        if line.startswith(name):
            m = re.search(r"fraction'?:? '?(-?\d+(?:/\d+)?)", line)
            return F(m.group(1)) if m else None
    return None


def build(fv, ra, sa, s131):
    """{label: (role, tasks, windows, diffs, baseline, check)} from the experiments' results files."""
    v5 = fv.rows("v5/results.jsonl")
    P, L = fv.arm(v5, "P"), fv.arm(v5, "L")
    Pc = fv.arm(fv.rows("pclean/results.jsonl"), "Pc")
    d1 = fv.arm(fv.rows("stepA/results.jsonl"), "lib")
    orc = fv.arm(fv.rows("oracle/results.jsonl"), "oracle")
    n73 = dict(d1)
    n73.update(fv.arm(fv.rows("noisy/noisy073/results.jsonl"), "noisy073"))
    at = fv.rows("attr/attr/results.jsonl")
    H1, H2 = fv.arm(at, "H1"), fv.arm(at, "H2")
    T = fv.complete(P, L, Pc, d1, orc, n73, H1, H2)
    w = fv.rows("wrep/wrep/results.jsonl")
    WP, WL, Wd = fv.arm(w, "P"), fv.arm(w, "L"), fv.arm(w, "lib")
    TW = fv.complete(WP, WL, Wd)
    h = fv.rows("h131k/results.jsonl")
    hf = fv.rows("h131k/results.jsonl", "h131k_fillin/results.jsonl")
    d131 = fv.arm(fv.rows("stepA131k/results.jsonl", "stepA131k_rerun/results.jsonl"), "lib")
    Pc35, L35, Pc40, L40 = fv.arm(h, "Pc"), fv.arm(h, "L"), fv.arm(hf, "Pc"), fv.arm(hf, "L")
    T35, T40 = fv.complete(Pc35, L35), fv.complete(Pc40, L40, d131)
    out = {}
    def add(label, role, a, b, ts, base, check):
        out[label] = (role, len(ts), len(fv.windows(a, ts)), diffs(fv, a, b, ts), base, check)
    add("16K L - P (G2)", "confirmatory", P, L, T, "P", ("fv", "L - P (G2)"))
    add("16K P' - P (test 3)", "confirmatory", P, Pc, T, "P", ("fv", "P' - P (test 3)"))
    add("16K d1 - L (Step A, Delta_L)", "confirmatory", L, d1, T, "L", ("fv", "d1 - L (Step A)"))
    add("16K d1 - P (Delta_P)", "exploratory", P, d1, T, "P", ("fv", "d1 - P (Delta_P)"))
    add("16K L - P'", "exploratory", Pc, L, T, "P'", None)
    add("16K d1_oracle - d1", "confirmatory", d1, orc, T, "d1", ("fv", "d1_oracle - d1 (oracle)"))
    add("16K oracle - noisy073", "confirmatory", n73, orc, T, "noisy073", ("fv", "oracle - noisy073 (noisy primary)"))
    add("16K noisy073 - d1", "secondary", d1, n73, T, "d1", ("fv", "noisy073 - d1 (noisy secondary)"))
    add("16K A1 = H1 - P", "confirmatory", P, H1, T, "P", ("fv", "H1 - P (A1)"))
    add("16K A2 = L - H2", "confirmatory", H2, L, T, "H2", ("fv", "L - H2 (A2)"))
    add("window replication T1 = L - P", "confirmatory", WP, WL, TW, "P", ("fv", "L - P (T1)"))
    add("window replication T2 = d1 - L", "confirmatory", WL, Wd, TW, "L", ("fv", "d1 - L (T2)"))
    add("128K H-131K L - P' (35 tasks)", "confirmatory", Pc35, L35, T35, "P'", ("fv", "L - P' (H-131K, 35 tasks)"))
    add("128K H-131K L - P' (40 tasks)", "sensitivity (exploratory)", Pc40, L40, T40, "P'", ("fv", "L - P' (40 tasks, sensitivity)"))
    add("128K Step A-131K d1 - L (Delta_L)", "confirmatory", L40, d131, T40, "L", ("fv", "d1 - L (Step A-131K)"))
    add("128K d1 - P' (Delta_P')", "exploratory", Pc40, d131, T40, "P'", ("fv", "d1 - P' (Delta_P')"))
    # read budget (exploratory; the determinism sample failed)
    tasks_all = sorted({k[0] for k in d131})
    newp = [os.path.join(ROOT, p) for p in ("outputs/rb_s1/rb/results.jsonl", "outputs/rba_s1/rb/results.jsonl", "outputs/rba_s2/rb/results.jsonl")]
    refl = [os.path.join(ROOT, p) for p in ("outputs/h131k/results.jsonl", "outputs/h131k_fillin/results.jsonl")]
    refd = [os.path.join(ROOT, p) for p in ("outputs/stepA131k/results.jsonl", "outputs/stepA131k_rerun/results.jsonl")]
    A = {"L-2k": ra.Arm(sa, s131, newp, "0", "L", 2000, tasks_all).runs, "d1-2k": ra.Arm(sa, s131, newp, "1", "lib", 2000, tasks_all).runs,
         "L": ra.Arm(sa, s131, refl, "0", "L", 20000, tasks_all).runs, "d1": ra.Arm(sa, s131, refd, "1", "lib", 20000, tasks_all).runs}
    TR = [t for t in tasks_all if all((t, s) in A[k] for k in A for s in sa.SEEDS)]
    fcs = lambda k, t: sum(A[k][(t, s)]["score"] == 1.0 for s in sa.SEEDS)
    rbw = lambda ts: len({int(t.split("_")[1]) in ra.WINDOW8 for t in ts})
    out["read budget B1 = (d1-2k - L-2k) - (d1 - L)"] = (
        "exploratory (determinism sample failed)", len(TR), rbw(TR),
        [F((fcs("d1-2k", t) - fcs("L-2k", t)) - (fcs("d1", t) - fcs("L", t)), 4) for t in TR], "interaction", ("rb", "B1 = "))
    out["read budget B2 = L-2k - L"] = ("exploratory (determinism sample failed)", len(TR), rbw(TR),
                                        [F(fcs("L-2k", t) - fcs("L", t), 4) for t in TR], "L", ("rb", "B2 = "))
    out["read budget d1-2k - L-2k"] = ("exploratory (determinism sample failed)", len(TR), rbw(TR),
                                       [F(fcs("d1-2k", t) - fcs("L-2k", t), 4) for t in TR], "L-2k", ("rb", "d1-2k - L-2k: "))
    wgroups = {}
    for lab, (a, b) in (("window replication T1 = L - P", (WP, WL)), ("window replication T2 = d1 - L", (WL, Wd))):
        wgroups[lab] = [diffs(fv, a, b, grp) for grp in fv.windows(a, TW)]
    stepa_tasks = sorted({k[0] for k in list(P) + list(L) + list(d1)})
    stepa_tasks = [t for t in stepa_tasks if all((t, s) in r for r in (P, L, d1) for s in fv.SEEDS)]
    pc_tasks = sorted({k[0] for r in (P, L, Pc) for k in r})
    pc_tasks = [t for t in pc_tasks if all((t, s) in r for r in (P, L, Pc) for s in fv.SEEDS)]
    repro = {"Step A d1 - L": diffs(fv, L, d1, stepa_tasks), "Step A d1 - P": diffs(fv, P, d1, stepa_tasks),
             "P' - P": diffs(fv, P, Pc, pc_tasks), "L - P'": diffs(fv, Pc, L, pc_tasks)}
    return out, wgroups, repro


def run(fv, se, ra, sa, s131, fv_txt, rb_txt):
    lines, bad = [STATEMENT, ""], []
    effects, wgroups, repro = build(fv, ra, sa, s131)
    lines.append("== reproduction of the intervals already printed (stepa_exploratory.bootstrap_ci)")
    for k, d in repro.items():
        got = se.bootstrap_ci(d)
        ok = got == PRINTED[k]
        bad += [] if ok else [f"reproduction {k}"]
        lines.append(f"{k}: printed {PRINTED[k]}, reproduced {got}: {'equal' if ok else 'DIFFERENT'}")
    lines.append("")
    lines.append("== effects: fraction, points, 95% interval (full; rounded), tasks, windows, role")
    cis = {}
    for lab, (role, n, nw, d, base, check) in effects.items():
        f = F(sum(d), len(d))
        r, full = se.bootstrap_ci(d), full_ci(d)
        if [round(full[0], 1), round(full[1], 1)] != r:
            bad.append(f"rounding {lab}")
        if check:
            ref = recorded(fv_txt, check[1]) if check[0] == "fv" else recorded_rb(rb_txt, check[1])
            if ref != f:
                bad.append(f"midpoint {lab}")
        cis[lab] = (f, full, r, n, nw)
        lines.append(f"{lab}: {f} = {float(f) * 100:+.4f} points; CI {fmt_ci(full, r)}; tasks {n}; windows {nw}; baseline {base}; role {role}")
    lines.append("")
    lines.append("== sensitivity, window-level (window replication only; 8 windows of 5 tasks resampled)")
    for lab, groups in wgroups.items():
        wf = window_ci(groups)
        lines.append(f"{lab}: task-level CI {fmt_ci(cis[lab][1], cis[lab][2])}; window-level CI [{wf[0]:+.4f}, {wf[1]:+.4f}] "
                     f"(rounded [{round(wf[0], 1):+.1f}, {round(wf[1], 1):+.1f}]); windows {len(groups)}")
    lines.append("window-level bootstrap not done for the trec_coarse settings (16K and 128K): 2 windows each, too few to resample")
    lines.append("")
    lines.append("== summary (a): prompt effect across three settings (descriptive; no pooling, no new p-value)")
    for lab, note in (("16K L - P (G2)", "trec_coarse validation, 16K, upstream root instruction, baseline P"),
                      ("window replication T1 = L - P", "4 other datasets (test split), 16K, dataset-neutral root instruction, baseline P"),
                      ("128K H-131K L - P' (35 tasks)", "trec_coarse validation, 131K, upstream instruction, baseline P' (not P)"),
                      ("128K H-131K L - P' (40 tasks)", "as above with the fill-in runs (sensitivity)")):
        f, full, r, n, nw = cis[lab]
        lines.append(f"{lab}: {float(f) * 100:+.4f} points; CI {fmt_ci(full, r)}; tasks {n}; windows {nw}; {note}")
    lines.append("== summary (b): depth effect with matched prompts (descriptive)")
    for lab, note in (("16K d1 - L (Step A, Delta_L)", "trec_coarse, 16K, baseline L"),
                      ("window replication T2 = d1 - L", "4 other datasets, 16K, neutral instruction, baseline L"),
                      ("128K Step A-131K d1 - L (Delta_L)", "trec_coarse, 131K, baseline L")):
        f, full, r, n, nw = cis[lab]
        lines.append(f"{lab}: {float(f) * 100:+.4f} points; CI {fmt_ci(full, r)}; tasks {n}; windows {nw}; {note}")
    if bad:
        lines.append("CHECKS FAILED: " + ", ".join(bad))
    return (1 if bad else 0), lines


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    badp = [p for p, s in PINNED.items() if (not os.path.exists(os.path.join(ROOT, p))
                                                    or hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest() != s)]
    if badp:
        print("self-check failed, file(s) differ from the pinned sha256: " + ", ".join(badp))
        return 2
    fv = load("findings_values", os.path.join(HERE, "findings_values.py"))
    se = load("stepa_exploratory", os.path.join(HERE, "stepa_exploratory.py"))
    ra = load("rb_analysis", os.path.join(HERE, "rb_analysis.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    s131 = load("stepa131k_analysis", os.path.join(HERE, "stepa131k_analysis.py"))
    code, lines = run(fv, se, ra, sa, s131, os.path.join(ROOT, "outputs", "findings_values.txt"),
                      os.path.join(ROOT, "outputs", "rb_followup.txt"))
    text = "\n".join(["Robustness: 95% intervals across finished experiments (post-hoc, exploratory; aggregates only)"] + lines) + "\n"
    if a.out:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}"); return 2
        open(a.out, "w").write(text)
    print(text, end="")
    return code


if __name__ == "__main__":
    sys.exit(main())
