# Decomposition of T2 of the window replication (post-hoc, exploratory)

**Status: post-hoc, exploratory, descriptive only (no p-values, no tests, no confirmatory claim).** The plan and the script were committed before the script was run on the data (commit `37518f2`, 2026-11-05 20:33:56 +07; run 20:34:13 +07, once). Scope: the window replication (Kaggle version 15): Qwen3-4B-Instruct-2507, 16K, 8 context windows of 4 OOLONG-synth datasets (app_reviews, formality, negation, yahoo; test split), arms L (depth 0, library prompt, sub-calls blocked) and d1 (depth 1, library prompt), 40 tasks × 4 seeds = 160 pairs.

- **T2 = d1 − L = +4.375 points** (35/8), the pre-registered contrast, which was **not detected** (exact p = 0.118469; [window-replication.md](window-replication.md)). This file does not change that outcome.
- **All of T2 comes from the 45 pairs in which a sub-call was attempted** (+4.375: d1 better in 12, worse in 5, tied in 28). The 115 pairs without any sub-call contribute 0: every one of them is identical in L and d1.
- Within those 45, the 33 pairs whose d1 run made at least one completed single-question sub-call contribute +3.750, the other 12 pairs +0.625. By dataset, yahoo contributes +3.750 (19 pairs).
- **Determinism held:** 0 violations in all classes; 0 one-sided attempts.

[Src] `experiments/rlm-repro/outputs/wrep_t2_decomposition.txt`

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here. The depth-1 runs here are version 15's, with every depth-1 patch on.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).
- As for the window replication itself: absolute scores of these datasets are not comparable with the trec_coarse runs (dataset-neutral root instruction).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels, model responses, prompts or code appear here; only counts, points and dataset names. Paths in backticks are relative to `experiments/rlm-repro/`.

## Plan and method [Src]
- **Plan:** `LOG.md`, "T2 decomposition planned (post-hoc, exploratory; written before the decomposition was computed)", committed in `37518f2` together with the script `tools/wrep_t2_decomposition.py` (sha256 prefix `835e0007adac6a97`) and its test `tools/test_wrep_t2_decomposition.py` (15 / 15 on synthetic data). The plan was set after the window-replication results had been seen, so the decomposition is post hoc.
- **Data:** `outputs/wrep/wrep/results.jsonl` and its trajectories (first executed copy of a run id; recorded score whatever the status; fully correct = score 1.0); the four test shards, sha256 equal to version 15's `data_versions.json`, read in memory only.
- **Pair classes:** (a) no attempted sub-call in either run; (b) at least one, in d1 or blocked in L; within (b), (b1) the d1 run has at least one completed sub-call whose prompt contains exactly one context question with a gold label (the `OracleTable` rule used for the sub-call accuracy of the window replication), (b2) the rest.
- **Determinism:** (a) identical final response, iterations, attempted sub-calls, score and root response at every iteration; (b) the first iteration whose root response differs must come after the first sub-call iteration (the earliest iteration, in either run, whose code calls a sub-LM function, or that has completed sub-calls in d1). A divergence before it is a violation; one in that same iteration is counted as "unexpected (the root response is generated before the code runs)".
- **Contribution** of a class: 100 × (sum over its pairs of fully correct d1 − fully correct L) / 160; the contributions add up exactly to T2 (exact fractions; checked by the script).

## Classes [Src]
| Class | Pairs | Determinism violations | Contribution to T2 (points) | d1 better / worse / tied | Determinism outcomes |
|---|---|---|---|---|---|
| (a) no sub-call in either run | 115 | 0 | 0.000 | 0 / 0 / 115 | identical 115 |
| (b) at least one sub-call attempted | 45 | 0 | **+4.375** | 12 / 5 / 28 | diverge after the first sub-call iteration 34; no divergence 11 |
| (b1) d1 with a completed single-question sub-call | 33 | 0 | +3.750 | 10 / 4 / 19 | after 25; no divergence 8 |
| (b2) other pairs of (b) | 12 | 0 | +0.625 | 2 / 1 / 9 | after 9; no divergence 3 |
| **Sum (a) + (b1) + (b2)** | 160 | 0 | **+4.375 = T2** | 12 / 5 / 143 | |

No pair diverged in the first sub-call iteration itself ("unexpected": 0), and no pair of (b) lacked a detected sub-call iteration.

**Class (b) by dataset:**

| Dataset | Pairs in (b) | Contribution to T2 (points) | d1 better / worse / tied |
|---|---|---|---|
| app_reviews | 7 | +0.625 | 2 / 1 / 4 |
| formality | 12 | +0.625 | 1 / 0 / 11 |
| negation | 7 | −0.625 | 1 / 2 / 4 |
| yahoo | 19 | +3.750 | 8 / 2 / 9 |

## Diagnostics [Src]
- **One-sided attempts:** 0 pairs in which exactly one arm attempted a sub-call (0 expected under determinism). Runs with at least one attempt: L 45, d1 45, i.e. the same 45 pairs.
- **Static vs runtime in d1:** of the 45 d1 runs with a completed sub-call, the first iteration found statically (code calls a sub-LM function) equals the first iteration with completed `rlm_calls` in 44; the static one is earlier in 1 (an earlier iteration's code already contained a sub-LM call; why that iteration has no completed call is not checked [Unv]); later in 0; no static call found in 0.

## Independent recomputation [Src]
A scratch script written separately (no code from `tools/wrep_t2_decomposition.py` or the runner: plain string operations for the questions and gold labels from the shards, a regex instead of `ast` for the static calls) gives the same numbers: 160 pairs, T2 4.375, all three classes (pairs, contributions, better / worse / tied, determinism outcomes), the four per-dataset rows of (b), and both diagnostics.

## What the decomposition shows [Syn]
- Arithmetic, not inference: since the 115 pairs without sub-calls are identical in L and d1, the whole of T2 is the net of the 45 pairs with sub-calls (12 better, 5 worse). The single-question pairs carry most of it (+3.750), and most of that sits in one dataset (yahoo, +3.750 of class (b)).
- Within class (b), L is a run whose root tried to call a sub-model and was blocked, so the contrast there is sub-calls served vs. attempted and blocked, not vs. a depth-0 baseline that did not try to delegate.
- The determinism premise holds in these data: no pair diverged before its first sub-call, and none diverged in that iteration.
- The counts are small (17 non-tied pairs) and the pairs are not independent (tasks share windows, seeds share tasks); no test is attached, and the pre-registered reading of T2 ("as in Step A, no recursion effect ≥ the MDE detected on these windows") stands.

## Limits [Src]/[Syn]
- Post hoc: the classes were chosen after T2 was seen.
- The first sub-call iteration of L is found statically, because blocked calls are not logged per iteration; the d1 diagnostic (44 of 45 equal, 1 static earlier) shows the static rule matches the runtime one closely in d1.
- "Single-question" follows the `OracleTable` rule (exactly one context question with a gold label in the prompt); other sub-call kinds fall into (b2).
- One model, one length, 4 test-split datasets, 8 windows.

## Output (verbatim)
`outputs/wrep_t2_decomposition.txt`, as printed by the script (aggregates and dataset names only):

```text
post-hoc, exploratory; descriptive only (no p-values, no tests)
tasks 40; pairs with both runs 160; runs without trajectory: L 0, d1 0
pairs: 160; T2 = d1 - L = +4.3750 points (exact 35/8)
class | pairs | determinism violations | contribution to T2 (points) | d1 better / worse / tied | determinism outcomes
(a) no sub-call | 115 | 0 | +0.0000 | 0 / 0 / 115 | {'identical': 115}
(b) any sub-call | 45 | 0 | +4.3750 | 12 / 5 / 28 | {'diverges after the first sub-call iteration': 34, 'no divergence': 11}
  (b1) single-question sub-call in d1 | 33 | 0 | +3.7500 | 10 / 4 / 19 | {'diverges after the first sub-call iteration': 25, 'no divergence': 8}
  (b2) other | 12 | 0 | +0.6250 | 2 / 1 / 9 | {'diverges after the first sub-call iteration': 9, 'no divergence': 3}
sum of the class contributions: +4.3750 (exact 35/8); equals T2: True
class (b) per dataset | pairs | contribution to T2 (points) | d1 better / worse / tied
  app_reviews | 7 | +0.6250 | 2 / 1 / 4
  formality | 12 | +0.6250 | 1 / 0 / 11
  negation | 7 | -0.6250 | 1 / 2 / 4
  yahoo | 19 | +3.7500 | 8 / 2 / 9
diagnostic one-sided attempts: 0 pairs with >= 1 attempted sub-call in exactly one arm (0 expected if determinism holds); runs with >= 1 attempt: L 45, d1 45
diagnostic static vs runtime (d1 runs with a completed sub-call: 45): equal 44, static earlier 1, static later 0, no static call found 0
RESULT: all checks passed
```
