# Paper PDFs

The PDFs in this folder are third-party copies and are **not committed** (`/raw_papers/*.pdf` in `.gitignore`). Re-download them from arXiv by ID and version. Version and date are read from the arXiv stamp on page 1 of each PDF (checked 2026-10-26).

| File | Title | arXiv ID | Version (date) | Review |
|---|---|---|---|---|
| `90_ReAct_Synergizing_Reasoning_and_Acting_in_Language_Models.pdf` | ReAct: Synergizing Reasoning and Acting in Language Models | 2210.03629 | v3 (10 Mar 2023) | [ReAct.md](../paper_review/ReAct.md) |
| `91_Executable_Code_Actions_Elicit_Better_LLM_Agents.pdf` | Executable Code Actions Elicit Better LLM Agents | 2402.01030 | v4 (7 Jun 2024) | [CodeAct.md](../paper_review/CodeAct.md) |
| `92_SWE-agent_Agent-Computer_Interfaces_Enable_Automated_Software_Engineering.pdf` | SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering | 2405.15793 | v2 (30 May 2024) | [SWE-agent.md](../paper_review/SWE-agent.md) |
| `93_MemGPT_Towards_LLMs_as_Operating_Systems.pdf` | MemGPT: Towards LLMs as Operating Systems | 2310.08560 | v2 (12 Feb 2024) | [MemGPT.md](../paper_review/MemGPT.md) |
| `94_Self-Consistency_Improves_Chain_of_Thought_Reasoning_in_Language_Models.pdf` | Self-Consistency Improves Chain of Thought Reasoning in Language Models | 2203.11171 | v4 (7 Mar 2023) | [Self-Consistency.md](../paper_review/Self-Consistency.md) |
| `95_Tree_of_Thoughts_Deliberate_Problem_Solving_with_Large_Language_Models.pdf` | Tree of Thoughts: Deliberate Problem Solving with Large Language Models | 2305.10601 | v2 (3 Dec 2023) | [Tree_of_Thoughts.md](../paper_review/Tree_of_Thoughts.md) |
| `96_Reflexion_Language_Agents_with_Verbal_Reinforcement_Learning.pdf` | Reflexion: Language Agents with Verbal Reinforcement Learning | 2303.11366 | v4 (10 Oct 2023) | [Reflexion.md](../paper_review/Reflexion.md) |
| `97_Language_Agent_Tree_Search_Unifies_Reasoning_Acting_and_Planning_in_Language_Models.pdf` | Language Agent Tree Search Unifies Reasoning, Acting, and Planning in Language Models | 2310.04406 | v3 (6 Jun 2024) | [Language_Agent_Tree_Search.md](../paper_review/Language_Agent_Tree_Search.md) |
| `98_Recursive_Language_Models_Meet_Uncertainty_The_Surprising_Effectiveness_of_Self-Reflective_Program_Search_for_Long_Context.pdf` | Recursive Language Models Meet Uncertainty: The Surprising Effectiveness of Self-Reflective Program Search for Long Context | 2603.15653 | v1 (7 Mar 2026) | [SRLM.md](../paper_review/SRLM.md) |
| `99_Recursive_Language_Models.pdf` | Recursive Language Models | 2512.24601 | **v3 (11 May 2026)** | [RLM.md](../paper_review/RLM.md) |

**Which RLM version is `99_`.** It is **v3** [Src]: the page-1 stamp reads "arXiv:2512.24601v3 [cs.AI] 11 May 2026", and the text has the markers that `LOG.md:523-527` lists as new in v3: Table 1 rows labelled "RLM (recursion depth=0/1/2)", OpenCode rows, "Compaction agent" in the table, and a Figure 9. The text contains no OOLONG partial-credit rule (the only "0.75" is a cost). The v1 and v2 PDFs are not in this folder; all three versions were parsed in a session scratch folder on 2026-10-22 to compare Table 1 (`LOG.md:523`; `HANDOFF.md` §6).
