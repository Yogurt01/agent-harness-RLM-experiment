# Labelling helper in the REPL (Kaggle version 29; 4.01 GPU-h)

**Status: STOP (pre-registered in `7f3d022`, approved in `6833faf`; one session, option A).**
- **The test:** on the 24 comparison tasks × 4 seeds, the root with the library prompt, a 349-character paragraph and the REPL helper `label_lines` (arm H, new session) against the root with the library prompt alone (arm d1, versions 27/28), intention to treat.
- **Primary result:** H − d1 = **−3.125 points** of fully correct runs (= −3 / 96; 7 tasks up, 6 down, 11 tied), exact p = 0.725098, Holm: **not rejected → STOP**. The registered reading: no difference ≥ the MDE (about 18.3 points), not "no effect".
- **Secondary result:** on all 40 tasks, H − d1 = **−1.25 points** (= −2 / 160; 9 / 7 / 24), p = 0.866333, not rejected: NOT DETECTED.
- **Helper use:** **0 of 160 H runs called `label_lines`**. No root's code mentioned it, although the paragraph was in the prompt of every H run (post-run check).
- **Session drift:** the 10 d1 runs sampled in the H session had the same fully correct status as in versions 27/28 in 10 of 10 (descriptive).

[Src] `experiments/rlm-repro/outputs/lh_analysis.txt`; cross-checks and the post-run checks: a post-run supplement (see "Run of the analysis"); [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Labelling helper in the REPL"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Setting:** as "Keyed batches with a root": Qwen3-4B-Instruct-2507 at cdbee75, the 40 option-H tasks × seeds 1–4, trec_coarse 16K (2 windows), depth 1 with sub-calls served, a 20,000-character cut, 12 turns, a 900 s task timeout; version 26's runner plus the edits H1–H5 of `tools/lh_build.py`.
- **Arms:**
  - **H (160 runs, new session):** the d1 prompt byte for byte, then "\n\n" and a 349-character paragraph (`4aff7fc4…`; final prompt 5,708 characters, `49a23ee2…`), plus the REPL global `label_lines(items, labels)`. The helper sends R1-keyed numbered batches of 10 through `llm_query_batched`, merges duplicates and returns one label per item (None if unreadable). It is injected by a runtime patch of `LocalREPL.setup`; no library file is edited.
  - **d1 (control):** the 160 d1 runs of versions 27/28 (another session; their results were known when the rules were fixed).
  - **Drift check:** 10 d1 runs in the H session, 2 per question type, chosen by a sha256 rule; each ran just before the H run of its pair. Descriptive, not a gate; they do not enter the tests.
- **Tests:** fully correct summed over the 4 seeds per task; exact two-sided sign-flip test with the task as the unit (`tools/stepa_analysis.compare`).
  - Primary: H − d1 on the 24 comparison tasks (compare_two 21, argmax 1, argmin 2).
  - Secondary: H − d1 on all 40 tasks.
  - Holm over the two at α = 0.05, in the registered script.
  - **GO** iff the primary test is rejected under Holm with H above d1; otherwise STOP.
- **Intention to treat:** every H run, including runs that never call `label_lines` and the run stopped by the 900 s task timeout (counted with its recorded score).
- **MDE:** about 18.3 points at 24 × 4 and 12.7 at 40 × 4 (`tools/kb_mde.py`), without noise between sessions.

## Session [Src]
`experiments/rlm-repro/LOG.md`, entries of 2026-12-02 and 2026-12-03.

| Session | Kaggle version | Runner sha256 (`kernels pull`) | Runs (H / d1 sample) | Status not ok | Kernel clock | GPU-h (`kaggle quota`) |
|---|---|---|---|---|---|---|
| lh-a | 29 | `d46bb48d…` (= registered), 142,573 bytes | 160 / 10 | 1 (H, `TimeoutExceededError`) | 14,436.5 s | 4.01 (9.85 → 13.86) |

- **Run list:** all 170 registered run ids: 0 missing, 0 extra, 0 duplicates. Each sampled d1 run ran just before the H run of its pair; arm and run id suffix agree on every row; depth 1 and `qwen3-4b-instruct-2507` on every row.
- **Status:** H 159 `ok` and 1 `TimeoutExceededError` (a compare_two task, seed 3: the library's 900 s task limit, wall time 1,412.8 s); d1 sample 10 `ok`. A task timeout is part of the registered setting, not an infrastructure failure; earlier sessions counted such runs the same way.
- **Failures:** 0 crashes, 0 context overflows, 0 failed sub-calls; no traceback, `infra_error`, out-of-memory, CUDA-error or killed-process line in the worker, kernel and vLLM logs. `env.json`: session `lh-a`, cap 41,400 s, `model_errors` empty, 2 × Tesla T4.
- **Kernel clock:** 2026-12-02 17:08:15 – 21:08:51 UTC (install 64.6 s, model download 35.6, vLLM start 125.0, sanity 1.2, worker 14,204.6).
- **Cost against the estimate:** 4.01 GPU-h, against a point estimate of 4.75 and an upper bound of 9.43.
- **Download:** in the first download, one trajectory file (an H run of a count_one task) was a 332-byte HTML page "502 Server Error", byte-identical to the two known corrupt files of `outputs/pclean/` and `outputs/h131k/`. A second download of that file alone gave 525,988 bytes of valid JSON lines (3 iteration records), and it replaced the error page. Every other file of the first download was valid. `results.jsonl` was not affected.

## Run of the analysis [Src]
- **Pinned files:** before the run, the sha256 of `tools/lh_analysis.py` `052b5656…` and of every file it pins (13 files with `lh_build.py`, `lh_cost.py`, `lh_mock_openai.py`, `test_lh.py`) matched the registered values; `tools/kb_build.py` `ebe4b4d4…`; nothing under `tools/`, `kernel/` or the registered section changed after `6833faf`.
- **First run (deviation):** 2026-12-03 08:54:43–08:54:47 +07, exit 1, **no output**: `decomposition_analysis.Fail: a run has no readable trajectory`. The cause was the HTML error page of the download (above). Its stdout (empty), stderr, exit code and times are kept as `outputs/lh_analysis.attempt1.*`.
- **Second run (the one re-run allowed for a crash before any output):** after the file was downloaded again, the registered command was run unchanged, 2026-12-03 08:55:55–08:56:02 +07, exit 0, stderr empty. Output in `outputs/lh_analysis.txt` (with an identical `.stdout`, plus `.stderr`, `.exit`, `.when`). No code, threshold or rule was changed.
- **Self-checks passed:**
  - version 26 reproduced (d1 38.1 points, per seed 15 / 15 / 12 / 19; T1 0.0, 12 / 13 / 15, p = 1.0; 51 per-question runs; 10,461 single-question sub-calls at 72.1%);
  - the halves recomputed from the shard;
  - the d1 runs of versions 27/28: 61 / 160 (comparison 47 / 96) and 158 / 160 equal to version 26;
  - the d1 sample recomputed from the shard equals `LH_D1_SAMPLE`;
  - 40 complete tasks (comparison 24, count_one 12), none excluded.
- **Post-run supplement:** scratch scripts that are not committed and do not change the registered result. They cover:
  - an own reader of the raw rows (every status) with exact fractions;
  - the sign-flip p recomputed by integer counting of sign assignments;
  - Holm-adjusted p values;
  - the drift check recomputed;
  - whether the H prompts held the paragraph and whether the roots' code mentioned `label_lines` (counts only).

  Every figure that is also in the registered output agrees.

## Tests [Src]
| Test | Tasks | Fully correct H | Fully correct d1 | H − d1 (points) | Up / down / tied | Exact p | Holm-adjusted p | Holm rejected | Reading |
|---|---|---|---|---|---|---|---|---|---|
| **Primary: comparison** | 24 | 44 / 96 = 45.833… | 47 / 96 = 48.958… | **−3.125 (= −3 / 96)** | 7 / 6 / 11 | 0.725098 (1,485 / 2,048) | 1.0 | no | **NOT DETECTED** |
| Secondary: all | 40 | 59 / 160 = 36.875 | 61 / 160 = 38.125 | **−1.25 (= −2 / 160)** | 9 / 7 / 24 | 0.866333 (7,097 / 8,192) | 1.0 | no | NOT DETECTED |
| **Decision** | | | | | | | | | **STOP** (primary test not rejected under Holm) |

- **Sum check:** up + down + tied is 24 and 40.
- **Holm:** the registered script prints the Holm decision (rejected 0 for both tests); the adjusted p values come from the post-run supplement.
- **Per-task differences of fully correct seeds, H − d1:**
  - comparison: −2 on 5 tasks, −1 on 1, 0 on 11, +1 on 6, +2 on 1;
  - all: −2 on 5, −1 on 2, 0 on 24, +1 on 8, +2 on 1.

## Session drift (descriptive, not a gate) [Src]
| Sampled d1 runs in the H session | Same fully correct status as versions 27/28 | Fully correct, new / versions 27/28 |
|---|---|---|
| 10 (2 per question type) | **10 of 10** | 6 / 6 |

## Descriptive (no decision) [Src]
**Use of `label_lines` (arm H, 160 runs):**

| Measure | Value |
|---|---|
| Runs that called `label_lines` | **0 of 160** |
| Calls per run: median / mean / p10 / p90 / max | 0 / 0.0 / 0 / 0 / 0 |
| Items sent; share returned as None | 0; not defined (no item) |
| Errors of the helper: refused calls (runs); error replies (runs) | 0 (0); 0 (0) |
| Fully correct of the runs that called `label_lines` (descriptive only) | no such run |

- **Post-run check (supplement; counts only):**
  - the paragraph that names `label_lines` was in the prompts of 160 of 160 H trajectories and of none of the 10 d1 trajectories;
  - no H root's code mentioned `label_lines`, and no `NameError` on it occurred;
  - the REPL locals recorded in the trajectories list only the root's own variables, so they cannot show whether the helper was present. Its presence in H runs (and absence in d1 runs) was tested before registration by the mock dry run of the built runner (`tools/test_lh.py`).

**Sub-call cost (no test):**

| Arm | Completed sub-calls per run: median / mean / p10 / p90 / max | Sub-call tokens per run: median / mean / p10 / p90 / max |
|---|---|---|
| H | 1.0 / 88.8 / 0 / 388 / 1,566 | 313.0 / 19,113.0 / 0 / 32,380 / 743,726 |
| d1 (versions 27/28) | 1.0 / 94.8 / 0 / 388 / 2,995 | 319.5 / 14,784.5 / 0 / 35,183 / 164,976 |

**Process, per arm (160 runs each):**

| Measure | H | d1 (versions 27/28) |
|---|---|---|
| Status not ok | 1 (timeout) | 0 |
| Mean turns; ran out of turns | 5.19; 12 | 5.09; 9 |
| Mean characters printed per turn | 995.5 | 1,426.2 |
| Mean / max seconds per run | 85.0 / 1,412.8 | 86.7 / 866.9 |
| Sub-calls attempted / completed / failed | 14,211 / 14,211 / 0 | 15,191 / 15,171 / 20 |
| Runs with a completed sub-call | 84 | 87 |

**Fully correct by question type (%):**

| Arm | MOST_FREQ | SECOND_MOST_FREQ | LEAST_FREQ | RELATIVE_FREQ | NUMERIC_ONE_CLASS |
|---|---|---|---|---|---|
| H | 62.5 | 100.0 | 37.5 | 48.8 | 2.1 |
| d1 | 81.2 | 75.0 | 62.5 | 47.6 | 0.0 |

**Main strategy by arm and question group** (rules of `tools/kb_root_behaviour.py`, with the group "label_lines" first; runs (fully correct / runs); descriptive only):

| Arm | Group (tasks) | label_lines | Numbered batches | Per question | Passages | Self-labelled in the REPL | No sub-call | Other |
|---|---|---|---|---|---|---|---|---|
| H | comparison (24) | 0 | 2 (1/2) | 26 (13/26) | 19 (10/19) | 38 (18/38) | 10 (2/10) | 1 (0/1) |
| H | count_one (12) | 0 | 0 | 22 (0/22) | 9 (1/9) | 6 (0/6) | 11 (0/11) | 0 |
| H | label_independent (4) | 0 | 0 | 0 | 0 | 2 (0/2) | 14 (14/14) | 0 |
| **H** | **all (40)** | **0** | **2 (1/2)** | **48 (13/48)** | **28 (11/28)** | **46 (18/46)** | **35 (16/35)** | **1 (0/1)** |
| d1 | comparison (24) | 0 | 0 | 34 (15/34) | 9 (6/9) | 44 (21/44) | 5 (3/5) | 4 (2/4) |
| d1 | count_one (12) | 0 | 1 (0/1) | 16 (0/16) | 9 (0/9) | 6 (0/6) | 12 (0/12) | 4 (0/4) |
| d1 | label_independent (4) | 0 | 0 | 1 (1/1) | 0 | 1 (0/1) | 14 (13/14) | 0 |
| **d1** | **all (40)** | **0** | **1 (0/1)** | **51 (16/51)** | **18 (6/18)** | **51 (21/51)** | **31 (16/31)** | **8 (2/8)** |

**H − d1 on the 12 count_one tasks** (sign-flip, no Holm, no decision): H 1 of 48 fully correct, d1 0 of 48; +2.083… points (= 1 / 48; printed +2.1000), 1 / 0 / 11, p = 1.0.

## Reading [Syn]
- **Primary test:** on the comparison tasks, H was fully correct in 3 fewer of 96 runs than d1. This difference is not significant (p = 0.725) and is far below the MDE of about 18.3 points.
  - By the registered rule the decision is **STOP**. The reading is "no difference ≥ the MDE", not "no effect".
- **Helper use:** no H root called `label_lines` or wrote code that names it. So the intention-to-treat difference measures the paragraph and the helper's availability without any use of the helper; it says nothing about the effect of labelling through the helper.
- **Drift:** the 10 sampled d1 runs agreed with versions 27/28 in every case. This is consistent with small drift but, as registered, too small to bound it.
- **count_one:** 1 H run of 48 was fully correct; none of d1.

## Limits
**As registered:**
- **Another session for the control:** d1 comes from versions 27/28. Session drift, which was small between versions 26 and 27/28 (158 / 160), and any change in the Kaggle environment add to H − d1. d1 also ran beside K in those sessions. The 10-run drift check is descriptive and too small to bound this.
- **The tool is part of the method:** H − d1 contains the effect of adding a tool AND the paragraph (including the priority over the packing advice), not of batching alone.
- **The root still chooses:** whether to call `label_lines`, on which items and with which labels. Helper use is descriptive only.
- **The strategy classifier is a heuristic:** the rules of `tools/kb_root_behaviour.py` (numbered-batch code, self-labelling) are not hand-checked against the code text.
- **Power:** the primary MDE is about 18.3 points, and it does not include noise between sessions. A STOP can occur even if the method helps.
- **Sample:** still Qwen3-4B, trec_coarse 16K, 2 context windows.
- **Post hoc motivation:** designed after "Keyed batches with a root" and its post hoc description.

**Added after the run:**
- **Deviation:** the registered command ran twice. The first run stopped before any output on a trajectory file corrupted in the download, and the second (the one re-run allowed) ran on the same session data with that file downloaded again. No code, threshold or rule was changed.
- **Supplement not pre-registered:** the Holm-adjusted p values and the checks of the prompts and the roots' code come from a post-run supplement. The registered script did not print them; the decision uses only the registered output.
- **Exposure note:** while the vLLM log was scanned for "killed" lines during the infrastructure check, 9 matching request lines were printed to the agent's terminal. They hold fragments of dataset questions (no labels, scores or answers). The matches were request text, not killed processes; nothing was copied into any file.
