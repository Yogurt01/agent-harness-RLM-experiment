# Stage diagnosis of d1 traces: results (2026-12-11)

**Status:** descriptive; no test, no decision. Scheme and validation design: [docs/stage-diagnosis-scheme.md](../docs/stage-diagnosis-scheme.md) (committed before the run, `d069881`). Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by the tools named below. Aggregates only: no context line, question, label name, answer, prompt, code or model text.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is diagnosed or used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Run [obs]
- `tools/stage_diagnosis.py`: committed sha256 `91ca5cae…` checked (equal to `HEAD`), `RUN = True` (sha256 `e93a40226100617d6726259a782cae1b30982595786e0b149b85076674aac7b2`); run **once** on 2026-12-11 15:26:31–15:27:56 +07 (85.4 s), exit 0; output `experiments/rlm-repro/outputs/stage_diagnosis.json` (stderr holds only the timing line). No rerun.
- `tools/stage_validation.py` (sha256 `2a10585c…`): run **once**, 2026-12-11, 221.8 s, exit 0; output `outputs/stage_validation.json`; its recomputed primary-stage counts equal those of the stage-diagnosis output for every set (built-in check). 673 mutants written to `../analysis-raw/stage-mutation/` (outside the repository).
- **Amendment before the run** (recorded in LOG.md and the scheme §6): the G output keys became `G:ag`, `G:ya`, `G:sp`, because the key "G:spam" names a label and the tool's own output scan would have refused the output. No detector, rule or set changed.
- The stage-diagnosis output also holds the secondary sets `stepA_16K` and `wrep_16K` (in the tool's committed set list); they are not part of the order and are not reported here.

**Runs.** 478 primary d1 runs (S1 16K 160, K131 160, G agnews 38, yahoo 88, spam 32). **458 diagnosed**; 20 not diagnosable (question kinds outside the scope rule of `tools/subcall_repeat_analysis.py`: S1 16 runs, K131 4), all with trajectories.

**Correct by the tool against the registered score [obs]** (one ad hoc count, recorded in LOG.md): the tool calls a run correct when its answer form (`norm_answer`) equals the gold. On the 458 diagnosed runs it agrees with the registered score on **450**; **7** runs scored correct are counted wrong by the tool (S1 4, K131 2, spam 1) and **1** run scored wrong is counted correct (S1). The 290 "wrong" runs below therefore include those 7 runs.

## 1. Primary stage of wrong runs (rule H → A → P → D → unknown) [obs]
| Set | Runs diagnosed | Correct | Wrong | H | A | P | D | unknown |
|---|---|---|---|---|---|---|---|---|
| S1 16K | 144 | 44 | 100 | 1 (1.0%) | 1 (1.0%) | 42 (42.0%) | 48 (48.0%) | 8 (8.0%) |
| K131 | 156 | 50 | 106 | 2 (1.9%) | 1 (0.9%) | 44 (41.5%) | 51 (48.1%) | 8 (7.5%) |
| G agnews | 38 | 21 | 17 | 1 (5.9%) | 2 (11.8%) | 1 (5.9%) | 12 (70.6%) | 1 (5.9%) |
| G yahoo | 88 | 38 | 50 | 0 (0.0%) | 1 (2.0%) | 8 (16.0%) | 41 (82.0%) | 0 (0.0%) |
| G spam | 32 | 15 | 17 | 1 (5.9%) | 0 (0.0%) | 1 (5.9%) | 14 (82.4%) | 1 (5.9%) |
| **Pooled** | 458 | 168 | 290 | 5 (1.7%) | 5 (1.7%) | 96 (33.1%) | 166 (57.2%) | 18 (6.2%) |

## 2. Flags in correct and wrong runs (pooled; a run can carry several flags) [obs]
The last column is the share among wrong runs divided by the share among correct runs (> 1: the flag is more frequent in wrong runs).

| Flag | Correct runs (n = 168) | Wrong runs (n = 290) | Share wrong ÷ share correct |
|---|---|---|---|
| `A_cf_correct` | 24 (14.3%) | 5 (1.7%) | 0.12 |
| `A_code_ne_cf` | 0 (0.0%) | 5 (1.7%) | ∞ |
| `A_hand_copied` | 2 (1.2%) | 4 (1.4%) | 1.16 |
| `D_coverage_lt_1` | 101 (60.1%) | 194 (66.9%) | 1.11 |
| `D_keyword` | 35 (20.8%) | 51 (17.6%) | 0.84 |
| `H_answer_dict_misuse` | 0 (0.0%) | 0 (0.0%) | – |
| `H_answer_ne_code` | 11 (6.5%) | 67 (23.1%) | 3.53 |
| `H_answer_typed` | 67 (39.9%) | 107 (36.9%) | 0.93 |
| `H_default_answer` | 5 (3.0%) | 18 (6.2%) | 2.09 |
| `H_final_misuse` | 0 (0.0%) | 0 (0.0%) | – |
| `H_final_var_misuse` | 0 (0.0%) | 0 (0.0%) | – |
| `H_out_of_turns` | 5 (3.0%) | 18 (6.2%) | 2.09 |
| `H_plan_as_answer` | 5 (3.0%) | 22 (7.6%) | 2.55 |
| `H_repeat_phase` | 9 (5.4%) | 10 (3.4%) | 0.64 |
| `H_truncated` | 2 (1.2%) | 4 (1.4%) | 1.16 |
| `P_not_evaluable` | 53 (31.5%) | 104 (35.9%) | 1.14 |
| `P_wrong_in_scope` | 58 (34.5%) | 103 (35.5%) | 1.03 |
| `S_no_definitions` | 80 (47.6%) | 143 (49.3%) | 1.04 |
| `S_no_label_list` | 5 (3.0%) | 15 (5.2%) | 1.74 |
| `S_none` | 75 (44.6%) | 130 (44.8%) | 1.00 |
| `S_per_line` | 35 (20.8%) | 49 (16.9%) | 0.81 |
| `S_repeats` | 28 (16.7%) | 36 (12.4%) | 0.74 |

Per set (correct / wrong runs with the flag):

| Flag (correct / wrong) | S1 16K | K131 | G agnews | G yahoo | G spam |
|---|---|---|---|---|---|
| `A_cf_correct` | 9 / 1 | 6 / 1 | 6 / 2 | 3 / 1 | 0 / 0 |
| `A_code_ne_cf` | 0 / 3 | 0 / 2 | 0 / 0 | 0 / 0 | 0 / 0 |
| `A_hand_copied` | 1 / 2 | 1 / 1 | 0 / 1 | 0 / 0 | 0 / 0 |
| `D_coverage_lt_1` | 26 / 56 | 28 / 67 | 13 / 14 | 20 / 42 | 14 / 15 |
| `D_keyword` | 13 / 17 | 11 / 15 | 9 / 9 | 0 / 8 | 2 / 2 |
| `H_answer_dict_misuse` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `H_answer_ne_code` | 4 / 32 | 2 / 33 | 2 / 1 | 0 / 0 | 3 / 1 |
| `H_answer_typed` | 24 / 46 | 15 / 24 | 5 / 7 | 21 / 23 | 2 / 7 |
| `H_default_answer` | 2 / 7 | 1 / 7 | 0 / 1 | 2 / 1 | 0 / 2 |
| `H_final_misuse` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `H_final_var_misuse` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `H_out_of_turns` | 2 / 7 | 1 / 7 | 0 / 1 | 2 / 1 | 0 / 2 |
| `H_plan_as_answer` | 1 / 5 | 2 / 13 | 0 / 1 | 2 / 1 | 0 / 2 |
| `H_repeat_phase` | 2 / 4 | 2 / 6 | 2 / 0 | 2 / 0 | 1 / 0 |
| `H_truncated` | 1 / 1 | 0 / 1 | 1 / 1 | 0 / 1 | 0 / 0 |
| `P_not_evaluable` | 10 / 32 | 22 / 59 | 3 / 2 | 17 / 9 | 1 / 2 |
| `P_wrong_in_scope` | 14 / 44 | 20 / 46 | 5 / 3 | 19 / 9 | 0 / 1 |
| `S_no_definitions` | 20 / 55 | 30 / 70 | 9 / 5 | 20 / 11 | 1 / 2 |
| `S_no_label_list` | 3 / 2 | 1 / 13 | 0 / 0 | 1 / 0 | 0 / 0 |
| `S_none` | 19 / 39 | 13 / 27 | 12 / 12 | 17 / 38 | 14 / 14 |
| `S_per_line` | 14 / 36 | 0 / 1 | 6 / 3 | 15 / 9 | 0 / 0 |
| `S_repeats` | 4 / 9 | 16 / 24 | 2 / 0 | 5 / 2 | 1 / 1 |

## 3. Sub-call prompts without the label list or without definitions [obs]
| Set | Flag | Runs with flag | Correct with flag | Runs without | Correct without |
|---|---|---|---|---|---|
| S1 16K | `S_no_label_list` | 5 | 3 (60.0%) | 139 | 41 (29.5%) |
| S1 16K | `S_no_definitions` | 75 | 20 (26.7%) | 69 | 24 (34.8%) |
| K131 | `S_no_label_list` | 14 | 1 (7.1%) | 142 | 49 (34.5%) |
| K131 | `S_no_definitions` | 100 | 30 (30.0%) | 56 | 20 (35.7%) |
| G agnews | `S_no_label_list` | 0 | 0 (–) | 38 | 21 (55.3%) |
| G agnews | `S_no_definitions` | 14 | 9 (64.3%) | 24 | 12 (50.0%) |
| G yahoo | `S_no_label_list` | 1 | 1 (100.0%) | 87 | 37 (42.5%) |
| G yahoo | `S_no_definitions` | 31 | 20 (64.5%) | 57 | 18 (31.6%) |
| G spam | `S_no_label_list` | 0 | 0 (–) | 32 | 15 (46.9%) |
| G spam | `S_no_definitions` | 3 | 1 (33.3%) | 29 | 14 (48.3%) |
| **Pooled** | `S_no_label_list` | 20 | 5 (25.0%) | 438 | 163 (37.2%) |
| **Pooled** | `S_no_definitions` | 223 | 80 (35.9%) | 235 | 88 (37.4%) |

## 4. Sub-calls, lines per sub-call, coverage, keyword labelling [obs]
Sub-calls = completed sub-calls in the trajectory; coverage = share of matchable in-scope lines that occur in a context sub-call prompt (0 for runs without sub-calls).

| Set | Sub-calls per run: min / q1 / median / q3 / max | Runs with 0 / 1–10 / 11–50 / 51–200 / 201–1,000 / > 1,000 sub-calls | Lines per context sub-call: median / q3 / max; share = 1 | Coverage: mean; share = 1; share < 0.5 | Keyword-labelling runs |
|---|---|---|---|---|---|
| S1 16K | 0 / 0 / 4.0 / 15 / 2,995 | 58 / 29 / 26 / 4 / 26 / 1 | 1.0 / 1 / 388; 0.9796 | 0.4541; 0.4306; 0.5486 | 30 |
| K131 | 0 / 0 / 9.0 / 32 / 9,567 | 40 / 46 / 33 / 14 / 5 / 18 | 1.0 / 2 / 3,182; 0.6431 | 0.5336; 0.391; 0.4872 | 26 |
| G agnews | 0 / 0 / 0.0 / 10 / 392 | 24 / 5 / 1 / 7 / 1 / 0 | 1.0 / 1 / 168; 0.9324 | 0.3415; 0.2895; 0.6579 | 18 |
| G yahoo | 0 / 0 / 0.0 / 204 / 41,616 | 55 / 6 / 2 / 2 / 22 / 1 | 1.0 / 1 / 189; 0.9988 | 0.3249; 0.2955; 0.6705 | 8 |
| G spam | 0 / 0 / 0.0 / 0 / 266 | 28 / 3 / 0 / 0 / 1 / 0 | 1.0 / 1 / 265; 0.9664 | 0.0938; 0.0938; 0.9062 | 4 |
| **Pooled** | 0 / 0 / 2.0 / 21 / 41,616 | 205 / 89 / 62 / 27 / 55 / 20 | 1.0 / 1 / 3,182; 0.8 | 0.4218; 0.3559; 0.5852 | 86 |

## 5. P: accuracy of sub-call outputs [obs]
Per-line labels of in-scope lines that the tool could read from sub-call replies ("lines" replies), against gold. The harness figure is the 4B labelling of every line in the HA designs (different prompt, batches of 10, every line; not the same items) [Src: [def-labels-k131.md](def-labels-k131.md) "Labels before and after", parser 2, original prompt; [generalization-16k.md](generalization-16k.md) "Labels", 100 − items wrong over 4 sets].

| Set | Sub-call labels read | Right | d1 sub-call accuracy | Harness labelling accuracy (original prompt) |
|---|---|---|---|---|
| S1 16K | 7,671 | 5,657 | 73.75% | 80.82% |
| K131 | 55,082 | 41,453 | 75.26% | 80.89% |
| G agnews | 1,282 | 1,180 | 92.04% | 85.42% |
| G yahoo | 4,971 | 3,466 | 69.72% | 79.53% |
| G spam | 190 | 178 | 93.68% | 89.99% |
| **Pooled** | 69,196 | 51,934 | 75.05% | – |

Count replies ("counts" chunks) exact against the chunk's gold counts: S1 5.19%, K131 2.64%, agnews none, yahoo 0%, spam 2.94% of evaluable chunks [obs: `stage_diagnosis.json`].

## 6. A: the run's own sub-call outputs, aggregated correctly [obs]
- Wrong runs whose correct aggregation of their own sub-call outputs gives the gold answer (`A_cf_correct`): **5 of 290** (S1 1, K131 1, agnews 2, yahoo 1, spam 0); all 5 have primary stage A. The flag is set in 24 of 168 correct runs.
- `A_code_ne_cf` (code's value differs from the correct aggregation): 5 wrong runs, 0 correct runs.

## 7. H: correct value in the REPL, final answer wrong [obs]
**5 of 290** wrong runs (S1 1, K131 2, agnews 1, spam 1). Flags among these 5: `H_answer_ne_code` 5; `H_answer_typed` 2; `H_default_answer` 1; `H_out_of_turns` 1; `H_plan_as_answer` 1; `H_repeat_phase`, `H_truncated`, `H_answer_dict_misuse`, `H_final_misuse`, `H_final_var_misuse` 0. Every H run carries at least one H flag. FINAL / FINAL_VAR flags are 0 everywhere (the pinned library has no FINAL; see the scheme).

## 8. Oracle repair (offline) [obs]
| Set | Wrong | Rescued by H | by A | by P | P needs a rerun | Points H / A / P |
|---|---|---|---|---|---|---|
| S1 16K | 100 | 1 | 1 | 4 | 96 | 0.69 / 0.69 / 2.78 |
| K131 | 106 | 2 | 1 | 0 | 106 | 1.28 / 0.64 / 0.0 |
| G agnews | 17 | 1 | 2 | 0 | 17 | 2.63 / 5.26 / 0.0 |
| G yahoo | 50 | 0 | 1 | 0 | 50 | 0.0 / 1.14 / 0.0 |
| G spam | 17 | 1 | 0 | 0 | 17 | 3.12 / 0.0 / 0.0 |
| **Pooled** | 290 | 5 | 5 | 4 | 286 | 1.09 / 1.09 / 0.87 |

Points = rescued runs / all diagnosed runs of the set × 100 (accuracy points the step costs, as far as one repair alone can recover them).

Cross table (pooled): primary stage against the first repair that rescues (order H, A, P):

| Primary stage | First repair H | A | P | P needs a rerun | none |
|---|---|---|---|---|---|
| H | 5 | 0 | 0 | 0 | 0 |
| A | 0 | 5 | 0 | 0 | 0 |
| P | 0 | 0 | 4 | 92 | 0 |
| D | 0 | 0 | 0 | 166 | 0 |
| unknown | 0 | 0 | 0 | 18 | 0 |

- **Match:** of the 106 runs with primary stage H, A or P, the stage's own repair rescues **14** (H 5 of 5, A 5 of 5, P 4 of 96); no run is rescued by a repair of another stage.
- **P is mostly not evaluable offline:** 286 of 290 wrong runs need a rerun, because the counterfactual is not computable (sub-calls do not cover every in-scope line, or replies are not readable as labels) or the code's value differs from it. All 166 D runs and 18 unknown runs fall here.

## 9. Error injection into correct runs (168 runs, seed 20261211) [obs]
| Mutation → detector | Applied | Not applicable | Flagged mutants (TP) | Missed (FN) | Originals flagged (FP) | Precision (lower bound) | Recall |
|---|---|---|---|---|---|---|---|
| M1 repeated phase → `H_repeat_phase` | 93 | 75 | 93 | 0 | 9 | 0.9118 | 1.0 |
| M2 plan as answer → `H_plan_as_answer` | 168 | 0 | 168 | 0 | 5 | 0.9711 | 1.0 |
| M3 typed answer → `H_answer_typed` | 168 | 0 | 168 | 0 | 67 | 0.7149 | 1.0 |
| M4 label list removed → `S_no_label_list` | 76 | 92 | 76 | 0 | 1 | 0.987 | 1.0 |
| M5 keyword labelling → `D_keyword` | 168 | 0 | 168 | 0 | 35 | 0.8276 | 1.0 |

M3 also set `H_answer_ne_code` in 24 of 168 mutants (the code's last value is often not a parsable answer). Originals flagged (FP) are real occurrences in correct runs, not necessarily errors: e.g. 67 correct runs assign a literal to `answer["content"]`, 35 correct runs label by keyword. Recall is measured on the injected forms only (templates for M2, M3, M5) [Syn].

## 10. The G run with 41,616 sub-calls [obs]
G yahoo (seed 2): **primary stage P**; coverage 1.0; flags `P_wrong_in_scope`, `P_not_evaluable`, `S_per_line`, `S_repeats`, `S_no_definitions`; oracle repair: H no, A no, P needs a rerun. All 41,616 attempted sub-calls are in the trajectory. The largest runs of the other sets: K131 9,567 sub-calls (P), S1 2,995 (correct), agnews 392 (correct), spam 266 (P).

## Limits
- The detectors are automatic and were checked only on synthetic traces and on injected errors; the human agreement check was dropped on the project lead's order. The oracle repair can test H and A, and P only in 4 of 290 runs.
- The tool's answer form differs from the registered score in 8 of 458 runs (above).
- Sub-call accuracy counts only replies the tool could read as one label per line; 22,157 context sub-calls of the five sets were "not evaluable" (see `stage_diagnosis.json`).
- No cause is claimed beyond what the detectors measure.
