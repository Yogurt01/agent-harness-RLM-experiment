## Overview

"Language Agent Tree Search Unifies Reasoning, Acting, and Planning in Language Models" is by Andy Zhou, Kai Yan, Michal Shlapentokh-Rothman, Haohan Wang and Yu-Xiong Wang, of the University of Illinois Urbana-Champaign (Zhou also at Lapis Labs). It was first posted to arXiv in October 2023 (arXiv:2310.04406); the vault holds v3 from 6 June 2024, printed as Proceedings of ICML 2024, PMLR 235 (Zhou 2023, p. 1).

The paper proposes **LATS**: Monte Carlo Tree Search (MCTS) over ReAct-style actions. The language model acts as the policy, which samples candidate actions; as the value function, which scores states *after* the environment responds, mixed with a self-consistency score; and as a writer of Reflexion-style reflections on failed trajectories. LATS needs no training, but it assumes the environment can be reverted to earlier states (abstract; §4, pp. 4–6).

## Problems with prior approaches (as the authors frame them)

1. **Flexibility.** CoT and ReAct decode one continuation, "neglecting potential alternative continuations" (Zhou 2023, §3.1, p. 4).
2. **Sensibility.** Reasoning-only methods (CoT, ToT, RAP) "rely solely on the internal representations of the LM and cannot consider external observations", which risks hallucination (§3.1, p. 4).
3. **Adaptability.** Planners use simple search (BFS in ToT) or can't use environment feedback, and "the agent is static and cannot reuse previous experience" (§3.1, p. 4).
4. **RAP needs the model to act as a world model.** It "is constrained to tasks where the LM can become a world model and accurately predict states" (§3.1, p. 4).
5. **Reflexion-style methods refine one trajectory at a time.** They "do not consider alternative choices at each step" (§2, p. 2).
6. **Language models can't self-correct their reasoning without external feedback.** This is cited from Huang et al. 2024, which isn't in the vault (§2, p. 2; §4.2, p. 5).
7. **Simply combining existing methods isn't enough.** It fails "to surpass internal reasoning performance, despite having access to the ground truth answer from the environment" (§1, p. 2).

## Key ideas

a. **Adapt MCTS to language agents,** exploiting "the observation that many LM tasks allow reverting to earlier steps" by copying text back into the prompt (Zhou 2023, §1, p. 2; §3.2, p. 4).

b. **Six operations per iteration:** selection (UCT), expansion (sample n actions and execute each), evaluation, simulation to a terminal state, backpropagation of the reward, and reflection on failure. They repeat until the task succeeds or k trajectories are spent (§4.2, pp. 4–6; Figure 2; Algorithm 1, p. 15).

c. **A value function taken from the model itself:** V(s) = λ·LM(s) + (1 − λ)·SC(s).
   - LM(s) is the model's score of the state *after* seeing the environment's observation. That's the stated difference from ToT.
   - SC(s) rewards actions sampled repeatedly at the same state, from self-consistency (§4.2, p. 5).
   - λ = 0.5 for HotpotQA and Game of 24, and 0.8 for programming and WebShop (Appendix A, p. 14).

d. **Reflection as memory.** Failed trajectories and their reflections are added to the context for both the agent and the value function (§4.2, pp. 5–6).

e. **A shared action space of thoughts and actions,** following ReAct. Tasks without an environment use CoT as the base prompt (§4.1, p. 4).

f. **The real environment instead of a world model.** This is the contrast with RAP, at the cost of needing to revert (§4.2, pp. 4–5).

## Main results

All results use GPT-3.5 unless noted. The default settings are n = 5 children per expansion and exploration weight w = 1 (Zhou 2023, Appendix A, p. 14).

**R1. HotpotQA** (Zhou 2023, Tables 2–3, p. 6; §5.1, pp. 6–7).
- **Data:** 100 questions, 3 few-shot examples.
- **Feedback:** an "oracle setup", in which the environment reports whether an answer is correct.
- **Budget:** k = 50 trajectories "for all methods that involve sampling". ToT uses DFS.

| Reasoning (Table 2) | EM | Acting (Table 3) | EM |
|---|---|---|---|
| Base LM | 0.32 | ReAct | 0.32 |
| CoT | 0.34 | ReAct (best of k) | 0.38 |
| CoT-SC | 0.38 | Reflexion | 0.51 |
| ToT | 0.55 | ToT (ReAct) | 0.39 |
| RAP | 0.60 | RAP (ReAct) | 0.54 |
| RAP (n = 10) | 0.60 | LATS (ReAct) | 0.63 |
| LATS (CoT) | **0.62** | LATS (n = 3) | 0.58 |
| | | LATS (n = 10) | 0.65 |
| | | LATS (CoT + ReAct) | **0.71** |

LATS (CoT + ReAct) starts with a CoT prompt and switches to ReAct if it fails (p. 7).

**R2. Ablations on HotpotQA** (Zhou 2023, Table 8, p. 8; Table 11, p. 16):

| Variant | EM |
|---|---|
| LATS (ReAct), full | 0.63 |
| No LM value heuristic | 0.37 |
| DFS instead of MCTS | 0.42 |
| No reflection | 0.58 |
| w = 0.5 / w = 2.0 | 0.55 / 0.63 |
| Depth limit 4 instead of 7 | 0.58 |

The authors describe these as "a dramatic 0.26 drop" without the value heuristic, "a 0.21 drop" with DFS, and 0.05 without reflection. They compare the last with Reflexion's 0.19 gain over ReAct and suggest the two "overlap" (pp. 8–9, 15).

**R3. Programming** (Zhou 2023, Tables 4–5, p. 7; §5.2; Appendix D.2, p. 16).
- **Actions** are complete solutions. The search reward is the share of internal tests passed, with no simulation step.
- **Budget:** k = 8 iterations, n = 5.
- **Selection:** the highest-valued solution is then scored once on the hidden tests.

| HumanEval | Model | Pass@1 |
|---|---|---|
| CoT / ReAct / ToT / RAP / Reflexion | GPT-3.5 | 46.9 / 56.9 / 54.4 / 63.1 / 68.1 |
| LATS (ReAct) | GPT-3.5 | **83.8** |
| Base LM / Reflexion | GPT-4 | 80.1 / 91.0 |
| LATS (ReAct) | GPT-4 | **92.7** |

On MBPP with GPT-3.5 (Table 5): CoT 54.9, ReAct 67.0, ToT 65.8, Reflexion 70.0, RAP 71.4, LATS **81.1**. That is a random subset of 397 problems (p. 16).

Figure 3 (p. 16, HumanEval, GPT-3.5) plots pass@1 against iterations 0–8. Read from the plot, LATS rises from about 57 to about 84 and Reflexion from about 57 to about 68.

**R4. WebShop** (Zhou 2023, Table 6, p. 8; §5.3). 50 instructions; k = 30 for LATS, ReAct (best of k) and Reflexion.

| Method | Score | Success rate |
|---|---|---|
| ReAct | 53.8 | 28.0 |
| ReAct (best of k) | 59.1 | 32.0 |
| Reflexion | 64.2 | 35.0 |
| LATS | **75.9** | **38.0** |
| IL / IL + RL | 59.9 / 62.4 | 29.1 / 28.7 |
| Fine-tuning (Furuta et al.) | 67.5 | 45.0 |
| Expert humans | 82.1 | 59.6 |

The authors note that reflections are "often generic" here, as Shinn et al. also found (p. 8).

**R5. Game of 24** (Zhou 2023, Table 7, p. 8; Table 13, p. 17). 50 games, k = 30, n = 5, depth ≤ 5. Success rates: CoT 0.08, Reflexion 0.12, ToT 0.20, RAP 0.40, LATS (CoT) **0.44**. With λ = 1, i.e. no self-consistency term, LATS scores 0.40.

**R6. Cost** (Zhou 2023, Tables 9–10, p. 9):

| Method (Table 9) | HotpotQA EM | Sample complexity | Tokens on successful runs |
|---|---|---|---|
| ReAct (best of k = 250) | 0.42 | O(k) | — |
| CoT-SC (n = 1, k = 250) | 0.40 | O(k) | — |
| LATS (n = 1, k = 50) | 0.48 | O(k) | — |
| ToT (ReAct, n = 5, k = 50) | 0.49 | O(kn) | 210,215 |
| RAP (ReAct, n = 5, k = 50) | 0.54 | O(kn) | 176,500 |
| LATS (n = 5, k = 50) | 0.63 | O(kn) | 173,290 |

Table 10 reports average nodes expanded on successful runs:

| k | ToT EM (nodes) | RAP EM (nodes) | LATS EM (nodes) |
|---|---|---|---|
| 10 | 0.34 (33.97) | 0.44 (31.53) | 0.44 (28.42) |
| 30 | 0.39 (47.54) | 0.50 (37.71) | 0.52 (34.12) |
| 50 | 0.49 (84.05) | 0.54 (70.60) | 0.61 (66.65) |

## Limitations

**The authors' own** (Zhou 2023, §6, p. 9; Appendix B, p. 14):
- Higher compute than ReAct or Reflexion, which n can trade off.
- It needs environments that can be reverted.
- The benchmarks are "relatively simple".
- The cost of querying the environment is called "trivial" for the environments studied.

**Visible in the paper's own data** (own reading and arithmetic unless noted):

**1. Compute against each baseline.**
- **Tree baselines (ToT, RAP) are matched in budget.** All use n = 5 and k = 50, O(kn) samples (Table 9). LATS uses the fewest tokens and nodes, **but only counted on successful runs** (Tables 9–10).
  - LATS succeeds more often and stops at the first success, so the averages are taken over different, method-specific subsets of questions.
  - The authors argue that counting failures would *widen* LATS's advantage (p. 9). That's plausible, since failures exhaust the full budget for every method, but it isn't measured.
- **Single-path baselines are matched in trajectories, not in calls.**
  - ReAct (best of k) and Reflexion get k trajectories, while LATS gets k *iterations*. Each LATS iteration expands n = 5 children, prompts the model for a value on each, and may add a reflection (Algorithm 1, p. 15). So at "k = 50", LATS makes several times more model calls than ReAct best-of-50.
  - The fairest comparison is Table 9's LATS with n = 1 and k = 50 (0.48) against ReAct best-of-250 (0.42) and CoT-SC with 250 samples (0.40). Even there, LATS adds value and reflection calls, and token counts for those rows are given as "–".
  - At n = 5, LATS can expand up to about 250 nodes, about 66 on successful runs (Table 10). ReAct (best of k = 50) gets 0.38 in Table 3; with k = 250 it gets 0.42 in Table 9.
- **Programming:** the baselines' budgets aren't stated. Figure 3 shows Reflexion at the same 8 iterations, but CoT, ReAct, ToT and RAP have no budget given in Tables 4–5.
- **CoT-SC's sample count on HotpotQA in Table 2 isn't stated.** The setup sentence implies k = 50. Table 9 uses k = 250 and gets 0.40, against 0.38 in Table 2.

**2. Re-runs vs. numbers copied from other papers.**
- **Copied or matching other papers exactly:**
  - HumanEval GPT-4 Base 80.1 and Reflexion 91.0 match Reflexion's Table 1 exactly (Shinn 2023, p. 7).
  - WebShop IL 59.9/29.1, IL+RL 62.4/28.7 and Expert 82.1/59.6 match the figures in ReAct's Table 4, which come from WebShop's 500-instruction test set (Yao 2022). LATS evaluates on **50** instructions, so these rows are on a different test set from LATS's own.
  - Fine-tuning (Furuta et al.) 67.5/45.0 is cited, and so presumably copied (*unverified*: Furuta et al. isn't in the vault).
  - Footnote 1 (p. 7) says some HumanEval baselines use 161 problems, while LATS uses all 164, and "we report baselines for both settings". So at least some programming baselines come from other papers' setups.
- **Re-run by the authors with GPT-3.5:**
  - HotpotQA: all rows. RAP never ran HotpotQA, and ReAct's own numbers are PaLM-540B.
  - WebShop ReAct (53.8/28.0, against ReAct's own 66.6/40.0 with PaLM-540B on 500 instructions), ReAct best-of-k, and Reflexion.
  - Game of 24 probably. ToT's 0.20 is consistent with ToT's own GPT-3.5 19% on 100 games (Yao 2023, Table 5), but LATS uses 50 games.
- **Unclear:** HumanEval GPT-3.5 Reflexion 68.1. Shinn et al.'s v4 reports no GPT-3.5 HumanEval figure. *Unverified* whether it comes from an earlier Reflexion version or a re-run.
- The wiki already notes that LATS's GPT-3.5 Reflexion on HotpotQA (0.51) is a re-run that differs from Shinn's own 0.38.

**3. Evaluation sizes and single runs.**
- 100 HotpotQA questions, 164 HumanEval problems, 397 MBPP problems, 50 WebShop instructions and 50 Game-of-24 games.
- No repeated runs, standard deviations or confidence intervals are reported anywhere.
- Several gaps are within a few items:
  - Table 10: LATS ties RAP at k = 10 (0.44) and leads by 2 questions at k = 30.
  - Game of 24: 0.44 vs. 0.40 is 2 games of 50; λ = 1 vs. 0.5 is also 2 games.
  - WebShop SR: 38 vs. 35 is 1.5 instructions of 50.

**4. Ground-truth and environment feedback by task.**
- **HotpotQA:** an oracle reports answer correctness, and the search stops at the first correct answer (p. 6). The scores are success within k, a point already on the wiki. ReAct (best of k) gets the same oracle selection, so its 0.38 is also best-of-50 with feedback.
- **WebShop:** "the success of a trajectory is determined by the environment, such as finalizing a purchase" (p. 5). Success is r = 1 (p. 17), so the evaluation reward also guides the search. **Open question:** is the reported score that of the first successful or the best trajectory, and does ReAct (best of k) pick by true reward? The paper doesn't say.
- **Game of 24:** success means an equation that equals 24 and uses each number once (p. 17). That is a terminal check equivalent to ground truth, though in this task it is computable without an answer key, as noted in the ToT review.
- **Programming:** the cleanest setup. The search uses internal tests and the hidden tests are applied once. But D.2 says that "for the three questions without sample test cases, we write our own" (p. 16). That's a small amount of human-written test signal inside the search, and it suggests the internal tests draw on the docstring's sample tests. §5.2 says tests are LM-generated.

**5. The paper's tables contradict each other** (all own reading):
- **ToT (ReAct, n = 5, k = 50) scores 0.39 in Tables 3 and 8 but 0.49 in Tables 9 and 10.** With 0.49, the gap between ToT and LATS's MCTS on acting tasks shrinks from 24 to 14 points.
- LATS (n = 5, k = 50) is 0.63 in Tables 3, 8, 9 and 11 but 0.61 in Table 10 (already on the source page).
- HotpotQA's depth limit is "d = 7 … for all methods" (p. 14) but "a maximum depth limit of 6" in D.1 (p. 15).
- Internal tests: 4 per problem (§5.2, p. 7), but 6 for GPT-3.5 and 4 for GPT-4 in D.2 (p. 16).
- Table 5 attributes ReAct to "Wei et al., 2022"; Table 4 attributes it to Yao et al.
- "Comparable to gradient-based fine-tuning" on WebShop holds for score but not success rate (already on the source page). Table 6's caption, "surpasses RL-based training", holds against IL+RL but not the fine-tuned model.

## How it relates to the papers already reviewed

**ToT and Reflexion: what LATS keeps and adds.**
- **Synthesis, from ToT it keeps** LM-prompted state evaluation and tree search over thoughts plus actions. **It adds:**
  - MCTS with UCT and value backup instead of BFS or DFS;
  - evaluation *after* observations;
  - a self-consistency term in the value.
- **Synthesis, from Reflexion it keeps** verbal reflections on failure as memory. **It adds** branching *within* the search instead of only across retries.
- **What the ablations say** (Table 8):
  - **The LM value is the most important part** (0.63 → 0.37 without it).
  - **MCTS over DFS:** 0.63 → 0.42. That DFS variant is described as ToT's pruning heuristic without selection and backpropagation, not ToT itself.
  - **Reflection matters least** (−0.05). The authors read this as overlap with search.
  - **Self-consistency in the value:** −0.04 on Game of 24 (Table 13), 2 games of 50.

  These are single runs on 100 questions, so the reflection and SC effects are within a few items.
- **Synthesis, combining is non-trivial:** naively adding ReAct to ToT or RAP *lowers* their HotpotQA scores (0.55 → 0.39, 0.60 → 0.54; Tables 2–3). But the ToT (ReAct) figure varies between 0.39 and 0.49 across tables, so the size of that drop is uncertain.
- **Synthesis, a consistent pattern:** the paper agrees with Shinn et al. that reflections are "generic" on WebShop. Search still helps there: 75.9 vs. 64.2 for Reflexion. That fits Reflexion's own conclusion that it fails where tasks need "diversity and exploration" (Shinn 2023, Appendix B.1).

**ReAct and CodeAct: the actor and the action space.**
- **Synthesis:** LATS's actor *is* ReAct, with the same thought-plus-action space and the same Wikipedia API: `search`, `lookup`, `finish` (Zhou 2023, §4.1; pp. 15–16). LATS changes how many alternatives are explored, not what an action is.
  - On programming, an action is a **complete solution**, scored by the share of internal tests passed (§5.2).
  - CodeAct instead makes each action an executable code snippet that interacts with an interpreter over many turns (Wang 2024, §2.1).
  - So LATS's programming "tree" is mostly breadth over whole programs plus feedback in context. It isn't step-level search over code actions.
- **Synthesis, reversibility comes cheap in both settings, but differently.** LATS reverts by copying text history (§3.2). CodeAct's interpreter state is persistent, so reverting would mean resetting or snapshotting the REPL. **Open question (untested):** how would LATS-style search work over CodeAct's stateful actions?

**Self-Consistency: how sampling, value and voting compare in compute.**
- **Synthesis:** self-consistency spends its budget on k independent full samples plus one vote over final answers (Wang 2022, §2). LATS spends a comparable sample count, O(kn), on:
  - sampling n candidates per node;
  - a value call per candidate;
  - an SC term, which is agreement among actions sampled *at a node*, the step-level analogue of Wang's vote;
  - reflections.
- **Synthesis, at roughly matched trajectory counts:** CoT-SC with 250 samples gets 0.40 and LATS with n = 1, k = 50 gets 0.48 (Table 9). But LATS uses an answer oracle that CoT-SC doesn't need, since CoT-SC votes without feedback. A voting baseline given the same oracle would effectively be pass@k, like ReAct best-of-k (0.42 at k = 250).
- **Synthesis, voting adds little inside LATS:** the SC term contributes 0.04 on Game of 24 (Table 13). That echoes Alizadeh et al.'s finding that SRLM's extra signals add little over agreement, from the other direction: here agreement is the minor signal, and the LM value carries most of the weight.

**RLM and SRLM.**
- **Synthesis, what each searches over:**
  - LATS searches over **alternative action sequences**, with an environment providing observations and, on most tasks, a success signal. It needs reversible states.
  - An RLM decomposes the **input**: it fans out sub-calls over slices and combines them. It has no alternatives, no value function and no backtracking (Zhang 2025, §2).
  - SRLM samples whole programs independently and selects at the end by agreement, confidence and length (Alizadeh 2026, §2.2). Its selection has no step-level value and no outcome signal.
- **Synthesis, the signal each relies on:**
  - LATS's strongest results use ground truth or environment success (HotpotQA, WebShop, Game of 24). On programming, which is closest to deployment, it uses self-generated tests.
  - RLM and SRLM use no outcome signal at inference.
  - So LATS's gains aren't directly comparable to SRLM's selection gains. Its ablation still shows that the *LM value of partial states* is its most important part. That's the kind of signal SRLM lacks.
- **Open question (untested):** could MCTS over RLM programs help? It would mean branching at REPL steps, valuing partial states with the model, and reverting by restoring REPL variables. LATS's results suggest the value function, not the search algorithm, would decide whether it works.
- **Benchmarks:** none overlap with the RLM papers. HotpotQA, HumanEval and Game of 24 overlap with ReAct, Reflexion and ToT, but always with different models, test-set sizes or budgets.

## Synthesis, hypotheses, open questions

- **Synthesis:** the most robust results are the programming gains (83.8 vs. 68.1 for Reflexion at matched iterations, with no oracle) and the value-function ablation (−0.26). The HotpotQA and WebShop headlines rest on oracle or environment success feedback, budgets matched in trajectories rather than calls, and 50–100-item single runs. The WebShop table also mixes LATS's 50 instructions with copied rows from a 500-instruction test set.
- **Synthesis:** the efficiency claim, fewer tokens and nodes than ToT and RAP, is measured only on successful runs. Its ToT baseline appears with two different scores (0.39 and 0.49) for the same setting.
- **Hypothesis (untested):** with the answer oracle removed on HotpotQA, so that the search must stop at the agent's own chosen answer, LATS's advantage over ReAct would shrink toward its programming-style gains or below.
- **Open questions:**
  - How do the methods compare when matched on model calls, not trajectories?
  - Is ToT (ReAct) 0.39 or 0.49?

**Gaps in the vault:** RAP (Hao et al. 2023), Huang et al. 2024 (on whether language models can self-correct), Furuta et al. 2024 (the fine-tuned WebShop agent), and the WebShop paper (Yao et al. 2022) are cited but not ingested.