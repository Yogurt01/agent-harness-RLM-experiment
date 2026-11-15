"""Tests of tools/rb_sample_divergence.py on synthetic folders (no dataset text, no model text; the sample ids of
tools/rb_runs.json, everything else made up).

D1 equal copies: every executed sample reported "equal root responses" with its wall_secs ratio; 5 not executed.
D2 R1: the new copy has 4 of the reference's 5 iterations, equal root responses, status TimeoutExceededError, iteration 4
   ending at 929 s and the reference's iteration 5 starting at 880 s -> "R1 timing boundary"; times printed.
D3 R2: one reply of a batched call (batch of 4, position 3 of iteration 2, equal prompt) differs and the root response
   first differs in iteration 3 -> "R2"; kind llm_query_batched, batch size 4, prompt_equal True.
D4 R3: the root response differs in iteration 2 while every reply is equal -> "R3".
D5 clock sensitivity: references with wall_secs > 900 counted by status; the sampled d1 runs above 900 s named.
D6 the script never keeps a "score" field (rows) and prints no run id, task id or hash value.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_rb_sample_divergence.py
"""
import importlib.util, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def it(i, end, dur, root, calls):
    return {"type": "iteration", "iteration": i, "timestamp": f"2026-11-12T10:00:{0:02d}", "iteration_time": dur, "_end": end,
            "response": root, "code_blocks": [{"code": "", "result": {"rlm_calls": [{"response": r, "prompt": p} for r, p in calls]}}]}


def write_traj(folder, rid, its):
    d = os.path.join(folder, "trajectories", rid)
    os.makedirs(d, exist_ok=True)
    from datetime import datetime, timedelta
    t0 = datetime(2026, 11, 12, 10, 0, 0)
    with open(os.path.join(d, "t.jsonl"), "w") as f:
        f.write(json.dumps({"type": "metadata", "timestamp": t0.isoformat()}) + "\n")
        for x in its:
            x = dict(x)
            x["timestamp"] = (t0 + timedelta(seconds=x.pop("_end"))).isoformat()
            f.write(json.dumps(x) + "\n")


def main():
    spec = importlib.util.spec_from_file_location("rsd", os.path.join(HERE, "rb_sample_divergence.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    runs = json.load(open(os.path.join(HERE, "rb_runs.json")))
    sample = [x for h in ("1", "2") for x in runs["halves"][h]["determinism_sample"]]
    d1 = [i for i, r in enumerate(sample) if "_d1_" in r]
    base_its = [it(1, 10, 10, "a1", [("r1", "p1")]), it(2, 20, 10, "a2", [("r2", "p2"), ("r3", "p3")]), it(3, 30, 10, "a3", [])]

    def build(tmp, variant):
        new_rows, ref_rows = [], {"L": [], "d1": []}
        for i, rid in enumerate(sample):
            arm = "d1" if "_d1_" in rid else "L"
            ref_its, new_its, status_new, wall_ref, wall_new = base_its, base_its, "ok", 100.0, 110.0
            calls = [{"kind": "llm_query", "n": 1}] * 3
            calls_new = calls
            if variant == "r1" and i == d1[0]:
                ref_its = [it(k, 180 * k, 180, f"a{k}", []) for k in range(1, 6)]
                new_its = [it(k, [190, 380, 600, 929][k - 1], 190, f"a{k}", []) for k in range(1, 5)]
                status_new, wall_ref, wall_new = "TimeoutExceededError", 1331.0, 929.7
                calls = calls_new = []
            if variant == "r2" and i == d1[1]:
                ref_its = [it(1, 10, 10, "a1", [("r1", "p1")]), it(2, 20, 10, "a2", [("q", "p"), ("q", "p"), ("q", "p"), ("q", "p")]), it(3, 30, 10, "a3", [])]
                new_its = [it(1, 10, 10, "a1", [("r1", "p1")]), it(2, 20, 10, "a2", [("q", "p"), ("q", "p"), ("X", "p"), ("q", "p")]), it(3, 30, 10, "b3", [])]
                calls = calls_new = [{"kind": "llm_query", "n": 1}, {"kind": "llm_query_batched", "n": 4}]
            if variant == "r3" and i == d1[2]:
                new_its = [it(1, 10, 10, "a1", [("r1", "p1")]), it(2, 20, 10, "zz", [("r2", "p2"), ("r3", "p3")]), it(3, 30, 10, "a3", [])]
            n_sub = sum(c["n"] for c in calls_new)
            if i < 11:  # 11 of 16 executed
                new_rows.append({"run_id": rid, "depth": 1 if arm == "d1" else 0, "arm": "lib" if arm == "d1" else "L", "status": status_new,
                                 "wall_secs": wall_new, "iterations": len(new_its), "subcalls_attempted": n_sub, "score": 0.0,
                                 "subcall_records": calls_new})
                write_traj(os.path.join(tmp, "outputs", "rba_s1", "rb"), rid, new_its)
            ref_rows[arm].append({"run_id": rid, "depth": 1 if arm == "d1" else 0, "arm": "lib" if arm == "d1" else "L", "status": "TimeoutExceededError" if wall_ref > 900 else "ok",
                                  "wall_secs": wall_ref, "iterations": len(ref_its), "subcalls_attempted": sum(c["n"] for c in calls),
                                  "score": 1.0, "subcall_records": calls})
            write_traj(os.path.join(tmp, os.path.dirname(runs["reference_files"][arm][0])), rid, ref_its)
        ref_rows["d1"].append({"run_id": "extra_d1", "depth": 1, "arm": "lib", "status": "ok", "wall_secs": 950.0, "iterations": 3,
                               "subcalls_attempted": 0, "subcall_records": []})
        os.makedirs(os.path.join(tmp, "outputs", "rb_s1", "rb"), exist_ok=True)
        open(os.path.join(tmp, "outputs", "rb_s1", "rb", "results.jsonl"), "w").close()
        with open(os.path.join(tmp, "outputs", "rba_s1", "rb", "results.jsonl"), "w") as f:
            for r in new_rows:
                f.write(json.dumps(r) + "\n")
        for arm in ("L", "d1"):
            for k, p in enumerate(runs["reference_files"][arm]):
                os.makedirs(os.path.dirname(os.path.join(tmp, p)), exist_ok=True)
                with open(os.path.join(tmp, p), "w") as f:
                    for r in (ref_rows[arm] if k == 0 else []):
                        f.write(json.dumps(r) + "\n")
        return "\n".join(m.analyse(tmp))

    with tempfile.TemporaryDirectory() as tmp:
        out = build(os.path.join(tmp, "eq"), "eq")
        check("D1 equal copies: 11 executed with ratios, 5 not executed, no differing run",
              out.count("equal root responses;") == 11 and out.count("not executed yet") == 5 and "DIFFERS" not in out and "= 1.1" in out)
        out = build(os.path.join(tmp, "r1"), "r1")
        check("D2 R1 timing boundary with iteration times (end of 4 at 929.0, start of 5 at 720.0 in the reference)",
              "R1 timing boundary" in out and "end_of_iteration_4_in_shorter_copy_s: 929.0" in out and "start_of_iteration_5_in_longer_copy_s: 720.0" in out)
        out = build(os.path.join(tmp, "r2"), "r2")
        check("D3 R2 first reply difference: iteration 2, position 3, llm_query_batched, batch 4, prompt equal",
              "R2 first difference in a sub-call reply" in out and "'iteration': 2, 'position_in_iteration': 3, 'global_position': 4, 'kind': 'llm_query_batched', 'batch_size': 4, 'prompt_equal': True" in out)
        out = build(os.path.join(tmp, "r3"), "r3")
        check("D4 R3 first difference in a root call (iteration 2)", "R3 first difference in a root call" in out and "first_root_difference_iteration: 2" in out)
        out = build(os.path.join(tmp, "r1b"), "r1")
        check("D5 clock sensitivity: d1 references > 900 s counted by status; the sampled d1 run named",
              "d1 references (Step A-131K): 9 runs; > 900 s: 2" in out and f"#{d1[0] + 1:02d} (1331.0 s, TimeoutExceededError)" in out)
        r = m.rows(["outputs/rba_s1/rb/results.jsonl"], os.path.join(tmp, "r1b"))
        leak = any(s in out for s in sample) or any(len(w) == 64 and all(c in "0123456789abcdef" for c in w) for w in out.split())
        check("D6 no score field kept; no run id or hash printed", all("score" not in v for v in r.values()) and not leak)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
