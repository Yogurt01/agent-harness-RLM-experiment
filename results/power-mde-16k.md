# Power and minimum detectable effect at 16K (offline analysis)

## Pre-registered interpretation (written before any computation)
- D1 MDE at 20 tasks x 2 seeds <= 15 points (fully correct): current design adequate for option H.
- D1 MDE > 25 points: current design inadequate; option H must not be run as planned.
- If no design costing <= 5 GPU-h reaches D2 MDE <= 20 points: the Δ part of Gap 1 is not testable
  on this setup at 16K.
- Anything in between: report as "marginal", no verdict.

---

**Date:** 2026-10-26. **Cost:** 0 GPU-h, no Kaggle push, no network calls; Python standard library only (numpy and scipy are not in the venv). **Script:** `experiments/rlm-repro/tools/power_mde.py` (RNG seed 20261026; 2,000 simulations per cell; 999 sign-flip permutations for the mean-score test; runtime 312 s). **Table:** [tables/power_mde_16k.csv](tables/power_mde_16k.csv) (one row per design × test × variance case × tasks × seeds, with the full power curve). Labels: [Src] source with locator, [Syn] synthesis, [Hyp] hypothesis or model assumption, [OQ] open question, [Unv] unverified.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here and are not evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

**What this analysis is.** It estimates the *sensitivity* of planned designs under a stated model. It says nothing about whether any effect exists. Privacy: only the run, task, configuration, seed and score columns of `metrics.csv` were read; from `tools/oolong_val_meta.json` only dataset, context length, context window and answer type (counts only). Tasks are anonymous (t01–t20, sorted by task id); no dataset text, gold answers, responses or prompts appear here.

## Verdict against the pre-registered interpretation
- **D1 (option H as planned, 20 tasks × 2 seeds): MDE 32.1 points under the pre-registered rule** (29.1 with an exact paired sign-flip test, 26.6 with the mean-score permutation test). All exceed 25 points. **Verdict: the current design is inadequate; option H must not be run as planned.** [Syn]
- **D2 (Gap 1 interaction): the only design at ≤ 5 GPU-h is 20 tasks × 2 seeds (3.58–3.64 GPU-h), with MDE 37.8 points (exact permutation, base variance) to 41.2 points (1.5× depth-1 variance).** Even reusing the existing v4 depth-0 runs (20K and 500 characters, seeds 1–2; depth-1 runs only, 2.51–2.54 GPU-h) leaves the MDE unchanged. The smallest D2 MDE ≤ 20 points needs 40 tasks × 4 seeds (18.0 points, 14.11–14.28 GPU-h) or 50 tasks × 4 seeds (16.1 points, 17.62–17.82 GPU-h). **Verdict: the Δ part of Gap 1 is not testable on this setup at 16K.** [Syn]

**Scope of the two verdicts (clarification; the verdicts themselves are unchanged).**
- **D2 models a knob that acts at both depths**, so that all four cells (2 settings × 2 depths) are run and the test is the difference of differences: the truncation length (option F) and the iteration cap (option G) of [docs/phase1-evidence-plan.md](../docs/phase1-evidence-plan.md). The D2 verdict applies to those designs. [Syn]
- **The phase1 §9b design (option H plus Step A, with the depth-1 runs shared)** is statistically a D1 design [Syn]: with depth 1 common to both prompt settings, Δ_P − Δ_L = (d1 − d0(P)) − (d1 − d0(L)) = d0(L) − d0(P), so the depth-1 runs cancel and the test is the two-arm depth-0 comparison. Its MDE is the D1 row: for example 40 tasks × 4 seeds, 13.0 points at 4.13–4.20 GPU-h for the depth-0 runs (before arm L's possible 1.5× slowdown, `LOG.md:543`), plus the cost of Step A, which then measures the level of Δ but does not enter the test. The D1 verdict ("inadequate as planned") applies to 20 × 2 only; at 40 × 4 the prompt part of Gap 1 is testable at the ≤ 15-point level. [Syn]

## Step 1: inventory and checks [Src]
| Check | Result |
|---|---|
| Aggregates recomputed for v2 depth 0, v3 depth 0 and all 8 v4 configurations (fully correct, mean score ×100) | **0 mismatches** against `results/tables/configurations_v1_v4.csv` and `LOG.md:223-224, 296-303` |
| v4 runs score-identical per task to the same-seed 20K run | 2000:1 **20/20**, 5000:1 **20/20**, 5000:2 **20/20**; 2000:2 18/20; 500:1 13/20; 500:2 15/20 |
| Identity at response level | not re-checked (responses are outside the permitted columns); `LOG.md:313` reports identical root responses for 2000:1, 5000:1, 5000:2 (20/20), 2000:2 (18/20), 500 (9/20 and 12/20). Score identity is consistent with this |
| Independent replicates of the 4B 20K depth-0 configuration | **3**: v3 depth 0 (unseeded, other session), v4 20000:1, v4 20000:2. The 2000/5000 runs are copies, not replicates; v4 20K seeds 1 and 2 are score-identical on 9/20 tasks |
| Context windows used by the 20 tasks | **2** (9 and 11 tasks) |
| Tasks per answer type (20 tasks) | COMPARISON 11, NUMERIC 7, LABEL 1, USER 1 (matches `LOG.md:112`) |
| trec_coarse tasks at `context_len` 16384 in the validation metadata | **50, in 2 context windows (25 + 25)**: 30 extra tasks available (COMPARISON 27, NUMERIC 14, LABEL 6, USER 3 over all 50) |

Consequence: the task grid stops at 50 (all available); 60 and 100 tasks are not possible at 16K. [Src]

## Step 2: per-task heterogeneity (3 independent replicates) [Src]
| Summary | Value |
|---|---|
| Tasks never fully correct / always / mixed | **12 / 1 / 7** |
| Variance of task means (fully correct; includes replicate noise / 3) | 0.0865 |
| Mean within-task replicate variance (fully correct) | 0.1167 |
| Implied between-task variance (0.0865 − 0.1167/3) | 0.048 [Syn] |
| Same, mean score | 0.0862 / 0.1167 (nearly identical to fully correct) |
| Mean score on non-1 runs (pooled) | 0.001: partial credit is almost absent at depth 0 |
| Secondary: Qwen3-8B depth 0 (v2) | 5/20 fully correct; 4 of those 5 tasks were solved at least once by Qwen3-4B |

Per anonymous task (t01–t20 sorted by task id; 3 replicates; the fully correct counts sum to 12 = 5 + 3 + 4) [Src]:

| Task | t01 | t02 | t03 | t04 | t05 | t06 | t07 | t08 | t09 | t10 | t11 | t12 | t13 | t14 | t15 | t16 | t17 | t18 | t19 | t20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fully correct (of 3) | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 3 | 2 |
| Mean score | 0.00 | 0.33 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.33 | 0.33 | 0.67 | 0.00 | 0.33 | 0.00 | 0.33 | 0.01 | 0.00 | 1.00 | 0.67 |

**Reading [Syn]:** most of the variability is within tasks, between replicates, and 12 of 20 tasks are effectively at the floor. Mean score carries no extra information because failures score about 0.

## Step 3: simulation model and assumptions [Hyp]
1. **Task success probability:** p_i ~ Beta(a, b) fitted by beta-binomial maximum likelihood to the 3-replicate counts: **a = 0.544, b = 2.175** (mean 0.20, concentration 2.72; J-shaped, many tasks near 0). Observed tasks use their posterior Beta(a + k_i, b + 3 − k_i), redrawn in every simulation; tasks beyond the 20 are drawn from the prior.
2. **Effect:** an additive log-odds shift δ on every task of the treated arm (D1) or of one cell (D2: depth 0, setting 2), reported as the expected change in fully-correct points (100 × mean_i(q_i − p_i)), positive direction. δ grid 0–6.5; MDE = effect where power first reaches 0.80 (linear interpolation; Monte Carlo SE ≈ 0.1–0.6 points).
3. **Mean score:** score 1 on success; on failure a draw from the task's observed non-1 replicate scores (pooled over tasks if none).
4. **Independence:** runs are independent given p_i (arms diverge fully). For option H this is accurate: the two arms use different system prompts, so their trajectories differ from turn 1. It is conservative (the MDE is overstated) only for knobs that bind late, such as the truncation length, where seeded runs share every turn up to the first truncated one (`LOG.md:313`) and paired tests gain power from that shared prefix.
5. **D2 depth 1:** no reliable depth-1 noise exists; depth-1 cells use the same p_i as depth 0 (base case). Sensitivity "1.5× variance": depth-1 cells get extra setting-specific task-level log-odds noise N(0, τ²) with **τ = 1.39**, calibrated so that the mean per-task variance of a 2-seed depth-1 cell is 1.5× that of depth 0.
6. **Window clustering:** with only 2 windows a window effect cannot be estimated [OQ]. The sensitivity case resamples the 20 observed tasks by window (with replacement); with 2 windows this resampling is **not informative** (every draw can only combine copies of the same two windows), so its numbers (in the CSV, rows `window_resample`; within 1.3 points of the base case) are kept for completeness and are **not evidence of robustness** to window clustering.
7. **Tests:** D1 (a) the pre-registered rule of phase1 §4a/4b (reference range 3–5 of 20, threshold 4 tasks; scaled proportionally above 20 tasks [Hyp]); (b) exact two-sided sign test and exact paired sign-flip permutation test on seed-averaged fully correct; (c) Monte Carlo paired sign-flip permutation on seed-averaged mean score. D2 uses (b) and (c) on the per-task difference of differences.

## Results: MDE (fully-correct points), false-positive rate, cost
GPU-h = runs × (45 s depth 0, 110 s depth 1) + 4–6 min setup per started 3 h session [Src] `LOG.md:356`; [Hyp] session length. Option H's arm L may run up to 1.5× slower (`LOG.md:543`), so D1 costs are lower bounds.

**D1 (two depth-0 arms; option H-like)**
| Tasks × seeds | Rule (a) | Sign test | Exact permutation (fc) | Permutation (mean score) | FPR (rule / perm fc / perm score) | GPU-h |
|---|---|---|---|---|---|---|
| **20 × 2 (as planned)** | **32.1** | 30.8 | **29.1** | 26.6 | 0.000 / 0.014 / 0.044 | 1.07–1.10 |
| 20 × 4 | 27.5 | 22.3 | 19.8 | 18.8 | 0.000 / 0.027 / 0.046 | 2.07–2.10 |
| 40 × 2 | 25.7 | 19.8 | 19.3 | 18.2 | 0.000 / 0.027 / 0.048 | 2.07–2.10 |
| 40 × 4 | 25.5 | 14.6 | **13.0** | 12.7 | 0.000 / 0.032 / 0.044 | 4.13–4.20 |
| 50 × 2 | 25.6 | 17.9 | 17.2 | 16.1 | 0.000 / 0.032 / 0.054 | 2.57–2.60 |
| 50 × 4 | 25.4 | 12.6 | 11.8 | 11.6 | 0.000 / 0.035 / 0.049 | 5.13–5.20 |

**D2 (2 settings × 2 depths; difference of differences), exact permutation on fully correct (base / 1.5× depth-1 variance); mean-score permutation in brackets**
| Tasks × seeds | MDE base | MDE 1.5× | FPR base / 1.5× (perm fc) | GPU-h |
|---|---|---|---|---|
| **20 × 2** | **37.8** [35.1] | 41.2 [38.6] | 0.029 / 0.029 | 3.58–3.64 |
| 20 × 4 | 26.6 [25.5] | 31.4 [29.6] | 0.029 / 0.034 | 7.09–7.19 |
| 40 × 2 | 25.2 [24.0] | 27.5 [26.6] | 0.025 / 0.029 | 7.09–7.19 |
| 40 × 4 | **18.0** [17.4] | 20.6 [20.1] | 0.040 / 0.033 | 14.11–14.28 |
| 50 × 2 | 22.4 [21.3] | 24.4 [23.4] | 0.036 / 0.037 | 8.81–8.91 |
| 50 × 4 | 16.1 [15.5] | 19.0 [18.6] | 0.036 / 0.048 | 17.62–17.82 |

**False-positive rates [Src, simulation]:** the rule and the exact tests stay below 0.05 in every cell (rule 0.000–0.001; exact tests 0.014–0.048), i.e. they are conservative. The Monte Carlo mean-score test ranges 0.040–0.061 (Monte Carlo SE ≈ 0.005); 6 of 22 cells are above 0.05, and most of these excesses (0.052–0.056) are within about 1–2 Monte Carlo SE of 0.05; the worst (D2 50 × 4 at 1.5× variance, 0.061) is about 2 SE above. Its slightly lower MDEs partly reflect a less conservative test, not more information.

**Negative direction [Src, simulation]:** with a base rate near 20%, the largest possible drop is about 20 points; even a collapse to 0 (δ = −8, −19.9 points) is detected with power only 0.66 at 20 × 2 (exact tests) and 0.96–0.97 at 20 × 4.

## Which change lowers the MDE most per GPU-h [Syn]
| Change (from D1 20 × 2, exact permutation, 29.1 points, 1.07–1.10 GPU-h) | MDE | Extra GPU-h | Points per extra GPU-h |
|---|---|---|---|
| Analysis: pre-registered rule → exact paired permutation | 32.1 → 29.1 | 0 | free; and the rule's MDE cannot fall below about 25 points at any size, because its threshold is fixed at 20 points |
| Outcome: fully correct → mean score | 29.1 → 26.6 | 0 | free but not real information (failure scores ≈ 0; less conservative test) |
| Seeds 2 → 4 (2.07–2.10 GPU-h) | 19.8 | +1.00 | 9.3 |
| Tasks 20 → 40 (2.07–2.10 GPU-h) | 19.3 | +1.00 | 9.8 |
| Tasks 20 → 50 (2.57–2.60 GPU-h) | 17.2 | +1.50 | 7.9 |
| Tasks 40 and seeds 4 (4.13–4.20 GPU-h) | 13.0 | +3.06–3.10 | 5.2–5.3 |

For D2 (37.8 points at 3.58–3.64 GPU-h): 4 seeds gives 26.6 (7.09–7.19 GPU-h, +3.51–3.55, 3.2 points per GPU-h); 40 tasks gives 25.2 (7.09–7.19 GPU-h, +3.51–3.55, 3.5–3.6 points per GPU-h). **More tasks and more seeds are about equally efficient; tasks slightly more so, but the task pool ends at 50, all in the same 2 windows.** [Syn]

## What this analysis cannot show
- Whether any effect exists, or its direction; it only estimates sensitivity. [Syn]
- Effects that change partial credit or turn counts without changing success. [Hyp]
- Real depth-1 noise: none of the existing depth-1 data is usable (batching bug); the 1.5× case is a guess. [Hyp]
- Heterogeneous effects (e.g. a prompt that helps some tasks and hurts others): a uniform log-odds shift was assumed. [Hyp]
- Cross-session differences: v3 (unseeded, other session) is treated as an exchangeable replicate. [Hyp]
- Window effects: only 2 windows exist, so the dependence of tasks within a window is not estimable. [OQ]
- Anything about inputs past 16K, other models, or the papers' settings. [Syn]
