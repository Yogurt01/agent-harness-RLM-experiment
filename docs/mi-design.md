# Missing-information plan (MI): design (2026-12-23)

**Status:** DESIGN, not approved; no kernel is built for Kaggle and none is pushed.
- Registration: [mi.md](mi.md) (registered 2026-12-23; pilot approved).
- Direction: the project lead's decision of 2026-12-23 after the mentor's comments ([decision-log.md](decision-log.md)). Direction (a) is closed. The final direction is to help the root identify the information it is missing. The root decides whether to read in code or delegate. Nothing prompts it to read more or forces sub-calls. The change is general. Arms are compared at the same compute budget.
- Labels: [Src], [Syn], [Hyp], [OQ], [obs].

Reliability statements:
- The depth-1 results of v2 and v3 are unreliable (batching bug; v2 also a 300 s timeout). They are not used here.
- v1 has only 5 tasks.
- v4 is depth 0 only.
- The Table 1 cell GPT-5, OOLONG, depth 1 is unexplained.
- Gap 1 is a hypothesis; novelty is not claimed.

## 1. What the evidence says [Src]
- **Coverage alone does not separate correct from wrong runs.** Coverage v2.1 (validated; [coverage-v2.md](../results/coverage-v2.md) §4): mean end-of-run coverage, correct against wrong runs, is
  - S1 B1': 0.2047 against 0.3492;
  - CodeQA B1R: 0.1435 against 0.0927;
  - S-NIAH B1R: 0.1542 against 0.2321.

  Medians are close in all three. Making the root read more is not the target; making it find what the answer needs is.
- **CF failed** ([cf-failure-analysis.md](../results/cf-failure-analysis.md), conclusion). The gate's prompt to read did not make roots delegate (no delegation after any prompt in 142 of 147 prompted S1 runs). More reading did not give better answers (S1 changed answers 22 better, 15 worse).
- **Wrong runs fail mostly at the answer step (D) or at the sub-call outputs (P)** ([stage-diagnosis-d1.md](../results/stage-diagnosis-d1.md) §1). For S1 16K the split is D 48.0%, P 42.0%. Few runs fail by not finding the information.
- **Any added text flips runs in both directions** ([so-delegation.md](../results/so-delegation.md)):
  - a 335-character sentence in the root's metadata message made 155 of 160 S1 pairs differ from turn 1, against 0 of 236 discordant pairs for same-prompt references;
  - in all 78 pairs where only the baseline delegated, SO never wrote a sub-call.

  An effect of MI can therefore be the effect of any text at that position. A neutral control of the same length is needed (§5).

## 2. Options for helping the root identify missing information [Syn]

| | P: plan at turn 1 (**chosen**) | T: harness table each turn | Q: check at the first answer |
|---|---|---|---|
| **What** | One fixed paragraph appended to the root's turn-1 message. The root begins its reply with a plan of at most 6 lines: the pieces of information the answer depends on, whether each is known or missing, and where in the context it may be. How to get a missing piece is left to the root. | From turn 2 on, the harness appends a short table to each turn message: the root's open items (from a fixed `missing` list the root keeps in the REPL) and the context ranges not yet read (coverage v2.1). | When the root first sets the answer ready, the harness asks once: list the facts the answer uses, and for each whether it was seen in output or a sub-call reply or assumed. The root may then continue or confirm. |
| **Why general** | The same text for any question and context. It names no benchmark, label, format or strategy (automatic scan, `tools/test_mi.py` G1, G2). | Units are lines or blocks of any context (v2.1 is defined for every benchmark). | The same question for any answer. |
| **Difference from CF** | No gate, no coverage number, no extra turn, no request to read. | Shows coverage, which is CF's signal without the threshold; an implicit nudge to read more. | A gate at the answer, like CF; CF's gate was accepted with an unchanged answer in 96 of 147 S1 runs. |
| **Difference from SO** | Does not touch sub-call prompts or replies, or the metadata message; delegation is left to the root. | No change to sub-calls. | No change to sub-calls. |
| **Risks** | Added-text flips (NEU control); the root may ignore the plan (compliance, measured in the pilot); a plan may reduce delegation (SO precedent; descriptive). | Nudges reading (conflicts with "no prompting to read more"); v2.1 in the runner adds code; cumulative history. | An extra turn near the end (CF: default answers after a prompt in 8 of 147 S1 runs); answer flips at the end. |
| **Cost** [Hyp] | About 84 added tokens in every root prompt (the turn-1 message stays in the history), plus a plan of about 100–200 output tokens that is also carried: about +1.5–2k tokens per run, **about 5–6% of B1''s S1 mean** (31,436 tokens; §4). No extra call. | About 150–400 tokens per turn, carried in the history: about +15–30%. | One extra root turn: about +10–20%. |

**Choice: P.**
- It is the cheapest; only P fits a 10% budget margin with room to spare.
- It is the only option that adds no coverage signal and no gate.
- It leaves delegation and reading entirely to the root, as the direction requires.
- T is excluded by the "no prompting to read more" rule; Q repeats CF's mechanism.

**[Hyp]** P can help only if some wrong runs answer without the piece the question needs, without noticing it is missing. The stage diagnosis says such runs are a minority (§1). A small or null effect is the expected outcome; the findings paper is the fallback (decision of 2026-12-23).

## 3. The texts (fixed; `tools/mi_build.py`) [Src]
- **MI_TEXT** (363 characters; 84 tokens with the separator):
  - Wording: "[Harness note] Before you run anything in the REPL, begin your reply with a short plan of at most 6 lines: the pieces of information that the answer to the query depends on, and for each piece whether you already know it or it is still missing, and where in the context it may be. Keep the plan in mind in later turns; how you get each missing piece is up to you."
  - Position: appended (after a blank line) to the library's turn-1 user message (iteration 0) by a runtime patch of `build_user_prompt` as bound in `rlm.core.rlm`. Later turn messages are unchanged.
- **NEU_TEXT** (355 characters, 0.978 of MI; 77 tokens with the separator): a neutral paragraph at the same position, with no instruction (no word of `INSTRUCTION_WORDS`, no second person, no question).
- The harness text is project-written and contains no dataset content.

## 4. Compute budget [Src: tools/mi_budget.py, outputs/mi_budget.json]
**Definition.** The budget of a run is the sum, over every model call of the run, of prompt tokens plus completion tokens. Model calls are the root's turns, the library's default-answer call when the run ends by default, and every completed sub-call.
- **Counting:** the same offline counter is used for both arms (`tools/mi_budget.py`: Qwen3 tokenizer over the model's chat template, from the trajectories).
- **Why not the stored usage:** the library gives every completion of a batched call the usage of the batch's last call, so the stored sub-call figures are inflated and the root is not separable ([b1r-rerun.md](../results/b1r-rerun.md)).
- **Calibration** [obs]: in the 244 stored runs without a sub-call, where the library's totals are exact, the median ratio of the offline count to the library's total is 1.0 for input and 1.0 for output.
- **Live check:** the MI kernels also record vLLM's usage of every call (`usage_live`, root and sub-calls separately), as a check of the counter.
- **Not wall time:** it depends on serving load and concurrency.

**Stored budgets** [obs] (tokens per run):

| Set | Runs | Mean | Median | p75 | p90 | Max | Runs with sub-calls |
|---|---|---|---|---|---|---|---|
| B1' S1 | 160 | 31,436.2 | 14,641 | 43,165 | 74,216 | 203,990 | 87 |
| B1R CodeQA (SO kernels) | 76 | 28,405.8 | 18,702.5 | 31,039 | 85,759 | 141,082 | 60 |
| B1R S-NIAH (SO kernels) | 50 | 18,810.3 | 11,411 | 24,409 | 51,651 | 75,369 | 29 |
| SO S1 (for reference) | 160 | 44,909.6 | 16,209.5 | 62,658 | 111,479 | 353,887 | 74 |

- SO used 1.43 times B1''s S1 mean budget.
- On S1, runs with sub-calls have a median of 40,978 tokens, against 7,617 for runs without.

**Choice of method: (ii) an accuracy-vs-budget curve with a primary test fixed in advance, plus a mean-budget condition.**
- **Primary point:** a budget ceiling b* = **74,216 tokens**, the p90 of B1''s S1 runs, fixed now from stored data.
  - A run scores its official score if its budget is ≤ b*, else 0. The same rule applies to both arms.
  - This ceiling score of B1' is 36.579 (uncapped 40.329).
- **Condition c5:** MI's mean budget ≤ 1.10 × B1''s on each benchmark.
- **Curve:** the ceiling score at B1''s p50, p75, p90 and max and without a ceiling, per arm, reported descriptively (S1 B1': 23.567 / 32.183 / 36.579 / 40.329 / 40.329).

**Why not (i), a live cap at B1''s mean or median for both arms:**
- A cap at the mean (31,436 tokens) would stop 36.9% of B1''s S1 runs; at the median, 50%. B1' would become a new arm that has to be re-run (about 5.4 GPU-h on S1), and its ceiling score at the median is 23.567 against 40.329.
- The runs a cap stops are mostly the delegating runs (median 40,978 tokens against 7,617), so a cap would decide for the root whether to delegate, which the direction leaves to the root.
- With (ii), B1' stays the stored, deterministic B1': the same prompt and seed reproduce responses (CodeQA 76 of 76 identical; [coverage-v2.md](../results/coverage-v2.md) §3). MI is held to the same compute through a ceiling that binds only on the largest runs, plus a mean condition that binds on all runs.

## 5. NEUTRAL control arm (NEU)
- Same position as MI (end of the turn-1 message), NEU_TEXT of the same length (0.978 of MI, within ±5%), no instruction.
- S1, 40 tasks × 4 seeds only.
- **Descriptive only:** NEU − B1', MI − NEU, discordant pairs, budget ratio and sub-call counts. Not in the GO conditions.
- Kernels `mi-neu-a` and `mi-neu-b` are separate from MI's, so that they can wait for quota (§7 of [mi.md](mi.md)) without delaying the primary part. Sharing a kernel with MI would bring the S1 kernels' high estimate (about 11 h) close to the 12 h session limit.
- **Reading [Hyp]:**
  - MI − B1' > 0 together with NEU − B1' ≈ MI − B1' would mean any text there changes results, not the plan.
  - MI − NEU is the plan's own contribution, but it is descriptive, and its MDE is the same as the primary test's.

## 6. Comparator and determinism
- **Comparators:** the stored B1' S1 runs (seeds 1–4) and the stored B1R CodeQA and S-NIAH runs of the SO kernels. These are the same runner texts, model, sampling and seeds.
- **Why stored runs are valid:** same-prompt reruns showed 0 of 236 pairs discordant in delegation (S1 B1 vs B1' 160, CodeQA B1 vs B1R 76), and CodeQA responses were identical in 76 of 76 pairs. (Corrected 2026-12-23: the first text gave 333 characters and called all 236 pairs S1.)
- **Determinism check:** every MI kernel re-runs a fixed sample of B1R runs (task positions fixed in `tools/mi_build.py`; 14 runs in the main part, 3 in the pilot). Their responses must equal the stored ones (rule in [mi.md](mi.md)). If they do not, the stored comparator is not valid, and the part is INVALID.

## 7. Limits
- One model (Qwen3-4B-Instruct-2507), 40 S1 tasks from 2 context windows, 19 CodeQA tasks, 50 S-NIAH tasks.
- The MDE is about 16 points on S1 ([mi.md](mi.md), MDE). An effect of a few points cannot be detected.
- The ceiling b* and the 1.10 margin are fixed choices; another ceiling gives another score (the curve is reported).
- The offline counter estimates the default-answer call (not in the trajectory); the live counts check it in the MI runs.
- Compliance with the plan (a list before the first code block) is measured by a fixed text rule; a plan written in another form is missed.
