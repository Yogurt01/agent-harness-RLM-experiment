# Paper outline: findings paper (candidate venue AITI 2027)

**Status: DRAFT outline, not a paper.** Written 2026-12-25 on the project lead's order (the mentor suggested a findings-style submission to AITI 2027). No new analysis and no new number: every value below is copied from the claims ledger [findings-16k-outline.md](findings-16k-outline.md) (claim IDs C…) or from the results file named. The MI main part is running; its outcome is left as **[MI RESULT PENDING]** and is not anticipated anywhere in this file. Aggregates only.

Reliability statements (from `CLAUDE.md`):
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). They are not used.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested".
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (C51).

## 1. Research question
Why does a small root model (Qwen3-4B-Instruct-2507) not split work well in a general harness (the RLM library), and do general harness changes help at the same compute budget? [Src] project lead's order of 2026-12-25. It narrows the approved project question "What exactly does recursion contribute beyond better information access and a properly controlled baseline?" ([findings-16k-outline.md](findings-16k-outline.md), top) [Syn].

"General" means a change that does not use knowledge of the benchmark's format. Changes that do (keyed batches, labelling helper, harness-labelled context, planner + harness executor) are reported as a separate, task-specific line (C133).

## 2. Title options
1. *Small Roots in a General Harness: Where Delegation Fails for a 4B Recursive Language Model*
2. *Prompt, Not Depth: Pre-Registered Findings on Delegation by a Small Root in Recursive Language Models*
3. *Why a 4B Root Does Not Delegate Well, and What General Harness Changes Did Not Fix*

## 3. Draft abstract (≤ 200 words)
> Recursive Language Models (RLMs) let a root model inspect a long context in a REPL and pass slices to sub-calls. This paper asks why a small root, Qwen3-4B-Instruct, delegates poorly in a general RLM harness, and whether general harness changes help at a matched compute budget. In pre-registered paired tests on OOLONG-synth at 16K tokens (40 tasks × 4 seeds), the system prompt mattered more than depth: the library prompt beat the paper-style depth-0 prompt by 16.9 points, while depth 1 with matched prompts gave no detected gain (−3.75 points). Gold labels for single-question sub-calls raised accuracy by 12.5 points, an upper bound rather than a method. A stage diagnosis of 458 depth-1 runs placed most failures in reading (58%) or in sub-call labels (33%). Three general interventions (a coverage gate, map-extract, structured sub-call replies) did not pass their registered criteria; a planner with a task-specific executor passed at 16K but not in its 131K replication. A missing-information prompt, tested against a neutral-text control under a token-budget ceiling, [MI RESULT PENDING]. All results come from one model family, small task sets and minimum detectable effects of 13–18 points; no novelty is claimed.

Sources of the abstract's numbers: +16.9 C10; −3.75 C12; +12.5 C13; 458 runs, 58.1% D, 32.7% P C135; interventions C142, C144, C145, C150; HA C125, C128; MDE C53, C121, C128.

## 4. Section structure

| Section | Claims used | Main numbers | Source files |
|---|---|---|---|
| 1. Introduction | C39–C44, C48, C10, C12, C135, C143, C150 | L − P +16.875 (p 0.000328); d1 − L −3.75; wrong runs D 58.1%, P 32.7%; B2 − B1' −14.97 CONFIRMED; SO − B1' −0.16 STOP | [paper_review/RLM.md](../paper_review/RLM.md); [results/v5-option-h.md](../results/v5-option-h.md); [results/stepA-depth1.md](../results/stepA-depth1.md); [results/stage-diagnosis-d1.md](../results/stage-diagnosis-d1.md); [results/b1r-rerun.md](../results/b1r-rerun.md); [results/structured-output.md](../results/structured-output.md) |
| 2. Related work | C39–C47, C49–C51 | 180 papers searched, 0 pre-emptions, 1 PARTIAL (C51) | [reading-list.md](reading-list.md); [method-prior-work.md](method-prior-work.md); `paper_review/` |
| 3. Setup | C52, C53, C54, C94, C141, C149, C150 (S-NIAH setting), C154; MI design ([mi.md](mi.md)) | 40 tasks × 4 seeds, 16,384 tokens, 20,000-character cut, 12 turns, 900 s; MDE 13.0 at 40 × 4; CodeQA 19 tasks; S-NIAH 50 tasks; coverage v2.1 PASS; MI ceiling b* = 74,216 tokens, MDE ≈ 16.1 | [results/v5-option-h.md](../results/v5-option-h.md); [results/power-mde-16k.md](../results/power-mde-16k.md); [results/codeqa-d1.md](../results/codeqa-d1.md); [results/coverage-v2.md](../results/coverage-v2.md); [mi.md](mi.md) |
| 4. Diagnosis | C1–C4, C10–C14, C26, C27, C32, C34, C56–C60, C106–C108, C135–C141, C146, C148, C151 | identity Δ_P = (L − P) + Δ_L: +13.125 = +16.875 − 3.75; d1 − L0 0.0 (p 1.0); oracle +12.5, noisy primary +8.75; sub-model label accuracy 72.0%; read too little 139 of 284 wrong runs; 205 runs without a completed sub-call; 8B root: 101 vs 58 runs without sub-call; turn-1 responses differ in 155 of 160 pairs after a 335-character insertion | [results/stepA-depth1.md](../results/stepA-depth1.md); [results/clean-depth0-baseline.md](../results/clean-depth0-baseline.md); [results/oracle.md](../results/oracle.md); [results/noisy-oracle.md](../results/noisy-oracle.md); [results/mechanism-analysis.md](../results/mechanism-analysis.md); [results/coverage-analysis.md](../results/coverage-analysis.md); [results/stage-diagnosis-d1.md](../results/stage-diagnosis-d1.md); [results/stage-diagnosis-8b.md](../results/stage-diagnosis-8b.md); [results/cf-failure-analysis.md](../results/cf-failure-analysis.md); [results/so-delegation.md](../results/so-delegation.md) |
| 5. Interventions | General: C142, C144, C145, C150, MI [MI RESULT PENDING]. Offline sub-call formats: C113–C119. Task-specific: C121–C129, C131 | CF − B2 +3.08 (p 0.215) STOP; ME − B1 +2.91 STOP; ME v2 INVALID; SO − B1' −0.16 (p 0.979) STOP; R1-keyed net 14 GO, then NOT ROBUST (median net 13); 131K voting STOP; K +7.29, H −3.13, HL +10.42 STOP; HA +26.04 (p 0.0416) GO at 16K, +12.80 (p 0.228) STOP at 131K | [results/coverage-gate.md](../results/coverage-gate.md); [results/map-extract-pilot.md](../results/map-extract-pilot.md); [results/map-extract-pilot-v2.md](../results/map-extract-pilot-v2.md); [results/structured-output.md](../results/structured-output.md); [results/subcall-formats.md](../results/subcall-formats.md); [results/r1keyed-robustness.md](../results/r1keyed-robustness.md); [results/voting-131k.md](../results/voting-131k.md); [results/method-summary-table.md](../results/method-summary-table.md); [results/planner-harness-executor.md](../results/planner-harness-executor.md); [results/planner-harness-executor-131k.md](../results/planner-harness-executor-131k.md) |
| 6. Discussion / Limitations | C15–C18, C61–C68, C85, C92, C93, C96–C105, C111, C112, C120, C133, C134, C152, C153 | window replication T1 +6.25, T2 +4.375 (not detected); 8B T1 +1.25, T2 −3.75 (not detected); 128K not detected; 13 confirmatory tests of C68 at Bonferroni 0.0038; ledger 64 rows, about 171.98 GPU-h, 14 re-runs after an error or deviation | [results/window-replication.md](../results/window-replication.md); [results/second-model-cprime.md](../results/second-model-cprime.md); [results/h131k.md](../results/h131k.md); [results/stepA131k.md](../results/stepA131k.md); [results/read-budget-128k.md](../results/read-budget-128k.md); [results/robustness-ci.md](../results/robustness-ci.md); [experiment-ledger.md](experiment-ledger.md) |
| 7. Conclusion | C10, C12, C13, C135, C142, C150, MI [MI RESULT PENDING] | as above; no new number | as above |

## 5. Main claims, by certainty

### 5a. Registered tests with a recorded decision
Detected, GO or CONFIRMED:
- C10: G2, library prompt L beats paper-style prompt P at depth 0, +16.875 (p 0.000328; Holm rejected).
- C13: gold single-question sub-call labels raise depth-1 accuracy, +12.5 (p 6.1e-05); an upper bound, not a method.
- C14: at a fixed bare-label format, accuracy at the sub-model's level loses most of the oracle gain, +8.75 (p 0.000488).
- C143: B2 − B1' = −14.97 points (p 0.0085), CONFIRMED (S1 only; the prompt difference is a bundle).
- C113: R1-keyed sub-call format GO offline (net 14; Holm-adjusted p 0.0016); then NOT ROBUST (C114).
- C125: planner + harness executor GO at 16K on one label set, +26.04 (p 0.0416); task-specific (C133); would not survive a correction across families (C134).

Not detected, STOP, INVALID or NOT ROBUST:
- Depth with matched prompts: C12 (16K), C16 (8 windows), C63 (128K), C97 (Qwen3-8B), C107 (clean depth-0 baseline, 0.0).
- Prompt-effect replications and attributions: C11, C15, C17, C18, C61, C96, C108.
- General harness: C142 coverage gate STOP; C144 map-extract v1 STOP; C145 map-extract v2 INVALID; C150 structured sub-call replies STOP.
- Formats and task-specific line: C114 NOT ROBUST; C119 STOP; C121, C122, C124 STOP; C123 gate not passed; C128 HA at 131K STOP.

Pending: MI main part, primary test MI − B1' on S1 (ceiling score), conditions c1–c5 ([mi.md](mi.md)): [MI RESULT PENDING].

### 5b. Exploratory (post hoc or uncorrected; no confirmatory claim)
- C26, C27: the paper-style depth gain is the prompt effect plus the prompt-matched depth effect (identity).
- C28–C31, C100, C101: further contrasts, uncorrected.
- C69–C84: post hoc 95% intervals (may be too narrow; 2 windows).
- C85–C91: read budget × depth at 128K (determinism sample failed, so exploratory only).
- C116, C117, C127: voting, count correction, HA across 20 label sets.
- C148: why the coverage gate failed; C151: why SO roots delegated less (the decision moved at turn 1).

### 5c. Descriptive
- C32–C36, C56–C60: sub-model label accuracy, where the oracle effect sits, blocked attempts, verbatim coverage.
- C135–C141: stage diagnosis of 458 runs and its two validations; OOLONG-Pairs INCOMPLETE; CodeQA baseline.
- C146: stored Qwen3-8B runs beside the 4B; C149: B1' run details; C131: cost and time; C154: coverage v2.1.

## 6. Planned figures and tables (not drawn)

| # | Name | Data source | Claims |
|---|---|---|---|
| T1 | Setting and benchmarks (model, lengths, tasks, seeds, caps, MDE per design) | [results/v5-option-h.md](../results/v5-option-h.md), [results/codeqa-d1.md](../results/codeqa-d1.md), [results/structured-output.md](../results/structured-output.md), [mi.md](mi.md) | C52, C53, C141, C150 |
| T2 | Decomposition at 16K: P, P', L, L0, d1; L − P, d1 − L, d1 − L0, identity | `experiments/rlm-repro/outputs/findings_values.txt`, [results/clean-depth0-baseline.md](../results/clean-depth0-baseline.md) | C1–C4, C10–C12, C26, C27, C106–C108 |
| F1 | Dose-response of single-question sub-call label accuracy (q = sub-model, 0.73, 0.90, 1) | [results/oracle.md](../results/oracle.md), [results/noisy-oracle.md](../results/noisy-oracle.md), [results/mechanism-analysis.md](../results/mechanism-analysis.md) | C4–C7, C13, C14, C28, C32 |
| F2 | Stage diagnosis: primary stage of wrong runs (H, A, P, D, unknown), 4B beside stored 8B | [results/stage-diagnosis-d1.md](../results/stage-diagnosis-d1.md), [results/stage-diagnosis-8b.md](../results/stage-diagnosis-8b.md) | C135–C137, C146 |
| F3 | Sensitivity of the root to added prompt text: turn-1 divergence and delegation shifts | [results/so-delegation.md](../results/so-delegation.md), [results/cf-failure-analysis.md](../results/cf-failure-analysis.md) | C148, C151 |
| T3 | Intervention ladder: registered decision, effect, p, MDE, general vs task-specific | [results/method-summary-table.md](../results/method-summary-table.md), [experiment-ledger.md](experiment-ledger.md) | C113, C114, C119, C121–C125, C128, C142–C145, C150, MI pending |
| T4 | Scope checks across settings (windows, 128K, Qwen3-8B), not pooled | [results/window-replication.md](../results/window-replication.md), [results/stepA131k.md](../results/stepA131k.md), [results/second-model-cprime.md](../results/second-model-cprime.md) | C15, C16, C61, C63, C96, C97 |
| F4 | MI: score against the token-budget curve (p50 … none) | output of `tools/mi_analysis.py` main mode, not yet run | [MI RESULT PENDING] |

## 7. Related work (names and roles only; no new papers)
- **RLM** (Zhang, Kraska, Khattab, arXiv:2512.24601): the method and library reproduced ([paper_review/RLM.md](../paper_review/RLM.md)).
- **SRLM** (Alizadeh et al., arXiv:2603.15653): the replication that motivated Gap 1; PARTIAL in the citation search ([paper_review/SRLM.md](../paper_review/SRLM.md)).
- **ABS-RLM** (Tripathi, AIAI 2026): RLM runtime with budgets and a sandbox; RELATED, borderline PARTIAL ([paper_review/ABS-RLM.md](../paper_review/ABS-RLM.md)).
- **Optimal Context Stopping** (Zhou et al., COLM 2026 workshop): context saturation in single calls; RELATED ([paper_review/Optimal_Context_Stopping.md](../paper_review/Optimal_Context_Stopping.md)).
- **Recursive Agent Harnesses** (Lumer et al., arXiv:2606.13643): RELATED, not ingested ([reading-list.md](reading-list.md)); reported score only, no cost data ([method-prior-work.md](method-prior-work.md)) [Unv].
- **SLIDERS** (arXiv:2604.22294v3): long-context system compared with a base model; prior evidence for splitting responsibility ([method-prior-work.md](method-prior-work.md)) [Unv].
- **OOLONG** (Bertsch et al., arXiv:2511.02817): main benchmark; scoring section read once ([method-prior-work.md](method-prior-work.md), pass 2); full paper "to read" (C49).
- **LongBench-v2** (CodeQA, "Code repo QA" split): second benchmark ([benchmark-feasibility.md](benchmark-feasibility.md) §2).
- **RULER** (`niah_single_1`, S-NIAH): held-out benchmark ([benchmark-feasibility.md](benchmark-feasibility.md) §3).
- **Agent and reasoning background:** ReAct, CodeAct, SWE-agent, MemGPT, Self-Consistency, Tree of Thoughts, Reflexion, Language Agent Tree Search (`paper_review/`).
- **Plan-or-engine + executor systems and label verification:** UQE, LOTUS, Palimpzest, EnumGRPO; prediction-powered and active inference, BARGAIN, JOVE ([method-prior-work.md](method-prior-work.md)) [Unv].
- **Implementations:** `alexzhang13/rlm`, `rlm-minimal`, the Prime Intellect blog and RLMEnv, the Cornjebus replication study, *The Complexity Trap* ([reading-list.md](reading-list.md)).

## 8. Threats to validity
- **One model.** Every main result uses Qwen3-4B-Instruct-2507; the only second model is Qwen3-8B of the same family, at 16K, as a scope check (C94–C105). The sub-model is the root model.
- **Few tasks.** S1 is 40 tasks over 2 context windows (tasks within a window are not independent); CodeQA 19 tasks; S-NIAH 50 tasks with one seed; the comparison sets of the task-specific line are 24–25 tasks.
- **Large MDE.** About 13.0 points at 40 × 4 (C53), 18.3 at 24 × 4 (C121), 18.0 at 131K (C128), about 16.1 for MI ([mi.md](mi.md)); "not detected" never means "no effect".
- **Recorded deviations.** Wrong interpreter on the clean-baseline analysis (C111); fallback session after a failed determinism gate (C112); amended parameter rule of map-extract v2 (C145); one SO deviation (C150); one revision of coverage v2 (C154); MI's coverage threshold chosen after R2 of v2.0 ([mi.md](mi.md), limit (a)); determinism failures at 128K (C85, C92); 14 re-runs after an error or a deviation (C153).
- **Guard hang.** In one SO CodeQA run the deadline guard's hard stop came 663.6 s late after the server received no request for about 2 h; the run was `timeout` and the kernel's budget left 4 runs to a continuation kernel (C152).
- **Root sensitivity to added prompt text.** A 335-character insertion changed turn-1 responses in 155 of 160 S1 pairs and moved delegation in both directions (C151); MI therefore has a neutral-text arm (NEU) of the same length within 5%, descriptive only ([mi.md](mi.md)).
- **Multiplicity.** Holm within families only (C68, C134).
- **Compute matching.** Only the MI registration fixes a token-budget ceiling and a budget-ratio condition (c5); earlier interventions were compared at the same caps (turns, time, `max_tokens`), not at a matched token budget [Syn].
- **Comparators from other sessions.** Several controls are stored runs from other kernels (C133, [mi.md](mi.md), limit (c)).

## 9. Open questions
- [OQ] AITI 2027: call for papers, deadlines, page limit, template and review format have not been checked.
- [OQ] Whether a findings paper should include the task-specific line (Section 5) or report it only as context.
- [OQ] The MI outcome: [MI RESULT PENDING].
