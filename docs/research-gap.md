# Research gaps in Recursive Language Models

**Status (2026-11-26):** partly superseded; see [results/method-phase-summary.md](../results/method-phase-summary.md) and [docs/method-prior-work.md](method-prior-work.md).

**Status:** revised 2026-10-26. The original analysis (selection of C1, written before the Kaggle runs) is preserved verbatim in the first commit of this repository; this version corrects it against the runs v1–v4 and replay R1 and removes links to an external note collection that is not part of the repository.

**Labels.** [Src] supported by a source, with a locator; [Syn] synthesis across sources; [Hyp] hypothesis; [OQ] open question; [Unv] unverified.

**Gap numbering.** Candidate gaps are numbered C1–C8 below. The mentor report and the lab log use a second numbering: **Gap 1 = C1, Gap 2 = C4, Gap 3 = C7** (see [glossary.md](glossary.md)).

**Short citations.** Zhang 2025 = Zhang, Kraska, Khattab, *Recursive Language Models*, arXiv:2512.24601 (v1 2025-12-31, v2 2026-01-28, v3 2026-05-11); Alizadeh 2026 = Alizadeh, Shojaee, Cho, Farajtabar, *Recursive Language Models Meet Uncertainty* (SRLM), arXiv:2603.15653v1. Page and section locators refer to Zhang v3 unless stated. Reviews: [paper_review/RLM.md](../paper_review/RLM.md), [paper_review/SRLM.md](../paper_review/SRLM.md). Project record: [LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md), [additional-information.md](additional-information.md). Results: [results/README.md](../results/README.md).

## 1. What changed since the original analysis

| Change | Effect on the gaps | Label and locator |
|---|---|---|
| The depth-0 prompt ("RLM with REPL (no sub-calls)", no `llm_query`) is printed in all three versions of Zhang 2025 (v1 p. 26, v2 p. 17, v3 p. 19) | The depth-0 prompt is documented for Zhang; it is still not published for Alizadeh's "no sub-calls" variant | [Src] `additional-information.md:10`; `LOG.md:392` |
| No version of Zhang 2025 states the truncation length, the root-iteration cap or the temperature behind Table 1 | The read budget of Table 1 remains undocumented | [Src] `additional-information.md:11`; `LOG.md:391` |
| The public `rlm` library defaults are recoverable from code: `max_iterations = 30` and a 20,000-character head-only stdout cut, both set on 2025-12-26 and unchanged at every paper date | The read budget is recoverable *if* a paper used the library defaults; neither paper says it did | [Src] `LOG.md:377-388`; `additional-information.md:14` |
| `rlm-minimal` cuts stdout at 100,000 characters with a 20-iteration default cap; Zhang v2/v3 §2 describe "constant-size metadata (short prefix and length)"; neither public implementation does that | Three incompatible candidates for Zhang's read budget | [Src] `LOG.md:451-467` |
| Prime Intellect's RLM environment shows 8,192 characters of REPL output by default | Read budgets differ between implementations in practice | [Src] `additional-information.md:18` |
| A batching bug in the library (event loop closed on reused keep-alive connections) silently lost 35% of v3's depth-1 sub-calls; v2 also hit a fixed 300 s client timeout | **Depth-1 results of v2 and v3 are unreliable** and cannot support any statement about the recursion effect | [Src] `HANDOFF.md` §1–2; `LOG.md:499-517` |
| Depth-1 sub-call use differs greatly between the two models tried: 2 of 20 depth-1 runs made sub-calls with Qwen3-8B (v2), 9 of 20 with Qwen3-4B-Instruct-2507 (v3) | The measured recursion effect depends on whether the root *uses* sub-calls, not only on whether they are available. Single run per model, so attributing the difference to the model is a hypothesis | [Src] `LOG.md:440`; [Hyp] attribution, cf. `LOG.md:335` |
| Depth-0 truncation sweep (v4, 16K tokens, Qwen3-4B): no effect detected at 500 characters; 2,000 and 5,000 characters untested because they cut output in 2 and 0 tasks | At 16K tokens the cut rarely binds, so the read-budget question cannot be settled at this length | [Src] `LOG.md:306-310, 327-330` |
| The Kaggle quota is 30 GPU-hours per week (the original analysis had assumed this) | Assumption resolved; current quota not checked | [Src] `LOG.md:12`; `HANDOFF.md` §4 |

## 2. Why Zhang 2025 and Alizadeh 2026 disagree

| Dimension | Zhang 2025 | Alizadeh 2026 | Label |
|---|---|---|---|
| What "no recursion" means | Depth 0: separate system prompt "RLM with REPL (no sub-calls)", no `llm_query` in the REPL (App. C (2), p. 19) | "No sub-calls": a variant "that disables this self-query procedure" (§3.2); its prompt is not given | [Src] `paper_review/RLM.md` (Limitations); `paper_review/SRLM.md` (Re-runs) |
| Per-turn read budget of the root | stdout is "truncated" (§2, p. 4); no truncation length or root-iteration cap stated for Table 1; the only cap given is 20 iterations for RL training (App. A) | At most 30 steps, 600 s per step (§3.3); no truncation length | [Src] `LOG.md:390-393` |
| Implementation | "the original implementation" (App. C.3); which commit is not stated | Not stated | [Src] `LOG.md:391-392` |
| Grader | Benchmark metrics; v1/v2 state OOLONG numeric partial credit 0.75^\|y−ŷ\|, v3 no longer states a scoring rule | GPT-5-mini judge for every task; OOLONG numeric partial credit 0.75^\|y−ŷ\| (App. A, B.2) | [Src] `LOG.md:637-639`; `paper_review/SRLM.md` (Grader and bins) |
| Tasks | CodeQA, BrowseComp+, OOLONG, OOLONG-Pairs | Same minus OOLONG-Pairs, plus full OOLONG (1K–4M) and full LongBench-v2 | [Src] `paper_review/SRLM.md` |
| Depths tested | 0–3 | 0–1 | [Src] |
| Runs | Single, no confidence intervals | Single, no confidence intervals | [Src] |

Score differences between the papers (Alizadeh † minus Zhang v3, Table 1 of each), recomputed from the tables in `paper_review/SRLM.md` (section "RLM (Zhang 2025)"):
- **Depth 1 agrees fairly well:** mean absolute difference 3.6 points for GPT-5 and 4.6 for Qwen3-Coder, with no consistent sign. [Src] (the GPT-5 OOLONG cell uses v3's 56.0; with 56.5 the GPT-5 mean would be 3.8)
- **Depth 0 differs about twice as much, and systematically by backbone:** GPT-5 +7.2, +1.7, +14.5 (CodeQA, BrowseComp+, OOLONG); Qwen3-Coder −12.2, −9.7, −4.4. [Src]

Candidate explanations, ranked:
1. **The depth-0 setup differs: prompt, truncation length and iteration cap.** [Hyp] It ranks first because only depth 0 diverges, and depth 0 is the variant that can read the input *only* through truncated stdout, so it is the variant most exposed to read limits that neither paper documents. [Syn]
2. **Grading differences.** [Hyp] A judge that accepts "more precise or verbose" answers (Alizadeh App. B.2) would shift both depths; it explains a backbone-specific sign flip less naturally. [Syn]
3. **Run-to-run variance.** [Hyp] Plausible for gaps of 1.7–4.4 points, weak for the 14.5-point gap. In this project, three 20-task depth-0 runs of one configuration gave 3, 4 and 5 fully correct tasks (15, 20, 25 points). [Src] `LOG.md:333`
4. **Version drift** between the Zhang version Alizadeh read and v3. [Hyp] Every depth-0 and depth-1 value is identical across Zhang v1–v3 except GPT-5 OOLONG depth 1 (56.5 → 56.0), which is unexplained. [Src] `LOG.md:523-527, 634-642`
5. **Task omission (OOLONG-Pairs)** explains the difference in the papers' headline claims, not their numbers. [Syn]

## 3. Definitions, hidden assumptions and overlooked results

### 3a. Inconsistent definitions
| Term | How it varies | Label |
|---|---|---|
| Recursion | In Zhang's terms depth 1 calls a plain LM, not another RLM; self-similar recursion is depth ≥ 2 (§3.2). Alizadeh's "recursion" means "self-query" at depth 1 only | [Src] `paper_review/RLM.md` (Key ideas g; Limitations) |
| | So "recursion helps" mostly means "a model call available over chunks helps"; for GPT-5 it also adds a second model (GPT-5-mini) | [Syn] |
| Depth 0 | No language model inside the REPL; any semantic judgement about unread text passes through the root's truncated view, which is where Zhang sees "keyword heuristics" (Observation 2, p. 7) | [Src] |
| | The library's `max_depth=0` is something else: it falls back to a plain LM completion without a REPL (see [glossary.md](glossary.md)) | [Src] `third_party/rlm` at d04208a, `rlm/core/rlm.py:89, 350-351` |
| Long context | Zhang: beyond the window (6–11M tokens), but OOLONG at 131K is inside GPT-5's 272K window. Alizadeh splits bins at 131K although GPT-5's window is 272K | [Src] `paper_review/SRLM.md` (Grader and bins) |
| Compute matching | Tree of Thoughts matches tokens on one task; LATS matches trajectories; SRLM matches wall-clock time; Zhang compares mean and median dollar cost | [Src] `paper_review/` reviews of each paper |
| Success | LATS and Reflexion on HotpotQA: success within k attempts with an answer oracle; ToT: any of b final states; Zhang: a single scored answer; Alizadeh: judge equivalence | [Src] `paper_review/` reviews of each paper |

### 3b. Hidden assumptions behind the central RLM claim
The claim: RLMs beat base models and scaffolds, and recursion adds "strong benefits" on information-dense tasks.
1. **The root model can write correct decomposition code.** Stated: weak coders struggle (App. B). [Src] Observed in this project: small roots searched for "Label:" or "Answer:" strings that the OOLONG contexts do not contain, in 0–7 of 20 runs per configuration. [Src] `LOG.md:432-435`
2. **The task decomposes into chunk-local semantic judgements that code can combine exactly.** Every dense task tested (OOLONG labelling, OOLONG-Pairs) has this structure. [Syn]
3. **Sub-call errors do not compound when results are combined.** The only error analysis in Zhang 2025 concerns syntax errors (Fig. 4b). [Syn] In v3, about half of the items in three batched runs were error strings (batching bug), so the aggregate counts were computed on missing data. [Src] `LOG.md:510`
4. **The conclusions do not depend on the truncation length or iteration cap.** Footnote 2 states the K/c bound but no values. [Src] / [Syn]
5. **Single runs on 20–50 tasks are stable enough to rank depths.** No repeated runs are reported in either paper. [Src] / [Syn]

### 3c. Overlooked null, mixed or unexpected results
- Deeper recursion is not reliably better: Qwen3-Coder at depth 2–3 scores below depth 1 on OOLONG (26.0, 32.0 vs. 48.0), and depth 0 is its best variant on CodeQA (Zhang Table 1). [Src] `paper_review/RLM.md` (R1)
- A coding agent beats every GPT-5 RLM on BrowseComp+: OpenCode with offloading scores 94.0 (Table 1). [Src]
- The base model wins on short inputs: base GPT-5 is above the RLM at 8K tokens in Zhang's Figure 1 (read from the plot); in Alizadeh's Figure 2 RLM without sub-calls is the worst variant below 131K in all four panels. [Src] `paper_review/SRLM.md` (R2)
- RLMs can hurt reasoning: on LongCoT-mini MATH, the RLM without hints scores 5.6 vs. 26.0 for the base model (Zhang Table 2). [Src] `paper_review/RLM.md` (R3)
- SRLM's extra signals add little: full SRLM is about +0.7 to +2.0 points over self-consistency alone (Alizadeh Fig. 5, read from the plot). [Src] `paper_review/SRLM.md` (R5)
- SRLM's second selection stage cannot change the answer as written, because every program in S returns the plurality answer. [Syn] `paper_review/SRLM.md` (Limitations)
- Alizadeh's own large-scale data mostly favour sub-calls: 13 of 16 Figure 2 comparisons. [Syn] count in `paper_review/SRLM.md` (Sub-call count)
- Small open models are near the floor on OOLONG-Pairs: RLM(Qwen3-8B) scores 4.26 F1, 5.17 after training (Zhang Fig. 3a). [Src] `paper_review/RLM.md` (R4)

## 4. Candidate gaps

| # | Mentor numbering | Candidate gap | Linked finding | Label |
|---|---|---|---|---|
| C1 | Gap 1 | **The depth-0 read budget and prompt as a hidden variable.** The measured recursion effect (depth 1 − depth 0) may depend on the truncation length, iteration cap and depth-0 prompt, none fully documented for both papers | §2, explanation 1; assumption 4 | [Hyp] |
| C2 | – | **Thin evidence for dense-task recursion.** The case rests on one 20-task set built by the authors (OOLONG-Pairs), single runs, depth ≥ 2 tested only by Zhang | Zhang Table 1; Alizadeh omits Pairs | [Syn] |
| C3 | – | **Separate "a model call over chunks" from "true recursion"** (depth 1 vs. ≥ 2) and from "LM-free REPL access" (depth 0) | §3a | [Syn] |
| C4 | Gap 2 | **Recursion vs. selection at matched tokens.** SRLM uses 8 samples, matched only in wall-clock time. Is SRLM effectively majority voting? | Alizadeh §3.6, Fig. 5; selection-stage issue | [Syn] |
| C5 | – | **Aggregation for list-valued outputs.** Exact-match voting does not fit OOLONG-Pairs-style outputs | Wang 2022 §2; `paper_review/Self-Consistency.md` | [Hyp] |
| C6 | – | **Losses inside the window, and when to route to an RLM** | Zhang Fig. 1 at 8K; Alizadeh Fig. 2 below 131K | [Src] / [Syn] |
| C7 | Gap 3 | **Making small models reliable as RLMs** with interface-style guardrails: a syntax check before execution, self-debugging, self-written checks, sub-call format guards | Zhang Fig. 4b, App. B; SWE-agent linter, 15.0 → 18.0 (Yang 2024, Table 3); CodeAct self-debugging; failure modes in `LOG.md:429-447` | [Syn] |
| C8 | – | **Step-level search over REPL states** (ToT/LATS-style) instead of selecting finished programs | LATS Table 8 (value function matters most); Zhang §5 (the first decomposition matters) | [OQ] |

### 4a. Status per candidate (2026-10-26)

| # | Status | Evidence collected in this project | What changed since the original analysis | Next step |
|---|---|---|---|---|
| C1 (Gap 1) | **Selected; hypothesis, narrowed** | v4: depth-0 truncation sweep at 16K (500: no effect detected; 2,000 and 5,000: untested). No reliable depth-1 data (v2/v3 batching bug). No read budget × depth data | Library defaults recoverable from code; Alizadeh's 30 steps equals the library default; three incompatible read-budget candidates for Zhang; the cut rarely binds at 16K | Phase 1 ([phase1-evidence-plan.md](phase1-evidence-plan.md)). Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([reading-list.md](reading-list.md)). |
| C2 | Not pursued | None (no OOLONG-Pairs runs) | – | – |
| C3 | Not pursued; partly absorbed | Depth-1 sub-call use 2/20 (8B) vs. 9/20 (4B) runs; Prime Intellect reports an RLM that never sub-called on one split | Supports defining recursion by calls actually made [Syn] | Log sub-call counts in every depth-1 run (Phase 1 prerequisite) |
| C4 (Gap 2) | Runner-up; not run | None | Unchanged; cost (k samples per task) competes with C1 for GPU time | Revisit after Phase 1 |
| C5 | Not pursued | None | – | – |
| C6 | Not pursued | All runs were at 16K tokens, inside both models' windows; no base-model baseline was run (option B of `LOG.md:361`, not run) | – | – |
| C7 (Gap 3) | Second line of work; not run | Failure-mode counts from v1–v4 trajectories (`LOG.md:429-447`); four guardrail designs, not run | Some failures were caused by the batching bug, not by the model (`LOG.md:515`) | Phase 2 ([phase2-improvement-plan.md](phase2-improvement-plan.md)) |
| C8 | Not pursued | None | – | – |

## 5. Ratings under the project's constraints

Constraints: one researcher; open models run on Kaggle (T4 ×2, 30 GPU-hours per week [Src] `LOG.md:12`) or locally; no API spend planned. H/M/L on four criteria.

| # | Support | Importance | Clarity | Feasibility | Label |
|---|---|---|---|---|---|
| C1 | **H:** depth-1 agreement plus systematic depth-0 divergence; undocumented read limits | **H:** it decides how to read the contested claim | **H:** one manipulable factor at a time | **H:** depth 0 makes no sub-calls and runs on a small open model | [Syn] |
| C2 | **H:** 20 tasks, single run, never replicated | **H:** the core dense-task claim | **M:** "dense" is defined by examples | **M:** small open models sit near the floor on Pairs (4.26) | [Syn] |
| C3 | **M:** definitional | **M** | **M:** overlaps C1 | **M:** depth ≥ 2 multiplies cost | [Syn] |
| C4 | **H:** 8 vs. 1 samples, tokens unreported, selection-stage issue | **H:** recursion vs. sampling as uses of compute | **H** | **M–H:** k samples per task are slow on the quota | [Syn] |
| C5 | **M:** the limit is stated by Wang 2022; its effect on RLMs is untested | **M** | **H** | **M:** needs list-valued tasks where small models are not at the floor | [Hyp] |
| C6 | **H:** two papers show losses inside the window | **M** | **H** | **H:** short inputs are cheap | [Syn] |
| C7 | **M:** the syntax-error link is correlational | **H** for the aim of improving RLMs | **H** | **H:** guardrails run on the same small models | [Syn] |
| C8 | **L–M:** the analogy rests on other tasks | **M** | **M:** needs a value function with no outcome signal | **L:** many sequential calls per task | [Syn] |

**The top two were C1 and C4; C7 was the runner-up.** [Syn] **Novelty is not claimed for any of them.** For C1 (Gap 1): citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)). C4 and C7 were not searched. [OQ]

What could disqualify each:
- **C1:** both papers may have used the library defaults (30 iterations, 20,000 characters), which would make the iteration cap and truncation length recoverable rather than hidden [Hyp]; depth 0 may be insensitive to the read budget [Hyp]; results on a small open model may not transfer to the GPT-5 dispute [Syn].
- **C4:** a follow-up may already compare at matched tokens [OQ]; small models may sit at the floor so that every arm ties [Hyp].

## 6. Trying to disprove the top two

**C1, objection "already addressed / an implementation detail".** [Syn] A shared depth-0 implementation and grader would settle the dispute, and whether a truncation setting matters is engineering, not research. **Reply:** the claim at issue is about recursion, which is measured against depth 0; if the depth-0 score moves with an unreported setting, the recursion effect moves too. That is a validity question about the claim. [Syn] **Second objection:** grading could explain the gap instead. **Reply:** hold the grader fixed and vary only the read budget. [Syn] **Verdict:** survives, narrowed (see [gap1-rationale.md](gap1-rationale.md) for objections raised after the runs).

**C4, objection "unlikely to advance understanding".** [Syn] Self-consistency already shows that voting raises accuracy at k× cost (Wang 2022), and Alizadeh's Figure 3 shows SRLM without sub-calls at least matching RLM in similar wall-clock time. **Reply:** the open quantity is accuracy *per token* for recursion vs. voting, unknown for list-valued tasks where voting does not apply cleanly (C5). [Syn] **Verdict:** survives only weakly; it costs k times more and competes with C1 for the same GPU budget. [Syn]

**Survivor: C1.** It is cheaper, it is a prerequisite for reading any recursion result (including C4's), and it doubles as the reproduction step. [Syn]

## 7. Research question for C1

**RQ:** with the model and grader held fixed, does RLM(depth 0) accuracy vary with the root's per-turn read budget (stdout truncation length, iteration cap) and depth-0 prompt enough to change the size or sign of the recursion effect Δ = depth 1 − depth 0? [OQ]

**Why it matters.** The contested claim (recursion helps on dense tasks, Zhang; recursion is not the main driver, Alizadeh) is a comparison against depth 0, the papers disagree mostly at depth 0, and neither fully documents the settings that bound what a depth-0 root can read. [Src] / [Syn] A positive result would make recursion claims conditional on reporting those settings; a null result would push the explanation toward grading or variance. [Hyp]

### 7a. Original design and what was actually run

| Item | Original design (before the runs) | Actually run (v1–v4, R1) | Label |
|---|---|---|---|
| Model | Qwen3-8B, depth 0 and 1, sub-calls to the same model | Qwen3-8B (v1, v2) and Qwen3-4B-Instruct-2507 (v3, v4, R1), sub-calls to the same model | [Src] `HANDOFF.md` §1, §4 |
| Hardware | "a 4-bit 8B model should fit a T4" [Unv at the time] | fp16, tensor parallel 2 on Kaggle T4 ×2, vLLM 0.8.5.post1 (V0 engine) | [Src] `LOG.md:18, 60` |
| Input length | OOLONG trec_coarse at 131K tokens, past the 32K window | 16K tokens only (inside the window) | [Src] `LOG.md:23, 347` |
| Tasks | 50 | 5 (v1), 20 (v2–v4) | [Src] `LOG.md:23, 112` |
| Truncation | 3 levels | v1–v3: library default 20,000; v4: 500 / 2,000 / 5,000 / 20,000 at depth 0 only | [Src] `LOG.md:22, 260` |
| Iteration cap | 2 levels including 30 | 12 in every run, shown to the model as "Turn i/12" | [Src] `LOG.md:21, 425-427` |
| Prompt | 2 levels (Zhang's depth-0 prompt vs. the depth-1 prompt without `llm_query`) | Zhang App. C (2) adapted, at depth 0; option H (prompt variant) pre-registered, not run | [Src] `LOG.md:20, 529-543` |
| Seeds | 3 per cell | none (v1–v3); 2 per configuration (v4) | [Src] `LOG.md:261` |
| Grader | deterministic OOLONG scoring, no judge | the repository's rule-based `_synth_score` (exact match; 0.75^\|error\| for numeric) | [Src] `LOG.md:23, 226` |
| Reproduction anchor | RLM(Qwen3-8B) OOLONG 24.00 (Zhang Fig. 3a) | not comparable: different length, task count and library version | [Syn] `LOG.md:466` |

**Required evidence (unchanged):** per-task scores for each cell and seed; per-trajectory logs of root turns used, characters printed, whether the cap or the cut was hit, sub-call counts (attempted, completed, failed), syntax errors and tokens. [Syn] The runner already logs most of these (`compare.py` metrics; `LOG.md:117-124`). [Src]

**Minimum test of C1.** The recursion effect must be measured at two or more settings of one read-budget knob, at both depths, on the same tasks and seeds, ideally at input lengths where the cut actually binds; v4 varied the budget at depth 0 only. [Src] `HANDOFF.md` §5; `LOG.md:404-406` The plan is in [phase1-evidence-plan.md](phase1-evidence-plan.md).

## 8. Literature to check before any novelty claim

Search queries (citation search done 2026-10-26 by the project lead; results in [reading-list.md](reading-list.md), "Gap 1 citation search"):
1. `"recursive language models" Zhang Kraska Khattab 2512.24601 replication OR ablation recursion depth`
2. `RLM REPL "no sub-calls" OR "depth 0" truncation "iteration budget" long-context sensitivity`
3. `OOLONG trec_coarse long-context scaffold evaluation variance "multiple runs" grader judge sensitivity`

Sources to read are listed with priority and status in [reading-list.md](reading-list.md): papers citing arXiv:2512.24601; OOLONG (Bertsch et al. 2025, arXiv:2511.02817); any later version of Alizadeh 2026; context rot (Hong et al. 2025), Context Folding, THREAD, ReDel and DisCIPL (cited in Zhang's related work); Huang et al. 2024 on self-correction (relevant to C7).
