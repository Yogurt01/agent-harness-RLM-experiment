# Feasibility of the HA pipeline on the other OOLONG-synth datasets (check only; 0 GPU-h)

**Status: check only, offline, no model call, no test, no decision.** Ordered by the project lead on 2026-12-09 (D3) and recorded on 2026-12-10 after checking `3df29e3`. The tool reads the 16K rows of the local shards and checks what the planner + harness executor (HA) pipeline of versions 32 / 33 would need to run on each dataset. No dataset file is committed.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. Aggregates only: dataset identifiers, counts, the number of words in each label name (never the names), task and answer-type schema values. No context line, question, label name or answer appears here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

[Src] `experiments/rlm-repro/outputs/dataset_feasibility.txt` (tool `tools/dataset_feasibility.py`, sha256 `9611510f…`)

## Method [Src]
- **Data:** the rows at context length 16,384 of all 10 OOLONG-synth datasets in the 19 local shards; 50 questions and 2 context windows per dataset. Nothing was downloaded.
- **Label set:**
  - **Header rule:** `ha_label_set` of the built ha-a runner (version 32), applied to each window's text.
  - **Fallback:** where the header rule fails, the check takes the label set from the gold labels of the labelled window text. This fallback serves the check only; HA cannot use gold labels at run time.
  - The tool also probes each window's first line for the marker "categories:", quoted strings and the label count, and prints only counts.
- **Lines:** data lines per window by the HA marker (`ha_lines`), compared with the labelled parse (`subcall_repeat_analysis.parse_lines`).
- **Task kinds:** `subcall_repeat_analysis.scope_rule` per question. For counting kinds, the tool checks whether `answer_of` on the gold labels of the in-scope lines reproduces the gold answer.
- **Label name pairs:**
  - pairs where one normalised name is a substring of the other, which parser 2's unique-match rule cannot separate;
  - pairs with the same first word, which the registered `parse_label` also accepts.
- **Output scan:** the output is scanned for label names and questions before it is written, with dataset identifiers masked.
- **Run:** the first run wrote to the scratch folder on 2026-12-09. It was re-run on 2026-12-10 00:47:53–00:47:56 +07 into `outputs/` (exit 0, stderr empty), and the output is byte-identical to the first run's.

## Results [Src]
| Dataset | Labels | Words per label name (sorted) | Data lines per window | Comparison tasks (compare_two + argmax + argmin) | count_one | Other kinds | Header label set read |
|---|---|---|---|---|---|---|---|
| trec_coarse | 6 | 1, 1, 1, 2, 2, 4 | 388 | 32 (27 + 2 + 3) | 14 | 4 | 2 of 2 |
| yahoo | 10 | 1, 1, 3 × 8 | 204 | 45 (42 + 1 + 2) | 5 | 0 | 2 of 2 |
| agnews | 4 | 1, 1, 1, 1 | 168 | 19 (14 + 2 + 3) | 12 | 19 | 2 of 2 |
| app_reviews | 2 | 1, 1 | 309 | 23 (8 + 7 + 8) | 13 | 14 | 0 of 2 |
| formality | 2 | 1, 1 | 297 | 22 (7 + 7 + 8) | 12 | 16 | 0 of 2 |
| imdb | 2 | 1, 1 | 40 | 19 (6 + 6 + 7) | 13 | 18 | 0 of 2 |
| metaphors | 2 | 1, 1 | 296 | 21 (6 + 7 + 8) | 13 | 16 | 0 of 2 |
| multinli | 3 | 1, 1, 1 | 216 | 18 (10 + 4 + 4) | 8 | 24 | 0 of 2 |
| negation | 2 | 1, 1 | 337 | 12 (3 + 3 + 6) | 14 | 24 | 0 of 2 |
| spam | 2 | 1, 1 | 266 | 17 (6 + 5 + 6) | 12 | 21 | 0 of 2 |

- **Other kinds:** label_independent, excluded, most_user_label and two_user. The full per-kind counts and the task × answer-type counts are in the output.
- **Gold reproduced by the counting rule:**
  - all counting tasks in agnews, formality, metaphors, multinli and negation;
  - all counting tasks except one argmin task in trec_coarse, yahoo, app_reviews and spam;
  - all counting tasks except one argmin and one count_one task in imdb.
  - [Hyp] Ties at the minimum are the likely cause of the argmin misses; this was not checked task by task.
- **Label name pairs:**
  - formality and metaphors each have 1 pair where one name is a substring of the other;
  - no dataset has a pair with the same first word;
  - no gold label lies outside the header set where the header was read.
- **Line counts:** the labelled parse equals the HA marker count in 2 of 2 windows for every dataset except imdb (1 of 2). The imdb items span several lines.
- **Header probe:** none of the 7 failing datasets has "categories:" in its first line. Quoted strings occur only in imdb (2 per window) and multinli (3 per window).

## Places that need a code change [Src] / [Syn]
1. **Label set** [Src]: `ha_label_set` reads only the header form of trec_coarse, yahoo and agnews. It returns no set for the 7 datasets with 2 or 3 labels, so the planner gets no label list and the executor no label codes.
2. **Multi-line items (imdb)** [Src]: `ha_lines` and `parse_lines` take one line per item. In one imdb window they give different counts, so lines and labels cannot be aligned.
3. **Parser 2 and substring pairs** [Syn]: parser 2's unique-match rule cannot separate the substring pair of formality or metaphors. The registered parser (`sf_analysis.parse_r1` + `strategy_analysis.parse_label`) matches on whole words.
4. **trec_coarse constants** [Src]: the shard, the task sets, the reference counts and K = 6 are fixed in the analysis tools. `strategy_analysis.py:351` filters on `dataset == "trec_coarse"`; whether this line is on HA's run path was not checked here [OQ].
5. **No change needed** [Syn]:
   - the R1-keyed prompt fills in the label names from a template;
   - the scope regular expressions (user, month, date range) do not depend on the dataset;
   - one-digit codes cover up to 10 labels (yahoo has 10).

## Limits
- **One length:** only 16K was checked, with 2 windows per dataset.
- **Check, not a run:** the fallback label set uses gold labels, which are not available to HA, and no model was called.
- **Untested points:** the planner's behaviour with 2-label sets and the label accuracy of the sub-model on these datasets are unknown [OQ].
