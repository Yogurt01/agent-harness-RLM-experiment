# Phase 1 summary (draft, 2026-11-01; oracle follow-up added 2026-11-02, noisy-oracle follow-up 2026-11-03, window replication 2026-11-05)

Aggregates only: no dataset text, gold answers, model responses or prompts. Numbers are copied from the result files linked below. Labels: [Src], [Syn], [Hyp], [OQ], [Unv].

**Reliability statements (from CLAUDE.md):** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout) and are not used here. v1 has only 5 tasks; v4 is depth 0 only, and its 2,000- and 5,000-character limits were "untested". The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained. Gap 1 is a hypothesis. Novelty is not claimed; the citation search of 2026-10-26 found no pre-emption in the sources searched, one PARTIAL entry (SRLM) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

## Question
Recursive language models (RLMs) let a "root" model read a long input through a Python REPL and, at depth 1, call a sub-model on pieces of it. The papers report that depth 1 scores higher than depth 0 on long-input tasks such as OOLONG. Gap 1 ([docs/research-gap.md](../docs/research-gap.md) §4) asks whether part of that gain comes from how much the depth-0 root is allowed to read and how it is prompted (its "read budget"), rather than from recursion itself. Phase 1 asked two narrower questions with a small open model: does the depth-0 prompt change accuracy, and does depth 1 help once the prompts are matched?

## Design
- **Setting [Src]:** Qwen3-4B-Instruct-2507 on Kaggle T4 ×2, the unmodified `rlm` library (changes as runtime patches only), OOLONG-synth trec_coarse validation tasks, 40 tasks × 4 seeds per comparison, a 20,000-character output cut and a 12-turn cap. Two input lengths: 16,384 tokens and 131,072 tokens (different tasks).
- **Arms [Src]:** at depth 0, **P** (the papers' prompt as adapted here), **P'** (P without one sentence about sub-call capacity) and **L** (the library's own prompt, with sub-calls blocked); at depth 1, the library prompt with sub-calls served (**d1**). d1 and L share the prompt, so d1 − L isolates depth.
- **Pre-registration [Src]:** each test, its analysis script and its data rules were committed before the run ([docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md)). Outcome: fully correct answers, averaged over seeds per task; exact two-sided paired sign-flip test. Multiplicity: Holm within two families (16K: three tests; "long input" at 131K: two tests). G3 requires that the model actually use sub-calls (≥ 5 of 40 tasks with a completed sub-call in ≥ 2 of 4 seeds) before a depth-1 result is read as a recursion effect.

## Results
Points of fully correct answers, seed-averaged. [Src] [README.md](README.md), "Phase 1 table"
| | 16K | 131K |
|---|---|---|
| Base rates: paper-style depth 0 / L / d1 | P 25.0 / 41.9 / 38.1 | P' 18.8 / 28.8 / 34.4 |
| **Prompt effect** (L − paper-style) | **+16.9**, p = 0.0003: **detected** | **+10.0**, p = 0.105 (35 tasks): **not detected** |
| **Depth, prompts matched** (d1 − L) | **−3.8**, p = 0.373: **not detected** | **+5.6**, p = 0.222: **not detected** |
| Paper-style depth gain (d1 − paper-style; exploratory) | +13.1, p = 0.010 | +15.6, p = 0.022 |
| Sub-calls used (G3) | yes (31 tasks) | yes (37 tasks) |

At 16K, the third test of that family showed that removing the sub-call-capacity sentence from P does not explain the prompt effect (P' − P +1.9, p = 0.788, not detected). [Src] [pclean.md](pclean.md)

## What is confirmed and what is not
- **Confirmed [Src]:** at 16K, for this model, on the 2 trec_coarse context windows, the depth-0 prompt matters: L beats P by about 17 points ([v5-option-h.md](v5-option-h.md)). On 8 windows of 4 other datasets the window replication did not detect it (+6.2 points): "G2 is not replicated at this power, and an effect below the MDE may exist" ([window-replication.md](window-replication.md)).
- **Not detected [Src]:** a depth-1 effect with matched prompts, at either length and on the 8 new 16K windows ([stepA-depth1.md](stepA-depth1.md), [stepA131k.md](stepA131k.md), [window-replication.md](window-replication.md)); and the prompt effect at 131K ([h131k.md](h131k.md)). "Not detected" means no effect of about the minimum detectable size (about 13 points, if depth-1 noise equals 16K depth-0 noise) was found. It does not mean "no effect": the 131K estimates (+10.0 and +5.6) are positive and could be real but smaller than the test can see.
- **Reading [Syn]:** at 16K on trec_coarse, most of the apparent depth-1 gain over the paper-style prompt (+13.1) is the prompt difference. This fits the prompt part of Gap 1 at 16K. At 131K the point estimates suggest the same pattern: the prompt effect (+10.0) is about two thirds of the paper-style gain (+15.6). Neither the 131K prompt effect nor the 131K depth effect is significant, and the 131K prompt effect comes from one context window only (see Limits). None of this shows that recursion never helps, and it says nothing about larger models.
- **Not tested [Src]:** Gap 1's read-budget part. Truncation and the turn cap were not varied at depth 1, although the cuts do bind at 131K (G4 testable).

## Follow-up: why depth 1 did not help at 16K (oracle sub-calls, 2026-11-02)
A pre-registered follow-up (family "mechanism") repeated Step A at 16K with one change: every sub-call that asks about exactly one question was answered with the correct label instead of the sub-model's reply. Fully correct rose from 38.1 to **50.6** points (d1_oracle − d1 **+12.5**, p = 6.1e-05: **detected**; on the 18 tasks where the oracle can act, +23.6, p = 0.0005), and the oracle-use condition was met (18 tasks). All of the change sits in the 51 of 160 runs whose code asks one question per sub-call (31.4% → 70.6% fully correct); the other 109 runs were identical to Step A. [Src] [oracle.md](oracle.md) [Hyp] For this model the per-question strategy is limited by the sub-model's labels, or by the format of its replies (the oracle returns a bare label, so the two are not separated). This is an upper bound with gold labels, not a method; it was motivated post hoc by the mechanism analyses, and it covers one model, one length and 2 context windows.

**Accuracy or format? (noisy oracle, 2026-11-03).** A second pre-registered follow-up kept the bare-label replies but made them wrong at a set rate: correct with probability q = 0.73 (about the sub-model's accuracy) or q = 0.90. With 27.1% wrong labels, fully correct fell from the oracle's 50.6 to **41.9** points (oracle − noisy073 **+8.8**, p = 0.0005: **detected**). The bare-label format at roughly matched accuracy did not detectably beat the sub-model's own replies (noisy073 − d1 +3.8, p = 0.21: not detected). Even at q = 0.90 the score stayed at 43.1, with most of the gain only at q = 1; exploratory checks show the same with partial credit and for both exact-count and comparison questions. [Src] [noisy-oracle.md](noisy-oracle.md) [Hyp] The per-question strategy pays off only with near-perfect labels, because the answers aggregate many labels. The simulated errors are independent per question, unlike the sub-model's structured errors; this is an upper bound, motivated post hoc, for one model, one length and 2 context windows.

## Follow-up: do the 16K contrasts hold on other context windows? (window replication, 2026-11-05)
As the next robustness step the mentor chose "add more context windows" ([docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Mentor review"). A pre-registered follow-up (family "window replication") ran arms P, L and d1 at 16K on 8 new context windows of 4 other OOLONG-synth datasets (app_reviews, formality, negation, yahoo; test split), 40 tasks × 4 seeds. Neither contrast was detected: **L − P +6.2 points** (p = 0.38) and **d1 − L +4.4** (p = 0.12). Holm rejected nothing, G3 passed (13 tasks), and neither window-level test was rejected; L − P had the 16K sign in 3 of 8 windows and d1 − L in 1 of 8. In the rule's words: "G2 is not replicated at this power, and an effect below the MDE may exist", and "as in Step A, no recursion effect ≥ the MDE detected on these windows". [Src] [window-replication.md](window-replication.md) The root instruction had to be dataset-neutral for these datasets, so the absolute scores (P 37.5, L 43.8, d1 48.1) are not comparable with the trec_coarse runs; only the within-experiment contrasts are interpreted. The datasets also differ from trec_coarse in label count, instance count and answer-type mix, so the experiment cannot say which of these differences matters. [Src]/[Syn]

## Limits
- One small model, one read budget, two input lengths; the papers used GPT-5 and Qwen3-Coder-480B. [Src]
- Each length uses 40 questions over only **2 context windows**, so tasks are not fully independent and p-values may be too small [Hyp]; results differ by window. At 131K the prompt effect L − P' is 0.0 points in window 1 (22 tasks) and +22.2 in window 2 (18 tasks), while Δ_L is +6.8 and +4.2 ([stepA131k.md](stepA131k.md)). At 16K the prompt effect L − P appeared in both windows (+13.8 and +20.0; [v5-option-h.md](v5-option-h.md)). The window replication added 8 windows at 16K, from other datasets and with a different root instruction (above); there the window means of L − P ranged from −20.0 to +50.0 ([window-replication.md](window-replication.md)). [Src]
- Low base rates (19–42 points) and many tied tasks (26 of 40 for d1 − L at 131K) weaken the tests. [Src]/[Syn]
- At 131K the server accepts 65,536 tokens per sub-call, while the library tells the model a sub-call handles about 100k tokens; 7 sub-calls overflowed. [Src]
- The minimum detectable effect rests on 16K depth-0 noise; depth-1 noise and the noise at 131K are unknown. [Unv]

## Open questions
1. Which feature of the L prompt carries the 16K prompt effect (planned variants H1/H2, not run)? [OQ]
2. Does the depth-1 effect change when the read budget changes (the core of Gap 1), now that the cuts bind at 131K? [OQ]
3. Is the 131K prompt effect real but smaller than the test can detect, and how much do the 2 context windows drive it? [OQ]
4. Should the sub-call window or the library's ~100k-token sentence be aligned before further depth-1 work? [OQ]
5. Why the sign of the window means varies across the 8 new 16K windows, and whether the exploratory per-dataset differences are real ([window-replication.md](window-replication.md)). [OQ]
6. Whether to continue Gap 1 (cost 49.01 GPU-h for the project so far, 44.12 for Gap 1, as of 2026-11-05) or move to Phase 2 is the project lead's and the mentor's decision. [OQ]
