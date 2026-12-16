# Stage diagnosis of depth-1 traces: where does the 4B model fail? (scheme, 2026-12-11)

**Status: RUN (2026-12-11).** Written on the project lead's order of 2026-12-11 as a design (tests on synthetic traces only); Sections 4–6 amended before any run (Wang et al. mapping, automatic validation, output keys). Run once on the 478 primary d1 runs on 2026-12-11 on the project lead's order: results in [results/stage-diagnosis-d1.md](../results/stage-diagnosis-d1.md).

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
Sources: MAST, Cemri et al., arXiv 2503.13657 (Section 4, Appendix A; failure modes FM-1.1 to FM-3.3) [Src]; TRAIL, Deshpande et al., arXiv 2505.08638 (Section 3) [Src]; Wang et al., "Dependable Long-Horizon LLM Agents: A Trajectory-Centered Empirical Study of Where Errors Enter and Which Controls Reach Them", arXiv 2611.13254 v1 (9 Nov 2026; Section 2.3, Table 1: operational phases P0–P7) [Src]. Names were read from the arXiv HTML pages on 2026-12-11; the exact name of MAST FM-1.5 ("Unaware of termination conditions" or "… stopping conditions") is [Unv].

**Correction (2026-12-11, project lead):** the first version of this section used Wang 2026, arXiv 2603.02615 (an RLM reproduction with three named failure modes), by mistake; "Wang et al. (P0–P7)" is arXiv 2611.13254. Only this documentation changed: no detector and no attribution rule changed.

**Wang et al. phases → stages (mapping proposed by the project lead on 2026-12-11; not the authors' mapping).** Wang et al.'s P0–P7 are operational phases of an agent trajectory (Table 1), not failure categories; the mapping places each stage of this scheme in the phase where its error enters.

| Wang et al. phase (Table 1) | Stage(s) of this scheme |
|---|---|
| P0 Scope and authorize | none |
| P1 Deliberate and decompose | D, S |
| P2 Dispatch and execute | S |
| P3 Observe and integrate | P, A |
| P4 Verify and decide | H, P |
| P5 Recover and escalate | H |
| P6 Terminate and hand off | H |
| P7 Audit and govern | none |

| Stage / flag | MAST | TRAIL | Wang et al. phase (proposed) |
|---|---|---|---|
| D coverage < 1 (context not split over sub-calls) | none (partial: FM-1.1 Disobey task specification) | none (partial: Context Handling Failures) | P1 |
| D keyword labelling | partial: FM-1.1 | partial: Tool Selection Error | P1 |
| S none | partial: FM-1.1 | Tool Selection Error | P1, P2 |
| S per line, S repeats | FM-1.3 Step repetition (repeats) | Resource Abuse | P1, P2 |
| S no label list / no definitions | partial: FM-2.4 Information withholding | partial: Task Orchestration Errors | P1, P2 |
| P wrong sub-call labels or counts | partial: FM-3.2 No or incomplete verification (the root does not check) | none (the sub-model's own error) | P3, P4 |
| A aggregation (counterfactual correct, code wrong; hand copy) | none (partial: FM-2.5 Ignored other agent's input, FM-2.6 Reasoning-action mismatch) | none (partial: Tool output Misinterpretation) | P3 |
| H answer ≠ code's value | FM-2.6 Reasoning-action mismatch | Instruction Non-compliance | P4, P5, P6 |
| H FINAL / FINAL_VAR misuse; answer-dict misuse; answer typed by hand | none | none (partial: Formatting Errors) | P4, P5, P6 |
| H default_answer, out of turns | FM-1.5 (termination conditions); FM-3.1 Premature termination | Timeout Issues (partial) | P4, P5, P6 |
| H truncated output | partial: FM-1.4 Loss of conversation history | Context Handling Failures | P4, P5, P6 |
| H repeated sub-call phase | FM-1.3 Step repetition; FM-3.3 Incorrect verification | Resource Abuse | P4, P5, P6 |
| H plan as answer | none | none (partial: Instruction Non-compliance) | P4, P5, P6 |

**Not covered by MAST or TRAIL** [Syn] (Wang et al.'s phases locate where an error enters but name no failure, so they cover every stage only as a place): aggregation of sub-call outputs (A), decomposition of the context over sub-calls (D), a plan given as the answer, and misuse of FINAL / FINAL_VAR (or of the library's answer dict). The overlaps above are partial: the taxonomies describe agents and multi-agent systems in general, not a root that must split a long context, call a sub-model and aggregate its outputs in code.

## 5. Automatic validation (replaces the human agreement check; written 2026-12-11 before any run on real traces)
The human agreement check of the first version (40 wrong runs, one annotator, κ) is **dropped** on the project lead's order of 2026-12-11. In its place, two automatic checks run on the primary sets (S1 16K, K131, G per dataset) with the detectors of `tools/stage_diagnosis.py` unchanged (`tools/stage_validation.py`; descriptive, no test, no decision).

**a. Oracle repair (offline).** For every wrong run, each repair is applied alone and the run is scored again by the registered answer form (`norm_answer` against the task's gold):
- **H:** the code's last value (Section 2, "code's last value") becomes the answer.
- **A:** the correct aggregation of the run's own sub-call outputs (the counterfactual of Section 2) becomes the answer.
- **P:** the sub-call outputs are replaced by gold labels, **only** where the code's rule is determinable: the counterfactual is computable (every in-scope line has a sub-call output) and the code's last value equals it (the code aggregates its sub-call outputs correctly). The code then gives the gold answer, which counts as rescued only if the run's final answer equals the code's value (the final step is kept). Every other run is recorded as **"needs a rerun"**, with no estimate.
- **Reported:** runs rescued per repair and set; the cross table of the primary stage (Section 3) against the first repair that rescues (order H, A, P, as the rule; else "needs a rerun" or "none"); the match rate (the primary stage's own repair rescues the run); accuracy points per repair = rescued runs / all runs of the set × 100.

**b. Error injection into real correct runs.** Every correct run of the primary sets, in the order (set, task, seed), with `random.Random(20261211)`; one mutant per run and mutation where it applies; the detectors run on the original and the mutant:

| Mutation | Change (in a copy) | Detector |
|---|---|---|
| M1 repeated sub-call phase | a copy of a random block that made sub-calls is appended | `H_repeat_phase` |
| M2 plan as answer | the final answer is replaced by one of three fixed plan texts (a "Step 1" list, a "First, …" sentence, three plain lines) | `H_plan_as_answer` |
| M3 answer typed by hand | a block assigns a wrong literal (count + 1, another phrase, another candidate label or another in-scope user) to `answer["content"]`; it becomes the answer | `H_answer_typed` (`H_answer_ne_code` reported beside it) |
| M4 label list removed | one random label is removed from every context sub-call prompt that named all labels | `S_no_label_list` |
| M5 keyword labelling | all sub-calls removed; a keyword-labelling block (one of three forms: keyword dict, `in` test, `re.search`) inserted first | `D_keyword` |

- **Precision** = flagged mutants / (flagged mutants + flagged originals); **recall** = flagged mutants / mutants. An original that is flagged may be a real occurrence, so precision is a lower bound [Syn]. M3–M5 use fixed templates, so their recall measures the detector on these forms only [Syn].
- Mutants are written only to `../analysis-raw/stage-mutation/` (outside the repository; never committed).

**Consistency check.** `tools/stage_validation.py` recomputes the primary-stage counts and stops (FAIL) if they differ from the output of `tools/stage_diagnosis.py`.

## 6. Tool and tests [obs]
- `tools/stage_diagnosis.py` (sha256 `91ca5cae3a80a1b278aeedca43f4f8563e442cb8e18e58074d29abebefdceb33` with `RUN = False`; before: `e46aa300…`, see the amendment below): detectors and rule above; `RUN = False` (exit 3 before reading any file); with `RUN = True` it reads the sets of Section 1 (primary and secondary 4B sets; G per dataset), the OOLONG shards for the tasks, and writes aggregates only (stage counts among wrong runs, flag counts among wrong and correct runs, mean coverage, sub-call accuracy), with an output scan for label names and questions.
- `tools/test_stage.py` (sha256 `8515a2c6edf932a9c45ebc11c98982f2d1707d6b93d6380695938915e965684a`): 16 of 16 PASS on synthetic traces with made-up labels and lines, one test per branch of the rule (H, A per-line, A counts with hand copy, P per-line, P counts, D coverage, D keyword, unknown), the H-type flags, the detectors' positive and negative cases, a user-scoped task, the summary, the guard, the answer-dict submission, and the real-data path (`make_task`, `load_run`) on made-up files in the runner's format.
- **Amendment (2026-12-11, before any run on real traces):** the output key of G was "G:<dataset>"; for one dataset the name is also a label name, so the tool's own output scan would refuse the output (checked by a scan of the key strings only). The keys are now neutral codes `G:ag`, `G:ya`, `G:sp` (`G_CODES`); no detector, rule or set changed; `tools/test_stage.py` 16 of 16 PASS after the change.
- `tools/stage_validation.py` (sha256 `2a10585c735b2a75c5a851481e36c6edc444597852f59bafaf293f3820693a1a`): Section 5 (a, b) and the per-run aggregates of `results/stage-diagnosis-d1.md`; pins `tools/stage_diagnosis.py` by the sha256 above (read with `RUN = False`).
- `tools/test_stage_validation.py` (sha256 `5611fe947b0f9a46258ec5dc1d85a14e63b7ce4d2a34ad4502413b09ebe0f1f3`): 9 of 9 PASS on synthetic traces (V1–V4 each repair and "needs a rerun", V5 cross table and match rate, V6 each mutation flags its detector and leaves the original unchanged, V7 mutations that do not apply, V8 precision and recall counts, V9 the sha256 pin).
- Running on real traces: ordered by the project lead on 2026-12-11 (one run of each tool).

## Follow-up 1 (design; written 2026-12-11 before the run)
Ordered by the project lead on 2026-12-11 after the first run ([results/stage-diagnosis-d1.md](../results/stage-diagnosis-d1.md)). Offline, descriptive; one run of `tools/stage_followup1.py` on the 458 diagnosable primary runs; one rerun only if it crashes before any output (recorded as a deviation). The detectors and the rule of Sections 2–3 are not changed; `tools/stage_diagnosis.py` and `tools/stage_validation.py` are pinned by sha256.

1. **Correct / wrong from the registered score.** A run is correct iff its registered score is 1.0 (the row's `score`), no longer the tool's answer form (they differ on 8 of 458 runs). The primary stage of each wrong run follows the rule of Section 3 on the tool's detectors (H if the correct value was in the REPL, else A if `A_cf_correct`, else P if `P_wrong_in_scope`, else D if `D_coverage_lt_1` or `D_keyword`, else unknown). The primary-stage table and the flag table (correct against wrong runs) are recomputed. Check: where both sources agree, the stage equals the first run's (else FAIL). Deviation from the first run: the correctness source.
2. **D counterfactual.** Read set of a run = the context lines in any completed sub-call prompt (`lines_in`), plus all lines if the run labels by keyword / regex in code (`D_keyword`; such code is taken to process every line [Syn]), plus the in-scope lines too short to match (< 8 characters) when every matchable in-scope line was read. Gold labels on the read in-scope lines, aggregated by the question's rule (`answer_of`): a comparison is decided on the read lines; a count counts only the read lines, **with no scaling**. For each wrong run: **read nothing** in scope / **read-set answer wrong** (the error is in reading too little) / **read-set answer right** (the error is after reading). By set, by question kind (comparison = `compare_two`, `count_one`, other), and by primary stage. Sensitivity: the read set plus the lines shown in REPL output.
3. **Accuracy by workflow level**, by question kind, with the registered score. Context sub-call = completed sub-call whose prompt holds at least one context line. **W0**: no context sub-call and no keyword labelling; **W1**: keyword labelling, no context sub-call; **W2**: context sub-calls, coverage < 1; **W3**: context sub-calls, coverage = 1. Coverage groups 0, (0, 0.5), [0.5, 1), 1. Each cell: runs, correct, accuracy; chance by (a) the uniform choice among the valid answers (mean over runs of 1 / number of valid answers: comparison 3, count_one in-scope lines + 1, argmax / argmin the candidates, two_user 2, most_user_label the in-scope users) and (b) the most frequent gold answer of the cell (its share; chosen after seeing the cell, so optimistic).
4. **Runs without a completed sub-call** (`S_none`): cause from the results row (`subcalls_attempted`, `subcalls_completed`, `subcalls_failed`, error exception types) and the code: completed per row but not in the trajectory; failed with none completed (timeout / other exception); attempted but neither completed nor failed (abandoned); a sub-call function (`llm_query`, `llm_query_batched`, `rlm_query`, `rlm_query_batched`) written in code but never attempted; never written. Also: runs with blocked sub-calls, run status, correct runs.

Tool: `tools/stage_followup1.py` (sha256 `4c79c70a5770f9422351f6644254e4aecd40fd895e6bec71fba7425f060ea8ef`); tests `tools/test_stage_followup1.py` (sha256 `d9245c607aef9a0d2f7ebde8ecf3904129cdbe9dcc1ad4c1710ca677db65d50a`), 9 of 9 PASS on synthetic traces. Output `outputs/stage_followup1.json` (aggregates only; output scan for label names and questions).

## OOLONG-Pairs (design; written 2026-12-11 before the run)
Ordered by the project lead on 2026-12-11 for the d1 runs of [oolong-pairs-d1.md](oolong-pairs-d1.md). The detectors were written for single-label answers; **no earlier definition changes**. Tool: `tools/opd1_analysis.py` (sha256 `26d0d0fd6f765e670ca56e3b1b292cbfc290356ebc105d5a283ecaa6a934c890`; pins `tools/stage_followup1.py`, which pins the two earlier tools); tests `tools/test_opd1_analysis.py` (sha256 `5e20a7a4aa98cf4894e38cb00d1548cdc734357dde8e93475047b22bdf96a343`), 7 of 7 PASS on synthetic data. One run; one rerun only if it crashes before any output (recorded as a deviation).
- **Task:** window 0 at 32K, every line in scope, the 6 labels, a pseudo rule (kind "pairs") so that the single-answer parts of `diagnose()` (answer form, `A_cf_correct`, `A_code_ne_cf`, `A_hand_copied`, the stage rule) stay inert and are not reported.
- **Coverage of in-scope lines**, `D_*` and `S_*` flags, `P_wrong_in_scope`, `P_not_evaluable`: as defined in Section 2.
- **Sub-call label accuracy:** per-line labels read from sub-call replies against gold, when readable (Section 2, "per-line accuracy").
- **D counterfactual:** gold labels on exactly the lines the run read (the read set of Follow-up 1: context lines in completed sub-call prompts, all lines for keyword / regex code, short lines when every matchable line was read); the pairs are built by the query's rule from those lines only (users with no read line drop out); F1 against the gold pairs.
- **A counterfactual:** the run's own per-line sub-call labels (lines without one are left out); pairs by the query's rule; F1. "Not computable" if no line has a per-line label (count replies cannot give pairs).
- **H flags as before:** `H_answer_typed`, `H_answer_dict_misuse`, `H_default_answer`, `H_truncated`, `H_out_of_turns`, `H_repeat_phase`, `H_final_misuse`, `H_final_var_misuse`. Two flags compare a single answer and get a pair form: `H_plan_as_answer_pairs` (code fence, "llm_query" or a plan marker at the start, or ≥ 3 non-empty lines and **no pair** parsed; the single-answer form would flag every pair list) and `H_answer_ne_code_pairs` (the code's last value holds ≥ 1 pair and its pair set differs from the answer's).
- **Continuous score:** flags compared between runs with F1 ≥ 0.5 and F1 < 0.5; mean and median F1 per workflow level W0–W3 (Follow-up 1 definitions).
- **Check:** the pair builder must reproduce the gold file on the gold labels of window 0 (20 of 20), else FAIL.
- **Scoring** (registration, unchanged): see [oolong-pairs-d1.md](oolong-pairs-d1.md) "Scoring"; runs without a row count F1 = 0 in the intention-to-treat mean and are reported separately.

## 8B root (descriptive) (design; written 2026-12-16 before the run)
Ordered by the project lead on 2026-12-16. **Question:** does a larger root (Qwen3-8B) read the context more and delegate more to sub-calls than the 4B root? Offline, descriptive, no test and no p-value. One run of `tools/stage_8b.py`; one rerun only if it crashes before any output (recorded as a deviation).

**Inventory [obs]** (results rows with depth 1 and arm "lib", counted 2026-12-16; "Qwen3-8B" row of Section 1):

| | 8B | 4B S1 16K (primary) | 4B Step A 16K (secondary) |
|---|---|---|---|
| Source (Kaggle version) | `outputs/m8b2_s{1,2,3}/m8b2` (22–24; second model (c'), [results/second-model-cprime.md](../results/second-model-cprime.md)) | `outputs/kb/kb`, `outputs/kb2/kb2` (27, 28) | `outputs/stepA` (7) |
| Runs; tasks × seeds | 160; 40 × 1–4 | 160; 40 × 1–4 | 160; 40 × 1–4 |
| Tasks | the 40 h40 tasks (OOLONG-synth trec_coarse, 16,384 tokens, 2 context windows) | same 40 | same 40 |
| Status | ok 152, `TimeoutExceededError` 8 | ok 160 | ok 160 |
| Trajectories with > 1 record | 160 / 160 | 160 / 160 | 160 / 160 |
| Root model = sub-call model | `Qwen/Qwen3-8B` `b968826d…`, non-thinking | `Qwen/Qwen3-4B-Instruct-2507` `cdbee75f…` | same as S1 |
| Prompt | library depth-1 prompt (`RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM`, `third_party/rlm` `d04208a`) | same | same |
| vLLM `max_model_len` | 32,768 | 32,768 | 32,768 |
| Iterations; root / sub-call `max_tokens`; REPL cut | 12; 2,048 / 1,024; 20,000 characters | same | same |
| Sampling | temperature 0.7 / top_p 0.8 / top_k 20 | same | same |
| Task limit | 900 s **enforced** at depth 1 ((c'): after 900 s each new sub-call gets a fixed error text, no new iteration; `task_limit_enforced_s` 900) | not enforced (no deadline guard; `tools/deadline_guard.py` dates from 2026-12-13) | not enforced |
| Client / sub-call socket timeout | 900 s / 900 s (R9) | 600 s / 300 s | not recorded |

**Design (fixed before the run):**
- **Tool:** the existing tools unchanged, called through `tools/stage_8b.py`. It pins `tools/stage_followup1.py` (`4c79c70a…`), which pins `tools/stage_validation.py`, which pins `tools/stage_diagnosis.py`. It calls only their functions: `make_task`, `load_run`, `diagnose`, `summarize`, and Follow-up 1's `per_run` and `summarize`. No detector, rule or definition changes.
- **Row selection:** as `stage_diagnosis.run`.
- **Tasks:** only tasks with runs in all three sets (all 40 expected; otherwise FAIL). Runs of task kinds without a computable answer are "not diagnosable", as before.
- **Correct / wrong:** the registered score of each run (Follow-up 1, item 1). The 8B rows with `TimeoutExceededError` count with their recorded score.
- **Reported per set:**
  - runs without a completed sub-call (`S_none`) and runs that never wrote one (Follow-up 1 causes);
  - mean coverage;
  - W0–W3 shares, and accuracy per level with the chance columns;
  - H flags (`H_answer_ne_code`, `H_plan_as_answer`, `H_repeat_phase`, `H_default_answer`, `H_out_of_turns`, `H_truncated`) over all and over wrong runs;
  - completed context sub-calls per run (`n_calls`) and, from the rows, attempted / completed sub-calls;
  - sub-call label accuracy where evaluable (`subcall_label_accuracy`, `subcall_chunk_exact`);
  - primary stages of wrong runs;
  - over all rows of a set: the OOLONG official score (mean registered score × 100) and the fully correct share.
- **Checks (else no output):**
  - the 4B summaries equal the stored outputs (`outputs/stage_diagnosis.json` for S1 16K and Step A; `outputs/stage_followup1.json` for S1 16K);
  - output scan for label names and questions.
- **Limits, to be repeated with the result:** every configuration difference in the table above. In particular, the 8B sub-calls are also answered by the 8B, so sub-call label accuracy is the 8B's, not a property of the root. The 8B runs had an enforced 900 s limit and longer timeouts, and ran in other sessions on other dates. This is a description of two stored samples, not a test of model size.

Tool: `tools/stage_8b.py` (`RUN = False`); tests `tools/test_stage_8b.py`, 5 of 5 PASS on synthetic rows (`experiments/rlm-repro/outputs/stage_8b_test.txt`). Output `experiments/rlm-repro/outputs/stage_8b.json` (aggregates only).

**Run (2026-12-16):** once, after the design commit `8768b4b`; run version sha256 `373ffef5…` (only `RUN = True` changed); exit 0; checks passed; results in [results/stage-diagnosis-8b.md](../results/stage-diagnosis-8b.md).
