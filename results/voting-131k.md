# Cross-partition voting on 131K data (Kaggle `bnnguynhu/rlm-voting-131k` version 1, 2026-11-30; 0.55 GPU-h)

**Status: STOP (family "sub-call formats"; pre-registered in `ccc82f0`, approved in `cb51ea6`).**
- **Primary test:** on the Step A-131K runs (A131: 42 runs, 20 fixable), A20 gave **fixed 2, broken 7, net −5**, exact two-sided p = 0.180. A20 is the unique plurality of 20 R1-keyed replies per unit (4 batchings × 5 seeds), else the original label.
- **Rule:** GO needs net ≥ 9, p < 0.05 and fixed > broken, with every gate passed. **STOP** by the rule; the printed reason is net −5 < 9.
- **Gates:** every gate passed (every request answered; 87.1–87.6% of items parsable).
- **Label level:** A20 raised label accuracy from 76.4% to 81.9% over the 4,944 units. This is descriptive.

[Src] `experiments/rlm-repro/outputs/vt_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Cross-partition voting on 131K data"; earlier results: [r1keyed-robustness.md](r1keyed-robustness.md)

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses or prompts from the dataset appear here; labels are reported only as indices g0–g5 of the sorted label set. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Units:** the 4,944 (window, question) units with gold of the single-question sub-calls of two run sets at 131,072 tokens, on the same 40 H-131K tasks and 2 windows. Each unit is replayed once by Qwen3-4B-Instruct-2507.
  - **A131:** Step A-131K, versions 11–12, cut 20,000 characters (primary);
  - **RB:** read budget × depth, versions 19–21, cut 2,000 (descriptive).
- **Batchings:**
  - **W0:** the original R1-keyed procedure;
  - **W1–W3:** the robustness procedure with seeds 1–3;
  - 495 batches of 10 each (the last one of 4) and seeds 1001–1005: 9,900 requests.
  - The R1-keyed template, parser, plurality rule and original-label rule are unchanged.
- **A20:** the unique plurality of the 20 replies of a unit, else the original label. A plurality replaces the run's label.
- **Answer level:** the errors-only answer of `822da80`, on the 37 rule-resolved tasks.
- **Gate:** every request answered and ≥ 80% of the 24,720 items parsable, per batching.
- **Decision on A131:** GO iff every gate passes, fixed − broken ≥ 9, exact two-sided p < 0.05 and fixed > broken. Otherwise STOP.

## Session [Src]
| Item | Value |
|---|---|
| Kernel | `bnnguynhu/rlm-voting-131k` version 1 (private; pushed 2026-11-30 11:09:36 +07, `--timeout 10800`) |
| Kernel file | `env.json` "kernel_file" sha256 `131bc9eed3d19d9111067d8466feebe851d244cf28c340b4149f3ec650f4fde0`, 292,774 bytes. This equals the registered kernel and the source pulled from Kaggle. |
| Request list | `env.json` "spec_sha256" `48dd4bb9ec5c6a0969163c52862a3769888c94180350b8721cd53cff4515f4ef`: the kernel's rebuilt 9,900 requests equal the registered list |
| GPUs | 2 × Tesla T4 |
| Kernel clock | 2026-11-30 04:09:44–04:42:55 UTC, **1,991.1 s** |
| Time per part (s) | install 55.6; model download 66.4; vLLM start 119.1; sanity 1.1; W0 437.3; W1 435.4; W2 435.2; W3 437.2 |
| Requests | W0, W1, W2, W3 2,475 each (9,900 of 9,900; distinct keys). 0 errors, 0 skipped at the deadline, 1 attempt each, and every reply finished with "stop". |
| GPU-h | **0.55**: `kaggle quota` went from 0.17 to 0.72 of 30 (2026-11-30 04:48 UTC, week ending 2026-12-05). The kernel clock also gives 0.55. The estimate was 0.56 (point) and 1.54 (upper bound), with a cap of 3.00. |
| Servers and GPUs | GPU memory free before the start and after the stop (`[0, 0]` MiB); the stop ended 4 processes, 0 alive after |

## Run of the analysis [Src]
- **Inputs:** checked before the run, all equal to their registered values:
  - `tools/vt_analysis.py` `cb64bab3…`, `tools/vt_prepare.py` `8c64bdaf…`, `tools/vt_units.json` `d0ddc9c8…`;
  - `kernel_labelcheck/vt_spec.json` `48dd4bb9…`, `kernel_labelcheck/vt_kinput.json` `c6bbc30a…`;
  - `kernel_labelcheck/vt_src.py` `2c91ac20…`, `tools/vt_build.py` `71847327…`, `tools/vt_cost.py` `b030c339…`, `tools/test_vt.py` `884bd84f…`;
  - the pinned `rk_prepare.py`, `rk_analysis.py`, `sf_analysis.py`, `sf_prepare.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py`, `sf_templates.json`;
  - the replies of "Sub-call formats" and "R1-keyed robustness" version 1.
- **Run:** the registered command, once, 2026-11-30 11:48:27 +07. Exit 0, stderr empty; `outputs/vt_analysis.txt` (6,642 bytes, identical to `.stdout`). No deviation.
- **Self-checks reproduced:**
  - (a) S1: original 15 / 1, P1 10 / 3, P2 16 / 2, P3 15 / 2, A20 16 / 1;
  - (b) A131 20 fixable (13 / 7), RB 18 (14 / 4);
  - (c) gold labels fix every differing run.

## Results [Src]
**Gates:**

| Batching | Requests answered | Parsable items | Gate |
|---|---|---|---|
| W0 | 2,475 of 2,475 | 21,609 of 24,720 (87.4%) | passed |
| W1 | 2,475 of 2,475 | 21,591 of 24,720 (87.3%) | passed |
| W2 | 2,475 of 2,475 | 21,535 of 24,720 (87.1%) | passed |
| W3 | 2,475 of 2,475 | 21,658 of 24,720 (87.6%) | passed |

In every batching, 0 of 2,475 replies have a number of numbered lines that differs from the batch. Items not readable: W0 3,111, W1 3,129, W2 3,185, W3 3,062. Every unreadable item had a line for its number.

**Decision (A131, A20; 42 runs, 20 fixable):**

| Fixed | Broken | Unchanged | Net | p (two-sided) | net ≥ 9 | p < 0.05 | fixed > broken | Decision |
|---|---|---|---|---|---|---|---|---|
| 2 | 7 | 33 | **−5** | 0.179688 | no | no | no | **STOP** |

- **Checks:** fixed + broken + unchanged equals the runs in the rule-resolved tasks for every run set and variant below (A131 42, RB 45). Fixed and broken per question group add up to the totals. Every p was recomputed by integer counting and agrees; for example A131 A20 is 2 × 46 / 2⁹.
- **Errors-only answer ≠ gold after A20** (20 − fixed + broken): **25 of 42** runs, against 20 before.

## Descriptive (no decision) [Src]
**Answer level by run set and variant** (fixed / broken / net; p two-sided):

| Variant | A131 (42 runs, 20 fixable) | p | RB (45 runs, 18 fixable) | p |
|---|---|---|---|---|
| **A20** | 2 / 7 / −5 | 0.179688 | 3 / 6 / −3 | 0.507812 |
| W0 alone | 4 / 2 / +2 | 0.687500 | 3 / 4 / −1 | 1.000000 |
| W1 alone | 2 / 7 / −5 | 0.179688 | 3 / 6 / −3 | 0.507812 |
| W2 alone | 8 / 1 / +7 | 0.039062 | 8 / 1 / +7 | 0.039062 |
| W3 alone | 2 / 7 / −5 | 0.179688 | 4 / 6 / −2 | 0.753906 |

**By question group** (fixed of fixable / broken):

| Variant | A131 comparison (13 fixable; 33 runs) | A131 count_one (7; 9 runs) | RB comparison (14; 35 runs) | RB count_one (4; 10 runs) |
|---|---|---|---|---|
| **A20** | 2 / 6 | 0 / 1 | 3 / 4 | 0 / 2 |
| W0 | 4 / 1 | 0 / 1 | 3 / 2 | 0 / 2 |
| W1 | 2 / 6 | 0 / 1 | 3 / 4 | 0 / 2 |
| W2 | 7 / 0 | 1 / 1 | 8 / 0 | 0 / 1 |
| W3 | 2 / 6 | 0 / 1 | 3 / 4 | 1 / 2 |

**By question type, A20** (runs, fixable, fixed / broken):
- A131: compare_two 29, 12, 2 / 6; count_one 9, 7, 0 / 1; argmax 2, 1, 0 / 0; argmin 2, 0, 0 / 0.
- RB: compare_two 32, 13, 3 / 4; count_one 10, 4, 0 / 2; argmax 2, 1, 0 / 0; argmin 1, 0, 0 / 0.

**Label level (4,944 units):**

| Labels | Accuracy | Signed net count error g0–g5 (judged − gold) | Σ\|error\| |
|---|---|---|---|
| original | 76.4% | +11, +548, +110, −352, −317, −5 | 1,343 |
| **A20** | **81.9%** | +242, +155, −89, −164, −173, +29 | 852 |
| W0 | 79.5% | +252, +218, −108, −180, −197, +15 | 970 |
| W1 | 79.8% | +254, +219, −125, −181, −190, +23 | 992 |
| W2 | 79.6% | +259, +217, −148, −164, −183, +17 | 988 |
| W3 | 79.1% | +241, +226, −106, −185, −196, +20 | 974 |

- **A20 plurality:** 4,452 of 4,944 units have a unique plurality under A20; the others keep the original label.
- **Agreement:** the checked label is the same under all four batchings for **3,411 of 4,944 units (69.0%)**.

**Accuracy by overlap with S1** (question text equal to one of S1's 747 units):

| Units | Count | Original accuracy | A20 accuracy |
|---|---|---|---|
| question text shared with S1 | 928 | 77.6% | 85.1% |
| other units | 4,016 | 76.1% | 81.1% |

**Reading [Syn]** (from the tables only):
- **Label level against answer level:**
  - At the label level, A20 was more accurate than every single batching (81.9% against 79.1–79.8%) and had the smallest Σ|error| (852 against 970–992).
  - At the answer level on A131 it broke more runs than it fixed (2 / 7). Two single batchings gave the same 2 / 7 (W1, W3); W0 gave 4 / 2 and W2 8 / 1.
- **Shift in direction:** relative to the original labels, A20 reduced the overcount of g1 (+548 → +155) and the undercounts of g3 (−352 → −164) and g4 (−317 → −173), but raised the overcount of g0 (+11 → +242).
- **Comparison with S1:** on S1 the exploratory A20 gave 16 / 1 (post hoc); on these 131K runs it gave 2 / 7 and 3 / 6.

## Limits (as registered)
- **Designed after S1:** the design was chosen after the exploratory A on S1 was seen (post hoc there). The threshold 9 is S1's share scaled to 20 fixable runs.
- **Not fully independent:** 606 of S1's 694 distinct question texts recur among the 3,384 distinct question texts of the 131K units, so the labels are not fully independent of S1's. Accuracy on the 928 units with a shared question text and on the others is reported apart.
- **Another setting:**
  - 131,072 tokens and `--max-model-len` 65,536 in the source runs, against 32,768 in S1;
  - Step A-131K over two sessions;
  - read budget with a 2,000-character cut, a 5,400 s depth-1 limit and a failed determinism sample.
- **Offline upper bound:** fixed prompts instead of the root's own; the answer level assumes exact aggregation by the root; runs not independent and the binomial p approximate; one model.
- **Ceiling** (`4b86f5a`, descriptive): fixing every fixable comparison run of version 26 would add about 6–9 points of fully correct runs over 160 runs, below the task-level MDE of about 13 points.

## Verbatim output [Src]
`outputs/vt_analysis.txt` holds the full output. The decision lines, verbatim:
```
A131: 42 runs with single-question sub-calls in rule-resolved tasks; errors-only answer differs from gold in 20
A131 A20: fixed 2, broken 7, net -5, unchanged 33 of 42 runs; exact two-sided p = 0.179688
DECISION STOP (fixed - broken -5 < 9)
```

## Data rules
- **Git-ignored:** the replies, the kernel and vLLM logs and `env.json` (`outputs/labelcheck/`), the request list, the kernel input and the built kernel (dataset text, label names), and the templates.
- **Committed analysis output:** aggregates and label indices only. The script's scan found no label name and no question.
