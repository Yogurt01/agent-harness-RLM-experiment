Every line below carries one tag:
- **[Src]** source-supported, with a citation;
- **[Syn]** my synthesis across sources;
- **[Hyp]** hypothesis;
- **[OQ]** open question;
- **[Unv]** unverified background with no vault source, used only for feasibility.

Two things were new this turn; everything else comes from the ten reviews and the wiki. I checked Zhang's raw text for the depth-0 prompt and the read limits. Citations follow the earlier short forms (Zhang 2025, Alizadeh 2026, and so on).

I've assumed "30 GB/week" on Kaggle means 30 GPU-hours per week. **[Unv]**

## Step 1: Candidate gaps

### 1a. Why Zhang 2025 and Alizadeh 2026 conflict, compared side by side

| Dimension | Zhang 2025 | Alizadeh 2026 | Tag |
|---|---|---|---|
| What "no recursion" means | **Depth 0:** a separate system prompt, "RLM with REPL (no sub-calls)", with no `llm_query` function in the REPL (App. C (2), p. 19) | **"No sub-calls":** a variant "that disables this self-query procedure" (§3.2). Whether its prompt differs from the depth-1 prompt isn't stated | [Src] |
| How much the root model can read per turn | stdout is "truncated" (§2, p. 4); no truncation length or root-iteration cap is stated for Table 1. The only cap given is for RL training (20 iterations, App. A) | At most 30 steps, 600 s per step (§3.3) | [Src] |
| Grader | Benchmark metrics (accuracy; F1 for OOLONG-Pairs); no judge protocol in the captured version | A GPT-5-mini judge for every task; OOLONG numeric partial credit of 0.75^\|y−ŷ\| (App. A, B.2) | [Src] |
| Tasks | CodeQA, BrowseComp+, OOLONG, **OOLONG-Pairs** | The same minus OOLONG-Pairs, plus full OOLONG (1K–4M) and full LongBench-v2 | [Src] |
| Depths tested | 0–3 | 0–1 | [Src] |
| Runs | Single, no confidence intervals | Single, no confidence intervals | [Src] |
| Version | v3 (May 2026) | Cites Zhang without a version, before v3 | [Src] |

Where the two papers' scores differ, from the wiki's own arithmetic:
- **Depth 1 agrees fairly well:** mean absolute difference 3.6 points for GPT-5 and 4.6 for Qwen3-Coder. **[Src]** ([Recursive language model § Status](wiki/Recursive%20language%20model.md))
- **Depth 0 differs about twice as much, and systematically by backbone:** GPT-5 +7.2, +1.7, +14.5; Qwen3-Coder −12.2, −9.7, −4.4. **[Src]**

Likely explanations, ranked:
1. **The depth-0 setup differs: prompt, truncation length and iteration cap.** **[Hyp]** This ranks first because only depth 0 diverges, and depth 0 is the variant that can *only* read the input through truncated stdout. That makes it the variant most exposed to read limits that neither paper fully documents. **[Syn]**
2. **Grading differences.** **[Hyp]** A judge that accepts "more precise or verbose" answers (Alizadeh App. B.2) would shift both depths. It explains a backbone-specific sign flip less naturally. **[Syn]**
3. **Run-to-run variance.** **[Hyp]** Plausible for gaps of 1.7–4.4 points, weak for the 14.5-point gap. That is already recorded as an untested open question on the wiki. **[Src]**
4. **Version drift** between Zhang v1 and v3. **[Hyp]** This can't be checked from the vault.
5. **Task omission (OOLONG-Pairs)** explains the difference in the papers' *headline claims*, not their numbers. **[Syn]**

### 1b. Inconsistent definitions

| Term | How it varies across the vault | Tag |
|---|---|---|
| Recursion | In Zhang's terms, depth 1 calls a plain LLM, not another RLM. True self-similar recursion is depth ≥ 2 (§3.2). Alizadeh's "recursion" means "self-query" at depth 1 only | [Src] |
| | So "recursion helps" mostly means "a model call available over chunks helps" | [Syn] |
| Depth 0 | No language model inside the REPL at all. Any semantic judgement about unread text must pass through the root model's truncated view, which is why Zhang sees "keyword heuristics" at depth 0 (Observation 2, p. 7) | [Src] |
| | So depth 0 vs. depth 1 mixes "recursion" with "any model call over the input" | [Syn] |
| Long context | Zhang: past the window (6–11M tokens), but OOLONG at 131K is *inside* GPT-5's 272K window. Alizadeh splits at 131K although GPT-5's window is 272K | [Src] |
| | For a 32K model such as Qwen3-8B, OOLONG at 131K is beyond its window (Zhang App. C.1) | [Src] |
| Compute matching | ToT matches tokens on one task; LATS matches trajectories, not calls; SRLM matches wall-clock time; Zhang compares median dollar cost | [Src] |
| Success | LATS and Reflexion on HotpotQA: success within k attempts with an answer oracle. ToT: any of b final states. Zhang: a single scored answer. Alizadeh: judge equivalence | [Src] |

### 1c. Hidden assumptions behind RLM's central claim

The claim: RLMs beat base models and scaffolds, and recursion adds "strong benefits" on information-dense tasks.

1. **The root model can write correct decomposition code.** *Stated:* weak coders struggle (App. B). **[Src]**
2. **The task breaks into chunk-local semantic judgements that code can combine exactly.** *Inferred:* every dense task tested (OOLONG labelling, OOLONG-Pairs) has this structure. **[Syn]**
3. **Errors in sub-calls don't compound when results are combined.** *Inferred:* the only error analysis is about syntax errors (Fig. 4b). **[Syn]**
4. **The conclusions don't depend on the truncation length or iteration cap.** *Inferred:* footnote 2 states the K/c bound but no values. **[Src] / [Syn]**
5. **Single runs on 20–50 tasks are stable enough to rank depths.** *Inferred:* no repeated runs are reported. **[Src] / [Syn]**

### 1d. Overlooked null, mixed or unexpected results

- **Deeper recursion isn't reliably better.** Qwen3-Coder at depth 2–3 scores below depth 1 on OOLONG (26.0, 32.0 vs. 48.0), and depth 0 is its best variant on CodeQA (Zhang Table 1). **[Src]**
- **A coding agent beats every GPT-5 RLM on BrowseComp+:** OpenCode with offloading scores 94.0 (Table 1). **[Src]**
- **The base model wins on short inputs.** In Zhang's Figure 1, base GPT-5 is above the RLM at 8K tokens (read from the plot). In Alizadeh's Figure 2, RLM without sub-calls is the *worst* variant below 131K in all four panels. **[Src]**
- **RLMs can hurt reasoning.** On LongCoT-mini's MATH split, the RLM without hints scores 5.6 vs. 26.0 for the base model (Zhang Table 2). **[Src]**
- **SRLM's extra signals add little.** Full SRLM is only about +0.7 to +2.0 points over self-consistency alone (Alizadeh Fig. 5, read from the plot). **[Src]**
- **SRLM's second selection stage can't change the answer as written,** because every program in S returns the plurality answer. **[Syn]**
- **Alizadeh's own large-scale data mostly favors sub-calls:** 13 of 16 Figure 2 comparisons. **[Syn]** (my count, not yet filed in the wiki)
- **Small open models are near the floor on OOLONG-Pairs:** RLM(Qwen3-8B) scores 4.26 F1, 5.17 after training (Zhang Fig. 3a). **[Src]**

### 1e. Candidate gaps

| # | Candidate gap | Linked finding | Tag |
|---|---|---|---|
| C1 | **The depth-0 read budget and prompt as a hidden variable.** The measured recursion effect (depth 1 − depth 0) may depend on the truncation length, iteration cap and depth-0 prompt, none fully documented | 1a, rank 1; assumption 4 | [Hyp] |
| C2 | **Thin evidence for dense-task recursion.** The case rests on one 20-task set built by the authors (OOLONG-Pairs), single runs, depth ≥ 2 tested only by Zhang | Zhang Table 1; Alizadeh omits Pairs | [Syn] |
| C3 | **Separate "a model call over chunks" from "true recursion"** (depth 1 vs. ≥ 2) and from "LM-free REPL access" (depth 0) | 1b, recursion and depth 0 | [Syn] |
| C4 | **Recursion vs. selection at matched tokens.** SRLM uses about 8× the samples, matched only in time. Is SRLM effectively majority voting? | Alizadeh §3.6, Fig. 5; selection-stage issue | [Syn] |
| C5 | **Aggregation for list-valued outputs.** Exact-match voting doesn't fit OOLONG-Pairs-style outputs | Wang 2022 §2; [Self-consistency § Limitations](wiki/Self-consistency.md) | [Hyp] |
| C6 | **Losses inside the window, and when to route to an RLM** | Zhang Fig. 1 at 8K; Alizadeh Fig. 2 below 131K | [Src] / [Syn] |
| C7 | **Making small models reliable as RLMs** with ACI-style guardrails: a syntax check before execution, self-debugging, self-written checks | Zhang Fig. 4b, App. B; SWE-agent linter, 15.0 → 18.0 (Yang Table 3); CodeAct self-debugging | [Syn] |
| C8 | **Step-level search over REPL states** (ToT/LATS-style) instead of selecting finished programs | LATS Table 8 (value matters most); Zhang §5 (the first decomposition matters) | [OQ] |

## Step 2: Ratings under your constraints

Each candidate gets H/M/L on four criteria, with a short reason for each.

| # | Support | Importance | Clarity | Feasibility | Tag |
|---|---|---|---|---|---|
| C1 | **H:** depth-1 agreement plus systematic depth-0 divergence; undocumented read limits | **H:** it decides how to read the contested claim | **H:** one manipulable factor | **H:** depth 0 makes no sub-calls; runs on a local model | [Syn] |
| C2 | **H:** 20 tasks, single run, never replicated | **H:** the core dense-task claim | **M:** "dense" is defined by examples, not formally | **M:** small open models sit near the floor on Pairs (4.26) | [Syn] |
| C3 | **M:** definitional, from method text | **M** | **M:** it overlaps C1 | **M:** depth ≥ 2 multiplies cost | [Syn] |
| C4 | **H:** 8 vs. 1 samples, tokens unreported, selection-stage issue | **H:** recursion vs. sampling as uses of compute | **H** | **M–H:** k samples are free locally, but slow | [Syn] |
| C5 | **M:** the limit is stated by Wang; its effect on RLMs is untested | **M** | **H** | **M:** needs list-valued tasks where small models aren't at the floor | [Hyp] |
| C6 | **H:** two papers show losses inside the window | **M:** a practical boundary condition | **H** | **H:** short inputs are cheap | [Syn] |
| C7 | **M:** the syntax-error link is correlational | **H** for your aim of improving RLM | **H** | **H:** local models and guardrails cost nothing | [Syn] |
| C8 | **L–M:** the analogy rests on other tasks | **M** | **M:** needs a value function with no outcome signal | **L:** many calls per task, sequential | [Syn] |

**The top two are C1 and C4. C7 is the runner-up.** **[Syn]**

**Novelty for all three: requires a wider literature search.** **[Syn]**

What could disqualify each:
- **C1:**
  - Zhang's public code (github.com/alexzhang13/rlm) may document the truncation length and iteration cap, and Alizadeh may have used the same settings. Neither is in the vault. **[OQ]**
  - Depth 0 may turn out insensitive to the read budget. **[Hyp]**
  - Results on a small local model may not transfer to the GPT-5 dispute. **[Syn]**
- **C4:**
  - An ingested RLM follow-up may already compare at matched tokens. **[OQ]**
  - Small models may sit at the floor, so that every arm ties. **[Hyp]**

## Step 3: Trying to disprove the top two

**C1: the strongest objection is that it was "already addressed".** **[Syn]**
- The wiki already concludes that "a shared depth-0 implementation and grader" would settle the dispute (RLM page). And whether a truncation setting matters is an implementation detail, not a research question. **[Src] / [Syn]**
- **Reply:** the wiki *proposes* the control but never runs it. And the claim at issue is about *recursion*, which is measured against depth 0. If depth 0's score moves with an unreported setting, the recursion effect does too. That is a validity question about the claim, not just engineering. **[Syn]**
- **Second objection: it's overstated, because grading could explain the gap instead.** **[Syn]** Reply: fix the grader and vary only the read budget; that isolates the factor. **[Syn]**
- **Verdict: it survives, narrowed:** *"Holding the grader and model fixed, how much do RLM(depth 0) accuracy, and with it the measured recursion effect Δ = depth 1 − depth 0, change with the root's per-turn read budget (stdout truncation length × iteration cap) and the depth-0 prompt, on OOLONG trec_coarse past the model's window?"* **[OQ]**

**C4: the strongest objection is that it's "unlikely to advance understanding".** **[Syn]**
- Self-consistency already shows that voting over samples raises accuracy at k× the cost (Wang 2022). And Alizadeh's Figure 3 already shows SRLM without sub-calls at least matching RLM in similar wall-clock time. A matched-token run would only confirm that more samples help. **[Src] / [Syn]**
- **Reply:** the open quantity isn't *whether* voting helps but whether recursion or voting gives more accuracy *per token*. The answer is unknown for list-valued tasks, where voting doesn't apply cleanly (C5). **[Syn]**
- **Verdict: it survives only weakly.** It's narrower and depends on C5's aggregation problem. It also costs k times more, which on a small GPU budget competes directly with C1. **[Syn]**

**Survivor: C1.** It is cheaper, it's a prerequisite for reading any recursion result, including C4's, and it doubles as your reproduction step. **[Syn]**

## Step 4: Research question for C1

**RQ:** On OOLONG trec_coarse with inputs past the model's context window, and with the model and grader held fixed, does RLM(depth 0) accuracy vary with the root's read budget and prompt enough to change the size or sign of the recursion effect Δ = depth 1 − depth 0? **[OQ]**

**Why it matters:**
- The contested claim, that recursion helps on dense tasks (Zhang) or isn't the main driver (Alizadeh), is a depth-0 comparison. The papers disagree mostly *at depth 0*, and neither fully documents the settings that bound what a depth-0 root can read. **[Src] / [Syn]**
- A positive result would make recursion claims conditional on reporting those settings. A null result would rule out the leading explanation and push the explanation toward grading or variance. **[Syn]**

**Design:**
- **Model:** one open model run locally, at both depth 0 and depth 1, with sub-calls to the same model as in Zhang's RLM(Qwen3-8B) setup (App. C (1d)). Qwen3-8B is the vault-documented choice. It has a 32K window (App. C.1), and its depth-1 OOLONG score of 24.00 (Fig. 3a) gives a reproduction anchor. **[Src]**
- **Hardware:** a 4-bit 8B model should fit a T4 or A100, and the RTX 3050 suits only ≤ 4B models for debugging. **[Unv]**
- **Factors:**
  - truncation length per turn at 3 levels;
  - iteration cap at 2 levels, including Alizadeh's 30;
  - prompt at 2 levels: Zhang's depth-0 prompt (2), and the depth-1 prompt with `llm_query` removed;
  - depth 0 vs. 1;
  - 3 seeds per cell.

  **[Hyp]** These are design choices.
- **Data:** OOLONG trec_coarse at 131K tokens, 50 tasks, past the 32K window. Optionally add one length inside the window, such as 16K, for C6. **[Src]** (dataset and split per Alizadeh App. A)
- **Grader:** the deterministic benchmark scoring that Alizadeh describes: exact match for categorical answers, 0.75^|y−ŷ| for numeric. No LLM judge, to remove grader variance. **[Src]** (Alizadeh App. A)

**Required evidence:**
- per-task scores for each cell and seed;
- per-trajectory logs: root turns used, characters printed, whether the cap was hit, sub-call counts, syntax errors, tokens. **[Syn]**

**Analysis:**
- Paired per-task bootstrap confidence intervals for Δ in each read-budget cell. **[Syn]**
- The depth × read-budget interaction. **[Syn]**
- The seed-to-seed spread compared with the between-paper gaps of 1.7–14.5 points. **[Syn]**
- Whether depth-0 failures coincide with hitting the iteration cap. **[Syn]**

**What each outcome would show:**
- **Depth 0 is sensitive and Δ shrinks or flips within the plausible range:** read-budget differences become a credible explanation of the Zhang–Alizadeh conflict, and recursion results must report these settings. **[Hyp]**
- **Depth 0 is insensitive:** the leading explanation is weakened, pointing to grading, version or variance. **[Hyp]**
- **Δ is large and stable at every setting:** this supports Zhang's dense-task recursion claim for this model class. **[Hyp]**
- **The seed spread is comparable to the between-paper gaps:** single-run recursion conclusions in both papers are unreliable. **[Hyp]**

**Smallest first experiment:**
- RLM(Qwen3-8B), depth 0 only, OOLONG trec_coarse at 131K, 50 tasks;
- two truncation settings, iteration cap 30, Zhang's prompt (2), 2 seeds;
- plus one depth-1 run to check reproduction against Zhang's 24.00.

No API spend. **[Hyp]** The run count is my design. Whether it fits inside one week of Kaggle time is **[Unv]**, because sub-calls run sequentially (Zhang App. B).

**Literature-search queries:**
1. `"recursive language models" Zhang Kraska Khattab 2512.24601 replication OR ablation recursion depth`
2. `RLM REPL "no sub-calls" OR "depth 0" truncation "iteration budget" long-context sensitivity`
3. `OOLONG trec_coarse long-context scaffold evaluation variance "multiple runs" grader judge sensitivity`

**Papers to ingest before novelty can be judged:**
- **[OQ]** Papers that cite arXiv:2512.24601, i.e. RLM follow-ups and replications.
- **[OQ]** The Zhang RLM code repository and Prime Intellect's rlm-harness documentation, for default truncation and iteration settings. As a *source*, not a paper.
- **[OQ]** OOLONG (Bertsch et al. 2025), for the scoring protocol and splits at first hand.
- **[OQ]** Any later version of Alizadeh 2026.
- **[OQ]** Hong et al. 2025 (context rot); Context Folding (Sun et al. 2025); THREAD; ReDel; DisCIPL. These are cited in Zhang's related work.
- **[OQ]** Huang et al. 2024 (self-correction), which matters for C7.