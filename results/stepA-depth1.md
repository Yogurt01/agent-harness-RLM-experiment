# Step A: depth 1 vs. depth 0 with the library prompt, Qwen3-4B, 40 tasks × 4 seeds (2026-10-27)

**Reliability: reliable at this setting (bug-free depth 1; complete data, 160/160 runs; 20 of 12,380 sub-calls failed in one run).** The pre-registered confirmatory test 2 **did not detect a recursion effect: Δ_L = d1 − d0(L) = −3.8 points of fully correct answers, exact two-sided p = 0.373** (Holm level 0.05). By G3 the root used sub-calls on 31 of 40 tasks, so Δ_L is read as a recursion effect, and **"not detected" does not mean "no effect"**. The result holds for **Qwen3-4B-Instruct-2507, 16K inputs (inside the model's window), one read-budget setting (20,000-character cut, 12-turn cap)** only. [Src] `LOG.md`, "Step A = Kaggle version 7"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. Step A is a new, bug-free depth-1 run (workarounds R5, R6, R8, R4).
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, model responses or prompts from the dataset appear here; tasks are anonymous indices (t01–t40 by sorted task id).

## Design and pre-registration
- **Pre-registered** in commit `c441fea` (2026-10-27 02:48:44 +07, before the push) in [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md) ("Step A pre-registration", approved by the project lead; mentor review pending). Analysis script `experiments/rlm-repro/tools/stepa_analysis.py` (sha256 prefix `8f9993b9696bb75b`), unchanged since and run once on the complete data. [Src]
- **Design [Src]:** Qwen3-4B-Instruct-2507 at depth 1 with the library prompt, i.e. the same system prompt and metadata message as arm L of v5 (system-prompt hash checked on the mock); sub-calls to the same model; all runtime patches on: R5 `Connection: close`, R6 batches above 20 prompts split, R8 seeds and sub-call counts, R4 traceback filter. The 40 tasks and seeds 1–4 of v5; 20,000-character cut, 12 iterations, root/sub `max_tokens` 2048/1024, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20; model and dataset revisions pinned; shard sha256 verified (matched). Kaggle T4 ×2, vLLM 0.8.5.post1; kernel `bnnguynhu/rlm-feasibility` version 7, runner sha256 prefix `fa666e03954c5f10`.
- **Confirmatory test 2:** Δ_L = d1 − d0(L), with d0(L) = arm L of v5; per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test; mean score secondary. **Multiplicity:** Holm over G2 and Step A. **Interpretation:** G3.
- **Time and GPU [Src]:** pushed 2026-10-27 02:48:51 +07; session 19:48:59–23:46:31 UTC (14,251.5 s); **3.96 GPU-h** (estimate 4.3–5.0). Per-run time mean 87.7 s, median 47.6 s, max 884.9 s.
- **Completeness [Src]:** 160/160 runs `ok`, 40 tasks × 4 seeds, no missing or `skipped_budget` runs.

## Confirmatory results
| Quantity | Value |
|---|---|
| Fully correct, seed-averaged: d0(P) (v5), d0(L) (v5), d1 (Step A) | 25.0, 41.9, 38.1 points |
| d1 fully correct per seed (of 40) | 15, 15, 12, 19 |
| **Δ_L = d1 − d0(L)** | **−3.8 points; 6 tasks up, 10 down, 24 tied; exact p = 0.373** |
| Δ_L, mean score (secondary) | −2.8 points; Monte Carlo p = 0.423 |
| Holm | G2 p = 0.000328 < 0.025 → rejected; Step A p = 0.373 at 0.05 → **not rejected** |
| G3 | 31 of 40 tasks with ≥ 1 completed sub-call in ≥ 2 of 4 seeds (threshold 5) → passed: Δ_L is read as a **recursion effect** |

**Reading [Syn]:** with the depth-0 and depth-1 prompts matched (both the library prompt), giving the root working sub-calls did not improve fully correct answers for Qwen3-4B at 16K; no recursion effect of at least the MDE was detected. The MDE is about 13 points if depth-1 noise equals depth-0 noise; depth-1 noise is unknown (no earlier reliable depth-1 data). The full script output is in the appendix.

## Exploratory results (no confirmatory claim)
From `stepa_analysis.py` (exploratory section) and `experiments/rlm-repro/tools/stepa_exploratory.py` (written after the confirmatory analysis). [Src]

**Δ_P = d1 − d0(P):** +13.1 points (16 up, 5 down, 19 tied; exact p = 0.010; mean score +13.8). Δ_P − Δ_L = +16.9 points by construction (= v5's L − P). Δ_P compares depth 1 against the adapted paper prompt at depth 0, so it mixes the recursion effect with the prompt effect of v5 [Syn].

**95% confidence intervals** (paired percentile bootstrap over the 40 tasks, 100,000 resamples, RNG seed 20261027; fully correct, seed-averaged per task):
| Effect | Estimate | 95% CI | Excluded at this level |
|---|---|---|---|
| Δ_L | −3.8 | [−10.6, +2.5] | a recursion gain above +2.5 points, and a loss beyond −10.6 points |
| Δ_P | +13.1 | [+4.4, +22.5] | no change and gains below +4.4 points; gains above +22.5 points |

**Sensitivity [Src]:** with the run t26 seed 2 (20 failed sub-calls) treated as missing (its task's d1 averaged over the other 3 seeds), Δ_L = −3.8 points (6 up, 10 down, p = 0.373) and Δ_P = +13.1 points (16 up, 5 down, p = 0.010): unchanged to one decimal.

**By answer type and context window [Src]** (exact sign-flip p per group, exploratory; small groups):
| Group | Tasks | Δ_L (points; up/down) | p | Δ_P (points; up/down) | p |
|---|---|---|---|---|---|
| COMPARISON | 21 | −4.8 (6/8) | 0.585 | +15.5 (9/3) | 0.072 |
| NUMERIC | 12 | −2.1 (0/1) | 1.0 | −4.2 (0/2) | 0.5 |
| LABEL | 4 | −6.2 (0/1) | 1.0 | +43.8 (4/0) | 0.125 |
| USER | 3 | 0.0 (0/0) | 1.0 | +25.0 (3/0) | 0.25 |
| Window 1 | 20 | −3.8 (5/6) | 0.704 | +10.0 (7/4) | 0.254 |
| Window 2 | 20 | −3.8 (1/4) | 0.375 | +16.2 (9/1) | 0.016 |

**Per subset [Src]:** original 20 tasks d0(L) 33.8 / d1 31.2 points (Δ_L −2.5; 4 up, 3 down); new 20 tasks 50.0 / 45.0 (Δ_L −5.0; 2 up, 7 down).

**Process measures per depth (160 runs each) [Src]:**
| | Turns per run | Timeouts | Ran out of turns | Chars printed per turn | Seconds per run (mean / max) | Sub-calls |
|---|---|---|---|---|---|---|
| d0(P), v5 | 4.64 | 0 | 6 | 401.8 | 46.2 / 978.0 | none |
| d0(L), v5 | 4.75 | 0 | 2 | 998.8 | 61.5 / 825.8 | 12,721 blocked |
| d1, Step A | 5.12 | 0 | 9 | 1,414.9 | 87.7 / 884.9 | 12,380 attempted, 12,360 completed, 20 failed; 87 of 160 runs with a completed sub-call |

Sub-calls per task and seed (attempted, completed, failed) are listed in the appendix. Per run: 73 of 160 made no sub-call, 53 made 1–20, 8 made 21–387, 21 made 388–399 (about one per context line) and 5 made 400 or more; 5 of 40 tasks never sub-called in any seed. [Src]

## Failed sub-calls (20 of 12,380)
- **Established [Src]:** all 20 belong to one `llm_query_batched` call of exactly 20 prompts in run t26 seed 2; it was the run's first batched call, at the start of its only sub-calling code block (turn 4), followed by 20 more batches that all completed. vLLM received 13,181 requests = completed 13,181 (0 aborted, 0 non-200) = root iterations + logged sub-calls + sanity check, so the 20 failed calls never reached the server. The model did not print the results and the runner recorded only counts, so the error text was not preserved.
- **Possible paths [Src, from code at d04208a]:** (1) an exception on the REPL → handler socket (`send_lm_request_batched` returns "Error: Request failed: …" for every prompt); (2) a whole-request error inside the handler; (3) every `acompletion` failing before its request is sent. A mock test found that when every prompt of a batch fails and the sub-client has had no successful call yet, `LMHandler._handle_batched` itself raises `AttributeError` in `get_last_usage()` (`last_prompt_tokens` not set), so the per-prompt errors are replaced by that one error — consistent with a failure of a run's first batch, but it does not explain why the requests were not sent.
- **Cause: [Unv].** From 2026-10-27 the runner records, for every failed sub-call, the exception type and the first 200 characters of the error text (never the prompt), at the socket, client and handler level (`experiments/rlm-repro/tools/test_subcall_errors.py`, 13 checks pass).

## Limits
- **One model and one setting:** Qwen3-4B-Instruct-2507; 16K-token inputs, inside the model's window (Alizadeh's "< 131K" regime); one read budget (20,000-character cut, 12-turn cap shown as "Turn i/12"). It says nothing about the truncation or iteration-cap parts of Gap 1, longer inputs, larger models, or the papers' setups. [Syn]
- **Arm P as implemented:** d0(P) uses an adapted version of Zhang App. C (2) plus the library's metadata message (with its "sub-LLM" sentence); Δ_P inherits this ([v5-option-h.md](v5-option-h.md), "Arm P fidelity"). Δ_L, the confirmatory comparison, is prompt-matched. [Src]
- **"Not detected" ≠ "no effect":** the bootstrap interval for Δ_L (exploratory) runs from −10.6 to +2.5 points; effects in that range are compatible with the data. [Syn]
- **d0 from another session:** d0(L) and d0(P) come from the v5 session; seeded depth-0 runs were reproducible across sessions (v5 vs. v4), but depth 1 has not been checked for that. [Src]/[Hyp]

## Pointers
- LOG.md: "Step A pre-registered", "Step A = Kaggle version 7", "Step A exploratory analyses and sub-call error recording".
- Outputs (relative to `experiments/rlm-repro/`): `outputs/stepA/` (`env.json`, `timings.json`, `data_versions.json`, freezes, `rlm-feasibility.log`, `worker.log`), `outputs/stepA_kernel.log`. Not in git: `outputs/stepA/results.jsonl`, trajectories, vLLM log (dataset text); in the backup archive of 2026-10-27b.

## Appendix: `stepa_analysis.py` output, verbatim
```
{
 "tasks_complete": 40,
 "tasks_incomplete": [],
 "duplicate_runs_ignored": {
  "v5_P": 0,
  "v5_L": 0,
  "stepA": 0
 },
 "fully_correct_points_seed_averaged": {
  "d0_P (v5)": 25.0,
  "d0_L (v5)": 41.9,
  "d1 (Step A)": 38.1
 },
 "fully_correct_per_seed_d1": {
  "1": 15,
  "2": 15,
  "3": 12,
  "4": 19
 },
 "confirmatory_test_2_delta_L": {
  "effect_fc_points": -3.8,
  "tasks_up": 6,
  "tasks_down": 10,
  "tasks_tied": 24,
  "p_exact": 0.373169,
  "effect_mean_score_points": -2.8,
  "p_mean_score_monte_carlo": 0.422893,
  "tasks_up_ids": [
   "t02",
   "t03",
   "t13",
   "t15",
   "t19",
   "t32"
  ],
  "tasks_down_ids": [
   "t11",
   "t12",
   "t14",
   "t16",
   "t17",
   "t20",
   "t22",
   "t23",
   "t28",
   "t31"
  ]
 },
 "confirmatory_test_1_G2_recomputed": {
  "effect_fc_points": 16.9,
  "tasks_up": 21,
  "tasks_down": 4,
  "tasks_tied": 15,
  "p_exact": 0.000328,
  "effect_mean_score_points": 16.6
 },
 "holm": {
  "G2": {
   "p": 0.000328,
   "alpha": 0.025,
   "rejected": true
  },
  "StepA": {
   "p": 0.373169,
   "alpha": 0.05,
   "rejected": false
  }
 },
 "G3": {
  "tasks_with_completed_subcall_in_ge_2_of_4_seeds": 31,
  "threshold": 5,
  "passed": true,
  "reading": "recursion effect"
 },
 "mde_caveat": "MDE caveat: depth-1 noise is unknown (no reliable earlier depth-1 data); if it equals depth-0 noise, the model-based MDE at 40 tasks x 4 seeds is ~13 points (results/power-mde-16k.md). A non-significant result means \"no effect >= the MDE detected\", not \"no effect\".",
 "exploratory": {
  "delta_P = d1 - d0(P)": {
   "effect_fc_points": 13.1,
   "tasks_up": 16,
   "tasks_down": 5,
   "tasks_tied": 19,
   "p_exact": 0.010267,
   "effect_mean_score_points": 13.8
  },
  "identity_check_deltaP_minus_deltaL_points": 16.9,
  "process_d0_P": {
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
  "process_d0_L": {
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
  },
  "per_subset": {
   "original_20": {
    "tasks": 20,
    "d0_L_points": 33.8,
    "d1_points": 31.2,
    "delta_L_points": -2.5,
    "up": 4,
    "down": 3
   },
   "new_20": {
    "tasks": 20,
    "d0_L_points": 50.0,
    "d1_points": 45.0,
    "delta_L_points": -5.0,
    "up": 2,
    "down": 7
   }
  },
  "subcalls_per_task_seed_[attempted,completed,failed]": {
   "t01": {
    "1": [
     5,
     5,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     180,
     180,
     0
    ],
    "4": [
     394,
     394,
     0
    ]
   },
   "t02": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     388,
     388,
     0
    ],
    "3": [
     776,
     776,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t03": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     388,
     388,
     0
    ],
    "4": [
     388,
     388,
     0
    ]
   },
   "t04": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     80,
     80,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     1,
     1,
     0
    ]
   },
   "t05": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     388,
     388,
     0
    ],
    "3": [
     392,
     392,
     0
    ],
    "4": [
     9,
     9,
     0
    ]
   },
   "t06": {
    "1": [
     388,
     388,
     0
    ],
    "2": [
     388,
     388,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     8,
     8,
     0
    ]
   },
   "t07": {
    "1": [
     4,
     4,
     0
    ],
    "2": [
     388,
     388,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     776,
     776,
     0
    ]
   },
   "t08": {
    "1": [
     388,
     388,
     0
    ],
    "2": [
     388,
     388,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t09": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     21,
     21,
     0
    ],
    "3": [
     392,
     392,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t10": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t11": {
    "1": [
     14,
     14,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     14,
     14,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t12": {
    "1": [
     1,
     1,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     14,
     14,
     0
    ]
   },
   "t13": {
    "1": [
     14,
     14,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     5,
     5,
     0
    ],
    "4": [
     14,
     14,
     0
    ]
   },
   "t14": {
    "1": [
     14,
     14,
     0
    ],
    "2": [
     14,
     14,
     0
    ],
    "3": [
     84,
     84,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t15": {
    "1": [
     10,
     10,
     0
    ],
    "2": [
     14,
     14,
     0
    ],
    "3": [
     14,
     14,
     0
    ],
    "4": [
     14,
     14,
     0
    ]
   },
   "t16": {
    "1": [
     10,
     10,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     14,
     14,
     0
    ],
    "4": [
     14,
     14,
     0
    ]
   },
   "t17": {
    "1": [
     14,
     14,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     14,
     14,
     0
    ]
   },
   "t18": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     14,
     14,
     0
    ],
    "3": [
     14,
     14,
     0
    ],
    "4": [
     14,
     14,
     0
    ]
   },
   "t19": {
    "1": [
     2,
     2,
     0
    ],
    "2": [
     5,
     5,
     0
    ],
    "3": [
     5,
     5,
     0
    ],
    "4": [
     14,
     14,
     0
    ]
   },
   "t20": {
    "1": [
     1,
     1,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     14,
     14,
     0
    ]
   },
   "t21": {
    "1": [
     428,
     428,
     0
    ],
    "2": [
     1,
     1,
     0
    ],
    "3": [
     11,
     11,
     0
    ],
    "4": [
     10,
     10,
     0
    ]
   },
   "t22": {
    "1": [
     392,
     392,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     5,
     5,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t23": {
    "1": [
     21,
     21,
     0
    ],
    "2": [
     776,
     776,
     0
    ],
    "3": [
     388,
     388,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t24": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t25": {
    "1": [
     3,
     3,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     4,
     4,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t26": {
    "1": [
     15,
     15,
     0
    ],
    "2": [
     408,
     388,
     20
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t27": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     392,
     392,
     0
    ],
    "3": [
     388,
     388,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t28": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     10,
     10,
     0
    ],
    "3": [
     4,
     4,
     0
    ],
    "4": [
     3,
     3,
     0
    ]
   },
   "t29": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t30": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     388,
     388,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     1,
     1,
     0
    ]
   },
   "t31": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     17,
     17,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t32": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     80,
     80,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t33": {
    "1": [
     1,
     1,
     0
    ],
    "2": [
     388,
     388,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     5,
     5,
     0
    ]
   },
   "t34": {
    "1": [
     20,
     20,
     0
    ],
    "2": [
     24,
     24,
     0
    ],
    "3": [
     1,
     1,
     0
    ],
    "4": [
     100,
     100,
     0
    ]
   },
   "t35": {
    "1": [
     388,
     388,
     0
    ],
    "2": [
     388,
     388,
     0
    ],
    "3": [
     5,
     5,
     0
    ],
    "4": [
     2,
     2,
     0
    ]
   },
   "t36": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     3,
     3,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t37": {
    "1": [
     2,
     2,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     388,
     388,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t38": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t39": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     0,
     0,
     0
    ]
   },
   "t40": {
    "1": [
     0,
     0,
     0
    ],
    "2": [
     0,
     0,
     0
    ],
    "3": [
     0,
     0,
     0
    ],
    "4": [
     1,
     1,
     0
    ]
   }
  }
 }
}

Confirmatory test 2 (Δ_L = d1 − d0(L), 40 tasks x 4 seeds): effect -3.8 points, exact p = 0.3732, Holm alpha 0.05 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); G3: 31 tasks -> recursion effect
```
