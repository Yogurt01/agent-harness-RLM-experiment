# ABS-RLM: Async Budgeted Sandbox Runtime for Recursive Language Models (Tripathi 2026)

Full-text reading of one of the two Gap 1 citation-search entries left unresolved on 2026-10-26 ([docs/reading-list.md](../docs/reading-list.md)), read on 2026-11-05 by the project lead (literature vault). Labels as in [README.md](README.md); "Not stated" marks facts the paper does not give.

## Overview

- **[Src]** "Async Budgeted Sandbox Runtime for Recursive Language Models: Improving Reliability, Cost Stability, and Safety" is by Mukesh Mani Tripathi (Towson University). It appears in I. Maglogiannis et al. (eds.), *AIAI 2026*, IFIP AICT 793, pp. 33–46, Springer Nature, 2027; DOI 10.1007/978-3-032-30801-6_3 (p. 1).
- **[Src] Models:** GPT-4o-mini and a simulated backend, "DummyLLM" (§5.5, p. 7).
- **[Src] Tasks:** synthetic document QA (5K–50K tokens), numerical aggregation, hierarchical summarization and code understanding, plus an unnamed "subset of real-world" tasks (§5.2, p. 7).
- **[Src] Metrics:** success rate, P50/P90/P95 latency, cost mean and variance, budget adherence, failure modes (§5.4).
- **[Src] Scale:** "200 tasks per configuration", one fixed seed, temperature 0.0 (§5.5). Repeated runs aren't mentioned.

## Problems with prior approaches (as the author frames them)

- **[Src] Problem.** Running an RLM causes unpredictable latency, unbounded cost, sequential sub-tasks and unsafe code (§1, p. 2). The paper changes the execution layer, "rather than proposing a new reasoning algorithm" (abstract, p. 1).

## Key ideas

- **[Src] What the runtime does:**
  - **Async scheduling:** independent sub-calls run together under `asyncio`, at most K at a time (§3.2, Alg. 2, pp. 3–5).
  - **Budget enforcement:** hard caps on input tokens, output tokens, dollars and steps, checked "before and after each LLM call" (§3.3, Eq. 2, pp. 4–5).
  - **Sandbox:** a builtin allowlist, all imports disabled, and a 2 s SIGALRM timeout per step (§3.4, p. 6).

## Main results (Tables 2–5 checked against the page images, pp. 9–11)

- **[Src] Latency** (Table 1, p. 8), sequential vs. ABS-RLM at K = 8, in seconds:

  | Percentile | Sequential | ABS-RLM | Ratio |
  |---|---|---|---|
  | P50 | 8.4 | 3.9 | 2.2× |
  | P90 | 24.3 | 8.6 | 2.8× |
  | P95 | 31.7 | 10.2 | 3.1× |
  | P99 | 52.1 | 14.7 | 3.5× |

  **Correction:** the "up to 3.1×" claim (abstract; §6.5) is the P95 ratio, so "up to" understates the P99 gain.
- **[Src] Cost** (Table 2, p. 9), mean / standard deviation / max per task:

  | Setting | Mean | Std dev | Max |
  |---|---|---|---|
  | Sequential, no budget | $0.38 | $0.29 | $2.14 |
  | Loose ($2.00) | $0.31 | $0.18 | $1.98 |
  | Moderate ($0.50) | $0.22 | $0.09 | $0.50 |
  | Tight ($0.10) | $0.09 | $0.03 | $0.10 |

  **Correction:** "cost variance is reduced by approximately 69%" (§6.2, p. 8) is the drop in *standard deviation* (0.29 → 0.09). The variance itself falls from 0.0841 to 0.0081, about 90%. Likewise, the ablation's "3.2×" (§7, p. 10) is a standard-deviation ratio; the variance ratio is about 10×.
- **[Src] Success, %** (Table 3, p. 9), in the order Doc QA / Numerical / Summarization / Code:

  | Method | Doc QA | Numerical | Summarization | Code |
  |---|---|---|---|---|
  | Sequential | 81.4 | 88.2 | 79.6 | 74.3 |
  | Loose | 80.9 | 87.8 | 79.1 | 73.6 |
  | Moderate | 77.3 | 84.1 | 75.8 | 69.4 |
  | Tight | 63.5 | 70.2 | 61.3 | 56.7 |
  | RAG + LLM | 62.8 | 71.3 | 65.1 | 55.2 |
  | Direct LLM | 41.2 | 58.7 | 52.4 | 38.9 |
- **[Src] Concurrency** (Table 4, p. 10):

  | K | P90 (s) | Throughput (tasks/min) | Rate-limit events |
  |---|---|---|---|
  | 1 | 24.3 | 2.5 | 0 |
  | 4 | 13.7 | 4.4 | 0 |
  | 8 | 8.6 | 7.0 | 2 |
  | 16 | 8.1 | 7.3 | 11 |
- **[Src] Ablation** (Table 5, p. 11), P95 / cost std dev / success / sandbox violations:

  | Configuration | P95 (s) | Cost std dev | Success (%) | Violations |
  |---|---|---|---|---|
  | Full | 10.2 | 0.09 | 79.1 | 0 |
  | No async | 31.7 | 0.09 | 79.4 | 0 |
  | No budget | 10.2 | 0.29 | 81.3 | 0 |
  | No sandbox | 10.0 | 0.09 | 80.1 | 14 |
  | No async, no budget | 32.1 | 0.31 | 81.5 | 0 |
- **[Src] Run-count discrepancy:** §5.5 says 200 tasks per configuration, but §7 reports "14 out of 100 runs" with sandbox violations. The paper doesn't explain which 100.

## Limitations

- **[Src]** The author's stated limits:
  - synthetic tasks "do not fully capture real-world complexity" (§5.7, §8.4);
  - recursion is only "1–2 levels" (§8.5);
  - the sandbox is "not a complete security boundary" (§3.4).
- **Not stated:**
  - which backend produced each table;
  - which tasks are synthetic and which are real;
  - how success is scored;
  - the system prompt (`sys` in Alg. 1 is never printed);
  - the values of the step and token caps;
  - the configuration behind Table 5's "Full" row.
- **[Syn]** Table 5's "Full" cost std dev (0.09) matches the moderate budget, but its 79.1% success matches neither the moderate row of Table 3 (mean 76.65) nor the loose row (mean 80.35).
- **[Src]** No variance across seeds or runs is reported anywhere.

## How it relates to RLM (Zhang 2025)

- **[Src] What it changes:**
  - how sub-calls are scheduled;
  - when a run terminates;
  - what code may execute;
  - what the root model is told each turn: step index, remaining budget, "variable names and sizes", and `Final` (§3.1, p. 3).
- **[Src] What it says it leaves alone:** the reasoning algorithm (abstract).
- **[Syn]** Two of those changes alter what the root model sees and can do, which matters for this project's hypothesis (Gap 1):
  - the per-turn observation is variable metadata, and no stdout is described;
  - **all imports are disabled** (§3.4).
- **[Hyp]** Disabling imports could block `import re`, unless the runtime preloads it. The paper doesn't say.

## Synthesis, hypotheses, open questions

### a. What happens when the budget runs out?
- **[Src]** It's a **hard stop**. `BudgetExceeded` makes the runtime return `ok: False` with whatever `Final` holds (Alg. 1, lines 5–7, p. 5; §3.3, p. 4). Reaching the step limit returns "max steps reached" (line 15).
- **[Src]** No final answer is forced.
- **[Src]** **The model does see its remaining tokens and cost** in each user message (§3.1, p. 3).
- **Not stated:** how a stopped run with an empty or partial `Final` is scored.

### b. What the tight budget cuts
- **[Src]** The budgets are $2.00 (loose) and $0.10 (tight). From loose to tight, success drops 17.4, 17.6, 17.8 and 16.9 points across the four task categories (Table 3).
- **[Src]** The author attributes the drop to "early termination and reduced recursion depth" (§6.3).
- **[Syn]** Only the dollar cap is varied. It caps the total spend of a run, root calls and (per "each LLM call") presumably sub-calls too. It works like a run-length cap whose effective turn count depends on how many tokens each call uses.
- **[Syn]** It is **not a per-turn read limit**, and the step cap itself is never varied.

### c. No-sub-call configuration, prompt variation, output truncation?
- **[Src]** **No to all three.** There's no variant without sub-calls: the baselines are direct LLM, RAG + LLM and sequential RLM (§5.3), and the ablations remove async, budget or sandbox (Table 5).
- **[Src]** No prompt variation is reported.
- **Not stated:** any stdout truncation. The model is shown variable names and sizes instead.

### d. Is the sequential baseline Zhang et al.'s code?
- **[Src]** The paper doesn't say how the sequential baseline was run. The implementation is the author's own, about 3,200 lines in Python 3.10 (§4).
- **[Syn]** The baseline matches the author's runtime at K = 1: Table 1's P90 (24.3) equals Table 4's K = 1 row, and Table 1's P95 (31.7) equals Table 5's "No async" row.
- **Not stated:** use of alexzhang13/rlm, or any version of it.
- **[Unv]** Whether github.com/Mukesh-SCS/rlm-async (p. 13) forks that library. Not checked.

### e. Does async change the answers? Are failed sub-calls reported?
- **[Src]** Async barely changes success: 79.4 vs. 79.1 (Table 5); "negligible impact on accuracy" (§7).
- **[Src]** Failure modes are listed without counts: budget exhaustion, step limits, sandbox timeouts, incorrect outputs (§8.7).
- **[Src]** Rate-limit events are counted (Table 4), but how they're handled isn't stated.
- **[Src]** **Dropped, failed or timed-out sub-calls are not reported.**
- **[Syn]** So the paper gives no evidence on silent sub-call loss of the kind behind this project's batching bug.

### f. What could be reused?
- **[Src]**
  - **Budget accounting:** four cumulative counters, each with a hard limit, checked before and after every call (Eq. 2).
  - **Cost reporting:** pluggable per-token pricing (§3.3); mean, standard deviation and max cost per task.
  - **Traces:** per-step JSON logs of prompts, responses, timestamps and budget use (§4).
  - **Other reported metrics:** P50–P99 latency, rate-limit events and sandbox-violation counts.
- **[Syn]** If the hard stop is adopted: report how stopped runs are scored, and count them separately.

### g. Re-checking the PARTIAL verdict
- **[Syn]** Read strictly, it is **closer to RELATED.** The varied setting is a dollar cap, not a prompt, truncation length or iteration cap. And it's varied only with sub-calls on, never at depth 0.
- **[Syn]** It's PARTIAL only if a cost cap that ends runs early counts as an "iteration cap". That's a reasonable but loose reading.
- **Confidence:**
  - high that it is *not* PRE-EMPTS;
  - moderate that it's RELATED rather than PARTIAL.

  This revises the earlier post-ingest note (vault), which said it "fits PARTIAL".
- **What would change it:**
  - the released code or an appendix showing that the step cap T or the token caps were swept, which would make it PARTIAL;
  - a no-sub-call run reported with Δ (depth 1 − depth 0), which would require re-checking for PRE-EMPTS.
