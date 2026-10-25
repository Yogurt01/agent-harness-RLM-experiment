# Note: evidence bearing on RLM "Gap 1" (depth-0 read budget)

Labels: **[Src]** source-supported, with a locator; **[Syn]** synthesis; **[Hyp]** hypothesis; **[OQ]** open question; **[Unv]** unverified.

## Background (project context, not findings)

- **The project:** reproduce *Recursive Language Models* (RLM; Zhang, Kraska, Khattab, arXiv:2512.24601) and look for ways to improve it. In an RLM, the input is a variable in a Python REPL and the root model writes code. At depth 1, that code can call a sub-model (`llm_query`); at depth 0 it can't.
- **Gap 1 [Hyp]:** the root model's per-turn read budget at depth 0 (stdout truncation length, iteration cap) may change the measured recursion effect (depth 1 − depth 0). It may also explain part of the disagreement with SRLM (Alizadeh et al., arXiv:2603.15653).
- **Already checked:**
  - **[Src]** All three paper versions print the depth-0 prompt, and it has no `llm_query` (v1 p. 26, v2 p. 17, v3 p. 19).
  - **[Src]** No version states the truncation length, iteration cap or temperature for Table 1.
  - **[Src]** The stdout description changed across versions.
  - **[Src]** GPT-5 on OOLONG at depth 1 reads 56.5 in v1/v2 and 56.0 in v3.
- **[Src]** The public `rlm` library defaults are `max_iterations: int = 30` ([rlm.py](https://raw.githubusercontent.com/alexzhang13/rlm/main/rlm/core/rlm.py)) and a 20,000-character head-only cut, `result[:max_character_length]` ([parsing.py](https://raw.githubusercontent.com/alexzhang13/rlm/main/rlm/utils/parsing.py)).

## Source 1: Prime Intellect blog, "Recursive Language Models: the paradigm of 2026"

- **REPL output cap [Src]:** the characters of REPL output shown to the model are limited to "8192 by default, user-adjustable" ([post](https://primeintellect.ai/blog/rlm), section "The RLM"). The post doesn't name the parameter.
- **Code [Src]:** RLMEnv lives at `verifiers/envs/experimental/rlm_env.py`, on the experiment branch `sebastian/experiment/rlm` of the verifiers repository. The environment on the Environments Hub is `oolong-rlm`. No version numbers are given.
- **Depth [Src]:** depth is fixed at 1. Depth 0 ("a normal LLM with a Python REPL") is listed as future work.
  - Sub-calls can be batched with `llm_batch`.
  - Tools are available only to sub-models, not to the main RLM.
  - Each REPL call times out at 120 s by default, which the post says limits sub-call use.
- **Oolong experiment [Src]:**
  - **Setup:** GPT-5-mini; 50 prompts sampled per split (synth, synth-with-labels, real) with a fixed seed.
  - **Results:** the RLM is worse than the plain model on synth, better on synth-with-labels, and much better on real up to about 1.5M characters. Beyond that, no model succeeds.
  - **Sub-calls:** **on synth-with-labels, "the RLM never used any sub-LLM calls"** and used regular expressions instead.
  - **No exact numbers in the text;** the values are only in the charts.
  - **Other models:** GLM 4.6 and INTELLECT-3 score above zero only as RLMs.
- **Stated limitations [Src]:**
  - "experimental work-in-progress";
  - relative results only, with no hyperparameter tuning;
  - 50 samples per setting;
  - API instability and function-format problems with some models;
  - the `click` tool was omitted;
  - sub-models get little context;
  - poor RLM usage on math-python;
  - much longer runtimes.

## Source 2: Cornjebus, "Deterministic Aggregation vs. Recursive Language Models"

- **Status [Src]:** a GitHub repository, **not peer-reviewed, author not named** ([README](https://raw.githubusercontent.com/Cornjebus/rlm-replication-study/main/README.md)). The latest correction is dated 28 Jul 2026.
- **Method [Src]:**
  1. stream `oolongbench/oolong-synth` (validation split, `trec_coarse`) without loading the label column;
  2. GPT-5 classifies records 20 per call, with `reasoning_effort="minimal"` and the API's default temperature;
  3. Python `Counter` answers each question;
  4. the vendored official OOLONG scorer grades the answers ([run_oolong_gpt5.py](https://raw.githubusercontent.com/Cornjebus/rlm-replication-study/main/run_oolong_gpt5.py)).
- **Grading [Src]:** exact string match for categorical answers; 0.75^|error| for numeric answers; no LLM judge.
- **Result at 131K [Src]:** 50 tasks; **score 63.38, exact match 62.0 (31/50), 320 calls** ([results JSON](https://raw.githubusercontent.com/Cornjebus/rlm-replication-study/main/benchmark_data/oolong_gpt5_results_131k.json)). By task: RELATIVE_FREQ 82.8 (n = 29), MOST_FREQ 80.0 (5), LEAST_FREQ 75.0 (4), NUMERIC_ONE_CLASS 5.8 (12).
- **Short setting [Src]:** 250 tasks at 1K–16K tokens: 74.82 / 66.80, with 76 calls.
- **Counting calls [Src]:** classifications are cached per context window, and calls are counted per distinct window.
- **Calls are shared across tasks [Syn]:** 320 calls fits about two windows of about 3,182 records each, so the calls are spread over all 50 questions rather than spent per question.
- **Retraction [Src]:** an earlier claim of 87.8% exact match with "zero query-time LLM calls" was withdrawn, because ground-truth labels had been passed in the context. The old REPLICATION_STUDY.md is marked as superseded.
- **Stated limitations [Src]:**
  - one benchmark, one split;
  - small samples;
  - aggregation tasks only;
  - classification noise ruins exact-count questions;
  - the method still makes model calls.

## Source 3: Lindenbauer et al., "The Complexity Trap" (arXiv:2508.21433v3)

- **Setup [Src]:** SWE-bench Verified (n = 500), SWE-agent, five model configurations, a 250-turn limit, agent temperature 0.8 ([html](https://arxiv.org/html/2508.21433v3), §3.2).
  - Observation masking keeps the last M = 10 observations. M = 10 was best on a 150-instance subset, and M = 20 was worse (App. D.1).
  - Summarization condenses N = 21 turns and keeps M = 10.
- **Main results [Src]** (Table 1; instance cost in USD):

| Model | Raw (solve %, $) | Masking | Summary |
|---|---|---|---|
| Qwen3-Coder 480B | 53.4, 1.29 | 54.8, 0.61 | 53.8, 0.64 |
| Gemini 2.5 Flash | 32.8, 0.41 | 35.6, 0.18 | 36.0, 0.24 |
| Gemini 2.5 Flash (thinking) | 40.4, 0.56 | 36.4, 0.24 | 31.4, 0.25 |
| Qwen3-32B | 17.0, 1.12 | 15.0, 0.55 | 16.0, 0.50 |

- **[Src]** Qwen3-Coder with masking: solve rate +1.4 pp, p = 0.39 (not significant); cost −$0.68, p < 0.0001 (Table 4, paired bootstrap).
- **The best window depends on the scaffold [Src]:** reusing M = 10 in OpenHands "degrades drastically", and tuning (M = 10 and M = 58 are listed) recovers the results. That probe uses 50 instances with Gemini 2.5 Flash (§5.1), and its numbers are only in a figure.
- **Runs [Src]:** the confidence intervals reflect sampling over instances. A single run isn't stated outright; the ablations are "a single experiment".
- **Stated limitations [Src]:** software engineering only; non-adaptive triggers; limited evidence across scaffolds; pricing caveats.

## A. What this means for Gap 1

- **(i) Read budget:**
  - **[Src]** Read budgets differ between implementations: Prime Intellect 8,192 characters vs. the `rlm` library's 20,000.
  - **[Syn]** That shows the setting varies in practice, but neither source measures its effect on RLMs.
  - **[Syn]** In a different domain, Source 3 shows that how much history an agent sees changes cost a lot, and the best amount depends on the scaffold. It's indirect support for treating the read budget as a variable to report.
- **(ii) Whether the model uses sub-calls:**
  - **[Src]** Source 1 shows an RLM *allowed* sub-calls can make none, on Oolong synth-with-labels.
  - **[Hyp]** Measured depth-1 behaviour may then collapse to depth-0 behaviour, so depth 1 − depth 0 depends on use, not only on availability.
- **Net [Syn]:** Gap 1 is narrowed, not answered. Any study must log sub-call counts per trajectory and the read settings.

## B. Other candidate directions

- **Defining recursion [Syn]:** "depth 1" mixes three things: the tool being available, the tool being used, and a second model. Source 1 supports defining recursion by calls actually made.
- **Recursion vs. per-chunk calls at matched cost [Syn]:** Source 2's 63.38 exceeds Zhang's reported RLM OOLONG scores (56.0–58.0 in v3). But it spreads calls across tasks, uses minimal reasoning, and covers aggregation tasks only. A fair comparison must match calls per question and the grader.
- **Guardrails for small models [Hyp]:** Source 3's sensitivity to the window across scaffolds suggests settings tuned for large models may not transfer to small ones. Untested here.

## C. Open questions and what to verify next

- **[OQ]** Which read settings produced Zhang's Table 1? Check `alexzhang13/rlm` commits from late December 2025, and arXiv v1–v3.
- **[OQ]** What does RLMEnv's cap parameter look like in code? Open the `sebastian/experiment/rlm` branch of PrimeIntellect-ai/verifiers.
- **[OQ]** How do sub-call rates compare across depths and models? Search `"recursive language models" sub-call frequency ablation`.
- **[OQ]** Has anyone else replicated per-chunk aggregation? Search `OOLONG trec_coarse per-record classification aggregation baseline`.

## References

- Zhang, Kraska, Khattab (2025). *Recursive Language Models*. arXiv:2512.24601. Preprint.
- Alizadeh, Shojaee, Cho, Farajtabar (2026). *Recursive Language Models Meet Uncertainty*. arXiv:2603.15653. Preprint.
- Müller, S. (2026). *Recursive Language Models: the paradigm of 2026*. Prime Intellect blog. https://primeintellect.ai/blog/rlm. Not peer-reviewed.
- Cornjebus (author not named) (2026). *Deterministic Aggregation vs. Recursive Language Models*. https://github.com/Cornjebus/rlm-replication-study. Unreviewed.
- Lindenbauer, Slinko, Felder, Bogomolov, Zharov (2025). *The Complexity Trap*. arXiv:2508.21433. Workshop paper (DL4C @ NeurIPS 2025), per the arXiv comments.

## Could not open or verify

- **[Unv]** RLMEnv source code: `main/.../rlm_env.py` returned 404, and the experiment branch wasn't opened.
- **[Unv]** Source 1's numeric results, which exist only in charts.
- **[Unv]** Source 3's OpenHands numbers (Figure 5a) and the final ~35K characters of the paper (part of Appendix E).
- **[Unv]** The identity of the Cornjebus author.