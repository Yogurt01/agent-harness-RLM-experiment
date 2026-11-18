# Repeated questions and error relevance in depth-1 sub-calls (post hoc, 2026-11-18)

**Post-hoc and exploratory; descriptive only; no test and no confirmatory claim.** The analysis uses outputs that already existed (0 GPU-h). Its plan, script and test were committed and pushed before it ran (commit `822da80`; `experiments/rlm-repro/LOG.md`, "Sub-call repeat and error-relevance analysis planned"). It ran once, with exit 0 and an empty stderr. It prepares two of the mentor's questions of 2026-11-18 ([docs/decision-log.md](../docs/decision-log.md)); those suggestions are recorded but **not adopted as a plan**. [Src] `experiments/rlm-repro/outputs/subcall_repeat_analysis.txt`

**Reliability statements (from CLAUDE.md):**
- The depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also had a 300 s timeout). They are not used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell for GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis, and novelty is not claimed. Citation search (2026-10-26): no pre-emption was found in the sources searched. There is one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries that were unresolved at the time. Both were read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src], [Syn], [Hyp], [OQ], [Unv]. This note and the output contain no dataset text, label names, questions, answers, prompts or model replies. Labels appear as indices g0, g1, … into each dataset's sorted label set. Tasks appear as anonymous indices t01–t40, taken from each source's sorted task ids.

## Data and definitions [Src]
| Source | Runs | Model, data | Single-question sub-calls used | Questions | Samples |
|---|---|---|---|---|---|
| S1 | Step A d1 (version 7), 160 runs | Qwen3-4B-Instruct-2507, trec_coarse 16K, 2 windows | 10,476 | 747 | 9,625 |
| S2 | window replication d1 (version 15), 160 runs | Qwen3-4B-Instruct-2507; app_reviews, formality, negation, yahoo 16K; 8 windows | 5,789 | 1,346 | 5,491 |
| S3 | (c') d1 (versions 22–24), 160 runs | Qwen3-8B, trec_coarse 16K, same 40 tasks as S1 | 11,522 (13,089 minus 1,567 enforced-limit texts) | 747 | 7,517 |

- **Single-question sub-call:** a sub-call whose prompt contains exactly one context question that has a gold label. The matching rule is `OracleTable` / `tools/strategy_analysis.py`.
- **Parsed label:** the output of `strategy_analysis.parse_label`, as recorded.
- **Sample:** one distinct (prompt, run seed) pair per question. Sub-calls are sampled with the run's seed (temperature 0.7, top_p 0.8, top_k 20). Repeats of the same (prompt, seed) therefore collapse to the first one: 851 calls in S1, 298 in S2 and 4,005 in S3.
- **Self-checks:** all reproduced the recorded values. S1: 9,992 parsable, 72.0%. S2: 5,756 parsable, 4,361 correct. S3: 7,903 parsable of 13,089 (60.4%), 78.2%; without the enforced-limit replies, 7,903 of 11,522 (68.6%).

## Q-a: does the sub-model repeat its errors? [Src]
### Same-prompt subset (closest to controlled resampling)
In this subset, one identical prompt per question was sent under different run seeds. The questions are still those that the roots chose to send.

| Source | Questions (one prompt under ≥ 2 seeds) | With ≥ 2 parsable samples | Mean pairwise agreement | Questions with an error | A wrong label repeats | All wrong samples carry one label | More than half wrong |
|---|---|---|---|---|---|---|---|
| S1 | 175 | 173 | 95.4% | 41 | 80.5% | 97.6% | 82.9% |
| S3 | 373 | 161 | 95.9% | 55 | 89.1% | 96.4% | 90.9% |
| S2 | 0 | — | — | — | — | — | — |

For S3, 73 questions had one prompt under ≥ 3 seeds. Only 12 of them have ≥ 2 parsable samples, and only 5 have ≥ 3. On those 5 questions, single-answer accuracy is 40.0% and the plurality vote is correct on 2 (40.0%; no ties; the vote of 3 is also 40.0%). These are too few questions to read anything from. S1 has no question with one prompt under ≥ 3 seeds.

### Approximation with prompt variation (all samples)
*Approximation with prompt variation: the samples of a question come from different runs, tasks, seeds and prompt wordings, from roots that chose to delegate; not a controlled repeated-sampling experiment.*

| Source | Questions with ≥ 3 parsable samples | Single answer | Plurality (ties wrong) | Plurality (ties: first sample) | Vote of 3 | Ties | Majority wrong, among questions with an error |
|---|---|---|---|---|---|---|---|
| S1 | 747 | 71.3% | 74.0% | 75.0% | 73.5% | 16 | 34.1% of 545 |
| S2 | 691 | 79.9% | 79.9% | 82.2% | 81.4% | 32 | 43.2% of 301 |
| S3 | 744 | 77.2% | 78.2% | 79.8% | 79.2% | 31 | 38.7% of 372 |

*Approximation with prompt variation (as above).* By gold label, the plurality is below the single answer for trec_coarse g3 in both models (S1 47.8% → 41.7%; S3 49.8% → 40.0%), for g4 (S1 52.2% → 51.5%; S3 75.7% → 73.1%) and for g0 in S3 (94.0% → 93.6%). In S2 the same holds for yahoo g3, g4 and g6 and for both formality labels. For the other labels, the plurality is above the single answer (for example trec_coarse g5: S1 91.3% → 98.4%).

### Confusion (indices only)
Calls, per-label accuracy among parsable replies:

| Source | Per-label accuracy among parsable (%) | Largest off-diagonal cell |
|---|---|---|
| S1 trec_coarse | 82.5, 91.8, 65.6, 51.6, 52.9, 91.5 | g3 → g2: 712 of 1,609 parsable g3 replies |
| S3 trec_coarse | 93.8, 89.5, 73.7, 50.0, 79.6, 91.1 | g3 → g2: 594 of 1,305 parsable g3 replies |
| S2 yahoo | 63.6–89.3 (10 labels) | g3 → g8: 145 of 350 parsable g3 replies |
| S2 negation | 89.1, 54.1 | g1 → g0: 84 of 183 parsable g1 replies |

S1's per-label range (51.6–91.8%) equals the range recorded in [noisy-oracle.md](noisy-oracle.md) (Limits). In S3, many replies are unparsable at every gold label (for example g2: 922 of 2,657 calls). Full matrices for calls and samples are in the output below.

## Q-b: do all errors matter equally? [Src]
- **Scope rule.** The rule was fixed and checked by hand on masked questions before any gold label was read. Of S1 = S3's tasks, 36 were resolved by the rule and 4 are label-independent. Of S2's tasks, 32 were resolved, 4 are label-independent and 4 were excluded.
- **Gold reproduction.** The rule's answer, computed from the labelled context, equals the shard's answer for 36 of 36 tasks (S1, S3) and 30 of 32 (S2). S2 t16 and t38 (both argmin) do not reproduce and are left out of Q-b.
- **Relevant error.** A wrong parsed label on an in-scope line, where the gold or the parsed label is one of the labels the question names.
- **k_min.** The fewest single-line changes that can change the gold answer.
- **Errors-only answer.** The answer computed from gold labels, except for the run's wrong parsed labels.

| Source, kind | Tasks | Runs with single-question sub-calls | Errors (line level) | Relevant | Runs whose errors-only answer differs from gold | k_min per task: median (max) |
|---|---|---|---|---|---|---|
| S1 compare_two | 21 | 29 | 1,089 | 75.6% | 12 | 6 (31) |
| S1 count_one | 12 | 16 | 1,196 | 45.9% | 15 | 1 (1) |
| S1 argmin | 2 | 3 | 219 | 100.0% | 3 | 8.5 (14) |
| S1 argmax | 1 | 2 | 7 | 100.0% | 2 | 1 (1) |
| S3 compare_two | 21 | 13 | 269 | 78.1% | 3 | 6 (31) |
| S3 count_one | 12 | 17 | 1,069 | 39.7% | 16 | 1 (1) |
| S3 argmin | 2 | 1 | 1 | 100.0% | 0 | 8.5 (14) |
| S2 compare_two | 11 | 14 | 854 | 49.4% | 3 | 6 (20) |
| S2 count_one | 9 | 7 | 49 | 100.0% | 4 | 1 (1) |
| S2 argmax | 3 | 3 | 2 | 100.0% | 1 | 3 (6) |
| S2 argmin | 3 | 2 | 5 | 100.0% | 0 | 3 (116) |
| S2 two_user | 3 | 1 | 7 | 100.0% | 0 | 4 (5) |
| S2 most_user_label | 1 | 1 | 96 | 100.0% | 1 | 2 (2) |

No error fell out of scope. In the user-, month- and range-scoped tasks, the roots sent single-question sub-calls only for in-scope questions (metadata count after the run: S1 335, S2 132, S3 111 such calls, 0 out of scope), so every irrelevant error was an error between labels the question does not name. For full-label-set and two-label tasks, every in-scope error is relevant by definition (100.0%).

## 5.5 Implied aggregate [Src]
*Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.*

Runs covering ≥ 90% of the task's in-scope questions; the answer is computed from the covered in-scope lines only (no imputation).

| Source | count_one | compare_two | argmax / argmin | two_user / most_user_label | All kinds |
|---|---|---|---|---|---|
| S1 | 0 of 14 | 12 of 25 | 1 of 4 | — | 13 of 43 |
| S2 | 2 of 6 | 11 of 14 | 4 of 5 (1 tie) | 1 of 2 (1 tie) | 18 of 27 |
| S3 | 0 of 12 | 4 of 10 | 0 of 1 (1 tie) | — | 4 of 23 |
| All | | | | | 35 of 93 |

## Reading [Syn] / [Hyp]
- [Syn] **At a fixed prompt, re-asking rarely changes the answer.** When the same prompt was re-sent under another seed, the parsed label agreed in about 95–96% of pairs (S1, S3). Where a question had an error, the same wrong label recurred in most cases, and more than half of the samples were wrong in 82.9% (S1) and 90.9% (S3) of those questions. Under this sampling setting, repeated sampling of the same prompt would rarely correct an error. This is the closest evidence available here, on 161–173 questions per model; it is not a controlled experiment.
- [Syn] **With prompt variation, a plurality vote changes per-question accuracy by about 0–4 points**, depending on the tie rule. For some labels the vote is worse than a single answer. The confusion is concentrated in a few label pairs that both models share (g3 → g2 in trec_coarse). This pattern is consistent with errors that are largely systematic per question and label, not random. [Hyp] This matches the mentor's caution that repeated calls do not help when the sub-model repeats the same error; uncertainty-based or targeted verification would have to change the prompt or the model, not only re-sample.
- [Syn] **Not all errors matter equally, but which ones matter depends on the task type.** For comparisons on trec_coarse, about a quarter of the errors involve neither compared label (relevant 75.6% in S1, 78.1% in S3; 49.4% on S2, where yahoo has 10 labels). The answer's margin then absorbs most of them: the errors-only answer changes in 12 of 29 (S1) and 3 of 13 (S3) runs. For counts, fewer than half of the errors are relevant on trec_coarse (45.9%, 39.7%), but k_min is 1. Almost every run with a relevant error therefore has a wrong errors-only count (15 of 16, 16 of 17), and the implied count equals gold in 0 of 26 trec_coarse runs. [Hyp] Targeting extra compute at in-scope questions whose gold or likely label is one of the task's labels would cover the errors that matter; for count questions it would need near-perfect accuracy on those questions. This is untested.

## Limits
- **Q-a is not controlled.** The same-prompt subset is small (S1: pairs only; S3: 5 questions with ≥ 3 parsable samples) and self-selected. The rest of Q-a mixes prompt variation, tasks, runs and seeds. Sampling is seeded per run (temperature 0.7), so these results say nothing about other temperatures or about independent draws.
- **Parsing.** Unparsable replies are dropped from accuracy and votes; S3 has many unparsable replies (68.6% parsable without the enforced-limit texts). A different parser could change the votes.
- **Q-b is line-level and counterfactual.** The errors-only answer and the implied aggregate assume exact aggregation by code. The roots' real code may count differently, use other strategies, or never read the replies. Neither measure is a run score.
- **Scope rule.** The rule was checked by hand on masked questions. For 2 S2 tasks (argmin) the rule did not reproduce the shard's answer, and those tasks were left out. The month rule assumes "a month of any year" (the month-scoped tasks reproduced). Before/after-date comparisons and counts over periods are excluded.
- **Scope of the data.** Single-question sub-calls only; two context windows per trec_coarse source; 16K only; the sub-model is the root model; one parse rule; no multiplicity correction; many descriptive numbers.
- **What this does not answer.** End-to-end gains from voting, accuracy per unit of compute, causation of a run's wrong answer, or whether a stronger sub-model or fine-tuning would remove the systematic errors.

## Clarified 2026-11-18 [Src]
Clarifications requested by the project lead; no number below is new (all are in the verbatim output). Line numbers refer to `experiments/rlm-repro/tools/subcall_repeat_analysis.py` at commit `822da80` (sha256 prefix `b645c726`).

- **Per-label plurality.** The per-label comparison in "Approximation with prompt variation" uses the variant "ties counted wrong" (lines 576, 618–621). The variant "ties take the first sample" was not computed per label, so it is not known whether the plurality is below the single answer for those labels under that variant [OQ].
- **Run denominators.** Q-b counts every depth-1 run of a task with ≥ 1 single-question sub-call (lines 686–690; 109 runs). Section 5.5 counts only runs that asked ≥ 90% of the task's matchable in-scope questions (`COVER = 0.9`, line 92; condition at line 713; 93 runs). 16 runs are left out of 5.5.

| Source | Kind | Runs in Q-b | Runs in 5.5 | Left out of 5.5 |
|---|---|---|---|---|
| S1 | compare_two | 29 | 25 | 4 |
| S1 | count_one | 16 | 14 | 2 |
| S1 | argmin | 3 | 2 | 1 |
| S1 | argmax | 2 | 2 | 0 |
| S2 | compare_two | 14 | 14 | 0 |
| S2 | count_one | 7 | 6 | 1 |
| S2 | argmax | 3 | 3 | 0 |
| S2 | argmin | 2 | 2 | 0 |
| S2 | two_user | 1 | 1 | 0 |
| S2 | most_user_label | 1 | 1 | 0 |
| S3 | compare_two | 13 | 10 | 3 |
| S3 | count_one | 17 | 12 | 5 |
| S3 | argmin | 1 | 1 | 0 |
| All | | 109 | 93 | 16 |

- **Single answer** (lines 568, 570, 572): no particular sample is chosen. Per question, the share of parsable samples that are correct (the expected accuracy of one sample drawn at random), averaged over questions with ≥ 3 parsable samples, each question weighted equally.
- **Agreement** (lines 139–142, 555–559): pairwise within a question (share of pairs of parsable samples with the same label), averaged over questions with ≥ 2 parsable samples, each question weighted equally; "all agree" is per question.
- **Relevant error** (lines 293–294, 693–702): an in-scope line whose parsed label in the run differs from the gold label, with the gold or the parsed label among the labels the question names; counted per line and per depth-1 run.
- **Errors-only answer** (lines 703–704, 711): the rule's answer over the in-scope lines, taking the parsed label where it is wrong and the gold label on every other line (correct, unparsable or not asked); compared with the gold answer.
- **k_min** (lines 272–290): the fewest single-line label changes that can change the gold answer: count_one 1; compare_two ⌈|nA − nB| / 2⌉; argmax / argmin ⌈gap to the next candidate / 2⌉; two_user and most_user_label the gap between the two users; at least 1 in every case.
- **"Equals gold" in 5.5 is exact.** The run score gives numeric answers partial credit, 0.75^|y − ŷ| (`experiments/rlm-repro/kernel/run_rlm.py:746`), so count_one runs earn part of the score for near counts. "Implied answer equals gold" requires the exact count, which is stricter than the run score.

## Output (verbatim)
`experiments/rlm-repro/outputs/subcall_repeat_analysis_stdout.txt` (sha256 prefix `a42997c80c82408c`; the `--out` file `outputs/subcall_repeat_analysis.txt`, `ac968642a7cb8136`, holds the same text without the exit-code line; stderr empty). Command, from `experiments/rlm-repro/`, run 2026-11-18 16:31:42–16:31:47 +07: `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/subcall_repeat_analysis.py --shards "<scratch>/shards19/data/*.parquet" --out outputs/subcall_repeat_analysis.txt` (stdout and stderr saved, exit code appended).
```
Post-hoc and exploratory; descriptive only; no test and no confirmatory claim.

## Self-checks (recorded values reproduced; otherwise exit 2)
S1: single-question sub-calls with gold 10476, parsable 9992 (95.4%), accuracy among parsable 72.0% (recorded 72.0%)
   sub-model calls used 10476; samples 9625; collapsed repeats 851; collapsed groups with differing parsed labels 1; questions 747; run-question pairs with differing parsed labels in one run 66
S2: single-question sub-calls with gold 5789, parsable 5756 (99.4%), accuracy among parsable 75.8% (recorded 75.8%)
   sub-model calls used 5789; samples 5491; collapsed repeats 298; collapsed groups with differing parsed labels 0; questions 1346; run-question pairs with differing parsed labels in one run 32
S3: single-question sub-calls with gold 13089, parsable 7903 (60.4%), accuracy among parsable 78.2% (recorded 78.2%); enforced-limit replies 1567; parsable without them 7903 of 11522 (68.6%)
   sub-model calls used 11522; samples 7517; collapsed repeats 4005; collapsed groups with differing parsed labels 7; questions 747; run-question pairs with differing parsed labels in one run 85

## Q-a (1) Same-prompt subset (reported first)
Same-prompt subset: one identical prompt per question under different run seeds (closest to controlled resampling); the questions are still those the roots chose to send.
S1: questions with one prompt under >= 2 seeds 175, >= 3 seeds 0
   >= 2 seeds (measures 2-3): {"questions": 175, "m2_questions_ge2_parsable": 173, "m2_mean_pairwise_agreement_pct": 95.4, "m2_all_agree_pct": 95.4, "m3_questions_with_error": 41, "m3_wrong_label_repeated_pct": 80.5, "m3_all_wrong_same_label_pct": 97.6, "m3_majority_wrong_pct": 82.9}
S2: questions with one prompt under >= 2 seeds 0, >= 3 seeds 0
S3: questions with one prompt under >= 2 seeds 373, >= 3 seeds 73
   >= 2 seeds (measures 2-3): {"questions": 373, "m2_questions_ge2_parsable": 161, "m2_mean_pairwise_agreement_pct": 95.9, "m2_all_agree_pct": 95.7, "m3_questions_with_error": 55, "m3_wrong_label_repeated_pct": 89.1, "m3_all_wrong_same_label_pct": 96.4, "m3_majority_wrong_pct": 90.9}
   >= 3 seeds (measures 2-4): {"questions": 73, "m2_questions_ge2_parsable": 12, "m2_mean_pairwise_agreement_pct": 86.1, "m2_all_agree_pct": 83.3, "m3_questions_with_error": 8, "m3_wrong_label_repeated_pct": 87.5, "m3_all_wrong_same_label_pct": 75.0, "m3_majority_wrong_pct": 100.0, "m4_questions_ge3_parsable": 5, "m4_single_answer_accuracy_pct": 40.0, "m4_plurality_correct": 2, "m4_plurality_wrong": 3, "m4_plurality_tie": 0, "m4_plurality_accuracy_ties_wrong_pct": 40.0, "m4_plurality_accuracy_ties_first_sample_pct": 40.0, "m4_vote_of_3_accuracy_pct": 40.0, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}

## Q-a (2) Approximation with prompt variation (all samples)
Approximation with prompt variation: the samples of a question come from different runs, tasks, seeds and prompt wordings, from roots that chose to delegate; not a controlled repeated-sampling experiment.
S1 coverage: questions 747; samples per question {"n": 747, "median": 14, "p10": 10, "p90": 15, "max": 36}; distinct seeds {"3": 275, "4": 472}; distinct prompts per question {"n": 747, "median": 14, "p10": 10, "p90": 14, "max": 35}
S1 all samples: {"questions": 747, "m2_questions_ge2_parsable": 747, "m2_mean_pairwise_agreement_pct": 77.1, "m2_all_agree_pct": 30.0, "m3_questions_with_error": 545, "m3_wrong_label_repeated_pct": 60.6, "m3_all_wrong_same_label_pct": 75.8, "m3_majority_wrong_pct": 34.1, "m4_questions_ge3_parsable": 747, "m4_single_answer_accuracy_pct": 71.3, "m4_plurality_correct": 553, "m4_plurality_wrong": 178, "m4_plurality_tie": 16, "m4_plurality_accuracy_ties_wrong_pct": 74.0, "m4_plurality_accuracy_ties_first_sample_pct": 75.0, "m4_vote_of_3_accuracy_pct": 73.5, "m4_questions_single_lt_50_but_plurality_correct": 1, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S1 parsable samples 3-5: {"questions": 0, "m2_questions_ge2_parsable": 0, "m2_mean_pairwise_agreement_pct": null, "m2_all_agree_pct": null, "m3_questions_with_error": 0, "m3_wrong_label_repeated_pct": null, "m3_all_wrong_same_label_pct": null, "m3_majority_wrong_pct": null, "m4_questions_ge3_parsable": 0}
S1 parsable samples 6-10: {"questions": 254, "m2_questions_ge2_parsable": 254, "m2_mean_pairwise_agreement_pct": 77.6, "m2_all_agree_pct": 44.5, "m3_questions_with_error": 144, "m3_wrong_label_repeated_pct": 84.7, "m3_all_wrong_same_label_pct": 86.1, "m3_majority_wrong_pct": 46.5, "m4_questions_ge3_parsable": 254, "m4_single_answer_accuracy_pct": 71.3, "m4_plurality_correct": 181, "m4_plurality_wrong": 66, "m4_plurality_tie": 7, "m4_plurality_accuracy_ties_wrong_pct": 71.3, "m4_plurality_accuracy_ties_first_sample_pct": 71.7, "m4_vote_of_3_accuracy_pct": 71.9, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S1 parsable samples 11-max: {"questions": 493, "m2_questions_ge2_parsable": 493, "m2_mean_pairwise_agreement_pct": 76.9, "m2_all_agree_pct": 22.5, "m3_questions_with_error": 401, "m3_wrong_label_repeated_pct": 51.9, "m3_all_wrong_same_label_pct": 72.1, "m3_majority_wrong_pct": 29.7, "m4_questions_ge3_parsable": 493, "m4_single_answer_accuracy_pct": 71.3, "m4_plurality_correct": 372, "m4_plurality_wrong": 112, "m4_plurality_tie": 9, "m4_plurality_accuracy_ties_wrong_pct": 75.5, "m4_plurality_accuracy_ties_first_sample_pct": 76.7, "m4_vote_of_3_accuracy_pct": 74.5, "m4_questions_single_lt_50_but_plurality_correct": 1, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S1 trec_coarse gold g0: questions 78, agreement 85.4%, majority wrong 16.9% of 59 with an error, single 82.1% vs plurality (ties wrong) 85.9% on 78
S1 trec_coarse gold g1: questions 135, agreement 90.5%, majority wrong 15.4% of 39 with an error, single 91.9% vs plurality (ties wrong) 95.6% on 135
S1 trec_coarse gold g2: questions 155, agreement 73.4%, majority wrong 27.9% of 129 with an error, single 67.1% vs plurality (ties wrong) 74.8% on 155
S1 trec_coarse gold g3: questions 120, agreement 59.1%, majority wrong 58.4% of 113 with an error, single 47.8% vs plurality (ties wrong) 41.7% on 120
S1 trec_coarse gold g4: questions 136, agreement 72.5%, majority wrong 58.9% of 112 with an error, single 52.2% vs plurality (ties wrong) 51.5% on 136
S1 trec_coarse gold g5: questions 123, agreement 84.7%, majority wrong 2.2% of 93 with an error, single 91.3% vs plurality (ties wrong) 98.4% on 123
Approximation with prompt variation: the samples of a question come from different runs, tasks, seeds and prompt wordings, from roots that chose to delegate; not a controlled repeated-sampling experiment.
S2 coverage: questions 1346; samples per question {"n": 1346, "median": 4.0, "p10": 1, "p90": 9, "max": 9}; distinct seeds {"1": 654, "2": 279, "3": 205, "4": 208}; distinct prompts per question {"n": 1346, "median": 4.0, "p10": 1, "p90": 9, "max": 9}
S2 all samples: {"questions": 1346, "m2_questions_ge2_parsable": 943, "m2_mean_pairwise_agreement_pct": 88.4, "m2_all_agree_pct": 71.2, "m3_questions_with_error": 301, "m3_wrong_label_repeated_pct": 59.1, "m3_all_wrong_same_label_pct": 66.8, "m3_majority_wrong_pct": 43.2, "m4_questions_ge3_parsable": 691, "m4_single_answer_accuracy_pct": 79.9, "m4_plurality_correct": 552, "m4_plurality_wrong": 107, "m4_plurality_tie": 32, "m4_plurality_accuracy_ties_wrong_pct": 79.9, "m4_plurality_accuracy_ties_first_sample_pct": 82.2, "m4_vote_of_3_accuracy_pct": 81.4, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S2 parsable samples 3-5: {"questions": 283, "m2_questions_ge2_parsable": 283, "m2_mean_pairwise_agreement_pct": 93.7, "m2_all_agree_pct": 89.4, "m3_questions_with_error": 37, "m3_wrong_label_repeated_pct": 78.4, "m3_all_wrong_same_label_pct": 100.0, "m3_majority_wrong_pct": 35.1, "m4_questions_ge3_parsable": 283, "m4_single_answer_accuracy_pct": 92.4, "m4_plurality_correct": 254, "m4_plurality_wrong": 13, "m4_plurality_tie": 16, "m4_plurality_accuracy_ties_wrong_pct": 89.8, "m4_plurality_accuracy_ties_first_sample_pct": 92.9, "m4_vote_of_3_accuracy_pct": 92.7, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S2 parsable samples 6-10: {"questions": 408, "m2_questions_ge2_parsable": 408, "m2_mean_pairwise_agreement_pct": 78.5, "m2_all_agree_pct": 41.7, "m3_questions_with_error": 249, "m3_wrong_label_repeated_pct": 55.4, "m3_all_wrong_same_label_pct": 59.8, "m3_majority_wrong_pct": 42.6, "m4_questions_ge3_parsable": 408, "m4_single_answer_accuracy_pct": 71.1, "m4_plurality_correct": 298, "m4_plurality_wrong": 94, "m4_plurality_tie": 16, "m4_plurality_accuracy_ties_wrong_pct": 73.0, "m4_plurality_accuracy_ties_first_sample_pct": 74.8, "m4_vote_of_3_accuracy_pct": 73.6, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S2 parsable samples 11-max: {"questions": 0, "m2_questions_ge2_parsable": 0, "m2_mean_pairwise_agreement_pct": null, "m2_all_agree_pct": null, "m3_questions_with_error": 0, "m3_wrong_label_repeated_pct": null, "m3_all_wrong_same_label_pct": null, "m3_majority_wrong_pct": null, "m4_questions_ge3_parsable": 0}
S2 app_reviews gold g0: questions 74, agreement 98.0%, majority wrong 0.0% of 1 with an error, single 66.7% vs plurality (ties wrong) 100.0% on 1
S2 app_reviews gold g1: questions 235, agreement 98.0%, majority wrong 50.0% of 8 with an error, single 100.0% vs plurality (ties wrong) 100.0% on 4
S2 formality gold g0: questions 159, agreement 93.3%, majority wrong 22.2% of 18 with an error, single 94.4% vs plurality (ties wrong) 92.2% on 154
S2 formality gold g1: questions 139, agreement 94.8%, majority wrong 44.4% of 18 with an error, single 90.6% vs plurality (ties wrong) 87.8% on 131
S2 negation gold g0: questions 170, agreement 100.0%, majority wrong None% of 0 with an error, single None% vs plurality (ties wrong) None% on 0
S2 negation gold g1: questions 168, agreement 100.0%, majority wrong 100.0% of 7 with an error, single None% vs plurality (ties wrong) None% on 0
S2 yahoo gold g0: questions 33, agreement 71.2%, majority wrong 45.8% of 24 with an error, single 66.1% vs plurality (ties wrong) 66.7% on 33
S2 yahoo gold g1: questions 52, agreement 82.0%, majority wrong 14.7% of 34 with an error, single 81.4% vs plurality (ties wrong) 86.5% on 52
S2 yahoo gold g2: questions 54, agreement 73.9%, majority wrong 50.0% of 38 with an error, single 61.8% vs plurality (ties wrong) 64.8% on 54
S2 yahoo gold g3: questions 38, agreement 70.1%, majority wrong 83.9% of 31 with an error, single 34.9% vs plurality (ties wrong) 31.6% on 38
S2 yahoo gold g4: questions 27, agreement 68.1%, majority wrong 73.9% of 23 with an error, single 43.0% vs plurality (ties wrong) 37.0% on 27
S2 yahoo gold g5: questions 44, agreement 87.5%, majority wrong 50.0% of 14 with an error, single 83.4% vs plurality (ties wrong) 84.1% on 44
S2 yahoo gold g6: questions 25, agreement 61.0%, majority wrong 50.0% of 24 with an error, single 49.7% vs plurality (ties wrong) 48.0% on 25
S2 yahoo gold g7: questions 47, agreement 82.2%, majority wrong 16.0% of 25 with an error, single 84.9% vs plurality (ties wrong) 89.4% on 47
S2 yahoo gold g8: questions 27, agreement 79.5%, majority wrong 4.2% of 24 with an error, single 86.4% vs plurality (ties wrong) 96.3% on 27
S2 yahoo gold g9: questions 54, agreement 89.3%, majority wrong 41.7% of 12 with an error, single 89.3% vs plurality (ties wrong) 90.7% on 54
S2 app_reviews: {"questions": 309, "m2_questions_ge2_parsable": 236, "m2_mean_pairwise_agreement_pct": 98.0, "m2_all_agree_pct": 97.9, "m3_questions_with_error": 9, "m3_wrong_label_repeated_pct": 44.4, "m3_all_wrong_same_label_pct": 100.0, "m3_majority_wrong_pct": 44.4, "m4_questions_ge3_parsable": 5, "m4_single_answer_accuracy_pct": 93.3, "m4_plurality_correct": 5, "m4_plurality_wrong": 0, "m4_plurality_tie": 0, "m4_plurality_accuracy_ties_wrong_pct": 100.0, "m4_plurality_accuracy_ties_first_sample_pct": 100.0, "m4_vote_of_3_accuracy_pct": 100.0, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S2 formality: {"questions": 298, "m2_questions_ge2_parsable": 286, "m2_mean_pairwise_agreement_pct": 94.0, "m2_all_agree_pct": 89.9, "m3_questions_with_error": 36, "m3_wrong_label_repeated_pct": 80.6, "m3_all_wrong_same_label_pct": 100.0, "m3_majority_wrong_pct": 33.3, "m4_questions_ge3_parsable": 285, "m4_single_answer_accuracy_pct": 92.7, "m4_plurality_correct": 257, "m4_plurality_wrong": 12, "m4_plurality_tie": 16, "m4_plurality_accuracy_ties_wrong_pct": 90.2, "m4_plurality_accuracy_ties_first_sample_pct": 93.3, "m4_vote_of_3_accuracy_pct": 92.9, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S2 negation: {"questions": 338, "m2_questions_ge2_parsable": 20, "m2_mean_pairwise_agreement_pct": 100.0, "m2_all_agree_pct": 100.0, "m3_questions_with_error": 7, "m3_wrong_label_repeated_pct": 100.0, "m3_all_wrong_same_label_pct": 100.0, "m3_majority_wrong_pct": 100.0, "m4_questions_ge3_parsable": 0}
S2 yahoo: {"questions": 401, "m2_questions_ge2_parsable": 401, "m2_mean_pairwise_agreement_pct": 78.1, "m2_all_agree_pct": 40.6, "m3_questions_with_error": 249, "m3_wrong_label_repeated_pct": 55.4, "m3_all_wrong_same_label_pct": 59.8, "m3_majority_wrong_pct": 43.0, "m4_questions_ge3_parsable": 401, "m4_single_answer_accuracy_pct": 70.6, "m4_plurality_correct": 290, "m4_plurality_wrong": 95, "m4_plurality_tie": 16, "m4_plurality_accuracy_ties_wrong_pct": 72.3, "m4_plurality_accuracy_ties_first_sample_pct": 74.1, "m4_vote_of_3_accuracy_pct": 73.0, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
Approximation with prompt variation: the samples of a question come from different runs, tasks, seeds and prompt wordings, from roots that chose to delegate; not a controlled repeated-sampling experiment.
S3 coverage: questions 747; samples per question {"n": 747, "median": 14, "p10": 3, "p90": 16, "max": 18}; distinct seeds {"2": 107, "3": 480, "4": 160}; distinct prompts per question {"n": 747, "median": 12, "p10": 3, "p90": 14, "max": 16}
S3 all samples: {"questions": 747, "m2_questions_ge2_parsable": 747, "m2_mean_pairwise_agreement_pct": 78.2, "m2_all_agree_pct": 53.8, "m3_questions_with_error": 372, "m3_wrong_label_repeated_pct": 73.7, "m3_all_wrong_same_label_pct": 84.4, "m3_majority_wrong_pct": 38.7, "m4_questions_ge3_parsable": 744, "m4_single_answer_accuracy_pct": 77.2, "m4_plurality_correct": 582, "m4_plurality_wrong": 131, "m4_plurality_tie": 31, "m4_plurality_accuracy_ties_wrong_pct": 78.2, "m4_plurality_accuracy_ties_first_sample_pct": 79.8, "m4_vote_of_3_accuracy_pct": 79.2, "m4_questions_single_lt_50_but_plurality_correct": 2, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S3 parsable samples 3-5: {"questions": 213, "m2_questions_ge2_parsable": 213, "m2_mean_pairwise_agreement_pct": 79.6, "m2_all_agree_pct": 65.3, "m3_questions_with_error": 87, "m3_wrong_label_repeated_pct": 59.8, "m3_all_wrong_same_label_pct": 94.3, "m3_majority_wrong_pct": 49.4, "m4_questions_ge3_parsable": 213, "m4_single_answer_accuracy_pct": 77.7, "m4_plurality_correct": 167, "m4_plurality_wrong": 42, "m4_plurality_tie": 4, "m4_plurality_accuracy_ties_wrong_pct": 78.4, "m4_plurality_accuracy_ties_first_sample_pct": 79.3, "m4_vote_of_3_accuracy_pct": 79.8, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S3 parsable samples 6-10: {"questions": 348, "m2_questions_ge2_parsable": 348, "m2_mean_pairwise_agreement_pct": 77.9, "m2_all_agree_pct": 53.4, "m3_questions_with_error": 174, "m3_wrong_label_repeated_pct": 81.6, "m3_all_wrong_same_label_pct": 83.3, "m3_majority_wrong_pct": 41.4, "m4_questions_ge3_parsable": 348, "m4_single_answer_accuracy_pct": 75.8, "m4_plurality_correct": 264, "m4_plurality_wrong": 63, "m4_plurality_tie": 21, "m4_plurality_accuracy_ties_wrong_pct": 75.9, "m4_plurality_accuracy_ties_first_sample_pct": 78.7, "m4_vote_of_3_accuracy_pct": 77.2, "m4_questions_single_lt_50_but_plurality_correct": 2, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S3 parsable samples 11-max: {"questions": 183, "m2_questions_ge2_parsable": 183, "m2_mean_pairwise_agreement_pct": 77.5, "m2_all_agree_pct": 41.0, "m3_questions_with_error": 109, "m3_wrong_label_repeated_pct": 72.5, "m3_all_wrong_same_label_pct": 78.0, "m3_majority_wrong_pct": 25.7, "m4_questions_ge3_parsable": 183, "m4_single_answer_accuracy_pct": 79.4, "m4_plurality_correct": 151, "m4_plurality_wrong": 26, "m4_plurality_tie": 6, "m4_plurality_accuracy_ties_wrong_pct": 82.5, "m4_plurality_accuracy_ties_first_sample_pct": 82.5, "m4_vote_of_3_accuracy_pct": 82.7, "m4_questions_single_lt_50_but_plurality_correct": 0, "m4_questions_single_gt_50_but_plurality_wrong": 0}
S3 trec_coarse gold g0: questions 78, agreement 93.9%, majority wrong 41.7% of 12 with an error, single 94.0% vs plurality (ties wrong) 93.6% on 78
S3 trec_coarse gold g1: questions 135, agreement 87.9%, majority wrong 11.9% of 42 with an error, single 91.2% vs plurality (ties wrong) 94.8% on 134
S3 trec_coarse gold g2: questions 155, agreement 74.7%, majority wrong 36.0% of 100 with an error, single 69.7% vs plurality (ties wrong) 76.1% on 155
S3 trec_coarse gold g3: questions 120, agreement 57.9%, majority wrong 60.0% of 105 with an error, single 49.8% vs plurality (ties wrong) 40.0% on 120
S3 trec_coarse gold g4: questions 136, agreement 76.3%, majority wrong 41.7% of 72 with an error, single 75.7% vs plurality (ties wrong) 73.1% on 134
S3 trec_coarse gold g5: questions 123, agreement 84.2%, majority wrong 12.2% of 41 with an error, single 89.4% vs plurality (ties wrong) 95.9% on 123
Approximation with prompt variation: the samples of a question come from different runs, tasks, seeds and prompt wordings, from roots that chose to delegate; not a controlled repeated-sampling experiment.
same questions in S1 and S3 (>= 3 parsable in both: 744), S1: {"questions": 744, "m2_questions_ge2_parsable": 744, "m2_mean_pairwise_agreement_pct": 77.2, "m2_all_agree_pct": 30.1, "m3_questions_with_error": 542, "m3_wrong_label_repeated_pct": 60.3, "m3_all_wrong_same_label_pct": 75.8, "m3_majority_wrong_pct": 33.8, "m4_questions_ge3_parsable": 744, "m4_single_answer_accuracy_pct": 71.5, "m4_plurality_correct": 553, "m4_plurality_wrong": 175, "m4_plurality_tie": 16, "m4_plurality_accuracy_ties_wrong_pct": 74.3, "m4_plurality_accuracy_ties_first_sample_pct": 75.3, "m4_vote_of_3_accuracy_pct": 73.7, "m4_questions_single_lt_50_but_plurality_correct": 1, "m4_questions_single_gt_50_but_plurality_wrong": 0}
same questions in S1 and S3 (>= 3 parsable in both: 744), S3: {"questions": 744, "m2_questions_ge2_parsable": 744, "m2_mean_pairwise_agreement_pct": 78.3, "m2_all_agree_pct": 53.8, "m3_questions_with_error": 370, "m3_wrong_label_repeated_pct": 73.8, "m3_all_wrong_same_label_pct": 84.3, "m3_majority_wrong_pct": 38.6, "m4_questions_ge3_parsable": 744, "m4_single_answer_accuracy_pct": 77.2, "m4_plurality_correct": 582, "m4_plurality_wrong": 131, "m4_plurality_tie": 31, "m4_plurality_accuracy_ties_wrong_pct": 78.2, "m4_plurality_accuracy_ties_first_sample_pct": 79.8, "m4_vote_of_3_accuracy_pct": 79.2, "m4_questions_single_lt_50_but_plurality_correct": 2, "m4_questions_single_gt_50_but_plurality_wrong": 0}

## Q-b Error relevance (line level, per depth-1 run of the task)
-- S1 rules: {"argmax": 1, "argmin": 2, "compare_two": 21, "count_one": 12, "label_independent": 4}; gold reproduced 36 of 36 rule-resolved tasks
-- S2 rules: {"argmax": 3, "argmin": 5, "compare_two": 11, "count_one": 9, "excluded": 4, "label_independent": 4, "most_user_label": 1, "two_user": 3}; gold reproduced 30 of 32 rule-resolved tasks
-- S3 rules: {"argmax": 1, "argmin": 2, "compare_two": 21, "count_one": 12, "label_independent": 4}; gold reproduced 36 of 36 rule-resolved tasks
tasks excluded from Q-b because the rule does not reproduce the shard's answer: ['S2 t16', 'S2 t38']
Relevant: wrong parsed label on an in-scope line with the gold or parsed label among the candidates. k_min: fewest single-line changes that can change the gold answer. Errors-only answer: gold labels except the run's wrong parsed labels.
S1 argmax: tasks 1; runs with single-question sub-calls 2; errors 7: relevant 7 (100.0%), irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 2; runs with relevant errors >= k_min 2; runs whose errors-only answer differs from gold 2; k_min per task {"n": 1, "median": 1, "p10": 1, "p90": 1, "max": 1}
S1 argmin: tasks 2; runs with single-question sub-calls 3; errors 219: relevant 219 (100.0%), irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 3; runs with relevant errors >= k_min 3; runs whose errors-only answer differs from gold 3; k_min per task {"n": 2, "median": 8.5, "p10": 3, "p90": 3, "max": 14}
S1 compare_two: tasks 21; runs with single-question sub-calls 29; errors 1089: relevant 823 (75.6%), irrelevant out of scope 0, irrelevant label 266; runs with >= 1 relevant error 25; runs with relevant errors >= k_min 24; runs whose errors-only answer differs from gold 12; k_min per task {"n": 21, "median": 6, "p10": 1, "p90": 17, "max": 31}
S1 count_one: tasks 12; runs with single-question sub-calls 16; errors 1196: relevant 549 (45.9%), irrelevant out of scope 0, irrelevant label 647; runs with >= 1 relevant error 15; runs with relevant errors >= k_min 15; runs whose errors-only answer differs from gold 15; k_min per task {"n": 12, "median": 1.0, "p10": 1, "p90": 1, "max": 1}
S2 argmax: tasks 3; runs with single-question sub-calls 3; errors 2: relevant 2 (100.0%), irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 2; runs with relevant errors >= k_min 1; runs whose errors-only answer differs from gold 1; k_min per task {"n": 3, "median": 3, "p10": 1, "p90": 3, "max": 6}
S2 argmin: tasks 3; runs with single-question sub-calls 2; errors 5: relevant 5 (100.0%), irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 1; runs with relevant errors >= k_min 0; runs whose errors-only answer differs from gold 0; k_min per task {"n": 3, "median": 3, "p10": 3, "p90": 3, "max": 116}
S2 compare_two: tasks 11; runs with single-question sub-calls 14; errors 854: relevant 422 (49.4%), irrelevant out of scope 0, irrelevant label 432; runs with >= 1 relevant error 14; runs with relevant errors >= k_min 9; runs whose errors-only answer differs from gold 3; k_min per task {"n": 11, "median": 6, "p10": 2, "p90": 20, "max": 20}
S2 count_one: tasks 9; runs with single-question sub-calls 7; errors 49: relevant 49 (100.0%), irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 4; runs with relevant errors >= k_min 4; runs whose errors-only answer differs from gold 4; k_min per task {"n": 9, "median": 1, "p10": 1, "p90": 1, "max": 1}
S2 most_user_label: tasks 1; runs with single-question sub-calls 1; errors 96: relevant 96 (100.0%), irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 1; runs with relevant errors >= k_min 1; runs whose errors-only answer differs from gold 1; k_min per task {"n": 1, "median": 2, "p10": 2, "p90": 2, "max": 2}
S2 two_user: tasks 3; runs with single-question sub-calls 1; errors 7: relevant 7 (100.0%), irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 1; runs with relevant errors >= k_min 1; runs whose errors-only answer differs from gold 0; k_min per task {"n": 3, "median": 4, "p10": 3, "p90": 4, "max": 5}
S3 argmin: tasks 2; runs with single-question sub-calls 1; errors 1: relevant 1 (100.0%), irrelevant out of scope 0, irrelevant label 0; runs with >= 1 relevant error 1; runs with relevant errors >= k_min 0; runs whose errors-only answer differs from gold 0; k_min per task {"n": 2, "median": 8.5, "p10": 3, "p90": 3, "max": 14}
S3 compare_two: tasks 21; runs with single-question sub-calls 13; errors 269: relevant 210 (78.1%), irrelevant out of scope 0, irrelevant label 59; runs with >= 1 relevant error 9; runs with relevant errors >= k_min 8; runs whose errors-only answer differs from gold 3; k_min per task {"n": 21, "median": 6, "p10": 1, "p90": 17, "max": 31}
S3 count_one: tasks 12; runs with single-question sub-calls 17; errors 1069: relevant 424 (39.7%), irrelevant out of scope 0, irrelevant label 645; runs with >= 1 relevant error 16; runs with relevant errors >= k_min 16; runs whose errors-only answer differs from gold 16; k_min per task {"n": 12, "median": 1.0, "p10": 1, "p90": 1, "max": 1}
S1 argmax: relevant errors per run {"n": 2, "median": 3.5, "p10": 3, "p90": 3, "max": 4}
S1 argmin: relevant errors per run {"n": 3, "median": 85, "p10": 39, "p90": 85, "max": 95}
S1 compare_two: relevant errors per run {"n": 29, "median": 3, "p10": 0, "p90": 71, "max": 262}
S1 count_one: relevant errors per run {"n": 16, "median": 27.5, "p10": 3, "p90": 77, "max": 88}
S2 argmax: relevant errors per run {"n": 3, "median": 1, "p10": 0, "p90": 1, "max": 1}
S2 argmin: relevant errors per run {"n": 2, "median": 2.5, "p10": 0, "p90": 0, "max": 5}
S2 compare_two: relevant errors per run {"n": 14, "median": 14.0, "p10": 7, "p90": 56, "max": 169}
S2 count_one: relevant errors per run {"n": 7, "median": 1, "p10": 0, "p90": 15, "max": 24}
S2 most_user_label: relevant errors per run {"n": 1, "median": 96, "p10": 96, "p90": 96, "max": 96}
S2 two_user: relevant errors per run {"n": 1, "median": 7, "p10": 7, "p90": 7, "max": 7}
S3 argmin: relevant errors per run {"n": 1, "median": 1, "p10": 1, "p90": 1, "max": 1}
S3 compare_two: relevant errors per run {"n": 13, "median": 1, "p10": 0, "p90": 29, "max": 88}
S3 count_one: relevant errors per run {"n": 17, "median": 15, "p10": 1, "p90": 75, "max": 86}

## 5.5 Implied aggregate
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
runs covering >= 90% of the task's in-scope questions; answer from the parsed labels of the covered in-scope lines only (no imputation)
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S1 argmax: runs 2; implied answer equals gold 0; tie 0; in-scope lines missing 2 and unparsable 0 of 28
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S1 argmin: runs 2; implied answer equals gold 1; tie 0; in-scope lines missing 29 and unparsable 2 of 776
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S1 compare_two: runs 25; implied answer equals gold 12; tie 0; in-scope lines missing 133 and unparsable 21 of 3342
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S1 count_one: runs 14; implied answer equals gold 0; tie 0; in-scope lines missing 187 and unparsable 382 of 5058
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S2 argmax: runs 3; implied answer equals gold 2; tie 1; in-scope lines missing 15 and unparsable 0 of 47
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S2 argmin: runs 2; implied answer equals gold 2; tie 0; in-scope lines missing 68 and unparsable 0 of 317
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S2 compare_two: runs 14; implied answer equals gold 11; tie 0; in-scope lines missing 49 and unparsable 18 of 2856
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S2 count_one: runs 6; implied answer equals gold 2; tie 0; in-scope lines missing 101 and unparsable 8 of 929
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S2 most_user_label: runs 1; implied answer equals gold 0; tie 1; in-scope lines missing 0 and unparsable 0 of 337
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S2 two_user: runs 1; implied answer equals gold 1; tie 0; in-scope lines missing 0 and unparsable 0 of 20
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S3 argmin: runs 1; implied answer equals gold 0; tie 1; in-scope lines missing 15 and unparsable 363 of 388
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S3 compare_two: runs 10; implied answer equals gold 4; tie 0; in-scope lines missing 66 and unparsable 1071 of 1636
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
S3 count_one: runs 12; implied answer equals gold 0; tie 0; in-scope lines missing 163 and unparsable 115 of 4282
Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a run score and not an end-to-end result.
all: runs 93; implied answer equals gold 35

## Confusion matrices (rows gold-label index, columns parsed-label index, last column unparsable; sub-model calls without the enforced-limit text)
S1 trec_coarse (calls): g0: [978, 191, 9, 8, 0, 0, 62]; g1: [26, 1620, 65, 8, 2, 44, 80]; g2: [33, 636, 1332, 15, 3, 13, 89]; g3: [15, 50, 712, 830, 0, 2, 88]; g4: [9, 256, 548, 4, 928, 8, 95]; g5: [20, 105, 5, 9, 1, 1507, 70] | per-label accuracy among parsable %: [82.5, 91.8, 65.6, 51.6, 52.9, 91.5]
S1 trec_coarse (samples): g0: [873, 178, 9, 4, 0, 0, 58]; g1: [25, 1492, 63, 8, 2, 41, 72]; g2: [33, 577, 1243, 15, 3, 11, 79]; g3: [15, 46, 691, 732, 0, 1, 75]; g4: [9, 244, 506, 4, 854, 7, 84]; g5: [18, 103, 5, 9, 1, 1366, 69] | per-label accuracy among parsable %: [82.0, 91.5, 66.0, 49.3, 52.6, 90.9]
S2 app_reviews (calls): g0: [106, 2, 2]; g1: [15, 427, 6] | per-label accuracy among parsable %: [98.1, 96.6]
S2 app_reviews (samples): g0: [106, 2, 2]; g1: [15, 427, 6] | per-label accuracy among parsable %: [98.1, 96.6]
S2 formality (calls): g0: [594, 35, 0]; g1: [50, 487, 0] | per-label accuracy among parsable %: [94.4, 90.7]
S2 formality (samples): g0: [594, 35, 0]; g1: [50, 487, 0] | per-label accuracy among parsable %: [94.4, 90.7]
S2 negation (calls): g0: [155, 19, 1]; g1: [84, 99, 0] | per-label accuracy among parsable %: [89.1, 54.1]
S2 negation (samples): g0: [155, 19, 1]; g1: [84, 99, 0] | per-label accuracy among parsable %: [89.1, 54.1]
S2 yahoo (calls): g0: [192, 13, 7, 0, 8, 34, 0, 22, 26, 0, 9]; g1: [14, 371, 3, 8, 6, 46, 0, 23, 4, 0, 1]; g2: [6, 9, 289, 0, 13, 39, 0, 69, 55, 0, 5]; g3: [5, 16, 0, 114, 15, 38, 0, 9, 145, 8, 2]; g4: [0, 0, 0, 0, 102, 44, 0, 0, 117, 0, 0]; g5: [0, 0, 3, 0, 2, 344, 0, 15, 45, 0, 0]; g6: [15, 1, 2, 0, 0, 40, 109, 1, 72, 3, 1]; g7: [3, 1, 8, 0, 2, 46, 0, 348, 22, 0, 2]; g8: [0, 0, 0, 0, 0, 48, 1, 8, 208, 0, 2]; g9: [0, 10, 2, 1, 6, 4, 0, 5, 22, 416, 2] | per-label accuracy among parsable %: [63.6, 78.1, 60.2, 32.6, 38.8, 84.1, 44.9, 80.9, 78.5, 89.3]
S2 yahoo (samples): g0: [183, 12, 7, 0, 8, 17, 0, 21, 26, 0, 8]; g1: [14, 357, 3, 8, 6, 23, 0, 23, 4, 0, 1]; g2: [6, 9, 276, 0, 12, 20, 0, 67, 55, 0, 5]; g3: [5, 16, 0, 111, 15, 19, 0, 8, 143, 6, 2]; g4: [0, 0, 0, 0, 100, 22, 0, 0, 116, 0, 0]; g5: [0, 0, 3, 0, 2, 311, 0, 15, 44, 0, 0]; g6: [15, 1, 2, 0, 0, 20, 109, 1, 70, 2, 1]; g7: [3, 1, 8, 0, 2, 26, 0, 332, 22, 0, 2]; g8: [0, 0, 0, 0, 0, 24, 1, 8, 205, 0, 2]; g9: [0, 10, 2, 1, 6, 2, 0, 5, 21, 395, 1] | per-label accuracy among parsable %: [66.8, 81.5, 62.0, 34.4, 42.0, 82.9, 49.5, 84.3, 86.1, 89.4]
S3 trec_coarse (calls): g0: [640, 22, 4, 16, 0, 0, 213]; g1: [23, 1261, 45, 51, 15, 14, 691]; g2: [6, 400, 1279, 32, 13, 5, 922]; g3: [7, 39, 594, 652, 5, 8, 616]; g4: [0, 94, 213, 6, 1223, 0, 639]; g5: [1, 47, 11, 10, 41, 1126, 538] | per-label accuracy among parsable %: [93.8, 89.5, 73.7, 50.0, 79.6, 91.1]
S3 trec_coarse (samples): g0: [516, 20, 4, 12, 0, 0, 91]; g1: [15, 936, 30, 38, 9, 11, 314]; g2: [4, 307, 918, 23, 8, 5, 432]; g3: [5, 33, 456, 459, 3, 6, 286]; g4: [0, 75, 184, 5, 847, 0, 290]; g5: [1, 46, 9, 9, 26, 839, 245] | per-label accuracy among parsable %: [93.5, 90.1, 72.6, 47.7, 76.2, 90.2]
exit code 0
```
