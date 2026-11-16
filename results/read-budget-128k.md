# Read budget × depth at 128K (versions 19–21)

**Status: the registered determinism sample failed (14 of 16 identical: 8 of 8 depth-0, 6 of 8 depth-1); by the pre-registered rule there is no confirmatory analysis.** Every contrast below is exploratory and uncorrected. [Src] `experiments/rlm-repro/outputs/rb_analysis.txt`

**Reliability statements** [Src] CLAUDE.md:
- The depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); they are not used here and are never evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output (at 16K).
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)).

## Setting [Src]
- **Model and server:** Qwen3-4B-Instruct-2507 at `cdbee75…`, vLLM 0.8.5.post1 on Kaggle T4 ×2, `--max-model-len 65536`, R9 off.
- **Tasks:** the 40 H-131K tasks (OOLONG-synth validation trec_coarse at 131,072 tokens, 2 context windows), seeds 1–4.
- **Run settings:** 12 iterations; 900 s task timeout, checked by the library between iterations.
- **Pre-registration:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Read budget × depth at 128K" (commit `4aa1f51`) and its "Amendment (2026-11-13)" (commit `7af2d59`). The amendment added a depth-1 sub-call limit of 5,400 s and a 6,000 s start guard for the sessions after session 1.
- **Analysis plan:** the follow-up plan was committed in `664900e` (2026-11-16 01:32:01 +07), before version 21's output was downloaded.

**Arms:**
- **L-2k:** depth 0, arm L, sub-calls blocked, 2,000-character cut (new).
- **d1-2k:** depth 1, library prompt, all patches, 2,000-character cut (new).
- **L:** H-131K arm L at 20,000 (reference, reused).
- **d1:** Step A-131K depth 1 at 20,000 (reference, reused).

**Sessions:**
- Kaggle version 19 (`rb-1-of-2`): 97 of its 168 listed runs, because one depth-1 run looped and did not end.
- Version 20 (`rba-1-of-2`): 138 of 138.
- Version 21 (`rba-2-of-2`): 101 of 101.

Together the three sessions executed 336 distinct run ids (320 new runs and 16 sampled reference runs), each once; 40 of 40 tasks are complete.

## Registered analysis: `tools/rb_analysis.py`, exit 3 (verbatim output)
Command: the one in `experiments/rlm-repro/LOG.md`, "Read-budget follow-up analysis planned", run once on 2026-11-16 at 09:45 +07. Stderr was empty.

```
{
 "tasks_preregistered": 40,
 "tasks_complete": 40,
 "tasks_incomplete": 0,
 "runs_missing": {
  "L-2k": 0,
  "d1-2k": 0,
  "L": 0,
  "d1": 0
 },
 "determinism_sample_missing": 0,
 "after_rerun": true,
 "duplicate_runs_ignored": {
  "L-2k": 0,
  "d1-2k": 0,
  "L": 0,
  "d1": 0
 },
 "determinism_check": {
  "sampled": 16,
  "present": 16,
  "results_identical": 14,
  "trajectory_identical": 14,
  "passed": false
 },
 "refused": "determinism check failed: no confirmatory analysis (pre-registered); an in-session reference run needs a separate approval",
 "descriptive_new_arms_only": {
  "tasks": 40,
  "binding_2000_5000": {
   "L-2k": {
    "2000": {
     "tasks": 24,
     "runs": 42
    },
    "5000": {
     "tasks": 9,
     "runs": 10
    }
   },
   "d1-2k": {
    "2000": {
     "tasks": 28,
     "runs": 47
    },
    "5000": {
     "tasks": 12,
     "runs": 14
    }
   }
  },
  "process": {
   "L-2k": {
    "runs": 160,
    "status_not_ok": 0,
    "mean_turns": 5.53,
    "timeouts": 0,
    "ran_out_of_turns": 6,
    "mean_chars_printed_per_turn": 1288.1,
    "mean_secs_per_run": 79.1,
    "max_secs_per_run": 459.0,
    "subcalls_attempted": 56936,
    "subcalls_completed": 0,
    "subcalls_failed": 0,
    "subcalls_blocked": 56936,
    "runs_with_completed_subcall": 0,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   },
   "d1-2k": {
    "runs": 160,
    "status_not_ok": 6,
    "mean_turns": 5.67,
    "timeouts": 6,
    "ran_out_of_turns": 6,
    "mean_chars_printed_per_turn": 1431.7,
    "mean_secs_per_run": 250.8,
    "max_secs_per_run": 5424.6,
    "subcalls_attempted": 56615,
    "subcalls_completed": 53523,
    "subcalls_failed": 3092,
    "subcalls_blocked": 0,
    "runs_with_completed_subcall": 112,
    "eventloop_tracebacks_removed": 0,
    "eventloop_tracebacks_kept": 0
   }
  }
 }
}
exit code: 3
```

## Follow-up: `tools/rb_followup.py`, branch exit 3 (verbatim output)
Run once on 2026-11-16 at 09:45 +07, exit 0.

```
Read-budget follow-up (descriptive part (ii); exploratory part (iii) only after exit 3; aggregates only)
tools/rb_analysis.py output: sha256 9490f97d5d392579dbea476a376ab221449c57750841c5e7b69bda03b6f278fd, exit code 3
tasks pre-registered 40; complete (all 4 seeds of all 4 arms) 40; excluded 0
h = 1 d1-2k runs with >= 1 limit-blocked sub-call, in 1 tasks (of 160 executed d1-2k runs)
runs with wall_secs > 900 s (executed first copies): L-2k 0 of 160; d1-2k 7 of 160; L 0 of 160; d1 11 of 160
sub-call statistics L-2k (complete tasks; counts only): {'attempted': 56936, 'completed': 0, 'failed': 0, 'runs_with_completed': 0, 'runs_with_failed': 0, 'attempted_per_run': {'median': 3, 'max': 9556}, 'tasks_never_subcalling': 2, 'context_overflow_runs': 0}, error records mentioning a maximum context length 0
sub-call statistics d1-2k (complete tasks; counts only): {'attempted': 56615, 'completed': 53523, 'failed': 3092, 'runs_with_completed': 112, 'runs_with_failed': 5, 'attempted_per_run': {'median': 7, 'max': 6378}, 'tasks_never_subcalling': 2, 'context_overflow_runs': 0}, error records mentioning a maximum context length 16
== part (ii), descriptive (new arms, complete tasks)
L-2k: fully correct 3/10 = 30.0000 points; mean score 30.0000 points
d1-2k: fully correct 51/160 = 31.8750 points; mean score 31.9025 points
G3 (d1-2k): 35 tasks with >= 1 completed sub-call in >= 2 of 4 seeds; threshold 5; met True
G4 (L-2k): the 2,000 cut removed > 10 characters in >= 1 turn in 24 tasks; threshold 3; met True
G4 (d1-2k): the 2,000 cut removed > 10 characters in >= 1 turn in 28 tasks; threshold 3; met True
process L-2k: {'runs': 160, 'status_not_ok': 0, 'mean_turns': 5.53, 'timeouts': 0, 'ran_out_of_turns': 6, 'mean_chars_printed_per_turn': 1288.1, 'mean_secs_per_run': 79.1, 'max_secs_per_run': 459.0, 'subcalls_attempted': 56936, 'subcalls_completed': 0, 'subcalls_failed': 0, 'subcalls_blocked': 56936, 'runs_with_completed_subcall': 0, 'eventloop_tracebacks_removed': 0, 'eventloop_tracebacks_kept': 0}
process d1-2k: {'runs': 160, 'status_not_ok': 6, 'mean_turns': 5.67, 'timeouts': 6, 'ran_out_of_turns': 6, 'mean_chars_printed_per_turn': 1431.7, 'mean_secs_per_run': 250.8, 'max_secs_per_run': 5424.6, 'subcalls_attempted': 56615, 'subcalls_completed': 53523, 'subcalls_failed': 3092, 'subcalls_blocked': 0, 'runs_with_completed_subcall': 112, 'eventloop_tracebacks_removed': 0, 'eventloop_tracebacks_kept': 0}
== part (iii), exploratory
Exploratory, not confirmatory. The registered determinism sample failed, so the reused 20,000-character references are not treated as equivalent controls. Before version 21, differences between sessions were found only at depth 1 (a wall-clock 900 s boundary and differing replies within concurrent sub-call batches); contrasts that use the depth-1 references (B1, d1-2k − d1, d1 − L) are the most exposed to this, while L-2k − L uses depth-0 references (5 of 5 sampled depth-0 runs executed before version 21 were identical) and d1-2k − L-2k compares arms run in the same sessions. No contrast is evidence for or against an effect at the registered level.
B1 = (d1-2k - L-2k) - (d1 - L): fraction -3/80, points -3.7500, up/down/tied (7, 11, 22), exact p uncorrected 0.470627
B2 = L-2k - L: {'fraction': '1/80', 'points': '+1.2500', 'up_down_tied': (8, 8, 24), 'exact_p_uncorrected': 0.871399}
d1-2k - L-2k: {'fraction': '3/160', 'points': '+1.8750', 'up_down_tied': (8, 7, 25), 'exact_p_uncorrected': 0.720703}
d1-2k - d1: {'fraction': '-1/40', 'points': '-2.5000', 'up_down_tied': (6, 13, 21), 'exact_p_uncorrected': 0.595337}
reference d1 - L: {'fraction': '9/160', 'points': '+5.6250', 'up_down_tied': (9, 5, 26), 'exact_p_uncorrected': 0.222168}
per window (confounded with the session: tasks 1-20 hold all 18 window-8 tasks); fractions and points only:
window 6: 22 tasks; B1 -1/22 (-4.5455); B2 3/88 (+3.4091); d1-2k - L-2k 1/44 (+2.2727); d1-2k - d1 -1/88 (-1.1364); d1 - L 3/44 (+6.8182)
window 8: 18 tasks; B1 -1/36 (-2.7778); B2 -1/72 (-1.3889); d1-2k - L-2k 1/72 (+1.3889); d1-2k - d1 -1/24 (-4.1667); d1 - L 1/24 (+4.1667)
```

## Descriptive (40 complete tasks; aggregates) [Src]
| Measure | L-2k | d1-2k | L (reference) | d1 (reference) |
|---|---|---|---|---|
| Fully correct (fraction; points) | 3/10; 30.0 | 51/160; 31.875 | 23/80; 28.75 | 11/32; 34.375 |
| Mean score (points) | 30.0 | 31.9025 | — | — |
| Runs with `wall_secs` > 900 s | 0 of 160 | 7 of 160 | 0 of 160 | 11 of 160 |
| G3 (tasks with ≥ 1 completed sub-call in ≥ 2 of 4 seeds; threshold 5) | — | 35, met | — | — |
| G4 (the 2,000 cut removes > 10 characters in ≥ 1 turn; tasks; threshold 3) | 24, met | 28, met | — | — |
| Binding at 5,000 (tasks; runs) | 9; 10 | 12; 14 | — | — |
| Mean turns; ran out of turns; timeouts | 5.53; 6; 0 | 5.67; 6; 6 | — | — |
| Characters printed per turn (mean) | 1,288.1 | 1,431.7 | — | — |
| Seconds per run: mean; max | 79.1; 459.0 | 250.8; 5,424.6 | — | — |
| Sub-calls: attempted; completed; failed; blocked | 56,936; 0; 0; 56,936 | 56,615; 53,523; 3,092; 0 | — | — |
| Runs with a completed sub-call | 0 | 112 | — | — |
| Context-overflow runs | 0 | 0 | — | — |

- **Sources:** the two outputs above. The base rates of the references come from the cross-check (below) and equal those already recorded: H-131K arm L 28.8 points ([h131k.md](h131k.md)) and Step A-131K d1 34.4 points ([stepA131k.md](stepA131k.md)).
- **h (depth-1 runs that reached the 5,400 s limit) = 1 run, in 1 task** (amendment, point 7). This is the run that did not end in session 1. In version 20 it stopped at 5,424.6 s, with 3,086 sub-calls answered by the limit.
- **Sub-call errors of d1-2k, by unit** [Src] runner `_n_failed` and `subcall_error_capture`; `tools/stepa131k_analysis.py:81–82`:
  - **Failed sub-calls (3,092)** count prompts whose reply is an "Error:" string: 3,086 answered by the limit, 5 single calls refused for exceeding the 65,536-token window, and 1 prompt of a batch.
  - **The 16 error records mentioning a maximum context length** count records across layers: 5 returned strings, 5 client exceptions and 5 handler exceptions (one per layer for each of the 5 single calls), plus 1 client exception of the batched prompt, whose returned string carries another error. The 6 failures not caused by the limit occur in 4 runs.

## Exploratory contrasts (uncorrected; no Holm; not confirmatory)
The follow-up prints this reading verbatim before the contrasts:

> Exploratory, not confirmatory. The registered determinism sample failed, so the reused 20,000-character references are not treated as equivalent controls. Before version 21, differences between sessions were found only at depth 1 (a wall-clock 900 s boundary and differing replies within concurrent sub-call batches); contrasts that use the depth-1 references (B1, d1-2k − d1, d1 − L) are the most exposed to this, while L-2k − L uses depth-0 references (5 of 5 sampled depth-0 runs executed before version 21 were identical) and d1-2k − L-2k compares arms run in the same sessions. No contrast is evidence for or against an effect at the registered level.

| Contrast | Fraction | Points | Up / down / tied | Exact p (uncorrected) |
|---|---|---|---|---|
| B1 = (d1-2k − L-2k) − (d1 − L) | −3/80 | −3.75 | 7 / 11 / 22 | 0.470627 |
| B2 = L-2k − L | 1/80 | +1.25 | 8 / 8 / 24 | 0.871399 |
| d1-2k − L-2k | 3/160 | +1.875 | 8 / 7 / 25 | 0.720703 |
| d1-2k − d1 | −1/40 | −2.5 | 6 / 13 / 21 | 0.595337 |
| d1 − L (references) | 9/160 | +5.625 | 9 / 5 / 26 | 0.222168 |

**Per context window (confounded with the session: tasks 1–20 hold all 18 window-8 tasks; fractions and points only):**

| Window | Tasks | B1 | B2 | d1-2k − L-2k | d1-2k − d1 | d1 − L |
|---|---|---|---|---|---|---|
| 6 | 22 | −1/22 (−4.5455) | 3/88 (+3.4091) | 1/44 (+2.2727) | −1/88 (−1.1364) | 3/44 (+6.8182) |
| 8 | 18 | −1/36 (−2.7778) | −1/72 (−1.3889) | 1/72 (+1.3889) | −1/24 (−4.1667) | 1/24 (+4.1667) |

**[Syn]** Point estimates only, exploratory: the depth-1 advantage was not larger at the 2,000-character cut than at 20,000 (B1 = −3.75 points), and the 2,000-character cut changed the depth-0 score little (B2 = +1.25 points) although it removed output in 24 of 40 tasks. These estimates give no support at 128K to the idea that depth 1 helps by compensating for a smaller per-turn read budget; they are not evidence of no effect (no confirmatory test; MDE about 18 and 13 points).

## Why the determinism sample failed (post-hoc, exploratory) [Src]
- **The two differing sampled runs** are both at depth 1: #05 and #14 (numbering of `tools/rb_runs.json`).
  - **#14:** its first 4 iterations are identical to the reference. The new copy ended iteration 4 at 929.3 s and stopped by the library's 900 s check; the reference ended it at 894.4 s and ran a fifth iteration. Reading: timing boundary.
  - **#05:** the first differing reply is inside one batched sub-call of 29 prompts, whose prompt is identical (same hash). The root response differs from iteration 7 on. Reading: first difference in a sub-call reply; nondeterminism of the server under concurrent requests is [Hyp].
- **The other 14 sampled runs were identical:** all 8 at depth 0 and 6 of 8 at depth 1.
- **Sources:** [outputs/rb_sample_divergence.txt](../experiments/rlm-repro/outputs/rb_sample_divergence.txt) and `LOG.md`, "Sample divergence diagnosis: results", which also corrects that output's line on the L references (160 runs of arm L, 0 above 900 s).

## Cross-check [Src]
An independent scratch script reproduced every number of both outputs from the raw rows: base rates, the five contrasts (fractions, up / down / tied, exact p), the determinism sample (16 present, 14 identical, #05 and #14 with the same differing fields), h, G3, G4 and the counts above 900 s.

## MDE [Src] [Unv]
From [power-mde-16k.md](power-mde-16k.md) at 40 tasks × 4 seeds:
- B1 (interaction): 18.0 points at equal noise, 20.6 at 1.5 times the noise;
- B2: 13.0 points.

These come from 16K depth-0 noise; the noise at 131K is unverified.

## Limits
- One model (Qwen3-4B), one length (131,072 tokens), one dataset with 2 context windows, one pair of cuts (2,000 against 20,000).
- The references were run in other sessions and were not reproduced exactly at depth 1, so contrasts against the depth-1 references are the most exposed to session differences.
- Window and session are confounded.
- The depth-1 limit of 5,400 s acted on 1 run.
- The MDEs are large; a small effect would not be seen.

## GPU-h [Src]
| Session | GPU-h |
|---|---|
| Version 19 | 11.46 (`kaggle quota`) |
| Version 20 | about 7.60 (an **estimate** from the session duration, because the weekly quota reset before it was read) |
| Version 21 | 3.61 (`kaggle quota`; equal to its duration) |
| **Experiment total** | **22.67** (cap 40), including the estimate |
