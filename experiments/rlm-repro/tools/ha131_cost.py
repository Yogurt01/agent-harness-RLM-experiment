"""GPU-h estimate of "Planner + harness executor: replication at 131K" (registered 2026-12-07), from version 32 (session ha-a:
the same runner, model, planner prompt and server settings; the 20-set executor of edit K3 adds about 20 counting passes
over 3,182 lines per run, CPU only) and the session overhead of versions 27-32. Reads only the
session times of env.json / timings.json.

Per run: w = version 32's worker time divided by its 144 runs (one planner call per run, plus the loading of the tasks;
at 131K the loading reads longer contexts, which the factor 2 of the upper bound covers). Overhead: O = the mean, O_max
= the largest non-worker time of versions 27-32 (install, model download, vLLM start, sanity checks; 216.6-741.0 s).
Session "ha131-a": run part = w x the runs; point = O + run part; upper bound = O_max + 2 x run part.
Cap: at least 1.2 x the upper bound and the upper bound + 300 s (the runner's save reserve) + 1,020 s (the worker starts a
run only with >= 900 + 120 s left), rounded up to 600 s; must stay below Kaggle's 12 h.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha131_cost.py
"""
import importlib.machinery, importlib.util, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SESSIONS = (("outputs/kb/env.json", "outputs/kb/timings.json"), ("outputs/kb2/env.json", "outputs/kb2/timings.json"),
            ("outputs/lh/env.json", "outputs/lh/timings.json"), ("outputs/hc/env.json", "outputs/hc/timings.json"),
            ("outputs/hl/env.json", "outputs/hl/timings.json"), ("outputs/ha/env.json", "outputs/ha/timings.json"))
HA_TIMINGS, HA_RUNS = "outputs/ha/timings.json", 144


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def worker_secs(tim):
    return sum(x["secs"] for x in json.load(open(os.path.join(ROOT, tim))) if x["stage"].startswith("worker"))


def estimate(runs):
    over = [json.load(open(os.path.join(ROOT, env)))["total_secs"] - worker_secs(tim) for env, tim in SESSIONS]
    o, o_max = sum(over) / len(over), max(over)
    w = worker_secs(HA_TIMINGS) / HA_RUNS
    run = w * runs
    upper = o_max + 2 * run
    cap = int(math.ceil(max(1.2 * upper, upper + 300 + 1020) / 600) * 600)
    return {"overhead_s": round(o, 1), "overhead_max_s": round(o_max, 1), "per_run_s": round(w, 3), "run_s": round(run), "runs": runs, "point_s": round(o + run),
            "upper_s": round(upper), "point_gpu_h": round((o + run) / 3600, 2), "upper_gpu_h": round(upper / 3600, 2), "cap_s": cap}


def main():
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    e = estimate(4 * len(hb.HA131_TASKS))
    print(f"session ha131-a: {e['runs']} runs (HA); overhead {e['overhead_s']} s mean, {e['overhead_max_s']} s max (versions 27-32); run part "
          f"{e['run_s']:,} s ({e['per_run_s']} s per run, version 32's worker time / 144); point {e['point_s']:,} s = "
          f"{e['point_gpu_h']} GPU-h; upper {e['upper_s']:,} s = {e['upper_gpu_h']} GPU-h; cap {e['cap_s']:,} s = "
          f"{e['cap_s'] / 3600:.2f} h ({e['cap_s'] / e['upper_s']:.2f} x the upper bound; tools/ha131_build.CAP_S {hb.CAP_S:,}"
          f"{'' if hb.CAP_S == e['cap_s'] else ' DIFFERS'}; Kaggle limit 12 h)")
    return 0 if hb.CAP_S == e["cap_s"] and e["cap_s"] < 12 * 3600 else 1


if __name__ == "__main__":
    sys.exit(main())
