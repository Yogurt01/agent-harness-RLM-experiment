"""GPU-h estimate of "Planner + harness executor" (registered 2026-12-04), from version 31 (session hl-a: the same model, server
settings, tasks and seeds) and the session overhead of versions 27-31. Reads only arm, task, seed and the first turn's
iteration_time of the HL trajectories, and the session times of env.json / timings.json.

Per (task, seed) of the 36 HA tasks: w = the time of the first root turn of its HL run in version 31 (proxy for one planner
call: one request to the same server; the HL turn has a longer prompt, about 5,600 characters of system prompt, and a
longer reply than a plan). Overhead O = the mean non-worker time of versions 27-31 (install, model download, vLLM start,
sanity checks). Session "ha-a": run part = sum w (144 runs); point = O + run part; upper bound = O + 2 x run part.
Cap: at least 1.2 x the upper bound and the upper bound + 1,020 s (the worker starts a run only with >= 900 + 120 s left),
rounded up to 600 s; must stay below Kaggle's 12 h.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha_cost.py
"""
import glob, importlib.machinery, importlib.util, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SESSIONS = (("outputs/kb/env.json", "outputs/kb/timings.json"), ("outputs/kb2/env.json", "outputs/kb2/timings.json"),
            ("outputs/lh/env.json", "outputs/lh/timings.json"), ("outputs/hc/env.json", "outputs/hc/timings.json"),
            ("outputs/hl/env.json", "outputs/hl/timings.json"))
HL_ROWS = "outputs/hl/hl/results.jsonl"


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def first_turn_secs(traj_dir):
    f = sorted(glob.glob(os.path.join(traj_dir, "*.jsonl")))
    for line in open(f[0]):
        if line.startswith("{"):
            d = json.loads(line)
            if "iteration_time" in d:
                return float(d["iteration_time"])
    raise SystemExit(f"no turn in {traj_dir}")


def estimate(tasks):
    w = {}
    base = os.path.dirname(os.path.join(ROOT, HL_ROWS))
    for line in open(os.path.join(ROOT, HL_ROWS)):
        d = json.loads(line)
        t = int(str(d["task_id"]).split("_")[1])
        if d["arm"] == "HL" and t in tasks:
            w[(t, int(d["seed"]))] = first_turn_secs(os.path.join(base, "trajectories", d["run_id"]))
    if len(w) != 4 * len(tasks) or len(tasks) != 36:
        raise SystemExit("expected 144 HL runs of the 36 HA tasks in version 31")
    over = []
    for env, tim in SESSIONS:
        worker = sum(x["secs"] for x in json.load(open(os.path.join(ROOT, tim))) if x["stage"].startswith("worker"))
        over.append(json.load(open(os.path.join(ROOT, env)))["total_secs"] - worker)
    o = sum(over) / len(over)
    run = sum(w.values())
    upper = o + 2 * run
    cap = int(math.ceil(max(1.2 * upper, upper + 1020) / 600) * 600)
    return {"overhead_s": round(o, 1), "run_s": round(run), "runs": len(w), "mean_turn_s": round(run / len(w), 2),
            "point_s": round(o + run), "upper_s": round(upper), "point_gpu_h": round((o + run) / 3600, 2),
            "upper_gpu_h": round(upper / 3600, 2), "cap_s": cap}


def main():
    hb = load("ha_build", os.path.join(HERE, "ha_build.py"))
    e = estimate(set(hb.HA_TASKS))
    print(f"session ha-a: {e['runs']} runs (HA); overhead {e['overhead_s']} s (mean of versions 27-31); run part {e['run_s']:,} s "
          f"(first HL turn, mean {e['mean_turn_s']} s); point {e['point_s']:,} s = {e['point_gpu_h']} GPU-h; upper "
          f"{e['upper_s']:,} s = {e['upper_gpu_h']} GPU-h; cap {e['cap_s']:,} s = {e['cap_s'] / 3600:.2f} h "
          f"({e['cap_s'] / e['upper_s']:.2f} x the upper bound; tools/ha_build.CAP_S {hb.CAP_S:,}"
          f"{'' if hb.CAP_S == e['cap_s'] else ' DIFFERS'}; Kaggle limit 12 h)")
    return 0 if hb.CAP_S == e["cap_s"] and e["cap_s"] < 12 * 3600 else 1


if __name__ == "__main__":
    sys.exit(main())
