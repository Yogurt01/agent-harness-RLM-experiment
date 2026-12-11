# Generalization G: HA against d1 on agnews, yahoo and spam (16K) (Kaggle, 2026-12-10; 0.13 + 5.58 GPU-h)

**Status: GO (registered in `75a549c`, approved in `84c1beb`, Amendment 1 in `625c581`; two Kaggle sessions, one analysis run).**
- **Decision (registered rule, primary set of 69 comparison tasks):** T = 45.36 points; exact sign-flip p printed as 0.0 (rounded to 6 decimals, so p < 0.0000005); (i) p < 0.05 met, (ii) T > 0 met, (iii) mean d ≥ 0 in 3 of 3 datasets (≥ 2 needed) met → **GO**.
- **Flags:** none. Infrastructure valid (432 of 432 HA rows status "ok" with ha_label_ok 1; 158 of 158 d1 rows "ok"); not INCOMPLETE (79 of 79 comparison tasks complete, d1 seeds 1 and 2 used); labelling gate PASS (0 of 512 bad).

[Src] `experiments/rlm-repro/outputs/gen_analysis.txt`; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Generalization G: HA against d1 on agnews, yahoo and spam (16K)" and its "Amendment 1"

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](../docs/reading-list.md)). Novelty is not claimed.

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]; [obs] = counted in this run. No dataset text, gold answers, label names, model responses, plans or prompts appear here; label codes are g0–g9 (index in the dataset's sorted lower-case label set), "u" = no label. Points are percentage points of "fully correct".

## Runs [obs]
| Item | Session 1 (labelling) | Session 2 (d1 + HA planner) |
|---|---|---|
| Kernel | `bnnguynhu/rlm-gen-labelling` version 1 | `bnnguynhu/rlm-gen-16k` version 1, pushed 2026-12-10 12:26:45 +07, once; status COMPLETE |
| Kernel file | `gl_vllm.py` `bad74aba…` | runner `run_rlm.py` `ecd3c116233540bd90d994fe606f0b6d27d3f8667ebc544393d83d1497f9e78a` (Amendment 1) |
| Time | see LOG.md | 20,080.7 s in the kernel (cap 41,400 s): setup 217.7 s, gen_ha 322.5 s, gen_d1_s1 4,258.6 s, gen_d1_s2 15,277.7 s |
| GPU-h | 0.13 | Kaggle quota 0.72 h → 6.30 h used = **5.58 GPU-h** (estimate: point 4.0, upper 8.0) |
| Rows | 512 requests, 0 bad | gen_ha 432, gen_d1_s1 79, gen_d1_s2 79; one row per (task, seed); every status "ok"; 590 trajectory files, none empty |
| Files | – | 598 JSON / JSON-lines files, 1,852 JSON lines, 0 invalid |
| Log scan (counts only) | – | kernel and worker logs: 0 Traceback, 0 "error", 0 "timeout", 0 "out of memory", 0 "Killed"; vLLM log: 0 Traceback, 2 "error", 0 "timeout"; its 49,779 "truncat…" matches are all the request field `truncate_prompt_tokens` |
| HA rows | – | plan status ok 432; planner finish "stop" 432; ended by answer_ready 432 |
| d1 rows | – | seed 1: answer_ready 75, default_answer 4, runs with an output cut at 20,000 characters 2; seed 2: 77 / 2 / 1; 0 failed sub-calls; 0 root calls at max_tokens; 0 context overflow |
| Raw output | `../analysis-raw/gen-labels/` | `../analysis-raw/gen-run/` (both outside the repository, not committed) |
| Analysis | – | `tools/gen_analysis.py analyse` (sha256 `3ef8b050…`) run once: exit 0, empty stderr; no deviation |

- **Long d1 run [obs]:** one seed-2 d1 run took 10,477.4 s of wall time (41,616 sub-calls, 2 iterations, ended by answer_ready, score 0); the registered setting is 900 s per task. It is counted as registered (any status except skipped; score as recorded). [Syn] Without it, seed 2 would have taken about 4,800 s (15,277.7 − 10,477.4).

## Primary analysis: 69 comparison tasks scoped to all lines or users [obs]
T = (1/3) × sum over the datasets of the mean d_t; d_t = HA_t − d1_t (HA: 4 planner seeds × 4 label sets; d1: seeds 1–2).

| Dataset | Tasks | HA fully correct % | d1 fully correct % | Mean d (points) | Up / down / tied | Exact p (dataset alone) |
|---|---|---|---|---|---|---|
| agnews | 19 | 92.11 | 55.26 | +36.84 | 11 / 0 / 8 | 0.000977 |
| yahoo | 44 | 84.09 | 43.18 | +40.91 | 30 / 2 / 12 | printed 0.0 (< 0.0000005) |
| spam | 6 | 100.00 | 41.67 | +58.33 | 5 / 0 / 1 | 0.0625 |
| **T (equal weights)** | 69 | | | **+45.36** | | **printed 0.0 (< 0.0000005)** |

| GO condition | Value | Met |
|---|---|---|
| (i) p < 0.05 | p < 0.0000005 | yes |
| (ii) T > 0 | +45.36 points | yes |
| (iii) mean d ≥ 0 in ≥ 2 of 3 datasets | 3 of 3 | yes |
| **Decision** | | **GO** |

The per-dataset p values are descriptive (no decision).

## Secondary analysis, intention to treat: all 79 comparison tasks [obs]
| Dataset | Tasks | HA % | d1 % | Mean d |
|---|---|---|---|---|
| agnews | 19 | 92.11 | 55.26 | +36.84 |
| yahoo | 44 | 84.09 | 43.18 | +40.91 |
| spam | 16 | 93.75 | 50.00 | +43.75 |

T = +40.50 points; p printed 0.0; conditions (i), (ii), (iii) (3 of 3) met → GO under the same rule. Reported in full; it does not change the decision.

## The 10 date-scoped spam tasks alone (descriptive) [obs]
HA fully correct 90.00%, d1 55.00%; mean d +35.00 points; 4 up / 0 down / 6 tied. HA's plan has no date scope (the reason these tasks are outside the primary set).

## Sensitivity: without the 9 yahoo tasks whose d1 results were seen [obs]
The window replication (version 15) ran d1 on 10 yahoo tasks; 9 are primary comparison tasks and are dropped (60 tasks left).

| Item | Value |
|---|---|
| Mean d: agnews / yahoo / spam | +36.84 / +43.57 / +58.33 |
| T | +46.25 points |
| p | printed 0.0 (< 0.0000005) |
| Conditions (i) / (ii) / (iii) | met / met / 3 of 3 |
| Result | GO (descriptive; the decision is the primary one) |

## Per label set and per line set (descriptive) [obs]
T on the primary set per label set: W0 +46.24, W1 +44.48, W2 +46.00, W3 +44.72 points.

Line sets (every complete comparison task; tasks sharing a line set):

| Dataset | Lines | Tasks | Primary | Mean d (points) |
|---|---|---|---|---|
| agnews | 168 | 8 | yes | +43.75 |
| agnews | 168 | 6 | yes | +50.00 |
| agnews | 6 | 5 | yes | +10.00 |
| yahoo | 204 | 24 | yes | +48.96 |
| yahoo | 204 | 20 | yes | +31.25 |
| spam | 266 | 3 | yes | +50.00 |
| spam | 266 | 3 | yes | +66.67 |
| spam | 135 | 3 | no | +50.00 |
| spam | 57 | 3 | no | +66.67 |
| spam | 22 | 3 | no | 0.00 |
| spam | 26 | 1 | no | 0.00 |

Per component (window): agnews 11 tasks +31.82, 8 tasks +43.75; yahoo 24 tasks +48.96, 20 tasks +31.25; spam 9 tasks +38.89, 7 tasks +50.00.

## HA on count_one (descriptive) [obs]
29 tasks × 4 planner seeds × 4 label sets: fully correct 21.55%, mean score 0.4632.

## Labels (Qwen3-4B, R1-keyed prompt, W0–W3) [obs]
| Dataset | Lines per set | Items labelled wrong over 4 sets % | Unknown ("u") over 4 sets | Lines by sets wrong w = 0 / 1 / 2–3 / 4 | Wrong labels on lines with w = 4 % | Binomial reference p³ % | Same wrong code on lines with w ≥ 2 |
|---|---|---|---|---|---|---|---|
| agnews | 336 | 14.58 | 1 of 1,344 | 239 / 39 / 48 / 10 | 20.41 | 0.31 | 0.898 |
| yahoo | 408 | 20.47 | 9 of 1,632 | 258 / 59 / 59 / 32 | 38.32 | 0.86 | 0.8132 |
| spam | 532 | 10.01 | 0 of 2,128 | 408 / 71 / 42 / 11 | 20.66 | 0.10 | 1.0 |

All datasets: label accuracy W0 85.97%, W1 84.72%, W2 84.87%, W3 86.21%; unknown W0 0.24%, W1 0.24%, W2 0.24%, W3 0.08%. The unknown counts per dataset are summed from the confusion counts in `outputs/gen_analysis.txt` (per gold code and set). Lines with w = 4 carry 20–38% of the wrong labels against a reference of at most 0.86% for independent errors with the same rate. [Syn] The same E3-type (systematic) pattern as at S1 and K131.

## Cost, computed as in D1 [obs]
Labelling per window (mean over W0–W3): agnews 4.6 s, yahoo 5.3 s, spam 6.1 s; planner 0.74 s and 473.8 tokens per run; d1 123.6 s per run (mean; 36.2 s median; the mean includes the 10,477 s run).

| Window | Questions | (i) not shared: s per question | (ii) shared per window: s per question | Break-even questions vs d1 mean / median |
|---|---|---|---|---|
| agnews#1 | 13 | 5.3 | 1.1 | 1 / 1 |
| agnews#4 | 18 | 5.3 | 1.0 | 1 / 1 |
| yahoo#0 | 24 | 6.0 | 1.0 | 1 / 1 |
| yahoo#5 | 25 | 6.0 | 1.0 | 1 / 1 |
| spam#2 | 14 | 6.8 | 1.2 | 1 / 1 |
| spam#3 | 14 | 6.8 | 1.2 | 1 / 1 |

## Limits (from the registration)
- Primary MDE 30 points (P(GO) 0.80); spam enters the primary set with 6 tasks.
- d1 has 2 seeds (S1 had 4), so d1_t is on a grid of 1/2.
- d1's results on 9 of the yahoo primary tasks had been seen before registration; the sensitivity above drops them.
- HA's plan has no date scope; the 10 date-scoped spam tasks are outside the primary set.
