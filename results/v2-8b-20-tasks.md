# v2: Qwen3-8B, 20 OOLONG tasks (2026-10-19)

**Reliability: depth 0 reliable. Depth 1 UNRELIABLE** (batching bug in the library and a fixed 300 s sub-call timeout): the depth-1 score and any depth-1 − depth-0 difference are unknown, not bounded, and are **not evidence for or against recursion**. [Src] `HANDOFF.md` §1; `LOG.md:499-517`

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers or model responses appear in this file.

## Purpose
Repeat v1 on 20 OOLONG tasks to allow a paired depth-0 vs. depth-1 comparison. [Src] `LOG.md:109-115`

## Setup
Identical to v1 except as listed. [Src] `LOG.md:111-115`
| Item | Value | Source |
|---|---|---|
| Model | `Qwen/Qwen3-8B` @ `b968826d…` (inferred), fp16, non-thinking, TP=2 on T4 ×2, `--max-model-len 32768` | `HANDOFF.md` §4; `LOG.md:111` |
| Server / library | vLLM 0.8.5.post1 (V0); rlms @ d04208a unmodified | `LOG.md:111` |
| Dataset | oolong-synth @ `f0d59eaf…`, shard validation-00003 (same LFS sha256 as later revisions) | `HANDOFF.md` §4 |
| Settings | `max_iterations=12`; root/sub `max_tokens` 2048/1024; 900 s per task; temperature 0.7 / top_p 0.8 / top_k 20; 20,000-character stdout cut | `LOG.md:111` |
| Kaggle cap | `--timeout 7200`; `KAGGLE_BUDGET_S = 7200` (runs that cannot finish are written as `skipped_budget`) | `LOG.md:113` |
| Runner | sha256 prefix `4800f23aa1583daf`; records the prompt text of blocked depth-0 sub-calls; copy in `outputs/v2/run_rlm_v2.py` | `LOG.md:114, 189` |

## Tasks and seeds
20 OOLONG-synth validation trec_coarse tasks at 16,384 tokens: v1's 5 plus 15 drawn with `random.Random(42).sample` from the other 45: 14000055, 14000020, 14000013, 14000031, 14000029, 14000028, 14000021, 14000019, 14000049, 14000018, 14000041, 14000014, 14000057, 14000050, 14000052. Mix: 11 COMPARISON (3-way), 7 NUMERIC, 1 LABEL, 1 USER. Needle task dropped. No per-request seeds. [Src] `LOG.md:112`

## Time and GPU
Push 2026-10-19 12:11:43 +07; 40/40 runs, none skipped; 38 `ok`, 2 `TimeoutExceededError` (depth 1). Session 4,341 s = 72.4 min, **1.21 GPU-h** (quota 0.24 → 1.45 h); estimate 35 min typical / 120 min high. Runs: depth 0 1,234 s, depth 1 2,786 s. Two depth-1 runs took 904 s (14000055) and 1,478 s (14000021), 59% of worker time; 14000021 exceeded the 900 s cap because `max_timeout` is checked only between iterations (one iteration ran 1,143 s). Generation median 23.7 tok/s. [Src] `LOG.md:131-150`

## Results
Aggregates: [tables/configurations_v1_v4.csv](tables/configurations_v1_v4.csv) (rows `v2`). [Src] `LOG.md:152-174`

| Metric | Depth 0 | Depth 1 (**unreliable**) |
|---|---|---|
| Tasks | 20 | 20 |
| Mean score ×100 | 25.0 | 30.0 |
| Fully correct | 5/20 | 6/20 |
| COMPARISON (11) mean / fully correct | 27.3 / 3 | 36.4 / 4 |
| NUMERIC (7) mean / fully correct | 0.0 / 0 | 0.0 / 0 |
| Ran out of turns / timeouts | 2 / 0 | 1 / 2 |
| Runs with sub-calls | 0 | 2 |
| Sub-calls attempted / logged | 0 / 0 | 777 / 329 |
| Runs searching "Label:" / "Label:" or "Answer:" | 5 / 7 | 4 / 6 |
| Runs hitting the 20,000-character limit / context overflows | 0 / 0 | 0 / 0 |
| Tokens root in / out | 395,399 / 24,109 | 326,252 / 26,170 |
| Tokens sub in / out (logged calls only) | 0 / 0 | 4,454 / 76,761 |

The paired comparison (depth 1 better on 5 tasks, worse on 6, ties 9) and the difference +5.0 are **withdrawn**: they depend on the unreliable depth-1 value. [Src] `LOG.md:506, 508`

## Observed behaviours and failure modes
- **14000021 depth 1 [Src] `LOG.md:180, 496, 506, 513`:** the root extracted all 388 questions and sent them in one `llm_query_batched` call. The client hit the library's fixed 300 s socket timeout although vLLM completed the requests; a later turn (turn 6) re-ran them as 39 batches of 10 (1,143 s), and 60 of those calls were lost (consistent with the batching bug, not shown). The prompts were the bare question text with no classification instruction, so the sub-model answered the questions. 448 of 776 attempted sub-calls in this run were lost (58%).
- The other 18 depth-1 runs made no sub-calls; depth 0 never attempted `llm_query`. [Src] `LOG.md:182-183`
- NUMERIC tasks scored 0 at both depths; of the 14 NUMERIC runs, 7 used a literal `.count("…")` over the context, 4 keyword heuristics, 3 (depth 1) searched for a nonexistent `label:` string; none classified each question with a correctly instructed sub-call. [Src] `LOG.md:184`
- On v1's 5 tasks: depth 0 2/5 in both v1 and v2; depth 1 2/5 in v1 and 3/5 in v2 (only 14000025 changed); attributed to sampling at temperature 0.7 [Hyp]. [Src] `LOG.md:176`

## What it shows and does not show
- **Shows [Src]:** a reliable depth-0 baseline for Qwen3-8B on these 20 tasks (5/20 fully correct, mean 25.0); the root rarely uses sub-calls (2 of 20 depth-1 runs; single run, attribution to the model is [Hyp]); small-model failure modes (nonexistent-string searches, uninstructed sub-calls).
- **Shows [Src]:** the first observed instance of the 300 s client timeout and of silent sub-call loss.
- **Does not show:** any recursion effect; whether "4B scores like 8B" holds at depth 1 (withdrawn for depth 1; stands for depth 0: 25.0 vs. 25.0). [Src] `LOG.md:507`
- **Does not show:** anything about the read budget (the 20,000-character limit was never hit) or about inputs past the window. [Syn]

## Pointers
- LOG.md: "Run v2" (line 109), "Metric definitions" (117), "v2 results" (152), "v2 trajectory notes" (178), "Re-evaluation of depth-1 results" (499).
- Outputs (relative to `experiments/rlm-repro/`): `outputs/v2/` (`env.json`, `timings.json`, `vllm_qwen3-8b.log`, `worker.log`, `run_rlm_v2.py`), `outputs/v2_kernel.log`. Not in git: `outputs/v2/trajectories/`, `results.jsonl`, `metrics.csv` (dataset text).
