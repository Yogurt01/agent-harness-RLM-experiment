## Overview

- **[Src]** "Executable Code Actions Elicit Better LLM Agents" is by Xingyao Wang, Yangyi Chen, Lifan Yuan, Yunzhu Li, Hao Peng and Heng Ji (UIUC), with Yizhe Zhang (Apple). It was first posted to arXiv in February 2024 (arXiv:2402.01030); the vault holds v4 from 7 June 2024, printed as Proceedings of ICML 2024, PMLR 235 (Wang 2024, p. 1).
- **[Src]** The paper proposes four things:
  - **CodeAct:** an agent writes every action as executable Python, run in an interpreter whose output and errors become the next observation;
  - **M³ToolEval:** 82 human-curated tasks that need multiple tools, multiple calls and multiple turns;
  - **CodeActInstruct:** 7,139 multi-turn CodeAct trajectories;
  - **CodeActAgent:** Llama-2-7B and Mistral-7B fine-tuned on CodeActInstruct plus general conversation data (abstract; §2–3).

## Problems with prior approaches (as the authors frame them)

1. **[Src]** Agents usually emit JSON or text in a fixed format, limited by a "constrained action space (e.g., the scope of pre-defined tools)" (abstract, p. 1).
2. **[Src]** They have "restricted flexibility (e.g., inability to compose multiple tools)" (abstract, p. 1).
3. **[Src]** JSON and text formats need curated data, hand-built tools, rerouted feedback, and extra work to express control flow (Table 1, p. 3).
4. **[Src]** Earlier code-generating agents "rely on pre-specified control primitives and hand-engineered prompts" and "struggle to dynamically adjust or emit actions based on new environmental observation" (§1, p. 1; App. A, pp. 14–15).
5. **[Src]** No existing tool-use benchmark combines composing multiple tools with support for several action formats (§2.3, p. 4; Table A.7, p. 14).
6. **[Src]** Open models lag far behind closed models at zero-shot tool use (§2.3, p. 5).

## Key ideas

a. **[Src]** **Code as the single action space,** wrapped in `<execute>` tags. Outputs and tracebacks are the observation, and messages to the user stay in natural language (§2.1, p. 3; Figure 2).

b. **[Src]** **Multi-turn revision:** code is run across turns, so the agent can "dynamically revise prior actions or emit new actions upon new observations" (abstract).

c. **[Src]** **Control and data flow inside one action** let a single action compose many tool calls (§1, p. 2; Figure 1).

d. **[Src]** **Existing libraries become tools,** e.g. pandas, scikit-learn, matplotlib (§2.4, p. 5; Figure 3).

e. **[Src]** **Interpreter errors give the agent feedback for self-debugging** (§2.4, p. 5).

f. **[Src]** **The familiarity hypothesis:** models have seen a lot of code in pre-training, so single-call tests are used to isolate format familiarity from composition (§2.2, pp. 3–4).

g. **[Src]** **Training data that favors recovery from errors, mixed with general chat** to keep general ability (§3.1, pp. 6–7; App. G.2).

## Main results

**R1. Single tool calls, API-Bank level 1, 17 models** (Wang 2024, Table 2, p. 5). Correctness (%):

| Group | Code best | JSON best | Text best |
|---|---|---|---|
| Open models (8) | 4 | 0 | 4 |
| Closed models (9) | 4 | 5 | 0 |
| Overall | 8 | 5 | 4 |

- **[Src]** GPT-4-class models do better with JSON: gpt-4-1106-preview 82.7 JSON vs. 76.7 code; gpt-4-0613 82.0 vs. 75.4; gpt-3.5-turbo-1106 78.4 vs. 75.4.
- **[Src]** The authors read JSON's strength in closed models as a sign of "targeted fine-tuning toward their JSON capabilities" (p. 4). That's their interpretation, not a test.

**R2. Multi-tool tasks, M³ToolEval** (Wang 2024, Table 3, p. 5). Success (%) and average turns, selected rows:

| Model | Code | JSON | Text | Turns: code / JSON / text |
|---|---|---|---|---|
| gpt-4-1106-preview | **74.4** | 52.4 | 53.7 | 5.5 / 7.6 / 7.7 |
| gpt-4-0613 | **67.1** | 56.1 | 45.1 | 6.6 / 7.6 / 8.0 |
| claude-2 | **54.9** | 39.0 | 29.3 | 7.2 / 8.3 / 8.5 |
| gpt-3.5-turbo-0613 | **51.2** | 26.8 | 20.7 | 7.0 / 8.8 / 9.2 |
| Llama-2-70b-chat | **11.0** | 3.7 | 3.7 | 9.1 / 9.8 / 9.8 |
| lemur-70b-chat-v1 | 13.4 | **15.9** | 12.2 | 9.1 / 9.3 / 9.4 |
| Mistral-7B-Instruct-v0.1 | 0.0 | **3.7** | 1.2 | 10.0 / 9.8 / 9.9 |

- **[Src]** Code has the highest success rate for 12 of 17 models and the fewest turns for 12 of 17. The best open model reaches 13.4%, the best closed model 74.4% (p. 5).

**R3. CodeActAgent** (Wang 2024, Table 5, p. 8), 7B models:

| Model | MINT ID | MINT OD | M³ToolEval | MiniWob++ | SciWorld | MMLU | HumanEval | GSM8K | MT-Bench | Overall |
|---|---|---|---|---|---|---|---|---|---|---|
| Llama-2 Chat | 3.2 | 11.0 | 0.0 | 0.0 | 5.9 | 48.0 | 13.9 | 27.7 | 6.3 | 21.1 |
| FireAct | 0.0 | 0.3 | 0.0 | 0.0 | 6.8 | 44.1 | 3.5 | 12.4 | 4.5 | 14.0 |
| AgentLM | 8.7 | 6.1 | 0.0 | 28.9 | 13.7 | 48.7 | 15.4 | 24.6 | 6.1 | 24.8 |
| CodeActAgent (Llama-2) | 51.3 | 20.4 | 0.0 | 25.5 | 17.6 | 50.6 | 18.1 | 38.3 | 7.5 | 30.7 |
| Mistral Base | – | – | – | – | – | 60.1 | 30.5 | 52.1 | – | – |
| Mistral Instruct | 18.8 | 9.7 | 0.0 | 0.5 | 4.0 | 53.8 | 29.3 | 43.3 | 6.4 | 25.6 |
| CodeActAgent (Mistral) | 57.4 | 32.4 | 12.2 | 46.2 | 15.9 | 59.1 | 34.7 | 58.0 | 8.2 | 42.5 |
| gpt-3.5-turbo-0613 | 33.9 | 38.2 | 51.2 | 66.7 | 21.2 | 70.0 | 48.1 | 57.1 | 7.9 | 54.0 |
| gpt-4-0613 | 68.6 | 70.2 | 67.1 | 69.4 | 36.4 | 86.4 | 67.0 | 87.1 | 9.0 | 71.7 |

- **[Src]** "Overall" excludes in-domain tasks and rescales MT-Bench (caption). Own arithmetic reproduces CodeActAgent (Mistral)'s 42.5 as the mean of the eight out-of-domain columns, with MT-Bench × 10.
- **[Src]** The authors claim:
  - both CodeActAgents beat all open models on MINT, in and out of domain;
  - CodeActAgent (Mistral) is comparable to 70B models on M³ToolEval;
  - CodeActAgent (Llama-2) is "comparable" to AgentLM on text actions;
  - general ability is kept, except a slight MMLU drop for Mistral (p. 8).

**R4. Ablation of the training mixture** (Wang 2024, Table A.8, p. 14). "Overall" here is a 7-column out-of-domain average, with no M³ToolEval column:

| Variant | MINT ID | MINT OD | MiniWob++ | SciWorld | MMLU | GSM8K | Overall |
|---|---|---|---|---|---|---|---|
| CodeActAgent (Llama-2) | 51.3 | 20.4 | 25.5 | 17.6 | 50.6 | 38.3 | 35.1 |
| without CodeActInstruct | 17.0 | 15.5 | **36.4** | 16.9 | 49.5 | 36.0 | 34.5 |
| without general conversations | 29.2 | 15.9 | 0.0 | 17.1 | 46.4 | 20.6 | 22.9 |
| CodeActAgent (Mistral) | 57.4 | 32.4 | 46.2 | 15.9 | 59.1 | 58.0 | 46.8 |
| without CodeActInstruct | 32.9 | 23.0 | **47.8** | **17.0** | **59.9** | **59.5** | 46.2 |
| without general conversations | 50.5 | 13.9 | 0.0 | 11.0 | 52.4 | 26.8 | 22.6 |

**[Src]** All values checked against the p. 14 image.

**R5. Training data** (Wang 2024, Table 4, p. 7; App. G.2). **[Src]**
- 7,139 trajectories (10.58M tokens) from HotpotQA, MATH, APPS, WikiTableQuestions and ALFWorld.
- Generated by gpt-3.5-turbo, claude-1-instant and claude-2, with gpt-4-0613 for problems none of those solved.
- The filters keep 6,728 of 6,985 and 411 of 413 trajectories.

## Limitations

**How the action formats are matched:**
- **[Src]** All three formats get the same prompt template:
  - the same tool definitions;
  - the same optional "Thought: … Action: …" line;
  - zero-shot, with no demonstrations;
  - a 10-turn cap.

  Only the formatting instruction differs (App. F, pp. 16–17; §2.3, p. 4).
- **[Src]** **The JSON and text instructions say "You can only invoke one tool at a time"** (App. F.4–F.5, p. 17). The code instruction says "You may use for-loops, if-statements, and other Python constructs" and "print the final answer" (F.3).
- **[Syn]** So M³ToolEval compares *one call per turn* with *many calls per turn*, within a 10-turn budget. That's by design: composition is the claim. But it means the format and the per-turn call limit can't be separated.
- **[Syn]** Code actions also get general-purpose computation for free: Python arithmetic, string handling and printing. JSON and text must route any computation through a provided tool. The web-browsing domain's toolset, for example, includes a `calculator` tool (F.1).
- **[OQ]** How much of the code advantage is tool *composition*, and how much is free computation outside the tools? The paper doesn't separate them.
- **[Src]** Success can come from retrying after feedback. Within each turn the model can "propose an answer to be verified by an exact match", and the episode ends at a correct answer or after 10 turns (§2.3, p. 4). Wrong answers get "Your answer is incorrect. Please try again" (App. H example, p. 25).
- **[Hyp]** That retry loop may favor code twice. Code finishes tool use in fewer turns, which leaves more of the 10 turns for guessing the answer. And average turns are computed over all instances, while successful episodes stop early. The size of this effect isn't measured.

**Single-call vs. multi-tool results, and the abstract:**
- **[Src]** Table 2 is single calls (API-Bank); Table 3 is multi-tool (M³ToolEval).
- **[Src]** The abstract says that analysing "17 LLMs on API-Bank and a newly curated benchmark shows that CodeAct outperforms widely used alternatives (up to 20% higher success rate)" (p. 1).
- **[Syn]** That mixes the two. On API-Bank, code is best for only 8 of 17 models, and JSON wins for the strongest closed models. The "up to 20%" belongs to M³ToolEval, where it's actually understated: own arithmetic gives 24.4 points for gpt-3.5-turbo-0613 (51.2 vs. 26.8).
- **[Syn]** "12 of 17" counts ties (Table 3's own frequency row counts them for every format). Code is *strictly* best for 10 of 17:
  - 3 of 8 open models (CodeLlama-7B, CodeLlama-34B, Llama-2-70B);
  - 7 of 9 closed models.

  CodeLlama-13B ties at 4.9 in all three formats, and Llama-2-13B ties at 0.0.
- **[Src]** The turns claim: "2.1 fewer interaction turns" than text (p. 5). Table 3 gives 5.5 vs. 7.7, which is 2.2 fewer; the 2.1 matches JSON (7.6). This was already on the source page.

**Evaluation sizes and runs:**
- **[Src]** M³ToolEval has 82 tasks (§2.3), so **one task = 1.22 points** (own arithmetic). Among open models, differences between formats are 0–3 tasks.
- **[Syn]** The API-Bank level-1 instance count isn't stated anywhere in the captured text (own search).
- **[Src]** No repeated runs, seeds or variance are reported in Tables 2, 3, 5 or A.8.
- **[Src]** MINT uses k = 5 turns (p. 8). *Unverified:* MINT's own feedback protocol, since MINT isn't in the vault.

**Re-run vs. copied baselines:**
- **[Syn]** Tables 2 and 3 come from the authors' own runs, because M³ToolEval is new and API-Bank is repurposed with three formats (§2.2–2.3).
- **[OQ]** Table 5 doesn't say where each number comes from. In particular, it doesn't say whether the base models' general-task scores (Llama2 Base, Mistral Base) or the closed models' MINT scores were re-run or copied from model reports and the MINT paper.
- **[Syn]** **Some baselines were trained for a different action format.** AgentLM and FireAct were tuned on text actions but are evaluated with code actions on MINT and M³ToolEval (§3.1, p. 7; Table 5 headers). Their near-zero code-action scores (0.0–8.7) partly reflect that mismatch.
- **[Src]** The "24% and 119%" improvements over AgentInstruct and FireAct (§3.1, p. 7) are ratios of Table 5's Overall averages (30.7/24.8, 30.7/14.0; own arithmetic). Half of that average is general tasks, on which FireAct is very weak (HumanEval 3.5, GSM8K 12.4).

**Training-data overlap, mixture and ablation:**
- **[Src]** CodeActInstruct overlaps MINT in domain: MINT includes ALFWorld and MATH, which is why MINT is reported in-domain and out-of-domain (p. 8).
- **[Src]** The mixture: CodeActInstruct is 7,139 trajectories (10.58M tokens) against 69,230 general conversations (55.1M tokens) (Table 4). Own arithmetic: 9% of instances and 16% of tokens are CodeActInstruct.
- **[Syn]** **What the ablation shows** (Table A.8):
  - **CodeActInstruct mainly raises MINT,** the code-action benchmark (+34.3 and +24.5 in-domain).
  - **On the 7-column Overall it adds only 0.6 points for both backbones** (35.1 vs. 34.5; 46.8 vs. 46.2).
  - **Text-action transfer comes from the general data:** without CodeActInstruct, MiniWob++ is *higher* (36.4 vs. 25.5; 47.8 vs. 46.2). Without the general data, MiniWob++ falls to 0.0.
  - **Mistral's general scores are slightly higher without CodeActInstruct:** MMLU 59.9, GSM8K 59.5, MT-Bench 8.3 (Table A.8).
  - **General data also matters in-domain:** removing it drops MINT in-domain from 51.3 to 29.2 (Llama-2) and from 57.4 to 50.5 (Mistral).
- **[Syn]** So the paper's summary, "Both CodeActInstruct and general conversations contribute to agent tasks" (p. 8), is accurate only for code-action tasks. For text actions and general tasks, the general data does the work.
- **[OQ]** How much of Mistral's 12.2 on M³ToolEval comes from CodeActInstruct? Table A.8 has no M³ToolEval column.

**Model sizes, open vs. closed:**
- **[Src]** The findings differ by group:
  - single calls: code helps open models, JSON wins for strong closed ones (Table 2);
  - multi-tool: code wins mostly for closed models, and most open 7–34B models score under 5% in every format (Table 3).
- **[Syn]** Mistral-7B-Instruct, the base of the stronger CodeActAgent, scores **0.0 with code** and 3.7 with JSON on M³ToolEval (Table 3). Its zero-shot code-action ability was the weakest of the three formats before fine-tuning.
- **[Src]** CodeActAgent is 7B only. The Llama-2 variant gets 0.0 on M³ToolEval, which the authors can't explain and attribute, as a hypothesis, to pre-training artifacts or a weaker backbone (App. H).

## How it relates to the papers already ingested

All the papers you listed are in the vault.

**ReAct.**
- **[Syn]** CodeAct keeps ReAct's loop: optional thought → action → observation. Its M³ToolEval prompt literally offers "Thought: … Action: … End Action" (App. F).
- **[Syn]** It changes the action language: Python instead of bracketed commands. One action can make many calls, and the interpreter adds free computation plus error messages as observations.
- **[Src]** CodeAct cites ReAct only as an example of text actions (§1, p. 1), and reuses ReAct's HotpotQA and ALFWorld environments with Python-function tools (§3.1).
- **[Syn]** Its "Text" baseline is zero-shot with "one tool at a time", not ReAct's few-shot human trajectories. So the paper doesn't measure CodeAct against ReAct as published. This was already noted on the [CodeAct](wiki/CodeAct.md) page.

**SWE-agent** ([Agent-computer interface](wiki/Agent-computer%20interface.md)).
- **[Syn]** The two point in opposite directions on expressiveness:
  - SWE-agent *narrows* a raw shell into a few commands with guardrails, and a raw shell does worse (11.0 vs. 18.0; Yang 2024, Table 1);
  - CodeAct *widens* tool calls into general Python.
- **[Syn]** On feedback and errors:
  - SWE-agent **prevents** errors (a syntax check rejects bad edits, search refuses over-broad queries) and **shapes** feedback (summaries, collapsed history);
  - CodeAct **exposes** raw tracebacks and relies on the model to self-debug, with training data filtered toward error-then-fix trajectories (App. G.2).
- **[Syn]** That's compatible with the wiki's reading: CodeAct's gains are on composition, SWE-agent's on reliable editing, and both rely on concise feedback.
- **[Hyp]** A SWE-agent-style syntax check on CodeAct actions could cut the failed turns that eat into the 10-turn budget. Untested.

**Reflexion, ToT and LATS.**
- **[Syn]** **Reflexion:** CodeAct self-debugs *within* an episode from interpreter errors. Reflexion carries lessons *across* episodes from an outcome signal. Reflexion's programming actor writes whole solutions tested by self-written unit tests (Shinn 2023, §4.3). A CodeAct actor inside Reflexion would add step-level interpreter feedback. **[OQ]** Untested in the vault.
- **[Syn]** **ToT:** nodes are text thoughts judged by the model. With CodeAct actions, nodes would be interpreter states, and some branches could be pruned by execution errors rather than by self-evaluation. **[OQ]** Untested in the vault.
- **[Syn]** **LATS:** on programming, each LATS action is a whole solution scored by self-written tests (Zhou 2023, §5.2), not a step in an interpreter session. LATS reverts by copying text history (§3.2), and a persistent interpreter would need resetting or snapshotting. **[OQ]** Tree search over stateful code actions is untested. This is already on the CodeAct and LATS pages.

**Self-Consistency.**
- **[Syn]** M³ToolEval answers have a fixed format (e.g. "xx.xx", App. F), so self-consistency would apply cleanly to the *final answers* of several CodeAct trajectories, at k times the cost.
- **[Syn]** But the benchmark already lets the agent retry against an exact-match checker within 10 turns, which is a stronger signal than voting. Comparing voting with the paper's numbers would mix the two.
- **[OQ]** Voting over code actions, or over intermediate results, isn't tested in the vault.

**RLM and SRLM.**
- **[Syn]** An RLM is a CodeAct-style loop with two changes:
  - the input is a REPL variable instead of being in the context;
  - the model itself is callable from code (`llm_query`), so a loop can make one call per chunk.

  Zhang 2025's "CodeAct + sub-calls" baseline has the second but not the first (Zhang 2025, §3.2).
- **[Src]** In Zhang's Table 1 with GPT-5 on OOLONG-Pairs: CodeAct + sub-calls 28.4, RLM depth 0 (no sub-calls, input offloaded) 43.9, RLM depth 1 58.0.
- **[Syn]** So on that task, offloading the input without sub-calls beats sub-calls without offloading. Where the input lives matters at least as much as the call primitive. The wiki states the general contrast but not this comparison.
- **[Syn]** SRLM samples complete programs independently and selects among them (Alizadeh 2026, §2.2). CodeAct instead refines one trajectory across turns using interpreter feedback. Neither the SRLM paper nor CodeAct combines the two, e.g. by self-debugging each sampled program before voting. **[OQ]** Untested.

## Synthesis, hypotheses, open questions

- **[Syn]** The strongest evidence is multi-tool success for strong closed models: +11 to +24 points on M³ToolEval. But the comparison bundles code with "many calls and free computation per turn" against "one tool at a time", under a 10-turn cap with answer retries.
- **[Syn]** The familiarity claim is mixed: JSON wins single calls for GPT-4-class models.
- **[Syn]** The training story is narrower than the summary suggests. CodeActInstruct lifts code-action tasks, while text-action transfer and general ability come from the general data. The Overall gain from CodeActInstruct is 0.6 points.
- **[Hyp]** Part of the M³ToolEval gap reflects the per-turn call limit and the leftover turns code leaves for retrying answers, rather than the code format itself.
- **[OQ]** Does code still win against a JSON or text format allowed several calls per turn, or with arithmetic tools matched to Python's built-ins?

**Gaps in the vault:** MINT, API-Bank, AgentTuning/AgentLM, FireAct, TaskWeaver and Voyager are cited but not ingested.