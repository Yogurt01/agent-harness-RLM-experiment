# Checker strength and confidence (Kaggle `bnnguynhu/rlm-checker-strength` version 1, 2026-11-23; 1.38 GPU-h)

**Status: STOP for F and STOP for K1 (family "checker strength and confidence").**
- **F (primary decision 1):** the registered rule is: "**GO** if gate F passes, fixed − broken ≥ **14** runs, and the **exact two-sided binomial test of fixed against broken** (p = 1/2) rejects at **α = 0.05**, with fixed > broken. **STOP** otherwise, with the reason printed." The script printed "F: DECISION STOP (answer-level net fixed runs 2 < 14)". The registered meaning of STOP is: "this checker, in this form, is not taken further."
- **K1 (primary decision 2):** the registered rule is: "**GO** if fixed − broken **≥ 14** runs at 3,066 checks; **STOP** otherwise. No statistical test (the checker is gold)." The script printed "K1: DECISION STOP (primary decision 2; net 9 < 14 with 3066 <= 3066 checks)". The registered meaning of STOP is: "under this budget, K-direct confidence does not point a perfect checker to enough answer-changing errors."
- The two decisions are reported each on its own. K2, W, R, O, K-prefix and the AUROCs are descriptive and decide nothing. The answer level is the errors-only upper bound, so none of this is a run score.

[Src] `experiments/rlm-repro/outputs/csc_analysis.txt`, lines 11 and 21; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Checker strength and confidence", "Decision rules"

**K-prefix is partial:** 260 of its 743 requests were scored. The 4B server ran out of GPU memory during K-prefix, and the other 483 requests found no server (section "Session"). K-direct had finished before (747 of 747), and F ran in full. [Src] `outputs/labelcheck/csc/env.json`; `outputs/csc_analysis.txt`, line 26

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels or label names, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Pre-registration:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Checker strength and confidence". Proposed in `7daa038`, approved in `427d299` with one Kaggle session (cap 8 h). The motivation is post hoc: the design follows the G results of the [label-check pilot](label-check-pilot.md) and the [margin-targeted gold checks](margin-gold-checks.md).
- **Units:** the label-check pilot's 747 S1 questions, each with its designated prompt, re-sent verbatim without a root. The answer level uses the 50 S1 runs with the errors-only answer of `822da80`; 32 runs differ from gold.
- **F (strong checker; primary decision 1):** `Qwen/Qwen2.5-32B-Instruct-AWQ` at `5c7cb76a…` (fallback `stelterlab/Mistral-Small-24B-Instruct-2501-AWQ`, not used). Five replies per question (seeds 1001–1005, the pilot's sampling of check D). The checked label is the unique plurality of the parsable replies, else the original label.
  - **Gate F:** every request answered, one registered served model, ≥ 80% of the replies parsable.
  - **Probe:** the first 100 F requests; it reads the format only, no gold.
- **K-direct (sub-model confidence; primary decision 2 through K1):** Qwen3-4B-Instruct-2507 scores each of the 6 labels as the whole reply to the designated prompt. Softmax over the 6 label scores; the margin is p1 − p2.
  - **Gate K:** the scoring sanity check, every K request answered with 6 finite scores, no prefix failure. No agreement threshold.
  - **K1:** every (run, question) pair of the 50 runs (9,251 pairs) is ordered by its question's margin, smallest first. The first 3,066 pairs get their gold label (the checks of G-named).
- **Descriptive only:**
  - **K-prefix:** the same scoring at the cut of the designated sample's own reply, just before the label it wrote; KP-K1 is K1's order with this margin.
  - **K2:** whole runs by M1's observed margin, then by K's expected error rate.
  - **W:** whole runs in random order (1,000 draws); this is the control that M1 lacked.
  - **R:** random pairs. **O:** the gold-chosen reference.
  - AUROCs, agreement with the original label, and whether F reaches 90% label accuracy.

## Session [Src]
- **Push:** 2026-11-23 21:32:40 +07, version 1 (`--accelerator NvidiaTeslaT4 --timeout 28800`). Kernel sha256 `73fe92c36660768125368102b190daced18dcda98cee6509173feef39309c9d3`, built from `427d299`. The spec rebuilt from that commit had the registered sha256 `b7fef445…`.
- **Run:** kernel clock 20:00:53 to 21:23:35 (Kaggle's container clock, likely UTC [Unv]); 4,961.5 s. Status COMPLETE at the check of 2026-11-24 12:15 +07.
- **Download:** `kaggle kernels output bnnguynhu/rlm-checker-strength/1` into a new scratch folder, 2026-11-24 12:15:19–12:15:30 +07: 8 files, 3,639,334 bytes. Copied unchanged to `outputs/labelcheck/csc/` (`diff -r` identical; git-ignored).
- **GPU-h:** 1.38. `kaggle quota` showed 0.39 h used before the push and 1.77 h after the session (reset 2026-11-28). This equals the session duration to rounding.
- **Infrastructure:** no `infra_error`. The 4 GPU checks (before and after each model) found 0 MiB used. Both server trees were stopped (0 processes alive after).

| Phase | Start (s) | Duration (s) | Requests answered |
|---|---|---|---|
| install | 0.1 | 55.7 | – |
| 4B download, start, sanity ("42"), scoring sanity | 55.8 | 78.2 + 121.1 + 1.1 + 0.3 | sanity passed: 0.0 against −24.2 (log-probabilities of "42" and "41") |
| K-direct | 256.3 | 377.0 | **747 of 747**, 0 errors, 0 prefix failures |
| K-prefix | 633.3 | 136.9 | **260 of 743**; 483 errors (482 "connection refused", 1 "connection reset"), 0 prefix failures |
| F download, start, sanity, prompt lengths | 772.1 | 187.8 + 200.1 + 1.2 + 4.7 | longest prompt 112 tokens |
| F probe (100) | 1,165.8 | 96.8 | 100 of 100; 89 parsable (89%); passed |
| F requests | 1,262.6 | 3,692.1 | 3,635 of 3,635; in total **3,735 of 3,735**, 0 errors, 0 cut at max_tokens (longest reply 148 tokens; every finish reason "stop") |

- **Served models:** 4B `qwen3-4b-instruct-2507`; F the primary, `qwen2.5-32b-instruct-awq` (`f_selected`). The fallback was not needed.
- **The 4B phase ended at 772 s,** well within its 4,800 s limit.
- **Why K-prefix is partial:**
  - The 4B server's log shows a CUDA out-of-memory error at 20:13:43 kernel clock (770 s into the session, at the end of the K-prefix phase). It tried to allocate 452 MiB with 295 MiB free on GPU 0. Then the engine shut down. [Src] `outputs/labelcheck/csc/vllm_qwen3-4b-instruct-2507.log`, line 13307
  - The 260 scored units are the first 260 in unit id order; the ids are sha256 prefixes. The remaining 483 requests failed after one retry.
  - The scored K-prefix token lists were longer than K-direct's: up to 269 tokens (median 82), against 97 (median 63).
  - The registered text noted that vLLM's prompt log-probabilities need memory that the start-up profile does not include. The longer K-prefix lists, with two in flight, likely exceeded it [Hyp].
  - The kernel did not treat this as an infrastructure error: the server tree stopped, the GPU checks passed and F started normally. K-prefix decides nothing, so no rule changes. Its figures below cover the 260 scored units only.

## Gates [Src]
| Gate | Rule | Observed | Passed |
|---|---|---|---|
| K | scoring sanity passed; 747 K requests each with 6 finite scores and no error; no prefix failure | sanity 1; 747 of 747 answered; 0 errors; 0 prefix failures | **yes** |
| F probe | ≥ 80% of the first 100 F replies parsable (format only) | 89 of 100 | **yes** (the primary was kept) |
| F | every request answered; one registered served model; ≥ 80% parsable | 3,735 of 3,735; `qwen2.5-32b-instruct-awq`; 3,201 parsable (85.7%) | **yes** |

## Primary decisions [Src]
| Decision | Checks | Fixed | Broken | Net | Test | Decision |
|---|---|---|---|---|---|---|
| F (strong checker, 5 replies, plurality) | 747 questions (all) | 5 | 3 | 2 | exact two-sided binomial p = 0.727 | **STOP** (net 2 < 14) |
| K1 (K-direct margin, gold checker) | 3,066 pairs | 10 | 1 | 9 | none (gold checker) | **STOP** (net 9 < 14) |

**F at the label level (descriptive)** (`outputs/csc_analysis.txt`, lines 7–9):
- **Accuracy:** checked labels 81.5% against the original 75.6%. **It does not reach 90%.**
  - F's unique plurality, where it exists (718 questions), is right for 587 (81.8%).
- **Fixes and breaks:** 82 fixes (45.1% of the 182 wrong originals) and 38 breaks (6.7% of the 565 right originals); McNemar p = 7.3e-05 (descriptive).
- **Wrong originals repeated:** 93 checked labels repeat a wrong original.
- **Format:** 534 replies (14.3%) unparsable; 26 questions without a parsable reply and 3 ties, which keep the original label.
- **Important errors** corrected 934, introduced 344.

**K1 by task kind at the budget** (runs touched / checks / fixed / broken): argmax 2 / 6 / 1 / 0; argmin 3 / 314 / 3 / 0; compare_two 29 / 1,064 / 6 / 1; count_one 16 / 1,682 / 0 / 0. Net 14 is first reached at 4,671 checks.

## Descriptive results [Src]
**Rules at the budget and the checks each rule needs for net ≥ 14** (`outputs/csc_analysis.txt`, lines 17–34):

| Rule | Unit checked | Runs | Checks | Fixed | Broken | Net | Checks to net ≥ 14 (full order) |
|---|---|---|---|---|---|---|---|
| K1 (primary) | pairs, K-direct margin | 50 touched | 3,066 | 10 | 1 | 9 | 4,671 |
| KP-K1 | pairs, K-prefix margin (unscored questions last) | – | 3,066 | 2 | 0 | 2 | 6,902 |
| K2 | whole runs, observed margin then K's expected error | 15 | 2,791 | 9 | 0 | 9 | 4,300 |
| W, draw 0, N = 3,066 | whole runs, random order | 22 | 2,971 | 14 | 0 | 14 | – |
| W, draw 0, N = 2,944 | whole runs, random order | 21 | 2,597 | 14 | 0 | 14 | – |
| R at 3,066 (and at 2,944) | pairs, random | – | 3,066 | 5 | 1 | 4 | – |
| O (uses gold) | the relevant wrong labels | 32 differing | 989 for all 32 | 32 | 0 | 32 | 48 (for 14 runs fixed) |

**W over 1,000 draws** (net fixed runs; whole-run checks never break a run):

| N (checks) | Mean | 5th / 50th / 95th percentile | Share of draws with net ≥ 14 | Share with net ≥ 17 (M1's net) |
|---|---|---|---|---|
| 2,944 (M1's checks) | 9.94 | 6 / 10 / 14 | 0.065 | 0.005 |
| 3,066 | 10.28 | 7 / 10 / 14 | 0.085 | 0.006 |

**K2 by kind at the budget** (runs / checks / fixed): argmax 0; argmin 0; compare_two 6 / 65 / 1; count_one 9 / 2,726 / 8.

**Curves** (checks: fixed / broken):

| Checks | 500 | 1,000 | 1,500 | 2,000 | 2,500 | 2,944 | 3,000 | 3,066 | 4,000 | 5,000 | 6,000 | 7,000 | 8,000 | 9,000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K1 | 1 / 0 | 5 / 1 | 5 / 1 | 8 / 1 | 9 / 1 | 9 / 1 | 9 / 1 | 10 / 1 | 12 / 1 | 15 / 1 | 17 / 1 | 18 / 1 | 18 / 1 | 26 / 1 |
| KP-K1 | 1 / 0 | 1 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 5 / 0 | 7 / 0 | 10 / 0 | 14 / 0 | 16 / 0 | 25 / 0 |

**Confidence as a signal** (`outputs/csc_analysis.txt`, lines 15–16 and 27). The AUROC is Mann–Whitney with ties counted 1/2, for "original label correct":

| Score | Units | Original correct | AUROC of the margin | AUROC of p(original label) | Top label = original label | Top label = gold |
|---|---|---|---|---|---|---|
| K-direct | 747 (743 parsable for p) | 565 | **0.655** | **0.671** | 605 of 743 (81.4%) | 500 of 747 (66.9%) |
| K-prefix (partial) | 260 scored | 196 | **0.789** | **0.789** | 259 of 260 | – |

The K-direct agreement has no threshold. It comes with the registered note: "65 of the pilot's 3,735 A replies (1.7%) were exactly a label".

## Cross-check [Src]
An independent scratch script recomputed every figure in the table below, and all agree. It was written from the registered text and builds the units, runs, scope rules, errors-only answer, softmax, orders and AUROCs itself. It shares only `parse_label` with the registered tools. Its base part (units and errors-only answer) is the pilot's cross-check.

| Item | Registered output | Cross-check |
|---|---|---|
| Units, parsable originals, original correct; runs, differing | 747, 743, 565; 50, 32 | same |
| Gate K | sanity 1; 747 valid; 0 prefix failures; passed | same |
| Gate F; parse rate; served model | passed; 3,201 of 3,735 (85.7%); the primary | same |
| F answer level | fixed 5, broken 3, net 2, p = 0.726562, STOP | same |
| F label level | checked 81.5% (not ≥ 90%); orig correct 565, checked 609; fixes 82, breaks 38 | same |
| K1 | 3,066 checks, fixed 10, broken 1, net 9, STOP; 4,671 to net 14 | same; curve identical at every grid point |
| KP-K1 | 3,066 checks, 2 / 0; 6,902 to net 14 | same; curve identical |
| K2 | 15 runs, 2,791 checks, 9 / 0; 4,300 to net 14 | same |
| W at 2,944 and 3,066 | draw 0 21 runs / 2,597 checks / 14 fixed and 22 / 2,971 / 14; 1,000 draws mean 9.94 and 10.28, percentiles 6 / 10 / 14 and 7 / 10 / 14, shares 0.065 / 0.005 and 0.085 / 0.006 | same |
| AUROC K-direct (margin, p(original)) | 0.655, 0.671 | same |
| AUROC K-prefix (margin, p(original)) | 0.789, 0.789 (260 units) | same |
| Agreement and top label = gold | 605 of 743; 500 of 747 | same |

R and O use the same functions as the margin-targeted gold checks. Their values (R 5 / 1 at 2,944 and 3,066 checks; O 48 and 989) equal those of that cross-check.

## Reading [Syn]
- **The strong checker is not strong enough.**
  - F lifts label accuracy from 75.6% to 81.5%, far from the 90% line.
  - It breaks 6.7% of the right labels. A run's errors-only answer can change on one label, so the breaks offset most fixes: 5 runs fixed, 3 broken.
  - In this setting a 4-bit 32B model of the same line does not come close to the "almost always right" checker that G and M1 assumed.
- **K-direct confidence is a weak signal.**
  - Its AUROC is 0.655 (margin) and 0.671 (p of the original label).
  - K1 at the budget (10 / 1) does better than random pairs (5 / 1), but it reaches net 14 only at 4,671 checks.
- **Whole runs beat targeted pairs here.**
  - A random order of whole runs (W draw 0) fixes 14 runs with 2,971 checks, more than K1 with 3,066 pair checks.
  - The reason is that a partial check rarely fixes a run, while a whole-run gold check fixes every differing run it reaches.
- **The margin-targeted M1 result in a new light.** The open question of the [margin-gold checks](margin-gold-checks.md) ("Reading") has an answer here [OQ → descriptive answer]:
  - Random whole-run orders reach net ≥ 14 in 6.5% of 1,000 draws at M1's 2,944 checks (median 10), and net ≥ 17 in 0.5%.
  - So M1's 17 lies above W's 95th percentile (14).
  - M1's tie-break "fewer labels first" fits more whole runs into the budget than a random order does. The margin itself did not concentrate the differing runs (that reading stands).
  - This comparison is descriptive and was registered after M1's result.
- **K-prefix mostly repeats the written label.**
  - Its top label equals the original in 259 of 260 units. Its AUROC (0.789) is higher than K-direct's, but it uses the model's own explanation, so it is not a signal available before the model answers.
  - It covers the first 260 units by id only.
  - KP-K1 is the weakest pair order (2 / 0 at the budget), because almost every margin is large.

## Limits
- **Upper bound:** the errors-only answer assumes that the root aggregates exactly. K1 uses a perfect checker.
- **Not independent units:** 50 runs from 36 tasks over 2 context windows; 747 questions from the same 2 windows. F's binomial p-value is approximate.
- **One prompt per question:** the confidence is computed on the designated prompt, not on each run's own prompt.
- **Post hoc motivation:** the design follows the G and M1 results.
- **F belongs to the Qwen line, like the sub-model.** It is another generation (2.5 against 3) and size (32 B against 4 B). Its errors may be closer to the sub-model's than those of another family's model.
- **F's repetition penalty:** vLLM applied the primary's `repetition_penalty` 1.05 from its generation config.
- **F is quantized:** a 4-bit model may label differently from its bf16 original. This STOP is a failure of this quantized checker, in this form.
- **K-direct scores a bare-label reply,** which the 4B rarely writes (1.7% of the pilot's A replies). Its margin may not measure the 4B's uncertainty about the label it writes after an explanation.
- **K-prefix uses the model's own explanation** up to the label. It is not a pre-answer signal and is descriptive only.
  - It is also partial: 260 of 743 units (the first by id; out of memory in the 4B server). Its AUROC and KP-K1 hold for this subset and order only.
- **W is descriptive:** its comparison with M1 was written after M1's result.
- **Two primary decisions,** each on its own, with no correction across them. F has one test; K1 has none.

## Verbatim output [Src]
`experiments/rlm-repro/outputs/csc_analysis.txt` (aggregates only; run keys, labels and texts are not printed):
```
Checker strength and confidence (family "checker strength and confidence"): offline, no root; the answer level is the errors-only upper bound, not an end-to-end score; K1 uses a gold checker.
units 747; answer-level runs 50, of which differ from gold 32; budget 3066 checks; GO needs net fixed runs >= 14

## F: strong checker (primary decision 1)
gate F (every request answered, parse rate >= 80%): listed 3735, answered 3735, parsable 3201 (85.7%); passed (1 = yes) 1
F served model(s): qwen2.5-32b-instruct-awq
F: label level (descriptive) {"acc_checked_pct": 81.5, "acc_orig_pct": 75.6, "break_rate_pct": 6.7, "breaks": 38, "checked_correct": 609, "checked_equals_orig_wrong": 93, "checked_none": 26, "checked_plurality": 718, "checked_tie": 3, "fix_rate_pct": 45.1, "fixes": 82, "mcnemar_p_descriptive": 7.3e-05, "orig_correct": 565, "orig_parsable_wrong": 178, "orig_wrong": 182, "p_reply_wrong_given_orig_correct_pct": 6.1, "p_reply_wrong_given_orig_wrong_pct": 51.0, "replies": 3735, "replies_repeating_orig_wrong_label_pct": 48.0, "replies_unparsable": 534, "replies_unparsable_pct": 14.3, "units": 747}
F: accuracy of the checked labels 81.5% (>= 90.0%: no); accuracy of F's unique plurality where it exists 587 of 718 (81.8%) (descriptive)
F: answer level fixed 5, broken 3, net 2 of 50 runs; important errors corrected 934, introduced 344
F: exact two-sided binomial test of fixed against broken p = 0.726562 (level 0.05, no Holm)
F: DECISION STOP (answer-level net fixed runs 2 < 14)

## K: confidence of the sub-model (gate, then primary decision 2: K1)
gate K (scoring sanity check passed, every K request answered with 6 finite scores, no prefix failure): sanity 1; listed 747, answered 747, errors 0 (prefix failures 0); passed (1 = yes) 1
K (descriptive, no threshold): top label equal to the original label 605 of 743 (81.4%); K scores a bare-label reply, which the 4B rarely writes (65 of the pilot's 3,735 A replies (1.7%) were exactly a label), so this agreement is not expected to be high
K (descriptive): units 747, original label correct 565; AUROC of the confidence margin for 'original label correct' 0.655; AUROC of K's probability of the original label (units 743) 0.671; K's top label equal to gold 500 of 747 (66.9%)
K1: at the budget: checks 3066, fixed 10, broken 1, net 9; checks to reach net 14 on the full order: 4671
K1: by kind at the budget: argmax runs touched 2, checks 6, fixed 1, broken 0; argmin runs touched 3, checks 314, fixed 3, broken 0; compare_two runs touched 29, checks 1064, fixed 6, broken 1; count_one runs touched 16, checks 1682, fixed 0, broken 0
K1: curve (checks:fixed/broken) 500:1/0 1000:5/1 1500:5/1 2000:8/1 2500:9/1 2944:9/1 3000:9/1 3066:10/1 4000:12/1 5000:15/1 6000:17/1 7000:18/1 8000:18/1 9000:26/1
K1 against the controls at 3066 checks (descriptive): R fixed 5, broken 1; W (draw 0) runs 22, checks 2971, fixed 14
K1: DECISION STOP (primary decision 2; net 9 < 14 with 3066 <= 3066 checks)
K2 (descriptive, no decision; whole runs by observed margin, then K's expected error rate): runs checked 15, checks 2791, fixed 9, broken 0, net 9; checks to reach net 14: 4300
K2: by kind at the budget: argmax runs 0, checks 0, fixed 0; argmin runs 0, checks 0, fixed 0; compare_two runs 6, checks 65, fixed 1; count_one runs 9, checks 2726, fixed 8

## K-prefix (descriptive only, no decision): scored at the cut of the designated sample's own reply
KP: listed 743 rows; scored 260 units; errors 483 (prefix failures 0)
KP: units 260, original label correct 196; AUROC of the margin 0.789; AUROC of p(original label) (units 260) 0.789; top label equal to the original label 259 of 260
KP-K1 (K1's order with the K-prefix margin; questions without a K-prefix score last): at the budget checks 3066, fixed 2, broken 0, net 2; checks to reach net 14: 6902
KP-K1: curve (checks:fixed/broken) 500:1/0 1000:1/0 1500:2/0 2000:2/0 2500:2/0 2944:2/0 3000:2/0 3066:2/0 4000:5/0 5000:7/0 6000:10/0 7000:14/0 8000:16/0 9000:25/0

## Controls (descriptive, no decision)
at 2944 checks: W draw 0 runs 21, checks 2597, fixed 14; W over 1000 draws net mean 9.94, 5th / 50th / 95th percentile 6 / 10 / 14, share with net >= 14 0.065, share with net >= 17 (M1's net) 0.005; R fixed 5, broken 1
at 3066 checks: W draw 0 runs 22, checks 2971, fixed 14; W over 1000 draws net mean 10.28, 5th / 50th / 95th percentile 7 / 10 / 14, share with net >= 14 0.085, share with net >= 17 (M1's net) 0.006; R fixed 5, broken 1
O (gold-chosen reference): checks to fix 14 runs 48; to fix all 32 989

Limits: errors-only upper bound (assumes the root aggregates exactly); 50 runs from 36 tasks over 2 context windows; the confidence is computed on the designated prompt, not on each run's prompt; post hoc motivation (after the G and M1 results); F is a 4-bit quantized model of the Qwen line, like the sub-model (another generation and size), with the repetition penalty 1.05 of its generation config; two primary decisions (F and K1), each reported on its own; K1 uses a gold checker; K-prefix uses the model's own explanation, so it is not a signal available before the model answers.
```

## Run of the analysis [Src]
- **Command:** the registered command (`docs/gap1-go-stop-rules.md`, "Commands"), with `--env`, run once at 2026-11-24 12:17:01 +07; exit 0; stderr empty. Files: `outputs/csc_analysis.txt`, with `.stdout` (identical), `.stderr`, `.exit` and `.when`.
- **Checked before the run:**
  - `tools/csc_analysis.py` sha256 equals the registered `2ced7123…`;
  - the six pinned tools equal their registered values, and `tools/csc_units.json` equals `22715ef3…`;
  - the 19 OOLONG shards in the scratch folder match `tools/oolong_inventory.json` (size and sha256).
- **Self-checks (passed):**
  - the rebuilt spec sha256 equals the registered one;
  - every reply and score row has a key in the spec, with no duplicates;
  - the recorded errors-only counts, the pilot's G results and M1 (26 runs, 2,944 checks, 17 fixed, 0 broken) are reproduced;
  - the output scan found no label name and no question.

## Data rules
The kernel output (replies, scores, logs) stays in `outputs/labelcheck/csc/`, which is git-ignored. The spec and the built kernel hold dataset text and are never committed. Before the analysis, the output was checked by counts and status only. The analysis output holds aggregates only and was scanned for label names and questions. No dataset text, gold label, label name, question or model response is committed.
