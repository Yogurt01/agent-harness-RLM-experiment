# Gap 1: why it was chosen, objections, and how it has narrowed

**Status (2026-10-26):** Gap 1 is a **hypothesis**. No experiment so far tests it. **Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([reading-list.md](reading-list.md)).** Labels: [Src] source with locator, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified. Numbering: Gap 1 = C1, Gap 2 = C4, Gap 3 = C7 ([research-gap.md](research-gap.md) §4).

## 1. The gap

**Gap 1 [Hyp]:** the root model's per-turn read budget at depth 0 (stdout truncation length, iteration cap, depth-0 prompt) is a hidden variable that may change the measured recursion effect Δ = depth 1 − depth 0, and may explain part of the disagreement between Zhang 2025 (RLM) and Alizadeh 2026 (SRLM). It is **not** about input length, and not about whether depth 1 beats depth 0 as such. [Src] corrected definition, `LOG.md:374-375`

## 2. Why Gap 1 and not C4 or C7

| Criterion | C1 (Gap 1) | C4 (Gap 2): recursion vs. selection at matched tokens | C7 (Gap 3): guardrails for small models |
|---|---|---|---|
| Link to the RLM–SRLM dispute | Direct: the papers diverge mostly at depth 0 (mean absolute difference 7.8 and 8.8 points vs. 3.6 and 4.6 at depth 1) [Src] `paper_review/SRLM.md` | Indirect: asks how to spend compute, not why the papers disagree [Syn] | None: an improvement direction [Syn] |
| Role for other work | Prerequisite: any recursion result, including C4's, is read against depth 0 [Syn] | Depends on C5 (voting over list-valued outputs) [Syn] | Independent; benefits from Phase 1's bug fixes [Syn] |
| GPU cost | Depth 0 makes no sub-calls; about 45 s per run on Qwen3-4B [Src] `LOG.md:289` | k samples per task (SRLM uses 8) [Src] `paper_review/SRLM.md` | About 110 s per depth-1 run; ~2.5 GPU-h per guardrail [Src] `LOG.md:447` (estimate) |
| Doubles as reproduction | Yes: depth 0 and depth 1 must be run anyway [Syn] | No | No |
| Strongest weakness | May be recoverable from library defaults (§3, objection 3) | Strong prior from self-consistency that more samples help [Src] Wang 2022 | Syntax-error link is correlational [Syn] |

**Decision [Syn]:** C1 first, because it is cheaper and is a prerequisite for interpreting C4. C7 has the most direct in-project evidence (failure-mode counts in `LOG.md:429-447`) and is therefore the main candidate for Phase 2 ([phase2-improvement-plan.md](phase2-improvement-plan.md)), not a competitor for Phase 1.

## 3. Strongest objections and replies

1. **"It is an implementation detail, already addressed."** A shared depth-0 implementation and grader would settle the dispute. [Syn]
   **Reply:** the claim at issue is about recursion, measured against depth 0. If the depth-0 score moves with an unreported setting, Δ moves with it; that is a validity question about the claim. [Syn]
2. **"Grading explains the gap."** Alizadeh uses a GPT-5-mini judge that accepts "more precise or verbose" answers. [Src] `paper_review/SRLM.md` (Grader and bins)
   **Reply:** fixing the grader (the deterministic OOLONG scorer, no judge) and varying only the read budget isolates the factor. Grading remains a competing explanation, ranked second. [Syn]
3. **"The settings are recoverable from code."** The library's `max_iterations = 30` and 20,000-character head-only cut were set on 2025-12-26 and never changed, so they hold at every paper date; Alizadeh's "30 program interaction steps" equals that default. [Src] `LOG.md:377-388`
   **Reply (partial):** neither paper states that it used the library or its defaults [Src] `LOG.md:388, 392`. Zhang's Table 1 used "the original implementation" (App. C.3), and Zhang v2/v3 §2 describe "constant-size metadata (short prefix and length)", which neither public implementation produces; `rlm-minimal` cuts at 100,000 characters with a 20-iteration default [Src] `LOG.md:451-467`. **This objection narrows Gap 1:** the iteration cap is probably not hidden for Alizadeh [Hyp] `LOG.md:423`; the truncation length is probably 20,000 for anyone using the library but is unverified for both papers; the depth-0 prompt remains implementation-specific (none in any public library; Alizadeh's unpublished) [Src] `LOG.md:420`.
4. **"At realistic lengths for small models the limit does not bind."** In v4 at 16K tokens the 2,000- and 5,000-character cuts cut output in only 2 and 0 tasks, and the 20,000 cut never; the 12-turn cap bound in at most 3 runs per configuration (2/20 or fewer in v2–v4). [Src] `LOG.md:309-310, 426, 480`
   **Reply:** at 16K the truncation question cannot be answered empirically; it needs inputs where the cut binds (longer contexts, which require a memory check first) or a knob that acts on every run, such as the depth-0 prompt (option H). [Src] `LOG.md:477-483` This narrows what can be tested on the current budget. [Syn]
5. **"A small open model says nothing about the GPT-5 dispute."** [Syn]
   **Reply (partial):** the experiments test whether the mechanism exists (Δ changing with the read budget), not the papers' numbers. Transfer to GPT-5 or Qwen3-Coder-480B remains open. [Syn]
6. **"Δ depends on whether the root uses sub-calls at all."** Prime Intellect report an RLM that "never used any sub-LLM calls" on one Oolong split [Src] `additional-information.md:27`; in this project 2 of 20 (Qwen3-8B) and 9 of 20 (Qwen3-4B) depth-1 runs made sub-calls [Src] `LOG.md:440`.
   **Reply:** if depth 1 rarely calls sub-models, Δ is near zero for reasons unrelated to the read budget. Every depth-1 run must therefore log attempted, completed and failed sub-calls, and Δ must be reported together with sub-call use. [Syn] (single run per model; attributing the 2/20 vs. 9/20 difference to the model is a hypothesis [Hyp])
7. **"With 20 tasks nothing small can be detected."** The pre-registered rule detects effects of about 15–20 points or more. [Src] `LOG.md:330, 541-542`
   **Reply:** accepted as a limitation. A null result means "no effect of at least 15–20 points detected", not "no effect". More tasks or seeds raise the cost linearly. [Syn]
8. **"It may not be new."** [OQ]
   **Reply:** Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)). Absence of evidence is not novelty.

## 4. What has weakened or narrowed Gap 1

| Development | Effect | Label |
|---|---|---|
| Library defaults (30 iterations, 20,000 characters) recoverable from code and equal to Alizadeh's stated 30 steps | The iteration cap is probably not hidden for Alizadeh; the truncation length is recoverable if the library was used | [Src] `LOG.md:377-388`; [Hyp] `LOG.md:423` |
| Depth-0 prompt printed in all three Zhang versions | Hidden only on Alizadeh's side | [Src] `additional-information.md:10` |
| v4: no effect detected at 500 characters; 2,000 and 5,000 untested at 16K | No positive evidence at the only length tested; the knob rarely binds there | [Src] `LOG.md:306-310` |
| Batching bug: depth-1 results of v2 and v3 are unreliable | No usable Δ exists in this project; any depth-1 re-run needs prerequisites first | [Src] `HANDOFF.md` §1–3 |
| Sub-call use varies strongly (2/20 vs. 9/20) | Δ conflates availability and use; Gap 1 must be measured together with sub-call counts | [Src] `LOG.md:440`; [Syn] |
| Three incompatible read-budget candidates for Zhang (100,000 / 20,000 characters / "constant-size metadata") and 8,192 characters in Prime Intellect's environment | Strengthens the premise that the read budget varies across implementations; it does not show that it matters | [Src] `LOG.md:462-465`; `additional-information.md:18`; [Syn] |
| Lindenbauer et al. (The Complexity Trap): the best observation window depends on the scaffold, in software engineering agents | Indirect support for treating the read budget as a variable to report; different domain | [Src] `additional-information.md:76, 85` |

**Net [Syn]:** Gap 1 stands as a narrower question: (a) is depth 0 sensitive to the depth-0 prompt (testable now, option H), and (b) does Δ change with the truncation length at input lengths where the cut binds (needs bug-free depth 1 and longer inputs). The iteration-cap part is the weakest.

## 5. What would end Gap 1
- **Disconfirmation [Hyp]:** depth-0 scores unchanged (no effect ≥ 20 points) under option H and under a truncation change at a length where the cut binds in ≥ 3 tasks, at both depths, with Δ stable across settings.
- **Pre-emption [OQ]:** a study is found that already varies the read budget × depth. The citation search of 2026-10-26 found none in the sources searched; the two entries then unresolved were read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([open-issues.md](open-issues.md) §8).
- **Resolution from sources [OQ]:** the authors publish the Table 1 configuration (implementation, commit, truncation, cap), or Alizadeh's depth-0 prompt and settings.
