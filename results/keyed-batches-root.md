# Keyed batches with a root (Kaggle versions 27 and 28; 8.45 GPU-h)

**Status: STOP (pre-registered in `9955c6b`, approved in `5fe98ac`; kb-2 approved separately on 2026-12-02).**
- **The test:** on the 24 comparison tasks × 4 seeds, the root with the guidance for numbered batches of 10 (arm K) against the same root with the library prompt alone (arm d1), both in the same sessions, intention to treat.
- **Primary result:** K − d1 = **+7.29 points** of fully correct runs (9 tasks up, 7 down, 8 tied), exact p = 0.345032, Holm-adjusted p = 0.690063: **not rejected → STOP**. The registered reading: no difference ≥ the MDE (about 18.3 points), not "no effect".
- **Secondary result:** on all 40 tasks, K − d1 = **+3.125 points** (9 / 9 / 22), p = 0.540588, Holm-adjusted 0.690063: NOT DETECTED.
- **Format use:** 14 of 160 K runs (8.8%) sent at least one numbered batch; 47 of 160 (29.4%) made no completed sub-call.

[Src] `experiments/rlm-repro/outputs/kb_analysis.txt`; cross-checks and the descriptive means: a post-run supplement (see "Run of the analysis"); [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Keyed batches with a root"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses or prompts from the dataset appear here; labels are reported only as indices g0–g5 of the sorted label set. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Setting:** as version 26's fallback session `cb-full-d1`: Qwen3-4B-Instruct-2507 at cdbee75, the 40 option-H tasks × seeds 1–4, trec_coarse 16K (2 windows), depth 1 with sub-calls served, a 20,000-character cut, 12 turns, a 900 s task timeout.
- **Arms:**
  - **d1:** the library prompt (5,357 characters), re-run in the same sessions with version 26's run ids;
  - **K:** the same prompt, then the 613-character guidance: numbered batches of 10 via `llm_query_batched`, one label per item, counting in code, and priority over the library's advice to pack each prompt close to capacity. Final prompt 5,972 characters, sha256 `19f63b5b…`.
  - The arms are interleaved in every (task, seed), d1 first.
- **Sessions:** the 40 tasks in two halves of 20 (`tools/kb_build.KB_HALVES`); each session ran both arms on its half (160 runs).
- **Tests:** fully correct summed over the 4 seeds per task; exact two-sided sign-flip test with the task as the unit (`tools/stepa_analysis.compare`).
  - Primary: K − d1 on the 24 comparison tasks (compare_two 21, argmax 1, argmin 2).
  - Secondary: K − d1 on all 40 tasks.
  - Holm over the two at α = 0.05.
  - **GO** iff the primary test is rejected under Holm with K above d1; otherwise STOP.
- **Intention to treat:** every run of each arm, including runs that do not follow the format or make no sub-call.
- **MDE:** about 18.3 points at 24 × 4 and about 13 at 40 × 4 (`tools/kb_mde.py`).

## Sessions [Src]
`experiments/rlm-repro/LOG.md`, entries of 2026-12-02.

| Session | Kaggle version | Runner sha256 (`kernels pull`) | Runs (d1 / K) | Status not ok | Kernel clock | GPU-h (`kaggle quota`) |
|---|---|---|---|---|---|---|
| kb-1 | 27 | `0bccc2b7…` (= registered) | 80 / 80, all `ok` | 0 | 15,490.5 s | 4.30 (1.40 → 5.70) |
| kb-2 | 28 | `57175e5d…` (= registered) | 80 / 80, all `ok` | 0 | 14,930.0 s | 4.15 (5.70 → 9.85) |

- **Run lists:** each session had all 160 registered run ids: 0 missing, 0 extra, 0 duplicates.
- **Failures:** 0 timeouts, 0 crashes, 0 context overflows; no traceback or `infra_error` in the worker and kernel logs.
- **Failed sub-calls:** 20 in kb-1 and 101 in kb-2 (by arm: d1 20, K 101).
- **Cost against the estimate:** both sessions together used 8.45 GPU-h, against a point estimate of 8.98 and an upper bound of 17.83.

## Run of the analysis [Src]
- **Pinned files:** before the run, the sha256 of `tools/kb_analysis.py` and of every file it pins matched the registered values (11 files).
- **Registered run:** `tools/kb_analysis.py` `8323e605…` was run once, 2026-12-02 19:43:43–19:43:52 +07: exit 0, stderr empty. Output in `outputs/kb_analysis.txt` (with an identical `.stdout`, plus `.stderr`, `.exit`, `.when`). No deviation.
- **Self-checks passed:**
  - version 26 reproduced (d1 38.1 points; T1 0.0, 12 / 13 / 15, p = 1.0; 51 per-question runs; 10,461 single-question sub-calls at 72.1%);
  - the halves recomputed from the shard;
  - 40 complete tasks, none excluded.
- **Post-run supplement:** a scratch script that is not committed and does not change the registered result. It covers:
  - an own reader with exact fractions;
  - the sign-flip p recomputed by integer counting of sign assignments;
  - Holm-adjusted p values;
  - the means of the cost measures and of numbered batches per run, with the registered per-run functions;
  - fully correct of the format-following runs;
  - the new d1 against version 26's d1, run by run.

  Every figure that is also in the registered output agrees.

## Tests [Src]
| Test | Tasks | Fully correct K | Fully correct d1 | K − d1 (points) | Up / down / tied | Exact p | Holm-adjusted p | Holm rejected | Mean score K − d1 | Reading |
|---|---|---|---|---|---|---|---|---|---|---|
| **Primary: comparison** | 24 | 54 / 96 = 56.25 | 47 / 96 = 48.958… | **+7.291… (= 7 / 96)** | 9 / 7 / 8 | 0.345032 (5,653 / 16,384) | 0.690063 | no | +7.3 | **NOT DETECTED** |
| Secondary: all | 40 | 66 / 160 = 41.25 | 61 / 160 = 38.125 | **+3.125 (= 5 / 160)** | 9 / 9 / 22 | 0.540588 (8,857 / 16,384) | 0.690063 | no | +3.8 | NOT DETECTED |
| **Decision** | | | | | | | | | | **STOP** (primary test not rejected under Holm) |

- **Sum check:** up + down + tied is 24 and 40.
- **Per-task differences of fully correct seeds, K − d1 (comparison):** −2 on 1 task, −1 on 6, 0 on 8, +1 on 4, +2 on 4, +3 on 1.

## Secondary measures: cost (no test) [Src]
| Arm | Completed sub-calls per run: median / mean / p10 / p90 / max | Sub-call tokens per run: median / mean / p10 / p90 / max |
|---|---|---|
| K | 14.0 / 90.4 / 0 / 388 / 1,528 | 2,961.5 / 18,147.4 / 0 / 43,588 / 284,905 |
| d1 | 1.0 / 94.8 / 0 / 388 / 2,995 | 319.5 / 14,784.5 / 0 / 35,183 / 164,976 |

The means come from the post-run supplement. The other values are in the registered output.

## Descriptive (no decision) [Src]
**Format use and process, per arm (160 runs each):**

| Measure | K | d1 |
|---|---|---|
| Runs with ≥ 1 numbered batch (format followed) | 14 (8.8%) | 1 (0.6%) |
| Numbered batches per run: median / mean / max | 0 / 2.02 / 82 | 0 / 0.006 / 1 |
| Numbered batches (of exactly 10 items) | 323 (160) | 1 (0) |
| Runs with ≥ 1 single-question sub-call | 57 (35.6%) | 51 (31.9%) |
| Runs without a completed sub-call | 47 (29.4%) | 73 (45.6%) |
| Strategy "per question" / "per chunk with line labels" / no sub-call | 55 / 39 / 47 | 51 / 13 / 73 |
| Single-question labels parsed, accuracy | 12,112, 72.5% | 9,884, 71.9% |
| Aligned line labels, accuracy | 5,926, 64.0% | 632, 65.5% |
| Signed net count error, judged − gold, g0 … g5 | +194, +1,063, +1,028, −1,013, −1,168, −104 | −90, +1,035, +538, −677, −733, −73 |
| Mean turns; ran out of turns | 6.06; 13 | 5.09; 9 |
| Mean / max seconds per run | 100.3 / 626.8 | 86.7 / 866.9 |
| Sub-calls attempted / completed / failed | 14,569 / 14,468 / 101 | 15,191 / 15,171 / 20 |

- **Sizes of K's numbered batches (items: batches):** 10: 160, 20: 86, 50: 18, 19: 13, 9: 10, 6: 9, 18: 8, 8: 5; and 2, 7, 41, 47 (3 each), 373 and 388 (1 each).
- **Other strategies:**
  - K: combined 7, counts per chunk 4, whole context 1, sub-calls without context 7;
  - d1: combined 6, whole context 6, sub-calls without context 11.

**Fully correct by question type (%):**

| Arm | MOST_FREQ | SECOND_MOST_FREQ | LEAST_FREQ | RELATIVE_FREQ | NUMERIC_ONE_CLASS |
|---|---|---|---|---|---|
| K | 68.8 | 50.0 | 50.0 | 58.3 | 0.0 |
| d1 | 81.2 | 75.0 | 62.5 | 47.6 | 0.0 |

**K − d1 on the 12 count_one tasks** (sign-flip, no Holm, no decision): 0 of 48 fully correct in each arm, +0.0 points, 0 / 0 / 12, p = 1.0.

**Format-following runs** (descriptive only: selected after assignment, so they may be biased; from the post-run supplement):

| Arm | Group | Runs that followed the format | Fully correct |
|---|---|---|---|
| K | comparison | 7 | 6 (85.7%) |
| K | count_one | 7 | 0 |
| K | all | 14 | 6 (42.9%) |
| d1 | all (count_one) | 1 | 0 |

The other 89 K runs on comparison tasks were fully correct in 48 cases.

**The new d1 (versions 27/28) against version 26's d1** (reference only: same prompt, another session):

| Group | New d1 | Version 26 d1 | Runs with the same fully correct status | Tasks up / down / tied |
|---|---|---|---|---|
| comparison | 47 / 96 (48.958…) | 47 / 96 (49.0) | 94 / 96 | 1 / 1 / 22 |
| all | 61 / 160 (38.125) | 61 / 160 (38.1) | 158 / 160 | 1 / 1 / 38 |

## Descriptive (post hoc): what the root did [Src]
**Status:** post hoc and descriptive. It was written after the registered result (`ae2a7de`, STOP) on the project lead's order of 2026-12-02. There is no test and no decision. Strategies are chosen by the root, so every difference is confounded with the task and the arm.

[Src] `experiments/rlm-repro/outputs/kb_root_behaviour.txt`, from `tools/kb_root_behaviour.py` `7728b5bb…` (`tools/test_kb_root_behaviour.py` 20 / 20 pass), run 2026-12-02, exit 0, stderr empty.

**Rules (structure only; no text read into the output).**
- **Main strategy of a run:** the first of these rules that applies.
  - **numbered batches:** ≥ 1 numbered batch (the detector of `tools/kb_analysis.py`).
  - **per question:** `decomposition_analysis.strategy` i.
  - **passages:** chunks or the whole context, not numbered (ii_lines, ii_counts, iii).
  - **self-labelled in the REPL:** no context sub-call, and the code quotes ≥ 2 distinct labels of the label set.
  - **no sub-call:** iv_a.
  - **other:** combined, or iv_b without self-labelling.
- **Numbered-batch code:** a code block that calls `llm_query_batched` and numbers items (`enumerate`, or a format-string field followed by ":", "." or ")").
- **Counting by sub-call:**
  - a chunk or whole-context sub-call with a counts reply; or
  - a sub-call without context questions that asks "how many" or to count.
- **Exceptions:** the exception type on the last exception line of a block's stderr.
- **Ran out of turns:** the run ended with the default answer.

**Main strategy by arm and question group (runs; fully correct / runs; descriptive only):**

| Arm | Group (tasks) | Numbered batches | Per question | Passages | Self-labelled in the REPL | No sub-call | Other |
|---|---|---|---|---|---|---|---|
| K | comparison (24) | 7 (6/7) | 35 (18/35) | 17 (12/17) | 29 (14/29) | 5 (2/5) | 3 (2/3) |
| K | count_one (12) | 7 (0/7) | 20 (0/20) | 15 (0/15) | 3 (0/3) | 1 (0/1) | 2 (0/2) |
| K | label_independent (4) | 0 | 0 | 0 | 1 (0/1) | 15 (12/15) | 0 |
| **K** | **all (40)** | **14 (6/14)** | **55 (18/55)** | **32 (12/32)** | **33 (14/33)** | **21 (14/21)** | **5 (2/5)** |
| d1 | comparison (24) | 0 | 34 (15/34) | 9 (6/9) | 44 (21/44) | 5 (3/5) | 4 (2/4) |
| d1 | count_one (12) | 1 (0/1) | 16 (0/16) | 9 (0/9) | 6 (0/6) | 12 (0/12) | 4 (0/4) |
| d1 | label_independent (4) | 0 | 1 (1/1) | 0 | 1 (0/1) | 14 (13/14) | 0 |
| **d1** | **all (40)** | **1 (0/1)** | **51 (16/51)** | **18 (6/18)** | **51 (21/51)** | **31 (16/31)** | **8 (2/8)** |

- K's 14 numbered-batch runs had these underlying strategies: per-chunk with line labels 10, combined 2, per-chunk with counts 1, whole context 1.
- d1's single numbered-batch run sent one batch of 388 items (whole context).

**Arm K: batching, sizes, counting and errors (runs; fully correct / runs):**

| Measure | Runs | Fully correct |
|---|---|---|
| Numbered-batch code written | 28 | 14/28 |
| At least one numbered batch completed | 14 | 6/14 |
| … with a batch of exactly 10 items | 6 | 2/6 |
| … with a batch of another size | 14 | 6/14 |
| … only batches of other sizes | 8 | 4/8 |
| Numbered-batch code but no numbered batch completed | 21 | 9/21 |
| Counting by sub-call | 12 | 3/12 |
| … of which also sent a numbered batch | 4 | – |
| Runs with failed sub-calls (101 failed sub-calls) | 3 | 1/3 |
| Ran out of turns | 13 | 5/13 |
| Runs with ≥ 1 exception in a block | 17 | – |

- **Where K wrote numbered-batch code but completed no numbered batch (21 runs; comparison 13, count_one 8):**

| Cause (first block with numbered-batch code) | Runs | Actual strategy of these runs |
|---|---|---|
| No exception | 15 | per question 9, per-chunk with line labels 4, combined 2 |
| IndexError | 3 | per question 1, per-chunk with line labels 1, per-chunk with counts 1 |
| Failed sub-calls | 3 | per question 1, no completed sub-call 2 |

  - **The 15 runs without an exception:** in 9 of them every completed sub-call held one question. Their code numbered something, but the questions went out one per prompt, so these runs count as "per question".
  - **The 3 runs with failed sub-calls:** these are all of K's 101 failed sub-calls. Each failure is a ValueError from the client: "invalid prompt type", because the root passed a list as one prompt. The library's error path then raised AttributeError and returned an error string to the REPL. This is an error in the root's call, not an infrastructure failure. d1 has the same pattern in 1 run (20 failed sub-calls).
- **Errors that stopped the batching:**
  - **Runs with code but no batch:** exception types in the batching block or later were IndexError in 3 runs, NameError in 1 and SyntaxError in 1. 2 of these runs ran out of turns.
  - **Runs that sent a batch (14):** 1 had a later IndexError (parsing or aggregation). 5 ran out of turns, of which 2 were fully correct.
  - **Exception types across all K runs (runs):** IndexError 9, NameError 3, SyntaxError 3, AttributeError 2, AssertionError 1, TypeError 1.
- **By group (K):**

| Group | Batch code | Batch sent | Code, no batch | Counting by sub-call | Out of turns |
|---|---|---|---|---|---|
| comparison | 18 | 7 | 13 | 4 | 6 |
| count_one | 10 | 7 | 8 | 8 | 7 |
| label_independent | 0 | 0 | 0 | 0 | 0 |

**Arm d1, for reference:**
- **Numbered-batch code:** written in 12 runs, but no numbered batch completed in any of them (no exception; per question 10, per-chunk with line labels 1, sub-calls without context 1).
- **Counting by sub-call:** 13 runs (3 fully correct).
- **Failed sub-calls:** 1 run, with 20 failed sub-calls.
- **Ran out of turns:** 9 runs (5 fully correct).
- **Exception types (runs):** IndexError 7, SyntaxError 3, NameError 2, TypeError 1.

**Limits of this section:**
- **Code rules are heuristics:**
  - The numbered-batch code rule counts any numbered prompt list sent with `llm_query_batched`, including single-question prompts.
  - The self-labelling rule counts any run without context sub-calls whose code quotes ≥ 2 labels. It does not check that the code assigns labels to lines.
  - Neither rule was hand-checked against the code text.
- **Selection:** the group counts are small, and fully correct within a strategy is selected after assignment.

## Reading [Syn]
- **Primary test:** on the comparison tasks, K was fully correct in 7 more of 96 runs than d1. This difference is not significant (p = 0.345, Holm 0.690) and is well below the MDE of about 18.3 points.
  - By the registered rule the decision is **STOP**. The reading is "no difference ≥ the MDE", not "no effect".
- **Format use:** most K runs did not follow the guidance. Only 14 of 160 sent a numbered batch, and 7 of these were count_one runs. So the intention-to-treat difference mostly reflects runs that did not use the method as written.
- **d1 across sessions:** d1 gave the same totals as in version 26 (61 of 160; comparison 47 of 96), with 158 of 160 runs unchanged in fully correct status.
- **count_one:** no run of either arm was fully correct.

## Limits
**As registered:**
- **The text is the method:** K − d1 contains the effect of the whole guidance text, not of batching alone. That includes "do not label the lines yourself", "count in code" and the replacement of the library's advice to pack each prompt close to capacity. Arm C, which isolated batching, was removed.
- **Following the guidance:** a small model follows constraints in its prompt unreliably, and the text by itself may change the score. The root chooses whether to follow it, so format use is descriptive only.
- **Perfect aggregation assumed offline:** the simulations that motivated K assume perfect aggregation by code and that the root asks every line.
- **Power:** the primary MDE is about 18.3 points, above the expected effect of about 6–9 points [Hyp]. A STOP can occur even if the method helps.
- **Sample:** 2 context windows and one model (Qwen3-4B).
- **Order within a pair:** within each (task, seed) d1 always ran before K.
- **Coarse measure:** fully correct is coarse, since count_one tasks need exact counts.
- **Post hoc motivation:** the experiment was designed after the offline results.

**Added after the run:**
- **Exposure note:** during the infrastructure check of kb-1 (2026-12-02, before kb-2 ran and before this analysis), a `tail` of `kb/worker.log` printed the last 5 per-run lines of kb-1, with the score and sub-call count of those runs. They were not copied, aggregated or compared, and no code, threshold or rule was changed afterwards; the analysis was registered and pinned before (`9955c6b`).
- **Supplement not pre-registered:** the Holm-adjusted p values, the means and the fully correct of format-following runs come from a post-run supplement. They were not printed by the registered script; the decision uses only the registered output.
