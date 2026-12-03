# Helper compliance pilot (Kaggle version 30; 0.63 GPU-h)

**Status: GATE NOT PASSED → this direction stops (pre-registered in `5293148`, approved in `6b4385a`; one session).**
- **The question:** does the root call the labelling helper when the library itself lists it among the REPL functions, with a short example (arm H2)?
- **Gate:** runs with at least one call of `label_lines` (refused calls included): **0 of 24**. The rule: ≥ 12 of 24 → a full run may be proposed; < 12 → this direction stops.
- **Infrastructure:** valid. All 24 registered runs are present and `ok`, none was skipped, and every run's REPL held the bound helper. worker.log has 24 presence lines, each "listed through custom_tools=1, bound in the REPL namespace=1".
- **Fully correct (descriptive only):** H2 10 of 24, against 11 of 24 for the seed-1 d1 runs of versions 27/28 (another session).

[Src] `experiments/rlm-repro/outputs/hc_analysis.txt`; post-run counts: a supplement (see "Run of the analysis"); [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Helper compliance pilot"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, label names, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Setting:** as "Labelling helper in the REPL": Qwen3-4B-Instruct-2507 at cdbee75, trec_coarse 16K, depth 1 with sub-calls served, a 20,000-character cut, 12 turns, a 900 s task timeout. The runner is version 29's lh-a runner plus the edits C1–C5 of `tools/hc_build.py`.
- **Arm H2:**
  - the library's default depth-1 prompt (`orchestrator=True`), with `label_lines` passed through the library's `custom_tools`;
  - the library writes a 517-character section (sha256 `5d976700…`) into the empty slot directly after the list "Available in the REPL:", at character 1,333. It holds the signature, what the helper does, when to use it, its priority over the advice to pack prompts, and one example with invented items and labels;
  - final prompt 5,874 characters, sha256 `cadb43e2…`. Nothing of the d1 prompt is deleted or reworded, and arm H's end paragraph is not used;
  - the helper itself is arm H's `label_lines`, bound per REPL by a runtime wrapper of `LocalREPL.setup`.
- **Presence check:** one line per REPL in `worker.log` (not in the prompt); the row field `label_lines_present`; a run without the helper is an infrastructure failure.
- **Pilot:** the 24 comparison tasks (compare_two 21, argmax 1, argmin 2) × seed 1, arm H2 only.
- **Infrastructure rule:** a missing, skipped or helper-missing run makes the pilot INVALID, with no gate reading.
- **Gate:** see above. Fully correct is descriptive only.

## Session [Src]
`experiments/rlm-repro/LOG.md`, entries of 2026-12-03.

| Session | Kaggle version | Runner sha256 (`kernels pull`) | Runs | Status | Presence lines (listed = 1, bound = 1) | Kernel clock | GPU-h (`kaggle quota`) |
|---|---|---|---|---|---|---|---|
| hc-p | 30 | `aab7beb2…` (= registered), 147,188 bytes | 24 of 24 registered (0 missing, 0 extra, 0 skipped) | 24 `ok` | 24 of 24; 0 lines with 0 | 2,268.5 s | 0.63 (13.86 → 14.49) |

- **Runner against the draft:** the pushed runner differs from the draft's trial runner (`03b87deb…`) in 2 lines, both comments, where "DRAFT" became "registered" (`diff`). Nothing else differs.
- **Download:** 33 files, 31,231,028 bytes. Every one of the 24 trajectories is valid JSON lines with iteration records (HANDOFF §11), and no file is an error page.
- **Failures:** 0 crashes, 0 timeouts, 0 context overflows, no run above 900 s (longest 383.5 s). No traceback, `infra_error`, out-of-memory or CUDA-error line in the worker, kernel and vLLM logs (counts only).
- **Failed sub-calls:** 20, all in 1 run. The root passed a list as one prompt, as seen before in versions 27/28; this is not an infrastructure failure.
- **Kernel clock:** 2026-12-03 05:14:01 – 05:51:50 UTC (install 150.6 s, model download 36.9, vLLM start 115.0, sanity 1.1, worker 1,960.1).
- **Cost against the estimate:** 0.63 GPU-h, against a point estimate of 0.69 and an upper bound of 1.31; cap 6,000 s.

## Run of the analysis [Src]
- **Pinned files:** before the run, the sha256 of `tools/hc_analysis.py` `77ff9266…` and of its 10 pinned files matched the registered values, as did `hc_cost.py`, `test_hc.py` and `lh_mock_openai.py`.
- **Registered run:** the registered command was run once, 2026-12-03 22:35:32–22:35:33 +07: exit 0, stderr empty. Output in `outputs/hc_analysis.txt` (with an identical `.stdout`, plus `.stderr`, `.exit`, `.when`). No deviation.
- **Self-checks passed:** 10 of 10 pins; the 24 comparison tasks recomputed from the shard; d1 of versions 27/28 at seed 1 reproduces 11 of 24; version 29's H runs at seed 1 hold 0 calls.
- **Post-run supplement:** a scratch script, not committed, that prints counts only. It does not change the registered result. Its counts are in "Descriptive" below.

## Gate [Src]
| Measure | Value | Rule | Reading |
|---|---|---|---|
| Runs with ≥ 1 call of `label_lines` (refused included) | **0 of 24** | ≥ 12 → a full run may be proposed; < 12 → stop | **STOP THIS DIRECTION** |

## Descriptive (no decision) [Src]
**Use of the helper (arm H2, 24 runs):**

| Measure | Value |
|---|---|
| Runs with a call; with a call holding ≥ 1 item | 0; 0 |
| Calls per run: median / mean / max | 0 / 0.0 / 0 |
| Items; share returned as None | 0; not defined (no item) |
| Errors of the helper: refused calls (runs); error replies (runs) | 0 (0); 0 (0) |
| Fully correct of the runs that called `label_lines` (descriptive only) | no such run |

**Cost, process and fully correct** (d1 = the seed-1 d1 runs of versions 27/28 on the same tasks, another session; descriptive only):

| Measure | H2 | d1 (v27/28, seed 1) |
|---|---|---|
| Fully correct | 10 of 24 | 11 of 24 |
| Completed sub-calls per run: median / mean / p10 / p90 / max | 12.0 / 130.5 / 0 / 388 / 776 | 2.5 / 39.3 / 0 / 15 / 428 |
| Sub-call tokens per run: median / mean / p10 / p90 / max | 1,343.0 / 20,030.0 / 0 / 44,230 / 157,948 | 703.0 / 5,764.2 / 0 / 20,652 / 45,075 |
| Mean turns; ran out of turns | 5.3; 3 | 5.6; 1 |

**Main strategy** (rules of `tools/kb_root_behaviour.py`, with the group "label_lines" first; runs (fully correct / runs)):

| Arm | label_lines | Numbered batches | Per question | Passages | Self-labelled in the REPL | No sub-call | Other |
|---|---|---|---|---|---|---|---|
| H2 | 0 | 1 (0/1) | 9 (4/9) | 5 (2/5) | 7 (3/7) | 2 (1/2) | 0 |
| d1 | 0 | 0 | 6 (2/6) | 4 (3/4) | 11 (4/11) | 2 (1/2) | 1 (1/1) |

**Post-run supplement (counts only; not pre-registered):**
- The final H2 system prompt (sha256 `cadb43e2…`) was sent in every turn of 24 of 24 runs.
- No H2 root's code mentioned `label_lines`. The roots' prose outside code mentioned "label_lines", "helper", "tool(s)" or "custom" in 0 runs.
- Calls in the roots' code, runs (calls): `llm_query` 3 (10), `llm_query_batched` 13 (27), `rlm_query_batched` 4 (4), `rlm_query` 0, `SHOW_VARS` 0, `label_lines` 0, `dir()` / `globals()` / `help()` 0.

## Reading [Syn]
- **Gate:** no H2 root called the helper, although the library listed it with the other REPL functions, with an example, and the helper was present in every REPL (presence check 24 of 24). By the registered rule this direction stops.
- **Together with version 29:** neither an end paragraph (arm H, 0 of 160) nor an entry in the library's own list with an example (arm H2, 0 of 24) led this root to call the helper in this setting.
- **Fully correct** is descriptive only (10 against 11 of 24, another session).

## Limits
**As registered:**
- **Two changes at once:** H2 changes both where the helper is described (the library's list in place of an end paragraph) and adds an example, so a gate pass cannot separate which of the two helped. (The gate was not passed.)
- **The section's own text:** the library's "6." header follows a "-" list. The custom tool is also inherited as a sub-tool, which has no effect at `max_depth=1`.
- **Compliance ≠ accuracy:** the gate counts calls, not their use or correctness.
- **Small pilot:** 24 runs is few: the standard deviation is about 2.4 runs around 12 of 24 (binomial, p = 0.5), so a reading near the gate is uncertain. Seed 1 only. The reading of 0 of 24 is far from the gate.
- **Post hoc:** designed after the version-29 result; the d1 comparison is another session.

**Added after the run:**
- **Runner against the draft (C0):** the pushed runner `aab7beb2…` differs from the draft's `03b87deb…` only in two comment lines ("DRAFT" → "registered"); no other difference.
- **Supplement not pre-registered:** the counts of prompt delivery, mentions and calls by name come from a post-run scratch script; the gate uses only the registered output.
