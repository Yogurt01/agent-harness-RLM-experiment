"""Exploratory, post-hoc context-overflow sensitivity of the second-model redesign (c') (Qwen3-8B at 16K). Planned on
2026-11-16 in LOG.md, "8B context-overflow sensitivity planned (post-hoc, exploratory; written before the version-24
output was downloaded)", after version 22 showed 3 arm-P runs over the 32,768-token server window and none in arm L.
NOT pre-registered: it changes no pre-registered test or reading, applies no multiplicity correction and has no
"detected" wording. Prints AGGREGATES only (counts, points, exact fractions, uncorrected exact p); never task ids, run
ids, context text, questions, labels, gold answers, prompts, replies, error text or model text.

Order: runs AFTER tools/m8b_analysis.py and exactly once. --m8b-output is that script's report (the file of its --json
option, or its captured stdout); it must hold the confirmatory T1 entry and agree with this script on the model and
on the number of complete tasks. --out must not exist; the output is written there and to stdout.

Data rules and definitions: those of tools/m8b_analysis.py, through its own functions (model_check; read_all and
compare of wrep_analysis / stepa_analysis as loaded by it): arms P and L (depth 0) and d1 (depth 1, arm "lib") of the
h40 tasks, seeds 1-4; the first executed copy of a (task, seed) per arm (skipped_budget is not executed); a run counts
with its recorded score whatever its status; a task is complete when all 12 runs are executed; missing runs: refused
unless --after-rerun, then incomplete tasks are excluded and reported; rows of tasks outside h40: refused; a row with
another model: exit 4.
Measures:
  (i)   runs with context_overflow true per arm and per results file (session order), first executed copies; the number
        of tasks with >= 1 such run in any arm.
  (ii)  T1 = L - P and T2 = d1 - L recomputed on the complete tasks without any overflowed run in any arm (the whole
        task is excluded, which keeps the per-task average over the 4 seeds): stepa_analysis.compare as in
        tools/m8b_analysis.py (per task fully correct summed over the 4 seeds; effect in points and as an exact
        fraction; up / down / tied; exact two-sided paired sign-flip p, uncorrected; mean-score effect in points
        without a p-value).
  (iii) the number of tasks left.
If no executed run has context_overflow true, only the counts are printed.
The reading sentence STATEMENT is printed verbatim as the first line.
Self-check: before importing or reading anything, the sha256 of every file it loads (PINNED) is compared with the
fixed value; on a difference it exits 2 naming the file(s).

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/m8b_overflow_sensitivity.py --results <session 1 results.jsonl>,<session 2>,<session 3>[,<re-run rows>] \
        --m8b-output <report of tools/m8b_analysis.py> --out <new file> [--after-rerun] [--expect-model qwen3-8b]
Exit 0 = done, 2 = input, order or self-check error, 4 = another model.
"""
import argparse, hashlib, importlib.util, json, os, sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/m8b_analysis.py": "dc129e1aeca0dc6fbde015983c44811b794e2235408b5893b742db61be13ea55",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/wrep_analysis.py": "fc9376a78ac9870cbc83462ffef5829d9311012dfcafac6a218f814e62efbfc5",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
STATEMENT = ("Exploratory, post-hoc sensitivity. It changes no pre-registered test or reading. Tasks are excluded because a "
             "run overflowed the 32,768-token server window, a failure that occurred in one arm only.")
ARMS = (("P", "0", "P"), ("L", "0", "L"), ("d1", "1", "lib"))


def verify(pinned, root=ROOT):
    return [p for p, s in pinned.items()
            if not os.path.exists(os.path.join(root, p)) or hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest() != s]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def m8b_report(path):
    """The JSON report of tools/m8b_analysis.py: its --json file, or the indented block of its stdout."""
    text = open(path, encoding="utf-8").read()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    lines = text.splitlines()
    try:
        i = lines.index("{")
        j = lines.index("}", i)
        return json.loads("\n".join(lines[i:j + 1]))
    except (ValueError, json.JSONDecodeError):
        return None


def overflow_runs(paths, seeds):
    """(arm, task, seed) -> (results file number, context_overflow) for the first executed copy, as stepa_analysis.read."""
    out = {}
    for k, p in enumerate(paths, 1):
        for line in open(p):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("status") in (None, "", "skipped_budget") or str(d.get("seed")) not in seeds:
                continue
            arm = {(dep, ar): n for n, dep, ar in ARMS}.get((str(d.get("depth")), str(d.get("arm"))))
            if arm is None:
                continue
            out.setdefault((arm, str(d["task_id"]), str(d["seed"])), (k, bool(d.get("context_overflow"))))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--m8b-output", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--expect-model", default="qwen3-8b")
    ap.add_argument("--after-rerun", action="store_true")
    a = ap.parse_args(argv)
    bad = verify(PINNED)
    if bad:
        print("self-check failed, file(s) differ from the pinned sha256: " + ", ".join(bad) + "; nothing is read")
        return 2
    if os.path.exists(a.out):
        print("the --out file exists: this analysis runs once; refusing")
        return 2
    if not os.path.exists(a.m8b_output):
        print("the report of tools/m8b_analysis.py was not found: this analysis runs after it; refusing")
        return 2
    rep = m8b_report(a.m8b_output)
    if not isinstance(rep, dict) or "confirmatory_T1_L_minus_P" not in rep or "tasks_complete" not in rep:
        print("--m8b-output is not a complete report of tools/m8b_analysis.py; refusing")
        return 2
    m = load("m8b_analysis", os.path.join(HERE, "m8b_analysis.py"))
    sa, wa = m.sa, m.wa
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    tasks_all = sorted(f"oolong_{i}" for i in r.TASK_SETS["h40"])
    paths = a.results.split(",")

    n_rows, badm = m.model_check(paths, a.expect_model)
    if badm:
        print(f"rows with another model than {a.expect_model}: {sum(badm.values())}; refusing")
        return 4
    if rep.get("model") != a.expect_model:
        print("the m8b_analysis report names another model; refusing")
        return 2
    arms = {n: wa.read_all(paths, dep, ar)[0] for n, dep, ar in ARMS}
    missing = {n: sum((t, s) not in x for t in tasks_all for s in m.SEEDS) for n, x in arms.items()}
    complete = [t for t in tasks_all if all((t, s) in x for x in arms.values() for s in m.SEEDS)]
    outside = {k[0] for x in arms.values() for k in x} - set(tasks_all)
    if outside:
        print("results contain tasks outside h40; refusing")
        return 2
    if sum(missing.values()) and not a.after_rerun:
        print("incomplete data: the data rule requires the single re-run session first (then --after-rerun); refusing")
        return 2
    if len(complete) != rep["tasks_complete"]:
        print(f"complete tasks {len(complete)} disagree with the m8b_analysis report ({rep['tasks_complete']}); refusing")
        return 2

    out = [STATEMENT, f"inputs: {len(paths)} results file(s), {n_rows} executed rows, model {a.expect_model}; "
                      f"runs missing per arm {missing}; complete tasks {len(complete)} of {len(tasks_all)}"]
    ov = overflow_runs(paths, m.SEEDS)
    out.append("(i) runs with context_overflow true (first executed copies), per arm and per results file:")
    for n, _, _ in ARMS:
        per = [sum(o for (arm, _, _), (k, o) in ov.items() if arm == n and k == f) for f in range(1, len(paths) + 1)]
        runs = sum(arm == n for (arm, _, _) in ov)
        out.append(f"  {n}: {sum(per)} of {runs} executed runs; per file " + ", ".join(f"{f + 1}: {c}" for f, c in enumerate(per)))
    over = {t for (_, t, _), (_, o) in ov.items() if o}
    out.append(f"  tasks with >= 1 overflowed run in any arm: {len(over)} ({len(over & set(complete))} of them complete)")
    if not over:
        out.append("no executed run has context_overflow true: counts only; T1 and T2 are not recomputed")
    else:
        keep = [t for t in complete if t not in over]
        out.append(f"(iii) tasks left: {len(keep)} of the {len(complete)} complete tasks")
        if not keep:
            out.append("no task left: T1 and T2 are not recomputed")
        pairs = (("T1 = L - P", arms["P"], arms["L"]), ("T2 = d1 - L", arms["L"], arms["d1"]))
        for name, x, y in pairs if keep else ():
            c = sa.compare(x, y, keep)
            exact = Fraction(100 * sum(c["_D"]), len(m.SEEDS) * len(keep))
            out.append(f"(ii) {name} without the overflow tasks ({len(keep)} tasks x 4 seeds): {c['effect_fc_points']:+.1f} "
                       f"points fully correct (exact {exact}), {c['tasks_up']} up / {c['tasks_down']} down / {c['tasks_tied']} "
                       f"tied, exact p uncorrected = {c['p_exact']:.6f}; mean score {c['effect_mean_score_points']:+.1f} points "
                       f"(no p-value)")
    text = "\n".join(out) + "\n"
    with open(a.out, "x", encoding="utf-8") as f:
        f.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
