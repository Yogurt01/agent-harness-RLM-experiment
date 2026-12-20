# Coverage gate: fix options after the CF failure (2026-12-21)

**Status:** proposal written on the project lead's order of 2026-12-21, from the **exploratory** analysis [results/cf-failure-analysis.md](../results/cf-failure-analysis.md) (post hoc; no test; no GO). No kernel, no run. Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; numbers are [obs] of `tools/cf_failure.py` unless another source is named.

**Constraint (mentor, via the project lead):** a fix must be **general**: the same harness change for every benchmark, without task-specific text, rules or tuning. A change qualifies here if the harness reads only the context string, the root's REPL state, completed sub-call prompts and the shown REPL output (as CF did, [coverage-gate.md](coverage-gate.md), "CF").

**Causes from part A** (ranked by runs affected; S1; CodeQA; overlapping):
1. No delegation of the unread part after a prompt: 142 of 147; 23 of 33 prompted runs.
2. Re-confirmation accepted at the cap: 96 of 147; 11 of 33.
3. The base prompt (B2) delegates little: B2 108 of 144 diagnosable S1 runs without a completed sub-call, B1' 58 ([b1r-rerun.md](../results/b1r-rerun.md)).
4. On S1 the 200-character measure misses reading by short lines: 16 CF and 34 B1' runs with line − gate coverage ≥ 0.20; 11,331 of B1''s 13,988 sub-calls.
5. More reading does not give better answers: S1 19 runs better against 15 worse; CodeQA high-coverage runs 8 of 42 correct.
6. Late prompts and the turn budget: default answers after a prompt in 8; 14 runs.

## Options
| # | Change | Causes targeted (part A numbers) | Why general | Main risks | Cheapest check (GPU-h) | Counts as failed if |
|---|---|---|---|---|---|---|
| **F1** | **Actionable prompt:** on a premature answer the harness puts the unread parts of `context` into a REPL variable (`unread_parts`, strings in context order, ≤ 20,000 characters each, split at line ends) and the note shows a ready call `llm_query_batched([instruction + p for p in unread_parts])` with an instruction the root writes | 1 (only 5 of 291 S1 next turns delegated unread context; 142 runs never did); 2 (the root then has a cheap alternative to re-confirming) | uses only character positions of `context` and the library's own call; no question, label or task text from the harness | the root runs the call but does not use the replies (cause 5); with the 200-character measure on S1 the "unread" list would be nearly the whole context even for runs that read every line (cause 4) → needs F4; extra sub-calls and time | GPU: a pilot on S1 seed 1, 40 runs ≈ 0.9–1.8 GPU-h (B1' wall times); offline: size of `unread_parts` on stored runs (number of parts, characters) | < 50% of prompts followed by a delegating turn (code iii), or prompted runs reaching ≥ 0.90 coverage < 50% |
| **F2** | **Harness runs the sub-calls itself** on the unread part when the root answers early (fixed short reply format), results in a REPL variable | 1, 2; partly 5 (structured replies) | same inputs as F1 | this is the map-extract intervention at answer time: map-extract v1 STOP (+2.91 < +5) and v2 INVALID (58 of 160 S1 replies cut), and the direction was closed by its stop rule ([decision-log](decision-log.md), 2026-12-16); replies cut at `max_tokens` (17 CF CodeQA runs already count cut replies, A7) | GPU (as F1) | – (**not proposed**: needs the lead to reopen the closed direction) |
| **F3** | **Attach the gate to B1** (library prompt) instead of B2 | 3 (B2 − B1' −14.97 points, CONFIRMED; 108 vs 58 runs without a sub-call) | the base prompt is the library's own | with the current measure the rule fires on 141 of 151 answered B1' runs although 38 had seen ≥ 90% of the lines (A6) → needs F4 on S1; B1 CodeQA reads little before answering (median gate coverage 0.0048; would fire in 67 of 72) | offline trigger count: done (A6); effect needs GPU | as for CF: no effect on the official score |
| **F4** | **Unit-aware coverage:** a context line of ≥ 20 non-space characters counts as seen when its normalised text occurs in a completed sub-call prompt or shown output; coverage = share of the characters of such lines; fall back to the 200-character runs when < 50% of the context lies in such lines | 4 (16 CF, 34 B1' S1 runs; 11,331 short sub-calls of B1') | lines exist in any text; no task rule | repeated lines (code) count as seen at every copy; reformatted lines still unseen; it removes false prompts but does not change the root's reaction | **offline only** (stored runs; 0 GPU-h) | on CodeQA the mean unit coverage differs from the 200-character measure by > 0.05 (A7 shows 0.0020 between runs ≥ 100 and ≥ 200); or on S1 the unit measure is not higher for runs with more delegated lines |
| **F5** | **Timing and budget:** prompt only with ≥ 3 turns left; 2 extra turns after a prompt | 6 (default after a prompt 8 and 14 runs; prompts with ≤ 2 turns left in 9 and 16 runs) | turn counts only | more time per run (900 s guard); on S1 few runs are affected; does not address causes 1–2 | GPU | default answers after a prompt not reduced |
| **F6** | **No re-confirm exit:** drop the sentence "If it does not, confirm the answer…"; a resubmission without new coverage counts as a prompt (still at most 2) | 2 (96 S1 runs accepted unchanged at the cap) | wording and coverage only | questions that need only part of the context are pushed to read everything; more out-of-turns default answers (cause 6); S1 changed answers were worse in 15 runs | GPU | default answers rise without a score gain |

## Ranking [Syn]
1. **F1 + F4 together** (actionable prompt over a unit-aware unread map). F1 targets the largest cause (1); F4 is required for F1 to give a correct "unread" list on S1, where the base reads line by line (cause 4). F4 alone can be checked offline before any GPU use.
2. **F3** is not a separate choice: the comparison asked for (against B1' in the same runner) puts the gate on B1 anyway, and B2 is the weaker base (cause 3).
3. **F6** next: it targets cause 2 directly, but by force rather than by making the work easy; it raises cause 6.
4. **F5**: small reach on S1 (8 runs); useful mainly on CodeQA.
5. **F2** is excluded: it reopens the closed map-extract direction.

**Chosen: F1 with F4 on the B1 base ("CF2").** The fix changes two things against CF (the note with a ready REPL variable, and the measure), and the base prompt (B1 instead of B2). The draft registration is [cf2-draft.md](cf2-draft.md) (DRAFT; not approved; no kernel).

## Risk: the fix was chosen after seeing the data
The causes, the options and the choice come from the stored CF runs. The draft reduces the risk by: (1) freezing the definitions, thresholds (0.90, 2 prompts, as CF) and the analysis tool before any run; (2) an offline check of F4 on stored runs with a fixed pass rule before approval; (3) a **held-out benchmark** that this analysis did not use, as a GO condition; (4) one primary test with GO and STOP both possible.
