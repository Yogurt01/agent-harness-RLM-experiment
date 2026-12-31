# Experiment matrix (2026-12-30)

**Status:** a matrix of every experiment that was run, either registered or with a descriptive result. It was compiled on the project lead's order of 2026-12-30, after the mentor's comment of 28 Dec (decision-log row 2026-12-28, recorded 2026-12-30). Every row comes from §1 of [experiment-ledger.md](experiment-ledger.md) (67 rows, #1–#67; #67 added 2026-12-31). Every number is copied from that row; the results file named in the last column holds it. No number is recomputed, and no new analysis is made. The compact table for the paper is in [paper/tables/matrix.tex](../paper/tables/matrix.tex) (section "Compact table" below). Aggregates only.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). Never present them as evidence for or against recursion. Rows #2 and #3 therefore show no depth-1 − depth-0 difference.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

## How to read the matrix [Syn]
- **Phase:** the order's four phases, mapped from the ledger phases:
  - *reproduction*: ledger "baseline reproduction";
  - *label / HA*: ledger "sub-call labels and formats" and "LLM–harness split";
  - *general harness*: ledger "general harness";
  - *diagnosis*: ledger "diagnosis".
- **Decision step:** the component that makes the step the experiment changes or measures. This is a classification by the agent, not a source statement.
  - *root*: the root LLM writes the code, delegates and answers.
  - *harness*: fixed code makes the step. In HA the LLM only plans and code counts. In the unit-level label checks no root runs.
  - *–*: no intervention (an offline analysis or an infrastructure check).
- **Scope:**
  - *task-specific*: the change uses OOLONG's line format, its labels or gold sub-call replies.
  - *general*: the same change for every benchmark.
  - *baseline*: no change to the method.
  - *–*: no intervention.
- **Data:** benchmark × tasks × seeds as in the ledger. S1 = the 40 option-H trec_coarse tasks at 16K; K131 = the 131,072-token trec_coarse windows.
- **Test, difference, p:** the registered main test, its difference in points and its exact p-value as given in the ledger. "–" means no test. Descriptive rows give their key value in the difference column.
- **Label:** the word the source uses. Before the GO / STOP rules, confirmatory tests were reported as DETECTED / NOT DETECTED; those words are kept. Other source words are kept as well: PASS, METHOD_4B_DEFINITIONS, NOT ROBUST and "no confirmatory analysis".
- **GPU-h:** as in the ledger; "~" marks an estimate recorded there.
- **Source:** "R/" = `results/`. Every number in the row is in that file, or in the run table of [results/README.md](../results/README.md) where the ledger names it.

## Matrix

| # | Short name | Phase | Change | Decision step | Scope | Data (benchmark × tasks × seeds) | Main test | Difference | p | Label | GPU-h | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | v1 | reproduction | RLM setup, Qwen3-8B | root | baseline | needle + 5 OOLONG @16K, Qwen3-8B | – | OOLONG 2/5 fully correct at depth 0 and 1 | – | descriptive | 0.24 | R/v1-feasibility-8b.md |
| 2 | v2 | reproduction | depth 0 and depth 1, Qwen3-8B | root | baseline | 20 OOLONG @16K, Qwen3-8B | – | d0 5/20 (25.0); d1 **unreliable** | – | descriptive | 1.21 | R/v2-8b-20-tasks.md |
| 3 | v3 | reproduction | as v2, Qwen3-4B | root | baseline | same 20 tasks | – | d0 5/20 (25.0); d1 **unreliable** | – | descriptive | 0.92 | R/v3-4b-20-tasks.md |
| 4 | v4 truncation sweep | reproduction | stdout cut 500 / 2,000 / 5,000 / 20,000 | root | baseline | same 20, depth 0 × seeds 1–2 | cut effect on depth-0 accuracy | no effect detected at 500; 2,000 and 5,000 untested | – | NOT DETECTED | 2.12 | R/v4-truncation-sweep.md |
| 5 | R1 replay | diagnosis | replay of v3 sub-calls, with and without `Connection: close` | – | – | v3 sub-call sequences | – | errors 188 / 190 / 175–187; 0 of 1,244 with `Connection: close` | – | descriptive | 0.40 | R/replay-v1-event-loop.md |
| 6 | power / MDE at 16K | diagnosis | – | – | – | simulation on v4 scores | – | sensitivity estimates | – | descriptive | 0 | R/power-mde-16k.md |
| 7 | v5 option H (P vs. L) | reproduction | depth-0 prompt: library (L) vs. paper (P) | root | baseline | S1 × 4 seeds, depth 0 | L − P, fully correct | +16.9 | 0.000328 (Holm over three) | DETECTED | 4.92 | R/v5-option-h.md |
| 8 | depth-1 pilot + memory check | reproduction | depth-1 time and memory | root | baseline | 6 tasks × 2 seeds | – | no scores; 65,536 starts, 131,072 refused | – | descriptive (pilot) | 0.44 | R/README.md run table; R/stepA-depth1.md |
| 9 | Step A (d1 vs. d0 L) | reproduction | depth 1 vs. depth 0 | root | baseline | S1 × 4 seeds | Δ_L = d1 − L | −3.8 | 0.373 (Holm) | NOT DETECTED | 3.96 | R/stepA-depth1.md |
| 10 | arm P' | reproduction | metadata sub-LLM sentence removed from P | root | baseline | S1 × 4 seeds, depth 0 | P' − P | +1.9 | 0.788 | NOT DETECTED | 2.40 | R/pclean.md |
| 11 | long-input pilot | reproduction | read cut at 65K / 131K | root | baseline | 10 tasks each @65,536 and @131,072 | – | no scores; cuts bind in 9 / 4 / 1 and 8 / 5 / 0 of 10 tasks | – | descriptive (pilot) | 0.50 | R/pilot-long.md |
| 12 | H-131K (L vs. P') | reproduction | prompt effect at 131K | root | baseline | 40 tasks @131K × 4 seeds (35 complete) | L − P' | +10.0 | 0.105 (35 tasks) | NOT DETECTED | 6.39 | R/h131k.md |
| 13 | Step A-131K | reproduction | depth 1 vs. depth 0 at 131K | root | baseline | 40 tasks @131K × 4 seeds | Δ_L | +5.6 | 0.222 (Holm) | NOT DETECTED | 6.99 + 6.01 | R/stepA131k-partial.md; R/stepA131k.md |
| 14 | coverage analysis | diagnosis | – | – | – | 16K and 131K arms | – | coverage per arm | – | descriptive | 0 | R/coverage-analysis.md |
| 15 | mechanism analysis | diagnosis | – | – | – | 16K and 131K arms | – | strategies per arm; label accuracy | – | descriptive | 0 | R/mechanism-analysis.md |
| 16 | oracle sub-calls | diagnosis | gold replies to single-question sub-calls | root | task-specific | S1 × 4 seeds, depth 1 | d1_oracle − d1 | +12.5 | 6.1e-05 | DETECTED | 3.25 | R/oracle.md |
| 17 | noisy oracle | diagnosis | replies with accuracy q = 0.73 / 0.90 | root | task-specific | S1 × 4 seeds | oracle − noisy073 (secondary: noisy073 − d1) | +8.8 (secondary +3.8) | 0.000488 (secondary 0.213) | DETECTED (secondary NOT DETECTED) | 1.91 | R/noisy-oracle.md |
| 18 | window replication | reproduction | option H and Step A on 8 new windows | root | baseline | 40 tasks on 8 windows of 4 datasets @16K × 4 seeds | T1 L − P; T2 d1 − L | +6.2; +4.4 | 0.378; 0.118 | NOT DETECTED | 7.35 | R/window-replication.md |
| 19 | window-replication T2 decomposition | diagnosis | – | – | – | #18 runs | – | all of T2 (+4.375) from the 45 pairs with a sub-call attempted | – | descriptive | 0 | R/wrep-t2-decomposition.md |
| 20 | H1 / H2 attribution | reproduction | which L feature carries the prompt effect | root | baseline | S1 × 4 seeds, depth 0 | A1 H1 − P; A2 L − H2 | +6.25; +8.75 | 0.224; 0.053 (Holm, nothing rejected) | NOT DETECTED | 5.52 | R/attr-h1h2.md |
| 21 | second-model pilot (Qwen3-8B) | reproduction | Qwen3-8B on the 16K design | root | baseline | 3 tasks + 20 stress prompts, Qwen3-8B | pilot gates | 6 of 20 stress replies with a think tag; 2 of 5 runs executed | – | STOP (C2, C3, C8) | 1.18 | R/README.md run table |
| 22 | second-model redesign pilot (c') | reproduction | enforced 900 s task limit | root | baseline | 5 tasks + 20 stress prompts, Qwen3-8B | pilot gates C1–C8 | C1–C8 hold; 1 of 5 depth-1 runs reached the limit | – | GO | 0.58 | R/README.md run table |
| 23 | read budget × depth at 128K | reproduction | 2,000-character cut × depth at 131K | root | baseline | 40 tasks @131K × 4 seeds | none (determinism sample 14 of 16 failed) | exploratory B1 −3.75; B2 +1.25 | exploratory 0.471; 0.871 | no confirmatory analysis | 11.46 + ~7.60 + 3.61 | R/read-budget-128k.md |
| 24 | robustness CIs | diagnosis | – | – | – | finished experiments | – | bootstrap intervals | – | descriptive | 0 | R/robustness-ci.md |
| 25 | second model (c') main | reproduction | option H and Step A for Qwen3-8B | root | baseline | S1 × 4 seeds, Qwen3-8B | T1 L − P; T2 d1 − L | +1.25; −3.75 | 0.818; 0.0625 (Holm, nothing rejected) | NOT DETECTED | 3.10 + 4.04 + 3.11 | R/second-model-cprime.md |
| 26 | sub-call repeat and error relevance | diagnosis | – | – | – | Step A, window replication, 8B runs | – | votes vs. single answers; scope rule | – | descriptive | 0 | R/subcall-repeat-relevance.md |
| 27 | label-check pilot (A, C, D, E) | label / HA | re-check of sub-call labels | harness | task-specific | 747 S1 units, no root | net fixed runs ≥ 14 | net fixed A 1, C 5, E 2; D incomplete | – | STOP | ~1.45 | R/label-check-pilot.md |
| 28 | margin-targeted gold checks | label / HA | margin-ordered gold checks | harness | task-specific | 50 S1 runs, offline | net fixed runs ≥ 14 | M1 net 17 with 2,944 checks | – | GO | 0 | R/margin-gold-checks.md |
| 29 | checker strength and confidence (F, K1) | label / HA | strong checker (F); confidence targeting (K1) | harness | task-specific | 747 S1 labels; Qwen2.5-32B-AWQ checker | net fixed runs ≥ 14 | F net 2; K1 net 9 | – | STOP (F, K1) | 1.38 | R/checker-strength-confidence.md |
| 30 | aggregate-aware correction (C1, B1) | label / HA | count correction with 200 gold checks | harness | task-specific | 50 S1 runs, offline | net fixed runs ≥ 14 | C1 mean net 3.63; B1 net 14, not above W's 95th percentile 14 | – | STOP (C1, B1) | 0 | R/aggregate-aware-correction.md |
| 31 | clean depth-0 baseline (L0) | reproduction | depth 0 without sub-call text | root | baseline | S1 × 4 seeds | T1 d1 − L0; T2 L − L0 | 0.0; +3.8 | 1.0; 0.608 | NOT DETECTED | 2.34 + 5.69 | R/clean-depth0-baseline.md |
| 32 | decomposition strategies | diagnosis | – | – | – | Step A, cb-full-d1, window replication, 8B | – | within a task, strategies differ little in S1 (−0.6 points over 26 tasks) | – | descriptive | 0 | R/decomposition-strategies.md |
| 33 | sub-call formats (R1-keyed, R3, R2) | label / HA | fixed sub-call format | harness | task-specific | 747 S1 units, no root | net fixed runs ≥ 14 (Holm) | R1-keyed net 14 (15 / 1); R3 net 10; R2 not sent | 0.000519 (R1-keyed) | GO (R1-keyed); STOP (R3; R2 incomplete) | ~0.17 | R/subcall-formats.md |
| 34 | R1-keyed robustness | label / HA | R1-keyed in new batchings | harness | task-specific | 747 S1 units in P1–P3 + 1,346 S2 units | median net ≥ 14 | net 7 / 14 / 13, median 13 | 0.092 (P1) | NOT ROBUST | 0.17 | R/r1keyed-robustness.md |
| 35 | cross-partition voting at 131K | label / HA | plurality of 20 replies | harness | task-specific | 4,944 K131 units, four batchings | net fixed runs ≥ 9 | A20 fixed 2, broken 7, net −5 | 0.180 | STOP | 0.55 | R/voting-131k.md |
| 36 | full-coverage replay | label / HA | every distinct question answered | harness | task-specific | 776 S1 and 5,075 K131 questions | – | 11,720 of 11,720 answered | – | descriptive | 0.67 | R/answer-driven-subcalls-exploration.md |
| 37 | answer-driven sub-calls, exploration | label / HA | policy simulation | – | task-specific | #36 S1 replies | – | – | – | descriptive | 0 | R/answer-driven-subcalls-exploration.md |
| 38 | answer-driven sub-calls, K131 confirmation | label / HA | answer-driven sub-call policy P2 | harness | task-specific | sealed K131 replies, 25 comparison tasks | Δ and its 95% lower bound | Δ −3.14 (lower bound −7.66); 0.093 of P0's asks | – | STOP | 0 | R/answer-driven-subcalls-k131.md |
| 39 | keyed batches with a root (K) | label / HA | guidance for numbered batches | root | task-specific | S1 × 4 seeds, 24 comparison tasks | K − d1 | +7.29 | 0.345 (Holm 0.690) | STOP | 8.45 | R/keyed-batches-root.md |
| 40 | labelling helper in the REPL (H) | label / HA | REPL helper `label_lines` | root | task-specific | S1 × 4 seeds | H − d1 | −3.125 | 0.725 (Holm 1.0) | STOP | 4.01 | R/labelling-helper.md |
| 41 | helper compliance pilot (H2) | label / HA | helper listed as a custom tool | root | task-specific | 24 comparison tasks × seed 1 | compliance ≥ 12 of 24 | 0 of 24 runs called the helper | – | STOP | 0.63 | R/helper-compliance-pilot.md |
| 42 | harness-labelled context (HL) | label / HA | harness labels every line; the root counts | root | task-specific | S1 × 4 seeds | HL − d1 | +10.4167 | 0.3615 (Holm 0.5548) | STOP | 1.10 | R/harness-labelled-context.md |
| 43 | planner + harness executor (HA) 16K | label / HA | the LLM only plans; code counts | harness | task-specific | 36 tasks with a counting rule × 4 seeds | HA − d1 | +26.0417 | 0.0416 (Holm 0.0471) | GO | 0.24 | R/planner-harness-executor.md |
| 44 | HA at 131K | label / HA | as #43 at 131K, 20 label sets | harness | task-specific | 39 tasks @131K × 4 seeds | HA − d1 | +12.8000 | 0.2279 (Holm 0.3506) | STOP | 0.14 | R/planner-harness-executor-131k.md |
| 45 | majority labels in the harness (V4) | label / HA | majority over 4 labellings | harness | task-specific | K131, 25 comparison tasks, offline | V4 − HA | −3.8000 | 0.3125 (Holm 0.625) | STOP | 0 | R/majority-labels-harness.md |
| 46 | parser re-read (parser 2) at 131K | label / HA | second parser for the labels | harness | task-specific | 20 stored K131 label sets, offline | HA-parser2 − HA-original | −2.8000 | 1.0 (Holm 1.0) | STOP | 0 | R/parser-reread-k131.md |
| 47 | cost accounting | diagnosis | – | – | – | d1, L0, HA logs | – | d1 34,891 / 101,858 tokens per run (16K / 131K) | – | descriptive | 0 | R/cost-accounting.md |
| 48 | structure of label errors (E1–E3) | diagnosis | – | – | – | HA label sets | – | E1 Spearman +0.63 / +0.58 (16K), +0.35 / +0.32 (131K) | – | descriptive | 0 | R/label-error-structure.md |
| 49 | diagnosis S (systematic label errors) | diagnosis | labelling arms (a)–(d) on systematic errors | harness | task-specific | 829 systematic + 829 control units, 5 seeds | per-arm thresholds | arm (d): systematic right 55.73%, control broken 2.90% | – | METHOD_4B_DEFINITIONS | 0.45 | R/diagnosis-systematic.md |
| 50 | HA dataset feasibility | diagnosis | – | – | – | 16K rows of 10 datasets, no model | – | header rule reads the label set in 3 of 10 datasets | – | descriptive | 0 | R/dataset-feasibility.md |
| 51 | generalization G (agnews, yahoo, spam) | label / HA | HA on 3 new datasets | harness | task-specific | 69 comparison tasks, 3 datasets @16K | T = HA − d1 | +45.36 | < 0.0000005 | GO | 0.13 + 5.58 | R/generalization-16k.md |
| 52 | label definitions in the 4B prompt (DEF) at 131K | label / HA | label definitions in the labelling prompt | harness | task-specific | K131, 25 comparison tasks | HA-DEF − HA-original | +18.2 | 0.003906 (Holm 0.004105) | GO | 0.94 | R/def-labels-k131.md |
| 53 | stage diagnosis of d1 runs | diagnosis | – | – | – | 458 diagnosable d1 runs (S1, K131, G) | – | primary stage and flags per run | – | descriptive | 0 | R/stage-diagnosis-d1.md |
| 54 | OOLONG-Pairs d1 baseline | reproduction | d1 baseline at 32K | root | baseline | 20 queries × 4 seeds @32K | – | 20 of 80 runs; executed mean F1 17.78 | – | INCOMPLETE | 5.95 | R/oolong-pairs-d1.md |
| 55 | CodeQA d1 baseline | reproduction | d1 baseline on LongBench-v2 code tasks | root | baseline | CodeQA 19 tasks × 4 seeds | – | accuracy 35.53% (76 of 76 runs) | – | descriptive | 1.50 | R/codeqa-d1.md |
| 56 | coverage gate (B2, CF) | general harness | paper prompt (B2); coverage gate (CF) | root | general | S1 × 4 seeds; CodeQA 19 × 4 | T1 CF − B2 (T2 B2 − B1) | +3.0825 (T2 −14.966) | 0.2147, Holm 0.2147 (T2 Holm 0.0188) | STOP | 18.70 | R/coverage-gate.md |
| 57 | map-extract pilot (ME) | general harness | harness scan of the whole context before the root | root | general | S1 × seed 1; CodeQA 19 × seed 1 | ME − B1 ≥ +5 points (pilot rule) | S1 +2.914; CodeQA +5.26 | – | STOP | 1.93 | R/map-extract-pilot.md |
| 58 | ME v2 parameter selection (deviation) | general harness | – (offline choice of part size and `max_tokens`) | – | general | output lengths of the v1 extraction replies | – | S1 point cut share 0.234 / 0.037 / 0.038 / 0.040 | – | descriptive | 0 | docs/map-extract-pilot-v2.md |
| 59 | map-extract pilot v2 (ME v2) | general harness | as #57 with parts ≤ 4,000 tokens, `max_tokens` 4,096 | root | general | S1 × seed 1; CodeQA 19 × seed 1 | validity: S1 cut share ≤ 0.10 | S1 cut share 0.3625 (58 of 160); not scored | – | INVALID | 3.20 | R/map-extract-pilot-v2.md |
| 60 | 8B root stage diagnosis | diagnosis | – | – | – | stored d1 runs on the 40 h40 tasks, 8B vs. 4B, 144 runs each | – | runs without a sub-call 70.1% vs. 40.3%; official score 18.984 vs. 40.330 | – | descriptive | 0 | R/stage-diagnosis-8b.md |
| 61 | B1 re-run on S1 (B1') | general harness | B1 re-run in the B2 runner | root | baseline | S1 × 4 seeds (160 new B1' runs) | B2 − B1' | −14.965157 | 0.008456 | CONFIRMED | 3.84 | R/b1r-rerun.md |
| 62 | CF failure analysis | general harness | – | – | – | stored CF, B2, B1', B1 runs | – | prompted turns that delegated unread context: S1 5 of 291, CodeQA 11 of 52 | – | descriptive | 0 | R/cf-failure-analysis.md |
| 63 | structured sub-call replies (SO) | general harness | bounded JSON reply for every root sub-call | root | general | S1 × 4 seeds; CodeQA 19 × 4; S-NIAH 50 × 1 | SO − B1', S1 official | −0.161208 (CodeQA −5.263; S-NIAH −6.0) | 0.979448 | STOP | 13.56 | R/structured-output.md |
| 64 | SO delegation analysis | general harness | – | – | – | stored SO, B1', B1R runs | – | in 78 pairs where only the baseline delegated, SO never wrote a sub-call | – | descriptive | 0 | R/so-delegation.md |
| 65 | coverage measure v2 (validation) | diagnosis | – (measure) | – | general | 13 + 14 synthetic traces; 38 B1' runs; stored runs | registered pass rule | v2.0 FAIL (R2 18/38); v2.1 PASS (R2 38/38) | – | PASS (after one registered revision) | 0 | R/coverage-v2.md |
| 66 | missing-information plan (MI; NEU control) | general harness | fixed plan request at the end of the turn-1 message; NEU = neutral text | root | general | S1 × 4 seeds; CodeQA 19 × 4; S-NIAH 50 × 1; NEU S1 × 4 | MI − B1', S1 ceiling score (b* = 74,216) | −2.0069492561934026 (CodeQA −2.632; S-NIAH −2.0; NEU − B1' −6.513, descriptive) | 0.7153815208002925 | STOP | 9.43 | R/mi.md |
| 67 | prompt sensitivity (PS; NEU-A, NEU-B) | general harness | NEU's neutral text (NEU-A) at the end of the turn-1 message; NEU-B = a second neutral text, descriptive | root | general | imdb 14, metaphors 13, multinli 13 (OOLONG-synth test split, 16K) × 2 seeds; B1R, NEU, NEUB + 4 determinism re-runs | NEU-A − B1', share of runs without a completed sub-call | −0.0125 (a share, not points; NEU-B − B1' −0.1375, descriptive) | 1.0 | NOT CONFIRMED | 5.52 | R/ps.md |

## Counts [Syn]
**Rows: 67** (#1–#67 of the ledger). Ideas that were not run are not rows; they are in §2 of the ledger and in [pending-review.md](pending-review.md).

| Phase | Rows | Decision step root / harness / – | Scope task-specific / general / baseline / – |
|---|---|---|---|
| Reproduction | 20 | 20 / 0 / 0 | 0 / 0 / 20 / 0 |
| Label / HA | 20 | 4 / 15 / 1 | 20 / 0 / 0 / 0 |
| General harness | 10 | 7 / 0 / 3 | 0 / 7 / 1 / 2 |
| Diagnosis | 17 | 2 / 1 / 14 | 3 / 1 / 0 / 13 |
| **Total** | **67** | **33 / 16 / 18** | **23 / 8 / 21 / 15** |

- Per phase: reproduction #1–#4, #7–#13, #18, #20–#23, #25, #31, #54, #55; label / HA #27–#30, #33–#46, #51, #52; general harness #56–#59, #61–#64, #66, #67; diagnosis #5, #6, #14–#17, #19, #24, #26, #32, #47–#50, #53, #60, #65.
- Every GO of the method work (#28, #33 R1-keyed, #43, #51, #52) has the decision step in the harness and a task-specific scope. Every STOP of the general harness phase (#56, #57, #63, #66) has the decision step in the root. #67 (PS, NOT CONFIRMED) also has the decision step in the root; it is a test of delegation, not a STOP. This is the pattern of [why-stop.md](../results/why-stop.md) §4.

## Compact table (paper) [Src]
Each cell gives the label and the difference in points against the arm's comparator. "–" marks a cell that was not run. LaTeX version: [paper/tables/matrix.tex](../paper/tables/matrix.tex).

| Benchmark | B2 prompt | CF | Map-extract | SO | MI | NEUTRAL | HA | DEF |
|---|---|---|---|---|---|---|---|---|
| OOLONG 16K (S1) | CONFIRMED, B2 − B1' −14.97 (#61) | STOP, CF − B2 +3.08 (#56) | STOP, ME − B1 +2.91, 1 seed (#57); ME v2 INVALID (#59) | STOP, SO − B1' −0.16 (#63) | STOP, MI − B1' −2.01, ceiling (#66) | descriptive, NEU − B1' −6.51, ceiling (#66) | GO, HA − d1 +26.04, comparison tasks (#43) | – |
| OOLONG 128K (K131) | – | – | – | – | – | – | STOP, HA − d1 +12.80 (#44) | GO, HA-DEF − HA +18.2 (#52) |
| OOLONG-Pairs (32K) | – | – | – | – | – | – | – | – |
| CodeQA (19 tasks) | guard, B2 − B1 −13.16 (#56) | guard, CF − B2 +1.32 (#56) | guard, ME − B1 +5.26, 1 seed (#57) | guard, SO − B1R −5.263 (#63) | guard, MI − B1R −2.632 (#66) | – | – | – |
| S-NIAH (`niah_single_1`, 50 tasks) | – | – | – | guard, SO − B1R −6.0 (#63) | guard, MI − B1R −2.0 (#66) | – | – | – |
| OOLONG-synth, other datasets (16K) | – | – | – | – | – | – | GO, HA − d1 +45.36, agnews / yahoo / spam (#51) | – |

Notes:
- **"guard"**: a no-harm condition of the experiment's rule with a point estimate and no test. The experiment's label is the one in the OOLONG 16K row.
- **CodeQA B2 − B1 −13.16** is from [coverage-gate.md](../results/coverage-gate.md), section "CodeQA".
- **OOLONG-Pairs** has only the INCOMPLETE d1 baseline (#54); no intervention was run there.
- **OOLONG-synth, other datasets**: the 16K windows of agnews, yahoo and spam. The window replication (#18) also ran on 4 other datasets at 16K, but it is a reproduction, not an intervention of this table.
- **Measures differ by cell:**
  - S1 cells use the official score with partial credit; MI and NEU use the ceiling score at b* = 74,216 tokens.
  - HA cells use fully correct on the comparison tasks.
  - CodeQA and S-NIAH cells use accuracy.
  - The cells are therefore not comparable across columns.
- **DEF at 16K:** the label-definition arm was first found by the unit-level diagnosis #49 (METHOD_4B_DEFINITIONS). That is not a benchmark score, so the cell is "–".
