# Window replication at 16K on four other datasets (Kaggle version 15, 2026-11-03)

**Status: T1 NOT DETECTED, T2 NOT DETECTED (family "window replication"); G3 passed; window-level secondary: neither test rejected.** On 8 new context windows (app_reviews, formality, negation, yahoo; test split; 16K), 40 tasks × 4 seeds:
- **T1 = L − P:** **+6.2 points** (14 tasks up, 10 down, 16 tied), exact two-sided p = **0.377799**.
- **T2 = d1 − L:** **+4.4 points** (11 up, 4 down, 25 tied), exact two-sided p = **0.118469**.
- **Holm over {T1, T2}:** nothing rejected.
- **G3:** 13 tasks have a completed sub-call in ≥ 2 of 4 seeds (threshold 5), so the test passed.
- **Window level:** L − P has p = 0.5625, with 3 of 8 windows of the 16K sign. d1 − L has p = 0.28125, with 1 of 8 windows of the 16K sign.

[Src] `outputs/wrep_analysis.txt`

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. All depth-1 runs below have every depth-1 patch on.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).
- **Absolute scores of this experiment are not comparable with the earlier trec_coarse runs, because the root instruction differs; only the within-experiment contrasts (T1, T2 and the window-level secondary) are interpreted** (approval of 2026-11-03, [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Window replication").

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels or label names, model responses or prompts from the dataset appear here. Windows are named by dataset and window id, as in the pre-registration; tasks are not listed. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design and session
- **Pre-registration [Src]:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Window replication (family "window replication")". It was proposed in commit `eebcffa`, the pre-registration time, and APPROVED without changes by the project lead in commit `8041b6b` (2026-11-03; mentor review pending). No window-replication run precedes either commit. The expected directions were known in advance, because the two contrasts are those of G2 and Step A at 16K.
- **Selection [Src]:** `tools/window_pick.py` (rule fixed before the draw) chose 4 of 9 eligible datasets with 2 windows each and 5 tasks per window: 40 tasks (COMPARISON 14, LABEL 9, NUMERIC 11, USER 6). The ids are in `tools/window_pick.json`.
- **Design [Src]:**
  - Model and data: Qwen3-4B-Instruct-2507 at `cdbee75…`; dataset revision `81d2f8d9…`.
  - Arms, run back to back per task and seed: **P** (depth 0, paper-style prompt), **L** (depth 0, library prompt, sub-calls blocked) and **d1** (depth 1, library prompt, all patches). Seeds 1–4, so 480 runs.
  - Settings: 20,000-character cut, 12 turns, 900 s per task, `--max-model-len 32768`.
  - Root instruction: dataset-neutral, the same for all three arms.
  - Scorer: the upstream scorer, unchanged.
- **Session [Src]:**
  - Push and run: pushed 2026-11-03 07:18:20 +07 (`kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 41400`) as `bnnguynhu/rlm-feasibility` **version 15**, with runner sha256 prefix `b306e293f7301e47`. The status was COMPLETE.
  - Timing (`outputs/wrep/env.json`): started 2026-11-03 00:18:23 UTC, finished 07:39:32 UTC, **26,469.5 s** in total.
  - Setup (`outputs/wrep/timings.json`): install 69.2 s, model download 36.2 s, vLLM start 115.0 s, sanity check 1.1 s.
  - Worker: 26,243.2 s against a deadline of 40,877.9 s. No model error.
  - Data (`outputs/wrep/wrep/data_versions.json`, `outputs/wrep/wrep/worker.log`): all 4 shard sha256 matched the expected values. Label-set sizes: app_reviews 2, formality 2, negation 2, yahoo 10.
  - Cost: `kaggle quota` went from 11.17 to 18.52 GPU-h, so the session used **7.35 GPU-h**. The pre-registered estimate was 8.85 (resampled p50 8.81, p99 10.67; cap 11.5).
  - Mean time per run: P 51.6 s, L 55.1 s, d1 57.3 s.
- **Completeness [Src]:**
  - 480 / 480 rows, 480 distinct run ids, equal to the expected ids and in the pre-registered order.
  - All `ok`: 0 `skipped_budget`, 0 duplicates, 0 unparsable lines.
  - 160 rows per arm, 40 per seed per arm, 4 per task per arm.
  - 480 trajectory folders, one per run id.
  - No re-run session was needed, so `--after-rerun` was not used.
- **Analysis [Src]:** `tools/wrep_analysis.py` (sha256 prefix `fc9376a78ac9870c`) was run **once, unchanged**, with the pre-registered command and the four sha256-checked local test shards. Exit code 0; output `outputs/wrep_analysis.txt` (sha256 prefix `0e54f50e713f0491`).
  - It reuses `stepa_analysis.py` (`8f9993b9696bb75b`), `strategy_analysis.py` (`aef765f4dde34702`) and `coverage_analysis.py` (`9782f597dddf13bf`), all unchanged since `eebcffa`.
  - Independent recomputation from the raw rows (score = 1, first copy per run id; scratch script) agrees exactly: the three arms' fully-correct values, T1, T2, d1 − P (effects, up / down / tied, exact p) and all 8 window means.

## Confirmatory results (family "window replication") [Src]
Fully correct, seed-averaged per task, points. Exact two-sided paired sign-flip test with the task as the unit. The mean score is a secondary outcome (Monte Carlo, 200,000 flips, seed 20261026). Fully correct per seed (of 40): P 15 / 18 / 13 / 14; L 14 / 19 / 19 / 18; d1 16 / 21 / 20 / 20.

| Test | Arms (points) | Effect | Up / down / tied | Exact p | Holm | Mean score effect, p |
|---|---|---|---|---|---|---|
| **T1 = L − P** | P 37.5, L 43.8 | **+6.2** | 14 / 10 / 16 | **0.377799** | not rejected (tested at α 0.05 only if T2 is rejected) | +6.9, 0.292869 |
| **T2 = d1 − L** | L 43.8, d1 48.1 | **+4.4** | 11 / 4 / 25 | **0.118469** | not rejected (smaller p, α 0.025) | +4.6, 0.049165 |

**G3 [Src]:** 13 of 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 d1 seeds (threshold 5), so G3 **passed**. The script prints "recursion effect" for this line. That is the name of the reading that applies to T2 once G3 passes; it does not mean that a recursion effect was found.

**Pre-registered outcomes, in the rule's own words [Src]:**
- **T1, not detected:** "no prompt effect ≥ the MDE detected on these windows. G2 is not replicated at this power, and an effect below the MDE may exist."
- **T2 with G3 passed, not detected:** "as in Step A, no recursion effect ≥ the MDE detected on these windows."
- **MDE caveat (as pre-registered):** about 13 points at 40 × 4 if the noise equals trec_coarse 16K depth-0 noise ([power-mde-16k.md](power-mde-16k.md)). The noise and base rates on these datasets are unknown, and depth-1 noise is unverified. Not detected ≠ no effect.
- **Task level vs. window level:** the pre-registered reading covers a task-level detection. There is none, so it does not apply.
- **Mean score of T2:** its Monte Carlo p is 0.049165. The pre-registration attaches no decision or reading to the mean-score secondary; the family's decision uses fully correct only. It is reported, not interpreted.

## Pre-registered secondary: window level [Src]
The window is the unit: the mean over its 5 tasks of the seed-averaged fully-correct difference. Exact two-sided sign-flip test over the 8 window means (256 patterns). Holm over the two window-level tests. Sign agreement is counted against the 16K results (L − P +16.9, positive; d1 − L −3.8, negative).

| Contrast | Windows | Mean of window means | Exact p | Holm | Same sign as 16K | Opposite | Zero |
|---|---|---|---|---|---|---|---|
| L − P | 8 | +6.2 | 0.5625 | not rejected (α 0.05) | 3 (+) | 3 | 2 |
| d1 − L | 8 | +4.4 | 0.28125 | not rejected (α 0.025) | 1 (−) | 5 | 2 |

For reference, the pre-registration states that, with no zero windows and a symmetric null, ≥ 7 of 8 windows of one given sign has probability 9/256 = 0.035; the counts above are descriptive.

Per window: fully correct, seed-averaged, points; mean-score differences in parentheses. All windows have 5 complete tasks.

| Window | P | L | d1 | L − P | d1 − L |
|---|---|---|---|---|---|
| app_reviews/w90012 | 45.0 | 45.0 | 50.0 | 0.0 (+1.2) | +5.0 (+7.7) |
| app_reviews/w90013 | 20.0 | 50.0 | 50.0 | +30.0 (+32.2) | 0.0 (0.0) |
| formality/w60012 | 55.0 | 55.0 | 55.0 | 0.0 (0.0) | 0.0 (+1.6) |
| formality/w60013 | 10.0 | 60.0 | 65.0 | +50.0 (+53.0) | +5.0 (+2.0) |
| negation/w40012 | 40.0 | 20.0 | 25.0 | −20.0 (−22.8) | +5.0 (+5.0) |
| negation/w40013 | 30.0 | 45.0 | 35.0 | +15.0 (+16.4) | −10.0 (−9.5) |
| yahoo/w50012 | 55.0 | 40.0 | 50.0 | −15.0 (−15.0) | +10.0 (+10.0) |
| yahoo/w50013 | 45.0 | 35.0 | 55.0 | −10.0 (−10.0) | +20.0 (+20.0) |

## Exploratory (no confirmatory claim; uncorrected) [Src]
**Per dataset** (10 tasks each). Fully correct in points; each contrast cell gives the effect, up / down / tied, the exact p and the mean-score effect.

| Dataset | P | L | d1 | L − P | d1 − L |
|---|---|---|---|---|---|
| app_reviews | 32.5 | 47.5 | 50.0 | +15.0, 4 / 2 / 4, p 0.40625; MS +16.7 | +2.5, 2 / 1 / 7, p 1.0; MS +3.9 |
| formality | 32.5 | 57.5 | 60.0 | +25.0, 5 / 1 / 4, p 0.09375; MS +26.5 | +2.5, 1 / 0 / 9, p 1.0; MS +1.8 |
| negation | 35.0 | 32.5 | 30.0 | −2.5, 2 / 2 / 6, p 1.0; MS −3.2 | −2.5, 1 / 2 / 7, p 1.0; MS −2.2 |
| yahoo | 50.0 | 37.5 | 52.5 | −12.5, 3 / 5 / 2, p 0.445312; MS −12.5 | +15.0, 7 / 1 / 2, p 0.070312; MS +15.0 |

**d1 − P** (40 tasks): +10.6 points, 16 / 9 / 15, exact p = 0.150685; mean score +11.5.

**Process per arm** (160 runs each; 0 runs not `ok`, 0 timeouts, 0 event-loop tracebacks removed or kept):

| Arm | Mean turns | Out of turns | Mean characters printed per turn | Mean / max s per run | Sub-calls attempted / completed / failed / blocked | Runs with a completed sub-call |
|---|---|---|---|---|---|---|
| P | 7.26 | 20 | 542.0 | 51.6 / 252.7 | 0 / 0 / 0 / 0 | 0 |
| L | 4.39 | 2 | 1,032.5 | 55.1 / 515.0 | 7,681 / 0 / 0 / 7,681 | 0 |
| d1 | 4.42 | 3 | 1,136.6 | 57.3 / 513.0 | 6,150 / 6,150 / 0 / 0 | 45 |

**Scorer sensitivity:** 1 LABEL task has a gold label that is a substring of another label of its dataset. Without it (39 tasks):
- T1: +6.4 points, 14 / 10 / 15, exact p = 0.377799; mean score +7.1.
- T2: +4.5 points, 11 / 4 / 24, exact p = 0.118469; mean score +4.7.

**Sub-call label accuracy at depth 1:**
- Which sub-calls count: completed sub-calls whose prompt contains exactly one context question with a gold label.
- Scoring: replies are parsed to the dataset's label set; accuracy is computed among parsable replies.
- Coverage: 0 d1 runs lack a trajectory.

| Group | Single-question sub-calls with gold | Parsable | Correct | Parsable % | Accuracy % among parsable | d1 runs with such a sub-call |
|---|---|---|---|---|---|---|
| app_reviews | 558 | 550 | 533 | 98.6 | 96.9 | 5 |
| formality | 1,166 | 1,166 | 1,081 | 100.0 | 92.7 | 9 |
| negation | 358 | 357 | 254 | 99.7 | 71.1 | 3 |
| yahoo | 3,707 | 3,683 | 2,493 | 99.4 | 67.7 | 16 |
| app_reviews/w90012 | 493 | 485 | 471 | 98.4 | 97.1 | 3 |
| app_reviews/w90013 | 65 | 65 | 62 | 100.0 | 95.4 | 2 |
| formality/w60012 | 1,140 | 1,140 | 1,056 | 100.0 | 92.6 | 5 |
| formality/w60013 | 26 | 26 | 25 | 100.0 | 96.2 | 4 |
| negation/w40012 | 357 | 357 | 254 | 100.0 | 71.1 | 2 |
| negation/w40013 | 1 | 0 | 0 | 0.0 | — | 1 |
| yahoo/w50012 | 2,009 | 2,000 | 1,152 | 99.6 | 57.6 | 8 |
| yahoo/w50013 | 1,698 | 1,683 | 1,341 | 99.1 | 79.7 | 8 |
| **all** | **5,789** | **5,756** | **4,361** | **99.4** | **75.8** | **33** |

**Association of window accuracy with the window d1 − L:**
- Windows used: 7 windows with ≥ 1 parsable reply; negation/w40013 has none.
- Spearman ρ = −0.43, exact permutation p = 0.3524.
- With 7 windows this is descriptive, as pre-registered.

## What the result allows [Src]/[Syn]
- [Src] Neither confirmatory contrast was detected at the task level (Holm, nothing rejected), and neither window-level test was rejected. G3 passed.
- [Syn] The rule's readings apply as stated above. G2's prompt effect (+16.9 at 16K, trec_coarse) is not replicated at this power on these 8 windows. No recursion effect of at least the MDE was detected here, as in Step A. Both statements leave room for effects below the MDE.
- [Syn] Per the approval note, absolute scores are not compared with the trec_coarse runs.
- [OQ] Further questions are left to the project lead and the mentor, as no further test is pre-registered:
  - why the sign of the window means varies;
  - whether per-dataset differences are real;
  - what the exploratory per-dataset estimates mean.

## Limits [Src]/[Syn]
From the pre-registration:
- One model (Qwen3-4B), one length (16K), one read budget.
- 4 datasets from one benchmark, all from the test split.
- The datasets differ from trec_coarse in label count, instance count, answer-type mix and root-prompt wording, so a difference from the 16K result cannot be attributed to any one of them.
- Tasks within a window share one context, so the task-level test treats correlated tasks as independent. The window-level secondary has only 8 units of 5 tasks each.
- The scorer issues found (1 LABEL task with a substring collision; 3 two-word COMPARISON golds) are reported, not fixed.

## Cost [Src]
- This session: **7.35 GPU-h**.
- Gap 1 GPU-h since 2026-10-26: 36.77 + 7.35 = **44.12**.
- Project total: 41.66 + 7.35 = **49.01**.
- Week ending 2026-11-07: 18.52 of 30.00 GPU-h used, 11.48 left (`kaggle quota`, 2026-11-05).
- STOP RULE criterion 2 does not apply (G2 detected; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), STOP RULE, PROPOSED).

## Analysis output (verbatim)
`outputs/wrep_analysis.txt`, as printed by the pre-registered command (aggregates, window ids and dataset names only):

```text
runs missing per arm {'P': 0, 'L': 0, 'd1': 0}; complete tasks 40 of 40; rows of tasks outside the pick: 0
{
 "runs_missing_per_arm": {
  "P": 0,
  "L": 0,
  "d1": 0
 },
 "tasks_complete": 40,
 "tasks_incomplete": [],
 "duplicate_runs_ignored": {
  "P": 0,
  "L": 0,
  "d1": 0
 },
 "after_rerun": false,
 "fully_correct_points_seed_averaged": {
  "P": 37.5,
  "L": 43.8,
  "d1": 48.1
 },
 "fully_correct_per_seed": {
  "P": {
   "1": 15,
   "2": 18,
   "3": 13,
   "4": 14
  },
  "L": {
   "1": 14,
   "2": 19,
   "3": 19,
   "4": 18
  },
  "d1": {
   "1": 16,
   "2": 21,
   "3": 20,
   "4": 20
  }
 },
 "confirmatory_T1_L_minus_P": {
  "effect_fc_points": 6.2,
  "tasks_up": 14,
  "tasks_down": 10,
  "tasks_tied": 16,
  "p_exact": 0.377799,
  "effect_mean_score_points": 6.9,
  "p_mean_score_monte_carlo": 0.292869
 },
 "confirmatory_T2_d1_minus_L": {
  "effect_fc_points": 4.4,
  "tasks_up": 11,
  "tasks_down": 4,
  "tasks_tied": 25,
  "p_exact": 0.118469,
  "effect_mean_score_points": 4.6,
  "p_mean_score_monte_carlo": 0.049165
 },
 "holm_family_window_replication": {
  "d1 - L": {
   "p": 0.118469,
   "alpha": 0.025,
   "rejected": false
  },
  "L - P": {
   "p": 0.377799,
   "alpha": 0.05,
   "rejected": false
  }
 },
 "G3": {
  "tasks_with_completed_subcall_in_ge_2_of_4_seeds": 13,
  "threshold": 5,
  "passed": true,
  "reading_of_T2": "recursion effect"
 },
 "secondary_window_level": {
  "tests": {
   "L - P": {
    "windows": 8,
    "mean_of_window_means_points": 6.2,
    "p_exact_windows": 0.5625,
    "windows_same_sign_as_16k": 3,
    "windows_opposite_sign": 3,
    "windows_zero": 2,
    "sign_16k": "+"
   },
   "d1 - L": {
    "windows": 8,
    "mean_of_window_means_points": 4.4,
    "p_exact_windows": 0.28125,
    "windows_same_sign_as_16k": 1,
    "windows_opposite_sign": 5,
    "windows_zero": 2,
    "sign_16k": "-"
   }
  },
  "holm_over_the_two_window_tests": {
   "d1 - L": {
    "p": 0.28125,
    "alpha": 0.025,
    "rejected": false
   },
   "L - P": {
    "p": 0.5625,
    "alpha": 0.05,
    "rejected": false
   }
  },
  "windows": [
   {
    "window": "app_reviews/w90012",
    "dataset": "app_reviews",
    "tasks_complete": 5,
    "P_fc_points": 45.0,
    "L_fc_points": 45.0,
    "d1_fc_points": 50.0,
    "L - P fc_points": 0.0,
    "L - P mean_score_points": 1.2,
    "d1 - L fc_points": 5.0,
    "d1 - L mean_score_points": 7.7
   },
   {
    "window": "app_reviews/w90013",
    "dataset": "app_reviews",
    "tasks_complete": 5,
    "P_fc_points": 20.0,
    "L_fc_points": 50.0,
    "d1_fc_points": 50.0,
    "L - P fc_points": 30.0,
    "L - P mean_score_points": 32.2,
    "d1 - L fc_points": 0.0,
    "d1 - L mean_score_points": 0.0
   },
   {
    "window": "formality/w60012",
    "dataset": "formality",
    "tasks_complete": 5,
    "P_fc_points": 55.0,
    "L_fc_points": 55.0,
    "d1_fc_points": 55.0,
    "L - P fc_points": 0.0,
    "L - P mean_score_points": 0.0,
    "d1 - L fc_points": 0.0,
    "d1 - L mean_score_points": 1.6
   },
   {
    "window": "formality/w60013",
    "dataset": "formality",
    "tasks_complete": 5,
    "P_fc_points": 10.0,
    "L_fc_points": 60.0,
    "d1_fc_points": 65.0,
    "L - P fc_points": 50.0,
    "L - P mean_score_points": 53.0,
    "d1 - L fc_points": 5.0,
    "d1 - L mean_score_points": 2.0
   },
   {
    "window": "negation/w40012",
    "dataset": "negation",
    "tasks_complete": 5,
    "P_fc_points": 40.0,
    "L_fc_points": 20.0,
    "d1_fc_points": 25.0,
    "L - P fc_points": -20.0,
    "L - P mean_score_points": -22.8,
    "d1 - L fc_points": 5.0,
    "d1 - L mean_score_points": 5.0
   },
   {
    "window": "negation/w40013",
    "dataset": "negation",
    "tasks_complete": 5,
    "P_fc_points": 30.0,
    "L_fc_points": 45.0,
    "d1_fc_points": 35.0,
    "L - P fc_points": 15.0,
    "L - P mean_score_points": 16.4,
    "d1 - L fc_points": -10.0,
    "d1 - L mean_score_points": -9.5
   },
   {
    "window": "yahoo/w50012",
    "dataset": "yahoo",
    "tasks_complete": 5,
    "P_fc_points": 55.0,
    "L_fc_points": 40.0,
    "d1_fc_points": 50.0,
    "L - P fc_points": -15.0,
    "L - P mean_score_points": -15.0,
    "d1 - L fc_points": 10.0,
    "d1 - L mean_score_points": 10.0
   },
   {
    "window": "yahoo/w50013",
    "dataset": "yahoo",
    "tasks_complete": 5,
    "P_fc_points": 45.0,
    "L_fc_points": 35.0,
    "d1_fc_points": 55.0,
    "L - P fc_points": -10.0,
    "L - P mean_score_points": -10.0,
    "d1 - L fc_points": 20.0,
    "d1 - L mean_score_points": 20.0
   }
  ]
 },
 "mde_caveat": "MDE caveat: depth-1 noise is unknown (no reliable earlier depth-1 data); if it equals depth-0 noise, the model-based MDE at 40 tasks x 4 seeds is ~13 points (results/power-mde-16k.md). A non-significant result means \"no effect >= the MDE detected\", not \"no effect\".",
 "exploratory": {
  "per_dataset": {
   "app_reviews": {
    "tasks": 10,
    "P": 32.5,
    "L": 47.5,
    "d1": 50.0,
    "L - P": {
     "effect_fc_points": 15.0,
     "tasks_up": 4,
     "tasks_down": 2,
     "tasks_tied": 4,
     "p_exact": 0.40625,
     "effect_mean_score_points": 16.7
    },
    "d1 - L": {
     "effect_fc_points": 2.5,
     "tasks_up": 2,
     "tasks_down": 1,
     "tasks_tied": 7,
     "p_exact": 1.0,
     "effect_mean_score_points": 3.9
    }
   },
   "formality": {
    "tasks": 10,
    "P": 32.5,
    "L": 57.5,
    "d1": 60.0,
    "L - P": {
     "effect_fc_points": 25.0,
     "tasks_up": 5,
     "tasks_down": 1,
     "tasks_tied": 4,
     "p_exact": 0.09375,
     "effect_mean_score_points": 26.5
    },
    "d1 - L": {
     "effect_fc_points": 2.5,
     "tasks_up": 1,
     "tasks_down": 0,
     "tasks_tied": 9,
     "p_exact": 1.0,
     "effect_mean_score_points": 1.8
    }
   },
   "negation": {
    "tasks": 10,
    "P": 35.0,
    "L": 32.5,
    "d1": 30.0,
    "L - P": {
     "effect_fc_points": -2.5,
     "tasks_up": 2,
     "tasks_down": 2,
     "tasks_tied": 6,
     "p_exact": 1.0,
     "effect_mean_score_points": -3.2
    },
    "d1 - L": {
     "effect_fc_points": -2.5,
     "tasks_up": 1,
     "tasks_down": 2,
     "tasks_tied": 7,
     "p_exact": 1.0,
     "effect_mean_score_points": -2.2
    }
   },
   "yahoo": {
    "tasks": 10,
    "P": 50.0,
    "L": 37.5,
    "d1": 52.5,
    "L - P": {
     "effect_fc_points": -12.5,
     "tasks_up": 3,
     "tasks_down": 5,
     "tasks_tied": 2,
     "p_exact": 0.445312,
     "effect_mean_score_points": -12.5
    },
    "d1 - L": {
     "effect_fc_points": 15.0,
     "tasks_up": 7,
     "tasks_down": 1,
     "tasks_tied": 2,
     "p_exact": 0.070312,
     "effect_mean_score_points": 15.0
    }
   }
  },
  "d1 - P": {
   "effect_fc_points": 10.6,
   "tasks_up": 16,
   "tasks_down": 9,
   "tasks_tied": 15,
   "p_exact": 0.150685,
   "effect_mean_score_points": 11.5
  },
  "process_P": {
   "runs": 160,
   "status_not_ok": 0,
   "mean_turns": 7.26,
   "timeouts": 0,
   "ran_out_of_turns": 20,
   "mean_chars_printed_per_turn": 542.0,
   "mean_secs_per_run": 51.6,
   "max_secs_per_run": 252.7,
   "subcalls_attempted": 0,
   "subcalls_completed": 0,
   "subcalls_failed": 0,
   "subcalls_blocked": 0,
   "runs_with_completed_subcall": 0,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "process_L": {
   "runs": 160,
   "status_not_ok": 0,
   "mean_turns": 4.39,
   "timeouts": 0,
   "ran_out_of_turns": 2,
   "mean_chars_printed_per_turn": 1032.5,
   "mean_secs_per_run": 55.1,
   "max_secs_per_run": 515.0,
   "subcalls_attempted": 7681,
   "subcalls_completed": 0,
   "subcalls_failed": 0,
   "subcalls_blocked": 7681,
   "runs_with_completed_subcall": 0,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "process_d1": {
   "runs": 160,
   "status_not_ok": 0,
   "mean_turns": 4.42,
   "timeouts": 0,
   "ran_out_of_turns": 3,
   "mean_chars_printed_per_turn": 1136.6,
   "mean_secs_per_run": 57.3,
   "max_secs_per_run": 513.0,
   "subcalls_attempted": 6150,
   "subcalls_completed": 6150,
   "subcalls_failed": 0,
   "subcalls_blocked": 0,
   "runs_with_completed_subcall": 45,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "scorer_sensitivity_without_label_substring_collisions": {
   "label_tasks_with_substring_collision": 1,
   "tasks_used": 39,
   "L - P": {
    "effect_fc_points": 6.4,
    "tasks_up": 14,
    "tasks_down": 10,
    "tasks_tied": 15,
    "p_exact": 0.377799,
    "effect_mean_score_points": 7.1
   },
   "d1 - L": {
    "effect_fc_points": 4.5,
    "tasks_up": 11,
    "tasks_down": 4,
    "tasks_tied": 24,
    "p_exact": 0.118469,
    "effect_mean_score_points": 4.7
   }
  },
  "subcall_label_accuracy_d1": {
   "label_set_sizes": {
    "app_reviews": 2,
    "formality": 2,
    "negation": 2,
    "yahoo": 10
   },
   "per_dataset": {
    "app_reviews": {
     "single_question_subcalls_with_gold": 558,
     "parsable": 550,
     "correct": 533,
     "parsable_pct": 98.6,
     "accuracy_pct_among_parsable": 96.9,
     "d1_runs_with_single_question_subcall": 5,
     "d1_runs_without_trajectory": 0
    },
    "formality": {
     "single_question_subcalls_with_gold": 1166,
     "parsable": 1166,
     "correct": 1081,
     "parsable_pct": 100.0,
     "accuracy_pct_among_parsable": 92.7,
     "d1_runs_with_single_question_subcall": 9,
     "d1_runs_without_trajectory": 0
    },
    "negation": {
     "single_question_subcalls_with_gold": 358,
     "parsable": 357,
     "correct": 254,
     "parsable_pct": 99.7,
     "accuracy_pct_among_parsable": 71.1,
     "d1_runs_with_single_question_subcall": 3,
     "d1_runs_without_trajectory": 0
    },
    "yahoo": {
     "single_question_subcalls_with_gold": 3707,
     "parsable": 3683,
     "correct": 2493,
     "parsable_pct": 99.4,
     "accuracy_pct_among_parsable": 67.7,
     "d1_runs_with_single_question_subcall": 16,
     "d1_runs_without_trajectory": 0
    }
   },
   "per_window": {
    "app_reviews/w90012": {
     "single_question_subcalls_with_gold": 493,
     "parsable": 485,
     "correct": 471,
     "parsable_pct": 98.4,
     "accuracy_pct_among_parsable": 97.1,
     "d1_runs_with_single_question_subcall": 3,
     "d1_runs_without_trajectory": 0
    },
    "app_reviews/w90013": {
     "single_question_subcalls_with_gold": 65,
     "parsable": 65,
     "correct": 62,
     "parsable_pct": 100.0,
     "accuracy_pct_among_parsable": 95.4,
     "d1_runs_with_single_question_subcall": 2,
     "d1_runs_without_trajectory": 0
    },
    "formality/w60012": {
     "single_question_subcalls_with_gold": 1140,
     "parsable": 1140,
     "correct": 1056,
     "parsable_pct": 100.0,
     "accuracy_pct_among_parsable": 92.6,
     "d1_runs_with_single_question_subcall": 5,
     "d1_runs_without_trajectory": 0
    },
    "formality/w60013": {
     "single_question_subcalls_with_gold": 26,
     "parsable": 26,
     "correct": 25,
     "parsable_pct": 100.0,
     "accuracy_pct_among_parsable": 96.2,
     "d1_runs_with_single_question_subcall": 4,
     "d1_runs_without_trajectory": 0
    },
    "negation/w40012": {
     "single_question_subcalls_with_gold": 357,
     "parsable": 357,
     "correct": 254,
     "parsable_pct": 100.0,
     "accuracy_pct_among_parsable": 71.1,
     "d1_runs_with_single_question_subcall": 2,
     "d1_runs_without_trajectory": 0
    },
    "negation/w40013": {
     "single_question_subcalls_with_gold": 1,
     "parsable": 0,
     "correct": 0,
     "parsable_pct": 0.0,
     "accuracy_pct_among_parsable": null,
     "d1_runs_with_single_question_subcall": 1,
     "d1_runs_without_trajectory": 0
    },
    "yahoo/w50012": {
     "single_question_subcalls_with_gold": 2009,
     "parsable": 2000,
     "correct": 1152,
     "parsable_pct": 99.6,
     "accuracy_pct_among_parsable": 57.6,
     "d1_runs_with_single_question_subcall": 8,
     "d1_runs_without_trajectory": 0
    },
    "yahoo/w50013": {
     "single_question_subcalls_with_gold": 1698,
     "parsable": 1683,
     "correct": 1341,
     "parsable_pct": 99.1,
     "accuracy_pct_among_parsable": 79.7,
     "d1_runs_with_single_question_subcall": 8,
     "d1_runs_without_trajectory": 0
    }
   },
   "all": {
    "single_question_subcalls_with_gold": 5789,
    "parsable": 5756,
    "correct": 4361,
    "parsable_pct": 99.4,
    "accuracy_pct_among_parsable": 75.8,
    "d1_runs_with_single_question_subcall": 33,
    "d1_runs_without_trajectory": 0
   }
  },
  "association_window_accuracy_vs_window_d1_minus_L": {
   "windows_used": [
    "app_reviews/w90012",
    "app_reviews/w90013",
    "formality/w60012",
    "formality/w60013",
    "negation/w40012",
    "yahoo/w50012",
    "yahoo/w50013"
   ],
   "spearman_rho": -0.43,
   "p_exact_permutation": 0.3524
  }
 }
}

T1 L - P (40 tasks x 4 seeds): +6.2 points, 14 up / 10 down / 16 tied, exact p = 0.377799, Holm alpha 0.05 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); mean score +6.9, p = 0.292869
T2 d1 - L (40 tasks x 4 seeds): +4.4 points, 11 up / 4 down / 25 tied, exact p = 0.118469, Holm alpha 0.025 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); mean score +4.6, p = 0.049165
G3: 13 tasks -> recursion effect
window level L - P: mean of 8 window means +6.2, exact p = 0.5625 (Holm not rejected); 3 same sign as 16K (+), 3 opposite, 2 zero
window level d1 - L: mean of 8 window means +4.4, exact p = 0.2812 (Holm not rejected); 1 same sign as 16K (-), 5 opposite, 2 zero
```
