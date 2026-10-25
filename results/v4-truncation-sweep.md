# v4: depth-0 truncation-limit sweep, Qwen3-4B (2026-10-21)

**Reliability: reliable (depth 0 only, no sub-calls served, unaffected by the batching bug).** Under the pre-registered rule: **no effect detected at 500 characters; 2,000 and 5,000 characters untested**, because they cut output in only 2 and 0 tasks. With 20 tasks only effects of about 15–20 points or more are detectable; a null result is not evidence of no effect. **v4 says nothing about depth 1 or the recursion effect.** [Src] `LOG.md:327-330`; `HANDOFF.md` §1

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers or model responses appear in this file.

## Purpose
Test whether the per-turn stdout truncation limit (one read-budget knob of Gap 1) changes depth-0 results at 16K tokens. [Src] `LOG.md:250-262`

## Setup
| Item | Value | Source |
|---|---|---|
| Model | `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f…`, fp16, TP=2 on T4 ×2, `--max-model-len 32768` | `LOG.md:259`; `HANDOFF.md` §4 |
| Server / library | vLLM 0.8.5.post1 (V0); rlms @ d04208a unmodified | `LOG.md:259` |
| Dataset | oolong-synth @ `81d2f8d9…`, shard validation-00003 | `HANDOFF.md` §4 |
| Depth | 0 only (paper App. C (2) prompt, unchanged; it states no number for the limit) | `LOG.md:259` |
| Truncation | runtime patch `truncation_limit()` in the runner rebinds `rlm.core.rlm.format_iteration` to the library function with `max_character_length=limit`; verified locally against the mock (limit 2,000 → the model saw 2,035 characters); library unchanged | `LOG.md:251, 261` |
| Other settings | as v3: 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20 | `LOG.md:259` |
| Runner | `kernel/run_rlm.py`, sha256 prefix `b3fc27182f04a9a5` (equal to the pushed kernel source, re-downloaded 2026-10-22) | `LOG.md:262, 339` |
| Kaggle cap | `--timeout 10800`; runs that cannot finish are written as `skipped_budget` | `LOG.md:262` |

## Tasks and seeds
The same 20 tasks as v2/v3. 8 configurations `limit:seed` = {20000, 500, 2000, 5000} × {1, 2} → 160 runs, task-major (each task runs all 8 configurations before the next). **Per-request `seed`** passed through the sampling arguments (v1–v3 had none). [Src] `LOG.md:260-261`

## Decision rule (fixed before the run) [Src] `LOG.md:271-275`
- Primary outcome: fully correct count out of 20 per configuration, with per-task pairing; mean score secondary.
- Noise reference: the two seeded 20K runs (v3 depth 0, unseeded, as a third reference).
- A limit L "changes results" only if (1) both L seeds lie outside the 20K range on the same side, (2) |mean difference| ≥ max(2 × the 20K seed gap, 3 tasks = 15 points), and (3) a two-sided sign test over tasks whose seed-averaged correctness differs gives p < 0.05.
- If L cut output in fewer than 3 tasks (≥ 1 truncated turn in either seed), L is **untested** regardless of scores.

## Time and GPU
Push 2026-10-21 15:23:01 +07; no queue; ran 08:23–10:30 UTC; 160/160 runs `ok`, none skipped. Session 7,624 s = 127.1 min, **2.12 GPU-h** (quota 2.37 → 4.49 h); estimate 124 min typical (1.7 / 2.1 / 3.0 GPU-h). Install 190.6 s, download 34.3 s, vLLM start 120.0 s; 160 runs 7,273 s (45.4 s/run). Generation median 35.8 tok/s. [Src] `LOG.md:264-291`

## Results
Aggregates: [tables/configurations_v1_v4.csv](tables/configurations_v1_v4.csv) (rows `v4`), equal to `outputs/v4/summary.txt`. [Src] `LOG.md:294-303`

| Limit (chars) | Seed | Fully correct | Mean score ×100 | Mean turns | Ran out of turns | Timeouts | Tasks cut | Turns cut | Chars printed per turn | "Label:" runs | "Answer:" runs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 1 | 3/20 | 15.1 | 5.5 | 1 | 0 | 11 | 27 | 418 | 0 | 0 |
| 500 | 2 | 3/20 | 16.2 | 5.7 | 1 | 0 | 8 | 17 | 314 | 0 | 0 |
| 2,000 | 1 | 3/20 | 15.0 | 4.7 | 1 | 0 | 0 | 0 | 340 | 0 | 0 |
| 2,000 | 2 | 5/20 | 25.2 | 5.1 | 1 | 0 | 2 | 3 | 358 | 1 | 0 |
| 5,000 | 1 | 3/20 | 15.0 | 4.7 | 1 | 0 | 0 | 0 | 340 | 0 | 0 |
| 5,000 | 2 | 4/20 | 20.2 | 4.7 | 0 | 0 | 0 | 0 | 340 | 0 | 0 |
| 20,000 | 1 | 3/20 | 15.0 | 4.7 | 1 | 0 | 0 | 0 | 340 | 0 | 0 |
| 20,000 | 2 | 4/20 | 20.2 | 4.7 | 0 | 0 | 0 | 0 | 340 | 0 | 0 |

Reference: v3 depth 0 (unseeded, other session, same tasks and settings): 5/20. [Src] `LOG.md:304`

### Decision-rule outcome [Src] `LOG.md:306-310`; `outputs/v4/decision.txt` (re-run 2026-10-26 with `tools/v4_decision.py`: identical output)
| Limit | Tasks cut (either seed) | Criterion 1 (outside 20K range [3, 4]) | Criterion 2 (\|diff\| ≥ 3 tasks) | Criterion 3 (sign test) | Verdict |
|---|---|---|---|---|---|
| 500 | 14 | false (3, 3) | false (0.5) | false (up 2 / down 3, p = 1.0) | **no change detected (within noise)** |
| 2,000 | 2 | – | – | – | **untested** (< 3 tasks cut) |
| 5,000 | 0 | – | – | – | **untested** |

Noise: 20K seed 1 vs. seed 2 = 3 vs. 4 fully correct (gap 1), 5 tasks flip. [Src] `LOG.md:307`

### Re-check with v3 as a third reference (after the run) [Src] `LOG.md:332-334`
References 3, 4 and 5 of 20 (range 3–5, maximum gap 2) give a criterion-2 threshold of max(2 × 2, 3) = 4 tasks (20 points). All limits lie inside 3–5; differences from the reference mean 4.0 are 1.0, 0.0 and 0.5. Verdicts unchanged.

### Correction (2026-10-22) [Src] `LOG.md:321-325`
A one-off chat command cut score strings to 4 characters, so a tiny partial score was read as fully correct ("limit 500 seed 1: lost 3"; correct value 2). Recomputed from exact values: no number in the tables above changes. `compare.py` and `tools/v4_decision.py` were not affected.

## Observed behaviours (supplementary, not part of the rule) [Src] `LOG.md:312-317, 646-647`
- **Seeded runs were deterministic:** every run with no truncated turn was identical to the same-seed 20K run (2000:1, 5000:1 and 5000:2 on 20/20 tasks; 2000:2 on 18/20; 500 on 9/20 and 12/20); every diverging run diverged on the turn right after its first truncated turn.
- **Same-seed effect of 500:** seed 1 — 11 runs diverged, 2 tasks gained, 2 lost; seed 2 — 8 diverged, 0 gained, 1 lost; net −1 over 40 paired runs. Truncated runs took more turns (6.1 → 7.6 and 4.8 → 7.3).
- **Characters printed per turn** stayed similar at 500 (314–418) and 20K (340): the model was not told the limit and did not print less [Hyp: it does not adapt within 12 turns].
- **"Label:" / "Answer:" searches:** 0 runs in 7 of 8 configurations (1 in 2000:2) vs. 3 in v3's unseeded run; the seeded 20K runs show 0, so the drop is sampling variation, not the limit [Hyp].
- **Bare-expression blocks** (output silently discarded): 27% (25/94) and 39% (37/94) of blocks in the 20K seeds 1/2.
- Maximum stdout per block in the 20K runs: 1,617 and 2,222 characters, far below 20,000.
- Ran out of turns: 6 of 160 runs; 6 final answers were unexecuted code blocks. [Src] `LOG.md:426`

## What it shows and does not show
- **Shows [Src]:** at 16K tokens, depth 0, Qwen3-4B, a 500-character cut had no detectable effect under the pre-registered rule; seeded runs are deterministic, so paired comparisons isolate a setting's effect.
- **Shows [Src]:** the realistic limits (2,000, 5,000, 20,000) almost never bind at 16K, so they cannot be tested at this length.
- **Does not show:** any effect smaller than about 15–20 points; anything at depth 1; the read budget × depth interaction (Gap 1); the iteration cap or the depth-0 prompt; inputs where the cut binds. [Src] `LOG.md:330, 405`

## Pointers
- LOG.md: "v4 plan" (line 250), "Run v4" (256), "Decision rule" (271), "v4 results" (293), "Decision rule outcome" (306), "Supplementary observations" (312), "v4 review and corrections" (319), "Option H1" (644).
- Outputs (relative to `experiments/rlm-repro/`): `outputs/v4/summary.txt`, `outputs/v4/decision.txt`, `env.json`, `timings.json`, `vllm_qwen3-4b-instruct-2507.log`, `worker.log`; `outputs/v4_kernel.log`. Not in git: `outputs/v4/trajectories/`, `results.jsonl`, `metrics.csv` (dataset text).
