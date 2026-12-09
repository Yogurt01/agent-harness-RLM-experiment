# Feasibility of the HA pipeline on the other OOLONG-synth datasets (check only; 0 GPU-h)

**Status: check only, offline, no model call, no test, no decision.** Code changes made on 2026-12-10 for the places listed below are recorded under "Code changes (2026-12-10)". Ordered by the project lead on 2026-12-09 (D3) and recorded on 2026-12-10 after checking `3df29e3`. The tool reads the 16K rows of the local shards and checks what the planner + harness executor (HA) pipeline of versions 32 / 33 would need to run on each dataset. No dataset file is committed.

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

## Code changes (2026-12-10) [Src]
Ordered by the project lead on 2026-12-10, after checking `2f97201`. No model was run. No registered tool and no runner file was edited: their sha256 are pinned by registrations, so the changes are new files and build-time edits.

| Place | Change |
|---|---|
| Label set | `tools/dataset_config.py`: `metadata_label_set` takes the label set from the dataset's metadata instead of the header. The shards carry `num_labels` but no label-name column, so the names are the dataset's label vocabulary over all its rows (the rule of the runner's `oracle_label_set`), checked against `num_labels` of every row and the configured count (at most 10, for one-digit codes). The set is the same for every window, and no line-level label reaches HA. |
| HA runner | `tools/hg_build.make_generic`: edits G1–G3 on a built HA runner (ha-a or ha131-a). It adds `HA_WINDOW_LABELS` {window sha256: label set} and `ha_window_labels()`, which replace `ha_label_set` in `ha_execute` and `ha_run_one`; the header rule is no longer called. The built text holds label names and is never committed. |
| Parser | The registered parser (`sf_analysis.parse_r1` + `strategy_analysis.parse_label`) is kept; parser 2 is not used. Its whole-word match separates a name from a longer name that contains it, which was checked with fake labels. |
| `strategy_analysis.py:351` | Not on the run path of HA or d1, so it was not changed. It lies in `main()` of the post hoc trajectory analysis. `kernel/run_rlm.py`, the labelling kernel sources and the built HA runner neither import `strategy_analysis` nor call its `main()`; the labelling kernel copies only `labels_in` and `parse_label`. |
| trec_coarse constants | `tools/dataset_config.py`: `DATASETS` holds the split, label count, instruction kind, header flag and support of each of the 10 datasets, and `shards()` reads a dataset's shards and sha256 from `tools/oolong_inventory.json`. `TREC` copies the trec_coarse constants of the registered tools (shards, task and run counts, reference counts); `tools/test_hg.py` checks them against those tools. |
| imdb | Not supported (`config("imdb")` raises `Unsupported`). Its items span several lines, so the item marker count and the labelled parse differ in 1 of 2 windows at 16K, and line labels cannot be aligned with items without a new item splitter. `check_single_line` refuses such windows. |

**Tests:**
- `tools/test_hg.py` passed 9 of 9. Its fake label names are generated at run time (2, 3, 4 and 10 labels, a substring pair and 3-word names). The checks cover the config and the trec_coarse constants, the metadata set, refusal of multi-line items, the generic build, the executor on header-less windows, the plan parser, `ha_run_one` with an in-process fake planner, the registered parser, and `strategy_analysis.py:351` being off the run paths.
- The committed test files were re-run; see LOG.md (2026-12-10) for the counts.

**Reproduction on trec_coarse** [Src] `experiments/rlm-repro/outputs/hg_repro_check.txt`:
- **Label sets:** the metadata set equals the header set in 4 of 4 HA windows.
- **16K (version 32):** the generic answers equal the original runner's in 144 of 144 runs, and the scores equal the stored scores in 144 of 144. Comparison fully correct is 72 of 96, as registered.
- **131K (version 33):** the generic set scores equal the stored `ha_set_scores` in 156 of 156 runs on all 20 sets. The comparison cells are 1,276 of 2,000, as registered.
- **All 10 datasets at 16K:**
  - the metadata set is read for all 9 supported datasets;
  - it equals the header set wherever the header is read (agnews, trec_coarse, yahoo);
  - all windows are single-line except one imdb window.
- **Verdict:** RESULT REPRODUCED; 0 network calls.

## Correction (2026-12-10): date scopes in HA
- **Item 5 of "Places that need a code change"** says that the scope regular expressions (user, month, date range) do not depend on the dataset, under "No change needed". That is true of `tools/subcall_repeat_analysis.scope_rule` / `in_scope`, the offline tool that selects tasks, checks gold answers and builds correct plans. It is **wrong for HA** [Src]: the planner prompt offers no date field, `ha_parse_plan` keeps only "operation", "labels" and "users", and `ha_execute` filters lines by user only. On a task scoped by month or date range, HA counts all lines of the window.
- **Counts [obs]** (kept comparison tasks at 16K): agnews 0 of 19 date-scoped, yahoo 0 of 44, **spam 10 of 16** (4 month, 6 date range); trec_coarse: 0 of S1's 24 and 0 of K131's 25 registered comparison tasks.
- **Consequence:** the registration "Generalization G" (`docs/gap1-go-stop-rules.md`) uses the tasks scoped to all lines or users as its primary set; adding a date scope to HA's plan is future work.
