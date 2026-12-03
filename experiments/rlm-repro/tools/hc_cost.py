"""GPU-h estimate of "Helper compliance pilot" (registered 2026-12-03), from the wall times of version 29 (arm H, the same
runner, model and tasks) and the session overhead of versions 27-29. Reads only arm, task, seed and wall_secs of the rows,
and the session times of env.json / timings.json.

Per task t of HC_TASKS: w(t) = the mean wall time of its 4 H runs in version 29 (proxy for H2: the same library prompt,
helper and task; a root that uses the helper may take longer or shorter). Overhead O = the mean non-worker time of
versions 27-29 (env total_secs - worker secs).
Session "hc-p": run part = sum_t w(t) (24 runs, seed 1); point = O + run part; upper bound = O + 2 x run part.
Cap: at least 1.2 x the upper bound and the upper bound + 1,020 s (the worker starts a run only with >= 900 + 120 s
left), rounded up to 600 s.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hc_cost.py
"""
import importlib.util, json, math, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SESSIONS = (("outputs/kb/env.json", "outputs/kb/timings.json"), ("outputs/kb2/env.json", "outputs/kb2/timings.json"),
            ("outputs/lh/env.json", "outputs/lh/timings.json"))
H_ROWS = "outputs/lh/lh/results.jsonl"


def load_hc():
    spec = importlib.util.spec_from_file_location("hc_build", os.path.join(HERE, "hc_build.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def estimate():
    hc = load_hc()
    w = defaultdict(list)
    for line in open(os.path.join(ROOT, H_ROWS)):
        d = json.loads(line)
        if d["arm"] == "H":
            w[int(str(d["task_id"]).split("_")[1])].append(d["wall_secs"])
    over = []
    for env, tim in SESSIONS:
        worker = sum(x["secs"] for x in json.load(open(os.path.join(ROOT, tim))) if x["stage"].startswith("worker"))
        over.append(json.load(open(os.path.join(ROOT, env)))["total_secs"] - worker)
    o = sum(over) / len(over)
    if any(len(w[t]) != 4 for t in hc.HC_TASKS) or len(hc.HC_TASKS) != 24:
        raise SystemExit("expected 24 tasks x 4 H runs")
    run = sum(sum(w[t]) / 4 for t in hc.HC_TASKS)
    upper = o + 2 * run
    cap = int(math.ceil(max(1.2 * upper, upper + 1020) / 600) * 600)
    return {"overhead_s": round(o, 1), "run_s": round(run), "runs": 24, "point_s": round(o + run), "upper_s": round(upper),
            "point_gpu_h": round((o + run) / 3600, 2), "upper_gpu_h": round(upper / 3600, 2), "cap_s": cap,
            "cap_in_build": hc.CAP_S}


def main():
    e = estimate()
    print(f"session hc-p: {e['runs']} runs (H2, seed 1); overhead {e['overhead_s']} s (mean of versions 27-29); run part "
          f"{e['run_s']:,} s; point {e['point_s']:,} s = {e['point_gpu_h']} GPU-h; upper {e['upper_s']:,} s = "
          f"{e['upper_gpu_h']} GPU-h; cap {e['cap_s']:,} s = {e['cap_s'] / 3600:.2f} h ({e['cap_s'] / e['upper_s']:.2f} x the "
          f"upper bound; tools/hc_build.CAP_S {e['cap_in_build']:,}{'' if e['cap_in_build'] == e['cap_s'] else ' DIFFERS'})")
    return 0 if e["cap_in_build"] == e["cap_s"] else 1


if __name__ == "__main__":
    sys.exit(main())
