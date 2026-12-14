# CodeQA: d1 baseline — REGISTERED 2026-12-13

**Status:** registered on the project lead's order of 2026-12-13. Descriptive baseline: **no test, no GO / STOP rule**. Not approved, not run, not pushed when this file was first committed. Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by a tool named here.

**Reliability statements (from CLAUDE.md):**
- The depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

**Question.** What accuracy does d1 (the pinned library's default depth-1 RLM, unchanged, with the deadline guard) reach on the CodeQA tasks of at most 262,144 tokens with Qwen3-4B-Instruct-2507, and how do its runs use the repository text? This baseline describes; it decides nothing.

## Data
- **Source:** Hugging Face `zai-org/LongBench-v2` (= `THUDM/LongBench-v2`; Apache-2.0) at revision `2b48e494f2c7a2f0af81aae178e05c7e1dde0fe9` (main on 2026-12-13; last commit 2024-12-20), `data.json` sha256 `15d61c22d92c96900b3c4948b6aeea218d3214b676a65df48e7b8555604c7fe2` (= the Hub's LFS id) [obs]. CodeQA in the RLM paper = LongBench-v2's code-repository split, multiple choice (v3 §3.1, Table 1) [Src] ([benchmark-feasibility.md](benchmark-feasibility.md) §2).
- **Tasks (rule fixed in the feasibility proposal, before any run):** domain "Code Repository Understanding" (50 tasks) with a context of **≤ 262,144 Qwen3 tokens** (tokenizer of Qwen3-4B-Instruct-2507 at `cdbee75…`, `tokenizer.json` sha256 `aeb13307…`): **19 tasks**; the context is used **unchanged** (no truncation: cutting a repository can remove the files a question is about). The other 31 tasks are all above the limit [obs] (`tools/test_cqd1.py` Q1).
- **The 19 tasks [obs]** (`tools/cqd1_prepare.py` → `experiments/rlm-repro/tools/cqd1_tasks.json`: ids, token and character counts, sha256 of every context and root prompt, difficulty and length class; no text, no gold): tokens min 24,386, max 254,127, sum 1,896,582; characters sum 7,114,081; difficulty easy 7 / hard 12; LongBench length class short 12 / medium 7 / long 0.
- **Gold:** the `answer` field (A–D) of `data.json`, read only by the analysis tool after the runs; never in the kernel, the rows or a document. Chance level **25%**.

## Arm (d1, fixed; nothing changed) and the deadline guard
- The d1 arm of the OOLONG-Pairs baseline: the ha-a runner of version 32 (`tools/ha_build.build_text("ha-a")`, sha256 pinned there) with arm "lib": the library's own prompt `RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM` of `third_party/rlm` `d04208a`, no text edit; depth 1, 12 turns, 900 s per task, root `max_tokens` 2,048, sub-call `max_tokens` 1,024, temperature 0.7 / top_p 0.8 / top_k 20, thinking off, 20,000-character REPL cut, client timeout 600 s, sub-call socket timeout 300 s (R9 off), Connection: close and batch splitting on; Qwen3-4B-Instruct-2507 at `cdbee75…`, vLLM `max_model_len` 32,768, one T4 worker.
- **Deadline guard** ([../experiments/rlm-repro/tools/deadline_guard.py](../experiments/rlm-repro/tools/deadline_guard.py); every d1 baseline from 2026-12-13): the 900 s limit is also enforced inside a running code block (turn start, block start, every sub-call request, the root call, a watchdog interrupt, and a hard stop at 900 + 20 s that writes the row and restarts the worker). A stopped run has status `timeout` and the library's default answer as its answer. Sub-call cap 2,000 per run: recorded only, never enforced.
- **Context:** the task's `context`, unchanged, as the REPL variable `context` (the library's way; the root model does not see it in its prompt).
- **Root prompt:** LongBench-v2's 0-shot template (THUDM/LongBench main `2e00731f`, `prompts/0shot.txt`, filled as in `pred.py`: `.strip()` on the question and each choice) **without its document part**: "What is the correct answer to this question: <question>", "Choices:", "(A) …" to "(D) …", and the format line "Format your response as follows: "The correct answer is (insert answer here)"." (`codeqa_root_prompt` in `tools/cqd1_build.py`; sha256 of every filled root prompt pinned in `cqd1_tasks.json`).
- **Seeds and runs:** seeds 1–4 (sampling seed of root and sub-calls), task-major: **19 × 4 = 76 runs**, run ids `codeqa_<id>_d1_L20000_s<seed>`.

## Kernels
- Built by `tools/cqd1_build.py` (edits C1–C4 and the guard G1–G4, see its docstring) into `../kaggle-push/codeqa-d1-k1/` and `../kaggle-push/codeqa-d1-k2/`; private kernels `bnnguynhu/rlm-codeqa-d1-k1` and `bnnguynhu/rlm-codeqa-d1-k2`, T4, internet on.
- **Kernel 1 = seeds 1–2 (38 runs), kernel 2 = seeds 3–4 (38 runs).** They differ only in the session name and the two seeds (`tools/test_cqd1.py` Q2).

| Kernel | `run_rlm.py` sha256 | Bytes | Runs | Cap |
|---|---|---|---|---|
| k1 (seeds 1–2) | `82918cf156f5c1558c85039e3d43968a8db0e1fa76084af2e501c096385e8d85` | 174,314 | 38 | 39,600 s (11 h) |
| k2 (seeds 3–4) | `3b44d2a802a345eeb7c87575de9aec2594c876b2147c84024ed9ad4715a12959` | 174,314 | 38 | 39,600 s (11 h) |

- The kernel downloads `data.json` at the pinned revision and stops before any run if the file, any context or any root prompt differs from its sha256. It holds ids and sha256 only (no question, choice, context or answer: checked in `tools/test_cqd1.py` Q2); it is still kept outside the repository like every kernel.
- Runs that cannot start before the deadline (900 s + 120 s) are recorded `skipped_budget`.
- **Push rule (project lead, 2026-12-13):** one push of kernel 1 only, only if the weekly quota has been reset and ≥ 12 GPU-h remain, no kernel of the account is RUNNING, and the folder is built again with `--expect-sha` equal to the sha256 above. Kernel 2 needs a later order.

## Cost [Syn]
- Fitted d1 cost model ([benchmark-feasibility.md](benchmark-feasibility.md) §0): t ≈ 59.2 s + 0.00168 s × context tokens per run; 19 tasks = 4,311 s per seed; per kernel (2 seeds) 8,622 s + about 250 s setup ≈ **2.46 GPU-h**; upper bound (twice the run time) ≈ **4.86 GPU-h**. With the guard no run lasts much more than 900 + 30 s plus one default-answer call, so 38 runs stay below about 10.6 h even if every run times out; the cap bounds the session at **11 GPU-h**. The model was fitted on OOLONG (16K and 131K); CodeQA contexts reach 254K tokens, so the point estimate is [Hyp].

## Outputs kept
- `codeqa_d1/results.jsonl` (one row per run: response, status, ended_by, iterations, usage, sub-call counts, wall seconds, truncation counts, guard fields), the trajectories `codeqa_d1/trajectories/<run id>/`, `worker.log`, `data_versions.json`, `env.json`, `timings.json`, the vLLM log.
- Downloaded to `../analysis-raw/codeqa-d1-k1/` and `../analysis-raw/codeqa-d1-k2/` outside the repository; never committed. Documents report aggregates only. **Path (project lead, 2026-12-14):** `../analysis-raw/codeqa-d1/k1/` and `../analysis-raw/codeqa-d1/k2/` are used instead.

## Scoring (fixed before any output exists; `tools/cqd1_score.py`)
- **Answer text:** the run's `response` (the library's final answer; for a run stopped by the guard, its default answer).
- **Reading (primary):** LongBench-v2's `extract_answer` (`pred.py` lines 58–68 at `2e00731f`), copied: remove "*", then the first "The correct answer is (X)", else the first "The correct answer is X", with X in A–D; else no answer.
- **Wrong form:** a response without that form has **no answer and counts as wrong** (LongBench's judge). Two secondary numbers are reported beside the primary, never instead of it: (a) LongBench's "compensated" score (no answer = 0.25, `result.py`); (b) a lenient reading where the primary finds nothing: the whole response is one letter (optionally in parentheses, then "." or ":"); else "answer" followed within 20 non-alphanumeric characters by a lone letter A–D; else exactly one distinct "(X)". The number of responses in each form (official, lenient only, none) is reported.
- **Per run:** 1 if the letter equals the gold letter, else 0. A missing row, an error or `skipped_budget` counts 0 (intention to treat) and is reported separately; a `timeout` run is scored on its default answer.
- **Task score** = mean over its seeds; **benchmark score** = mean task score over the 19 tasks (%); also by difficulty and length class (descriptive). After kernel 1 alone: the same over seeds 1–2, labelled partial.
- The analysis tool is written and committed before any response is read or scored, with this rule unchanged.

## Diagnosis (fixed now; run on the trajectories after the runs)
P (per-line labels) and A (aggregation from per-item outputs) of [stage-diagnosis-scheme.md](stage-diagnosis-scheme.md) need step-level gold, which CodeQA lacks: both are reported **"not evaluable"**. Measured per run:
- **No sub-call written:** no code block mentions `llm_query`, `llm_query_batched`, `rlm_query` or `rlm_query_batched`; share of runs.
- **Coverage of the context (characters):** a context character is covered if it lies in a run of ≥ 200 consecutive context characters that appears verbatim in (a) the prompt of a completed sub-call or (b) the REPL output shown to the root. Coverage = covered characters / context characters; sub-call coverage = part (a) alone. Mean and median.
- **Whole-context scan:** code applies a search to the unsliced `context` (`re.` functions with `context` as argument, or `context.find`, `.count`, `.split`, `.splitlines`, `in context`); flag.
- **Workflow levels, by character coverage:** W0 = no context sub-call (no completed sub-call holding ≥ 200 context characters) and no whole-context scan; W1 = whole-context scan, no context sub-call; W2 = context sub-calls with sub-call coverage < 0.99; W3 = sub-call coverage ≥ 0.99. Accuracy per level.
- **Sub-calls:** attempted, completed, failed per run; characters per sub-call prompt (mean and median per run, and pooled).
- **H flags:** answer ≠ code value (the letter read from the last code output differs from the answer's letter, both readable); plan as answer (code fence or `llm_query` in the answer, or ≥ 3 non-empty lines with no letter by either reading); repeated phase (Section 2 definition); default answer; out of turns; truncated REPL output; timeout (status `timeout`, with the guard's stop kind and lag).
- Accuracy and flag counts are compared between correct and wrong runs; guard records: stop kinds, lags, runs above the sub-call cap.

## Diagnosis details (added 2026-12-14, before any CodeQA reply or trace was read)
Ordered by the project lead on 2026-12-14; fixed here before the single run of the analysis tool [`tools/cqd1_analysis.py`](../experiments/rlm-repro/tools/cqd1_analysis.py) (tests: `tools/test_cqd1_analysis.py`, synthetic traces only). The definitions of the section above are unchanged; reused unchanged (sha256 pinned): `tools/stage_followup1.py` (`no_subcall_cause`) and through it `tools/stage_validation.py` and `tools/stage_diagnosis.py` (`diagnose()` on a pseudo task without lines or labels, for `H_default_answer`, `H_out_of_turns`, `H_truncated`, `H_repeat_phase` and `S_none`; `code_value()`), and `tools/cqd1_score.py` for every reading.
- **(a) Failed sub-calls by cause.** From each run's `subcall_records` (the runner keeps the first 200 characters of each returned error string and each exception, never the prompt): a failed sub-call is **context length** if its returned error text, or failing that an exception noted in the same record, names the length limit ("maximum context length", "max_model_len", "context length", "longer than the maximum", "too many tokens", "exceed(s) the model"); else **other (HTTP 400)** if the text holds "400"; else **other**. Only counts are reported; no error text.
- **(b) Largest input per sub-call against `max_model_len`.** vLLM rejects a request whose prompt plus `max_tokens` exceeds 32,768 tokens, so the sub-call prompt limit is 32,768 − 1,024 = **31,744 tokens**, about **119,072 characters** at the 19 contexts' 3.751 characters per token (7,114,081 / 1,896,582). Reported: the largest prompt of a completed sub-call in characters (trajectory) and in input tokens (the call's usage record), each as a share of the limit; per-run maxima; completed sub-calls above the character limit; prompt characters of failed sub-calls (exact for `llm_query`; the batch mean for `llm_query_batched`, whose per-prompt sizes are not recorded) and how many lie above the limit.
- **(c) Character coverage and file coverage.** Character coverage as defined above: (a) completed sub-call prompts, (b) REPL output as the root saw it (stdout and stderr of a block, cut at 20,000 characters as `format_iteration` does), and their union; a context sub-call = a completed sub-call whose prompt holds a verbatim context run of ≥ 200 characters. **File coverage cannot be measured as files:** the LongBench-v2 code contexts carry no file delimiter (counted on the 19 contexts without printing text [obs]: whole-line path headers in 2 of 19 contexts, none of the usual header forms in the others). It is replaced by a **segment proxy**: the context cut into consecutive 10,000-character segments (about 2,700 tokens); per run the share of segments with ≥ 1 covered character (union, sub-call part, output part) and the share with ≥ 50% of their characters covered. The proxy is [Syn]; it is not a file count.
- **Run finder:** every context position is compared with 50-character windows taken every 50 characters of the texts and extended both ways, so every common run of ≥ 99 characters is found; a window with more than 256 text positions is tried on its first 256 only (repetitive text).
- **Accuracy (unchanged rule):** primary, compensated and lenient, per task, seed, difficulty and length class; **95% interval** for the primary score: percentile bootstrap over tasks (19 drawn with replacement, B = 10,000, `random.Random(20261213)`), reported beside the 25% chance level (descriptive; no test). Accuracy per level W0–W3 uses the primary score.
- **Output:** `outputs/cqd1_analysis.json`, aggregates only (task codes T01–T19 in the order of `cqd1_tasks.json`; no answer letter, question, choice, reply, prompt or code); the tool refuses to write if a question or choice text or any string value longer than 40 characters is in its output.

## What has been seen [obs]
- Field names of `data.json`, the counts above and the token counts of the 50 code tasks; no question, choice, context or answer was printed. No model reply on CodeQA exists in this project.
- Before the diagnosis tool (2026-12-14): the aggregate checks of both kernels (rows, status, ended_by, guard fields, sub-call counts, wall time; LOG.md) and counts of delimiter patterns in the 19 contexts; no reply, prompt, code, trace or error text was printed.

## Limits
- 19 of 50 code tasks (none of LongBench's "long" class); one model; 4 seeds; descriptive only.
- The library prompt is not the paper's Qwen3-8B prompt (App. C 1d) ([benchmark-feasibility.md](benchmark-feasibility.md) §4); numbers are not comparable with the paper's table without that caveat.
- vLLM `max_model_len` 32,768: sub-call prompts above about 120,000 characters fail (recorded as failed sub-calls).
