# Roadmap

**As of 2026-10-26.** Owners: **lead** = the project lead (human); **agent** = a coding agent working under [CLAUDE.md](../CLAUDE.md), which pushes nothing to Kaggle without the lead's approval. GPU figures are estimates from observed per-run times [Src] `LOG.md:356`; **current Kaggle quota not checked** (30 GPU-h/week; 4.89 GPU-h used in the week ending 2026-10-24 [Src] `HANDOFF.md` §4). Experiment IDs are defined in [phase1-evidence-plan.md](phase1-evidence-plan.md).

## Now (no GPU)

| # | Step | Owner | Depends on | Time / GPU |
|---|---|---|---|---|
| R1 | **Done (2026-10-26).** Citation search for Gap 1 (papers citing arXiv:2512.24601; queries in [research-gap.md](research-gap.md) §8). Result: no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)); novelty is not claimed | lead | – | lead's time; 0 GPU-h |
| R2 | Mentor consultation on the next step: Phase 1 order (H/H1/H2 before Step A), whether Gap 1 is worth pursuing after R1, and the Gap 1 = C1, Gap 2 = C4, Gap 3 = C7 numbering | lead | R1 preferably | one meeting |
| R3 | Send the agent the current Kaggle quota (`kaggle quota`) | lead | – | minutes |
| R4 | Resolve the stderr traceback seen with `Connection: close` (1 of 6 replay turns): reproduce against the keep-alive mock, measure how often it reaches `REPLResult.stderr`, propose a pre-registered filter-or-accept rule | agent (rule approved by lead) | – | local; 0 GPU-h |
| R5 | Add the `Connection: close` header to the runner and confirm the mirrored sub-call client inherits it | agent | – | local |
| R6 | Batch-split guard against the fixed 300 s socket timeout (batches above ~20 prompts) | agent | – | local |
| R7 | Mock dry run of `kernel/run_rlm.py` at depth 1 with a scripted multi-batch loop: logged = attempted, no "Error:" strings | agent | R5, R6 | local |
| R8 | Runner configuration for logging: vLLM without `--disable-log-requests`, per-request seeds, sub-call counts per trajectory | agent | – | local |
| R9 | Pre-register the depth-1 noise reference and the decision rule for Δ (Phase 1 §4d) | agent drafts, lead approves | R4 | – |
| R10 | Decide whether to report the batching bug upstream (no upstream issue or fix found as of 2026-10-22; nothing has been reported) | lead | – | – |
| R10a | **Done (2026-11-05).** Read the two unresolved citation-search entries: Tripathi 2026 (paywalled; to be read later) and "Optimal Context Stopping for Large Language Models" (OpenReview UtS1BwTilq; download in a browser); classify each as PARTIAL or RELATED ([open-issues.md](open-issues.md) §8). Result: both RELATED (Tripathi 2026 borderline PARTIAL); reviews [ABS-RLM.md](../paper_review/ABS-RLM.md) and [Optimal_Context_Stopping.md](../paper_review/Optimal_Context_Stopping.md) | lead | R1 | 0 GPU-h |

## Next (GPU; each push needs the lead's approval)

| # | Step | Owner | Depends on | GPU-h (estimate) |
|---|---|---|---|---|
| R11 | Option H, with H1 and H2 in the same session (depth 0). Note (2026-10-26): test and size superseded by [gap1-go-stop-rules.md](gap1-go-stop-rules.md) G1/G2 (40 × 4, pre-registered; 4.13–5.20 GPU-h) | agent | R2, R3 | 1.1–1.6 for H; +0.5–0.8 each for H1, H2 |
| R12 | Step A: bug-free depth 1 at 16K, seeds 1–2 | agent | R4–R9 | 1.3–1.6 |
| R13 | Memory check at `--max-model-len` 65,536 and 131,072 | agent | R3 | 0.2–0.35 |
| R14 | F or G (budget × depth) at an input length where the cut or cap binds in ≥ 3 tasks | agent | R12, R13 | unknown at longer inputs [Unv]; ~2.5 (F) and 3.5–5 (G) at 16K |
| R15 | Phase 2 candidates, chosen by the Phase 1 outcome ([phase2-improvement-plan.md](phase2-improvement-plan.md)) | agent | R11–R14 | ~2.5 per candidate at 16K |

## Pending items carried over from HANDOFF.md

| Item | Source | Where it is tracked |
|---|---|---|
| Table 1 cell GPT-5 OOLONG depth 1 (56.5 in v1/v2, 56.0 in v3): two hypotheses, unresolved | `HANDOFF.md` §2 | [open-issues.md](open-issues.md) |
| Options H, H1, H2: pre-registered, not run | `HANDOFF.md` §2 | R11 |
| Five checks before any depth-1 re-run | `HANDOFF.md` §3 | R4–R8 |
| Which code, commit, truncation and iteration cap produced Zhang's Table 1 and Alizadeh's replication | `HANDOFF.md` §2 | [open-issues.md](open-issues.md) |
| Cause of 14000049's run-to-run variation (175–187); v2's 60 later losses (not replayed) | `HANDOFF.md` §2 | [open-issues.md](open-issues.md) |
| Steps A and B (Step B = option H1) | `HANDOFF.md` §5 | R11, R12 |
| Public release only after adding the dataset's MIT notice and attribution and checking TREC source terms, and after the list "Before any public release" in [data-and-privacy.md](data-and-privacy.md); the repository stays private, with one private GitHub remote created by the project lead (decision of 2026-11-05) | `HANDOFF.md` §8; [decision-log.md](decision-log.md) | [data-and-privacy.md](data-and-privacy.md) |

## Optional source checks (agent, no GPU)
- Open the `sebastian/experiment/rlm` branch of PrimeIntellect-ai/verifiers to see RLMEnv's output-cap parameter (the `main` path returned 404). [OQ] `additional-information.md:100, 114`
- The `alexzhang13/rlm` branches were compared with `main` only for `rlm/core/lm_handler.py` and `rlm/clients/openai.py` (batching code) [Src] `LOG.md:555`; check them for changes to the stdout truncation and the prompts as well. [Unv]
