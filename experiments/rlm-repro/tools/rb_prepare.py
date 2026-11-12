"""Run lists of the read-budget x depth experiment at 128K (family "read budget"; docs/gap1-go-stop-rules.md, "Read
budget x depth at 128K", PROPOSED 2026-11-12). IDS ONLY: prints and writes run ids and counts, never dataset text,
prompts, replies or scores.

Rule (fixed before the draw; the sha256 of this file is recorded in LOG.md before it is run with --write):
  - tasks: the 40 H-131K tasks (tools/oolong_pick_h131k.json "h131k_40", sorted; must equal the runner's task set
    "h131k"); half 1 = tasks 1-20 (task range 0:20), half 2 = tasks 21-40 (task range 20:40);
  - new runs per half: for each task of the half, seeds 1-4, at the 2,000-character cut: arm L at depth 0
    ("oolong_<id>_d0_L2000_s<k>_L", arm L-2k) and depth 1 ("oolong_<id>_d1_L2000_s<k>", arm d1-2k): 160 run ids per
    half, 320 in all;
  - reference runs (20,000-character cut): arm L at depth 0 = the first executed copy of each run id in
    outputs/h131k/results.jsonl, then outputs/h131k_fillin/results.jsonl; d1 = the first executed copy in
    outputs/stepA131k/results.jsonl, then outputs/stepA131k_rerun/results.jsonl (the files and order of the
    pre-registered analyses; rows with status skipped_budget are not executed);
  - eligible for the determinism sample: the reference runs of the half's tasks, seeds 1-4, whose trajectory is readable
    (tools/oracle_analysis.py traj_iters is not None; a run without one cannot be checked for an identical trajectory);
  - determinism sample: rng = random.Random(20261112); for half 1 then half 2, for arm L then d1:
    rng.sample(sorted eligible run ids of that half and arm, 4). 8 L + 8 d1 run ids in all, 4 + 4 in each session.
Reads only the results files (run id, depth, arm, status) and lists the trajectory folders of the reference runs.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/rb_prepare.py [--write]   (writes tools/rb_runs.json;
refuses to overwrite it)
"""
import argparse, importlib.util, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SEED = 20261112
SEEDS = (1, 2, 3, 4)
PER_ARM = 4
REF = {"L": ("outputs/h131k/results.jsonl", "outputs/h131k_fillin/results.jsonl"),
       "d1": ("outputs/stepA131k/results.jsonl", "outputs/stepA131k_rerun/results.jsonl")}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(m)
    return m


def tasks():
    t = json.load(open(os.path.join(HERE, "oolong_pick_h131k.json")))["h131k_40"]
    if t != sorted(t) or len(t) != 40:
        raise SystemExit("tools/oolong_pick_h131k.json h131k_40 is not 40 sorted ids")
    return t


def new_runs(ts):
    return [f"oolong_{t}_d{d}_L2000_s{s}" + ("_L" if d == 0 else "") for t in ts for s in SEEDS for d in (0, 1)]


def ref_id(t, s, arm):
    return f"oolong_{t}_d0_L20000_s{s}_L" if arm == "L" else f"oolong_{t}_d1_L20000_s{s}"


def references(root=ROOT):
    """{arm: {run_id: results path of its first executed copy}}"""
    out = {}
    for arm, paths in REF.items():
        runs = {}
        for p in paths:
            for line in open(os.path.join(root, p)):
                d = json.loads(line)
                ok = (d.get("depth") == 0 and d.get("arm") == "L") if arm == "L" else d.get("depth") == 1
                if ok and d.get("status") not in (None, "", "skipped_budget") and d.get("run_id"):
                    runs.setdefault(d["run_id"], os.path.join(root, p))
        out[arm] = runs
    return out


def build(ts, refs, readable):
    """readable(path, run_id) -> bool. Returns the run lists (ids only)."""
    rng = random.Random(SEED)
    halves, excluded = {}, {}
    for h, (lo, hi) in ((1, (0, 20)), (2, (20, 40))):
        half = ts[lo:hi]
        sample = []
        for arm in ("L", "d1"):
            ids = [ref_id(t, s, arm) for t in half for s in SEEDS]
            missing = [i for i in ids if i not in refs[arm]]
            if missing:
                raise SystemExit(f"{len(missing)} reference runs of half {h}, arm {arm} not executed")
            elig = sorted(i for i in ids if readable(refs[arm][i], i))
            excluded[f"{h}:{arm}"] = len(ids) - len(elig)
            sample += rng.sample(elig, PER_ARM)
        halves[str(h)] = {"task_range": f"{lo}:{hi}", "tasks": half, "new_runs": new_runs(half), "determinism_sample": sample}
    return {"rule": "tools/rb_prepare.py docstring", "seed": SEED, "reference_files": {k: list(v) for k, v in REF.items()},
            "excluded_without_readable_trajectory": excluded, "halves": halves}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    ts = tasks()
    r = load("run_rlm_rb_prepare", os.path.join(ROOT, "kernel", "run_rlm.py"))
    if r.TASK_SETS["h131k"] != ts:
        raise SystemExit("the runner's task set h131k differs from tools/oolong_pick_h131k.json")
    oa = load("oracle_analysis_rb_prepare", os.path.join(HERE, "oracle_analysis.py"))
    out = build(ts, references(), lambda p, i: oa.traj_iters(p, i) is not None)
    for h, v in out["halves"].items():
        s = v["determinism_sample"]
        print(f"half {h} (tasks {v['task_range']}): new runs {len(v['new_runs'])} (L-2k {sum(x.endswith('_L') for x in v['new_runs'])}, "
              f"d1-2k {sum('_d1_' in x for x in v['new_runs'])}); determinism sample {len(s)} "
              f"(L {sum(x.endswith('_L') for x in s)}, d1 {sum('_d1_' in x for x in s)})")
    print(f"reference runs without a readable trajectory (excluded from the draw), per half:arm: "
          f"{out['excluded_without_readable_trajectory']}")
    if a.write:
        p = os.path.join(HERE, "rb_runs.json")
        if os.path.exists(p):
            print("refusing to overwrite tools/rb_runs.json"); return 2
        with open(p, "w") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print("written tools/rb_runs.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
