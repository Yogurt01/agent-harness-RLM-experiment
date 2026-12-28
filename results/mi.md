# Missing-information plan (arm MI; NEU control) — main part result (2026-12-28)

**Result: STOP** (registered rule; GO conditions c1, c2 and c5 do not hold). Registration: [docs/mi.md](../docs/mi.md) (`d88e94b`; pilot approved `c7bec67`; pilot VALID `8bb5863`; main part and NEU approved, decision-log 2026-12-24 "MI main + NEUTRAL approved after VALID pilot"). Design: [docs/mi-design.md](../docs/mi-design.md). Analysis: `tools/mi_analysis.py` (sha256 `27af0397…`, committed in `0de47c2`), main mode run once and NEU mode run once (`experiments/rlm-repro/outputs/mi_main_analysis.json`, `outputs/mi_neu_analysis.json`). Under the registration, MI is the last method of this direction; the results are summarised for a findings paper (decision of 2026-12-23).

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (`docs/reading-list.md`).

**Arms.**
- **B1'** (`B1R`): the library prompt in the B1 re-run runner. On S1 these are the stored runs `b1r-s12` and `b1r-s34` (160). On CodeQA and S-NIAH they are the stored B1R runs of the SO kernels (`so-cq-a`, `so-cq-a2`, `so-cq-b`: 76; `so-sniah`: 50).
- **MI** = B1' + `MI_TEXT` at the end of the turn-1 user message (`tools/mi_build.py`).
- **NEU** = B1' + a neutral text of the same length within 5% (descriptive only; does not decide).

## Runs [obs]
| Kernel | Runner sha256 | Bench | Arms | Rows (registered) | Status | GPU-h (kernel time) |
|---|---|---|---|---|---|---|
| `mi-s1-a` | `4b175b2c…` | S1 | MI + B1R | 84 (84) | ok 84 | 1.29 |
| `mi-s1-b` | `e37a9452…` | S1 | MI + B1R | 84 (84) | ok 84 | 1.21 |
| `mi-cq-a` | `d0e38bfb…` | CodeQA | MI + B1R | 40 (40) | ok 40 | 0.80 |
| `mi-cq-b` | `5ebd2d4f…` | CodeQA | MI + B1R | 40 (40) | ok 40 | 0.99 |
| `mi-sniah` | `edb44dad…` | S-NIAH | MI + B1R | 52 (52) | ok 52 | 0.43 |
| `mi-neu-a` | `c4818001…` | S1 | NEU | 80 (80) | ok 79, BadRequestError 1 | 1.65 |
| `mi-neu-b` | `ce416567…` | S1 | NEU | 80 (80) | ok 80 | 1.89 |

- **GPU-h:** MI main part **4.72 h** (16,976 s; estimate point 7.67, high 21.04); NEU **3.54 h** (12,756 s; point 5.41, high 10.82); pilot 1.17 h (quota counter; kernel clock 1.15 h). **MI total 9.43 h.**
- **Ends:** every kernel ended normally below its cap (21,600 s; CodeQA 32,400 s); 0 missing runs, 0 `skipped_budget`, no continuation kernel.
- **Raw output** in `../analysis-raw/mi/<kernel>/`; pulled runner sources in `../analysis-raw/mi/<kernel>-pulled/`. Every pulled source equals the registered sha256 (`EXPECTED` in `tools/mi_build.py`); every `data_versions.json` sha256 flag is true.
- **Per-kernel checks** (LOG.md, 2026-12-25, 2026-12-26, 2026-12-28): 0 duplicate run ids, 0 parse errors, 0 `guard_stop`, 0 `guard_cap_exceeded`, 0 "Traceback" in the kernel logs. Rows with an `error` field: 1 (the NEU row with status BadRequestError; `ended_by` none).

## Completeness and validity (checked before any score) [obs]
- **Pooled count check** (counts only; before the analysis run):

  | Set | Rows | Tasks × seeds | Pairs twice | Pairs without the other arm |
  |---|---|---|---|---|
  | S1 MI | 160 | 40 × 4 | 0 | 0 |
  | S1 NEU | 160 | 40 × 4 | 0 | 0 |
  | S1 B1' (stored) | 160 | 40 × 4 | 0 | 0 |
  | CodeQA MI / B1R (stored) | 76 / 76 | 19 × 4 | 0 / 0 | 0 |
  | S-NIAH MI / B1R (stored) | 50 / 50 | 50 × 1 | 0 / 0 | 0 |
  | Determinism rows (B1R in MI kernels) | 14 | – | – | 14 of 14 with a stored row |

- **INVALID rules** (`docs/mi.md`, main part), from the analysis output:

  | Rule | S1 | CodeQA | S-NIAH | Met? |
  |---|---|---|---|---|
  | 1. MI rows without `mi.inserted` = 1 | 0 | 0 | 0 | not INVALID |
  | 2. status other than ok / timeout > 5% | 0.0 | 0.0 | 0.0 | not INVALID |
  | 4. median offline / live budget in [0.97, 1.03] | 0.9969 | 0.9976 | 0.9968 | not INVALID |
  | 5. determinism ≥ 13 of 14 identical | 14 of 14 (pooled) | | | not INVALID |
  | Stored B1' reproduced (40.329, 38.125, budget 31,436.2 ± 0.5%) | 40.329, 38.125, 31,436.2 | | | reproduced |
  | Run id twice | 0 | | | not INVALID |

  **Complete and not INVALID.** NEU (descriptive): 160 rows, 0 missing, status ok 159 / BadRequestError 1 (0.0063), 0 rows without insertion, median offline / live 0.9975.
- **Trajectories:** all 460 trajectory files of the seven kernels parse as JSON lines and hold at least one iteration record (checked after the analysis run; see Deviations). Every run's budget came from the offline count (no live fallback, no infinite budget).

## Primary test: MI − B1' on S1 [obs]
Measure: ceiling score (official score with partial credit if the run's budget ≤ b* = 74,216 tokens, else 0); per task the sum over 4 seeds; exact two-sided paired sign-flip, 40 tasks.

| | Value |
|---|---|
| MI, ceiling score | 34.572 |
| B1', ceiling score | 36.579 |
| MI − B1' (points) | **−2.0069492561934026** |
| Exact p (two-sided) | **0.7153815208002925** |
| Tasks up / down / tied | 16 / 17 / 7 |

Uncapped (descriptive only): official score MI 36.447, B1' 40.329, MI − B1' −3.88195280620012 points (15 / 20 / 5; p 0.49428450129926205, descriptive); fully correct MI 35.000%, B1' 38.125%.

## Secondary conditions [obs]
| Condition | MI | Comparator | Difference | Detail | Rule | Met? |
|---|---|---|---|---|---|---|
| c3 CodeQA accuracy (MI − B1R) | 32.895 | 35.526 | −2.632 (tool, 3 decimals; = −2 / 76 runs = −2.6315789… points [Syn]) | 95% paired task bootstrap CI −13.16 to 7.89 (descriptive); tasks up / down / tied 3 / 6 / 10 | ≥ −5 | yes |
| c4 S-NIAH accuracy (MI − B1R) | 34.0 | 36.0 | −2.0 | tasks up / down / tied 9 / 10 / 31 (no CI registered) | ≥ −4 | yes |
| c5 mean budget ratio, S1 | 22,595.6 | 31,436.2 | ratio 0.7188 | | ≤ 1.10 | yes |
| c5 mean budget ratio, CodeQA | 31,803.3 | 28,405.8 | ratio **1.1196** | | ≤ 1.10 | **no** |
| c5 mean budget ratio, S-NIAH | 14,258.7 | 18,810.3 | ratio 0.758 | | ≤ 1.10 | yes |

(Tied counts: 19 − 3 − 6 and 50 − 9 − 10 [Syn].)

## Decision [obs]
| Condition | Value | Met? |
|---|---|---|
| c1 p < 0.05 | p = 0.7153815208002925 | no |
| c2 MI − B1' > 0 | −2.0069… points | no |
| c3 CodeQA ≥ −5 points | −2.632 | yes |
| c4 S-NIAH ≥ −4 points | −2.0 | yes |
| c5 budget ratio ≤ 1.10 on S1, CodeQA and S-NIAH | 0.7188, **1.1196**, 0.758 | no (CodeQA) |

**STOP.** GO needs all five conditions; c1, c2 and c5 do not hold. The point estimate is negative and the test does not reject. With an MDE of about 16.1 points (registration), effects smaller than about 16 points are not excluded.

## Descriptive only (no test, no decision) [obs]
Sources: `outputs/mi_main_analysis.json` and `outputs/mi_neu_analysis.json` (registered tool); rows marked † from `outputs/mi_desc_supp.json` (supplementary descriptive script `tools/mi_desc_supp.py`, not registered; see Deviations).

### NEU on S1
| Comparison | Ceiling score: difference (points) | up / down / tied | p (descriptive) | Uncapped difference | up / down / tied |
|---|---|---|---|---|---|
| NEU − B1' | −6.513308748477425 | 9 / 24 / 7 | 0.07458017184399068 | −7.131765905896646 | 12 / 22 / 6 |
| MI − NEU | +4.506359492284022 | 18 / 14 / 8 | 0.3454903825186193 | +3.249813099696526 | 17 / 17 / 6 |

NEU ceiling score 30.066, uncapped 33.198. Budget ratio NEU / B1' 0.9326; MI / NEU 0.7707. These p values decide nothing (NEU is descriptive in the registration).

### Per arm and benchmark
| | S1 MI | S1 NEU | S1 B1' | CodeQA MI | CodeQA B1R | S-NIAH MI | S-NIAH B1R |
|---|---|---|---|---|---|---|---|
| Runs | 160 | 160 | 160 | 76 | 76 | 50 | 50 |
| Plan written (turn-1 rule of `docs/mi.md`) | 160 (100%) | 71 (44.4%) | 33 (20.6%) † | 56 (73.7%) | 0 † | **1 of 50 (2.0%)** | 0 † |
| Runs without a completed sub-call (offline count) | 122 / 160 | 89 / 160 | 73 / 160 | 43 / 76 | 16 / 76 | 17 / 50 | 21 / 50 |
| Sub-calls per run, mean | 26.44 | 53.81 | 87.42 | 1.20 | 2.16 | 2.56 | 4.48 |
| Default answers (`ended_by` default_answer) † | 9 | 9 | 9 | 7 | 4 | 0 | 0 |
| Budget mean (tokens) | 22,595.6 | 29,318.5 | 31,436.2 | 31,803.3 | 28,405.8 | 14,258.7 | 18,810.3 |
| Budget median | 12,665.0 | 13,577.0 | 14,641.0 | 21,328.5 | 18,702.5 | 9,489.5 | 11,411.0 |
| Budget p90 † | 58,444 | 75,462 | 74,216 | 76,434 | 85,759 | 32,472 | 51,651 |
| Runs above b* = 74,216 † | 8 (5.0%) | 17 (10.6%) | 15 (9.4%) | 8 (10.5%) | 9 (11.8%) | 0 | 1 (2.0%) |
| Wall time per run, mean (s) | 49.2 | 76.8 | 83.3 | 72.3 | 65.2 | 25.2 | 32.9 |
| Coverage v2.1 at the end, mean / median | 0.1455 / 0.0459 | not computed | 0.2941 / 0.0485 | 0.0526 / 0.0113 | 0.1107 / 0.0056 | 0.1139 / 0.0074 | 0.2041 / 0.0185 |
| Coverage v2.1 at the first answer, mean / median (runs) | 0.147 / 0.0459 (151) | not computed | 0.2917 / 0.0485 (151) | 0.0554 / 0.0123 (69) | 0.093 / 0.0056 (72) | 0.1139 / 0.0074 (50) | 0.2041 / 0.0185 (50) |

- Wall-time ratio MI / comparator: S1 0.5906, CodeQA 1.1089, S-NIAH 0.766.
- † B1' p90 equals b* (74,216), as registered; the plan rule applied to comparator runs is descriptive only (the registration defines compliance for MI).
- The NEU mode of the tool does not compute coverage v2.1 [OQ].

**S-NIAH read with plan compliance [Syn]:** on S-NIAH only 1 of 50 MI runs wrote a plan under the registered rule (S1 160 of 160, CodeQA 56 of 76). The S-NIAH no-harm result (MI 34.0, B1R 36.0, −2.0) therefore measures the inserted text with the planning step almost never carried out. It is not evidence about the effect of a written plan on S-NIAH. Why the root did not write a plan there is not examined [OQ].

### Delegation discordance (runs with ≥ 1 completed sub-call)
| Pairs | Both | Neither | Only comparator | Only arm |
|---|---|---|---|---|
| S1 MI vs B1' (160) | 24 | 59 | 63 | 14 |
| S1 NEU vs B1' (160) | 42 | 44 | 45 | 29 |
| CodeQA MI vs B1R (76) | 26 | 9 | 34 | 7 |
| S-NIAH MI vs B1R (50) | 19 | 7 | 10 | 14 |

S1 ceiling score per run, MI vs B1': up 45, down 54, tied 61.

### Ceiling-score curve on S1 (data; budget caps at B1''s p50 / p75 / p90 / max / none)
| Cap (tokens) | MI | NEU | B1' |
|---|---|---|---|
| p50 14,641 | 22.458 | 21.391 | 23.567 |
| p75 43,165 | 33.312 | 29.440 | 32.183 |
| p90 74,216 (b*) | 34.572 | 30.066 | 36.579 |
| max 203,990 | 36.447 | 32.573 | 40.329 |
| none | 36.447 | 33.198 | 40.329 |

### Sub-call errors by type † (exception records summed over `count`, all places; runs with ≥ 1 record)
| | BadRequestError | AttributeError | Other | Failed sub-calls (runs) |
|---|---|---|---|---|
| S1 MI | 0 | 0 | 0 | 0 (0) |
| S1 NEU | 0 | 2 (1 run) | ValueError 82 (2 runs) | 81 (2) |
| S1 B1' | 0 | 1 (1 run) | ValueError 20 (1 run) | 20 (1) |
| CodeQA MI | 16 (3 runs) | 1 (1 run) | 0 | 10 (3) |
| CodeQA B1R | 19 (3 runs) | 0 | 0 | 13 (3) |
| S-NIAH MI | 0 | 0 | 0 | 0 (0) |
| S-NIAH B1R | 0 | 0 | 0 | 0 (0) |

One failed sub-call can leave records at more than one place (client and handler), so records exceed failed sub-calls. All rows with sub-call errors have status ok, except the one NEU row with status BadRequestError (a root-level error).

### Stage diagnosis on S1 † (`cg_analysis.diag_s1`, definitions unchanged; 144 of 160 runs per arm diagnosable)
| | MI | NEU | B1' |
|---|---|---|---|
| Runs without a completed sub-call, of 144 (all never wrote one) | 106 (73.6%) | 74 (51.4%) | 58 (40.3%) |
| Mean line coverage by sub-call prompts | 0.2025 | 0.3563 | 0.4537 |
| W0 runs (share; correct, accuracy) | 66 (45.8%; 17, 25.8%) | 61 (42.4%; 17, 27.9%) | 45 (31.2%; 12, 26.7%) |
| W1 | 45 (31.2%; 21, 46.7%) | 23 (16.0%; 8, 34.8%) | 24 (16.7%; 12, 50.0%) |
| W2 | 5 (3.5%; 2, 40.0%) | 12 (8.3%; 2, 16.7%) | 13 (9.0%; 6, 46.2%) |
| W3 | 28 (19.4%; 9, 32.1%) | 48 (33.3%; 10, 20.8%) | 62 (43.1%; 17, 27.4%) |
| Primary stage of wrong runs: D / P / H / A / unknown | 73 / 15 / 2 / 0 / 5 | 66 / 30 / 1 / 2 / 8 | 48 / 39 / 0 / 1 / 9 |

H flags (runs; correct / wrong):

| Flag | MI | NEU | B1' |
|---|---|---|---|
| H_answer_ne_code | 1 / 33 | 2 / 27 | 7 / 28 |
| H_plan_as_answer | 1 / 3 | 1 / 5 | 3 / 3 |
| H_repeat_phase | 1 / 2 | 2 / 6 | 1 / 5 |
| H_default_answer | 2 / 7 | 1 / 8 | 5 / 4 |
| H_out_of_turns | 2 / 7 | 1 / 8 | 5 / 4 |
| H_truncated | 0 / 1 | 0 / 3 | 0 / 1 |

The B1' column reproduces [b1r-rerun.md](b1r-rerun.md) ("Stage diagnosis, S1") exactly.

**Reading [Syn]:** every S1 MI run wrote a plan, yet MI roots delegated less than B1' (122 vs 73 of 160 runs without a completed sub-call; 63 pairs where only B1' delegated, 14 where only MI did). They also used fewer tokens (ratio 0.7188) and scored lower on both measures. NEU, a text of the same length without instructions, also lowered delegation and the score. So the added text itself may change behaviour, apart from its content [Hyp]. None of this is tested.

## Deviations and notes [obs]
1. **Two invocations of the analysis tool.** The tool has two registered parts: the main mode (the test) and the NEU mode (descriptive). Each ran exactly once with `MAIN_RUN = True`, as the registration ("Run: once per part") and the tool's comment ("the single analysis run of the main part, then of the NEU part") provide. `MAIN_RUN` was reset to False afterwards (sha256 again `27af0397…`). Main mode 14:21:38–14:22:47 +07, exit 0, peak resident memory 4.69 GB. NEU mode 14:22:56–14:23:24 +07, exit 0, 0.95 GB. No crash, no re-run. The project lead's order said "exactly once"; running NEU in its own mode is recorded here so that it can be checked.
2. **Trajectory check after the analysis.** HANDOFF §11 asks for the trajectory parse check before any analysis. For `mi-neu-a` and `mi-neu-b` it was run after the two analysis invocations. All 460 files of the seven kernels passed. Before the runs, the indirect sign was that every budget came from the offline count.
3. **Supplementary descriptive script** `tools/mi_desc_supp.py` (not registered; no test, no decision). It uses only the pinned modules (`mi_budget.py` via `mi_analysis.run_info`, `cg_analysis.diag_s1` with its own output scan, `b1r_analysis.diag_view`). It covers what the order asked for and the tool does not give: p90 and the share above b*, default answers, sub-call errors by type, the plan rule on comparator runs, and W0–W3 / H flags. Cross-checks: B1' p90 = 74,216 = b*; the B1' stage diagnosis equals `results/b1r-rerun.md`.
4. **CodeQA difference** is rounded to 3 decimals by the tool (`cq` block); the unrounded value follows from the counts (25 and 27 correct of 76 runs) [Syn].
5. **One NEU run failed at the root** (status BadRequestError; `mi-neu-a`). The tool keeps it as a row (NEU is descriptive; rule 2 applies to MI runs and its NEU share is 0.0063).

## Limits (from the registration)
- **Coverage v2.1 is not independently validated on real runs.** Its threshold (20 marked characters) was chosen after R2 of v2.0 was seen on the same 38 runs; only the new synthetic set is independent ([coverage-metric-v2.md](../docs/coverage-metric-v2.md)). Coverage is descriptive here.
- **Only large effects can be detected.** The MDE is about 16.1 points; a null result does not exclude smaller effects.
- **The comparators are stored runs.** B1' on S1 and B1R on CodeQA and S-NIAH come from kernels already run (S1: `b1r-s12`, `b1r-s34`; CodeQA and S-NIAH: the SO kernels). Same-prompt reruns showed 0 of 236 pairs discordant in delegation ([so-delegation.md](so-delegation.md)); on CodeQA, responses were identical in 76 of 76 pairs ([coverage-v2.md](coverage-v2.md)). One earlier determinism sample failed (`cb-main`, 2026-11-24). Here the determinism sample was 14 of 14 identical.
- One model, small task sets; the MDE is about 16 points.
- One fixed text: a null result does not exclude other wordings. A positive result could have been the effect of any text there (NEU is descriptive and does not decide).
- The ceiling b* and the 1.10 margin are choices fixed before any MI run; the curve is reported above.
- The stored comparators assume deterministic serving; the determinism sample checks this.
