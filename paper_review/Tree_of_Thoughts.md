## Overview

"Tree of Thoughts: Deliberate Problem Solving with Large Language Models" is by Shunyu Yao, Dian Yu, Jeffrey Zhao, Izhak Shafran, Thomas L. Griffiths, Yuan Cao and Karthik Narasimhan, of Princeton University and Google DeepMind. It was first posted to arXiv in May 2023 (arXiv:2305.10601); the vault holds v2 from 3 December 2023, whose footer reads "37th Conference on Neural Information Processing Systems (NeurIPS 2023)" (Yao 2023, p. 1).

The paper proposes **Tree of Thoughts (ToT)**: problem solving as search over a tree whose nodes are partial solutions built from "thoughts", coherent units of text such as one equation or a writing plan. The language model both **generates** candidate thoughts and **evaluates** states. A classical search algorithm, BFS or DFS, uses those evaluations to expand, prune and backtrack. No training is needed (abstract, p. 1; §3, pp. 3–4).

## Problems with prior approaches (as the authors frame them)

1. **Decoding is token by token, left to right.** That "can fall short in tasks that require exploration, strategic lookahead, or where initial decisions play a pivotal role" (Yao 2023, abstract, p. 1).
2. **Chain-of-thought (CoT) explores nothing locally.** Within a chain, there's "no local exploration of different thought steps" (§2, p. 3).
3. **There's no global planning.** Existing methods don't use "any type of planning, lookahead, or backtracking" (§3, p. 3).
4. **CoT-SC's vote needs a small answer space.** Its "most frequent" heuristic "only applies when the output space is limited (e.g. multi-choice QA)" (§2, p. 3).
5. **CoT leaves the size of a thought undefined.** Whether a step is a phrase, sentence or paragraph "is left ambiguous" (§2, p. 3).
6. **Search heuristics are normally programmed or learned.** DeepBlue's are programmed and AlphaGo's are learned. ToT proposes a third option: heuristics produced by the language model reasoning about states (§3, pp. 3–4).

## Key ideas

a. **Problem solving as search through a problem space,** following Newell and Simon. The authors frame it as adding a "System 2" process to the language model's "System 1" (Yao 2023, §1, pp. 1–2; §3, p. 3).

b. **Thought decomposition.** A thought should be small enough to sample varied candidates and big enough to evaluate: a few words (Crosswords), one equation (Game of 24), a paragraph plan (Creative Writing) (§3, p. 3; Table 1, p. 5).

c. **Two ways to generate thoughts:**
   - **sample** independently from a CoT prompt, for rich thought spaces;
   - **propose** several thoughts in one prompt, for constrained spaces where it avoids duplicates (§3, p. 3).

d. **Two ways to evaluate states with the model itself:**
   - **value** each state independently, e.g. "sure / likely / impossible", via brief lookahead and commonsense;
   - **vote** among states. Voting is described as "a 'step-wise' self-consistency strategy".

   Valuations "only need to be approximately helpful" (§3, p. 4).

e. **Plug-in search** (§3, p. 4; Algorithms 1–2):
   - **BFS** keeps the b best states per step (T ≤ 3, b ≤ 5);
   - **DFS** follows the most promising state, prunes when the value falls below a threshold, and backtracks.

f. **Earlier methods as special cases.** IO prompting, CoT, CoT-SC and self-refinement are "trees of limited depth and breadth" (§3, p. 4; Figure 1).

g. **Tasks designed to defeat CoT.** The three tasks were chosen because they challenge GPT-4 with standard prompts (§4, pp. 4–5).

## Main results

The setup: GPT-4 in Chat Completion mode at temperature 0.7, with experiments run 5–16 May 2023 (Yao 2023, p. 5 and fn. 1).

**R1. Game of 24** (Yao 2023, §4.1; Table 2, p. 6):
- **Data:** 100 hard games, indices 901–1,000 of 1,362 on 4nums.com, sorted by human solving time.
- **Baselines:** IO prompting with 5 examples; CoT with 3 intermediate equations; each sampled 100 times and averaged.
- **ToT setup:** BFS with b = 5. Each thought is valued "sure / maybe / impossible", with **values sampled 3 times per thought** (p. 5).

| Method | Success |
|---|---|
| IO prompt | 7.3% |
| CoT prompt | 4.0% |
| CoT-SC (k = 100) | 9.0% |
| ToT (b = 1) | 45% |
| ToT (b = 5) | **74%** |
| IO + refine (k = 10) | 27% |
| IO, best of 100 | 33% |
| CoT, best of 100 | 49% |

- **Early errors** (Figure 3b, p. 6): about 60% of CoT samples have already failed after the first step, i.e. the first three words.
- **Success vs. nodes visited** (Figure 3a, read from the 300-dpi plot): ToT with b = 1 sits at about 0.45 at about 20 nodes, and b = 5 at about 0.74 at about 66 nodes. CoT best-of-k is about 0.29 at 20 samples, about 0.44 at 66, and 0.49 at 100.

**R2. Cost on Game of 24** (Yao 2023, Table 7, p. 14):

| | Generated / prompt tokens | Cost per case | Success |
|---|---|---|---|
| IO, best of 100 | 1.8k / 1.0k | $0.13 | 33% |
| CoT, best of 100 | 6.7k / 2.2k | $0.47 | 49% |
| ToT | 5.5k / 1.4k | $0.74 | 74% |

The authors say ToT's 5.5k completion tokens are "close to 100 CoT trials (6.7k tokens)", and that ToT "could require 5–100 times more generated tokens than CoT" (§B.3, p. 14).

**R3. Creative Writing** (Yao 2023, §4.2, pp. 6–7; Figure 5):
- **Data:** 100 inputs, each 4 random sentences; the output is 4 paragraphs ending in them.
- **Baselines:** IO and CoT are zero-shot, with **10 samples per task**.
- **ToT setup:** 5 plans and 5 votes, then 5 passages from the best plan and 5 votes (b = 1).
- **GPT-4 coherence score (1–10),** averaged over 5 judge samples with a standard deviation of about 0.56: IO 6.19, CoT 6.93, ToT 7.56. With refinement: IO + refine 7.67, ToT + refine 7.91.
- **Blind pairwise comparison by "a subset of the authors":** ToT preferred in 41 of 100 pairs, CoT in 21, 38 similar.
- **Cost** (Table 8, p. 14): IO 0.9k / 0.4k tokens at $0.06; CoT 0.9k / 0.4k at $0.07; ToT 4k / 2.9k at $0.32. The authors describe this as "around 5x".

**R4. Mini Crosswords** (Yao 2023, §4.3, pp. 7–8; Table 3):
- **Data:** 20 test games of 5×5 (indices 1, 6, …, 96); prompts come from games 136–156.
- **Baselines:** IO and CoT, **10 samples each, averaged**.
- **ToT setup:** DFS capped at 100 steps; 5 proposal prompts per state; each remaining clue is checked for being fillable. The output is "the deepest explored state (the first explored one if multiple)".

| Method | Letters % | Words % | Games % |
|---|---|---|---|
| IO | 38.7 | 14 | 0 |
| CoT | 40.6 | 15.6 | 1 |
| ToT | **78** | **60** | **20** (4/20) |
| + best state (oracle) | 82.4 | 67.5 | 35 (7/20) |
| − prune | 65.4 | 41.5 | 5 |
| − backtrack | 54.6 | 20 | 5 |

- **The evaluator can prune correct states.** It treats the obsolete word "agend" as a typo for "agenda" (fn. 2, p. 8).
- **Without pruning,** the search finds correct solutions for 4 of 20 games but outputs only 1, and 3 of those 4 are games ToT with pruning doesn't solve within 100 steps (p. 8).

**R5. Appendix results** (Yao 2023, pp. 13–14):
- **Standard benchmarks** (Table 4): zero-shot ToT on 100 GSM8K and 100 StrategyQA questions. GSM8K: IO 51, CoT 86, ToT 90. StrategyQA: 73, 82, 83. The authors call the gain "only slightly".
- **GPT-3.5** (Tables 5–6): Game of 24 IO 6%, CoT 3%, ToT 19%. Creative Writing IO 4.47, CoT 5.16, ToT 6.62.
- **Mixed models on Game of 24:** GPT-4 generating with GPT-3.5 evaluating gets 64%; the reverse gets 31%. The authors conclude "the game's bottleneck is thought generation" (p. 14).

## Limitations

**The authors' own** (Yao 2023, §6, p. 9; Appendix B):
- ToT "might not be necessary for many existing tasks that GPT-4 already excels at".
- They explore only three simple tasks.
- Search costs more than sampling: "5–100 times more generated tokens" (p. 14).
- They work with an off-the-shelf model and suggest fine-tuning for ToT-style deliberation as future work.

**Visible in the paper's own data** (own reading and arithmetic unless noted):

- **Compute-matching depends on the task.**
  - **Game of 24 is roughly token-matched against CoT-SC.** CoT-SC votes over the same 100 CoT samples whose cost is Table 7's "CoT (best of 100)" row: 6.7k generated tokens, against ToT's 5.5k. So 9% vs. 74% is a fair-budget comparison in tokens.
  - **But the scoring differs.** ToT's 74% appears to count success if *any* of the 5 final states is valid. The wiki already records this, and the error analysis counts a failure only when "all b thoughts" are invalid (p. 6). CoT-SC scores one voted answer. The like-for-like single-answer comparison is **ToT b = 1 (45%) vs. CoT-SC (9%)**. Its token cost isn't reported, but it explores fewer nodes (about 20 vs. about 66, Figure 3a).
  - **Creative Writing isn't compute-matched.** ToT uses about 4.4× the generated tokens of one CoT sample (4k vs. 0.9k, Table 8), while the baselines are *averages* over 10 samples, i.e. expected single-sample quality. No best-of-k or voting baseline is given. The only multi-call baseline, IO + refine (k ≤ 5), scores 7.67, above plain ToT's 7.56.
  - **Crosswords isn't compute-matched either.** ToT gets up to 100 DFS steps with 5 proposals each plus clue-by-clue evaluation. The baselines are averages of single samples, with no CoT-SC or best-of-k.
- **CoT-SC is a poor fit for Game of 24, by the paper's own reasoning.** The output is an equation, and the authors say the vote "only applies when the output space is limited" (§2, p. 3). Two correct samples that write different valid equations wouldn't count as agreeing. **Hypothesis (untested):** this deflates CoT-SC's 9%. The paper doesn't say how equations were compared. It's the same limit on exact-match voting the wiki now records for OOLONG-Pairs.
- **"Nodes visited" counts different things for each method** (Figure 3a). A CoT "node" is a whole 3-step chain; a ToT node is one thought, plus 3 value samples (p. 5). Equal x-values don't mean equal compute.
- **Several baselines use ground truth.**
  - The best-of-k baselines pick a correct sample if one exists.
  - IO + refine is told whether its equation is correct (p. 5).
  - The Crosswords "+best state" row picks the best DFS state with knowledge of the answer.

  These are upper bounds, not methods.
- **The test sets are small.** 100 games, 100 writing prompts and 20 crosswords, with no confidence intervals or repeated runs.
  - The 20 crosswords are a 1-in-5 sample, chosen because adjacent games have similar clues (p. 7).
  - In Table 4, ToT's GSM8K gain is 4 questions out of 100, and its StrategyQA gain is 1.
- **Interested graders on Creative Writing.** The score comes from a GPT-4 judge evaluating GPT-4's own outputs, and the human judges were a subset of the authors. The wiki already notes this.
- **No CoT-SC baseline on the standard benchmarks** (Table 4). Zero-shot ToT there is itself a vote: sample 5 strategies and vote, then 5 solutions and vote (p. 13). The obvious comparison would be majority voting over 10 CoT samples, and it isn't run. **Open question:** does ToT beat self-consistency on GSM8K?
- **Prompts change between models.** For GPT-3.5 on Game of 24, the proposal prompt went from 1-shot to 3-shot "to make it work" (p. 14).
- **The paper says "similar" where it means lower.** "GPT-3.5+ToT outperform GPT-4+IO, and similar to GPT-4+CoT" (p. 14) means 6.62 against 6.93.
- **Documentation errors.**
  - Table 7's ToT row is internally inconsistent: fewer tokens but higher cost. Table 8 is captioned "Game of 24" but reports Creative Writing. Both are already noted on the source page.
  - **New:** Table 3's "Game" column is a percentage. CoT's "1" means 1% of games, averaged over 10 samples per game, not one game. The concept page's "4 of 20 games vs. 15.6% and 1 for CoT" reads as one game.
  - **New:** the source page summary says ToT beats IO, CoT and CoT-SC on all three tasks, but CoT-SC is a baseline only on Game of 24.

## How it relates to the papers already reviewed

**Self-Consistency (Wang 2022).**
- **Synthesis, how the compute is spent:** both spend extra compute on sampling, but differently.
  - Self-consistency samples whole chains independently and votes once at the end. That is breadth with no judgement between steps (Wang 2022, §2).
  - ToT samples and *evaluates at every step*, and only extends states the evaluator keeps. Its "vote" evaluator is self-consistency applied to states rather than final answers (Yao 2023, §3, p. 4).
  - So ToT can raise **coverage**: 74% of games contain a valid final state, against 49% for 100 independent CoT samples, while generating fewer tokens (5.5k vs. 6.7k; Table 7). Voting can only *select* among what independent sampling produced. The wiki's [Inference-time scaling](wiki/Inference-time%20scaling.md) page already makes this point.
- **Synthesis, whether the baselines are compute-matched:**
  - Only on Game of 24, roughly in tokens. Even there the scoring differs (any of 5 vs. one voted answer), and the vote is applied to equations, which ToT's own §2 says it's unsuited to.
  - On Creative Writing and Crosswords, and on the Table 4 benchmarks, there's no CoT-SC baseline at all.
  - Wang et al. kept self-consistency on tasks with fixed answer sets (Wang 2022, §2, p. 4). ToT tested it on the one task where that assumption breaks.
- **Synthesis, a shared result:** both methods gain little where the base model is already strong. Self-consistency's gains are smallest near the ceiling, e.g. PaLM-540B on AddSub (+1.8) and MultiArith (+4.6) (Wang 2022, Table 2). ToT gains 4 points on GSM8K at 86% (Yao 2023, Table 4).

**ReAct and Reflexion** (both ingested).
- **Synthesis, different axes:** ReAct interleaves thoughts with actions in a single path. Each step's input is a real **observation**, so reasoning is grounded but nothing is explored or undone ([ReAct](wiki/ReAct.md)). ToT keeps several paths, judges them by the **model's own evaluation** with no environment, and backtracks. The wiki's [Tree of Thoughts](wiki/Tree%20of%20Thoughts.md) page already frames these as complementary.
  - ToT's own crossword failure points to what it lacks. It prunes a correct state because GPT-4 doesn't know "agend", and the authors suggest "external retrieval or web interaction could augment LM for problem solving under knowledge uncertainty" (Yao 2023, fn. 2, p. 8). That is ReAct-style grounding.
  - In the other direction, ReAct's largest failure class is reasoning loops: 47% of HotpotQA failures ([ReAct](wiki/ReAct.md); Yao 2022, §3.3). Backtracking is designed to escape exactly that.
- **Synthesis, Reflexion:** Reflexion revises across *successive attempts* using an outcome signal, often from ground truth ([Reflexion](wiki/Reflexion.md)). ToT explores *within one attempt* using only self-evaluation. ToT's "IO + refine" baseline, which reflects on its mistakes given correctness feedback, is close to Reflexion and reaches 27% vs. ToT's 74% on Game of 24 (Yao 2023, Table 2). On Creative Writing the order reverses: IO + refine at 7.67 beats ToT at 7.56. **Hypothesis:** refinement suits tasks with a smooth quality scale, and search suits tasks where early discrete choices are fatal. The paper has one example of each, so this is untested.
- **The combination is already in the vault:** [Language agent tree search](wiki/Language%20agent%20tree%20search.md) adds environment feedback and reflection to tree search, using MCTS instead of BFS or DFS. Naively bolting ToT onto ReAct does worse there than ToT reasoning alone (Zhou 2023, Table 3 vs. Table 2).

**RLM and SRLM.**
- **Synthesis, ToT vs. RLM:** they decompose different things.
  - ToT decomposes the **solution** into steps and searches over alternative steps. The whole input sits in every prompt, so it assumes the input fits the window. Its control flow, BFS or DFS, is chosen by hand for each task (Yao 2023, §3).
  - An RLM decomposes the **input** into slices and calls the model on them. The input never enters the root's window, and the control flow is written by the model as code (Zhang 2025, §2).
  - ToT branches into *alternatives* and keeps the best. An RLM fans out over *parts* and combines them.
  - So ToT can't help once the input exceeds the window, and an RLM has no mechanism for trying alternative decompositions or backtracking from a bad one. Zhang et al. report that the first decomposition matters and that runs often but not always recover from a bad one (Zhang 2025, §5).
- **Synthesis, ToT vs. SRLM:** SRLM samples 8 complete RLM programs and selects at the end, by agreement, then stated confidence and trace length (Alizadeh 2026, §2.2). That is closer to CoT-SC or best-of-N than to ToT. It has no step-level evaluation, pruning or backtracking.
  - ToT's evaluator judges *partial* states. SRLM's verbalized confidence is reported per step but only used afterwards, to rank finished programs.
  - **Open question (untested in the vault):** would ToT-style search over RLM programs help? That would mean evaluating partial REPL states, pruning, and backtracking to an earlier decomposition. ToT's result that search raises coverage beyond independent sampling suggests it might. LATS shows that search needs resettable states, which a REPL could provide.
- **Synthesis, costs:**
  - ToT spends 5–100× CoT's tokens (Yao 2023, p. 14).
  - SRLM samples 8 trajectories, matched to one RLM run in wall-clock time but not in tokens (Alizadeh 2026, §3.6).
  - RLMs report median costs comparable to the base model, with long tails (Zhang 2025, Observation 4).
  - None of these comparisons is like-for-like.
- **Benchmarks:** none overlap. ToT's inputs are a few numbers, 4 sentences or 10 clues, and its strength is search depth. The RLM papers' inputs run from 32K to 11M tokens, and their strength is input scale. The nearest overlap is weak: ToT's GSM8K check (Table 4) against LongCoT-mini's MATH split, where the RLM without hints falls below its base model (Zhang 2025, Table 2).

## Synthesis, hypotheses, open questions

- **Synthesis:** the strongest evidence is the Game-of-24 coverage result and the Crosswords ablations: removing backtracking drops words from 60% to 20%. The weakest is the claim that ToT beats CoT-SC: that comparison exists only on one task, scored differently, with a vote that doesn't suit equations. Creative Writing gives no compute-matched evidence that search beats refinement.
- **Synthesis:** ToT's evaluator is the load-bearing part, but the paper finds generation, not evaluation, is the bottleneck on Game of 24 (GPT-4 generating plus GPT-3.5 evaluating: 64%). That fits the wiki's existing point that ToT depends on the model judging partial solutions well.
- **Hypothesis (untested):** CoT-SC's 9% on Game of 24 is partly an artefact of exact-match voting over equations.
- **Open questions:**
  - How does ToT compare with self-consistency on GSM8K at matched tokens?
  - Does tree search over RLM programs beat SRLM's end-of-run selection?

**Gaps in the vault:** RAP (Hao et al.), self-evaluation guided decoding (Xie et al.), NeuroLogic A\*esque decoding, and Kahneman/Sloman on dual-process theory are cited but not ingested.