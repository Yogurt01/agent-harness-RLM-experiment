## Overview

"Reflexion: Language Agents with Verbal Reinforcement Learning" is by Noah Shinn, Federico Cassano, Edward Berman (Northeastern University), Ashwin Gopinath (MIT), and Karthik Narasimhan and Shunyu Yao (Princeton). It was first posted to arXiv in March 2023 (arXiv:2303.11366); the vault holds v4 from 10 October 2023, marked "Preprint. Under review." with no venue printed (Shinn 2023, p. 1). *Unverified:* that it later appeared at NeurIPS 2023. No vault source covers this.

The paper proposes **Reflexion**: an agent improves over repeated *trials* of the same task without weight updates. After a failed trial it writes a verbal self-reflection, which is kept in an episodic memory and added to the prompt for the next trial. The authors call this "verbal reinforcement" (abstract, p. 1; §3, pp. 3–5).

## Problems with prior approaches (as the authors frame them)

1. **Language agents can't learn efficiently from trial and error.** Reinforcement learning with gradient descent needs "extensive training samples and expensive model fine-tuning" (Shinn 2023, abstract, p. 1).
2. **So agents built on large models learn only from in-context examples.** This covers ReAct, SayCan, Toolformer and similar systems (§1, p. 1).
3. **Scalar or binary rewards make credit assignment hard.** Knowing which action caused a failure, and turning that into actionable advice, is difficult (§1, p. 2).
4. **Self-refinement methods only work within a single generation.** Self-Refine is "limited to single-generation reasoning tasks" (§2, p. 2).
5. **Blind trial-and-error debugging without reflection doesn't work on harder tasks** such as complex Rust programs (§4.3, pp. 8–9).

## Key ideas

a. **Three components:**
   - an **actor**, a CoT or ReAct agent;
   - an **evaluator**, which can be exact match, a hand-written heuristic, an LLM classifier, or self-generated unit tests;
   - a **self-reflection model**, which turns the trajectory and its reward into a verbal lesson.

   The policy is θ = {M_a, mem}: the model plus its memory (Shinn 2023, §3, p. 4; Figure 2, Algorithm 1).

b. **Feedback "amplified" into language.** The binary or scalar reward becomes a written summary that serves as a "'semantic' gradient signal" (§1, p. 2).

c. **Short- and long-term memory.** The trajectory is short-term memory; reflections are long-term memory, bounded to Ω reflections, "usually set to 1-3", to fit the context window (§3, p. 5).

d. **The loop:** act → evaluate → reflect → append to memory → retry, until the evaluator passes or a trial limit is reached (Algorithm 1, p. 4).

e. **Self-generated tests for code.** Unit tests are generated with CoT, filtered for valid syntax, and capped at 6. Because the hidden tests are never used, the authors call the result "eligible for pass@1" (§4.3, p. 7).

f. **Advantages over RL claimed by the authors** (§1, p. 2):
   - lightweight, with no fine-tuning;
   - feedback can be more nuanced than a scalar;
   - memory is explicit and interpretable;
   - hints for future episodes are explicit.

## Main results

**R1. ALFWorld** (Shinn 2023, §4.1, p. 5; Figure 3, p. 6).
- **Setup:** 134 environments with a ReAct actor and the same few-shot trajectories as ReAct (§4.1, p. 5).
- **When reflection happens:** an LLM classifier, or a heuristic that fires when the same action and observation repeat more than 3 times or a trial exceeds 30 actions.
- **The baseline also retries:** when the heuristic fires, it resets and starts a new trial, without reflection.
- **Memory:** the last 3 reflections.

Read from the 300-dpi plot:

| Trial | 0 | 1 | 2 | 4 | 6 | 7 | 10 |
|---|---|---|---|---|---|---|---|
| ReAct only | 0.63 | 0.70 | 0.72 | 0.74 | 0.75 | 0.75 | — |
| + Reflexion (heuristic) | 0.63 | 0.77 | 0.83 | 0.87 | 0.92 | 0.94 | 0.97 |
| + Reflexion (GPT classifier) | 0.63 | 0.76 | 0.81 | 0.85 | 0.89 | 0.90 | 0.94 |

- **Headline:** 130/134 tasks solved (0.970), "an absolute 22%" over ReAct, whose improvement "halts between trials 6 and 7" (§4.1, p. 5; §1, p. 2).
- **Failure reasons** (Figure 3b): ReAct-only hallucinations fall from about 0.32 to about 0.21 and level off. The text says it converges "at a hallucination rate of 22%". With Reflexion they fall to about 0.03 (p. 6).

**R2. HotpotQA** (Shinn 2023, §4.2, p. 6; Figure 4, p. 7). The test set is 100 questions.
- **Actors:** CoT with the ground-truth context ("CoT (GT)", 6-shot), CoT without it, and ReAct with a Wikipedia API (2-shot).
- **Between trials** the agent gets a binary exact-match signal.
- **Reflexion runs retry** until 3 consecutive failures.
- **The authors' claim:** the baselines, retried at temperature 0.7, solve no task they failed on the first trial.

Read from the plot:
- **(a)** ReAct only ≈ 0.34, flat; ReAct + Reflexion 0.32 → 0.42 → 0.48 → 0.50 → 0.52 → 0.54 → 0.54. CoT only ≈ 0.32 → 0.33, flat; CoT + Reflexion 0.32 → 0.37 → 0.40.
- **(b)** CoT (GT) only ≈ 0.61; with Reflexion 0.61 → 0.75 over 7 trials. That is the "+14%". The text says CoT (GT) "is unable to correctly infer the correct answer for 39% of the questions" (p. 6).
- **(c), the ablation:** CoT (GT) 0.61; plus the last trajectory as episodic memory, 0.66; plus self-reflection, 0.74. That is the "8% absolute boost" (p. 7).

**R3. HotpotQA by model** (Shinn 2023, Table 5, p. 12):

| Actor + model | Baseline | Reflexion |
|---|---|---|
| CoT (GT) + text-davinci-003 | 0.60 | 0.77 |
| CoT (GT) + gpt-3.5-turbo | 0.57 | 0.71 |
| CoT (GT) + gpt-4 | 0.68 | 0.80 |
| ReAct + text-davinci-003 | 0.30 | 0.55 |
| ReAct + gpt-3.5-turbo | 0.26 | 0.38 |
| ReAct + gpt-4 | 0.39 | 0.51 |

**R4. Programming** (Shinn 2023, Tables 1–2, pp. 7–8). Pass@1, GPT-4. The baseline is "a single code generation sample" (Table 1 caption).

| Benchmark | Previous state of the art | GPT-4 | Reflexion |
|---|---|---|---|
| HumanEval (Python) | 65.8 (CodeT + GPT-3.5) | 80.1 | **91.0** |
| HumanEval (Rust, 50 hardest) | — | 60.0 | **68.0** |
| MBPP (Python) | 67.7 (CodeT + Codex) | **80.1** | 77.1 |
| MBPP (Rust) | — | 70.9 | **75.4** |
| LeetcodeHardGym (Python, 40 problems) | — | 7.5 | **15.0** |

Table 2 reports how often the self-generated tests agree with the hidden tests:

| | Tests pass, solution right (TP) | Tests fail, solution right (FN) | Tests pass, solution wrong (FP) | Tests fail, solution wrong (TN) |
|---|---|---|---|---|
| HumanEval (Python) | 0.99 | 0.40 | 0.01 | 0.60 |
| MBPP (Python) | 0.84 | 0.59 | 0.16 | 0.41 |
| HumanEval (Rust) | 0.87 | 0.37 | 0.13 | 0.63 |
| MBPP (Rust) | 0.84 | 0.51 | 0.16 | 0.49 |

The authors attribute the loss on MBPP Python to its 16.3% false-positive rate: when all self-generated tests pass but the solution is wrong, Reflexion stops early. HumanEval Python's rate is 1.4% (p. 8).

**R5. Ablation on programming** (Shinn 2023, Table 3, p. 8; HumanEval Rust, 50 hardest problems, GPT-4):

| Variant | Pass@1 |
|---|---|
| Base model | 0.60 |
| Without test generation | 0.52 |
| Without self-reflection | 0.60 |
| Full Reflexion | **0.68** |

**R6. A smaller model** (Shinn 2023, Table 4, p. 12). With starchat-beta on HumanEval Python, averaged over 8 trials: baseline 0.26 (standard deviation 0.00481), Reflexion 0.26 (0.00305). The authors conclude that self-correction "is an emergent quality of stronger, larger models".

**R7. A failure case: WebShop** (Shinn 2023, Appendix B.1, p. 14; Figure 6). On 100 environments with a ReAct + Reflexion agent, runs were stopped after 4 trials with "no signs of improvement", and the reflections were unhelpful. The authors conclude Reflexion can't solve tasks that need "a significant amount of diversity and exploration".

## Limitations

**The authors' own** (Shinn 2023, §1, §5, §8; Appendices A–B):
- It depends on the model's self-evaluation or on heuristics, and has "no formal guarantee for success".
- It can get stuck in local minima.
- Memory is a sliding window.
- Test-driven evaluation breaks down for non-deterministic functions, impure functions and similar cases.
- It needs strong models.
- It fails where tasks need exploration.
- Generated code should run only in isolated environments.

**Visible in the paper's own data** (own reading and arithmetic unless noted):

- **The HotpotQA and ALFWorld results are success after several trials, with feedback from the answer or the environment.** This was already noted on the source page. Table 5 nonetheless labels them "Pass@1 accuracy".
- **Retries alone help a lot on ALFWorld.** ReAct-only rises from 0.63 to 0.75 by retrying, about 17 more tasks, without reflection (Figure 3a). The wiki's "baselines never recover" holds only for HotpotQA.
- **The "+22%" compares different numbers of trials.** It is Reflexion at trial 10 (0.97) against ReAct-only stopped at trial 7 (0.75). At the same trial, trial 7, the gap is about 19 points. ReAct-only had flattened, so the effect is probably small, but the comparison isn't like-for-like.
- **The HotpotQA "never recover" claim slightly contradicts the plot.** The text says no baseline solves a previously failed task (p. 6). Figure 4a shows CoT-only rising from about 0.32 to 0.33 at trial 1, about one question.
  - Also, the trial-0 points should be the same agent before any reflection, but differ: about 0.34 for ReAct-only and about 0.32 for ReAct + Reflexion. That suggests separate runs, with about 2 questions of run-to-run noise.
  - "Improves by 20%" matches 0.54 − 0.34. Against Reflexion's own trial 0, the gain is about 22 points.
- **Figure 4 doesn't match Table 5.** Figure 4's starting points (ReAct ≈ 0.32–0.34, CoT (GT) ≈ 0.61) and end points (0.54, 0.75) match no row of Table 5. The main-text figures never say which model they used, and neither does ALFWorld's: §4.1 says only that it uses "the same few-shot trajectory examples as Yao et al. with GPT-3" (p. 5).
- **Programming isn't compute-matched.** The baseline is one sample (Table 1 caption). Reflexion makes several attempts, but **the paper never states the trial limit for programming**. No matched baseline is given, for example k samples filtered by the same self-generated tests. The previous state of the art it cites, CodeT, works that way but used older models (Table 1).
- **Self-generated tests often reject correct code.** When the tests fail, the solution is actually correct 37–59% of the time (Table 2's FN column). The authors argue false negatives are preferable to false positives (p. 8), but the data says a failing test is close to a coin flip on MBPP. That bears on what the "evaluator" contributes.
- **Small evaluation sets, differences of a few problems:**
  - 100 HotpotQA questions;
  - in Table 3, 0.52 / 0.60 / 0.68 are 26 / 30 / 34 of 50 problems;
  - LeetcodeHard's 7.5% → 15.0% is 3 → 6 of 40 problems;
  - HumanEval Rust's 60 → 68 is 30 → 34 of 50.
  - Only Table 4 reports repeated runs (8 trials, with standard deviations), and that is the experiment with no gain.
- **Reflections can memorize the specific instance.** Trials repeat the *same* environment or question. In Figure 5, the reflection records that "the desklamp was found on desk 1" (p. 13). The authors say memory helps the agent "thoroughly search a room" over several trials (p. 6). **Synthesis:** part of the gain is remembering instance-specific facts, which wouldn't carry over to new tasks. Reflexion is never tested on held-out tasks with reflections carried over.
- **Inconsistencies:**
  - Algorithm 1 loops "while M_e not pass **or** t < max trials" (p. 4). As written, it wouldn't stop on a pass before the trial limit; "and" is presumably meant.
  - Figure 3's right-hand panel is titled "(a) ALFWorld Success Rate" but shows failure reasons.
  - The text says 12 trials, but Figure 3a's curves end at trial 10.
  - The text gives the HumanEval baseline as 82% while the tables give 80.1, and false positives as 1.4% while the table gives 0.01 (already on the source page).

## How it relates to the papers already reviewed

**Self-Consistency (Wang 2022): how each spends compute.**
- **Synthesis:** they sit on opposite axes. Self-consistency spends compute on **parallel, independent** samples with **no feedback**, combined by a vote (Wang 2022, §2). Reflexion spends it on **sequential** trials, each conditioned on a lesson derived from the previous trial's **outcome**. The vault's [Inference-time scaling](wiki/Inference-time%20scaling.md) table already classes Reflexion as sequential.
- **Synthesis, the signals differ:** self-consistency uses agreement and needs no labels. Reflexion's HotpotQA and ALFWorld runs use the gold answer or the environment's success signal. Only its programming setup uses a signal available at deployment, self-generated tests.
- **Synthesis, compute-matching:**
  - On ALFWorld and HotpotQA, the baselines also retry, so trial counts are roughly matched. HotpotQA's Reflexion runs, however, continue until 3 consecutive failures, so their budget per question varies.
  - On code, the baseline is a single sample against an unstated number of Reflexion attempts. Self-consistency's paper does the opposite: its main tables compare 40 samples with one greedy decode, and its compute-matched comparisons are confined to §3.4.
- **Synthesis, a tension in the vault:** Reflexion reports that independent retries at temperature 0.7 never fix a failed HotpotQA question (p. 6). Other sources find that independent resampling raises coverage a lot:
  - ToT: CoT best of 100 reaches 49% on Game of 24, against 4% for one sample (Yao 2023, Table 2);
  - SWE-agent: pass@6 is 32.67% against a pass@1 of 17.94% (Yang 2024, Table 10);
  - Reflexion's own ALFWorld baseline gains about 12 points by retrying.

  **Hypothesis (untested):** the HotpotQA baseline retries may not be diverse samples. The paper gives no details beyond the temperature. The task may also simply be one where errors repeat, for example because the same unhelpful Wikipedia result comes back each time. A pass@k measurement of the HotpotQA baselines would settle it.

**ReAct and Tree of Thoughts.**
- **Synthesis, ReAct:** ReAct is Reflexion's actor. Reflexion keeps ReAct's within-episode thought–action–observation loop and adds learning *across* episodes ([Reflexion](wiki/Reflexion.md); [ReAct](wiki/ReAct.md)). ReAct's thoughts plan the current step. Reflexion's reflections are written *after* a failure, and carry advice into the next attempt. Reflexion targets ReAct failures that ReAct can't fix within an episode: hallucinated possession of objects drops from about 0.32 to about 0.03 on ALFWorld, while ReAct-only levels off near 0.21 (Figure 3b).
- **Synthesis, ToT:** ToT explores alternatives **within one attempt**, using the model's own state evaluations and backtracking. Reflexion revises **across attempts**, using an outcome signal, with no branching. The wiki already makes this contrast.
  - ToT's "IO + refine" baseline, which reflects given correctness feedback, is the closest thing in that paper to Reflexion. It loses to ToT on Game of 24 (27% vs. 74%) and beats plain ToT on Creative Writing (7.67 vs. 7.56) (Yao 2023, Table 2; Figure 5).
  - Reflexion's WebShop failure, where tasks need "diversity and exploration", is the kind of task search is built for.
  - LATS combines the two: tree search plus reflections. There, removing reflection costs only 0.05 EM, which Zhou et al. read as the two fixing overlapping problems. That is already on the wiki, with the caveat that the numbers are Zhou et al.'s own re-runs.

**RLM and SRLM.**
- **Synthesis, the timescale of improvement:** Reflexion improves *across repeated trials of the same task*, through memory in the prompt. An RLM improves *within one call*, by decomposing the input (Zhang 2025, §2). SRLM improves *within one question*, by sampling 8 programs and selecting (Alizadeh 2026, §2.2). None of the three changes weights at inference. The closest RLM analogue to "learning from trajectories" is Zhang et al.'s fine-tuning of Qwen3-8B on 1,000 filtered RLM trajectories, which does change weights (Zhang 2025, Appendix A).
- **Synthesis, self-assessment is the weak link in all three:**
  - Reflexion's MBPP result fails because self-generated tests pass wrong code 16% of the time, and its tests reject correct code 37–59% of the time (Table 2).
  - SRLM's selection by verbalized confidence alone is the weakest of its three signals: about 39.4 on OOLONG against about 45.2 for agreement (Alizadeh 2026, Figure 5).
  - Zhang et al. attribute Qwen3-Coder's deep-recursion failures to syntax errors propagating into sub-calls (Zhang 2025, §5). Reflexion's test generation, by contrast, does catch syntax errors (p. 8).
  - In each case, gains depend on an external or checkable signal more than on the model judging itself.
- **Open question (untested):** could Reflexion-style reflection on failed REPL programs help RLMs? Long-context tasks usually offer no outcome signal at inference, which is exactly what Reflexion needs. Its programming setup suggests a route: self-checks the model writes and runs in the REPL. Its Table 2 suggests how unreliable such checks can be.
- **Benchmarks:** HotpotQA is the only overlap with the other reviewed papers, and the setups differ:
  - Reflexion uses 100 questions with a Wikipedia API or the gold context;
  - ReAct and LATS use the same distractor-free Wikipedia setup with different models and budgets;
  - Wang 2022 uses closed-book HotpotQA.

  There's no overlap with the RLM papers' long-context tasks.

## Synthesis, hypotheses, open questions

- **Synthesis:** the clearest result is that a *verbal* lesson adds value beyond simply remembering the failed trajectory. The HotpotQA ablation shows +8 points (Figure 4c), and the Rust ablation shows no gain without the reflection step (Table 3). Both rest on 50–100 problems and single runs.
- **Synthesis:** the headline numbers mix three different regimes:
  - multi-trial success with ground-truth feedback (ALFWorld, HotpotQA);
  - multi-attempt results with self-generated tests against a single-sample baseline (code);
  - a no-gain result with repeated runs (starchat).

  Only the code results resemble deployment conditions, and even there the compute isn't matched.
- **Hypothesis (untested):** part of the ALFWorld and HotpotQA gain comes from memorizing instance-specific facts across retries of the same instance, rather than from lessons that generalize.
- **Open questions:**
  - Do reflections help on *new* tasks?
  - How does Reflexion compare with best-of-k filtered by self-generated tests, at a matched number of attempts?

**Gaps in the vault:** Self-Refine (Madaan et al.), CodeT (Chen et al.), MultiPL-E, and Brooks et al. (in-context policy iteration) are cited but not ingested.