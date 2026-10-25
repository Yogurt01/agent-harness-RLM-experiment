# Glossary

Labels: [Src] source with locator, [Syn] synthesis, [Hyp] hypothesis. Locators refer to [LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md) and the library at `third_party/rlm` (commit d04208a).

**Read budget (per-turn read budget).** How much of the input the root model can see per turn and in total, through the REPL's printed output. Three knobs: (1) the **stdout truncation length**: library default 20,000 characters, head kept plus "... + [N chars...]" (`rlm/utils/parsing.py`); `rlm-minimal` 100,000 characters; Prime Intellect 8,192 [Src] `LOG.md:381, 456`; `additional-information.md:18`; (2) the **iteration cap** (root turns): library default 30, `rlm-minimal` 20, this project 12 [Src] `LOG.md:381, 457, 21`; (3) the **depth-0 prompt**, which tells the root what it can read and how. Zhang v2/v3 describe "constant-size metadata (short prefix and length)" instead of a character cut. [Src] `LOG.md:390-391`

**Depth 0 (paper) vs. `max_depth=0` (library).** In Zhang 2025, **depth 0** is an RLM with a REPL but **no sub-calls**: a separate system prompt ("RLM with REPL (no sub-calls)", App. C (2)) and no `llm_query` in the REPL; depth 1 allows sub-calls to plain LMs; depth > 1 allows sub-calls to RLMs (§3.2). [Src] `paper_review/RLM.md` (Key ideas g; Limitations) In the library, **`max_depth=0` is not the paper's depth 0**: when `depth >= max_depth` the RLM "falls back to plain LM completion", i.e. the base model with no REPL [Src] `rlm/core/rlm.py:89, 350-351`. The library has no depth-0 prompt [Src] `LOG.md:420`. **This project's depth 0** is the library at `max_depth=1` with the paper's App. C (2) prompt adapted to the `answer` dict, `orchestrator=False`, and `llm_query` / `llm_query_batched` replaced at runtime by a stub that returns an error string and records the attempt; **depth 1** is the library at `max_depth=1` with its default prompt. [Src] `LOG.md:19-20`

**Recursion effect (Δ).** Δ = score at depth 1 − score at depth 0, same model, tasks and grader. In Zhang's terms depth 1 adds "a model call over chunks", not self-similar recursion (which starts at depth 2); for GPT-5 it also adds a second model (GPT-5-mini). [Syn] `paper_review/RLM.md` (Limitations) Δ depends on whether the root actually makes sub-calls. [Syn]

**Gap 1, Gap 2, Gap 3.** Numbering used in the mentor report and the lab log: Gap 1 = C1 (depth-0 read budget as a hidden variable), Gap 2 = C4 (recursion vs. selection at matched tokens), Gap 3 = C7 (guardrails for small models). C1–C8 are defined in [research-gap.md](research-gap.md) §4.

**Batching bug.** A failure in the `rlm` library at d04208a: each `llm_query_batched` call runs in a new event loop while the OpenAI client reuses pooled keep-alive connections from a closed loop, so some calls fail with "Event loop is closed" and are returned to the model as error strings without being logged. It makes the **depth-1 results of v2 and v3 unreliable**. Workaround in the replay: `default_headers={"Connection": "close"}`. Details in [open-issues.md](open-issues.md) §1. [Src] `LOG.md:494, 772`

**Fully correct.** A run whose score equals exactly 1.0 (`float(score) == 1.0` on the full value); also written "exact correct" in LOG.md. Reported as a count out of 20 tasks. Partial numeric credit (0.75^|error|) does not count. [Src] `LOG.md:322-324`

**Score.** Per-task score from a copy of the repository's `_synth_score` (training/environments/oolong/oolong/env.py:39-73): exact match for categorical answers, 0.75^|y−ŷ| for numeric answers. Mean score ×100 is a secondary outcome. [Src] `LOG.md:23, 226`

**Seed.** In v4 and later, a per-request `seed` passed through the sampling arguments to vLLM; v1–v3 had no per-request seed. With a seed, runs were deterministic: every run without a truncated turn was identical to the same-seed reference run, and diverging runs diverged right after their first truncated turn. The vLLM server itself is started with `--seed 0`. [Src] `LOG.md:261, 313, 625`

**Noise reference.** The spread of fully correct counts across repeated runs of one configuration, used to judge whether a change is real: 3 and 4 of 20 (v4 seeded 20,000-character runs), or 3, 4 and 5 of 20 with unseeded v3 added. [Src] `LOG.md:307, 333`

**Tasks cut / "untested".** A task is "cut" if at least one turn's output was truncated in either seed. Under the v4 rule a limit that cuts fewer than 3 tasks is "untested", whatever the scores. [Src] `LOG.md:275`

**P, L, H, H1, H2.** Depth-0 prompt variants: P = the paper's App. C (2) prompt, adapted (control); L = the library's default prompt plus orchestrator addendum with sub-call tools blocked; H = P vs. L; H1 = P plus L's read-budget sentence; H2 = L without the orchestrator addendum. [Src] `LOG.md:534-535, 572-574`

**Step A, Step B vs. options A–I.** Step A (bug-free depth 1) and Step B (= option H1) are the next steps in `HANDOFF.md` §5. Options A–E (`LOG.md:356-363`; option A = memory check) and F–I (`LOG.md:408-413`) are next-step options in LOG.md. [Src]

**Replay R1.** The real-vLLM replay of v3's sub-call sequences on Kaggle (kernel `bnnguynhu/rlm-eventloop-replay`, version 1), run 2026-10-22. [Src] `LOG.md:734-777`

**16K.** OOLONG-synth trec_coarse tasks with `context_len=16384` tokens, the only input length run in this project; inside both models' windows (32,768-token server limit). [Src] `LOG.md:23, 347-348`
