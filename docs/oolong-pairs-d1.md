# OOLONG-Pairs: d1 baseline at 32K — REGISTERED 2026-12-11

**Status:** registered on the project lead's order of 2026-12-11. Descriptive baseline: **no test, no GO / STOP rule**. Not approved, not run, not pushed when this file was first committed. Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted for this document.

**Update 2026-12-11:** approved (`d73fef1`), pushed once (version 1), run: **INCOMPLETE, 20 of 80 runs** (one runaway run used the session); result in [results/oolong-pairs-d1.md](../results/oolong-pairs-d1.md).

**Reliability statements (from CLAUDE.md):** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. v1 has only 5 tasks; v4 is depth 0 only, and its 2,000- and 5,000-character limits were "untested". The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained. Gap 1 is a hypothesis; novelty is not claimed.

**Question.** What F1 does d1 (the pinned library's default depth-1 RLM, unchanged) reach on the 20 OOLONG-Pairs queries at 32K tokens with Qwen3-4B-Instruct-2507, and where in the trajectory do its runs go wrong? This baseline describes; it decides nothing.

## Data
- **Queries:** the 20 OOLONG-Pairs queries, built as in the RLM paper (Zhang, Kraska, Khattab, arXiv 2512.24601; v3 §3.1 and Appendix D.1, structure in v1 Appendix E.1) and taken verbatim from Hugging Face `mit-oasys/oolong-pairs` `questions.json`, sha256 `9d147c25ce727d09d35470ef267db59b3877132429b8b0269a46d941f252cada` [obs]. **Not committed** (it holds label names); it stays in `../analysis-raw/oolong-pairs/` outside the repository. Its question texts equal those of the answer file (20 of 20) [obs].
- **Context:** the trec_coarse window `context_window_id` 0 at 32,768 tokens (shard `validation-00006-of-00009`, LFS sha256 `5a7464d4…`, already pinned in the runner), text sha256 `4d761ff162fc69b1f1a182a46bfb56b5704f1e8d622b4dc645ed5ead865ce619`, 76,803 characters, 787 lines, 231 users [obs]. In the kernel it is the context of OOLONG row 15000200 (the smallest id of window 0); the kernel refuses any other text (sha256 check).
- **Gold:** `data/oolong-pairs-32768.json` of the same Hugging Face dataset, sha256 `22842670c332bd357eabcacde621e1807d0d8c832bd90b3f29eb4b8578f61cb6` (not committed). It equals the local recomputation of the 20 rules on window 0, **20 of 20** (`tools/oolong_pairs_check.py`; [benchmark-feasibility.md](benchmark-feasibility.md) §1) [obs]. Gold sizes: 60 to 10,440 pairs per query; pairs are stored lower ID first, no duplicates [obs]. The gold is used only offline.

## Arm (d1, fixed; nothing changed)
- The d1 arm of G session 2: the ha-a runner of version 32 (`tools/ha_build.build_text("ha-a")`, sha256 pinned there) with arm "lib": the library's own prompt `RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM` of `third_party/rlm` `d04208a`, no text edit; depth 1 (`max_depth=1`); 12 turns; 900 s per task; root `max_tokens` 2,048; sub-call `max_tokens` 1,024; temperature 0.7, top_p 0.8, top_k 20, thinking off; 20,000-character REPL cut (library default); client timeout 600 s; served `max_model_len` 32,768; Qwen3-4B-Instruct-2507 at `cdbee75…`; submission through the library's answer dict.
- **Root prompt:** the same form as every trec_coarse OOLONG task of the repository: `question_instruction("trec_coarse")` + `"\n\nQuestion: "` + the query text (the query text already states the output format).
- **Seeds:** 1–4 (sampling seed of root and sub-calls), task-major: **20 × 4 = 80 runs**, run ids `pairs_<qq>_d1_L20000_s<seed>`.

## Kernel
- Built by `tools/opd1_build.py` (edits P1–P3, see its docstring) into `../kaggle-push/oolong-pairs-d1/`; private kernel `bnnguynhu/rlm-oolong-pairs-d1`, T4, internet on.
- `run_rlm.py` sha256 **`ff27dda149d9d7fc8d82ef073cb693b7344fc54cd338e0621ad641bf995e03db`**, 169,199 bytes (< 1 MiB) [obs]. The built runner holds the queries and is never committed.
- **Cap: 21,600 s (6 h).** Runs that cannot start before the deadline (900 s + 120 s guard) are recorded `skipped_budget`.
- Checks in the build (refused otherwise): ha-a base sha256; queries file sha256; local shard sha256; source row = trec_coarse, 32K, window 0, text sha256; one phase `pairs_d1`, 80 run ids, no_score, depth 1, arms `["lib"]`; model; client timeout 600 s; the 20 tasks carry the window text and the registered root prompts; another context is refused.
- **Push rule (project lead, 2026-12-11):** one push, only if no kernel of the account is RUNNING, the remaining weekly quota is ≥ 6 GPU-h, and the folder is built again with `--expect-sha` equal to the sha256 above. An error before any output is reported; no second push without a new order.

## Outputs kept
- `pairs_d1/results.jsonl` (one row per run: response, status, ended_by, iterations, usage, sub-call counts, wall seconds, truncation counts), the full trajectories `pairs_d1/trajectories/<run id>/` (every turn's prompt, reply, code blocks, REPL output and sub-call prompts and replies), `worker.log`, `data_versions.json`, the vLLM log.
- Downloaded to `../analysis-raw/oolong-pairs-d1/` outside the repository; never committed (they hold dataset text and model replies). Documents report aggregates only.

## Scoring (fixed before any output exists)
- **Answer text:** the run's `response` (the library's final answer; for a run ended without `answer["ready"]`, whatever the library returned). A missing response, an error or `skipped_budget` gives F1 = 0 (intention to treat) and is counted separately.
- **Parsing:** every match of the regex `\(\s*(\d+)\s*,\s*(\d+)\s*\)` in the answer text; each ID read as an integer; each pair stored unordered as (min, max); pairs with equal IDs dropped; **duplicates (after ordering) counted once**, so `(b, a)` and `(a, b)` are the same pair. IDs not in the window count as wrong pairs.
- **Gold set:** the gold file's pairs, read the same way.
- **Per run:** precision = |pred ∩ gold| / |pred|, recall = |pred ∩ gold| / |gold|, F1 = 2PR / (P + R); F1 = 0 if no pair is parsed or the intersection is empty. Reported × 100.
- **Task score** = mean F1 over its 4 seeds; **benchmark score** = mean task score over the 20 queries (as the paper's "F1 scores over the answer, which is a list of entries", v3 §3.1 [Src]).
- **Secondary reading (descriptive):** the same with the looser pattern `(\d+)\s*,\s*(\d+)` (pairs without parentheses); reported beside the primary, never instead of it.
- The analysis tool is written and committed with `RUN = False` before the output is downloaded, with this rule unchanged.

## Descriptive outputs (no test)
- F1, precision, recall per query (mean over seeds) and overall; number of runs with F1 = 0, with F1 = 100, with no pair parsed; parsed pair count against gold size.
- Queries 1–10 (symmetric) against 11–20 (asymmetric).
- Cost: sub-calls attempted, completed and failed; root and sub-call tokens (usage summary); wall seconds per run; turns; runs ended by `answer_ready` against default answer; truncated REPL outputs; skipped runs.
- The trajectories are kept for a later stage diagnosis; no diagnosis is registered here (the detectors of [stage-diagnosis-scheme.md](stage-diagnosis-scheme.md) are written for OOLONG counting answers).

## Cost [Syn]
- Fitted d1 cost model (`docs/benchmark-feasibility.md` §0): 59.2 s + 0.00168 s × 32,768 tokens ≈ 114 s per run → 80 runs ≈ 9,150 s + about 250 s setup ≈ **2.6 GPU-h**; upper bound 2× ≈ 5.2 GPU-h; the cap limits the session to 6 GPU-h. Sub-calls at about 3.55 per 1K tokens: about 116 per run, about 9,300 in all.
- Risk [Syn]: answers of up to 10,440 pairs (156,600 characters) cannot be typed by a root with `max_tokens` 2,048; they must be built in code and submitted as a variable. The model's runs may therefore last longer than in OOLONG counting tasks.

## What has been seen [obs]
- The 20 queries and their gold pair counts (60–10,440); the local recomputation (20 of 20 on window 0, 0 of 20 on window 1). No model reply on OOLONG-Pairs exists in this project.
- d1's prompt and its behaviour on OOLONG counting tasks (16K, 131K, G).

## Limits
- One window, one model, 4 seeds; descriptive only. Provenance of `mit-oasys/oolong-pairs` as the authors' release is [Unv]; its answers match the local recomputation exactly.
- The library prompt is not the paper's Qwen3-8B prompt (App. C 1d) ([benchmark-feasibility.md](benchmark-feasibility.md) §4); numbers are not comparable with the paper's table without that caveat.
