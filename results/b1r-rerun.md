# B1 re-run on S1 (B1') — result (2026-12-17)

**Result: CONFIRMED** (registered rule: p < 0.05 and B2 − B1' < 0). Registration: [docs/b1-rerun.md](../docs/b1-rerun.md) (`3559288`, approved `deeca1e`). Analysis: `tools/b1r_analysis.py`, run once. Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by `tools/b1r_analysis.py` (output `experiments/rlm-repro/outputs/b1r_analysis.json`) unless another source is named.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

**Arms.** B1' = the library's prompt (`RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM`, metadata sentence kept) in the `cg-b2-oolong` runner (new, 160 runs). B2 = the coverage gate's stored arm (paper prompt 1d, adapted; same runner; kernel `cg-b2-oolong`, 2026-12-15). B1 = the stored B1 S1 runs from the older runner without the deadline guard (other sessions; drift only) [Src: registration, Arms].

## Runs [obs]
| Kernel (version 1) | Runner sha256 | Rows | Status | Ended by answer / default | Guard stops | Kernel time | GPU-h (quota) |
|---|---|---|---|---|---|---|---|
| `bnnguynhu/rlm-b1r-s12` (seeds 1–2) | `20dd9d2b…` | 80 of 80 | ok 80 | 76 / 4 | 0 | 6,994.6 s (start-up 212.3 + worker 6,782.3) | 1.95 |
| `bnnguynhu/rlm-b1r-s34` (seeds 3–4) | `6d1df861…` | 80 of 80 | ok 80 | 75 / 5 | 0 | 6,784.8 s (start-up 228.8 + worker 6,556.0) | 1.89 |

- Validity checks before the analysis (counts only; `experiments/rlm-repro/LOG.md`, 2026-12-16 and 2026-12-17): runner sha256 of the version that ran (`kernels pull`) = registered; all rows and trajectory files valid JSON; 0 duplicate run ids; 0 rows with an error field; 0 tracebacks in kernel and worker logs; both workers ended after their last run, below the 9,000 s cap (8,487.7 s and 8,471.2 s left at the worker start). Merge of the two folders: 160 rows, 160 distinct run ids, 0 missing task–seed pairs. Raw output in `../analysis-raw/b1r-s12/` and `../analysis-raw/b1r-s34/` (not committed; the registration's file list named `../analysis-raw/b1r/s12/` and `.../s34/`; only the folder names differ).
- GPU-h: **3.84 in all** (quota differences; registered estimate point 3.98, high 7.52, upper 41.46).
- Analysis: `tools/b1r_analysis.py` committed with `RUN = False` (sha256 `da971055…`, `3559288`); run version differs only in `RUN = True` (sha256 `b94343b3b90c44bd61aac757ba707c18a3d0872f3d64d5b4c9d432acc2ad46cd`); run once 2026-12-17 13:39:08–13:39:29 +07, exit 0, empty stderr, no rerun. Reproduction before the test: B1 official 40.330 / fully correct 38.125, B2 25.364 / 23.750 — passed. Missing B1' runs: 0 per seed.

## The single test: official OOLONG score (partial credit), S1, 40 tasks × 4 seeds [obs]
| Arm | Official mean |
|---|---|
| B1' (new) | 40.329 |
| B2 (stored) | 25.364 |

| Test | Mean difference (points, unrounded) | Tasks up / down / tied | p (exact two-sided paired sign-flip, 40 tasks) | Label |
|---|---|---|---|---|
| **B2 − B1'** | **−14.965157416177375** | 13 / 21 / 6 | **0.008455977425910532** | **CONFIRMED** |

- Up = B2 above B1' on a task. Per-task differences (task codes S01–S40) are in `outputs/b1r_analysis.json` (`per_task_D_B2_minus_B1R`, rounded to 6 decimals). One difference is nonzero but below 5 × 10⁻⁷ (2.8 × 10⁻⁸) and shows as 0.0 there; it counts as down in the table above [obs] (exact recount from the stored rows).
- For reference, the coverage gate's T2 (B2 − B1, B1 from the older runner): −14.965906952882497 points, 14 / 22 / 4, p 0.009416034416062757 ([coverage-gate.md](coverage-gate.md)) [Src].

## Descriptive (registered; no test, no decision) [obs]
### Fully correct share
| | B1' | B2 | B1 (older runner) |
|---|---|---|---|
| Fully correct | 38.125% (61 / 160) | 23.750% (38 / 160) | 38.125% (61 / 160) |

B2 − B1' on fully correct: −14.375 points, tasks up / down / tied 7 / 15 / 18, exact p 0.01551198959350586 (descriptive).

### Stage diagnosis, S1 (`cg_analysis.diag_s1`, definitions unchanged)
144 of 160 runs per arm diagnosable (16 not diagnosable, 0 without trajectory). The shares "of 160" count the same runs over all 160; the 16 runs that are not diagnosable are not classified.

| | B1' | B2 | B1 (older runner) |
|---|---|---|---|
| Runs without a completed sub-call, of 144 | 58 (40.3%) | 108 (75.0%) | 58 (40.3%) |
| … of 160 | 58 (36.2%) | 108 (67.5%) | 58 (36.2%) |
| Runs that never wrote a sub-call, of 144 | 58 (40.3%) | 105 (72.9%) | 58 (40.3%) |
| … of 160 | 58 (36.2%) | 105 (65.6%) | 58 (36.2%) |
| Other causes (written, not attempted / failed / abandoned) | 0 / 0 / 0 | 3 / 0 / 0 | 0 / 0 / 0 |
| Mean line coverage by sub-call prompts | 0.4537 | 0.2178 | 0.4541 |
| W0 runs (share; correct, accuracy) | 45 (31.2%; 12, 26.7%) | 68 (47.2%; 13, 19.1%) | 45 (31.2%; 12, 26.7%) |
| W1 | 24 (16.7%; 12, 50.0%) | 42 (29.2%; 12, 28.6%) | 24 (16.7%; 12, 50.0%) |
| W2 | 13 (9.0%; 6, 46.2%) | 4 (2.8%; 1, 25.0%) | 13 (9.0%; 5, 38.5%) |
| W3 | 62 (43.1%; 17, 27.4%) | 30 (20.8%; 8, 26.7%) | 62 (43.1%; 18, 29.0%) |
| Primary stage of wrong runs: D / P / H / A / unknown | 48 / 39 / 0 / 1 / 9 | 87 / 11 / 2 / 1 / 9 | 48 / 40 / 0 / 1 / 8 |

(The fraction 58 / 160 is 36.25%, shown as 36.2%.)

H flags (runs; correct / wrong):

| Flag | B1' | B2 | B1 (older runner) |
|---|---|---|---|
| H_answer_ne_code | 7 / 28 | 1 / 20 | 6 / 30 |
| H_plan_as_answer | 3 / 3 | 0 / 2 | 3 / 3 |
| H_repeat_phase | 1 / 5 | 0 / 2 | 2 / 4 |
| H_default_answer | 5 / 4 | 0 / 5 | 5 / 4 |
| H_out_of_turns | 5 / 4 | 0 / 5 | 5 / 4 |
| H_truncated | 0 / 1 | 0 / 0 | 1 / 1 |

### Drift B1' − B1 (descriptive, no p)
| | Value |
|---|---|
| Official mean | 40.329 vs 40.330: **−0.0007495367051225162** points |
| Tasks up / down / tied | 4 / 3 / 33 |
| Fully correct | 38.125 vs 38.125: 0.0 points |

- Three of the seven nonzero per-task differences are below 5 × 10⁻⁷ (largest 1.1 × 10⁻⁸) [obs] (exact recount from the stored rows).
- B1' and B1 differ in runner, session and the deadline guard; the drift mixes these with sampling variation (registration, Descriptive) [Src].

### Runs and cost
| | B1' | B2 | B1 (older runner) |
|---|---|---|---|
| Status | ok 160 | ok 160 | ok 160 |
| Ended by answer / default | 151 / 9 | 155 / 5 | 151 / 9 |
| Guard stops | 0 | 0 | 0 |
| Sub-calls attempted / completed / failed | 14,008 / 13,988 / 20 | 365 / 365 / 0 | 15,191 / 15,171 / 20 |
| Tokens in / out, total | 2,077,193 / 717,294 | 2,136,026 / 287,836 | 2,067,739 / 762,720 |
| Tokens in / out, sub-calls | 1,201,643 / 1,152,101 | 288,976 / 71,865 | 1,191,347 / 1,174,180 |
| Runs where root is not separable | 53 | 0 | 53 |
| Wall time sum / mean / median / max (s) | 13,331.8 / 83.3 / 45.9 / 837.3 | 10,187.0 / 63.7 / 37.2 / 456.5 | 13,867.3 / 86.7 / 47.2 / 866.9 |
| Timeouts | 0 | 0 | 0 |

Root tokens are not reported for B1' and B1: the root is not separable in 53 runs of each, and the tool's root output figure (total minus sub-calls) is negative (−434,807 and −411,460) [obs].

## Limits
- B2 and B1' ran in two different batches (B2 2026-12-15, B1' 2026-12-16 to 2026-12-17), in different Kaggle sessions, on the same runner; serving is not bit-reproducible across sessions [Hyp], so session-to-session variation is part of B2 − B1'.
- One benchmark (S1 16K) and one model (Qwen3-4B-Instruct-2507); no CodeQA arm.
- 40 tasks, from 2 distinct context windows; p-values over tasks overstate the evidence about new contexts.
- The prompt difference is a bundle (system prompt, `orchestrator` addendum and the metadata sentence change together); the test cannot separate them.
- The drift B1' − B1 is descriptive; it mixes runner, session, guard and sampling differences.
- The stage-diagnosis descriptives use the existing definitions; their validation (oracle repair, error injection) was done on other runs ([stage-diagnosis-d1.md](stage-diagnosis-d1.md)).

## Files
`experiments/rlm-repro/outputs/b1r_analysis.json` (sha256 `0b8aaae10a3ac8c02544270dc9ddc3372acd40aa5aa22bdd2e7d543056995a6c`), `.exit`, `.stderr`, `.when`; `experiments/rlm-repro/tools/b1r_analysis.py` (run version, `RUN = True`; `tools/test_b1r.py` A1, which expects `RUN = False` to exit 3, now fails on this file state by design).
