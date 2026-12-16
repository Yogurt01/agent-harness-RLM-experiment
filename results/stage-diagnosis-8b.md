# 8B root (descriptive): stage diagnosis of the Qwen3-8B depth-1 runs beside the 4B (2026-12-16)

**Status: descriptive, offline, run once; no test, no p-value.** Design: [docs/stage-diagnosis-scheme.md](../docs/stage-diagnosis-scheme.md), section "8B root (descriptive)" (committed `8768b4b` before the run). Question: does a larger root read the context more and delegate more to sub-calls than the 4B root?

**Tool.**
- `tools/stage_8b.py`: the pinned stage-diagnosis tools, unchanged.
- Committed with `RUN = False` (sha256 `2a8d466b…`). The run version differs only in `RUN = True` (sha256 `373ffef588c7d90b90be28b70c0fc03da8159315195feb698321c1dd31105620`).
- Run once 2026-12-16 13:38:20–13:38:48 +07: exit 0, empty stderr, no rerun. Output `experiments/rlm-repro/outputs/stage_8b.json`.

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by the tool. Aggregates only.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). v2 also used Qwen3-8B; it is not used here and is never evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](../docs/reading-list.md)).

## Sets and configuration [obs]
| | 8B | 4B S1 16K (primary) | 4B Step A 16K (secondary) |
|---|---|---|---|
| Source (Kaggle version) | `outputs/m8b2_s{1,2,3}/m8b2` (22–24; [second-model-cprime.md](second-model-cprime.md)) | `outputs/kb/kb`, `outputs/kb2/kb2` (27, 28) | `outputs/stepA` (7) |
| Runs; tasks × seeds | 160; 40 × 4 | 160; 40 × 4 | 160; 40 × 4 |
| Diagnosable runs (task kind with a computable answer) | 144 | 144 | 144 |
| Status | ok 152, `TimeoutExceededError` 8 | ok 160 | ok 160 |
| Root model = sub-call model | Qwen3-8B (`b968826d…`) | Qwen3-4B-Instruct-2507 (`cdbee75f…`) | same as S1 |
| Prompt; `max_model_len`; iterations; root / sub-call `max_tokens`; REPL cut; sampling | library depth-1 prompt (`d04208a`); 32,768; 12; 2,048 / 1,024; 20,000; 0.7 / 0.8 / 20 | same | same |
| Task limit | 900 s enforced at depth 1 ((c')) | not enforced (no deadline guard) | not enforced |
| Client / sub-call socket timeout | 900 / 900 s | 600 / 300 s | not recorded |

Same 40 tasks in all three sets (h40: OOLONG-synth trec_coarse, 16,384 tokens, 2 context windows).

**Checks [obs]:**
- The 4B summaries equal the stored outputs: `outputs/stage_diagnosis.json` for S1 16K and Step A; `outputs/stage_followup1.json` for S1 16K.
- The output scan found no label name or question.
- Correct / wrong = the registered score (Follow-up 1). The 8B rows with `TimeoutExceededError` count with their recorded score.

## Comparison [obs]
Over the 144 diagnosable runs of each set unless stated.

| Measure | 8B | 4B S1 16K | 4B Step A |
|---|---|---|---|
| **Runs without a completed sub-call (`S_none`)** | **101 (70.1%)** | 58 (40.3%) | 58 (40.3%) |
| … of which never wrote a sub-call | 99 | 58 | 58 |
| … other causes | 1 failed (TypeError), 1 written but not attempted | – | – |
| **Mean coverage of in-scope lines** | **0.2241** | 0.4541 | 0.4559 |
| Coverage groups 0 / (0, 0.5) / [0.5, 1) / 1 (runs) | 110 / 2 / 2 / 30 | 69 / 10 / 3 / 62 | 69 / 10 / 3 / 62 |
| **W0 / W1 / W2 / W3 (runs)** | **81 / 29 / 4 / 30** | 45 / 24 / 13 / 62 | 45 / 24 / 13 / 62 |
| W0 / W1 / W2 / W3 (share) | 56.3% / 20.1% / 2.8% / 20.8% | 31.3% / 16.7% / 9.0% / 43.1% | 31.3% / 16.7% / 9.0% / 43.1% |
| Accuracy W0 / W1 / W2 / W3 (correct / runs) | 8.6% (7/81) / 3.4% (1/29) / 25.0% (1/4) / 10.0% (3/30) | 26.7% (12/45) / 50.0% (12/24) / 38.5% (5/13) / 29.0% (18/62) | same as S1 |
| Chance, uniform: W0 / W1 / W2 / W3 | 0.232 / 0.210 / 0.267 / 0.154 | 0.208 / 0.274 / 0.219 / 0.190 | same as S1 |
| Chance, most frequent gold answer of the cell (optimistic): W0 / W1 / W2 / W3 | 0.321 / 0.345 / 0.500 / 0.233 | 0.289 / 0.417 / 0.385 / 0.355 | same as S1 |
| Keyword labelling in W2 / W3 runs; W0 runs with non-context sub-calls | 8; 6 | 6; 7 | 5; 7 |
| **Completed context sub-calls: sum; mean / median per run** | **14,433; 100.2 / 0** | 15,170; 105.4 / 4 | 12,359; 85.8 / 4 |
| Sub-calls attempted / completed (all 160 rows) | 14,436 / 12,755 | 15,191 / 15,171 | 12,380 / 12,360 |
| Lines per context sub-call (median) | 1 | 1 | 1 |
| **Sub-call label accuracy (per line, where evaluable)** | **0.8186** | 0.7375 | 0.7382 |
| Sub-call count replies exact (per chunk) | 0.0514 | 0.0519 | 0.0514 |
| Sub-calls not evaluable | 7,398 | 3,016 | 3,123 |
| H_answer_ne_code (all / wrong runs) | 28 / 28 | 36 / 30 | 36 / 30 |
| H_plan_as_answer | 19 / 19 | 6 / 3 | 6 / 3 |
| H_repeat_phase | 14 / 11 | 6 / 4 | 6 / 5 |
| H_default_answer | 36 / 34 | 9 / 4 | 9 / 4 |
| H_out_of_turns | 36 / 34 | 9 / 4 | 9 / 4 |
| H_truncated | 8 / 8 | 2 / 1 | 1 / 1 |
| Correct / wrong (registered score) | 12 / 132 | 47 / 97 | 47 / 97 |
| Primary stage of wrong runs H / A / P / D / unknown | 1 / 0 / 28 / 102 / 1 | 0 / 1 / 40 / 48 / 8 | 0 / 1 / 39 / 49 / 8 |
| D counterfactual of wrong runs: read none / read-set answer wrong / right | 74 / 0 / 58 | 33 / 6 / 58 | 33 / 6 / 58 |
| **OOLONG official score (all 160 runs)** | **18.984** | 40.330 | 40.330 |
| **Fully correct (all 160 runs)** | **27 (16.875%)** | 61 (38.125%) | 61 (38.125%) |
| Official score / fully correct (144 diagnosable) | 10.676 / 12 (8.3%) | 35.089 / 47 (32.6%) | 35.089 / 47 (32.6%) |

**Cross-checks with earlier results [Src]:**
- 8B fully correct 27 of 160 (16.875 points) = [second-model-cprime.md](second-model-cprime.md), "Base rates".
- 4B S1 official 40.330 and fully correct 38.125 = B1 of [coverage-gate.md](coverage-gate.md).
- Step A fully correct 38.125 = [stepA-depth1.md](stepA-depth1.md).
- The 8B single-question sub-call accuracy in [second-model-cprime.md](second-model-cprime.md) (78.2% of parsable replies) uses another definition (single-question sub-calls with a parsable reply). It is not the per-line label accuracy above.

**Concentration of the 8B's sub-calls [obs]:**
- 43 of the 144 diagnosable 8B runs have a completed sub-call, against 86 for the 4B S1 set.
- Those 43 runs hold the 14,433 completed context sub-calls.
- In the 8B set the median number of context sub-calls per run is 0; in the 4B sets it is 4.

## Limits
Every configuration difference is a limit:
- **The sub-calls change with the root.** The 8B's sub-calls are answered by the 8B, the 4B's by the 4B. Sub-call label accuracy is the sub-model's, not a property of the root. Any root difference is confounded with the sub-model.
- **Task limit.** The 8B runs had a 900 s limit enforced at depth 1: after 900 s each new sub-call got a fixed error text and no new iteration started. 9 of 160 8B d1 runs reached the limit [Src] ([second-model-cprime.md](second-model-cprime.md)); 8 rows have status `TimeoutExceededError` [obs]. The 4B runs had no enforced limit.
- **Timeouts.** The 8B ran with client and sub-call socket timeouts of 900 s; the 4B with 600 / 300 s (S1) or unrecorded values (Step A).
- **Sessions.** The sets ran in different Kaggle sessions and versions (22–24 against 27/28 and 7), on other dates.
- **Default answers.** The 8B produced the library's default answer after running out of turns in 36 of 144 runs (4B: 9). How many of these runs are also W0 / `S_none` is not tabulated [OQ].
- **Sample.** 40 tasks from 2 context windows, 144 diagnosable runs per set; one stored sample per model; descriptive only, not a test of model size.
- **4B sets.** The two 4B sets give identical W levels and scores and nearly identical stage counts, but are not independent evidence. Their sub-call counts differ.

## Files
- `experiments/rlm-repro/tools/stage_8b.py` (run version, `RUN = True`).
- `experiments/rlm-repro/tools/test_stage_8b.py` (5 / 5 PASS, `outputs/stage_8b_test.txt`).
- `experiments/rlm-repro/outputs/stage_8b.json` (+ `.stdout`, `.stderr`, `.exit`, `.when`).
