# Context-window inventory of OOLONG-synth and options for more windows (2026-11-03)

**Status: inventory and PROPOSAL only; nothing is pre-registered and nothing was run on a GPU (0 GPU-h).** The mentor chose "add more context windows" as the next robustness step (review of Report 03; [docs/decision-log.md](../docs/decision-log.md)). This file lists what `oolongbench/oolong-synth` offers and which sources could add at least 4 new context windows at or near 16K tokens. The choice of option is the project lead's and the mentor's. **Update 2026-11-03:** the project lead chose option C with 8 windows; the selection, design and analysis are pre-registered as PROPOSED (not approved, not run) in [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Window replication". The inventory below is unchanged.

**Main findings [Src].**
- No new trec_coarse window exists at 16K. trec_coarse is only in the validation split, with 2 windows at each of the 13 lengths, and both 16K windows are already used.
- Every dataset × length cell holds 50 tasks, almost always in 2 windows of 25 tasks.
- At least 4 new windows near 16K therefore require either another length of trec_coarse (8,192 and 32,768: 4 windows) or other datasets at 16K (9 datasets, 18 windows).
- trec_coarse windows share many instances, even the two used 16K windows (57 of 388 distinct instances).

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. **Counts and ids only:** no context text, questions, answers, labels or label names appear here or in the tool outputs. Dataset names, answer-type names, split names, task ids and window ids are metadata. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Method [Src]
- **Revision.** The pinned revision `81d2f8d9349f6ff329d695f9be494051e9f05cb9` is the head of `main` (13 commits, last modified 2026-10-19 14:50 UTC; HF API, 2026-11-03). **No newer revision exists.** The only branch is `main`; there are no tags (plus the automatic `parquet` conversion ref).
- **Inventory** (`tools/oolong_inventory.py`, output `tools/oolong_inventory.json`; counts and ids only). It lists the files at the pinned commit through the HF API and reads only the metadata columns `id`, `context_len`, `dataset`, `answer_type` and `context_window_id` of all 50 parquet shards, as range reads at the pinned commit. Text columns are never read. The tool marks the windows used by the runner's task sets (`kernel/run_rlm.py` `TASK_SETS`).
- **Format and overlap checks** (`tools/window_format_check.py`, `tools/window_overlap.py`; counts only). They use local copies of 13 shards, each checked against its LFS sha256 (13 / 13 match):
  - `validation-00003` (773,810 bytes) and `validation-00007` (72,444,811), both already local;
  - `validation-00006` (379,914,185), downloaded at the pinned commit;
  - the 16K shards of the other datasets, downloaded at the pinned commit: `validation-00001` and test `00001`, `00003`, `00008`, `00011`, `00016`, `00020`, `00024`, `00028`, `00029` (7,703,018 bytes in all).

  Instance texts are hashed in memory to count shared instances; the hashes are not saved. The local copies sit in the session's scratch folder, outside the repository.

## Inventory [Src]
- **Size:** 6,500 rows in 50 shards (validation 9 shards, 1,988,502,922 bytes; test 41 shards, 10,001,925,842 bytes).
- **Splits and datasets:**
  - **validation:** trec_coarse (6 labels) and spam (2 labels);
  - **test:** agnews (4), app_reviews (2), formality (2), imdb (2), metaphors (2), multinli (3), negation (2) and yahoo (10).
  - trec_coarse is **not** in the test split.
  - Label counts are from the `num_labels` column and the labelled context; they are given for the 16K windows below.
- **Lengths:** every dataset has the same 13 context lengths: 1,024, 2,048, 4,096, 8,192, 16,384, 32,768, 65,536, 131,072, 262,144, 524,288, 1,048,576, 2,097,152 and 4,194,304 tokens.
- **Tasks and windows:** each dataset × length has **50 tasks** in **2 windows of 25 tasks**, except at the shortest lengths: imdb has 9 windows at 1,024 and 3 at 2,048 and 4,096; metaphors has 3 at 1,024; yahoo has 1 at 1,024.
- **Window ids:** they repeat across lengths (61 of 208 distinct ids occur in more than one dataset-length cell; for example, trec_coarse ids 12 and 13 occur at 16,384 and 524,288). A window is therefore identified by (split, dataset, length, id).
- **Full table:** the per-split, per-dataset, per-length table is in the appendix.

**trec_coarse (validation) and the windows used so far:**

| Length | Windows (ids) | Tasks | Answer types | Used by this project |
|---|---|---|---|---|
| 8,192 | 2 (9, 10) | 50 | COMPARISON 27, LABEL 6, NUMERIC 13, USER 4 | no |
| **16,384** | 2 (12, 13) | 50 | COMPARISON 27, LABEL 6, NUMERIC 14, USER 3 | **both windows**: 40 tasks (v1–v5, pilot, Step A, P', oracle, noisy oracle); the other 10 are held out for Phase 2 in the same windows |
| 32,768 | 2 (0, 1) | 50 | COMPARISON 30, LABEL 7, NUMERIC 12, USER 1 | no |
| **65,536** | 2 (3, 4) | 50 | COMPARISON 32, LABEL 4, NUMERIC 12, USER 2 | **both windows**: 10 tasks (long-input pilot) |
| **131,072** | 2 (6, 8) | 50 | COMPARISON 29, LABEL 7, NUMERIC 12, USER 2 | **both windows**: all 50 tasks (long-input pilot 10, H-131K and Step A-131K 40, depth-1 pilot 10 of them) |
| other 8 lengths | 2 each | 50 each | see appendix | no |

Used windows in total: 6, all trec_coarse in validation (2 at 16K, 2 at 65K, 2 at 131K). [Src] `tools/oolong_inventory.json` (`used_by_task_sets`); task counts from the local shards.

**16K windows of the other datasets (candidates; all unused):**

| Split / dataset | Window ids | Tasks per window | Answer types (window 1; window 2) | Context characters | Instances per window | Labels | Oracle questions with gold | Shared instances between its 2 windows | Shard(s), bytes |
|---|---|---|---|---|---|---|---|---|---|
| validation / spam | 10012, 10013 | 25, 25 | C 5, L 7, N 8, U 5; C 5, L 8, N 6, U 6 | 40,164; 43,811 | 266 | 2 | 262; 261 | 38 | `validation-00001`, 580,654 |
| test / agnews | 30012, 30013 | 25, 25 | C 6, D 1, L 4, N 5, U 9; C 8, L 3, N 7, U 7 | 49,443; 48,676 | 168 | 4 | 168; 168 | 1 | `test-00028` + `test-00029`, 430,061 + 2,524,294 |
| test / app_reviews | 90012, 90013 | 25, 25 | C 6, D 1, L 8, N 7, U 3; C 6, D 1, L 7, N 8, U 3 | 40,722; 45,719 | 309 | 2 | 244; 252 | 1 | `test-00016`, 679,269 |
| test / formality | 60012, 60013 | 25, 25 | C 5, D 1, L 7, N 7, U 5; C 6, L 8, N 7, U 4 | 40,499; 34,941 | 297 | 2 | 281; 259 | 15 | `test-00008`, 651,963 |
| test / imdb | 20012, 20013 | 25, 25 | C 5, L 8, N 7, U 5; C 5, L 7, N 8, U 5 | 58,839; 66,628 | 40 | 2 | 40; 39 | 0 | `test-00011`, 1,021,558 |
| test / metaphors | 80012, 80013 | 25, 25 | C 5, D 1, L 8, N 7, U 4; C 5, D 1, L 7, N 8, U 4 | 43,464; 44,184 | 296 | 2 | 296; 296 | **180** | `test-00001`, 268,929 |
| test / multinli | 70012, 70013 | 25, 25 | C 8, L 6, N 5, U 6; C 8, L 6, N 5, U 6 | 52,248; 50,575 | 216 | 3 | 216; 216 | 0 | `test-00024`, 609,791 |
| test / negation | 40012, 40013 | 25, 25 | C 4, L 7, M 1, N 10, U 3; C 3, D 1, L 6, M 1, N 10, U 4 | 46,966; 46,821 | 337 | 2 | 337; 337 | 1 | `test-00003`, 472,753 |
| test / yahoo | 50012, 50013 | 25, 25 | C 19, L 1, N 5; C 23, L 2 | 36,278; 37,363 | 204 | 10 | 201; 200 | 2 | `test-00020`, 463,746 |
| *reference:* validation / trec_coarse | 12, 13 (used) | 25, 25 | C 13, L 3, N 8, U 1; C 14, L 3, N 6, U 2 | 38,743; 38,528 | 388 | 6 | 374; 373 | 57 | `validation-00003`, 773,810 |

C = COMPARISON, D = DATE, L = LABEL, M = MONTH_YEAR, N = NUMERIC, U = USER. "Oracle questions with gold" counts the distinct questions found by the runner's `OracleTable` (the version-13 detection rule, including its minimum question length) that have a unique gold label. Every candidate uses the same "|| Instance:" / "|| Label:" line format as trec_coarse. [Src] `tools/window_format_check.py`

**Instance overlap among trec_coarse windows** (shared distinct instances; [Src] `tools/window_overlap.py`):

| Window (length / id; distinct instances) | 16K / 12 (388) | 16K / 13 (388) | 65K / 3 (1,389) | 65K / 4 (1,536) | 131K / 6 (2,692) | 131K / 8 (2,383) |
|---|---|---|---|---|---|---|
| 8K / 9 (188) | 48 | 28 | 83 | 106 | 143 | 134 |
| 8K / 10 (188) | 68 | 40 | 115 | 115 | 157 | 166 |
| 32K / 0 (693) | 111 | 65 | 282 | 288 | 457 | 459 |
| 32K / 1 (732) | 125 | 88 | 269 | 345 | 512 | 489 |
| 16K / 12 (388) | — | 57 | 176 | 214 | 274 | 268 |

Within one length, the two windows share 43 (8K), 57 (16K), 169 (32K), 535 (65K) and 1,592 (131K) distinct instances. [Hyp] The windows are drawn from one finite pool of trec_coarse instances, so overlap grows with window size. Window-level independence is therefore partial even for the windows used so far. The 32K windows also repeat instances within a window (787 lines, 693 and 732 distinct).

## Options for at least 4 new windows near 16K (PROPOSAL, not pre-registered) [Syn]
In all options, 40 tasks × 4 seeds are drawn from the new windows (for example 10 per window), and the arms are P (paper-style depth-0 prompt), L (library prompt at depth 0) and d1 (depth 1, library prompt), plus the oracle arm. The design and the test (task-level exact paired sign-flip, Holm) stay as accepted by the mentor.

**Option A: trec_coarse at 8,192 and 32,768 (4 windows, 100 tasks).**
- **Sources:** windows 9 and 10 at 8,192 (`validation-00003`, already pinned in the runner, 773,810 bytes) and windows 0 and 1 at 32,768 (`validation-00006`, already pinned for 65K, 379,914,185 bytes).
- **Keeps:** dataset, label set (6 labels), prompts, scorer, oracle rule and the noisy-oracle confusion pattern (trec-specific).
- **Confounds:**
  - **length**: half and double the 16K length, and length is fully confounded with window (two windows per length);
  - **instance overlap** with the used windows: an 8K window shares 28–68 of its 188 instances with a used 16K window, and a 32K window shares 65–125 of its 693–732;
  - repeated instances within the 32K windows.
- **Runner prerequisites [Hyp]:** one worker phase per length (the runner reads one length per phase). At depth 1, `--max-model-len 65536` is probably needed for 32K, because a whole-context sub-call would exceed 32,768 tokens; the memory check passed at 65,536 at 131K.

**Option B: spam (validation) plus one test dataset at 16,384 (4 windows, 100 tasks).**
- **Sources:** spam windows 10012 and 10013 (`validation-00001`, 580,654 bytes) plus, for example, multinli 70012 and 70013 (`test-00024`, 609,791) or agnews 30012 and 30013 (`test-00028` + `test-00029`, 2,954,355).
- **Keeps:** the length (16K).
- **Confounds:**
  - **dataset**: label set, number of labels (2–4 against 6), instance type and length (168–309 instances against 388; 40–52K characters against 39K), and base rates;
  - for the test dataset, the **split**;
  - window is confounded with dataset (2 windows each).
- **Prerequisites:** the same as option C.

**Option C: several datasets at 16,384 (8 or more windows).**
- **Example:** spam, agnews, multinli and negation give 8 windows, at 5 tasks per window = 40 tasks.
- **Shards:** 4,617,553 bytes. All 9 non-trec datasets give 18 windows (7,703,018 bytes of shards).
- **Gains:** the most windows at a fixed length.
- **Confounds:** dataset and split, as in option B, but more heterogeneous. Only 5 tasks per window. Answer-type mix differs: yahoo is 76–92% COMPARISON; imdb has only 40 long instances per window; metaphors' two windows share 180 of 296 instances.
- **Prerequisites [Unv]:**
  - the runner reads shards by length only and loads trec_coarse rows, so it needs (split, dataset, length) shard keys with reference sha256;
  - the oracle label set and the noisy-oracle confusion pattern are trec-specific (the oracle itself needs only the labelled context; the noisy oracle would need a new pattern);
  - the scorer's DATE branch compares a parsed date with the raw gold value, and MONTH_YEAR has no branch of its own. Whether these score correctly is unverified, so restricting the draw to COMPARISON, LABEL, NUMERIC and USER (as in Phase 1) avoids them.

**Option D: A + spam at 16K (6 windows).** This combines A's same-dataset windows with two same-length windows. It confounds length for 4 windows and dataset for 2.

**Not available:** new trec_coarse windows at 16K. Building new windows from the TREC source with the OOLONG generation code would create data outside the benchmark. [OQ]

## GPU-h estimates [Src]/[Hyp]
- **Measured per-run means at 16K** (wall time per run, 160 runs each): P 46.2 s (v5), L 61.5 s (v5), d1 87.7 s (Step A), oracle 71.3 s (version 13).
- **Calibration:** with 600 s per session for setup (measured 219–459 s) and saving, the estimates reproduce the measured sessions: P + L 4.95 against 4.92 (v5), d1 4.06 against 3.96 (Step A), oracle 3.34 against 3.25 (version 13). [Src] `outputs/*/results.jsonl`, `timings.json`
- **32K [Hyp]:** interpolated log-linearly between 16K and 131K (measured at 131K: P' 68.1 s, L 84.4 s, d1 279.6 s over Step A-131K's 160 runs), giving P 52.6, L 68.3, d1 129.1 and oracle 104.9 s. For option A, 8K runs are taken at the 16K means as an upper bound. [Hyp]
- **Other datasets [Hyp]:** taken at the 16K trec_coarse means (central). Their contexts have 0.9–1.7 times the characters but fewer instances, so run times are unknown. A 1.5× sensitivity is shown.

| Option | P + L (one session) | d1 | P + L + d1 | + oracle | Notes |
|---|---|---|---|---|---|
| A (8K + 32K, trec_coarse) | 5.25 | 4.98 | **10.2** | **14.3** | d1 at 32K with `--max-model-len 65536` (time unmeasured) |
| B or C (16K, other datasets), central | 4.95 | 4.06 | **9.0** | **12.4** | as measured at 16K |
| B or C, 1.5× sensitivity | 7.35 | 6.01 | 13.4 | 18.3 | |

Each figure is at most the session cap that would be set. Quota: 11.17 of 30 GPU-h used in the week ending 2026-11-07 (18.83 left); P + L + d1 fits in one week, and with the oracle about 12–18 GPU-h. [Src] `LOG.md`, version 14 entry

## Reading and open questions [Syn]/[OQ]
- [Syn] Option A keeps everything except length, and its windows are not instance-disjoint from the used ones. Options B and C keep the length but change the task family, so a robustness result would mean "across datasets", not "across windows of trec_coarse". No option gives new windows of the same dataset at the same length.
- [OQ] Which robustness claim does the mentor want: across windows of the same task family (A), or across task families at the same length (B/C)?
- [OQ] Should the 10 held-out 16K tasks (Phase 2) stay held out? They are in the two used windows and add no windows.
- [OQ] Should the scorer's DATE and MONTH_YEAR handling be checked against the OOLONG reference scorer before other datasets are used?

## Appendix: full inventory (counts only) [Src]
`tools/oolong_inventory.json`. Per split, dataset and length: windows, tasks (always 50), answer types. "used" marks windows used by this project.

**validation / trec_coarse**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 2 | 25, 25 | C 30, L 6, N 12, U 2 | — |
| 2,048 | 2 | 25, 25 | C 30, L 5, N 12, U 3 | — |
| 4,096 | 2 | 25, 25 | C 26, L 6, N 14, U 4 | — |
| 8,192 | 2 | 25, 25 | C 27, L 6, N 13, U 4 | — |
| 16,384 | 2 | 25, 25 | C 27, L 6, N 14, U 3 | windows 12, 13 |
| 32,768 | 2 | 25, 25 | C 30, L 7, N 12, U 1 | — |
| 65,536 | 2 | 25, 25 | C 32, L 4, N 12, U 2 | windows 3, 4 |
| 131,072 | 2 | 25, 25 | C 29, L 7, N 12, U 2 | windows 6, 8 |
| 262,144 | 2 | 25, 25 | C 30, L 8, N 12 | — |
| 524,288 | 2 | 25, 25 | C 30, L 7, N 12, U 1 | — |
| 1,048,576 | 2 | 25, 25 | C 28, L 6, N 12, U 4 | — |
| 2,097,152 | 2 | 25, 25 | C 31, L 6, N 12, U 1 | — |
| 4,194,304 | 2 | 25, 25 | C 29, L 7, N 12, U 2 | — |

**validation / spam**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 2 | 31, 19 | C 7, L 14, M 2, N 19, U 8 | — |
| 2,048 | 2 | 25, 25 | C 10, L 15, N 13, U 12 | — |
| 4,096 | 2 | 25, 25 | C 10, D 1, L 15, N 15, U 9 | — |
| 8,192 | 2 | 25, 25 | C 10, D 1, L 15, N 14, U 10 | — |
| 16,384 | 2 | 25, 25 | C 10, L 15, N 14, U 11 | — |
| 32,768 | 2 | 25, 25 | C 11, D 2, L 15, N 14, U 8 | — |
| 65,536 | 2 | 25, 25 | C 12, D 1, L 15, N 16, U 6 | — |
| 131,072 | 2 | 25, 25 | C 12, L 16, N 15, U 7 | — |
| 262,144 | 2 | 25, 25 | C 9, D 1, L 16, N 14, U 10 | — |
| 524,288 | 2 | 25, 25 | C 10, D 1, L 16, M 1, N 17, U 5 | — |
| 1,048,576 | 2 | 25, 25 | C 5, D 1, L 14, M 1, N 20, U 9 | — |
| 2,097,152 | 2 | 25, 25 | C 6, D 3, L 14, M 1, N 20, U 6 | — |
| 4,194,304 | 2 | 25, 25 | C 7, D 3, L 16, N 14, U 10 | — |

**test / agnews**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 2 | 25, 25 | C 20, L 10, M 2, N 15, U 3 | — |
| 2,048 | 2 | 25, 25 | C 21, L 7, N 14, U 8 | — |
| 4,096 | 2 | 25, 25 | C 16, L 8, N 12, U 14 | — |
| 8,192 | 2 | 25, 25 | C 13, D 2, L 8, N 11, U 16 | — |
| 16,384 | 2 | 25, 25 | C 14, D 1, L 7, N 12, U 16 | — |
| 32,768 | 2 | 25, 25 | C 19, L 8, N 13, U 10 | — |
| 65,536 | 2 | 25, 25 | C 19, L 6, N 16, U 9 | — |
| 131,072 | 2 | 25, 25 | C 18, D 1, L 7, N 15, U 9 | — |
| 262,144 | 2 | 25, 25 | C 20, L 8, N 16, U 6 | — |
| 524,288 | 2 | 25, 25 | C 24, L 7, N 16, U 3 | — |
| 1,048,576 | 2 | 25, 25 | C 23, L 8, N 16, U 3 | — |
| 2,097,152 | 2 | 25, 25 | C 24, L 7, N 16, U 3 | — |
| 4,194,304 | 2 | 25, 25 | C 21, L 8, N 16, U 5 | — |

**test / app_reviews**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 2 | 28, 22 | C 7, L 16, M 1, N 17, U 9 | — |
| 2,048 | 2 | 25, 25 | C 10, D 1, L 15, N 14, U 10 | — |
| 4,096 | 2 | 25, 25 | C 10, L 15, N 15, U 10 | — |
| 8,192 | 2 | 25, 25 | C 11, L 15, N 15, U 9 | — |
| 16,384 | 2 | 25, 25 | C 12, D 2, L 15, N 15, U 6 | — |
| 32,768 | 2 | 25, 25 | C 11, D 1, L 14, N 14, U 10 | — |
| 65,536 | 2 | 25, 25 | C 9, D 1, L 14, N 18, U 8 | — |
| 131,072 | 2 | 25, 25 | C 10, D 2, L 14, N 14, U 10 | — |
| 262,144 | 2 | 25, 25 | C 7, D 1, L 14, M 1, N 16, U 11 | — |
| 524,288 | 2 | 25, 25 | C 8, D 2, L 15, N 16, U 9 | — |
| 1,048,576 | 2 | 25, 25 | C 9, D 4, L 15, N 16, U 6 | — |
| 2,097,152 | 2 | 25, 25 | C 8, D 1, L 15, M 1, N 18, U 7 | — |
| 4,194,304 | 2 | 25, 25 | C 8, D 3, L 15, N 16, U 8 | — |

**test / formality**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 2 | 29, 21 | C 9, L 15, M 1, N 18, U 7 | — |
| 2,048 | 2 | 25, 25 | C 8, D 1, L 16, M 1, N 14, U 10 | — |
| 4,096 | 2 | 25, 25 | C 8, L 16, M 2, N 14, U 10 | — |
| 8,192 | 2 | 25, 25 | C 11, D 1, L 16, N 13, U 9 | — |
| 16,384 | 2 | 25, 25 | C 11, D 1, L 15, N 14, U 9 | — |
| 32,768 | 2 | 25, 25 | C 12, L 15, N 16, U 7 | — |
| 65,536 | 2 | 25, 25 | C 12, L 16, N 15, U 7 | — |
| 131,072 | 2 | 25, 25 | C 10, D 1, L 14, M 1, N 17, U 7 | — |
| 262,144 | 2 | 25, 25 | C 8, D 2, L 15, N 15, U 10 | — |
| 524,288 | 2 | 25, 25 | C 8, D 1, L 16, N 17, U 8 | — |
| 1,048,576 | 2 | 25, 25 | C 8, D 2, L 16, M 1, N 18, U 5 | — |
| 2,097,152 | 2 | 25, 25 | C 8, D 3, L 15, M 1, N 17, U 6 | — |
| 4,194,304 | 2 | 25, 25 | C 7, D 4, L 16, M 1, N 17, U 5 | — |

**test / imdb**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 9 | 6, 6, 6, 6, 6, 6, 6, 6, 2 | C 8, D 8, L 18, N 16 | — |
| 2,048 | 3 | 16, 19, 15 | C 8, L 13, M 2, N 23, U 4 | — |
| 4,096 | 3 | 19, 5, 26 | C 7, L 15, M 2, N 23, U 3 | — |
| 8,192 | 2 | 25, 25 | C 9, D 1, L 15, M 1, N 16, U 8 | — |
| 16,384 | 2 | 25, 25 | C 10, L 15, N 15, U 10 | — |
| 32,768 | 2 | 25, 25 | C 8, L 15, M 1, N 18, U 8 | — |
| 65,536 | 2 | 25, 25 | C 10, L 15, N 15, U 10 | — |
| 131,072 | 2 | 25, 25 | C 10, L 13, M 1, N 17, U 9 | — |
| 262,144 | 2 | 25, 25 | C 10, D 2, L 14, N 14, U 10 | — |
| 524,288 | 2 | 25, 25 | C 9, D 1, L 16, N 15, U 9 | — |
| 1,048,576 | 2 | 25, 25 | C 11, L 16, N 14, U 9 | — |
| 2,097,152 | 2 | 25, 25 | C 9, D 1, L 16, N 15, U 9 | — |
| 4,194,304 | 2 | 25, 25 | C 8, L 15, N 18, U 9 | — |

**test / metaphors**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 3 | 24, 22, 4 | C 8, L 13, M 2, N 20, U 7 | — |
| 2,048 | 2 | 25, 25 | C 8, D 1, L 16, N 13, U 12 | — |
| 4,096 | 2 | 25, 25 | C 9, D 2, L 16, M 2, N 15, U 6 | — |
| 8,192 | 2 | 25, 25 | C 12, L 14, N 14, U 10 | — |
| 16,384 | 2 | 25, 25 | C 10, D 2, L 15, N 15, U 8 | — |
| 32,768 | 2 | 25, 25 | C 11, D 1, L 14, N 15, U 9 | — |
| 65,536 | 2 | 25, 25 | C 10, D 3, L 13, N 16, U 8 | — |
| 131,072 | 2 | 25, 25 | C 10, D 1, L 15, N 14, U 10 | — |
| 262,144 | 2 | 25, 25 | C 7, D 3, L 16, M 1, N 18, U 5 | — |
| 524,288 | 2 | 25, 25 | C 10, L 16, N 15, U 9 | — |
| 1,048,576 | 2 | 25, 25 | C 7, D 2, L 14, M 2, N 20, U 5 | — |
| 2,097,152 | 2 | 25, 25 | C 5, D 4, L 13, M 1, N 20, U 7 | — |
| 4,194,304 | 2 | 25, 25 | C 8, D 1, L 16, N 15, U 10 | — |

**test / multinli**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 2 | 25, 25 | C 14, L 13, M 2, N 17, U 4 | — |
| 2,048 | 2 | 25, 25 | C 15, L 9, N 13, U 13 | — |
| 4,096 | 2 | 25, 25 | C 14, L 11, N 11, U 14 | — |
| 8,192 | 2 | 25, 25 | C 16, D 2, L 11, N 10, U 11 | — |
| 16,384 | 2 | 25, 25 | C 16, L 12, N 10, U 12 | — |
| 32,768 | 2 | 25, 25 | C 16, L 10, N 12, U 12 | — |
| 65,536 | 2 | 25, 25 | C 16, D 1, L 8, N 14, U 11 | — |
| 131,072 | 2 | 25, 25 | C 19, D 1, L 8, N 14, U 8 | — |
| 262,144 | 2 | 25, 25 | C 17, D 2, L 10, N 14, U 7 | — |
| 524,288 | 2 | 25, 25 | C 14, D 3, L 10, N 15, U 8 | — |
| 1,048,576 | 2 | 25, 25 | C 13, D 1, L 11, N 16, U 9 | — |
| 2,097,152 | 2 | 25, 25 | C 17, D 2, L 11, N 14, U 6 | — |
| 4,194,304 | 2 | 25, 25 | C 15, D 3, L 10, N 17, U 5 | — |

**test / negation**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 2 | 27, 23 | C 8, L 15, M 1, N 18, U 8 | — |
| 2,048 | 2 | 25, 25 | C 9, L 16, N 14, U 11 | — |
| 4,096 | 2 | 25, 25 | C 9, D 1, L 15, N 13, U 12 | — |
| 8,192 | 2 | 25, 25 | C 10, L 16, N 14, U 10 | — |
| 16,384 | 2 | 25, 25 | C 7, D 1, L 13, M 2, N 20, U 7 | — |
| 32,768 | 2 | 25, 25 | C 10, D 1, L 16, N 14, U 9 | — |
| 65,536 | 2 | 25, 25 | C 12, D 1, L 16, N 14, U 7 | — |
| 131,072 | 2 | 25, 25 | C 7, L 13, M 1, N 19, U 10 | — |
| 262,144 | 2 | 25, 25 | C 8, D 1, L 16, M 1, N 17, U 7 | — |
| 524,288 | 2 | 25, 25 | C 9, D 1, L 15, M 1, N 16, U 8 | — |
| 1,048,576 | 2 | 25, 25 | C 8, D 1, L 16, M 1, N 17, U 7 | — |
| 2,097,152 | 2 | 25, 25 | C 8, D 3, L 16, M 1, N 18, U 4 | — |
| 4,194,304 | 2 | 25, 25 | C 8, D 2, L 16, M 1, N 16, U 7 | — |

**test / yahoo**

| Length | Windows | Tasks per window | Answer types | Used |
|---|---|---|---|---|
| 1,024 | 1 | 50 | C 48, L 2 | — |
| 2,048 | 2 | 25, 25 | C 47, L 3 | — |
| 4,096 | 2 | 25, 25 | C 46, L 4 | — |
| 8,192 | 2 | 25, 25 | C 47, L 3 | — |
| 16,384 | 2 | 25, 25 | C 42, L 3, N 5 | — |
| 32,768 | 2 | 25, 25 | C 47, L 3 | — |
| 65,536 | 2 | 25, 25 | C 46, L 4 | — |
| 131,072 | 2 | 25, 25 | C 47, L 3 | — |
| 262,144 | 2 | 25, 25 | C 47, L 3 | — |
| 524,288 | 2 | 25, 25 | C 45, L 2, N 3 | — |
| 1,048,576 | 2 | 25, 25 | C 43, L 2, N 5 | — |
| 2,097,152 | 2 | 25, 25 | C 48, L 2 | — |
| 4,194,304 | 2 | 25, 25 | C 46, L 4 | — |
