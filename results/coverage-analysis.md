# Information access: context coverage per run (exploratory, 2026-11-02)

**Status: EXPLORATORY, observational, 0 GPU-h.** Computed after all confirmatory analyses from existing trajectories; no confirmatory claim, and every confirmatory result stays as reported. Tool `experiments/rlm-repro/tools/coverage_analysis.py`; full aggregate output `experiments/rlm-repro/outputs/coverage_analysis.txt`. [Src]

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src], [Syn], [Hyp], [OQ], [Unv]. Aggregates only: no context lines, questions, answers, prompts or model text appear here or in the tool's output.

## Question
How much of a task's context does each arm actually expose to a model, and does that exposure go with correct answers or explain the arm differences of Phase 1 ([phase1-summary.md](phase1-summary.md))?

## Permutation unit of the confirmatory tests (checked in code)
Every confirmatory test uses the **task** as its unit: seeds are summed per task and arm, and the null distribution flips the sign of each task's difference once; runs are never treated as independent. [Src] `tools/h_analysis.py` (`fc`, `D = [fc[(t, a.treat)] - fc[(t, a.control)] for t in complete]`, `exact_signflip_p(D)`); `tools/stepa_analysis.py` (`compare`: `D` per task, `exact_p(D)`; `mc_p` on the per-task `E`), used through `sa.compare` / `sa.mc_p` by `pclean_analysis.py`, `h131k_analysis.py` and `stepa131k_analysis.py`. A clarifying sentence was added to G1 in [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md).

## Definitions [Src] (tool docstring)
- **Data:** 16K = arms P and L (v5), P' (arm P' run), d1 (Step A); 131K = P' and L (H-131K + fill-in), d1 (Step A-131K, versions 11 + 12). 40 tasks × seeds 1–4 per arm; first executed copy of a run id.
- **Context lines:** the lines of the task's REPL variable `context` (serialized in every trajectory) that contain "|| Instance:" and are at least 40 characters long after stripping; duplicates counted once. 388 per task at 16K, 3,182 per task at 131K.
- **a. Root coverage:** fraction of context lines whose exact text occurs as a contiguous substring of what the root was shown: the user messages of all its prompts (REPL output after the library's 20,000-character cut per block). A line cut at the boundary does not count; the last turn's output, which the root never saw, is not included.
- **b. Sub-call coverage (depth 1):** fraction of context lines whose exact text occurs in the prompt of at least one completed sub-call.
- **c. Total coverage:** union of a and b (= a at depth 0).
- **Instance-text variant (looser):** a line counts if only its instance text (after "|| Instance:", ≥ 20 characters) occurs, e.g. in a per-question sub-call prompt.
- **Statistics:** mean and median; fully-correct rate by quartile thresholds of the arm's own values (intervals (lo, hi]; bins merged where thresholds tie, so a label can be skipped); conditional logistic regression with the **task as stratum** (exact conditional likelihood), coverage per 1 percentage point, Wald 95% intervals.

## Validation [Src]
- Context source: identical in all 1,118 runs of the same task (0 differences); at 131K equal to the shard text for 40 of 40 tasks (shard 00007, re-downloaded and verified on 2026-11-01). The 16K shard was not re-read (no network); the 16K contexts come from the trajectories only.
- Completed sub-calls in the trajectories equal the runner's `subcalls_completed` in 320 of 320 depth-1 runs.
- Matcher: on 6 sample runs, the anchored matcher, a plain substring search and whole-line set membership gave the same counts (one run 16 / 16 / 15; the whole-line method misses a line printed with other text on the same output line [Hyp]).
- By hand (counts only), from each run's own code and output: a 16K L run printed the first 2,000 characters of the context, which contain 15 complete context lines → 15 matched; a 131K L run, the same print, 16 → 16; a 16K d1 run printed 1,000 characters (5 marker lines shown, the last cut → 4 matched) and sent all lines to sub-calls in batches of 20 → b = 388 / 388; a 131K d1 run printed 10 lines (6 context lines → 6 matched) and sent all lines in batches of 20 → b = 3,182 / 3,182.
- Excluded: 2 runs whose downloaded trajectory file is a 332-byte HTML error page instead of JSON lines (16K P' and 131K L, one run each), so those arms have 159 runs here and their fully-correct rates differ slightly from the confirmatory ones (27.0 vs. 26.9; 28.9 vs. 28.8).

## Coverage per arm
Mean / median coverage in percent (runs at 0%, runs at 100%). [Src]

| Arm | Runs | Fully correct % | a. root | b. sub-call | c. total | instance-text total |
|---|---|---|---|---|---|---|
| 16K P | 160 | 25.0 | 0.9 / 0.0 (85, 0) | – | = a | 1.1 / 0.3 (79, 0) |
| 16K P' | 159 | 27.0 | 1.4 / 0.0 (80, 0) | – | = a | 2.6 / 0.3 (79, 0) |
| 16K L | 160 | 41.9 | 3.4 / 3.9 (5, 0) | – | = a | 3.6 / 3.6 (5, 0) |
| 16K d1 | 160 | 38.1 | 3.4 / 3.9 (5, 0) | 6.3 / 0.0 (149, 10) | 9.5 / 3.9 (5, 10) | 27.8 / 3.9 (4, 0) |
| 131K P' | 160 | 18.8 | 0.2 / 0.0 (78, 0) | – | = a | 0.5 / 0.0 (84, 0) |
| 131K L | 159 | 28.9 | 0.7 / 0.5 (6, 0) | – | = a | 1.3 / 1.1 (4, 0) |
| 131K d1 | 160 | 34.4 | 0.7 / 0.5 (6, 0) | 12.5 / 0.0 (134, 7) | 13.1 / 0.5 (6, 7) | 35.6 / 2.3 (3, 0) |

[Syn] **Exposure is low in every arm.** The root reads a few dozen lines at most and handles the rest of the context with code (splitting, pattern matching, counting) that this measure does not see. P and P' print less of the context than L (at 16K about half the P runs show no complete line). Depth 1 adds full-line sub-call coverage in a minority of runs (b > 0 in 11 of 160 runs at 16K and 26 of 160 at 131K), while the instance-text variant has sub-call coverage above 0 in 76 (16K) and 100 (131K) runs: many sub-calls carried single questions without the rest of the line. The identical root-coverage summaries of L and d1 fit identical early turns (same prompt and seeds) [Hyp].

**Strict vs. question-text coverage (follow-up, 2026-11-02).** Mean / median coverage in percent (runs at 0%); the question-text variant counts a line when its instance text alone (≥ 20 characters) occurs. Both variants are from the same run of the tool (`outputs/coverage_analysis.txt`, keys `a`/`b`/`c` and `inst_a`/`inst_b`/`inst_c`). [Src]

| Arm | a. root, strict | a. root, question text | b. sub-call, strict | b. sub-call, question text | c. total, strict | c. total, question text |
|---|---|---|---|---|---|---|
| 16K P | 0.9 / 0.0 (85) | 1.1 / 0.3 (79) | – | – | = a | = a |
| 16K P' | 1.4 / 0.0 (80) | 2.6 / 0.3 (79) | – | – | = a | = a |
| 16K L | 3.4 / 3.9 (5) | 3.6 / 3.6 (5) | – | – | = a | = a |
| 16K d1 | 3.4 / 3.9 (5) | 3.6 / 3.6 (5) | 6.3 / 0.0 (149) | 25.7 / 0.0 (84) | 9.5 / 3.9 (5) | 27.8 / 3.9 (4) |
| 131K P' | 0.2 / 0.0 (78) | 0.5 / 0.0 (84) | – | – | = a | = a |
| 131K L | 0.7 / 0.5 (6) | 1.3 / 1.1 (4) | – | – | = a | = a |
| 131K d1 | 0.7 / 0.5 (6) | 1.4 / 1.1 (5) | 12.5 / 0.0 (134) | 34.9 / 1.1 (60) | 13.1 / 0.5 (6) | 35.6 / 2.3 (3) |

[Syn] The two variants differ little for the root (at most +1.2 points on average), because the roots print whole lines when they print context at all. They differ strongly for depth-1 sub-calls: by question text, sub-calls reach on average 25.7% (16K) and 34.9% (131K) of a task's questions, against 6.3% and 12.5% by full line, and only 84 (16K) and 60 (131K) of 160 runs have no sub-call question coverage. The typical depth-1 sub-call carries questions without their date and user fields (see [mechanism-analysis.md](mechanism-analysis.md) for the strategies). The question-text variant never reaches 100% (the strict one does in 10 and 7 runs), because lines whose question text is shorter than 20 characters cannot match by construction; the same lines explain why a run can count more lines strictly than by question text (e.g. 131K P': 78 vs. 84 runs at 0%). [Syn]

## Fully correct by coverage bins (within arm)
Bin, range of coverage in percent → runs, fully correct %. [Src]

| Arm | Coverage | Bins: range % → runs, fully correct % |
|---|---|---|
| 16K P | a | Q1 [0.0, 0.0] → 85, 23.5; Q3 [0.0, 1.5] → 65, 26.2; Q4 [1.5, 38.7] → 10, 30.0 |
| 16K P' | a | Q1 [0.0, 0.0] → 80, 26.2; Q3 [0.0, 1.5] → 62, 29.0; Q4 [1.5, 24.7] → 17, 23.5 |
| 16K L | a | Q1 [0.0, 1.3] → 43, 32.6; Q2 [1.3, 3.9] → 96, 41.7; Q4 [3.9, 17.0] → 21, 61.9 |
| 16K d1 | c | Q1 [0.0, 1.5] → 47, 31.9; Q2 [1.5, 3.9] → 84, 39.3; Q4 [3.9, 100.0] → 29, 44.8 |
| 16K d1 | a | Q1 [0.0, 1.3] → 42, 28.6; Q2 [1.3, 3.9] → 97, 38.1; Q4 [3.9, 17.0] → 21, 57.1 |
| 131K P' | a | Q1 [0.0, 0.0] → 78, 21.8; Q2 [0.0, 0.0] → 17, 23.5; Q3 [0.0, 0.2] → 45, 6.7; Q4 [0.2, 5.8] → 20, 30.0 |
| 131K L | a | Q1 [0.0, 0.4] → 76, 28.9; Q2 [0.4, 0.5] → 4, 50.0; Q3 [0.5, 0.8] → 40, 17.5; Q4 [0.8, 3.4] → 39, 38.5 |
| 131K d1 | c | Q1 [0.0, 0.4] → 64, 35.9; Q2 [0.4, 0.5] → 20, 15.0; Q3 [0.5, 1.4] → 41, 48.8; Q4 [1.4, 100.0] → 35, 25.7 |
| 131K d1 | a | Q1 [0.0, 0.4] → 77, 35.1; Q2 [0.4, 0.5] → 5, 40.0; Q3 [0.5, 0.8] → 39, 28.2; Q4 [0.8, 3.4] → 39, 38.5 |

## Within-arm association: conditional logistic regression (task = stratum)
| Arm | Coverage | Informative tasks | OR per 1 point [95% CI] | p (Wald) |
|---|---|---|---|---|
| 16K P | a | 25 | 0.918 [0.785, 1.074] | 0.2851 |
| 16K P' | a | 19 | 1.191 [0.929, 1.528] | 0.1681 |
| 16K L | a | 22 | 1.299 [0.996, 1.693] | 0.0533 |
| 16K d1 | c | 20 | 1.004 [0.977, 1.033] | 0.7545 |
| 16K d1 | a | 20 | 1.387 [0.984, 1.957] | 0.0621 |
| 131K P' | a | 18 | 3.768 [0.118, 120.748] | 0.4533 |
| 131K L | a | 18 | 0.891 [0.451, 1.762] | 0.7412 |
| 131K d1 | c | 21 | 1.017 [0.994, 1.04] | 0.1556 |
| 131K d1 | a | 21 | 0.887 [0.474, 1.661] | 0.7089 |

[Syn] No clear association within any arm. Root coverage in L and d1 at 16K is borderline positive (odds ratio about 1.3–1.4 per percentage point, p ≈ 0.05–0.06); total coverage at depth 1 shows none (about 1.0 per point at both lengths), so runs whose sub-calls saw all lines were not more often correct. At 131K the root-coverage intervals are very wide because coverage barely varies.

## Arm differences at matched coverage
Conditional logistic regression, task = stratum, arm effect without and with total coverage (c; for d0 arms = a); for d1 vs. L also with root coverage a. [Src]

| Comparison | Informative tasks | OR arm, unadjusted [95% CI]; p | OR arm, adjusted for coverage [95% CI]; p | OR coverage per 1 point [95% CI]; p |
|---|---|---|---|---|
| 16K: L vs P | 30 | 2.915 [1.637, 5.19]; 0.0003 | 3.025 [1.61, 5.681]; 0.0006 | 0.986 [0.897, 1.084]; 0.7766 |
| 16K: L vs P' | 28 | 2.492 [1.418, 4.379]; 0.0015 | 1.536 [0.758, 3.112]; 0.2338 | 1.244 [1.042, 1.485]; 0.0159 |
| 16K: d1 vs L | 25 | 0.757 [0.415, 1.378]; 0.3618 | 0.746 [0.408, 1.364]; 0.341 | 1.006 [0.975, 1.037]; 0.7177 |
| 16K: d1 vs L (root coverage a) | 25 | (as above) | 0.751 [0.406, 1.39]; 0.3621 | 1.38 [1.111, 1.715]; 0.0036 |
| 131K: L vs P' | 25 | 2.011 [1.116, 3.623]; 0.0201 | 1.57 [0.813, 3.032]; 0.1791 | 1.473 [0.953, 2.276]; 0.0815 |
| 131K: d1 vs L | 25 | 1.52 [0.832, 2.776]; 0.1728 | 1.439 [0.778, 2.663]; 0.2466 | 1.008 [0.989, 1.027]; 0.4227 |
| 131K: d1 vs L (root coverage a) | 25 | (as above) | 1.52 [0.832, 2.777]; 0.1731 | 0.878 [0.545, 1.415]; 0.5942 |

Pooled-quartile bins (both arms' runs pooled for the thresholds). [Src]

**16K: L vs P** (pooled bins of total coverage)

| Bin (range %) | P: runs, fully correct % | L: runs, fully correct % |
|---|---|---|
| Q1 [0.0, 0.0] | 85, 23.5 | 5, 20.0 |
| Q2 [0.0, 1.5] | 65, 26.2 | 45, 37.8 |
| Q3 [1.5, 3.9] | 6, 33.3 | 89, 40.4 |
| Q4 [3.9, 38.7] | 4, 25.0 | 21, 61.9 |

**16K: L vs P'** (pooled bins of total coverage)

| Bin (range %) | P': runs, fully correct % | L: runs, fully correct % |
|---|---|---|
| Q1 [0.0, 0.0] | 80, 26.2 | 5, 20.0 |
| Q2 [0.0, 1.5] | 62, 29.0 | 45, 37.8 |
| Q3 [1.5, 3.9] | 8, 12.5 | 89, 40.4 |
| Q4 [3.9, 24.7] | 9, 33.3 | 21, 61.9 |

**16K: d1 vs L** (pooled bins of total coverage)

| Bin (range %) | L: runs, fully correct % | d1: runs, fully correct % |
|---|---|---|
| Q1 [0.0, 1.3] | 43, 32.6 | 40, 30.0 |
| Q2 [1.3, 3.9] | 96, 41.7 | 91, 39.6 |
| Q4 [3.9, 100.0] | 21, 61.9 | 29, 44.8 |

**131K: L vs P'** (pooled bins of total coverage)

| Bin (range %) | P': runs, fully correct % | L: runs, fully correct % |
|---|---|---|
| Q1 [0.0, 0.0] | 78, 21.8 | 6, 0.0 |
| Q2 [0.0, 0.2] | 62, 11.3 | 20, 35.0 |
| Q3 [0.2, 0.5] | 15, 20.0 | 77, 24.7 |
| Q4 [0.5, 5.8] | 5, 60.0 | 56, 35.7 |

**131K: d1 vs L** (pooled bins of total coverage)

| Bin (range %) | L: runs, fully correct % | d1: runs, fully correct % |
|---|---|---|
| Q1 [0.0, 0.4] | 76, 28.9 | 64, 35.9 |
| Q2 [0.4, 0.5] | 27, 14.8 | 20, 15.0 |
| Q3 [0.5, 1.4] | 44, 34.1 | 41, 48.8 |
| Q4 [1.4, 100.0] | 12, 41.7 | 35, 25.7 |
[Syn] **Prompt effects:** L's advantage over P at 16K is unchanged after adjusting for coverage (odds ratio 2.9 → 3.0), so it is not explained by how much context the root saw. Against P' the advantage shrinks (16K 2.5 → 1.5; 131K 2.0 → 1.6) and loses significance, with a positive coverage term. The two 16K comparisons disagree although P and P' differ by one sentence and have similar coverage, so the attenuation is not robust [Syn]. Coverage overlaps little between P-type arms and L (P runs sit mostly at 0%, L runs mostly above 1.3% at 16K), so matched bins rest on few runs. **Depth:** d1 vs. L is unchanged by adjustment at both lengths (16K 0.76 → 0.75; 131K 1.52 → 1.44): there is no sign that the (non-detected) recursion effect is masked or explained by coverage.

## Limits
- **Approximate measure:** exact-line matching misses reformatted or partial lines and counts only lines shown verbatim; the instance-text variant is looser and can count repeated question texts. Seen is not used: the measure says nothing about what the model did with a line, and it ignores access through code, which is how the roots mostly read the context. [Syn]
- **Observational, not causal:** coverage is a consequence of each arm's behaviour (a mediator); adjusting for it does not identify a causal effect, and the comparisons are not randomised on coverage. [Syn]
- **Two context windows per length:** tasks share 2 windows, and the conditional model treats the seeds of a task as independent given the task, so the Wald p-values are likely too small [Hyp]. The task-level confirmatory tests are unaffected.
- **Low base rates and few informative tasks:** 18–30 of 40 tasks have both correct and incorrect runs in a comparison; extreme bins hold few runs. [Src]
- One model, one read budget (20,000-character cut, 12 turns); different tasks at 16K and 131K. [Src]
- Exploratory and post hoc: many measures and comparisons, no multiplicity correction. [Syn]

## Open questions
1. A measure of programmatic access (which lines the root's code reads or aggregates) would capture the main access path; it needs an execution trace that the runs did not record. [OQ]
2. Does a larger forced exposure (e.g. a binding cut varied at depth 0 and depth 1) change correctness? That is Gap 1's untested read-budget part. [OQ]

## Pointers
- Tool and output: `experiments/rlm-repro/tools/coverage_analysis.py`, `experiments/rlm-repro/outputs/coverage_analysis.txt`.
- LOG.md: "Information access (coverage) analysis".
- Confirmatory results: [v5-option-h.md](v5-option-h.md), [stepA-depth1.md](stepA-depth1.md), [pclean.md](pclean.md), [h131k.md](h131k.md), [stepA131k.md](stepA131k.md).
