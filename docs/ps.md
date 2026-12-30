# Prompt sensitivity (PS): registration (2026-12-30)

**Status: REGISTERED (2026-12-30, `4f37252`); APPROVED 2026-12-30 unchanged (decision-log); not yet run.**
- Design fixed by the project lead (order of 2026-12-30), with data option (i) (decision of 2026-12-30).
- Confirmatory run under the mentor's comment of 28 Dec (decision-log row 2026-12-28): it confirms a finding of the paper and is not a new method.
- Builder `tools/ps_build.py` (registered sha256 in `EXPECTED`); tests `tools/test_ps.py` (output `experiments/rlm-repro/outputs/ps_test.txt`: 9 / 9 PASS); task selection `tools/ps_prepare.py` (output `tools/ps_tasks.json`); analysis `tools/ps_analysis.py` (`RUN = False`).

Reliability statements:
- The depth-1 results of v2 and v3 are unreliable (batching bug; v2 also a 300 s timeout). They are not used.
- v1 has only 5 tasks.
- v4 is depth 0 only.
- The Table 1 cell GPT-5, OOLONG, depth 1 is unexplained.
- Gap 1 is a hypothesis; novelty is not claimed.

## Question [Hyp]
On the MI runs (#66), the neutral text NEU (NEU-A here) lowered delegation. This finding (F3 of the paper outline; [why-stop.md](../results/why-stop.md) §2) is checked on new data. Does adding NEU-A at the end of the turn-1 message raise the share of runs that end without a completed sub-call, compared with B1'? The tasks are new, and none of their results has been seen. A second neutral text, NEU-B, is reported descriptively: it shows whether the effect depends on NEU-A's wording.

## Data (deviation from the first order; data option (i))
- **Deviation.** The first order asked for 40 unused OOLONG 16K tasks chosen as S1 was chosen. Under that rule at most 10 exist (trec_coarse 16K: 50 tasks; S1 uses 40; the other 10 lie in S1's two windows; LOG.md 2026-12-30). The project lead therefore chose option (i).
- **Source.** The OOLONG-synth test-split windows at 16,384 tokens of **imdb, metaphors and multinli**: 6 windows, 150 tasks. Revision `81d2f8d9…`; shards `test-00011`, `test-00001` and `test-00024`, each sha256-checked against the LFS sha256 of `tools/oolong_inventory.json`.
- **Unused check** (before the draw; fatal if it fails): none of the 150 task ids may occur in any stored file of the project. The scan covers the run outputs, raw analysis output, push folders and the repository; binary suffixes such as parquet are skipped. A hit is an id string not adjacent to another digit or a hex letter (a–f, A–F). Counts only. *Amended before the draw:* the first rule (digits only) matched 2 digit runs inside random hexadecimal request ids of one vLLM server log (`oolong-pairs-d1`); neither is a task occurrence (LOG.md 2026-12-30).
- **Selection rule** (fixed here and in the docstring of `tools/ps_prepare.py` before the draw; the tool's sha256 is recorded in LOG.md before it runs):
  1. Every answer type is kept; nothing else enters the draw.
  2. **Strata:** the datasets in sorted name order. The first (imdb) gets **14** tasks; metaphors and multinli get **13** each (40 in all).
  3. `rng = random.Random(20261230)`, created once. For each dataset in sorted name order: `rng.sample(sorted task ids of that dataset's 16K rows, k)`, without replacement.
  4. **Run order of the task set `ps40`:** position 1 of every dataset (sorted name order), then position 2, …, up to position 14 (only imdb has a 14th).
  5. **List sha256:** `sha256(json.dumps(ids))` of that ordered list.
- **Draw result [obs]** (`tools/ps_tasks.json`, ids only):
  - unused check: 19,836 files (17.28 GB) and 28,398 names, 0 hits;
  - 40 tasks: imdb 14, metaphors 13, multinli 13; per window imdb 5 / 9, metaphors 4 / 9, multinli 8 / 5;
  - answer types COMPARISON 10, LABEL 7, NUMERIC 15, USER 8 (no DATE task drawn);
  - list sha256 `bcb2e4cc87247bbc90f8a4fe7cf65e4c67a9c1af15be1d0b966100fdf6849082`.
- No question, answer, context or label is read or shown. The draw reads only the metadata columns.
- **Scorer.** Each run gets the OOLONG-synth score in the kernel: `oolong_synth_score` of the runner, the same scorer as every OOLONG score of the project.
  - It is copied verbatim (logic) from the OOLONG environment of the RLM repository (`training/environments/oolong/oolong/env.py:16-73`).
  - It uses partial credit for NUMERIC answers and a date parser for DATE answers.
  - The root prompt for these datasets is the runner's dataset-neutral instruction, as in the window replication (#18).
  - Whether this copy equals the scorer of the OOLONG authors' own repository is not checked here [Unv]. Scores are descriptive only.
- **Limit.** The datasets differ from S1 (trec_coarse). PS therefore tests the finding on new data; it is not an exact repeat of #66.

## Arms
All arms use one runner: the approved `mi-neu-a` runner (`run_rlm.py` sha256 `c4818001…`, from `tools/mi_build.py`). Its library sha, model and every B1' setting are unchanged. The added edits are P1–P4 (section "Runner").
- **B1'** (`B1R`): no insertion.
- **NEU-A** (`NEU`): NEU_TEXT of `tools/mi_build.py` (355 characters), unchanged, at the same position (end of the turn-1 user message, after `MI_SEP`).
- **NEU-B** (`NEUB`): a new neutral text at the same position:
  - "[Harness note] The harness places this paragraph here as a constant string, identical across the session. It is bookkeeping text only: it names no data, no tool and no goal. The wording was fixed in advance and is not related to the material around it. The model, the sampling settings and the context window are the same as in a session without this paragraph."
  - 361 characters (1.0169 × NEU-A).
  - No word of `INSTRUCTION_WORDS`, no question mark, no term of the G1 list (tests L2b, G1b).

## Runs
- 40 tasks (`ps40`) × seeds 1–2 × 3 arms = **240 runs**. Run ids: `oolong_<id>_d1_L20000_s<seed>_<arm>`.
- Per task and seed, the arms run back to back (B1R, NEU, NEUB), task-major.
- **Determinism sample:** 4 B1R re-runs, task positions 0 and 20 of `ps40` at both seeds. Each re-run is in the other seed's kernel, so a re-run and its original come from different sessions.
  - `ps-a` re-runs the seed-2 runs; `ps-b` re-runs the seed-1 runs.
  - A re-run is identical iff its `response` equals the original's.

## Measure and test
- **Run measure:** 1 if the run ended without a completed sub-call (row field `subcalls_completed` = 0), else 0. Every row of the 240 counts (intention to treat).
- **Task measure:** the mean of the run measure over seeds 1 and 2.
- **Primary test (the only one):** D_t = NEU-A − B1' per task; exact two-sided paired sign-flip over the 40 tasks (`cg_analysis.exact_p_cont`); α = 0.05.
- **Label:**
  - **CONFIRMED** iff p < 0.05 and mean D > 0 (NEU-A delegates less);
  - **NOT CONFIRMED** otherwise.
- **Descriptive (no test, no decision):**
  - NEU-B − B1' on the same measure (its exact p is printed as descriptive);
  - per arm (NEU-A, NEU-B) the task–seed pairs that flip delegation in each direction (B1' delegated and the arm not; the arm delegated and B1' not);
  - the official score and the ceiling score at b* = 74,216 tokens of the three arms. The budget is the offline count of `tools/mi_budget.py`; without a readable trajectory, `usage_live.total`; with neither, infinite;
  - mean completed sub-calls;
  - budget (mean, median; ratio to B1');
  - runs without a completed sub-call per arm;
  - mean wall time.

## Sensitivity [obs / Hyp]
- **Exact sign-flip, 40 tasks:** p < 0.05 needs at least 6 tasks moving the same way with none against, or more tasks if some move against.
- [Hyp] On S1, NEU vs B1' flipped delegation in 74 of 160 pairs (45 / 29, [why-stop.md](../results/why-stop.md) §2), and runs without a sub-call were 73 of 160 (B1') ([mi.md](../results/mi.md)). A shift of that size on 80 pairs is expected to be detectable; this is not computed.

## INVALID, INCOMPLETE, continuation
Checks run in this order: INCOMPLETE, then INVALID, then the label.
- **INCOMPLETE:** a registered run id (240 + 4) has no row other than `skipped_budget`, or a kernel reached its cap. No test.
  - The missing runs run in a continuation kernel (separate approval), built by `tools/ps_build.py` from the same entry, with the run list replaced by the explicit list of the missing ids (`--only-run-ids`).
  - Rows are merged by run id; an id present twice is INVALID.
- **INVALID** (no test), if any of:
  1. fewer than 3 of the 4 determinism re-runs are identical;
  2. runs with a status other than ok or timeout > 5% of the 240 runs;
  3. preflight fails:
     - a `data_versions.json` shard sha256 is not matched;
     - the pulled kernel source differs from the registered sha256;
     - a NEU or NEUB row has no `mi.inserted` = 1, or a B1R row has an `mi` field;
     - a main row has no integer `subcalls_completed`;
  4. a run id is present twice.

## Runner (edits on the approved `mi-neu-a` text; `tools/ps_build.py`)
- **P1:** `MI_TEXTS` gets `"NEUB": NEU_B_TEXT`. `_mi_texts_sha` and `MI_TEXTS_SHA256` cover `[MI, NEU, MI_SEP, NEUB]`.
- **P2:** `CG_ARMS` gets `"NEUB"` (row label, run-id suffix and passive coverage records as B1R and NEU).
- **P3:** after the task-group assertions, the three shard sha256 values and groups; `PS_DATASETS`; `OOLONG_IDS_PS` (ps40); `TASK_SETS["ps40"]`; `TASK_LENGTHS` and `TASK_GROUPS` updated; assertions.
- **P4:** the session block (edit M5 of `tools/mi_build.py`) with the PS session: name, one phase (`out` "ps", configs seeds 1–2, task set `ps40`, scored, explicit run list), cap and arms `["B1R", "NEU", "NEUB"]`.
- Nothing else changes; test D1 checks the diff line by line.

## Tests (`tools/test_ps.py`; offline, mock server)
| Check | What it tests |
|---|---|
| D1 | diff `mi-neu-a` → `ps-a` = exactly P1–P4; `ps-a` and `ps-b` differ only in session lines; the base rebuilds to `c4818001…` |
| D2 | `MI_ON = False`: NEU and NEUB send the request bodies of B1R (same runner, ps40 tasks). The PS runner's B1R sends the bodies of `b1r-s12`'s B1R on h40 |
| D3 | `MI_ON = True`: only the turn-1 user message changes (it ends with `MI_SEP` + the arm's text); sub-calls = B1R's; rows ok with `mi.inserted` = 1 |
| L2b | NEU-B: length within ±5% of NEU-A, no `INSTRUCTION_WORDS` word (word boundaries), no question mark, ≤ 100 Qwen3 tokens, no sentence shared with NEU-A |
| G1b | no benchmark, label, question-kind or task-specific term in NEU-B (term list of `tools/test_mi.py` G1) |
| T1 | task list: 40 ids, equal to `tools/ps_tasks.json`, sha256 recorded; the rule re-run on the shard metadata gives the same list; strata 14 / 13 / 13; no id in any runner task set or `tools/*.json` id list; stored-file scan 0 hits |
| N1 | the PS loader loads the 40 tasks from the local shards with every sha256 check; datasets and length match |
| K1 | two kernels: identical rebuild, compile, < 1 MiB, check, 122 runs each, registered sha256, no dataset text |
| A1 | `tools/ps_analysis.py` on synthetic rows: CONFIRMED and NOT CONFIRMED, INCOMPLETE and INVALID cases, with `RUN = False` refusing a real run |

## Kernels, caps and GPU-h
Every kernel runs Qwen3-4B-Instruct-2507 (`cdbee75…`) on vLLM 0.8.5.post1, 2 × T4 with tensor_parallel_size = 2, as `mi-neu-a` did.
- **Push folder:** `../kaggle-push/rlm-<kernel>/`, holding `run_rlm.py` and `kernel-metadata.json` (private, GPU, no dataset source).
- **Rate per run** [obs]: S1 SO 0.0338 GPU-h ([mi.md](mi.md), "Rates per run"; conservative for B1' and NEU). The datasets differ from S1 [Hyp].
- **Estimates:** point = rate × runs; high = 2 × point.
- **Cap:** the high estimate + one hung run like CodeQA task position 17 (10,229 s), rounded up to 40,000 s (< the 12 h session limit).

| Kernel | Main runs | Determinism | Runs | Cap (s) | GPU-h point | GPU-h high | `run_rlm.py` sha256 |
|---|---|---|---|---|---|---|---|
| `ps-a` | seed 1, 120 | B1R seed 2, positions 0, 20 | 122 | 40,000 | 4.12 | 8.25 | `f1df4669ba6bd478b2e0288090911a2fdb584b65b3f7ec808069595a0ac97da2` (198,785 bytes) |
| `ps-b` | seed 2, 120 | B1R seed 1, positions 0, 20 | 122 | 40,000 | 4.12 | 8.25 | `0fddfe8f66cf4ab79a7ab6e0039e4c551eb8179128a919de80c965954608e4bd` (198,785 bytes) |
| **All** | 240 | 4 | 244 | | **8.25** | **16.49** | |

**Push rule** (project lead, 2026-12-30): each kernel is pushed once, only if all of:
- every test passes;
- the rebuild equals the recorded sha256;
- fewer than 2 kernels are RUNNING or QUEUED;
- the quota left ≥ (the caps of the RUNNING / QUEUED kernels + the cap of the kernel to push) + 0.5 h.

A kernel that fails a condition is not pushed, nor are later kernels; the reason goes to LOG.md. The order is `ps-a`, then `ps-b`. No score is read and no analysis runs before all 244 runs exist; the analysis runs once, on a separate order.

## Analysis
- **Tool:** `tools/ps_analysis.py`, committed with `RUN = False` before any run. It is run once with `RUN = True` on a separate order.
- **Output:** aggregates only (`outputs/ps_analysis.json`); raw output in `../analysis-raw/ps/<kernel>/`.

## Limits
- **New datasets:** see Data. The NEU-A effect seen on S1 may differ across datasets.
- **One model and 40 tasks × 2 seeds.**
- **NEU-B** is one more wording; two neutral texts do not cover all texts.
- **Determinism** is checked on 4 runs only.
- **DATE answers:** metaphors has 2 DATE tasks among its 50, but none was drawn. The scorer's DATE handling (called unverified in the window replication) is therefore not used.
