# Results

> **Rebuilding the tables:** `tables/build_tables.py` reads `experiments/rlm-repro/outputs/v*/metrics.csv` and `outputs/replay_v1/replay_results.jsonl`. The `metrics.csv` files are git-ignored (they contain dataset text), so **`configurations_v1_v4.csv` cannot be rebuilt from a fresh clone**. Rebuilding needs the local `outputs/` folder or the backup archive `rlm-repro-backup-2026-10-22.tar.gz`; `metrics.csv` can also be regenerated with `compare.py` from the trajectories (also not in git) and the OOLONG shard. The committed CSVs are the reference copies.

Summaries of the fourteen Kaggle runs of this project: four feasibility runs (v1–v4), a real-vLLM replay (R1) of a batching bug in the `rlm` library, the pre-registered option H run (v5), a depth-1 pilot with a memory check (excluded from analyses), the pre-registered Step A depth-1 run, the pre-registered arm P' depth-0 run a long-input depth-0 pilot (excluded from analyses) the pre-registered option H run at 131K with a depth-1 pilot, a session with the H-131K fill-in runs and a partial Step A at 131K, the pre-registered re-run session that completed Step A at 131K, and the pre-registered oracle sub-call run at 16K, plus an offline power analysis. A one-page plain-language summary of Phase 1 is in [phase1-summary.md](phase1-summary.md). All runs use OOLONG-synth validation trec_coarse at 16K tokens (the long-input pilot: 65,536 and 131,072; H-131K and Step A-131K: 131,072; R1: sub-call traffic from v3), the unmodified `rlm` library at d04208a, vLLM 0.8.5.post1 on Kaggle T4 ×2. Numbers are copied from [LOG.md](../experiments/rlm-repro/LOG.md) and [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md) and cross-checked against `outputs/v*/metrics.csv` (all aggregates matched on 2026-10-26; v5 from `outputs/v5/results.jsonl` via the pre-registered `tools/h_analysis.py`). These files contain no dataset text, gold answers, model responses or prompts from the dataset.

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
| [pclean.md](pclean.md) | arm P': depth-0 prompt P without the metadata sub-LLM sentence vs. P, Qwen3-4B, 40 tasks × 4 seeds (pre-registered) |
| [pilot-long.md](pilot-long.md) | long-input depth-0 pilot: does the read cut bind at 65,536 and 131,072 tokens? (no scores; G4) |
| [h131k.md](h131k.md) | H-131K: option H (L vs. P') at 131,072 tokens, 35 complete tasks × 4 seeds (pre-registered), plus a depth-1 pilot at 131K (no scores) and the 40-task sensitivity analysis after the fill-in runs (exploratory) |
| [stepA131k-partial.md](stepA131k-partial.md) | Step A-131K, partial: 78 of 160 depth-1 runs at 131K executed (version 11); completeness, process and cost only (no scores) |
| [stepA131k.md](stepA131k.md) | Step A-131K, complete (versions 11 and 12): depth 1 vs. depth 0 (L) at 131K, 40 tasks × 4 seeds (pre-registered); error-cause analysis, sensitivity and window-level results (exploratory) |
| [oracle.md](oracle.md) | oracle sub-call experiment (version 13): Step A at 16K with single-question sub-calls answered by the gold label, d1_oracle vs. d1, 40 tasks × 4 seeds (pre-registered, family "mechanism"); determinism check and run groups (exploratory) |
| [phase1-summary.md](phase1-summary.md) | one-page plain-language summary of Phase 1 (16K and 131K) |
| [coverage-analysis.md](coverage-analysis.md) | exploratory: how much of each task's context the root and its sub-calls saw (coverage per arm at 16K and 131K), its association with correctness, and arm differences at matched coverage (no confirmatory claim) |
| [mechanism-analysis.md](mechanism-analysis.md) | exploratory: rule-based code strategies per arm (16K and 131K) and label accuracy of single-question depth-1 sub-calls against the shards' gold labels (no confirmatory claim) |
| [power-mde-16k.md](power-mde-16k.md) | offline power / minimum-detectable-effect analysis at 16K (no run, 0 GPU-h) |
| [tables/runs_summary.csv](tables/runs_summary.csv) | the summary table below, as CSV |
| [tables/configurations_v1_v4.csv](tables/configurations_v1_v4.csv) | aggregates per run × depth × truncation limit × seed (fully correct, mean score, turns, sub-calls, failure-mode counts, tokens) |
| [tables/replay_r1_turns.csv](tables/replay_r1_turns.csv) | R1 counts per replayed turn and repetition |
| [tables/build_tables.py](tables/build_tables.py) | rebuilds the two derived CSVs from the local outputs: `python3 -I results/tables/build_tables.py` |

## Summary of the fourteen runs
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
| P' | 2026-10-27 | Qwen3-4B-Instruct-2507 | same 40 as v5 | 0 (prompt P without the metadata sub-LLM sentence) | 160 | 2.40 | pre-registered test 3: P' 26.9 vs. P 25.0 points; P' − P +1.9, exact p = 0.788 → not detected (Holm over three) | **R** for this setting only; not detected ≠ no effect |
| pilot long | 2026-10-27 | Qwen3-4B-Instruct-2507 | 10 tasks each @65,536 and @131,072 (seed 20261027) | 0 (arm L) | 20 | 0.50 | excluded from every analysis; no scores; 2,000 / 5,000 / 20,000 cuts bind in 9 / 4 / 1 of 10 tasks (65,536) and 8 / 5 / 0 (131,072); 0 overflows; G4 (corrected) testable at both lengths | **M** (feasibility only); 5,000 cut binds substantively in 2 of 10 tasks |
| H-131K | 2026-10-27/28 | Qwen3-4B-Instruct-2507 | 40 OOLONG @131,072 (non-pilot); 35 complete | 0 (P' vs. L); then depth-1 pilot (10 tasks, seed 96) | 287 + 10 | 6.39 | pre-registered (family "long input"): P' 17.1, L 27.1 points on 35 tasks; L − P' +10.0, exact p = 0.105 → not detected; 33 runs skipped (budget); depth-1 pilot: 193/193 sub-calls ok, 93.0 s mean per run | **R** for this setting only, 35 of 40 tasks; not detected ≠ no effect |
| Step A-131K + fill-in | 2026-10-28 | Qwen3-4B-Instruct-2507 | the 40 H-131K tasks @131,072 | 0 (33 H-131K fill-in runs); 1 (library prompt) | 33 + 78 (82 skipped) | 6.99 | fill-in 33/33 ok → H-131K complete on 40 tasks: sensitivity (exploratory) L − P' +10.0, exact p = 0.098, not detected; Step A-131K **incomplete** (19 of 40 tasks complete), no analysis, no scores; 301.0 s mean per depth-1 run (pilot 93.0 s), 42,146 sub-calls, 4 failed (context overflow at 65,536) | fill-in **R**; Step A-131K **M** for this session alone (completed by the re-run, next row) |
| Step A-131K re-run | 2026-11-01 | Qwen3-4B-Instruct-2507 | the 82 Step A-131K runs version 11 did not execute (t20 seeds 3–4, t21–t40) | 1 (library prompt) | 82 | 6.01 | 82/82 executed (76 ok, 6 timeouts), no second session; pre-registered analysis on complete data: d1 34.4 vs. d0(L) 28.8 points; Δ_L +5.6, exact p = 0.222 → not detected (Holm, nothing rejected); G3 passed (37 tasks); exploratory Δ_P' +15.6 (p = 0.022) | **R** for this setting only; not detected ≠ no effect |
| oracle | 2026-11-02 | Qwen3-4B-Instruct-2507 | same 40 as v5 | 1 (library prompt; single-question sub-calls answered with the gold label) | 160 | 3.25 | pre-registered (family "mechanism"): d1_oracle 50.6 vs. d1 (Step A) 38.1 points; d1_oracle − d1 +12.5, exact p = 6.1e-05 → detected; secondary (18 tasks) +23.6, p = 0.000488; oracle-use condition met (18 tasks); the 109 runs without oracle replies identical to Step A | **R** for this setting only; upper bound for one sub-call type, not a method; format and accuracy not separated |
| Total | | | | | | **39.75** | 4.89 in the week ending 2026-10-24 (v1–v4, R1), 25.60 in the week ending 2026-10-31 (v5 4.92, pilot 0.44, Step A 3.96, P' 2.40, long-input pilot 0.50, H-131K 6.39, Step A-131K + fill-in 6.99; `kaggle quota` shows 25.61 h, rounding) and 9.26 in the week ending 2026-11-07 (Step A-131K re-run 6.01, oracle 3.25), each of a 30 GPU-h weekly quota | |

Sources: `HANDOFF.md` §1, §4; `LOG.md:53, 136, 203, 280, 737`; `LOG.md`, "Arm P' = Kaggle version 8", "Long-input depth-0 pilot = Kaggle version 9", "H-131K and depth-1 pilot at 131K = Kaggle version 10", "Fill-in runs and Step A-131K = Kaggle version 11", "Step A-131K re-run session 1 = Kaggle version 12 … and the Step A-131K analysis", "Oracle sub-call experiment run (version 13) and analysed". Model and dataset revisions per run: [tables/runs_summary.csv](tables/runs_summary.csv).

## Phase 1 table: 16K and 131K
Qwen3-4B-Instruct-2507, OOLONG trec_coarse, 40 tasks × seeds 1–4 per length (different tasks at the two lengths), 20,000-character cut, 12-turn cap; fully correct, seed-averaged per task, points; exact two-sided paired sign-flip test. **Prompt effect** = L − (paper-style depth-0 prompt); **prompt-matched Δ** = Δ_L = d1 − d0(L) (d1 uses arm L's prompt); **paper-style Δ** = d1 − d0(paper-style prompt), which equals the sum of the other two by construction. At 16K the paper-style prompt is P (adapted Zhang App. C (2), as implemented); at 131K only P' (P without the metadata sub-LLM sentence) was run; at 16K P' − P was +1.9 (p = 0.788, not detected). [Src] [v5-option-h.md](v5-option-h.md), [stepA-depth1.md](stepA-depth1.md), [pclean.md](pclean.md), [h131k.md](h131k.md), [stepA131k.md](stepA131k.md), [oracle.md](oracle.md). The oracle row compares two depth-1 arms (d1_oracle answers single-question sub-calls with the gold label); its cells are placed under the closest columns and labelled.
| Length | Base rates d0(paper-style) / d0(L) / d1 | Prompt effect | Prompt-matched Δ (Δ_L) | Paper-style Δ | G3 |
|---|---|---|---|---|---|
| 16,384 tokens | P 25.0 / L 41.9 / d1 38.1 | L − P **+16.9**, p = 0.000328: **detected** (confirmatory, Holm over three) | **−3.8**, p = 0.373: **not detected** (confirmatory) | Δ_P +13.1, p = 0.010 (exploratory) | passed (31 tasks) |
| 131,072 tokens | P' 18.8 / L 28.8 / d1 34.4 | L − P' **+10.0**, p = 0.105 on 35 tasks: **not detected** (confirmatory, "long input" family); 40-task sensitivity +10.0, p = 0.098 (exploratory) | **+5.6**, p = 0.222: **not detected** (confirmatory, Holm: nothing rejected) | Δ_P' +15.6, p = 0.022 (exploratory) | passed (37 tasks) |
| 16,384 tokens, oracle sub-calls (family "mechanism"; not a prompt or depth comparison) | d1 38.1 / d1_oracle 50.6 (d0(L) 41.9) | — | not Δ_L: d1_oracle − d1 **+12.5**, p = 6.1e-05: **detected** (confirmatory; secondary on 18 tasks +23.6, p = 0.000488); d1_oracle − d0(L) +8.8, p = 0.011 (exploratory) | — | oracle-use condition met (18 tasks) |

[Syn] At both lengths the large depth-1 "gain" over the paper-style depth-0 prompt (+13.1, +15.6) is mostly the depth-0 prompt difference; with the prompts matched, no depth-1 effect of at least the MDE (about 13 points, if depth-1 noise equals 16K depth-0 noise; unverified at 131K) was detected. The 131K prompt effect was not detected either, although its estimate (+10.0) is positive. Not detected ≠ no effect. One model, one read budget; Gap 1's read-budget part is untested. At 16K, answering single-question sub-calls with gold labels raised d1 by +12.5 points (all of it in the 51 runs that use such sub-calls), so the sub-model's labels (or their format) limit that strategy; this is an upper bound, not a method ([oracle.md](oracle.md)). Overview: [phase1-summary.md](phase1-summary.md).

## Phase 1 at 16K: depth-1 effect against three depth-0 baselines
Qwen3-4B-Instruct-2507, OOLONG trec_coarse at 16K, the same 40 tasks × seeds 1–4, 20,000-character cut, 12-turn cap. Δ = d1 (Step A, library prompt) − d0 (baseline); fully correct, seed-averaged per task, points; exact two-sided paired sign-flip test. Only Δ_L is prompt-matched and confirmatory. [Src] [stepA-depth1.md](stepA-depth1.md), [pclean.md](pclean.md)
| Depth-0 baseline | d0 | Δ = d1 − d0 (d1 = 38.1) | Up / down / tied | Exact p | Status |
|---|---|---|---|---|---|
| L (library prompt, sub-calls blocked; v5) | 41.9 | **−3.8** | 6 / 10 / 24 | 0.373 | **confirmatory** (test 2): not detected (Holm); 95% CI [−10.6, +2.5] (exploratory) |
| P' (adapted App. C (2), no metadata sub-LLM sentence) | 26.9 | +11.2 | 15 / 7 / 18 | 0.089 | exploratory; mixes recursion with the prompt effect |
| P (adapted App. C (2) as implemented; v5) | 25.0 | +13.1 | 16 / 5 / 19 | 0.010 | exploratory; mixes recursion with the prompt effect; 95% CI [+4.4, +22.5] |

Confirmatory tests between the depth-0 baselines (Holm over three): L − P +16.9 (p = 0.000328, detected); P' − P +1.9 (p = 0.788, not detected). [Syn] The size of the depth-1 "gain" depends mainly on which depth-0 prompt it is measured against; with the prompts matched (Δ_L) no recursion effect of at least the MDE (about 13 points) was detected. This holds at this setting only and is not evidence about Gap 1's truncation or iteration-cap parts (untested).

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
