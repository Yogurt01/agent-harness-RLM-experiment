# Review of the ideas not run (2026-12-30)

**Status:** a review, on the project lead's order of 2026-12-30, of every idea in §2 of [experiment-ledger.md](experiment-ledger.md) ("Ideas proposed but not run"). Two more ideas come from [why-stop.md](../results/why-stop.md) §5. Nothing is run or registered here. Under the mentor's comment of 28 Dec (decision-log row 2026-12-28, recorded 2026-12-30), method development has stopped. From now on only runs that **confirm** a finding of the paper, or test its **robustness**, may be proposed. Each idea is therefore classified as one of:
- **method**: closed by that decision;
- **confirmatory / robustness**: the finding it supports is named, with a cost estimate;
- **neither**: a setup or baseline question that no finding of the paper depends on. It is not proposed.

The classification is the agent's [Syn]. Cost estimates are copied from the file named; a cost marked [Hyp] is the agent's estimate from the rate stated beside it. Aggregates only.

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). Never present them as evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed ([reading-list.md](reading-list.md)).

Findings are referred to by the claim numbers of [paper-outline.md](paper-outline.md) §5 and the figures of its §6:
- C10: prompt effect L − P at 16K;
- C11: H-131K, not detected;
- C12 and C16: depth not detected;
- C14: sub-call accuracy;
- F3: sensitivity of the root to added prompt text (C148, C151; [why-stop.md](../results/why-stop.md) §2).

## Ideas of the ledger, §2 (15 counted there)

| # | Idea | Source | Class | Finding it would support | Cost estimate (GPU-h) | Note |
|---|---|---|---|---|---|---|
| 1 | Gap 2 (C4) and Gap 3 (C7) as the research gap | [research-gap.md](research-gap.md) | method (other direction) | – | – | another research direction, not a run |
| 2 | Phase 1 option F at 16K (truncation × depth at 500 / 20,000) | [phase1-evidence-plan.md](phase1-evidence-plan.md) §3 | neither | – | – | replaced by #23 at 131K; at 16K only the unrealistic 500-character cut binds |
| 3 | Phase 1 option G (iteration cap 12 vs. 30, depth 0 and 1) | phase1-evidence-plan §3, row G | robustness | C12 (depth not detected at 16K) holds at another turn cap | 3.5–5 ([Src] row G) | low value: at 16K the cap bound in at most 3 runs per configuration (same row) |
| 4 | Phase 1 option I (turn-cap visibility: "Turn i/max" vs. "Your next action:") | phase1-evidence-plan §3, row I | robustness | C10 and F3: one more one-feature text difference between the library and paper prompts | 1.5–4 ([Src] row I) | needs a second runtime patch (`build_user_prompt`), as MI's (same row) |
| 5 | Draft C: 131K prompt effect (L − P') on 8 new windows | [gap1-next-steps-draft.md](gap1-next-steps-draft.md) §5; registered `5015be1` | confirmatory | C11 (H-131K +10.0, p = 0.105, not detected) and C10 at a second length | 6.94 central / 10.33 at 1.5× / cap 11.5 ([Src] gap1-next-steps-draft §2, rank 3) | depth 0 only; a d1 arm would add about 12.4 (same file, item (c), "Limits"); approved, then postponed (decision-log 2026-11-09, 2026-11-11) |
| 6 | Draft D: sub-call window alignment (D-i memory check) | gap1-next-steps-draft §6 | neither | – | 0.2–0.35 ([Src] §2, rank 4) | a server setting; the draft recommended keeping 65,536 (D-iii) |
| 7a | Second-model option c1 (Qwen3-8B, depth 0 only) | project lead's message after #21 | neither (already covered) | C10 for a second model: already tested by #25 T1 (+1.25, p = 0.818, not detected) | – | no new information over #25 |
| 7b | Second-model option c2 (replay the 4B's sub-call prompts to the 8B) | same | confirmatory (diagnosis) | C14: answer quality of the sub-calls, not delegation, limits the score (also [why-stop.md](../results/why-stop.md) §3(b)) | not estimated in any source; [Hyp] below 1, from the full-coverage replay #36 (0.67 GPU-h for 11,720 4B questions; S1 has 776 distinct questions) | the 8B's speed per question is not measured [Unv] |
| 8 | Mentor's suggestions of 2026-11-18 (adaptive verification against random, majority and uncertainty selection; LoRA if errors are systematic) | decision-log 2026-11-18 | method | – | – | not adopted (decision-log 2026-11-18, 2026-11-25) |
| 9 | K-prefix confidence, re-run after the out-of-memory stop | #29 | method | – | – | "stays descriptive … and is not re-run" (decision-log 2026-11-25) |
| 10 | R2 format (symmetric yes / no, log-prob) | registered with #33 | method | – | – | closed: its scoring sanity check failed (decision-log 2026-11-28, 2026-11-30) |
| 11 | Phase 2 candidate 1: constant-size stdout metadata | [phase2-improvement-plan.md](phase2-improvement-plan.md) | method | – | – | file "partly superseded" |
| 12 | Phase 2 candidate 2: guardrails for small models | phase2-improvement-plan | method | – | – | file "partly superseded" |
| 13 | Phase 2 candidate 4: per-chunk classification with deterministic aggregation | phase2-improvement-plan | method | – | – | close to HL / HA (#42–#46); whether they implement it is [Unv] |
| 14 | S-NIAH (RULER `niah_single_2`) baseline | [benchmark-feasibility.md](benchmark-feasibility.md) §3 | neither | – | – | S-NIAH (`niah_single_1`) served only as a no-harm guard of SO and MI, both STOP; no finding depends on a harder variant |
| 15 | CF2: actionable coverage gate with a unit-aware measure | [cf2-draft.md](cf2-draft.md) (`a8380fd`) | method | – | – | superseded by direction (a) (decision-log 2026-12-21) |

The ledger's §2 also lists SO and MI; both were run (#63, #66) and are not counted there.

## Ideas of why-stop.md §5 (future work, offline estimates only)

| Idea | Class | Note |
|---|---|---|
| (A) Harness scans the context by parts; the sub-model returns a record in the SO schema | method | token estimates only; fails a same-compute condition on CodeQA (ratio to B1R 4.21–4.76) |
| (B) LoRA on the root, trained on B1' trajectories that delegated and answered correctly | method | 62 trajectories from 33 tasks |

## Confirmatory run ordered on 2026-12-30: PS (prompt sensitivity)

| Item | Value |
|---|---|
| Finding it confirms | F3: a neutral text insertion at turn 1 changes delegation (NEU − B1' −6.51 ceiling points, descriptive, #66; delegation flipped in 73–83 of 160 pairs, [why-stop.md](../results/why-stop.md) §2) |
| Status | **not registered**: stopped at the task selection, because 40 unused OOLONG 16K tasks chosen as S1 was chosen do not exist (LOG.md, 2026-12-30) |
| Status (update, 2026-12-30) | registered and approved with data option (i) (40 new tasks of imdb, metaphors, multinli at 16K; [ps.md](ps.md)); not yet run |
| Cost of the ordered design (240 runs + 4 determinism runs) [Hyp] | point about 8.25 (244 × 0.0338), from the S1 rate of 0.0338 GPU-h per run ([mi.md](mi.md), "Rates per run"); high about 16.5 (2 × point) |

## Summary [Syn]
Idea #7 of the ledger has two options, so the ledger's 15 ideas give 16 rows; why-stop §5 adds 2. That makes **18 entries**.

| Class | Entries | Rows |
|---|---|---|
| Method (closed) | 10 | #1, #8, #9, #10, #11, #12, #13, #15; why-stop (A), (B) |
| Confirmatory / robustness | 4 | #3, #4, #5, #7b |
| Neither | 4 | #2, #6, #7a, #14 |

**Strongest candidates** (judged by the finding each supports):
- Draft C (#5) is the only candidate already registered (`5015be1`). It addresses a not-detected result of the paper (C11).
- Option I (#4) is the cheapest. It tests the same kind of one-feature text change as F3.

None is proposed for a run here; any run needs its own registration and approval.
