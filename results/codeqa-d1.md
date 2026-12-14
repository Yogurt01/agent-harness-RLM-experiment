# CodeQA: d1 baseline — result (2026-12-14)

**Status: COMPLETE (76 of 76 runs).** Descriptive baseline; no test, no decision. Registration: [docs/codeqa-d1.md](../docs/codeqa-d1.md) (`33e6a68`, approved `39283ed`; "Diagnosis details" added in `573667d` before any reply or trace was read). Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by `tools/cqd1_analysis.py`.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Runs [obs]
| Kernel | Seeds | Rows | Status | Ended by | Guard stops | Wall per run (median; max) | GPU-h (quota) |
|---|---|---|---|---|---|---|---|
| `bnnguynhu/rlm-codeqa-d1-k1` v1 | 1–2 | 38 of 38 | ok 38 | answer ready 35, default answer 3 | 0 | 46.4 s; 153.8 s | 0.66 |
| `bnnguynhu/rlm-codeqa-d1-k2` v1 | 3–4 | 38 of 38 | ok 38 | answer ready 37, default answer 1 | 0 | 51.0 s; 313.4 s | 0.84 |

- Pinned data verified by both kernels (`data.json` sha256 `15d61c22…`, every context and root prompt); all rows and trajectory lines valid JSON; no context overflow; 0 timeouts, 0 hard stops, 0 worker restarts, sub-call cap never reached. **1.50 GPU-h** in all (estimate: point 2.46 and upper 4.86 per kernel). Raw output in `../analysis-raw/codeqa-d1/k1/` and `k2/` (not committed).
- Analysis: `tools/cqd1_analysis.py` (sha256 `aba05de1…`, committed in `573667d` before the run), run once on 2026-12-14, 16 s, exit 0 → `experiments/rlm-repro/outputs/cqd1_analysis.json` (sha256 `31ccb150…`). Tests 11 of 11 PASS on synthetic traces.

## Accuracy (registered rule) [obs]
Run score 1 / 0 by LongBench's `extract_answer`; task score = mean over 4 seeds; benchmark = mean over 19 tasks.

| Measure | Value |
|---|---|
| **Primary accuracy** (no answer = wrong) | **35.53%** (27 of 76 runs correct) |
| 95% interval (percentile bootstrap over tasks, B = 10,000, seed 20261213) | **18.42 – 52.63%** |
| Chance (4 choices) | 25% (primary − chance = +10.53 points; the interval holds 25%) |
| Compensated (no answer = 0.25; secondary) | 39.47% |
| Lenient reading (secondary) | 40.79% |
| Answer forms | official 64, lenient only 11, none 1 |

| Group | Tasks | Primary | Compensated | Lenient |
|---|---|---|---|---|
| Easy | 7 | 32.14% | 36.61% | 39.29% |
| Hard | 12 | 37.50% | 41.15% | 41.67% |
| Short (LongBench class) | 12 | 43.75% | – | – |
| Medium | 7 | 21.43% | – | – |

| Seed | Primary | Compensated | Lenient |
|---|---|---|---|
| 1 | 31.58% | 36.84% | 42.11% |
| 2 | 36.84% | 38.16% | 42.11% |
| 3 | 36.84% | 39.47% | 36.84% |
| 4 | 36.84% | 43.42% | 42.11% |

Per task (primary, % of 4 seeds; codes in the order of `tools/cqd1_tasks.json`): T01 25, T02 0, T03 75, T04 25, T05 0, T06 0, T07 100, T08 25, T09 0, T10 100, T11 0, T12 25, T13 75, T14 0, T15 50, T16 0, T17 75, T18 100, T19 0. **8 tasks wrong in all 4 seeds, 3 right in all 4.** Interpretation [Syn]: with 19 tasks the interval is wide and includes chance; the baseline does not show accuracy above chance.

## Stage diagnosis (76 runs) [obs]
P and A: **not evaluable** (no step-level gold). Coverage counts a context character when it lies in a verbatim run of ≥ 200 context characters in a completed sub-call prompt or in REPL output as the root saw it.

| Measure | Value |
|---|---|
| Runs that never wrote a sub-call | **16 (21.1%)**; all 16 runs without a completed sub-call are "never written" |
| Whole-context scan in code (re / find / count / split / `in context`) | 14 runs |
| Character coverage, union: mean; median | **0.1227; 0.0048** (27 runs 0; max 1.0) |
| Sub-call part: mean; median; runs ≥ 0.99 | 0.1044; 0.0; 4 |
| REPL-output part: mean; median; max | 0.0188; 0.0004; 0.2551 |
| Segment proxy for files (10,000-character segments with ≥ 1 covered character): mean; median | 0.1757; 0.0306 (≥ 50% covered: mean 0.1156) [Syn: not a file count; the contexts have no file delimiter] |
| Sub-calls attempted / completed / failed (sum) | 177 / 164 / 13; per run median 2 (max 12) |
| Context sub-calls (prompt holds a ≥ 200-character context run) | 39 of 164 completed |
| Characters per completed sub-call prompt: median; mean; max | 356; 18,334.8; 100,798 |
| **Failed sub-calls by cause** | **context length 13** (3 runs), other 0 |
| Largest completed sub-call input | 100,798 characters (0.847 of the ≈ 119,072-character limit); 29,505 input tokens = **0.900 of `max_model_len`** 32,768 |
| Failed sub-call prompts | 6 single calls 115,194–345,266 characters (median 117,761.5); 7 in one batch, mean 395,737 characters per prompt; 10 of 13 above the character estimate of the limit (the estimate uses 3.751 characters per token; 3 failed calls lie just below it) |

**Workflow levels** (W0 no context sub-call and no whole-context scan; W1 scan only; W2 context sub-calls, sub-call coverage < 0.99; W3 ≥ 0.99):

| Level | Runs (share) | Accuracy (primary) |
|---|---|---|
| W0 | 53 (69.7%) | 33.96% |
| W1 | 10 (13.2%) | 30.00% |
| W2 | 9 (11.8%) | 44.44% |
| W3 | 4 (5.3%) | 50.00% |

**H flags** (76 runs; correct 27 / wrong 49):

| Flag | Runs | Share | Correct / wrong |
|---|---|---|---|
| Answer ≠ code value (letters) | 0 | 0.0% | 0 / 0 |
| Plan as answer | 0 | 0.0% | 0 / 0 |
| Repeated phase | 6 | 7.9% | 6 / 0 |
| Default answer | 4 | 5.3% | 3 / 1 |
| Out of turns | 4 | 5.3% | 3 / 1 |
| REPL output cut (20,000 characters) | 7 | 9.2% | 2 / 5 |
| Timeout (guard) | 0 | 0.0% | 0 / 0 |

- Correct vs wrong runs: mean union coverage 0.176 vs 0.093; mean sub-calls attempted 3.44 vs 1.71; never wrote a sub-call 2 of 27 vs 14 of 49; levels W0 / W1 / W2 / W3 18 / 3 / 4 / 2 vs 35 / 7 / 5 / 2.
- Guard: 0 stops of any kind, 0 lags, 0 hard restarts, 0 runs above the 2,000 sub-call cap.
- Reading [Syn]: most runs answer without passing repository text to a sub-call (W0 69.7%) and cover a small part of the context (median 0.5%); the few failed sub-calls all exceed the 32K window. No cause is claimed beyond what the detectors measure.

## Beside S1, K131 and OOLONG-Pairs (figures already recorded; nothing re-run) [obs]
Sources: S1 16K and K131 = the diagnosable d1 runs of [stage-diagnosis-d1.md](stage-diagnosis-d1.md) (§1, §4, flag tables, F3, F4); K131 process figures from [stepA131k.md](stepA131k.md) ("Process", "Error records"); S1 timeouts and failures from LOG.md (keyed-batches sessions, versions 27/28, d1 arm); OOLONG-Pairs from [oolong-pairs-d1.md](oolong-pairs-d1.md).

| Measure | S1 16K (144 runs) | K131 (156 runs) | OOLONG-Pairs 32K (20 runs, **INCOMPLETE**) | CodeQA (76 runs) |
|---|---|---|---|---|
| Runs that never wrote a sub-call | 58 (40.3%) | 38 (24.4%) | 3 (15.0%) | 16 (21.1%) |
| Mean coverage (sub-call prompts) | 0.4541 (in-scope lines) | 0.5336 (lines) | 0.6742 (lines) | 0.1044 (characters; union with output 0.1227) |
| W0 / W1 / W2 / W3 (% of runs) | 31.2 / 16.7 / 9.0 / 43.1 | 24.4 / 10.9 / 25.6 / 39.1 | 10 / 10 / 20 / 60 | 69.7 / 13.2 / 11.8 / 5.3 |
| Answer ≠ code value | 36 (25.0%) | 35 (22.4%) | 5 (25%; pair form) | 0 (0%; letter form) |
| Plan as answer | 6 (4.2%) | 15 (9.6%) | 6 (30%; pair form) | 0 (0%) |
| Repeated phase | 6 (4.2%) | 8 (5.1%) | 5 (25%) | 6 (7.9%) |
| Default answer | 9 (6.3%) | 8 (5.1%) | 4 (20%) | 4 (5.3%) |
| Out of turns | 9 (6.3%) | 8 (5.1%) | 4 (20%) | 4 (5.3%) |
| REPL output cut | 2 (1.4%) | 1 (0.6%) | 3 (15%) | 7 (9.2%) |
| Timeout | 0 of 160 | 11 of 160 (soft limit) | 1 of 20 rows | 0 (guard) |
| Runs with sub-calls that did not stop / guard stops | none above 900 s (longest 866.9 s, both arms of the sessions) | 11 timeouts; longest run 5,016.8 s | 1 runaway run (`pairs_06` seed 1, 119,486 requests, no row) | 0 guard stops (longest 313.4 s) |
| Failed sub-calls | 20 in 1 run (list passed as a prompt) | 327 in 8 runs (7 context overflow at a 65,536 window; 320 list prompt type) | 0 [Syn: attempted = completed] | 13 in 3 runs (all context length at 32,768) |

- **Not like for like [Syn]:** OOLONG coverage counts in-scope context lines in sub-call prompts; CodeQA counts context characters (no line or label structure). W1 is keyword labelling on OOLONG and a whole-context scan on CodeQA; W3 is coverage = 1 on OOLONG and sub-call coverage ≥ 0.99 on CodeQA. Two H flags use answer forms that differ by task (single answer, pair set, letter). The guard exists only for CodeQA (from 2026-12-13). S1 and K131 denominators are the diagnosable runs (144, 156) for the flags and 160 for timeouts. OOLONG-Pairs covers 5 of 20 queries.

## Limits
- 19 of 50 code tasks (none of LongBench's "long" class), one model, 4 seeds; descriptive only.
- File coverage is replaced by a segment proxy, because the contexts carry no file delimiter (registration "Diagnosis details").
- The library prompt is not the paper's Qwen3-8B prompt (App. C 1d); the numbers are not comparable with the paper's table without that caveat ([docs/benchmark-feasibility.md](../docs/benchmark-feasibility.md) §4).
- No cause is claimed beyond what the detectors measure.
