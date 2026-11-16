"""Tests of tools/robustness_ci.py on a synthetic outputs/ tree (no dataset text; made-up ids, scores and lengths).

R1 full_ci rounded to 1 decimal equals stepa_exploratory.bootstrap_ci on the same differences (several inputs).
R2 window_ci: windows with identical means give a degenerate interval at that mean; a window-level interval is at least
   as wide as the task-level one when the windows differ in mean and are internally constant.
R3 the whole run on the synthetic tree, with the "already printed" intervals replaced by the values bootstrap_ci gives
   on the synthetic data and the reference files written from independently recomputed fractions: exit 0; every
   effect printed with both interval forms; the statement verbatim; the trec_coarse window-level line; no "equivalen"
   outside the statement; no task id printed.
R4 a reproduction interval that differs: exit 1, named.
R5 a midpoint that differs from the reference file: exit 1, named.
R6 self-check: a pinned file whose sha256 differs gives exit 2 before any data is read.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_robustness_ci.py
"""
import contextlib, functools, importlib.util, io, json, os, random, sys, tempfile
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []
SMALL = 3000


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def write(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def tree(root, ra):
    rng = random.Random(7)
    out = os.path.join(root, "outputs")
    t16 = [f"oolong_{14000000 + i}" for i in range(40)]
    ctx16 = {t: (1000 if i % 2 else 2000) for i, t in enumerate(t16)}
    def r16(arm, depth, p):
        return [{"run_id": f"{t}_d{depth}_s{s}_{arm}", "task_id": t, "seed": s, "arm": arm, "depth": depth, "status": "ok",
                 "score": 1.0 if rng.random() < p else 0.0, "context_chars": ctx16[t], "model": ra.MODEL, "trunc_limit": 20000}
                for t in t16 for s in (1, 2, 3, 4)]
    write(f"{out}/v5/results.jsonl", r16("P", 0, .25) + r16("L", 0, .42))
    write(f"{out}/pclean/results.jsonl", r16("Pc", 0, .27))
    write(f"{out}/stepA/results.jsonl", r16("lib", 1, .38))
    write(f"{out}/oracle/results.jsonl", r16("oracle", 1, .5))
    write(f"{out}/noisy/noisy073/results.jsonl", [r for r in r16("noisy073", 1, .42) if r["seed"] <= 2])
    write(f"{out}/attr/attr/results.jsonl", r16("H1", 0, .31) + r16("H2", 0, .33))
    tw = [f"oolong_{9000000 + i}" for i in range(40)]
    ctxw = {t: 3000 + i // 5 for i, t in enumerate(tw)}
    def rw(arm, depth, p):
        return [{"run_id": f"{t}_d{depth}_s{s}_{arm}", "task_id": t, "seed": s, "arm": arm, "depth": depth, "status": "ok",
                 "score": 1.0 if rng.random() < p else 0.0, "context_chars": ctxw[t]} for t in tw for s in (1, 2, 3, 4)]
    write(f"{out}/wrep/wrep/results.jsonl", rw("P", 0, .37) + rw("L", 0, .44) + rw("lib", 1, .48))
    t131 = [f"oolong_{i}" for i in sorted(json.load(open(os.path.join(HERE, "oolong_pick_h131k.json")))["h131k_40"])]
    def r131(arm, depth, p, cut=20000, skip=()):
        return [{"run_id": f"{t}_d{depth}_L{cut}_s{s}" + (f"_{arm}" if depth == 0 else ""), "task_id": t, "seed": s, "arm": arm,
                 "depth": depth, "status": "skipped_budget" if t in skip else "ok", "score": 1.0 if rng.random() < p else 0.0,
                 "context_chars": 5000 + (int(t.split("_")[1]) in ra.WINDOW8), "model": ra.MODEL, "trunc_limit": cut}
                for t in t131 for s in (1, 2, 3, 4)]
    skip = set(t131[-5:])
    write(f"{out}/h131k/results.jsonl", r131("Pc", 0, .18, skip=skip) + r131("L", 0, .28, skip=skip))
    write(f"{out}/h131k_fillin/results.jsonl", [r for r in r131("Pc", 0, .18) + r131("L", 0, .28) if r["task_id"] in skip])
    d1 = r131("lib", 1, .34)
    write(f"{out}/stepA131k/results.jsonl", d1[:80])
    write(f"{out}/stepA131k_rerun/results.jsonl", d1[80:])
    new = r131("L", 0, .3, cut=2000) + r131("lib", 1, .32, cut=2000)
    write(f"{out}/rb_s1/rb/results.jsonl", new[:100])
    write(f"{out}/rba_s1/rb/results.jsonl", new[100:220])
    write(f"{out}/rba_s2/rb/results.jsonl", new[220:])
    return out


def refs(m, fv, ra, sa, s131, out_dir):
    """Reference files written from fractions recomputed here independently of robustness_ci.diffs."""
    effects, _, _ = m.build(fv, ra, sa, s131)
    fv_lines, rb_lines = [], []
    labels = {"16K L - P (G2)": "L - P (G2)", "16K P' - P (test 3)": "P' - P (test 3)", "16K d1 - L (Step A, Delta_L)": "d1 - L (Step A)",
              "16K d1 - P (Delta_P)": "d1 - P (Delta_P)", "16K d1_oracle - d1": "d1_oracle - d1 (oracle)",
              "16K oracle - noisy073": "oracle - noisy073 (noisy primary)", "16K noisy073 - d1": "noisy073 - d1 (noisy secondary)",
              "16K A1 = H1 - P": "H1 - P (A1)", "16K A2 = L - H2": "L - H2 (A2)", "window replication T1 = L - P": "L - P (T1)",
              "window replication T2 = d1 - L": "d1 - L (T2)", "128K H-131K L - P' (35 tasks)": "L - P' (H-131K, 35 tasks)",
              "128K H-131K L - P' (40 tasks)": "L - P' (40 tasks, sensitivity)", "128K Step A-131K d1 - L (Delta_L)": "d1 - L (Step A-131K)",
              "128K d1 - P' (Delta_P')": "d1 - P' (Delta_P')"}
    for lab, ref in labels.items():
        d = effects[lab][3]
        fv_lines.append(f"effect {ref}: {sum(d, F(0)) / len(d)} = x points")
    for lab, name in (("read budget B1 = (d1-2k - L-2k) - (d1 - L)", "B1 = (d1-2k - L-2k) - (d1 - L): fraction "),
                      ("read budget B2 = L-2k - L", "B2 = L-2k - L: {'fraction': '"), ("read budget d1-2k - L-2k", "d1-2k - L-2k: {'fraction': '")):
        d = effects[lab][3]
        rb_lines.append(f"{name}{sum(d, F(0)) / len(d)}" + ("" if name.endswith("fraction ") else "'}"))
    open(os.path.join(out_dir, "fv.txt"), "w").write("\n".join(fv_lines) + "\n")
    open(os.path.join(out_dir, "rb.txt"), "w").write("\n".join(rb_lines) + "\n")
    return os.path.join(out_dir, "fv.txt"), os.path.join(out_dir, "rb.txt")


def main():
    m = load("robustness_ci", os.path.join(HERE, "robustness_ci.py"))
    se = load("stepa_exploratory", os.path.join(HERE, "stepa_exploratory.py"))
    fv = load("findings_values", os.path.join(HERE, "findings_values.py"))
    ra = load("rb_analysis", os.path.join(HERE, "rb_analysis.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    s131 = load("stepa131k_analysis", os.path.join(HERE, "stepa131k_analysis.py"))
    rng = random.Random(3)
    ok = True
    for n in (5, 22, 40):
        d = [F(rng.randint(-4, 4), 4) for _ in range(n)]
        full, r = m.full_ci(d, b=SMALL), se.bootstrap_ci(d, B=SMALL)
        ok &= [round(full[0], 1), round(full[1], 1)] == r
    check("R1 full_ci rounded = bootstrap_ci", ok)
    same = m.window_ci([[F(1, 4), F(1, 4)], [F(0), F(1, 2)], [F(1, 2), F(0)]], b=SMALL)
    groups = [[F(k - 4, 4)] * 5 for k in range(8)]
    wide, narrow = m.window_ci(groups, b=SMALL), m.full_ci([x for g in groups for x in g], b=SMALL)
    check(f"R2 window_ci: equal window means -> degenerate {same}; window-level {[round(x, 2) for x in wide]} at least as wide "
          f"as task-level {[round(x, 2) for x in narrow]}",
          abs(same[0] - 25) < 1e-9 and abs(same[1] - 25) < 1e-9 and wide[0] <= narrow[0] + 1e-9 and wide[1] >= narrow[1] - 1e-9)
    se.bootstrap_ci = functools.partial(se.bootstrap_ci, B=SMALL)
    m.B = SMALL
    with tempfile.TemporaryDirectory() as tmp:
        fv.OUT = tree(tmp, ra)
        m.ROOT = tmp
        fvt, rbt = refs(m, fv, ra, sa, s131, tmp)
        _, _, repro = m.build(fv, ra, sa, s131)
        keep = dict(m.PRINTED)
        m.PRINTED = {k: se.bootstrap_ci(d) for k, d in repro.items()}
        code, lines = m.run(fv, se, ra, sa, s131, fvt, rbt)
        out = "\n".join(lines)
        n_eff = sum(1 for l in lines if "; role " in l)
        check(f"R3 synthetic run: exit {code}; {n_eff} effects with both interval forms; statement verbatim; trec window line; "
              f"no task id; 'equivalen' only in the statement",
              code == 0 and n_eff == 19 and out.count("(rounded [") >= 19 + 2 and lines[0] == m.STATEMENT
              and "window-level bootstrap not done for the trec_coarse settings" in out and "oolong_" not in out
              and out.replace(m.STATEMENT, "").lower().count("equivalen") == 0 and "summary (a)" in out and "summary (b)" in out)
        m.PRINTED = dict(m.PRINTED)
        m.PRINTED["P' - P"] = [-99.9, 99.9]
        code, lines = m.run(fv, se, ra, sa, s131, fvt, rbt)
        check(f"R4 a reproduction interval differs: exit {code}, named", code == 1 and "reproduction P' - P" in lines[-1])
        m.PRINTED = {k: se.bootstrap_ci(d) for k, d in repro.items()}
        t = open(fvt).read().replace("effect L - P (T1): ", "effect L - P (T1): 999/1 #", 1)
        open(fvt, "w").write(t)
        code, lines = m.run(fv, se, ra, sa, s131, fvt, rbt)
        check(f"R5 a midpoint differs: exit {code}, named", code == 1 and "midpoint window replication T1 = L - P" in lines[-1])
        m.PRINTED = keep
    keep = dict(m.PINNED)
    m.PINNED["tools/findings_values.py"] = "0" * 64
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = m.main([])
    m.PINNED = keep
    check(f"R6 self-check: exit {code}, file named, nothing computed",
          code == 2 and "tools/findings_values.py" in buf.getvalue() and "effects" not in buf.getvalue())
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
