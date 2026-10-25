# v3: Qwen3-4B-Instruct-2507, same 20 tasks (2026-10-19/20)

**Reliability: depth 0 reliable. Depth 1 UNRELIABLE** (batching bug: 561 of 1,612 attempted sub-calls, 35%, failed silently in three runs). The depth-1 score and any depth-1 − depth-0 difference are unknown, not bounded, and are **not evidence for or against recursion**. [Src] `HANDOFF.md` §1; `LOG.md:475, 504-505`

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers or model responses appear in this file.

## Purpose
Run a second, faster model on the same 20 tasks and settings as v2. [Src] `LOG.md:186-191`

## Setup
Identical to v2 except as listed. [Src] `LOG.md:188-191`
| Item | Value | Source |
|---|---|---|
| Model | `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554` (inferred from the HF history; local cache `refs/main` agrees), bf16 weights cast to fp16; **no fallback** | `HANDOFF.md` §4; `LOG.md:189` |
| Hardware / server / library | T4 ×2, TP=2, `--max-model-len 32768`; vLLM 0.8.5.post1 (V0); rlms @ d04208a unmodified | `LOG.md:190` |
| Dataset | oolong-synth @ `81d2f8d9349f6ff329d695f9be494051e9f05cb9` (README-only change adding `license: mit`; shard byte-identical) | `HANDOFF.md` §4 |
| Settings | as v2: 12 iterations, 2048/1024 tokens, 900 s, temperature 0.7 / top_p 0.8 / top_k 20 (the model's own defaults), `enable_thinking=false` (no effect expected on this model [Hyp]), 2 h cap | `LOG.md:190` |
| Runner | sha256 prefix `f19dcd9dd23f4b11`; copy in `outputs/v3/run_rlm_v3.py` | `LOG.md:189`; `HANDOFF.md` §6 |
| Token counts | the 4B model's own `tokenizer.json` | `LOG.md:191` |

## Tasks and seeds
The same 20 task ids and order as v2. No per-request seeds. [Src] `LOG.md:190`

## Time and GPU
Push 2026-10-19 22:55:30 +07; queued about 3.5 h (not charged); ran 19:29–20:24 UTC; 40/40 runs, 39 `ok`, 1 `TimeoutExceededError` (depth 1). Session 3,336 s = 55.6 min, **0.92 GPU-h** (quota 1.45 → 2.37 h); estimate 45 min typical. Runs: depth 0 899 s (45.0 s/run), depth 1 2,210 s. Generation median 39.2 tok/s (8B in v2: 23.7). Longest run 14000049 depth 1, 1,010 s. [Src] `LOG.md:200-216`

## Results
Aggregates: [tables/configurations_v1_v4.csv](tables/configurations_v1_v4.csv) (rows `v3`). [Src] `LOG.md:218-238`

| Metric | Depth 0 | Depth 1 (**unreliable**) |
|---|---|---|
| Tasks | 20 | 20 |
| Mean score ×100 | 25.0 | 29.5 |
| Fully correct | 5/20 | 5/20 |
| COMPARISON (11) mean / fully correct | 27.3 / 3 | 27.3 / 3 |
| NUMERIC (7) mean (partial credit) | 0.1 | 12.8 |
| Ran out of turns / timeouts | 1 / 0 | 1 / 1 |
| Runs with sub-calls | 0 | 9 |
| Sub-calls attempted / logged | 0 / 0 | 1,612 / 1,051 |
| Logged prompts containing input text | – | 1,028 |
| Runs searching "Label:" / "Label:" or "Answer:" | 3 / 3 | 1 / 2 |
| 20,000-character limit hits / context overflows | 0 / 0 | 0 / 0 |
| Tokens root in / out | 176,385 / 31,987 | 360,897 / 42,065 |
| Tokens sub in / out (logged calls; lower bounds) | 0 / 0 | 90,546 / 52,145 |

Withdrawn [Src] `LOG.md:504-511`: the paired comparison (8 better / 5 worse / 7 ties), the difference +4.5, "decomposition works mechanically", and "answers stay wrong because a 4B sub-model classifies noisily".

### Sub-call loss per affected run [Src] `LOG.md:487-493, 504`
| Run (depth 1) | Attempted | Logged | Lost | Pattern |
|---|---|---|---|---|
| 14000057 | 388 | 200 | 188 (48%) | 20 batched calls in one block |
| 14000020 | 428 | 238 | 190 (44%) | batches in turns 3, 4, 5 (0 / 1 / 189 lost) |
| 14000049 | 776 | 593 | 183 (24%) | batched turn lost 183 of 388; the next turn re-ran all 388 as single calls (0 lost) and the run timed out |
| Total | 1,612 | 1,051 | 561 (35%) | |

## Observed behaviours and failure modes
- The 4B root usually wrote **instructed** classification sub-calls containing the question text, unlike Qwen3-8B in v2 (sampled 8 of 9 sub-calling runs); other forms: per-category yes/no prompts, whole-context prompts. [Src] `LOG.md:244` (describes logged prompts only; failed prompts were not logged, `LOG.md:509`)
- 14000029 depth 1: a sub-call asked to extract lines without passing the context, and the sub-model invented lines; the run still scored 1. [Src] `LOG.md:245`
- 14000049 depth 1: 593 verbose replies to instructed prompts; the timeout is partly a downstream effect of the lost batch. [Src] `LOG.md:246, 512`
- NUMERIC improved only as partial credit (one answer off by one, score 0.75); no NUMERIC task was fully correct at either depth or model. [Src] `LOG.md:247`
- Sub-call use: 9 of 20 depth-1 runs (Qwen3-8B in v2: 2 of 20). Single run per model, so the difference is not attributed to the model [Hyp]; "Label:" counts vary by 0–3 runs on one configuration (`LOG.md:335`).

## What it shows and does not show
- **Shows [Src]:** a reliable depth-0 baseline for Qwen3-4B on the same tasks (5/20, mean 25.0, equal to Qwen3-8B), faster generation, and a root that uses sub-calls far more often.
- **Shows [Src]:** the batching bug at scale; this run is the basis of replay R1.
- **Does not show:** any recursion effect, the quality of sub-call classification (half of the items in batched runs were error strings), or anything about the read budget (limit never hit). [Src] `LOG.md:510`; [Syn]

## Pointers
- LOG.md: "Run v3" (line 186), "v3 results vs. v2" (218), "v3 trajectory notes" (242), "Why 561 v3 sub-calls were not logged" (469), "The 561 unlogged v3 sub-calls, per run" (487), "Re-evaluation of depth-1 results" (499).
- Outputs (relative to `experiments/rlm-repro/`): `outputs/v3/` (`env.json`, `timings.json`, `vllm_qwen3-4b-instruct-2507.log`, `worker.log`, `run_rlm_v3.py`), `outputs/v3_kernel.log`. Not in git: `outputs/v3/trajectories/`, `results.jsonl`, `metrics.csv` (dataset text).
