# v5: option H, depth-0 prompt P vs. L, Qwen3-4B, 40 tasks × 4 seeds (2026-10-26/27)

**Reliability: reliable (depth 0 only; no sub-calls served; complete data, 320/320 runs).** The pre-registered confirmatory test (G2) **detected an effect: L − P = +16.9 points of fully correct answers, exact two-sided p = 0.000328.** It holds for **Qwen3-4B-Instruct-2507, 16K inputs, the 20,000-character cut and the 12-turn cap only**, and it says **nothing about depth 1, the truncation length or the iteration cap**. [Src] `LOG.md`, "Run v5 = option H"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here and are never evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, model responses or prompts from the dataset appear here; tasks appear as anonymous indices (t01–t40 by sorted task id) and windows as window 1 / window 2.

## Purpose
Test whether the depth-0 score depends on the depth-0 system prompt (the prompt part of Gap 1), as the single confirmatory test of Gap 1 at 16K. [Src] [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md) G1/G2

## Pre-registration
- **Design, test and analysis** fixed in commit `c404924` ("Pre-register and prepare option H at 40x4", 2026-10-26 19:55 +07) before any run: exact two-sided paired sign-flip permutation test on per-task seed-averaged fully correct (L − P), α = 0.05; mean score secondary; analysis script `experiments/rlm-repro/tools/h_analysis.py` (sha256 prefix `16f84fc4b06f64e9`, unchanged since). [Src] `docs/gap1-go-stop-rules.md` G2
- **Session plan and exploratory measures** fixed in commit `880bfc0` (2026-10-26 20:02 +07) before the push: one 6 h session (Kaggle limit 12 h); exploratory measures defined in `tools/h_exploratory.py`. The runner differed from c404924 only in the session-cap constant. [Src] `LOG.md`, "Option H: session plan and exploratory measures"
- Approved by the project lead on 2026-10-26; mentor review pending. [Src]

## Setup
| Item | Value | Source |
|---|---|---|
| Model | `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554`, fp16, TP=2 on Kaggle T4 ×2, `--max-model-len 32768`. Revision inferred: downloaded without a revision, and the Hugging Face commit history shows no later commit (read-only API, 2026-10-26 18:42 UTC, after the run ended) | HF API; `HANDOFF.md` §4 |
| Dataset | `oolongbench/oolong-synth` @ `81d2f8d9349f6ff329d695f9be494051e9f05cb9`, shard `data/validation-00003-of-00009.parquet`. Revision inferred the same way (no later commit, HF API 2026-10-26 18:42 UTC); the shard hash was not logged in v5. Cross-session determinism on the original 20 tasks (below) is consistent with an unchanged shard. From the next run the runner pins both revisions and logs the shard sha256 | HF API; `LOG.md` (2026-10-27) |
| Server / library | vLLM 0.8.5.post1 (V0), per-request logging on; rlms @ d04208a unmodified, runtime patches in the runner | `LOG.md`, "Depth-1 prerequisites" |
| Depth | 0 only; all sub-call tools blocked by the runner (attempts recorded) | `LOG.md:529-543` |
| **Arm P** | an **adapted** version of Zhang et al. App. C (2) "RLM with REPL (no sub-calls)" (the context-metadata line dropped, `FINAL()` replaced by the library's `answer` dict, braces doubled), `orchestrator=False`; the same prompt as v1–v4 depth 0 | `kernel/run_rlm.py` (`DEPTH0_SYSTEM_PROMPT`); `LOG.md:20` |
| **Arm L** | the library's own default prompt (`RLM_SYSTEM_PROMPT` + `ORCHESTRATOR_ADDENDUM`, `orchestrator=True`), identical to the depth-1 prompt; it describes `llm_query` and related tools, which are blocked | `LOG.md:535, 558-571` |
| Fixed settings | 20,000-character stdout cut (library default), `max_iterations=12` (shown as "Turn i/12"), root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20 | `LOG.md:536` |
| Tasks | 40 OOLONG-synth validation trec_coarse tasks at 16K: the 20 of v2–v4 plus 20 drawn with seed 20261026 from the 30 remaining; 10 held out for Phase 2 (ids only: `tools/oolong_pick_v5.json`). Answer types COMPARISON 21, NUMERIC 12, LABEL 4, USER 3; 2 context windows, 20 + 20 tasks | `LOG.md`, "Option H prepared" |
| Seeds and order | per-request seeds 1–4; task-major, per task and seed P then L | `LOG.md`, "Option H prepared" |
| Runner | `kernel/run_rlm.py`, sha256 prefix `d38636dc29bcf5e3`; Kaggle kernel `bnnguynhu/rlm-feasibility` version 5 | `LOG.md`, "Run v5" |

## Time and GPU
Pushed 2026-10-26 20:03:25 +07 (`--timeout 21600`); session 13:03:31–17:58:38 UTC = 17,706.5 s; install 303.5 s, download 39.0 s, vLLM start 115.0 s; worker 17,242.9 s (53.9 s per run); **4.92 GPU-h** (estimate 4.13–5.20). [Src] `outputs/v5/timings.json`, `env.json`; `kaggle quota`

## Completeness
320 rows, 320 unique run ids, all status `ok`: 160 per arm, 80 per seed, 8 per task; no missing runs, no `skipped_budget`, no errors; the data rules of the pre-registration did not need to be applied. [Src] `LOG.md`, "Run v5"

## Confirmatory result (G2): `h_analysis.py` output, verbatim
```
{
 "design": {
  "arm_key": "arm",
  "control": "P",
  "treat": "L",
  "seeds": [
   "1",
   "2",
   "3",
   "4"
  ],
  "depth": "0"
 },
 "tasks_complete": 40,
 "tasks_incomplete": [],
 "duplicate_runs_ignored": 0,
 "runs_with_status_not_ok": {
  "P": 0,
  "L": 0
 },
 "fully_correct_per_seed": {
  "P": {
   "1": 11,
   "2": 11,
   "3": 11,
   "4": 7
  },
  "L": {
   "1": 17,
   "2": 17,
   "3": 16,
   "4": 17
  }
 },
 "fully_correct_points_seed_averaged": {
  "P": 25.0,
  "L": 41.9
 },
 "primary": {
  "outcome": "fully correct (seed-averaged per task)",
  "effect_points_treat_minus_control": 16.9,
  "tasks_up": 21,
  "tasks_down": 4,
  "tasks_tied": 15,
  "p_exact_two_sided": 0.000328,
  "detected": true,
  "tasks_up_ids": [
   "t01",
   "t03",
   "t10",
   "t11",
   "t12",
   "t14",
   "t15",
   "t18",
   "t19",
   "t21",
   "t22",
   "t23",
   "t25",
   "t26",
   "t28",
   "t29",
   "t30",
   "t31",
   "t38",
   "t39",
   "t40"
  ],
  "tasks_down_ids": [
   "t02",
   "t13",
   "t16",
   "t34"
  ]
 },
 "secondary": {
  "outcome": "mean score (seed-averaged per task)",
  "effect_points": 16.6,
  "p_monte_carlo_two_sided": 0.000355,
  "mc_se": 4.2e-05,
  "perms": 200000
 },
 "mde_reminder": "model-based MDE at 40 tasks x 4 seeds: ~13 points (exact permutation, 80% power, two-sided 0.05; results/power-mde-16k.md). A non-significant result means \"no effect >= ~13 points detected\", not \"no effect\"."
}

G2 confirmatory test (L - P, 40 tasks x 4 seeds): effect +16.9 points, exact p = 0.0003 -> EFFECT DETECTED (p < 0.05)
```

Summary [Src]: fully correct per seed P 11, 11, 11, 7 and L 17, 17, 16, 17 of 40; seed-averaged **P 25.0, L 41.9 points; L − P = +16.9 points; 21 tasks up, 4 down, 15 tied; exact p = 0.000328 → effect detected.** Mean score (secondary): +16.6 points, p = 0.000355. The effect exceeds the model-based MDE of about 13 points for this design (`results/power-mde-16k.md`).

## Exploratory process measures per arm (not part of the test)
Defined before the push in `tools/h_exploratory.py`. [Src] `LOG.md`, "Run v5"

| Arm | Runs | Blocked sub-call attempts | Runs with ≥ 1 blocked attempt | Turns per run | Timeouts | Ran out of turns | Characters printed per turn | Seconds per run |
|---|---|---|---|---|---|---|---|---|
| P | 160 | 0 | 0 | 4.64 | 0 | 6 | 401.8 | 46.2 |
| L | 160 | 12,721 | 87 (median 14, max 801 per attempting run) | 4.75 | 0 | 2 | 998.8 | 61.5 |

## Further exploratory checks (not planned before the run)
- **Cross-session determinism [Src]:** arm P with seeds 1–2 on the 20 v2–v4 tasks is score-identical to v4's 20,000-character runs with seeds 1–2 on 20/20 tasks for each seed (fully correct 3 and 4 in both), although the runner changed (request logging, `Connection: close`, sub-call seeds) between the two sessions.
- **Per subset [Src]:**

  | Subset | Tasks | P (points) | L (points) | L − P | Up / down / tied |
  |---|---|---|---|---|---|
  | Original 20 (v2–v4) | 20 | 22.5 | 33.8 | +11.3 | 8 / 3 / 9 |
  | New 20 (seed 20261026) | 20 | 27.5 | 50.0 | +22.5 | 13 / 1 / 6 |

- **Per context window [Src]** (2 windows only, so this cannot separate a window effect from task differences [OQ]):

  | Window | Tasks (original / new) | P (points) | L (points) | L − P | Up / down / tied |
  |---|---|---|---|---|---|
  | 1 | 20 (11 / 9) | 20.0 | 33.8 | +13.8 | 9 / 3 / 8 |
  | 2 | 20 (9 / 11) | 30.0 | 50.0 | +20.0 | 12 / 1 / 7 |

- **Blocked calls in arm L [Src]:** runs with blocked attempts were fully correct in 35/87 (40.2%), runs without in 32/73 (43.8%); the gain of L is not confined to runs that tried the blocked tools.

## Arm P fidelity: the prompts as implemented
- **Dropped line [Src].** Zhang et al. App. C (2) contains, right after the opening paragraph, a context-metadata line that tells the model the context's type, its total number of characters, and the character lengths of its chunks. The adapted P drops it (`kernel/run_rlm.py`, comment above `DEPTH0_SYSTEM_PROMPT`) because the library sends its own metadata.
- **Library metadata message [Src].** In **both arms** the library sends a user message (`build_rlm_system_prompt`, `rlm/utils/prompts.py:233-235` at d04208a) that gives the context's type and total characters, then the sentence "Each sub-LLM call can handle roughly ~100k tokens at once." The OOLONG context is a single string, so the chunk-length list of the dropped line would have held one entry equal to the total; the type and length information is therefore equivalent in both arms, but it arrives as a user message instead of in the system prompt.
- **Contradiction in arm P [Src]/[Hyp].** The same metadata message, with its sub-LLM sentence, is sent in arm P, whose system prompt describes a REPL without sub-calls; in arm L the sentence is consistent with the system prompt, which describes `llm_query` (`docs/open-issues.md` §7, "Depth-0 prompt leak"). This inconsistency is a **possible contributor to L − P [Hyp]**; it was not varied, so its share of the +16.9 points is unknown.
- **Conclusion [Syn].** v5 compares the two prompts **as implemented** in this runner and library version (P: adapted App. C (2) plus the library's metadata message with the sub-LLM sentence; L: the library's depth-1 prompt with sub-call tools blocked). It is **not** a statement about Zhang's original depth-0 prompt or setup. Step A's prompt-matched comparison Δ_L = d1 − d0(L) is unaffected, because both depths then receive the same system prompt and the same metadata message.

## What it shows and does not show
- **Shows [Src]/[Syn]:** for Qwen3-4B at depth 0, 16K, 20,000-character cut and 12-turn cap, the depth-0 system prompt changes accuracy by about 17 points: the library's depth-1 prompt with sub-call tools blocked beats the adapted paper prompt. Any measured recursion effect Δ = depth 1 − depth 0 therefore depends on which depth-0 prompt is used, for this model and setting (the prompt part of Gap 1, phase1 §9b). Seeded depth-0 runs are reproducible across Kaggle sessions.
- **Does not show [Syn]:**
  - which prompt feature is responsible: L differs from P in framing, read-budget and print-rule text, strategy text, code examples and the orchestrator block (`LOG.md:558-571`); H1 and H2 are the pre-planned follow-ups;
  - anything at depth 1, or any recursion effect;
  - the truncation-length or iteration-cap parts of Gap 1;
  - whether the effect holds for larger models, other input lengths, other tasks, or the papers' setups; P is an adapted version of Zhang's prompt, and Alizadeh's depth-0 prompt is unpublished.
- **Not a novelty claim** (see the reliability statements above).

## Pointers
- LOG.md: "Option H prepared and pre-registered", "Option H: session plan and exploratory measures", "Run v5 = option H".
- Outputs (relative to `experiments/rlm-repro/`): `outputs/v5/` (`env.json`, `timings.json`, freezes, `rlm-feasibility.log`, `worker.log`), `outputs/v5_kernel.log`. Not in git: `outputs/v5/results.jsonl`, `outputs/v5/trajectories/`, `outputs/v5/vllm_qwen3-4b-instruct-2507.log` (dataset text; see [docs/data-and-privacy.md](../docs/data-and-privacy.md)); they are in the backup archive of 2026-10-27.
