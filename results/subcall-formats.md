# Sub-call formats (Kaggle `bnnguynhu/rlm-subcall-formats` version 1, 2026-11-27; about 0.17 GPU-h)

**Status: R1-keyed GO; R3 STOP; R2 STOP (incomplete) (family "sub-call formats"; pre-registered in `25cbef6`, approved in `0aac010`).**
- **R1-keyed (numbered batches of 10):** fixed 15, broken 1, **net 14** of 50 runs, the threshold exactly. Exact binomial p = 0.000519, rejected under Holm. **GO.**
- **R3 (label definitions):** fixed 11, broken 1, net 10. p = 0.006348, rejected under Holm, but net 10 < 14. **STOP.**
- **R2 (symmetric yes / no, scored):**
  - The kernel's scoring sanity check failed: for "Is 17 + 25 equal to 41?" the 4B model scored "yes" far above "no".
  - By the registered rule no R2 request was sent, so R2 failed its gate. **STOP (incomplete)**, with no result at the answer level.
- **What a GO means here:** an upper bound under exact aggregation, with a prompt fixed by us, offline and without a root (see Limits). It is not an end-to-end result.

[Src] `experiments/rlm-repro/outputs/sf_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Sub-call formats (offline replay)"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses or prompts from the dataset appear here; labels are reported only as indices g0–g5 of the sorted label set. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Motivation:** the mentor's reply of 2026-11-27 (change how the root splits the work so that the answer depends less on single labels) and [decomposition-strategies.md](decomposition-strategies.md).
- **Units:** the label-check pilot's 747 single-question units of S1 (Qwen3-4B-Instruct-2507, trec_coarse 16K, 2 windows), labelled again offline by Qwen3-4B with prompts fixed by us (no root).
- **Arms:**

| Arm | Format | Requests |
|---|---|---|
| R3 | multi-class prompt with a one-sentence definition per label | 747 × seeds 1001–1005 |
| R2 | one symmetric yes / no prompt per (unit, label), scored | 4,482 |
| R1-keyed | 75 numbered batches of 10, one batching for all seeds | × 5 seeds |

- **Checked label (R3, R1-keyed):** the unique plurality of the parsable replies, else the original label.
- **Answer level:** the errors-only answer of `822da80` on the 50 S1 depth-1 runs in rule-resolved tasks. At most 32 runs can be fixed, since the errors-only answer differs from gold in 32 of 50.
- **Decision:** GO iff fixed − broken ≥ 14 and the exact binomial test is rejected under Holm over {R1-keyed, R2, R3} at 0.05.
- **Gates:** R3 and R1-keyed need every request answered and ≥ 80% parsable; R2 needs its scoring sanity checks passed and every request scored.

## Session [Src]
| Item | Value |
|---|---|
| Kernel | `bnnguynhu/rlm-subcall-formats` version 1 (private; pushed 2026-11-27 22:53:35 +07, `--timeout 10800`); the pulled source has the registered sha256 `a784c8e1…` (585,836 bytes) |
| GPUs | 2 × Tesla T4 (env.json) |
| Kernel clock | 15:53:46–16:03:53 UTC, **606.8 s**: install 56.9, model download 68.7, vLLM start 126.9, sanity 1.1, R2 sanity 0.7, R3 282.0, R1-keyed 66.7 |
| GPU-h | **about 0.17** (from the kernel clock; the weekly quota refreshed at 2026-11-28 00:00 UTC before it was read; estimate 0.69, cap 3.00) |
| R2 scoring sanity | "42" above "41" (−1.2 × 10⁻⁷ vs −24.2): passed; "yes" above "no" for the true sum (−0.033 vs −17.7): passed; **"no" above "yes" for the false sum: failed (yes −0.013, no −20.6)** |
| R2 | not sent (0 of 4,482 requests, 0 of 8,964 scorings; no R2 stage, so no `skipped_deadline` count); the kernel wrote no `sf_scores.jsonl` |
| R3 | 3,735 of 3,735 replies, 0 errors, 0 skipped, all finished with "stop" |
| R1-keyed | 375 of 375 replies, 0 errors, 0 skipped, all finished with "stop" |
| Servers and GPUs | GPU memory free before the start and after the stop (`[0, 0]` MiB); the stop ended 4 processes, 0 alive after; no infrastructure error |

## Run of the analysis [Src]
- **Inputs:** before the run, `tools/sf_analysis.py` `a6a0a172…`, `kernel_labelcheck/sf_templates.json` `e118facc…`, `kernel_labelcheck/sf_spec.json` `d7059ab5…` and `tools/sf_units.json` `870ed282…` equal their pinned values.
- **Run:** the registered command, once, 2026-11-28 08:20:59 +07. Exit 0, stderr empty; `outputs/sf_analysis.txt` (4,151 bytes, identical to `.stdout`).
- **Deviation (2026-11-28, before the run):** the kernel appends R2 rows to `sf_scores.jsonl` as they finish, so with R2 not sent it wrote no file, and the registered `--scores` path did not exist. An empty file (0 rows, the state the kernel left) was created at that path so that the registered command could read it. No code, threshold or rule was changed.
- **Self-checks reproduced:**
  - errors-only baseline: 50 runs, 32 differ;
  - the pilot's A (3 / 2) and E (4 / 2);
  - gold through both paths: 32 / 0.

## Results [Src]
**Gates:**

| Arm | Requests answered | Parsable | Gate |
|---|---|---|---|
| R1-keyed | 375 of 375 | 3,321 of 3,735 items (88.9%) | passed |
| R2 | 0 of 4,482 (sanity check failed) | – | **failed** |
| R3 | 3,735 of 3,735 | 3,735 of 3,735 replies (100.0%) | passed |

**Decisions (answer level, 50 runs):**

| Arm | Fixed | Broken | Unchanged | Net | Raw p | Holm-adjusted p | Holm rejected | Decision |
|---|---|---|---|---|---|---|---|---|
| **R1-keyed** | 15 | 1 | 34 | **14** | 0.000519 | 0.001556 | yes (0.000519 ≤ 0.05 / 3) | **GO** |
| R3 | 11 | 1 | 38 | 10 | 0.006348 | 0.012695 | yes (≤ 0.05 / 2) | **STOP** (net 10 < 14) |
| R2 | – | – | – | – | 1 (incomplete) | 1 | no | **STOP** (incomplete: gate failed) |

- The Holm-adjusted p values are recomputed from the printed raw p (the script prints raw p and the Holm decision). Fixed + broken + unchanged = 50 for each arm.
- **Errors-only answer ≠ gold after the arm:** R1-keyed **18** of 50, R3 **22** of 50 (32 of 50 with the original labels; 32 − fixed + broken).

**By question type (runs; runs whose errors-only answer differs from gold before any arm, i.e. the runs an arm can fix; fixed / broken):**

| Question type | Runs | Fixable | R1-keyed | R3 |
|---|---|---|---|---|
| argmax | 2 | 2 | 2 / 0 | 0 / 0 |
| argmin | 3 | 3 | 2 / 0 | 1 / 0 |
| compare_two | 29 | 12 | 10 / 0 | 8 / 0 |
| count_one | 16 | 15 | 1 / 1 | 2 / 1 |
| total | 50 | 32 | 15 / 1 | 11 / 1 |

Fixable counts: `tools/label_check_analysis.RECORDED_QB` (the recorded errors-only baseline, reproduced by self-check (a)).

**Label level (747 units; descriptive; original accuracy 75.6%):**

| Arm | Checked accuracy | Fixes (fix rate) | Breaks (break rate) | Units kept at the original label (no parsable reply) | Unparsable replies or items |
|---|---|---|---|---|---|
| R3 | **83.7%** | 106 (58.2% of 182 wrong) | 46 (8.1% of 565 correct) | 0 | 0 of 3,735 |
| R1-keyed | **80.6%** | 99 (54.4%) | 62 (11.0%) | 73 | 414 of 3,735 items (11.1%) |

**Signed net count error per label index** (descriptive): over the **747 units, each counted once** (not once per run in which it occurs); per label index, the units judged with that label minus the units whose gold label it is:

| Labels | g0 | g1 | g2 | g3 | g4 | g5 |
|---|---|---|---|---|---|---|
| original | −10 | +43 | +90 | −70 | −62 | +5 |
| R3 | +4 | +16 | +45 | −7 | −58 | 0 |
| R1-keyed | +22 | +27 | +1 | −21 | −33 | +4 |

- **Sums:** the original row sums to −4 because 4 of the 747 units have an unparsable original label (they count for no label: 182 wrong originals, of which 178 parsable). R3 and R1-keyed give every unit a label (the plurality or, failing it, the original), so their rows sum to 0.
- The printed R2 line (−78, −135, −155, −120, −136, −123) is minus the gold count per label: R2 has no judgement, so the line cannot be interpreted.

**R1-keyed descriptive measures:**
- Replies whose numbered lines differ in number from the batch's questions: **0 of 375**.
- Items not readable: **414 of 3,735**. All 414 had a line for their number; the label on that line was not parsable.

**R2 descriptive measures** (recall and FPR per label, compare_two pair gaps, units counted for ≥ 2 labels or for none, ties of argmax): **not computed**, because no R2 vector exists (the script prints them only when a vector exists).

## Reading [Syn]
1. **Numbered batches of 10 reached the threshold exactly** (net 14; 15 fixed, 1 broken). Most fixes came from compare_two runs: 10 fixed of the 29 compare_two runs, i.e. 10 of the 12 fixable ones. The argmax / argmin runs gave 4 fixed of 5 runs, all 5 fixable. count_one runs, which need exact counts, gained nothing net: 1 fixed and 1 broken of 16 runs, 15 of them fixable.
2. **Definitions gave the most accurate labels but fewer fixed runs.** R3 reached 83.7% label accuracy against 80.6% for R1-keyed, but fixed 11 runs against 15.
   - Label accuracy and answer-level fixes do not order the arms the same way.
   - R1-keyed's 73 units without a parsable item keep the original label, and its errors are spread differently across labels: its signed count errors are smaller than R3's for g2 and g4 and larger for g0, g1 and g3.
3. **Both generated formats reduce the one-directional count bias of the original labels for most label indices:** R3 for all six, R1-keyed for five (g0 grows from −10 to +22); e.g. g2 +90 → +45 / +1, g3 −70 → −7 / −21. g4 stays undercounted in all three (−62, −58, −33).
4. **R2 was not tested.** The 4B model answered "yes" to a false arithmetic statement with near certainty in the scoring sanity check, which is the failure the check was meant to catch; the binary format remains untested.

## Exploratory (post hoc) [Src]
**POST HOC, descriptive only; no test and no decision.** Requested by the project lead on 2026-11-28 after the registered result was read. `tools/sf_exploratory.py` (output `outputs/sf_exploratory.txt`) recomputes, from the replies already recorded, each check's label accuracy, the signed net count error per label index (747 units, each once), its sum of absolute values and the answer-level fixed / broken (errors-only answer, 50 runs). Its self-check reproduces every recorded label accuracy and fixed / broken (A, E, F, R3, R1-keyed) and the recorded signed errors. A and E: label-check pilot (Qwen3-4B, the root's prompt re-sent; E verifies the original label); F: checker strength and confidence (Qwen2.5-32B-Instruct-AWQ).

| Check | Label accuracy | Signed net count error g0–g5 | Sum of absolute errors | Fixed / broken | Fixed − broken |
|---|---|---|---|---|---|
| original | 75.6% | −10, +43, +90, −70, −62, +5 | 280 | – | – |
| A | 75.4% | −9, +44, +92, −69, −65, +6 | 285 | 3 / 2 | 1 |
| E | 74.7% | −3, +21, +112, −74, −59, +3 | 272 | 4 / 2 | 2 |
| F | 81.5% | −4, +37, +26, −50, −11, +2 | 130 | 5 / 3 | 2 |
| R3 | 83.7% | +4, +16, +45, −7, −58, 0 | 130 | 11 / 1 | 10 |
| R1-keyed | 80.6% | +22, +27, +1, −21, −33, +4 | 108 | 15 / 1 | 14 |

**Listing: sum of absolute errors against fixed − broken** (ascending sum; no regression, no test):

| Check | Sum of absolute errors | Fixed − broken |
|---|---|---|
| R1-keyed | 108 | 14 |
| F | 130 | 2 |
| R3 | 130 | 10 |
| E | 272 | 2 |
| A | 285 | 1 |
| original (reference) | 280 | – (32 of 50 runs differ from gold) |

[Syn] F and R3 have the same sum of absolute errors (130) but differ in fixed − broken (2 against 10). The unit-level net error over all 747 units does not order the checks the same way as the answer level; the answer level depends on which units the runs ask and on the labels each task compares.

## Limits
- **Upper bound:**
  - The prompts are fixed by us instead of written by the root, so this is an upper bound for an intervention the root would have to adopt itself.
  - The answer level assumes exact aggregation by the root (errors-only upper bound).
- **Sample and selection:**
  - 50 runs from 36 tasks over 2 context windows: runs are not independent and the binomial p is approximate. One model.
  - Post hoc motivation: the threshold 14 and the units were fixed after the pilot, G, M1, the checker-strength and the decomposition results were known.
  - R1-keyed's GO sits exactly at the threshold (net 14).
- **Prior evidence,** in the sources found, relayed by the project lead and not read by the agent [Unv] ([docs/method-prior-work.md](../docs/method-prior-work.md), "Sub-call formats: prior evidence"):
  - Yes / no prompts can bias a model towards "no", and R2's errors cancel in a comparison only when both labels' recall and FPR are equal. This experiment did not reach R2: its sanity check failed on the opposite side ("yes" to a false statement).
  - Label definitions sometimes help and sometimes hurt at 7–8B, and small models rely on label names.
  - A one-label-per-numbered-item format loses little accuracy at 7–8B but had not been tried below 7B.
- **Deviation:** an empty `sf_scores.jsonl` was created before the run so that the registered command's path existed ("Run of the analysis").
- **GPU-h:** estimated from the kernel clock, because the quota refreshed before it was read.

## Verbatim output [Src]
`outputs/sf_analysis.txt` holds the full output. The decision lines, verbatim:
```
R1-keyed: answer level fixed 15, broken 1, net 14 of 50 runs; errors-only answer differs from gold after the arm in 18 runs
R1-keyed: exact binomial test p = 0.000519; Holm rejected (1 = yes) 1
R1-keyed: DECISION GO (net fixed runs >= the threshold and the binomial test rejected with fixed > broken)
R2: exact binomial test p = 1.000000; Holm rejected (1 = yes) 0
R2: DECISION STOP (incomplete (gate failed))
R3: answer level fixed 11, broken 1, net 10 of 50 runs; errors-only answer differs from gold after the arm in 22 runs
R3: exact binomial test p = 0.006348; Holm rejected (1 = yes) 1
R3: DECISION STOP (answer-level net fixed runs 10 < 14)
```

## Data rules
The replies, the vLLM log and the kernel log are git-ignored (`outputs/labelcheck/`); the templates (label names, definitions) and the spec (dataset text) are git-ignored. The committed analysis output holds aggregates and label indices only; its scan found 0 label names and 0 question texts.
