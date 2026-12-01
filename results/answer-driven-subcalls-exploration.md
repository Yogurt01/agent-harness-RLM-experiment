# Answer-driven sub-calls: exploration on S1 (Kaggle `bnnguynhu/rlm-fullcover-replay` version 1; 0.67 GPU-h)

**Exploratory (post hoc) on S1; for choosing a policy to pre-register on the sealed K131 replies.**
- **What this is:** no decision and no test.
- **The question:** the mentor's direction of 2026-11-30, that is, what the root needs from its sub-calls to answer correctly with the fewest sub-calls.
- **Scope:** task-level simulations of sub-call policies on S1's replies from the full-coverage replay.
- **K131:** its replies stay sealed. This file reports only their gates and counts.

[Src] `experiments/rlm-repro/outputs/fc_gate.txt`, `experiments/rlm-repro/outputs/ads_s1_explore.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Full-coverage replay for answer-driven sub-calls (data collection)"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Session (data collection; pre-registered in `ddbd1df`, approved in `7cce339`) [Src]
| Item | Value |
|---|---|
| Kernel | `bnnguynhu/rlm-fullcover-replay` version 1 (private; pushed 2026-11-30 12:18:52 +07, `--timeout 14400`) |
| Kernel file | `env.json` "kernel_file" sha256 `a0aab8abce6f21bd30404ec9d7ef8742d4a737ce9c76d5c3068107e6f305221b`, 339,832 bytes. This equals the registered kernel and the source pulled from Kaggle. |
| Request list | `env.json` "spec_sha256" `832cdd4c9b4b80dfe745045de55a4df9ee69ef9a6fa140c807b4711598c04cf4` (the kernel's rebuilt 11,720 requests equal the registered list) |
| GPUs | 2 × Tesla T4 |
| Kernel clock | 2026-11-30 05:19:01–05:59:18 UTC, **2,417.4 s** |
| Time per part (s) | install 57.3; model download 71.3; vLLM start 129.1; sanity 1.2; S1_W0–W3 68.9, 70.8, 70.2, 71.3; K131_W0–W3 469.1, 466.7, 467.6, 469.4 |
| Requests | S1_W0..W3 390 each; K131_W0..W3 2,540 each (11,720 of 11,720; distinct keys). 0 errors, 0 skipped at the deadline, 1 attempt each, and every reply finished with "stop". |
| GPU-h | **0.67**: `kaggle quota` went from 0.72 to 1.39 of 30 (2026-12-01 17:47 UTC, week ending 2026-12-05). The kernel clock also gives 0.67. The estimate was 0.64 (point) and 1.79 (upper bound), with a cap of 4.00. |
| Servers and GPUs | GPU memory free before the start and after the stop; the stop ended 4 processes, 0 alive after |

## Gates (usability only; `tools/fc_gate.py`, run once 2026-12-02 00:47:18 +07, exit 0) [Src]
| Arm | Answered | Parsable items | Gate | Replies with a differing number of lines |
|---|---|---|---|---|
| S1_W0 | 390 of 390 | 3,413 of 3,880 (88.0%) | passed | 0 |
| S1_W1 | 390 of 390 | 3,431 of 3,880 (88.4%) | passed | 0 |
| S1_W2 | 390 of 390 | 3,427 of 3,880 (88.3%) | passed | 0 |
| S1_W3 | 390 of 390 | 3,462 of 3,880 (89.2%) | passed | 0 |
| K131_W0 | 2,540 of 2,540 | 22,137 of 25,375 (87.2%) | passed | 0 |
| K131_W1 | 2,540 of 2,540 | 22,068 of 25,375 (87.0%) | passed | 3 |
| K131_W2 | 2,540 of 2,540 | 22,225 of 25,375 (87.6%) | passed | 0 |
| K131_W3 | 2,540 of 2,540 | 22,149 of 25,375 (87.3%) | passed | 0 |

Every gate passed in both sets. For K131 only these gates and counts were computed; no label, accuracy or policy.

## Simulation design (`tools/ads_sim.py`, unchanged) [Src]
- **Simulator:** `tools/ads_sim.py` sha256 `ce3ca269…`, committed in `6978423` before any real reply existed and tested on synthetic data (`tools/test_ads_sim.py`, 8 / 8 pass).
- **Runner:** `tools/ads_s1_explore.py`, run once on 2026-12-02 00:49:07 +07; exit 0, stderr empty; output `outputs/ads_s1_explore.txt`. It parses only the rows whose raw line starts with the S1 key; K131 rows are skipped as raw text.
- **Units and tasks:**
  - 776 S1 units on 776 lines; no question occurs twice, so P0 = B-all.
  - 36 rule-resolved tasks: comparison 24 (compare_two 21, argmax 1, argmin 2) and count_one 12; 4 label-independent tasks are not simulated.
  - A task uses every in-scope line of its window.
- **Replies:** a unit's 20 replies are batchings W0–W3 × seeds 1001–1005.
  - First ask = W0, seed 1001.
  - Re-asks follow in a fixed order: W1–W3 with seed 1001, then seeds 1002–1005 over W0–W3.
  - An unreadable reply costs an ask and gives no label.
- **Cost:** question asks; calls = ⌈asks / 10⌉ per task.
- **Correct:** the task's answer from the labels (`answer_of`) equals the gold answer, averaged over 200 fixed random orders per task.
- **Policies:**
  - **B-all:** every line once.
  - **P0:** every distinct question once.
  - **P1:** comparison only; stop when the lines left cannot change the answer.
  - **P2:** comparison only; after n0 questions, stop when the one-sided exact binomial p of the leading side is < α.
  - **P3:** P0, then k re-asks of the questions with an answer-relevant label; plurality, ties keep the first label.
  - **P4:** P2, then P3 on the asked questions.
  - **count_one:** P1 and P2 are P0, and P4 is P3.
- **Self-checks:** P1 = P0 in answer on every task and order; with gold replies B-all, P0, P1 and P3 are 100%. Both passed.

## Results [Src]
**Policies × groups** (correct % over task × order; mean asks and calls per task; asks relative to B-all):

| Policy | Comparison (24 tasks): correct % | asks | calls | asks / B-all | count_one (12 tasks): correct % | asks | calls | asks / B-all |
|---|---|---|---|---|---|---|---|---|
| B-all | 75.0 | 247.8 | 25.1 | 1.000 | 8.3 | 356.8 | 35.9 | 1.000 |
| P0 | 75.0 | 247.8 | 25.1 | 1.000 | 8.3 | 356.8 | 35.9 | 1.000 |
| P1 | 75.0 | 239.3 | 24.5 | 0.966 | 8.3 | 356.8 | 35.9 | 1.000 |
| P2 α 0.05, n0 50 | 74.7 | 169.4 | 17.3 | 0.684 | 8.3 | 356.8 | 35.9 | 1.000 |
| P2 α 0.01, n0 50 | 74.9 | 209.1 | 21.3 | 0.844 | 8.3 | 356.8 | 35.9 | 1.000 |
| P3 k 2 | 66.7 | 389.4 | 39.3 | 1.572 | 8.3 | 463.0 | 46.8 | 1.298 |
| P3 k 4 | 70.8 | 531.1 | 53.5 | 2.144 | 8.3 | 569.2 | 57.3 | 1.595 |
| P4 α 0.05, n0 50, k 4 | 71.4 | 353.7 | 35.8 | 1.428 | 8.3 | 569.2 | 57.3 | 1.595 |

The full grid is in the next tables and in `outputs/ads_s1_explore.txt`. On count_one every policy was correct in 1 of 12 tasks (8.3%).

**Cost and correct answers, P2 (comparison, 24 tasks):**

| α | n0 | correct % | mean asks | asks / B-all | answers after an early stop | differ from P0 | wrong where P0 right | right where P0 wrong |
|---|---|---|---|---|---|---|---|---|
| 0.2 | 20 | 72.5 | 63.5 | 0.256 | 2,777 | 655 | 366 | 247 |
| 0.2 | 50 | 73.8 | 87.0 | 0.351 | 2,686 | 459 | 241 | 185 |
| 0.1 | 20 | 74.2 | 122.6 | 0.495 | 2,027 | 278 | 153 | 113 |
| 0.1 | 50 | 74.5 | 137.8 | 0.556 | 1,918 | 189 | 101 | 77 |
| 0.05 | 20 | 74.5 | 160.2 | 0.647 | 1,487 | 127 | 73 | 49 |
| 0.05 | 50 | 74.7 | 169.4 | 0.684 | 1,407 | 80 | 46 | 30 |
| 0.01 | 20 | 74.9 | 206.4 | 0.833 | 930 | 20 | 11 | 8 |
| 0.01 | 50 | 74.9 | 209.1 | 0.844 | 907 | 12 | 8 | 4 |

There are 4,800 task × order cases per row (24 tasks × 200 orders). P0 is correct in 75.0% of them.

**Cost and correct answers, P4 (comparison, 24 tasks):**

| α | n0 | k | correct % | mean asks | asks / B-all | wrong where P0 right | right where P0 wrong |
|---|---|---|---|---|---|---|---|
| 0.2 | 20 | 2 | 71.3 | 99.4 | 0.401 | 400 | 247 |
| 0.2 | 20 | 4 | 71.5 | 135.3 | 0.546 | 391 | 247 |
| 0.2 | 50 | 2 | 72.0 | 135.8 | 0.548 | 291 | 185 |
| 0.2 | 50 | 4 | 72.3 | 184.6 | 0.745 | 275 | 185 |
| 0.1 | 20 | 2 | 71.1 | 189.3 | 0.764 | 157 | 113 |
| 0.1 | 20 | 4 | 72.2 | 256.0 | 1.033 | 154 | 113 |
| 0.1 | 50 | 2 | 71.0 | 212.9 | 0.859 | 107 | 77 |
| 0.1 | 50 | 4 | 72.3 | 288.0 | 1.162 | 101 | 77 |
| 0.05 | 20 | 2 | 69.0 | 247.2 | 0.998 | 73 | 49 |
| 0.05 | 20 | 4 | 71.4 | 334.2 | 1.349 | 73 | 49 |
| 0.05 | 50 | 2 | 68.8 | 261.5 | 1.056 | 46 | 30 |
| 0.05 | 50 | 4 | 71.4 | 353.7 | 1.428 | 46 | 30 |
| 0.01 | 20 | 2 | 67.2 | 320.5 | 1.294 | 11 | 8 |
| 0.01 | 20 | 4 | 71.0 | 434.6 | 1.754 | 11 | 8 |
| 0.01 | 50 | 2 | 67.1 | 324.8 | 1.311 | 8 | 4 |
| 0.01 | 50 | 4 | 70.9 | 440.6 | 1.778 | 8 | 4 |

The two error columns count only answers after an early stop of the P2 part. P4's answers after an early stop are as many as P2's with the same α and n0.

## References [Src]
**(i) Gold replies (the same simulation; ceiling).** B-all, P0, P1 and P3 are correct in 100% of comparison and count_one tasks.
- P2 and P4 with gold replies are correct in 89.7% (α 0.2, n0 20) to 100.0% (α 0.01, n0 50) of comparison cases. Their errors there come from the early sampling stop alone.
- Mean asks with gold replies: B-all and P0 247.8 (comparison) and 356.8 (count_one); P1 236.1; P2 51.2 (α 0.2, n0 20) to 190.0 (α 0.01, n0 50).

**(ii) The current root — NOT the same measure.** Version 26's depth-1 runs on the same 36 tasks:
- "Fully correct" scores the whole run (score 1.0), and the sub-calls are every completed sub-call of the run (any prompt). The simulation instead scores the answer from line labels and counts question asks.

| Group | Runs | Fully correct | Median completed sub-calls per run | Mean | Runs without a completed sub-call |
|---|---|---|---|---|---|
| comparison | 96 | 47 (49.0%) | 4.0 | 83.5 | 41 |
| count_one | 48 | 0 (0.0%) | 3.5 | 119.2 | 17 |

## Limits
- **Post hoc and exploratory, on S1 only:** 36 tasks over 2 context windows. The tasks share windows and their answers are not independent. No test is made.
- **Fixed prompts:** the replies come from fixed R1-keyed prompts in batches of 10, a context different from the root's own sub-calls. The simulation assumes that a root could ask any line and aggregate the labels exactly with code.
- **Same replies everywhere:** the re-asks use the other batchings and seeds of the same replay, so they are not independent new calls in a root's session.
- **Cost:** counted in question asks and in calls of 10. Stopping is checked after each question, while a batch of 10 would only allow a check after each call.
- **Gold replies and sampling:** P2 and P4 stop on a statistical test over a subset, so with gold replies they lose correct answers by sampling alone (reference (i)).
- **One model:** Qwen3-4B. The policies and parameters were fixed in `ads_sim.py` before the data, but they are judged here on the same data that may be used to choose one.
