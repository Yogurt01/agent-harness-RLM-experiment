# Robustness: 95% intervals across finished experiments (post-hoc, exploratory)

**Status:** post-hoc and exploratory, computed on 2026-11-16 by `experiments/rlm-repro/tools/robustness_ci.py`, which was planned and committed before computing (`f9e6bcd`). No new test, no new p-value; no pre-registered reading changes. 0 GPU-h.

**Reliability statements** [Src] CLAUDE.md:
- The depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here.
- v1 has only 5 tasks; v4 is depth 0 only, and its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis; novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Method [Src]
- **Interval:** the paired task-level percentile bootstrap already used in the repository: `tools/stepa_exploratory.py` `bootstrap_ci`, B = 100,000, RNG seed 20261027. It is applied to the per-task difference of fully correct averaged over seeds 1–4.
- **Reproduction:** the script first reproduces the four intervals already printed in [stepA-depth1.md](stepA-depth1.md) and [pclean.md](pclean.md), exactly.
- **Midpoints:** every midpoint equals `outputs/findings_values.txt` or `outputs/rb_followup.txt`.
- **Data:** the arms are built by `tools/findings_values.py` and `tools/rb_analysis.py`, both unchanged, with each experiment's data rules.
- **Sensitivity:** for the window replication only, a window-level bootstrap (8 windows of 5 tasks resampled with replacement).
- **Cross-check:** an independent scratch script reproduced L − P, Δ_L (16K), T1, T2 (with their window-level intervals), H-131K (35 tasks), Step A-131K Δ_L and B1.
- **Not used:** the Wald intervals of `tools/coverage_analysis.py` are for odds ratios, another kind of quantity.

## Output (verbatim)
```
Robustness: 95% intervals across finished experiments (post-hoc, exploratory; aggregates only)
Post-hoc and exploratory. Intervals are 95% paired task-level percentile bootstrap intervals (B = 100,000, seed 20261027), the method already used in the repository; they are not new tests and change no pre-registered reading. The task-level bootstrap ignores that tasks share context windows (2 windows in each trec_coarse setting; 8 windows of 5 tasks in the window replication), so the intervals may be too narrow. An interval that includes zero does not show that there is no effect, and no equivalence margin was set in advance.

== reproduction of the intervals already printed (stepa_exploratory.bootstrap_ci)
Step A d1 - L: printed [-10.6, 2.5], reproduced [-10.6, 2.5]: equal
Step A d1 - P: printed [4.4, 22.5], reproduced [4.4, 22.5]: equal
P' - P: printed [-6.9, 10.6], reproduced [-6.9, 10.6]: equal
L - P': printed [3.1, 26.2], reproduced [3.1, 26.2]: equal

== effects: fraction, points, 95% interval (full; rounded), tasks, windows, role
16K L - P (G2): 27/160 = +16.8750 points; CI [+8.7500, +25.0000] (rounded [+8.8, +25.0]); tasks 40; windows 2; baseline P; role confirmatory
16K P' - P (test 3): 3/160 = +1.8750 points; CI [-6.8750, +10.6250] (rounded [-6.9, +10.6]); tasks 40; windows 2; baseline P; role confirmatory
16K d1 - L (Step A, Delta_L): -3/80 = -3.7500 points; CI [-10.6250, +2.5000] (rounded [-10.6, +2.5]); tasks 40; windows 2; baseline L; role confirmatory
16K d1 - P (Delta_P): 21/160 = +13.1250 points; CI [+4.3750, +22.5000] (rounded [+4.4, +22.5]); tasks 40; windows 2; baseline P; role exploratory
16K L - P': 3/20 = +15.0000 points; CI [+3.1250, +26.2500] (rounded [+3.1, +26.2]); tasks 40; windows 2; baseline P'; role exploratory
16K d1_oracle - d1: 1/8 = +12.5000 points; CI [+6.8750, +18.7500] (rounded [+6.9, +18.8]); tasks 40; windows 2; baseline d1; role confirmatory
16K oracle - noisy073: 7/80 = +8.7500 points; CI [+4.3750, +13.1250] (rounded [+4.4, +13.1]); tasks 40; windows 2; baseline noisy073; role confirmatory
16K noisy073 - d1: 3/80 = +3.7500 points; CI [-0.6250, +8.7500] (rounded [-0.6, +8.8]); tasks 40; windows 2; baseline d1; role secondary
16K A1 = H1 - P: 1/16 = +6.2500 points; CI [-2.5000, +15.0000] (rounded [-2.5, +15.0]); tasks 40; windows 2; baseline P; role confirmatory
16K A2 = L - H2: 7/80 = +8.7500 points; CI [+1.2500, +16.8750] (rounded [+1.2, +16.9]); tasks 40; windows 2; baseline H2; role confirmatory
window replication T1 = L - P: 1/16 = +6.2500 points; CI [-6.2500, +18.7500] (rounded [-6.2, +18.8]); tasks 40; windows 8; baseline P; role confirmatory
window replication T2 = d1 - L: 7/160 = +4.3750 points; CI [+0.0000, +8.7500] (rounded [+0.0, +8.8]); tasks 40; windows 8; baseline L; role confirmatory
128K H-131K L - P' (35 tasks): 1/10 = +10.0000 points; CI [+0.0000, +21.4286] (rounded [+0.0, +21.4]); tasks 35; windows 2; baseline P'; role confirmatory
128K H-131K L - P' (40 tasks): 1/10 = +10.0000 points; CI [-0.6250, +20.6250] (rounded [-0.6, +20.6]); tasks 40; windows 2; baseline P'; role sensitivity (exploratory)
128K Step A-131K d1 - L (Delta_L): 9/160 = +5.6250 points; CI [-1.2500, +13.7500] (rounded [-1.2, +13.8]); tasks 40; windows 2; baseline L; role confirmatory
128K d1 - P' (Delta_P'): 5/32 = +15.6250 points; CI [+3.7500, +27.5000] (rounded [+3.8, +27.5]); tasks 40; windows 2; baseline P'; role exploratory
read budget B1 = (d1-2k - L-2k) - (d1 - L): -3/80 = -3.7500 points; CI [-11.8750, +4.3750] (rounded [-11.9, +4.4]); tasks 40; windows 2; baseline interaction; role exploratory (determinism sample failed)
read budget B2 = L-2k - L: 1/80 = +1.2500 points; CI [-5.6250, +8.7500] (rounded [-5.6, +8.8]); tasks 40; windows 2; baseline L; role exploratory (determinism sample failed)
read budget d1-2k - L-2k: 3/160 = +1.8750 points; CI [-4.3750, +8.7500] (rounded [-4.4, +8.8]); tasks 40; windows 2; baseline L-2k; role exploratory (determinism sample failed)

== sensitivity, window-level (window replication only; 8 windows of 5 tasks resampled)
window replication T1 = L - P: task-level CI [-6.2500, +18.7500] (rounded [-6.2, +18.8]); window-level CI [-8.1250, +22.5000] (rounded [-8.1, +22.5]); windows 8
window replication T2 = d1 - L: task-level CI [+0.0000, +8.7500] (rounded [+0.0, +8.8]); window-level CI [-1.2500, +10.0000] (rounded [-1.2, +10.0]); windows 8
window-level bootstrap not done for the trec_coarse settings (16K and 128K): 2 windows each, too few to resample

== summary (a): prompt effect across three settings (descriptive; no pooling, no new p-value)
16K L - P (G2): +16.8750 points; CI [+8.7500, +25.0000] (rounded [+8.8, +25.0]); tasks 40; windows 2; trec_coarse validation, 16K, upstream root instruction, baseline P
window replication T1 = L - P: +6.2500 points; CI [-6.2500, +18.7500] (rounded [-6.2, +18.8]); tasks 40; windows 8; 4 other datasets (test split), 16K, dataset-neutral root instruction, baseline P
128K H-131K L - P' (35 tasks): +10.0000 points; CI [+0.0000, +21.4286] (rounded [+0.0, +21.4]); tasks 35; windows 2; trec_coarse validation, 131K, upstream instruction, baseline P' (not P)
128K H-131K L - P' (40 tasks): +10.0000 points; CI [-0.6250, +20.6250] (rounded [-0.6, +20.6]); tasks 40; windows 2; as above with the fill-in runs (sensitivity)
== summary (b): depth effect with matched prompts (descriptive)
16K d1 - L (Step A, Delta_L): -3.7500 points; CI [-10.6250, +2.5000] (rounded [-10.6, +2.5]); tasks 40; windows 2; trec_coarse, 16K, baseline L
window replication T2 = d1 - L: +4.3750 points; CI [+0.0000, +8.7500] (rounded [+0.0, +8.8]); tasks 40; windows 8; 4 other datasets, 16K, neutral instruction, baseline L
128K Step A-131K d1 - L (Delta_L): +5.6250 points; CI [-1.2500, +13.7500] (rounded [-1.2, +13.8]); tasks 40; windows 2; trec_coarse, 131K, baseline L
```

## Summary (a): prompt effect across three settings (descriptive; no pooling, no new p-value)
| Setting | Effect | Points | 95% interval (task-level) | Tasks | Windows | Baseline | Differences from the 16K trec_coarse setting |
|---|---|---|---|---|---|---|---|
| 16K trec_coarse (v5) | L − P (G2) | +16.875 | [+8.8, +25.0] | 40 | 2 | P | — |
| 16K, 8 new windows (version 15) | T1 = L − P | +6.25 | [−6.2, +18.8]; window-level [−8.1, +22.5] | 40 | 8 | P | 4 other datasets (test split); dataset-neutral root instruction |
| 131K trec_coarse (H-131K) | L − P' | +10.0 | [+0.0, +21.4] (35 tasks); [−0.6, +20.6] (40 tasks) | 35 / 40 | 2 | P' (not P) | length 131,072; baseline P' instead of P |

## Summary (b): depth effect with matched prompts (descriptive)
| Setting | Effect | Points | 95% interval (task-level) | Tasks | Windows | Baseline | Differences from the 16K trec_coarse setting |
|---|---|---|---|---|---|---|---|
| 16K trec_coarse (Step A) | Δ_L = d1 − L | −3.75 | [−10.6, +2.5] | 40 | 2 | L | — |
| 16K, 8 new windows (version 15) | T2 = d1 − L | +4.375 | [+0.0, +8.8]; window-level [−1.2, +10.0] | 40 | 8 | L | 4 other datasets; neutral instruction |
| 131K trec_coarse (Step A-131K) | Δ_L = d1 − L | +5.625 | [−1.2, +13.8] | 40 | 2 | L | length 131,072 |

The pre-registered readings stay as reported in each experiment's results file. In the two summary tables above, every interval includes or touches zero except G2 (16K L − P). Over all 19 effects of the output, seven intervals lie wholly above zero: G2, Δ_P and L − P' (16K), d1_oracle − d1, oracle − noisy073, A2, and Δ_P' (128K). Touching zero (a lower bound of +0.0 for T2 and for H-131K on 35 tasks) comes from the discrete task-level differences. None of this is a new test.

Corrected 2026-11-16: the earlier text read "Every interval above includes or touches zero, except G2 (16K L − P)". It held for the two summary tables only and could be read as covering every effect of the output, which it does not (see the list of seven intervals above).

## Limits
- **Clustering:** each trec_coarse setting has only 2 context windows. The task-level bootstrap ignores that tasks share windows, so its intervals may be too narrow, and a window-level bootstrap is not possible there.
- **Window replication:** the window-level intervals are wider than the task-level ones (T1 [−8.1, +22.5] against [−6.2, +18.8]; T2 [−1.2, +10.0] against [+0.0, +8.8]).
- **The settings differ in several ways at once** (dataset, root instruction, length, P against P'), so the rows of each summary table are not comparable as a single factor.
- **A2:** A2's interval excludes zero while its pre-registered exact test did not reject at its Holm level (p = 0.052896 against 0.025). The task-level percentile bootstrap is narrower than the exact test here and ignores shared context windows; intervals do not change any pre-registered reading.
- **Post-hoc:** these intervals were chosen after the results were known. The read-budget intervals carry the label "determinism sample failed": their references were not reproduced exactly, so these intervals rest on reused references only ([read-budget-128k.md](read-budget-128k.md)).
