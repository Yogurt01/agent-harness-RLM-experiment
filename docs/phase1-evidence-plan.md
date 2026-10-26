# Phase 1: evidence for the Gap 1 question

**Purpose.** Phase 1 collects the evidence needed to answer the Gap 1 question. It is a plan: **nothing in this file has been run**, and **every expected outcome is a hypothesis [Hyp]**. Gap 1 itself is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([reading-list.md](reading-list.md)). Labels: [Src] source with locator, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified. Locators refer to [LOG.md](../experiments/rlm-repro/LOG.md) and [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md).

**Naming.** "Step A" and "Step B" are the two next steps of `HANDOFF.md` §5. "Options A–E" and "F–I" are from `LOG.md:356-414`. LOG's option A (memory check) is not the same as Step A; this file calls it "memory check".

## 1. Research question
With the model and grader held fixed, does RLM(depth 0) accuracy vary with the root's per-turn read budget (stdout truncation length, iteration cap) and the depth-0 prompt enough to change the size or sign of the recursion effect Δ = depth 1 − depth 0? [OQ] ([research-gap.md](research-gap.md) §7)

**What a full answer requires [Src] `HANDOFF.md` §5; `LOG.md:404-406`:** Δ measured at two or more settings of one read-budget knob, at both depths, on the same tasks and seeds, ideally at input lengths where the cut actually binds. Neither Step A nor Step B alone does this.

## 2. Fixed setup (unless an experiment says otherwise)
Qwen3-4B-Instruct-2507 (revision `cdbee75`) on Kaggle T4 ×2, vLLM 0.8.5.post1, fp16, `--max-model-len 32768`; rlms @ d04208a unmodified; OOLONG-synth validation trec_coarse at 16,384 tokens, the same 20 tasks as v2–v4; `max_iterations=12`; root `max_tokens` 2048; temperature 0.7, top_p 0.8, top_k 20; 900 s per task; per-request seeds 1 and 2; task-major order. [Src] `LOG.md:256-262`; `HANDOFF.md` §4

## 3. Experiments
> **Note (2026-10-26):** option H's test and size are superseded by [gap1-go-stop-rules.md](gap1-go-stop-rules.md) G1/G2 (exact paired permutation test, 40 tasks × 4 seeds; pre-registered). This section is kept as written.

| ID | What it changes | Depth | Runs | Estimated GPU-h | What it tests | What it does not test | Source |
|---|---|---|---|---|---|---|---|
| **H** | Depth-0 system prompt: P (Zhang App. C (2), adapted; control) vs. L (library prompt + orchestrator addendum, sub-call tools blocked) | 0 | 40 L + 40 P re-run | 1.1–1.6 (0.6–0.9 without the P re-run) | Whether the depth-0 score depends on the depth-0 prompt bundle; the only knob that acts on every run at 16K | Which prompt feature matters (bundle); depth 1; Δ directly | [Src] `LOG.md:529-543, 558-571` |
| **H1** | P + L's read-budget sentence ("REPL outputs over ~20K characters are truncated … always wrap inspections in `print(...)`") vs. P | 0 | 40 (+40 control) | 0.5–0.8 (1.1–1.6 with an in-session control) | Whether *telling* the root about its read budget and the print rule moves the score by ≥ 20 points; process outcomes (bare-expression rate, characters per turn, turns) | The actual read limit (still 20,000, never reached at 16K); depth 1; the budget × depth interaction; the papers' settings | [Src] `LOG.md:572-573, 644-650`; `HANDOFF.md` §5 (Step B) |
| **H2** | L without the orchestrator addendum (`orchestrator=False`) vs. L | 0 | 40 | 0.5–0.8 | Whether the orchestration block alone moves depth 0 | Same limits as H | [Src] `LOG.md:574` |
| **Step A** | Bug-free depth 1 at 16K with `Connection: close` and the prerequisites in §6; depth 0 reused from v4 (20,000 cut, seeds 1–2) | 1 | 40 | 1.3–1.6 | Δ at **one** read-budget setting (20,000-character cut, 12-turn cap shown as "Turn i/12", P at depth 0, library prompt at depth 1), free of the batching bug | Whether Δ changes with the budget; other input lengths; a prompt-matched comparison (depth 0 and depth 1 use different system prompts, so prompt and recursion are confounded) | [Src] `HANDOFF.md` §5 |
| **F** | Truncation × depth: depth 1 at 500 and 20,000 characters (depth 0 at both exists from v4) | 1 | 80 | ~2.5 | Whether a binding cut changes Δ | At 16K only the unrealistic 500-character cut binds; 2,000 / 5,000 / 20,000 need longer inputs | [Src] `LOG.md:410` |
| **G** | Iteration cap 12 vs. 30 at depth 0 and 1 | 0, 1 | 160 (80 new at cap 30 if cap-12 runs are re-run seeded) | 3.5–5 | Whether the cap changes Δ | At 16K the cap bound in at most 3 runs per configuration, close to the detection floor | [Src] `LOG.md:411, 425-427` |
| **I** | Turn-cap visibility: "Turn i/max" (current) vs. paper-era "Your next action:" | 0, 1 | 80–160 | 1.5–4 | Whether showing the cap changes pacing and Δ | Needs a second runtime patch (`build_user_prompt`) | [Src] `LOG.md:413` |
| **Memory check** | Start the server at `--max-model-len` 65,536 and 131,072; record KV and activation memory; time one long prefill | – | 0 tasks | 0.2–0.35 | Whether longer inputs, where cuts bind, are feasible on T4 ×2 | Any score | [Src] `LOG.md:359, 365-370` |

All GPU-hour figures are estimates from observed per-run times (Qwen3-4B depth 0 ≈ 45 s/run, depth 1 ≈ 110 s/run, setup 4–6 min). [Src] `LOG.md:356` Options B–E of `LOG.md:356-363` (base model, more seeds, length sweep) do not test Gap 1. [Src] `LOG.md:405`

## 4. Decision rules
> **Note (2026-10-26):** option H's test and size are superseded by [gap1-go-stop-rules.md](gap1-go-stop-rules.md) G1/G2 (exact paired permutation test, 40 tasks × 4 seeds; pre-registered). This section is kept as written.

### 4a. The rule used in v4 (pre-registered before the run) [Src] `LOG.md:271-275`
- Primary outcome: fully correct count out of 20 per configuration; per-task paired comparison. Mean score secondary.
- Noise reference: the two seeded 20,000-character runs (v3 depth 0, unseeded, as a third reference).
- A limit L "changes results" only if all three hold: (1) both L seeds lie outside the range of the 20,000 runs, on the same side; (2) |mean fully-correct difference| ≥ max(2 × the 20,000 seed-to-seed gap, 3 tasks = 15 points); (3) a two-sided sign test over tasks whose seed-averaged correctness differs gives p < 0.05 (≤ 5 changed tasks: impossible; 6 → 6/6; 8 → 8/8; 10 → 9/10; 12 → 10/12).
- **A limit counts only if it cuts output (≥ 1 truncated turn in either seed) in at least 3 tasks**; otherwise it is "untested", whatever the scores.
- In v4 the seeded references were 3 and 4 of 20 (gap 1), so the threshold in (2) was 3 tasks. [Src] `LOG.md:307`

### 4b. Noise reference after the v4 review [Src] `LOG.md:332-334`
Adding unseeded v3 depth 0 as a third reference gives **3, 4 and 5 fully correct of 20** (range 3–5, maximum gap 2), so the threshold in (2) becomes max(2 × 2, 3) = **4 tasks (20 points)**. The v4 verdicts did not change. Option H pre-registers this 3–5 range and the 4-task threshold. [Src] `LOG.md:540-541`

### 4c. Detection floor [Src] `LOG.md:330`; [Syn]
With 20 tasks the rule detects only effects of about 15–20 points or more; a null result means "no effect of that size detected", not "no effect".

### 4d. Rules still to pre-register [OQ]
- A depth-1 noise reference (no reliable depth-1 run exists).
- A rule for Δ itself (difference of two differences) before Step A or F/G are run.
- Whether the stderr traceback (§6) is filtered or accepted.

## 5. Expected outcomes and what each would mean (all [Hyp])

| Experiment | Outcome | Meaning |
|---|---|---|
| H | L shifts depth 0 by ≥ 4 tasks in the same direction for both seeds | The depth-0 prompt is a material hidden variable for this model; any Δ depends on which depth-0 prompt is used, so Alizadeh's unpublished prompt matters |
| H | No effect detected | No depth-0 prompt effect of ≥ 20 points at 16K for Qwen3-4B; does not rule out smaller effects or effects on larger models |
| H1 | No score effect, change in bare-expression rate or characters printed | Telling the root its budget changes behaviour but not outcomes at 16K; the null was judged most likely in `LOG.md:648` |
| H2 | Effect only in H2, not in H1 | The orchestration text, not the read-budget text, drives the prompt effect |
| Step A | Δ within the noise of seeded runs | No recursion effect detected at this one setting; Gap 1 then asks whether that changes elsewhere |
| Step A | Δ above the threshold | A bug-free recursion effect exists at one setting; it is still confounded with the prompt difference between depths |
| Step A | Sub-calls in few runs (as with Qwen3-8B, 2/20) | Δ mostly measures availability, not use; report Δ with sub-call counts |
| F or G at a length where the limit binds | Δ changes size or sign between settings | Supports Gap 1: recursion results must report the read budget |
| F or G at a length where the limit binds | Δ stable across settings | Weakens Gap 1; pushes the explanation of the paper conflict toward grading or variance |
| Memory check | 64K fits, 131K base call does not | Longer-input tests restricted to the RLM path; the 131K base model is infeasible (as computed in `LOG.md:367`) |

## 6. Prerequisites before any depth-1 re-run [Src] `HANDOFF.md` §3; `LOG.md:545-549`
1. **Batching bug workaround.** Pass `default_headers={"Connection": "close"}` in `backend_kwargs`; confirm that the mirrored sub-call client created by `sub_sampling_args` inherits it.
2. **Local mock dry run** of `kernel/run_rlm.py` at depth 1 with a scripted multi-batch loop (`tools/mock_openai.py`, `MOCK_KEEPALIVE=1 MOCK_IDLE_TIMEOUT=5`): logged sub-calls = attempted, no "Error:" strings.
3. **The stderr traceback.** With `Connection: close`, 1 of 6 replay turns still printed an asyncio traceback ending in "RuntimeError: Event loop is closed" to stderr, with no failed call. In a real run that stderr would reach the root model and count as an error turn [Hyp, from code]. Measure how often it reaches `REPLResult.stderr`, then pre-register whether to filter it in the runner or accept it.
4. **The 300 s sub-call timeout.** The client socket timeout for batched requests is hard-coded (`comms_utils.py:179/231`); split batches above about 20 prompts in the runner.
5. **Request logging.** Run vLLM without `--disable-log-requests` so that received, aborted and completed requests can be counted.
6. **Seeds.** Pass per-request seeds (as in v4); seeded runs were deterministic until the first differing turn [Src] `LOG.md:313`.
7. **Accounting.** Count tokens from trajectories: the library's usage summary drops root tokens when sub-calls occur [Src] `LOG.md:107`. `max_timeout` is checked only between iterations (one v2 iteration ran 1,143 s) [Src] `LOG.md:150`.

All seven are local or configuration work (0 GPU-h).

## 7. GPU budget
- Quota: **30 GPU-hours per week** [Src] `LOG.md:12`. Used: **4.89 GPU-h in the week ending 2026-10-24** (v1 0.24, v2 1.21, v3 0.92, v4 2.12, R1 0.40) [Src] `HANDOFF.md` §4. **Current quota not checked.**
- Proposed core of Phase 1 [Syn]: H with H1 and H2 (1.1–1.6 + 0.5–0.8 + 0.5–0.8 GPU-h; less if run in one session), Step A (1.3–1.6), memory check (0.2–0.35): about **3.6–5.2 GPU-h** in total, within one week's quota. F or G at a binding length depends on the memory check and on per-run times at longer inputs, which are unknown [Unv].
- Queue time (up to 3.5 h for v3) is not charged. [Src] `LOG.md:203`

## 8. Proposed order [Syn]
> **Note (2026-10-26):** option H's test and size are superseded by [gap1-go-stop-rules.md](gap1-go-stop-rules.md) G1/G2 (exact paired permutation test, 40 tasks × 4 seeds; pre-registered). This section is kept as written.
1. Prerequisites 1–7 locally (no GPU).
2. H, H1, H2 in one Kaggle session (depth 0, unaffected by the batching bug).
3. Step A, after the traceback rule is pre-registered.
4. Memory check, then F or G at an input length where the cut or the cap binds in at least 3 tasks.
Each push requires the project lead's approval (see [roadmap.md](roadmap.md)); mentor consultation is scheduled before step 2.

## 9. Order of work: options
Added 2026-10-26. The order in §8 is kept unchanged; this section re-examines it. Everything here is [Syn] (reasoning over the sources cited) or [Hyp] (expected outcomes). GPU-hour figures are the estimates of §3; none of the options has been run.

### 9a. Facts the order has to respect
1. The depth-0 prompt is printed in all three versions of Zhang 2025 (`additional-information.md:10`). Variant P is therefore Zhang's documented prompt; what is unpublished is Alizadeh's "no sub-calls" prompt (`LOG.md:392`). Option H tests whether depth 0 is *sensitive* to its prompt, not which prompt Alizadeh used. [Syn]
2. H1 changes only what the model is told about the limit, not the limit itself, which stays at 20,000 characters and is never reached at 16K (`LOG.md:645-646`). It cannot test the read budget as such, and a null result was judged most likely (`LOG.md:648`). [Syn]
3. At 16K tokens the 2,000- and 5,000-character limits almost never cut output (2 and 0 tasks in v4, `LOG.md:309-310`). F at 16K can only use the unrealistic 500-character cut; realistic limits need longer inputs, hence the memory check first. [Syn]
4. The stderr traceback seen with `Connection: close` blocks every depth-1 run (Step A, F, G, I) until it is measured and a filter-or-accept rule is pre-registered (`HANDOFF.md` §3). Depth-0 experiments (H, H1, H2) and the memory check are not blocked. [Syn]

### 9b. A Gap 1 test that is possible at 16K [Syn]
Gap 1 needs Δ at two or more settings of one read-budget knob at both depths (§1). At 16K the depth-0 prompt is the only knob that acts on every run. Running Step A (depth 1, library prompt) next to H (depth 0 under P and under L) gives Δ_P = d1 − d0(P) and Δ_L = d1 − d0(L) on the same tasks and seeds. That is a two-setting test of the prompt knob, with depth 1 held fixed; Δ_L is also the prompt-matched comparison that Step A alone lacks (both depths get prompt L, depth 0 with sub-call tools blocked), and it costs no more than H plus Step A. It says nothing about the truncation length or the iteration cap.

### 9c. Options

| Option | Order | GPU-h (estimate) | Can tell about Gap 1 | Cannot tell | Label |
|---|---|---|---|---|---|
| **O1: current order (§8)** | prerequisites (local) → H + H1 + H2 → Step A → memory check → F or G at a binding length | 3.6–5.2 before F/G; F/G at longer inputs unknown | Prompt sensitivity at depth 0 (H), its attribution to read-budget text vs. orchestration text (H1, H2), Δ at one setting (Step A); with 9b, Δ at two prompt settings | Truncation and cap effects until F/G run at a binding length; H1 cannot test the real limit (fact 2), so 0.5–0.8 GPU-h buys mostly process measures | [Syn] |
| **O2: prompt test first, attribution only if needed** | prerequisites (local, including the traceback rule) → H → Step A → H1 and H2 **only if** H shows an effect → memory check | 2.6–3.55 (H 1.1–1.6, Step A 1.3–1.6, memory check 0.2–0.35); +1.0–1.6 if H1 and H2 are needed | The 9b test: whether Δ depends on the depth-0 prompt at 16K for Qwen3-4B; whether a bug-free Δ exists at all | Truncation and cap; longer inputs; larger models; which prompt feature matters unless H1/H2 follow | [Syn] |
| **O3: binding length first** | memory check (and prerequisites in parallel) → depth-0 truncation sweep at a longer input where 2,000 / 5,000 / 20,000 cut in ≥ 3 tasks → depth 1 at the same length and settings once the traceback rule exists | memory check 0.2–0.35; then unknown [Unv]: per-run times at long inputs were never measured; LOG's length-sweep option D (120 runs at 32K/64K/131K, both depths) was estimated at 4–8 GPU-h (`LOG.md:362`) | Whether the realistic truncation limits change depth 0 and then Δ: the truncation part of Gap 1, at lengths where it can bind | The prompt knob; anything before the memory check succeeds; cost is open-ended | [Syn]; cost [Unv] |

### 9d. Expected outcomes per option [Hyp]
- **O1 and O2:** if H detects no prompt effect of at least 4 tasks, Δ_P ≈ Δ_L, and the prompt part of Gap 1 is weakened for this model at 16K. If H detects one, Gap 1 gains its first positive evidence, and H1/H2 then say which feature drives it.
- **O3:** if the realistic cuts bind but change no fully correct count by at least 4 tasks, the truncation part of Gap 1 is weakened; if they do change it, the depth-1 run at the same length decides whether Δ moves too.

### 9e. Recommendation [Syn]
**O2, then O3.** O2 is the cheapest route to an actual two-setting Gap 1 test (9b). It drops H1 from the first push, because H1 cannot move the real limit (fact 2), and it keeps H1/H2 as a conditional follow-up that only pays when there is an effect to attribute. H can run while the traceback (fact 4) is being resolved, since depth 0 is unaffected; Step A waits for the pre-registered rule. O3 follows, because the truncation part of Gap 1 cannot be tested at 16K (fact 3), and its cost can only be estimated after the memory check. The order in §8 (O1) remains valid if the mentor consultation (roadmap R2) prefers attributing any prompt effect within one Kaggle session.
