"""Tests of tools/rb_followup.py on synthetic rows (the builders of tools/test_rb_analysis.py; no dataset text, no model
text). Base data (test_rb_analysis): B1 = 1/8, B2 = -1/4, d1-2k - L-2k = +1/2 on even tasks ... as built there.

F1 exit-3 branch: the fixed text EXPLORATORY_TEXT printed verbatim, B1 fraction 1/8 and B2 -1/4, all five contrasts
   with up/down/tied and an uncorrected exact p, per-window lines; the word "detected" appears nowhere.
F2 exit-0 branch: h, wall_secs > 900 and sub-call statistics only; no part (ii) score lines, no part (iii).
F3 outputs/rb_analysis.txt missing: exit 2, nothing computed.
F4 a pinned module that differs: exit 2, the file named, no data read.
F5 a task with a missing d1-2k run is excluded: 39 complete, 1 excluded.
F6 h: 3 d1-2k rows with subcalls_limit_blocked >= 1 in 2 tasks -> "h = 3 ... in 2 tasks"; wall_secs > 900 counted per arm.
F7 rb_analysis exit 2 or 4, or an exit code that disagrees with the content: refused (exit 2).
F8 another model: exit 4.
F9 the real strings: tools/rb_analysis.py's own main() on synthetic data writes the output file (stdout, then
   "exit code: <n>"; stderr kept apart): a sample with another response gives exit 3 and the follow-up takes branch
   (iii); identical samples give exit 0 and the follow-up prints no part (iii).

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_rb_followup.py
"""
import contextlib, importlib.util, io, os, sys, tempfile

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


def main():
    fu = load("rb_followup", os.path.join(HERE, "rb_followup.py"))
    tra = load("test_rb_analysis", os.path.join(HERE, "test_rb_analysis.py"))

    def rbfile(tmp, name, code, content):
        p = os.path.join(tmp, name)
        open(p, "w").write(content + f"\nexit code: {code}\n")
        return p

    def run(paths, rbpath, extra=()):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = fu.main(["--new", paths["new"], "--ref-l", paths["refl"], "--ref-d1", paths["refd"], "--rb-analysis", rbpath, *extra])
        return code, buf.getvalue()

    with tempfile.TemporaryDirectory() as tmp:
        rb3 = rbfile(tmp, "rb3.txt", 3, '{"refused": "determinism check failed: no confirmatory analysis"}')
        rb0 = rbfile(tmp, "rb0.txt", 0, '{"confirmatory": {}}')
        p = tra.write(tmp, "f1", tra.with_sample(tra.base()))
        code, out = run(p, rb3)
        check(f"F1 exit-3 branch: verbatim text, B1 1/8, B2 -1/4, five contrasts, per window, no 'detected' (exit {code})",
              code == 0 and fu.EXPLORATORY_TEXT in out and "B1 = (d1-2k - L-2k) - (d1 - L): fraction 1/8" in out
              and "B2 = L-2k - L: {'fraction': '-1/4'" in out and out.count("exact_p_uncorrected") == 4
              and "exact p uncorrected" in out and "window 6:" in out and "window 8:" in out and "detected" not in out.lower()
              and "Holm" not in out)
        code, out = run(p, rb0)
        check(f"F2 exit-0 branch: no part (ii) score lines, no part (iii) (exit {code})",
              code == 0 and "h = " in out and "wall_secs > 900" in out and "sub-call statistics" in out
              and fu.EXPLORATORY_TEXT not in out and "fully correct" not in out and "B1" not in out)
        code, out = run(p, os.path.join(tmp, "missing.txt"))
        check(f"F3 missing rb_analysis output: exit {code}, nothing computed", code == 2 and "h = " not in out)
        keep = dict(fu.PINNED)
        fu.PINNED["tools/stepa_analysis.py"] = "0" * 64
        code, out = run(p, rb3)
        fu.PINNED = keep
        check("F4 a pinned module differs: exit 2, file named, no data read",
              code == 2 and "tools/stepa_analysis.py" in out and "h = " not in out)
        rows = tra.with_sample(tra.base())
        rows["d1-2k"].pop(17)
        code, out = run(tra.write(tmp, "f5", rows), rb3)
        check(f"F5 a task with a missing run is excluded (exit {code})", code == 0 and "complete (all 4 seeds of all 4 arms) 39; excluded 1" in out)
        rows = tra.with_sample(tra.base())
        for r in rows["d1-2k"][:3] + rows["d1-2k"][4:5]:
            r["subcalls_limit_blocked"] = 0
        for i in (0, 1, 4):  # task 0 seeds 1-2, task 1 seed 1
            rows["d1-2k"][i]["subcalls_limit_blocked"] = 5
        rows["d1-2k"][0]["wall_secs"] = 5424.6
        rows["L"][0]["wall_secs"] = 950.0
        rows["L"][1]["wall_secs"] = 901.0
        code, out = run(tra.write(tmp, "f6", rows), rb3)
        check("F6 h = 3 in 2 tasks; wall_secs > 900: d1-2k 1, L 2",
              "h = 3 d1-2k runs with >= 1 limit-blocked sub-call, in 2 tasks" in out and "d1-2k 1 of 160" in out and "L 2 of 160" in out)
        ok = True
        for name, c, content in (("rb2", 2, '{"refused": "incomplete data"}'), ("rb4", 4, '{"refused": "model"}'),
                                 ("rbx", 3, '{"confirmatory": {}}')):
            code, out = run(p, rbfile(tmp, name + ".txt", c, content))
            ok &= code == 2 and "nothing is computed" in out and "h = " not in out
        check("F7 rb_analysis exit 2, 4, or an exit code disagreeing with the content: refused (exit 2)", ok)
        rows = tra.with_sample(tra.base())
        rows["L-2k"][0]["model"] = "qwen3-8b"
        code, out = run(tra.write(tmp, "f8", rows), rb3)
        check(f"F8 another model: exit {code}", code == 4)
        ra = load("rb_analysis_real", os.path.join(HERE, "rb_analysis.py"))

        def real_rb(paths, name):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                c = ra.main(["--new", paths["new"], "--ref-l", paths["refl"], "--ref-d1", paths["refd"], "--after-rerun"])
            f = os.path.join(tmp, name)
            open(f, "w").write(buf.getvalue() + f"exit code: {c}\n")
            return c, f
        rows = tra.with_sample(tra.base())
        rows["sample"][3]["response"] = "other"
        p3 = tra.write(tmp, "f9a", rows)
        c3, f3 = real_rb(p3, "real3.txt")
        code3, out3 = run(p3, f3)
        p0 = tra.write(tmp, "f9b", tra.with_sample(tra.base()))
        c0, f0 = real_rb(p0, "real0.txt")
        code0, out0 = run(p0, f0)
        check(f"F9 real rb_analysis output: exit {c3} -> branch (iii) (follow-up exit {code3}); exit {c0} -> no part (iii) "
              f"(follow-up exit {code0})",
              c3 == 3 and code3 == 0 and fu.EXPLORATORY_TEXT in out3 and "exit code 3" in out3
              and c0 == 0 and code0 == 0 and fu.EXPLORATORY_TEXT not in out0 and "exit code 0" in out0)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
