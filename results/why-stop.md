# Why the general-harness changes stopped, and how much room is left (2026-12-28)

**Status: EXPLORATORY, post hoc.** Written after every result was known. It uses stored data only: rows and trajectories in `../analysis-raw/`, committed outputs, and committed result files. No new run, no test, no decision. No label of any experiment is changed. Every number names its source file. Every limit has its own **Limit** line. This file is the frame for the Discussion and Future work of the findings paper (decision-log 2026-12-24, mentor; 2026-12-28, MI STOP).

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (`docs/reading-list.md`).

**Tool:** `experiments/rlm-repro/tools/why_stop.py` (sha256 `fd8db631…`). Output `experiments/rlm-repro/outputs/why_stop.json` (sha256 `896e9db3…`; aggregates only; raw copies in `../analysis-raw/why-stop/`). It loads the rows through the loaders of `tools/mi_analysis.py`, whose pins cover `cg_analysis.py`, `mi_budget.py`, `so_analysis.py`, `cqd1_score.py`, `coverage_v2.py` and `cf_failure.py`. The script was revised once, before this file was written: the within-task coverage comparison was added. All other keys of the two outputs are identical. Below, "W" means `outputs/why_stop.json`.

**Cross-checks [obs]:**

| Value from W | Source | Equal? |
|---|---|---|
| Per-task SD of CF − B2: 0.1432 | `docs/cf2-draft.md`, "MDE" | yes |
| Per-task SD of B2 − B1': 0.3434 | `docs/cf2-draft.md`, "MDE" | yes |
| B2 − B1' −14.9652 | `results/b1r-rerun.md` | yes |
| SO − B1' −0.1612 | `results/structured-output.md` | yes |
| MI − B1' ceiling −2.0069 | `results/mi.md` | yes |
| ME − B1 +2.914 | `results/map-extract-pilot.md` | yes |
| B1' official 40.329, fully correct 38.125 | stored-comparator values | yes |
| B1' mean coverage v2.1 at the end 0.2941 | `results/mi.md` | yes |

## 1. Sensitivity of the designs [obs / Syn]
Method: the normal approximation of `docs/cf2-draft.md` ("MDE") and `docs/mi.md` ("MDE"), 80% power, two-sided α 0.05 (z sum 2.8016).
- **MDE** = 2.8016 × SD / √n, where SD is the per-task SD of the difference (mean over the run's seeds) and n is the number of tasks.
- **Tasks needed** to detect the observed effect d = (2.8016 × SD / |d|)², rounded up.
- No p value is recomputed.

| Experiment (ledger #) | Contrast (S1, official score unless stated) | Observed (points) | Registered MDE | MDE recomputed from the observed SD (40 tasks) | Per-task SD | Tasks needed (80% power) |
|---|---|---|---|---|---|---|
| CF, coverage gate (#56) | T1 CF − B2 | +3.0825 | none in `docs/coverage-gate.md`; 6.3 computed post hoc in `docs/cf2-draft.md` | 6.34 | 0.1432 | **170** |
| map-extract v1 (#57; pilot, seed 1, rule ≥ +5, no test) | ME − B1 | +2.914 | none (pilot rule) | 18.81 (1 seed) | 0.4247 | **1,668** (1 seed) |
| SO (#63) | SO − B1' | −0.1612 | 6.3–15.2 (`docs/structured-output.md`) | 16.44 | 0.3710 | **415,754** |
| MI (#66) | MI − B1', ceiling score (primary) | −2.0069 | 16.1 (`docs/mi.md`) | 15.31 | 0.3457 | **2,329** |
| MI (#66), uncapped (descriptive) | MI − B1' | −3.8820 | – | 15.75 | 0.3555 | 659 |
| Reference: B2 − B1' (#61, CONFIRMED) | B2 − B1' | −14.9652 | – | 15.21 | 0.3434 | 42 |

- **Reading [Syn]:**
  - Every general-harness contrast lies within ±3.9 points. That is below half of its MDE (6.3–18.8).
  - Detecting the observed effects would need 170 to more than 400,000 tasks; the S1 pool has 40.
  - Only the prompt replacement B2 (−15 points) was large enough for 40 tasks. Its per-task SD (0.343) is close to those of SO and MI (0.346–0.371): a prompt change costs about 15 points of MDE.
  - For SO and MI the observed sign is negative, so more tasks would not have turned the result into a GO.
- **Limit:** the normal approximation ignores the discreteness of the exact sign-flip test; the registered decisions used the exact test.
- **Limit:** "tasks needed" assumes the observed effect and SD are the true ones; with 40 tasks both are noisy.
- **Limit:** for map-extract v1, the SD comes from one seed against B1's seed 1 and is not comparable with the 4-seed SDs.

## 2. Noise from a prompt change (S1; pairs of the same task and seed; official score) [obs]
Source: W, `prompt_noise`. Reference: the 160 stored B1' runs.
- **Seed-pair difference:** across the 6 seed pairs of each task (240 pairs).
- **Within-task seed variance:** the mean over tasks of the variance over 4 seeds.
- **Task excess variance:** the variance of the per-task mean difference minus the part expected from seed noise alone ((within-arm + within-B1' variance) / 4). It estimates the task-to-task spread that the inserted text itself adds.

| | Pairs | Pairs whose score differs | Variance of the run difference | Within-task seed variance (arm) | Variance of the per-task difference | Expected from seeds | **Excess** | Delegation flipped (only B1' / only arm) |
|---|---|---|---|---|---|---|---|---|
| B1' seed pairs (reference) | 240 | 135 (56.2%) | 0.2913 | 0.1457 | – | – | – | – |
| SO − B1' | 160 | 103 (64.4%) | 0.3751 | 0.1255 | 0.1377 | 0.0678 | **0.0699** | 73 (43 / 30) |
| MI − B1' | 160 | 99 (61.9%) | 0.3721 | 0.1500 | 0.1264 | 0.0739 | **0.0525** | 77 (63 / 14) |
| NEU − B1' | 160 | 92 (57.5%) | 0.2992 | 0.1428 | 0.0695 | 0.0721 | **−0.0026** | 74 (45 / 29) |
| B2 − B1' (prompt replaced) | 160 | 92 (57.5%) | 0.2929 | 0.1467 | 0.1179 | 0.0731 | **0.0448** | 83 (66 / 17) |

- Delegation: a run delegates if it has at least 1 completed sub-call (offline count, `tools/mi_budget.py`).
- Same-prompt reference: re-running B1 as B1' left delegation unchanged in 0 of 160 S1 pairs ([so-delegation.md](so-delegation.md)).
- **Reading [Syn]:**
  - Any inserted text, even NEU's neutral text, flips delegation in 73–83 of 160 pairs, against 0 of 160 under the same prompt. The serving is deterministic, so a text change acts like a new draw of the run.
  - At the run level, NEU and B2 move scores about as much as a change of seed (0.29–0.30 against 0.29). SO and MI move them more (0.37).
  - At the task level, NEU adds no spread beyond seed noise (excess ≈ 0). SO, MI and B2 add 0.045–0.070. In standard-deviation terms that is 0.21–0.26 per task, so the text interacts with the task.
  - The flips go mostly one way: in every arm, more pairs lost delegation than gained it (MI 63 against 14).
- **Limit:** the seed reference treats B1''s 4 seeds as independent draws. Within-task variance from 4 runs is itself noisy.
- **Limit:** a negative excess (NEU) is within noise; it is not a variance below zero.
- **Limit:** SO's delegation counts here are offline counts on S1 only. `results/so-delegation.md` pools the three benchmarks (78 / 54), so its numbers differ.

## 3. Room on S1 with B1' (upper bounds) [obs / Syn]
| Bound | Method | Estimate | Source |
|---|---|---|---|
| B1' as run | – | official 40.329, fully correct 38.125 | W `room_s1` |
| **(a) oracle by seed: delegation** | each of the 73 runs without a completed sub-call takes the score of the best delegating B1' run of the same task (53 runs replaced; 5 tasks have no delegating run and keep their runs) | official **44.353** (+4.02), fully correct 40.625 (+2.50) | W `room_s1` |
| (a') oracle by seed: any run | each task takes its best seed | official 70.463, fully correct 65.0 | W `room_s1` |
| **(b) correct sub-call labels** | (i) oracle repair of stored runs (B1, older runner, 144 diagnosed runs): the label repair (P) rescues 4 of 100 wrong runs; 96 need a rerun | ≥ +2.78 points (lower bound; P not evaluable in 96 runs) | `results/stage-diagnosis-d1.md` §8 |
| | (ii) run with gold single-question sub-call replies (Step A runner, library prompt, #16) | fully correct 38.1 → **50.6 (+12.5)**; in the 51 runs that used such sub-calls 31.4% → 70.6% | `results/oracle.md` |
| | (iii) reply accuracy lowered to q = 0.73 (about the sub-model's; #17) | fully correct 41.9 | `results/noisy-oracle.md` (ledger #17) |
| **(c) coverage v2.1 ≥ 0.90 at the end** | B1' runs that read ≥ 90% of the context against the rest | ≥ 0.90: 41 runs, official 23.905, fully correct 21.951, mean budget 64,615 tokens; < 0.90: 119 runs, 45.988 / 43.697, 20,005 tokens. Within the 21 tasks that have both kinds: high − low −5.511 official (−6.349 fully correct); tasks 9 better / 10 worse / 2 equal | W `room_s1` |

- **Reading [Syn]:**
  - Making every non-delegating B1' run delegate, at the best seed's quality, adds about 4 points. Delegation alone is not where most of the room is.
  - Reading the whole context does not raise the score, even within a task.
  - Correct sub-call answers are worth about 12.5 fully correct points; a sub-model at its own accuracy keeps only about 3.8 of them (41.9 against 38.1).
  - The best-seed bound (70.5) shows the large run-to-run variance (Section 2), not a reachable method.
- **Limit:** (a) and (a') choose with the gold score, so they are not reachable by any method; they bound selection.
- **Limit:** (b)(ii) and (b)(iii) were run on the Step A runner with the library prompt. Its fully correct score (38.1) equals B1''s (38.125), but it is not the B1' runner.
- **Limit:** (b)(i) is a lower bound only: the label repair can be evaluated in 4 of 100 wrong runs.
- **Limit:** coverage v2.1 is not independently validated on real runs (`docs/mi.md`, Limits). The ≥ 0.90 runs are selected by the root's own behaviour (all 41 delegated; budget 3.2 × the rest), so (c) is an association, not an effect of reading.

## 4. What the GO results share, against the general-harness STOPs [Syn; from `docs/experiment-ledger.md` and the result files]
| Row | Result | Where the change acts | Who does the work | Task-specific? |
|---|---|---|---|---|
| #22 enforced 900 s limit | GO (pilot) | runner control | harness | no (feasibility only) |
| #28 margin-targeted gold checks | GO | offline gold checks of label units | harness (with gold) | yes (OOLONG label units); "the GO comes from the number of whole runs that fit in the budget, not from the targeting" |
| #33 R1-keyed sub-call format | GO | sub-call format, no root | harness sends the units | yes (OOLONG lines and labels) |
| #43 HA 16K | GO | the LLM only plans; code counts | harness executes | yes (tasks with a counting rule) |
| #51 HA on agnews, yahoo, spam | GO | as #43 | harness executes | yes (label-aggregation tasks) |
| #52 DEF at 131K | GO | label definitions in the 4B's sub-call prompt within HA | harness supplies the definitions | yes (label definitions) |
| #16 / #17 oracle and noisy oracle | DETECTED | gold sub-call replies | harness replaces the sub-model | yes (gold labels) |
| #56 CF coverage gate | STOP | a gate prompt to the root | the root must respond | no |
| #57 map-extract v1 | STOP (pilot) | harness scan before the root | harness, then the root | no; 65 of 80 S1 extraction replies cut at 1,024 tokens |
| #63 SO | STOP | fixed JSON reply for every root sub-call | the root still decides when to delegate | no |
| #66 MI | STOP | a planning text for the root | the root must follow it (it did in form: 160 of 160 S1 runs) | no |
| #61 B2 prompt | CONFIRMED (B2 worse) | the root's prompt | the root | no |

- **Reading [Syn]:**
  - Every GO puts the work in the harness: it executes, labels, checks or formats, and the root plans at most. Every GO also uses task structure (a counting rule, label units, label definitions).
  - Every general-harness STOP leaves the decisive step to the root: whether to delegate, what to read, how to aggregate. Each adds only a generic text or a generic constraint.
  - When the root followed the text in form (MI), it delegated less, not more (Section 2).
  - map-extract v1 is the only general change in which the harness did the reading. Its pilot was cut by a configuration limit (1,024 tokens), so it is not evidence either way.
- **Limit:** the ledger groups and the "where" column are the agent's classification [Syn]; the GO rows differ in benchmark, context length (16K, 131K) and runner.
- **Limit:** GO rows #28 and #33 have no root, and HA (#43) is restricted to tasks with a counting rule; they are not comparable on the same task set as the STOPs.

## 5. Future work, offline estimates only (no design, no registration)
### (A) Harness scans the context by parts; the sub-model returns a record in the SO schema
Inputs [obs]:

| Input | S1 | CodeQA | S-NIAH | Source |
|---|---|---|---|---|
| Context length (`context_len_tokens`, mean) | 16,384 | 99,820 (median 93,503; max 254,127) | 16,174 | W `scan_inputs` |
| Harness scan, prompt tokens per run (measured by map-extract v1; parts ≤ 12,000 tokens) | 14,390 (2 parts) | 102,640 (8.84 parts) | not measured; 14,205 scaled from S1 [Hyp] | `results/map-extract-pilot.md`, "Extraction step" (575,582 / 40; 1,950,150 / 19) |
| SO reply per sub-call, mean tokens | 62.5 | 91.4 | 39.4 | `results/structured-output.md` (sub-call tokens out / sub-calls) |
| Reply cap per part | 1,024 (sub-call `max_tokens`) | 1,024 | 1,024 | `docs/mi.md` (B1' settings) |
| Root after the scan, tokens per run: low = B1' runs without a sub-call (mean), high = map-extract v1's root (measured after a scan) | 14,213 / 23,013 | 16,003 / 23,382 | 8,028 / 23,013 (S1's) | W; `results/map-extract-pilot.md`, "Cost per arm" |
| B1' / B1R mean budget | 31,436.2 | 28,405.8 | 18,810.3 | W |

Estimate per run [Syn]: low = scan prompts + parts × SO mean reply + low root; high = scan prompts + parts × 1,024 + high root.

| | S1 | CodeQA | S-NIAH |
|---|---|---|---|
| Tokens per run, low – high | 28,727 – 39,451 | 119,451 – 135,076 | 22,312 – 39,266 |
| Ratio to the B1' / B1R mean | 0.91 – 1.25 | 4.21 – 4.76 | 1.19 – 2.09 |
| Ratio to b* = 74,216 | 0.39 – 0.53 | 1.61 – 1.82 | 0.30 – 0.53 |
| Scan prompts alone / B1' mean | 0.46 | 3.61 | 0.76 |
| Same compute (mean ratio ≤ 1.10, as `docs/mi.md` c5)? | only at the low end | **no** | **no** |

- **Room:** label accuracy is where the S1 room is (Section 3(b): +12.5 with gold replies). A scan gives every line a sub-call, which delegation alone never did (+4.0 at most).
- **Cost:** S1 fits under b*. CodeQA's scan alone is 3.6 × B1R's mean and above b*, so it fails a same-compute condition. S-NIAH costs 1.2–2.1 × B1R.
- **Risks:**
  - A per-part record for S1 may exceed the reply cap: map-extract v1's free-text replies hit 1,024 tokens in 65 of 80 parts.
  - The sub-model's own label accuracy (about q = 0.73) keeps only part of the oracle gain (#17).
  - The design moves the work into the harness, as the GOs did; how far it stays task-agnostic across benchmarks is open [OQ].
- **Limit:** the reply length per part is not measured for a per-part SO record; the range uses the per-sub-call mean and the cap.
- **Limit:** the root cost after a scan is measured only for map-extract v1 (S1, CodeQA, free-text records, 1 seed); S-NIAH's scan and root are scaled [Hyp].
- **Limit:** `context_len_tokens` of S1 (16,384) is the window's nominal size; the served prompt of the scan was 14,390 tokens per run.

### (B) LoRA on the root: B1' trajectories that delegated and answered correctly
| Benchmark | Delegating and correct / all runs | … / delegating runs | Tasks with at least one | Correct runs (all) | Source |
|---|---|---|---|---|---|
| S1 (fully correct) | **29 / 160** | 29 / 87 | 15 of 40 | 61 | W `lora_data` |
| CodeQA | **25 / 76** | 25 / 60 | 10 of 19 | 27 | W `lora_data` |
| S-NIAH | **8 / 50** | 8 / 29 | 8 of 50 | 18 | W `lora_data` |

- **Room:** none is estimated (order).
- **Cost:** 62 trajectories in all, from 33 tasks. Training cost is not estimated.
- **Risks:**
  - The data is small and concentrated in few tasks.
  - The same tasks would serve for training and evaluation unless new tasks are drawn.
  - Under the deterministic serving, a LoRA changes every run, as a text change does, so the noise of Section 2 applies.
- **Limit:** "correct" is fully correct on S1 (official score 1), the official reading on CodeQA, and RULER string match on S-NIAH. Partially correct S1 runs are not counted.
- **Limit:** delegating = at least 1 completed sub-call (offline count); no quality filter on the sub-calls.

## 6. Conclusion: causes of the STOPs ranked by evidence (frame for the Discussion) [Syn]
1. **Effects far below the design's sensitivity.**
   - Every general-harness contrast was within ±3.9 points against MDEs of 6.3–18.8. Detecting the observed effects would need 170 to over 400,000 tasks.
   - SO and MI were negative, so no sample size turns them into a GO.
   - Strongest evidence (Section 1, all experiments).
2. **A text change acts on the root like a new draw, and mostly against delegation.**
   - Any insertion flips delegation in 73–83 of 160 pairs (0 under the same prompt), more often away from a sub-call.
   - SO, MI and B2 add task-level spread beyond seed noise; NEU does not.
   - Strong evidence (Section 2, four arms, plus `results/so-delegation.md`).
3. **Delegation and reading are not where the room is; sub-call answer quality is.**
   - Best-seed delegation adds about 4 points, and reading ≥ 90% does not help within a task.
   - Gold sub-call replies add 12.5 fully correct points; the sub-model's accuracy keeps about 3.8 of them.
   - Moderate evidence (Section 3; bounds, different runner for (b), coverage measure not validated on real runs).
4. **What worked put the work in the harness and used task structure.**
   - HA, DEF, R1-keyed and the gold checks all do; the general changes asked the root to do the step.
   - Moderate evidence (Section 4; classification [Syn], rows not on one task set).
5. **One configuration limit.**
   - map-extract v1's replies were cut at 1,024 tokens in 81% of S1 parts.
   - Specific to #57 (ledger §4, "Implementation or configuration error").

**Future work frame:**

| Direction | Room | Cost | Main risks |
|---|---|---|---|
| (A) harness scan with SO records | the label-accuracy room of S1 (gold replies +12.5 fully correct; sub-model accuracy keeps about 3.8) | S1 0.91–1.25 × B1' (≤ b*); CodeQA 4.2–4.8 × and above b*; S-NIAH 1.2–2.1 × | reply cap per part; sub-model accuracy; task-agnostic only in part |
| (B) LoRA root | not estimated | 62 trajectories (29 / 25 / 8), 33 tasks; training cost not estimated | small, concentrated data; overlap of training and evaluation tasks; a weight change perturbs runs like a text change |

No new experiment is proposed here.
