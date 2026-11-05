# Optimal Context Stopping for Large Language Models (Zhou et al. 2026)

Full-text reading of one of the two Gap 1 citation-search entries left unresolved on 2026-10-26 ([docs/reading-list.md](../docs/reading-list.md)), read on 2026-11-05 by the project lead (literature vault). Pages 3–10 and 15–17 of the PDF were re-checked as images. Labels: **[Src]** a claim from the paper with a locator, **[Syn]** an inference, **[Hyp]** a testable guess, **[Unv]** not verified (as in [README.md](README.md)).

## Overview
- **[Src]** "Optimal Context Stopping for Large Language Models" is by Yufa Zhou, Weili Cao (equal contribution), Haoze Liu and Anru R. Zhang (Duke University; Carnegie Mellon University). Page 1 reads "Published as a workshop paper at COLM 2026 ER Workshop" (p. 1); OpenReview UtS1BwTilq ([docs/reading-list.md](../docs/reading-list.md)).
- **What is measured [Src]:** accuracy or token-F1 as retrieval depth k or input length grows, averaged over items.
- **Models [Src]:** open models from 0.5B to 72B in 5 families. GPT-5 is used only to label chunks and on one easy subset (pp. 5–6, 9).
- **Tasks and lengths [Src]:**
  - Retrieval sweeps on LongBench-v2, LongBench multi-hop QA and LooGLE-v2, with 512-token chunks.
  - Controlled insertion on HELMET KILT RAG, NoLiMa and RepoQA, up to about 128K tokens.
  - RULER at 4K–128K.
  - The knee-law fit (§8) uses about 2K to 165K tokens (App. C, pp. 16–17).
- **Where evidence is placed [Src]:**
  - In the retrieval sweeps, the top-k chunks are put back in document order.
  - In the controlled runs, the gold evidence goes at rank 1–32 and is followed only by chunks with no evidence.
  - In the distractor test, each model's solved top-4 chunks stay fixed at the start, middle or end, and results are averaged over the three (pp. 3, 16–17).

## Problems with prior approaches (as the authors frame them)
Not covered in this reading; the problem the paper sets is under "Key ideas".

## Key ideas
- **What problem it sets [Src]:** given ranked chunks C₁…C_K, pick a stopping time N* that maximizes expected task utility. The policy can only see the query, the prefix read so far, retrieval scores and model statistics on that prefix (App. A, Defs. A.1–A.4, p. 15).
  - Expected utility is μ(G, R), where G is a hidden "information gain" state and R a hidden "context rot" state (Def. 7.1, p. 7).
  - Each extra chunk changes utility by u_{k+1} − u_k = A − D, where A (gain) and D (rot) are both ≥ 0 (Prop. 7.5, p. 8).
  - If m = A − D changes sign once, from positive to negative, the best stopping point lies strictly inside the range (Cor. 7.6, p. 8).

## Main results
- **Where accuracy peaks [Src]:** 29 of 31 curves peak before the longest length tested (p. 3).
  - Controlled runs peak at about 0.5–1K tokens on NoLiMa, 4–16K on HELMET and 8–32K on RepoQA (p. 3, Fig. 2).
  - On multi-hop QA, 10 of 11 models peak at k* between 4 and 16 chunks (Fig. 1).
- **How the peak varies [Src]:**
  - The same model peaks in different places on different benchmarks: Qwen2.5-3B at about 4K tokens on LongBench-v2 but about 24K on LooGLE-v2 (p. 3).
  - The point where rot sets in (the "knee" T₀) rises with model size (label in Fig. 9: ρ = 0.70, p = 0.005, n = 14; p. 9).
  - Qwen2.5-7B's knee moves from 61K to 97K tokens in its 1M-context version (label in Fig. 9).
  - **[Syn]** In these figures the benchmark moves the peak more than the model does.
- **How far accuracy falls after the peak [Src]:**
  - Mistral-Nemo drops from 47.1 to 27.4 F1 between k = 8 and k = 32 (p. 3).
  - Qwen2.5-3B drops from 100% to 52% on items it had solved, at about 63K tokens (p. 6, Fig. 6).
  - With the evidence at rank 1, NoLiMa accuracy is near zero by about 16K tokens for every model (p. 6).
  - The drop on HELMET is not statistically significant (p. 3).

## Limitations
- **The peak prediction uses known gold positions [Src]:**
  - "Coverage" is the fraction of items whose gold evidence fits inside the length budget.
  - The "rot-only" curve uses only items whose evidence sits at rank 1 (App. C, p. 16).
  - So the 12-of-15 result (Fig. 10) checks the gain–rot decomposition. It is not a stopping rule a deployed system could use, and the paper builds none. App. A only says such a rule would have to estimate the sign of m (p. 15).
- **[Syn] The prediction is weaker than it looks:**
  - Coverage is the same for every model (Fig. 4), so the prediction differs between models only through the rot-only curve.
  - The pooled ρ = 0.79 spans benchmarks whose peaks differ about 30× in length. Accuracy within a single benchmark is not reported.
  - The rot-only items seem to be the rank-1 subset of the items averaged in Fig. 2, so the two curves are not fully independent. **[Unv]** The paper does not say whether the same model runs are shared.
- **[Src] Other limits:**
  - The gain labels are produced with the gold answer in hand (p. 5).
  - Samples are small: n = 72 (HELMET), 58 (NoLiMa) and 100 (RepoQA) (p. 3).
  - Decoding mixes greedy runs with averages over 5 samples at temperature 0.7 (p. 16).
- **[Syn] Missing from the paper:** seeds, a code link, a table of peaks per model, and the model sizes behind Fig. 9 written out in the text. There are no agent experiments, although agents are the paper's motivation (p. 1).

## How it relates to RLM (Zhang 2025) and to the vault's Context window note
- **[Src]** Zhou cites the RLM paper (Zhang 2025) once, in §2 among agent-style ways of managing context (p. 2), and does not test it. The vault's ingest notes said it was cited in the introduction; that was wrong.
- **[Syn]** The two papers work at different levels. An RLM decides what each call sees by keeping the input in a REPL. Zhou measures how one call's accuracy depends on how long its input is. Every root turn and every sub-call is one such call.
- **Two corrections proposed for the vault's Context window note:**
  1. "Zhou vary the model at fixed task" is incomplete. They treat rot as depending on both model and task (p. 6) and show task effects (Fig. 1 right, Fig. 5). Only the knee law in §8 holds the task fixed.
  2. The GPT-5 comparison mixes up two differences at once. Zhou's GPT-5 run reads relevance-ranked top-k chunks on an easy subset; Zhang's reads OOLONG's full input. "Fit together" overstates it; "are consistent with" is safer.

## Synthesis, hypotheses, open questions

### a. Models near 4B, Qwen3, and the longest context
- **[Src]** The models near 4B are Qwen3.5-4B, Gemma-3-4B, Qwen2.5-3B and Llama-3.2-3B.
- **[Src]** Qwen3 appears as Qwen3-8B (Figs. 2, 6, 11) and as a family in Figs. 1 and 9, but the text gives no sizes for it there. Qwen3-4B is not named anywhere.
- **[Src]** The longest context is about 165K tokens (knee-law runs, p. 17); RULER and the controlled runs go to 128K.
- **[Hyp]** Qwen3.5-4B is near 100% on RULER except QA, and holds steady on RepoQA with rank-1 evidence (p. 6). Those results should not be assumed for Qwen3-4B.

### b. Needle-like vs. aggregation tasks
- **[Src]** The tasks are QA and retrieval that need only a few pieces of evidence. The paper says RULER's task families "mostly reduce to retrieval and light aggregation" (p. 6).
- **[Src]** OOLONG is cited (pp. 1–2) but not run. Whether the findings differ for aggregation tasks: **not stated**.
- **[Syn]** The gain side assumes a retriever puts the evidence first and that useful evidence then levels off. In an OOLONG-style task almost every entry is evidence and there is no relevance order, so coverage would keep rising up to full length. The peak logic does not carry over.

### c. How much the root should read, and how much a sub-call should get
- **Shown [Src]:** for a single call with the evidence held fixed, adding distractors lowers accuracy steadily, and distractors similar to the query hurt more (p. 6). For small models, rot starts within tens of thousands of tokens.
- **Inferred [Hyp]:** a 3–4B sub-call of about 100K characters may already be past the peak if its content is retrieval-like. That is roughly 25K tokens, assuming about 4 characters per token [Unv].
- **[Syn]** OOLONG chunks are mostly evidence rather than distractors. Zhou's curves therefore bound how much rot costs, not the net effect on accuracy.
- **[Syn]** Nothing in the paper says how much the root should read per turn inside a loop.

### d. Reading less per step in an agent or tool loop [Hyp]

The paper does not test this.
- **It could help:** each call would carry less rot. Tool output that nearly matches the query resembles the query-similar distractors that hurt most (p. 6).
- **It could hurt:**
  - Cut-off evidence lowers gain. At a fixed length, more gold evidence helps (Fig. 7, p. 8).
  - History builds up over turns, so a per-step limit does not bound total context.
  - A loop can re-read; Zhou's model only covers stopping once on a prefix.
- **Other evidence in the vault:** SWE-agent collapsing old observations beat keeping the full history (18.0% vs. 15.0%, Yang 2024 Table 3, via its source page).

### e. Reusable methods [Src]
- **Controlled insertion:** doubling length budgets, plus a rot-only arm with the evidence at rank 1 (p. 16).
- **Distractor test on solved items:** evidence fixed at three positions, with random vs. query-similar distractors at matched token counts (p. 17).
- **Peak definition:** the peak is the grid point with the highest score, and a prediction counts if it is within one budget step (pp. 3, 17).
- **Knee fit:** F₁(T) = F₀ / (1 + (T/T₀)^g), with F₀ fixed at the score with no distractors (pp. 9, 17).
- **[Syn]** A reuse of the peak definition should add confidence intervals on where the peak is. The paper gives intervals only for whether the rise and fall are significant (p. 3).

### f. Is RELATED still right?
- **Verdict:** RELATED stands.
- **Reason:** Zhou only varies what goes into single calls, by retrieval depth or added distractors. There is no REPL, no sub-calls, no depth 0 vs. depth 1 comparison and no per-step read limit, so the paper cannot say whether read settings change Δ. It does support Gap 1's premise that a single call's quality depends on length, model and task.
- **Confidence:** high. The main text and App. A–C were read as page images; the prompts in App. D were not re-read.
- **What would change it:**
  - An experiment that varies how much is read per step in an iterative loop would make it PARTIAL.
  - A comparison of recursive vs. flat reading under such settings would make it PRE-EMPTS.
  - A later version could add either. **[Unv]** The PDF prints no arXiv ID, so a later version cannot be checked for.
