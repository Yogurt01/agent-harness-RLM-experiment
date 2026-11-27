# Decomposition strategies of depth-1 roots (post hoc, descriptive; 2026-11-27; 0 GPU-h)

**Status: POST HOC / DESCRIPTIVE; no test, no p-value, no confirmatory claim.**
- In every source most depth-1 runs send no context to a sub-call; the root reads the context with code (S1: 84 of 160 runs).
- The main delegated strategy is one question per sub-call.
- No strategy chosen by the roots made the answer robust to label errors:
  - **Per question:** label accuracy is 72.0% (S1), and the errors-only answer differs from gold in 32 of 50 S1 runs.
  - **Per chunk with per-line labels:** no more accurate (65.5% on the aligned items).
- **Within the same task, the strategies differ little in S1** (no context sub-call minus per question: −0.6 points over 26 tasks; 5 higher, 6 lower, 15 equal).
- The strategy is chosen by the root, so every difference here is confounded with task difficulty.

[Src] `experiments/rlm-repro/outputs/decomposition_analysis.txt`; plan: [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Decomposition strategies (post hoc, descriptive)"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Motivation:** the mentor's reply on method (relayed 2026-11-27): change how the root splits the work so that the answer depends less on single labels; this direction comes first. This analysis is the first, descriptive step ([docs/decision-log.md](../docs/decision-log.md), row of 2026-11-27).
- **Plan:** committed in `226242d` before any score was read; self-check fixed in `cd494e6` (see "Run").
- **Sources:** depth-1 rows (arm "lib"), 160 runs and 40 tasks each; each reported on its own, nothing pooled.

| Source | Folder | Model, data | Role |
|---|---|---|---|
| S1 | `outputs/stepA/` (Step A, version 7) | Qwen3-4B-Instruct-2507, trec_coarse 16K, 2 windows | primary |
| S4 | `outputs/cb2/cb2/` (cb-full-d1, version 26) | the same configuration as S1 (checked) | primary, a repeat of S1: **152 of 160 runs identical** |
| S2 | `outputs/wrep/wrep/` (version 15) | Qwen3-4B, app_reviews / formality / negation / yahoo, 8 windows | secondary |
| S3 | `outputs/m8b2_s{1,2,3}/m8b2/` (versions 22–24) | Qwen3-8B, trec_coarse 16K, enforced task limit | secondary |

- **Strategy of a run** from its completed sub-calls. q is the number of context questions (≥ 20 characters) in the prompt; nq is the task's count.

| Strategy | Rule |
|---|---|
| **iv_a** | no completed sub-call |
| **iv_b** | only sub-calls with q = 0 (the root reads by code) |
| **i** | per question only (q = 1) |
| **ii** | per chunk only (2 ≤ q < 0.9 nq) |
| **ii_lines** | ii, more than half of the chunk replies hold ≥ q / 2 label mentions |
| **ii_counts** | ii, otherwise (counts or summaries) |
| **iii** | whole context only (q ≥ 0.9 nq) |
| **combined** | two or more of i, ii, iii |

- **Measures:**
  - **Per-question accuracy:** the shared label parser.
  - **Aligned line labels:** a "lines" reply is paired with the prompt's item lines only when the counts match.
  - **Count errors:** reported minus gold, from bare integers or label–integer lines.
  - **Error propagation:** the errors-only answer of `822da80`, in rule-resolved tasks.
  - **Within task:** tasks whose four seeds use ≥ 2 coarse strategies.
- **Hand check:** done before the plan, on structure only. 12 S1 runs and 12 sub-calls; the rule agreed with the agent's reading in 12 of 12 of each.

## Run [Src]
| Attempt | Time | Script sha256 | Exit | Outcome |
|---|---|---|---|---|
| 1 | 2026-11-27 21:56:22 +07 | `24a37af2…` (`226242d`) | 2 | stopped at a self-check; no result produced |
| 2 (counted) | 2026-11-27 22:00:44 +07 | `3ef26562…` (`cd494e6`) | **0**, stderr empty | every self-check reproduced; output written |

- **Deviation (2026-11-27, approved by the project lead):**
  - **Bug:** the first run counted the enforced-limit replies of every sub-call kind of S3: 1,680 = 1,567 single-question + 40 per-chunk + 73 no-context. The recorded number counts only the single-question sub-calls with gold (1,567).
  - **Fix:** only that count was changed; no rule, threshold or measure. A new synthetic test was added (D10); 36 / 36 tests pass.
  - **Rerun:** the analysis was re-run once.
  - The first run's files are `outputs/decomposition_analysis.attempt1.*`.
- **Self-checks reproduced in run 2:**

| Check | Values |
|---|---|
| S1 runs by sub-call kind | 51 / 19 / 12 / 61 |
| S1 sub-calls by kind | 10,476 / 202 / 21 / 1,661 |
| S4 sub-calls; runs with a sub-call | 13,734; 87 |
| S1 vs S4 configuration | equal; 152 identical runs |
| Single-question sub-calls, parsable, accuracy | S1 10,476 / 9,992 / 72.0%; S2 5,789 / 5,756 / 75.8%; S3 13,089 / 7,903 / 78.2% |
| Errors-only runs / answer differs | S1 50 / 32; S2 28 / 9; S3 31 / 19 |
| Output scan | 0 label names, 0 question texts |

## Results [Src]
**Main table.** FC = fully correct (%); MS = mean score (points). Accuracy and count errors are on the strategy's own sub-calls.

**S1 (primary; Qwen3-4B, trec_coarse 16K):**

| Strategy | Runs | Tasks | FC | MS | Label accuracy or count error |
|---|---|---|---|---|---|
| iv_a no sub-call | 73 | 35 | 43.8 | 45.1 | – |
| iv_b no-context sub-calls only | 11 | 10 | 45.5 | 50.6 | – |
| i per question | 51 | 29 | 31.4 | 33.7 | 72.0% of parsable (95.4% of 10,476 parsable); per-run median 73.0% (47 runs) |
| ii_lines | 13 | 12 | 30.8 | 36.9 | aligned 36 of 158 replies; 65.5% of 632 items |
| ii_counts | **0** | 0 | – | – | – |
| iii whole context | 6 | 5 | 33.3 | 33.3 | 13 replies (3 lines, 10 counts); none aligned, no count pair |
| combined (all: chunk + whole) | 6 | 6 | 33.3 | 33.4 | chunk: 22 lines replies (0 aligned), 22 count replies; 19 pairs from 11 replies: exact 10.5%, median absolute error 3, mean signed error +0.26; whole: 3 pairs from 1 reply, none exact, absolute errors 75, 89 and 1,938 |
| **all** | 160 | 40 | 38.1 | 40.3 | – |

**S4 (repeat of S1):** every row equals S1 except the per-question row. There: 51 runs, FC 31.4, MS 33.7; 10,461 single-question sub-calls with gold, 95.6% parsable, accuracy 72.1%, per-run median 72.8%. All 160: FC 38.1, MS 40.3.

**S2 (secondary; Qwen3-4B, four other datasets, 8 windows):**

| Strategy | Runs | Tasks | FC | MS | Label accuracy or count error |
|---|---|---|---|---|---|
| iv_a | 115 | 38 | 42.6 | 45.5 | – |
| iv_b | 2 | 2 | 50.0 | 50.0 | – |
| i | 33 | 22 | 66.7 | 69.3 | 75.8% of parsable (99.4% of 5,789); per-run median 78.9% |
| ii_lines | 6 | 6 | 66.7 | 68.3 | aligned 3 of 22 replies; 75.6% of 45 items |
| ii_counts | 1 | 1 | 0.0 | 0.0 | 15 count replies, no count pair |
| iii | 3 | 3 | 33.3 | 52.1 | 3 replies; none aligned, no count pair |
| combined | 0 | 0 | – | – | – |
| **all** | 160 | 40 | 48.1 | 51.1 | – |

**S3 (secondary; Qwen3-8B, trec_coarse 16K):**

| Strategy | Runs | Tasks | FC | MS | Label accuracy or count error |
|---|---|---|---|---|---|
| iv_a | 115 | 40 | 18.3 | 19.5 | – |
| iv_b | 9 | 9 | 0.0 | 0.0 | – |
| i | 33 | 23 | 18.2 | 24.0 | 78.2% of parsable (68.6% of 11,522 without the enforced-limit text); per-run median 74.5% |
| ii_lines | 1 | 1 | 0.0 | 0.0 | 188 lines replies, none aligned |
| ii_counts | 1 | 1 | 0.0 | 0.0 | 111 count replies, no count pair |
| iii | 1 | 1 | 0.0 | 0.0 | 1 count pair, absolute error 1,938 |
| combined | 0 | 0 | – | – | – |
| **all** | 160 | 40 | 16.9 | 19.0 | – |

**Error propagation (errors-only answer, rule-resolved tasks):**

| Source, strategy | Runs with line labels | Errors-only answer ≠ gold | FC when ≠ gold | FC when = gold |
|---|---|---|---|---|
| S1 i | 50 | 32 | 3 of 32 | 12 of 18 |
| S1 ii_lines | 8 | 5 | 0 of 5 | 2 of 3 |
| S4 i | 50 | 32 | 2 of 32 | 13 of 18 |
| S2 i | 28 | 9 | 2 of 9 | 18 of 19 |
| S2 ii_lines | 2 | 2 | 0 of 2 | – |
| S3 i | 31 | 19 | 2 of 19 | 2 of 12 |

**By question type (S1; coarse strategy: runs, FC, MS):**

| Task type (tasks) | iv | i | ii | iii | combined | all |
|---|---|---|---|---|---|---|
| LEAST_FREQ (2) | 2, 50.0, 50.0 | 3, 33.3, 33.3 | 2, 100.0, 100.0 | – | 1, 100.0, 100.0 | 8, 62.5, 62.5 |
| MOST_FREQ (4) | 13, 92.3, 92.3 | 3, 33.3, 33.3 | – | – | – | 16, 81.2, 81.2 |
| NUMERIC_ONE_CLASS (12) | 20, 0.0, 7.6 | 16, 0.0, 7.6 | 6, 0.0, 13.2 | 4, 0.0, 0.0 | 2, 0.0, 0.2 | 48, 0.0, 7.4 |
| RELATIVE_FREQ (21) | 45, 46.7, 46.7 | 29, 48.3, 48.3 | 5, 40.0, 40.0 | 2, 100.0, 100.0 | 3, 33.3, 33.3 | 84, 47.6, 47.6 |
| SECOND_MOST_FREQ (1) | 4, 75.0, 75.0 | – | – | – | – | 4, 75.0, 75.0 |

- **S4:** equal to S1 except NUMERIC_ONE_CLASS all MS 7.3.
- **S2:**
  - NUMERIC_ONE_CLASS (9 tasks): iv 12.5 FC (24 runs), i 42.9 (7 runs).
  - RELATIVE_FREQ (18 tasks): iv 37.0 (54 runs), i 75.0 (16 runs).
  - LEAST_FREQ (5) and MOST_FREQ (7): iv and i within 10 points.
- **S3:**
  - NUMERIC_ONE_CLASS: iv 0.0 (31 runs), i 5.9 (17 runs).
  - RELATIVE_FREQ: iv 11.8 (68 runs), i 23.1 (13 runs).
- The full rows are in the output file.

**Within task.** A − B per task, then averaged over tasks. Higher / lower / equal refer to fully correct.

| Source (comparable tasks) | Pair | Tasks | FC difference (points) | MS difference (points) | Higher / lower / equal |
|---|---|---|---|---|---|
| S1 (34 of 40) | iv − i | 26 | −0.6 | −3.5 | 5 / 6 / 15 |
| | iv − ii | 11 | +4.5 | +3.0 | 2 / 1 / 8 |
| | iv − iii | 3 | −33.3 | −33.3 | 0 / 1 / 2 |
| | iv − combined | 6 | +16.7 | +17.2 | 2 / 0 / 4 |
| | i − ii | 9 | −11.1 | −6.3 | 0 / 1 / 8 |
| | i − iii | 4 | −25.0 | −5.8 | 0 / 1 / 3 |
| | i − combined | 3 | 0.0 | 0.0 | 0 / 0 / 3 |
| | ii − iii | 3 | −33.3 | −33.0 | 0 / 1 / 2 |
| | ii − combined | 1 | 0.0 | 0.0 | 0 / 0 / 1 |
| S4 (34 of 40) | iv − i | 26 | −0.0 | −2.9 | 5 / 6 / 15 |
| S2 (24 of 40) | iv − i | 20 | −19.2 | −21.3 | 3 / 9 / 8 |
| | iv − ii | 5 | 0.0 | +3.3 | 0 / 0 / 5 |
| | i − ii | 5 | −10.0 | −6.8 | 0 / 1 / 4 |
| S3 (25 of 40) | iv − i | 23 | −8.7 | −10.7 | 1 / 4 / 18 |
| | iv − ii | 2 | 0.0 | 0.0 | 0 / 0 / 2 |

- **S4:** its other pairs equal S1's.
- **Pairs with ≤ 3 tasks** (S2 iv − iii, i − iii, ii − iii; S3 iv − iii, i − iii) are in the output file.

**Sensitivity (short questions).** The table counts no-context sub-calls whose prompt holds only item lines of questions under 20 characters. In every source **0 iv_b runs** have such a sub-call, so no run would leave strategy iv under a rule that also counted short questions.

| Source | Such sub-calls | iv_b runs with one |
|---|---|---|
| S1 | 30 of 1,661 | 0 of 11 |
| S4 | 30 of 3,050 | 0 of 11 |
| S2 | 10 of 321 | 0 of 2 |
| S3 | 165 of 1,003 | 0 of 9 |

**S1 vs S4:**
- 152 runs are identical (same strategy and score).
- 8 runs differ, all per question in both sessions. Fully correct in those 8: both 0 in 6 runs; S1 0 and S4 1 in 1 run; S1 1 and S4 0 in 1 run.

## Cross-check [Src]
- **Method:** an independent scratch script with its own readers of results and trajectories and its own plain substring matching of context questions. It also has its own label-mention count and strategy rules, and imports no project module.
- **Result:** it agrees with the analysis on **28 of 28 rows**: 4 sources × 7 strategies, each with runs, tasks, fully correct % and mean score.

## Reading [Syn]
1. **Most runs keep the context out of sub-calls.** Strategy iv covers S1 84 of 160 runs, S2 117 and S3 124. Per question is the main delegated strategy (S1 51, S2 33, S3 33 runs). Chunk, whole-context and combined runs are few: S1 has 13, 6 and 6.
2. **Per-question delegation does not make the answer robust.**
   - With 72–78% label accuracy, the errors-only answer differs from gold in 32 of 50 (S1), 9 of 28 (S2) and 19 of 31 (S3) runs.
   - When it differs, the run is rarely fully correct (S1 3 of 32, against 12 of 18 when it does not).
3. **Per-chunk per-line labels are not more accurate.**
   - S1: only 36 of 158 replies align with the item lines, and 65.5% of their 632 items are right.
   - S2: 75.6% of 45 items. S3: none of 188 replies align.
4. **Count replies are rare and mostly unparsable** by the fixed rule (S1 19 pairs from 22 chunk replies, S2 and S3 none). The few whole-context pairs give numbers above a window's number of data lines, so they are not counts of the window (a mis-pairing).
5. **Within task, S1 shows no difference between reading by code and per-question delegation** (−0.6 points, 5 / 6 / 15 over 26 tasks). Per question does better within task in S2 (−19.2 points, 3 / 9 / 8 over 20 tasks) and, less clearly, in S3 (−8.7, 1 / 4 / 18). All contrasts are small, unadjusted and confounded by the root's choice.
6. **Exact single-label counts (NUMERIC_ONE_CLASS, 12 of 40 S1 tasks) are 0% fully correct under every strategy in S1 and S4.**

## Implications for a root-level intervention [Syn]
1. None of the strategies the roots chose on their own made the answer depend less on single labels. Per-question and per-chunk labels at 65–78% accuracy still change the errors-only answer in most rule-resolved runs (S1 32 of 50).
2. The roots almost never chose a decomposition that returns counts (S1: no ii_counts run; count replies only inside 6 combined runs), so an intervention that changes the split must be set by the prompt or the scaffold, not left to the root.
3. Count replies need a fixed, machine-readable format to be measured at all: fewer than half of the count replies here gave a usable (label, count) pair.
4. [Hyp] Because the errors that change an answer are errors summed over many lines, an intervention aimed at the aggregation step may reduce dependence on single labels more than one that only changes the chunk size, for example redundant per-chunk counts that the root reconciles or a check of the counts that decide the answer.
5. Within-task differences between the roots' own strategies are small and differ across sources, so the effect of any imposed strategy needs its own controlled, pre-registered comparison.

## Limits
- **Design:** post hoc. The strategy is chosen by the root, so it is confounded with task difficulty.
- **Data:**
  - S1, S4 and S3 have 2 context windows; S2 has 8. Each source has one model.
  - S4 repeats S1 (152 of 160 runs identical), so S1 and S4 are not independent.
  - Groups are small (S1: ii 13, iii 6, combined 6 runs).
  - **S1 has no run of the kind "per chunk, returning counts" (ii_counts):** its count replies occur only in combined runs. S2 and S3 have one such run each.
- **Measurement:**
  - Alignment covers only part of the "lines" replies (S1 36 of 180, S2 3 of 22, S3 0 of 191).
  - Count pairs are few. The whole-context pairs give implausible numbers, so whole-context count errors cannot be interpreted.
  - The errors-only answer is an upper bound that assumes exact aggregation.
  - The 20-character question rule misses some short-question prompts (sensitivity above; no run's strategy depends on it).
- **Statistics:** within-task contrasts are unadjusted; no p-values.
- **Run deviation:** the first run stopped at a self-check (enforced-limit text counted over every sub-call kind of S3). The count was fixed with the project lead's approval and the analysis re-run once ("Run").

## Verbatim output [Src]
`outputs/decomposition_analysis.txt` (45,925 bytes; identical to `.stdout`) holds the full tables. Selected lines, verbatim:
```
POST HOC / DESCRIPTIVE: no test, no p-value, no confirmatory claim; strategies are chosen by the root.
S1 runs by sub-call kind {"no_context_question": 61, "per_chunk": 19, "per_question": 51, "whole_context": 12} and completed sub-calls by kind {"no_context_question": 1661, "per_chunk": 202, "per_question": 10476, "whole_context": 21}: reproduced (outputs/strategy_analysis.txt, 16K d1)
S1 single-question sub-calls with gold 10476, parsable 9992, accuracy 72.0%; errors-only: runs 50, answer differs 32: reproduced (outputs/subcall_repeat_analysis.txt)
S1 sensitivity (short questions): no_context_question sub-calls 1661, of which holding item lines of questions under 20 characters only 30; iv_b runs with such a sub-call 0 of 11
S1 within task: tasks 40, tasks whose seeds use >= 2 coarse strategies 34
  iv - i: {"tasks": 26, "fully_correct_diff_points": -0.6, "mean_score_diff_points": -3.5, "tasks_higher": 5, "tasks_lower": 6, "tasks_equal": 15}
identical runs 152 (same strategy and score: 152); differing runs 8: same coarse strategy 8; strategy moves {"i -> i": 8}; fully correct (1 = yes) {"S1 0, S4 0": 6, "S1 0, S4 1": 1, "S1 1, S4 0": 1}
```

## Data rules
The analysis read rows, trajectories and shards locally. The committed output holds aggregates, task-type names and counts only; the script's scan found 0 label names and 0 question texts. No dataset text, gold answer, label, response or prompt is committed.
