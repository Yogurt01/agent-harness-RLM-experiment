# ABS-RLM: Async Budgeted Sandbox Runtime for Recursive Language Models (Tripathi 2026)

Short note, in our own words, on a paywalled book chapter. It was read in full on 2026-11-05 to resolve one of the two Gap 1 citation-search entries left open on 2026-10-26 ([docs/reading-list.md](../docs/reading-list.md)). Rewritten on 2026-12-31 for the public repository: the earlier version reproduced the chapter's tables and short quotes; this note does neither. Labels as in [README.md](README.md).

## Citation
M. M. Tripathi. Async Budgeted Sandbox Runtime for Recursive Language Models: Improving Reliability, Cost Stability, and Safety. In I. Maglogiannis et al. (eds.), *Artificial Intelligence Applications and Innovations (AIAI 2026)*, IFIP AICT 793, pp. 33–46. Springer Nature, 2027. DOI [10.1007/978-3-032-30801-6_3](https://doi.org/10.1007/978-3-032-30801-6_3).

## What the chapter does [Src, paraphrased]
- It changes the execution layer of an RLM, not its reasoning method.
- Three parts:
  - independent sub-calls run concurrently, with a limit on how many run at once;
  - hard caps on tokens, cost and steps end a run when they are reached;
  - generated code runs in a restricted sandbox with a per-step time limit.
- The root is told its remaining budget and the names and sizes of its variables each turn.
- The evaluation uses one hosted model and a simulated backend, with mostly synthetic tasks (document QA, numerical aggregation, summarisation, code understanding), one seed and greedy decoding.
- It reports latency, cost spread, success rate, rate-limit events and sandbox violations, with ablations that remove each of the three parts.

## Main claims, in summary [Src, paraphrased]
- Concurrency lowers tail latency several-fold against sequential execution, with almost no change in success.
- Budget caps make cost per task far more predictable. Tight caps cost success, which the author attributes to early termination and shallower recursion.
- Removing the sandbox lets unsafe code run in a minority of runs.

## Points we noted when reading [Syn]
- Some summary percentages in the text describe changes in standard deviation rather than variance, and one headline ratio is not the largest one reported.
- The text gives different numbers of runs per configuration in two places.
- Several facts needed to reproduce the work are not given: which backend produced which result, how success is scored, the system prompt, the step and token cap values, and the configuration of the full system in the ablation.
- No variance across seeds or repeated runs is reported. Dropped or failed sub-calls are not counted.
- The sequential baseline is the author's own runtime with concurrency off. Use of the RLM authors' library is not stated.

## Relation to this project
- **[Syn] Classification: RELATED (borderline PARTIAL).**
  - Only the cost cap is varied, always with sub-calls on.
  - There is no depth-0 variant, so no depth 1 − depth 0 difference is reported.
  - No prompt or output-truncation variation is reported.
  - It would count as PARTIAL only if a cost cap that ends runs early is read as an iteration cap.
- **[Syn]** Two design choices change what the root can see and do: each turn shows variable metadata rather than printed output, and imports are disabled in the sandbox.
- **[Hyp]** Disabling imports could block common modules such as `re` unless the runtime preloads them. The chapter does not say.
- **[Unv]** Whether the author's public code repository forks the RLM library was not checked.
- **Reusable ideas [Syn]:** cumulative budget counters checked around every call; reporting the mean, spread and maximum cost per task; per-step JSON traces; counting stopped runs separately from wrong answers.
- **What would change the classification:** released code or an appendix showing that the step or token caps were swept (PARTIAL), or a no-sub-call run with a depth difference (re-check for pre-emption).
