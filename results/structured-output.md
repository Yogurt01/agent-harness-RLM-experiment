# Structured sub-call replies (arm SO) — main part result (2026-12-23)

**Result: STOP** (registered rule; none of the four GO conditions holds). Registration: [docs/structured-output.md](../docs/structured-output.md) (`bb0039d`; main part approved `c6bb42e`; one deviation, continuation kernel `so-cq-a2`, recorded `c51a52e`, approved `502223d`). Design: [docs/structured-output-design.md](../docs/structured-output-design.md). Analysis: `tools/so_analysis.py`, one completed run (output `experiments/rlm-repro/outputs/so_main_analysis.json`, sha256 `8478868a…`). Descriptives: `tools/so_descr.py` (output `experiments/rlm-repro/outputs/so_descr.json`, sha256 `7b34a1de…`). Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = read from the outputs named here.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (`docs/reading-list.md`).

**Arms.**
- **B1'** (`B1R`): the library prompt in the B1 re-run runner. On S1 these are the stored runs `b1r-s12` and `b1r-s34` (160). On CodeQA and S-NIAH they are new runs in the same kernels as SO.
- **SO** = B1' + edits S1–S7 of `tools/so_build.py`: a fixed bounded JSON reply for every root sub-call via vLLM `guided_regex`, one retry, fixed rendering, `sub_llm_records`, one metadata sentence, and a preflight per kernel.

## Runs [obs]
| Kernel | Runner sha256 | Bench | Arms | Rows used | Status | GPU-h (kernel time) |
|---|---|---|---|---|---|---|
| `so-s1-a` | `f1e28803…` | S1 | SO | 80 | ok 80 | 2.433 |
| `so-s1-b` | `0c4ce155…` | S1 | SO | 80 | ok 80 | 2.981 |
| `so-cq-a` | `bd2844c9…` | CodeQA | B1R + SO | 72 (+ 4 `skipped_budget`, dropped) | ok 71, timeout 1 | 3.944 |
| `so-cq-a2` (deviation) | `27c4f6c2…` | CodeQA | B1R + SO | 4 | ok 4 | 0.153 |
| `so-cq-b` | `c17ae41b…` | CodeQA | B1R + SO | 76 | ok 76 | 1.449 |
| `so-sniah` | `d6523d26…` | S-NIAH | B1R + SO | 100 | ok 100 | 0.900 |

- **GPU-h:** main part **11.860 h** (estimate point 11.55, high 21.72, plus 0.13 / 0.20 for `so-cq-a2`). Pilot 1.696 h. **SO total 13.556 h.**
- **Raw output** in `../analysis-raw/so/<kernel>/`. The output of `so-cq-a2` is in `../analysis-raw/so/so-cq-a2/`, the folder added to `RAW["so-cq"]` under the deviation.
- **Pulled runner sources:** every one equals the registered sha256 (`EXPECTED` in `tools/so_build.py` and `tools/so_cont_build.py`).

## Completeness and validity (checked before any score) [obs]
- **Complete** (`../analysis-raw/so-pool-check.json`; counts only):
  - B1' S1: 160, i.e. 40 tasks × 4 seeds;
  - SO S1: 160;
  - CodeQA: SO 76 and B1R 76 (per arm: `so-cq-a` 36 + `so-cq-a2` 2 + `so-cq-b` 38);
  - S-NIAH: SO 50 and B1R 50;
  - no duplicate, none missing, none extra.
- **Not INVALID:**

| Condition | S1 | CodeQA | S-NIAH | Holds |
|---|---|---|---|---|
| 1. preflight ok in every kernel | ok (2 kernels) | ok (3 kernels) | ok | yes |
| 2. cut or over-long share ≤ 0.01 | 0 of 12,398 completions | 0 of 131 | 0 of 56 | yes |
| 3. final format failures ≤ 0.02 of calls | 0 of 12,418 | 0 of 131 | 0 of 56 | yes |
| 4. status other than ok or timeout ≤ 5% | 0 | 0 (75 ok + 1 timeout) | 0 | yes |
| 5. B1' reproduction from the stored rows (official 40.329, fully correct 38.125, 40 tasks) | reproduced | – | – | yes |

  - The 20 `prompt_not_text` replies of `so-s1-b` are request errors (12,418 calls, 12,398 completions). The design counts request errors separately; no INVALID condition uses them.
  - **The hard-stop row has no `structured` field.** The run is CodeQA task position 17, seed 2, SO; its 5 sub-calls are therefore not in the CodeQA counts. Counted from the readable trajectory lines, all 5 parse as valid records: 0 error replies, 0 cut, 0 at `max_tokens`. Counting them would not change conditions 2–3.
- **Wall-time ratio, SO / B1R** (descriptive in the main part): S1 1.424, CodeQA 2.850, S-NIAH 0.836.

## Primary test: SO − B1' on S1 [obs]
| | Value |
|---|---|
| Official score, SO (40 tasks × 4 seeds) | 40.168 |
| Official score, B1' (stored) | 40.329 |
| SO − B1' (points, unrounded) | **−0.16120784022802098** |
| Exact two-sided paired sign-flip p (40 tasks, per-task sum over 4 seeds) | **0.9794475734233856** |
| Tasks up / down / tied | 12 / 18 / 10 |

## Secondary conditions [obs]
| Condition | SO | B1R | SO − B1R (points) | Other | Threshold | Holds |
|---|---|---|---|---|---|---|
| (c3) CodeQA accuracy (19 tasks × 4 seeds) | 30.263 | 35.526 | **−5.263** (tool, 3 decimals); unrounded −100/19 = −5.2631578947368425 [Syn: 23 and 27 correct of 76, from the tool's values] | paired task bootstrap 95% CI [−15.79, 5.26]; tasks up / down / tied 5 / 8 / 6 | ≥ −5 | **no** |
| (c4) S-NIAH accuracy (50 tasks, seed 1) | 30.0 | 36.0 | **−6.0** | tasks correct in one arm only: 21 (SO only 9, B1R only 12) | ≥ −4 | **no** |

## Decision [obs]
| Condition | Registered | Observed | Holds |
|---|---|---|---|
| (c1) | p < 0.05 | p = 0.9794 | no |
| (c2) | SO − B1' > 0 | −0.161 | no |
| (c3) | CodeQA SO − B1R ≥ −5 | −5.263 | no |
| (c4) | S-NIAH SO − B1R ≥ −4 | −6.0 | no |

**STOP.** GO requires all four conditions; none holds. The primary test shows no difference between SO and B1' on S1. [Syn]

## Descriptive only (no test, no decision) [obs]
**Runs, sub-calls, time and tokens.**
- Sub-calls: completed sub-calls per run (mean).
- No sub-call: runs with no completed sub-call, and runs whose code never wrote a sub-call (row fields `subcalls_completed` = 0 and `code_mentions_llm_query` = 0).
- Default answers: runs ended by the default answer.
- Tokens: mean per run from the row's usage summary.

| Bench | Arm | Runs | Fully correct / accuracy | Sub-calls per run | No completed sub-call | Never wrote a sub-call | Default answers | Guard stops | Wall mean / median / max (s) | Tokens in / out per run |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | B1' | 160 | 38.125 (fully correct) | 87.42 | 73 / 160 | 73 / 160 | 9 | 0 | 83.3 / 45.9 / 837.3 | 12,982.5 / 4,483.1 |
| S1 | SO | 160 | 39.375 (fully correct) | 77.49 | 86 / 160 | 86 / 160 | 8 | 0 | 118.7 / 64.7 / 841.4 | 24,600.7 / 4,009.7 |
| CodeQA | B1R | 76 | 35.526 | 2.16 | 16 / 76 | 16 / 76 | 4 | 0 | 65.2 / 49.9 / 297.0 | 12,892.5 / 774.6 |
| CodeQA | SO | 76 | 30.263 | 1.79 | 19 / 76 | 19 / 76 | 9 | 1 | 185.7 / 44.0 / 10,229.1 | 6,925.0 / 489.9 |
| S-NIAH | B1R | 50 | 36.0 | 4.48 | 21 / 50 | 21 / 50 | 0 | 0 | 32.9 / 27.3 / 79.5 | 9,821.9 / 351.1 |
| S-NIAH | SO | 50 | 30.0 | 1.12 | 29 / 50 | 29 / 50 | 1 | 0 | 27.5 / 19.9 / 115.4 | 9,203.8 / 381.3 |

**Sub-call tokens (from the trajectories):**

| Bench | B1' / B1R in / out | SO in / out |
|---|---|---|
| S1 | 1,201,643 / 1,152,101 | 2,897,887 / 775,432 |
| CodeQA | 858,691 / 47,394 | 169,815 / 12,428 |
| S-NIAH | 340,299 / 3,581 | 254,794 / 2,204 |

- **Root tokens on S1** are not reported: the tool's root output figure (total minus sub-calls) is negative, −434,807 for B1' and −133,878 for SO, as in [b1r-rerun.md](b1r-rerun.md).
- **The CodeQA SO hard-stop run** has an unreadable trajectory: its last two lines are not valid JSON. It is left out of the sub-call token sum.

**SO reply records.**

| Bench | Calls | Valid records | Retried | `relevant` false (share of records) | Items per record: 0 / 1 / 2 / 3 / 4 / 5 / 6 |
|---|---|---|---|---|---|
| S1 | 12,418 | 12,398 | 0 | 513 (0.0414) | 501 / 9,760 / 1,502 / 386 / 74 / 23 / 152 |
| CodeQA | 131 | 131 | 0 | 14 (0.1069) | 10 / 15 / 18 / 22 / 39 / 17 / 10 |
| S-NIAH | 56 | 56 | 0 | 34 (0.6071) | 32 / 18 / 2 / 3 / 1 / 0 / 0 |

**S1 stage diagnosis.** `cg_analysis.diag_s1`, definitions unchanged, 144 diagnosable runs per arm (16 not diagnosable):

| | B1' | SO |
|---|---|---|
| No completed sub-call (cause: never written) | 58 | 71 |
| Line coverage mean | 0.4537 | 0.3012 |
| W0 runs (share; correct, acc) | 45 (0.3125; 12, 0.2667) | 43 (0.2986; 17, 0.3953) |
| W1 | 24 (0.1667; 12, 0.5000) | 36 (0.2500; 14, 0.3889) |
| W2 | 13 (0.0903; 6, 0.4615) | 27 (0.1875; 9, 0.3333) |
| W3 | 62 (0.4306; 17, 0.2742) | 38 (0.2639; 9, 0.2368) |
| H_answer_ne_code (correct / wrong) | 7 / 28 | 2 / 30 |
| H_plan_as_answer | 3 / 3 | 1 / 3 |
| H_repeat_phase | 1 / 5 | 2 / 7 |
| H_default_answer | 5 / 4 | 1 / 7 |
| H_out_of_turns | 5 / 4 | 1 / 7 |
| H_truncated | 0 / 1 | 1 / 0 |
| Primary stage of wrong runs (H / A / P / D / unknown) | 0 / 1 / 39 / 48 / 9 | 0 / 0 / 30 / 59 / 6 |

**Not computed in this analysis [OQ]:**
- F4 coverage at the first answer (descriptive; version 2 of design §5);
- a separate grammar-overhead time (only the wall-time ratios above).

## Deviation and incidents [obs]
**Continuation kernel `so-cq-a2`.**
- Approved deviation of 2026-12-22 ([registration, Deviations](../docs/structured-output.md#deviations)).
- The `so-cq-a` runner with three session lines replaced, running exactly the four `skipped_budget` runs: CodeQA task position 18, seeds 1–2, B1R and SO.
- Request bodies are byte-identical to the registered runner on those runs (`tools/test_so_cont.py`, 4 of 4 PASS).
- All 4 runs ok, 0.153 GPU-h.
- The analysis change was the folder `so/so-cq-a2` added to `RAW["so-cq"]` of `tools/so_analysis.py`, and nothing else.

**Hang, CodeQA task position 17, seed 2, SO (`so-cq-a`).**
- After three iterations, the vLLM server had no request for about 2 h.
- The hard guard stop was claimed 663.6 s after the deadline (due at deadline + 20 s).
- The default answer returned 8,665.4 s after the hard stop.
- Wall 10,229.1 s = 900 + 663.6 + 8,665.4; status `timeout`.
- The kernel then ran out of its time budget and wrote the four runs of task position 18 as `skipped_budget`.
- Timeline: `experiments/rlm-repro/LOG.md`, 2026-12-22. [OQ] The cause of the idle period and of the late stop is not established.

**Analysis run.**
- The first run (2026-12-22 18:38 +07) was killed by the out-of-memory killer before writing any output. No score was computed or seen.
- After two temporary folders were deleted (project lead's approval), the one re-run allowed by the order ran at 2026-12-23 01:39 +07 with exit 0.
- `RUN = True` was set for each run only; the file is otherwise unchanged (sha256 `a3335a80…` with `RUN = False`).

## Limits (from the registration)
- **(a) Delegation is not addressed.** SO changes only what a sub-call returns. In runs with no completed sub-call (S1: 86 of 160 SO runs, 73 of 160 B1' runs), SO differs from B1' only by the metadata sentence.
- **(b) The held-out benchmark is narrow.** RULER `niah_single_1`, 1 seed, 50 tasks at about 16K tokens.
- **(c) F4 is descriptive only** and was not computed here.
- **One test on 40 tasks.** The MDE is about 6–15 points (registration, "MDE").
- **The pilot** is one seed and decided validity only.
- **[Unv]** The grammar overhead on the Kaggle CPU is not measured separately.
- **[Hyp]** The root may ignore the records; the bound may drop details (design §9).
- **Selection on the same data** (registration, "Risk of choosing after the data"): the design was chosen after seeing S1 and CodeQA data. S-NIAH was frozen before any SO run.
