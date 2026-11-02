# Noisy-oracle dose-response experiment at 16K (Kaggle version 14, 2026-11-02/03)

**Status: primary DETECTED, secondary NOT DETECTED (family "mechanism").** With the reply format fixed to a bare label, lowering the accuracy of single-question sub-call replies from 1 (the version-13 oracle) to q = 0.73 (about the sub-model's) lowered fully correct answers from **50.6** to **41.9** points: oracle − noisy073 = **+8.8 points** (12 tasks up, 0 down, 28 tied), exact two-sided p = **0.000488**; Holm over {oracle test, noisy primary}: both rejected. The secondary, noisy073 − d1 (the bare-label format at roughly matched accuracy), was **+3.8 points**, p = 0.213: **not detected**. Use condition met (18 tasks). Exploratory checks (below) show the same steep step between q = 0.90 and q = 1 with partial credit and in two answer types. This is an upper-bound analysis with gold labels for one sub-call type, not a method. [Src] `outputs/noisy_analysis.txt`, `outputs/noisy_exploratory.txt`

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. All depth-1 runs below have every depth-1 patch on.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels or label names, model responses or prompts from the dataset appear here; tasks are anonymous indices t01–t40 over the 40 option-H tasks, by sorted task id; answer types are the dataset's category names. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design and session
- **Pre-registration [Src]:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Noisy-oracle dose-response experiment (family "mechanism")"; proposed in commit `3a11432` and APPROVED without changes by the project lead (2026-11-02, mentor review pending) before the push; no noisy-oracle run precedes it.
- **Design [Src]:** version 13 (the oracle run: Step A at 16K, Qwen3-4B-Instruct-2507 at `cdbee75…`, depth 1, library prompt, all patches, the 40 option-H tasks × seeds 1–4, 20,000-character cut, 12 turns, `--max-model-len 32768`, dataset revision `81d2f8d9…`, shard sha256 check fatal) with one change: a sub-call prompt with exactly one context question gets the gold label with probability q and otherwise a wrong label, always as a bare label, without calling the sub-model. Conditions q = 0.73 and q = 0.90; q = 1 is version 13. Draws are fixed per (task, seed, question) by sha256, so a repeated question gets the same answer and the correct sets nest across q. Wrong labels follow Step A's empirical confusion pattern (the robustness rule was met; add-one smoothing; `tools/noisy_confusion.json`).
- **Runs (cost-saving rule) [Src]:** per condition the 51 affected Step A runs plus a determinism sample of 10 of the other 109 runs (`tools/noisy_runs.json`); the 99 unlisted runs reuse the Step A rows, allowed only if every sampled run is identical to Step A.
- **Session [Src]:** pushed 2026-11-02 22:55:49 +07 (`--accelerator NvidiaTeslaT4 --timeout 18000`), `bnnguynhu/rlm-feasibility` version 14, runner sha256 prefix `d388b16940b522c2`; COMPLETE; session 6,847.5 s (phase 1 worker 3,351.9 s, phase 2 3,235.5 s); no model error; shard sha256 matched in both phases. `kaggle quota` 9.26 → 11.17 GPU-h: **1.91 GPU-h** (estimate about 2.6, 99th percentile 3.1, cap 5.0). `LOG.md`, "Noisy-oracle experiment run (version 14) and analysed".
- **Completeness [Src]:** per condition 61 / 61 listed runs, all `ok`, arm and run-id suffix `noisy073` / `noisy090`; 0 `skipped_budget`, 0 errors, 0 duplicates. No re-run session was needed.
- **Analysis [Src]:** `tools/noisy_analysis.py` (sha256 prefix `211b7b1cf4660af5`; reuses `stepa_analysis.py`, `8f9993b9696bb75b`, and `oracle_analysis.py`, `511d81fc13d45e27`) run **once, unchanged**, with the pre-registered command, exit 0. The four arms' fully correct values were recomputed independently from the raw rows and agree.

## Determinism check [Src]
Every sampled run of both conditions (10 / 10 each) is identical to the Step A run of the same task and seed at the results level (final response, iterations, attempted sub-calls, score) and at the trajectory level (every root response), and received 0 noisy-oracle replies. The rule is met, so the 99 unlisted runs per condition use the Step A rows and no full 160-run session is needed. Of the 51 affected runs, 17 (q = 0.73) and 19 (q = 0.90) are results-identical to Step A.

## Results [Src]
Fully correct, seed-averaged per task, points; exact two-sided paired sign-flip test with the task as the unit; mean score secondary (Monte Carlo, 200,000 flips).

| Test | Tasks | Arms (points) | Effect | Up / down / tied | Exact p | Mean score effect, p | Decision |
|---|---|---|---|---|---|---|---|
| **Primary (family "mechanism"):** oracle − noisy073 | 40 | noisy073 41.9, oracle 50.6 | **+8.8** | 12 / 0 / 28 | **0.000488** | +9.1, 0.000135 | **rejected** (Holm over {oracle test p 6.1e-05, primary}: oracle at α 0.025, primary at α 0.05) |
| **Secondary** (not part of the family's decision): noisy073 − d1 | 40 | d1 38.1, noisy073 41.9 | +3.8 | 9 / 4 / 27 | 0.213135 | +3.3, 0.176799 | not rejected (Holm over {primary, secondary}) |

The oracle test's p was recomputed from the two files (6.1e-05) and equals the record.

**Use condition [Src]:** 18 tasks have a noisy-oracle reply in ≥ 2 of 4 seeds in the q = 0.73 arm (threshold 5): **met**. Pre-registered readings printed by the script: primary "label accuracy matters at a fixed bare-label format; lowering accuracy from 1 to about the sub-model's level removes a detectable part of the oracle effect"; secondary "no format effect >= the MDE detected at roughly matched accuracy". MDE caveat: about 13 points at 40 tasks × 4 seeds if depth-1 noise equals 16K depth-0 noise ([power-mde-16k.md](power-mde-16k.md)); depth-1 noise is unverified. Not detected ≠ no effect.

**Delivered noise [Src]:**

| Condition | Noisy-oracle replies | Wrong | Wrong share | Without gold | Runs touched |
|---|---|---|---|---|---|
| q = 0.73 | 10,950 | 2,971 | 27.1% | 0 | 51 (the 51 affected runs) |
| q = 0.90 | 11,084 | 1,085 | 9.8% | 0 | 51 (the 51 affected runs) |

For comparison, the sub-model in Step A answered 72.0% of parsable single-question replies correctly (28.0% wrong), with 4.6% unparsable ([mechanism-analysis.md](mechanism-analysis.md)).

## Dose-response [Src]
Fully correct (FC) and mean score (MS, partial credit), points; for the 51 affected runs, % of runs and mean score over runs. The fully correct curve is pre-registered exploratory (`outputs/noisy_analysis.txt`); the mean-score columns are from the post hoc check below.

| Group | d1 (sub-model) FC / MS | q = 0.73 FC / MS | q = 0.90 FC / MS | oracle (q = 1) FC / MS |
|---|---|---|---|---|
| 40 tasks | 38.1 / 40.3 | 41.9 / 43.7 | 43.1 / 45.9 | 50.6 / 52.7 |
| 18 secondary tasks | 26.4 / 26.5 | 33.3 / 33.7 | 36.1 / 38.3 | 50.0 / 50.7 |
| 51 affected runs | 31.4 / 33.7 | 43.1 / 44.3 | 47.1 / 51.3 | 70.6 / 72.7 |

Pairwise steps (exploratory, uncorrected; fully correct, exact p; mean score, Monte Carlo p):

| Step | 40 tasks: FC effect, up / down / tied, p | 40 tasks: MS effect, p | 18 tasks: FC effect, up / down / tied, p | 18 tasks: MS effect, p |
|---|---|---|---|---|
| noisy073 − d1 | +3.8, 9 / 4 / 27, 0.213 | +3.3, 0.177 | +6.9, 7 / 3 / 8, 0.273 | +7.2, 0.095 |
| noisy090 − noisy073 | +1.2, 3 / 2 / 35, 0.75 | +2.3, 0.233 | +2.8, 3 / 2 / 13, 0.75 | +4.6, 0.265 |
| oracle − noisy090 | +7.5, 11 / 1 / 28, 0.0059 | +6.8, 0.0043 | +13.9, 9 / 1 / 8, 0.0195 | +12.4, 0.0193 |

From the pre-registered output also: noisy090 − d1 +5.0 points (8 / 2 / 30, p = 0.076); on the 18 tasks oracle − noisy073 +16.7 (10 / 0 / 8, p = 0.0020).

## Post hoc checks (EXPLORATORY) [Src]
Written after the pre-registered analysis was seen (`tools/noisy_exploratory.py`, output `outputs/noisy_exploratory.txt`); no correction for multiplicity, no confirmatory claim; the confirmatory results above are unchanged.

**(a) Mean score.** Partial credit gives the same shape as fully correct (table above): small steps from d1 to q = 0.73 to q = 0.90, and the largest step from q = 0.90 to q = 1 (+6.8 points over 40 tasks, +12.4 over the 18 tasks, +21.4 over the 51 affected runs).

**(b) By answer type.** Counts and points only. In this output, mean score equals fully correct for COMPARISON, LABEL and USER (their recorded scores are 0 or 1), so partial credit only adds information for NUMERIC.

| Answer type | Tasks (secondary) | Affected runs (tasks) | All runs of the type, FC: d1 / 0.73 / 0.90 / 1 | Affected runs, FC %: d1 / 0.73 / 0.90 / 1 | Affected runs, MS: d1 / 0.73 / 0.90 / 1 | oracle − noisy090 over the type's tasks: FC, up / down / tied, exact p |
|---|---|---|---|---|---|---|
| COMPARISON | 21 (10) | 29 (15) | 47.6 / 50.0 / 53.6 / 60.7 | 48.3 / 55.2 / 65.5 / 86.2 | = FC | +7.1, 5 / 1 / 15, 0.1875 |
| NUMERIC | 12 (6) | 16 (10) | 0.0 / 2.1 / 2.1 / 12.5 | 0.0 / 6.2 / 6.2 / 37.5 | 7.6 / 9.8 / 19.9 / 44.1 | +10.4, 5 / 0 / 7, 0.0625 |
| LABEL | 4 (2) | 6 (4) | 62.5 / 81.2 / 75.0 / 81.2 | 33.3 / 83.3 / 66.7 / 83.3 | = FC | +6.2, 1 / 0 / 3, 1.0 |
| USER | 3 (0) | 0 (0) | 91.7 at every q | — | — | 0.0, 0 / 0 / 3, 1.0 |

oracle − noisy073 over the type's tasks: COMPARISON +10.7 (7 / 0 / 14, p = 0.0156), NUMERIC +10.4 (5 / 0 / 7, p = 0.0625), LABEL 0.0, USER 0.0.

**Reading of the checks [Syn]/[Hyp].** The [Hyp] from the run ("exact-count questions need near-perfect labels") gets partial support, but the pattern is not specific to exact counts:
- NUMERIC tasks (exact counts) score close to 0 fully correct up to q = 0.90 and gain only at q = 1 (affected runs 6.2% → 37.5%). Their partial credit rises gradually (9.8 → 19.9 → 44.1), as expected if a count drifts further from the gold count with more wrong labels. [Src]/[Hyp]
- COMPARISON tasks (which compare label frequencies) also show their largest step between q = 0.90 and q = 1 in the affected runs (65.5% → 86.2%). A comparison can survive a few wrong labels, so its curve is less steep than NUMERIC's. [Src]/[Hyp]
- LABEL (4 tasks, 6 affected runs) is not monotone, and USER has no affected runs. Both groups are too small to read. [Src]
- Every group is small (12 NUMERIC tasks; the smallest possible exact p with 5 non-tied tasks is 0.0625), and the run groups are self-selected. None of this is a test of the hypothesis. [Syn]

## Reading [Syn]
At a fixed bare-label format, accuracy is what matters here. Lowering single-question accuracy from 1 to about the sub-model's level (27.1% wrong) removes most of the oracle's gain (50.6 → 41.9 points, detected). The bare-label format alone, at roughly matched accuracy, does not detectably beat the sub-model's own free-text replies (+3.8, not detected). The dose-response is flat between q = 0.73 and q = 0.90 and steep between q = 0.90 and q = 1. [Hyp] For this aggregation task the per-question strategy pays off only with near-perfect labels. A sub-model at 90% accuracy recovers little of the gain, because most answers aggregate many labels. This does not show that a better sub-model would close the gap in practice, and it says nothing about other sub-call types, models or lengths.

## Limits
- **Independent simulated errors vs. structured real errors.** The noisy oracle draws errors independently per question, with the same q for every gold label, from the sub-model's empirical wrong-label rows. The sub-model's real errors are structured: per-label accuracy is 51.6–91.8%, 4.6% of replies are unparsable, and errors are probably correlated with question difficulty and within runs. So "roughly matched accuracy" at q = 0.73 does not match the error structure, and the secondary may also reflect *which* questions are wrong, not only the format. [Src] `tools/noisy_prepare.py` output; [Syn]
- **Upper-bound analysis.** Gold labels for single-question sub-calls only. Chunk-level, whole-context and paraphrased sub-calls were untouched. Not a method. [Syn]
- **Post hoc motivation.** The experiment was chosen after the oracle result was seen. It was fixed before any noisy-oracle data existed, but its motivation is post hoc. The answer-type and mean-score checks were added after this run's results were seen. [Src] pre-registration "Status"
- **One small model, one length:** Qwen3-4B-Instruct-2507 at 16,384 tokens, 20,000-character cut, 12-turn cap; the sub-model is the root model. [Src]
- **2 context windows.** The 40 tasks are questions over only 2 context windows, so tasks are not fully independent and p-values may be too small. [Hyp]
- **Four dose points, reused rows, self-selected groups.** The curve has four points. The 99 unlisted runs per condition are Step A rows, which rests on the determinism that the 10-run samples confirmed. Whether a run sends single-question sub-calls is the root's own choice. [Src]/[Syn]

## Script output (verbatim)
### Pre-registered analysis
`outputs/noisy_analysis.txt` (sha256 prefix `c082becf6a80b8ea`); aggregates only. Task ids are the anonymous indices.
```
{
 "tasks_complete": 40,
 "tasks_incomplete": [],
 "duplicate_runs_ignored": {
  "stepA": 0,
  "oracle": 0,
  "noisy073": 0,
  "noisy090": 0
 },
 "runs_missing": {
  "noisy073": 0,
  "noisy090": 0
 },
 "reuse": "Step A rows for the 99 runs not listed",
 "determinism_check": {
  "noisy073": {
   "sampled_runs_present": 10,
   "results_identical": 10,
   "trajectory_identical": 10,
   "without_oracle_replies": 10,
   "passed": true
  },
  "noisy090": {
   "sampled_runs_present": 10,
   "results_identical": 10,
   "trajectory_identical": 10,
   "without_oracle_replies": 10,
   "passed": true
  },
  "passed": true
 },
 "fully_correct_points_seed_averaged": {
  "d1 (Step A; sub-model, 72.0% of parsable single-question replies correct)": 38.1,
  "noisy073 (q = 0.73)": 41.9,
  "noisy090 (q = 0.90)": 43.1,
  "oracle (q = 1)": 50.6
 },
 "primary_oracle_minus_noisy073": {
  "effect_fc_points": 8.8,
  "tasks_up": 12,
  "tasks_down": 0,
  "tasks_tied": 28,
  "p_exact": 0.000488,
  "effect_mean_score_points": 9.1,
  "p_mean_score_monte_carlo": 0.000135,
  "tasks_up_ids": [
   "t05",
   "t06",
   "t08",
   "t13",
   "t14",
   "t15",
   "t16",
   "t17",
   "t18",
   "t19",
   "t35",
   "t37"
  ],
  "tasks_down_ids": []
 },
 "oracle_test_p_recomputed": 6.1e-05,
 "oracle_test_p_recorded": 6.1e-05,
 "oracle_test_p_matches_record": true,
 "holm_family_mechanism": {
  "oracle": {
   "p": 6.1e-05,
   "alpha": 0.025,
   "rejected": true
  },
  "noisy_primary": {
   "p": 0.000488,
   "alpha": 0.05,
   "rejected": true
  }
 },
 "secondary_noisy073_minus_d1": {
  "effect_fc_points": 3.8,
  "tasks_up": 9,
  "tasks_down": 4,
  "tasks_tied": 27,
  "p_exact": 0.213135,
  "effect_mean_score_points": 3.3,
  "p_mean_score_monte_carlo": 0.176799,
  "holm_over_primary_and_secondary": {
   "primary": {
    "p": 0.000488,
    "alpha": 0.025,
    "rejected": true
   },
   "secondary": {
    "p": 0.213135,
    "alpha": 0.05,
    "rejected": false
   }
  },
  "note": "secondary: not part of the family's decision; accuracy only roughly matched"
 },
 "use_condition": {
  "tasks_with_oracle_reply_in_ge_2_of_4_seeds_noisy073": 18,
  "threshold": 5,
  "met": true
 },
 "reading_primary": "primary detected increase (oracle > noisy073): label accuracy matters at a fixed bare-label format; lowering accuracy from 1 to about the sub-model's level removes a detectable part of the oracle effect",
 "reading_secondary": "secondary not detected: no format effect >= the MDE detected at roughly matched accuracy",
 "mde_caveat": "MDE caveat: ~13 points at 40 tasks x 4 seeds if depth-1 noise equals 16K depth-0 noise (results/power-mde-16k.md); depth-1 noise is unverified. Not detected means \"no effect >= the MDE detected\", not \"no effect\".",
 "scope": "upper-bound analysis of single-question sub-calls only, not a method",
 "exploratory": {
  "dose_response_fully_correct_points": {
   "all_complete_tasks": {
    "d1 (Step A; sub-model, 72.0% of parsable single-question replies correct)": 38.1,
    "noisy073 (q = 0.73)": 41.9,
    "noisy090 (q = 0.90)": 43.1,
    "oracle (q = 1)": 50.6
   },
   "18_secondary_tasks": {
    "d1 (Step A; sub-model, 72.0% of parsable single-question replies correct)": 26.4,
    "noisy073 (q = 0.73)": 33.3,
    "noisy090 (q = 0.90)": 36.1,
    "oracle (q = 1)": 50.0
   },
   "affected_runs_pct": {
    "d1 (Step A; sub-model, 72.0% of parsable single-question replies correct)": 31.4,
    "noisy073 (q = 0.73)": 43.1,
    "noisy090 (q = 0.90)": 47.1,
    "oracle (q = 1)": 70.6
   },
   "affected_runs": 51
  },
  "noisy090_minus_noisy073": {
   "effect_fc_points": 1.2,
   "tasks_up": 3,
   "tasks_down": 2,
   "tasks_tied": 35,
   "p_exact": 0.75,
   "effect_mean_score_points": 2.3
  },
  "oracle_minus_noisy090": {
   "effect_fc_points": 7.5,
   "tasks_up": 11,
   "tasks_down": 1,
   "tasks_tied": 28,
   "p_exact": 0.005859,
   "effect_mean_score_points": 6.8
  },
  "noisy090_minus_d1": {
   "effect_fc_points": 5.0,
   "tasks_up": 8,
   "tasks_down": 2,
   "tasks_tied": 30,
   "p_exact": 0.076172,
   "effect_mean_score_points": 5.6
  },
  "18_tasks_oracle_minus_noisy073": {
   "effect_fc_points": 16.7,
   "tasks_up": 10,
   "tasks_down": 0,
   "tasks_tied": 8,
   "p_exact": 0.001953,
   "effect_mean_score_points": 17.0
  },
  "18_tasks_noisy073_minus_d1": {
   "effect_fc_points": 6.9,
   "tasks_up": 7,
   "tasks_down": 3,
   "tasks_tied": 8,
   "p_exact": 0.273438,
   "effect_mean_score_points": 7.2
  },
  "oracle_use_noisy073": {
   "executed_runs": 61,
   "oracle_answered": 10950,
   "of_which_wrong": 2971,
   "wrong_share_pct": 27.1,
   "runs_touched": 51,
   "affected_runs_touched": 51,
   "tasks_with_reply_in_ge_2_of_4_seeds": 18,
   "affected_runs_results_identical_to_stepA": 17
  },
  "oracle_use_noisy090": {
   "executed_runs": 61,
   "oracle_answered": 11084,
   "of_which_wrong": 1085,
   "wrong_share_pct": 9.8,
   "runs_touched": 51,
   "affected_runs_touched": 51,
   "tasks_with_reply_in_ge_2_of_4_seeds": 18,
   "affected_runs_results_identical_to_stepA": 19
  },
  "process": {
   "d1": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 5.12,
    "timeouts": 0,
    "ran_out_of_turns": 9,
    "mean_chars_printed_per_turn": 1414.9,
    "mean_secs_per_run": 87.7,
    "max_secs_per_run": 884.9,
    "subcalls_attempted": 12380,
    "subcalls_completed": 12360,
    "subcalls_failed": 20,
    "subcalls_blocked": 0,
    "runs_with_completed_subcall": 87,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   },
   "noisy073": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 5.17,
    "timeouts": 0,
    "ran_out_of_turns": 10,
    "mean_chars_printed_per_turn": 937.6,
    "mean_secs_per_run": 73.5,
    "max_secs_per_run": 884.9,
    "subcalls_attempted": 12873,
    "subcalls_completed": 1903,
    "subcalls_failed": 20,
    "subcalls_blocked": 0,
    "runs_with_completed_subcall": 85,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   },
   "noisy090": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 5.1,
    "timeouts": 0,
    "ran_out_of_turns": 9,
    "mean_chars_printed_per_turn": 933.8,
    "mean_secs_per_run": 72.8,
    "max_secs_per_run": 884.9,
    "subcalls_attempted": 13014,
    "subcalls_completed": 1910,
    "subcalls_failed": 20,
    "subcalls_blocked": 0,
    "runs_with_completed_subcall": 85,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   },
   "oracle": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 5.14,
    "timeouts": 0,
    "ran_out_of_turns": 10,
    "mean_chars_printed_per_turn": 937.6,
    "mean_secs_per_run": 71.3,
    "max_secs_per_run": 894.4,
    "subcalls_attempted": 12764,
    "subcalls_completed": 1898,
    "subcalls_failed": 20,
    "subcalls_blocked": 0,
    "runs_with_completed_subcall": 84,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   }
  }
 }
}

Primary (family mechanism): oracle − noisy073 = +8.8 points (40 tasks x 4 seeds), exact p = 0.0005, Holm alpha 0.05 -> DETECTED; primary detected increase (oracle > noisy073): label accuracy matters at a fixed bare-label format; lowering accuracy from 1 to about the sub-model's level removes a detectable part of the oracle effect
Secondary: noisy073 − d1 = +3.8 points, exact p = 0.2131, Holm over primary and secondary: alpha 0.05 -> NOT DETECTED; secondary not detected: no format effect >= the MDE detected at roughly matched accuracy
```

### Post hoc checks (EXPLORATORY)
`outputs/noisy_exploratory.txt` (sha256 prefix `cb6667dbd16eeb46`); aggregates only.
```
{
 "status": "EXPLORATORY (written after the pre-registered analysis was seen; no correction; no confirmatory claim)",
 "arms": "d1 = Step A; noisy073 / noisy090 = listed noisy rows + Step A rows of the 99 unlisted runs; oracle = version 13",
 "a_dose_response": {
  "all_40_tasks": {
   "d1": {
    "fully_correct": 38.1,
    "mean_score": 40.3
   },
   "noisy073": {
    "fully_correct": 41.9,
    "mean_score": 43.7
   },
   "noisy090": {
    "fully_correct": 43.1,
    "mean_score": 45.9
   },
   "oracle": {
    "fully_correct": 50.6,
    "mean_score": 52.7
   }
  },
  "18_secondary_tasks": {
   "d1": {
    "fully_correct": 26.4,
    "mean_score": 26.5
   },
   "noisy073": {
    "fully_correct": 33.3,
    "mean_score": 33.7
   },
   "noisy090": {
    "fully_correct": 36.1,
    "mean_score": 38.3
   },
   "oracle": {
    "fully_correct": 50.0,
    "mean_score": 50.7
   }
  },
  "51_affected_runs": {
   "d1": {
    "fully_correct": 31.4,
    "mean_score": 33.7
   },
   "noisy073": {
    "fully_correct": 43.1,
    "mean_score": 44.3
   },
   "noisy090": {
    "fully_correct": 47.1,
    "mean_score": 51.3
   },
   "oracle": {
    "fully_correct": 70.6,
    "mean_score": 72.7
   }
  }
 },
 "a_steps_40_tasks": {
  "noisy073 - d1": {
   "effect_fc_points": 3.8,
   "tasks_up": 9,
   "tasks_down": 4,
   "tasks_tied": 27,
   "p_exact": 0.213135,
   "effect_mean_score_points": 3.3,
   "p_mean_score_monte_carlo": 0.176799
  },
  "noisy090 - noisy073": {
   "effect_fc_points": 1.2,
   "tasks_up": 3,
   "tasks_down": 2,
   "tasks_tied": 35,
   "p_exact": 0.75,
   "effect_mean_score_points": 2.3,
   "p_mean_score_monte_carlo": 0.233369
  },
  "oracle - noisy090": {
   "effect_fc_points": 7.5,
   "tasks_up": 11,
   "tasks_down": 1,
   "tasks_tied": 28,
   "p_exact": 0.005859,
   "effect_mean_score_points": 6.8,
   "p_mean_score_monte_carlo": 0.004335
  }
 },
 "a_steps_18_tasks": {
  "noisy073 - d1": {
   "effect_fc_points": 6.9,
   "tasks_up": 7,
   "tasks_down": 3,
   "tasks_tied": 8,
   "p_exact": 0.273438,
   "effect_mean_score_points": 7.2,
   "p_mean_score_monte_carlo": 0.095305
  },
  "noisy090 - noisy073": {
   "effect_fc_points": 2.8,
   "tasks_up": 3,
   "tasks_down": 2,
   "tasks_tied": 13,
   "p_exact": 0.75,
   "effect_mean_score_points": 4.6,
   "p_mean_score_monte_carlo": 0.264904
  },
  "oracle - noisy090": {
   "effect_fc_points": 13.9,
   "tasks_up": 9,
   "tasks_down": 1,
   "tasks_tied": 8,
   "p_exact": 0.019531,
   "effect_mean_score_points": 12.4,
   "p_mean_score_monte_carlo": 0.019345
  }
 },
 "b_by_answer_type": {
  "COMPARISON": {
   "tasks": 21,
   "secondary_tasks": 10,
   "affected_runs": 29,
   "affected_tasks": 15,
   "all_runs": {
    "d1": {
     "fully_correct": 47.6,
     "mean_score": 47.6
    },
    "noisy073": {
     "fully_correct": 50.0,
     "mean_score": 50.0
    },
    "noisy090": {
     "fully_correct": 53.6,
     "mean_score": 53.6
    },
    "oracle": {
     "fully_correct": 60.7,
     "mean_score": 60.7
    }
   },
   "affected_runs_curve": {
    "d1": {
     "fully_correct": 48.3,
     "mean_score": 48.3
    },
    "noisy073": {
     "fully_correct": 55.2,
     "mean_score": 55.2
    },
    "noisy090": {
     "fully_correct": 65.5,
     "mean_score": 65.5
    },
    "oracle": {
     "fully_correct": 86.2,
     "mean_score": 86.2
    }
   },
   "tasks_of_type_oracle_minus_noisy090": {
    "effect_fc_points": 7.1,
    "tasks_up": 5,
    "tasks_down": 1,
    "tasks_tied": 15,
    "p_exact": 0.1875,
    "effect_mean_score_points": 7.1
   },
   "tasks_of_type_oracle_minus_noisy073": {
    "effect_fc_points": 10.7,
    "tasks_up": 7,
    "tasks_down": 0,
    "tasks_tied": 14,
    "p_exact": 0.015625,
    "effect_mean_score_points": 10.7
   },
   "tasks_up_ids_oracle_minus_noisy090": [
    "t13",
    "t14",
    "t15",
    "t17",
    "t19"
   ]
  },
  "LABEL": {
   "tasks": 4,
   "secondary_tasks": 2,
   "affected_runs": 6,
   "affected_tasks": 4,
   "all_runs": {
    "d1": {
     "fully_correct": 62.5,
     "mean_score": 62.5
    },
    "noisy073": {
     "fully_correct": 81.2,
     "mean_score": 81.2
    },
    "noisy090": {
     "fully_correct": 75.0,
     "mean_score": 75.0
    },
    "oracle": {
     "fully_correct": 81.2,
     "mean_score": 81.2
    }
   },
   "affected_runs_curve": {
    "d1": {
     "fully_correct": 33.3,
     "mean_score": 33.3
    },
    "noisy073": {
     "fully_correct": 83.3,
     "mean_score": 83.3
    },
    "noisy090": {
     "fully_correct": 66.7,
     "mean_score": 66.7
    },
    "oracle": {
     "fully_correct": 83.3,
     "mean_score": 83.3
    }
   },
   "tasks_of_type_oracle_minus_noisy090": {
    "effect_fc_points": 6.2,
    "tasks_up": 1,
    "tasks_down": 0,
    "tasks_tied": 3,
    "p_exact": 1.0,
    "effect_mean_score_points": 6.2
   },
   "tasks_of_type_oracle_minus_noisy073": {
    "effect_fc_points": 0.0,
    "tasks_up": 0,
    "tasks_down": 0,
    "tasks_tied": 4,
    "p_exact": 1.0,
    "effect_mean_score_points": 0.0
   },
   "tasks_up_ids_oracle_minus_noisy090": [
    "t01"
   ]
  },
  "NUMERIC": {
   "tasks": 12,
   "secondary_tasks": 6,
   "affected_runs": 16,
   "affected_tasks": 10,
   "all_runs": {
    "d1": {
     "fully_correct": 0.0,
     "mean_score": 7.4
    },
    "noisy073": {
     "fully_correct": 2.1,
     "mean_score": 8.1
    },
    "noisy090": {
     "fully_correct": 2.1,
     "mean_score": 11.4
    },
    "oracle": {
     "fully_correct": 12.5,
     "mean_score": 19.5
    }
   },
   "affected_runs_curve": {
    "d1": {
     "fully_correct": 0.0,
     "mean_score": 7.6
    },
    "noisy073": {
     "fully_correct": 6.2,
     "mean_score": 9.8
    },
    "noisy090": {
     "fully_correct": 6.2,
     "mean_score": 19.9
    },
    "oracle": {
     "fully_correct": 37.5,
     "mean_score": 44.1
    }
   },
   "tasks_of_type_oracle_minus_noisy090": {
    "effect_fc_points": 10.4,
    "tasks_up": 5,
    "tasks_down": 0,
    "tasks_tied": 7,
    "p_exact": 0.0625,
    "effect_mean_score_points": 8.1
   },
   "tasks_of_type_oracle_minus_noisy073": {
    "effect_fc_points": 10.4,
    "tasks_up": 5,
    "tasks_down": 0,
    "tasks_tied": 7,
    "p_exact": 0.0625,
    "effect_mean_score_points": 11.4
   },
   "tasks_up_ids_oracle_minus_noisy090": [
    "t05",
    "t06",
    "t08",
    "t35",
    "t37"
   ]
  },
  "USER": {
   "tasks": 3,
   "secondary_tasks": 0,
   "affected_runs": 0,
   "affected_tasks": 0,
   "all_runs": {
    "d1": {
     "fully_correct": 91.7,
     "mean_score": 91.7
    },
    "noisy073": {
     "fully_correct": 91.7,
     "mean_score": 91.7
    },
    "noisy090": {
     "fully_correct": 91.7,
     "mean_score": 91.7
    },
    "oracle": {
     "fully_correct": 91.7,
     "mean_score": 91.7
    }
   },
   "tasks_of_type_oracle_minus_noisy090": {
    "effect_fc_points": 0.0,
    "tasks_up": 0,
    "tasks_down": 0,
    "tasks_tied": 3,
    "p_exact": 1.0,
    "effect_mean_score_points": 0.0
   },
   "tasks_of_type_oracle_minus_noisy073": {
    "effect_fc_points": 0.0,
    "tasks_up": 0,
    "tasks_down": 0,
    "tasks_tied": 3,
    "p_exact": 1.0,
    "effect_mean_score_points": 0.0
   },
   "tasks_up_ids_oracle_minus_noisy090": []
  }
 }
}
```
