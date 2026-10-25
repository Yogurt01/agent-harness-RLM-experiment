## Overview

- **[Src]** "Recursive Language Models" is by Alex L. Zhang, Tim Kraska and Omar Khattab, all at MIT CSAIL (arXiv:2512.24601). The vault's copy is v3, dated 11 May 2026 and marked "Preprint."; no venue is printed (p. 1). The arXiv identifier dates v1 to December 2025 (raw-file note).
- **[Src]** The paper proposes **recursive language models (RLMs)**, an inference-time scaffold that "treats long prompts as part of an external environment". The prompt is stored as a variable in a Python REPL. The model sees only metadata about it, and writes code to inspect and split it and to call itself on slices (abstract, p. 1; §2, pp. 3–4).
- **[Src]** It also trains a small model to act as an RLM, RLM-Qwen3-8B (abstract; Appendix A).

## Problems with prior approaches (as the authors frame them)

1. **[Src]** **Context windows are limited, and quality degrades inside them** ("context rot", citing Hong et al. 2025, which isn't in the vault) (§1, p. 1).
2. **[Src]** **Most inference-time methods for long context are task-specific** (§1, p. 2).
3. **[Src]** **Compaction loses information.** It "is rarely expressive enough for tasks that require dense access throughout the prompt", because it assumes early details can be forgotten (§1, p. 2).
4. **[Src]** **Coding and retrieval agents can only fill the window with snippets** "before facing compaction" (§1, p. 2).
5. **[Src]** **Self-delegation is limited by output length.** Those methods "verbalize sub-calls autoregressively rather than producing them programmatically" (§1, pp. 2–3).
6. **[Src]** **Earlier decomposition systems can't take inputs longer than the base model's window.** This covers ViperGPT, THREAD, ReDel, Context Folding and AgentFold. DisCIPL writes its program in one step and can't recover from mistakes (§6, p. 9).
7. **[Src]** **Algorithm 2, a scaffold "deceptively similar" to an RLM, has three flaws:**
   - the prompt sits in the model's history;
   - the output comes through a Finish action;
   - the sub-LLM can only be called by verbalized actions, not from code (§2, pp. 3–4).

## Key ideas

a. **[Src]** **A symbolic handle on the prompt:** P is a REPL variable and never enters the root model's window (§2, p. 3).

b. **[Src]** **Constant-size metadata:** the root model sees P's length, a short prefix, and how to access it. After each step only "a short prefix and length" of stdout returns. Footnote 2: trimming each turn to c tokens allows at most K/c root iterations, where K is the window size (p. 3).

c. **[Src]** **Output through a variable:** the loop stops when `Final` is set (§2, pp. 3–4).

d. **[Src]** **Symbolic recursion:** code can call the model inside loops, giving Ω(|P|) or Ω(|P|²) "semantic work" (§2, p. 4).

e. **[Src]** **Same interface as an LLM:** string in, string out (§1, p. 2).

f. **[Src]** **Effective context depends on the task.** Tasks are classed by how their work grows with input length: constant, linear or quadratic (§3, p. 4).

g. **[Src]** **Recursion depth:** depth 0 has no sub-calls, depth 1 allows sub-LLM calls, depth > 1 allows sub-RLM calls (§3.2, p. 5).

h. **[Src]** **Train the root, not the leaves:** leaf sub-calls are ordinary LLM requests, so training targets the root model's use of the REPL (§3.2, pp. 5–6; Appendix A).

## Main results

**R1. Table 1** (Zhang 2025, p. 6). Score, with mean API cost ± standard deviation in brackets; \* = the method sometimes hit the context limit; "N/A" = no cost reported.

| GPT-5 (sub-calls to GPT-5-mini) | CodeQA | BrowseComp+ 1K | OOLONG | OOLONG-Pairs |
|---|---|---|---|---|
| Base model | 24.0\* ($0.13) | 0.0\* | 44.0 ($0.14) | 0.1 ($0.16) |
| CodeAct (+BM25) | 22.0\* ($0.06) | 51.0 ($0.71) | 38.0 ($0.61) | 24.7 ($0.75) |
| CodeAct (+sub-calls) | 24.0\* ($0.06) | 0.0\* | 40.0 ($0.85) | 28.4 ($1.11) |
| Compaction agent | 58.0 ($1.31) | 70.5 ($0.57) | 46.0 ($0.13) | 0.1 ($0.13) |
| OpenCode | 18.0\* | 0.0\* | 32.0 | 3.1 |
| OpenCode (+offloading) | 64.0 | **94.0** | 52.0 | 4.8 |
| RLM depth 0 | 58.0 ($0.18) | 88.0 ($0.44) | 36.0 ($0.37) | 43.9 ($0.69) |
| RLM depth 1 | 62.0 ($0.11) | 91.3 ($0.99) | 56.0 ($0.43) | 58.0 ($0.33) |
| RLM depth 2 | **66.0** ($0.15) | 92.0 ($0.55) | 56.5 ($1.10) | 65.5 ($0.33) |
| RLM depth 3 | 58.0 ($0.15) | 92.0 ($0.51) | **58.0** ($0.51) | **76.0** ($0.39) |

| Qwen3-Coder-480B-A35B | CodeQA | BrowseComp+ 1K | OOLONG | OOLONG-Pairs |
|---|---|---|---|---|
| Base model | 20.0\* ($0.13) | 0.0\* | 36.0 ($0.06) | 0.1 ($0.05) |
| CodeAct (+BM25) | 24.0\* ($0.17) | 12.7 ($0.39) | 38.0 ($1.51) | 0.3 ($1.54) |
| CodeAct (+sub-calls) | 26.0\* ($0.28) | 0.0\* | 32.0 ($1.83) | 0.1 ($1.49) |
| Compaction agent | 50.0 ($1.26) | 38.0 ($8.98) | 44.1 ($0.15) | 0.31 ($0.05) |
| OpenCode | 12.0\* | 0.0\* | 36.0 | 0.0 |
| OpenCode (+offloading) | 40.0 | 58.0 | 24.0 | 2.1 |
| RLM depth 0 | **66.0** ($0.18) | 46.0 ($0.82) | 43.5 ($0.32) | 17.3 ($1.77) |
| RLM depth 1 | 56.0 ($0.92) | 44.7 ($0.84) | **48.0** ($0.61) | **23.1** ($1.02) |
| RLM depth 2 | 54.0 ($1.88) | 68.0 ($1.05) | 26.0 ($1.03) | 19.0 ($1.61) |
| RLM depth 3 | 44.0 ($1.65) | **68.7** ($1.10) | 32.0 ($0.80) | 21.1 ($1.67) |

| Claude Opus 4.1 | CodeQA | BrowseComp+ 1K | OOLONG | OOLONG-Pairs |
|---|---|---|---|---|
| Claude Code | 12.0\* ($2.03) | 0.0\* | 40.2 ($3.43) | 0.1 ($6.75) |
| Claude Code (+offloading) | 62.0 ($1.25) | 84.0 ($2.03) | 48.0 ($0.98) | 6.5 ($2.99) |

- **[Src]** The wiki's table leaves out the plain OpenCode rows and Qwen3-Coder's CodeAct rows; they're in the PDF as above.
- **[Src]** **This corrects the Alizadeh source page.** It says the Qwen3-Coder CodeAct rows "are not in v3", but they are.

**R2. Observations 1–4** (Zhang 2025, pp. 6–7).
- **[Src]** RLMs "outperform base models and common long-context scaffolds by up to 2×" with "comparable or cheaper average token costs".
- **[Src]** On BrowseComp+, the RLM's mean cost of $0.99 compares with $1.50–2.75 extrapolated for GPT-5-mini reading the whole input. It beats compaction and retrieval "by over 29%".
- **[Src]** Within the window: OOLONG +28.4% (GPT-5) and +33.3% (Qwen3-Coder); OOLONG-Pairs from ≤ 0.1 to 58.0 and 23.1.
- **[Src]** Observation 2: "the REPL is necessary for handling long inputs, while the recursive sub-calling … provides strong benefits on information-dense inputs". Depth 0 beats every sub-calling variant on Qwen3-Coder CodeQA.
- **[Src]** Observation 3: beyond 2¹⁴ tokens the RLM consistently beats GPT-5 (Figure 1).
- **[Src]** Observation 4: the median RLM run is cheaper than the median base-model run, but the mean is higher (Figure 11). All calls were blocking and sequential.

**R3. LongCoT-mini** (Zhang 2025, Table 2, p. 7; Table 3, p. 24). Solve rates (%):

| | Overall | MATH | CHEM | CS | LOGIC | CHESS |
|---|---|---|---|---|---|---|
| GPT-5.2 | 38.7 | 26.0 | 37.0 | 40.4 | 53.6 | 36.6 |
| GPT-5.2 + hints (control) | 28.6 | 37.0 | 27.0 | 32.0 | 19.1 | 30.0 |
| RLM (depth 1) | 50.6 | 5.6 | 50.0 | 11.0 | 86.7 | 93.0 |
| RLM + decomposition hints | **65.6** | 32.0 | 52.0 | 46.0 | 99.0 | 99.0 |

**R4. Training** (Zhang 2025, Figure 3, p. 8; Appendix A, pp. 16–17).
- **[Src]** RLM-Qwen3-8B: CodeQA 32.00, BrowseComp+ 14.00, OOLONG 32.04, OOLONG-Pairs 5.17. As an RLM, untrained Qwen3-8B scores 26.00, 2.00, 24.00 and 4.26; plain Qwen3-8B scores 4.00, 0.00, 0.00 and 0.07.
- **[Src]** The trained model is more than 3× faster (Figure 6).
- **[Src]** Qwen3-4B trained with RL on 32–64K-token, 2-needle MRCRv2 generalizes to the 512K–1M-token, 8-needle split (Figure 3b).

**R5. BrowseComp+ scaling** (Zhang 2025, Appendix D.2, p. 30; Figure 7).
- **[Src]** On 20 of the 150 tasks, RLM(GPT-5) is "the only model / agent able to achieve and maintain perfect performance" at 1,000 documents, and the no-recursion variant reaches 90%.
- **[Syn]** On 20 tasks, 90% vs. 100% is a 2-task difference.

## Limitations

**What the depth labels mean:**
- **[Src]** Depth 0 has its own system prompt, "RLM with REPL (no sub-calls)", whose REPL offers only `context` and `print()`, with no `llm_query` (Appendix C (2), p. 19). **So depth 0 can't call a model at all.**
- **[Src]** Depth 1 adds `llm_query` (prompt 1a). For GPT-5 it calls **GPT-5-mini**; depth > 1 adds `rlm_query` (1c) (§3.2, p. 5).
- **[Syn]** For GPT-5, then, depth 0 → depth 1 adds *any model call over the input* **and** *a second model*. It doesn't isolate "recursion" in the self-similar sense, which only begins at depth ≥ 2.
- **[Syn]** The two prompts also differ in more than the tool. Prompt (1a) says the sub-LLM "can handle around 500K chars", with batching examples; Qwen3-Coder's version adds a warning against too many calls (1b). The depth-0 prompt has none of this.

**Settings stated and not stated for Table 1:**
- **[Src]** Stated:
  - GPT-5 with medium reasoning and default sampling; Qwen3-Coder with the vendor's recommended parameters (§3.2, p. 5);
  - one task-agnostic prompt per method (Appendix C.1);
  - stdout "is truncated to prevent overflowing the context too quickly" (§2, p. 4).
- **[Syn]** Not stated for Table 1, from my search of the raw text:
  - the truncation length c;
  - the root-iteration cap (the only cap given is 20, for RL training, Appendix A);
  - retries;
  - seeds or number of runs.

  Footnote 2 makes c decide the root budget (K/c iterations), and neither value is reported.
- **[Unv]** How the released code handles stdout: the code isn't in the vault.

**Compute and confounds:**
- **[Src]** Helper models differ by method: GPT-5-mini for RLM sub-calls, GPT-5-nano for the compaction agent's summaries (§3.2, p. 5).
- **[Src]** **Claude Code runs on Claude Opus 4.1** (§3.2).
- **[Syn]** So the "13% vs. Claude Code" median in the abstract compares a scaffold *and* a model.
- **[Src]** OpenCode has no cost reported (N/A in every column).
- **[Syn]** Cost against the base model, own arithmetic from Table 1 means:
  - GPT-5 depth 1 is slightly cheaper on CodeQA ($0.11 vs. $0.13), about 3× on OOLONG, about 2× on OOLONG-Pairs;
  - Qwen3-Coder depth 1 is about 10× on OOLONG and about 20× on OOLONG-Pairs;
  - against the compaction agent, GPT-5's RLM is dearer on BrowseComp+ ($0.99 vs. $0.57), OOLONG and OOLONG-Pairs.
- **[Syn]** "Comparable or cheaper average token costs" (Observation 1) therefore holds against Claude Code and against some CodeAct rows, not uniformly. Standard deviations often exceed the mean.
- **[Syn]** "Up to 2×" doesn't say what it's measured against. It matches GPT-5 depth 1 vs. CodeAct + sub-calls on OOLONG-Pairs (58.0 / 28.4 = 2.04). Against the base model, the ratio on that task is several hundred.

**Medians vs. means:**
- **[Src]** The abstract's "26% / 130% / 13%" are **medians across benchmarks of relative accuracy gains** (p. 1). Own arithmetic reproduces them as 25.6%, 131% and 12.7%.
- **[Src]** The cost figures in Table 1 are **means**; the median cost claim rests on Figure 11 (Observation 4).
- **[Syn]** The abstract's "comparable cost" is not stated as either a median or a mean.
- **[Syn]** "+28.4%" on OOLONG for GPT-5 doesn't reproduce: 56.0 / 44.0 is +27.3%. Qwen3-Coder's 33.3% does.
- **[Syn]** The training "28%" is relative to **RLM(Qwen3-8B)**, not plain Qwen3-8B. Own arithmetic: gains of 23%, 600%, 34% and 21%; median 28.3%. The abstract says "outperforms the underlying Qwen3-8B model".

**Evaluation sizes and granularity:**
- **[Src]** S-NIAH 50 tasks; BrowseComp+ 150; OOLONG 50; OOLONG-Pairs 20, F1, **built by the authors** from OOLONG's trec_coarse split (§3.1, pp. 4–5).
- **[Syn]** CodeQA's task count isn't given in Zhang §3.1, but every CodeQA score is a multiple of 2.0, consistent with 50 tasks (Alizadeh 2026 also says 50).
- **[Syn]** OOLONG scores such as 56.5, 43.5 and 44.1 aren't multiples of 2. That points to partial credit, consistent with OOLONG's numeric scoring as Alizadeh describes it (App. A). Zhang doesn't describe its OOLONG scoring.
- **[Syn]** Granularity: on BrowseComp+, one task = 0.67 points (91.3 = 137/150); on CodeQA, one task ≈ 2 points; on OOLONG-Pairs, one task's F1 moves the mean by up to 5 points.
- **[Src]** Single runs, no confidence intervals (Table 1).

**Training experiment:**
- **[Src]** 750 LongBenchPro tasks produced 2,250 candidate trajectories, with RLM(Qwen3-Coder-480B) as teacher. Removing zero-score and one-turn trajectories left 1,072.
- **[Src]** Turn-level filtering followed (turns over about 100K characters were dropped), plus programmatic fixes to the 16% of turns that misused `FINAL` and the 13% that misused `FINAL_VAR`.
- **[Src]** Training ran 300 steps at batch 64, 48 H100-hours (Appendix A, p. 16).
- **[Syn]** The main text says "1,000 filtered trajectories" (§3.2) while Appendix A reports 1,072 after the first filter. The final count isn't stated exactly.
- **[Src]** Negative results reported in Appendix B (p. 17):
  - one system prompt didn't transfer between models;
  - weak coders (Qwen3-8B) struggle;
  - a thinking model (Qwen3-235B) went only from 30% to 38% on OOLONG, because it ran out of output tokens;
  - sequential calls are slow;
  - `FINAL` tags are brittle.

**LongCoT-mini:**
- **[Src]** The hint prompt is domain-specific. It describes a solver for "competition math, combinatorics, number theory, probability, geometry, algebra" (Appendix C.3, p. 24).
- **[Src]** The control gets "a similar set of decomposition hints … (without sub-calling details)" (Table 3 caption). It falls to 28.6 overall but rises on MATH (26.0 → 37.0).
- **[Syn]** The control's hints are similar, not equivalent, so the 38.7 → 65.6 gap mixes hints written for the domain with the scaffold.
- **[Syn]** Without hints, the RLM *loses* on MATH (5.6 vs. 26.0) and CS (11.0 vs. 40.4).
- **[Src]** This experiment used a different implementation (Prime Intellect's rlm-harness) with a different final-answer mechanism.
- **[Src]** Appendix C.3 is headed "Why GPT-5 base does not include decomposition hints", while Table 3 reports GPT-5.2 with hints (p. 24).

## How it relates to the papers already ingested

All the papers you listed are in the vault.

**ReAct and CodeAct.**
- **[Syn]** All three share the same loop: model output → execution → observation.
- **[Syn]** ReAct uses text commands with every observation placed in context.
- **[Syn]** CodeAct uses Python actions, still with the prompt and observations in context ([CodeAct](wiki/CodeAct.md)).
- **[Syn]** An RLM keeps CodeAct's code actions but moves the *input* into the REPL and makes the *model* callable from code.
- **[Src]** On GPT-5 OOLONG-Pairs, CodeAct + sub-calls (call primitive, no offloading) scores 28.4 and RLM depth 0 (offloading, no calls) scores 43.9 (Table 1).
- **[Syn]** On that task, where the input lives matters more than the call primitive.

**SWE-agent and MemGPT.**
- **[Syn]** All three limit what any single observation costs the window:
  - SWE-agent shows at most 100 file lines, refuses searches with more than 50 hits, and collapses observations older than the last 5 (Yang 2024, §3);
  - MemGPT paginates retrieval, keeps a curated working context, and evicts old messages behind a recursive summary (Packer 2023, §2);
  - an RLM truncates stdout and keeps almost nothing in the window.
- **[Syn]** SWE-agent and MemGPT both compact history, which is the approach Zhang criticizes. The RLM instead keeps everything losslessly in variables.
- **[Syn]** None of the three papers runs on another's benchmarks.

**Self-Consistency, ToT, Reflexion and LATS.**
- **[Syn]** Recursion spends compute on **decomposition**: many calls over slices, none of which reads everything.
- **[Syn]** The others spend it differently:
  - self-consistency on **breadth**: k full passes plus a vote (Wang 2022);
  - ToT and LATS on **search** among alternatives, judged by the model at each step (Yao 2023; Zhou 2023);
  - Reflexion on **sequential retries** driven by an outcome signal (Shinn 2023).
- **[Syn]** An RLM has no alternatives, no value function and no outcome signal at inference. Its variance shows up as long-tailed cost (Observation 4).
- **[OQ]** Would combining RLMs with search or retry help? Untested, and already recorded on the wiki.

**SRLM** (Alizadeh 2026).
- **[Syn]** **Where they agree:** offloading the input to a REPL drives the gains on search-like tasks. Scaffolds can lose to the base model on short inputs, consistent with Zhang's own Figure 1 at 8K.
- **[Src]** **Where they disagree, on depth 0:**
  - GPT-5: Zhang 58.0 / 88.0 / 36.0 vs. Alizadeh 65.2 / 89.7 / 50.5;
  - Qwen3-Coder: 66.0 / 46.0 / 43.5 vs. 53.8 / 36.3 / 39.1.

  Depth-1 scores agree more closely (Alizadeh Table 1; wiki analysis).
- **[Src]** **Benchmarks:** Alizadeh drops OOLONG-Pairs and depths 2–3, and adds full OOLONG (1K–4M) and full LongBench-v2.
- **[Src]** **Graders:** Alizadeh uses a GPT-5-mini judge for everything. Zhang uses benchmark metrics, with no judge documented.
- **[Syn]** Alizadeh's baseline rows without † equal Zhang v3's Table 1 exactly, so they seem to have been copied rather than re-graded. If so, one table mixes two grading protocols.
- **[Hyp]** The undocumented depth-0 read budget (truncation length × iteration cap) and the depth-0 prompt are the leading explanation for the disagreement. Untested, from this session's research-gap analysis.

## Synthesis, hypotheses, open questions

- **[Syn]** The robust core of the paper is that offloading the input lets models go far past their window (BrowseComp+ at 6–11M tokens).
- **[Syn]** The dense-task recursion claim rests on one 20-task benchmark built by the authors, run once, at depths only this paper tests. For GPT-5 that comparison also adds GPT-5-mini.
- **[Syn]** Several headline numbers depend on choices the reader has to dig for:
  - medians of relative gains;
  - a Claude Code baseline on a different model;
  - a training comparison against the untrained RLM, not the base model;
  - LongCoT hints written for the domain.
- **[OQ]** What are the truncation length and iteration cap behind Table 1? This needs the code or v1/v2.

**To ingest before any claim about version differences or the released code:** arXiv v1 and v2 of 2512.24601; the github.com/alexzhang13/rlm repository, as a source with a commit hash; Prime Intellect's rlm-harness documentation; OOLONG (Bertsch et al. 2025), for its scoring.