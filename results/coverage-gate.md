# Coverage gate — result (2026-12-15)

**Decision: STOP** (registered rule; condition c1 failed). Registration: [docs/coverage-gate.md](../docs/coverage-gate.md) (`3d3e3a9`, revision 1 `e24ee87`, approved `66be7f2`). Analysis: `tools/cg_analysis.py`, run once. Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by `tools/cg_analysis.py` (output `experiments/rlm-repro/outputs/cg_analysis.json`) unless another tool is named.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Runs [obs]
| Kernel (version 1) | Rows | Status | Ended by answer / default | Guard stops | Gate | Kernel time | 
|---|---|---|---|---|---|---|
| `bnnguynhu/rlm-cg-b2-oolong` | 160 of 160 | ok 160 | 155 / 5 | 0 | 0 events (passive) | 10,411.5 s |
| `bnnguynhu/rlm-cg-cf-oolong` | 160 of 160 | ok 158, timeout 2 | 146 / 14 | 2 (poke) | 147 runs prompted, 291 prompts, 0 errors | 21,820.0 s |
| `bnnguynhu/rlm-cg-b2-codeqa` | 76 of 76 | ok 76 | 69 / 7 | 0 | 0 events (passive) | 13,917.5 s |
| `bnnguynhu/rlm-cg-cf-codeqa` | 76 of 76 | ok 74, timeout 2 | 54 / 22 | 2 (poke) | 33 runs prompted, 52 prompts, 0 errors | 21,156.0 s |

- Validity checks before the analysis (counts only; `experiments/rlm-repro/LOG.md`, 2026-12-15): all rows and trajectory lines valid JSON; run ids = the registered ids; pinned data matched in every kernel; 0 hard stops, 0 worker restarts, sub-call cap never reached; every kernel ended after its last run, below the 39,600 s budget (no `skipped_budget` row). Raw output in `../analysis-raw/cg/` (not committed).
- GPU-h (quota): CodeQA kernels 9.74, S1 kernels 8.96, **18.70 in all** (registered estimate for the four: point 10.7, high 20.5, upper 44.0).
- The two S1 kernels were pushed without `--timeout 39600` (deviation, LOG 2026-12-15); both ended well below 39,600 s, so the run is unaffected.
- Analysis: `tools/cg_analysis.py` committed with `RUN = False` (sha256 `336b2524…`, `e24ee87`); run version differs only in `RUN = True` (sha256 `bc88397d7a5713df50d1f4897c325a24eb2665f4b9818d120251ea0dff4800b6`); run once 2026-12-15 23:55:31–23:57:38 +07, exit 0, empty stderr, no rerun. Reproduction before any test: B1 S1 official 40.330, fully correct 38.125 (61 / 160), CodeQA 35.53% (27 / 76) — passed. Missing runs: 0 in each arm.

## Decision (registered rule) [obs]
| Condition | Value | Holds? |
|---|---|---|
| c1: T1 rejected after Holm (α = 0.05) | p1 = 0.2147 (Holm 0.2147) | **no** |
| c2: T1 mean difference > 0 | +3.0825 points | yes |
| c3: CodeQA accuracy CF − B2 ≥ −5 points | +1.32 points | yes |
| **Decision** | | **STOP** |

## Primary measure: official OOLONG score (partial credit), S1, 40 tasks × 4 seeds [obs]
| Arm | Official mean |
|---|---|
| B1 (stored d1) | 40.330 |
| B2 | 25.364 |
| CF | 28.447 |

| Test | Mean difference (points, unrounded) | Tasks up / down / tied | p (raw, exact sign-flip) | p (Holm) | Rejected (Holm) |
|---|---|---|---|---|---|
| **T1: CF − B2** | +3.082529062307596 | 13 / 10 / 17 | 0.21468210220336914 | 0.21468210220336914 | no |
| **T2: B2 − B1** | −14.965906952882497 | 14 / 22 / 4 | 0.009416034416062757 | 0.018832068832125514 | yes |

- Holm p [Syn]: computed from the two raw p-values (T2: 2 × p2; T1: max(2 × p2, p1)); the tool reports the rejections, which agree.
- Per-task differences (task codes S01–S40) are in `outputs/cg_analysis.json` (`per_task_D`, rounded to 6 decimals). Four T1 differences and one T2 difference are nonzero but below 5 × 10⁻⁷ (largest 4.3 × 10⁻⁸) and show as 0.0 or −0.0 there; they count as up or down in the table above [obs] (exact recount from the stored rows).
- T2 compares prompt + session + guard (B1 ran in other sessions and, on S1, without the deadline guard; registration, Arms) [Src].

## CodeQA (19 tasks × 4 seeds; guard condition, no test) [obs]
| Arm | Accuracy (official reading) |
|---|---|
| B1 (stored d1) | 35.53% |
| B2 | 22.37% |
| CF | 23.68% |

| Difference | Points | 95% CI (paired task bootstrap, B = 10,000, seed 20261214) |
|---|---|---|
| CF − B2 | +1.32 | −2.63 to +5.26 |
| B2 − B1 | −13.16 | −22.37 to −5.26 |

## Secondary measure: fully correct share, S1 (descriptive; no Holm, no decision) [obs]
| Arm | Fully correct |
|---|---|
| B1 | 38.125% |
| B2 | 23.750% |
| CF | 26.875% |

| Comparison | Mean difference (points) | Up / down / tied | p (`stepa_analysis.exact_p`) |
|---|---|---|---|
| CF − B2 | +3.125 | 9 / 4 / 27 | 0.2668 |
| B2 − B1 | −14.375 | 8 / 16 / 16 | 0.0170 |

## Descriptive (registered; no test) [obs]
### By question type (S1; `subcall_repeat_analysis.scope_rule` kinds)
| Kind | Tasks | B1 official | B2 official | CF official | B1 fully correct | B2 fully correct | CF fully correct |
|---|---|---|---|---|---|---|---|
| argmax | 1 | 50.00 | 75.00 | 50.00 | 50.00 | 75.00 | 50.00 |
| argmin | 2 | 62.50 | 37.50 | 37.50 | 62.50 | 37.50 | 37.50 |
| compare_two | 21 | 47.62 | 33.33 | 36.90 | 47.62 | 33.33 | 36.90 |
| count_one | 12 | 7.35 | 5.38 | 5.24 | 0.00 | 0.00 | 0.00 |
| label_independent | 4 | 87.50 | 25.00 | 43.75 | 87.50 | 25.00 | 43.75 |

### Gate records
| | B2 S1 | CF S1 | B2 CodeQA | CF CodeQA |
|---|---|---|---|---|
| Runs / with record | 160 / 160 | 160 / 160 | 76 / 76 | 76 / 76 |
| Runs answered (≥ 1 answer check) | 155 | 154 | 69 | 68 |
| Prompts per run (0 / 1 / 2) | 160 / 0 / 0 | 13 / 3 / 144 | 76 / 0 / 0 | 43 / 14 / 19 |
| Runs prompted | 0 | 147 | 0 | 33 |
| Actions | passive 155 | prompted 291, accepted 7, accepted_cap 137, accepted_last_turn 2 | passive 69 | prompted 52, accepted 40, accepted_cap 11, accepted_last_turn 3 |
| Coverage at the first answer: mean; below 0.90 | 0.0619; 149 | 0.0626; 148 | 0.5056; 35 | 0.4983; 35 |
| Coverage before a prompt (mean) | – | 0.0280 | – | 0.0280 |
| Coverage after a prompt (mean) | – | 0.0375 | – | 0.2192 |
| Prompts after which coverage reached 0.90 | – | 1 | – | 9 |
| Answer after a prompt: changed / same / no later answer | – | 51 / 232 / 8 | – | 2 / 36 / 14 |
| End coverage (mean) | 0.0616 | 0.0798 | 0.4664 | 0.5841 |
| Gate errors; gate seconds | 0; 5.7 | 0; 13.0 | 0; 30.9 | 0; 37.6 |

Coverage here is the gate's measure: share of context characters in verbatim runs of ≥ 200 characters shared with sub-call prompts or shown REPL output (registration, CF).

### Stage diagnosis, S1 (`tools/stage_diagnosis.py` + `tools/stage_followup1.py`, definitions unchanged)
144 of 160 runs per arm diagnosable (16 not diagnosable, 0 without trajectory); tool and registered scoring agree on every run.

| | B2 | CF |
|---|---|---|
| Correct / wrong (diagnosed runs) | 34 / 110 | 36 / 108 |
| W0 runs (correct) | 68 (13) | 51 (9) |
| W1 runs (correct) | 42 (12) | 54 (19) |
| W2 runs (correct) | 4 (1) | 4 (1) |
| W3 runs (correct) | 30 (8) | 35 (7) |
| Runs without a sub-call (share of 144) | 108 (75.0%) | 102 (70.8%) |
| … never written / written, not attempted | 105 / 3 | 100 / 2 |
| … correct | 25 | 28 |
| Line coverage by sub-call prompts (mean) | 0.2178 | 0.2505 |
| Primary stage of wrong runs: D / P / H / A / unknown | 87 / 11 / 2 / 1 / 9 | 78 / 14 / 7 / 0 / 9 |
| Wrong runs, counterfactual `d_cf` (gold aggregation over the in-scope lines read by sub-calls): none read / right / wrong | 55 / 52 / 3 | 42 / 64 / 2 |
| … lines read including stdout (`d_cf_with_stdout`): none / right / wrong | 32 / 55 / 23 | 14 / 68 / 26 |

H flags (runs; correct + wrong):

| Flag | B2 | CF |
|---|---|---|
| H_answer_typed | 76 | 81 |
| H_answer_ne_code | 21 | 28 |
| H_default_answer | 5 | 13 |
| H_out_of_turns | 5 | 11 |
| H_plan_as_answer | 2 | 8 |
| H_repeat_phase | 2 | 17 |
| H_truncated | 0 | 3 |
| H_answer_dict_misuse | 1 | 1 |
| H_final_misuse / H_final_var_misuse | 0 / 0 | 0 / 0 |

Per-kind and per-coverage-group tables, P / S / A / D flags: `outputs/cg_analysis.json` (`diagnosis`).

### Stage diagnosis, CodeQA (`tools/cqd1_analysis.diag_run`, definitions unchanged)
| | B2 | CF |
|---|---|---|
| Runs diagnosed | 76 | 76 |
| W0 / W1 / W2 / W3 | 31 / 5 / 6 / 34 | 24 / 3 / 7 / 42 |
| Never wrote a sub-call | 6 (7.9%) | 7 (9.2%) |
| Character coverage, sub-call prompts (mean) | 0.4644 | 0.5823 |
| Character coverage, with shown output (mean) | 0.4664 | 0.5841 |
| Runs whose code scans the whole context (`scan`) | 9 | 9 |
| H_default_answer / H_out_of_turns / H_timeout | 7 / 7 / 0 | 22 / 20 / 2 |
| H_plan_as_answer / H_truncated / H_answer_ne_code / H_repeat_phase | 3 / 7 / 2 / 1 | 14 / 8 / 1 / 2 |

### Cost per arm
| | B2 S1 | CF S1 | B2 CodeQA | CF CodeQA |
|---|---|---|---|---|
| Sub-calls attempted / completed / failed | 365 / 365 / 0 | 728 / 726 / 0 | 1,092 / 1,069 / 23 | 1,819 / 1,791 / 26 |
| Tokens in / out, total | 2,136,026 / 287,836 | 4,926,451 / 556,122 | 3,998,855 / 308,740 | 5,622,411 / 472,849 |
| Tokens in / out, sub-calls | 288,976 / 71,865 | 537,960 / 132,439 | 3,839,035 / 296,590 | 5,097,691 / 398,259 |
| Tokens in / out, root | 1,847,050 / 215,971 | 4,388,491 / 423,683 | 159,820 / 12,150 | 524,720 / 74,590 |
| Runs where root is not separable | 0 | 0 | 0 | 0 |
| Wall time sum / mean / median / max (s) | 10,187.0 / 63.7 / 37.2 / 456.5 | 21,583.5 / 134.9 / 102.3 / 908.7 | 13,692.1 / 180.2 / 127.6 / 777.0 | 20,864.7 / 274.5 / 174.4 / 912.6 |
| Timeouts | 0 | 2 | 0 | 2 |

(CF S1: 728 attempted, 726 completed, 0 failed; the difference of 2 is not explained by these counters [Unv].)

## Limits (from the registration)
- The 40 S1 tasks come from 2 distinct context windows; p-values over tasks overstate the evidence about new contexts.
- B1 is from other sessions and (S1) another runner without the deadline guard; T2 is not a clean prompt effect.
- Threshold 0.90 and 2 prompts were set in advance, not tuned.
- Coverage counts verbatim runs of ≥ 200 characters only.
- 19 CodeQA tasks give no power; c3 is a guard condition.

## Files
`experiments/rlm-repro/outputs/cg_analysis.json` (sha256 `a85fb856364ea849d5a96586993e43fa519009e5dcf03a7c3345d13eaf54dad3`), `.exit`, `.stderr`, `.when`; `experiments/rlm-repro/tools/cg_analysis.py` (run version, `RUN = True`).
