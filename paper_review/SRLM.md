## Overview

- **[Src]** "Recursive Language Models Meet Uncertainty" is by Keivan Alizadeh, Parshin Shojaee (equal contribution), Minsik Cho and Mehrdad Farajtabar, all at Apple. It is arXiv:2603.15653v1 from 7 March 2026: a preprint with no venue and no code location (p. 1).
- **[Src]** It proposes **SRLM** (Self-Reflective Program Search for Long Context):
  1. sample K = 8 RLM-style programs over the context in a REPL, with or without sub-calls;
  2. keep those whose output equals the plurality answer;
  3. pick one by verbalized confidence and trace length (abstract; §2, pp. 4–5).
- **[Src]** Its central claim is that recursion "is not the primary driver of performance in RLMs" (abstract, p. 1).

## Problems with prior approaches (as the authors frame them)

1. **[Src]** **Bigger windows don't fix long-context use.** Models "lose track of salient details" (§1, pp. 1–2).
2. **[Src]** **Model-side methods mainly lower the cost of long input:** sparse attention, state-space models, KV-cache compression (§1, p. 2).
3. **[Src]** **An RLM's answer is "highly sensitive to the specific program trajectory".** Yet RLMs "rely on fixed recursion schemes, lacking a principled mechanism for evaluating and selecting among alternative reasoning trajectories" (§1, p. 3).
4. **[Src]** **Programmatic scaffolds rely on "surface-level heuristics".** They do badly on semantically intensive tasks (§1, p. 3; §4, p. 11).
5. **[Src]** **Earlier evaluation used only LongBench-v2's CodeQA subset** (App. A, p. 22).

## Key ideas

a. **[Src]** **Separate context interaction from recursion.** The context is a REPL variable, as in Zhang et al., but programs needn't call the model (§2.1, p. 4).

b. **[Src]** **Search over K independently sampled programs** (§2.2, p. 4).

c. **[Src]** **Three uncertainty signals, taken from the model's own output,** with "no verifier, reward model, or external labeled data" (§2.2, p. 4):
   - **self-consistency:** the set S of programs whose output equals the plurality answer â;
   - **verbalized confidence:** VC(p) is the sum over steps of log(ν/100), where ν ∈ (0, 100] is the confidence the model states at each step;
   - **trace length:** Len(p), the total number of reasoning and output tokens (§2.2.1, pp. 4–5).

d. **[Src]** **Joint selection within S:** s(p) = VC(p)·Len(p) ≤ 0, and the chosen program is p\* = argmax s(p) (§2.2.2, p. 5).

e. **[Src]** **Recursion and self-reflection compared as two ways to spend inference compute** (§3.6).

## Main results

**R1. Table 1** (Alizadeh 2026, p. 7). Accuracy (%); † marks the authors' re-runs, \* marks context overflow. The figure in parentheses is the gain over the matching RLM variant, as printed.

| | CodeQA | BrowseComp+ (1K) | OOLONG (131K) |
|---|---|---|---|
| **Qwen3-Coder-480B** | | | |
| Base model | 20.0\* | 0.0\* | 36.0 |
| CodeAct (+BM25) | 24.0\* | 12.7 | 38.0 |
| CodeAct (+sub-calls) | 26.0\* | 0.0 | 32.0 |
| Summary agent | 50.0 | 38.0 | 44.1 |
| RLM† | 59.8 | 37.1 | 45.7 |
| RLM, no sub-calls† | 53.8 | 36.3 | 39.1 |
| SRLM | **64.9** (+5.1) | **59.7** (+22.6) | **51.8** (+6.1) |
| SRLM, no sub-calls | 59.0 (+5.2) | 50.1 (+13.8) | 45.9 (+6.8) |
| **GPT-5** | | | |
| Base model | 24.0\* | 0.0\* | 44.0 |
| CodeAct (+BM25) | 22.0\* | 51.0 | 38.0 |
| CodeAct (+sub-calls) | 24.0\* | 0.0\* | 40.0 |
| Summary agent | 58.0 | 70.5 | 46.0 |
| RLM† | 59.5 | 86.0 | 53.0 |
| RLM, no sub-calls† | 65.2 | 89.7 | 50.5 |
| SRLM | 68.9 (+9.4) | 92.4 (+6.4) | **65.5** (+12.5) |
| SRLM, no sub-calls | **74.1** (+8.9) | **94.6** (+4.9) | 60.7 (+10.2) |

- **[Src]** "Up to 22%" is **22.6 points** (Qwen3-Coder on BrowseComp+, 59.7 vs. 37.1). Own arithmetic: 61% relative.
- **[Syn]** All printed gains reproduce against the matching variant.

**R2. Context-length bins** (Alizadeh 2026, Figure 2, p. 8; full OOLONG and full LongBench-v2). Average gain over the base model in points, read from the bar labels:

| Panel | Bin | RLM | RLM, no sub-calls | SRLM | SRLM, no sub-calls |
|---|---|---|---|---|---|
| OOLONG, GPT-5 | < 131K | −0.9 | −6.8 | +5.4 | −1.6 |
| | ≥ 131K | +11.9 | +9.5 | +28.5 | +19.5 |
| OOLONG, Qwen3-Coder | < 131K | +14.6 | −0.8 | +25.7 | +15.2 |
| | ≥ 131K | +31.6 | +26.3 | +42.5 | +44.7 |
| LongBench-v2, GPT-5 | < 131K | −6.9 | −8.1 | −1.3 | −1.0 |
| | ≥ 131K | +23.4 | +24.7 | +30.4 | +29.2 |
| LongBench-v2, Qwen3-Coder | < 131K | −6.0 | −12.0 | +3.8 | +3.1 |
| | ≥ 131K | +23.7 | +19.9 | +36.2 | +33.4 |

**[Src]** The label +23.4 overlaps the neighbouring bar; that is the best reading.

**R3. Wall-clock time** (Alizadeh 2026, Figure 3, p. 9; inputs ≥ 131K), RLM vs. SRLM without sub-calls, read from the plot:
- **GPT-5:** BrowseComp+ 86 vs. 94.6 at about 7 minutes each; LongBench-v2 about 62 vs. 68 at about 11 vs. 10 minutes; OOLONG about 44.5 vs. 51.5 at about 28 vs. 12 minutes.
- **Qwen3-Coder:** BrowseComp+ 37 vs. 50 at about 99 vs. 47 minutes; LongBench-v2 about 50.5 vs. 51 at about 49 vs. 24 minutes; OOLONG about 42.7 vs. 45.7 at about 73 vs. 15 minutes.

**[Src]**

**R4. Task domains** (Alizadeh 2026, Figure 4, p. 9).
- **[Src]** The authors' claim: recursion is more effective on Code QA and Structured Data QA, and less on Dialogue History and Document QA.
- **[Syn]** Own reading: each axis of the radar chart has its own scale and doesn't start at zero. On Dialogue History, the base model (about 71) is above every scaffold.

**R5. Ablation of the selection signals** (Alizadeh 2026, Figure 5, p. 10; inputs ≥ 131K, averaged over both models and over runs with and without sub-calls), read from the plot:

| Selection by | OOLONG | LongBench-v2 | BrowseComp+ |
|---|---|---|---|
| Verbalized confidence only | ~39.4 | ~58.8 | ~69.5 |
| Trace length only | ~44.6 | ~55.3 | ~73.4 |
| Self-consistency only | ~45.2 | ~60.5 | ~73.5 |
| Full SRLM | ~47.2 | ~61.9 | ~74.2 |

**[Src]** **[Syn]** Consistency check: the SRLM BrowseComp+ bar equals the mean of the four Table 1 SRLM scores, (59.7 + 50.1 + 92.4 + 94.6)/4 = 74.2.

## Limitations

**The selection procedure:**
- **[Syn]** **As defined, the second stage can't change the answer.** S contains exactly the programs with out(p) = â (§2.2.1, p. 4), so any p\* ∈ S returns â, and ŷ = out(p\*) = â (§2.2.2, p. 5). Confidence and length can only matter if answers are matched non-exactly in the implementation, or if the plurality is tied.
- **[Src]** **The paper doesn't say how ties are handled,** whether in the plurality or in s(p) (own search of the raw text).
- **[Src]** **The text says "lower values of s(p) indicate better candidates" but selects argmax s(p)** (p. 5). Since s ≤ 0 and values nearer zero mean more confident and shorter, argmax is the consistent reading (already on the source page).
- **[Syn]** On this reading, **SRLM is majority voting over 8 programs plus a tie-breaker.**

**What each signal adds:**
- **[Syn]** Full SRLM adds only about **+2.0, +1.4 and +0.7 points** over self-consistency alone (R5).
- **[Syn]** The y-axes start at about 30, 45 and 60, which magnifies the gaps visually.
- **[Syn]** There's **no K = 1 reference** in the ablation, so it doesn't show what sampling itself contributes. The nearest single-trajectory reference is Table 1's RLM† rows, which use a different prompt (no confidence suffix).

**Compute comparison:**
- **[Src]** Only **wall-clock time** is matched: a 600-second cap per step and 30 steps for every method (§3.3, p. 6). The 8 trajectories run in parallel (§3.6).
- **[Src]** **No token or dollar costs are reported.**
- **[Syn]** The abstract pairs "up to 22%" with "the same time budget". The 22.6 comes from SRLM **with** sub-calls, but Figure 3 times only SRLM **without** sub-calls.
- **[Syn]** SRLM without sub-calls is faster than RLM in 5 of 6 points despite running 8 trajectories. The simplest explanation is that it makes no sub-calls, which Zhang et al. ran blocking and sequentially (Zhang 2025, Observation 4). RLM without sub-calls, the matched single-trajectory control, isn't timed.

**Re-runs vs. copied baselines:**
- **[Src]** † marks the RLM and RLM-without-sub-calls rows.
- **[Syn]** Every unmarked baseline row equals Zhang v3's Table 1 exactly. That **includes** the Qwen3-Coder CodeAct rows (24.0\*/12.7/38.0 and 26.0\*/0.0/32.0), which are in Zhang v3 (Zhang 2025, Table 1, p. 6, checked this session).
- **[Syn]** **This corrects the wiki:** the source page currently says those rows "are not in v3".
- **[Src]** Zhang's table additionally marks Qwen3-Coder CodeAct + sub-calls on BrowseComp+ with \*.
- **[Src]** The re-runs' implementation, version and code aren't stated.
  - Zhang is cited only as "arXiv:2512.24601, 2025" (ref. [75], p. 20).
  - The SRLM prompt is "the original RLM prompt (As in [75])" plus a confidence suffix (§3.3, pp. 6–7).
  - The no-sub-calls variant "disables this self-query procedure" (§3.2). Whether it uses Zhang's separate depth-0 prompt (Zhang 2025, App. C (2), p. 19) isn't stated.

**Grader and bins:**
- **[Src]** A **GPT-5-mini judge** grades "across all datasets". It accepts answers "more precise or verbose than [correct_answer], as long as its additional details are correct" (§3.3, p. 7; App. B.2, pp. 23–24).
- **[Src]** OOLONG numeric answers get partial credit of 0.75^|y−ŷ| (App. A, p. 21).
- **[Syn]** Zhang documents no judge in v3; the scores imply the benchmark's own metrics.
- **[Syn]** So Table 1 mixes the two protocols: copied baselines under Zhang's, † and SRLM rows under the judge.
- **[Syn]** The 131K split doesn't match either model's window. GPT-5's window is 272K (Zhang 2025, Figure 1). The ≥ 131K bin therefore mixes inputs the base model can still read with inputs where it overflows and scores 0 (e.g. OOLONG with GPT-5 from 524K, Figure 2 line plot). Qwen3-Coder's window isn't stated in either paper.

**Sub-call count from the paper's own Figure 2** (own count over 16 pairs):
- **[Syn]** RLM vs. RLM without sub-calls: **sub-calls help in 7 of 8.** The one exception is LongBench-v2 GPT-5 at ≥ 131K (+23.4 vs. +24.7).
- **[Syn]** SRLM vs. SRLM without sub-calls: **sub-calls help in 6 of 8.** The exceptions are LongBench-v2 GPT-5 below 131K (−1.3 vs. −1.0) and OOLONG Qwen3-Coder at ≥ 131K (+42.5 vs. +44.7).
- **[Syn]** **Total: sub-calls help in 13 of 16, including 6 of 8 for GPT-5.** That contradicts the "recursion hurts under GPT-5" reading drawn from Table 1 (§3.4).
- **[Syn]** Below 131K, RLM without sub-calls is the *worst* variant in all four panels. So the in-window losses come from the REPL scaffold, not from recursion, while the abstract attributes them to "RLMs with recursion".
- **[Syn]** What the data supports is that **selection among 8 programs, and the REPL itself, matter more than recursion.** SRLM without sub-calls is at or above RLM in 7 of 8 bars. It doesn't support "recursion doesn't help".

**Sizes, runs, consistency:**
- **[Src]** Table 1 sets: 50 / 150 / 50 tasks. The large-scale sets are about 650 OOLONG tasks and about 500 LongBench-v2 tasks (§3.1, p. 6).
- **[Src]** Single runs, no seeds, no confidence intervals.
- **[Src]** §3.1 says full OOLONG spans "1K to 4M tokens (≈650 tasks, 50 per length)" (p. 6), while App. A says "1K to 8M" (p. 21).
- **[Syn]** 4M fits both the figure axis and the task count (13 lengths × 50 = 650).

**What's omitted:**
- **[Src]** OOLONG-Pairs, which is where Zhang finds the largest recursion gains (GPT-5: 43.9 → 58.0 → 65.5 → 76.0 from depth 0 to 3).
- **[Src]** Depths 2–3: only depth 1 and no sub-calls are tested.
- **[Src]** S-NIAH, LongCoT-mini and the training experiments.

## How it relates to the papers already ingested

All the papers you listed are in the vault.

**RLM (Zhang 2025).** Depth 0 and depth 1, Zhang v3 / Alizadeh†:

| | CodeQA | BrowseComp+ | OOLONG |
|---|---|---|---|
| GPT-5 depth 1 | 62.0 / 59.5 | 91.3 / 86.0 | 56.0 / 53.0 |
| GPT-5 depth 0 | 58.0 / 65.2 | 88.0 / 89.7 | 36.0 / 50.5 |
| Qwen3-Coder depth 1 | 56.0 / 59.8 | 44.7 / 37.1 | 48.0 / 45.7 |
| Qwen3-Coder depth 0 | 66.0 / 53.8 | 46.0 / 36.3 | 43.5 / 39.1 |

- **[Syn]** **Where they agree:** offloading to a REPL drives the gains on search-like tasks. Scaffolds can lose on short inputs.
- **[Syn]** **Where they disagree:** which backbone benefits from sub-calls on CodeQA and BrowseComp+. Both papers find sub-calls help both backbones on OOLONG.
- **[Syn]** **The disagreement sits mostly at depth 0.** Depth-1 scores differ by a mean of 3.6 points (GPT-5) and 4.6 (Qwen3-Coder), with no consistent direction. Depth-0 scores differ by 7.8 and 8.8, systematically by backbone.
- **[Src]** **Benchmarks, graders and library versions:** see above. Neither paper states a library version; Zhang gives a code URL, Alizadeh none.
- **[Hyp]** Possible explanations, untested:
  1. different depth-0 prompts or read budgets (truncation length, iteration cap; Zhang doesn't state these for Table 1);
  2. the grader;
  3. run-to-run variance;
  4. version drift between the Zhang version Alizadeh read and v3.

**Self-Consistency.**
- **[Syn]** Beyond voting over programs, SRLM adds only a tie-breaker as defined, worth about 1–2 points in the ablation.
- **[Syn]** Exact-match agreement suits short answers (CodeQA multiple choice, BrowseComp+ short answers, OOLONG labels and counts). It barely applies to list-valued outputs such as OOLONG-Pairs, scored by F1, where two near-identical lists don't "agree".
- **[Hyp]** That may be one reason OOLONG-Pairs is omitted. The paper gives none, and this is already recorded as untested on the wiki.

**ToT, Reflexion and LATS.**
- **[Syn]** SRLM selects **only at the end**, among finished, independently sampled programs. Its per-step confidences are elicited at each step but used only afterwards.
- **[Syn]** ToT and LATS value **partial** states and prune or backtrack. LATS's ablation puts most of its gain in that value: −0.26 EM without it (Zhou 2023, Table 8).
- **[Syn]** Reflexion retries sequentially using an outcome signal, which SRLM has none of.
- **[OQ]** Would step-level search over REPL states beat SRLM's selection at the end? Untested.

**ReAct, CodeAct, SWE-agent and MemGPT.**
- **[Syn]** SRLM leaves the actor and action space as in an RLM: code actions in a REPL with the input as a variable, a CodeAct-style loop with offloaded input. It changes only how many trajectories run and which one is kept.
- **[Syn]** By contrast:
  - SWE-agent improves a single trajectory through interface design (guardrails, summarized output);
  - MemGPT improves it through memory management;
  - ReAct's CoT-SC → ReAct trigger uses agreement to switch *method*, where SRLM uses it to pick an *answer*.
- **[OQ]** Would SWE-agent-style guardrails inside each sampled program raise per-program accuracy, and so reduce how much SRLM needs to sample? Untested.

## Synthesis, hypotheses, open questions

- **[Syn]** The solid result is that voting over 8 RLM programs beats one RLM run at matched wall-clock time.
- **[Syn]** The "self-reflective" signals add little, and as written can't change the answer.
- **[Syn]** The "recursion is not the primary driver" framing is contradicted by the paper's own large-scale figure (13 of 16 favor sub-calls). It rests mainly on Table 1's CodeQA and BrowseComp+ results for GPT-5.
- **[OQ]** What does SRLM cost in tokens, how often are plurality ties, and how would voting over list-valued outputs work?

**To ingest before judging what has changed or how the re-runs were implemented:** any later version of 2603.15653; the code behind the † re-runs, if released; Zhang's rlm repository; OOLONG (Bertsch et al.), for its scoring; Xiong et al. (verbalized confidence, ref. [68]); refs. [13] and [44] (trace length as an uncertainty signal).