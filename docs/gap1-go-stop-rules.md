# Gap 1: go/stop rules (draft)

**Status: DRAFT, not approved; thresholds marked PROPOSED need the mentor's approval before any GPU run.** **Exception: G1 and G2 are APPROVED for option H** (project lead, 2026-10-26; mentor review pending); the pre-registration is the commit that adds this line, and no option H run precedes it. G3 is APPROVED since 2026-10-27 (project lead; mentor review pending); G4 and the STOP RULE stay PROPOSED and are to be frozen before Step A. Outcomes recorded (2026-10-27): G2 detected; Step A not detected with G3 passed; arm P' not detected (below).

Written 2026-10-26. Labels: [Src] source with locator, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified. Locators: [LOG.md](../experiments/rlm-repro/LOG.md), [phase1-evidence-plan.md](phase1-evidence-plan.md), [phase2-improvement-plan.md](phase2-improvement-plan.md), [gap1-rationale.md](gap1-rationale.md), [roadmap.md](roadmap.md), [results/power-mde-16k.md](../results/power-mde-16k.md).

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). They are never evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([reading-list.md](reading-list.md)).

**Purpose.** Fix, before any GPU run, when Gap 1 continues, narrows or stops, and which Phase 2 path each outcome leads to. Gap 1 is defined in [gap1-rationale.md](gap1-rationale.md) §1. The setup is the one of phase1 §2 (Qwen3-4B-Instruct-2507, OOLONG trec_coarse at 16K, Kaggle T4 ×2) unless a gate says otherwise.

## 1. Cost basis

Observed per-run times: depth 0 ≈ 45 s, depth 1 ≈ 110 s, setup 4–6 min per Kaggle session [Src] `LOG.md:356`. Arm L of option H may run up to 1.5× slower [Src] `LOG.md:543`. One setup is counted per started 3-hour session [Hyp] (as in `results/power-mde-16k.md`). Kaggle quota: 30 GPU-h per week [Src] `LOG.md:12`; **current quota not checked**.

| Item | Arithmetic | GPU-h |
|---|---|---|
| Step A, 40 tasks × 4 seeds (depth 1) | 160 runs × 110 s = 17,600 s = 4.89 h → 2 sessions; + 2 × (4–6 min) = 0.13–0.20 h | **5.02–5.09** |
| Option H, 40 × 4, both arms, no slowdown | (160 P + 160 L) × 45 s = 14,400 s = 4.00 h → 2 sessions; + 0.13–0.20 h | **4.13–4.20** |
| Option H, 40 × 4, arm L 1.5× slower | 160 × 45 s + 160 × 67.5 s = 18,000 s = 5.00 h → 2 sessions; + 0.13–0.20 h | **5.13–5.20** |
| Memory check | [Src] `LOG.md:359` | 0.20–0.35 |
| **Phase 1 total, no slowdown** | 4.13 + 5.02 + 0.20 = 9.35; 4.20 + 5.09 + 0.35 = 9.64 | **9.35–9.64** |
| **Phase 1 total, L 1.5× slower** | 5.13 + 5.02 + 0.20 = 10.35; 5.20 + 5.09 + 0.35 = 10.64 | **10.35–10.64** |

Step A's depth-0 counterpart is arm P of option H (same 40 tasks and 4 seeds), so no extra depth-0 runs are counted. [Syn] **Step A at 40 × 4 has no power analysis:** depth-1 noise is unknown because no reliable depth-1 run exists; `results/power-mde-16k.md` covers D1 and D2 only, and its depth-1 variance (equal to depth 0, or 1.5×) is an assumption. [Src] / [Hyp]

## 2. Decision tree

```
G0 citation search ── pre-emption found ──► STOP Gap 1 as framed; mentor decides on reframing
        │ partial overlap (cite it) / no pre-emption found in the sources searched
        ▼
G1 fix the test (mentor approval) ──► prerequisites for depth 1 (phase1 §6, incl. the traceback rule)
        ▼
G2 option H, depth 0, P vs L, 40 × 4 ── detected / not detected
        ▼
G3 Step A, depth 1, 40 × 4 ── sub-call use ≥ threshold / below
        ▼
G4 memory check ── truncation testable / untestable on T4 ×2
        ▼
STOP RULE ── stop → Phase 2 with C7 guardrails │ continue → F/G only with the mentor's cost approval
```
G4 needs no depth-1 run and may run in parallel with G2; the STOP RULE is applied after G2 and G4 and again before every further push. [Syn]

### G0: citation search (done 2026-10-26)
- **Outcome (2026-10-26): partial overlap + 2 unresolved → continue.** The only PARTIAL entry is SRLM (Alizadeh et al. 2026), the paper that motivated Gap 1; no pre-emption was found in the sources searched; two entries are unresolved until read ([open-issues.md](open-issues.md) §8). Details: [reading-list.md](reading-list.md), "Gap 1 citation search". [Src]
- **Criterion.** The search (Google Scholar; papers citing arXiv:2512.24601; queries in [research-gap.md](research-gap.md) §8) finds a study that varies the root's read budget (truncation length, iteration cap or depth-0 prompt) together with recursion depth and reports the effect on Δ = depth 1 − depth 0.
- **Pre-emption found:** stop Gap 1 as framed; the mentor decides whether and how to reframe (e.g. replication on small open models, or a different knob). No GPU run until then.
- **Partial overlap found:** a study re-runs RLM at depth 0 and depth 1 without varying the setup, or varies a read-budget setting at one depth only. Continue, and cite the overlapping study in the Gap 1 documents ([research-gap.md](research-gap.md), [gap1-rationale.md](gap1-rationale.md), [reading-list.md](reading-list.md)). [Syn]
- **No pre-emption found:** record "no pre-emption found in the sources searched" (with the search date and queries) and continue. This is not a novelty claim. [Syn]
- **Shows / does not show.** It shows only what the searched sources contain; it cannot show that the question is new. **Phase 2 path:** none directly; a pre-emption may move effort to Phase 2 earlier (mentor decision).

### G1: statistical test for every Gap 1 comparison
- **APPROVED for option H (project lead, 2026-10-26; mentor review pending); PROPOSED for other comparisons:** exact paired sign-flip permutation test on seed-averaged per-task differences, two-sided α = 0.05, **fully correct as the primary outcome**; mean score secondary (it adds no information at depth 0 because failures score ≈ 0, and its Monte Carlo test was slightly less conservative). [Src] `results/power-mde-16k.md`
- **Why.** Under the v4 rule the MDE at 20 × 2 is 32.1 points and cannot fall below about 25 points at any size; the exact permutation test reaches 13.0 points at 40 × 4 with false-positive rates of 0.014–0.048 in simulation. [Src] `results/power-mde-16k.md`
- **Decision (2026-10-26).** For option H this test **replaces** the v4 rule (phase1 §4a/4b) and the option H rule of `LOG.md:541` (approved by the project lead; mentor review pending). For any other comparison the replacement stays PROPOSED. [Src] decision of the project lead
- **Multiplicity:** G2 is the **single confirmatory test** of Gap 1 at 16K (APPROVED). PROPOSED: G3 and any F/G tests are reported as **exploratory**, without a multiplicity correction, unless the mentor prefers a correction. [Syn] **Update (2026-10-27, approved by the project lead; mentor review pending):** Step A's Δ_L = d1 − d0(L) is a second confirmatory test; Holm over the two (G2, Step A) applies (see the Step A pre-registration under G3). F/G tests stay exploratory (PROPOSED).

### G2: option H (depth 0, prompt P vs. L, 40 tasks × 4 seeds) — APPROVED, pre-registered 2026-10-26
**Pre-registration (fixed before any option H run; mentor review pending).**
- **Design.** Qwen3-4B-Instruct-2507 at depth 0 on OOLONG-synth validation trec_coarse at 16K: the 20 tasks of v2–v4 plus 20 tasks drawn with `random.Random(20261026)` from the 30 remaining 16K tasks; the other 10 are held out for Phase 2 (ids only: `experiments/rlm-repro/tools/oolong_pick_v5.json`, sha256 `92a16b1904574215`). Seeds 1–4 (per-request seed). Arms: **P** = paper App. C (2) prompt as adapted in v1–v4, `orchestrator=False`; **L** = the library's default prompt with the orchestrator addendum (`orchestrator=True`, the depth-1 prompt), all sub-call tools blocked by the runner (`LOG.md:529-543, 558-574`). Fixed as in v4: 20,000-character cut, 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20. Order: task-major; per task and seed, P then L. Runner: `kernel/run_rlm.py`, sha256 `cc930a44cac70a42`.
- **Test (G1).** Per task, fully correct averaged over the 4 seeds, difference L − P; exact two-sided paired sign-flip permutation test, α = 0.05; effect detected iff p < 0.05. Secondary: the same with mean score (Monte Carlo, 200,000 sign flips, RNG seed 20261026). Analysis script `experiments/rlm-repro/tools/h_analysis.py` (sha256 `16f84fc4b06f64e9`), written and dry-run on v4 data before any run.
- **Data rules (in the script).** A run counts with its recorded score whatever its status; runs not executed (missing or `skipped_budget`) make the task incomplete and are re-run (resume) before the analysis; incomplete tasks that remain are excluded and reported; the first executed copy of a duplicated run is used.
- **Reporting.** Per-arm fully correct per seed and seed-averaged, per-task flips (anonymous indices), effect in points, exact p, secondary p, and the MDE reminder: not detected means "no effect ≥ ~13 points detected".
- **Outcome (run v5, 2026-10-26/27): DETECTED.** L − P = +16.9 points of fully correct answers (P 25.0, L 41.9 points, seed-averaged; 21 tasks up, 4 down, 15 tied), exact two-sided p = 0.00033 (0.000328), complete data (320/320 runs, 4.92 GPU-h); mean score +16.6 points, p = 0.000355. The prompt part of Gap 1 is supported **at this setting only** (Qwen3-4B, depth 0, 16K, 20,000-character cut, 12-turn cap; P is an adapted version of Zhang App. C (2)). [Src] [results/v5-option-h.md](../results/v5-option-h.md) Phase 2 path: "Depth-0 prompt (option H) moves scores". Next: H1/H2 to attribute the effect, after the project lead's and the mentor's decision.
- **Criterion.** Test of G1 on L − P per task (the depth-1 runs, if any, cancel: Δ_P − Δ_L = d0(L) − d0(P), phase1 §9b). Cost 4.13–5.20 GPU-h (§1).
- **Effect detected (p < 0.05):** the prompt part of Gap 1 is supported **at this setting** (Qwen3-4B, 16K, 20,000-character cut, 12-turn cap). Follow-up: H1 and H2 to attribute it (phase1 §9e). [Hyp]
- **Not detected:** report **"no effect ≥ ~13 points detected"** (the model-based MDE at 40 × 4, `results/power-mde-16k.md`), never "no effect". [Syn]
- **Shows / does not show.** It shows whether the depth-0 prompt bundle changes depth-0 accuracy for this model by about 13 points or more. It does not show which prompt feature matters, Alizadeh's actual prompt, effects on larger models, or anything about truncation or the cap.
- **Phase 2 path** (phase2 conditioning table): detected → "Depth-0 prompt (option H) moves scores": prompt templates (candidate 3) and observation text become first-order variables, fixed before other comparisons. Not detected → counts toward "No read-budget or prompt effect detected" (decided together with G4).

### Arm P' ("P-clean") — APPROVED, pre-registered 2026-10-27 (project lead; mentor review pending)
**Pre-registration (fixed before any P' run).**
- **Design.** Depth 0, Qwen3-4B-Instruct-2507, arm **P'** = arm P of v5 with exactly one change: the sentence "Each sub-LLM call can handle roughly ~100k tokens at once." is removed from the library's metadata user message (runtime patch `metadata_without_subcall_sentence`, applied to P' only; it aborts if the sentence is absent). Same system prompt as P (sha256 prefix `25241076648a8d40` in the mock check), same 40 tasks and seeds 1–4 (160 runs), all v5 settings (20,000-character cut, 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, sub-call tools blocked), pinned revisions, fatal shard check. **Control = arm P of v5** (seeded depth-0 runs were reproducible across sessions: v5 P = v4 20K on 20/20 tasks per seed). Runner sha256 prefix `8b945c37c28f6035`; one Kaggle session, cap 4 h (`--timeout 14400`); output downloaded to `outputs/pclean/`.
- **Confirmatory test 3.** P' − P: per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test; mean score secondary (Monte Carlo, 200,000 flips).
- **Multiplicity.** Holm over the three confirmatory tests: G2 (p = 0.00033), Step A (p = 0.373), P' − P. G2 ranks first (tested at 0.05/3 = 0.0167, rejected). If p(P' − P) < 0.373 it ranks second and is tested at **0.05/2 = 0.025**; otherwise Step A (0.373 ≥ 0.025, not rejected) stops the procedure and P' − P is not rejected. In effect, **P' − P is detected iff p < 0.025**.
- **Pre-registered reading.** Not detected → the metadata sub-LLM sentence does not explain the L − P gap at ≥ ~13 points (MDE at 40 × 4; a smaller effect may go undetected). Detected with P' > P → the implementation detail contributes; P' becomes the more faithful depth-0 baseline, and Δ_P' = d1(Step A) − d0(P') is reported as EXPLORATORY.
- **Exploratory.** L − P'; Δ_P' = d1 − d0(P'); process measures per arm (turns, characters printed per turn, ran out of turns, blocked sub-call attempts, seconds per run); per-subset P' − P.
- **Data rules** as for option H and Step A.
- **Analysis script** `experiments/rlm-repro/tools/pclean_analysis.py` (sha256 prefix `d654673edd8308f5`; reuses `stepa_analysis.py` functions without modifying it), written before any run; dry run with v5 arm L as a stand-in for P' (meaningless by construction) recomputed G2 (+16.9, p = 0.000328) and Step A (−3.8, p = 0.373) and applied Holm over three.
- **Cost.** About 2.0–2.2 GPU-h (160 depth-0 runs at v5 P's 46.2 s mean = 2.05 h, plus setup).

**Outcome of arm P' (run 2026-10-27, Kaggle version 8; confirmatory test 3): NOT DETECTED.** P' − P = +1.9 points of fully correct answers (P 25.0, P' 26.9 points, seed-averaged; 11 tasks up, 11 down, 18 tied), exact two-sided p = 0.788; mean score +2.5 points, p = 0.592. Holm over three: G2 rejected at 0.0167; Step A not rejected at 0.025, which stops the procedure; P' − P not rejected (p = 0.788 also exceeds 0.05). Complete data (160/160 runs, about 2.40 GPU-h). **Reading (pre-registered):** the metadata sub-LLM sentence does not explain the L − P gap at ≥ ~13 points; a smaller effect may go undetected. P stays the depth-0 paper-prompt baseline, read as the prompt as implemented. Exploratory: 95% bootstrap CI for P' − P [−6.9, +10.6] and for L − P' (+15.0, p = 0.020) [+3.1, +26.2] (task-level bootstrap; ignores the 2-window clustering, so the intervals may be too narrow); Δ_P' = d1 − d0(P') = +11.2 points (p = 0.089). Setting: Qwen3-4B, 16K, 20,000-character cut, 12-turn cap only. [Src] [results/pclean.md](../results/pclean.md)

### G3: Step A (depth 1, bug-free, 40 tasks × 4 seeds) — APPROVED 2026-10-27
- **Precondition.** The phase1 §6 prerequisites, including a pre-registered rule for the stderr traceback seen with `Connection: close` (`HANDOFF.md` §3). Without it, no depth-1 run. **R4 rule (APPROVED by the project lead, 2026-10-27; mentor review pending): narrow filter in the runner.** From each REPL code block's stderr, remove only a block that ends with the line "RuntimeError: Event loop is closed", consists of a "Traceback (most recent call last):" header (optionally preceded by one "Exception ignored in: …" line) followed only by frames in `…/asyncio/*.py` and their indented source lines, and occurs in a code block during which no sub-call failed. Anything else stays in stderr: a frame outside asyncio, another message, a real error elsewhere in the same stderr (only the pure block is removed). Every removal is logged per run (code-block index, characters, sha256 prefix of the removed text, number of batched calls in that block) and counted (`eventloop_tracebacks_removed`; tracebacks left in place: `eventloop_tracebacks_kept`, with the reason). Implementation: `filter_eventloop_tracebacks` and `eventloop_stderr_filter` in `kernel/run_rlm.py`; unit tests `experiments/rlm-repro/tools/test_r4_filter.py` (13 cases, all pass). **Mixed stderr (explicit, accepted by the project lead 2026-10-27):** only a pure asyncio traceback block is removed; any real error in the same stderr is kept unchanged; a traceback whose frames mix user code (or any non-asyncio file) with asyncio frames is never removed, even if it ends with the event-loop message; a bare message line or a header-less fragment is kept.
- **Depth-1 pilot (2026-10-27), pre-registered as EXCLUDED from every analysis:** 6 of the 40 option-H tasks (`random.Random(20261027)`, none of the 10 held out; `tools/oolong_pick_pilot_d1.json`), seeds 98 and 99, depth 1, library prompt, all patches (R5, R6, R8, R4 filter); scoring disabled. It measures only per-run time, sub-call counts, request counts and the traceback filter, to estimate Step A's cost and check the prerequisites on real vLLM. Its tasks and seeds are not reused as evidence; Step A uses seeds 1–4.
- **Criterion, APPROVED (project lead, 2026-10-27; mentor review pending):** Δ (Step A minus arm P of G2, same tasks and seeds) is interpreted as a **recursion effect** only if **at least 5 of the 40 tasks have ≥ 1 completed (logged) sub-call in at least half of the seeds (≥ 2 of 4)**. Below that, Δ is reported as **"availability, not use"**. Sub-call counts are taken from the runner records (attempted, completed, failed).
- **Basis.** Sub-call use varied strongly: 2/20 (Qwen3-8B, v2) and 9/20 (Qwen3-4B, v3) depth-1 runs made sub-calls, each from one run [Src] `LOG.md:440`; Prime Intellect report an RLM that made none on one split [Src] `additional-information.md:27`. The threshold 5 of 40 is a design choice [Hyp].
- **Shows / does not show.** It shows a bug-free Δ at one read-budget setting and whether the root uses sub-calls. It does not show whether Δ changes with the budget, and depth 0 and depth 1 still use different system prompts (prompt and recursion are confounded, `HANDOFF.md` §5). No power analysis exists for this step (§1).
- **Phase 2 path:** sub-call use below the threshold, or many failed calls → "Step A shows sub-calls rare or failing": candidates 2 (guardrails, C7) and 3 (sub-call templates and robust batching) first.

**Step A pre-registration — APPROVED (project lead, 2026-10-27; mentor review pending); fixed before any Step A run.**
- **Design.** Qwen3-4B-Instruct-2507 at **depth 1** with the library prompt: the same system prompt and the same metadata user message as arm L of v5 (system-prompt sha256 prefix `64ba1c0e5543f4f4` in the mock check); sub-calls served (same model), all patches on (R5 `Connection: close`, R6 batch splitting, R8 seeds and sub-call counts, R4 traceback filter). The same 40 tasks and seeds 1–4 as v5 (160 runs); otherwise v5 settings (20,000-character cut, 12 iterations, root `max_tokens` 2048, sub-call `max_tokens` 1024, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20); model and dataset revisions pinned; shard sha256 check fatal. Runner `experiments/rlm-repro/kernel/run_rlm.py`, sha256 prefix `fa666e03954c5f10`; one Kaggle session, cap 7 h (`--timeout 25200`); output downloaded to `outputs/stepA/`.
- **Confirmatory test 2.** Δ_L = d1 − d0(L), with d0(L) = arm L of v5 (same tasks and seeds). Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test; mean score secondary (Monte Carlo, 200,000 flips).
- **Multiplicity.** Holm over the two confirmatory tests (G2 and Step A). G2's p = 0.00033 < 0.025, so Δ_L is tested at α = 0.05.
- **Interpretation.** G3 (approved) decides whether Δ_L is reported as a recursion effect (≥ 5 of 40 tasks with ≥ 1 completed sub-call in ≥ 2 of 4 seeds) or as "availability, not use". MDE caveat: depth-1 noise is unknown; if it equals depth-0 noise the MDE is about 13 points, and a non-significant result means "no effect ≥ the MDE detected".
- **Exploratory (no confirmatory claim).** Δ_P = d1 − d0(P) (note Δ_P − Δ_L = d0(L) − d0(P) = +16.9 points by construction); process measures per depth; sub-call statistics per task and seed; per-subset results (original 20 / new 20 tasks).
- **Data rules (as for option H).** A run counts with its recorded score whatever its status (a run stopped by the 900 s per-task cap counts as recorded); runs not executed (missing or `skipped_budget`) make the task incomplete, are re-run (resume) before the analysis where possible, and remaining incomplete tasks are excluded and reported; the first executed copy of a duplicated run is used.
- **Analysis script** `experiments/rlm-repro/tools/stepa_analysis.py` (sha256 prefix `8f9993b9696bb75b`), written before any run and dry-run on v5 data with arm L as a stand-in for depth 1 (output meaningless by construction; it reproduced G2: +16.9 points, p = 0.000328, and the Holm thresholds).
- **Cost.** About 4.3–5.0 GPU-h (pilot mean 95.5 s per depth-1 run; v3 110.5 s).

**Outcome of Step A (run 2026-10-27, Kaggle version 7; G3 and confirmatory test 2): NOT DETECTED.** Δ_L = d1 − d0(L) = −3.8 points of fully correct answers (d1 38.1, d0(L) 41.9 points; 6 tasks up, 10 down, 24 tied), exact two-sided p = 0.373; Holm: G2 rejected at 0.025, Step A not rejected at 0.05; complete data (160/160 runs, 3.96 GPU-h). **G3 passed** (31 of 40 tasks with ≥ 1 completed sub-call in ≥ 2 of 4 seeds), so Δ_L is read as a recursion effect, and none of at least the MDE was detected (about 13 points if depth-1 noise equals depth-0 noise; depth-1 noise unknown). Not detected ≠ no effect: the exploratory 95% bootstrap interval is [−10.6, +2.5] points. Exploratory Δ_P = +13.1 points (p = 0.010), which mixes recursion with the v5 prompt effect. Setting: Qwen3-4B, 16K, 20,000-character cut, 12-turn cap only. [Src] [results/stepA-depth1.md](../results/stepA-depth1.md)

**Clarification (2026-10-27, after the Step A run; the Step A definition above is unchanged).** Three earlier statements in this file predate the Step A pre-registration of 2026-10-27 and are superseded by it: (1) the Step A cost in §1 (2 sessions, 5.02–5.09 GPU-h; Step A ran in one session, 3.96 GPU-h); (2) "Step A's depth-0 counterpart is arm P of option H" in §1; (3) "Δ (Step A minus arm P of G2 …)" in the G3 criterion. The confirmatory comparison is **Δ_L = d1 − d0(L)**, with d0(L) = arm L of v5; Δ_P = d1 − d0(P) is exploratory. The G3 sub-call threshold governs the reading of **both** Δ_L and Δ_P (recursion effect vs. "availability, not use"). [Src] Step A pre-registration above; `LOG.md`, "Step A pre-registered"

### G4: memory check (truncation part of Gap 1)
- **Criterion.** The truncation part of Gap 1 is **testable** only if both hold: (1) an input length exists at which the realistic cuts 2,000 / 5,000 / 20,000 characters each cut output in **≥ 3 tasks** (the v4 "untested" rule, `LOG.md:275`), estimated from a small depth-0 pilot or from printed-output sizes; and (2) the run fits on T4 ×2 (server starts at the required `--max-model-len`; no context overflow on the RLM path). Otherwise the truncation part is **untestable on current hardware**. [Src] rule; [Syn] application
- **Basis.** At 16K, 2,000 and 5,000 cut in 2 and 0 tasks [Src] `LOG.md:309-310`; a single 131K-token sequence needs 9.0 GiB/GPU of KV cache against 7.44 GiB available, while the RLM path keeps the input in the REPL [Src] `LOG.md:366-368`.
- **Shows / does not show.** It shows feasibility only, no score. Feasible does not mean the effect exists.

**Long-input depth-0 pilot (2026-10-27), pre-registered as EXCLUDED from every analysis; no task scores computed or reported (approved push: project lead).**
- **Lengths [Src]:** OOLONG-synth validation trec_coarse has 50 tasks in 2 context windows at each of 1,024 to 4,194,304 tokens (powers of 2; `experiments/rlm-repro/tools/oolong_val_meta.json`). Chosen: **65,536** (shard `validation-00006-of-00009.parquet`, 379,914,185 bytes) and **131,072** (`validation-00007-of-00009.parquet`, 72,444,811 bytes), revision `81d2f8d9…` pinned; reference sha256 = the LFS sha256 from the HF API at that revision (matched local downloads); mismatch fatal.
- **Design.** Depth 0, arm L with the v5 settings (20,000-character cut, 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, sub-calls blocked), seed 97, 10 tasks per length drawn with `random.Random(20261027).sample` from the sorted ids of that length (`experiments/rlm-repro/tools/oolong_pick_pilot_long.json`); lengths interleaved in the run order; one session, cap 2.5 h. **Later confirmatory runs at these lengths exclude these 20 ids** (40 tasks per length remain).
- **Server.** `--max-model-len 65536` instead of 32,768: 20,000 characters of OOLONG text are about 8,500 tokens (2.35 characters per token on the 16K contexts: 38,528–38,743 characters per 16,384 tokens), so three full-cut outputs plus the root's messages fill the 30,720 prompt tokens left at 32,768 after 2,048 completion tokens; at 65K/131K a depth-0 root can read its 154K/308K-character input only through printed output. 65,536 starts on T4 ×2 (memory check, version 6). Overflow errors (HTTP 400 "maximum context length") are recorded per run, with the prompt tokens of every root call, so the report also counts runs that would have overflowed at 32,768. [Src]/[Syn]
- **Records.** Per turn and block: raw stdout length, formatted length before the cut, length after the cut, whether the cut applied.
- **Report (`experiments/rlm-repro/tools/pilot_long_report.py`, written before the push; no scores):** per length, per-run time (mean, max), turns, timeouts, overflow errors; for each cut c ∈ {2,000, 5,000, 20,000} the number of tasks with ≥ 1 turn whose raw stdout exceeds c (valid up to the first binding turn, because seeded runs are identical until then); **G4 verdict per length** = criterion (1) every cut binds in ≥ 3 tasks and criterion (2) no context overflow.
- **Phase 2 path:** testable and later an effect at a binding length (F) → "Δ changes with the read budget at a binding length": candidate 1 (observation handling) becomes the priority. Untestable → candidate 1 loses its motivation from Gap 1 (it may still be tested as an engineering change).

### STOP RULE (PROPOSED)
**A stop means "Gap 1 not pursued further on current resources". It is not a disconfirmation of Gap 1.** Every part of Gap 1 (prompt, truncation, iteration cap) is recorded with one of two outcomes:
- **not detected:** a G1 test was run and found no effect ≥ its MDE (e.g. G2: "no effect ≥ ~13 points detected");
- **untested:** the part could not be tested (G4 infeasible, or the 15 GPU-h cap reached before its test was run).

Stop Gap 1 and start Phase 2 with C7 guardrails (candidate 2) if **either**:
1. **G2 not detected AND G4 infeasible**; or
2. **cumulative Gap 1 GPU-h since 2026-10-26 exceeds 15 without any detected effect** ("detected effect" = a significant G1 test in G2 or in F/G; Step A's Δ alone does not count, because it is measured at one setting). Counted from 0 GPU-h on 2026-10-26 (no runs since replay R1). [Syn]

Continue to options F/G only if **G4 is feasible and the mentor approves their cost** (unknown at longer inputs [Unv]; at 16K about 2.5 GPU-h for F and 3.5–5 for G, `LOG.md:410-411`). The Phase 1 core of §1 (9.35–10.64 GPU-h) fits under the 15 GPU-h cap; adding F or G at longer inputs is likely to reach it. [Syn]

**After a stop.** Only parts with the outcome **not detected** map to the phase2 conditioning row "No read-budget or prompt effect detected" (drop candidate 1, keep candidates 2–4) [Src] `phase2-improvement-plan.md`. Parts with the outcome **untested** are recorded as untested and do not count as "no effect": for example, if G2 is not detected but the truncation part is untested, the prompt part maps to that row while the truncation part stays open, and candidate 1 is deprioritised for lack of evidence, not dropped as refuted. Robust batching (candidate 3a) is required for any depth-1 work regardless. [Syn]

This resolves the apparent contradiction with [gap1-rationale.md](gap1-rationale.md) §5: that section defines when Gap 1 would be **disconfirmed** (no effect under option H and under a binding truncation change, at both depths), whereas this rule defines when Gap 1 **stops** on current resources; a stop with untested parts is not a disconfirmation. [Syn]

## 3. What these rules cannot settle
- Whether Gap 1 holds for GPT-5 or Qwen3-Coder-480B, or at the papers' settings. [Syn]
- Effects smaller than the MDE (about 13 points at 40 × 4 for depth 0); depth-1 sensitivity is unknown. [Hyp]
- The iteration-cap part at 16K, where the 12-turn cap bound in at most 3 runs per configuration (`LOG.md:426, 480`). [Src]

## 4. Open questions for the mentor
1. Approve the G1 test as the replacement for the v4 rule, and the multiplicity handling: G2 as the single confirmatory test at 16K, G3 and F/G exploratory without correction (or name the correction you prefer). [OQ]
2. Approve the 40 × 4 size and the Phase 1 budget of 9.35–10.64 GPU-h (versus 3.6–5.2 in phase1 §7). [OQ]
3. Approve the G3 threshold (≥ 5 of 40 tasks with completed sub-calls in ≥ 2 of 4 seeds). [OQ]
4. Approve the 15 GPU-h cap in the STOP RULE. [OQ]
5. Is a prompt-only result (G2 detected, G4 infeasible) enough to continue Gap 1, or should it move to Phase 2 as candidate 3? [OQ]
6. How to reframe Gap 1 if G0 finds a pre-emption. [OQ]
