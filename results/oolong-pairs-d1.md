# OOLONG-Pairs: d1 baseline at 32K — result (2026-12-11)

**Status: INCOMPLETE (20 of 80 runs).** Descriptive baseline; no test, no decision. Registration: [docs/oolong-pairs-d1.md](../docs/oolong-pairs-d1.md) (`7d7527b`, approved `d73fef1`). Analysis design: [docs/stage-diagnosis-scheme.md](../docs/stage-diagnosis-scheme.md) "OOLONG-Pairs" (`d1573a1`, committed before the run). Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by `tools/opd1_analysis.py`. F1 is reported × 100. Aggregates only: no label name, question, line, pair, answer, prompt or code.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Run [obs]
- Kernel `bnnguynhu/rlm-oolong-pairs-d1` version 1, pushed 2026-12-11 15:19:00 +07, COMPLETE (checked 21:55:25 +07); `run_rlm.py` sha256 `ff27dda1…` as approved. Session 21,431 s; quota **5.95 GPU-h** (7.24 → 13.19 h; estimate 2.6, upper 5.2, cap 6 h).
- **20 of 80 runs** have a row: queries 01–05 × seeds 1–4 (19 ok, 1 `TimeoutExceededError` at 902.8 s); `ended_by` answer_ready 15, default_answer 4, none 1. All rows valid JSON; no response missing.
- **Why incomplete:** run `pairs_06` seed 1 started at 10:07:14 (kernel clock) and never ended; vLLM received **119,486 requests** from then until the session cap stopped the worker at 14:32:56. The 900 s task timeout did not stop it (it is checked between turns; G's d1 run of 10,477 s showed the same). The other 59 runs never started and have no row. Queries 06–20 (5 symmetric, all 10 asymmetric) have no data.
- Analysis: `tools/opd1_analysis.py` (sha256 `26d0d0fd…`), run once 2026-12-11, 4.3 s, exit 0; built-in check: the pair builder reproduces the gold file on window 0 (20 of 20). Output `experiments/rlm-repro/outputs/opd1_analysis.json`. Raw output in `../analysis-raw/oolong-pairs-d1/` (not committed).
- **Deviation:** the registration asked for the analysis tool before the download; the project lead's order put the download first. The tool was written after the download but before any response was read or scored, and committed before its run.

## F1 (registered rule) [obs]
- **Executed runs (20): mean F1 17.78, median 1.53** (min 0, max 82.35); precision mean 40.66, recall mean 15.58. Looser pattern (pairs without parentheses): mean 17.80.
- **Intention to treat over the 80 planned runs** (60 without a row = 0): **4.45**. Benchmark score over 20 queries: not computable (15 queries without data).
- F1 = 0: **7 of 20** runs; F1 = 100: **0**; no pair parsed: 6.

| Query | Gold pairs | Mean parsed pairs | Mean F1 | Median F1 | Min | Max |
|---|---|---|---|---|---|---|
| 01 | 8,001 | 1,346.8 | 21.80 | 23.50 | 0.00 | 40.20 |
| 02 | 5,356 | 1,170.2 | 22.69 | 4.20 | 0.00 | 82.35 |
| 03 | 10,440 | 4,441.5 | 17.00 | 0.00 | 0.00 | 68.01 |
| 04 | 3,160 | 1,130.2 | 26.65 | 21.42 | 0.06 | 63.71 |
| 05 | 2,485 | 41 | 0.77 | 0.32 | 0.00 | 2.43 |

| Seed | Runs | Mean F1 | Median F1 | Min | Max |
|---|---|---|---|---|---|
| 1 | 5 | 18.13 | 0.06 | 0.00 | 82.35 |
| 2 | 5 | 11.34 | 2.43 | 0.00 | 40.20 |
| 3 | 5 | 7.55 | 0.64 | 0.00 | 28.96 |
| 4 | 5 | 34.09 | 38.75 | 0.00 | 68.01 |

## Cost per run [obs]
| Measure | Runs | Mean | Median | Min | Max |
|---|---|---|---|---|---|
| Sub-calls attempted | 20 | 148.6 | 36 | 0 | 787 |
| Sub-calls completed | 20 | 148.6 | 36 | 0 | 787 |
| Model calls (root + sub-calls; usage summary) | 19 | 154.2 | 32 | 2 | 787 |
| Input tokens (usage) | 19 | 40,678 | 32,716 | 1,609 | 96,909 |
| Output tokens (usage) | 19 | 7,829 | 2,433 | 17 | 69,147 |
| Wall seconds | 20 | 262.5 | 218.8 | 95.7 | 902.8 |
| Turns | 20 | 9.3 | 8.5 | 5 | 13 |

The timed-out run has no usage summary. The unfinished `pairs_06` seed 1 run is not in these rows (no row).

## Stage diagnosis (20 runs) [obs]
**F1 by workflow level** (W0 no context sub-call and no keyword labelling; W1 keyword labelling; W2 context sub-calls, coverage < 1; W3 coverage = 1):

| Level | Runs | Mean F1 | Median F1 |
|---|---|---|---|
| W0 | 2 | 0.00 | 0.00 |
| W1 | 2 | 19.69 | 19.69 |
| W2 | 4 | 19.10 | 4.20 |
| W3 | 12 | 19.99 | 5.34 |

**Flags by F1 group** (runs with F1 ≥ 50: 3; F1 < 50: 17):

| Flag | F1 ≥ 50 (n = 3) | F1 < 50 (n = 17) |
|---|---|---|
| `D_coverage_lt_1` | 1 | 7 |
| `D_keyword` | 0 | 5 |
| `S_none` | 0 | 3 |
| `S_per_line` | 0 | 0 |
| `S_repeats` | 2 | 6 |
| `S_no_label_list` | 0 | 1 |
| `S_no_definitions` | 3 | 11 |
| `P_wrong_in_scope` | 3 | 11 |
| `P_not_evaluable` | 1 | 10 |
| `H_answer_typed` | 0 | 2 |
| `H_answer_dict_misuse` | 0 | 0 |
| `H_default_answer` | 0 | 4 |
| `H_out_of_turns` | 0 | 4 |
| `H_truncated` | 0 | 3 |
| `H_repeat_phase` | 0 | 5 |
| `H_plan_as_answer_pairs` | 0 | 6 |
| `H_answer_ne_code_pairs` | 3 | 2 |
| `H_final_misuse`, `H_final_var_misuse` | 0 | 0 |

**Counterfactuals:**
- **D (gold labels on the lines each run read, pairs from those lines):** mean F1 76.24, median 100 (20 runs; a run that read every line gets 100 by construction). Mean gain over the run's own F1: +58.46. Of the 17 runs with F1 < 50, **12** would reach F1 ≥ 50 from the lines they read: the loss there comes after reading.
- **A (the run's own per-line sub-call labels, pairs by the rule):** computable in **12** runs; mean F1 32.77, median 21.55; mean gain over the run's F1 +7.79 (min −2.43, max +40.20). **None** of the low-F1 runs reaches F1 ≥ 50 with its own labels.
- Sub-call label accuracy (per-line replies read): 3,237 of 4,205 = **76.98%**.
- Runs without a completed sub-call: 3, all "never written" (no sub-call function in any code block).

## Beside S1 and K131 (same detectors) [obs]
S1 and K131 = the diagnosable runs of the first stage-diagnosis run and Follow-up 1 ([stage-diagnosis-d1.md](stage-diagnosis-d1.md)).

| Measure | S1 16K (144 runs) | K131 (156 runs) | OOLONG-Pairs 32K (20 runs) |
|---|---|---|---|
| Runs that never wrote a sub-call | 58 (40.3%) | 38 (24.4%) | 3 (15.0%) |
| Mean coverage of in-scope lines | 0.4541 | 0.5336 | 0.6742 |
| W0 / W1 / W2 / W3 | 45 / 24 / 13 / 62 (31.2 / 16.7 / 9.0 / 43.1%) | 38 / 17 / 40 / 61 (24.4 / 10.9 / 25.6 / 39.1%) | 2 / 2 / 4 / 12 (10 / 10 / 20 / 60%) |
| Sub-call label accuracy (per-line replies) | 73.75% | 75.26% | 76.98% |

## Limits
- 20 of 80 runs, 5 of 20 queries (all symmetric, queries 01–05), one window, one model; descriptive only. Queries 06–20 are untested.
- The runaway run used most of the session; no row for it, so it is in neither the F1 nor the diagnosis tables.
- The library prompt is not the paper's Qwen3-8B prompt (App. C 1d); the numbers are not comparable with the paper's table without that caveat ([docs/benchmark-feasibility.md](../docs/benchmark-feasibility.md) §4).
- No cause is claimed beyond what the detectors measure.
