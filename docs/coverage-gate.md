# Coverage gate: one general harness change — REGISTRATION DRAFT 2026-12-14

**Status:** written on the project lead's order of 2026-12-14 ("try ONE general change to the harness"). Registration text, tools and tests only: **not approved, no Kaggle push, no run**. The approval needs a separate commit and order. **Revision 1 (2026-12-14, project lead's order, before approval):** the primary OOLONG measure is the official score with partial credit (d1 = 40.330); fully correct (d1 = 38.125) becomes secondary; T1, T2, Holm and the three GO conditions are unchanged apart from the scale; a note under the sensitivity table; the two gate decisions below are accepted by the lead. Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by a tool named here.

**Reliability statements (from CLAUDE.md):**
- The depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

**Question.** Does a task-agnostic check in the harness — the answer is not accepted while less than 90% of the context has been seen, at most twice per run — raise the official OOLONG score (partial credit) of depth-1 RLM runs of Qwen3-4B-Instruct-2507 on OOLONG S1 16K, without lowering CodeQA accuracy by more than 5 points? [Hyp] Motivation: in the stored d1 runs most wrong answers come from runs that read little of the context (S1: 40.3% of the diagnosed runs never wrote a sub-call, mean coverage of in-scope lines by sub-call prompts 0.4541; CodeQA: 21.1%, mean character coverage by sub-call prompts 0.1044, with shown output 0.1227; [results/codeqa-d1.md](../results/codeqa-d1.md), comparison table) [Src].

## Arms
| Arm | System prompt | Gate | Runs |
|---|---|---|---|
| **B1** | the library's `RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM` (`third_party/rlm` `d04208a`), metadata message unchanged | none | stored: S1 = versions 27/28 arm "lib" (`outputs/kb/kb`, `outputs/kb2/kb2`; 160 runs); CodeQA = the CodeQA d1 kernels k1/k2 (`../analysis-raw/codeqa-d1/`; 76 runs) |
| **B2** | the paper's Qwen3-8B prompt (1d), answer submission adapted to the library (below) | passive (coverage recorded at each answer, never changes it) | new: 160 S1 + 76 CodeQA |
| **CF** | B2 | **coverage gate** (below) | new: 160 S1 + 76 CodeQA |

All other settings are those of the d1 baselines and identical in B2 and CF: depth 1, 12 turns, 900 s per task with the deadline guard (`tools/deadline_guard.py`), root `max_tokens` 2,048, sub-call `max_tokens` 1,024, temperature 0.7 / top_p 0.8 / top_k 20, thinking off, 20,000-character REPL cut, client timeout 600 s, Qwen3-4B-Instruct-2507 at `cdbee75…`, vLLM `max_model_len` 32,768, one T4 worker, seeds 1–4 (sampling seed of root and sub-calls) [Src] (`docs/codeqa-d1.md`, "Arm"). B1 differs from B2/CF in more than the prompt: it ran in other sessions, and B1's S1 runs ran in the version-26 runner **without** the deadline guard (rows: 160 ok, 151 ended by an answer, 9 by the default answer, no `guard_on` field [obs]) [Syn]. T2 (B2 − B1) therefore compares prompt + session + guard, not the prompt alone.

## B2: the paper's prompt 1d
- **Source [Src]:** Zhang, Kraska and Khattab, *Recursive Language Models*, arXiv:2512.24601v3, Appendix C.1: (1a) the system prompt of RLM(depth=1) for GPT-5 and (1d) the diff for RLM(Qwen3-8B, depth=1). Licensed **CC BY 4.0**; reproduced with attribution in [coverage-gate-prompts.md](coverage-gate-prompts.md).
- **Reconstruction [Syn]** (`tools/cg_prompt.py`, rules R1–R6 in its docstring): 1a is typed from the PDF (joined lines, typeset quotes and spacing undone, indentation restored, blank lines by a fixed rule); the six hunks of 1d are applied by content, every removed line must occur exactly once, and the reconstruction meets **all six line numbers** of the diff (2, 7, 12, 15, 62, 66) (`tools/test_cg.py` P1). The PDF prints only two of the three lines that the first hunk's header (+3,3) and the next offset imply; the third is not visible and is left out.
- **Edits 1d → B2 (only these; full diff in [coverage-gate-prompts.md](coverage-gate-prompts.md)):**

| # | Edit | Why |
|---|---|---|
| A1 | item "4. An `answer` dict initialized to `{"content": "", "ready": False}` that you use to submit your final answer (see below)." | the pinned library ends a run only through `answer["ready"] = True` (`rlm/core/rlm.py`, completion loop); wording as the depth-0 adaptation of App. C (2) used since v5 (`DEPTH0_SYSTEM_PROMPT`) |
| A2 | the line `FINAL_VAR(final_answer)` after the last example → a ```repl``` block `answer["content"] = final_answer` / `answer["ready"] = True` | same |
| A3 | "In the next step, we can return FINAL_VAR(final_answer)." → "… submit final_answer through the `answer` dict." | same |
| A4 | the IMPORTANT paragraph on FINAL / FINAL_VAR and its two options → the same paragraph and two options with `answer["content"]` / `answer["ready"] = True`, "inside a ```repl``` block, NOT as plain text" | same |
| S1 | "~100k chars, roughly 32k tokens" → "~85k chars, roughly 32k tokens" | size check below |
| S2 | example comment "~0.1M chars" → "~0.085M chars" | size check below |

- **Size check [obs]** (`tools/cg_prompt.size_check`): the prompt limit of a sub-call is 32,768 − 1,024 = **31,744 tokens** (vLLM rejects prompt + `max_tokens` > `max_model_len`). Characters per Qwen3 token over the contexts: **S1 2.7765** (40 tasks, 2 distinct contexts, 1,545,420 characters / 556,600 tokens; tokenizer `aeb13307…`), CodeQA 3.7510 (7,114,081 / 1,896,582). At the smaller ratio 31,744 tokens ≈ 88,138 characters.

| Number in 1d | Tokens at S1's ratio | Tokens at CodeQA's ratio | Fits 31,744? | B2 |
|---|---|---|---|---|
| ~100k chars per `llm_query` | 36,016 | 26,660 | no (S1) | **~85k** (88,138 rounded down to 5,000) |
| ~24k characters (sub-LLM limit) | 8,644 | 6,398 | yes | kept |
| ~10k–15k characters per call | 5,402 | 3,999 | yes | kept |
| ~0.1M chars per query (example) | 36,016 | 26,660 | no (S1) | **~0.085M** |
| `context[:1000]` (example) | 360 | 267 | yes | kept |

  "~32k tokens", "2-3 documents", "50-100", "10-20 calls" are not character sizes and are kept.
- **Runner side of B2 (runtime only, no library edit):** `custom_system_prompt` = the B2 template with the paper's context line ("Your context is a {context_type} with {context_total_length} total characters, and is broken up into chunks of char lengths: {context_lengths}.") filled from the library's `QueryMetadata` of the task's context; `orchestrator=False` (no `ORCHESTRATOR_ADDENDUM`; 1d has none); the library's metadata sentence "Each sub-LLM call can handle roughly ~100k tokens at once." is removed (the arm P' patch, `metadata_without_subcall_sentence`), because it contradicts 1d's ~32k limit. The template's sha256 is checked in the kernel before every run (B2 template `a666e62b…`; 1a `5459b856…`, 1d `396cb971…`) [obs].
- **Diff B1 → B2:** complete in [coverage-gate-prompts.md](coverage-gate-prompts.md) (102 changed lines; B1 is the library prompt with the orchestrator addendum as the root receives it).

## CF: the coverage gate (task-agnostic)
| Part | Definition (fixed before any run) |
|---|---|
| Seen text | (a) the prompt of every **completed** sub-call (`REPLResult.rlm_calls` without `error`), and (b) the REPL output of every code block of the **earlier** turns as the root saw it: `"\n" + stdout` and `"\n" + stderr`, cut at 20,000 characters (the output of the turn that submits the answer was not yet seen by the root when it answered) |
| Coverage | share of context characters inside a verbatim run of **≥ 200 characters** shared with any seen text. Algorithm `find_runs` of `tools/cqd1_analysis.py`, copied: the seen texts are joined by NUL; their aligned 50-character windows are indexed; every context position whose 50-character window is in the index is extended left and right character by character; a common run of ≥ 200 characters is marked; candidate positions per window capped at 256 (repetitive text). Every common run of ≥ 99 characters holds an aligned window, so every run ≥ 200 is found (`tools/test_cg.py` G6: equal to `cqd1_analysis.coverage`) |
| When | after every turn in which a code block submitted an answer (`REPLResult.final_answer` set by `answer["ready"] = True`) |
| Rule | coverage < **0.90**, fewer than **2** prompts so far in the run, and not the last turn (12th) → the answer is **not accepted**: `final_answer` cleared, `answer["ready"]` reset to False (content kept), and the fixed note is appended as one user message after the turn's REPL output. Otherwise accepted. Coverage computation error → accepted, counted |
| Note (fixed; only the numbers vary) | "Coverage check by the harness: your answer has not been accepted yet. So far {pct}% of the characters of `context` ({seen} of {total}) have appeared in a sub-LLM prompt or in REPL output you have seen. Largest unseen character ranges: context[a:b], … (at most 5, largest first). If the answer depends on the whole context, process the remaining parts before answering. If it does not, confirm the answer by setting answer["ready"] = True again." No benchmark name, question, label or task rule (`tools/test_cg.py` G5) |
| Records (row field `coverage_gate`) | per check: turn, action (`prompted`, `accepted`, `accepted_cap`, `accepted_last_turn`, `accepted_error`; B2: `passive`), cov_sub / cov_out / cov_any, seconds; per run: prompts, coverage before each prompt, coverage after it (next check, else end of run), answer changed after each prompt (True / False / None if no later answer; contents compared in memory, never stored), end coverage, errors, seconds |
| Fixed | threshold 0.90 and 2 prompts are chosen before any run and are not tuned on results [Syn] |
| Decisions accepted by the project lead (2026-12-14) | (1) on the last turn (12th) the answer is accepted without a prompt (a prompt there could only end in the library's default answer); (2) if computing coverage fails, the answer is accepted and the failure is counted (`accepted_error`, `errors`) |

Implementation: `tools/cg_build.py` edit E1 (`coverage_gate`: runtime wrappers of `RLM._completion_turn` and of `format_iteration` bound in `rlm.core.rlm`; entered after the REPL-cut patch and inside the deadline guard's wrappers). The note and the extra turns count against the same 12 turns and 900 s.

## Data
- **OOLONG S1 16K:** the 40 option-H tasks (task set `h40`; same task ids and seeds as B1), seeds 1–4: **160 runs per arm**, run ids `oolong_<id>_d1_L20000_s<seed>_B2` / `_CF`. Scored in the kernel with `oolong_synth_score`, as B1.
- **CodeQA:** the 19 registered tasks (`tools/cqd1_tasks.json`; LongBench-v2 `data.json` sha256 `15d61c22…`, checked in the kernel), seeds 1–4: **76 runs per arm**, run ids `codeqa_<id>_d1_L20000_s<seed>_B2` / `_CF`. Scored offline (`tools/cqd1_score.py`, official reading; failed or missing run = 0).
- **Completeness rule:** the analysis runs only when each new arm has a row (status other than `skipped_budget`) for every run (160 + 160 + 76 + 76). Runs skipped by the cap or lost go to a continuation kernel of the same arm and runner (`--only-run-ids`, earlier output as `kernel_sources`), pushed only with the lead's approval; until then the result is INCOMPLETE (no test). Runs with status `timeout` or an error are data and are scored as returned.

## Primary measure and tests
- **Primary (S1, revision 1):** the **official OOLONG score with partial credit** (`oolong_synth_score`, as stored in each row: 1 for a correct answer, 0.75^|error| for numeric answers, 0 otherwise), mean over tasks of the mean over the 4 seeds (= mean over the 160 runs). d1 (B1) = **40.330** [obs] (`tools/cg_analysis.py --reproduce-only`).
- **Secondary (S1):** fully correct share (`score == 1.0`); d1 = **38.125** (61 of 160) [obs]. Reported per arm, with T1 / T2 on it by `tools/stepa_analysis.exact_p` as description only (no Holm, no decision).
- **T1 (primary): CF − B2 on S1.** Per task D = (sum over the 4 seeds of CF's official score) − (of B2's); exact two-sided paired sign-flip, unit = task (40): p = share of the 2^n sign vectors of the nonzero |D| with |sum| ≥ |ΣD|, computed exactly (`exact_p_cont`: rational arithmetic on the stored values, counted by meet-in-the-middle; equal to `tools/stepa_analysis.exact_p` on integer D and to full enumeration on rational D, `tools/test_cg.py` R5).
- **T2: B2 − B1 on S1**, same test (B1 from other sessions and without the guard; see Arms).
- **Holm** over {T1, T2}, α = 0.05: T1 is rejected iff p1 ≤ 0.025, or p1 ≤ 0.05 and p2 ≤ 0.025.
- **GO** iff all three hold: (c1) T1 rejected after Holm; (c2) T1's mean difference (official score) > 0; (c3) on CodeQA, accuracy CF − B2 ≥ −5 points (descriptive guard condition; 19 tasks give no power). Otherwise **STOP**. T2 does not change GO / STOP. `tools/test_cg.py` R1 checks GO with all three and STOP with each failing alone.

## Descriptive (no test)
- Fully correct share per arm (secondary); official score and fully correct per question type (B1, B2, CF; `subcall_repeat_analysis.scope_rule` kinds, task counts).
- Workflow levels W0–W3, coverage, H flags and runs that never wrote a sub-call, per arm, with the existing tools and definitions unchanged: S1 with `tools/stage_diagnosis.py` + `tools/stage_followup1.py` (`per_run`, `summarize`; line coverage), CodeQA with `tools/cqd1_analysis.diag_run` (character coverage, W levels, H flags).
- Gate: runs answered, prompts per run, runs prompted, actions, coverage at the first answer (and how many below 0.90, also for B2), coverage before / after a prompt, prompts after which coverage reached 0.90, answers changed / unchanged / no later answer, end coverage, gate errors and seconds.
- Cost per arm: sub-calls attempted / completed / failed; tokens in / out in total (usage summary), of the sub-calls (trajectory) and of the root (total − sub-calls; runs where this is not separable are counted); wall time sum / mean / median / max; timeouts.
- CodeQA: accuracy of B1, B2, CF; CF − B2 and B2 − B1 with a paired task bootstrap 95% CI (10,000 resamples, seed 20261214).

## Sensitivity of T1 (40 tasks; no data) [obs]
Computed by `tools/cg_analysis.py --sensitivity-only` with the method of `tools/def_sensitivity.py` (checked equal at 25 tasks, `tools/test_cg.py` R2). With k tasks in one direction and the rest tied, p1 = 2 / 2^k for any magnitudes.

| Tasks down (equal magnitudes) | Min. tasks up for p1 ≤ 0.05 | Min. tasks up for p1 ≤ 0.025 |
|---|---|---|
| 0 | 6 | 7 |
| 1 | 8 | 9 |
| 2 | 10 | 11 |
| 3 | 12 | 13 |
| 4 | 13 | 15 |
| 5 | 15 | 17 |

*Note:* the table assumes that every changed task changes by the same magnitude. With the continuous official score, p also depends on the magnitude of each task's difference: a few large changes in one direction can outweigh more small changes in the other, so the counts above are a guide, not thresholds.

## Limits
- The 40 S1 tasks come from **2 distinct context windows** [obs] (C1 of `docs/research-gap.md`: S1 tasks share few line sets); tasks are not independent samples of contexts, so p-values over tasks overstate the evidence about new contexts.
- B1 is from other sessions and (S1) another runner without the deadline guard; T2 is not a clean prompt effect.
- The threshold 0.90 and 2 prompts are set in advance, not optimised; a different threshold may give a different result.
- Coverage counts verbatim runs of ≥ 200 characters only: a sub-call that receives paraphrased or reformatted context, or short lines, counts as unseen; text printed by the root but cut by the 20,000-character limit counts as unseen.
- The gate can only ask for more reading; it cannot check that the reading was used. A run near the 900 s limit may be stopped by the guard after a prompt.
- 19 CodeQA tasks give no power; c3 is a guard condition, not a test.

## Kernels
Built by `tools/cg_build.py` (ha-a runner of version 32 + edits E1–E7 + the deadline guard; CodeQA kernels also edits C1–C3 of `tools/cqd1_build.py`) into `../kaggle-push/rlm-<name>/`; private kernels `bnnguynhu/rlm-<name>`, T4, internet on. Each pair differs only in the session name and the arm (6 lines; `tools/test_cg.py` K1).

| Kernel | `run_rlm.py` sha256 | Bytes | Runs | Cap | GPU-h point / high / upper |
|---|---|---|---|---|---|
| `cg-b2-oolong` | `0a403aebfc7ce851f7512592e88b984daa68388def491eab9f1989690cecf224` | 185,328 | 160 | 39,600 s (11 h) | 3.92 / 7.46 / 11.0 |
| `cg-cf-oolong` | `4b3e0d7e1d396bf0dabe0ec83e2613dc89cc13848a849579512ba85838660564` | 185,328 | 160 | 39,600 s | 3.92 / 7.46 / 11.0 |
| `cg-b2-codeqa` | `fbb3fe4e2799ddba1042dfa2fe0984a098650c03b5260d9e9b4281e07a880f6f` | 193,136 | 76 | 39,600 s | 1.42 / 2.78 / 11.0 |
| `cg-cf-codeqa` | `c1c4c0025e4cf246bd407e20f5c7832d4cf982d7331a09579a1948e10b9f00e6` | 193,136 | 76 | 39,600 s | 1.42 / 2.78 / 11.0 |

- **Estimates [obs/Hyp]** (`tools/cg_analysis.py --cost-only`; 1 GPU-h per kernel hour, as measured for kb-1 and CodeQA k1/k2): point = start-up 230 s + the B1 runs' wall time (S1 13,867 s; CodeQA 4,885 s); high = start-up + each run at min(2 × its B1 time, 930 s) [Hyp: CF's prompts add up to about one more pass; B2's smaller chunks may also add sub-calls]; upper = the cap (all runs at 930 s would need 41.4 h for S1 and 19.7 h for CodeQA; only 42 runs at 930 s fit in 11 h, the rest would be skipped and go to a continuation kernel). CF is expected nearer "high" than B2. Sum of the four: point 10.7, high 20.5, upper 44.0 GPU-h; quota 30 GPU-h per week (1.50 used in the week of 2026-12-13 [Src] LOG.md).
- **Push order (proposed; one push per approval):** `cg-b2-oolong`, `cg-cf-oolong`, `cg-b2-codeqa`, `cg-cf-codeqa`. Push command (only with approval): `~/.local/bin/kaggle kernels push -p ../kaggle-push/rlm-<name> --accelerator NvidiaTeslaT4 --timeout 39600`.

## Tests and reproduction (2026-12-14) [obs]
`tools/test_cg.py` (output `experiments/rlm-repro/outputs/cg_test.txt`): **19 / 19 PASS** (re-run after revision 1) — prompts P1–P3; gate on synthetic traces G1–G7 (low coverage prompted, ≥ 0.90 accepted, at most 2 prompts, last turn, passive B2, fixed note without task text, coverage equal to `cqd1_analysis`, patch and restore); decision rule R1, sensitivity R2, reproduction R3 (S1 d1 official mean 40.330, primary; fully correct 38.125, 61 / 160; CodeQA d1 = 35.53%, 27 / 76), official-score test R5, guard R4 (`RUN = False` exits 3); kernels K1 (identical rebuild, compile, < 1 MiB, no dataset text) and mock dry runs K2–K4 (CF on S1: a task without context sub-calls prompted twice then accepted, a task covering its context accepted at once; the root sees the note only after a prompt; system prompt = the B2 prompt; metadata sentence removed; B2 passive; CF on CodeQA prompted twice, no gold in the row). The mock run found one bug before commit: the gate read `REPLResult.llm_calls`, while the library stores sub-calls in `rlm_calls`; fixed, then all checks passed. Revision 1 changes only the analysis tool and its tests; the four kernels are byte-identical to the first draft (sha256 unchanged).

## Files
`tools/cg_prompt.py` (prompts, size check, prompt document), `tools/cg_build.py` (kernels), `tools/cg_analysis.py` (analysis, `RUN = False`), `tools/test_cg.py`, [coverage-gate-prompts.md](coverage-gate-prompts.md) (generated; full prompts and diffs), `experiments/rlm-repro/outputs/cg_test.txt`.
