# Structured sub-call replies (arm SO) — REGISTRATION (2026-12-21)

**Status: REGISTRATION** (draft committed in `8b6279f`; finalised 2026-12-21 on the project lead's decision, which keeps the held-out condition c4 at ≥ −4 points). The registered kernel sha256 values are in `EXPECTED` of `tools/so_build.py`; a build with another value is refused. **Approval is separate and covers the PILOT only** (decision-log 2026-12-21): the main part needs its own approval after a VALID pilot. `RUN = False` in `tools/so_analysis.py` until a part's analysis is run. The design and its numbers are in [structured-output-design.md](structured-output-design.md). The main part was approved on 2026-12-21 after a VALID pilot; one approved deviation (2026-12-22, continuation kernel `so-cq-a2`) is recorded under [Deviations](#deviations). Labels: [Src], [obs], [Syn], [Hyp], [OQ], [Unv].

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). Never present them as evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (`docs/reading-list.md`).

## Question
Does a fixed, bounded reply format for every root sub-call (arm SO = B1' + the format) raise the S1 official score over B1' in the same runner, without harm on CodeQA and on a held-out benchmark? [Hyp]

## Arms
- **B1'** (`B1R`): the library prompt in the B1 re-run runner, deadline guard 900 s, 12 turns, B1' sampling, sub-call `max_tokens` 1,024 ([b1-rerun.md](b1-rerun.md)).
- **SO**: B1' plus the edits S1–S7 of `tools/so_build.py`, and nothing else (test D1):
  - format note on every sub-call prompt;
  - `guided_regex` on sub-call requests only;
  - parse with one retry; fixed rendering to the root;
  - `sub_llm_records`;
  - one sentence in the root's metadata message;
  - per-kernel preflight.
  
  Schema and rules: design §3.
- **S1:** the stored B1' S1 runs (`b1r-s12`, `b1r-s34`; 160 runs) are the comparator. The SO S1 kernels use the same runner text (base `b1r-s12`, sha256 `20dd9d2b…`).
- **CodeQA and held-out:** new B1R runs in the same kernels as SO.

## Data (frozen in this commit)

| Part | Tasks | Seeds | Arms | Runs |
|---|---|---|---|---|
| Pilot S1 | the 40 S1 tasks | 1 | SO | 40 |
| Pilot CodeQA | the 19 CodeQA tasks (`tools/cqd1_tasks.json`) | 1 | SO | 19 |
| Main S1 | 40 | 1–4 | SO (B1' stored) | 160 |
| Main CodeQA | 19 | 1–4 | B1R + SO (both new) | 152 |
| Held-out S-NIAH | 50 RULER `niah_single_1` tasks at about 16K tokens (`tools/sniah_tasks.json`; design §8) | 1 | B1R + SO (both new) | 100 |

**Completeness.** Analysis only when every run of a part has a row with a status other than `skipped_budget`; otherwise INCOMPLETE.

**Pilot runs and the main part.** The pilot runs are not reused in the main part. The main S1 kernels re-run seed 1.

## Pilot (validity only; no efficacy conclusion)

**Measured:**
- preflight result;
- share of completions cut or over-long (`cut_or_overlong` / completions);
- share of calls with a final format failure (`invalid_final` / calls);
- runs with a status other than ok or timeout;
- mean wall time against the stored B1' seed-1 runs (S1) and B1 seed-1 runs (CodeQA);
- GPU-h.

The pilot reports no score and no difference.

**INVALID (any one; thresholds fixed in advance):**
1. preflight fails in a pilot kernel;
2. cut or over-long share > 0.01 on either benchmark;
3. final format failures > 0.02 of calls on either benchmark;
4. runs with a status other than ok or timeout > 5% of runs on either benchmark;
5. SO mean wall time > 2 × the comparator's mean wall time on either benchmark.

**Outcomes:**
- **INCOMPLETE:** a run is missing.
- **VALID:** otherwise. VALID only allows the main part to be put up for approval. It is not evidence of an effect.
- **If INVALID:** no main part. Any revision is a new registration.

## Main part: primary test and decision

- **Measure:** OOLONG official score with partial credit, as in the coverage gate and the B1 re-run.
- **Test:** SO − B1' on S1, per task the sum over 4 seeds, exact two-sided paired sign-flip (`cg_analysis.paired` / `exact_p_cont`), 40 tasks, α = 0.05. This is the only test; no other test decides.
- **GO** iff all of:
  - (c1) p < 0.05;
  - (c2) SO − B1' > 0;
  - (c3) CodeQA: accuracy SO − B1R ≥ −5 points (no-harm condition, on the point estimate; the paired task bootstrap 95% CI, `cg_analysis.boot_diff`, is reported descriptively);
  - (c4) held-out S-NIAH: SO − B1R ≥ −4 points (at most 2 of 50 tasks net lower; point estimate). This is a no-harm condition, not a condition that SO is better (project lead's decision of 2026-12-21).
- **STOP** otherwise. Both outcomes are possible.
- c4 stays at ≥ −4 points (project lead, 2026-12-21; the alternative ≥ 0 was not chosen). With one seed and 50 binary tasks, one net task is 2 points.
- **Descriptive only (no decision):**
  - fully correct points;
  - records per call and item histogram;
  - share of `relevant` false;
  - retries;
  - runs with no sub-call;
  - F4 coverage at the first answer (design §5; version 2, descriptive);
  - wall time and grammar overhead.

### MDE (40 tasks) [obs / Hyp]
- **Exact sign-flip:** with k tasks in one direction and the rest tied, p = 2 / 2^k. p < 0.05 needs ≥ 6 tasks up and none down; with 2 tasks down, about 10 up (equal magnitudes; [coverage-gate.md](coverage-gate.md), "Sensitivity of T1").
- **Normal approximation, 80% power, α 0.05 two-sided** (the SDs of [cf2-draft.md](cf2-draft.md), "MDE"):
  - per-task SD of CF − B2 (0.1432): **about 6.3 points**;
  - SD of B2 − B1' (0.3434; a prompt change): **about 15.2 points**.
- [Hyp] SO changes every sub-call reply and the root's metadata message, so SO − B1' is expected nearer the second.

## INCOMPLETE and INVALID (main part)
- **INCOMPLETE:** a kernel reaches its cap or leaves a run missing. No test, no score. The missing runs go to a continuation kernel with the same `run_rlm.py` sha256, with its own approval.
- **INVALID** (no test, no score), checked before any score:
  1. preflight fails in a kernel;
  2. pilot conditions 2–4 fail on S1, CodeQA or S-NIAH;
  3. the reproduction of the stored B1' values from the stored rows fails (official 40.329, fully correct 38.125, 40 tasks; [b1r-rerun.md](../results/b1r-rerun.md)).
- **Wall-time ratio:** descriptive in the main part.

## Analysis
- **Tool:** `tools/so_analysis.py`, `RUN = False` until approval; it then exits 3 "NOT APPROVED".
- **Modes:**
  - `--pilot`: pilot validity;
  - default: main part, with labels GO / STOP / INVALID / INCOMPLETE;
  - `--f4-check`: stored runs only; run once in this commit (`outputs/so_f4_check.json`).
- **Run once** per part after the last kernel's output is downloaded. Raw output stays in `../analysis-raw/`. Only aggregates and task codes are committed.
- **Tests:** `tools/test_so.py`, output in `outputs/so_test.txt`.

## Kernels and caps

Every kernel: Qwen3-4B-Instruct-2507, vLLM 0.8.5.post1 (V0, T4), xgrammar 0.1.18, one T4. A kernel that reaches its cap leaves its part INCOMPLETE.

| Kernel | Base | Bench | Arms | Seeds | Runs | Cap (s) |
|---|---|---|---|---|---|---|
| `so-pilot-s1` | b1r-s12 | S1 | SO | 1 | 40 | 14,400 |
| `so-pilot-cq` | cg-b2-codeqa + R1–R3 | CodeQA | SO | 1 | 19 | 9,000 |
| `so-s1-a` | b1r-s12 | S1 | SO | 1, 2 | 80 | 21,600 |
| `so-s1-b` | b1r-s12 | S1 | SO | 3, 4 | 80 | 21,600 |
| `so-cq-a` | cg-b2-codeqa + R1–R3 | CodeQA | B1R + SO | 1, 2 | 76 | 14,400 |
| `so-cq-b` | cg-b2-codeqa + R1–R3 | CodeQA | B1R + SO | 3, 4 | 76 | 14,400 |
| `so-sniah` | b1r-s12 + N1–N2 | S-NIAH | B1R + SO | 1 | 100 | 21,600 |

Registered `run_rlm.py` sha256 (`outputs/so_test.txt`, K1; `EXPECTED` in `tools/so_build.py`):

| Kernel | sha256 | Bytes |
|---|---|---|
| `so-pilot-s1` | `f6a430d5f0d05f423766c113856bc9f9bf9b34de0c78c25882e3fb9df81148c6` | 198,983 |
| `so-pilot-cq` | `26551ef25fb820ea78fc0e7e6ebbddda5db97592fe563ded8f7e65f7ade08a35` | 206,839 |
| `so-s1-a` | `f1e288030517850fcf7314c103a399cbb8b84b4b1d10ee9227b3860d46b7848c` | 198,985 |
| `so-s1-b` | `0c4ce15542e7d589de061ccee54252f819e902ed8bca14a0ecf83c49f80486e8` | 198,985 |
| `so-cq-a` | `bd2844c9c4748d3495b22d6f85a649004929f1b117317a6ab147e6b47eb4d53a` | 206,856 |
| `so-cq-b` | `c17ae41b61980de38850ed2b3bd85ae44cf7bb34527f69a98d9c3e39f964bde7` | 206,856 |
| `so-sniah` | `d6523d26a603b193a54eb07fa9ce265844e127abb7c5c14a24cae786229a8b85` | 214,967 |

## GPU-h estimate [obs / Hyp]

**Basis:**
- start-up 230 s per kernel;
- point = each stored comparator run's wall time, plus the grammar overhead for SO (the run's sub-calls × 87.1 tokens × 5.56 ms; design §6);
- high = each run at min(2 × point, 930 s);
- upper = each run at 930 s (limited in practice by the cap);
- S-NIAH uses the mean B1' S1 run [Hyp: S1-like wall times].

| Kernel | Point | High | Upper | Cap (h) |
|---|---|---|---|---|
| `so-pilot-s1` | 1.25 | 2.43 | 10.40 | 4.0 |
| `so-pilot-cq` | 0.38 | 0.70 | 4.97 | 2.5 |
| **Pilot** | **1.63** | **3.13** | 15.37 | 6.5 |
| `so-s1-a` | 2.90 | 5.40 | 20.73 | 6.0 |
| `so-s1-b` | 2.82 | 4.84 | 20.73 | 6.0 |
| `so-cq-a` | 1.25 | 2.44 | 19.70 | 4.0 |
| `so-cq-b` | 1.61 | 3.16 | 19.70 | 4.0 |
| `so-sniah` | 2.97 | 5.87 | 25.90 | 6.0 |
| **Main** | **11.55** | **21.72** | 106.75 | 26.0 |
| **Total** | **13.18** | **24.85** | | 32.5 |

**Quota (read 2026-12-21):** GPU 0.00 h used of 30.00 h, refresh 2026-12-26.

**Kernel split [Syn]:**
- **Pilot:** one quota week (caps 6.5 h).
- **Main:** only after a VALID pilot and its approval. The main part is pushed in one week only if the remaining quota is ≥ 26 h (the sum of its caps). Otherwise it is split:
  - week 1: `so-s1-a`, `so-s1-b`, `so-sniah` (caps 18 h; high 16.11 h);
  - week 2: `so-cq-a`, `so-cq-b` (caps 8 h; high 5.60 h).
  
  The decision waits for all five kernels.

## Risk of choosing after the data
- **Selection on the same data:** the design (direction (a), placement (i), the schema) was chosen after seeing S1 and CodeQA data: the CF failure analysis, map-extract, the stage diagnosis and B1'. A gain on S1 could partly reflect this selection.
- **F4:** F4 version 2 was fixed after seeing the B1' check (design §5). It is descriptive only.
- **Reductions:**
  - the held-out benchmark (S-NIAH) was chosen, generated and frozen before any run of SO, and none of its results has been seen; c4 requires no loss there;
  - the format and all rules are fixed in this commit;
  - B1' on S1 is the stored comparator, unchanged;
  - CodeQA and S-NIAH get new comparator runs in the same kernels;
  - GO and STOP are both possible.
- **What GO would not show:** S-NIAH at 16K is a single-needle retrieval task. Passing c4 shows no harm on one more benchmark, not generality.

## Limits
- **(a) Delegation is not addressed.** SO changes only what a sub-call returns. It does nothing when the root makes no sub-call: about 40% of B1' runs have no completed sub-call (58 of 144 diagnosable runs, 40.3%; 58 of 160, 36.2%; [b1r-rerun.md](../results/b1r-rerun.md)). In those runs, SO differs from B1' only by the metadata sentence.
- **(b) The held-out benchmark is narrow.** S-NIAH uses RULER `niah_single_1`, the easiest NIAH variant (one needle, noise haystack), with 1 seed and 50 tasks at about 16K tokens. Passing c4 shows no harm on this task only.
- **(c) F4 is descriptive only.** Its seen share was lowered from 0.5 to 0.3 after the numbers of the pre-set check had been seen (v1 failed: 30 of 38 runs ≥ 0.85; design §5). F4 enters no rule.
- One test on 40 tasks. The MDE is about 6–15 points (above).
- The pilot is one seed and decides validity only.
- [Unv] The grammar overhead on the Kaggle CPU; the pilot measures it.
- [Hyp] The root may ignore the records; the bound may drop details (design §9).

## Deviations

### 2026-12-22: continuation kernel `so-cq-a2` with an explicit run list (approved)
- **Context [obs]:** the main part is INCOMPLETE (`experiments/rlm-repro/LOG.md`, 2026-12-22). In `so-cq-a`, one SO run (CodeQA task position 17 of `tools/cqd1_tasks.json`, seed 2) ended `timeout` after 10,229.1 s; the four runs of task position 18 (seeds 1 and 2, arms B1R and SO) were then written as `skipped_budget`. The other 72 runs of `so-cq-a` and the other four main kernels are complete.
- **Reason [obs]:** §INCOMPLETE calls for a continuation kernel with the same `run_rlm.py` sha256. That runner finds earlier runs only through `--resume-glob`, whose default `/kaggle/input/*/results.jsonl` reaches one directory level (the driver passes no other value), while the SO kernels write `so/results.jsonl`, two levels below an attached output. With the output of `so-cq-a` attached, the same-sha kernel would find nothing and re-run all 76 runs (`tools/so_resume_check.py`, `experiments/rlm-repro/outputs/so_resume_check.json`, sha256 `3b34482a…`). The session's run list and cap are fixed inside `run_rlm.py`.
- **Change [doc]:** `so-cq-a2` is the `so-cq-a` runner (`bd2844c9…`) with exactly three lines of its session block (edit S7) replaced (`tools/so_cont_build.py`):
  - `SO_SESSION = "so-cq-a"` → `"so-cq-a2"`;
  - the session check `if session != "so-cq-a":` → `"so-cq-a2"`;
  - the phase's `"only"` list (the 76 runs) → the explicit list of the four `skipped_budget` run ids.

  The runner already executes only the ids of that list (`--only-run-ids`). Configs (`20000:1,20000:2`), depth, arms, task set, `no_score`, reserve, the cap (14,400 s) and every other line are unchanged: prompts, SO schema and regex, guided decoding, sampling, seeds, iterations, guards, timeouts and `max_tokens`. No resume source is attached (`kernel_sources` and `dataset_sources` empty), so the resume glob is not used.
- **Registered values [obs]:** `so-cq-a2` `run_rlm.py` sha256 `27c4f6c221bc92077283296631b22ca9d8b739e639b853f3c7fbd4ccb90fceba` (206,950 bytes; `EXPECTED` in `tools/so_cont_build.py`); push folder sha256 `9b06087a827b7f2664b006ee778c8ab1f1ba141ad0ccb8d74bbb23498ee52350` (over the `sha256sum` lines of `kernel-metadata.json` and `run_rlm.py` in name order); cap 14,400 s. GPU-h [Hyp]: point 0.13, high 0.20, upper 1.10 (230 s start-up plus the wall times of the same arms on task position 18 in `so-cq-b`, method of §GPU-h estimate); a run that hangs as in `so-cq-a` can take the kernel to its cap (4 h).
- **Evidence [obs]:** `tools/test_so_cont.py`, output `experiments/rlm-repro/outputs/so_cont_test.txt` (sha256 `29cf3433…`), **4 of 4 PASS** on a mock server:
  - C1: the diff `so-cq-a` → `so-cq-a2` is 6 lines (3 removed, 3 added), exactly the three lines above; every other module value of the runner is equal;
  - C2: on the four run ids, the registered `so-cq-a` runner and `so-cq-a2` (called as its driver calls it) send **byte-identical** request bodies: 22 each (8 root, 14 sub-call, 8 of them with `guided_regex`, including the 2 preflight probes), root sequence identical in order, all bodies identical as a multiset (batched sub-calls run concurrently);
  - C3: `so-cq-a2` executes exactly four runs, whose run id, task, seed, depth and arm equal the four `skipped_budget` rows of `so-cq-a`;
  - C4: the 72 executed rows of `so-cq-a` and the four new rows give the 76 runs of the registered `so-cq-a` phase, no duplicate, none missing.
- **Analysis [doc]:** the main analysis reads the four rows of `so-cq-a2` with those of `so-cq-a` and `so-cq-b`: the only change for that is adding the folder `so/so-cq-a2` to `RAW["so-cq"]` of `tools/so_analysis.py` (rows are read once per run id, `skipped_budget` rows dropped; its preflight file is checked like the others). No test, threshold, definition or rule changes.
- **Scores [obs]:** no score of any arm of the main part has been computed or viewed before this deviation: the main-mode analysis has not run (`RUN = False`), and every check of the downloaded rows read counts and timings only (LOG entries of 2026-12-21 and 2026-12-22).
- **Approval [doc]:** project lead's decision of 2026-12-22 (decision-log).
