# Majority labels in the harness (offline; 0 GPU-h)

**Status: STOP (pre-registered in `c7d5fa1`, approved in `c0445ef`; one offline run).**
- **The question:** does a line label that is the majority over 4 labellings of the same line (4 batchings at seed 1001; about 4 times the labelling cost) give the planner + harness executor (HA) a higher accuracy than a single labelling, at 131K?
- **Primary test (T1):** V4 − HA (20-set mean) on the 25 comparison tasks at 131K = **−3.8000 points** (= −19/5); 1 task up / 4 down / 20 tied; exact p = 0.312500; Holm-adjusted p = 0.625000; not rejected → **STOP** (no difference ≥ the MDE, about 21–23 points at T1's Holm level 0.025; not "no effect").
- **Secondary test (T2):** V4 − d1 at 131K = +9.0000 points; 13 / 9 / 3; p = 0.447634; Holm-adjusted 0.625000; not rejected.
- **Descriptive, no decision:**
  - **Label accuracy:** V4's line labels were more accurate than each input set at both lengths. At 131K V4 had 76.82% against 73.24–73.81%; at 16K 77.19% against 71.52–73.32%. The share of "unknown" lines stayed about the same.
  - **131K answers:** V4 was fully correct in 60 of 100 comparison runs; its single-set inputs gave 76, 60, 60 and 60.
  - **16K answers (T3, T4; descriptive):** V4 gave 80 of 96, against 72.7083 points for HA's 20-set mean (T3 +10.6250, p = 0.113281).

[Src] `experiments/rlm-repro/outputs/mv_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Majority labels in the harness (offline)"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses, plans, replies or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Origin:** the 131K replication of the planner + harness executor ([planner-harness-executor-131k.md](planner-harness-executor-131k.md), STOP). HA's accuracy there varied with the label set (56–76 of 100), and every plan was correct. The line of work follows the mentor's reply of 2026-12-03 (`docs/decision-log.md`).
- **Arm V4:**
  - **labels:** each unit's label = the plurality label over the 4 batchings W0–W3 at seed 1001 of the full-coverage replay. "Unknown" is not a vote, and a tie for the top count or no readable label gives "unknown";
  - **plans and executor:** the stored plans of version 33 (131K, 156 runs) and version 32 (16K, 144 runs) run once on the V4 labels with the registered executor and scorer. Nothing was sent to a model.
- **Task scores (fully correct):** V4 = mean over 4 seeds; HA = mean over the 20 stored label sets × 4 seeds; d1 = mean over 4 seeds (Step A-131K versions 11/12; versions 27/28 at 16K).
- **Tests:**
  - **method:** exact two-sided sign-flip test with the task as the unit;
  - **T1 (primary):** V4 − HA at 131K;
  - **T2:** V4 − d1 at 131K;
  - **Holm** over {T1, T2} at α = 0.05; GO iff T1 is rejected with V4 above HA;
  - **T3, T4** (the same contrasts at 16K): descriptive only.
- **What had been seen before the run:** each of the 4 input sets had been used as a single label set and its HA result read. Their majority had never been computed (registered section, "What has been seen").
- **Decisions of the project lead (2026-12-09):**
  - rule B;
  - majority rule as drafted;
  - Holm over {T1, T2} only;
  - `--self-check-only` on the real data before registration.

## Run of the analysis [Src]
- **Self-check before registration:** `--self-check-only` with the pre-run file (`744edf23…`, `DRAFT = True`), 2026-12-09 16:14 +07, exit 0. It reproduced HA 1,276 of 2,000 cells (63.8 points) and d1 51 of 100 at 131K, and S1 total 1,396, 144 of 144 and d1 47 of 96 at 16K (`outputs/mv_selfcheck.*`).
- **Pinned files:**
  - `DRAFT = True` was changed to `DRAFT = False` (the one registered change), giving sha256 `b7824c11…` = the registered run file;
  - `tools/mv_mde.py`, `tools/test_mv.py` and `outputs/mv_mde.txt` equal the registered values;
  - the script's 10 pinned files and `ha131_build.check_pinned` passed.
- **Registered run:** the registered command was run once, 2026-12-09 16:17:29–16:18:36 +07: exit 0, stderr empty. Output in `outputs/mv_analysis.txt` (with an identical `.stdout`, plus `.stderr`, `.exit`, `.when`). The self-checks passed again. No deviation.
- **Arithmetic checks (post-run, scratch):**
  - **task counts:** up + down + tied = 1 + 4 + 20 = 25; 13 + 9 + 3 = 25; 6 + 3 + 15 = 24; 16 + 4 + 4 = 24.
  - **exact p:** every p was recomputed with an independent exact method, a packed integer polynomial (`tools/mv_mde.exact_p`), on the same differences, and was equal. T1 has 5 non-zero task differences, so p = 10 / 32 = 0.312500.
  - **sums of differences:** −19 / 20 over 25 tasks (−3.8000 points), +9 / 4 over 25 (+9.0000), +51 / 20 over 24 (+10.6250) and +33 / 4 over 24 (+34.3750).
  - **Holm-adjusted p:** 2 × 0.312500 = 0.625000; max(0.625000, 0.447634) = 0.625000.
- **Cross-check with recorded values:** the 16K input sets' unknown lines (91, 89, 85, 81 of 776) and the W0 seed-1001 label accuracy (71.5%) equal the 16K robustness table [Src: [planner-harness-executor.md](planner-harness-executor.md), robustness section].

## Tests [Src]
| Test | Tasks | V4 − comparator (unrounded) | Tasks up / down / tied | Exact p | Holm-adjusted p | Decision |
|---|---|---|---|---|---|---|
| **T1 (primary): V4 − HA (20-set mean), 131K** | 25 | **−3.8000 points** (= −19/5) | 1 / 4 / 20 | 0.312500 | 0.625000 | not rejected → **STOP** |
| T2: V4 − d1 (Step A-131K), 131K | 25 | +9.0000 points | 13 / 9 / 3 | 0.447634 | 0.625000 | not rejected |
| T3 (descriptive): V4 − HA (20-set mean), 16K | 24 | +10.6250 points (= 85/8) | 6 / 3 / 15 | 0.113281 | – | – |
| T4 (descriptive): V4 − d1 (versions 27/28), 16K | 24 | +34.3750 points (= 275/8) | 16 / 4 / 4 | 0.001953 | – | – |

- **Decision:** T1 is not rejected, so the result is **STOP** by the registered rule.
- **Reading the point estimates:** at 131K, V4's comparison score (60 of 100) lies below HA's 20-set mean (63.8 points).
- **MDE:** T1's MDE in the registered model is 20.9–22.8 points at level 0.025 and 19.1–20.2 at 0.05 (`outputs/mv_mde.txt`).
- **T3 and T4:** they were registered as descriptive, so their p values decide nothing. T4's p (0.001953) is uncorrected.

## Labels and answers per set (descriptive) [Src]
Unknown lines and label accuracy on all lines are measured against the labelled text. Comparison fully correct is of 100 runs at 131K and of 96 at 16K; count_one is of 48 runs.

| Length | Label set | Unknown lines | Label accuracy (all lines) | Comparison fully correct | count_one |
|---|---|---|---|---|---|
| 131K | W0 s1001 | 691 of 6,364 (10.86%) | 4,661 (73.24%) | 76 | 0 |
| 131K | W1 s1001 | 698 (10.97%) | 4,696 (73.79%) | 60 | 0 |
| 131K | W2 s1001 | 660 (10.37%) | 4,697 (73.81%) | 60 | 8 |
| 131K | W3 s1001 | 669 (10.51%) | 4,663 (73.27%) | 60 | 0 |
| 131K | **V4** | 675 (10.61%) | **4,889 (76.82%)** | **60** | 0 |
| 16K | W0 s1001 | 91 of 776 (11.73%) | 555 (71.52%) | 72 | 4 |
| 16K | W1 s1001 | 89 (11.47%) | 557 (71.78%) | 60 | 4 |
| 16K | W2 s1001 | 85 (10.95%) | 566 (72.94%) | 72 | 4 |
| 16K | W3 s1001 | 81 (10.44%) | 569 (73.32%) | 80 | 4 |
| 16K | **V4** | 86 (11.08%) | **599 (77.19%)** | **80** | 4 |

- **V4 units:**
  - **131K:** of 5,075 units, 632 are "unknown": 381 from a tie for the top count and 251 with no readable label among the 4.
  - **16K:** of 776 units, 86 are "unknown": 63 ties and 23 with none readable.
- **Accuracy against answers:** V4's line labels are 3.0–3.6 points more accurate than each input at 131K and 3.9–5.7 points at 16K. At 131K, V4's comparison score equals that of 3 of its 4 inputs (60) and lies below W0's (76) [Syn].

## Labelling cost (descriptive) [Src]
| Length | Requests of the 4 input sets (errors) | Per window: requests | Per window: completion tokens | One set |
|---|---|---|---|---|
| 131K (2 windows of 3,182 lines) | 2,032 (0) | 1,077.7 / 954.3 | 52,649.0 / 46,681.0 | a quarter: about 508 requests |
| 16K (2 windows of 388 lines) | 312 (0) | 156.1 / 155.9 | 7,538.1 / 7,532.9 | a quarter: 78 requests |

- **Not spent in a session:** these are requests of the stored full-coverage replay. A harness that runs for real would label 4 times per window, and again for each task.
- **Prompt tokens:** they were not recorded by the replay.

## Reading [Syn]
- **Primary result:** by the registered rule the primary test is STOP. At 131K, majority labels over 4 batchings did not raise HA's comparison accuracy above the 20-set mean of single sets (−3.8 points, p = 0.31; 20 of 25 tasks tied).
- **Labels and answers:** the majority made line labels more accurate (+3.0 to +3.6 points at 131K), but at 131K this did not reach the answers. V4 gave 60 of 100, like three of its inputs; only W0, one of its inputs, gave 76.
- **At 16K (descriptive only):** V4 gave 80 of 96, equal to the best of the 20 single sets (W3 s1001 and W3 s1005; range 56–80).

## Limits (as registered)
- **Not blind to its inputs:** each of the 4 input sets had been seen as a single set (16K and 131K HA results). V4 is fixed by position, but the per-set results of its inputs were known.
- **HA's 20-set mean contains V4's inputs:** the comparator averages 20 sets, 4 of which are V4's inputs. V4 and HA are therefore not independent.
- **One fixed combination:** V4 is one combination (4 batchings at one seed). Other combinations (more sets, other seeds, weighting) are not tested.
- **The harness knows OOLONG's format and the defined operations**, as in HA. The plans are the stored ones, so the result holds for these plans only.
- **The labelling cost is not spent** (replay). A real harness labels 4 times per window, and again for each task.
- **The controls come from other sessions** (as in the registered HA tests); 630 of 719 S1 questions recur at 131K.
- **Power:** the MDEs are from a simple model (no session noise; V4 independent of HA); a STOP can occur even if majority labels help.
- **Sample:** Qwen3-4B labels, trec_coarse, 2 windows per length; post hoc motivation (after version 33).
