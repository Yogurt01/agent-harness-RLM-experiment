# Step A at 131,072 tokens (Step A-131K): partial session, no scores (Kaggle version 11, 2026-10-28)

> **Update (2026-11-01):** the 82 missing runs were re-run in one session (Kaggle version 12, 82/82 executed), and the single pre-registered analysis ran on complete data: **not detected** (Δ_L +5.6 points, exact p = 0.222; G3 passed). Results: [stepA131k.md](stepA131k.md). This file stays the record of version 11 alone.

**Status: INCOMPLETE; no Step A-131K analysis was run.** Of the 160 pre-registered depth-1 runs, 78 executed and 82 were skipped when the phase deadline was reached. By the pre-registered data rule, the 82 missing runs are re-run in the next session before any Step A-131K analysis; the analysis runs once, after that single re-run ([docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Step A at 131K"). This file holds no Step A-131K scores. Phase 1 of the same session (the 33 H-131K fill-in runs) was complete; its use, the 40-task H-131K sensitivity analysis (exploratory), is reported in [h131k.md](h131k.md). [Src] `LOG.md`, "Fill-in runs and Step A-131K = Kaggle version 11"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. The runs below have all depth-1 patches on.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output (at 16K).
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, model responses or prompts from the dataset appear here; tasks are anonymous indices t01–t40 over the 40 pre-registered tasks (`experiments/rlm-repro/tools/oolong_pick_h131k.json`), by sorted task id.

## Design and session
- **Pre-registered** in commit `29f9f29` (2026-10-28, before the push), approved by the project lead (mentor review pending): Step A-131K = Δ_L = d1 − d0(L) at 131,072 tokens, depth 1, library prompt, all patches (R5 `Connection: close`, R6 batch split, R8 seeds and counts, R4 filter) and sub-call error recording, the 40 H-131K tasks × seeds 1–4, `--max-model-len 65536`; exact two-sided paired sign-flip test on seed-averaged fully correct; Holm over the "long input" family {H-131K p = 0.105 fixed, Step A-131K}: detected only if p < 0.025; G3 applies. Analysis script `experiments/rlm-repro/tools/stepa131k_analysis.py` (sha256 prefix `3afe7dca32283c19`), **not executed**. [Src]
- **Session [Src]:** kernel `bnnguynhu/rlm-feasibility` version 11, runner sha256 prefix `efe35d197d12da7f`, pushed 2026-10-28 12:38:53 +07 with `--timeout 26100` (7.25 h cap); session 25,135.8 s; setup 219.4 s (environment, install, model download, vLLM start, sanity call); phase 1 (fill-in) 1,430.8 s; phase 2 (Step A-131K) 23,481.4 s, ending 668 s before its deadline; no phase or model error. **6.99 GPU-h** (`kaggle quota` 18.62 → 25.61 h; estimate 4.9–6.4). Shard `validation-00007-of-00009.parquet`, revision `81d2f8d9…`, sha256 matched.

## Completeness
| Tasks | Depth-1 runs executed | Status |
|---|---|---|
| t01–t19 | 4 of 4 seeds each (76 runs) | complete |
| t20 | seeds 1–2 (2 runs) | incomplete: seeds 3–4 missing |
| t21–t40 | none | incomplete: seeds 1–4 missing (80 runs) |
| **Total** | **78 executed (73 `ok`, 5 `TimeoutExceededError`), 82 `skipped_budget`** | 19 of 40 tasks complete |

Runs execute in task order; no run executed after the first skip. The depth-0 control is complete: all 40 tasks have arm L (and P') × seeds 1–4 after the fill-in runs. [Src]

## Process measures (78 executed runs; no scores)
From `experiments/rlm-repro/tools/pilot_d1_131k_report.py` (unchanged; reads no scores; output in the appendix) and per-run time and sub-call fields of `results.jsonl`. [Src]
| Measure | Value |
|---|---|
| Seconds per run: mean / median / 90th percentile / max | 301.0 / 160.0 / 594.3 / 3,879.0 |
| Runs above 900 s / above 1,020 s | 5 (all timeouts: 925.1, 931.8, 1,840.9, 1,847.8, 3,879.0 s) / 3 |
| Turns per run (mean); ran out of turns | 6.59; 6 |
| Sub-calls attempted / completed / failed | 42,146 / 42,142 / 4 (4 runs with a failure) |
| Runs with ≥ 1 sub-call; sub-calls per run (median / max) | 59 of 78; 9 / 6,384 |
| Root context overflows | 0 |
| Event-loop tracebacks (removed / kept) | 0 / 0 |

**The 4 sub-call failures are context overflows [Src]:** each is an HTTP 400 from vLLM stating that the model's maximum context length is 65,536 tokens while the request asked for about 115,300 tokens (114,231–114,281 in the messages plus 1,024 for the completion). Each failure is recorded three times (client exception, handler exception, string returned to the REPL), so the report's 12 "subcall_errors" are 4 failed calls. No other error type occurred.

## Cost underestimate
- **Planned [Src]:** 160 depth-1 runs × 93 s (mean of the 10-run depth-1 pilot at 131K, seed 96) = 14,880 s, × 1.3 = 19,344 s for phase 2.
- **Measured [Src]:** 301.0 s mean per executed run, **3.2 × the pilot mean**; 78 runs used 23,481 s. In the pilot, 4 of 10 runs made sub-calls (193 in total, 19.3 per run); here 59 of 78 runs did (42,146, 540 per run). [Syn] The pilot's 10 tasks under-represented the sub-call use of the 40 H-131K tasks, and the × 1.3 factor did not cover the difference.
- **Soft task timeout (known issue) [Src]:** the library checks `max_timeout` only between iterations, so one long iteration can run far past the 900 s cap ([docs/open-issues.md](../docs/open-issues.md) §7, "Timeout overrun"; `LOG.md:150`, where a v2 iteration ran 1,143 s). Here the 5 timed-out runs ended 25–2,979 s after 900 s. The worker's start guard (no run starts within 900 + 120 s of the deadline) assumes runs stop near 900 s; this session still ended within its phase deadline.

## Limits
- **No scores and no test:** nothing here bears on whether depth 1 helps at 131K. The 19 complete tasks are not a random subset (the first 19 by sorted id) and are not analysed. [Src]
- **Sub-call capacity below the library's claim [Syn]:** the library's metadata message tells the root that "Each sub-LLM call can handle roughly ~100k tokens at once", while our server accepts 65,536 tokens per request (`--max-model-len 65536`, the most the T4 ×2 memory check allowed). Depth 1 at 131K is therefore slightly handicapped relative to the papers' setting: a sub-call sized to the stated ~100k tokens fails, as the 4 overflows show (about 114,000 tokens each). The effect is small in this partial session (4 of 42,146 sub-calls) but may differ on the remaining tasks [Unv].
- One model (Qwen3-4B-Instruct-2507), one read budget (20,000-character cut, 12-turn cap), one input length. [Src]
- Process numbers cover the first 20 tasks only; the remaining 20 may differ in time and sub-call use [Unv].

## Next step
The single pre-registered re-run of the 82 missing runs (t20 seeds 3–4; t21–t40 seeds 1–4) in the next session, before any Step A-131K analysis. It does not fit this week's remaining quota (4.39 of 30 GPU-h); the push needs the project lead's approval after the quota reset of 2026-10-31. Prepared on 2026-10-28: ids in `experiments/rlm-repro/tools/stepa131k_rerun_runs.json`, settings identical to version 11 except an 11.5 h cap and a 4,500 s start guard; expected about 7.0 GPU-h, pessimistic (every run at the 90th percentile) the full 11.5 GPU-h with about 20 runs still missing ([docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Step A-131K re-run session"; LOG.md, "Step A-131K re-run session prepared"). **Amendment of 2026-10-28** (before any re-run and before any Step A-131K result was computed): the re-run may use up to two consecutive sessions, both before the single analysis. A second session runs only the ids still missing after the first, with identical settings; the total re-run budget is at most 23 GPU-h. Tasks still incomplete after session 2 are excluded and reported. The reason is that version 11's run times, not its scores, give about a 1.3% chance that one 11.5 h session leaves runs missing, under the untested assumption that t21–t40 behave like t01–t20 [Unv] ([docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Amendment of 2026-10-28"; LOG.md, "Second Step A-131K re-run session allowed").

## Pointers
- LOG.md: "Step A at 131K and fill-in runs pre-registered", "Fill-in runs and Step A-131K = Kaggle version 11", "Partial Step A-131K and H-131K sensitivity recorded", "Step A-131K re-run session prepared", "Second Step A-131K re-run session allowed".
- Outputs (relative to `experiments/rlm-repro/`): `outputs/stepA131k/` (`env.json`, `timings.json`, `data_versions.json`, freezes, logs), `outputs/h131k_fillin/`, `outputs/stepA131k_kernel.log`. Not in git: `results.jsonl`, trajectories, vLLM log (dataset text); in the backup archive of 2026-10-28b.

## Appendix: `pilot_d1_131k_report.py` output on the Step A-131K rows, verbatim
Command (from `experiments/rlm-repro/`): `python -I tools/pilot_d1_131k_report.py outputs/stepA131k/results.jsonl`
```
{
 "runs_total": 160,
 "runs_executed": 78,
 "runs_skipped_budget": 82,
 "statuses": {
  "TimeoutExceededError": 5,
  "ok": 73
 },
 "depth1_patches_on": [
  true
 ],
 "secs_per_run": {
  "mean": 301.0,
  "max": 3879.0
 },
 "subcalls": {
  "attempted": 42146,
  "completed": 42142,
  "failed": 4,
  "runs_with_failed": 4,
  "runs_with_completed": 58
 },
 "subcall_error_records": [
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
  }
 ],
 "timeouts": 5,
 "context_overflows": {
  "root_runs": 0,
  "subcall_errors": 12
 },
 "ran_out_of_turns": 6,
 "eventloop_tracebacks": {
  "removed": 0,
  "kept": 0
 }
}
```
