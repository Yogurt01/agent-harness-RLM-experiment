# Map-extract pilot v2 — result (2026-12-16)

**Result: INVALID** (registered validity condition). On S1, 58 of 160 extraction replies were cut at `max_tokens` 4,096 (cut share 0.3625 > 0.10). No FULL / STOP decision is made and no run is scored. By the registered stop rule, **the map-extract direction ends; there is no v3.**
- PILOT, descriptive, run once; second and last attempt after the v1 implementation error.
- Registration: [docs/map-extract-pilot-v2.md](../docs/map-extract-pilot-v2.md) (`5905e78`, approved `9b3c31a`, push recorded `e0ac2a2`).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by a tool named here.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 of the reproduction are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 of the reproduction has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](../docs/reading-list.md)).

## Runs [obs]
| Kernel (version 1) | Rows | Status | Ended by answer / default | Guard stops | Kernel time (cap) | GPU-h (estimate: point / high) |
|---|---|---|---|---|---|---|
| `bnnguynhu/rlm-me2-oolong-s1` | 40 of 40 | ok 40 | 38 / 2 | 0 | 8,791.2 s (14,400 s) | 2.44 (2.06 / 7.66) |
| `bnnguynhu/rlm-me2-codeqa-s1` | 19 of 19 | ok 19 | 16 / 3 | 0 | 2,739.8 s (9,000 s) | 0.76 (0.79 / 3.86) |

**Checks before validity** (counts only; `experiments/rlm-repro/LOG.md`, 2026-12-16):
- Every file valid JSON: all rows, trajectory lines and `map_extract` files.
- Run ids = the registered ids (arm ME, depth 1, seed 1); 0 `skipped_budget` rows.
- Pinned data matched in both kernels.
- Every record has `chunk_tokens_max` 4,000 and `max_tokens` 4,096.
- No errors: 0 guard pokes or stops, 0 root runs over 900 s, 0 model errors; 0 Traceback / ERROR / out-of-memory lines in the kernel, worker and vLLM logs.
- Both kernels finished their phase. Neither reached its cap.
- Quota: 22.13 h used before the push, 25.33 h after (3.20 GPU-h); 4.67 h left until 2026-12-19.

## Validity (registered; computed before any score) [obs]
Computed by `tools/me2_analysis.validity` on the `map_extract` records.

| Benchmark | Replies received | Cut at `max_tokens` (`finish_length`) | Cut share | ≤ 0.10? |
|---|---|---|---|---|
| S1 | 160 | 58 | **0.3625** | **no** |
| CodeQA | 485 | 8 | 0.0165 | yes |

**Result: INVALID** (S1 above 0.10). By the registration ("Validity", "Stop rule for the direction"):
- no FULL / STOP decision;
- the map-extract direction ends;
- there is no v3.

**Not computed**, by the project lead's order of 2026-12-16 ("INVALID, không chấm điểm"):
- `tools/me2_analysis.py` is not run (`RUN = False` unchanged);
- S1 official score and fully correct share; CodeQA accuracy;
- differences to B1, tasks up / down, the by-kind table;
- the stage diagnosis (W0–W3, coverage, H flags), whose per-run follow-up classifies runs by their graded outcome.

**Selection estimate against the measurement [obs]:** for the chosen pair, the S1 cut share was estimated at low 0.022, point 0.037 and upper 0.434 ([registration](../docs/map-extract-pilot-v2.md), "Parameter selection (deviation)"). It was measured at 0.3625.

## Descriptive (labelled: from an invalid run; no score) [obs]
`tools/me2_invalid_descr.py` (written after the validity check, not registered; it does not read the grade field) → `experiments/rlm-repro/outputs/me2_invalid_descr.json`. v1 values are recomputed from the v1 outputs and equal [results/map-extract-pilot.md](map-extract-pilot.md).

### Extraction step, v1 against v2
| | ME v1 S1 | **ME v2 S1** | ME v1 CodeQA | **ME v2 CodeQA** |
|---|---|---|---|---|
| Part size; `max_tokens` | ≤ 12,000; 1,024 | ≤ 4,000; 4,096 | ≤ 12,000; 1,024 | ≤ 4,000; 4,096 |
| Parts (per run) | 80 (2) | 160 (4) | 168 (3–22) | 485 (7–64) |
| Largest part (tokens) | 11,996 | 3,999 | 12,000 | 4,000 |
| Requests / ok / errors / prompts over the model length | 80 / 80 / 0 / 0 | 160 / 160 / 0 / 0 | 168 / 168 / 0 / 0 | 485 / 485 / 0 / 0 |
| NONE replies (share) | 0 (0.0) | 0 (0.0) | 72 (0.4286) | 321 (0.6619) |
| **Cut at `max_tokens` (share)** | **65 (0.8125)** | **58 (0.3625)** | 3 (0.0179) | 8 (0.0165) |
| Output tokens per reply (mean) | 911.3 | 2,712.5 | 65.8 | 151.8 |
| Tokens in / out | 575,582 / 72,902 | 594,804 / 433,995 | 1,950,150 / 11,051 | 2,052,119 / 73,619 |
| Seconds per run: mean / max; sum | 48.8 / 52.9; 1,952.2 | 129.4 / 162.5; 5,177.6 | 57.4 / 123.3; 1,090.9 | 86.4 / 259.2; 1,641.8 |
| Parts skipped by the 600 s budget; runs at 600 s | 0; 0 | 0; 0 | 0; 0 | 0; 0 |
| Runs with full coverage; counting errors | 40; 0 | 40; 0 | 19; 0 | 19; 0 |

**S1 cut replies by part index:**

| Part | v1: cut / replies (median output tokens) | v2: cut / replies (median output tokens) |
|---|---|---|
| 1 | 36 / 40 (1,024) | 12 / 40 (2,993.5) |
| 2 | 29 / 40 (1,024) | 25 / 40 (4,096) |
| 3 | – | 17 / 40 (3,889.5) |
| 4 | – | 4 / 40 (2,276.5) |

### Use of `evidence` by the root
| | ME v1 S1 | ME v2 S1 | ME v1 CodeQA | ME v2 CodeQA |
|---|---|---|---|---|
| Runs whose root code names `evidence` | 24 / 40 (60.0%) | 24 / 40 (60.0%) | 16 / 19 (84.2%) | 16 / 19 (84.2%) |
| Runs with `evidence` set and the sentence added | 40 / 40 | 40 / 40 | 19 / 19 | 19 / 19 |

### Cost per arm (whole run)
| | B1 S1 | ME v1 S1 | ME v2 S1 | B1 CodeQA | ME v1 CodeQA | ME v2 CodeQA |
|---|---|---|---|---|---|---|
| Extraction requests | – | 80 | 160 | – | 168 | 485 |
| Root sub-calls attempted / completed / failed | 2,135 / 2,135 / 0 | 490 / 490 / 0 | 491 / 491 / 0 | 37 / 34 / 3 | 1 / 1 / 0 | 7 / 7 / 0 |
| Runs without a root sub-call | 18 | 33 | 32 | 4 | 18 | 16 |
| Tokens in / out, root + sub-calls | 462,193 / 117,760 | 838,434 / 82,092 | 955,663 / 81,856 | 129,802 / 15,492 | 425,115 / 19,147 | 362,258 / 19,907 |
| Tokens in / out, including extraction | 462,193 / 117,760 | 1,414,016 / 154,994 | 1,550,467 / 515,851 | 129,802 / 15,492 | 2,375,265 / 30,198 | 2,414,377 / 93,526 |
| Root wall time sum / mean / median / max (s) | 3,332.5 / 83.3 / 47.0 / 394.0 | 2,556.7 / 63.9 / 44.8 / 315.3 | 3,280.1 / 82.0 / 66.6 / 325.3 | 1,133.5 / 59.7 / 44.4 / 152.7 | 809.4 / 42.6 / 29.5 / 130.1 | 873.3 / 46.0 / 41.0 / 106.6 |
| Root wall time + extraction (s) | 3,332.5 | 4,508.9 | 8,457.7 | 1,133.5 | 1,900.3 | 2,515.1 |
| Timeouts | 0 | 0 | 0 | 0 | 0 | 0 |

B1 S1 root / sub-call token split [obs, Unv]: as in v1, only totals are shown. The tool marks 12 B1 S1 runs (ME v2 S1: 4) as "root not separable".

## Limits (from the registration)
- One seed; a pilot, not a test. No score was computed (INVALID).
- Second attempt with v1 seen. The parameters were chosen from v1 output lengths by a rule that was changed once (deviation), because the first rule was infeasible.
- The selection was a projection from v1 rates; 33 of the 80 S1 rates were known only as lower bounds.
- The extraction replies are not checked against the gold.

## Files
- `experiments/rlm-repro/tools/me2_invalid_descr.py` → `experiments/rlm-repro/outputs/me2_invalid_descr.json` (aggregates only).
- Raw kernel output (never committed): `../analysis-raw/me2/oolong-s1/`, `../analysis-raw/me2/codeqa-s1/` (from the repository root).
- `tools/me2_analysis.py`: not run (`RUN = False`).
