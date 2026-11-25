# Phase 2: candidate methods that might improve RLMs

**Status (2026-11-26):** partly superseded; see [results/method-phase-summary.md](../results/method-phase-summary.md) and [docs/method-prior-work.md](method-prior-work.md).

**Status.** Everything in this file is a **hypothesis [Hyp]**: no candidate has been run, and none is a finding. Phase 2 is **conditional on Phase 1** ([phase1-evidence-plan.md](phase1-evidence-plan.md)): its prerequisites (bug-free depth 1, sub-call logging, seeds) and its results decide which candidates are worth testing. Labels: [Src] source with locator, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified.

**Shared test design [Syn], unless stated otherwise:** Qwen3-4B-Instruct-2507 on Kaggle T4 ×2 (the model where sub-calls are frequent, 9/20 depth-1 runs in v3 [Src] `LOG.md:440`), the same 20 OOLONG trec_coarse tasks at 16K, seeds 1–2, method off vs. on. Seeded runs are identical until the method first changes something, so each pair isolates the method's effect [Src] `LOG.md:313, 447`. Primary outcome: the failure count the method targets; secondary: fully correct count out of 20, turns, time. Decision thresholds as in Phase 1 §4 (≥ 4 tasks for a score claim). Costs use observed per-run times (depth 0 ≈ 45 s, depth 1 ≈ 110 s) and are estimates.

## Conditioning on Phase 1 [Hyp]

| Phase 1 outcome | Consequence for Phase 2 |
|---|---|
| Δ changes with the read budget at a binding length | Candidate 1 (observation handling) becomes the priority |
| Depth-0 prompt (option H) moves scores | Prompt templates (candidate 3) and observation text become first-order variables; fix them before comparing other methods |
| No read-budget or prompt effect detected | Drop candidate 1; keep candidates 2–4, which target failures observed regardless of the budget |
| Step A shows sub-calls rare or failing | Candidates 2 and 3 first, since a recursion method cannot help a root that does not call |

## Candidate 1: observation handling per the paper's "constant-size metadata"

- **Motivation.** Zhang v2/v3 §2: "Only (constant-size) metadata about stdout, like a short prefix and length, is appended to M's history". Neither public implementation does this: `rlm` returns up to 20,000 characters per block, `rlm-minimal` up to 100,000. [Src] `LOG.md:390-391, 462` Prime Intellect's environment shows 8,192 characters by default. [Src] `additional-information.md:18` In software-engineering agents, observation masking roughly halved cost without a significant change in solve rate, and the best window depended on the scaffold. [Src] `additional-information.md:66-76`
- **How to test.** A runtime patch in the runner (the same mechanism as v4's `truncation_limit()`, which rebinds `rlm.core.rlm.format_iteration` [Src] `LOG.md:251, 261`): replace each block's stdout by a fixed-size prefix plus its length. Compare with the 20,000-character default at depth 0 and depth 1, at an input length where outputs exceed the prefix in at least 3 tasks (the "untested" rule, Phase 1 §4a).
- **Cost.** Similar to option F: about 80 runs, ~2.5 GPU-h at 16K; more at longer inputs [Unv].
- **Risks.** Small roots that read the input by printing it may lose information; confounded with the truncation length unless the prefix size matches a truncation arm; the "metadata" format is not specified in the paper, so any choice is an interpretation. [Syn]
- **Stop criterion.** Stop if Phase 1 detects no read-budget effect at a binding length, or if the patch changes no fully-correct outcome by ≥ 4 tasks in either seed.

## Candidate 2: guardrails for small models (Gap 3 = C7)

- **Motivation.** Failure modes counted in v1–v4 trajectories [Src] `LOG.md:429-443`: searches for nonexistent "Label:" / "Answer:" strings (up to 7 of 20 runs per configuration); sub-calls containing the input but no instruction (326 prompts in one v2 run); sub-calls referring to data they do not contain (14 prompts in v1, 1 in v3); verbose replies to classification prompts (593 of 1,034 in one v3 run); final answers that are unexecuted code blocks (up to 6 runs). SWE-agent's linter on edits raised resolved rate from 15.0 to 18.0 (Yang 2024, Table 3) [Src] `research-gap.md` §4 (C7).
- **How to test.** One runtime guard per experiment, in the runner only (no library edits) [Src] `LOG.md:445-447`:
  1. sub-call format guard: append "Reply with exactly one of: <labels>" to classification-like prompts and/or parse replies to a label;
  2. nonexistent-string guard: after a block, if the code searched for a literal that occurs 0 times in `context`, add a one-line note to stdout;
  3. missing-input guard: flag sub-call prompts that mention "the context/lines/text" but contain none of it;
  4. batch guard: split batches above 20 prompts (also a Phase 1 prerequisite).
- **Cost.** About 80 runs ≈ 2.5 GPU-h per guard at depth 1. [Src] `LOG.md:447` (estimate)
- **Risks.** Detectors are regex heuristics checked by hand on samples [Src] `LOG.md:443`; failure-mode counts vary with sampling by 0–3 runs on a fixed configuration, so differences of ≤ 3 runs are not meaningful [Src] `LOG.md:443`; guards tuned to OOLONG may not transfer; some earlier failures were caused by the batching bug, not the model [Src] `LOG.md:515`.
- **Stop criterion.** Drop a guard if, in seeded pairs, it does not reduce its target failure count by more than the 0–3-run sampling spread, or if it lowers the fully correct count by ≥ 4 tasks.

## Candidate 3: sub-call prompt templates and robust batching

- **Motivation.** Qwen3-8B sent bare questions without a classification instruction (v2, 14000021), so the sub-model answered the questions [Src] `LOG.md:180`; Qwen3-4B's instructed prompts still produced verbose replies (14000049) [Src] `LOG.md:246`; the batching bug lost about half of the items in three v3 runs, and v2 hit the 300 s client timeout [Src] `LOG.md:499-513`. `Connection: close` removed the failures in the real-vLLM replay [Src] `LOG.md:772`.
- **How to test.** (a) Robust batching as infrastructure: `Connection: close`, batch splitting, logged = attempted, checked against the keep-alive mock and with vLLM request logging (Phase 1 prerequisites). (b) A sub-call helper exposed to the root, e.g. `classify(items, labels)`, that wraps `llm_query_batched` with a fixed instruction and label parsing; compare with free-form sub-calls at depth 1.
- **Cost.** (a) 0 GPU-h locally plus Step A; (b) about 80 depth-1 runs ≈ 2.5 GPU-h [Syn] (from the per-run time).
- **Risks.** A task-specific helper moves the method toward a hand-built pipeline and away from a general RLM; it changes the prompt, which Phase 1 may show is itself a large variable. [Syn]
- **Stop criterion.** (a) is required regardless. Stop (b) if the share of usable sub-call replies (parsable label) does not rise, or the fully correct count does not change by ≥ 4 tasks.

## Candidate 4: per-chunk classification with deterministic aggregation (hybrid)

- **Motivation.** An unreviewed replication repository (author not named) reports score 63.38 and exact match 62.0% (31/50) on OOLONG trec_coarse at 131K with GPT-5 classifying 20 records per call and Python `Counter` answering, using 320 calls shared across the 50 questions [Src] `additional-information.md:42-52`; its earlier claim was retracted after a label leak [Src] `additional-information.md:53`. Zhang's RLM OOLONG scores are 56.0–58.0 in v3 (GPT-5, depths 1–3) [Src] `paper_review/RLM.md` (R1). In this project no NUMERIC task was fully correct at either depth or model [Src] `LOG.md:247`, and the decomposition assumption (chunk-local judgements combined exactly) underlies every dense task tested [Syn] `research-gap.md` §3b.
- **How to test.** Sub-calls classify each record (or a batch of records) into the task's labels; deterministic code computes the answer; score with the same `_synth_score`. Compare with RLM depth 1 at **matched calls per question** and the same grader, as `additional-information.md:94` requires for a fair comparison.
- **Cost.** About 20 tasks × 388 records / batch size calls per task; GPU-h unknown until a dry run [Unv].
- **Risks.** Applies only to aggregation tasks; it replaces the root's decomposition by a fixed program, so it tests a baseline rather than an RLM improvement; label leakage must be excluded (the retraction above); classification noise ruins exact-count questions [Src] `additional-information.md:58`.
- **Stop criterion.** Stop if, at matched calls, it does not exceed RLM depth 1 by ≥ 4 tasks, or if classification accuracy on a hand-checked sample is too low for exact counts to be possible.

## Not proposed for Phase 2 (for now)
- C4 (Gap 2, recursion vs. selection at matched tokens) and C8 (step-level search): k samples or many sequential calls per task compete with the quota; revisit after Phase 1. [Syn] `research-gap.md` §5
