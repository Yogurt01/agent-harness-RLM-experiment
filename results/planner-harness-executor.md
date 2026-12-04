# Planner + harness executor (Kaggle version 32; 0.24 GPU-h)

**Status: GO (pre-registered in `713efc6`, approved in `708c8a6`; one session).**
- **The question:** does an answer improve when the LLM only plans (which operation, which labels, which users) and code counts the labels and computes the answer?
- **Primary test:** HA − d1 on the 24 comparison tasks × 4 seeds = **+26.0417 points** (+25 of 96 runs; fully correct HA 72 / d1 47), 15 tasks up / 6 down / 3 tied, exact p = 0.041624; Holm-adjusted p = 0.047134, rejected at α = 0.05, HA above d1 → **GO**.
- **Secondary test:** HA − d1 on the 36 tasks with a counting rule = +20.1389 points (+29 of 144; 76 / 47), 16 / 6 / 14, p = 0.023567; Holm-adjusted p = 0.047134, rejected.
- **Infrastructure:** valid. All 144 registered runs are present and `ok`; each made one planner call, and no call failed.
- **Descriptive, no decision:** all 144 plans were readable; the HA answer equalled the harness-only answer in 144 of 144 runs. On all 40 tasks, with the 4 label_independent tasks counted as wrong for HA, HA − d1 is +9.3750 points (p = 0.334641), against HL − d1 +7.5000 (p = 0.277405).

[Src] `experiments/rlm-repro/outputs/ha_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Planner + harness executor"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses, plans, replies or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Origin:** the result of "Harness-labelled context" (version 31, STOP; [harness-labelled-context.md](harness-labelled-context.md)), after the mentor's reply of 2026-12-03 17:30 (`docs/decision-log.md`). In version 31 the HL root's answer agreed with the harness-only answer in 76 of 96 comparison runs.
- **Setting:** Qwen3-4B-Instruct-2507 at cdbee75 on vLLM, trec_coarse 16K (2 windows of 388 data lines), the 36 option-H tasks with a counting rule (24 comparison: compare_two 21, argmax 1, argmin 2; 12 count_one) × seeds 1–4. The runner is version 29's lh-a runner plus the edits A1–A5 of `tools/ha_build.py`; no RLM object is made in arm HA.
- **Arm HA (144 runs), per (task, seed):**
  - **planner:** one call of the served model with the root's sampling settings and the run's seed; system = a fixed prompt (1,163 characters, sha256 `e6faff48…`); user = the task's root prompt (instruction with the label set + question; 466–778 characters); no context;
  - **plan:** JSON with `operation` (compare_two / argmax / argmin / count_one / other), `labels`, `users` (missing = all lines); unreadable, invalid and "other" plans answer nothing and count as wrong (intention to treat);
  - **executor:** code counts arm HL's labels (full-coverage replay, W0 seed 1001; "unknown" counts for no label) over the in-scope lines and computes the answer with a copy of `answer_of`; response `Answer: <answer>`, scored by the runner's scorer.
- **d1 (control):** the d1 runs of versions 27/28 on the same 36 tasks (another session; known results).
- **References (no test):** HL of version 31; the harness-only pipeline (the same labels and the correct plan by construction).
- **Tests:** exact sign-flip per task, intention to treat; primary HA − d1 on the 24 comparison tasks; secondary on the 36 tasks; Holm at α = 0.05; GO iff the primary is rejected with HA above d1. MDE about 18.3 points at 24 × 4 and 13.4 at 36 × 4 (`tools/ha_mde.py`).
- **Decisions of the project lead (2026-12-04):**
  - a planner call that fails for good makes the session INVALID, a wrong plan counts as wrong;
  - a missing "users" key means all lines;
  - no d1 sample in this session;
  - the secondary test on 36 tasks, plus a descriptive 40-task comparison with the 4 label_independent tasks counted as wrong for HA;
  - ties and undefined scopes as drafted.

## Session [Src]
`experiments/rlm-repro/LOG.md`, entries of 2026-12-04.

| Session | Kaggle version | Runner sha256 (`kernels pull`) | Runs | Status | Planner calls | Kernel clock | GPU-h (`kaggle quota`) |
|---|---|---|---|---|---|---|---|
| ha-a | 32 | `25bb313b…` (= registered), 154,356 bytes | 144 of 144 registered (0 missing, 0 extra, 0 duplicates, 0 skipped) | 144 `ok`; `ha_label_ok` 1 in 144 | 1 per run: 144 "planner check" lines in `worker.log`, 144 trajectory files with 1 record each; vLLM log: 145 chat requests, all HTTP 200 (144 planner + 1 sanity); 0 failed for good | 854.9 s | 0.24 (15.60 → 15.84) |

- **Download:** 153 files, 451,837 bytes. Every JSON and JSON-lines file is valid (3 JSON files, 288 JSON lines: 144 result rows and 144 trajectory records; HANDOFF §11); no file was downloaded again.
- **Failures:** 0 tracebacks, `infra_error`, out-of-memory, CUDA-error, skipped or "Error" lines in the worker, kernel and vLLM logs (counts only). Every planner reply ended with finish reason "stop".
- **Kernel clock:** 2026-12-04 01:20:07 – 01:34:22 UTC (install 578.3 s, model download 41.4, vLLM start 115.0, sanity 1.2, worker 113.9).
- **Cost against the estimate:** 0.24 GPU-h, against a point estimate of 0.23 and an upper bound of 0.37. The run part was shorter than estimated (worker 113.9 s against 533 s) and the install longer (578.3 s; overhead estimate 282.6 s). Cap 2,400 s.

## Run of the analysis [Src]
- **Pinned files:** before the run, the sha256 of `tools/ha_analysis.py` `23f542a4…` and of its 12 pinned files (including `ha_build.py`, `ha_cost.py`, `ha_mde.py`, `power_mde.py`) matched the registered values, as did `test_ha.py` and `ha_mock_openai.py`; no change under `tools/` or `kernel/` since `708c8a6`.
- **Registered run:** the registered command was run once, 2026-12-04 17:33:55–17:34:04 +07: exit 0, stderr empty. Output in `outputs/ha_analysis.txt` (with an identical `.stdout`, plus `.stderr`, `.exit`, `.when`). No deviation.
- **Self-checks passed:**
  - version 26 reproduced;
  - versions 27/28: 61 of 160 and 47 of 96 reproduced, 158 of 160 equal to version 26;
  - HL of version 31: 73 of 160 and 57 of 96 reproduced;
  - harness-only 18 of 24 and 1 of 12;
  - the executor of the built runner with the correct plan: the harness-only answer in 36 of 36 tasks and the gold answer on gold labels in 36 of 36.
- **Arithmetic checks (post-run, scratch):**
  - up + down + tied = 15 + 6 + 3 = 24 and 16 + 6 + 14 = 36;
  - the exact p recomputed by counting sign assignments: primary 87,292 of 2^21 = 2,097,152 = 0.041624; secondary 98,846 of 2^22 = 4,194,304 = 0.023567 (equal to the script);
  - Holm-adjusted p computed from the two p values (the registered script prints only the decision): 2 × 0.023567 = 0.047134 for the smaller; max(0.047134, 0.041624) = 0.047134 for the larger [Syn];
  - the per-type run counts were taken directly from the rows (table below); their sums equal the tests' totals (72, 47, 57).

## Tests [Src]
| Test | Tasks | Fully correct HA / d1 | HA − d1 (unrounded) | Tasks up / down / tied | Exact p | Holm-adjusted p | Decision |
|---|---|---|---|---|---|---|---|
| **Primary:** comparison tasks, intention to treat | 24 | 72 / 47 of 96 | **+26.0417 points** (+25 / 96) | 15 / 6 / 3 | 0.041624 | 0.047134 | rejected → **GO** |
| Secondary: 36 tasks | 36 | 76 / 47 of 144 | +20.1389 points (+29 / 144) | 16 / 6 / 14 | 0.023567 | 0.047134 | rejected |

- The primary test is rejected with HA above d1: **GO** by the registered rule.
- The Holm-adjusted p of the primary test (0.047134) lies close to α = 0.05; the control comes from another session (see Limits).

## Four references by question type (descriptive) [Src]
Fully correct runs per (task, seed); the harness-only pipeline gives one answer per task. Counts from the rows of `outputs/kb`, `outputs/kb2`, `outputs/hl` and `outputs/ha` (post-run, scratch) and `tools/hl_prepare.py`.

| Question type (scope rule) | Tasks | d1 (v27/28) | HL (v31) | HA (v32) | Harness-only |
|---|---|---|---|---|---|
| compare_two | 21 | 40 / 84 (47.6%) | 50 / 84 (59.5%) | 64 / 84 (76.2%) | 16 / 21 (76.2%) |
| argmax | 1 | 2 / 4 | 4 / 4 | 4 / 4 | 1 / 1 |
| argmin | 2 | 5 / 8 | 3 / 8 | 4 / 8 | 1 / 2 |
| **Comparison** | 24 | **47 / 96 (49.0%)** | **57 / 96 (59.4%)** | **72 / 96 (75.0%)** | **18 / 24 (75.0%)** |
| count_one | 12 | 0 / 48 | 2 / 48 (4.2%) | 4 / 48 (8.3%) | 1 / 12 (8.3%) |

- HA's per-task result equals the harness-only result on every task: each HA run gave the harness-only answer (next section).
- The script's line "fully correct % by question type, harness-only" groups by the dataset's task type over all 40 tasks; its MOST_FREQ value (25.0) counts the 3 label_independent MOST_FREQ tasks (not covered) with the one argmax task. The table above uses the scope rule instead.

## All 40 tasks (descriptive; decision 4) [Src]
| Comparison | Tasks | Difference (unrounded) | Up / down / tied | Exact p (no Holm) |
|---|---|---|---|---|
| HA − d1, the 4 label_independent tasks counted as wrong for HA (16 runs scored 0) | 40 | +9.3750 points (+15 / 160) | 16 / 10 / 14 | 0.334641 |
| HL − d1 (version 31's secondary test) | 40 | +7.5000 points (+12 / 160) | 13 / 9 / 18 | 0.277405 |

- d1 is fully correct in 14 of the 16 label_independent runs; HA, outside its scope there, scores 0 by decision 4 [Src: [harness-labelled-context.md](harness-labelled-context.md), "Three references by question type"].

## HA − HL (descriptive, no decision) [Src]
| Comparison | Tasks | HA / HL fully correct | Difference (unrounded) | Up / down / tied | Exact p (no Holm) |
|---|---|---|---|---|---|
| HA − HL, comparison tasks | 24 | 72 / 57 of 96 | +15.6250 points (+15 / 96) | 9 / 2 / 13 | 0.028320 |
| HA − d1, count_one | 12 | 4 / 0 of 48 | +8.3333 points (+4 / 48) | 1 / 0 / 11 | 1.000000 |

- HL comes from version 31, another session; this comparison was registered as descriptive.

## Plans (descriptive) [Src]
| Group | Runs | ok | unparsable | invalid | other | no reply | Operation correct | Labels correct | Users correct | All three |
|---|---|---|---|---|---|---|---|---|---|---|
| Comparison | 96 | 96 | 0 | 0 | 0 | 0 | 96 | 92 | 96 | 92 |
| count_one | 48 | 48 | 0 | 0 | 0 | 0 | 48 | 48 | 48 | 48 |

- **Correct against the task type** from the dataset's metadata (`scope_rule` on the question, task and answer type; no gold answer). Labels in order for compare_two and count_one, as a set for argmax and argmin.
- **The 4 plans with other labels** are the 4 runs of the argmax task: the plan listed all 6 labels instead of the 5 named in the question (scratch check on codes). All 4 runs were fully correct, as were 68 of the 92 comparison runs with the correct plan.
- **Missing "users" key:** 0 of 144 plans (scratch count on the git-ignored trajectory files). No reply had text outside the JSON object or a code fence.
- **Answers:** 144 of 144 runs had an answer (no tie). The HA answer equalled the harness-only answer in 96 of 96 comparison runs and in 144 of 144 runs.

## Cost and time per run (descriptive) [Src]
| Measure | HA (v32, 36 tasks) | HL (v31, 40 tasks) | d1 (v27/28, 40 tasks) |
|---|---|---|---|
| LLM calls of the run | 1 planner call (no root loop, no sub-call) | root turns (mean 3.34) + 3 sub-calls in total | root turns (mean 5.09) + 15,171 sub-calls in total |
| Planner tokens per run: prompt median / mean / max | 423.0 / 418.1 / 455 | – | – |
| Planner tokens per run: completion median / mean / max | 23.0 / 25.1 / 44 | – | – |
| Sub-call tokens of the root per run: median / mean | – | 0.0 / 310.0 | 319.5 / 14,784.5 |
| Root characters read and written per run (proxy for root tokens): median / mean | – (planner input 466–778 characters) | 28,237.0 / 33,564.5 | 44,822.5 / 79,670.8 |
| Wall time per run (s): median / mean / max | 0.7 / 0.8 / 1.3 | 16.0 / 18.6 / 134.1 | 47.25 / 86.7 / 866.9 |

- HL and d1 figures are copied from [harness-labelled-context.md](harness-labelled-context.md), "Cost per run", and cover all 40 tasks, not the 36 of HA.
- **The harness's labelling cost** is not part of any of these sessions (HA and HL use the same labels): from the replay's W0 seed-1001 requests, about 39 requests and 1,881 completion tokens per 388-line window (window 1: 39.1 requests, 1,881 tokens, 31,907 prompt characters, 43 unknown; window 2: 38.9, 1,881, 31,815, 48). Prompt tokens of these requests were not recorded. A harness that runs for real labels again for each task: about 39 requests and 1,881 completion tokens per task, on top of the planner call.

## Descriptive (post hoc): robustness across label sets [Src]
**Post hoc and descriptive:** ordered by the project lead on 2026-12-04, after the result above was known; no Holm, no decision. [Src] `experiments/rlm-repro/outputs/ha_label_robustness.txt` (`tools/ha_label_robustness.py`, 0 GPU-h).
- **Method:** the executor of the registered HA runner is applied, with the plan that version 32's planner gave for each (task, seed), to each of the 20 stored S1 label sets of the full-coverage replay (batchings W0–W3 × seeds 1001–1005; one reply item per line; "unknown" counts for no label). The answer is scored by the runner's scorer. d1 = versions 27/28 (47 of 96 on the comparison tasks).
- **Self-checks passed:** every set gives one reply item to each of the 776 lines; the W0 seed-1001 codes equal arm HL's; with that set the executor reproduces version 32's score in 144 of 144 runs (72 of 96, 4 of 48).

| Label set | Comparison fully correct (of 96) | count_one (of 48) | HA − d1, comparison (points, runs) | Tasks up / down / tied | Exact p (no Holm) | Unknown lines (of 776) |
|---|---|---|---|---|---|---|
| W0 s1001 (arm HL's labels, as in version 32) | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.041624 | 91 |
| W0 s1002 | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.041624 | 93 |
| W0 s1003 | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.041624 | 95 |
| W0 s1004 | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.041624 | 94 |
| W0 s1005 | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.041624 | 94 |
| W1 s1001 | 60 | 4 | +13.5417 (+13) | 12 / 9 / 3 | 0.272594 | 89 |
| W1 s1002 | 60 | 4 | +13.5417 (+13) | 12 / 9 / 3 | 0.272594 | 90 |
| W1 s1003 | 56 | 4 | +9.3750 (+9) | 11 / 10 / 3 | 0.451096 | 91 |
| W1 s1004 | 60 | 4 | +13.5417 (+13) | 12 / 9 / 3 | 0.272594 | 90 |
| W1 s1005 | 64 | 4 | +17.7083 (+17) | 13 / 8 / 3 | 0.126722 | 89 |
| W2 s1001 | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.041624 | 85 |
| W2 s1002 | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.041624 | 93 |
| W2 s1003 | 68 | 4 | +21.8750 (+21) | 14 / 7 / 3 | 0.082470 | 95 |
| W2 s1004 | 68 | 4 | +21.8750 (+21) | 14 / 7 / 3 | 0.082470 | 94 |
| W2 s1005 | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.041624 | 86 |
| W3 s1001 | 80 | 4 | +34.3750 (+33) | 17 / 4 / 3 | 0.005509 | 81 |
| W3 s1002 | 76 | 4 | +30.2083 (+29) | 16 / 5 / 3 | 0.007545 | 85 |
| W3 s1003 | 76 | 4 | +30.2083 (+29) | 16 / 5 / 3 | 0.007545 | 84 |
| W3 s1004 | 72 | 4 | +26.0417 (+25) | 15 / 6 / 3 | 0.029670 | 83 |
| W3 s1005 | 80 | 4 | +34.3750 (+33) | 17 / 4 / 3 | 0.005509 | 85 |

| Over the 20 sets | Min | Median | Max |
|---|---|---|---|
| Comparison fully correct (of 96) | 56 | 72 | 80 |
| count_one (of 48) | 4 | 4 | 4 |
| HA − d1 on the comparison tasks (points) | +9.3750 | +26.0417 | +34.3750 |
| Exact p (descriptive) | 0.005509 | 0.041624 | 0.451096 |
| Unknown lines (of 776) | 81 | 90 | 95 |
| Label accuracy on all lines (%) | 71.5 | 72.2 | 73.3 |

- **HA above d1:** in 20 of 20 sets.
- **HA − d1 ≥ 18.3 points** (the registered MDE of the primary test): in **15 of 20** sets.
- **Exact p < 0.05:** in 13 of 20 sets (descriptive; not a test).
- **By batching** (comparison fully correct, seeds 1001–1005): W0 72, 72, 72, 72, 72; W1 60, 60, 56, 60, 64; W2 72, 72, 68, 68, 72; W3 80, 76, 76, 72, 80. The W1 sets are the lowest; all 5 W1 sets fall below the MDE, and none of the other 15 does.
- Counts move in steps of 4 because the planner's plan was correct in every run except the 4 runs of the argmax task, whose plans still gave the same answer; with one label set, all 4 seeds of a task get the same answer.
- The planner's plans are those of version 32; only the labels vary. The variation shown is that of the labels, not of the planner.

## Reading [Syn]
- By the registered rule the primary test is GO: HA answered 25 more of 96 comparison runs fully correctly than d1 (+26.0 points, p = 0.042; Holm-adjusted 0.047).
- HA reproduced the harness-only answer in every run: on these tasks the planner gave a usable plan every time, so HA's accuracy equals the accuracy of the labels counted in code (75.0% of comparison runs, 8.3% of count_one). The remaining errors come from the labels, not from the plan.
- Compared with HL (the same labels in the root's context), moving the counting from the root's code to the harness added 15 of 96 comparison runs (descriptive, p = 0.028).
- On all 40 tasks, the gain shrinks to +9.4 points (p = 0.33), because HA does not answer the 4 label_independent tasks, where d1 was right in 14 of 16 runs.

## Limits (as registered)
- **The harness knows OOLONG's format and the task's operations:** it splits lines by "|| Instance:", reads the label set from the first line and implements the four operations; the rules use no gold but are specific to this dataset.
- **Labels shared across tasks:** every task and seed of a window uses the same labels (arm HL's), so the 4 seeds of HA vary only in the plan; label errors are correlated across tasks.
- **The planner sees no context:** it cannot handle a question outside the defined operations (there is none among the 36 tasks, and month or date-range scopes are not defined); the 4 label_independent tasks are outside the scope and not scored in the tests (counted as wrong in the descriptive 40-task comparison, decision 4).
- **Another session for the control:** d1 from versions 27/28; no drift sample in this session (decision 3). The 10 sampled d1 runs of version 29 (lh-a) and the same 10 of version 31 (hl-a) agreed with versions 27/28 in fully correct status in 20 of 20 runs; too few to bound the drift.
- **Power:** MDE about 18.3 points on the primary test and 13.4 on the secondary, without noise between sessions.
- **The labels are wrong in part:** about 81.0% accurate on readable items, 11.7% "unknown"; with the correct plan the pipeline reaches 75.0% of comparison and 8.3% of count_one tasks; a wrong plan is right only by chance, so HA is not expected above these shares.
- **The labelling cost is not spent in the session** (replay; one labelling per window; a real harness labels again for each task).
- **Sample:** Qwen3-4B, trec_coarse 16K, 2 context windows; post hoc motivation (after version 31).
