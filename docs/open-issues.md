# Open issues

**As of 2026-10-26.** Labels: [Src] source with locator, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified. Locators: [LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md).

## 1. Batching bug in the `rlm` library (event loop closed)
- **Mechanism [Src] `LOG.md:494`:** `LMHandler._handle_batched` runs every batched request in a new event loop (`asyncio.run`, `rlm/core/lm_handler.py:100`), while `OpenAIClient` keeps one `AsyncOpenAI` client (`rlm/clients/openai.py:83`). Keep-alive connections opened in an earlier, closed loop are reused, and those calls fail with "Event loop is closed". `_llm_query_batched` returns the failures as `"Error: llm() call failed - Event loop is closed"` strings and does not log them. vLLM 0.8.5 closes idle keep-alive connections after 5 s, so the first batch of a turn mostly survives. Single `llm_query` calls use the sync client and are unaffected.
- **Impact [Src] `LOG.md:499-517`:** in v3, 561 of 1,612 depth-1 sub-calls (35%) failed silently in three runs (14000020, 14000049, 14000057). **Depth-1 results of v2 and v3 are unreliable**; their scores and any Δ are unknown, not bounded. v1 depth 1 used only single calls and is unaffected; all depth-0 results are unaffected.
- **Confirmation [Src] `LOG.md:740-777`:** the real-vLLM replay R1 reproduced the pattern (14000057: 188 in each of 3 repetitions, v3 188; 14000020: 190, v3 190; 14000049: 183/175/187, v3 183). 1,303 of 1,679 failed calls (78%) reached vLLM and were aborted; 376 (22%) were never received; none completed. `default_headers={"Connection": "close"}` gave 0 errors in all six turns.
- **History [Src] `LOG.md:474`:** batched `asyncio.run` since 2025-12-27, shared `AsyncOpenAI` since 2026-01-04: the failure condition existed at the Alizadeh and Zhang-v3 dates, not at the Zhang-v1 date. Whether it fired in their runs is unknown [OQ].
- **Upstream [Src] `LOG.md:519-521, 553-556`:** `origin/main` still at d04208a on 2026-10-22; no branch changes the two relevant files; no issue or pull request reports the failure. **No upstream fix was found, and the bug has not been reported by the project.** Whether to report it is a decision for the project lead ([roadmap.md](roadmap.md), R10).

## 2. Stderr traceback with the workaround
- With `Connection: close`, 1 of 6 replay turns (14000020 turn 5) printed an asyncio traceback ending in "RuntimeError: Event loop is closed" to stderr, with no failed call. [Src] `HANDOFF.md` §3; `LOG.md:776`
- In a real RLM run that stderr would be shown to the root model and counted as an error turn (`format_execution_result` includes stderr; `_check_iteration_limits` treats stderr as an error). [Hyp, from code] `LOG.md:776`
- **Decided (2026-10-27):** **R4 rule (APPROVED by the project lead, 2026-10-27; mentor review pending): narrow filter in the runner.** From each REPL code block's stderr, remove only a block that ends with the line "RuntimeError: Event loop is closed", consists of a "Traceback (most recent call last):" header (optionally preceded by one "Exception ignored in: …" line) followed only by frames in `…/asyncio/*.py` and their indented source lines, and occurs in a code block during which no sub-call failed. Anything else stays in stderr: a frame outside asyncio, another message, a real error elsewhere in the same stderr (only the pure block is removed). Every removal is logged per run (code-block index, characters, sha256 prefix of the removed text, number of batched calls in that block) and counted (`eventloop_tracebacks_removed`; tracebacks left in place: `eventloop_tracebacks_kept`, with the reason). Implementation: `filter_eventloop_tracebacks` and `eventloop_stderr_filter` in `kernel/run_rlm.py`; unit tests `experiments/rlm-repro/tools/test_r4_filter.py` (13 cases, all pass). **Mixed stderr (explicit, accepted by the project lead 2026-10-27):** only a pure asyncio traceback block is removed; any real error in the same stderr is kept unchanged; a traceback whose frames mix user code (or any non-asyncio file) with asyncio frames is never removed, even if it ends with the event-loop message; a bare message line or a header-less fragment is kept. How often it reaches `REPLResult.stderr` on real vLLM is measured in the depth-1 pilot (not measurable on the mock: 0 in 120 patched turns). [Src] [gap1-go-stop-rules.md](gap1-go-stop-rules.md) G3

## 3. Fixed 300 s sub-call timeout
- The client socket timeout for batched requests is hard-coded (`comms_utils.py:179/231`). [Src] `LOG.md:548`
- In v2, run 14000021 sent one batch of 388 prompts; every prompt hit the 300 s timeout on the client although vLLM completed the requests; 60 more calls were lost later in the run and were not replayed. [Src] `LOG.md:496, 506, 513`
- **Mitigation (not yet implemented):** split batches above about 20 prompts in the runner. [Src] `LOG.md:548`

## 4. Table 1 cell: GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3)
**Unexplained.** Two hypotheses remain open [Src] `LOG.md:634-642`:
- (a) Transcription error or table edit in v3: the cost is identical in all versions ($0.43 ± $0.85); all three versions say RLM(GPT-5) beats the base model on OOLONG "by 28.4%", which equals (56.5 − 44.0)/44.0, while 56.0 gives 27.3%; v3's depth-2 row shows 56.5.
- (b) Different scoring in v3: v1/v2 state numeric partial credit 0.75^|y−ŷ|, v3 does not; v3's Figure 9 implies 28/50 = 56.0. Against (b): Qwen3-Coder depth 0 is 43.5 in all versions although Figure 9 implies 44.0, and the 28.4% sentence was not updated.
- **What would settle it:** a statement of v3's OOLONG scoring, per-task scores, an erratum, or the Table 1 evaluation code. None found.

## 5. Unpinned details
| Detail | Status | Label |
|---|---|---|
| Truncation length, root-iteration cap and temperature behind Zhang's Table 1 | Not stated in any version | [Src] `additional-information.md:11` |
| Zhang's stdout handling | "constant-size metadata" (v2/v3 §2) vs. 20,000 characters (`rlm`) vs. 100,000 characters (`rlm-minimal`) | [Src] `LOG.md:462` |
| Alizadeh's depth-0 ("no sub-calls") prompt and truncation length | Not published | [Src] `LOG.md:392` |
| Model revisions used on Kaggle | Inferred from the Hugging Face commit history, not recorded in the kernel logs; assumes no force-push | [Src] `HANDOFF.md` §4 |
| Client lock `kernel/rlm-lock.txt` | Resolved without a date cut-off; a re-resolve may differ | [Src] `HANDOFF.md` §6 |
| Seeds in v1–v3 | None (per-request seeds start in v4) | [Src] `LOG.md:261` |
| Qwen3-Coder-480B context window | Not stated in either paper | [Src] `paper_review/SRLM.md` (Grader and bins) |

## 6. Which implementation produced Zhang's Table 1 and Alizadeh's runs
- Zhang v3 App. C.3: the LongCoT harness "was forked from the original implementation used for evaluating Table 1"; whether that equals a commit of the public library is not stated. [Src] `LOG.md:391`
- Candidates: `rlm-minimal` (blocking sub-calls, matching v1 App. B "blocking / sequential calls"; 100,000-character cut; 20-iteration default), the main `rlm` library at the v1 date (6f54d98; 20,000 characters; 30 iterations), or unreleased code. [Src] `LOG.md:451-467`; [Hyp] which one
- Alizadeh: no RLM code source or commit stated; 30 steps equals the library default at their date. [Src] `LOG.md:388, 392`; whether they used the library is [Unv].

## 7. Smaller issues
- **Replay count for 14000049** varies between repetitions (175–187); one value fell outside the pre-registered range. Hypothesis: latency-dependent connection expiry. [Src] `LOG.md:764, 775`; [Hyp] cause
- **Undefined replay verdict:** the replay rule's "confirmed" required server-side request counts to equal logged calls, which failed for every failing turn; no category was defined for that case. [Src] `LOG.md:767`
- **Depth-0 prompt leak:** the library's metadata user message always says "Each sub-LLM call can handle roughly ~100k tokens at once", also at depth 0. [Src] `LOG.md:30`
- **Arm P fidelity in option H (v5) [Src]/[Hyp]:** the adapted P drops Zhang App. C (2)'s context-metadata line (context type, total characters, chunk lengths); the library's metadata user message gives equivalent type and length information in both arms (one chunk for a string context) but adds the sub-LLM sentence above in both arms, which contradicts P's "no sub-calls" system prompt and is consistent with L's. A possible contributor to the measured L − P = +16.9 points [Hyp]; not varied. v5 therefore compares the prompts as implemented, not Zhang's original prompt; Step A's prompt-matched Δ_L = d1 − d0(L) is unaffected. Testing it would need a runtime patch of the metadata message (one more prompt variant). See [results/v5-option-h.md](../results/v5-option-h.md), "Arm P fidelity".
- **Usage accounting:** with `sub_sampling_args` the library merges usage by model name, so root tokens are dropped when sub-calls occur; token totals are taken from trajectories instead. [Src] `LOG.md:107`
- **Timeout overrun:** `max_timeout` is checked only between iterations; a v2 iteration ran 1,143 s against a 900 s cap. [Src] `LOG.md:150`
- **`compare.py --digest`:** `LOG.md:55` (v1) runs `compare.py … --digest`, and the docstring of `compare.py` still lists it, but the current argument parser has no `--digest` option (checked 2026-10-26). `outputs/v1/digest.md` was therefore produced by an earlier version of the script. [Src] `compare.py:5, 193-197`
- **Tables not rebuildable from a fresh clone:** `results/tables/build_tables.py` reads `experiments/rlm-repro/outputs/v*/metrics.csv` (git-ignored, dataset text) and `outputs/replay_v1/replay_results.jsonl`. A fresh clone lacks the `metrics.csv` files, so `configurations_v1_v4.csv` can be rebuilt only with the local `outputs/` folder or the backup archive (or after regenerating `metrics.csv` with `compare.py` from the trajectories and the shard, which are also outside git). [Src] `results/README.md`
- **Naming collision:** `HANDOFF.md` §5 "Step A / Step B" vs. `LOG.md:356-363` "options A–E" (option A = memory check). The docs use "Step A" and "memory check". [Src]
- **Prime Intellect results** exist only in charts; RLMEnv source code not opened. [Unv] `additional-information.md:114-115`

## 8. Unresolved citation-search entries (to read later)
From the Gap 1 citation search of 2026-10-26 ([reading-list.md](reading-list.md), "Gap 1 citation search"). Both are possible PARTIAL overlaps; neither changes the G0 outcome until read ([gap1-go-stop-rules.md](gap1-go-stop-rules.md), DRAFT). [Src] `reading-list.md`
- **Tripathi 2026, "Async Budgeted Sandbox Runtime for Recursive Language Models: Improving Reliability, Cost Stability, and Safety"** (AIAI 2026, IFIP AICT 793, DOI 10.1007/978-3-032-30801-6_3). Token/cost budget enforcement in an RLM runtime; depths and Δ unknown. Full text paywalled, not accessible to the project lead as of 2026-10-26; to be read later. Also relevant to R4 (async sub-calls and the stderr traceback, §2). [Unv]
- **"Optimal Context Stopping for Large Language Models"** (OpenReview UtS1BwTilq). The paper-reading agent was blocked by a bot check; the project lead can download it in a browser. To decide: whether observation or context budgets are varied inside agent or REPL loops (→ PARTIAL) or only for plain inputs (→ RELATED). [Unv]
