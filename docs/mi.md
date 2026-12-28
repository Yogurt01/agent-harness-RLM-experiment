# Missing-information plan (MI): registration (2026-12-23)

**Status: REGISTERED (2026-12-23). Pilot VALID (2026-12-24); main part and NEU approved 2026-12-24, not yet run** ([decision-log.md](decision-log.md)).
- Registered unchanged from the draft of `072d8aa`: test, thresholds, c1–c5, the ceiling b* = 74,216 tokens, the NOT DELIVERED condition and the INVALID rules.
- Kernels with a registered sha256 (`EXPECTED` in `tools/mi_build.py`): the two pilot kernels (2026-12-23), then the five main and the two NEU kernels (2026-12-24) (section "Kernels, caps and GPU-h").
- Analysis tool: `tools/mi_analysis.py`; pilot mode committed before the pilot output was read (`86de837`); main and NEU modes, `MAIN_RUN = False`, committed before any main output exists (`0de47c2`).
- Design: [mi-design.md](mi-design.md). Direction: decision of 2026-12-23 ([decision-log.md](decision-log.md)).
- Measure of reading: coverage v2.1 ([coverage-metric-v2.md](coverage-metric-v2.md); validated in [coverage-v2.md](../results/coverage-v2.md)); descriptive here.

Reliability statements:
- The depth-1 results of v2 and v3 are unreliable (batching bug; v2 also a 300 s timeout). They are not used.
- v1 has only 5 tasks.
- v4 is depth 0 only.
- The Table 1 cell GPT-5, OOLONG, depth 1 is unexplained.
- Gap 1 is a hypothesis; novelty is not claimed.

## Arms
- **B1'** (`B1R`): the library prompt in the B1 re-run runner, deadline guard 900 s, 12 turns, B1' sampling, sub-call `max_tokens` 1,024 ([b1-rerun.md](b1-rerun.md)).
  - Comparator: the stored runs (S1: `b1r-s12`, `b1r-s34`; CodeQA and S-NIAH: the B1R runs of the SO kernels).
- **MI:** B1' + MI_TEXT at the end of the turn-1 user message (`tools/mi_build.py`, edits M1–M5).
- **NEU:** B1' + NEU_TEXT at the same position (neutral, same length within 5%). Descriptive only.

## Parts and runs

| Part | Benchmark | Tasks | Seeds | Arms run | Runs (+ determinism sample) |
|---|---|---|---|---|---|
| Pilot | S1 16K (`h40`) | 40 | 1 | MI | 40 (+2) |
| Pilot | CodeQA (`tools/cqd1_tasks.json`) | 19 | 1 | MI | 19 (+1) |
| Main | S1 16K | 40 | 1–4 | MI | 160 (+8) |
| Main | CodeQA | 19 | 1–4 | MI | 76 (+4) |
| Main | S-NIAH (`tools/sniah_tasks.json`) | 50 | 1 | MI | 50 (+2) |
| Control | S1 16K | 40 | 1–4 | NEU | 160 |

- **Determinism sample:** B1R re-runs at fixed task positions: S1 positions 0 and 20 of `h40`, CodeQA position 0, S-NIAH positions 0 and 25, at the kernel's seeds.
- **Completeness:** analysis only when every run of a part has a row with a status other than `skipped_budget`; otherwise INCOMPLETE.
- **Pilot runs are not reused** in the main part; the main S1 and CodeQA kernels re-run seed 1.

## Compute budget (fixed now; [mi-design.md](mi-design.md) §4)
- **Budget of a run:** prompt + completion tokens of all its model calls (root turns, default answer, completed sub-calls).
  - Counted offline by the pinned counter `tools/mi_budget.py` for both arms. The pin is the sha256 at approval.
  - A run without a readable trajectory takes its live count (`usage_live.total`); with neither, its budget is infinite.
- **Ceiling:** b* = **74,216 tokens** (p90 of the stored B1' S1 runs).
- **Ceiling score of a run:** its official score if budget ≤ b*, else 0.

## Pilot (validity only; no efficacy conclusion)
**Measured:**
- insertion count per MI row;
- status counts;
- mean wall time against the stored B1' / B1R seed-1 runs;
- plan compliance;
- the ratio of the offline count to the live count;
- the determinism sample;
- GPU-h.

The pilot reports no score and no difference.

**INVALID** (any one; thresholds fixed now):
1. an MI row without `mi.inserted` = 1;
2. runs with a status other than ok or timeout > 5% on either benchmark;
3. MI mean wall time > 2 × the comparator's on either benchmark;
4. median of the offline budget / `usage_live.total` over MI runs outside [0.97, 1.03];
5. fewer than all but one of the determinism runs with a response identical to the stored run (pilot: ≥ 2 of 3).

**NOT DELIVERED (direction stops; not INVALID):**
- **Condition:** plan compliance < 50% of the MI runs on S1 or on CodeQA.
- **Compliance:** the turn-1 reply contains, before its first code block, at least 2 lines beginning with "-", "*" or a number followed by "." or ")".

**Outcomes:**
- **INCOMPLETE:** a run is missing.
- **VALID:** otherwise. VALID only allows the main part to be put up for approval.
- **Revision:** any revision after INVALID or NOT DELIVERED is a new registration.

## Main part: primary test and decision
- **Measure:** the ceiling score of the OOLONG official score with partial credit (b* above).
- **Test:** MI − B1' on S1, per task the sum over 4 seeds, exact two-sided paired sign-flip (`cg_analysis.paired` / `exact_p_cont`), 40 tasks, α = 0.05. This is the only test.
- **GO** iff all of:
  - (c1) p < 0.05;
  - (c2) MI − B1' > 0;
  - (c3) CodeQA no harm: accuracy MI − B1R ≥ −5 points (point estimate; paired task bootstrap 95% CI descriptive);
  - (c4) S-NIAH no harm: MI − B1R ≥ −4 points (point estimate; 2 net tasks of 50);
  - (c5) same compute: mean budget MI ≤ 1.10 × the comparator's, separately on S1, CodeQA and S-NIAH.
- **STOP** otherwise. Both outcomes are possible.
- **If STOP:** MI is the last method of this direction. The results are summarised for a findings paper (decision of 2026-12-23).
- **Descriptive only (no decision):**
  - uncapped official score and fully correct points;
  - the ceiling-score curve at B1''s p50 / p75 / p90 / max / none (14,641 / 43,165 / 74,216 / 203,990 tokens; B1' 23.567 / 32.183 / 36.579 / 40.329 / 40.329);
  - NEU − B1' and MI − NEU (S1);
  - budget ratios of NEU;
  - discordant pairs;
  - plan compliance;
  - runs without a sub-call and sub-call counts;
  - coverage v2.1 at the first answer and at the end;
  - wall time.

### MDE (40 tasks) [obs / Hyp]
- **Exact sign-flip:** p < 0.05 needs ≥ 6 tasks up and none down, or about 10 up with 2 down (equal magnitudes).
- **Normal approximation, 80% power, α 0.05 two-sided:** the per-task SD of a comparable prompt-text change (SO − B1', mean over 4 seeds; `outputs/mi_budget.json`) is 0.3644 for the ceiling score (0.371 uncapped). This gives an **MDE of about 16.1 points** (16.4 uncapped).
- [Hyp] MI adds text at turn 1, as SO did; an SD near SO − B1''s is expected. Effects below about 16 points are unlikely to be detected.

## INCOMPLETE, INVALID and continuation (main part)
- **INCOMPLETE:** a kernel reaches its cap or leaves a run missing. No test, no score.
- **Continuation kernel** (own approval):
  - Built by `tools/mi_build.py` from the same kernel entry, with the phase's run list replaced by the **explicit list of the missing run ids**, given as `--only-run-ids` (a literal comma-separated list; no glob, no resume pattern).
  - Its `run_rlm.py` differs from the original only in that list. An automatic diff test is added before it is built.
  - Rows are merged by run id; a run id present twice is INVALID.
- **INVALID** (no test, no score), checked before any score:
  1. pilot conditions 1, 2, 4 or 5 fail in the main part (condition 5: ≥ 13 of 14 determinism runs identical);
  2. the stored comparator values are not reproduced from the stored rows: B1' S1 official 40.329 and fully correct 38.125; budget mean 31,436.2 tokens ±0.5%.
- **Wall-time ratio:** descriptive in the main part.

## Kernels, caps and GPU-h
Every kernel: Qwen3-4B-Instruct-2507, vLLM 0.8.5.post1 (V0, T4), one T4. The runner texts are built by `tools/mi_build.py`. Registered sha256 of `run_rlm.py` (pilot; from `experiments/rlm-repro/outputs/mi_test.txt`, check K1):
- `mi-pilot-s1`: `efe5086584605d14b00a2738c922d28184425043b9d7528d9e0bd1da0f0b9eae` (191,548 bytes, 42 runs);
- `mi-pilot-cq`: `0b580820f3e1d367d7c1836f09f49914d307c5209d2eb7364359500be880d9c2` (199,417 bytes, 20 runs).

Main part and NEU (approved 2026-12-24 after the VALID pilot; the values of K1). Push folder `../kaggle-push/rlm-<kernel>/` (outside the repository; `run_rlm.py` and `kernel-metadata.json`, private, GPU, no dataset source):

| Kernel | `run_rlm.py` sha256 | Bytes | Folder bytes | Runs | Cap (s) | GPU-h point | GPU-h high |
|---|---|---|---|---|---|---|---|
| `mi-s1-a` | `4b175b2cff9c48c100ea4a3485c0b7c5632aae2179ae8b103710b003df65be6a` | 191,552 | 191,933 | 84 | 21,600 | 2.84 | 5.68 |
| `mi-s1-b` | `e37a9452417b929a7cf9bf5699c9aa2071918ec39e8520c1e1578aad234b8f24` | 191,552 | 191,933 | 84 | 21,600 | 2.84 | 5.68 |
| `mi-cq-a` | `d0e38bfb413bddd9031007f617b8ee1dced42ecabe60f8a06d2a17f4105d28ad` | 199,421 | 199,802 | 40 | 32,400 | 0.76 | 4.37 |
| `mi-cq-b` | `5ebd2d4fd0b8ca50ce6cd2725e30d4484e8e7764f31ee7335258ed2e084b4145` | 199,421 | 199,802 | 40 | 32,400 | 0.76 | 4.37 |
| `mi-sniah` | `edb44dad05366cc948fae330d964e0d124514527b3bad521798c1d491e67fb17` | 207,542 | 207,925 | 52 | 21,600 | 0.47 | 0.94 |
| `mi-neu-a` | `c481800175bc76e2b6e04dba948a466975b5a688b92cfb04132517598fd622c3` | 191,544 | 191,927 | 80 | 21,600 | 2.70 | 5.41 |
| `mi-neu-b` | `ce4165673b6606b55d297158f561999198bed0524d8c41e738051c0daf7856dd` | 191,544 | 191,927 | 80 | 21,600 | 2.70 | 5.41 |

The S-NIAH runner holds the task values (built from the raw spec outside the repository), as `so-sniah` did; it exists only in the push folder.

**Rates per run** [obs] from the SO kernels (`results/structured-output.md`, kernel table):
- S1: 5.414 h / 160 = 0.0338 GPU-h (SO used 1.43 × B1''s budget, so this is conservative for MI);
- CodeQA: `so-cq-b` 1.449 h / 76 = 0.0191;
- S-NIAH: 0.900 h / 100 = 0.0090.

**Estimates:** point = rate × runs; high = 2 × point. CodeQA kernels also get one hang like CodeQA task position 17 (10,229 s = 2.84 h) in the high estimate and in the cap.

| Kernel | Bench | Arms | Seeds | Runs | Cap (s) | GPU-h point | GPU-h high |
|---|---|---|---|---|---|---|---|
| `mi-pilot-s1` | S1 | MI (+B1R) | 1 | 42 | 14,400 | 1.42 | 2.84 |
| `mi-pilot-cq` | CodeQA | MI (+B1R) | 1 | 20 | 25,200 | 0.38 | 3.60 |
| `mi-s1-a` | S1 | MI (+B1R) | 1, 2 | 84 | 21,600 | 2.84 | 5.68 |
| `mi-s1-b` | S1 | MI (+B1R) | 3, 4 | 84 | 21,600 | 2.84 | 5.68 |
| `mi-cq-a` | CodeQA | MI (+B1R) | 1, 2 | 40 | 32,400 | 0.76 | 4.37 |
| `mi-cq-b` | CodeQA | MI (+B1R) | 3, 4 | 40 | 32,400 | 0.76 | 4.37 |
| `mi-sniah` | S-NIAH | MI (+B1R) | 1 | 52 | 21,600 | 0.47 | 0.94 |
| `mi-neu-a` | S1 | NEU | 1, 2 | 80 | 21,600 | 2.70 | 5.41 |
| `mi-neu-b` | S1 | NEU | 3, 4 | 80 | 21,600 | 2.70 | 5.41 |

**Per arm:**

| Part | Point | High |
|---|---|---|
| Pilot (MI) | 1.80 | 6.44 |
| MI main | 7.67 | 21.04 |
| NEU | 5.41 | 10.82 |
| **All** | **14.88** | **38.30** |

**Caps.**
- The CodeQA caps (9 h main, 7 h pilot) hold the high estimate without the hang allowance plus two hangs of 10,229 s each.
- Every cap is below the 12 h Kaggle session limit.

**Schedule.** Quota 30 GPU-h per week, at most 2 concurrent sessions. Last known: 13.58 h used, 16.42 h left, next reset 2026-12-26.
1. **Pilot:** `mi-pilot-s1` and `mi-pilot-cq` together (high 6.44 h). This fits before or after the reset.
2. **Main, from the reset:**
   - `mi-s1-a` + `mi-s1-b`;
   - then `mi-cq-a` + `mi-cq-b`;
   - then `mi-sniah`.

   High total 21.04 h, within one week's 30 h.
3. **NEU:**
   - Each NEU kernel is pushed only if the quota left is ≥ its high estimate (5.41 h); otherwise it waits for the next reset.
   - NEU does not decide, so the primary analysis does not wait for it. It runs once all MI kernels are COMPLETE, and NEU is analysed when complete.

Every push needs the project lead's approval for that push.

## Analysis
- **Tool:** `tools/mi_analysis.py`: pilot validity mode before the pilot output is read; main mode, `RUN = False`, before the main part is put up for approval.
- **Modes:** `--pilot`, and the default main mode with labels GO / STOP / INVALID / INCOMPLETE / NOT DELIVERED.
- **Run:** once per part after the last kernel's output is downloaded.
- **Storage:** raw output in `../analysis-raw/mi/<kernel>/`. Aggregates and task codes only are committed.

## Tests (runner; offline, mock server) — `tools/test_mi.py`, output `experiments/rlm-repro/outputs/mi_test.txt`
D1 diff only M1–M5 (+ N1–N2); D2 MI off → bodies identical to B1'; D3 only the turn-1 message changes; U1 usage meter exact; G1 no benchmark-specific string; G2 no reading or delegation word in MI_TEXT; L1 bounded added length; L2 NEU length ±5% and no instruction word; K1 nine kernels; N1 S-NIAH loader; B1 budget counter calibration. Result 2026-12-23: **11 / 11 PASS**.

## Limits
- **Coverage v2.1 is not independently validated on real runs.** Its threshold (20 marked characters) was chosen after R2 of v2.0 was seen on the same 38 runs; only the new synthetic set is independent ([coverage-metric-v2.md](coverage-metric-v2.md)). Coverage is descriptive here.
- **Only large effects can be detected.** The MDE is about 16.1 points (section MDE); a null result does not exclude smaller effects.
- **The comparators are stored runs.** B1' on S1 and B1R on CodeQA and S-NIAH come from kernels already run (S1: `b1r-s12`, `b1r-s34`; CodeQA and S-NIAH: the SO kernels).
  - Same-prompt reruns showed 0 of 236 pairs discordant in delegation: S1 B1 vs B1' 160, CodeQA B1 vs B1R 76 ([so-delegation.md](../results/so-delegation.md)).
  - On CodeQA, responses were identical in 76 of 76 pairs ([coverage-v2.md](../results/coverage-v2.md)).
  - One earlier determinism sample failed (`cb-main`, 2026-11-24: depth-1 runs 9 of 10 identical; in the differing run, some replies within one concurrent sub-call batch differed; LOG.md). The determinism sample of every MI kernel checks this again.
- One model, small task sets; the MDE is about 16 points.
- One fixed text: a null result does not exclude other wordings. A positive result could be the effect of any text there (NEU is descriptive and does not decide).
- The ceiling b* and the 1.10 margin are choices fixed before any MI run; the curve is reported.
- The stored comparators assume deterministic serving; the determinism sample checks this.

## Deviations
- **2026-12-28, documentation error:** the section 'Kernels, caps and GPU-h' says 'one T4'; all kernels ran on 2 × T4 with tensor_parallel_size = 2 (env.json, vLLM logs). No test, threshold or estimate used in a decision depends on this.
