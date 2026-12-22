# What depth adds once the depth-0 baseline is controlled: 16K findings with Qwen3-4B on OOLONG-synth

> **Notes for the mentor (process, not findings).**
> - **Status (updated 2026-11-16):** first DRAFT for the mentor; not for circulation; format and length not fixed. Both are asked of the mentor in Report 05 [C55]. Added on 2026-11-16: post hoc 95% intervals for the main effects, the read-budget experiment at 128K (131,072 tokens; exploratory only) and a descriptive table across settings [C69–C93]. Added on 2026-11-19: the second-model results (Qwen3-8B, redesign (c')) in Sections 5, 6, 7 and 9 [C94–C105]. Added on 2026-11-30: the clean depth-0 baseline L0 (end of Section 4, Limits, Open questions) [C106–C112] and a descriptive summary of the root-level labelling formats (Section 10) [C113–C120]. Added on 2026-12-09: splitting responsibility between the LLM and the harness (Section 11: formats and helpers for the root, the harness-labelled context, the planner + harness executor at 16K and its replication at 131K) [C121–C134]. Added on 2026-12-16: general-harness diagnosis and attempts (Section 12: stage diagnosis and its validation, coverage gate, B2 − B1 with the B1 re-run pending, map-extract v1 and v2, the stored 8B runs, the experiment ledger) [C135–C147]. Updated on 2026-12-17: the B1 re-run result (B2 − B1' CONFIRMED) in Section 12 [C143]. Added on 2026-12-23: why the coverage gate failed, the B1 re-run's run details, the structured sub-call replies (SO) STOP with why SO roots delegated less, and the deadline guard's late hard stop (Section 13) [C148–C153]. Also added on 2026-12-23: the general reading measure coverage v2, its registered validation (v2.0 FAIL, v2.1 PASS) and its comparison with the earlier measures (Section 14) [C154].
> - **Why this draft:** after the review of Report 04 (received 2026-11-07, recorded 2026-11-09), the next step is the 16K findings with an explicit scope; a second model comes only after this draft, and both directions at 128K (131,072 tokens) come later [C55]. Since then, the read-budget direction at 128K has results, exploratory only because its registered determinism sample failed (Section 6 and the appendix) [C85–C91]; the second model (Qwen3-8B, redesign (c')) is complete; neither of its confirmatory tests was detected (Section 6) [C96, C97]. *Updated 2026-11-19: this sentence previously said that the second model was running and had no results yet.*
> - **What is where:** claim IDs in square brackets refer to the ledger in [findings-16k-outline.md](findings-16k-outline.md) (value, exact p, n, role, source); its unrounded values are written by `experiments/rlm-repro/tools/findings_values.py` to `experiments/rlm-repro/outputs/findings_values.txt`. Labels: [Syn], [Hyp], [OQ], [Unv]. Aggregates only.

**Scope:** Qwen3-4B-Instruct-2507, OOLONG-synth trec_coarse, 16K tokens, 2 context windows, one read budget (20,000-character cut, 12-turn cap) [C52]. Results at 128K (131,072 tokens) use other tasks and are in the appendix [C61, C65]. A second model of the same family, Qwen3-8B, was run on the same tasks as a scope check (Section 6) [C94]. *Updated 2026-11-19: the scope previously named Qwen3-4B only.*

**Reliability statements (from CLAUDE.md)** [C54]:
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout) [C54]. They are never evidence for or against recursion and are not used here [C54].
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output [C54].
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained [C54].
- Gap 1 is a hypothesis [C54]. Novelty is not claimed. Prior-work check in the sources searched: no pre-emption found; one PARTIAL entry (SRLM) and two RELATED entries (Tripathi 2026, borderline PARTIAL; Zhou et al. 2026) [C51].

## 1. Question and motivation

Recursive language models (RLMs) keep a long input outside the model's context window: the input is a variable in a Python REPL, and the root model writes code that inspects it, splits it and calls a model on the pieces [C39]. Zhang et al. label the variants by recursion depth: depth 0 has the REPL but no sub-calls, depth 1 adds calls to a sub-LLM, and deeper levels add recursive RLM calls [C40]. Their Observation 2 states that recursive sub-calling "provides strong benefits on information-dense inputs" [C43].

In Zhang et al., however, depth 0 runs with its own system prompt, "RLM with REPL (no sub-calls)", which offers no sub-call tool [C41]. The two prompts differ in more than that tool: the depth-1 prompt also carries guidance on how to use sub-calls and how to batch them [C42] [Syn]. A depth-1 minus depth-0 difference therefore mixes two changes, the availability of sub-calls and the system prompt [C41, C42] [Syn]. Zhang et al.'s Table 1 reports single runs without confidence intervals [C44].

Alizadeh et al. (SRLM) re-ran depth 0 and depth 1 with their own fixed setup [C45]. Comparing the two papers, depth-1 scores agree more closely than depth-0 scores [C46] [Syn], and SRLM does not state whether its variant without sub-calls uses Zhang et al.'s depth-0 prompt [C47]. Our working hypothesis, Gap 1, is that the measured recursion effect may depend on the depth-0 baseline's prompt and read budget (truncation length, iteration cap), none of which is fully documented in both papers [C48] [Hyp].

Our research question is: "What exactly does recursion contribute beyond better information access and a properly controlled baseline?" In this draft, the controlled baseline uses the same system prompt at both depths; at depth 0 the prompt still advertises sub-calls, which are blocked (the root may attempt them and receives an error) [C3, C56] [Syn].

In short, with Qwen3-4B at our setting the gain of depth 1 over the paper-style depth-0 prompt (+13.125 points) is the sum of a detected prompt effect (+16.875 points) and a prompt-matched depth effect (−3.75 points) that was not detected [C26, C27, C10, C12] [Syn]. *Updated 2026-11-19: "with Qwen3-4B" added; with Qwen3-8B on the same tasks the prompt effect was not detected and depth 1 against the paper-style prompt was −2.5 points (exploratory), so this decomposition is shown for Qwen3-4B only [C96, C101] [Syn].*

## 2. Setup

All runs except the second-model experiment of Section 6 use Qwen3-4B-Instruct-2507, served by vLLM 0.8.5.post1 on two T4 GPUs, on OOLONG-synth trec_coarse tasks at 16,384 tokens [C52]. The read budget is fixed throughout: REPL output is cut at 20,000 characters, and the root has a 12-turn cap [C52]. Root calls may generate up to 2048 tokens and sub-calls up to 1024 tokens, with 900 s per task [C52]. The RLM library is unmodified; depth-0 blocking and other changes are runtime patches [C52]. *Updated 2026-11-19: the first sentence previously said that all runs use Qwen3-4B; the second-model runs use Qwen3-8B with the same tasks, seeds, read budget and test [C94].*

The 40 tasks are questions over 2 context windows, 20 tasks per window [C52]. Every arm runs each task with seeds 1–4, so each arm has 160 runs [C52]. The arms are:
- **P**, depth 0 with an adapted version of Zhang et al.'s depth-0 prompt (App. C (2)), read as "the prompt as implemented" with the library's metadata message [C1];
- **P'**, the same as P without one sentence of that metadata message that mentions sub-LLM calls [C2];
- **L**, depth 0 with the library's own default prompt, which is also the depth-1 prompt, with every sub-call blocked [C3];
- **d1**, depth 1 with the library prompt and sub-calls served by the same model [C4];
- **H1** (P plus the library's read-budget paragraph) and **H2** (L without its orchestrator addendum), both at depth 0 [C8, C9];
- **d1_oracle**, **noisy073** and **noisy090**, depth 1 with single-question sub-calls answered from gold labels, always or with probability 0.73 or 0.90 [C5, C6, C7].

The outcome is "fully correct" (score 1.0); a base rate is the % of runs fully correct, seed-averaged per task, and an effect is the mean over tasks of the per-task difference, in points [C10, C52]. Each comparison uses an exact two-sided paired sign-flip test with the task as the unit, and Holm's procedure within each pre-registered family [C10]. Every confirmatory test was fixed in a pre-registration before its run, together with its reading [C10, C12, C13]. The model-based minimum detectable effect (MDE) at 40 tasks × 4 seeds is 13.0 points, assuming that depth-1 noise equals 16K depth-0 noise, which is unverified [C53]. The MDE is a property of the design, not a threshold for the size of a true effect; "not detected" means that the test did not reject, and not detected ≠ no effect [C53].

Whether a depth-1 comparison is about recursion that was used is decided by a pre-registered condition, G3: at least 5 of the 40 tasks must have a completed sub-call in at least 2 of 4 seeds [C23].

| Arm | Fully correct (fraction; % of runs, seed-averaged per task) | ID |
|---|---|---|
| P | 1/4; 25% | [C1] |
| P' | 43/160; 26.875% | [C2] |
| L | 67/160; 41.875% | [C3] |
| d1 | 61/160; 38.125% | [C4] |
| H1 | 5/16; 31.25% | [C8] |
| H2 | 53/160; 33.125% | [C9] |
| noisy073 | 67/160; 41.875% | [C6] |
| noisy090 | 69/160; 43.125% | [C7] |
| d1_oracle | 81/160; 50.625% | [C5] |

## 3. Result 1: the depth-0 prompt matters

At depth 0, the library prompt L was fully correct in 41.875% of runs (seed-averaged per task) and the adapted paper prompt P in 25% [C1, C3]. The difference L − P = +16.875 points (21 tasks up, 4 down, 15 tied) has exact p = 0.000328 and was **detected** under Holm over the three 16K confirmatory tests [C10]. Its post hoc 95% interval is +8.8 to +25.0 points; it ignores that the 40 tasks share 2 context windows, so it may be too narrow [C69]. The pre-registered reading applies: "the prompt part of Gap 1 is supported **at this setting** (Qwen3-4B, 16K, 20,000-character cut, 12-turn cap)" [C10]. With a second model, Qwen3-8B, on the same tasks, the same contrast was not detected (Section 6) [C96].

An implementation detail did not explain the gap. Arm P received the library's metadata message, which includes a sentence about sub-LLM calls although P has none [C2]. Removing that sentence (P') changed fully correct by +1.875 points (11 up, 11 down, 18 tied; exact p = 0.787884), which was **not detected** [C11]. In the rule's words, "the metadata sub-LLM sentence does not explain the L − P gap at ≥ ~13 points (MDE at 40 × 4; a smaller effect may go undetected)" [C11]. Arm P therefore stays the paper-style baseline, read as the prompt as implemented [C11] [Syn].

The prompt effect has the same sign in both trec_coarse windows: +13.75 points in one and +20 points in the other [C37]. With only 2 windows, a window effect cannot be separated from differences between tasks [C37] [OQ]. Which prompt feature is responsible is open (Section 6) [C17, C18].

## 4. Result 2: depth with matched prompts

In the prompt-matched comparison, Step A, depth 1 with the library prompt was fully correct in 38.125% of runs against 41.875% for L at depth 0 (seed-averaged per task) [C3, C4, C12]. The difference Δ_L = d1 − L = −3.75 points (6 tasks up, 10 down, 24 tied) has exact p = 0.373169 and was **not detected** [C12]. Its post hoc 95% interval is −10.6 to +2.5 points [C71]. Read descriptively, the upper bound of +2.5 points leaves little room for a large prompt-matched depth-1 gain at this setting; the interval ignores that the 40 tasks share 2 context windows, so it may be too narrow, and it is not a test and does not change the reading below [C71] [Syn]. G3 passed with 31 of 40 tasks, so this comparison concerns recursion that the root actually used, not mere availability of sub-calls [C23].

The pre-registered reading is that no recursion effect of at least the MDE was detected at this setting [C12, C53]. Not detected ≠ no effect: an effect below the MDE in either direction may exist, and the MDE itself assumes depth-0 noise because depth-1 noise is unknown [C12, C53].

The baseline in Step A is not a depth-0 run without sub-calls in every sense [C56]. Step A compares "sub-calls served" with "sub-calls advertised but blocked": in arm L the root attempted sub-calls in 87 of 160 runs, 12,721 attempts in total, and each attempt returned an error [C56]. Arm P does not advertise sub-calls, but its prompt differs from the depth-1 prompt in other ways [C1, C41, C42]. No baseline therefore differs from depth 1 in exactly one factor; P and L bracket the question from two sides, one without the advertised tool and one with the matched prompt [C12, C26, C56] [Syn].

The paper-style comparison tells a different story. Depth 1 against P gives Δ_P = +13.125 points (16 up, 5 down, 19 tied; exact p = 0.010267; post hoc 95% interval +4.4 to +22.5) [C26, C72], an exploratory contrast that mixes recursion with the prompt effect [C26]. The three contrasts are linked by an identity: Δ_P = (L − P) + Δ_L, that is 21/160 = 27/160 + (−6/160) [C27]. A reader who compared depth 1 with the paper-style depth-0 prompt would see a gain of about 13 points; with the prompt matched, the gain was not detected and its estimate is negative [C26, C27, C12] [Syn]. This is the confound that the research question asks about: at this setting, with Qwen3-4B, the measured depth gain depends mainly on which depth-0 prompt serves as the baseline [C10, C12, C27] [Syn]. *Updated 2026-11-19: "with Qwen3-4B" added; with Qwen3-8B neither contrast against L was detected and depth 1 against P was −2.5 points (exploratory), so this dependence is shown for Qwen3-4B only [C96, C97, C101] [Syn].*

| Contrast (role) | Value (fraction; points) | Up / down / tied | Exact p | 95% interval (post hoc) | ID |
|---|---|---|---|---|---|
| L − P (confirmatory, detected) | 27/160; +16.875 | 21 / 4 / 15 | 0.000328 | [+8.8, +25.0] | [C10, C69] |
| Δ_L = d1 − L (confirmatory, not detected) | −6/160; −3.75 | 6 / 10 / 24 | 0.373169 | [−10.6, +2.5] | [C12, C71] |
| Δ_P = d1 − P (exploratory) | 21/160; +13.125 | 16 / 5 / 19 | 0.010267 | [+4.4, +22.5] | [C26, C72] |

**Clean depth-0 baseline (added 2026-11-30).** A later pre-registered experiment added the depth-0 arm L0: arm L's prompt with exactly the text tied to sub-calls deleted, and a REPL without the sub-call functions [C106, C107]. Its d1 rows come from the registered fallback session (version 26), because the determinism gate of version 25 failed (d1 9 of 10 sampled runs identical) [C112]. L0 roots made no sub-call attempt at all, and G3 was met with 31 tasks [C110].

| Contrast (role) | Value (fraction; points) | Up / down / tied | Exact p | ID |
|---|---|---|---|---|
| T1 = d1 − L0 (confirmatory, not detected) | 0/160; 0.0 | 12 / 13 / 15 | 1.000000 | [C107] |
| T2 = L − L0 (confirmatory, not detected) | 6/160; +3.75 | 13 / 10 / 17 | 0.607597 | [C108] |
| L0 − P (exploratory, uncorrected) | 21/160; +13.125 | 15 / 7 / 18 | 0.021297 | [C109] |

- **Base rates:** fully correct was 38.125% for d1 (version 26) and for L0, 41.875% for L and 25.0% for P [C106].
- **Holm:** over T1 and T2, nothing was rejected [C108].
- **Registered readings:** "no difference ≥ the MDE between recursion (with its sub-call text) and a no-recursion baseline" (T1) and "no cost or benefit ≥ the MDE from advertising blocked sub-calls" (T2) [C107, C108].
- **Deviation:** the first analysis run used a Python without pyarrow and stopped before printing any result. It was re-run once with the project's environment, the same script and the same arguments [C111].
- **Reading [Syn]:** with a depth-0 baseline that has no sub-call text or function, depth 1 scored the same at this setting and power [C107]. Most of the prompt effect L − P (+16.875) is already present without the sub-call text (L0 − P +13.125, exploratory) [C109, C10]. Not detected ≠ no effect [C53].

## 5. Mechanism: what limits depth 1 here

We consider two candidate explanations: the sub-model's answers may not be good enough, or the root's way of splitting the task and combining answers may limit it [C12, C23] [Syn]. Two pre-registered experiments address the first. Both are **upper-bound analyses of one sub-call type, not methods**: a deployed system has no gold labels [C13]. Both were chosen after Step A's result had been seen, so their motivation is post hoc, although each design was fixed before its data existed [C13]. Both use one model, one length and the same 2 windows [C13, C52].

**Oracle.** A sub-call whose prompt contains exactly one context question was answered with that question's gold label as a bare label, without calling the sub-model; everything else was unchanged [C13]. Fully correct rose from 38.125% to 50.625% of runs (seed-averaged per task), an effect of +12.5 points (15 up, 0 down, 25 tied; exact p = 6.1e-05), which was **detected** [C4, C5, C13]. Its post hoc 95% interval is +6.9 to +18.8 points [C74]. The use condition was met with 18 tasks, so the pre-registered reading applies: "the sub-model's single-question label accuracy limits recursion's contribution on this task (Qwen3-4B, 16K, this read budget)" [C25, C13]. The oracle alone does not separate label accuracy from reply format; the noisy oracle below addresses this [C13]. On the 18 tasks where the oracle can act, the effect was +23.61 points (17/72; exact p = 0.000488) [C19].

The effect is confined to the runs whose code sends per-question sub-calls [C34]. In Step A, 51 of 160 runs did so; in those runs fully correct rose from 31.4% (16/51) to 70.6% (36/51) with the oracle [C34]. The other 109 runs were identical in both arms, fully correct in 41.3% (45/109) [C34]. Whether a run sends such sub-calls is the root's own choice, so these groups are self-selected [C34]. For reference, the sub-model labelled single questions correctly in 72.0% of parsable replies [C32].

**Noisy oracle.** The oracle changes two things at once: it makes the replies correct and it makes them bare labels [C13]. The noisy oracle keeps the bare-label format and gives the gold label only with probability q, otherwise a wrong label drawn from the sub-model's own confusion pattern [C14]. At q = 0.73, about the sub-model's accuracy, fully correct was 41.875% of runs [C6]. The primary contrast oracle − noisy073 = +8.75 points (12 up, 0 down, 28 tied; exact p = 0.000488) was **detected** under Holm with the oracle test [C14]. Its post hoc 95% interval is +4.4 to +13.1 points [C75]. In the rule's words, "label accuracy matters at a fixed bare-label format: lowering accuracy from 1 to about the sub-model's level removes a detectable part of the oracle effect" [C14]. At q = 0.90, fully correct was 43.125% of runs, and the exploratory step oracle − noisy090 was +7.5 points (exact p = 0.005859) [C7, C28]. Most of the gain therefore appears between q = 0.90 and q = 1 [C28] [Syn].

The secondary contrast noisy073 − d1, the bare-label format at roughly matched accuracy against the sub-model's own free-text replies, was +3.75 points (exact p = 0.213135; post hoc 95% interval −0.6 to +8.8) and was **not detected** [C20, C76]. This does not show that the reply format is irrelevant [C20] [Syn]. The noisy oracle draws its wrong labels from the sub-model's confusion pattern, so the distribution of wrong labels is kept; what is not kept is which questions are wrong, because the simulation chooses the wrong questions independently, one question at a time [C20]. [Hyp] The sub-model's real errors probably concentrate on harder questions [C20]. The format contrast is therefore not separated from this difference in where the errors fall [C20] [Syn].

[Hyp] For this aggregation task, the per-question strategy pays off only with labels far more accurate than the 4B sub-model's, because most answers combine many labels; in the runs that use it, the root's decomposition is not by itself the limit [C13, C14, C28, C32, C34]. This does not show that a better sub-model would close the gap in practice, and it says nothing about other sub-call types, models or lengths [C13, C20].

With Qwen3-8B (Section 6), the registered reading of T2 by sub-call accuracy was "T2 not detected; consistent with the 4B mechanism (band sub-model like: the 4B analogue is below the MDE)" [C99]. The 8B sub-model labelled 78.2% of its parsable single-question replies correctly; only 60.4% of those replies were parsable, or 68.6% when the replies that are the runner's fixed enforced-limit text are left out, so the accuracy describes a selected subset [C99, C105]. This is a registered reading, not a test, and no oracle experiment was run with Qwen3-8B [C99] [Syn].

## 6. Scope checks

**Information access (exploratory, post hoc).** An observational analysis measured how many of each task's 388 context lines each arm showed verbatim to a model [C57]. Exposure was low in every arm: on average the root saw 0.9% of the lines under P and 3.4% under L and d1, and depth-1 sub-calls added 6.3% by full line, or 25.7% of the questions by question text [C57]. Within arms, coverage showed no clear association with correctness (for example, odds ratio per point 1.299 for L's root, Wald p = 0.0533, and 1.004 for d1's total coverage, p = 0.7545) [C58]. Adjusting for coverage left L's advantage over P unchanged (odds ratio 2.915 → 3.025) and d1 versus L unchanged (0.757 → 0.746) [C59]. Against P' the advantage shrank (2.492 → 1.536), an attenuation the analysis itself judges not robust [C59]. For the "better information access" half of the research question, adjusting for verbatim coverage did not reduce L's advantage over P or change d1 versus L, which is consistent with these two differences not running through how much of the context was shown verbatim [C59] [Syn]. The comparison with P' is ambiguous, and because coverage is itself shaped by the arm, this adjustment is not a mediation estimate [C59, C60] [Syn]. It does not reach access through code, which is how the roots mostly read the context, and as an observational analysis it identifies no causal effect of access [C60].

**Read budget at 128K (131,072 tokens; exploratory only).** A pre-registered experiment cut the REPL output at 2,000 characters instead of 20,000, at depth 0 (L-2k) and at depth 1 (d1-2k), on the 40 tasks at 128K (131,072 tokens); the 20,000-character arms L and d1 were reused from earlier sessions [C85, C86]. Its registered determinism sample failed (14 of 16 sampled reference runs identical: 8 of 8 at depth 0, 6 of 8 at depth 1), so by the pre-registered rule there is no confirmatory analysis, and every contrast below is exploratory and uncorrected [C85, C92]. Fully correct was 30.0% of runs for L-2k and 31.875% for d1-2k (seed-averaged per task) [C86]. The contrasts were B1 = (d1-2k − L-2k) − (d1 − L) = −3.75 points (exact p = 0.470627; post hoc 95% interval −11.9 to +4.4), B2 = L-2k − L = +1.25 points (p = 0.871399; −5.6 to +8.8) and d1-2k − L-2k = +1.875 points (p = 0.720703; −4.4 to +8.8) [C87, C88, C89]. G3 was met with 35 tasks; the 2,000-character cut removed more than 10 characters of output in at least one turn in 24 tasks for L-2k and 28 for d1-2k; h = 1 depth-1 run reached the 5,400 s sub-call limit [C90]. The results file reads these estimates as follows [C91]:

> [Syn] Point estimates only, exploratory: the depth-1 advantage was not larger at the 2,000-character cut than at 20,000 (B1 = −3.75 points), and the 2,000-character cut changed the depth-0 score little (B2 = +1.25 points) although it removed output in 24 of 40 tasks. These estimates give no support at 128K to the idea that depth 1 helps by compensating for a smaller per-turn read budget; they are not evidence of no effect (no confirmatory test; MDE about 18 and 13 points).

**Other context windows.** The window replication repeated G2 and Step A on 8 new context windows of 4 other OOLONG-synth datasets (app_reviews, formality, negation, yahoo; test split; 5 tasks per window), 40 tasks × 4 seeds [C15, C52]. These datasets use a dataset-neutral root instruction, so **absolute scores are not comparable with the trec_coarse runs**; only within-experiment contrasts are read [C15]. The prompt contrast T1 = L − P was +6.25 points (14 up, 10 down, 16 tied; exact p = 0.377799), **not detected**: "no prompt effect ≥ the MDE detected on these windows. G2 is not replicated at this power, and an effect below the MDE may exist" [C15]. The depth contrast T2 = d1 − L was +4.375 points (11 up, 4 down, 25 tied; exact p = 0.118469), **not detected**, with G3 passed on 13 tasks: "as in Step A, no recursion effect ≥ the MDE detected on these windows" [C16, C24]. Neither window-level secondary test was rejected (p = 0.5625 for L − P, p = 0.28125 for d1 − L) [C21, C22]. Per window, L − P ranged from −20 to +50 points, with 3 windows positive, 3 negative and 2 at zero [C38, C21]. On these windows the sub-model's single-question accuracy was 75.76% overall and differed by dataset, from 96.9% (app_reviews) to 67.7% (yahoo) [C33].

**Where T2 comes from (post hoc).** A decomposition of T2, chosen after T2 was seen and therefore post hoc and exploratory, had its plan and script committed before it was computed [C35]. The 115 of 160 task-seed pairs in which no sub-call was attempted are identical in L and d1 and contribute nothing [C35]. All of T2, +4.375 points, comes from the 45 pairs with an attempted sub-call (d1 better in 12, worse in 5, tied in 28) [C35]. In those pairs the L run tried to delegate and was blocked, so the baseline there is "attempted and blocked", not a depth-0 run that never tried [C35]. The 33 pairs with a completed single-question sub-call contribute +3.75 points, and one dataset, yahoo, contributes +3.75 points [C36]. The counts are small and the pairs are not independent; no test is attached [C35, C36].

**Which prompt feature (H1/H2).** On trec_coarse, adding the library's read-budget paragraph to P (A1 = H1 − P) gave +6.25 points (14 up, 8 down, 18 tied; exact p = 0.223943), and removing the orchestrator addendum from L (A2 = L − H2) gave +8.75 points (16 up, 7 down, 17 tied; exact p = 0.052896) [C17, C18]. Neither was **detected**; A2 was not rejected at its Holm level of 0.025 [C18]. The pre-registered reading for both is: "neither feature is shown to carry part of L − P at this power. The other differences remain untested: framing, strategy text, code examples and tool descriptions" [C18]. Exploratory contrasts were H2 − P = +8.125 points (exact p = 0.092222), L − H1 = +10.625 points (exact p = 0.062788) and d1 − H2 = +5 points (exact p = 0.338672), all uncorrected [C30, C31, C29].

**Second model (Qwen3-8B, redesign (c')).** The pre-registered second-model experiment repeated arms P, L and d1 with Qwen3-8B on the same 40 trec_coarse tasks and seeds, with the 900 s task limit enforced at depth 1 (480 runs) [C94]. Base rates were low in every arm: P 19.375%, L 20.625% and d1 16.875% of runs fully correct (seed-averaged per task) [C95]. The prompt contrast T1 = L − P was +1.25 points (7 up, 5 down, 28 tied; exact p = 0.818359) and the depth contrast T2 = d1 − L was −3.75 points (0 up, 5 down, 35 tied; exact p = 0.0625); under Holm over both, neither was rejected, so both were **not detected** [C96, C97]. The pre-registered readings are: "no prompt effect ≥ the MDE detected for this model; G2 is not replicated with a second model at this power, and an effect below the MDE may exist" and, with G3 passed on 15 tasks, "as in Step A, no recursion effect ≥ the MDE detected for this model" [C96, C97, C98]. 9 of 160 depth-1 runs reached the enforced limit, in 8 tasks, so T2 is read as "the effect of depth 1 under the declared 900 s budget" [C98]. Exploratory and uncorrected, T1 on Qwen3-8B minus T1 on Qwen3-4B was −15.625 points (p = 0.004762), and the two T2 values were equal; by the registered reading, "a detection for one model and not for the other is not a difference between the models; the comparison with the 4B is exploratory only" [C100]. Without the 3 tasks with a context overflow, T1 was smaller (+0.7 points), so the overflows do not explain the small T1 [C103]. As with the window replication, all of T2 comes from task-seed pairs in which the L root attempted a sub-call and was blocked [C102]. [Syn] The 16K prompt effect of Qwen3-4B may therefore be specific to that model at this setting; this rests on one second model, of the same family, at 16K, with low base rates and many tied tasks [C104, C105].

Together, these checks do not extend the 16K prompt effect beyond trec_coarse or to a second model, and they leave its attribution open [C15, C18, C96] [Syn]. *Updated 2026-11-19: "or to a second model" added [C96].*

**Across settings (descriptive; not pooled).** The rows below come from four settings that differ in several ways at once (dataset, root instruction, length, P against P', model), so they are not pooled and are not comparable as a single factor; no new p-value is computed [C69, C79, C81] [Syn]. Intervals are the post hoc 95% task-level intervals, with the window-level sensitivity where 8 windows allow it [C69–C83]; none was computed for the second model. *Updated 2026-11-19: the Qwen3-8B rows were added, and "three settings" became "four" [C96, C97].*

*(a) Prompt effect*

| Setting | Effect | Points | 95% interval (post hoc) | Tasks | Windows | Differences from 16K trec_coarse | ID |
|---|---|---|---|---|---|---|---|
| 16K trec_coarse | L − P | +16.875 | [+8.8, +25.0] | 40 | 2 | — | [C10, C69] |
| 16K, 8 new windows | T1 = L − P | +6.25 | [−6.2, +18.8]; window-level [−8.1, +22.5] | 40 | 8 | 4 other datasets (test split); dataset-neutral root instruction | [C15, C79] |
| 128K (131,072 tokens) trec_coarse | L − P' | +10 | [+0.0, +21.4] (35 tasks); [−0.6, +20.6] (40 tasks) | 35 / 40 | 2 | length; other tasks; baseline P' instead of P | [C61, C62, C81, C82] |
| 16K trec_coarse, Qwen3-8B | T1 = L − P | +1.25 | not computed | 40 | 2 | model (Qwen3-8B); 32,768-token server window | [C94, C96] |

*(b) Depth effect with matched prompts*

| Setting | Effect | Points | 95% interval (post hoc) | Tasks | Windows | Differences from 16K trec_coarse | ID |
|---|---|---|---|---|---|---|---|
| 16K trec_coarse (Step A) | Δ_L = d1 − L | −3.75 | [−10.6, +2.5] | 40 | 2 | — | [C12, C71] |
| 16K, 8 new windows | T2 = d1 − L | +4.375 | [+0.0, +8.8]; window-level [−1.2, +10.0] | 40 | 8 | 4 other datasets (test split); dataset-neutral root instruction | [C16, C80] |
| 128K (131,072 tokens) trec_coarse (Step A-131K) | Δ_L = d1 − L | +5.625 | [−1.2, +13.8] | 40 | 2 | length; other tasks | [C63, C83] |
| 16K trec_coarse, Qwen3-8B | T2 = d1 − L | −3.75 | not computed | 40 | 2 | model (Qwen3-8B); 900 s task limit enforced at depth 1 | [C94, C97] |

A lower bound of +0.0 (T2; H-131K on 35 tasks) touches zero because the task-level differences are discrete [C80, C81].

## 7. Limits

- **Two models of one family.** Everything here is Qwen3-4B-Instruct-2507 except the second-model scope check with Qwen3-8B, and at depth 1 the sub-model is the root model itself [C52, C94]. *Updated 2026-11-19: this item previously read "One small model".*
- **Second model.** The Qwen3-8B results rest on low base rates (about 20 points per arm) and many tied tasks (28 of 40 for T1, 35 of 40 for T2); only 60.4% of its single-question replies were parsable, or 68.6% without the enforced-limit replies, so its sub-call accuracy describes a selected subset; 9 depth-1 runs reached the enforced limit; one model of the same family at one length [C105].
- **Two context windows.** The 40 trec_coarse tasks are questions over 2 windows, so tasks within a window share one context and are not independent; the task-level p-values may be too small [C37, C13] [Hyp].
- **Low base rates and many ties.** No arm is fully correct in more than 50.625% of runs, and many tasks are tied between arms (24 of 40 in Step A) [C5, C12].
- **MDE.** About 13 points at 40 × 4 under depth-0 noise; depth-1 noise is unknown, and not detected ≠ no effect [C53].
- **No single-factor depth-0 baseline.** L advertises sub-calls that are blocked, and the root tried them in 87 of 160 runs; P does not advertise them but differs in prompt [C56, C1]. The two baselines bracket the depth question rather than isolate it [C56, C1] [Syn]. *Updated 2026-11-30: the clean depth-0 baseline L0 removes the sub-call text and functions; T1 = d1 − L0 was 0.0 points, not detected [C107]. L0 removes a bundle (the deleted text, the metadata sentence and the absent functions), and T1 and T2 do not separate its parts; the d1 rows are a re-run (version 26) [C107, C112].*
- **Mechanism results are upper bounds.** The oracle experiments use gold labels for one sub-call type, have post hoc motivation, and do not separate reply format from where the errors fall [C13, C20].
- **Information access is measured only as verbatim exposure.** Access through code is not measured, and the coverage analysis is observational [C60].
- **The read-budget part of Gap 1 is only partly examined.** At 16K all runs use one cut length and one turn cap [C52]. The truncation part has data at 128K (131,072 tokens), where a 2,000-character cut was compared with 20,000, but only at an exploratory level, because the registered determinism sample failed [C85, C87, C88]. The iteration cap is untested [C48, C52].
- **Bootstrap intervals may be too narrow.** The 95% intervals are post hoc task-level percentile bootstrap intervals; they ignore that tasks share context windows (2 in each trec_coarse setting) and change no pre-registered reading [C69]. A2's interval excludes zero while its pre-registered exact test did not reject at its Holm level (p = 0.052896 against 0.025) [C93, C78, C18].
- **Depth 1 at 128K is not reproduced exactly across sessions.** 8 of 8 sampled depth-0 runs but only 6 of 8 depth-1 runs were identical in a later session: one run crossed the wall-clock 900 s timeout one iteration earlier, and one received a differing reply within a concurrent batched sub-call ([open-issues.md](open-issues.md), §9) [C92].
- **Multiplicity across families.** Holm is applied within each family only. Across all 11 confirmatory tests that were run (16K: 3; 128K: 2; mechanism: 2; window replication: 2; attribution: 2), a Bonferroni level of 0.05/11 ≈ 0.0045 would still keep the three detected tests (p = 0.000328, 6.1e-05 and 0.000488) [C68] [Syn]. *Updated 2026-11-19: with the second model's 2 tests, 13 confirmatory tests were run; at 0.05/13 ≈ 0.0038 the three detected tests are still kept [C68] [Syn].*
- **Other lengths.** Results at 128K (131,072 tokens) come from other tasks and are reported in the appendix, not in the findings above; the read-budget experiment at 128K is summarized in Section 6 as exploratory only [C61, C65, C85].
- **Gap 1 is a hypothesis** [C48, C54]. Our P is an adapted version of Zhang et al.'s depth-0 prompt as implemented in one library version, not their original setup [C1].
- **Scorer.** The upstream OOLONG-synth scorer was used unchanged; its protocol as defined by the benchmark's authors has not been read at first hand [C49] [Unv: source to be checked].

## 8. Related work

**RLMs.** Zhang et al. introduce the RLM scaffold and its depth labels and report that recursive sub-calling helps on information-dense inputs [C39, C40, C43]. Their depth-0 baseline uses its own prompt without the sub-call tool, so their depth comparisons change the prompt as well as the sub-calls [C41, C42] [Syn].

**SRLM.** Alizadeh et al. re-run depth 0 against depth 1 with a fixed setup [C45]. Comparing their numbers with Zhang et al.'s, depth-1 scores agree more closely than depth-0 scores, and SRLM does not state which depth-0 prompt its variant without sub-calls uses [C46, C47] [Syn]. Later versions of the SRLM preprint have not been checked [C50] [Unv: source to be checked].

**Prior-work check.** A citation search of the papers citing either preprint, in the sources searched, found no paper that pre-empts this question [C51]. In plain terms, PARTIAL means that a paper answers part of the question: SRLM is the only such entry, because it re-runs depth 0 against depth 1 with a fixed setup, which is part of what Gap 1 asks [C51, C45]. RELATED means that a paper is relevant but makes no controlled depth-0 versus depth-1 comparison: Tripathi 2026 varies only a cost budget with sub-calls always on (borderline PARTIAL if a cost cap that ends runs early counts as an iteration cap), and Zhou et al. 2026 vary context length for single model calls, without a REPL [C51]. The search covered the sources searched only, and absence of evidence does not establish that the question is new; we make no such claim [C51].

## 9. Open questions

- [OQ] **Is the pattern specific to Qwen3-4B?** Reason: with Qwen3-8B on the same tasks, the prompt effect was not detected and the matched-prompt depth effect was again not detected [C96, C97]; the 4B prompt effect may be specific to that model [C104] [Syn], but this rests on one second model of the same family at 16K, with low base rates, and the comparison between the models is exploratory only [C100, C105]. *Updated 2026-11-19: this item previously said "(in progress)" and that the second-model experiment was running and had no results yet.*
- [OQ] **Which features of the library prompt carry the 16K prompt effect?** Reason: neither one-feature variant was detected, and framing, strategy text, code examples and tool descriptions remain untested [C18].
- [OQ] **Is there a prompt-matched depth effect below the MDE, and how much does the blocked-but-advertised baseline shape Δ_L?** Reason: Step A was not detected, the MDE assumes depth-0 noise, depth-1 noise is unknown, and the root attempted blocked sub-calls in 87 of 160 L runs [C12, C53, C56]. *Updated 2026-11-30: against L0, which advertises no sub-call, T1 was 0.0 points and T2 (L − L0) +3.75 points, both not detected [C107, C108]; an effect below the MDE is still not excluded [C53].*
- [OQ] **Why does the sign of the prompt effect vary across the windows of other datasets?** Reason: per-window L − P ranged from −20 to +50 points, and the window-level test was not rejected [C38, C21].
- [OQ] **How much of the mechanism gap is reply format rather than which questions are answered wrongly?** Reason: the format contrast was not detected, but the simulation keeps the distribution of wrong labels, not their placement on harder or easier questions [C20].
- [OQ] **Does the read budget change the measured recursion effect?** Reason: at 16K all runs use one cut length and one turn cap [C48, C52]; at 128K (131,072 tokens) the 2,000-character cut gave no support to a larger depth-1 advantage, but only as exploratory point estimates, because the determinism sample failed [C85, C87, C91]; the iteration cap is untested [C48].

## 10. Root-level labelling formats (descriptive summary)

**Added 2026-11-30.** The method phase relabels the single-question sub-call labels of existing depth-1 runs offline, with prompts fixed by us and no root, and scores the change at the answer level. The answer level is the errors-only answer of `822da80` (an upper bound under exact aggregation, not an end-to-end score) [C113, C120]. S1 is the 50 depth-1 runs of Step A in rule-resolved tasks, 32 of them fixable [C113].

| Experiment | Status | Data | Result (fixed / broken / net; exact p) | Decision | ID |
|---|---|---|---|---|---|
| Sub-call formats: R1-keyed (numbered batches of 10) | pre-registered | S1 | 15 / 1 / 14; p = 0.000519 | GO (net 14 ≥ 14; Holm rejected) | [C113] |
| Sub-call formats: R3 (label definitions) | pre-registered | S1 | 11 / 1 / 10; p = 0.006348 | STOP (net 10 < 14) | [C113] |
| Sub-call formats: R2 (yes / no, scored) | pre-registered | S1 | not sent (scoring sanity check failed) | STOP (incomplete) | [C113] |
| R1-keyed robustness: three new batchings P1–P3 | pre-registered | S1 | 10 / 3 / 7 (p = 0.092285); 16 / 2 / 14; 15 / 2 / 13; median 13 | NOT ROBUST (median 13 < 14) | [C114] |
| R2 diagnosis | descriptive | 3 sanity prompts | the model's own greedy reply to the false sum is "yes"; scored tokens match generated tokens | R2 closed | [C115] |
| Exploratory A: voting over 20 replies (4 batchings) | post hoc | S1 | 16 / 1 / 15; p = 0.000275 (15-reply control the same) | none | [C116] |
| Exploratory B: count correction (BBSE, cross-fit) | post hoc | S1 | R3 13 / 2 / 11; R1-keyed 13 / 2 / 11; original labels 3 / 4 / −1 | none | [C117] |
| Ceiling at the level of fully correct runs | descriptive | version 26, 160 runs | comparison runs only: about 6.8 points with the observed share, at most 9.4; both groups 13.5, at most 18.8; MDE about 13 | none | [C118] |
| Cross-partition voting on 131K data (A20) | pre-registered | Step A-131K runs (20 fixable) | 2 / 7 / −5; p = 0.179688 (read budget runs 3 / 6, descriptive) | STOP (net −5 < 9) | [C119] |

**Reading [Syn].**
- **Label level against answer level:** on the 131K data, voting raised label accuracy (76.4% → 81.9%), but at the answer level it broke more runs than it fixed [C119]. The post hoc result on S1 (16 / 1) did not hold there [C116, C119].
- **Batching:** R1-keyed's GO on S1 sat exactly at the threshold and depended on the batching [C113, C114].

**Limits.**
- **Offline:** the prompts are fixed by us instead of written by a root, and the answer level assumes exact aggregation by the root, so every result is an offline upper bound [C120].
- **Small sample:** S1 is 50 runs from 36 tasks over 2 context windows; the runs are not independent and the binomial p is approximate [C120].
- **Designed after results:** the robustness check and the 131K design were chosen after the earlier results were seen. The exploratory A and B are post hoc on the same 50 runs [C114, C116, C117, C120].
- **Not fully independent data:** 606 of S1's 694 question texts recur among the 131K units, and the 131K setting differs (131,072 tokens, max-model-len 65,536) [C120].
- **Ceiling:** the ceiling estimate for comparison runs lies below the task-level MDE [C118].
- **Scope:** one model. Novelty is not claimed; the prior-work check covers the sources searched only [C51].

## 11. Splitting responsibility between the LLM and the harness

**Added 2026-12-09.** After the labelling formats (Section 10), the method phase moved work from the root to the harness in steps, following the mentor's directions of 2026-11-30 and 2026-12-03 [C121–C134].
- **Tests:** every test below was pre-registered. It used the comparison tasks × 4 seeds (24 tasks at 16K, 25 at 131K), intention to treat, the exact sign-flip test with the task as the unit, and Holm within each experiment's family of two tests.
- **MDE:** about 18.3 points at 24 × 4 and 18.0 at 25 × 4 [C121, C128].
- **Control (d1):** the library-prompt depth-1 root of versions 27/28 at 16K (47 of 96 comparison runs fully correct) and Step A-131K (versions 11/12) at 131K (51 of 100) [C132].

**Asking the root to follow a format or use a helper.** In these three experiments the root rarely did what it was asked:
- **Numbered batches (K):** with guidance for numbered batches of 10, the root sent a numbered batch in 14 of 160 runs. K − d1 = +7.2917 points (p = 0.345032, Holm-adjusted 0.690063): STOP [C121].
- **REPL helper (H):** with a REPL helper that labels lines, described in the prompt, the root called it in 0 of 160 runs. H − d1 = −3.1250 points (p = 0.725098): STOP [C122].
- **Helper listed by the library (H2 pilot):** with the helper listed among the library's REPL functions and a short example, the root called it in 0 of 24 runs. The gate of 12 was not passed, so this direction stopped [C123].

**The harness labels, the root counts (HL).** The harness had the sub-model label every line and wrote the labels into the context; the root used the label field in 130 of 160 runs. HL − d1 = +10.4167 points (57 against 47 of 96; p = 0.361523, Holm-adjusted 0.554810): STOP [C124].

**The LLM only plans, the harness labels and counts (HA).** One planner call returns a JSON plan (operation, labels, users) from the question alone, with no context; code counts the harness's labels and computes the answer.
- **16K (registered):** on one label set (W0 seed 1001), HA − d1 = +26.0417 points (72 against 47 of 96). The exact p was 0.041624, Holm-adjusted 0.047134: GO [C125].
- **16K (post hoc):** across the 20 stored label sets, comparison fully correct ranged from 56 to 80 of 96 (mean 72.7083 points). HA was above d1 on all 20 sets and at least the MDE above it on 15 of 20 (descriptive) [C127].
- **131K (registered replication):** HA's task score was the mean over all 20 label sets, and the 131K tasks and windows are new. HA − d1 = +12.8000 points (63.8000 against 51.0000; p = 0.227936, Holm-adjusted 0.350552): STOP [C128].
- **131K (per set, descriptive):** HA was above d1 on all 20 sets (+5 to +25 points), but only the 5 W0 sets reached the MDE [C129].
- **Plans:** the planner's plan was readable in every run at both lengths. It was correct against the task type in 156 of 156 runs at 131K and in 140 of 144 at 16K; there, the 4 argmax runs listed 6 labels instead of 5, without changing the answer [C130].
- *Correction 2026-12-09:* at 16K, HA's answer equalled the answer of counting the labels in code (harness-only) in 144 of 144 runs, but the plan was correct in all three fields in only 140 of 144 (the 4 argmax runs listed extra labels); at 131K the plan was correct in 156 of 156. Statements that the planner was "correct in every run" hold for 131K only [C126, C130].

**The ladder of responsibility (comparison tasks, fully correct).**

| Rung | The LLM | The harness | 16K (24 tasks × 4 seeds) | 131K (25 tasks × 4 seeds) |
|---|---|---|---|---|
| d1 | the root reads, labels through sub-calls and counts | – | 47 / 96 = 48.96 points (control) [C132] | 51 / 100 = 51.00 points (control) [C132] |
| HL | the root counts | labels every line in the context | 57 / 96 = 59.38; +10.4167, p = 0.361523, Holm 0.554810 (**registered**, STOP) [C124] | not run |
| HA | one planner call (plan only) | labels, counts, computes the answer | set W0 s1001: 72 / 96 = 75.00; +26.0417, p = 0.041624, Holm 0.047134 (**registered**, GO) [C125]. Mean of 20 sets: 72.7083; +23.7500 (**post hoc**, no test) [C127] | mean of 20 sets: 63.8000; +12.8000, p = 0.227936, Holm 0.350552 (**registered**, STOP) [C128]. Set W0 s1001: 76 / 100 = 76.00; +25.0000, p = 0.017447 (**descriptive**) [C129] |
| Harness-only | none (the correct plan by construction) | everything | set W0 s1001: 18 of 24 tasks = 75.0% (reference, no test) [C126] | set W0 s1001: 76.00% of the 25 tasks (P0, K131 confirmation; reference) [C132]; mean of 20 sets: equal to HA's, because every plan was correct [C130] [Syn] |

**Cost and time per run.**
- **HA:** one planner call (about 420 prompt and 25 completion tokens). Mean wall time was 0.8 s at 16K and 1.4 s at 131K [C131].
- **Other arms at 16K:** d1 took 86.7 s (mean 94.8 completed sub-calls), K 100.3 s, H 85.0 s and HL 18.6 s [C131].
- **d1 at 131K:** 286.3 s (mean 474.6 completed sub-calls) [C131].
- **Labelling cost of HL and HA:** it was not spent in their sessions. It is about 39 requests per 388-line window at 16K, and 239–269 requests per 3,182-line window at 131K (mean over the 20 sets) [C131].
- **Repeated labelling:** a harness that runs for real labels again for each task [C133].
- **Compact table:** [method-summary-table.md](../results/method-summary-table.md).

**Reading [Syn].**
- **Instructions:** they did not change what the root did: 14 of 160, 0 of 160 and 0 of 24 runs used the offered format or helper [C121–C123].
- **Planner:** once the harness labelled and counted, the planner's part was reliable [C130]. HA's accuracy is then the accuracy of the labels counted in code, so it moves with the label set and not with the plan [C126, C129].
- **Label sets:** at 16K the registered single set gave GO, and post hoc all 20 sets lay above d1 [C125, C127]. At 131K the registered 20-set mean was not detected; the W0 sets gave the same 76 of 100 as the single set would have, and the other 15 sets gave 56–60 [C128, C129].
- **Holm level:** the 16K GO has a Holm-adjusted p of 0.047, close to α [C125]. Holm is applied within each family only [C134].

**Limits.**
- **The harness knows OOLONG's format:** it splits lines by the dataset's instance marker, reads the label set from the first line and implements four operations (compare_two, argmax, argmin, count_one) [C133].
- **Scope of the operations:** HA answers only questions within those operations. At 16K, with the 4 label_independent tasks counted as wrong for HA, HA − d1 on all 40 tasks was +9.3750 points (p = 0.334641) [C133].
- **Labels reused:** every task and seed of a window uses the same stored labels of the full-coverage replay, so label errors are correlated across tasks [C133]. At 131K, 8 of the 20 sets had entered the K131 confirmation [C133]. At 16K the 20-set check was done after the result was known [C127].
- **Controls from other sessions:**
  - **16K:** H, HL and HA are compared with the d1 runs of versions 27/28 [C132].
  - **131K:** HA is compared with the d1 runs of versions 11/12 (max-model-len 65,536; 11 of 156 runs stopped by the timeout; 6 of 8 depth-1 runs identical in the only determinism sample) [C133].
  - **Session effects:** they cannot be separated from the arm effects [C133].
- **Tasks not independent (post hoc, 2026-12-09):** the exact sign-flip tests take the task as the unit, but tasks share in-scope lines. The 24 comparison tasks at 16K use 3 distinct line sets (12, 9 and 3 tasks; 2 groups of overlapping lines), and the 25 at 131K use 4 (9, 8, 6 and 2 tasks; 2 groups). Every task with scope "all" in a window counts the same labelled lines. The p values in this section therefore treat correlated tasks as independent; they were not recomputed ([results/majority-labels-harness.md](../results/majority-labels-harness.md), "Descriptive (post hoc): task dependence and unreadable labels").
- **Overlap with S1:** at 131K, 630 of the 719 distinct questions of the full-coverage S1 set recur, and the planner sees only the question [C133].
- **Labelling not in the session:** the labelling cost is not part of the sessions [C131].
- **Sample:** one model (Qwen3-4B), trec_coarse, 2 windows per length; the 131K replication was motivated by the 16K result [C133].
- **Novelty:** it is not claimed; the prior-work check covers the sources searched only [C51].

## 12. General-harness diagnosis and attempts

**Added 2026-12-16.** After the OOLONG-specific harness of Section 11, the project diagnosed where the d1 runs fail, step by step, and tried task-agnostic harness changes [C135–C147]. All numbers are copied from the results files named in the claims; nothing here is a new analysis.

**Stage diagnosis of the d1 4B runs (descriptive).** Each wrong run gets one primary stage, by the rule H → A → P → D → unknown:
- H: the harness or answer handling;
- A: aggregation of the run's own sub-call outputs;
- P: the sub-call labels;
- D: what the run read.
- **OOLONG:**
  - Scope: 458 of 478 primary d1 runs over S1 16K, K131 and three G datasets. 284 of them are wrong by the registered score [C135].
  - Primary stages of the wrong runs: D 165 (58.1%), P 93 (32.7%), unknown 17, A 5 and H 4 [C135].
  - Gold labels on the lines each wrong run read: 139 of 284 read too little; 145 (51.1%) would have been right from what they read [C136].
  - 205 runs had no completed sub-call, and 203 of them never wrote a sub-call function [C137].
  - count_one questions were fully correct in 0 of 96 runs at every workflow level [C137].
- **OOLONG-Pairs (32K):** INCOMPLETE. 20 of 80 runs (queries 01–05) exist, because one run sent 119,486 requests until the session cap. Mean F1 is 17.78 over the 20 runs and 4.45 over the 80 planned runs (intention to treat) [C140].
- **CodeQA (LongBench v2, 19 tasks):**
  - Accuracy 35.53%, 95% interval 18.42–52.63%; the interval holds the 25% chance level [C141].
  - 69.7% of the runs passed no repository text to a sub-call (W0); the median character coverage was 0.0048 [C141].
- **How the diagnosis was checked:**
  - *Oracle repair (offline):* each stage's own repair rescued all 5 H runs and all 5 A runs; no run was rescued by another stage's repair. Only 4 of 96 P runs were rescued, and 286 of 290 wrong runs need a rerun to test the repair [C138].
  - *Error injection into 168 correct runs:* each of the five injected error forms was detected in every mutant (recall 1.0); precision lower bounds were 0.7149–0.987 [C139].
- **Limit:** the detectors are automatic; the human agreement check was dropped on the project lead's order [C139].
- **Limit:** recall is measured on the injected forms only (templates), not on errors as they occur [C139].
- **Limit:** the oracle repair tests P in only 4 of 290 wrong runs [C138].
- **Limit:** 20 of 478 OOLONG runs are outside the scope rule and are not diagnosed [C135].
- **Limit:** the stage counts describe these runs; no cause is claimed beyond what the detectors measure [C135].
- **Limit:** OOLONG-Pairs covers 5 of 20 queries and is INCOMPLETE [C140].
- **Limit:** CodeQA has 19 tasks, so its interval is wide [C141].
- **Limit:** CodeQA's coverage and levels are defined on characters, OOLONG's on lines; the two are not like for like [C141].

**Coverage gate (pre-registered): STOP.** CF (arm B2 plus a gate) does not accept an answer while less than 90% of the context has been seen, and prompts the root at most twice per run.
- **Result:** CF − B2 = +3.08 points on the S1 official score (13 / 10 / 17 tasks; p = 0.2147, Holm 0.2147): STOP. On CodeQA, CF − B2 was +1.32 points [C142].
- **The prompts did not change the reading:**
  - 147 of 160 CF runs were prompted [C142].
  - Mean gate coverage was 0.0280 before a prompt and 0.0375 after [C142].
  - On S1, coverage reached 0.90 after only one prompt [C142].
- **Prompt effect B2 − B1 (B1 from the older runner):**
  - S1: −14.97 points (14 / 22 / 4 tasks; p = 0.009416, Holm 0.0188) [C143].
  - CodeQA: −13.16 points (−22.37 to −5.26) [C143].
  - B1 came from other sessions and, on S1, another runner without the deadline guard, so this is not a clean prompt effect [C143].
- **B1 re-run in B2's runner (B1'; pre-registered): CONFIRMED** (source [results/b1r-rerun.md](../results/b1r-rerun.md)).
  - B1' scored 40.329 official points over 160 new runs; B2 25.364 [C143].
  - B2 − B1' = −14.97 points (13 / 21 / 6 tasks; p = 0.008456, single test); by the registered rule (p < 0.05 and a difference < 0) the label is CONFIRMED [C143].
  - Fully correct: B1' 38.125%, B2 23.750% (descriptive) [C143].
  - Runs without a completed sub-call, of 144 diagnosable runs: B1' 58, B2 108 (descriptive) [C143].
  - Drift B1' − B1 (older runner): −0.0007 points, 4 / 3 / 33 tasks (descriptive) [C143].
- **Limit:** the 40 S1 tasks come from 2 context windows; p-values over tasks overstate the evidence about new contexts [C142].
- **Limit:** the threshold 0.90 and the 2 prompts were set in advance, not tuned [C142].
- **Limit:** the gate's coverage counts only verbatim runs of at least 200 characters [C142].
- **Limit:** B2 − B1 (older runner) mixes prompt, session and guard; B2 − B1' removes the runner and guard difference but not the session difference: B2 and B1' ran in two batches on the same runner [C143].
- **Limit:** the B1' test covers one benchmark (S1) and 40 tasks from 2 context windows; there is no CodeQA arm [C143].
- **Limit:** the prompt difference is a bundle (system prompt, orchestrator addendum, metadata sentence); the test cannot separate them [C143].

**Map-extract (pilots): v1 STOP, v2 INVALID.** Before the root starts, the harness splits the context into parts and asks the sub-model to list the details each part holds for the question. The root receives these findings in a REPL variable.
- **v1:** ME − B1 = +2.91 official points on S1 seed 1. This is below the registered +5, so the result is STOP [C144].
  - 65 of 80 S1 extraction replies were cut at 1,024 tokens. That limit was copied from the d1 sub-call setting, and the project lead counted it as an implementation error [C144].
- **v2:** parts of at most 4,000 tokens and an extraction limit of 4,096 tokens [C145].
  - 58 of 160 S1 replies were still cut (0.3625 > 0.10), so the result is INVALID, with no score [C145].
  - By the registered stop rule the direction ended; there is no v3 [C145].
- **Limit:** v1 and v2 used one seed each; they are pilots, not tests [C144, C145].
- **Limit:** ME − B1 also mixes the harness step with session and guard differences [C144].
- **Limit:** the extraction replies were never checked against the gold [C144, C145].
- **Limit:** the v2 parameters were chosen after seeing v1, by a rule changed once (deviation) [C145].

**The stored Qwen3-8B runs beside the 4B (descriptive).** On the same 40 tasks, 144 diagnosable runs each, the 8B root:
- ran no completed sub-call in 70.1% of runs (4B 40.3%);
- covered 0.2241 of the in-scope lines on average (4B 0.4541);
- reached W3 in 30 runs (4B 62);
- gave the default answer in 36 runs (4B 9);
- scored 18.984 official points (4B 40.330).

Its sub-call label accuracy per line was higher: 0.8186 against 0.7375 [C146].
- **Limit:** each root's sub-calls were answered by the same model, so any root difference is confounded with the sub-model [C146].
- **Limit:** the 8B runs had an enforced 900 s task limit and 900 s client timeouts; the 4B had other timeouts [C146].
- **Limit:** the two models ran in different sessions and versions [C146].
- **Limit:** there is one stored sample per model; this is descriptive only, not a test of model size [C146].

**Experiment ledger (2026-12-16).**
- **Size:** 75 ideas are recorded: 61 rows, 60 of them run and one (#61, the B1 re-run) pending, plus 14 ideas not run [C147]. *Updated 2026-12-23: #61 has run (CONFIRMED [C143, C149]); the ledger at 2026-12-23 is in Section 13 [C153].*
- **Decisions:** GO 6, STOP 16, INVALID 1, INCOMPLETE 1, descriptive 22; about 154.58 GPU-h before #61 [C147].
- **General-harness phase:** 5 rows (STOP 2, descriptive 1, INVALID 1, pending 1) [C147].
- **STOP reasons (grouping proposed by the agent [Syn]):** the root did not follow the guidance or the harness signal (#39, #40, #41, #56); not enough power, a positive estimate not rejected (#39, #42, #44, #56, #57); one implementation or configuration error (#57) [C147].
- **Limit:** the grouping is a proposal; a row can sit in several groups [C147].
- **Limit:** the ledger is a project record, not a results file [C147].

## 13. Why the gate failed, the B1 re-run, and structured sub-call replies

**Added 2026-12-23.** This section copies its numbers from the results files named in the claims [C148–C153]; it adds no new analysis.

**Why the coverage gate failed (exploratory, after its STOP) [C148].**
- **The prompts did not make the root delegate unread context.** After a prompt, no turn delegated unread context in 142 of 147 prompted S1 runs and 23 of 33 CodeQA runs. On S1, 172 of 291 turns after a prompt read the context in code without a sub-call [C148].
- **The cap accepted re-confirmed answers:** 96 of 147 prompted S1 runs and 11 of 33 CodeQA runs were accepted with an unchanged answer [C148].
- **More reading did not give better answers:** changed S1 answers were 22 better and 15 worse [C148].
- **On B1', the gate's rule would fire in 141 of 151 answered runs.** B1' sends 11,331 of its 13,988 sub-calls as context pieces without a 200-character run [C148].
- **Limit:** exploratory and post hoc. The codes and thresholds were set after the CF result was known; no p-value [C148].
- **Limit:** each prompt's effect is coded in the next turn only [C148].
- **Limit:** one model, two benchmarks; S1 has 2 context windows [C148].

**B1 re-run, run details [C149].** The test is in Section 12 (CONFIRMED) [C143]. The rows below describe the run itself.
- **Runs:** 160 of 160 ok, ended by an answer in 151 and by the default answer in 9, no guard stop; 3.84 GPU-h [C149].
- **Delegation:** 58 of 144 diagnosable runs made no completed sub-call, and all 58 never wrote one. W0 / W1 / W2 / W3 = 45 / 24 / 13 / 62 runs [C149].
- **Limit:** the stage diagnosis is descriptive; its detectors are automatic [C149].

**Structured sub-call replies (SO; pre-registered): STOP [C150].** SO is B1' plus a fixed, bounded JSON reply for every root sub-call (guided decoding, one retry, fixed rendering, one metadata sentence).
- **Primary (S1):** SO 40.168 against B1' 40.329 official points. SO − B1' = −0.161 points (12 / 18 / 10 tasks; exact p = 0.9794). c1 and c2 are not met [C150].
- **No-harm conditions:**
  - CodeQA SO − B1R = −5.263 points (CI −15.79 to 5.26). This is below the registered −5, so c3 is not met [C150].
  - S-NIAH (16K, 50 tasks) SO − B1R = −6.0 points. This is below the registered −4, so c4 is not met [C150].
- **Not INVALID:** 0 cut replies and 0 final format failures in 12,418 S1, 131 CodeQA and 56 S-NIAH calls [C150].
- **Delegation:** SO roots made a completed sub-call in fewer runs than the baseline (descriptive): S1 74 vs 87 of 160, CodeQA 57 vs 60 of 76, S-NIAH 21 vs 29 of 50 [C150].
- **Why SO delegated less (exploratory, after the STOP):**
  - The only turn-1 prompt difference is a 335-character insertion into the metadata message [C151].
  - The two arms' responses part at turn 1 or 2 in every pair [C151].
  - In all 78 pairs where only the baseline delegated, SO never wrote a sub-call, so no structured reply had been seen [C151].
  - Under the same prompt, delegation was reproduced in all 236 reference pairs. Under SO it flipped in both directions: 78 pairs away from a sub-call, 54 towards one [C151].
  - The root's code used the records list in 4 of 286 SO runs [C151].
- **Limit:** one test on 40 tasks from 2 context windows; the MDE is about 6–15 points [C150].
- **Limit:** S-NIAH is one easy retrieval task (one needle, one seed, 50 tasks) [C150].
- **Limit:** SO does nothing in runs without a sub-call, and these are many [C150].
- **Limit:** the design was chosen after seeing S1 and CodeQA data; S-NIAH was frozen before any SO run [C150].
- **Limit:** the delegation analysis is exploratory and post hoc; its p-values are exploratory and the pooling was chosen after the counts [C151].
- **Limit:** there was no neutral-sentence control, so the content of the sentence and a perturbation by any added text cannot be separated [C151].

**The deadline guard's late hard stop [C152].** In one CodeQA SO run, the vLLM server had no request for about 2 h after three turns.
- The hard stop was claimed 663.6 s after the 900 s deadline, although it was due 20 s after it [C152].
- The default answer came 8,665.4 s later. The wall time was 10,229.1 s [C152].
- The kernel's budget then left 4 runs unrun. They were run in an approved continuation kernel whose request bodies were tested byte-identical to the registered runner [C152].
- **Limit:** one run. The cause of the idle period and of the late stop is not established [OQ] [C152].

**Experiment ledger (2026-12-23) [C153].**
- **Size:** 79 ideas are recorded: 64 rows, all run, plus 15 ideas not run [C153].
- **Decisions:** GO 6, STOP 17, INVALID 1, INCOMPLETE 1, CONFIRMED 1, descriptive 24; about 171.98 GPU-h [C153].
- **General-harness phase:** 8 rows (STOP 3, descriptive 3, INVALID 1, CONFIRMED 1) [C153].
- **Limit:** the ledger is a project record, not a results file [C153].

## 14. A general reading measure: coverage v2

**Added 2026-12-23.** This section copies its numbers from the results file named in the claim [C154]; it adds no new analysis.

**Definition [C154].**
- **Units:** the context is split into lines, or into 200-character blocks when it has no usable lines.
- **Read:** a unit is read when its content entered a prompt, either the root's prompt through the output it was shown (cut at 20,000 characters) or a completed sub-call prompt. Repeated lines count once per position.
- **Scanned:** code that went over the context without putting it into a prompt is recorded separately and is not reading.

**Validation [C154].** The pass rule was committed before the run.
- **Version 2.0** counted a unit as read when at least half of its characters were marked.
  - It passed the synthetic check: 13 of 13 cases within 0.02.
  - It failed the check on 38 B1' runs that had seen at least 90% of the lines: only 18 reached 0.85, minimum 0.5102.
  - Roots sent most lines only in part.
- **Version 2.1**, the one allowed revision, counts a unit as read when at least 20 of its characters are marked.
  - It passed both checks: a new synthetic set 14 of 14 (largest error 0.0012), and 38 of 38 runs (minimum 0.9107).

**Comparison with the earlier measures (descriptive) [C154].**
- **S1:** v2.1 agrees with the S1 line measure (mean absolute difference 0.006–0.028) and is well above the 200-character gate measure (B1' 0.2941 against 0.0939).
- **CodeQA:** v2.1 is close to the gate measure (0.014–0.026).
- **S-NIAH:** the gate measure is near 1 in every run (repeated filler matches everywhere), while v2.1 averages 0.20.
- **Correct against wrong runs:** coverage is not higher in correct runs. Mean v2.1, correct against wrong: S1 0.2047 vs 0.3492; CodeQA 0.1435 vs 0.0927; S-NIAH 0.1542 vs 0.2321 [C154].

**Limits.**
- **Limit:** v2.1 was chosen after v2.0 failed on the same 38 runs, so that check is not independent for v2.1; the new synthetic set is [C154].
- **Limit:** coverage measures access, not use: a unit can be read and ignored [C154].
- **Limit:** reformatted content and partial scans are not detected, and short units (under 24 characters) match only inside longer texts [C154].
- **Limit:** one model; the comparisons and the correct/wrong split are descriptive and post hoc [C154].

## Appendix: 128K (131,072 tokens) results

Two pre-registered confirmatory tests were run at 128K (131,072 tokens) with the same model, read budget and arms as above, except that the paper-style baseline is P' and the server's context is 65,536 tokens (family "long input", Holm over both tests) [C61, C63, C66].

| Contrast | Fraction | Points | Up / down / tied | Exact p | 95% interval (post hoc) | Role | ID |
|---|---|---|---|---|---|---|---|
| H-131K: L − P' (35 tasks; P' 6/35, L 19/70) | 1/10 | +10 | 13 / 6 / 16 | 0.104832 | [+0.0, +21.4] | confirmatory, not detected | [C61, C81] |
| H-131K sensitivity: L − P' (40 tasks) | 1/10 | +10 | 16 / 7 / 17 | 0.097638 | [−0.6, +20.6] | exploratory | [C62, C82] |
| Step A-131K: Δ_L = d1 − L (40 tasks; L 23/80, d1 11/32) | 9/160 | +5.625 | 9 / 5 / 26 | 0.222168 | [−1.2, +13.8] | confirmatory, not detected; G3 passed (37 of 40) | [C63, C83] |
| Δ_P' = d1 − P' (40 tasks; P' 3/16) | 5/32 | +15.625 | 19 / 6 / 15 | 0.021518 | [+3.8, +27.5] | exploratory | [C64, C84] |

The intervals are post hoc and exploratory; they ignore that the 40 tasks share 2 context windows and may be too narrow [C81–C84].

**Read budget × depth at 128K (131,072 tokens; exploratory only).** The registered determinism sample failed (14 of 16 identical), so there is no confirmatory analysis; the contrasts are uncorrected, with no Holm [C85]. Fully correct: L-2k 3/10, d1-2k 51/160; references L 23/80, d1 11/32 [C86].

| Contrast | Fraction | Points | Up / down / tied | Exact p (uncorrected) | 95% interval (post hoc) | Role | ID |
|---|---|---|---|---|---|---|---|
| B1 = (d1-2k − L-2k) − (d1 − L) | −3/80 | −3.75 | 7 / 11 / 22 | 0.470627 | [−11.9, +4.4] | exploratory | [C87] |
| B2 = L-2k − L | 1/80 | +1.25 | 8 / 8 / 24 | 0.871399 | [−5.6, +8.8] | exploratory | [C88] |
| d1-2k − L-2k | 3/160 | +1.875 | 8 / 7 / 25 | 0.720703 | [−4.4, +8.8] | exploratory | [C89] |

Caveats:
- The tasks at 128K (131,072 tokens) are other questions over other context windows, so these results are not a within-task comparison of input length with 16K [C65, C61].
- H-131K is confirmatory on the 35 tasks complete in its own session; the 40-task result after the fill-in runs is a sensitivity analysis [C61, C62].
- At this length the read cut binds: the 2,000- and 5,000-character cuts remove more than 10 characters of output in 10 and 4 of 35 tasks under P' and in 24 and 11 of 35 tasks under L, so the truncation part of Gap 1 (G4) is testable here, unlike at 16K, where such cuts almost never bind [C65, C54].
- The server accepts 65,536 tokens per sub-call request, while the library's message tells the root that a sub-call handles about 100k tokens; 7 sub-calls overflowed [C66].
- The 40 tasks share 2 context windows, and L − P' differs between them: 0 points in one window (22 tasks) and +22.22 points (2/9) in the other (18 tasks) [C67].
- The read-budget contrasts reuse the 20,000-character arms from other sessions; at this length depth-1 runs were not reproduced exactly across sessions (6 of 8 sampled depth-1 runs identical, 8 of 8 at depth 0), so B1 and other contrasts against the depth-1 references are the most exposed to session differences [C85, C92].
