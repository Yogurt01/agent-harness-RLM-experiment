# Arm P' ("P-clean"): the depth-0 paper prompt without the metadata sub-LLM sentence, Qwen3-4B, 40 tasks × 4 seeds (2026-10-27)

**Reliability: reliable at this setting (depth 0; complete data, 160/160 runs; no sub-call machinery involved).** The pre-registered confirmatory test 3 **did not detect an effect of the metadata sub-LLM sentence: P' − P = +1.9 points of fully correct answers, exact two-sided p = 0.788** (Holm rank 3, level 0.05; not rejected). The result holds for **Qwen3-4B-Instruct-2507, 16K inputs, one read-budget setting (20,000-character cut, 12-turn cap)** only. [Src] `LOG.md`, "Arm P' = Kaggle version 8"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. The depth-1 numbers quoted below come from Step A, a bug-free run.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, model responses or prompts from the dataset appear here; tasks are anonymous indices (t01–t40 by sorted task id).

## Design and pre-registration
- **Why [Src]:** arm P of v5 used the adapted Zhang App. C (2) system prompt together with the library's metadata user message, which contains the sentence "Each sub-LLM call can handle roughly ~100k tokens at once." although sub-calls are unavailable at depth 0 ([v5-option-h.md](v5-option-h.md), "Arm P fidelity"). P' removes that sentence to check whether this implementation detail explains part of v5's L − P gap.
- **Pre-registered** in commit `0b417bd` (2026-10-27 12:11:45 +07, before the push) in [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md) ("Arm P' ('P-clean')", approved by the project lead; mentor review pending). Analysis script `experiments/rlm-repro/tools/pclean_analysis.py` (sha256 prefix `d654673edd8308f5`), unchanged since and run once on the complete data. [Src]
- **Design [Src]:** depth 0, Qwen3-4B-Instruct-2507; arm **P'** = arm P of v5 with exactly one change, the sentence above removed from the metadata message (runtime patch `metadata_without_subcall_sentence`, P' only; it aborts if the sentence is absent). Same system prompt as P (sha256 prefix `25241076648a8d40`), the 40 v5 tasks, seeds 1–4, 20,000-character cut, 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, sub-call tools blocked; model and dataset revisions pinned; shard sha256 checked (matched). **Control = arm P of v5** (seeded depth-0 runs were reproducible across sessions). Mock check: the only difference in every root request's metadata message is the deleted sentence (59 characters). Kaggle T4 ×2, vLLM 0.8.5.post1; kernel `bnnguynhu/rlm-feasibility` version 8, runner sha256 prefix `8b945c37c28f6035`.
- **Confirmatory test 3:** P' − P; per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test; mean score secondary (Monte Carlo, 200,000 flips). **Multiplicity:** Holm over the three confirmatory tests (G2, Step A, P' − P); in effect P' − P is detected iff p < 0.025.
- **Time and GPU [Src]:** pushed 2026-10-27 12:11:55 +07; session 05:12:04–07:36:10 UTC (8,646.4 s); **about 2.40 GPU-h** (`kaggle quota` 9.32 → 11.73 h; estimate 2.0–2.2). Per-run time mean 51.8 s, median 33.0 s, max 829.3 s.
- **Completeness [Src]:** 160/160 runs `ok`, 40 tasks × 4 seeds, no missing or `skipped_budget` runs; 0 blocked sub-call attempts, 0 failed sub-calls, no error records.

## Confirmatory results
| Quantity | Value |
|---|---|
| Fully correct, seed-averaged: d0(P) (v5), **d0(P')**, d0(L) (v5), d1 (Step A) | 25.0, **26.9**, 41.9, 38.1 points |
| P' fully correct per seed (of 40) | 9, 13, 11, 10 |
| **P' − P** | **+1.9 points; 11 tasks up, 11 down, 18 tied; exact p = 0.788** |
| P' − P, mean score (secondary) | +2.5 points; Monte Carlo p = 0.592 |
| Holm over three | G2 p = 0.000328 at 0.0167 → rejected; Step A p = 0.373 at 0.025 → not rejected; P' − P p = 0.788 at 0.05 → **not rejected** |
| G2 and Step A, recomputed | +16.9 (p = 0.000328); −3.8 (p = 0.373): unchanged |

**Pre-registered reading [Src]:** not detected → **the metadata sub-LLM sentence does not explain the L − P gap at ≥ ~13 points** (MDE at 40 × 4, [power-mde-16k.md](power-mde-16k.md)); a smaller effect may go undetected. **Consequence [Syn]:** arm P of v5 stays the depth-0 paper-prompt baseline, read as "the prompt as implemented" (adapted App. C (2) plus the library's metadata message); P' does not replace it.

## Exploratory results (no confirmatory claim)
From `pclean_analysis.py` (exploratory section) and `experiments/rlm-repro/tools/pclean_exploratory.py` (written after the confirmatory analysis). [Src]

**95% confidence intervals** (paired percentile bootstrap over the 40 tasks, 100,000 resamples, RNG seed 20261027; fully correct, seed-averaged per task). **Caveat:** the 40 tasks share 2 context windows; a task-level bootstrap ignores that clustering, so these intervals may be too narrow. [Syn]
| Effect | Estimate | Up / down / tied | Exact p | 95% CI |
|---|---|---|---|---|
| P' − P | +1.9 | 11 / 11 / 18 | 0.788 | [−6.9, +10.6] |
| L − P' | +15.0 | 21 / 6 / 13 | 0.020 | [+3.1, +26.2] |

**Reading [Syn]:** the interval for P' − P lies below the full v5 gap (L − P = +16.9), and L − P' stays close to L − P, so most of the L − P gap remains after the sentence is removed; with the clustering caveat and outside the Holm family, this is descriptive only.

**Δ_P' = d1 − d0(P'):** +11.2 points (15 up, 7 down, 18 tied; exact p = 0.089; mean score +11.3). It compares depth 1 (library prompt) against a depth-0 paper prompt, so it mixes recursion with the prompt effect, as Δ_P does [Syn].

**Per subset [Src]:** original 20 tasks P 22.5 / P' 25.0 points (+2.5; 6 up, 6 down); new 20 tasks 27.5 / 28.8 (+1.2; 5 up, 5 down).

**Process measures per arm (160 runs each) [Src]:**
| | Turns per run | Timeouts | Ran out of turns | Chars printed per turn | Seconds per run (mean / max) | Sub-calls |
|---|---|---|---|---|---|---|
| d0(P), v5 | 4.64 | 0 | 6 | 401.8 | 46.2 / 978.0 | none |
| **d0(P')** | **3.72** | 0 | 5 | **684.7** | 51.8 / 829.3 | none |
| d0(L), v5 | 4.75 | 0 | 2 | 998.8 | 61.5 / 825.8 | 12,721 blocked |
| d1, Step A | 5.12 | 0 | 9 | 1,414.9 | 87.7 / 884.9 | 12,380 attempted, 12,360 completed, 20 failed |

P' runs took fewer turns and printed more per turn than P, while fully correct changed little [Src]. Why is not known [Hyp: the sentence affects how the root plans its reading].

## Limits
- **One model and one setting:** Qwen3-4B-Instruct-2507; 16K-token inputs; one read budget (20,000-character cut, 12-turn cap). [Syn]
- **"Not detected" ≠ "no effect":** effects of the sentence up to about +10.6 points are compatible with the exploratory interval (which may be too narrow). [Syn]
- **Control from another session:** d0(P) comes from the v5 session; seeded depth-0 runs were reproducible across sessions (v5 vs. v4). [Src]
- **Attribution of the L − P gap stays open:** P' removes one implementation detail; the one-feature variants H1/H2 (`docs/gap1-go-stop-rules.md` G2) have not been run. [Src]

## Pointers
- LOG.md: "Arm P' ('P-clean') pre-registered", "Arm P' = Kaggle version 8", "Arm P' recorded and fourth backup archive".
- Outputs (relative to `experiments/rlm-repro/`): `outputs/pclean/` (`env.json`, `timings.json`, `data_versions.json`, freezes, `rlm-feasibility.log`, `worker.log`), `outputs/pclean_kernel.log`. Not in git: `outputs/pclean/results.jsonl`, trajectories, vLLM log (dataset text); in the backup archive of 2026-10-27c.

## Appendix A: `pclean_analysis.py` output, verbatim
```
{
 "tasks_complete": 40,
 "tasks_incomplete": [],
 "duplicate_runs_ignored": {
  "v5_P": 0,
  "v5_L": 0,
  "stepA": 0,
  "pclean": 0
 },
 "fully_correct_points_seed_averaged": {
  "P (v5)": 25.0,
  "P' (P-clean)": 26.9,
  "L (v5)": 41.9,
  "d1 (Step A)": 38.1
 },
 "fully_correct_per_seed_Pclean": {
  "1": 9,
  "2": 13,
  "3": 11,
  "4": 10
 },
 "confirmatory_test_3_Pclean_minus_P": {
  "effect_fc_points": 1.9,
  "tasks_up": 11,
  "tasks_down": 11,
  "tasks_tied": 18,
  "p_exact": 0.787884,
  "effect_mean_score_points": 2.5,
  "p_mean_score_monte_carlo": 0.591787,
  "tasks_up_ids": [
   "t02",
   "t11",
   "t13",
   "t14",
   "t18",
   "t23",
   "t26",
   "t29",
   "t30",
   "t32",
   "t40"
  ],
  "tasks_down_ids": [
   "t10",
   "t12",
   "t15",
   "t17",
   "t20",
   "t24",
   "t27",
   "t28",
   "t34",
   "t38",
   "t39"
  ]
 },
 "recomputed": {
  "G2_L_minus_P": {
   "effect_fc_points": 16.9,
   "tasks_up": 21,
   "tasks_down": 4,
   "tasks_tied": 15,
   "p_exact": 0.000328,
   "effect_mean_score_points": 16.6
  },
  "StepA_d1_minus_L": {
   "effect_fc_points": -3.8,
   "tasks_up": 6,
   "tasks_down": 10,
   "tasks_tied": 24,
   "p_exact": 0.373169,
   "effect_mean_score_points": -2.8
  }
 },
 "holm_over_three": {
  "G2": {
   "p": 0.000328,
   "rank": 1,
   "alpha": 0.016667,
   "rejected": true
  },
  "StepA": {
   "p": 0.373169,
   "rank": 2,
   "alpha": 0.025,
   "rejected": false
  },
  "Pclean": {
   "p": 0.787884,
   "rank": 3,
   "alpha": 0.05,
   "rejected": false
  }
 },
 "pre_registered_reading": {
  "detected": false,
  "direction": "P' > P",
  "reading": "not detected: the metadata sub-LLM sentence does not explain the L - P gap at >= ~13 points"
 },
 "mde_note": "MDE: ~13 points at 40 tasks x 4 seeds (depth 0, exact permutation, 80% power; results/power-mde-16k.md); a smaller effect of the metadata sentence may go undetected. Not detected means \"no effect >= ~13 points detected\", not \"no effect\".",
 "exploratory": {
  "L_minus_Pclean": {
   "effect_fc_points": 15.0,
   "tasks_up": 21,
   "tasks_down": 6,
   "tasks_tied": 13,
   "p_exact": 0.020117,
   "effect_mean_score_points": 14.1
  },
  "delta_Pclean = d1 - d0(P')": {
   "effect_fc_points": 11.2,
   "tasks_up": 15,
   "tasks_down": 7,
   "tasks_tied": 18,
   "p_exact": 0.088837,
   "effect_mean_score_points": 11.3
  },
  "per_subset_Pclean_minus_P": {
   "original_20": {
    "tasks": 20,
    "P_points": 22.5,
    "Pclean_points": 25.0,
    "Pclean_minus_P": 2.5,
    "up": 6,
    "down": 6
   },
   "new_20": {
    "tasks": 20,
    "P_points": 27.5,
    "Pclean_points": 28.8,
    "Pclean_minus_P": 1.2,
    "up": 5,
    "down": 5
   }
  },
  "process_P": {
   "runs": 160,
   "status_not_ok": 0,
   "mean_turns": 4.64,
   "timeouts": 0,
   "ran_out_of_turns": 6,
   "mean_chars_printed_per_turn": 401.8,
   "mean_secs_per_run": 46.2,
   "max_secs_per_run": 978.0,
   "subcalls_attempted": 0,
   "subcalls_completed": 0,
   "subcalls_failed": 0,
   "subcalls_blocked": 0,
   "runs_with_completed_subcall": 0,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "process_Pclean": {
   "runs": 160,
   "status_not_ok": 0,
   "mean_turns": 3.72,
   "timeouts": 0,
   "ran_out_of_turns": 5,
   "mean_chars_printed_per_turn": 684.7,
   "mean_secs_per_run": 51.8,
   "max_secs_per_run": 829.3,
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
   "mean_turns": 4.75,
   "timeouts": 0,
   "ran_out_of_turns": 2,
   "mean_chars_printed_per_turn": 998.8,
   "mean_secs_per_run": 61.5,
   "max_secs_per_run": 825.8,
   "subcalls_attempted": 12721,
   "subcalls_completed": 0,
   "subcalls_failed": 0,
   "subcalls_blocked": 12721,
   "runs_with_completed_subcall": 0,
   "eventloop_tracebacks_removed": 0,
   "eventloop_tracebacks_kept": 0
  },
  "process_d1": {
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
  }
 }
}

Confirmatory test 3 (P' - P, 40 tasks x 4 seeds): effect +1.9 points, exact p = 0.7879, Holm rank 3 alpha 0.0500 -> NOT DETECTED; reading: not detected: the metadata sub-LLM sentence does not explain the L - P gap at >= ~13 points
```

## Appendix B: `pclean_exploratory.py` output, verbatim
```
{
 "note": "EXPLORATORY; the confirmatory results stay as reported by tools/pclean_analysis.py",
 "method": "paired percentile bootstrap over the tasks, 100,000 resamples, RNG seed 20261027; fully correct, seed-averaged per task, points; ignores the 2-window clustering of the tasks (CIs may be too narrow)",
 "Pclean_minus_P": {
  "tasks": 40,
  "effect_points": 1.9,
  "up": 11,
  "down": 11,
  "tied": 18,
  "p_exact": 0.7879,
  "ci95": [
   -6.9,
   10.6
  ]
 },
 "L_minus_Pclean": {
  "tasks": 40,
  "effect_points": 15.0,
  "up": 21,
  "down": 6,
  "tied": 13,
  "p_exact": 0.0201,
  "ci95": [
   3.1,
   26.2
  ]
 }
}
```
