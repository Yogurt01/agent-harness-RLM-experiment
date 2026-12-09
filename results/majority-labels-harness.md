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

## Descriptive (post hoc): why W0 differs
**Post hoc, 2026-12-09.** This section was requested after the result above. It is not pre-registered and has no test and no decision. Source: `tools/w0_diff_descr.py` (0 GPU-h, no model call), output `experiments/rlm-repro/outputs/w0_diff_descr.txt` (exit 0, stderr empty).
- **Notation:** label codes g0–g5 are the index in the sorted label set. Tasks t01–t25 are the 25 comparison tasks at 131K in id order; units are anonymous.
- **The question:** at 131K, W0 gave 76 of 100 comparison runs at all 5 seeds, and W1–W3 gave 56–60.

### A1. Batching procedures [Src: `tools/fc_prepare.py`, `tools/vt_prepare.batchings`, `tools/sf_prepare.r1_batches`, `tools/rk_prepare.partition`]
| | W0 (original R1-keyed procedure) | W1–W3 (robustness procedure "rk", seeds 1–3) |
|---|---|---|
| Unit | one distinct (window, question); repeated lines of a question in a window share one unit (and one label) | the same |
| Sort key | sha256(fixed salt + unit id) | sha256(unit id + seed) |
| Batches | consecutive cuts of 10 in that order (last one shorter) | the same |
| Text order | not used (units of both windows mixed) | not used |

| Length | Batching | Batches (sizes) | Batches with units of both windows | Text neighbours (first occurrence) in one batch | Same question text in the two windows: pairs in one batch | Lines merged into a unit |
|---|---|---|---|---|---|---|
| 16K | W0 | 78 (77 × 10, 1 × 6) | 76 | 11 of 774 | 1 of 57 | 0 |
| 16K | W1 / W2 / W3 | 78 (77 × 10, 1 × 6) | 78 / 78 / 78 | 11 / 10 / 8 of 774 | 0 / 0 / 2 of 57 | 0 |
| 131K | W0 | 508 (507 × 10, 1 × 5) | 507 | 7 of 5,073 | 2 of 1,592 | 1,289 |
| 131K | W1 / W2 / W3 | 508 (507 × 10, 1 × 5) | 507 / 507 / 508 | 11 / 7 / 10 of 5,073 | 0 / 0 / 1 of 1,592 | 1,289 |

- **Random-partition reference [Syn]:** under a uniformly random partition into batches of 10, the expected count of neighbours in one batch is about 9 at both lengths. The expected count of same-text pairs in one batch is about 0.7 at 16K and 2.8 at 131K.
- **Gold codes per unit:** no unit's lines carry more than one gold code (0 at both lengths).

### A2. Signed net error, label accuracy and unknown share per gold code (seed 1001) [Src]
Net error = predicted lines − gold lines of the code over both windows; "unknown" counts for no code. The unknown share is by gold code.

| Length | Set | g0 net / acc. / unk. | g1 | g2 | g3 | g4 | g5 |
|---|---|---|---|---|---|---|---|
| 131K (gold lines 890 / 929 / 1,269 / 991 / 922 / 1,363) | W0 | +260 / 95.84% / 3.26% | −328 / 34.55% / 51.88% | −282 / 52.40% / 9.77% | −167 / 79.72% / 3.23% | −178 / 77.22% / 1.08% | +4 / 96.85% / 1.03% |
| | W1 | +257 / 97.42% / 2.13% | −345 / 34.02% / 52.42% | −271 / 53.66% / 11.43% | −189 / 78.51% / 2.52% | −177 / 78.63% / 1.30% | +27 / 97.51% / 0.73% |
| | W2 | +273 / 97.98% / 2.02% | −305 / 37.14% / 49.30% | −239 / 54.45% / 10.01% | −197 / 77.40% / 3.43% | −192 / 76.46% / 0.87% | +0 / 96.63% / 1.10% |
| | W3 | +259 / 96.97% / 2.13% | −340 / 34.34% / 51.56% | −225 / 54.06% / 9.54% | −189 / 77.50% / 2.52% | −186 / 76.90% / 0.98% | +12 / 96.70% / 1.17% |
| 16K (gold lines 92 / 147 / 155 / 121 / 138 / 123) | W0 | +23 / 94.57% / 5.43% | −54 / 39.46% / 46.94% | −7 / 61.29% / 8.39% | −24 / 76.86% / 1.65% | −38 / 71.74% / 1.45% | +9 / 100.00% / 0.00% |
| | W1 | +23 / 92.39% / 4.35% | −54 / 37.41% / 48.30% | −11 / 62.58% / 5.16% | −19 / 80.17% / 1.65% | −36 / 73.19% / 2.17% | +8 / 99.19% / 0.81% |
| | W2 | +17 / 93.48% / 4.35% | −51 / 42.18% / 44.22% | −8 / 62.58% / 9.03% | −21 / 77.69% / 0.00% | −29 / 76.81% / 1.45% | +7 / 98.37% / 0.00% |
| | W3 | +16 / 94.57% / 3.26% | −45 / 46.94% / 40.82% | −9 / 61.29% / 8.39% | −19 / 76.03% / 3.31% | −29 / 76.81% / 0.72% | +5 / 97.56% / 0.00% |

**Reading the table:** the net errors have the same signs in all 4 sets at both lengths: g0 and g5 are counted at or above gold, and g1–g4 below. At 131K, W0's accuracy per code differs from each of W1–W3's by 0.15–2.59 points. W0's g2 accuracy (52.40%) is the lowest of the four.

### A3. The 25 comparison tasks at 131K [Src]
- **Gold gap:** compare_two |a − b| in scope; argmax gold leader − runner-up among the candidates; argmin runner-up − gold lowest.
- **Predicted margin, in the gold order:** compare_two and argmax pred(gold side) − the largest pred of the other candidates; argmin the smallest pred of the others − pred(gold side). For a compare_two with a gold tie, −|a − b|.
- **Reading the cells:** "1" / "0" = HA fully correct with that set (the same at the 4 seeds).

| Task | Kind | Scope | In-scope lines | Gold gap | W0 | W1 | W2 | W3 |
|---|---|---|---|---|---|---|---|---|
| t01 | argmin | all | 3,182 | 123 | −92, 0 | −122, 0 | −65, 0 | −104, 0 |
| t02 | argmax | all | 3,182 | 217 | +428, 1 | +448, 1 | +418, 1 | +429, 1 |
| t03 | compare_two | all | 3,182 | 396 | +246, 1 | +236, 1 | +256, 1 | +253, 1 |
| t04 | compare_two | all | 3,182 | 95 | +98, 1 | +72, 1 | +77, 1 | +92, 1 |
| t05 | compare_two | all | 3,182 | 301 | +148, 1 | +164, 1 | +179, 1 | +161, 1 |
| t06 | compare_two | all | 3,182 | 429 | +60, 1 | +72, 1 | +88, 1 | +72, 1 |
| t07 | compare_two | all | 3,182 | 518 | +576, 1 | +612, 1 | +597, 1 | +590, 1 |
| t08 | compare_two | all | 3,182 | 128 | −88, 0 | −92, 0 | −91, 0 | −89, 0 |
| t09 | compare_two | all | 3,182 | 646 | +488, 1 | +520, 1 | +506, 1 | +501, 1 |
| t10 | argmax | users | 13 | 2 | −2, 0 | −3, 0 | +0, 0 | −1, 0 |
| t11 | compare_two | users | 13 | 2 | −1, 0 | −3, 0 | +0, 0 | −1, 0 |
| t12 | compare_two | all | 3,182 | 146 | +33, 1 | +24, 1 | +28, 1 | +17, 1 |
| t13 | compare_two | all | 3,182 | 173 | +33, 1 | +40, 1 | +47, 1 | +39, 1 |
| t14 | compare_two | all | 3,182 | 173 | +271, 1 | +277, 1 | +306, 1 | +275, 1 |
| t15 | compare_two | all | 3,182 | 179 | −92, 0 | −122, 0 | −65, 0 | −104, 0 |
| t16 | compare_two | all | 3,182 | 0 | −238, 0 | −237, 0 | −259, 0 | −236, 0 |
| t17 | argmax | users | 13 | 3 | +3, 1 | +4, 1 | +3, 1 | +4, 1 |
| **t18** | compare_two | users | 13 | 0 | +0, **1** | −1, 0 | −1, 0 | −1, 0 |
| t19 | compare_two | users | 13 | 3 | +3, 1 | +5, 1 | +4, 1 | +5, 1 |
| t20 | compare_two | users | 13 | 0 | +0, 1 | +0, 1 | −1, 0 | +0, 1 |
| **t21** | compare_two | users | 13 | 1 | +2, **1** | +0, 0 | +0, 0 | +0, 0 |
| **t22** | compare_two | users | 13 | 1 | +1, **1** | +0, 0 | +0, 0 | +0, 0 |
| t23 | compare_two | users | 13 | 0 | +0, 1 | −1, 0 | +0, 1 | −1, 0 |
| t24 | compare_two | users | 13 | 1 | +2, 1 | +1, 1 | +1, 1 | +1, 1 |
| t25 | compare_two | users | 13 | 1 | +1, 1 | +1, 1 | +1, 1 | +1, 1 |

**Task-level counts:**
- **Fully correct tasks:** W0 is fully correct on 19 tasks (19 × 4 = 76 runs) and W1–W3 each on 15 (60 runs).
- **Where the sets differ:** the 14 tasks with scope "all" are right or wrong alike in all 4 sets (t01–t09, t12–t16). Every task where the sets differ has scope "users" and 13 in-scope lines (gold gap 0–1).
- **Direction:** no task is right with a W1–W3 set and wrong with W0.

**Tasks where W0 is right and W1–W3 are all wrong: t18, t21, t22** (gold gaps 0, 1, 1, all small).

| Task | Net error in scope (pred − gold): gold side / competitor / unknown lines — W0 | W1 | W2 | W3 |
|---|---|---|---|---|
| t18 | +0 / +0 / 1 | −1 / +0 / 1 | −1 / +0 / 1 | −1 / +0 / 1 |
| t21 | +0 / −1 / 1 | −1 / +0 / 1 | −1 / +0 / 1 | −1 / +0 / 1 |
| t22 | +0 / +0 / 1 | −1 / +0 / 1 | −1 / +0 / 1 | −1 / +0 / 1 |

- **Pooled over these 3 tasks and W1–W3 (9 cells):** the gold side is g2 with a net error of −9 (−1 in each cell); the competitors g3, g4 and g5 have net error +0.
- **The same 13 lines (A3b):** t17–t25 (9 tasks) share the same 13 in-scope lines (13 units), and t10–t11 share another 13.
  - **In t17–t25,** two units differ between the sets.
    - **Unit 1:** gold g3; W0 gives g2 at all 5 seeds, and W1–W3 are right.
    - **Unit 2:** gold g2; it is wrong in all 4 sets (W0 g1 at all 5 seeds; W1 g0, W2 g1, W3 g0).
  - **Line counts in these 13 lines:** W0 has 10 right, 2 wrong and 1 unknown; W1–W3 have 11 right, 1 wrong and 1 unknown each.
  - **Effect on g2:** in W0, unit 1's extra g2 and unit 2's missing g2 give g2 a net error of 0. In W1–W3, g2's net error is −1.
- **In t10–t11:** 5 units differ between the sets. W0 has 6 right, 6 wrong and 1 unknown; W1, W2 and W3 have 8 / 4 / 1, 8 / 4 / 1 and 9 / 2 / 2. All 4 sets are wrong on both tasks.
- **Seeds:** in both groups, each unit that differs has the same W0 status at seeds 1001–1005.

**Limits:**
- **Post hoc:** the question was asked after the result was seen.
- **Scope:** one seed (1001) for A2–A3, and W0's other seeds for the differing units only.
- **Shared lines:** the 9 tasks t17–t25 share one set of 13 lines, so they are not independent observations.
- **Exact pair:** the gold-side and competitor roles are those of the gold counts; other candidates of argmax / argmin are not shown per task.

## Descriptive (post hoc): task dependence and unreadable labels
**Post hoc, 2026-12-09.** Requested after the results above; not pre-registered; no test, no decision, no p value recomputed. Source: `tools/dep_unread_descr.py` (0 GPU-h, no model call), output `experiments/rlm-repro/outputs/dep_unread_descr.txt` (exit 0, stderr empty). Codes g0–g5 = index in the sorted label set.

### C1. Task dependence [Src]
A task's in-scope lines = its window and the data lines in scope of its rule (all lines or a set of users; no task here uses a month or a date range). A cluster = tasks with exactly the same in-scope lines. A component = clusters linked when they share a line.

| Length | Tasks (comparison + count_one) | Distinct line sets | Cluster: lines, scope, tasks (kinds; of them in the registered test) |
|---|---|---|---|
| 16K | 36 (24 + 12) | 3 | 388, all, 17 (11 compare_two, 1 argmin, 5 count_one; 12 tested) |
| | | | 14, users, 10 (8 compare_two, 1 argmax, 1 count_one; 9 tested) |
| | | | 388, all, 9 (2 compare_two, 1 argmin, 6 count_one; 3 tested) |
| 131K | 39 (27 + 12) | 4 | 3,182, all, 14 (7 compare_two, 1 argmax, 6 count_one; 8 tested) |
| | | | 3,182, all, 12 (5 compare_two, 1 argmin, 6 count_one; 6 tested) |
| | | | 13, users, 10 (8 compare_two, 1 argmax, 1 argmin; 9 tested) |
| | | | 13, users, 3 (1 compare_two, 1 argmax, 1 argmin; 2 tested) |

| Registered test | Tasks | Distinct line sets (tasks per set) | Components (tasks per component) |
|---|---|---|---|
| 16K comparison | 24 | 3 (12, 9, 3) | 2 (12, 12) |
| 131K comparison | 25 | 4 (9, 8, 6, 2) | 2 (15, 10) |

- **Reading:** the registered tests count 24 or 25 tasks as independent units, but the tasks use 3 or 4 sets of labelled lines. All tasks of a window with scope "all" count the same lines with the same labels; the user-scoped sets are subsets of a window's lines.
- **Distinct questions:** tasks with the same lines ask different questions (different labels or operations), so their outcomes need not be equal.
- **Cluster-level test bound [Syn]:** with 3 or 4 clusters as units, an exact two-sided sign-flip test has a smallest possible p of 2 / 2³ = 0.25 or 2 / 2⁴ = 0.125.

### C2. Unreadable items of S1 (16K), 20 stored label sets [Src]
- **Rows read:** only the 1,560 S1 rows of the full-coverage replay were read. K131 rows were skipped by their key prefix and not parsed.
- **Classes:** each item that the registered parser left unreadable is put in exactly one class by a fixed rule:
  - (a) no line for its number;
  - (b) empty label part;
  - (c) exactly one label matches, (d) two or more match, (e) none matches. A label matches when, after lower-casing and replacing punctuation by spaces, the label and the label part are substrings of one another.
- **Label name length:** g0 1 word, g1 4, g2 1, g3 2, g4 1, g5 2.

| Gold code | Items | Unreadable (share) | Error | (a) | (b) | (c) | (d) | (e) | (c): matched code = gold |
|---|---|---|---|---|---|---|---|---|---|
| g0 | 1,840 | 82 (4.46%) | 0 | 0 | 0 | 82 | 0 | 0 | 0 of 82 (all matched g1) |
| g1 | 2,940 | 1,335 (45.41%) | 0 | 0 | 0 | 1,330 | 0 | 5 | 1,330 of 1,330 (100.00%) |
| g2 | 3,100 | 290 (9.35%) | 0 | 0 | 0 | 266 | 0 | 24 | 0 of 266 (all matched g1) |
| g3 | 2,420 | 41 (1.69%) | 0 | 0 | 0 | 41 | 0 | 0 | 0 of 41 (all matched g1) |
| g4 | 2,760 | 37 (1.34%) | 0 | 0 | 0 | 33 | 0 | 4 | 0 of 33 (all matched g1) |
| g5 | 2,460 | 2 (0.08%) | 0 | 0 | 0 | 0 | 0 | 2 | – |
| **All** | **15,520** | **1,787 (11.51%)** | 0 | 0 | 0 | **1,752** | 0 | 35 | **1,330 of 1,752 (75.91%)** |

- **What the unreadable items are:**
  - **Form of the reply:** every unreadable item has a numbered line with a non-empty label part, so no item is in class (a) or (b).
  - **Which label they point to:** 1,752 of the 1,787 (98.0%) match exactly one label, and that label is always g1, the only 4-word name. The registered parser accepts only the full name or the first word of a label.
- **Most frequent form for g1:** class (c), 1,330 of its 1,335 unreadable items.
- **Matches by gold:** 75.91% of the class-(c) matches equal gold. The other 422 are items with another gold code (g0 82, g2 266, g3 41, g4 33).

**Limits:**
- **Development data only:** S1 only. K131's replies were not read for this step.
- **The rule:** the classes depend on the fixed matching rule above.
- **Post hoc:** this is a description of the development data, not a test of any parser.
