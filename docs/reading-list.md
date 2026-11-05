# Reading list

**As of 2026-10-26** (the two unresolved citation-search entries resolved 2026-11-05). Status: **read** = reviewed or summarised in this repository (location given); **partly read** = only parts opened; **to read** = not yet opened. Priority for the Gap 1 question: **H** high, **M** medium, **L** low. Sources are those named in [additional-information.md](additional-information.md), [research-gap.md](research-gap.md) and the paper reviews.

## Core papers
| Source | Priority | Status | Where |
|---|---|---|---|
| Zhang, Kraska, Khattab. *Recursive Language Models*. arXiv:2512.24601 (v1 2025-12-31, v2 2026-01-28, v3 2026-05-11). Preprint | H | read (v3 reviewed; v1–v3 compared for Table 1 and the depth-0 prompt) | [paper_review/RLM.md](../paper_review/RLM.md); `LOG.md:523-527` |
| Alizadeh, Shojaee, Cho, Farajtabar. *Recursive Language Models Meet Uncertainty* (SRLM). arXiv:2603.15653v1. Preprint | H | read (v1) | [paper_review/SRLM.md](../paper_review/SRLM.md) |
| Any later version of arXiv:2603.15653 | H | to read (not checked) | – |
| Bertsch et al. 2025. *Oolong* (benchmark). arXiv:2511.02817 (as cited in `HANDOFF.md` §8) | H | to read (scoring protocol and splits at first hand) | – |
| Papers citing arXiv:2512.24601 (RLM follow-ups and replications) | H | **done (2026-10-26):** citation search by the project lead (Google Scholar, Semantic Scholar, web queries); see "Gap 1 citation search" below | [roadmap.md](roadmap.md) R1 |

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

## Gap 1 citation search (2026-10-26) — verdict: Partial overlap found
The only PARTIAL entry is SRLM, the paper that motivated Gap 1; no new overlap was found.
Unresolved, possible PARTIAL (2):
- Tripathi 2026, "Async Budgeted Sandbox Runtime for Recursive Language Models: Improving Reliability,
  Cost Stability, and Safety" (AIAI 2026, IFIP AICT 793, DOI 10.1007/978-3-032-30801-6_3) — token/cost budget
  enforcement in an RLM runtime; depths and Δ unknown. Full text not accessible as of 2026-10-26; to be read later.
- "Optimal Context Stopping for Large Language Models" (OpenReview UtS1BwTilq; abstract copied from Google Scholar
  by the project lead) — varies how much context is read (context saturation); full text must show whether
  observation/context budgets are varied inside agent or REPL loops (→ PARTIAL) or only for plain inputs (→ RELATED).

**Resolved 2026-11-05** (both read in full by the project lead from the literature vault; reviews in `paper_review/`); neither pre-empts Gap 1:
- Tripathi 2026 — **RELATED (borderline PARTIAL)**: only the dollar budget is varied, always with sub-calls on and with no depth-0 variant, so no Δ is reported; no prompt or step-cap variant is reported, and truncation of REPL output is not described in the paper. Borderline: PARTIAL only if a cost cap that ends runs early is read as an iteration cap ([ABS-RLM.md](../paper_review/ABS-RLM.md), "g. Re-checking the PARTIAL verdict"). Read 2026-11-05.
- Zhou et al. 2026, *Optimal Context Stopping for Large Language Models* (COLM 2026 ER Workshop; OpenReview UtS1BwTilq) — **RELATED**: context length is varied only for single model calls; no REPL or agent loop, no sub-calls or depth comparison, no per-turn read limit ([Optimal_Context_Stopping.md](../paper_review/Optimal_Context_Stopping.md), "f. Is RELATED still right?"). Read 2026-11-05.

Sources: Semantic Scholar citers of 2512.24601 (101 unique) and of 2603.15653 (+2 not in that list);
Google Scholar 'Cited by': 140 of 146 listed citations collected and screened (58 title-only; 6 not retrievable;
line 140 a malformed record, excluded); 4 WebSearch queries. 180 unique papers: 0 PRE-EMPTS, 1 PARTIAL,
2 unresolved, 177 RELATED (25 tabulated, 152 cite-only); 22 irrelevant query hits.
Both citation lists were incomplete: Roy et al. 2026 (arXiv:2603.20105) and Sandlund 2026 (arXiv:2610.02404)
appeared only among SRLM's Semantic Scholar citers; Lumer et al. 2026 (arXiv:2606.13643) was missing from
Semantic Scholar; Mayumu et al. 2026 (arXiv:2603.24224) was found only by web query.
Absence of evidence is not novelty.

**Labels in the list below, counted entry by entry on 2026-11-05:** PRE-EMPTS 0; PARTIAL 1 (SRLM); RELATED 13 papers (including Tripathi 2026, borderline PARTIAL, and Zhou et al. 2026, both resolved on 2026-11-05; 2 others are marked borderline); unresolved 0. The "abstract or summary only" line lists 13 entries (14 arXiv IDs; Yang et al. has two) without a label, and Lindenbauer et al. is outside the citation window. The 152 cite-only papers are not listed, so the 180-paper totals above (2026-10-26) are not recounted here.

- [must read · ingested] Alizadeh et al. 2026, "Recursive Language Models Meet Uncertainty" (arXiv:2603.15653) — PARTIAL: depth 0 vs 1 re-run, setup fixed (§3.3, Table 1, Fig. 2).
- [must read · read 2026-11-05] Tripathi 2026 (see above) — RELATED (borderline PARTIAL): only the dollar budget varied, sub-calls always on, no depth-0 variant and no Δ; no prompt or step-cap variant reported; REPL-output truncation not described ([ABS-RLM.md](../paper_review/ABS-RLM.md)).
- [must read · read 2026-11-05] Zhou et al. 2026, "Optimal Context Stopping for Large Language Models" (COLM 2026 ER Workshop; OpenReview UtS1BwTilq) — RELATED: single model calls only; no REPL or agent loop, no sub-calls or depth comparison, no per-turn read limit ([Optimal_Context_Stopping.md](../paper_review/Optimal_Context_Stopping.md)).
- [should read · not ingested] Wang 2026, "Think, But Don't Overthink: Reproducing Recursive Language Models" (arXiv:2603.02615) — RELATED: depth 1 vs 2; settings unreported.
- [should read · not ingested] Roy et al. 2026, "The Y-Combinator for LLMs" (arXiv:2603.20105) — RELATED: Normal RLM re-run with original prompts; no truncation/cap/prompt ablation (incl. App. C–D).
- [should read · not ingested] Cao et al. 2026, "Coding Agents are Effective Long-Context Processors" (arXiv:2603.20432) — RELATED: RLM "exact setting", depth unstated.
- [should read · not ingested] Bluestein et al. 2025, "Towards More Efficient Long-Context Handling: Smarter Partitioning, Retrieval, and Execution in Recursive Language Models" (draft) — RELATED: partitioning/retrieval/execution varied; budget question planned, not reported.
- [optional · not ingested] Lumer et al. 2026, "Recursive Agent Harnesses" (arXiv:2606.13643) — RELATED: RLM baseline copied from Cao et al.
- [optional · not ingested] Zhang et al. 2026, "Masking Stale Observations Helps Search Agents — Until It Doesn't" (arXiv:2606.00408) — RELATED (borderline): masking on/off in search agents; window and caps fixed.
- [optional · not ingested] Jia et al. 2026, "Compressing Code Context for LLM-based Issue Resolution" (arXiv:2603.28119) — RELATED (borderline): input-context compression in Agentless.
- [optional · not ingested] Lin et al. 2026, "Context as an Environment" (arXiv:2608.21690); Pham et al. 2026, "LongHarness Bench" (arXiv:2609.38137); Sandlund 2026, "Trained Agentic Context Management" (arXiv:2610.02404); Manz et al. 2026, "Beyond the Shell" — RELATED.
- [optional · abstract or summary only] Manzari et al. 2026, "Recursive Vision Language Models for General Symbolic Reasoning" (arXiv:2608.01534); Zumarraga et al. 2026, "TimeRLM" (arXiv:2608.03391); Intini et al. 2026, "Long-form Video-to-Text Summarization using Recursive Language Models" (arXiv:2610.26431); Zhao et al. 2026, "LACUNA: Safe Agents as Recursive Program Holes" (arXiv:2605.28617); Mayumu et al. 2026, "RVLM: Recursive Vision-Language Models with Adaptive Depth" (arXiv:2603.24224); Yang et al. 2026 (arXiv:2603.02112, 2609.20831); Singhal et al. 2026, "No More Free Lunch" (arXiv:2609.29245); Rauf et al. 2026, "HPP: Hierarchical Programmatic Probing for Long Video Understanding" (arXiv:2606.21734); "RLM-on-KG" (arXiv:2604.17056); "C-RLM" (medRxiv); "Recursive Reasoning in Language Models: From Long Context to a Discovery Paradigm"; "HARLM" (design study, no experiments); "E-RLM: Environment Recursive Language Models" (formal runtime model, no experiments; abstract copied from Google Scholar by the project lead).
- [outside window · should read] Lindenbauer et al. 2025, "The Complexity Trap" (arXiv:2508.21433) — observation masking in code agents.
Unverified: full text of "E-RLM" (Tripathi 2026 and "Optimal Context Stopping" read in full on 2026-11-05); 58 title-only GS entries; trajectory tails of 2608.21690 App. D.4 and 2606.00408 App. H.5; DISCO not found; GS duplicates 70/52 and 92/16 assumed.
