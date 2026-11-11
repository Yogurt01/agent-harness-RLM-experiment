"""Tests of tools/cprime_limit_analysis.py on synthetic rows (no dataset text, no model text).

L1 no run at the limit: h = 0, 0 tasks, the reading line carries h and no confound sentence; the exploratory T2 covers
   all 40 tasks and equals the full T2.
L2 h = 16 (4 tasks x 4 seeds): reading without the confound sentence; exploratory T2 on the other 36 tasks, exact value.
L3 h = 17: the confound sentence is added.
L4 wall_secs >= 900 s and TimeoutExceededError are counted separately from h.
L5 a row with another model: exit 4; an incomplete task is excluded and reported.
L6 self-check: a pinned file whose sha256 differs gives exit 2 and names the file only.

Usage (from experiments/rlm-repro/): python3 -I -B tools/test_cprime_limit_analysis.py
"""
import contextlib, importlib.util, io, json, os, sys, tempfile
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def rows(limited=(), model="qwen3-8b", drop=None):
    """40 tasks x 4 seeds x P, L, d1; L correct for seeds 1-2, d1 correct for seeds 1-3 on even tasks and seeds 1-2 on odd."""
    out = []
    for t in range(40):
        for s in (1, 2, 3, 4):
            for arm, dep in (("P", 0), ("L", 0), ("lib", 1)):
                rid = f"oolong_{t}_d{dep}_L20000_s{s}" + (f"_{arm}" if dep == 0 else "")
                if rid == drop:
                    continue
                ok = (s <= 2) if arm == "L" else ((s <= 3) if t % 2 == 0 else (s <= 2)) if arm == "lib" else s == 1
                lim = dep == 1 and (t, s) in limited
                out.append({"run_id": rid, "task_id": f"oolong_{t}", "depth": dep, "arm": arm, "seed": s, "model": model,
                            "status": "TimeoutExceededError" if lim else "ok", "score": 1.0 if ok else 0.0,
                            "wall_secs": 921.0 if lim else 50.0, "subcalls_limit_blocked": 7 if lim else 0})
    return out


def run(mod, rs, extra=()):
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "results.jsonl")
        with open(p, "w") as f:
            for r in rs:
                f.write(json.dumps(r) + "\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = mod.main(["--results", p, *extra])
    return code, buf.getvalue()


def main():
    spec = importlib.util.spec_from_file_location("cla", os.path.join(HERE, "cprime_limit_analysis.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    full = F(20, 160)  # even tasks +1 per task (seed 3), odd tasks 0: 20 tasks x 1 / (4 x 40)
    code, out = run(m, rows())
    check("L1 h = 0: reading carries h, no confound sentence; exploratory T2 on 40 tasks = full T2",
          code == 0 and "h = 0 of 160 depth-1 runs reached the limit, in 0 tasks" in out and m.EXTRA not in out
          and f"on the 40 complete tasks without a depth-1 seed at the limit: {full}" in out)
    lim16 = {(t, s) for t in (0, 1, 2, 3) for s in (1, 2, 3, 4)}
    code, out = run(m, rows(lim16))
    exp = F(18, 4 * 36)  # tasks 4..39: 18 even tasks with +1
    check(f"L2 h = 16: no confound sentence; exploratory T2 on 36 tasks = {exp}",
          code == 0 and "h = 16 of 160 depth-1 runs reached the limit, in 4 tasks" in out and m.EXTRA not in out
          and f"on the 36 complete tasks without a depth-1 seed at the limit: {exp}" in out)
    code, out = run(m, rows(lim16 | {(4, 1)}))
    check("L3 h = 17: the confound sentence is added", code == 0 and "h = 17 of 160" in out and m.EXTRA in out)
    check("L4 wall_secs >= 900 s and TimeoutExceededError counted separately",
          "wall_secs >= 900 s: 17; with status TimeoutExceededError: 17" in out)
    code4, _ = run(m, rows(model="qwen3-4b-instruct-2507"))
    code5, out5 = run(m, rows(drop="oolong_7_d1_L20000_s3"))
    check("L5 another model: exit 4; an incomplete task excluded and reported",
          code4 == 4 and code5 == 0 and "tasks complete 39, incomplete (excluded) 1" in out5)
    m.PINNED = {"tools/cprime_limit_analysis.py": "0" * 64}
    code, out = run(m, rows())
    check("L6 self-check: a pinned file that differs gives exit 2 and names the file only",
          code == 2 and "tools/cprime_limit_analysis.py" in out and "h =" not in out)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
