"""Tests of the pilot -> main session rules in tools/pilot8b_report.py on synthetic pilot folders (no dataset text, no
model text: generated numbers and fixed strings only). One folder meets every GO condition; each variant breaks one
condition and must give STOP (exit 3) naming it. The Qwen3-4B times come from tools/m8b_pilot.json.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/test_pilot8b_report.py
"""
import contextlib, copy, importlib.util, io, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []
REV = "b968826d9c46dd6066d109eabc6255188de91218"


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def base():
    pilot = json.load(open(os.path.join(HERE, "m8b_pilot.json")))
    t4 = pilot["qwen3_4b_wall_secs_version15"]
    rows = []
    for rid in pilot["run_ids"]:
        d1 = "_d1_" in rid
        rows.append({"run_id": rid, "task_id": rid.split("_d")[0], "depth": int(d1), "status": "ok", "score": None,
                     "model": "qwen3-8b", "wall_secs": round(1.37 * t4[rid], 1), "iterations": 4, "ended_by": "answer_ready",
                     "subcalls_attempted": 5 if d1 else 0, "subcalls_completed": 5 if d1 else 0, "subcalls_failed": 0,
                     "context_overflow": False, "root_calls_at_max_tokens": 0, "root_responses_checked": 4,
                     "root_responses_with_think_tag": 0, "subcall_responses_checked": 5 if d1 else 0,
                     "subcall_responses_with_think_tag": 0, "subcall_error_strings": [], "subcall_error_exceptions": []})
    env = {"served_model": "qwen3-8b", "model_errors": [], "m8b_session": "pilot"}
    tim = [{"stage": "install", "secs": 70.0}, {"stage": "download:qwen3-8b", "secs": 78.6, "revision": REV},
           {"stage": "vllm_start:qwen3-8b", "secs": 165.0},
           {"stage": "sanity:qwen3-8b", "secs": 1.1, "reply": "42", "think_tags_reply": 0,
            "usage": {"prompt_tokens": 28, "completion_tokens": 3}, "think_control": {"think_tags": 2, "usage": {}}}]
    stress = {"completed": 20, "failed": 0, "chunk_latency_s": 210.5, "calibration": {"chars_per_token": 3.4},
              "replies_with_think_tag": 0, "metrics_available": True, "samples": 200, "metrics_max": {"running": 16},
              "samples_with_waiting": 40, "metrics_delta": {"generation_tokens": 20480.0}, "reply_chars": [4000] * 20,
              "start_utc": "11-08 01:00:00", "end_utc": "11-08 01:03:30"}
    log = ["INFO 11-08 00:10:00 [worker.py:287] model weights take 7.64GiB; non_torch_memory takes 0.12GiB; PyTorch activation "
           "peak memory takes 2.38GiB; the rest of the memory reserved for KV Cache is 2.96GiB.",
           "INFO 11-08 00:10:00 [executor_base.py:112] # cuda blocks: 2695, # CPU blocks: 3640",
           "INFO 11-08 00:10:00 [executor_base.py:117] Maximum concurrency for 32768 tokens per request: 1.32x",
           "INFO 11-08 01:01:00 [metrics.py:486] Avg prompt throughput: 900.0 tokens/s, Avg generation throughput: 120.0 tokens/s, "
           "Running: 11 reqs, Swapped: 0 reqs, Pending: 9 reqs, GPU KV cache usage: 99.1%, CPU KV cache usage: 0.0%.",
           "WARNING 11-08 01:01:05 [scheduler.py:1754] Sequence group 7 is preempted by PreemptionMode.RECOMPUTE mode because "
           "there is not enough KV cache space."]
    return {"rows": rows, "env": env, "tim": tim, "stress": stress, "log": log}


def write(folder, b):
    os.makedirs(os.path.join(folder, "pilot8b", "trajectories"), exist_ok=True)
    os.makedirs(os.path.join(folder, "pilot8b_stress"), exist_ok=True)
    with open(os.path.join(folder, "pilot8b", "results.jsonl"), "w") as f:
        for r in b["rows"]:
            f.write(json.dumps(r) + "\n")
    json.dump(b["env"], open(os.path.join(folder, "env.json"), "w"))
    json.dump(b["tim"], open(os.path.join(folder, "timings.json"), "w"))
    json.dump(b["stress"], open(os.path.join(folder, "pilot8b_stress", "stress.json"), "w"))
    open(os.path.join(folder, "vllm_qwen3-8b.log"), "w").write("\n".join(b["log"]) + "\n")


def run(rep, b, tmp, tag):
    folder = os.path.join(tmp, tag)
    write(folder, b)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = rep.main(["--pilot", folder, "--reps", "2000"])
    return code, buf.getvalue()


def main():
    spec = importlib.util.spec_from_file_location("pilot8b_report", os.path.join(HERE, "pilot8b_report.py"))
    rep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rep)
    with tempfile.TemporaryDirectory() as tmp:
        code, out = run(rep, base(), tmp, "go")
        check("R1 all conditions met: GO (exit 0), k = 2, every condition OK, memory and log measures reported",
              code == 0 and "RESULT: GO" in out and "k 2" in out and sum(l.startswith("OK ") for l in out.splitlines()) == 8 and "'kv_cache_gib': '2.96'" in out
              and "'preemption_warnings': 1" in out and "'pending_max': 9" in out)
        variants = []

        def v(name, cond, fn):
            b = base()
            fn(b)
            variants.append((name, cond, b))
        v("revision differs", "C1", lambda b: b["tim"][1].update(revision="0" * 40))
        v("fallback model served", "C1", lambda b: b["env"].update(served_model="qwen3-4b-instruct-2507"))
        v("positive control without tag", "C2", lambda b: b["tim"][3]["think_control"].update(think_tags=0))
        v("sanity prompt 24 tokens (no empty think block)", "C2", lambda b: b["tim"][3]["usage"].update(prompt_tokens=24))
        v("a sub-call response with a tag", "C2", lambda b: b["rows"][2].update(subcall_responses_with_think_tag=1))
        v("a tagged stress reply", "C2", lambda b: b["stress"].update(replies_with_think_tag=1))
        v("a listed run not executed", "C3", lambda b: b["rows"].pop())
        v("a run with a score", "C3", lambda b: b["rows"][0].update(score=1.0))
        v("an unexpected status", "C3", lambda b: b["rows"][1].update(status="BadRequestError"))
        v("a context overflow", "C4", lambda b: b["rows"][0].update(context_overflow=True))
        v("a failed sub-call", "C5", lambda b: b["rows"][3].update(subcalls_failed=1))
        v("stress latency 450 s", "C6", lambda b: b["stress"].update(chunk_latency_s=450.0))
        v("a failed stress prompt", "C6", lambda b: b["stress"].update(completed=19, failed=1))
        v("calibration fallback", "C6", lambda b: b["stress"]["calibration"].update(fallback=True))
        v("a run of 1,100 s", "C7", lambda b: b["rows"][2].update(wall_secs=1100.0))
        v("depth-1 ratio 4 (point estimate over 20 GPU-h)", "C8", lambda b: [r.update(wall_secs=4.0 * r["wall_secs"] / 1.37)
                                                                            for r in b["rows"] if r["depth"] == 1])
        for i, (name, cond, b) in enumerate(variants):
            code, out = run(rep, b, tmp, f"v{i}")
            stopped = [l.split(":")[0].split()[1] for l in out.splitlines() if l.startswith("STOP ")]
            # a long run also raises the time ratio, so C7 may come with C8
            allowed = {"C7", "C8"} if cond == "C7" else {cond}
            check(f"R{i + 2} {name}: STOP (exit 3) by {cond}" + (" (with C8 allowed)" if cond == "C7" else " only"),
                  code == 3 and cond in stopped and set(stopped) <= allowed and "RESULT: STOP" in out)
        b = base()
        b["rows"] = [r for r in b["rows"] if r["depth"] == 1]
        code, out = run(rep, b, tmp, "nod0")
        check(f"R{len(variants) + 2} fewer than 2 depth-0 runs: STOP by C3 and C8", code == 3 and "STOP C3" in out and "STOP C8" in out)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
