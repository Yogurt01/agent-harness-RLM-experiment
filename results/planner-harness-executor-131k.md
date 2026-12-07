# Planner + harness executor: replication at 131K (Kaggle version 33; 0.14 GPU-h)

**Status: STOP (pre-registered in `ff48b4f`, approved in `8adc812`; one session).**
- **The question:** does the 16K result of the planner + harness executor ([planner-harness-executor.md](planner-harness-executor.md), GO) hold on longer windows (131,072 tokens, 3,182 lines per window instead of 388), with new tasks and windows, when the executor runs on all 20 stored label sets?
- **Primary test:** HA − d1 on the 25 comparison tasks (HA's task score = mean fully correct over 20 sets × 4 seeds; d1's = mean over 4 seeds) = **+12.8000 points** (HA 63.8000, d1 51.0000), 13 tasks up / 9 down / 3 tied, exact p = 0.227936; Holm-adjusted p = 0.350552, not rejected → **STOP** (no difference ≥ the MDE of 18.0 points was detected; this is not evidence of no effect).
- **Secondary test:** HA − d1 on the 37 tasks = +9.3243 points (HA 43.7838, d1 34.4595), 15 / 9 / 13, p = 0.175276; Holm-adjusted p = 0.350552, not rejected.
- **Infrastructure:** valid. All 156 registered runs are present and `ok`; each run made one planner call, no call failed, and every run has 20 set scores.
- **Descriptive, no decision:** HA is above d1 on every one of the 20 label sets (from +5 to +25 points). Only the 5 W0 sets reach the MDE (+25.0000, p = 0.017447 each). All 156 plans were readable and correct for the task type. Wherever the harness-only pipeline gives an answer, HA gives the same answer (3,056 of 3,056 run × set cells).

[Src] `experiments/rlm-repro/outputs/ha131_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Planner + harness executor: replication at 131K"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. The control (Step A-131K depth 1) comes from versions 11 and 12, with every depth-1 patch on.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses, plans, replies or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Origin:** the 16K result of "Planner + harness executor" (version 32, GO, +26.0417 points) and its post hoc robustness check across the 20 S1 label sets (HA above d1 in 20 of 20 sets); the line of work follows the mentor's reply of 2026-12-03 (`docs/decision-log.md`). Drafted on the project lead's order of 2026-12-04. The project lead decided four points on 2026-12-07, and the design was registered on the same day.
- **Setting:** Qwen3-4B-Instruct-2507 on vLLM, trec_coarse 131K (task set `h131k`: 2 windows of 3,182 data lines). The 39 tasks with a counting rule are compare_two 21, argmax 3, argmin 3 and count_one 12. They are run with seeds 1–4, giving 156 HA runs.
- **Runner:** the ha-a runner of version 32 plus edits K1–K3 of `tools/ha131_build.py`. The planner prompt (`e6faff48…`), parser, executor, answer format and scorer are byte-identical to version 32's.
- **Arm HA, per (task, seed):**
  - **planner:** one planner call, with no context;
  - **plan:** a JSON plan (operation, labels, users);
  - **executor:** code executes the plan on each of the 20 K131 label sets of the full-coverage replay (W0–W3 × seeds 1001–1005). Each answer is scored by the runner's scorer, giving the row field `ha_set_scores`.
- **Control (d1):** the Step A-131K depth-1 runs of versions 11 and 12, from another session. They cover 156 runs on the 39 tasks; 11 runs stopped by the 900 s timeout and are counted as recorded (intention to treat).
- **Tests:**
  - **task score:** HA = mean fully correct over 20 sets × 4 seeds; d1 = mean over its 4 seeds;
  - **test:** exact two-sided sign-flip test with the task as the unit;
  - **scopes:** primary on 25 comparison tasks, secondary on 37 tasks. The 2 argmin tasks whose gold the rule gives as a tie are run but not tested;
  - **multiplicity:** Holm at α = 0.05;
  - **decision:** GO iff the primary test is rejected with HA above d1.
  - **MDE (reference):** 18.0 / 13.3 points (`tools/ha131_mde.py`; a binary model, a conservative reference for the 20-set mean).
- **Decisions of the project lead (2026-12-07):**
  - all 20 sets are used instead of one; the draft's single set, W0 seed 1003, was dropped;
  - the 2 argmin tie tasks are left out of the tests;
  - both overlap counts with S1 are stated under Limits;
  - no d1 sample is taken in this session.

## Session [Src]
`experiments/rlm-repro/LOG.md`, entries of 2026-12-07.

| Session | Kaggle version | Runner sha256 (`kernels pull`) | Runs | Status | Planner calls | Kernel clock | GPU-h (`kaggle quota`) |
|---|---|---|---|---|---|---|---|
| ha131-a | 33 | `a154f2c9…` (= registered), 284,667 bytes; private | 156 of 156 registered (0 missing, 0 extra, 0 duplicates) | 156 `ok`; `ha_label_ok` 1 and `ha_sets_label_ok` 1 in 156; 20 set scores in 156 | 1 per run: 156 "planner check" lines in `worker.log`, 156 trajectory files with 1 record each; vLLM log: 157 chat requests, all HTTP 200 (156 planner + 1 sanity); 0 failed for good | 503.2 s | 0.14 (0.00 → 0.14) |

- **Status and download:**
  - **status:** an earlier check at 07:06:26 +07 found the session still QUEUED. The status was COMPLETE at 2026-12-07 14:43:55 +07.
  - **download:** 165 files, 542,855 bytes.
  - **JSON check:** every JSON and JSON-lines file is valid: 3 JSON files and 312 JSON lines (156 result rows, 156 trajectory records); no file was downloaded again (HANDOFF §11).
- **Set outcomes:** of 3,120 run × set cells, 3,056 gave an answer, 64 gave a tie and 0 had no plan. All 64 tie cells are in 8 runs (argmin 56, argmax 8); a tie scores 0.
- **Failures:** 0 tracebacks, `infra_error`, out-of-memory, CUDA-error, skipped or "Error" lines in the worker, kernel and vLLM logs (counts only). Every planner reply ended with finish reason "stop".
- **Kernel clock:** 2026-12-07 03:13:42 – 03:22:05 UTC. Stages: install 126.6 s, model download 43.5, vLLM start 110.0, sanity 1.1, worker 217.2.
- **Cost against the estimate:**
  - **GPU-h:** 0.14 GPU-h, against a point estimate of 0.13 and an upper bound of 0.27; the cap was 2,400 s.
  - **Worker:** the worker took longer than estimated (217.2 s against 123 s).
  - **Overhead:** the overhead was shorter than estimated (286.0 s of non-worker time against a mean of 359.0).
- **Server setting:** `max_model_len` 32,768 in this session, as in version 32. The d1 control ran with 65,536 (Limits).

## Run of the analysis [Src]
- **Pinned files:** before the run, the sha256 of `tools/ha131_analysis.py` (`7fa4e398…`) and of its 10 pinned files matched the registered values. The 10 pinned files are `ha_build.py`, `ha_analysis.py`, `stepa_analysis.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `kb_analysis.py`, `kernel/run_rlm.py`, `ha131_build.py`, `ha131_cost.py` and `ha131_mde.py`. The tools `test_ha131.py` and `outputs/ha131_mde.txt` also matched, and nothing changed under `tools/` or `kernel/` since `8adc812`.
- **Registered run:** the registered command was run once, 2026-12-07 14:47:13–14:49:13 +07: exit 0, stderr empty. Output in `outputs/ha131_analysis.txt` (with an identical `.stdout`, plus `.stderr`, `.exit`, `.when`). No deviation.
- **Self-checks passed:**
  - d1 reproduced: 55 of 160, 51 of 100 and 0 of 48;
  - the runner's `HA_SET_CODES` equal the 20 sets rebuilt from the replay;
  - executor on the gold labels: 39 of 39 (gold 37, tie 2);
  - K131 W0 seed 1001 with the correct plans = P0 (19 of 25, 0 of 12);
  - S1 with version 32's plans: W0 = 72 at all 5 seeds, total 1,396, set 0 = version 32 in 144 of 144 runs;
  - the rows' set scores equal the plans re-executed on the 20 sets in 156 of 156 runs.
- **Arithmetic checks (post-run, scratch):**
  - **task counts:** up + down + tied = 13 + 9 + 3 = 25 and 15 + 9 + 13 = 37.
  - **exact p:** recomputed by counting sign assignments over integer differences on the 1/80 grid (HA fully correct of 80 minus 20 × d1 fully correct of 4). Primary: 7,648,256 of 2^25 = 33,554,432 = 0.227936. Secondary: 24,089,722,880 of 2^37 = 137,438,953,472 = 0.175276. Both equal the script's values. The script reduces the differences to their common grid, 1/20, which gives the same p.
  - **sums of differences:** +256 / 80 over 25 tasks (+12.8000 points) and +276 / 80 over 37 tasks (= 69 / 740, +9.324324… points).
  - **Holm-adjusted p:** computed from the two p values, because the registered script prints only the decision. The smaller p gives 2 × 0.175276 = 0.350552, and the larger gives max(0.350552, 0.227936) = 0.350552 [Syn].
- **Discrepancy:** the registered text gives d1's median wall time per run as "103.1 s". The analysis prints 102.8 s, the median of the 156 values. 103.1 is the upper of the two middle values (102.5 and 103.1; scratch check). The figure is descriptive, and the analysis's value is used below.

## Tests [Src]
| Test | Tasks | HA / d1 (mean of task scores, points) | HA − d1 (unrounded) | Tasks up / down / tied | Exact p | Holm-adjusted p | Decision |
|---|---|---|---|---|---|---|---|
| **Primary:** comparison tasks, intention to treat | 25 | 63.8000 / 51.0000 | **+12.8000 points** | 13 / 9 / 3 | 0.227936 | 0.350552 | not rejected → **STOP** |
| Secondary: 37 tasks | 37 | 43.7838 / 34.4595 | +9.3243 points (= 69 / 740) | 15 / 9 / 13 | 0.175276 | 0.350552 | not rejected |

- The primary test is not rejected: **STOP** by the registered rule. No difference ≥ the MDE (18.0 points) was detected; this does not mean "no effect".
- In run × set cells, HA was fully correct in 1,276 of 2,000 comparison cells and 1,296 of 2,960 cells over the 37 tasks. d1 was fully correct in 51 of 100 and 51 of 148 runs.

| Descriptive (no Holm) | Tasks | HA − d1 (unrounded) | Up / down / tied | Exact p |
|---|---|---|---|---|
| count_one | 12 | +2.0833 points | 2 / 0 / 10 | 0.500000 |
| 27 comparison tasks incl. the 2 tie tasks | 27 | +11.8519 points | 14 / 10 / 3 | 0.232590 |
| 39 tasks incl. the 2 tie tasks | 39 | +8.8462 points | 16 / 10 / 13 | 0.179645 |

## Per label set (descriptive) [Src]
Binary per run, as in the 16K robustness table. Comparison: fully correct of 100 runs (25 tasks × 4 seeds); count_one: of 48 runs. d1 on the comparison tasks: 51 of 100. HA − d1 and its exact p are for the comparison tasks, with no Holm.

| Label set | Comparison fully correct (of 100) | count_one (of 48) | HA − d1, comparison (points, runs) | Tasks up / down / tied | Exact p |
|---|---|---|---|---|---|
| W0 s1001 (P0's set) | 76 | 0 | +25.0000 (+25) | 16 / 6 / 3 | 0.017447 |
| W1 s1001 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |
| W2 s1001 | 60 | 8 | +9.0000 (+9) | 13 / 10 / 2 | 0.491805 |
| W3 s1001 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |
| W0 s1002 | 76 | 0 | +25.0000 (+25) | 16 / 6 / 3 | 0.017447 |
| W1 s1002 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |
| W2 s1002 | 60 | 4 | +9.0000 (+9) | 13 / 10 / 2 | 0.491805 |
| W3 s1002 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |
| **W0 s1003** (the draft's single set) | 76 | 0 | +25.0000 (+25) | 16 / 6 / 3 | 0.017447 |
| W1 s1003 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |
| W2 s1003 | 60 | 4 | +9.0000 (+9) | 13 / 10 / 2 | 0.491805 |
| W3 s1003 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |
| W0 s1004 | 76 | 0 | +25.0000 (+25) | 16 / 6 / 3 | 0.017447 |
| W1 s1004 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |
| W2 s1004 | 60 | 0 | +9.0000 (+9) | 13 / 10 / 2 | 0.491805 |
| W3 s1004 | 56 | 0 | +5.0000 (+5) | 12 / 10 / 3 | 0.714707 |
| W0 s1005 | 76 | 0 | +25.0000 (+25) | 16 / 6 / 3 | 0.017447 |
| W1 s1005 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |
| W2 s1005 | 60 | 4 | +9.0000 (+9) | 13 / 10 / 2 | 0.491805 |
| W3 s1005 | 60 | 0 | +9.0000 (+9) | 13 / 9 / 3 | 0.447634 |

| Over the 20 sets | Min | Median | Max |
|---|---|---|---|
| Comparison fully correct (of 100) | 56 | 60 | 76 |
| count_one (of 48) | 0 | 0 | 8 |
| HA − d1 on the comparison tasks (points) | +5 | +9 | +25 |
| Exact p (descriptive) | 0.017447 | 0.447634 | 0.714707 |

- **W0 seed 1003** (proposed in the draft as the single set, before decision 1): comparison 76 of 100, HA − d1 +25.0000 points, p = 0.017447. These are the same values as the other four W0 sets.
- **HA − d1 ≥ 18.0 points** (the MDE of the primary test): in **5 of 20** sets, the 5 W0 sets.
- **HA above d1:** in 20 of 20 sets.
- **Exact p < 0.05:** in 5 of 20 sets (descriptive; not a test).
- **By batching** (comparison fully correct, seeds 1001–1005): W0 76, 76, 76, 76, 76; W1 60, 60, 60, 60, 60; W2 60, 60, 60, 60, 60; W3 60, 60, 60, 56, 60.
- **The registered test averages the 20 sets per task:** the mean over the 20 sets is 63.8 of 100 (1,276 of 2,000 cells).
- **Index 0–7 of the sets** entered the K131 confirmation (usage history, registered section). Sets 0 and 4 are W0 sets; set 8 (W0 s1003) and sets 9–19 had not been used as a line's label.

## Plans and agreement (descriptive) [Src]
| Group | Runs | ok | unparsable | invalid | other | no reply | Operation correct | Labels correct | Users correct | All three |
|---|---|---|---|---|---|---|---|---|---|---|
| Comparison (27 tasks incl. the 2 tie tasks) | 108 | 108 | 0 | 0 | 0 | 0 | 108 | 108 | 108 | 108 |
| count_one | 48 | 48 | 0 | 0 | 0 | 0 | 48 | 48 | 48 | 48 |

- **Correct against the task type** from the dataset's metadata (no gold answer). Every plan was correct; at 16K the 4 runs of the argmax task had listed other labels.
- **Fully correct by plan (run × set):**
  - comparison: correct plan 1,296 of 2,160 cells;
  - count_one: correct plan 20 of 960 cells;
  - no wrong or missing plan occurred.
- **Agreement with the harness-only answer of the same set (run × set):**
  - comparison: 2,096 of 2,096 cells where the harness gives an answer;
  - count_one: 960 of 960;
  - the remaining 64 comparison cells are ties for both.
- Because every plan was correct, HA's result in each cell equals the harness-only result with the same labels [Syn].

| Question type (scope rule; incl. the 2 tie tasks) | Tasks | d1 (v11/12) fully correct | HA fully correct (run × set) | Harness-only correct (task × set) |
|---|---|---|---|---|
| compare_two | 21 | 44 / 84 (52.4%) | 1,116 / 1,680 (66.4%) | 279 / 420 (66.4%) |
| argmax | 3 | 6 / 12 | 160 / 240 (66.7%) | 40 / 60 (66.7%) |
| argmin | 3 | 2 / 12 | 20 / 240 (8.3%) | 5 / 60 (8.3%) |
| count_one | 12 | 0 / 48 | 20 / 960 (2.1%) | 5 / 240 (2.1%) |

## Cost and time per run (descriptive) [Src]
| Measure | HA (v33, 39 tasks) | d1 (v11/12, 39 tasks) |
|---|---|---|
| LLM calls of the run | 1 planner call (no root loop, no sub-call) | root turns plus completed sub-calls; completed sub-calls per run: median 9.0 / mean 474.6 / max 9,567 |
| Planner tokens per run: prompt median / mean / max | 423.0 / 419.3 / 455 | – |
| Planner tokens per run: completion median / mean / max | 24.0 / 26.5 / 44 | – |
| Wall time per run (s): median / mean / max | 1.3 / 1.4 / 1.9 | 102.8 / 286.3 / 5,016.8 |

- **The harness's labelling cost is not spent in the session** (replay; registered as descriptive). Its values are the means over the 20 sets of the replay rows:
  - window 1: 269.4 requests, 13,157.6 completion tokens, 226,732.2 prompt characters;
  - window 2: 238.6 requests, 11,661.8 completion tokens, 200,774.7 prompt characters.
- **A harness that runs for real** labels again for each task. That costs about 239–269 requests and 11,662–13,158 completion tokens per task on top of the planner call. d1's mean is 474.6 completed sub-calls per run, with a median of 9.0 [Syn].
- **Session time:** kernel clock 503.2 s, of which the worker took 217.2 s for the 156 runs (planner calls plus the 20-set executor).

## 16K and 131K (descriptive) [Src]
Comparison tasks, fully correct in points. At 16K: 24 tasks × 4 seeds, version 32, d1 from versions 27/28. At 131K: 25 tasks × 4 seeds, version 33, d1 from versions 11/12.

| Length | d1 | HA, set W0 s1001 | HA, mean of the 20 sets | HA − d1 (W0 s1001) | HA − d1 (20-set mean) |
|---|---|---|---|---|---|
| 16K | 48.9583 (47 / 96) | 75.0000 (72 / 96) | 72.7083 (1,396 / 1,920) | +26.0417 (registered test: p = 0.041624, Holm 0.047134, **GO**) | +23.7500 (post hoc, no test) |
| 131K | 51.0000 (51 / 100) | 76.0000 (76 / 100) | 63.8000 (1,276 / 2,000) | +25.0000 (descriptive, p = 0.017447) | +12.8000 (registered test: p = 0.227936, Holm 0.350552, **STOP**) |

- **The registered measure differs between the two lengths.** At 16K it was a single set (W0 s1001), and the 20-set mean is post hoc [Src: [planner-harness-executor.md](planner-harness-executor.md), robustness section]. At 131K the 20-set mean is the registered measure, and the single set is descriptive.
- **The two control arms come from different sessions and configurations.** The 16K d1 is from versions 27/28 with max-model-len 32,768. The 131K d1 is from versions 11/12 with 65,536.
- **Spread across the 20 sets:** at 16K the sets ranged from 56 to 80 of 96 (median 72), and at 131K from 56 to 76 of 100 (median 60).

## Reading [Syn]
- **Primary result:** by the registered rule the primary test is STOP. Averaged over the 20 label sets, HA answered more comparison runs fully correctly than d1 (+12.8 points), but the difference is not significant (p = 0.23; Holm-adjusted 0.35) and below the MDE of 18.0 points.
- **Plans and errors:** the planner gave a correct plan in all 156 runs. HA's accuracy therefore equals the accuracy of the labels counted in code, and the variation in HA comes from the label sets, not from the plans.
- **Variation across sets:** the W0 sets give 76 of 100 at every seed, the other 15 sets 56–60. Only the W0 sets reach the MDE.
- **Comparison with 16K:** at 16K, the 20-set mean (72.7 points, post hoc) was close to the W0 s1001 value (75.0). At 131K the 20-set mean (63.8) lies 12.2 points below the W0 s1001 value (76.0).

## Limits (as registered)
- **The harness knows OOLONG's format and the defined operations:** it splits lines by "|| Instance:", reads the label set from the first line and implements four operations; the rules use no gold but are specific to this dataset.
- **Label sets shared across tasks and seeds:** every task and seed uses the same 20 sets, so label errors are correlated across tasks; the 4 seeds vary only in the plan. 8 of the 20 sets (indices 0–7) entered the K131 confirmation (P0's set gave 19 of 25 there).
- **The control comes from another session and another configuration:**
  - **sessions:** d1 comes from versions 11 and 12 (two sessions, max-model-len 65,536 instead of 32,768).
  - **timeouts:** 11 of 156 runs stopped by the timeout and are counted as recorded; there were also 7 sub-call overflows.
  - **reproducibility:** the only evidence for these runs is the version-21 determinism sample: 6 of 8 depth-1 runs identical (14 of 16 overall). The mismatches were explained post hoc by the 900 s boundary and concurrent sub-call batches [Src: [read-budget-128k.md](read-budget-128k.md)].
  - **no d1 sample:** this session has no d1 sample (decision 4), so session effects cannot be separated from the arm effect.
- **Overlap with S1 (two counts, two S1 sets):** 606 of 694 distinct questions of the earlier S1 set (747 units) recur at 131K ([answer-driven-subcalls-k131.md](answer-driven-subcalls-k131.md), Limits); over the full-coverage S1 set (776 units) the count is 630 of 719. The planner sees only the question, so the 131K planner inputs are partly of the same kind as at 16K, although the 131K tasks and windows are new.
- **The 2 argmin tie tasks** are run but not tested (decision 2); the label_independent task is not run.
- **Power:** MDE 18.0 / 13.3 points from a binary model (a conservative reference for the 20-set mean), without noise between sessions; a STOP can occur even if the method helps.
- **The labelling cost is not spent in the session** (replay; one labelling per window and set; a real harness labels again for each task).
- **Sample:** Qwen3-4B, trec_coarse at 131K, 2 windows; post hoc motivation (after version 32).
