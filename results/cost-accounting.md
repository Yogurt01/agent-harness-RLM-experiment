# Cost accounting: d1, L0 and HA at 16K and 131K (descriptive; 0 GPU-h)

**Status: descriptive, offline, no test, no decision.** Ordered by the project lead on 2026-12-09, after checking `c46aac3`. All numbers come from stored logs. No model was called; tokens not stored in the logs were counted on the CPU with the Qwen3-4B-Instruct-2507 tokenizer.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. The d1 rows are Step A-131K (versions 11 / 12) and the keyed-batches sessions (versions 27 / 28).
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. Aggregates only. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

[Src] `experiments/rlm-repro/outputs/cost_accounting.txt` (tool `tools/cost_accounting.py`); replay timings `outputs/labelcheck/fc/timings.json`

## Sources and method [Src]
| Method, length | Runs (tasks) | Rows |
|---|---|---|
| d1, 16K | 160 (40) | arm `lib` of versions 27 / 28 (`outputs/kb/kb`, `outputs/kb2/kb2`) |
| L0, 16K | 160 (40) | arm `L0` of version 26 (`outputs/cb2/cb2`, the clean depth-0 baseline) |
| d1, 131K | 160 (40) | arm `lib` of Step A-131K (`outputs/stepA131k`, with the 82 re-run rows of `outputs/stepA131k_rerun` replacing the originals); 149 of 160 `ok` |
| HA, 16K | 144 (36) | version 32 (`outputs/ha/ha`), one planner call each |
| HA, 131K | 156 (39) | version 33 (`outputs/ha131/ha131`), one planner call each |
| HA labelling | 20 sets per length | the full-coverage replay (S1 and K131; batches of 10, R1-keyed prompt) |

- **Root calls:** the iterations of the trajectory.
- **Root tokens:**
  - The tokenizer is applied to each iteration's message list in the chat format, and to the response plus one end token. Root input is the sum over the iterations: the history is re-sent each turn, and no prefix-cache saving is counted.
  - This count equals vLLM's recorded usage exactly where the logs hold it:
    - runs without sub-calls (calls, input and output all equal): d1 16K 66 of 73, L0 149 of 160, d1 131K 39 of 44;
    - recorded maximum root prompt (L0): 160 of 160.
  - The mismatches were not investigated [OQ]. The run-level usage field is not used, because for runs with sub-calls it does not hold the root calls.
- **Sub-calls and sub tokens:** the sum of the per-call usage records in the trajectory (vLLM counts). Their number equals `subcalls_attempted` in 159 / 160 / 152 runs (d1 16K / L0 / d1 131K).
- **HA planner:** vLLM's recorded `planner_prompt_tokens` and `planner_completion_tokens`.
- **HA labelling:** requests and completion tokens are recorded. Prompt tokens were counted with the same tokenizer (one user message). Each request is attributed to the windows by its share of items, as in `ha131_build.set_labels`; one labelling is one stored set, and values are means over the 20 sets.
- **Time:** `wall_secs` of each row. The replay has no per-request time (see "Time" below).
- **Tokenizer:** sha256 `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4` (a local copy, outside the repository).

## Per run [Src]
Mean (median) per run.

| Method, length | Root calls | Root tokens in | Root tokens out | Sub-calls | Sub tokens in | Sub tokens out | All tokens | Output tokens | Time (s) |
|---|---|---|---|---|---|---|---|---|---|
| d1, 16K | 5.1 (4.0) | 18,181.0 (9,632.5) | 1,925.9 (1,416.0) | 94.8 (1.0) | 7,445.9 (295.5) | 7,338.6 (14.5) | 34,891.4 (15,087.5) | 9,264.5 (1,767.0) | 86.7 (47.2) |
| L0, 16K | 6.1 (5.0) | 11,022.1 (6,716.5) | 1,359.1 (987.0) | 0 | 0 | 0 | 12,381.2 (7,804.0) | 1,359.1 (987.0) | 40.3 (27.8) |
| d1, 131K | 6.0 (5.0) | 24,438.1 (16,277.5) | 2,359.6 (2,037.0) | 462.8 (8.0) | 55,738.3 (975.0) | 19,321.8 (76.5) | 101,857.8 (37,928.5) | 21,681.4 (3,221.0) | 279.6 (98.2) |
| HA planner, 16K | 1 | 418.1 (423.0) | 25.1 (23.0) | 0 | 0 | 0 | 443.2 (446.0) | 25.1 (23.0) | 0.8 (0.7) |
| HA planner, 131K | 1 | 419.3 (423.0) | 26.5 (24.0) | 0 | 0 | 0 | 445.8 (448.0) | 26.5 (24.0) | 1.4 (1.3) |

Totals over all runs: d1 16K 5,582,631 tokens; L0 16K 1,980,986; d1 131K 16,297,254; HA planner 63,824 (16K) and 69,540 (131K).

## HA labelling per window [Src]
One labelling of a window = one stored set; values are the mean over the 20 sets.

| Length, window | Lines | Units | HA tasks on it | Requests | Prompt tokens | Completion tokens | All tokens |
|---|---|---|---|---|---|---|---|
| 16K, window 1 | 388 | 388 | 19 | 39.0 | 7,910.8 | 1,884.6 | 9,795.4 |
| 16K, window 2 | 388 | 388 | 17 | 39.0 | 7,894.2 | 1,881.5 | 9,775.7 |
| 131K, window 1 | 3,182 | 2,692 | 22 | 269.4 | 55,863.8 | 13,157.6 | 69,021.4 |
| 131K, window 2 | 3,182 | 2,383 | 17 | 238.6 | 49,498.2 | 11,661.8 | 61,160.0 |

## HA per question: two ways of counting the labelling [Src]
- **(i) Not shared:** each question re-labels its whole window. Per question = planner + the window's labelling.
- **(ii) Shared:** each window is labelled once and divided equally over the HA tasks that use it. Per question = planner + the window's labelling / tasks on it.

| Length | Way | Calls per question | All tokens per question | Output tokens per question | d1 per run: all tokens (output) |
|---|---|---|---|---|---|
| 16K | (i) not shared | 40.0 | 10,229.3 | 1,908.2 | 34,891.4 (9,264.5) |
| 16K | (ii) shared | 3.17 | 986.9 | 129.7 | 34,891.4 (9,264.5) |
| 131K | (i) not shared | 257.0 | 66,040.4 | 12,532.0 | 101,857.8 (21,681.4) |
| 131K | (ii) shared | 14.03 | 3,783.8 | 662.9 | 101,857.8 (21,681.4) |

Per-question values are means over the HA tasks (36 at 16K, 39 at 131K).

## Break-even [Src] / [Syn]
**Definition:** q* = the number of questions per window at which HA's total tokens are ≤ d1's: q* = window labelling tokens / (d1 tokens per run − planner tokens per run).
- **From the mean d1 run [Src]:**
  - all tokens: 16K 0.28 / 0.28 (windows 1 / 2), 131K 0.68 / 0.60;
  - output tokens: 16K 0.20 / 0.20, 131K 0.61 / 0.54.
  - Below 1, so even one question per window costs fewer tokens than an average d1 run.
- **From the median d1 run [Syn]** (the same formula with the medians of the table above, computed by hand):
  - all tokens: 16K 9,795.4 / (15,087.5 − 443.2) = 0.67 and 0.67; 131K 69,021.4 / (37,928.5 − 445.8) = 1.84 and 61,160.0 / 37,482.7 = 1.63;
  - output tokens: 16K 1,884.6 / (1,767.0 − 25.1) = 1.08 and 1.08; 131K 13,157.6 / (3,221.0 − 26.5) = 4.12 and 11,661.8 / 3,194.5 = 3.65.
- **Why mean and median differ:** d1's cost is heavy-tailed. The median d1 run at 131K makes 8 sub-calls, the mean 462.8.

## Time [Src] / [Syn]
- **Replay stages:** the replay ran each batching as one stage of 5 sets with concurrent requests [Src: `outputs/labelcheck/fc/timings.json`].
  - S1 stages took 68.9–71.3 s for 390 requests (mean 70.3 s), about 14.1 s per set.
  - K131 stages took 466.7–469.4 s for 2,540 requests (mean 468.2 s), about 93.6 s per set.
- **Per question [Syn]**, with a set's time split by its share of requests and the planner's mean wall time added:
  - (i) about 7.8 s at 16K and 48.6 s at 131K;
  - (ii) about 1.2 s and 3.8 s;
  - against d1's mean (median) 86.7 (47.2) s and 279.6 (98.2) s.
- **Caveat:** the replay sent many requests concurrently, and the d1 and HA run times come from other sessions with their own setup, so these times are not like-for-like.

## Limits
- **Different task sets:** d1 and L0 cover 40 tasks; HA covers 36 (16K) and 39 (131K) tasks with a counting rule, and its labelling cost depends only on the window.
- **Prefix caching:** root input counts every re-sent history token. Any prefix-cache saving at the server is not counted.
- **Requests in flight:** labelling requests are attributed to windows by item share, because a request may mix windows.
- **d1 131K status:** 11 of the 160 runs are not `ok`, and their costs are included as recorded.
- **Labelling quality not reflected:** HA's labels at 131K are those of the stored sets (label accuracy 73.37%), and its accuracy is not part of this table ([parser-reread-k131.md](parser-reread-k131.md), [planner-harness-executor-131k.md](planner-harness-executor-131k.md)).
