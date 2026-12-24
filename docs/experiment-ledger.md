# Experiment ledger (2026-12-16)

**Status:** an index of every experiment or idea that was run, in time order, compiled on the project lead's order of 2026-12-16 (rows #63 and #64 added 2026-12-23; #65 and the MI entry of §2 added 2026-12-23) from committed sources only: [decision-log.md](decision-log.md), [gap1-go-stop-rules.md](gap1-go-stop-rules.md) (committed version), the other registration and planning files in `docs/`, `results/*.md` (including [method-summary-table.md](../results/method-summary-table.md) and the run table of [results/README.md](../results/README.md)) and `experiments/rlm-repro/LOG.md`. No number is recomputed and no new analysis is made. A reason that the source does not state is marked [Unv]. Aggregates only.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). Never present them as evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

**How to read the table [Syn]:**
- **Phase** and **type** are assigned by the agent from each file's status line, using the five phases and four types of the order. They are a classification, not a source statement.
- **Decision** is the word the source uses. Before the GO / STOP rules of the method phase, confirmatory tests were reported as DETECTED / NOT DETECTED; those words are kept.
- **Result and commit:** the results file and the commit that first added it (`git log --diff-filter=A`). "R" = `results/`.
- **Hypothesis:** shortened from the file's question or design.
- **GPU-h:** as recorded in the results file or the run table of `results/README.md`; "~" marks an estimate recorded there.
- **Rule for new rows:** HANDOFF §11 (2026-12-16).

Model: Qwen3-4B-Instruct-2507 unless stated; S1 = the 40 option-H trec_coarse tasks at 16K (2 windows); K131 = the 131,072-token trec_coarse windows.

## 1. Main table

| # | Date (registered → result) | Short name | Phase | Hypothesis (one line) | Type | Data | Main result (registered measure) | Decision | Why it failed or succeeded (from the results file) | GPU-h | Result file, commit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | – → 2026-10-19 | v1 | baseline reproduction | feasibility of the RLM setup with Qwen3-8B | descriptive baseline | needle + 5 OOLONG @16K, Qwen3-8B | OOLONG 2/5 fully correct at depth 0 and 1 | descriptive | "N = 5, no comparison meaningful" | 0.24 | R/v1-feasibility-8b.md, `2f98d8d` |
| 2 | – → 2026-10-19 | v2 | baseline reproduction | depth 0 vs. depth 1 on 20 tasks, Qwen3-8B | descriptive baseline | 20 OOLONG @16K, Qwen3-8B | d0 5/20 (25.0); d1 6/20 (30.0), **unreliable** | descriptive | batching bug: one run lost 448 of 776 sub-calls; 300 s sub-call timeout | 1.21 | R/v2-8b-20-tasks.md, `2f98d8d` |
| 3 | – → 2026-10-19/20 | v3 | baseline reproduction | same with Qwen3-4B | descriptive baseline | same 20 tasks | d0 5/20 (25.0); d1 29.5, **unreliable** | descriptive | batching bug: 561 of 1,612 sub-calls lost in 3 runs | 0.92 | R/v3-4b-20-tasks.md, `2f98d8d` |
| 4 | 2026-10-21 (rule fixed before the run) → 2026-10-21 | v4 truncation sweep | baseline reproduction | the stdout cut changes depth-0 accuracy | pre-registered test | same 20, depth 0, cuts 500 / 2,000 / 5,000 / 20,000 × seeds 1–2 | no effect detected at 500; 2,000 and 5,000 untested | NOT DETECTED | the 2,000- and 5,000-character cuts almost never cut output at 16K | 2.12 | R/v4-truncation-sweep.md, `2f98d8d` |
| 5 | 2026-10-22 → 2026-10-22 | R1 replay | diagnosis | the batching bug is real on vLLM | descriptive baseline (mechanism) | v3 sub-call sequences | errors 188 / 190 / 175–187 vs. v3's 188 / 190 / 183; 0 with `Connection: close` | descriptive | bug confirmed; `Connection: close` removed the failures (0 of 1,244) | 0.40 | R/replay-v1-event-loop.md, `2f98d8d` |
| 6 | – → 2026-10-26 | power / MDE at 16K | diagnosis | sensitivity of planned designs | post hoc offline analysis | simulation on v4 scores | sensitivity estimates (no effect claim) | descriptive | – (no decision) | 0 | R/power-mde-16k.md, `ef046a4` |
| 7 | 2026-10-26 → 2026-10-27 | v5 option H (P vs. L) | baseline reproduction | the depth-0 prompt changes the depth-0 score | pre-registered test | S1 × 4 seeds, depth 0 | L − P +16.9 points, exact p = 0.000328 (Holm over three) | DETECTED | [Unv] (the file reports the effect, not its cause) | 4.92 | R/v5-option-h.md, `5579cf4` |
| 8 | – → 2026-10-27 | depth-1 pilot + memory check | baseline reproduction | depth-1 time and memory at long inputs | pilot | 6 tasks × 2 seeds | no scores; 65,536 starts, 131,072 refused | descriptive | excluded from every analysis by design | 0.44 | R/README.md run table; R/stepA-depth1.md, `a9e6a61` |
| 9 | 2026-10-27 → 2026-10-27 | Step A (d1 vs. d0 L) | baseline reproduction | a bug-free depth-1 effect exists at 16K | pre-registered test | S1 × 4 seeds | Δ_L −3.8 points, p = 0.373 (Holm) | NOT DETECTED | no depth-1 effect of at least the MDE (about 13 points) detected; G3 passed | 3.96 | R/stepA-depth1.md, `a9e6a61` |
| 10 | 2026-10-27 → 2026-10-27 | arm P' | baseline reproduction | removing the metadata sub-LLM sentence changes P | pre-registered test | S1 × 4 seeds, depth 0 | P' − P +1.9, p = 0.788 | NOT DETECTED | [Unv] | 2.40 | R/pclean.md, `ec70e74` |
| 11 | – → 2026-10-27 | long-input pilot | baseline reproduction | the read cut binds at 65K / 131K | pilot | 10 tasks each @65,536 and @131,072 | no scores; cuts bind in 9 / 4 / 1 and 8 / 5 / 0 of 10 tasks | descriptive | excluded from every analysis by design | 0.50 | R/pilot-long.md, `8d1de22` |
| 12 | 2026-10-27 → 2026-10-28 | H-131K (L vs. P') | baseline reproduction | the prompt effect holds at 131K | pre-registered test | 40 tasks @131K × 4 seeds (35 complete; fill-in in #13's session) | L − P' +10.0, p = 0.105 (35 tasks) | NOT DETECTED | [Unv] | 6.39 | R/h131k.md, `15dd5e3` |
| 13 | 2026-10-28 → 2026-11-01 | Step A-131K | baseline reproduction | a depth-1 effect at 131K | pre-registered test | 40 tasks @131K × 4 seeds | Δ_L +5.6, p = 0.222 (Holm, nothing rejected) | NOT DETECTED (first session INCOMPLETE, completed by the registered re-run) | no depth-1 effect of about the MDE or larger detected; G3 passed | 6.99 (incl. H-131K fill-in) + 6.01 | R/stepA131k-partial.md `4d91076`; R/stepA131k.md `8275d4b` |
| 14 | – → 2026-11-02 | coverage analysis | diagnosis | how much context root and sub-calls saw | post hoc offline analysis | 16K and 131K arms | coverage per arm, association with correctness | descriptive | – (exploratory) | 0 | R/coverage-analysis.md, `8ad29c7` |
| 15 | – → 2026-11-02 | mechanism analysis | diagnosis | code strategies and sub-call label accuracy | post hoc offline analysis | 16K and 131K arms | strategies per arm; label accuracy | descriptive | – (exploratory) | 0 | R/mechanism-analysis.md, `8ad29c7` |
| 16 | 2026-11-02 → 2026-11-02 | oracle sub-calls | diagnosis | gold single-question sub-calls raise d1 | pre-registered test | S1 × 4 seeds, depth 1 | d1_oracle − d1 +12.5, p = 6.1e-05 | DETECTED | upper bound for one sub-call type; all of the gain in runs that used single-question sub-calls | 3.25 | R/oracle.md, `38030d1` |
| 17 | 2026-11-02 → 2026-11-03 | noisy oracle | diagnosis | sub-call accuracy drives the oracle gain | pre-registered test | S1 × 4 seeds, q = 0.73 / 0.90 | oracle − noisy073 +8.8, p = 0.000488; noisy073 − d1 +3.8, p = 0.213 | DETECTED (primary); NOT DETECTED (secondary) | lowering reply accuracy from 1 to q = 0.73 (about the sub-model's) lowered fully correct from 50.6 to 41.9 points | 1.91 | R/noisy-oracle.md, `398e981` |
| 18 | 2026-11-03 → 2026-11-03 | window replication | baseline reproduction | option H and Step A hold on 8 new windows | pre-registered test | 40 tasks on 8 windows of 4 datasets @16K × 4 seeds | T1 L − P +6.2, p = 0.378; T2 d1 − L +4.4, p = 0.118 | NOT DETECTED | [Unv] | 7.35 | R/window-replication.md, `66c839a` |
| 19 | – → 2026-11-05 | window-replication T2 decomposition | diagnosis | where T2 comes from | post hoc offline analysis | #18 runs | all of T2 (+4.375) from the 45 pairs with a sub-call attempted | descriptive | – (exploratory) | 0 | R/wrep-t2-decomposition.md, `4922471` |
| 20 | 2026-11-05 → 2026-11-05 | H1 / H2 attribution | baseline reproduction | which L feature carries the prompt effect | pre-registered test | S1 × 4 seeds, depth 0 | A1 H1 − P +6.25, p = 0.224; A2 L − H2 +8.75, p = 0.053 (Holm, nothing rejected) | NOT DETECTED | [Unv] | 5.52 | R/attr-h1h2.md, `ebe5501` |
| 21 | 2026-11-06 → 2026-11-06 | second-model pilot (Qwen3-8B) | baseline reproduction | Qwen3-8B can run the 16K design | pilot | 3 tasks + 20 stress prompts, Qwen3-8B | 6 of 20 stress replies with a think tag; 2 of 5 runs executed | STOP (C2, C3, C8) | think tags; a d1 run still in its 7th iteration at the deadline, 192 sub-calls one at a time | 1.18 | R/README.md run table (no own file) |
| 22 | 2026-11-10 → 2026-11-11 | second-model redesign pilot (c') | baseline reproduction | an enforced 900 s task limit makes the 8B design feasible | pilot | 5 tasks + 20 stress prompts, Qwen3-8B | C1–C8 hold; 1 of 5 depth-1 runs reached the limit | GO | the enforced limit stopped the looping run at 906.9 s | 0.58 | R/README.md run table (no own file) |
| 23 | 2026-11-12 (amended 2026-11-13) → 2026-11-16 | read budget × depth at 128K | baseline reproduction | the depth-1 effect changes when the 2,000-character cut binds | pre-registered test | 40 tasks @131K × 4 seeds, cut 2,000 | determinism sample 14 of 16 identical (failed) | no confirmatory analysis | the registered determinism sample failed; exploratory B1 −3.75 (p = 0.471), B2 +1.25 (p = 0.871) | 11.46 + ~7.60 + 3.61 | R/read-budget-128k.md, `8f2db57` |
| 24 | – → 2026-11-16 | robustness CIs | diagnosis | interval estimates of the main effects | post hoc offline analysis | finished experiments | bootstrap intervals | descriptive | – (no new test) | 0 | R/robustness-ci.md, `2f619fe` |
| 25 | 2026-11-10 → 2026-11-16 | second model (c') main | baseline reproduction | option H and Step A hold for Qwen3-8B | pre-registered test | S1 × 4 seeds, Qwen3-8B | T1 L − P +1.25, p = 0.818; T2 d1 − L −3.75, p = 0.0625 (Holm, nothing rejected) | NOT DETECTED | [Unv] | 3.10 + 4.04 + 3.11 | R/second-model-cprime.md, `8eec326` |
| 26 | – → 2026-11-18 | sub-call repeat and error relevance | diagnosis | repeated sub-calls and which label errors matter | post hoc offline analysis | Step A, window replication, 8B runs | votes vs. single answers; scope rule | descriptive | – (exploratory) | 0 | R/subcall-repeat-relevance.md, `6fb15cb` |
| 27 | 2026-11-20 → 2026-11-23 | label-check pilot (A, C, D, E) | sub-call labels and formats | a re-check of S1 sub-call labels fixes ≥ 14 runs | pre-registered test | 747 S1 units, no root | net fixed A 1, C 5, E 2; D incomplete (gate D failed) | STOP | "answer-level net fixed runs" below 14 for every check | ~1.45 (0.48 + ~0.58 + 0.39) | R/label-check-pilot.md, `d747868` |
| 28 | 2026-11-23 → 2026-11-23 | margin-targeted gold checks | sub-call labels and formats | margin-ordered gold checks fix ≥ 14 runs | pre-registered test | 50 S1 runs, offline | M1 net 17 (≥ 14) with 2,944 checks | GO | "the GO comes from the number of whole runs that fit in the budget, not from the targeting" [Syn in the file] | 0 | R/margin-gold-checks.md, `7379e98` |
| 29 | 2026-11-23 → 2026-11-24 | checker strength and confidence (F, K1) | sub-call labels and formats | a strong checker or confidence targets fixable errors | pre-registered test | 747 S1 labels; Qwen2.5-32B-AWQ checker | F net 2 (label accuracy 81.5%); K1 net 9 | STOP (F, K1) | F: net 2 < 14, accuracy 81.5% not 90%; K1: net 9 < 14 | 1.38 | R/checker-strength-confidence.md, `ac007ef` |
| 30 | 2026-11-25 → 2026-11-25 | aggregate-aware correction (C1, B1) | sub-call labels and formats | count correction with 200 gold checks fixes ≥ 14 runs | pre-registered test | 50 S1 runs, offline | C1 mean net 3.63; B1 net 14, not above W's 95th percentile 14 | STOP (C1, B1) | C1 mean net below 14; B1 not above random whole-run order | 0 | R/aggregate-aware-correction.md, `0fb4162` |
| 31 | 2026-11-25 → 2026-11-26 | clean depth-0 baseline (L0) | baseline reproduction | depth 1 differs from a depth 0 without sub-call text | pre-registered test | S1 × 4 seeds | T1 d1 − L0 0.0, p = 1.0; T2 L − L0 +3.8, p = 0.608 | NOT DETECTED | [Unv]; determinism gate of version 25 failed (d1 9 of 10), fallback session run | 2.34 + 5.69 | R/clean-depth0-baseline.md, `da40f46` |
| 32 | – → 2026-11-27 | decomposition strategies | diagnosis | which decomposition the d1 roots use | post hoc offline analysis | Step A, cb-full-d1, window replication, 8B | within a task strategies differ little in S1 (−0.6 points over 26 tasks) | descriptive | – (no test) | 0 | R/decomposition-strategies.md, `f8fdbe3` |
| 33 | 2026-11-27 → 2026-11-28 | sub-call formats (R1-keyed, R3, R2) | sub-call labels and formats | a fixed sub-call format fixes ≥ 14 runs | pre-registered test | 747 S1 units, no root | R1-keyed net 14 (15 / 1), p = 0.000519, Holm rejected; R3 net 10; R2 not sent | GO (R1-keyed); STOP (R3; R2 incomplete) | R3 net below 14; R2's scoring sanity check failed (the model generates "yes" for the false item) | ~0.17 | R/subcall-formats.md, `408e7d0` |
| 34 | 2026-11-29 → 2026-11-30 | R1-keyed robustness | sub-call labels and formats | R1-keyed holds in new batchings | pre-registered test | 747 S1 units in P1–P3 + 1,346 S2 units | net 7 / 14 / 13, median 13 (P1 p = 0.092) | NOT ROBUST (no root session, by the rule) | median net 13 < 14 | 0.17 | R/r1keyed-robustness.md, `1742688` |
| 35 | 2026-11-30 → 2026-11-30 | cross-partition voting at 131K | sub-call labels and formats | the plurality of 20 replies fixes K131 runs | pre-registered test | 4,944 K131 units, four batchings | A20 fixed 2, broken 7, net −5, p = 0.180 | STOP | A20 fixed 2 runs and broke 7 (GO needed net ≥ 9) | 0.55 | R/voting-131k.md, `fee6e2d` |
| 36 | 2026-11-30 → 2026-12-02 | full-coverage replay | sub-call labels and formats | data for answer-driven sub-calls | descriptive baseline (data collection) | every distinct question of S1 (776) and K131 (5,075) | 11,720 of 11,720 answered; every gate passed; K131 sealed | descriptive | – (no decision rule) | 0.67 | R/answer-driven-subcalls-exploration.md, `5d2adfb` |
| 37 | – → 2026-12-02 | answer-driven sub-calls, exploration | sub-call labels and formats | which policy answers with the fewest sub-calls | post hoc offline analysis | #36 S1 replies | policy simulation on S1 | descriptive | – (to choose a policy for #38) | 0 | R/answer-driven-subcalls-exploration.md, `5d2adfb` |
| 38 | 2026-12-02 → 2026-12-02 | answer-driven sub-calls, K131 confirmation | sub-call labels and formats | P2 keeps accuracy with ≤ 70% of the asks | pre-registered test | sealed K131 replies, 25 comparison tasks | P2 used 0.093 of P0's asks; Δ −3.14 points, 95% lower bound −7.66 | STOP | fewer asks lost correct answers (Δ < −2.0, lower bound < −5.0) | 0 | R/answer-driven-subcalls-k131.md, `793238e` |
| 39 | 2026-12-02 → 2026-12-02 | keyed batches with a root (K) | sub-call labels and formats | guidance for numbered batches raises d1 | pre-registered test | S1 × 4 seeds, 24 comparison tasks | K − d1 +7.29, p = 0.345, Holm 0.690 | STOP | not rejected, MDE about 18.3 points; 14 of 160 K runs sent a numbered batch | 8.45 | R/keyed-batches-root.md, `ae2a7de` |
| 40 | 2026-12-02 → 2026-12-03 | labelling helper in the REPL (H) | sub-call labels and formats | a REPL helper `label_lines` raises d1 | pre-registered test | S1 × 4 seeds | H − d1 −3.125, p = 0.725, Holm 1.0 | STOP | 0 of 160 H runs called `label_lines` | 4.01 | R/labelling-helper.md, `c42b287` |
| 41 | 2026-12-03 → 2026-12-03 | helper compliance pilot (H2) | sub-call labels and formats | listing the helper as a custom tool makes the root call it | pilot | 24 comparison tasks × seed 1 | 0 of 24 runs called `label_lines` (≥ 12 needed) | STOP (gate not passed; direction stops) | the root never called the helper | 0.63 | R/helper-compliance-pilot.md, `728a32f` |
| 42 | 2026-12-04 → 2026-12-04 | harness-labelled context (HL) | LLM–harness split | the root counts better when the harness labels every line | pre-registered test | S1 × 4 seeds | HL − d1 +10.4167, p = 0.3615, Holm 0.5548 | STOP | not rejected; MDE about 18.3 points | 1.10 | R/harness-labelled-context.md, `4078774` |
| 43 | 2026-12-04 → 2026-12-04 | planner + harness executor (HA) 16K | LLM–harness split | the LLM only plans and code counts | pre-registered test | 36 tasks with a counting rule × 4 seeds | HA − d1 +26.0417, p = 0.0416, Holm 0.0471 | GO | all 144 plans readable; HA answer = harness-only answer in 144 of 144 runs | 0.24 | R/planner-harness-executor.md, `b2d8cb1` |
| 44 | 2026-12-07 → 2026-12-07 | HA at 131K | LLM–harness split | HA's gain holds at 131K over 20 label sets | pre-registered test | 39 tasks @131K × 4 seeds | HA − d1 +12.8000, p = 0.2279, Holm 0.3506 | STOP | not rejected; MDE 18.0 points; HA above d1 on all 20 sets, only the 5 W0 sets reach the MDE | 0.14 | R/planner-harness-executor-131k.md, `e20112d` |
| 45 | 2026-12-09 → 2026-12-09 | majority labels in the harness (V4) | LLM–harness split | majority over 4 labellings raises HA | pre-registered test | K131, 25 comparison tasks, offline | V4 − HA −3.8000, p = 0.3125, Holm 0.625 | STOP | V4 labels were more accurate (76.82% vs. 73.24–73.81%) but not the answers | 0 | R/majority-labels-harness.md, `d5bb809` |
| 46 | 2026-12-09 → 2026-12-09 | parser re-read (parser 2) at 131K | LLM–harness split | parser 2 raises HA at 131K | pre-registered test | 20 stored K131 label sets, offline | HA-parser2 − HA-original −2.8000, p = 1.0, Holm 1.0 | STOP | GO conditions (i), (ii) fail; (iii) holds in 2 of 4 line sets | 0 | R/parser-reread-k131.md, `c46aac3` |
| 47 | – → 2026-12-09 | cost accounting | diagnosis | calls, tokens and time per run | post hoc offline analysis | d1, L0, HA logs | d1 34,891 / 101,858 tokens per run (16K / 131K) | descriptive | – | 0 | R/cost-accounting.md, `3df29e3` |
| 48 | – → 2026-12-09/10 | structure of label errors (E1–E3) | diagnosis | how label errors relate to answers | post hoc offline analysis | HA label sets | E1 Spearman +0.63 / +0.58 (16K), +0.35 / +0.32 (131K) | descriptive | – | 0 | R/label-error-structure.md, `c30bd32` |
| 49 | 2026-12-10 → 2026-12-10 | diagnosis S (systematic label errors) | diagnosis | which arm fixes systematic 4B label errors | pre-registered test (diagnosis) | 829 systematic + 829 control units, 5 seeds | arm (d) 4B + definitions: systematic right 55.73%, control broken 2.90% | METHOD_4B_DEFINITIONS | arm (d) met both thresholds; arms (a)–(c) did not | 0.45 | R/diagnosis-systematic.md, `a54bdc5` |
| 50 | – → 2026-12-10 | HA dataset feasibility | diagnosis | can HA run on the other 9 datasets | post hoc offline analysis | 16K rows of 10 datasets, no model | header rule reads the label set in 3 of 10 datasets | descriptive | – (check only) | 0 | R/dataset-feasibility.md, `06eeba6` |
| 51 | 2026-12-10 → 2026-12-11 | generalization G (agnews, yahoo, spam) | LLM–harness split | HA beats d1 on 3 new datasets at 16K | pre-registered test | 69 comparison tasks, 3 datasets @16K | T = +45.36, exact p < 0.0000005; 3 of 3 datasets ≥ 0 | GO | [Unv] (the file reports the result; Amendment 1 fixed the codes step) | 0.13 + 5.58 | R/generalization-16k.md, `319be83` |
| 52 | 2026-12-10 → 2026-12-11 | label definitions in the 4B prompt (DEF) at 131K | LLM–harness split | label definitions raise HA at 131K | pre-registered test | K131, 25 comparison tasks | HA-DEF − HA-original +18.2, p = 0.003906, Holm 0.004105; 4 of 4 line sets ≥ 0 | GO | label accuracy K131 80.89% → 88.51% | 0.94 | R/def-labels-k131.md, `b45397c` |
| 53 | – → 2026-12-11 | stage diagnosis of d1 runs | diagnosis | where d1 runs fail (stages) | post hoc offline analysis | 458 diagnosable d1 runs (S1, K131, G) | primary stage and flags per run | descriptive | – | 0 | R/stage-diagnosis-d1.md, `f6badb7` |
| 54 | 2026-12-11 → 2026-12-11 | OOLONG-Pairs d1 baseline | baseline reproduction | d1 baseline at 32K on OOLONG-Pairs | descriptive baseline | 20 queries × 4 seeds @32K | 20 of 80 runs; executed mean F1 17.78 | INCOMPLETE | one runaway run used the rest of the 6 h session | 5.95 | R/oolong-pairs-d1.md, `b12391a` |
| 55 | 2026-12-13 → 2026-12-14 | CodeQA d1 baseline | baseline reproduction | d1 baseline on LongBench-v2 code tasks | descriptive baseline | 19 tasks × 4 seeds | accuracy 35.53% (76 of 76 runs) | descriptive | – | 1.50 | R/codeqa-d1.md, `4d323b6` |
| 56 | 2026-12-14 → 2026-12-15 | coverage gate (B2, CF) | general harness | a task-agnostic coverage gate raises the paper's prompt | pre-registered test | S1 × 4 seeds; CodeQA 19 × 4 | T1 CF − B2 +3.0825, p = 0.2147 (Holm 0.2147); T2 B2 − B1 −14.966, Holm 0.0188 | STOP | T1 not rejected; gate records CF S1: mean coverage 0.0280 before a prompt, 0.0375 after | 18.70 | R/coverage-gate.md, `e2b4c30` |
| 57 | 2026-12-16 → 2026-12-16 | map-extract pilot (ME) | general harness | a harness scan of the whole context before the root raises S1 | pilot | S1 × seed 1; CodeQA 19 × seed 1 | S1 official ME − B1 +2.914 (< +5); CodeQA +5.26 | STOP | +2.91 < +5; 65 of 80 S1 extraction replies hit the 1,024-token limit (Limits) | 1.93 | R/map-extract-pilot.md, `0f2963d` |
| 58 | 2026-12-16 → 2026-12-16 | ME v2 parameter selection (deviation) | general harness | which (part size; extraction `max_tokens`) pair keeps the extraction replies uncut | post hoc offline analysis | output lengths of the v1 extraction replies (S1 80, CodeQA 168), four pairs | S1 point cut share 0.234 / 0.037 / 0.038 / 0.040; S1 upper ≥ 0.434 for every pair; CodeQA point 0 | descriptive (pair (4,000; 4,096) chosen by the amended rule) | the first rule (upper ≤ 5%) was infeasible: 33 of 80 S1 v1 replies have an unknown rate, so the S1 upper is ≥ 41%; the rule was changed to the point estimate (deviation) | 0 | docs/map-extract-pilot-v2.md, `5905e78` |
| 59 | 2026-12-16 → 2026-12-16 | map-extract pilot v2 (ME v2) | general harness | ME with parts ≤ 4,000 tokens and extraction `max_tokens` 4,096 raises S1 | pilot | S1 × seed 1; CodeQA 19 × seed 1 | validity: S1 cut share 0.3625 (58 of 160) > 0.10; CodeQA 0.0165; not scored | INVALID (map-extract direction ended by the rule; no v3) | S1 extraction replies still cut at 4,096 tokens in 58 of 160 parts (selection point estimate 0.037, upper 0.434) | 3.20 | R/map-extract-pilot-v2.md, added in the same commit as this row |
| 60 | 2026-12-16 → 2026-12-16 | 8B root stage diagnosis | diagnosis | a larger root (Qwen3-8B) reads and delegates more than the 4B root | post hoc offline analysis | stored d1 runs on the 40 h40 tasks @16K: 8B (versions 22–24) vs 4B S1 (27/28) and Step A (7), 144 diagnosable runs each | 8B vs 4B S1: runs without a sub-call 70.1% vs 40.3%; mean coverage 0.2241 vs 0.4541; W3 20.8% vs 43.1%; official score 18.984 vs 40.330 | descriptive | – (no decision; configuration differs: sub-model, enforced 900 s limit, timeouts) | 0 | R/stage-diagnosis-8b.md, added in the same commit as this row |
| 61 | 2026-12-16 → 2026-12-17 | B1 re-run on S1 (B1') | general harness | B2's prompt scores lower than B1's prompt in the same runner (B2 − B1' < 0) | pre-registered test | S1 40 tasks × 4 seeds = 160 new B1' runs (kernels `b1r-s12`, `b1r-s34`); B2 stored (`cg-b2-oolong`) | B2 − B1' −14.965157 points (13 / 21 / 6), exact p = 0.008456; B1' 40.329, B2 25.364 | CONFIRMED | p < 0.05 and the difference < 0 (registered rule); drift B1' − B1 −0.0007 points (4 / 3 / 33 tasks), descriptive | 3.84 (1.95 + 1.89) | R/b1r-rerun.md; registration `3559288` |
| 62 | 2026-12-21 → 2026-12-21 | CF failure analysis | general harness | why the coverage gate (CF) did not raise the score | post hoc offline analysis | stored CF and B2 (S1 160 + 160, CodeQA 76 + 76), B1' S1 (160), B1 CodeQA (76); `tools/cf_failure.py` | exploratory: turns after a prompt that delegated unread context S1 5 of 291, CodeQA 11 of 52; accepted at the cap with an unchanged answer S1 96 of 147 prompted runs; CF = B2 up to the first answer in 153 of 154 S1 pairs, CF − B2 = net of 19 better and 15 worse S1 runs; on B1' the rule would fire in 141 of 151 answered runs | descriptive (exploratory; no GO / STOP) | [Syn] causes ranked by runs affected in the results file; fix options and a DRAFT registration (`docs/cf-fix-options.md`, `docs/cf2-draft.md`) | 0 | R/cf-failure-analysis.md |
| 63 | 2026-12-21 → 2026-12-23 | structured sub-call replies (arm SO) | general harness | a fixed bounded JSON reply for every root sub-call (B1' + `guided_regex`, one retry) raises the S1 official score over B1' without harm on CodeQA and S-NIAH | pre-registered test (pilot for validity, then main) | pilot S1 40 + CodeQA 19 (seed 1, SO); main S1 160 SO (B1' stored), CodeQA 19 × 4 B1R + SO, S-NIAH (`niah_single_1`, 16K) 50 × 1 B1R + SO; continuation kernel `so-cq-a2` for 4 runs (deviation) | S1 SO 40.168, B1' 40.329, SO − B1' −0.161208 points (12 / 18 / 10), exact p = 0.979448; CodeQA SO − B1R −5.263 (CI −15.79 to 5.26); S-NIAH −6.0 | STOP | none of c1–c4 met (p ≥ 0.05; effect < 0; CodeQA < −5; S-NIAH < −4); not INVALID (0 cut, 0 final format failures); SO roots had fewer runs with a completed sub-call (S1 74 vs 87 of 160) | 13.56 (pilot 1.70 + main 11.86) | R/structured-output.md; registration `bb0039d` |
| 64 | 2026-12-23 → 2026-12-23 | SO delegation analysis | general harness | why SO roots delegated less than B1' / B1R | post hoc offline analysis | stored SO, B1' and B1R rows and trajectories (S1 160 pairs, CodeQA 76, S-NIAH 50); `tools/so_delegation.py` | exploratory: the only turn-1 prompt difference is the 335-character metadata insertion; responses differ from turn 1 or 2 in every pair; in 78 pairs where only the baseline delegated, SO never wrote a sub-call; same-prompt references B1 vs B1' and B1 vs B1R 0 discordant pairs of 236 | descriptive (exploratory; no GO / STOP) | [Syn] explanations ranked in the results file; the metadata sentence or its perturbation, not the replies, is the most supported | 0 | R/so-delegation.md |
| 65 | 2026-12-23 → 2026-12-23 | coverage measure v2 (validation) | diagnosis | a general reading measure (context units whose content entered a root or sub-call prompt; code scans separate) meets a pass rule fixed before its run | registered validation (pass rule committed before the run; one revision allowed) | 13 + 14 synthetic traces; 38 B1' runs with line coverage ≥ 0.90; stored CF, B2, B1', B1R, SO runs (S1, CodeQA, S-NIAH); `tools/coverage_v2.py` | v2.0: R1 13/13, R2 18/38 → FAIL; v2.1 (≥ 20 characters marked; deviation): new set 14/14 (max error 0.0012), R2 38/38 (min 0.9107) → PASS | PASS (v2.1, after one registered revision) | v2.0's 50% threshold missed lines sent in part; R2 is not an independent check of v2.1 (chosen after seeing it) | 0 | R/coverage-v2.md |

Notes:
- #13: the first session (version 11) executed 78 of 160 runs (INCOMPLETE); the registered re-run (version 12) completed it. Its 6.99 GPU-h also covers the 33 H-131K fill-in runs of #12.
- The K/C session with a root was first not pushed (NOT ROBUST rule of #34; decision-log 2026-11-30). It was registered again and run as #39 (decision-log 2026-12-02).
- Not rows: summaries and proposals that ran nothing: [phase1-summary.md](../results/phase1-summary.md), [method-phase-summary.md](../results/method-phase-summary.md), [method-summary-table.md](../results/method-summary-table.md), [window-inventory.md](../results/window-inventory.md), [benchmark-feasibility.md](benchmark-feasibility.md).

## 2. Ideas proposed but not run

| Idea | Proposed in | Status | Reason recorded | Source of the decision |
|---|---|---|---|---|
| Gap 2 (C4) and Gap 3 (C7) as the research gap | [research-gap.md](research-gap.md) | dropped | C1 (Gap 1) selected over C4 and C7; C4 and C8 "compete with the quota; revisit after Phase 1" | decision-log (row "not recorded"); [phase2-improvement-plan.md](phase2-improvement-plan.md), "Not proposed for Phase 2" |
| Phase 1 option F at 16K (truncation × depth at 500 / 20,000) | [phase1-evidence-plan.md](phase1-evidence-plan.md) §3 | replaced | at 16K only the unrealistic 500-character cut binds; realistic cuts need longer inputs (memory check first). The read budget at 131K (#23) was run instead [Syn] | phase1-evidence-plan §9a fact 3; gap1-next-steps-draft §2 item (b) |
| Phase 1 option G (iteration cap 12 vs. 30) | phase1-evidence-plan §3 | not run | [Unv] (the plan notes that the cap bound in at most 3 runs per configuration at 16K) | – |
| Phase 1 option I (turn-cap visibility) | phase1-evidence-plan §3 | not run | [Unv] | – |
| Draft C: 131K prompt effect on 8 new windows | [gap1-next-steps-draft.md](gap1-next-steps-draft.md) §5; registered `5015be1` | approved, then postponed | the mentor's review of Report 04: both 131K directions come later; then the review of the 16K findings: it stays postponed | decision-log 2026-11-09, 2026-11-11 |
| Draft D: sub-call window alignment (D-i memory check) | gap1-next-steps-draft §6 | not run | [Unv] (the draft recommended D-iii, keeping 65,536) | – |
| Second-model redesign options c1 (depth 0 only) and c2 (replay the 4B's sub-call prompts to the 8B) | project lead's message after the pilot (#21) | not pursued | not pursued after the mentor's review of Report 04; (c') was chosen | decision-log 2026-11-09, 2026-11-10 |
| Mentor's suggestions of 2026-11-18: adaptive verification against random, majority and uncertainty selection under one budget; LoRA if errors are systematic | decision-log 2026-11-18 | not adopted as the plan | "Suggestions recorded; not adopted as the plan. To be evaluated by the project lead before any design." Later work followed the mentor's reply R9 (directions (b) and (c)) | decision-log 2026-11-18, 2026-11-25 |
| K-prefix confidence, re-run after the out-of-memory stop | #29 | not re-run | "K-prefix stays descriptive with its out-of-memory limit and is not re-run" | decision-log 2026-11-25 |
| R2 format (symmetric yes / no, log-prob) | registered with #33 | closed | its scoring sanity check failed; the model generates "yes" for the false sanity item, no pipeline defect | decision-log 2026-11-28, 2026-11-30 |
| Phase 2 candidate 1: constant-size stdout metadata | [phase2-improvement-plan.md](phase2-improvement-plan.md) | not run | [Unv]; the file is marked "partly superseded" (2026-11-26) | phase2-improvement-plan, status line |
| Phase 2 candidate 2: guardrails for small models | phase2-improvement-plan | not run | [Unv]; file "partly superseded" | phase2-improvement-plan, status line |
| Phase 2 candidate 4: per-chunk classification with deterministic aggregation | phase2-improvement-plan | not run under this name | [Unv]; file "partly superseded". Whether HL / HA (#42–#46) implement it is not stated in any source [Unv] | phase2-improvement-plan, status line |
| S-NIAH (RULER `niah_single_2`) baseline | [benchmark-feasibility.md](benchmark-feasibility.md) §3 | not run | [Unv] (OOLONG-Pairs and CodeQA were registered; no decision on S-NIAH recorded) | – |
| CF2: actionable coverage gate with a unit-aware measure | [cf2-draft.md](cf2-draft.md) (`a8380fd`) | not run: superseded by (a) | the draft still relies on the root following a prompt (5 of 291 delegations after a CF prompt on S1); the mentor chose direction (a) | decision-log 2026-12-21 |
| Missing-information plan (arm MI; NEU control) | [mi-design.md](mi-design.md), registration [mi.md](mi.md) (`d88e94b`) | main approved, not yet run (2026-12-24) | the final direction of 2026-12-23 (decision-log); pilot VALID (`outputs/mi_pilot_validity.json`); main part and NEU approved 2026-12-24; tests `tools/test_mi.py` 11/11 PASS | decision-log 2026-12-23, 2026-12-24 |
| Structured sub-call replies (arm SO, direction (a)) | [structured-output.md](structured-output.md), design [structured-output-design.md](structured-output-design.md) | run: moved to §1 as #63 (STOP, 2026-12-23); listed here because it was proposed in §2 on 2026-12-21; not counted in §2 | pilot (validity only) then S1 SO − B1' (one test), CodeQA and S-NIAH (`niah_single_1`, 16K, 50 tasks) no-harm conditions; GPU-h point 13.18, high 24.85; actual 13.56 (pilot 1.70, main 11.86 incl. `so-cq-a2` 0.15) | decision-log 2026-12-21 |

## 3. Summary

**Counts [Syn]** (from §1 and §2):
- Ideas: 65 in §1 (all run) + 16 proposed but not run (§2; including CF2, superseded, and MI, main approved, not yet run; the SO entry of §2 is now #63 and not counted there) = **81** ideas recorded. *Updated 2026-12-23 (#65, MI): previously 64 + 15 = 79; before that 62 + 16 = 78.*

**By decision:**

| Decision | Rows |
|---|---|
| GO | 6 (#22, #28, #33 for R1-keyed, #43, #51, #52) |
| STOP | 17 (#21, #27, #29, #30, #34 NOT ROBUST, #35, #38, #39, #40, #41, #42, #44, #45, #46, #56, #57, #63); #33 also has STOP for R3 and R2 |
| INVALID | 1 (#59) |
| INCOMPLETE | 1 (#54); #13's first session was INCOMPLETE before the registered re-run |
| DETECTED (tests before the GO / STOP rules) | 3 (#7, #16, #17 primary) |
| NOT DETECTED | 9 (#4, #9, #10, #12, #13, #18, #20, #25, #31) |
| No confirmatory analysis (determinism sample failed) | 1 (#23) |
| Diagnosis decision (METHOD_4B_DEFINITIONS) | 1 (#49) |
| Descriptive | 24 (including #64) |
| CONFIRMED (single registered test) | 1 (#61) |
| Measure validation PASS (after one registered revision) | 1 (#65) |
| **Total** | **65** |

**By type:** pre-registered test 34 (including #4, #49, #61 and #63); pilot 7 (#8, #11, #21, #22, #41, #57, #59); descriptive baseline 7 (#1, #2, #3, #5, #36, #54, #55); post hoc offline analysis 16 (including #58, #60, #62, #64); registered measure validation 1 (#65).

**By phase:**

| Phase | Rows | GO | STOP | INCOMPLETE | DETECTED / NOT DETECTED | Other |
|---|---|---|---|---|---|---|
| Baseline reproduction | 20 | 1 (#22) | 1 (#21) | 1 (#54) | 1 / 9 | 7 (descriptive 6, no confirmatory analysis 1) |
| Sub-call labels and formats | 13 | 2 (#28, #33) | 9 | 0 | 0 / 0 | 2 descriptive |
| LLM–harness split (HA and variants) | 7 | 3 (#43, #51, #52) | 4 | 0 | 0 / 0 | 0 |
| Diagnosis | 17 | 0 | 0 | 0 | 2 / 0 (#16, #17; #17's secondary was NOT DETECTED) | 15 (descriptive 13, diagnosis decision 1, measure validation 1 (#65)) |
| General harness | 8 | 0 | 3 (#56, #57, #63) | 0 | 0 / 0 | 3 descriptive (#58, #62, #64), 1 INVALID (#59), 1 CONFIRMED (#61) |

(#17 is counted once under DETECTED in the decision table.)

**GPU-h:** about **171.98** in total = 116.20 up to #44 (run table of `results/README.md`, which includes the estimates ~7.60, ~0.58 and ~0.17) + 0.45 (#49) + 0.13 + 5.58 (#51) + 0.94 (#52) + 5.95 (#54) + 1.50 (#55) + 18.70 (#56) + 1.93 (#57) + 3.20 (#59) + 3.84 (#61) + 13.56 (#63). *Updated 2026-12-23: previously 158.42.*

**Re-runs because of an error or a deviation (14):**
- **Kaggle sessions (6):**
  - #12: 33 H-131K runs skipped at the budget were run as fill-in in version 11.
  - #13: 82 runs skipped at the deadline were re-run in version 12.
  - #23: a run looped in version 19, so 239 runs were re-run in amended versions 20–21.
  - #27: a kernel fault (the 8B worker kept GPU memory) left check D at 0 of 3,735, so session 3 ran under Amendment 2.
  - #31: the determinism gate failed, so the fallback session `cb-full-d1` ran.
  - #63: after a hang (hard guard stop 663.6 s late, default answer after 8,665.4 s), 4 runs of `so-cq-a` were skipped at the budget and run in the continuation kernel `so-cq-a2` (approved deviation, `c51a52e`, `502223d`).
  - Sources: the run table of `results/README.md`; decision-log 2026-11-13 and 2026-11-23.
- **Analysis runs (8):**
  - #15: regex fix, tool re-run (LOG.md, "Strategy regex fixed").
  - #31: the system python3 lacked pyarrow; re-run once (LOG.md, "Deviation (2026-11-26)").
  - #32: self-check failed; counter fixed and re-run (LOG.md, "Deviation", approved 2026-11-27).
  - #40: crash on a corrupted trajectory; the one allowed re-run (LOG.md, "Run 2").
  - #48: attempt 1 crashed before any output (LOG.md, `label_error_descr.py`).
  - #51: `parse_codes` fixed; codes step re-run once (Amendment 1, decision-log 2026-12-10).
  - #63: the main analysis was killed by the out-of-memory killer before any output; the one allowed re-run after memory was freed (LOG.md, 2026-12-22 and 2026-12-23).
  - #64: the "sub-call written" definition matched `llm_query` only; corrected to the runner's regex before the counts were read and re-run (results/so-delegation.md).
- **Deviations without a re-run (9):**
  - #33: empty `sf_scores.jsonl` created before the run.
  - #34: Amendment 1, compact kernel.
  - #53: correct / wrong taken from the registered score (LOG.md).
  - #54: analysis tool written after the download (LOG.md).
  - Deadline guard added to every d1 runner from 2026-12-13 (LOG.md).
  - #55: file coverage not measurable as files (LOG.md).
  - #56: two pushes without `--accelerator … --timeout` (LOG.md).
  - Process: the one-time commit rewrite of `8ac7d82` (decision-log 2026-12-10).
  - #58: the ME v2 parameter-selection rule changed from the upper to the point estimate, because the first rule was infeasible (docs/map-extract-pilot-v2.md, "Parameter selection (deviation)"; decision-log 2026-12-16).

## 4. Groups of STOP reasons (proposed by the agent [Syn])

The grouping is a proposal; the reasons inside each group are copied from §1. A row can sit in more than one group.

| Group (proposed) | Rows |
|---|---|
| The root did not follow the guidance or did not use the tool or harness signal | #39 (14 of 160 runs sent a numbered batch), #40 (0 of 160 called `label_lines`), #41 (0 of 24), #56 (mean coverage 0.0280 before a gate prompt, 0.0375 after), #63 (`sub_llm_records` in the root's code of 4 of 286 SO runs) |
| No-harm condition not met | #63 (CodeQA SO − B1R −5.263 < −5; S-NIAH −6.0 < −4) |
| Better labels or more labels read, but answers not better | #45 (V4 labels more accurate, answers not), #46 (parser 2 reads more labels, T1 −2.8) |
| Answer-level fixes below the registered threshold (net fixed runs < 14 or not above random) | #27, #29, #30, #34, #35, #33 (R3 part) |
| Not enough power: positive estimate below the MDE, not rejected | #39 (+7.29, MDE about 18.3), #42 (+10.42, MDE about 18.3), #44 (+12.80, MDE 18.0), #56 (T1 +3.08), #57 (+2.91 on one seed) |
| Implementation or configuration error | #57 (65 of 80 S1 extraction replies cut at the 1,024-token limit copied from the d1 sub-call setting) |
| Saving sub-calls lost correct answers | #38 (Δ −3.14 with 0.093 of the asks) |
| Pilot gate not passed (feasibility or compliance) | #21 (think tags, looping run), #41 (helper never called) |

#59 is INVALID, not STOP, and is not grouped: its S1 cut share was 0.3625 (> 0.10) with `max_tokens` 4,096 ([results/map-extract-pilot-v2.md](../results/map-extract-pilot-v2.md)).

## 5. Rule for new rows
From 2026-12-16 every new GO / STOP / INVALID / INCOMPLETE decision adds one row to §1 (and updates §3) in the same commit as the result (HANDOFF §11). The map-extract direction ended by its registered stop rule on 2026-12-16 (#57 STOP, #59 INVALID; no v3). Direction (a), structured sub-call replies (#63 STOP, #64 descriptive), was **closed** on the project lead's decision of 2026-12-23 after the mentor's new comments: SO is not re-run or revised (decision-log 2026-12-23).
