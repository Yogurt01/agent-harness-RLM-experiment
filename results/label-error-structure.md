# Structure of label errors and answers (descriptive, post hoc; 0 GPU-h)

**Status: descriptive, post hoc, no test, no decision.** Ordered by the project lead on 2026-12-09, after checking `c46aac3`. The design below was written into this file before the tool was run, and it is not changed after the results were seen. Results follow under "Results".

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses, plans, replies or prompts from the dataset appear here; label codes are g0–g5 (index in the sorted label set). Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design (fixed before the run)
**Data.** No model or planner call is made.
- **16K (S1):** the 24 comparison tasks of version 32 with their stored plans (4 seeds each), and the 20 stored S1 label sets of the full-coverage replay.
- **131K (K131):** the 25 tested comparison tasks of version 33 with their stored plans (4 seeds each), and the 20 stored K131 label sets.
- **Parsers:** each set is read with the registered parser (`sf_analysis.parse_r1` + `strategy_analysis.parse_label`, "old") and with parser 2 (`tools/parser2.py`).
- **Executor:** the registered HA executor (`ha_execute` of the built ha131-a runner) with its scorer.
- **Task score:** HA's task score is the share fully correct over sets × 4 seeds.

**Self-checks (the tool stops before any result if one fails).**
- The old-parser sets equal the stored sets (`ha131_build.set_labels`), and the K131 codes equal the runner's `HA_SET_CODES`.
- The rows' stored set scores are reproduced: 156 of 156 at 131K, and set 0 = version 32 in 144 of 144 at 16K.
- Comparison cells reproduce the recorded totals:
  - old parser: 1,396 of 1,920 at 16K and 1,276 of 2,000 at 131K;
  - parser 2: 1,528 of 1,920 at 16K and 1,220 of 2,000 at 131K.
- The fast executor path used in E2 (below) gives exactly the same scores as `ha_execute` on all 20 × 2 × 2 real sets.

**E1: gold gap.**
- **In-scope lines:** the lines of the task's window that are in scope of its rule (`subcall_repeat_analysis.scope_rule` / `in_scope`); gold labels come from the labelled window text.
- **Compared labels:**
  - compare_two: the two named labels;
  - argmax: the candidate with the highest gold count and the one with the second highest;
  - argmin: the lowest and the second lowest.
  - Ties are ordered by gold count, then code.
- **Gold gap:** |gold count a − gold count b| / in-scope lines × 100.
- **Groups:** < 2%, 2–5%, 5–10%, ≥ 10% (lower bound included).
- **Per group:**
  - the number of tasks;
  - the mean HA task score, old parser (20 sets);
  - the mean HA task score, parser 2 (20 sets).
- **Spearman coefficient** between gold gap and HA task score: per length and parser, average ranks for ties, no p.
- **Ratio:**
  - for each task × set, |net_a − net_b| / gold gap in lines, where net_x = (in-scope lines labelled x in the set) − (gold count of x), and "unknown" counts for no label;
  - the median is taken over task × set cells, per length and parser; the share of cells with ratio ≥ 1 is reported too;
  - tasks with gold gap 0 are left out, and their number is reported.

**E2: controlled label noise.**
- **Base:** the gold label of each unit (the labelled item of the replay; 776 units at 16K, 5,075 at 131K). No unit has two different gold labels.
- **Injection:** errors are injected per unit, independently. The codes are rebuilt per line, and the stored plans run on them.
- **Error rates:** e ∈ {0, 2, 5, 10, 15, 20, 27}%.
- **Structures:**
  - **(s) symmetric:** a unit is wrong with probability e, and the wrong label is drawn uniformly from the other 5.
  - **(m) empirical:**
    - Confusion counts n_ij are taken from the 20 S1 sets read by parser 2 (items = unit × set; 15,520). Columns are the 6 codes plus "unknown".
    - Per gold code i: r_i = 1 − n_ii / n_i, and r̄ = the overall error share.
    - A unit of gold i is wrong with probability min(1, r_i × e / r̄). The wrong outcome is drawn from row i's off-diagonal counts, with "unknown" a possible outcome.
    - The number of codes capped at 1 is reported.
  - **(b) biased:**
    - For each target code j in turn (g0–g5): a unit with gold ≠ j gets label j with probability min(1, e × N / N≠j), where N = units at that length and N≠j = those with gold ≠ j; units with gold j are unchanged.
    - Per seed, the score is averaged over the 6 targets. The per-target means are reported as well.
- **Seeds:** 50 fixed seeds (1–50) per cell. The random generator is `random.Random(int(sha256("length|structure|target|e|seed")[:16], 16))`, with units in sorted order.
- **Measure:**
  - comparison fully correct (%) over task × planner seed (96 runs at 16K, 100 at 131K);
  - per cell: the mean over the 50 seeds and the 2.5th / 97.5th percentiles (linear interpolation between order statistics);
  - the mean realised error share (units whose label ≠ gold) is reported per cell.
- **Reference:** at each length, the observed HA comparison score of the 20 real sets (old parser and parser 2) and their observed unit-level error share (items = unit × set whose label ≠ gold, "unknown" included).
- **Fast executor path:** for each (task, seed), the in-scope lines of the plan are fixed once. The answer comes from the runner's own `ha_answer` on (user, label) pairs in line order, and is scored with the runner's `oolong_synth_score`. This path is verified against `ha_execute` (self-checks).

**Tool and output.** `tools/label_error_descr.py` writes `outputs/label_error_descr.txt` (aggregates and codes only; output scan for label names and questions). The helpers are checked on synthetic data before the real run. The tool is run on the real data once; a crash before output is fixed and re-run, and recorded.

**Limits.**
- **Post hoc and descriptive.**
- **Not independent:** the tasks share line sets (C1: 3 sets at 16K, 4 at 131K).
- **Gold vs plan scope:** E1 uses the gold scope rule, not the plan.
- **Error models:** E2's models are independent per unit and do not reproduce dependence within a batch or between lines.
- **One matrix for both lengths:** the (m) matrix comes from S1 and is applied at 131K too.

## Results
[Src] `experiments/rlm-repro/outputs/label_error_descr.txt`

### Run [Src]
- **Design file:** the design above had sha256 `fbab9d6c…` before the run, and it is unchanged up to the heading "Results".
- **Helpers:** checked on synthetic data in scratch before the real run (pair choice, groups, ranks and Spearman, percentiles, confusion scaling, injection rates, determinism, the fast path with a stand-in runner).
- **Attempt 1:** 2026-12-09 23:26:22–23:27:42 +07, exit 1, a crash before any output (`outputs/label_error_descr.attempt1.*`, kept on disk, not committed: the traceback holds home paths). A lambda in the per-length loop read the loop variable late, so the 16K step looked up 131K units (KeyError). The self-checks had passed, and no result was printed.
- **Fix and re-run:** the variable was bound at definition (one line; tool sha256 after the fix `ab325447…`). The re-run was 2026-12-09 23:28:09–23:32:58 +07, exit 0, stderr empty, output `outputs/label_error_descr.txt` (identical `.stdout`). No other run on the real data.
- **Self-checks, passed at both lengths:**
  - the old-parser sets equal the stored sets;
  - the stored scores are reproduced;
  - comparison cells: 1,396 (old) and 1,528 (parser 2) of 1,920 at 16K; 1,276 and 1,220 of 2,000 at 131K;
  - the fast path equals `ha_execute` on all 80 real sets.
- **Network:** 0 network calls.

### E1: gold gap [Src]
Gold gap between the compared labels, as % of the task's in-scope lines. The median gap is 6.44% at 16K (range 0.00–15.72) and 7.69% at 131K (range 0.00–23.08).

| Length | Group | Tasks | HA fully correct, old parser (mean of task scores, %) | Parser 2 |
|---|---|---|---|---|
| 16K | < 2% | 3 | 23.33 | 36.67 |
| 16K | 2–5% | 7 | 66.43 | 72.14 |
| 16K | 5–10% | 11 | 82.73 | 90.45 |
| 16K | ≥ 10% | 3 | 100.00 | 100.00 |
| 131K | < 2% | 4 | 36.25 | 18.75 |
| 131K | 2–5% | 4 | 50.00 | 50.00 |
| 131K | 5–10% | 9 | 72.22 | 83.33 |
| 131K | ≥ 10% | 8 | 75.00 | 62.50 |

| Length | Parser | Spearman (gold gap, HA task score) | Median of \|net_a − net_b\| / gold gap | Cells with ratio ≥ 1 | Cells (tasks with gap 0 left out) |
|---|---|---|---|---|---|
| 16K | old | +0.6319 | 0.7143 | 40.68% | 440 (2) |
| 16K | parser 2 | +0.5822 | 0.6000 | 38.41% | 440 (2) |
| 131K | old | +0.3471 | 0.6667 | 29.76% | 420 (4) |
| 131K | parser 2 | +0.3171 | 0.7812 | 34.29% | 420 (4) |

### E2: controlled label noise [Src]
**Empirical matrix (m):** 15,520 S1 items read by parser 2. The error share per gold code is g0 6.36%, g1 13.57%, g2 38.77%, g3 21.86%, g4 25.43% and g5 1.10%; overall 19.18%. No code was capped at probability 1.

**Reference, the 20 real sets:**
- **16K:** HA comparison 72.71% (old) and 79.58% (parser 2); unit-level error share 27.74% (old) and 19.18% (parser 2); 776 units, 96 runs.
- **131K:** HA comparison 63.80% (old) and 61.00% (parser 2); unit-level error share 30.85% (old) and 21.42% (parser 2); 5,075 units, 100 runs.

**Comparison fully correct (%):** mean over 50 seeds [2.5th–97.5th percentile]. For (b), the score is averaged over the 6 target codes per seed.

| e (%) | 16K (s) | 16K (m) | 16K (b) | 131K (s) | 131K (m) | 131K (b) |
|---|---|---|---|---|---|---|
| 0 | 100.00 [100.00–100.00] | 100.00 [100.00–100.00] | 100.00 [100.00–100.00] | 100.00 [100.00–100.00] | 100.00 [100.00–100.00] | 100.00 [100.00–100.00] |
| 2 | 97.75 [83.33–100.00] | 95.83 [75.00–100.00] | 93.32 [85.89–98.61] | 93.44 [80.00–99.10] | 91.20 [76.00–96.00] | 92.72 [86.97–96.00] |
| 5 | 91.58 [71.77–100.00] | 90.08 [75.00–100.00] | 84.12 [79.32–90.82] | 90.24 [72.90–96.00] | 89.20 [76.00–96.00] | 84.68 [78.82–89.18] |
| 10 | 83.33 [59.27–100.00] | 79.17 [66.67–95.83] | 76.83 [70.14–82.64] | 83.52 [68.00–96.00] | 80.24 [64.00–92.00] | 77.21 [71.33–84.52] |
| 15 | 80.75 [62.50–95.83] | 73.08 [62.50–87.50] | 72.32 [67.36–79.39] | 81.04 [68.00–96.00] | 75.52 [60.90–92.00] | 69.31 [62.30–75.18] |
| 20 | 78.50 [59.27–94.90] | 67.25 [50.94–79.17] | 69.46 [63.51–74.15] | 77.84 [60.90–94.20] | 65.92 [48.00–84.00] | 64.81 [59.12–69.85] |
| 27 | 70.92 [54.17–87.50] | 60.92 [46.77–79.17] | 65.85 [61.96–70.14] | 74.96 [64.00–88.00] | 54.00 [40.00–67.10] | 60.88 [57.48–65.33] |

**Realised error share:** within 0.4 points of e in every cell, except (m) at 131K. There the per-code mix differs from S1, giving 2.11, 5.27, 10.30, 15.50, 20.84 and 28.06% for e = 2–27.

**(b) by target code** (mean over 50 seeds, %):

| e (%) | 16K g0 | g1 | g2 | g3 | g4 | g5 | 131K g0 | g1 | g2 | g3 | g4 | g5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 98.67 | 90.08 | 95.17 | 87.25 | 94.83 | 93.92 | 95.12 | 91.76 | 92.00 | 90.80 | 92.72 | 93.92 |
| 5 | 92.25 | 79.67 | 90.58 | 72.25 | 85.75 | 84.25 | 88.56 | 85.28 | 86.24 | 90.08 | 86.24 | 71.68 |
| 10 | 80.67 | 74.42 | 84.08 | 69.00 | 79.42 | 73.42 | 86.48 | 74.32 | 77.36 | 78.64 | 82.00 | 64.48 |
| 15 | 74.58 | 71.00 | 80.83 | 67.17 | 72.50 | 67.83 | 76.48 | 65.76 | 70.56 | 69.76 | 73.28 | 60.00 |
| 20 | 70.00 | 66.00 | 78.50 | 65.67 | 70.92 | 65.67 | 66.88 | 63.28 | 68.32 | 63.36 | 69.44 | 57.60 |
| 27 | 67.83 | 63.08 | 77.00 | 60.42 | 66.25 | 60.50 | 62.80 | 59.04 | 62.88 | 61.44 | 66.24 | 52.88 |

**Descriptive readings (no test) [Syn]:**
- **E1 at 16K:** the HA task score rises with the gold gap; the 3 tasks under 2% average 23.33 (old parser) and the 3 tasks at ≥ 10% average 100.
- **E1 at 131K:** the order is weaker (Spearman +0.35 / +0.32), and 8 tasks at ≥ 10% average 75.00 / 62.50.
- **Net error and gap:** the median net-error difference between the two compared labels is 0.60–0.78 times the gold gap. In 30–41% of task × set cells it is at least the gold gap.
- **E2, gold labels:** with gold labels (e = 0), the stored plans give 100% at both lengths.
- **E2 at 16K:** the real sets score higher than the independent-noise models at a similar error share. Parser 2 gives 79.58% at 19.18% error, against (m) 67.25% and (s) 78.50% at e = 20%. The old parser gives 72.71% at 27.74%, against (m) 60.92% and (s) 70.92% at e = 27%.
- **E2 at 131K:**
  - the old-parser sets (63.80% at 30.85%) lie between (m) 54.00 and (s) 74.96 at e = 27%;
  - the parser-2 sets (61.00% at 21.42%) lie below all three structures at e = 20% ((m) 65.92, (b) 64.81, (s) 77.84).
