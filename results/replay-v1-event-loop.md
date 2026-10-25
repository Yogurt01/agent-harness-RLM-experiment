# R1: real-vLLM replay of the event-loop failure (2026-10-22)

**Reliability: reliable for the mechanism only.** R1 replays sub-call traffic; it runs no tasks and produces **no task scores**, so it says nothing about the depth-1 results of v2/v3 or about the recursion effect. [Src] `LOG.md:777`

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, prompts or model responses appear in this file.

## Purpose
Check on a real vLLM server, with the same client stack and the unmodified library, whether v3's lost sub-calls come from the batching bug (event loop closed on reused keep-alive connections), and whether `default_headers={"Connection": "close"}` removes it. [Src] `LOG.md:656-662`

## Setup
| Item | Value | Source |
|---|---|---|
| Kernel | new private script kernel `bnnguynhu/rlm-eventloop-replay`, version 1; uploaded file `kernel_replay/replay_vllm.py` (48,811 bytes, sha256 prefix `9385d7eb68fb56c6`), built from `replay_vllm_src.py` + lock files + `replay_spec.json` | `LOG.md:682-690` |
| Hardware | Kaggle T4 ×2, tensor parallel 2, internet on | `LOG.md:701` |
| Model | `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f…`, fp16, `--max-model-len 32768`, `--gpu-memory-utilization 0.90`, `--seed 0` | `LOG.md:701`; `HANDOFF.md` §4 |
| Server | vllm 0.8.5.post1, torch 2.6.0, transformers 4.51.3; **per-request logging on** (no `--disable-log-requests`, `--max-log-len 80`) | `LOG.md:701, 741` |
| Client | rlms @ d04208a unmodified (`OpenAIClient` + `LMHandler` + `LocalREPL`), openai 3.35.1, httpx 0.28.1; batch concurrency 16, keep-alive expiry 5 s (library defaults) | `LOG.md:701` |
| Sub-call sampling | as v3: temperature 0.7, top_p 0.8, top_k 20, max_tokens 1024, non-thinking; no per-request seed | `LOG.md:701` |
| Credentials | none needed (public model, local server, placeholder API key) | `LOG.md:726-729` |

## What was replayed [Src] `LOG.md:703, 717-724`
- The sub-call sequences of three v3 depth-1 runs (14000057, 14000020, 14000049): exact batch sizes and order from the runner records; pauses between turns from the trajectories (14000020: 9.6 s before turn 4, 14.0 s before turn 5; 14000049: 13.2 s before turn 7); prompts = each turn's logged prompts cycled to the attempted count (the failed prompts were never logged).
- 3 baseline repetitions, then 1 pass with `Connection: close`. 14000049's 388 sequential single calls were cut to 40.
- Root generation was replaced by sleeps of the measured length; no tasks, no scoring.
- Pre-registered expectations and acceptance ranges were fixed before the push; the 14000020 "confirmed" range was tightened to 186–192 at approval. [Src] `LOG.md:705-713, 731-732`

## Time and GPU
Push 2026-10-22 12:30:52 +07; started immediately; complete about 12:55 +07; all 24 replayed turns written. Install 214.0 s, download 29.4 s, vLLM start 125.0 s, replay 1,056.8 s; session 1,425.5 s = 23.8 min, **0.40 GPU-h** (quota 4.49 → 4.89 h); estimate 22–26 min, 0.35–0.45 GPU-h. The live log endpoint returned nothing while the kernel ran. [Src] `LOG.md:737-743`

## Results
Per-turn rows: [tables/replay_r1_turns.csv](tables/replay_r1_turns.csv). [Src] `LOG.md:745-757`

| Run / turn | Workaround | Attempted | Errors (reps 1 / 2 / 3) | v3 lost | vLLM received | Completed (200) | Stderr traceback |
|---|---|---|---|---|---|---|---|
| 14000057 t3 | no | 388 | 188 / 188 / 188 | 188 | 339 / 338 / 343 | 200 / 200 / 200 | no / yes / yes |
| 14000020 t3 | no | 20 | 0 / 0 / 0 | 0 | 20 | 20 | no |
| 14000020 t4 | no | 20 | 1 / 1 / 1 | 1 | 19 | 19 | no |
| 14000020 t5 | no | 388 | 189 / 189 / 189 | 189 | 338 / 341 / 346 | 199 | no |
| 14000049 t6 | no | 388 | 183 / 175 / 187 | 183 | 336 / 349 / 348 | 205 / 213 / 201 | yes / yes / yes |
| 14000049 t7 (single calls) | no | 40 | 0 / 0 / 0 | 0 (of 388) | 40 | 40 | no |
| all six turns | **`Connection: close`** | 388, 20, 20, 388, 388, 40 | **0 in every turn** | – | = attempted | = attempted | yes in 1 turn (14000020 t5) |

- Every baseline error was "Error: llm() call failed - Event loop is closed" (1,679 errors in total).
- Whole vLLM log: 4,600 "Received request" = 3,297 completed + 1,303 "Aborted request"; 0 non-200 responses. **Of the 1,679 failed calls, 1,303 (78%) reached vLLM and were aborted, and 376 (22%) were never received; none completed.** The per-turn split is approximate (41 request lines fell outside the counting windows); the whole-log totals are exact.
- Completed requests equal logged calls in every turn (24/24).

### Against the pre-registered criteria [Src] `LOG.md:759-767`
| Run | Count vs. range | Server lines = logged? | Verdict |
|---|---|---|---|
| 14000057 | 188 / 188 / 188 in 178–188 ✔ | no (received 338–343 vs. 200 logged); completed = logged ✔ | counts confirmed; server-side criterion not met |
| 14000020 | 190 / 190 / 190 in 186–192 ✔; turn 3 = 0 ✔ | no; completed = logged ✔ | counts confirmed; server-side criterion not met |
| 14000049 batched | 183 ✔, **175 ✘** (below 182–188), 187 ✔ | no; completed = logged ✔ | partly confirmed |
| 14000049 single calls | 0 / 0 / 0 ✔ | yes | confirmed |
| Workaround | 0 errors in all 6 turns, logged = attempted ✔ | yes, no aborts ✔ | accepted |

The rule's "confirmed" required all conditions; since the server-side condition failed for every failing turn, no run with errors meets the full definition, and the rule defined no category for that case. [Src] `LOG.md:767`

## Observed behaviours and failure modes
- The failure pattern on real vLLM matches v3: 14000057 188 (v3 188), 14000020 0/1/189 (v3 0/1/189), 14000049 175–187 (v3 183), single calls 0. [Src] `LOG.md:770`
- The earlier prediction "failed calls never reach the server" was **wrong**: 78% were received and aborted; in v3 only completions were visible because request logging was off. [Src] `LOG.md:774`
- 14000049's count varies between repetitions (175–187) [Src]; latency-dependent connection expiry is a hypothesis [Hyp]. `LOG.md:775`
- With `Connection: close`, 1 of 6 turns still printed an asyncio traceback ending in "RuntimeError: Event loop is closed" to stderr, with no failed call; in a real RLM run that stderr would reach the root model and count as an error turn [Hyp, from code]. **This must be resolved before any depth-1 re-run.** [Src] `LOG.md:776`; `HANDOFF.md` §3

## What it shows and does not show
- **Shows [Src]:** the batching bug is real on vLLM 0.8.5.post1 with the unmodified library; failed calls are never completed by the server; `Connection: close` removed the failures in this replay (0 of 1,244 calls failed).
- **Does not show [Src] `LOG.md:777`:** any task score (fixed depth-1 runs would follow different trajectories, so no depth-1 − depth-0 claim follows); v2's 300 s client timeout and its 60 later losses (not replayed); exact behaviour of the failed v3 prompts (approximated); behaviour with a busy server (root generation replaced by sleeps; 40 of 388 single calls).

## Pointers
- LOG.md: "Kaggle plan: real-vLLM replay" (line 656), "Final plan summary" (680), "Replay: approved" (731), "Replay Kaggle run" (734), "Replay R1 results" (740).
- Outputs (relative to `experiments/rlm-repro/`): `outputs/replay_v1/` (`replay_results.jsonl`, `timings.json`, `env.json`, freezes, `rlm-eventloop-replay.log`), `outputs/replay_kernel.log`. Not in git: `outputs/replay_v1/vllm.log`, `kernel_replay/replay_spec.json` and `kernel_replay/replay_vllm.py` (dataset text; on disk and in the backup archive only).
