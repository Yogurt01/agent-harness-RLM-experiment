# B1 re-run on OOLONG S1 in the current runner — REGISTRATION 2026-12-16

**Status:** written on the project lead's order of 2026-12-16 ("re-run B1 on OOLONG S1 with the current runner to test the prompt effect B2 − B1"). Registration text, tools and tests; the approval is a separate commit (decision-log row). Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by a tool named here.

**Reliability statements (from CLAUDE.md):**
- The depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) (`docs/reading-list.md`). Do not claim novelty.

**Question.** In the coverage-gate test T2, B2 (the paper's prompt 1d, adapted) scored −14.966 points below B1 (the library's prompt) on the OOLONG official score, Holm p 0.0188 ([coverage-gate result](../results/coverage-gate.md), T2) [Src]. B1 there came from other sessions and another runner without the deadline guard, so T2 was "not a clean prompt effect" ([registration](coverage-gate.md), Limits) [Src]. This re-run puts B1's prompt into the runner that produced B2, so that B2 − B1' differs only in the system prompt and the metadata sentence.

## Arms
| Arm | System prompt | Metadata message | Runner | Runs |
|---|---|---|---|---|
| **B1'** (new; run-id suffix `_B1R`) | the library's `RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM` (`third_party/rlm` `d04208a`; no custom prompt, `orchestrator=True`), as B1 | unchanged, with the sentence "Each sub-LLM call can handle roughly ~100k tokens at once.", as B1 | `cg-b2-oolong` runner + edits R1–R4 below | new: 160 S1 |
| **B2** (stored) | the paper's prompt 1d adapted (`tools/cg_prompt.py`), `orchestrator=False` | sentence removed | `cg-b2-oolong` (`0a403aeb…`) | stored: 160 S1 (`../analysis-raw/cg/b2-oolong/`) |
| **B1** (stored; drift only) | as B1' | as B1' | versions 27/28, no deadline guard | stored: 160 S1 (`outputs/kb/kb`, `outputs/kb2/kb2`) |

Everything else in B1' is the `cg-b2-oolong` runner unchanged: depth 1, 12 turns, 900 s per task with the deadline guard (`tools/deadline_guard.py`; guard constants 5.0 / 0.005 / 20.0 / 2,000), client timeout 600 s, root `max_tokens` 2,048, sub-call `max_tokens` 1,024, temperature 0.7 / top_p 0.8 / top_k 20, 20,000-character REPL cut, vLLM 0.8.5 with `max_model_len` 32,768, Qwen3-4B-Instruct-2507, task set h40, seeds 1–4, and the passive coverage records of B2 (coverage recorded at each answer, never changes it).

## Runner B1' (`tools/b1r_build.py`)
Builds the `cg-b2-oolong` text with `tools/cg_build.py` (pinned by sha256 `090b8c94…`; the built text must have sha256 `0a403aeb…`) and applies four edits; each anchor must occur exactly once:
- **R1** `CG_ARMS` gets `"B1R"` (row label, run-id suffix and passive coverage records as B2), plus two constants: `B1R_LIBRARY_PROMPT = True` and `CG_B2_PROMPT_ARMS = ("B2", "CF")` (B1R joins only if `B1R_LIBRARY_PROMPT` is False);
- **R2** the B2 system prompt (`cg_system_prompt`, `orchestrator=False`) is set only for `CG_B2_PROMPT_ARMS`; B1R keeps the library default;
- **R3** the metadata sentence is removed only for `CG_B2_PROMPT_ARMS`; B1R keeps it;
- **R4** session block: session name, `CG_ARM = "B1R"`, the kernel's two seeds, configs, cap 9,000 s.

Diff `cg-b2-oolong` → `b1r-s12`: 20 changed lines, R1 6, R2 2, R3 2, R4 12 [obs] (`tools/test_b1r.py` D1). The two B1' kernels differ from each other in 8 session lines only [obs] (K1).

## Data
OOLONG S1 (h40): 40 tasks × 4 seeds = 160 runs, split into two kernels: `b1r-s12` (seeds 1–2, 80 runs) and `b1r-s34` (seeds 3–4, 80 runs). The analysis runs **once**, when all 160 runs exist.

## Test (single)
- **Measure:** the OOLONG official score with partial credit (as the coverage gate's primary measure).
- **Test:** B2 − B1', per task the sum over the four seeds, exact two-sided paired sign-flip over the 40 tasks (`cg_analysis.paired` / `exact_p_cont`, run version `bc88397d…`), α = 0.05.
- **Labels:** **CONFIRMED** if p < 0.05 and the difference < 0; **NOT CONFIRMED** otherwise (p ≥ 0.05, or a difference ≥ 0).
- No other test decides anything; no correction is needed with one test.

## Descriptive (no decision)
- Fully correct share of B1', B2 and B1; B2 − B1' on it with its exact p, labelled descriptive.
- With the stage-diagnosis tools (`cg_analysis.diag_s1` over `stage_followup1.py` / `stage_validation.py` / `stage_diagnosis.py`; definitions unchanged), for B1', B2 and B1: runs without a sub-call and their causes, mean line coverage, W0–W3 (runs, share, accuracy), H flags (correct / wrong), primary stages of wrong runs.
- **Drift:** B1' − B1 (stored 40.330 official, 38.125 fully correct): means and per-task up / down / tied, no p. B1' and B1 differ in runner, session and the deadline guard; the drift mixes these with sampling variation.
- Run status, guard stops, cost.

## INCOMPLETE rule
A kernel that reaches its cap or leaves a run missing (no row, or `skipped_budget`) makes the result **INCOMPLETE**: no test, no score; missing runs are counted per seed. The missing runs go to a continuation kernel with the same `run_rlm.py` sha256, which needs its own approval; the analysis then reads the folders in session order and keeps the first row of a run.

## Kernels
Private kernels `bnnguynhu/rlm-<name>`, T4, internet on, built into `../kaggle-push/rlm-<name>/`.

| Kernel | `run_rlm.py` sha256 | Bytes | Runs | Cap | GPU-h point / high / upper |
|---|---|---|---|---|---|
| `b1r-s12` | `20dd9d2b5a2209dec7de6e9119551a32abbdccf31e98d29489eac4b3ca84d56b` | 185,546 | 80 | 9,000 s (2.5 h) | 2.01 / 3.73 / 20.73 |
| `b1r-s34` | `6d1df86155b27090c64d8aff2b5de4765777b92ee788f16358608b6c19f6d49d` | 185,546 | 80 | 9,000 s (2.5 h) | 1.97 / 3.79 / 20.73 |

- **Estimates [obs/Hyp]** (`tools/b1r_analysis.py --cost-only`; 1 GPU-h per kernel hour): point = start-up 230 s + the stored B1 runs' wall time for the kernel's seeds (7,007.6 s and 6,859.7 s); high = start-up + each run at min(2 × its B1 time, 930 s); upper = all 80 runs at 930 s. The stored B1 runs had no deadline guard. For comparison, the B2 kernel took 215.7 s of start-up and 10,191.7 s for 160 runs [obs] (`../analysis-raw/cg/b2-oolong/timings.json`).
- **Cap risk [Hyp]:** the cap (2.5 h) lies between the point and the high estimate; a kernel nearer "high" stops before 80 runs and the result is INCOMPLETE (rule above).
- **Push conditions (project lead, 2026-12-16):** `b1r-s12` once, only if the tests pass, no kernel is RUNNING, quota ≥ 3 GPU-h and a rebuild gives the sha256 above. `b1r-s34` once, only after `b1r-s12` is COMPLETE with 80 runs and the quota left is ≥ (actual GPU-h of `b1r-s12` + 0.5); otherwise it waits for the quota reset (2026-12-19), noted in LOG. Command: `~/.local/bin/kaggle kernels push -p ../kaggle-push/rlm-<name> --accelerator NvidiaTeslaT4 --timeout 9000`.

## Tests (2026-12-16) [obs]
`tools/test_b1r.py` (output `experiments/rlm-repro/outputs/b1r_test.txt`): **5 / 5 PASS**.
- **D1:** the diff B2 → B1' holds only the lines of R1–R4.
- **D2:** with `B1R_LIBRARY_PROMPT = False`, B1R sends the **same request bodies** as B2 to a mock server (multiset of sha256 of all 12 requests, root and sub-calls, for one task that answers and one that delegates).
- **D3:** with the registered setting:
  - the system message equals the library's own (`RLM_SYSTEM_PROMPT` formatted, blank line, `ORCHESTRATOR_ADDENDUM`);
  - the metadata message holds the sentence once and equals B2's without it;
  - every other message of every root request equals B2's;
  - rows ok, arm B1R, guard on, passive coverage records.
- **K1:** identical rebuild, compile, < 1 MiB, module checks, no dataset text, push flags `--accelerator NvidiaTeslaT4 --timeout 9000`.
- **A1:** reproduction of the stored values (B1 40.330 / 38.125; B2 25.364 / 23.750), `RUN = False` exits 3, label boundaries, direction (stored B1 in place of B1' gives −14.966, p 0.009416, CONFIRMED; B2 in place of B1' gives 0, p 1, NOT CONFIRMED), missing runs per seed, continuation merge.

## Limits
- The 40 S1 tasks come from 2 distinct context windows ([registration](coverage-gate.md), Limits) [Src]; p-values over tasks overstate the evidence about new contexts.
- B1' and B2 run in different Kaggle sessions on different days; the runner, settings and seeds are the same, but serving is not bit-reproducible across sessions [Hyp]. Session-to-session variation is part of B2 − B1'.
- The prompt difference is a bundle: system prompt, `orchestrator` addendum and the metadata sentence change together; the test cannot separate them.
- One model (Qwen3-4B-Instruct-2507), one benchmark (S1 16K); no CodeQA arm.
- The stage-diagnosis descriptives use the existing definitions; their validation (oracle repair, error injection) was done on other runs ([stage diagnosis d1](../results/stage-diagnosis-d1.md)).

## Files
- `experiments/rlm-repro/tools/b1r_build.py`: builder (pins `tools/cg_build.py`).
- `experiments/rlm-repro/tools/b1r_analysis.py`: analysis (`RUN = False` until approved by this registration's run order; pins `tools/cg_analysis.py`).
- `experiments/rlm-repro/tools/test_b1r.py`: tests; output `experiments/rlm-repro/outputs/b1r_test.txt`.
- Raw outputs (not committed): `../analysis-raw/b1r/s12/`, `../analysis-raw/b1r/s34/`; analysis output `experiments/rlm-repro/outputs/b1r_analysis.json`.
