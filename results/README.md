# Results

> **Rebuilding the tables:** `tables/build_tables.py` reads `experiments/rlm-repro/outputs/v*/metrics.csv` and `outputs/replay_v1/replay_results.jsonl`. The `metrics.csv` files are git-ignored (they contain dataset text), so **`configurations_v1_v4.csv` cannot be rebuilt from a fresh clone**. Rebuilding needs the local `outputs/` folder or the backup archive `rlm-repro-backup-2026-10-22.tar.gz`; `metrics.csv` can also be regenerated with `compare.py` from the trajectories (also not in git) and the OOLONG shard. The committed CSVs are the reference copies.

Summaries of the eight Kaggle runs of this project: four feasibility runs (v1–v4), a real-vLLM replay (R1) of a batching bug in the `rlm` library, the pre-registered option H run (v5), a depth-1 pilot with a memory check (excluded from analyses) and the pre-registered Step A depth-1 run, plus an offline power analysis. All runs use OOLONG-synth validation trec_coarse at 16K tokens (or, for R1, sub-call traffic from v3), the unmodified `rlm` library at d04208a, vLLM 0.8.5.post1 on Kaggle T4 ×2. Numbers are copied from [LOG.md](../experiments/rlm-repro/LOG.md) and [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md) and cross-checked against `outputs/v*/metrics.csv` (all aggregates matched on 2026-10-26; v5 from `outputs/v5/results.jsonl` via the pre-registered `tools/h_analysis.py`). These files contain no dataset text, gold answers, model responses or prompts from the dataset.

**Before quoting any number:**
- **Depth-1 results of v2 and v3 are UNRELIABLE** (batching bug; v2 also a 300 s sub-call timeout). Never present them as evidence for or against recursion.
- **v1 has only 5 OOLONG tasks.** **v4 is depth 0 only**; its 2,000- and 5,000-character limits are "untested" because they almost never cut output.
- **The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3 of Zhang et al.) is unexplained** ([docs/open-issues.md](../docs/open-issues.md) §4).
- **Gap 1 is a hypothesis.** v5 (option H) supports only its prompt part, at depth 0, for Qwen3-4B at 16K; the truncation and iteration-cap parts are untested (no read budget × depth data). Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

## Index
| File | Run |
|---|---|
| [v1-feasibility-8b.md](v1-feasibility-8b.md) | v1: Qwen3-8B, needle + 5 OOLONG tasks, depth 0 and 1 |
| [v2-8b-20-tasks.md](v2-8b-20-tasks.md) | v2: Qwen3-8B, 20 OOLONG tasks, depth 0 and 1 |
| [v3-4b-20-tasks.md](v3-4b-20-tasks.md) | v3: Qwen3-4B-Instruct-2507, same 20 tasks, depth 0 and 1 |
| [v4-truncation-sweep.md](v4-truncation-sweep.md) | v4: Qwen3-4B, depth 0, stdout cut 500 / 2,000 / 5,000 / 20,000 × seeds 1–2 |
| [replay-v1-event-loop.md](replay-v1-event-loop.md) | R1: real-vLLM replay of v3's sub-call sequences, baseline and `Connection: close` |
| [v5-option-h.md](v5-option-h.md) | v5: option H, depth-0 prompt P vs. L, Qwen3-4B, 40 tasks × 4 seeds (pre-registered) |
| [stepA-depth1.md](stepA-depth1.md) | Step A: depth 1 vs. depth 0 with the library prompt, Qwen3-4B, 40 tasks × 4 seeds (pre-registered); the depth-1 pilot is summarised in LOG.md and HANDOFF.md |
| [power-mde-16k.md](power-mde-16k.md) | offline power / minimum-detectable-effect analysis at 16K (no run, 0 GPU-h) |
| [tables/runs_summary.csv](tables/runs_summary.csv) | the summary table below, as CSV |
| [tables/configurations_v1_v4.csv](tables/configurations_v1_v4.csv) | aggregates per run × depth × truncation limit × seed (fully correct, mean score, turns, sub-calls, failure-mode counts, tokens) |
| [tables/replay_r1_turns.csv](tables/replay_r1_turns.csv) | R1 counts per replayed turn and repetition |
| [tables/build_tables.py](tables/build_tables.py) | rebuilds the two derived CSVs from the local outputs: `python3 -I results/tables/build_tables.py` |

## Summary of the eight runs
| Run | Date | Model | Tasks | Depths | Runs | GPU-h | Main result | Reliability |
|---|---|---|---|---|---|---|---|---|
| v1 | 2026-10-19 | Qwen3-8B | needle + 5 OOLONG @16K | 0, 1 | 12 | 0.24 | OOLONG 2/5 fully correct at both depths (40.0 vs. 40.0); needle 0 at both | **R-limited:** N = 5, no comparison meaningful; depth 1 single calls only (not hit by the bug) |
| v2 | 2026-10-19 | Qwen3-8B | 20 OOLONG @16K | 0, 1 | 40 | 1.21 | depth 0: 5/20 (25.0); depth 1: 6/20 (30.0) | depth 0 **R**; depth 1 **U** (one run lost 448 of 776 sub-calls) |
| v3 | 2026-10-19/20 | Qwen3-4B-Instruct-2507 | same 20 | 0, 1 | 40 | 0.92 | depth 0: 5/20 (25.0); depth 1: 5/20 (29.5) | depth 0 **R**; depth 1 **U** (561 of 1,612 sub-calls lost in 3 runs) |
| v4 | 2026-10-21 | Qwen3-4B-Instruct-2507 | same 20 | 0 | 160 | 2.12 | fully correct 3,3 / 3,5 / 3,4 / 3,4 of 20 at 500 / 2,000 / 5,000 / 20,000 chars (seeds 1, 2): no effect detected at 500; 2,000 and 5,000 untested | **R-limited:** depth 0 only; detects ≥ 15–20-point effects only |
| R1 | 2026-10-22 | Qwen3-4B-Instruct-2507 | v3 sub-call sequences (3 runs × 3 reps + 1 workaround pass) | sub-calls only | 24 turns | 0.40 | errors 188 / 190 / 175–187 vs. v3's 188 / 190 / 183; 0 errors with `Connection: close` | **M:** mechanism only, no task scores |
| v5 | 2026-10-26/27 | Qwen3-4B-Instruct-2507 | 40 OOLONG @16K (the 20 + 20 new) | 0 (prompt P vs. L) | 320 | 4.92 | pre-registered option H: fully correct P 25.0, L 41.9 points (seed-averaged); L − P +16.9, exact p = 0.000328 → effect detected | **R** for this setting only (depth 0; Qwen3-4B, 16K, 20,000-char cut, 12-turn cap); says nothing about depth 1, truncation or the cap |
| pilot | 2026-10-27 | Qwen3-4B-Instruct-2507 | 6 of the 40 tasks × seeds 98, 99 | 1 | 12 | 0.44 | excluded from every analysis; no scores; per-run time and sub-call counts; memory check: 65,536 starts, 131,072 refused | **M** (mechanism and cost only) |
| Step A | 2026-10-27 | Qwen3-4B-Instruct-2507 | same 40 as v5 | 1 (library prompt) | 160 | 3.96 | pre-registered: d1 38.1 vs. d0(L) 41.9 points; Δ_L −3.8, exact p = 0.373 → not detected (Holm); G3 passed (31 tasks) | **R** for this setting only; not detected ≠ no effect |
| Total | | | | | | **14.21** | 4.89 in the week ending 2026-10-24 (v1–v4, R1) and 9.32 in the week ending 2026-10-31 (v5 4.92, pilot 0.44, Step A 3.96), each of a 30 GPU-h weekly quota | |

Sources: `HANDOFF.md` §1, §4; `LOG.md:53, 136, 203, 280, 737`. Model and dataset revisions per run: [tables/runs_summary.csv](tables/runs_summary.csv).

## Reliability legend
| Code | Meaning |
|---|---|
| **R** | Reliable: no known defect affects the numbers. |
| **R-limited** | Reliable, but too small or too narrow for the comparison one might want (v1: 5 tasks; v4: depth 0 only, limits that rarely bind, ≥ 15–20-point detection floor). |
| **U** | Unreliable: a known defect (batching bug, 300 s timeout) affected the runs; the scores and any difference built on them are unknown, not bounded. Do not use as evidence. |
| **M** | Mechanism only: the run tests a software mechanism, not task performance. |

## Common setup
- Library: `alexzhang13/rlm` @ `d04208afbad29ca675ab13478c40ee8bebc84bfe` (rlms 0.1.3), unmodified; changes such as the depth-0 stub and the truncation limit are runtime patches in the runner. [Src] `LOG.md:8, 20, 261`
- Server: vLLM 0.8.5.post1 (V0 engine, XFormers, fp16), TP=2 on 2 × T4, `--max-model-len 32768`. [Src] `LOG.md:13, 60`
- Dataset: `oolongbench/oolong-synth`, `data/validation-00003-of-00009.parquet` (trec_coarse @16,384; LFS sha256 `ad294595113adc6c2bb7bbe5ef696ebddc8f32c045d7b7e4f7fd595a7f424a67`), revision `f0d59eaf…` for v1/v2 and `81d2f8d9…` for v3/v4 (byte-identical shard). [Src] `HANDOFF.md` §4
- Root settings in every run: 12 iterations (shown to the model as "Turn i/12"), root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20. [Src] `LOG.md:21, 425`
- Definitions (fully correct, depth 0 vs. `max_depth=0`, seed, tasks cut): [docs/glossary.md](../docs/glossary.md).
