# Step A at 131,072 tokens (Step A-131K): complete analysis (Kaggle versions 11 and 12, 2026-10-28 and 2026-11-01)

**Status: NOT DETECTED.** Δ_L = d1 − d0(L) = **+5.6 points** of fully correct answers (d1 34.4, d0(L) 28.8 points, seed-averaged; 9 tasks up, 5 down, 26 tied), exact two-sided p = **0.222**. Holm over the "long input" family rejects nothing. **G3 passed** (37 of 40 tasks), so the result is read as a recursion effect: the root model did use sub-calls, and no depth-1 effect of about the MDE or larger was detected at this setting. Not detected ≠ no effect. [Src] `experiments/rlm-repro/outputs/stepA131k_analysis.txt`; [LOG.md](../experiments/rlm-repro/LOG.md), "Step A-131K re-run session 1 = Kaggle version 12 … and the Step A-131K analysis"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. All runs below have every depth-1 patch on.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output (at 16K).
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, model responses or prompts from the dataset appear here; tasks are anonymous indices t01–t40 over the 40 pre-registered tasks (`experiments/rlm-repro/tools/oolong_pick_h131k.json`), by sorted task id. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design and sessions
- **Pre-registration [Src]:** commit `29f9f29` (2026-10-28, before any Step A-131K run), approved by the project lead (mentor review pending). Depth 1, library prompt (= arm L's system prompt and metadata message), all patches (R5 `Connection: close`, R6 batch split into chunks of ≤ 20, R8 seeds and sub-call counts, R4 traceback filter) and sub-call error recording; the 40 H-131K tasks × seeds 1–4 (160 runs) at 131,072 tokens; 20,000-character cut, 12 iterations, root `max_tokens` 2048, sub-call `max_tokens` 1024, soft 900 s task timeout, temperature 0.7 / top_p 0.8 / top_k 20; `--max-model-len 65536`; model revision `cdbee75…` and dataset revision `81d2f8d9…` pinned, shard sha256 check fatal. Control d0(L) = arm L of H-131K (version 10) plus the fill-in runs (version 11). Test, Holm family, G3 and data rule: [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Step A at 131K".
- **Version 11 [Src]** (2026-10-28, runner `efe35d197d12da7f`): 78 of 160 runs executed, 82 `skipped_budget` (phase deadline). No analysis was run on the partial data ([stepA131k-partial.md](stepA131k-partial.md)).
- **Re-run [Src]:** prepared in `d3f8f1e` and amended in `f95684f` (up to two sessions, at most 23 GPU-h; amendment made before any Step A-131K result was computed). **Version 12** (pushed 2026-11-01 12:53:06 +07, runner `669227371d28618f`, `RERUN_SESSION = 1`, cap `--timeout 41400`, start guard 4,500 s): **82 of 82 listed runs executed** (76 `ok`, 6 `TimeoutExceededError`), so no session 2 was needed. Session 21,612.3 s; worker 21,251.5 s against a deadline of 40,743.7 s; no phase or model error; shard sha256 matched; **6.01 GPU-h**.
- **Analysis [Src]:** `tools/stepa131k_analysis.py` unchanged (sha256 prefix `3afe7dca32283c19`), run **once** with `--after-rerun`; d0 = H-131K and fill-in rows; d1 = the version-11 rows followed by the version-12 rows in one file. A first attempt with `python` did not start (`command not found`; no output); the same command was then run with `.venv/bin/python`.

## Completeness
| Arm | Runs | Missing | Tasks complete |
|---|---|---|---|
| d0(P') | 160 | 0 | 40 |
| d0(L) | 160 | 0 | 40 |
| d1 | 160 (78 from version 11, 82 from version 12) | 0 | 40 |

0 duplicate run ids. A run counts with its recorded score whatever its status, so the 11 depth-1 runs stopped by the soft task timeout (5 in version 11, 6 in version 12) count as recorded. [Src]

## Confirmatory result
| Measure | d0(P') | d0(L) | d1 |
|---|---|---|---|
| Fully correct, seed-averaged (points) | 18.8 | 28.8 | **34.4** |
| d1 fully correct per seed (of 40) | | | 18, 13, 13, 11 |

| Test | Effect | Up / down / tied | Exact p | Mean score (secondary) |
|---|---|---|---|---|
| **Step A-131K: Δ_L = d1 − d0(L)** | **+5.6 points** | 9 / 5 / 26 (up: t01, t04, t06, t09, t19, t24, t31, t35, t36; down: t07, t08, t21, t22, t23) | **0.222168** | +5.7 points, Monte Carlo p = 0.144739 |

**Holm, "long input" family [Src]:**
| Test | p | Rank | α | Rejected |
|---|---|---|---|---|
| H-131K (L − P', 35 tasks; fixed) | 0.104832 | 1 | 0.025 | no → procedure stops |
| Step A-131K (Δ_L) | 0.222168 | 2 | 0.05 | no |

**G3 [Src]:** 37 of 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds (threshold 5) → **passed**. Pre-registered reading: "not detected (no effect >= the MDE detected), read as recursion effect".

**Reading [Syn]:** at this setting (Qwen3-4B-Instruct-2507, 131,072 tokens, 20,000-character cut, 12-turn cap, 65,536-token server window), depth 1 with sub-calls that were actually used did not beat the prompt-matched depth-0 baseline by an amount the test could detect. The MDE is model-based: about 13 points at 40 × 4 **if depth-1 noise equals 16K depth-0 noise**; depth-1 noise and the noise at 131K are unknown [Unv]. The point estimate (+5.6) is below that MDE, so an effect of this size could exist undetected.

## Exploratory results (no confirmatory claim)
**Paper-style comparison [Src]:** Δ_P' = d1 − d0(P') = **+15.6 points**, 19 up / 6 down / 15 tied, exact p = 0.021518; mean score +15.7. It is outside the Holm family. d1 uses arm L's prompt, so Δ_P' = (L − P') + Δ_L = +10.0 + 5.6 by construction: it mixes the depth-0 prompt difference with depth. [Syn]

**Sensitivity without the run with the new error types** (`tools/stepa131k_exploratory.py`, output `outputs/stepA131k_exploratory.txt`) [Src]. Both new sub-call error types occurred in **one run** (t26 seed 2; see "Error records"), not two. With that run treated as missing (t26's d1 averaged over its other 3 seeds; d0 keeps 4 seeds): Δ_L +5.6 (9 / 5 / 26, p = 0.2222), Δ_P' +15.6 (19 / 6 / 15, p = 0.0215). Dropping seed 2 of t26 from both d0 arms as well (seed-matched) gives the same values. **No number changes at the reported precision.** (Unrelated to the 16K Step A run that also had failures in "t26 seed 2": the indices are over different task sets.)

**By context window [Src]** (the 40 tasks share 2 context windows; labels by sorted window id; full data):
| Window | Tasks | d0(P') | d0(L) | d1 | Δ_L (up / down / tied; p) | Δ_P' (up / down / tied; p) |
|---|---|---|---|---|---|---|
| window 1 | 22 | 21.6 | 21.6 | 28.4 | +6.8 (5 / 3 / 14; 0.383) | +6.8 (9 / 5 / 8; 0.538) |
| window 2 | 18 | 15.3 | 37.5 | 41.7 | +4.2 (4 / 2 / 12; 0.625) | +26.4 (10 / 1 / 7; 0.0059) |

[Syn] Δ_L has the same sign and a similar size in both windows. The prompt effect L − P' differs strongly between windows (0.0 vs. +22.2 points), and so does Δ_P'. With 2 windows, window-level differences cannot be separated from chance or from task-type differences [OQ].

## Process (exploratory) [Src]
| Measure | d0(P') | d0(L) | d1 |
|---|---|---|---|
| Runs / not `ok` | 160 / 0 | 160 / 0 | 160 / 11 (timeouts) |
| Turns per run (mean); ran out of turns | 4.0; 12 | 5.85; 6 | 6.02; 8 |
| Characters printed per turn (mean) | 1,218.6 | 2,423.4 | 1,327.7 |
| Seconds per run: mean / max | 63.5 / 958.5 | 82.0 / 370.9 | 279.6 / 5,016.8 |
| Sub-calls attempted / completed / failed / blocked | 0 | 58,211 blocked | 74,371 / 74,044 / 327 / 0 |
| Event-loop tracebacks removed / kept | 0 / 0 | 0 / 0 | 0 / 0 |

- **Sub-calls at depth 1 [Src]:** 116 of 160 runs had a completed sub-call, 8 a failed one; median 8 sub-calls per run, max 9,567; 1 task never sub-called; 0 root context overflows.
- **Version 12 alone [Src]:** 259.1 s mean, 68.5 s median, 5,016.8 s max per run; 6 runs above 900 s; **1 run above the 4,500 s start guard**, which did not bind because the worker finished 19,492 s before its deadline; 5.48 turns; 2 ran out of turns; sub-calls 32,225 / 31,902 / 323 (attempted / completed / failed), failures in 4 runs.
- **Soft task timeout [Src]:** the library checks the 900 s limit only between iterations (`LOG.md:150`), so a run can last far longer; the longest depth-1 run took 5,016.8 s.

**Binding counts** (cuts that remove more than 10 characters of raw stdout in ≥ 1 turn; tasks (runs)) [Src]:
| Cut (characters) | d0(P') | d0(L) | d1 |
|---|---|---|---|
| 2,000 | 10 (10) | 26 (47) | 31 (55) |
| 5,000 | 4 (4) | 12 (14) | 13 (15) |
| 8,192 | 4 (4) | 12 (13) | 9 (9) |
| 20,000 | 3 (3) | 4 (4) | 1 (1) |

## Error records and cause analysis
| Error (type, where recorded) | Records | Failed sub-calls | Runs | Cause |
|---|---|---|---|---|
| HTTP 400 context overflow (113,231–115,305 tokens requested against 65,536): `client.completion`, `handler.single`, returned string | 3 per call | 7 | 7 (4 in version 11, 3 in version 12) | single `llm_query` prompts larger than the server window [Src] |
| ValueError "Invalid prompt type: <class 'list'>": `client.acompletion` | 320 | 320 (both calls below) | 1 (t26 seed 2, version 12) | **the root model's own code** [Src] |
| AttributeError "'OpenAIClient' object has no attribute 'last_prompt_tokens'": `handler.batched`; returned string × 160 | 8 | (the first 160 of the 320) | same run | **library bug** (known since 2026-10-27), triggered by the error above [Src] |

Total failed: 7 + 320 = 327. [Src]

**What happened in t26 seed 2 [Src]** (trajectory and run record, read with string literals masked; `third_party/rlm` at `d04208a`):
1. **Turn 4:** the root's code built a nested list of 160 elements, each itself a list of prompt strings (159 lists of 20 and one of 2; 3,182 strings), and passed it to `llm_query_batched` as one argument. The runner's R6 patch split the 160 elements into 8 chunks of 20 without changing them (`kernel/run_rlm.py`, `instrument_subcalls`). For every element, `OpenAIClient.acompletion` raised `ValueError: Invalid prompt type: <class 'list'>` before any request was sent (`rlm/clients/openai.py:120-128`: a prompt must be a string or a list of message dicts), so vLLM received nothing. In each of the 8 chunks all prompts had failed and the sub-client had no successful call yet, so `LMHandler._handle_batched` raised `AttributeError` in `client.get_last_usage()` (`rlm/core/lm_handler.py:104`; `last_prompt_tokens` is set only after a successful call, `rlm/clients/openai.py:160`). The whole chunk then failed with that error, and the REPL received 160 strings carrying the AttributeError text instead of the per-prompt ValueError.
2. **Turn 5:** one single `llm_query` with a string prompt succeeded, which set `last_prompt_tokens` on the sub-client.
3. **Turn 6:** the same nested-list call again: 160 ValueErrors, but `get_last_usage()` now worked, so the REPL received 160 per-prompt strings "Error: llm() call failed - Invalid prompt type: <class 'list'>".
4. **Turn 7:** the root called `llm_query_batched` once per batch with flat lists of strings: 160 calls (159 × 20 + 1 × 2), 3,182 sub-calls, all completed; the run submitted an answer in this turn (status `ok`, 218.7 s).

**Mock reproduction [Src]** (`tools/mock_list_prompts.py`; 0 GPU-h; real `LMHandler` and `OpenAIClient` against `tools/mock_openai.py`, runner wrappers imported unchanged, placeholder prompts): the same call sequence reproduced the recorded counts exactly: 160 ValueErrors, 8 AttributeErrors and 160 AttributeError strings for the first call; a success; 160 ValueErrors and 160 "llm() call failed" strings for the third call. With R6 splitting off, the first call gave 1 AttributeError instead of 8, and the same 160 returned strings.

**Attribution [Syn]:** the failure is triggered by the model's code (a list of lists passed as prompts); the library's `get_last_usage` bug, found on 2026-10-27 with a mock test (`tools/test_subcall_errors.py`; `LOG.md:898`), only changed which error text the root saw in turn 4. R6 batch splitting multiplied the handler-level record from 1 to 8 but did not change what the REPL received. No infrastructure failure lost a well-formed sub-call. Whether the less informative turn-4 message changed the root's later behaviour cannot be determined from one run [Unv].

## Limits
- **One model** (Qwen3-4B-Instruct-2507), **one read budget** (20,000-character cut, 12-turn cap), **one input length** (131,072 tokens). Nothing here transfers to GPT-5, Qwen3-Coder-480B or the papers' settings. [Src]/[Syn]
- **Two context windows:** the 40 tasks are questions over 2 context windows (22 and 18 tasks). The sign-flip test treats tasks as independent; questions over the same window may be correlated, which can make p-values too small [Hyp]. The window-level results differ (above).
- **Low base rates:** fully correct is 18.8 (P'), 28.8 (L) and 34.4 (d1) points; for Δ_L, 26 of 40 tasks are tied, so only 14 tasks carry the test. The MDE of about 13 points assumes 16K depth-0 noise; at 131K it is not verified [Unv].
- **64K sub-model window:** the server accepts 65,536 tokens per request, while the library's metadata message tells the root that each sub-call "can handle roughly ~100k tokens at once". Sub-calls sized to that statement fail (7 overflows here). Depth 1 is therefore slightly handicapped relative to the papers' setting; the size of this handicap is not measured [Unv].
- **Two sessions:** d1 runs of t01–t19 (and t20 seeds 1–2) come from version 11, the rest from version 12, with identical settings. Session and task-order effects cannot be separated from task effects [Hyp].
- **Different tasks from 16K:** no within-task comparison of input length is possible. [Src] [h131k.md](h131k.md)
- **Not a test of Gap 1's read-budget part:** the budget was not varied (one cut, one cap). [Syn]

## Pointers
- LOG.md: "Step A at 131K and fill-in runs pre-registered", "Fill-in runs and Step A-131K = Kaggle version 11", "Step A-131K re-run session prepared", "Second Step A-131K re-run session allowed", "Step A-131K re-run session 1 = Kaggle version 12 … and the Step A-131K analysis", "Step A-131K follow-up: error cause, sensitivity, records".
- Outputs: `outputs/stepA131k/` (version 11), `outputs/stepA131k_rerun/` (version 12: `env.json`, `timings.json`, `data_versions.json`, freezes, logs), `outputs/stepA131k_rerun_kernel.log`, `outputs/stepA131k_analysis.txt`, `outputs/stepA131k_exploratory.txt`. Not in git: `results.jsonl`, trajectories, vLLM logs (dataset text); in the backup archive of 2026-11-01.
- Partial-session record (version 11 only): [stepA131k-partial.md](stepA131k-partial.md). Phase 1 overview: [phase1-summary.md](phase1-summary.md).

## Appendix A: `stepa131k_analysis.py` output, verbatim
Command (from `experiments/rlm-repro/`): `cat outputs/stepA131k/results.jsonl outputs/stepA131k_rerun/results.jsonl > <scratch>/stepA131k_d1.jsonl && .venv/bin/python -I tools/stepa131k_analysis.py --d0 outputs/h131k/results.jsonl,outputs/h131k_fillin/results.jsonl --d1 <scratch>/stepA131k_d1.jsonl --after-rerun`
```
{
 "tasks_preregistered": 40,
 "tasks_complete": 40,
 "tasks_incomplete": [],
 "runs_missing": {
  "d1": 0,
  "d0_L": 0,
  "d0_Pclean": 0
 },
 "after_rerun": true,
 "duplicate_runs_ignored": {
  "d0_L": 0,
  "d0_Pclean": 0,
  "d1": 0
 },
 "fully_correct_points_seed_averaged": {
  "d0(P')": 18.8,
  "d0(L)": 28.8,
  "d1": 34.4
 },
 "d1_fully_correct_per_seed": {
  "1": 18,
  "2": 13,
  "3": 13,
  "4": 11
 },
 "confirmatory_StepA131K_d1_minus_L": {
  "effect_fc_points": 5.6,
  "tasks_up": 9,
  "tasks_down": 5,
  "tasks_tied": 26,
  "p_exact": 0.222168,
  "effect_mean_score_points": 5.7,
  "p_mean_score_monte_carlo": 0.144739,
  "tasks_up_ids": [
   "t01",
   "t04",
   "t06",
   "t09",
   "t19",
   "t24",
   "t31",
   "t35",
   "t36"
  ],
  "tasks_down_ids": [
   "t07",
   "t08",
   "t21",
   "t22",
   "t23"
  ]
 },
 "holm_family_long_input": {
  "H131K": {
   "p": 0.104832,
   "rank": 1,
   "alpha": 0.025,
   "rejected": false
  },
  "StepA131K": {
   "p": 0.222168,
   "rank": 2,
   "alpha": 0.05,
   "rejected": false
  }
 },
 "G3": {
  "tasks_with_completed_subcall_in_>=2_of_4_seeds": 37,
  "threshold": 5,
  "passed": true
 },
 "pre_registered_reading": {
  "detected": false,
  "reading": "not detected (no effect >= the MDE detected), read as recursion effect"
 },
 "mde_note": "MDE caveat: depth-1 noise is unknown (no reliable earlier depth-1 data); if it equals depth-0 noise, the model-based MDE at 40 tasks x 4 seeds is ~13 points (results/power-mde-16k.md). A non-significant result means \"no effect >= the MDE detected\", not \"no effect\".",
 "exploratory": {
  "delta_Pclean = d1 - d0(P')": {
   "effect_fc_points": 15.6,
   "tasks_up": 19,
   "tasks_down": 6,
   "tasks_tied": 15,
   "p_exact": 0.021518,
   "effect_mean_score_points": 15.7,
   "tasks": 40
  },
  "process_d0_Pclean": {
   "runs": 160,
   "status_not_ok": 0,
   "mean_turns": 4.0,
   "timeouts": 0,
   "ran_out_of_turns": 12,
   "mean_chars_printed_per_turn": 1218.6,
   "mean_secs_per_run": 63.5,
   "max_secs_per_run": 958.5,
   "subcalls_attempted": 0,
   "subcalls_completed": 0,
   "subcalls_failed": 0,
   "subcalls_blocked": 0,
   "runs_with_completed_subcall": 0,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "process_d0_L": {
   "runs": 160,
   "status_not_ok": 0,
   "mean_turns": 5.85,
   "timeouts": 0,
   "ran_out_of_turns": 6,
   "mean_chars_printed_per_turn": 2423.4,
   "mean_secs_per_run": 82.0,
   "max_secs_per_run": 370.9,
   "subcalls_attempted": 58211,
   "subcalls_completed": 0,
   "subcalls_failed": 0,
   "subcalls_blocked": 58211,
   "runs_with_completed_subcall": 0,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "process_d1": {
   "runs": 160,
   "status_not_ok": 11,
   "mean_turns": 6.02,
   "timeouts": 11,
   "ran_out_of_turns": 8,
   "mean_chars_printed_per_turn": 1327.7,
   "mean_secs_per_run": 279.6,
   "max_secs_per_run": 5016.8,
   "subcalls_attempted": 74371,
   "subcalls_completed": 74044,
   "subcalls_failed": 327,
   "subcalls_blocked": 0,
   "runs_with_completed_subcall": 116,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "subcalls_d1": {
   "attempted": 74371,
   "completed": 74044,
   "failed": 327,
   "runs_with_completed": 116,
   "runs_with_failed": 8,
   "attempted_per_run": {
    "median": 8,
    "max": 9567
   },
   "tasks_never_subcalling": 1,
   "context_overflow_runs": 0,
   "error_records": [
    {
     "where": "client.acompletion",
     "exc_type": "ValueError",
     "text": "Invalid prompt type: <class 'list'>",
     "count": 320
    },
    {
     "where": "client.completion",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113231 tokens (112207 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "client.completion",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113257 tokens (112233 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "client.completion",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113403 tokens (112379 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "client.completion",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115255 tokens (114231 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "client.completion",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115269 tokens (114245 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "client.completion",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115278 tokens (114254 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "client.completion",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115305 tokens (114281 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "handler.batched",
     "exc_type": "AttributeError",
     "text": "'OpenAIClient' object has no attribute 'last_prompt_tokens'",
     "count": 8
    },
    {
     "where": "handler.single",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113231 tokens (112207 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "handler.single",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113257 tokens (112233 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "handler.single",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113403 tokens (112379 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "handler.single",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115255 tokens (114231 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "handler.single",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115269 tokens (114245 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "handler.single",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115278 tokens (114254 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "handler.single",
     "exc_type": "BadRequestError",
     "text": "Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115305 tokens (114281 in the messages, 1024 in the completion). Please red",
     "count": 1
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: 'OpenAIClient' object has no attribute 'last_prompt_tokens'",
     "count": 160
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113231 tokens (112207 in the messages, 1024 in the completion). Ple",
     "count": 1
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113257 tokens (112233 in the messages, 1024 in the completion). Ple",
     "count": 1
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 113403 tokens (112379 in the messages, 1024 in the completion). Ple",
     "count": 1
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115255 tokens (114231 in the messages, 1024 in the completion). Ple",
     "count": 1
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115269 tokens (114245 in the messages, 1024 in the completion). Ple",
     "count": 1
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115278 tokens (114254 in the messages, 1024 in the completion). Ple",
     "count": 1
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: Error code: 400 - {'object': 'error', 'message': \"This model's maximum context length is 65536 tokens. However, you requested 115305 tokens (114281 in the messages, 1024 in the completion). Ple",
     "count": 1
    },
    {
     "where": "returned",
     "exc_type": "",
     "text": "Error: llm() call failed - Invalid prompt type: <class 'list'>",
     "count": 160
    }
   ]
  },
  "binding_removes_over_10_chars": {
   "d0_Pclean": {
    "2000": {
     "tasks": 10,
     "runs": 10
    },
    "5000": {
     "tasks": 4,
     "runs": 4
    },
    "8192": {
     "tasks": 4,
     "runs": 4
    },
    "20000": {
     "tasks": 3,
     "runs": 3
    }
   },
   "d0_L": {
    "2000": {
     "tasks": 26,
     "runs": 47
    },
    "5000": {
     "tasks": 12,
     "runs": 14
    },
    "8192": {
     "tasks": 12,
     "runs": 13
    },
    "20000": {
     "tasks": 4,
     "runs": 4
    }
   },
   "d1": {
    "2000": {
     "tasks": 31,
     "runs": 55
    },
    "5000": {
     "tasks": 13,
     "runs": 15
    },
    "8192": {
     "tasks": 9,
     "runs": 9
    },
    "20000": {
     "tasks": 1,
     "runs": 1
    }
   }
  }
 }
}

Confirmatory test Step A-131K (d1 - d0(L), 40 tasks x 4 seeds): effect +5.6 points, exact p = 0.2222, Holm rank 2 alpha 0.0500 -> NOT DETECTED; G3: 37 tasks -> recursion effect
```

## Appendix B: `stepa131k_exploratory.py` output, verbatim
Command (from `experiments/rlm-repro/`): `.venv/bin/python -I tools/stepa131k_exploratory.py --d0 outputs/h131k/results.jsonl,outputs/h131k_fillin/results.jsonl --d1 outputs/stepA131k/results.jsonl,outputs/stepA131k_rerun/results.jsonl`
```
{
 "note": "EXPLORATORY; the confirmatory results stay as reported by tools/stepa131k_analysis.py",
 "tasks_complete_all_three_arms": 40,
 "a_sensitivity_new_error_runs_missing": {
  "excluded_runs": [
   "t26 seed 2"
  ],
  "delta_L": {
   "tasks": 40,
   "effect_points": 5.6,
   "up": 9,
   "down": 5,
   "tied": 26,
   "p_exact": 0.2222
  },
  "delta_Pclean": {
   "tasks": 40,
   "effect_points": 15.6,
   "up": 19,
   "down": 6,
   "tied": 15,
   "p_exact": 0.0215
  },
  "a2_seed_matched": {
   "delta_L": {
    "tasks": 40,
    "effect_points": 5.6,
    "up": 9,
    "down": 5,
    "tied": 26,
    "p_exact": 0.2222
   },
   "delta_Pclean": {
    "tasks": 40,
    "effect_points": 15.6,
    "up": 19,
    "down": 6,
    "tied": 15,
    "p_exact": 0.0215
   }
  }
 },
 "b_by_context_window": {
  "window 1": {
   "tasks": 22,
   "fully_correct_points": {
    "d0(P')": 21.6,
    "d0(L)": 21.6,
    "d1": 28.4
   },
   "delta_L": {
    "tasks": 22,
    "effect_points": 6.8,
    "up": 5,
    "down": 3,
    "tied": 14,
    "p_exact": 0.3828
   },
   "delta_Pclean": {
    "tasks": 22,
    "effect_points": 6.8,
    "up": 9,
    "down": 5,
    "tied": 8,
    "p_exact": 0.5383
   }
  },
  "window 2": {
   "tasks": 18,
   "fully_correct_points": {
    "d0(P')": 15.3,
    "d0(L)": 37.5,
    "d1": 41.7
   },
   "delta_L": {
    "tasks": 18,
    "effect_points": 4.2,
    "up": 4,
    "down": 2,
    "tied": 12,
    "p_exact": 0.625
   },
   "delta_Pclean": {
    "tasks": 18,
    "effect_points": 26.4,
    "up": 10,
    "down": 1,
    "tied": 7,
    "p_exact": 0.0059
   }
  }
 }
}
```
