"""Report of the second-model pilot and the pre-registered pilot -> main session rules (docs/gap1-go-stop-rules.md,
"Second model"; PROPOSED 2026-11-06, written before the pilot). PROCESS MEASURES ONLY: the pilot is EXCLUDED from every
analysis and scores are neither computed nor read (the field "score" is only checked to be empty). Prints counts, times,
run ids and memory figures; never prompts, replies, context text or model text.

Input: the downloaded pilot output folder (Kaggle /kaggle/working): env.json, timings.json, vllm_qwen3-8b.log,
pilot8b/results.jsonl with pilot8b/trajectories/, pilot8b_stress/stress.json; and the version-15 rows (Qwen3-4B times).

GO conditions (all must hold; otherwise STOP and report to the project lead; nothing is changed by the agent):
  C1 model: served qwen3-8b, no model error, revision b968826d9c46dd6066d109eabc6255188de91218, session "pilot".
  C2 no thinking: sanity reply without think tag; positive control with >= 1 tag; sanity prompt 28 tokens (the empty
     think block of the non-thinking template, as in v1/v2); 0 root and 0 sub-call responses with a tag in the pilot
     runs; 0 stress replies with a tag.
  C3 runs: all 5 listed runs executed, status ok or TimeoutExceededError; no score recorded.
  C4 context overflow: 0 pilot runs with a context overflow (Qwen3-4B: 0 of 480 runs at 16K).
  C5 sub-calls: 0 failed sub-calls in the pilot runs (Qwen3-4B: 0 failed in the window replication).
  C6 stress: 20 of 20 completed, 0 failed, chunk latency < 450 s (half the R9 socket timeout), calibration measured.
  C7 run time: no pilot run longer than 1,020 s (the start guard: 900 s task cap + 120 s).
  C8 cost: tools/m8b_cost.py plan() with the pilot ratios gives k in {2, 3} and a point estimate <= 20 GPU-h.
GO means: the main sessions are the runner variants "main-1-of-k" ... "main-k-of-k" (cap 41,400 s each), each pushed
only with the project lead's approval; nothing else changes. STOP means: no main-session push; the project lead decides;
the pre-registration is not edited (a changed design is a new pre-registration).
Reported, no condition: memory lines of the vLLM log (weights, KV cache, blocks, concurrency), preemption warnings,
maximum running / pending requests and KV-cache use (vLLM's 5-s metric lines, whole log and the stress window),
the stress /metrics summary, turns longer than 60 s and depth-0 root calls at the 2,048-token cap, setup times.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/pilot8b_report.py --pilot <output folder>
    [--wrep outputs/wrep/wrep/results.jsonl] [--reps 100000]
Exit 0 = GO, 3 = STOP (reasons printed), 2 = input error.
"""
import argparse, glob, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REVISION = "b968826d9c46dd6066d109eabc6255188de91218"
SANITY_PROMPT_TOKENS = 28
LAT_MAX, RUN_MAX = 450.0, 1020.0
METRIC_LINE = re.compile(r"^\w+ (\d\d-\d\d \d\d:\d\d:\d\d) .*Running: (\d+) reqs, Swapped: (\d+) reqs, Pending: (\d+) reqs, "
                         r"GPU KV cache usage: ([\d.]+)%")
PREEMPT = re.compile(r"^\w+ (\d\d-\d\d \d\d:\d\d:\d\d) .*preempted by PreemptionMode")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def jload(path):
    try:
        return json.load(open(path))
    except (OSError, json.JSONDecodeError):
        return None


def log_measures(path, window=None):
    """Counts from vLLM's metric and preemption lines (no prompt text is read: other lines are skipped by the regex)."""
    out = {"metric_lines": 0, "running_max": None, "pending_max": None, "pending_lines": 0, "swapped_max": None,
           "kv_usage_pct_max": None, "preemption_warnings": 0}
    if not path or not os.path.exists(path):
        return None
    inside = (lambda ts: window[0] <= ts <= window[1]) if window else (lambda ts: True)
    for line in open(path, errors="ignore"):
        m = METRIC_LINE.match(line)
        if m and inside(m[1]):
            out["metric_lines"] += 1
            for k, v in (("running_max", int(m[2])), ("swapped_max", int(m[3])), ("pending_max", int(m[4])),
                         ("kv_usage_pct_max", float(m[5]))):
                out[k] = v if out[k] is None else max(out[k], v)
            out["pending_lines"] += int(m[4]) > 0
        p = PREEMPT.match(line)
        if p and inside(p[1]):
            out["preemption_warnings"] += 1
    return out


def long_turns(traj_dir, run_id):
    n = 0
    for f in glob.glob(os.path.join(traj_dir, run_id, "*.jsonl")):
        for line in open(f, errors="ignore"):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            t = d.get("iteration_time")
            n += isinstance(t, (int, float)) and t > 60
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", required=True)
    ap.add_argument("--wrep", default=os.path.join(HERE, "..", "outputs", "wrep", "wrep", "results.jsonl"))
    ap.add_argument("--reps", type=int, default=100000)
    a = ap.parse_args(argv)
    try:
        pilot = json.load(open(os.path.join(HERE, "m8b_pilot.json")))
        cost = load("m8b_cost", os.path.join(HERE, "m8b_cost.py"))
        runner = load("run_rlm", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
        rows = {}
        for line in open(os.path.join(a.pilot, "pilot8b", "results.jsonl")):
            d = json.loads(line)
            if d.get("status") not in (None, "", "skipped_budget"):
                rows.setdefault(d["run_id"], d)
    except (OSError, json.JSONDecodeError) as e:
        print(f"input error: {type(e).__name__}")
        return 2
    env, tim, stress = (jload(os.path.join(a.pilot, f)) for f in ("env.json", "timings.json", os.path.join("pilot8b_stress", "stress.json")))
    tim = tim if isinstance(tim, list) else (tim or {}).get("stages", []) if tim else []
    stage = {r.get("stage"): r for r in tim}
    sanity = stage.get("sanity:qwen3-8b") or {}
    download = stage.get("download:qwen3-8b") or {}
    stop = []

    def cond(name, ok, detail):
        print(f"{'OK  ' if ok else 'STOP'} {name}: {detail}")
        if not ok:
            stop.append(name)

    print("second-model pilot report (process measures only; no scores)")
    print("setup stages (s): " + ", ".join(f"{r.get('stage')} {r.get('secs')}" for r in tim if not str(r.get('stage', '')).startswith("worker")))
    cond("C1 model", bool(env) and env.get("served_model") == "qwen3-8b" and not env.get("model_errors")
         and download.get("revision") == REVISION and env.get("m8b_session") == "pilot",
         f"served {env.get('served_model') if env else None}, errors {len(env.get('model_errors') or []) if env else None}, "
         f"revision {download.get('revision')}, session {env.get('m8b_session') if env else None}")
    tag_root = sum(r.get("root_responses_with_think_tag") or 0 for r in rows.values())
    tag_sub = sum(r.get("subcall_responses_with_think_tag") or 0 for r in rows.values())
    checked = (sum(r.get("root_responses_checked") or 0 for r in rows.values()), sum(r.get("subcall_responses_checked") or 0 for r in rows.values()))
    ctrl = (sanity.get("think_control") or {}).get("think_tags")
    ptok = (sanity.get("usage") or {}).get("prompt_tokens")
    st_tags = (stress or {}).get("replies_with_think_tag")
    cond("C2 no thinking", sanity.get("think_tags_reply") == 0 and (ctrl or 0) >= 1 and ptok == SANITY_PROMPT_TOKENS
         and tag_root == 0 and tag_sub == 0 and st_tags == 0,
         f"sanity reply tags {sanity.get('think_tags_reply')}, control tags {ctrl}, sanity prompt tokens {ptok} (expected "
         f"{SANITY_PROMPT_TOKENS}); responses with a tag: root {tag_root} of {checked[0]}, sub-call {tag_sub} of {checked[1]}, "
         f"stress {st_tags}")
    listed = pilot["run_ids"]
    have = [x for x in listed if x in rows]
    scored = sum(rows[x].get("score") is not None for x in have)
    status = {x: rows[x].get("status") for x in have}
    cond("C3 runs", len(have) == len(listed) and all(s in ("ok", "TimeoutExceededError") for s in status.values()) and not scored,
         f"{len(have)} of {len(listed)} executed; statuses {sorted(set(status.values()))}; rows with a score: {scored}")
    over = sum(bool(rows[x].get("context_overflow")) for x in have)
    cond("C4 context overflow", over == 0, f"{over} runs")
    failed = sum(rows[x].get("subcalls_failed") or 0 for x in have)
    errs = [e for x in have for e in (rows[x].get("subcall_error_strings") or []) + (rows[x].get("subcall_error_exceptions") or [])]
    cond("C5 failed sub-calls", failed == 0, f"{failed} failed" + (f"; error kinds {[(e.get('where'), e.get('exc_type'), e.get('count')) for e in errs]}" if errs else ""))
    lat = (stress or {}).get("chunk_latency_s")
    cond("C6 stress", bool(stress) and stress.get("completed") == 20 and stress.get("failed") == 0 and lat is not None
         and lat < LAT_MAX and not (stress.get("calibration") or {}).get("fallback"),
         f"completed {(stress or {}).get('completed')}, failed {(stress or {}).get('failed')}, chunk {lat} s (limit {LAT_MAX}), "
         f"calibration {(stress or {}).get('calibration')}")
    secs = {x: rows[x].get("wall_secs") or 0.0 for x in have}
    cond("C7 run time", all(v <= RUN_MAX for v in secs.values()), f"max {max(secs.values(), default=None)} s (limit {RUN_MAX})")

    t4 = pilot["qwen3_4b_wall_secs_version15"]
    traj = os.path.join(a.pilot, "pilot8b", "trajectories")
    print("runs: run id | status | 8B s | 4B s (v15) | ratio | iterations | ended by | sub-calls att/compl/failed | overflow | "
          "root calls at cap | turns > 60 s")
    for x in listed:
        if x not in rows:
            print(f"  {x} | not executed")
            continue
        d = rows[x]
        print(f"  {x} | {d.get('status')} | {secs[x]} | {t4[x]} | {secs[x] / t4[x]:.2f} | {d.get('iterations')} | {d.get('ended_by')} | "
              f"{d.get('subcalls_attempted')}/{d.get('subcalls_completed')}/{d.get('subcalls_failed')} | {d.get('context_overflow')} | "
              f"{d.get('root_calls_at_max_tokens')} | {long_turns(traj, x)}")
    ratio = {}
    for dep in ("d0", "d1"):
        ks = [x for x in have if f"_{dep}_" in x]
        ratio[dep] = sum(secs[x] for x in ks) / sum(t4[x] for x in ks) if len(ks) >= 2 and sum(t4[x] for x in ks) else None
    print(f"time ratios 8B / 4B (sum over the pilot runs): depth 0 {ratio['d0']}, depth 1 {ratio['d1']}")
    if ratio["d0"] is None or ratio["d1"] is None:
        cond("C8 cost", False, "fewer than 2 executed pilot runs at a depth")
    else:
        pl = cost.plan(cost.blocks_h40(os.path.join(HERE, "..")), ratio["d0"], ratio["d1"], reps=a.reps)
        cond("C8 cost", pl["k"] in (2, 3) and not pl["stop"],
             f"r0 {pl['r0_used']}, r1 {pl['r1_used']}, p {pl['p']}: k {pl['k']}, point {pl.get('point_total_gpu_h')} GPU-h, "
             f"sum of session p90 {pl.get('p90_total_gpu_h')}; {'; '.join(pl['stop']) or 'no stop'}")
        for i, s in enumerate(pl["sessions"] or []):
            print(f"  main-{i + 1}-of-{pl['k']}: {s['tasks']} tasks, {s['runs']} runs, point {s['point_gpu_h']} GPU-h, "
                  f"p50 / p90 / p99 {s['p50_gpu_h']} / {s['p90_gpu_h']} / {s['p99_gpu_h']}, all runs start in "
                  f"{100 * s['all_start_share']:.1f}%")
    vlog = os.path.join(a.pilot, "vllm_qwen3-8b.log")
    mem = runner._vllm_memory_lines(__import__("pathlib").Path(vlog)) if os.path.exists(vlog) else None
    print(f"vLLM memory lines: {({k: v for k, v in mem.items() if k != 'error_lines'} if mem else None)}; "
          f"error lines: {len((mem or {}).get('error_lines') or [])}")
    print(f"vLLM metric lines, whole log: {log_measures(vlog)}")
    if stress:
        print(f"vLLM metric lines, stress window {stress.get('start_utc')} - {stress.get('end_utc')}: "
              f"{log_measures(vlog, (stress.get('start_utc'), stress.get('end_utc')))}")
        print(f"stress /metrics: available {stress.get('metrics_available')}, samples {stress.get('samples')}, max "
              f"{stress.get('metrics_max')}, samples with waiting {stress.get('samples_with_waiting')}, delta "
              f"{stress.get('metrics_delta')} (generation tokens expected {20 * 1024}); reply chars min / max "
              f"{min(stress.get('reply_chars') or [0])} / {max(stress.get('reply_chars') or [0])}")
    print("RESULT: " + ("GO (main sessions as above, each push with the project lead's approval)" if not stop
                        else f"STOP and report to the project lead ({', '.join(stop)})"))
    return 0 if not stop else 3


if __name__ == "__main__":
    sys.exit(main())
