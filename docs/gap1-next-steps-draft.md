# Gap 1: next steps after the window replication (DRAFT plan, 2026-11-05)

**Status: DRAFT. Nothing here is pre-registered or approved, and nothing here has been run.** The project lead asked for this plan after the window replication (Kaggle version 15). Each experiment below becomes a pre-registration only after the project lead's go-ahead: its text is then moved into [gap1-go-stop-rules.md](gap1-go-stop-rules.md) as a PROPOSED section and committed for approval. That commit is the pre-registration time. No Kaggle push without the project lead's approval for that push. All GPU-h figures are estimates [Hyp] from measured per-run times [Src].

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). They are never evidence for or against recursion. Below, v2 is used only for a depth-0 run time.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([reading-list.md](reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. Aggregates only.

**Update (2026-11-05).** The project lead chose item (a) ("Run a first"). It is now pre-registered as PROPOSED in [gap1-go-stop-rules.md](gap1-go-stop-rules.md), "One-feature prompt variants H1 and H2", with the measured-time model of `tools/attr_cost.py`: point estimate 5.23 GPU-h, cap 10.5 h instead of the 9 h below. The H1 paragraph is appended whole, and the v5 controls are reused behind the determinism sample. The (d) memory check is not part of that session. The rest of this draft is unchanged.

**Update (2026-11-06).** The project lead asked for pre-registrations of item (e) ("(c)" in that request: Qwen3-8B at 16K) first and of item (c) ("(b)": the 131K prompt effect on new windows) after it. Item (e) is now pre-registered as PROPOSED in [gap1-go-stop-rules.md](gap1-go-stop-rules.md), "Second model, Qwen3-8B at 16K", updated with the later results: the pilot uses 3 wrep40 tasks (not the 6 h40 tasks of E0 above, and not the 10 held-out tasks) plus a synthetic stress batch; the session overhead is version 16's measured 1,039 s instead of 600 s; the depth-0 ratio is 1.37 on the same tasks (v2/v3) instead of 1.34; a runtime patch R9 raises the sub-call timeouts to 900 s; the reading of T2 uses the noisy-oracle dose-response; the T2 decomposition is exploratory. Expected: pilot 0.57 GPU-h, main sessions about 15.0 GPU-h at the prior (rule in the pre-registration). It was approved the same day (pre-registration commit `2b3c65c`). Item (c) (Draft C) is now pre-registered as PROPOSED in [gap1-go-stop-rules.md](gap1-go-stop-rules.md), "131K prompt effect on new windows": the same 4 datasets as the window replication (fixed, not redrawn), arms P' and L as H-131K with R9 off, the cost computed before the draw (6.74 GPU-h at the measured times, cap 11.5 h). The rest of this draft is unchanged.

**Update (2026-11-09).** Recorded the mentor's review of Report 04 (English translation of the mentor's reply, relayed by the project lead; received 2026-11-07; Report 04 is not in this repository [Unv]): the framing is accepted (the contribution is measuring the confound of comparing depth 0 and depth 1 with two different prompts, and its mechanism). The next step is the 16K findings write-up with an explicit scope (item (d) of Report 04; not item (d) of this draft, the sub-call window). Draft E (the second model): its pilot (Kaggle version 17) gave STOP and the experiment stops there; a second model only after the findings draft, only if the remaining question is whether the phenomenon is specific to Qwen3-4B, with the same tasks, prompts, budget and scorer. Drafts B and C (131K) are postponed; the approved push of Draft C's pre-registered session (variant "b131k") is postponed, unused. No Kaggle push is approved. The rest of this draft is unchanged.

**Update (2026-11-11).** Recorded the mentor's review of the 16K findings (English translation of the mentor's reply, relayed by the project lead; received 2026-11-11): the 16K findings are judged sufficient for a rank B/C conference; the next step is "method" (a proposed method, not only findings; designed after the results of the experiments below, as confirmed by the project lead). Priority 1 is Draft B (read budget × depth at 128K, i.e. 131,072 tokens), to establish correctness; priority 2 is the second model (Draft E, now the redesign (c'), pre-registered in `fb81372` and approved 2026-11-10) as a generalization check; then, if the results are good, a summary of all findings for the mentor. Draft C's pre-registered session (`5015be1`) stays postponed. No Kaggle push is approved. The rest of this draft is unchanged.

## 1. Starting point [Src]
| Result | Value | Source |
|---|---|---|
| G2, 16K, trec_coarse: L − P | +16.9 points, p = 0.000328, detected | [v5-option-h.md](../results/v5-option-h.md) |
| Arm P', 16K: P' − P (metadata sub-call sentence removed) | +1.9, p = 0.788, not detected | [pclean.md](../results/pclean.md) |
| Step A, 16K: d1 − L | −3.8, p = 0.373, not detected (G3 passed) | [stepA-depth1.md](../results/stepA-depth1.md) |
| H-131K: L − P' | +10.0, p = 0.105 (35 tasks), not detected; window means 0.0 and +22.2 | [h131k.md](../results/h131k.md), [phase1-summary.md](../results/phase1-summary.md) |
| Step A-131K: d1 − L | +5.6, p = 0.222, not detected (G3 passed) | [stepA131k.md](../results/stepA131k.md) |
| Window replication, 16K, 8 windows of 4 other datasets: L − P; d1 − L | +6.2, p = 0.378; +4.4, p = 0.118; both not detected (G3 passed) | [window-replication.md](../results/window-replication.md) |
| G4 at 131K: cut removes > 10 characters in ≥ 1 turn | 2,000: 10 (P') and 24 (L) of 35 tasks; 5,000: 4 and 11 | [gap1-go-stop-rules.md](gap1-go-stop-rules.md), H-131K outcome |
| Turn cap at 131K: runs out of turns | P' 12, L 6, d1 8 of 160 runs each | [stepA131k.md](../results/stepA131k.md), "Process" |

**Cost basis [Src]:**
- Mean seconds per run, trec_coarse 16K: P 46.2, L 61.5, d1 87.7.
- Mean seconds per run, trec_coarse 131K: P' 68.1, L 84.4, d1 279.6 (maximum 5,016.8 s per d1 run).
- Calibration: 600 s per session for setup and saving reproduces the measured sessions ([window-inventory.md](../results/window-inventory.md), "GPU-h estimates"; [stepA131k.md](../results/stepA131k.md)).
- Other datasets at 16K (version 15): P 51.6, L 55.1, d1 57.3 s, that is 1.12, 0.90 and 0.65 times trec_coarse ([window-replication.md](../results/window-replication.md)).
- Qwen3-8B, depth 0, prompt P, 16K (v2): 1,234 s for 20 runs = 61.7 s per run, 1.34 times the 4B's 46.2 s (`experiments/rlm-repro/LOG.md`, "v2 time").

**Quota and budget [Src]:**
- `kaggle quota` (2026-11-05): 18.52 of 30 GPU-h used, 11.48 left in the week ending Saturday 2026-11-07.
- Every session is capped at 11.5 h (Kaggle's limit is 12 h).
- Gap 1 GPU-h since 2026-10-26: 44.12. The STOP RULE (PROPOSED) does not apply under criterion 2, because G2 was detected. Its 15 GPU-h cap is itself still an open question for the mentor ([gap1-go-stop-rules.md](gap1-go-stop-rules.md), §4, question 4).

## 2. Priority list [Syn]
| Rank | Item | What it answers | GPU-h: central / 1.5× times / cap | When (quota week ending) | Local prerequisites (0 GPU-h) |
|---|---|---|---|---|---|
| 1 | **(a) H1/H2 at 16K** | which L feature carries the G2 effect (two pre-planned one-feature variants) | **5.25** / 7.80 / 9.0 | 2026-11-07 (fits the 11.48 h left) | arms H1/H2 as runtime changes, prompt hashes, mock dry run, analysis script, determinism-sample list |
| 2 | **(b) Read budget × depth at 131K** | does the recursion effect change when the cut binds (the core of Gap 1) | **17.32** / 25.8 / 23.0 (2 sessions) | 2026-11-14 | count of depth-1 binding at 2,000 in Step A-131K data; cut-2,000 arm config; analysis script; the (d) decision |
| 3 | **(c) 131K prompt effect on new windows** | does L − P' appear on 8 new 131K windows | **6.94** / 10.33 / 11.5 | 2026-11-14 if ≥ 11.5 h are left after (b), else 2026-11-21 | selection of 40 tasks from 4 test datasets at 131K; 4 new shards with sha256 |
| 4 | **(d) Sub-call window** | can the server window match the library's sub-call sizes | **0.2–0.35** (appended to (a)'s session) or 0 | with (a) | decision for (b): keep 65,536 (recommended) |
| 5 | **(e) Qwen3-8B** (only if the mentor wants it) | do G2 and Step A hold for a second model at 16K | **0.56 + 11.97** / 0.8 + 13.36 / 1 + 23.0 | 2026-11-21 or later | 8B path in the current runner (non-thinking), memory and pilot first |

**Why this order [Syn]:**
- (a) is the cheapest, it is the pre-planned follow-up of the only detected Gap 1 effect, and it fits the quota left this week.
- (b) is the only item that tests Gap 1's read-budget part. It needs about a full week's quota, so it waits for the reset.
- (c) addresses a not-detected result (H-131K), so it ranks below (b).
- (d) is mostly a decision. Its memory check is cheap if it shares (a)'s session.
- (e) was not the mentor's choice in the review of Report 03 ("add more context windows" over "add a second model"; [gap1-go-stop-rules.md](gap1-go-stop-rules.md), "Mentor review").

**Calendar [Hyp]:**
- **Week ending 2026-11-07:** (a), with or without the (d) memory check. At the cap it uses at most 9.5 GPU-h of the 11.48 left. This needs approval and a push in time for the session to end before the reset. How Kaggle counts a session that spans the reset is unverified [Unv].
- **Week ending 2026-11-14:** (b) in two sessions (central 17.3, at most 23). Then (c), but only if at least 11.5 GPU-h remain.
- **Week ending 2026-11-21:** (c) if it was not run, any re-run session of (b), and (e) if the mentor wants it.
- **Gap 1 total [Syn]:** 44.12 + 29.51 (central (a) + (b) + (c)) = about 73.6 GPU-h. With (e) it is about 86.2.

## 3. Draft A: one-feature prompt variants H1 and H2 at 16K (family "attribution")
**Question.** G2 found L − P = +16.9 points at 16K on trec_coarse, for the bundle of all differences between the two system prompts ([v5-option-h.md](../results/v5-option-h.md); feature table in `experiments/rlm-repro/LOG.md`, "Option H: what P and L actually differ in"). P' ruled out the metadata sub-call sentence. Do the read-budget text or the orchestrator addendum carry part of the effect? [Syn]

**Arms (new, depth 0, sub-calls blocked).**
- **H1 = P + L's read-budget paragraph:** the line of `RLM_SYSTEM_PROMPT` that begins "REPL outputs over ~20K characters are truncated" (`third_party/rlm/rlm/utils/prompts.py:138` at d04208a) is appended to P's system prompt as a separate paragraph. It is a runtime patch that aborts if the line is absent, with its sha256 fixed in the pre-registration. Compared with P.
- **H2 = L without the orchestrator addendum:** the library flag `orchestrator=False`, with no text edits. Compared with L.

**Settings.** As v5: Qwen3-4B-Instruct-2507 at `cdbee75…`; the 40 h40 tasks; seeds 1–4; 20,000-character cut; 12 iterations; root `max_tokens` 2048; 900 s per task; temperature 0.7 / top_p 0.8 / top_k 20; `--max-model-len 32768`; dataset revision and shard sha256 pinned. 320 new runs.

**Controls.** The v5 rows of P and L (same tasks and seeds) are reused if an in-session determinism sample passes. The precedents are arm P', which used v5 P as its control, and the noisy oracle, which reused Step A rows after a 10/10 check.
- The sample is 10 P and 10 L run ids drawn from v5 with a fixed seed. They must reproduce v5 exactly at the results and trajectory level.
- If the check fails, there is no confirmatory analysis. A session with in-session controls (about +4.8 GPU-h) then needs separate approval.

**Confirmatory tests.** A1 = H1 − P and A2 = L − H2. Per task, fully correct averaged over the 4 seeds; exact two-sided paired sign-flip test with the task as the unit (G1); mean score secondary (Monte Carlo, 200,000 flips). **Holm over {A1, A2}.** This is a new family, separate from the others.

**Readings (draft).**
- **A1:**
  - Detected increase: telling the root its read budget and the print rule raises the depth-0 score; that text accounts for part of L − P at this setting.
  - Not detected: no effect ≥ the MDE from that text.
  - Detected decrease: reported as such.
- **A2:**
  - Detected increase (L > H2): the orchestrator addendum contributes at depth 0, although sub-calls are blocked.
  - Detected decrease (H2 > L): the addendum hurts at depth 0.
  - Not detected: no effect ≥ the MDE.
- **Both not detected:** the effect is not attributed to either feature at this power. The other features remain untested: framing, strategy text, code examples and tool descriptions.
- **A1 and A2 do not add up to L − P** by construction, because they use different baselines.
- **MDE:** about 13 points at 40 × 4 ([power-mde-16k.md](../results/power-mde-16k.md)). A single feature may well act below it. The original analysis judged a null result for H1 most likely, because the 20,000-character limit never binds at 16K (`experiments/rlm-repro/LOG.md`, "Option H1: what it changes and what it can tell"). [Hyp]

**Exploratory.**
- Process measures per arm: the share of blocks that end in a bare expression, characters printed per turn, turns, runs out of turns, and blocked sub-call attempts.
- H2 − P and L − H1.

**Data rules.** As for the window replication: one re-run session for missing runs, with approval; the analysis runs once; `--after-rerun` is used only after that session.

**Cost.**
- Central estimate: H1 at P's 46.2 s and H2 at L's 61.5 s, so 7,392 + 9,840 s; the sample adds 1,077 s and setup 600 s. Total 18,909 s = **5.25 GPU-h**.
- At 1.5× the run times: 7.80 GPU-h.
- Cap: 9 h (`--timeout 32400`), or 9.5 h with the (d) memory check appended.

**Limits.** One model and one length. trec_coarse h40 only: on 8 windows of other datasets, G2 was not replicated at this power ([window-replication.md](../results/window-replication.md)). Two of the about six differing features are tested.

## 4. Draft B: read budget × depth at 131K (family "read budget")
**Question.** At 131K the 2,000-character cut binds (G4 testable). Does the recursion effect Δ = d1 − d0(L) change when the per-turn output cut is tightened from 20,000 to 2,000 characters? This is the read-budget part of Gap 1 ([gap1-rationale.md](gap1-rationale.md)). [Syn]

**Arms (new).**
- **L-2k:** depth 0, library prompt, sub-calls blocked, cut 2,000.
- **d1-2k:** depth 1, library prompt, all patches (R5, R6, R8, R4 filter, error recording), cut 2,000.

**Settings.** The 40 H-131K tasks (`tools/oolong_pick_h131k.json`), seeds 1–4: 320 new runs. Otherwise as H-131K and Step A-131K: `--max-model-len 65536`, 12 iterations, 900 s per task with the start guard of 4,500 s as in version 12, and the trec_coarse 131K shard pinned.

**References.** Arm L of H-131K and d1 of Step A-131K, both at 20,000, are reused if an in-session determinism sample passes. The sample is 8 L and 8 d1 run ids drawn with a fixed seed.
- At depth 1 and 131K this is less certain than at 16K, because each run makes many batched sub-calls [Hyp].
- If the check fails, there is no confirmatory analysis. In-session references (about +16 GPU-h) would then need separate approval [OQ].

**Turn cap.** Not varied. At 131K it binds in at most 12 of 160 runs per arm (above), so it is not informative at this length. [Syn]

**Confirmatory tests.**
- **B1, the interaction:** I = (d1-2k − L-2k) − (d1 − L), per task, seed-averaged.
- **B2, the truncation effect at depth 0:** L-2k − L.
- The test is the exact two-sided sign-flip with the task as the unit. **Holm over {B1, B2}.**

**Gates.**
- **G3** for d1-2k.
- **G4 in the new arms:** the cut must remove more than 10 characters in ≥ 1 turn in ≥ 3 tasks, per arm. Otherwise that arm's truncation is reported as untested.

**Readings (draft).**
- **B1:**
  - Detected positive: Δ is larger under the tighter budget, so the read budget changes the measured recursion effect at 131K (Gap 1's read-budget part supported at this setting).
  - Not detected: no interaction ≥ the MDE.
  - Detected negative: Δ is smaller under the tighter budget.
- **B2:** whether the 2,000 cut moves depth-0 accuracy at all.
- **MDE:**
  - For the interaction: 18.0 points at 40 × 4 with depth-1 noise equal to depth-0 noise, 20.6 with 1.5× (D2 in [power-mde-16k.md](../results/power-mde-16k.md)).
  - For B2: about 13.
  - All three use 16K noise; the noise at 131K is unverified [Unv].

**Exploratory.**
- d1-2k − d1 (truncation at depth 1) and d1-2k − L-2k (Δ at 2,000).
- Binding counts at 2,000 and 5,000.
- Process measures and sub-call counts, results per window, and sub-call overflows.

**Prerequisite check (0 GPU-h, counts only, before the pre-registration).** In the Step A-131K rows, count the tasks in which a 2,000 cut would remove more than 10 characters in ≥ 1 depth-1 turn. The count is valid up to the first binding turn. If fewer than 3 tasks bind at depth 1, the interaction mainly measures the depth-0 truncation effect, and the draft is revised before it is proposed. [Syn]

**Sessions and data rules.**
- Two planned sessions, split by task: tasks 1–20 with both new arms, then tasks 21–40; the determinism sample is split between them.
- Then at most one re-run session for missing runs, with approval.
- The analysis runs once, after the last session.

**Cost.**
- Central estimate: L-2k 160 × 84.4 s = 13,504 s; d1-2k 160 × 279.6 s = 44,736 s; sample 2,912 s; setup 2 × 600 s. Total 62,352 s = **17.32 GPU-h**, about 8.7 h per session.
- Run times with a 2,000 cut are unknown [Unv].
- At 1.5× the run times: 25.8 GPU-h. That exceeds two capped sessions (23 GPU-h), so a re-run session would follow.

**Limits.** One model, one length, one cut contrast (20,000 vs 2,000), and 2 context windows. They are the H-131K windows, which share 1,592 distinct instances ([window-inventory.md](../results/window-inventory.md)).

## 5. Draft C: the 131K prompt effect on 8 new windows (family "long-input window replication")
**Question.** H-131K found L − P' = +10.0 points (not detected), with window means of 0.0 and +22.2. Does a depth-0 prompt effect appear on 8 new windows at 131K? [Syn]

**Selection.** Fixed before the draw. Both 131K windows of the same 4 test datasets as the window replication (app_reviews, formality, negation, yahoo); 5 eligible tasks per window (COMPARISON, LABEL, NUMERIC, USER) drawn with a new fixed seed by the rule of `tools/window_pick.py`: 40 tasks. Keeping the datasets fixed allows a descriptive comparison with the 16K results within each dataset. The alternative is a fresh draw from the 9 eligible datasets [OQ]. Every dataset has 2 unused windows of 25 tasks at 131K ([window-inventory.md](../results/window-inventory.md), appendix); eligibility per window is unverified until the selection runs [Unv].

**Design.** Depth 0, arms **P'** and **L** as in H-131K, seeds 1–4: 320 runs. `--max-model-len 65536`, 20,000 cut, the dataset-neutral root instruction of version 15, and 4 new 131K test shards checked by sha256. Absolute scores are not comparable with H-131K, because the instruction differs.

**Tests.** C1 = L − P', exact sign-flip with the task as the unit; a family of one. Pre-registered secondary: the window level (8 windows) and sign agreement with H-131K, as in the window replication.

**Exploratory.** Per dataset; G4 binding counts at 2,000 and 5,000 from the 20,000 runs' raw stdout.

**Cost.**
- Central estimate: 160 × 68.1 + 160 × 84.4 + 600 s = 25,000 s = **6.94 GPU-h**.
- At 1.5× the run times: 10.33 GPU-h. Cap 11.5 h.
- Run times on these datasets at 131K are unknown. At 16K they were 0.90–1.12 times trec_coarse at depth 0.

**Limits.** Depth 0 only: a d1 arm would add about 12.4 GPU-h. One model and one test split. The datasets differ from trec_coarse in the ways listed for the window replication.

## 6. Draft D: aligning the sub-call window
**Facts [Src].**
- The library states three different sub-call capacities: "≈ 500K chars" in the tool description (`prompts.py:131`), "~100K characters per prompt" in the orchestrator addendum (`prompts.py:183`), and "~100k tokens" in the metadata message (`prompts.py:235`, in both depth-0 and depth-1 runs).
- At 131K the server window is 65,536 tokens, about 154,000 characters at 2.35 characters per token (`experiments/rlm-repro/LOG.md:926`). So "~100K characters" fits, while "~100k tokens" and "≈ 500K chars" (about 213,000 tokens) do not [computed].
- In Step A-131K, 7 of 74,371 sub-calls overflowed (`experiments/rlm-repro/HANDOFF.md` §1).
- At `--max-model-len 65536` the KV cache holds 112,720 tokens (memory check, version 6).

**Options [Syn].**
- **D-i, server side:** raise `--max-model-len` to at least about 101,000 tokens (100k plus 1,024 output tokens), if it starts.
- **D-ii, prompt side:** patch the sentences to the real window. This changes the prompt of every arm, so all earlier arms would lose their comparability. Not recommended.
- **D-iii:** keep 65,536 and record overflows, as now.

**Recommendation.**
- **For (b), keep 65,536 (D-iii)**, so that the reused 20,000 references stay valid.
- **Run the D-i memory check** only to inform later work. It can run as an excluded phase after (a)'s worker, as the version-6 memory check did.

**Memory-check draft (EXCLUDED from every analysis; no scores).**
- **Starts:** start Qwen3-4B with `--max-model-len` 110,000, then 104,000, then 98,304 (`--gpu-memory-utilization 0.90`). Record whether each starts, its KV-cache tokens and GPU memory.
- **Prefill:** for the first value that starts, send one synthetic prompt of about the window minus 1,100 tokens, made of generated text and never dataset text. Record its prefill time.
- **"Alignable":** a window of at least 101,024 tokens starts, and the long prefill completes in under 900 s. The thresholds are a proposal [Hyp].
- **Cost:** 0.2–0.35 GPU-h ([gap1-go-stop-rules.md](gap1-go-stop-rules.md) §1).
- **Risk [Unv]:** a larger window can raise the memory profiled for activations, which lowers the KV cache below the window.

## 7. Draft E: a second model, Qwen3-8B (only if the mentor wants it)
**Memory first [Src].** Qwen3-8B fp16 with tensor parallelism 2 at `--max-model-len 32768`:
- Weights take 7.64 GiB per GPU and the KV cache 2.96 GiB per GPU; the maximum concurrency is 1.32× at 32,768 tokens (`experiments/rlm-repro/LOG.md:60`). That is about 43,000 tokens of KV cache in total [computed].
- At 72 KiB per token per GPU, a 65,536-token sequence needs about 4.5 GiB per GPU, so **the 8B fits at 16K only, not at 131K's `--max-model-len 65536`** [computed]. Batched depth-1 sub-calls will queue on the small cache [Hyp].
- The 8B is a hybrid-thinking model. v1 and v2 ran it non-thinking (`enable_thinking: false`; `experiments/rlm-repro/LOG.md:18`), at revision `b968826d…` (`experiments/rlm-repro/HANDOFF.md` §4). Whether the current runner still supports that path is unverified [Unv].

**E0: memory check and depth-1 pilot (EXCLUDED; no scores).**
- Start the 8B at 32,768 with the current runner and record its memory.
- Run the 6 pilot tasks of the 4B depth-1 pilot at depth 1 with all patches, seeds 98 and 99 (12 runs), to measure run time and sub-call throughput.
- About 0.56 GPU-h at 1.34 × the 4B's 87.7 s per d1 run, plus setup [Hyp].

**E1 (draft; family "second model").**
- Arms P, L and d1 at 16K on the 40 h40 tasks, seeds 1–4: 480 runs, as in the window replication but with trec_coarse and the upstream instruction.
- Tests: T1 = L − P and T2 = d1 − L, with Holm and G3.
- **Cost:** the 4B's measured 31,262 s for these 480 runs × 1.34 = 41,891 s, plus 2 × 600 s setup, so **11.97 GPU-h**. At 1.5×, 13.36 GPU-h. Two sessions.
- The depth-1 time factor is unknown until E0 [Unv].

## 8. Decisions needed [OQ]
1. The order and calendar of §2. In particular, whether (a) should run before the reset on 2026-11-07.
2. (a): append the whole library line to P (as pre-planned), or only its truncation and print-rule clauses. The whole line also mentions `llm_query`, which P does not describe.
3. (a), (b): reuse earlier arms behind an in-session determinism sample (cheaper), or run in-session controls (about +4.8 and +16 GPU-h).
4. (b): cut 2,000 only (the strongest binding), or also 5,000 (+320 runs, about +17 GPU-h).
5. (c): the same 4 datasets or a fresh draw; and P' (as H-131K) as the paper-style arm.
6. (d): keep 65,536 for (b) (recommended), and whether to append the memory check to (a)'s session.
7. (e): the mentor's decision.
8. Budget: the plan adds about 29.5 GPU-h to Gap 1 (central (a) + (b) + (c)), or about 42 with (e), against the PROPOSED 15 GPU-h cap of the STOP RULE, which Gap 1 has already passed.
