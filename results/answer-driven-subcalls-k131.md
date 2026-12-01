# Answer-driven sub-calls: confirmation on K131 (offline simulation on sealed replies; 0 GPU-h)

**Status: STOP (pre-registered in `38d6794`, approved in `19f6c89`).**
- **The test:** on the 25 comparison tasks at 131K, the sampling stop P2 (α 0.1, n0 50; chosen post hoc from S1) against P0 (every distinct question asked once).
- **Cost:** P2 used **0.093** of P0's asks (condition met).
- **Correct answers:** P2 lost **3.14 points** of correct answers (Δ = −3.14, below the −2.0 required). The 95% paired bootstrap lower bound was **−7.66** (below the −5.0 required).
- **Scope:** this is an offline upper bound with fixed prompts and no root.

[Src] `experiments/rlm-repro/outputs/ads_k131_confirm.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Answer-driven sub-calls: confirmation on K131"; exploration: [answer-driven-subcalls-exploration.md](answer-driven-subcalls-exploration.md)

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Data:** the K131 replies of the full-coverage replay (`bnnguynhu/rlm-fullcover-replay` version 1). Every K131 gate had passed. Before this run they had been read only by the gate script.
  - Only rows whose raw line starts with the K131 key were parsed.
  - 5,075 units on 6,364 lines in 2 windows of 131,072 tokens.
- **Simulator:** `tools/ads_sim.py` `ce3ca269…`, unchanged, committed before any real reply. Its reply order and 200 random orders per task were used.
- **Tasks:** 37 rule-resolved tasks: comparison 25 (compare_two 21, argmax 3, argmin 3) and count_one 12. 1 label-independent task was excluded, and 2 tasks whose gold answer the rule does not reproduce.
- **Primary measures (comparison tasks):**
  - cost ratio R = Σ mean asks of P2 / Σ asks of P0;
  - Δ = the mean over tasks of the difference in correct share (P2 over 200 orders, P0 0 or 1), in points;
  - the 95% lower bound L of a paired bootstrap over tasks (B = 10,000, seed 20261202, index 250 of the sorted means).
- **Rule:** GO iff R ≤ 0.70, Δ ≥ −2.0 and L ≥ −5.0.

## Run of the analysis [Src]
- **Script:** `tools/ads_k131_confirm.py` `e33f663d…`, tested by `tools/test_ads_k131.py` (5 / 5 pass).
- **Run:** once, 2026-12-02 01:05:13–01:40:13 +07, after `19f6c89` was pushed; exit 0, stderr empty; `outputs/ads_k131_confirm.txt`. No deviation.
- **Self-checks passed:**
  - the pinned files and the gate output;
  - every K131 request has a row, and every line maps to a unit with 20 replies;
  - 25 + 12 tasks;
  - P1 = P0 in answer on every task and order;
  - gold replies give the gold answer under B-all, P0 and P3 on all 37 tasks.

## Primary result [Src]
| Measure | Value | Condition | Met |
|---|---|---|---|
| Mean asks | P0 1,414.4; P2 131.0 | – | – |
| Cost ratio R | **0.0926** | ≤ 0.70 | yes |
| Correct % | P0 76.00; P2 72.86 | – | – |
| Δ | **−3.14 points** | ≥ −2.0 | **no** |
| 95% lower bound L | **−7.66 points** | ≥ −5.0 | **no** |
| Tasks with a negative / zero / positive difference | 10 / 12 / 3 | – | – |
| **Decision** | **STOP** | | |

## Descriptive (no decision) [Src]
**Comparison tasks (25):**

| Policy | Correct % | Mean asks | Mean calls | Asks / B-all |
|---|---|---|---|---|
| B-all | 76.0 | 1,787.6 | 179.5 | 1.000 |
| P0 | 76.0 | 1,414.4 | 142.2 | 0.791 |
| P1 | 76.0 | 1,333.3 | 133.9 | 0.746 |
| P2 α 0.2, n0 20 | 69.4 | 38.0 | 4.3 | 0.021 |
| P2 α 0.2, n0 50 | 71.6 | 60.0 | 6.4 | 0.034 |
| P2 α 0.1, n0 20 | 71.5 | 103.3 | 10.9 | 0.058 |
| **P2 α 0.1, n0 50 (primary)** | **72.9** | **131.0** | **13.6** | **0.073** |
| P2 α 0.05, n0 20 | 73.2 | 205.4 | 21.1 | 0.115 |
| P2 α 0.05, n0 50 | 73.9 | 225.1 | 23.0 | 0.126 |
| P2 α 0.01, n0 20 | 75.0 | 399.7 | 40.5 | 0.224 |
| P2 α 0.01, n0 50 | 75.2 | 413.0 | 41.9 | 0.231 |
| P3 k 2 | 64.0 | 2,262.3 | 226.6 | 1.266 |
| P3 k 4 | 64.0 | 3,110.2 | 311.5 | 1.740 |
| P4 (16 settings) | 57.0–63.2 | 61.4–903.1 | 6.6–90.8 | 0.034–0.505 |

The P4 grid is in full in `outputs/ads_k131_confirm.txt`.

**count_one tasks (12):** every policy was correct in 0 of 12 tasks (0.0%).
- B-all: 3,182.0 asks.
- P0, P1 and P2: 2,537.5 asks (0.797 of B-all).
- P3 and P4: 3,275.8 (k 2) and 4,014.2 (k 4) asks.

**Merging repeated questions (P0 against B-all):**

| Group | Asks B-all | Asks P0 | Ratio | Correct % B-all / P0 |
|---|---|---|---|---|
| comparison | 1,787.6 | 1,414.4 | 0.791 | 76.0 / 76.0 |
| count_one | 3,182.0 | 2,537.5 | 0.797 | 0.0 / 0.0 |

**Early stops compared with P0 on the same order** (comparison; 5,000 task × order cases per row):

| Policy | Answers after an early stop | Differ from P0 | Wrong where P0 right | Right where P0 wrong |
|---|---|---|---|---|
| P2 α 0.2, n0 20 | 2,800 | 814 | 482 | 154 |
| P2 α 0.2, n0 50 | 2,800 | 577 | 334 | 115 |
| P2 α 0.1, n0 20 | 2,774 | 548 | 327 | 101 |
| **P2 α 0.1, n0 50** | **2,766** | **393** | **232** | **75** |
| P2 α 0.05, n0 20 | 2,659 | 344 | 202 | 61 |
| P2 α 0.05, n0 50 | 2,651 | 262 | 155 | 50 |
| P2 α 0.01, n0 20 | 2,442 | 142 | 77 | 28 |
| P2 α 0.01, n0 50 | 2,435 | 109 | 60 | 22 |

**Gold replies (ceiling, exact policies):** B-all, P0, P3 k 2 and P3 k 4 are correct on 37 of 37 tasks.

**The current root at 131K — NOT the same measure.** Step A-131K's depth-1 runs (cut 20,000) on the same tasks:
- "Fully correct" scores the whole run (score 1.0), and the sub-calls are every completed sub-call of the run. The simulation instead scores the answer from line labels and counts question asks.

| Group | Runs | Fully correct | Median completed sub-calls per run | Mean | Runs without a completed sub-call |
|---|---|---|---|---|---|
| comparison | 100 | 51 (51.0%) | 11.5 | 434.9 | 26 |
| count_one | 48 | 0 (0.0%) | 4.0 | 634.8 | 12 |

## Reading [Syn]
- **Primary test:** stopping by sampling cut P0's asks by more than 90% on the comparison tasks, but lost 3.14 points of correct answers on average. The loss exceeded the registered tolerance (Δ ≥ −2.0, lower bound ≥ −5.0).
- **On S1** (post hoc), the same parameters lost 0.5 points at 0.556 of B-all's asks.
- **Re-asking (P3, P4):** selective re-asking lowered correctness on these tasks too (P3 64.0% against 76.0% for P0).
- **Merging repeated questions:** it saved about 21% of the asks without changing any answer.
- **count_one:** no policy answered any count_one task correctly from these replies.

## Limits
- **Offline upper bound:** the prompts are fixed by us (R1-keyed, batches of 10), not the root's own. The answer assumes exact aggregation of the labels by code.
- **Parameters from S1:** the P2 parameters were chosen post hoc on S1. S1 and K131 share many question texts (606 of S1's 694), so the two sets are not fully independent.
- **Root behaviour untested:** whether a root would follow such a policy is not tested.
- **Not the same measure as fully correct:** the measure is the answer from line labels, not the fully correct score of a run.
- **P3 is one-sided by design:** it re-asks only questions already labelled with an answer-relevant label, so the bias of its labels is part of the design.
- **Two windows:** the 25 comparison tasks share 2 windows, so the bootstrap over tasks ignores this and may be too narrow.
- **One model**, Qwen3-4B.
