# Diagnosis S: systematic label errors (Kaggle, 2026-12-10; 0.45 GPU-h)

**Status: METHOD_4B_DEFINITIONS (registered in `05dc307`, approved in `70d0449`; one Kaggle run, one analysis run).**
- **This is a DIAGNOSIS, NOT A METHOD.** The units were chosen with gold labels and with the 4B model's own past errors. No number here is evidence for the accuracy of a method; the decision only says which registration comes next.
- **Decision (registered rule; parser 2, pooled S1 + K131):** arm (d) fixes (systematic units right 55.73% ≥ 50%; control units broken 2.90% ≤ 5%) → register the method "label definitions in the 4B prompt" in a new registration with units not chosen by gold. Arms (a), (b) and (c) do not fix.
- **Flags:** none. BATCH_CONTEXT not set (arm (a) 28.35% < 50%); not INCOMPLETE (every arm 830 of 830 requests answered); no NO_DECISION.

[Src] `experiments/rlm-repro/outputs/sd_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Diagnosis S: systematic label errors"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)). Novelty is not claimed.

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted in this run. No dataset text, gold answers, label names, model responses or prompts appear here; label codes are g0–g5 (index in the sorted lower-case label set), "u" = no label.

## Run [obs]
| Item | Value |
|---|---|
| Kernel | `bnnguynhu/rlm-diagnosis-s` version 1, pushed 2026-12-10 03:51 +07, once; status COMPLETE |
| Kernel file | `sd_vllm.py` sha256 `2dfc5db79de75ac9446141ace8a8c96e39dbf3a67c16b37938b43297c358fa45`, 103,802 bytes (rebuilt from the pinned inputs before the push; the run's `env.json` records the same sha256) |
| Time | 1,613.5 s in the kernel (cap 7,200 s); Kaggle quota 0.14 h → 0.59 h used = **0.45 GPU-h** |
| Requests | 3,320 = 4 arms × 830 (166 batches × 5 seeds); every arm sent 830, 0 skipped at the deadline, 0 errors |
| Replies | `replies.jsonl` 3,320 lines, all valid JSON, 3,320 unique keys; 0 error rows, 0 empty replies, 0 cut at the length limit, 1 attempt each; served model as registered per arm |
| Kernel log (counts only) | 43 lines; 0 Traceback, 0 "INFRASTRUCTURE ERROR", 0 "Error", 0 "failed"; sanity requests of both models passed |
| Raw output | outside the repository (`../analysis-raw/sd/`, not committed) |
| Analysis | `tools/sd_analysis.py` run once (exit 0, empty stderr); no deviation |

## Per arm, parser 2 (primary) [obs]
sys = systematic units (S1 87, K131 742, pooled 829); ctrl = control units (same counts). Right / old = % of systematic units whose 5-seed majority equals gold / the old wrong code; g2 → g1 = right among systematic units with gold g2 and old wrong code g1 (S1 24, K131 226, pooled 250); broken = % of control units whose majority differs from gold.

| Arm | Set | sys right % | sys old % | g2 → g1 right % | ctrl broken % | fixes (pooled) |
|---|---|---|---|---|---|---|
| (a) 4B | S1 | 27.59 | 55.17 | 12.50 | 3.45 |  |
| (a) 4B | K131 | 28.44 | 54.72 | 26.55 | 2.96 |  |
| (a) 4B | pooled | 28.35 | 54.76 | 25.20 | 3.02 | no |
| (d) 4B + definitions | S1 | 45.98 | 39.08 | 50.00 | 3.45 |  |
| (d) 4B + definitions | K131 | 56.87 | 31.54 | 69.91 | 2.83 |  |
| (d) 4B + definitions | pooled | 55.73 | 32.33 | 68.00 | 2.90 | **yes** |
| (b) 8B | S1 | 41.38 | 42.53 | 45.83 | 13.79 |  |
| (b) 8B | K131 | 37.20 | 42.32 | 42.48 | 14.82 |  |
| (b) 8B | pooled | 37.64 | 42.34 | 42.80 | 14.72 | no |
| (c) 8B + definitions | S1 | 58.62 | 29.89 | 83.33 | 8.05 |  |
| (c) 8B + definitions | K131 | 60.65 | 24.12 | 87.61 | 8.76 |  |
| (c) 8B + definitions | pooled | 60.43 | 24.73 | 87.20 | 8.69 | no |

## Stability over the 5 seeds, parser 2 [obs]
Mean agreement = mean over units of (count of the modal outcome) / 5; all 5 = % of units with all 5 seeds equal.

| Arm | Set | sys mean agreement | sys all 5 % | ctrl mean agreement | ctrl all 5 % |
|---|---|---|---|---|---|
| (a) 4B | S1 | 0.9632 | 89.66 | 0.9954 | 98.85 |
| (a) 4B | K131 | 0.9698 | 89.89 | 0.9951 | 98.52 |
| (a) 4B | pooled | 0.9691 | 89.87 | 0.9952 | 98.55 |
| (d) 4B + definitions | S1 | 0.9839 | 95.40 | 1.0000 | 100.00 |
| (d) 4B + definitions | K131 | 0.9841 | 94.61 | 0.9976 | 99.33 |
| (d) 4B + definitions | pooled | 0.9841 | 94.69 | 0.9978 | 99.40 |
| (b) 8B | S1 | 0.9678 | 88.51 | 0.9793 | 93.10 |
| (b) 8B | K131 | 0.9461 | 82.75 | 0.9706 | 90.30 |
| (b) 8B | pooled | 0.9484 | 83.35 | 0.9715 | 90.59 |
| (c) 8B + definitions | S1 | 0.9724 | 91.95 | 1.0000 | 100.00 |
| (c) 8B + definitions | K131 | 0.9763 | 92.86 | 0.9916 | 97.30 |
| (c) 8B + definitions | pooled | 0.9759 | 92.76 | 0.9925 | 97.59 |

## Per gold code, parser 2 [obs]
Each cell: sys right % / sys old % / ctrl broken %. Unit counts (sys / ctrl): S1 g0 4/13, g1 11/24, g2 35/8, g3 15/11, g4 22/14, g5 0/17; K131 g0 2/34, g1 81/159, g2 373/68, g3 138/152, g4 141/122, g5 7/207. "–" = no systematic unit with that gold code. Cells with few units (S1 g0, g1; K131 g0, g5) are very noisy.

**S1**

| Arm | g0 | g1 | g2 | g3 | g4 | g5 |
|---|---|---|---|---|---|---|
| (a) 4B | 50.00 / 50.00 / 0.00 | 45.45 / 45.45 / 0.00 | 20.00 / 60.00 / 12.50 | 20.00 / 66.67 / 9.09 | 31.82 / 45.45 / 0.00 | – / – / 5.88 |
| (d) 4B + definitions | 50.00 / 50.00 / 0.00 | 18.18 / 54.55 / 4.17 | 57.14 / 31.43 / 0.00 | 46.67 / 46.67 / 0.00 | 40.91 / 36.36 / 7.14 | – / – / 5.88 |
| (b) 8B | 100.00 / 0.00 / 0.00 | 45.45 / 45.45 / 25.00 | 45.71 / 37.14 / 12.50 | 13.33 / 73.33 / 36.36 | 40.91 / 36.36 / 7.14 | – / – / 0.00 |
| (c) 8B + definitions | 75.00 / 25.00 / 0.00 | 9.09 / 45.45 / 20.83 | 85.71 / 11.43 / 0.00 | 26.67 / 66.67 / 18.18 | 59.09 / 27.27 / 0.00 | – / – / 0.00 |

**K131**

| Arm | g0 | g1 | g2 | g3 | g4 | g5 |
|---|---|---|---|---|---|---|
| (a) 4B | 0.00 / 100.00 / 0.00 | 33.33 / 49.38 / 3.14 | 28.95 / 53.89 / 8.82 | 23.91 / 60.14 / 3.95 | 28.37 / 53.90 / 3.28 | 42.86 / 57.14 / 0.48 |
| (d) 4B + definitions | 0.00 / 100.00 / 0.00 | 27.16 / 40.74 / 6.29 | 69.17 / 23.59 / 2.94 | 48.55 / 42.75 / 0.66 | 51.06 / 34.75 / 3.28 | 42.86 / 42.86 / 1.93 |
| (b) 8B | 50.00 / 50.00 / 0.00 | 27.16 / 44.44 / 21.38 | 47.45 / 32.98 / 2.94 | 7.97 / 66.67 / 44.74 | 41.13 / 43.97 / 4.10 | 100.00 / 0.00 / 0.48 |
| (c) 8B + definitions | 0.00 / 100.00 / 2.94 | 17.28 / 32.10 / 14.47 | 84.72 / 8.31 / 0.00 | 22.46 / 60.87 / 22.37 | 58.16 / 25.53 / 4.10 | 100.00 / 0.00 / 0.97 |

## Registered parser (secondary) [obs]
Pooled S1 + K131; does not change the decision.

| Arm | sys right % | sys old % | g2 → g1 right % | ctrl broken % |
|---|---|---|---|---|
| (a) 4B | 26.54 | 44.87 | 25.20 | 14.96 |
| (d) 4B + definitions | 55.49 | 30.04 | 68.00 | 4.34 |
| (b) 8B | 37.15 | 38.96 | 42.80 | 19.90 |
| (c) 8B + definitions | 60.43 | 24.61 | 87.20 | 8.69 |

## Limits [Src: registration, "Limits"]
- **Selection by gold:** the systematic units were chosen by gold and by the 4B's past errors; arm (a) has a regression-to-the-mean component, small at ≥ 15 of 20.
- **Batch context:** arm (a) changes the batch neighbours but keeps k = 10 and the template; it does not separate the neighbours from the position in the batch.
- **Not a method:** the next step is a new registration of "label definitions in the 4B prompt" with units not chosen by gold; until then no accuracy claim follows from S.
- The decision is on the pooled set, as registered; the S1 and K131 rows above are descriptive.
