## Overview

"SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering" is by John Yang, Carlos Jimenez, Alexander Wettig, Kilian Lieret, Shunyu Yao, Karthik Narasimhan and Ofir Press, all at Princeton University and Princeton Language and Intelligence (Yang and Jimenez contributed equally). The vault holds arXiv:2405.15793v2, dated 30 May 2024. It is marked "Preprint. Under review." with no venue printed (Yang 2024, p. 1). *Unverified:* that it was later published at NeurIPS 2024. No vault source covers this.

The paper argues that language-model agents are "a new category of end users" who need their own interface to the computer. It calls this layer the **agent-computer interface (ACI)** (abstract, p. 1; §2, p. 2). It then builds **SWE-agent**, an ACI for software engineering on top of a Linux shell, with:
- summarized search commands;
- a windowed file viewer;
- an `edit` command that checks syntax before accepting a change;
- compaction of old history.

## Problems with prior approaches (as the authors frame them)

1. **Agents usually use interfaces built for humans or programs,** such as the Linux shell or a Python interpreter (Yang 2024, §1, p. 1).
2. **In a raw shell, agents struggle to act reliably.** There's no simple command to edit part of a file, and no feedback after an invalid edit (§1, p. 2).
3. **A shell offers too many fine-grained choices.** Bash commands document "dozens of options" (§1, p. 2; §2, p. 3).
4. **LMs and humans differ.** LMs can't use visual GUIs. Unlike humans, they can't skip irrelevant output: "all content has a fixed cost in memory and computation", and distracting context hurts performance (§2, pp. 2–3).
5. **Earlier systems were non-interactive.** The previous best result on SWE-bench came from retrieve-then-generate pipelines that write one patch: 3.8% (§1, p. 2; Table 1, p. 6).
6. **Earlier work studied tool use, prompting and code execution separately.** The ACI is meant to treat them as one design object (§1, p. 2).

## Key ideas

a. **The ACI is a design object of its own.** It covers the commands, their documentation, the format of feedback, and how history is shown to the model. The model stays fixed while the interface varies (Yang 2024, §2, pp. 2–3; Figure 1, p. 1).

b. **Four design principles,** derived by inspecting agent behavior on the development split and by a configuration search (§2, p. 3):
   1. simple actions with concise documentation;
   2. compact actions that combine whole operations;
   3. feedback that is "informative but concise";
   4. guardrails that stop errors from compounding.

c. **Summarized search.** `find_file`, `search_file` and `search_dir` list matches in one output. Over 50 hits returns nothing and asks for a narrower query (§3, pp. 3–4).

d. **A windowed file viewer.** It shows at most 100 lines with line numbers, the file path, the total length and how many lines are hidden above and below (§3, p. 4; Figure 3a).

e. **One-step editing with a syntax check.** `edit start:end` replaces a range of lines and redisplays the file. A linter rejects edits that introduce syntax errors and shows the file before and after the failed edit (§3, p. 4; Figures 3b, 6).

f. **Context management.**
   - Malformed outputs trigger a retry, and only the first error message stays in the history.
   - Commands with no output get an explicit success message.
   - Observations older than the last 5 are collapsed to one line each (§3, p. 4).

g. **The ReAct turn format.** Each step is a thought plus a command, and ordinary shell commands remain available (§3, p. 3).

h. **Treat interface design like a user study,** borrowing methods from human-computer interaction research (§2, p. 3; §7, p. 9).

## Main results

**R1. Main results** (Yang 2024, Table 1, p. 6). "Cost" is the API cost averaged **over resolved instances only** (§4, p. 5).

| System | SWE-bench (2,294 tasks): % resolved (cost) | SWE-bench Lite (300 tasks): % resolved (cost) |
|---|---|---|
| RAG, GPT-4 Turbo | 1.31 ($0.13) | 2.67 ($0.13) |
| RAG, Claude 3 Opus | 3.79 ($0.25) | 4.33 ($0.25) |
| Shell-only agent, GPT-4 Turbo | — | 11.00 ($1.46) |
| Shell-only, no demonstration | — | 7.33 ($0.79) |
| SWE-agent, GPT-4 Turbo | **12.47** ($1.59) | **18.00** ($1.67) |
| SWE-agent, Claude 3 Opus | 10.46 ($2.59) | 13.00 ($2.18) |

- 12.47% is 286 of 2,294 tasks and 18.00% is 54 of 300 (§5, p. 5).
- **The paper's ratio claims reproduce** (own arithmetic). "6.7-fold" over RAG on Lite is 18.00/2.67 = 6.74. "8–13x more costly" is 1.67/0.13 = 12.8 and 2.18/0.25 = 8.7. "64% relative increase" over Shell-only is 18.00/11.00 = 1.64.
- **The "10.7 percentage points more than the baseline agent"** (§1, p. 2) is measured against Shell-only *without* demonstrations: 18.00 − 7.33. Against the Shell-only agent *with* demonstrations, the comparison §5 uses, the gap is 7.0 points. This was already noted on the source page.
- The main settings were chosen by a sweep over 37 development tasks, averaged over 5 samples. For GPT-4 Turbo the best setting was temperature 0.0, a 100-line window and last-5 history, at 15.1%. Full history in the same setting gave 14.1%. Claude 3 Opus had a three-way tie at 8.1% (Appendix B.1, Table 5, p. 25).

**R2. Interface ablations** on Lite with GPT-4 Turbo (Yang 2024, Table 3, p. 6; §5.1, pp. 6–7). The default interface scores 18.0. I've added the number of tasks each score represents (one task is 0.33 points).

| Component removed or changed | % resolved | Tasks |
|---|---|---|
| No `edit` command (shell `sed`, redirection) | 10.3 | ~31 |
| `edit` without the syntax check | 15.0 | 45 |
| Iterative search (step through matches with `next`/`prev`) | 12.0 | 36 |
| No search commands | 15.7 | ~47 |
| 30-line viewer | 14.3 | 43 |
| Whole-file viewer | 12.7 | 38 |
| Full history (no collapsing) | 15.0 | 45 |
| No demonstration | 16.3 | 49 |

- **Human-style search can be worse than none.** With iterative search, agents page through every match and run out of budget or context. That scores 12.0, below having no search tools at all (15.7) (§5.1, p. 6).
- **Showing too little or too much of a file both hurt** (§5.1, p. 7).
- Own reading: removing `edit` alone (10.3) puts the agent *below* the plain Shell-only agent (11.0), even though search, viewer and history management are still there. On these single runs, the whole advantage of the ACI over a shell depends on the edit command. The other components only help once editing works.

**R3. Run-to-run variance** (Yang 2024, Appendix B.5, Table 10, p. 35; Figure 4, p. 6).
- Six runs on Lite resolve 17.33, 18.00, 18.00, 18.67, 17.33 and 18.33%. The mean is 17.94 with a standard deviation of 0.49. Own arithmetic: that is 52–56 tasks per run.
- pass@k rises from 17.94 at k = 1 to 32.67 at k = 6, which is 98 tasks solved at least once.
- The authors summarize this as "average performance variance is relatively low, though per-instance resolution can change considerably".

**R4. HumanEvalFix** (Yang 2024, Table 2, p. 6; Appendix B.7, p. 36). SWE-agent with GPT-4 Turbo scores 87.7 (Python), 89.7 (JS) and 87.9 (Java).
- The best baseline is WaveCoder-DS-6.7B at 57.9, 52.4 and 57.3. GPT-4 scores 47.0, 48.2 and 50.0.
- The baseline scores are copied from Yu et al. and weren't re-run (Table 2 caption).
- The task has 164 problems per language. SWE-agent gets the buggy file plus example tests "if available", and is asked to edit and verify its fix (Appendix B.7).

**R5. Agent behavior** (Yang 2024, §5.2, pp. 7–8; Appendix B.3).
- **How runs begin:** every solved trajectory starts with `create` (reproducing the bug) or `find_file`/`search_dir` (locating it). From turn 5 on, the most frequent actions are `edit` and `python` (Figure 7, p. 8).
- **Editing is hard.** 1,185 of 2,294 trajectories (51.7%) contain at least one failed edit. Any edit attempt eventually succeeds 90.5% of the time, but only 57.2% after one failure (§5.2, p. 8; Figure 20, p. 31).
- **"Agents succeed quickly and fail slowly."** Resolved runs end at a *median* of $1.21 and 12 steps; unresolved runs at a *mean* of $2.52 and 21 steps (§5.2, p. 8). 93.0% of resolved runs are submitted before the budget runs out, against 69.0% overall. The authors therefore doubt a bigger budget would help much.
- **Failure modes** (Figure 8, p. 8). Unresolved Lite trajectories (n = 248) were labeled by GPT-4o, which agrees with the authors' labels 87% of the time:

| Failure mode | Share |
|---|---|
| Incorrect implementation | 39.9% |
| Failed to recover from edit | 23.4% |
| Failed to find edit location | 12.9% |
| Overly specific implementation | 12.1% |
| Gave up prematurely | 4.8% |
| Failed to find relevant file | 2.4% |
| Can't reproduce | 2.4% |
| Ran out of time | 2.0% |

**R6. Check for contamination by task year** (Yang 2024, Appendix B.2, Table 7, p. 26). The authors report "no clear correlation" between a task's creation year and its resolve rate. They present this as controlling for possible test pollution (§5, p. 5). SWE-agent with GPT-4 Turbo resolves:

| Year (tasks) | 2023 (30) | 2022 (57) | 2021 (42) | 2020 (66) | before 2020 (105) |
|---|---|---|---|---|---|
| % resolved | 23.33 | 21.05 | 23.81 | 10.61 | 17.14 |

## Limitations

**The authors' own:**
- The final interface came from "qualitative analysis of system behavior on a small set of hand-picked examples" plus a sweep (§4, p. 5; Appendix B.1). It was built for GPT-4 Turbo and transfers to Claude 3 Opus with lower scores (Table 1).
- Other models, including Llama 3 and DeepSeek Coder, were "subpar", partly because their windows are too small. Llama 3 has 8K tokens, against 128K for GPT-4 Turbo and 200K for Claude 3 Opus (§4, p. 5).
- Most results are single pass@1 runs because SWE-bench is expensive (Appendix B.5, p. 35).
- Running model-written code risks harm, so it is confined to Docker containers, which are "not considered as secure as virtualized hardware isolation" (Appendix E.1).

**Visible in the paper's own data** (all own arithmetic):

- **The paper miscomputes a percentage.** "Out of 286 resolved instances, 113 (31.5%) have at least one turn with a failed edit" (Appendix B.3.3, p. 31). 113/286 is **39.5%**.
- **The failure analysis and Table 1 count different runs.**
  - The GPT-4 Turbo failure analysis uses n = 248 unresolved Lite runs (§5.2, p. 8), but Table 1's 18.00% leaves 300 − 54 = **246**. The figure 248 matches a run that resolved 52 tasks (17.33%), and Table 10 has two such runs.
  - For Claude 3 Opus on Lite, Table 13 and Figure 14 count **35** resolved runs (pp. 27, 38), while Table 1's 13.00% is **39**.
  - So the behavioral analyses come from different runs than the headline numbers.
- **Table 13 doesn't add up for the full split.**
  - For GPT-4 Turbo, the "All" counts sum to **2,268**, not 2,294. For Claude 3 Opus they sum to **2,004**. The Lite rows do sum to exactly 300.
  - The text says "14.3% of task instances that end with a submit are resolved" (p. 38). That equals 266/(1,589 + 266), which assumes "All" excludes resolved runs. But Lite only sums to 300 if "All" *includes* them. Under that reading the figure is 266/1,589 = 16.7%.
  - §5.2 also points to a "Table 15" that doesn't exist; the appendix ends at Table 13.
- **"Fail slowly" compares a median with a mean.** Resolved runs are summarized by median ($1.21, 12 steps) and unresolved runs by mean ($2.52, 21 steps), so the contrast isn't like-for-like (§5.2, p. 8). This was already noted on the source page.
- **The cost comparison favors the agent.** Cost is averaged over resolved runs only (§4, p. 5), and successful runs are the cheap ones (R5). So the "8–13x more costly" understates what each *solved task* costs.
  - **Hypothesis**, with a rough estimate that mixes Lite and full-split statistics: Lite has 54 resolved runs at about $1.67 and 246 unresolved runs at about $2.52. That comes to about **$13 per solved task**.
  - For RAG, whose cost per call is roughly constant, $0.13/0.0267 gives about **$5 per solved task**.
  - The real cost ratio may therefore be closer to 2–3×. The paper doesn't report total spend.
- **The year check actually points the other way.** Own arithmetic from Table 7: tasks from 2021–2023 are resolved at 22.5% (29 of 129), older tasks at 14.6% (25 of 171). If anything, *newer* tasks are solved more often. A two-proportion test gives z ≈ 1.8, so the difference isn't significant at 5%, but "no clear correlation" glosses over it.
  - **Synthesis:** the check could only detect contamination if some tasks postdate the model's training data, which the paper doesn't establish. The wiki's [Data contamination](wiki/Data%20contamination.md) page already makes this point.
- **Lite results are dominated by one repository.** Own arithmetic from Table 6 (p. 26): 30 of the 54 resolved Lite tasks (56%) are from Django, which makes up 114 of the 300 tasks. Sympy, the second-largest repository (77 tasks), contributes 8.
- **Ablations are single runs with small gaps.**
  - Six runs of the default configuration span 52–56 tasks (R3).
  - "No demonstration" (49 tasks) and "no search" (~47 tasks) are only 3–5 tasks below that range.
  - The design choices were picked on 37 development tasks, where one task is 2.7 points. There, last-5 beat full history by 1.0 point for GPT-4 Turbo (15.1 vs. 14.1), and Claude 3 Opus tied three ways (Table 5, p. 25).
- **The HumanEvalFix comparison isn't like-for-like.** SWE-agent edits interactively and can run the example tests. The baselines, copied from Yu et al., generate once without execution (Table 2; Appendix B.7). So 87.7 vs. 47.0 for "GPT-4" mixes an agent loop with test feedback and a different GPT-4 version against a single generation.
- **Minor inconsistencies:**
  - §5 gives 88.3% for HumanEvalFix, while the abstract gives 87.7% (Python). The mean of the three languages is 88.4.
  - Table 1's caption calls the Shell-only setting "Basic CLI".
  - Figure 8 shows 8 failure categories while Table 9 defines 9 ("Other" is missing), and the names differ: "Ran Out of Time" vs. "Ran Out of Budget".

## How it relates to RLM (Zhang 2025)

All of the following is **Synthesis** unless a citation is given.

**There's no depth-0 comparison to make.** SWE-agent is a single model in one loop. It has no sub-model calls and no recursion setting, so it has no depth-0 or depth-1 variants. The closest equivalents are:
- **Interface vs. no interface:** SWE-agent's Shell-only baseline (11.0) against the full ACI (18.0). This plays the role "no scaffold design" would, but it ablates the interface, not recursion (Yang 2024, Table 1).
- **SWE-agent as an RLM:** in RLM terms, SWE-agent is roughly a *depth-0 code-environment agent*. The model acts on its environment through code and commands and never calls itself (Zhang 2025, §3.2, p. 5).
- **SWE-agent-style baselines in Zhang's paper:** Zhang et al.'s coding-agent baselines, OpenCode and Claude Code with the input offloaded to a file, are the same family of scaffold. With GPT-5, OpenCode with offloading scores 64.0 on CodeQA, against 58.0 for RLM depth 0 and 62.0 for depth 1. On BrowseComp+ it scores 94.0, above every GPT-5 RLM (88.0–92.0). On OOLONG-Pairs it collapses to 4.8, against 58.0 for RLM depth 1 (Zhang 2025, Table 1, p. 6).

**Where they agree:**
- **What enters the model's window matters more than the model's raw capacity.** SWE-agent shows at most 100 file lines, refuses searches with more than 50 hits, and collapses old observations (Yang 2024, §3, p. 4). An RLM shows the root model only constant-size metadata about the input and about stdout (Zhang 2025, §2, p. 3). Both papers find that showing more hurts:
  - SWE-agent: the whole-file viewer scores 12.7 and full history 15.0, against 18.0 (Yang 2024, Table 3);
  - Zhang et al.: "context rot", where quality falls with prompt length (Zhang 2025, §1, p. 1).
- **The scaffold changes results without changing the model.** SWE-agent's interface moves Lite results about as much as switching models does: 18.0 vs. 11.0 for ACI vs. shell, and 18.0 vs. 13.0 for GPT-4 Turbo vs. Claude 3 Opus (Yang 2024, Table 1; already argued on [Agent-computer interface](wiki/Agent-computer%20interface.md)). An RLM leaves the model unchanged and changes how it is called (Zhang 2025, §2).
- **Only strong models work, and tuning doesn't transfer cleanly.**
  - SWE-agent: open models are "subpar", and the interface tuned for GPT-4 Turbo loses 5 points with Claude 3 Opus on Lite (Yang 2024, §4; Table 1).
  - Zhang et al.: weak coders struggle, and Qwen3-Coder needed an extra warning in its system prompt (Zhang 2025, Appendix B, p. 17; Appendix C.1, p. 18).
- **Costs are long-tailed because of failures.** SWE-agent's failed runs are the long, expensive ones (Yang 2024, §5.2). For RLMs, the median run is cheaper than the base model but the mean is higher because of outlier trajectories (Zhang 2025, Observation 4, p. 7).

**Where they differ:**
- **How expressive the actions should be.** SWE-agent *narrows* the action space: a raw shell is maximally expressive yet worse than a few constrained commands (Yang 2024, Tables 1, 3). RLMs *widen* it: general Python plus model calls from inside loops, so a program can make Ω(|P|) or Ω(|P|²) calls, where P is the input (Zhang 2025, §2, p. 4).
  - These are compatible. SWE-agent's lesson is about *feedback and error recovery*: summarized output and the syntax check. The RLM lesson is about *composition over large inputs*. The wiki already reconciles SWE-agent with CodeAct the same way ([Agent-computer interface](wiki/Agent-computer%20interface.md)).
- **How they handle history.** SWE-agent's collapse of observations older than the last 5 is a form of lossy compaction. Zhang et al. argue that coding and retrieval agents "can only fill up the underlying LLM's context window with snippets before facing compaction", and that compaction is "rarely expressive enough" for tasks needing dense access (Zhang 2025, §1, p. 2).
  - **Hypothesis:** SWE-agent's design fits SWE-bench because a fix usually touches 1–2 files. Resolved patches have a median of 1 file and 1 hunk (Yang 2024, Table 11, p. 36). It would struggle on tasks like OOLONG-Pairs, where the answer depends on nearly every line. Zhang et al.'s offloading coding agents scoring 4.8 on OOLONG-Pairs is consistent with this, but they aren't SWE-agent.
- **What counts as the environment.** In SWE-agent, the repository is an environment the agent navigates and modifies, and success is checked by running tests (Yang 2024, §4). In an RLM, the *prompt itself* is the environment, and the output is a string (Zhang 2025, §1, p. 2).

**Benchmarks:** none are shared.

| | Yang 2024 (SWE-agent) | Zhang 2025 (RLM) |
|---|---|---|
| Benchmarks | SWE-bench (2,294), SWE-bench Lite (300), HumanEvalFix (164 per language) | S-NIAH, BrowseComp+ (150), OOLONG (50), OOLONG-Pairs (20), LongBench-v2 CodeQA, LongCoT-mini |
| Task type | edit a repository; graded by its tests | answer questions over very long input; accuracy or F1 |
| Closest overlap | repository editing | CodeQA: multiple-choice questions about code repositories |
| Models | GPT-4 Turbo, Claude 3 Opus (early 2024) | GPT-5, Qwen3-Coder-480B, GPT-5.2, Qwen3-8B (late 2025–2026) |

Neither paper runs the other's method on its own benchmarks, and their models are about two years apart. Any head-to-head claim would be unverified.

**Open questions:**
- Would SWE-agent-style interface choices (summarized search, a syntax check, a bounded viewer) inside an RLM's REPL reduce the syntax-error propagation Zhang et al. blame for Qwen3-Coder's poor deep-recursion results (Zhang 2025, §5, Figure 4b)?
- Conversely, would programmatic sub-calls help on multi-file SWE-bench tasks, which agents currently rarely solve (Yang 2024, Table 11)?

## Synthesis, hypotheses, open questions

- **Synthesis:** the strongest result is that the **edit command plus its syntax check** carries the interface's advantage. Without `edit`, the remaining ACI components score below a plain shell (R2). The broader claim that every principle matters rests on single-run gaps of 3–5 tasks, against a run-to-run spread of 4 tasks.
- **Synthesis:** the headline ratios (6.7× RAG, +10.7 points, 8–13× cost) each depend on a choice of comparison:
  - the weaker baseline without demonstrations;
  - cost per resolved *run* rather than per solved *task*.

  The robust part is the gap between interactive and non-interactive approaches: even the plain shell agent scores 11.0 against 2.67 for RAG. The wiki's [Agentic RAG](wiki/Agentic%20RAG.md) page already makes this point.
- **Hypothesis:** the pass@6 of 32.67% against a pass@1 of about 18% means selecting among several runs could gain a lot. That links to Alizadeh et al.'s program selection for RLMs, though neither paper tests it on the other's domain.
- **Open question:** do the four ACI principles transfer to stronger 2025–2026 models, or were they compensating for early-2024 models' weaknesses? Examples would be the limit of 50 search hits and the 100-line window.

**Gaps in the vault:** SWE-bench (Jimenez et al.), InterCode (the basis of the Shell-only baseline), HumanEvalFix/OctoPack (Muennighoff et al.) and Yu et al. (the source of the HumanEvalFix baselines) are cited but not ingested.