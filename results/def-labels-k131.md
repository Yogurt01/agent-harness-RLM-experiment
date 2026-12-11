# Label definitions in the 4B prompt (DEF) at 131K (Kaggle, 2026-12-11; 0.94 GPU-h)

**Status: GO (registered in `2622e35`, analysis file `123f1a3`, approved in `4db1ae6`; one Kaggle run, one analysis run).**
- **Decision (registered rule; parser 2, 25 comparison tasks):** T1 HA-DEF − HA-original = +18.2000 points, 9 up / 0 down / 16 tied, exact p = 0.003906, Holm-adjusted 0.004105 → rejected; (i) met, (ii) T1 > 0 met, (iii) 4 of 4 line sets with mean change ≥ 0 (≥ 3 needed) met → **GO**.
- **Flags:** not INCOMPLETE (10,160 of 10,160 K131 requests answered without error, rule ≥ 95%); reproduction passed (HA-original 1,220 of 2,000 = 61.0 with parser 2, 1,276 = 63.8 with the registered parser; d1 51 of 100; 16K 1,396 / 1,528 of 1,920, d1 47 of 96).

[Src] `experiments/rlm-repro/outputs/def_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Label definitions in the 4B prompt (DEF) at 131K"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)). Novelty is not claimed.

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted in this run. No dataset text, gold answers, label names, model responses, plans or prompts appear here; label codes are g0–g5 (index in the sorted lower-case label set), "u" = no label. HA-DEF = the stored plans of version 33 executed on labels from the definitions prompt; HA-original = the same plans on the replay's labels (both read with parser 2 unless stated).

## Run [obs]
| Item | Value |
|---|---|
| Kernel | `bnnguynhu/rlm-def-labels` version 1, pushed 2026-12-11 10:10:12 +07, once; status COMPLETE |
| Kernel file | `def_vllm.py` sha256 `b06f494dc6b4015528f99cda7e2a6f083cc2b2937f182c29ce009cbb96960751`, 342,881 bytes (built from the pinned inputs into `../kaggle-push/def/` before the push; the run's `env.json` records the same sha256 and size) |
| Time | 3,380.2 s in the kernel (cap 7,200 s): setup 248.2 s; S1 4 × about 98 s (390 requests each); K131 4 × about 647 s (2,540 requests each); tokenize 148.7 s (11,720 counted) |
| GPU-h | Kaggle quota 6.30 h → 7.24 h used = **0.94 GPU-h** (estimate about 0.93) |
| Requests | 11,720 = K131 10,160 + S1 1,560, as the registered request list; 0 skipped at the deadline, 0 errors |
| Replies | `replies.jsonl` 11,720 lines, all valid JSON, 11,720 unique keys; 0 error rows, 0 empty replies, 0 finish_reason "length", 1 attempt each; served model Qwen3-4B-Instruct-2507 in every row |
| Tokenize | `tokens.jsonl` 11,720 rows, 0 errors |
| Log scan (counts only) | kernel log 42 lines: 0 Traceback, 0 "error", 0 "timeout"; vLLM log: 1 Traceback with 2 "KeyboardInterrupt" and "Shutting down" lines in the last 25 lines (the server stopped after the last phase), 2 "error", 2 "timeout", 0 "out of memory" |
| Raw output | outside the repository (`../analysis-raw/def/`, not committed) |
| Analysis | `tools/def_analysis.py` run version (`RUN = True`, sha256 `e06e3558ae6a914cfde8a21882017cf101284209d38e556852da1957d00f7933`, as approved) run once: exit 0, empty stderr; 0 model or network calls; no deviation |

## Tests (exact paired sign-flip, unit = task, 25 comparison tasks; Holm over {T1, T2} at 0.05) [obs]
Task score = mean fully correct over 20 sets × 4 planner seeds (grid 1/80; unit of the difference 1/20).

| Arm | Comparison fully correct |
|---|---|
| HA-DEF (parser 2) | 79.2000 |
| HA-original (parser 2) | 61.0000 |
| d1 | 51.0000 |

| Test | Difference (points, exact) | Up / down / tied | Exact p | Holm-adjusted p | Rejected |
|---|---|---|---|---|---|
| T1 HA-DEF − HA-original | +18.2000 (= 91/5) | 9 / 0 / 16 | 0.003906 | 0.004105 | yes |
| T2 HA-DEF − d1 | +28.2000 (= 141/5) | 16 / 5 / 4 | 0.002052 | 0.004105 | yes |

| GO condition | Value | Met |
|---|---|---|
| (i) T1 rejected under Holm | Holm-adjusted p 0.004105 | yes |
| (ii) T1 mean difference > 0 | +18.2000 points | yes |
| (iii) ≥ 3 of 4 line sets with mean change ≥ 0 | 4 of 4 | yes |
| **Decision** | | **GO** |

T2 does not change GO / STOP (registered).

## Line sets and batchings (descriptive) [obs]
| C1 line set (tasks) | Mean change of the task score (points) |
|---|---|
| 9 | +19.4444 |
| 8 | +28.7500 |
| 6 | +0.0000 |
| 2 | +25.0000 |

| Batching (5 seeds each; comparison fully correct of 100) | HA-original | HA-DEF |
|---|---|---|
| W0 | 68.00 | 76.00 |
| W1 | 60.00 | 76.80 |
| W2 | 56.00 | 88.00 |
| W3 | 60.00 | 76.00 |

Sets up / down / equal (20 sets, comparison of 100): 20 / 0 / 0.

## Labels before and after (sums over the 20 sets) [obs]
Net error per code = items labelled with the code − items whose gold is the code. E3-type share = lines wrong (unknown counts as wrong) in ≥ 15 of the 20 sets.

| Window set | Parser | Prompt | Unknown | Label accuracy | Net error g0 / g1 / g2 / g3 / g4 / g5 | E3-type lines |
|---|---|---|---|---|---|---|
| K131 (6,364 lines; 127,280 items) | parser 2 | original | 235 (0.18%) | 80.89% | +5,200 / +6,794 / −4,997 / −3,727 / −3,670 / +165 | 823 (12.93%) |
| K131 | parser 2 | definitions | 509 (0.40%) | 88.51% | +295 / +1,150 / +3,054 / −2,231 / −2,467 / −310 | 454 (7.13%) |
| K131 | registered | original | 13,815 (10.85%) | 73.37% | +5,200 / −6,786 / −4,997 / −3,727 / −3,670 / +165 | 1,296 (20.36%) |
| K131 | registered | definitions | 1,945 (1.53%) | 87.79% | +295 / −286 / +3,054 / −2,231 / −2,467 / −310 | 478 (7.51%) |
| S1 (776 lines; 15,520 items) | parser 2 | original | 35 (0.23%) | 80.82% | +383 / +706 / −209 / −399 / −663 / +147 | 87 (11.21%) |
| S1 | parser 2 | definitions | 39 (0.25%) | 87.43% | −106 / +57 / +666 / −193 / −519 / +56 | 64 (8.25%) |
| S1 | registered | original | 1,787 (11.51%) | 72.26% | +383 / −1,046 / −209 / −399 / −663 / +147 | 147 (18.94%) |
| S1 | registered | definitions | 260 (1.68%) | 86.44% | −106 / −164 / +666 / −193 / −519 / +56 | 66 (8.51%) |

**Read with the registered parser (131K, no Holm, no decision):** HA-DEF 80.0000 against HA-original 63.8000: +16.2000 points; 8 up / 2 down / 15 tied; exact p = 0.046875.

## Cost of the definitions [obs]
| Item | K131 | S1 |
|---|---|---|
| Prompt tokens per call, served (DEF) | 456.41 | 451.63 |
| /tokenize: definitions prompt against original prompt | 456.41 against 207.41 (ratio 2.201) | 451.63 against 202.63 (ratio 2.229) |
| Completion tokens per call: DEF against replay | 50.0 against 48.86 | 49.32 against 48.28 |
| Seconds per request: DEF against replay | 0.2548 against 0.1843 | 0.2507 against 0.1803 |

The registration estimated about 448 against 199 tokens [Unv] before the run; the counts above are measured.

## 16K and count_one (descriptive only) [obs]
| Item | HA-DEF | HA-original | d1 |
|---|---|---|---|
| 16K S1, 24 comparison tasks (parser 2) | 90.0000 | 79.5833 | 48.9583 |

HA-DEF − HA-original +10.4167 points (6 up / 3 down / 15 tied; exact p 0.101562); HA-DEF − d1 +41.0417 (17 / 1 / 6; exact p 0.000031). No Holm, no decision.

| count_one fully correct (parser 2, of 960) | Original | DEF |
|---|---|---|
| K131 (12 tasks) | 20 | 24 |
| S1 (12 tasks) | 80 | 192 |

## Limits (from the registration)
- **Task dependence (C1):** the 25 tasks use only 4 line sets (2 independent components), and the task-level p treats them as independent; condition (iii) covers this only in part.
- **Exact sensitivity, no MDE:** at least 7 of 25 tasks in the same direction are needed for p ≤ 0.025 (6 for p ≤ 0.05); here 9 moved up, 0 down, 16 were tied.
- **Scope:** Qwen3-4B, trec_coarse, the 2 K131 windows, batches of 10; the planner's stored plans (version 33).
- **Overlap with S:** 29.2% of the K131 units (1,484 of 5,075) were labelled with definitions in S (units chosen by gold); the definitions were written once from the public TREC coarse-class taxonomy before any reply of S existed and were not tuned on them, but the decision to run DEF follows from S.
- **One definition text:** one wording among many.
