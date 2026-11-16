"""Tests of tools/m8b_overflow_sensitivity.py on synthetic rows (no dataset text, no model text; the h40 task ids of
kernel/run_rlm.py with made-up scores).

Synthetic scores: P fully correct at seed 1 only; L at seeds 1-2; d1 at seeds 1-3 on the even-indexed tasks (sorted h40
order) and seeds 1-2 on the odd-indexed ones. So T1 = +1 per task and T2 = +1 on even-indexed tasks, 0 on odd ones.

O1 overflow in one arm: 3 arm-P runs at seed 2 (tasks 0, 1, 2 of the sorted order; session 1 of 2 results files) have
   context_overflow true. Counts P 3 (file 1: 3, file 2: 0), L 0, d1 0; 3 tasks; 37 tasks left; T1 exact 25 and
   T2 exact 450/37 (18 even-indexed tasks of 37), computed here independently; the statement is the first line; no
   "detected", no task id; the --out file holds the same text. The m8b report is given as captured stdout.
O2 no overflow: counts only (0 in every arm), no T1 or T2 line; the m8b report given as its --json file.
O3 a pinned module that differs: exit 2, the file named, nothing computed.
O4 order and once: a missing m8b report, an existing --out file, or a report with another number of complete tasks:
   exit 2, nothing computed.
O5 a row with another model: exit 4.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_m8b_overflow_sensitivity.py
"""
import contextlib, importlib.util, io, json, os, sys, tempfile
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def rows(tasks, overflow=(), model="qwen3-8b"):
    out = []
    for i, t in enumerate(tasks):
        for s in (1, 2, 3, 4):
            for arm, dep in (("P", 0), ("L", 0), ("lib", 1)):
                ok = s == 1 if arm == "P" else s <= 2 if arm == "L" else (s <= 3 if i % 2 == 0 else s <= 2)
                ovf = arm == "P" and (i, s) in overflow
                out.append({"run_id": f"{t}_d{dep}_L20000_s{s}" + (f"_{arm}" if dep == 0 else ""), "task_id": t, "seed": s,
                            "arm": arm, "depth": dep, "model": model, "status": "BadRequestError" if ovf else "ok",
                            "score": 1.0 if ok else 0.0, "context_overflow": ovf, "wall_secs": 50.0})
    return out


def write(path, rs):
    with open(path, "w") as f:
        for r in rs:
            f.write(json.dumps(r) + "\n")
    return path


def main():
    m = load("m8b_overflow_sensitivity", os.path.join(HERE, "m8b_overflow_sensitivity.py"))
    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    tasks = sorted(f"oolong_{i}" for i in r.TASK_SETS["h40"])
    report = {"model": "qwen3-8b", "tasks_complete": 40, "confirmatory_T1_L_minus_P": {"p_exact": 0.5}}

    def run(paths, m8b, out, extra=()):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = m.main(["--results", ",".join(paths), "--m8b-output", m8b, "--out", out, *extra])
        return code, buf.getvalue()

    with tempfile.TemporaryDirectory() as tmp:
        stdout_form = os.path.join(tmp, "m8b_stdout.txt")
        open(stdout_form, "w").write("executed rows 480; ...\nruns missing per arm ...\n" + json.dumps(report, indent=1)
                                     + "\n\nT1 L - P (40 tasks x 4 seeds): ...\n")
        json_form = os.path.join(tmp, "m8b.json")
        json.dump(report, open(json_form, "w"), indent=1)

        rs = rows(tasks, overflow={(0, 2), (1, 2), (2, 2)})
        s1 = write(os.path.join(tmp, "s1.jsonl"), [x for x in rs if tasks.index(x["task_id"]) < 20])
        s2 = write(os.path.join(tmp, "s2.jsonl"), [x for x in rs if tasks.index(x["task_id"]) >= 20])
        out1 = os.path.join(tmp, "o1.txt")
        code, out = run([s1, s2], stdout_form, out1)
        keep = list(range(3, 40))
        t1 = F(100 * len(keep), 4 * len(keep))
        t2 = F(100 * sum(i % 2 == 0 for i in keep), 4 * len(keep))
        check(f"O1 overflow in arm P only: exit {code}; P 3 (file 1: 3), L 0, d1 0; 3 tasks; 37 left; T1 {t1}, T2 {t2}; "
              f"statement first; no 'detected', no task id; --out = stdout",
              code == 0 and out.splitlines()[0] == m.STATEMENT and "  P: 3 of 160 executed runs; per file 1: 3, 2: 0" in out
              and "  L: 0 of 160" in out and "  d1: 0 of 160" in out and "in any arm: 3 (3 of them complete)" in out
              and "(iii) tasks left: 37 of the 40 complete tasks" in out
              and f"T1 = L - P without the overflow tasks (37 tasks x 4 seeds): +25.0 points fully correct (exact {t1})" in out
              and f"T2 = d1 - L without the overflow tasks (37 tasks x 4 seeds): {float(t2):+.1f} points fully correct (exact {t2})" in out
              and "18 up / 0 down / 19 tied, exact p uncorrected" in out
              and "detected" not in out.lower() and "oolong_" not in out and open(out1).read() == out)
        code, out = run([write(os.path.join(tmp, "n.jsonl"), rows(tasks))], json_form, os.path.join(tmp, "o2.txt"))
        check(f"O2 no overflow: exit {code}; counts only, no T1 or T2 line",
              code == 0 and "  P: 0 of 160" in out and "in any arm: 0" in out and "counts only" in out
              and "T1 =" not in out and "T2 =" not in out and "detected" not in out.lower())
        keep_pin = dict(m.PINNED)
        m.PINNED["tools/m8b_analysis.py"] = "0" * 64
        code, out = run([s1, s2], json_form, os.path.join(tmp, "o3.txt"))
        m.PINNED = keep_pin
        check(f"O3 a pinned module differs: exit {code}, file named, nothing computed",
              code == 2 and "tools/m8b_analysis.py" in out and "context_overflow" not in out
              and not os.path.exists(os.path.join(tmp, "o3.txt")))
        bad_report = os.path.join(tmp, "m8b_bad.json")
        json.dump({**report, "tasks_complete": 39}, open(bad_report, "w"))
        res = [run([s1, s2], os.path.join(tmp, "missing.json"), os.path.join(tmp, "o4a.txt")),
               run([s1, s2], json_form, out1),
               run([s1, s2], bad_report, os.path.join(tmp, "o4c.txt"))]
        check(f"O4 missing m8b report / existing --out / disagreeing report: exits {[c for c, _ in res]}, nothing computed",
              all(c == 2 and "context_overflow" not in o for c, o in res))
        code, out = run([write(os.path.join(tmp, "x.jsonl"), rows(tasks, model="qwen3-4b-instruct-2507"))], json_form,
                        os.path.join(tmp, "o5.txt"))
        check(f"O5 another model: exit {code}", code == 4)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
