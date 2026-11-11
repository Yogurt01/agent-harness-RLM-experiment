"""Report of the second-model redesign (c') pilot and its pilot -> main rules (docs/gap1-go-stop-rules.md, "Second
model, redesign (c')"; PROPOSED, written before the pilot). PROCESS MEASURES ONLY: the pilot is EXCLUDED from every
analysis and scores are neither computed nor read (the field "score" is only checked to be empty). Prints counts, times,
run ids and memory figures; never prompts, replies, context text or model text.

Input: the downloaded pilot output folder: env.json, timings.json, vllm_qwen3-8b.log, cppilot/results.jsonl with
cppilot/trajectories/, cppilot_stress/stress.json; the run list and Qwen3-4B (version-15) times of tools/cprime_pilot.json.

GO conditions (all must hold; otherwise STOP and report to the project lead; nothing is changed by the agent):
  C1 model: served qwen3-8b, no model error, revision b968826d9c46dd6066d109eabc6255188de91218, session "cp-pilot".
  C2 no thinking: sanity reply without think tag; positive control with >= 1 tag; sanity prompt 28 tokens; 0 root and
     0 sub-call responses with a tag in the pilot runs. The stress batch's forced-length replies are reported with their
     tag count but are not a condition.
  C3 runs: all 7 listed runs executed, status ok or TimeoutExceededError; no score recorded.
  C4 context overflow: 0 pilot runs with a context overflow.
  C5 sub-calls: 0 failed sub-calls in the pilot runs, not counting sub-calls answered by the enforced limit
     (subcalls_failed - subcalls_limit_blocked).
  C6 stress: 20 of 20 completed, 0 failed, chunk latency < 450 s, calibration measured.
  C7 run time: no pilot run longer than 1,320 s (the start guard of (c')); a listed run without a result row counts as
     longer.
  C8 cost (the redesign's rule; tools/cprime_cost.py): x = the number of the 5 listed depth-1 runs that reached the limit
     (wall_secs >= 900 s, or no row); f = x / 5 (the one-sided 80% Clopper-Pearson upper bound is printed for reference
     only); r0 = max(1.37, the 8B / 4B time ratio over the executed depth-0 runs; 1.37 if none); r1 = max(1.37, the
     ratio over the executed depth-1 runs that did not reach the limit; 1.37 if none); p = 0.05; k = the smallest of
     2, 3, 4 for which every main session's resampled 90th percentile is <= 41,400 s and all its runs start in >= 90% of
     repetitions; STOP if none, or if the point estimate of the k sessions together exceeds 30 GPU-h.
GO means: the main sessions are the runner variants "cp-main-1-of-k" ... "cp-main-k-of-k" (cap 41,400 s each); a GO
authorises no push: each main session is pushed only with the project lead's approval of that push. STOP means: no
main-session push; the project lead decides; the pre-registration is not edited.
Reported, no condition: as tools/pilot8b_report.py (vLLM memory, preemptions, running / pending requests and KV-cache
use, the stress /metrics summary, turns over 60 s, root calls at the 2,048-token cap, setup times), plus per run whether
the limit was reached and subcalls_limit_blocked, and the stress replies' think-tag count.

Self-check: before any data is read, the sha256 of every file the script imports or reads from kernel/ and tools/
(PINNED below: tools/cprime_cost.py, tools/m8b_cost.py, tools/pilot8b_report.py, kernel/run_rlm.py,
tools/cprime_pilot.json) is compared with the pinned value; on a difference the script exits 2 and names the file(s)
only.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/cprime_pilot_report.py --pilot <output folder>
    [--reps 20000]
Exit 0 = GO, 3 = STOP (reasons printed), 2 = input error.
"""
import argparse, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REVISION = "b968826d9c46dd6066d109eabc6255188de91218"
SESSION = "cp-pilot"
SANITY_PROMPT_TOKENS = 28
LAT_MAX, RUN_MAX, LIMIT_S = 450.0, 1320.0, 900.0
PINNED = {  # paths relative to experiments/rlm-repro/; fixed 2026-11-10
    "tools/cprime_cost.py": "28626e86f96795e1047fc23e0200fd182c35be5a62a8cadd95b6645438ab95f1",
    "tools/m8b_cost.py": "307d2794ce02b702cfdbb0c47f9eff6cb6e3cf5d614e9d6969a73dc8b079596f",
    "tools/pilot8b_report.py": "2d81b2a1a5dfd4cddf793bd78677a6d13e14759c58eacaa40715f400e8e21c5a",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
    "tools/cprime_pilot.json": "58fb39a10aec5c58a17ef85c50825cb7b2f10ff0b069fdac9c1b89edd4309072",
}


def verify(pinned, root=os.path.join(HERE, "..")):
    """Files (relative paths) that are missing or whose sha256 differs from the pinned value."""
    import hashlib
    return [p for p, s in pinned.items()
            if not os.path.exists(os.path.join(root, p)) or hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest() != s]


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


def rule(cost, per_task, rows, pilot, reps):
    """The C8 rule. Returns (x, f, r0, r1, plan)."""
    t4 = pilot["qwen3_4b_wall_secs_version15"]
    d1 = [k for k in pilot["run_ids"] if "_d1_" in k]
    d0 = [k for k in pilot["run_ids"] if "_d0_" in k]
    reached = [k for k in d1 if k not in rows or (rows[k].get("wall_secs") or 0.0) >= LIMIT_S]
    x = len(reached)
    f = x / len(d1)

    def ratio(keys):
        keys = [k for k in keys if k in rows]
        den = sum(t4[k] for k in keys)
        return sum(rows[k].get("wall_secs") or 0.0 for k in keys) / den if keys and den else None
    q0, q1 = ratio(d0), ratio([k for k in d1 if k not in reached])
    r0 = max(cost.R_PRIOR, q0) if q0 is not None else cost.R_PRIOR
    r1 = max(cost.R_PRIOR, q1) if q1 is not None else cost.R_PRIOR
    return x, f, r0, r1, cost.plan(per_task, f, r0, r1, reps=reps)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", required=True)
    ap.add_argument("--reps", type=int, default=20000)
    a = ap.parse_args(argv)
    bad = verify(PINNED)
    if bad:
        print("self-check failed, file(s) differ from the pinned sha256: " + ", ".join(bad))
        return 2
    try:
        pilot = json.load(open(os.path.join(HERE, "cprime_pilot.json")))
        cost = load("cprime_cost", os.path.join(HERE, "cprime_cost.py"))
        rows = {}
        res = os.path.join(a.pilot, "cppilot", "results.jsonl")
        if os.path.exists(res):
            for line in open(res):
                d = json.loads(line)
                if d.get("status") not in (None, "", "skipped_budget"):
                    rows.setdefault(d["run_id"], d)
    except (OSError, json.JSONDecodeError) as e:
        print(f"input error: {type(e).__name__}")
        return 2
    env, tim, stress = (jload(os.path.join(a.pilot, f)) for f in ("env.json", "timings.json", os.path.join("cppilot_stress", "stress.json")))
    tim = tim if isinstance(tim, list) else (tim or {}).get("stages", []) if tim else []
    stage = {r.get("stage"): r for r in tim}
    sanity = stage.get("sanity:qwen3-8b") or {}
    download = stage.get("download:qwen3-8b") or {}
    stop = []

    def cond(name, ok, detail):
        print(f"{'OK  ' if ok else 'STOP'} {name}: {detail}")
        if not ok:
            stop.append(name)

    print("second-model redesign (c') pilot report (process measures only; no scores)")
    print("setup stages (s): " + ", ".join(f"{r.get('stage')} {r.get('secs')}" for r in tim if not str(r.get('stage', '')).startswith("worker")))
    cond("C1 model", bool(env) and env.get("served_model") == "qwen3-8b" and not env.get("model_errors")
         and download.get("revision") == REVISION and env.get("m8b_session") == SESSION,
         f"served {env.get('served_model') if env else None}, errors {len(env.get('model_errors') or []) if env else None}, "
         f"revision {download.get('revision')}, session {env.get('m8b_session') if env else None}")
    tag_root = sum(r.get("root_responses_with_think_tag") or 0 for r in rows.values())
    tag_sub = sum(r.get("subcall_responses_with_think_tag") or 0 for r in rows.values())
    checked = (sum(r.get("root_responses_checked") or 0 for r in rows.values()), sum(r.get("subcall_responses_checked") or 0 for r in rows.values()))
    ctrl = (sanity.get("think_control") or {}).get("think_tags")
    ptok = (sanity.get("usage") or {}).get("prompt_tokens")
    st_tags = (stress or {}).get("replies_with_think_tag")
    cond("C2 no thinking", sanity.get("think_tags_reply") == 0 and (ctrl or 0) >= 1 and ptok == SANITY_PROMPT_TOKENS
         and tag_root == 0 and tag_sub == 0,
         f"sanity reply tags {sanity.get('think_tags_reply')}, control tags {ctrl}, sanity prompt tokens {ptok} (expected "
         f"{SANITY_PROMPT_TOKENS}); responses with a tag: root {tag_root} of {checked[0]}, sub-call {tag_sub} of {checked[1]}; "
         f"stress replies with a tag {st_tags} (reported, not a condition)")
    listed = pilot["run_ids"]
    have = [x for x in listed if x in rows]
    scored = sum(rows[x].get("score") is not None for x in have)
    status = {x: rows[x].get("status") for x in have}
    cond("C3 runs", len(have) == len(listed) and all(s in ("ok", "TimeoutExceededError") for s in status.values()) and not scored,
         f"{len(have)} of {len(listed)} executed; statuses {sorted(set(status.values()))}; rows with a score: {scored}")
    over = sum(bool(rows[x].get("context_overflow")) for x in have)
    cond("C4 context overflow", over == 0, f"{over} runs")
    failed = sum(rows[x].get("subcalls_failed") or 0 for x in have)
    blocked = sum(rows[x].get("subcalls_limit_blocked") or 0 for x in have)
    errs = [e for x in have for e in (rows[x].get("subcall_error_strings") or []) + (rows[x].get("subcall_error_exceptions") or [])]
    cond("C5 failed sub-calls", failed - blocked == 0,
         f"{failed} failed, of which {blocked} answered by the enforced limit; {failed - blocked} counted"
         + (f"; error kinds {[(e.get('where'), e.get('exc_type'), e.get('count')) for e in errs]}" if errs else ""))
    lat = (stress or {}).get("chunk_latency_s")
    cond("C6 stress", bool(stress) and stress.get("completed") == 20 and stress.get("failed") == 0 and lat is not None
         and lat < LAT_MAX and not (stress.get("calibration") or {}).get("fallback"),
         f"completed {(stress or {}).get('completed')}, failed {(stress or {}).get('failed')}, chunk {lat} s (limit {LAT_MAX}), "
         f"calibration {(stress or {}).get('calibration')}")
    secs = {x: rows[x].get("wall_secs") or 0.0 for x in have}
    missing = [x for x in listed if x not in rows]
    cond("C7 run time", all(v <= RUN_MAX for v in secs.values()) and not missing,
         f"max {max(secs.values(), default=None)} s (limit {RUN_MAX}); listed runs without a row (counted as longer): {len(missing)}")

    t4 = pilot["qwen3_4b_wall_secs_version15"]
    print("runs: run id | status | 8B s | 4B s (v15) | ratio | limit reached | limit-blocked sub-calls | iterations | "
          "sub-calls att/compl/failed | overflow | root calls at cap")
    for x in listed:
        if x not in rows:
            print(f"  {x} | not executed | | {t4[x]} | | {'yes (no row)' if '_d1_' in x else '-'}")
            continue
        d = rows[x]
        print(f"  {x} | {d.get('status')} | {secs[x]} | {t4[x]} | {secs[x] / t4[x]:.2f} | {secs[x] >= LIMIT_S} | "
              f"{d.get('subcalls_limit_blocked')} | {d.get('iterations')} | "
              f"{d.get('subcalls_attempted')}/{d.get('subcalls_completed')}/{d.get('subcalls_failed')} | {d.get('context_overflow')} | "
              f"{d.get('root_calls_at_max_tokens')}")
    per_task = cost.mc.blocks_h40(os.path.join(HERE, ".."))
    x, f, r0, r1, pl = rule(cost, per_task, rows, pilot, a.reps)
    n1 = sum("_d1_" in k for k in listed)
    cond("C8 cost", pl["k"] in cost.KS and not pl["stop"],
         f"x {x} of {n1} depth-1 runs reached the limit, f {f:.2f} (80% upper bound, reference only: "
         f"{cost.cp_upper(x, n1, cost.CI_REF):.3f}); r0 {r0:.4f}, r1 {r1:.4f}, p {cost.P_RULE}: k {pl['k']}, point "
         f"{pl.get('point_total')} GPU-h, sum of session p90 {pl.get('p90_total')}; {'; '.join(pl['stop']) or 'no stop'}")
    for i, s in enumerate(pl.get("sessions") or []):
        print(f"  cp-main-{i + 1}-of-{pl['k']}: {s['tasks']} tasks, point {s['point_gpu_h']} GPU-h, p90 {s['p90_gpu_h']}, "
              f"all runs start in {100 * s['all_start_share']:.1f}%")
    vlog = os.path.join(a.pilot, "vllm_qwen3-8b.log")
    old = load("pilot8b_report", os.path.join(HERE, "pilot8b_report.py"))  # its log readers, unchanged
    runner = load("run_rlm", os.path.join(HERE, "..", "kernel", "run_rlm.py"))  # its vLLM memory-line reader
    mem = runner._vllm_memory_lines(__import__("pathlib").Path(vlog)) if os.path.exists(vlog) else None
    print(f"vLLM memory lines: {({k: v for k, v in mem.items() if k != 'error_lines'} if mem else None)}; "
          f"error lines: {len((mem or {}).get('error_lines') or [])}")
    print(f"vLLM metric lines, whole log: {old.log_measures(vlog)}")
    if stress:
        print(f"vLLM metric lines, stress window {stress.get('start_utc')} - {stress.get('end_utc')}: "
              f"{old.log_measures(vlog, (stress.get('start_utc'), stress.get('end_utc')))}")
        print(f"stress /metrics: available {stress.get('metrics_available')}, samples {stress.get('samples')}, max "
              f"{stress.get('metrics_max')}, delta {stress.get('metrics_delta')}; replies with a think tag "
              f"{stress.get('replies_with_think_tag')}")
    print("RESULT: " + (f"GO (main variants cp-main-1-of-{pl['k']} ... cp-main-{pl['k']}-of-{pl['k']}; each push only with the "
                        "project lead's approval)" if not stop else f"STOP and report to the project lead ({', '.join(stop)})"))
    return 0 if not stop else 3


if __name__ == "__main__":
    sys.exit(main())
