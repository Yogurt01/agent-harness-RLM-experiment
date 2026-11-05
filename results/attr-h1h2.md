# One-feature prompt variants H1 and H2 at 16K (Kaggle version 16, 2026-11-05)

**Status: A1 NOT DETECTED, A2 NOT DETECTED (family "attribution"); determinism check passed (10 / 10 P, 10 / 10 L), so the v5 controls were reused.** Depth 0, Qwen3-4B-Instruct-2507, the 40 option-H tasks × seeds 1–4; **trec_coarse at 16K only** (2 context windows):
- **A1 = H1 − P** (P + the library's read-budget paragraph vs. P): **+6.25 points** (printed +6.2), 14 tasks up, 8 down, 18 tied, exact two-sided p = **0.223943**.
- **A2 = L − H2** (L vs. L without the orchestrator addendum): **+8.75 points** (printed +8.8), 16 up, 7 down, 17 tied, exact two-sided p = **0.052896**.
- **Holm over {A1, A2}:** nothing rejected.
- **Scope:** these results apply only to trec_coarse at 16K (validation shard 00003, 2 context windows), Qwen3-4B, depth 0, the 20,000-character cut and the 12-turn cap.

[Src] `outputs/attr_analysis.txt`

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. The depth-1 runs in the exploratory d1 − H2 contrast are Step A's (all depth-1 patches on).
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels, model responses or prompts from the dataset appear here. Tasks appear only as anonymous indices inside the verbatim output; windows by their id. Paths in backticks are relative to `experiments/rlm-repro/`.

## Design and session
- **Pre-registration [Src]:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "One-feature prompt variants H1 and H2 (family "attribution")". It was proposed in commit `66c839a` (2026-11-05 08:14:36 +07), the pre-registration time, and APPROVED without changes by the project lead in commit `5e984e3` (mentor review pending).
- **Arms [Src]** (depth 0; every sub-call tool blocked by the runner):
  - **H1** = arm P's system prompt + the one line of the library's `RLM_SYSTEM_PROMPT` that begins "REPL outputs over ~20K characters are truncated" (`rlm/utils/prompts.py:138` at d04208a; 361 characters), `orchestrator=False`.
  - **H2** = the library's default prompt with `orchestrator=False`, i.e. L without the orchestrator addendum (3,263 characters; the flag changes nothing else in the library: `LOG.md`, "Orchestrator flag check, recorded before any version-16 output was downloaded or analysed").
  - **Controls:** v5's arms P and L (same tasks and seeds), reused only if a determinism sample of 10 P and 10 L v5 runs, re-run in this session, is identical.
  - Final system prompts (sha256 prefix): P `25241076648a8d40`, L `64ba1c0e5543f4f4`, H1 `47fa659c99da602a`, H2 `8afb7867241ce12a`.
- **Design [Src]:** as v5 except the arms: 20,000-character cut, 12 turns, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, `--max-model-len 32768`, shard validation 00003 at `81d2f8d9…`. 320 new runs + the 20-run sample = 340 runs.
- **Session [Src]:**
  - Push: 2026-11-05 08:15:35 +07 (`kaggle kernels push -p kernel --accelerator NvidiaTeslaT4 --timeout 37800`) as `bnnguynhu/rlm-feasibility` **version 16**, runner sha256 prefix `c37b7676a05f6cfd`.
  - Timing (`outputs/attr/env.json`): started 2026-11-05 01:15:42 UTC (08:15:42 +07), finished 06:46:59.9 UTC (**13:46:59.9 +07**), **19,877.8 s** in total.
  - Kaggle status: RUNNING at the poll of 13:46:36 +07, **COMPLETE at the next poll, 14:01:37 +07** (15-minute polls); confirmed 14:01:43 +07.
  - Download: `kaggle kernels output bnnguynhu/rlm-feasibility/16` into a new scratch folder, **started 14:01:59 +07**, ended 14:11:40 +07 (349 files, 255,948,653 bytes); copied unchanged to `outputs/attr/` (`diff -r` identical) after the 2026-11-05 archive had been made and checked; kernel log also as `outputs/attr_kernel.log`.
  - Timing order: the env.json finish (13:46:59.9), the COMPLETE status (14:01:37) and the download start (14:01:59) are all later than commit `70c7071` (13:31:10 +07), which recorded the orchestrator check and the planned d1 − H2 contrast.
  - `kaggle kernels list --mine` showed lastRunTime 2026-11-03 00:18:20 UTC (version 15's push) after completion, although it had shown the version-16 push time just after the push. The version is identified by the explicit `/16` download and by env.json's start time, which matches the push. [Src]
  - Setup (`outputs/attr/timings.json`): install 788.8 s (version 15: 69.2 s), model download 32.8 s, vLLM start 110.0 s, sanity check 1.1 s. Worker 18,940.5 s against a deadline of 36,566.7 s. No model error.
  - Data (`outputs/attr/attr/data_versions.json`): revision `81d2f8d9…`, shard sha256 `ad294595…` matched.
  - Cost: `kaggle quota` went from 18.52 to 24.04 GPU-h, so the session used **5.52 GPU-h**. The pre-registered estimate was 5.23 (resampled p50 5.20, p99 6.33; cap 10.5).
- **Completeness [Src]** (scratch script, counts only):
  - 340 / 340 rows, 340 distinct run ids, equal to the listed ids and in the expected run order; all `ok`; 0 `skipped_budget`, 0 duplicates, 0 unparsable lines; depth, arm and seed match every run id.
  - H1 and H2: 160 rows each, 40 per seed, 4 per task; sampled P 10 and L 10; 340 trajectory folders, one per run id.
  - System prompt of every root iteration in the trajectories (sha256 prefix): P 49 / 49, L 44 / 44, H1 742 / 742, H2 1,155 / 1,155 iterations with the expected prefix.
  - Blocked sub-call attempts in this session: sampled P 0; sampled L 811 (4 of 10 runs); H1 0 (0 of 160 runs); H2 10,897 (46 of 160 runs). 0 completed or failed sub-calls; 0 context overflows; 0 event-loop tracebacks.
  - No re-run session was needed, so `--after-rerun` was not used.
- **Determinism check [Src]:** 10 / 10 sampled P runs and 10 / 10 sampled L runs identical to v5 at the results level (final response, iterations, attempted sub-calls, score) and the trajectory level (every root response). Passed, so the controls are v5's P and L rows.
- **Analysis [Src]:** `tools/attr_analysis.py` (sha256 prefix `525d247daba2589f`; reuses `stepa_analysis.py` `8f9993b9696bb75b` and `oracle_analysis.py` `511d81fc13d45e27`, all unchanged; `tools/attr_runs.json` `f46f7a5841f9bb9f`) was run **once, unchanged**, with the pre-registered command and the sha256-checked local shard 00003, 2026-11-05 14:12:41 +07. Exit code 0; output `outputs/attr_analysis.txt` (sha256 prefix `62e6337a860a0f00`).
  - Independent recomputation from the raw rows (scratch script without `stepa_analysis.py` or `oracle_analysis.py`; score = 1, first executed copy per run id; exact p by counting sign patterns) agrees exactly: the four arms' fully-correct values, A1, A2, H2 − P, L − H1, L − P, d1 − H2 and d1 − L (effects, up / down / tied, exact p), the mean-score effects, the blocked sub-call counts and the determinism check (10 / 10 per arm).

## Confirmatory results (family "attribution") [Src]
Fully correct, seed-averaged per task, points. Exact two-sided paired sign-flip test with the task as the unit. Mean score is a secondary outcome (Monte Carlo, 200,000 flips, seed 20261026). Fully correct per seed (of 40): P 11 / 11 / 11 / 7; L 17 / 17 / 16 / 17; H1 14 / 12 / 12 / 12; H2 13 / 10 / 16 / 14. Arms: P 25.0, L 41.875 (41.9), H1 31.25 (31.2), H2 33.125 (33.1).

| Test | Arms (points) | Effect, unrounded (printed) | Up / down / tied | Exact p | Holm | Mean score effect, p |
|---|---|---|---|---|---|---|
| **A1 = H1 − P** | P 25.0, H1 31.25 | **+6.25** (+6.2) | 14 / 8 / 18 | **0.223943** | not rejected (tested at α 0.05 only if A2 is rejected) | +7.0, 0.137999 |
| **A2 = L − H2** | H2 33.125, L 41.875 | **+8.75** (+8.8) | 16 / 7 / 17 | **0.052896** | not rejected (smaller p, α 0.025) | +9.2, 0.027140 |

The script prints effects rounded with Python's `round` to one decimal: 6.25 becomes 6.2 and 8.75 becomes 8.8 (binary floating point), so the unrounded values are given as well.

**Pre-registered readings, in the rule's own words [Src]:**
- **A1, not detected:** "no effect ≥ the MDE from that text."
- **A2, not detected:** "no effect ≥ the MDE from the addendum."
- **Both not detected:** "neither feature is shown to carry part of L − P at this power. The other differences remain untested: framing, strategy text, code examples and tool descriptions."
- "A1 and A2 do not add up to L − P, because they use different baselines (P and L)."
- **MDE caveat (as pre-registered):** "about 13 points at 40 × 4 ([results/power-mde-16k.md](power-mde-16k.md)). A single feature may act below it; a null result for H1 was judged most likely before any data, because the 20,000-character limit never binds at 16K […]. Not detected ≠ no effect."
- **Mean score:** the A2 mean-score Monte Carlo p is 0.027140. The pre-registration attaches no decision or reading to the mean-score secondary; the family's decision uses fully correct only. It is reported, not interpreted.

## Exploratory (no confirmatory claim; uncorrected) [Src]
**Contrasts** (40 tasks):

| Contrast | Effect, unrounded (printed) | Up / down / tied | Exact p | Mean score effect |
|---|---|---|---|---|
| H2 − P | +8.125 (+8.1) | 14 / 6 / 20 | 0.092222 | +7.4 |
| L − H1 | +10.625 (+10.6) | 14 / 7 / 19 | 0.062788 | +9.6 |
| L − P (v5, recomputed) | +16.875 (+16.9) | 21 / 4 / 15 | 0.000328 | +16.6 |

**Process per arm** (160 runs each; P and L are v5's rows; 0 runs not `ok`, 0 timeouts, 0 event-loop tracebacks removed or kept, 0 completed sub-calls):

| Arm | Mean turns | Out of turns | Mean characters printed per turn | Mean / max s per run | Blocked sub-call attempts |
|---|---|---|---|---|---|
| P | 4.64 | 6 | 401.8 | 46.2 / 978.0 | 0 |
| L | 4.75 | 2 | 998.8 | 61.5 / 825.8 | 12,721 |
| H1 | 4.64 | 8 | 1,008.6 | 72.5 / 997.0 | 0 |
| H2 | 7.22 | 14 | 425.6 | 39.6 / 211.7 | 10,897 |

The longest P run (978.0 s) and the longest H1 run (997.0 s) exceed the 900 s task limit with status `ok`; the library checks the limit at the start of each iteration (`rlm/core/rlm.py:363`) [Src]. Per the data rules, they count with their recorded score.

**Bare-expression blocks** (REPL code blocks whose last statement is a bare expression other than a `print(...)` call; parsed with `ast`):

| Arm | Code blocks | Bare-expression blocks | Unparsable | Share of blocks | Mean share per run | Runs with ≥ 1 |
|---|---|---|---|---|---|---|
| P | 733 | 168 | 18 | 22.9% | 18.1% | 66 |
| L | 739 | 130 | 8 | 17.6% | 15.1% | 61 |
| H1 | 801 | 103 | 19 | 12.9% | 9.1% | 32 |
| H2 | 1,077 | 163 | 7 | 15.1% | 15.3% | 76 |

**Per context window** (20 tasks each; fully correct in points; contrast cells give effect, up / down / tied, exact p, mean-score effect):

| Window | P | L | H1 | H2 | A1 = H1 − P | A2 = L − H2 |
|---|---|---|---|---|---|---|
| 12 | 20.0 | 33.8 | 26.2 | 28.8 | +6.2, 6 / 3 / 11, p 0.3125; MS +8.0 | +5.0, 8 / 4 / 8, p 0.48877; MS +6.2 |
| 13 | 30.0 | 50.0 | 36.2 | 37.5 | +6.2, 8 / 5 / 7, p 0.531738; MS +6.0 | +12.5, 8 / 3 / 9, p 0.086914; MS +12.2 |

Window values as printed by the script (one decimal, Python `round`); unrounded: window 12 L 33.75, H1 26.25, H2 28.75, A1 +6.25; window 13 H1 36.25, A1 +6.25.

## d1 − H2 (exploratory, uncorrected, planned in 70c7071 before the output was downloaded) [Src]
Planned in `LOG.md`, "Exploratory contrast d1 - H2 planned before any version-16 output was downloaded" (commit `70c7071`, 2026-11-05 13:31:10 +07). It is in no family, Holm is not applied, and no decision rule is attached. d1 = Step A's depth-1 runs (`outputs/stepA/results.jsonl`, sha256 prefix `2e6cf5d4ad6c13b0`, Kaggle version 7); H2 = this session's H2 runs. Script `tools/attr_d1h2.py` (sha256 prefix `a9319a3887feb2cb`; written in a scratch folder at 13:44:54 +07, before the download, as `ef8d4e568392f4fa`; the repository copy differs only in its usage line); it uses `stepa_analysis.py`'s `read`, `compare` and `mc_p` unchanged. Output `outputs/attr_d1h2.txt` (sha256 prefix `ea787a741c720bb5`).

| Contrast | Arms (points) | Effect, unrounded (printed) | Up / down / tied | Exact p | Mean score effect, Monte Carlo p |
|---|---|---|---|---|---|
| d1 − H2 | H2 33.125, d1 38.125 | +5.0 (+5.0) | 12 / 9 / 19 | 0.338672 | +6.43 (+6.4), 0.140959 |

- 40 of 40 tasks complete; 0 duplicates.
- Arithmetic check: per task, d1 − H2 = Δ_L + (L − H2) holds for all 40 tasks (Δ_L = d1 − L = −3.75, as in Step A; L − H2 = +8.75 = A2).
- The independent recomputation gives the same effect, counts and exact p.

## What the result allows [Src]/[Syn]
- [Src] Neither confirmatory contrast was detected (Holm, nothing rejected). The determinism check passed, so the comparison with v5's P and L is the pre-registered one.
- [Syn] The rule's readings apply as stated above: at this power, neither the read-budget paragraph nor the orchestrator addendum is shown to carry part of G2's L − P (+16.9 at 16K, trec_coarse). Effects below the MDE of about 13 points are not excluded.
- [Syn] The exploratory figures (H2 − P, L − H1, process, bare-expression blocks, windows, d1 − H2) are uncorrected and carry no confirmatory claim.
- [OQ] Further questions are left to the project lead and the mentor; no further test is pre-registered.

## Limits [Src]/[Syn]
From the pre-registration:
- One model (Qwen3-4B), one length (16K), one read budget, trec_coarse only (2 context windows); on 8 windows of other datasets G2 was not replicated at this power ([window-replication.md](window-replication.md)).
- Two of the about six differing features are tested, one at a time, from different baselines; interactions between features are not tested.
- The controls come from v5 (another session); their reuse rests on the determinism sample (20 of 320 control runs).
- d1 − H2 compares runs of two sessions (Step A, version 7; H2, version 16) at different depths.

## Cost [Src]
- This session: **5.52 GPU-h**.
- Gap 1 GPU-h since 2026-10-26: 44.12 + 5.52 = **49.64**.
- Project total: 49.01 + 5.52 = **54.53**.
- Week ending 2026-11-07: 24.04 of 30.00 GPU-h used, 5.96 left (`kaggle quota`, 2026-11-05 14:01 +07).
- STOP RULE criterion 2 does not apply (G2 detected; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), STOP RULE, PROPOSED).

## Analysis output (verbatim)
`outputs/attr_analysis.txt`, as printed by the pre-registered command (aggregates, anonymous task indices and window ids only):

```text
{
 "data": {
  "tasks_complete": 40,
  "tasks_excluded": [],
  "runs_missing": {
   "H1": 0,
   "H2": 0,
   "sample": 0
  },
  "duplicates": {
   "v5_P": 0,
   "v5_L": 0,
   "H1": 0,
   "H2": 0,
   "P_session": 0,
   "L_session": 0
  },
  "after_rerun": false,
  "full": false,
  "controls": "v5 P and L (reused)"
 },
 "determinism_check": {
  "P": {
   "sampled": 10,
   "present": 10,
   "results_identical": 10,
   "trajectory_identical": 10
  },
  "L": {
   "sampled": 10,
   "present": 10,
   "results_identical": 10,
   "trajectory_identical": 10
  },
  "passed": true
 },
 "fully_correct_points": {
  "P": 25.0,
  "L": 41.9,
  "H1": 31.2,
  "H2": 33.1
 },
 "fully_correct_per_seed": {
  "P": [
   11,
   11,
   11,
   7
  ],
  "L": [
   17,
   17,
   16,
   17
  ],
  "H1": [
   14,
   12,
   12,
   12
  ],
  "H2": [
   13,
   10,
   16,
   14
  ]
 },
 "confirmatory": {
  "A1 = H1 - P": {
   "effect_fc_points": 6.2,
   "tasks_up": 14,
   "tasks_down": 8,
   "tasks_tied": 18,
   "p_exact": 0.223943,
   "effect_mean_score_points": 7.0,
   "mean_score_p_mc": 0.137999,
   "holm": {
    "p": 0.223943,
    "alpha": 0.05,
    "rejected": false
   },
   "reading": "NOT DETECTED (no effect >= the MDE detected; not 'no effect')"
  },
  "A2 = L - H2": {
   "effect_fc_points": 8.8,
   "tasks_up": 16,
   "tasks_down": 7,
   "tasks_tied": 17,
   "p_exact": 0.052896,
   "effect_mean_score_points": 9.2,
   "mean_score_p_mc": 0.02714,
   "holm": {
    "p": 0.052896,
    "alpha": 0.025,
    "rejected": false
   },
   "reading": "NOT DETECTED (no effect >= the MDE detected; not 'no effect')"
  }
 },
 "per_task_fc_diff_A1": {
  "t01": 0,
  "t02": 0,
  "t03": 2,
  "t04": 0,
  "t05": 0,
  "t06": 0,
  "t07": 0,
  "t08": 0,
  "t09": 0,
  "t10": 1,
  "t11": 1,
  "t12": -1,
  "t13": 2,
  "t14": 1,
  "t15": 0,
  "t16": 0,
  "t17": 0,
  "t18": 1,
  "t19": -1,
  "t20": -1,
  "t21": 0,
  "t22": 2,
  "t23": -3,
  "t24": -1,
  "t25": -1,
  "t26": 2,
  "t27": 0,
  "t28": 0,
  "t29": 2,
  "t30": 1,
  "t31": -2,
  "t32": 1,
  "t33": 0,
  "t34": -1,
  "t35": 0,
  "t36": 0,
  "t37": 0,
  "t38": 1,
  "t39": 2,
  "t40": 2
 },
 "per_task_fc_diff_A2": {
  "t01": 1,
  "t02": -2,
  "t03": 1,
  "t04": 0,
  "t05": 0,
  "t06": 0,
  "t07": 0,
  "t08": 0,
  "t09": 0,
  "t10": 1,
  "t11": 0,
  "t12": 1,
  "t13": -1,
  "t14": 2,
  "t15": 0,
  "t16": 1,
  "t17": -1,
  "t18": 1,
  "t19": 1,
  "t20": -1,
  "t21": 2,
  "t22": 2,
  "t23": 2,
  "t24": -1,
  "t25": 0,
  "t26": 0,
  "t27": 0,
  "t28": 1,
  "t29": 0,
  "t30": -1,
  "t31": 1,
  "t32": 1,
  "t33": 0,
  "t34": 0,
  "t35": 0,
  "t36": 0,
  "t37": 0,
  "t38": 3,
  "t39": 1,
  "t40": -1
 },
 "exploratory": {
  "H2 - P": {
   "effect_fc_points": 8.1,
   "tasks_up": 14,
   "tasks_down": 6,
   "tasks_tied": 20,
   "p_exact": 0.092222,
   "effect_mean_score_points": 7.4
  },
  "L - H1": {
   "effect_fc_points": 10.6,
   "tasks_up": 14,
   "tasks_down": 7,
   "tasks_tied": 19,
   "p_exact": 0.062788,
   "effect_mean_score_points": 9.6
  },
  "L - P (v5, recomputed)": {
   "effect_fc_points": 16.9,
   "tasks_up": 21,
   "tasks_down": 4,
   "tasks_tied": 15,
   "p_exact": 0.000328,
   "effect_mean_score_points": 16.6
  },
  "process": {
   "P": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 4.64,
    "timeouts": 0,
    "ran_out_of_turns": 6,
    "mean_chars_printed_per_turn": 401.8,
    "mean_secs_per_run": 46.2,
    "max_secs_per_run": 978.0,
    "subcalls_attempted": 0,
    "subcalls_completed": 0,
    "subcalls_failed": 0,
    "subcalls_blocked": 0,
    "runs_with_completed_subcall": 0,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   },
   "L": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 4.75,
    "timeouts": 0,
    "ran_out_of_turns": 2,
    "mean_chars_printed_per_turn": 998.8,
    "mean_secs_per_run": 61.5,
    "max_secs_per_run": 825.8,
    "subcalls_attempted": 12721,
    "subcalls_completed": 0,
    "subcalls_failed": 0,
    "subcalls_blocked": 12721,
    "runs_with_completed_subcall": 0,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   },
   "H1": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 4.64,
    "timeouts": 0,
    "ran_out_of_turns": 8,
    "mean_chars_printed_per_turn": 1008.6,
    "mean_secs_per_run": 72.5,
    "max_secs_per_run": 997.0,
    "subcalls_attempted": 0,
    "subcalls_completed": 0,
    "subcalls_failed": 0,
    "subcalls_blocked": 0,
    "runs_with_completed_subcall": 0,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   },
   "H2": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 7.22,
    "timeouts": 0,
    "ran_out_of_turns": 14,
    "mean_chars_printed_per_turn": 425.6,
    "mean_secs_per_run": 39.6,
    "max_secs_per_run": 211.7,
    "subcalls_attempted": 10897,
    "subcalls_completed": 0,
    "subcalls_failed": 0,
    "subcalls_blocked": 10897,
    "runs_with_completed_subcall": 0,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   }
  },
  "bare_expression_blocks": {
   "P": {
    "code_blocks": 733,
    "bare_expression_blocks": 168,
    "unparsable_blocks": 18,
    "share_of_blocks_pct": 22.9,
    "mean_share_per_run_pct": 18.1,
    "runs_with_bare_block": 66,
    "runs_without_trajectory": 0
   },
   "L": {
    "code_blocks": 739,
    "bare_expression_blocks": 130,
    "unparsable_blocks": 8,
    "share_of_blocks_pct": 17.6,
    "mean_share_per_run_pct": 15.1,
    "runs_with_bare_block": 61,
    "runs_without_trajectory": 0
   },
   "H1": {
    "code_blocks": 801,
    "bare_expression_blocks": 103,
    "unparsable_blocks": 19,
    "share_of_blocks_pct": 12.9,
    "mean_share_per_run_pct": 9.1,
    "runs_with_bare_block": 32,
    "runs_without_trajectory": 0
   },
   "H2": {
    "code_blocks": 1077,
    "bare_expression_blocks": 163,
    "unparsable_blocks": 7,
    "share_of_blocks_pct": 15.1,
    "mean_share_per_run_pct": 15.3,
    "runs_with_bare_block": 76,
    "runs_without_trajectory": 0
   }
  },
  "per_window": {
   "window 12": {
    "tasks": 20,
    "P": 20.0,
    "L": 33.8,
    "H1": 26.2,
    "H2": 28.8,
    "A1 = H1 - P": {
     "effect_fc_points": 6.2,
     "tasks_up": 6,
     "tasks_down": 3,
     "tasks_tied": 11,
     "p_exact": 0.3125,
     "effect_mean_score_points": 8.0
    },
    "A2 = L - H2": {
     "effect_fc_points": 5.0,
     "tasks_up": 8,
     "tasks_down": 4,
     "tasks_tied": 8,
     "p_exact": 0.48877,
     "effect_mean_score_points": 6.2
    }
   },
   "window 13": {
    "tasks": 20,
    "P": 30.0,
    "L": 50.0,
    "H1": 36.2,
    "H2": 37.5,
    "A1 = H1 - P": {
     "effect_fc_points": 6.2,
     "tasks_up": 8,
     "tasks_down": 5,
     "tasks_tied": 7,
     "p_exact": 0.531738,
     "effect_mean_score_points": 6.0
    },
    "A2 = L - H2": {
     "effect_fc_points": 12.5,
     "tasks_up": 8,
     "tasks_down": 3,
     "tasks_tied": 9,
     "p_exact": 0.086914,
     "effect_mean_score_points": 12.2
    }
   }
  }
 }
}
A1 = H1 - P (40 tasks x 4 seeds): +6.2 points, 14 up / 8 down / 18 tied, exact p = 0.223943, Holm alpha 0.05 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); mean score +7.0, p = 0.137999
A2 = L - H2 (40 tasks x 4 seeds): +8.8 points, 16 up / 7 down / 17 tied, exact p = 0.052896, Holm alpha 0.025 -> NOT DETECTED (no effect >= the MDE detected; not 'no effect'); mean score +9.2, p = 0.027140
determinism check: passed; controls: v5 P and L (reused)
```
