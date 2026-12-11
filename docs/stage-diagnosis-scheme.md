# Stage diagnosis of depth-1 traces: where does the 4B model fail? (scheme, 2026-12-11)

**Status: DESIGN ONLY.** Written on the project lead's order of 2026-12-11. The tool (`experiments/rlm-repro/tools/stage_diagnosis.py`, `RUN = False`) and its tests (`tools/test_stage.py`, 16 of 16 PASS on synthetic traces) are committed; **no real trace has been read by the tool**. The scheme is descriptive: no test, no GO / STOP. From this point on, HA (planner + harness executor) is a reference point only and is not developed further.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). They are listed in the inventory for completeness and are **not** to be diagnosed or used as evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed ([reading-list.md](reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted for this document. Aggregates only: no context line, question, label name, answer, prompt, code or model text.

## 1. Inventory of depth-1 runs with trajectories [obs]
Counted 2026-12-11 from `results.jsonl` rows with depth 1 and arm "lib" (the library prompt; arm empty in v1–v3), rows skipped by the budget excluded. "Correct" = score 1.0 (fully correct); "wrong" = every other run, including partial scores of count questions and failed runs. "With trajectory" = a trajectory folder for the run id with a JSON-lines file of more than one record.

| Set | Source (version) | Model | Length | Runs | Correct | Wrong | Tasks | With trajectory | Use |
|---|---|---|---|---|---|---|---|---|---|
| **S1 16K** | `outputs/kb/kb`, `outputs/kb2/kb2` (27, 28) | Qwen3-4B-Instruct-2507 | 16K | 160 | 61 | 99 | 40 | 160 | primary |
| **K131** | `outputs/stepA131k` (11; 82 rows skipped by the budget not counted) + `outputs/stepA131k_rerun` (12) | 4B | 131K | 160 | 55 | 105 | 40 | 160 | primary |
| **G agnews** | `../analysis-raw/gen-run/gen_d1_s{1,2}` (G session 2; raw, not committed) | 4B | 16K | 38 | 21 | 17 | 19 | 38 | primary |
| **G yahoo** | same | 4B | 16K | 88 | 38 | 50 | 44 | 88 | primary |
| **G spam** | same | 4B | 16K | 32 | 16 | 16 | 16 | 32 | primary |
| Step A 16K | `outputs/stepA` (7) | 4B | 16K | 160 | 61 | 99 | 40 | 160 | secondary |
| cb-full-d1 | `outputs/cb2/cb2` (26; 152 of 160 runs equal Step A's, `tools/decomposition_analysis.py`) | 4B | 16K | 160 | 61 | 99 | 40 | 160 | not independent of Step A |
| Window replication | `outputs/wrep/wrep` (15; four datasets) | 4B | 16K | 160 | 77 | 83 | 40 | 160 | secondary |
| Read budget × depth | `outputs/rb_s1/rb` (19), `outputs/rba_s1/rb` (20), `outputs/rba_s2/rb` | 4B | 131K | 48 / 70 / 50 | 25 / 14 / 17 | 23 / 56 / 33 | 12 / 17 / 12 | all | secondary |
| d1 controls of other designs | `outputs/cb/cb`, `outputs/hl/hl`, `outputs/lh/lh` | 4B | 16K | 10 each | 3 / 6 / 6 | 7 / 4 / 4 | 9 each | all | small |
| Pilots | `outputs/pilot_d1`, `outputs/pilot_d1_131k` | 4B | –, 131K | 12 / 10 | 0 / 0 | 12 / 10 | 6 / 10 | all | not comparable |
| Qwen3-8B | `outputs/m8b2_s{1,2,3}/m8b2` (22–24), `outputs/cppilot/cppilot` | Qwen3-8B | 16K | 56 / 52 / 52 / 5 | 13 / 10 / 4 / 0 | 43 / 42 / 48 / 5 | 14 / 13 / 13 / 5 | all | other model |
| v1 | `outputs/v1` | 8B | – | 6 | 2 | 4 | 6 | 6 | 5-task pilot |
| v2, v3 | `outputs/v2`, `outputs/v3` | 8B / 4B | – | 20 / 20 | 6 / 5 | 14 / 15 | 20 / 20 | all | **unreliable; excluded** |

The primary sets hold 478 runs (191 correct, 287 wrong). Stage attribution needs a task kind with a computable answer (`tools/subcall_repeat_analysis.scope_rule`: count_one, compare_two, argmax, argmin, two_user, most_user_label); runs of other kinds are reported as "not diagnosable".

## 2. Stages and detectors
Notation. Context lines of a task: the lines of its labelled window (`parse_lines`), each with text, user, date and gold label; in-scope lines: those inside the question's scope (`scope_rule`, `in_scope`). A **context sub-call** is a completed sub-call (trajectory `rlm_calls`) whose prompt holds the full text of at least one context line (lower-case, whitespace collapsed, at least 8 characters; shorter lines are not matched and leave the coverage denominator). Answers are compared in normal form: count → integer; comparison → "more common than" / "less common than" / "same frequency as" (first named); label question → first candidate label named; user question → first digit run.

| Stage | Detector (flag) | Operational definition |
|---|---|---|
| **D** decomposition | coverage | share of matchable in-scope lines whose text occurs in at least one context sub-call prompt; flag `D_coverage_lt_1` if < 1 |
| D | `D_keyword` | a code block (parsed with `ast`) has (a) an `if` whose test holds a string membership test (`'…' in x`, `x in [...]`), an `any(...)` call or an `re.*` call, and whose body names a label or a label's first word as a string literal; or (b) a dict literal with ≥ 2 label keys whose values are lists / tuples of strings (keyword lists) |
| D | chunk size | number of context lines per context sub-call (median, max reported) |
| **S** sub-calls | `S_none` | no completed sub-call |
| S | number of calls | completed sub-calls per run |
| S | `S_per_line` | every context sub-call holds exactly one line |
| S | `S_repeats` | sub-calls whose prompt is identical to an earlier prompt of the run |
| S | `S_no_label_list` | some context sub-call prompt does not name every label of the dataset's label set |
| S | `S_no_definitions` | no context sub-call prompt holds label definitions (≥ half of the labels each open a line followed by ":", "=" or a dash and ≥ 3 words) |
| **P** semantic processing | reply type | per context sub-call, after removing a leading enumerator from each reply line: **lines** if the prompt holds one line and the reply names one label, or the prompt holds n ≥ 2 lines and n reply lines each name exactly one label and no number (aligned in order); **counts** if reply lines name one label and one integer; else **not evaluable** (`P_not_evaluable`) |
| P | per-line accuracy | per-line labels of in-scope lines against gold (first label per line) |
| P | chunk counts | a counts reply is exact if every reported (label, count) equals the gold count of that label over the chunk's lines |
| P | `P_wrong_in_scope` | a wrong per-line label on an in-scope line, or an inexact count chunk that contains an in-scope line |
| **A** aggregation | counterfactual (`A_cf_correct`) | the correct aggregation of the run's own sub-call outputs: if every in-scope line has a per-line label, the answer computed from them (`answer_of`); else, for count / comparison / label questions over all lines, per-line labels outside disjoint count chunks plus the chunks' counts, if together they cover every line once; else not computable |
| A | `A_code_ne_cf` | the code's last value (below), in normal form, differs from the counterfactual |
| A | `A_hand_copied` | a code block holds ≥ 2 distinct integer literals ≥ 2 (outside `range`, `enumerate`, `round`, indexing and slicing), all of which occurred in earlier sub-call replies or REPL output of the run |
| **H** answer | code's last value | the variable given to `FINAL_VAR`, or assigned to `answer["content"]` (its value in the block's locals), else the last non-empty line of the last REPL output |
| H | `H_answer_ne_code` | the final answer, in normal form, differs from the code's last value |
| H | `H_final_misuse` | `FINAL(x)` (outside code fences) where `x` is the name of a REPL variable (the answer becomes the name) |
| H | `H_final_var_misuse` | `FINAL_VAR(x)` where `x` is not an identifier or not a REPL variable |
| H | `H_answer_typed` | `answer["content"]` is assigned a literal (the answer typed by hand instead of a computed variable; the analogue of `FINAL(literal)`) |
| H | `H_answer_dict_misuse` | `answer["content"]` is assigned a string equal to the name of a REPL variable, or `answer["ready"] = True` is set with no assignment to `answer["content"]` in the run |
| H | `H_default_answer` | the row's `ended_by` is "default_answer" |
| H | `H_truncated` | the row's `iters_with_trunc` > 0, or a REPL output of ≥ 20,000 characters |
| H | `H_out_of_turns` | iterations ≥ max_iterations and the run did not end with an answer |
| H | `H_repeat_phase` | a code block whose sub-call prompts were all sent in earlier blocks (the same sub-call phase run again) |
| H | `H_plan_as_answer` | the final answer holds a code fence or "llm_query", starts with a plan marker ("Step 1", "1. ", "First"), or has ≥ 3 non-empty lines and names no answer |

## 3. Attribution rule (fixed; backwards from the end of the pipeline)
For each wrong run, the **primary stage** is the first that applies:
1. **H** if the correct value was in the REPL (the code's last value, or a scalar REPL variable named answer / ans / result / final / final_answer, equals gold) and the final answer is wrong;
2. else **A** if the counterfactual aggregation of the run's sub-call outputs gives the correct answer;
3. else **P** if the sub-call outputs are wrong on in-scope lines (`P_wrong_in_scope`); `S_no_label_list` is reported with it;
4. else **D** if coverage < 1 or `D_keyword`;
5. else **unknown**.

Every other detector that fires is a secondary flag; a run has one primary stage and any number of flags. Flags are also counted on correct runs (a detector that fires as often on correct runs does not separate failures).

**Submission mechanism [Src: `third_party/rlm` at `d04208a`, `rlm/utils/prompts.py`; no `FINAL` / `FINAL_VAR` anywhere in the package].** The pinned library, and so every stored d1 trace (arm "lib"), submits through the REPL dict `answer` (`answer["content"]`, `answer["ready"] = True`), not through `FINAL(...)` / `FINAL_VAR(...)` as in the paper's prompts. `H_final_misuse` and `H_final_var_misuse` are kept for traces made with the paper's prompts and cannot fire on the stored traces; `H_answer_typed` and `H_answer_dict_misuse` are their analogues for the library (added 2026-12-11 after reading the library prompt, before any real trace was read).

Known limits of the operational definitions [Syn]: substring matching can miss reformatted lines (coverage too low) and can match a short line inside a longer one; the counterfactual is not computable when sub-calls return free text or counts over a user / date scope, which pushes runs to P (if some evaluable output is wrong), D or unknown; keyword detection needs a label literal in the `if` body or a keyword dict.

## 4. Mapping to other failure taxonomies
Sources: MAST, Cemri et al., arXiv 2503.13657 (Section 4, Appendix A; failure modes FM-1.1 to FM-3.3) [Src]; TRAIL, Deshpande et al., arXiv 2505.08638 (Section 3) [Src]; Wang 2026, "Think, But Don't Overthink: Reproducing Recursive Language Models", arXiv 2603.02615 (Section 4.3, Figure 5; Section 4.4) [Src]. Names were read from the arXiv HTML pages on 2026-12-11; the exact name of MAST FM-1.5 ("Unaware of termination conditions" or "… stopping conditions") is [Unv].

**[OQ] "Wang et al. (P0–P7)":** Wang 2026 has no P0–P7 codes; it names three failure modes (1 "Parametric Hallucination (Context Anchoring Loss)", 2 "Formatting Collapse in REPL", 3 "Performative Reasoning & Endless Verification"). The column below uses those three. If P0–P7 refers to another paper, the column must be redone from that paper.

| Stage / flag | MAST | TRAIL | Wang 2026 |
|---|---|---|---|
| D coverage < 1 (context not split over sub-calls) | none (partial: FM-1.1 Disobey task specification) | none (partial: Context Handling Failures) | none |
| D keyword labelling | partial: FM-1.1 | partial: Tool Selection Error | none |
| S none | partial: FM-1.1 | Tool Selection Error | none |
| S per line, S repeats | FM-1.3 Step repetition (repeats) | Resource Abuse | none |
| S no label list / no definitions | partial: FM-2.4 Information withholding | partial: Task Orchestration Errors | none |
| P wrong sub-call labels or counts | partial: FM-3.2 No or incomplete verification (the root does not check) | none (the sub-model's own error) | partial: Failure Mode 1 (answers from parametric knowledge) |
| A aggregation (counterfactual correct, code wrong; hand copy) | none (partial: FM-2.5 Ignored other agent's input, FM-2.6 Reasoning-action mismatch) | none (partial: Tool output Misinterpretation) | none |
| H answer ≠ code's value | FM-2.6 Reasoning-action mismatch | Instruction Non-compliance | none |
| H FINAL / FINAL_VAR misuse; answer-dict misuse; answer typed by hand | none | none (partial: Formatting Errors) | none (partial: Failure Mode 2) |
| H default_answer, out of turns | FM-1.5 (termination conditions); FM-3.1 Premature termination | Timeout Issues (partial) | none |
| H truncated output | partial: FM-1.4 Loss of conversation history | Context Handling Failures | none |
| H repeated sub-call phase | FM-1.3 Step repetition; FM-3.3 Incorrect verification | Resource Abuse | Failure Mode 3 (endless verification) |
| H plan as answer | none | none (partial: Instruction Non-compliance) | partial: Failure Mode 2 (code returned instead of the final string; a prose plan is not covered) |

**Not covered by any of the three** [Syn]: aggregation of sub-call outputs (A), decomposition of the context over sub-calls (D), a plan given as the answer, and misuse of FINAL / FINAL_VAR (or of the library's answer dict). The overlaps above are partial: the three taxonomies describe agents and multi-agent systems in general, not a root that must split a long context, call a sub-model and aggregate its outputs in code.

## 5. Agreement check (proposal only; not done)
- **Sample:** 40 wrong runs from the primary sets, stratified by set (S1 16K, K131, G) and by the tool's primary stage, proportional with at least 2 per non-empty stratum; drawn with `random.Random(20261211)` over runs sorted by (set, task id, seed).
- **Annotator:** one person, independent of the tool's output (stages and flags hidden), labels each run with the scheme (primary stage by the rule of Section 3 and every flag), from the local trajectory files (nothing committed).
- **Report:** Cohen's κ between person and tool on the primary stage (5 categories), with its 95% interval; agreement and κ per flag; the confusion table. Proposed reading (to be fixed before the check): κ ≥ 0.6 on the primary stage before the tool's counts are reported as stage shares.

## 6. Tool and tests [obs]
- `tools/stage_diagnosis.py` (sha256 `e46aa300264333fdf823dc864d271dd419fc435e6083a05c05f2e59e4814b0e8`): detectors and rule above; `RUN = False` (exit 3 before reading any file); with `RUN = True` it reads the sets of Section 1 (primary and secondary 4B sets; G per dataset), the OOLONG shards for the tasks, and writes aggregates only (stage counts among wrong runs, flag counts among wrong and correct runs, mean coverage, sub-call accuracy), with an output scan for label names and questions.
- `tools/test_stage.py` (sha256 `8515a2c6edf932a9c45ebc11c98982f2d1707d6b93d6380695938915e965684a`): 16 of 16 PASS on synthetic traces with made-up labels and lines, one test per branch of the rule (H, A per-line, A counts with hand copy, P per-line, P counts, D coverage, D keyword, unknown), the H-type flags, the detectors' positive and negative cases, a user-scoped task, the summary, the guard, the answer-dict submission, and the real-data path (`make_task`, `load_run`) on made-up files in the runner's format.
- Running on real traces needs the project lead's approval.
