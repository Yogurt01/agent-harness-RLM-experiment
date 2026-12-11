# Feasibility of other benchmarks: OOLONG-Pairs, CodeQA, S-NIAH, and the d1 prompt (2026-12-11)

**Status: PROPOSAL ONLY.** Written on the project lead's order of 2026-12-11. No GPU, no model call, no Kaggle push. Data were downloaded outside the repository (`../analysis-raw/oolong-pairs/`, `../analysis-raw/longbench-v2/`, `../analysis-raw/qwen3-tokenizer/`) and are not committed; only counts and sha256 appear here. Nothing below is registered; every run needs its own registration and approval.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here (the cost model below uses Step A-131K and versions 27/28).
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed ([reading-list.md](reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted for this document. Paper = Zhang, Kraska, Khattab, "Recursive Language Models", arXiv 2512.24601 (v3 HTML of 11 May 2026 and v1 HTML; v3 Appendix D.1 was cut off in the fetched page, so the OOLONG-Pairs queries are read from v1 Appendix E.1).

## 0. Cost model used below [Syn]
GPU-h = session hours on Kaggle (the d1 worker runs one task at a time). Fitted to the mean d1 wall time per run of the stored 4B runs: 86.7 s at 16K (versions 27/28, 160 runs) and 279.6 s at 131K (Step A-131K, versions 11/12, 160 runs) [obs]: **t ≈ 59.2 s + 0.00168 s × context tokens** per run, plus about 250 s of setup per session. Upper bound = 2 × point (the d1 time distribution has a long tail: medians 47.2 s and 98.2 s, maxima 866.9 s and 5,016.8 s; one G run took 10,477 s). Linear extrapolation beyond 131K is [Hyp]. Sub-calls: Step A-131K made 464.8 sub-calls per run on average (median 8), about 3.55 per 1,000 context tokens [obs]; the same rate is assumed elsewhere [Hyp].

## 1. OOLONG-Pairs
**What the paper says [Src].** 20 queries built by the authors from OOLONG's trec_coarse split (v3 §3.1; v1 Appendix E.1); context 32K tokens in Table 1; answer = all pairs of user IDs as `(id1, id2)` lines, lower ID first, no duplicates; "F1 scores over the answer, which is a list of entries" (v3 §3.1). Structure of the 20 queries (v1 E.1): queries 1–10 symmetric (both users have at least one instance with one of two labels; 5 of them also require every instance of one label to be before / after a date); queries 11–20 asymmetric (one user meets one set of label conditions, the other another; "at least k" and "exactly k" counts; 2 to 5 labels per query).

**Code [obs].** `github.com/alexzhang13/rlm`: neither the pinned clone (`d04208a`) nor the current `main` (pushed 2026-12-06; 233 paths) holds code that builds OOLONG-Pairs; `main` has `training/environments/oolong/` for OOLONG-synth only.

**Data found [obs].** Hugging Face `mit-oasys/oolong-pairs` (license MIT, created 2026-06-01): `questions.json` (20 questions), `data/oolong-pairs-{1024 … 1048576}.json` (the 20 questions with full answers per length), `pairs_summary.parquet`; the README cites the RLM paper and OOLONG and says the answers were computed from `context_window_text_with_labels` of the trec_coarse validation examples. Whether the authors released it is [Unv]. A copy (`WithinUsAI/oolong-pairs`, 2026-12-07) has the same file list.

**Check against the local data [obs]** (`tools/oolong_pairs_check.py`): the 20 rules were re-implemented from the paper's structural description and run on the two local trec_coarse windows of 32,768 tokens (shard `validation-00006-of-00009`). Window `context_window_id` 0 (787 lines, 231 users; text sha256 `4d761ff162fc69b1f1a182a46bfb56b5704f1e8d622b4dc645ed5ead865ce619`) gives **20 of 20 answer sets identical** to `oolong-pairs-32768.json`; window 1 gives 0 of 20. Gold pairs per query at 32K: 60 to 10,440 (total 64,597).

| File (not committed: holds label names and the questions) | Bytes | sha256 |
|---|---|---|
| `questions.json` | 13,908 | `9d147c25ce727d09d35470ef267db59b3877132429b8b0269a46d941f252cada` |
| `data/oolong-pairs-32768.json` | 1,564,316 | `22842670c332bd357eabcacde621e1807d0d8c832bd90b3f29eb4b8578f61cb6` |
| `pairs_summary.parquet` | 47,706 | `8e7a0e38201ab5c2111cbf740b140b6e28648b36a767252f9bdf40d7f803afac` |
| `README.md` | 6,772 | `2b377317af2f688ef3248a8758db4b74b86cf3815986cf1d63d818a48f4554e1` |

**Proposal.**
- Context: window 0 at 32,768 tokens (unlabelled text) for all 20 queries; gold: the downloaded file, pinned by sha256 and checked against the local recomputation (20 of 20) before any run.
- Scoring: per query and seed, parse every `(a, b)` with integers (regex `\((\d+),\s*(\d+)\)`), order each pair (min, max), drop duplicates; precision and recall against the gold set; F1 (0 if no pair is parsed or the gold set is empty and the answer is not); task score = mean F1 over seeds; benchmark score = mean over the 20 queries.
- d1, 4 seeds: **80 runs**; about 114 s per run → about 9,400 s ≈ **2.6 GPU-h** (upper 5.2 GPU-h) [Syn].
- Feasibility risk [Syn]: answers of up to 10,440 pairs (156,600 characters) cannot be typed by a root with max_tokens 2,048; they must be built in code and submitted as a variable (`answer["content"] = pairs_text` in the pinned library). Each query needs a label for every one of the 787 lines.

## 2. CodeQA (LongBench-v2, "Code repo QA")
**Data [obs].** `zai-org/LongBench-v2` (= `THUDM/LongBench-v2`; license Apache-2.0): `data.json` 465,490,535 bytes, sha256 `15d61c22d92c96900b3c4948b6aeea218d3214b676a65df48e7b8555604c7fe2` (equal to the Hub's LFS id); 503 tasks; domain "Code Repository Understanding" = **50 tasks** (sub-domain "Code repo QA" 50; difficulty easy 18 / hard 32; length class short 12 / medium 9 / long 29); multiple choice A–D (chance 25%). Paper: CodeQA from LongBench-v2's code-repository split, "a fixed number of files" per instance, 23K–4.2M tokens (v3 §3.1, Table 1) [Src].

**Token counts [obs]** (`tools/codeqa_tokens.py`; Qwen3-4B-Instruct-2507 tokenizer at revision `cdbee75…`, `tokenizer.json` sha256 `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`): min 24,386, median 503,440.5, mean 1,071,100, max 4,163,702 (the paper's 23K–4.2M); 3.876 characters per token (median).

| Tokens | ≤ 32K | ≤ 64K | ≤ 128K | ≤ 256K | ≤ 512K | ≤ 1M | > 1M |
|---|---|---|---|---|---|---|---|
| Tasks (cumulative) | 3 | 6 | 15 | 19 | 25 | 30 | 20 |

**Length rule (proposal; fixed before any run).** Keep a task iff its context has **≤ 262,144 Qwen3 tokens** (19 tasks), with the context unchanged. No truncation: cutting a repository can remove the files the question is about, which changes the task.

| Rule | Tasks | Context tokens (sum) | d1 runs (4 seeds) | Sub-calls (est.) | GPU-h point (upper) |
|---|---|---|---|---|---|
| ≤ 128K | 15 | 1,084,819 | 60 | about 15,400 | about 3.1 (6.2) |
| **≤ 256K (proposed)** | **19** | **1,896,582** | **76** | **about 26,900 (about 354 per run)** | **about 4.9 (9.8)** |
| ≤ 512K | 25 | 4,174,070 | 100 | about 59,300 | about 9.5 (19; two sessions) |

Granularity: with 19 tasks one task moves the score by 5.26 points.

## 3. S-NIAH (RULER)
**Source [obs].** `github.com/NVIDIA/RULER` (license Apache-2.0; `main` at `db43f92ff634bbce1c33d1fb15858aec4bba509a`). `scripts/synthetic.yaml`: `niah_single_1` = noise haystack, word key, number value; `niah_single_2` = essay haystack (Paul Graham essays), word key, number value; `niah_single_3` = essay haystack, word key, UUID value. `scripts/data/prepare.py`: `--random_seed` (default 42), `--num_samples`, `--max_seq_length`, `--tokenizer_type hf`.
**Paper [Src].** 50 single-needle tasks, "finding a specific phrase or number in a large set of unrelated text", following RULER's single NIAH (v3 §3.1); lengths 2^13–2^18 in v1 (2^13–2^20 in v3, Figure 1). The RULER variant is not named [Unv]. Wang 2026 (arXiv 2603.02615) used the first 20 RULER S-NIAH samples per condition.

**Proposal.** Variant `niah_single_2` (a number hidden in unrelated essays: the paper's wording); tokenizer = the Qwen3-4B tokenizer above (`--tokenizer_type hf`); `--random_seed 42`; lengths 8,192, 16,384, 32,768, 65,536, 131,072, 262,144 (2^13–2^18, as v1); generated locally on CPU; d1, 1 seed; score = RULER's string match of the needle value.

| Samples per length | Tasks | GPU-h point (upper) by the cost model |
|---|---|---|
| 20 (as Wang 2026) | 120 | about 6.8 (13.6) |
| 50 (as the paper) | 300 | about 17 (34) |

[Hyp] The cost model is fitted to OOLONG, where the root labels every line through sub-calls; a needle task can be solved by a keyword search in the REPL (the library prompt allows it), so the real cost is probably lower. Proposed start: 20 per length.

## 4. The current d1 prompt against the paper's Qwen3-8B prompt (1d)
**Current d1 [obs].** Arm "lib" = the pinned library's default system prompt (`third_party/rlm` `d04208a`, `rlm/utils/prompts.py`): `RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM` (orchestrator on); 5,357 characters in a G trace; root and sub-calls Qwen3-4B-Instruct-2507 served with `max_model_len` 32,768; 12 turns; root max_tokens 2,048; user message "Turn i/max".
**Paper 1d [Src].** v3 Appendix C.1, "RLM(Qwen3-8B, depth=1)", a diff against the GPT-5 prompt (1a), used for the fine-tuned RLM-Qwen3-8B (§3.2: Qwen3-8B as root with Qwen3-8B sub-calls).

| Point | Current d1 (library) | Paper 1d (Qwen3-8B) |
|---|---|---|
| Context-limit warning | "Your own context window is small" (no number) | "total context window of approximately ~32k tokens"; sub-LLMs have "this same ~32k token limit" |
| Size per `llm_query` | sub-LLM context "≈ 500K chars" (system prompt) and "~100K characters per prompt" (addendum): two different numbers, both above a 32,768-token window [Syn] | "~100k chars, roughly 32k tokens" and "~24k characters" (also two numbers [Src]); batching paragraph: "aim for around ~10k-15k characters per call" |
| Batching advice | fat prompts, "~20 prompts per batch", prefer `llm_query_batched`; filter with Python first; a keyword / regex search is fine when it pins the answer | chunks of 50–100 items (10–20 calls); "2-3 documents per sub-LLM query"; "always respect the ~32k token limit" |
| Worked example | none | `chunk = context[:1000]` and a chunked loop |
| FINAL_VAR example | none (no FINAL_VAR in the library) | a bare `FINAL_VAR(final_answer)` line after the example |
| How to answer | set `answer["content"]` and `answer["ready"] = True` in a REPL block; only after printing the candidate answer; "submit your best inference" when turns run out | `FINAL(...)` or `FINAL_VAR(variable_name)`, "NOT in code or repl tags" |
| Planning | "act as an orchestrator, not a solver"; plan the turns, verify each step | "Think step by step" (unchanged from 1a) |
| REPL output limit | outputs over ~20K characters are truncated | not stated in the diff |

[Syn] For a 4B model with a 32,768-token window, the library prompt suggests per-call inputs about 7 to 50 times larger than 1d's (100K–500K against 10K–15K characters) and gives no worked example; 1d is the closer match to the setting of this repository. A prompt change is a new arm and needs its own registration.

## 5. Open questions
- [OQ] Is `mit-oasys/oolong-pairs` the authors' release? Its answers match the local recomputation exactly (20 of 20), so the question matters for citation, not for the data.
- [OQ] Which RULER variant the paper used for S-NIAH.
- [OQ] Whether d1 on these benchmarks should keep the library prompt (comparable with every stored d1 run) or use 1d (closer to the paper's small-model setting).
