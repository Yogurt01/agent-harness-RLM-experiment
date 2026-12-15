# Map-extract: the harness scans the context before the root starts — PILOT REGISTRATION 2026-12-16

**Status:** **PILOT, descriptive, run once** (no confirmatory test, no p-value). Written on the project lead's order of 2026-12-16, after the coverage gate ended in STOP ([results/coverage-gate.md](../results/coverage-gate.md), `e2b4c30`). This commit holds the registration text, tools and tests; the approval is a separate commit (decision-log row with this registration's hash and the two kernel sha256). Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by a tool named here.

**Reliability statements (from CLAUDE.md):**
- The depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

**Question [Hyp].** If the harness itself reads the whole context before the root starts — one request per consecutive part, with one fixed, task-agnostic request for the details needed to answer the question — and hands the replies to the root as a REPL variable, does the depth-1 RLM of Qwen3-4B-Instruct-2507 score higher on OOLONG S1 16K without losing on CodeQA? Motivation [Src]: in the coverage gate most runs read little of the context and a prompt to read more barely changed that (CF on S1: 147 of 160 runs prompted, mean coverage 0.028 before a prompt and 0.0375 after; B2 / CF runs without a sub-call 75.0% / 70.8% of the diagnosed S1 runs; [results/coverage-gate.md](../results/coverage-gate.md), gate records and stage diagnosis). Map-extract makes full coverage a harness step instead of a request to the model.

## Arms
| Arm | Runs | Prompt and harness |
|---|---|---|
| **B1** (stored) | S1: the 40 seed-1 runs of versions 27/28 arm "lib" (`outputs/kb/kb`, `outputs/kb2/kb2`); CodeQA: the 19 seed-1 runs of the CodeQA d1 kernel k1 (`../analysis-raw/codeqa-d1/k1/`) | library prompt `RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM` (`third_party/rlm` `d04208a`), metadata message unchanged |
| **ME** (new) | S1: 40 tasks × seed 1; CodeQA: 19 tasks × seed 1 | B1's prompt and settings + the map-extract step (below) |

All other settings of ME are those of the d1 baselines: depth 1, 12 turns, 900 s per task with the deadline guard (`tools/deadline_guard.py`), root `max_tokens` 2,048, sub-call `max_tokens` 1,024, temperature 0.7 / top_p 0.8 / top_k 20, thinking off, 20,000-character REPL cut, client timeout 600 s, Qwen3-4B-Instruct-2507 at `cdbee75…`, vLLM `max_model_len` 32,768, sampling seed 1; the root can still call `llm_query` / `llm_query_batched` [Src] (`docs/codeqa-d1.md`, "Arm"). B1 ran in other sessions; B1's S1 runs ran in the version-26 runner **without** the deadline guard ([coverage-gate.md](coverage-gate.md), Arms) [Src]. ME − B1 is therefore harness step + session (+ guard on S1), not the step alone; this is a limit of the pilot.

## ME: the map-extract step (runner only; no library file edited)
| Part | Definition (fixed before any run) |
|---|---|
| When | in `run_one`, before the root's first turn (before the RLM call); arm ME at depth 1 only |
| Parts | `context` split into consecutive, non-overlapping parts of **≤ 12,000 Qwen3 tokens**, counted by the served model's tokenizer (vLLM `POST /tokenize`, no special tokens). A part ends at the latest line end that fits (exponential, then binary search over line ends); if a single line does not fit, the part ends inside it at the latest character that fits. The parts join back to the context exactly (`tools/test_me.py` C1, C2) |
| Request | one request per part to the served model, as a sub-call of d1: a single user message, `max_tokens` 1,024, temperature 0.7, top_p 0.8, top_k 20, thinking off, seed = the run's seed; up to 8 requests at a time |
| Prompt (fixed; only the fields vary) | "You will see one part of a long context and a question about the whole context.\n\nQuestion:\n{QUESTION}\n\nPart {PART} of {PARTS}: characters {START} to {END} (lines {LINE_START} to {LINE_END}) of the context.\n&lt;part&gt;\n{TEXT}\n&lt;/part&gt;\n\nList every detail in this part that is needed to answer the question, one detail per line, each with its position (line number or character range in the context). If nothing in this part is relevant, reply NONE." QUESTION = the task's root prompt as the root receives it; TEXT = the part. sha256 `937d78d7b239468be893853f6ae74abf0708ba22f008bcd3e1a72a78e85cba02`, checked in the kernel before every run. No benchmark name, label, task rule or answer format (`tools/test_me.py` F1) |
| REPL variable | `evidence` = list of `((start_char, end_char), reply)`, one per part in order; `reply` is None when the request failed or was skipped. Set in the root's REPL when the environment is created (before turn 1) |
| Sentence for the root (fixed) | appended after one blank line to the library's metadata user message (the root's first user message): "The harness has already scanned the whole context: its findings for each consecutive part of `context` are in the REPL variable `evidence`, a list of ((start_char, end_char), findings) pairs (findings is None if the scan of that part failed)." sha256 `cbf2837b1c1d95a707842afd9cc340d788c09babd4809ac0f0ee842e63b83475` |
| Time | the step has its own budget of **600 s** per run (counting and requests; parts not started by then are skipped); it is outside the root's 900 s guard, so the root keeps B1's budget. A run starts only if 1,620 s (900 + 120 + 600) remain in the kernel |
| Failures | a failed request (HTTP error, timeout) → `None` for that part, counted by type; a prompt over the model length → counted (`prompt_too_long`); a reply cut at 1,024 tokens → counted (`finish_length`); a failure of the counting step → no part, `evidence = []`, counted (`chunk_error`); the run continues in every case |
| Records (row field `map_extract`; counts only) | parts, tokens per part, `/tokenize` calls, requests made / ok / NONE replies, errors by type, `prompt_too_long`, `finish_length`, prompt and completion tokens, reply characters, seconds (counting and whole step), covered characters = context characters, `evidence` injected, sentence added; per part: tokens, finish reason, error, NONE, seconds. The replies themselves go to `out/map_extract/<run_id>.json` (raw output, never committed) |

Implementation: `tools/me_build.py` edits M1–M7 (M1 the block above; M4 `me_extract` before the RLM call; M5 `map_extract_patches`: runtime wrappers of `get_environment` and `build_rlm_system_prompt` as bound in `rlm.core.rlm`, restored after the run). With ME off the runner behaves exactly as the d1 runner (`tools/test_me.py` B1: same rows and same request bodies).

Part counts on the real contexts [obs] (`tools/me_analysis.py --cost-only`, local Qwen3 tokenizer `aeb13307…`, same algorithm): S1 **2 parts in every task** (80 in all); CodeQA 3–22 parts per task (median 8; 168 in all); largest extraction prompt 12,556 tokens (limit of a request 31,744).

## Data and measures
- **OOLONG S1 16K:** the 40 option-H tasks (task set `h40`, as B1), seed 1: **40 runs**, run ids `oolong_<id>_d1_L20000_s1_ME`; scored in the kernel with `oolong_synth_score`, as B1.
- **CodeQA:** the 19 registered tasks (`tools/cqd1_tasks.json`; LongBench-v2 `data.json` sha256 `15d61c22…`, checked in the kernel), seed 1: **19 runs**, run ids `codeqa_<id>_d1_L20000_s1_ME`; scored offline (`tools/cqd1_score.py`, official reading; failed or missing run = 0).
- **Measures:** S1 **official OOLONG score with partial credit** (mean over the 40 runs; primary for the rule) and fully correct share; CodeQA **accuracy** (official reading).
- **B1 seed 1, reproduced [obs]** (`tools/me_analysis.py --reproduce-only`): S1 official mean **39.590**, fully correct **37.5** (15 of 40); CodeQA **31.58** (6 of 19; equal to the seed-1 row of [results/codeqa-d1.md](../results/codeqa-d1.md)). The S1 seed-1 values were not published before; they are recomputed from the stored rows.
- **Completeness:** the rule is applied only when ME has a row (status other than `skipped_budget`) for all 40 + 19 runs; otherwise the result is INCOMPLETE (no decision) and the missing runs go to a continuation kernel of the same runner (`--only-run-ids`, earlier output as `kernel_sources`), pushed only with the lead's approval. Runs with status `timeout` or an error are data and are scored as returned.

## Decision rule (fixed; no p-value)
- **FULL** — write the registration of a full experiment (4 seeds, with tests, ME against B1 re-run in the same session) — **iff** ME − B1 on the S1 official score **≥ +5 points** AND ME − B1 on CodeQA accuracy **≥ −5 points**.
- Otherwise **STOP**: this direction ends.
- FULL starts no run by itself; the full experiment needs its own registration and approval.
- Scale of one task: S1 one task changing by a full point = 2.5 points (so +5 is two tasks' worth); CodeQA one task = 5.26 points (so ≥ −5 means no net loss of a CodeQA task).

## Descriptive (no test)
- Fully correct share (S1); per-task differences ME − B1 (task codes S01–S40); runs up / down / tied; CodeQA tasks up / down.
- Workflow levels W0–W3, coverage, H flags and runs without a root sub-call, for ME and B1 seed 1, with the existing tools and definitions unchanged (`tools/cg_analysis.diag_s1`: `stage_diagnosis` + `stage_followup1`; `tools/cg_analysis.diag_cq`: `cqd1_analysis.diag_run`). These measure the **root's** reading; the extraction step covers every part by construction and is reported separately.
- Share of ME runs whose root code uses `evidence` (any code block naming it).
- Cost of the extraction step (parts, requests, NONE replies, errors, prompts over the length, replies cut, tokens, seconds) and of the whole run (root sub-calls, tokens in / out with and without extraction, wall time, timeouts) per arm.
- Run status, ended by, guard stops.

## Limits
- One seed: a pilot, not a test. ±5 points on S1 is two tasks' worth; on CodeQA one task is 5.26 points; seed-to-seed differences of B1 alone are of this size (CodeQA B1 per seed 31.58–36.84%; [results/codeqa-d1.md](../results/codeqa-d1.md)) [Src].
- B1 is from other sessions and (S1) another runner without the deadline guard.
- The 40 S1 tasks come from 2 distinct context windows ([coverage-gate.md](coverage-gate.md), Limits).
- ME spends more model time than B1 (the extraction step is extra and outside the root's 900 s); a gain may come from that extra compute, not from the root's use of `evidence`.
- The extraction request includes the task's root prompt (its question and, on CodeQA, the answer choices and format line); the harness text itself is the same for every task.
- The extraction replies are not checked against the gold; their quality is not measured.

## Kernels
Built by `tools/me_build.py` (ha-a runner of version 32 + edits M1–M7 + the deadline guard; the CodeQA kernel also edits C1–C3 of `tools/cqd1_build.py`) into `../kaggle-push/rlm-<name>/`; private kernels `bnnguynhu/rlm-<name>`, T4, internet on.

| Kernel | `run_rlm.py` sha256 | Bytes | Runs | Cap | GPU-h point / high / upper (uncapped) |
|---|---|---|---|---|---|
| `me-oolong-s1` | `7d25e1138d9de6acf58adbd240a3ef2a159335a76e74c0f7bdea7835cdb6b5c9` | 177,556 | 40 | 14,400 s (4 h) | 1.15 / 2.68 / 17.06 |
| `me-codeqa-s1` | `ebfac5edfe68aba872e684f5f06c77481036183783496171e0657de034694ae1` | 185,364 | 19 | 12,600 s (3.5 h) | 0.79 / 2.29 / 8.14 |

- **Estimates [obs/Hyp]** (`tools/me_analysis.py --cost-only`; 1 GPU-h per kernel hour): point = start-up 230 s + prefill of all extraction prompts at 3,000 tokens/s + 300 output tokens per part at 60 tokens/s + the B1 seed-1 root time (S1 3,332.5 s; CodeQA 1,133.5 s); high = start-up + per run min(prefill + 1,024 tokens per part at 32 tokens/s, 600 s) + per run min(2 × its B1 time, 930 s); upper = every run at 600 s + 930 s. Throughputs from the vLLM logs of the coverage-gate kernels (prefill up to about 3,100–3,300 tokens/s, generation about 31–34 tokens/s with one request, up to 67 with several) [obs]. The coverage-gate kernels used 0.74 × (B2 S1), 1.55 × (CF S1), 2.72 × (B2 CodeQA) and 4.14 × (CF CodeQA) their point estimates (kernel times 10,411.5 / 21,820.0 / 13,917.5 / 21,156.0 s against 3.92 / 3.92 / 1.42 / 1.42 h) [Src] (LOG 2026-12-15); the caps (4 h, 3.5 h; 7.5 GPU-h in all) lie above the high estimates and above 3 × the point estimates (3.45 h and 2.37 h). Runs not started before the cap are skipped (INCOMPLETE, see Completeness). Quota: 30 GPU-h per week; 9.80 h left until 2026-12-19 [Src] (LOG 2026-12-15).
- **Push (only with approval; one push per kernel):** `~/.local/bin/kaggle kernels push -p ../kaggle-push/rlm-<name> --accelerator NvidiaTeslaT4 --timeout <cap>` (14400 for `me-oolong-s1`, 12600 for `me-codeqa-s1`).

## Tests (2026-12-16) [obs]
`tools/test_me.py` (output `experiments/rlm-repro/outputs/me_test.txt`): **10 / 10 PASS** — chunking on 14 synthetic contexts and 3 real contexts (C1, C2: complete, no character lost, every part within the limit, line ends, maximal parts); fixed texts (F1: fields only, no benchmark-specific word, one-pass filling, same skeleton for different tasks, sha256); in-process runs on a mock server with `/tokenize` (E1: extraction requests with the sub-call settings all before the first root request, `evidence` present in the REPL at turn 1 with the expected parts, sentence added once, row record, raw file; E2: context-length error, cut reply and budget skips counted); ME off (B1: arm L at depth 1 gives the same row and request bodies as the runner without the ME edits); kernels (K1: identical rebuild, compile, < 1 MiB, `check_module`, no dataset text, push flags; K2, K3: mock dry runs of both kernels through the worker); analysis (A1: B1 seed-1 reproduction, rule boundaries, `RUN = False` exits 3). A mutation check (scratch only) confirmed that the chunking check rejects a partition that loses a character, fixed-size cuts and non-maximal parts.

## Files
`tools/me_build.py` (kernels), `tools/me_analysis.py` (analysis, `RUN = False`; `--reproduce-only`, `--cost-only`), `tools/test_me.py`, `experiments/rlm-repro/outputs/me_test.txt`.
