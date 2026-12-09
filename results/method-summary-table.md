# Method phase: compact summary table (d1, K, H, HL, HA)

**Status:** a compact table of committed results, for conversion to LaTeX; written 2026-12-09. No new analysis and no new p-value: every number is copied from the results files named under "Sources". The findings text that uses it is Section 11 of [findings-16k-draft.md](../docs/findings-16k-draft.md) (claims C121–C134 in [findings-16k-outline.md](../docs/findings-16k-outline.md)).

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. Aggregates only.

## Table [Src]
Setting: Qwen3-4B-Instruct-2507, OOLONG-synth trec_coarse. Comparison tasks only:
- **16K:** 24 tasks × 4 seeds = 96 runs per arm.
- **131K:** 25 tasks × 4 seeds = 100 runs per arm; HA is also averaged over 20 label sets.

Test: exact two-sided sign-flip with the task as the unit, intention to treat; Holm within each experiment's family (two tests: comparison and all tasks).

| Arm | Length | Comparison fully correct | Difference vs. d1 (points) | Exact p | Holm-adjusted p | Status | LLM calls per run (mean) | Time per run, s (mean; median) | Labelling calls per window |
|---|---|---|---|---|---|---|---|---|---|
| d1 | 16K | 47 / 96 (48.96) | – | – | – | control (versions 27/28) | 5.09 root turns + 94.8 sub-calls (median 1.0) | 86.7; 47.25 | – (the root's own sub-calls) |
| K | 16K | 54 / 96 (56.25) | +7.2917 | 0.345032 | 0.690063 | pre-registered; STOP | 6.06 root turns + 90.4 sub-calls (median 14.0) | 100.3; – | – (the root's own sub-calls) |
| H | 16K | 44 / 96 (45.83) | −3.1250 | 0.725098 | 1.0 | pre-registered; STOP | 5.19 root turns + 88.8 sub-calls (median 1.0) | 85.0; – | – (the root's own sub-calls) |
| HL | 16K | 57 / 96 (59.38) | +10.4167 | 0.361523 | 0.554810 | pre-registered; STOP | 3.34 root turns + 0.0 sub-calls (3 in total) | 18.6; 16.0 | 39.1 / 38.9 (a), not spent in the session |
| HA | 16K | 72 / 96 (75.00), set W0 s1001 | +26.0417 | 0.041624 | 0.047134 | pre-registered; GO | 1 planner call | 0.8; 0.7 | 39.1 / 38.9 (a), not spent in the session |
| HA, mean of 20 sets | 16K | 72.7083 (1,396 / 1,920) | +23.7500 | – | – | post hoc; descriptive | 1 planner call | – | – |
| d1 | 131K | 51 / 100 (51.00) | – | – | – | control (Step A-131K, versions 11/12) | 6.02 root turns (b) + 474.6 sub-calls (median 9.0) | 286.3; 102.8 | – (the root's own sub-calls) |
| HA, mean of 20 sets | 131K | 63.8000 (1,276 / 2,000) | +12.8000 | 0.227936 | 0.350552 | pre-registered; STOP | 1 planner call | 1.4; 1.3 | 269.4 / 238.6 (c), not spent in the session |
| HA, set W0 s1001 | 131K | 76 / 100 (76.00) | +25.0000 | 0.017447 | – | descriptive (registered as such) | 1 planner call | – | – |

**Notes:**
- **(a)** Requests of the full-coverage replay, set W0 seed 1001, per 388-line window (windows 1 / 2), with about 1,881 completion tokens each. HL and HA use the same labels.
- **(b)** Mean over all 40 Step A-131K tasks (160 d1 runs); the sub-call and time figures are over the 39 tasks of the 131K HA experiment (156 runs).
- **(c)** Mean over the 20 sets of the replay, per 3,182-line window (windows 1 / 2), with 13,157.6 / 11,661.8 completion tokens.
- **Labelling and repetition:** the labelling of HL and HA was done once per window in a replay. A harness that runs for real would label again for each task.
- **Sub-calls:** "sub-calls" are completed sub-calls of the root.
- **Same-session control (K only):** K and d1 ran in the same sessions (versions 27/28). H, HL and HA (16K) use those d1 runs as a control from another session, and HA (131K) uses Step A-131K.
- **Points:** "points" = fully correct share × 100.
- **Tests on all tasks:**
  - K: +3.125 (p = 0.540588);
  - H: −1.25 (p = 0.866333);
  - HL: +7.5000 (p = 0.277405);
  - HA 16K (36 tasks): +20.1389 (p = 0.023567);
  - HA 131K (37 tasks): +9.3243 (p = 0.175276).
- **Format use, the reason K and H are in the table:**
  - K sent a numbered batch in 14 of 160 runs;
  - H called its helper in 0 of 160 runs;
  - the pilot H2 called it in 0 of 24 runs (gate not passed; no full run).

## Sources [Src]
- K: [keyed-batches-root.md](keyed-batches-root.md), Status, "Tests", "Secondary measures: cost", process table under "Descriptive (no decision)".
- H: [labelling-helper.md](labelling-helper.md), Status, "Tests", "Descriptive (no decision)" (sub-call cost and process tables).
- H2: [helper-compliance-pilot.md](helper-compliance-pilot.md), Status.
- HL and d1 (16K): [harness-labelled-context.md](harness-labelled-context.md), Status, "Tests", "Cost per run".
- HA (16K): [planner-harness-executor.md](planner-harness-executor.md), "Tests", "Cost and time per run", "Descriptive (post hoc): robustness across label sets".
- HA (131K) and d1 (131K): [planner-harness-executor-131k.md](planner-harness-executor-131k.md), "Tests", "Per label set", "Cost and time per run", "16K and 131K"; d1's turns: [stepA131k.md](stepA131k.md), "Process (exploratory)".

## Limits
- **Different controls by length:** the d1 controls differ between the lengths (versions 27/28 at 16K; versions 11/12 at 131K, max-model-len 65,536, 11 of 156 runs stopped by the timeout).
- **Different registered measures:** the registered measure of HA differs between the lengths (one label set at 16K; the mean of 20 sets at 131K).
- **The harness is dataset-specific:** HL and HA rely on a harness that knows OOLONG's line format and implements four operations; the label_independent tasks are outside HA's scope.
- **Labelling cost:** the labelling cost of HL and HA is not part of their sessions.
