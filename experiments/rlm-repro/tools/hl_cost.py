"""GPU-h estimate of "Harness-labelled context" (registered 2026-12-04), from the wall times of version 29 (session lh-a: the same
runner base, model, 40 tasks x 4 seeds and the same 10 sampled d1 pairs) and the session overhead of versions 27-30.
Reads only arm, task, seed and wall_secs of the rows, and the session times of env.json / timings.json.

Per (task, seed): wH = the wall time of its H run in version 29 (proxy for HL: the same tasks and seeds with the d1 prompt
plus one addition; an HL root that counts the label field may be faster, a longer context may be slower). The 10 d1
runs: the wall times of version 29's 10 sampled d1 runs. Overhead O = the mean non-worker time of versions 27-30.
Session "hl-a": run part = sum wH (160 runs) + sum of the 10 d1 runs; point = O + run part; upper bound = O + 2 x run part.
Cap: at least 1.2 x the upper bound and the upper bound + 1,020 s (the worker starts a run only with >= 900 + 120 s
left), rounded up to 600 s; must stay below Kaggle's 12 h.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hl_cost.py
"""
import importlib.machinery, importlib.util, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SESSIONS = (("outputs/kb/env.json", "outputs/kb/timings.json"), ("outputs/kb2/env.json", "outputs/kb2/timings.json"),
            ("outputs/lh/env.json", "outputs/lh/timings.json"), ("outputs/hc/env.json", "outputs/hc/timings.json"))
LH_ROWS = "outputs/lh/lh/results.jsonl"


def estimate():
    wh, wd = {}, {}
    for line in open(os.path.join(ROOT, LH_ROWS)):
        d = json.loads(line)
        key = (int(str(d["task_id"]).split("_")[1]), int(d["seed"]))
        (wh if d["arm"] == "H" else wd)[key] = d["wall_secs"]
    over = []
    for env, tim in SESSIONS:
        worker = sum(x["secs"] for x in json.load(open(os.path.join(ROOT, tim))) if x["stage"].startswith("worker"))
        over.append(json.load(open(os.path.join(ROOT, env)))["total_secs"] - worker)
    if len(wh) != 160 or len(wd) != 10:
        raise SystemExit("expected 160 H runs and 10 d1 runs in version 29")
    o = sum(over) / len(over)
    run = sum(wh.values()) + sum(wd.values())
    upper = o + 2 * run
    cap = int(math.ceil(max(1.2 * upper, upper + 1020) / 600) * 600)
    return {"overhead_s": round(o, 1), "run_hl_s": round(sum(wh.values())), "run_d1_s": round(sum(wd.values())), "runs": 170,
            "point_s": round(o + run), "upper_s": round(upper), "point_gpu_h": round((o + run) / 3600, 2),
            "upper_gpu_h": round(upper / 3600, 2), "cap_s": cap}


def main():
    e = estimate()
    loader = importlib.machinery.SourceFileLoader("hl_build", os.path.join(HERE, "hl_build.py"))
    hb = importlib.util.module_from_spec(importlib.util.spec_from_loader("hl_build", loader))
    loader.exec_module(hb)
    print(f"session hl-a: {e['runs']} runs (160 HL + 10 d1); overhead {e['overhead_s']} s (mean of versions 27-30); run part "
          f"HL {e['run_hl_s']:,} s + d1 {e['run_d1_s']:,} s; point {e['point_s']:,} s = {e['point_gpu_h']} GPU-h; upper "
          f"{e['upper_s']:,} s = {e['upper_gpu_h']} GPU-h; cap {e['cap_s']:,} s = {e['cap_s'] / 3600:.2f} h "
          f"({e['cap_s'] / e['upper_s']:.2f} x the upper bound; tools/hl_build.CAP_S {hb.CAP_S:,}"
          f"{'' if hb.CAP_S == e['cap_s'] else ' DIFFERS'}; Kaggle limit 12 h)")
    return 0 if hb.CAP_S == e["cap_s"] and e["cap_s"] < 12 * 3600 else 1


if __name__ == "__main__":
    sys.exit(main())
