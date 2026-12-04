# Harness-labelled context (Kaggle version 31; 1.10 GPU-h)

**Status: STOP (pre-registered in `92b9a5e`, approved in `97e8a55`; one session).**
- **The question:** does the root answer more questions correctly when the harness has already labelled every line (the sub-model labels each line, the harness writes the labels into the context) and the root only has to count?
- **Primary test:** HL − d1 on the 24 comparison tasks × 4 seeds = **+10.4167 points** (+10 of 96 runs; fully correct HL 57 / d1 47), 11 tasks up / 8 down / 5 tied, exact p = 0.361523; Holm not rejected → **STOP**: "no difference ≥ the MDE" (about 18.3 points), not "no effect".
- **Secondary test:** HL − d1 on all 40 tasks = +7.5000 points (+12 of 160; 73 / 61), p = 0.277405; Holm not rejected.
- **Infrastructure:** valid. All 170 registered runs are present and `ok`; every one of the 160 HL runs had its context labelled (388 data lines, 43 or 48 "unknown").
- **Descriptive, no decision:** the HL root used the label field in 130 of 160 runs (d1 base 2 of 160), made almost no sub-calls (3 in total), and ran about a quarter as long per run as d1 (mean 18.6 s against 86.7 s).

[Src] `experiments/rlm-repro/outputs/hl_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Harness-labelled context"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses, replies or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Origin:** the mentor's reply of 2026-12-03 17:30 (`docs/decision-log.md`): the harness may ask the sub-model for every line's label so that the root only counts; the priority is to show that splitting responsibility between the LLM and the harness brings a real benefit.
- **Setting:** Qwen3-4B-Instruct-2507 at cdbee75, trec_coarse 16K (2 windows of 388 data lines), the 40 option-H tasks × seeds 1–4, depth 1 with sub-calls served, a 20,000-character cut, 12 turns, a 900 s task timeout. The runner is version 29's lh-a runner plus the edits E1–E5 of `tools/hl_build.py`.
- **Arm HL (160 runs):**
  - the library's default depth-1 prompt, byte for byte, plus one data entry in the library's custom-tools section: `label_field` = " || Label: ", entry line 179 characters, section 228 characters at character 1,333; final prompt 5,585 characters, sha256 `4236eddf…`;
  - the REPL `context` = the window's text with " || Label: <label>" at the end of each of the 388 data lines;
  - the labels are the full-coverage replay's W0 seed-1001 replies (R1-keyed, same model), the same for every task and seed of a window. 91 of 776 lines (11.7%) carry "unknown"; accuracy on the readable lines is 81.0%. No helper function is added.
- **d1 (control):** the 160 d1 runs of versions 27/28 (another session; known results).
- **Session-drift check:** 10 d1 runs in the HL session (version 29's sample), each right before its pair's HL run.
- **Reference without a root (offline):** the harness-only pipeline, which counts the same labels in code (`tools/ads_sim.b_all`): 18 of 24 comparison tasks, 1 of 12 count_one, 4 label_independent tasks not covered.
- **Tests:** exact sign-flip per task, intention to treat; primary HL − d1 on the 24 comparison tasks; secondary on all 40; Holm at α = 0.05; GO iff the primary is rejected with HL above d1.
- **Decisions of the project lead (2026-12-04):**
  - keep the name `label_field`;
  - root characters in place of root tokens;
  - label-field use reported with its d1 base;
  - the section's own effect accepted under Limits.

## Session [Src]
`experiments/rlm-repro/LOG.md`, entries of 2026-12-04.

| Session | Kaggle version | Runner sha256 (`kernels pull`) | Runs | Status | Labelled-context check | Kernel clock | GPU-h (`kaggle quota`) |
|---|---|---|---|---|---|---|---|
| hl-a | 31 | `2c24db42…` (= registered), 149,037 bytes | 170 of 170 registered (160 HL, 10 d1; 0 missing, 0 extra, 0 duplicates, 0 skipped) | 170 `ok` | 160 of 160 HL runs `hl_label_ok` 1, 388 lines (80 with 43 unknown, 80 with 48); 160 log lines "ok=1", 0 "ok=0"; no d1 row with label fields | 3,969.2 s | 1.10 (14.50 → 15.60) |

- **Download:** 179 files, 79,535,333 bytes. Every one of the 170 trajectories is valid JSON lines with iteration records (HANDOFF §11), and no file is an error page.
- **Failures:** 0 crashes, 0 timeouts, 0 context overflows, 0 failed sub-calls, no run above 900 s (longest 134.1 s). No traceback, `infra_error`, out-of-memory, CUDA-error or skipped line in the worker, kernel and vLLM logs (counts only). Each of the 10 d1 runs ran directly before its pair's HL run.
- **Kernel clock:** 2026-12-03 23:22:10 – 2026-12-04 00:28:19 UTC (install 212.0 s, model download 32.1, vLLM start 125.0, sanity 1.2, worker 3,593.8).
- **Cost against the estimate:** 1.10 GPU-h, against a point estimate of 4.02 and an upper bound of 7.96. The estimate used version 29's H wall times; the HL runs were much shorter. Cap 34,800 s.

## Run of the analysis [Src]
- **Pinned files:** before the run, the sha256 of `tools/hl_analysis.py` `4ba5aea4…` and of its 11 pinned files matched the registered values, as did `hl_cost.py`, `test_hl.py`, `hl_mock_openai.py` and the replay's replies file.
- **Registered run:** the registered command was run once, 2026-12-04 07:48:00–07:48:08 +07: exit 0, stderr empty. Output in `outputs/hl_analysis.txt` (with an identical `.stdout`, plus `.stderr`, `.exit`, `.when`). No deviation.
- **Self-checks passed:**
  - version 26 reproduced;
  - versions 27/28: 61 of 160 and 47 of 96 reproduced, 158 of 160 equal to version 26;
  - the d1 sample;
  - harness-only 18 of 24 and 1 of 12;
  - the agreement measure equals fully correct in 76 of 76 d1 runs where the harness-only answer equals gold.
- **Arithmetic checks (post-run, scratch):**
  - up + down + tied = 11 + 8 + 5 = 24 and 13 + 9 + 18 = 40;
  - the exact p recomputed by counting sign assignments: primary 189,542 of 2^19 = 524,288 = 0.361523; secondary 1,163,520 of 2^22 = 4,194,304 = 0.277405.
  - **Holm-adjusted p:** the registered script prints only the Holm decision (not rejected for both). Holm from its two p values gives 0.554810 for both tests [Syn: 2 × 0.277405; the primary takes max(0.554810, 0.361523)].

## Tests [Src]
| Test | Fully correct HL / d1 | Difference (unrounded) | Tasks up / down / tied | Exact p | Holm-adjusted p [Syn] | Holm rejected | Reading |
|---|---|---|---|---|---|---|---|
| **Primary: HL − d1, 24 comparison tasks × 4 seeds** | 57 / 47 of 96 | **+10.4167 points** (= +10 / 96) | 11 / 8 / 5 | 0.361523 | 0.554810 | no | not detected |
| Secondary: HL − d1, 40 tasks × 4 seeds | 73 / 61 of 160 | +7.5000 points (= +12 / 160) | 13 / 9 / 18 | 0.277405 | 0.554810 | no | not detected |

**DECISION: STOP** (the primary test is not rejected under Holm). The MDE of the primary test is about 18.3 points, without noise between sessions.

## Three references by question type (descriptive) [Src]
Fully correct runs of d1 and HL (4 seeds per task); the harness-only pipeline gives one answer per task.

| Question type (scope group) | d1 (v27/28) | HL | Harness-only |
|---|---|---|---|
| compare_two (RELATIVE_FREQ, 21 tasks) | 40 / 84 (47.6%) | 50 / 84 (59.5%) | 16 / 21 (76.2%) |
| argmax (MOST_FREQ, 1 task) | 2 / 4 | 4 / 4 | 1 / 1 |
| argmin (LEAST_FREQ, 2 tasks) | 5 / 8 (62.5%) | 3 / 8 (37.5%) | 1 / 2 |
| **Comparison (24 tasks)** | **47 / 96 (49.0%)** | **57 / 96 (59.4%)** | **18 / 24 (75.0%)** |
| count_one (NUMERIC_ONE_CLASS, 12 tasks) | 0 / 48 (0.0%) | 2 / 48 (4.2%) | 1 / 12 (8.3%) |
| label_independent (3 MOST_FREQ, 1 SECOND_MOST_FREQ) | 14 / 16 | 14 / 16 | not covered (no counting rule) |
| All 40 tasks | 61 / 160 (38.1%) | 73 / 160 (45.6%) | – |

The per-type counts follow from the percentages and the strategy table of `outputs/hl_analysis.txt` (MOST_FREQ: d1 81.2% = 13 / 16, HL 93.8% = 15 / 16, of which argmax 2 and 4; SECOND_MOST_FREQ 3 / 4 in both arms). They add up to the totals: d1 47 + 0 + 14 = 61, HL 57 + 2 + 14 = 73.

## Cost per run (descriptive) [Src]
| Measure | HL | d1 (v27/28) |
|---|---|---|
| Completed sub-calls of the root per run: median / mean / p90 / max | 0.0 / 0.0 / 0 / 2 (3 in total, in 2 runs) | 1.0 / 94.8 / 388 / 2,995 (15,171 in total, in 87 runs) |
| Sub-call tokens of the root per run: median / mean / p90 / max | 0.0 / 310.0 / 0 / 32,430 | 319.5 / 14,784.5 / 35,183 / 164,976 |
| Root characters read and written per run (proxy for root tokens): median / mean / p10 / p90 / max | 28,237.0 / 33,564.5 / 22,269 / 42,124 / 241,066 | 44,822.5 / 79,670.8 / 18,518 / 213,833 / 614,188 |
| Wall time per run (s): median / mean / p90 / max | 16.0 / 18.6 / 21.0 / 134.1 | 47.25 / 86.7 / 185.7 / 866.9 |
| Mean turns; ran out of turns | 3.34; 1 | 5.09; 9 |

**The harness's labelling cost** is not part of the HL session. It comes from the replay's W0 seed-1001 requests, attributed per window by the share of its items:

| Window | Requests | Completion tokens | Prompt characters | Unknown lines |
|---|---|---|---|---|
| 1 | 39.1 | 1,881 | 31,907 | 43 of 388 |
| 2 | 38.9 | 1,881 | 31,815 | 48 of 388 |

- Prompt tokens of these requests were not recorded by the replay.
- In a harness that runs for real, each task would label its window again: about 39 requests and 1,881 completion tokens per task, on top of the HL root's cost above.

## Descriptive (no decision) [Src]
**Use of the label field** (root code holding "|| Label" or "label_field"):
- HL: **130 of 160** runs.
- d1 (base): 2 of 160 runs.

**Agreement with the harness-only answer** (runs whose answer would be fully correct if the harness-only answer were gold):

| Scope | HL | d1 |
|---|---|---|
| 24 comparison tasks (96 runs; all with a harness-only answer) | **76 of 96** | 43 of 96 |
| 40 tasks (160 runs) | 105 of the 144 runs with a harness-only answer | 43 of 144 |
| Runs without a harness-only answer (the 4 label_independent tasks) | 16 | 16 |

**Main strategy** (rules of `tools/kb_root_behaviour.py`, with the group "label_field" first; runs (fully correct / runs)):

| Arm, group | label_field | Numbered batches | Per question | Passages | Self-labelled | No sub-call | Other |
|---|---|---|---|---|---|---|---|
| HL, comparison (96) | 82 (45/82) | 0 | 0 | 0 | 9 (8/9) | 5 (4/5) | 0 |
| HL, count_one (48) | 47 (1/47) | 0 | 0 | 0 | 0 | 1 (1/1) | 0 |
| HL, label_independent (16) | 1 (1/1) | 0 | 0 | 0 | 0 | 15 (13/15) | 0 |
| d1, comparison (96) | 0 | 0 | 34 (15/34) | 9 (6/9) | 44 (21/44) | 5 (3/5) | 4 (2/4) |
| d1, count_one (48) | 2 (0/2) | 1 (0/1) | 16 (0/16) | 9 (0/9) | 5 (0/5) | 11 (0/11) | 4 (0/4) |
| d1, label_independent (16) | 0 | 0 | 1 (1/1) | 0 | 1 (0/1) | 14 (13/14) | 0 |

**Other descriptive measures:**
- **count_one:** HL − d1 = +4.2 points (2 of 48 runs against 0), 1 task up / 0 down / 11 tied, exact p = 1.0 (no Holm).
- **Session drift:** the 10 d1 runs of the HL session had the same fully correct status as versions 27/28 in **10 of 10**.
- **Process:** HL 160 runs `ok`, 0 timeouts; d1 160 `ok`, 20 failed sub-calls.

## Reading [Syn]
- **Decision:** the primary difference, +10.4 points on the comparison tasks, is below the MDE of about 18.3 points and not significant (p = 0.36; Holm 0.55). By the registered rule this is a STOP. It is not evidence of "no effect".
- **Division of labour:** the HL roots took up the split. 130 of 160 used the label field, sub-calls almost vanished (3 against 15,171), and the runs were about 4.7 times shorter on average.
- **Agreement with the harness-only answer:** HL agrees on 76 of 96 comparison runs, against 43 for d1. HL's fully correct share on the comparison tasks (59.4%) stays below the harness-only pipeline on the same labels (75.0%).
- **count_one:** stays near 0 for every pipeline. Exact counts suffer from every label error and every "unknown" line.

## Limits (as registered)
- **The harness knows OOLONG's format:** it splits lines by "|| Instance:" and reads the label set from the first line. Both rules are fixed and use no gold, but they are specific to this dataset.
- **Labels shared across tasks:** every task and seed of a window sees the same labels, so the 4 seeds of HL vary only in the root; label errors are correlated across the tasks of a window.
- **Another session for the control:** d1 comes from versions 27/28. Drift was small between versions 26 and 27/28 (158 / 160), and 10 of 10 here, but the 10-run check is descriptive and too small to bound it.
- **Power:** the MDE is about 18.3 points on the primary test, without noise between sessions. A STOP can occur even if the method helps.
- **The sub-model's labels are partly wrong:** about 81.0% accuracy on readable items, and 11.7% of lines are "unknown". The harness-only pipeline with these labels reaches 75.0% of comparison tasks and 8.3% of count_one tasks.
- **The labelling cost is not spent in the session:** it comes from the replay (one labelling per window); a real harness labels again for each task.
- **Root tokens are not measured directly:** characters are a proxy (decision 2).
- **The data entry is also text in the prompt:** HL − d1 contains the effect of the labels AND of the 228-character section that describes them (decision 4).
- **Sample:** Qwen3-4B, trec_coarse 16K, 2 context windows; post hoc motivation (after versions 29 and 30).
- **Added after the run:**
  - the Holm-adjusted p values are computed from the script's p values, because the registered script prints only the decision;
  - the per-type run counts are derived from the printed percentages.
