# Prompt sensitivity (PS): NEU-A − B1' on new data — result (2026-12-31)

**Result: NOT CONFIRMED** (registered rule: CONFIRMED iff p < 0.05 and mean D > 0). The run is VALID and complete. Registration: [docs/ps.md](../docs/ps.md) (`4f37252`; approved `cc5d4e4`, decision-log 2026-12-30 "PS registered and approved"). Analysis: `tools/ps_analysis.py` (sha256 `9b853cd3…`, committed with `RUN = False` in `4f37252`), run once with `RUN = True` (exit 0) and then set back to `RUN = False`. Output: `experiments/rlm-repro/outputs/ps_analysis.json`. The supplementary counts (budget p90, split by dataset) are not registered. They come from `tools/ps_desc_supp.py` (`outputs/ps_desc_supp.json`). Aggregates only.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (`docs/reading-list.md`).

**Arms** ([docs/ps.md](../docs/ps.md), "Arms"):
- **B1'** (`B1R`): no insertion.
- **NEU-A** (`NEU`): the neutral text of MI (#66), at the end of the turn-1 user message.
- **NEU-B** (`NEUB`): a second neutral text of the same length within 5%. It is descriptive only.

Data: 40 new tasks (`ps40`, list sha256 `bcb2e4cc…`) of imdb (14), metaphors (13) and multinli (13), at 16,384 tokens, from the OOLONG-synth test split. Each task runs with seeds 1–2. The model is Qwen3-4B-Instruct-2507.

## Runs [obs]
| Kernel | Runner sha256 (pulled = registered) | Main runs | Determinism re-runs | Rows (registered) | Status | Kernel time | GPU-h |
|---|---|---|---|---|---|---|---|
| `ps-a` | `f1df4669…` | seed 1: B1R 40, NEU 40, NEUB 40 | B1R seed 2, 2 | 122 (122) | ok 122 | 9,914.3 s | 2.75 |
| `ps-b` | `0fddfe8f…` | seed 2: B1R 40, NEU 40, NEUB 40 | B1R seed 1, 2 | 122 (122) | ok 122 | 9,960.8 s | 2.77 |
| **All** | | 240 | 4 | 244 (244) | ok 244 | 19,875.1 s | **5.52** |

- **GPU-h:** 5.52 h of kernel time. The estimate was 8.25 (point) and 16.49 (high). The quota counter rose from 4.96 h to 10.49 h used (5.53 h); 19.51 h are left (refresh 2027-01-02).
- **Ends:** both kernels ended normally, far below their cap of 40,000 s. There are 0 missing runs, 0 `skipped_budget` rows and no continuation kernel.
- **Raw output** is in `../analysis-raw/ps/<kernel>/`. The pulled runner sources are in `../analysis-raw/ps/<kernel>-pulled/`.
- **Per-kernel checks** (counts only):
  - 0 duplicate run ids and 0 parse errors;
  - 0 rows with an `error` field;
  - 0 `guard_stop` and 0 `guard_cap_exceeded`;
  - 0 "Traceback" lines in the kernel, worker and vLLM logs;
  - 0 event-loop tracebacks, 0 failed sub-calls and 0 context overflows;
  - 0 think tags in root or sub-call replies.
- **`ended_by`:** `answer_ready` in 233 rows; `default_answer` in 11 rows (`ps-a` 4, `ps-b` 7).

## Validity (registered rules) [obs]
| Check | Rule | Result |
|---|---|---|
| Complete | 240 main + 4 determinism rows, no missing task–seed–arm triple | 240 + 4; 0 missing, 0 extra |
| Determinism | ≥ 3 of 4 re-runs with a `response` identical to the original (other kernel) | **4 / 4** identical |
| Status | status other than ok / timeout ≤ 5% of the 240 main runs | 0% (ok 240) |
| Preflight: shards | every `data_versions.json` shard sha256 matched | 3 / 3 per kernel |
| Preflight: source | pulled kernel source = registered sha256 | both kernels |
| Preflight: insertion | NEU / NEUB rows with `mi.inserted` = 1; B1R rows without `mi` | 160 / 160; 0 B1R rows with `mi` |
| Preflight: field | integer `subcalls_completed` in every main row | 240 / 240 |
| Duplicates | no run id twice | 0 |

**VALID.**

## Primary test (the only one) [obs]
Run measure: 1 if the run ended without a completed sub-call, else 0. Task measure: the mean over seeds 1 and 2. D_t = NEU-A − B1' per task; exact two-sided paired sign-flip test over the 40 tasks; α = 0.05.

| Quantity | Value |
|---|---|
| Share of runs without a completed sub-call, NEU-A (task mean) | 0.825 |
| Share of runs without a completed sub-call, B1' (task mean) | 0.8375 |
| Mean D (NEU-A − B1') | −0.0125 (−1.25 points) |
| Exact p (two-sided, 40 tasks) | 1.0 |
| Tasks up / down / tied | 7 / 8 / 25 |
| **Label** | **NOT CONFIRMED** |

On S1 (#66), NEU-A ended without a completed sub-call more often than B1' (descriptive). On these 40 new tasks the sign of the mean difference is reversed (D < 0) and p = 1.0. Under the registered rule this is NOT CONFIRMED.

## Descriptive (no test, no decision) [obs]
**NEU-B − B1'** (same measure):

| Quantity | Value |
|---|---|
| Share without a completed sub-call, NEU-B / B1' | 0.7 / 0.8375 |
| Mean difference | −0.1375 (−13.75 points) |
| Tasks up / down / tied | 5 / 17 / 18 |
| Exact p (printed as descriptive; not a test) | 0.07041740417480469 |

**Delegation flips** (task–seed pairs, 80 per arm; "delegated" = at least one completed sub-call):

| Arm | B1' delegated, arm not | Arm delegated, B1' not | Both delegated | Neither | Flips in all |
|---|---|---|---|---|---|
| NEU-A | 8 | 9 | 5 | 58 | 17 / 80 |
| NEU-B | 7 | 18 | 6 | 49 | 25 / 80 |

**Per arm** (80 runs each). The ceiling score sets a run's score to 0 when its budget exceeds b* = 74,216 tokens. The budget is the offline count of `tools/mi_budget.py`; all 240 runs had a readable trajectory.

| Quantity | B1' | NEU-A | NEU-B | NEU-A − B1' | NEU-B − B1' |
|---|---|---|---|---|---|
| Official score (points) | 37.559 | 32.027 | 40.349 | −5.532 | +2.790 |
| Ceiling score at b* (points) | 33.769 | 27.882 | 36.599 | −5.887 | +2.830 |
| Fully correct runs | 26 | 20 | 26 | −6 | 0 |
| Runs without a completed sub-call | 67 | 66 | 56 | −1 | −11 |
| Mean completed sub-calls per run | 18.98 | 28.15 | 26.25 | +9.17 | +7.27 |
| Budget mean (tokens) | 19,926.1 | 22,753.9 | 26,237.7 | ratio 1.1419 | ratio 1.3168 |
| Budget median (tokens) | 10,567.5 | 12,297.5 | 16,841.5 | | |
| Budget p90 (tokens; supplementary) | 46,485 | 57,807 | 63,272 | | |
| Mean wall time (s) | 70.4 | 78.0 | 91.3 | | |

**By dataset** (supplementary, not registered; `tools/ps_desc_supp.py`). The share is the task mean over seeds 1 and 2. The differences give tasks up / down / tied, with no p.

| Dataset (tasks) | Share without sub-call B1' / NEU-A / NEU-B | NEU-A − B1' (up / down / tied) | NEU-B − B1' (up / down / tied) | Official score B1' / NEU-A / NEU-B | Mean sub-calls B1' / NEU-A / NEU-B |
|---|---|---|---|---|---|
| imdb (14) | 0.786 / 0.857 / 0.786 | +0.071 (4 / 3 / 7) | 0.000 (3 / 4 / 7) | 56.895 / 58.588 / 63.435 | 3.00 / 0.57 / 5.68 |
| metaphors (13) | 0.808 / 0.808 / 0.731 | 0.000 (2 / 1 / 10) | −0.077 (2 / 5 / 6) | 23.524 / 20.014 / 36.211 | 46.35 / 68.35 / 29.62 |
| multinli (13) | 0.923 / 0.808 / 0.577 | −0.115 (1 / 4 / 8) | −0.346 (0 / 8 / 5) | 30.770 / 15.436 / 19.625 | 8.81 / 17.65 / 45.04 |

The per-dataset run counts add up to the totals per arm. Runs without a completed sub-call are 22 + 21 + 24 = 67 (B1'), 24 + 21 + 21 = 66 (NEU-A) and 22 + 19 + 15 = 56 (NEU-B). The ceiling scores per dataset are in `outputs/ps_desc_supp.json`.

## Reading [Syn / Hyp]
- [Syn] The registered test does not confirm, on new data, that NEU-A lowers delegation. The S1 finding of #66 ([why-stop.md](why-stop.md) §2) was descriptive; it is not repeated here.
- [obs] On these datasets B1' already ends without a completed sub-call in 67 of 80 runs (S1: 73 of 160). Delegation flips are rarer than on S1 (NEU-A: 17 of 80 pairs; S1: 74 of 160).
- [Hyp] The high base rate leaves less room for a rise. The test could therefore detect a rise in no-delegation runs less easily than on S1. This is not computed.
- [obs] NEU-B moved delegation the other way (more runs with a sub-call), mostly in multinli. This is descriptive and has no test. The direction of the change therefore depended on the wording of the neutral text and on the dataset.
- [Hyp] Prompt changes move delegation, but not in a direction fixed by the kind of text. This fits finding (b) of the paper's discussion (sensitivity to added text). It is not a test of it.

## Limits
- **Data differ from S1** (data option (i)): imdb, metaphors and multinli instead of trec_coarse. PS tests the finding on new data; it is not an exact repeat of #66.
- **Two seeds, one model** (Qwen3-4B-Instruct-2507), 40 tasks.
- **NEU-B** is one more wording; two neutral texts do not cover all texts.
- **Determinism** is checked on 4 runs only (4 / 4 identical).
- **No DATE task** was drawn, so the scorer's DATE handling is not used. The scores are descriptive only. Whether the scorer equals that of the OOLONG authors is [Unv].

## Deviations
- **Data** (before registration): the first order asked for 40 unused trec_coarse 16K tasks chosen as S1 was chosen. At most 10 exist, so the project lead chose option (i) (LOG.md 2026-12-30; [docs/ps.md](../docs/ps.md), "Data").
- **Three amendments to the selection tool `tools/ps_prepare.py`**, all made before the draw. The selection steps did not change (LOG.md 2026-12-30):
  1. 19:32:58 +07, before any run: the unused check also tests every file and folder name, because run ids name trajectory folders (sha256 `f252cba2…`).
  2. 23:21:43 +07: the content scan became a fixed-string pre-filter followed by the same digit-boundary regex. The first full run was too slow and was stopped before the draw, with no output. The positive controls give the same counts (sha256 `4c388f4c…`).
  3. 23:24:06 +07: a hit must not be adjacent to a digit or a hex letter. Before this, 2 digit runs inside hexadecimal request ids of one vLLM log had blocked the draw. `docs/ps.md` was amended to match (sha256 `71afb435…`).
- **Supplementary counts:** budget p90 and the split by dataset were asked by the project lead's order of 2026-12-31, after the registered analysis. They are not part of the registration. They come from a separate tool (`tools/ps_desc_supp.py`), which reuses the functions of `tools/ps_analysis.py` and decides nothing.
- **Analysis run:** one run, no crash and no re-run. The tool, its definitions, thresholds and inputs were not changed (sha256 before and after: `9b853cd3…`).
