# Second model, redesign (c'): Qwen3-8B at 16K (versions 22–24)

**Status: confirmatory family "second model (c')" complete. T1 = L − P and T2 = d1 − L were both NOT DETECTED (Holm, nothing rejected); G3 passed (15 tasks); h = 9 of 160 depth-1 runs reached the enforced limit.** Every other number below is exploratory and uncorrected. [Src] `experiments/rlm-repro/outputs/m8b2_analysis.txt`, `experiments/rlm-repro/outputs/m8b2_cprime_limit_analysis.txt`

**Reliability statements** [Src] CLAUDE.md:
- The depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here and are never evidence for or against recursion. v2 also used Qwen3-8B; its depth-1 result is not compared with this one.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Setting [Src]
- **Model and server:** `Qwen/Qwen3-8B` at `b968826d9c46dd6066d109eabc6255188de91218`, non-thinking, vLLM 0.8.5.post1 on Kaggle T4 ×2, `--max-model-len 32768`; R9 (sub-call socket and client timeouts 900 s).
- **Tasks:** the 40 h40 tasks (OOLONG-synth validation trec_coarse at 16,384 tokens, 2 context windows; the tasks of v5 and Step A), seeds 1–4.
- **Arms:** **P** and **L** at depth 0 (sub-calls blocked), **d1** at depth 1 (library prompt; the same prompt as L). 480 runs.
- **Run settings:** 20,000-character cut, 12 iterations, root `max_tokens` 2048, sub-call `max_tokens` 1024, 900 s task timeout; temperature 0.7 / top_p 0.8 / top_k 20. At depth 1 only, the 900 s task limit is **enforced**: after 900 s every new sub-call is answered with a fixed error text without a server call, and no further iteration starts.
- **Pre-registration:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Second model, redesign (c')" (commit `fb81372`, approved 2026-11-10), which keeps the tests, readings, data rules, exploratory measures and analysis script of "Second model, Qwen3-8B at 16K" (commit `2b3c65c`).
- **Sessions:**

  | Kaggle version | Variant | h40 tasks | Runs | GPU-h |
  |---|---|---|---|---|
  | 22 | `cp-main-1-of-3` | 0:14 (14) | 168 of 168 | 3.10 |
  | 23 | `cp-main-2-of-3` | 14:27 (13) | 156 of 156 | 4.04 |
  | 24 | `cp-main-3-of-3` | 27:40 (13) | 156 of 156 | 3.11 |

  Together: 480 distinct run ids, each executed once; 0 missing, 0 `skipped_budget`; 40 of 40 tasks complete; model `qwen3-8b` on every row. No re-run session was needed. The pilot (version 18, 0.58 GPU-h) is excluded from every analysis.
- **Data rule:** a run counts with its recorded score whatever its status; the first executed copy of a run id is used.

## Base rates: Qwen3-8B beside Qwen3-4B [Src]
Fully correct, seed-averaged per task, points; 40 tasks × 4 seeds. 8B: `m8b2_analysis.txt` (printed with one decimal; the exact values follow from the printed per-seed counts). 4B: v5 (P, L) and Step A (d1) on the same tasks and seeds ([v5-option-h.md](v5-option-h.md), [stepA-depth1.md](stepA-depth1.md)).

| Arm | Qwen3-8B fully correct (of 160) | Qwen3-8B points | Qwen3-8B per seed 1 / 2 / 3 / 4 (of 40) | Qwen3-4B points |
|---|---|---|---|---|
| P (depth 0, paper-style prompt) | 31 | 19.375 (printed 19.4) | 8 / 7 / 8 / 8 | 25.0 |
| L (depth 0, library prompt) | 33 | 20.625 (printed 20.6) | 10 / 9 / 8 / 6 | 41.875 (printed 41.9) |
| d1 (depth 1, library prompt) | 27 | 16.875 (printed 16.9) | 7 / 6 / 8 / 6 | 38.125 (printed 38.1) |

## Confirmatory tests (family "second model (c')") [Src]
Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip test with the task as the unit; mean score secondary (Monte Carlo, 200,000 flips, RNG seed 20261026). Holm over {T1, T2}: the smaller p is tested at 0.025, the other at 0.05 only if the first is rejected.

| Test | Effect (points) | Exact | Up / down / tied | Exact p | Holm level | Result | Mean score (MC p) |
|---|---|---|---|---|---|---|---|
| T1 = L − P | +1.25 (printed +1.2) | 5/4 | 7 / 5 / 28 | 0.818359 | 0.05 | **NOT DETECTED** | +1.3 (0.634862) |
| T2 = d1 − L | −3.75 (printed −3.8) | −15/4 | 0 / 5 / 35 | 0.062500 | 0.025 | **NOT DETECTED** | −2.8 (0.153279) |

T2 has the smaller p and was tested first, at 0.025; it was not rejected, so by the procedure T1 is not rejected either (its p, 0.818, is also above 0.05). The lines printed by `tools/m8b_analysis.py`, verbatim:

```
T1 L - P (40 tasks x 4 seeds): +1.2 points, 7 up / 5 down / 28 tied, exact p = 0.818359, Holm alpha 0.05 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); mean score +1.3, p = 0.634862
T2 d1 - L (40 tasks x 4 seeds): -3.8 points, 0 up / 5 down / 35 tied, exact p = 0.062500, Holm alpha 0.025 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); mean score -2.8, p = 0.153279
```

**Pre-registered readings** (as written in `2b3c65c`, kept in (c')):
- **T1, not detected:** "no prompt effect ≥ the MDE detected for this model; G2 is not replicated with a second model at this power, and an effect below the MDE may exist."
- **T2, G3 passed, not detected:** "as in Step A, no recursion effect ≥ the MDE detected for this model."
- **Between models:** "a detection for one model and not for the other is not a difference between the models; the comparison with the 4B is exploratory only".
- **MDE caveat:** about 13 points at 40 × 4 if the noise equals Qwen3-4B's depth-0 noise at 16K ([power-mde-16k.md](power-mde-16k.md)); the noise of Qwen3-8B is unknown, and depth-1 noise is unverified. Not detected ≠ no effect.

**G3 [Src]:** 15 tasks have ≥ 1 completed sub-call in ≥ 2 of the 4 d1 seeds (threshold 5): **passed**, so T2 is read as a recursion effect ("recursion effect").

**Registered reading of T2 by sub-call accuracy (a reading, not a test) [Src]:** single-question sub-call accuracy of d1 **78.2%** among 7,903 parsable replies (13,089 single-question sub-calls with a gold label; 60.4% parsable; 6,181 correct; 33 d1 runs with such a sub-call). Band **"sub-model like"** (a < 80%; 4B analogue −3.8 to 0.0 points). Reading printed: "T2 not detected; consistent with the 4B mechanism (band sub-model like: the 4B analogue is below the MDE)". For reference, the 4B's accuracy on the same tasks was 72.0% of 9,992 parsable replies (10,476 with gold) ([docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Second model, Qwen3-8B at 16K", stand-in check).

**Enforced limit, h (pre-registered reading) [Src]:** h = **9** of 160 d1 runs had ≥ 1 limit-blocked sub-call, in 8 tasks; 11 d1 runs had `wall_secs` ≥ 900 s and 8 ended with `TimeoutExceededError`. h ≤ 16, so the confound sentence is not added. Reading printed by `tools/cprime_limit_analysis.py`: "T2 is the effect of depth 1 under the declared 900 s budget; runs stopped by the limit count with their recorded score, like every other run (h = 9 of 160 depth-1 runs reached the limit, in 8 tasks)."

## Exploratory (registered; uncorrected; no confirmatory claim) [Src]
All from `m8b2_analysis.txt` unless stated.

| Contrast | Tasks | Effect (points) | Up / down / tied | Exact p | Mean score (points) |
|---|---|---|---|---|---|
| d1 − P | 40 | −2.5 (exact −5/2) | 3 / 6 / 31 | 0.492188 | −1.5 |
| Window 12: L − P | 20 | −1.2 | 3 / 4 / 13 | 1.0 | −0.9 |
| Window 12: d1 − L | 20 | −3.8 | 0 / 2 / 18 | 0.5 | −2.9 |
| Window 13: L − P | 20 | +3.8 | 4 / 1 / 15 | 0.375 | +3.4 |
| Window 13: d1 − L | 20 | −3.8 | 0 / 3 / 17 | 0.25 | −2.8 |
| Half v2–v4: L − P | 20 | 0.0 | 2 / 2 / 16 | 1.0 | +0.6 |
| Half v2–v4: d1 − L | 20 | 0.0 | 0 / 0 / 20 | 1.0 | +1.4 |
| Half option H: L − P | 20 | +2.5 | 5 / 3 / 12 | 0.726562 | +1.9 |
| Half option H: d1 − L | 20 | −7.5 | 0 / 5 / 15 | 0.0625 | −7.0 |

- **Per window, base rates:** window 12 P 23.8 / L 22.5 / d1 18.8; window 13 P 15.0 / L 18.8 / d1 15.0. Sub-call accuracy 78.4% of 1,890 parsable (window 12; 68.9% parsable) and 78.1% of 6,013 (window 13; 58.1% parsable).
- **Comparison with Qwen3-4B** (same 40 tasks and seeds; per task, the difference of the two models' contrasts; exact sign-flip p, **uncorrected**): **T1 8B − 4B = −15.625 points** (printed −15.6; exact −125/8, from 5/4 − 135/8), **p = 0.004762**; **T2 8B − 4B = 0.0** (−15/4 on both models), p = 1.0. Under the registered "between models" reading, these numbers are exploratory and are not a test of a difference between the models.
- **Process measures** (160 runs per arm):

  | Measure | P | L | d1 |
  |---|---|---|---|
  | Status not `ok` | 3 (`BadRequestError`, context overflow) | 0 | 8 (`TimeoutExceededError`) |
  | Context overflows (32,768-token server window) | 3 | 0 | 0 |
  | Mean turns | 7.01 | 8.0 | 7.64 |
  | Runs out of turns | 22 | 39 | 36 |
  | Mean characters printed per turn | 23,428.7 | 895.7 | 1,514.7 |
  | Mean / max seconds per run | 52.7 / 344.9 | 46.6 / 497.5 | 124.1 / 959.8 |
  | Sub-call attempts blocked at depth 0 | 0 | 21,033 | — |
  | Sub-calls attempted / completed / failed (d1) | — | — | 14,436 / 12,755 / 1,681 |
  | Runs with a completed sub-call | 0 | 0 | 45 |
  | Root calls at the 2,048-token cap | 2 | 1 | 0 |
  | Responses with a think tag | 0 of 1,122 | 0 of 1,280 | 0 of 1,222 root, 0 of 14,435 sub-call |

  Of the 1,681 failed d1 sub-calls, 1,680 were answered by the enforced limit (versions 22, 23 and 24: 363, 739 and 578) and 1 was not (version 22) [Src] `experiments/rlm-repro/LOG.md`, the three session entries.

## T2 decomposition (post-hoc design registered in `2b3c65c`; exploratory, descriptive) [Src]
`tools/wrep_t2_decomposition.py` (unchanged) on the merged results of the three sessions (rows concatenated in session order, trajectory folders copied next to them, in a scratch folder; `experiments/rlm-repro/LOG.md`, entry of 2026-11-18). 160 (task, seed) pairs; T2 = −15/4 exactly.
- **(a) no sub-call in either arm:** 114 pairs, all identical in L and d1 (0 determinism violations), contribution 0.
- **(b) any sub-call** (an attempted sub-call; here in both arms, since 0 pairs have an attempt in exactly one arm): 46 pairs, contribution −3.75 points (d1 better in 1, worse in 7, tied in 38). Of these, **(b1)** 33 pairs with a single-question sub-call in d1: −2.5 points (1 / 5 / 27); **(b2)** 13 other pairs: −1.25 (0 / 2 / 11).
- Diagnostics: 0 pairs with an attempt in exactly one arm (L 46 and d1 46 runs with an attempt); static vs. runtime, over the 45 d1 runs with a completed sub-call: equal 41, static earlier 4, static later 0. "RESULT: all checks passed".
- [Syn] As in the window replication, all of T2 comes from pairs whose L root tried to delegate and was blocked, so the contrast there is sub-calls served vs. attempted and blocked.

## Context-overflow sensitivity (post-hoc, exploratory; planned before version 24 was downloaded) [Src]
Plan: `experiments/rlm-repro/LOG.md`, "8B context-overflow sensitivity planned" (commit `4069955`); script `tools/m8b_overflow_sensitivity.py`. It changes no pre-registered test or reading; no multiplicity correction.
- Runs with `context_overflow` true: P 3 (all in version 22), L 0, d1 0; 3 tasks affected; 37 tasks left.
- Without the 3 tasks: T1 = +25/37 points (printed +0.7; 6 / 4 / 27; exact p uncorrected 1.000000; mean score +0.7); T2 = −150/37 (printed −4.1; 0 / 5 / 32; p uncorrected 0.062500; mean score −3.0).
- [Syn] The overflows do not explain the small T1: without those tasks T1 is smaller, not larger.

## Limits [Syn]
- **Low base rates:** about 20 points in every 8B arm (P 19.4, L 20.6, d1 16.9), against 25.0–41.9 for the 4B on the same tasks, so most tasks are at the floor.
- **Many tied tasks:** 28 of 40 for T1 and 35 of 40 for T2, which limits both tests.
- **Sub-call replies:** only 60.4% of the single-question replies with a gold label were parsable to a label, so the accuracy of 78.2% describes a selected subset; the band (cut-off 80%) is 1.8 points away.
- **Corrected 2026-11-18:** the 60.4% (7,903 of 13,089) counts in its denominator the 1,567 single-question replies that are the runner's fixed enforced-limit text ("Error: … this sub-call was not sent", sent without a server call after the 900 s limit; it never parses to a label); without them, 7,903 of 11,522 sub-model replies were parsable (**68.6%**). The per-window rates above (68.9%, 58.1%) use the same denominator. The accuracy among parsable replies (78.2%), the band and the reading are unchanged. [Src] `experiments/rlm-repro/LOG.md`, "Correction: 8B parse rate includes enforced-limit replies"
- **MDE:** the 13-point MDE assumes the 4B's 16K depth-0 noise; the 8B's noise and depth-1 noise are unknown [Unv].
- **Context overflows:** 3 P runs (3 tasks, seed 2, version 22) overflowed the 32,768-token server window; they count with their recorded score by the data rule (sensitivity above).
- **Enforced limit:** 9 d1 runs reached the 900 s limit; T2 is the effect of depth 1 under that budget (the 4B had 0 of 160 at the limit).
- **Scope:** one additional model of the same family, one length (16K), one dataset (trec_coarse), 2 context windows; the sub-model is the root model itself.

## Synthesis [Syn]
On Qwen3-8B, the depth-0 prompt effect seen with Qwen3-4B was not detected (T1 = +1.25 points), and the exploratory 8B − 4B difference in T1 was −15.625 points (p = 0.0048, uncorrected); the 4B prompt effect may be specific to that model at this setting. The prompt-matched depth effect was −3.75 points on both models, not detected on either. Low 8B base rates (about 20%) and many tied tasks limit both tests; not detected is not evidence of no effect.

## Analysis runs [Src]
Run once each on 2026-11-17 from `experiments/rlm-repro/`, in the order approved by the project lead, with `env -u VIRTUAL_ENV` and `.venv/bin/python -I`; every exit code 0 and every stderr file empty (`outputs/m8b2_*_stderr.txt`). Commands, times and the approved change of the results paths: `experiments/rlm-repro/LOG.md`, entry of 2026-11-18. The four blocks below are the saved output files, byte for byte (each ends with the "exit code" line appended by the command).

### 1. `tools/m8b_analysis.py` (`outputs/m8b2_analysis.txt`)
```
executed rows 480; rows with another model than qwen3-8b: 0 {}
runs missing per arm {'P': 0, 'L': 0, 'd1': 0}; complete tasks 40 of 40; rows of tasks outside h40: 0
{
 "model": "qwen3-8b",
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
  "P": 19.4,
  "L": 20.6,
  "d1": 16.9
 },
 "fully_correct_per_seed": {
  "P": {
   "1": 8,
   "2": 7,
   "3": 8,
   "4": 8
  },
  "L": {
   "1": 10,
   "2": 9,
   "3": 8,
   "4": 6
  },
  "d1": {
   "1": 7,
   "2": 6,
   "3": 8,
   "4": 6
  }
 },
 "confirmatory_T1_L_minus_P": {
  "effect_fc_points": 1.2,
  "tasks_up": 7,
  "tasks_down": 5,
  "tasks_tied": 28,
  "p_exact": 0.818359,
  "effect_mean_score_points": 1.3,
  "p_mean_score_monte_carlo": 0.634862
 },
 "confirmatory_T2_d1_minus_L": {
  "effect_fc_points": -3.8,
  "tasks_up": 0,
  "tasks_down": 5,
  "tasks_tied": 35,
  "p_exact": 0.0625,
  "effect_mean_score_points": -2.8,
  "p_mean_score_monte_carlo": 0.153279,
  "exact_points": "-15/4"
 },
 "holm_family_second_model": {
  "d1 - L": {
   "p": 0.0625,
   "alpha": 0.025,
   "rejected": false
  },
  "L - P": {
   "p": 0.818359,
   "alpha": 0.05,
   "rejected": false
  }
 },
 "G3": {
  "tasks_with_completed_subcall_in_ge_2_of_4_seeds": 15,
  "threshold": 5,
  "passed": true,
  "reading_of_T2": "recursion effect"
 },
 "registered_reading_T2_by_subcall_accuracy": {
  "subcall_accuracy_d1": {
   "single_question_subcalls_with_gold": 13089,
   "parsable": 7903,
   "correct": 6181,
   "parsable_pct": 60.4,
   "accuracy_pct_among_parsable": 78.2,
   "d1_runs_with_single_question_subcall": 33,
   "d1_runs_without_trajectory": 0
  },
  "band": {
   "band": "sub-model like",
   "four_b_analogue_T2_points": [
    -3.8,
    0.0
   ]
  },
  "reference_4b": {
   "L": 41.9,
   "d1": 38.1,
   "q073": 41.9,
   "q090": 43.1,
   "oracle": 50.6,
   "subcall_accuracy_pct": 72.0
  },
  "min_parsable": 30,
  "reading": "T2 not detected; consistent with the 4B mechanism (band sub-model like: the 4B analogue is below the MDE)"
 },
 "mde_caveat": "MDE caveat: depth-1 noise is unknown (no reliable earlier depth-1 data); if it equals depth-0 noise, the model-based MDE at 40 tasks x 4 seeds is ~13 points (results/power-mde-16k.md). A non-significant result means \"no effect >= the MDE detected\", not \"no effect\". Qwen3-8B noise is unknown.",
 "exploratory": {
  "d1 - P": {
   "effect_fc_points": -2.5,
   "tasks_up": 3,
   "tasks_down": 6,
   "tasks_tied": 31,
   "p_exact": 0.492188,
   "effect_mean_score_points": -1.5
  },
  "process_P": {
   "runs": 160,
   "status_not_ok": 3,
   "mean_turns": 7.01,
   "timeouts": 0,
   "ran_out_of_turns": 22,
   "mean_chars_printed_per_turn": 23428.7,
   "mean_secs_per_run": 52.7,
   "max_secs_per_run": 344.9,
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
   "mean_turns": 8.0,
   "timeouts": 0,
   "ran_out_of_turns": 39,
   "mean_chars_printed_per_turn": 895.7,
   "mean_secs_per_run": 46.6,
   "max_secs_per_run": 497.5,
   "subcalls_attempted": 21033,
   "subcalls_completed": 0,
   "subcalls_failed": 0,
   "subcalls_blocked": 21033,
   "runs_with_completed_subcall": 0,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "process_d1": {
   "runs": 160,
   "status_not_ok": 8,
   "mean_turns": 7.64,
   "timeouts": 8,
   "ran_out_of_turns": 36,
   "mean_chars_printed_per_turn": 1514.7,
   "mean_secs_per_run": 124.1,
   "max_secs_per_run": 959.8,
   "subcalls_attempted": 14436,
   "subcalls_completed": 12755,
   "subcalls_failed": 1681,
   "subcalls_blocked": 0,
   "runs_with_completed_subcall": 45,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "process_extra": {
   "L": {
    "runs": 160,
    "context_overflow_runs": 0,
    "runs_with_root_call_at_max_tokens": 1,
    "root_responses_checked": 1280,
    "root_responses_with_think_tag": 0,
    "subcall_responses_checked": 0,
    "subcall_responses_with_think_tag": 0,
    "status_ok": 160
   },
   "P": {
    "runs": 160,
    "context_overflow_runs": 3,
    "runs_with_root_call_at_max_tokens": 2,
    "root_responses_checked": 1122,
    "root_responses_with_think_tag": 0,
    "subcall_responses_checked": 0,
    "subcall_responses_with_think_tag": 0,
    "status_ok": 157,
    "status_BadRequestError": 3
   },
   "d1": {
    "runs": 160,
    "context_overflow_runs": 0,
    "runs_with_root_call_at_max_tokens": 0,
    "root_responses_checked": 1222,
    "root_responses_with_think_tag": 0,
    "subcall_responses_checked": 14435,
    "subcall_responses_with_think_tag": 0,
    "status_TimeoutExceededError": 8,
    "status_ok": 152
   }
  },
  "per_window": {
   "window 12": {
    "tasks": 20,
    "P": 23.8,
    "L": 22.5,
    "d1": 18.8,
    "L - P": {
     "effect_fc_points": -1.2,
     "tasks_up": 3,
     "tasks_down": 4,
     "tasks_tied": 13,
     "p_exact": 1.0,
     "effect_mean_score_points": -0.9
    },
    "d1 - L": {
     "effect_fc_points": -3.8,
     "tasks_up": 0,
     "tasks_down": 2,
     "tasks_tied": 18,
     "p_exact": 0.5,
     "effect_mean_score_points": -2.9
    },
    "subcall_accuracy": {
     "single_question_subcalls_with_gold": 2744,
     "parsable": 1890,
     "correct": 1482,
     "parsable_pct": 68.9,
     "accuracy_pct_among_parsable": 78.4,
     "d1_runs_with_single_question_subcall": 14,
     "d1_runs_without_trajectory": 0
    }
   },
   "window 13": {
    "tasks": 20,
    "P": 15.0,
    "L": 18.8,
    "d1": 15.0,
    "L - P": {
     "effect_fc_points": 3.8,
     "tasks_up": 4,
     "tasks_down": 1,
     "tasks_tied": 15,
     "p_exact": 0.375,
     "effect_mean_score_points": 3.4
    },
    "d1 - L": {
     "effect_fc_points": -3.8,
     "tasks_up": 0,
     "tasks_down": 3,
     "tasks_tied": 17,
     "p_exact": 0.25,
     "effect_mean_score_points": -2.8
    },
    "subcall_accuracy": {
     "single_question_subcalls_with_gold": 10345,
     "parsable": 6013,
     "correct": 4699,
     "parsable_pct": 58.1,
     "accuracy_pct_among_parsable": 78.1,
     "d1_runs_with_single_question_subcall": 19,
     "d1_runs_without_trajectory": 0
    }
   }
  },
  "per_half": {
   "v2-v4 20": {
    "tasks": 20,
    "L - P": {
     "effect_fc_points": 0.0,
     "tasks_up": 2,
     "tasks_down": 2,
     "tasks_tied": 16,
     "p_exact": 1.0,
     "effect_mean_score_points": 0.6
    },
    "d1 - L": {
     "effect_fc_points": 0.0,
     "tasks_up": 0,
     "tasks_down": 0,
     "tasks_tied": 20,
     "p_exact": 1.0,
     "effect_mean_score_points": 1.4
    }
   },
   "option-H 20": {
    "tasks": 20,
    "L - P": {
     "effect_fc_points": 2.5,
     "tasks_up": 5,
     "tasks_down": 3,
     "tasks_tied": 12,
     "p_exact": 0.726562,
     "effect_mean_score_points": 1.9
    },
    "d1 - L": {
     "effect_fc_points": -7.5,
     "tasks_up": 0,
     "tasks_down": 5,
     "tasks_tied": 15,
     "p_exact": 0.0625,
     "effect_mean_score_points": -7.0
    }
   }
  },
  "comparison_with_qwen3_4b": {
   "tasks": 40,
   "four_b": {
    "P": 25.0,
    "L": 41.9,
    "d1": 38.1
   },
   "T1_8b_minus_4b_points": -15.6,
   "T1_p_exact": 0.004762,
   "T2_8b_minus_4b_points": 0.0,
   "T2_p_exact": 1.0
  }
 }
}

T1 L - P (40 tasks x 4 seeds): +1.2 points, 7 up / 5 down / 28 tied, exact p = 0.818359, Holm alpha 0.05 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); mean score +1.3, p = 0.634862
T2 d1 - L (40 tasks x 4 seeds): -3.8 points, 0 up / 5 down / 35 tied, exact p = 0.062500, Holm alpha 0.025 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); mean score -2.8, p = 0.153279
T2 exact: -15/4 points (for tools/wrep_t2_decomposition.py --expect-t2)
G3: 15 tasks -> recursion effect
single-question sub-call accuracy: 78.2% of 7903 parsable (13089 with gold); band sub-model like; reading: T2 not detected; consistent with the 4B mechanism (band sub-model like: the 4B analogue is below the MDE)
exit code: 0
```

### 2. `tools/wrep_t2_decomposition.py` (`outputs/m8b2_t2_decomposition.txt`)
```
post-hoc, exploratory; descriptive only (no p-values, no tests)
tasks 40; pairs with both runs 160; runs without trajectory: L 0, d1 0
pairs: 160; T2 = d1 - L = -3.7500 points (exact -15/4)
class | pairs | determinism violations | contribution to T2 (points) | d1 better / worse / tied | determinism outcomes
(a) no sub-call | 114 | 0 | +0.0000 | 0 / 0 / 114 | {'identical': 114}
(b) any sub-call | 46 | 0 | -3.7500 | 1 / 7 / 38 | {'diverges after the first sub-call iteration': 39, 'no divergence': 7}
  (b1) single-question sub-call in d1 | 33 | 0 | -2.5000 | 1 / 5 / 27 | {'diverges after the first sub-call iteration': 27, 'no divergence': 6}
  (b2) other | 13 | 0 | -1.2500 | 0 / 2 / 11 | {'diverges after the first sub-call iteration': 12, 'no divergence': 1}
sum of the class contributions: -3.7500 (exact -15/4); equals T2: True
class (b) per dataset | pairs | contribution to T2 (points) | d1 better / worse / tied
  trec_coarse | 46 | -3.7500 | 1 / 7 / 38
diagnostic one-sided attempts: 0 pairs with >= 1 attempted sub-call in exactly one arm (0 expected if determinism holds); runs with >= 1 attempt: L 46, d1 46
diagnostic static vs runtime (d1 runs with a completed sub-call: 45): equal 41, static earlier 4, static later 0, no static call found 0
RESULT: all checks passed
exit code: 0
```

### 3. `tools/cprime_limit_analysis.py` (`outputs/m8b2_cprime_limit_analysis.txt`)
The exploratory line prints "-3/64 = -4.6875 points": the fraction is on the 0–1 scale and the value in points (−75/16 points); see [docs/open-issues.md](../docs/open-issues.md) §10. The registered script is not edited.
```
second-model redesign (c'): enforced-limit measures (aggregates only; no test, no p-value)
tasks complete 40, incomplete (excluded) 0; depth-1 runs 160
h = 9 depth-1 runs with >= 1 limit-blocked sub-call, in 8 tasks; depth-1 runs with wall_secs >= 900 s: 11; with status TimeoutExceededError: 8
reading of T2 (pre-registered): T2 is the effect of depth 1 under the declared 900 s budget; runs stopped by the limit count with their recorded score, like every other run (h = 9 of 160 depth-1 runs reached the limit, in 8 tasks).
EXPLORATORY, selected sample (biased; no p-value): T2 = d1 - L on the 32 complete tasks without a depth-1 seed at the limit: -3/64 = -4.6875 points; up / down / tied (0, 5, 27)
exit code: 0
```

### 4. `tools/m8b_overflow_sensitivity.py` (`outputs/m8b2_overflow_sensitivity_stdout.txt`; the `--out` file `outputs/m8b2_overflow_sensitivity.txt` holds the same text without the exit-code line)
```
Exploratory, post-hoc sensitivity. It changes no pre-registered test or reading. Tasks are excluded because a run overflowed the 32,768-token server window, a failure that occurred in one arm only.
inputs: 3 results file(s), 480 executed rows, model qwen3-8b; runs missing per arm {'P': 0, 'L': 0, 'd1': 0}; complete tasks 40 of 40
(i) runs with context_overflow true (first executed copies), per arm and per results file:
  P: 3 of 160 executed runs; per file 1: 3, 2: 0, 3: 0
  L: 0 of 160 executed runs; per file 1: 0, 2: 0, 3: 0
  d1: 0 of 160 executed runs; per file 1: 0, 2: 0, 3: 0
  tasks with >= 1 overflowed run in any arm: 3 (3 of them complete)
(iii) tasks left: 37 of the 40 complete tasks
(ii) T1 = L - P without the overflow tasks (37 tasks x 4 seeds): +0.7 points fully correct (exact 25/37), 6 up / 4 down / 27 tied, exact p uncorrected = 1.000000; mean score +0.7 points (no p-value)
(ii) T2 = d1 - L without the overflow tasks (37 tasks x 4 seeds): -4.1 points fully correct (exact -150/37), 0 up / 5 down / 32 tied, exact p uncorrected = 0.062500; mean score -3.0 points (no p-value)
exit code: 0
```

GPU-h: 3.10 + 4.04 + 3.11 = 10.25 for the main sessions; 10.83 with the pilot (0.58). [Src] `experiments/rlm-repro/LOG.md`
