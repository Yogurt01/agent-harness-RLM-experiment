# Paper reviews

Twelve reviews of the papers behind the RLM project; the last two (2026-11-05) are full-text readings of the two Gap 1 citation-search entries left unresolved on 2026-10-26 ([docs/reading-list.md](../docs/reading-list.md)). Each review has the same sections: overview, problems with prior approaches, key ideas, main results, limitations, relation to the other papers, and synthesis. Statements carry the labels [Src], [Syn], [Hyp], [OQ], [Unv]. The PDFs are in `raw_papers/` (not committed; see [raw_papers/README.md](../raw_papers/README.md)); the PDFs of the two 2026-11-05 readings are in the project lead's literature vault, not in `raw_papers/`.

| Review | Paper | arXiv (version reviewed) | Relevance to this project |
|---|---|---|---|
| [RLM.md](RLM.md) | Zhang, Kraska, Khattab. *Recursive Language Models* | 2512.24601v3 | The method being reproduced; Table 1, depth definitions, unstated read-budget settings |
| [SRLM.md](SRLM.md) | Alizadeh, Shojaee, Cho, Farajtabar. *Recursive Language Models Meet Uncertainty* | 2603.15653v1 | The conflicting replication; depth-0 disagreement (Gap 1), selection (Gap 2 = C4) |
| [CodeAct.md](CodeAct.md) | Wang et al. *Executable Code Actions Elicit Better LLM Agents* | 2402.01030v4 | Code actions in a REPL; self-debugging (Gap 3 = C7) |
| [SWE-agent.md](SWE-agent.md) | Yang et al. *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering* | 2405.15793v2 | Interface guardrails, observation limits (C7) |
| [ReAct.md](ReAct.md) | Yao et al. *ReAct: Synergizing Reasoning and Acting in Language Models* | 2210.03629v3 | The thought–action–observation loop RLMs build on |
| [MemGPT.md](MemGPT.md) | Packer et al. *MemGPT: Towards LLMs as Operating Systems* | 2310.08560v2 | Context management by paging and summarisation |
| [Self-Consistency.md](Self-Consistency.md) | Wang et al. *Self-Consistency Improves Chain of Thought Reasoning in Language Models* | 2203.11171v4 | Voting over samples; basis of SRLM's selection (C4, C5) |
| [Tree_of_Thoughts.md](Tree_of_Thoughts.md) | Yao et al. *Tree of Thoughts: Deliberate Problem Solving with Large Language Models* | 2305.10601v2 | Search over partial solutions (C8) |
| [Reflexion.md](Reflexion.md) | Shinn et al. *Reflexion: Language Agents with Verbal Reinforcement Learning* | 2303.11366v4 | Sequential retries with outcome feedback |
| [Language_Agent_Tree_Search.md](Language_Agent_Tree_Search.md) | Zhou et al. *Language Agent Tree Search Unifies Reasoning, Acting, and Planning in Language Models* | 2310.04406v3 | MCTS over agent actions; value function ablation (C8) |
| [ABS-RLM.md](ABS-RLM.md) | Tripathi. *Async Budgeted Sandbox Runtime for Recursive Language Models: Improving Reliability, Cost Stability, and Safety* | none (AIAI 2026, IFIP AICT 793; DOI 10.1007/978-3-032-30801-6_3) | Gap 1 citation-search entry: RELATED (borderline PARTIAL); budget caps, async sub-calls and a sandbox in an RLM runtime |
| [Optimal_Context_Stopping.md](Optimal_Context_Stopping.md) | Zhou, Cao, Liu, Zhang. *Optimal Context Stopping for Large Language Models* | none (COLM 2026 ER Workshop; OpenReview UtS1BwTilq) | Gap 1 citation-search entry: RELATED; accuracy vs. context length for single model calls (context saturation) |

## Note on `wiki/` links and "the vault"
The reviews were written against an external note collection (an Obsidian-style "vault" with `wiki/` pages) that is **not part of this repository**. Their 28 links of the form `wiki/<Page>.md`, and phrases such as "the wiki already notes" or "not in the vault", refer to that collection and do not resolve here. The reviews are kept unchanged as written; the statements that matter for this project are restated with local references in [docs/research-gap.md](../docs/research-gap.md).
