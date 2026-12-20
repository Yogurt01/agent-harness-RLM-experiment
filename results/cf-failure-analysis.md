# Why the coverage gate (CF) failed — EXPLORATORY analysis (2026-12-21)

**EXPLORATORY.** Everything in this file was defined and counted **after** the coverage-gate result (STOP, [coverage-gate.md](coverage-gate.md)) and the B1 re-run result ([b1r-rerun.md](b1r-rerun.md)) were known. No number here is a registered test, and nothing here supports a GO. p-values are not computed. The purpose is to understand the failure before a new attempt. Offline only: stored runs, no model call, no Kaggle.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Definitions (written before any count of this analysis)
**Data.** Stored runs only: CF and B2 on S1 (kernels `cg-cf-oolong`, `cg-b2-oolong`; 160 each) and on CodeQA (`cg-cf-codeqa`, `cg-b2-codeqa`; 76 each); B1' on S1 (`b1r-s12` + `b1r-s34`; 160; same runner as B2 and CF); B1 on CodeQA (CodeQA d1 kernels k1 / k2; 76; library prompt, the runner CF was built from). Raw files in `../analysis-raw/` (not committed). Tool: `experiments/rlm-repro/tools/cf_failure.py`; output `experiments/rlm-repro/outputs/cf_failure.json` (aggregates and task codes only).

**Turns.** A turn is one root iteration (1 to 12). Turn t of a run = the trajectory record with `iteration` t; the extra record without code that the library logs for the default answer is not a turn. A **check** is a turn in which a code block submitted an answer (`answer["ready"] = True`); for CF and B2 the checks are the stored gate records (`coverage_gate.checks`); for B1' and B1 (no gate) the check is the turn whose logged `final_answer` is set. A **prompt** is a CF check with action `prompted`. **Turns left** after a prompt at turn t = 12 − t (the turns in which the root can still act).

**Gate coverage (the registered measure, recomputed).** The gate's own algorithm (`tools/cg_build.py` E1 = `cqd1_analysis.find_runs`): share of context characters inside a verbatim run of ≥ 200 characters shared with (a) a completed sub-call prompt of turns ≤ t or (b) the shown REPL output (`"\n" + stdout`, `"\n" + stderr`, cut at 20,000) of turns < t. Recomputed from the trajectories and checked against every stored B2 and CF check (cov_sub, cov_out, cov_any at 4 decimals) before use.

**Answer contents.** The content of a check = `locals["answer"]["content"]` of the last code block of that turn (in memory only; never printed or stored). *Amended 2026-12-21, after the validation check and before any A1–A7 count was read:* for a check whose logged `final_answer` is set (an accepted check), the content is that `final_answer`, because in 1 of 506 accepted checks the root changed `answer["content"]` after setting `ready` (the library keeps the value at the moment `ready` is set); a prompted check keeps the locals content (the gate cleared its `final_answer`). Scored with the runner's `oolong_synth_score` (S1, official score with partial credit) or `cqd1_score` official reading (CodeQA, 1 / 0). Checked before use: the content of the last accepted check scores equal to the row's stored score (S1) / to the stored response's score (CodeQA), and consecutive contents reproduce the stored `answer_changed_after_prompt`.

**A1 (when).** Turn of the 1st and of the 2nd prompt (distribution); turns left after each prompt; prompts with ≤ 2 turns left (t ≥ 10); runs with at least one such prompt.

**A2 (what the root did in the turn after a prompt).** For a prompt at turn t, turn t + 1 gets exactly one code, the first that applies in this order:
1. **(vi) no next turn:** turn t + 1 does not exist (the run stopped: deadline guard, time-out or turn limit).
2. **(iii) sub-call on unread context:** turn t + 1 has a completed sub-call, and its sub-call prompts newly cover ≥ 1% of the context that was not covered by anything the root had seen before turn t + 1 (sub-call prompts of turns ≤ t, shown output of turns ≤ t). "Newly cover" = gate coverage (characters, runs ≥ 200) or, on S1 only, context lines (below), whichever is larger.
3. **(iv) sub-call on read context:** turn t + 1 has a completed sub-call, but not (iii).
4. **(v) code error:** turn t + 1 has at least one code block, and every code block's stderr holds a Python error (`Traceback`, or a line matching `\w+(Error|Exception)\b`); no completed sub-call.
5. **(ii) reads more context without a sub-call:** no completed sub-call, and the code of turn t + 1 uses the name `context` (AST name; regex `\bcontext\b` if the code does not parse), or its shown output newly covers ≥ 1% of the context (characters or, S1, lines).
6. **(i) resubmits the same answer:** none of the above, and turn t + 1 is a check whose content equals the prompted content.
7. **(vii) other:** none of the above (for example no code block, a changed answer without reading, or code that only uses earlier variables).

Besides the code, each prompt gets an **outcome** of turn t + 1: submitted the same answer, submitted a changed answer, or no submission in t + 1.

**S1 context lines.** The context lines of an OOLONG task (`subcall_repeat_analysis.parse_lines` on the labelled context; the question text of each line, normalised and ≥ 8 characters, as `stage_diagnosis.lines_in`). A line is seen by a text if its normalised text occurs in it. Line coverage = share of these lines seen by any of the texts. This measure does not need runs of 200 characters.

**A3 (changed answers).** For each prompt after which the next check's content differs: score before (the prompted content) and after (the next check's content): better, worse or same score. Also per run: the score of the first check's content (the answer CF would have returned without the gate) against the run's final score.

**A4 (default answers).** CF runs that ended with the library's default answer, by first applying cause: (a) **guard or time-out:** `guard_stop` set or status `timeout`; (b) **out of turns after a prompt:** the run had ≥ 1 prompt and reached 12 turns without an accepted check; (c) **other:** neither (for example never submitted an answer, as can happen in B2). The same for B2. For CF default answers, the B2 run with the same task and seed: also a default answer or not.

**A5 (CodeQA, reading almost all of the code).** CF and B2 CodeQA runs with end gate coverage ≥ 0.80. Per run: context sub-calls (completed sub-calls whose prompt holds a ≥ 200-character context run); a **synthesis sub-call** = a completed sub-call without a ≥ 200-character context run whose prompt holds a verbatim run of ≥ 100 characters of an earlier sub-call reply of the same run; **a sub-call letter** = any sub-call reply from which `cqd1_score.read` gives a letter; **answer = sub-call letter** = the run's answer letter equals the letter of the last such reply. Also: first-check coverage, end coverage, answer changed after a prompt, correct or not.

**A6 (the gate's trigger on B1').** For every B1' S1 run (and B1 CodeQA run) with a check: gate coverage at its check (the same recomputation), whether CF's rule would have prompted (coverage < 0.90 and turn < 12), turns left at the check; the root's reaction is not simulated. Beside B2 (stored passive records). Also S1 line coverage at the check for both.

**A7 (what the measure counts).** Counted as seen: completed sub-call prompts (verbatim runs ≥ 200 characters) and shown REPL output of earlier turns (cut at 20,000 characters). Not counted: code that searches or slices `context` without printing it, sub-call prompts that carry context in pieces shorter than 200 characters or reformatted, failed sub-calls, and the output of the answering turn itself. On a **fixed sample** (the first 20 run ids in sorted order of CF S1 and of CF CodeQA) and, as a check, on all CF runs:
- **read, not counted:** S1: line coverage − gate coverage ≥ 0.20 (end of run); both benchmarks: coverage with runs ≥ 100 characters − coverage with runs ≥ 200 characters ≥ 0.05; and code that searches the whole context (`cqd1_analysis.whole_scan`) in a run with gate coverage < 0.90;
- **counted, not processed:** a completed sub-call whose prompt contributes ≥ 1% of the gate coverage and whose reply used ≥ 1,024 output tokens (the sub-call `max_tokens`, so the reply was cut).
Only run codes (task code + seed) are reported.

*Added 2026-12-21, after the A1–A7 counts were read (no definition changed):* run-level aggregates of the same codes for the ranking (prompted runs; runs with no (iii) after any prompt; runs with no sub-call after any prompt; runs whose answer never changed; runs accepted at the prompt cap with an unchanged answer; runs with a prompt at ≤ 2 turns left; runs ending in the default answer; runs with end gate coverage ≥ 0.90; runs whose final score is above or below the first answer's).

## Validity of the reconstruction [obs]
Counted by `tools/cf_failure.py` before any A1–A7 number (output `experiments/rlm-repro/outputs/cf_failure.json`, `checks`):

| Set | Runs | Stored checks reproduced (cov_sub, cov_out, cov_any) | Accepted answers scoring as stored | Runs whose `answer_changed_after_prompt` is reproduced |
|---|---|---|---|---|
| CF S1 | 160 | 437 of 437 | 146 of 146 | 160 of 160 |
| B2 S1 | 160 | 155 of 155 | 155 of 155 | 160 of 160 |
| B1' S1 | 160 | 151 of 151 (B1' runs carry a passive gate record: arm B1R is in `CG_ARMS`) | 151 of 151 | 160 of 160 |
| CF CodeQA | 76 | 106 of 106 | 54 of 54 | 76 of 76 |
| B2 CodeQA | 76 | 69 of 69 | 69 of 69 | 76 of 76 |
| B1 CodeQA | 76 | – (no gate record; same algorithm) | 72 of 72 | – |

**CF and B2 are identical up to the first answer** [obs]: the first check of a CF run has the same turn and the same content as the B2 run with the same task and seed in **153 of 154** S1 pairs (1 differs; 6 pairs without a check in one arm) and **68 of 68** CodeQA pairs (8 without). So CF − B2 is, run by run, the effect of what happened after the first prompt.

## A1. When the prompts came [obs]
| | CF S1 | CF CodeQA |
|---|---|---|
| Runs prompted / prompts | 147 / 291 | 33 / 52 |
| Turn of the 1st prompt | 1: 18, 2: 48, 3: 26, 4: 15, 5: 14, 6: 10, 7: 9, 8: 3, 9: 2, 10: 2 | 3: 3, 4: 5, 5: 4, 6: 3, 7: 5, 8: 3, 9: 3, 10: 5, 11: 2 |
| Turn of the 2nd prompt | 2: 14, 3: 19, 4: 25, 5: 20, 6: 20, 7: 15, 8: 12, 9: 11, 10: 2, 11: 6 (144) | 5: 3, 7: 3, 8: 1, 9: 3, 10: 3, 11: 6 (19) |
| Turns left after a prompt | 11: 18, 10: 62, 9: 45, 8: 40, 7: 34, 6: 30, 5: 24, 4: 15, 3: 13, 2: 4, 1: 6 | 9: 3, 8: 5, 7: 7, 6: 3, 5: 8, 4: 4, 3: 6, 2: 8, 1: 8 |
| Prompts with ≤ 2 turns left | 10 of 291 (3.4%) | 16 of 52 (30.8%) |
| Runs with such a prompt | 9 of 147 (6.1%) | 16 of 33 (48.5%) |

On S1 the root answers early (92 of 147 first prompts at turns 1–3), so most prompts left many turns; on CodeQA almost half of the prompted runs were prompted with ≤ 2 turns left.

## A2. What the root did in the turn after a prompt [obs]
| Code | CF S1 (291 prompts) | CF CodeQA (52) |
|---|---|---|
| (i) resubmits the same answer (no reading, no sub-call) | 32 (11.0%) | 4 (7.7%) |
| (ii) reads more context without a sub-call | **172 (59.1%)** | 10 (19.2%) |
| (iii) sub-call on unread context (≥ 1% new) | **5 (1.7%)** | 11 (21.2%) |
| (iv) sub-call on read context (< 1% new) | 33 (11.3%) | **26 (50.0%)** |
| (v) code error only | 4 (1.4%) | 0 |
| (vi) no next turn | 1 (0.3%) | 1 (1.9%) |
| (vii) other | 44 (15.1%) | 0 |
| Outcome of the next turn: no submission / same answer / changed answer / no turn | 195 / 79 / 16 / 1 | 44 / 6 / 1 / 1 |
| Next turn was the 12th | 6 | 8 |

Code × outcome, S1: (ii) 134 no submission, 31 same, 7 changed; (i) 32 same; (iv) 15 / 14 / 4; (iii) 2 / 2 / 1; (vii) 40 no submission, 4 changed; (v) 4 no submission. CodeQA: (iv) 26 no submission; (iii) 9 / 1 / 1; (ii) 9 / 1 / 0; (i) 4 same.

**Per run** (prompted runs; `runs_summary`):

| | CF S1 (147) | CF CodeQA (33) |
|---|---|---|
| No (iii) after any prompt | 142 (96.6%) | 23 (69.7%) |
| No sub-call at all after any prompt | 121 (82.3%) | 8 (24.2%) |
| Answer never changed after a prompt | 102 (69.4%) | 31 (93.9%) |
| Accepted at the prompt cap with an unchanged answer | **96 (65.3%)** | 11 (33.3%) |
| End gate coverage ≥ 0.90 | 1 | 9 |

## A3. Did changed answers get better? [obs]
| | CF S1 | CF CodeQA |
|---|---|---|
| Prompts after which the next answer changed | 51: better 22, worse 15, same score 14 | 2: better 1, worse 1 |
| Runs with a check: final vs first answer | 154: better 19, worse 15, same 120 | 68: better 2, worse 1, same 65 |
| Mean official score of the first answers (gate off) | 25.364 (= B2) | 22.368 (= B2, 22.37) |
| Mean final score (CF) | 28.447 | 23.684 |
| Final − first (points) | +3.083 | +1.316 |

The whole CF − B2 difference of the registered test (+3.0825 on S1, +1.32 on CodeQA; [coverage-gate.md](coverage-gate.md)) is the net of 19 runs that improved and 15 that got worse on S1, and of 2 against 1 on CodeQA.

## A4. Why the default answers increased [obs]
| | CF S1 | B2 S1 | CF CodeQA | B2 CodeQA |
|---|---|---|---|---|
| Runs ending with the default answer | 14 | 5 | 22 | 7 |
| (a) guard or time-out | 2 | 0 | 2 | 0 |
| (b) out of turns after a prompt | 6 | 0 | 13 | 0 |
| (c) other (never submitted an answer: 0 checks) | 6 | 5 | 7 | 7 |
| B2 run with the same task and seed: also default / answered | 5 / 9 | – | 7 / 15 | – |

The added default answers (9 on S1, 15 on CodeQA) are mainly runs that ran out of turns after a prompt (6 and 13) and the guard / time-out runs (2 and 2).

## A5. CodeQA: reading almost all of the code [obs]
| Runs with end gate coverage ≥ 0.80 | CF | B2 | B1 |
|---|---|---|---|
| Runs | 42 of 76 | 34 of 76 | 5 of 76 |
| Correct | 8 (19.0%) | 5 (14.7%) | 2 |
| Already ≥ 0.80 at the first answer | 33 | 34 | 4 |
| Prompted / answer changed after a prompt | 9 / 2 | – | – |
| Median context sub-calls | 15 | 14.5 | 4 |
| With a synthesis sub-call | 13 | 10 | 1 |
| With a sub-call reply that names a letter | 29 | 24 | 1 |
| Answer = the letter of the last such reply | 20 | 17 | 1 |
| Answer unreadable / default answer | 2 / 2 | 2 / 0 | 0 / 1 |

The runs that read most of the code are **less** often correct (CF 19.0%, B2 14.7%) than all runs (CF 23.68%, B2 22.37%). Most of them read the code before any prompt (33 of 42). Fewer than a third have a synthesis sub-call (13 of 42). About half answer with the letter of the last sub-call reply that names one (20 of 42).

## A6. How often CF's rule would fire on B1' [obs]
Gate coverage at the first check, recomputed (B1' and B2 S1 also from their stored passive records). The root's reaction is not simulated.

| | B1' S1 | B2 S1 | B1 CodeQA | B2 CodeQA |
|---|---|---|---|---|
| Runs answered (with a check) | 151 of 160 | 155 of 160 | 72 of 76 | 69 of 76 |
| Would be prompted (coverage < 0.90, turn < 12) | **141 (93.4%)** | 148 (95.5%) | **67 (93.1%)** | 33 (47.8%) |
| Gate coverage at the check: mean; median | 0.0954; 0.0638 | 0.0619; 0.0 | 0.1048; 0.0048 | 0.5056; 0.4814 |
| Gate coverage ≥ 0.90 | 7 | 6 | 4 | 34 |
| S1 line coverage at the check: mean; ≥ 0.90 | 0.2829; **38** | 0.1184; 15 | – | – |
| Turns left at the check ≤ 2 | 13 | 3 | 3 | 12 |
| Turns left at the check ≥ 9 | 71 | 94 | 17 | 11 |

B1' answers later than B2 (fewer runs answer with ≥ 9 turns left). By the gate's measure it would be prompted about as often as B2 (93% against 96%), but it has seen far more of the context by lines (38 runs with line coverage ≥ 0.90 against 15). On CodeQA, B1 reads less code before answering than B2 (median gate coverage 0.0048 against 0.4814).

## A7. What the measure counts [obs]
**Counted as seen:** completed sub-call prompts (verbatim runs ≥ 200 characters) and the shown REPL output of earlier turns (cut at 20,000). **Not counted:** code that searches or slices `context` without printing it, context sent in pieces shorter than 200 characters or reformatted, failed sub-calls, and the answering turn's own output.

| | CF S1 sample (20) | CF S1 all (160) | CF CodeQA sample (20) | CF CodeQA all (76) | B1' S1 all (160) |
|---|---|---|---|---|---|
| Read, not counted: line − gate coverage ≥ 0.20 | 2 | 16 | – | – | 34 |
| Read, not counted: coverage with runs ≥ 100 − runs ≥ 200 ≥ 0.05 | 1 | 10 | 0 | 0 | 8 |
| Read, not counted: whole-context search in code, gate coverage < 0.90 | 13 | 99 | 4 | 5 | 78 |
| Read, not counted: any of the three | 13 | 101 | 4 | 5 | 97 |
| Counted, not processed: a cut sub-call reply on a prompt adding ≥ 1% | 0 | 8 | 3 | 17 | 5 |
| Mean gate coverage / runs ≥ 100 / line coverage (end) | 0.1099 / 0.1266 / 0.1648 | 0.0798 / 0.1055 / 0.1545 | 0.5103 / 0.5146 / – | 0.5841 / 0.5861 / – | 0.0939 / 0.1138 / 0.2865 |
| Sub-calls carrying context lines but no ≥ 200-character run (runs with any) | 48 (1) | 620 of 709 (35) | 0 | 0 | **11,331 of 13,988 (76)** |

Sample run codes with their flags are in `outputs/cf_failure.json` (`A7.<set>.sample_runs`). On S1, B1' sends most context to sub-calls one short line at a time: these lines are seen but not counted. On CodeQA the measure is stable (runs ≥ 100 ≈ runs ≥ 200), but 17 CF runs count chunks as seen whose sub-call reply was cut at 1,024 tokens. The S1 line coverage here (all context lines, prompts and output) is not the stage diagnosis's line coverage (in-scope lines, sub-call prompts only).

## Conclusion of part A: causes ranked by runs affected [Syn]
Each line names a cause and the runs it affects (S1; CodeQA). The causes overlap; the counts are not additive.

1. **The prompt did not make the root delegate the unread part:** no (iii) after any prompt in 142 of 147 prompted S1 runs and 23 of 33 CodeQA runs. On S1, 172 of 291 next turns read context in code without a sub-call (ii).
2. **The root re-confirmed, and the cap accepted the answer:** 96 of 147 S1 runs and 11 of 33 CodeQA runs were accepted at the cap with an unchanged answer; the note itself offers this exit ("If it does not, confirm the answer…").
3. **The base prompt delegates little** (B2): B2 S1 runs without a completed sub-call 108 of 144 diagnosable runs, against B1' 58 ([b1r-rerun.md](b1r-rerun.md)). The gate fired in 147 of 154 answered S1 runs and could not turn a non-delegating root into a delegating one (cause 1).
4. **On S1 the measure misses reading by short lines:** 16 CF runs and 34 B1' runs with line coverage at least 0.20 above gate coverage; B1' sends 11,331 of its 13,988 sub-calls as context pieces without a 200-character run. On CodeQA 0 runs. (Whole-context search in code, 99 CF S1 runs, is not reading by the gate's definition, and the note says so.)
5. **More reading did not give better answers:** S1 changed answers 22 better and 15 worse (runs 19 against 15); on CodeQA the runs that read ≥ 80% of the code were correct in 8 of 42 (19.0%), below the arm's 23.68%.
6. **Late prompts and the 12-turn budget:** default answers after a prompt in 8 of 147 S1 runs and 14 of 33 CodeQA runs (out of turns 6 and 13, guard 2 and 2); prompts with ≤ 2 turns left in 9 and 16 runs.

## Limits
- **Limit:** exploratory and post hoc: the codes, thresholds (1% new coverage, line − gate ≥ 0.20, runs ≥ 100, 0.80) and the ranking were set after the CF result was known; no p-value, no GO.
- **Limit:** A2 codes one turn only (the turn after the prompt); reading that starts later is not coded, and one turn can do several things (the precedence order decides).
- **Limit:** the S1 line measure matches the normalised question text of a line; reformatted lines (other quoting, numbering, truncation) count as unseen, short texts (< 8 characters) are not matched.
- **Limit:** "read, not counted" by whole-context search counts code that touched every line, not that the root understood it; it is listed but not ranked as a measurement error.
- **Limit:** A3 compares the answer content before and after a prompt by the registered scorer; the first-answer counterfactual ignores that the root's later turns would not have happened.
- **Limit:** A5's synthesis and letter detectors are verbatim and letter rules; a synthesis that paraphrases earlier replies, or an answer that follows a sub-call without naming its letter, is missed.
- **Limit:** A6 counts when the gate would fire on B1'; the root's reaction to a prompt is not simulated, so it says nothing about the effect.
- **Limit:** the A7 sample is 20 runs per set (first 20 run ids, 5 S1 tasks); the full-set numbers are given beside it.
- **Limit:** one model (Qwen3-4B-Instruct-2507), two benchmarks; S1 has 40 tasks from 2 context windows, CodeQA 19 tasks.
- **Limit:** B1 on CodeQA comes from the CodeQA d1 kernels (other sessions and runner version); B1' exists for S1 only.

## Files
`experiments/rlm-repro/tools/cf_failure.py` (sha256 `d3fc5ca6a40bf72d0eabb55b3b83bbcef810c99801cd61c1dc9e309ac885fab6`); `experiments/rlm-repro/outputs/cf_failure.json` (sha256 `2b7a4cbc01d7636d69dbba7ee012ab9ebb6d873f34055e29a3d60a59792782a1`), `.exit`, `.stderr`, `.when`. Fix options: [docs/cf-fix-options.md](../docs/cf-fix-options.md); draft registration: [docs/cf2-draft.md](../docs/cf2-draft.md).
