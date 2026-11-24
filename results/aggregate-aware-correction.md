# Aggregate-aware correction (offline, 0 GPU-h, 2026-11-25)

**Status: STOP for C1 and STOP for B1 (family "aggregate-aware correction").**
- **C1 (direction (c)):** the registered rule is: "**GO** if all three hold over the 1,000 draws at m = 200: (i) the mean of (fixed − broken) is **≥ 14**; (ii) its 5th percentile is **≥ 0**; (iii) for each draw, d = net(C1) − net(substitution only, the same m questions, no correction); the **mean of d is > 0 and the 5th percentile of d is ≥ 0**. **STOP** otherwise." The script printed "C1: DECISION STOP (over 1000 draws at m = 200: (i) mean net 3.63 < 14; (ii) 5th percentile of the net 1 >= 0; (iii) mean d 0.61 > 0 and 5th percentile of d -3 < 0)". Conditions (i) and (iii) fail.
- **B1 (direction (b)):** the registered rule is: "**GO** if (i) fixed − broken **≥ 14** at exactly 3,066 checks **and** (ii) that net is **above the 95th percentile of W** (whole runs in random order, 1,000 draws; `tools/csc_analysis.w_dist`, nearest rank) at the same checks. **STOP** otherwise." The script printed "B1: DECISION STOP ((i) net 14 >= 14 with 3066 <= 3066 checks; (ii) net 14 <= W's 95th percentile 14 at the same checks)". Condition (ii) fails.
- **Read with:**
  - **B1 under the first rule:** B1 meets the first registered rule (net ≥ 14 alone). The amendment that added condition (ii) was committed in `05394de` before the analysis ran; its stated reason was to avoid a GO like M1's, which came from the number of whole runs that fit.
  - **The B1 order:** the cross-check found that tied contributions were ordered by floating-point noise, not by the registered sha256 tie-break. With ties broken as written, net at 3,066 checks is 12 (section "Cross-check"). The decision is STOP either way.
- The checker is gold and the answer level is the errors-only upper bound, so this is not a run score.

[Src] `experiments/rlm-repro/outputs/aac_analysis.txt`, lines 14 and 22; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Aggregate-aware correction", "Amendment of the decision rules"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels or label names, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Pre-registration:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Aggregate-aware correction".
  - Proposed in `1882bc2`; decision rules amended in `05394de`; approved in `50cc5e6`. Offline, no GPU.
  - Motivation (the mentor's reply R9): work on method directions (b) and (c) first. Post hoc: written after the G, M1 and [checker strength and confidence](checker-strength-confidence.md) results.
- **Units:** the 50 S1 depth-1 runs (9,251 single-question labels over 747 questions) with the errors-only answer of `822da80`; 32 runs differ from gold.
- **C1 (direction (c)):**
  - m questions are drawn by sha256 (1,000 draws) and checked by gold; their labels are replaced by gold in every run.
  - A confusion matrix (add-one smoothing) is estimated from these questions' (run, question) pairs.
  - It corrects the counts of each run's remaining parsed lines: least squares with t ≥ 0 and the observed total, then rounding halves up.
  - The task's rule then gives the answer.
  - Cost: m checks, counted per question.
- **B1 (direction (b)):**
  - Uses the K-direct probabilities of the 747 questions. Each run's observed lines are modelled as independent draws.
  - Risk = the probability that the answer on the drawn labels differs from the observed answer: exact for count_one and compare_two; Monte Carlo (10,000 samples) for argmax / argmin.
  - Contribution of a line = the risk minus the risk with that line fixed.
  - The 3,066 (run, question) pairs with the largest contributions get their gold label; ties are broken by sha256.

## Run [Src]
- **Command:** the registered command, run once at 2026-11-25 01:44:06 +07; exit 0; stderr empty; 4 minutes. Files: `outputs/aac_analysis.txt`, with `.stdout` (identical), `.stderr`, `.exit` and `.when`.
- **Checked before the run:**
  - `tools/aac_analysis.py` sha256 equals the approved `9b8449e8…`;
  - the seven pinned tools equal their registered values;
  - the K scores file equals `a613ef13…`;
  - the 19 OOLONG shards in the scratch folder match `tools/oolong_inventory.json` (size and sha256).
- **Self-checks (passed):** the recorded errors-only counts, the pilot's G results, M1 (26 / 2,944 / 17 / 0) and K1 (3,066 / 10 / 1) were reproduced; the output scan found no label name and no question.
- **Cost:** 0 GPU-h.

## C1 [Src]
**By m** (1,000 draws each; "replaced" = mean number of (run, question) labels the m checks replace):

| m (checks) | Mean fixed | Mean broken | Mean net | Net 5th / 50th / 95th percentile | Labels replaced |
|---|---|---|---|---|---|
| 50 | 4.25 | 2.53 | 1.72 | −2 / 2 / 5 | 620.1 |
| 100 | 4.66 | 2.26 | 2.40 | −1 / 2 / 6 | 1,239.8 |
| **200 (primary)** | **5.64** | **2.01** | **3.63** | **1 / 4 / 7** | 2,477.7 |
| 400 | 7.70 | 1.59 | 6.12 | 3 / 6 / 11 | 4,955.0 |
| 747 (every line gold) | 32.00 | 0.00 | 32.00 | 32 / 32 / 32 | 9,251.0 |

**At m = 200:**

| Measure | Value |
|---|---|
| C1 mean net; 5th percentile | 3.63; 1 |
| Substitution only (same draws, no correction): mean fixed / broken / net; net percentiles | 3.21 / 0.19 / 3.02; 1 / 3 / 5 |
| d = net(C1) − net(substitution only): mean; 5th / 50th / 95th percentile | 0.61; −3 / 1 / 4 |
| Correction only with the matrix of all 747 questions (no substitution; "true matrix" bound) | fixed 4, broken 1, net 3 |
| Decision | **STOP**: (i) 3.63 < 14; (ii) 1 ≥ 0; (iii) mean d 0.61 > 0 but its 5th percentile −3 < 0 |

**By task kind at m = 200** (sums over the 1,000 draws; per draw in brackets): argmax 330 fixed, 0 broken (0.33 / 0); argmin 911, 0 (0.91 / 0); compare_two 3,728, 2,009 (3.73 / 2.01); count_one 670, 0 (0.67 / 0).

## B1 [Src]
| Measure | Value |
|---|---|
| Run risk (K-direct model), 5th / 50th / 95th percentile | 0.000 / 0.511 / 1.000 |
| Pairs with a contribution above 0 | 1,237 of 9,251 |
| At 3,066 checks | fixed 16, broken 2, **net 14** |
| Checks to reach net 14 on the full order | 2,554 (sensitive to the tie order; see "Cross-check") |
| W at 3,066 checks (1,000 draws) | mean 10.28; 5th / 50th / 95th percentile 7 / 10 / **14**; share with net ≥ 14 0.085; draw 0: 22 runs, 2,971 checks, 14 fixed |
| R (random pairs) at 3,066 | fixed 5, broken 1 |
| K1 (recorded) at 3,066 | fixed 10, broken 1 |
| Decision | **STOP**: (i) 14 ≥ 14; (ii) 14 is not above W's 95th percentile 14 |

**By kind at the budget** (runs touched / checks / fixed / broken): argmax 2 / 6 / 1 / 0; argmin 3 / 174 / 1 / 0; compare_two 29 / 2,134 / 11 / 2; count_one 16 / 752 / 3 / 0.

**Curve** (checks: fixed / broken): 500: 10 / 0; 1,000: 11 / 1; 1,500: 13 / 2; 2,000: 14 / 2; 2,500: 15 / 2; 3,000: 15 / 2; 3,066: 16 / 2; 4,000: 16 / 2; 5,000: 15 / 2; 6,000: 16 / 2; 7,000: 23 / 2; 8,000: 23 / 1; 9,000: 25 / 0.

## Cross-check [Src]
An independent scratch script was written from the registered text. It shares only `parse_label` with the registered tools. It builds its own:
- runs, scope rules and errors-only answer;
- draws and matrices;
- constrained least squares (supports enumerated, the last free variable eliminated);
- count_one risk (by division of the generating polynomial, not prefix and suffix products);
- compare_two risk, Monte Carlo, order, W and R.

| Item | Registered output | Cross-check |
|---|---|---|
| Runs, labels, differing runs, questions | 50, 9,251, 32, 747 | same |
| C1 at m = 200: mean net; 5th / 50th / 95th percentile | 3.63; 1 / 4 / 7 | same |
| C1 substitution only, mean net | 3.02 | same |
| C1 d: mean; 5th percentile; decision | 0.61; −3; STOP | same |
| C1 correction only, all-gold matrix | 4 fixed, 1 broken | same |
| B1 contributions | – | equal for all 8,831 observed lines within 2.1 × 10⁻¹⁵ |
| B1 at 3,066 checks | 16 fixed, 2 broken, net 14 | same |
| B1 W 95th percentile at 3,066; mean | 14; 10.28 | same |
| B1 R at 3,066 | 5 / 1 | same |
| B1 pairs with a contribution above 0 | 1,237 | same |
| B1 decision | STOP | same |
| B1 checks to reach net 14 | 2,554 | **2,244** (differs) |

**The B1 order depends on floating-point noise [Src]/[Syn].**
- The two implementations order the pairs differently from position 527 on. Their contributions differ by at most 2.1 × 10⁻¹⁵, but 1,492 adjacent contributions in the registered order differ by less than 10⁻¹².
- These are mathematically tied values (for example, lines of the same run with the same distribution and observed label). Rounding noise orders them, not the registered sha256 tie-break.
- **Effect on the curve:**
  - At 3,066 checks both orders give 16 / 2, but their curves differ in between (at 2,244 checks: 14 / 2 against 16 / 2), hence the different "checks to net 14".
  - With the contributions rounded to 12 decimals and ties broken by sha256, as the rule is written, the cross-check gives **12 fixed, 2 broken, net 12** at 3,066 checks (checks to net 14: 3,369).
  - B1's decision is STOP in all three orders. The registered output is the result of record; the tie handling is a deviation of the implementation from the written rule. It is reported, not corrected after the fact [doc].

## Reading [Syn]
- **The confusion-matrix correction adds little and is unstable.**
  - At m = 200 it raises the mean net from 3.02 (gold labels of the 200 questions alone) to 3.63.
  - In 5% of the draws it loses 3 or more runs against the substitution alone.
  - Its breaks come from compare_two runs (2.01 per draw), where a corrected count can cross the other candidate's count.
  - Even with the matrix of all 747 questions, the correction alone fixes 4 runs and breaks 1.
  - A matrix shared by all runs cannot recover a run's own errors when they differ from the pooled pattern, and count_one needs the exact count.
- **B1 front-loads its gains but then behaves like random checks.**
  - 10 runs are fixed within the first 500 checks (K1: 1; R: 2 in the margin-gold grid).
  - Only 1,237 pairs have a contribution above 0; after them the order is effectively random. At the budget, B1's net (14, or 12 with ties as written) does not beat whole runs in random order (95th percentile 14).
- **Both directions STOP at this budget and upper bound.** Neither a global correction of the counts nor flip-risk targeting with K-direct probabilities reaches the registered thresholds against its controls.

## Limits
- **Upper bound:** the errors-only answer assumes that the root aggregates exactly. The checker is gold.
- **Not independent units:** 50 runs from 36 tasks over 2 context windows.
- **Post hoc motivation; thresholds set after earlier results were seen** (net ≥ 14, 3,066 checks, m = 200, the 5th-percentile and W conditions).
- **C1's matrix is in-sample:** it is estimated from the same runs it corrects.
- **The budgets are not directly comparable:** C1 counts a check per question; B1, K1, M1 and G count per (run, question) pair. m = 200 replaces about 2,478 labels.
- **B1's model:** it assumes independent lines and uses K-direct probabilities (AUROC 0.655); the tie order depends on floating-point noise (above).
- **One primary rule per direction, each decided on its own;** no statistical test.

## Verbatim output [Src]
`experiments/rlm-repro/outputs/aac_analysis.txt` (aggregates only):
```
Aggregate-aware correction (family "aggregate-aware correction"): offline, gold checker, the 50 S1 depth-1 runs; the answer level is the errors-only upper bound, not a run score; two primary rules (C1, direction (c); B1, direction (b)), each with its own decision.
units 747; runs 50, of which differ from gold 32; single-question labels 9251; GO needs net fixed runs >= 14

## C1: gold checks of m questions plus count correction with a confusion matrix (direction (c); primary rule of that direction)
C1 m = 50 (descriptive): over 1000 draws mean fixed 4.25, broken 2.53, net 1.72; net 5th / 50th / 95th percentile -2 / 2 / 5; runs whose result changed mean 6.78; (run, question) pairs replaced by gold mean 620.1
C1 m = 100 (descriptive): over 1000 draws mean fixed 4.66, broken 2.26, net 2.40; net 5th / 50th / 95th percentile -1 / 2 / 6; runs whose result changed mean 6.92; (run, question) pairs replaced by gold mean 1239.8
C1 m = 200 (primary): over 1000 draws mean fixed 5.64, broken 2.01, net 3.63; net 5th / 50th / 95th percentile 1 / 4 / 7; runs whose result changed mean 7.65; (run, question) pairs replaced by gold mean 2477.7
C1 m = 400 (descriptive): over 1000 draws mean fixed 7.70, broken 1.59, net 6.12; net 5th / 50th / 95th percentile 3 / 6 / 11; runs whose result changed mean 9.29; (run, question) pairs replaced by gold mean 4955.0
C1 m = 747 (every question checked: every line gold, descriptive): over 1000 draws mean fixed 32.00, broken 0.00, net 32.00; net 5th / 50th / 95th percentile 32 / 32 / 32; runs whose result changed mean 32.00; (run, question) pairs replaced by gold mean 9251.0
C1 m = 200, by kind (sums over the 1000 draws): argmax fixed 330, broken 0; argmin fixed 911, broken 0; compare_two fixed 3728, broken 2009; count_one fixed 670, broken 0
C1 m = 200, substitution only (the same draws, no correction; descriptive): mean fixed 3.21, broken 0.19, net 3.02; net 5th / 50th / 95th percentile 1 / 3 / 5
C1 correction only with the matrix of all 747 questions (no substitution; the 'true matrix' bound, descriptive): fixed 4, broken 1, net 3
C1: d = net(C1) - net(substitution only) per draw at m = 200: mean 0.61, 5th / 50th / 95th percentile -3 / 1 / 4
C1: DECISION STOP (over 1000 draws at m = 200: (i) mean net 3.63 < 14; (ii) 5th percentile of the net 1 >= 0; (iii) mean d 0.61 > 0 and 5th percentile of d -3 < 0)

## B1: checks targeted by the risk that the observed answer flips (direction (b); primary rule of that direction)
B1: run risk (K-direct model) 5th / 50th / 95th percentile 0.000 / 0.511 / 1.000; pairs with a contribution above 0 1237 of 9251
B1: at the budget: checks 3066, fixed 16, broken 2, net 14; checks to reach net 14 on the full order: 2554
B1: by kind at the budget: argmax runs touched 2, checks 6, fixed 1, broken 0; argmin runs touched 3, checks 174, fixed 1, broken 0; compare_two runs touched 29, checks 2134, fixed 11, broken 2; count_one runs touched 16, checks 752, fixed 3, broken 0
B1: curve (checks:fixed/broken) 500:10/0 1000:11/1 1500:13/2 2000:14/2 2500:15/2 3000:15/2 3066:16/2 4000:16/2 5000:15/2 6000:16/2 7000:23/2 8000:23/1 9000:25/0
B1 against the controls at 3066 checks (R descriptive; W's 95th percentile enters the decision): R fixed 5, broken 1; W draw 0 runs 22, checks 2971, fixed 14; W over 1000 draws net mean 10.28, 5th / 50th / 95th percentile 7 / 10 / 14, share with net >= 14 0.085; K1 (recorded) fixed 10, broken 1
B1: DECISION STOP ((i) net 14 >= 14 with 3066 <= 3066 checks; (ii) net 14 <= W's 95th percentile 14 at the same checks)

Limits: errors-only upper bound (assumes the root aggregates exactly); 50 runs from 36 tasks over 2 context windows; post hoc motivation (after G, M1 and checker strength and confidence); K-direct has an AUROC of 0.655 for 'original label correct', and B1's independence model ignores the correlation of errors within a run; C1 uses gold labels to estimate the correction, and its matrix is estimated from the same runs it corrects; C1 counts a check per question (applied to every run that asked it), B1 per (run, question) pair; the checker is gold; two primary rules of two directions, each decided on its own, no statistical test.
```

## Data rules
The script reads the S1 trajectories, the shards and the K scores locally. Its output holds aggregates only and was scanned for label names and questions. No dataset text, gold label, label name, question or model response is committed.
