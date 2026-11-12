"""Pre-registered analysis of the read-budget x depth experiment at 128K (family "read budget";
docs/gap1-go-stop-rules.md, "Read budget x depth at 128K"; PROPOSED 2026-11-12, written before any run). Reuses
tools/stepa_analysis.py (read, compare, exact_p, mc_p, fc_points, process), tools/stepa131k_analysis.py (rows_of,
binding, subcall_stats), tools/oracle_analysis.py (holm) and tools/noisy_analysis.py (traj_hash) without modifying them.
Prints AGGREGATES only (counts, points, p-values); never task ids, context text, questions, labels, gold answers,
prompts, replies or model text.

Arms (Qwen3-4B-Instruct-2507, 131,072-token trec_coarse tasks, the 40 H-131K tasks, seeds 1-4):
  L-2k  depth 0, arm L, 2,000-character cut (new; --new files, rows depth 0, arm L, trunc_limit 2000);
  d1-2k depth 1, library prompt, 2,000-character cut (new; --new files, rows depth 1, trunc_limit 2000);
  L     depth 0, arm L, 20,000 (reference: H-131K plus fill-in, --ref-l);
  d1    depth 1, 20,000 (reference: Step A-131K plus its re-run, --ref-d1).
Determinism check (decides whether the references may be reused): the 16 run ids of tools/rb_runs.json
("determinism_sample", 8 L + 8 d1 at 20,000) as executed in the new sessions (--new) against their reference copies:
identical = the same (response, iterations, subcalls_attempted, score) AND the same trajectory hash (sha256 of the root
responses, tools/noisy_analysis.py traj_hash). Passed only if all 16 are present and identical in both senses. If it
fails, no confirmatory analysis is made (exit 3; only the new arms' descriptive measures are printed); an in-session
reference run needs a separate approval.
Confirmatory (only if the determinism check passed): per task, fully correct (score 1.0) summed over the 4 seeds;
exact two-sided sign-flip test with the task as unit (stepa_analysis.exact_p); Holm over {B1, B2} (oracle_analysis.holm):
  B1 interaction I = (d1-2k - L-2k) - (d1 - L), per task an integer in [-8, 8]; effect = sum / (4 x tasks) in points;
  B2 = L-2k - L (stepa_analysis.compare).
  Secondary: the same with mean score (Monte Carlo, 200,000 sign flips, seed 20261026).
Conditions: G3 for d1-2k (>= 5 of the tasks with >= 1 completed sub-call in >= 2 of the 4 seeds; otherwise depth 1 at
the 2,000 cut is read as "availability, not use"); G4 for each new arm (the 2,000 cut removes more than 10 characters
in >= 1 turn in >= 3 tasks, stepa131k_analysis.binding; otherwise that arm's cut part is untested).
Readings: the texts READ_* below, printed verbatim (they are the pre-registered readings).
Exploratory (no confirmatory claim, uncorrected p-values): d1-2k - d1; d1-2k - L-2k; the reference effect d1 - L
(unrounded); binding counts at 2,000 and 5,000 per arm; process measures per arm; sub-call statistics of d1-2k and d1
(including context overflows and sub-call errors reporting a maximum context length, counts only); per window (6 and 8;
window and session are confounded: tasks 1-20 hold 18 of the 18 window-8 tasks).
Data rules (as H-131K / Step A-131K): the first executed copy of a run id is used (files read in the order given; rows
with status skipped_budget are not executed); a run counts with its recorded score whatever its status; every row used
must carry the model qwen3-4b-instruct-2507 (else exit 4); runs not executed are re-run in at most one re-run session
(with approval) BEFORE the analysis; without --after-rerun the script refuses incomplete data (exit 2); after it,
incomplete tasks are excluded and reported. The analysis runs once.
Self-check: before reading any data the script compares the sha256 of the modules and lists it imports (PINNED) and
refuses (exit 2) if one differs, naming the file only.

Usage (from experiments/rlm-repro/):
  .venv/bin/python -I -B tools/rb_analysis.py --new outputs/rb_s1/rb/results.jsonl,outputs/rb_s2/rb/results.jsonl
      [--after-rerun]   (--ref-l and --ref-d1 default to the reference files of tools/rb_runs.json)
Stand-in dry run (the output is meaningless; it checks that the script runs on real files): H-131K arm P' as L-2k and
Step A-131K d1 as d1-2k, both at 20,000; the determinism sample is then compared with itself (passes by construction):
  .venv/bin/python -I -B tools/rb_analysis.py --new outputs/h131k/results.jsonl,outputs/h131k_fillin/results.jsonl,\
outputs/stepA131k/results.jsonl,outputs/stepA131k_rerun/results.jsonl --l2k-arm Pc --new-cut 20000
  (B2 = P' - L = -10.0 and B1 = L - P' = +10.0 by construction; reference d1 - L = +5.625.)
Exit 0 = analysed, 2 = input / self-check / incomplete data, 3 = determinism check failed, 4 = wrong model.
"""
import argparse, hashlib, importlib.util, json, os, sys, tempfile
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # imported modules and read lists (sha256 of 2026-11-12)
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/stepa131k_analysis.py": "3afe7dca32283c1902575175be7d7e79c0edeb8948d2c04e29bed64191fc93bf",
    "tools/oracle_analysis.py": "511d81fc13d45e2747c309741dee846842772fe1ed1f2803416151a9526489d9",
    "tools/noisy_analysis.py": "211b7b1cf4660af57b9439bea24bdba245431347453347769bb2f2c921f59c3c",
    "tools/rb_runs.json": "4ea3405e180a9f982bcf4ce47a4bbb751dbbb0d3441cf57af40ee882296b61ee",
    "tools/oolong_pick_h131k.json": "8a8307d7255bf432adf27ff53b413d1edee8e3c7e3b013576b3dee0dae5b7db3",
}
MODEL = "qwen3-4b-instruct-2507"
SEEDS = ("1", "2", "3", "4")
G3_MIN_TASKS, G3_MIN_SEEDS, G4_MIN_TASKS = 5, 2, 3
# context window of each H-131K task (metadata only; ids of window 8, the other 22 are window 6; from the shard's
# context_window_id, checked against the local metadata file by tools/test_rb_analysis.py when it exists)
WINDOW8 = (17000208, 17000210, 17000211, 17000213, 17000216, 17000217, 17000219, 17000221, 17000222, 17000223, 17000224,
           17000225, 17000226, 17000227, 17000228, 17000229, 17000230, 17000231)
READ_B1_POS = ("B1 detected, positive: the depth-1 advantage over depth 0 is larger when the root reads at most 2,000 "
               "characters of REPL output per turn than at 20,000; part of the measured recursion benefit at 128K comes "
               "from information access.")
READ_B1_NEG = ("B1 detected, negative: the depth-1 advantage over depth 0 is smaller when the root reads at most 2,000 "
               "characters of REPL output per turn than at 20,000; the measured recursion benefit at 128K does not grow "
               "when the root reads less, so it is not explained by information access in the sense tested here.")
READ_B1_NOT = ("B1 not detected: no interaction of read budget and depth of at least the MDE (about 18 points at equal "
               "noise, 20.6 at 1.5 times the noise) was detected at 128K; not detected is not evidence of no effect.")
READ_B2_DET = ("B2 detected: the 2,000-character cut changes the depth-0 score (arm L) at 128K; L-2k - L = {x} points.")
READ_B2_NOT = ("B2 not detected: no change of the depth-0 score (arm L) at 128K of at least the MDE (about 13 points) by "
               "the 2,000-character cut was detected; not detected is not evidence of no effect.")
READ_G3 = "G3 not met for d1-2k: depth 1 at the 2,000-character cut is read as availability, not use."
READ_G4 = "G4 not met for {arm}: the 2,000-character cut removed more than 10 characters in fewer than 3 tasks; the cut part of {arm} is untested."
MDE_NOTE = ("MDE (results/power-mde-16k.md, 40 tasks x 4 seeds, 16K depth-0 noise): interaction 18.0 points at equal "
            "noise, 20.6 at 1.5 times the noise; B2 about 13 points. Noise at 131K is unverified.")


def verify(pinned, root=ROOT):
    return [p for p, s in pinned.items()
            if not os.path.exists(os.path.join(root, p)) or hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest() != s]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Arm:
    """Rows of one arm (depth, arm, trunc_limit) from files in order: a temporary file with exactly those rows (file
    order kept) is read by stepa_analysis.read and stepa131k_analysis.rows_of, so their data rules apply unchanged."""

    def __init__(self, sa, s131, paths, depth, arm, cut, tasks):
        self.raw = {}  # run_id -> (row, results path), first executed copy
        with tempfile.TemporaryDirectory() as tmp:
            sel = os.path.join(tmp, "rows.jsonl")
            with open(sel, "w") as f:
                for p in paths:
                    for line in open(p):
                        try:
                            d = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if str(d.get("depth")) == depth and str(d.get("arm")) == arm and d.get("trunc_limit") == cut:
                            f.write(line if line.endswith("\n") else line + "\n")
                            if d.get("status") not in (None, "", "skipped_budget") and d.get("run_id"):
                                self.raw.setdefault(d["run_id"], (d, p))
            self.runs, self.dup = sa.read(sel, depth, arm)
            self.rows = s131.rows_of([sel], depth, arm, set(tasks))
        self.models = {d.get("model") for d, _ in self.raw.values() if str(d.get("task_id")) in tasks}


def first_rows(paths):
    out = {}
    for p in paths:
        for line in open(p):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("status") not in (None, "", "skipped_budget") and d.get("run_id"):
                out.setdefault(d["run_id"], (d, p))
    return out


def determinism(na, sample, new_paths, ref_paths):
    new, ref = first_rows(new_paths), first_rows(ref_paths)
    sig = lambda d: (d.get("response"), d.get("iterations"), d.get("subcalls_attempted"), d.get("score"))
    res = {"sampled": len(sample), "present": 0, "results_identical": 0, "trajectory_identical": 0}
    for rid in sample:
        if rid not in new or rid not in ref:
            continue
        res["present"] += 1
        (dn, pn), (dr, pr) = new[rid], ref[rid]
        res["results_identical"] += sig(dn) == sig(dr)
        th = na.traj_hash(pn, rid)
        res["trajectory_identical"] += th is not None and th == na.traj_hash(pr, rid)
    res["passed"] = res["present"] == res["results_identical"] == res["trajectory_identical"] == len(sample) > 0
    return res


def fc_sum(r, t):
    return sum(r[(t, s)]["score"] == 1.0 for s in SEEDS)


def interaction(L2k, D2k, L, D1, tasks, sa):
    I = [(fc_sum(D2k, t) - fc_sum(L2k, t)) - (fc_sum(D1, t) - fc_sum(L, t)) for t in tasks]
    ms = lambda r, t: sum(r[(t, s)]["score"] for s in SEEDS)
    E = [((ms(D2k, t) - ms(L2k, t)) - (ms(D1, t) - ms(L, t))) / len(SEEDS) for t in tasks]
    return {"effect_fc": F(sum(I), len(SEEDS) * len(tasks)), "tasks_up": sum(x > 0 for x in I),
            "tasks_down": sum(x < 0 for x in I), "tasks_tied": sum(x == 0 for x in I), "p_exact": sa.exact_p(I),
            "effect_mean_score_points": round(100 * sum(E) / len(tasks), 1), "_I": I, "_E": E}


def pts(fr):
    return f"{float(fr) * 100:+.4f}"


def exact_effect(c):
    return F(sum(c["_D"]), len(SEEDS) * len(c["_D"]))


def analyse(a, mods):
    sa, s131, oa, na = mods
    runs_list = json.load(open(os.path.join(HERE, "rb_runs.json")))
    tasks_all = [f"oolong_{i}" for i in sorted(json.load(open(os.path.join(HERE, "oolong_pick_h131k.json")))["h131k_40"])]
    new_p = [p for p in a.new.split(",") if p]
    ref_l = [p for p in (a.ref_l or ",".join(os.path.join(ROOT, x) for x in runs_list["reference_files"]["L"])).split(",") if p]
    ref_d = [p for p in (a.ref_d1 or ",".join(os.path.join(ROOT, x) for x in runs_list["reference_files"]["d1"])).split(",") if p]
    arms = {"L-2k": Arm(sa, s131, new_p, "0", a.l2k_arm, a.new_cut, tasks_all),
            "d1-2k": Arm(sa, s131, new_p, "1", "lib", a.new_cut, tasks_all),
            "L": Arm(sa, s131, ref_l, "0", "L", 20000, tasks_all),
            "d1": Arm(sa, s131, ref_d, "1", "lib", 20000, tasks_all)}
    bad_model = sorted(k for k, v in arms.items() if v.models - {MODEL})
    if bad_model:
        return 4, {"refused": f"rows of {bad_model} do not all carry the model {MODEL}"}
    sample = [x for h in ("1", "2") for x in runs_list["halves"][h]["determinism_sample"]]
    missing = {k: sum((t, s) not in v.runs for t in tasks_all for s in SEEDS) for k, v in arms.items()}
    sample_missing = sum(x not in first_rows(new_p) for x in sample)
    complete = [t for t in tasks_all if all((t, s) in v.runs for v in arms.values() for s in SEEDS)]
    rep = {"tasks_preregistered": len(tasks_all), "tasks_complete": len(complete),
           "tasks_incomplete": len(tasks_all) - len(complete), "runs_missing": missing,
           "determinism_sample_missing": sample_missing, "after_rerun": a.after_rerun,
           "duplicate_runs_ignored": {k: v.dup for k, v in arms.items()}}
    if (len(complete) < len(tasks_all) or sample_missing) and not a.after_rerun:
        return 2, {**rep, "refused": "incomplete data; re-run the unexecuted runs first (data rule, one re-run session "
                                     "with approval), then use --after-rerun"}
    det = determinism(na, sample, new_p, ref_l + ref_d)
    rep["determinism_check"] = det
    new_only = {k: arms[k] for k in ("L-2k", "d1-2k")}
    newc = [t for t in tasks_all if all((t, s) in v.runs for v in new_only.values() for s in SEEDS)]
    descr = {"tasks": len(newc),
             "binding_2000_5000": {k: {c: s131.binding(v.rows)[c] for c in ("2000", "5000")} for k, v in new_only.items()},
             "process": {k: sa.process(v.runs, newc) for k, v in new_only.items()} if newc else None}
    if not det["passed"]:
        return 3, {**rep, "refused": "determinism check failed: no confirmatory analysis (pre-registered); an in-session "
                                     "reference run needs a separate approval", "descriptive_new_arms_only": descr}
    if not complete:
        return 2, {**rep, "refused": "no complete tasks"}
    L2k, D2k, L, D1 = (arms[k].runs for k in ("L-2k", "d1-2k", "L", "d1"))
    b1 = interaction(L2k, D2k, L, D1, complete, sa)
    b2 = sa.compare(L, L2k, complete)
    holm = oa.holm([("B1", b1["p_exact"]), ("B2", b2["p_exact"])])
    g3_tasks = sum(sum(D2k[(t, s)]["completed"] > 0 for s in SEEDS) >= G3_MIN_SEEDS for t in complete)
    g4 = {k: s131.binding({kk: vv for kk, vv in arms[k].rows.items() if kk[0] in complete})["2000"]["tasks"]
          for k in ("L-2k", "d1-2k")}
    b1_eff, b2_eff = b1["effect_fc"], exact_effect(b2)
    reading = [READ_B1_POS if holm["B1"]["rejected"] and b1_eff > 0 else READ_B1_NEG if holm["B1"]["rejected"] else READ_B1_NOT,
               READ_B2_DET.format(x=pts(b2_eff)) if holm["B2"]["rejected"] else READ_B2_NOT]
    if g3_tasks < G3_MIN_TASKS:
        reading.append(READ_G3)
    reading += [READ_G4.format(arm=k) for k, n in g4.items() if n < G4_MIN_TASKS]
    strip = lambda c: {k: (round(v, 6) if k == "p_exact" else v) for k, v in c.items() if not k.startswith("_")}
    win = {}
    for w, ts in (("window 6", [t for t in complete if int(t.split("_")[1]) not in WINDOW8]),
                  ("window 8", [t for t in complete if int(t.split("_")[1]) in WINDOW8])):
        if ts:
            i = interaction(L2k, D2k, L, D1, ts, sa)
            win[w] = {"tasks": len(ts), **{f"{k}_points": sa.fc_points(arms[k].runs, ts) for k in arms},
                      "B1_interaction_points": pts(i["effect_fc"]), "B2_points": pts(exact_effect(sa.compare(L, L2k, ts)))}
    sc = {k: s131.subcall_stats({kk: vv for kk, vv in arms[k].rows.items() if kk[0] in complete}, complete) for k in ("d1-2k", "d1")}
    for k, v in sc.items():
        v["subcall_errors_maximum_context_length"] = sum(e["count"] for e in v["error_records"]
                                                          if "maximum context length" in (e.get("text") or ""))
    ref = sa.compare(L, D1, complete)
    rep.update({
        "fully_correct_points_seed_averaged": {k: sa.fc_points(v.runs, complete) for k, v in arms.items()},
        "confirmatory": {
            "B1_interaction": {**strip(b1), "effect_fc": str(b1_eff), "effect_fc_points": pts(b1_eff),
                               "p_mean_score_monte_carlo": round(sa.mc_p(b1["_E"]), 6)},
            "B2_L2k_minus_L": {**strip(b2), "effect_fc": str(b2_eff), "effect_fc_points_unrounded": pts(b2_eff),
                               "p_mean_score_monte_carlo": round(sa.mc_p(b2["_E"]), 6)},
            "holm": holm},
        "conditions": {"G3_d1_2k_tasks": g3_tasks, "G3_threshold": G3_MIN_TASKS, "G3_passed": g3_tasks >= G3_MIN_TASKS,
                       "G4_tasks_cut_binding_at_2000": g4, "G4_threshold": G4_MIN_TASKS,
                       "G4_passed": {k: n >= G4_MIN_TASKS for k, n in g4.items()}},
        "pre_registered_reading": reading, "mde_note": MDE_NOTE,
        "exploratory": {
            "d1-2k - d1": {**strip(sa.compare(D1, D2k, complete)), "effect_fc_points_unrounded": pts(exact_effect(sa.compare(D1, D2k, complete)))},
            "d1-2k - L-2k": {**strip(sa.compare(L2k, D2k, complete)), "effect_fc_points_unrounded": pts(exact_effect(sa.compare(L2k, D2k, complete)))},
            "reference d1 - L": {**strip(ref), "effect_fc_points_unrounded": pts(exact_effect(ref))},
            "binding_removes_over_10_chars_2000_5000": {
                k: {c: s131.binding({kk: vv for kk, vv in v.rows.items() if kk[0] in complete})[c] for c in ("2000", "5000")}
                for k, v in arms.items()},
            "process": {k: sa.process(v.runs, complete) for k, v in arms.items()},
            "subcalls": sc, "per_window_session_confounded": win}})
    return 0, rep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True, help="comma-separated results.jsonl of the read-budget sessions (and re-run)")
    ap.add_argument("--ref-l", default="", help="default: the H-131K files of tools/rb_runs.json")
    ap.add_argument("--ref-d1", default="", help="default: the Step A-131K files of tools/rb_runs.json")
    ap.add_argument("--after-rerun", action="store_true")
    ap.add_argument("--l2k-arm", default="L", help="stand-in dry run only (Pc)")
    ap.add_argument("--new-cut", type=int, default=2000, help="stand-in dry run only (20000)")
    a = ap.parse_args(argv)
    bad = verify(PINNED)
    if bad:
        print("self-check failed, file(s) differ from the pinned sha256: " + ", ".join(bad))
        return 2
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    s131 = load("stepa131k_analysis", os.path.join(HERE, "stepa131k_analysis.py"))
    oa = load("oracle_analysis", os.path.join(HERE, "oracle_analysis.py"))
    na = load("noisy_analysis", os.path.join(HERE, "noisy_analysis.py"))
    try:
        code, rep = analyse(a, (sa, s131, oa, na))
    except (OSError, KeyError) as e:
        print(f"input error: {type(e).__name__}")
        return 2
    print(json.dumps(rep, indent=1, default=str))
    if code == 0:
        c = rep["confirmatory"]
        print(f"\nRead budget x depth at 128K ({rep['tasks_complete']} tasks x 4 seeds): B1 interaction "
              f"{c['B1_interaction']['effect_fc_points']} points, exact p = {c['B1_interaction']['p_exact']:.6f}, "
              f"Holm {'rejected' if c['holm']['B1']['rejected'] else 'not rejected'}; B2 L-2k - L "
              f"{c['B2_L2k_minus_L']['effect_fc_points_unrounded']} points, exact p = {c['B2_L2k_minus_L']['p_exact']:.6f}, "
              f"Holm {'rejected' if c['holm']['B2']['rejected'] else 'not rejected'}")
        for line in rep["pre_registered_reading"]:
            print("reading: " + line)
    return code


if __name__ == "__main__":
    sys.exit(main())
