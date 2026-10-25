## Overview

"Self-Consistency Improves Chain of Thought Reasoning in Language Models" is by Xuezhi Wang, Jason Wei, Dale Schuurmans, Quoc Le, Ed H. Chi, Sharan Narang, Aakanksha Chowdhery and Denny Zhou, all at Google Research, Brain Team. It was first posted to arXiv in March 2022 (arXiv:2203.11171); the vault holds v4 from 7 March 2023, whose page header reads "Published as a conference paper at ICLR 2023" (Wang 2022, p. 1).

The paper proposes **self-consistency**, a decoding strategy for chain-of-thought (CoT) prompting. Instead of decoding one reasoning path greedily, it samples many paths and returns the **most frequent final answer**, "marginalizing out" the paths. It needs no training, verifier or extra annotation (abstract, p. 1; §2, pp. 2–3).

## Problems with prior approaches (as the authors frame them)

1. **Greedy decoding in CoT is brittle.** It suffers from "the repetitiveness and local-optimality that plague greedy decoding" (Wang 2022, §1, p. 1).
2. **A single sampled generation is noisy.** Self-consistency is meant to avoid "the stochasticity of a single sampled generation" (§1, p. 1).
3. **Verifiers and re-rankers need extra training or annotation.** Cobbe et al. train a verifier; Thoppilan et al. train a re-ranker on human labels (§1, p. 2; §4, p. 9).
4. **Model ensembles need several trained models.** Self-consistency is instead a "self-ensemble" over *one* model (§1, p. 2). Mixing in weaker models can hurt (Appendix A.1.3, p. 17).
5. **Earlier work used reasoning paths in task-specific ways,** such as semantic graphs, trained extractors or latent-variable models (§4, p. 9).
6. **CoT sometimes hurts performance** compared with standard prompting on some NLP tasks, citing Ye & Durrett (§3.3, p. 6).

## Key ideas

a. **Treat the reasoning path as a latent variable.** For each sample i, the model generates a path rᵢ that leads to an answer aᵢ. Self-consistency returns argmaxₐ Σᵢ 1(aᵢ = a), the most frequent answer (Wang 2022, §2, p. 3).

b. **The hypothesis behind it:** "correct reasoning processes, even if they are diverse, tend to have greater agreement in their final answer than incorrect processes" (§2, p. 2).

c. **A plain, unweighted vote is enough.** Weighting each answer by its length-normalized path probability gives almost the same accuracy. The model's normalized probabilities are "quite close to each other", so it "cannot distinguish well between correct solutions and wrong solutions" (§2, p. 3; Table 1; fn. 2).

d. **Diversity comes from ordinary sampling.** It works with temperature, top-k and nucleus sampling (§2, p. 3). Beam search, which produces similar paths, works worse (§3.4, Table 6).

e. **Training-free and task-agnostic.** It uses the same few-shot CoT prompts as Wei et al. (8 exemplars for arithmetic, 4–7 for commonsense tasks) and no fine-tuning (§3.1, p. 4).

f. **Agreement as an uncertainty signal.** The share of samples agreeing with the voted answer correlates with accuracy, so low agreement can signal that the model "doesn't know" (§3.5, p. 8; Figure 5).

g. **It needs a fixed answer set.** It could extend to open-ended generation "if a good metric of consistency can be defined" between outputs (§2, p. 4).

## Main results

The setup throughout: **40 samples per question, averaged over 10 runs.** The standard deviation is ≤ 0.5 for every task (§3.2, p. 5; fn. 7). The baseline is greedy CoT. Sampling settings are T = 0.5 with top-k 40 for UL2 and LaMDA, T = 0.7 with top-k 40 for PaLM, and T = 0.7 without top-k for "GPT-3" (§3.1, p. 4). **"GPT-3" means the Codex models** code-davinci-001 and code-davinci-002 (p. 4).

**R1. Arithmetic reasoning** (Wang 2022, Table 2, p. 5). Greedy CoT → self-consistency, in %:

| Model | AddSub | MultiArith | ASDiv | AQuA | SVAMP | GSM8K |
|---|---|---|---|---|---|---|
| Previous state of the art | **94.9** | 60.5 | 75.3 | 37.9 | 57.4 | 35 / 55 |
| UL2-20B | 18.2 → 24.8 | 10.7 → 15.0 | 16.9 → 21.5 | 23.6 → 26.9 | 12.6 → 19.4 | 4.1 → 7.3 |
| LaMDA-137B | 52.9 → 63.5 | 51.8 → 75.7 | 49.0 → 58.2 | 17.7 → 26.8 | 38.9 → 53.3 | 17.1 → 27.7 |
| PaLM-540B | 91.9 → 93.7 | 94.7 → 99.3 | 74.0 → 81.9 | 35.8 → 48.3 | 79.0 → 86.6 | 56.5 → 74.4 |
| code-davinci-001 | 57.2 → 67.8 | 59.5 → 82.7 | 52.7 → 61.9 | 18.9 → 25.6 | 39.8 → 54.5 | 14.6 → 23.4 |
| code-davinci-002 | 89.4 → 91.6 | 96.2 → **100.0** | 80.1 → **87.8** | 39.8 → **52.0** | 75.8 → **86.8** | 60.1 → **78.0** |

For GSM8K, the previous state of the art was 35 (GPT-3 175B fine-tuned on 7.5K examples) or 55 (the same plus a 175B verifier) (Table 2 caption).

**R2. Commonsense and symbolic reasoning** (Wang 2022, Table 3, p. 5):

| Model | CSQA | StrategyQA | ARC-e | ARC-c | Letter (4) | Coinflip (4) |
|---|---|---|---|---|---|---|
| Previous state of the art | **91.2** | 73.9 | 86.4 | 75.0 | N/A | N/A |
| UL2-20B | 51.4 → 55.7 | 53.3 → 54.9 | 61.6 → 69.8 | 42.9 → 49.5 | 0.0 → 0.0 | 50.4 → 50.5 |
| LaMDA-137B | 57.9 → 63.1 | 65.4 → 67.8 | 75.3 → 79.3 | 55.1 → 59.8 | 8.2 → 8.2 | 72.4 → 73.5 |
| PaLM-540B | 79.0 → 80.7 | 75.3 → **81.6** | 95.3 → **96.4** | 85.2 → **88.7** | 65.8 → 70.8 | 88.2 → 91.2 |
| code-davinci-001 | 46.6 → 54.9 | 56.7 → 61.7 | 63.1 → 72.1 | 43.1 → 53.7 | 7.8 → 10.0 | 71.4 → 75.9 |
| code-davinci-002 | 79.0 → 81.5 | 73.4 → 79.8 | 94.0 → 96.0 | 83.6 → 87.5 | 70.4 → **73.4** | 99.0 → **99.5** |

The symbolic tasks are out of distribution: the prompts show 2 letters or 2 flips, and the test uses 4 (§3.2, p. 6).

**R3. Choice of aggregation rule** (Wang 2022, Table 1, p. 3; PaLM-540B). On GSM8K:

| Aggregation | GSM8K |
|---|---|
| Greedy decode | 56.5 |
| Majority vote | 74.4 ± 0.1 |
| Weighted sum, normalized | 74.1 ± 0.0 |
| Weighted sum, unnormalized | 59.9 ± 0.0 |
| Weighted average, unnormalized | 56.3 ± 0.0 |
| Weighted average, normalized | 22.1 ± 0.0 |

Across the other five tasks in Table 1, the majority vote and the normalized weighted sum are within 0.3 points of each other.

**R4. Accuracy vs. number of samples** (Wang 2022, Figure 2, p. 6; LaMDA-137B, 1–40 paths). Accuracy rises quickly and then flattens. The authors draw two conclusions that pull in slightly different directions. In §3.2, sampling more paths (e.g. 40) gives "consistently better performance" (p. 6). In §5, "performance saturates quickly", and 5–10 paths capture most of the gain (p. 9). The plotted curves support both.

**R5. Tasks where CoT hurts** (Wang 2022, Table 5, p. 6; PaLM-540B):

| Prompting | ANLI R1 / R2 / R3 | e-SNLI | RTE | BoolQ | HotpotQA (EM / F1) |
|---|---|---|---|---|---|
| Standard (no rationale) | 69.1 / 55.8 / 55.8 | 85.8 | 84.8 | 71.3 | 27.1 / 36.8 |
| CoT | 68.8 / 58.9 / 60.6 | 81.0 | 79.1 | 74.2 | 28.9 / 39.8 |
| Self-consistency | **78.5 / 64.5 / 63.4** | **88.4** | **86.3** | **78.4** | **33.8 / 44.6** |

**R6. Comparisons with other ways of spending the same samples** (Wang 2022, §3.4, p. 7):

- **Sample-and-rank by log-probability** (Figure 3; code-davinci-001). Read from the plot at 40 paths, on GSM8K: self-consistency about 23.4, sample-and-rank about 17.4, greedy 14.6.
- **Beam search** (Table 6; UL2-20B). Beam search gets worse as the number of beams grows. Self-consistency over beam-search paths is also worse than over sampled paths:

| AQuA, number of paths | 1 | 5 | 10 | 20 | 40 |
|---|---|---|---|---|---|
| Beam search (top beam) | 23.6 | 19.3 | 16.1 | 15.0 | 10.2 |
| Self-consistency over beam paths | 23.6 | 19.8 | 21.2 | 24.6 | 24.2 |
| Self-consistency over samples | 19.7 | 24.9 | 25.3 | 26.7 | 26.9 |

- **Prompt ensembles** (greedy decodes, voted):
  - LaMDA-137B, GSM8K (Table 7, p. 7): 3 prompt sets 18.6, 40 prompt-order permutations 19.2, self-consistency 27.7.
  - PaLM-540B with 40 of each (Table 11, p. 18): prompt sets 58.9, permutations 59.6, self-consistency 74.4. Combining self-consistency with prompt sets gives 75.4; with permutations, 73.8.

**R7. Robustness** (Wang 2022, §3.5, p. 8; Figure 4; Table 8):
- **Sampling settings:** with PaLM-540B on GSM8K, the method works under a range of temperature, top-k and nucleus settings (Figure 4, left).
- **Model scale:** within the LaMDA family, gains grow with model size (Figure 4, right).
- **Imperfect prompts:** with deliberately wrong numbers in the exemplars, greedy accuracy falls from 17.1 to 14.9; self-consistency recovers to 23.4 (LaMDA-137B).
- **Equation-only prompts:** 5.0 → 6.5. Equations are short, so there is less room for diversity.
- **Zero-shot CoT:** 43.0 → 69.2 on PaLM-540B, the reported +26.2.

**R8. Agreement predicts accuracy** (Wang 2022, Figure 5, p. 8). GSM8K accuracy rises roughly monotonically with the percentage of samples agreeing with the voted answer.

## Limitations

**The authors' own:**
- It costs more compute: m samples cost about m times a single decode. They suggest 5–10 paths as a starting point (§5, p. 9).
- Reasoning paths can be "incorrect or nonsensical" even when the voted answer is right, e.g. wrong population figures in a StrategyQA example (§5; Table 4).
- It only applies to fixed answer sets (§2, p. 4).

**Visible in the paper's own data** (own arithmetic unless noted):

- **The best baseline had already beaten the previous state of the art on every task where self-consistency claims it.** That is what lets the paper claim new state-of-the-art results with no fine-tuning. For each task, greedy CoT with the best model is already above the previous best:

| Task | Previous best | Greedy CoT, best model |
|---|---|---|
| MultiArith | 60.5 | 96.2 |
| ASDiv | 75.3 | 80.1 |
| AQuA | 37.9 | 39.8 |
| SVAMP | 57.4 | 79.0 |
| GSM8K | 55 | 60.1 |
| StrategyQA | 73.9 | 75.3 |
| ARC-e | 86.4 | 95.3 |
| ARC-c | 75.0 | 85.2 |

  The tasks where the previous best *isn't* beaten, AddSub and CSQA, aren't beaten by self-consistency either. **Synthesis:** these state-of-the-art claims mostly reflect the strength of PaLM-540B and Codex. Self-consistency's own contribution is the greedy-to-vote gain over the same model, which is substantial.
- **The abstract's headline gains mix models.** "+17.9% GSM8K, +11.0% SVAMP, +12.2% AQuA, +6.4% StrategyQA, +3.9% ARC-c" (abstract, p. 1) are all code-davinci-002 gains. The GSM8K gain is the same for PaLM-540B. PaLM-540B's gains are +7.6, +12.5, +6.3 and +3.5 on the other four.
- **The main comparison isn't compute-matched.** It is 40 samples against one greedy decode (Tables 2, 3, 5). The compute-matched comparisons are confined to §3.4, each on one model: sample-and-rank on code-davinci-001, beam search on UL2-20B, and prompt ensembles on LaMDA and PaLM. Self-consistency wins all of them.
  - Table 10's model ensembles are *not* compute-matched: they vote over 2–3 greedy answers from different models (Appendix A.1.3, p. 17).
- **A single sample is worse than greedy decoding.** At one path, sampling is below greedy: AQuA 19.7 vs. 23.6 and MultiArith 9.5 vs. 10.7 (Table 6). The same is visible at one path in Figures 2–4. The method needs several samples before it pays off.
- **The scaling claim is weakly supported.** "The gains become more significant when the language model's scale increases" (§3.2, p. 5) mixes model families and runs into ceiling effects. PaLM-540B gains only +1.8 on AddSub and +4.6 on MultiArith, where it is already at 91.9 and 94.7. The only within-family scaling evidence is a few LaMDA sizes (Figure 4, right).
- **The text's ranges don't quite match the table.** The text says "+9%–23% for LaMDA-137B and GPT-3" (p. 5). code-davinci-001 gains +6.7 (AQuA) and +8.8 (GSM8K), and code-davinci-002 gains as little as +2.2 (AddSub). UL2's "+3%–6%" is actually 3.2–6.8.
- **Two tables disagree slightly.** UL2-20B self-consistency on MultiArith with 40 paths is 15.0 in Table 2 but 14.7 ± 0.3 in Table 6. On AQuA the two tables agree (26.9).
- **"Beats greedy CoT on every task" overstates it slightly.** Letter (4) is unchanged for UL2 and LaMDA (+0.0), and Coinflip gains +0.1 for UL2 (Table 3). The wiki source page's summary uses this wording.
- **Table 5 is missing a control.** It never runs self-consistency over *standard* prompting, i.e. sampling and voting direct answers without rationales. **Hypothesis:** part of the gain on NLI and BoolQ may come from voting itself rather than from diverse reasoning paths. The paper can't separate the two.
- **Figure 5 is under-specified.** It doesn't say which model was used, how points were binned, or what the correlation coefficient is.
- **The vote rule isn't better than probability weighting; it ties.** The normalized weighted sum matches it within 0.3 points on all six tasks in Table 1, and is higher on SVAMP (86.8 vs. 86.6).
- **Combining with prompt ensembles adds nothing reliable:** +1.0 with prompt sets and −0.6 with permutations, from single comparisons without standard deviations (Table 11).
- **Splits and models:** CommonsenseQA is evaluated on its dev split, and StrategyQA on the BIG-bench question-only set (fn. 3, p. 4). PaLM and LaMDA were internal; UL2 and the Codex API were used "to aid reproducibility" (p. 4).
- **Cost** is reported only as TPU configurations and wall-clock hours, not tokens (Appendix A.2, p. 18).

## How it relates to RLM (Zhang 2025)

All of the following is **Synthesis** unless a citation is given.

**There's no depth-0 comparison to make.** Self-consistency samples whole answers in parallel and never calls a model on part of its input. It has no recursion depth. The closest equivalents:
- **The baseline:** Wang's baseline is greedy CoT, the same prompt decoded once. Zhang's depth-0 is a REPL without sub-calls. The two baselines differ in kind. Wang's isolates the decoding rule with the prompt held fixed, at 40× less compute. Zhang's isolates the sub-call with the scaffold held fixed.
- **Sampling over RLM programs:** Alizadeh et al.'s SRLM applies self-consistency over RLM programs, sampling K = 8 programs with or without sub-calls (Alizadeh 2026, §2.2). This is what connects the two papers. In Alizadeh's ablation, selecting by self-consistency alone reaches about 45.2 on OOLONG, 60.5 on LongBench-v2 and 73.5 on BrowseComp+, against 47.2, 61.9 and 74.2 for full SRLM (read from the plot; Alizadeh 2026, Figure 5, p. 10).
- **The depth-0 disagreement:** the gap between Zhang's and Alizadeh's depth-0 scores (e.g. GPT-5 on OOLONG: 36.0 vs. 50.5) is between two single-trajectory runs. Wang et al.'s data says nothing about it directly. The relevant point is that a single trajectory is a noisy draw. A one-sample run is below greedy in Wang's data (Table 6), and voting over 40 samples has a standard deviation ≤ 0.5 (fn. 7). **Hypothesis:** some of the Zhang–Alizadeh depth-0 gap may be ordinary run-to-run variance from a single trajectory on 50–150 tasks. Neither paper reports repeated runs, so this is untested.

**Where they agree:**
- **Both are training-free ways to spend more inference compute.** Zhang et al. frame their work "through the lens of scaling inference-time compute" (Zhang 2025, §1, p. 2). Wang et al. frame theirs as a decoding strategy, but concede its cost (Wang 2022, §5, p. 9).
- **Both need capable models.** Self-consistency gains are small for UL2-20B and the small LaMDA models (Wang 2022, Table 2; Figure 4, right). RLMs struggle with weak coders and small models (Zhang 2025, Appendix B, p. 17).
- **Both propose distilling the procedure back into the model.** Wang et al. suggest using self-consistency "to generate better supervised data to fine-tune the model" (Wang 2022, §5, p. 9). Zhang et al. do something similar: they fine-tune Qwen3-8B on 1,000 filtered RLM trajectories. They filter by score and format, not by vote (Zhang 2025, Appendix A, p. 16).
- **A single trajectory is unreliable.** Wang et al.'s method exploits this. Zhang et al. report high-variance costs and sensitivity to the first decomposition (Zhang 2025, Observation 4; Figure 4a).

**Where they differ:**
- **What the extra compute is spent on.** Self-consistency spends it on *independent full passes* over the same input. Every sample reads the whole prompt. An RLM spends it on *decomposing* the input, so that no single call reads everything (Zhang 2025, §2). So self-consistency alone can't handle inputs beyond the window. On 6–11M-token BrowseComp+ inputs, base GPT-5 scores 0.0 because the input overflows (Zhang 2025, Table 1), and voting over overflowing calls can't help. Self-consistency only becomes usable at that scale *on top of* a scaffold, which is what SRLM is.
- **What kind of output each handles.** Self-consistency needs answers that can be compared exactly (Wang 2022, §2, p. 4). RLMs are designed for long outputs assembled in a REPL variable (Zhang 2025, §2, p. 4). OOLONG-Pairs returns a *list* of pairs scored by F1 (Zhang 2025, §3.1, p. 5), where exact-match voting barely applies. **Hypothesis:** this is one reason SRLM omits OOLONG-Pairs. Alizadeh et al. don't say why they omit it.
- **Whether the method can hurt.** At 40 samples, self-consistency never scores below greedy CoT on any task in Tables 2, 3 or 5. The worst case is +0.0. RLMs can fall well below the base model: without hints, RLM(GPT-5.2) scores 5.6 vs. 26.0 on LongCoT-mini's MATH split (Zhang 2025, Table 2, p. 7), and it can lose inside the window (Alizadeh 2026, Figure 2).
- **How results are reported.** Wang et al. average 10 runs and report standard deviations ≤ 0.5. Zhang et al. report single runs without confidence intervals (Zhang 2025, Table 1).
- **Which uncertainty signal is used.** Wang et al. find the model's own sequence probability uninformative for choosing among paths (Table 1; fn. 2), and propose agreement as the signal (Figure 5). Alizadeh et al. add verbalized confidence and trace length on top of agreement, which Wang et al. never test. Alizadeh's ablation suggests these add only about 1–2 points over agreement alone (Alizadeh 2026, Figure 5).

**Benchmarks:** none are shared, and the input regimes don't overlap.

| | Wang 2022 (self-consistency) | Zhang 2025 (RLM) |
|---|---|---|
| Benchmarks | AddSub, MultiArith, ASDiv, AQuA, SVAMP, GSM8K; CSQA, StrategyQA, ARC-e/c; Letter, Coinflip; ANLI, e-SNLI, RTE, BoolQ, HotpotQA (closed-book) | S-NIAH, BrowseComp+ (150), OOLONG (50), OOLONG-Pairs (20), LongBench-v2 CodeQA, LongCoT-mini |
| Input | short problems plus few-shot exemplars | 32K–11M tokens |
| Output | a single number, label or short string | short answers, plus lists scored by F1 (OOLONG-Pairs) |
| Closest overlap | multi-step reasoning on math problems | LongCoT-mini's MATH split, where the RLM without hints is *below* its base model |
| Models | UL2-20B, LaMDA-137B, PaLM-540B, code-davinci-001/002 (2022) | GPT-5, Qwen3-Coder-480B, GPT-5.2, Qwen3-8B (late 2025–2026) |

**Open questions:**
- At matched tokens, how does voting over k depth-0 RLM programs compare with one deep recursive RLM run on OOLONG-Pairs?
- Would adding a vote over sampled final answers to Zhang's LongCoT-mini MATH setting recover the RLM's loss against the base model?

## Synthesis, hypotheses, open questions

- **Synthesis:** the robust contribution is a simple, monotone gain from voting at a fixed model and prompt, from greedy decoding to 40 samples. It shows up on every model and nearly every task, with tight variance, and it beats several compute-matched alternatives. The paper's state-of-the-art framing and its scaling story are weaker: the state-of-the-art claims come largely from the base models, and the scaling evidence mixes model families and ceiling effects.
- **Synthesis:** self-consistency and RLMs spend inference compute on different axes: *breadth* (parallel samples of the same pass) vs. *decomposition* (many calls over slices). They compose rather than compete, and SRLM is the vault's only example of combining them. The wiki's [Self-consistency](wiki/Self-consistency.md) and [Inference-time scaling](wiki/Inference-time%20scaling.md) pages already note that voting plateaus with more samples in Snell et al.'s setting.
- **Hypothesis:** part of the gain on NLI and BoolQ may come from voting rather than from diverse rationales. A self-consistency run over standard prompting would test it.
- **Open question:** how does agreement relate to accuracy quantitatively (Figure 5), and does it hold for other models?

**Gaps in the vault:** Wei et al. 2022 (chain-of-thought prompting), Cobbe et al. 2021 (GSM8K and verifiers), Ye & Durrett 2022, and Kojima et al. 2022 (zero-shot CoT) are cited but not ingested.