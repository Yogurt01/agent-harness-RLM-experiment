# Oracle sub-call experiment at 16K (Kaggle version 13, 2026-11-02)

**Status: DETECTED (family "mechanism").** Answering every single-question depth-1 sub-call with the gold label, and changing nothing else, raised fully correct answers from **38.1** (Step A, d1) to **50.6** points: d1_oracle − d1 = **+12.5 points** (15 tasks up, 0 down, 25 tied), exact two-sided p = **6.1e-05**; Holm within the family (one test, α = 0.05): rejected. The pre-registered secondary test on the 18 tasks where the oracle can act gave +23.6 points (p = 0.000488). The oracle-use condition was met (18 tasks). This is an **upper-bound analysis of one sub-call type, not a method**, and the oracle changes the reply format as well as its accuracy (Limits). [Src] `experiments/rlm-repro/outputs/oracle_analysis.txt`

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. All depth-1 runs below have every depth-1 patch on.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels or label names, model responses or prompts from the dataset appear here; tasks are anonymous indices t01–t40 over the 40 option-H tasks, by sorted task id. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design and session
- **Pre-registration [Src]:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Oracle sub-call experiment (family "mechanism")"; proposed in commit `3e63d1c`, amended and APPROVED by the project lead in commit `781dfb5` (2026-11-02, mentor review pending), both before any oracle run.
- **Design [Src]:** Step A repeated (Qwen3-4B-Instruct-2507 at `cdbee75…`, depth 1, library prompt, all patches R5 / R6 / R8 / R4 filter and sub-call error recording, the 40 option-H tasks × seeds 1–4, 20,000-character cut, 12 turns, `--max-model-len 32768`, dataset revision `81d2f8d9…`, shard sha256 check fatal) with one runtime change: a sub-call prompt that contains exactly one context question (detection rule of `tools/strategy_analysis.py`) is answered with that question's gold label as a bare label string, without calling the sub-model. All other prompts go to the sub-model. Runner `kernel/run_rlm.py`, sha256 prefix `6841cdd0a024267f`.
- **Session [Src]:** pushed 2026-11-02 13:52:12 +07 (`--accelerator NvidiaTeslaT4 --timeout 25200`), `bnnguynhu/rlm-feasibility` version 13; COMPLETE; session 11,720.1 s (worker 11,414.7 s against a deadline of 24,598.6 s); no phase or model error; shard sha256 matched. `kaggle quota` 6.01 → 9.26 GPU-h: **3.25 GPU-h** (estimate about 4.0, cap 7.0). `LOG.md`, "Oracle sub-call experiment run (version 13) and analysed".
- **Completeness [Src]:** 160 / 160 runs, all `ok`, arm `oracle`, run-id suffix `_oracle`; 40 tasks × seeds 1–4; 0 `skipped_budget`, 0 errors, 0 duplicates. No re-run session was needed.
- **Analysis [Src]:** `tools/oracle_analysis.py` (sha256 prefix `511d81fc13d45e27`; reuses `stepa_analysis.py`, `8f9993b9696bb75b`; secondary task list `tools/oracle_secondary_tasks.json`, `55e53a744968724c`) run **once, unchanged**, exit 0. Control d1 = Step A (version 7, complete); exploratory d0(L) = v5 arm L.

## Results [Src]
Fully correct, seed-averaged per task, points; exact two-sided paired sign-flip test with the task as the unit; mean score secondary (Monte Carlo).

| Test | Tasks | Arms (points) | Effect | Up / down / tied | Exact p | Mean score effect, p | Decision |
|---|---|---|---|---|---|---|---|
| **Confirmatory:** d1_oracle − d1 | 40 | d1 38.1, d1_oracle 50.6 | **+12.5** | 15 / 0 / 25 | **6.1e-05** | +12.4, 1.5e-05 | **rejected** (Holm in "mechanism", α 0.05) |
| **Secondary** (pre-registered; not part of the family's decision): same test on the 18 listed tasks | 18 of 18 | d1 26.4, d1_oracle 50.0 | **+23.6** | 12 / 0 / 6 | **0.000488** | +24.2, 0.00015 | rejected (Holm over {confirmatory, secondary}: confirmatory at α 0.025, secondary at α 0.05) |
| Exploratory: d1_oracle − d0(L) (v5 arm L, 41.9) | 40 | d0(L) 41.9, d1_oracle 50.6 | +8.8 | 15 / 4 / 21 | 0.011181 | +9.6 | no confirmatory claim, no correction |

Fully correct per seed (d1_oracle, of 40 tasks): 20, 20, 18, 23 for seeds 1–4.

**Oracle-use condition (analogue of G3) [Src]:** 18 tasks have an oracle reply in ≥ 2 of 4 seeds (threshold 5): **met**, so the pre-registered reading applies: "detected increase: single-question label accuracy of the sub-model limits recursion's contribution on this task" (Qwen3-4B, 16K, this read budget).

### Where the effect comes from (exploratory) [Src]
- **Oracle use:** 10,846 of 12,764 attempted sub-calls (85.0%) were answered by the oracle; 1,898 completed and 20 failed at the sub-model; 0 single-question prompts without a gold label. 51 of 160 runs (31.9%) received oracle replies, in 29 tasks (any seed); oracle replies per touched run: median 78, max 748.
- **Determinism check:** the 109 runs without oracle replies are **109 / 109 identical** to the Step A run of the same task and seed, at the results level (final response, iterations, attempted sub-calls, score) and at the trajectory level (every root response). Of the 51 runs with oracle replies, 20 are results-identical and 16 trajectory-identical. The touched runs are the same 51 (task, seed) pairs that had completed single-question sub-calls in Step A.
- **Correctness by run group:**

| Run group (same 51 / 109 task-seed pairs in both arms) | Step A (d1) | Oracle (d1_oracle) |
|---|---|---|
| 51 runs with single-question sub-calls (Step A) / oracle replies (oracle arm) | 31.4% fully correct | **70.6%** fully correct |
| 109 other runs | 41.3% | 41.3% (identical runs) |

- **Replies never referenced** (heuristic lower bound; root code that calls sub-calls but never reads a reply): 7 of 87 runs with sub-calls in code, in both arms (8.0%).
- **Reply format:** Step A's single-question replies had a median of 32 characters (10th / 90th percentile 6 / 561; 10,476 sub-calls); the oracle reply is the bare label.
- **Process:** d1_oracle 5.14 turns per run, 10 runs out of turns, 0 timeouts, 71.3 s per run (max 894.4 s), 937.6 characters printed per turn; Step A 5.12, 9, 0, 87.7 s (max 884.9 s), 1,414.9. Step A values equal the earlier records (`LOG.md`, "Step A").

**Reading [Syn].** All of the effect sits in the runs whose code sends per-question sub-calls; the other runs are unchanged. In those runs, correct bare labels raise fully correct from 31.4% to 70.6% of runs, above the 41.3% of the runs that never use this pattern. [Hyp] For Qwen3-4B at 16K, the sub-model's single-question label accuracy (72.0% of parsable replies, [mechanism-analysis.md](mechanism-analysis.md)) and/or the format of its replies is a bottleneck for the per-question strategy; the root's decomposition of the task into per-question sub-calls is not by itself the limit for those runs. This does not show that recursion helps with a realistic sub-model; Step A's prompt-matched Δ_L stays −3.8 (not detected).

## Limits
- **Format and accuracy are not separated.** The oracle returns a bare label; the sub-model returns free text (median 32 characters). The effect may partly reflect how the root's code parses replies, not only their correctness. [Hyp] (pre-registered limitation, amendment (c))
- **Upper bound for one sub-call type.** Only prompts with exactly one context question were answered; chunk-level, whole-context and paraphrased sub-calls were untouched. A deployed system has no gold labels: this is not a method. [Syn]
- **Post hoc motivation.** The test was chosen after Step A's result and the exploratory mechanism analyses were seen; it was fixed before any oracle data existed, but its motivation is post hoc. [Src] pre-registration "Status"
- **One small model, one length, one read budget:** Qwen3-4B-Instruct-2507, 16,384 tokens, 20,000-character cut, 12-turn cap; sub-model = root model. [Src]
- **2 context windows.** The 40 tasks are questions over only 2 context windows, so tasks are not fully independent and p-values may be too small. [Hyp] (as in [phase1-summary.md](phase1-summary.md))
- **Run groups are not randomised.** Whether a run sends single-question sub-calls is the root's own choice; the 51-run comparison (31.4% → 70.6%) is between the same task-seed pairs in both arms, but the group itself is self-selected. [Syn]

## Script output (verbatim)
`outputs/oracle_analysis.txt` (sha256 prefix `249b361ad4b777f4`); aggregates only. Task ids are the anonymous indices.
```
{
 "tasks_complete": 40,
 "tasks_incomplete": [],
 "duplicate_runs_ignored": {
  "stepA": 0,
  "oracle": 0,
  "v5_L": 0
 },
 "fully_correct_points_seed_averaged": {
  "d0_L (v5)": 41.9,
  "d1 (Step A)": 38.1,
  "d1_oracle": 50.6
 },
 "fully_correct_per_seed_d1_oracle": {
  "1": 20,
  "2": 20,
  "3": 18,
  "4": 23
 },
 "confirmatory_d1_oracle_minus_d1": {
  "effect_fc_points": 12.5,
  "tasks_up": 15,
  "tasks_down": 0,
  "tasks_tied": 25,
  "p_exact": 6.1e-05,
  "effect_mean_score_points": 12.4,
  "p_mean_score_monte_carlo": 1.5e-05,
  "tasks_up_ids": [
   "t01",
   "t02",
   "t05",
   "t06",
   "t08",
   "t11",
   "t12",
   "t13",
   "t14",
   "t16",
   "t17",
   "t20",
   "t23",
   "t35",
   "t37"
  ],
  "tasks_down_ids": []
 },
 "holm_family_mechanism": {
  "oracle": {
   "p": 6.1e-05,
   "alpha": 0.05,
   "rejected": true
  }
 },
 "secondary_18_tasks": {
  "effect_fc_points": 23.6,
  "tasks_up": 12,
  "tasks_down": 0,
  "tasks_tied": 6,
  "p_exact": 0.000488,
  "effect_mean_score_points": 24.2,
  "p_mean_score_monte_carlo": 0.00015,
  "tasks_listed": 18,
  "tasks_complete": 18,
  "fully_correct_points": {
   "d1 (Step A)": 26.4,
   "d1_oracle": 50.0
  },
  "holm_over_confirmatory_and_secondary": {
   "confirmatory": {
    "p": 6.1e-05,
    "alpha": 0.025,
    "rejected": true
   },
   "secondary": {
    "p": 0.000488,
    "alpha": 0.05,
    "rejected": true
   }
  },
  "note": "secondary: not part of the family's confirmatory decision"
 },
 "oracle_use_condition": {
  "tasks_with_oracle_reply_in_ge_2_of_4_seeds": 18,
  "threshold": 5,
  "met": true
 },
 "reading": "detected increase: single-question label accuracy of the sub-model limits recursion's contribution on this task",
 "mde_caveat": "MDE caveat: ~13 points at 40 tasks x 4 seeds if depth-1 noise equals 16K depth-0 noise (results/power-mde-16k.md); depth-1 noise is unverified. Not detected means \"no effect >= the MDE detected\", not \"no effect\".",
 "scope": "upper-bound analysis of single-question sub-calls only, not a method",
 "exploratory": {
  "d1_oracle_minus_d0_L (v5 arm L)": {
   "effect_fc_points": 8.8,
   "tasks_up": 15,
   "tasks_down": 4,
   "tasks_tied": 21,
   "p_exact": 0.011181,
   "effect_mean_score_points": 9.6
  },
  "oracle_use": {
   "subcalls_attempted": 12764,
   "subcalls_oracle_answered": 10846,
   "share_of_subcalls_pct": 85.0,
   "subcalls_to_sub_model_completed": 1898,
   "subcalls_to_sub_model_failed": 20,
   "single_question_without_gold_sent_on": 0,
   "runs_touched": 51,
   "runs": 160,
   "share_of_runs_pct": 31.9,
   "tasks_touched_in_any_seed": 29,
   "oracle_replies_per_touched_run_median_max": [
    78,
    748
   ]
  },
  "fully_correct_oracle_runs_with_oracle_replies": {
   "runs": 51,
   "fully_correct_pct": 70.6
  },
  "fully_correct_oracle_runs_without": {
   "runs": 109,
   "fully_correct_pct": 41.3
  },
  "process_d1_stepA": {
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
  "process_d1_oracle": {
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
  },
  "determinism_vs_stepA": {
   "with_oracle_replies": {
    "runs": 51,
    "results_identical": 20,
    "results_identical_pct": 39.2,
    "trajectory_comparable": 51,
    "trajectory_identical": 16,
    "trajectory_identical_pct": 31.4
   },
   "without_oracle_replies": {
    "runs": 109,
    "results_identical": 109,
    "results_identical_pct": 100.0,
    "trajectory_comparable": 109,
    "trajectory_identical": 109,
    "trajectory_identical_pct": 100.0
   }
  },
  "subcall_replies_never_referenced": {
   "stepA": {
    "runs_with_trajectory": 160,
    "runs_with_subcalls_in_code": 87,
    "replies_never_referenced": 7,
    "pct": 8.0
   },
   "oracle": {
    "runs_with_trajectory": 160,
    "runs_with_subcalls_in_code": 87,
    "replies_never_referenced": 7,
    "pct": 8.0
   }
  },
  "stepA_single_question_reply_chars": {
   "subcalls": 10476,
   "median": 32.0,
   "p10": 6.0,
   "p90": 561.0,
   "note": "the oracle reply is the bare label"
  },
  "stepA_runs_with_single_question_subcalls": {
   "runs": 51,
   "fully_correct_pct": 31.4,
   "runs_without_trajectory_skipped": 0
  },
  "stepA_runs_without": {
   "runs": 109,
   "fully_correct_pct": 41.3
  },
  "runs_touched_in_both_arms_(same_task_and_seed)": 51
 }
}

Confirmatory (family mechanism): d1_oracle − d1 = +12.5 points (40 tasks x 4 seeds), exact p = 0.0001, Holm alpha 0.05 -> DETECTED; oracle use: 18 tasks -> detected increase: single-question label accuracy of the sub-model limits recursion's contribution on this task
Secondary (18 listed tasks, 18 complete): d1_oracle − d1 = +23.6 points, exact p = 0.0005, Holm over confirmatory and secondary: alpha 0.05 -> DETECTED
```
