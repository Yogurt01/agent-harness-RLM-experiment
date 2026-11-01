# RLM feasibility run — log

Labels: [obs] observed in this session · [doc] from docs · [paper] arXiv 2512.24601v3 · [assump] estimate.

## Versions
| Item | Value |
|---|---|
| Repo | https://github.com/alexzhang13/rlm @ `d04208afbad29ca675ab13478c40ee8bebc84bfe` (2026-09-24), unmodified, cloned at `rlm-repro/rlm` [obs] |
| rlms | 0.1.3 (pyproject) [obs] |
| Local CPU env | Python 3.12.3, uv 0.12.5, `rlm-repro/.venv` [obs] |
| Kaggle CLI | 2.2.4, user `bnnguynhu`, auth `ACCESS_TOKEN` (token file present, 600) [obs] |
| Quota before run | GPU 0.00/30.00 h, TPU 0.00/20.00 h, resets 2026-10-24T00:00Z [obs, 2026-10-19] |
| Kaggle server env (vLLM) | `vllm==0.8.5.post1`, torch 2.6.0, transformers 4.51.3, openai 1.79.0 (lock resolved with `--exclude-newer 2025-06-01`), Python 3.12 — `kernel/vllm-lock.txt` |
| Kaggle client env (rlms) | rlms @ pinned commit, openai 3.35.1, pyarrow 26.0.0 — `kernel/rlm-lock.txt` |
| Runner | `kernel/run_rlm.py` (sha256 prefix `b08bfa859338dffa`), locks embedded |

## Phase 2 decisions (approved 2026-10-19)
- Model: `Qwen/Qwen3-8B`, fp16, TP=2 on T4×2, `--max-model-len 32768`, non-thinking (`enable_thinking: false`), temp 0.7 / top_p 0.8 / top_k 20. Fallback `Qwen/Qwen3-4B-Instruct-2507` (same session) if load fails or the sanity prompt (17+25) returns garbage.
- Depth 1 = library `max_depth=1` with default prompt (`RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM`).
- Depth 0 = paper App. C(2) prompt adapted to the `answer` dict protocol, `orchestrator=False`, and `LocalREPL._llm_query`/`_llm_query_batched` replaced at runtime **inside the runner** by a stub that returns an error string and records the attempt. No library file edited.
- Both depths: `max_iterations=12`, `max_timeout=900 s`/task, root `max_tokens=2048`, sub `max_tokens=1024`, client timeout 600 s, `environment="local"`.
- 20,000-char REPL truncation (`rlm/utils/parsing.py:26`) NOT patched; per task we log blocks whose formatted output exceeds 20,000 chars (`blocks_over_trunc`, `iters_with_trunc`, `max_block_output_chars`).
- Tasks: (a) README quickstart needle (examples/quickstart.py, seed 0, 6,050,175 chars); (b) OOLONG-synth validation `trec_coarse`, `context_len=16384` (all 50 such rows are in shard `validation-00003`, 773 KB [obs]); 5 tasks stratified by answer type with seed 42: 14000046 (COMPARISON), 14000025 (COMPARISON), 14000016 (NUMERIC), 14000061 (LABEL), 14000059 (USER). Scored with a copy of the repo's `_synth_score` (training/environments/oolong/oolong/env.py:39-73).
- Run order: per task depth 0 then depth 1 (pairs stay complete if the budget runs out). Push cap `--timeout 14400`; max 3 pushes without asking.

### Deviations from the Phase 1 plan
- `kaggle kernels push` uploads only `code_file` [obs: kaggle/api/kaggle_api_extended.py, request.text = script_body], so the depth-0 prompt and scorer live inside `run_rlm.py` instead of separate files.
- vLLM and rlms run in two separate venvs: resolving them together pulled transformers 5.x next to vLLM 0.8.5 [obs], which vLLM 0.8.5 predates.
- vLLM 0.8.5 chosen because Qwen3 needs ≥0.8.5 [doc: Qwen3 model card] and that line still has the V0 engine for compute capability < 8.0 (T4 = 7.5) [assump, see risks]. Request fields used by the library (`max_completion_tokens`, `top_k`, `chat_template_kwargs`) exist in its `ChatCompletionRequest` [obs: vllm v0.8.5.post1 protocol.py:246,271,334].
- Known leak at depth 0: the library's metadata user message always says "Each sub-LLM call can handle roughly ~100k tokens at once." (`rlm/utils/prompts.py:235`); not changeable without editing the library.

## Free CPU checks (2026-10-19) [obs]
- `uv pip install ./rlm pytest pytest-asyncio ipython jupyter_client ipykernel dill` into `.venv` (Python 3.12.3).
- `env -i PATH=$PATH HOME=$HOME .venv/bin/python -m pytest -q -p no:cacheprovider --ignore=tests/test_docker_repl_persistent.py --ignore=tests/test_docker_repl_robustness.py` (run in `rlm/`): **354 passed, 7 skipped in 79.8 s** (skips = tests needing OPENROUTER/GEMINI keys; Docker tests excluded to avoid image pulls). No API keys in env, no `.env` file. Clone still clean (`git status` empty).
- Dry run of the worker against `tools/mock_openai.py` (scripted model, no GPU): 4 runs (needle + 1 OOLONG × depth 0/1) all `ok`; depth 0 `llm_query` blocked and recorded (`subcalls_blocked=1`), depth 1 sub-call passed through (`logged_subcalls=1`); a 30K-char print counted as 1 truncation hit; request params reached the server as `max_completion_tokens` 2048/1024, `top_k` 20, `chat_template_kwargs.enable_thinking=false`.

## Time estimate vs. actual
| Stage | Est. low / typical / high | Actual |
|---|---|---|
| Queue + boot | 1 / 3 / 5 min | |
| Install (2 venvs) | 3 / 6 / 12 min | |
| Model download (16.4 GB) | 3 / 6 / 15 min | |
| vLLM load + warmup | 2 / 4 / 8 min | |
| Data (OOLONG shard, 773 KB) | <1 min (was 1 / 3 / 10 before shard lookup) | |
| Needle d0 + d1 | 5 / 10 / 25 min | |
| OOLONG d0 ×5 | 10 / 20 / 50 min | |
| OOLONG d1 ×5 | 15 / 40 / 75 min | |
| **Total GPU session** | **~0.7 / 1.5–2 / 3.5–4 h** | **14.1 min, 0.24 GPU-h** (per-stage actuals under "Run 1") |

## Kaggle runs
| # | Time (local) | Command | Version / link | Outcome | GPU h |
|---|---|---|---|---|---|
| 1 | 2026-10-19 11:25:33 +07 | `kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 14400` | v1, https://www.kaggle.com/code/bnnguynhu/rlm-feasibility | COMPLETE at ~11:40; all 12 runs executed, 11 `ok`, 1 `BadRequestError` (needle d0) | 0.24 (quota 0.00 → 0.24 h) |

Status polling: `kaggle kernels status bnnguynhu/rlm-feasibility` every 60 s; logs: `kaggle kernels logs bnnguynhu/rlm-feasibility > outputs/v1_kernel.log`; outputs: `kaggle kernels output bnnguynhu/rlm-feasibility -p outputs/v1 -o -q` (224 MB, mostly trajectories). Analysis: `.venv/bin/python -I compare.py outputs/v1 --digest outputs/v1/digest.md`.

### Run 1 environment [obs, outputs/v1/env.json, vllm_qwen3-8b.log]
- Kaggle image Python 3.13.15 (system); both venvs Python 3.12 via uv. GPUs: 2 × Tesla T4. Disk free in /kaggle/temp: 1148.8 GB.
- Served model: `qwen3-8b` (no fallback needed); sanity reply "42".
- vLLM 0.8.5.post1: "Compute Capability < 8.0 is not supported by the V1 Engine. Falling back to V0", XFormers attention (no FlashAttention-2 on Turing), bf16 cast to fp16, weights 7.64 GiB/GPU, KV cache 2.96 GiB/GPU, "Maximum concurrency for 32768 tokens per request: 1.32x".
- Throughput (vLLM metrics, 93 samples): generation median 17.4 tok/s (max 25.9), prompt up to 1328 tok/s. 111 chat requests, one HTTP 400.

### Actual stage times [obs, timings.json]
| Stage | Estimate (typical) | Actual |
|---|---|---|
| Queue + boot | 3 min | ~0.1 min (push 11:25:33 → first log line 04:25:39 UTC) |
| Install (2 venvs) | 6 min | 62.4 s |
| Model download | 6 min | 70.5 s |
| vLLM load + warmup | 4 min | 160.0 s |
| Sanity | — | 1.1 s |
| Needle d0 + d1 | 10 min | 97.4 + 63.7 s |
| OOLONG d0 ×5 | 20 min | 180.2 s (10–79 s each) |
| OOLONG d1 ×5 | 40 min | 206.1 s (7–72 s each) |
| **Total** | **1.5–2 h (range 0.7–4 h)** | **848.6 s = 14.1 min; quota charged 0.24 GPU-h** |

Why faster than estimated (hypothesis): runs were short (3–13 iterations, few output tokens, 7–97 s/run) because the model either answered quickly or looped cheaply; sub-call prompts were tiny (≤281 chars); uv installs and HF downloads were fast.

### Run 1 results [obs, results.jsonl / digest.md]
| Run | Status | Score | Iters | Ended by | Sub-calls attempted / blocked | Trunc. blocks (>20K) | Max block out | Secs |
|---|---|---|---|---|---|---|---|---|
| needle_d0 | BadRequestError (context 33,563+2,048 > 32,768 tok) | 0 | 6 | — | 0/0 | 0 | 10,104 | 97.4 |
| needle_d1 | ok | 0 | 12+1 | default_answer | 9/0 | 0 | 1,060 | 63.7 |
| oolong_14000046_d0 (COMPARISON) | ok | 0 | 3 | answer_ready | 0/0 | 0 | 1,060 | 12.5 |
| oolong_14000046_d1 | ok | 0 | 12+1 | default_answer | 5/0 (+1 TypeError call) | 0 | 2,129 | 72.4 |
| oolong_14000025_d0 (COMPARISON) | ok | 0 | 8 | answer_ready | 0/0 | 0 | 1,094 | 64.1 |
| oolong_14000025_d1 | ok | 0 | 12 | answer_ready | 0/0 | 0 | 1,060 | 49.6 |
| oolong_14000016_d0 (NUMERIC, gold 64) | ok | ~0 (answered 14) | 4 | answer_ready | 0/0 | 0 | 1,111 | 10.0 |
| oolong_14000016_d1 | ok | ~0 (answered 0) | 3 | answer_ready | 0/0 | 0 | 1,060 | 7.0 |
| oolong_14000061_d0 (LABEL) | ok | 1 (guess, see notes) | 9 | answer_ready | 0/0 | 0 | 10,060 | 78.6 |
| oolong_14000061_d1 | ok | 1 | 6 | answer_ready | 1/0 | 0 | 1,060 | 26.5 |
| oolong_14000059_d0 (USER) | ok | 1 | 4 | answer_ready | 0/0 | 0 | 2,911 | 15.0 |
| oolong_14000059_d1 | ok | 1 (via default-answer text) | 12+1 | default_answer | 0/0 | 0 | 1,571 | 50.6 |

OOLONG (5 tasks, 16K tokens): depth 0 = 40.0, depth 1 = 40.0. Needle: 0/1 at both depths.

### Trajectory notes [obs unless marked]
- Truncation limit never hit (0 blocks over 20,000 chars in all 12 runs; max 10,104).
- Depth 0 never tried `llm_query` (0 blocked calls).
- No run used the `re` module; probing used `print(context[:N])`, `splitlines`, `count`, `split`.
- Depth 1 sub-calls: 15 successful calls in 3 runs; 14 of 15 prompts carried no context slice (77–281 chars, e.g. "Search for the line containing 'SECRET_NUMBER=' in the context…"), and the sub-model replied "please provide the text". The one useful sub-call (14000061) classified the single relevant question as "entity".
- Model passed `model="gpt-4o"` to `llm_query`; the handler fell back to the default client.
- One call `llm_query(..., context=context)` raised TypeError. The original `_llm_query(prompt, model=None)` would also reject the kwarg; the message names the runner's wrapper.
- OOLONG trec_coarse contexts contain no labels. In 4/5 tasks the root searched for "Label:"/"label:" strings that do not exist instead of classifying questions (semantically, e.g. via sub-calls).
- 14000061_d0: after finding no labels, the root submitted "Label: entity" with no evidence → scored correct by guess.
- needle_d0: printed 10K-char slices in 6 consecutive turns until the root history overflowed 32K tokens. needle_d1: the final string search matched the instruction line "SECRET_NUMBER=<digits>" first and stopped.
- Default-answer endings: 3/6 at depth 1, 0/6 at depth 0; in two of them the returned "answer" is an unexecuted ```repl``` block.
- Library usage accounting: with `sub_sampling_args` the sub-call client is a mirror with the same model name, and `LMHandler.get_usage_summary()` (lm_handler.py:237-251) merges by model name, so root-model tokens are dropped whenever sub-calls occur (e.g. needle_d1 reports 9 calls). Per-run token totals at depth 1 are not reliable.

## Run v2 — OOLONG 20 tasks (approved 2026-10-19)

### Changes vs. v1 (everything else identical: Qwen3-8B fp16 TP=2 on T4×2, vLLM 0.8.5.post1, rlms @ d04208a unmodified, max_iterations=12, root/sub max_tokens 2048/1024, 900 s per-task timeout, temp 0.7/top_p 0.8/top_k 20, non-thinking)
- Tasks: OOLONG-synth validation trec_coarse @ 16,384 tokens, 20 tasks = v1's 5 (14000046, 14000025, 14000016, 14000061, 14000059) + 15 drawn with `random.Random(42).sample` from the other 45 (sorted by id): 14000055, 14000020, 14000013, 14000031, 14000029, 14000028, 14000021, 14000019, 14000049, 14000018, 14000041, 14000014, 14000057, 14000050, 14000052. Mix: 11 COMPARISON (3-way choice), 7 NUMERIC, 1 LABEL, 1 USER. Needle task dropped.
- Kaggle cap `--timeout 7200` (2 h); `KAGGLE_BUDGET_S = 7200` so the worker skips runs that cannot finish before the cap (rows written as `skipped_budget`). Results are still appended to results.jsonl after every run.
- Runner records the prompt text of blocked depth-0 sub-calls (needed for the "contains input" metric). Runner sha256 prefix `4800f23aa1583daf`.
- No setting changed to avoid a crash: the only crash in v1 was the needle task (context overflow), which is not in v2.

### Metric definitions (compare.py, post-hoc, identical for v1 and v2)
- ran out of turns: last logged iteration is `_default_answer` (no code, answer never submitted).
- sub-call "contains input text": the prompt contains at least one question text (≥15 chars, the part after `|| Instance:`) from that task's context.
- "Label:" search: a code block uses a string literal starting with `label` as a search target (`'Label:' in line`, `.split/.find/.count('label…')`, `re.*('label…')`). Same for `answer` (contexts contain neither).
- 20K limit: formatted REPL output of a block > 20,000 chars (measured in the runner with the library's `format_execution_result`).
- context overflow: vLLM 400 "maximum context length".
- tokens: Qwen3-8B `tokenizer.json`, counted over trajectory message contents (root input = all messages sent each turn; sub-calls = logged prompt/response); chat-template tokens not included.
- v1 recomputed with these definitions: label search 4 runs (3 tasks: 14000025 d0+d1, 14000061 d0, 14000016 d1), "Answer:" search 2 runs (14000046 d0+d1), sub-calls with input 1/15. Earlier note "4/5 tasks searched Label:" was imprecise; corrected here.

### Estimate (before push)
| Stage | Basis | Low / typical / high |
|---|---|---|
| Setup (install + download + vLLM start) | v1 actual 4.9 min [obs] | 4 / 5 / 10 min |
| 40 runs | v1 OOLONG mean 38.6 s/run [obs] × 40 | 20 / 30 / ~100 min (deadline-limited) |
| **Total** | | **~25 / 35 / 120 min → 0.4 / 0.6 / 2.0 GPU-h** |

### v2 Kaggle run
| # | Time (local) | Command | Version / link | Outcome | GPU h |
|---|---|---|---|---|---|
| 2 | 2026-10-19 12:11:43 +07 | `kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 7200` | v2, https://www.kaggle.com/code/bnnguynhu/rlm-feasibility (version 2) | COMPLETE at ~13:25; 40/40 runs executed, none skipped; 38 `ok`, 2 `TimeoutExceededError` (depth 1) | 1.21 (quota 0.24 → 1.45 h) |

Outputs: `kaggle kernels output bnnguynhu/rlm-feasibility -p outputs/v2 -o -q` (26 MB); logs in `outputs/v2_kernel.log`. Metrics: `.venv/bin/python -I compare.py outputs/v2 --shard <validation-00003 parquet> --tokenizer <Qwen3-8B tokenizer.json> --csv outputs/v2/metrics.csv` → per-run table in `outputs/v2/metrics.csv`.

### v2 time [obs, timings.json, env.json]
| Stage | Estimate (typical / high) | Actual |
|---|---|---|
| Install | — | 68.5 s |
| Model download | — | 78.6 s |
| vLLM start | — | 165.0 s |
| Setup total | 5 / 10 min | 5.2 min |
| 40 runs | 30 / ~100 min | 4022 s = 67.0 min (depth 0: 1234 s, depth 1: 2786 s) |
| **Total** | **35 / 120 min → 0.6 / 2.0 GPU-h** | **4341 s = 72.4 min → 1.21 GPU-h** |

Why above typical [obs]: two depth-1 runs took 904 s (14000055) and 1478 s (14000021) = 2382 s, 59% of worker time. 14000021 exceeded the 900 s per-task cap because `max_timeout` is only checked between iterations (rlm.py:363); one iteration ran 1143 s. Other slow turns were degenerate repetition up to the 2048-token output cap (e.g. 14000055_d1 turns of 84–119 s each, 14000052_d0 turns of 89–102 s). vLLM generation throughput median 23.7 tok/s (779 samples); no HTTP 400s.

### v2 results (20 tasks, trec_coarse @16K) [obs]
> **Note (2026-10-22):** depth-1 numbers and claims in this section are affected by the batched sub-call bug; see "Re-evaluation of depth-1 results" at the end of this log.
| Metric | Depth 0 | Depth 1 |
|---|---|---|
| Tasks | 20 | 20 |
| Mean score (scorer, ×100) | 25.0 | 30.0 |
| Exact correct (score = 1) | 5/20 | 6/20 |
| COMPARISON (11, 3-way) mean / exact | 27.3 / 3 | 36.4 / 4 |
| NUMERIC (7) mean / exact | 0.0 / 0 | 0.0 / 0 |
| LABEL (1) / USER (1) | 1 / 1 | 1 / 1 |
| Paired per task | d1 > d0 on 5, d1 < d0 on 6, ties 9 | |
| Ran out of turns (default answer) | 2 | 1 |
| Timeouts (900 s cap) | 0 | 2 |
| Runs with sub-calls | 0 (0 attempts, 0 blocked) | 2 |
| Sub-calls attempted (runner instrumentation) | 0 | 777 |
| Sub-calls completed and logged | 0 | 329 |
| … of which prompt contained input text | — | 318 (317 in 14000021, 1 in 14000061) |
| Runs searching a "Label:" string | 5 | 4 |
| Runs searching "Label:" or "Answer:" | 7 | 6 |
| Runs hitting the 20,000-char stdout limit | 0 | 0 |
| Context overflows | 0 | 0 |
| Tokens from trajectories: root in / root out | 395,399 / 24,109 | 326,252 / 26,170 |
| Tokens from trajectories: sub in / sub out | 0 / 0 | 4,454 / 76,761 (logged calls only) |

Same 5 tasks as v1: depth 0 40.0 (2/5) in both v1 and v2; depth 1 40.0 (2/5) in v1 → 60.0 (3/5) in v2. Only 14000025_d1 changed (0 → 1); temperature 0.7 sampling, so this is run-to-run variance [hyp].

### v2 trajectory notes
> **Note (2026-10-22):** depth-1 numbers and claims in this section are affected by the batched sub-call bug; see "Re-evaluation of depth-1 results" at the end of this log.
- 14000021_d1 [obs]: the root extracted all 388 questions and called `llm_query_batched(questions)` (388 prompts). Every prompt hit the library's fixed 300 s socket timeout ("Error: Request failed: timed out", comms_utils.py:179). The next turn re-ran it as 39 sequential batches of 10 (1143 s); 328 calls completed. The prompts were the bare question text with **no classification instruction**, so the sub-model answered the questions; `count('numeric value')` = 0. So "contains input text" is not the same as "useful sub-call": 317/328 contained input, ~0 asked the right thing.
- 14000061_d1 [obs]: the same single useful classification sub-call as in v1.
- The other 18 depth-1 runs made no sub-calls [obs]. In v1, 3/6 depth-1 runs made sub-calls, 14/15 without input; in v2 the without-input pattern did not recur (11 of 329 logged prompts lacked input, all in 14000021) [obs].
- Depth 0 never attempted `llm_query` (0 blocked) in v1 or v2 [obs].
- NUMERIC tasks scored 0 at both depths [obs]. Of the 14 NUMERIC runs, 7 contain a literal `.count("…")` over the context, 4 use keyword heuristics on question words, 3 (all depth 1, answer 0) searched for a non-existent `label:` string, and 1 (14000021_d1) used sub-calls [obs, code-pattern scan; categories overlap]. None classified each question semantically with a correctly instructed sub-call [obs].

## Run v3 — Qwen3-4B-Instruct-2507, same 20 tasks (approved 2026-10-19)

### Changes vs. v2
- Model: `Qwen/Qwen3-4B-Instruct-2507` only (architecture `Qwen3ForCausalLM`, bf16 weights cast to fp16, max_position_embeddings 262,144) [obs: HF config.json]. **No fallback**: if it fails, the run stops instead of silently serving Qwen3-8B. Runner sha256 prefix `f19dcd9dd23f4b11`; v2 runner saved as `outputs/v2/run_rlm_v2.py`.
- Everything else identical to v2: TP=2 on T4×2, `--max-model-len 32768`, vLLM 0.8.5.post1, rlms @ d04208a unmodified, same 20 task ids and order, max_iterations=12, root/sub max_tokens 2048/1024, 900 s per-task timeout, temp 0.7 / top_p 0.8 / top_k 20 (= the model's own generation_config defaults [obs]), `chat_template_kwargs.enable_thinking=false` (the 2507 Instruct model has no thinking mode, so the flag should have no effect [hyp]), 2 h Kaggle cap.
- Token counts for v3 use the 4B model's own `tokenizer.json`.

### Estimate (before push)
| Stage | Basis | Low / typical / high |
|---|---|---|
| Setup | v2 5.2 min [obs]; ~half the weights to download [assump] | 4 / 5 / 10 min |
| 40 runs | v2 67 min [obs]; 4B decodes faster (~1.5–2× [assump]) but runs may loop or time out like v2 | 20 / 40 / ~105 min (deadline-limited) |
| **Total** | | **~25 / 45 / 120 min → 0.4 / 0.75 / 2.0 GPU-h** |

### v3 Kaggle run
| # | Time (local) | Command | Version / link | Outcome | GPU h |
|---|---|---|---|---|---|
| 3 | 2026-10-19 22:55:30 +0700 | `kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 7200` | v3, https://www.kaggle.com/code/bnnguynhu/rlm-feasibility (version 3) | COMPLETE; queued ~3.5 h (kernel started 19:29 UTC = 02:29 +07), ran 19:29–20:24 UTC; 40/40 runs, 39 `ok`, 1 `TimeoutExceededError` (depth 1) | 0.92 (quota 1.45 → 2.37 h) |

Outputs: `outputs/v3/` (logs `outputs/v3_kernel.log`), metrics `outputs/v3/metrics.csv` (tokens counted with the 4B model's tokenizer.json). The local status watcher only noticed completion at 08:31 +07 (≈5 h after the run ended) — not charged, no effect on results.

### v3 time [obs]
| Stage | Estimate (typical / high) | Actual |
|---|---|---|
| Queue | not estimated | ~3.5 h (not charged to quota) |
| Install / download / vLLM start | — | 64.5 s / 28.3 s / 125.0 s |
| Setup total | 5 / 10 min | 3.7 min |
| 40 runs | 40 / ~105 min | 3112 s = 51.9 min (depth 0: 899 s, depth 1: 2210 s) |
| **Total session** | **45 / 120 min → 0.75 / 2.0 GPU-h** | **3336 s = 55.6 min → 0.92 GPU-h** |

vLLM: V0 engine, XFormers, generation median 39.2 tok/s (614 samples; 8B in v2: 23.7), no HTTP 400s [obs]. Longest run: 14000049_d1, 1010 s (593 sub-calls, timed out after the iteration in progress finished) [obs].

### v3 results vs. v2 (same 20 tasks, same settings) [obs]
> **Note (2026-10-22):** depth-1 numbers and claims in this section are affected by the batched sub-call bug; see "Re-evaluation of depth-1 results" at the end of this log.
| Metric | 8B d0 (v2) | 8B d1 (v2) | 4B d0 (v3) | 4B d1 (v3) |
|---|---|---|---|---|
| Tasks | 20 | 20 | 20 | 20 |
| Mean score (×100) | 25.0 | 30.0 | 25.0 | 29.5 |
| Exact correct | 5/20 | 6/20 | 5/20 | 5/20 |
| COMPARISON (11) mean / exact | 27.3 / 3 | 36.4 / 4 | 27.3 / 3 | 27.3 / 3 |
| NUMERIC (7) mean (partial credit 0.75^|err|) | 0.0 | 0.0 | 0.1 | 12.8 |
| LABEL / USER | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| Paired d1 vs d0 (better / worse / tie) | — | 5 / 6 / 9 | — | 8 / 5 / 7 |
| Ran out of turns | 2 | 1 | 1 | 1 |
| Timeouts | 0 | 2 | 0 | 1 |
| Runs with sub-calls | 0 | 2 | 0 | 9 |
| Sub-calls attempted / completed & logged | 0 | 777 / 329 | 0 | 1612 / 1051 |
| … logged prompts containing input text | — | 318 | — | 1028 |
| Runs with "Label:" search | 5 | 4 | 3 | 1 |
| Runs with "Label:" or "Answer:" search | 7 | 6 | 3 | 2 |
| 20K stdout-limit hits / context overflows | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Tokens root in / out | 395,399 / 24,109 | 326,252 / 26,170 | 176,385 / 31,987 | 360,897 / 42,065 |
| Tokens sub in / out (logged calls) | 0 | 4,454 / 76,761 | 0 | 90,546 / 52,145 |

Same 5 tasks as v1: 4B d0 40.0 (2/5), d1 42.7 (2/5).

### v3 trajectory notes
> **Note (2026-10-22):** depth-1 numbers and claims in this section are affected by the batched sub-call bug; see "Re-evaluation of depth-1 results" at the end of this log.
- [obs, sampled 8 of 9 sub-calling runs] The 4B root usually wrote instructed classification sub-calls containing the question text (e.g. 14000057: 200/200 prompts "Classify the following question's answer into one of these categories: … Only return the category name"), unlike 8B in v2 (bare questions). Other forms: per-category yes/no prompts (14000020, 238 calls), whole-context prompts (14000013, 23.7K chars; 14000018, 39K chars → "147").
- [obs] 14000029_d1: one sub-call asked to "Extract all lines … User ID 64959" without passing the context; the sub-model invented lines ("What is the capital of France?"). The run still scored 1.
- [obs] 14000049_d1: 593 instructed sub-calls, but responses were verbose ("The correct category for the question … is …"), and the run timed out at 1010 s.
- [obs] NUMERIC improved only as partial credit (14000018_d1 answered 64, score 0.75 = off by one); no NUMERIC task was exact at either depth or model.
- [hyp] Per-question classification by a 4B sub-model is noisy, so aggregate counts stay off even when the decomposition is right; comparisons (3-way) stay near chance (27.3 vs ~33).

## v4 plan — truncation-limit sweep, depth 0 (draft; superseded by the approved v4 below)
- Patch (runner only): `truncation_limit(limit)` rebinds `rlm.core.rlm.format_iteration` to call the library's own `format_iteration(iteration, max_character_length=limit)`; the only call site is rlm.py:456 and the name is bound at import (rlm.py:27-30), so this is the value the root sees. Verified locally with the mock server: limit 2000 → model saw 2,035 chars ("REPL output:" header + first 2,000 chars + "... + [28156 chars...]"); 20000 → 20,035; per-request `seed` reached the server. Library clone unchanged.
- Depth-0 prompt has no "~20K" (only the depth-1 prompt, prompts.py:138); leave unchanged.
- Draft configs (task-major order): 20000:1, 20000:2, 2000:1, 2000:2, 5000:1, 5000:2 on the v3 model and 20 tasks, depth 0; cap 3 h. Runner sha256 prefix `4c7b75c040d5c15d`.
- v3 depth-0 output sizes [obs]: 92 blocks, median 261 chars, p90 1,198, max 10,126; blocks over 2,000: 2 (2/20 runs); over 5,000: 1 (1/20 runs); over 500: 24 (9/20 runs).

## Run v4 — truncation-limit sweep, depth 0 (approved 2026-10-21: option B + 500)

### Setup (changes vs. v3)
- Same model (Qwen3-4B-Instruct-2507, TP=2 on T4×2, fp16, max-model-len 32768), vLLM 0.8.5.post1, rlms @ d04208a unmodified, same 20 tasks, max_iterations=12, root max_tokens 2048, 900 s per-task timeout, temp 0.7 / top_p 0.8 / top_k 20, depth-0 prompt unchanged (it contains no number for the limit).
- Depth 0 only. 8 configurations `limit:seed`: 20000:1, 20000:2, 500:1, 500:2, 2000:1, 2000:2, 5000:1, 5000:2 → 160 runs, task-major (each task runs all 8 configs before the next task), results appended after every run.
- Truncation limit set by the runtime patch `truncation_limit()` in the runner (rebinds `rlm.core.rlm.format_iteration` to the library function with `max_character_length=limit`; tested locally, see v4 plan above). Per-request `seed` passed via sampling args (v1–v3 had no seed).
- Kaggle cap `--timeout 10800` (3 h); runs that cannot finish before the cap are written as `skipped_budget`. Runner sha256 prefix `b3fc27182f04a9a5`.

### Estimate (before push; basis v3 depth 0: 45 s/run, setup 3.7 min [obs])
| | Low | Typical | High |
|---|---|---|---|
| 160 runs + setup | 100 min | 124 min | 180 min (cap) |
| GPU-h | 1.7 | 2.1 | 3.0 |
Queue time (v3: ~3.5 h) is not charged and not estimated.

### Decision rule (fixed before the run, from the plan)
- Primary outcome: exact-correct count /20 per configuration; per-task paired comparison. Mean score secondary.
- Noise: the two seeded 20K runs (v3 depth 0 as a third, unseeded 20K reference): exact-count gap and number of tasks whose exact-correctness flips.
- A limit L "changes results" only if all hold: (1) both L seeds lie outside the range of the 20K runs, on the same side; (2) |mean exact-count difference (L seeds vs 20K seeds)| ≥ max(2 × 20K seed-to-seed gap, 3 tasks = 15 points); (3) two-sided sign test over tasks whose seed-averaged exact-correctness differs, p < 0.05 (≤5 changed tasks: impossible; 6 → 6/6; 8 → 8/8; 10 → 9/10; 12 → 10/12).
- If L cut output (≥1 truncated turn in either seed) in fewer than 3 tasks, L is "untested" regardless of scores.

### v4 Kaggle run
| # | Time (local) | Command | Version / link | Outcome | GPU h |
|---|---|---|---|---|---|
| 4 | 2026-10-21 15:23:01 +0700 | `kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 10800` | v4, https://www.kaggle.com/code/bnnguynhu/rlm-feasibility (version 4) | COMPLETE; no queue (kernel started 08:23 UTC = 15:23 +07), ran 08:23–10:30 UTC; 160/160 runs `ok`, none skipped | 2.12 (quota 2.37 → 4.49 h) |

Outputs: `outputs/v4/` (94 MB; logs `outputs/v4_kernel.log`). Metrics: `compare.py … --csv outputs/v4/metrics.csv` (summary `outputs/v4/summary.txt`); decision rule: `.venv/bin/python -I tools/v4_decision.py outputs/v4/metrics.csv --v3 outputs/v3/metrics.csv` → `outputs/v4/decision.txt`. The local watcher was stopped when the previous Claude session ended; status/outputs fetched on 2026-10-22. Local `kernel/run_rlm.py` still has sha256 prefix `b3fc27182f04a9a5` (= pushed); `kaggle kernels pull …/4` returned 403, so the pushed source was not re-downloaded.

### v4 time [obs]
| Stage | Estimate (low / typical / high) | Actual |
|---|---|---|
| Queue | not estimated | none |
| Install / download / vLLM start | — | 190.6 s / 34.3 s / 120.0 s |
| 160 runs | — | 7273 s = 121.2 min (45.4 s/run; v3 depth 0: 45.0) |
| **Session** | **100 / 124 / 180 min → 1.7 / 2.1 / 3.0 GPU-h** | **7624 s = 127.1 min → 2.12 GPU-h** |
vLLM generation median 35.8 tok/s, no HTTP 400s.

### v4 results (20 tasks, depth 0, Qwen3-4B-Instruct-2507) [obs]
| limit | seed | exact | mean score | turns | ran out | timeouts | tasks cut | turns cut | chars printed/turn | 'Label:' runs | 'Answer:' runs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 1 | 3/20 | 15.1 | 5.5 | 1 | 0 | 11 | 27 | 418 | 0 | 0 |
| 500 | 2 | 3/20 | 16.2 | 5.7 | 1 | 0 | 8 | 17 | 314 | 0 | 0 |
| 2000 | 1 | 3/20 | 15.0 | 4.7 | 1 | 0 | 0 | 0 | 340 | 0 | 0 |
| 2000 | 2 | 5/20 | 25.2 | 5.1 | 1 | 0 | 2 | 3 | 358 | 1 | 0 |
| 5000 | 1 | 3/20 | 15.0 | 4.7 | 1 | 0 | 0 | 0 | 340 | 0 | 0 |
| 5000 | 2 | 4/20 | 20.2 | 4.7 | 0 | 0 | 0 | 0 | 340 | 0 | 0 |
| 20000 | 1 | 3/20 | 15.0 | 4.7 | 1 | 0 | 0 | 0 | 340 | 0 | 0 |
| 20000 | 2 | 4/20 | 20.2 | 4.7 | 0 | 0 | 0 | 0 | 340 | 0 | 0 |
v3 depth 0 (unseeded, other session), same tasks: 5/20; 3 runs with "Label:" search.

### Decision rule outcome [obs, tools/v4_decision.py]
- Noise: 20K seed 1 vs seed 2 = 3 vs 4 exact (gap 1); 5 tasks flip (14000029, 14000031, 14000041, 14000049, 14000061). Criterion-2 threshold = max(2×1, 3) = 3 tasks.
- 500: tasks cut 14 (either seed). Exact 3 and 3 vs 20K range [3,4] → C1 false; |diff| 0.5 < 3 → C2 false; seed-averaged per task up 2 / down 3, sign test p = 1.0 → C3 false. **Verdict: no change detected (within noise).**
- 2000: tasks cut 2 (14000018, 14000049; seed 2 only). **Verdict: untested (<3 tasks cut).**
- 5000: tasks cut 0. **Verdict: untested.**

### Supplementary observations (not part of the pre-registered rule)
- With a per-request seed the runs were deterministic [obs]: every run with no truncated turn is identical (all root responses) to the same-seed 20K run (2000:1, 5000:1, 5000:2 identical to their 20K run on 20/20 tasks; 2000:2 on 18/20; 500 on 9/20 and 12/20). Every diverging run diverges on the turn right after its first truncated turn. So within a seed, differences are caused by the limit alone.
- Same-seed paired effect of 500 [obs]: seed 1 — 11 runs diverged, exact gained 2 (14000029, 14000046), lost 2 (14000041, 14000049); seed 2 — 8 diverged, exact gained 0, lost 1 (14000059). Net −1 exact over 40 paired runs. Truncated runs took more turns: 6.1 → 7.6 (seed 1), 4.8 → 7.3 (seed 2).
- 2000 seed 2 [obs]: 2 runs cut; 14000049 went 0 → 1 (the one run with a "Label:" search), 14000018 numeric partial credit only.
- "Label:"/"Answer:" search [obs]: 0 runs in 7 of 8 configs (1 in 2000:2), vs 3 runs in v3's unseeded depth-0 run. The seeded 20K runs show 0, so the drop from v3 is sampling variation, not the limit [hyp].
- Printed characters per turn stayed similar at 500 (314–418) vs 20K (340) [obs]: the model was not told the limit and did not print less [hyp: it does not adapt within 12 turns].

## v4 review and corrections (2026-10-22; no new runs, existing outputs only)

### 1. Score-reading bug
- Where [obs]: only in an inline Python command run in the chat session on 2026-10-22 (the "within-seed paired outcome changes" check), never saved to a file. It read scores from `outputs/v4/metrics.csv` as strings and cut them to 4 characters before testing exactness: `ch=[(t[7:], m[(t,20000,s)]['score'][:4], m[(t,l,s)]['score'][:4]) ...]`, then `float(a)==1`. A partial score such as `1.0090689833159348e-08` became `"1.00"` and was counted as fully correct.
- Effect [obs]: that command reported "limit 500 seed 1: lost 3"; the real value is 2 (14000016 was counted as a 20K-correct task). This number had been written into the first version of the supplementary bullet and was corrected before the chat report.
- Not affected [obs]: `compare.py` and `tools/v4_decision.py` test `float(score) == 1.0` on full values; no saved script slices score strings (grep). An earlier display-only slice (`score[:5]`) in the v1-vs-v2 check did not affect the claim: recomputed from results.jsonl, the only exactness change between v1 and v2 on shared runs is 14000025_d1.
- Recomputed from exact floats in `outputs/v4/results.jsonl` [obs]: fully-correct counts 500: 3, 3; 2000: 3, 5; 5000: 3, 4; 20000: 3, 4 (seeds 1, 2). Same-seed vs 20K: 500 s1 gained 14000029, 14000046 / lost 14000041, 14000049; 500 s2 gained none / lost 14000059; 2000 s2 gained 14000049 / lost none; all others none. Vs both 20K runs: 500 s1 gained 14000046; 500 s2 lost 14000059; others none. Seed-averaged sign tests: 500 up 2 / down 3, p = 1.000; 2000 up 1 / down 0, p = 1.000; 5000 none, p = 1.000. **No number in the main table, the decision-rule section or the flips changes.**

### 2. Corrected conclusion (replaces the chat wording "the read budget doesn't matter at this input size")
- Under the pre-registered rule: **no effect detected at 500; 2000 and 5000 untested** (they cut output in 2 and 0 tasks). [obs]
- 500 characters per block is far below realistic settings (library default 20,000) and was included only because 2K/5K were expected to cut almost nothing at 16K tokens. [obs/design]
- With 20 tasks the rule can only detect effects of about 15–20 points or more (criterion 2 needs ≥3 tasks = 15 points; the sign test needs ≥6 changed tasks all in one direction). Smaller effects would not be detected; this is not evidence of no effect. [hyp, from the rule's arithmetic]

### 3. Noise with v3 as a third 20K reference
- 20K references [obs]: seed 1 = 3/20, seed 2 = 4/20, v3 depth 0 = 5/20 (**unseeded**, different session, same model/tasks/settings). Range 3–5. Task flips: s1 vs s2 = 5; s1 vs v3 = 4 (14000014, 14000049, 14000052, 14000061); s2 vs v3 = 5 (14000014, 14000029, 14000031, 14000041, 14000052).
- Re-check [obs]: max gap 2 → criterion-2 threshold max(2×2, 3) = 4 tasks. 500 (3, 3), 2000 (3, 5), 5000 (3, 4) all lie inside 3–5 → C1 false; |diff vs 3-reference mean 4.0| = 1.0, 0.0, 0.5 < 4 → C2 false. Verdicts unchanged: 500 no change detected; 2000 and 5000 untested. Vs all three references: 500 s1 gains 14000046, 500 s2 loses 14000059.
- "Label:"/"Answer:" search varies with sampling [obs]: the same 4B depth-0 configuration gave 3 runs (v3, unseeded) and 0 and 0 (v4 seeded 20K runs). Implication for 8B vs 4B (v2 vs v3): "Label:" runs 5 vs 3 (depth 0) and 4 vs 1 (depth 1); "Label:" or "Answer:" 7 vs 3 and 6 vs 2. These are single runs per model/depth, and the differences (2–4 runs) are about the size of the 0–3 spread seen on one configuration, so they **cannot be attributed to the model** [hyp]. The earlier chat statement that this search "mostly disappeared" with 4B is withdrawn.

### 4. Files reported as "changed on disk" and kernel-code check
- Files [obs]: `compare.py` and `kernel/run_rlm.py`. They were changed by Claude (this session's previous turn), via Python edit scripts run through Bash; the editor's file tracker does not see those writes, so it flagged them after the session restart. Evidence: mtimes 2026-10-21 15:19:04 +07 (compare.py, the limit/seed grouping edit) and 15:22:33 +07 (run_rlm.py, setting the 8 configs), both before the push at 15:23:01; no later writes.
- Kernel code [obs]: `kaggle kernels pull bnnguynhu/rlm-feasibility/4` returned 403, but `kaggle kernels pull bnnguynhu/rlm-feasibility` (latest version, no version suffix) worked on 2026-10-22. The downloaded `rlm-feasibility.py` has sha256 prefix `b3fc27182f04a9a5`, identical to local `kernel/run_rlm.py` and to the hash recorded in LOG.md before the push. The kernel's `lastRunTime` (2026-10-21 08:23:05 UTC) matches v4's `env.json` start (08:23:08 UTC), so the latest version is v4. Behaviour also matches: 8 configs in the coded order, task-major, `trunc_limit`/`seed`/`turn_outputs` fields present.

### 5. Gap 1: this experiment vs. the Zhang vs. Alizadeh question
Interpretation used here (check it): gap 1 = does recursion (depth 1 vs depth 0, "no sub-calls") help, and how does that depend on input length relative to the model's window. Zhang et al. (arXiv 2512.24601v3, Table 1) report depth 1 ≥ depth 0 on OOLONG for both GPT-5 (56.0 vs 36.0) and Qwen3-Coder-480B (48.0 vs 43.5). Alizadeh et al. (arXiv 2603.15653v1, Table 1, their replication marked †) report RLM vs RLM (no sub-calls) on OOLONG 131K of 45.7 vs 39.1 (Qwen3-Coder-480B) and 53.0 vs 50.5 (GPT-5), say recursion "is not the primary driver", that its effect is inconsistent across backbones (hurts GPT-5 on CodeQA/BrowseComp+), and that for contexts within the model's window RLM often underperforms the base model. [paper; read from the PDFs]

| Aspect | This project (v2–v4) | Zhang et al. | Alizadeh et al. |
|---|---|---|---|
| Model | Qwen3-8B (non-thinking) and Qwen3-4B-Instruct-2507; same model for sub-calls; fp16 on T4×2, vLLM 0.8.5 | GPT-5 (medium reasoning) root + GPT-5-mini sub-calls; Qwen3-Coder-480B-A35B; RLM-Qwen3-8B (Fig. 3a) | Same two backbones as Zhang (GPT-5 + GPT-5-mini; Qwen3-Coder-480B) |
| Input length | 16K tokens only | OOLONG 131K (50 tasks); CodeQA 23K–4.2M; BrowseComp+ 6–11M | Same main tasks; plus OOLONG trec_coarse 1K–4M (≈650 tasks, 50 per length) and full LongBench-v2 |
| Window regime | 16K is well inside both models' windows (Alizadeh's "<131K" regime) | 131K and beyond | Both, reported separately (<131K vs ≥131K) |
| Depth | depth 0 (paper-style no-sub-call prompt + runtime-blocked `llm_query`) vs depth 1 (library prompt); v4 depth 0 only | depths 0–3 | depth 1 vs no sub-calls (+ SRLM variants) |
| Tasks | OOLONG trec_coarse validation, 20 tasks (11 comparison, 7 numeric, 1 label, 1 user) | OOLONG, OOLONG-Pairs, BrowseComp+, CodeQA | Same + full OOLONG sweep + full LongBench-v2 |
| Base-model baseline | not run | yes | yes |
| Implementation | rlms library @ d04208a (2026-09), max 12 iterations, 20K-char stdout cap | original implementation (Algorithm 1; stdout "metadata") | RLM replication, max 30 steps, 600 s per step |
| Scoring | repo rule-based `_synth_score` | "following the original paper" | GPT-5-mini judge |
| Repetitions | 1 run per config (v2/v3); 2 seeds (v4, depth 0) | single numbers, no seeds reported | no seeds/variance reported (none found in the text) |

### Options for the next step (not run; costs are estimates from observed per-run times: 4B depth 0 ≈ 45 s/run, depth 1 ≈ 110 s/run; 8B depth 0 ≈ 62 s, depth 1 ≈ 139 s; setup ≈ 4–6 min)
| Option | What it tests | Runs | Time / GPU-h (estimate) |
|---|---|---|---|
| A. Verification-only kernel (no tasks): start the 4B server at `--max-model-len` 65536 and 131072, record KV/activation memory, time one long prefill | Whether longer inputs are feasible (prerequisite for C and D) | 0 tasks | 10–20 min / 0.2–0.35 |
| B. Base model (no RLM) on the same 20 tasks at 16K, 4B | Alizadeh's within-window claim (RLM vs base) at the size already run | 20 single calls | 5–10 min + setup / ~0.2 |
| C. Depth 0 vs depth 1, 4B, same 20 tasks at 16K, 2 more seeds | Whether the d1–d0 gap (v3: 25.0 vs 29.5) exceeds seed noise | 80 | ~105 min / ~1.8 |
| D. Length sweep, 4B, depth 0 and 1, OOLONG trec_coarse at 32K / 64K / 131K, 20 tasks each, 1 seed | Length dependence of d1–d0 (the core of gap 1), RLM path only | 120 | ~4–8 h / 4–8 (per-run time at long lengths unknown; split over several pushes) |
| E. D plus base model at 32K/64K | Base vs RLM across lengths | +40 | +0.3–1 h; 131K base likely infeasible (see below) |

What must be verified first for longer inputs [obs from logs unless marked]:
- 4B on T4×2 at `--max-model-len 32768`: weights 3.87 GiB/GPU, activation peak 1.68 GiB/GPU, **KV cache 7.44 GiB/GPU**.
- KV per token (config: 36 layers, 8 KV heads, head_dim 128, fp16) = 144 KiB total = 72 KiB per GPU at TP=2 [computed]. 7.44 GiB/GPU ≈ 108K tokens of cache in total [computed]. A single 131K-token sequence needs 9.0 GiB/GPU [computed] → **a base-model call at 131K does not fit**; 64K needs 4.5 GiB/GPU and plausibly fits [hyp]. The activation peak is profiled at `max_num_batched_tokens = max_model_len` on the V0 engine (no chunked prefill by default), so it will grow with a larger max length [hyp, needs option A].
- The RLM path does not put the input in the root context (it lives in the REPL), so RLM at 131K can run with a 32K window as long as sub-call prompts stay under it; the library's prompt suggests ~100K-character chunks (~25K tokens) [obs: prompts.py:131, 235].
- OOLONG shards for long lengths are large (validation shards 5/6/8 are 380–790 MB) [obs: HF file list]; download time to check.
- The fixed 300 s socket timeout for sub-calls (comms_utils.py:179) and the per-turn overrun of `max_timeout` (v2: 1478 s on a 900 s cap) will matter more with more sub-calls at long lengths [obs].

## Gap 1 (corrected) and gap 3 review (2026-10-22; local analysis only, no runs)

### Gap 1 — corrected definition
Gap 1 = the root model's per-turn read budget at depth 0 (stdout truncation length, iteration cap, depth-0 prompt) as a hidden variable that could change the measured recursion effect (depth 1 − depth 0). It is **not** about input length or whether depth 1 beats depth 0. The Step-5 table in the previous section (model / input length / tasks) answered a different question; it is superseded by the tables below.

### Library defaults at each paper date [obs: `git` in rlm-repro/rlm, full history, 143 commits; arXiv submission history]
Commit used = last commit before the arXiv timestamp.
| Date (arXiv) | Commit | `max_iterations` default | `max_character_length` (stdout cut) | Truncation text in the default system prompt | Per-turn user message | Depth-0 (no sub-call) prompt in library |
|---|---|---|---|---|---|---|
| Zhang v1, 2025-12-31 03:43 UTC | 6f54d98 (2025-12-27) | 30 (`rlm/core/rlm.py:48`) | 20000 (`rlm/utils/parsing.py:47`); head kept + "... + [N chars...]"; code also echoed back each turn | "You will only be able to see truncated outputs from the REPL environment…" (no number) | "Think step-by-step … Your next action:" (no turn count) | none |
| Zhang v2, 2026-01-28 18:59 UTC | b052ed1 (2026-01-26) | 30 | 20000 | same, no number | same | none |
| Alizadeh v1, 2026-03-07 01:18 UTC | 2e5764b (2026-03-02) | 30 (`rlm.py:58`) | 20000 (`parsing.py:74`) | same, no number | same | none |
| Zhang v3, 2026-05-11 15:26 UTC | 03a1774 (2026-04-27) | 30 | 20000 | same, no number | same | none |
| This project, d04208a (2026-09-24) | — | 30 (`rlm.py:57`) | 20000 (`parsing.py:26`) | active prompt says "REPL outputs over ~20K characters are truncated" (`prompts.py:138`) | "Turn i/max:" (shows the cap) | none |
- Both defaults were set on 2025-12-26 (243b2f7 for `max_iterations=30`, e427eb6 for `max_character_length=20000`) and never changed (`git log -G`). The single call site always uses the default. Tags: v1.0.0 2026-01-12 … v0.1.3 2026-06-25; PyPI `rlms` 0.0.1a1 2026-01-18 … 0.1.3 2026-06-26.
- The "~20K" sentence, the short system prompt + `ORCHESTRATOR_ADDENDUM`, and the "Turn i/max" user message were all introduced in de762b9 (2026-05-24), **after** all three paper dates. So at every paper date the model was not told the number, nor the turn cap.
- Alizadeh et al.'s "maximum of 30 program interaction steps" (and 600 s per step) equals the library's `max_iterations` default at their date (30 since 2025-12-26) [obs]. Whether they used the library or this default is not stated [not verified].

### What the papers state [paper]
- Zhang et al. v3 §2: "Only (constant-size) metadata about stdout, like a short prefix and length, is appended to M's history"; footnote: "if we trim each turn to c tokens …"; end of §2: printed output "is truncated to prevent overflowing the context too quickly". No number for the truncation length; no iteration cap stated for Table 1 (the only cap given is 20 iterations for MRCRv2 training, App. A). App. C prompts say "You will only be able to see truncated outputs" (no number); the depth-0 prompt is App. C (2) (also present in v1). Code link: github.com/alexzhang13/rlm (v3 abstract). App. C.3 says the LongCoT harness "was forked from the original implementation used for evaluating Table 1" — so Table 1 used "the original implementation"; whether that equals a specific commit of the public library is not stated.
- Alizadeh et al. v1 §3.3: 30 steps, 600 s per step, 260K max generation tokens (Qwen3-Coder), original RLM prompt "as in [75]" with a confidence suffix; "no sub-calls variant that disables this self-query procedure" without giving its prompt. No truncation length stated. No RLM code source/commit stated (the only "official open-source code" footnote refers to OOLONG).
- **Not verified:** which code version / commit either paper used; Zhang's Table-1 iteration cap and truncation length; whether Zhang's "constant-size metadata" means a different truncation than the public library's 20,000-char head; Alizadeh's no-sub-call prompt and truncation.

### This project vs. the dispute, on the gap-1 knobs
| Knob | This project | Zhang et al. | Alizadeh et al. | Library default at their dates |
|---|---|---|---|---|
| Stdout read budget per turn | 20,000 chars (v1–v3, library default, unpatched); v4: 500/2,000/5,000/20,000 at depth 0 only | "constant-size metadata (short prefix + length)"; no number | not stated | 20,000 chars head + "[N chars...]"; code echoed |
| Iteration cap | 12 (runner), shown to the model as "Turn i/12" | not stated for Table 1 | 30 steps, 600 s/step | 30, not shown to the model |
| Depth-0 prompt | paper App. C(2) adapted to the `answer` dict + runtime-blocked `llm_query`; metadata message still mentions sub-LLMs | App. C(2) | not given ("disables" sub-calls) | none in library |
| Depth-1 prompt | 2026-09 library prompt (short + orchestrator addendum, "~20K" sentence) | App. C(1a)/(1d) | original prompt "as in [75]" + confidence suffix | the older long prompt (no number) |
| Measured d1 − d0 | v2 (8B) +5.0, v3 (4B) +4.5 points on 20 tasks @16K, within noise | GPT-5 OOLONG +20.0; Qwen3-Coder +4.5 | Qwen3-Coder +6.6; GPT-5 +2.5 (OOLONG 131K, replication) | — |

### Which next-step options test gap 1
- Previous options A–E: **none tests gap 1.** A (memory check) and D/E (length sweep, base model) vary input length; B compares RLM with the base model; C adds seeds to d1 − d0 at one fixed budget. v4 varied the budget at depth 0 only, so it cannot show a change in d1 − d0.
- A gap-1 test needs budget × depth: d1 − d0 measured at ≥2 settings of one knob, same tasks and seeds (v4 showed seeded runs are deterministic until the first difference, so paired comparisons are clean).

| Option (not run) | Knob × depth | Runs | Time / GPU-h (estimate; basis v3: d0 45 s/run, d1 110 s/run, setup 4–6 min) | Caveat |
|---|---|---|---|---|
| F. Truncation × depth, 4B, 16K | depth 1 at 500 and 20K, seeds 1–2 (depth 0 at both exists from v4) | 80 | ~2.5 h / ~2.5 | at 16K only 500 binds; 20K/2K/5K would need longer inputs |
| G. Iteration cap × depth, 4B, 16K | caps 12 vs 30 at depth 0 and 1, seeds 1–2 | 160 (80 new at cap 30 if cap-12 runs are rerun seeded) | ~3.5–5 h / 3.5–5 | at 16K the cap bound in few runs (see below) |
| H. Depth-0 prompt × depth, 4B, 16K | depth 0 with paper C(2) vs library prompt (with sub-calls blocked), seeds 1–2; depth 1 fixed | 80 depth-0 runs | ~1–1.2 h / ~1.1 | changes d0 only; d1 − d0 shifts by the d0 change |
| I. Turn-cap visibility | "Turn i/max" (current) vs paper-era "Your next action:" at depth 0 and 1 | 80–160 | 1.5–4 h | needs a second runtime patch (`build_user_prompt`) |
| (prerequisite for F/G at longer inputs) A. memory check | — | 0 | 0.2–0.35 GPU-h | see v4 review |

### Does gap 1 still stand?
Observed:
- The two numeric settings are library defaults that never changed (20,000 chars; 30 iterations); Alizadeh's 30 steps matches the default. So they are recoverable from the code, but neither paper states that it used them.
- Zhang et al. describe "constant-size metadata" of stdout, while the public library returns up to 20,000 chars per block (and, at their dates, echoed the code). Their Table 1 used "the original implementation".
- The library never contained a depth-0 prompt; depth 0 is paper-specific, and Alizadeh's depth-0 prompt is not published in the paper.
- Our data: at 16K tokens, a 500-char budget at depth 0 had no detectable effect (2K/5K untested); we never varied the budget at depth 1, so the recursion effect's sensitivity to the budget is untested.
Hypothesis:
- **Gap 1 still stands, but it is narrower.** The iteration cap is probably not hidden for Alizadeh (30 = default, stated). The truncation length is probably the 20,000 default for anyone using the library, but this is unverified for both papers, and Zhang's own description (constant-size metadata) conflicts with it. The depth-0 prompt remains genuinely implementation-specific. Empirically the question is open: no budget × depth data exist.

### Runner cap of 12 vs library default 30
- Observed: every run (v1–v4) used `max_iterations=12`, and the current library shows the model "Turn i/12". Runs that hit the cap (default answer after 12 turns): v1 d1 3/6, d0 0/6; v2 d0 2/20, d1 1/20; v3 d0 1/20, d1 1/20; v4 (d0) 6/160. Runs whose final answer was an unexecuted ```repl block (mostly after the cap): v1 2, v2 3, v3 1, v4 6.
- Hypothesis: at 16K the cap binds in a minority of runs, so its average effect is probably small, but not zero: (a) capped runs might finish (or keep looping) with 30 turns; (b) the visible "Turn i/12" may change pacing at both depths, whereas the papers' library versions did not show the cap; (c) with a 32K window, more turns raise the overflow risk (v1 needle d0 overflowed after 6 turns of 10K-char prints). Whether the cap shifts d1 − d0 is untested (option G).

## Gap 3 — failure modes of small models (v1–v4, from saved trajectories)
Counts from `tools/gap3_failure_modes.py` (definitions in its docstring; output `outputs/gap3_failure_modes.txt`) [obs].

| Failure mode | v1 8B (6 runs/depth) | v2 8B (20/depth) | v3 4B (20/depth) | v4 4B d0 (160) |
|---|---|---|---|---|
| Searched for a nonexistent "Label:" string (runs) | d0 2, d1 2 | d0 5, d1 4 | d0 3, d1 1 | 1 |
| … "Label:" or "Answer:" (runs) | d0 3, d1 3 | d0 7, d1 6 | d0 3, d1 2 | 1 |
| Sub-calls whose prompt has the input but no classification instruction (prompts / runs) | 0 / 0 | 326 / 1 (14000021: bare questions, the sub-model answered them) | 1 / 1 | — |
| Sub-calls referring to data they do not contain ("wrong input") (prompts / runs) | 14 / 2 (needle 9, 14000046 5) | 0 / 0 | 1 / 1 (14000029: "Extract all lines … User ID 64959" without the context; the sub-model invented lines) | — |
| Verbose replies to instructed single-question classification prompts (replies / instructed prompts / runs) | 1 / 1 / 1 | 3 / 3 / 2 | 593 / 1034 / 1 (14000049: "The correct category for the question … is …") | — |
| Sub-calls attempted but not logged (failed) (calls / runs) | 0 | 448 / 1 (388-prompt batch hit the 300 s socket timeout, then retries) | 561 / 3 (cause not determined; one "Error:" string seen) | — |
| Depth-1 runs with any sub-call | 3/6 | 2/20 | 9/20 | — |
| Final answer = unexecuted ```repl block (runs) | d1 2 | d0 2, d1 1 | d0 1 | 6 |
| Ran out of turns / timeout / context overflow (runs) | 3 / 0 / 1 | 3 / 2 / 0 | 2 / 1 / 0 | 6 / 0 / 0 |
Caveats [obs]: the instruction/verbose detectors are regex heuristics checked by hand on samples; the "Label:" counts vary with sampling on a fixed configuration (0–3 runs), so differences between versions of ≤3 runs are not meaningful [hyp].

Minimal guardrail tests (design only; not recommended to run yet):
- Pick one failure mode and one runtime guardrail in the runner (no library edits), e.g. (1) sub-call format guard: wrap `llm_query(_batched)` to append "Reply with exactly one of: <labels>" when the prompt looks like a classification, and/or parse the reply to a label; (2) nonexistent-string guard: after each REPL block, if the code searched for a literal that occurs 0 times in `context`, append a one-line note to stdout; (3) missing-input guard: flag sub-call prompts that mention "the context/lines/text" but contain no context text; (4) batch guard: split batches above 20 prompts to avoid the 300 s socket timeout.
- Design: same 20 tasks, same model (4B, where sub-calls are frequent), depth 1, seeds 1–2, guard off vs on. Seeded runs are identical until the guard first fires, so each pair isolates the guard's effect. Primary outcome: the failure-mode count it targets; secondary: exact-correct count, turns, time. Size: 80 runs ≈ 2.5 h / 2.5 GPU-h at v3's 110 s/run (one guard); estimate only.

## rlm-minimal, unlogged sub-calls, and which gap-1 option first (2026-10-22; local only, no runs)

### rlm-minimal [obs]
- Cloned https://github.com/alexzhang13/rlm-minimal into `rlm-repro/rlm-minimal`, HEAD `973f8d4acf3af2c86dc170af91607bf8b0c4d0ea` (2026-01-06); full history, 8 commits (2025-10-16 → 2026-01-06), no tags. State at Zhang v1 (2025-12-31) = 2290f12 (2025-10-17); at Zhang v3 (2026-05-11) = 973f8d4. The only change between them outside the README is the example model order in `main.py` (gpt-5 root / gpt-5-nano sub). Truncation and cap code unchanged since db7605c (2025-10-16).

| Aspect | rlm-minimal (same at v1 and v3 dates) | main `rlm` library at Zhang v1 date (6f54d98) | main `rlm` at Zhang v3 date (03a1774) | Zhang et al. text |
|---|---|---|---|---|
| Stdout to root each turn | character cut at **100,000** chars + "..." (no count), `rlm/utils/utils.py:45,61-62`; code echoed back; variable names listed (values cut at 100 chars) | character cut at **20,000** chars + "... + [N chars...]"; code echoed | same 20,000 cut | v1: only "printing a few lines back to the root" and "truncated outputs"; v2/v3 §2: "Only (constant-size) metadata about stdout, like a short prefix and length" |
| Iteration cap | `max_iterations=20` default (`rlm_repl.py:26`); example `main.py` uses 10 | 30 | 30 | not stated for Table 1 |
| System prompt | long prompt, "You will only be able to see truncated outputs" (no number); `FINAL()`/`FINAL_VAR()`; per-turn "Think step-by-step … Your next action:" (no turn count) | same long prompt family, no number, no turn count | same | App. C (1a)/(2), no number |
| Sub-calls | `llm_query(prompt)` = one blocking plain LM call (`repl.py:169-171`, 300 s timeout), no batching, no recursion | `llm_query` + `llm_query_batched` (async, since 2025-12-27) | + `rlm_query`, shared async client (since 2026-01-04) | v1 App. B: "We implemented all sub-LM queries naively as blocking / sequential calls" |
| Depth-0 (no sub-call) prompt | none | none | none | App. C (2) |

Which implementation matches the paper's stdout description [obs]: **neither.** Both public implementations cut stdout by characters (100,000 or 20,000) and send the head of the output, not constant-size metadata. The "constant-size metadata" wording first appears in Zhang v2 (2026-01-28); v1 does not contain it, while v1 already contains the same Table-1 depth-0/1 numbers and costs (so the runs predate the wording). One small difference between versions: GPT-5 OOLONG depth 1 is 56.50 in v1/v2 and 56.0 in v3 (where 56.5 is listed for depth 2) [paper].

What this means [hyp]:
- For gap 1: the root's per-turn read budget in Zhang's Table 1 is not determined by any public source. Candidates: 100,000 chars (rlm-minimal, the blog-era code; its blocking sub-calls match v1 App. B), 20,000 chars (the main library at v1), or a constant-size summary (the v2/v3 text). The 5× difference between the two public cuts, and the gap between either cut and "constant-size metadata", is exactly the kind of hidden read-budget variable gap 1 is about. The iteration cap is likewise 20 (minimal) vs 30 (library) vs not stated.
- For comparability of v1–v4: our runs used the 2026-09 library (20,000-char cut, 12-turn cap shown as "Turn i/12", post-May depth-1 prompt, batched async sub-calls) and the paper's App. C(2) depth-0 prompt. They are comparable to "this library version" behaviour, not to a known Table-1 configuration; together with the model/length/task differences, only qualitative comparison with the paper is defensible.
- Not verifiable from public material: which implementation and commit produced Table 1 (Zhang) or the † replications (Alizadeh); the truncation length either used; Zhang's Table-1 iteration cap; Alizadeh's depth-0 prompt.

### Why 561 v3 sub-calls were not logged [obs, settled locally]
- vLLM's access log for v3 shows exactly 1,240 `POST /v1/chat/completions … 200` = 188 root calls + 1,051 logged sub-calls + 1 sanity check, and no non-200 responses. So the 561 unlogged calls never completed at the server. **[Corrected 2026-10-22 after replay R1: in R1, 1,303 of 1,679 failed calls (78%) were received by vLLM and then aborted, and 376 (22%) were never received; none of the failed calls completed. In v3, with `--disable-log-requests`, only completions (`200`) were visible.]**
- `LMHandler._handle_batched` runs each batched request in a fresh event loop (`asyncio.run`, `rlm/core/lm_handler.py:100`), while `OpenAIClient` keeps one `AsyncOpenAI` client (`rlm/clients/openai.py:83`) whose pooled keep-alive connections belong to the previous, closed loop. Failed prompts come back as `"Error: llm() call failed - Event loop is closed"`, and `_llm_query_batched` returns them as strings without logging them (`local_repl.py`), so the model just sees error strings in its result list.
- Local reproduction (`tools/check_batched_logging.py` against `tools/mock_openai.py` with `MOCK_KEEPALIVE=1`, i.e. HTTP/1.1 keep-alive like vLLM's server): 388 prompts in 20-prompt batches in one REPL block → 388 attempted, **188 errors, 200 logged**, all errors "Event loop is closed"; per-batch errors alternate 0,16,4,16,4,…,8. The same counts as v3 run 14000057 (388 attempted, 200 logged); see the round-2 sweep for how robust this is. With HTTP/1.0 (no keep-alive) the same check logs 388/388.
- v2 is different: vLLM served 389 more requests than were logged — the 388-prompt batch in 14000021 completed server-side, but the client socket timeout (300 s) had already expired; the remaining ~60 unlogged v2 calls never completed (no `200` line; whether vLLM received them is unknown because request logging was off; consistent with the same event-loop failure) [hyp for the 60].
- History [obs]: batched `asyncio.run` since 9695141 (2025-12-27); shared `AsyncOpenAI` since 35ff799 (2026-01-04). So the failure condition existed at the Alizadeh and Zhang-v3 dates, not at the Zhang-v1 date; whether it fired in their runs depends on their implementation and server keep-alive (unknown).
- Consequence [obs/hyp]: in v3, 561/1612 = 35% of depth-1 sub-calls silently failed (3 runs: 14000020, 14000049, 14000057). Depth-1 results that use `llm_query_batched` more than once are biased by a library bug, so any measured d1 − d0 from this library version is confounded until the bug is worked around (e.g. a runtime patch in the runner giving each batch its own async client). Depth 0 (v4) is unaffected.

### Which gap-1 option to run first (recommendation only; nothing run)
Constraints: ~15–20-point detectable effects with 20 tasks; at 16K the 2K/5K/20K cuts and the 12-turn cap rarely bind; depth-1 measurements currently hit the batching bug.
- F (truncation × depth): not first. At 16K only the unrealistic 500-char cut binds; depth 1 would be confounded by the batching bug.
- G (cap 12 vs 30 × depth): not first. The cap bound in ≤3/20 runs per configuration, so the possible effect is about at the detection floor; depth 1 is confounded by the bug.
- I (turn-cap visibility): not first. It acts on every turn, but needs depth 1 and a second runtime patch; confounded by the bug.
- **H (depth-0 prompt variant) is the one worth running first**, because (1) the depth-0 prompt acts on every depth-0 run, not only on runs that hit a limit, so it is the only knob with a chance of a ≥15-point effect at 16K; (2) it is the knob that is truly implementation-specific (no public library has one; Zhang's App. C(2); Alizadeh's unpublished); (3) it is depth-0 only, so it is unaffected by the batching bug, and with seeds 1–2 the v4 seeded 20K runs serve as paired controls; (4) it is the cheapest (~80 runs, ~1–1.2 GPU-h). Since depth 1 is unchanged, any shift in d0 shifts d1 − d0 by the same amount.
- Caveat [hyp]: a null result from H would mean "no effect ≥15–20 points detected", not "no effect". Before any option that measures depth 1 (F, G, I), the batching bug should be worked around in the runner and checked locally with the keep-alive mock.

## Unlogged sub-calls attributed, depth-1 re-evaluation, upstream check, Table-1 versions, option H (2026-10-22; local only)

### 1. The 561 unlogged v3 sub-calls, per run [obs]
| Run (v3 depth 1) | Sub-call pattern (from runner records + trajectory) | Attempted | Logged | Unlogged | Direct evidence in trajectory | Local replay (keep-alive mock, `tools/replay_batches.py`) | Verdict |
|---|---|---|---|---|---|---|---|
| 14000057 | turn 3: 20 `llm_query_batched` calls (19×20 + 8) in one block | 388 | 200 | **188** | none (results not printed) | 188 errors / 200 logged with fast latency (with or without a 5 s idle timeout); 178 with 0.2–6 s random latency | **count matched (188) in all 8 swept latency settings (0.05–1.0 s); see round-2 replay section** |
| 14000020 | turn 3: 1×20; turn 4: 1×20; turn 5: 19×20 + 8 | 428 | 238 (20, 19, 199) | **190** (0, 1, 189) | turn 4 output contains "Event loop is closed" once | with vLLM-like 5 s idle timeout, 0.3 s latency and 10 s between turns: 0 / 1 / 189 errors, 238 logged (same counts as observed); without the idle timeout: 0 / 16 / 192 | **count matched (0/1/189) whenever the gap between turns is ≥6 s; trajectory shows 9.6 s and 14.0 s; with a 3 s gap the replay gives 208 — see round-2 replay section** |
| 14000049 | turn 6: 19×20 + 8 batched; turn 7: 388 single `llm_query` (sync client) | 776 | 593 (205, 388) | **183** (183, 0) | turn 6 output contains "Event loop is closed" 3 times | 188 errors with fast latency; 182 with 0.2–6 s latency; turn 7 singles: 0 errors in all replays | **mechanism reproduced, count not pinned**: 188 under fixed or moderate latency, 182–185 only under an assumed wide latency spread (0.2–6 s); turn-7 single calls lose 0 in all replays — see round-2 replay section |
| Total | | 1612 | 1051 | **561** | | | |
- Mechanism [obs, code + replay]: `LMHandler._handle_batched` runs every batched request in a new event loop (`asyncio.run`, `rlm/core/lm_handler.py:100`); `OpenAIClient` keeps one `AsyncOpenAI` client (`rlm/clients/openai.py:83`); keep-alive connections opened in an earlier (now closed) loop are reused → "Event loop is closed" for those prompts; `_llm_query_batched` returns them as `"Error: llm() call failed - Event loop is closed"` strings and does not log them. vLLM 0.8.5 closes idle keep-alive connections after 5 s (`TIMEOUT_KEEP_ALIVE = 5`, `vllm/entrypoints/openai/api_server.py:97` at v0.8.5.post1), which is why the first batch of a new turn mostly survives. Single `llm_query` calls use the sync client and are unaffected.
- Server side [obs]: vLLM access log for v3 has exactly 1,240 `200` responses = 188 root + 1,051 logged + 1 sanity; 0 non-200. The failed calls never completed at the server. **[Corrected 2026-10-22 after replay R1: in R1, 1,303 of 1,679 failed calls (78%) were received by vLLM and then aborted, and 376 (22%) were never received; none of the failed calls completed. In v3, with `--disable-log-requests`, only completions (`200`) were visible.]**
- Undetermined: (a) the 183 for 14000049 — settle by a real-server replay (below) or, in future runs, by not passing `--disable-log-requests` so vLLM logs each received request; (b) v2 14000021: 448 unlogged = 388 (one 388-prompt batch; the client socket timed out at 300 s, `comms_utils.py:179`, but vLLM completed them: 389 extra `200`s, 1 of them unexplained) + 60 in turn 6 (39 batches of 10; no error text printed; consistent with the event-loop failure but not shown) — settle with a mock replay where the 388-batch exceeds 300 s, followed by the 39×10 sequence.
- Real-vLLM check (needs a GPU; described only, not run): start the same vLLM 0.8.5.post1 server with the 4B model on T4×2 (as in v3, but without `--disable-log-requests`), run `tools/replay_batches.py` against it with the three sequences above and `REPLAY_GAP` set to the observed turn times (e.g. 14000020: ~10 s between turns 3/4/5); expected 188 / 190 / ~183 errors, all "Event loop is closed", and server-side request counts equal to logged counts. **[Corrected 2026-10-22 after replay R1: in R1, 1,303 of 1,679 failed calls (78%) were received by vLLM and then aborted, and 376 (22%) were never received; none of the failed calls completed. In v3, with `--disable-log-requests`, only completions (`200`) were visible.]** Then repeat with the workaround (section 5) and expect 0 errors. ~10–15 min of GPU, ~0.25 GPU-h.

### 2. Re-evaluation of depth-1 results (v1–v3) given the bug and the 300 s timeout
Which runs are affected [obs]: v1 depth 1 used only single `llm_query` calls (sync client) → unaffected. v2: only 14000021 (388-batch client timeout + 60 unlogged); the other 19 depth-1 runs made no batched calls. v3: 14000020, 14000049, 14000057 (35% of all v3 depth-1 sub-calls failed silently); 14000013 made one batched call of size 1 (no failure); the other 16 made no batched calls. All depth-0 runs (v1–v4) made no served sub-calls → unaffected.

| Claim in LOG.md / chat | Status | Why |
|---|---|---|
| v3 4B depth-1 mean 29.5 (5/20 exact) | **Unknown** | error-affected runs: 14000020 (190 of 428 attempted sub-calls lost = 44%; turn 4: 1/20, turn 5: 189/388 = 49%), 14000049 (183/776 = 24%; its batched turn lost 183/388 = 47%, then turn 7 re-ran all 388 as single calls with 0 lost, and the run hit the 900 s timeout), 14000057 (188/388 = 48%). A fixed run would follow a different trajectory, so 29.5 is neither a lower nor an upper bound; the earlier "29.5–44.5" was only the maximum possible gain if each affected run went from its score to 1 with nothing else changing (corrected 2026-10-22). |
| v3 d1 − d0 = +4.5; paired 8/5/7 | **Unknown** | depends on the unknown depth-1 value above (earlier "+4.5 to +19.5" withdrawn) |
| v2 8B depth-1 mean 30.0 (6/20); d1 − d0 = +5.0; paired 5/6/9 | **Unknown** | error-affected run: 14000021 (448 of 776 attempted sub-calls lost = 58%; turn 4: 388/388 = 100%, the 300 s client socket timeout, although vLLM completed them; turn 6: 60/388 = 15%). The other 19 depth-1 runs made no batched calls. Earlier "30.0–35.0" was only a maximum possible gain (corrected 2026-10-22). |
| "4B scores almost the same as 8B" (depth 1) | **Withdrawn** for depth 1 (stands for depth 0: 25.0 vs 25.0) | depth-1 values unreliable |
| "Measured d1 − d0: v2 +5.0, v3 +4.5, within noise" (gap-1 table) | **Withdrawn** | depth-1 values unknown; no d1 − d0 claim is made |
| "Sub-calls now carry an instruction" (4B) | **Stands, narrowed** | describes the logged prompts (observed); the failed calls' prompts were not logged |
| "Answers stay wrong because per-question classification by a 4B sub-model is noisy" [hyp] | **Withdrawn** | in the 3 batched runs 48% (14000057: 188/388), 49% (14000020 turn 5: 189/388) and 47% (14000049 turn 6: 183/388) of classifications were error strings; the aggregate counts were computed on missing data, so classifier noise cannot be inferred |
| "Decomposition works mechanically" (chat) | **Withdrawn** | the batched pipeline silently lost about half of the items in those runs |
| 14000049: verbose replies; timed out at 1010 s | **Verbose replies stand** (logged replies); **timeout partly a downstream effect** | after the batch turn lost 183 items, turn 7 re-ran all 388 as sequential single calls (832 s) [obs] |
| v2 14000021: "Every prompt hit the 300 s socket timeout" | **Corrected** | the client timed out, but vLLM completed the 388 requests; plus 60 later failures |
| v3 sub-call token totals (90,546 in / 52,145 out) | **Lower bounds** | failed calls produced no tokens on the client side |
| Gap-3 table: "561/3 attempted but not logged (cause not determined)" | **Updated**: cause = event-loop bug (section 1) | |
| Option C rationale "(v3: 25.0 vs 29.5)" | **Withdrawn** | depth-1 value unreliable |
Still stands [obs]: all depth-0 results (v1–v4), all of v4 and its decision-rule verdicts, v1 depth-1 results, the v2 depth-1 runs other than 14000021, the v3 depth-1 runs other than the three listed, the "Label:"/"Answer:" counts (root behaviour), the logged-prompt observations (bare questions in v2 14000021, missing input in v3 14000029, verbose replies in v3 14000049), and the library-default / paper-version findings.

### 3. Upstream check (fetched 2026-10-22) [obs]
- `git fetch origin --tags` in `rlm-repro/rlm`: `origin/main` is still `d04208a` (2026-09-24, "Update README paper."); 0 commits after it. Tags: v1.0.0 (2026-01-12), v0.1.0, v0.1.1, v0.1.1a, v0.1.2 (2026-05-28), v0.1.3 (2026-06-25); none newer.
- So: **no upstream fix** for the batched-call / event-loop bug, and **no change** to the stdout truncation (20,000) or prompts since d04208a. Other branches and open pull requests were not inspected [not verified].

### 4. Zhang et al. Table 1 across versions [paper; parsed from the three PDFs]
- Rows: v1 "RLM" / "RLM (no sub-calls)" → v2 same labels → v3 "RLM (recursion depth=1)" / "(recursion depth=0)" plus new depth 2 and 3 rows; "Summary agent" (v1, v2) → "Compaction agent" (v3); v2 adds CodeAct (+ sub-calls) and a Qwen3-8B block (later Fig. 3a); v3 adds OpenCode and Claude Code. v1 reports two decimals, v2/v3 one decimal with "non-zero scores rounded to at least 0.1" (explains 0.04 → 0.1 and 0.01 → 0.1 in GPT-5 Base/Compaction OOLONG-Pairs).
- Every GPT-5 and Qwen3-Coder depth-0 and depth-1 value and cost is identical across v1, v2, v3 after rounding, **except one**: GPT-5 OOLONG depth 1 = 56.50 (v1), 56.5 (v2), 56.0 (v3), with the same cost $0.43 ± $0.85 in all three. v3's depth 2 row has OOLONG 56.5 with a different cost ($1.10 ± $3.25).
- What the text says: v1 limitations: the experiments use "recursion depth of one (i.e. sub-calls are LMs)"; v3 §3.2 defines depth 0 = no sub-calls, 1 = sub-calls to LMs, >1 = sub-calls to RLMs, "assume depth=1 if not stated". All three versions state that RLM(GPT-5) "outperform[s] the base model by 28.4%" on OOLONG: (56.5 − 44.0) / 44.0 = 28.4%, whereas 56.0 would give 27.3% — so v3's text matches 56.5 and its table says 56.0.
- Reading [hyp]: identical values and costs indicate the same runs relabelled (RLM → depth 1, no sub-calls → depth 0), consistent with the stated definitions; there is no sign of a changed depth definition. (The earlier sentence on the 56.5 → 56.0 change is superseded by "Table 1: two hypotheses" in the round-3 section.)

### 5. Option H — pre-registered design (not run)
**Scope:** H is a depth-0 sensitivity check: does the depth-0 score depend on which system prompt the depth-0 root gets? It is **not** a test of the recursion effect. Depth 1 is not run; any d0 shift Δ would shift d1 − d0 by −Δ only if depth 1 is unchanged, and current depth-1 data are partly bug-affected, so no d1 − d0 claim will be made from H.

| Item | Definition |
|---|---|
| Variant P (control) | the paper's Appendix C(2) "RLM with REPL (no sub-calls)" prompt, adapted to the `answer` dict (= `DEPTH0_SYSTEM_PROMPT` in `kernel/run_rlm.py`), `orchestrator=False`, sub-calls blocked. Existing data: v4 20K seed 1 (3/20), seed 2 (4/20); v3 depth 0 unseeded (5/20). Re-run seeds 1–2 in the same session as an in-session control (also checks cross-session determinism against v4). |
| Variant L (test) | the library's own default prompt at d04208a (`RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM`, i.e. exactly the depth-1 prompt, `orchestrator=True`), with `llm_query`, `llm_query_batched`, `rlm_query`, `rlm_query_batched` blocked by the runner stub (returns an error string, attempt recorded). |
| Fixed | Qwen3-4B-Instruct-2507, T4×2, vLLM 0.8.5.post1, same 20 tasks, depth 0, 20,000-char cut, `max_iterations=12`, root max_tokens 2048, temp 0.7 / top_p 0.8 / top_k 20, 900 s per task; task-major order |
| Seeds | 1 and 2 (per-request `seed`, as in v4) |
| Primary measure | exact-correct count /20 per run |
| Secondary | mean score; blocked sub-call attempts per run; turns; ran out of turns; timeouts; "Label:"/"Answer:" search runs |
| Noise reference | P runs at 20K: 3, 4, 5 of 20 (range 3–5, max gap 2) — plus the in-session P re-runs if they differ from v4 |
| Decision rule | L "changes depth-0 results" only if all hold: (1) both L seeds lie outside the P range on the same side (≤2 or ≥6 of 20 with the current range); (2) \|mean(L seeds) − mean(P runs)\| ≥ max(2 × max P gap, 3) = 4 tasks (20 points) with the current references; (3) two-sided sign test over tasks whose seed-averaged exactness differs between L and P (same seeds), p < 0.05 (≤5 changed tasks: impossible; 6 → 6/6; 8 → 8/8; 10 → 9/10; 12 → 10/12). Otherwise: "no depth-0 prompt effect of ≥20 points detected". |
| Interpretation limits | Minimum detectable effect ≈ 20 points with these references. Under L the model is told about sub-call tools it cannot use; blocked-call counts are reported so a "tool invited but unavailable" effect can be separated from a pure wording effect (an optional variant L− with the sub-call lines removed would isolate it; not part of the rule). |
| Size / cost (estimate) | L: 40 runs; P re-run: 40 runs; ~45 s/run (v3/v4 depth 0), possibly up to 1.5× under L → 60–90 min + 5 min setup ≈ 1.1–1.6 GPU-h (0.6–0.9 GPU-h without the P re-run) |

**Runner workaround for the batching bug** (needed before any depth-1 run; harmless at depth 0):
- Preferred, no patch: pass `default_headers={"Connection": "close"}` in `backend_kwargs` (and therefore `other_backend_kwargs`). `OpenAIClient` forwards extra kwargs to both `openai.OpenAI` and `openai.AsyncOpenAI` (`rlm/clients/openai.py:72-82`), so every request closes its connection and no pooled connection can outlive its event loop. Cost: one new TCP connection per request (local, negligible).
- Alternative runtime patch in the runner (if the header is not honoured): wrap `OpenAIClient.acompletion` so each call uses a short-lived `openai.AsyncOpenAI(...)` created inside the running loop (`async with`), copying the library's usage tracking; or replace `client.async_client` with a fresh client at the start of each batch.
- Also for v2-type failures: the 300 s client socket timeout for batched requests is hard-coded (`comms_utils.py:179/231`); a runner-side guard that splits batches above ~20 prompts keeps each request well under it.
- Local check before any GPU run (described, not run): (1) baseline — replay the three v3 sequences against `tools/mock_openai.py` with `MOCK_KEEPALIVE=1 MOCK_IDLE_TIMEOUT=5` and confirm 188 / 190 / ~183 errors (already observed above); (2) the same replays with the workaround (add the header via the replay tool's client kwargs) → expect 0 errors and logged = attempted in all blocks; (3) the 4-run mock dry run of `kernel/run_rlm.py` at depth 1 with a scripted 20-batch loop → logged sub-calls = attempted. Only then use it on Kaggle.

## Round-2 corrections and additions (2026-10-22; local only, no runs)

### Upstream tags, branches, issues/PRs [obs, fetched 2026-10-22]
- Tags (all lightweight, i.e. point directly at commits), by date: **v1.0.0** 2026-01-12 (18a9368) · v0.1.0 2026-02-07 (640ba36) · v0.1.1 2026-02-16 (bcb9b25) · v0.1.1a 2026-02-18 (beb0603) · v0.1.2 2026-05-28 (1ec7c6b) · **v0.1.3** 2026-06-25 (72d6940). Both earlier statements described this same list: by date, v1.0.0 is the oldest tag (despite its higher number) and v0.1.3 the newest; no tag is newer than 2026-06-25. PyPI `rlms` has 0.0.1a1 … 0.1.3 and no 1.0.0.
- Remote branches (all fetched): main (d04208a, 2026-09-24) plus fix_docker, alexzhang13-patch-1, training_harness, fix/dedupe-sub-client-instantiation, new_final_answer_format, ipython_docs, ipython_repl, bye_litellm, semaphore_batched_lms, alexzhang13-pi-openai-base-url, compaction, adapting_to_verifiers, tools_subtools, fix/broken-pipe-parallel-execution, docker_repl_load_context, alternative_backend_for_depths. Eight have commits not in main (1–5 each); none of them changes the per-batch `asyncio.run` or the shared `AsyncOpenAI` client (`git diff` of `rlm/core/lm_handler.py` / `rlm/clients/openai.py`).
- GitHub search (issues + PRs, open and closed) in alexzhang13/rlm for "Event loop is closed", "event loop", "keep-alive", "keepalive", "llm_query_batched", "batched", "asyncio", "AsyncOpenAI", "timed out", "semaphore": **no issue or PR reports the event-loop / keep-alive failure.** Related only by topic: #9 (merged 2026-01-04, "use async clients for acompletion" — introduced the shared async client), #131 (merged 2026-03-02, semaphore for batched sub-calls), #136 (open, parallel rlm subcalls with thread safety), #123 (closed, inner LLM calls missing usage tracking/response in logs — no event-loop mention), #159 (closed unmerged, single sub-client instantiation; mentions connection pools only as construction cost). Bodies and comments of #9, #123, #131, #136, #159 contain no "event loop"/"keep-alive"/"asyncio.run" text. No issue was opened.

### Option H: what P and L actually differ in [obs, from `kernel/run_rlm.py`, `rlm/utils/prompts.py` and the logged prompts of v4 20K s1 and v3 depth 1]
- Identical in both (not a difference): the metadata user message (including "Each sub-LLM call can handle roughly ~100k tokens at once"), the per-turn "Turn i/12:" message with the first-turn safeguard, the REPL namespace (`llm_query`, `llm_query_batched`, `rlm_query*`, `SHOW_VARS` exist in both; under H all sub-call functions are blocked), 20,000-char cut, 12-turn cap. Only the system prompt differs (3,362 vs 5,357 chars).

| Feature (system prompt) | P: paper App. C(2), adapted | L: library `RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM` |
|---|---|---|
| Framing | "You are tasked with answering a query with associated context … REPL … strongly encouraged to use" | "You are a Recursive Language Model (RLM) …" |
| Tools described | `context`, `print()`, `answer` dict | `context`, `llm_query` (~500K chars), `llm_query_batched`, `rlm_query(_batched)`, `SHOW_VARS`, `answer` dict (sub-call tools blocked under H) |
| Read-budget text | "You will only be able to see truncated outputs … to not overflow the context window" (no number) | "REPL outputs over ~20K characters are truncated … only `print(...)` output (stdout) is shown … a bare expression on the last line is silently discarded. Always wrap inspections in `print(...)`" |
| Strategy text | look through the entire context, chunk, keep buffers | probe the context first; plan in prose; one `repl` block per turn; do not set `ready` on turn 1 |
| Code examples | 2 (peek first 10,000 chars; keyword/regex search with buffers) | none |
| Orchestrator addendum | absent (`orchestrator=False`) | present: act as orchestrator, plan the decomposition, push long-context work into `llm_query`, ~100K chars per sub-prompt / ~20 prompts per batch, delegate, submit best inference before running out of turns |
| Turn display | none in the system prompt (both get "Turn i/12" as a user message) | same |

- **H compares one bundle of all these differences and cannot attribute an effect to any single feature.**
- At most two smaller one-feature variants (not run; 40 runs each = 20 tasks × seeds 1–2, ~45–60 s/run → ~30–45 min ≈ 0.5–0.8 GPU-h each, less if run in the same session as H):
  - **H1 = P + the read-budget sentence** (L's "REPL outputs over ~20K characters are truncated … always wrap inspections in print(...)" appended to P). Changes only what the root is told about its per-turn read budget — the feature closest to gap 1. Compare with P.
  - **H2 = L without the orchestrator addendum** (`orchestrator=False`, a library flag, no text edits). Removes only the sub-call orchestration block. Compare with L.

### Table 1, GPT-5 OOLONG depth 1 (56.5 in v1/v2, 56.0 in v3)
- The earlier reading "a table edit or transcription error, not a new run" is a **hypothesis**, not a finding.
- Evidence for it [paper]: the cost is identical in all three versions ($0.43 ± $0.85); the text in all three versions says RLM(GPT-5) beats the base model on OOLONG "by 28.4%", which equals (56.5 − 44.0)/44.0, while 56.0 gives 27.3%; v3's depth-2 row shows 56.5 (with a different cost).
- Evidence against it / for an alternative [paper]: v3 adds Figure 9 (absent in v1/v2), which shows RLM(GPT-5, depth 1) correct on 28 OOLONG tasks in every comparison row (7+21, 11+17, 6+22, 9+19, 8+20), i.e. 28/50 = 56.0%. For GPT-5, every other OOLONG cell in Table 1 also equals 2 × its Figure-9 correct count (base 22 → 44.0, no sub-calls 18 → 36.0, compaction 23 → 46.0, CodeAct+BM25 19 → 38.0, CodeAct+sub-calls 20 → 40.0; the small red segments are unlabeled and read as 1). v1/v2 state that OOLONG numeric answers get partial credit 0.75^|y−ŷ|, so 56.5 could be 28 correct + 0.25 partial credit and 56.0 the binary count; v3 no longer states the scoring rule. But Qwen3-Coder depth 0 is 43.5 in all versions while Figure 9 implies 22 correct (44.0), so v3's table still contains non-binary values.
- Superseded by "Table 1: two hypotheses" in the round-3 section below.

### Round-2: replay parameters and sensitivity (supersedes "exact" in section 1 above)
Provenance of the replay parameters [obs]:
| Parameter | Value used | Source | Independent of the counts? |
|---|---|---|---|
| Batch sizes and order, which turn each batch is in | e.g. 14000057: 19×20 + 8 in one block | runner `subcall_records` + per-turn logged counts in the trajectory | yes |
| Single vs batched calls (14000049 turn 7: 388 single calls) | single calls use the sync client | trajectory + library code | yes |
| Server keep-alive close | 5 s (`MOCK_IDLE_TIMEOUT=5`) | vLLM v0.8.5.post1 `api_server.py:97` `TIMEOUT_KEEP_ALIVE = 5` | yes |
| Client keep-alive expiry | 5 s (library default, not set by the mock) | openai 3.35.1 `DEFAULT_CONNECTION_LIMITS` (`keepalive_expiry=5.0`); same openai/httpx/httpcore/anyio versions locally and in the Kaggle `rlm-env` freeze | yes |
| Batch concurrency | 16 | library default `batch_max_concurrent=16` (`lm_handler.py:159`) | yes |
| Gap between turns (`REPLAY_GAP`) | 10 s originally; swept 3–14 s | trajectory: generation time before the batch turn ≈ 9.6 s (turn 4) and 14.0 s (turn 5) for 14000020 | partly (value read from the trajectory, but the original 10 s was chosen before reading it) |
| Per-request latency (`MOCK_DELAY`) | 0.3 s fixed originally; swept | mean only, inferred from block execution times: 14000057 11.5 s / 20 batches ≈ 0.3 s per 16-wide wave; 14000020 0.2–0.4 s; 14000049 93 s / 20 batches ≈ 2.3 s | mean: partly; distribution shape (spread): **tuned/assumed** |
| Mock server | Python `http.server` with HTTP/1.1 keep-alive and a socket idle timeout | stand-in for vLLM's uvicorn server | fidelity assumption |

All replay settings tried so far, rounds 1–3 [obs] (mock = `tools/mock_openai.py` with HTTP/1.1 keep-alive; "idle 5 s" = `MOCK_IDLE_TIMEOUT=5`; gap = pause between replayed turns):
| Run (real unlogged) | Setting | Replay unlogged |
|---|---|---|
| 14000057 (188) | no idle timeout, latency 0 s (`check_batched_logging.py`) and replay latency 0 s / 0.3 s (round 1) | 188, 188, 188 |
| | idle 5 s, latency 0.3 s fixed (round 1) | 188 |
| | idle 5 s, latency uniform 0.2–6 s (round 1) | **178** |
| | idle 5 s, latency 0.1 / 0.3 / 0.6 / 1.0 s fixed; uniform 0.1–0.5 and 0.05–1.0 s ×2 (round-2 sweep) | 188 in all 8 |
| | idle 5 s, latency 0.3 s, replay-kernel dry run (round 3) | 188 |
| | **spread over 14 settings** | **178–188** (13 × 188, 1 × 178) |
| 14000020 (0 / 1 / 189 = 190) | no idle timeout, no gap, latency 0 s and 0.3 s (round 1) | 0/16/192 = 208, 208 |
| | idle 5 s, gap 10 s, latency 0.3 s (round 1) | 0/1/189 = 190 |
| | idle 5 s, gap 10 s, latency uniform 0.2–6 s (round 1) | 0/1/185 = **186** |
| | idle 5 s, gap 3 s × latency 0.2 / 0.4 s (sweep) | 208, 208 |
| | idle 5 s, gap 6 / 10 / 14 s × latency 0.2 / 0.4 s; uniform 0.1–0.5 s at gap 10 s ×2 (sweep) | 190 in all 8 |
| | idle 5 s, gaps 9.6 s / 14.0 s from the trajectory, latency 0.3 s (round-3 dry run) | 190 |
| | **spread over 15 settings** | **186–208** (10 × 190, 4 × 208, 1 × 186; the 208s all have a gap < 5 s or no idle timeout) |
| 14000049 batched turn (183) | no idle timeout, latency 0 s and 0.3 s (round 1) | 188, 188 |
| | idle 5 s, latency 0.3 s fixed (round 1) | 188 |
| | idle 5 s, latency uniform 0.2–6 s (round 1) | **182** |
| | idle 5 s, latency 1.0 / 2.3 / 3.0 s fixed; uniform 0.5–4 s ×2 (sweep) | 188 in all 5 |
| | idle 5 s, latency uniform 0.2–6 s ×2 (sweep) | **185, 183** |
| | idle 5 s, latency 0.3 s, replay-kernel dry run (round 3) | 188 |
| | **spread over 12 settings** | **182–188** (9 × 188, 1 each of 182, 183, 185) |
| 14000049 single-call turn (0) | every setting | 0 |
What the evidence supports (replacing "exact" and "no tuned parameter"):
- 14000057: 188 in 13 of 14 settings — every setting with fixed latency or a spread up to 1 s, which brackets the ~0.3 s mean inferred for this run; with an assumed wide spread (uniform 0.2–6 s) the replay gives 178. So the observed 188 is reproduced under latencies consistent with the measured mean, but not under every setting.
- 14000020: 190 in 10 of the 11 settings where the pause between turns is ≥ 6 s with the 5 s keep-alive close (the 11th, under the wide 0.2–6 s latency spread, gave 186); 208 when the pause is shorter or connections never idle out. The trajectory's pauses (9.6 s, 14.0 s) fall in the ≥ 6 s range, so the observed count follows from independently evidenced parameters.
- 14000049: the mechanism is reproduced (errors only in the batched turn, none in the single-call turn); the batched-turn count is 188 in 9 of 12 settings and 182–185 only under the assumed wide latency spread. The real 183 is consistent with the latter, but the latency distribution is not measured, so the count is not pinned down.

Real-vLLM replay (described only, needs a GPU; not run):
1. New private Kaggle script kernel on T4×2 with internet: the same two locked venvs as v3 (`vllm==0.8.5.post1` env, rlms @ d04208a env), download `Qwen/Qwen3-4B-Instruct-2507`, start the server with the v3 arguments (`--dtype half --tensor-parallel-size 2 --max-model-len 32768 --gpu-memory-utilization 0.90 --seed 0`) but **without `--disable-log-requests`**, so every received request is logged.
2. Embed `tools/replay_batches.py`; use the real sub-call prompts: the logged prompts of the three runs plus the missing ones rebuilt from the same code (the model's prompt template applied to the task's 388 questions), with the v3 sub-call sampling (temp 0.7, top_p 0.8, top_k 20, max_tokens 1024, non-thinking), so latency and reply lengths match the real runs.
3. Replay each run's sequence with `REPLAY_GAP` = the generation times read from its trajectory (14000020: 9.6 s before turn 4, 14.0 s before turn 5), 3 repetitions each; record per-block attempted / errors / logged and count vLLM "Added request" lines per block.
4. Repeat once with the workaround (`default_headers={"Connection": "close"}`); expect 0 errors and requests received = attempted.
5. Expected without the workaround: ~188 / 190 / 182–188 errors, all "Event loop is closed", and requests received = logged. **[Corrected 2026-10-22 after replay R1: in R1, 1,303 of 1,679 failed calls (78%) were received by vLLM and then aborted, and 376 (22%) were never received; none of the failed calls completed. In v3, with `--disable-log-requests`, only completions (`200`) were visible.]**
Cost estimate: setup ~5 min (v3: 3.7 min); replays ~12 s (14000057), ~45 s (14000020), ~95 s (14000049) each → 3 reps + 1 workaround rep ≈ 10 min; total ~15–20 min ≈ **0.25–0.35 GPU-h**.

## Round-3 (2026-10-22; local only, no runs)

### Table 1: two hypotheses for GPT-5 OOLONG depth 1 (56.5 in v1/v2, 56.0 in v3)
No conclusion is drawn; both hypotheses remain open [paper unless marked].

| | (a) Transcription error / table edit in v3 (same value, mistyped or edited) | (b) The OOLONG score was computed differently in v3 (e.g. without partial credit) |
|---|---|---|
| For | Cost identical in v1/v2/v3 ($0.43 ± $0.85), so no sign of a new run. All three versions say RLM(GPT-5) beats the base model on OOLONG "by 28.4%" = (56.5 − 44.0)/44.0; with 56.0 it would be 27.3%. v3's depth-2 row shows 56.5, so the number could have been copied into the wrong row. | v1 (lines 214–215) and v2 (306–307) state that OOLONG numeric answers score 0.75^\|y−ŷ\| and other answers exact match; v3's OOLONG paragraph (301–304) gives no scoring rule. v3 adds Figure 9: RLM(GPT-5, depth 1) correct on 28 OOLONG tasks in every row → 28/50 = 56.0%. Every other GPT-5 OOLONG cell equals 2 × its Figure-9 correct count (base 22 → 44.0, no sub-calls 18 → 36.0, compaction 23 → 46.0, CodeAct+BM25 19 → 38.0, CodeAct+sub-calls 20 → 40.0; unlabeled red segments read as 1). Under v1/v2's partial credit, 56.5 = 28 correct + 0.25 partial credit is possible. |
| Against | Figure 9 (v3) implies exactly 56.0 for this cell, so 56.0 is not obviously a typo. | No other cell changed: Qwen3-Coder depth 0 is 43.5 in all versions although Figure 9 implies 22 correct (44.0), so v3's table still contains non-binary values; the 28.4% sentence was not updated; costs unchanged. |
| What would settle it | A statement of how v3's table scores OOLONG (none found in v3's text); per-task scores or trajectories for GPT-5 OOLONG depth 1 (not released, as far as found); an erratum or changelog (none found); or the evaluation code used for Table 1 (which code produced Table 1 is not stated; see the rlm-minimal section). | same |
Identical costs argue against a new run under either hypothesis [hyp].

### Option H1: what it changes and what it can tell
- H1 changes **what the model is told** about its read limit (P plus L's sentence: "REPL outputs over ~20K characters are truncated … only `print(...)` output is shown … a bare expression on the last line is silently discarded. Always wrap inspections in `print(...)`"). It does **not** change the actual limit, which stays 20,000 characters.
- At 16K the actual limit is never reached [obs]: stdout > 20,000 chars in 0 blocks of the v4 P 20K runs (max 1,617 and 2,222 chars), v3 depth 0 (max 10,049) and v3 depth 1 (max 5,001).
- The one behaviour the sentence targets is common [obs]: blocks ending in a bare expression (output silently discarded) are 27% (25/94) and 39% (37/94) of blocks in v4 P 20K seeds 1/2 (8/20 and 12/20 runs) and 10% (9/92) in v3 depth 0; but runs that already had the sentence (v3 depth 1, prompt L) still had 23% (25/109; 10/20 runs).
- Detection floor and likely result [hyp]: the pre-registered rule needs ≥ 4 tasks (20 points) of change against a reference whose own spread is 3–5/20, so H1's effect would have to reach about one in five tasks. The actual limit does not bind, and the sentence did not remove bare-expression blocks where it was present, so a large score effect is unlikely and **a null result is the most likely outcome**. The bare-expression rate and turns per run are measurable process outcomes that could still move.
- H1 can tell: whether telling the root about the read budget and the print rule changes the depth-0 score by ≥ 20 points at 16K, and whether it changes printing behaviour (bare-expression rate, chars printed per turn, turns).
- H1 cannot tell: the effect of the actual read limit (not varied, not reached); anything about long inputs where the limit binds; the recursion effect (depth 1 is not run, and depth-1 data are bug-affected); which read-budget setting the papers used. A null result means "no effect ≥ 20 points detected", not "no effect".

### Upstream #123 and #136 (full text and comments read via the GitHub REST API; nothing posted) [obs]
- #123 "Inner LLM calls missing usage tracking and response in logs" (issue, opened and closed 2026-02-25 within 4 minutes; author's only comment: "Filed on wrong repo by mistake. Closing immediately."). Symptom: sub-calls **are** present in the logs but with `answer: None` and `usage: {}`, and child-RLM usage is not propagated; it points at a `claude_cli` backend and a `delegation_tools.py` that are not in this repo. **Different symptom and cause**: our failed sub-calls are absent from the logs because they returned "Event loop is closed" errors, which are not logged by design.
- #136 "Make rlm subcalls parallel with thread safety and semaphore" (open PR, 2026-03-11; maintainer comments 2026-03-18 "pretty important to get in" and 2026-04-21 "Fix linting issues first, otherwise lgtm!"). It adds thread-pool parallelism for `rlm_query_batched` (child RLMs), a lock around `_pending_llm_calls` appends and a `_temp_cwd` fix; tests include "partial failure handling". It does not touch `llm_query_batched`, the shared `AsyncOpenAI` client or event loops. **Different cause** (thread-safety of child-RLM calls), though in the same area (tracking of sub-calls under concurrency).

### Kaggle plan: real-vLLM replay of the event-loop failure (prepared, NOT pushed; awaiting approval)
Files (created locally):
- `tools/build_replay_spec.py` → `kernel_replay/replay_spec.json` (294 KB): per run, the turns with sub-calls, the exact batch sizes from the runner records, the pause before each turn from the trajectory (14000020: 9.6 s before turn 4, 14.0 s before turn 5; 14000049: 13.2 s before turn 7), and prompts = each turn's logged prompts cycled to the attempted count (failed prompts were not logged). 14000049's 388 sequential single calls are cut to 40.
- `kernel_replay/replay_vllm_src.py` + `tools/build_replay_kernel.py` → `kernel_replay/replay_vllm.py` (single file, 48.8 KB, sha256 prefix `9385d7eb68fb56c6`; embeds `kernel/vllm-lock.txt`, `kernel/rlm-lock.txt` and the spec).
- `kernel_replay/kernel-metadata.json`: new private kernel `bnnguynhu/rlm-eventloop-replay`, script, GPU, internet, `NvidiaTeslaT4`.
What the kernel does: install the same two locked venvs as v3; download Qwen3-4B-Instruct-2507; start vLLM 0.8.5.post1 with v3's arguments **without** `--disable-log-requests` (plus `--max-log-len 80`); then, with the unmodified library (`OpenAIClient` + `LMHandler` + `LocalREPL`, v3 sub-call sampling), replay 14000057, 14000020, 14000049 three times (baseline), then once more each with `default_headers={"Connection": "close"}`. Per replayed turn it writes attempted / errors (by message) / logged / seconds and the number of vLLM per-request log lines ("Received request", "Added request", `POST … 200`; which of these v0.8.5 prints is unverified) to `replay_results.jsonl`.
Local dry run (worker mode against the keep-alive mock, idle 5 s, latency 0.3 s, 1 repetition) [obs]: baseline 188 / 0-1-189 / 188 (+ 0 in the 40 single calls); workaround pass 0 errors in every turn, logged = attempted (388/388).
Commands (after approval):
```
kaggle kernels push -p kernel_replay --accelerator NvidiaTeslaT4 --timeout 3600
kaggle kernels status bnnguynhu/rlm-eventloop-replay
kaggle kernels logs bnnguynhu/rlm-eventloop-replay > outputs/replay_kernel.log
kaggle kernels output bnnguynhu/rlm-eventloop-replay -p outputs/replay_v1 -o -q
```
Expected [hyp, from v3 and the local replays]:
| Run | Baseline errors (each of 3 reps) | Local replay spread | With `Connection: close` |
|---|---|---|---|
| 14000057 | 188 | 178–188 | 0 |
| 14000020 (turns 3/4/5) | 0 / 1 / 189 = 190 | 186–208 | 0 |
| 14000049 batched turn | about 183 | 182–188 | 0 |
| 14000049 single calls | 0 | 0 | 0 |
Plus: vLLM request lines per turn = logged calls in baseline (failed calls never reach the server) **[Corrected 2026-10-22 after replay R1: in R1, 1,303 of 1,679 failed calls (78%) were received by vLLM and then aborted, and 376 (22%) were never received; none of the failed calls completed. In v3, with `--disable-log-requests`, only completions (`200`) were visible.]**; = attempted with the workaround.
Cost estimate: setup 4–6 min (v3 3.7 min; v4 install alone 3.2 min); baseline replays ≈ 4 min per repetition (14000057 ≈ 12 s, 14000020 ≈ 35 s incl. pauses, 14000049 ≈ 93 s batched + 13 s pause + 40 single calls × ~2.1 s ≈ 85 s) × 3 ≈ 12 min; workaround pass ≈ 6 min (all prompts served, so 14000049's batched turn takes longer than in v3). Total ≈ 22–26 min ≈ **0.35–0.45 GPU-h**, slightly above the earlier 0.25–0.35 estimate, which did not count the 40 single calls per pass or the fully served workaround pass. Cutting the single calls to 10 would save ≈ 4 min (≈ 0.07 GPU-h). Cap: `--timeout 3600` (1 h).

## Final plan summary: real-vLLM replay (NOT pushed; awaiting approval; 2026-10-22)

**Files** (all under `rlm-repro/`; sha256 prefixes):
| File | Role | sha256 |
|---|---|---|
| `kernel_replay/replay_vllm.py` | the only file Kaggle uploads (`code_file`); self-contained, 48,811 bytes | `9385d7eb68fb56c6` |
| `kernel_replay/kernel-metadata.json` | kernel settings | `ba7beb02b812b1b6` |
| `kernel_replay/replay_vllm_src.py` | source template of the kernel (not uploaded) | `97167496fca681f5` |
| `kernel_replay/replay_spec.json` | replay spec embedded (zlib + base64) in the kernel (not uploaded separately) | `2152828c963fd72a` |
| `tools/build_replay_spec.py`, `tools/build_replay_kernel.py` | rebuild the spec from `outputs/v3` and assemble the kernel | — |
| `kernel/vllm-lock.txt`, `kernel/rlm-lock.txt` | the same lock files as v1–v4, embedded in the kernel | — |

**Commands** (after approval; one push):
```
kaggle kernels push -p kernel_replay --accelerator NvidiaTeslaT4 --timeout 3600
kaggle kernels status bnnguynhu/rlm-eventloop-replay
kaggle kernels logs bnnguynhu/rlm-eventloop-replay > outputs/replay_kernel.log
kaggle kernels output bnnguynhu/rlm-eventloop-replay -p outputs/replay_v1 -o -q
kaggle quota
```

**Kernel settings:** new private script kernel `bnnguynhu/rlm-eventloop-replay`; GPU on, `NvidiaTeslaT4` (T4 ×2, tensor parallel 2); internet on (pip and Hugging Face download); no datasets, models or kernels attached; `--timeout 3600` (= `KAGGLE_BUDGET_S`). Model `Qwen/Qwen3-4B-Instruct-2507`, fp16, `--max-model-len 32768`, `--gpu-memory-utilization 0.90`, `--seed 0` — the v3 server arguments, except per-request logging is ON (no `--disable-log-requests`, plus `--max-log-len 80`). Software: `vllm==0.8.5.post1`, torch 2.6.0, transformers 4.51.3 (server venv); `rlms` @ d04208a unmodified, openai 3.35.1, httpx 0.28.1 (client venv). Sub-call sampling as in v3: temperature 0.7, top_p 0.8, top_k 20, max_tokens 1024, non-thinking; no per-request seed (v3 had none). Library defaults: batch concurrency 16, client keep-alive expiry 5 s.

**Sequence:** baseline replays of 14000057, 14000020, 14000049, repeated 3 times; then one pass of each with `default_headers={"Connection": "close"}`. One row per replayed turn in `replay_results.jsonl`: attempted, errors (by message), logged, seconds, vLLM per-request log-line counts.

**Expected without the workaround, and acceptance range** (pre-registered; per repetition):
| Run / turn | v3 observed | Expected | Acceptance range (= spread of all local replays) |
|---|---|---|---|
| 14000057 turn 3 | 188 | 188 | 178–188 |
| 14000020 turns 3 / 4 / 5 | 0 / 1 / 189 (= 190) | 0 / 1 / 189 | total 186–208, turn 3 = 0 |
| 14000049 turn 6 (batched) | 183 | about 183 | 182–188 |
| 14000049 turn 7 (40 single calls) | 0 (of 388) | 0 | 0 |
Reading: **confirmed** if, in every repetition, all errors are "Event loop is closed", every count is inside its range, and vLLM's per-request lines equal the logged calls (failed calls never reach the server); **[Corrected 2026-10-22 after replay R1: in R1, 1,303 of 1,679 failed calls (78%) were received by vLLM and then aborted, and 376 (22%) were never received; none of the failed calls completed. In v3, with `--disable-log-requests`, only completions (`200`) were visible.]** **partly confirmed** if the errors are "Event loop is closed" but some counts fall outside the ranges; **not confirmed** if there are no errors or the errors are of another kind. If the vLLM log does not contain one of the counted patterns, the request check falls back to `POST … 200` lines.
**Expected with `Connection: close`:** 0 errors in every turn and logged = attempted (388 / 20 / 20 / 388 / 388 / 40), with vLLM request lines = attempted. Accepted only if all turns show 0 errors. (Local dry run against the keep-alive mock: exactly this.)

**Estimated cost:** setup 4–6 min + baseline ≈ 4 min × 3 + workaround pass ≈ 6 min → ≈ 22–26 min ≈ **0.35–0.45 GPU-h** (cap 1 h). Quota before push: 25.51 GPU-h remaining this week (2026-10-22).

**Compressed or changed compared with the original v3 runs:**
- Only the sub-call traffic is replayed: no root model calls, no task prompts, no scoring. The root's generation time between turns is replaced by a sleep of the measured length (14000020: 9.6 s before turn 4, 14.0 s before turn 5; 14000049: 13.2 s before turn 7), so the server is idle during the pauses (in v3 it was busy generating the root's next turn).
- Prompts: the logged prompts of each turn are reused in order and cycled to the attempted count; the prompts of the calls that failed in v3 were never logged, so they are approximated by the same turn's logged prompts. Batch sizes and order are exact (runner records).
- Batches within a turn are issued back to back by a fixed loop; the model's own code may have done small amounts of work between batches.
- 14000049 turn 7: 40 of the original 388 sequential single calls (819 s in v3).
- Three repetitions of each run plus a workaround pass (v3 ran each once, without the workaround).
- Per-request logging is on (small extra logging overhead).
- Fresh client, handler and REPL per replay; the library is used unmodified.

**Credentials kept out of the kernel:**
- The kernel needs none: the model is public (no Hugging Face token), the vLLM server is local inside the kernel and the client uses the placeholder `api_key="EMPTY"`; no Kaggle Secrets are used.
- The uploaded file was scanned on 2026-10-22: 0 matches for `KAGGLE_KEY`, `KAGGLE_API_TOKEN`, `KAGGLE_USERNAME`, `access_token`, `kaggle.json`, `hf_…`, `HF_TOKEN`, `sk-…`, `OPENAI_API_KEY`, `kaggle_secrets`, `UserSecretsClient`, `Authorization`.
- The Kaggle API token stays in `~/.kaggle/access_token` on this machine and is used only by the local `kaggle` CLI to push and fetch; it is never printed, logged, copied into `rlm-repro/` or committed. The kernel is private. Embedded prompts are OOLONG-synth questions (public dataset).

### Replay: approved 2026-10-22 with one change to the pre-registered ranges (recorded before the push)
- 14000020: **confirmed** range tightened to a total of **186–192** (turn 3 = 0); **193–208 = partly confirmed**; outside 186–208 or other error kinds as before. All other ranges, the workaround criterion, files, command and settings unchanged (`replay_vllm.py` sha256 `9385d7eb68fb56c6`, metadata `ba7beb02b812b1b6`). Max 1 push.

### Replay Kaggle run
| # | Time (local) | Command | Version / link | Outcome | GPU h |
|---|---|---|---|---|---|
| R1 | 2026-10-22 12:30:52 +07 | `kaggle kernels push -p kernel_replay --accelerator NvidiaTeslaT4 --timeout 3600` | v1, https://www.kaggle.com/code/bnnguynhu/rlm-eventloop-replay | COMPLETE ~12:55 +07; started immediately (05:30:58 UTC); all 24 replayed turns written | 0.40 (quota 4.49 → 4.89 h) |
- 2026-10-22 12:51 +07 [obs]: status RUNNING; `kaggle kernels logs` returned an empty log (1 byte) 20 min after the push, while GPU quota rose 4.49 → 4.84 h (≈ 21 min billed) — the kernel is running; the live log endpoint shows nothing (cause unknown; v1–v4 logs were visible while running).

### Replay R1 results (2026-10-22) [obs unless marked]
Outputs: `outputs/replay_v1/` (`replay_results.jsonl`, `vllm.log` 4.1 MB, `timings.json`, `env.json`, freezes); kernel log `outputs/replay_kernel.log` (only available after completion; the live log endpoint returned nothing while running). Environment as planned: T4 ×2, vllm 0.8.5.post1, torch 2.6.0, transformers 4.51.3; client openai 3.35.1, httpx 0.28.1, rlms @ d04208a.

Time: install 214.0 s, download 29.4 s, vLLM start 125.0 s, replay 1,056.8 s; session 1,425.5 s = 23.8 min → **0.40 GPU-h** (estimate 22–26 min, 0.35–0.45 GPU-h).

Per turn (aborted = vLLM "Received request" lines − completed `200` lines in that turn's window; never received = errors − aborted):
| Run / turn | Rep | Workaround | Attempted | Errors | Logged | vLLM received | Completed (200) | Aborted | Never received | Stderr traceback |
|---|---|---|---|---|---|---|---|---|---|---|
| 14000057 t3 | 1 / 2 / 3 | no | 388 | 188 / 188 / 188 | 200 / 200 / 200 | 339 / 338 / 343 | 200 / 200 / 200 | 139 / 138 / 143 | 49 / 50 / 45 | no / yes / yes |
| 14000020 t3 | 1 / 2 / 3 | no | 20 | 0 / 0 / 0 | 20 | 20 | 20 | 0 | 0 | no |
| 14000020 t4 | 1 / 2 / 3 | no | 20 | 1 / 1 / 1 | 19 | 19 | 19 | 0 | 1 | no |
| 14000020 t5 | 1 / 2 / 3 | no | 388 | 189 / 189 / 189 | 199 | 338 / 341 / 346 | 199 | 139 / 142 / 147 | 50 / 47 / 42 | no |
| 14000049 t6 | 1 / 2 / 3 | no | 388 | 183 / 175 / 187 | 205 / 213 / 201 | 336 / 349 / 348 | 205 / 213 / 201 | 131 / 136 / 147 | 52 / 39 / 40 | yes / yes / yes |
| 14000049 t7 (single calls) | 1 / 2 / 3 | no | 40 | 0 / 0 / 0 | 40 | 40 | 40 | 0 | 0 | no |
| all six turns | – | **yes** (`Connection: close`) | 388, 20, 20, 388, 388, 40 | **0** in every turn | = attempted | = attempted | = attempted | 0 | 0 | yes in 1 turn (14000020 t5) |
- Every baseline error message is "Error: llm() call failed - Event loop is closed" (1,679 errors).
- Whole vLLM log: 4,600 "Received request" = 3,297 `200` + 1,303 "Aborted request"; 0 non-200 responses; the workaround pass had no aborts, so all 1,303 aborts belong to the baseline: of 1,679 failed calls, 1,303 (78%) reached vLLM and were aborted, 376 (22%) were never received. The per-turn split above sums to 1,262 aborted / 417 never received: 41 request lines fell outside the per-turn counting windows (the counter skips log lines written during the pauses), so the per-turn split is approximate; the whole-log totals are exact.
- Completed (`200`) lines equal logged calls in every turn (24/24).

Against the pre-registered criteria:
| Run | Error kind | Count vs range | vLLM per-request lines = logged? | Verdict under the pre-registered rule |
|---|---|---|---|---|
| 14000057 | all "Event loop is closed" | 188 / 188 / 188 in 178–188 ✔ | **no** (received 338–343 vs logged 200); completed = logged ✔ | counts confirmed; server-side criterion not met |
| 14000020 | all "Event loop is closed" | 190 / 190 / 190 in the tightened 186–192 ✔; turn 3 = 0 ✔ | **no** (received 338–346 vs logged 199 in turn 5); completed = logged ✔ | counts confirmed; server-side criterion not met |
| 14000049 batched | all "Event loop is closed" | 183 ✔, **175 ✘ (below 182–188)**, 187 ✔ | **no** (received 336–349 vs logged 201–213); completed = logged ✔ | partly confirmed (1 of 3 counts outside range); server-side criterion not met |
| 14000049 single calls | – | 0 / 0 / 0 ✔ | yes (40 = 40) | confirmed |
| Workaround (all) | – | 0 errors in all 6 turns, logged = attempted ✔ | yes (received = completed = attempted, no aborts) ✔ | accepted |
The rule's "confirmed" required all three conditions; because the per-request condition failed for every failing turn, no run with errors meets the full "confirmed" definition. The rule did not define a category for that case; it is reported as above rather than relabelled.

What this confirms [obs]:
- On a real vLLM 0.8.5.post1 server with the same client stack and the unmodified library, replaying v3's sub-call sequences produces "Event loop is closed" failures in the same pattern as v3: 14000057 188 (v3 188), 14000020 0/1/189 (v3 0/1/189), 14000049 175–187 (v3 183), single calls 0 (v3 0).
- The failed calls are never completed by the server (completed = logged in every turn), matching v3's access log.
- `default_headers={"Connection": "close"}` removes the failures in this replay (0 of 1,244 calls failed; no aborts).
What it does not confirm / corrects:
- The earlier statement "the failed calls never reached the server" was **wrong**: in this replay 78% of the failed calls were received by vLLM and then aborted; only 22% never arrived. In v3 (with `--disable-log-requests`) only completions were visible, which is why the earlier reading over-stated it.
- 14000049's count varies between repetitions (175–187), consistent with its slower turns letting some connections expire [hyp]; one value fell outside the pre-registered range.
- Even with the workaround, 1 of 6 turns printed an asyncio traceback ending in "RuntimeError: Event loop is closed" to stderr (no failed calls). In a real RLM run that stderr would be shown to the root model in its REPL output and counted as an error turn by the library (`format_execution_result` includes stderr; `_check_iteration_limits` treats stderr as an error) [hyp, from code].
- Nothing about task scores: fixed depth-1 runs would take different trajectories; no d1 − d0 claim follows. v2's 300 s client timeout and its 60 later losses were not replayed. Prompts of the failed v3 calls were approximated; root generation was replaced by sleeps; 14000049 turn 7 used 40 of 388 single calls.

## Hand-off round 2 (2026-10-22; local only, no runs)
- "Never reached the server" statements corrected in place (LOG.md lines 470, 473, 495, 497, 629, 677, 712; pre-registered predictions kept verbatim with a dated correction note) and HANDOFF.md line 20: in replay R1, 1,303 of 1,679 failed calls (78%) were received by vLLM and aborted, 376 (22%) never received; none completed.
- Revisions pinned [obs, HF API]: Qwen3-8B `b968826d9c46dd6066d109eabc6255188de91218`; Qwen3-4B-Instruct-2507 `cdbee75f17c01a7cc42f958dc650907174af0554`; oolong-synth `f0d59eaf0febf130664cfceb710436c8e3216b2b` (v1, v2) / `81d2f8d9349f6ff329d695f9be494051e9f05cb9` (v3, v4; README-only change adding `license: mit`), shard LFS sha256 `ad294595113adc6c2bb7bbe5ef696ebddc8f32c045d7b7e4f7fd595a7f424a67` identical in both.
- Dataset text in outputs [obs]: OOLONG trajectories contain 776 of 3,411 distinct context lines; `replay_spec.json` 417 questions; `tools/oolong_val_meta.json` all 1,300 validation questions with gold answers. License MIT (card); upstream source terms unverified. Recommendation: private repo; trajectories outside git (HANDOFF.md §8).
- `BACKUP_MANIFEST.txt` created (sha256 of 341+ authored/Kaggle-produced files); archive command in HANDOFF.md §10 (not run).
- HANDOFF.md next steps now state what A and B do and do not test about gap 1, and that the `Connection: close` stderr traceback must be resolved before any depth-1 re-run.

## Restructure: path changes (2026-10-26; no runs)
Entries above this section are kept verbatim; their paths refer to the old layout. The folder `rlm-repro/` became `experiments/rlm-repro/` inside a new git repository at the project root (`git init -b main`, no remote). Paths inside the folder (`outputs/…`, `kernel/…`, `tools/…`, `compare.py`) are unchanged relative to it, so the commands above still work when run from `experiments/rlm-repro/`. [obs]

| Old path | New path |
|---|---|
| `rlm-repro/LOG.md`, `HANDOFF.md`, `BACKUP_MANIFEST.txt`, `compare.py` | `experiments/rlm-repro/` (same names) |
| `rlm-repro/kernel/`, `kernel_replay/`, `tools/`, `outputs/` | `experiments/rlm-repro/` (same names) |
| `rlm-repro/rlm/` (clone at d04208a) | `third_party/rlm/` (git-ignored) |
| `rlm-repro/rlm-minimal/` (clone at 973f8d4) | `third_party/rlm-minimal/` (git-ignored) |
| `rlm-repro/.venv/` | not moved (absolute paths); left in the git-ignored legacy folder `rlm-repro/` with `__pycache__/`. A new `.venv` was built at `experiments/rlm-repro/.venv` |

- Checks [obs]: `sha256sum -c BACKUP_MANIFEST.txt` (the 2026-10-22 manifest) gave 342 OK before the moves (in `rlm-repro/`) and 342 OK after (in `experiments/rlm-repro/`). Both clones: HEAD unchanged (`d04208afbad29ca675ab13478c40ee8bebc84bfe`, `973f8d4acf3af2c86dc170af91607bf8b0c4d0ea`), `git status` empty.
- New files [obs]: `BACKUP_MANIFEST-2026-10-22.txt` (byte-identical copy of the original manifest, sha256 `7b1e0ae67ea07486`); `local-env-lock.txt` (`uv pip freeze` of the old `.venv`, 83 packages; its one local entry, `rlms @ file://<home>/…/rlm-repro/rlm`, was replaced by `rlms @ git+https://github.com/alexzhang13/rlm@d04208afbad29ca675ab13478c40ee8bebc84bfe`). The new `.venv` was installed offline from the uv cache with these pins plus `../../third_party/rlm`; its freeze equals the old one except for the local path of the rlms line. The install refreshed the clone's upstream-ignored `rlms.egg-info/`; tracked files unchanged.
- `BACKUP_MANIFEST.txt` regenerated after editing HANDOFF.md and this file (now also lists the two new files). Files with verbatim OOLONG text (HANDOFF.md §8) are git-ignored and are not committed (decision in `docs/decision-log.md` at the repository root).

## Correction: backup archive (2026-10-26)
- The hand-off round 2 entry above says the archive command was "not run", and HANDOFF.md §10 said "no archive was created". Both are outdated: `rlm-repro-backup-2026-10-22.tar.gz` exists (188,120,994 bytes, 2026-10-22 16:20 +07, sha256 `948b04b02d48681510487700790f2a36478fc810025d16f66b3d08b3f325cede`) at the project root, plus an identical copy (same sha256) one folder up. [obs]
- `tar -tzf` lists **343 entries = 342 manifest entries + `BACKUP_MANIFEST.txt`**; the list equals the manifest's path list, and the archived `BACKUP_MANIFEST.txt` is byte-identical to the 2026-10-22 manifest. [obs]
- The same entry says the manifest covers "341+" files; the exact count is 342. [obs]

## Power / MDE analysis at 16K (2026-10-26; offline, 0 GPU-h, no runs)
- `tools/power_mde.py` (standard library only; RNG seed 20261026; 2,000 simulations per cell; 999 permutations for the mean-score test). Inputs: only the run/task/config/seed/score columns of `outputs/v2–v4/metrics.csv` and count fields of `tools/oolong_val_meta.json`. Report: `results/power-mde-16k.md` (repository root); table: `results/tables/power_mde_16k.csv`. [obs]
- Checks [obs]: aggregates of v2 d0, v3 d0 and all 8 v4 configurations match `results/tables/configurations_v1_v4.csv` and this log (0 mismatches). v4 2000:1, 5000:1, 5000:2 are score-identical to the same-seed 20K run on 20/20 tasks (2000:2 18/20; 500: 13/20, 15/20). Independent replicates of the 4B 20K depth-0 configuration: 3 (v3 d0 unseeded; v4 20000:1, 20000:2). The 20 tasks use 2 context windows (9 + 11); trec_coarse at 16K has 50 tasks in 2 windows (25 + 25), so at most 30 extra tasks exist.
- Heterogeneity [obs]: over the 3 replicates, 12 tasks never fully correct, 1 always, 7 mixed; failure scores ≈ 0 (pooled mean 0.001), so mean score carries no extra information.
- Model [hyp]: task success probability from a beta-binomial fit (a = 0.544, b = 2.175, mean 0.20); uniform log-odds shift; runs independent given p_i (accurate for option H, whose arms differ from turn 1; conservative only for knobs that bind late, e.g. truncation). Depth-1 noise assumed equal to depth 0, sensitivity 1.5× (τ = 1.39). Window resampling with 2 windows is not informative.
- MDE at 80% power, two-sided 0.05, fully-correct points [hyp: model-based]: D1 (two depth-0 arms) 20 × 2: 32.1 under the pre-registered rule, 29.1 with an exact paired permutation test (1.07–1.10 GPU-h); 40 × 4: 13.0 (4.13–4.20 GPU-h). The pre-registered rule cannot go below about 25 points at any size (fixed 20-point threshold). D2 (knob at both depths, difference of differences; options F/G) 20 × 2: 37.8 (3.58–3.64 GPU-h; 41.2 at 1.5× depth-1 variance); ≤ 20 points needs 40 × 4 (18.0; 14.11–14.28 GPU-h) or 50 × 4 (16.1; 17.62–17.82 GPU-h).
- False-positive rates [obs, simulation]: pre-registered rule 0.000–0.001, exact tests 0.014–0.048; mean-score permutation test 0.040–0.061, with most excesses over 0.05 within about 1–2 Monte Carlo SE (≈ 0.005).
- Pre-registered verdicts: option H is inadequate as planned (D1 at 20 × 2 > 25 points); the Δ part of Gap 1 for knobs acting at both depths (truncation, iteration cap) is not testable at 16K within 5 GPU-h. Scope [hyp]: the phase1 §9b design (H + Step A, depth 1 shared) gives Δ_P − Δ_L = d0(L) − d0(P), statistically a D1 design; at 40 × 4 its MDE is 13.0 points (4.13–4.20 GPU-h for the depth-0 runs, before arm L's possible 1.5× slowdown).

## Depth-1 prerequisites in the runner (2026-10-26; local only, 0 GPU-h, no runs)
- v4 runner preserved [obs]: `kernel/run_rlm.py` had sha256 prefix `b3fc27182f04a9a5` (as in HANDOFF.md §6); copied unchanged to `outputs/v4/run_rlm_v4.py` (same convention as `run_rlm_v2.py`, `run_rlm_v3.py`).
- Runner changes (runtime patches only; library unchanged) [obs]: (R5) `default_headers={"Connection": "close"}` in `backend_kwargs`; (R6) `llm_query_batched` calls above 20 prompts sent as consecutive chunks of at most 20, results in input order; (R8) per-request `seed` also in `sub_sampling_args`; per-run `subcalls_completed` / `subcalls_failed` (any "Error:" return counts as failed) next to `subcalls_attempted`; per-run `iters_with_stderr` (library error turns), `iters_with_eventloop_traceback`, `blocks_with_eventloop_traceback`; vLLM started without `--disable-log-requests`, with `--max-log-len 80`. Switch: `--unpatched` / `RLM_DEPTH1_PATCHES=0` / `DEPTH1_PATCHES` turn off the first two items (positive control); seeds, counting and request logging stay on. New sha256 prefix of `kernel/run_rlm.py`: `2bfb9ba48fb087e8`. `SWEEP_CONFIGS`, `SWEEP_DEPTHS` and `KAGGLE_BUDGET_S` still hold the v4 values and must be set before any push.
- Mock extensions [obs]: `tools/mock_openai.py` (sha256 prefix `7739e2bf7d789b66`) gained `MOCK_SCRIPT=batched` (two root turns of `llm_query_batched` calls: 20, 20, 45, 20 and 20, 30 prompts, with an order check), `MOCK_ECHO=1` (sub reply echoes the prompt) and `MOCK_LOG` (per request: root/sub, seed, Connection header). Default behaviour unchanged; a depth-0/depth-1 dry run on the default script gave the same pattern as the 2026-10-19 dry run (depth 0: 1 attempt blocked; depth 1: 1 completed and logged).
- Mirrored sub-call client [obs]: with only `sub_sampling_args` given, `RLM.other_backend_kwargs[0]` contains the header and the seed, and both the sync and async OpenAI clients built from it carry `Connection: close`; the mock server received `Connection: close` on every sub-call request (and `keep-alive` under `--unpatched`).
- Mock tests (keep-alive, `MOCK_IDLE_TIMEOUT=5`, needle task = generated text, depth 1, seed 1, 155 sub-calls per run) [obs]: positive control (`--unpatched`, 10 runs, latency 0 and 0.05–0.3 s): attempted 775 + 775, completed = logged 495 + 495, failed 280 + 280 (56 per run in every run, all "Error:" strings); the server received all 1,550 requests. Patched (40 runs, same two latency settings): attempted 6,200, completed = logged 6,200, 0 failed, results in order in every batched turn, chunks [20, 20, 5] and [20, 10], seed 1 on every root and sub request.
- Stderr traceback (R4) [obs]: 0 "RuntimeError: Event loop is closed" tracebacks in REPLResult.stderr in 40 patched runs (120 turns, 80 batched) and 0 in 10 unpatched runs; 0 library error turns. The mock does not reproduce what replay R1 showed on real vLLM (1 of 6 workaround turns, lines 754 and 776; 5 of 15 baseline batched turns, counted from the "Stderr traceback" column of the R1 table, lines 748-752: 14000057 t3 no/yes/yes and 14000049 t6 yes/yes/yes, the 14000020 turns no, i.e. 5 batched turns x 3 repetitions = 15, single-call turn 14000049 t7 excluded), so its frequency on real vLLM is not measured [not verified]. A filter-or-accept rule is proposed, not adopted (decision: project lead and mentor).
- Privacy consequence [hyp]: with request logging on, future `outputs/vN/vllm_*.log` files will contain prompt prefixes (dataset text) and must not be committed; the current `.gitignore` covers only `outputs/replay_v1/vllm.log`.

## Gap 1 citation search recorded (2026-10-26; no runs, 0 GPU-h)
- Search by the project lead with a paper-reading agent; results copied from the agent's final section into `docs/reading-list.md` ("Gap 1 citation search", repository root; Markdown fix only: a blank line ending the list). Search input: `docs/recursive_language_models_cited_by.txt` (Google Scholar "Cited by" title list, 140 lines). [doc]
- Sources [doc]: Semantic Scholar citers of arXiv:2512.24601 (101 unique) and of arXiv:2603.15653 (+2 not in that list); Google Scholar "Cited by": 140 of 146 listed citations collected and screened (58 title-only; 6 not retrievable; line 140 a malformed record, excluded); 4 web queries. 180 unique papers: 0 PRE-EMPTS, 1 PARTIAL, 2 unresolved, 177 RELATED (25 tabulated, 152 cite-only); 22 irrelevant query hits.
- Verdict [doc]: partial overlap found. The only PARTIAL entry is SRLM (Alizadeh et al. 2026, arXiv:2603.15653), the paper that motivated Gap 1. Novelty is not claimed; no pre-emption was found in the sources searched. G0 of the draft go/stop rules: partial overlap + 2 unresolved → continue.
- Unresolved, possible PARTIAL [not verified]: Tripathi 2026, "Async Budgeted Sandbox Runtime for Recursive Language Models" (AIAI 2026, IFIP AICT 793, DOI 10.1007/978-3-032-30801-6_3; full text paywalled, to be read later; also relevant to R4); "Optimal Context Stopping for Large Language Models" (OpenReview UtS1BwTilq; agent blocked by a bot check; the project lead can download it). Listed in `docs/open-issues.md` §8 and roadmap R10a.
- Files changed: `docs/reading-list.md` (section appended; R1 status done), `docs/open-issues.md` (§8), `docs/roadmap.md` (R1 done, R10a added), "citation search pending" statements replaced in `CLAUDE.md`, `README.md`, `docs/research-gap.md`, `docs/gap1-rationale.md`, `docs/phase1-evidence-plan.md`, `docs/gap1-go-stop-rules.md` (DRAFT; G0 outcome recorded), `results/README.md`, `results/power-mde-16k.md`. Deleted with the project lead's approval: `AGENTS.md` (untracked, byte-identical copy of `CLAUDE.md`) and the temporary input `docs/citation-search-section.md` after its content was verified in `docs/reading-list.md`.

## Option H prepared and pre-registered (2026-10-26; local only, 0 GPU-h, no runs)
- Pre-registration [doc]: `docs/gap1-go-stop-rules.md` G1 and G2 APPROVED for option H by the project lead (mentor review pending): exact two-sided paired sign-flip permutation test on per-task seed-averaged fully correct (L − P), α = 0.05, 40 tasks × 4 seeds, mean score secondary; G2 is the single confirmatory test of Gap 1 at 16K. G3, G4 and the STOP RULE stay PROPOSED (to be frozen before Step A). Notes added to `docs/phase1-evidence-plan.md` §3, §4, §8 and `docs/roadmap.md` R11 that option H's test and size are superseded. The commit that adds this entry is the pre-registration time; no option H run precedes it.
- Tasks [obs]: the 30 trec_coarse 16K validation tasks not in OOLONG_IDS (all 50 in shard validation-00003, 2 context windows); `random.Random(20261026).sample(sorted remaining, 20)` → 20 new tasks; the other 10 held out for Phase 2. Ids only in `tools/oolong_pick_v5.json`. Answer types: 40 tasks COMPARISON 21, NUMERIC 12, LABEL 4, USER 3 (windows 20 + 20); held-out 10: COMPARISON 6, LABEL 2, NUMERIC 2 (windows 5 + 5).
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `cc930a44cac70a42`; runtime patches only): `--arms P,L` at depth 0 (P = `DEPTH0_SYSTEM_PROMPT`, `orchestrator=False`; L = library default prompt with `orchestrator=True`, sub-calls blocked as before); `TASK_SETS` "v2" (20) / "h40" (+ `OOLONG_IDS_V5_NEW`); `--task-range`; run ids `<task>_d0_L<limit>_s<seed>_<arm>`; order task-major, per task and seed P then L; resume: run ids already in `results.jsonl` or in earlier sessions' files (`--resume-glob`, default `/kaggle/input/*/results.jsonl`; rows copied with `resumed_from`) are skipped, `skipped_budget` runs are re-run. Bootstrap configured for option H: `SWEEP_CONFIGS = "20000:1,20000:2,20000:3,20000:4"`, `SWEEP_DEPTHS = "0"`, `SWEEP_ARMS = "P,L"`, `TASK_SET = "h40"`, `KAGGLE_BUDGET_S = 10800`.
- Analysis [obs]: `tools/h_analysis.py` (sha256 prefix `16f84fc4b06f64e9`), written before any run. Dry run on v4 (`--arm-key trunc_limit --control 20000 --treat 500 --seeds 1,2`): fully correct 3, 4 (20K) vs 3, 3 (500); seed-averaged 17.5 vs 15.0 points; tasks up 2 / down 3 / tied 15; exact p = 1.0, not detected; mean score −2.0 points, Monte Carlo p = 0.82. Matches "Decision rule outcome" and "v4 review and corrections" above.
- Mock dry run [obs] (`tools/mock_openai.py`, root log now also records the system-prompt hash and length): 2 tasks (one old, one new) × P, L × seed 1, depth 0: order P, L per task; system prompts 3,362 characters (P) and 5,357 (L), L identical to the depth-1 library prompt; 1 sub-call attempt per run, blocked and recorded, 0 sub-call requests at the server; seed 1 on every request; a rerun in the same output skipped all 4 runs (0 new requests); a second session resuming from the first session's `results.jsonl` copied 4 rows and sent 0 requests; with no budget left all 4 runs were written as `skipped_budget` and executed by the next pass.
- GPU estimate [hyp] (45 s per depth-0 run, `LOG.md:356`; arm L up to 1.5× slower, `LOG.md:543`): 320 runs = 14,400 s (4.00 h) without, 18,000 s (5.00 h) with the slowdown; 4.13–4.20 / 5.13–5.20 GPU-h with two setups. Session plan: two pushes with `--timeout 10800`; per session about 9,100 s of runs (the runner starts a run only if 900 + 120 s remain before its deadline), i.e. about 200 runs (about 160 with the slowdown) in session 1 and the rest in session 2, which attaches session 1's output via `kernel_sources` and resumes (mount path and self-attachment not verified); with the slowdown a short third session may be needed. Current quota not checked.

## Option H: session plan and exploratory measures (2026-10-26; before the push, 0 GPU-h)
- Session length [doc]: Kaggle's notebook documentation (https://www.kaggle.com/docs/notebooks, read 2026-10-26) states "12 hours execution time for CPU and GPU notebook sessions" (the repository's guide had "historically ~12 h on GPU", `kaggle-cli/KAGGLE_GPU_GUIDE.md:542`). The 320 runs need about 4.0 h (5.0 h if arm L is 1.5× slower), so **one session** suffices: `KAGGLE_BUDGET_S = 21600` and push `--timeout 21600` (6 h). Resume across sessions stays as the fallback. This is the only change to `kernel/run_rlm.py` since the pre-registration (c404924): one constant; new sha256 prefix `d38636dc29bcf5e3`. The confirmatory design, test, task set, seeds and `tools/h_analysis.py` are unchanged.
- Exploratory process measures, reported per arm and **not part of the confirmatory test** (fixed before the push; `tools/h_exploratory.py`, sha256 prefix `f9ce112d100a9620`): blocked sub-call attempts (sum, and runs with ≥ 1); turns per run (`iterations`); timeouts (status `TimeoutExceededError`); ran-out-of-turn runs (`ended_by` = `default_answer`); characters printed per turn (per run the mean over turns of the summed formatted block lengths before truncation, as in `compare.py`, then the mean over runs); mean wall-clock seconds per run; runs with a status other than ok. Reason [hyp]: arm L describes `llm_query` and related tools to the model, but they are blocked, so these measures help interpret any L − P difference (e.g. turns spent on blocked calls rather than on reading the context).

## Run v5 = option H (2026-10-26/27; Kaggle, pre-registered in c404924, session plan 880bfc0)
- Push [obs]: `kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 21600` at 2026-10-26 20:03:25 +07 → `bnnguynhu/rlm-feasibility` **version 5**; runner sha256 prefix `d38636dc29bcf5e3`. Quota before the push: 0.00 of 30 GPU-h (week ending 2026-10-31). Status polled every 10 min: RUNNING from 20:03, COMPLETE at the 01:04 +07 check.
- Session [obs, `outputs/v5/env.json`, `timings.json`]: started 13:03:31 UTC, finished 17:58:38 UTC, 17,706.5 s = 4.92 h; install 303.5 s, model download 39.0 s, vLLM start 115.0 s, sanity ok; worker 17,242.9 s (53.9 s per run). `kaggle quota` afterwards: **4.92 GPU-h used** (estimate 4.13–5.20).
- Completeness [obs]: 320 rows, 320 unique run ids, all status `ok`; P 160, L 160; seeds 1–4 × 80; 40 tasks × 8 runs; 0 missing, 0 `skipped_budget`, 0 errors. Outputs in `outputs/v5/` (208 MB; `results.jsonl`, trajectories and the vLLM request log are git-ignored; the 7 trackable files — env, timings, freezes, `rlm-feasibility.log`, `worker.log`, `outputs/v5_kernel.log` — contain no dataset text per `tools/scan_dataset_text.py`).
- Confirmatory test (G2) [obs; `tools/h_analysis.py` unchanged since c404924, sha256 prefix `16f84fc4b06f64e9`, run once on the complete data]: fully correct per seed P 11, 11, 11, 7 and L 17, 17, 16, 17 (of 40); seed-averaged P 25.0, L 41.9 points; **L − P = +16.9 points; tasks up 21, down 4, tied 15; exact two-sided p = 0.000328 → effect detected (p < 0.05).** Secondary, mean score: +16.6 points, Monte Carlo p = 0.000355 (SE 0.000042, 200,000 flips).
- Exploratory process measures [obs; `tools/h_exploratory.py`; not part of the test]: P — 0 blocked sub-call attempts, 4.64 turns per run, 0 timeouts, 6 ran-out-of-turn runs, 401.8 characters printed per turn, 46.2 s per run. L — 12,721 blocked attempts in 87 of 160 runs (median 14, max 801 per attempting run), 4.75 turns, 0 timeouts, 2 ran-out-of-turn runs, 998.8 characters printed per turn, 61.5 s per run (1.33× P).
- Further checks, not planned before the run [obs, exploratory]: (1) cross-session determinism: arm P seeds 1–2 on the 20 v2–v4 tasks are score-identical to v4's 20K seeds 1–2 on 20/20 tasks each (fully correct 3 and 4 in both), despite the runner changes of 2026-10-26; (2) the L − P difference appears in both task subsets: v2–v4 tasks P 22.5 / L 33.8 points (8 up, 3 down), new tasks P 27.5 / L 50.0 (13 up, 1 down); (3) in arm L, runs with blocked attempts were fully correct in 35/87 (40.2%) and runs without in 32/73 (43.8%).
- Reading [hyp]: under the pre-registered rule the prompt part of Gap 1 is supported **at this setting** (Qwen3-4B, depth 0, 16K, 20,000-character cut, 12-turn cap): the library's depth-1 prompt with sub-call tools blocked gives about 17 points more fully correct answers than the paper's depth-0 prompt. It does not show which prompt feature is responsible (L differs from P in framing, read-budget/print-rule text, strategy text, examples and the orchestrator block; `LOG.md:558-571`), anything at depth 1, or the truncation and cap parts of Gap 1. Next steps per `docs/gap1-go-stop-rules.md` G2 (H1, H2 to attribute) and the phase2 conditioning row "Depth-0 prompt (option H) moves scores" need the project lead's and the mentor's decision.

## Option H results recorded; second backup archive (2026-10-27; 0 GPU-h, no runs)
- Commit 4c2bee7 [obs]: LOG.md, HANDOFF.md and the manifest after run v5, plus the 7 trackable v5 files (env, timings, freezes, `rlm-feasibility.log`, `worker.log`, `outputs/v5_kernel.log`); `results.jsonl`, trajectories and the vLLM request log stay git-ignored.
- Results files [obs]: `results/v5-option-h.md` (aggregates only: design and pre-registration commits c404924 / 880bfc0, `h_analysis.py` output verbatim, exploratory measures, cross-session check, per-subset and per-context-window results); `results/README.md` and `results/tables/runs_summary.csv` extended with v5. `results/tables/build_tables.py` was not extended: it reads `outputs/v1–v4/metrics.csv` only, and no `metrics.csv` exists for v5 (`compare.py` groups by limit and seed, not by arm). Per context window (exploratory; 2 windows): window 1 P 20.0 / L 33.8 points (9 up, 3 down), window 2 P 30.0 / L 50.0 (12 up, 1 down). v5's dataset revision and shard hash were not recorded (download without revision) [not verified]; the model revision is assumed to be `cdbee75` [not verified].
- `docs/gap1-go-stop-rules.md` G2 [doc]: outcome recorded as DETECTED (+16.9 points, p = 0.00033).
- Second archive [obs]: `rlm-repro-backup-2026-10-27.tar.gz` (repository root, git-ignored), 241,567,440 bytes, sha256 `0ab9a74c47a83f8229a5698f82c1fc9b29dde2bbbc1a032531d533f030eae464`, made with the HANDOFF.md §10 pattern from `experiments/rlm-repro/` (GNU tar 1.35, `--verbatim-files-from`); **679 entries = 678 manifest entries + `BACKUP_MANIFEST.txt`**; list equals the manifest's path list plus the manifest; an extracted copy passed `sha256sum -c` (678 OK); the archived manifest equals the manifest at that time. The 2026-10-22 archive is unchanged (sha256 `948b04b0…`). This entry and the matching HANDOFF.md §10 note were written after the archive, so the archived LOG.md and HANDOFF.md predate them. One copy only.

## Arm P fidelity; revisions pinned (2026-10-27; 0 GPU-h, no runs)
- Arm P fidelity [paper/obs]: Zhang App. C (2) has, after its opening paragraph, a context-metadata line giving the context's type, total characters and chunk character lengths; the adapted P (`DEPTH0_SYSTEM_PROMPT`) drops it because the library sends its own metadata. The library's user message (`rlm/utils/prompts.py:233-235` at d04208a) gives the context type and total characters in **both** arms (for a single-string context the chunk-length list would hold one entry equal to the total, so the information is equivalent) and adds "Each sub-LLM call can handle roughly ~100k tokens at once." in both arms: in arm P it contradicts the system prompt ("no sub-calls"), in arm L it is consistent. Possible contributor to L − P = +16.9 points [hyp]; not varied. v5 compares the prompts as implemented, not Zhang's original prompt; Step A's prompt-matched Δ_L = d1 − d0(L) is unaffected. Recorded in `results/v5-option-h.md` ("Arm P fidelity") and `docs/open-issues.md` §7.
- v5 revisions [obs, HF API, read-only, 2026-10-26 18:42 UTC, after the run ended]: `Qwen/Qwen3-4B-Instruct-2507` main has 4 commits, head `cdbee75f17c0` (2025-09-17); `oolongbench/oolong-synth` main has 13 commits, head `81d2f8d9349f` (2026-10-19). No commit after either, so v5 used these revisions: inferred, no later commits (as in HANDOFF.md §4). The v5 shard hash was not logged. This replaces the "[not verified]" revision notes of the entry "Option H results recorded; second backup archive".
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `1ba67dd9453b8f27`; v5 ran with `d38636dc29bcf5e3`): `MODELS` carries the revision `cdbee75f17c01a7cc42f958dc650907174af0554`, passed to `snapshot_download(revision=…)` and recorded in `timings.json`; `OOLONG_REVISION = 81d2f8d9349f6ff329d695f9be494051e9f05cb9` passed to `hf_hub_download(revision=…)`; the shard sha256 is computed at load time and written to `worker.log` and `data_versions.json` with a match flag against `ad294595…` (no abort on mismatch). Offline check with a stub `huggingface_hub` (no network): both calls receive the pinned revisions; the stubbed shard's sha256 matches. Mock dry run (2 tasks × P, L × seed 1): order, system prompts (3,362 / 5,357 characters), blocked sub-calls, seeds, resume and budget handling identical to the 2026-10-26 runs; `data_versions.json` written (local shard, sha256 matches).

## G3 and R4 rule frozen; depth-1 pilot prepared (2026-10-27; local only, 0 GPU-h, before the push)
- Decisions [doc] (project lead, 2026-10-27; mentor review pending): **G3 APPROVED** in `docs/gap1-go-stop-rules.md` with its threshold (Δ is read as a recursion effect only if ≥ 5 of 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds; else "availability, not use"). **R4 rule APPROVED**: narrow filter in the runner, removing from a code block's stderr only a traceback block that ends with "RuntimeError: Event loop is closed", has only asyncio frames (optional "Exception ignored in:" line + "Traceback (most recent call last):" header + `…/asyncio/*.py` frames and their source lines), and occurs in a code block with no failed sub-call; every removal logged (code-block index, characters, sha256 prefix, batched calls) and counted per run. Recorded in `docs/gap1-go-stop-rules.md` G3 and `docs/open-issues.md` §2. G4 and the STOP RULE stay PROPOSED.
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `cd8b66b67562a40e`; runtime patches only): R4 filter (`filter_eventloop_tracebacks`, `eventloop_stderr_filter` around `LocalREPL.execute_code`, on with the other patches); shard sha256 mismatch is now **fatal** (abort before any run); `--no-score`; `start_vllm(max_model_len=…)` and `memory_check()` (after the worker, same session: restart vLLM at 65,536 and 131,072, record start-up, KV-cache and GPU-memory lines, and one prefill of generated filler text near each length; failures recorded, the session continues). Bootstrap set to the pilot: `SWEEP_CONFIGS = "20000:98,20000:99"`, `SWEEP_DEPTHS = "1"`, `TASK_SET = "pilot_d1"`, `NO_SCORE = True`, `KAGGLE_BUDGET_S = 5400` (1.5 h), `MEMCHECK_RESERVE_S = 1200`.
- **Pilot pre-registered as EXCLUDED from every analysis** [doc]: 6 of the 40 option-H tasks (`random.Random(20261027).sample(all_40, 6)`, none of the 10 held out; ids only in `tools/oolong_pick_pilot_d1.json`) × seeds 98, 99 = 12 runs at depth 1 with the library prompt and all patches (R5, R6, R8, R4); scoring disabled; no task scores computed or reported. Purpose: per-run time at depth 1, sub-call and request counts, traceback filter on real vLLM, memory check. Output downloaded to `outputs/pilot_d1/`.
- Checks [obs]: `tools/test_r4_filter.py` (sha256 prefix `580ff6f4fe2359fb`): 13 of 13 pass (pure block with/without header removed; two blocks removed; mixed user/asyncio frames kept; real error unchanged; other asyncio RuntimeError unchanged; bare message and header-less fragment kept; real error + separate pure block → only the pure block removed; wrapper removes only when no sub-call failed, keeps with reason "subcall_failed" otherwise; disabled wrapper leaves the library method untouched). Fatal hash: a shard copy with one byte appended aborts; the real shard loads (match). Memory-line parser on `outputs/v4/vllm_*.log`: weights 3.87 GiB, activation peak 1.68 GiB, KV cache 7.44 GiB, 6,769 GPU blocks, concurrency 3.31× at 32,768. `memory_check` with a failing fake server records both start failures and continues. Mock dry run of the pilot path (keep-alive mock, batched script): 12 runs ok, depth 1, scores None, 1,860 sub-calls attempted = completed = logged, 0 failed, chunks [20, 20, 5] and [20, 10], `Connection: close` and seeds 98/99 on every request, `data_versions.json` sha256 matches; 0 filter events (the mock does not produce the traceback).
- GPU estimate [hyp]: setup about 7.6 min (v5: install 303.5 s, download 39.0 s, vLLM 115.0 s), 12 depth-1 runs at about 110 s (v3 depth-1 mean) = about 22 min, memory check about 8 min → about 0.6–0.7 GPU-h typical; upper bound the 1.5 h cap (the worker stops 20 min early to leave time for the memory check). Push with `--timeout 5400`. This push replaces the kernel's latest output (v5 is in `outputs/v5/` and in the 2026-10-27 archive).

## Depth-1 pilot and memory check: Kaggle version 6 (2026-10-27; EXCLUDED from every analysis; no task scores)
- Push [obs]: `kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 5400` at 2026-10-27 01:54:47 +07 → `bnnguynhu/rlm-feasibility` **version 6** (runner of commit 4aac3c1). Status polled every 5 min (two polls failed on a local DNS error; no effect on the kernel); COMPLETE at the 02:40 +07 check. This push replaced the kernel's latest output; v5 is in `outputs/v5/` and in the 2026-10-27 archive.
- Session [obs, `outputs/pilot_d1/timings.json`, `env.json`]: 18:54:58–19:21:28 UTC, 1,590.1 s; install 63.8 s, download 25.9 s, vLLM start 120.0 s, worker 1,149.8 s, memory check 228.9 s. `kaggle quota`: 4.92 → 5.36 h, i.e. **0.44 GPU-h** (estimate 0.6–0.7 typical). Shard check: revision `81d2f8d9…`, sha256 `ad294595…`, matches.
- Pilot runs [obs; counts only]: 12 of 12 ok at depth 1 (6 tasks × seeds 98, 99), scores not computed (`score=None` in every row and log line). Per-run time: mean 95.5 s, max 490.1 s, min 17.5 s; 4.42 iterations per run; 0 timeouts; 0 ran out of turns.
- Sub-calls [obs]: attempted 14,102, completed 14,102, failed 0; logged in trajectories 14,102; 4 of 12 runs made any sub-call (29 single calls in one run; 5 batched calls in three runs). One run sent a single `llm_query_batched` call of 14,011 prompts, sent as 701 chunks of ≤ 20 by the R6 split; all completed (run 490.1 s). 0 "Error:" strings in REPL output.
- vLLM requests [obs, main log counts]: 14,156 received = 14,156 added = 14,156 completed (`200`), 0 aborted, 0 non-200; equal to root iterations + logged sub-calls + sanity check (14,156).
- Stderr [obs]: R4 filter: 0 tracebacks seen, 0 removed, 0 kept; no other stderr in any code block (0 library error turns). The event-loop traceback of replay R1 did not occur in these 12 runs (5 batched calls, 701 chunks).
- Memory check [obs, `outputs/pilot_d1/memcheck.json`]: `--max-model-len 65536` started in 65.0 s; weights 3.87 GiB, activation peak 1.40 GiB, KV cache 7.74 GiB per GPU, 7,045 GPU blocks (112,720 tokens), maximum concurrency 1.72× at 65,536; GPU memory 12,795 of 15,360 MiB per GPU (12,917–12,921 after the prefill); one prefill of generated filler text, 65,455 prompt tokens, 76.3 s (≈ 858 tokens/s). `--max-model-len 131072` **did not start** (50 s): "The model's max seq len (131072) is larger than the maximum number of tokens that can be stored in KV cache (112720)" at `--gpu-memory-utilization 0.90`.
- Revised Step A estimate [hyp]: 160 depth-1 runs (40 tasks × seeds 1–4); the depth-0 counterpart is v5 arm P (same tasks and seeds; cross-session determinism observed), so no new depth-0 runs. At the pilot mean of 95.5 s: 15,280 s = 4.24 h; at v3's 110.5 s: 17,680 s = 4.91 h; plus setup 3.5–8 min (this session 3.5 min, v5 7.6 min) → **about 4.3–5.0 GPU-h** in one session (Kaggle limit 12 h; a 7 h cap would leave room for heavy runs such as the 490 s one; the per-task cap is 900 s). The pilot has 12 runs only, so the tail is uncertain. Weekly quota: 5.36 of 30 GPU-h used (resets 2026-10-31).
- For G4 [hyp]: on T4 ×2 at 0.90 GPU-memory utilisation, inputs up to about 65K tokens per request fit (one 65K-token prefill takes about 76 s); a 131,072-token window does not (KV cache holds 112,720 tokens). On the RLM path the input stays in the REPL, so the binding limit is the root history plus sub-call prompts, not the input length.

## Step A pre-registered (2026-10-27; local only, 0 GPU-h, before any Step A run)
- Pre-registration [doc]: `docs/gap1-go-stop-rules.md`, "Step A pre-registration" under G3, APPROVED by the project lead (mentor review pending). Depth 1, library prompt (same system prompt and metadata message as arm L of v5), all patches (R5, R6, R8, R4 filter), the 40 v5 tasks × seeds 1–4 = 160 runs, v5 settings otherwise, pinned revisions, fatal shard check. **Confirmatory test 2:** Δ_L = d1 − d0(L) with d0(L) = v5 arm L; exact two-sided paired sign-flip permutation test on per-task seed-averaged fully correct; mean score secondary. **Holm** over G2 and Step A (G2 p = 0.00033 < 0.025, so Δ_L at α = 0.05). G3 decides "recursion effect" vs. "availability, not use". Exploratory: Δ_P (Δ_P − Δ_L = +16.9 by construction), process measures per depth, sub-calls per task and seed, per-subset results. Data rules as for option H (a run stopped by the 900 s cap counts as recorded). The multiplicity rule of G1 records the second confirmatory test. The R4 rule now states the mixed-stderr reading explicitly (only a pure asyncio block is removed; real errors kept; mixed frames never removed), accepted by the project lead.
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `fa666e03954c5f10`): bootstrap set to Step A (`SWEEP_CONFIGS = "20000:1,20000:2,20000:3,20000:4"`, `SWEEP_DEPTHS = "1"`, `TASK_SET = "h40"`, `NO_SCORE = False`, `MEMCHECK_LENGTHS = []`, `KAGGLE_BUDGET_S = 25200`); no other change since the pilot. Mock dry run of the final config (2 tasks × seeds 1–4 = 8 runs, keep-alive mock, batched script): 8 ok at depth 1; 1,240 sub-calls attempted = completed = logged, 0 failed; `Connection: close` and seeds 1–4 on every request; root system-prompt sha256 prefix `64ba1c0e5543f4f4` = v5 arm L; shard check passes; 0 filter events.
- Analysis [obs]: `tools/stepa_analysis.py` (sha256 prefix `8f9993b9696bb75b`), written before any run. Dry run with v5 arm L as a stand-in for depth 1 (meaningless by construction: Δ_L = 0, p = 1.0, G3 0 tasks): it runs on 40 complete tasks, recomputes G2 exactly (+16.9 points, 21 up / 4 down, p = 0.000328) and applies Holm (G2 at 0.025 rejected; Step A at 0.05).
- Cost [hyp]: about 4.3–5.0 GPU-h in one session with a 7 h cap; quota 5.36 of 30 GPU-h used this week.

## Step A = Kaggle version 7 (2026-10-27; pre-registered in c441fea)
- Push and session [obs]: pushed 2026-10-27 02:48:51 +07 (`--accelerator NvidiaTeslaT4 --timeout 25200`) → `bnnguynhu/rlm-feasibility` **version 7**, runner sha256 prefix `fa666e03954c5f10`. The background status poll stopped after its first check; status COMPLETE at the 11:42 +07 check. Session 19:48:59–23:46:31 UTC, 14,251.5 s; install 71.1 s, download 31.4 s, vLLM start 115.0 s, worker 14,028.2 s. `kaggle quota` 5.36 → 9.32 h: **3.96 GPU-h** (estimate 4.3–5.0). Shard check: revision `81d2f8d9…`, sha256 matches.
- Completeness [obs]: 160 rows, 160 unique run ids, all `ok`; depth 1, seeds 1–4 × 40, 4 runs per task; 0 missing, 0 `skipped_budget`. Per-run time: mean 87.7 s, median 47.6 s, max 884.9 s. Outputs in `outputs/stepA/` (147 MB; `results.jsonl`, trajectories and the vLLM log git-ignored).
- Confirmatory test 2 [obs; `tools/stepa_analysis.py` unchanged since c441fea, sha256 prefix `8f9993b9696bb75b`, run once on complete data]: fully correct (seed-averaged) d0(P) 25.0, d0(L) 41.9, d1 38.1 points; d1 per seed 15, 15, 12, 19 of 40. **Δ_L = d1 − d0(L) = −3.8 points; tasks up 6, down 10, tied 24; exact two-sided p = 0.373 → not detected** (Holm: G2 p = 0.000328 rejected at 0.025; Step A tested at 0.05, not rejected). Mean score −2.8 points, Monte Carlo p = 0.423. G2 recomputed from v5 by the script: +16.9 points, p = 0.000328 (unchanged).
- G3 [obs]: 31 of 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds (threshold 5) → Δ_L is read as a **recursion effect**, and it was not detected: no recursion effect of at least the MDE (about 13 points if depth-1 noise equals depth-0 noise; depth-1 noise unknown) detected for Qwen3-4B at 16K with the library prompt at both depths.
- Exploratory [obs; no confirmatory claim]: Δ_P = d1 − d0(P) = +13.1 points (16 up, 5 down, 19 tied; exact p = 0.010; mean score +13.8); Δ_P − Δ_L = +16.9 by construction. Process per depth (160 runs each): d0(P) 4.64 turns, 6 ran out of turns, 401.8 characters printed per turn, 46.2 s per run; d0(L) 4.75 turns, 2 ran out, 998.8 characters, 61.5 s, 12,721 blocked sub-call attempts; d1 5.12 turns, 9 ran out, 1,414.9 characters, 87.7 s, 0 timeouts in all three. Sub-calls at depth 1: 12,380 attempted, 12,360 completed, 20 failed; 87 of 160 runs with a completed sub-call; per task and seed in the script output. Per subset: original 20 tasks d0(L) 33.8 / d1 31.2 points (Δ_L −2.5; 4 up, 3 down); new 20 tasks 50.0 / 45.0 (Δ_L −5.0; 2 up, 7 down).
- Failures and stderr [obs]: the 20 failed sub-calls are one `llm_query_batched` call of exactly 20 prompts in one run (not split, since ≤ 20); vLLM received 13,181 requests = completed 13,181 (0 aborted, 0 non-200) = root iterations + logged sub-calls + sanity check, so the 20 failed calls never reached the server; the error text is not preserved (the model did not print the results; the runner records counts only), so the cause is not determined [not verified]. R4 filter: 0 tracebacks seen, 0 removed, 0 kept; 0 library error turns.
- Records [doc]: `docs/gap1-go-stop-rules.md` got a dated clarification (Step A cost in §1, "depth-0 counterpart is arm P" and G3's "Step A minus arm P" predate the pre-registration; the confirmatory comparison is Δ_L; the G3 threshold governs the reading of Δ_L and Δ_P). Not yet committed. The pilot and Step A outputs are in no backup archive yet.

## Step A exploratory analyses and sub-call error recording (2026-10-27; local only, 0 GPU-h)
- EXPLORATORY [obs] (`tools/stepa_exploratory.py`, sha256 prefix `1695a798570cc51c`, written after the confirmatory analysis; `stepa_analysis.py` unchanged; the confirmatory results stay as reported): 95% confidence intervals by a paired percentile bootstrap over the 40 tasks (100,000 resamples, RNG seed 20261027): Δ_L −3.8 [−10.6, +2.5] points, Δ_P +13.1 [+4.4, +22.5]. Sensitivity with run t26 seed 2 (the run with 20 failed sub-calls) treated as missing: Δ_L −3.8 (6 up, 10 down, p = 0.373), Δ_P +13.1 (16 up, 5 down, p = 0.010), unchanged to one decimal. By answer type: COMPARISON (21 tasks) Δ_L −4.8 / Δ_P +15.5; NUMERIC (12) −2.1 / −4.2; LABEL (4) −6.2 / +43.8; USER (3) 0.0 / +25.0. By context window: window 1 Δ_L −3.8 / Δ_P +10.0; window 2 −3.8 / +16.2 (20 tasks each). Results file: `results/stepA-depth1.md` (repository root); `results/README.md`, `results/tables/runs_summary.csv` (pilot and Step A rows) and `docs/gap1-go-stop-rules.md` (Step A outcome: not detected, G3 passed) updated.
- Failed sub-calls of Step A [obs, code at d04208a]: the 20 failures are run t26 (task id 14000045) seed 2, its first `llm_query_batched` call (20 prompts) at the start of its only sub-calling code block (turn 4, 15.6 s), followed by 20 batches that all completed; vLLM never received them. Code paths that return "Error:" for a whole batch without a request reaching vLLM: an exception on the REPL → handler socket (`send_lm_request_batched`: "Error: Request failed: …"), a whole-request handler error, or every `acompletion` failing before sending. A mock test showed that when every prompt of a batch fails and the sub-client has had no successful call, `LMHandler._handle_batched` raises `AttributeError` in `client.get_last_usage()` (`last_prompt_tokens` not set) and the per-prompt errors are replaced by that one error. Cause of the Step A failure: [not verified].
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `cec44d1734d05459`; Step A ran with `fa666e03954c5f10`): for every failed sub-call the record now holds `error_strings` (returned "Error:" strings, first 200 characters, with counts) and `error_exceptions` (exception type, where it was raised — `socket_request`, `client.completion` / `client.acompletion`, `handler.batched` / `handler.single` — and the first 200 characters of its text), aggregated per run in `subcall_error_strings` / `subcall_error_exceptions`; the wrappers re-raise unchanged and never record prompts. `tools/mock_openai.py` gained `MOCK_FAIL_SUB=1` (HTTP 500 for every sub-call). Tests: `tools/test_subcall_errors.py` (sha256 prefix `29e50a63e408c0d8`) 13/13 pass (socket failure; HTTP 500 per prompt and single call; the handler-level AttributeError; no prompt text; 200-character cap; success leaves no error fields; wrappers restored); `tools/test_r4_filter.py` 13/13 pass; mock run of the Step A config (2 tasks × 4 seeds) unchanged (8 ok, 1,240/1,240 sub-calls, error fields empty).

## Third backup archive (2026-10-27b; 0 GPU-h)
- [obs]: `rlm-repro-backup-2026-10-27b.tar.gz` (repository root, git-ignored), 277,637,414 bytes, sha256 `efe2ff36a788b5b3485a81c53737a58566473e85c4c8c770005ca6344f7aff58`, made with the HANDOFF.md §10 pattern from `experiments/rlm-repro/` after regenerating the manifest; **879 entries = 878 manifest entries + `BACKUP_MANIFEST.txt`**, including `outputs/pilot_d1/` and `outputs/stepA/`; list equals the manifest's path list plus the manifest; an extracted copy passed `sha256sum -c` (878 OK); the archived manifest equals the manifest at that time. The 2026-10-22 (`948b04b0…`) and 2026-10-27 (`0ab9a74c…`) archives are unchanged. This entry and the HANDOFF.md §10 note were written after the archive, so the archived LOG.md and HANDOFF.md predate them. One copy only.

## Arm P' ("P-clean") pre-registered (2026-10-27; local only, 0 GPU-h, before any P' run)
- Pre-registration [doc]: `docs/gap1-go-stop-rules.md`, "Arm P' ('P-clean')", APPROVED by the project lead (mentor review pending). Depth 0, arm P' = v5 arm P with only the metadata sentence "Each sub-LLM call can handle roughly ~100k tokens at once." removed (runtime patch, P' only); same system prompt, 40 tasks, seeds 1–4, v5 settings, pinned revisions, fatal shard check; control = v5 arm P. **Confirmatory test 3:** P' − P, exact two-sided paired sign-flip test on per-task seed-averaged fully correct; mean score secondary. **Holm over three** (G2 p = 0.00033, Step A p = 0.373, P' − P): P' − P is detected iff p < 0.025 (rank 2 at 0.05/2). Reading: not detected → the sentence does not explain the L − P gap at ≥ ~13 points; detected P' > P → the detail contributes, P' is the more faithful baseline, Δ_P' = d1 − d0(P') reported as exploratory. Exploratory: L − P', Δ_P', process measures per arm, per-subset P' − P.
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `8b945c37c28f6035`): arm `Pc` (= P') at depth 0 — P's system prompt and settings plus `metadata_without_subcall_sentence`, which rebinds `rlm.core.rlm.build_rlm_system_prompt` to remove exactly that sentence from the metadata message and aborts if it is absent; bootstrap set to P' (`SWEEP_DEPTHS = "0"`, `SWEEP_ARMS = "Pc"`, `TASK_SET = "h40"`, seeds 1–4, `KAGGLE_BUDGET_S = 14400`); run ids end in `_Pc`. `tools/mock_openai.py` gained `MOCK_LOG_MSG1=1` (logs the metadata message of root calls; scratch use only).
- Mock check [obs] (P vs P', seed 1; needle task with generated text, and 2 OOLONG tasks): the only difference in the metadata message of every root request is the deleted sentence (59 characters); system prompt sha256 prefix `25241076648a8d40` in both arms (= v5 P); seed 1 on every request; 1 sub-call attempt per run blocked in both arms, 0 sub-call requests at the server; all runs ok.
- Analysis [obs]: `tools/pclean_analysis.py` (sha256 prefix `d654673edd8308f5`), written before any run; dry run with v5 arm L as a stand-in for P' (meaningless by construction) ran on 40 tasks, recomputed G2 (+16.9, p = 0.000328) and Step A (−3.8, p = 0.373) and applied Holm over three.
- Cost [hyp]: about 2.0–2.2 GPU-h (160 × 46.2 s = 2.05 h + setup); one session, cap 4 h. Quota 9.32 of 30 GPU-h used this week.

## Arm P' = Kaggle version 8 (2026-10-27; pre-registered in 0b417bd)
- Push and session [obs]: pushed 2026-10-27 12:11:55 +07 (`--accelerator NvidiaTeslaT4 --timeout 14400`) → `bnnguynhu/rlm-feasibility` **version 8**, runner sha256 prefix `8b945c37c28f6035`. Status polled every 10 min (16 polls, none failed): RUNNING from 12:12, COMPLETE at 14:42 +07. Session 05:12:04–07:36:10 UTC, 8,646.4 s; install 194.4 s, download 36.8 s, vLLM start 110.0 s, worker 8,299.4 s. `kaggle quota` 9.32 → 11.73 h: **about 2.40 GPU-h** (estimate 2.0–2.2). Shard check: revision `81d2f8d9…`, sha256 matches.
- Completeness [obs]: 160 rows, 160 unique run ids, all `ok`; depth 0, arm `Pc`, seeds 1–4 × 40; 0 missing, 0 `skipped_budget`. 0 failed sub-calls, no error records, 0 blocked sub-call attempts. Outputs in `outputs/pclean/` (92 MB; `results.jsonl`, trajectories and the vLLM log git-ignored; the 7 trackable files contain no dataset text).
- Confirmatory test 3 [obs; `tools/pclean_analysis.py` unchanged since 0b417bd, sha256 prefix `d654673edd8308f5`, run once on complete data]: fully correct (seed-averaged) P 25.0, **P' 26.9**, L 41.9, d1 38.1 points; P' per seed 9, 13, 11, 10 of 40. **P' − P = +1.9 points; 11 tasks up, 11 down, 18 tied; exact two-sided p = 0.788 → not detected.** Mean score +2.5 points, Monte Carlo p = 0.592. Holm over three: G2 rank 1 (0.0167) rejected; Step A rank 2 (0.025) not rejected; P' − P rank 3 (0.05) not rejected. Pre-registered reading: the metadata sub-LLM sentence does not explain the L − P gap at ≥ ~13 points (a smaller effect may go undetected). G2 and Step A recomputed unchanged (+16.9, p = 0.000328; −3.8, p = 0.373).
- Exploratory [obs; no confirmatory claim]: L − P' = +15.0 points (21 up, 6 down, 13 tied; exact p = 0.020); Δ_P' = d1 − d0(P') = +11.2 points (15 up, 7 down, 18 tied; exact p = 0.089). Per subset P' − P: original 20 tasks +2.5 (6 up, 6 down), new 20 tasks +1.2 (5 up, 5 down). Process per arm (160 runs each; 0 timeouts): P 4.64 turns, 6 ran out of turns, 401.8 characters printed per turn, 46.2 s per run; **P' 3.72 turns, 5 ran out, 684.7 characters, 51.8 s**; L 4.75 turns, 2 ran out, 998.8 characters, 61.5 s (12,721 blocked attempts); d1 5.12 turns, 9 ran out, 1,414.9 characters, 87.7 s. P' runs took fewer turns and printed more per turn than P although fully correct changed little [obs]; why is not known [hyp: the sentence affects how the root plans its reading].
- Not committed; the P' outputs are in no backup archive yet.

## Arm P' recorded and fourth backup archive (2026-10-27; local only, 0 GPU-h)
- Exploratory CIs [obs; `tools/pclean_exploratory.py`, written after the confirmatory analysis; reuses `stepa_exploratory.py` unchanged]: paired percentile bootstrap over the 40 tasks (100,000 resamples, RNG seed 20261027), fully correct seed-averaged: **P' − P +1.9 points, 95% CI [−6.9, +10.6]**; **L − P' +15.0 points, [+3.1, +26.2]**. Effects, flips and exact p equal those of `pclean_analysis.py` (cross-check). Caveat: the 40 tasks share 2 context windows and a task-level bootstrap ignores that clustering, so the intervals may be too narrow.
- Records [doc]: `results/pclean.md` (design, verbatim outputs of both scripts, Holm, CIs, process measures; reading: the sentence does not explain the L − P gap at ≥ ~13 points, P stays the baseline as implemented); `results/README.md` (P' row, total 16.61 GPU-h, Phase 1 summary table of Δ = d1 − d0 against d0(L), d0(P'), d0(P)); `results/tables/runs_summary.csv` (row `pclean`); HANDOFF.md §1, §2, §4, §6; `docs/gap1-go-stop-rules.md` (P' outcome).
- Fourth backup archive [obs]: `rlm-repro-backup-2026-10-27c.tar.gz` at the repository root (git-ignored), 302,393,729 bytes, sha256 `1b7c00519d4eb82199fe4954762b24bd283d0ec83a9b18ffa715c47e2777c912`, created from `experiments/rlm-repro/` with the HANDOFF §10 command pattern after the manifest regeneration; 1,051 entries = 1,050 manifest entries + `BACKUP_MANIFEST.txt`; list equal to the manifest's; an extracted copy passed `sha256sum -c` (1,050 OK) and its manifest is byte-identical. The three earlier archives were re-hashed afterwards: unchanged. LOG.md and HANDOFF.md were edited afterwards to record the archive (HANDOFF §10), so their archived copies predate this note.

## Long-input depth-0 pilot prepared (2026-10-27; local only, 0 GPU-h, before the push; EXCLUDED from every analysis)
- Lengths [obs; `tools/oolong_val_meta.json`, counts and ids only]: trec_coarse in the validation split has **50 tasks in 2 context windows at every length** 1,024 / 2,048 / 4,096 / 8,192 / 16,384 / 32,768 / 65,536 / 131,072 / 262,144 / 524,288 / 1,048,576 / 2,097,152 / 4,194,304 tokens. Chosen: **65,536** (all in `data/validation-00006-of-00009.parquet`, 379,914,185 bytes, LFS sha256 `5a7464d45c5ea30a…`) and **131,072** (`data/validation-00007-of-00009.parquet`, 72,444,811 bytes, `9dc9f46b624bc977…`); sizes and sha256 from the HF API (`get_paths_info`) at revision `81d2f8d9…`; local downloads matched both. Context sizes of the pilot tasks: 153,459–157,708 characters at 65,536 and 308,367–316,769 at 131,072.
- Pilot tasks [obs]: per length `random.Random(20261027).sample(sorted ids, 10)` (`tools/oolong_pick_pilot_long.json`); 7 and 3 tasks in the two windows at each length (the same sample positions at both lengths, because both lists have 50 ids). Later confirmatory runs at these lengths exclude them (40 tasks per length remain, none held out).
- `--max-model-len` [obs/syn]: **65,536** instead of 32,768. On the 16K contexts OOLONG text has 2.35 characters per token (38,528–38,743 characters per 16,384 tokens), so one 20,000-character output is about 8,500 tokens and three of them plus the root's messages fill the 30,720 prompt tokens left at 32,768; v5 already had a run with 45,545 characters of REPL output in total at 16K (arm P); at 65K/131K a depth-0 root reads its input only through printed output. 65,536 started in the version-6 memory check (KV cache 112,720 tokens; one sequence at a time at depth 0).
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `12ccbb56f9515dfb`; runtime patches only): `OOLONG_SHARDS` per length with reference sha256 (mismatch fatal; a shard without a reference would only be recorded), several shards per run, each logged with sha256 and size in `worker.log` and `data_versions.json`; parquet read filtered by id; per turn and block `stdout_chars` (raw), `block_chars` (formatted, before the cut), `shown_block_chars` (after the cut), `truncated`; per root call prompt / completion tokens or error type with a context-overflow flag (`root_calls`, `context_overflow`, `max_root_prompt_tokens`; depth 0); `context_len_tokens` per run. Bootstrap: depth 0, arm L, `SWEEP_CONFIGS "20000:97"`, `TASK_SET "pilot_long"` (lengths interleaved), `NO_SCORE True`, `MAX_MODEL_LEN 65536`, `KAGGLE_BUDGET_S 9000`.
- Mock dry run [obs] (`tools/mock_openai.py` with the new `MOCK_SCRIPT=long`, probe then prints of 1,500 / 4,000 / 30,000 characters, and `MOCK_MAX_MODEL_LEN`): 20/20 pilot runs ok, run ids `…_d0_L20000_s97_L`, scores `None`, seed 97 on every request, system prompt sha256 prefix `64ba1c0e5543f4f4` (= v5 arm L), both shard hashes matched; per turn stdout 7 / 1,501 / 4,001 / 30,001 characters, the last cut (formatted 30,055 → 20,022 shown); prompt tokens per root call recorded. With a 12,000-token limit both test runs ended with `BadRequestError`, `context_overflow` true, the 4 turns before the overflow kept. 16K regression (h40, arm P, one task): ok, scored, earlier top-level `data_versions.json` keys kept. `test_r4_filter.py` and `test_subcall_errors.py`: 13/13 each.
- Report script [obs]: `tools/pilot_long_report.py` (sha256 prefix `e5f544ff8ff8e5b0`, written before the push; reads no scores): per length per-run time, turns, timeouts, overflow errors (and runs that would overflow at 32,768), tasks whose raw stdout exceeds each cut c ∈ {2,000, 5,000, 20,000} (formatted count secondary), G4 verdict per length. Dry run on the mock outputs ran.
- Pre-registration [doc]: `docs/gap1-go-stop-rules.md`, G4, "Long-input depth-0 pilot".
- Cost [hyp]: 20 runs; per-run time at these lengths unknown (v5 arm L at 16K: 61.5 s mean, 825.8 s max; one 65K-token prefill took 76.3 s); setup about 0.1–0.15 h; worker bounded by the 2.5 h cap (`--timeout 9000`; runs not started before the deadline are recorded as `skipped_budget`). **Estimate 1.0–2.5 GPU-h.** Quota 11.73 of 30 GPU-h used this week (at most 14.23 after the pilot); Gap 1 GPU-h since 2026-10-26: 11.72, at most 14.22 (G2 detected, so STOP RULE criterion 2 does not apply).

## Long-input depth-0 pilot = Kaggle version 9 (2026-10-27; EXCLUDED from every analysis; no task scores)
- Push and session [obs]: pushed 2026-10-27 16:05:22 +07 (`--accelerator NvidiaTeslaT4 --timeout 9000`) → `bnnguynhu/rlm-feasibility` **version 9**, runner of commit 8ffe9c6 (sha256 prefix `12ccbb56f9515dfb`). Status polled every 10 min: RUNNING at 16:15 and 16:25, COMPLETE at 16:35 +07. Session 09:05:27–09:35:13 UTC (`env.json`), 1,785.9 s; install 179.0 s, model download 30.1 s, vLLM start 115.0 s (`--max-model-len 65536`), worker 1,451.2 s. `kaggle quota` 11.73 → 12.23 h: **0.50 GPU-h** (estimate 1.0–2.5). Shards: revision `81d2f8d9…`, both sha256 match the references (`data_versions.json`).
- Completeness [obs]: 20 runs, 20 unique ids, all `ok`, arm L, seed 97, cut 20,000; 10 tasks per length; 0 `skipped_budget`; scores `None` (not computed). 0 sub-calls completed (6,835 attempts blocked: 295 at 65,536, 6,540 at 131,072); 0 event-loop tracebacks. Outputs in `outputs/pilot_long/` (70 MB; `results.jsonl`, trajectories and the vLLM log git-ignored) and `outputs/pilot_long_kernel.log`; the 8 trackable files contain no dataset text (`tools/scan_dataset_text.py` against shard 00007, and a count of the pilot tasks' context lines, instance questions and task questions from both shards: 0 hits).
- Report [obs; `tools/pilot_long_report.py` unchanged since 8ffe9c6]:

| | 65,536 tokens | 131,072 tokens |
|---|---|---|
| Seconds per run, mean / max | 79.5 / 202.7 | 64.8 / 145.7 |
| Turns per run, mean / max | 5.5 / 11 | 4.1 / 7 |
| Timeouts; ran out of turns | 0; 0 | 0; 0 |
| Context-overflow errors (at 65,536) | 0 | 0 |
| Largest root prompt; runs that would overflow at 32,768 | 12,846 tokens; 0 | 10,157 tokens; 0 |
| Tasks with ≥ 1 turn whose raw stdout exceeds 2,000 / 5,000 / 20,000 characters (of 10) | 9 / 4 / 1 | 8 / 5 / 0 |
| (same, formatted block) | 9 / 4 / 1 | 8 / 5 / 0 |
| G4 criterion (1) every cut binds in ≥ 3 tasks; (2) no overflow | no; yes | no; yes |
| **G4 verdict** | **not testable at this length** (the 20,000 cut binds in 1 task) | **not testable at this length** (the 20,000 cut binds in 0 tasks) |

- Reading [syn]: at both lengths the 2,000 and 5,000 cuts bind in ≥ 3 of 10 tasks, but the 20,000 cut (the library default and the v5/Step A setting) almost never binds, so by the pre-registered G4 criterion the truncation part stays untested at 65,536 and 131,072 for Qwen3-4B, arm L. Single outputs above 20,000 characters were rare; the root history stayed below 13,000 tokens, so `--max-model-len 32768` would have sufficed in this pilot (10 tasks per length, one seed).
- Cost estimate [hyp] at the better length, **65,536** (the only length where every cut binds in at least one task), 40 × 4, from the pilot's arm-L mean of 79.5 s per run; setup about 330 s per session; the 40 tasks per length left after excluding the pilot ids would all be used (none held out). **Option H (P', L), 320 runs:** L 160 × 79.5 s = 12,720 s; P' 160 × 67.0 s = 10,714 s (16K ratio P'/L = 51.8/61.5) → 23,434 s = 6.51 h, or 7.07 h if P' takes as long as L; **about 6.6–7.2 GPU-h**. **Step A (depth 1), 160 runs:** 160 × 79.5 s × 1.43 (16K ratio d1/d0(L) = 87.7/61.5) = 18,140 s = 5.04 h → **about 5.1 GPU-h**; depth-1 time at this length is unmeasured and may be much higher (at 16K busy runs made about one sub-call per context line; a 65K context has about four times as many lines). Together about 11.7–12.3 GPU-h, more if depth 1 is slower; quota left this week 17.77 of 30 GPU-h. For comparison, 131,072: option H 5.3–5.8 h, Step A about 4.1 h.
- Not committed.

## Long-input pilot recorded and G4 corrected (2026-10-27; local only, 0 GPU-h)
- G4 correction [doc]: `docs/gap1-go-stop-rules.md`, G4, dated correction (old text kept). Criterion (1) wrongly required the 20,000-character cut to bind; under the v4 rule (LOG.md:271-275) 20,000 is the reference arm and only the compared cuts (2,000, 5,000) must bind in ≥ 3 tasks. **Made after seeing the pilot data**, as a correction of a specification error (the reference was carried into the list of compared cuts), not a data-driven change (decision of the project lead). Re-stated outcome: 2,000 and 5,000 bind in 9/10 and 4/10 tasks (65,536) and 8/10 and 5/10 (131,072) → **truncation part testable at both lengths**; the ≥ 3-task threshold applies to the confirmatory experiment.
- 8,192-character cut (Prime Intellect's default) [obs; raw stdout lengths of the pilot]: would bind in **2/10 tasks at 65,536 and 1/10 at 131,072** (formatted-block counts identical).
- Caveat [obs]: several binding turns printed exactly the first 2,000 or 5,000 characters of the context (raw stdout 2,001 / 5,001 characters), where the cut removes about 2 characters. Counting only tasks whose largest turn loses more than 10 characters of stdout: 2,000 binds in 4/10 (65,536) and 6/10 (131,072), 5,000 in 2/10 at both, 8,192 in 2/10 and 1/10, 20,000 in 1/10 and 0/10. Whether the 5,000 cut is substantively testable is open [oq]; recorded next to the re-stated outcome.
- Records [doc]: `results/pilot-long.md` (no scores; verbatim `pilot_long_report.py` output), `results/README.md` (index, run row, total 17.11 GPU-h), `results/tables/runs_summary.csv` (row `pilot_long`), HANDOFF.md §1, §2, §4, §6.

## Option H at 131K and depth-1 pilot at 131K pre-registered (2026-10-27; local only, 0 GPU-h, before the push)
- Pre-registration [doc]: `docs/gap1-go-stop-rules.md`, "Option H at 131K (H-131K) and depth-1 pilot at 131K", APPROVED by the project lead (mentor review pending). Confirmatory family **"long input"** (separate from the 16K family; Holm over its tests; one test now, a Step A-131K test to be added before it runs). **Test H-131K = L − P'** at depth 0, 131,072 tokens, the 40 trec_coarse 131K tasks not used in the long-input pilot (`tools/oolong_pick_h131k.json`; 22 / 18 per window; 21 COMPARISON, 12 NUMERIC, 6 LABEL, 1 USER), seeds 1–4, v5 settings except `--max-model-len 65536`; exact two-sided paired sign-flip test on seed-averaged fully correct, mean score secondary. Readings: detected → the depth-0 prompt effect replicates at the papers' OOLONG length; not detected → no effect ≥ the MDE detected at 131K (model-based, ~13 points at 40 × 4 if the noise is as at 16K; base rate at 131K unknown). Exploratory: process per arm, raw stdout lengths, base rates per arm. Depth-1 pilot after H in the same session, EXCLUDED, no scores: library prompt, all patches and error recording, the 10 pilot tasks at 131K, seed 96; reports only time, sub-calls with error records, timeouts, overflows, ran out of turns.
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `caac362ea7d05c1d`): `PHASES` (worker phases of one session, each with its own output folder and the time kept free for later phases; a failed phase is logged and the next still runs; empty list = the old single-phase behaviour); phase 1 `h131k` (depth 0, arms `Pc,L`, seeds 1–4, scored, 5,400 s kept for phase 2), phase 2 `pilot_d1_131k` (depth 1, seed 96, `--no-score`, output `pilot_d1_131k/`); task sets `h131k`, `pilot_d1_131k`; `KAGGLE_BUDGET_S 28800`; `--max-model-len 65536` unchanged.
- Analysis [obs]: `tools/h131k_analysis.py` (sha256 prefix `89f986757634fbbb`), written before any run; dry run on v5 at 16K with arm P as a stand-in for P' (meaningless by construction): +16.9 points, p = 0.000328, Holm over the one-test family at 0.05 (= G2); raw-stdout measures are 0 there because v5 predates the `stdout_chars` record. `tools/pilot_d1_131k_report.py` (sha256 prefix `bdf6ed65f6366e35`; reads no scores).
- Mock dry run [obs] (the bootstrap's own worker commands, 2 tasks per phase, local shard 00007): phase 1 16/16 runs ok, scored, run ids `…_L20000_s{1-4}_{Pc,L}`, system prompt sha256 prefixes `25241076648a8d40` (P') and `64ba1c0e5543f4f4` (L), the metadata sub-LLM sentence in 16 of 32 root requests (all L), seeds 1–4, `Connection: close`, 16 sub-call attempts blocked, `stdout_chars` recorded, shard hash matched. Phase 2 (`MOCK_SCRIPT=batched`): 2/2 ok, scores `None`, seed 96, 310 sub-calls attempted = completed; with `MOCK_FAIL_SUB=1` 310 failed, with error records (client `InternalServerError`, handler `AttributeError` in 18 batches as found on 2026-10-27, returned error strings) shown by the report script.
- Cost [hyp]: setup about 0.1 h. H-131K: 160 L runs × 64.8 s (long-input pilot, arm L at 131K) = 10,368 s; 160 P' runs × 54.6 s (16K ratio P'/L = 0.842) = 8,733 s → 5.31 h, or 5.76 h if P' takes as long as L. Depth-1 pilot: 10 runs × 92 s (× 1.43, the 16K d1/d0 ratio) = 0.26 h, at most 10 × 900 s = 2.5 h. **Estimate 5.7–8.0 GPU-h, capped at 8 h (`--timeout 28800`); typical about 6 h.** Phase 1 has 6.3 h before its deadline (8 h − setup − 5 min − the 1.5 h reserve). Quota 12.23 of 30 GPU-h used this week (at most 20.23 after this session). Gap 1 GPU-h since 2026-10-26: 12.22, at most 20.2; STOP RULE criterion 2 does not apply (G2 detected).

## H-131K and depth-1 pilot at 131K = Kaggle version 10 (2026-10-27/28; pre-registered in f5652cb)
- Push and session [obs]: pushed 2026-10-27 17:11:40 +07 (`--accelerator NvidiaTeslaT4 --timeout 28800`) → `bnnguynhu/rlm-feasibility` **version 10**, runner sha256 prefix `caac362ea7d05c1d`. Status polled every 10 min: RUNNING from 17:21; no polls between 19:12 and 23:04 +07 (local machine; no effect on the kernel); COMPLETE at 23:44 +07. Session 10:11:43–16:35:25 UTC (`env.json`), 23,021.3 s; install 65.7 s, model download 39.6 s, vLLM start 100.0 s (`--max-model-len 65536`), phase 1 (H-131K) 21,874.6 s (deadline 22,888.4 s), phase 2 (depth-1 pilot) 931.1 s; no phase error. `kaggle quota` 12.23 → 18.62 h: **6.39 GPU-h** (estimate 5.7–8.0). Shard 00007: revision `81d2f8d9…`, sha256 matches (both phases). Outputs downloaded to `outputs/h131k/` (1.7 GB, mostly trajectories) and the phase-2 folder moved to `outputs/pilot_d1_131k/` (68 MB); kernel log `outputs/h131k_kernel.log`.
- Completeness H-131K [obs]: 320 rows, 320 unique ids; **287 runs `ok`, 33 `skipped_budget`** (phase-1 deadline reached; mean 76.2 s per executed run against about 60 s assumed). 35 tasks complete (P' and L × seeds 1–4); **5 tasks incomplete**: 4 tasks never started (only `skipped_budget` rows) and 1 task missing its L seed-4 run. By the pre-registered data rules incomplete tasks are excluded: the test ran on **35 tasks × 4 seeds**. No context overflow (largest root prompt 29,971 tokens, below the 30,720 that 32,768 would allow); 0 completed sub-calls (58,026 blocked attempts in arm L).
- **Reporting gap in `h131k_analysis.py` [obs]:** its `tasks_incomplete` lists only "t36" (the task missing one run); tasks with no executed run do not appear in its input (`stepa_analysis.read` skips `skipped_budget` rows), so the 4 never-started tasks are not listed. The anonymous indices t01–t36 run over the 36 tasks with ≥ 1 executed run. The script was not changed.
- Confirmatory test H-131K [obs; `tools/h131k_analysis.py` unchanged since f5652cb, run once]: fully correct (seed-averaged) **P' 17.1, L 27.1 points**; per seed P' 7, 6, 9, 2 and L 10, 9, 10, 9 of 35. **L − P' = +10.0 points; 13 tasks up, 6 down, 16 tied; exact two-sided p = 0.105 → not detected** (Holm over the one-test family "long input", α = 0.05). Mean score +10.0 points, Monte Carlo p = 0.103. Pre-registered reading: no depth-0 prompt effect ≥ the MDE detected at 131K (model-based MDE ~13 points at 40 × 4 if the noise is as at 16K; here 35 tasks, and the base rate at 131K is lower than at 16K).
- Exploratory [obs]: process (140 runs each) P' 4.25 turns, 12 ran out of turns, 1,351.3 characters per turn, 68.7 s per run (max 958.5); L 5.92 turns, 6 ran out, 2,589.3 characters, 84.5 s (max 370.9); 0 timeouts. Largest raw stdout per run: P' median 649, max 341,340 characters; L median 2,001, max 1,387,903. Tasks (of 35) with ≥ 1 turn above 2,000 / 5,000 / 8,192 / 20,000 characters: P' 10 / 4 / 4 / 3; L 34 / 21 / 11 / 4.
- Depth-1 pilot at 131K [obs; EXCLUDED, no scores; `tools/pilot_d1_131k_report.py` unchanged]: 10/10 runs ok, patches on; **93.0 s per run mean, 367.1 s max**; sub-calls **193 attempted, 193 completed, 0 failed**, no error records; sub-calls in 4 of 10 runs; 0 timeouts; 0 context overflows (root or sub-call); 2 ran out of turns; 0 event-loop tracebacks.
- Cost estimate Step A-131K, 40 × 4 [hyp]: 160 depth-1 runs × 93.0 s (pilot) = 14,880 s = 4.13 h, or × 120.8 s (H-131K arm L 84.5 s × the 16K ratio d1/d0(L) 1.43) = 19,330 s = 5.37 h; setup about 0.06 h → **about 4.2–5.4 GPU-h**; depth-1 time grows with sub-call use, which was low in the pilot (4 of 10 runs), so more sub-calls would cost more. Its d0(L) counterpart lacks 17 runs (4 tasks × 4 seeds + 1); re-running them would take about 17 × 84.5 s = 0.4 h, but whether runs added after the H-131K analysis may serve as Step A-131K's control is a design question [oq]. Quota left this week: 11.38 of 30 GPU-h.
- Not committed; the outputs of versions 9 and 10 are in no backup archive yet.

## H-131K recorded and fifth backup archive (2026-10-28; local only, 0 GPU-h)
- Confirmatory status [doc]: `docs/gap1-go-stop-rules.md`, dated note after the H-131K block (old text kept). The block says "as for option H and Step A" but its wording omits the re-run step, so the rule was ambiguous; the analysis ran on the 35 complete tasks before any re-run, following the literal wording. **The confirmatory H-131K result is the 35-task analysis (L − P' = +10.0, p = 0.105, not detected)**; any 40-task result after re-running the skipped runs is a SENSITIVITY analysis (exploratory) and cannot replace it, because the re-run decision would otherwise depend on the observed p (decision of the project lead).
- Binding counts [obs; `tools/h131k_exploratory.py`, written after the confirmatory analysis; numeric fields only]: on the 35 complete tasks, tasks (runs) with ≥ 1 turn where a cut removes more than 10 characters of stdout — P': 2,000 → 10 (10), 5,000 → 4 (4), 8,192 → 4 (4), 20,000 → 3 (3); L: 2,000 → 24 (44), 5,000 → 11 (13), 8,192 → 11 (12), 20,000 → 4 (4). Raw stdout above c at all: P' identical; L 34 (109), 21 (38), 11 (12), 4 (4). **G4 at 131K (≥ 3 tasks, compared cuts): 2,000 and 5,000 bind in both arms → testable**; this settles the pilot's caveat for 131K.
- Process notes [obs]: (1) **session-planning error**: version 10's budget assumed about 60 s per depth-0 run (pilot arm L 64.8 s, P' scaled to 54.6 s); measured 76.2 s per executed run (P' 68.7 s, L 84.5 s), so phase 1 hit its deadline with 33 runs unexecuted. (2) `h131k_analysis.py` under-reports never-started tasks (only "t36" listed; the 4 tasks without an executed run never enter its input); script unchanged.
- Records [doc]: `results/h131k.md` (aggregates only; verbatim outputs of `h131k_analysis.py`, `pilot_d1_131k_report.py`, `h131k_exploratory.py`), `results/README.md` (index, run row, total 23.50 GPU-h), `results/tables/runs_summary.csv` (row `h131k`), HANDOFF.md §1, §4, §6; go/stop rules: H-131K outcome, G4 update at 131K.
- Fifth backup archive [obs]: `rlm-repro-backup-2026-10-28.tar.gz` at the repository root (git-ignored; 280 GB free before), 776,959,262 bytes, sha256 `b8fa0f5515e1d875eb0a13fe501ccb5c705dbc23e26c8c24deeb0874d5b37214`, HANDOFF §10 command pattern after the manifest regeneration; 1,397 entries = 1,396 manifest entries + `BACKUP_MANIFEST.txt` (includes versions 9 and 10); list equal to the manifest's; an extracted copy passed `sha256sum -c` (1,396 OK), manifest byte-identical. The four earlier archives were re-hashed afterwards: unchanged. LOG.md and HANDOFF.md were edited afterwards to record it (HANDOFF §10).

## Step A at 131K and fill-in runs pre-registered (2026-10-28; local only, 0 GPU-h, before the push)
- Pre-registration [doc]: `docs/gap1-go-stop-rules.md`, "Step A at 131K (Step A-131K) and H-131K fill-in runs", APPROVED by the project lead (mentor review pending). Phase 1: the 33 skipped H-131K runs (16 P', 17 L; `tools/h131k_fillin_runs.json`), same settings → L control of Step A-131K and the 40-task H-131K **sensitivity** analysis (exploratory; `h131k_analysis.py` unchanged on version-10 + fill-in rows). Phase 2: **Step A-131K = Δ_L = d1 − d0(L)** at 131K, depth 1, library prompt, all patches and error recording, the 40 H-131K tasks, seeds 1–4, `--max-model-len 65536`; exact two-sided paired sign-flip test, mean score secondary. **Holm over {H-131K p = 0.105 fixed, Step A-131K}: detected only if p < 0.025 (rank 1), otherwise nothing is rejected.** G3 applies. Data rule: unexecuted runs re-run in the next session before any analysis; one analysis, on complete data or after that single re-run; no analysis on partial data. Exploratory: Δ_P', process, sub-call statistics and error records, binding counts (> 10 removed characters).
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `efe35d197d12da7f`): `--only-run-ids` and phase key `only`; `FILL_IN_RUNS_H131K` (33 ids, equal to the JSON); phase 1 `h131k_fillin` (depth 0, arms `Pc,L`, 20,400 s kept for phase 2), phase 2 root output (depth 1, task set `h131k`, seeds 1–4, scored); `KAGGLE_BUDGET_S 26100`. `test_r4_filter.py`, `test_subcall_errors.py`: 13/13 each.
- Analysis [obs]: `tools/stepa131k_analysis.py` (sha256 prefix `3afe7dca32283c19`), written before any run; task universe = the 40 pre-registered ids (never-started tasks are reported, unlike `h131k_analysis.py`); refuses incomplete data without `--after-rerun`. Dry run with H-131K arm P' as a stand-in for d1 (meaningless by construction): refusal without the flag (5 tasks incomplete; 16 / 17 / 16 d1 / L / P' runs missing); with it 35 tasks, −10.0 points, p = 0.104832 (= H-131K), Holm ranks applied, G3 0 tasks, binding counts equal to `h131k_exploratory.py`.
- Mock dry run [obs] (the bootstrap's own worker commands; phase 1 on the first two fill-in tasks, phase 2 on one task): phase 1 ran exactly the 9 fill-in runs of those tasks (all in the list), depth 0, arms P'/L, seeds 1–4, scored, system prompt sha256 prefixes `25241076648a8d40` / `64ba1c0e5543f4f4`, sub-calls blocked; phase 2: 4/4 runs ok, depth 1, run ids `…_d1_L20000_s{1-4}`, scored, `64ba1c0e5543f4f4`, `Connection: close`, 620 sub-calls attempted = completed; analysis on the partial mock data refused (exit 2).
- Budget [obs/hyp] from measured times × 1.3: phase 1 16 × 68.7 + 17 × 84.5 = 2,536 s → 3,297 s; phase 2 160 × 93 s = 14,880 s → 19,344 s; no run starts within 1,020 s of a phase deadline, hence the 20,400 s reserve; setup and saving about 600 s. **Estimate 4.9–6.4 GPU-h (17,800 s nominal; 22,900 s with the factor); cap 7.25 h (`--timeout 26100`)**, within the 11.38 GPU-h left this week (at least 4.13 h left after the session).

## Fill-in runs and Step A-131K = Kaggle version 11 (2026-10-28; pre-registered in 29f9f29) — Step A-131K INCOMPLETE
- Push and session [obs]: pushed 2026-10-28 12:38:53 +07 (`--accelerator NvidiaTeslaT4 --timeout 26100`) → `bnnguynhu/rlm-feasibility` **version 11**, runner sha256 prefix `efe35d197d12da7f`. Status polled every 10 min; COMPLETE at 19:40 +07. Session 05:38:59–12:37:55 UTC (`env.json`), 25,135.8 s; install 66.8 s, model download 36.6 s, vLLM start 110.0 s (`--max-model-len 65536`), phase 1 (fill-in) 1,430.8 s (deadline 5,180.6 s), phase 2 (Step A-131K) 23,481.4 s (deadline 24,149.8 s); no phase error, no model error. `kaggle quota` 18.62 → 25.61 h: **6.99 GPU-h** (estimate 4.9–6.4, cap 7.25). Shard 00007: revision `81d2f8d9…`, sha256 matches (both phases). Outputs downloaded to `outputs/stepA131k/` (861 MB, mostly trajectories) and the phase-1 folder moved to `outputs/h131k_fillin/`; kernel log `outputs/stepA131k_kernel.log`. Dataset-text scans (shard 00007, the 50 task rows of 17000206–17000255) of the 10 trackable new files: 0 hits.
- Phase 1, fill-in runs [obs]: **33/33 executed, all `ok`**; run ids equal to `tools/h131k_fillin_runs.json`; P' 16 runs, 22.6 s mean (max 38.5); L 17 runs, 62.4 s mean (max 103.6). With version 10, all 40 H-131K tasks now have P' and L × seeds 1–4 (presence checked, no scores read).
- Phase 2, Step A-131K [obs]: 160 rows; **78 executed (73 `ok`, 5 `TimeoutExceededError`), 82 `skipped_budget`** (phase-2 deadline reached; runs execute in task order, none after the first skip). Tasks (anonymous indices t01–t40 over the 40 pre-registered ids, sorted): **19 complete (t01–t19), t20 with 2 of 4 seeds, t21–t40 with no executed run.** Per executed run **301.0 s mean, 160.0 s median, 594.3 s 90th percentile, 3,879.0 s max** (budget assumed 93 s, the depth-1 pilot mean); 5 runs above 900 s, 3 above 1,020 s (1,840.9, 1,847.8, 3,879.0 s), all timeouts. Process (`tools/pilot_d1_131k_report.py` unchanged; no scores): patches on in all runs; 6.59 turns per run; 6 ran out of turns; sub-calls **42,146 attempted, 42,142 completed, 4 failed** (in 4 runs); sub-calls in 59 of 78 runs, median 9 per run, max 6,384; 0 root context overflows; the 4 failures are sub-call context overflows (HTTP 400, requests of about 115,300 tokens against 65,536; each recorded by client, handler and returned string = 12 error records); 0 event-loop tracebacks.
- **Data rule applied [doc]:** the data are incomplete, so **no Step A-131K analysis was run** (`tools/stepa131k_analysis.py` not executed) and the 40-task H-131K sensitivity analysis was not run either (the instruction made both conditional on complete data). Missing: 82 depth-1 runs (t20 seeds 3–4; t21–t40 seeds 1–4). By the pre-registered rule they are re-run in the next session before any Step A-131K analysis.
- Planning errors [obs]: (1) the depth-1 time per run at 131K over all 40 tasks (301.0 s mean) was 3.2 × the 10-task pilot mean (93.0 s; sub-calls in 4 of 10 pilot runs and 193 in total, against 59 of 78 runs and 42,146 here); the × 1.3 factor did not cover it. (2) The library's 900 s task timeout is not a hard limit: runs ended 25–2,979 s after it; the worker guard (no start within 900 + 120 s of the deadline) assumes runs stop near 900 s [hyp: the timeout is checked between turns, so one turn with many sub-calls can run long; not verified in the library source]. In this session the phase still ended 668 s before its deadline.
- Cost estimate of the re-run [hyp]: 82 runs × 301.0 s = 24,682 s = 6.86 h, × 1.3 = 8.91 h; setup about 0.06 h → **about 6.9–9.0 GPU-h**; the remaining tasks t21–t40 may differ in sub-call use and time (unknown), and single runs reached 3,879 s. Quota left this week: 4.39 of 30 GPU-h (refresh 2026-10-31 00:00, as printed by `kaggle quota`), so the re-run does not fit this week. Whether one session can hold all 82 runs within a cap, and how to bound the long runs, is open [oq].
- Not committed; the outputs of version 11 are in no backup archive yet.

## Partial Step A-131K and H-131K sensitivity recorded (2026-10-28; local only, 0 GPU-h)
- H-131K sensitivity analysis [obs; EXPLORATORY; `tools/h131k_analysis.py` unchanged (sha256 prefix `89f986757634fbbb`), run once on the version-10 rows followed by the 33 fill-in rows]: 40 tasks complete, 0 duplicates. Fully correct (seed-averaged) **P' 18.8, L 28.8 points**; per seed P' 10, 8, 9, 3 and L 13, 10, 12, 11 of 40. **L − P' = +10.0 points; 16 tasks up, 7 down, 17 tied; exact two-sided p = 0.097638 → not detected at 0.05.** Mean score +10.0 points, Monte Carlo p = 0.097135. Process (160 runs per arm): P' 4.0 turns, 12 ran out of turns, 1,218.6 characters per turn, 63.5 s per run (max 958.5); L 5.85 turns, 6 ran out, 2,423.4 characters, 82.0 s (max 370.9), 58,211 blocked sub-call attempts; 0 timeouts. Tasks with raw stdout above 2,000 / 5,000 / 8,192 / 20,000 characters: P' 10 / 4 / 4 / 3; L 39 / 23 / 12 / 4. **The confirmatory H-131K result stays the 35-task analysis (+10.0, p = 0.105)**; the script's output keys say "confirmatory" and "Holm", which here are labels of the unchanged script, not the status of this result. Task indices of this output run t01–t40 over the 40 pre-registered tasks.
- Records [doc]: `results/stepA131k-partial.md` (no Step A-131K scores: completeness, process, the 4 sub-call context overflows, the cost underestimate, the soft timeout cited as the known issue (`docs/open-issues.md` §7; `LOG.md:150`); limits [syn]: the library's metadata tells the root that a sub-LLM call handles ~100k tokens while the server accepts 65,536, so depth 1 at 131K is slightly handicapped relative to the papers' setting); `results/h131k.md` (sensitivity section next to the confirmatory result, verbatim output as Appendix D); `results/README.md` (index, run row, total 30.49 GPU-h); `results/tables/runs_summary.csv` (row `stepA131k`); HANDOFF.md §1, §2, §4, §6.
- Correction [obs] to the entry "Fill-in runs and Step A-131K = Kaggle version 11" above: its timeout bullet labels the cause "[hyp] … not verified in the library source"; the cause is a known, sourced issue: `max_timeout` is checked only between iterations (`LOG.md:150`, rlm.py:363; `docs/open-issues.md` §7).
- Sixth backup archive [obs]: `rlm-repro-backup-2026-10-28b.tar.gz` at the repository root (git-ignored; 276 GB free before), 973,828,089 bytes, sha256 `90483aa0fdb1e5e1ed1ad9f5e8a02ef8a8a79aec671892b7f5df170253de3866`, HANDOFF §10 command pattern after the manifest regeneration; 1,523 entries = 1,522 manifest entries + `BACKUP_MANIFEST.txt` (includes version 11: `outputs/h131k_fillin/`, `outputs/stepA131k/`, `outputs/stepA131k_kernel.log`); list equal to the manifest's; an extracted copy passed `sha256sum -c` (1,522 OK), manifest byte-identical. The five earlier archives were re-hashed afterwards: unchanged. LOG.md and HANDOFF.md were edited afterwards to record it (HANDOFF §10).

## Step A-131K re-run session prepared (2026-10-28; local only, 0 GPU-h; not pushed)
- Pre-registration [doc]: `docs/gap1-go-stop-rules.md`, "Step A-131K re-run session" (the single re-run of the Step A-131K data rule; no change to the test, the Holm family {H-131K p = 0.105 fixed, Step A-131K}, G3 or the data rule), with a dated outcome note for version 11 under the Step A-131K block. **Push pending the project lead's approval after the quota reset of 2026-10-31.**
- Runs [obs]: exactly the 82 version-11 rows with status `skipped_budget` (t20 seeds 3–4; t21–t40 seeds 1–4), ids only in `tools/stepa131k_rerun_runs.json` (checked: disjoint from the 78 executed ids; together the 160 pre-registered ids; file order = run order).
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `48ca82431fd9f229`; version 11 ran `efe35d197d12da7f`): `RERUN_RUNS_STEPA131K` (equal to the JSON); `PHASES` = one phase with version 11's phase-2 settings plus `only` = the 82 ids and `start_guard_s` 4,500 (version 11's phases kept as a comment); new worker flag `--start-guard-s` (default 0 = task timeout + 120 s, the behaviour of versions 1–11); `KAGGLE_BUDGET_S 41400` (11.5 h; push with `--timeout 41400`, below Kaggle's 12 h limit). Unchanged: run logic, patches, soft 900 s task timeout, server settings, locks, pinned model and dataset revisions, fatal shard check.
- Start guard [obs/syn]: worst version-11 run 3,879.0 s plus about 600 s margin, rounded up to 4,500 s (old guard 1,020 s); with setup about 220 s and 300 s kept for saving, runs may start until about 36,400 s after setup.
- Cost [hyp] from version 11's 78 run times (mean 301.0 s, median 160.0, 90th percentile 594.3, max 3,879.0): expected 82 × 301.0 = 24,685 s = 6.86 h, about **7.0 GPU-h** with setup; pessimistic (every run at the 90th percentile) 82 × 594.3 = 48,733 s = 13.5 h > cap → about 62 runs start, **11.5 GPU-h**, about 20 runs (5 tasks) missing and excluded. Resampling (82 draws from the 78 times, 100,000 repetitions, seed 20261028; assumes t21–t40 behave like t01–t20 [unv]): total 24,257 / 31,005 / 33,129 / 37,321 s at the 50th / 90th / 95th / 99th percentile; all 82 start in 98.7%. Gap 1 GPU-h since 2026-10-26: 25.60, at most 37.1 after the session; STOP RULE criterion 2 does not apply (G2 detected).
- Analysis command [doc], pre-registered: `tools/stepa131k_analysis.py` unchanged with `--after-rerun`, d1 = version-11 rows followed by the re-run rows in one file (`cat outputs/stepA131k/results.jsonl outputs/stepA131k_rerun/results.jsonl`). Dry run with H-131K arm P' as a stand-in for d1 (meaningless by construction): 40 tasks complete, 0 missing, 0 duplicates, Holm ranks applied.
- Mock dry run [obs] (the bootstrap's own worker command; tasks t20–t22; mock server; local shard 00007): 10/10 runs `ok`, exactly the re-run ids of those tasks in list order, depth 1, seeds 1–4, scored, system prompt sha256 prefix `64ba1c0e5543f4f4`, `Connection: close`, 1,550 sub-calls attempted = completed, shard hash matched; start guard with the deadline 4,400 s away: 2/2 runs skipped; 4,600 s away: 2/2 executed; `stepa131k_analysis.py` on the partial mock data refused (exit 2).
- Records [doc]: `results/stepA131k-partial.md` (next step), HANDOFF.md §6.

## Second Step A-131K re-run session allowed (2026-10-28; local only, 0 GPU-h; not pushed)
- Amendment [doc]: `docs/gap1-go-stop-rules.md`, "Amendment of 2026-10-28: up to two re-run sessions" (project lead; dated note after the re-run block, old text kept), made **before any re-run and before any Step A-131K result was computed**. The re-run may use up to two consecutive sessions, both before the single analysis. Session 2 runs only if session 1 leaves runs unexecuted, and then runs only the ids of the 82 that session 1 did not execute, with identical settings (cap 41,400 s, guard 4,500 s). **Total re-run budget at most 23 GPU-h.** The analysis runs once: on complete data, or after session 2 (d1 = version-11 + session-1 + session-2 rows). Tasks still incomplete then are excluded and reported. There is no third session. The test, the Holm family {H-131K p = 0.105 fixed, Step A-131K}, G3 and the 82 ids are unchanged; `tools/stepa131k_analysis.py` is unchanged (`3afe7dca32283c19`). Each push needs the project lead's approval. Gap 1 GPU-h since 2026-10-26: 25.60, at most 48.6 after both sessions.
- Reason [obs/hyp]: version 11's run times (wall seconds of the 78 executed runs; no scores) were resampled: 82 draws, 100,000 repetitions, seed 20261028, start window 41,400 − 219.4 − 300 − 4,500 = 36,380.6 s. **One session left runs unexecuted in 1,305 of 100,000 repetitions (1.3%); with a second session, in 0.** This assumes t21–t40 behave like t01–t20 [unv]. When session 2 was needed it had a median of 5 runs left (max 37), with totals of 1,155 / 4,589 / 14,953 s at the median / 90th percentile / max. Pessimistic case (every run at the 90th percentile, 594.3 s): about 20 runs remain, session 2 takes 11,886 s, about 3.4 GPU-h, and the re-run total is about 14.9 GPU-h. Expected cost unchanged: about 7.0 GPU-h, one session.
- What has been seen [obs]: no Step A-131K result has been computed (not Δ_L, not its p, not any aggregate of depth-1 scores). One tool output shown during the version-11 completeness check (2026-10-28; worker-log lines printed by run id) included the per-run score field of the 5 `TimeoutExceededError` runs (5 of the 78 executed runs). Those fields were not tabulated, aggregated or used, and the amendment depends only on run times.
- Runner [obs] (`kernel/run_rlm.py`, sha256 prefix `669227371d28618f`, replacing `48ca82431fd9f229`): `RERUN_SESSION = 1` and an empty `RERUN2_RUNS_STEPA131K`. The phase's `only` is the 82-id list in session 1 and the session-2 list in session 2. Import-time checks: the session is 1 or 2, and in session 2 the list must be non-empty, inside the 82 and in their order. `env.json` gains `rerun_session` and `phase_runs`. Run logic and settings are unchanged. Session 1's output is not mounted in session 2 (`kernel_sources` stays empty; self-attachment never verified, `LOG.md:837`), so the remaining ids are embedded. `test_r4_filter.py`, `test_subcall_errors.py`: 13/13 each.
- Session-2 preparation [obs]: `tools/stepa131k_rerun2_prepare.py` (sha256 prefix `7f83c8ab138d0e5c`) reads only `run_id` and `status` of session 1's `results.jsonl` and prints counts. It refuses (exit 2) rows outside the 82 ids and duplicated executed ids. With no id left it writes nothing (no session 2). With `--write` it writes `tools/stepa131k_rerun2_runs.json` and edits only the two runner lines; it refuses a runner not in its session-1 state.
- Mock test [obs] (on a copy of the runner, tasks t20–t22, mock server, local shard 00007; the real runner was not modified and no `stepa131k_rerun2_runs.json` was written). Session 1, with the deadline 4,512 s away, executed 2 runs and recorded 8 `skipped_budget`; its rows were exactly the listed ids of these tasks, in order. The prepare tool reported 80 ids left; with `--write` the runner diff was exactly the 2 changed lines (83 added = switch + list block). The session-2 phase equals session 1's except `only`. Session 2 ran 8/8 `ok`, exactly the remaining ids of these tasks in order, with 0 overlap with session 1; both sessions together cover all 10 ids. Depth 1, seeds 1–4, system prompt sha256 prefix `64ba1c0e5543f4f4`, `Connection: close`, patches on. Refusals: a second `--write` was refused; the version-11 rows were refused (78 rows outside the list, exit 2); a runner with `RERUN_SESSION = 2` and an empty list failed at import. `stepa131k_analysis.py` on the concatenated mock d1 counted 150 d1 runs missing (= 160 − 10) and refused (exit 2).
- Git bundle [obs]: `agent-harness-RLM-experiment-2026-10-28.bundle` at the repository root (new ignore rule `*.bundle`), 845,847 bytes, sha256 `228ecfd3d5fb755ddc86a41302d2511f859fc819fa086c70ae4628e57b5a07c9`, from `git bundle create … --all` at HEAD `d3f8f1e` (25 commits; ref `refs/heads/main`). `git bundle verify` reported a complete history; a clone had HEAD `d3f8f1e`, a clean `git fsck --full` and an identical tree. It backs up the files committed after the 2026-10-28b archive (commit `d3f8f1e`). The commit that records it is not in it. The earlier archives and the 2026-10-26 bundle were re-hashed afterwards: unchanged. Recorded in HANDOFF §10.
- Records [doc]: go/stop rules (amendment), `results/stepA131k-partial.md` (next step, pointers), HANDOFF.md §2, §6, §10, `.gitignore`.

## Second git bundle (2026-10-28; local only, 0 GPU-h)
- Git bundle [obs]: `agent-harness-RLM-experiment-2026-10-28b.bundle` at the repository root (git-ignored via `*.bundle`; 276 GB free before), 889,324 bytes, sha256 `bf65d1095c6097dabf69a13fe27cd44709a15e972fc526ecbd2a107a2b800cfb`, from `git bundle create … --all` at HEAD `f95684f` (26 commits; ref `refs/heads/main`). It covers commit `f95684f` (two-session re-run rule, runner `669227371d28618f`, `tools/stepa131k_rerun2_prepare.py`), which the first bundle (2026-10-28, at `d3f8f1e`) could not contain. `git bundle verify` reported a complete history; a clone had HEAD `f95684f`, a clean `git fsck --full` and a tree identical to the repository's. The first bundle, the six archives at the repository root, the archive copy in the parent folder and the 2026-10-26 bundle were re-hashed afterwards: unchanged. Recorded in HANDOFF §10. These record edits are not in the bundle. Not committed.

## Step A-131K re-run session 1 = Kaggle version 12 (2026-11-01; pre-registered in d3f8f1e, amended in f95684f) and the Step A-131K analysis
- Approval and checks [doc/obs]: the project lead approved the re-run (session 1, and session 2 only if ids remained). Check 0 initially failed because the working tree held the uncommitted second-bundle record. After commit `cf02091` ("Record second git bundle"; diff = that record only, manifest 0 failures) the tree was clean, HEAD contained `f95684f`, and the version-11 outputs were in `rlm-repro-backup-2026-10-28b.tar.gz` (archive sha256 unchanged; the 123 files of `outputs/stepA131k/` and `outputs/h131k_fillin/` in the manifest were extracted and passed `sha256sum -c`). `kaggle quota` before the push: 0.00 of 30.00 GPU-h used (refresh 2026-11-07).
- Push and session [obs]: pushed 2026-11-01 12:53:06 +07 (`kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 41400`) → `bnnguynhu/rlm-feasibility` **version 12**, runner sha256 prefix `669227371d28618f` (`RERUN_SESSION = 1`, empty session-2 list). Status polled every 15 min, without a gap; COMPLETE at the 18:53:58 +07 poll. Session 05:53:14–11:53:27 UTC (`env.json`), 21,612.3 s. Setup: install 196.1 s, model download 48.6 s (revision `cdbee75…`), vLLM start 105.0 s, sanity 6.0 s. Worker 21,251.5 s against a deadline of 40,743.7 s. No phase or model error. `env.json`: `rerun_session` 1, `phase_runs` [82], `max_model_len` 65536. Shard 00007 revision `81d2f8d9…`, sha256 matches. `kaggle quota` after: **6.01 GPU-h** (expected about 7.0, cap 11.5). Outputs in `outputs/stepA131k_rerun/` (478 MB, mostly trajectories); kernel log in `outputs/stepA131k_rerun_kernel.log`.
- Completeness [obs; `tools/stepa131k_rerun2_prepare.py` check only, `run_id` and `status` read]: **82/82 listed runs executed** (76 `ok`, 6 `TimeoutExceededError`, 0 `skipped_budget`), rows in list order, 0 rows outside the list, 0 duplicates, 0 resumed rows. **No ids remain, so there was no session 2** and the analysis ran on complete data. Re-run session process (numeric fields only): 259.1 s mean, 68.5 s median, 5,016.8 s max per run; 6 runs above 900 s, **1 above the 4,500 s start guard** (the guard did not bind in this session: the worker finished 19,492 s before its deadline); 5.48 turns; 2 ran out of turns. Sub-calls 32,225 attempted, 31,902 completed, 323 failed, in 4 runs.
- Analysis [obs]: `tools/stepa131k_analysis.py` unchanged (sha256 prefix `3afe7dca32283c19`; `stepa_analysis.py` `8f9993b9696bb75b`), run **once** as pre-registered. d0 = `outputs/h131k/results.jsonl,outputs/h131k_fillin/results.jsonl`; d1 = `outputs/stepA131k/results.jsonl` followed by `outputs/stepA131k_rerun/results.jsonl` (242 lines) in one scratch file; flag `--after-rerun`. A first attempt with `python` did not start (`command not found` in this shell; no output was produced); the same command was then run with `.venv/bin/python`. Exit 0. 40 of 40 tasks complete; 0 runs missing (d1, d0 L, d0 P'); 0 duplicates.
  - Fully correct (seed-averaged): d0(P') 18.8, d0(L) 28.8, **d1 34.4 points**; d1 per seed 18, 13, 13, 11 of 40.
  - **Confirmatory Step A-131K, Δ_L = d1 − d0(L): +5.6 points; 9 tasks up, 5 down, 26 tied; exact two-sided p = 0.222168.** Mean score secondary: +5.7 points, Monte Carlo p = 0.144739.
  - **Holm, "long input" family:** H-131K p = 0.104832 ranks 1, α = 0.025, not rejected; the procedure stops, so Step A-131K (rank 2, α 0.05) is not rejected either. **Nothing rejected; Step A-131K NOT DETECTED.**
  - **G3:** 37 of 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds (threshold 5) → passed. The script's reading is "not detected (no effect >= the MDE detected), read as recursion effect". This means sub-calls were used, so the null is about recursion that was used, not only made available: **no effect of depth 1 over depth 0 (arm L) of about the MDE or larger was detected at 131K.** The MDE caveat applies: depth-1 noise is unknown; ~13 points if it equals 16K depth-0 noise.
  - Exploratory (not part of the Holm family; no confirmatory claim): Δ_P' = d1 − d0(P') = +15.6 points, 19 up / 6 down / 15 tied, exact p = 0.021518, mean score +15.7, 40 tasks. d1 uses arm L's prompt, so Δ_P' combines the prompt difference and depth.
  - Process, exploratory: d0(P') 160 runs, 4.0 turns, 12 ran out of turns, 63.5 s mean (max 958.5), 0 timeouts. d0(L) 160 runs, 5.85 turns, 6 ran out, 82.0 s (max 370.9), 58,211 blocked sub-calls, 0 timeouts. **d1** 160 runs, 6.02 turns, 8 ran out, 1,327.7 characters per turn, 279.6 s mean (max 5,016.8), 11 timeouts (`status_not_ok` 11), 0 event-loop tracebacks.
  - Sub-calls d1, exploratory: 74,371 attempted, 74,044 completed, 327 failed. 116 runs had a completed sub-call, 8 runs a failed one. Median 8 sub-calls per run (max 9,567). 1 task never sub-called. 0 root context overflows. Error records (type and first 200 characters, aggregated):
    - 7 sub-call context overflows (HTTP 400, about 113,200–115,300 tokens requested against 65,536; each recorded by client, handler and returned string);
    - `client.acompletion` ValueError "Invalid prompt type: <class 'list'>" × 320 and returned "Error: llm() call failed - Invalid prompt type: <class 'list'>" × 160, all in 1 run of the re-run session;
    - `handler.batched` AttributeError "'OpenAIClient' object has no attribute 'last_prompt_tokens'" × 8 and the returned string × 160, in 1 run of the re-run session.
    Both new error types are new relative to version 11, which had only the 4 overflows. Their cause is open [oq]. Not verified: whether the list-prompt error comes from the root passing a list to a single-prompt call, and whether the AttributeError path involves the R6 batch-splitting patch.
  - Binding counts (> 10 removed characters in ≥ 1 turn; tasks (runs)) at 2,000 / 5,000 / 8,192 / 20,000: d0(P') 10 (10) / 4 (4) / 4 (4) / 3 (3); d0(L) 26 (47) / 12 (14) / 12 (13) / 4 (4); d1 31 (55) / 13 (15) / 9 (9) / 1 (1).
  - Verbatim script output (aggregates, error-type texts and anonymous indices only): `outputs/stepA131k_analysis.txt` (sha256 prefix `d82f788d97921113`).
- GPU-h [obs]: version 12 used 6.01. Gap 1 since 2026-10-26: 25.60 + 6.01 = 31.61 (re-run budget 23 not reached). Project total: 30.49 + 6.01 = 36.50.
- Reliability [doc]: the depth-1 results of v2 and v3 stay unreliable (batching bug; v2 also a 300 s timeout) and are not used here. The Step A-131K result above is the first complete pre-registered depth-1 test at 131K. Gap 1 remains a hypothesis; novelty is not claimed.
- Pending [doc]:
  - **dataset-text scan** of the 9 new git-trackable files (7 under `outputs/stepA131k_rerun/`, `outputs/stepA131k_rerun_kernel.log`, `outputs/stepA131k_analysis.txt`): the scratch copy of shard 00007 and the scan helpers were lost when the scratchpad was cleared, so the scan has not run; these files must not be staged before it passes;
  - records (`results/`, HANDOFF.md, go/stop rules outcome);
  - **a new dated backup archive (version 12 is in no archive yet) and a new git bundle.**
- Not committed.

## Step A-131K follow-up: error cause, sensitivity, records (2026-11-01; local only, 0 GPU-h; no Kaggle push)
- Error investigation [obs; code at d04208a; no scores read]. **Correction of the previous entry:** both new error types occurred in the **same single run**, `oolong_17000239_d1_L20000_s2` (t26 seed 2, version 12; status `ok`, 7 turns, 218.7 s; 3,503 sub-calls attempted, 3,183 completed, 320 failed), not in one run each; the request for this follow-up spoke of 2 runs, so 1 run is excluded below. Trajectory read with string literals masked; run record fields `subcall_records`, `subcall_error_*`:
  - Turn 4: the root's code passed a nested list (160 elements, each a list of prompt strings: 159 × 20 + 1 × 2 = 3,182 strings) to `llm_query_batched`. The R6 wrapper split the 160 elements into 8 chunks of 20 without changing them. `OpenAIClient.acompletion` raised ValueError "Invalid prompt type: <class 'list'>" for each element before sending (`rlm/clients/openai.py:120-128`; a prompt must be a string or a list of message dicts), so vLLM received nothing. In each chunk all prompts had failed and the sub-client had no successful call yet, so `LMHandler._handle_batched` raised AttributeError in `client.get_last_usage()` (`rlm/core/lm_handler.py:104`; `last_prompt_tokens` is set only after a success, `rlm/clients/openai.py:160`) — the bug found by the mock test of 2026-10-27 (`LOG.md:898`). Records: 160 ValueError, 8 AttributeError (one per chunk), 160 returned AttributeError strings.
  - Turn 5: one single `llm_query` succeeded. Turn 6: the same nested-list call: 160 ValueError, and now per-prompt strings "Error: llm() call failed - Invalid prompt type: <class 'list'>" × 160 (`get_last_usage` worked). Turn 7: 160 flat calls (159 × 20 + 1 × 2), 3,182 sub-calls completed; answer submitted.
  - Mock reproduction (`tools/mock_list_prompts.py`, sha256 prefix `57586397f11a8dda`; real handler and client against `tools/mock_openai.py`, runner wrappers unchanged, placeholder prompts): the recorded counts reproduced exactly; with R6 off, 1 AttributeError instead of 8 and the same 160 returned strings.
  - **Cause:** the model's own code (list of lists as prompts). The library bug only replaced the error text the root saw in turn 4; R6 only multiplied the handler-level record. No well-formed sub-call was lost. Whether the turn-4 text changed the root's behaviour: [unv]. The open question of the previous entry is resolved. The runner was not changed.
- Exploratory sensitivity [obs] (`tools/stepa131k_exploratory.py`, sha256 prefix `4e415bf1d61479c5`, written after the confirmatory analysis; reuses `stepa131k_analysis.py` and `stepa_analysis.py` unchanged; output `outputs/stepA131k_exploratory.txt`, sha256 prefix `eda155a97d2f082d`). The confirmatory result stays as reported.
  - Without the affected run (t26's d1 averaged over seeds 1, 3, 4; d0 4 seeds): Δ_L +5.6 (9 / 5 / 26, exact p = 0.2222); Δ_P' +15.6 (19 / 6 / 15, p = 0.0215). Seed-matched variant (seed 2 of t26 also dropped from both d0 arms): the same values. No number changes at the reported precision.
  - By context window (labels by sorted window id; full data): window 1 (22 tasks): P' 21.6, L 21.6, d1 28.4; Δ_L +6.8 (5 / 3 / 14, p = 0.3828), Δ_P' +6.8 (9 / 5 / 8, p = 0.5383). Window 2 (18 tasks): P' 15.3, L 37.5, d1 41.7; Δ_L +4.2 (4 / 2 / 12, p = 0.625), Δ_P' +26.4 (10 / 1 / 7, p = 0.0059). Cross-check: the task-weighted means reproduce the 40-task values (Δ_L 5.6, Δ_P' 15.6, L 28.8, d1 34.4, P' 18.8).
- Dataset-text scan [obs]: shard `data/validation-00007-of-00009.parquet` re-downloaded (HF Hub, revision `81d2f8d9349f6ff329d695f9be494051e9f05cb9`) to a fresh scratch folder: 72,444,811 bytes, sha256 `9dc9f46b…484f1b` = the expected value in `data_versions.json`. Scan (criteria of `tools/scan_dataset_text.py`: 70,163 context lines and 4,036 instance questions from all 144 shard rows; the first 80 characters of the questions of the 50 task rows 17000206–17000255; `"gold"` / `gold=` fields) of the 9 pending trackable files (7 under `outputs/stepA131k_rerun/`, `outputs/stepA131k_rerun_kernel.log`, `outputs/stepA131k_analysis.txt`) and the new `outputs/stepA131k_exploratory.txt`, `tools/stepa131k_exploratory.py`, `tools/mock_list_prompts.py`: **0 hits**. Positive controls (git-ignored files): the version-12 `results.jsonl` 82 gold fields; one version-12 trajectory 3,182 context lines and 2,610 instance questions. The record files below were scanned the same way before staging: 0 context lines, instance questions or task questions; the only gold-field matches are the word "gold" in prose (3 in HANDOFF.md, unchanged since HEAD; the others in this entry, which describes the scan criteria), no gold answers.
- Records [doc]: `results/stepA131k.md` (new; complete analysis, both verbatim outputs, error cause, limits), `results/phase1-summary.md` (new draft, one page), `results/README.md` (Phase 1 table for 16K and 131K: prompt effect, prompt-matched Δ, paper-style Δ; version-12 row; totals 36.50 GPU-h), `results/tables/runs_summary.csv` (version-12 row), `results/stepA131k-partial.md` (pointer note), `docs/gap1-go-stop-rules.md` (outcome of Step A-131K), HANDOFF.md §1, §2, §4, §6.
- Reliability [doc]: the depth-1 results of v2 and v3 stay unreliable (batching bug; v2 also a 300 s timeout) and are not used. Gap 1 remains a hypothesis; novelty is not claimed.
- Backup archive [obs]: `rlm-repro-backup-2026-11-01.tar.gz` at the repository root (git-ignored; 284 GB free before), 1,099,657,539 bytes, sha256 `56f6681c6b616aa544d904e7d91cfa9a1984a43dca1efc6a2af979e5e11ab08c`, HANDOFF §10 command pattern (run from `experiments/rlm-repro/`). **1,621 entries = 1,620 manifest entries + `BACKUP_MANIFEST.txt`**, including version 12 (`outputs/stepA131k_rerun/`, kernel log), both Step A-131K analysis outputs and the two new tools. Its list equals the manifest's path list plus the manifest; an extracted copy passed `sha256sum -c` (1,620 OK) and its manifest is byte-identical to the one in place. The six earlier archives, the archive copy in the parent folder and the three earlier bundles were re-hashed afterwards: unchanged. LOG.md, HANDOFF.md and the manifest were edited afterwards to record it, so their archived copies predate this note. One copy only (this disk).
- Commit [obs]: `8275d4b` "Record Step A-131K results and Phase 1 summary" (one line, no attribution text). Staged only the record files, the 9 scanned trackable files of version 12 and the analyses, and the two new tools; no trajectories, `results.jsonl`, vLLM logs, parquet files, PDFs or archives. Manifest 0 failures; tree clean after the commit.
- Git bundle [obs]: `agent-harness-RLM-experiment-2026-11-01.bundle` at the repository root (git-ignored via `*.bundle`), 899,798 bytes, sha256 `360df084f391f2bd405c6422bbc382fd9766e3994725022d7b8d5ca6d557deb6`, from `git bundle create … --all` at HEAD `8275d4b` (28 commits; ref `refs/heads/main`). `git bundle verify` reported a complete history; a clone had HEAD `8275d4b`, a clean `git fsck --full` and a `git ls-tree -r HEAD` identical to the repository's. Committed files only. The six earlier archives, the archive copy in the parent folder, the three earlier bundles and the 2026-11-01 archive were re-hashed afterwards: unchanged. Recorded in HANDOFF §10. These record edits (LOG.md, HANDOFF.md, manifest) are not in the bundle. Not committed.

## Phase 1 summary refined (2026-11-01; local only, 0 GPU-h)
- [doc] `results/phase1-summary.md`, two lines only. "Reading": the 16K statement kept; for 131K, the point estimates suggest the same pattern (prompt effect +10.0 of the +15.6 paper-style gain, about two thirds), neither 131K effect is significant, and the 131K prompt effect comes from one context window only. "Limits", 2-windows line: 131K window results added (L − P' 0.0 in window 1 vs. +22.2 in window 2; Δ_L +6.8 vs. +4.2; `outputs/stepA131k_exploratory.txt`) and the 16K prompt effect by window (+13.8 and +20.0, checked in `results/v5-option-h.md`, "Per context window"; their mean equals G2's +16.9). The 16K and 131K windows are different context windows. Dataset-text scan of the edited file (shard 00007): 0 hits. Committed together with the third-bundle record.
