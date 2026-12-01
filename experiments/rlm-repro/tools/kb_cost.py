"""GPU-h estimate of "keyed batches with a root" (DRAFT 2026-11-28, revised 2026-11-29 and 2026-12-02: each session
runs arms d1 and K on half of the tasks), from version 26 (cb-full-d1: the same runner, model, configuration and tasks).
Reads process fields only (wall_secs, subcalls_completed, timings), never scores.

Model, per session (tools/kb_build.KB_HALVES: 20 tasks x 4 seeds x arms d1 and K = 160 depth-1 runs, one after another):
  overhead  install + model download + vLLM start + sanity of version 26 (the worker's start);
  point     per task t of the half: 4 seeds x (d_t + m_t), with d_t = the mean wall time of ALL version 26's d1 runs of t
            (d1 is re-run with the same prompt) and m_t = the mean wall time of its d1 runs WITH a completed sub-call
            (K asks every run to delegate the labelling), or, when none of its d1 runs delegated, the mean over all
            delegating d1 runs (115.1 s);
  upper     2 x the point part (longer batched replies, retries, more turns);
  bound     160 x (900 s task timeout), never expected; the start guard (900 + 120 s) skips runs that cannot finish
            before the cap, so a session never exceeds its cap.
Kaggle's limit is 12 h per session: the upper bound and the cap of each session must stay below 43,200 s.
Usage (from experiments/rlm-repro/): python3 -I -B tools/kb_cost.py
"""
import importlib.util, json, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
V26 = os.path.join(HERE, "..", "outputs", "cb2")
UPPER, TIMEOUT_S, KAGGLE_MAX_S = 2.0, 900, 43200


def kb_build():
    spec = importlib.util.spec_from_file_location("kb_build", os.path.join(HERE, "kb_build.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    kb = kb_build()
    rows = [json.loads(l) for l in open(os.path.join(V26, "cb2", "results.jsonl"))]
    d1 = [r for r in rows if r.get("depth") == 1]
    tm = {r["stage"]: r for r in json.load(open(os.path.join(V26, "timings.json")))}
    overhead = tm["worker:cb2"]["start"]
    per_task = {}
    for r in d1:
        t = int(str(r["task_id"]).split("_")[-1])
        per_task.setdefault(t, {"all": [], "deleg": []})
        per_task[t]["all"].append(r["wall_secs"])
        if (r.get("subcalls_completed") or 0) > 0:
            per_task[t]["deleg"].append(r["wall_secs"])
    flat = statistics.mean(w for v in per_task.values() for w in v["deleg"])
    m = {t: statistics.mean(v["deleg"]) if v["deleg"] else flat for t, v in per_task.items()}
    dmean = {t: statistics.mean(v["all"]) for t, v in per_task.items()}
    print(f"version 26: d1 runs {len(d1)}; overhead {overhead:.1f} s; tasks without a delegating d1 run "
          f"{sum(not v['deleg'] for v in per_task.values())} (they get the mean of all delegating runs, {flat:.1f} s)")
    ok = True
    tot_p = tot_u = 0.0
    for s in kb.VARIANTS:
        part = sum(4 * (dmean[t] + m[t]) for t in kb.KB_HALVES[s])
        point, upper = overhead + part, overhead + UPPER * part
        tot_p, tot_u = tot_p + point, tot_u + upper
        ok = ok and upper < KAGGLE_MAX_S and kb.CAP_S < KAGGLE_MAX_S
        print(f"{s}: tasks {len(kb.KB_HALVES[s])}, runs 160; point {point:.0f} s = {point / 3600:.2f} GPU-h; upper "
              f"{upper:.0f} s = {upper / 3600:.2f} GPU-h; cap {kb.CAP_S} s = {kb.CAP_S / 3600:.2f} h ({kb.CAP_S / upper:.2f} x "
              f"the upper bound); bound {160 * TIMEOUT_S} s")
    print(f"two sessions: point {tot_p / 3600:.2f} GPU-h, upper {tot_u / 3600:.2f} GPU-h, caps {2 * kb.CAP_S / 3600:.2f} "
          f"GPU-h; every upper bound and cap below Kaggle's 12 h (1 = yes): {int(ok)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
