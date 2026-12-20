# CF2: actionable coverage gate with a unit-aware measure — REGISTRATION DRAFT (2026-12-21)

**Status: DRAFT.** Written on the project lead's order of 2026-12-21 from [cf-fix-options.md](cf-fix-options.md) (option F1 + F4 on the B1 base). **Not approved; no tool, no kernel, no run.** Approval needs a separate commit and order; the open questions [OQ] below must be settled first. The fix was chosen **after** seeing the CF data ([results/cf-failure-analysis.md](../results/cf-failure-analysis.md), exploratory); see "Risk of choosing after the data". Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = counted by a tool named here.

**Decision (2026-12-21, later the same day):** not approved and **not run: superseded by direction (a)** ([structured-output.md](structured-output.md)). CF2 still relies on the root following the prompt (5 of 291). F4 and F1's `unread_parts` may be reused (decision-log 2026-12-21).

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

**Question [Hyp].** On the library prompt (B1), does a coverage gate whose prompt hands the root the unread parts of the context as a ready REPL variable, with coverage measured by lines, raise the official OOLONG S1 score of depth-1 Qwen3-4B-Instruct-2507 runs, without lowering CodeQA accuracy by more than 5 points and without a loss on a held-out benchmark?

## Arms
| Arm | Prompt | Gate | Runs |
|---|---|---|---|
| **B1'** (stored) | library `RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM`, metadata sentence kept | passive record | S1: 160 (`b1r-s12`, `b1r-s34`; [b1r-rerun.md](../results/b1r-rerun.md)) |
| **B1** (stored, CodeQA) | as B1' | none | CodeQA: 76 (CodeQA d1 kernels k1 / k2; other sessions and runner version) |
| **CF2** (new) | as B1' | **gate v2** (below) | S1 160; CodeQA 76; held-out (below) |
| **B1'-H** (new, held-out only) | as B1' | passive | held-out (below) |

Same runner as B1' (the `cg-b2-oolong` runner with edits R1–R4 of `tools/b1r_build.py`), seeds 1–4, all settings of B1' (12 turns, 900 s with the deadline guard, root `max_tokens` 2,048, sub-call `max_tokens` 1,024, temperature 0.7 / top_p 0.8 / top_k 20, 20,000-character REPL cut, vLLM `max_model_len` 32,768, T4). With the same seeds, CF and B2 were identical up to the first answer in 153 of 154 S1 and 68 of 68 CodeQA pairs [obs] (`tools/cf_failure.py`); CF2 is therefore expected to repeat B1' up to its first answer [Hyp], so CF2 − B1' measures what happens after a prompt.

## Gate v2 (to be fixed before approval)
| Part | Definition |
|---|---|
| Unit measure (F4) | Context lines (split at `\n`) with ≥ 20 non-space characters are units; a unit is **seen** when its whitespace-normalised text occurs in a completed sub-call prompt (turns ≤ t) or in the shown REPL output of turns < t (`"\n" + stdout`, `"\n" + stderr`, cut at 20,000). Coverage = characters of seen units / characters of all units. If units hold < 50% of the context's characters, the CF measure (verbatim runs ≥ 200 characters) is used instead. Repeated texts count as seen at every copy |
| When | after every turn in which a block submitted an answer |
| Rule | coverage < **0.90**, fewer than **2** prompts so far, and not the 12th turn → answer not accepted (as CF); else accepted; computation error → accepted, counted |
| Variable (F1) | on a prompt the harness sets `unread_parts` in the REPL: the unseen units, merged into maximal runs of consecutive lines and split at line ends into strings of ≤ 20,000 characters, in context order |
| Note (fixed; only the numbers vary) | "Coverage check by the harness: your answer has not been accepted yet. {pct}% of the context's lines have appeared in a sub-LLM prompt or in REPL output you have seen. The unread parts are in the REPL variable `unread_parts` ({k} strings, at most 20,000 characters each, in context order). To process them, for example: `notes = llm_query_batched([instruction + part for part in unread_parts])`, with an instruction you write. If the answer does not depend on these parts, confirm it by setting answer["ready"] = True again." No benchmark name, question, label or task rule |
| Records | as CF, plus units, unit coverage, number and characters of `unread_parts` per prompt |

## Data
- **S1:** the 40 option-H tasks (`h40`), seeds 1–4: 160 CF2 runs, paired with the stored B1' runs (task, seed).
- **CodeQA:** the 19 registered tasks, seeds 1–4: 76 CF2 runs; comparator the stored B1 CodeQA runs.
- **Held-out [OQ]:** a benchmark not used in the CF analysis or in choosing the fix. Proposed: the two unused 16K OOLONG windows of one other dataset (for example `test / formality` 60012 / 60013 or `test / app_reviews` 90012 / 90013, 25 tasks each; [window-inventory.md](../results/window-inventory.md), "16K windows of the other datasets"), seed 1, arms B1'-H and CF2. Before approval, check in `tools/oolong_inventory.json` that the windows are unused (the inventory predates the generalization set G) [Unv].
- **Completeness:** analysis only when every new arm has a row (status other than `skipped_budget`) for every run; otherwise INCOMPLETE.

## Primary test and decision
- **Measure:** OOLONG official score with partial credit (as the coverage gate and the B1 re-run).
- **Test:** CF2 − B1' on S1, per task the sum over 4 seeds, exact two-sided paired sign-flip (`cg_analysis.exact_p_cont`), 40 tasks, α = 0.05. One test; no other test decides.
- **GO** iff all hold: (c1) p < 0.05; (c2) CF2 − B1' > 0; (c3) CodeQA accuracy CF2 − B1 ≥ −5 points (guard, no test; 19 tasks); (c4) held-out official score CF2 − B1'-H ≥ 0 points (guard, no test). **STOP** otherwise. Both outcomes are possible.
- **Mechanism (descriptive; no decision):** A2 codes after each prompt (as [cf-failure-analysis.md](../results/cf-failure-analysis.md)); runs reaching unit coverage ≥ 0.90; answers changed better / worse; default answers by cause; identity of CF2's first answer with B1''s (task, seed).

## MDE (40 tasks) [obs / Hyp]
- **Exact sign-flip:** with k tasks in one direction and the rest tied, p = 2 / 2^k; p < 0.05 needs ≥ 6 tasks up and none down; with 2 tasks down, about 10 up (equal magnitudes; [coverage-gate.md](coverage-gate.md), "Sensitivity of T1").
- **Normal approximation, 80% power, α 0.05 two-sided** (computed 2026-12-21 from committed outputs): with the per-task SD of CF − B2 (0.1432 per task mean; a gate on a shared first answer) the MDE is **about 6.3 points**; with the SD of B2 − B1' (0.3434; a prompt change) **about 15.2 points**. CF2 − B1' is expected nearer the first [Hyp], because the arms share the first answer; the gate fired on about 93% of B1' runs (A6), so more tasks may change than under CF.

## INCOMPLETE and INVALID
- **INCOMPLETE:** a kernel reaches its cap or leaves a run missing: no test, no score; the missing runs go to a continuation kernel with the same `run_rlm.py` sha256, with its own approval.
- **INVALID** (no test, no score), checked before any score: (1) gate computation errors in > 5% of checks; (2) `unread_parts` absent, or not equal to the recomputed unseen units, in > 5% of prompts (recomputed offline from the trajectories); (3) the reproduction of the stored B1' values (official 40.329, fully correct 38.125) fails.

## Pre-approval offline check (F4; 0 GPU-h)
On the stored runs, before approval, with a fixed pass rule: (a) CodeQA (B2, CF, B1): mean |unit coverage − gate coverage| ≤ 0.05; (b) S1 B1': the runs that gate v2 would prompt (descriptive; the current measure: 141 of 151, A6). If (a) fails, the unit measure is not stable across benchmarks and the draft is revised before approval.

## GPU-h estimate [obs / Hyp]
From the stored wall times (start-up 230 s per kernel; high = each run at min(2 × its wall time, 930 s); upper = every run at 930 s):

| Part | Runs | Point | High | Upper |
|---|---|---|---|---|
| S1 CF2 (B1' wall times) | 160 | 3.77 | 7.26 | 41.4 |
| CodeQA CF2 (B1 wall times) | 76 | 1.42 | 2.78 | 19.7 |
| Held-out B1'-H + CF2, seed 1 [Hyp: S1-like wall times] | 2 × 50 | about 2.4 | about 4.6 | 26.0 |
| **Total** | | **about 7.6** | **about 14.7** | |

Kernels would be split to stay below a 9,000 s cap each (for example one kernel per S1 seed); quota 30 GPU-h per week.

## Risk of choosing after the data
- The causes, the options and the choice of F1 + F4 come from the same stored runs that will serve as comparator (B1' on S1) or that motivated the design (CF, B2). A gain on S1 could partly reflect this selection.
- Reductions: the analysis is labelled exploratory and is not evidence; the thresholds stay those of CF (0.90, 2 prompts); the tool, the note and all rules are frozen and committed before any run; the F4 offline check has a fixed pass rule; **c4 requires no loss on a held-out benchmark** that neither the CF analysis nor the choice used; GO and STOP are both possible.

## Limits
- **Limit:** chosen after the data (see above); the held-out guard has 1 seed and no test.
- **Limit:** the fix bundles two changes (note with `unread_parts`, unit measure); the test cannot separate them.
- **Limit:** the CodeQA comparator B1 ran in other sessions and another runner version; c3 is a guard condition only.
- **Limit:** 40 S1 tasks from 2 context windows; p-values over tasks overstate the evidence about new contexts.
- **Limit:** the gate can hand over the unread parts but cannot make the root use the replies (cause 5 of the analysis).
- **Limit:** one model (Qwen3-4B-Instruct-2507).

## Open questions before approval
- [OQ] Held-out benchmark: which unused windows (or S-NIAH, [benchmark-feasibility.md](benchmark-feasibility.md) §3), and how many seeds.
- [OQ] CodeQA comparator: stored B1 (no cost) or a new B1' CodeQA arm in the same runner (about 1.4–2.8 GPU-h).
- [OQ] Keep or drop the re-confirm sentence (option F6); this draft keeps it, as CF.
