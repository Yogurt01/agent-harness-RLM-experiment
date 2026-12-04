# Method phase: label checks at the answer level (summary, 2026-11-19 to 2026-11-25)

**Status:** summary of the label-check experiments of the method phase (2026-11-19 to 2026-11-25): the label-check pilot, the margin-targeted gold checks, checker strength and confidence, and aggregate-aware correction. Every number is copied from the committed results files named in each row; nothing is recomputed and there is no new test. The clean depth-0 baseline (Kaggle versions 25 and 26) is not a label check and is not summarised here.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels or label names, model responses or prompts from the dataset appear here.

## Common setting [Src]
- **Units:** 747 questions of 2 trec_coarse context windows; the answer level uses the 50 S1 depth-1 runs (Step A, Qwen3-4B-Instruct-2507, 16K) with the errors-only answer of `822da80`. At most 32 runs can be fixed. Original label accuracy 75.6% (565 of 747). [label-check-pilot.md](label-check-pilot.md), "Design and sessions".
- **Answer level:** fixed = the run's answer becomes equal to gold; broken = the reverse. It is an upper bound under exact aggregation, not a run score.
- **Threshold:** every primary rule needs net (fixed − broken) ≥ 14; rules with a model checker also need an exact binomial test.

## Main table (answer level)
| Rule | Origin | Checker | Checks or budget | Fixed / broken / net | Against controls | Decision | Source |
|---|---|---|---|---|---|---|---|
| A: same prompt, Qwen3-4B, 5 seeds | Mentor 2026-11-20 | Qwen3-4B | 747 questions × 5 replies | 3 / 2 / 1 | – | **STOP** (net 1 < 14) | [label-check-pilot.md](label-check-pilot.md), "Primary criterion" |
| C: Qwen3-8B | Mentor 2026-11-20 | Qwen3-8B | 747 × 5 | 8 / 3 / 5 | – | **STOP** (net 5 < 14) | same |
| D: Mistral-7B (other family) | Mentor 2026-11-20 | Mistral-7B-Instruct-v0.3 | 747 × 5 | not computed (incomplete) | – | **STOP** (gate D failed: 63.5% parsable) | same; "Validity gates" |
| E: Qwen3-4B verifies its label | Mentor 2026-11-20 | Qwen3-4B | 747 × 5 | 4 / 2 / 2 | – | **STOP** (net 2 < 14) | same |
| G-all | Mentor 2026-11-20 (gold oracle) | gold | 9,251 labels | 32 / 0 / 32 | – | descriptive | [label-check-pilot.md](label-check-pilot.md), "G" |
| G-named | Mentor 2026-11-20 (gold oracle) | gold | 3,066 labels | 7 / 1 / 6 | G-random 6 / 0 | descriptive | same |
| G-random | Mentor 2026-11-20 (gold oracle) | gold | 3,066 labels | 6 / 0 / 6 | – | descriptive | same |
| M1: whole runs by observed margin | Report #09 (b) (named in its Plan) | gold | 2,944 labels (26 runs) | 17 / 0 / 17 | R 5 / 1; W at 2,944: mean 9.94, 95th percentile 14, share ≥ 17 0.005 | **GO** (net 17 ≥ 14) | [margin-gold-checks.md](margin-gold-checks.md), "Primary rule M1"; W: [checker-strength-confidence.md](checker-strength-confidence.md), "Descriptive results" |
| F: Qwen2.5-32B-Instruct-AWQ | Report #09 (a) | Qwen2.5-32B (4-bit) | 747 × 5 | 5 / 3 / 2 (p = 0.727) | – | **STOP** (net 2 < 14) | [checker-strength-confidence.md](checker-strength-confidence.md), "Primary decisions" |
| K1: least confident pairs (K-direct) | Report #09 (b) | gold | 3,066 pairs | 10 / 1 / 9 | R 5 / 1; W draw 0: 14 fixed at 2,971 checks, 95th percentile 14 | **STOP** (net 9 < 14) | same; "Descriptive results" |
| C1: 200 gold questions + matrix correction | Report #09 (c) | gold | 200 questions (about 2,478 labels replaced) | mean 5.64 / 2.01 / 3.63 (1,000 draws) | substitution only 3.21 / 0.19 / 3.02; d mean 0.61, 5th percentile −3; true matrix alone 4 / 1 / 3 | **STOP** ((i) 3.63 < 14; (iii) 5th percentile of d −3 < 0) | [aggregate-aware-correction.md](aggregate-aware-correction.md), "C1" |
| B1: flip-risk targeted pairs (K-direct) | Report #09 (b) | gold | 3,066 pairs | 16 / 2 / 14 | W 95th percentile 14 (mean 10.28); R 5 / 1; with ties broken as written: net 12 | **STOP** ((ii) 14 not above 14) | [aggregate-aware-correction.md](aggregate-aware-correction.md), "B1", "Cross-check" |
| R1-keyed: numbered batches of 10 (fixed prompt) | Mentor 2026-11-27 | Qwen3-4B | 747 units × 5 seeds (75 batches) | 15 / 1 / 14 (p = 0.000519) | – | **GO** (net 14 ≥ 14; Holm rejected) | [subcall-formats.md](subcall-formats.md), "Results" |
| R3: label definitions (fixed prompt) | Mentor 2026-11-27 | Qwen3-4B | 747 × 5 | 11 / 1 / 10 (p = 0.006348) | – | **STOP** (net 10 < 14) | same |
| R2: symmetric yes / no, scored (fixed prompt) | Mentor 2026-11-27 | Qwen3-4B (scoring) | 747 × 6 labels (not sent) | not computed (incomplete) | – | **STOP** (scoring sanity check failed; R2 not sent) | same; "Session" |
| R1-keyed robustness P1: new batching, seed 1 (fixed prompt) | Mentor 2026-11-27 | Qwen3-4B | 747 units × 5 seeds (75 batches) | 10 / 3 / 7 (p = 0.092285) | original batching 15 / 1 / 14 | NOT ROBUST (with P2, P3: median net 13 < 14) | [r1keyed-robustness.md](r1keyed-robustness.md), "Results" |
| R1-keyed robustness P2: new batching, seed 2 (fixed prompt) | Mentor 2026-11-27 | Qwen3-4B | 747 × 5 (75 batches) | 16 / 2 / 14 (p = 0.001312) | same | same | same |
| R1-keyed robustness P3: new batching, seed 3 (fixed prompt) | Mentor 2026-11-27 | Qwen3-4B | 747 × 5 (75 batches) | 15 / 2 / 13 (p = 0.002350) | same | same | same |
| Cross-partition voting A20, 131K Step A-131K runs (fixed prompt, 4 batchings × 5 seeds) | Mentor 2026-11-27 | Qwen3-4B | 4,944 units × 20 replies (1,980 batches) | 2 / 7 / −5 (p = 0.179688) | single batchings 4 / 2, 2 / 7, 8 / 1, 2 / 7 | **STOP** (net −5 < 9) | [voting-131k.md](voting-131k.md), "Results" |
| Cross-partition voting A20, 131K read budget runs (descriptive) | Mentor 2026-11-27 | Qwen3-4B | same replies | 3 / 6 / −3 (p = 0.507812) | – | descriptive | same; "Descriptive" |
| Answer-driven sub-calls: P2 sampling stop (α 0.1, n0 50) against P0, 131K comparison tasks (fixed prompt, no root) | Mentor 2026-11-30 | Qwen3-4B (R1-keyed replies of the full-coverage replay) | 25 tasks × 200 orders; mean asks 131.0 against 1,414.4 (ratio 0.093) | not this measure: correct % 72.86 against 76.00 (Δ −3.14 points; 95% lower bound −7.66) | S1 (post hoc): 74.5 against 75.0 at 0.556 of B-all | **STOP** (Δ < −2.0; lower bound < −5.0) | [answer-driven-subcalls-k131.md](answer-driven-subcalls-k131.md), "Primary result" |
| Keyed batches with a root: K (library prompt + guidance for numbered batches of 10, counting in code) against d1 (library prompt), comparison tasks, intention to treat | Mentor 2026-11-30 | Qwen3-4B root and sub-calls (Kaggle versions 27 and 28) | 24 tasks × 4 seeds per arm; 14 of 160 K runs sent a numbered batch | not this measure: fully correct K 56.25 against d1 48.96 points (+7.29; 9 / 7 / 8 tasks) | all 40 tasks: +3.125 points (p = 0.541) | **STOP** (p = 0.345, Holm 0.690; not detected, MDE about 18.3) | [keyed-batches-root.md](keyed-batches-root.md), "Tests" |
| Labelling helper in the REPL: H (library prompt + a paragraph + the REPL helper `label_lines`, numbered sub-LLM batches of 10) against d1 (library prompt, versions 27/28), comparison tasks, intention to treat | Mentor 2026-11-30 | Qwen3-4B root and sub-calls (Kaggle version 29; control from versions 27/28) | 24 tasks × 4 seeds per arm; 0 of 160 H runs called `label_lines` | not this measure: fully correct H 45.83 against d1 48.96 points (−3.125; 7 / 6 / 11 tasks) | all 40 tasks: −1.25 points (p = 0.866) | **STOP** (p = 0.725, Holm 1.0; not detected, MDE about 18.3) | [labelling-helper.md](labelling-helper.md), "Tests" |
| Helper compliance pilot: H2 (library prompt with `label_lines` listed through the library's custom_tools, with an example), comparison tasks, seed 1 | Mentor 2026-11-30 | Qwen3-4B root and sub-calls (Kaggle version 30) | 24 runs; 0 of 24 called `label_lines` | not this measure: compliance gate (runs with ≥ 1 call) | fully correct 10 of 24 (d1 of versions 27/28 at seed 1: 11; descriptive) | **STOP this direction** (gate 0 of 24, ≥ 12 needed) | [helper-compliance-pilot.md](helper-compliance-pilot.md), "Gate" |
| Harness-labelled context: HL (library prompt + a `label_field` data entry; every context line carries a sub-model label written by the harness) against d1 (library prompt, versions 27/28), comparison tasks, intention to treat | Mentor 2026-12-03 | Qwen3-4B root (Kaggle version 31; labels from the full-coverage replay; control from versions 27/28) | 24 tasks × 4 seeds per arm; HL used the label field in 130 of 160 runs, 3 sub-calls in total | not this measure: fully correct HL 59.38 against d1 48.96 points (+10.4167; 11 / 8 / 5 tasks); harness-only on the same labels 75.0% | all 40 tasks: +7.50 points (p = 0.277) | **STOP** (p = 0.362, Holm 0.555; not detected, MDE about 18.3) | [harness-labelled-context.md](harness-labelled-context.md), "Tests" |
| Planner + harness executor: HA (one planner call with a fixed prompt and the task's root prompt, no context, returns a JSON plan; code counts HL's labels and computes the answer) against d1 (library prompt, versions 27/28), comparison tasks, intention to treat | Mentor 2026-12-03 | Qwen3-4B planner (Kaggle version 32; labels from the full-coverage replay; control from versions 27/28) | 24 tasks × 4 seeds per arm; 1 planner call per run; 144 of 144 plans readable | not this measure: fully correct HA 75.00 against d1 48.96 points (+26.0417; 15 / 6 / 3 tasks); HA = harness-only answer in 144 of 144 runs | 36 tasks: +20.14 points (p = 0.024); HA − HL on comparison +15.63 (descriptive) | **GO** (p = 0.042, Holm 0.047; rejected) | [planner-harness-executor.md](planner-harness-executor.md), "Tests" |
| O: gold-chosen relevant wrong labels | reference (uses gold) | gold | 48 labels for 14 runs; 989 for all 32 | 32 / 0 / 32 (at 989) | – | descriptive (lower bound on the checks needed) | [margin-gold-checks.md](margin-gold-checks.md), "Descriptive" |

Origin (as defined by the project lead, 2026-11-26): "Mentor 2026-11-20" = the mentor's suggestions for the pilot (majority voting as a baseline, a model of another family, another way of doing the task, a gold or human checker as an oracle); "Report #09 (a)" = a much stronger checker (a larger model or a human annotator); "Report #09 (b)" = choosing the labels to check by how close the answer is to flipping; "Report #09 (c)" = a statistical correction of the counts instead of fixing single labels. "Mentor 2026-11-27" = the mentor's reply of 2026-11-27: change how the root splits the work so that the answer depends less on single labels (rows added 2026-11-28; these formats are fixed by us, not chosen by a root; the three R1-keyed robustness rows, added 2026-11-30, re-batch the same units for the same format; the two cross-partition voting rows, added 2026-11-30, use other units, the 131K data). "Mentor 2026-11-30" = the mentor's direction of 2026-11-30: what the root needs from its sub-calls to answer correctly with the fewest sub-calls; its rows (added 2026-12-02) measure the correct share of the answer from line labels and the asks (offline), and the fully correct share of runs with a root (keyed batches), not fixed and broken runs. "Mentor 2026-12-03" = the mentor's reply of 2026-12-03 17:30: the harness may ask the sub-model for every line's label so that the root only counts; the priority is to show that splitting responsibility between the LLM and the harness brings a real benefit (rows added 2026-12-04: harness-labelled context, and planner + harness executor, which followed from its result).

## Label level and confidence
| Check | Parse rate of replies | Accuracy original → checked | Fixes (fix rate) | Breaks (break rate) | Source |
|---|---|---|---|---|---|
| A | 99.4% | 75.6% → 75.4% | 10 (5.5%) | 12 (2.1%) | [label-check-pilot.md](label-check-pilot.md), "Descriptive measures" |
| C | 92.2% | 75.6% → 72.4% | 55 (30.2%) | 79 (14.0%) | same |
| D | 63.5% | 75.6% → 65.9% | 61 (33.5%) | 134 (23.7%) | same |
| E | 98.0% | 75.6% → 74.7% | 34 (18.7%) | 41 (7.3%) | same |
| F | 85.7% | 75.6% → 81.5% (not ≥ 90%) | 82 (45.1%) | 38 (6.7%) | [checker-strength-confidence.md](checker-strength-confidence.md), "F at the label level" |
| R3 | 100.0% | 75.6% → 83.7% | 106 (58.2%) | 46 (8.1%) | [subcall-formats.md](subcall-formats.md), "Results" |
| R1-keyed | 88.9% of items | 75.6% → 80.6% | 99 (54.4%) | 62 (11.0%) | same |

| Confidence score | Units | AUROC of the margin ("original label correct") | AUROC of p(original label) | Source |
|---|---|---|---|---|
| K-direct | 747 (743 for p) | 0.655 | 0.671 | [checker-strength-confidence.md](checker-strength-confidence.md), "Confidence as a signal" |
| K-prefix | **260 of 743** (the 4B server ran out of memory) | 0.789 | 0.789 | same; "Session" |

## What these results show [Syn]
1. The errors that change an answer are few: a gold check of exactly the right labels fixes all 32 differing runs with 989 checks (O), against 9,251 for checking every label (G-all).
2. No observable signal tried here picked those labels out better than checking whole runs in random order: K1 and B1 do not beat W at 3,066 checks. M1's net 17 lies above W's 95th percentile, but its checked runs differ from gold at the base rate (65% against 64%), so its advantage came from fitting small whole runs first, not from the margin.
3. No model checker reached the label accuracy that a check needs: from 4 B to 32 B parameters the checked accuracy stayed between 65.9% and 81.5%, below the about 90% line, and every model check stopped.
4. The confusion-matrix correction added almost nothing to the gold labels it was built from: 3.63 against 3.02 net runs at m = 200, and it lost 3 or more runs in 5% of the draws.

## Limits
- **Small sample:** 50 runs from 36 tasks over 2 context windows; the runs and questions are not independent.
- **Upper bound:** the answer level assumes that the root aggregates the labels exactly.
- **Post hoc motivation:** each design after the pilot was written after the previous results were seen.
- **B1's tie order** depended on floating-point noise (net 14 as registered, 12 with ties broken as written; STOP either way).
- **K-prefix is incomplete:** 260 of 743 units were scored; its AUROC holds for that subset only and is not a signal available before the model answers.
- **Budgets are not identical units:** C1 counts checks per question; the other gold rules count (run, question) labels; the model checks used 5 replies per question.
