# Why SO roots delegated less — EXPLORATORY (2026-12-23)

**EXPLORATORY.**
- This analysis was written **after the main-part label STOP was known** ([structured-output.md](structured-output.md)).
- No test here is used to claim GO, and **the label STOP is not changed**.
- The p-values below are exploratory and post hoc.

**Tool and data.** Tool: `tools/so_delegation.py`, offline, stored rows and trajectories only. Output: `experiments/rlm-repro/outputs/so_delegation.json` (sha256 `0e16700b…`). Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = read from that output.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (`docs/reading-list.md`).

**Sets.**
- **Pairs** are runs with the same task and seed:
  - S1: SO and B1', 160 pairs;
  - CodeQA: SO and B1R, 76 pairs;
  - S-NIAH: SO and B1R, 50 pairs.
- **References for run-to-run variation under the same prompt** (rows only):
  - S1: B1 (older runner, `outputs/kb`, `outputs/kb2`) against B1';
  - CodeQA: B1 (CodeQA d1 kernels `k1`, `k2`) against B1R.

**Definitions** (in the tool's docstring, fixed before the counts were read):
- **Turn t:** the trajectory record with iteration t.
- **Sub-call written in turn t:** a code block of turn t calls `llm_query`, `llm_query_batched`, `rlm_query` or `rlm_query_batched`. This is the runner's own regex for `code_mentions_llm_query`.
- **Sub-call completed in turn t:** a code block of turn t has an `rlm_calls` entry.
- **First reply:** the end of the first code block with a completed sub-call. **Later sub-calls** are those in code blocks after it.
- **Turn-1 equality:** the root's response text, or its code, is identical between the two runs of a pair.
- **D5 match:** the row's final answer, stripped, equals the answer of the last completed sub-call. For SO this is the parsed record's `answer` field; for B1R it is the stripped reply.

**Correction before reading [obs]:**
- The first version of the tool matched only `llm_query` for "written", and gave fewer runs written by turn 2 than completed by turn 2.
- The library also offers `rlm_query` and `rlm_query_batched`, so the definition was corrected to the runner's regex.
- The first output is kept at `../analysis-raw/so-delegation.attempt1.json`. Only the "written" counts changed.

## D1. When the root decides to delegate [obs]
| | S1 B1' | S1 SO | CodeQA B1R | CodeQA SO | S-NIAH B1R | S-NIAH SO |
|---|---|---|---|---|---|---|
| Sub-call written in turn 1 | 0 / 160 | 0 / 160 | 0 / 76 | 0 / 76 | 0 / 50 | 1 / 50 |
| Sub-call written by turn 2 | 34 / 160 | 28 / 160 | 49 / 76 | 56 / 76 | 26 / 50 | 11 / 50 |
| Sub-call completed by turn 2 | 33 / 160 | 26 / 160 | 48 / 76 | 56 / 76 | 24 / 50 | 10 / 50 |
| Completed sub-call at any turn | 87 / 160 | 74 / 160 | 60 / 76 | 57 / 76 | 29 / 50 | 21 / 50 |
| First completed turn 1 / 2 / 3 / 4+ / never | 0 / 33 / 32 / 22 / 73 | 0 / 26 / 28 / 20 / 86 | 0 / 48 / 8 / 4 / 16 | 0 / 56 / 0 / 1 / 19 | 0 / 24 / 2 / 3 / 21 | 1 / 9 / 7 / 4 / 29 |

| Pairs | S1 | CodeQA | S-NIAH |
|---|---|---|---|
| Turn-1 root response identical | 5 / 160 | 33 / 76 | 0 / 50 |
| Turn-1 root code identical | 71 / 160 | 57 / 76 | 33 / 50 |
| First turn where the responses differ: 1 / 2 | 155 / 5 | 43 / 33 | 50 / 0 |
| Completed sub-call: both / baseline only / SO only / neither | 44 / 43 / 30 / 43 | 45 / 15 / 12 / 4 | 9 / 20 / 12 / 9 |
| Exact sign p on the discordant pairs (exploratory) | 0.1597 | 0.7011 | 0.2153 |
| **Reference, same prompt:** B1 vs B1' (S1), B1 vs B1R (CodeQA); discordant pairs | 0 of 160 | 0 of 76 | – |

- **The two arms part early.** On S1 and S-NIAH the root's response already differs at turn 1 in 155 of 160 and 50 of 50 pairs. On CodeQA it differs at turn 1 or 2 in every pair.
- **No sub-call is written in turn 1** in any arm, except one SO S-NIAH run. The decision to delegate falls in turn 2 or later.
- **Under the same prompt, delegation was reproduced:** B1 against B1' on S1, and B1 against B1R on CodeQA, have no discordant pair.
- **Under SO, the decision flipped in both directions:** S1 73 of 160 pairs, CodeQA 27 of 76, S-NIAH 32 of 50. More pairs flipped away from a sub-call (78) than towards one (54).
- **Post hoc pooling over the three benchmarks:** exact sign p 0.0449. The pooling was chosen after seeing the counts, so this p is exploratory only.

## D2. What the SO root had seen before the arms differed [obs]
The rows below are the pairs where the baseline (B1' or B1R) completed a sub-call and SO did not.

| | S1 | CodeQA | S-NIAH |
|---|---|---|---|
| Pairs | 43 | 15 | 20 |
| SO wrote a sub-call (trajectory; row field) | 0 / 0 | 0 / 0 | 0 / 0 |
| SO attempted a sub-call | 0 | 0 | 0 |
| SO received a structured reply and then stopped | 0 | 0 | 0 |
| SO code reads `context` directly | 43 | 15 | 20 |
| SO ended by the default answer | 0 | 1 | 0 |
| Turns, mean: SO / baseline | 4.279 / 5.256 | 4.733 / 6.267 | 3.4 / 5.55 |
| REPL output in turn 1, mean characters: SO / baseline | 1,850.2 / 1,402.0 | 485.1 / 7.0 | 978.0 / 901.3 |
| Baseline's first completed turn: 2 / 3 / 4+ | 16 / 19 / 8 | 13 / 2 / 0 | 16 / 2 / 2 |

- **In these 78 pairs, SO never called a sub-call.** It did not get a structured reply and then give up. It did not write a sub-call at all, and answered from its own reading of `context` in fewer turns.
- **Before that decision, the SO root had seen nothing a structured reply could have shown.** It had seen the same task as the baseline, its own earlier turns, and the one prompt difference of D3.
- **Pairs in the other direction** (SO completed a sub-call, the baseline did not): 30 (S1), 12 (CodeQA), 12 (S-NIAH).

## D3. The prompt difference and use of the format [obs]
- **Turn-1 root prompt, compared message by message in every pair** (160 / 76 / 50): the only difference is **one insertion of 335 characters into message 1 (role user, the metadata message)**. That is the fixed sentence `SO_ROOT_SENTENCE` of `tools/so_build.py` (333 characters) plus two separator characters.
  - The system prompt and every other message are identical.
  - The sentence is runner text, not dataset text. It states that the harness fixes the reply format: an answer of bounded length, then at most a fixed number of "- key: value [where]" detail lines; each reply is also appended as a dict to the REPL list `sub_llm_records`.
  - From turn 2 on, the prompts also differ by the root's own earlier turns and, after a sub-call, by the rendered replies (by design).
- **Schema keywords in root code** (runs with at least one match; counted only by keyword):

| Keyword | S1 B1' | S1 SO | CodeQA B1R | CodeQA SO | S-NIAH B1R | S-NIAH SO |
|---|---|---|---|---|---|---|
| `sub_llm_records` | 0 | 2 | 0 | 2 | 0 | 0 |
| the word `relevant` | 3 | 8 | 34 | 36 | 15 | 9 |
| quoted `"items"` | 0 | 1 | 0 | 0 | 0 | 0 |
| quoted `"where"` | 12 | 31 | 0 | 0 | 0 | 0 |
| any of them | 15 | 38 | 34 | 37 | 15 | 9 |

  - `relevant` and `where` are common words, and they occur in the baseline arms too.
  - The one keyword unique to the format, `sub_llm_records`, occurs in 2 of 160 (S1), 2 of 76 (CodeQA) and 0 of 50 (S-NIAH) SO runs.

## D4. Delegation after the first reply [obs]
These counts cover runs with at least one completed sub-call.

| | S1 B1' | S1 SO | CodeQA B1R | CodeQA SO | S-NIAH B1R | S-NIAH SO |
|---|---|---|---|---|---|---|
| Runs | 87 | 74 | 60 | 57 | 29 | 21 |
| Later sub-calls, mean / median | 48.046 / 0 | 70.23 / 2 | 1.7 / 1 | 1.386 / 1 | 6.724 / 1 | 1.667 / 0 |
| Runs with no later sub-call | 53 | 28 | 21 | 21 | 12 | 12 |
| Completed sub-calls, mean / median | 160.782 / 14 | 167.541 / 35 | 2.733 / 2 | 2.386 / 2 | 7.724 / 2 | 2.667 / 1 |
| SO replies with `relevant` false | – | 513 / 12,398 (0.0414) | – | 18 / 136 (0.1324) | – | 34 / 56 (0.6071) |
| SO replies with empty `items` | – | 501 / 12,398 (0.0404) | – | 14 / 136 (0.1029) | – | 32 / 56 (0.5714) |
| SO runs whose first block's replies were all `relevant` false or without items; of them, no later sub-call | – | 0; 0 | – | 2; 0 | – | 12; 7 |

- The SO reply counts here are parsed from the trajectories. On CodeQA they include the 5 replies of the hard-stop run, whose row has no `structured` field: 136 here, against 131 in the main analysis.

## D5. Final answer against the last sub-call reply (verbatim) [obs]
| | CodeQA B1R | CodeQA SO | S-NIAH B1R | S-NIAH SO |
|---|---|---|---|---|
| Final answer = answer of the last sub-call reply | 2 / 60 | 0 / 57 | 5 / 29 | 4 / 21 |

Verbatim matches are rare in both arms. The root rewrites or extends what the sub-call returns, with or without the format.

## Explanations still possible, ranked [Syn]
| Rank | Explanation | For | Against |
|---|---|---|---|
| 1 | **The metadata sentence changes the root's early turns, and through them the delegation decision. No sub-call reply is involved.** | The only turn-1 prompt difference is the 335-character insertion (D3). Responses differ from turn 1 or 2 in every pair (D1). In all 78 pairs where only the baseline delegated, SO never wrote a sub-call (D2). Under the same prompt, delegation was reproduced in 236 of 236 pairs (references, D1). | It does not separate a systematic effect of the sentence's content from a perturbation that any added text could cause; there was no neutral-sentence control. |
| 2 | **1a. Content:** the sentence leads the root to delegate less [Hyp]. | The net direction is the same on all three benchmarks: 43 / 30, 15 / 12, 20 / 12 (pooled post hoc p 0.0449). | Per benchmark p 0.1597, 0.7011, 0.2153. On CodeQA, SO delegated earlier more often (56 vs 48 runs by turn 2). 54 pairs flipped towards a sub-call. |
| 3 | **1b. Perturbation:** the change of turn-1 text alone moves runs across the decision, in either direction [Hyp]. | The flips are many and go both ways (73 of 160 S1 pairs, 54 towards a sub-call overall). The same-prompt references flip 0 times. | It does not by itself explain why more flips went away from sub-calls. |
| 4 | **Structured replies make the root stop delegating after it sees them.** | S-NIAH: later sub-calls mean 1.667 vs 6.724; 12 SO runs whose first replies were all `relevant` false or empty, 7 of them with no later sub-call. | It cannot explain D2 (no reply was seen). On S1, SO made more later sub-calls (mean 70.23, median 2) than B1' (48.046, 0), with fewer runs stopping after the first reply (28 of 74 vs 53 of 87). On CodeQA the two are close. |
| 5 | **Session or run-to-run noise.** | – | Same-prompt references: 0 discordant pairs of 160 (S1) and 76 (CodeQA). |

**Not an explanation of less delegation, but relevant:** the root barely used the records. `sub_llm_records` occurs in 4 of 286 SO runs (D3), and final answers rarely copy the reply's answer (D5).

## Limits
- **Limit:** exploratory and post hoc, written after the STOP label was known. No result here changes the label or supports GO.
- **Limit:** the p-values are exploratory. The pooled p over three benchmarks uses a pooling chosen after the counts were seen.
- **Limit:** there is no control with a neutral sentence of the same length, so explanations 1a and 1b cannot be separated with these data.
- **Limit:** turn equality is exact text equality. It shows where runs part, not why.
- **Limit:** the keyword count (D3) uses four regexes. Two of them (`relevant`, `where`) are common words and match code unrelated to the format.
- **Limit:** D5 counts verbatim equality only. A final answer that uses the reply in other words is not counted.
- **Limit:** S1 B1' runs come from other kernels (`b1r-s12`, `b1r-s34`) than the SO runs. The same-prompt reference suggests this does not move delegation, but it is a reference on other runs.
- **Limit:** the CodeQA hard-stop run has two unreadable trajectory lines (turns 4 and 5). Its turns 1–3 are counted.
- **Limit:** one model (Qwen3-4B-Instruct-2507), one setting per benchmark; S1's 40 tasks come from 2 context windows.
