# Map-extract pilot v2: second and last attempt after an implementation error in v1 — PILOT REGISTRATION 2026-12-16

**Status:** **PILOT, descriptive, run once** (no confirmatory test, no p-value). Written on the project lead's orders of 2026-12-16.
- **Second attempt.** v1 ([map-extract-pilot.md](map-extract-pilot.md), registered `15ceba1`, approved `6a1f986`) ended in STOP ([results/map-extract-pilot.md](../results/map-extract-pilot.md), `0f2963d`). In v1, 65 of 80 S1 extraction replies were cut at the 1,024-token limit, which was taken over from the depth-1 sub-call setting. The project lead counts this as an implementation error of v1 and orders one more attempt that changes only the size of a part and the extraction `max_tokens`.
- **v1 results already seen.** The v1 results, scores included, were seen before this registration. The two parameters were chosen only from the output lengths of v1, not from its scores (section "Parameter selection (deviation)").
- **Last attempt.** If v2 ends in STOP or INVALID, the map-extract direction ends; there is no v3.
- **Commits.** This commit holds the registration, tools and tests. The approval is a separate commit: a decision-log row with this registration's hash and the two kernel sha256.

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by a tool named here.

**Reliability statements (from CLAUDE.md):**
- The depth-1 results of v2 and v3 of the reproduction (not of this pilot) are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 of the reproduction has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

**Question [Hyp]:** as in v1. If the harness reads the whole context before the root starts, with extraction replies that are not cut, does the depth-1 RLM of Qwen3-4B-Instruct-2507 score higher on OOLONG S1 16K without losing on CodeQA?

## What changes from v1
Only the following two values change. Everything else is v1's ([map-extract-pilot.md](map-extract-pilot.md)): arms, data, B1, prompt and sentence (same sha256), REPL variable, timing, failures, records, measures, decision rule and descriptive measures.

| Setting | v1 | **v2** |
|---|---|---|
| Size of a part (Qwen3 tokens, `/tokenize`) | ≤ 12,000 | **≤ 4,000** |
| `max_tokens` of an extraction request | 1,024 (the d1 sub-call setting) | **4,096** (constant `ME_MAX_TOKENS`) |

Unchanged from v1:
- the cut at line ends;
- one request per part;
- temperature 0.7 / top_p 0.8 / top_k 20, thinking off, seed = the run's seed;
- up to 8 requests at a time;
- the 600 s budget of the step, outside the root's 900 s guard;
- the start guard of 1,620 s;
- the root's own sub-calls (`llm_query`), which keep `max_tokens` 1,024.

The kernel runner differs from v1's only in the lines listed by `tools/me2_build.py --diff`: the two constants, the comments that name v2, the session names `me2-…`, the output folder `me2`, and the CodeQA cap. The test is `tools/test_me2.py` P1.

Part counts on the real contexts [obs] (`tools/me2_analysis.py --cost-only`): S1 **4 parts in every task** (160 in all); CodeQA 485 parts (7–64 per task). The largest extraction prompt is 4,264 tokens on S1 and 4,560 tokens on CodeQA. So the largest prompt + 4,096 = 8,656 ≤ 32,768 (`max_model_len` of the served model).

## Parameter selection (deviation)
**Data and method.** Counts only; no score was read (`tools/me2_select.py`, `tools/me2_dbg.py`, `tools/me2_rep.py`; output lengths of the v1 replies in `../analysis-raw/me/`).

Rates come from v1:
- For every v1 extraction reply, a rate r = output tokens per context line of its part:
  - a reply that stopped: r = completion tokens / lines of the part;
  - a reply cut at 1,024 that cites in-range "Line N" positions: r = 1,024 / (highest cited line − first line of the part + 1).
- Replies cut at 1,024 without a usable line position have an **unknown rate**. Only a lower bound is known: r ≥ 1,024 / lines of the part.

Projection on v2:
- For each pair (part size C, `max_tokens` M), each rate is applied to every v2 part of the same benchmark, with the parts computed by the v2 chunking on the real contexts.
- A part with n lines is cut iff r × n > M.

Three estimates:
- **point**: rates that are known only;
- **low**: unknown rates set to their lower bound;
- **upper**: unknown replies counted as cut.

**v1 counts [obs]:**

| v1 extraction replies | S1 | CodeQA |
|---|---|---|
| Replies | 80 | 168 |
| Stopped | 15 | – |
| Cut, with a usable "Line N" position (known rate) | 32 | – |
| Known rate in all | 47 | 165 |
| **Cut, no usable position (unknown rate)** | **33** (25 of them in the shorter second part, median 55 lines) | 3 |

The 33 S1 replies with an unknown rate are not repetition loops: their median share of repeated lines is 0.094, and none has more than 50% repeated lines (`tools/me2_rep.py`).

**Estimates for the four pairs given by the project lead [obs]** (`tools/me2_select.py`). Shares are of the v2 extraction replies; GPU-h is the selection script's own estimate, both kernels together:

| Pair (part; `max_tokens`) | S1 low / **point** / upper | CodeQA low / **point** / upper | Largest prompt + M (S1 / CodeQA) | GPU-h point (unrounded) / high |
|---|---|---|---|---|
| (4,000; 2,048) | 0.372 / **0.234** / 0.550 | 0.000 / **0.000** / 0.018 | 6,312 / 6,608 | 2.4728 / 8.59 |
| **(4,000; 4,096)** | 0.022 / **0.037** / 0.434 | 0.000 / **0.000** / 0.018 | 8,360 / 8,656 | **2.6663** / 11.52 |
| (3,000; 3,072) | 0.022 / **0.038** / 0.435 | 0.000 / **0.000** / 0.018 | 6,339 / 6,632 | 2.6700 / 11.16 |
| (2,000; 2,048) | 0.023 / **0.040** / 0.436 | 0.000 / **0.000** / 0.018 | 4,316 / 4,608 | 2.6839 / 11.17 |

Every pair fits the model length (largest prompt + M ≤ 32,768).

**Old rule (order of 2026-12-16):** choose the pair whose **upper** estimate is ≤ 5% on both benchmarks, then the lowest GPU-h; if no pair qualifies, stop without a registration. **No pair qualified.**

**Why the old rule could not be met [obs]:** the upper estimate counts the 33 S1 replies with an unknown rate as cut. So the S1 upper estimate is at least 33 / 80 = 41% for every pair, whatever M is. The project lead recorded this as a design error of the rule, not a property of the pairs (order of 2026-12-16).

**New rule (deviation, project lead's order of 2026-12-16):**
- Choose among the pairs whose **point** estimate is < 5% on both benchmarks, then take the lowest point GPU-h.
- The rule uses output lengths only, never scores.
- The reason for the change is that the old rule was infeasible, not any result.
- Eligible pairs: (4,000; 4,096), (3,000; 3,072) and (2,000; 2,048).

**Chosen pair: (4,000 tokens; `max_tokens` 4,096)**, with point GPU-h 2.6663 against 2.6700 and 2.6839. The three differ by less than 0.02 GPU-h, and the choice rests on the selection estimate alone.

**Measured validity is the check that decides [Syn].** The projection is not a guarantee. The run is checked on the measured cut share (next section), whatever the estimate said.

## Validity (checked BEFORE any score is read)
For each benchmark, the validity measure is the share of extraction replies cut at `max_tokens`, computed from the `map_extract` records:
- cut share = replies with finish reason `length` / replies received (`ok`);
- this is computed before any score;
- a benchmark with no received reply counts as above the limit.

**Valid iff the cut share ≤ 0.10 on S1 AND ≤ 0.10 on CodeQA.** Otherwise the result is **INVALID**:
- no FULL / STOP decision is made;
- the descriptive measures are still reported, labelled as from an invalid run;
- the direction ends (see Stop rule).

Before validity, `tools/me2_analysis.py` checks that every ME v2 record carries `chunk_tokens_max` 4,000 and `max_tokens` 4,096. Otherwise it exits without a result.

## Completeness and INCOMPLETE
- The rule is applied only when ME v2 has a row (status other than `skipped_budget`) for **all 40 + 19 runs**.
- If a kernel reaches its cap and runs are missing, the result is **INCOMPLETE**. INCOMPLETE is **not** STOP: no decision is made, and validity and scores are not read.
- The missing runs go to a **continuation kernel with the same `run_rlm.py` sha256** (`--only-run-ids` = the missing runs, the earlier output as `kernel_sources`). It is pushed only after the weekly quota reset and only with the project lead's separate approval.
- The analysis runs only when all 40 + 19 runs have rows. It then reads each session's output (first session first; the first row of a run is kept; `--me-oolong` / `--me-codeqa` given once per session).
- Runs with status `timeout` or an error are data and are scored as returned (as in v1).

## Decision rule (fixed; no p-value; as v1)
- **FULL** — write the registration of a full experiment (4 seeds, with tests, ME against B1 re-run in the same session) — **iff** ME v2 − B1 on the S1 official score **≥ +5 points** AND ME v2 − B1 on CodeQA accuracy **≥ −5 points**.
- Otherwise **STOP**.
- FULL starts no run by itself.
- B1 is v1's stored seed-1 baseline: S1 official **39.590**, fully correct 37.5 (15 of 40); CodeQA **31.58** (6 of 19). It is reproduced by the analysis before anything else ([map-extract-pilot.md](map-extract-pilot.md), "Data and measures"; `tools/test_me2.py` A1).

## Stop rule for the direction
**STOP or INVALID ends the map-extract direction. There is no v3.** INCOMPLETE leads only to the continuation kernel above.

## Descriptive (no test)
- All v1 descriptive measures:
  - fully correct share; per-task differences (codes S01–S40); runs up / down / tied;
  - CodeQA tasks up / down;
  - W0–W3, coverage, H flags, runs without a root sub-call (`tools/cg_analysis.diag_s1` / `diag_cq`, unchanged);
  - share of runs whose root code uses `evidence`;
  - extraction and whole-run cost; run status, ended by, guard stops.
- S1 by question kind. The kind of each task is kept in the tool output as a code (`kind_of_task`), from `cg_analysis.diag_s1`, as in the supplementary table of v1.
- **v1 against v2** (`v1_vs_v2`):
  - parts, requests, received replies, NONE share, cut share, errors, extraction tokens and seconds;
  - `evidence` use;
  - S1 official mean and fully correct; CodeQA accuracy.
  - The v1 values are read from the v1 outputs (`../analysis-raw/me/`).

## Limits
- One seed: a pilot, not a test. On S1, ±5 points is two tasks' worth; on CodeQA one task is 5.26 points. Seed-to-seed differences of B1 alone are of this size (CodeQA B1 per seed 31.58–36.84%; [results/codeqa-d1.md](../results/codeqa-d1.md)) [Src].
- **Second attempt with v1 seen.** The v1 results were known when v2 was ordered and its parameters were chosen. The parameters were chosen from output lengths only, by the rule above. The rule was itself changed once (deviation) after the first rule proved infeasible.
- The selection is a projection from v1 rates. 33 of the 80 S1 rates are known only as lower bounds.
- B1 is from other sessions, and on S1 from another runner without the deadline guard, as in v1. ME v2 − B1 is harness step + session (+ guard on S1).
- The 40 S1 tasks come from 2 distinct context windows.
- ME v2 spends more model time than B1 and than v1: more parts and longer replies. A gain may come from that extra compute.
- The extraction replies are not checked against the gold.

## Kernels
- **Build.** `tools/me2_build.py` builds the kernels: v1's `tools/me_build.py`, pinned by sha256 `00214053…`, plus the edits V1–V7. They are written into `../kaggle-push/rlm-<name>/`.
- **Kaggle.** Private kernels `bnnguynhu/rlm-<name>`, T4, internet on.

| Kernel | `run_rlm.py` sha256 | Bytes | Runs | Cap | GPU-h point / high / upper (uncapped) |
|---|---|---|---|---|---|
| `me2-oolong-s1` | `eef3cb4352d72a973099208a4022892c1bd17e54ab1a14e2c98e3c1c95379a3b` | 177,721 | 40 | 14,400 s (4 h) | 2.06 / 7.66 / 17.06 |
| `me2-codeqa-s1` | `37dcbd597b438a098a6fc082eec51c177ae3434deafa4ebc188d8ef0a1ee374e` | 185,528 | 19 | 9,000 s (2.5 h) | 0.79 / 3.86 / 8.14 |

**Estimates [obs/Hyp]** (`tools/me2_analysis.py --cost-only`; v1's method, 1 GPU-h per kernel hour):
- **point** = start-up 230 s + prefill of all extraction prompts at 3,000 tokens/s + output at 60 tokens/s + the B1 seed-1 root time. Output per part is 1,365 tokens on S1 (the mean of `tools/me2_select.py` for the chosen pair) and 100 on CodeQA.
- **high** = start-up + per run min(prefill + 4,096 tokens per part at 32 tokens/s, 600 s) + per run min(2 × its B1 time, 930 s).
- **upper** = every run at 600 s + 930 s.
- These differ from the selection script's own GPU-h (point 2.06 + 0.61) only in the CodeQA output per part (100 here against v1's rate projection there).
- v1 used 1.32 GPU-h on S1 (point 1.15) and 0.60 on CodeQA (point 0.79) [Src] (LOG.md, "Map-extract pilot: checks, analysis and result").

**Caps and quota:**
- The caps are set by the project lead: 4 h + 2.5 h = 6.5 GPU-h.
- Both caps lie **below the high estimates** (7.66 h and 3.86 h). If a kernel reaches its cap, the result is INCOMPLETE (above).
- Quota: 30 GPU-h per week; 7.87 h left until 2026-12-19 at 02:32 +07 [Src] (LOG.md, "Map-extract pilot: checks, analysis and result"). It is checked again before the push.

**Push (only with approval; one push per kernel).** Conditions: all tests PASS, no kernel RUNNING, quota ≥ 6.5 GPU-h, rebuild = the sha256 above. Command: `~/.local/bin/kaggle kernels push -p ../kaggle-push/rlm-<name> --accelerator NvidiaTeslaT4 --timeout <cap>` (14400 for `me2-oolong-s1`, 9000 for `me2-codeqa-s1`).

## Tests (2026-12-16) [obs]
`tools/test_me2.py` (output `experiments/rlm-repro/outputs/me2_test.txt`): **12 / 12 PASS**.
- **The 10 checks of `tools/test_me.py` run on the v2 kernels:**
  - C1, C2: chunking at 4,000 tokens on 14 synthetic and 3 real contexts.
  - F1: fixed texts and sha256.
  - E1: in-process run on a mock server. The extraction requests carry `max_tokens` 4,096 and the other sub-call settings, and the record has `chunk_tokens_max` 4,000 and `max_tokens` 4,096.
  - E2: errors, length, budget.
  - B1: ME off = runner without ME.
  - K1: identical rebuild, < 1 MiB, `check_module`, no dataset text, push flags.
  - K2: dry run with 4 parts per S1 task.
  - K3: CodeQA dry run.
  - A1: B1 seed-1 reproduction by `tools/me2_analysis.py`, rule boundaries, `RUN = False` exits 3.
- **P1, the parameter pair:**
  - the constants in the builder, analysis and kernel modules;
  - the v1 → v2 runner diff has exactly the registered lines (19 / 21 changed lines; root sub-calls keep `args.sub_max_tokens`);
  - on all 40 S1 and 19 CodeQA contexts every part is ≤ 4,000 tokens and has the chunking properties;
  - 4 parts in every S1 task;
  - largest prompt + 4,096 ≤ 32,768.
- **A2, validity, configuration and continuation:**
  - validity per benchmark: 0.10 is valid, above is invalid, no reply is invalid;
  - the configuration check rejects 2,048 and 12,000;
  - the continuation merge keeps the first session's rows and fills `skipped_budget` runs from the next session.

## Files
- `tools/me2_build.py` (kernels).
- `tools/me2_analysis.py` (analysis, `RUN = False`; `--reproduce-only`, `--cost-only`).
- `tools/me2_select.py`, `tools/me2_dbg.py`, `tools/me2_rep.py` (parameter selection; counts only).
- `tools/test_me2.py`, `experiments/rlm-repro/outputs/me2_test.txt`.
