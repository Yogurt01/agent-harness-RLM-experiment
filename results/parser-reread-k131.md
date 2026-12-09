# Parser re-read confirmation (K131) (offline; 0 GPU-h)

**Status: STOP (pre-registered in `dba5498`, approved in `c51d46a`; one offline run).**
- **The question:** does re-reading the 20 stored K131 label sets with parser 2 change the comparison accuracy of the planner + harness executor (HA) at 131K? Parser 2 is the registered parser plus a unique prefix / suffix / substring match of one label name.
- **Reproduction check:** passed. HA-original gave 1,276 of 2,000 cells (63.8000 points) and 13 / 9 / 3 against d1, as recorded.
- **Primary test (T1):** HA-parser2 − HA-original on the 25 comparison tasks = **−2.8000 points** (= −14/5); 2 tasks up / 3 down / 20 tied; exact p = 1.000000; Holm-adjusted p = 1.000000; not rejected → **STOP**. GO conditions (i) and (ii) fail, and (iii) holds in only 2 of the 4 line sets.
- **T2 (does not change the decision):** HA-parser2 − d1 = +10.0000 points; 13 / 9 / 3; p = 0.421443; Holm-adjusted p = 0.842886; not rejected.
- **No MDE** was computed for this test (registered Limit).

[Src] `experiments/rlm-repro/outputs/parser2_k131.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Parser re-read confirmation (K131)"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. The d1 control is Step A-131K (versions 11 and 12).
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses, plans, replies or prompts from the dataset appear here; label codes are g0–g5. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Origin:**
  - In the 20 stored S1 sets, 1,752 of the 1,787 unreadable items had a label part matching exactly one label name. That name was always g1 [Src: [majority-labels-harness.md](majority-labels-harness.md), "Descriptive (post hoc): task dependence and unreadable labels", C2].
  - Parser 2 was designed post hoc on S1. Its S1 development results were disclosed before the run: HA 72.7083 → 79.5833 points.
- **Data:**
  - labels: the 20 stored K131 label sets of the full-coverage replay;
  - runs: the 25 comparison tasks × 4 seeds of version 33, with their stored plans;
  - executor: the registered executor and scorer;
  - no model or planner call.
- **Task score:** fully correct; HA = mean over 20 sets × 4 seeds; d1 = mean over 4 seeds.
- **Tests:**
  - method: exact two-sided paired sign-flip, unit = task (25), Holm over {T1, T2} at α = 0.05, intention to treat;
  - **GO** only if all three hold: (i) T1 is rejected after Holm; (ii) T1's mean difference is > 0; (iii) the mean change is ≥ 0 in at least 3 of the 4 C1 line sets (9, 8, 6, 2 tasks);
  - T2 does not change the decision.

## Run of the analysis [Src]
- **Approval:** `RUN = False` → `RUN = True` in `tools/parser2_k131.py` (the one registered change). The sha256 is `1fd0da9b87dba8c878a477c2c1af09d982121edeb0cfe218499880703d147e44`, equal to the registered run file. It was committed in `c51d46a` and pushed before the run.
- **Registered run:**
  - The registered command was run once, 2026-12-09 22:03:34–22:05:15 +07: exit 0, stderr empty, no deviation.
  - Output: `outputs/parser2_k131.txt`, with an identical `.stdout`, plus `.stderr`, `.exit` and `.when`.
  - A copy of the raw output is kept outside the repository.
- **Checks in the run, in the registered order:**
  - JSON: 12,032 lines valid (the replies file, `results.jsonl` and 156 trajectory files);
  - pins passed;
  - the registered-parser re-read equals the stored sets, and 156 of 156 set scores were re-executed exactly;
  - reproduction: 1,276 of 2,000 = 63.8000, 13 / 9 / 3.
- **Arithmetic checks (post-run, by hand from the output):**
  - **Task counts:** 2 + 3 + 20 = 25 and 13 + 9 + 3 = 25.
  - **Line sets:** 9 × (−70/9) + 8 × (−25) + 6 × (100/3) + 2 × 0 = −70; −70 / 25 = −2.8000 = T1.
  - **T2 consistency:** HA-parser2 = 63.8000 − 2.8000 = 61.0000; d1 51.0000; difference +10.0000 = T2.
  - **Per-set means:** the per-set after-scores sum to 1,220 over 20 sets (61.0000); the before-scores sum to 1,276 (63.8000).
  - **Batching means:** they equal the per-set lists (W3 before: (4 × 60 + 56) / 5 = 59.20).
  - **Holm:** T2 2 × 0.421443 = 0.842886; T1 max(0.842886, 1.000000) = 1.000000.
  - **Labels:** unknown lines fell by 13,815 − 235 = 13,580, the same as the change of g1's net error (−6,786 → +6,794). Label accuracy rose by 9,570 lines.
  - **Not recomputed:** T1's exact p was not recomputed independently, because the per-task differences are not in the output and the analysis runs only once.

## Tests [Src]
| Test | Tasks | Difference (unrounded) | Tasks up / down / tied | Exact p | Holm-adjusted p | Result |
|---|---|---|---|---|---|---|
| **T1 (primary): HA-parser2 − HA-original, 131K** | 25 | **−2.8000 points** (= −14/5) | 2 / 3 / 20 | 1.000000 | 1.000000 | not rejected |
| T2: HA-parser2 − d1 (Step A-131K), 131K | 25 | +10.0000 points | 13 / 9 / 3 | 0.421443 | 0.842886 | not rejected (does not decide) |

| GO condition | Value | Holds |
|---|---|---|
| (i) T1 rejected after Holm | not rejected | no |
| (ii) T1 mean difference > 0 | −2.8000 | no |
| (iii) mean change ≥ 0 in ≥ 3 of 4 line sets | 2 of 4 | no |
| **Decision** | | **STOP** |

## Descriptive (registered, no test) [Src]
**By line set** (mean change of the task score, points):

| Line set (tasks) | Mean change |
|---|---|
| 9 | −7.7778 (= −70/9) |
| 8 | −25.0000 |
| 6 | +33.3333 (= 100/3) |
| 2 | +0.0000 |

**By batching** (comparison fully correct of 100, mean over each batching's 5 seeds):

| Batching | Before | After |
|---|---|---|
| W0 | 76.00 | 68.00 |
| W1 | 60.00 | 60.00 |
| W2 | 60.00 | 56.00 |
| W3 | 59.20 | 60.00 |

**By set:**
- Comparison of 100: 1 set up, 10 down, 9 equal.
- Before: 76 in the 5 W0 sets, 56 in one W3 set, 60 in the other 14.
- After: 68 in the 5 W0 sets, 56 in the 5 W2 sets, 60 in the other 10.

**Labels** (sum over the 20 sets, 127,280 lines; net error = signed error per code):

| | Unknown lines | Label accuracy | Net error g0 | g1 | g2 | g3 | g4 | g5 |
|---|---|---|---|---|---|---|---|---|
| Before (registered parser) | 13,815 (10.85%) | 93,381 (73.37%) | +5,200 | −6,786 | −4,997 | −3,727 | −3,670 | +165 |
| After (parser 2) | 235 (0.18%) | 102,951 (80.89%) | +5,200 | +6,794 | −4,997 | −3,727 | −3,670 | +165 |

**Other:**
- **count_one fully correct** (of 960): 20 before, 20 after.
- **Model or network calls by the analysis:** 0.

## Limits (registered)
- **Dependent tasks:** the 25 tasks use only 4 line sets (2 independent components), and the task-level p treats them as independent.
- **Scope:** the result holds for these tasks, these 2 windows and these 20 stored sets only.
- **Post hoc design:** the parser was designed post hoc on S1 (16K).
- **Re-read only:** no new labels (batches of 10, Qwen3-4B, trec_coarse); the plans are the stored ones.
- **No MDE:** none was computed; "not rejected" does not mean "no effect".
