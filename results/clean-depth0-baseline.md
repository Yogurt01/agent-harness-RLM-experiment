# Clean depth-0 baseline (Kaggle `bnnguynhu/rlm-feasibility` versions 25 and 26, 2026-11-24/26; 8.03 GPU-h)

**Status: T1 NOT DETECTED and T2 NOT DETECTED (family "clean baseline"; Holm rejects nothing).**
- **Registered readings:**
  - **T1 = d1 − L0, not detected:** "no difference ≥ the MDE between recursion (with its sub-call text) and a no-recursion baseline."
  - **T2 = L − L0, not detected:** "no cost or benefit ≥ the MDE from advertising blocked sub-calls."
- The use condition (G3) is met with 31 tasks. Not detected ≠ no effect: the MDE is about 13 points at 40 × 4 if depth-1 noise equals 16K depth-0 noise.
- **The result comes from the registered fallback path.**
  - The determinism gate of the main session `cb-main` (version 25) failed: d1 9 of 10 runs identical to Step A, L 10 of 10 identical to v5.
  - By the rule, the fallback session `cb-full-d1` (version 26) ran all 160 d1 and all 160 L0 runs. The analysis used `--full`: d1 and L0 from version 26, L and P from v5 (the L sample passed).

[Src] `experiments/rlm-repro/outputs/cb_analysis.txt`, the last three lines and the "confirmatory" block; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Clean depth-0 baseline", "Pre-registered readings"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Pre-registration:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Clean depth-0 baseline".
  - Proposed in `2832f17`, approved in `50cc5e6`.
  - Motivation: the mentor's reply R9: control the depth-0 baseline first. Step A's d1 − L compared working sub-calls with sub-calls that are advertised but blocked.
- **Arms:**
  - **d1:** depth 1, library prompt, sub-calls served.
  - **L:** depth 0, the same prompt, sub-calls blocked by the runner.
  - **L0 (new):** arm L's prompt with exactly the text tied to sub-calls deleted (12 passages, 3,107 of 5,357 characters; general advice kept verbatim); the metadata sub-LLM sentence removed; a REPL without the four sub-call functions.
  - **P:** depth 0, paper-style prompt; used for an exploratory contrast only.
- **Setting:** Qwen3-4B-Instruct-2507; the 40 option-H tasks × seeds 1–4; trec_coarse 16K (2 context windows); 20,000-character cut; 12 turns.
- **Tests:**
  - T1 (primary) = d1 − L0: recursion together with its sub-call text against no recursion.
  - T2 (secondary) = L − L0.
  - Per task, fully correct averaged over 4 seeds; exact two-sided sign-flip test with the task as the unit; Holm over both.

## Sessions [Src]
| Session | Kaggle version | Runs | Status | Time | GPU-h | Outcome |
|---|---|---|---|---|---|---|
| `cb-main` | 25 (pushed 2026-11-25 01:43 +07) | 180: L0 160, sampled L 10, sampled d1 10 | 180 `ok`, 0 skipped | 8,425.2 s | 2.34 | **determinism gate failed**: d1 9 / 10, L 10 / 10; L0's scores not read |
| `cb-full-d1` (fallback) | 26 (pushed 2026-11-26 03:15 +07) | 320: d1 160, L0 160 (= the registered list) | 320 `ok`, 0 skipped, 0 timeouts, 0 errors | 20,473.7 s | 5.69 | analysed with `--full` |

- **Why the d1 sample failed:**
  - In the differing run (task 14000040, seed 3), one batched sub-call of 388 prompts returned 23 different replies with identical prompts. The root's responses differed from iteration 6 on.
  - This is type R2 (a sub-call reply inside a batch). Nondeterminism of the vLLM server under concurrent prompts is [Hyp].
- **L0 is reproducible:** the 160 L0 runs of version 25 equal those of version 26 at the results level, 160 of 160.
- **Root's attempts at the absent functions (both sessions):** 0 NameErrors, 0 calls written in code, 0 sub-calls. L0 roots never tried to call a sub-call function.
- **d1 (version 26):** 13,754 sub-calls attempted, 13,734 completed, 20 failed; 87 of 160 runs with a completed sub-call.
- **GPU-h:** 2.34 + 5.69 = 8.03, by `kaggle quota` (1.77 → 4.11 → 9.80 h used in the week ending 2026-11-28).

## Results [Src]
**Fully correct, seed-averaged** (points; per seed in brackets):

| Arm | Points | Per seed (of 40) |
|---|---|---|
| d1 (version 26) | 38.1 (38.125) | 15, 15, 12, 19 |
| L (v5) | 41.9 (41.875) | 17, 17, 16, 17 |
| **L0 (version 26)** | **38.1 (38.125)** | 15, 18, 12, 16 |
| P (v5) | 25.0 | 11, 11, 11, 7 |

**Confirmatory (family "clean baseline"):**

| Test | Effect (points) | Up / down / tied | Exact p | Holm level | Detected | Mean score (MC p) |
|---|---|---|---|---|---|---|
| **T1 = d1 − L0** (primary) | **0.0** | 12 / 13 / 15 | **1.000000** | 0.05 (not reached) | **no** | +1.7 (0.764981) |
| **T2 = L − L0** (secondary) | **+3.8** (+3.75) | 13 / 10 / 17 | **0.607597** | 0.025 | **no** | +4.5 (0.445993) |

Holm: T2 has the smaller p and is tested first at 0.025; it is not rejected, so the procedure stops and nothing is rejected.

**Exploratory (uncorrected):**
- **L0 − P = +13.1 points** (+13.125), 15 / 7 / 18, exact p = 0.021297, mean score +12.1.
- d1 − L recomputed with the version-26 d1 rows: −3.8 points, 7 / 10 / 23, p = 0.40152. Step A recorded −3.8, p = 0.373, with its own d1 rows.
- **Per context window** (20 tasks each):

| Window | d1 | L | L0 | P | T1 | T2 |
|---|---|---|---|---|---|---|
| 1 | 31.2 | 33.8 | 30.0 | 20.0 | +1.2, p = 1.0 | +3.8, p = 0.785 |
| 2 | 45.0 | 50.0 | 46.2 | 30.0 | −1.2, p = 1.0 | +3.8, p = 0.765 |

- **Process per arm:**

| Arm | Mean turns | Ran out of turns | Characters printed per turn | Seconds per run (mean) |
|---|---|---|---|---|
| d1 | 5.15 | 10 | 1,253.9 | 86.0 |
| L | 4.75 | 2 | 998.8 | 61.5 |
| L0 | 6.10 | 7 | 545.4 | 40.3 |
| P | 4.64 | 6 | 401.8 | 46.2 |

## Cross-check [Src]
An independent scratch script recomputed everything below from the result rows, and all of it agrees. It has its own readers (first executed copy) and its own exact sign-flip test, which counts sign assignments with integers instead of propagating probabilities. It also has its own Holm, G3 and determinism checks.

| Item | Registered output | Cross-check |
|---|---|---|
| Complete tasks | 40 | 40 |
| Fully correct d1 / L / L0 / P | 38.1 / 41.9 / 38.1 / 25.0 | 38.125 / 41.875 / 38.125 / 25.0 |
| T1 | 0.0; 12 / 13 / 15; p 1.0; not rejected | same |
| T2 | +3.8; 13 / 10 / 17; p 0.607597; not rejected | +3.75; same counts; p 0.607597; not rejected |
| L0 − P | +13.1; 15 / 7 / 18; p 0.021297 | +13.125; same |
| G3 | 31 tasks | 31 |
| Determinism (version 25) | d1 9 / 10, L 10 / 10 | same |
| L0 version 25 against version 26 | 160 of 160 | 160 of 160 |

The sign-flip test needs no ordering, so there is no tie-breaking step like B1's; the test statistic and its distribution are integer sums.

## Reading [Syn]
- **With a depth-0 baseline that has no sub-call text or function, depth 1 scores the same:** 38.1 against 38.1 points, 12 tasks up and 13 down. At this setting and power, recursion together with its sub-call text shows no advantage over no recursion. Not detected ≠ no effect: effects below the MDE of about 13 points are not excluded.
- **Advertising blocked sub-calls neither costs nor helps detectably:** L − L0 is +3.8, not detected. L also keeps the orchestrator and sub-call budget text that L0 deletes, so T2 measures that bundle.
- **The prompt effect of option H is mostly not the sub-call text:**
  - L0, the library prompt without its sub-call text, scores 13.1 points above P (exploratory, p = 0.021), close to the full L − P of +16.9 points.
  - The deleted sub-call text accounts for at most a small part of it (L − L0 +3.8, not detected).
- **The roots never reached for a function that is not described:** L0 made no sub-call attempt at all, while arm L attempted 12,721 blocked sub-calls in v5. With L0's shorter prompt the roots printed less per turn and took more turns.

## Limits
- **Setting:** one model (Qwen3-4B), one length (16K), one read budget, trec_coarse only (2 context windows).
- **Power:** MDE about 13 points if depth-1 noise equals 16K depth-0 noise (unverified). Not detected ≠ no effect.
- **The L0 bundle:**
  - L0 removes a bundle tied to sub-calls: the deleted text, the metadata sentence and the absent functions. T1 and T2 do not separate its parts.
  - Some of the deleted text is framing rather than a description of a call: the identity "a Recursive Language Model", the orchestrator sentence, "Aggregate the small results back in the REPL." and "Reserve your own tokens …". The kept "Conversely" refers to a deleted sentence.
- **Fallback path:**
  - The d1 rows used are a re-run (version 26), not Step A's; the determinism sample showed that a batched-sub-call run can differ between sessions (R2).
  - L comes from v5, whose determinism sample passed.
- **Set after results were seen:** this design and its MDE note were written after the v5, Step A and H1/H2 results were known.
- **Deviation (2026-11-26):**
  - The registered command used the system python3, which lacks pyarrow. The first run exited with ModuleNotFoundError before printing any result (`outputs/cb_analysis.attempt1.*`; the stderr holds only the traceback).
  - The analysis was re-run once with .venv/bin/python, the same script (sha256 1985992ffb825c7a4552174b7146c2ceac192f9f90da7c6dc0c8eba283bb5917) and the same arguments.
  - `tools/test_cb.py` did not run the script with `--shard`, so the checks did not reveal the missing module.

## Run of the analysis [Src]
- **Checked before the run:**
  - `tools/cb_analysis.py` sha256 `1985992f…` (approved);
  - `tools/stepa_analysis.py` `8f9993b9…` and `tools/oracle_analysis.py` `511d81fc…` unchanged;
  - the 19 shards in `../rlm-cache/shards19/data/` match `tools/oolong_inventory.json`;
  - `.venv/bin/python` imports pyarrow.
- **Command (run 2026-11-26 17:06:31 +07; exit 0; stderr empty):**
  - `env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cb_analysis.py --v5 outputs/v5/results.jsonl --stepa outputs/stepA/results.jsonl --cb outputs/cb/cb/results.jsonl --cb2 outputs/cb2/cb2/results.jsonl --full --shard ../../../rlm-cache/shards19/data/validation-00003-of-00009.parquet --json outputs/cb_analysis.json > outputs/cb_analysis.txt`
  - Files: `outputs/cb_analysis.txt`, `.json`, `.stderr`, `.exit`, `.when`.

## Verbatim output [Src]
The last three lines of `experiments/rlm-repro/outputs/cb_analysis.txt` (the full JSON block above them is in the same file and in `outputs/cb_analysis.json`; aggregates and anonymous task indices only):
```
T1 = d1 - L0 (40 tasks x 4 seeds): +0.0 points, 12 up / 13 down / 15 tied, exact p = 1.000000, Holm alpha 0.05 -> NOT DETECTED: no difference >= the MDE between recursion (with its sub-call text) and a no-recursion baseline (not 'no effect'); mean score +1.7, p = 0.764981
T2 = L - L0 (40 tasks x 4 seeds): +3.8 points, 13 up / 10 down / 17 tied, exact p = 0.607597, Holm alpha 0.025 -> NOT DETECTED: no cost or benefit >= the MDE from advertising blocked sub-calls (not 'no effect'); mean score +4.5, p = 0.445993
use condition (G3): 31 tasks (>= 5 needed): met; determinism check: FAILED (fallback rows used)
```

## Data rules
Rows, trajectories and vLLM logs of both sessions are git-ignored; the sessions' metadata files are committed. The analysis output holds aggregates and anonymous task indices only. No dataset text, gold answer, label, response or prompt is committed.
