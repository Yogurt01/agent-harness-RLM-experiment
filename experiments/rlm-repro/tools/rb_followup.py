"""Follow-up analysis of the read-budget x depth experiment at 128K: DESCRIPTIVE (ii) and EXPLORATORY (iii) parts
(LOG.md, "Read-budget follow-up analysis planned (descriptive and exploratory; written before the version-21 output was
downloaded)"). Runs once, after tools/rb_analysis.py has run once and written outputs/rb_analysis.txt. Prints AGGREGATES
only (counts, fractions, points, p-values); never task ids, run ids, text, labels, prompts or replies.

Reuses, unchanged: tools/rb_analysis.py (Arm, interaction, exact_effect, pts, verify, load, MODEL, SEEDS, G3/G4
thresholds, WINDOW8), tools/stepa_analysis.py (compare, process, fc_points), tools/stepa131k_analysis.py (binding,
subcall_stats). Data rules = those of tools/rb_analysis.py: the Arm class (rows of one depth, arm and trunc_limit, first
executed copy in file order, recorded score whatever the status); every row must carry the model
qwen3-4b-instruct-2507 (else exit 4); tasks without all 4 seeds of all 4 arms (L-2k, d1-2k, L, d1) are excluded and
their number is reported.

Branch, set by tools/rb_analysis.py's exit code (last line of outputs/rb_analysis.txt, "exit code: <n>", written by the
registered command; stderr goes to a separate file). The file's content must agree with the code: exit 3 = the refusal
string "determinism check failed" (tools/rb_analysis.py:206, printed by json.dumps at :282), exit 0 = the key
"confirmatory" (tools/rb_analysis.py:238, printed as "confirmatory" at :282):
  exit 3 -> part (ii) and part (iii);
  exit 0 -> only the parts of (ii) that tools/rb_analysis.py does not print: h, runs with wall_secs > 900 s, sub-call
            statistics of the new arms (counts only); part (iii) is not run;
  exit 2, 4, a missing file or an unreadable exit code -> refused (exit 2), nothing is computed.
Part (ii), descriptive, for L-2k and d1-2k on the complete tasks: fully correct (fraction and points) and mean score,
  averaged per task over the seeds and then over tasks; G3 for d1-2k and G4 for each new arm (the registered definitions
  and thresholds of tools/rb_analysis.py); process measures (stepa_analysis.process); sub-call statistics (counts of
  stepa131k_analysis.subcall_stats, context-overflow runs, sub-call errors whose text mentions a maximum context length;
  the error texts are not printed); h = d1-2k runs (first executed copy) with subcalls_limit_blocked >= 1 and the number
  of tasks with at least one such run (amendment, point 7); runs with wall_secs > 900 s for each of the four arms.
Part (iii), exploratory (only on exit 3): the fixed reading text EXPLORATORY_TEXT printed verbatim first; then
  B1 = (d1-2k - L-2k) - (d1 - L) (rb_analysis.interaction) and B2 = L-2k - L, d1-2k - L-2k, d1-2k - d1 and the
  reference d1 - L (stepa_analysis.compare), each with the unrounded fraction, points, up / down / tied and the exact
  two-sided sign-flip p-value, uncorrected. No Holm, no confirmatory wording. Per window (6 and 8), the same contrasts'
  fractions and points, labelled as confounded with the session.
Self-check: before reading any data the script compares the sha256 of the modules and lists it uses (PINNED); a
difference gives exit 2, naming the file only.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/rb_followup.py --new outputs/rb_s1/rb/results.jsonl,\
outputs/rba_s1/rb/results.jsonl,outputs/rba_s2/rb/results.jsonl --rb-analysis outputs/rb_analysis.txt \
--out outputs/rb_followup.txt
Exit 0 = done, 2 = self-check, input, or tools/rb_analysis.py exit 2 / 4 / unknown, 4 = wrong model.
"""
import argparse, hashlib, importlib.util, json, os, re, sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/rb_analysis.py": "364145abc74184975e7357389013f07519eb3df7d99e2b58a324d49ab960ce27",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/stepa131k_analysis.py": "3afe7dca32283c1902575175be7d7e79c0edeb8948d2c04e29bed64191fc93bf",
    "tools/rb_runs.json": "4ea3405e180a9f982bcf4ce47a4bbb751dbbb0d3441cf57af40ee882296b61ee",
    "tools/oolong_pick_h131k.json": "8a8307d7255bf432adf27ff53b413d1edee8e3c7e3b013576b3dee0dae5b7db3",
}
EXPLORATORY_TEXT = (
    "Exploratory, not confirmatory. The registered determinism sample failed, so the reused 20,000-character "
    "references are not treated as equivalent controls. Before version 21, differences between sessions were found "
    "only at depth 1 (a wall-clock 900 s boundary and differing replies within concurrent sub-call batches); "
    "contrasts that use the depth-1 references (B1, d1-2k − d1, d1 − L) are the most exposed to this, while L-2k − "
    "L uses depth-0 references (5 of 5 sampled depth-0 runs executed before version 21 were identical) and d1-2k − "
    "L-2k compares arms run in the same sessions. No contrast is evidence for or against an effect at the "
    "registered level.")


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def rb_exit(path):
    """(exit code, sha256) of the rb_analysis output, or (None, sha) if the code is missing or disagrees with the content."""
    text = open(path).read()
    m = re.search(r"^exit code: (\d+)\s*$", text.strip().splitlines()[-1]) if text.strip() else None
    code = int(m.group(1)) if m else None
    agree = {3: "determinism check failed" in text, 0: '"confirmatory"' in text}
    if code in agree and not agree[code]:
        code = None
    return code, sha_file(path)


def fc_frac(runs, tasks, seeds):
    return F(sum(runs[(t, s)]["score"] == 1.0 for t in tasks for s in seeds), len(seeds) * len(tasks))


def mean_score(runs, tasks, seeds):
    return sum(runs[(t, s)]["score"] for t in tasks for s in seeds) / (len(seeds) * len(tasks))


def contrast(sa, ra, c):
    """Unrounded fraction, points, up / down / tied, exact p (uncorrected) of a stepa_analysis.compare result."""
    e = ra.exact_effect(c)
    return {"fraction": str(e), "points": ra.pts(e), "up_down_tied": (c["tasks_up"], c["tasks_down"], c["tasks_tied"]),
            "exact_p_uncorrected": round(c["p_exact"], 6)}


def analyse(a, ra, sa, s131):
    runs_list = json.load(open(os.path.join(HERE, "rb_runs.json")))
    tasks_all = [f"oolong_{i}" for i in sorted(json.load(open(os.path.join(HERE, "oolong_pick_h131k.json")))["h131k_40"])]
    new_p = [p for p in a.new.split(",") if p]
    ref_l = [p for p in (a.ref_l or ",".join(os.path.join(ROOT, x) for x in runs_list["reference_files"]["L"])).split(",") if p]
    ref_d = [p for p in (a.ref_d1 or ",".join(os.path.join(ROOT, x) for x in runs_list["reference_files"]["d1"])).split(",") if p]
    arms = {"L-2k": ra.Arm(sa, s131, new_p, "0", "L", 2000, tasks_all), "d1-2k": ra.Arm(sa, s131, new_p, "1", "lib", 2000, tasks_all),
            "L": ra.Arm(sa, s131, ref_l, "0", "L", 20000, tasks_all), "d1": ra.Arm(sa, s131, ref_d, "1", "lib", 20000, tasks_all)}
    bad = sorted(k for k, v in arms.items() if v.models - {ra.MODEL})
    if bad:
        return 4, [f"refused: rows of {bad} do not all carry the model {ra.MODEL}"]
    S = ra.SEEDS
    complete = [t for t in tasks_all if all((t, s) in v.runs for v in arms.values() for s in S)]
    out = [f"tasks pre-registered {len(tasks_all)}; complete (all 4 seeds of all 4 arms) {len(complete)}; excluded {len(tasks_all) - len(complete)}"]
    # h and wall_secs > 900 (every executed first copy)
    d1k_rows = [d for d, _ in arms["d1-2k"].raw.values()]
    hit = [d for d in d1k_rows if (d.get("subcalls_limit_blocked") or 0) >= 1]
    out.append(f"h = {len(hit)} d1-2k runs with >= 1 limit-blocked sub-call, in {len({d['task_id'] for d in hit})} tasks "
               f"(of {len(d1k_rows)} executed d1-2k runs)")
    out.append("runs with wall_secs > 900 s (executed first copies): " + "; ".join(
        f"{k} {sum((d.get('wall_secs') or 0) > 900 for d, _ in v.raw.values())} of {len(v.raw)}" for k, v in arms.items()))
    for k in ("L-2k", "d1-2k"):
        st = s131.subcall_stats({kk: vv for kk, vv in arms[k].rows.items() if kk[0] in complete}, complete)
        maxctx = sum(e["count"] for e in st["error_records"] if "maximum context length" in (e.get("text") or ""))
        st = {kk: vv for kk, vv in st.items() if kk != "error_records"}
        out.append(f"sub-call statistics {k} (complete tasks; counts only): {st}, error records mentioning a maximum context "
                   f"length {maxctx}")
    if a.rb_exit == 0:
        out.append("tools/rb_analysis.py exit 0: the registered confirmatory readings apply; part (iii) is not run")
        return 0, out
    if not complete:
        return 2, out + ["refused: no complete tasks"]
    out.append("== part (ii), descriptive (new arms, complete tasks)")
    for k in ("L-2k", "d1-2k"):
        fr = fc_frac(arms[k].runs, complete, S)
        out.append(f"{k}: fully correct {fr} = {float(fr) * 100:.4f} points; mean score {mean_score(arms[k].runs, complete, S) * 100:.4f} points")
    D2k = arms["d1-2k"].runs
    g3 = sum(sum(D2k[(t, s)]["completed"] > 0 for s in S) >= ra.G3_MIN_SEEDS for t in complete)
    out.append(f"G3 (d1-2k): {g3} tasks with >= 1 completed sub-call in >= {ra.G3_MIN_SEEDS} of 4 seeds; threshold "
               f"{ra.G3_MIN_TASKS}; met {g3 >= ra.G3_MIN_TASKS}")
    for k in ("L-2k", "d1-2k"):
        n = s131.binding({kk: vv for kk, vv in arms[k].rows.items() if kk[0] in complete})["2000"]["tasks"]
        out.append(f"G4 ({k}): the 2,000 cut removed > 10 characters in >= 1 turn in {n} tasks; threshold {ra.G4_MIN_TASKS}; "
                   f"met {n >= ra.G4_MIN_TASKS}")
    for k in ("L-2k", "d1-2k"):
        out.append(f"process {k}: {sa.process(arms[k].runs, complete)}")
    out.append("== part (iii), exploratory")
    out.append(EXPLORATORY_TEXT)
    L2k, L, D1 = arms["L-2k"].runs, arms["L"].runs, arms["d1"].runs
    b1 = ra.interaction(L2k, D2k, L, D1, complete, sa)
    out.append(f"B1 = (d1-2k - L-2k) - (d1 - L): fraction {b1['effect_fc']}, points {ra.pts(b1['effect_fc'])}, up/down/tied "
               f"{(b1['tasks_up'], b1['tasks_down'], b1['tasks_tied'])}, exact p uncorrected {round(b1['p_exact'], 6)}")
    for name, x, y in (("B2 = L-2k - L", L, L2k), ("d1-2k - L-2k", L2k, D2k), ("d1-2k - d1", D1, D2k), ("reference d1 - L", L, D1)):
        out.append(f"{name}: {contrast(sa, ra, sa.compare(x, y, complete))}")
    out.append("per window (confounded with the session: tasks 1-20 hold all 18 window-8 tasks); fractions and points only:")
    for w, ts in (("window 6", [t for t in complete if int(t.split("_")[1]) not in ra.WINDOW8]),
                  ("window 8", [t for t in complete if int(t.split("_")[1]) in ra.WINDOW8])):
        if not ts:
            continue
        bw = ra.interaction(L2k, D2k, L, D1, ts, sa)["effect_fc"]
        parts = [f"B1 {bw} ({ra.pts(bw)})"]
        for name, x, y in (("B2", L, L2k), ("d1-2k - L-2k", L2k, D2k), ("d1-2k - d1", D1, D2k), ("d1 - L", L, D1)):
            e = ra.exact_effect(sa.compare(x, y, ts))
            parts.append(f"{name} {e} ({ra.pts(e)})")
        out.append(f"{w}: {len(ts)} tasks; " + "; ".join(parts))
    return 0, out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True)
    ap.add_argument("--rb-analysis", required=True, help="outputs/rb_analysis.txt (its last line: exit code: <n>)")
    ap.add_argument("--ref-l", default="")
    ap.add_argument("--ref-d1", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    bad = [p for p, s in PINNED.items() if not os.path.exists(os.path.join(ROOT, p)) or sha_file(os.path.join(ROOT, p)) != s]
    if bad:
        print("self-check failed, file(s) differ from the pinned sha256: " + ", ".join(bad))
        return 2
    if not os.path.exists(a.rb_analysis):
        print("refused: the output of tools/rb_analysis.py is missing (it must run first)")
        return 2
    a.rb_exit, rb_sha = rb_exit(a.rb_analysis)
    head = [f"tools/rb_analysis.py output: sha256 {rb_sha}, exit code {a.rb_exit}"]
    if a.rb_exit not in (0, 3):
        print("\n".join(head + ["refused: tools/rb_analysis.py did not end with exit 0 or 3 (or its exit code is unreadable); "
                                "nothing is computed"]))
        return 2
    ra = load("rb_analysis", os.path.join(HERE, "rb_analysis.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    s131 = load("stepa131k_analysis", os.path.join(HERE, "stepa131k_analysis.py"))
    try:
        code, lines = analyse(a, ra, sa, s131)
    except (OSError, KeyError) as e:
        print(f"input error: {type(e).__name__}")
        return 2
    text = "\n".join(["Read-budget follow-up (descriptive part (ii); exploratory part (iii) only after exit 3; aggregates only)"]
                     + head + lines) + "\n"
    if a.out and code == 0:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}"); return 2
        open(a.out, "w").write(text)
    print(text, end="")
    return code


if __name__ == "__main__":
    sys.exit(main())
