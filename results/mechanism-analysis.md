# Mechanism analyses: code strategies and sub-call accuracy (exploratory, 2026-11-02)

**Status: EXPLORATORY, observational, rule-based, 0 GPU-h.** Computed after all confirmatory analyses from existing trajectories, `results.jsonl` and the two OOLONG shards; no confirmatory claim, and every confirmatory result stays as reported. Tool `experiments/rlm-repro/tools/strategy_analysis.py`; aggregate output `experiments/rlm-repro/outputs/strategy_analysis.txt`. Follow-up of [coverage-analysis.md](coverage-analysis.md). [Src]

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

**Correction (2026-11-02) [Src].** The regex of the category "code submitted as final answer" (`CODE_ANSWER` in `tools/strategy_analysis.py`) lacked the `|` between `answer[` and `print(`, so neither token matched on its own, against the tool's own definition. The regex is fixed and the tool re-run; only this category changed (`outputs/strategy_analysis.txt` replaced). Runs per arm, old → new: 16K P 0 → 5, P' 0 → 3, L 0 → 1, d1 2 → 3; 131K P' 0 → 2, L 0 → 2, d1 9 → 15. All 20 newly flagged answers were checked with letters masked: each holds fenced code, either an `answer["content"] = …` assignment (13) or `print(` code (7). The table and text below show the corrected values. `LOG.md`, "Oracle sub-call experiment prepared and proposed" (the finding) and "Oracle pre-registration amended and approved; strategy regex fixed" (the fix).

Labels: [Src], [Syn], [Hyp], [OQ], [Unv]. Aggregates only: no context lines, questions, labels or label names, answers, prompts or model text appear here or in the tool's output.

## Data [Src]
- Same runs as the coverage analysis: 16K arms P, P', L (depth 0) and d1; 131K arms P', L and d1; 40 tasks × seeds 1–4; 1,118 runs. The 2 runs whose trajectory file is an HTML error page (16K P', 131K L) are excluded ([docs/open-issues.md](../docs/open-issues.md) §7: no intact copy exists in any backup archive; checked 2026-11-02).
- Shards re-downloaded on 2026-11-02 from the HF Hub at revision `81d2f8d9…`: `validation-00003-of-00009.parquet` (16K; 773,810 bytes, sha256 `ad294595…` = the recorded value) and `validation-00007-of-00009.parquet` (131K; verified 2026-11-01, `9dc9f46b…`). Gold labels come from the shards' labelled context (6 labels; 0 questions with conflicting labels).
- 5,544 root code blocks, 88 of them not parsable as Python (e.g. an answer written inside a code block); those contribute nothing to the rules.

## 1. Coverage follow-up
The question-text coverage variant is now reported for every arm next to the strict numbers in [coverage-analysis.md](coverage-analysis.md) ("Strict vs. question-text coverage"). In short [Src]: for the root the two variants differ by at most 1.2 points on average; for depth-1 sub-calls the question-text coverage is 25.7% (16K) and 34.9% (131K) of a task's questions on average, against 6.3% and 12.5% by full line, and 76 (16K) and 100 (131K) of 160 depth-1 runs have some sub-call question coverage. Most sub-calls carry questions without their date and user fields.

## 2. Code strategies
**Rules [Src]** (tool docstring; every root code block is parsed with Python's `ast`; names keep their meaning across a run's blocks):
- *prints context text:* a `print()` whose arguments contain the context or a name derived from it (slices, samples, loop variables), outside `len()` and similar.
- *search operations:* `str.count/find/index/startswith/endswith`, `re.findall/search/match/finditer/sub` (also compiled patterns) and `"literal" in x`, with literal arguments or loop variables over literal collections. Each literal is judged against the task's data lines (the lines with "|| Instance:", not the context header, which names the label set): **structural** if it occurs in ≥ 50% of them, **present** if in at least one, **absent** if in none. Per block: *keyword / regex search* if a present literal occurs; else *searches only for absent strings* if an absent one occurs; else *parses line structure only*. Searches whose target derives from sub-call replies (including through a function defined in the run that calls a sub-call) count as *counts or searches sub-call replies*.
- *sub-call kinds:* each sub-call prompt is classified by the number of context questions (question texts ≥ 20 characters) it contains: 1 = per question, 2 to < 90% = per chunk, ≥ 90% = whole context, 0 = no context question. Depth 1: completed sub-calls; depth 0 (L): the blocked attempts that the runner recorded.
- *code submitted as final answer:* the final answer contains `answer[`, `print(`, `import`, `def`, `llm_query(` or `context[` (a bare code fence does not count).

**Validation by hand [Src]** (masked code: all string constants replaced; literals shown only as letter/digit skeletons; counts only):
- Six runs (16K P, P', L, d1; 131K L, d1): the rule categories matched the manual reading in 6 of 6 after two corrections made during validation. Aggregates from the uncorrected rules had been printed once before the corrections; the corrections follow from the hand checks, and the tables below come from the corrected rules only. (1) Literals were first judged against the whole context, whose header contains the label names, so searches for label names counted as "present"; they are now judged against the data lines. (2) The absent-string rule first fired on any keyword list with one unused word; it is now decided per block (only absent, no present literal). A fixpoint bug in the name tracking (alternating literal lists) was also fixed.
- Three runs flagged *absent*: two search for a label-type field or keywords that occur in no data line, one keyword heuristic is now classed as keyword search (3 of 3 consistent with the manual reading).
- *Code as final answer:* the flagged answers contain a fenced code block with sub-call or print code, or a fenced `answer[...] = …` assignment; short fenced plain answers are not flagged (the rule was narrowed during validation from one that also matched prose).
- *Reply parsing* (section 3): on 12 parsed sample replies the parsed label was the label the reply states as its answer (12 of 12); the sample's unparsable replies name several labels without a unique bold or "category:" answer.

**Category frequencies per arm [Src]** — share of runs in percent (fully correct % of runs with vs. without the category); a run can have several categories; "–" = no run:

| Category | 16K P | 16K P' | 16K L | 16K d1 | 131K P' | 131K L | 131K d1 |
|---|---|---|---|---|---|---|---|
| Runs (fully correct %) | 160 (25.0) | 159 (27.0) | 160 (41.9) | 160 (38.1) | 160 (18.8) | 159 (28.9) | 160 (34.4) |
| prints context text (inspection) | 61.9 (24.2 vs. 26.2) | 70.4 (26.8 vs. 27.7) | 98.8 (41.8 vs. 50.0) | 98.8 (38.0 vs. 50.0) | 70.6 (14.2 vs. 29.8) | 100.0 (28.9 vs. –) | 99.4 (34.0 vs. 100.0) |
| parses line structure only | 13.8 (40.9 vs. 22.5) | 12.6 (20.0 vs. 28.1) | 33.1 (37.7 vs. 43.9) | 32.5 (30.8 vs. 41.7) | 16.2 (23.1 vs. 17.9) | 35.8 (26.3 vs. 30.4) | 34.4 (29.1 vs. 37.1) |
| keyword / regex search over the context | 63.1 (27.7 vs. 20.3) | 72.3 (30.4 vs. 18.2) | 51.2 (42.7 vs. 41.0) | 43.1 (43.5 vs. 34.1) | 73.1 (19.7 vs. 16.3) | 59.7 (32.6 vs. 23.4) | 48.8 (41.0 vs. 28.0) |
| searches only for strings absent from the data lines | 12.5 (15.0 vs. 26.4) | 11.9 (21.1 vs. 27.9) | 13.1 (42.9 vs. 41.7) | 13.8 (31.8 vs. 39.1) | 15.0 (8.3 vs. 20.6) | 7.5 (16.7 vs. 29.9) | 8.1 (7.7 vs. 36.7) |
| counts or searches sub-call replies | – | – | 13.1 (33.3 vs. 43.2) | 20.0 (28.1 vs. 40.6) | – | 21.4 (23.5 vs. 30.4) | 29.4 (40.4 vs. 31.9) |
| sub-call per question | – | – | 31.9 (41.2 vs. 42.2) | 31.9 (31.4 vs. 41.3) | – | 29.6 (21.3 vs. 32.1) | 28.8 (30.4 vs. 36.0) |
| sub-call per chunk (2 questions to < 90%) | – | – | 11.9 (47.4 vs. 41.1) | 11.9 (31.6 vs. 39.0) | – | 44.0 (27.1 vs. 30.3) | 48.8 (29.5 vs. 39.0) |
| sub-call with the whole context (≥ 90%) | – | – | 6.2 (30.0 vs. 42.7) | 7.5 (33.3 vs. 38.5) | – | 4.4 (28.6 vs. 28.9) | 0.6 (0.0 vs. 34.6) |
| sub-call without a context question | – | – | 36.2 (39.7 vs. 43.1) | 38.1 (32.8 vs. 41.4) | – | 37.7 (26.7 vs. 30.3) | 37.5 (35.0 vs. 34.0) |
| code submitted as final answer (corrected 2026-11-02) | 3.1 (40.0 vs. 24.5) | 1.9 (33.3 vs. 26.9) | 0.6 (0.0 vs. 42.1) | 1.9 (33.3 vs. 38.2) | 1.2 (0.0 vs. 19.0) | 1.3 (0.0 vs. 29.3) | 9.4 (26.7 vs. 35.2) |
| no code block | – | – | – | – | – | – | – |

**Sub-call prompts by kind [Src]:**

| Arm | Sub-call prompts | per question | per chunk | whole context | no context question |
|---|---|---|---|---|---|
| 16K L | attempted (blocked) | 10,917 | 124 | 17 | 1,663 |
| 16K d1 | completed | 10,476 | 202 | 21 | 1,661 |
| 131K L | attempted (blocked) | 51,671 | 3,684 | 7 | 2,845 |
| 131K d1 | completed | 67,943 | 2,813 | 1 | 3,287 |

[Syn] **What the roots do.** Nearly every L and d1 run prints part of the context; P and P' do so in 62–71% of runs. Keyword or regex search over the context is the most common way to compute an answer at depth 0 under P and P' (63–73% of runs) and is also frequent under L (51–60%). Searches that can never match a data line occur in 7.5–15% of runs in every arm. The L prompt leads the root to plan sub-calls even when they are blocked: at depth 0 about a third of L runs attempt per-question sub-calls, and the attempted and the completed sub-call mix (L vs. d1) are very similar, mostly per question; at 131K, per-chunk prompts become common (44–49% of runs). **Associations with correctness are small and mixed** (exploratory, run-level, not adjusted for tasks): keyword search goes with a higher fully-correct rate in most arms (e.g. 131K d1 41.0% with vs. 28.0% without), absent-string search with a lower one in 6 of 7 arms (e.g. 131K d1 7.7% vs. 36.7%), and sub-call per question with a lower one at depth 1 (16K 31.4% vs. 41.3%; 131K 30.4% vs. 36.0%). Code submitted as final answer is rare (1–15 runs per arm; 3 and 15 depth-1 runs; corrected 2026-11-02, see the correction note above).

## 3. Sub-call label accuracy (depth 1)
For every completed sub-call whose prompt contains exactly one context question, the label in the reply was compared with that question's gold label. [Src]

| Measure | 16K | 131K |
|---|---|---|
| Single-question sub-calls (completed) | 10,476 | 67,943 |
| Parsable % | 95.4 | 88.6 |
| Unparsable % | 4.6 | 11.4 |
| Label accuracy % among parsable | 72.0 | 73.4 |
| Label accuracy % counting unparsable as wrong | 68.7 | 65.0 |
| d1 runs with single-question sub-calls | 51 | 46 |
| Runs with ≥ 10 parsed | 47 | 40 |
| Per-run accuracy %: median / max | 73.0 / 84.6 | 75.0 / 83.3 |

**Final correctness by per-run sub-call accuracy** (runs with ≥ 10 parsed single-question sub-calls) [Src]:

| Per-run sub-call accuracy | 16K: runs, fully correct % | 131K: runs, fully correct % |
|---|---|---|
| [0, 60) % | 6, 33.3 | 6, 33.3 |
| [60, 70) % | 11, 45.5 | 7, 28.6 |
| [70, 80) % | 26, 30.8 | 21, 33.3 |
| [80, 90) % | 4, 0.0 | 6, 50.0 |
| [90, 100] % | 0, – | 0, – |
| no single-question sub-calls | 109, 41.3 | 114, 36.0 |

[Syn] **The sub-model labels single questions correctly about three times in four** (72.0% at 16K, 73.4% at 131K among parsable replies; 68.7% and 65.0% counting unparsable replies as wrong). No run reaches 90% sub-call accuracy (maximum 84.6% and 83.3%), so the pre-planned comparison "final correctness among runs with ≥ 90% accuracy" has no runs. Across the observed range, higher sub-call accuracy does not go with more correct final answers in a consistent way, and runs that classify questions one by one are no more often correct than d1 runs that do not (16K 31.9% vs. 41.3%; 131K 35.0% vs. 36.0% for the runs with ≥ 10 parsed sub-calls vs. runs without single-question sub-calls). [Hyp] For count-type answers over hundreds or thousands of questions, a per-question error rate of about 25% makes an exactly correct aggregate unlikely unless errors cancel, which may explain why the per-question strategy did not raise accuracy at depth 1.

## Limits
- **Rule-based classification:** the rules are heuristics checked by hand on a few runs; dynamic code (f-strings, computed patterns), patterns spanning lines and code that fails to parse are not classified. Categories overlap and are not exclusive.
- **Reply parsing:** the parser picks a label only when the reply names it uniquely (or in bold, or after "category:"); a label stated in other words is unparsable (4.6% and 11.4%), and a reply that discusses other labels may be parsed wrongly in rare cases.
- **Single-question sub-calls only** for accuracy; per-chunk sub-calls (2,813 at 131K) are not scored.
- **Observational:** strategies are chosen by the model; their association with correctness is confounded with task difficulty and answer type (no task adjustment here). Not causal.
- **Two context windows per length**, one model, one read budget; low base rates (19–42 points); post hoc, many comparisons, no multiplicity correction.

## Open questions
1. Would a stronger sub-model or a constrained label format (one label per reply) raise sub-call accuracy enough to make the per-question strategy pay off? [OQ]
2. Do answer types differ in which strategy works (counts vs. comparisons)? Not analysed here. [OQ]
3. Can a guardrail detect absent-string searches (a literal that matches no data line) and tell the root, at low cost? This is a Phase 2 candidate ([docs/phase2-improvement-plan.md](../docs/phase2-improvement-plan.md)). [OQ]

## Pointers
- Tool and output: `experiments/rlm-repro/tools/strategy_analysis.py`, `experiments/rlm-repro/outputs/strategy_analysis.txt`; coverage: [coverage-analysis.md](coverage-analysis.md).
- LOG.md: "Mechanism analyses: code strategies and sub-call accuracy".
