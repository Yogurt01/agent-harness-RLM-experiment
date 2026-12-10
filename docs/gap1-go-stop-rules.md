# Gap 1: go/stop rules (draft)

**Status: DRAFT, not approved; thresholds marked PROPOSED need the mentor's approval before any GPU run.** **Exception: G1 and G2 are APPROVED for option H** (project lead, 2026-10-26; mentor, 2026-10-30: G1's test, the 40 tasks × 4 seeds and Holm accepted, see "Mentor review" below; the rest of G2 not yet reviewed by the mentor); the pre-registration is the commit that adds this line, and no option H run precedes it. G3 is APPROVED since 2026-10-27 (project lead; mentor review pending); G4 and the STOP RULE stay PROPOSED and are to be frozen before Step A. Outcomes recorded (2026-10-27): G2 detected; Step A not detected with G3 passed; arm P' not detected (below); G4 (corrected criterion, after the long-input pilot) testable at 65,536 and 131,072 tokens, with a caveat on the 5,000-character cut (G4 section). Recorded 2026-10-28: H-131K not detected (35 tasks). Recorded 2026-11-01: Step A-131K not detected with G3 passed (below). **APPROVED 2026-11-02 (project lead; design approved by the mentor in the review of Report 03, recorded 2026-11-03), with the amendment of 2026-11-02:** the oracle sub-call experiment (new family "mechanism", below); one Kaggle push approved after the amendment is committed. Recorded 2026-11-02: the oracle test detected (below). **APPROVED 2026-11-02 (project lead; mentor review pending), without changes:** the noisy-oracle dose-response experiment (family "mechanism", below); one Kaggle push approved. Recorded 2026-11-03: the noisy-oracle primary detected, its secondary not detected (below). **APPROVED 2026-11-03 (project lead; mentor review pending), without changes:** the window-replication experiment (new family "window replication", option C with 8 windows, below); one Kaggle push approved. Recorded 2026-11-05: window replication T1 and T2 not detected, G3 passed (below). **APPROVED 2026-11-05 (project lead; mentor review pending), without changes:** the one-feature prompt variants H1 and H2 (new family "attribution", below); one Kaggle push approved. Recorded 2026-11-05: H1/H2 A1 and A2 not detected, determinism check passed (below). **APPROVED 2026-11-06 (project lead; mentor review pending), without changes:** the second-model experiment (Qwen3-8B at 16K; new family "second model", below), pre-registered in commit `2b3c65c`; no Kaggle push approved yet. Recorded 2026-11-06: the second-model pilot (Kaggle version 17, its one approved push) gave STOP by C2, C3 and C8; no main session (below). **APPROVED 2026-11-06 (project lead; mentor review pending), without changes:** the 131K prompt effect on new windows (Qwen3-4B at 131K, depth 0, arms P' and L on 8 new windows; new family "long-input window replication", below), pre-registered in commit `5015be1`; no Kaggle push approved yet. **Recorded 2026-11-09 (the mentor's review of Report 04 (English translation of the mentor's reply, relayed by the project lead; received 2026-11-07; Report 04 is not in this repository [Unv])):** the next step is the 16K findings write-up; the second model only after that draft and under conditions (below, "Second model"); both 131K directions postponed. The push of variant "b131k" approved on 2026-11-06 is postponed, unused; no Kaggle push is approved. **APPROVED 2026-11-10 (project lead):** the second-model redesign (c') (Qwen3-8B at 16K with an enforced task limit; new family "second model (c')", below), pre-registered in commit `fb81372`; to run after the 128K read-budget experiment (mentor, reply received 2026-11-11); no Kaggle push approved yet. Recorded 2026-11-12: its pilot (Kaggle version 18, pushed 2026-11-11 before the 128K experiment on the project lead's decision) gave GO (C1–C8 hold; x = 1 of 5, k = 3, 21.76 GPU-h estimated for the main sessions); no main session is pushed (below). **APPROVED 2026-11-12 (project lead):** the read-budget × depth experiment at 128K (Qwen3-4B at 131,072 tokens; arms L-2k and d1-2k at the 2,000-character cut, with the H-131K and Step A-131K references at 20,000; new family "read budget", below), pre-registered in commit `4aa1f51`; one Kaggle push (`rb-1-of-2`) approved; `rb-2-of-2` needs a separate approval. Recorded 2026-11-13: session 1 (version 19) wrote 97 of 168 rows (one d1-2k run did not end); `rb-2-of-2` is not pushed. **APPROVED 2026-11-13 (project lead):** the amendment "enforced depth-1 limit and data rules after session 1" (sub-call limit 5,400 s at depth 1, start guard 6,000 s, the 239 remaining runs in sessions `rba-1-of-2` and `rba-2-of-2`, cap 40 GPU-h), committed in `7af2d59` before any result of the new arms was read; one Kaggle push (`rba-1-of-2`) approved. Recorded 2026-11-16: the read-budget experiment is complete (versions 19–21; 336 run ids, 40 of 40 tasks); the registered determinism sample failed (14 of 16 identical), so **by the pre-registered rule there is no confirmatory analysis**; the results are descriptive and exploratory only (below; [results/read-budget-128k.md](../results/read-budget-128k.md)). Recorded 2026-11-18: the second-model redesign (c') is complete (main sessions `cp-main-1-of-3` to `cp-main-3-of-3`, Kaggle versions 22–24; 480 of 480 runs); T1 and T2 **not detected** (Holm, nothing rejected), G3 passed (15 tasks), h = 9 of 160 (below; [results/second-model-cprime.md](../results/second-model-cprime.md)).

**Mentor review (recorded 2026-11-03) [Src] project lead.**
- **Earlier feedback (2026-10-30):** 40 tasks × 4 seeds is accepted; the task-level exact paired permutation test (G1) is accepted; Holm is accepted. "Mentor review pending" is replaced below where these items apply (G1, its decision and multiplicity notes, the size and test of G2 and Step A). It stays wherever other parts were not reviewed: G2's other parts, arm P', the R4 rule, G3, Step A's other parts, H-131K, Step A-131K, the noisy oracle, G4 and the STOP RULE.
- **Review of Report 03:** the oracle design (the oracle sub-call experiment below, with its amendment) is approved. As the next robustness step the mentor chose **"add more context windows"** over "add a second model". The date of that review was not stated, and Report 03 itself is not in this repository [Unv]. A data inventory and an options proposal (not pre-registered) are in [results/window-inventory.md](../results/window-inventory.md).
- **Not covered:** the noisy-oracle experiment (APPROVED by the project lead; mentor review pending).

Written 2026-10-26. Labels: [Src] source with locator, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified. Locators: [LOG.md](../experiments/rlm-repro/LOG.md), [phase1-evidence-plan.md](phase1-evidence-plan.md), [phase2-improvement-plan.md](phase2-improvement-plan.md), [gap1-rationale.md](gap1-rationale.md), [roadmap.md](roadmap.md), [results/power-mde-16k.md](../results/power-mde-16k.md).

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). They are never evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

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
- **Update (2026-11-05):** both unresolved entries were read in full by the project lead and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026); no pre-emption; the G0 outcome (continue) is unchanged ([reading-list.md](reading-list.md), [open-issues.md](open-issues.md) §8). [Src] project lead
- **Criterion.** The search (Google Scholar; papers citing arXiv:2512.24601; queries in [research-gap.md](research-gap.md) §8) finds a study that varies the root's read budget (truncation length, iteration cap or depth-0 prompt) together with recursion depth and reports the effect on Δ = depth 1 − depth 0.
- **Pre-emption found:** stop Gap 1 as framed; the mentor decides whether and how to reframe (e.g. replication on small open models, or a different knob). No GPU run until then.
- **Partial overlap found:** a study re-runs RLM at depth 0 and depth 1 without varying the setup, or varies a read-budget setting at one depth only. Continue, and cite the overlapping study in the Gap 1 documents ([research-gap.md](research-gap.md), [gap1-rationale.md](gap1-rationale.md), [reading-list.md](reading-list.md)). [Syn]
- **No pre-emption found:** record "no pre-emption found in the sources searched" (with the search date and queries) and continue. This is not a novelty claim. [Syn]
- **Shows / does not show.** It shows only what the searched sources contain; it cannot show that the question is new. **Phase 2 path:** none directly; a pre-emption may move effort to Phase 2 earlier (mentor decision).

### G1: statistical test for every Gap 1 comparison
- **APPROVED for option H (project lead, 2026-10-26; the task-level exact paired permutation test accepted by the mentor, 2026-10-30); PROPOSED for other comparisons:** exact paired sign-flip permutation test on seed-averaged per-task differences, two-sided α = 0.05, **fully correct as the primary outcome**; mean score secondary (it adds no information at depth 0 because failures score ≈ 0, and its Monte Carlo test was slightly less conservative). [Src] `results/power-mde-16k.md`
- **Permutation unit (clarification, 2026-11-02; checked in code, no change).** The unit of every confirmatory test is the **task**: the 4 seeds are first summed (= averaged) per task and arm, and the null distribution flips the sign of each task's difference once (2^n sign patterns over the n tasks with a non-zero difference); the 160 runs are never treated as independent observations. Code: `h_analysis.py` (`fc` per task, `D = [fc[(t, treat)] - fc[(t, control)] for t in complete]`, `exact_signflip_p(D)`) and `stepa_analysis.py` (`compare`: `D` per task, `exact_p(D)`; `mc_p` on the per-task `E`), which `pclean_analysis.py`, `h131k_analysis.py` and `stepa131k_analysis.py` call through `sa.compare` and `sa.mc_p`. [Src]
- **Why.** Under the v4 rule the MDE at 20 × 2 is 32.1 points and cannot fall below about 25 points at any size; the exact permutation test reaches 13.0 points at 40 × 4 with false-positive rates of 0.014–0.048 in simulation. [Src] `results/power-mde-16k.md`
- **Decision (2026-10-26).** For option H this test **replaces** the v4 rule (phase1 §4a/4b) and the option H rule of `LOG.md:541` (approved by the project lead; accepted by the mentor, 2026-10-30). For any other comparison the replacement stays PROPOSED. [Src] decision of the project lead
- **Multiplicity:** G2 is the **single confirmatory test** of Gap 1 at 16K (APPROVED). PROPOSED: G3 and any F/G tests are reported as **exploratory**, without a multiplicity correction, unless the mentor prefers a correction. [Syn] **Update (2026-10-27, approved by the project lead; Holm accepted by the mentor, 2026-10-30):** Step A's Δ_L = d1 − d0(L) is a second confirmatory test; Holm over the two (G2, Step A) applies (see the Step A pre-registration under G3). F/G tests stay exploratory (PROPOSED).

### G2: option H (depth 0, prompt P vs. L, 40 tasks × 4 seeds) — APPROVED, pre-registered 2026-10-26
**Pre-registration (fixed before any option H run; mentor, 2026-10-30: 40 tasks × 4 seeds and the test accepted; the rest not yet reviewed).**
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

**Step A pre-registration — APPROVED (project lead, 2026-10-27; mentor, 2026-10-30: 40 tasks × 4 seeds, the test and Holm accepted; the rest not yet reviewed); fixed before any Step A run.**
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
**Correction (2026-10-27, made after seeing the long-input pilot data; the criterion text above is kept as written).** Criterion (1) above wrongly lists the 20,000-character cut among the cuts that must bind. Under the v4 rule it adapts (`experiments/rlm-repro/LOG.md:271-275`), 20,000 characters is the **reference arm**: each compared cut L is set against the 20,000 runs, and only a compared cut is "untested" if it cut output in fewer than 3 tasks. Corrected criterion (1): an input length exists at which **each compared cut (2,000 and 5,000 characters) cuts output in ≥ 3 tasks**. This is a correction of a specification error: the 20,000-character reference was carried into the list of compared cuts when the criterion was drafted. It is not a change made to fit the data, although it is made after the pilot was seen. [Src]/[Syn]

**G4 outcome (re-stated 2026-10-27 under the corrected criterion).** Pilot (version 9; arm L, seed 97, 10 tasks per length): the 2,000- and 5,000-character cuts bind in **9/10 and 4/10 tasks at 65,536 tokens** and **8/10 and 5/10 at 131,072 tokens** (raw stdout above the cut in ≥ 1 turn); no context overflow at either length. **The truncation part is testable at both lengths.** The ≥ 3-task threshold applies to the confirmatory experiment itself (as in v4, a compared cut that binds in fewer than 3 tasks there is reported as untested). Further counts: an 8,192-character cut (Prime Intellect's default) would bind in 2/10 tasks at 65,536 and 1/10 at 131,072; the 20,000 reference binds in 1/10 and 0/10. [Src] [results/pilot-long.md](../results/pilot-long.md)

**Caveat on the binding counts [Src]/[Syn]:** several binding turns printed exactly the first 2,000 or 5,000 characters of the context (raw stdout 2,001 or 5,001 characters), so the cut removes only about 2 characters. Counting only turns where a cut removes more than 10 characters of stdout, 2,000 binds in 4/10 (65,536) and 6/10 (131,072) tasks, and 5,000 in **2/10 at both lengths**, below the threshold of 3. Whether the 5,000-character cut is substantively testable is therefore open [OQ]; the confirmatory experiment can settle it with the same count. **Update (2026-10-28):** at 131K the H-131K data (35 tasks) settle it for that length: 5,000 removes more than 10 characters in 4 (P') and 11 (L) tasks (see the H-131K outcome below).

- **Phase 2 path:** testable and later an effect at a binding length (F) → "Δ changes with the read budget at a binding length": candidate 1 (observation handling) becomes the priority. Untestable → candidate 1 loses its motivation from Gap 1 (it may still be tested as an engineering change).

### Option H at 131K (H-131K) and depth-1 pilot at 131K — APPROVED, pre-registered 2026-10-27 (project lead; mentor review pending)
**Pre-registration (fixed before any H-131K run).**
- **Confirmatory family "long input"**, separate from the 16K family (G2, Step A, P' − P); Holm over the tests of this family. It holds one test now, **H-131K**; a Step A-131K test (d1 − L at 131K) is to be added to the family **before it runs**.
- **Design.** Depth 0, Qwen3-4B-Instruct-2507, arms **P'** (`Pc`) and **L**, at 131,072 tokens: the **40 trec_coarse 131K validation tasks not used in the long-input pilot** (all 50 minus the 10 pilot ids; none held out; `experiments/rlm-repro/tools/oolong_pick_h131k.json`, 22 and 18 tasks in the two windows), seeds 1–4 (320 runs; per task and seed P' and L back to back). All v5 settings (20,000-character cut, 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, sub-calls blocked) **except `--max-model-len 65536`** (as in the long-input pilot). Shard `validation-00007-of-00009.parquet`, revision `81d2f8d9…`, sha256 checked (fatal on mismatch).
- **Test H-131K.** L − P': per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test; mean score secondary (Monte Carlo, 200,000 flips). With one test in the family, H-131K is tested at α = 0.05.
- **Readings.** Detected (L > P') → the depth-0 prompt effect replicates at the papers' OOLONG length. Not detected → no effect ≥ the MDE detected at 131K. The MDE is **model-based**: about 13 points at 40 × 4 **if the noise is as at 16K** ([results/power-mde-16k.md](../results/power-mde-16k.md)); the base rate at 131K is unknown.
- **Exploratory (no confirmatory claim).** Process measures per arm; raw stdout lengths per arm (largest per run; runs and tasks above 2,000 / 5,000 / 8,192 / 20,000 characters); base rates per arm (fully correct per seed and seed-averaged, mean score).
- **Data rules** as for option H and Step A: a run counts with its recorded score whatever its status; runs not executed (missing or `skipped_budget`) make the task incomplete; incomplete tasks are excluded and reported; the first copy of a duplicated run id is used.
- **Analysis script** `experiments/rlm-repro/tools/h131k_analysis.py` (sha256 prefix `89f986757634fbbb`; reuses `stepa_analysis.py` without modifying it), written before any run; dry run on v5 at 16K with arm P as a stand-in for P' (meaningless by construction) reproduced G2: +16.9 points, p = 0.000328, Holm over the one-test family at 0.05.

**Depth-1 pilot at 131K, in the same session after H-131K, pre-registered as EXCLUDED from every analysis; no task scores computed or reported.** Depth 1, library prompt, all patches (R5 `Connection: close`, R6 batch splitting, R8 seeds and counts, R4 traceback filter) and sub-call error recording on; the 10 long-input pilot tasks at 131,072 tokens; seed 96; `--max-model-len 65536`; output folder `pilot_d1_131k/`. Report (`experiments/rlm-repro/tools/pilot_d1_131k_report.py`, sha256 prefix `bdf6ed65f6366e35`, reads no scores) **only**: per-run time (mean, max); sub-calls attempted, completed, failed with their error records; timeouts; context overflows; ran out of turns. Purpose: cost and failure modes for a later Step A-131K.

**Session.** One Kaggle session, cap 8 h (`--timeout 28800`); phase 1 (H-131K) starts with 1.5 h kept free for phase 2 (the pilot), which gets whatever time is left. Runner sha256 prefix `caac362ea7d05c1d`.

**Note on the H-131K data rule and confirmatory status (2026-10-28; the text above is kept as written).** The H-131K block says the data rules are "as for option H and Step A", but its own wording lists only "runs not executed … make the task incomplete; incomplete tasks are excluded and reported" and omits the re-run step that option H and Step A had ("re-run (resume) before the analysis where possible"). The rule was therefore ambiguous. Version 10 left 33 runs unexecuted (4 tasks never started, 1 task missing one run), and the analysis was run on the 35 complete tasks **before any re-run**, following the block's literal wording. **The CONFIRMATORY H-131K result is that 35-task analysis: L − P' = +10.0 points, exact p = 0.105, not detected** (Holm over the "long input" family). Any 40-task result obtained after re-running the skipped runs is a **SENSITIVITY analysis (exploratory)** and cannot replace it, because a decision to re-run would otherwise depend on the observed p. [Src] `experiments/rlm-repro/LOG.md`, "H-131K and depth-1 pilot at 131K = Kaggle version 10"; [results/h131k.md](../results/h131k.md)

**Outcome of H-131K (version 10, 2026-10-27/28): NOT DETECTED** on 35 tasks × 4 seeds: P' 17.1, L 27.1 points (seed-averaged); 13 tasks up, 6 down, 16 tied; mean score +10.0, p = 0.103. Reading (pre-registered): no depth-0 prompt effect ≥ the MDE detected at 131K; the MDE is model-based (~13 points at 40 × 4 if the noise is as at 16K), the test had 35 tasks, and the tasks differ from the 16K tasks. **G4 at 131K on these 35 tasks (exploratory; cuts that remove more than 10 characters of stdout in ≥ 1 turn):** 2,000 binds in 10 (P') and 24 (L) tasks, 5,000 in 4 and 11, both ≥ 3: the truncation part is testable at 131K for both cuts in both arms, which settles the open question left by the pilot's caveat for this length. Depth-1 pilot at 131K (excluded, no scores): 10/10 runs ok, 93.0 s mean / 367.1 s max, 193 sub-calls attempted = completed, 0 failed, 0 timeouts, 0 overflows, 2 ran out of turns.

### Step A at 131K (Step A-131K) and H-131K fill-in runs — APPROVED, pre-registered 2026-10-28 (project lead; mentor review pending)
**Pre-registration (fixed before any Step A-131K or fill-in run).** One Kaggle session (version 11), two phases.
- **Phase 1, fill-in runs.** The 33 H-131K runs that version 10 recorded as `skipped_budget` (16 P', 17 L; 4 tasks × 8 runs + 1 L run; ids in `experiments/rlm-repro/tools/h131k_fillin_runs.json`), same settings as H-131K; output folder `h131k_fillin/`. Used (i) as part of the **L control of Step A-131K** and (ii) for the **40-task H-131K sensitivity analysis (exploratory)**: `tools/h131k_analysis.py` unchanged on the concatenation of the version-10 and fill-in `results.jsonl` (version-10 rows first). The confirmatory H-131K result stays the 35-task analysis (p = 0.105).
- **Phase 2, Step A-131K.** Depth 1, library prompt (= arm L's system prompt and metadata message), all patches (R5, R6, R8, R4 filter) and sub-call error recording on, `--max-model-len 65536`; the same 40 H-131K tasks, seeds 1–4 (160 runs); scored.
- **Test Step A-131K.** Δ_L = d1 − d0(L), d0(L) = arm L of H-131K plus the fill-in runs; per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test; mean score secondary (Monte Carlo, 200,000 flips).
- **Multiplicity.** Holm over the "long input" family {H-131K (p = 0.105, fixed), Step A-131K}. If p(Step A-131K) < 0.105 it ranks first and is tested at 0.05/2 = **0.025**; otherwise H-131K ranks first, is not rejected at 0.025, and the procedure stops. **Step A-131K is detected only if p < 0.025 (rank 1); otherwise nothing is rejected.**
- **Interpretation (G3 applies).** Δ_L is read as a recursion effect only if ≥ 5 of the 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds; otherwise as "availability, not use". MDE caveat as for Step A: depth-1 noise is unknown; ~13 points at 40 × 4 if it equals 16K depth-0 noise.
- **Data rule (unambiguous).** Runs not executed are re-run in the next session **before any Step A-131K analysis**; the analysis runs **once**, on complete data or after that single re-run; tasks still incomplete then are excluded and reported. **The Step A-131K analysis is not run on partial data** (the script refuses incomplete data unless `--after-rerun` is given). A run counts with its recorded score whatever its status; the first executed copy of a run id is used.
- **Exploratory.** Δ_P' = d1 − d0(P'); process measures (d0 P', d0 L, d1); sub-call statistics and error records; raw-stdout binding counts (cuts of 2,000 / 5,000 / 8,192 / 20,000 that remove more than 10 characters in ≥ 1 turn).
- **Analysis script** `experiments/rlm-repro/tools/stepa131k_analysis.py` (sha256 prefix `3afe7dca32283c19`; reuses `stepa_analysis.py` without modifying it), written before any run. Dry run with H-131K arm P' as a stand-in for depth 1 (meaningless by construction): without `--after-rerun` it refused (5 incomplete tasks, 16 / 17 / 16 runs missing); with it, 35 tasks, −10.0 points, p = 0.104832 (= H-131K by construction), Holm ranks applied, binding counts equal to `h131k_exploratory.py`.
- **Session budget (measured times × 1.3).** Phase 1: 16 × 68.7 s + 17 × 84.5 s = 2,536 s → 3,297 s; phase 2: 160 × 93 s (depth-1 pilot mean; max 367 s) = 14,880 s → 19,344 s. The worker starts no run within 1,020 s (900 s task cap + 120 s) of a phase deadline, so phase 1 starts with 20,400 s kept free for phase 2. Cap 26,100 s = 7.25 h (`--timeout 26100`), within the 11.38 GPU-h left this week. Runner sha256 prefix `efe35d197d12da7f`.

**Outcome of version 11 (2026-10-28) [Src].** Phase 1 complete (33/33 `ok`; H-131K 40-task sensitivity, exploratory: L − P' = +10.0, exact p = 0.098, not detected; the confirmatory H-131K result stays p = 0.105). Phase 2 incomplete: 78 of 160 runs executed, 82 `skipped_budget` (19 of 40 tasks complete); per executed run 301.0 s mean against the 93 s assumed. By the data rule no Step A-131K analysis was run. [results/stepA131k-partial.md](../results/stepA131k-partial.md); `LOG.md`, "Fill-in runs and Step A-131K = Kaggle version 11".

### Step A-131K re-run session — the single pre-registered re-run; prepared 2026-10-28, push pending the project lead's approval after the quota reset of 2026-10-31
**Pre-registration (fixed before the re-run; no change to the Step A-131K test, its Holm family, G3 or the data rule above).**
- **Runs.** Exactly the 82 Step A-131K runs that version 11 did not execute: t20 seeds 3–4 and t21–t40 seeds 1–4 (anonymous indices over the 40 pre-registered tasks, by sorted id); ids only in `experiments/rlm-repro/tools/stepa131k_rerun_runs.json`, embedded in the runner as `RERUN_RUNS_STEPA131K` and passed with `--only-run-ids`. Order as in version 11 (task-major, seeds 1–4 within a task), so a cut leaves at most one task partly run.
- **Settings identical to version 11, phase 2.** Same runner logic (sha256 prefix `48ca82431fd9f229`; version 11 ran `efe35d197d12da7f`; the diff changes only the phase list, the session cap and the start guard), depth 1, library prompt, all patches (R5, R6, R8, R4 filter) and sub-call error recording, 20,000-character cut, 12 iterations, root `max_tokens` 2048, sub-call `max_tokens` 1024, the same soft 900 s task timeout (checked only between iterations, `LOG.md:150`), temperature 0.7 / top_p 0.8 / top_k 20, server `--max-model-len 65536`, same vLLM and client locks, model revision `cdbee75…` and dataset revision `81d2f8d9…` pinned, shard sha256 check fatal. Output downloaded to `outputs/stepA131k_rerun/`.
- **Session cap and start guard.** One session, `--timeout 41400` (11.5 h, below Kaggle's 12 h limit; `KAGGLE_BUDGET_S 41400`). No run starts within **4,500 s** of the worker deadline: the worst run observed in version 11 (3,879 s) plus a margin of about 600 s, rounded up (versions 1–11 used 900 + 120 = 1,020 s). The worker deadline is 300 s before the cap (saving), so runs may start until about 36,400 s after setup.
- **Analysis (after the re-run; once).** `tools/stepa131k_analysis.py` unchanged (sha256 prefix `3afe7dca32283c19`), with `--after-rerun`, d0 = the version-10 and fill-in rows, d1 = the version-11 rows followed by the re-run rows in one file (the script reads one d1 file; the version-11 `skipped_budget` rows are ignored and the first executed copy of a run id is used):
  `cat outputs/stepA131k/results.jsonl outputs/stepA131k_rerun/results.jsonl > <scratch>/stepA131k_d1.jsonl && python -I tools/stepa131k_analysis.py --d0 outputs/h131k/results.jsonl,outputs/h131k_fillin/results.jsonl --d1 <scratch>/stepA131k_d1.jsonl --after-rerun`.
  Tasks still incomplete after this session are excluded and reported; there is no second re-run. Dry run of this command with H-131K arm P' as a stand-in for d1 (`--d1-depth 0 --d1-arm Pc`; meaningless by construction): 40 tasks complete, 0 runs missing, 0 duplicates, Holm ranks applied.
- **Cost estimate from version 11's measured distribution (78 runs: mean 301.0 s, median 160.0 s, 90th percentile 594.3 s, max 3,879.0 s) [Hyp].** Expected: 82 × 301.0 s = 24,685 s = 6.86 h, plus setup (about 220 s) and saving, **about 7.0 GPU-h**. Pessimistic, every run at the 90th percentile: 82 × 594.3 s = 48,733 s = 13.5 h, above the cap; at that pace about 62 of the 82 runs would start before the guard, the session would use the full **11.5 GPU-h**, and about 20 runs (5 tasks) would stay missing and be excluded under the data rule. Resampling the 78 times (82 draws, 100,000 repetitions, seed 20261028; assumes the remaining tasks behave like t01–t20, which is unknown [Unv]): total 24,257 / 31,005 / 33,129 / 37,321 s at the 50th / 90th / 95th / 99th percentile; all 82 runs start in 98.7% of repetitions. Quota after the reset: 30 GPU-h. STOP RULE criterion 2 does not apply (G2 detected); Gap 1 GPU-h since 2026-10-26: 25.60, at most 37.1 after this session.
- **Mock dry run** (the bootstrap's own worker command, tasks t20–t22, mock server, local shard 00007): 10/10 runs `ok`, exactly the re-run ids of those tasks in list order, depth 1, seeds 1–4, scored, system prompt sha256 prefix `64ba1c0e5543f4f4`, `Connection: close`, 1,550 sub-calls attempted = completed, shard hash matched; start guard: deadline 4,400 s away → 2/2 runs skipped, 4,600 s away → 2/2 executed; the analysis on the partial mock data refused (exit 2).

**Amendment of 2026-10-28: up to two re-run sessions (project lead; made before any re-run and before any Step A-131K result was computed; the text above is kept as written and is superseded only where this note says so).**
- **Sessions.** The re-run may use up to **two consecutive sessions, both before the single analysis**. Session 1 is the session above (the 82 ids). Session 2 takes place only if session 1 leaves runs unexecuted, and runs **only the ids of the 82 that session 1 did not execute** (status `skipped_budget`, or no row), in list order, with **identical settings**: same runner logic, cap `--timeout 41400` and 4,500 s start guard. The runner diff from session 1 to session 2 changes only `RERUN_SESSION` (1 → 2) and the embedded list `RERUN2_RUNS_STEPA131K`. Both are written by `experiments/rlm-repro/tools/stepa131k_rerun2_prepare.py --write`, which reads only the `run_id` and `status` fields of session 1's `results.jsonl`. The ids are embedded because mounting session 1's output in session 2 (`kernel_sources`, self-attachment) was never verified [Src] `LOG.md:837`. Session 2's output is downloaded to `outputs/stepA131k_rerun2/`. Session 1's output is downloaded before session 2 is pushed. Each push needs the project lead's approval. The session-1 runner has sha256 prefix `669227371d28618f` and replaces `48ca82431fd9f229`; its diff adds only the switch, the empty list, two import-time checks and the fields `rerun_session` and `phase_runs` in `env.json`, so run logic and settings are unchanged.
- **Budget.** The total re-run budget is **at most 23 GPU-h** (two sessions capped at 11.5 h each). This would bring Gap 1 GPU-h since 2026-10-26 to at most 48.6 (25.60 + 23). STOP RULE criterion 2 still does not apply (G2 detected).
- **Analysis (once).** The analysis runs **on complete data** if session 1 executes all 82 runs. Otherwise it runs **after session 2**, and tasks still incomplete then are excluded and reported. There is no third session. This replaces "the single re-run" and "there is no second re-run" above. The command is the one above with session 2's rows appended to d1 (version-11 rows first): `cat outputs/stepA131k/results.jsonl outputs/stepA131k_rerun/results.jsonl outputs/stepA131k_rerun2/results.jsonl > <scratch>/stepA131k_d1.jsonl` (the last file only if session 2 ran), then `tools/stepa131k_analysis.py` with `--after-rerun`, unchanged (sha256 prefix `3afe7dca32283c19`). The script's docstring still says "that single re-run"; the flag now means "the re-run step of the data rule is finished", and this note governs.
- **Unchanged.** The Step A-131K test, the Holm family {H-131K p = 0.105 fixed, Step A-131K} with α = 0.025 at rank 1, G3, the 82 ids, the settings and the exclusion clause of the data rule.
- **Reason.** Version 11's timings, not its scores (wall seconds of the 78 executed runs), were resampled: 82 draws per repetition, 100,000 repetitions, seed 20261028, start window 41,400 − 219.4 (setup) − 300 (saving) − 4,500 (guard) = 36,380.6 s. In **1.3%** of repetitions (1,305) one 11.5 h session leaves runs unexecuted. With a second session, 0 of 100,000 do. This rests on the **untested assumption that t21–t40 behave like t01–t20** [Unv]. When session 2 was needed, it had a median of 5 runs left (max 37), with run time totals of 1,155 s median, 4,589 s at the 90th percentile and 14,953 s max. In the pessimistic case of the cost estimate above (every run at the 90th percentile), about 20 runs remain after session 1; session 2 would take 20 × 594.3 = 11,886 s, about 3.4 GPU-h with setup, for a re-run total of about 14.9 GPU-h. The expected cost stays about 7.0 GPU-h (one session). [Hyp]
- **What has been seen [Src]** `LOG.md`, "Second Step A-131K re-run session allowed". No Step A-131K result has been computed: not Δ_L, not its p and not any aggregate of the depth-1 scores. One log excerpt shown during the version-11 completeness check included the per-run score field of the 5 `TimeoutExceededError` runs (5 of the 78 executed runs). Those fields were not tabulated, aggregated or used, and this amendment depends only on run times.
- **Mock test** (on a copy of the runner, tasks t20–t22, mock server, local shard 00007). Session 1, with the deadline 4,512 s away, executed 2 runs and recorded 8 `skipped_budget`. The prepare tool listed 80 ids (the 82 minus the 2 executed, in order). The prepared runner differed only in `RERUN_SESSION` and the list, and kept all other phase keys. Session 2 executed exactly the 8 remaining ids of these tasks (8/8 `ok`, 0 overlap with session 1, depth 1, system prompt sha256 prefix `64ba1c0e5543f4f4`, `Connection: close`). The two sessions together cover all 10 listed ids of these tasks. On the concatenated mock d1 the analysis counted 150 runs missing (= 160 − 10) and refused. Refusals were checked as well: a second `--write` was refused, the version-11 rows were refused (78 ids outside the list, exit 2), and a runner with `RERUN_SESSION = 2` and an empty list failed at import.

**Outcome of Step A-131K (versions 11 and 12; analysis run once on 2026-11-01): NOT DETECTED [Src].** Re-run session 1 (Kaggle version 12, 6.01 GPU-h) executed all 82 listed runs (76 `ok`, 6 timeouts), so there was no session 2 and the analysis ran on complete data (40 of 40 tasks, 0 runs missing, 0 duplicates; `tools/stepa131k_analysis.py` unchanged, `--after-rerun`). Δ_L = d1 − d0(L) = **+5.6 points** of fully correct answers (d1 34.4, d0(L) 28.8, d0(P') 18.8 points, seed-averaged; 9 tasks up, 5 down, 26 tied), exact two-sided p = **0.222**; mean score +5.7, p = 0.145. **Holm over the "long input" family:** H-131K (p = 0.105) ranks first and is not rejected at 0.025, which stops the procedure; Step A-131K (rank 2, α 0.05) is not rejected; **nothing is rejected.** **G3 passed** (37 of 40 tasks with ≥ 1 completed sub-call in ≥ 2 of 4 seeds), so Δ_L is read as a recursion effect, and none of at least the MDE was detected (about 13 points if depth-1 noise equals 16K depth-0 noise; unverified at 131K). Not detected ≠ no effect. Exploratory (outside the family): Δ_P' = +15.6 points (p = 0.022), which combines the depth-0 prompt difference (L − P' +10.0) with depth; the sensitivity analysis without the one run with the two new sub-call error types changes no number; by window, Δ_L is +6.8 and +4.2 points. The two new error types come from the root model's own code (a list of lists passed as prompts), with the library's `get_last_usage` bug (known since 2026-10-27) replacing the error text in one call; no well-formed sub-call was lost. Setting: Qwen3-4B, 131,072 tokens, 20,000-character cut, 12-turn cap, 65,536-token server window only. [results/stepA131k.md](../results/stepA131k.md); `LOG.md`, "Step A-131K re-run session 1 = Kaggle version 12 … and the Step A-131K analysis", "Step A-131K follow-up: error cause, sensitivity, records".
- **Budget and STOP RULE [Src]/[Syn]:** the re-run used 6.01 of the at most 23 GPU-h allowed. Gap 1 GPU-h since 2026-10-26: 25.60 + 6.01 = **31.61**. STOP RULE criterion 2 still does not apply, because G2 was detected. The STOP RULE stays PROPOSED; whether Gap 1 continues (options F/G, truncation × depth) is the project lead's and the mentor's decision.

### Oracle sub-call experiment (family "mechanism") — APPROVED 2026-11-02 with the amendment below (project lead; design approved by the mentor in the review of Report 03, recorded 2026-11-03); proposed earlier the same day
**Status.** Proposed by the agent on the project lead's request; **not approved**. No Kaggle push before the project lead has reviewed this text and approved the push; the mentor's review is pending as for the other tests. The commit that adds this section is the pre-registration time; no oracle run precedes it. **This test is chosen after Step A's results and after the exploratory mechanism analyses were seen** ([results/mechanism-analysis.md](../results/mechanism-analysis.md): single-question sub-calls at depth 1 were labelled correctly in 72.0% of parsable replies at 16K). The comparison is fixed before any oracle data exist, but its motivation is post hoc. [Src]

**Question.** At 16K, depth 1 did not beat the prompt-matched depth 0 (Step A: Δ_L = −3.8 points, not detected). Is that because the sub-model's labels are wrong too often, or because of how the root splits the task and aggregates the replies? The oracle answers single-question sub-calls with the gold label and leaves everything else unchanged. [Syn]

**Design (identical to Step A except one runtime change).**
- **Same as Step A [Src]** (Step A pre-registration under G3; `LOG.md`, "Step A pre-registered"): Qwen3-4B-Instruct-2507 at revision `cdbee75…`, depth 1, the library prompt (system prompt and metadata message of arm L), sub-calls served by the same model, all patches (R5 `Connection: close`, R6 batch splitting into chunks of ≤ 20, R8 seeds and sub-call counts, R4 traceback filter) and the sub-call error recording. The same 40 option-H tasks, seeds 1–4 (160 runs), 20,000-character cut, 12 iterations, root `max_tokens` 2048, sub-call `max_tokens` 1024, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20. Server `--max-model-len 32768` as in Step A. Same vLLM and client locks. Dataset revision `81d2f8d9…` pinned; shard sha256 check fatal. One Kaggle session, cap 7 h (`--timeout 25200`, `KAGGLE_BUDGET_S 25200`), default start guard (no run starts within 900 + 120 s of the deadline). Output downloaded to `outputs/oracle/`.
- **Runner differences from Step A's runner other than the oracle (checked by diff against `fa666e03954c5f10`, 2026-11-02):** recording only. These are the sub-call error records, the per-turn stdout records, per-length shard selection (16,384 → the same shard 00003), the phase list and the start-guard flag (not set). The two other patches are switched off at depth 1 (`root_call_log` and `metadata_without_subcall_sentence`) and leave the library untouched there. [Src] `LOG.md` runner entries since 2026-10-27
- **The one runtime change: oracle sub-calls.** Every sub-call (`llm_query`, `llm_query_batched`; `rlm_query*` fall back to these at depth 1) is checked before it is sent.
  - **Detection rule** (that of `tools/strategy_analysis.py`, `q_index` / `questions_in`): the task's context questions are the distinct texts after "|| Instance:" on the lines of `context_window_text` that contain it, stripped, with at least 20 characters. A prompt (a message list is read as its contents joined by newlines) contains a question if the question occurs in it as an exact substring.
  - **Answer.** A prompt with **exactly one** context question is answered with that line's label from `context_window_text_with_labels`, as a plain label string, without calling the sub-model. A question with two different labels in the task has no gold label: its sub-call goes to the sub-model and is counted (`oracle_no_gold`; 0 such questions in the 40 tasks).
  - **Other prompts.** Every other prompt goes to the sub-model as usual. Within a batch, only the non-oracle prompts are sent (split into chunks of ≤ 20), and results keep the input order. "Completed-or-attempted" is covered: the oracle answers before any request, so a sub-call that would have failed is answered as well.
  - **Logging.** Per run: `subcalls_oracle` and `subcalls_oracle_no_gold` (counts; `attempted = oracle + completed + failed`). Never prompt text or labels. Oracle replies do not reach the library's handler, so they are not in the trajectories' `rlm_calls`. They do appear in the trajectories wherever the root's code stores or prints them; trajectories are git-ignored and never committed.
  - **Run labels.** Run ids carry the suffix `_oracle` and rows have `arm = "oracle"`.
- **Runner** `experiments/rlm-repro/kernel/run_rlm.py`, sha256 prefix `6841cdd0a024267f` (replaces `669227371d28618f`, the version-12 state). `PHASES` = one phase with `oracle: True`; the switch is off unless the phase sets it (`--oracle` worker flag).

**Confirmatory test (new family "mechanism").** d1_oracle − d1, with d1 = Step A (Kaggle version 7, same tasks and seeds). Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test with the task as the unit (G1); α = 0.05; mean score secondary (Monte Carlo, 200,000 flips). **Multiplicity:** Holm within the family "mechanism", which currently has this one test (α = 0.05); tests added to the family later are pre-registered before their data exist and Holm then runs over all of them. The family is separate from the 16K family (G2, Step A, P' − P) and the "long input" family.

**Oracle-use condition (analogue of G3; added to the request by the agent, for the project lead's review).** The result is read as being about sub-model accuracy only if **≥ 5 of the 40 tasks have ≥ 1 oracle-answered sub-call in ≥ 2 of 4 seeds**. Otherwise it is reported as "oracle rarely used", with no mechanism reading. In Step A, 18 tasks had ≥ 1 completed single-question sub-call in ≥ 2 of 4 seeds (29 in any seed; 51 of 160 runs). The oracle arm may differ, since the root's later code can change once it sees correct labels. [Src] `tools/oracle_analysis.py` on Step A

**Pre-registered readings (oracle-use condition met).**
- **Detected increase** → the sub-model's single-question label accuracy limits recursion's contribution on this task (Qwen3-4B, 16K, this read budget).
- **Not detected** → no effect ≥ the MDE was detected (about 13 points at 40 × 4 if depth-1 noise equals 16K depth-0 noise; unverified). The limit then lies in the root's decomposition and aggregation rather than in single-question label accuracy, at ≥ ~13 points. Not detected ≠ no effect.
- **Detected decrease** → not anticipated; reported as such, with no mechanism reading beyond "correct single-question labels did not help this root".

**Scope.** The oracle covers only single-question sub-calls. About a third of Step A's runs used them (51 of 160). Sub-calls over chunks of questions, the whole context or no context question are untouched, and a question that a sub-call prompt paraphrases or truncates is not detected. The result is therefore an **upper-bound analysis of one sub-call type, not a method**: a deployed system has no gold labels. [Syn]

**Exploratory (no confirmatory claim).** d1_oracle − d0(L) (v5 arm L: recursion with perfect single-question labels vs. the prompt-matched depth 0); the share of sub-calls, runs and tasks touched by the oracle; fully correct among oracle runs with and without oracle replies, and among Step A runs with and without completed single-question sub-calls (51 runs, 31.4%; 109 runs, 41.3%); process measures (turns, time, sub-calls, failures) per arm.

**Data rules (as for Step A and Step A-131K).** A run counts with its recorded score whatever its status; the first executed copy of a run id is used. Runs not executed (missing or `skipped_budget`) are re-run in **one** further session before the analysis, which needs the project lead's approval for that push. The analysis runs **once**, on complete data or after that re-run (`--after-rerun`); without the flag the script refuses incomplete data. Tasks still incomplete then are excluded and reported. The control (Step A) is complete (160/160).

**Analysis script** `experiments/rlm-repro/tools/oracle_analysis.py` (sha256 prefix `3c10ee4b08b908e8`; reuses `stepa_analysis.py`, unchanged at `8f9993b9696bb75b`), written before any oracle run. Command after the run: `python -I tools/oracle_analysis.py --stepa outputs/stepA/results.jsonl --oracle outputs/oracle/results.jsonl --v5 outputs/v5/results.jsonl --shard16k <shard 00003>`. Dry runs (output meaningless by construction):
- (i) v5 arm L as a stand-in for the oracle arm: 40 tasks, +3.8 points, 10 up / 6 down / 24 tied, exact p = 0.373169, mean score p = 0.4229, which mirrors Step A by construction; Holm α 0.05; oracle-use condition not met (0 tasks).
- (ii) the 8-run mock output: refused (152 runs missing, exit 2); with `--after-rerun`, 2 complete tasks, oracle-use condition not met.

**Checks before any GPU run [Src].**
- `tools/test_oracle.py`: 17/17 pass. Routing on synthetic text: one question → label without a sub-model call; two questions, no question or no gold → sub-model; a mixed batch of 50 keeps the order and sends only its 25 non-oracle prompts, as chunks of 20 + 5; an all-oracle batch makes no request; without the oracle every prompt goes on unchanged, empty batch included; records hold counts only. Equivalence on all 12,360 completed Step A sub-calls: the runner's rule and `strategy_analysis.py` agree on every one (10,476 single-question sub-calls with gold, 0 disagreements).
- `tools/test_subcall_errors.py` and `tools/test_r4_filter.py`: 13/13 each.
- **Mock dry run.** The bootstrap's own worker command for the phase, tasks t01–t02 × seeds 1–4, `tools/mock_openai.py` with `MOCK_SCRIPT=oracle MOCK_ECHO=1`, local shard 00003; checked with `tools/oracle_mock_check.py`, 7/7 pass:
  - 8/8 runs `ok`, arm `oracle`, 51 sub-calls each; 276 of 408 answered by the oracle (33 or 36 per run), 132 sent to the sub-model, 0 without gold;
  - all 400 context-prompt replies correct: the gold label for oracle prompts, the sub-model's reply otherwise, in input order;
  - the mock server received exactly the non-oracle sub-calls (132, plus 408 from a control run without `--oracle`);
  - the control run behaved as before (51 of 51 to the sub-model, no oracle fields);
  - **leak check:** outside the trajectories, every label name occurs exactly as often as in the control run (the mock's fixed final answer only), and no context question occurs (`results.jsonl`, `worker.log`, `data_versions.json`, the worker's stdout, the mock request log). The trajectories hold the 276 oracle replies in the REPL variables, as expected.

**Cost (measured times) [Src]/[Hyp].**
- **Step A (Kaggle version 7)** [Src]: 160 runs, run times sum 14,024.6 s (mean 87.7 s, median 47.6 s, 90th percentile 190.6 s, max 884.9 s), setup 219.2 s, session 14,251.5 s = **3.96 GPU-h**. The 51 runs with single-question sub-calls averaged 101.7 s (the others 81.1 s).
- **Expected about 4.0 GPU-h** [Hyp]: the oracle can only remove sub-model time, but the root's behaviour after correct labels is unknown.
- **Resampling** [Hyp]: Step A's 160 run times, 100,000 repetitions, seed 20261102. The total is 13,962 / 15,811 / 16,380 / 17,482 s at the 50th / 90th / 95th / 99th percentile (max 21,266 s), so about 5.0 GPU-h at the 99th percentile with setup and saving. All 160 runs start within the 7 h cap's start window (23,661 s) in 100% of repetitions.
- **Pessimistic** [Hyp]: every run at the 90th percentile gives 30,496 s, above the window; about 124 runs would start, and the rest would go to the re-run session.
- **Session cap 7 h = at most 7.0 GPU-h.** Quota: 6.01 of 30 GPU-h used in the week ending 2026-11-07 as of 2026-11-01 (`HANDOFF.md` §4; not re-checked). Gap 1 GPU-h since 2026-10-26: 31.61, at most 38.61 after this session. STOP RULE criterion 2 does not apply (G2 detected).

**Amendment of 2026-11-02 and approval (project lead; the oracle design approved by the mentor in the review of Report 03, recorded 2026-11-03). Made before any oracle run and before any oracle data exist; the text above is kept as written and is superseded only where this note says so.**
- **Approval.** The design, test, family, oracle-use condition, data rules and cost above are APPROVED by the project lead (2026-11-02), with the changes below. One Kaggle push is approved after this amendment is committed; a re-run session under the data rule needs separate approval.
- **(a) Reading "not detected" (replaces the bullet above).** No overall effect ≥ the MDE detected. Only about a third of runs can be affected (51 of 160 in Step A), and the rest are expected to run almost unchanged under fixed seeds, so the effect is diluted. This does not rule out a sub-model bottleneck in the affected runs. [Src] project lead. Support for "almost unchanged": in the analysis dry run, 99 of 160 Step A root trajectories were identical to those of v5 arm L, which has the same prompt and seeds but runs in another session with sub-calls blocked. [Src] `tools/oracle_analysis.py` dry run (i)
- **(b) Pre-registered SECONDARY analysis.** The same test (d1_oracle − d1, exact two-sided paired sign-flip on per-task seed-averaged fully correct; mean score secondary) restricted to the **18 tasks** that had ≥ 1 completed single-question sub-call in ≥ 2 of 4 seeds in Step A. The list was fixed now from Step A data with the runner's detection rule and saved as ids only: `experiments/rlm-repro/tools/oracle_secondary_tasks.json`, sha256 prefix `55e53a744968724c`. It is reported with Holm over {confirmatory, secondary}, i.e. the smaller p at 0.025 and the other at 0.05 if the first is rejected. **It is not part of the family's confirmatory decision**, which stays the confirmatory test at α = 0.05. Readings as for the confirmatory test, restricted to the tasks where the oracle can act.
- **(c) Limitation.** The oracle changes the **reply format** as well as accuracy: it returns a bare label, while the sub-model's replies to single-question sub-calls in Step A had a median of 32 characters (10th / 90th percentile 6 / 561; 10,476 sub-calls; [Src] dry run (i)). An effect, or its absence, may therefore partly reflect how the root's code parses replies, not only their correctness. [Hyp]
- **(c) New exploratory measures** (no confirmatory claim; implemented in `tools/oracle_analysis.py`):
  - the **determinism check**: the share of oracle runs identical to the Step A run of the same task and seed, at the results level (same final response, iterations, attempted sub-calls and score) and at the trajectory level (every root response identical), overall and for runs with / without oracle replies;
  - where measurable, **root code that does not use sub-call replies**, per arm: among runs whose code calls a sub-call function, the share in which no reply is ever referenced. A reply counts as used if a sub-call result is nested in another expression, or if a name derived from sub-call results (binding rules of `tools/strategy_analysis.py`) is read later, except as the receiver of `append` / `extend`. This is a heuristic lower bound. The REPL discards a bare last expression (`exec`), so a bare `llm_query(...)` statement is never seen by the root. Dry run (i): 7 of 87 Step A runs with sub-calls in code; 3 of 3 checked by hand (masked code) call sub-calls only as bare statements and never read the result.
  - the reply length above.
- **Analysis script updated before the run:** `experiments/rlm-repro/tools/oracle_analysis.py`, sha256 prefix `511d81fc13d45e27` (replaces `3c10ee4b08b908e8`); `stepa_analysis.py` unchanged (`8f9993b9696bb75b`). Dry runs re-run:
  - (i) v5 arm L as a stand-in: confirmatory +3.8, p = 0.373169, as before; secondary on 18 tasks +4.2 points, 5 up / 4 down / 9 tied, p = 0.671875, Holm α 0.05 (confirmatory at 0.025, not rejected); determinism 92 / 160 results-identical, 99 / 160 trajectory-identical; replies never referenced 7 / 87.
  - (ii) the mock output: refused (exit 2).
  These dry-run numbers are meaningless as results by construction.

**Outcome of the oracle sub-call experiment (Kaggle version 13, 2026-11-02; analysis run once): DETECTED [Src].** Version 13 (runner `6841cdd0a024267f`, 3.25 GPU-h) executed 160 / 160 runs (all `ok`, 0 `skipped_budget`), so the analysis ran on complete data and no re-run session was needed. `tools/oracle_analysis.py` unchanged (`511d81fc13d45e27`), output `experiments/rlm-repro/outputs/oracle_analysis.txt`. **Confirmatory:** d1_oracle − d1 = **+12.5 points** of fully correct answers (d1_oracle 50.6, d1 38.1, seed-averaged; 15 tasks up, 0 down, 25 tied), exact two-sided p = **6.1e-05**; mean score +12.4, p = 1.5e-05; **Holm in "mechanism" (one test, α 0.05): rejected.** **Secondary** (18 listed tasks, all complete): +23.6 points (26.4 → 50.0), 12 / 0 / 6, p = 0.000488; Holm over {confirmatory, secondary}: both rejected (confirmatory at 0.025, secondary at 0.05); not part of the family's decision. **Oracle-use condition met** (18 tasks), so the pre-registered reading applies: *the sub-model's single-question label accuracy limits recursion's contribution on this task* (Qwen3-4B, 16K, this read budget), qualified by limitation (c): the oracle also changes the reply format, so accuracy and format are not separated. Exploratory: 10,846 of 12,764 sub-calls answered by the oracle, in 51 of 160 runs (29 tasks); the 109 runs without oracle replies are identical to Step A (results and trajectories); fully correct in the 51 touched task-seed pairs 31.4% (Step A) → 70.6%; d1_oracle − d0(L) +8.8 points (p = 0.011, uncorrected); replies never referenced 7 of 87 runs in both arms. The result is an upper bound for one sub-call type, not a method; its motivation is post hoc. [results/oracle.md](../results/oracle.md); `LOG.md`, "Oracle sub-call experiment run (version 13) and analysed".
- **Budget [Src]/[Syn]:** 3.25 GPU-h (cap 7.0). Gap 1 GPU-h since 2026-10-26: 31.61 + 3.25 = **34.86**; project total 39.75. STOP RULE criterion 2 still does not apply (G2 detected).

### Noisy-oracle dose-response experiment (family "mechanism") — APPROVED 2026-11-02 without changes (project lead; mentor review pending); proposed earlier the same day
**Status.** Proposed by the agent on the project lead's request; **not approved**. No Kaggle push before the project lead has reviewed this text and approved the push; the mentor's review is pending as for the other tests. The commit that adds this section is the pre-registration time; no noisy-oracle run precedes it. **This test is chosen after the oracle result was seen** (d1_oracle − d1 = +12.5 points, detected; above), to separate the two explanations that the oracle's limitation (c) leaves open. Its comparisons are fixed before any noisy-oracle data exist, but its motivation is post hoc. [Src]

**Question.** The oracle changed two things at once: the accuracy of single-question replies (to 100%) and their format (a bare label instead of free text with a median of 32 characters). Does accuracy alone explain the oracle effect? The noisy oracle keeps the bare-label format and lowers the accuracy to about the sub-model's. [Syn]

**Design (identical to version 13 except the oracle's answer).**
- **Same as version 13 [Src]:** runner logic, model, depth 1, library prompt, all patches and error recording, the 40 option-H tasks × seeds 1–4, 20,000-character cut, 12 turns, root and sub-call `max_tokens`, sampling settings, `--max-model-len 32768`, vLLM and client locks, pinned revisions, fatal shard check, default start guard (900 + 120 s); the oracle's detection rule (exactly one context question with a gold label).
- **The change: noisy answers.** For a prompt the oracle would answer, the reply is the gold label with probability **q** and otherwise a **wrong label**, always as a bare label string, without calling the sub-model. Two conditions: **q = 0.73** (about the sub-model's measured accuracy at 16K: 72.0% of parsable single-question replies, per-run median 73.0%; [results/mechanism-analysis.md](../results/mechanism-analysis.md)) and **q = 0.90**. q = 1 is the version-13 oracle run.
- **Deterministic draws.** Two numbers u1, u2 in [0, 1) come from sha256 of (task id, seed, question text): the reply is correct if u1 < q; otherwise u2 picks the wrong label. A repeated question therefore gets the same answer within a run (9,252 distinct task-seed-question triples among Step A's 10,476 single-question sub-calls), and because the draws do not depend on q, the questions answered correctly at q = 0.73 are a subset of those at q = 0.90, with the same wrong label where both are wrong (common random numbers across conditions).
- **Wrong labels: empirical confusion pattern (robust).** The rule was fixed before the counts were computed (`experiments/rlm-repro/tools/noisy_prepare.py` docstring): Step A's completed single-question sub-calls with gold whose reply parses to a label (`strategy_analysis.parse_label`) give (gold, parsed) pairs; the pattern counts as robust if, for every gold label, the wrong parsed replies number ≥ 30, come from ≥ 5 runs and no run contributes more than 50%; then the wrong label for gold label i is drawn with probability proportional to (count(i, j) + 1) over j ≠ i, otherwise uniformly from the other labels. **Result: robust** (10,476 sub-calls, 9,992 parsed, 72.0% correct; every gold label has 140–825 wrong replies from 21–44 runs, largest single-run share 0.486), so the **empirical, add-one-smoothed pattern** is used. Weights by label index only (positions in the sorted label set of the shard's trec_coarse rows; no label names): `experiments/rlm-repro/tools/noisy_confusion.json` (sha256 prefix `8c07e9fcf8e8c058`), embedded in the runner as `NOISY_CONFUSION`. The runner rebuilds the label set from the shard at run time (6 labels, checked equal).
- **The sub-model's errors are structured; the noisy oracle mimics this only partly.** The sub-model's accuracy differs by gold label (51.6% to 91.8% of parsed replies), 4.6% of its replies name no unique label, and its wrong labels are concentrated in a few confusions. The noisy oracle uses the same q for every gold label and the empirical wrong-label rows. Accuracy is therefore only **roughly matched** at q = 0.73. [Src] `tools/noisy_prepare.py` output; [Syn]
- **Logging.** Per run, counts only: `subcalls_oracle` (all oracle-answered), `subcalls_oracle_wrong`, `subcalls_oracle_no_gold`, and `oracle_q`; arm and run-id suffix `noisy073` / `noisy090`. Never prompt text or labels. As in version 13, the trajectories hold the replies wherever the root's code stores or prints them; they are git-ignored.

**Runs (cost-saving rule).** Per condition, only **61 runs** are executed: the **51 Step A runs** with ≥ 1 completed single-question sub-call with gold ("affected"; the same 51 task-seed pairs the oracle touched in version 13) and a **determinism sample of 10** of the other 109 runs, drawn with `random.Random(20261102).sample` from their sorted (task, seed) list. Ids: `experiments/rlm-repro/tools/noisy_runs.json` (sha256 prefix `38a0c17f20f9ff6d`), embedded as `NOISY_RUNS_AFFECTED` and `NOISY_RUNS_SAMPLE`. Every other run of a noisy arm is **the Step A row of the same task and seed (reused)**. Rationale: under fixed seeds a run that never sends a single-question sub-call never meets the oracle, and in version 13 all 109 such runs were identical to Step A at the results and trajectory levels. [Src] `results/oracle.md`
- **Determinism rule.** Reuse is allowed only if **every** sampled run of **both** conditions is identical to its Step A run at the results level (final response, iterations, attempted sub-calls, score) **and** at the trajectory level (every root response), and has 0 oracle-answered sub-calls. A sampled run that is missing after the re-run step counts as failing. **If any sampled run fails, all 160 runs of both conditions are run**: the remaining 99 per condition in a further session, which needs the project lead's approval for that push, and the analysis then uses only noisy rows (`--full`, no reuse). The script refuses to analyse with reuse when the check fails (exit 3).

**Runner** `experiments/rlm-repro/kernel/run_rlm.py`, sha256 prefix `d388b16940b522c2` (replaces `6841cdd0a024267f`, the version-13 state). New: class `NoisyOracle` (wraps the task's `OracleTable`), `oracle_label_set`, worker flag `--oracle-q` (phase key `oracle_q`; 1 = version 13), records `oracle_wrong`, `env.json` `phase_oracle_q`. The q = 1 path is unchanged (diff checked; `tools/test_oracle.py` 17/17). `PHASES`: phase 1 = q 0.73 (output `noisy073/`, keeps 7,200 s free for phase 2), phase 2 = q 0.90 (output `noisy090/`); each with `--only-run-ids` = its 61 suffixed ids, run in task order. Cap **5 h** (`KAGGLE_BUDGET_S 18000`, push with `--timeout 18000`). Output downloaded to `outputs/noisy/`. Version 13's phase is kept as a comment.

**Primary test (family "mechanism").** **oracle − noisy073**, i.e. d1_oracle (version 13, q = 1) minus the q = 0.73 arm, same format. Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test with the task as the unit (G1); mean score secondary (Monte Carlo, 200,000 flips). **Multiplicity:** Holm over the family {oracle test (p = 6.1e-05, recomputed from the two files and cross-checked against the record), noisy primary}. Because the oracle p is very small, the noisy primary is in practice rejected if and only if p < 0.05 (at 0.05 in rank 2, or at 0.025 in rank 1 if its p is below 6.1e-05).

**Secondary test (not part of the family's decision).** **noisy073 − d1** (Step A): the effect of the bare-label format at roughly matched accuracy. Reported with Holm over {primary, secondary}. Because the sub-model's errors are structured (above), a difference may also reflect *which* questions are wrong, not only the format. [Syn]

**Use condition (as for the oracle).** The results are read only if ≥ 5 of the 40 tasks have ≥ 1 oracle-answered sub-call in ≥ 2 of 4 seeds in the q = 0.73 arm; otherwise "noisy oracle rarely used", with no reading.

**Pre-registered readings (use condition met).**
- Primary **detected increase** (oracle > noisy073) → label accuracy matters at a fixed bare-label format: lowering accuracy from 1 to about the sub-model's level removes a detectable part of the oracle effect.
- Primary **not detected** → no difference ≥ the MDE between perfect and sub-model-level accuracy at a fixed format. Only the affected runs can differ (51 of 160), so the effect is diluted; accuracy alone is not shown to explain the oracle effect. Read together with the secondary.
- Primary **detected decrease** → not anticipated; reported as such.
- Secondary **detected increase** (noisy073 > d1) → the bare-label format helps at roughly matched accuracy (format effect, with the caveat above); **not detected** → no format effect ≥ the MDE detected; **detected decrease** → bare labels at q = 0.73 do worse than the sub-model's own replies.
- MDE caveat as for the oracle (about 13 points at 40 × 4 if depth-1 noise equals 16K depth-0 noise; unverified). Not detected ≠ no effect.

**Exploratory (no confirmatory claim).** The **dose-response curve**: fully correct of Step A (sub-model), q = 0.73, q = 0.90 and q = 1, over all 40 tasks, over the 18 tasks of `tools/oracle_secondary_tasks.json`, and over the 51 affected runs; pairwise exact tests noisy090 − noisy073, oracle − noisy090 and noisy090 − d1 (uncorrected); the primary and secondary comparisons on the 18 tasks; the realised share of wrong oracle replies per condition; oracle use; determinism details (sampled and affected runs against Step A); process measures per arm.

**Data rules (as for the oracle).** A run counts with its recorded score whatever its status; the first executed copy of a run id is used. Listed runs not executed (missing or `skipped_budget`) are re-run in **one** further session before the analysis, which needs the project lead's approval; the analysis then uses `--after-rerun`. Without it the script refuses incomplete data (exit 2). The analysis runs **once**. Tasks still incomplete are excluded and reported.

**Analysis script** `experiments/rlm-repro/tools/noisy_analysis.py` (sha256 prefix `211b7b1cf4660af5`; reuses `stepa_analysis.py`, `8f9993b9696bb75b`, and `oracle_analysis.py`, `511d81fc13d45e27`, both unchanged), written before any noisy-oracle run. Command after the run: `python -I tools/noisy_analysis.py --stepa outputs/stepA/results.jsonl --oracle outputs/oracle/results.jsonl --noisy073 outputs/noisy/noisy073/results.jsonl --noisy090 outputs/noisy/noisy090/results.jsonl`. Dry runs (meaningless as results by construction):
- (i) stand-ins q = 0.73 := Step A and q = 0.90 := version 13: determinism check passed (10 / 10 per condition), 99 rows reused; primary +12.5 points, p = 6.1e-05 (= the oracle test by construction), Holm: both family tests rejected (oracle at 0.025, primary at 0.05); secondary 0.0, p = 1.0; use condition not met (0 tasks; Step A has no oracle replies), so no reading; the recomputed oracle p matches the record.
- (ii) determinism failure (a copy of the Step A rows without trajectories as q = 0.73): refused, exit 3. With v5 arm L as a stand-in the 10 sampled runs passed (they equal Step A), which fits the 99 / 160 identity noted in amendment (a).
- (iii) the mock output: refused (57 listed runs missing per condition, exit 2); with `--after-rerun`, refused by the determinism check (the mock's sampled run receives oracle replies), exit 3.

**Checks before any GPU run [Src].**
- `tools/test_noisy_oracle.py` (sha256 prefix `d87049a0b3231dfe`): 18/18 pass. Synthetic text (3,000 questions):
  - answers are fixed per (task, question, seed) across repeated calls, message lists and new instances, and change with seed or task;
  - nesting holds; the correct share is 0.738 at q = 0.73 and 0.902 at q = 0.90; a wrong label never equals the gold label;
  - wrong labels follow `NOISY_CONFUSION` (maximum total variation 0.035 at q = 0.01);
  - prompts with no or two questions, or without gold, are not answered; bad q or weights are refused;
  - through `instrument_subcalls`, answered prompts never reach the sub-model, batches keep their order and split 20 + 5, and records hold counts only; the q = 1 path has no `oracle_wrong`.
  Constants match the two JSON files; the phases, worker commands and cap are as above. On all 12,360 completed Step A sub-calls the noisy oracle answers exactly when the q = 1 oracle does, with the gold label when right; correct share over the 9,252 distinct task-seed-question triples 0.732 (q = 0.73) and 0.903 (q = 0.90).
- `tools/test_oracle.py` 17/17, `tools/test_subcall_errors.py` 13/13 and `tools/test_r4_filter.py` 13/13 still pass.
- **Mock dry run.** The bootstrap's own worker commands for both phases, tasks t01–t03 (4 listed runs per phase: 3 affected, 1 sampled), `tools/mock_openai.py` with `MOCK_SCRIPT=oracle MOCK_ECHO=1`, local shard 00003, and a control run without `--oracle` on the same Step A ids; checked with `tools/noisy_mock_check.py` (new, sha256 prefix `7e72fe128f83894f`), 9/9 pass:
  - each phase executed exactly its 4 listed ids; 8/8 runs `ok`, arms `noisy073` / `noisy090`, `oracle_q` recorded;
  - per-run counts equal the recomputed ones: 276 of 408 sub-calls answered by the noisy oracle, 58 of them wrong (44 of 138 = 31.9% at q = 0.73, 14 of 138 = 10.1% at q = 0.90), 0 without gold;
  - 400/400 replies as expected (noisy label or sub-model echo, input order kept); correct sets nested across the two conditions;
  - the mock server received exactly the 132 non-oracle sub-calls plus 204 from the control;
  - **leak check:** label-name counts outside the trajectories equal the control's in both phases; no context question there, in the worker stdout or in the mock request log.

**Cost (measured times) [Src]/[Hyp].**
- **Measured [Src]:** the 51 affected runs took 5,186.4 s in Step A (mean 101.7 s, median 63.4 s, max 343.2 s) and 2,745.4 s in version 13 (mean 53.8 s, max 175.8 s; the oracle skips the sub-model); the 10 sampled runs took 419.8 s in Step A (mean 42.0 s, max 92.6 s). Version 13 setup: 301.4 s.
- **Expected [Hyp]:** per condition between oracle-like (3,165 s) and Step A-like (5,606 s) run time; the noisy oracle also skips the sub-model, but wrong labels may lengthen runs.
- **Resampling [Hyp]:** per condition, 51 draws from the 102 measured affected times (Step A and version 13) plus the 10 sampled Step A times; both phases with the 7,200 s reserve, the 1,020 s start guard and the 5 h cap; 100,000 repetitions, seed 20261102. Session (setup + runs): 9,045 / 10,024 / 10,868 / 12,822 s at the 50th / 90th / 99th percentile / max; all 122 runs start in 100% of repetitions. **About 2.6 GPU-h expected, 3.1 at the 99th percentile** (with 300 s for saving).
- **Pessimistic [Hyp]:** every affected run at the pooled 90th percentile (169.3 s) gives 18,410 s, above the cap; some phase-2 runs would then be skipped and go to the re-run step.
- **Cap 5 h = at most 5.0 GPU-h.** Quota: 9.26 of 30 GPU-h used in the week ending 2026-11-07 (`kaggle quota`, 2026-11-02), 20.74 left. Gap 1 GPU-h since 2026-10-26: 34.86, at most 39.86 after this session. STOP RULE criterion 2 does not apply (G2 detected).

**Limits.** As for the oracle (one model, 16K, one read budget, 2 context windows, single-question sub-calls only, upper bound, not a method), plus: the dose-response has four points; the noisy oracle's errors match the sub-model's wrong-label pattern but not its per-label accuracy or its unparsable replies; and the reused rows assume the determinism that the sample checks. [Syn]

**Approval of 2026-11-02 (project lead; mentor review pending).** The design, wrong-label rule, run list, determinism rule, primary and secondary tests, use condition, readings, data rules, analysis script and cost above are APPROVED **without changes**; the text above is kept as written (its status paragraph describes the state before approval). One Kaggle push with the runner `d388b16940b522c2` and `--timeout 18000` is approved. The pre-registration time stays commit `3a11432`, which added this section; no noisy-oracle run precedes it. A re-run session (missing listed runs) or a full 160-run session (failed determinism check) needs separate approval. [Src] project lead

**Outcome of the noisy-oracle experiment (Kaggle version 14, 2026-11-02/03; analysis run once): primary DETECTED, secondary NOT DETECTED [Src].** Version 14 (runner `d388b16940b522c2`, 1.91 GPU-h) executed 61 / 61 listed runs per condition (all `ok`, 0 `skipped_budget`), so no re-run session was needed. **Determinism check passed** (10 / 10 sampled runs per condition identical to Step A at the results and trajectory level, without oracle replies), so the 99 unlisted runs per condition reuse the Step A rows and no full 160-run session is needed. `tools/noisy_analysis.py` unchanged (`211b7b1cf4660af5`), output `experiments/rlm-repro/outputs/noisy_analysis.txt`. **Primary:** oracle − noisy073 = **+8.8 points** of fully correct answers (oracle 50.6, noisy073 41.9, seed-averaged; 12 tasks up, 0 down, 28 tied), exact two-sided p = **0.000488**; mean score +9.1, p = 0.000135; **Holm in "mechanism" over {oracle test (p 6.1e-05, recomputed and equal to the record), noisy primary}: both rejected.** **Secondary** (not part of the family's decision): noisy073 − d1 = +3.8 points (d1 38.1), 9 / 4 / 27, p = 0.213135; Holm over {primary, secondary}: not rejected. **Use condition** met (18 tasks). Delivered wrong share 27.1% (q 0.73) and 9.8% (q 0.90). Pre-registered readings: label accuracy matters at a fixed bare-label format (primary); no format effect ≥ the MDE detected at roughly matched accuracy (secondary). Exploratory: dose-response 38.1 / 41.9 / 43.1 / 50.6 points (d1 / 0.73 / 0.90 / 1); oracle − noisy090 +7.5, p = 0.0059. Post hoc checks (EXPLORATORY, `tools/noisy_exploratory.py`): the same shape with mean score, and the steepest step between 0.90 and 1 for NUMERIC and COMPARISON tasks. Details and limits (independent simulated vs. structured real errors; upper bound; post hoc motivation; Qwen3-4B, 16K, 2 context windows): [results/noisy-oracle.md](../results/noisy-oracle.md).
- **Budget [Src]/[Syn]:** 1.91 GPU-h (cap 5.0). Gap 1 GPU-h since 2026-10-26: 34.86 + 1.91 = **36.77**; project total 41.66. STOP RULE criterion 2 still does not apply (G2 detected).

### Window replication (family "window replication") — APPROVED 2026-11-03 without changes (project lead; mentor review pending); proposed earlier the same day
**Status.** Proposed by the agent on the project lead's request; **not approved**. The project lead chose option C of [results/window-inventory.md](../results/window-inventory.md) with 8 windows (other datasets at 16K), after the mentor chose "add more context windows" (review of Report 03, "Mentor review" above) [Src] project lead, 2026-11-03. No Kaggle push before the project lead has reviewed this text and approved the push; the mentor's review is pending. The commit that adds this section is the pre-registration time; no window-replication run precedes it. The two contrasts are those of G2 and Step A, whose 16K results are known; the purpose is to test whether they hold on other context windows, so the expected directions are known in advance. [Src]

**Question.** At 16K, Phase 1 rests on 2 trec_coarse context windows: L − P = +16.9 points (G2, detected) and d1 − L = −3.8 points (Step A, not detected). Do the two contrasts hold on 8 new context windows of 4 other OOLONG-synth datasets at the same length? [Syn]

**Task selection (rule fixed before the draw).** The rule is in the docstring of `experiments/rlm-repro/tools/window_pick.py` (sha256 prefix `f570a7dc37ff56b6`, recorded before the draw and unchanged after it). Inputs: the metadata of `tools/oolong_inventory.json` and the metadata columns of the local, sha256-checked shards.
- **Eligibility.** Context length 16,384 tokens. Eligible answer types: COMPARISON, LABEL, NUMERIC, USER (DATE and MONTH_YEAR are excluded because the scorer's handling of them is unverified). A dataset is eligible iff it has exactly 2 windows at 16K, neither used by an earlier task set, each with ≥ 5 eligible tasks. **Eligible: 9 datasets** (agnews, app_reviews, formality, imdb, metaphors, multinli, negation, spam, yahoo). trec_coarse is not eligible, because both its 16K windows are used. Eligible tasks per window: 23–25 of 25.
- **Draw.** `random.Random(20261103)`: 4 datasets with `rng.sample(sorted eligible, 4)`. Then, with the same RNG, for each drawn dataset in name order and each window in id order: `rng.sample(sorted eligible ids, 5)`. **Drawn: app_reviews, formality, yahoo, negation** (draw order), all in the **test split**, 2 windows each (ids 90012/90013, 60012/60013, 50012/50013, 40012/40013), 5 tasks per window = **40 tasks**. Ids only: `experiments/rlm-repro/tools/window_pick.json` (sha256 prefix `6340a30eee3f1c7f`).
- **Answer types of the 40 tasks:** COMPARISON 14, LABEL 9, NUMERIC 11, USER 6 (trec_coarse h40: 21, 4, 12, 3). Per window:

| Window | COMPARISON | LABEL | NUMERIC | USER |
|---|---|---|---|---|
| app_reviews 90012 | 0 | 3 | 2 | 0 |
| app_reviews 90013 | 1 | 2 | 2 | 0 |
| formality 60012 | 1 | 1 | 1 | 2 |
| formality 60013 | 1 | 0 | 3 | 1 |
| negation 40012 | 2 | 0 | 1 | 2 |
| negation 40013 | 0 | 2 | 2 | 1 |
| yahoo 50012 | 5 | 0 | 0 | 0 |
| yahoo 50013 | 4 | 1 | 0 | 0 |

- **Run order.** Round robin over the 8 windows (position 1 of every window, then position 2, …), so a budget cut leaves the windows balanced.

**Design (as option H and Step A except the data).**
- **Same as v5 and Step A [Src]:** Qwen3-4B-Instruct-2507 at revision `cdbee75…`. Arms: **P** (depth 0, paper App. C (2) prompt as in v5, `orchestrator=False`, sub-calls blocked), **L** (depth 0, library prompt with the orchestrator addendum, sub-calls blocked) and **d1** (depth 1, library prompt, sub-calls served by the same model, all patches: R5 `Connection: close`, R6 batch splitting into chunks of ≤ 20, R8 seeds and sub-call counts, R4 traceback filter, sub-call error recording). Seeds 1–4: 40 tasks × 4 seeds × 3 arms = **480 runs**, scored. 20,000-character cut, 12 iterations, root `max_tokens` 2048, sub-call `max_tokens` 1024, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, `--max-model-len 32768`. Same vLLM and client locks. Dataset revision `81d2f8d9…` pinned; shard sha256 check fatal. Per task and seed the three arms run back to back (P, L, d1), in task-major order.
- **Different from 16K, by design:** the datasets (4 labelling tasks with 2 or 10 labels, instead of trec_coarse with 6), the split (test instead of validation), 204–337 instances per window (trec_coarse 16K: 388), the answer-type mix (above) and the root prompt's instruction (below). Each of these may change base rates and effects; this experiment cannot separate them. [Syn]
- **Root-prompt instruction.** The upstream instruction (`training/environments/oolong/oolong/env.py:82-88`) names trec_coarse's 6 categories and calls the lines "general-knowledge questions", which is wrong for the other datasets. Tasks of other datasets therefore get a dataset-neutral counterpart with the same structure (`_INSTANCE_INSTRUCTION` in the runner): the context holds a short task description and one instance per line, with a date, a User ID and an instance per line, and each label is one of the categories named in the description. Checked by counts: every line of the 8 windows has these fields, and each window's 4-line header names every label of its dataset. trec_coarse tasks keep the upstream text. The instruction is identical across the three arms, so it does not enter L − P or d1 − L by construction, but it differs from the 16K runs. [Src] `tools/test_wrep_runner.py`; [Syn]

**Runner** `experiments/rlm-repro/kernel/run_rlm.py`, sha256 prefix **`b306e293f7301e47`** (replaces `d388b16940b522c2`, the version-14 state). Changes:
- Shards keyed by (split, dataset, length): `OOLONG_GROUP_SHARDS`, reference LFS sha256 of every shard in `OOLONG_SHARD_SHA256S` (4 new test shards, from the inventory). A mismatch stays fatal. A new fatal check requires each loaded row to have its group's dataset and length. The trec_coarse groups are unchanged.
- Task set `wrep40` (`OOLONG_IDS_WREP`, `WREP_DATASETS`, `TASK_GROUPS`) and the root-prompt instruction above.
- **Per-dataset label sets** (`oracle_label_set(path, dataset)`), built at load time in memory. Only their sizes are written (`data_versions.json`: app_reviews 2, formality 2, negation 2, yahoo 10). They serve a later oracle arm and the sub-call accuracy below. **No oracle arm runs now**; `NOISY_CONFUSION` fits only trec_coarse's 6 labels and is refused for other label sets.
- `PHASES`: one phase, output `wrep/`, depths 0 and 1, arms P and L, seeds 1–4, task set `wrep40`, default start guard (900 + 120 s). Cap **11.5 h** (`KAGGLE_BUDGET_S 41400`, push with `--timeout 41400`). Output downloaded to `outputs/wrep/` (rows in `outputs/wrep/wrep/results.jsonl`, git-ignored). Version 14's phases are kept as a comment.

**Checks before any GPU run [Src].**
- `tools/test_wrep_runner.py` (new, sha256 prefix `fe6af39225b10c03`): **all pass**.
  - **Constants:** the task set equals the draw; groups, shards and sha256 equal the inventory; trec_coarse groups unchanged; phase, worker command and cap as above.
  - **Loading** (local shards): 40 tasks in order; 4 shard hashes matched; the neutral instruction on every root prompt; label-set sizes as above; every label named in each window's header; 200–337 OracleTable questions with gold per task. The 40 h40 tasks load identically with the version-14 runner (context, root prompt, datapoint, oracle table and label set).
  - **Scorer** on the 40 tasks (synthetic replies built from gold values in memory):
    - every gold value parses, and the bare gold value and "Answer: gold" score 1;
    - NUMERIC ±1 scores 0.75 and +2 scores 0.5625;
    - COMPARISON: the other phrases score 0. 3 of the 14 COMPARISON golds are the two-word forms "more common" / "less common" of a RELATIVE_FREQ question (absent in trec_coarse h40); they score 1 with or without "than", and the other forms score 0;
    - USER: 0 of 556 other user ids of the windows score 1;
    - **LABEL: in 1 of the 9 tasks a wrong label scores 1**, because one label name of that dataset is a substring of the other and the upstream scorer accepts the gold value anywhere in the output. The confirmatory analysis keeps the upstream scorer unchanged, as at 16K. Both arms of each contrast are exposed equally, but that task's scores are inflated. An exploratory sensitivity analysis drops such tasks (below).
- `tools/test_oracle.py` 17/17, `tools/test_subcall_errors.py` 13/13 and `tools/test_r4_filter.py` 13/13 pass. `tools/test_noisy_oracle.py`: 15/18; the 3 failures are its checks of version 14's session constants (phases, worker commands, 5 h cap), which no longer apply.

**Confirmatory tests (family "window replication").** **T1 = L − P** and **T2 = d1 − L**, on the same 40 tasks and seeds. Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test with the **task** as the unit (G1); mean score secondary (Monte Carlo, 200,000 flips, RNG seed 20261026). **Holm over {T1, T2}:** the smaller p is tested at 0.025, the other at 0.05 only if the first is rejected. The family is separate from the 16K family (G2, Step A, P' − P), "long input" and "mechanism".

**Pre-registered secondary (not part of the family's decision).**
- **Window level:** the same two contrasts with the **window** as the unit: per window, the mean over its complete tasks of the seed-averaged fully-correct difference. Exact two-sided sign-flip test over the 8 window means (256 patterns; the smallest possible p is 2/256 = 0.0078, so p < 0.025 needs nearly all windows to agree). Reported with Holm over the two window-level tests.
- **Sign agreement:** the number of windows with the sign of the 16K result (T1: positive; T2: negative), with the numbers of opposite-sign and zero windows. Descriptive; for reference, with no zero windows and a symmetric null, ≥ 7 of 8 windows of one given sign has probability 9/256 = 0.035. [Syn]

**G3 for d1 (as for Step A).** T2 is read as a recursion effect only if ≥ 5 of the 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds; otherwise "availability, not use", with no recursion reading.

**Pre-registered readings.**
- T1 **detected increase** (L > P): the depth-0 prompt effect of G2 replicates on new windows of other datasets at 16K (this model and setting). **Not detected:** no prompt effect ≥ the MDE detected on these windows. G2 is not replicated at this power, and an effect below the MDE may exist. **Detected decrease:** the prompt effect reverses on these windows, so it depends on the dataset; reported as such.
- T2 with G3 passed: **not detected** → as in Step A, no recursion effect ≥ the MDE detected on these windows. **Detected increase** → depth 1 beats the prompt-matched depth 0 on these windows, unlike trec_coarse at 16K: a dataset-dependent recursion effect. **Detected decrease** → depth 1 is worse than depth 0 on these windows. With G3 failed: "availability, not use", whatever the p.
- **Task level vs. window level:** a task-level detection without a window-level rejection and with few windows of the same sign means the effect is concentrated in a few windows (tasks within a window are not independent). Both levels agreeing supports a window-robust effect. [Syn]
- **MDE caveat:** about 13 points at 40 × 4 if the noise equals trec_coarse 16K depth-0 noise ([results/power-mde-16k.md](../results/power-mde-16k.md)); the noise and base rates on these datasets are unknown, and depth-1 noise is unverified. Not detected ≠ no effect.

**Data rules (as for Step A-131K and the oracle).** A run counts with its recorded score whatever its status; the first executed copy of a run id is used. A task is complete if all 12 of its runs were executed. If any of the 480 runs is not executed (missing or `skipped_budget`), the missing runs are re-run in **one** further session (ids embedded, `--only-run-ids`), which needs the project lead's approval; the analysis then uses `--after-rerun`. Without that flag the script refuses incomplete data (exit 2). There is no second re-run. Tasks still incomplete are excluded and reported; a window without complete tasks drops out of the window level. **The analysis runs once.**

**Exploratory (no confirmatory claim).**
- Per-dataset effects: T1 and T2 on each dataset's 10 tasks, with uncorrected exact p. Per-window base rates and effects; d1 − P; process measures per arm.
- **Scorer sensitivity:** T1 and T2 without the LABEL tasks whose gold label is a substring of another label of the dataset (1 task; computed in memory, count only).
- **Per-dataset and per-window sub-call accuracy** of depth 1, scored against gold labels as in [results/mechanism-analysis.md](../results/mechanism-analysis.md):
  - completed sub-calls whose prompt contains exactly one context question with a gold label (the runner's OracleTable rule, identical to `tools/strategy_analysis.py`);
  - the reply is parsed with `strategy_analysis.parse_label` to the dataset's label set (lower-cased);
  - accuracy is computed among parsable replies, together with the share parsable.
- **Its association with d1 − L** across the windows: Spearman rank correlation over the windows with ≥ 1 parsable reply, exact two-sided permutation p over all orderings. With 8 windows this is descriptive.

**Analysis script** `experiments/rlm-repro/tools/wrep_analysis.py` (sha256 prefix `fc9376a78ac9870c`), written before any run. It reuses `stepa_analysis.py` (`8f9993b9696bb75b`), `strategy_analysis.py` (`aef765f4dde34702`) and `coverage_analysis.py` (`9782f597dddf13bf`), all unchanged. Command after the run: `python -I tools/wrep_analysis.py --results outputs/wrep/wrep/results.jsonl --shards <the four test shards>` (re-run rows appended as a second comma-separated file, with `--after-rerun`). Dry runs, meaningless as results by construction:
- **(i) Stand-ins:** v5 arms P and L plus Step A as d1 on the 40 trec_coarse h40 tasks, split into 8 pseudo-windows of 5 by sorted id (scratch pick file), shard 00003, Step A trajectories. The dry run reproduced:
  - T1 = **+16.9 points, p = 0.000328** (= G2) and T2 = **−3.8, p = 0.373169** (= Step A), Holm T1 rejected at 0.025;
  - G3 31 tasks;
  - sub-call accuracy over 10,476 single-question sub-calls with gold: 9,992 parsable (95.4%), **72.0%** correct (= the mechanism analysis);
  - window level, meaningless here: +16.9 (p 0.0156) and −3.8 (p 0.375).

  The same result came from the two files given separately.
- **(ii) Incomplete data:** with 3 rows removed (2 P, 1 d1) the script refused (exit 2). With `--after-rerun` it used 38 tasks (+16.4, p = 0.000857; −3.9, p = 0.373169) and listed the 2 excluded tasks.
- **(iii) The mock output** (below): it refused (128 runs missing per arm, exit 2). With `--after-rerun` it ran on the 8 complete tasks (one per window); every effect was 0. The sub-call accuracy path ran: 1,076 single-question sub-calls with gold, echo replies, 20 parsable.

**Mock dry run.** Setup: the bootstrap's own worker command with `--task-range 0:8` (the first task of each window), the four local test shards, `tools/mock_openai.py` with `MOCK_SCRIPT=oracle MOCK_ECHO=1` and a request log.
- **Runs:** 96/96 `ok`, in the expected run-id order (per task and seed: `…_d0_L20000_s<k>_P`, `…_s<k>_L`, `…_d1_L20000_s<k>`); 32 runs per arm, seeds 1–4, all scored.
- **Prompts:** system-prompt sha256 prefixes `25241076648a8d40` (P, 64 root calls) and `64ba1c0e5543f4f4` (L and d1, 128), as in v5 and Step A. The neutral instruction appears in all 96 trajectories and the trec_coarse one in none.
- **Sub-calls:** `Connection: close` on all 1,824 requests; seeds in every request. At depth 0, 3,264 sub-call attempts were blocked. At depth 1, 1,632 were attempted and 1,632 completed, 0 failed.
- **Data:** 4 shard hashes matched; label-set sizes as above; no oracle fields.

**Cost (measured times) [Src]/[Hyp].**
- **Measured [Src]:** at 16K the mean per run was 46.2 s (v5 P), 61.5 s (v5 L) and 87.7 s (Step A d1), 31,262 s for 480 runs; setup was 459 s (v5) and 219 s (Step A).
- **Model** (`tools/wrep_cost.py`, sha256 prefix `f4c6fa75300bbf54`; overhead 600 s, the model calibrated earlier against measured sessions): **8.85 GPU-h** at the measured times.
- **Resampling [Hyp]:** 160 task-seed blocks of (P, L, d1) drawn with replacement, 100,000 repetitions, seed 20261103, with the cap and the start guard.

| Times relative to 16K trec_coarse | Point estimate | Resampled p50 / p90 / p99 GPU-h | All 480 runs start | Runs left for the re-run (p50 / p90) |
|---|---|---|---|---|
| × 1.0 | 8.85 | 8.81 / 9.78 / 10.67 | 99.8% | 0 / 0 |
| × 1.5 | 13.19 | 11.19 / 11.28 / 11.50 (cap) | 1.9% | 72 / 118 |
| × 2.0 | 17.53 | 11.20 / 11.31 / 11.50 (cap) | 0.0% | 173 / 213 |

- **Run times on these datasets are unknown [Unv].** They have fewer instances per window than trec_coarse (204–337 vs 388), but yahoo has 10 labels.
- **Session plan:** one session, cap 11.5 h (**at most 11.5 GPU-h**), then at most one re-run session for missing runs (separate approval).
- **Quota [Src]/[Hyp]:** about 18.8 GPU-h left in the week ending 2026-11-07 (11.17 of 30 used; figure from the project lead, not re-checked with `kaggle quota`).
  - **It fits:** expected 8.85 GPU-h; worst case for the session 11.5, leaving 7.3.
  - At 1.5× slower, a re-run of about 72 runs takes about 2.1 GPU-h (72 × 1.5 × 65.1 s + 600 s), about 13.3 in total, which fits.
  - At 2× slower, the re-run takes about 6.4 GPU-h at the p50 (173 runs; about 17.6 in total, which fits) or about 7.9 at the p90 (213 runs; about 19.2 in total, which **does not fit this week**). The re-run would then wait for the quota reset.
- **Budget:** Gap 1 GPU-h since 2026-10-26: 36.77, about 45.6 expected and at most 48.3 after the session (plus any re-run). STOP RULE criterion 2 does not apply (G2 detected).

**Limits.** One model (Qwen3-4B), one length (16K), one read budget, 4 datasets from one benchmark, all from the test split. The datasets differ from trec_coarse in label count, instance count, answer-type mix and root-prompt wording, so a difference from the 16K result cannot be attributed to any one of them. Tasks within a window share one context, so the task-level test treats correlated tasks as independent; the window-level secondary addresses this with only 8 units. The scorer issues found (1 LABEL task with a substring collision; 3 two-word COMPARISON golds) are reported, not fixed. [Syn]

**Approval of 2026-11-03 (project lead; mentor review pending).** The selection, design, runner, confirmatory and secondary tests, G3, readings, data rules, exploratory measures, analysis script and cost above are APPROVED **without changes**; the text above is kept as written (its status paragraph describes the state before approval). Both design choices are accepted: the dataset-neutral root instruction for datasets other than trec_coarse (the same for all three arms), and the upstream scorer kept unchanged, with the pre-registered exploratory drop of the affected LABEL tasks. **Absolute scores of this experiment are not comparable with the earlier trec_coarse runs, because the root instruction differs; only the within-experiment contrasts (T1, T2 and the window-level secondary) are interpreted.** One Kaggle push with the runner `b306e293f7301e47` and `--timeout 41400` is approved. The pre-registration time stays commit `eebcffa`, which added this section; no window-replication run precedes it. A re-run session for missing runs needs separate approval. [Src] project lead

**Outcome of the window replication (Kaggle version 15, 2026-11-03; analysis run once on 2026-11-05): T1 NOT DETECTED, T2 NOT DETECTED [Src].** Version 15 (runner `b306e293f7301e47`, pushed 2026-11-03 07:18:20 +07, 7.35 GPU-h) executed 480 / 480 runs (all `ok`, 0 `skipped_budget`, 0 duplicates), so the analysis ran on complete data (40 of 40 tasks) and no re-run session was needed. `tools/wrep_analysis.py` unchanged (`fc9376a78ac9870c`), no `--after-rerun`, output `experiments/rlm-repro/outputs/wrep_analysis.txt`. Fully correct, seed-averaged: P 37.5, L 43.8, d1 48.1 points; as stated in the approval note, these absolute scores are not comparable with the trec_coarse runs. **Confirmatory:**
- **T1 = L − P = +6.2 points** (14 tasks up, 10 down, 16 tied), exact two-sided p = **0.377799**; mean score +6.9, p = 0.292869.
- **T2 = d1 − L = +4.4 points** (11 / 4 / 25), exact p = **0.118469**; mean score +4.6, p = 0.049165 (the pre-registration attaches no decision to the mean score).
- **Holm over {T1, T2}:** T2 (smaller p) is not rejected at 0.025, which stops the procedure; **nothing is rejected.**
- **G3 passed** (13 of 40 tasks with ≥ 1 completed sub-call in ≥ 2 of 4 seeds), so T2 takes the recursion reading.
- **Pre-registered readings:** T1 not detected: "no prompt effect ≥ the MDE detected on these windows. G2 is not replicated at this power, and an effect below the MDE may exist." T2 with G3 passed, not detected: "as in Step A, no recursion effect ≥ the MDE detected on these windows." The task-level vs. window-level reading does not apply, because there is no task-level detection.
- **Window level (secondary):** L − P +6.2, exact p = 0.5625; d1 − L +4.4, p = 0.28125; Holm over the two: neither rejected. Windows with the 16K sign: L − P 3 of 8 (3 opposite, 2 zero); d1 − L 1 of 8 (5 opposite, 2 zero).
- **Exploratory (uncorrected):** per dataset, L − P from −12.5 (yahoo) to +25.0 (formality) points and d1 − L from −2.5 (negation) to +15.0 (yahoo), smallest p 0.070; d1 − P +10.6 (p = 0.151); without the 1 LABEL task with a label-substring collision, T1 +6.4 and T2 +4.5 with unchanged p; depth-1 single-question sub-call label accuracy 75.8% of parsable replies (4,361 of 5,756; app_reviews 96.9%, formality 92.7%, negation 71.1%, yahoo 67.7%); Spearman ρ of window accuracy with the window d1 − L −0.43 (7 windows, p = 0.3524).

Setting: Qwen3-4B, 16K, 20,000-character cut, 12-turn cap, 4 test-split datasets, dataset-neutral root instruction. [results/window-replication.md](../results/window-replication.md); `LOG.md`, "Window replication run (version 15) and analysed".
- **Budget and STOP RULE [Src]/[Syn]:** the session used 7.35 of the at most 11.5 GPU-h allowed. Gap 1 GPU-h since 2026-10-26: 36.77 + 7.35 = **44.12**. STOP RULE criterion 2 still does not apply, because G2 was detected. The STOP RULE stays PROPOSED; whether Gap 1 continues is the project lead's and the mentor's decision.

### One-feature prompt variants H1 and H2 (family "attribution") — APPROVED 2026-11-05 without changes (project lead; mentor review pending); proposed earlier the same day
**Status.** Proposed by the agent after the project lead chose item (a) of the draft plan ([gap1-next-steps-draft.md](gap1-next-steps-draft.md); "Run a first", 2026-11-05) [Src] project lead. **Not approved.** No Kaggle push before the project lead has reviewed this text and approved the push; the mentor's review is pending. The commit that adds this section is the pre-registration time; no H1 or H2 run precedes it. H1 and H2 are the one-feature follow-ups planned for G2 since 2026-10-26 (G2, "Effect detected"; `experiments/rlm-repro/LOG.md`, "Option H: what P and L actually differ in").

**Question.** G2 found L − P = +16.9 points at 16K on trec_coarse for the bundle of all differences between the two system prompts; arm P' ruled out the metadata sub-call sentence (P' − P +1.9, not detected). Does the library's read-budget paragraph, or its orchestrator addendum, carry part of the effect? [Syn]

**Arms (new; depth 0; all sub-call tools blocked by the runner).**
- **H1 = P + the read-budget paragraph.** Arm P's system prompt, then a newline, the one line of the library's `RLM_SYSTEM_PROMPT` that begins "REPL outputs over ~20K characters are truncated" (`rlm/utils/prompts.py:138` at d04208a; 361 characters, sha256 prefix `aa879f69ab0ab02a`), and a newline. `orchestrator=False`. The metadata user message is the same as for P. The paragraph is taken whole, as pre-planned, so it includes its clause on passing slices through `llm_query`, which P does not otherwise describe; that clause is part of the feature tested. [Src]/[Syn]
- **H2 = L without the orchestrator addendum.** The library's default prompt with `orchestrator=False` (a library flag, no text edit). The metadata user message is the same as for L.
- **Final system prompts** (sha256 prefix, characters; `tools/test_attr_runner.py`): P `25241076648a8d40`, 3,362, and L `64ba1c0e5543f4f4`, 5,357 (both equal to v5); H1 `47fa659c99da602a`, 3,725; H2 `8afb7867241ce12a`, 2,092.

**Design (as v5 except the arms).** Qwen3-4B-Instruct-2507 at `cdbee75…`; the 40 option-H tasks (task set `h40`) × seeds 1–4 = **320 new runs**, scored. 20,000-character cut, 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, `--max-model-len 32768`, the v5 shard (validation 00003, revision `81d2f8d9…`, sha256 check fatal). Run order task-major; per task and seed: the sampled P and L runs (if any), then H1, then H2.

**Controls and determinism sample.**
- The controls are **v5's arm P and arm L rows** (same tasks and seeds). They are reused only if all 20 runs of a determinism sample, re-run in the same session, reproduce v5.
- **Sample.** `tools/attr_prepare.py` (sha256 prefix `dba1c260e4a5320f`; rule in its docstring, recorded before the draw): `random.Random(20261105)`, first 10 of the 160 sorted v5 arm-P run ids, then, with the same RNG, 10 of the 160 arm-L ids. Ids only, in `tools/attr_runs.json` (sha256 prefix `f46f7a5841f9bb9f`) and `ATTR_RUNS_SAMPLE` in the runner.
- **Identical** means the same final response, iterations, attempted sub-calls and score, and the same root response in every trajectory iteration (the noisy-oracle rule).
- **If any sampled run differs, or is missing after the re-run session:** no analysis with the v5 controls. The rule is then one further session with all 160 P and 160 L runs (separate approval; about 4.8 GPU-h), analysed with `--full`.
- **Precedents [Src]:** arm P' used v5 P as its control; seeded depth-0 runs were reproducible across sessions (v5 P = v4 20K on 20/20 tasks per seed); the noisy-oracle sample reproduced Step A 10/10 at depth 1 with a later runner.

**Runner** `experiments/rlm-repro/kernel/run_rlm.py`, sha256 prefix **`c37b7676a05f6cfd`** (replaces `b306e293f7301e47`, the version-15 state). Changes:
- Arms `H1` and `H2` in `run_one`. `h1_system_prompt()` reads the paragraph from the installed library and aborts if it is missing, changed (sha256 `H1_PARAGRAPH_SHA256`) or contains braces.
- `ATTR_RUNS_SAMPLE` (the 20 sampled ids) and `ATTR_RUNS_NEW` (the 320 new ids, built from task set `h40`).
- `PHASES`: one phase, output `attr/`, depth 0, arms `P,L,H1,H2`, seeds 1–4, task set `h40`, scored, run list = the 340 ids, default start guard (900 + 120 s). Cap **10.5 h** (`KAGGLE_BUDGET_S 37800`, push with `--timeout 37800`). `MAX_MODEL_LEN` 32768. Version 15's phases are kept as a comment.
- Output downloaded to `outputs/attr/`. The rows (`outputs/attr/attr/results.jsonl`), the trajectories and the vLLM log are git-ignored by the existing rules (checked with `git check-ignore`).

**Checks before any GPU run [Src].**
- `tools/test_attr_runner.py` (new, sha256 prefix `e721bf45aaf93c62`): **13 / 13 pass.**
  - Constants: the phase, the 340-id run list (= `tools/attr_runs.json`), the cap, the worker command.
  - The run order, simulated with the worker's own loop.
  - All 20 sampled ids are `ok` runs of v5, and no new id exists in v5.
  - The four final system prompts: P and L equal v5; H1 = P + the paragraph; H2 = L without the addendum; the same metadata message in all arms.
  - `h1_system_prompt` aborts on a changed paragraph.
- `tools/test_wrep_runner.py` (A7–A9 now read version 15's `PHASES` from the runner comment, as `tools/test_noisy_oracle.py` does for version 14; sha256 prefix `3866610825c73539`): all pass, including the check that task set `h40` loads identically with the version-15 runner. `tools/test_noisy_oracle.py` 18/18, `tools/test_oracle.py` 17/17, `tools/test_subcall_errors.py` 13/13 and `tools/test_r4_filter.py` 13/13 pass.
- **Mock dry run** (the bootstrap's own worker command with `--task-range 0:3`, the local shard 00003, `tools/mock_openai.py` with a request log, runner `c37b7676a05f6cfd`):
  - Runs: 27 / 27 `ok` (H1 12, H2 12, and the 3 sampled runs of these tasks: P 1, L 2), in the expected order, all scored; 27 trajectories.
  - Requests: system-prompt prefixes H1 `47fa659c99da602a` (24 root calls), H2 `8afb7867241ce12a` (24), P `25241076648a8d40` (2) and L `64ba1c0e5543f4f4` (4); `Connection: close` and a seed on 54 / 54 requests.
  - Sub-calls: 27 attempted, all blocked. The shard hash matched.

**Confirmatory tests (family "attribution").**
- **A1 = H1 − P** and **A2 = L − H2**, on the same 40 tasks and seeds. Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test with the task as the unit (G1). Mean score secondary (Monte Carlo, 200,000 flips, RNG seed 20261026).
- **Holm over {A1, A2}:** the smaller p is tested at 0.025, the other at 0.05 only if the first is rejected.
- The family is separate from the 16K family (G2, Step A, P' − P), "long input", "mechanism" and "window replication".

**Pre-registered readings.**
- **A1:**
  - **Detected increase:** the read-budget paragraph raises the depth-0 score; that text accounts for part of L − P at this setting.
  - **Not detected:** no effect ≥ the MDE from that text.
  - **Detected decrease:** reported as such.
- **A2:**
  - **Detected increase (L > H2):** the orchestrator addendum contributes to the depth-0 score, although sub-calls are blocked.
  - **Detected decrease (H2 > L):** the addendum lowers the depth-0 score.
  - **Not detected:** no effect ≥ the MDE from the addendum.
- **Both not detected:** neither feature is shown to carry part of L − P at this power. The other differences remain untested: framing, strategy text, code examples and tool descriptions.
- **A1 and A2 do not add up to L − P,** because they use different baselines (P and L). [Syn]
- **MDE caveat:** about 13 points at 40 × 4 ([results/power-mde-16k.md](../results/power-mde-16k.md)). A single feature may act below it; a null result for H1 was judged most likely before any data, because the 20,000-character limit never binds at 16K (`LOG.md`, "Option H1: what it changes and what it can tell"). Not detected ≠ no effect. [Src]/[Hyp]

**Data rules (as for the window replication).**
- A run counts with its recorded score whatever its status; the first executed copy of a run id is used.
- If any of the 340 listed runs is not executed (missing or `skipped_budget`), the missing runs are re-run in **one** further session (ids embedded, `--only-run-ids`), which needs the project lead's approval. The analysis then uses `--after-rerun`; without that flag the script refuses incomplete data (exit 2). There is no second re-run.
- Tasks still incomplete are excluded and reported. **The analysis runs once.**

**Exploratory (no confirmatory claim; uncorrected).**
- H2 − P and L − H1.
- Process measures per arm: turns, runs out of turns, characters printed per turn, blocked sub-call attempts, seconds per run.
- The share of REPL code blocks whose last statement is a bare expression (not a `print(...)` call; parsed with `ast`), per arm.
- Results per context window (2 windows; from the shard's id and window columns only).

**Analysis script** `experiments/rlm-repro/tools/attr_analysis.py` (sha256 prefix `525d247daba2589f`), written before any run. It reuses `stepa_analysis.py` (`8f9993b9696bb75b`) and `oracle_analysis.py` (`511d81fc13d45e27`), both unchanged. Command after the run: `python -I tools/attr_analysis.py --v5 outputs/v5/results.jsonl --attr outputs/attr/attr/results.jsonl --shard <validation-00003-of-00009.parquet>` (re-run rows appended as a second comma-separated file, with `--after-rerun`). Dry runs, meaningless as results by construction:
- **(i) Stand-ins** (H1 := v5 L, H2 := v5 P; the sampled runs are v5's own rows): both contrasts reproduce G2, **+16.9 points, p = 0.000328** (mean score +16.6, p = 0.000355); per window +13.8 and +20.0, as in v5; the determinism check passes trivially; Holm rejects both.
- **(ii) Incomplete data** (3 rows removed): refused (exit 2); with `--after-rerun`, 39 tasks and 1 excluded task listed.
- **(iii) Mock output:** refused (exit 2; 148 runs missing per arm); with `--after-rerun`, refused by the determinism check (exit 3), because the mock's replies differ from v5.
- **(iv) Determinism failure** (one sampled L row changed in a scratch copy): refused (exit 3), 9 of 10 L results identical.

**Cost (measured times) [Src]/[Hyp].**
- **Model** (`tools/attr_cost.py`, sha256 prefix `174baf85865a33f3`): H1 at the v5 P time and H2 at the v5 L time of the same task and seed [Hyp]; the sampled runs at their own v5 times; overhead 600 s; resampled per task-seed position, 100,000 repetitions, seed 20261105, with the cap and the start guard.
- **Point estimate 5.23 GPU-h** (sum of all 340 runs 18,217 s).

| Times relative to v5 | Point estimate | Resampled p50 / p90 / p99 GPU-h | All 340 runs start |
|---|---|---|---|
| × 1.0 | 5.23 | 5.20 / 5.78 / 6.33 | 100.0% |
| × 1.5 | 7.76 | 7.71 / 8.59 / 9.40 | 100.0% |
| × 2.0 | 10.29 | 10.17 / 10.23 / 10.50 (cap) | 49.0% (skipped runs p50 1, p90 40) |

- **Session plan:** one session, cap 10.5 h (**at most 10.5 GPU-h**), then at most one re-run session for missing runs (separate approval).
- **Quota [Src]:** 18.52 of 30 GPU-h used in the week ending 2026-11-07 (`kaggle quota`, 2026-11-05), so 11.48 are left: the expected 5.23 fits, and so does the cap (leaving 0.98).
- **Budget:** Gap 1 GPU-h since 2026-10-26: 44.12, about 49.4 expected and at most 54.6 after the session. STOP RULE criterion 2 does not apply (G2 detected).

**Limits.** One model (Qwen3-4B), one length (16K), one read budget, trec_coarse only (2 context windows; on 8 windows of other datasets G2 was not replicated at this power, see "Window replication"). Two of the about six differing features are tested, one at a time from different baselines; interactions between features are not tested. [Syn]

**Approval of 2026-11-05 (project lead; mentor review pending).** The arms, design, controls and determinism rule, runner, checks, confirmatory tests, readings, data rules, exploratory measures, analysis script and cost above are APPROVED **without changes**; the text above is kept as written (its status paragraph describes the state before approval). One Kaggle push with the runner `c37b7676a05f6cfd` and `--timeout 37800` is approved. The pre-registration time stays commit `66c839a`, which added this section; no H1 or H2 run precedes it. A re-run session for missing runs, or a session with in-session controls after a failed determinism check, needs separate approval. [Src] project lead

**Outcome of the H1/H2 experiment (Kaggle version 16, 2026-11-05; analysis run once on 2026-11-05): A1 NOT DETECTED, A2 NOT DETECTED [Src].** Version 16 (runner `c37b7676a05f6cfd`, pushed 2026-11-05 08:15:35 +07, 5.52 GPU-h) executed 340 / 340 runs (all `ok`, 0 `skipped_budget`, 0 duplicates), so the analysis ran on complete data (40 of 40 tasks) and no re-run session was needed. `tools/attr_analysis.py` unchanged (`525d247daba2589f`), no `--after-rerun`, output `experiments/rlm-repro/outputs/attr_analysis.txt`. **Determinism check passed:** 10 / 10 sampled P runs and 10 / 10 sampled L runs are identical to v5 (results and trajectories), so the controls are v5's P and L. Fully correct, seed-averaged: P 25.0, H1 31.25, H2 33.125, L 41.875 points. Effects that are exact multiples of 0.25 points are given unrounded; the script prints one decimal with Python's `round` (6.25 → 6.2, 8.75 → 8.8, 8.125 → 8.1, 10.625 → 10.6). **Confirmatory:**
- **A1 = H1 − P = +6.25 points** (14 tasks up, 8 down, 18 tied), exact two-sided p = **0.223943** (469,643 / 2,097,152); mean score +7.0, p = 0.137999.
- **A2 = L − H2 = +8.75 points** (16 / 7 / 17), exact p = **0.052896** (221,863 / 4,194,304); mean score +9.2, p = 0.027140 (the pre-registration attaches no decision to the mean score; reported, not interpreted).
- **Holm over {A1, A2}:** A2 (smaller p) is not rejected at 0.025, which stops the procedure; **nothing is rejected.**
- **Pre-registered readings:** A1 not detected: "no effect ≥ the MDE from that text." A2 not detected: "no effect ≥ the MDE from the addendum." Both not detected: "neither feature is shown to carry part of L − P at this power. The other differences remain untested: framing, strategy text, code examples and tool descriptions." "A1 and A2 do not add up to L − P, because they use different baselines (P and L)." Not detected ≠ no effect (MDE about 13 points at 40 × 4).
- **Exploratory (uncorrected):** H2 − P +8.125 points (14 / 6 / 20, p = 0.092222); L − H1 +10.625 (14 / 7 / 19, p = 0.062788); blocked sub-call attempts H1 0, H2 10,897 (46 of 160 runs), L 12,721 (v5); per context window A1 +6.25 / +6.25 and A2 +5.0 / +12.5 (20 tasks each). Planned in commit `70c7071` before the output was downloaded, in no family and without Holm: d1 − H2 (Step A's depth-1 runs against H2) +5.0 points (12 / 9 / 19), exact p = 0.338672.

Setting: Qwen3-4B, depth 0, trec_coarse at 16K (2 context windows), 20,000-character cut, 12-turn cap; the results apply to this setting only. [results/attr-h1h2.md](../results/attr-h1h2.md); `LOG.md`, "H1/H2 prompt variants run (version 16) and analysed".
- **Budget and STOP RULE [Src]/[Syn]:** the session used 5.52 of the at most 10.5 GPU-h allowed. Gap 1 GPU-h since 2026-10-26: 44.12 + 5.52 = **49.64**. STOP RULE criterion 2 still does not apply, because G2 was detected. The STOP RULE stays PROPOSED; whether Gap 1 continues is the project lead's and the mentor's decision.

### Second model, Qwen3-8B at 16K (family "second model") — APPROVED 2026-11-06 without changes (project lead; mentor review pending); proposed earlier the same day
**Status.** Proposed by the agent on the project lead's request of 2026-11-06 (experiment (c) of the request; item (e) of [gap1-next-steps-draft.md](gap1-next-steps-draft.md)) [Src] project lead. **Not approved.** No Kaggle push before the project lead has reviewed this text and approved that push; every later push (pilot, each main session, a re-run session) needs its own approval. The commit that adds this section is the pre-registration time; no Qwen3-8B run of this experiment (pilot or main) precedes it. In the review of Report 03 the mentor chose "add more context windows" over "add a second model" ("Mentor review" above); the mentor's view of this experiment is pending [OQ]. The two contrasts are those of G2 and Step A, whose Qwen3-4B results are known (G2 +16.9 points, detected; Step A −3.8, not detected), so the expected directions are known in advance. [Src]

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout), and v1 has only 5 tasks; no result of v1, v2 or v3 is used below. From v1 and v2 (the earlier Qwen3-8B runs) only infrastructure figures are used (setup and memory, generation speed, depth-0 time, sanity-check token counts, think-tag counts). [Src] CLAUDE.md

**Question.** G2 (L − P = +16.9 points) and Step A (d1 − L = −3.8 points) were measured with one model, Qwen3-4B-Instruct-2507, on the 40 h40 tasks at 16K. Do the two contrasts hold for a second model, Qwen3-8B in non-thinking mode, on the same 40 tasks and seeds? [Syn]

**Design (as v5 and Step A except the model).**
- **Same as v5 and Step A [Src]:** the 40 option-H tasks (task set `h40`, OOLONG-synth validation trec_coarse at 16,384 tokens, shard 00003, revision `81d2f8d9…`, sha256 check fatal), seeds 1–4 per request, the upstream trec_coarse root instruction; arms **P** (depth 0, paper App. C (2) prompt as in v5, `orchestrator=False`, sub-calls blocked), **L** (depth 0, library prompt with the orchestrator addendum, sub-calls blocked) and **d1** (depth 1, library prompt, sub-calls served by the same model, all patches: R5 `Connection: close`, R6 batch splitting into chunks of ≤ 20, R8 seeds and sub-call counts, R4 traceback filter, sub-call error recording); 20,000-character cut, 12 iterations, root `max_tokens` 2048, sub-call `max_tokens` 1024, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, `--max-model-len 32768`, `--gpu-memory-utilization 0.90`, tensor parallelism 2, fp16, the same vLLM (0.8.5.post1) and client locks, the default start guard (900 + 120 s). 40 tasks × 4 seeds × 3 arms = **480 runs**, scored. Per task and seed the three arms run back to back (P, L, d1), in task-major order, as in the window replication. The system prompts are those of v5 and Step A (sha256 prefixes P `25241076648a8d40`, L and d1 `64ba1c0e5543f4f4`; mock dry run and `tools/test_attr_runner.py` B1).
- **Every difference from the Qwen3-4B runs (complete list):**
  1. **Model:** `Qwen/Qwen3-8B` at revision `b968826d9c46dd6066d109eabc6255188de91218`, served as `qwen3-8b`, the only entry of `MODELS` (no fallback, so a failure stops the session instead of serving the 4B under the 8B's label). This is the revision inferred for v1 and v2 (`experiments/rlm-repro/HANDOFF.md` §4); the read-only HF API (2026-11-05 22:13 +07) still shows it as the head of `main` (last modified 2025-07-26, 18 commits, none later; not gated). Architecture `Qwen3ForCausalLM`, 36 layers, 8 KV heads, head dimension 128 (as the 4B), bf16 weights cast to fp16. [Src] HF `config.json` at that revision
  2. **Thinking:** Qwen3-8B is a hybrid-thinking model; the 4B-2507 is instruct-only. Every request already sends `chat_template_kwargs: {"enable_thinking": false}` (root and sub-calls, since v1; `kernel/run_rlm.py` `common_sampling`; the library merges `extra_body` into every call, `rlm/clients/openai.py:106-115, 134-137`). For the 4B the flag has no effect (its template has no thinking branch in a local copy whose revision is unverified [Unv]; the token counts below agree); for the 8B its chat template appends an empty think block (`<think>\n\n</think>\n\n`) to the generation prompt, 4 tokens: the sanity prompt took 28 prompt tokens with the 8B (v1, v2) and 24 with the 4B (v3, v5, Step A). No previous assistant turn carries a think tag, because every RLM request ends with a user message (the template re-adds tags only after the last user message). [Src] templates; `outputs/*/timings.json`
  3. **Thinking checks (new; counts only, never text):** the sanity check fails the session if its reply contains a think tag; a **positive control** (the same prompt with `enable_thinking: true`, 16 tokens) must show a tag, or the session stops (the 8B's tokenizer marks `<think>` and `</think>` as non-special and vLLM runs without a reasoning parser, so a generated tag is visible); every run records how many root responses and logged sub-call responses contain a tag. In v1 and v2, 0 of 343 root responses and 0 of 344 logged sub-call responses contained one [Src, counted 2026-11-05/06].
  4. **The model's own sampling defaults** differ (8B `generation_config`: temperature 0.6, top_p 0.95, top_k 20; 4B: 0.7, 0.8, 20) but are not used: every root and sub-call request sets temperature 0.7, top_p 0.8 and top_k 20. Neither sets a repetition penalty or min_p. [Src]
  5. **Window and memory:** `max_position_embeddings` 40,960 (4B: 262,144), so 32,768 is inside the 8B's native window. At 32,768 with utilisation 0.90 the 8B's weights take 7.64 GiB per GPU and its KV cache 2.96 GiB per GPU = 2,695 blocks = **43,120 tokens** (maximum concurrency 1.32× at 32,768), against 3.87 GiB and 7.44–7.46 GiB = 108,304–108,560 tokens (3.31×) for the 4B; the KV size per token is the same (72 KiB per GPU). [Src] `outputs/v1/vllm_qwen3-8b.log:44-49`, `outputs/v2/…`; 4B logs of v5, Step A, the oracle, the window replication and version 16
  6. **Speed:** median generation throughput 17.4 (v1) and 23.7 (v2) tokens/s against 39.2 for the 4B (v3); depth-0 time on the same 20 tasks and settings 1,234 s (v2) against 899 s (v3), **ratio 1.37**. Of v2's excess, 383 s came from one run with 4 turns that ran to the 2,048-token cap (turns over 60 s; v3: none). [Src] `LOG.md`, "v2 time", "v3 time"; trajectory `iteration_time`
  7. **R9 sub-call timeouts (new; every arm):** see "R9" below.
  8. **Sessions:** the 480 runs are split by task into k = 2 or 3 sessions (k set by the pilot rule below); the 4B's runs came from different sessions as well (v5: P and L; Step A: d1).
  Nothing else differs: prompts, metadata message, root instruction, scorer, tasks, seeds, cut, caps, token limits, patches, locks and data are those of v5 and Step A.

**R9 (new runtime patch; a difference from every Qwen3-4B run).**
- **What it changes.** The library's socket timeout for every sub-call request from the REPL to the LM handler is 300 s (`rlm/core/comms_utils.py:179`; `LocalREPL` passes none, `local_repl.py:272, 297`), and it applies to each chunk of a split batch; the runner's OpenAI client timeout was 600 s. R9 raises both to **900 s**, the per-task timeout, for every arm: `subcall_timeouts()` rebinds the two names `send_lm_request` and `send_lm_request_batched` in `rlm.environments.local_repl` to wrappers that pass `timeout=900` unless the caller gives one (no library file is edited), and `CLIENT_TIMEOUT_S = 900.0`. Rows and `env.json` record both values. At depth 0 sub-calls are blocked before the socket, so only the client timeout applies there.
- **Why.** The 8B generates at about 0.6 times the 4B's speed and holds 43,120 KV tokens against 108,304, so a chunk of 20 sub-calls that the 4B finished in time may exceed 300 s. A socket timeout turns every prompt of the chunk into a failed sub-call ("Request failed: timed out"), the failure that made v2's depth-1 results unreliable. 900 s is the per-task timeout: a chunk that takes longer means the run is already past its own limit.
- **Why it does not change comparable runs.** A timeout acts only when a request takes longer than it. A run in which no sub-call chunk reached 300 s and no client request reached 600 s behaves exactly as without R9 (test B5: identical replies below the threshold). Qwen3-4B had **0 failed sub-calls in the window replication** (6,150 attempted), and none of its failed sub-calls at 16K was a timeout: Step A's 20 failed calls (one run) never reached the vLLM server (`results/stepA-depth1.md`, "Failed sub-calls"). [Src]/[Syn]

**Pilot (EXCLUDED from every analysis; no scores computed or read).**
- **Purpose:** only to check that the model loads, that it does not think, that memory suffices, and to measure the time per run. Its tasks and seeds are never evidence.
- **Tasks (rule fixed before the draw).** `tools/m8b_prepare.py` (docstring; sha256 `f48f5e98…` recorded in `LOG.md` before the draw, then `8bedbedd…` after the amendment below): candidates = the 40 window-replication tasks (wrep40; none is in h40, and **none of the 10 trec_coarse 16K tasks held out for Phase 2 is touched**); eligible = those whose version-15 depth-1 run at seed 1 has ≥ 1 completed sub-call (process field only); `random.Random(20261106).sample(sorted eligible, 3)`. 9 of 40 were eligible; drawn **414040039, 414040054 (negation) and 914090018 (app_reviews)** (`tools/m8b_pilot.json`, sha256 prefix `b7588959…`).
- **Runs:** seed 1; **depth 1 for the 3 drawn tasks and depth 0 (P and L) for the first drawn task only: 5 runs**, with all settings of the main sessions (these tasks keep the window replication's dataset-neutral root instruction and test shards). **Amendment before any GPU run (2026-11-06):** the first version listed P, L and d1 for all 3 tasks (9 runs, expected 0.65–0.81 GPU-h at the version-16 overhead), above the 0.56 GPU-h target; the drawn tasks were kept and the list reduced by position, after the 4B times of the 9 runs had been printed (`LOG.md`). The depth-0 ratio is the better known one (1.37 from v2 and v3 on the same tasks); depth 1 is the unknown, so it gets 3 of the 5 runs.
- **Stress batch (synthetic; phase 2 of the pilot session).** One chunk of **20 sub-call prompts** of generated filler text (random lowercase words, never dataset text) sent through the library's own path (an `LMHandler` with the sub-call client and `local_repl.send_lm_request_batched`, as an `llm_query_batched` call of 20 prompts, with R9 and the sub-call sampling settings). **Sizes fixed now, in tokens:** one prompt of 16,000 (about a whole 16K context; Step A's largest sub-call prompt had 39,346 characters, about 16,700 tokens) and 19 of 2,700 (Step A's largest mean prompt size in a batched call: 6,379 characters, about 2,715 tokens); characters per token measured by one calibration request at run time. **Every reply is forced to the sub-call cap** (`min_tokens` = `max_tokens` = 1,024; the degenerate worst case). Demand: 67,300 prompt and 20,480 reply tokens against 43,120 KV tokens, with at most 16 requests in flight (`lm_handler.py:159`), so requests must wait or be preempted. **Measured:** the chunk's latency, completed and failed prompts with error texts, vLLM's `/metrics` polled every second (requests running, waiting and swapped, KV-cache use, preemptions, prompt and generation tokens), and the reply lengths and think-tag counts (never the text) → `pilot8b_stress/stress.json`. For reference, Qwen3-4B at 16K peaked at 23,100 (Step A), 28,200 (oracle), 20,400 (window replication) and 26,400 (v5, depth 0) KV tokens, with at most 16 requests running and none waiting, swapped or preempted (vLLM's 5-second metric lines). [Src]
- **Session:** runner variant "pilot" (the committed file), phase 1 = the 5 runs (output `pilot8b/`, 1,200 s kept free), phase 2 = the stress batch (output `pilot8b_stress/`); cap **1.5 h** (`KAGGLE_BUDGET_S 5400`, push with `--timeout 5400`). **Expected 0.57 GPU-h** (depth-0 and depth-1 ratio 1.37, stress 300 s); 0.63 / 0.73 with a depth-1 ratio of 2 / 3; 0.74–0.90 if the stress takes the full 900 s.
- **Report:** `tools/pilot8b_report.py` (process measures only; it checks that the field `score` is empty and never reads it).

**Pilot → main session rules (fixed before the pilot; process measures only).** Applied by `tools/pilot8b_report.py`; any change after the pilot follows these rules only, and this text is not edited.
- **GO conditions (all must hold):**
  - **C1 model:** `qwen3-8b` served, no model error, revision `b968826d…`, session "pilot".
  - **C2 no thinking:** 0 think tags in the sanity reply; ≥ 1 in the positive control; sanity prompt of 28 tokens; 0 root and 0 sub-call responses with a tag in the 5 runs; 0 tagged stress replies.
  - **C3 runs:** all 5 runs executed, status `ok` or `TimeoutExceededError`; no score recorded.
  - **C4 context overflow:** 0 runs with a context overflow (Qwen3-4B: 0 of 480 runs on h40).
  - **C5 sub-calls:** 0 failed sub-calls in the 5 runs (Qwen3-4B: 0 in the window replication).
  - **C6 stress:** 20 of 20 completed, 0 failed, chunk latency < 450 s (half the R9 timeout), calibration measured.
  - **C7 run time:** no run longer than 1,020 s (the start guard).
  - **C8 cost:** the session rule below gives k ∈ {2, 3} and a point estimate ≤ 20 GPU-h.
- **Cost update (fixed formula, `tools/m8b_cost.py` `plan`):** time ratio at each depth = the sum of the 8B pilot runs' `wall_secs` over the sum of the same run ids' version-15 (4B) `wall_secs`; **r0 = max(1.37, depth-0 ratio), r1 = max(1.37, depth-1 ratio)**; degenerate-turn add-on p = 0.05 per run (+383 s, see "Cost"); per main session, the 8B time of each of its runs = r × the 4B time of the same run id (v5 P, v5 L, Step A d1), resampled over the session's own task-seed blocks (100,000 repetitions, seed 20261106) with the cap, the start guard and the measured overhead. **k = the smallest of 2 and 3 for which every session's 90th percentile is ≤ the 11.5 h cap and all its runs start in ≥ 90% of repetitions.** The cap of every main session stays 11.5 h (`KAGGLE_BUDGET_S 41400`); the rule sets k and the expected cost only. At the prior ratios the rule gives k = 2 (point estimate 15.03 GPU-h); with r1 = 2.0, k = 3 (17.77); with r1 = 3.0, STOP (21.67 GPU-h).
- **GO:** the main sessions are the runner variants "main-1-of-k" … "main-k-of-k" (below), pushed one by one, each only with the project lead's approval. **STOP and report to the project lead** if any condition fails: no main-session push; the project lead decides; a changed design (other k, cap, runs, settings) would be a new pre-registration.
- Reported without a condition: the vLLM memory lines, preemption warnings, maximum running and pending requests and KV-cache use (whole log and the stress window), the stress `/metrics` summary, turns over 60 s and depth-0 root calls at the 2,048-token cap, setup times.

**Runner** `experiments/rlm-repro/kernel/run_rlm.py`, sha256 **`3d207272407ffc627d14108e4862f4372be49085eece9e727c35563941c05fcf`** (the committed file = variant "pilot"; replaces `c37b7676a05f6cfd`, the version-16 state). The sessions differ **only** in the line `M8B_SESSION = "pilot"`; the other variants are the same file with that one line replaced:

| Variant (`M8B_SESSION`) | Phases | Cap (`--timeout`) | sha256 |
|---|---|---|---|
| `pilot` | 5 pilot runs (`pilot8b/`), stress batch (`pilot8b_stress/`) | 5,400 s | `3d207272407ffc627d14108e4862f4372be49085eece9e727c35563941c05fcf` |
| `main-1-of-2` | h40 tasks 1–20 (`--task-range 0:20`), P, L, d1, seeds 1–4 (`m8b/`) | 41,400 s | `dc64a4d72f34ea4d11e01114e2166ff446c00511f30831a2780111a5fc40685f` |
| `main-2-of-2` | h40 tasks 21–40 (`20:40`) | 41,400 s | `c81831a9d4a6cc57370a59c9efa72eb59286f3bd6b4d757590ddd5be0b623b84` |
| `main-1-of-3` | h40 tasks 1–14 (`0:14`) | 41,400 s | `f4b86642b7f60741f72b0f58ee1b902532cccae6e651266b0c8f4e0c740322a2` |
| `main-2-of-3` | h40 tasks 15–27 (`14:27`) | 41,400 s | `330dee62c37ee352e612f79fed170065498c1ef126da6a4c936177b3cb7505a2` |
| `main-3-of-3` | h40 tasks 28–40 (`27:40`) | 41,400 s | `8e7540993dfcb7398950823097f6f68408239e4d258258278da7576b70109cae` |

Changes against `c37b7676a05f6cfd`:
- `MODELS` = Qwen3-8B only (the 4B entry kept as a comment); version 16's `PHASES` kept as a comment.
- R9: `SUBCALL_SOCKET_TIMEOUT_S = 900`, `CLIENT_TIMEOUT_S = 900.0`, `subcall_timeouts()` around every run and the stress batch; rows record `subcall_socket_timeout_s` and `client_timeout_s`; `env.json` records `r9`.
- Thinking checks: `sanity_check` (reply tag count, fatal; positive control, fatal without a tag; only counts and usage of the control kept), `think_tag_counts` (row fields `root_responses_checked`, `root_responses_with_think_tag`, `subcall_responses_checked`, `subcall_responses_with_think_tag`), and `root_calls_at_max_tokens` (depth 0).
- `stress_batch` (worker flag `--stress`, phase key `stress`), `parse_metrics`; task set `pilot8b`; `M8B_SESSION`, `M8B_PILOT_RUNS`, `m8b_task_ranges`, `m8b_session_phases` (setting `PHASES` and `KAGGLE_BUDGET_S`), phase key `task_range` (`--task-range`); `env.json` records `m8b_session` and `kaggle_budget_s`.
- Unchanged: prompts, scorer, task loading, patches R4–R8, error recording, the oracle code.
- Outputs are downloaded to `outputs/pilot8b/` and `outputs/m8b_s1/`, `outputs/m8b_s2/` (`m8b_s3/`); results, trajectories and vLLM logs are git-ignored by the existing rules.

**Checks before any GPU run [Src].**
- `tools/test_m8b_runner.py` (new, sha256 prefix `aca115ca73f6a4c2`): **30 / 30 pass.**
  - A (constants): `MODELS`; the file is variant "pilot"; pilot phases, run order (simulated with the worker's own loop) and worker commands; pilot tasks = `tools/m8b_pilot.json`, all in wrep40, none in h40 or the 10 held-out tasks; the 5 pilot ids are `ok` version-15 runs with the recorded 4B times; each k covers the 480 h40 runs exactly once, in the run-id format of v5 and Step A; unknown session names refused; R9 constants and the library defaults they replace (300 s); unchanged settings; stress sizes.
  - B (R9 on the library's own path, mock with a 2 s delay): a 1 s socket timeout fails every prompt of a chunk ("timed out"), 8 s succeeds; single requests alike; an explicit caller timeout is kept; the library names are restored, also after an exception; replies identical with and without R9 below the threshold.
  - C (thinking): sanity reply 42 without a tag and a tagged positive control (two requests, enable_thinking false then true, only counts kept); a tag in the reply and a control without a tag are both fatal; `think_tag_counts` on synthetic trajectories.
  - D (stress, mock): 20 prompts with the calibrated sizes, 20 completed, `min_tokens` 1,024 and `enable_thinking` false on all 20 requests, `Connection: close`, seed 1, generation-token delta 20 × 1,024, metrics sampled; with failing sub-calls (and a failing calibration): 20 failed with their error text, the fixed ratio recorded, no exception; without `/metrics`: recorded as unavailable; no string longer than 300 characters in `stress.json`.
  - E (local sha256-checked shards): the 40 h40 tasks and the 3 pilot tasks load identically with the version-16 runner (commit `66c839a`).
- `tools/test_pilot8b_report.py` (new, sha256 prefix `430ee1db8f4ce584`; synthetic pilot folders without dataset or model text): **18 / 18 pass**: GO with k = 2 when every condition holds; STOP by the right condition for each of 16 single breaks (revision, fallback model, control without tag, 24-token sanity prompt, tagged sub-call response, tagged stress reply, missing run, recorded score, unexpected status, overflow, failed sub-call, stress latency 450 s, failed stress prompt, calibration fallback, a 1,100 s run (C7, with C8 allowed), depth-1 ratio 4 (C8)); STOP by C3 and C8 without depth-0 runs.
- **Mock dry run** (`tools/m8b_mock_check.py`, new, sha256 prefix `2a2bb984219ba007`; the bootstrap's own worker commands; `tools/mock_openai.py` with `MOCK_SCRIPT=oracle MOCK_ECHO=1 MOCK_METRICS=1` and the request log): **10 / 10 pass.** Pilot: exactly the 5 listed runs in order, all `ok`, model `qwen3-8b`, no score, R9 values recorded; depth-1 sub-calls attempted = completed (153), depth-0 attempts blocked; think-tag counters 0; the stress phase 20 / 20 completed; `enable_thinking` false and `Connection: close` on all 184 requests, seed 1 on every run request. Main (variant `main-1-of-2` with an appended `--task-range 0:2`): 24 runs in the expected order, all `ok` and scored, 456 requests with `enable_thinking` false, `Connection: close` and a seed. System prompts: only `25241076648a8d40` (18 root calls) and `64ba1c0e5543f4f4` (40). Negative control (`MOCK_THINK=1`): the counters see the tags in root and sub-call responses. `tools/mock_openai.py` gained options that are off by default (`MOCK_SANITY`, `MOCK_NO_THINK_CONTROL`, `MOCK_THINK`, `MOCK_METRICS`, `MOCK_LOG_EXTRA`; sha256 prefix `6f157c5dcdd82196`).
- `tools/pilot8b_report.py` on the mock pilot output: STOP by C1 and C2 only (the bootstrap's `env.json`, `timings.json` and vLLM log exist only on Kaggle); C3–C8 computed on the runner's own output format.
- Earlier tests: `test_r4_filter.py` 13/13, `test_subcall_errors.py` 13/13, `test_oracle.py` 17/17, `test_noisy_oracle.py` 18/18, `test_wrep_runner.py` 22/22, `test_wrep_t2_decomposition.py` 15/15, `test_prepush_check.py` 14/14. `test_attr_runner.py`: 8/13; the 5 failures (A1–A5) are its checks of version 16's session constants (phases, run list, cap, worker command, run order), which no longer apply; its prompt checks (B1–B5: P and L as in v5, H1, H2, the metadata message) pass.

**Confirmatory tests (family "second model").** **T1 = L − P** and **T2 = d1 − L** on the 40 h40 tasks and seeds 1–4. Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test with the task as the unit (G1); mean score secondary (Monte Carlo, 200,000 flips, RNG seed 20261026). **Holm over {T1, T2}:** the smaller p is tested at 0.025, the other at 0.05 only if the first is rejected. The family is separate from the 16K family (G2, Step A, P' − P), "long input", "mechanism", "window replication" and "attribution".

**G3 for d1 (as for Step A).** T2 is read as a recursion effect only if ≥ 5 of the 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds; otherwise "availability, not use", with no recursion reading.

**Mechanism prediction [Hyp], written before any run, and the registered reading of T2 (not a test).**
- **Basis [Src]:** for Qwen3-4B on h40 the noisy-oracle experiment gave fully correct d1 = 38.1 points with the sub-model's own replies (72.0% accuracy among parsable single-question replies), 41.9 with bare labels at q = 0.73, 43.1 at q = 0.90 and 50.6 at q = 1 (the oracle); L = 41.9 ([results/noisy-oracle.md](../results/noisy-oracle.md)). Measured against L, the 4B analogue of T2 is −3.8 (sub-model), 0.0 (q 0.73), +1.2 (q 0.90) and +8.7 (q 1).
- **Prediction [Hyp]:** if the 8B's root delegates like the 4B's, T2 rises with the accuracy of the 8B's single-question sub-calls, but even at the oracle's accuracy the 4B analogue (+8.7 points) is below the MDE (~13). **Expected: T2 not detected**, unless the 8B's root also uses sub-calls differently.
- **Registered reading:** the 8B's single-question sub-call accuracy **a** is measured from the main runs' d1 trajectories by the rule of `tools/wrep_analysis.py` (completed sub-calls whose prompt contains exactly one context question with a gold label, the runner's OracleTable rule; reply parsed with `strategy_analysis.parse_label` to trec_coarse's label set, lower-cased; accuracy among parsable replies, with the share parsable). Bands: **a < 80%** "sub-model like" (4B analogue −3.8 to 0.0); **80% ≤ a < 95%** "between" (0.0 to +1.2); **a ≥ 95%** "near the oracle" (up to +8.7); no band with fewer than 30 parsable replies. Readings (with G3 passed):
  - T2 not detected, band "sub-model like" or "between": consistent with the 4B mechanism (the analogue is below the MDE);
  - T2 not detected, band "near the oracle": the analogue is also below the MDE, so the accuracy mechanism is not tested by T2 at this power;
  - T2 detected increase, band "near the oracle": consistent with the accuracy mechanism;
  - T2 detected increase, other bands: not explained by single-question accuracy as in the 4B; other differences between the models (root strategy, share of delegating runs) are candidates [Syn];
  - T2 detected decrease: reported as such.
  The analogue assumes the 4B's root behaviour and its L baseline; it is a reading, not a test. Computed by `tools/m8b_analysis.py`.

**Pre-registered readings.**
- **T1:** **detected increase** (L > P): the depth-0 prompt effect of G2 holds for a second model (Qwen3-8B, non-thinking) on h40 at 16K. **Not detected:** no prompt effect ≥ the MDE detected for this model; G2 is not replicated with a second model at this power, and an effect below the MDE may exist. **Detected decrease:** the prompt effect reverses for this model, so it depends on the model; reported as such.
- **T2, G3 passed:** **not detected** → as in Step A, no recursion effect ≥ the MDE detected for this model. **Detected increase** → depth 1 beats the prompt-matched depth 0 for the 8B, unlike the 4B: a model-dependent recursion effect. **Detected decrease** → depth 1 is worse than depth 0 for this model. With G3 failed: "availability, not use", whatever the p. Plus the registered accuracy reading above.
- **Between models:** a detection for one model and not for the other is not a difference between the models; the comparison with the 4B is exploratory only (below). [Syn]
- **MDE caveat:** about 13 points at 40 × 4 if the noise equals Qwen3-4B's depth-0 noise at 16K ([results/power-mde-16k.md](../results/power-mde-16k.md)). **The noise of Qwen3-8B is unknown** (no reliable earlier 8B data), and depth-1 noise is unverified. Not detected ≠ no effect.

**Data rules (as for the window replication).**
- A run counts with its recorded score whatever its status; the first executed copy of a run id is used; every executed row must carry the model `qwen3-8b` (otherwise the script refuses, exit 4). A task is complete if all 12 of its runs were executed.
- If any of the 480 runs is not executed after the k planned sessions (missing or `skipped_budget`), the missing runs are re-run in **one** further session (ids embedded, `--only-run-ids`; a runner state prepared then, with its sha256 recorded before the push), which needs the project lead's approval. The analysis then uses `--after-rerun`; without it the script refuses incomplete data (exit 2). There is no second re-run. Tasks still incomplete are excluded and reported.
- Pilot rows are never analysed (other tasks; the script refuses rows outside h40, exit 2). **The analysis runs once.**

**Exploratory (no confirmatory claim; uncorrected).**
- The 8B's single-question sub-call accuracy and share parsable, overall and per context window.
- d1 − P; process measures per arm: turns, runs out of turns, characters printed per turn, seconds per run, task timeouts, blocked sub-call attempts, sub-calls attempted / completed / failed, context overflows, depth-0 root calls at the 2,048-token cap, think-tag counts.
- Results per context window (2) and per half of h40 (the 20 tasks of v2–v4, the 20 added for option H).
- **Comparison with Qwen3-4B** on the same tasks and seeds (v5 P and L, Step A d1): per task, the difference of the two models' T1 and of their T2, exact sign-flip p.
- **T2 decomposition** by (task, seed) pair with `tools/wrep_t2_decomposition.py` unchanged (sha256 prefix `835e0007adac6a97`) and `--pick tools/m8b_pick_h40.json` (the 40 h40 tasks by context window, written by `tools/m8b_prepare.py`, sha256 prefix `8a85177e…`), `--expect-t2` = the exact T2 printed by the analysis, `--expect-pairs` 160 (or the number of complete pairs). Before it runs, the session folders are merged without changing any row: results rows concatenated in session order (then re-run rows) into one file, and each run's trajectory folder copied next to it.
- The pilot's process measures, reported separately.

**Analysis script** `experiments/rlm-repro/tools/m8b_analysis.py` (sha256 prefix `dc129e1aeca0dc6f`), written before any run. It reuses `stepa_analysis.py` (`8f9993b9696bb75b`), `wrep_analysis.py` (`fc9376a78ac9870c`), `strategy_analysis.py` (`aef765f4dde34702`) and `coverage_analysis.py` (`9782f597dddf13bf`), all unchanged. Command after the main sessions: `python -I tools/m8b_analysis.py --results outputs/m8b_s1/m8b/results.jsonl,outputs/m8b_s2/m8b/results.jsonl[,…] --shard <validation-00003-of-00009.parquet>` (re-run rows appended, with `--after-rerun`). Dry runs, meaningless as results by construction:
- **(i) Stand-ins** (Qwen3-4B: v5 P and L, Step A as d1; `--expect-model qwen3-4b-instruct-2507`): T1 = **+16.9 points, p = 0.000328** (= G2) and T2 = **−3.8, p = 0.373169** (= Step A; exact −15/4), Holm T1 rejected at 0.025; G3 31 tasks; sub-call accuracy 72.0% of 9,992 parsable replies (10,476 with gold) = the mechanism analysis, band "sub-model like".
- **(ii) Wrong model:** the same rows with the default `--expect-model qwen3-8b`: refused (480 rows of another model), exit 4.
- **(iii) Incomplete data** (2 P rows and 1 d1 row removed in a scratch copy): refused, exit 2; with `--after-rerun`, 38 tasks used and the 2 excluded tasks listed.
- **(iv) Tasks outside h40** (the window-replication rows added): refused, exit 2.
- **(v) Mock output** (2 tasks): refused (152 runs missing per arm), exit 2; with `--after-rerun`, 2 tasks, every effect 0, the sub-call accuracy path ran (276 single-question sub-calls with gold, 12 parsable echo replies), G3 not met. `tools/wrep_t2_decomposition.py` on the same output (pick restricted to the 2 tasks in a scratch copy): 8 pairs, T2 exactly 0, all checks passed.

**Cost (measured times) [Src]/[Hyp].** Model: `tools/m8b_cost.py` (sha256 prefix `307d2794ce02b702`); it reads only ids, statuses and `wall_secs`.
- **Measured [Src]:** Qwen3-4B on the same 480 runs: P 7,395.1 s, L 9,842.3 s, d1 14,024.6 s (means 46.2 / 61.5 / 87.7 s), 31,262.0 s in all. **Session overhead from version 16** with the 8B's own download and start: env 0.6 s + install 788.8 s (version 16) + download 78.6 s + vLLM start 165.0 s (Qwen3-8B, v2) + sanity 1.1 s + positive control 1.1 s = 1,035.2 s before the worker, 4.0 s after it: **1,039.2 s per session** (the 600 s of the earlier models is not used; version 15's whole setup took 222.1 s, so this is pessimistic).
- **Depth-0 ratio 1.37** (v2/v3, same tasks); **depth-1 ratio unknown** (scenarios below; the pilot measures it). **Degenerate turns:** an extra 383 s (v2's 4 turns at the 2,048-token cap in one of 20 depth-0 runs) added to a run with probability p, independently per run and arm; because 1.37 already contains that run, p > 0 on top of it counts it twice (deliberately pessimistic).
- **Table 1** (r0 = r1 = 1.37, p = 0; times × m; k = 2; 100,000 repetitions per session over its own task-seed blocks):

| × m | Session 1 (tasks 1–20): point / p50 / p90 / p99 GPU-h, all runs start | Session 2 (tasks 21–40): point / p50 / p90 / p99, all runs start | Point total |
|---|---|---|---|
| × 1.0 | 5.31 / 5.29 / 5.91 / 6.48, 100.0% | 7.16 / 7.10 / 8.28 / 9.38, 100.0% | **12.47** |
| × 1.5 | 7.82 / 7.79 / 8.72 / 9.57, 100.0% | 10.60 / 10.50 / 11.20 / 11.50 (cap), 70.4% (skipped p90 24) | 18.42 |
| × 2.0 | 10.34 / 10.29 / 11.16 / 11.32, 82.6% (skipped p90 9) | 11.19 / 11.17 / 11.41 / 11.50 (cap), 2.9% (skipped p50 48, p90 82) | 21.53 |

- **Table 2** (scenarios; r0 = 1.37, m = 1; point total GPU-h and the largest session p90 for k = 2 and k = 3; "qualifies" = every session's p90 ≤ 11.5 h and all runs start in ≥ 90% of repetitions):

| r1 | p | k = 2: point / max p90 | k = 3: point / max p90 | k by the rule's conditions |
|---|---|---|---|---|
| 1.37 | 0 | 12.47 / 8.28 | 12.76 / 5.76 | 2 |
| 1.37 | 0.05 | **15.03** / 9.65 | 15.32 / 6.66 | **2 (the rule at the prior)** |
| 1.37 | 0.15 | 20.13 / 11.23 (59.1% start) | 20.42 / 8.43 | 3 (> 20 GPU-h: STOP) |
| 2.0 | 0 | 14.93 / 9.96 | 15.22 / 7.05 | 2 |
| 2.0 | 0.05 | 17.48 / 11.15 (88.0% start) | 17.77 / 7.93 | 3 |
| 2.0 | 0.15 | 21.32 / 11.28 | 22.88 / 9.68 | 3 (> 20: STOP) |
| 3.0 | 0 | 18.83 / 11.27 (61.1% start) | 19.12 / 9.08 | 3 |
| 3.0 | 0.05 | 20.35 / 11.34 | 21.67 / 9.95 | 3 (> 20: STOP) |
| 3.0 | 0.15 | 22.37 / 11.36 | 26.78 / 11.19 (83.9% start) | none (STOP) |

  The rule uses p = 0.05; Table 2's other p values show the degenerate-turn risk. Point totals are capped per session where a session reaches its cap.
- **Session plan:** the pilot session (cap 1.5 h, expected 0.57 GPU-h); then, on GO, k = 2 (or 3) main sessions of at most 11.5 GPU-h each, pushed one at a time with approval; then at most one re-run session for missing runs (separate approval). Main sessions at the prior: about 15.0 GPU-h expected (sum of session p90 17.0), at most 23.0 GPU-h at the caps (k = 2) or 34.5 (k = 3, which needs more than one quota week).
- **Quota [Src]:** 24.04 of 30 GPU-h used in the week ending 2026-11-07 as of 2026-11-05 14:01 +07 (`HANDOFF.md` §4), 5.96 left: the pilot (at most 1.5 GPU-h) fits; the main sessions fall in the week ending 2026-11-14 or later. The quota is re-checked with `kaggle quota` before each push.
- **Budget:** Gap 1 GPU-h since 2026-10-26: 49.64; about 65.2 expected after the pilot and the main sessions at the prior. STOP RULE criterion 2 does not apply (G2 detected).

**Limits.** One additional model, Qwen3-8B in non-thinking mode, at fp16 on T4 ×2; one length (16K), one read budget, trec_coarse only (2 context windows). A second model of the same family is a narrow test of model dependence. The two models differ in size, training (instruct-only vs hybrid) and speed at once, so a difference between them cannot be attributed to any one of these. The 8B's noise is unknown, so the MDE is a reference only. The pilot measures time on 5 runs of other datasets; the cost rule floors the ratios at 1.37 and adds degenerate turns to cover that. R9 is a difference from all 4B runs, harmless for runs below the old thresholds (above). [Syn]

**Approval of 2026-11-06 (project lead; mentor review pending).** The design, pilot, pilot → main session rules, R9, runner variants, checks, confirmatory tests, mechanism prediction and registered reading, readings, data rules, exploratory measures, analysis script and cost above are APPROVED **without changes**; the text above is kept as written (its status paragraph describes the state before approval). The pre-registration time is commit `2b3c65c`, which added this section; no Qwen3-8B run of this experiment precedes it. Its sessions are pushed from that commit's runner variants (sha256 above), never from a later runner file. **No Kaggle push is approved yet:** the pilot, each main session and any re-run session need their own approval. [Src] project lead

**Outcome of the pilot (recorded 2026-11-06; Kaggle version 17, the one approved push of this experiment so far; 1.18 GPU-h against an estimate of 0.57 and a cap of 1.5): STOP by C2, C3 and C8; no main session.** `tools/pilot8b_report.py` ran once on the version-17 output (exit 3; `experiments/rlm-repro/outputs/pilot8b_report.txt`). The pre-registration above is unchanged. The rule applied, as written: "**STOP and report to the project lead** if any condition fails: no main-session push; the project lead decides; a changed design (other k, cap, runs, settings) would be a new pre-registration." [Src] `experiments/rlm-repro/LOG.md`, "Second-model pilot = Kaggle version 17"
- Rule, as written: "**C2 no thinking:** 0 think tags in the sanity reply; ≥ 1 in the positive control; sanity prompt of 28 tokens; 0 root and 0 sub-call responses with a tag in the 5 runs; 0 tagged stress replies." Measured: sanity reply 0 tags, positive control 1 tag, sanity prompt 28 tokens; responses with a tag in the executed runs: root 0 of 20, sub-call 0 of 0; **stress replies with a tag: 6 of 20** → STOP.
- Rule, as written: "**C3 runs:** all 5 runs executed, status `ok` or `TimeoutExceededError`; no score recorded." Measured: **2 of 5 runs executed** (P and L of task 414040039, both `ok`, no score recorded). The first depth-1 run (task 414040039, seed 1) was still in its 7th iteration when the bootstrap stopped the worker at its deadline (that iteration about 3,400 s; vLLM served 192 requests in it with at most 1 running at a time); the two other depth-1 runs never started → STOP.
- Rule, as written: "**C8 cost:** the session rule below gives k ∈ {2, 3} and a point estimate ≤ 20 GPU-h." Measured: no executed depth-1 run, so no depth-1 time ratio, **no k and no cost estimate** (depth-0 ratio 1.31 from the 2 executed runs) → STOP.
- C1, C4, C5, C6 and C7 hold as computed by the script (C7: see note (b)).
- [obs] (a) All 6 think tags were in stress replies forced to full length (`min_tokens` = `max_tokens` = 1,024); 0 of the 20 natural root responses had a tag.
- [obs] (b) C7 ("**C7 run time:** no run longer than 1,020 s (the start guard).") missed the stopped depth-1 run: that run has no result row, and the script checks only the rows (the run lasted at least about 3,400 s). For the same reason that run's root and sub-call responses are not in C2's counts.

**Decision recorded 2026-11-09 (the mentor's review of Report 04 (English translation of the mentor's reply, relayed by the project lead; received 2026-11-07; Report 04 is not in this repository [Unv])).** The experiment stops after the pilot (STOP above); no main session is run. The redesign options c1 (depth 0 only) and c2 (replaying the 4B's sub-call prompts to the 8B) are not pursued now. The labels c1 (depth 0 only) and c2 (replay the 4B's single-question sub-call prompts to the 8B) come from the project lead's message to the mentor after the pilot [Src] project lead; Report 04 offered only options (a)–(d). c1 matches option (3) of the pilot diagnosis in LOG.md; c2 is not among options (1)–(7). A second model is taken up only after the 16K findings draft, only if the remaining question is whether the phenomenon is specific to Qwen3-4B, and with the same tasks, prompts, budget and scorer; that would be a new pre-registration. No Kaggle push is approved. The pre-registration and the outcome above are unchanged. [Src] project lead

### 131K prompt effect on new windows (family "long-input window replication") — APPROVED 2026-11-06 without changes (project lead; mentor review pending); proposed earlier the same day
**Status.** Proposed by the agent on the project lead's request of 2026-11-06 (experiment (b) of the request; item (c) of [gap1-next-steps-draft.md](gap1-next-steps-draft.md), Draft C) [Src] project lead. **Not approved.** No Kaggle push before the project lead has reviewed this text and approved that push. The commit that adds this section is the pre-registration time; no run of this experiment precedes it. The contrast is H-131K's (L − P' = +10.0 points on 35 trec_coarse tasks, not detected), so the expected direction is known in advance. [Src]

**Question.** At 131K, the depth-0 prompt effect rests on 2 trec_coarse context windows: H-131K found L − P' = +10.0 points (p = 0.105, not detected), with window means 0.0 and +22.2. Does a depth-0 prompt effect appear on 8 new 131K context windows of the 4 datasets of the window replication? [Syn]

**Inventory, before the selection [Src]** (`tools/oolong_inventory.json`, read 2026-11-06): app_reviews, formality, negation and yahoo each have **exactly 2 windows at 131,072 tokens**, all in the test split (90021/90022, 60021/60022, 40021/40022, 50021/50022), none used by an earlier task set, 25 tasks each, of which 24–25 have an eligible answer type. The shards are test-00017 (app_reviews), test-00009 (formality), test-00004 + test-00005 (negation) and test-00021 + test-00022 (yahoo), 227 MB in all; local copies at revision `81d2f8d9…` match the inventory's LFS sha256. Enough windows exist, so the experiment can proceed.

**Cost first, then the draw.** The cost model (`tools/b131k_cost.py`, below) uses only H-131K's measured times and the measured overhead, no property of the drawn tasks; it was run, and its result recorded in `LOG.md`, before the selection rule's hash was recorded and before the draw (the lesson of the second-model pilot).

**Task selection (rule fixed before the draw).** The rule is in the docstring of `experiments/rlm-repro/tools/b131k_pick.py` (sha256 `1fbd36ef3e53196110501562c632fb6cc2685d02542c9165f2173d371aaf540b`, recorded in `LOG.md` before the draw and unchanged after it):
- Length 131,072 tokens; eligible answer types COMPARISON, LABEL, NUMERIC, USER (DATE and MONTH_YEAR excluded, as in `tools/window_pick.py`).
- **Datasets fixed, not drawn again:** the window replication's app_reviews, formality, negation and yahoo. Each must have exactly 2 unused windows at 131K (no inventory use and no id of the runner's current task sets in the window), each with ≥ 5 eligible tasks; otherwise the script stops without a draw.
- `random.Random(20261107)`: for each dataset in name order and each window in id order, `rng.sample(sorted eligible ids, 5)`: **40 tasks**. Run order: round robin over the 8 windows (position 1 of every window, then position 2, …).
- Result: ids only in `experiments/rlm-repro/tools/b131k_pick.json` (sha256 prefix `9bcfd8fd5ee337c7`). Answer types: COMPARISON 16, LABEL 12, NUMERIC 6, USER 6 (trec_coarse at 131K: COMPARISON 29, LABEL 7, NUMERIC 12, USER 2 of its 50 tasks; [results/window-inventory.md](../results/window-inventory.md)). Per window:

| Window | COMPARISON | LABEL | NUMERIC | USER |
|---|---|---|---|---|
| app_reviews 90021 | 2 | 1 | 0 | 2 |
| app_reviews 90022 | 2 | 2 | 1 | 0 |
| formality 60021 | 1 | 3 | 1 | 0 |
| formality 60022 | 1 | 1 | 2 | 1 |
| negation 40021 | 1 | 2 | 1 | 1 |
| negation 40022 | 0 | 2 | 1 | 2 |
| yahoo 50021 | 4 | 1 | 0 | 0 |
| yahoo 50022 | 5 | 0 | 0 | 0 |

**Design (identical to H-131K except the windows / tasks and the root instruction).**
- **Same as H-131K (version 10) [Src]:** Qwen3-4B-Instruct-2507 at revision `cdbee75…`; depth 0, all sub-call tools blocked; arms **P'** (`Pc`: arm P with the sentence "Each sub-LLM call can handle roughly ~100k tokens at once." removed from the library's metadata user message) and **L** (the library prompt with the orchestrator addendum); seeds 1–4; 40 tasks × 4 seeds × 2 arms = **320 runs**, scored, per task and seed P' then L back to back, task-major; the v5 settings (20,000-character cut, 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20); **`--max-model-len 65536`**, `--gpu-memory-utilization 0.90`, tensor parallelism 2, fp16; the same vLLM and client locks; the default start guard (900 + 120 s); dataset revision `81d2f8d9…`, shard sha256 check fatal; the client timeout of 600 s; `Connection: close` and a seed on every request; `enable_thinking` false on every request (no effect for this model). System prompts: P' = P's (`25241076648a8d40`), L `64ba1c0e5543f4f4` (mock dry run).
- **Different by design:** the windows and tasks (4 datasets of the test split, 2 windows each, 5 tasks per window, the answer-type mix above), their 6 shards, and the **dataset-neutral root instruction** of the window replication (`question_instruction`, text identical to the version-15 runner's; test B3). The instruction is the same for both arms, so it does not enter L − P' by construction, but absolute scores are not comparable with H-131K's (as in the window replication's approval note).
- **R9 is off,** so the timeouts are H-131K's: client 600 s and the library's 300 s socket timeout, which depth 0 never uses because sub-calls are blocked before the socket. R9 is not needed: in H-131K no root turn took longer than 99.5 s (1,550 turns, version 10 and fill-in), far below 600 s. [Src]
- **Recording-only differences in the runner** (no effect on any run): per-run think-tag counts, depth-0 root calls at the 2,048-token cap, the timeout values in force; the sanity check's tag count (fatal only if the reply carries a think tag). The positive thinking control is off, because this model has no thinking mode (H-131K's sanity check had none). **Run-level equivalence [Src]:** against the same scripted mock, the H-131K runner (`caac362ea7d05c1d`) and this runner send byte-identical request bodies (20 requests) and record identical runs for 2 H-131K tasks × seed 1 × P', L (test B2); the 40 H-131K tasks load identically (B1).

**Runner** `experiments/rlm-repro/kernel/run_rlm.py`, sha256 **`a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241`**, pushed as committed (session line `M8B_SESSION = "b131k"`) with `--timeout 41400`; it replaces `3d207272407ffc62`, the second-model state. **The second-model runner variants are not changed:** they are pushed from commit `2b3c65c`, and their six sha256 are rebuilt from that commit's file by the one-line replacement (test A7); this file is none of them. Changes against `3d207272407ffc62`:
- The session line `M8B_SESSION` moved next to `MODELS` (it must precede `start_vllm`, whose default `--max-model-len` is bound at definition); value `"b131k"` sets `MODELS` = Qwen3-4B-Instruct-2507 at `cdbee75…`, `MAX_MODEL_LEN = 65536`, `R9_ON = False` (client timeout 600 s; the R9 context is not entered), `THINK_CONTROL = False`, and one phase (output `b131k/`, depth 0, arms `Pc,L`, seeds 1–4, task set `b131k`, scored, no run list, cap 41,400 s). The second-model values and code are kept unchanged but are never pushed from this file.
- Task set `b131k` (`OOLONG_IDS_B131K`, `B131K_DATASETS`), its `TASK_LENGTHS` and `TASK_GROUPS` (test, dataset, 131,072), shard groups `OOLONG_GROUP_SHARDS` and reference sha256 `OOLONG_SHARD_SHA256S` for the 6 shards (from the inventory). Every earlier group, shard hash, task group and task set is unchanged (test A5).
- Rows and `env.json` record the timeouts in force (`r9.on`, 300 / 600 s) and `think_control`.
- Output downloaded to `outputs/b131k/` (rows in `outputs/b131k/b131k/results.jsonl`, trajectories and the vLLM log: git-ignored by the existing rules).

**Checks before any GPU run [Src].**
- `tools/test_b131k_runner.py` (new, sha256 prefix `5370e430d463176d`): **13 / 13 pass.**
  - A (constants): the session, model, window and timeouts above; the phase, cap and worker command; the task set and datasets = `tools/b131k_pick.json`, no b131k task in another task set; the 4 new groups and 6 reference hashes = the inventory, every earlier group, hash, task group and task set of the second-model runner unchanged; the run order (320 runs, per task and seed P' then L); the second-model variants rebuilt from `2b3c65c` with their pre-registered sha256.
  - B (H-131K equivalence): B0 the H-131K runner from commit `f5652cb` has sha256 `caac362ea7d05c1d…`; B1 the 40 H-131K tasks load identically; B2 byte-identical request bodies and identical runs against the same mock; B3 the root instruction for the 4 datasets and trec_coarse equals the window replication's runner (`b306e293…`).
  - C (local shards): the 40 tasks load in order, the 6 shard hashes match, every root prompt starts with its dataset's instruction.
- **Mock dry run** (`tools/b131k_mock_check.py`, new, sha256 prefix `896e9fb4eaa23295`; the bootstrap's own worker command with an appended `--task-range 0:8`, the six local shards, `tools/mock_openai.py` with `MOCK_SCRIPT=long MOCK_MAX_MODEL_LEN=65536` and the request log): **7 / 7 pass.** 64 runs in the expected order, all `ok` and scored, model `qwen3-4b-instruct-2507`; timeouts 600 / 300 s recorded; 6 shards loaded with matching sha256; `enable_thinking` false, `Connection: close`, a seed and `max_tokens` 2048 on all 320 requests; P' with P's system prompt (160 root calls) and without the sub-LLM sentence, L with `64ba1c0e5543f4f4` (160) and the sentence; the dataset-neutral instruction in all 64 trajectories and the trec_coarse one in none; per-turn stdout records present (a 30,001-character turn); sub-calls blocked.
- Earlier tests on this runner: `test_r4_filter.py` 13/13, `test_subcall_errors.py` 13/13, `test_oracle.py` 17/17, `test_noisy_oracle.py` 18/18, `test_wrep_t2_decomposition.py` 15/15, `test_prepush_check.py` 14/14, `test_pilot8b_report.py` 18/18. Checks of earlier session constants fail as expected: `test_wrep_runner.py` 20/22 (A8 expects `MAX_MODEL_LEN` 32768; A6 assumes every task outside wrep40 is trec_coarse, which the new b131k tasks are not; the trec_coarse groups themselves are unchanged, test A5), `test_attr_runner.py` stops at A2 (version 16's run list; its prompt checks B1–B5 pass when run on their own), `test_m8b_runner.py` stops in part C (the second-model state). **On the file tree of commit `2b3c65c`** (the runner `3d207272407ffc62` and its tools, with this repository's outputs), `test_m8b_runner.py` 30/30, `test_pilot8b_report.py` 18/18 and `m8b_mock_check.py` 10/10 still pass.

**Confirmatory test (family "long-input window replication").** **C1 = L − P'** on the 40 tasks and seeds 1–4. Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test with the task as the unit (G1); mean score secondary (Monte Carlo, 200,000 flips, RNG seed 20261026). **The family has one test, so α = 0.05 and no Holm.** It is separate from the 16K family, "long input", "mechanism", "window replication", "attribution" and "second model".

**Pre-registered secondary (not part of the family's decision).**
- **Window level:** C1 with the **window** as the unit: per window, the mean over its complete tasks of the seed-averaged fully-correct difference; exact two-sided sign-flip test over the 8 window means (256 patterns; the smallest possible p is 2/256 = 0.0078).
- **Sign agreement:** the number of windows with the sign of the H-131K result (positive), with the numbers of opposite-sign and zero windows. Descriptive; with no zero windows and a symmetric null, ≥ 7 of 8 windows of one given sign has probability 9/256 = 0.035. [Syn]

**Pre-registered readings.**
- C1 **detected increase** (L > P'): a depth-0 prompt effect appears at 131K on new windows of other datasets (this model and setting); H-131K's direction holds there. **Not detected:** no prompt effect ≥ the MDE detected on these windows at 131K; an effect below the MDE may exist. **Detected decrease:** the prompt effect reverses on these windows; reported as such.
- **Task level vs. window level:** a task-level detection without a window-level rejection and with few windows of the same sign means the effect is concentrated in a few windows (tasks within a window share one context). Both levels agreeing supports a window-robust effect. [Syn]
- **MDE caveat:** about 13 points at 40 × 4 if the noise equals 16K depth-0 noise ([results/power-mde-16k.md](../results/power-mde-16k.md)); the noise and base rates at 131K on these datasets are unknown (H-131K's base rates on trec_coarse: P' 17.1, L 27.1 points). Not detected ≠ no effect.

**Data rules (as for the window replication; they replace H-131K's ambiguous wording).** A run counts with its recorded score whatever its status; the first executed copy of a run id is used; every executed row must carry the model `qwen3-4b-instruct-2507` (otherwise the script refuses, exit 4). A task is complete if all 8 of its runs were executed. If any of the 320 runs is not executed (missing or `skipped_budget`), the missing runs are re-run in **one** further session (ids embedded, `--only-run-ids`; a runner state prepared then, with its sha256 recorded before the push), which needs the project lead's approval; the analysis then uses `--after-rerun`. Without it the script refuses incomplete data (exit 2). There is no second re-run. Tasks still incomplete are excluded and reported; a window without complete tasks drops out of the window level. Rows of other tasks are refused (exit 2). **The analysis runs once.**

**Exploratory (no confirmatory claim; uncorrected).**
- Per-dataset and per-window effects; base rates per arm (fully correct per seed and seed-averaged, mean score); process measures per arm (turns, runs out of turns, characters printed per turn, seconds per run, timeouts, blocked sub-call attempts) with context overflows and root calls at the 2,048-token cap.
- **G4 binding counts per arm** (as `tools/h131k_exploratory.py`): tasks and runs in which a cut of 2,000 / 5,000 / 8,192 / 20,000 characters removes more than 10 characters of stdout in ≥ 1 turn (≥ 3 tasks = testable).
- **Scorer sensitivity:** C1 without the LABEL tasks whose gold label is a substring of another label of its dataset (1 of the 40 tasks; computed in memory, count only).
- Descriptive only, never tested against C1: the H-131K result (+10.0 points, trec_coarse, upstream instruction) and the window replication's 16K L − P on each of the 4 datasets (app_reviews +15.0, formality +25.0, negation −2.5, yahoo −12.5; note that the 16K contrast used P, this one P').

**Analysis script** `experiments/rlm-repro/tools/b131k_analysis.py` (sha256 prefix `9d78ce16caf04000`), written before any run. It reuses `stepa_analysis.py` (`8f9993b9696bb75b`) and `wrep_analysis.py` (`fc9376a78ac9870c`), both unchanged. Command after the run: `python -I tools/b131k_analysis.py --results outputs/b131k/b131k/results.jsonl --shards <the six 131K test shards>` (re-run rows appended as a second comma-separated file, with `--after-rerun`). Dry runs, meaningless as results by construction:
- **(i) Stand-ins:** H-131K's rows (P' and L, trec_coarse) with its 40 tasks split into 8 pseudo-windows of 5 by sorted id (scratch pick file) and shard validation-00007. Version-10 rows only: refused (33 runs missing, exit 2); with `--after-rerun`, 35 tasks: **C1 = +10.0 points, p = 0.104832** (= the confirmatory H-131K, p = 0.105; mean score p = 0.102954), base rates P' 17.1 and L 27.1, G4 counts at 2,000 / 5,000: 10 and 4 tasks (P'), 24 and 11 (L), all equal to the record. With the fill-in rows appended: 40 tasks, +10.0, **p = 0.097638** (= the 40-task H-131K sensitivity, p = 0.098).
- **(ii) Mock output** (8 tasks): refused (128 runs missing per arm), exit 2; with `--after-rerun`, 8 tasks, every effect 0; the window level, binding counts, the scorer sensitivity and the 16K comparison ran.
- **(iii) Wrong model** (the second-model mock rows, `qwen3-8b`): refused, exit 4. **(iv) Tasks outside the pick** (H-131K rows added): refused, exit 2.

**Cost (measured times; computed before the draw) [Src]/[Hyp].** Model: `tools/b131k_cost.py` (sha256 `5397ab11f5e0e077…`).
- **Measured [Src]:** H-131K (version 10 and its fill-in runs), 160 P' and 160 L runs: 10,166.5 s and 13,126.4 s (means 63.5 / 82.0 s; longest 958.5 / 370.9 s). **Overhead from version 16:** env 0.6 + install 788.8 + download 32.8 + vLLM start 110.0 (version 10 at 65,536: 100.0) + sanity 1.1 = 933.3 s before the worker, about 20 s in the worker for the 227 MB of shards (version 10 took 2.4 s for 72 MB) and 4.0 s after it.
- **Resampling [Hyp]:** 160 task-seed blocks (P', L) drawn with replacement, 100,000 repetitions, seed 20261107, with the cap and the start guard; run times × m; and the 16K dataset factors of the window replication (other datasets vs trec_coarse at depth 0: P × 1.12, L × 0.90), applied to P' and L.

| Scenario | Point GPU-h | Resampled p50 / p90 / p99 GPU-h | All 320 runs start | Runs left for the re-run (p50 / p90) |
|---|---|---|---|---|
| × 1.0 | **6.74** | 6.71 / 7.32 / 7.88 | 100.0% | 0 / 0 |
| × 1.5 | 9.97 | 9.93 / 10.85 / 11.18 | 95.4% | 0 / 0 |
| × 2.0 | 11.16 (74 skipped) | 11.16 / 11.24 / 11.50 (cap) | 0.5% | 49 / 76 |
| 16K dataset factors | 6.71 | 6.68 / 7.34 / 7.95 | 100.0% | 0 / 0 |
| 16K factors × 1.5 | 9.93 | 9.88 / 10.88 / 11.19 | 94.8% | 0 / 0 |

- **Cap 11.5 h** (`KAGGLE_BUDGET_S 41400`, push with `--timeout 41400`; **at most 11.5 GPU-h**): at 10.5 h, × 1.5 starts every run in only 63.9% of repetitions. Run times on these datasets at 131K are unknown [Unv].
- **Session plan:** one session; then at most one re-run session for missing runs (separate approval).
- **Second model and this experiment against the quota [Hyp]** (30 GPU-h per week, reset Saturday 00:00 UTC = 07:00 +07; 24.04 of 30 GPU-h used in the week ending 2026-11-07 as of 2026-11-05 14:01 +07, `HANDOFF.md` §4, not re-checked; order (c) then (b)):

| Item | Estimate GPU-h | Cap GPU-h | Planned week (ending) |
|---|---|---|---|
| (c) pilot | 0.57 | 1.5 | 2026-11-07 if pushed before the reset (5.96 left), else 2026-11-14 |
| (c) main sessions, k = 2 at the prior (k = 3 if the depth-1 ratio is about 2) | 15.03 (k = 3: 17.77) | 23.0 (k = 3: 34.5) | 2026-11-14 (k = 3: 2026-11-14 and 2026-11-21) |
| (b) | 6.74 | 11.5 | 2026-11-14 if ≥ 11.5 GPU-h are left after (c)'s sessions, else 2026-11-21 |
| **(c) + (b)** | **22.34** (k = 3: 25.08) | **36.0** (k = 3: 47.5) | |
| Week ending 2026-11-14, pilot in the week before (k = 2) | 21.77 of 30 (8.23 left for re-runs) | 34.5 > 30: (b) cannot also run at its cap | |
| Week ending 2026-11-14, pilot in the same week (k = 2) | 22.34 of 30 (7.66 left) | 36.0 > 30 | |

  The re-run sessions (at most one each for (c) and (b)) come out of what is left. At the estimates both experiments fit in the week ending 2026-11-14; at the caps they do not, so (b) is pushed only after (c)'s main sessions and only if at least 11.5 GPU-h remain that week. How Kaggle counts a session that spans the reset is unverified [Unv].
- **Budget:** Gap 1 GPU-h since 2026-10-26: 49.64; about 65.2 after (c) at the prior and about 72.0 after (b). STOP RULE criterion 2 does not apply (G2 detected).

**Limits.** One model (Qwen3-4B), one length (131K), one read budget, depth 0 only (a d1 arm would add about 12.4 GPU-h; draft plan), 4 datasets of one benchmark, all from the test split. The datasets differ from trec_coarse in label count, answer-type mix, root-prompt wording and possibly instance count per window [Unv], so a difference from H-131K cannot be attributed to any one of them. Tasks within a window share one context, so the task-level test treats correlated tasks as independent; the window-level secondary addresses this with only 8 units. One LABEL task has a label-substring collision in the upstream scorer (reported, not fixed). [Syn]

**Approval of 2026-11-06 (project lead; mentor review pending).** The inventory, the cost computed before the draw, the task-selection rule and its draw, the design, runner, checks, confirmatory test, pre-registered secondary, readings, data rules, exploratory measures, analysis script and cost above are APPROVED **without changes**; the text above is kept as written (its status paragraph describes the state before approval). The pre-registration time is commit `5015be1`, which added this section; no run of this experiment precedes it. Its session is pushed from that commit's runner (variant "b131k", sha256 above, built with `experiments/rlm-repro/tools/build_push_dir.py`), never from a later runner file. **No Kaggle push is approved yet:** the session and any re-run session need their own approval. [Src] project lead

**Push approval and postponement (recorded 2026-11-09).** On 2026-11-06 the project lead approved exactly one Kaggle push of this experiment (variant "b131k", `--timeout 41400`; `experiments/rlm-repro/LOG.md`, "131K prompt effect: approval recorded; HANDOFF updated"). It was not made: `kaggle quota` showed 4.78 GPU-h left that week, below the 11.5 h cap, and the project lead then stopped the wait for the quota reset. After the mentor's review of Report 04 (English translation of the mentor's reply, relayed by the project lead; received 2026-11-07; Report 04 is not in this repository [Unv]), in which both 131K directions come later, the push is **postponed and unused**; no Kaggle push of this experiment is approved. The pre-registration above (commit `5015be1`) and its approval paragraph are unchanged. [Src] project lead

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

### Second model, redesign (c'): Qwen3-8B at 16K with an enforced task limit — APPROVED 2026-11-10 (project lead); proposed 2026-11-09
**Status.** Proposed by the agent on the project lead's request of 2026-11-09, after the mentor's review of Report 04 (received 2026-11-07): a second model only after the 16K findings draft (committed in `66ed8b8`), only if the remaining question is whether the phenomenon is specific to Qwen3-4B, and with the same tasks, prompts, budget and scorer [Src] [decision-log.md](decision-log.md). **Not approved; no Kaggle push.** The project lead is waiting for the mentor's answer; the commit that adds this section (and only this experiment's rules) will be the pre-registration time, and the approval will be recorded in a separate commit. No run of this design precedes it. The pre-registration of commit `2b3c65c` ("Second model, Qwen3-8B at 16K") is not edited; its pilot (Kaggle version 17) gave STOP by C2, C3 and C8, because the 8B root sent one sub-call per context line in a loop (192 sequential sub-calls in one iteration, about 17.7 s each), and the library checks its 900 s task timeout only between iterations ([LOG.md](../experiments/rlm-repro/LOG.md), "Second-model pilot: outcome recorded; diagnosis"). [Src]

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout), and v1 has only 5 tasks; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] CLAUDE.md

**Kept exactly as in `2b3c65c`** (section "Second model, Qwen3-8B at 16K" above) [Src]:
- **Model:** `Qwen/Qwen3-8B` at `b968826d9c46dd6066d109eabc6255188de91218`, non-thinking (`enable_thinking` false), vLLM 0.8.5.post1 on T4 ×2, `--max-model-len 32768`.
- **Tasks and seeds:** the 40 h40 tasks (trec_coarse 16K, 2 context windows), seeds 1–4.
- **Arms:** P and L at depth 0 (sub-calls blocked), d1 at depth 1 (library prompt, all depth-1 patches R4, R5, R6, R8 and the sub-call error records); 480 runs, run ids as in v5 and Step A.
- **Prompts:** P (adapted Zhang App. C (2), as implemented; system-prompt sha256 prefix `25241076648a8d40`) and L / d1 (the library's default prompt; `64ba1c0e5543f4f4`), with the library's metadata message.
- **Read budget and limits:** 20,000-character cut, 12 iterations, root `max_tokens` 2048, sub-call `max_tokens` 1024, task timeout 900 s; temperature 0.7 / top_p 0.8 / top_k 20.
- **R9:** sub-call socket timeout and client timeout 900 s.
- **Scorer:** the upstream OOLONG-synth scorer, unchanged.
- **Data rules:** as in `2b3c65c` (a run counts with its recorded score whatever its status; first executed copy of a run id; one re-run session for runs not executed, separate approval; incomplete tasks excluded and reported).
- **Confirmatory tests:** T1 = L − P and T2 = d1 − L, per task fully correct averaged over the 4 seeds, exact two-sided paired sign-flip test with the task as the unit, mean score secondary (Monte Carlo, 200,000 flips, RNG seed 20261026); **Holm over {T1, T2} in a new family "second model (c')"**, separate from every earlier family (the family "second model" of `2b3c65c` has no result and is not reused).
- **G3**, the **mechanism prediction and registered reading of T2** (by sub-call accuracy), the readings, the MDE caveat and the **exploratory measures**: as in `2b3c65c`; the analysis script `tools/m8b_analysis.py` (sha256 prefix `dc129e1aeca0dc6f`) unchanged, applied to the (c') main-session outputs (`outputs/m8b2_s1/`, …), after a dry run before the push.
- **Session caps of the main sessions:** 11.5 h (`--timeout 41400`), over contiguous task ranges (`m8b_task_ranges`); the number of sessions k is set by the rule of change 4 (k = 2, 3 or 4).

**Changes (only these):**
1. **Enforced task limit (runtime patch in the runner, no library file edited), depth 1 only.** At depth 1, once a run is past its task timeout (900 s), every sub-call that reaches the LM handler (`llm_query`, `llm_query_batched`, and each prompt of a batch when it is about to be sent, after the handler's semaphore) is answered at once with the fixed text "Error: task time limit reached; this sub-call was not sent.", without a server call. Requests already sent finish. The running iteration then ends, and the library's check before the next iteration (`rlm/core/rlm.py:363`, `RLM._check_timeout`) stops the run with `TimeoutExceededError`. **At depth 1 only**, that check is made on the runner's clock of the run, so no further iteration starts after the limit; at depth 0 (P, L) nothing is patched: no gate and the library's own timeout check (test M4). Root calls are not gated. **The clock:** in `run_one` one assignment `t0 = time.time()`, made before the run starts, serves both `wall_secs` (`time.time() − t0`) and the limit (deadline `t0 + 900 s`) (source check, test M5). The library's own clock starts later: measured on the mock (in-process, 3 runs) 0.374 s at most (the first run of a process; 0.0003–0.0008 s after it) [Src] test M5; on Kaggle it is not measured [Unv]. Recorded per run, counts only: `subcalls_limit_blocked` (these sub-calls are also among `subcalls_failed`, as they return an error string) and `task_limit_enforced_s` (900 at depth 1, none at depth 0). A run stopped by the limit counts with its recorded score (the data rule of `2b3c65c`). **No effect on any Qwen3-4B result at 16K** [Src] (`wall_secs` of every executed depth-1 run; the patch can act only after 900 s on the runner's clock, and the stricter timeout check only for a run whose runner-clock time exceeds 900 s): Step A 160 runs, max 884.9 s, p99 395.2 s (nearest rank), 0 runs ≥ 900 s; oracle 160 runs, max 894.4 s, p99 385.0 s, 0; noisy073 61 runs, max 147.6 s, p99 138.7 s, 0; noisy090 61 runs, max 150.9 s, p99 148.1 s, 0; window replication 160 runs, max 513.0 s, p99 220.2 s, 0. The longest, 894.4 s, stays below 900 − 0.374 = 899.6 s. **Consequence:** a run that reaches the limit lasts about 920 s (the limit plus about one sub-call in flight, 17.7 s per sequential call in version 17), at most about 1,123 s if a root call at the 2,048-token cap (about 205 s at 10 tokens/s) is in flight; the start guard of every (c') phase is therefore 1,320 s (900 + 300 + 120) instead of 1,020 s.
2. **Pilot conditions** (as in `2b3c65c`, "Pilot → main session rules", except):
   - **C2 no thinking:** 0 think tags in the sanity reply; ≥ 1 in the positive control; sanity prompt of 28 tokens; 0 root and 0 sub-call responses with a tag in the pilot runs. The stress batch's forced-length replies (`min_tokens` = `max_tokens` = 1,024) are reported with their tag count but are **not** a condition.
   - **C5 sub-calls:** 0 failed sub-calls in the pilot runs, **not counting** sub-calls answered by the enforced limit (`subcalls_failed − subcalls_limit_blocked`). (Changed because of change 1.)
   - **C7 run time:** no run longer than 1,320 s (the start guard of (c'); changed because of change 1); **a listed run without a result row counts as longer**.
   - **C8 cost:** replaced by the rule of change 4.
   - C1 (model, revision, session "cp-pilot"), C3 (all 7 runs executed, status `ok` or `TimeoutExceededError`, no score), C4 (0 context overflows) and C6 (stress batch: 20 of 20, 0 failed, chunk < 450 s, calibration measured) are unchanged in wording.
   - Reported without a condition: as in `2b3c65c`, plus per run whether the limit was reached (`wall_secs` ≥ 900 s or no row), `subcalls_limit_blocked`, and the stress replies' tag count.
   - Applied by `tools/cprime_pilot_report.py` (sha256 prefix `288f64c9938a823a`; process fields only, the field `score` only checked to be empty; exit 0 = GO, 3 = STOP, 2 = input error). Before it reads any data it checks the sha256 of every file it imports or reads from `kernel/` and `tools/` (`tools/cprime_cost.py` `28626e86f96795e1`, `tools/m8b_cost.py` `307d2794ce02b702`, `tools/pilot8b_report.py` `2d81b2a1a5dfd4cd`, `kernel/run_rlm.py` `a54e461d0b7376de`, `tools/cprime_pilot.json` `58fb39a10aec5c58`) against the values fixed in the script, and exits 2 naming the file(s) on a difference.
3. **New pilot (EXCLUDED from every analysis; no scores computed or read).** Tasks not in h40: `tools/cprime_prepare.py` (rule in its docstring; sha256 `6025daaff7fa724900f4de0e69b13940f5813f10412c2ba57c21ff22d7db0651`, recorded in `LOG.md` before the draw) extends the draw of `tools/m8b_prepare.py` item 1 (the same 9 eligible wrep40 tasks, `random.Random(20261106).sample(…, 5)`; the first 3 equal `tools/m8b_pilot.json`). Output `tools/cprime_pilot.json` (sha256 prefix `58fb39a10aec5c58`): 5 tasks, **7 runs**, seed 1: P and L at depth 0 on the first task, depth 1 on all 5 (Qwen3-4B version-15 times: depth 0 170.2 s, depth 1 514.8 s in all, max 220.2 s). **Number of depth-1 runs:** with a cap of 2.0 GPU-h (`KAGGLE_BUDGET_S 7200`, `--timeout 7200`), the version-17 setup 301.7 s, the 300 s save margin and the stress reserve of 1,200 s, the worker window is 5,398.3 s; the n-th depth-1 run must start before 5,398.3 − 1,320 = 4,078.3 s; with the two depth-0 runs (223.0 s in version 17) and every depth-1 run at about 920 s, 223.0 + (n − 1) × 920 ≤ 4,078.3 gives **n = 5** (at 1,123 s per run only 4 would start). Phase 2 is the stress batch of `2b3c65c`, unchanged. **The depth-1 run of task 414040039 at seed 1, which looped in version 17, stays in the pilot:** the task was drawn before anyone knew that it loops, and removing it after that result was seen would bias the estimated share of runs that reach the limit downwards. It is expected to reach the limit [Hyp].
4. **Pilot → main cost rule (fixed before the pilot; `tools/cprime_cost.py`, sha256 prefix `28626e86f96795e1`; parameters set by the project lead, 2026-11-10).** x = the number of the 5 pilot depth-1 runs that reached the limit (`wall_secs` ≥ 900 s, or no row); **f = x / 5 (point estimate)**; the one-sided 80% Clopper–Pearson upper bound of x / 5 is printed for reference only and plays no part in the decision. r0 = max(1.37, pilot depth-0 time ratio), r1 = max(1.37, the time ratio over the pilot depth-1 runs that did not reach the limit; 1.37 if none), each ratio against the same run ids' version-15 (4B) times; p = 0.05 degenerate turns (+383 s). Per main session (version-17 setup 301.7 s, 4.3 s after, start guard 1,320 s, cap 41,400 s), each run's 8B time = r0 × (4B time) at depth 0; at depth 1, 920 s with probability f or when r1 × (4B time) ≥ 900 s, otherwise r1 × (4B time); resampled over the session's own task-seed blocks (RNG seed 20261109, 20,000 repetitions). **k = the smallest of 2, 3 and 4** for which every session's 90th percentile is ≤ the cap and all its runs start in ≥ 90% of repetitions. **STOP and report** if no such k exists, or if the point estimate of the k main sessions together exceeds **STOP_GPU_H = 30 GPU-h**. **A GO authorises no push:** each main session still needs the project lead's approval of that push, as does any re-run session.

**Reading of T2 with the enforced limit (pre-registered; added 2026-11-10).**
1. **Reported in every case:** h = the number of depth-1 runs (of 160) with `subcalls_limit_blocked` ≥ 1, and the number of tasks with at least one such seed; h appears in the reading line of T2. Also reported (counts only): depth-1 runs with `wall_secs` ≥ 900 s and with status `TimeoutExceededError`.
2. **Reading:** "T2 is the effect of depth 1 under the declared 900 s budget; runs stopped by the limit count with their recorded score, like every other run (h = <h> of 160 depth-1 runs reached the limit, in <t> tasks)." If **h > 16** (more than 10% of the 160 depth-1 runs), it adds: "T2 for Qwen3-8B is read as depth 1 under the 900 s budget; its comparison with Qwen3-4B (0 of 160 depth-1 runs at the limit) is confounded by the time limit."
3. **EXPLORATORY, selected sample:** T2 on the complete tasks where no depth-1 seed reached the limit (effect, up / down / tied). Which tasks remain depends on how depth 1 behaved, so this estimate is biased; it has no p-value and is not part of the reading above.
4. `tools/m8b_analysis.py` stays unchanged. h and the exploratory T2 come from `tools/cprime_limit_analysis.py` (sha256 prefix `226863504b5de464`; aggregates only; it imports nothing from `kernel/` or `tools/`, so its self-check list is empty), run after the pre-registered analysis.

**Runner variants** (built by `tools/cprime_build.py`, sha256 prefix `4c9432524a970ae0`, from the registered runner of `2b3c65c`, sha256 `3d207272407ffc62…`, with three text edits: the (c') block after the `PHASES` line, the limit in `run_one`'s context list, two row fields; the variants differ only in the line `CP_SESSION = "…"`; kernel/ and every registered variant unchanged). Registered in `tools/build_push_dir.py` (sha256 prefix `eddd1bbd71ce3ced`) with source "cprime", the sha256 and the `--timeout` below; the builder is read from `tools/` until the (c') pre-registration commit exists, and that commit is then to be pinned [OQ]; the registered sha256 guards the result in both cases.

| Variant | Phases | `--timeout` | sha256 |
|---|---|---|---|
| `cp-pilot` | the 7 pilot runs (`cppilot/`, start guard 1,320 s, 1,200 s kept for phase 2), stress batch (`cppilot_stress/`) | 7,200 | `038da6e04d8aad373faff1b28ccab26adb640288b843a1f6195ed988ae781d9b` |
| `cp-main-1-of-2` | h40 tasks 0–19, seeds 1–4, P, L, d1 (`m8b2/`) | 41,400 | `e4fdae2a484ee4d32022490eb273d6c45cb10eb60646f090b0d670505652fd0b` |
| `cp-main-2-of-2` | tasks 20–39 | 41,400 | `8e13295d119d736b0159fd623b7348f1ebbc7223466334a47f09b4a20f9d62b3` |
| `cp-main-1-of-3` | tasks 0–13 | 41,400 | `017b87e1b9940de05a361712322920130aa613890e2a7a76654285b8ae7fb327` |
| `cp-main-2-of-3` | tasks 14–26 | 41,400 | `92ea294c53969233b8cf7d2da486e68964e2f1a47b7f1aa4b295a595e7f3b597` |
| `cp-main-3-of-3` | tasks 27–39 | 41,400 | `4e40fb26f51158ee72d54b0f3e986a4a0026999d8d4ca5f93d5fc603066e2945` |
| `cp-main-1-of-4` | tasks 0–9 | 41,400 | `ff70d7572906182f02cc4bf45e7b119f203ab002aeb5459a9179612a9aed4152` |
| `cp-main-2-of-4` | tasks 10–19 | 41,400 | `88cf2565bbb95bf7af509c97718718211c95d32475eb978611f27a34203e422a` |
| `cp-main-3-of-4` | tasks 20–29 | 41,400 | `6c6345af8e31952dff03c14a1b90b75c4949546d4b0f94492bf8ba112f3a8f1c` |
| `cp-main-4-of-4` | tasks 30–39 | 41,400 | `9345fe34c91551683c8860ff05511003df6fb4cceb13ba8678919570518898f1` |

**Checks (local, mock server, no GPU) [Src]:**
- `tools/test_cprime_runner.py` (sha256 prefix `680204e73c233142`), **7 / 7 pass**: B1 the 10 variants build with the pinned sha256, differ only in the session line, and removing the three edits gives the registered runner byte for byte; B2 constants (pilot runs and tasks, caps, start guard, stress phase, main ranges cover h40 once for k = 2, 3 and 4, model, revision, R9, max_tokens, task timeout); M1 normal runs (d0 P, d0 L, d1 of one pilot task) give request bodies identical in order (sha256 of the canonical JSON, 7 requests) and result rows identical to the registered runner's except the two new fields; M2 a loop of 200 single sub-calls with the timeout scaled to 3 s stops at about 3.6 s with `TimeoutExceededError` (about 50 answered, the rest limit-blocked), while the registered runner runs to about 12 s; M3 a batch of 60 prompts (3 chunks of 20) is cut inside its second chunk (36 answered in order, 24 with the limit text, nothing else); M4 depth 0 untouched (with deadline None the library's methods are its own; P and L with a binding 0.5 s timeout give identical request bodies and rows, both stopped by the library's own check; tracebacks compared with the runner's own path and line numbers masked, and the elapsed time quoted in the library's timeout message masked, which differs between runs by timing alone); M5 the clock (one `t0` for `wall_secs` and the limit; offset of the library's start 0.374 s at most).
- `tools/test_cprime_pilot_report.py` (sha256 prefix `9b56bf7308c8f479`), **24 / 24 pass**: GO when every condition holds; STOP by the right condition for each of 18 single breaks (including a listed run without a row: C3 and C7); think tags only in the stress replies: C2 holds; failed sub-calls all answered by the limit: C5 holds; the cost rule for x = 0 … 5 equals the table below; a pinned file with a different sha256 gives exit 2 and names it, without reading data, and the unchanged files let the report run.
- `tools/test_cprime_limit_analysis.py` (sha256 prefix `76c556470ba79c43`), **6 / 6 pass** on synthetic rows: h, its tasks and the reading line at h = 0, 16 and 17 (the confound sentence only above 16); the exploratory T2 on the tasks without a limited seed (exact fractions); limit counts separate from `wall_secs` ≥ 900 s and timeouts; another model refused (exit 4), an incomplete task excluded; the self-check refuses a differing pinned file (exit 2).
- `tools/test_build_push_dir.py` (sha256 prefix `c699cb5b073bef94`), **14 / 14 pass** (the 7 earlier variants and the 10 (c') variants build with the registered sha256, metadata and `--timeout`; refusals N1–N10 as before, N11–N13 for the (c') variants).
- Mock pilot: both phases of `cp-pilot` against the mock (7 runs and the stress batch), then `tools/cprime_pilot_report.py`: STOP by C1 and C2 only, as expected (the bootstrap's `env.json`, `timings.json` and vLLM log exist only on Kaggle); C3–C8 computed on the runner's own output (x = 0, k = 2, 14.54 GPU-h).
- The mock has four options added for (c'), all off by default (`MOCK_SCRIPT=loop`, `MOCK_SCRIPT=loopbatch`, `MOCK_SUB_DELAY`, `MOCK_LOG_BODY`; `tools/mock_openai.py` sha256 prefix `e78ca63bedc2b6a3`). Earlier tests: unchanged results, including the known failures of tests whose session constants changed later (`test_attr_runner.py` A1, `test_wrep_runner.py` A6 and A8, `test_m8b_runner.py` on the working-tree runner, which holds the 131K state).

**Cost [Hyp]** (`tools/cprime_cost.py`; r0 = r1 = 1.37; 920 s per run that reaches the limit, 1,123 s in brackets):
- **Pilot:** 0.46 (0.47) GPU-h if 5% of its depth-1 runs reach the limit, 0.67 (0.74) at 25%, 0.94 (1.08) at 50%, 1.48 (1.77) if all do; cap 2.0.
- **Rule outcome by the pilot count x** (STOP_GPU_H = 30; the 80% upper bound for reference only):

| x of 5 | f = x / 5 | 80% upper bound (reference) | k | Point estimate, main (GPU-h) | Sum of session p90 (GPU-h) | Decision |
|---|---|---|---|---|---|---|
| 0 | 0.0 | 0.275 | 2 | 14.54 | 16.41 | GO |
| 1 | 0.2 | 0.490 | 3 | 21.76 | 25.14 | GO |
| 2 | 0.4 | 0.673 | 3 | 28.87 | 32.62 | GO |
| 3 | 0.6 | 0.831 | 4 | 36.09 | 40.29 | STOP (> 30) |
| 4 | 0.8 | 0.956 | none | — | — | STOP (no k ≤ 4) |
| 5 | 1.0 | 1.000 | none | — | — | STOP (no k ≤ 4) |

- At x = 2 the point estimate (28.87) is below the threshold but the sum of the session 90th percentiles (32.62) is above it [Src]; the rule uses the point estimate.
- **Quota:** the pilot fits one week's 30 GPU-h; the k = 2 to 4 main sessions (at most 11.5 GPU-h each, at most two per week) fall in later weeks; the 131K session (`5015be1`) stays postponed.

**Limits.** The enforced limit can lower the 8B's depth-1 score below what it would reach with more time: this is part of the declared budget (the 900 s task timeout of the 4B runs, now enforced), not a "natural" recursion effect [Syn]. The share of runs that reach the limit is measured on the pilot's tasks, which come from other datasets (the window-replication datasets, test split), while the main sessions use trec_coarse, so the true share there can differ; and an estimate from 5 runs is very coarse [Syn]. The library's clock offset on Kaggle is not measured [Unv]. One additional model of the same family; the limits of `2b3c65c` apply.

**Open questions for the project lead [OQ]:** the commit from which `tools/build_push_dir.py` reads the (c') builder once the pre-registration is committed.

**Approval of 2026-11-10 (project lead).** Approved by the project lead on 2026-11-10; the mentor (reply received 2026-11-11) endorsed a second model as a generalization check, to run AFTER the 128K read-budget experiment. No Kaggle push is approved. The pre-registration is commit `fb81372`, which added this section; the text above is kept as written (its status paragraph describes the state before approval). [Src] project lead

**Outcome of the redesign pilot (recorded 2026-11-12; Kaggle version 18): GO (C1–C8 hold); no main session is pushed.** Pushed on the project lead's approval of 2026-11-11, before the 128K read-budget experiment: that experiment is not pre-registered yet, and the pilot uses at most 2 GPU-h, so it does not take quota from it (`docs/decision-log.md`, row of 2026-11-11). Variant `cp-pilot` built by `tools/build_push_dir.py` from the files of `fb81372` (runner sha256 `038da6e04d8aad373faff1b28ccab26adb640288b843a1f6195ed988ae781d9b`, the registered value), `--timeout 7200`; pushed 2026-11-11 23:22:36–23:22:40 +07; session 2,096.9 s; **0.58 GPU-h** (cap 2.0). `tools/cprime_pilot_report.py` (unchanged since `fb81372`; its sha256 self-check passed) ran once, exit 0; output `experiments/rlm-repro/outputs/cppilot_report.txt`. The pre-registration above is unchanged. [Src] `experiments/rlm-repro/LOG.md`, "Second-model redesign pilot = Kaggle version 18"
- Rule, as written: "C1 (model, revision, session "cp-pilot"), C3 (all 7 runs executed, status `ok` or `TimeoutExceededError`, no score), C4 (0 context overflows) and C6 (stress batch: 20 of 20, 0 failed, chunk < 450 s, calibration measured) are unchanged in wording." Measured: C1 served qwen3-8b, 0 model errors, revision `b968826d…`, session cp-pilot; C3 7 of 7 runs executed (6 `ok`, 1 `TimeoutExceededError`), no score recorded; C4 0 context overflows; C6 20 of 20 completed, 0 failed, chunk 172.87 s (< 450 s), calibration measured → **OK**.
- Rule, as written: "**C2 no thinking:** 0 think tags in the sanity reply; ≥ 1 in the positive control; sanity prompt of 28 tokens; 0 root and 0 sub-call responses with a tag in the pilot runs. The stress batch's forced-length replies (`min_tokens` = `max_tokens` = 1,024) are reported with their tag count but are **not** a condition." Measured: sanity reply 0 tags, positive control 1 tag, sanity prompt 28 tokens; responses with a tag: root 0 of 55, sub-call 0 of 360; stress replies with a tag 6 of 20 (reported, not a condition) → **OK**.
- Rule, as written: "**C5 sub-calls:** 0 failed sub-calls in the pilot runs, **not counting** sub-calls answered by the enforced limit (`subcalls_failed − subcalls_limit_blocked`). (Changed because of change 1.)" Measured: 224 failed sub-calls, all 224 answered by the enforced limit; 0 counted → **OK**.
- Rule, as written: "**C7 run time:** no run longer than 1,320 s (the start guard of (c'); changed because of change 1); **a listed run without a result row counts as longer**." Measured: longest run 906.9 s; 0 listed runs without a row → **OK**.
- Rule, as written (C8, change 4): "**k = the smallest of 2, 3 and 4** for which every session's 90th percentile is ≤ the cap and all its runs start in ≥ 90% of repetitions. **STOP and report** if no such k exists, or if the point estimate of the k main sessions together exceeds **STOP_GPU_H = 30 GPU-h**." Measured: **x = 1** of 5 depth-1 runs reached the limit (task 414040039, seed 1: 906.9 s, `TimeoutExceededError`, 7 iterations, 338 sub-calls attempted, 114 answered by the sub-model, 224 by the limit), **f = 0.20** (80% upper bound, reference only: 0.490); depth-0 ratio 0.95 and depth-1 ratio (the 4 runs that did not reach the limit) 0.84, both floored to **r0 = r1 = 1.37**; **k = 3**; point estimate of the main sessions **21.76 GPU-h** (sum of the session 90th percentiles 25.14; cp-main-1-of-3 7.29, cp-main-2-of-3 6.87, cp-main-3-of-3 7.6) → **GO**.
- GO does not authorize a push; each main session needs the project lead's approval and runs after the 128K read-budget experiment.

**Outcome of the main sessions (recorded 2026-11-18; Kaggle versions 22, 23 and 24; analyses run once each on 2026-11-17): T1 NOT DETECTED, T2 NOT DETECTED [Src].** Each main session was pushed with its own approval of 2026-11-16 (`cp-main-1-of-3` version 22, 3.10 GPU-h; `cp-main-2-of-3` version 23, 4.04; `cp-main-3-of-3` version 24, 3.11; the last two pushed by the project lead). Together they executed 480 of 480 runs, each once (0 missing, 0 `skipped_budget`), so no re-run session was needed; 40 of 40 tasks complete; model qwen3-8b on every row. The registered text above and the section of `2b3c65c` are unchanged. `tools/m8b_analysis.py` (sha256 prefix `dc129e1aeca0dc6f`, unchanged) was applied to `outputs/m8b2_s1/`, `outputs/m8b2_s2/` and `outputs/m8b2_s3/` (`m8b2/results.jsonl` in each), as the paragraph above says; the command of `2b3c65c` names `outputs/m8b_s*/m8b/`, and the project lead approved the (c') paths before the run (`experiments/rlm-repro/LOG.md`, "Second model, redesign (c'): results recorded"). Outputs: `experiments/rlm-repro/outputs/m8b2_analysis.txt`, `m8b2_cprime_limit_analysis.txt`, `m8b2_t2_decomposition.txt`.
- Rule, as written: "**Holm over {T1, T2}:** the smaller p is tested at 0.025, the other at 0.05 only if the first is rejected." Measured: fully correct P 19.4, L 20.6, d1 16.9 points (seed-averaged); **T1 = L − P +1.25 points** (exact 5/4; 7 up, 5 down, 28 tied; exact p = 0.818359); **T2 = d1 − L −3.75 points** (exact −15/4; 0 up, 5 down, 35 tied; exact p = 0.062500). T2 tested first at 0.025: not rejected; T1 therefore not rejected → **T1 NOT DETECTED, T2 NOT DETECTED**. Mean score (secondary): T1 +1.3 (MC p = 0.634862), T2 −2.8 (0.153279).
- Rule, as written: "T2 is read as a recursion effect only if ≥ 5 of the 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds". Measured: 15 tasks → **G3 passed**.
- Readings, as written: T1 not detected: "no prompt effect ≥ the MDE detected for this model; G2 is not replicated with a second model at this power, and an effect below the MDE may exist." T2 not detected with G3 passed: "as in Step A, no recursion effect ≥ the MDE detected for this model." Registered accuracy reading: single-question sub-call accuracy 78.2% of 7,903 parsable replies (13,089 with gold; 60.4% parsable), band "sub-model like" → printed "T2 not detected; consistent with the 4B mechanism (band sub-model like: the 4B analogue is below the MDE)".
- Corrected 2026-11-18: 60.4% includes the 1,567 enforced-limit replies in the denominator; 68.6% (7,903/11,522) without them; see [results/second-model-cprime.md](../results/second-model-cprime.md).
- Reading of T2 with the enforced limit (`tools/cprime_limit_analysis.py`, unchanged): h = 9 of 160 depth-1 runs, in 8 tasks (≤ 16, so no confound sentence); printed "T2 is the effect of depth 1 under the declared 900 s budget; runs stopped by the limit count with their recorded score, like every other run (h = 9 of 160 depth-1 runs reached the limit, in 8 tasks)." Exploratory, selected sample (no p-value): T2 on the 32 tasks without a limited seed −75/16 points (printed "-3/64 = -4.6875 points"; label: `docs/open-issues.md` §10).
- Exploratory (uncorrected; no confirmatory claim): d1 − P −2.5 (p = 0.492188); comparison with Qwen3-4B: T1 8B − 4B −15.625 points (exact −125/8; p = 0.004762), T2 8B − 4B 0.0 (p = 1.0); by the reading "Between models" above, a detection for one model and not for the other is not a difference between the models. T2 decomposition (`tools/wrep_t2_decomposition.py`, unchanged, on the merged sessions): 114 pairs without a sub-call identical (contribution 0), 46 pairs with a sub-call −3.75; all checks passed. Post-hoc context-overflow sensitivity (planned in `4069955` before version 24 was downloaded): 3 P runs overflowed (3 tasks); without them T1 +25/37 (p uncorrected 1.0), T2 −150/37 (p uncorrected 0.0625).
- **GPU-h:** pilot 0.58 + main 3.10 + 4.04 + 3.11 = 10.83 (the rule's point estimate for the main sessions was 21.76).
- **Source:** [results/second-model-cprime.md](../results/second-model-cprime.md); `experiments/rlm-repro/LOG.md`, "Second model, redesign (c'): results recorded".

### Read budget × depth at 128K (131,072 tokens) (family "read budget") — APPROVED 2026-11-12 (project lead); proposed the same day
**Status.** Proposed by the agent on the project lead's request of 2026-11-12 (Step 6). The mentor's review of the 16K findings (received 2026-11-11) made this experiment priority 1, "to establish correctness"; it addresses the "information access" part of the research question [Src] [decision-log.md](decision-log.md), row "2026-11-11 (recorded; review received 2026-11-11)". **Not approved; no Kaggle push.** The commit that adds this section (and only this experiment's rules and tools) will be the pre-registration time; the approval will be recorded in a separate commit. No run of this design precedes it. The project lead has asked the mentor whether to use 40 or about 80 tasks; no answer yet [OQ]. This section registers **40 tasks**; the 80-task paragraph below is for reference only.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout), and v1 has only 5 tasks; none of them is used here. v4 is depth 0 only, at 16K; its 2,000- and 5,000-character limits were "untested" because they almost never cut output, so v4 says nothing about the 2,000 cut at 128K. Gap 1 is a hypothesis; novelty is not claimed. [Src] CLAUDE.md

**Question.** At 131,072 tokens, does the depth-1 advantage over depth 0 depend on how much REPL output the root reads per turn? If depth 1 helps because sub-calls give access to information the root cannot read, its advantage should grow when the root's read budget shrinks [Hyp].

**Kept exactly as in H-131K and Step A-131K** (sections "Option H at 131K" and "Step A at 131K" above) [Src]:
- **Model and server:** Qwen3-4B-Instruct-2507 at `cdbee75f17c01a7cc42f958dc650907174af0554`, vLLM 0.8.5.post1 on T4 ×2, `--max-model-len 65536` (also the sub-call window: 65,536 tokens, kept).
- **Data:** the 40 H-131K tasks (`experiments/rlm-repro/tools/oolong_pick_h131k.json`; trec_coarse, 131,072 tokens, validation shard `validation-00007-of-00009.parquet`, pinned and sha256-checked, mismatch fatal; 2 context windows), seeds 1–4.
- **Settings:** 12 iterations; task timeout 900 s, checked by the library between iterations only (not enforced, as in Step A-131K); root `max_tokens` 2048, sub-call `max_tokens` 1024; R9 off (client timeout 600 s, the library's 300 s socket timeout); depth-1 patches R4, R5, R6, R8 and the sub-call error records (all of Step A-131K); the library's default prompt with its metadata message for arm L and for depth 1; scorer unchanged.

**Arms.** New (320 runs, 160 per arm):
- **L-2k:** depth 0, arm L (library prompt, sub-calls blocked), REPL output cut at **2,000 characters** per turn.
- **d1-2k:** depth 1, library prompt, all depth-1 patches as Step A-131K, cut at **2,000 characters**.

Only the cut changes (the runner's existing `truncation_limit`, used since v4; run ids `oolong_<id>_d0_L2000_s<k>_L` and `oolong_<id>_d1_L2000_s<k>`). Reference arms at the 20,000-character cut, **reused, not re-run**:
- **L:** H-131K arm L (version 10 plus the version-11 fill-in runs).
- **d1:** Step A-131K (version 11 plus the version-12 re-run).

They are reused only if the determinism sample below passes.

**Determinism sample (decides whether the references may be reused).**
- **Draw:** `experiments/rlm-repro/tools/rb_prepare.py`. Its rule is in its docstring; its sha256 `2d43148c548b90e1bec154c6922b4054e8de23166808d80a5f023ca85513ab80` was recorded in `LOG.md` before the draw. It uses `random.Random(20261112)`, per session (half 1, then half 2) and arm (L, then d1), and calls `rng.sample(sorted eligible, 4)`.
- **Eligible runs:** reference runs of the half's tasks with a readable trajectory. One of the 160 H-131K arm-L runs has none (its trajectory file holds no iteration record); all 160 Step A-131K runs have one.
- **Result:** `tools/rb_runs.json` (sha256 prefix `4ea3405e180a9f98`) lists **8 L + 8 d1 run ids at 20,000**, 4 + 4 per session. Their sources:
  - session 1: L from version 10, d1 from version 11;
  - session 2: L 3 from version 10 and 1 from the version-11 fill-in, d1 from version 12.
- **Execution:** each session runs its 8 sampled runs again after their task's new runs.
- **Identical** means, as in the noisy-oracle experiment: the same (response, iterations, sub-calls attempted, score) **and** the same trajectory hash (sha256 of the root responses).
- **Passed** only if all 16 runs are present and identical in both senses.
- **If it fails:** no confirmatory analysis (the new arms' descriptive measures only). Any in-session reference run (L and d1 at 20,000 in the same sessions, 320 runs, about 17 GPU-h by the cost model below) needs a separate approval [OQ].

**Sessions.** Two sessions, split by task:
- `rb-1-of-2`: tasks 1–20 (task range 0:20).
- `rb-2-of-2`: tasks 21–40 (task range 20:40).

Both new arms of a task run in the same session. Within a session:
- the order is task-major: per task, cut and seed, depth 0 then depth 1, then the task's sampled reference runs;
- output `rb/`; cap 11.5 h (`--timeout 41400`);
- **start guard 4,500 s** (as version 12): no run starts within 4,500 s of the worker's deadline, and later runs are recorded as `skipped_budget`.

At most **one re-run session** for runs not executed (separate approval). The analysis runs **once**, on complete data or after that single re-run (`--after-rerun`). Session 1 holds 18 of the 18 window-8 tasks and 2 window-6 tasks; session 2 holds 20 window-6 tasks [Src] `tools/rb_analysis.py` `WINDOW8`.

**Confirmatory tests** (only if the determinism sample passed). Per task, fully correct (score 1.0) is summed over the 4 seeds. The test is an exact two-sided sign-flip test with the task as the unit. **Holm over {B1, B2} in a new family "read budget"**, separate from every earlier family.
- **B1, interaction:** I = (d1-2k − L-2k) − (d1 − L); per task an integer in [−8, 8]; effect = sum / (4 × tasks), in points.
- **B2:** L-2k − L.
- **Secondary:** the same with mean score (Monte Carlo, 200,000 sign flips, RNG seed 20261026).

**Conditions.**
- **G3 for d1-2k:** at least 5 of the 40 tasks with at least 1 completed sub-call in at least 2 of the 4 seeds. Otherwise depth 1 at the 2,000 cut is read as "availability, not use".
- **G4 for each new arm:** the 2,000 cut removes more than 10 characters (per turn, maximum raw stdout of a block − 1,999 > 10) in at least 1 turn in at least 3 tasks. Otherwise that arm's cut part is untested.

**Readings (pre-registered; printed verbatim by the analysis script):**
- B1 detected, positive: "B1 detected, positive: the depth-1 advantage over depth 0 is larger when the root reads at most 2,000 characters of REPL output per turn than at 20,000; part of the measured recursion benefit at 128K comes from information access."
- B1 detected, negative: "B1 detected, negative: the depth-1 advantage over depth 0 is smaller when the root reads at most 2,000 characters of REPL output per turn than at 20,000; the measured recursion benefit at 128K does not grow when the root reads less, so it is not explained by information access in the sense tested here."
- B1 not detected: "B1 not detected: no interaction of read budget and depth of at least the MDE (about 18 points at equal noise, 20.6 at 1.5 times the noise) was detected at 128K; not detected is not evidence of no effect."
- B2 detected: "B2 detected: the 2,000-character cut changes the depth-0 score (arm L) at 128K; L-2k - L = <x> points."
- B2 not detected: "B2 not detected: no change of the depth-0 score (arm L) at 128K of at least the MDE (about 13 points) by the 2,000-character cut was detected; not detected is not evidence of no effect."
- Added when G3 fails: "G3 not met for d1-2k: depth 1 at the 2,000-character cut is read as availability, not use."
- Added when G4 fails for an arm: "G4 not met for <arm>: the 2,000-character cut removed more than 10 characters in fewer than 3 tasks; the cut part of <arm> is untested."

**MDE** [Src] [results/power-mde-16k.md](../results/power-mde-16k.md), 40 tasks × 4 seeds:
- interaction (D2 row): **18.0** points at equal noise [17.4 mean score], **20.6** at 1.5× depth-1 noise [20.1];
- B2 (D1 row): **13.0** points.

These come from 16K depth-0 noise; **noise at 131K is unverified** [Unv].

**Exploratory** (no confirmatory claim; uncorrected p-values):
- d1-2k − d1;
- d1-2k − L-2k;
- the reference d1 − L (unrounded);
- binding counts at 2,000 and 5,000 for every arm;
- process measures per arm (turns, ran out of turns, characters per turn, time, sub-calls);
- sub-call statistics of d1-2k and d1, including context overflows and sub-call errors that report a maximum context length (counts only);
- per window (6 and 8; **confounded with session**, see "Sessions").

**Data rules** (as H-131K and Step A-131K):
- the first executed copy of a run id is used (files in the order given; `skipped_budget` rows are not executed);
- a run counts with its recorded score whatever its status;
- every row used must carry the model `qwen3-4b-instruct-2507`, otherwise the script exits 4;
- without `--after-rerun` the script refuses incomplete data, including a missing sampled run (exit 2);
- after the re-run, incomplete tasks are excluded and reported, and the determinism check needs all 16 sampled runs.

**Analysis script:** `tools/rb_analysis.py` (sha256 prefix `364145abc7418497`). Aggregates only.
- It reuses, unchanged:
  - `tools/stepa_analysis.py` (`8f9993b9696bb75b`);
  - `tools/stepa131k_analysis.py` (`3afe7dca32283c19`);
  - `tools/oracle_analysis.py` (`511d81fc13d45e27`, `holm`);
  - `tools/noisy_analysis.py` (`211b7b1cf4660af5`, `traj_hash`).
- Before it reads any data it checks the sha256 of these four modules and of `tools/rb_runs.json` and `tools/oolong_pick_h131k.json` (`8a8307d7255bf432`). On a difference it exits 2 and names the file(s).
- Rows of one arm are selected by depth, arm and `trunc_limit`, so the 2,000-cut rows and the sampled 20,000-cut rows of a session are never mixed.

**Runner variants.**
- **Builder:** `tools/rb_build.py` (sha256 prefix `f8a3a5d6ed531d37`). It reads the registered runner of `5015be1` (`a54e461d0b7376de…`, the "b131k" state: Qwen3-4B, 65536, R9 off, no thinking control) and adds one text block after the `PHASES` line. The block holds the session's phase and the run lists of `tools/rb_runs.json`, and sets `M8B_SESSION` to the variant, which `env.json` records.
- No library or kernel file is edited; the variants differ only in the line `RB_SESSION = "…"`.
- **Registration:** in `tools/build_push_dir.py` (sha256 prefix `40ea9a95bbff2f79`) with source "rb", like "cprime": the builder is read from `tools/` until the pre-registration commit exists, and that commit is then to be pinned [OQ]. The registered sha256 guards the result in both cases.

| Variant | Phase | `--timeout` | sha256 |
|---|---|---|---|
| `rb-1-of-2` | h131k tasks 0–19: 160 new runs (L-2k, d1-2k, seeds 1–4) + 8 sampled runs at 20,000 (`rb/`, start guard 4,500 s) | 41,400 | `178bbb52002785c9660c07fddff538ab814692d6591a07e6acacdb6052ad677a` |
| `rb-2-of-2` | tasks 20–39, as above | 41,400 | `3aa5832a223178d4560d8931897a8b7128614a9fd113a492bef85626f83b6c51` |

**Checks (local, mock server, no GPU) [Src]:**
- **`tools/test_rb_runner.py`** (sha256 prefix `63148c192347f443`), **8 / 8 pass**:
  - **B1, build:** both variants build with the pinned sha256 and differ only in the session line. Removing the block gives the registered runner byte for byte. `build_push_dir.py` registers the same sha256 with `--timeout 41400`.
  - **B2, constants:** model, 65536, R9 off, no thinking control, cap, phase, task ranges, start guard, and run lists = sample + 160 new ids. Every listed id is one the worker generates. The two sessions' new ids are the 320 distinct ids.
  - **E1–E4, equivalence:** task 17000206, seed 1, against the runners that produced the references. Root request bodies are identical in order (sha256 of the canonical JSON) and sub-call bodies identical as a multiset. Result rows are identical except `wall_secs` and fields added after those runners (counts and timeout settings). Coverage:
    - depth 0 arm L at 20,000 and 2,000 against the H-131K runner (`f5652cb`);
    - depth 1 at both cuts against the Step A-131K re-run runner (`f95684f`);
    - batched sub-calls (155 prompts) at 2,000 against `f95684f`;
    - both depths and cuts against the version-11 runner (`29f9f29`).
  - **D, scaled-down session:** the variant's own worker command on the half's first 4 tasks (33 runs). Exactly the listed ids ran, in the worker's order, all `ok`. The analysis reader finds 16 L-2k and 16 d1-2k rows, and the 2,000 cut binds in all 4 tasks of both arms.
  - **D2, start guard:** the guard is 4,500 s, not the default 1,020 s (deadline 4,490 s away: all skipped; 4,800 s: all run).
- **`tools/test_rb_analysis.py`** (sha256 prefix `32c746fef68b0d66`), **10 / 10 pass** on synthetic rows:
  - determinism passes: exact B1 = 1/8 and B2 = −1/4, Holm, readings verbatim;
  - determinism fails on the results (exit 3) and on the trajectory only (exit 3);
  - a sampled run missing (exit 2; with `--after-rerun` exit 3);
  - a new run missing (exit 2; excluded with `--after-rerun`);
  - another model (exit 4);
  - readings B1 negative, G3 and G4 not met, B2 detected;
  - self-check (exit 2, the file named, no data read);
  - `WINDOW8` equals the local metadata file.
- **`tools/test_build_push_dir.py`** (sha256 prefix `830887ff63fd2f90`), **17 / 17 pass**: the 19 variants build; N14–N16 are new refusals for rb variants.
- **Stand-in dry run of the analysis on real data** (meaningless by construction): H-131K arm P' as L-2k and Step A-131K d1 as d1-2k, both at 20,000. It gives:
  - B1 = L − P' = **+10.0** points and B2 = **−10.0**, exact p = 0.097638;
  - reference d1 − L = **+5.625** points, p = 0.222168;
  - d1-2k − L-2k = d1 − P' = +15.625, p = 0.021518.

  These are the values of [LOG.md](../experiments/rlm-repro/LOG.md) ("H-131K sensitivity analysis") and `results/stepA131k.md`. The binding counts at 2,000 are L 26 tasks (47 runs), d1 31 (55) and P' 10 (10).
- Earlier tests: unchanged results, with the known failures (`test_attr_runner.py` A1, `test_wrep_runner.py` A6 and A8, `test_m8b_runner.py` on the working-tree runner).

**Cost [Hyp]** (`tools/rb_cost.py`, sha256 prefix `cce0be88abc5ed0c`). Run times are the 20,000-cut times of the same task and seed (L mean 82.0 s, d1 mean 279.6 s, max 5,016.8 s). The run time at the 2,000 cut is **unknown** [Unv]. Session overhead is that of version 18: setup 593.7 s, 5.0 s after. Resampling uses the session's own 80 (L, d1) pairs, 20,000 repetitions, RNG seed 20261112.

| Session | Central (×1.0) point, GPU-h | Resampled p50 / p90 / p99 | All runs start | ×1.5 point (runs skipped) | ×1.5 all start |
|---|---|---|---|---|---|
| `rb-1-of-2` | 9.09 | 8.96 / 10.22 / 10.79 | 82.1% | 10.75 (57) | 2.8% |
| `rb-2-of-2` | 8.26 | 8.11 / 10.19 / 11.04 | 86.8% | 10.25 (85) | 23.1% |
| Both | **17.34** | sum of p90: 20.41 | — | 21.00 | — |

- **Cap:** 23.0 GPU-h for the two sessions; 34.5 with the one possible re-run session.
- **If run times grow by half,** most sessions leave runs unexecuted, and the re-run session becomes likely [Hyp].
- **Start-guard sensitivity:** at 5,400 s the central cost is the same, and the all-start shares are 77.3% and 84.0% [Src] `tools/rb_cost.py --guard 5400`.

**80-task option (reference only; not registered).** No further trec_coarse task exists at 131,072 tokens. The 50 tasks lie in the same 2 windows: 40 are the H-131K tasks, and the 10 others are the long-input pilot tasks, excluded from every analysis [Src] shard metadata, `tools/oolong_pick_pilot_long.json`.
- **Tasks:** 80 tasks therefore need 40 tasks of other datasets or lengths, for example the 40 drawn `b131k` tasks (4 datasets, 8 test-split windows at 131K) [Syn].
- **Runs:** for them no L or d1 reference exists, so all four arms are new: **640 further runs**.
- **Cost:** about **32.8 further GPU-h** at the H-131K mean times (48.9 at ×1.5), in at least 4 further sessions; with the 40-task design that is about 50 GPU-h, roughly two weeks of quota [Hyp] `tools/rb_cost.py`.
- **MDE:** not simulated. Scaling the 40 × 4 values by √(40/80) gives an interaction of about **12.7** points (14.6 at 1.5× noise) and B2 about **9.2** [Hyp]. Tasks of other datasets would also add between-dataset variation that this scaling ignores.

**Limits.**
- One model (Qwen3-4B), one length (131,072 tokens), one dataset in 2 windows, one cut pair (2,000 against 20,000).
- Large MDE (18.0 / 20.6 points for B1): a non-detection says little.
- References come from other sessions: the determinism sample checks 16 of 320 reference runs, not all [Syn].
- The interaction reading assumes the cut acts on the root's reading only; at depth 1 it also shortens what the root sees of sub-call answers printed in the REPL [Syn].
- Run time at the 2,000 cut is unknown [Unv].

**Open questions for the project lead [OQ]:**
1. 40 or about 80 tasks (mentor's answer pending; 80 needs another dataset or length and about 33 further GPU-h).
2. Start guard 4,500 s (as version 12) against the longest measured depth-1 run at 131K, 5,016.8 s. A depth-1 run that starts just before the guard can run past the save margin; 5,400 s is the alternative.
3. An in-session reference run if the determinism sample fails (about 17 GPU-h; separate approval).
4. The rule excludes reference runs without a readable trajectory from the draw (1 L run); this was fixed before the draw.
5. The commit from which `tools/build_push_dir.py` reads the rb builder once this section is committed.

**Approval of 2026-11-12 (project lead).** Approved by the project lead on 2026-11-12; the mentor set this experiment as priority 1 (reply received 2026-11-11). One Kaggle push of rb-1-of-2 is approved; rb-2-of-2 needs a separate approval. The pre-registration is commit `4aa1f51`, which added this section; the text above is kept as written (its status paragraph describes the state before approval). The project lead's decisions on the open questions:
1. 40 tasks; the 80-task option stays reference only.
2. The start guard stays 4,500 s.
3. If the determinism sample fails, the rule stands; an in-session reference run needs a separate approval.
4. The exclusion of the reference run without a readable trajectory from the draw is accepted (rule in the docstring of `tools/rb_prepare.py`, sha256 recorded before the draw; no score read).
5. The builder is not pinned to a commit; the registered sha256 is the guard, as for (c').

[Src] project lead; [LOG.md](../experiments/rlm-repro/LOG.md), "Read budget × depth at 128K: project lead's decisions on the open questions"

### Amendment (2026-11-13): enforced depth-1 limit and data rules after session 1 — APPROVED 2026-11-13 (project lead); proposed the same day
**Status.** Proposed by the agent on the project lead's request of 2026-11-13 (Step 8c), after session 1 (Kaggle version 19) and **before any result of the new arms was read**. Only process fields of session 1 were read: run ids, status, `wall_secs`, iterations, sub-call counts, the worker and kernel logs and the vLLM throughput lines. No score, response or effect of L-2k or d1-2k was read or computed. The section "Read budget × depth at 128K" above is not edited; this amendment replaces only the points it names. Not approved yet; the approval is recorded in a separate commit. [Src] [LOG.md](../experiments/rlm-repro/LOG.md), "Read budget × depth at 128K, session 1" and "session-1 sample check and run times"

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout), and v1 has only 5 tasks; none of them is used. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output. Gap 1 is a hypothesis; novelty is not claimed. [Src] CLAUDE.md

1. **Reason (process data only).** Session 1 wrote rows for 97 of its 168 listed runs. Those 97 runs used 15,962 s of the worker's 41,006 s. About 25,039 s went to one d1-2k run (task 17000224, seed 3), which never finished its iteration 9: during it vLLM served one request at a time, so the run was in a loop of sequential sub-calls. The library's 900 s task timeout is checked only between iterations, so it never stopped the run, and the bootstrap stopped the worker 120 s after its deadline. The run has no row, and the session's remaining 70 runs were not reached. [Src] LOG.md
2. **Enforced limit, depth 1 only (runtime patch in the runner; no library file edited).**
   - **Trigger:** a depth-1 run is past **5,400 s** on the runner's clock of the run, the clock of `wall_secs` (one assignment `t0 = time.time()` serves both).
   - **Effect:** from then on, every sub-call that reaches the LM handler is answered at once with the fixed text "Error: depth-1 time limit reached; this sub-call was not sent.", without a server call. This covers `llm_query`, `llm_query_batched` and each prompt of a batch when it is about to be sent. Requests already sent finish.
   - **Not changed:** the library's clock and timeout. `max_timeout` stays the 900 s task timeout, and the library's own check between iterations (`RLM._check_timeout`) acts exactly as in the reference runs. Since 5,400 s > 900 s, a run past the limit is stopped by that check as soon as its current iteration ends. Root calls are not gated. Depth 0 is not patched.
   - **Recorded per run:** `subcalls_limit_blocked` (count; these sub-calls are also among `subcalls_failed`) and `depth1_limit_s` (5,400 at depth 1, none at depth 0).
   - **Data rule:** a run that reaches the limit counts with its recorded score, by the existing data rule. **h** = the number of d1-2k runs that reached the limit; it is reported (point 7).
3. **No effect on the references or on session 1** [Src] `wall_secs` of every executed run; the limit could act only on a run longer than 5,400 s:

   | Runs | n | Max `wall_secs` (s) | Runs ≥ 5,400 s |
   |---|---|---|---|
   | d1 references (Step A-131K) | 160 | 5,016.8 | 0 |
   | L references (H-131K) | 160 | 370.9 | 0 |
   | Session 1, all rows | 97 | 4,329.7 | 0 |

   The one run of session 1 without a row is re-run under the amendment (point 5).
4. **Start guard 6,000 s** in every amended session: the 5,400 s limit, plus about one iteration after it, plus margin.
5. **Sessions.**
   - **Which runs:** the 239 runs without a row after session 1: the 71 of session 1's list and the 168 of session 2's list (`rb-2-of-2` is not pushed). By arm: L-2k 113, d1-2k 114, sampled L 6, sampled d1 6.
   - **Order:** the registered order (the worker's order over h131k tasks 0:40). The run that did not end, `oolong_17000224_d1_L2000_s3`, stays first.
   - **Packing:** by `tools/rba_prepare.py` (sha256 `606d4db3d846e64483bf3aed1851b33e9c336d2b8660d8b4855b5dd294500a53`; rule in its docstring; it reads only run ids, status and `wall_secs` of session 1). Each run counts at 1.3 × the mean `wall_secs` of its arm in session 1 (L-2k 75.01 s, d1-2k 257.93 s, sampled L 134.15 s, sampled d1 151.55 s); the run that did not end counts at the full 5,400 s.
   - **Budget per session:** 41,400 s − setup 214.3 s − 4.3 s after the worker (both measured in session 1) − 300 s save margin − 6,000 s start guard = 34,881.4 s of work.
   - **Result:** `tools/rba_runs.json` (sha256 `ea819e204741bdcf5c6b3dfdc733e217d587003e2f5cd082ccc4c27e2709f5b1`):

   | Session | Runs | L-2k | d1-2k | Sampled L | Sampled d1 | Expected work (s) | Expected GPU-h |
   |---|---|---|---|---|---|---|---|
   | `rba-1-of-2` | 138 | 65 | 66 | 3 | 4 | 34,844.7 | 9.74 |
   | `rba-2-of-2` | 101 | 48 | 48 | 3 | 2 | 21,692.7 | 6.09 |

   Each session needs its own approval of its push.
6. **Cost cap and missing data.**
   - **Cap:** the whole experiment is capped at **40 GPU-h**, including the 11.46 GPU-h of session 1. A session is pushed only if the GPU-h used so far by this experiment plus that session's cap (11.5) is at most 40.
   - **Projection:** 11.46 + 9.74 + 6.09 = 27.29 GPU-h expected; 34.46 if both sessions run to their cap.
   - **If runs remain after `rba-2-of-2`:** further amended sessions may hold them, by the same packing rule, each prepared and committed before its push and approved separately, within the cap.
   - **Existing data rule on incomplete data,** quoted verbatim from the section above: "without `--after-rerun` the script refuses incomplete data, including a missing sampled run (exit 2);" and "after the re-run, incomplete tasks are excluded and reported, and the determinism check needs all 16 sampled runs."
   - **What this replaces:** the amended sessions replace the "one re-run session" of the section above. The analysis runs with `--after-rerun` after the last amended session (or after a stop at the cap), on the files in this order: `outputs/rb_s1/rb/results.jsonl`, `outputs/rba_s1/rb/results.jsonl`, `outputs/rba_s2/rb/results.jsonl` (and any further session). Tasks still incomplete are excluded and reported, with their number n.
7. **Exploratory, reported after the analysis** (counts only, no test):
   - h = the number of d1-2k runs (first executed copy) with `subcalls_limit_blocked` ≥ 1;
   - the number of tasks with at least one such run;
   - for the d1 references, the runs with `wall_secs` ≥ 5,400 s (0, point 3).
8. **`tools/rb_analysis.py` is unchanged** (sha256 prefix `364145abc7418497`) and runs exactly once, after the last session.

**Runner variants.**
- **Builder:** `tools/rba_build.py` (sha256 prefix `12c6f14bf5451111`). It starts from variant `rb-1-of-2` (sha256 `178bbb52…`, checked) and makes three text edits:
  - the amendment block after the `PHASES` line;
  - the limit in `run_one`'s context list;
  - two row fields.
- The variants differ only in the line `RBA_SESSION = "…"`.
- **Registration:** in `tools/build_push_dir.py` (sha256 prefix `e4a0c77935ccbee8`) with source "rba" and the sha256 and `--timeout` below; not pinned to a commit; the registered sha256 is the guard.

| Variant | Phase | `--timeout` | sha256 |
|---|---|---|---|
| `rba-1-of-2` | 138 listed runs (`rb/`, task range 0:40, start guard 6,000 s, depth-1 limit 5,400 s) | 41,400 | `d6a5f8d6041a9ac5278341cde49a920d9c1edcb5ea58bc24a46cc7961a388c43` |
| `rba-2-of-2` | 101 listed runs, as above | 41,400 | `38562a174831f88134fcfbc65b25c989371a271a60a9f36d450ce27dd30a3c75` |

**Checks (local, mock server, no GPU) [Src]:**
- **`tools/test_rba_runner.py`** (sha256 prefix `0e1f5641cad6a545`), **7 / 7 pass**:
  - **B1, build:** both variants build with the pinned sha256 and differ only in the session line. Undoing the edits gives `rb-1-of-2` byte for byte. `build_push_dir.py` registers the same sha256 with `--timeout 41400`.
  - **B2, constants:** as `rb-1-of-2`, plus limit 5,400 s, start guard 6,000 s, task range 0:40. Inside the patch, `RLM._check_timeout` is the library's own; with deadline None nothing is patched.
  - **P, run lists:** the session lists are exactly the 239 runs without a row, in order, with no duplicate and nothing missing, and the run that did not end comes first.
  - **M1, normal runs:** depth 0 and depth 1 at 2,000 and 20,000, and batched sub-calls. Request bodies are identical to `rb-1-of-2`'s (168 in all; root calls in order, sub-calls as a multiset). Rows are identical except `wall_secs` and the two new fields.
  - **M2, loop of single sub-calls:** 200 sequential sub-calls with the limit scaled to 3 s.
    - With task timeout 2 s the run stops at the library's next check: `TimeoutExceededError`, 3.6 s; about 50 answered and the rest answered at once by the limit.
    - With task timeout 900 s the run is not stopped by the limit (the library's clock is untouched): status `ok`, with limit-blocked sub-calls, in 3.6 s.
    - `rb-1-of-2` answers all 200 sub-calls, in 12.1 s.
  - **M3, batch cut part-way:** a batch of 60 with the limit scaled to 4 s is cut inside a chunk: 36 answered in order, 24 by the limit.
  - **M4, depth 0:** untouched at a scaled limit.
- **`tools/test_build_push_dir.py`** (sha256 prefix `a3370f1556b57f14`), **19 / 19 pass**: the 21 variants build; N17 and N18 are new refusals.
- Earlier tests: see `LOG.md` (same day).

**Limits.**
- The limit can lower a d1-2k run's score below what it would reach with more time. This is part of the amended budget (5,400 s at depth 1), not a natural recursion effect [Syn]. h is reported.
- No reference run reached 5,400 s (point 3), so the references stand as if run under the same limit [Syn].
- The packing uses session-1 means; a further run that does not end costs at most about 5,400 s plus one iteration [Hyp].

**Approval of 2026-11-13 (project lead).** Amendment approved by the project lead on 2026-11-13, before any result of the new arms was read. One Kaggle push of the first amended session is approved. The amendment is commit `7af2d59`, which added this section; the text above is kept as written (its status paragraph describes the state before approval). The first amended session is `rba-1-of-2`; `rba-2-of-2` needs a separate approval. [Src] project lead

**Outcome of the read-budget experiment (recorded 2026-11-16; Kaggle versions 19, 20 and 21; analyses run once each on 2026-11-16): no confirmatory analysis; the results are exploratory [Src].**
- **Data:** sessions `rb-1-of-2` (version 19, 97 of 168 rows), `rba-1-of-2` (version 20, 138 of 138) and `rba-2-of-2` (version 21, 101 of 101). Together they executed 336 distinct run ids (320 new runs and 16 sampled reference runs), each once; 40 of 40 tasks are complete.
- **Rule, as written:** "Passed only if all 16 runs are present and identical in both senses." and "If it fails: no confirmatory analysis (the new arms' descriptive measures only)."
- **Measured:** 16 of 16 present, **14 identical** (8 of 8 depth-0, 6 of 8 depth-1; #05 and #14 differ), so the check failed. `tools/rb_analysis.py` (unchanged, sha256 prefix `364145abc7418497`) ran once with `--after-rerun` and exited 3. **No confirmatory analysis**; B1 and B2 are not tested at the registered level, and no Holm procedure applies.
- **Descriptive and exploratory**, by the follow-up plan committed before version 21's output was downloaded (`664900e`; `tools/rb_followup.py`, branch exit 3):
  - fully correct L-2k 3/10 (30.0 points), d1-2k 51/160 (31.875);
  - G3 35 tasks; G4 24 (L-2k) and 28 (d1-2k) tasks;
  - h = 1 depth-1 run at the 5,400 s limit, in 1 task;
  - exploratory and uncorrected: B1 = −3/80 (−3.75 points; 7 / 11 / 22; exact p 0.470627) and B2 = +1/80 (+1.25; 8 / 8 / 24; p 0.871399).
  These are not evidence for or against an effect at the registered level.
- **Diagnosis of the two differing sampled runs** (post-hoc, exploratory): #14 is a timing boundary of the library's wall-clock 900 s check; #05 has its first difference in a reply within a concurrent batched sub-call with an identical prompt. [Src] `experiments/rlm-repro/outputs/rb_sample_divergence.txt`; `LOG.md`, "Sample divergence diagnosis: results".
- **GPU-h:** 11.46 + about 7.60 (estimate) + 3.61 = 22.67 of the 40 GPU-h cap.
- **Source:** [results/read-budget-128k.md](../results/read-budget-128k.md); `experiments/rlm-repro/LOG.md`, "Read budget × depth at 128K: results recorded".

### Label-check pilot (family "label-check pilot") — APPROVED 2026-11-20
**Status.** APPROVED 2026-11-20 by the project lead, after the mentor's reply of 2026-11-20; Kaggle sessions 1 (cap 3 h) and 2 (cap 5 h) approved, one at a time. The commit that adds this section (with the files listed under "Tools") is the pre-registration time; no label-check reply exists before it. The B instructions (`experiments/rlm-repro/tools/labelcheck_templates.json`) were written before any reply and without reading any gold label, and are committed with this section. The open points of the draft were decided by the project lead on 2026-11-19 (prompts on Kaggle; gate8b; the designated sample; the answer-level threshold; the B instructions); the decisions are written into the text below. [Src]

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Question.** Can a check of single sub-call labels, without a root, correct the sub-model's labelling errors often enough to justify a full method experiment with a root? Three checks are compared on the same units: (A) the same prompt with new seeds (majority voting), (B) a fixed standard instruction, (C) a second model. This is a pilot at the label level, offline, not an end-to-end score. [Syn]

**Background [Src].** In S1 (Step A, Qwen3-4B-Instruct-2507, trec_coarse 16K, version 7), the parsable single-question replies were 72.0% correct (`experiments/rlm-repro/outputs/subcall_repeat_analysis.txt`, line 4). In the same-prompt subset (175 questions with one prompt under 2 seeds), mean pairwise agreement was 95.4%, and among the 41 questions with an error the wrong label was repeated in 80.5% (line 14). With gold-label replies in a bare-label format, the noisy-oracle dose-response was flat between q = 0.73 and q = 0.90 and steep between 0.90 and 1: fully correct 38.1 (sub-model), 41.9, 43.1 and 50.6 points over 40 tasks; noisy090 − noisy073 +1.2 points (p = 0.75); oracle − noisy090 +7.5 (p = 0.0059) ([results/noisy-oracle.md](../results/noisy-oracle.md), "Dose-response"). These results are exploratory and post hoc; they motivate the thresholds below. [Syn]

**Units and the original label [Src]** (`experiments/rlm-repro/tools/labelcheck_prepare.py`; rule of `tools/subcall_repeat_analysis.py`, unchanged):
- **Source:** the depth-1 rows of S1 (`outputs/stepA/results.jsonl`, arm "lib", first executed copy per task and seed; 160 runs, 40 tasks). A single-question sub-call is a completed sub-call whose prompt contains exactly one context question with a gold label (`kernel/run_rlm.py` `OracleTable`): 10,476 sub-calls, 9,625 distinct (question, prompt, seed) samples ([subcall_repeat_analysis.txt](../experiments/rlm-repro/outputs/subcall_repeat_analysis.txt), line 5).
- **Unit:** one unique context question (window, question) with a gold label that is reproduced from the shard (one label per question; no conflicting labels): **747 units**, all the questions of the 2 context windows (374 and 373), as recorded (747). Each question was asked in many runs with different root-written prompts (median 14 samples per question; line 22).
- **Designated original sample (decided 2026-11-19: kept):** per unit, the **first** single-question sub-call in run order (results-file order, then trajectory order). Its prompt is re-sent **verbatim**: the library records the prompt string of every sub-call (`rlm_calls[].prompt`) and sends it as the only user message (`third_party/rlm/rlm/clients/openai.py:95–96`); all 747 are strings. Seeds: 361 units from seed 1, 373 from seed 2, 13 from seed 4.
- **Original label:** the designated sample's reply, parsed with `tools/strategy_analysis.parse_label` against the lower-cased label set, as recorded; 4 units are unparsable and count as wrong.
- **Sampling, as in Step A:** temperature 0.7, top_p 0.8, top_k 20, max_tokens 1,024, `enable_thinking` false, per-request seed = the run's seed (runner of commit `c441fea`, `sub_sampling_args`); vLLM 0.8.5.post1, `--dtype half`, tensor parallel 2 on T4 ×2, `--seed 0`, `--max-model-len 32768` (`outputs/stepA/freeze_vllm-env.txt`, `env.json`).

**The three checks** (each gives one checked label per unit; the rule is fixed here, before any reply):
- **A — same prompt, Qwen3-4B, k = 5 new seeds** (1001–1005), sampling as above: majority voting. k = 5 is the smallest odd number that lets a 3-of-5 majority overrule one sample. With 95.4% same-prompt agreement and the 80.5% repetition of wrong labels in S1, more seeds are expected to change few further labels [Hyp]. 3,735 requests.
- **B — fixed standard instruction, Qwen3-4B, m = 3 instructions**, each sent once with seed 1001 (A's first seed). Each instruction is a fixed template with two slots, `{item}` (the context question, verbatim) and `{labels}` (the dataset's label names, sorted, comma-separated); every designated prompt already names all 6 labels (747 of 747). B is **not** a rewording of each root's prompt: the root's own prompt is replaced as a whole by a fixed standard instruction, because the root prompts differ from run to run and cannot be split into instruction, item and label list by a fixed rule (decided 2026-11-19). Only the templates (no dataset text) and the sha256 of the filled request list are committed. 2,241 requests.
- **C — Qwen3-8B** (revision `b968826d…`, non-thinking as in (c')), the designated prompt, the k = 5 seeds of A. 3,735 requests.
- **Checked label:** the plurality of the check's parsable replies when it is unique. **A tie for the top, or no parsable reply, keeps the original label.** Unparsable replies do not vote.

**Validity gates (read first).** gate4b: the designated prompts of **50 units** drawn by sha256 (the 50 smallest sha256("label-check gate 4b", unit id); the draw is fixed in `tools/labelcheck_units.json`) are re-sent to Qwen3-4B **with their original seeds**; the parsed label must equal the original label (unparsable equal to unparsable) in **≥ 48 of 50 (≥ 95%)**, with every gate request answered. gate8b: the same for Qwen3-8B, on 50 units drawn with the salt "label-check gate 8b", against the first S3 sample of each unit that is not the enforced-limit text (`outputs/m8b2_s{1,2,3}`, versions 22–24). **Rule (decided 2026-11-19):** if gate4b fails, nothing else is read and the failure is reported. If gate8b fails (and gate4b passes), **only C stops**: C counts as incomplete, enters Holm with p = 1 and is STOP; A and B are read. Rationale: in the recorded runs, repeats of an identical (prompt, seed) gave differing parsed labels in 1 of 851 collapsed repeats (S1) and 7 of 4,005 (S3) ([subcall_repeat_analysis.txt](../experiments/rlm-repro/outputs/subcall_repeat_analysis.txt), lines 5 and 9). Below 95%, the re-sent setting does not reproduce the original one, and no comparison with the original labels is valid. [Src]/[Syn]

**Measures per check (unit level; descriptive).**
- Parse rate of the check's replies (printed for every check).
- Accuracy of the original and of the checked labels (share equal to gold).
- Fixes **b** (original wrong → checked correct) and breaks **c** (original correct → checked wrong); fix rate b / (original wrong), break rate c / (original correct).
- Error overlap, per parsable reply: P(reply wrong | original wrong) against P(reply wrong | original correct); among units whose original label is a parsable wrong label, the share of parsable replies that repeat exactly that label, and the units whose checked label equals it.
- Unparsable replies, ties, and units without a parsable reply.
- **Answer level (S1 depth-1 runs):** the errors-only answer of commit `822da80` (gold labels on every in-scope line except the run's wrong parsed labels; scope rules and functions of `tools/subcall_repeat_analysis.py`, unchanged; 36 rule-resolved tasks, label-independent and excluded kinds left out). In each run, the run's parsed label of a question is replaced by the question's checked label wherever the check gives a unique plurality (otherwise the run's own label stays). Counted: runs whose errors-only answer is **fixed** (differed from the gold answer, now equal) and **broken** (equal, now differs). Self-check: without replacement, the recorded counts are reproduced (S1: argmax 2 of 2 runs, argmin 3 of 3, compare_two 12 of 29, count_one 15 of 16 runs differ; lines 81–84); otherwise the script stops. **The most runs a check can fix is 32** (the runs whose errors-only answer differs from gold, of the 50 runs with single-question sub-calls in rule-resolved tasks; printed by the self-check).

**Primary test (family "label-check pilot").** Per check, the **exact McNemar test** on the paired original / checked labels (two-sided binomial test of b against c with p = 1/2); **Holm over {A, B, C} at α = 0.05**. An incomplete check (a request without a reply, or C after a failed gate8b) enters Holm with p = 1. For orientation: with 50 discordant units, rejection needs b ≥ 34 (c ≤ 16) at rank 1 (0.05/3) and b ≥ 33 at rank 3 (0.05); with 120, b ≥ 74 and b ≥ 72. [Src] `tools/label_check_analysis.py` `mcnemar_exact`

**Decision rule (per check; written before any reply).**
- **GO** if all hold: (i) Holm rejects for the check, (ii) b > c, (iii) at the answer level, fixed − broken **≥ 14 runs** (of at most 32 that can be fixed).
- **STOP** otherwise, with the reason printed: not rejected; rejected with b ≤ c ("the check makes labels worse"); label gain detected but fewer than 14 net fixed runs; incomplete.
- **GO** means that the check goes on to a full method experiment with a root (a separate pre-registration). STOP means that the check is not taken further in this form. Both outcomes are possible for each check.
- **Why 14 runs (decided 2026-11-19).** The noisy-oracle curve says that label accuracy alone is not decision-relevant in the range a check can reach: raising accuracy from about 73% to 90% added +1.2 points (p = 0.75). The step from the sub-model to q = 0.73 (noisy073 − d1, recorded +3.8 points, exactly 6 runs of 160 = +3.75) was **not detected** (p = 0.213). The smallest end-to-end effect **detected** in the family "mechanism" is oracle − noisy073, recorded +8.8 points, exactly 14 runs of 160 = +8.75 points at 40 tasks × 4 seeds (0.0875 × 160 = 14), p = 0.000488. The recorded fully-correct values 38.1, 41.9 and 50.6 are 61, 67 and 81 runs of 160 (the only multiples of 1/160 that round to them). The errors-only answer is an upper bound for the effect of corrected labels on answers (it assumes that the root aggregates exactly), so a check that cannot fix at least 14 more runs than it breaks even in this upper bound is not expected to give a detectable end-to-end gain at 40 tasks × 4 seeds. A detected label-level gain is therefore not enough for GO. [Src] [results/noisy-oracle.md](../results/noisy-oracle.md), `experiments/rlm-repro/outputs/noisy_analysis.txt` lines 263–264; [Hyp]

**Limits.**
- **Not independent units.** The 747 questions come from **2 context windows**; they share the windows, the model and question types. The McNemar p-values assume independent units and are approximate.
- **One wording per unit.** The original label comes from one root-written prompt per question (the first in run order); another sample of the same question may carry another label.
- **B is a fixed standard instruction**, not a rewording of each root's prompt: it replaces the root's instruction, label descriptions and any extra text. **B has 3 replies per unit, A and C have 5**, so B's majority rests on fewer replies.
- **Low parse rate of the 8B.** In S3, 7,903 of 11,522 non-limit single-question replies were parsable (68.6%) (`docs/gap1-go-stop-rules.md`, "Corrected 2026-11-18"). C may therefore STOP because of the reply format (unparsable replies do not vote; a unit without a parsable reply keeps its original label), not because of the 8B's labels. The analysis prints each check's parse rate.
- **Question-level replacement.** The answer level uses one checked label per question for every run, whereas a method would check each run's own sub-calls. It is an upper bound under exact aggregation, not a run score.
- **Label level, offline, no root:** no end-to-end score, and no claim about what a root would do with the checked labels.
- **C** compares the 8B's majority with the 4B's original labels, on the 4B's prompts.

**Data rules.** The request list holds dataset text (prompts and items): `kernel_labelcheck/labelcheck_spec.json`, the built kernel `kernel_labelcheck/labelcheck_vllm.py` (spec embedded, zlib-compressed and base64-encoded, invisible to a text search) and the downloaded kernel output `outputs/labelcheck/` (model replies) are **never committed**. This commit adds them to `.gitignore` and to the file rules of `tools/prepush_check.py` (types "label-check spec", "label-check kernel", "label-check output"; tested in `tools/test_prepush_check.py` T15); they exist only on disk and in the archive, like `kernel_replay/replay_vllm.py` ([data-and-privacy.md](data-and-privacy.md)). **Decision of the project lead (2026-11-19): the prompts may be uploaded to Kaggle inside a private kernel, following the precedent of the replay kernel R1.** Committed: the templates, `tools/labelcheck_units.json` (unit ids as sha256 prefixes, designated seeds, prompt sha256 prefixes, gate flags, request counts, the spec sha256; no text, no labels), the code and the tests. Outputs hold aggregates only; the analysis scans its own output for label names and questions and stops on a hit.

**Tools** (sha256, as committed; all under `experiments/rlm-repro/`):
- `tools/labelcheck_prepare.py` `849f1701153d5f375c0933ca48f673fb41d19219ee3a46282fb57092c87dc5d5`: units, gate draws and request list (9,811 requests: gate4b 50, A 3,735, B 2,241, gate8b 50, C 3,735); spec sha256 `eafcd625a2e899d2cadac0e8d4155e2007b612cd7fbddb0261de5bd467d07d07` (3,614,311 bytes); reused files pinned (`tools/subcall_repeat_analysis.py` `b645c726…`, `tools/strategy_analysis.py` `aef765f4…`, `kernel/run_rlm.py` `a54e461d…`).
- `tools/labelcheck_templates.json` `5c9ecab09d7f3b379697e2960e5035f2e0d86059645cf057e561b09037f51826`: the m = 3 fixed standard instructions.
- `tools/labelcheck_units.json` `ce80bad932052b4f2c459e9f057c6454de9b877b356c69154cd6573e3be6d588`: the committed record of the inputs (no text).
- `kernel_labelcheck/labelcheck_src.py` `778c53b47f310bcfaa5233ccec34431f6cf40666aba176d725daafbdd8b3088d` and `tools/labelcheck_build.py` `da34a997b9de0e91bda8adbc0a872a9eb5563111d1ff8dda791ad0860c8154e3`: single-file kernel, with the helpers (`start_vllm`, `sanity_check`, `Timings`, the vLLM lock …) copied verbatim from `kernel/run_rlm.py` of commit `5015be1` (sha256 checked; the template's sha256 checked too); new private kernel `bnnguynhu/rlm-label-check`; at most 16 requests in flight (the library's `batch_max_concurrent`); request logging off; one retry on a transport error with the same seed.
- `tools/label_check_analysis.py` `fdfbc3dd3bd8bfc776e1bf3bbe22f3376e80f7dbf34077f68cdbfee74f028bde`: gates, measures and parse rates, McNemar, Holm, answer level, decision; `--self-check-only` checks the inputs and the answer-level self-check without reading any reply.
- `tools/test_label_check_analysis.py` `2781c8ee1f5024bb1559c3dc897418662ef60916addf2af1ca98ea5973f216f6`: 12 tests on synthetic data, all PASS (including the request path against `tools/mock_openai.py`, gate8b failing with gate4b passing, gate4b failing, and the threshold at 14 / 13 net runs).
- `tools/labelcheck_cost.py` `74fff5aea693d75c417d00b30d25badc0bda83b68e25777ad4fb7899d5425df7`: the estimate below.
- `tools/prepush_check.py` `491c2d0527853b04b0d246ba9807e41238cf88211a1dbfe94d5b592d8e5f2359` and `tools/test_prepush_check.py` `3aaff030114e7430af4cc6dda5f72e512760935046adbfb58fb394ddc908c616` (15 tests, all PASS): the three label-check file rules added.
- **Command after the download (run once):** `.venv/bin/python -I -B tools/label_check_analysis.py --shards '<scratch>/shards19/data/*.parquet' --replies outputs/labelcheck/labelcheck/replies.jsonl --out outputs/labelcheck_analysis.txt` (from `experiments/rlm-repro/`). Exit 0 = decisions printed (also when gate8b failed: C STOP); 3 = gate4b failed (gate counts only); 2 = input or self-check error.

**Cost [Hyp]** (`tools/labelcheck_cost.py`): Qwen3-4B 6,026 requests, Qwen3-8B 3,785; mean output tokens per single-question sub-call 100.0 (4B, S1) and 109.9 (8B, S3 without the limit text); generation throughput with 16 requests running 219.8 tokens/s (4B, Step A) and 137.9–257.1 (8B, versions 22–24; median of the session medians 167.6). Setup counts both models: one install (366.2 s; 788.8 s for the slowest recorded), then download and vLLM start for the 4B (31.4 + 115.0 s) and **again for the 8B (64.9 + 160.0 s)**: 738 s (1,160 s). **Point 1.66 GPU-h; upper 3.52 GPU-h** (twice the mean output tokens, the lowest 8B throughput, the slowest install). **Cap 4 h** (`KAGGLE_BUDGET_S` 14,400; push with `--timeout 14400`). The 4B phase keeps **6,600 s** for the 8B phase (8B upper: 6,258 s including its download and restart); the 4B phase then has 7,500 s (its upper: 6,418 s including the install). Requests not sent before a phase's deadline count as missing (the check is then incomplete).

#### Amendment 1 (2026-11-20, before any reply) — APPROVED 2026-11-20
**Status.** APPROVED 2026-11-20 by the project lead, after the mentor's reply of 2026-11-20; Kaggle sessions 1 (cap 3 h) and 2 (cap 5 h) approved, one at a time. No reply of the pilot exists (no Kaggle push was made), so the rules may still change. The text above is kept as registered in `017940f`; where this amendment differs, it replaces that text.

**Motivation (the mentor's reply of 2026-11-20, summarized) [Src].** A label check is worth trying, but not yet as the main method. A checker does not need errors that are independent of the sub-model's; what matters is that it corrects more of the errors that change an answer than it introduces. The mentor suggested three directions: a model of another family, a different way of doing the task (not only a different prompt wording), and a gold or human checker as an oracle. The primary criterion therefore moves from the label level to the answer level, B is dropped, and D, E and G are added.

**Checks after the amendment.**
- **A** (kept): same prompt, Qwen3-4B, seeds 1001–1005; majority voting; the baseline.
- **B** (dropped): the mentor's view is that changing only the prompt wording is not enough. `tools/labelcheck_templates.json` stays in the repository as registered and is no longer read.
- **C** (kept): Qwen3-8B, same prompt and seeds; a same-family comparison for D.
- **D** (new): a model of another family, the designated prompt, seeds 1001–1005, the same voting and tie rules as A and C, and the same sampling (temperature 0.7, top_p 0.8, top_k 20, max_tokens 1,024; without the Qwen-only `chat_template_kwargs`). **Model (chosen before any reply, from metadata only; no weights downloaded) [Src]:** `mistralai/Mistral-7B-Instruct-v0.3` at revision `c170c708c41dac9275d15a8fff4eca08d52bab71` (Apache-2.0; not gated on 2026-11-20; architecture `MistralForCausalLM`, served by vLLM 0.8.5.post1 through its Llama implementation; 7.25 B parameters; `--max-model-len 32768`; only the sharded `model-*.safetensors` files are downloaded, not the duplicate `consolidated.safetensors`). **Registered fallback**, used only if the primary cannot be downloaded, started or sanity-checked: `allenai/OLMo-2-1124-7B-Instruct` at `470b1fba1ae01581f270116362ee4aa1b97f4c84` (Apache-2.0; not gated; `Olmo2ForCausalLM`, supported by vLLM 0.8.5.post1; 7.30 B parameters; `--max-model-len 4096`, its maximum, which covers the sub-call prompts of at most 105 input tokens plus 1,024 output tokens). Every reply row records the served model. Excluded: Llama-3.1-8B-Instruct and Gemma-2-9b-it (gated: acceptance and a token needed; Gemma-2 is also reported to need bf16 for stable outputs [Unv]), Phi-3.5-mini / Phi-4-mini (about half the size of the 8B), GLM-4-9B-chat (custom license). **Gate D** (no earlier runs to compare with): every D request answered and ≥ 80% of D's replies parsable; if it fails, only D counts as incomplete.
- **E** (new; a different way of doing the task): Qwen3-4B **verifies** the original label instead of assigning one: one call shows the item, the label list and the original label, and asks for the original label if it is correct or the correct label from the list if it is not. The template (`tools/labelcheck_template_e.json`, slots `{item}`, `{labels}`, `{proposed}`) was written before any reply and without reading any gold label. For the 4 units whose original reply is unparsable there is no label to verify; they get the variant `template_no_proposed` (item and label list only). Seeds 1001–1005; the same voting and tie rules.
- **G** (new; offline, no GPU): a perfect gold checker on the S1 depth-1 runs of the answer level, with the errors-only answer of `822da80`. Three rules choose which labels to check, using observable information only: **G-all** checks every single-question label of a run; **G-named** checks only labels whose parsed label is one of the labels the task question names; **G-random** checks, in each run, as many labels as G-named, drawn by sha256 (salt "label-check G-random", run, unit id). Measured: checks made, runs fixed and runs broken (a partial check can break a run whose errors offset each other). Descriptive only; no test.

**Gates after the amendment.** gate4b as registered (failure: nothing is read). gate8b as amended by the project lead (failure: only C stops). Gate D as above. An incomplete check enters Holm with p = 1 and is STOP.

**Primary criterion (replaces "Primary test" and "Decision rule" above).** For each GPU check X in {A, C, D, E}, at the answer level (S1 depth-1 runs in rule-resolved tasks; at most 32 of the 50 runs can be fixed): **GO** if (i) fixed − broken **≥ 14 runs** (the reason recorded above is unchanged), and (ii) the **exact two-sided binomial test of fixed against broken** (p = 1/2) is rejected under **Holm over {A, C, D, E} at α = 0.05**, with fixed > broken. **STOP** otherwise, with the reason printed. The label-level McNemar test becomes a descriptive measure (printed, no Holm, not a decision input). New descriptive measure, **important errors**: at the line level, relevant errors (the gold or the wrong label among the labels the question names; the definition of `822da80`) corrected by the check, and relevant errors it introduces.

**Limits added.** The 50 runs come from 36 tasks over the same 2 context windows, so runs are not independent and the binomial p-values are approximate. D's model was chosen from metadata; its accuracy and parse rate on this task are unknown (hence its gate). E's prompt shows the original label, so E may tend to repeat it; that is the behaviour under test. A, C, D and E each have 5 replies per unit.

**Sessions and cost [Hyp]** (`tools/labelcheck_cost.py`, which checks the limits below and stops if one fails). Two Kaggle sessions, each with its own cap and push approval, pushed one at a time: **session 1** = gate4b, A, E (Qwen3-4B; 7,520 requests), cap **3 h** (`--timeout 10800`); **session 2** = gate8b, C (Qwen3-8B; 3,785 requests), then D (3,735 requests), cap **5 h** (`--timeout 18000`). In session 2 the 8B phase, install included, ends at most **8,500 s** after the start (upper estimate 7,047 s), which leaves 9,200 s before the 300 s saving margin, so at least **7,000 s** are kept for D (upper estimate 6,403 s). Point and upper estimates: session 1 **1.09 / 2.16 GPU-h**; session 2 **1.60 / 3.74 GPU-h** (D's tokens and throughput taken from Qwen3-8B; the upper bound includes one failed attempt of the primary before the fallback); both **2.69 / 5.90 GPU-h**. Quota on 2026-11-20 19:38 +07: 13.86 of 30 GPU-h used, reset 2026-11-21 00:00 UTC. Output folders: `outputs/labelcheck/s1/` and `outputs/labelcheck/s2/` (git-ignored, blocked by the pre-push check).

**Tools after the amendment** (sha256; under `experiments/rlm-repro/`): `tools/labelcheck_prepare.py` `773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563` (15,040 requests; spec sha256 `4822c47db11e6b4749d6edc77af7feeffb1b2dac096f2d02baea8a82d96076ee`, 6,371,322 bytes; the spec of `017940f` stays on disk as registered); `tools/labelcheck_template_e.json` `a3526621032e8651836fc2110e5d6a5641c3248575d92fe3dcc9ae886e9b6e5f`; `tools/labelcheck_units.json` `c6c5f29cc6366d89130ba8863ab82021503f504a3e0885c92a59d42ca138fabb`; `kernel_labelcheck/labelcheck_src.py` `7b28104b4135ff35878bf47ad9d9ac4fc2c738c7cb876eb6309bc86037831a31`; `tools/labelcheck_build.py` `e8b80972ec0ea06f6a62a3b5b50c26184144cddd691ae357072cb67b043a183b` (`--session 1|2`); `tools/label_check_analysis.py` `25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2`; `tools/test_label_check_analysis.py` `1535a5681577f8c59180f695239978a50022cd49355ea323607217cb99350268` (14 tests, all PASS); `tools/labelcheck_cost.py` `32123cbdd2215aa99358f99cfee532002cec8267067a12f1ad43e77d86081130`. `--self-check-only`: spec sha256 as registered; the recorded errors-only counts reproduced; 32 of 50 runs can be fixed.

**Command after both sessions (run once):** `.venv/bin/python -I -B tools/label_check_analysis.py --shards '<scratch>/shards19/data/*.parquet' --replies outputs/labelcheck/s1/labelcheck/replies.jsonl outputs/labelcheck/s2/labelcheck/replies.jsonl --out outputs/labelcheck_analysis.txt` (from `experiments/rlm-repro/`). Exit 0 = decisions printed; 3 = gate4b failed; 2 = input or self-check error.

#### Amendment 2 (2026-11-23, before any result is read) — APPROVED 2026-11-23
**Status.** APPROVED 2026-11-23 by the project lead; Kaggle session 3 (cap 3 h) approved. Amendment 1 and the text above stay as registered; this amendment only adds session 3 and the kernel fix below.

**What happened [obs].** Session 1 (Kaggle version 1, cap 3 h) and session 2 (version 2, cap 5 h) both ended COMPLETE; their outputs are downloaded to `outputs/labelcheck/s1/` and `outputs/labelcheck/s2/`. They were checked by counts and status only: no label, reply text or accuracy of any check has been read, and the analysis has not been run. Session 1: gate4b 50, A 3,735 and E 3,735 replies, 0 errors; 1,690.4 s; 0.48 GPU-h (quota). Session 2: gate8b 50 and C 3,735 replies, 0 errors; **D 0 of 3,735**; 2,083.3 s; about 0.58 GPU-h, estimated from the session duration because the weekly quota had reset before it was read. D had no reply because of an infrastructure fault of the kernel: after the Qwen3-8B server was stopped, its tensor-parallel worker still held 11.38 GiB on GPU 1, so the start of Mistral-7B-Instruct-v0.3 and then of the fallback OLMo-2-1124-7B-Instruct both ended with "CUDA out of memory" (`outputs/labelcheck/s2/env.json`, `timings.json`, the two vLLM logs). The fault is in the kernel's stop step, not in either model.

**Kernel fix [Src]** (`kernel_labelcheck/labelcheck_src.py`): a server is stopped with its whole process tree (the tree is read from `/proc` before any signal; SIGTERM, then SIGKILL after 30 s), and the session then waits until every GPU uses at most **1,024 MiB** (`nvidia-smi`), for at most **180 s**; before every server start the same check is made and logged. If the memory is not released in time, the session records an infrastructure error and starts no further model (no fallback start either). Tests T15 and T16 of `tools/test_label_check_analysis.py` cover these steps with real child processes and a mock `nvidia-smi`.

**Session 3 (D only).** The same spec (sha256 `4822c47db11e6b4749d6edc77af7feeffb1b2dac096f2d02baea8a82d96076ee`), the same seeds 1001–1005, the same voting and tie rules, gate D and fallback rule (Mistral-7B-Instruct-v0.3 first; OLMo-2-1124-7B-Instruct only if Mistral cannot be downloaded, started or sanity-checked). Reply rows keep the spec's session field (2). Holm stays over {A, C, D, E}; the decision rule of Amendment 1 is unchanged. Cap **3 h** (`--timeout 10800`); cost [Hyp] point 0.84, upper 2.00 GPU-h (`tools/labelcheck_cost.py`). Output folder `outputs/labelcheck/s3/` (git-ignored, blocked by the pre-push check).

**Analysis.** `tools/label_check_analysis.py` takes several replies files (`--replies` with one or more paths, merged, a duplicate key stops the script); session 2 has no D row, so no change is needed and its sha256 stays `25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2`. The registered command becomes (run once, after session 3): `.venv/bin/python -I -B tools/label_check_analysis.py --shards '<scratch>/shards19/data/*.parquet' --replies outputs/labelcheck/s1/labelcheck/replies.jsonl outputs/labelcheck/s2/labelcheck/replies.jsonl outputs/labelcheck/s3/labelcheck/replies.jsonl --out outputs/labelcheck_analysis.txt` (from `experiments/rlm-repro/`).

**Tools after Amendment 2** (sha256; under `experiments/rlm-repro/`): `kernel_labelcheck/labelcheck_src.py` `94f406297a6337fee3c3a38154c827ea24393fe889e95999ddb8540e7f864375`; `tools/labelcheck_build.py` `69266208535f52833d6b99f031011a218d1d4a76dd7ffd58429167c1893c6767` (`--session 1|2|3`); `tools/labelcheck_cost.py` `1619ef0048442f1036bbf08615f54c12399099adce52d1f4a49ed36722b2b0c1`; `tools/test_label_check_analysis.py` `7f3a1e614ed377955120adc5b6284befc8b2d868d214229f087219fc42e7478d` (16 tests, all PASS); unchanged: `tools/label_check_analysis.py` `25e054eb…`, `tools/labelcheck_prepare.py` `773d5035…`, `tools/labelcheck_units.json` `c6c5f29c…`, `tools/labelcheck_template_e.json` `a3526621…`. `--self-check-only` passed.

**GPU-h so far:** session 1 0.48 (quota), session 2 about 0.58 (estimate from the duration).

### Margin-targeted gold checks (family "margin-targeted gold checks"; offline, 0 GPU-h)
**Status.** APPROVED 2026-11-23 by the project lead (offline, no GPU). Pre-registered in `08d94d8` (PROPOSED 2026-11-23) with the files under "Tools"; not run at approval. [doc]

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Question.** The checker is gold. On the 50 S1 depth-1 runs of the label-check pilot's answer level (errors-only answer of `822da80`), is there a rule that chooses which single-question labels to check and that:
- uses **only observable information**: the run's parsed labels, the labels the task question names, the task kind, and the run's observed counts;
- fixes at least **14 more runs than it breaks**;
- needs at most **3,066 checks**, the checks of G-named?

This is offline and an upper bound, not a run score. **M1 is the only primary rule**; M2, M3, R and O are descriptive. [Syn]

**Motivation (post hoc) [Src].** In the pilot, the gold checker fixed:
- all 32 fixable runs when it checked every label (G-all, 9,251 checks);
- 7 runs, with 1 broken, when it checked the labels parsed as a named label (G-named, 3,066 checks);
- 6 runs, with 0 broken, with the same number of labels chosen at random (G-random) (`experiments/rlm-repro/outputs/labelcheck_analysis.txt`, lines 32–34).

G-named chooses labels without regard to how close a run's answer is to changing. This analysis tests whether choosing by that distance does better. The rules below were written **after** these results were seen.

**Units and inputs [Src].**
- **Runs:** the 50 runs with at least one single-question label in the 36 rule-resolved tasks: argmax 2, argmin 3, compare_two 29, count_one 16. Of these, 32 have an errors-only answer that differs from gold.
- **Labels:** 9,251 single-question labels in these runs.
- **How the inputs are built:** `tools/labelcheck_prepare.build`, with the spec sha256 as registered, and `tools/label_check_analysis.qb_tasks`. Both are unchanged and pinned by sha256.
- **No pilot reply is read.**
- **Applying a check:** a checked label takes its gold label, as in G.

**Observable information and the observed margin.**
- **Observable information of a run:**
  - its parsed labels (one per question asked in a single-question sub-call);
  - the candidates, i.e. the labels the task question names (`scope_rule`);
  - the task kind;
  - the in-scope lines (their dates and users appear in the context without labels).
- **Not observable:** the gold labels, the gold answer, and whether the run's answer is right.
- **Observed counts:** over the in-scope lines whose question the run asked with a parsable label, the number of lines per parsed label. The other lines are not counted (their labels are unknown to a method).
- **Observed margin k(run):** `tools/subcall_repeat_analysis.k_min` applied to the observed lines instead of the gold ones. It is the fewest single-label changes that can change the run's observed answer:
  - compare_two: max(1, ⌈|n̂A − n̂B| / 2⌉);
  - argmax: max(1, ⌈gap to the next candidate / 2⌉); argmin the same, with the gap above the lowest candidate;
  - **count_one: k = 1 for every run**, because every relevant error (a line of the candidate read as another label, or another label read as the candidate) changes the count. So count_one has no margin to rank by. M3 tests what happens when it is put last.

**Rules (each fixed before it is run; no gold is used to choose).** M1 is the primary rule and alone decides GO or STOP. M2 and M3 are descriptive: M2 shows what checking only the named labels does, and M3 is a sensitivity analysis of the count_one runs, whose observed margin is always 1.
- **Common to all three:**
  - Runs are taken in their order, and the selected labels of a run are checked together.
  - A run is taken only while the cumulative checks stay within 3,066; the order **stops at the first run that does not fit** (no skipping).
  - Ties are broken by the number of the run's selected labels (fewer first), then by sha256("margin-gold order", run).
- **M1, margin, whole run:** runs ordered by k ascending; every single-question label of a run is checked. A whole-run gold check corrects every error of the run, so M1 never breaks a run.
- **M2, margin, named labels:** the same order. In each run, only the labels whose parsed value is a candidate are checked: the labels that can be seen to move a candidate's count.
  - **Misses are not checked:** a line of a candidate parsed as another label is not selected, because nothing observable singles it out.
  - In count_one this means only the lines parsed as the candidate are checked.
  - Partial checks can break a run whose errors offset each other.
- **M3, margin, count_one last:** as M1, but every count_one run comes after the runs of the other kinds, which keep their order by k.

**Controls (descriptive).**
- **R, random:** a global order of all 9,251 (run, question) pairs by sha256("margin-gold random", run, unit id); the first N are checked, with N equal to each rule's checks at the budget. It is also printed on a grid of N from 500 to 9,000.
- **O, gold-chosen reference, which uses gold** (descriptive only):
  - O covers each of the 32 runs whose errors-only answer differs from gold.
  - In such a run, O checks exactly the run's **relevant wrong labels on in-scope lines**, under the relevance rule of `822da80`. Correcting all of them makes the answer equal gold (checked by the script).
  - Runs are ordered by that number, ascending.
  - Printed: the checks needed to fix 14 runs. This is a lower bound for any checker that corrects every relevant error of the runs it fixes. A checker that corrects only some of them could, in principle, need fewer.

**Measures.**
- Per rule:
  - the curve of runs fixed and broken against cumulative checks (one point per run);
  - at the budget end point: runs checked, checks, fixed, broken and net, in total and by task kind;
  - the checks needed to reach net ≥ 14 on the full order (descriptive; the full order may exceed the budget);
  - R at the same number of checks.
- For M1 also, as its own line (descriptive): the runs M1 fixes and breaks against those R fixes and breaks at M1's checks.
- For O: its curve, the checks needed to fix 14 runs, and its checks by task kind.

**Decision rule (M1 only; both outcomes possible).**
- **GO** if, at M1's budget end point (≤ 3,066 checks), M1's fixed − broken **≥ 14 runs**.
- **STOP** otherwise.
- The end point is the last run that fits before the first run that does not fit; it is not the best point on the curve.
- M2, M3, R and O are printed in full and **decide nothing**, whatever their numbers. No GO is claimed for them.
- There is **no statistical test**: the checker is gold, so the outcome is a count against a threshold.
- **Why 14:** the same threshold as the label-check pilot, the smallest end-to-end effect detected in the family "mechanism" (14 runs of 160; "Why 14 runs" above).
- **Why 3,066:** the checks G-named spent. A rule that needs more checks than G-named spends more than the observable-label baseline of the pilot.
- **What GO means:** a margin-targeted check is worth a design with a real (non-gold) checker. It is not evidence that such a checker would work.
- **What STOP means:** under this budget, targeting by the observed margin does not reach the threshold even with a perfect checker.

**Limits.**
- **Upper bound:** the errors-only answer assumes that the root aggregates exactly, with one checked label per question.
- **Not independent units:** the 50 runs come from 36 tasks over 2 context windows.
- **Post hoc motivation:** the rules were written after the pilot's G results were seen.
- **One primary rule:** only M1 decides, so the decision does not depend on choosing the best of several rules after seeing them. M1 was chosen as primary before the run because it uses the observed margin alone and never breaks a run; M2 and M3 vary one element each (which labels; where count_one goes) and are reported as description.
- **Few runs per kind:** compare_two dominates (29 of 50 runs); argmax and argmin have 5 runs together.
- **Partial observed counts:** k uses only the lines the run asked about; a method that saw more lines would rank differently.
- **Perfect checker:** a gold checker is perfect; no real checker in the pilot came close (A, C, D and E all STOP).

**Data rules.** No dataset text, gold label, label name, question or model response is printed or committed. The script scans its output for label names and questions and stops on a hit. It reads the S1 trajectories and the shards locally, as `tools/label_check_analysis.py` does.

**Tools (sha256 as registered; all under `experiments/rlm-repro/`).**
- **`tools/margin_gold_analysis.py`** `5d8cfd4e964ea82e2a876acf2d61dc4782d8d887f827e8e84686313ba0dd949e`.
  - Rules M1–M3, controls R and O, measures, and the decision of M1.
  - Pins `tools/label_check_analysis.py` `25e054eb…`, `tools/labelcheck_prepare.py` `773d5035…`, `tools/subcall_repeat_analysis.py` `b645c726…` and `tools/strategy_analysis.py` `aef765f4…`.
  - Self-checks: the recorded errors-only counts (argmax 2 of 2, argmin 3 of 3, compare_two 12 of 29, count_one 15 of 16 runs differ) and the pilot's G results (G-all 9,251 / 32 / 0; G-named 3,066 / 7 / 1; G-random 3,066 / 6 / 0) must be reproduced, or it stops.
  - It refuses to run if its output file exists (it runs once).
- **`tools/test_margin_gold_analysis.py`** `b5764e409e85315eb13702e6b3ad20dbae959c9cb9de2a71f7d3f74e48291570`: 13 tests (19 checks) on synthetic tasks with the real helper modules, all PASS. They cover:
  - the observed margin;
  - M2's selection, which does not check misses;
  - the orders of M1 and M3;
  - a whole-run check never breaking, and a partial check breaking when errors offset each other;
  - the budget stop, with both GO and STOP possible for M1;
  - only M1 printing a decision, and the line of M1 against R;
  - O's selection and curve, and the random control;
  - the self-check failure, and the run-once guard.

**Command (run once, after the approval commit):** `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/margin_gold_analysis.py --shards '<scratch>/shards19/data/*.parquet' --out outputs/margin_gold_analysis.txt` (from `experiments/rlm-repro/`). Exit 0 = done; 2 = input or self-check error.

### Checker strength and confidence (family "checker strength and confidence"; one Kaggle session)
**Status.** APPROVED 2026-11-23 by the project lead; one Kaggle session approved (cap as registered: 8 h, `--timeout 28800`). Pre-registered in `7daa038` (PROPOSED 2026-11-23) with the files under "Tools"; no reply or score of this family existed at approval. The draft was revised by the project lead's decisions of 2026-11-23, which are written into the text below:
- F's primary and fallback models were swapped.
- The 85% agreement threshold of gate K was dropped.
- K-prefix was added as a descriptive measure.
- The 90% accuracy line of F was added. [doc]

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Questions.** This family reuses the label-check pilot's units, designated prompts and answer level. It asks two questions:
- **F (checker strength):** does a much larger checker, about 32 B parameters and 4-bit quantized, on the designated prompt, fix at least 14 more of the 50 runs than it breaks at the answer level?
- **K (confidence):** does the sub-model's own confidence in its label, measured without generating text, point a gold checker to the labels that matter?
  - The primary rule K1 checks the least confident (run, question) pairs first, within the 3,066 checks of G-named.

Both are offline and errors-only upper bounds, not run scores. [Syn]

**Motivation (post hoc) [Src].**
- **The pilot stopped every check.**
  - A, C and E: net fixed runs 1, 5 and 2.
  - D: incomplete, because gate D failed at 63.5% parsable.
  - 99.0% of D's unparsable replies named several labels inside an explanation ([results/label-check-pilot.md](../results/label-check-pilot.md), "Post hoc (exploratory): D reply formats").
- **The margin-targeted M1 reached GO, but did not select better than chance.** It got net 17 with 2,944 checks. The runs it checked differ from gold at the base rate (65% against 64%). A random order of whole runs was not tested ([results/margin-gold-checks.md](../results/margin-gold-checks.md), "Reading").
- **What the G and M1 results imply:** a method needs a checker that is almost always right, and a signal to choose which labels to check.
- **This design was written after those results were seen.**

**Units and inputs [Src].**
- **Units:**
  - The 747 units of the label-check pilot (`tools/labelcheck_prepare.build`, pinned and unchanged): all context questions of 2 trec_coarse windows of S1.
  - Each has its designated prompt, re-sent verbatim, and its original parsed label; 4 originals are unparsable.
  - `tools/csc_prepare.py` checks that the unit ids and the designated-prompt sha256 prefixes equal the pilot's record (`tools/labelcheck_units.json`).
  - It also re-reads the designated sample's reply. Its prompt and parsed label must equal the unit's.
- **Answer level:** the 50 S1 depth-1 runs, with the errors-only answer of `822da80`. 32 runs differ from gold.
- **Label set:**
  - 6 labels, all lower case.
  - Every one of the 747 designated prompts lists all 6 labels exactly as written in the label set (counted 2026-11-23).

**F — strong checker.**
- **Model (chosen from Hugging Face metadata only on 2026-11-23; no weights downloaded) [Src]:**
  - **Primary:** `Qwen/Qwen2.5-32B-Instruct-AWQ` at revision `5c7cb76a268fc6cfbb9c4777eb24ba6e27f9ee6c`.
    - Apache-2.0; not gated; the official quantization.
    - AWQ 4-bit, group size 128, GEMM, zero point.
    - float16; `Qwen2ForCausalLM`; 64 layers, 8 KV heads, head dimension 128.
    - 5 sharded safetensors files, 19.33 GB.
    - It has no thinking mode, so the sampling of D applies unchanged.
  - **Registered fallback:** `stelterlab/Mistral-Small-24B-Instruct-2501-AWQ` at `cbda099649a0188dd888d44f0e4964d8d982dc9a`.
    - Apache-2.0; not gated.
    - AWQ 4-bit, group size 128, GEMM, zero point, made with AutoAWQ.
    - float16; `MistralForCausalLM`; 40 layers; 14.23 GB.
    - The chat template is the official one of `mistralai/Mistral-Small-24B-Instruct-2501` (same length). It adds a default system message that includes the current date and an instruction to ask for clarification when a request is ambiguous.
    - Only the HF-format files are downloaded; `params.json` and `tekken.json` are not.
  - **Excluded:**
    - `google/gemma-2-27b-it`: gated. Gemma models are also reported to need bf16, which T4 lacks [Unv]. This applies to the Gemma 3 27B AWQ copies as well.
    - `allenai/OLMo-2-0325-32B-Instruct`: no AWQ or GPTQ copy found on 2026-11-23; the bf16 model is 64.47 GB.
    - `LGAI-EXAONE/EXAONE-3.5-32B-Instruct-AWQ`: non-commercial license ("other").
    - `THUDM/GLM-4-32B-0414`: metadata not readable without an account.
    - `Qwen/Qwen3-32B-AWQ`: needs the Qwen-only `chat_template_kwargs`.
- **Quantization on T4 [Src]** (vLLM 0.8.5.post1 source, `vllm/model_executor/layers/quantization/`):
  - The plain `awq` method needs compute capability 7.5 and runs activations in float16 only.
  - `awq_marlin` and `gptq_marlin` need 8.0; plain `gptq` needs 6.0.
  - T4 is 7.5, so both models run through the plain `awq` kernels with `--dtype half`.
  - The pilot's vLLM logs show the V0 engine on T4.
- **Memory [Syn]:** tensor parallel 2, `--gpu-memory-utilization 0.90`, `--max-model-len 4096`.
  - Weights per GPU are about 9.7 GB (primary) and 7.1 GB (fallback), of about 13.5 GiB usable.
  - Prompts: the designated prompts are at most 105 input tokens with the Qwen tokenizer.
  - Before the probe, the kernel tokenizes every designated prompt with the served template. It stops the phase if the longest prompt + 1,024 output tokens exceeds 4,096.
- **Requests:** the designated prompt as the only user message; seeds 1001–1005.
  - Sampling as D: temperature 0.7, top_p 0.8, top_k 20, max_tokens 1,024, no `chat_template_kwargs`.
  - At most 16 in flight; one retry on a transport error.
  - 3,735 requests.
- **Settings the requests do not fix [Src]:** vLLM fills them from the model's `generation_config.json` (`--generation-config auto`, as logged in the pilot).
  - The primary's file sets `repetition_penalty` 1.05, which therefore applies. Its temperature, top_p and top_k are overridden by the request.
  - The fallback's file sets only a temperature, which is overridden.
- **Checked label:** the unique plurality of the parsable replies. A tie, or no parsable reply, keeps the original label (the pilot's rule).
- **Gate F:** every F request answered without error, exactly one served model (a registered one), and ≥ 80% of the replies parsable by `tools/strategy_analysis.parse_label` (the pilot's gate D). If it fails, F is incomplete and STOP.
- **Fallback rule (fixed before any reply):**
  - **When the fallback is tried:** the primary cannot be downloaded, started or sanity-checked (as D); or it fails the **probe**.
  - **The probe:**
    - The first 100 F requests (rep 1, the first 100 units in id order; listed in the spec) are sent first.
    - If fewer than 80% of their replies are parsable, they are set aside in `f_probe_rejected_<model>.jsonl` and never analysed.
    - The probe checks the reply format only; it reads no gold label.
    - The server is then stopped with its whole tree, the GPU memory is checked, and the fallback starts from the beginning: download, start, sanity check, probe, every F request.
  - **The last registered model is kept whatever its probe rate;** gate F then decides.
  - **No other switch is possible.** Every F row records the served model.
- **Primary criterion F (decision 1):**
  - **GO** if gate F passes, fixed − broken ≥ **14** runs, and the **exact two-sided binomial test of fixed against broken** (p = 1/2) rejects at **α = 0.05**, with fixed > broken.
  - One check, so **no Holm**.
  - **STOP** otherwise, with the reason printed.
- **Descriptive measures of F:**
  - parse rate;
  - label-level accuracy, fixes, breaks and the McNemar p (`label_measures` of the pilot);
  - **whether the accuracy of the checked labels reaches 90%** (and the accuracy of F's unique plurality where it exists);
  - important errors corrected and introduced;
  - served model; probe rate(s).

**K — confidence of the sub-model (Qwen3-4B-Instruct-2507, revision `cdbee75f…`, the pilot's server settings).**
- **K-direct scoring, used by the decision (no text is generated for use) [Src]** (`kernel_labelcheck/csc_src.py`, "K scoring"):
  - U is the designated prompt as the only user message.
  - P = the token ids of U with the generation prompt, from vLLM's `/tokenize` with the served chat template.
  - For each label L, written exactly as in the label set and the prompts, T_L = the token ids of U followed by an assistant message whose whole content is L.
  - P must be a proper prefix of every T_L. Otherwise the unit's row records a prefix error.
  - Each T_L is sent as its own `/v1/completions` request (6 per unit), with `prompt_logprobs` 1, temperature 0 and max_tokens 1. The one generated token is ignored.
  - **score(L) = the sum of the log-probabilities of T_L[len(P):]**: the label's tokens, the end-of-turn token, and the newline the template adds after it.
  - **Multi-token labels:**
    - score(L) is log P(the whole reply is exactly L), by the chain rule over all its tokens. 2 of the 6 labels have 2 words and 1 has 4.
    - The end-of-turn token makes the 6 events disjoint.
    - There is no length normalization.
  - The kernel stores the 6 raw scores (in the label set's sorted order) and the token counts.
  - The analysis normalizes them by a softmax over the 6 labels, p(L) = exp(score L) / Σ exp(score). It records per unit the probabilities, the top label and the **margin p₁ − p₂**.
- **Memory:**
  - At most **2 units** are in flight.
  - With prompt log-probabilities, vLLM 0.8.5.post1 (V0) computes a float32 log-softmax over the full vocabulary for every prompt position: about 73 MB per 120-token list, with 151,936 tokens. Its start-up memory profile does not include this ([Src] `vllm/model_executor/layers/sampler.py`, `get_logprobs`; Qwen3-4B-Instruct-2507 `config.json`).
- **Scoring sanity check (in the kernel, no dataset text):** on the runner's sanity prompt ("What is 17 + 25? Reply with only the number."), the reply "42" must score above "41". The result goes to `env.json`, "k_sanity". If it fails, no K or K-prefix request is sent, and F still runs.
- **Gate K (decided by the project lead on 2026-11-23):**
  - The gate passes only if all three hold:
    - the scoring sanity check passed;
    - every K request has an answer, with 6 finite scores and no error;
    - P is a proper prefix of T_L for every label of every unit (no prefix error).
  - **If the gate fails, K is not read:** neither K-direct nor K-prefix. F is read.
  - **There is no agreement threshold.** The share of the 743 units with a parsable original label whose top label equals the original label is printed as a **descriptive** number. It comes with the note that the 4B rarely writes a bare label: 65 of the pilot's 3,735 A replies (1.7%) were exactly a label, and the median position of the first label in a reply was 93 characters (counted 2026-11-23).
- **K-prefix (descriptive only; decides nothing):**
  - **Cut (fixed) [Src]** (`tools/csc_prepare.py`, `kp_cut`):
    - For each unit with a parsable original label, take the designated sample's own reply r.
    - Find the position of the chosen label in r, using the step of `parse_label` that chose it (on the lower-cased reply):
      1. exactly one label in the reply: the first whole-word match of the label or of its first word;
      2. exactly one label in bold: the first such match inside the first bold span that holds it;
      3. exactly one label after "category / answer / label / classification" with "is", ":", "=" or "-": the label word of the first such match.
    - prefix = r up to that position, without its trailing white space; the white space is scored with the label.
    - If the reply's character at the position is upper case, every label is scored with its first letter upper case.
  - **Cuts found:** all 743 units with a parsable original label (13 with an empty prefix, 1 capitalized); prefix length median 94, 95th percentile 301, maximum 1,329 characters.
  - **Scoring:**
    - As K-direct, with the assistant message left open (`continue_final_message`).
    - P′ = the prefix's token ids. For an empty prefix, P′ = P.
    - T′_L = the token ids of the prefix + white space + L.
    - score(L) = the sum of the log-probabilities of T′_L[len(P′):]: the white space and the label's tokens, **without an end-of-turn token** (the reply goes on).
    - P′ must be a proper prefix of every T′_L; the analysis counts the prefix failures.
    - The same softmax and margin as K-direct.
  - **Printed:** the units scored and the errors; the AUROCs below; the agreement with the original label; **K1's order and curve with the K-prefix margin (KP-K1)**. Questions without a K-prefix score (4 unparsable originals, and any error) go after all others.
- **Requests:** K-direct 747 units (4,482 scoring requests); K-prefix 743 units (4,458).

**Offline analysis after the session (`tools/csc_analysis.py`; run once).**
1. **Inputs and self-checks** (stop on failure):
   - The units and the request list are rebuilt, with the K-prefix cuts, and the spec sha256 must equal the registered one.
   - Replies, scores (K and K-prefix rows) and `env.json` are read; keys must be in the spec, with no duplicates.
   - Reproduced: the recorded errors-only counts; the pilot's G results (9,251 / 32 / 0; 3,066 / 7 / 1; 3,066 / 6 / 0); and M1 of the margin-targeted gold checks (26 runs, 2,944 checks, 17 fixed, 0 broken).
   - Pinned files are checked by sha256.
     - Reused unchanged: `tools/label_check_analysis.py`, `tools/margin_gold_analysis.py`, `tools/labelcheck_prepare.py`, `tools/subcall_repeat_analysis.py`, `tools/strategy_analysis.py`.
     - Also pinned: the new `tools/csc_prepare.py`.
2. **F**, as above.
3. **Gate K**, then **K1 (primary decision 2; gold checker; K-direct):**
   - Every (run, question) pair of the 50 runs (9,251 pairs, unparsable labels included) is ordered by its question's K-direct margin, smallest first.
   - **The confidence is per question and applies to every run that has the question.** Ties are broken by sha256("csc K1 order", run, unit id).
   - The first **3,066** pairs get their gold label; the budget is used exactly.
   - **GO** if fixed − broken **≥ 14** runs at 3,066 checks; **STOP** otherwise. No statistical test (the checker is gold).
   - Partial checks can break a run whose errors offset each other.
4. **Descriptive, deciding nothing:**
   - **K2 (K-direct combined with M1):**
     - Whole-run checks, as in M1: every label of a run, and the order stops at the first run that does not fit 3,066.
     - Runs are ordered by M1's observed margin k first.
     - Then by the run's **expected error rate under K**, largest first: the mean over the run's labels of 1 − p(the run's own parsed label), with an unparsable label counting 1.
     - Then by sha256("csc K2 order", run).
     - So K2 replaces M1's tie-break "fewer labels first" with K's confidence.
   - **W (whole runs in random order; the control M1 lacked):**
     - Runs are ordered by sha256("csc whole-run random", draw, run), and whole runs are checked until the first run that does not fit N.
     - Printed at N = 2,944 (M1's checks) and N = 3,066:
       - draw 0;
       - over 1,000 draws: the mean, the 5th, 50th and 95th percentiles of net fixed runs, and the shares of draws with net ≥ 14 and with net ≥ 17.
     - At K1's checks, W draw 0 is printed next to K1.
   - **R:** pairs at random (`tools/margin_gold_analysis.random_effect`).
   - **O:** the gold-chosen reference.
   - K1's curve on a grid of 500 to 9,000 checks; the checks K1 and K2 need for net ≥ 14 on their full orders; K1 and K2 by task kind.
   - **AUROC** (Mann–Whitney, with ties counted 1/2):
     - K-direct: of the margin for "original label correct" over the 747 units (565 correct, 182 wrong including the 4 unparsable), and of p(original label) over the 743 parsable units.
     - K-prefix: the same over its scored units.
   - Accuracy of K's top label against gold.
   - The agreement figures above.
   - K-prefix's KP-K1.
5. **The output holds aggregates only.** It is scanned for label names and questions and stops on a hit.

**Decision rules (two primary decisions, each reported on its own; both outcomes possible).**
- **F:** GO or STOP as above.
  - GO means that a strong checker is worth a method experiment with a root (a separate pre-registration).
  - STOP means that this checker, in this form, is not taken further.
- **K1 (K-direct):** GO or STOP as above.
  - GO means that sub-model confidence is worth a design with a real (non-gold) checker; it is not evidence that such a checker would work.
  - STOP means that, under this budget, K-direct confidence does not point a perfect checker to enough answer-changing errors.
- **Why 14:** the threshold of the label-check pilot, the smallest end-to-end effect detected in the family "mechanism" (14 runs of 160; "Why 14 runs" above).
- **Why 3,066:** the checks of G-named, as in the margin-targeted gold checks.
- **Families:** F and K1 belong to one family but answer different questions. F has one test at α = 0.05; K1 has no test. No correction is applied across them.

**Limits.**
- **Upper bound:** the errors-only answer assumes that the root aggregates exactly. K1 uses a perfect checker.
- **Not independent units:** 50 runs from 36 tasks over 2 context windows; 747 questions from the same 2 windows; the binomial p-value of F is approximate.
- **One prompt per question:** the confidence is computed on the designated prompt, not on each run's own prompt.
- **Post hoc motivation:** this design follows the G and M1 results.
- **F belongs to the Qwen line, like the sub-model.** It is another generation (2.5 against 3) and size (32 B against 4 B). Its errors may be closer to the sub-model's than those of another family's model.
- **F's repetition penalty:** the primary's `repetition_penalty` 1.05 is applied by vLLM from its generation config.
- **F is quantized:** a 4-bit model may label differently from its bf16 original. A failure of F is a failure of this quantized checker.
- **Model-specific defaults:** the fallback's default system message comes with that model and is not equalized.
- **K-direct scores a bare-label reply,** which the 4B rarely writes. Its margin may not measure the 4B's uncertainty about the label it writes after an explanation.
- **K-prefix uses the model's own explanation,** up to the label. It is therefore not a signal available before the model answers: a method would need the reply first. It is descriptive only.

**Session, cost and cap [Hyp]** (`tools/csc_cost.py`; it checks the limits below and stops if one fails).
- **One Kaggle session (new private kernel `bnnguynhu/rlm-checker-strength`):**
  - install;
  - **the 4B phase:** download, start, sanity check, scoring sanity check, K-direct (747 units), then K-prefix (743 units);
  - the 4B server is stopped with its whole tree, and every GPU must use ≤ 1,024 MiB within 180 s (Amendment 2 of the pilot; an infrastructure error starts no further model);
  - the same check is made before the F start;
  - **then F** (primary or fallback, the probe, 3,735 requests).
- **Phase limits:** the 4B phase, install included, ends at most **4,800 s** after the start. At least **22,000 s** are kept for F before the 300 s saving margin.
- **Estimates:**

| Phase | Point (s) | Upper (s) | Basis |
|---|---|---|---|
| Install, 4B download and start | 560 | 1,176 | install 366.2 / 788.8 s; label-check session 1: download 69.4 s, start 124.2 s (upper: twice) |
| K-direct (4,482 scoring requests) | 718 | 1,436 | label-check session 1 request rate, 6.24 requests/s (each also generated about 94 tokens); upper twice |
| K-prefix (4,458 scoring requests) | 714 | 1,428 | as K-direct (prefixes add up to about 350 tokens) |
| F, primary passes the probe | 5,027 | 21,810 | 19.33 GB at 116 MB/s (upper 50 MB/s); start 300 s (900 s); 3,735 × 109.9 tokens at 90 tokens/s (upper 219.8 tokens at 40 tokens/s) |
| F, primary fails the probe, fallback serves all | – | 19,650 | primary setup and probe at the upper rates, stop 210 s; fallback 14.23 GB at 50 MB/s, start 900 s, 3,735 × 219.8 tokens at 50 tokens/s |
| **Session** | **7,019 s = 1.95 GPU-h** | **25,850 s = 7.18 GPU-h** | the F upper is the larger of its two paths |

- **The F throughputs are guesses [Hyp]:** there is no measurement of AWQ models on T4. Mistral-7B in fp16 reached a median of 251.0 generation tokens/s with 16 requests running in label-check session 3.
- **Limit checks:** the 4B phase upper (4,040 s) is within its phase end (4,800 s). The F upper (21,810 s) is within the time kept (22,000 s; 23,700 s are available).
- **Cap: 8 h** (`--timeout 28800`); the session upper (25,850 s) is within the cap minus the saving margin (28,500 s). Requests not sent before a phase's deadline count as missing; the arm is then incomplete.
- **Quota** (`kaggle quota`, 2026-11-23 20:34 +07): 0.39 of 30 GPU-h used in the week ending 2026-11-28; 29.61 left.

**Data rules.**
- **Not committed:** the request list (`kernel_labelcheck/csc_spec.json`, or a scratch path; it holds the designated prompts, the label names and the K-prefix reply prefixes), the built kernel (`csc_vllm.py`, spec embedded) and the downloaded output (`outputs/labelcheck/csc/`: replies, scores, env).
- **Blocking rules:**
  - This commit adds the first two to `.gitignore`; the third is already ignored.
  - It adds the file rules "checker-strength spec" and "checker-strength kernel" to `tools/prepush_check.py`; the output folder falls under "label-check output".
  - Tested in `tools/test_prepush_check.py` T16.
- **Prompts on Kaggle:** the prompts and reply prefixes go to Kaggle inside a private kernel, as decided for the pilot on 2026-11-19.
- **Committed:** the code, the tests and `tools/csc_units.json` (unit ids, prompt sha256 prefixes, request and cut counts, spec sha256; no text, no labels).

**Tools (sha256 as registered; all under `experiments/rlm-repro/`).**
- **`tools/csc_prepare.py`** `50ffaaf3e1c8df093d07dadee43265e72508acbfe206248a03c16131bd9e02b2`:
  - units: pinned `tools/labelcheck_prepare.py` `773d5035…`, `tools/labelcheck_units.json` `c6c5f29c…`, `tools/strategy_analysis.py` `aef765f4…`;
  - designated replies and K-prefix cuts;
  - K, K-prefix and F requests, and the probe list: 5,225 requests (K 747, K-prefix 743, F 3,735); probe 100;
  - spec sha256 `b7fef4454dc536d6226c0dd4890e9bb63a4fa3642f7a180e8c5f01e694c9b668` (1,985,391 bytes).
- **`tools/csc_units.json`** `22715ef3f04fdba278e996c510717306495c3e49f46daacaf10d14d30c14f9aa`: the committed record of the inputs.
- **`kernel_labelcheck/csc_src.py`** `2957b9b256674a90f3eb36e9ec8c94a179fbc29badce81ef8c9e676f3acb2046`: the kernel template.
  - Based on `kernel_labelcheck/labelcheck_src.py` after Amendment 2 (`94f40629…`); the stop, GPU check and infrastructure-error code are unchanged.
  - New: K-direct and K-prefix scoring, the scoring sanity check, the F probe and fallback, and the prompt-length check.
- **`tools/csc_build.py`** `51d88da73f1bc1d3082eb03889ab08241bff6d0dc6522d79491180c8dae0007e`: the builder.
  - It copies the helpers verbatim from `kernel/run_rlm.py` of `5015be1`, and `labels_in` and `parse_label` from `tools/strategy_analysis.py`.
  - It checks every sha256, the constants, and the registered revisions and lengths.
- **`tools/csc_cost.py`** `b4714d3ef488677343465a598b255a52b2b83e8beb53b7a18d1c0059da69ac46`: the estimate above.
- **`tools/csc_analysis.py`** `2ced7123708cf5628306c11aa09bb1299ce4ac3a5b2be13aef52a8f16e8f8b59`: steps 1–5.
  - `--self-check-only` runs step 1 without any reply or score. It passed on 2026-11-23: spec sha256 as registered; recorded counts, G and M1 reproduced.
- **`tools/test_csc_analysis.py`** `486259c91993ec17d3d4c78daa753edb4bedcccaa9d2461a03ce96c84538b810`: 22 tests on synthetic data, all PASS. They cover:
  - the normalization, gate K without a threshold, the agreement, and AUROC;
  - K1's order and exact budget, a partial check breaking a run, K2's order, and W;
  - F's gate, decision, served-model rule and 90% line;
  - K and K-prefix not read after a failed sanity check or a missing request;
  - exactly two decisions, the output scan, the self-check failure and the run-once guard;
  - the K-prefix cut, for all three steps of `parse_label`;
  - the builder's refusals;
  - K-direct and K-prefix scoring against a mock server;
  - the F probe and fallback with the new model order;
  - the hand-over of a running server after a failure (with the sanity result recorded);
  - no start on busy GPUs.
- **`tools/prepush_check.py`** `b2b8e07bb4fdce7695b4a28fdc84d7c1e4f9dcd346f409682c165c72e5d95853` and **`tools/test_prepush_check.py`** `a57866bfcf2f6227659d7cc5f29d277351da9e35c325b898581660a6eeb74744` (16 tests, all PASS): the two new file rules.

**Commands** (from `experiments/rlm-repro/`):
- **Prepare:** `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/csc_prepare.py --shards '<scratch>/shards19/data/*.parquet' --spec <scratch>/csc/csc_spec.json --units <scratch>/csc/csc_units.json`. The units file must equal `tools/csc_units.json`.
- **Build, after approval:** `.venv/bin/python -I tools/csc_build.py --spec <scratch>/csc/csc_spec.json --out ../push_csc-<commit>/`.
  - Push only with the project lead's approval: `kaggle kernels push -p ../push_csc-<commit>/ --accelerator NvidiaTeslaT4 --timeout 28800`.
- **Analysis (run once, after the download to `outputs/labelcheck/csc/`):** `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/csc_analysis.py --shards '<scratch>/shards19/data/*.parquet' --replies outputs/labelcheck/csc/labelcheck/replies.jsonl --scores outputs/labelcheck/csc/labelcheck/k_scores.jsonl --env outputs/labelcheck/csc/env.json --out outputs/csc_analysis.txt`.
  - Exit 0 = decisions printed; 2 = input or self-check error.

### Clean depth-0 baseline (family "clean baseline"; one Kaggle session)
**Status.** APPROVED 2026-11-25 by the project lead; one Kaggle session approved: `cb-main` (cap as registered: 8 h, `--timeout 28800`). The fallback sessions `cb-full-d1` and `cb-full-d1-L` (cap 11.5 h, `--timeout 41400`) are approved by the rule, but are pushed only if the determinism sample fails and the project lead orders the push. Pre-registered in `2832f17` (PROPOSED 2026-11-25); no L0 run existed at approval. [doc]
- **Decisions of the project lead on the draft (2026-11-25) [doc]:** L0 deletes the identity sentence and the text of the addendum tied to sub-calls, and keeps its general advice verbatim (revised the same day: the first draft also deleted that advice); T1 is read as recursion together with its sub-call text, with no reading conditioned on T2 and no extra arm; the fallback session re-runs L0; the reply is cited as "the mentor's reply R9". Still PROPOSED as a whole.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why (the mentor's reply R9, relayed by the project lead on 2026-11-25) [doc].**
- The depth-0 baseline must be controlled first. Step A's test 2 (d1 − L) compares sub-calls that work with sub-calls that are advertised but cannot be used: arm L has the library's full prompt, which describes `llm_query`, `llm_query_batched`, `rlm_query` and `rlm_query_batched`, and a REPL in which the runner refuses every call with an error string. It is not a comparison of recursion with no recursion.
- [Src] arm L at depth 0 attempted 12,721 blocked sub-calls in v5 ([results/attr-h1h2.md](../results/attr-h1h2.md)).

**Question.** At 16K with Qwen3-4B, does depth 1 score differently from a depth-0 baseline whose prompt and REPL contain no sub-calls at all (T1)? And does advertising sub-calls that are blocked cost or help at depth 0 (T2)? [Syn]

**Arm L0 (new; depth 0).**
- **Prompt:** arm L's system prompt (the library's `RLM_SYSTEM_PROMPT` with `ORCHESTRATOR_ADDENDUM`, exactly the depth-1 prompt) with exactly the text about sub-calls **deleted**. Nothing is added or reworded; everything else, including general advice that does not depend on sub-calls, is kept byte for byte and in place. The deletions are a fixed list in the runner (`L0_DELETE_TEMPLATE`, `L0_DELETE_ADDENDUM`), applied to the installed library's text at run time:

| # | Source (`rlm/utils/prompts.py` at d04208a) | Deleted passage | Characters |
|---|---|---|---|
| 1 | system prompt, line 1 (identity) | "a Recursive Language Model (RLM): " (the line then reads "You are a language model with a prompt, …") | 34 |
| 2 | system prompt, line 2 | ", which has access to LLM calls as a function" | 45 |
| 3 | system prompt, REPL list | the three lines on `llm_query`, `llm_query_batched` and `rlm_query` / `rlm_query_batched` | 531 |
| 4 | system prompt, read-budget line | ", so for longer payloads slice `context` and pass slices through `llm_query` rather than `print`-ing them whole" (the line then reads "REPL outputs over ~20K characters are truncated. The REPL is NOT a Jupyter cell — …") | 111 |
| 5 | addendum, paragraph 1 | "As an RLM, you should act as an orchestrator, not a solver." (59) with the paragraph separator after it (2 line breaks) | 61 |
| 6 | addendum, paragraph 2 | "sub-LLM / " (the plan "decomposes into REPL steps") | 10 |
| 7 | addendum, paragraph 2 | " and which sub-LLM call (if any) it issues" | 42 |
| 8 | addendum, paragraph 3 | " Push every long-context operation … into `llm_query` / `llm_query_batched` calls instead of pulling that text into your own message stream." | 304 |
| 9 | addendum, paragraph 3 | " — sub-LMs are for when the raw text won't fit or the question needs semantic interpretation" (the parenthesis then ends "… just read it directly.)") | 92 |
| 10 | addendum, paragraph 3 | ": if you want a recap, ask `llm_query` for a 1–2 sentence summary and `print` only that" (the sentence then ends "… the same way raw `context` does.") | 87 |
| 11 | addendum, paragraph 3 | " Aggregate the small results back in the REPL." | 46 |
| 12 | addendum, paragraphs 4–6 | the paragraphs on what sub-LLMs see, the sub-call budget (~100K characters per prompt, ~20 prompts per batch), and "Reserve your own tokens … Delegate everything else.", each with the separator before it | 1,744 |

  - **Kept in paragraph 3, verbatim and in place (general advice):** "Your own context window is small." (33 characters); the parenthesis "(Conversely: if a Python keyword / regex search over `context` would already pin the answer, or if a single visible passage already contains it, just read it directly" (166) with its closing ".)"; "Long REPL stdout pollutes history the same way raw `context` does" (65) with its full stop. Paragraph 3 of L0 thus reads: "Your own context window is small. (Conversely: if … just read it directly.) Long REPL stdout pollutes history the same way raw `context` does." Its word "Conversely" referred to the deleted sentence; it is kept because nothing is reworded.
  - **Why row 11 is deleted:** "Aggregate the small results back in the REPL." closes the paragraph that tells the model to push work into `llm_query` / `llm_query_batched` calls and follows the advice to ask `llm_query` for a recap; its "small results" are the sub-call results, so it belongs to the sub-call text.
  - **Kept elsewhere:** the `context`, `SHOW_VARS` and `answer` items, the REPL and `print` rules, the probing strategy, the turn rule, and the planning-and-verification part of paragraph 2 (plan the turns, print a sample, verify, submit a best inference before running out of turns).
  - **Totals [Src]** (`tools/test_cb.py` C1–C3, with the installed library): arm L 5,357 characters, sha256 prefix `64ba1c0e5543f4f4` (= v5 and Step A); **arm L0 2,250 characters**, sha256 `1638694f9c02a7c17491d066b3dc7aeba1ceafccfdc28553b0e50816dc566af5` (`L0_FINAL_SHA256`); **3,107 characters deleted** in the 12 passages (34 + 45 + 531 + 111 + 61 + 10 + 42 + 304 + 92 + 87 + 46 + 1,744). L0 equals L with exactly these passages deleted.
  - **Line breaks are counted with their passage:** row 3 holds three whole lines with their 3 line breaks; row 5 is the 59-character sentence plus the 2 line breaks of the separator "\n\n" after it; row 12 holds the separators before paragraphs 4, 5 and 6 (6 line breaks). The other rows contain no line break.
  - **No sub-call term left:** the case-insensitive pattern `L0_FORBIDDEN` (`llm_query`, `rlm_query`, sub-LLM, sub-LM, sub-call, LLM call, recursi…, RLM, orchestrat…, delegat…, batched, sub-model) finds 0 matches in L0 and 41 in L.
  - A missing or repeated passage, a different final prompt or a remaining match aborts the run.
- **Metadata user message:** the sentence " Each sub-LLM call can handle roughly ~100k tokens at once." is removed (59 characters), by the runtime patch of arm P' (unchanged); nothing else changes.
- **REPL:** none of `llm_query`, `llm_query_batched`, `rlm_query` and `rlm_query_batched` is defined. A runtime patch of `LocalREPL.setup` and `_restore_scaffold` drops the four names from the REPL's globals (no library file is edited; CLAUDE.md rule 3). A function the model defines itself under one of these names stays in its own namespace.
- **Process measure (counts only):** per L0 run, the code blocks and iterations whose stderr reports "NameError: name '<one of the four>' is not defined" (`subcall_name_error_blocks`, `subcall_name_error_iters`), next to the existing count of such calls written in code (`code_mentions_llm_query`). As with any error in a code block, the block's new variables are lost.

**Design (as Step A and v5 except the new arm).** Qwen3-4B-Instruct-2507 at `cdbee75…`; the 40 option-H tasks (task set `h40`) × seeds 1–4 = **160 new L0 runs**, scored; 20,000-character cut, 12 iterations, root `max_tokens` 2,048, 900 s per task (checked between iterations), temperature 0.7 / top_p 0.8 / top_k 20, `--max-model-len 32768`, R9 off (client timeout 600 s; the library's 300 s socket timeout), depth-1 patches R4–R8, the v5 shard (validation-00003, revision `81d2f8d9…`, sha256 check fatal). Run order task-major; per task and seed: the sampled L run (if any), L0, the sampled d1 run (if any).

**Reuse of d1 and L, and the determinism sample.**
- **d1 = Step A** (version 7) and **L = v5 arm L** (version 5) are reused only if all 20 runs of a determinism sample, re-run in the same session, reproduce their sources.
- **Sample** (`tools/cb_prepare.py`, rule in its docstring, fixed before the draw): the 160 Step A run ids ordered by sha256("clean-baseline sample d1", run id), first 10; the 160 v5 arm-L ids ordered by sha256("clean-baseline sample L", run id), first 10. Ids only, in `tools/cb_runs.json`.
  - d1: `oolong_14000052_d1_L20000_s4`, `…14000058_…_s3`, `…14000014_…_s4`, `…14000055_…_s3`, `…14000048_…_s4`, `…14000058_…_s1`, `…14000016_…_s4`, `…14000018_…_s2`, `…14000017_…_s3`, `…14000040_…_s3`. They made 0 to 392 completed sub-calls in Step A (5 of them about 388, in batches); 37 to 254 s.
  - L: `oolong_14000038_d0_L20000_s1_L`, `…14000027_…_s3_L`, `…14000034_…_s3_L`, `…14000028_…_s1_L`, `…14000014_…_s3_L`, `…14000056_…_s2_L`, `…14000020_…_s2_L`, `…14000061_…_s1_L`, `…14000041_…_s1_L`, `…14000012_…_s3_L`.
- **Identical** means the same final response, iterations, attempted sub-calls and score, and the same root response in every trajectory iteration (the noisy-oracle rule).
- **If any sampled run differs, or is missing after the re-run step, the results are not read with the reused rows.** The registered fallback is **one further session**, approved in advance with this pre-registration, with its own cap:
  - d1 sample failed (L passed): variant `cb-full-d1`: all 160 d1 runs and all 160 L0 runs (output `cb2/`; cap 41,400 s);
  - L sample failed (with or without d1): variant `cb-full-d1-L`: all 160 d1, 160 L and 160 L0 runs (output `cb2/`; cap 41,400 s).
  - The analysis then uses `--cb2 … --full` (and `--full-L`): d1, L0 (and L) come from that session only; L comes from v5 when the L sample passed. The first session's L0 rows are compared with the fallback's, descriptively.
- **Precedents [Src]:** the noisy-oracle sample reproduced Step A 10/10 at depth 1 with a later runner; the H1/H2 sample reproduced v5 P and L 20/20; the read-budget sample at 131K did not (2 of 11 depth-1 runs differed: a 900 s timing boundary and a batched sub-call reply). Five of the sampled d1 runs made about 388 sub-calls each, in batches, so the d1 sample may fail [Hyp].

**Confirmatory tests (family "clean baseline"; separate from every other family).**
- **T1 (primary) = d1 − L0:** depth 1 against a depth 0 that differs from L only in the text tied to sub-calls: the identity "a Recursive Language Model (RLM)", the claim that the REPL has access to LLM calls, the four sub-call functions and their descriptions, the clause on passing slices through `llm_query`, the orchestrator sentence, the sub-LLM clauses of the plan, the advice to push work into sub-calls and to aggregate their results, the paragraphs on what sub-LLMs see, the sub-call budget and delegation, and the metadata sentence on sub-LLM capacity; and in the REPL functions themselves. Recursion cannot be offered without this text, so T1 measures **recursion together with its sub-call text**.
- **T2 (secondary) = L − L0:** the cost (or benefit) of sub-calls that are advertised but blocked.
- Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip permutation test with the task as the unit (G1). Mean score secondary (Monte Carlo, 200,000 flips, seed 20261026).
- **Unit, sides and the smallest attainable p [Src]/[Syn]:** the flipped unit is the task; each test uses all complete tasks (40 when the data are complete), not only the G3 tasks. A task whose difference is 0 contributes nothing (`stepa_analysis.exact_p`), so with k tasks that differ the smallest two-sided p is 2 / 2^k: 0.0625 (k = 5), 0.03125 (6), 0.015625 (7). Holm rejects when p < its level (`oracle_analysis.holm`): the first test needs **k ≥ 7** differing tasks to be rejectable at 0.025, the second k ≥ 6 at 0.05. G3 is a use condition on sub-call use, not the size of the test; it does not limit the tests. In the dry runs 21 tasks differed in T1 (16 up, 5 down) and 25 in T2 (21 up, 4 down), which is why their p values (0.010267, 0.000328) are far below these floors; they are Step A's recorded Δ_P and G2.
- **Holm over {T1, T2}:** the smaller p at 0.025, the other at 0.05 only if the first is rejected.
- **Use condition (G3, as Step A):** T1 is read as a recursion effect only if ≥ 5 of the 40 tasks have ≥ 1 completed sub-call in ≥ 2 of 4 seeds in the d1 rows used; otherwise "availability, not use". Step A met it with 31 tasks.

**Pre-registered readings.**
- **T1:**
  - **Detected increase:** depth 1 (recursion together with its sub-call text: sub-calls available and working, library prompt) scores higher than a depth-0 baseline whose prompt and REPL hold no sub-calls: in this setting, recursion with its sub-call text beats no recursion.
  - **Detected decrease:** recursion together with its sub-call text scores lower than the depth-0 baseline without sub-calls.
  - **Not detected:** no difference ≥ the MDE between recursion (with its sub-call text) and a no-recursion baseline.
- **T2:**
  - **Detected decrease (L < L0):** advertising sub-calls that are blocked costs score at depth 0.
  - **Detected increase (L > L0):** the prompt that advertises sub-calls, with the calls blocked, scores higher than the clean prompt; the deleted text helps at depth 0 although no sub-call can run.
  - **Not detected:** no cost or benefit ≥ the MDE from advertising blocked sub-calls.
- **T2 = L − L0 keeps its meaning:** the cost (or benefit) of the sub-call text and functions when the calls are blocked. L0 differs from L by a bundle tied to sub-calls (the deleted text, the metadata sentence and the absent functions); T2 does not separate its parts. [Syn]
- **MDE caveat:** about 13 points at 40 × 4 if depth-1 noise equals 16K depth-0 noise ([results/power-mde-16k.md](../results/power-mde-16k.md)); depth-1 noise is unverified. Not detected ≠ no effect.
- **Set after results were seen [doc]:** this design, its MDE note (about 13 points, computed from v5's data) and its tests were written after the results of v5 (G2 +16.9 points), Step A (d1 − L −3.8, d1 − P +13.1) and H1/H2 were known.

**Exploratory (no confirmatory claim; uncorrected).** L0 − P (v5 P); d1 − L recomputed (Step A's test 2, −3.8 recorded, for reference); process measures per arm (turns, runs out of turns, characters printed, seconds per run, sub-call counts); L0's attempts at the absent functions (runs and code blocks with the NameError, calls written in code); results per context window (2 windows).

**Data rules (as for H1/H2).** A run counts with its recorded score whatever its status; the first executed copy of a run id is used. Listed runs not executed (missing or `skipped_budget`) are re-run in **one** further session (approval needed); the analysis then uses `--after-rerun`; without it the script refuses incomplete data (exit 2). A sampled run still missing after that counts as failing the determinism check. Tasks still incomplete are excluded and reported. **The analysis runs once.**

**Runner (built, not committed as a kernel; `tools/cb_build.py`).**
- Source: the registered runner of `5015be1` (`kernel/run_rlm.py`, sha256 `a54e461d…`, session line `"b131k"`: Qwen3-4B, R9 off, no thinking control), read with `git show`; `kernel/` stays unchanged.
- Edits (each anchor must occur exactly once): **E0** `MAX_MODEL_LEN` 32768 (as v5 and Step A; `"b131k"` used 65536); **E1** the arm-L0 definitions (deletion lists, `l0_system_prompt`, `no_subcall_functions`, `subcall_name_errors`); **E2** arm L0 in `run_one`; **E3** the metadata patch and the REPL patch for L0; **E4** the L0 process counts; **E5** the session block (`CB_SESSION`, the samples of `tools/cb_runs.json`, `cb_session_phases`). Reverting E5…E0 gives the registered runner byte for byte (`tools/test_cb.py` A2).
- **Variants** (differ only in the line `CB_SESSION = "…"`; one phase each: configs `20000:1…4`, depths 0 and 1, arms `L,L0`, task set h40, scored, default start guard 900 + 120 s; kernel `bnnguynhu/rlm-feasibility`, the metadata of `5015be1`):

| Variant | Runs | Output | Cap (`--timeout`) | sha256 of `run_rlm.py` |
|---|---|---|---|---|
| `cb-main` | 10 L + 10 d1 (sample) + 160 L0 = 180 | `cb/` | 28,800 s (8 h) | `1005c3c395ea063b8c3d8574fdc66784ecf319983f35c97d1717a20146a2326e` |
| `cb-full-d1` (fallback) | 160 d1 + 160 L0 | `cb2/` | 41,400 s | `00ce2b9d163ff7062bbd6e1d67a7bca672aa4859205de5d3f742d6ab19a2e003` |
| `cb-full-d1-L` (fallback) | 160 L + 160 d1 + 160 L0 | `cb2/` | 41,400 s | `606baf6ccd313db0ea5c6ade620e16c5a1ebcf64551a7e19a26767b14bcf90de` |

- Output downloaded to `outputs/cb/` (fallback `outputs/cb2/`); rows, trajectories and the vLLM log are git-ignored by the existing rules (checked with `git check-ignore`).

**Checks before any GPU run [Src].** `tools/test_cb.py`: **21 / 21 pass** (2026-11-25; checks A1–A3, B1–B2, C1–C5, D1, E1–E4, F1, G1–G4, H1):
- A: the builds, the pinned sha256, the edits only, one-line differences between variants;
- B: constants of every variant (model and revision, 32768 also as `start_vllm`'s default, R9 off, client 600 s / socket 300 s, no thinking control, cap, phase, run lists of 180 / 320 / 480) and the run order (the worker's loop: per task and seed L, L0, d1);
- C: the prompts (table above), the metadata sentence, an abort on a changed library text;
- D: the L0 REPL (no function before or after a block, a call gives a NameError that is counted, the model's own function works, the patch is undone);
- E: **mock dry run** (the built `cb-main` runner's own worker command, `tools/mock_openai.py`, the local 16K shard; one L, one L0 and one d1 run of the first task): exit 0; the L and d1 rows and request bodies are identical to those of the registered `5015be1` runner; the L0 requests carry the L0 system prompt and a metadata message without the sentence; the L0 row records 0 sub-calls, 1 NameError block and a score;
- F: `tools/cb_prepare.py` rebuilds `tools/cb_runs.json`;
- G: analysis dry runs: stand-ins (L0 := v5 P, the sampled rows = their sources) give T1 = +13.1 points, p = 0.010267 (= Step A's recorded Δ_P) and T2 = +16.9, p = 0.000328 (= G2), G3 31 tasks; incomplete data exit 2; one sampled d1 row changed exit 3 with `cb-full-d1` named; a bad `--full` exit 2; stand-in fallback rows reproduce T1;
- H: `tools/cb_cost.py`, every check passes.

**Tools (sha256 as registered; all under `experiments/rlm-repro/`).** `tools/cb_prepare.py` `3b3748df5b4c0a8b1e788a92808e2fbb68ba1a1bd0e5bd1565d569d517e8a564`; `tools/cb_runs.json` `4acfebd4494d38018bf88d9dad2d28eec7116c642bed9add80aeeab31b5243f2`; `tools/cb_build.py` `4b28684f3a0ee01a450646868eebef9ec6b31208f2e883738437d80a48de713f`; `tools/cb_cost.py` `1c410cee04ff5a3af9c986889b3a78680d2c39e61567c3014a43241e6a8db4d5`; `tools/cb_analysis.py` `1985992ffb825c7a4552174b7146c2ceac192f9f90da7c6dc0c8eba283bb5917`; `tools/test_cb.py` `b2010f8099e27dfbcdfd063e70b4e6b0d77910affe2fac03075bda2aeebe308a`.

**Analysis script** `tools/cb_analysis.py`, written before any L0 run; reuses `tools/stepa_analysis.py` (`8f9993b9…`) and `tools/oracle_analysis.py` (`511d81fc…`), pinned and unchanged. Command after the download (from `experiments/rlm-repro/`): `python3 -I -B tools/cb_analysis.py --v5 outputs/v5/results.jsonl --stepa outputs/stepA/results.jsonl --cb outputs/cb/cb/results.jsonl --shard <scratch>/shards19/data/validation-00003-of-00009.parquet --json outputs/cb_analysis.json > outputs/cb_analysis.txt` (fallback: add `--cb2 outputs/cb2/cb2/results.jsonl --full` and, if the L sample failed, `--full-L`). Exit 0 done; 2 incomplete data; 3 determinism check failed (the fallback variant is named).

**Cost (measured times) [Src]/[Hyp]** (`tools/cb_cost.py`; 100,000 repetitions, seed 20261125).
- **Measured:** setup of version 16 933.3 s; mean seconds per run v5 P 46.2, L 61.5, H1 72.5, H2 39.6, Step A d1 87.7.
- **Models [Hyp]:** an L0 run takes as long as the v5 L run of the same task and seed (point); sensitivity: the slowest of P, L, H1 and H2 of the same task and seed (max; mean 115.3 s, a pessimistic bound).

| Session | L0 model, time scale | Point GPU-h | Resampled p50 / p90 / p99 | All runs start |
|---|---|---|---|---|
| `cb-main` (cap 8 h) | point, ×1.0 | **3.52** | 3.50 / 3.87 / 4.23 | 100.0% |
| `cb-main` | point, ×1.5 | 5.11 | 5.08 / 5.64 / 6.18 | 100.0% |
| `cb-main` | max, ×1.0 | 5.91 | 5.88 / 6.50 / 7.07 | 100.0% |
| `cb-full-d1` (cap 11.5 h) | point, ×1.0 | 6.97 | 6.93 / 7.77 / 8.56 | 100.0% |
| `cb-full-d1-L` (cap 11.5 h) | point, ×1.0 | 9.71 | 9.63 / 10.83 / 11.26 | 95.3% (skipped runs go to the re-run step) |

- **How the scale works [Src]:** the factor multiplies the run times only; the setup (933.3 s) and the saving margin (300 s) are not scaled. Sum of run times at ×1.0: 11,450.7 s. Point at ×1.5 = (933.3 + 1.5 × 11,450.7 + 300) / 3,600 = **5.11** GPU-h, not 1.5 × 3.52 = 5.28. The 6.18 of the same row is the 99th percentile of the resampled distribution at ×1.5, not a point estimate.
- **Cap:** `cb-main` 8 h (at most 8.0 GPU-h); a fallback session at most 11.5 GPU-h.
  - **Check of the 8 h cap:** it holds the point model up to ×1.5 at the 99th percentile (6.18) and ×2.0 at the 90th (7.40), and the slowest-arm model at the 99th (7.07), with every run started in 100% of repetitions; at ×2.0 every run starts in 96.5% (at the 99th percentile 9 runs are skipped and go to the re-run step). The cap bounds the GPU-h charged; 28.23 h were left in the week.
- **Quota [Src]:** `kaggle quota`, 2026-11-25 00:57 +07: 1.77 of 30 GPU-h used in the week ending 2026-11-28, 28.23 left; the cap of `cb-main` fits.

**Limits.** One model (Qwen3-4B), one length (16K), one read budget, trec_coarse only (2 context windows). The reuse of d1 and L assumes the determinism the sample checks. L0 removes a bundle of text and the functions together. Some deleted text is framing rather than a description of a call, and it is deleted because it is tied to sub-calls: the identity "a Recursive Language Model" (keeping it would leave a sub-call term in L0), the orchestrator sentence, "Aggregate the small results back in the REPL.", and "Reserve your own tokens for high-level decisions". Its own effect is part of T1 and T2 and is not measured separately. The kept "Conversely" now refers to a deleted sentence [doc]. The comparison stays depth 1 against depth 0 with the same model; the root's own code and the 12-turn cap are unchanged. [Syn]

**Deviation (2026-11-26):** the registered command used the system python3, which lacks pyarrow; the first run exited with ModuleNotFoundError before printing any result. The analysis was re-run once with .venv/bin/python, the same script (sha256 1985992ffb825c7a4552174b7146c2ceac192f9f90da7c6dc0c8eba283bb5917) and the same arguments. `tools/test_cb.py` had not run the script with `--shard`, so the checks did not reveal the missing module. [doc]

### Aggregate-aware correction (family "aggregate-aware correction"; offline, 0 GPU-h)
**Status.** APPROVED 2026-11-25 by the project lead (offline, 0 GPU-h; the analysis runs once with the registered command). Pre-registered in `1882bc2` and amended in `05394de` (PROPOSED 2026-11-25); at approval no rule had been computed (only `--self-check-only` and the tests on synthetic data had run). [doc]
- **Decisions of the project lead on the draft (2026-11-25) [doc]:** B1 decides at the 3,066-check end point; C1's matrix from every pair of the checked questions, add-one smoothing and rounding halves up; C1's GO condition is D-1 (mean net ≥ 14 and 5th percentile ≥ 0); the checked questions' labels are replaced by gold in every run, and the matrix corrects the remaining lines (revised the same day). Still PROPOSED as a whole.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].** The mentor's reply R9 (relayed 2026-11-25) asks to work on method directions (b) and (c) first. Direction (c): correct the aggregate (the counts the root computes) for the sub-model's known confusion, instead of checking single labels. Direction (b): spend a checker's budget on the labels whose errors are most likely to flip the answer. Post hoc: this design follows the G, M1 and "checker strength and confidence" results (F STOP; K1 STOP; K-direct AUROC 0.655). [Src] [results/checker-strength-confidence.md](../results/checker-strength-confidence.md)

**Units and answer level [Src].** As the margin-targeted gold checks and "checker strength and confidence": the 50 S1 depth-1 runs (9,251 single-question labels; 747 questions) and the errors-only answer of `822da80` (in-scope lines: the run's parsed label where it asked the line's question with a parsable reply, the gold label elsewhere); 32 runs differ from gold. A run is **fixed** if its answer after the rule equals the gold answer and the errors-only answer did not; **broken** in the opposite case. The checker is gold.

**C1 — gold checks of m questions plus count correction with a confusion matrix (direction (c); its primary rule).**
- **Draws:** for d = 0…999, the 747 questions ordered by sha256("aac C1 draw", d, unit); the first m are checked by gold. **Cost: m checks**, one gold label per question, used in every run that asked it. Draws are nested across m.
- **Substitution:** in every run, the label of a checked question is replaced by its gold label. With m = 200 this replaces about 2,477 of the 9,251 (run, question) labels on average (9,251 × 200 / 747; printed per m).
- **Matrix from the checked questions:** over every (run, question) pair of the 50 runs whose question was checked and whose parsed label exists, C[i][j] = pairs with gold label i and parsed label j (6 × 6). **Smoothing: add one to every cell**; M[j | i] = (C[i][j] + 1) / (Σ_j C[i][j] + 6).
- **Correction of the remaining lines, per run:** o = counts of the parsed labels over the in-scope lines the run asked with a parsable label whose question was **not** checked (n of them). Estimated true counts t = argmin ‖A t − o‖² subject to **t ≥ 0 and Σ t = n**, with A[j][i] = M[j | i]. Method: the equality-constrained least-squares solution on every support of the 6 labels; the feasible one with the smallest residual (exact; ties to the earlier support in a fixed order; the full support first, which is optimal whenever it is feasible).
- **Answer:** corrected count of a label = t + the gold labels of the checked lines + the gold labels of the other in-scope lines (not asked, or without a parsable reply: exactly as in the errors-only answer). **Each corrected count is rounded to the nearest integer (halves up)**; then the task's rule (`tools/subcall_repeat_analysis.answer_of`): count_one the rounded count; compare_two the comparison of the two rounded counts; argmax / argmin the unique top candidate (a tie gives no answer, which counts as wrong).
- **Decision (D-1):** **GO** if, over the 1,000 draws at **m = 200**, the mean of (fixed − broken) is **≥ 14** **and** its 5th percentile (nearest rank: the 50th smallest of 1,000) is **≥ 0**; **STOP** otherwise. Reason: a user draws one sample of questions, so a GO also requires no net harm in at least 95% of the draws.
- **Descriptive:** the same at m ∈ {50, 100, 200, 400, 747} (m = 747: every question checked, so every line is gold); the 5th / 50th / 95th percentiles of the net; by task kind at m = 200; runs whose result changed; the mean number of labels replaced; at m = 200 the **substitution alone** (the same draws, no correction), which separates the matrix's contribution; the **correction alone with the matrix of all 747 questions** (no substitution), the "true matrix" bound.

**B1 — checks targeted by the risk that the answer flips (direction (b); its primary rule).**
- **Probabilities:** K-direct of "checker strength and confidence" (747 units, softmax over the 6 labels; `outputs/labelcheck/csc/labelcheck/k_scores.jsonl`, sha256 `a613ef13…`; `tools/csc_analysis.k_table`).
- **Observed lines** of a run: the in-scope lines it asked with a parsable label (as M1's observed margin; the other lines are unknown to a checker without gold).
- **Model:** each observed line's label is drawn independently from K's distribution for its question; the observed answer is the task's rule on the observed labels. **Risk** R(run) = P(the rule's answer on the drawn labels ≠ the observed answer). Exact for count_one (Poisson-binomial count of the candidate) and compare_two (distribution of the difference of the two counts); **Monte Carlo for argmax / argmin** (10,000 samples, `random.Random` seeded by sha256("aac B1 mc", run)).
- **Contribution** of an observed line: R(run) − R(run with that line fixed at its observed label), computed the same way (exactly with prefix and suffix distributions; for argmax / argmin with the same samples). Lines that are not observed contribute 0.
- **Order:** all 9,251 (run, question) pairs by contribution, largest first; ties by sha256("aac B1 order", run, unit). The first **3,066** pairs (the checks of G-named) get their gold label.
- **Decision:** **GO** if fixed − broken **≥ 14** at 3,066 checks (the end point, as K1); **STOP** otherwise.
- **Descriptive:** the curve on a grid of 500 to 9,000 checks; the checks needed for net ≥ 14 on the full order; by kind at the budget; R (random pairs) and W (whole runs in random order, 1,000 draws; draw 0 and the distribution) at the same checks; K1's recorded 10 / 1 for reference.

**Set after results were seen [doc]:** the threshold net ≥ 14 (from the family "mechanism"), the budget of 3,066 checks (G-named), m = 200 and the 5th-percentile condition were fixed after the label-check pilot, G, M1 and "checker strength and confidence" results were known.

**Two primary rules of two directions,** each decided on its own; no statistical test (gold checker), a threshold only; no correction across them.

**Inputs and self-checks (stop on failure; exit 2, nothing written).** Pinned tools: `label_check_analysis.py`, `margin_gold_analysis.py`, `labelcheck_prepare.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py`, `csc_analysis.py` and `csc_prepare.py`, unchanged; the K scores file has the recorded sha256 and 747 valid rows. Reproduced: the recorded errors-only counts; the pilot's G results (9,251 / 32 / 0; 3,066 / 7 / 1; 3,066 / 6 / 0); M1 (26 runs, 2,944 checks, 17 fixed, 0 broken); **K1 (3,066 checks, 10 fixed, 1 broken)**. `--self-check-only` passed on 2026-11-25 (no rule computed). Output: aggregates only, scanned for label names and questions.

**Tools.** `tools/aac_analysis.py` and `tools/test_aac_analysis.py`: **19 / 19 pass** on synthetic data (2026-11-25; checks T1–T7, T7b–T7d, T8–T16):
- the constrained least squares (identity, exact mixtures, 300 random cases optimal by the KKT conditions) and the add-one matrix;
- C1 fixes a run with systematic errors without breaking a clean run, the identity matrix changes nothing, nested draws, the decision line;
- C1's substitution (checked questions take their gold label in every run and leave the corrected counts), the matrix from the checked questions only, every line gold when every question is checked, the cost of m questions, and rule D-1 (GO; STOP on a 5th percentile below 0; STOP on a mean below 14);
- B1 risks and contributions equal brute-force enumeration for count_one and compare_two; the argmax Monte Carlo is within 0.02 of the exact risk and repeatable; the order, the decision line and the report;
- the run-once guard and the refusal of another K scores file;
- a timing on synthetic data of the real size: about 3 minutes for the full analysis.

**Tools (sha256 as registered).** `tools/aac_analysis.py` `986f6f44d911e04f8ec71222a7c70cbf681d15a9fb53ab8b0378c05121aa81fd`; `tools/test_aac_analysis.py` `60f3b1fc0f15ebbc9b1c3333b40edf8b3d0369888366c20beee1fc4093507fbe`.

**Command** (from `experiments/rlm-repro/`; once): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/aac_analysis.py --shards '<scratch>/shards19/data/*.parquet' --out outputs/aac_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`.

**Limits.** Errors-only upper bound (assumes the root aggregates exactly); 50 runs from 36 tasks over 2 context windows; post hoc motivation; K-direct's AUROC is 0.655 and B1's independence model ignores correlated errors within a run; C1 uses gold labels to estimate the correction, and its matrix comes from the same runs it corrects (in-sample); C1 counts a check per question (applied to every run that asked it), B1, K1, M1 and G per (run, question) pair, so their budgets are not directly comparable; the rounding makes count_one demand an exact count; the checker is gold.

**Amendment of the decision rules (2026-11-25, project lead; before any rule was computed) [doc].** The two decision lines above ("Decision (D-1)" of C1 and "Decision" of B1) are replaced by the following; everything else stays as written.
- **C1:** **GO** if all three hold over the 1,000 draws at m = 200: (i) the mean of (fixed − broken) is **≥ 14**; (ii) its 5th percentile is **≥ 0**; (iii) for each draw, d = net(C1) − net(substitution only, the same m questions, no correction); the **mean of d is > 0 and the 5th percentile of d is ≥ 0**. **STOP** otherwise. Reason: condition (iii) makes sure that a GO comes from the correction with the matrix (direction (c)), not only from the gold labels of the m questions.
- **B1:** **GO** if (i) fixed − broken **≥ 14** at exactly 3,066 checks **and** (ii) that net is **above the 95th percentile of W** (whole runs in random order, 1,000 draws; `tools/csc_analysis.w_dist`, nearest rank) at the same checks. **STOP** otherwise. Reason: to avoid a GO like M1's, which came from another factor (the number of whole runs that fit) and not from the choice of labels.
- Percentiles are nearest-rank (the 50th smallest of 1,000 for the 5th; the 950th for the 95th). The output prints d's mean and 5th / 50th / 95th percentiles, and both conditions of each decision.
- **Tools after the amendment (sha256 as registered):** `tools/aac_analysis.py` `9b8449e8d768950f39005b10c11ce6e7e41a79b75ec6566ec675623e3fdecc6f` (functions `c1_decide` with d, `b1_decide`); `tools/test_aac_analysis.py` `4a3f6ef6e273d3cc454f2109a3b644b352c34fe5affdaf9f001c3ad5cb9762df`: **22 / 22 checks pass** on synthetic data (new: T7e, condition (iii), with cases that meet (i) and (ii) but fail (iii) through its mean or its 5th percentile, and a case that meets (i) and (iii) but fails (ii); T7f, the report lines; T12b, B1's condition (ii), including a net equal to and a net below W's 95th percentile). `--self-check-only` passed again (errors-only counts, G, M1, K1 reproduced; no rule computed).

### Decomposition strategies (post hoc, descriptive; offline, 0 GPU-h)
**Status.** POST HOC / DESCRIPTIVE. Planned 2026-11-27 on the project lead's order after the mentor's reply on method (relayed 2026-11-27: change how the root splits the work so that the answer depends less on single labels; this direction first). No confirmatory test; no p-value is printed; the words "detected" and "not detected" are not used for its results. This plan, the script and its tests are committed before the run; the script runs once with the command below. No score of any source was read for this analysis before the plan was committed.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Question [doc].** Which ways of splitting the work do the depth-1 roots choose, and how do label accuracy, error propagation to the answer and the run's result differ between them? The answer is descriptive input for a root-level intervention; the strategy is chosen by the root, so differences between strategies are confounded with task difficulty.

**Data [obs].** Depth-1 rows (arm "lib", first executed copy per task and seed; 160 runs and 40 tasks per source), each source reported on its own, nothing pooled:
- **S1 (primary):** `outputs/stepA/` (Step A, version 7; Qwen3-4B-Instruct-2507; trec_coarse 16K, 2 context windows).
- **S4 (primary, a repeat of S1):** `outputs/cb2/cb2/` (cb-full-d1, version 26). Configuration checked against S1 before the plan (printed again by the script): same (task, seed) set; equal per-run fields model, cut, depth-1 patches, kind, answer type and context length; identical package freezes; equal shard, shard sha256, revision and model records. **152 of its 160 runs equal S1's runs** (response, iterations, sub-calls attempted; counted 2026-11-27 without reading scores), so S1 and S4 are not independent samples; the 8 differing runs are reported as the S1 vs S4 comparison.
- **S2 (secondary, descriptive):** `outputs/wrep/wrep/` (version 15; Qwen3-4B; app_reviews, formality, negation and yahoo, 8 windows).
- **S3 (secondary, descriptive):** `outputs/m8b2_s{1,2,3}/m8b2/` (versions 22–24; Qwen3-8B; trec_coarse 16K; enforced task limit).

**Classification rules (fixed before any score was read; structure of sub-calls only, no content copied).**
- **Sub-call kind:** for each completed sub-call (trajectory `rlm_calls`), q = number of distinct context questions of ≥ 20 characters in its prompt (`OracleTable.hits` of `kernel/run_rlm.py`, the rule of `tools/strategy_analysis.py`); nq = the task's count. per_question q = 1; per_chunk 2 ≤ q < 0.9 nq; whole_context q ≥ 0.9 nq; no_context_question q = 0.
- **Run strategy** (no_context_question sub-calls ignored): **(iv)** no context sub-call: iv_a no completed sub-call, iv_b only no_context_question sub-calls (the root reads by code); **(i)** per_question only; **(ii)** per_chunk only; **(iii)** whole_context only; **combined**: two or more of per_question, per_chunk, whole_context. (ii) is split by its chunk replies: **ii_lines** if more than half of its chunk sub-calls return per-line labels, else **ii_counts** (counts or summaries).
- **Reply type** of a sub-call with q ≥ 2: "lines" if the reply holds ≥ q / 2 label mentions (the full label, or its first word when no other label shares it; case-insensitive; bounded by non-alphanumerics; no overlap), else "counts". The runner's enforced-limit text (S3) is not a sub-model reply: its kind counts for the strategy, its reply is excluded from every accuracy.
- **Item lines** of a prompt: lines holding a context question of ≥ 20 characters, or, after removing an enumeration, quotes and a trailing comma, a context question of any length (for full data lines, the text after the instance marker). A line with ≥ 2 long questions makes the prompt not alignable.
- **Line labels of a "lines" reply:** aligned only if no reply line holds ≥ 2 label mentions and the reply lines with exactly one mention are as many as the item lines (≥ 2); paired in order; accuracy over items with a gold label; the share of aligned replies is reported.
- **Count pairs of a "counts" reply:** a bare integer reply with exactly one label named in the prompt's non-item lines; else every reply line (enumeration removed) with exactly one label and exactly one integer (first pair per label). Gold count: the item lines with that gold label (undefined if an item line has no gold). Error = reported − gold.
- **Choice of the agent [doc]:** the 20-character rule is kept because it reproduces the recorded counts; its miss is reported as a sensitivity line per source (no_context_question sub-calls whose prompt holds item lines of short questions only, and the iv_b runs that have one).

**Hand check (2026-11-27, before the plan; structure only, no gold label, no score; terminal only) [obs].** `--hand-check 14` showed 12 S1 runs (two per strategy, `random.Random(20261127)`; no S1 run is ii_counts) with, per chunk or whole sub-call, q, item lines, lines with two questions, reply type, mention count, alignment and the reply's masked shape (labels as a placeholder, digits and words masked). The agent's reading agreed with the rule for **12 of 12 runs** and **12 of 12 sub-calls** shown (6 "lines" replies: 3 aligned; the 3 not aligned had one label line more than the item lines, or fewer label lines than items, likely cut replies; 6 "counts" replies, all bare integers). Structural counts seen before the plan (all sub-calls, no scores): S1 strategies iv 84 (iv_a 73, iv_b 11), i 51, ii 13, iii 6, combined 6; no_context_question sub-calls holding only short-question item lines S1 30 of 1,661, S2 10 of 321, **S3 165 of 1,003**; "counts" replies with at least one count pair S1 12 of 38, S2 0 of 16, S3 1 of 152, so count errors are measurable almost only in S1, on very few sub-calls.

**Measures (per source and strategy, the coarse groups iv and ii, and all runs).** Runs; tasks; fully correct (score = 1.0) and mean score (points); completed sub-calls by kind; chunk and whole replies by type; (i) per-question label accuracy (`tools/strategy_analysis.parse_label`, parse rate, accuracy among parsable, per-run median for runs with ≥ 10 parsed); (ii)/(iii) aligned line-label accuracy and count errors (exact share, absolute-error distribution, mean signed error); **error propagation**: the errors-only answer of `822da80` (`tools/subcall_repeat_analysis.py`: in rule-resolved tasks whose rule reproduces the shard's answer, gold labels on every in-scope line except the run's wrong labels, from per-question parsed labels and aligned line labels; first label per question, an unparsable first replaced by a later parsable one): runs with line labels, runs whose errors-only answer differs from gold, and fully correct runs in each group. By question type (the shard's task type) × coarse strategy: runs, fully correct, mean score. Composition of the combined runs.

**Within-task comparison.** The root chooses its strategy, so per source: tasks whose four seeds use ≥ 2 coarse strategies (iv, i, ii, iii, combined); for each pair of strategies present in a task, mean fully correct and mean score of A's runs minus B's; per pair: tasks, mean difference (points), tasks higher / lower / equal. The number of comparable tasks is printed. Across sources: the S1 vs S4 runs that differ (strategy moves and fully correct in each). No p-value.

**Self-checks (stop on failure; exit 2, nothing written).** Pinned and unchanged: `tools/subcall_repeat_analysis.py` `b645c726…`, `tools/strategy_analysis.py` `aef765f4…`, `tools/coverage_analysis.py` `9782f597…`, `kernel/run_rlm.py` `a54e461d…`; the shards' size and sha256 against `tools/oolong_inventory.json`; 160 runs and 40 tasks per source; recorded numbers reproduced: S1 runs with a per_question / per_chunk / whole_context / no_context_question sub-call **51 / 19 / 12 / 61** and completed sub-calls 10,476 / 202 / 21 / 1,661 (`outputs/strategy_analysis.txt`, 16K d1); S4 completed sub-calls 13,734 and runs with one 87 (`outputs/cb_analysis.txt`); S4 runs identical to S1 152; single-question sub-calls with gold, parsable and accuracy S1 10,476 / 9,992 / 72.0%, S2 5,789 / 5,756 / 75.8%, S3 13,089 / 7,903 / 78.2% with 1,567 enforced-limit replies, and errors-only runs / differing S1 50 / 32, S2 28 / 9, S3 31 / 19 (`outputs/subcall_repeat_analysis.txt`); the output scan finds no label name and no question text. `--self-check-only` (structural checks and a scan of the output vocabulary; no gold label, no score used) passed on 2026-11-27.

**Tools (sha256 as registered).** `tools/decomposition_analysis.py` `24a37af271987870d74f8ba8abbd610e06c4d1faeb40643cd640d48f2df3e05b`; `tools/test_decomposition_analysis.py` `f73176878208e0d89fa42ce4bc83cddf91f2cb929095ff4dac5a63ca8d633eec`: **35 / 35 pass** on synthetic data (D1–D9: label mentions, kinds and reply types, item lines and alignment, count pairs, every strategy class, the errors-only answer, within-task pairs, an end-to-end run on four synthetic sources, and the refusals: existing output, pinned module changed, recorded number not reproduced, label name in the output).

**Command** (from `experiments/rlm-repro/`; once): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/decomposition_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/decomposition_analysis.txt > outputs/decomposition_analysis.stdout 2> outputs/decomposition_analysis.stderr; echo $? > outputs/decomposition_analysis.exit`, with the start time in `outputs/decomposition_analysis.when`.

**Limits.** Post hoc; the strategy is chosen by the root (confounded with task difficulty); 2 context windows (S1, S4, S3); one model per source; S4 repeats S1; small strategy groups (S1: ii 13, iii 6, combined 6 runs); within-task contrasts small and unadjusted; alignment and count parsing cover only part of the replies (shares printed); the errors-only answer is an upper bound that assumes exact aggregation by the root.

**Deviation (2026-11-27) [doc].** The first run (2026-11-27 21:56:22 +07) stopped at a self-check (exit 2, "S3: recorded single-question counts not reproduced"; nothing written, no result produced): the script counted the enforced-limit replies of every sub-call kind (1,680 = 1,567 single-question + 40 per-chunk + 73 no-context) instead of the single-question sub-calls with gold only (the recorded 1,567). With the project lead's approval only that count was changed (the counter moved into the single-question branch; no classification rule, threshold or measure changed): `tools/decomposition_analysis.py` `24a37af271987870d74f8ba8abbd610e06c4d1faeb40643cd640d48f2df3e05b` → `3ef26562e115bf95ff38655db195f4f5fa12fd0741d6e3b3d0c6d3a9ca3830e0`; `tools/test_decomposition_analysis.py` `f73176878208e0d89fa42ce4bc83cddf91f2cb929095ff4dac5a63ca8d633eec` → `9bfd9d9d1785c59c3a4350182285b75485bef15f6ec931a517203aab0e7d7619` (new check D10: limit text on a chunk and a no-context sub-call; **36 / 36 pass**; the old script fails D8 on it); `--self-check-only` passed. The first run's files are kept as `outputs/decomposition_analysis.attempt1.{stdout,stderr,exit,when}`; the analysis is re-run once with the command above.

### Sub-call formats (offline replay; family "sub-call formats"; one Kaggle session) — REGISTERED 2026-11-27
**Approved by project lead 2026-11-27, commit 25cbef6** (one Kaggle push of the session approved with it: kernel `bnnguynhu/rlm-subcall-formats`, `--timeout 10800`).
**Status.** REGISTERED 2026-11-27 (drafted the same day; the project lead's review of the draft settled the five open points below and added descriptive measures and limits; no criterion, gate or answer-level rule changed). No reply of any arm existed at registration.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].** The mentor's reply of 2026-11-27: change how the root splits the work so that the answer depends less on single labels. In the decomposition analysis ([results/decomposition-strategies.md](../results/decomposition-strategies.md)) none of the formats the roots chose made the answer robust: per-question labels were 72.0% accurate and the errors-only answer differed from gold in 32 of 50 S1 runs; per-chunk line labels were not more accurate (65.5% on aligned items). This experiment asks whether a sub-call format fixed by us, rather than written by the root, labels the same questions well enough to change answers, before any root is asked to use it.

**Units and answer level [Src].** As the label-check pilot: the 747 single-question units of S1 (Step A, Qwen3-4B-Instruct-2507, trec_coarse 16K; `tools/labelcheck_prepare.py`, unchanged) and the 50 S1 depth-1 runs in rule-resolved tasks with the errors-only answer of `822da80`. Per arm, the label of each question a run asked is replaced by the arm's judgement in every run; FIXED = errors-only answer differed from gold and now equals it; BROKEN = the reverse. **At most 32 runs can be fixed** (errors-only answer ≠ gold in 32 of 50).

**Arms** (Qwen3-4B-Instruct-2507; fixed prompts, not the root's; the templates hold the label names and live only in the git-ignored file `kernel_labelcheck/sf_templates.json`, sha256 `e118facc…`; only the sha256 is committed):

| Arm | Format | Requests | Judgement per unit |
|---|---|---|---|
| **R3** (definitions) | one multi-class prompt per unit with a one-sentence definition per label (written 2026-11-27 before any reply, without reading gold or any dataset example); seeds 1001–1005; the pilot's A sampling | 747 × 5 = 3,735 | plurality of the 5 parsed replies when unique, else the original label (the pilot's rule) |
| **R2** (symmetric binary) | the same template for every label c: "does this question belong to category c? yes / no" (the category list is shown in every prompt); **scored, not generated**: log-probabilities of the whole replies "yes" and "no", as K-direct | 747 × 6 = 4,482 (8,964 scorings) | p_c = softmax over {yes, no} for each label |
| **R1-keyed** (numbered batches) | 10 questions per call, numbered; one label per number in the fixed form "<number>: <category>"; units ordered by sha256("sub-call formats R1 order", unit) and cut into 75 batches (74 of 10, 1 of 7), the same batches for every seed; seeds 1001–1005 | 75 × 5 = 375 | per unit 5 item labels (a missing or unreadable item counts as unparsable); plurality as R3; no parsable item keeps the original label |

**Answer-level rule per question type** (S1's rule-resolved kinds; other kinds do not occur in S1 and stop the analysis):

| Question type | R3 and R1-keyed | R2 |
|---|---|---|
| count_one (12 tasks) | count of the target over the in-scope lines with the replaced labels | count = Σ 1[p_target > 0.5] over the asked lines, + the gold labels of the lines not asked |
| compare_two (21) | compare the two counts with the replaced labels | A and B counted **independently**: Σ 1[p_A > 0.5] and Σ 1[p_B > 0.5] (a line can count for both or for neither) |
| argmax / argmin (1 / 2) | as the task's rule | each asked line's label = argmax_c p_c (ties: the first label in the fixed order of the label list in the templates and the spec, recorded only by their sha256), then the task's rule |

Lines the run did not ask keep their gold label; asked lines without a complete judgement (R2 vector missing; R3 / R1 without a unique plurality) keep the run's own label (the errors-only rule).

**Decision per arm (primary).** **GO** iff fixed − broken **≥ 14** **and** the exact two-sided binomial test of fixed against broken (p = 1/2) is rejected under **Holm over {R1-keyed, R2, R3} at α = 0.05**; STOP otherwise. Each arm is decided on its own.

**Gates (before the answer level; a failed gate = arm incomplete, p = 1 in Holm, STOP).** R3: every request answered and **≥ 80% of the replies parsable** (`tools/strategy_analysis.parse_label`). R1-keyed: every request answered and **≥ 80% of the 3,735 items parsable**. R2: the kernel's scoring sanity checks passed ("42" above "41", as K-direct; "yes" above "no" for "Is 17 + 25 equal to 42?" and "no" above "yes" for "… equal to 41?") and every R2 request scored.

**Descriptive (no decision).** Label accuracy and label-level fixes / breaks (`label_check_analysis.label_measures`) for R3 and R1-keyed; R2's argmax accuracy, binary-decision accuracy and the units with 0, 1 or ≥ 2 labels above 0.5; the **signed net count error per label index** over the 747 units (judged count − gold count; original labels for reference), i.e. one-directional bias; runs whose errors-only answer differs from gold after each arm (32 of 50 with the original labels); fixed / broken by question type.
- **Added at registration (descriptive only; no criterion changed).** Labels are reported as indices g0–g5 of the sorted label set only.
  - **R2, per label index:** recall and false-positive rate of 1[p_c > 0.5] against gold over the 747 units; the mean p_c over the units with gold = c and with gold ≠ c.
  - **R2, per compare_two label pair (A, B)** as the tasks name them: recall_A − recall_B and FPR_A − FPR_B (points), with the number of tasks; the two counts' errors cancel only when both gaps are 0.
  - **R2:** units counted for ≥ 2 labels and units counted for none (every p_c ≤ 0.5); ties of argmax_c p_c (broken by the label order) over all units and over the units asked in argmax / argmin tasks.
  - **R1-keyed:** replies whose numbered lines differ in number from the batch's questions; items not readable (and among them items with no line for their number).
  - **All three arms:** the signed net count error per label index (above), unchanged.

**Self-checks (stop on failure; exit 2, nothing written).** Pinned and unchanged: `tools/sf_prepare.py`, `labelcheck_prepare.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py` and the pilot's session-1 replies (`c1654f04…`); the rebuilt spec and the templates have the sha256 of `tools/sf_units.json`; (a) the answer-level baseline reproduces the recorded errors-only counts (50 runs, 32 differ, per kind); (b) **the pilot's A and E are reproduced** from its replies (fixed / broken 3 / 2 and 4 / 2); (c) gold labels through the label path and gold one-hot vectors through the R2 path both give 32 / 0 (G-all). `--self-check-only` passed on 2026-11-27 (a, b, c).

**Session and cost [Src: `tools/sf_cost.py`].** One Kaggle session on a new private kernel `bnnguynhu/rlm-subcall-formats` (T4 × 2): install, Qwen3-4B, the scoring sanity checks, R2 (ends at most 3,600 s after the start), then R3 and R1-keyed (generated; `CONCURRENCY` 16), saving 300 s before the cap. Estimates from measured times on the same model: overhead 481.7 s (label-check session 1); R2 from K-direct's 0.0841 s per scored candidate; R3 from the pilot's 3.24 ms per completion token and arm A's 351,943 tokens; R1-keyed at 10 tokens per item.

| Part | Point (s) | Upper bound (s) |
|---|---|---|
| overhead | 482 | 482 |
| R2 (8,964 scorings) | 754 | 1,508 (× 2) |
| R3 (3,735 requests) | 1,140 | 3,419 (× 3) |
| R1-keyed (375 requests) | 121 | 363 (× 3) |
| **session** | **2,496 = 0.69 GPU-h** | **5,772 = 1.60 GPU-h** |

Cap **10,800 s (3 h, `--timeout 10800`)**, 1.87 × the upper bound.

**R2 phase end at 3,600 s (a stop rule for sending R2, not a monitoring mark) [doc].** The kernel gives the R2 requests the deadline t0 + 3,600 s (t0 = the session start, install included; `PHASE_END_S["r2"]`). A request not yet started when the deadline has passed is not sent (counted as `skipped_deadline` in env.json); requests in flight finish, and every row already scored is kept in `sf_scores.jsonl`. R3 and R1-keyed then start as planned. A skipped R2 request leaves R2 incomplete: its gate ("every R2 request scored") fails, so R2 is STOP (p = 1 in Holm) and gets no answer-level result; the rows already scored enter only the descriptive lines. The estimate puts R2's end at about 1,236 s (upper bound about 1,990 s). Quota (`kaggle quota`, read-only, 2026-11-27 15:19 UTC): 9.80 of 30 GPU-h used, 20.20 remaining; refresh 2026-11-28 00:00 UTC.

**Tools and inputs (sha256 as registered; the tools' docstrings keep the word DRAFT of their drafting day).**
- `tools/sf_analysis.py` `a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb` (reuses `label_check_analysis.py`: checked_label, answer_level, errors_only_answer, binom_exact, holm, decide, label_measures);
- `kernel_labelcheck/sf_templates.json` `e118faccc24acfbd3a7021bd21253cb65401a588f25c1d38c2a3a1817ff1ef0f` (git-ignored: label names and definitions; never committed);
- `kernel_labelcheck/sf_spec.json` `d7059ab536bdc879f546d09ea348ec4d4078cdb2cf0465cdacd303523581bffb` (git-ignored: dataset text);
- `tools/sf_units.json` `870ed28240964c2b671b45e4098c9b27fa8c3ccfb4c9def79feab2048041923e` (unit ids, the R1 batches as ids, counts, the spec and templates sha256; no text, no labels);
- the built kernel `sf_vllm.py` `a784c8e1f30f2a822eac88cd58182ad332fe48a169d81f266a4df37804624a40` (585,836 bytes; built by `tools/sf_build.py` from the template and the spec; git-ignored);
- `tools/sf_prepare.py` `2eb0ee1812b62abfb2b1bd18b4452aa2310e0cd4abc4a4980101278c34ddd0c3`; `kernel_labelcheck/sf_src.py` `de6171196748e2610fcf882325c0fdf389073b247cb9b7462490a6bd54031422` (from `csc_src.py`, with the Amendment-2 stop of the whole process tree, the GPU-memory checks by nvidia-smi and the infrastructure rule unchanged); `tools/sf_build.py` `84194a3118dab28587c6669d2b4d8d4df733ce57fc9aaeff526bc3a83001b93a` (runner helpers from `5015be1`; checks the constants and the model revision); `tools/sf_cost.py` `683a8a5032807e1deacca535db2e260eb6acc7979cb5bccc122364198423e0aa`;
- `tools/test_sf.py` `6f272fcae3dbad26dda4c242f63216117a643cdb2c2e6e3c2f19420a2105faed`: **13 / 13 pass** (template filling, batches and request list, R1 parsing, R2 probabilities and answer rules against `answer_of`, the R2 answer level, gates, the descriptive measures, the builder, the kernel against a mock server including a failed sanity check, and an end-to-end run with the real units and synthetic session rows in a deleted temporary folder: gold replies give 32 / 0 and GO for each arm with every descriptive line at its gold value; unreadable R3 replies fail R3's gate). `--self-check-only` passed (32 of 50; A 3 / 2; E 4 / 2; gold 32 / 0).

**Command** (from `experiments/rlm-repro/`; once, after the session): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/sf_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --scores outputs/labelcheck/sf/labelcheck/sf_scores.jsonl --replies outputs/labelcheck/sf/labelcheck/replies.jsonl --env outputs/labelcheck/sf/env.json --out outputs/sf_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`.

**Limits.**
- Fixed prompts instead of the root's own: an upper bound for an intervention the root would have to adopt itself.
- The answer level assumes exact aggregation by the root (errors-only upper bound).
- 50 runs from 36 tasks over 2 context windows (runs not independent, binomial p approximate); one model.
- Post hoc motivation: the threshold 14 and the units were fixed after the pilot, G, M1, the checker-strength and the decomposition results were known.
- Prior evidence, in the sources found (no novelty claimed; [docs/method-prior-work.md](method-prior-work.md), "Sub-call formats: prior evidence"; the sources were relayed by the project lead and not read by the agent [Unv]):
  - Yes / no questions can bias a model towards "no" (Braun 2025, arXiv 2509.08480), so the 0.5 threshold may undercount; R2's errors cancel in a comparison only when the two labels' recall and FPR are equal, which a shared template does not ensure.
  - With 7–8B models, label definitions sometimes help and sometimes hurt, and small models rely on label names more than on definitions (Halterman & Keith, arXiv 2407.10747; Mohammadi 2025, arXiv 2509.02452; Mishra 2026, arXiv 2611.09457, not peer reviewed).
  - A one-label-per-numbered-item format loses little accuracy with 7–8B models (Wang, Kodner & Rambow, arXiv 2406.10786), but it has not been tried below 7B.

**Decisions on the open points (project lead, 2026-11-27) [doc].**
1. R2 shows the label list in every prompt: agreed (the list is the same for every label, so the design stays symmetric).
2. R1-keyed uses one batching for all 5 seeds: agreed (consistent with R3; only the sampling differs).
3. Threshold 0.5; argmax / argmin ties go to the label that comes first in the fixed order of the templates: agreed. The order is the order of the label list in the templates (and the spec), recorded only by their sha256.
4. New private kernel `bnnguynhu/rlm-subcall-formats`: agreed.
5. Cap 10,800 s: agreed.

### R1-keyed robustness (offline replay; family "sub-call formats"; one Kaggle session) — REGISTERED 2026-11-29
**Approved by project lead 2026-11-29, commit 47fede3** (one Kaggle push of the session approved with it: kernel `bnnguynhu/rlm-r1keyed-robustness`, `--timeout 3600`).
**Status.** REGISTERED 2026-11-29 (drafted the same day on the project lead's order of 2026-11-29). No reply of P1, P2, P3 or S2 existed at registration. **Disclosure:** S3 sends no request and reuses version 1's replies (see S2 and S3 below), so its descriptive line could be computed from existing files: it was seen once while the end-to-end test ran on the real inputs (2026-11-29): S3 fixed 3, broken 0 of 19 runs whose errors-only answer differs from gold. It is descriptive and enters no decision.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].** In "Sub-call formats" R1-keyed (numbered batches of 10) was GO at net 14 = the threshold (fixed 15, broken 1; [results/subcall-formats.md](../results/subcall-formats.md)) with one fixed batching of the 747 units. Before any root is asked to use the format (a later step with a root, not registered), this session checks whether the result holds when the same units are batched differently. This is a robustness check designed after the result was seen.

**Units and answer level [Src].** As "Sub-call formats": the 747 S1 units (`tools/sf_prepare.py`, unchanged) and the 50 S1 depth-1 runs in rule-resolved tasks with the errors-only answer of `822da80`; FIXED = errors-only answer differed from gold and now equals it, BROKEN = the reverse; **at most 32 runs can be fixed**.

**Arms** (Qwen3-4B-Instruct-2507 at cdbee75; **the R1-keyed format unchanged**: template `r1_template` of the git-ignored `kernel_labelcheck/sf_templates.json` `e118facc…`, `tools/sf_prepare.r1_prompt`, `tools/sf_analysis.parse_r1`, the plurality rule and the original-label rule of `tools/label_check_analysis.checked_label`, all pinned and not edited; seeds 1001–1005; the pilot's A sampling):

| Arm | Units | Batching | Requests |
|---|---|---|---|
| **P1**, **P2**, **P3** | the 747 S1 units | units ordered by sha256(unit id + "\x1f" + partition seed), partition seeds 1, 2, 3 (the original order key is sha256("sub-call formats R1 order" + "\x1f" + unit id)); cut into 74 batches of 10 + 1 of 7; the same batching for every seed; checked: no partition equals the original batching or another partition | 3 × 75 × 5 = **1,125** |
| **S2** (descriptive) | the 1,346 S2 units (Qwen3-4B, four datasets, version 15) | the original procedure, per dataset (one label set per batch): 136 batches | 136 × 5 = 680 |
| **S3** (descriptive) | the 747 S3 units (Qwen3-8B, trec_coarse, versions 22–24) | the original procedure: equal to version 1's 75 batches | **0** (version 1's 375 R1-keyed replies reused; the prompts are identical, checked) |

The session sends 1,805 requests (1,125 + 680).

**Gate per partition (as R1-keyed).** Every request answered and **≥ 80% of the 3,735 items parsable**. A partition that fails its gate gets no answer-level result.

**Decision (both results allowed).** Per partition: fixed, broken, net = fixed − broken, and the exact two-sided binomial test of fixed against broken (p = 1/2; `label_check_analysis.binom_exact`; no Holm). **ROBUST** iff all three partitions pass their gate, **the median of net over P1–P3 is ≥ 14**, and **every partition has p < 0.05 with fixed > broken**; **NOT ROBUST** otherwise (the reason printed). The clause "with fixed > broken" fixes the direction of the two-sided test (a significant excess of broken runs is not robustness). Consequences: ROBUST → a session with a root ("Keyed batches with a root") may be proposed for a push, which needs its own approval; NOT ROBUST → no session with a root is pushed, and the result is reported back.

**Descriptive (no decision; labels as indices g0–g5).** Per partition: fixed / broken; label accuracy and label-level measures (`label_check_analysis.label_measures`); the signed net count error per label index over the 747 units (judged − gold) and the sum of its absolute values; fixed, broken and fixable (errors-only answer differs before) by question group, comparison (compare_two + argmax + argmin) against count_one, and by question type; R1-keyed reply details (numbered lines differing in number from the batch, unreadable items). Over the four batchings (original + P1–P3): the units whose checked label is the same in all four. The original batching's line (version 1) is printed for reference.

**S2 and S3 [Src: `outputs/subcall_repeat_analysis.txt`, section 5].** Both have single-question sub-calls with a gold label in the format of S1 (the same runner; 5,789 and 13,089 such sub-calls, S3 with 1,567 enforced-limit replies skipped as there), so R1-keyed is added on both, **descriptive only**: units, gate figures, label accuracy (original and checked), runs, runs whose errors-only answer differs from gold, fixed, broken, by question type.
- **S2:** 30 rule-resolved tasks; **28 runs** with single-question sub-calls, **9 fixable** (argmax 1 of 3, argmin 0 of 2, compare_two 3 of 14, count_one 4 of 7, most_user_label 1 of 1, two_user 0 of 1). Sent in this session. The template's wording "questions" is kept although not all S2 items are questions.
- **S3:** 36 rule-resolved tasks; **31 runs**, **19 fixable** (argmin 0 of 1, compare_two 3 of 13, count_one 16 of 17). Its units are exactly the 747 S1 units and its original batching equals version 1's batches, so version 1's R1-keyed replies are its replies; the labels come from Qwen3-4B while S3's runs used Qwen3-8B.

**R2 diagnosis (descriptive only; no R2 arm; no dataset text, no label names) [doc].** Before the arms, for the two yes / no sanity prompts of "Sub-call formats" ("Is 17 + 25 equal to 42? …", "… equal to 41? …") and the K-direct sanity prompt ("What is 17 + 25? …") as control: (a) a greedy chat completion (temperature 0, at most 8 tokens, no sampling switches) with the top-10 log-probabilities of the first token, once with token ids and once with token strings; each id also detokenized; (b) the prompt tokens after the chat template (count against the completion's prompt_tokens, and the last 6 ids with their text); (c) the K-direct scoring of the candidates exactly as in "Sub-call formats", with the scored token ids T_c[len(P):] and their text. Results in `env.json` "r2_diag". Failures are recorded and never block the arms.

**Self-checks (stop on failure; exit 2, nothing written).** Pinned and unchanged: `tools/rk_prepare.py`, `sf_analysis.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py` and version 1's replies (`46032c60…`); the rebuilt spec and the templates have the sha256 of `tools/rk_units.json`; (a) the S1 errors-only baseline (50 runs, 32 differ, per kind); (b) **version 1's R1-keyed with the original batching and version 1's replies: fixed / broken 15 / 1, label accuracy 80.6%, signed errors [22, 27, 1, −21, −33, 4]**; (c) the S2 and S3 baselines per question type as recorded; (d) gold labels through the label path fix every differing run and break none (S1, S2, S3). `--self-check-only` passed (2026-11-29).

**Session and cost [Src: `tools/rk_cost.py`, from the measured times of version 1 of `bnnguynhu/rlm-subcall-formats`].** One Kaggle session on a new private kernel `bnnguynhu/rlm-r1keyed-robustness`, GPU as `rlm-subcall-formats` (T4 × 2, `--accelerator NvidiaTeslaT4`): install, Qwen3-4B, the runner's sanity check, the R2 diagnosis, then P1, P2, P3, S2 (generated; `CONCURRENCY` 16), saving 300 s before the cap. The kernel records its own sha256 and size (`env.json` "kernel_file") and the spec's sha256.

| Part | Point (s) | Upper bound (s) |
|---|---|---|
| fixed (version 1's measured start 254.4 s + end 3.7 s) | 258 | 258 |
| R2 diagnosis | 30 | 30 |
| P1, P2, P3 (375 requests each; version 1's R1-keyed 66.7 s per 375 = 0.1779 s per request) | 3 × 67 | 3 × 200 (× 3) |
| S2 (680 requests) | 121 | 363 (× 3) |
| **session** | **609 = 0.17 GPU-h** | **1,251 = 0.35 GPU-h** |

Cap **3,600 s (1 h, `--timeout 3600`)**, 2.88 × the upper bound. Quota (`kaggle quota`, read-only, 2026-11-29 14:33 UTC): 0.00 of 30 GPU-h used; refresh 2026-12-05 00:00 UTC.

**Tools and inputs (sha256 as registered; the tools' docstrings keep the word DRAFT of their drafting day).**
- `tools/rk_prepare.py` `348071680eac17f39082184d4691c63dec31fa331669588140658566203f9108` (reuses `sf_prepare.py` and the construction of `subcall_repeat_analysis.py`);
- `tools/rk_analysis.py` `f11c005aba125e48495503aa574c28aaf69133ddedd700f7cbf36e5d8d8478de`;
- `tools/rk_units.json` `97a7800b9ae55c0a34450ec6195aa14fa27cc1f04b4df862a40c65d5531995ef` (partition seeds, every batch as unit ids, counts, the spec, templates and `sf_units.json` sha256; no text, no labels);
- `kernel_labelcheck/rk_spec.json` `e76c9b602bb3a2d1ed8a4d3a7f2e8ea0b6dad51458d93b295e189433e066d709` (git-ignored: dataset text, label names);
- `kernel_labelcheck/rk_src.py` `516683351c45c0ad9b2e1fbfc7ead8456231f6aeac1b3b7a66711592d0367824` (from `sf_src.py`: the server stop with its whole process tree, the GPU-memory checks, the infrastructure rule, the generation path and the K-direct scoring functions unchanged; R2 removed; diagnosis and kernel-file record added); `tools/rk_build.py` `6d7e82df54f4694f4497abf28543a6b2a3de174695c4eb28410c4a3428131d12` (runner helpers from `5015be1`; checks the constants, the model revision and the metadata); `tools/rk_cost.py` `4bd47db4c82408eaf924b234020d2cc7eeab3c34e67b8b2e03e9fa9f8c724111`;
- the built kernel `rk_vllm.py` `7c68e4279b5604805d15c0bbf957120bc4bd2b701c4c5b4c6b904827f5bec5e6` (1,144,405 bytes; git-ignored);
- `tools/test_rk.py` `a6570eb38d2d350840d00781ebb5abf1406bea89232e9c0af7e1f3f987f1544c`: **12 / 12 pass** (partitions; request list and prompts equal to `sf_prepare.r1_prompt`; item parsing and gate counts; every branch of the decision; question groups and agreement; the builder; the kernel against a mock server: the diagnosis records, the kernel-file hash, the arm order, and the arms still sent when every diagnosis call fails; end to end with the real units and synthetic rows: gold items give 32 / 0 in every partition and ROBUST, an unreadable partition fails its gate, the original labels re-given give NOT ROBUST; refusals).

**Command** (from `experiments/rlm-repro/`; once, after the session): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/rk_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --replies outputs/labelcheck/rk/labelcheck/replies.jsonl --out outputs/rk_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`.

**Limits.**
- As "Sub-call formats": fixed prompts instead of the root's own (an upper bound for an intervention the root would have to adopt itself); the answer level assumes exact aggregation by the root (errors-only upper bound); 50 runs from 36 tasks over 2 context windows (runs not independent, binomial p approximate); one model.
- This is a robustness check designed after the result was seen; the threshold 14 is the original one and the original result sits exactly at it.
- Three partitions sample batch composition only; the seeds, template and sampling are the original ones, so session-to-session variation of the same prompts is not measured.
- S2: the template says "questions" for items that are not all questions; S3: Qwen3-4B labels on Qwen3-8B runs; both descriptive.

**Amendment 1 (2026-11-29; before any reply of P1, P2, P3 or S2 existed) — kernel size [doc].**
**Amendment 1 approved by project lead 2026-11-29, commit d4c88ce** (one Kaggle push of the amended kernel approved with it: `bnnguynhu/rlm-r1keyed-robustness`, `--timeout 3600`).
- **Refused push [obs]:** the approved push of the registered kernel (`7c68e427…`, 1,144,405 bytes) at 2026-11-29 21:37:55 +07 returned "400 Client Error: Bad Request" from SaveKernel; one status check gave 404 (no kernel, no version).
- **Diagnosis [obs]** (no push): (1) the response body cannot be recovered without a new SaveKernel request: the CLI raises on the HTTP status without printing the body, and its verbose mode prints only a new request's response (and that request's authorization header). (2) `kernel-metadata.json` equals the accepted push of `rlm-subcall-formats` version 1 in every field except `id`, `title` and `code_file` (language, kernel type, private, GPU on, TPU off, internet on, machine shape `NvidiaTeslaT4`, no sources); the title slugifies to the id (`rlm-r1keyed-robustness`). (3) The slug never existed (`kernels list --mine`, read-only: not listed; status 404). (4) CLI 2.2.5, the same installation as the accepted push; its push code sends `session_timeout_seconds = int(--timeout)`, so `--timeout 3600` is a valid value. (5) Size: the kernels pushed so far embed about 0.56–0.59 MB of spec; this one is the first above 1 MiB (1,144,405 > 1,048,576 bytes), because the spec stores each S2 prompt five times (once per seed).
- **Hypotheses, by evidence:** (i) the request size (the only material difference from accepted pushes; indirect evidence, no documented limit found); (ii) the cap 3,600 s, used for the first time (no evidence against it; the CLI accepts it); (iii) a transient server error (no evidence). **Cause not established [Unv];** following the project lead's order for that case, the kernel is made smaller and nothing else changes.
- **Change:** only `tools/rk_build.py` (`6d7e82df…` → `f4b3dca3667594dc7dcc0e63ed39b719f19948ece3cbd50565df09936366a764`) and the template `kernel_labelcheck/rk_src.py` (`51668335…` → `57ec36aa6749df79d90ce9ca20c130dbb0da56de01e0564e9d8dfe472aac7c68`): the builder embeds the registered spec in compact form (every distinct prompt once, 361 texts; each request refers to its prompt by index) after checking that it expands back to the registered bytes; the kernel's `load_spec` expands it and stops unless the expansion, serialised as `tools/rk_prepare.spec_bytes`, has the registered sha256 (`SPEC_SHA256` = `e76c9b60…`); `env.json` "spec_sha256" is that check's value. Unchanged: `tools/rk_prepare.py`, the spec, `tools/rk_units.json`, `tools/rk_analysis.py`, the template, parser, rules, gates and criteria, every kernel constant (arms, cap, concurrency, GPU checks, models, sampling, the diagnosis prompts and settings), the metadata, the GPU and `--timeout 3600`.
- **Checks [obs]:** the registered kernel and the new one, loaded side by side: spec sha256 `e76c9b602bb3a2d1ed8a4d3a7f2e8ea0b6dad51458d93b295e189433e066d709` from both (= the spec file and `tools/rk_units.json`); the 1,805 requests in the same order with the same keys, prompts, seeds and sampling (sha256 of the request list `fc1694eb198e86c45bd8e995fd07324810711172a0fb26d565b4b0ab43d2c3c2` in both); all constants equal; only `load_spec` and `bootstrap` differ (plus the new `expand_spec`, `spec_bytes`). New kernel `rk_vllm.py` **`bb823f6c304f0ea849dfef4c96803c04b9acb5979f771a50626a2a3e89128038`, 340,623 bytes**. `tools/test_rk.py` `21ced9588697a9cb5e3e6410ed7b53d54916ea519f8678e57f9a7e2e087cbafc`: **13 / 13 pass** (new B2: distinct prompts once, expansion equal to the registered bytes, refusal of a wrong `SPEC_SHA256` and of a compact form that does not expand back). `tools/rk_analysis.py --self-check-only` passed (15 / 1, 80.6%, signed errors [22, 27, 1, −21, −33, 4]).
- **S2 label sets [obs]:** the four S2 datasets have 2, 2, 2 and 10 labels, none of them among S1's six. Each S2 prompt lists its own dataset's labels, so the S2 line is not comparable with P1–P3 and is not interpreted as evidence about R1-keyed on S1's labels; its 680 registered requests are kept.
- **CLI [obs]:** the `kaggle` on the shell's PATH is the one in the legacy `rlm-repro/.venv` (CLAUDE.md rule 9: not to be used by agents); this session's push, status, quota and list calls used it (the earlier pushes were made from the same PATH; not verified which binary [Unv]). From this amendment on, the agent uses `~/.local/bin/kaggle` (Kaggle CLI 2.2.4); its push code builds the same request fields (2.2.5 only adds a warning for retired accelerators and `--no-run`).

### Cross-partition voting on 131K data (offline replay; family "sub-call formats"; one Kaggle session) — REGISTERED 2026-11-30
**Approved by project lead 2026-11-30, commit ccc82f0** (one Kaggle push of the session approved with it: kernel `bnnguynhu/rlm-voting-131k`, private, `--timeout 10800`).
**Status.**
- **Registration:** REGISTERED 2026-11-30, on the project lead's order and design of 2026-11-30.
- **Replies:** no reply of this session existed at registration. No R1-keyed label of any of its 131K units existed.
- **Disclosure:** the design was chosen after two results were seen:
  - the exploratory voting A on S1 (`43797bf`, post hoc: A20 fixed 16, broken 1, net 15);
  - the descriptive counts of the 131K data (`4b86f5a`: 20 and 18 fixable runs, 4,944 units).

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].**
- On S1, R1-keyed was NOT ROBUST across batchings: median net 13 < 14 ([results/r1keyed-robustness.md](../results/r1keyed-robustness.md)).
- Pooling the replies of the four batchings (A20) gave net 15 there, but that was post hoc on the same 50 runs.
- This session tests A20 on other data: 131K windows, other runs and other units, with the same model.

**Units [Src: `results/r1keyed-robustness.md`, "Descriptive: ceiling and independent data"; `tools/vt_prepare.py`].**
- **Unit:** a (window, question) pair of a single-question sub-call with a gold label.
  - Detection as `tools/label_check_analysis.qb_tasks`.
  - Replies equal to the depth-1 limit text of `tools/rba_build.py` are skipped (1).
- **Run sets:** two sets on the same 40 H-131K tasks (2 windows) at 131,072 tokens:
  - **A131:** Step A-131K, versions 11–12, cut 20,000 characters; 160 depth-1 runs, 67,943 such sub-calls;
  - **RB:** read budget × depth, versions 19–21, the runs at cut 2,000 characters; 160 depth-1 runs, 41,892 such sub-calls. Its 8 reference runs at 20,000 are not part of RB.
- **Count:** **4,944 units**, the same in both sets; each unit is replayed once and serves both sets.
- **Original label:** the parsed label of the unit's first such sub-call in run order (A131's runs first).
- **Label set:** trec_coarse, checked equal to S1's.

**Batchings and requests** (Qwen3-4B-Instruct-2507 at cdbee75; **the R1-keyed format unchanged**: template `r1_template` of the git-ignored `kernel_labelcheck/sf_templates.json` `e118facc…`, `tools/sf_prepare.r1_prompt`, `tools/sf_analysis.parse_r1`, the plurality rule and the original-label rule of `tools/label_check_analysis.checked_label`, all pinned and not edited; seeds 1001–1005; the pilot's A sampling):

| Batching | Procedure | Batches | Requests |
|---|---|---|---|
| **W0** | the original procedure of R1-keyed (`tools/sf_prepare.r1_batches`: order sha256("sub-call formats R1 order" + "\x1f" + unit id)) | 494 × 10 + 1 × 4 = 495 | 495 × 5 = 2,475 |
| **W1**, **W2**, **W3** | the procedure of "R1-keyed robustness" (`tools/rk_prepare.partition`: order sha256(unit id + "\x1f" + seed)), partition seeds 1, 2, 3 | 495 each | 2,475 each |

- **Requests:** **9,900** in total, sent W0, W1, W2, W3; within a batching repetition-major.
- **Distinct batchings:** checked that no two of the four are equal.
- **Procedures reproduced:** on S1's 747 unit ids, the procedures give exactly the registered R1-keyed batches (`tools/sf_units.json`) and P1–P3 (`tools/rk_units.json`). This is covered by test T1.

**Primary arm A20.**
- **Label of a unit:** the unique plurality of its 20 parsable replies (W0–W3 × 5 seeds).
- **Fallback:** on a tie, or when no reply is readable, the unit keeps its original label.
- **In a run:** a unit with a plurality replaces the run's label (`tools/label_check_analysis.answer_level`).

**Answer level [Src].**
- **Answer:** the errors-only answer of `822da80`, on the rule-resolved tasks: 37 of the 40; the 2 tasks whose gold answer is not reproduced by the rule are excluded.
- **FIXED / BROKEN:** as in "Sub-call formats".
- **Fixable runs:**
  - **A131:** **20** (comparison = compare_two + argmax + argmin 13, count_one 7) of 42 runs with single-question sub-calls;
  - **RB:** 18 (14, 4) of 45.

**Gate per batching (as R1-keyed).** Every request is answered and **≥ 80% of the 24,720 items are parsable**. A failed gate gives STOP.

**Decision (both results allowed; A131 primary).**
- **GO iff** all of:
  - all four gates pass;
  - A20 on A131 has **fixed − broken ≥ 9**: S1's share 14 / 32 times A131's 20 fixable runs is 8.75, rounded up;
  - the **exact two-sided binomial p < 0.05** (fixed against broken, p = 1/2, `label_check_analysis.binom_exact`);
  - **fixed > broken**.
- **STOP otherwise**, with the reason printed.
- **Consequences:**
  - GO allows the project lead to propose a next step; a session with a root needs its own registration and approval.
  - STOP: no step with a root is proposed on this format, and the result is reported back.

**Descriptive (no decision; labels as indices g0–g5).**
- **RB:** the same rule (18 fixable runs).
- **Each batching alone:** W0–W3, on A131 and RB.
- **By question group and type:** fixed, broken and fixable for comparison against count_one, and per question type.
- **Label accuracy:** original, each batching and A20.
- **Signed errors:** the signed net count error per label index over the 4,944 units, and its absolute sum.
- **Agreement:** the units whose checked label is the same under all four batchings.
- **Overlap with S1:** label accuracy (original and A20) on the units whose question text equals one of S1's 747 units, and on the others.
- **Reply details:** numbered lines differing in number, and unreadable items.

**Self-checks** (stop on failure; exit 2, nothing written). The pinned files are unchanged. The rebuilt request list and kernel input have the sha256 of `tools/vt_units.json`.
- **(a) S1 with the recorded replies** (version 1 of "Sub-call formats" and of "R1-keyed robustness"):
  - each batching alone: original 15 / 1, P1 10 / 3, P2 16 / 2, P3 15 / 2;
  - A20: 16 / 1.
- **(b) the 131K errors-only baseline:** A131 20 fixable (13 / 7), RB 18 (14 / 4).
- **(c) gold labels:** passed through the label path, they fix every differing run and break none (A131, RB).

`--self-check-only` passed (2026-11-30).

**Session and cost [Src: `tools/vt_cost.py`, from the measured times of version 1 of `bnnguynhu/rlm-r1keyed-robustness`].**
- **Kernel:** one Kaggle session on a new private kernel `bnnguynhu/rlm-voting-131k`, GPU as `rlm-r1keyed-robustness` (T4 × 2, `--accelerator NvidiaTeslaT4`).
  - Server settings as there: `--max-model-len` 32,768 and `CONCURRENCY` 16.
  - Steps: install, Qwen3-4B, the runner's sanity check, then W0, W1, W2, W3, saving 300 s before the cap.
  - The R2 diagnosis is removed (R2 closed 2026-11-30).
- **Rebuild check:** the kernel stores every unit's question once and the four batchings as indices, and rebuilds the prompts from the template. It stops unless the rebuilt request list has the registered sha256. It records its own sha256 and size (`env.json` "kernel_file") and that sha256.

| Part | Point (s) | Upper bound (s) |
|---|---|---|
| fixed (rk version 1: start 252.4 s − R2 diagnosis 1.6 s + end 3.8 s) | 255 | 255 |
| W0–W3 (9,900 requests; rk version 1's P1–P3: 200.8 s for 1,125 requests = 0.1785 s per request) | 1,767 | 5,301 (× 3) |
| **session** | **2,022 = 0.56 GPU-h** | **5,556 = 1.54 GPU-h** |

- **Cap:** **10,800 s (3 h, `--timeout 10800`)**, 1.94 × the upper bound. If requests are skipped at the cap, a gate fails and the result is STOP.
- **Quota** (`kaggle quota`, read-only, 2026-11-30 04:06 UTC): 0.17 of 30 GPU-h used; refresh 2026-12-05 00:00 UTC.

**Tools and inputs (sha256 as registered).**
- `tools/vt_prepare.py` `8c64bdafd68c6c672e942386d226e9b4405740a884b1e2be2c1396b16a7bea58`. It reuses `sf_prepare.py`, `rk_prepare.py` and the construction of `label_check_analysis.qb_tasks`, all pinned.
- `tools/vt_analysis.py` `cb64bab37bea239f0e7eb9c5c396bffc10eff28a7e4bb38c11a91bbd0ae37e7d`.
- `tools/vt_units.json` `d0ddc9c8cd1f7a862674015270f71d2caecee465dbc5ad2241ffb8d98262437f`. It holds unit ids, the four batchings as unit ids, counts, and the sha256 of the request list, the kernel input, the templates and `sf_units.json`. It holds no text and no labels.
- **Request list** `kernel_labelcheck/vt_spec.json` (git-ignored: dataset text, label names): **`48dd4bb9ec5c6a0969163c52862a3769888c94180350b8721cd53cff4515f4ef`**. It covers the 9,900 requests: order, keys, units, prompts, seeds and sampling.
- **Kernel input** `kernel_labelcheck/vt_kinput.json` (git-ignored) `c6bbc30a124efa996cd1f5e206698ffeb8a8835b9dedc26e86db3b40991ca358`.
- **Kernel template** `kernel_labelcheck/vt_src.py` `2c91ac20aef5cf47aa4861adc6200be176120c2fcdca0f3b51ad3de298192180`.
  - Derived from `rk_src.py`. The server stop with its whole process tree, the GPU-memory checks, the infrastructure rule and the generation path are unchanged.
  - The R2 diagnosis and scoring are removed, and the requests are rebuilt in the kernel.
- `tools/vt_build.py` `7184732796e3fbac7842de74610c97697cf5f38b824539bc8b1a825d9bdf8086`. It copies the runner helpers from `5015be1`, plus `fill` and `r1_prompt` from `tools/sf_prepare.py`. It checks the constants, the model revision, a size below 1 MiB, the kernel's own rebuild against the request-list bytes, and the metadata.
- `tools/vt_cost.py` `b030c3391998076e0bc820f2be2c25422563f25963a2310c97b0cf686bb87e16`.
- **Built kernel** `vt_vllm.py` (git-ignored) **`131bc9eed3d19d9111067d8466feebe851d244cf28c340b4149f3ec650f4fde0`, 292,774 bytes**; two builds are byte-identical.
- `tools/test_vt.py` `884bd84f4cdd0b4ed48f4c609d074c1202f4b20c12c1a9cb7439d151b9239a44`: **10 / 10 pass**.
  - T1: the batchings, including the registered S1 batches reproduced.
  - T2: the requests.
  - T3: builder and kernel. The exact rebuild is checked, and refusals of a wrong template, request list, kernel input, rebuild, size or `SPEC_SHA256`.
  - T4: the kernel against a mock server, sending W0–W3 in order.
  - T5: every branch of the decision. T6: voting.
  - E1–E4: end to end with the real units and synthetic rows. Gold items give 20 / 0 and GO; an unreadable W2 fails its gate; the original labels give STOP; refusals.

**Command** (from `experiments/rlm-repro/`; once, after the session): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/vt_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --replies outputs/labelcheck/vt/labelcheck/replies.jsonl --out outputs/vt_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`.

**Limits.**
- **Designed after the result:** the design was chosen after the exploratory A on S1 was seen (post hoc there). The threshold 9 is S1's share scaled to 20 fixable runs.
- **Not fully independent:** 606 of S1's 694 distinct question texts recur among the 3,384 distinct question texts of the 131K units, so the labels are not fully independent of S1's. Accuracy on the overlapping and the other units is reported apart.
- **Another setting:**
  - 131,072 tokens and `--max-model-len` 65,536 in the source runs, against 32,768 in S1;
  - Step A-131K over two sessions;
  - read budget with a 2,000-character cut, a 5,400 s depth-1 limit and a failed determinism sample.
- **Offline upper bound:** fixed prompts instead of the root's own; the answer level assumes exact aggregation by the root; runs not independent and the binomial p approximate; one model.
- **Ceiling** (`4b86f5a`, descriptive): fixing every fixable comparison run of version 26 would add about 6–9 points of fully correct runs over 160 runs, below the task-level MDE of about 13 points. A GO here therefore does not imply a detectable end-to-end effect.

### Full-coverage replay for answer-driven sub-calls (data collection; family "sub-call formats"; one Kaggle session) — REGISTERED 2026-11-30
**Approved by project lead 2026-11-30, commit ddbd1df** (one Kaggle push of the session approved with it: kernel `bnnguynhu/rlm-fullcover-replay`, private, `--timeout 14400`).
**Status.**
- **Registration:** REGISTERED 2026-11-30, on the project lead's order and design of 2026-11-30.
- **Kind:** a data-collection session with **no decision rule**.
- **Replies:** no reply of this session existed at registration.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].**
- **Mentor's direction (2026-11-30, relayed by the project lead):** set the goal directly as what the root needs from its sub-calls to answer correctly with as few sub-calls as possible.
- **What blocks a task-level simulation:** a simulation of such policies needs a label for every line of a task's window. The existing R1-keyed replies cover only the units the roots had asked.
  - S1: 29 of 776 lines lack a reply.
  - 131K: 231 of 6,364 lines lack a reply, that is 131 of 5,075 distinct questions.
  - Source: the read-only check of 2026-11-30, `experiments/rlm-repro/LOG.md`.
- **Choice:** the project lead decided not to use gold labels for the missing lines and not to replay only those lines. This session replays every distinct question of both sets with one procedure.

**Units [Src: `tools/fc_prepare.py`].**
- **Unit:** every distinct (window, question) pair of the labelled context lines (`tools/subcall_repeat_analysis.parse_lines`), with id `tools/labelcheck_prepare.unit_id`. Every line maps to the unit of its (window, question).

| Set | Windows | Lines | Units | Earlier units included | Batches per batching | Requests |
|---|---|---|---|---|---|---|
| **S1** (16K, Step A's 40 tasks) | 2 | 776 | **776** | the 747 of "Sub-call formats", same question text | 78 (77 × 10 + 6) | 4 × 78 × 5 = **1,560** |
| **K131** (131,072 tokens, the 40 H-131K tasks) | 2 | 6,364 | **5,075** | the 4,944 of "Cross-partition voting on 131K data", same question text | 508 (507 × 10 + 5) | 4 × 508 × 5 = **10,160** |

**Format (the R1-keyed format UNCHANGED, pinned):**
- template `r1_template` of the git-ignored `kernel_labelcheck/sf_templates.json` `e118facc…`;
- `tools/sf_prepare.r1_prompt` (`tools/sf_prepare.py` `2eb0ee18…`) and `tools/sf_analysis.parse_r1` (`tools/sf_analysis.py` `a6a0a172…`);
- Qwen3-4B-Instruct-2507 at cdbee75; the pilot's A sampling; seeds 1001–1005.

**Batchings and requests.**
- **Per set, four batchings of 10**, as "Cross-partition voting on 131K data" (`tools/vt_prepare.batchings`):
  - **W0:** the original R1-keyed procedure (`tools/sf_prepare.r1_batches`);
  - **W1, W2, W3:** the procedure of "R1-keyed robustness" (`tools/rk_prepare.partition`), partition seeds 1, 2, 3.
- **Arms and order:** S1_W0..S1_W3, then K131_W0..K131_W3; within an arm repetition-major.
- **Total:** **11,720 requests**.

**Gate (data usability only; no decision).** Per arm, every request is answered and **≥ 80% of the items are parsable**.

**Data split (registered now).**
- **S1 replies:** used for the EXPLORATORY simulation of answer-driven sub-call policies (choosing a policy).
- **K131 replies: SEALED** for a later confirmatory step. Until a confirmatory pre-registration is committed, only `tools/fc_gate.py` reads them, and it computes only gates and counts:
  - rows, answered requests, errors, attempts, finish reasons;
  - items and parsable items, the parse rate;
  - replies with a differing number of lines, and unreadable items.
- **Not computed for K131 before then:** no plurality label, no accuracy, no label distribution and no policy.

**Self-checks** (`tools/fc_prepare.py`; stop on failure, nothing written):
- the pinned files, and the templates' sha256 as R1-keyed;
- the label set of every window's shard equals S1's;
- every unit occurs exactly once in each batching of its set, and the four batchings are different;
- every line of the 4 windows maps to a unit of the list;
- the earlier 747 and 4,944 units are among the units with the same question text.

**Session and cost [Src: `tools/fc_cost.py`, from the measured times of version 1 of `bnnguynhu/rlm-voting-131k`].**
- **Kernel:** one Kaggle session on a new private kernel `bnnguynhu/rlm-fullcover-replay`, GPU and vLLM as `rlm-voting-131k` (T4 × 2, `--accelerator NvidiaTeslaT4`, `--max-model-len` 32,768, `CONCURRENCY` 16).
  - Steps: install, Qwen3-4B, the runner's sanity check, then the 8 arms, saving 300 s before the cap.
- **Rebuild check:** the kernel stores every unit's question once and the arms' batches as indices, and rebuilds the prompts from the template. It stops unless the rebuilt request list has the registered sha256. It records its own sha256 and size (`env.json` "kernel_file") and that sha256.

| Part | Point (s) | Upper bound (s) |
|---|---|---|
| fixed (vt version 1: start 242.8 s + end 3.2 s) | 246 | 246 |
| 8 arms (11,720 requests; vt version 1: 1,745.1 s for 9,900 requests = 0.1763 s per request) | 2,066 | 6,198 (× 3) |
| **session** | **2,312 = 0.64 GPU-h** | **6,444 = 1.79 GPU-h** |

- **Cap:** **14,400 s (4 h, `--timeout 14400`)**, 2.23 × the upper bound.
- **Quota** (`kaggle quota`, read-only, 2026-11-30 05:16 UTC): 0.72 of 30 GPU-h used; refresh 2026-12-05 00:00 UTC.

**Tools and inputs (sha256 as registered).**
- `tools/fc_prepare.py` `5b1eee9fbbf92f7e26b4816c7245e331812431be6d67dd1eec4748d41cc4ef0d`.
- `tools/fc_gate.py` `a4f01b939a859f9c4b8efe6d85dba359b7a51dcfaec08742c977595e62756e56`: gates and counts only; the seal.
- `tools/fc_units.json` `5ff155739e7faa42cb5593c7bf04c836f36d4a4c7d73b2e8b94fe2625af28087`. Per set it holds the window ids, the unit ids, the line → unit map in line order, the batchings as unit ids and the counts. It also holds the sha256 of the request list, the kernel input, the templates and the reused records. It holds no text and no labels.
- **Request list** `kernel_labelcheck/fc_spec.json` (git-ignored: dataset text, label names): **`832cdd4c9b4b80dfe745045de55a4df9ee69ef9a6fa140c807b4711598c04cf4`**. It covers the 11,720 requests: order, keys, units, prompts, seeds and sampling.
- **Kernel input** `kernel_labelcheck/fc_kinput.json` (git-ignored) `7c6694589841ccba6f411a2466a9f820e400c9ee453e22be521115056e84ed86`.
- **Kernel template** `kernel_labelcheck/fc_src.py` `dd8ae2dcb7674f26f9bdf07e2ce191de09d0c0cbb802b20822a02fcfbb5ce2a5`. It is derived from `vt_src.py`; only the arms and the rebuild over arms change, and the generation path is unchanged.
- `tools/fc_build.py` `ad02d7f23c52eb4a6a0b0d564715f824e26931497c1b6839299e3b7cb067e4b6`. Its checks are as `tools/vt_build.py`: a size below 1 MiB and the kernel's own rebuild against the request-list bytes.
- `tools/fc_cost.py` `8f5891080d9758ee25caf09d5c258d26bdd15813a44abf945fd18197dc709dd3`.
- **Built kernel** `fc_vllm.py` (git-ignored) **`a0aab8abce6f21bd30404ec9d7ef8742d4a737ce9c76d5c3068107e6f305221b`, 339,832 bytes**; two builds are byte-identical.
- `tools/test_fc.py` `75ed7b7e71a0673c79f8ec53fef9c09e8d9245d6ad332d8dde45b50ea5a2a9a2`: **7 / 7 pass**.
  - T1: units and the line map, with refusals.
  - T2: requests and the kernel input.
  - T3: builder and kernel. The exact rebuild is checked, and refusals of a wrong template, request list, kernel input, rebuild, size or `SPEC_SHA256`.
  - T4: the kernel against a mock server, sending the 8 arms in order.
  - T5: gate counts.
  - E1: the real inputs (counts, the line map, batchings, sha256, the earlier units).
  - E2: `fc_gate.py` on synthetic rows: gates pass, one fails, no label name in the output, refusals.

**Command** (from `experiments/rlm-repro/`; once, after the session): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/fc_gate.py --shards '../../../rlm-cache/shards19/data/*.parquet' --replies outputs/labelcheck/fc/labelcheck/replies.jsonl --out outputs/fc_gate.txt`, with stdout, stderr and exit code kept in `outputs/`.

**Limits.**
- **Fixed prompts:** the same fixed prompts as R1-keyed, instead of the root's own.
- **Batch context:** each item is labelled in a batch of 10 from one batching, a context different from the real runs of the root (which sent single questions or its own chunks).
- **The data serve a later step:** this session decides nothing. The exploratory S1 simulation and any confirmatory step on K131 need their own plans, and the confirmatory one needs its own pre-registration.
- **Same questions recur:** in K131 many questions recur (6,364 lines, 5,075 distinct questions), and 606 of S1's 694 distinct question texts recur in the K131 windows.

### Answer-driven sub-calls: confirmation on K131 (offline simulation on sealed replies; family "answer-driven sub-calls"; 0 GPU-h) — REGISTERED 2026-12-02
**Approved by project lead 2026-12-02, commit 38d6794** (offline, 0 GPU-h; the analysis runs once after this approval is pushed).
**Status.**
- **Registration:** REGISTERED 2026-12-02, on the project lead's order and design of 2026-12-02.
- **Sealed data:** no K131 reply of the full-coverage replay has been parsed beyond `tools/fc_gate.py` (gates and counts; every K131 gate passed, `outputs/fc_gate.txt`). The analysis runs once, after this section and its approval are committed and pushed.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].**
- **Direction:** the mentor's direction of 2026-11-30 (what the root needs from its sub-calls to answer correctly with the fewest sub-calls).
- **S1 exploration** (post hoc, [results/answer-driven-subcalls-exploration.md](../results/answer-driven-subcalls-exploration.md)), comparison tasks:
  - P0 (every distinct question once) was correct in 75.0% of cases.
  - P2 with α = 0.1 and n0 = 50 was correct in 74.5% at 0.556 of B-all's asks.
- **Parameters chosen post hoc:** **the primary parameters were chosen post hoc from the S1 grid.** This section tests them on the sealed K131 replies.

**Data and simulator [Src].**
- **Replies:** the K131 replies of `bnnguynhu/rlm-fullcover-replay` version 1 (`ddbd1df`, approved `7cce339`; every K131 gate passed).
  - Only rows whose raw line starts with the K131 key are parsed; S1 rows are skipped as raw text.
  - Items are read with `tools/sf_analysis.parse_r1`, as R1-keyed.
- **Simulator:** `tools/ads_sim.py` **sha256 `ce3ca269a26246945a74f694f7c40b79f6c35a32f72df81f1f1fed9ae7c64cf8`, unchanged**, committed in `6978423` before any real reply. It brings:
  - its reply order: the first ask is W0 with seed 1001, the re-asks follow a fixed order;
  - its 200 random orders per task, seeded by the string salt in the code;
  - its policies and grids.
- **Units and tasks:**
  - 5,075 units on 6,364 lines in 2 windows; every line maps to its unit.
  - Rule-resolved tasks: **25 comparison** (compare_two 21, argmax 3, argmin 3) and **12 count_one**. 1 label-independent task is excluded, and 2 tasks whose gold answer the rule does not reproduce.
  - A task uses every in-scope line of its window. Repeated questions occur in K131, so P0 merges them (B-all does not).

**Primary test (comparison tasks): P2 (α = 0.1, n0 = 50) against P0.**
- **Per task t:**
  - c_P(t) = the correct share over the 200 orders; for P0 it is 0 or 1, since P0 has no order.
  - a_P(t) = the mean asks.
- **Measures:**
  - cost ratio R = Σ_t a_P2(t) / Σ_t a_P0(t);
  - Δ = the mean over tasks of 100 × (c_P2(t) − c_P0(t)), in points;
  - L = the lower bound of a 95% paired bootstrap over tasks: B = 10,000 resamples of the 25 tasks with replacement, `random.Random(20261202)`, each giving the mean of the resampled task differences. L is the value at 0-based index ⌊0.025 × B⌋ = 250 of the sorted means.
- **GO iff all three hold:**
  - (1) **R ≤ 0.70**;
  - (2) **Δ ≥ −2.0 points**;
  - (3) **L ≥ −5.0 points**.
- **Otherwise STOP**, with the failing conditions printed.

**Descriptive (no decision).**
- **Policies:** B-all, P0, P1, the whole P2 grid (α 0.2, 0.1, 0.05, 0.01 × n0 20, 50), P3 (k 2, 4) and P4, by group (comparison, count_one): correct %, mean asks and calls, asks relative to B-all.
- **Merging repeated questions:** P0 against B-all, in asks and correct %.
- **Early stops of P2 / P4 against P0 on the same order:** answers after an early stop, answers differing from P0, wrong where P0 is right, right where P0 is wrong.
- **Gold replies (ceiling):** for the exact policies B-all, P0 and P3, which must be 100%.
- **The current root at 131K, NOT the same measure:** Step A-131K's depth-1 runs (cut 20,000) on the same tasks, by group: fully correct share (score 1.0 of the whole run) and the median number of completed sub-calls per run.

**Self-checks** (stop on failure; exit 2, nothing written):
- the pinned files, including the gate output `outputs/fc_gate.txt` `3066240b…`, which must say that every K131 gate passed;
- every K131 request has a row;
- every line maps to a unit with 20 replies;
- 25 comparison and 12 count_one tasks;
- P1 gives P0's answer on every task and order;
- gold replies give the gold answer under B-all, P0 and P3 on every task;
- the output scan finds no label name and no question.

**Tools (sha256 as registered).**
- `tools/ads_k131_confirm.py` `e33f663d6e80fbac909efa32892fb165b56d622703a28a812f5060766a22859b`. It builds each task's rows with ads_sim's policy functions exactly as `ads_sim.simulate` does, so that P2 runs once per order and parameter, and it uses 14 worker processes.
- `tools/test_ads_k131.py` `ba9bf9c48e2b1c5a8260bb7b3aeaeca295c410455f7aa54d45197fb7a132257a`: **5 / 5 pass** on synthetic data:
  - the decision at and beyond each boundary;
  - the bootstrap (reproducible, B and index as registered);
  - equality of the per-task rows with `ads_sim.simulate` for every policy;
  - the primary measures;
  - the row reader, which skips the other set's lines unparsed and refuses unknown or duplicate keys.
- `tools/test_ads_sim.py` 8 / 8 pass.

**Command** (from `experiments/rlm-repro/`; once, after this section and its approval are pushed): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ads_k131_confirm.py --shards '../../../rlm-cache/shards19/data/*.parquet' --replies outputs/labelcheck/fc/labelcheck/replies.jsonl --out outputs/ads_k131_confirm.txt`, with stdout, stderr and exit code kept in `outputs/`. A crash before any output allows one re-run, recorded as a deviation. No code, threshold or rule changes after the result is seen.

**Limits.**
- **Offline:** prompts fixed by us (R1-keyed, batches of 10), not the root's own. The answer assumes exact aggregation of the labels by code.
- **Parameters from S1:** the P2 parameters were chosen post hoc from the S1 grid. S1 and K131 share many question texts (606 of S1's 694), so they are not fully independent.
- **Root behaviour untested:** whether a root would follow such a policy is not tested.
- **Not the same measure as fully correct:** the measure is the answer from line labels, not the fully correct score of a run.
- **P3 is one-sided by design:** it re-asks only questions already labelled with an answer-relevant label, so wrong labels outside that set are not re-asked.
- **Two windows:** the K131 tasks share 2 windows, so the bootstrap over tasks ignores this and may be too narrow.

### Keyed batches with a root (family "keyed batches"; two Kaggle sessions) — REGISTERED 2026-12-02
**Approved by project lead 2026-12-02, commit 9955c6b**, with ONE Kaggle push: session **kb-1** (kernel `bnnguynhu/rlm-feasibility`, private, `--timeout 41400`). Session kb-2 needs its own approval.
**Status.**
- **Registration:** REGISTERED 2026-12-02. It was drafted on 2026-11-28 and revised on 2026-11-29 and 2026-12-02 on the project lead's orders: arms d1 and K in the same sessions, arm C removed, the priority sentence added to K.
- **Runs:** no run of this experiment existed at registration.
- **Push condition:** each session needs its own approval by the project lead.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].**
- **Offline results:**
  - The offline replay "Sub-call formats" found numbered batches of 10 (R1-keyed) at net 14 of 50 runs; that is an upper bound with fixed prompts and no root.
  - The answer-driven simulations asked every distinct question once and counted with code. On the comparison tasks they answered correctly in **75.0%** of S1 cases ([results/answer-driven-subcalls-exploration.md](../results/answer-driven-subcalls-exploration.md), post hoc) and **76.0%** of K131 cases ([results/answer-driven-subcalls-k131.md](../results/answer-driven-subcalls-k131.md)).
  - The current root's depth-1 runs on the same comparison tasks were fully correct in **49.0%** (version 26) and **51.0%** (Step A-131K).
  - The measures differ: the simulation scores the answer from line labels, while fully correct scores a whole run. The simulation is an upper bound, since it assumes perfect aggregation and that the root follows the method fully.
- **The question:** whether a root told to work this way (numbered batches of 10 over every line, labels parsed and counted in code) answers more comparison questions correctly than the root with the library prompt alone.

**Setting [Src].**
- **As version 26's fallback session `cb-full-d1`:** Qwen3-4B-Instruct-2507 at cdbee75, the 40 option-H tasks × seeds 1–4, trec_coarse 16K (2 windows), depth 1 with sub-calls served, a 20,000-character cut, 12 turns, a 900 s task timeout, the same vLLM lock and runner.
- **Runner:** version 26's runner (rebuilt by `tools/cb_build.py`, sha256 `00ce2b9d…`, checked at build time) plus the edits K1–K5 of `tools/kb_build.py`. Arm K is added at depth 1; nothing of arm "lib" changes.

**Arms.**
- **d1:** arm "lib" at depth 1 with version 26's prompt (5,357 characters).
  - It is **re-run in the same session**, with version 26's run ids.
  - Version 26's own d1 runs are only a reference: they are not exactly reproducible across sessions (152 of 160 equal to Step A).
- **K:** the same prompt, byte for byte, then "\n\n" and the guidance (**613 characters**; sha256 `22d71ad5506e8c6cb37c6e0ebaed334f124dec703a5eea9b2546132450210efa`; no label names; committed in full in `tools/kb_build.py`):
  > "When the answer depends on the labels of many lines of the context, do not label the lines yourself and do not ask a sub-LLM to count. Send the lines to `llm_query_batched` in numbered batches of 10: each prompt lists 10 items, numbered 1 to 10, and asks for exactly one label per item, one line each, in the form `<number>: <label>`, and nothing else. Parse the labels from the replies with code, keep one label per line, and compute every count or comparison yourself in the REPL from those labels. For this labelling, these small numbered prompts replace the advice above to pack each prompt close to capacity."
- **Final K prompt:** **5,972 characters, sha256 `19f63b5bfceaabc12aedf4d6984493c11151a84def439e961b1e480f2f3b75dc`**. At run time the prompt must start with the installed library's depth-1 prompt and have the registered sha256, else the run aborts.
- **Interleaving:** d1 and K are interleaved in every (task, seed), d1 first; the worker's order is task, seed, arm.
- **Conflict check (2026-12-02, read-only) [Src: `third_party/rlm/rlm/utils/prompts.py` at d04208a]:**
  - The d1 prompt advises packing every sub-call prompt close to a capacity of about 100K characters: characters [4113:4235] ("Pack each prompt close to that capacity …") and [4356:4619] ("fat-prompt small batches are correct"; "full-capacity prompts").
  - A 10-item R1-keyed prompt of S1 is about 0.8K characters (median 814 of 77 prompts).
  - On the project lead's decision of 2026-12-02 the last sentence of K gives this guidance priority for per-line labelling. The d1 part is unchanged.

**Tests.**
- **Per task:** fully correct summed over the 4 seeds; exact two-sided sign-flip test with the task as the unit (`tools/stepa_analysis.compare`).
- **Intention to treat:** **the tests use EVERY run of each arm**, including runs that do not follow the format or make no sub-call. Results for the runs that follow the format are descriptive only (selected after assignment, so they may be biased).
- **Primary:** **K − d1 on the comparison tasks** (compare_two + argmax + argmin: 21 + 1 + 2 = **24 tasks × 4 seeds**).
- **Secondary:** **K − d1 on all 40 tasks**.
- **Holm over the two** at α = 0.05; the mean score is reported, not tested.
- **Decision:**
  - **GO** iff the primary test is rejected under Holm with K above d1.
  - **STOP** otherwise: not rejected ("no difference ≥ the MDE", not "no effect"), or rejected with K below d1.
  - Readings per test: increase / decrease / not detected.
- **Data rule:** a task enters a test only with all 4 seeds of both arms (status other than skipped); excluded tasks are listed.
- **MDE [Src: `tools/kb_mde.py`, the model of `tools/power_mde.py`, unchanged, depth-0 noise, 2,000 simulations, exact paired sign-flip, 80% power]:**
  - **about 18.3 points at 24 tasks × 4 seeds** (Monte Carlo SE 0.2; exact sign test 19.9);
  - 12.7 at 40 × 4. This is the cross-check against the recorded 13.0 ([results/power-mde-16k.md](../results/power-mde-16k.md)); the difference is Monte Carlo error from a fresh random stream.
  - **Comparison with the expected effect [Hyp]:** the ceiling estimate for the comparison runs is about 6–9 points over 160 runs ([results/r1keyed-robustness.md](../results/r1keyed-robustness.md), "Descriptive: ceiling and independent data").

**Secondary measures (cost; no test).** Per arm: completed sub-calls per run, and sub-call tokens per run (input + output of every completed sub-call, from the trajectories' usage summaries). The root and its sub-calls use the same model, so the run-level usage does not separate them. Reported as distribution (median, p10, p90, max).

**Descriptive (no decision).**
- **Per arm:**
  - runs that follow the format: ≥ 1 numbered batch, that is, a completed sub-call whose prompt holds ≥ 2 item lines of context questions, ≥ 2 of them numbered;
  - numbered batches per run and their sizes;
  - runs without a completed sub-call;
  - runs per strategy (`tools/decomposition_analysis.strategy`);
  - single-question and aligned line-label accuracy; signed net count errors;
  - fully correct by question type; process measures.
- **Across arms:**
  - K − d1 on the 12 count_one tasks (sign-flip, no Holm);
  - version 26's d1 on the same tasks, as a reference from another session.

**Self-checks (stop on failure; exit 2, nothing written).**
- **Pinned and unchanged:** `stepa_analysis.py`, `label_check_analysis.py`, `decomposition_analysis.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py`, `kernel/run_rlm.py`, `tools/kb_build.py`.
- **Version 26 reproduced:**
  - d1 fully correct 38.1 points, per seed 15 / 15 / 12 / 19;
  - T1 = d1 − L0 0.0 points, 12 / 13 / 15, p = 1.000000;
  - 51 per-question runs; 10,461 single-question sub-calls with accuracy 72.1%.
- **Halves:** recomputed from the shard, they equal `KB_HALVES`.
- **Result:** `--self-check-only` passed (2026-12-02).

**Sessions and cost [Src: `tools/kb_cost.py`, from version 26].**
- **Halves:** the 40 tasks are split into two halves of 20 by `tools/kb_build.kb_halves`: question types in sorted order, within a type the tasks by sha256("keyed batches halves" + "\x1f" + task id), alternating.
- **Sessions:** each session runs d1 and K on its half: 20 tasks × seeds 1–4 × 2 arms = 160 runs.
  - Kernel `bnnguynhu/rlm-feasibility` (private; GPU T4; `--timeout 41400`).
  - **`kb-1`** (output `kb/`): runner `run_rlm.py` **`0bccc2b7666fdffcd880b670c9767556d603a234cbfe9f52a38b8ec114dd31cc`, 137,688 bytes**.
  - **`kb-2`** (output `kb2/`): **`57175e5d8ec00af84be6b180f07502ee579e77ef1e422a0991223e367ff8b1e9`, 137,688 bytes**.
  - Both are below 1 MiB, and two builds of each are byte-identical.

| Question type | kb-1 | kb-2 |
|---|---|---|
| argmax | 1 | 0 |
| argmin | 1 | 1 |
| compare_two | 10 | 11 |
| count_one | 6 | 6 |
| label_independent | 2 | 2 |
| **tasks** | **20** | **20** |

- **Cost per session:**
  - overhead 249 s (version 26's start);
  - then per task 4 seeds × (the mean wall time of the task's version-26 d1 runs, for d1 + the mean wall time of its delegating version-26 d1 runs, for K);
  - the 5 tasks with no delegating run get 115.1 s for K;
  - upper bound = 2 × the run part.

| Session | Point | Upper bound | Cap (`--timeout`) |
|---|---|---|---|
| kb-1 | 16,382 s = **4.55 GPU-h** | 32,515 s = **9.03 GPU-h** | 41,400 s = 11.5 h (1.27 × the upper bound) |
| kb-2 | 15,958 s = **4.43 GPU-h** | 31,668 s = **8.80 GPU-h** | 41,400 s = 11.5 h (1.31 × the upper bound) |

- **Both sessions:** point 8.98 GPU-h, upper bound 17.83, caps 23.00. Every upper bound and both caps are below Kaggle's 12-hour limit.
- **Quota** (`kaggle quota`, read-only, 2026-12-01 19:02 UTC): 1.39 of 30 GPU-h used; refresh 2026-12-05 00:00 UTC.
- **Skipped runs:** if a session ends with skipped runs, their tasks are excluded by the data rule.
- **Analysis:** it runs once, after both sessions.

**Tools (sha256 as registered; the tools' docstrings keep the word DRAFT of their drafting days).**
- `tools/kb_build.py` `ebe4b4d47c4e7c1b3962104bcc8fb1c9c0d4bb494e36bafdc2bc07e9fc30e9c8`;
- `tools/kb_analysis.py` `8323e605bf014120a30557809b260efcfcbc363e5ca103cb94a5ee783471e37f` (pins `kb_build.py`);
- `tools/kb_cost.py` `e66eae1db85a786bedd61aaf684d5f311e3cb6e7d24a72c400115f677d983a41`;
- `tools/kb_mde.py` `d7b9fd86042f03c2f3751cdfba04788225da81ace0262d328fc4df0cd80490ea`;
- `tools/test_kb.py` `478390d19da29f6fce38ba0bf4eab284ae44828e989d1f16252866ce2e0258c7`: **14 / 14 pass**:
  - builder and edits (d1 and K, 160 run ids per session);
  - the K prompt against the pinned library text; the guidance (613 characters, ending with the priority sentence); the halves;
  - the numbered-batch detector, task exclusion, decisions and readings, signed errors;
  - tests on synthetic rows, sub-call tokens, refusals, question groups;
  - a mock dry run of the built kb-1 runner (d1 then K on the first task of its half), compared with version 26's runner.

**Command** (from `experiments/rlm-repro/`; once, after both sessions): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/kb_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --s1 outputs/kb/kb/results.jsonl --s2 outputs/kb2/kb2/results.jsonl --out outputs/kb_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`.

**Limits.**
- **The text is the method:** the guidance text is itself the method, so K − d1 contains the effect of the whole text, not of batching alone. That includes:
  - "do not label the lines yourself" and "count in code", which d1 does not have;
  - **the replacement of the library's advice to pack each prompt close to capacity**, besides the batches of 10 and the counting in code.
  - Arm C, which isolated batching, is removed.
- **Following the guidance:** a small model follows constraints in its prompt unreliably, and the guidance text by itself may change the score. The root chooses whether to follow it; format use is descriptive only.
- **Perfect aggregation assumed offline:** the simulations that motivate K assume perfect aggregation of the labels by code, and that the root asks every line.
- **Power:** the primary MDE is about 18.3 points, above the expected effect [Hyp]. A STOP can occur even if the method helps.
- **Sample:** 2 context windows; one model.
- **Order within a pair:** within each (task, seed) d1 always runs before K.
- **Coarse measure:** fully correct is coarse (count_one tasks need exact counts).
- **Post hoc motivation:** designed after the offline results.

### Labelling helper in the REPL (family "keyed batches"; one Kaggle session) — REGISTERED 2026-12-02
**Approved by project lead 2026-12-02, commit 7f3d022**, with ONE Kaggle push only: session **lh-a** (kernel `bnnguynhu/rlm-feasibility`, private, `--timeout 41400`, runner `d46bb48d…`). Any further push needs its own approval.
**Status.**
- **Registration:** REGISTERED 2026-12-02. It was drafted on 2026-12-02 and finalised the same day on the project lead's decision: option A (H only, compared with the d1 runs of versions 27/28), plus 10 sampled d1 runs in the same session as a session-drift check.
- **Runs:** no run of arm H existed at registration.
- **Push condition:** the push needs the project lead's approval.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].**
- **Keyed batches with a root** ([results/keyed-batches-root.md](../results/keyed-batches-root.md)) was a STOP: K − d1 on the comparison tasks was +7.29 points, p = 0.345.
- **What the root did there** (post hoc, descriptive, same file):
  - 28 K runs wrote numbered-batch code, and 14 completed a numbered batch.
  - 21 wrote the code but completed none:
    - 15 with no exception (9 of them sent one question per prompt);
    - 3 with an IndexError;
    - 3 whose sub-calls failed because the root passed a list as one prompt (all 101 failed sub-calls of K).
  - 13 K runs ran out of turns.
- **Simulations:** the answer-driven simulations that ask every distinct question once and count with code answered correctly in 75.0% (S1, post hoc) and 76.0% (K131) of comparison cases ([results/answer-driven-subcalls-exploration.md](../results/answer-driven-subcalls-exploration.md); [results/answer-driven-subcalls-k131.md](../results/answer-driven-subcalls-k131.md)). The root's depth-1 runs were fully correct in 49.0% and 51.0%. These are different measures, and the simulations are upper bounds.
- **The question:** whether a root that does not have to write the batching code answers more comparison questions correctly than the root with the library prompt alone. In arm H the root gets the batching as one function: numbering, the R1-keyed format, parsing and merging duplicates.

**Setting [Src].** As "Keyed batches with a root":
- Qwen3-4B-Instruct-2507 at cdbee75;
- the 40 option-H tasks × seeds 1–4, trec_coarse 16K (2 windows);
- depth 1 with sub-calls served, a 20,000-character cut, 12 turns, a 900 s task timeout;
- version 26's runner (rebuilt by `tools/cb_build.py`, sha256 `00ce2b9d…`, checked at build time) plus the edits H1–H5 of `tools/lh_build.py`.

Nothing of arm "lib" (d1) changes.

**The helper (REPL global, arm H only).**
- **Signature:** `label_lines(items: list[str], labels: list[str]) -> list[str | None]`.
- **What it does:**
  - Merges duplicate items (first-occurrence order).
  - Cuts the distinct items into batches of 10.
  - Builds each prompt with the R1-keyed template of the sub-call formats replay (`kernel_labelcheck/sf_templates.json` "r1_template", 214 characters, no label names), with the root's `labels` in place of the label set and items numbered "i. text". Each run of white space inside an item becomes one space.
  - Sends all prompts in ONE call of the REPL's own `llm_query_batched`, so they are recorded, split into chunks of 20 and timed as the root's own sub-calls.
  - Parses each reply with the R1-keyed parser (`tools/sf_analysis.parse_r1` with `tools/strategy_analysis.parse_label`, copied into the runner and tested equal).
  - Returns one label per input item, as the root wrote it, or None if its line is missing, unknown or ambiguous.
- **Refusals:** a string instead of a list, an empty label list, or duplicate or blank labels raise TypeError or ValueError, and the refusal is recorded.
- **How it is installed:** a runtime wrapper of `LocalREPL.setup` (no library file edited). It is a global, so a root assignment to the name does not persist, as for `llm_query_batched`. The library's custom-tools mechanism is not used, because it would insert a tools section into the library prompt.
- **Row fields of arm H (counts only):** `label_lines_calls`, `_items`, `_unique`, `_batches`, `_none_unique`, `_none_items`, `_error_replies`, `_refused`.

**Arms.**
- **H (new, 160 runs = 40 tasks × 4 seeds):** the d1 prompt, byte for byte, then "\n\n" and this paragraph (**349 characters**, sha256 `4aff7fc47c63de6b11e22ba6d99bd1e658c484ea63b9920b4c774b174fb12beb`; no label names), plus the REPL global `label_lines`:
  > "The REPL has a helper `label_lines(items, labels)`: given a list of strings and a list of labels, it returns one label per item (None if unreadable), via numbered sub-LLM batches of 10. When the answer depends on the labels of many lines, use it, then count in code. For this labelling it replaces the advice above to pack prompts close to capacity."
  - The last sentence gives the helper priority over the library's advice to pack each prompt close to capacity.
  - **Final H prompt:** **5,708 characters, sha256 `49a23ee2b85ab71d096c881f48f5397e5b1c1237c747ef6c35cec342f34b9703`**. At run time it must start with the library's depth-1 prompt + "\n\n" and have this sha256, else the run aborts.
  - Run ids: version 26's ids with the suffix `_H`.
- **d1 (the primary control; existing):** the 160 d1 runs of versions 27/28 (`outputs/kb/kb`, `outputs/kb2/kb2`, arm "lib"; version 26's prompt of 5,357 characters).
  - **They come from another session, and their results are known.** This rule was fixed after those results and before any H result.
  - **Evidence that session drift is small:** the d1 runs of versions 27/28 equal version 26's d1 in fully correct status in 158 of 160 runs, with the same totals (61 of 160; comparison 47 of 96).

**Session-drift check (descriptive, NOT a gate).**
- **What runs:** 10 d1 runs in the H session (version 26's run ids, d1 prompt unchanged), each run right before the H run of its (task, seed).
- **How the pairs are chosen:** `tools/lh_build.lh_sample`.
  - Question types in sorted order.
  - Within a type, its (task, seed) pairs ordered by sha256("labelling helper d1 sample" + "\x1f" + task id + "\x1f" + seed).
  - Per type: the first pair, then the next pair of another task if the type has one.
  - 5 types × 2 = 10 pairs, recomputed from the shard by the analysis and the tests.

| Question type | Pairs (task id, seed) |
|---|---|
| argmax | 14000023 s1, 14000023 s2 (the type has one task) |
| argmin | 14000038 s2, 14000012 s1 |
| compare_two | 14000033 s4, 14000013 s2 |
| count_one | 14000058 s2, 14000021 s2 |
| label_independent | 14000060 s4, 14000022 s3 |

- **Reported:** the runs with the same fully correct status as the d1 runs of versions 27/28 of the same pairs. No decision depends on it, and these runs do not enter the tests.

**Tests.**
- **Per task:** fully correct summed over the 4 seeds; exact two-sided sign-flip test with the task as the unit (`tools/stepa_analysis.compare`).
- **Intention to treat:** every H run, including runs that never call `label_lines`.
- **Primary:** **H − d1 on the 24 comparison tasks** (compare_two 21, argmax 1, argmin 2) × 4 seeds.
- **Secondary:** **H − d1 on all 40 tasks**.
- **Holm** over the two at α = 0.05, computed in the registered script (`tools/label_check_analysis.holm`).
- **Decision:** **GO** iff the primary test is rejected under Holm with H above d1; else **STOP** ("no difference ≥ the MDE", not "no effect").
- **Data rule:** a task enters a test only with all 4 seeds of both arms; excluded tasks are listed.
- **MDE [Src: `tools/kb_mde.py`, re-run 2026-12-02; the model of `tools/power_mde.py`, depth-0 noise, 2,000 simulations, exact paired sign-flip, 80% power]:**
  - **18.3 points at 24 × 4** (Monte Carlo SE 0.2; exact sign test 19.9);
  - 12.7 at 40 × 4.
  - The model does not include noise between sessions, so the true MDE of this cross-session comparison is at least as large [Hyp].

**Descriptive (no decision).**
- **label_lines use:**
  - runs with a call;
  - calls per run (median, mean, p10, p90, max);
  - items, and the share returned as None;
  - the function's errors: refused calls and runs with one, error replies and runs with one.
- **Sub-call cost per arm:** completed sub-calls and sub-call tokens per run (median, mean, p10, p90, max).
- **Fully correct by question type,** per arm.
- **Main strategy per arm and question group:** the rules of `tools/kb_root_behaviour.py` (`7728b5bb…`), with the group "label_lines" first (a run whose `label_lines` calls held ≥ 1 item), with fully correct per group.
- **H − d1 on the 12 count_one tasks:** sign-flip, no Holm.
- **Process measures.**

**Self-checks** (`tools/lh_analysis.py`; stop on failure, exit 2, nothing written):
- the pinned files;
- version 26 reproduced through the unchanged self-check path of `tools/kb_analysis.py` (d1 38.1 points, per seed 15 / 15 / 12 / 19; T1 0.0, 12 / 13 / 15, p = 1.0; 51 per-question runs; 10,461 single-question sub-calls at 72.1%; the halves);
- the d1 runs of versions 27/28 reproduce 61 / 160 (comparison 47 / 96) and 158 / 160 equal to version 26;
- the d1 sample recomputed from the shard equals `LH_D1_SAMPLE`.

`--self-check-only` passed (2026-12-02). A scratch smoke run reproduced the recorded K − d1 (+7.2917 points = 7 / 96; p = 0.345032; STOP) and the strategy counts of `outputs/kb_root_behaviour.txt`. It used the K rows of versions 27/28 relabelled as H, with 10 of their d1 rows as the sample.

**Session and cost [Src: `tools/lh_cost.py`].**
- **Session `lh-a`:** kernel `bnnguynhu/rlm-feasibility` (private; GPU T4; `--timeout 41400`), output `lh/`, **170 runs** (160 H + 10 d1).
- **Runner `run_rlm.py`:** **`d46bb48d7b1ad7fe243fc92767dbc35ead8c8bb9b32a572eb26183edc6d7ce9a`, 142,573 bytes** (below 1 MiB; two builds byte-identical).
- **Cost model:**
  - arm K's mean wall time per task in versions 27/28 stands in for H (4 seeds per task);
  - d1's mean wall time per task covers the 10 sampled runs;
  - overhead 248.6 s (the mean non-worker time of versions 27/28);
  - upper bound = overhead + 2 × the run part.

| Session | Point | Upper bound | Cap (`--timeout`) |
|---|---|---|---|
| lh-a | 17,105 s = **4.75 GPU-h** (H 16,049 s + d1 sample 808 s + overhead) | 33,962 s = **9.43 GPU-h** | 41,400 s = 11.5 h (1.22 × the upper bound; below Kaggle's 12-hour limit) |

- **Quota** (`kaggle quota`, read-only, 2026-12-02 20:58 +07): 9.85 of 30 GPU-h used, 20.15 left; refresh 2026-12-05 00:00 UTC. The upper bound fits.

**Tools (sha256 as registered).**
- `tools/lh_build.py` `9e559b809c1f46dd414c346fad546e35f6ca4cf299cf00fcdabc4fcf9554bee5`. It pins `tools/kb_build.py` `ebe4b4d4…` and through it `tools/cb_build.py` and version 26's kernel; `EXPECTED` holds the runner's sha256.
- `tools/lh_analysis.py` `052b5656cfb96e0cab605c982ca487c3fb283a134b245a48b930c4c8360fd1c3`. It pins `lh_build.py`, `kb_analysis.py`, `kb_root_behaviour.py`, `decomposition_analysis.py`, `stepa_analysis.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py` and `kernel/run_rlm.py`.
- `tools/lh_cost.py` `c5fa27490d21b1ebcbb32feca18e11ccb3c8cca22ad2bacf9d1d4b9133a020f3`.
- `tools/lh_mock_openai.py` `64d8af4c39491704e427664e126ebbb05bc69d9a950ca1fbf4455fafaa976c38` (mock server; synthetic items only).
- `tools/test_lh.py` `610c367648f3154cc37fc4cb5979dc0892f1ebf10c116dc8f46a86e62af4fdcf`: **26 / 26 pass**:
  - builder: the paragraph, the final prompt, size, identical builds;
  - the session list: 160 H + 10 d1, each d1 before its pair's H;
  - the sample recomputed from the shard;
  - `label_lines` with a recording sub-call function: batches of 10, numbering, the R1-keyed template, merging duplicates, None items, arbitrary labels, records, refusals, empty list, error replies, line breaks;
  - the template against `sf_templates.json`, and the parser against the offline parser;
  - mock dry runs on a sampled pair (d1 then H, both prompts, `label_lines` only in H, R1-keyed sub-call prompts, row counts) and on another pair;
  - the decision, helper-use, error, strategy-group and drift functions;
  - the cost.

**Command** (from `experiments/rlm-repro/`; once, after the session): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/lh_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --h outputs/lh/lh/results.jsonl --out outputs/lh_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`. A crash before any output allows one re-run, recorded as a deviation. No code, threshold or rule changes after the result is seen.

**Limits.**
- **Another session for the control:** d1 comes from versions 27/28. Session drift, which was small between versions 26 and 27/28 (158 / 160), and any change in the Kaggle environment add to H − d1. d1 also ran beside K in those sessions. The 10-run drift check is descriptive and too small to bound this.
- **The tool is part of the method:** H − d1 contains the effect of adding a tool AND the paragraph (including the priority over the packing advice), not of batching alone.
- **The root still chooses:** whether to call `label_lines`, on which items and with which labels. Helper use is descriptive only.
- **The strategy classifier is a heuristic:** the rules of `tools/kb_root_behaviour.py` (numbered-batch code, self-labelling) are not hand-checked against the code text.
- **Power:** the primary MDE is about 18.3 points, and it does not include noise between sessions. A STOP can occur even if the method helps.
- **Sample:** still Qwen3-4B, trec_coarse 16K, 2 context windows.
- **Post hoc motivation:** designed after "Keyed batches with a root" and its post hoc description.

### Helper compliance pilot (family "keyed batches"; one Kaggle session) — REGISTERED 2026-12-03
**Approved by project lead 2026-12-03, commit 5293148**, with ONE Kaggle push only: session **hc-p** (kernel `bnnguynhu/rlm-feasibility`, private, `--timeout 6000`, runner `aab7beb2…`). A rejected push is not retried. Any further push, including a full run after the gate, needs its own registration and approval.
**Status:** drafted on the project lead's order of 2026-12-03, after "Labelling helper in the REPL" (`c42b287`, STOP; 0 of 160 H runs called `label_lines`) and its post hoc description (`a56c39f`); design approved as drafted by the project lead on 2026-12-03 and registered the same day, before any H2 run.

**Question.** Does the root call the helper when the library itself lists it among the REPL functions, with a short example? The pilot measures compliance only; it does not test fully correct.

**Arm H2 [Src: `tools/hc_build.py`].**
- **Setting:** as arm H (Qwen3-4B-Instruct-2507 at cdbee75, trec_coarse 16K, depth 1 with sub-calls served, a 20,000-character cut, 12 turns, a 900 s task timeout). The runner is version 29's lh-a runner (`d46bb48d…`) plus the edits C1–C5.
- **Prompt:** the library's default depth-1 prompt (`orchestrator=True`, no `custom_system_prompt`), with `label_lines` passed as `custom_tools={"label_lines": {"tool": <placeholder>, "description": HC_DESCRIPTION}}`. The library writes its custom-tools section into the empty slot directly after the list "Available in the REPL:".
- **Changed in the d1 prompt:** only one insertion, the section (517 characters, sha256 `5d976700…`) at character 1,333, between the `answer` entry and "REPL outputs over ~20K characters …". Nothing is deleted or reworded. Arm H's end paragraph is not used.
- **Final H2 prompt:** **5,874 characters, sha256 `cadb43e27b51253b642de497e268fcd6299a408e498f226b10f76ac1eaf4651e`** (d1 5,357 characters, `64ba1c0e…`). `hc_check_prompt()` rebuilds it with the library's `build_rlm_system_prompt` at run time and aborts on a different sha256.
- **Section text** (the first two lines are the library's own text; the entry after `` `label_lines`: `` is the description):

  ```
  
  6. Custom tools and data available in the REPL:
  - `label_lines`: `label_lines(items: list[str], labels: list[str]) -> list[str | None]` returns one label per item (None if unreadable), via numbered sub-LLM batches of 10. When the answer depends on the labels of many lines, use it, then count in code. For this labelling it replaces the advice below to pack prompts close to capacity. Example: `label_lines(["a red apple", "a city bus", "a ripe pear"], ["fruit", "vehicle"])` returns `["fruit", "vehicle", "fruit"]`.
  ```

- **Parts of the description (451 characters, sha256 `b52f6db3…`):**

| Part | Characters | sha256 | Note |
|---|---|---|---|
| Core (signature, what it does, when to use it) | 236 | `99033866…` | adapted from arm H's paragraph: the typed signature in place of "The REPL has a helper … given a list of strings and a list of labels, it" |
| Priority over the packing advice | 82 | `94e0a802…` | as arm H, with "below" in place of "above": the advice is in the addendum, after the list |
| Example | 131 | `a9d144c1…` | invented items and labels, not from the dataset and not the task's labels; ≤ 300 characters |

- **The helper:** `label_lines` of arm H unchanged (`make_label_lines`: R1-keyed numbered batches of 10, duplicates merged, None if unreadable). The custom_tools value is a placeholder. A runtime wrapper of `LocalREPL.setup` (`hc_tool`; no library file is edited) replaces it in each REPL with the helper bound to that REPL's own `llm_query_batched`, so its sub-calls are recorded as the root's own.

**Presence check.**
- At the start of each run, when its REPL is created, the runner writes one line to `worker.log` (not to the prompt): "helper check: label_lines listed through custom_tools=<0/1>, bound in the REPL namespace=<0/1>".
- **Row fields:** `label_lines_present` (1 only if every REPL of the run had the bound helper) and `label_lines_repls`.
- **A run without the helper** gets status `infra_error`; it is an infrastructure failure.

**Pilot.**
- **Session `hc-p`:** arm H2 only, the 24 comparison tasks (compare_two 21, argmax 1, argmin 2) × seed 1, **24 runs**, output `hc/`; run ids `oolong_<task>_d1_L20000_s1_H2`.
- **Infrastructure rule:** the pilot is read only if all 24 run ids are present, none is skipped and every run has `label_lines_present` = 1; else INVALID (infrastructure), with no gate reading.
- **Gate (pre-registered):** runs with ≥ 1 call of `label_lines` (`label_lines_calls` ≥ 1, refused calls included):
  - **≥ 12 of 24 → a full run may be proposed.** It needs its own registration and approval.
  - **< 12 of 24 → this direction stops**, and it is reported back.
- **No test of fully correct.** Fully correct is described only, against the seed-1 d1 runs of versions 27/28 on the same tasks (another session; 11 of 24 fully correct).
- **Descriptive:**
  - runs with a call, and with a call that held ≥ 1 item;
  - calls per run;
  - items and the share returned as None;
  - the helper's errors (refused calls, error replies);
  - main strategy (rules of `tools/kb_root_behaviour.py`, with "label_lines" first);
  - completed sub-calls and sub-call tokens per run;
  - process measures.

**Cost [Src: `tools/hc_cost.py`].** The per-task mean wall time of version 29's H runs stands in for H2; the overhead is 243.0 s (the mean of versions 27–29).

| Session | Point | Upper bound | Cap (`--timeout`) |
|---|---|---|---|
| hc-p | 2,472 s = **0.69 GPU-h** | 4,701 s = **1.31 GPU-h** | 6,000 s = 1.67 h (1.28 × the upper bound; also ≥ the upper bound + 1,020 s, since the worker starts a run only with ≥ 900 + 120 s left) |

- **Quota** (`kaggle quota`, read-only, 2026-12-03 12:07 +07): 13.86 of 30 GPU-h used, 16.14 left; refresh 2026-12-05 00:00 UTC.

**Session and runner.**
- **Session `hc-p`:** kernel `bnnguynhu/rlm-feasibility` (private; GPU T4; `--timeout 6000`), output `hc/`, **24 runs**.
- **Runner `run_rlm.py`:** **`aab7beb2f147db76e510dc9df6b967718bf5f89325a36e37f8e84635cb4f2780`, 147,188 bytes** (below 1 MiB; two builds byte-identical; `EXPECTED` of `tools/hc_build.py`). The draft's trial runner (`03b87deb…`, 147,178 bytes) differed only in the word "DRAFT" of two comments, now "registered".

**Tools (sha256 as registered).**
- `tools/hc_build.py` `e4a061bdb2296d0658245e71859c40603c95fdb325be6ab8308c3846343166b6`: builds on `tools/lh_build.py` (`9e559b80…`, pinned) and checks the lh-a runner's sha256 (`d46bb48d…`).
- `tools/hc_analysis.py` `77ff92663bd0208ec9b7e2ff070cb7fc52a53012fa686357664a722a1afdd5a5`: the gate and the descriptive measures; pins `hc_build.py`, `lh_analysis.py`, `lh_build.py`, `kb_analysis.py`, `kb_root_behaviour.py`, `decomposition_analysis.py`, `stepa_analysis.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py` and `kernel/run_rlm.py`.
  - **Self-checks:** the pinned files; `HC_TASKS` recomputed from the shard; the seed-1 d1 runs of versions 27/28 on these tasks reproduce 11 of 24 fully correct; the seed-1 H runs of version 29 on these tasks hold 0 calls. `--self-check-only` passed.
  - **Smoke run:** version 29's seed-1 H rows on the 24 tasks, relabelled as H2 in a scratch folder, gave GATE STOP (0 of 24).
- `tools/hc_cost.py` `33dd723fc9b1e91b63e9d6abd0bd3bca994c00801cb71693388d05030f27ee28`: the cost above; checks that `hc_build.CAP_S` equals its cap.
- `tools/test_hc.py` `94ddf5ca8b52330bd82cecbec04e399a0a139b330748857fcb5e4fed96e2b4bb` (with `tools/lh_mock_openai.py` `64d8af4c…`, unchanged): **14 / 14 pass** (re-run 2026-12-03 after registration edits; `tools/test_lh.py` still 26 / 26):
  - the description;
  - the final prompt equals the d1 prompt with only the section inserted after the list;
  - the build (base, size, identical builds, the pinned sha256);
  - the session list against the shard;
  - a mock dry run with `tools/lh_mock_openai.py` (unchanged): the root requests carry the final prompt; the REPL has `label_lines`; R1-keyed sub-calls; row counts; presence fields 1 / 1; one presence line in `worker.log` and none in the prompt;
  - a mock run with the binding removed from the built text: presence line 0, status `infra_error`;
  - the presence fields;
  - the gate (12 / 11, refused call, missing, skipped, helper missing);
  - the cost.

**Command** (from `experiments/rlm-repro/`; once, after the session): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hc_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --h2 outputs/hc/hc/results.jsonl --out outputs/hc_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`. Before it, every downloaded trajectory is checked as JSON lines (HANDOFF §11). A crash before any output allows one re-run, recorded as a deviation. No code, threshold or rule changes after the result is seen.

**Limits.**
- **Two changes at once:** H2 changes both where the helper is described (the library's list in place of an end paragraph) and adds an example, so a gate pass cannot separate which of the two helped.
- **The section's own text:** the library's "6." header follows a "-" list. The custom tool is also inherited as a sub-tool, which has no effect at `max_depth=1`.
- **Compliance ≠ accuracy:** the gate counts calls, not their use or correctness. A run may call the helper once and then count otherwise.
- **Small pilot:** 24 runs is few: the standard deviation is about 2.4 runs around 12 of 24 (binomial, p = 0.5), so a reading near the gate is uncertain. Seed 1 only.
- **Post hoc:** designed after the version-29 result; the d1 comparison is another session.

### Harness-labelled context (family "harness-labelled context"; one Kaggle session) — REGISTERED 2026-12-04
**Approved by project lead 2026-12-04, commit 92b9a5e**, with ONE Kaggle push only: session **hl-a** (kernel `bnnguynhu/rlm-feasibility`, private, `--timeout 34800`, runner `2c24db42…`; 170 runs = 160 HL + 10 d1). A rejected push is not retried. Any further push needs its own approval.
**Status:** drafted on the project lead's order of 2026-12-04, after the mentor's reply of 2026-12-03 17:30 (`docs/decision-log.md`): the harness may ask the sub-model for every line's label so that the root only counts; the priority is to show that splitting responsibility between the LLM and the harness brings a real benefit, not to improve prompt compliance. The draft was checked and approved as drafted by the project lead on 2026-12-04, with the decisions below and the additions of R1; registered 2026-12-04. No run of arm HL existed at registration. The Kaggle push needs the project lead's approval.

**Decisions of the project lead (2026-12-04) on the four open points of the draft.**
1. The data entry keeps the name `label_field` (`context` is a reserved name in the library).
2. Root cost is measured as the characters the root reads and writes (prompt messages + response per turn) in place of root tokens; sub-call tokens are measured as before.
3. "Runs whose root code uses the label field" is counted as drafted (code holding "|| Label" or "label_field") and reported together with its base on d1 (2 of 160 runs of versions 27/28).
4. HL − d1 contains the effect of the labels and of the 228-character section that describes them; accepted, stated under Limits.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].**
- Versions 29 and 30 asked the root to call a labelling helper; it never did (0 of 160, 0 of 24; [results/labelling-helper.md](../results/labelling-helper.md), [results/helper-compliance-pilot.md](../results/helper-compliance-pilot.md)).
- The answer-driven simulations that label every line once and count in code were correct in 75.0% of S1 comparison tasks ([results/answer-driven-subcalls-exploration.md](../results/answer-driven-subcalls-exploration.md)), against 49.0% fully correct runs of the d1 root on the same tasks (different measures).
- **The question:** does the root answer more questions correctly when the harness has already labelled every line (the sub-model labels, the harness writes them into the context) and the root only has to count?

**Data facts checked on 2026-12-04 (read-only; counts and positions only) [Src: scratch scripts, not committed; `tools/hl_prepare.py`].**
- **Label set in the root's input:** it appears in three places, in all 40 tasks:
  - the first user message (`_QUESTION_INSTRUCTION` of the runner, from the OOLONG environment): characters 22–344 of a 595–909-character message (the question follows), the same text at the same place in all 160 d1 runs of versions 27/28; all 6 labels;
  - the first line of the REPL variable `context` (characters 135–254 of a 254-character line): "<n> categories: '…', '…', …." with all 6 labels quoted;
  - the context's last lines (the 5 lines after the data), all 6 labels again.
  - The system prompt holds no label. The label order of the first line differs between the 2 windows (20 tasks each).
- **Fixed rule without gold:** the regular expression `(\d+) categories: ((?:'[^']*'(?:, )?)+)\.` on the first line, the quoted strings as the labels, the stated number equal to the count. It gives the label set of the labelled lines in 40 of 40 tasks (one match per line; 6 stated, 6 found).
- **Line structure:** each window has 397 lines: 4 header lines (2 empty), 388 data lines, 5 trailing lines. A data line holds "Date: … || User: … || Instance: …", fields separated by " || ". Split rule: a line is a data line iff it contains "|| Instance:". The labelled text has the same 388 data lines with " || Label: <label>" appended and the same 9 other lines. **388 data lines per window, in both windows.**
- **Coverage of the label source** (full-coverage replay, batching W0, seed 1001): 78 requests answered (0 errors, all "stop"); every one of the 776 lines (2 × 388; each line a distinct question) has a reply item. Unreadable items: 43 of 388 (11.1%) and 48 of 388 (12.4%); **91 of 776 (11.7%) become "unknown"**. Label accuracy (descriptive): 82.6% and 79.4% of the readable items (81.0% overall); 71.5% of all lines.
- **Note:** 91 of 776 lines (11.7%) carry the label "unknown"; the accuracy on the readable lines is 81.0%; the harness-only pipeline uses exactly this set of labels (the same codes as arm HL).

**Arm HL [Src: `tools/hl_build.py`].**
- **Setting:** as arm H of version 29: Qwen3-4B-Instruct-2507 at cdbee75, trec_coarse 16K, the 40 option-H tasks × seeds 1–4, depth 1 with sub-calls served, a 20,000-character cut, 12 turns, a 900 s task timeout. The runner is version 29's lh-a runner (`d46bb48d…`) plus the edits E1–E5. No helper function is added (`label_lines` is not bound in arm HL).
- **Prompt:** the library's default depth-1 prompt, byte for byte, with one data entry passed through the library's `custom_tools`. The library writes its section into the empty slot at character 1,333 ("Custom tools and data available in the REPL"). `context` is a reserved name in the library, so the entry is a string variable `label_field` = " || Label: ".
  - **Section (228 characters; the first two lines are the library's own text):**

    ```

    6. Custom tools and data available in the REPL:
    - `label_field`: the text ' || Label: '. Every `context` line with an Instance ends with it plus a label a sub-model assigned to that line (may be wrong; 'unknown' if unreadable).
    ```
  - **Entry line: 179 characters** (description 162); no braces, no label name.
  - **Final HL prompt: 5,585 characters, sha256 `4236eddfa13f8085372e94662bfb3b0b9c996de8a67cf56d00c0f2a72c5cea63`** (d1 5,357 characters, `64ba1c0e…`; only the section inserted). `hl_check_prompt()` rebuilds it with the library's `build_rlm_system_prompt` at run time and aborts on a different sha256.
- **The REPL variable `context` in arm HL:** the window's text with " || Label: <label>" appended to each of the 388 data lines, the label spelled as in the first line, or "unknown" when the reply item was unreadable; the other 9 lines unchanged. This is the format of the dataset's own labelled text, with the sub-model's labels in place of gold. 388 lines labelled in each window, 43 / 48 "unknown".
- **How it is built:** the labels are stored in the runner as codes, one character per data line ("0"–"5" = the index in the label set sorted case-insensitively, "u" = unknown), keyed by the sha256 of the window's unlabelled text; 2 windows × 388 codes. At run time `hl_label_context` reads the label names from the first line (the fixed rule above), checks the window's sha256, the number of data lines and that no line is labelled already, and writes the field. No context text, label name or reply is in the repository; the codes exist only in the built runner (git-ignored, like every built kernel).
- **Presence check:** one line per HL run in `worker.log` ("label check: data lines labelled=388, unknown=<n>, ok=1"); row fields `hl_label_ok`, `hl_lines`, `hl_unknown`, `hl_context_chars`. A run whose context could not be labelled raises before the root starts and gets status `infra_error`.
- **Run ids:** version 26's ids with the suffix `_HL`.

**Label source and its cost [Src: `tools/hl_prepare.py`].**
- **Source:** the full-coverage replay (`bnnguynhu/rlm-fullcover-replay` version 1; replies `fcd7aa49…`, in `BACKUP_MANIFEST.txt`), batching W0 (the original procedure), seed 1001, the same model Qwen3-4B-Instruct-2507 and the R1-keyed template, parsed with `tools/sf_analysis.parse_r1`. These are exactly the labels that `ads_sim`'s B-all used first. Only S1 rows are parsed; the K131 rows stay sealed.
- **Cost of the labelling, recorded apart from the root's sub-calls** (from the replay rows): 78 requests, 3,762 completion tokens, 63,722 prompt characters (prompt tokens were not recorded by the replay). 76 of the 78 W0 batches mix the two windows, so the per-window cost is attributed by each window's share of the items:

| Window | Requests (attributed) | Completion tokens | Prompt characters | Unknown lines |
|---|---|---|---|---|
| 1 | 39.1 | 1,881 | 31,907 | 43 of 388 |
| 2 | 38.9 | 1,881 | 31,815 | 48 of 388 |

- **In a harness that runs for real, each task labels its window again** (about 39 batches of 10 per 388-line window). Here the labels are computed once per window and shared by every task and seed of that window, so the session itself spends no GPU time on labelling. The cost per task is reported from the replay figures above.

**Arms and control.**
- **HL (new, 160 runs = 40 tasks × 4 seeds).**
- **d1 (the primary control; existing):** the 160 d1 runs of versions 27/28 (`outputs/kb/kb`, `outputs/kb2/kb2`, arm "lib"; version 26's prompt). They come from another session and their results are known; they equal version 26's d1 in fully correct status in 158 of 160 runs (61 of 160; comparison 47 of 96).
- **Session-drift check (descriptive, not a gate):** 10 d1 runs in the HL session, the same 10 (task, seed) pairs as in version 29 (`tools/lh_build.LH_D1_SAMPLE`, 2 per question type), each right before its pair's HL run; reported as runs with the same fully correct status as versions 27/28.
- **Reference without a root (offline, 0 GPU-h, no test):** the harness-only pipeline: every in-scope line's label (the same W0 seed-1001 labels) counted in code by the rule of `tools/subcall_repeat_analysis.answer_of` (`tools/ads_sim.b_all`); one answer per task:

| Question type (scope rule) | Tasks | Correct | Share |
|---|---|---|---|
| compare_two (RELATIVE_FREQ) | 21 | 16 | 76.2% |
| argmax (MOST_FREQ) | 1 | 1 | 100.0% |
| argmin (LEAST_FREQ) | 2 | 1 | 50.0% |
| **Comparison (24)** | 24 | **18** | **75.0%** (= B-all of `outputs/ads_s1_explore.txt`) |
| count_one (NUMERIC_ONE_CLASS) | 12 | 1 | 8.3% |
| label_independent (3 MOST_FREQ, 1 SECOND_MOST_FREQ) | 4 | not covered (no counting rule) | – |

**Tests (as "Labelling helper in the REPL").**
- **Per task:** fully correct summed over the 4 seeds; exact two-sided sign-flip test with the task as the unit (`tools/stepa_analysis.compare`).
- **Intention to treat:** every HL run, including runs that do not use the label field.
- **Primary:** **HL − d1 on the 24 comparison tasks** (compare_two 21, argmax 1, argmin 2) × 4 seeds.
- **Secondary:** **HL − d1 on all 40 tasks**.
- **Holm** over the two at α = 0.05, in the script (`tools/label_check_analysis.holm`).
- **Decision:** **GO** iff the primary test is rejected under Holm with HL above d1; else **STOP** ("no difference ≥ the MDE", not "no effect").
- **Data rule:** a task enters a test only with all 4 seeds of both arms; excluded tasks are listed.
- **Infrastructure rule:** an HL run without `hl_label_ok` = 1 (context not labelled) makes the session INVALID; no test is read.
- **MDE** [Src: `tools/kb_mde.py`, as registered for version 29]: about 18.3 points at 24 × 4; 12.7 at 40 × 4; without noise between sessions.

**Real benefit (descriptive, no decision).**
- **Fully correct by question type** for d1, HL and the harness-only pipeline.
- **Cost per run:** completed sub-calls and sub-call tokens of the root; root characters (prompt messages + response per turn; a proxy for root tokens, because at depth 1 the row's usage summary merges root and sub-calls under one model name and is incomplete); wall time. The harness's labelling cost per window from the replay (table above).
- **Runs whose root code uses the label field** (code holding "|| Label" or "label_field"; counts only), reported with its base on d1: the same count on the d1 runs of versions 27/28 is 2 of 160 (scratch run of 2026-12-04; recomputed by the analysis).
- **Agreement with the harness-only answer** (per run): the runs whose answer would be fully correct if the harness-only answer were the gold answer (the runner's `oolong_synth_score` with that answer), on the 24 comparison tasks (96 runs) and on all 40 tasks (160 runs; the runs of tasks without a harness-only answer, i.e. the 4 label_independent tasks or a tie, are counted apart), for HL and for d1. Descriptive only. Self-check: on the 19 tasks where the harness-only answer equals gold, the measure equals fully correct in 76 of 76 d1 runs of versions 27/28.
- **Main strategy** (`tools/kb_root_behaviour.main_strategy`, with the group "label_field" first); HL − d1 on count_one (no Holm); process measures; HL label rows (lines, unknown).

**Self-checks** (`tools/hl_analysis.py`; stop on failure, exit 2): the pinned files; version 26 reproduced (`tools/kb_analysis.py` self-check path, unchanged); the d1 runs of versions 27/28 reproduce 61 / 160 (comparison 47 / 96) and 158 / 160 equal to version 26; the d1 sample recomputed from the shard equals `LH_D1_SAMPLE`; `tools/hl_prepare.py` reproduces the harness-only 18 of 24 comparison tasks (75.0%) and 1 of 12 count_one; the agreement measure equals fully correct in 76 of 76 d1 runs where the harness-only answer equals gold. `--self-check-only` passed (2026-12-04, after registration edits). A scratch smoke run on version 29's H rows relabelled as HL reproduced version 29's H − d1 (−3.1250 points = −3 / 96; p = 0.725098; STOP).

**Session and cost [Src: `tools/hl_cost.py`].**
- **Session `hl-a`:** kernel `bnnguynhu/rlm-feasibility` (private; GPU T4), output `hl/`, **170 runs** (160 HL + 10 d1).
- **Cost model:** version 29's H wall time of each (task, seed) stands in for HL; version 29's 10 sampled d1 runs for the d1 sample; overhead 259.4 s (mean non-worker time of versions 27–30); upper bound = overhead + 2 × the run part.

| Session | Point | Upper bound | Cap (`--timeout`) |
|---|---|---|---|
| hl-a | 14,461 s = **4.02 GPU-h** (HL 13,607 s + d1 sample 595 s + overhead) | 28,663 s = **7.96 GPU-h** | 34,800 s = 9.67 h (1.21 × the upper bound; below 12 h) |

- **Quota** (`kaggle quota`, read-only, 2026-12-04 06:13 +07): 14.49 of 30 GPU-h used, 15.51 left; refresh 2026-12-05 00:00 UTC. The upper bound fits.
- **Runner `run_rlm.py`:** **`2c24db4283da498e11210196a226cb47b45dd06125849192a49be03b647ff955`, 149,037 bytes** (below 1 MiB, with the codes inline; no compaction needed); two builds byte-identical; metadata private; pinned in `tools/hl_build.EXPECTED`. It differs from the draft's trial kernel (`febbb52f…`, 149,027 bytes) in two comment lines only (edits E1 and E5: "DRAFT 2026-12-04" → "registered 2026-12-04").

**Tools (sha256 as registered).**
- `tools/hl_prepare.py` `374b4db77733f55f2d5e217e90433cdd6f7bf1edc16f7aefc68c625a501ba9b0`: label set rule, codes, coverage, harness-only pipeline, labelling cost; pins `ads_sim.py`, `fc_prepare.py`, `fc_units.json`, `sf_analysis.py`, `strategy_analysis.py`, `subcall_repeat_analysis.py` and the replies file.
- `tools/hl_build.py` `8e5cb64ced3c32e95ad1f98fc583ccbe4cea65ac1f42b177c77fd570faa828ab`: pins `lh_build.py` `9e559b80…` and the lh-a runner `d46bb48d…`.
- `tools/hl_analysis.py` `4ba5aea4363cd4cabc2c00657805195ea16ebff73f8022ae019d01e762c090a3` (pins `hl_prepare.py`, `hl_build.py`, `lh_build.py`, `kb_analysis.py`, `kb_root_behaviour.py`, `decomposition_analysis.py`, `stepa_analysis.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `strategy_analysis.py`, `kernel/run_rlm.py`); `tools/hl_cost.py` `51fd87d2e2806a91ec86c47ceb203cfd2857f9681579e42d7449ec25f1b47e80`; `tools/hl_mock_openai.py` `2339fdf84fc17ae831a2936b479ba256bf19f6b2ac1e30ff95acf7ae2e05e4dc` (mock server; prints counts only).
- `tools/test_hl.py` `36df0fe9c2bdbe3acaafa00803533b4dd524d9a270e617fb212fad0f3d674cc9`: **16 / 16 pass**: the entry line (≤ 200 characters, no braces, no label word), the final prompt (d1 unchanged, only the section inserted at 1,333), identical builds, below 1 MiB; the session list (160 HL + 10 d1, each d1 before its pair); the codes (2 × 388, 91 unknown, keyed by the windows' sha256); the line format on synthetic text ("unknown", other lines unchanged, five refusals); the real windows (388 labelled lines each, removing the field gives the unlabelled text back); mock dry runs of one sampled pair (d1 then HL: d1 prompt unchanged and no field in d1's context; HL prompt, 388 labelled lines and `label_field` in HL's REPL; row fields; one log line) and with the codes cut by one (status `infra_error`); the decision, infrastructure, counting and agreement functions; the cost.

**Command** (from `experiments/rlm-repro/`; once, after the session; no code, threshold or rule changes after the result is seen): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hl_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --hl outputs/hl/hl/results.jsonl --out outputs/hl_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`. A crash before any output allows one re-run, recorded as a deviation.

**Limits.**
- **The harness knows OOLONG's format:** it splits lines by "|| Instance:" and reads the label set from the first line. Both rules are fixed and use no gold, but they are specific to this dataset.
- **Labels shared across tasks:** every task and seed of a window sees the same labels, so the 4 seeds of HL vary only in the root; label errors are correlated across the tasks of a window.
- **Another session for the control:** d1 comes from versions 27/28 (drift small between versions 26 and 27/28, 158 / 160); the 10-run drift check is descriptive and too small to bound it.
- **Power:** MDE about 18.3 points on the primary test, without noise between sessions. A STOP can occur even if the method helps.
- **The sub-model's labels are wrong in part:** accuracy about 80% of readable items (81.0%), and 11.7% of lines are "unknown". The harness-only pipeline with these labels reaches 75.0% of comparison tasks and 8.3% of count_one tasks; exact counts suffer from every label error.
- **The labelling cost is not spent in the session:** it comes from the replay (one labelling per window); a real harness labels again for each task.
- **Root tokens are not measured directly:** characters are a proxy (decision 2).
- **The data entry is also text in the prompt:** HL − d1 contains the effect of the labels AND of the 228-character section that describes them (decision 4).
- **Sample:** Qwen3-4B, trec_coarse 16K, 2 context windows; post hoc motivation (after versions 29 and 30).

### Planner + harness executor (family "planner + harness executor"; one Kaggle session) — REGISTERED 2026-12-04
**Approved by project lead 2026-12-04, commit 713efc6**, with ONE Kaggle push only: session **ha-a** (kernel `bnnguynhu/rlm-feasibility`, private, `--timeout 2400`, runner `25bb313b…`; 144 HA runs). A rejected push is not retried. Any further push needs its own approval.
**Status:** drafted on the project lead's order of 2026-12-04, after the result of "Harness-labelled context" (`4078774`, STOP). The design was checked and approved by the project lead on 2026-12-04 with the five decisions below; registered 2026-12-04. No run of arm HA existed at registration. The Kaggle push needs the project lead's approval.

**Decisions of the project lead (2026-12-04) on the five open points of the draft.**
1. A planner call that fails for good (no reply after the client's own retries) is an infrastructure failure: the session is INVALID. Broken JSON or a wrong plan still counts as wrong (intention to treat).
2. A plan without the key "users" is read as `users` = [] (all lines); a plan without "operation" or "labels" stays unparsable.
3. No d1 sample in this session; the d1 runs of versions 27/28 agreed with the 10 sampled d1 runs of version 29 (lh-a) and of version 31 (hl-a) in 20 of 20 runs (stated under Limits).
4. The secondary test stays on the 36 tasks; a descriptive comparison on all 40 tasks is added, with the 4 label_independent tasks counted as wrong for HA, next to version 31's secondary test (HL − d1 on 40 tasks).
5. Ties in argmax / argmin give no answer (wrong), as in the harness-only reference; month and date-range scopes stay undefined (no task of the 36 uses them).

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].**
- In version 31 the share of fully correct runs on the 24 comparison tasks was 49.0% for d1 (47 / 96), 59.4% for HL (57 / 96) and 75.0% for the harness-only pipeline on the same labels (18 / 24 tasks) ([results/harness-labelled-context.md](../results/harness-labelled-context.md)). [Src]
- HL's answer agreed with the harness-only answer in 76 of 96 comparison runs, so the root's aggregation and counting lose answers that the labels alone would give. [Src: same file] [Syn]
- **The question:** does an answer improve when the LLM only plans (which operation, which labels, which users) and code counts the labels and computes the answer?

**Data facts checked on 2026-12-04 (read-only; counts only) [Src: scratch scripts, not committed; `tools/subcall_repeat_analysis.scope_rule`].**
- **Scope of the 40 option-H tasks:** 36 have a counting rule: compare_two 21 (13 over all lines, 8 over named users), argmax 1 (named users), argmin 2 (all lines), count_one 12 (11 all lines, 1 named users). No task restricts by month or date range. The 4 label_independent tasks (3 user answers without a label, 1 with one listed option) have no counting rule.
- **The planner's input** (the task's root prompt: `_QUESTION_INSTRUCTION`, 322 characters, + "Question: " + the question): 466–778 characters on the 36 tasks; it names all 6 labels (in the instruction) and holds no context line. (The root's first user message in versions 27–31, 595–909 characters, holds the same instruction at characters 22–344, followed by the question.)

**Arm HA, per (task, seed) [Src: `tools/ha_build.py`].**
- **Base:** version 29's lh-a runner (`d46bb48d…`, built by `tools/lh_build.py`) with the edits A1–A5 of `tools/ha_build.py`; no RLM object is made in arm HA (edit A2 returns before it), and no library file is edited.
- **Planner:** one call of Qwen3-4B-Instruct-2507 on the same vLLM server, with the root's sampling settings (temperature 0.7, top_p 0.8, top_k 20, thinking off, `max_tokens` = the root's) and the run's seed. Messages: system = the fixed planner prompt below; user = the task's root prompt (question and instruction with the label set). **No context.**
- **Planner prompt: 1,163 characters, sha256 `e6faff48f69cb454bff3a9084de9699076046223129ac9de7d5654e083711fae`**; no label name, no question; checked against its sha256 at run time:

  ```
  You plan how a program will answer a question about a long list of lines. Each line has a date, a user ID, a question and one label from a fixed label set. You do not see the lines: a program will count the labels and compute the answer from your plan.

  Reply with exactly one JSON object and nothing else, with these three keys:
  {"operation": "...", "labels": [...], "users": [...]}

  "operation" is one of:
  - "compare_two": the question asks whether one label is more common than, less common than, or the same frequency as another label. "labels" = [first label, second label], in the order the question names them.
  - "argmax": the question asks which of several named labels is the most common. "labels" = those labels.
  - "argmin": the question asks which of several named labels is the least common. "labels" = those labels.
  - "count_one": the question asks how many lines have one label. "labels" = [that label].
  - "other": any other question. "labels" = [].
  Copy each label exactly as it is written in the label set of the task.
  "users" = the user IDs (digits only, as strings) if the question counts only the lines of some users; [] if it counts all lines.
  ```
- **Plan format and parser (`ha_parse_plan`):** the text from the first "{" to the last "}" is read as JSON (text or a code fence around it is allowed). Status:
  - **ok:** an object with the keys `operation` and `labels` (a missing `users` means [] = all lines; decision 2); operation one of the four; labels (case-insensitive) in the label set read from the window's first line by arm HL's fixed rule, no repeats, 2 for compare_two, 1 for count_one, 2 to 6 for argmax / argmin; every user reduced to its digits and not empty.
  - **unparsable:** no JSON object, broken JSON, or a missing `operation` or `labels`.
  - **invalid:** another operation, a label outside the set, a repeated label, a wrong number of labels, a user without digits, or a wrong type.
  - **other:** operation "other".
  - Unparsable, invalid and other plans give the response "" (score 0): **intention to treat; counted apart**, not an infrastructure failure.
- **Executor (code, `ha_execute`):** the labels of arm HL (full-coverage replay, batching W0, seed 1001; codes "012345u" keyed by the sha256 of the window's unlabelled text; "u" = unknown counts for no label), one per data line ("|| Instance:" lines); the in-scope lines are all lines, or the lines of the planned users; the answer is computed by a copy of `tools/subcall_repeat_analysis.answer_of` for the four operations: compare_two → "more common than" / "less common than" / "same frequency as"; argmax / argmin → the label (lower case); count_one → the count in digits; a tie in argmax / argmin → no answer.
- **Answer format:** the response is `Answer: <answer>` (or "" without an answer), scored by the runner's own `oolong_synth_score`: its parser takes the last comparison phrase if there is one, else the text after the last colon; the label match is case-insensitive; count_one gets the scorer's partial credit (0.75^|difference|), and fully correct needs 1.0. Check: with the correct plan of each of the 36 tasks, the executor gives `answer_of` on the gold labels (= the gold answer) in 36 of 36 tasks, and the harness-only answer of `tools/hl_prepare.py` in 36 of 36 with HL's labels; scored this way, 18 of 24 comparison and 1 of 12 count_one are fully correct (= the harness-only reference).
- **Row fields and log (counts and codes only):** `plan_status`, `plan_operation`, `plan_label_codes` (indices in the sorted label set), `plan_users`, `ha_answer_status` (ok / tie / no_plan), `ha_label_ok`, `ha_in_scope_lines`, `planner_prompt_tokens`, `planner_completion_tokens`; one line per run in `worker.log` ("planner check: status=… plan=… answer=… label_ok=…"). The planner's reply is kept in the run's trajectory file (git-ignored).
- **Run ids:** `<task>_d1_L20000_s<seed>_HA`.

**Scope, arms and control.**
- **Scope:** the 36 tasks with a counting rule (24 comparison + 12 count_one) × seeds 1–4 = **144 HA runs**. The 4 label_independent tasks are **outside HA's scope and not scored** (stated under Limits).
- **d1 (control; existing):** the d1 runs of versions 27/28 on the same 36 tasks (equal to version 26's d1 in fully correct status in 158 of 160 runs; 61 of 160, comparison 47 of 96).
- **References (no test):** HL of version 31 and the harness-only pipeline (the correct plan by construction; 75.0% on comparison tasks).

| Question type | Tasks | d1 (v27/28) | HL (v31) | Harness-only |
|---|---|---|---|---|
| Comparison (compare_two 21, argmax 1, argmin 2) | 24 | 47 / 96 (49.0%) | 57 / 96 (59.4%) | 18 / 24 (75.0%) |
| count_one | 12 | 0 / 48 | 2 / 48 (4.2%) | 1 / 12 (8.3%) |

**Tests.**
- **Per task:** fully correct summed over the 4 seeds; exact two-sided sign-flip test with the task as the unit (`tools/stepa_analysis.compare`); intention to treat (every HA run).
- **Primary:** **HA − d1 on the 24 comparison tasks** × 4 seeds.
- **Secondary:** **HA − d1 on the 36 tasks**.
- **Holm** over the two at α = 0.05, in the script (`tools/label_check_analysis.holm`).
- **Decision:** **GO** iff the primary test is rejected under Holm with HA above d1; else **STOP** ("no difference ≥ the MDE", not "no effect").
- **Data rule:** a task enters a test only with all 4 seeds of both arms; excluded tasks are listed.
- **Infrastructure rule** (decision 1): an HA row with a status other than "ok" (no planner reply after the client's retries) or without `ha_label_ok` = 1 (window not matched) makes the session INVALID; no test is read.
- **MDE** [Src: `tools/ha_mde.py`, `outputs/ha_mde.txt`]: `kb_mde.py`'s model and code with only the task counts changed (`tools/power_mde.py` imported unchanged; 80% power, exact paired sign-flip test on fully correct; no noise between sessions): **about 18.3 points at 24 × 4** (Monte Carlo SE 0.2; = the value registered for version 29) and **about 13.4 points at 36 × 4** (SE 0.1).
- **Descriptive comparisons (no decision, no Holm):** HA − HL on the 24 comparison tasks; **HA − d1 on all 40 tasks with the 4 label_independent tasks counted as wrong for HA** (16 runs scored 0; decision 4), printed next to HL − d1 on the 40 tasks (version 31's secondary test: +7.5000 points, p = 0.277405).

**Descriptive (no decision).**
- **Plan quality:** plan status counts (ok / unparsable / invalid / other / no reply), per group; correctness of the plan against the task's type from the dataset's metadata (`scope_rule` on the question, `task` and `answer_type`; no gold answer): operation, labels (in order for compare_two, as a set for argmax / argmin), users, all three; fully correct among runs with a correct plan and with a wrong or no plan.
- **Agreement with the harness-only answer** (as in version 31).
- **Cost per run:** 1 planner call; its prompt and completion tokens; wall time. The harness's labelling cost per window from the replay (about 39 requests and 1,881 completion tokens per 388-line window; not spent in the session).
- **Fully correct by question type** for d1, HL, HA and the harness-only pipeline; HA − d1 on count_one (no Holm); process measures.

**Self-checks** (`tools/ha_analysis.py`; stop on failure, exit 2): pinned files; version 26 reproduced (`tools/kb_analysis.py` self-check path); the d1 runs of versions 27/28 reproduce 61 / 160 (comparison 47 / 96) and 158 / 160 equal to version 26; the HL rows of version 31 reproduce 73 / 160 (comparison 57 / 96); `tools/hl_prepare.py` reproduces 18 of 24 and 1 of 12; the 36 tasks with a counting rule equal `HA_TASKS`; the executor of the built runner with the correct plan gives the harness-only answer in 36 of 36 tasks and the gold answer on gold labels in 36 of 36. `--self-check-only` passed (2026-12-04, after registration edits). A scratch smoke run of the full analysis on version 31's HL rows of the 36 tasks relabelled as HA reproduced HL − d1 on the comparison tasks (+10.4167 points, 11 / 8 / 5, p = 0.361523, STOP) and printed HL − d1 on 40 tasks +7.5000 (p = 0.277405); HA − d1 on 40 tasks with label_independent as wrong gave −1.2500 there.

**Session and cost [Src: `tools/ha_cost.py`].**
- **Session `ha-a`:** kernel `bnnguynhu/rlm-feasibility` (private), output `ha/`, **144 runs**, no d1 runs.
- **Cost model:** per (task, seed), the time of the first root turn of its HL run in version 31 stands in for one planner call (one request to the same server; the HL turn has a longer prompt and reply); overhead 282.6 s (mean non-worker time of versions 27–31); upper bound = overhead + 2 × the run part.

| Session | Point | Upper bound | Cap (`--timeout`) |
|---|---|---|---|
| ha-a | 815 s = **0.23 GPU-h** (run part 533 s, mean 3.7 s per run, + overhead) | 1,348 s = **0.37 GPU-h** | 2,400 s = 0.67 h (1.78 × the upper bound; ≥ upper bound + 1,020 s) |

- **Quota** (`kaggle quota`, read-only, 2026-12-04 08:07 +07): 15.60 of 30 GPU-h used, 14.40 left; refresh 2026-12-05 00:00 UTC. The upper bound fits.
- **Runner `run_rlm.py`:** **`25bb313be1a51c645b3cc61224e0fde1c5ad90f9c4c87d84a9109321a7d4d45a`, 154,356 bytes** (below 1 MiB, codes inline); two builds byte-identical; metadata private; pinned in `tools/ha_build.EXPECTED`. Against the draft's trial kernel (`bc536c4a…`, 154,303 bytes): 4 changed lines: 2 comments (edits A1, A5: "DRAFT 2026-12-04" → "registered 2026-12-04") and 2 lines of the plan parser (decision 2: `users` optional).

**Tools (sha256 as registered).**
- `tools/ha_build.py` `e789ec78ee1339a164d716b9af3b56902437cbb7a059ef836d4939304828278d`: pins `lh_build.py` `9e559b80…`, the lh-a runner `d46bb48d…` and `hl_build.py` `8e5cb64c…` (the codes).
- `tools/ha_analysis.py` `23f542a4ebed0eb5ae93486335f84ea25c490b81a3f80c6bcbda2ad2e7c752a0` (pins `hl_prepare.py`, `hl_build.py`, `lh_build.py`, `kb_analysis.py`, `stepa_analysis.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `kernel/run_rlm.py`, `ha_build.py`, `ha_cost.py`, `ha_mde.py`, `power_mde.py`); `tools/ha_cost.py` `89d15f7be12d9710156f5d46cd7745afe7134a29e3fa3c792087bf53752b6b2e`; `tools/ha_mde.py` `2de3019b46a8c6eab74c006447e4de3b3c2a95b54857da7ef19672e0fb572bec`; `tools/ha_mock_openai.py` `ab4a1fd9b1e9379ca8d8ddd0ecd65c52e3293615a84c386ba8a25135281f603f` (mock server; logs counts and settings only).
- `tools/test_ha.py` `bdceaf00a376aa53b8b11e397b251fde82ed5399fdf5576a9b17eccdcead329e`: **13 / 13 pass**: build (base, < 1 MiB, identical builds, sha256 = `EXPECTED`, codes = HL's, prompt without label or question); session list (144 ids, arms, cap); parser on valid / fenced / missing-"users" (→ []) / broken / missing "operation" or "labels" / unknown-label / repeated / wrong-count / bad-user / "other" plans; executor on synthetic text (three comparison outcomes, ties, users filter, unknown, two refusals); the 36 real tasks (gold and harness-only answers, 18 / 24 and 1 / 12 when scored); mock dry run of 6 runs (correct plan on two seeds, fenced plan, broken JSON, unknown label, "other": statuses, responses, scores; one request per run with the planner prompt, the root prompt and the run's seed and settings) and with one window's codes removed (`infra_error`); decision, infrastructure and plan-correctness functions; the cost.

**Command** (from `experiments/rlm-repro/`; once, after the session): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --ha outputs/ha/ha/results.jsonl --out outputs/ha_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`. A crash before any output allows one re-run, recorded as a deviation.

**Limits.**
- **The harness knows OOLONG's format and the task's operations:** it splits lines by "|| Instance:", reads the label set from the first line and implements the four operations; the rules use no gold but are specific to this dataset.
- **Labels shared across tasks:** every task and seed of a window uses the same labels (arm HL's), so the 4 seeds of HA vary only in the plan; label errors are correlated across tasks.
- **The planner sees no context:** it cannot handle a question outside the defined operations (there is none among the 36 tasks, and month or date-range scopes are not defined); the 4 label_independent tasks are outside the scope and not scored in the tests (counted as wrong in the descriptive 40-task comparison, decision 4).
- **Another session for the control:** d1 from versions 27/28; no drift sample in this session (decision 3). The 10 sampled d1 runs of version 29 (lh-a) and the same 10 of version 31 (hl-a) agreed with versions 27/28 in fully correct status in 20 of 20 runs ([results/labelling-helper.md](../results/labelling-helper.md), [results/harness-labelled-context.md](../results/harness-labelled-context.md)); too few to bound the drift.
- **Power:** MDE about 18.3 points on the primary test and 13.4 on the secondary, without noise between sessions; a STOP can occur even if the method helps.
- **The labels are wrong in part:** about 81.0% accurate on readable items, 11.7% "unknown"; with the correct plan the pipeline reaches 75.0% of comparison and 8.3% of count_one tasks; a wrong plan is right only by chance, so HA is not expected above these shares [Syn].
- **The labelling cost is not spent in the session** (replay; one labelling per window; a real harness labels again for each task).
- **Sample:** Qwen3-4B, trec_coarse 16K, 2 context windows; post hoc motivation (after version 31).

### Planner + harness executor: replication at 131K (family "planner + harness executor"; one Kaggle session) — REGISTERED 2026-12-07
**Approved by project lead 2026-12-07, commit ff48b4f**, with ONE Kaggle push only: session **ha131-a** (kernel `bnnguynhu/rlm-feasibility`, private, `--timeout 2400`, runner `a154f2c9…`; 156 HA runs, the planner on the 39 tasks × 4 seeds, the executor on the 20 K131 label sets). A rejected push is not retried. Any further push needs its own approval.
**Status:** drafted on the project lead's order of 2026-12-04, after the result of "Planner + harness executor" (`b2d8cb1`, GO, +26.0417 points) and the robustness check across label sets (`8326677`). The draft was checked by the project lead, who decided four points on 2026-12-07 (below); registered 2026-12-07. No run of arm HA at 131K existed at registration. The Kaggle push needs the project lead's approval.

**Decisions of the project lead (2026-12-07) on the draft.**
1. **No single label set:** for each (task, planner seed) the executor runs on **all 20 K131 label sets** of the full-coverage replay (W0–W3 × seeds 1001–1005; repeated questions merged as P0; "unknown" counts for no label). HA's task score = mean of fully correct over 20 sets × 4 seeds. The draft had proposed W0 seed 1003 as the single set (the first set never used as a line's label) before this change.
2. **The 2 argmin tasks** whose gold answer the rule does not reproduce (a tie under the gold labels) are left out of the tests, as in the K131 confirmation: primary on 25 comparison tasks, secondary on 37 tasks with a counting rule. The planner still runs on all 39 tasks × 4 seeds = 156 runs.
3. **Overlap with S1:** both counts are stated with their sets (Limits).
4. **No d1 sample** in this session; the control's weak reproducibility evidence is stated under Limits.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. The control (Step A-131K depth 1) comes from versions 11 and 12, with every depth-1 patch on. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].**
- At 16K, HA − d1 on the 24 comparison tasks was +26.0417 points (p = 0.041624, Holm 0.047134, GO; [results/planner-harness-executor.md](../results/planner-harness-executor.md)). Across the 20 S1 label sets HA stayed above d1 in 20 of 20 sets (from +9.3750 to +34.3750 points) [Src: same file, robustness section].
- **The question:** does the result hold on longer windows (131,072 tokens, 3,182 lines per window instead of 388), with new tasks and windows, averaged over all 20 stored label sets?

**Data facts checked on 2026-12-04 (read-only; counts only) [Src: `tools/ha131_build.py`, `tools/ha131_analysis.py --self-check-only`].**
- **Tasks:** the 40 tasks of task set `h131k` (shard `validation-00007-of-00009`, context length 131,072; 2 windows of 3,182 data lines, 5,075 units). By `scope_rule`, 39 have a counting rule: compare_two 21 (12 over all lines, 9 over named users), argmax 3 (1 all, 2 users), argmin 3 (1 all, 2 users), count_one 12 (all lines); 1 label_independent task (not run).
- **Gold under the rule:** `answer_of` on the gold labels gives the gold answer in 37 of the 39 tasks; in 2 argmin tasks (named users) it gives a tie. **Test scopes (decision 2):** 25 comparison tasks (compare_two 21, argmax 3, argmin 1) and 37 tasks (+ count_one 12), = the tasks of the K131 confirmation [Src: [results/answer-driven-subcalls-k131.md](../results/answer-driven-subcalls-k131.md), "Tasks"].

**Label sets and their usage history [Src: `tools/ha131_build.usage_history`].**
- **Source:** `outputs/labelcheck/fc/labelcheck/replies.jsonl` (sha256 `fcd7aa49…`), the 20 K131 sets in `tools/ads_sim.REPLY_ORDER`; each set gives one reply item to each of the 5,075 units (10,160 requests over the 20 sets, 0 errors).
- **Earlier use:** the only analysis that parsed K131 replies is "Answer-driven sub-calls: confirmation on K131" (`tools/ads_k131_confirm.py`); `tools/fc_gate.py` only counted parse outcomes. The largest number of in-scope lines of one unit in its 37 tasks is 8, so B-all used replies 0–7.

| Index | Set (batching, seed) | Earlier use as a line's label | Earlier use as a vote |
|---|---|---|---|
| 0 | W0, 1001 | P0 / P1 / P2 / B-all first line (**P0 = 19 of 25** comparison tasks) | — |
| 1–3 | W1–W3, 1001 | B-all, lines 2–4 of a repeated unit | P3 / P4 re-ask |
| 4 | W0, 1002 | B-all, line 5 | P3 / P4 re-ask (k = 4) |
| 5–7 | W1–W3, 1002 | B-all, lines 6–8 | — |
| 8 | W0, 1003 | none (**proposed as the single set in the draft of 2026-12-04**, before decision 1) | — |
| 9–19 | W1–W3, 1003; W0–W3, 1004–1005 | none | — |

- **Reading [Syn]:** 8 of the 20 sets entered the K131 confirmation; with all 20 sets averaged, no set is chosen after seeing its labels.

**Arm HA at 131K [Src: `tools/ha131_build.py`].**
- **Runner:** the registered ha-a runner of version 32 (`25bb313b…`, built by `tools/ha_build.py` `e789ec78…`) with three text edits:
  - **K1:** `HA_CODES` is replaced by `HA_SET_CODES`, the codes of the 2 K131 windows for each of the 20 sets in REPLY_ORDER ("012345u", keyed by the sha256 of each window's unlabelled text); `HA_CODES = HA_SET_CODES[0]` (W0 seed 1001), so the row's own `response` and `score` use set 0;
  - **K2:** session `ha131-a` (task set `h131k`, the 39 tasks, output `ha131/`, cap 2,400 s);
  - **K3:** in `ha_run_one`, the same plan is executed on each of the 20 sets: row fields `ha_set_scores` (20 scores of the runner's scorer), `ha_set_status` (20 characters: answer / tie / no plan) and `ha_sets_label_ok` (1 iff every set has codes for the window, else `ha_label_ok` = 0 and the row is `infra_error`); the log line adds the number of sets scored 1.0.
- Planner prompt (`e6faff48…`), parser (`users` optional), executor (`ha_execute`, `ha_answer`), answer format and scorer are byte-identical to version 32's.
- **Planner:** unchanged (one call of Qwen3-4B-Instruct-2507 per run; root sampling settings; the run's seed; the root prompt with no context).
- **Scope:** the 39 tasks with a counting rule × seeds 1–4 = **156 HA runs**; run ids `<task>_d1_L20000_s<seed>_HA`.

**Control.**
- **d1 (existing):** the Step A-131K depth-1 runs of versions 11 and 12 (library prompt, all patches, cut 20,000, 12-turn cap, max-model-len 65,536, two sessions; [results/stepA131k.md](../results/stepA131k.md)). On the 39 tasks: 156 runs, 145 ok and **11 stopped by the soft 900 s task timeout**, counted with their recorded score (wrong), intention to treat; 7 sub-call context overflows at 65,536 tokens in the 40 tasks.
- **Fully correct (reproduced by the self-check):** 55 of 160 on the 40 tasks (34.4 points, as recorded); **51 of 100 on the 25 comparison tasks** and 0 of 48 on count_one.
- **d1's task score:** mean of fully correct over its 4 seeds.

**Tests.**
- **Task score:** HA = mean of fully correct over 20 sets × 4 planner seeds (80 values); d1 = mean over 4 seeds; difference per task = HA − d1 (a multiple of 1/80).
- **Test:** exact two-sided sign-flip test with the task as the unit on the per-task differences (exact on the 1/80 grid; `tools/stepa_analysis.exact_p`); intention to treat.
- **Primary:** **HA − d1 on the 25 comparison tasks**. **Secondary:** **HA − d1 on the 37 tasks**. **Holm** over the two at α = 0.05, in the script (`tools/label_check_analysis.holm`).
- **Decision:** **GO** iff the primary test is rejected under Holm with HA above d1; else **STOP** ("no difference ≥ the MDE", not "no effect").
- **Data rule:** a task enters a test only with all 4 seeds of both arms; excluded tasks are listed.
- **Infrastructure rule** (decision 1 of 2026-12-04): an HA row with a status other than "ok", without `ha_label_ok` = 1 or without 20 set scores makes the session INVALID; no test is read. The analysis also re-executes every row's plan on the 20 sets and stops if a set score differs from the row's.
- **MDE** [Src: `tools/ha131_mde.py`, `outputs/ha131_mde.txt`]: **18.0 points at 25 × 4** (Monte Carlo SE 0.2) and **13.3 points at 37 × 4** (SE 0.1), from `ha_mde.py`'s binary model (one fully correct value per task and seed). **A conservative reference only:** the 20-set mean has a different variance (label-set noise is averaged; plan noise is not), and the model is fitted to 16K depth-0 data (d1 at 131K: 51.0% on the 25 comparison tasks).

**Descriptive (no decision, no Holm).**
- **Per set** (as the 16K robustness table): comparison fully correct of 100, count_one of 48, HA − d1 (binary per run) with its exact p; **W0 seed 1003 separately** (the draft's set); min / median / max over the 20 sets; number of sets with HA − d1 ≥ 18.0 points, above d1, and with p < 0.05.
- HA − d1 on count_one; on the 27 comparison and 39 tasks with the 2 tie tasks.
- **Plan quality:** plan status counts (ok / unparsable / invalid / other / no reply) and plan correctness against the task type (metadata, no gold), per group; fully correct (run × set) with a correct and with a wrong plan.
- **Agreement** of HA's answer with the harness-only answer of the same set (run × set); harness-only (correct plans) by question type over the 20 sets.
- **Cost and time:** planner tokens and wall time per run; d1 completed sub-calls and wall time per run (on the 39 tasks: mean 474.6 sub-calls and 286.3 s, median 103.1 s); the harness's labelling cost per window from the replay rows, mean over the 20 sets: about 269 and 239 requests and 13,158 and 11,662 completion tokens for the two 3,182-line windows (not spent in the session; one labelling per window and set).
- Fully correct by question type for d1 and HA.

**Self-checks** (`tools/ha131_analysis.py`; stop on failure, exit 2): pinned files; the d1 runs reproduce 55 / 160, 51 / 100 and 0 / 48; the 39 tasks equal `HA131_TASKS` and the runner's `HA_TASKS`; the runner's `HA_SET_CODES` equal the 20 sets rebuilt from the replay; the executor of the built runner with the correct plan on the gold labels equals `answer_of` on the gold labels in 39 of 39 tasks (gold 37, tie 2); **K131 set W0 seed 1001 with the correct plans reproduces P0 (19 of 25, 0 of 12)**; **S1: version 32's plans on the 20 S1 sets, through the same 20-set functions, reproduce the 16K robustness table (W0 = 72 of 96 at all 5 seeds; total 1,396 over the 20 sets; set 0 = version 32's score in 144 of 144 runs)**. `--self-check-only` passed on 2026-12-07.

**Session and cost [Src: `tools/ha131_cost.py`].**
- **Session `ha131-a`:** kernel `bnnguynhu/rlm-feasibility` (private), output `ha131/`, **156 runs**, no d1 runs.
- **Cost model:** per run, version 32's worker time divided by its 144 runs (0.791 s; the 20-set executor adds CPU counting only); overhead = mean (359.0 s) and largest (741.0 s) non-worker time of versions 27–32; upper bound = largest overhead + 2 × the run part.

| Session | Point | Upper bound | Cap (`--timeout`) |
|---|---|---|---|
| ha131-a | 482 s = **0.13 GPU-h** (run part 123 s + overhead) | 988 s = **0.27 GPU-h** | 2,400 s = 0.67 h (2.43 × the upper bound; ≥ upper bound + 300 s + 1,020 s) |

- **Quota** (`kaggle quota`, read-only, 2026-12-07 06:35 +07): 0.00 of 30 GPU-h used, 30.00 left; refresh 2026-12-12 00:00 UTC. The upper bound fits.
- **Runner `run_rlm.py`:** **`a154f2c93e8892ff766bd5708293a1db02efd7e7645d9f54c2ef2a7451db1674`, 284,667 bytes** (below 1 MiB; 20 sets × 2 windows inline); two builds byte-identical; metadata private; pinned in `tools/ha131_build.EXPECTED`. Against the draft's trial kernel (`e729dc64…`, 160,009 bytes; rebuilt from the draft's rule and matched): 18 changed lines: 2 comments of edit K2 ("DRAFT 2026-12-04" → "registered 2026-12-07"), the codes line (one set → `HA_SET_CODES` + `HA_CODES = HA_SET_CODES[0]`), 9 inserted lines of edit K3 and the log line.

**Tools (sha256 as registered).**
- `tools/ha131_build.py` `fda8585b9ba8024be0d47c88819cb9f04ba7dbf2bf5a382f4e9add3a06b42ec6`: pins `ha_build.py`, `fc_prepare.py`, `ads_sim.py`, `sf_analysis.py`, `strategy_analysis.py`, `subcall_repeat_analysis.py` and the replies file.
- `tools/ha131_analysis.py` `7fa4e3988ec798425c3bb0c27a2384a8672c7de5b36a209a99b0523cbbc35d82` (pins `ha_build.py`, `ha_analysis.py`, `stepa_analysis.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `kb_analysis.py`, `kernel/run_rlm.py`, `ha131_build.py`, `ha131_cost.py`, `ha131_mde.py`); `tools/ha131_cost.py` `50a70a2d667be8189aed344bb94137a1337b9d5544c4055ef72ab73a01e54a13`; `tools/ha131_mde.py` `55f40fb51bde720f0c46fcb8c6a604b3316de720414a16e1a24633f350748147`; mock server `tools/ha_mock_openai.py` (registered with version 32).
- `tools/test_ha131.py` `32a41e94715fcc813a50093adfa1ccf5ca781d05349034c2f16ae0e950f29641`: **11 / 11 pass**: build (only K1–K3; prompt, parser, executor and scorer identical; < 1 MiB; identical builds; sha256 = `EXPECTED`); session list (156 ids); usage history (replies 0–7; index 8 = the draft's set); codes (20 distinct sets × 2 × 3,182; repeated units share a code; set 0 = `HA_CODES`); the 20-set task score on synthetic data (means, effect, exact p 0.5 on the 1/80 grid; one set = `stepa_analysis.compare`); `--self-check-only`; the full analysis on 156 synthetic rows (exit 0; set scores re-executed 156 / 156); mock dry run of 5 runs (set scores = the executor on each set; broken JSON and "other" → 20 zeros); one window removed from set 5 only (`infra_error`); cost. `tools/test_ha.py` still 13 / 13.

**Command** (from `experiments/rlm-repro/`; once, after the session): `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha131_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --ha outputs/ha131/ha131/results.jsonl --out outputs/ha131_analysis.txt`, with stdout, stderr and exit code kept in `outputs/`. A crash before any output allows one re-run, recorded as a deviation.

**Limits.**
- **The harness knows OOLONG's format and the defined operations:** it splits lines by "|| Instance:", reads the label set from the first line and implements four operations; the rules use no gold but are specific to this dataset.
- **Label sets shared across tasks and seeds:** every task and seed uses the same 20 sets, so label errors are correlated across tasks; the 4 seeds vary only in the plan. 8 of the 20 sets (indices 0–7) entered the K131 confirmation (P0's set gave 19 of 25 there).
- **The control comes from another session and another configuration:** d1 from versions 11 and 12 (two sessions, max-model-len 65,536 instead of 32,768; **11 of 156 runs stopped by the timeout**, counted as recorded; 7 sub-call overflows). The only reproducibility evidence for these runs is the version-21 determinism sample: **6 of 8 depth-1 runs identical** (14 of 16 overall), with the mismatches explained post hoc by the 900 s boundary and concurrent sub-call batches [Src: [results/read-budget-128k.md](../results/read-budget-128k.md)]. No d1 sample in this session (decision 4); session effects cannot be separated from the arm effect.
- **Overlap with S1 (two counts, two S1 sets):** **606 of 694** distinct questions of the earlier S1 set (747 units) recur at 131K ([results/answer-driven-subcalls-k131.md](../results/answer-driven-subcalls-k131.md), Limits); over the full-coverage S1 set (776 units) the count is **630 of 719**. The planner sees only the question, so the 131K planner inputs are partly of the same kind as at 16K, although the 131K tasks and windows are new.
- **The 2 argmin tie tasks** are run but not tested (decision 2); the label_independent task is not run.
- **Power:** MDE 18.0 / 13.3 points from a binary model (a conservative reference for the 20-set mean), without noise between sessions; a STOP can occur even if the method helps.
- **The labelling cost is not spent in the session** (replay; one labelling per window and set; a real harness labels again for each task).
- **Sample:** Qwen3-4B, trec_coarse at 131K, 2 windows; post hoc motivation (after version 32).

### Majority labels in the harness (offline) — REGISTERED 2026-12-09
**Approved by project lead 2026-12-09, commit c7d5fa1**, with the decisions below: one offline run of `tools/mv_analysis.py` (run file `b7824c11…`) after this approval is pushed; no GPU, no Kaggle push.
**Status:** drafted on 2026-12-09; the project lead decided the four open points of the draft on 2026-12-09 (below); registered 2026-12-09. An offline re-execution of stored plans on stored labels: no GPU, no Kaggle session, nothing sent to a model. No V4 value existed at registration: the analysis script refuses to compute one while `DRAFT = True`, and only `--self-check-only` was run (below).

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used here. The d1 controls are those of the registered HA tests: versions 27/28 at 16K and Step A-131K (versions 11 and 12) at 131K. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Decisions of the project lead (2026-12-09) on the draft.**
1. **Rule B:** GO iff T1 (131K, V4 − HA 20-set mean, 25 comparison tasks) is rejected under Holm with V4 above HA.
2. **Majority rule as drafted:** "unknown" is not a vote; a tie for the top count, or no readable label, gives "unknown". Added as descriptive: the share of "unknown" lines and the label accuracy of V4 and of each input set W0–W3 seed 1001.
3. **Holm over {T1, T2} only** (131K). T3 and T4 (16K) are descriptive only, with no decision.
4. **`--self-check-only` on the real data before registration;** it must reproduce 1,396 (16K), 63.8 (131K), 47 / 96 and 51 / 100, else stop. Passed (below).

**Why [doc].**
- **HA's accuracy is the label sets' accuracy:** with a correct plan in every run, HA's accuracy equals the accuracy of the labels counted in code. At 131K it varied with the label set: 56–76 of 100 comparison runs; the 5 W0 sets gave 76 and the other 15 gave 56–60 [Src: [results/planner-harness-executor-131k.md](../results/planner-harness-executor-131k.md), "Per label set"].
- **The question:** does a label that is the majority over several labellings of the same line (4 batchings, about 4 times the labelling cost) give HA a higher accuracy than a single labelling?
- **Prior evidence:** voting over batch compositions in the sources searched; effects at the level of counts are untested there [Src: [method-prior-work.md](method-prior-work.md), "Splitting responsibility: prior evidence"; not read by the agent, Unv].

**What has been seen [obs].** The four input sets were looked at one by one; their majority combination has never been computed.
- **The four input sets:** W0–W3 at seed 1001 (REPLY_ORDER indices 0–3) of both sets, S1 (16K) and K131 (131K).
- **Use as single sets:** each has been used and its HA result read:
  - **131K, comparison of 100:** W0 76, W1 60, W2 60, W3 60 (version 33).
  - **16K, comparison of 96:** W0 72, W1 60, W2 72, W3 80 (version 32's plans, post hoc robustness).
  - **K131 index 0:** it was P0's set (19 of 25), and indices 1–3 entered B-all and the P3 / P4 re-asks of the K131 confirmation.
- **Never computed:** no line-level or answer-level result of the per-line majority over these four sets has been computed, for S1 or K131. The cross-partition voting of 2026-11-30 voted over the replies of its own session (`bnnguynhu/rlm-voting-131k`) on the single-question units of the Step A-131K and read-budget runs, not over the full-coverage replay. Its 16K counterpart (exploratory A) voted over 20 replies of the R1-keyed robustness batchings [Src: [results/voting-131k.md](../results/voting-131k.md); [results/r1keyed-robustness.md](../results/r1keyed-robustness.md)].
- **Label accuracy of the input sets:** the K131 sets' label accuracy on all lines has not been computed (the 16K values are in [results/planner-harness-executor.md](../results/planner-harness-executor.md), robustness section).
- **Consequence [Syn]:** the design is not blind to its inputs' single-set results. V4's inputs (seed 1001, the first four sets in REPLY_ORDER) are fixed by their position, not by those results.

**Arm V4 (offline) [Src: `tools/mv_analysis.py`].**
- **Labels:** each unit's label = the plurality over the 4 items of W0–W3 at seed 1001 of the full-coverage replay, counting readable labels only. A tie for the top count, or no readable item, gives "unknown", counted for no label as in the executor. Units of repeated questions keep one label per unit, as in the registered codes.
- **Plans and executor:** the stored plans are unchanged: version 33's 156 plans at 131K and version 32's 144 at 16K. The registered executor (`ha_execute` of the built ha131-a runner, byte-identical to version 32's) runs each plan once on the V4 codes, and the runner's scorer scores the answer.
- **Labelling cost:** 4 times one set's labelling. The script prints the 4 input sets' requests and completion tokens per window (descriptive); as a guide, the 20-set means are about 39 requests per 388-line window at 16K and 239–269 per 3,182-line window at 131K [Syn].
- **Task scores (fully correct):**
  - V4 = mean over the 4 planner seeds (one label set; grid 1/4);
  - HA = mean over 20 sets × 4 seeds (as registered at 131K; post hoc at 16K; grid 1/80);
  - d1 = mean over 4 seeds.

**Tests (task as the unit; exact two-sided sign-flip test on the common grid, `tools/stepa_analysis.exact_p`; intention to treat).**

| Test | Length | Tasks | Contrast | Role |
|---|---|---|---|---|
| **T1** | 131K | 25 comparison | V4 − HA (20-set mean) | **primary**; Holm over {T1, T2} |
| T2 | 131K | 25 comparison | V4 − d1 (Step A-131K) | secondary; Holm over {T1, T2} |
| T3 | 16K | 24 comparison | V4 − HA (20-set mean) | descriptive (no Holm, no decision) |
| T4 | 16K | 24 comparison | V4 − d1 (versions 27/28) | descriptive (no Holm, no decision) |

- **Decision:** **GO iff T1 is rejected under Holm over {T1, T2} at α = 0.05 with V4 above HA**; else **STOP** ("no difference ≥ the MDE", not "no effect"). The script prints the exact p and the Holm-adjusted p of T1 and T2.
- **Descriptive (no decision):**
  - per length, for V4 and each input set W0–W3 seed 1001: unknown lines (share), label accuracy on all lines against the labelled text, and comparison and count_one fully correct;
  - V4's unit counts (ties, all unknown);
  - the labelling cost of the 4 input sets (requests, completion tokens per window) against one set.
- **Data rule:** all tasks and seeds of both arms are present by construction (stored rows); a missing row stops the analysis (self-checks).

**MDE [Src: `tools/mv_mde.py`, output `outputs/mv_mde.txt`].**
- **Model:** a simulation with no data input (2,000 replicates per cell, seed 20261209). It uses only the recorded arm means: HA 63.8 and d1 51.0 points at 131K (25 tasks), 72.7083 and 48.9583 at 16K (24 tasks).
- **Per task:**
  - p ~ Beta with HA's mean and dispersion κ ∈ {0.5, 1, 2};
  - HA = Binomial(20, p) / 20;
  - V4 = Bernoulli(p + δ);
  - d1 = Binomial(4, q) / 4, with q ~ Beta with d1's mean.
- **Holm levels:** with Holm over two tests, T1's level lies between 0.025 (tested first) and 0.05 (tested second).

| Contrast (power 0.80) | Level 0.025 | Level 0.05 | False GO at δ = 0 (0.025 / 0.05) |
|---|---|---|---|
| **T1: V4 − HA, 131K** | **20.9–22.8 points** | 19.1–20.2 | 0.011–0.018 / 0.020–0.033 |
| T2: V4 − d1, 131K (total difference) | 35.3–36.2 (not reached for κ = 0.5) | 32.9–35.4 | – |
| T3: V4 − HA, 16K (descriptive) | 18.6–18.7 (not reached for κ = 0.5) | 16.6–17.5 | – |
| T4: V4 − d1, 16K (descriptive, total difference) | 36.9–39.4 | 34.5–36.3 | – |

- **A reference only [Hyp]:**
  - the model treats the 20 sets as independent given p, and V4 as independent of HA. The real V4 is built from 4 of the 20 sets and the W0 sets are identical at 131K, so V4 − HA has less noise than in the model (the MDE is conservative);
  - there is no session noise;
  - V4 starts at HA's mean, so the MDEs of T2 and T4 are total V4 − d1 differences.
  - For comparison, the registered binary-model MDE at 25 × 4 is 18.0 points (`outputs/ha131_mde.txt`).

**Self-checks (`tools/mv_analysis.py`; stop on failure, exit 2; all before any V4 value).**
- **Pins and replies:** the pinned files (`ha131_analysis.py`, `ha131_build.py`, `ha_build.py`, `ha_analysis.py`, `stepa_analysis.py`, `label_check_analysis.py`, `subcall_repeat_analysis.py`, `kb_analysis.py`, `ads_sim.py`, `kernel/run_rlm.py`, plus `ha131_build.check_pinned`) and the replies' sha256.
- **V4 inputs:** REPLY_ORDER 0–3 = W0–W3 at seed 1001.
- **131K:**
  - the 20 K131 sets rebuilt = the runner's `HA_SET_CODES`;
  - the plans re-executed on them = the rows' `ha_set_scores` in 156 of 156;
  - HA comparison 1,276 of 2,000 cells (63.8 points);
  - d1 51 of 100.
- **16K:**
  - version 32's plans on the 20 S1 sets: total 1,396;
  - set 0 = version 32 in 144 of 144;
  - d1 47 of 96.
- **Gold lines:** they equal the unit lines per window (counts only).
- **Run before registration (decision 4):** `--self-check-only` was run once on the real data, 2026-12-09 16:14 +07, exit 0, stderr empty. It reproduced 1,276 / 2,000 (63.8), 51 / 100, 1,396, 144 / 144 and 47 / 96; the gold lines per window were 3,182 and 3,182 (131K) and 388 and 388 (16K). Output in `outputs/mv_selfcheck.stdout` (`.stderr`, `.exit`, `.when`). No V4 value was computed.

**Tests (`tools/test_mv.py`, synthetic data only): 13 of 13 PASS (2026-12-09).**
- **V1–V3:** majority, ties and all-unknown; the majority set; V4 codes through `ha131_build.window_codes`.
- **T1–T2:** task means on the 1/4 and 1/80 grids; the exact p equals brute-force enumeration.
- **D1:** the decision with Holm over {T1, T2}; another family refused; Holm-adjusted p.
- **L1:** line measures and the descriptive block.
- **R1:** the run file differs only in the DRAFT line.
- **S1:** the self-check numbers.
- **E1:** end to end through `ha131_analysis.set_scores_of`.
- **G1:** the DRAFT guard.
- **M1–M2:** the MDE tool's exact p and its null simulation.

**Tools (sha256 as registered).**
- **`tools/mv_analysis.py`:**
  - pre-run file, `DRAFT = True`: `744edf23e522765b22ec3b81c6a77e7d544385a707525be54051cdbc2be3ef90`;
  - **run file**, identical except the line `DRAFT = False`: `b7824c1127cc1efe898be7eddce207167411f41994ac9dc9d3cd63e1db9408ec`.
- **The other files:** `tools/mv_mde.py` `92e86b38ba43490fa9f06db9fabd23ac011902990f39ecb749659f6cc80c5d8a`; `tools/test_mv.py` `a121f8132da26c470ed76949d2758297a165af0c9a60f857a9f67350df7c4007`; `outputs/mv_mde.txt` `5d0a8f22b0c861d219898a184c449e7ec988dd5f009e4fd3366db467d105b0eb`.

**Command** (from `experiments/rlm-repro/`; once, after the approval commit is pushed):
1. Set `DRAFT = False` in `tools/mv_analysis.py` (its sha256 must then equal the run file's).
2. Run `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/mv_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/mv_analysis.txt`, with stdout, stderr and the exit code kept in `outputs/`.

A crash before any output allows one re-run, recorded as a deviation. No change of code, threshold or rule after the result is seen.

**Limits.**
- **Not blind to its inputs:** each of the 4 input sets has been seen as a single set (16K and 131K HA results above). V4 is fixed by position, but the per-set results of its inputs are known.
- **HA's 20-set mean contains V4's inputs:** the comparator averages 20 sets, 4 of which are V4's inputs. V4 and HA are therefore not independent.
- **One fixed combination:** V4 is one combination (4 batchings at one seed). Other combinations (more sets, other seeds, weighting) are not tested.
- **The harness knows OOLONG's format and the defined operations**, as in HA. The plans are the stored ones, so the result holds for these plans only.
- **The labelling cost is not spent** (replay). A real harness labels 4 times per window, and again for each task.
- **The controls come from other sessions** (as in the registered HA tests); 630 of 719 S1 questions recur at 131K.
- **Power:** the MDEs above are from a simple model (no session noise; V4 independent of HA); a STOP can occur even if majority labels help.
- **Sample:** Qwen3-4B labels, trec_coarse, 2 windows per length; post hoc motivation (after version 33).

### Parser re-read confirmation (K131) — REGISTERED 2026-12-09
**Status:** registered on the project lead's order of 2026-12-09. **Not approved yet** (no approval commit), and the analysis has not been run. Offline: no GPU, no Kaggle, no model or planner call. **K131 replies have not been read with parser 2 before registration**; `tools/parser2_k131.py` exits 3 before reading any file while `RUN = False`.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable**; none of them is used. The d1 control is Step A-131K (versions 11 and 12), as in the registered HA 131K test. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Why [doc].** In the 20 stored S1 sets, 1,752 of the 1,787 unreadable items had a label part that matches exactly one label name (always the only 4-word name, g1) by prefix, suffix or substring. The registered parser accepts only the full name or the first word [Src: [results/majority-labels-harness.md](../results/majority-labels-harness.md), "Descriptive (post hoc): task dependence and unreadable labels", C2]. The question: does re-reading the stored K131 replies with a parser that accepts such unique matches raise HA's comparison accuracy at 131K?

**What has been seen [obs].**
- **Parser 2 was designed post hoc on S1 (16K), the development data.** On S1, with version 32's plans, it was run once as a draft and once more after the freeze; both outputs were identical.
  - **Labels:** unknown lines fell from 1,787 of 15,520 (11.51%) to 35 (0.23%), and label accuracy rose from 72.26% to 80.82%. The net error of g1 went from −1,046 to +706 (from under-counting to over-counting).
  - **HA comparison fully correct:** 1,396 → 1,528 of 1,920 cells (72.7083 → 79.5833). All 20 sets were higher; tasks were 5 higher, 2 lower and 17 equal. count_one stayed at 80 of 960.
- **Known at 131K:** all HA 131K results with the registered parser (20 sets) and the C1 line sets.
- **Not read:** the K131 replies have not been read with parser 2. The C2 classes were computed for S1 only.

**Data.**
- **Label sets:** the 20 stored K131 label sets of the full-coverage replay (REPLY_ORDER), exactly the sets of the HA 131K result.
- **Runs:** the 25 comparison tasks × 4 seeds of version 33, with their stored plans.
- **Executor:** the registered executor and scorer of the built ha131-a runner.

**Parser 2 (frozen; `tools/parser2.py`, sha256 `142429cf3105b9dbeab114955e90ed42e15de7e5ac1013e5b6be272806b8e658`).**
- **Rule:** use the registered parser (`sf_analysis.parse_r1` + `strategy_analysis.parse_label`). If an item is unreadable and the label part of its first numbered line matches **exactly one** label name, take that label; everything else stays "unknown". A match means that, after lower-casing and replacing punctuation by spaces, either string is a substring of the other (prefix, suffix or inner substring).
- **Pinned modules:** `sf_analysis.py` `a6a0a172…`, `strategy_analysis.py` `aef765f4…`, `dep_unread_descr.py` `a82be09f…` (its `classify`).

**Run order (`tools/parser2_k131.py`; any failure gives exit 2 and nothing after it is computed).**
1. **JSON check:** every line of the replay's replies file, of version 33's `results.jsonl` and of its 156 trajectory files must parse as JSON.
2. **Pins:** the pinned files, `ha131_build.check_pinned` and `parser2.check_deps`.
3. **Re-read checks:** the registered-parser re-read of each K131 set must equal `ha131_build.set_labels` and the runner's `HA_SET_CODES`, and the 156 rows' set scores must be re-executed exactly.
4. **Reproduction (mandatory, before any test):** HA-original must give 1,276 of 2,000 comparison cells (mean 63.8 points) and 13 up / 9 down / 3 tied against d1, as recorded. On a mismatch: **STOP, report, no analysis**.
5. **Tests and decision** (below).
6. **Descriptive** (below).

**Tests.**
- **Task score:** fully correct, mean over 20 sets × 4 seeds (grid 1/80); d1 = mean over 4 seeds.
- **T1:** HA-parser2 − HA-original. **T2:** HA-parser2 − d1.
- **Method:** exact two-sided paired sign-flip test, **unit = task (25)**, as in every earlier registration. Holm over {T1, T2} at α = 0.05.
- **Intention to treat:** items still unreadable stay "unknown".

**Decision.** **GO** only when all three hold; otherwise **STOP**:
- (i) T1 is rejected after Holm;
- (ii) the mean difference of T1 is > 0;
- (iii) the mean change of the task score is ≥ 0 in at least 3 of the 4 C1 line sets of the 25 tasks (9, 8, 6 and 2 tasks; the script stops if the sets differ). This keeps one cluster of tasks that share lines from deciding the result.

T2 is reported in the Holm family and does not change GO or STOP.

**Descriptive (registered, no test).**
- **Labels:** unknown lines, label accuracy and signed net error per code (sum over the 20 sets), before and after.
- **By batching:** comparison fully correct per batching W0–W3 (mean over its 5 seeds), before and after.
- **By set:** sets up / down / equal.
- **By line set:** mean change per line set.
- **count_one:** fully correct (of 960), before and after.
- **Calls:** model or network calls made by the analysis (connections are blocked and counted; expected 0).

**Tests of the tools (`tools/test_parser2.py`, synthetic data only, label names random strings generated at run time): 10 of 10 PASS (2026-12-09).**
- **P1–P3:** the registered path; class (c) accepted; the other classes refused.
- **P4:** parse2 equals an independent re-implementation on 3,000 random replies.
- **P5:** pins.
- **K1:** the guard (exit 3, nothing read).
- **K2:** the three GO conditions.
- **K3:** helpers.
- **K4:** network block.
- **K5:** the run file differs only in the RUN line.

**Tools (sha256 as registered).**
- **`tools/parser2.py`:** `142429cf3105b9dbeab114955e90ed42e15de7e5ac1013e5b6be272806b8e658`.
- **`tools/parser2_k131.py`:**
  - pre-run file, `RUN = False`: `eff1aa854f6ba16c90db591effbce5468f3f8641bc43777ed377bdef8e6f5d34`;
  - **run file**, identical except the line `RUN = True`: `1fd0da9b87dba8c878a477c2c1af09d982121edeb0cfe218499880703d147e44`.
- **`tools/test_parser2.py`:** `d48dfdc569742f2f11f5f966eafb9b9a8bdb80703fcb312b2a0c1438aeba5160`.

**Command** (from `experiments/rlm-repro/`; once, after an approval commit is pushed):
1. Set `RUN = True` in `tools/parser2_k131.py`; its sha256 must then equal the run file's.
2. Run `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/parser2_k131.py --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/parser2_k131.txt`, with stdout, stderr, the exit code and the time kept in `outputs/`.

Run exactly once; one re-run is allowed only for a crash before any output, recorded as a deviation. No change of code, threshold or rule after the result is seen.

**Limits.**
- **Dependent tasks:** the 25 tasks use only 4 line sets (2 independent components), and the task-level p treats them as independent. Condition (iii) guards against one line set deciding the result but does not correct the p.
- **Scope of the conclusion:** it holds for these tasks, these 2 windows and these 20 stored sets only.
- **Post hoc design:** the parser was designed post hoc on S1. The rule fits the reply form seen there, and at 131K the replies may take other forms.
- **Re-read only:** no new labels; the labels come from batches of 10, Qwen3-4B, trec_coarse; the plans are the stored ones.
- **No MDE:** none was computed for this test.

### Diagnosis S: systematic label errors — REGISTERED 2026-12-10
**Status:** registered on the project lead's order of 2026-12-10. **Not approved yet** (no approval commit), **not run**, and **not pushed to Kaggle**: no GPU was used. The kernel was built only to check its size and its rebuild.

**This is a DIAGNOSIS, NOT A METHOD.** The units are chosen with gold labels and with the 4B model's own past errors. No result of S can be used as a method, or as evidence for the accuracy of a method.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Question.** Do the systematic label errors found by E3 belong to the 4B model, or to the items and their gold labels? The four arms below separate model size, label definitions and batch context.

**Background [Src: [results/label-error-structure.md](../results/label-error-structure.md), "E3 results"].**
- Under parser 2, 51.14% (16K) and 60.01% (131K) of the wrong line labels come from lines that are wrong in at least 15 of the 20 stored sets.
- On those lines, a mean of 85–86% of the wrong sets give the same wrong outcome.
- The most common pair is gold g2 read as g1.

**Units (`tools/sd_prepare.py`; record `tools/sd_units.json`; ids only).**
- **Unit:** a distinct (window, question) of the full-coverage replay (`tools/fc_prepare.py`).
- **Systematic:** units whose label, read with parser 2 (`tools/parser2.py`), differs from gold in **≥ 15 of the 20** stored sets (REPLY_ORDER: W0–W3 × seeds 1001–1005). "Unknown" counts as wrong. S1 (16K) and K131 (131K) are counted separately. The tool stops unless it finds 87 (S1) and 742 (K131), the E3 counts.
- **Control:** `random.Random(20261210).sample` of the sorted units that are right in 20 of 20 sets, with the same count per set: 87 of 485 (S1) and 742 of 3,111 (K131). No matching by gold code (the K131 pool has only 265 g2 units against 373 systematic ones).
- **Gold codes of the systematic units [Src: scratch count with the E3 code, counts only]:** S1 g0 4, g1 11, g2 35, g3 15, g4 22, g5 0 (24 gold g2 with old wrong code g1); K131 g0 2, g1 81, g2 373, g3 138, g4 141, g5 7 (226).
- **Self-checks:** the parser-2 error share of the stored sets is 19.18% (S1) and 21.42% (K131), as in E3; every unit's question text equals the replay input (`kernel_labelcheck/fc_kinput.json`, sha256 checked).

**Batching (one batching for every arm).**
- The 1,658 units (systematic and control, S1 and K131, **mixed**) in sorted id order, shuffled with `random.Random(20261211)`, cut into consecutive batches of k = 10: 166 batches, the last of 8.
- 165 of the 166 batches hold both systematic and control units; 110 hold units of both lengths.
- Prompt: the R1-keyed template and the label list in the replay's order (from the replay input, sha256 checked).

**Arms (seeds 1001–1005; the replay's sampling: temperature 0.7, top_p 0.8, top_k 20, max_tokens 1024, non-thinking).**

| Arm | Model | Prompt | Requests |
|---|---|---|---|
| (a) | Qwen3-4B-Instruct-2507 (`cdbee75…`) | R1-keyed | 166 × 5 = 830 |
| (d) | Qwen3-4B-Instruct-2507 | R1-keyed with definitions | 830 |
| (b) | Qwen3-8B (`b968826d…`, fp16, TP = 2, non-thinking) | R1-keyed | 830 |
| (c) | Qwen3-8B | R1-keyed with definitions | 830 |

- **Order in the session:** the 4B server serves (a), then (d); it is stopped (whole process tree, GPU memory checked); the 8B server serves (b), then (c). 3,320 requests in all.
- **R1-keyed with definitions:** the R1-keyed template with the block "Category definitions:" plus one line "- <label>: <sentence>" per label, in label order, inserted after the label sentence (`tools/sd_prepare.def_template`). Arms (c) and (d) use exactly the same definitions.
- **Definitions:** one sentence per label, paraphrased by the agent on 2026-12-10 from the public description of the coarse classes of the TREC question classification taxonomy (Li and Roth 2002, "Learning Question Classifiers": coarse classes and their fine classes). No dataset text was copied and no gold label or dataset example was read for them. They name the labels, so they are stored in the git-ignored `kernel_labelcheck/sd_definitions.json` (sha256 `965b4e404503555950bb36dfb974f120db5adc660ad39d0644cabb400f3fc7ee`), pinned in `tools/sd_prepare.py`.

**Measures (`tools/sd_analysis.py`; descriptive, no test).** Given per arm and per parser: **parser 2 is primary** (it selected the units), and the registered parser (`sf_analysis.parse_r1` + `strategy_analysis.parse_label`) is secondary. Each measure is given for S1, K131 and pooled.
- **Unit outcome:** the majority of the 5 seeds, i.e. the code given by ≥ 3 seeds. Without a majority the outcome is "none", which is never right. An error row or a missing row gives "u" for its units at that seed.
- **sys_right:** % of systematic units whose majority equals gold.
- **sys_old:** % of systematic units whose majority equals the **old wrong code**: the most frequent non-gold outcome over the 20 stored sets ("u" included; ties go to the first code in the order g0…g5, u).
- **pair g2 → g1:** sys_right among the systematic units with gold g2 and old wrong code g1.
- **ctrl_broken:** % of control units whose majority differs from gold (no majority counts as broken).
- **Stability:** the mean over units of (count of the modal outcome over 5 seeds) / 5, and the % of units with all 5 seeds equal; systematic and control separately.
- **Per gold code:** sys_right, sys_old and ctrl_broken per code g0–g5.
- **Completeness:** requests answered without error, per arm; rows ending by length.

**Decision rule (registered; descriptive, no test; parser 2, pooled S1 + K131).**
- **fixes(X):** sys_right(X) ≥ 50% **and** ctrl_broken(X) ≤ 5%.
- **INCOMPLETE:** if any arm has fewer than 95% of its requests answered without error → report only, no decision.
- **METHOD_4B_DEFINITIONS:** if (d) fixes → register the method "label definitions in the 4B prompt" (a new registration with units not chosen by gold).
- **CASCADE:** else, if (b) or (c) fixes → design a cascade that chooses the items for the larger model **without gold**.
- **CEILING:** else, if every arm has sys_right < 30% → treat the errors as a ceiling set by the items or the gold labels, and stop the label-improvement direction.
- **NO_DECISION:** otherwise (an arm in 30–50%, or ≥ 50% with more than 5% of control units broken) → report, no decision.
- **Flag BATCH_CONTEXT** (independent of the decision): if sys_right(a) ≥ 50%, the errors depend on the batch context, and E3 is to be revisited.
- The INCOMPLETE gate and the NO_DECISION case for "≥ 50% with too many broken" were added by the agent to make the rule complete; neither changes any branch of the project lead's rule.

**What has been seen [obs].** E3 (counts, systematic shares, consistency), the parser-2 re-read of the 20 stored sets, and the full-coverage replay's replies. No reply of any arm of S exists. The 8B and the definitions have never been run on these units.

**Kernel and files.**
- **Kernel:** `kernel_labelcheck/sd_src.py` (`1d6e9eee45102e3732c694d14ff8e6dcd8e372dc79f1a271897e594eddf1bfd0`), built by `tools/sd_build.py` (`d4a633f1aa849393645894b9fa6045ca06fd2f3dbc3eb2d16cd3ac020a6abb76`) from the full-coverage replay's template: helpers copied from `kernel/run_rlm.py` of commit `5015be1`, `fill` and `r1_prompt` from `tools/sf_prepare.py`, `r1def_prompt` from `tools/sd_prepare.py`. Its `load_spec` rebuilds the 3,320 requests and stops unless their sha256 is the registered one.
- **Built kernel (outside the repository, git-ignored: dataset text and label names):** `sd_vllm.py` sha256 `2dfc5db79de75ac9446141ace8a8c96e39dbf3a67c16b37938b43297c358fa45`, **103,802 bytes** (< 1 MiB), cap **7,200 s**; private kernel `bnnguynhu/rlm-diagnosis-s`; push command `kaggle kernels push -p <folder> --accelerator NvidiaTeslaT4 --timeout 7200` (needs the project lead's approval of that push).
- **Inputs (git-ignored):** `kernel_labelcheck/sd_kinput.json` `cc9e0d09c96f205be18abd249df8f684280390177c526acf3b9134df08b01868`, `kernel_labelcheck/sd_spec.json` `9eaa0272db86a6c9004bcb2336227cfea3e1510326a33716facf102d048f6f42`.
- **Committed:** `tools/sd_prepare.py` `390c2ff6c1382bc2fd8a0f1960513985393fa37fcdb2fd1720440b1591183d67`, `tools/sd_units.json` `e5ee9eadd06f98fceed4ccff85dac917e4bae84ffac6760a1ed0268a895ba291`, `tools/sd_analysis.py` `197cd97b972ff6d38e98dedf32d1622900d1e7e181c4cd844670fc22f104639e`, `tools/test_sd.py` `16fbe6a9a097c7ae164ec2d32f18ae01f807f8e99c3f8223b36e308eede330a8` (8 of 8 PASS on 2026-12-10).
- **Analysis command (once, after the session):** `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/sd_analysis.py --replies <OUT>/labelcheck/replies.jsonl --spec kernel_labelcheck/sd_spec.json --shards '<shards glob>' --out outputs/sd_analysis.txt`.

**Resources (estimates) [Hyp].**

| Part | Point | Upper bound | Basis |
|---|---|---|---|
| Install, 4B download and start | about 265 s | about 570 s | full-coverage replay: install 57.3 s, download 71.3 s, start 129.1 s; slowest install seen 366.2 s |
| (a) + (d), 1,660 requests | about 320 s | about 480 s | replay: 0.18 s per R1-keyed request of 10 items; (d) has longer prompts |
| 8B download and start | about 320 s | about 320 s | label-check session 2: download 146.6 s, start 173.4 s |
| (b) + (c), 1,660 requests | about 600 s | about 900 s | assumed 2–3 × the 4B's time per request [Hyp]; label-check session 2 served 3,785 8B requests in 1,264.8 s |
| **Total** | **about 1,520 s = 0.42 GPU-h** | **about 2,300 s = 0.64 GPU-h** | cap 7,200 s = 2.0 h |

**Limits.**
- **Selection by gold:** the systematic units are chosen by gold and by the 4B's past errors. Arm (a) has a regression-to-the-mean component, small at ≥ 15 of 20.
- **Batch context:** arm (a) changes the batch neighbours (mixed batches of hard and easy units, both lengths) but keeps k = 10 and the template. It does not separate the neighbours from the position in the batch.
- **One family, one dataset:** the 8B is of the same family as the 4B; trec_coarse only (S1 and K131 windows).
- **Definitions:** written by hand from a public source; their wording is one choice among many.
- **Thresholds:** 50%, 30% and 5% are the project lead's fixed values, not derived from a power analysis; the measures are descriptive.

### Generalization G: HA against d1 on agnews, yahoo and spam (16K) — REGISTERED 2026-12-10
**Status:** registered on the project lead's orders of 2026-12-10 (design; then the primary set without date scopes), from the draft `docs/draft-generalization-16k.md` (not committed). **Not approved yet** (no approval commit), **not run**, and **not pushed to Kaggle**: no GPU was used. Both kernels were built only to check their size and their rebuild.

**Reliability statements:** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here. v1 has only 5 tasks; v4 is depth 0 only. The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained. Gap 1 is a hypothesis; novelty is not claimed. [Src] `CLAUDE.md`

**Question.** At 16K, does the planner + harness executor (HA) answer the comparison questions of three other OOLONG-synth datasets fully correctly more often than d1?

**Data (`tools/gen_prepare.py`; record `tools/gen_units.json`: ids, counts, window sha256, unit ids per data line; no text, no label names, no gold).**
- **Datasets and shards:** agnews (test, shards test-00028 and test-00029), yahoo (test-00020), spam (validation-00001); 16K rows only. Size and LFS sha256 of every shard are checked against `tools/oolong_inventory.json`. Each dataset has 2 windows.
- **Label sets:** `tools/dataset_config.metadata_label_set` over the dataset's 16K rows: 4, 10 and 2 labels. Codes are the index in the sorted lower-case set.
- **Task exclusion (one fixed rule, both arms):** a task is kept iff the counting rule (`subcall_repeat_analysis.scope_rule` and `answer_of`) applied to the gold labels of its labelled window reproduces the gold answer.

| Dataset | Comparison tasks kept (compare_two + argmax + argmin) | Excluded | count_one kept (HA only, descriptive) | Lines per window | Units (distinct items) |
|---|---|---|---|---|---|
| agnews | 19 | 0 | 12 | 168 | 336 |
| yahoo | 44 | 1 argmin | 5 | 204 | 408 |
| spam | 16 | 1 argmin | 12 | 266 | 530 (532 lines) |
| **Total** | **79** | 2 | **29** | | |

- **Run order:** round robin over agnews, yahoo, spam (ids sorted within a dataset); the comparison tasks first, then the count_one tasks.

**Date scopes and the task sets (fixed 2026-12-10, before any run; structural rule, the same for both arms).**
- **Why [Src]:** HA's plan holds an operation, labels and users only. The planner prompt (`HA_PLANNER_PROMPT`) offers no date field, `ha_parse_plan` keeps only "operation", "labels" and "users", and `ha_execute` filters lines by user only. On a task scoped by month or date range, HA therefore counts **all lines of the window** (or answers nothing if the planner returns "other").
- **Where the date regular expressions are:** in `tools/subcall_repeat_analysis.scope_rule` / `in_scope`, an offline tool that selects tasks, checks the gold answer and builds the correct plan for analyses. It is not in the planner or the executor. The statement of the dataset feasibility check (D3) that "the scope regular expressions (user, month, date range) do not depend on the dataset" is true of that tool, but it was wrongly listed as "no change needed" for HA (correction appended to [results/dataset-feasibility.md](../results/dataset-feasibility.md) on 2026-12-10).
- **Counts of kept comparison tasks by scope [obs]:** agnews all 14, users 5, date 0; yahoo all 44, date 0; **spam all 6, month 4, date range 6**. For comparison, S1's 24 registered comparison tasks (all 15, users 9) and K131's 25 (all 14, users 11) have no date scope.
- **PRIMARY set:** the comparison tasks scoped to all lines or to users: **agnews 19, yahoo 44, spam 6 = 69** (`tools/gen_units.json`, key `primary_comparison`). Every dataset keeps at least 5 tasks.
- **SECONDARY set (intention to treat):** all 79 comparison tasks; reported in full with the same statistic, test and conditions; it does not change the decision.
- **Date-scoped tasks (10, spam):** described alone (HA and d1 fully correct, mean d, tasks up / down / tied).
- d1 still runs all 79 comparison tasks (needed for the secondary set).

**Label list in d1's context (checked; `tools/gen_prepare.py`).**
- **Rule:** a dataset "has the list" iff the header rule of the HA runners (`ha_label_set` of the built ha-a runner) reads, in **every** window of the dataset, exactly its metadata label set (case ignored).
- **Result [obs]:** agnews yes (2 of 2 windows), yahoo yes (2 of 2), **spam no** (its header names no category list).
- **Done:** for **spam only**, the list line "The label of each instance is one of <n> categories: '<l1>', …, '<ln>'." (metadata order; the form the header rule reads, checked by reading it back) is appended to d1's instruction after a newline (runner edit N2). agnews and yahoo keep the instruction unchanged. HA's root prompt is the same as d1's, so HA's root prompt changes in the same way.
- **Planner:** the planner's user message gets the same list line from the metadata label set for **every** dataset, unless its root prompt already holds it (spam), so the line appears exactly once (runner edit N3). At S1 the planner saw the categories only inside the trec_coarse instruction.

**Arms.**
- **d1:** arm "lib" of the registered runner (the library prompt and settings of versions 27/28; 12 iterations, root max_tokens 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20, Qwen3-4B-Instruct-2507 at `cdbee75…`, depth 1, 20,000-character cut). Instruction: the dataset-neutral `_INSTANCE_INSTRUCTION`, plus the list line for spam. **R2:** the 79 comparison tasks × seeds 1–2 = 158 runs; seed 1 for every task before seed 2.
- **HA:** the generic runner (`tools/hg_build.make_generic` on version 32's ha-a; label set from metadata); planner seeds 1–4 on the 108 tasks (79 comparison + 29 count_one) = 432 planner calls. Each stored plan is executed **offline** on the 4 label sets (below) by the built runner's executor and scorer. The registered parser reads the labels.
- **Label sets (session 1):** Qwen3-4B labels every distinct item of the 6 windows with the R1-keyed prompt (k = 10, the dataset's metadata label list), in the 4 batchings **W0–W3 at sampling seed 1001** (`tools/vt_prepare.batchings`: W0 the sha256 order with the R1 salt, W1–W3 the robustness partitions with seeds 1–3); 4 × 128 = 512 requests. The registered parser (`sf_analysis.parse_r1` + `strategy_analysis.parse_label`, whole-word match; not parser 2) gives one code per data line, "u" for no label.

**Sessions.**
1. **Labelling** (`bnnguynhu/rlm-gen-labelling`, built from `kernel_labelcheck/gl_src.py`): the 512 requests. Then `tools/gen_analysis.py codes` writes the codes (git-ignored) and applies the **labelling gate**: at most 5% of the requests with an error, no reply or finish_reason "length"; on failure no runner is built and nothing is analysed.
2. **d1 and the HA planner** (`bnnguynhu/rlm-gen-16k`): `tools/gen_build.py runner --codes …` builds the runner with the W0 codes (the runner refuses a window without codes). Phases: gen_ha (432 HA runs), gen_d1_s1 (79), gen_d1_s2 (79). The runner's sha256 is recorded at build time, after session 1; today only a build with placeholder "u" codes exists, which has the same size and is not for a push.

**Primary measure, test and decision (`tools/gen_analysis.py analyse`).**
- **Infrastructure:** every HA row (not skipped) must have status "ok" and ha_label_ok = 1, else **INVALID** (no test is read). Unreadable plans, labels outside the set and operation "other" answer nothing and count as wrong (intention to treat). A d1 run that fails counts as wrong.
- **Self-check:** the offline execution on W0 must give the runner's stored score in every HA run.
- **Per task:** HA_t = share fully correct over 4 planner seeds × 4 label sets (grid 1/16); d1_t = share over seeds 1–2; d_t = HA_t − d1_t.
- **Data rule:** a comparison task enters iff it has its 4 HA rows and both d1 seeds. If seed 2 is missing for some task but every one of the 79 tasks has seed 1, d1_t uses seed 1 for every task. If more than 8 of the 79 tasks are still incomplete, or a dataset has no complete primary task → **INCOMPLETE**, no decision.
- **Statistic (primary set):** T = (1/3) × the sum over agnews, yahoo and spam of the mean d_t of the dataset's primary tasks (each dataset weighted equally; 19, 44 and 6 tasks).
- **Test:** exact sign-flip, two-sided, signs flipped **per task** with weights 1/(3 n_dataset); exact distribution by integer convolution (checked against brute force); p = P(|T*| ≥ |T|); α = 0.05.
- **GO** iff all three hold on the primary set: (i) p < 0.05; (ii) T > 0; (iii) the mean d_t ≥ 0 in at least 2 of the 3 datasets. Otherwise **STOP**.
- **Secondary:** the same T, p and conditions on the 79 tasks, reported in full; no effect on GO / STOP.

**MDE (computed before registration; `tools/gen_mde.py`, output `outputs/gen_mde.txt`).**
- **Method:** the 24 S1 comparison-task differences HA − d1 (version 32 against versions 27/28; mean 26.04 points, = 72/96 − 47/96), centred on their mean rounded to a whole point; each simulated study draws the G task counts with replacement, adds the shift δ and clips to [−1, 1], then applies the registered exact test and the three GO conditions; 1,000 simulations per δ, `random.Random(20261210)`; MDE = the smallest δ on the grid with P(GO) ≥ 80%. Spread B (d1 over seeds 1–2, as in G) is the **registered** MDE; spread A (d1 over 4 seeds) is shown for reference.

| Task set | Sizes (agnews, yahoo, spam) | MDE, spread B (registered) | MDE, spread A | Output |
|---|---|---|---|---|
| **Primary** (scope all lines or users) | 19, 44, 6 | **30 points** (P(GO) 0.800) | 26 points (0.809) | `outputs/gen_mde_primary.txt` |
| Secondary (intention to treat) | 19, 44, 16 | 21 points (0.814) | 19 points (0.800) | `outputs/gen_mde.txt` |

- **Reading:** the primary MDE (30 points) is **larger than 20 points** and larger than the difference seen at S1 (26.04 points); see Limits.
- **Monte Carlo noise:** about ±1.3 points of power at 80%; the curves are not monotone point by point (primary A: 0.809 at 26, 0.799 at 27). P(GO) at δ = 0 is 4.0–5.4% rather than the nominal one-sided 2.5%, because clipping at ±1 shifts the centred values slightly upwards.
- **Run:** `outputs/gen_mde.txt` came from `tools/gen_mde.py` before the `--sizes` option was added (sha256 `9050e77f…`; the default sizes and the code path are unchanged); `outputs/gen_mde_primary.txt` from the registered file with `--sizes agnews=19,yahoo=44,spam=6`. Both exit 0, empty stderr.

**Descriptive (registered, no test).**
- **Per dataset (primary set):** mean d, exact sign-flip p (no correction), tasks up / down / tied; HA and d1 fully correct %.
- **Per line set and component:** mean d (C1 rule of `tools/dep_unread_descr.clusters`), over every complete comparison task, each line set flagged primary or not.
- **Per label set (primary set):** T with HA on W0, W1, W2 or W3 alone.
- **Date-scoped tasks:** see above.
- **count_one:** HA fully correct share and mean score (d1 does not run them under R2).
- **Plan status:** ok / unparsable / invalid / other / no reply.
- **Labels:** accuracy against gold per set; share "u"; confusion per gold code (codes only).
- **Systematic errors (E3 type, 4 sets):** lines by w = sets wrong (0, 1, 2–3, 4); share of wrong labels on lines with w = 4 against the Binomial(4, p) reference p³; consistency of the wrong code on lines with w ≥ 2.
- **Cost (as D1):** labelling requests, completion tokens and seconds per window; planner tokens and seconds per run; d1 seconds per run (mean, median); (i) not shared (each question re-labels its window) and (ii) shared (one labelling per window divided over its questions); break-even questions per window against the mean and the median d1 run.
- **Sensitivity (primary set):** T, p and the GO conditions without the **9** yahoo comparison tasks that d1 ran in the window replication (version 15; 9 of its 10 yahoo tasks are among the primary tasks, 1 is not among the kept tasks).

**What has been seen [obs].** `results/dataset-feasibility.md` (task counts and kinds, header probe, line counts); the C1 counts of the draft; the window replication's d1 results on 10 yahoo tasks of the test-00020 windows (`results/window-replication.md`). No labelling, HA run or d1 run exists on agnews or spam, and no HA run on yahoo.

**Kernels and files.**
- **Labelling kernel:** `kernel_labelcheck/gl_src.py` (`3e41f4c0341a2beb3a8196b723380a19629be396346c9e60563ffe96c2577647`), built by `tools/gen_build.py labelling` (helpers of commit `5015be1` via `tools/fc_build.py`, pinned). Built `gl_vllm.py` sha256 `bad74aba3f84594bea2f7fd6cf0cdced429b9a918f310b73839a788d7e7e2a43`, **169,540 bytes** (< 1 MiB), cap **3,600 s**; inputs (git-ignored) `kernel_labelcheck/gl_kinput.json` `9e33f6d383330dbfd51ca54bc9ac331bfaf0622aea37d994609bee47b4f3bb67`, `kernel_labelcheck/gl_spec.json` `61cd76ae2bf3555969b6fb4458c45b3b01095efdfb02d42e167ccbf63fdcf49a`.
- **Runner (session 2):** `tools/gen_build.py runner`: version 32's ha-a text (pinned sha256 `25bb313b…`), edits N0–N4 (codes, shard groups and task sets, d1 list line, planner list line, session phases) and G1–G3. Placeholder build (codes all "u"; **not for a push**): `run_rlm.py` sha256 `b435bfeba3a0b11f5cb2a22cd737162a698f6f33607cb9bfad38abd1ef1bd5d5`, **163,327 bytes** (< 1 MiB; the real codes have the same length), cap **41,400 s**. It holds label names, so it is written only outside the repository.
- **Rule for the real runner:** after session 1 and the codes step, the runner is built with the real W0 codes; its sha256 is recorded in LOG.md and committed **before** session 2 is pushed. Just before the push the runner is built again with `--expect-sha <recorded sha256>`, which refuses (exit 4, no folder) any other runner. The push of session 2 needs the project lead's approval of that sha256.
- **Committed:** `tools/gen_prepare.py` `2cd403542e31b81f042844d0bc62e73fa22c58a91fda2e7be91b3e612f442a6d`, `tools/gen_units.json` `296f914f558c157eb8983b83ba942a1463c7ffe6ff24efc38f42c9af70c858f0`, `tools/gen_build.py` `98a44e80cfefe1c9fe555184dab5e60fa2889e0d126ec2ac6a2aed3d7ac2fc3a`, `tools/gen_analysis.py` `edf088b1171349563bdf84d9ccbcce5e5fab85568b02bb2ee05ea56966cc0946`, `tools/gen_mde.py` `f96b8c9997797e6ca90acfde660cc9e1f502c1551825c2c52f36b6cf63c3a9b1`, `tools/test_gen.py` `cf2a8073342f4aa084796782e06f2d1bc539d3905b01346e4ebcd6c66be33760` (7 of 7 PASS on 2026-12-10); MDE outputs `outputs/gen_mde.*` and `outputs/gen_mde_primary.*`.
- **Commands (once each, in this order):** session 1; `tools/gen_analysis.py codes --replies <S1>/labelcheck/replies.jsonl --kinput kernel_labelcheck/gl_kinput.json --spec kernel_labelcheck/gl_spec.json --out kernel_labelcheck/gen_codes.json`; `tools/gen_build.py runner --shards '<glob>' --codes kernel_labelcheck/gen_codes.json --out <new folder>` (sha256 recorded and committed); `tools/gen_build.py runner … --expect-sha <sha256>` just before the push; session 2; `tools/gen_analysis.py analyse --codes kernel_labelcheck/gen_codes.json --s2 <S2> --s1 <S1> --shards '<glob>' --out outputs/gen_analysis.txt`.

**Resources (estimates) [Hyp].**

| Session | Point | Upper bound | Cap | Basis |
|---|---|---|---|---|
| 1, labelling (512 requests) | about 390 s = 0.11 GPU-h | about 920 s = 0.26 GPU-h | 3,600 s | replay setup 258 s; about 0.25 s per request (items longer than trec_coarse's); upper: install 366 s, 0.6 s per request |
| 2, d1 (158 runs) + HA planner (432 calls) | about 14,500 s = 4.0 GPU-h | about 28,900 s = 8.0 GPU-h | 41,400 s | D1: mean d1 run 86.7 s at 16K (versions 27/28); planner 0.8 s per call; upper = kb-1's ratio 9.03 / 4.55 |
| **Total** | **about 4.1 GPU-h** | **about 8.3 GPU-h** | 12.5 h | |

**Limits.**
- **Dependence:** the 79 tasks rest on **11 line sets in 6 components**; yahoo's 44 tasks use only 2 line sets (all lines of each window). The task-level sign-flip treats tasks as independent, so its p is optimistic [Syn]. Condition (iii) works per dataset; per-line-set results are descriptive.
- **d1's instruction:** dataset-neutral (plus the list line for spam), unlike S1's trec_coarse instruction; d1's configuration matches S1 except for that instruction.
- **d1 seeds:** only 2 (S1 had 4), so d1_t is noisier (grid 1/2).
- **Power: the primary MDE is 30 points (> 20).** Only an effect larger than the one seen at S1 (26.04 points) would be found with 80% probability. A STOP therefore means "no effect of 30 points or more found", not "no effect"; spam enters the primary with 6 tasks.
- **HA has no date scope:** the primary set leaves out the 10 date-scoped comparison tasks of spam (and 6 of its 12 count_one tasks are date-scoped too), so spam enters the primary with only 6 tasks and the conclusion does not cover date-scoped questions. Extending the plan with a date scope is future work, not part of G.
- **Prompt wording:** the R1-keyed template says "questions", while agnews, yahoo and spam items are news texts, questions with answers, and messages. It is kept unchanged as at S1.
- **Seen data:** d1's results on 9 of the yahoo comparison tasks are known (window replication); sensitivity 1 drops them.
- **Label set source:** the metadata label set is the dataset's label vocabulary over its 16K rows (the shards have no label-name column). It is the same for every window; no line-level label reaches HA or d1.
- **Scope of the conclusion:** one length (16K), three datasets, 2 windows each; one model (Qwen3-4B).

#### Amendment 1 (2026-12-10): codes step, label case (deviation, approved by the project lead)
- **Defect [obs]:** after session 1, the registered codes step (`tools/gen_analysis.py codes`, run once, `outputs/gen_codes.txt`) gave "u" for every agnews and yahoo line (744 of 1,276 lines in each of W0–W3; spam 0 of 532). `parse_codes` passed the dataset's label list as stored, with capital letters for agnews and yahoo, to the registered parser, which lower-cases the reply and matches the label strings as given (`tools/strategy_analysis.labels_in`). trec_coarse (6 labels) and spam labels have no capital letter. `tools/test_gen.py` used lower-case made-up labels and did not catch it.
- **Fix:** one line in `parse_codes`: the label list given to the registered parser is lower-cased (`str.lower`), as the parser lower-cases the reply. The registered parser (`tools/sf_analysis.parse_r1`, `tools/strategy_analysis.parse_label`) is unchanged; `tools/gen_prepare.line_codes` already maps a label to its index in the sorted lower-case set. `tools/gen_analysis.py` sha256 `3ef8b050eedd9ba244ab8ba0e96f6778eb29c16743bf1e1d3741e1a3e7bce0f6` (was `edf088b1…`).
- **Planner → executor path [obs]:** no defect. `ha_parse_plan` lower-cases both the plan's labels and the window's label set; `ha_execute` maps labels to codes in the sorted lower-case set; the score (`oolong_synth_score`) also accepts a case-insensitive match of the answer.
- **Test:** `tools/test_gen.py` N5 (sha256 `9fe6cc5eee5d35496f7c33987ac424bcba054e2e02ffc586953111c88fa7db62`): made-up labels with capitals, "&", "/" and several words; `parse_codes` reads every item (the call before the fix reads none); a plan in mixed case is mapped to codes, executed and scored. 8 of 8 PASS. The trec_coarse reproduction (`tools/hg_repro_check.py`) gives output identical to `outputs/hg_repro_check.txt` (HA 16K 72 of 96, 131K 1,276 of 2,000).
- **Why the deviation is valid:** the defect is in pre-processing (reading the model's labels into codes); no HA result exists (session 2 has not run), no label was compared with gold, and no threshold, test, task set or decision rule changes.
- **Rule:** the codes step is run again **once** with the fixed file; the first output is kept (`outputs/gen_codes.txt`; its codes file moved outside the repository). Its counts of unreadable items per dataset are reported; no accuracy against gold is computed before session 2.

### Label definitions in the 4B prompt (DEF) at 131K — REGISTERED 2026-12-10

**Status:** registered on the project lead's order of 2026-12-10, from the draft `docs/draft-def-labels.md` (not committed). Not approved, not run, not pushed. Family: "planner + harness executor". Labels: [Src], [Syn], [Hyp], [OQ], [Unv]; [obs] = counted for this registration. No dataset text, gold answers, label names, model responses or prompts appear here; label codes are g0–g5.

**Reliability statements (from CLAUDE.md):** the depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here, and the d1 control is Step A-131K (versions 11 and 12). v1 has only 5 tasks; v4 is depth 0 only, and its 2,000- and 5,000-character limits were "untested". The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained. Gap 1 is a hypothesis; novelty is not claimed ([reading-list.md](reading-list.md)).

**Question.** Does the 4B labelling prompt with one definition sentence per label (arm (d) of diagnosis S) raise HA's comparison accuracy at 131K, when every line of the windows is labelled again under the design of the HA 131K result, and the planner's stored plans are executed on the new labels?

**Origin [Src].**
- Diagnosis S ([results/diagnosis-systematic.md](../results/diagnosis-systematic.md)): arm (d), parser 2, pooled S1 + K131: 55.73% of the systematic units right (arm (a) 28.35%), 2.90% of the control units broken → METHOD_4B_DEFINITIONS, which calls for a new registration with units not chosen by gold. S is a diagnosis: its units were chosen with gold labels.
- HA at 131K read with parser 2 ([results/parser-reread-k131.md](../results/parser-reread-k131.md)): HA-original = **61.0 points** on the 25 comparison tasks (63.8 − 2.8); d1 (Step A-131K) = 51.0 points.

**Intervention (fixed).**
- **Prompt:** the R1-keyed template with the definitions block, exactly as arm (d) of S (`tools/sd_prepare.def_template`, `r1def_prompt`): "Category definitions:" and one line per label, in label order, after the label sentence.
- **Definitions:** the git-ignored file `kernel_labelcheck/sd_definitions.json`, sha256 `965b4e404503555950bb36dfb974f120db5adc660ad39d0644cabb400f3fc7ee`, **not one character changed**.
- **Model:** Qwen3-4B-Instruct-2507 (`cdbee75…`), non-thinking; the replay's sampling (temperature 0.7, top_p 0.8, top_k 20, max_tokens 1024); k = 10 items per request.
- **Parser:** parser 2 (`tools/parser2.py`, sha256 `142429cf3105b9dbeab114955e90ed42e15de7e5ac1013e5b6be272806b8e658`); intention to treat: an item still unreadable stays unknown.

**Data.**
- **K131 (primary):** the 2 windows of the HA 131K result, **every line**: 5,075 units (distinct (window, question)) covering 6,364 lines [obs: `tools/fc_units.json`]. The **20 sets** of the HA 131K design: the 4 batchings W0–W3 of the full-coverage replay (508 batches of 10 each) × seeds 1001–1005 (`tools/ads_sim.REPLY_ORDER`): **10,160 requests**.
- **Plans:** the stored plans of version 33 (25 comparison tasks × seeds 1–4), executed with the registered executor (`ha_execute` of the built ha131-a runner). **No planner call.**
- **S1 (16K, descriptive only):** the same design on S1's window: 776 units, 78 batches × 20 = **1,560 requests**; stored plans of version 32; no test, no effect on the decision.
- **Total:** 11,720 requests in exactly the replay's order, keys, units and seeds (`bnnguynhu/rlm-fullcover-replay` version 1); only the prompt differs (checked by `tools/test_def.py` D1: removing the definitions block gives the replay's prompt of the same key).

**Tests and decision.**
- **Task score:** HA = mean fully correct over 20 sets × 4 seeds (grid 1/80); d1 = mean over its 4 seeds.
- **T1:** HA-DEF − HA-original, both read with parser 2. **T2:** HA-DEF − d1.
- Exact two-sided paired sign-flip test, unit = task (25 comparison tasks; `tools/stepa_analysis.exact_p`); Holm over {T1, T2} at α = 0.05.
- **GO** iff all three hold: (i) T1 rejected after Holm; (ii) T1's mean difference > 0; (iii) the mean change of the task score ≥ 0 in at least **3 of the 4 C1 line sets** (tasks with exactly the same in-scope lines, `tools/dep_unread_descr.clusters`; 9, 8, 6 and 2 tasks). Otherwise **STOP**. T2 is in the Holm family and does not change GO / STOP.
- **Reproduction check before any test:** HA-original with the registered parser = 1,276 of 2,000 cells (63.8) and with parser 2 = 61.0; otherwise STOP, no analysis.
- **INCOMPLETE:** fewer than 95% of the K131 requests answered without error → no decision.

**Descriptive (no test).**
- Label accuracy against gold and share "unknown", K131 and S1, DEF against the stored original sets (both parser 2).
- Signed net error per gold code g0–g5 (sum over the 20 sets).
- E3-type systematic share: lines wrong in ≥ 15 of 20 sets (parser 2), DEF against the original.
- Per batching W0–W3: comparison fully correct (mean over its 5 seeds), DEF against the original; sets up / down / equal.
- Results read with the registered parser (`sf_analysis.parse_r1` + `strategy_analysis.parse_label`).
- **Cost of the definitions:** the prompt is about **2.23 times longer in characters** (K131 requests: mean 1,875.5 against 841.5 characters; S1 1,850.9 against 816.9) [obs: `kernel_labelcheck/def_spec.json` against the replay's request list]. Tokens per call: input about 448 against 199 tokens (text only, ×2.25) [Unv: a local copy of the Qwen3-4B-Instruct-2507 tokenizer of unknown revision; no chat template]; output 49.4 against 48.9 completion tokens per call in S (arms (d) and (a)), 48.9 in the replay at K131 [obs]. The run measures both exactly: each reply row records `prompt_tokens` and `completion_tokens`, and a tokenize phase after the generation counts the chat tokens of the DEF prompt and of the original prompt of every request (vLLM `/tokenize`, no generation; `labelcheck/tokens.jsonl`, counts only). Seconds per request against the replay.
- **16K (S1):** HA-DEF, HA-original (parser 2) and d1 (versions 27/28) on S1's 24 comparison tasks; descriptive only.
- count_one fully correct, before and after.

**What has been seen [obs].**
- The result of S: arm (d)'s replies on 1,658 units chosen with gold labels. These units overlap the DEF data: **1,484 of the 5,075 K131 units (29.2%)** and 174 of the 776 S1 units (22.4%) were labelled by arm (d) in S (in other batches of 10, mixed by design).
- The full-coverage replay's replies (original prompt), the parser-2 re-read and HA's result at 131K with both parsers; d1 of Step A-131K.
- The definitions were written once on 2026-12-10 from the public TREC coarse-class taxonomy (Li and Roth 2002), before any reply of S existed, and are not changed after seeing S [Src: "Diagnosis S", "Definitions"].
- A resampling MDE was tried on 2026-12-10 and dropped on the project lead's order (P(GO) at shift 0 = 0.784 with the parser step's differences; the tool and its output stay uncommitted).

**Sensitivity of T1 (exact; replaces an MDE) [obs: `tools/def_sensitivity.py` → `outputs/def_sensitivity.txt`].** Holm over {T1, T2} at 0.05 rejects T1 iff p1 ≤ 0.025, or p1 ≤ 0.05 and p2 ≤ 0.025.

| Tasks changed (of 25) | p1 | Rejected under Holm |
|---|---|---|
| k tasks in the same direction, the others tied, **any magnitudes** | **2 / 2^k exactly** (only the two all-same-sign vectors reach the observed sum; checked by enumeration) | — |
| 5 same-direction | 0.0625 | no |
| **6 same-direction** | 0.03125 | only if T2 has p2 ≤ 0.025 (T1 the larger p) |
| **7 same-direction** | 0.015625 | **yes** (p1 ≤ 0.025) |

With equal magnitudes and m tasks in the opposite direction (sign-test case, full enumeration): the smallest number of tasks up for p1 ≤ 0.025 / ≤ 0.05 is 7 / 6 (m = 0), 9 / 8 (m = 1), 11 / 10 (m = 2), 13 / 12 (m = 3), 15 / 13 (m = 4), 17 / 15 (m = 5); with unequal magnitudes the answer depends on the sizes.
- **Rough reference only** [Src: `experiments/rlm-repro/outputs/mv_mde.txt`, 131K]: the power model of "Majority labels in the harness" gives an MDE of 20.9–22.8 points for its T1 at level 0.025. It has a **different structure** (one label set against the 20-set mean, a beta-binomial model with no session noise), so it is not DEF's MDE.

**Kernel and run.**
- **Inputs:** `tools/def_prepare.py` → git-ignored `kernel_labelcheck/def_kinput.json` (sha256 `0e7bac74aef1b6124cce13530009a31d4cfbd73ad5b5165ba3c95c0be8d4d456`, 569,917 bytes) and `def_spec.json` (sha256 `034f9a615a4c5c39650fc61b3d804576d764d80330e5af8a9d6fad468bbbf879`); record `tools/def_units.json`.
- **Kernel:** template `kernel_labelcheck/def_src.py` (a copy of the replay's `fc_src.py`; changes: the definitions prompt, `prompt_tokens` in each row, the tokenize phase), built by `tools/def_build.py` (helpers from `kernel/run_rlm.py` of commit `5015be1`, prompt functions from `tools/sf_prepare.py` and `tools/sd_prepare.py`, all sha256-pinned; the kernel's own rebuild must equal the request list). Built file (outside the repository, git-ignored: dataset text and label names): `def_vllm.py` sha256 **`b06f494dc6b4015528f99cda7e2a6f083cc2b2937f182c29ce009cbb96960751`**, **342,881 bytes** (< 1 MiB), cap **7,200 s**; private kernel `bnnguynhu/rlm-def-labels`; push command `kaggle kernels push -p <folder> --accelerator NvidiaTeslaT4 --timeout 7200` (needs the project lead's approval of that push).
- **Estimate [Syn]:** 0.259 s per request with definitions (S arm (d): 214.8 s for 830) × 11,720 ≈ 3,030 s, plus about 260 s set-up and about 60 s for the tokenize phase ≈ **3,350 s = 0.93 GPU-h**; upper (requests 1.5× slower) about 4,900 s = 1.36 GPU-h. The replay took 2,417 s = 0.67 GPU-h.
- **Analysis file:** `tools/def_analysis.py` (the rules above, built on `tools/parser2_k131.py`'s registered steps) is written, tested and committed with its sha256 **before** any push of DEF; the approval of DEF covers that sha256.
- **Committed:** `tools/def_prepare.py` `77ccb50559f3d038021555d0941441484bb827072289f85fe721b9eba41fecd4`, `tools/def_units.json` `e55ed258183e5c15263f27a6ce1dfb0e5b548a81ea3fbde367db6c27e5e61fe8`, `tools/def_build.py` `e1c3ab00d201f9749d3fd29719fbabd5060fb955be64e9972731d5cb884e3d11`, `kernel_labelcheck/def_src.py` `1b5a59b20d5d1d8bcbf014edea74e4b8e155892d0992d34991faeb01c2959a6d`, `tools/def_sensitivity.py` `d97147ebcc5114e5ff065315849a0e624cbf867e3d6ecefd6862eb54696cb6bd`, `tools/test_def.py` `c4ee24417e3c9212792bd134d75de4ef2e11417be5c28c0c89f7691c1c0198e2` (4 of 4 PASS on 2026-12-10).

**Limits.**
- **Task dependence (C1):** the 25 tasks use only 4 line sets (2 independent components), and the task-level p treats them as independent; condition (iii) covers this only in part.
- **Few tasks change:** in the parser step at K131, 20 of the 25 task differences were exactly 0. If DEF moves equally few tasks, a STOP only means that too few tasks changed (at least 7 in the same direction are needed for p1 ≤ 0.025), not that the definitions have no effect on labels.
- **No MDE:** the sensitivity above is in tasks, not points; "not rejected" does not mean "no effect".
- **Scope:** Qwen3-4B, trec_coarse, the 2 K131 windows, batches of 10; the planner's stored plans.
- **Overlap with S:** 29.2% of the K131 units were labelled with definitions in S (units chosen by gold); the definitions were not tuned on them, but the decision to run DEF follows from S.
- **One definition text:** one wording among many; a STOP does not rule out other definitions.
