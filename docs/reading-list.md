# Reading list

**As of 2026-10-26.** Status: **read** = reviewed or summarised in this repository (location given); **partly read** = only parts opened; **to read** = not yet opened. Priority for the Gap 1 question: **H** high, **M** medium, **L** low. Sources are those named in [additional-information.md](additional-information.md), [research-gap.md](research-gap.md) and the paper reviews.

## Core papers
| Source | Priority | Status | Where |
|---|---|---|---|
| Zhang, Kraska, Khattab. *Recursive Language Models*. arXiv:2512.24601 (v1 2025-12-31, v2 2026-01-28, v3 2026-05-11). Preprint | H | read (v3 reviewed; v1–v3 compared for Table 1 and the depth-0 prompt) | [paper_review/RLM.md](../paper_review/RLM.md); `LOG.md:523-527` |
| Alizadeh, Shojaee, Cho, Farajtabar. *Recursive Language Models Meet Uncertainty* (SRLM). arXiv:2603.15653v1. Preprint | H | read (v1) | [paper_review/SRLM.md](../paper_review/SRLM.md) |
| Any later version of arXiv:2603.15653 | H | to read (not checked) | – |
| Bertsch et al. 2025. *Oolong* (benchmark). arXiv:2511.02817 (as cited in `HANDOFF.md` §8) | H | to read (scoring protocol and splits at first hand) | – |
| Papers citing arXiv:2512.24601 (RLM follow-ups and replications) | H | to read: **citation search pending** (project lead, Google Scholar) | [roadmap.md](roadmap.md) R1 |

## Implementations and non-peer-reviewed sources
| Source | Priority | Status | Where |
|---|---|---|---|
| `alexzhang13/rlm` repository (library), full history to d04208a | H | read (defaults, prompts, batching code, issues and PRs) | `LOG.md:377-388, 519-521, 553-556` |
| `alexzhang13/rlm-minimal` repository, to 973f8d4 | H | read | `LOG.md:451-467` |
| Müller, S. (2026). *Recursive Language Models: the paradigm of 2026*. Prime Intellect blog. https://primeintellect.ai/blog/rlm. Not peer-reviewed | H | read (numbers only in charts, unverified) | `additional-information.md` Source 1 |
| PrimeIntellect-ai/verifiers, branch `sebastian/experiment/rlm`, `verifiers/envs/experimental/rlm_env.py` (RLMEnv) | M | to read (`main` path returned 404) | `additional-information.md:19, 114` |
| Cornjebus (author not named). *Deterministic Aggregation vs. Recursive Language Models*. https://github.com/Cornjebus/rlm-replication-study. Unreviewed | M | read (README, run script, results JSON) | `additional-information.md` Source 2 |
| Lindenbauer, Slinko, Felder, Bogomolov, Zharov (2025). *The Complexity Trap*. arXiv:2508.21433v3. Workshop paper (DL4C @ NeurIPS 2025, per arXiv comments) | M | partly read (Figure 5a numbers and the last ~35K characters, part of App. E, not read) | `additional-information.md` Source 3 |

## Reviewed background papers (all read; reviews in `paper_review/`)
| Paper | arXiv | Priority for Gap 1 | Review |
|---|---|---|---|
| ReAct (Yao et al.) | 2210.03629v3 | L | [ReAct.md](../paper_review/ReAct.md) |
| CodeAct (Wang et al.) | 2402.01030v4 | M (code actions; self-debugging for C7) | [CodeAct.md](../paper_review/CodeAct.md) |
| SWE-agent (Yang et al.) | 2405.15793v2 | M (interface guardrails for C7) | [SWE-agent.md](../paper_review/SWE-agent.md) |
| MemGPT (Packer et al.) | 2310.08560v2 | L | [MemGPT.md](../paper_review/MemGPT.md) |
| Self-Consistency (Wang et al.) | 2203.11171v4 | M (C4, C5) | [Self-Consistency.md](../paper_review/Self-Consistency.md) |
| Tree of Thoughts (Yao et al.) | 2305.10601v2 | L (C8) | [Tree_of_Thoughts.md](../paper_review/Tree_of_Thoughts.md) |
| Reflexion (Shinn et al.) | 2303.11366v4 | L | [Reflexion.md](../paper_review/Reflexion.md) |
| Language Agent Tree Search (Zhou et al.) | 2310.04406v3 | L (C8) | [Language_Agent_Tree_Search.md](../paper_review/Language_Agent_Tree_Search.md) |

## Cited but not yet read
| Source | Why | Priority | Status |
|---|---|---|---|
| Hong et al. 2025 (context rot) | cited by Zhang §1 as motivation | M | to read |
| Context Folding (Sun et al. 2025), THREAD, ReDel, DisCIPL, AgentFold | related decomposition systems in Zhang §6 | M | to read |
| Huang et al. 2024 (can language models self-correct?) | relevant to guardrails and self-debugging (C7) | M | to read |
| Xiong et al. (verbalized confidence; SRLM ref. [68]) and SRLM refs. [13], [44] (trace length as an uncertainty signal) | needed to judge SRLM's selection signals (C4) | L | to read |
| Snell et al. (inference-time scaling) | voting plateaus (C4) | L | to read |
