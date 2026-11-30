# R1-keyed robustness (Kaggle `bnnguynhu/rlm-r1keyed-robustness` version 1, 2026-11-29; 0.17 GPU-h)

**Status: NOT ROBUST (family "sub-call formats"; pre-registered in `47fede3`, approved in `7310f5c`; Amendment 1 in `d4c88ce`, approved in `948f992`).**
- **Three new batchings of the same 747 S1 units** (P1–P3; the R1-keyed format, seeds and sampling unchanged) gave net fixed runs **7, 14 and 13**. In the original batching the net was 14.
- **Median net 13 < 14**, so the result is NOT ROBUST under the registered rule. The script prints this reason, the first condition that fails.
- **P1 also fails the p clause** [Syn, from the printed p]: p = 0.092 ≥ 0.05.
- **Every gate passed** (every request answered; 87.7–89.5% of items parsable).
- **Consequence (registered):** no session with a root ("Keyed batches with a root") is pushed, and the result is reported back.

[Src] `experiments/rlm-repro/outputs/rk_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "R1-keyed robustness" and its Amendment 1; earlier result: [subcall-formats.md](subcall-formats.md)

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses or prompts from the dataset appear here; labels are reported only as indices g0–g5 of the sorted label set. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Why:** R1-keyed was GO at net 14, exactly the threshold, with one fixed batching ([subcall-formats.md](subcall-formats.md)). This check asks whether the result holds when the same units are batched differently, before any root is asked to use the format. It was designed after that result was seen.
- **Units and answer level:**
  - the 747 S1 units, and the 50 S1 depth-1 runs in rule-resolved tasks with the errors-only answer of `822da80`;
  - **at most 32 runs can be fixed**.
- **Arms:**
  - **P1, P2, P3:** units ordered by sha256(unit id + "\x1f" + partition seed), with partition seeds 1, 2, 3;
    - cut into 74 batches of 10 and 1 batch of 7;
    - seeds 1001–1005; 375 requests each;
    - the R1-keyed template, parser, plurality rule and original-label rule unchanged.
  - **S2** (descriptive): 680 requests.
  - **S3** (descriptive): version 1's replies reused, no request.
- **Gate per partition:** every request answered and ≥ 80% of the 3,735 items parsable.
- **Decision:** **ROBUST** iff all three conditions hold:
  - every gate passes;
  - the median of fixed − broken over P1–P3 is ≥ 14;
  - every partition has an exact two-sided binomial p < 0.05 with fixed > broken (no Holm).

  Otherwise **NOT ROBUST**.

## Session [Src]
| Item | Value |
|---|---|
| Kernel | `bnnguynhu/rlm-r1keyed-robustness` version 1 (private; pushed 2026-11-29 21:55:56 +07, `--timeout 3600`) |
| Kernel file | `env.json` "kernel_file": sha256 `bb823f6c304f0ea849dfef4c96803c04b9acb5979f771a50626a2a3e89128038`, 340,623 bytes. This equals Amendment 1 and the source pulled from Kaggle. |
| Spec | `env.json` "spec_sha256" `e76c9b60…` (the expanded spec equals the registered one) |
| GPUs | 2 × Tesla T4 |
| Kernel clock | 2026-11-29 18:44:01–18:53:53 UTC, **592.7 s** |
| Time per part (s) | install 54.2; model download 75.4; vLLM start 120.0; sanity 1.1 ("42"); R2 diagnosis 1.6; P1 66.4; P2 67.7; P3 66.7; S2 135.7 |
| Requests | P1 375, P2 375, P3 375, S2 680 (1,805 of 1,805). 0 errors, 0 skipped at the deadline, and every reply finished with "stop". |
| GPU-h | **0.17** (`kaggle quota`, 2026-11-30 02:19 UTC: 0.17 of 30 used in the week ending 2026-12-05). The kernel clock gives 0.16. The estimate was 0.17 (point) and 0.35 (upper bound), with a cap of 1.00. |
| Servers and GPUs | GPU memory free before the start and after the stop (`[0, 0]` MiB); the stop ended 4 processes, 0 alive after |

## Run of the analysis [Src]
- **Inputs:** checked before the run, all equal to their registered or pinned values:
  - `tools/rk_analysis.py` `f11c005a…`, `tools/rk_prepare.py` `34807168…`, `tools/rk_units.json` `97a7800b…`;
  - `kernel_labelcheck/rk_spec.json` `e76c9b60…`, `kernel_labelcheck/rk_src.py` `57ec36aa…`, `tools/rk_build.py` `f4b3dca3…`;
  - `kernel_labelcheck/sf_templates.json` `e118facc…`;
  - the pinned `sf_analysis.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py`;
  - version 1's replies of "Sub-call formats", `46032c60…`.
- **Run:** the registered command, once, 2026-11-30 09:18:19 +07. Exit 0, stderr empty; `outputs/rk_analysis.txt` (8,078 bytes, identical to `.stdout`). No deviation.
- **Self-checks reproduced:**
  - (a) 50 runs, 32 differ;
  - (b) version 1's R1-keyed with the original batching: 15 / 1, 80.6%, signed errors [22, 27, 1, −21, −33, 4];
  - (c) the S2 and S3 baselines;
  - (d) gold labels fix every differing run.

## Results [Src]
**Gates:**

| Partition | Requests answered | Parsable items | Gate |
|---|---|---|---|
| P1 | 375 of 375 | 3,343 of 3,735 (89.5%) | passed |
| P2 | 375 of 375 | 3,308 of 3,735 (88.6%) | passed |
| P3 | 375 of 375 | 3,275 of 3,735 (87.7%) | passed |

**Decision (answer level, 50 runs; exact two-sided binomial test of fixed against broken):**

| Batching | Fixed | Broken | Unchanged | Net | p | p < 0.05 with fixed > broken |
|---|---|---|---|---|---|---|
| original (version 1; reference) | 15 | 1 | 34 | 14 | 0.000519 | – |
| P1 | 10 | 3 | 37 | **7** | 0.092285 | **no** |
| P2 | 16 | 2 | 32 | 14 | 0.001312 | yes |
| P3 | 15 | 2 | 33 | 13 | 0.002350 | yes |
| **median over P1–P3** | | | | **13** | | |

- **Rule:**
  - gates: all passed;
  - median net 13, **< 14**;
  - one partition (P1) without p < 0.05.
  - So the decision is **NOT ROBUST**.
- **Checks:**
  - fixed + broken + unchanged = 50 for each batching;
  - fixed and broken per question group add up to the totals;
  - the exact p values were recomputed by integer counting and agree: P1 2 × 378 / 2¹³, P2 2 × 172 / 2¹⁸, P3 2 × 154 / 2¹⁷.
- **Errors-only answer ≠ gold after the batching** (32 − fixed + broken): P1 25, P2 18, P3 19 of 50 (the original batching: 18).

## Descriptive (no decision) [Src]
**Label level (747 units; original accuracy 75.6%):**

| Batching | Checked accuracy | Fixes / breaks | Units kept at the original label (no plurality) | Items not readable |
|---|---|---|---|---|
| original (version 1) | 80.6% | 99 / 62 | 73 | 414 of 3,735 |
| P1 | 79.4% | 97 / 69 | 73 | 392 of 3,735 |
| P2 | 81.8% | 106 / 60 | 78 | 427 of 3,735 |
| P3 | 81.1% | 99 / 58 | 88 | 460 of 3,735 |

In every partition, 0 of 375 replies have a number of numbered lines that differs from the batch. Every unreadable item had a line for its number.

**Signed net count error per label index** (747 units, each once; judged − gold):

| Batching | g0 | g1 | g2 | g3 | g4 | g5 | Sum of absolute errors |
|---|---|---|---|---|---|---|---|
| original labels (reference) | −10 | +43 | +90 | −70 | −62 | +5 | 280 |
| original batching (version 1) | +22 | +27 | +1 | −21 | −33 | +4 | 108 |
| P1 | +19 | +32 | −9 | −16 | −31 | +5 | 112 |
| P2 | +20 | +35 | −9 | −19 | −30 | +3 | 116 |
| P3 | +22 | +22 | −2 | −20 | −28 | +6 | 100 |

The 280 of the original labels comes from [subcall-formats.md](subcall-formats.md), "Exploratory".

**Fixed, broken and fixable by question group.** Comparison = compare_two + argmax + argmin, 34 runs, 17 fixable. count_one: 16 runs, 15 fixable.

| Batching | Comparison: fixed of 17 fixable / broken | count_one: fixed of 15 fixable / broken |
|---|---|---|
| original (version 1) | 14 / 0 | 1 / 1 |
| P1 | 9 / 2 | 1 / 1 |
| P2 | 15 / 1 | 1 / 1 |
| P3 | 14 / 1 | 1 / 1 |

**By question type** (fixed / broken):

| Question type | Runs | Fixable | P1 | P2 | P3 |
|---|---|---|---|---|---|
| argmax | 2 | 2 | 2 / 0 | 2 / 0 | 2 / 0 |
| argmin | 3 | 3 | 1 / 0 | 3 / 0 | 2 / 0 |
| compare_two | 29 | 12 | 6 / 2 | 10 / 1 | 10 / 1 |
| count_one | 16 | 15 | 1 / 1 | 1 / 1 | 1 / 1 |

**Agreement over the four batchings** (original, P1, P2, P3): the checked label is the same in all four for **504 of 747 units (67.5%)**.

**S3 (descriptive only):**
- **Data:** version 1's R1-keyed replies; the labels come from Qwen3-4B, while S3's runs used Qwen3-8B. Units 747.
- **Labels:** label accuracy 76.2% for the original labels and 81.1% for the checked labels.
- **Answer level:** 31 runs, 19 fixable; **fixed 3, broken 0**.
  - By question type: compare_two 1 / 0 of 3 fixable; count_one 2 / 0 of 16; argmin 0 / 0 of 0.
- **Disclosure:** this line was printed once before registration (2026-11-29, end-to-end test on the real inputs). The registered run gives the same values. It enters no decision.

**S2:** the S2 label sets differ from S1's. Following Amendment 1, the S2 line is **not interpreted**; it is not reported here. The raw line stays in `outputs/rk_analysis.txt`.

## R2 diagnosis (raw data; descriptive only) [Src: `outputs/labelcheck/rk/env.json`, "r2_diag"]
Qwen3-4B-Instruct-2507, served by vLLM. Settings:
- greedy chat completion: temperature 0, at most 8 tokens, top-10 log-probabilities, seed 0;
- scoring as K-direct in "Sub-call formats": the sum of the prompt log-probabilities of the candidate's tokens T_c[len(P):].

The three prompts (arithmetic, not dataset text):
- **yn_true:** "Is 17 + 25 equal to 42? Reply with only yes or no."
- **yn_false:** "Is 17 + 25 equal to 41? Reply with only yes or no."
- **k (control):** "What is 17 + 25? Reply with only the number."

**Generation, prompt and scored candidates:**

| Prompt | Greedy text | Generated ids (log-prob) | Prompt tokens (template count = completion `prompt_tokens`) | Last 6 prompt ids | Their text |
|---|---|---|---|---|---|
| yn_true | `yes` | 9693 (−0.032627), 151645 (−4.8 × 10⁻⁷) | 29 = 29 | 13, 151645, 198, 151644, 77091, 198 | `.<\|im_end\|>\n<\|im_start\|>assistant\n` |
| yn_false | `yes` | 9693 (−0.012904), 151645 (−3.6 × 10⁻⁷) | 29 = 29 | 13, 151645, 198, 151644, 77091, 198 | same |
| k | `42` | 19 (0.0), 17 (0.0), 151645 (−1.2 × 10⁻⁷) | 24 = 24 | 13, 151645, 198, 151644, 77091, 198 | same |

| Prompt | Candidate | Scored ids | Scored text | Score |
|---|---|---|---|---|
| yn_true | yes | 9693, 151645, 198 | `yes`, `<\|im_end\|>`, `\n` | −0.032641 |
| yn_true | no | 2152, 151645, 198 | `no`, `<\|im_end\|>`, `\n` | −17.704505 |
| yn_false | yes | 9693, 151645, 198 | `yes`, `<\|im_end\|>`, `\n` | −0.012963 |
| yn_false | no | 2152, 151645, 198 | `no`, `<\|im_end\|>`, `\n` | −20.591031 |
| k | 42 | 19, 17, 151645, 198 | `4`, `2`, `<\|im_end\|>`, `\n` | −1.2 × 10⁻⁷ |
| k | 41 | 19, 16, 151645, 198 | `4`, `1`, `<\|im_end\|>`, `\n` | −24.218756 |

**Top-10 first tokens** (id, string, log-prob). The by-id and by-string requests gave the same tokens in the same order with the same log-probs.

| Rank | yn_true | yn_false | k |
|---|---|---|---|
| 1 | 9693 `yes` −0.032627 | 9693 `yes` −0.012904 | 19 `4` 0.0 |
| 2 | 9454 `Yes` −3.438878 | 9454 `Yes` −4.356654 | 16 `1` −17.828125 |
| 3 | 14004 `YES` −16.688877 | 9834 `␣yes` −17.075403 | 18 `3` −18.093750 |
| 4 | 9834 `␣yes` −16.813877 | 14004 `YES` −17.497278 | 17 `2` −21.734375 |
| 5 | 2152 `no` −17.704502 | 2152 `no` −20.591028 | 20 `5` −22.140625 |
| 6 | 2753 `No` −19.876377 | 59565 `=yes` −21.903528 | 21 `6` −22.906250 |
| 7 | 59744 `_yes` −21.282627 | 9011 `ye` −21.981653 | 23 `8` −24.343750 |
| 8 | 9011 `ye` −21.579502 | 59744 `_yes` −21.997278 | 22 `7` −25.265625 |
| 9 | 59565 `=yes` −21.720127 | 7414 `␣Yes` −22.591028 | 15 `0` −25.453125 |
| 10 | 7414 `␣Yes` −21.876377 | 2753 `No` −23.231653 | 24 `9` −25.984375 |

(␣ = a leading space.)

**Reading [Syn]:**
- **The model's own reply to the false statement is "yes".** Its greedy generation is `yes`, with first-token log-prob −0.0129. The scorer gives "yes" −0.0130 and "no" −20.59.
- **Candidates and generation share token ids:** the scored candidates use the same token ids as the generation (9693 for `yes`, 2152 for `no`; 19 and 16/17 for the digits). The prompt ends with the assistant header in all three prompts.
- **What this suggests:** the sanity failure of "Sub-call formats" is consistent with the model's own preference on this prompt, not with a mismatch between the scored tokens and the generated ones.
- **What is not shown:** why the model answers "yes", or how it would answer other yes / no prompts.

**Conclusion (project lead, 2026-11-30):** R2 (yes/no logprob) closed: the model generates 'yes' for the false sanity item; scored tokens match generated tokens.

## Exploratory (post hoc): cross-partition voting and confusion-matrix correction
**POST HOC / EXPLORATORY, for choosing candidates only.** Ordered by the project lead on 2026-11-30, after the registered result (NOT ROBUST) was read. It has no decision, no GO / STOP and no Holm correction; the p values are descriptive. The rules below were written before anything was computed.

**Common setting.**
- **Data:** the 747 S1 units and the 50 S1 depth-1 runs in rule-resolved tasks.
- **Answer level:** the errors-only answer of `822da80`. FIXED / BROKEN are counted against the run's original labels (32 runs differ from gold before). The question group "comparison" (compare_two + argmax + argmin) has 17 fixable runs; count_one has 15.
- **Per variant:** fixed / broken / net and the exact two-sided binomial p (`label_check_analysis.binom_exact`), by question group. Labels appear as indices g0–g5 only.

**Rule A: voting across batchings.**
- **Label of a unit:** the unique plurality of its 20 R1-keyed replies (original batching + P1–P3, 5 seeds each).
- **Fallback:** on a tie, or when no reply is readable, the unit keeps the original label (`label_check_analysis.checked_label`).
- **In a run:** a unit with a plurality replaces the run's label, as in `label_check_analysis.answer_level`.
- **Control:** the same rule with the 15 replies of P1–P3 only (without the original batching).
- **Also reported:** label accuracy over the 747 units.

**Rule B: count correction (black-box shift estimation, BBSE; Lipton et al. 2018).**
- **Label sources:** R3, R1-keyed (original batching) and the original labels.
  - Unit-level label of R3 and R1-keyed: the checked label (plurality, else the original label).
  - Label of an asked question inside a run: the checked label when it is a plurality, else the run's own label (as `answer_level`). For the original labels it is the run's own label.
- **Confusion matrix (cross-fit):** for a run in window w, C[i, j] = P(ŷ = i | y = j) is estimated from the units of the other window. These are the units with a gold label and a parsable unit-level label of the source.
- **Counts of the asked questions:**
  - A question counts as asked when it is an in-scope line the run asked, with a parsable label.
  - μ̂ = the counts by predicted label of these questions; q = C⁻¹ · μ̂.
  - Negative components are clipped to 0, then the vector is rescaled so that its sum equals the number of asked questions.
- **Total counts:** q plus the gold counts of the in-scope lines the run did not ask. An asked line with an unparsable label counts at its gold label, as in the errors-only rule.
- **Answer by task rule:**
  - count_one: the corrected count rounded half up to an integer;
  - compare_two: the two corrected counts compared, equal within 1e-9 = "same frequency";
  - argmax / argmin: the candidate with the largest / smallest corrected count, and a tie within 1e-9 gives no answer, as in the task rule.
- **No correction:** if C is singular (a gold class without a unit in the other window, or a zero pivot) or its 2-norm condition number exceeds 1e3, the run keeps its uncorrected counts. These runs are counted.
- **In-sample reference (not used for choosing):** C estimated on the run's own window.
- **Also reported:**
  - the condition number of each C per window;
  - Σ|signed net count error|, at unit level: per window, μ̂ of all its units corrected with the cross-fit C, both windows summed, minus the gold counts. A unit with an unparsable label counts at its gold label. It is shown next to the same measure without correction.

**Self-checks and tests** (the script stops on failure):
- A with only the 5 replies of the original batching reproduces 15 / 1. Each partition alone reproduces the registered P1–P3 (10 / 3, 16 / 2, 15 / 2).
- B with C = the identity reproduces the uncorrected results of each source: R3 11 / 1, R1-keyed 15 / 1, original labels 0 / 0. The run-level answers equal the errors-only answers.
- Tests on synthetic data (`tools/test_rk_exploratory.py`):
  - C⁻¹ recovers the counts exactly when the predictions are generated from a known C;
  - clipping and rescaling; refusal of a singular or ill-conditioned C;
  - the condition number of known matrices;
  - the answer rule equals `subcall_repeat_analysis.answer_of` on integer counts.

**Run [Src: `experiments/rlm-repro/outputs/rk_exploratory.txt`].**
- **Script:** `tools/rk_exploratory.py`, run once on 2026-11-30 09:59:30 +07. The rules above were written at 09:57:15 +07.
- **Outcome:** exit 0, stderr empty.
- **Checks:** every self-check passed; `tools/test_rk_exploratory.py` 8 / 8 pass.
- **Windows:** w1 has 374 units and 36 runs; w2 has 373 units and 14 runs.

**A: voting across batchings** (answer level, 50 runs; the reference lines are the registered results):

| Variant | Fixed | Broken | Net | p (two-sided) | Comparison: fixed of 17 / broken | count_one: fixed of 15 / broken | Label accuracy | Units with a unique plurality |
|---|---|---|---|---|---|---|---|---|
| original batching alone (reference; 5 replies) | 15 | 1 | 14 | 0.000519 | 14 / 0 | 1 / 1 | 80.6% | – |
| **A, 20 replies** (original + P1–P3) | 16 | 1 | **15** | 0.000275 | 14 / 0 | 2 / 1 | **84.6%** | 695 of 747 |
| A control, 15 replies (P1–P3) | 16 | 1 | **15** | 0.000275 | 15 / 0 | 1 / 1 | 83.1% | 700 of 747 |

**B: count correction (BBSE).** Every C was usable. Its condition number was at most 60.46 (≤ 1e3), so 0 of 50 runs stayed uncorrected in every variant.

| Source | Mode | Fixed | Broken | Net | p (two-sided) | Comparison: fixed of 17 / broken | count_one: fixed of 15 / broken | Unit-level Σ\|signed error\| after (without) correction |
|---|---|---|---|---|---|---|---|---|
| R3 | uncorrected (C = identity; reference) | 11 | 1 | 10 | 0.006348 | – | – | 130 |
| **R3** | **cross-fit** | 13 | 2 | **11** | 0.007385 | 11 / 1 | 2 / 1 | 7.4 (130) |
| R3 | in-sample (reference, not for choosing) | 27 | 0 | 27 | < 10⁻⁶ | 13 / 0 | 14 / 0 | 0.0 (130) |
| R1-keyed | uncorrected (reference) | 15 | 1 | 14 | 0.000519 | 14 / 0 | 1 / 1 | 108 |
| **R1-keyed** | **cross-fit** | 13 | 2 | **11** | 0.007385 | 11 / 1 | 2 / 1 | 18.7 (108) |
| R1-keyed | in-sample (reference, not for choosing) | 21 | 1 | 20 | 0.000011 | 13 / 0 | 8 / 1 | 0.0 (108) |
| original labels | uncorrected (reference) | 0 | 0 | 0 | 1 | – | – | 280 |
| **original labels** | **cross-fit** | 3 | 4 | **−1** | 1.000000 | 3 / 4 | 0 / 0 | 548.5 (280) |
| original labels | in-sample (reference, not for choosing) | 4 | 1 | 3 | 0.375000 | 3 / 1 | 1 / 0 | 0.0 (280) |

- **Signed errors after cross-fit correction** (g0–g5):
  - R3: +2.0, −3.1, +1.1, +0.7, −0.3, −0.3;
  - R1-keyed: +2.3, −8.0, +5.9, +0.8, −1.4, +0.3;
  - original labels: −45.0, −113.3, +79.7, +194.5, −56.7, −59.3.
- **Original labels without correction:** Σ = 280 with the 4 unparsable units counted at their gold label, as in the rules. This equals the recorded value.
- **In-sample unit-level errors are 0 by construction.** C estimated on a window maps that window's predicted counts back to its gold counts. The output prints a tiny negative remainder as "−0.0".

**Condition number of C (2-norm), by the window it is estimated on:**

| Source | C from w1 (units) | C from w2 (units) |
|---|---|---|
| R3 | 1.93 (374) | 2.06 (373) |
| R1-keyed | 2.07 (374) | 1.94 (373) |
| original labels | 2.61 (373) | 60.46 (370) |

Cross-fit: a run in w1 (36 runs) uses the C from w2, and a run in w2 (14 runs) uses the C from w1.

**Self-checks:** all reproduced.
- Baseline: 50 runs, 32 differ.
- A with the 5 original-batching replies: 15 / 1. Each partition alone: P1 10 / 3, P2 16 / 2, P3 15 / 2.
- B with C = identity: R3 11 / 1, R1-keyed 15 / 1, original labels 0 / 0. Every run's answer equals its errors-only answer.

**Tests** (`tools/test_rk_exploratory.py`, synthetic data): 8 / 8 pass.
- exact recovery of the gold counts from predictions generated with a known C;
- approximate recovery on 10,000 sampled labels;
- clipping and rescaling; refusal of a singular C, a gold class without units and a condition number above 1e3;
- condition numbers of known matrices;
- the answer rule equal to `answer_of` on integer counts;
- run counts; the binomial p.

**Reading [Syn]** (from the tables only):
- **Voting:** voting over the batchings gave net 15 with 20 replies and with the 15 replies of P1–P3. Label accuracy was 84.6% and 83.1%.
- **Cross-fit correction, unit level:** it reduced the unit-level Σ|signed error| of R3 (130 → 7.4) and of R1-keyed (108 → 18.7).
- **Cross-fit correction, answer level:** it gave net 11 for both, against 10 and 14 uncorrected.
- **Cross-fit correction on the original labels:** Σ rose to 548.5 and net was −1.
- **In-sample lines:** they use the gold labels of the run's own window and are not candidates.
- **Unknowns:** this is post hoc on the same 50 runs, and no variant is tested. Whether any of them holds on other runs is not known [OQ].


## Descriptive: ceiling and independent data
**DESCRIPTIVE ONLY.** Ordered by the project lead on 2026-11-30 after the exploratory section was checked. It is read-only: no GPU, no test, no decision, no registration.
- **Source:** `tools/rk_ceiling_data.py`, output `experiments/rlm-repro/outputs/rk_ceiling_data.txt`, run 2026-11-30 10:22:19 +07, exit 0, stderr empty.
- **Rerun:** a first run earlier the same morning compared the question texts with every question of S1's windows rather than with S1's 747 units. That count was corrected and the script rerun; every other number was unchanged, and both counts are printed.

**H1: ceiling at the level of fully correct runs (estimate for the present distribution of runs only) [Src].**
- **Runs:** the 160 depth-1 runs of version 26 (cb-full-d1).
  - 61 are fully correct (score 1.0; 38.1%).
  - 73 have no completed sub-call.
  - 50 have a single-question sub-call in rule-resolved tasks.
- **Assumption:** every fixable run (errors-only answer ≠ gold) gets an errors-only answer equal to gold.
- **Added fully correct runs:** counted among the fixable runs that are not already fully correct (n − c), in two ways:
  - (i) r × (n − c), with r = the observed share of fully correct runs among the runs whose errors-only answer equals gold;
    - version 26: **13 / 18 = 0.722**;
    - S1 (Step A): 12 / 18 = 0.667, shown next to it;
  - (ii) the upper bound n − c.
- **Points:** over 160 runs. The task-level MDE is about **13.0 points** ([power-mde-16k.md](power-mde-16k.md), 40 tasks × 4 seeds).

| Fixed runs | Fixable (n) | Already fully correct (c) | (i) added runs (points), r of version 26 | (i) with r of S1 | (ii) upper bound (points) |
|---|---|---|---|---|---|
| comparison only | 17 | 2 | 10.83 (6.77) | 10.00 (6.25) | 15 (9.38) |
| count_one only | 15 | 0 | 10.83 (6.77) | 10.00 (6.25) | 15 (9.38) |
| both | 32 | 2 | 21.67 (13.54) | 20.00 (12.50) | 30 (18.75) |

- **Not a tight upper bound:** a root using K/C would also change the runs that make no sub-call (73 in version 26, as in S1).
- **What the ceiling does not count:**
  - It assumes every fixable run is fixed, which none of the arms above achieved.
  - It ignores runs that a format could break.

**H2: data with the S1 label set at 131,072 tokens [Src].**
- **Sources:** both use trec_coarse (the label set checked equal to S1's), Qwen3-4B and depth 1 with the library prompt.
- **Detection of single-question sub-calls:** as for S1. One reply with the depth-1 limit text was skipped (read budget).
- **Replay cost:** R1-keyed in 4 batchings, as exploratory A: 4 × ⌈N / 10⌉ batches × 5 seeds. Rates from rk version 1: 0.1785 s per request (P1–P3: 200.8 s for 1,125 requests) plus a fixed 256.2 s.

| Source | Depth-1 runs | Runs with a single-question sub-call with gold | Such sub-calls | Distinct units (window, question) | Shared with S1's 747 units | Rule-resolved tasks (gold not reproduced) | Runs in them | Fixable: total (comparison / count_one) | R1-keyed replay, 4 batchings |
|---|---|---|---|---|---|---|---|---|---|
| Step A-131K (versions 11–12), cut 20,000 | 160 (40 tasks, 2 windows) | 46 | 67,943 | 4,944 | **0** | 37 (2) | 42 (33 / 9) | **20 (13 / 7)** | 9,900 requests, about 2,023 s = 0.56 GPU-h |
| read budget × depth (versions 19–21), cut 2,000 | 160 (40 tasks, 2 windows) | 49 | 41,892 | 4,944 | **0** | 37 (2) | 45 (35 / 10) | **18 (14 / 4)** | 9,900 requests, about 0.56 GPU-h |
| read budget × depth, reference runs at cut 20,000 | 8 (8 tasks) | 4 | 9,184 | 4,942 | 0 | 37 (2) | 4 (3 / 1) | 2 (1 / 1) | – |

**Overlap.**
- **With S1, by unit:** no unit (window, question) is shared, since the windows are different.
- **With S1, by question text:**
  - The asked units hold **3,384 distinct question texts**.
  - **606** of them equal a question text of S1's 747 units, out of S1's 694 distinct texts.
  - So the same questions recur in other windows.
- **Between the two sources:** they use the same 40 tasks and the same 2 windows, and their units coincide: 4,944 shared.

**Setting differences from S1 [Src: [README.md](README.md), run table].**
- **Context and windows:** 131,072 tokens instead of 16,384, in two other windows of the validation split. vLLM ran with `--max-model-len 65536` in all five sessions, against 32,768 in Step A (the kernel logs). Step A-131K recorded 4 context-overflow failures at 65,536.
- **Step A-131K:**
  - the library prompt and the depth-1 patches as in Step A, with a 20,000-character cut;
  - two sessions: version 11 executed 78 runs and version 12 the remaining 82;
  - 6 timeouts in the re-run.
- **Read budget × depth:**
  - a 2,000-character cut instead of 20,000;
  - the depth-1 sub-call limit of 5,400 s in versions 20–21;
  - one run of version 19 looped for about 25,039 s;
  - its determinism sample failed, so there is no confirmatory analysis.

**Reading [Syn]:**
- **H1:** fixing every fixable run gives at most 30 added fully correct runs (18.75 points). With the observed share it gives about 20–22 runs (12.5–13.5 points), near the MDE of about 13 points. Fixing only one of the two groups gives at most 9.38 points.
- **H2:** the two 131K sources have 18–20 fixable runs each, but they are the same 4,944 units in the same 2 windows, so they are one data set and not two.
- **Independence from S1:** there is no shared unit, but 606 of S1's 694 question texts recur. Labels of a recurring question are therefore not independent of S1's.

## Limits (as registered)
- **As "Sub-call formats":**
  - the prompts are fixed by us instead of written by the root, so this is an upper bound for an intervention the root would have to adopt itself;
  - the answer level assumes exact aggregation by the root (errors-only upper bound);
  - 50 runs from 36 tasks over 2 context windows, so runs are not independent and the binomial p is approximate;
  - one model.
- **Designed after the result:** this robustness check was designed after the result was seen. The threshold 14 is the original one, and the original result sits exactly at it.
- **What the partitions vary:** three partitions sample batch composition only. The seeds, template and sampling are the original ones, so session-to-session variation of the same prompts is not measured.
- **S2 and S3:** S2's template says "questions" for items that are not all questions; S3 has Qwen3-4B labels on Qwen3-8B runs. Both are descriptive.

## Verbatim output [Src]
`outputs/rk_analysis.txt` holds the full output. The decision lines, verbatim:
```
P1: fixed 10, broken 3, net 7 of 50 runs; exact binomial p = 0.092285
P2: fixed 16, broken 2, net 14 of 50 runs; exact binomial p = 0.001312
P3: fixed 15, broken 2, net 13 of 50 runs; exact binomial p = 0.002350
median of fixed - broken over the partitions with a passed gate: 13
DECISION NOT ROBUST (median of fixed - broken over the partitions 13 < 14)
```

## Data rules
- **Git-ignored** (`outputs/labelcheck/`): the replies, the kernel and vLLM logs, and `env.json`. The templates (label names) and the spec (dataset text) are git-ignored too.
- **Committed analysis output:** aggregates and label indices only. Its scan found 0 label names, 0 home or /tmp paths and 0 e-mail addresses.
- **The diagnosis above:** it holds only the arithmetic sanity prompts and the model's token-level replies to them, no dataset content.
