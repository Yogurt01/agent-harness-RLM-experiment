# Map-extract pilot — result (2026-12-16)

**Decision: STOP** (registered rule; ME − B1 on the S1 official score is +2.91 points, below +5). PILOT, descriptive, run once; no p-value. Registration: [docs/map-extract-pilot.md](../docs/map-extract-pilot.md) (`15ceba1`, approved `6a1f986`). Analysis: `tools/me_analysis.py`, run once. Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by `tools/me_analysis.py` (output `experiments/rlm-repro/outputs/me_analysis.json`) unless another tool is named.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Runs [obs]
| Kernel (version 1) | Rows | Status | Ended by answer / default | Guard stops | Kernel time | GPU-h (estimate: point / high) |
|---|---|---|---|---|---|---|
| `bnnguynhu/rlm-me-oolong-s1` | 40 of 40 | ok 40 | 38 / 2 | 0 | 4,765.4 s | 1.32 (1.15 / 2.68) |
| `bnnguynhu/rlm-me-codeqa-s1` | 19 of 19 | ok 19 | 16 / 3 | 0 | 2,149.2 s | 0.60 (0.79 / 2.29) |

- Validity checks before the analysis (counts only; `experiments/rlm-repro/LOG.md`, 2026-12-16): all rows, trajectory lines and `map_extract` files valid JSON; run ids = the registered ids (arm ME, depth 1, seed 1); pinned data matched in both kernels; 0 guard pokes or stops, 0 root runs over 900 s; 0 model errors; both kernels ended after their last run, well below the caps (14,400 s, 12,600 s). Raw output in `../analysis-raw/me/` (not committed).
- Quota: 20.20 h used before the push, 22.13 h after (1.93 GPU-h); 7.87 h left until 2026-12-19.
- Analysis: `tools/me_analysis.py` committed with `RUN = False` (sha256 `3f9e4cd0…`, `15ceba1`); run version differs only in `RUN = True` (sha256 `d8b4edd36c06c265bd7e9c1dcecee2270da41c2578b807fb17e1fda64e6bf05a`); run once 2026-12-16 02:36:55–02:37:14 +07, exit 0, empty stderr, no rerun. Reproduction of B1 seed 1 before the comparison: S1 official 39.590, fully correct 37.5 (15 / 40), CodeQA 31.58% (6 / 19) — passed. Missing runs: 0 (ME S1), 0 (ME CodeQA).

## Decision (registered rule) [obs]
| Condition | Value | Holds? |
|---|---|---|
| ME − B1, S1 official score ≥ +5 points | +2.9139919279951343 | **no** |
| ME − B1, CodeQA accuracy ≥ −5 points | +5.26 | yes |
| **Decision** | | **STOP** |

## S1 16K (40 tasks × seed 1) [obs]
| Arm | Official mean | Fully correct |
|---|---|---|
| B1 seed 1 (stored) | 39.590 | 37.5% (15 / 40) |
| ME | 42.504 | 42.5% (17 / 40) |
| ME − B1 | +2.914 | +5.0 |

| Count of tasks | Up | Down | Tied |
|---|---|---|---|
| Official score, `me_analysis.py` (differences rounded to 6 decimals) | 8 | 8 | 24 |
| Official score, \|difference\| ≥ 0.01 (`tools/me_bykind.py`) | 5 | 4 | 31 (22 exactly 0; 9 below 0.01) |
| Fully correct (`tools/me_bykind.py`) | 5 | 3 | 32 |

Per-task differences (codes S01–S40): `outputs/me_analysis.json` (`per_task_diff_s1`).

### By question type (`subcall_repeat_analysis.scope_rule` kinds; `tools/me_bykind.py`, supplementary, written and run once after the registered analysis) [obs]
| Kind | Tasks | B1 official | ME official | B1 fully correct | ME fully correct | Up / down / tied (official) |
|---|---|---|---|---|---|---|
| argmax | 1 | 0.00 | 0.00 | 0.00 | 0.00 | 0 / 0 / 1 |
| argmin | 2 | 100.00 | 100.00 | 100.00 | 100.00 | 0 / 0 / 2 |
| compare_two | 21 | 42.86 | 52.38 | 42.86 | 52.38 | 4 / 2 / 15 |
| count_one | 12 | 6.97 | 8.35 | 0.00 | 8.33 | 6 / 5 / 1 |
| label_independent | 4 | 100.00 | 75.00 | 100.00 | 75.00 | 0 / 1 / 3 |

The by-kind table was not in the registration's descriptive list; the order of 2026-12-16 asked for it. The weighted means of the rows equal the overall means (ME 42.50, B1 39.59).

## CodeQA (19 tasks × seed 1) [obs]
| Arm | Accuracy (official reading) |
|---|---|
| B1 seed 1 (stored, `results/codeqa-d1.md`) | 31.58% (6 / 19) |
| ME | 36.84% (7 / 19) |
| ME − B1 | +5.26 points |

Tasks up / down / tied: 3 / 2 / 14.

## Descriptive (registered; no test) [obs]
### Use of `evidence` by the root
| | ME S1 | ME CodeQA |
|---|---|---|
| Runs whose root code names `evidence` | 24 / 40 (60.0%) | 16 / 19 (84.2%) |
| Runs with `evidence` set and the sentence added | 40 / 40 | 19 / 19 |

### Stage diagnosis, S1 (`tools/stage_diagnosis.py` + `tools/stage_followup1.py`, definitions unchanged)
36 of 40 runs per arm diagnosable (4 not diagnosable, 0 without trajectory); tool and registered scoring disagree on 1 run per arm (registered correct, tool wrong).

| | B1 seed 1 | ME |
|---|---|---|
| Correct / wrong (diagnosed runs) | 11 / 25 | 14 / 22 |
| W0 runs (correct) | 13 (3) | 26 (9) |
| W1 runs (correct) | 5 (2) | 6 (2) |
| W2 runs (correct) | 2 (2) | 0 (0) |
| W3 runs (correct) | 16 (4) | 4 (3) |
| Runs without a root sub-call (share of 36), all "never written" | 14 (38.9%) | 29 (80.6%) |
| … correct | 4 | 10 |
| Line coverage by root sub-call prompts (mean) | 0.4714 | 0.1111 |
| Primary stage of wrong runs: D / P / H / A / unknown | 14 / 10 / 0 / 0 / 1 | 20 / 1 / 1 / 0 / 0 |
| Wrong runs, counterfactual `d_cf` (gold aggregation over the in-scope lines read by root sub-calls): none read / right / wrong | 10 / 15 / 0 | 17 / 5 / 0 |
| … lines read including stdout (`d_cf_with_stdout`): none / right / wrong | 1 / 16 / 8 | 0 / 7 / 15 |

The diagnosis measures the **root's** own reading (root sub-calls and shown output); the extraction step read every part of every context (full coverage in 40 / 40 S1 and 19 / 19 CodeQA runs) and is not counted here.

H flags (runs; correct + wrong):

| Flag | B1 seed 1 | ME |
|---|---|---|
| H_answer_typed | 20 | 14 |
| H_answer_ne_code | 9 | 15 |
| H_default_answer | 1 | 2 |
| H_out_of_turns | 1 | 2 |
| H_plan_as_answer | 1 | 0 |
| H_repeat_phase | 0 | 0 |
| H_truncated | 0 | 1 |
| H_answer_dict_misuse | 0 | 0 |
| H_final_misuse / H_final_var_misuse | 0 / 0 | 0 / 0 |

Per-kind and per-coverage-group tables, P / S / A / D flags: `outputs/me_analysis.json` (`diagnosis`).

### Stage diagnosis, CodeQA (`tools/cqd1_analysis.diag_run`, definitions unchanged)
| | B1 seed 1 | ME |
|---|---|---|
| Runs diagnosed | 19 | 19 |
| W0 / W1 / W2 / W3 | 14 / 2 / 3 / 0 | 19 / 0 / 0 / 0 |
| Never wrote a root sub-call | 4 (21.1%) | 18 (94.7%) |
| Character coverage, root sub-call prompts (mean) | 0.0637 | 0.0000 |
| Character coverage, with shown output (mean) | 0.0941 | 0.0495 |
| Runs whose code scans the whole context (`scan`) | 3 | 0 |
| H_default_answer / H_out_of_turns / H_timeout | 1 / 1 / 0 | 3 / 3 / 0 |
| H_plan_as_answer / H_truncated / H_answer_ne_code / H_repeat_phase | 0 / 3 / 0 / 1 | 0 / 6 / 2 / 0 |

### Extraction step (ME only)
| | ME S1 | ME CodeQA |
|---|---|---|
| Parts (per run) | 80 (2 in every run) | 168 (3–22) |
| Largest part (tokens); parts over 12,000 | 11,996; 0 | 12,000; 0 |
| Counting errors; runs with full coverage | 0; 40 / 40 | 0; 19 / 19 |
| Requests / ok / NONE replies | 80 / 80 / 0 | 168 / 168 / 72 (42.9%) |
| Errors; prompts over the model length | 0; 0 | 0; 0 |
| Replies cut at 1,024 tokens (`finish_length`) | **65 / 80 (81.3%)** | 3 / 168 |
| Parts skipped by the 600 s budget | 0 | 0 |
| Tokens in / out | 575,582 / 72,902 | 1,950,150 / 11,051 |
| Seconds per run: mean / max; sum | 48.8 / 52.9; 1,952.2 | 57.4 / 123.3; 1,090.9 |

### Cost per arm (whole run)
| | B1 S1 | ME S1 | B1 CodeQA | ME CodeQA |
|---|---|---|---|---|
| Extraction requests | – | 80 | – | 168 |
| Root sub-calls attempted / completed / failed | 2,135 / 2,135 / 0 | 490 / 490 / 0 | 37 / 34 / 3 | 1 / 1 / 0 |
| Runs without a root sub-call (all 40 / 19 runs) | 18 | 33 | 4 | 18 |
| Tokens in / out, root + sub-calls | 462,193 / 117,760 | 838,434 / 82,092 | 129,802 / 15,492 | 425,115 / 19,147 |
| Tokens in / out, including extraction | 462,193 / 117,760 | 1,414,016 / 154,994 | 129,802 / 15,492 | 2,375,265 / 30,198 |
| Root wall time sum / mean / median / max (s) | 3,332.5 / 83.3 / 47.0 / 394.0 | 2,556.7 / 63.9 / 44.8 / 315.3 | 1,133.5 / 59.7 / 44.4 / 152.7 | 809.4 / 42.6 / 29.5 / 130.1 |
| Root wall time + extraction (s) | 3,332.5 | 4,508.9 | 1,133.5 | 1,900.3 |
| Timeouts | 0 | 0 | 0 | 0 |

- B1 S1 root / sub-call token split [obs, Unv]: the tool marks 12 B1 S1 runs (ME S1: 4) as "root not separable"; for B1 S1 it gives sub-call tokens out 162,149 above the total 117,760 (root out −44,389). Only the totals are shown; the split is not used.

## Limits (from the registration)
- One seed: a pilot, not a test. On S1 one task changing by a full point is 2.5 points; on CodeQA one task is 5.26 points; seed-to-seed differences of B1 alone are of this size.
- B1 is from other sessions and (S1) another runner without the deadline guard; ME − B1 is harness step + session (+ guard on S1).
- The 40 S1 tasks come from 2 distinct context windows.
- ME spends more model time than B1 (extraction outside the root's 900 s).
- The extraction replies are not checked against the gold; their quality is not measured. 65 of 80 S1 replies hit the 1,024-token limit [obs].

## Files
`experiments/rlm-repro/outputs/me_analysis.json` (sha256 `a007f81f1d58a6c39af51b4b606d3869d6f5a6567799023e1497272bd29a9e32`), `.exit`, `.stderr`, `.when`; `experiments/rlm-repro/tools/me_analysis.py` (run version, `RUN = True`); `experiments/rlm-repro/tools/me_bykind.py` and `experiments/rlm-repro/outputs/me_bykind.json` (sha256 `3cf6f789fa09895dc7b3ef03257ae93ffa875dfc6014051c6ef52c8de7f5aafb`; supplementary).
