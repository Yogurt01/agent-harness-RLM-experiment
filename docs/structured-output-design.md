# Structured sub-call replies (direction (a)) — DESIGN (2026-12-21)

**Status:** design for the project lead's order of 2026-12-21 (direction (a), chosen by the mentor: the harness makes the sub-model return a short fixed format instead of free text). It is the basis of the **registration** [structured-output.md](structured-output.md) (draft `8b6279f`, finalised 2026-12-21). Nothing has been run on a GPU. No held-out result has been looked at. Labels: [Src] source, [obs] measured on stored data or offline, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). Never present them as evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (`docs/reading-list.md`).

## 1. Evidence the design starts from

| Finding | Number | Source |
|---|---|---|
| Cause 1: after a coverage prompt the root did not delegate the unread part | no delegation after any prompt in 142 of 147 prompted S1 runs and 23 of 33 CodeQA runs; delegation of unread context in 5 of 291 next turns on S1, 11 of 52 on CodeQA | [cf-failure-analysis.md](../results/cf-failure-analysis.md), A2 and "Conclusion of part A" item 1 [Src] |
| Cause 5: more reading did not give better answers | S1 changed answers 22 better, 15 worse; CodeQA runs reading ≥ 80% of the code correct in 8 of 42 (19.0%), below the arm's 23.68% | same file, item 5 [Src] |
| Cut sub-call replies hide what was read | 17 CF CodeQA runs and 5 B1' S1 runs count a chunk as seen whose sub-call reply was cut at 1,024 tokens | same file, A7 [Src] |
| Base delegation of the B1' prompt | runs without a completed sub-call: B1' 58 of 144, B2 108 of 144 | [b1r-rerun.md](../results/b1r-rerun.md), table "Runs without a completed sub-call" [Src] |
| Free "list every detail" replies grow with the input | map-extract v2: S1 cut at 4,096 in 58 of 160 replies (0.3625), mean 2,712.5 output tokens; v1: 65 of 80 cut at 1,024 (mean 911.3) | [map-extract-pilot-v2.md](../results/map-extract-pilot-v2.md), lines 3 and 62–63 [Src] |
| A point estimate of the cut share failed by a factor of ten | map-extract v2 S1 estimate: point 0.037, upper 0.434; measured 0.3625 | same file, line 49 [Src] |
| Sub-call replies are not reliable counters | count replies exact against the chunk's gold counts on S1 in 5.19%; S1 sub-call label accuracy 73.75% | [stage-diagnosis-d1.md](../results/stage-diagnosis-d1.md), lines 121 and 128 [Src] |
| Where S1 wrong runs fail | wrong S1 runs by primary stage: P 42 (42.0%), D 48 (48.0%) of 100 | same file, §1 [Src] |

[Syn] Free-text sub-call replies have two problems. First, their length is set by the model and grows with the input, so they get cut. Second, the root has to parse prose. A fixed, bounded record addresses both (the cut and the parsing in the root). It does not address cause 1 (the root not delegating). That cause is left to the base prompt: B1' delegates in more runs than B2.

## 2. Two placements

| | (i) Structured sub-call (**chosen**) | (ii) Structured scan |
|---|---|---|
| What changes | Every `llm_query` / `llm_query_batched` call the root makes gets a fixed format note. The reply is constrained to one bounded JSON record, parsed by the harness and returned to the root as a short rendering. The records are also returned as a list. The root still decides what to send and when. | The harness splits the context into parts and sends each part with the question to a sub-call that returns a bounded record. The root receives the records. |
| Causes targeted | Cut and unreadable replies (A7; behind cause 5). Aggregation in code over `sub_llm_records` rather than reading prose (the D stage, 48 of 100 wrong S1 runs) [Hyp]. Not cause 1. | Cause 1 (reading no longer depends on the root) and the cut. |
| Why general | One note, one regex and one rendering for every benchmark. The harness reads only the reply string. No field names a label, a question kind or a benchmark (automatic scan G1 in `tools/test_so.py`). | Also general, but it fixes how the context is read, which is the harness-driven scan. |
| Relation to map-extract | None: the root's own calls, no harness scan. | It is the map-extract family. Map-extract ended by its registered stop rule (decision-log 2026-12-16: "the map-extract direction ends; there is no v3"). |
| Would map-extract's failure recur? | No cut by construction (bound below). | Not as a cut: the grammar bounds every record. It would recur as **silent loss**. A 4,000-token S1 part holds many instances, and 6 items of ≤ 56 characters cannot carry them. Map-extract's free replies were long because the content is long (2,712.5 tokens on average). Bounding them drops content instead of cutting it. Aggregating per-part counts relies on replies that were exact in 5.19% of chunks. |
| Risks | The root may not use the records. The bound can drop details a free reply would have given. Grammar overhead per token (§6). | Above, plus re-opening a direction closed by its own rule. |
| Cost (GPU-h, high, main) | 21.72 (registration) | Not estimated (rejected) |

**Choice: (i).** It changes one thing in B1' (the reply format), does not reopen the closed map-extract family, and its main risk (dropped detail) is visible in the records and in the score.

## 3. Schema (fixed before any run)

The reply is one compact JSON object with a fixed key order, enforced by vLLM guided decoding (`guided_regex`, xgrammar backend) and checked again by the harness:

| Field | Type | Limit | Meaning given to the sub-model |
|---|---|---|---|
| `answer` | string | ≤ 160 characters | the answer to the request |
| `relevant` | boolean | – | the text given contains information the request needs |
| `items` | list | ≤ 6 items | details the answer rests on |
| `items[].key` | string | ≤ 24 | name of the detail |
| `items[].value` | string | ≤ 56 | value |
| `items[].where` | string | ≤ 16 | position in the text given (for example a line number) |

- **Strings:** printable ASCII without `"` or `\` (`[ !#-\[\]-~]`).
- **Longest accepted reply:** 974 characters (`so_max_chars()`, equal to the regex's maximum width; test G2). Every token is at least one ASCII character, so a reply has ≤ 974 tokens plus the stop token = **975 < 1,024**. The sub-call `max_tokens` stays B1''s **1,024**.
- **Texts (fixed):**
  - the format note appended to every sub-call prompt (614 characters, 151 tokens);
  - the retry note (96 characters, 22 tokens);
  - one sentence appended to the root's metadata message (333 characters, 87 tokens);
  - the error string for a final format failure.
  
  All are in `tools/so_build.py`, with their sha256 recorded in each row.
- **Rendering to the root:** the answer line, then one line `- key: value [where]` per item. The parsed records go to the REPL list `sub_llm_records`.

**Malformed output.**
- A reply that does not fully match the regex, or does not load as JSON, is retried once with the retry note appended. At most 2 attempts in total (`SO_MAX_ATTEMPTS = 2`). In a batched call, only the failed prompts are re-sent, as one batch.
- If the second attempt also fails, the root receives the fixed string "Error: the sub-LLM reply was not in the required format."
- A request error of the library ("Error: …", for example a prompt too long) is passed through unchanged and not retried. It is counted separately.
- **Preflight (every kernel, before the first run):** two guided probe requests; the second carries no format note. Both must return a valid record with finish reason "stop". Otherwise the worker stops before any run (`so_preflight.json`; test P2). This makes the "enforced" assumption below checkable in each session.

## 4. Conservative cut and parse estimates (before any run)

| Quantity | Conservative bound | Basis |
|---|---|---|
| Reply cut at `max_tokens` | **0** | grammar bound 975 tokens < 1,024 (§3); offline: 200 of 200 grammar walks valid, max 872 tokens (`outputs/so_grammar_check.json`) [obs] |
| Final format failures | **0** | every reply the grammar admits fully matches the harness regex and loads as JSON (200 of 200 walks; regex mismatch 0, JSON error 0) [obs] |
| New request errors from the added text | **0 of 13,988** (B1' S1), **0 of 164** (B1 CodeQA) | the largest completed sub-call input is 14,085 tokens (B1' S1) and 29,505 (B1 CodeQA), both more than 400 tokens below the 31,744-token input limit; the note and the retry add ≤ 173 tokens [obs: stored rows] |
| Existing failed sub-calls | B1' S1 20, B1 CodeQA 13 | stored rows; mostly prompt too long; not caused by the change [obs] |

- **Condition of the zero bounds:** the format must be enforced in the session. If vLLM silently ignored `guided_regex`, the free-text rates of attempt 0 below would apply and the run would be INVALID. The preflight checks enforcement before any run.
- **Why not a point estimate:** map-extract v2's point estimate (0.037) was ten times below the measured cut share (0.3625) (§1). Here the bound is structural, not estimated from free replies.
- **Caveat [obs]:** the library assigns every completion of a batched call the usage of the batch's last call (`rlm/core/lm_handler.py`, `_handle_batched`). Stored "cut at 1,024" counts from usage are therefore exact only for single calls. The SO row therefore counts cuts from the reply content (`cut_or_overlong`: a reply that starts as a record but does not match) and reports the usage-based count only descriptively.

**Parameter changes (each recorded; all before any run):**

| Attempt | Change | Result |
|---|---|---|
| 0 | Prompt-only format (no grammar) | Infeasible as a conservative bound. Stored free replies already reach 1,024 tokens and are censored there: B1 CodeQA 25 of 164 completed sub-calls (15.2%), B2 CodeQA 187 of 1,069, CF CodeQA 219 of 1,699, B1' S1 83 of 13,988 (0.59%) [obs: stored usage, with the batched-usage caveat]. A prompt alone cannot bound the length. |
| 1 | `guided_json` with `maxItems` / `maxLength` | Rejected. xgrammar 0.1.18 does not support these keywords, so vLLM 0.8.5 falls back to outlines. On the V0 engine (T4) the outlines cache is disabled unless an environment flag is set, so the guide is recompiled per request. A local outlines-core 0.1.26 compile with the Qwen3 tokenizer did not finish in more than 12 minutes of CPU. |
| 2a | `guided_regex`, limits (200, 32, 64, 24, 8 items) | longest reply 1,464 characters: no bound below 1,024 tokens |
| 2b | (160, 24, 56, 16, 8 items) | 1,232 characters: no bound |
| **2c** | **(160, 24, 56, 16, 6 items)** | **974 characters: bound 975 tokens < 1,024. Chosen.** xgrammar compile 2.27 s, cached 0.0 s [obs] |

## 5. Coverage (F4) — descriptive only

The design has no gate and no trigger, so it uses no coverage measure in any rule. CF's coverage measure is not used.

- **What F4 is:** a line-unit measure, reported descriptively (`tools/so_analysis.py`, `unit_coverage`).
- **Units:** context lines with ≥ 20 non-space characters, whitespace-normalised.
- **Seen:** a unit is seen when at least the seen share of its non-space characters lie in 20-character runs present in completed sub-call prompts or shown REPL output.
- **Coverage:** non-space characters of seen units over all units. If units hold < 50% of the context's non-space characters, window coverage is used instead.

**Offline check on B1' (registered pass rule: all 38 runs with S1 line coverage ≥ 0.90 at the first answer, A6, must have F4 ≥ 0.85):**

| Version | Seen share | Of the 38 runs ≥ 0.85 | Min | Decision |
|---|---|---|---|---|
| v1 (fixed before computing; tool sha256 `4b451b17…` recorded 2026-12-21) | 0.5 | 30 | 0.670 | **FAIL** |
| v2 (after seeing v1's per-line shares) | 0.3 | **38** | 0.979 | pass, but **not an independent validation** |

- **Why v1 failed:** in the failing runs the median covered share per line was 0.54–0.57. B1' sends lines in pieces, so about half of each line's characters appear in a 20-character run.
- **Status of v2:** chosen on the same 38 runs, so the check no longer validates it independently. This is acceptable only because F4 is descriptive here.
- **Other numbers of v2** (`outputs/so_f4_check.json`):
  - B1' S1 mean 0.4545 against gate coverage 0.0954;
  - B1 CodeQA mean 0.1367 against 0.1048 (mean |F4 − gate| 0.0326);
  - 0 fallback runs.
- **Re-confirm sentence:** CF's "confirm the answer" sentence belongs to a gate. Since there is no gate, there is no sentence to keep or drop.

## 6. Cost of the grammar [obs / Hyp]

- **Mask fill per generated token (CPU, local, xgrammar 0.1.18):** 2.64 ms (899 steps, machine load 5–8) and 5.56 ms (`outputs/so_grammar_check.json`). The same regex without length bounds takes 0.011 ms: the bounded repeats are the cost.
- **Point overhead per run:** the B1' calls per run × 87.1 tokens (mean random-walk reply) × 5.56 ms. S1 mean **42.4 s** (max 699 s) on top of a mean wall time of 83.3 s; CodeQA 1.1 s.
- **Assumption [Hyp]:** the V0 engine applies the mask per sequence, serially.
- **Consequence:** 2 of the 160 B1' runs would pass 900 s with this overhead. A timeout is part of the arm's cost and is scored as in B1'.
- **Wall-time limit in the pilot:** SO wall > 2 × B1' wall makes the pilot INVALID (registration).

## 7. Implementation (summary; details in `tools/so_build.py`)

- **Arm SO = B1' + edits S1–S7.** The runtime patches act on `LocalREPL._llm_query`, `_llm_query_batched` and `setup`, and on `build_rlm_system_prompt` as bound in `rlm.core.rlm`. No library file is edited.
- **Bases:**
  - the `b1r-s12` runner (OOLONG, S-NIAH);
  - `cg-b2-codeqa` + B1R edits R1–R3 (CodeQA, arm B1R = the library prompt).
- **Off switch:** with `SO_ON = False`, arm SO sends the same request bodies as arm B1R (test D2).
- **Row fields:** each row gets `structured` (counts only):
  - calls, requests, completions, `cut_or_overlong`, `usage_at_max_tokens`;
  - valid first time, retried, valid, final failures, request errors;
  - relevant true / false, item histogram;
  - maximum lengths.

## 8. Held-out benchmark: S-NIAH (RULER `niah_single_1`) [obs]

**Why `niah_single_1` and not `niah_single_2`.** `benchmark-feasibility.md` §3 named `niah_single_2` (essay haystack). Its generator scrapes 169 web pages and 49 repository files at generation time and silently skips failures, so it cannot be rebuilt in the kernel without uploading a dataset. `niah_single_1` (noise haystack) is generated from fixed parameters.

**Source and generation.**
- RULER commit `db43f92ff634bbce1c33d1fb15858aec4bba509a` (Apache-2.0), `scripts/data/synthetic/niah.py`.
- Parameters: haystack `noise`, key words, value numbers, 1 needle / 1 key / 1 value, `max_seq_length` 16,384, `tokens_to_generate` 128, `num_samples` 50, `random_seed` 42, Qwen3-4B-Instruct-2507 tokenizer, RULER's `niah` template.
- Regenerated identically (validation file sha256 in `tools/sniah_tasks.json`).

**Tasks.** 50 tasks of 674 lines, 16,172–16,177 tokens, needle depth 0.010–0.955.
- Context = the text between the instruction line and the question line.
- Root prompt = the instruction line and the question line.
- The kernel embeds the generated tasks; the loader checks the sha256 of every context and prompt (test N1).
- `tools/sniah_tasks.json` holds metadata and hashes only, no keys or values.

**Scoring.** RULER `string_match_all` with one reference: 100 if the needle value occurs in the answer (case-insensitive), else 0. Computed offline in `tools/so_analysis.py`.

**Frozen.** Choice and tasks are frozen in this commit, before any run of the new arm.

## 9. Limits

- [Hyp] Structured replies may lose detail that free replies carried: 6 items of ≤ 56 characters per call. The root can send smaller pieces, but nothing makes it do so.
- [Hyp] The root may ignore `sub_llm_records` and read the rendering as prose. Whether it aggregates in code is reported descriptively, not decided on.
- The design was chosen after seeing S1 and CodeQA data (CF, B2, B1', B1). The held-out benchmark is the main reduction (registration, "Risk").
- [OQ] Root-prompt headroom after the 87-token sentence: the stored rows do not record the largest root prompt (`max_root_prompt_tokens` is empty).
- [Unv] The grammar's mask cost on the Kaggle CPU; the pilot measures it.
