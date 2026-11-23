# Label-check pilot (Kaggle `bnnguynhu/rlm-label-check` versions 1–3, 2026-11-20 to 2026-11-23)

**Status: STOP for A, C, D and E (family "label-check pilot").** None of the four checks meets the primary criterion of Amendment 1 ("GO if (i) fixed − broken ≥ 14 runs … and (ii) the exact two-sided binomial test of fixed against broken (p = 1/2) is rejected under Holm over {A, C, D, E} at α = 0.05, with fixed > broken. STOP otherwise, with the reason printed"). The printed reasons are: A "answer-level net fixed runs 1 < 14"; C "answer-level net fixed runs 5 < 14"; D "incomplete (gate D failed)"; E "answer-level net fixed runs 2 < 14". Holm rejects nothing. Under the registered rule, STOP means that a check is not taken further in this form. gate4b and gate8b passed (50 of 50 each). Gate D failed: 63.5% of D's replies are parsable, against the threshold of 80%. [Src] `experiments/rlm-repro/outputs/labelcheck_analysis.txt`, lines 4–6, 15, 20, 24 and 29; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Amendment 1", "Primary criterion"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels or label names, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design and sessions
- **Pre-registration [Src]:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Label-check pilot (family "label-check pilot")". It was pre-registered in `017940f`; Amendment 1 (`105f845`, approved in `070b75e`) dropped B, added D, E and G, and moved the primary criterion to the answer level. Amendment 2 (`4842259`, approved in `ebcd940`) added session 3 (D only) after a kernel fault in session 2. No label-check reply existed before the pre-registration and Amendment 1. No result was read before Amendment 2.
- **Units [Src]:** 747 context questions, all the questions of 2 trec_coarse context windows of S1 (Step A, Qwen3-4B-Instruct-2507, 16K). The original label of each unit is the parsed reply of its first single-question sub-call in run order; 4 of them are unparsable and count as wrong. Accuracy of the original labels: 75.6% (565 of 747).
- **Checks [Src]:**
  - **A:** the same prompt, Qwen3-4B, seeds 1001–1005.
  - **C:** Qwen3-8B, the same prompt and seeds.
  - **D:** a model of another family, Mistral-7B-Instruct-v0.3 at `c170c708…`, the same prompt and seeds.
  - **E:** Qwen3-4B verifies the original label (template `tools/labelcheck_template_e.json`), seeds 1001–1005.
  - **G:** an offline gold checker under three selection rules.
  - The checked label of a unit is the unique plurality of its parsable replies; on a tie, or with no parsable reply, the original label stays.
- **Answer level [Src]:** the errors-only answer of `822da80` on the 50 S1 depth-1 runs that have single-question sub-calls in the 36 rule-resolved tasks. At most 32 of these runs can be fixed. This is an upper bound under exact aggregation, not a run score.

| Session | Kaggle version | Pushed (+07) | Kernel sha256 | Content | Replies | Errors | Served model | Total time | GPU-h |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 2026-11-20 19:53:48 | `4faafc7c…` | gate4b, A, E | 7,520 / 7,520 | 0 | qwen3-4b-instruct-2507 | 1,690.4 s | 0.48 (quota) |
| 2 | 2 | 2026-11-20 20:24:54 | `294613d0…` | gate8b, C (D: 0 replies, kernel fault) | 3,785 / 7,520 | 0 | qwen3-8b (D: none) | 2,083.3 s | about 0.58 (estimated from the duration) |
| 3 | 3 | 2026-11-23 08:34:16 | `901bc4e6…` | D | 3,735 / 3,735 | 0 | mistral-7b-instruct-v0.3 (primary; no fallback) | 1,380.7 s | 0.39 (quota) |

- **Session 3 [Src]** (`outputs/labelcheck/s3/env.json`, `timings.json`; git-ignored):
  - Stages: install 448.2 s, download 125.2 s, vLLM start 166.4 s, sanity 1.1 s, requests 633.9 s.
  - All 3,735 replies have finish reason "stop" and 1 attempt; their mean output length is 42.6 tokens.
  - GPU checks: 0 and 0 MiB used before the start and after the stop, waited 0.0 s. The stop ended 4 processes, 0 alive after. No `infra_error`.
  - `kaggle quota` went from 0.00 to 0.39 GPU-h.
  - Per the amendment, the reply rows keep the spec's session field (2). Their keys do not overlap with sessions 1 and 2.
- **GPU-h of the pilot:** 0.48 + about 0.58 + 0.39 = **about 1.45 GPU-h**. The cost estimates [Hyp] were 1.09, 1.60 and 0.84 GPU-h (point) and 2.16, 3.74 and 2.00 (upper).
- **Analysis [Src]:** `tools/label_check_analysis.py`, sha256 `25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2`, unchanged since `105f845`. It was run **once**, on 2026-11-23 11:55 +07, with the command registered in Amendment 2 (three replies files). Exit code 0, empty stderr, stdout identical to the `--out` file (`outputs/labelcheck_analysis.txt`, `.stdout`, `.stderr`, `.exit`).

## Validity gates [Src]
| Gate | Rule | Result | Passed |
|---|---|---|---|
| gate4b | 50 designated prompts re-sent to Qwen3-4B with the original seeds; ≥ 48 of 50 equal to the original label | answered 50, matches 50 | yes |
| gate8b | the same for Qwen3-8B against the first S3 sample | answered 50, matches 50 | yes |
| gate D | every D request answered and ≥ 80% parsable | answered 3,735 of 3,735, parsable 2,371 (63.5%) | **no**: D is incomplete, enters Holm with p = 1 and is STOP |

## Primary criterion (answer level) [Src]
Runs fixed and broken out of 50 (at most 32 can be fixed); exact two-sided binomial test of fixed against broken; Holm over {A, C, D, E} at α = 0.05.

| Check | Fixed | Broken | Fixed − broken | p | Holm rejected | Decision and printed reason |
|---|---|---|---|---|---|---|
| A (same prompt, 4B) | 3 | 2 | 1 | 1.000000 | no | **STOP**: answer-level net fixed runs 1 < 14 |
| C (8B) | 8 | 3 | 5 | 0.226562 | no | **STOP**: answer-level net fixed runs 5 < 14 |
| D (Mistral-7B) | not computed (incomplete) | — | — | 1 (incomplete) | no | **STOP**: incomplete (gate D failed) |
| E (4B verifies) | 4 | 2 | 2 | 0.687500 | no | **STOP**: answer-level net fixed runs 2 < 14 |

The smallest p is 0.226562, and Holm's first threshold is 0.0125. Every check also fails condition (i) on its own (net ≥ 14).

## G: offline gold checker (descriptive, no test) [Src]
| Rule | Checks made (of 9,251 single-question labels in the 50 runs) | Runs fixed | Runs broken |
|---|---|---|---|
| G-all (every label) | 9,251 | 32 | 0 |
| G-named (labels whose parsed value is one the question names) | 3,066 | 7 | 1 |
| G-random (as many as G-named, drawn by sha256) | 3,066 | 6 | 0 |

A follow-up offline analysis (pre-registered after these results; added 2026-11-23) ordered whole-run gold checks by each run's observed margin under G-named's budget: [margin-gold-checks.md](margin-gold-checks.md). The results of this pilot are unchanged.

## Descriptive measures (label level; no test, not a decision input) [Src]
Over 747 units. An unparsable reply does not vote.

| Check | Parse rate of replies | Accuracy original → checked | Fixes b (fix rate) | Breaks c (break rate) | Exact McNemar p (descriptive) | P(reply wrong \| original wrong / correct) | Wrong replies repeating the original wrong label | Ties; units without a parsable reply |
|---|---|---|---|---|---|---|---|---|
| A | 99.4% | 75.6 → 75.4% | 10 (5.5%) | 12 (2.1%) | 0.831812 | 92.9% / 2.3% | 91.2% | 2; 1 |
| C | 92.2% | 75.6 → 72.4% | 55 (30.2%) | 79 (14.0%) | 0.046528 | 68.3% / 13.6% | 62.9% | 6; 3 |
| D | 63.5% | 75.6 → 65.9% | 61 (33.5%) | 134 (23.7%) | printed 0.0 (recomputed 1.8 × 10⁻⁷) | 61.0% / 19.5% | 48.4% | 14; 73 |
| E | 98.0% | 75.6 → 74.7% | 34 (18.7%) | 41 (7.3%) | 0.488683 | 80.8% / 7.6% | 71.5% | not printed; 13 |

**Important errors** (line level, in-scope lines summed over the 50 runs, relevance rule of `822da80`: the gold label or the wrong label among the labels the question names):

| Check | Relevant errors corrected | Relevant errors introduced |
|---|---|---|
| A | 620 | 304 |
| C | 700 | 605 |
| D | not printed (incomplete) | not printed |
| E | 696 | 442 |

The label-level McNemar tests of C and D lean toward **breaks**, not fixes: b < c. The figures in the D row include the effect of its unparsable replies.

## Cross-check [Src]
An independent script was written from the registered rules. It shares only `tools/strategy_analysis.parse_label` with the registered tools. Its first version was written on 2026-11-20, while session 1 was running and before any reply had been downloaded or read. The reboot of 2026-11-21 cleared the scratch folder, and the script was restored unchanged from the session record. Its self-test against the committed `tools/labelcheck_units.json` passed: units, seeds and both gate draws agree. A label-level part was added after the analysis had run.

It agrees with the analysis on all of the following:
- the 3 gate counts;
- fixed, broken, p, Holm and the decision for A, C, D and E;
- the checks, runs fixed and runs broken of G-all, G-named and G-random;
- original and checked accuracy, fixes, breaks and unparsable replies for A, C, D and E.

The script lives in the scratch folder and is not committed. A bug in `parse_label` would affect both scripts in the same way.

## Limits
- **Not independent units.** The 747 questions come from 2 context windows. The 50 runs come from 36 tasks over the same 2 windows. The binomial and McNemar p-values are therefore approximate.
- **Offline, no root.** The answer level is the errors-only upper bound under exact aggregation, with one checked label per question for every run. It is not a run score and makes no claim about what a root would do with the checked labels.
- **One wording per unit.** The original label comes from one root-written prompt per question.
- **D says nothing about another-family checks in general.** It failed its gate on the reply format: 36.5% of its replies were not parsable against the label set. Why they were not parsable was not examined [OQ]. Its label-level figures are descriptive and include the unparsable replies. One model, chosen from metadata, was tried; the fallback was not needed and was not run.
- **E shows the original label in its prompt.** A tendency to repeat that label is part of what E tests.
- **Session 2 GPU-h is an estimate.** The weekly quota had reset before it was read.
- **G** is a perfect oracle on the gold labels of the shard. It measures the upper bound and the effect of the selection rules, not a method that can run without gold labels.

## Reading [Syn]
- **No check reached the threshold.** Within the errors-only upper bound, none of A, C or E fixed more than 5 net runs of the 32 that can be fixed, against the 14 that the rule requires.
- **Agreement among the 4B's replies is not correctness.** Same-prompt voting with the 4B (A) changed almost no label: 91.2% of its wrong replies repeated the original wrong label. This agrees with the repetition seen in S1 ([subcall-repeat-relevance.md](subcall-repeat-relevance.md)).
- **The other checks changed more labels but broke more than they fixed.** At the label level, C, D and E each broke more units than they fixed.
- **Checks need the right targets.** A perfect checker that checks every label fixes all 32 runs. Restricting it to the labels the question names (G-named, 3,066 checks) fixed 7 runs and broke 1, close to a random choice of the same number of labels (6 and 0).
- These are descriptive readings of one pilot on 2 windows. They are not evidence for or against recursion, and Gap 1 remains a hypothesis [Hyp].

## Post hoc (exploratory): D reply formats
Added 2026-11-23 after the results above. It is descriptive only and **does not change the registered decision: D stays STOP (incomplete, gate D failed)**. No accuracy, answer-level or decision figure was computed. It answers in part the open question under "Limits" about why D's replies were unparsable.

- **Plan [Src]:** `experiments/rlm-repro/LOG.md`, "Label-check pilot: plan of the D reply format check". It fixed the groups, the variant match and the relaxed parser before any count, and was committed in `75c61a6` before the run.
- **Tool [Src]:** `tools/labelcheck_d_formats.py` (sha256 `54524a0a…`; 23 tests on synthetic labels, all PASS). It was run once, on 2026-11-23 12:50 +07, with exit 0 and an empty stderr; output in `outputs/labelcheck_d_formats.txt`. Only the script read the replies; no reply text appears here.
- **Self-checks [Src]:** 3,735 D rows, served model Mistral-7B-Instruct-v0.3, and 2,371 parsable by `parse_label` (as recorded): all passed.

| Group of the 1,364 unparsable replies (fixed order, first match wins) | Replies | Share of unparsable |
|---|---|---|
| F1 empty | 0 | 0.0% |
| F2 length (hit max_tokens) | 0 | 0.0% |
| F3 several labels, short (≤ 20 words) | 14 | 1.0% |
| F4 several labels, with an explanation (> 20 words) | 1,350 | 99.0% |
| F5 one label as a variant (joined word, plural, short form, derived form) | 0 | 0.0% |
| F6 several variants | 0 | 0.0% |
| F7 refusal or question | 0 | 0.0% |
| F8 other | 0 | 0.0% |

**Relaxed parser** (`parse_label`, else the single label of a variant match): 2,371 of 3,735 parsable (63.5%), the same as `parse_label`. The variant rules rescue no reply.

**Reading [Syn]:**
- Almost all of D's unparsable replies name two or more labels, nearly always inside a longer explanation.
- None is empty, cut at max_tokens, a refusal or a variant spelling.
- Under the registered parse rule (exactly one label, else one in bold, else one after "category / answer / label / classification"), such replies cannot be read without a rule that picks one of the named labels. Choosing that rule after the fact would be a new, unregistered analysis.
- Gate D therefore failed on the answer format of the replies (several labels named), not on empty or cut replies [Syn]. Whether a format instruction or another parse rule would make D usable is an open question [OQ].

## Verbatim output of the analysis [Src]
`outputs/labelcheck_analysis.txt` (exit 0; stderr empty):

```
Label-check pilot (family "label-check pilot", Amendment 1): offline, no root; the answer level is the errors-only upper bound, not an end-to-end score.

## Validity gates
gate4b (original prompt and seed re-sent): units 50, answered 50, matches 50 (threshold 48 of 50); passed (1 = yes) 1
gate8b (original prompt and seed re-sent): units 50, answered 50, matches 50 (threshold 48 of 50); passed (1 = yes) 1
gateD (every request answered, parse rate >= 80%): listed 3735, answered 3735, parsable 2371 (63.5%); passed (1 = yes) 0
D served model(s): mistral-7b-instruct-v0.3

## Checks (primary: answer level; Holm over {A, C, D, E} at 0.05; GO needs fixed - broken >= 14, the binomial test rejected and fixed > broken)
Answer level: 50 S1 depth-1 runs with single-question sub-calls in rule-resolved tasks; runs whose errors-only answer differs from gold (most runs a check can fix) 32
A: parse rate of replies 99.4% (3713 of 3735); incomplete: no
A: label level (descriptive) {"acc_checked_pct": 75.4, "acc_orig_pct": 75.6, "break_rate_pct": 2.1, "breaks": 12, "checked_correct": 563, "checked_equals_orig_wrong": 166, "checked_none": 1, "checked_plurality": 744, "checked_tie": 2, "fix_rate_pct": 5.5, "fixes": 10, "mcnemar_p_descriptive": 0.831812, "orig_correct": 565, "orig_parsable_wrong": 178, "orig_wrong": 182, "p_reply_wrong_given_orig_correct_pct": 2.3, "p_reply_wrong_given_orig_wrong_pct": 92.9, "replies": 3735, "replies_repeating_orig_wrong_label_pct": 91.2, "replies_unparsable": 22, "replies_unparsable_pct": 0.6, "units": 747}
A: answer level fixed 3, broken 2, net 1 of 50 runs (at most 32 can be fixed); important errors corrected 620, introduced 304
A: exact binomial test of fixed against broken p = 1.000000; Holm rejected (1 = yes) 0
A: DECISION STOP (answer-level net fixed runs 1 < 14)
C: parse rate of replies 92.2% (3445 of 3735); incomplete: no
C: label level (descriptive) {"acc_checked_pct": 72.4, "acc_orig_pct": 75.6, "break_rate_pct": 14.0, "breaks": 79, "checked_correct": 541, "checked_equals_orig_wrong": 114, "checked_none": 3, "checked_plurality": 738, "checked_tie": 6, "fix_rate_pct": 30.2, "fixes": 55, "mcnemar_p_descriptive": 0.046528, "orig_correct": 565, "orig_parsable_wrong": 178, "orig_wrong": 182, "p_reply_wrong_given_orig_correct_pct": 13.6, "p_reply_wrong_given_orig_wrong_pct": 68.3, "replies": 3735, "replies_repeating_orig_wrong_label_pct": 62.9, "replies_unparsable": 290, "replies_unparsable_pct": 7.8, "units": 747}
C: answer level fixed 8, broken 3, net 5 of 50 runs (at most 32 can be fixed); important errors corrected 700, introduced 605
C: exact binomial test of fixed against broken p = 0.226562; Holm rejected (1 = yes) 0
C: DECISION STOP (answer-level net fixed runs 5 < 14)
D: parse rate of replies 63.5% (2371 of 3735); incomplete: gate D failed
D: label level (descriptive) {"acc_checked_pct": 65.9, "acc_orig_pct": 75.6, "break_rate_pct": 23.7, "breaks": 134, "checked_correct": 492, "checked_equals_orig_wrong": 94, "checked_none": 73, "checked_plurality": 660, "checked_tie": 14, "fix_rate_pct": 33.5, "fixes": 61, "mcnemar_p_descriptive": 0.0, "orig_correct": 565, "orig_parsable_wrong": 178, "orig_wrong": 182, "p_reply_wrong_given_orig_correct_pct": 19.5, "p_reply_wrong_given_orig_wrong_pct": 61.0, "replies": 3735, "replies_repeating_orig_wrong_label_pct": 48.4, "replies_unparsable": 1364, "replies_unparsable_pct": 36.5, "units": 747}
D: exact binomial test of fixed against broken p = 1.000000; Holm rejected (1 = yes) 0
D: DECISION STOP (incomplete (gate D failed))
E: parse rate of replies 98.0% (3660 of 3735); incomplete: no
E: label level (descriptive) {"acc_checked_pct": 74.7, "acc_orig_pct": 75.6, "break_rate_pct": 7.3, "breaks": 41, "checked_correct": 558, "checked_equals_orig_wrong": 129, "checked_none": 13, "checked_plurality": 734, "fix_rate_pct": 18.7, "fixes": 34, "mcnemar_p_descriptive": 0.488683, "orig_correct": 565, "orig_parsable_wrong": 178, "orig_wrong": 182, "p_reply_wrong_given_orig_correct_pct": 7.6, "p_reply_wrong_given_orig_wrong_pct": 80.8, "replies": 3735, "replies_repeating_orig_wrong_label_pct": 71.5, "replies_unparsable": 75, "replies_unparsable_pct": 2.0, "units": 747}
E: answer level fixed 4, broken 2, net 2 of 50 runs (at most 32 can be fixed); important errors corrected 696, introduced 442
E: exact binomial test of fixed against broken p = 0.687500; Holm rejected (1 = yes) 0
E: DECISION STOP (answer-level net fixed runs 2 < 14)

## G: offline gold checker (descriptive, no test; selection from observable information only)
G-all: runs 50, single-question labels 9251, checks 9251; runs whose errors-only answer differs from gold 32; fixed 32, broken 0
G-named: runs 50, single-question labels 9251, checks 3066; runs whose errors-only answer differs from gold 32; fixed 7, broken 1
G-random: runs 50, single-question labels 9251, checks 3066; runs whose errors-only answer differs from gold 32; fixed 6, broken 0

Limits: 747 questions from 2 context windows; the 50 runs come from 36 tasks over the same 2 windows, so runs are not independent and the binomial p-values are approximate; one designated original sample per question (one root's wording); A, C, D and E have 5 replies per unit; offline, no root; the answer level is the errors-only upper bound, not a run score.
```

## Data rules
The spec (`kernel_labelcheck/labelcheck_spec.json`), the built kernels and the downloaded replies (`outputs/labelcheck/`) hold dataset text or model responses. They are not committed; they exist only on disk and in the archive, and the pre-push check blocks them. The committed analysis output holds aggregates only.
