# v1: feasibility run, Qwen3-8B (2026-10-19)

**Reliability: reliable as a run, but N = 5 OOLONG tasks: no depth comparison is meaningful.** Depth 1 used only single `llm_query` calls, so it is not affected by the batching bug. [Src] `HANDOFF.md` §1; `LOG.md:500`

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers or model responses appear in this file.

## Purpose
Check that the official RLM library runs unmodified on free Kaggle GPUs with a small open model, at depth 0 and depth 1, before spending more quota. [Src] `HANDOFF.md` (Scope)

## Setup
| Item | Value | Source |
|---|---|---|
| Model | `Qwen/Qwen3-8B` @ `b968826d9c46dd6066d109eabc6255188de91218` (revision inferred from the HF commit history), fp16, non-thinking (`enable_thinking: false`) | `HANDOFF.md` §4; `LOG.md:18` |
| Sampling | temperature 0.7, top_p 0.8, top_k 20; no per-request seed | `LOG.md:18` |
| Hardware | Kaggle, 2 × Tesla T4, tensor parallel 2, `--max-model-len 32768` | `LOG.md:18, 58` |
| Server | vLLM 0.8.5.post1, V0 engine (compute capability < 8.0), XFormers attention, weights 7.64 GiB/GPU, KV cache 2.96 GiB/GPU | `LOG.md:60` |
| Library | rlms @ `d04208afbad29ca675ab13478c40ee8bebc84bfe` (PyPI 0.1.3), unmodified; client openai 3.35.1 | `LOG.md:8-14`; `outputs/v1/env.json` |
| Dataset | `oolongbench/oolong-synth` @ `f0d59eaf0febf130664cfceb710436c8e3216b2b`, shard `data/validation-00003-of-00009.parquet` (LFS sha256 `ad294595…`) | `HANDOFF.md` §4 |
| Depth 1 | library `max_depth=1`, default prompt (`RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM`), sub-calls to the same model | `LOG.md:19` |
| Depth 0 | paper App. C (2) prompt adapted to the `answer` dict, `orchestrator=False`, `llm_query` / `llm_query_batched` replaced at runtime by a stub that records the attempt | `LOG.md:20` |
| Limits | `max_iterations=12`; `max_timeout` 900 s per task; root `max_tokens` 2048, sub-call 1024; client timeout 600 s; stdout cut 20,000 characters (library default, unpatched) | `LOG.md:21-22` |
| Scorer | copy of the repository's `_synth_score` (exact match; 0.75^\|error\| for numeric) | `LOG.md:23` |
| Runner | `outputs/v1/run_rlm_v1.py` (copy of the v1 runner) | `HANDOFF.md` §6 |

## Tasks and seeds
- (a) README quickstart needle task (`examples/quickstart.py`, seed 0, 6,050,175 characters of generated text).
- (b) 5 OOLONG-synth validation `trec_coarse` tasks at `context_len=16384`, stratified by answer type with seed 42: 14000046 (COMPARISON), 14000025 (COMPARISON), 14000016 (NUMERIC), 14000061 (LABEL), 14000059 (USER).
- Order: per task, depth 0 then depth 1. No per-request seeds. [Src] `LOG.md:23-24`

## Time and GPU
Push 2026-10-19 11:25:33 +07; session 848.6 s = 14.1 min; **0.24 GPU-h** (quota 0.00 → 0.24 h). Estimate before the run: 1.5–2 h typical (0.7–4 h range). Install 62.4 s, model download 70.5 s, vLLM start 160.0 s; needle 97.4 + 63.7 s; OOLONG depth 0 180.2 s, depth 1 206.1 s. [Src] `LOG.md:48, 53, 63-74`

## Results
Aggregates: [tables/configurations_v1_v4.csv](tables/configurations_v1_v4.csv) (rows `v1`). [Src] `LOG.md:78-94`

| Task set | Depth | Runs | Fully correct | Mean score ×100 | Ran out of turns | Runs with sub-calls (logged calls) |
|---|---|---|---|---|---|---|
| OOLONG @16K | 0 | 5 | 2 | 40.0 | 0 | 0 (0) |
| OOLONG @16K | 1 | 5 | 2 | 40.0 | 2 | 2 (6) |
| Needle | 0 | 1 | 0 | 0 | – (BadRequestError: context 33,563 + 2,048 > 32,768 tokens) | 0 |
| Needle | 1 | 1 | 0 | 0 | 1 | 1 (9) |

Per OOLONG run (scores only) [Src] `LOG.md:79-92`:

| Task (type) | Depth 0: score, turns, secs | Depth 1: score, turns, secs |
|---|---|---|
| 14000046 (COMPARISON) | 0, 3, 12.5 | 0, 12+1 (default answer), 72.4 |
| 14000025 (COMPARISON) | 0, 8, 64.1 | 0, 12, 49.6 |
| 14000016 (NUMERIC) | ~0, 4, 10.0 | ~0, 3, 7.0 |
| 14000061 (LABEL) | 1 (a guess, see below), 9, 78.6 | 1, 6, 26.5 |
| 14000059 (USER) | 1, 4, 15.0 | 1 (via default-answer text), 12+1, 50.6 |

## Observed behaviours and failure modes [Src] `LOG.md:96-107, 124, 432-442`
- The 20,000-character stdout limit was never hit (maximum block output 10,104 characters).
- Depth 0 never tried `llm_query` (0 blocked calls).
- Depth-1 sub-calls: 15 successful calls in 3 runs; 14 of 15 prompts carried no context slice and the sub-model asked for the text. The one useful sub-call (14000061) classified a single question.
- The OOLONG trec_coarse contexts contain no labels; with the corrected definitions, 4 runs searched for a "Label:" string (14000025 both depths, 14000061 depth 0, 14000016 depth 1) and 2 runs for "Answer:" (14000046 both depths).
- 14000061 depth 0 submitted a label with no evidence after finding no labels and was scored correct by guess.
- Needle depth 0 printed 10K-character slices in 6 consecutive turns until the root history overflowed 32K tokens; needle depth 1 matched the instruction line instead of the secret.
- Default-answer endings: 3 of 6 depth-1 runs, 0 of 6 depth-0 runs; in two of them the returned answer is an unexecuted code block.
- Library accounting: with `sub_sampling_args`, usage is merged by model name, so root tokens are dropped whenever sub-calls occur; per-run token totals at depth 1 come from trajectories.

## What it shows and does not show
- **Shows [Src]:** the unmodified library runs on Kaggle T4 ×2 with vLLM 0.8.5.post1 for Qwen3-8B, much faster than estimated (14 min vs. 1.5–2 h). `HANDOFF.md` §2; `LOG.md:48`
- **Shows [Src]:** the instrumentation works (blocked sub-call attempts, truncation hits, default-answer endings are recorded).
- **Does not show:** any depth effect (2 of 5 at both depths; N = 5). [Syn]
- **Does not show:** anything about inputs past the window or the papers' settings (16K only, 12-turn cap). [Syn]

## Pointers
- LOG.md: "Phase 2 decisions" (line 17), "Run 1 environment" (57), "Actual stage times" (63), "Run 1 results" (78), "Trajectory notes" (96).
- Outputs (paths relative to `experiments/rlm-repro/`): `outputs/v1/` (`env.json`, `timings.json`, `vllm_qwen3-8b.log`, `worker.log`, `run_rlm_v1.py`); kernel log `outputs/v1_kernel.log`. Not in git: `outputs/v1/trajectories/`, `results.jsonl`, `metrics.csv`, `digest.md` (dataset text; see [docs/data-and-privacy.md](../docs/data-and-privacy.md)).
