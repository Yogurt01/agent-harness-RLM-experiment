"""Tests of tools/rb_analysis.py on synthetic rows (no dataset text, no model text; task ids of tools/oolong_pick_h131k.json
and the determinism sample of tools/rb_runs.json, everything else made up).

Base data: L correct in seeds 1-2; d1 in seeds 1-3; L-2k in seed 1; d1-2k in seeds 1-3 on even-indexed tasks and 1-2 on
odd ones. So B1 = (d1-2k - L-2k) - (d1 - L) = +1 on 20 tasks and 0 on 20: +12.5 points, exact p = 2 / 2^20; B2 = -1 on
every task (-25 points). The new file also holds the 16 sample runs at 20,000 (copies of the references), whose arm-L
scores differ from the 2,000-cut rows, so mixing the cuts would change B2.
A1 determinism passes: exit 0; B1 = 1/8 (+12.5 points), p = 2^-19; B2 = -1/4; Holm rejects both; reading = READ_B1_POS
   and READ_B2_DET (-25.0000) verbatim; G3 and G4 met; the reference d1 - L = +25.0.
A2 determinism fails on the results (one sampled run with another response): exit 3, no confirmatory output, the new
   arms' descriptive measures only.
A3 determinism fails on the trajectory only (results identical): exit 3.
A4 a sampled run missing: exit 2 without --after-rerun; exit 3 with it (the check needs all 16).
A5 a new run missing: exit 2 without --after-rerun; with it the task is excluded and reported (39 complete).
A6 a row with another model: exit 4.
A7 readings: B1 negative (READ_B1_NEG); G3 not met (READ_G3 added); G4 not met for L-2k (READ_G4 for L-2k added);
   B2 detected, positive (L-2k correct in every seed: +50 points, READ_B2_DET with the unrounded points).
A8 self-check: a pinned file whose sha256 differs gives exit 2, names the file only and reads no data.
A9 WINDOW8 equals the window-8 ids of the local metadata file (ids and window numbers only; skipped if the git-ignored
   file is absent).

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_rb_analysis.py
"""
import contextlib, copy, importlib.util, io, json, os, sys, tempfile
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []
TASKS = sorted(json.load(open(os.path.join(HERE, "oolong_pick_h131k.json")))["h131k_40"])
RUNS = json.load(open(os.path.join(HERE, "rb_runs.json")))
SAMPLE = [x for h in ("1", "2") for x in RUNS["halves"][h]["determinism_sample"]]


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def row(t, i, s, depth, arm, cut, ok, model="qwen3-4b-instruct-2507", completed=3, stdout=5000):
    rid = f"oolong_{t}_d{depth}_L{cut}_s{s}" + (f"_{arm}" if depth == 0 else "")
    return {"run_id": rid, "task_id": f"oolong_{t}", "depth": depth, "arm": arm, "seed": s, "trunc_limit": cut,
            "model": model, "status": "ok", "score": 1.0 if ok else 0.0, "response": f"r{i}{s}{ok}", "iterations": 3,
            "subcalls_attempted": completed if depth == 1 else 0, "subcalls_completed": completed if depth == 1 else 0,
            "subcalls_failed": 0, "subcalls_blocked": 0, "wall_secs": 10.0,
            "turn_outputs": [{"stdout_chars": [stdout], "block_chars": [min(stdout, cut)]}]}


def base():
    rows = {"L": [], "d1": [], "L-2k": [], "d1-2k": []}
    for i, t in enumerate(TASKS):
        for s in (1, 2, 3, 4):
            rows["L"].append(row(t, i, s, 0, "L", 20000, s <= 2))
            rows["d1"].append(row(t, i, s, 1, "lib", 20000, s <= 3))
            rows["L-2k"].append(row(t, i, s, 0, "L", 2000, s == 1))
            rows["d1-2k"].append(row(t, i, s, 1, "lib", 2000, s <= (3 if i % 2 == 0 else 2)))
    return rows


def write(tmp, name, rows, traj_edit=None):
    d = os.path.join(tmp, name)
    paths = {}
    for part, rs in (("new", rows["L-2k"] + rows["d1-2k"] + rows.get("sample", [])), ("refl", rows["L"]), ("refd", rows["d1"])):
        os.makedirs(os.path.join(d, part))
        p = os.path.join(d, part, "results.jsonl")
        with open(p, "w") as f:
            for r in rs:
                f.write(json.dumps(r) + "\n")
        for r in rs:
            if r["run_id"] in SAMPLE:
                td = os.path.join(d, part, "trajectories", r["run_id"])
                os.makedirs(td, exist_ok=True)
                resp = r["response"] + ("x" if traj_edit and part == "new" and r["run_id"] == traj_edit else "")
                open(os.path.join(td, "t.jsonl"), "w").write(json.dumps({"iteration": 1, "response": resp}) + "\n")
        paths[part] = p
    return paths


def with_sample(rows):
    ref = {r["run_id"]: r for r in rows["L"] + rows["d1"]}
    rows["sample"] = [copy.deepcopy(ref[x]) for x in SAMPLE]
    return rows


def run(m, paths, extra=()):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = m.main(["--new", paths["new"], "--ref-l", paths["refl"], "--ref-d1", paths["refd"], *extra])
    out = buf.getvalue()
    try:
        rep = json.loads(out[:out.rindex("}") + 1])
    except ValueError:
        rep = {}
    return code, rep, out


def main():
    spec = importlib.util.spec_from_file_location("rb_analysis", os.path.join(HERE, "rb_analysis.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    with tempfile.TemporaryDirectory() as tmp:
        code, rep, out = run(m, write(tmp, "a1", with_sample(base())))
        c = rep.get("confirmatory", {})
        b1 = c.get("B1_interaction", {})
        check(f"A1 determinism passes: exit {code}; B1 {b1.get('effect_fc')} p {b1.get('p_exact')}; holm {c.get('holm')}",
              code == 0 and rep["determinism_check"]["passed"] and b1.get("effect_fc") == "1/8"
              and b1.get("p_exact") == round(2 / 2 ** 20, 6) and c["holm"]["B1"]["rejected"]
              and c["holm"]["B2"]["rejected"] and c["B2_L2k_minus_L"]["effect_fc"] == "-1/4"
              and rep["pre_registered_reading"] == [m.READ_B1_POS, m.READ_B2_DET.format(x="-25.0000")]
              and rep["conditions"]["G3_passed"] and all(rep["conditions"]["G4_passed"].values())
              and rep["exploratory"]["reference d1 - L"]["effect_fc_points_unrounded"] == "+25.0000")

        rows = with_sample(base())
        rows["sample"][3]["response"] = "other"
        code, rep, _ = run(m, write(tmp, "a2", rows))
        check(f"A2 determinism fails on the results: exit {code}, {rep.get('determinism_check')}, no confirmatory output",
              code == 3 and rep["determinism_check"]["results_identical"] == 15 and "confirmatory" not in rep
              and "descriptive_new_arms_only" in rep)
        code, rep, _ = run(m, write(tmp, "a3", with_sample(base()), traj_edit=SAMPLE[12]))
        check(f"A3 determinism fails on the trajectory only: exit {code}, {rep.get('determinism_check')}",
              code == 3 and rep["determinism_check"]["results_identical"] == 16 and rep["determinism_check"]["trajectory_identical"] == 15)
        rows = with_sample(base())
        rows["sample"].pop(5)
        p = write(tmp, "a4", rows)
        c1, r1, _ = run(m, p)
        c2, r2, _ = run(m, p, ["--after-rerun"])
        check(f"A4 a sampled run missing: exit {c1} without --after-rerun, {c2} with it",
              c1 == 2 and r1.get("determinism_sample_missing") == 1 and c2 == 3 and r2["determinism_check"]["present"] == 15)
        rows = with_sample(base())
        rows["d1-2k"].pop(17)
        p = write(tmp, "a5", rows)
        c1, _, _ = run(m, p)
        c2, r2, _ = run(m, p, ["--after-rerun"])
        check(f"A5 a new run missing: exit {c1} without --after-rerun; with it {r2.get('tasks_complete')} complete, "
              f"{r2.get('tasks_incomplete')} excluded", c1 == 2 and c2 == 0 and r2["tasks_complete"] == 39 and r2["tasks_incomplete"] == 1)
        rows = with_sample(base())
        rows["L-2k"][0]["model"] = "qwen3-8b"
        code, _, _ = run(m, write(tmp, "a6", rows))
        check(f"A6 another model: exit {code}", code == 4)

        rows = base()  # B1 negative: d1-2k equal to L-2k, reference gap d1 - L = +1 on every task
        for r in rows["d1-2k"]:
            r["score"] = 1.0 if r["seed"] == 1 else 0.0
            r["subcalls_completed"] = 0
        for r in rows["L-2k"]:
            r["turn_outputs"] = [{"stdout_chars": [1500]}]
        code, rep, _ = run(m, write(tmp, "a7a", with_sample(rows)))
        check(f"A7a B1 negative, G3 and G4 (L-2k) not met: exit {code}, readings {len(rep.get('pre_registered_reading', []))}",
              code == 0 and rep["pre_registered_reading"] == [m.READ_B1_NEG, m.READ_B2_DET.format(x="-25.0000"), m.READ_G3,
                                                             m.READ_G4.format(arm="L-2k")])
        rows = base()  # B2 detected, positive: L-2k correct in seeds 1-4 on all tasks (L in seeds 1-2)
        for r in rows["L-2k"]:
            r["score"] = 1.0
        code, rep, _ = run(m, write(tmp, "a7b", with_sample(rows)))
        check(f"A7b B2 detected: {rep.get('pre_registered_reading', [''])[1:2]}",
              code == 0 and rep["pre_registered_reading"][1] == m.READ_B2_DET.format(x="+50.0000")
              and rep["confirmatory"]["B2_L2k_minus_L"]["effect_fc"] == "1/2")

        keep = dict(m.PINNED)
        m.PINNED["tools/noisy_analysis.py"] = "0" * 64
        code, rep, out = run(m, write(tmp, "a8", with_sample(base())))
        m.PINNED = keep
        check("A8 self-check: a pinned file that differs gives exit 2, names the file only, reads no data",
              code == 2 and "tools/noisy_analysis.py" in out and "determinism" not in out and "tasks" not in out)
    meta = os.path.join(HERE, "oolong_val_meta.json")
    if os.path.exists(meta):
        w = {r["id"]: r["context_window_id"] for r in json.load(open(meta)) if r["id"] in TASKS}
        check(f"A9 WINDOW8 = the window-8 ids of the metadata file ({sum(v == 8 for v in w.values())} of 40; the rest window 6)",
              tuple(sorted(i for i, v in w.items() if v == 8)) == m.WINDOW8 and set(w.values()) == {6, 8} and len(w) == 40)
    else:
        print("SKIP A9 (metadata file absent)")
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
