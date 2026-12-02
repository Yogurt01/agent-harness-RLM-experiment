"""GPU-h estimate of "Labelling helper in the REPL" (option A; registered 2026-12-02), from the wall times of versions
27/28 (keyed batches; the same runner, model, tasks and seeds). Reads only arm, task and wall_secs of the rows, and the
session times of env.json / timings.json.

Per task t: wK(t) = the mean wall time of its 8 K runs (proxy for arm H: the same prompt length class and guidance that
asks for numbered batches); wD(t) = the mean wall time of its 8 d1 runs. Session overhead O = the mean non-worker time
of versions 27/28 (env total_secs - worker secs).
Session "lh-a": run part = sum_t 4 wK(t) (160 H runs) + sum over the 10 sampled pairs of wD(t) (tools/lh_build.LH_D1_SAMPLE);
point = O + run part; upper bound = O + 2 x run part.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/lh_cost.py
"""
import importlib.util, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SESSIONS = (("outputs/kb/kb/results.jsonl", "outputs/kb/env.json", "outputs/kb/timings.json"),
            ("outputs/kb2/kb2/results.jsonl", "outputs/kb2/env.json", "outputs/kb2/timings.json"))
CAP_S = 41400


def estimate():
    spec = importlib.util.spec_from_file_location("lh_build", os.path.join(HERE, "lh_build.py"))
    lh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lh)
    w = {"K": defaultdict(list), "lib": defaultdict(list)}
    over = []
    for rows, env, tim in SESSIONS:
        for line in open(os.path.join(ROOT, rows)):
            d = json.loads(line)
            w[d["arm"]][int(str(d["task_id"]).split("_")[1])].append(d["wall_secs"])
        worker = sum(x["secs"] for x in json.load(open(os.path.join(ROOT, tim))) if x["stage"].startswith("worker"))
        over.append(json.load(open(os.path.join(ROOT, env)))["total_secs"] - worker)
    o = sum(over) / len(over)
    m = {a: {t: sum(v) / len(v) for t, v in w[a].items()} for a in w}
    tasks = sorted(m["K"])
    if len(tasks) != 40 or any(len(w[a][t]) != 4 for a in w for t in tasks):
        raise SystemExit("expected 40 tasks x 4 seeds per arm")
    run_h = sum(4 * m["K"][t] for t in tasks)
    run_d = sum(m["lib"][t] for t, _ in lh.LH_D1_SAMPLE)
    run = run_h + run_d
    return {"overhead_s": round(o, 1), "run_h_s": round(run_h), "run_d1_sample_s": round(run_d), "runs": 160 + len(lh.LH_D1_SAMPLE),
            "point_s": round(o + run), "upper_s": round(o + 2 * run), "point_gpu_h": round((o + run) / 3600, 2),
            "upper_gpu_h": round((o + 2 * run) / 3600, 2)}


def main():
    e = estimate()
    print(f"session lh-a: {e['runs']} runs (160 H + 10 d1); overhead {e['overhead_s']} s (mean of versions 27/28); run part H "
          f"{e['run_h_s']:,} s + d1 sample {e['run_d1_sample_s']:,} s; point {e['point_s']:,} s = {e['point_gpu_h']} GPU-h; "
          f"upper {e['upper_s']:,} s = {e['upper_gpu_h']} GPU-h; cap {CAP_S:,} s = {CAP_S / 3600:.1f} h "
          f"({CAP_S / e['upper_s']:.2f} x the upper bound; Kaggle limit 12 h)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
