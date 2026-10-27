# Long-input depth-0 pilot: does the read cut bind at 65,536 and 131,072 tokens? (2026-10-27; no scores)

**Status: pre-registered as EXCLUDED from every analysis; no task scores were computed or reported.** The pilot measures only whether the realistic stdout cuts would bind at long inputs (G4), and time, turns and context use. **Corrected G4 outcome: the truncation part is testable at both lengths** (the 2,000- and 5,000-character cuts bind in ≥ 3 of 10 tasks), with a caveat: counting only cuts that remove more than 10 characters, the 5,000-character cut binds in 2 of 10 tasks at both lengths. [Src] `LOG.md`, "Long-input depth-0 pilot = Kaggle version 9"; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), G4

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); this pilot is depth 0 only.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output (at 16K).
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two unresolved entries ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator ([LOG.md](../experiments/rlm-repro/LOG.md), [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)), [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, model responses or prompts from the dataset appear here.

## Design
- **Pre-registered** in commit `8ffe9c6` (2026-10-27, before the push) in [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), G4, "Long-input depth-0 pilot". Report script `experiments/rlm-repro/tools/pilot_long_report.py` (sha256 prefix `e5f544ff8ff8e5b0`), unchanged since and run once. [Src]
- **Setup [Src]:** Qwen3-4B-Instruct-2507, depth 0, arm L (library prompt, sub-calls blocked), v5 settings (20,000-character cut, 12 iterations, root `max_tokens` 2048, 900 s per task, temperature 0.7 / top_p 0.8 / top_k 20), seed 97; OOLONG-synth validation trec_coarse, 10 tasks each at **65,536** (shard `validation-00006-of-00009.parquet`) and **131,072** tokens (`validation-00007-of-00009.parquet`), drawn with `random.Random(20261027)` (`experiments/rlm-repro/tools/oolong_pick_pilot_long.json`); revision `81d2f8d9…` pinned, both shard sha256 matched. Later confirmatory runs at these lengths exclude these 20 tasks. `--max-model-len 65536` (v5: 32,768). Kaggle T4 ×2, vLLM 0.8.5.post1; kernel `bnnguynhu/rlm-feasibility` version 9, runner sha256 prefix `12ccbb56f9515dfb`.
- **Time and GPU [Src]:** pushed 2026-10-27 16:05:22 +07; session 1,785.9 s; **0.50 GPU-h**. 20/20 runs `ok`, none skipped.

## Results
| | 65,536 tokens | 131,072 tokens |
|---|---|---|
| Context size of the pilot tasks (characters) | 153,459–157,708 | 308,367–316,769 |
| Seconds per run, mean / max | 79.5 / 202.7 | 64.8 / 145.7 |
| Turns per run, mean / max | 5.5 / 11 | 4.1 / 7 |
| Timeouts; ran out of turns | 0; 0 | 0; 0 |
| Context-overflow errors (`--max-model-len 65536`) | 0 | 0 |
| Largest root prompt; runs that would overflow at 32,768 | 12,846 tokens; 0 | 10,157 tokens; 0 |
| Blocked sub-call attempts | 295 | 6,540 |

**Tasks (of 10) with ≥ 1 turn whose raw stdout exceeds the cut c** (the run used the 20,000 cut; a seeded run with cut c is identical up to and including the first turn whose output exceeds c, so these counts show where c would bind) [Src]:
| Cut c (characters) | 65,536 | 131,072 | Of those, cut removes > 10 characters: 65,536 / 131,072 |
|---|---|---|---|
| 2,000 (compared) | **9** | **8** | 4 / 6 |
| 5,000 (compared) | **4** | **5** | 2 / 2 |
| 8,192 (Prime Intellect's default) | 2 | 1 | 2 / 1 |
| 20,000 (reference) | 1 | 0 | 1 / 0 |

The formatted-block counts (stdout, stderr and REPL variable names, which the library cuts) are identical. The "removes" column uses the largest turn per task: removed ≈ stdout length − (c − 1). Several turns printed exactly the first 2,000 or 5,000 characters of the context (stdout 2,001 or 5,001 characters), where the cut removes about 2 characters.

**G4 [Src]/[Syn]:** under the criterion as pre-registered (every cut including 20,000 binds in ≥ 3 tasks) neither length passed; under the **corrected criterion** (dated correction in the G4 section: 20,000 is the reference arm, as in the v4 rule `LOG.md:271-275`; the correction was made after the data were seen, as a specification error) **both lengths are testable**. The ≥ 3-task threshold applies again to the confirmatory experiment. With the "> 10 characters" count, the 5,000-character cut would not reach 3 tasks at either length [OQ].

**Server length [Src]:** the root history stayed below 13,000 tokens; `--max-model-len 32768` would have sufficed for these 20 runs.

## Limits
- One model, one arm (L), one seed, 10 tasks per length: binding counts are estimates; a different arm (P, P') may print differently. [Syn]
- No scores by design: nothing here says whether accuracy changes with the cut or the length. [Src]

## Pointers
- LOG.md: "Long-input depth-0 pilot prepared", "Long-input depth-0 pilot = Kaggle version 9", "Long-input pilot recorded and G4 corrected".
- Outputs (relative to `experiments/rlm-repro/`): `outputs/pilot_long/` (`env.json`, `timings.json`, `data_versions.json`, freezes, `rlm-feasibility.log`, `worker.log`), `outputs/pilot_long_kernel.log`. Not in git: `results.jsonl`, trajectories, vLLM log (dataset text).

## Appendix: `pilot_long_report.py` output, verbatim
```
{
 "max_model_len": 65536,
 "runs_total": 20,
 "lengths": {
  "65536": {
   "runs_executed": 10,
   "runs_skipped_budget": 0,
   "tasks": 10,
   "statuses": {
    "ok": 10
   },
   "secs_per_run": {
    "mean": 79.5,
    "max": 202.7
   },
   "turns_per_run": {
    "mean": 5.5,
    "max": 11
   },
   "timeouts": 0,
   "ran_out_of_turns": 0,
   "context_overflow_errors": 0,
   "max_root_prompt_tokens": 12846,
   "runs_that_would_overflow_at_max_model_len_32768": 0,
   "cut_binds": {
    "2000": {
     "tasks_raw_stdout_over_c": 9,
     "tasks_formatted_block_over_c": 9
    },
    "5000": {
     "tasks_raw_stdout_over_c": 4,
     "tasks_formatted_block_over_c": 4
    },
    "20000": {
     "tasks_raw_stdout_over_c": 1,
     "tasks_formatted_block_over_c": 1
    }
   },
   "G4": {
    "criterion_1_every_cut_binds_in_>=3_tasks": false,
    "criterion_2_no_context_overflow": true,
    "verdict": "not testable at this length (a cut binds in < 3 tasks)"
   }
  },
  "131072": {
   "runs_executed": 10,
   "runs_skipped_budget": 0,
   "tasks": 10,
   "statuses": {
    "ok": 10
   },
   "secs_per_run": {
    "mean": 64.8,
    "max": 145.7
   },
   "turns_per_run": {
    "mean": 4.1,
    "max": 7
   },
   "timeouts": 0,
   "ran_out_of_turns": 0,
   "context_overflow_errors": 0,
   "max_root_prompt_tokens": 10157,
   "runs_that_would_overflow_at_max_model_len_32768": 0,
   "cut_binds": {
    "2000": {
     "tasks_raw_stdout_over_c": 8,
     "tasks_formatted_block_over_c": 8
    },
    "5000": {
     "tasks_raw_stdout_over_c": 5,
     "tasks_formatted_block_over_c": 5
    },
    "20000": {
     "tasks_raw_stdout_over_c": 0,
     "tasks_formatted_block_over_c": 0
    }
   },
   "G4": {
    "criterion_1_every_cut_binds_in_>=3_tasks": false,
    "criterion_2_no_context_overflow": true,
    "verdict": "not testable at this length (a cut binds in < 3 tasks)"
   }
  }
 }
}
```
