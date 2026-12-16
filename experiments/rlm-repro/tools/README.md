# tools/: index by experiment

**The files in this folder are not moved or renamed:** the registered commands, the pinned sha256 values and the tools that load each other use these paths (for example `tools/csc_analysis.py` pins `tools/label_check_analysis.py`). A file marked "imported or run by" is loaded or started by the tools named; one marked "read by" is a data file they read.

Pre-registrations are sections of [docs/gap1-go-stop-rules.md](../../../docs/gap1-go-stop-rules.md); results are files in [results/](../../../results/). Groups follow the file-name prefixes. Shards for the commands: `../rlm-cache/shards19/data/*.parquet` (from the repository root; HANDOFF.md, Conventions).

## Option H (v5)
Pre-registration: G2: option H (depth 0, prompt P vs. L, 40 tasks × 4 seeds). Results: v5-option-h.md.

| File | Purpose | Used by |
|---|---|---|
| `h_analysis.py` | pre-registered analysis of option H (L − P) | – |
| `h_exploratory.py` | exploratory process measures per arm of option H | – |
| `oolong_pick_v5.json` | the 40 option-H tasks (task set h40) and the 10 held-out tasks | read by `pclean_analysis.py`, `stepa_analysis.py`, `test_m8b_runner.py`; do not move |

## Arm P'
Pre-registration: Arm P' ("P-clean"). Results: pclean.md.

| File | Purpose | Used by |
|---|---|---|
| `pclean_analysis.py` | pre-registered analysis of arm P' (P' − P) | – |
| `pclean_exploratory.py` | exploratory confidence intervals for arm P' | – |

## Step A
Pre-registration: G3: Step A (depth 1, bug-free, 40 tasks × 4 seeds). Results: stepA-depth1.md.

| File | Purpose | Used by |
|---|---|---|
| `stepa_analysis.py` | pre-registered analysis of Step A (d1 − d0(L)); its reading, exact sign-flip and process functions are reused widely | imported or run by `attr_analysis.py`, `attr_d1h2.py`, `b131k_analysis.py`, `cb_analysis.py`, `h131k_analysis.py`, `m8b_analysis.py`, `m8b_overflow_sensitivity.py`, `noisy_analysis.py`, `noisy_exploratory.py`, `oracle_analysis.py`, `pclean_analysis.py`, `rb_analysis.py`, `rb_followup.py`, `robustness_ci.py`, `stepa131k_analysis.py`, `stepa_exploratory.py`, `test_rb_followup.py`, `test_rb_runner.py`, `test_robustness_ci.py`, `wrep_analysis.py`; do not move |
| `stepa_exploratory.py` | exploratory analyses of Step A (bootstrap intervals, per subset) | imported or run by `pclean_exploratory.py`, `robustness_ci.py`, `test_robustness_ci.py`; do not move |

## Long-input and depth-1 pilots (excluded from analyses)
Pre-registration: G4: memory check; Option H at 131K (H-131K) and depth-1 pilot at 131K. Results: pilot-long.md.

| File | Purpose | Used by |
|---|---|---|
| `pilot_long_report.py` | report of the long-input depth-0 pilot (no scores) | – |
| `pilot_d1_131k_report.py` | report of the depth-1 pilot at 131K (no scores) | – |
| `oolong_pick_pilot_long.json` | tasks of the long-input pilot | – |
| `oolong_pick_pilot_d1.json` | tasks of the depth-1 pilot (16K) | – |

## 128K / 131K (b131k, stepa131k, h131k)
Pre-registration: Option H at 131K (H-131K); Step A at 131K (Step A-131K) and H-131K fill-in runs; Step A-131K re-run session; 131K prompt effect on new windows. Results: h131k.md; stepA131k-partial.md; stepA131k.md (131K prompt effect on new windows: push postponed 2026-11-09, not run).

| File | Purpose | Used by |
|---|---|---|
| `h131k_analysis.py` | pre-registered analysis of option H at 131K | – |
| `h131k_exploratory.py` | exploratory binding counts of H-131K | – |
| `h131k_fillin_runs.json` | run ids of the H-131K fill-in runs | – |
| `oolong_pick_h131k.json` | the 40 tasks at 131K (task set h131k) | read by `rb_analysis.py`, `rb_followup.py`, `rb_prepare.py`, `stepa131k_analysis.py`, `stepa131k_exploratory.py`, `test_rb_analysis.py`, `test_rb_runner.py`, `test_robustness_ci.py`; do not move |
| `stepa131k_analysis.py` | pre-registered analysis of Step A at 131K | imported or run by `rb_analysis.py`, `rb_followup.py`, `robustness_ci.py`, `stepa131k_exploratory.py`, `test_rb_runner.py`, `test_robustness_ci.py`; do not move |
| `stepa131k_exploratory.py` | exploratory analyses of Step A at 131K | – |
| `stepa131k_rerun2_prepare.py` | run list of the second Step A-131K re-run session | – |
| `stepa131k_rerun_runs.json` | run ids of the Step A-131K re-run | read by `stepa131k_rerun2_prepare.py`; do not move |
| `b131k_analysis.py` | pre-registered analysis of the 131K prompt effect on new windows (not run) | – |
| `b131k_cost.py` | cost model of the 131K prompt-effect session | imported or run by `rb_cost.py`; do not move |
| `b131k_mock_check.py` | mock dry run of the b131k session | – |
| `b131k_pick.py` | task draw of the 131K prompt-effect experiment | – |
| `b131k_pick.json` | drawn windows and tasks of the 131K prompt-effect experiment | read by `b131k_analysis.py`, `test_b131k_runner.py`; do not move |

## Oracle
Pre-registration: Oracle sub-call experiment. Results: oracle.md.

| File | Purpose | Used by |
|---|---|---|
| `oracle_analysis.py` | analysis of the oracle sub-call experiment; its Holm, row and trajectory readers are reused | imported or run by `attr_analysis.py`, `cb_analysis.py`, `noisy_analysis.py`, `rb_analysis.py`, `rb_prepare.py`; do not move |
| `oracle_mock_check.py` | check of the oracle mock dry run | imported or run by `noisy_mock_check.py`; do not move |
| `oracle_secondary_tasks.json` | the 18 tasks of the oracle's secondary test | read by `noisy_analysis.py`, `noisy_exploratory.py`, `oracle_analysis.py`; do not move |

## Noisy oracle
Pre-registration: Noisy-oracle dose-response experiment. Results: noisy-oracle.md.

| File | Purpose | Used by |
|---|---|---|
| `noisy_analysis.py` | pre-registered analysis of the noisy-oracle experiment | imported or run by `rb_analysis.py`, `test_rb_analysis.py`; do not move |
| `noisy_exploratory.py` | exploratory follow-up of the noisy oracle | – |
| `noisy_mock_check.py` | check of the noisy-oracle mock dry run | – |
| `noisy_prepare.py` | preparation: wrong-label weights and run lists from Step A | imported or run by `test_noisy_oracle.py`; do not move |
| `noisy_confusion.json` | wrong-label weights by label index | read by `noisy_prepare.py`, `test_noisy_oracle.py`; do not move |
| `noisy_runs.json` | affected runs and the determinism sample | read by `noisy_analysis.py`, `noisy_exploratory.py`, `noisy_prepare.py`, `test_noisy_oracle.py`; do not move |

## Window replication
Pre-registration: Window replication. Results: window-replication.md; window-inventory.md; wrep-t2-decomposition.md.

| File | Purpose | Used by |
|---|---|---|
| `wrep_analysis.py` | pre-registered analysis of the window replication | imported or run by `b131k_analysis.py`, `m8b_analysis.py`, `m8b_overflow_sensitivity.py`; do not move |
| `wrep_cost.py` | cost estimate of the window-replication session | – |
| `wrep_t2_decomposition.py` | post hoc decomposition of T2 = d1 − L | imported or run by `test_wrep_t2_decomposition.py`; do not move |
| `window_pick.py` | draw of the 8 new windows and their tasks | – |
| `window_pick.json` | drawn windows and tasks | read by `b131k_analysis.py`, `test_wrep_runner.py`, `wrep_analysis.py`, `wrep_t2_decomposition.py`; do not move |
| `window_format_check.py` | format check of candidate windows (counts only) | – |
| `window_overlap.py` | instance overlap between trec_coarse windows (counts only) | – |

## H1/H2 (attribution)
Pre-registration: One-feature prompt variants H1 and H2. Results: attr-h1h2.md.

| File | Purpose | Used by |
|---|---|---|
| `attr_analysis.py` | pre-registered analysis of H1 − P and L − H2 | – |
| `attr_cost.py` | cost estimate of the H1/H2 session | – |
| `attr_d1h2.py` | planned exploratory contrast d1 − H2 | – |
| `attr_prepare.py` | run list of the H1/H2 session | – |
| `attr_runs.json` | new run ids and the determinism sample | read by `attr_analysis.py`, `attr_cost.py`, `attr_d1h2.py`, `attr_prepare.py`, `test_attr_runner.py`; do not move |

## Qwen3-8B (m8b, cprime)
Pre-registration: Second model, Qwen3-8B at 16K; Second model, redesign (c'). Results: second-model-cprime.md (the first design stopped after its pilot, version 17; LOG.md).

| File | Purpose | Used by |
|---|---|---|
| `m8b_analysis.py` | pre-registered analysis of the second model (also run for (c')) | imported or run by `m8b_overflow_sensitivity.py`, `test_m8b_overflow_sensitivity.py`; do not move |
| `m8b_cost.py` | cost model and session rule of the second model | imported or run by `cprime_cost.py`, `cprime_pilot_report.py`, `pilot8b_report.py`, `test_cprime_pilot_report.py`; do not move |
| `m8b_mock_check.py` | mock dry run of the second-model sessions | – |
| `m8b_overflow_sensitivity.py` | post hoc context-overflow sensitivity of (c') | imported or run by `test_m8b_overflow_sensitivity.py`; do not move |
| `m8b_pick_h40.json` | h40 windows for the second model | read by `m8b_prepare.py`; do not move |
| `m8b_pilot.json` | pilot tasks and run ids of the second model | read by `cprime_prepare.py`, `m8b_cost.py`, `m8b_prepare.py`, `pilot8b_report.py`, `test_m8b_runner.py`, `test_pilot8b_report.py`; do not move |
| `m8b_prepare.py` | task lists of the second model | imported or run by `cprime_prepare.py`; do not move |
| `pilot8b_report.py` | report of the second-model pilot and its pilot → main rules | imported or run by `cprime_pilot_report.py`, `test_pilot8b_report.py`; do not move |
| `cprime_build.py` | builder of the (c') runner variants | imported or run by `build_push_dir.py`, `test_cprime_runner.py`; do not move |
| `cprime_cost.py` | cost model and pilot → main rule of (c') | imported or run by `cprime_pilot_report.py`, `test_cprime_pilot_report.py`; do not move |
| `cprime_limit_analysis.py` | enforced-limit measures of the (c') main sessions | imported or run by `test_cprime_limit_analysis.py`; do not move |
| `cprime_pilot.json` | pilot tasks of (c') | read by `cprime_cost.py`, `cprime_pilot_report.py`, `cprime_prepare.py`, `test_cprime_pilot_report.py`, `test_cprime_runner.py`; do not move |
| `cprime_pilot_report.py` | report of the (c') pilot | imported or run by `test_cprime_pilot_report.py`; do not move |
| `cprime_prepare.py` | pilot task list of (c') | – |

## Read budget (rb, rba)
Pre-registration: Read budget × depth at 128K (131,072 tokens); Amendment (2026-11-13): enforced depth-1 limit and data rules after session 1. Results: read-budget-128k.md.

| File | Purpose | Used by |
|---|---|---|
| `rb_analysis.py` | pre-registered analysis of the read-budget experiment | imported or run by `rb_followup.py`, `robustness_ci.py`, `test_rb_analysis.py`, `test_rb_followup.py`, `test_rb_runner.py`, `test_robustness_ci.py`; do not move |
| `rb_build.py` | builder of the rb runner variants | imported or run by `build_push_dir.py`, `rba_build.py`, `test_rb_runner.py`; do not move |
| `rb_cost.py` | cost model of the read-budget experiment | – |
| `rb_followup.py` | descriptive and exploratory follow-up | imported or run by `test_rb_followup.py`; do not move |
| `rb_prepare.py` | run lists of the read-budget experiment | – |
| `rb_runs.json` | run lists and determinism samples | read by `rb_analysis.py`, `rb_build.py`, `rb_cost.py`, `rb_followup.py`, `rb_prepare.py`, `rb_sample_divergence.py`, `rba_prepare.py`, `test_rb_analysis.py`, `test_rb_runner.py`, `test_rb_sample_divergence.py`, `test_rba_runner.py`; do not move |
| `rb_sample_divergence.py` | post hoc diagnosis of the differing sampled runs | imported or run by `test_rb_sample_divergence.py`; do not move |
| `rba_build.py` | builder of the amended (rba) runner variants | imported or run by `build_push_dir.py`, `test_rba_runner.py`; do not move |
| `rba_prepare.py` | run lists of the amended sessions | – |
| `rba_runs.json` | parameters of the amended sessions | read by `rba_build.py`, `rba_prepare.py`; do not move |

## Sub-call repeat
Pre-registration: none (post hoc; LOG.md, "Sub-call repeat and error-relevance analysis planned"). Results: subcall-repeat-relevance.md.

| File | Purpose | Used by |
|---|---|---|
| `subcall_repeat_analysis.py` | repeated questions and error relevance of single-question sub-calls; its scope rules, answer and k_min are reused by the label-check family | imported or run by `aac_analysis.py`, `csc_analysis.py`, `label_check_analysis.py`, `labelcheck_prepare.py`, `margin_gold_analysis.py`, `test_aac_analysis.py`, `test_csc_analysis.py`, `test_label_check_analysis.py`, `test_margin_gold_analysis.py`, `test_subcall_repeat_analysis.py`; do not move |

## Label-check pilot (labelcheck)
Pre-registration: Label-check pilot (family "label-check pilot"), with Amendments 1 and 2. Results: label-check-pilot.md.

| File | Purpose | Used by |
|---|---|---|
| `label_check_analysis.py` | analysis of the pilot (checks A, C, D, E and G); its errors-only answer and G checker are reused | imported or run by `aac_analysis.py`, `csc_analysis.py`, `margin_gold_analysis.py`, `test_aac_analysis.py`, `test_csc_analysis.py`, `test_label_check_analysis.py`, `test_margin_gold_analysis.py`; do not move |
| `labelcheck_build.py` | builder of the pilot's kernel folders | imported or run by `test_label_check_analysis.py`; do not move |
| `labelcheck_cost.py` | GPU-h estimate of the pilot sessions | – |
| `labelcheck_d_formats.py` | post hoc formats of D's unparsable replies | imported or run by `test_labelcheck_d_formats.py`; do not move |
| `labelcheck_prepare.py` | inputs of the pilot (units, designated prompts, spec) | imported or run by `aac_analysis.py`, `csc_analysis.py`, `csc_prepare.py`, `label_check_analysis.py`, `margin_gold_analysis.py`, `test_label_check_analysis.py`; do not move |
| `labelcheck_template_e.json` | template of check E | read by `label_check_analysis.py`, `labelcheck_prepare.py`, `margin_gold_analysis.py`; do not move |
| `labelcheck_templates.json` | templates of the dropped check B | – |
| `labelcheck_units.json` | committed record of the pilot's inputs (ids and hashes only) | read by `csc_prepare.py`, `label_check_analysis.py`, `labelcheck_build.py`, `margin_gold_analysis.py`; do not move |

## Margin-gold
Pre-registration: Margin-targeted gold checks. Results: margin-gold-checks.md.

| File | Purpose | Used by |
|---|---|---|
| `margin_gold_analysis.py` | M1, M2, M3, R and O with a gold checker; its items, effect and random-pair functions are reused | imported or run by `aac_analysis.py`, `csc_analysis.py`, `test_aac_analysis.py`, `test_csc_analysis.py`, `test_margin_gold_analysis.py`; do not move |

## Checker strength (csc)
Pre-registration: Checker strength and confidence. Results: checker-strength-confidence.md.

| File | Purpose | Used by |
|---|---|---|
| `csc_analysis.py` | analysis of F, K1 and the descriptive measures; its K table, pair curve and W functions are reused | imported or run by `aac_analysis.py`, `test_aac_analysis.py`, `test_csc_analysis.py`; do not move |
| `csc_build.py` | builder of the csc kernel folder | imported or run by `test_csc_analysis.py`; do not move |
| `csc_cost.py` | GPU-h estimate of the csc session | – |
| `csc_prepare.py` | inputs of the csc session (K, K-prefix and F requests) | imported or run by `aac_analysis.py`, `csc_analysis.py`, `test_csc_analysis.py`; do not move |
| `csc_units.json` | committed record of the csc inputs (ids and hashes only) | read by `csc_analysis.py`, `csc_build.py`; do not move |

## Aggregate-aware (aac)
Pre-registration: Aggregate-aware correction (with the amendment of the decision rules). Results: aggregate-aware-correction.md.

| File | Purpose | Used by |
|---|---|---|
| `aac_analysis.py` | C1 (count correction) and B1 (flip-risk targeted checks) | imported or run by `test_aac_analysis.py`; do not move |

## Clean baseline (cb)
Pre-registration: Clean depth-0 baseline. Results: clean-depth0-baseline.md.

| File | Purpose | Used by |
|---|---|---|
| `cb_analysis.py` | pre-registered analysis (T1 = d1 − L0, T2 = L − L0) with the determinism gate | imported or run by `test_cb.py`; do not move |
| `cb_build.py` | builder of the cb runner variants (cb-main, cb-full-d1, cb-full-d1-L) | imported or run by `test_cb.py`; do not move |
| `cb_cost.py` | GPU-h estimate of the cb sessions | imported or run by `test_cb.py`; do not move |
| `cb_prepare.py` | draw of the determinism sample | imported or run by `test_cb.py`; do not move |
| `cb_runs.json` | the determinism sample (10 d1, 10 L) | read by `cb_analysis.py`, `cb_build.py`, `cb_cost.py`, `test_cb.py`; do not move |

## Sub-call formats (sf)
Pre-registration: Sub-call formats (offline replay; family "sub-call formats"). Results: subcall-formats.md.

| File | Purpose | Used by |
|---|---|---|
| `sf_prepare.py` | inputs of the session (R2, R3 and R1-keyed requests from the pilot's units; the templates file is git-ignored) | imported or run by `rk_prepare.py`, `sf_analysis.py`, `test_rk.py`, `test_sf.py`; do not move |
| `sf_build.py` | builder of the sub-call formats kernel folder | imported or run by `test_sf.py`; do not move |
| `sf_cost.py` | GPU-h estimate of the session | – |
| `sf_analysis.py` | pre-registered analysis (R1-keyed, R2, R3; errors-only answer level) | imported or run by `rk_analysis.py`, `test_rk.py`, `test_sf.py`; do not move |
| `sf_units.json` | committed record of the inputs (unit ids, R1 batches as ids, counts, spec and templates sha256) | read by `rk_prepare.py`, `sf_analysis.py`, `sf_build.py`, `sf_cost.py`; do not move |
| `sf_exploratory.py` | post hoc comparison of label checks (A, E, F, R3, R1-keyed): label accuracy, signed count errors, answer level | – |

## R1-keyed robustness (rk)
Pre-registration: R1-keyed robustness (offline replay; family "sub-call formats"). Results: r1keyed-robustness.md (NOT ROBUST; exploratory section post hoc).

| File | Purpose | Used by |
|---|---|---|
| `rk_prepare.py` | inputs of the session (three new batchings P1-P3 of the S1 units; S2 and S3 units, batches and rule-resolved tasks) | imported or run by `rk_analysis.py`, `test_rk.py`; do not move |
| `rk_build.py` | builder of the R1-keyed robustness kernel folder | imported or run by `test_rk.py`; do not move |
| `rk_cost.py` | GPU-h estimate of the session (from version 1 of the sub-call formats kernel) | – |
| `rk_analysis.py` | pre-registered analysis (ROBUST / NOT ROBUST over P1-P3; S2 and S3 descriptive) | imported or run by `test_rk.py`; do not move |
| `rk_units.json` | committed record of the inputs (partition seeds, batches as unit ids, counts, spec and templates sha256) | read by `rk_analysis.py`, `rk_build.py`, `rk_cost.py`; do not move |
| `rk_exploratory.py` | post hoc, exploratory (2026-11-30): voting across batchings (A) and confusion-matrix count correction, BBSE (B); output `outputs/rk_exploratory.txt` | run by `test_rk_exploratory.py` (imports it) |
| `test_rk_exploratory.py` | synthetic tests of `rk_exploratory.py` (count recovery, clipping, refusals, condition numbers, answer rule) | – |
| `rk_ceiling_data.py` | descriptive (2026-11-30): fully-correct ceiling on version 26 (H1) and data with the S1 label set at 131K (H2: units, overlap, fixable runs, replay cost); output `outputs/rk_ceiling_data.txt` | – |

## Cross-partition voting on 131K data (vt)
Pre-registration: Cross-partition voting on 131K data (offline replay; family "sub-call formats"). Results: voting-131k.md (STOP).

| File | Purpose | Used by |
|---|---|---|
| `vt_prepare.py` | inputs of the session (the 4,944 units of the 131K run sets A131 and RB, their rule-resolved tasks, the four batchings W0-W3, the 9,900 requests, the compact kernel input; spec and kernel input git-ignored) | imported or run by `vt_analysis.py`, `test_vt.py`; do not move |
| `vt_build.py` | builder of the kernel folder (kernel below 1 MiB; the kernel's own rebuild checked against the request list) | imported or run by `test_vt.py`; do not move |
| `vt_cost.py` | GPU-h estimate of the session (from version 1 of the R1-keyed robustness kernel) | – |
| `vt_analysis.py` | pre-registered analysis (GO / STOP on A131 with A20; RB and single batchings descriptive) | imported or run by `test_vt.py`; do not move |
| `vt_units.json` | committed record of the inputs (unit ids, batchings as unit ids, counts, request-list, kernel-input and templates sha256) | read by `vt_analysis.py`, `vt_build.py`, `vt_cost.py`; do not move |
| `test_vt.py` | tests (synthetic and end to end with synthetic rows) | – |

## Full-coverage replay for answer-driven sub-calls (fc)
Pre-registration: Full-coverage replay for answer-driven sub-calls (data collection; no decision rule). Results: answer-driven-subcalls-exploration.md (gates of both sets). The K131 replies are sealed (only `fc_gate.py` reads them before a confirmatory pre-registration).

| File | Purpose | Used by |
|---|---|---|
| `fc_prepare.py` | inputs of the session (every distinct (window, question) of S1's and K131's windows, the line -> unit map, the four batchings per set, the 11,720 requests, the compact kernel input; spec and kernel input git-ignored) | imported or run by `fc_gate.py`, `test_fc.py`; do not move |
| `fc_build.py` | builder of the kernel folder (kernel below 1 MiB; the kernel's own rebuild checked against the request list) | imported or run by `test_fc.py`; do not move |
| `fc_cost.py` | GPU-h estimate of the session (from version 1 of the voting 131K kernel) | – |
| `fc_gate.py` | gates and counts only (the seal: no label, accuracy or policy) | imported or run by `test_fc.py`; do not move |
| `fc_units.json` | committed record of the inputs (window ids, unit ids, line -> unit map, batchings as unit ids, counts, sha256) | read by `fc_gate.py`, `fc_build.py`, `fc_cost.py`; do not move |
| `test_fc.py` | tests (synthetic and end to end with synthetic rows) | – |

## Answer-driven sub-calls simulator (ads)
Library for the task-level simulation of sub-call policies (B-all, P0 to P4); written and committed before any real reply was simulated. It holds no loader for real replies; the 131K replies of the full-coverage replay are sealed. Results: answer-driven-subcalls-exploration.md (exploratory, S1); answer-driven-subcalls-k131.md (confirmation on K131, STOP).

| File | Purpose | Used by |
|---|---|---|
| `ads_sim.py` | policies, random orders, simulation, summary and report (aggregates only) | imported by `test_ads_sim.py`; do not move |
| `test_ads_sim.py` | tests on synthetic data only | – |
| `ads_s1_explore.py` | exploratory (post hoc) runner on S1 (2026-12-02): loads the S1 rows of the full-coverage replay (K131 rows skipped as raw text), runs `ads_sim.py` unchanged; output `outputs/ads_s1_explore.txt` | – |
| `ads_k131_confirm.py` | pre-registered confirmation on the sealed K131 replies (P2 α 0.1, n0 50 against P0; GO / STOP); runs `ads_sim.py` unchanged | run by `test_ads_k131.py` (imports it) |
| `test_ads_k131.py` | tests of `ads_k131_confirm.py` on synthetic data | – |

## Keyed batches with a root (kb)
Pre-registration: Keyed batches with a root (family "keyed batches"; two Kaggle sessions, each approved separately). Results: keyed-batches-root.md (STOP; with the post hoc section "what the root did").

| File | Purpose | Used by |
|---|---|---|
| `kb_build.py` | runner variants kb-1 and kb-2 (version 26's runner + edits K1-K5: arms d1 and K at depth 1, the task halves) | imported or run by `kb_analysis.py`, `kb_cost.py`, `test_kb.py`; do not move |
| `kb_cost.py` | GPU-h estimate per session (from version 26) | – |
| `kb_mde.py` | MDE of the primary test (24 tasks x 4 seeds) with the model of `power_mde.py` | – |
| `kb_analysis.py` | pre-registered analysis (K - d1 on the comparison tasks and on all tasks; Holm) | imported or run by `test_kb.py`, `kb_root_behaviour.py`; do not move |
| `test_kb.py` | tests (synthetic, the real halves, a mock dry run of the built runner) | – |
| `kb_root_behaviour.py` | post hoc, descriptive: what the root did per arm (main strategy, numbered-batch code, batch sizes, counting by sub-call, exceptions, failed sub-calls) | imported by `test_kb_root_behaviour.py` |
| `test_kb_root_behaviour.py` | tests of its pure functions (synthetic code and labels) | – |

## Labelling helper in the REPL (lh)
Pre-registration: Labelling helper in the REPL (family "keyed batches"; option A, one Kaggle session). Results: labelling-helper.md.

| File | Purpose | Used by |
|---|---|---|
| `lh_build.py` | runner of session lh-a (version 26's runner + edits H1-H5: arm H with the REPL global `label_lines`, 160 H runs + 10 sampled d1 runs) | imported by `lh_analysis.py`, `lh_cost.py`, `test_lh.py`; do not move |
| `lh_cost.py` | GPU-h estimate of the session (from versions 27/28) | – |
| `lh_analysis.py` | pre-registered analysis (H - d1 on the comparison tasks and on all tasks against the d1 of versions 27/28; Holm; drift check) | imported by `test_lh.py` |
| `lh_mock_openai.py` | mock server for the dry runs (synthetic items; R1-keyed replies by a sha256 rule) | run by `test_lh.py` |
| `test_lh.py` | tests (builder, session list, sample, `label_lines`, parser equality, mock dry runs, analysis functions, cost) | – |

## Helper compliance pilot (hc)
Pre-registration: Helper compliance pilot (family "keyed batches"; one Kaggle session). Results: `results/helper-compliance-pilot.md`.

| File | Purpose | Used by |
|---|---|---|
| `hc_build.py` | runner of session hc-p (version 29's lh-a runner + edits C1-C5: arm H2 with `label_lines` listed through the library's custom_tools, presence check in worker.log, 24 runs) | imported by `hc_analysis.py`, `hc_cost.py`, `test_hc.py`; do not move |
| `hc_cost.py` | GPU-h estimate of the session (from version 29) | imported by `test_hc.py` |
| `hc_analysis.py` | pre-registered analysis (infrastructure rule; gate: runs with >= 1 label_lines call, >= 12 of 24; descriptive measures) | imported by `test_hc.py` |
| `test_hc.py` | tests (description, final prompt, build, session list, mock dry runs with `lh_mock_openai.py` incl. a run without the helper, presence fields, gate, cost) | – |

## Harness-labelled context (hl)
Pre-registration: Harness-labelled context (family "harness-labelled context"; one Kaggle session). Results: `results/harness-labelled-context.md`.

| File | Purpose | Used by |
|---|---|---|
| `hl_prepare.py` | offline: label-set rule on the first context line, per-line label codes from the W0 seed-1001 replies of the full-coverage replay (S1 only; K131 sealed), coverage, harness-only pipeline by question type, labelling cost per window; prints aggregates only | imported by `hl_build.py`, `hl_analysis.py`; do not move |
| `hl_build.py` | runner of session hl-a (version 29's lh-a runner + edits E1-E5: arm HL with the `label_field` entry in the library's custom-tools section and the labelled context; 160 HL + 10 d1 runs); the label codes exist only in the built runner | imported by `hl_cost.py`, `test_hl.py`; do not move |
| `hl_cost.py` | GPU-h estimate of the session (from version 29) | imported by `test_hl.py` |
| `hl_analysis.py` | pre-registered analysis (infrastructure rule; HL - d1 primary on 24 comparison tasks, secondary on 40, Holm; descriptive: harness-only reference, agreement with it, costs, label-field use) | imported by `test_hl.py` |
| `hl_mock_openai.py` | scripted mock server for the dry runs (prints counts only) | `test_hl.py` |
| `test_hl.py` | tests (entry line, final prompt, build, session list, codes, line format, real windows, mock dry runs incl. cut codes, analysis functions, cost) | – |

## Planner + harness executor (ha)
Pre-registration: Planner + harness executor (family "planner + harness executor"; one Kaggle session). Results: `results/planner-harness-executor.md`.

| File | Purpose | Used by |
|---|---|---|
| `ha_build.py` | runner of session ha-a (version 29's lh-a runner + edits A1-A5: arm HA = one planner call with a fixed prompt and the task's root prompt, no context; a JSON plan; code counts arm HL's labels and computes the answer; 144 runs on the 36 tasks with a counting rule); the label codes exist only in the built runner | imported by `ha_cost.py`, `ha_analysis.py`, `test_ha.py`; do not move |
| `ha_cost.py` | GPU-h estimate of the session (first root turn of version 31's HL runs as proxy) | imported by `test_ha.py` |
| `ha_mde.py` | MDE at 24 x 4 and 36 x 4 (`kb_mde.py`'s model unchanged, `power_mde.py` imported) | pinned by `ha_analysis.py` |
| `ha_analysis.py` | pre-registered analysis (infrastructure rule; HA - d1 primary on 24 comparison tasks, secondary on 36, Holm; descriptive: HA - HL, 40 tasks with label_independent counted as wrong, plan quality, agreement, costs) | imported by `test_ha.py` |
| `ha_mock_openai.py` | scripted mock server for the dry runs (logs counts and settings only) | `test_ha.py` |
| `test_ha.py` | tests (build and pin, session list, plan parser, executor on synthetic text and the 36 real tasks, mock dry runs incl. a missing window, analysis functions, cost) | – |
| `ha_label_robustness.py` | post hoc, descriptive (2026-12-04): the registered HA executor with version 32's plans on each of the 20 stored S1 label sets of the full-coverage replay (W0-W3 x seeds 1001-1005); fully correct, HA - d1 and exact p per set; prints aggregates only | – |

Replication at 131K (registered 2026-12-07; pre-registration "Planner + harness executor: replication at 131K"). Results: `results/planner-harness-executor-131k.md`.

| File | Purpose | Used by |
|---|---|---|
| `ha131_build.py` | runner of session ha131-a (the ha-a runner + edits K1-K3: the codes of the 20 K131 label sets inline, session block, the plan executed on each set with `ha_set_scores`; 156 runs on the 39 h131k tasks with a counting rule); usage history of the K131 sets; the label codes exist only in the built runner | imported by `ha131_cost.py`, `ha131_analysis.py`, `test_ha131.py`; do not move |
| `ha131_cost.py` | GPU-h estimate of the session (version 32's worker time per run; overhead of versions 27-32) | pinned by `ha131_analysis.py`; `test_ha131.py` |
| `ha131_mde.py` | MDE at 25 x 4 and 37 x 4 (`ha_mde.py`'s binary model; a conservative reference for the 20-set mean); output `outputs/ha131_mde.txt` | pinned by `ha131_analysis.py` |
| `ha131_analysis.py` | pre-registered analysis (task score = mean over 20 sets x 4 seeds against d1 of Step A-131K; primary on 25 comparison tasks, secondary on 37, Holm; self-checks incl. the S1 20-set table (1,396) and K131 P0 (19 / 25); descriptive per set, plan quality, agreement, costs) | `test_ha131.py` |
| `test_ha131.py` | tests (build and pin, session list, usage history, codes, 20-set task score on synthetic data, self-check, full analysis on synthetic rows, mock dry runs incl. a missing window in one set, cost) | – |

Majority labels in the harness, offline (registered 2026-12-09; pre-registration "Majority labels in the harness (offline)"). Results: `results/majority-labels-harness.md`.

| File | Purpose | Used by |
|---|---|---|
| `mv_analysis.py` | pre-registered analysis: arm V4 (per-unit plurality label over W0-W3 seed 1001 of the full-coverage replay) with the stored plans of versions 32 / 33 and the registered executor; T1 V4 - HA and T2 V4 - d1 at 131K (Holm over the two), T3 / T4 at 16K descriptive; DRAFT guard (`DRAFT = True` refuses all but `--self-check-only`) | `test_mv.py` |
| `mv_mde.py` | MDE by simulation with no data input (recorded arm means only); output `outputs/mv_mde.txt` | `test_mv.py` |
| `test_mv.py` | tests on synthetic data (majority, codes, task means and exact p, decision with Holm over {T1, T2}, descriptive block, run-file diff, self-check numbers, end to end, DRAFT guard, MDE tool) | – |
| `w0_diff_descr.py` | post hoc descriptive (2026-12-09, not registered): batching procedures of S1 / K131, net error per code, accuracy and unknown per code per batching (seed 1001), the 25 comparison tasks at 131K per set with gold gap and predicted margin, units that differ between W0-W3 in the user-scoped tasks; output `outputs/w0_diff_descr.txt` | – |
| `dep_unread_descr.py` | post hoc descriptive (2026-12-09, not registered): task dependence (tasks grouped by their in-scope lines; clusters and components per registered test) and classes of the unreadable items of the 20 stored S1 label sets (S1 rows only); output `outputs/dep_unread_descr.txt` | – |
| `parser2.py` | parser 2 for batched label replies (frozen 2026-12-09; designed post hoc on S1): the registered parser, plus a unique prefix / suffix / substring match of one label name for items it leaves unreadable; script mode = the S1 development evaluation | `parser2_k131.py`, `test_parser2.py` |
| `parser2_k131.py` | registered analysis "Parser re-read confirmation (K131)" (approved in `c51d46a`, run once 2026-12-09, STOP; committed as the run file, `RUN = True`; results `results/parser-reread-k131.md`): JSON check, reproduction check, re-read of the 20 K131 sets with both parsers, stored plans with the registered executor, T1 / T2 with Holm, three-condition decision | `test_parser2.py` |
| `test_parser2.py` | tests on synthetic data with random label names (parser rule, independent re-implementation, guard, decision, helpers, network block, run-file diff) | – |
| `label_error_descr.py` | post hoc descriptive (2026-12-09, not registered; design fixed in `results/label-error-structure.md` before the run): E1 gold gap of the compared labels against HA's task score (old parser and parser 2, both lengths); E2 controlled noise on the gold unit labels (symmetric, empirical S1 confusion, biased to one code; 7 rates × 50 seeds) with the stored plans, through a fast path of the registered executor verified on the 80 real sets; output `outputs/label_error_descr.txt` | – |
| `label_error_e3.py` | post hoc descriptive (2026-12-10, not registered; design fixed in `results/label-error-structure.md`, section "E3", before the run): per data line the number of the 20 S1 / K131 sets in which its label is wrong (old parser and parser 2); levels 0 / 1–5 / 6–14 / 15–20, share of wrong items from lines wrong in ≥ 15 sets, consistency of the wrong outcome per gold code, Binomial(20, p) reference, unit rows, the 13 shared lines of t17–t25; codes only, output scan; `outputs/label_error_e3.txt` |
| `dataset_config.py` | per-dataset configuration (2026-12-10): `DATASETS` (split, label count, instruction kind, header flag, support; imdb unsupported: multi-line items), `shards()` from `oolong_inventory.json`, `metadata_label_set` (label set from the dataset's metadata: the label vocabulary of all its rows, checked against `num_labels`; no header rule), `check_single_line`, `window_labels`; `TREC` = copies of the trec_coarse constants of the registered tools; no label names |
| `hg_build.py` | generic HA runner (2026-12-10; not registered, not pushed): edits G1–G3 on a built ha-a / ha131-a runner replace the header rule `ha_label_set` by the metadata lookup `ha_window_labels`; the built text holds label names and is never committed |
| `hg_repro_check.py` | reproduction check of the generic HA runner on trec_coarse (2026-12-10; no model call): metadata set = header set; version 32 144 / 144 answers and scores, 72 of 96 comparison; version 33 156 / 156 set scores on 20 sets, 1,276 of 2,000; metadata set of all 10 datasets at 16K; `outputs/hg_repro_check.txt` |
| `test_hg.py` | tests of `dataset_config.py` and `hg_build.py` with fake label names generated at run time (9 checks; includes `ha_run_one` with an in-process fake planner and the check that `strategy_analysis.py:351` is off the HA and d1 run paths) |
| `cost_accounting.py` | descriptive cost accounting (2026-12-09): per run root calls, root tokens (counted with the Qwen3-4B-Instruct-2507 tokenizer in the chat format; equal to vLLM's recorded counts where stored), sub-calls and sub tokens (per-call usage records), wall time, for d1 (16K, 131K), L0 (16K) and the HA planner; HA labelling per window from the full-coverage replay (requests and completion tokens recorded, prompt tokens counted); not shared / shared per question and break-even; `--tokenizer` path of a local tokenizer.json; output `outputs/cost_accounting.txt` | – |
| `dataset_feasibility.py` | feasibility check (2026-12-09, no model call): per OOLONG-synth dataset at 16K the label count, words per label name, header label set (built ha-a runner's `ha_label_set`), data lines per window (`ha_lines` against the labelled parse), scope-rule kinds and gold reproduction by `answer_of`, substring and same-first-word label pairs; aggregates only, output scan; `outputs/dataset_feasibility.txt`; `results/dataset-feasibility.md` |
| `sd_prepare.py` | diagnosis S (registered 2026-12-10; a diagnosis, units chosen by gold): systematic units (parser 2, wrong in >= 15 of 20 sets) and seeded controls of S1 and K131, one mixed shuffled batching (k = 10), 4 arms x 5 seeds; writes the git-ignored kernel input and request list and `sd_units.json` | `sd_build.py`, `sd_analysis.py`, `test_sd.py` |
| `sd_units.json` | record of diagnosis S: unit ids per group, counts, seeds, sha256 of the inputs (no text, no labels) | `sd_build.py`, `sd_analysis.py`, `test_sd.py` |
| `sd_build.py` | builds the kernel of diagnosis S from `kernel_labelcheck/sd_src.py` (4B then 8B in one session; checks < 1 MiB, constants and the exact rebuild of the request list; cap 7,200 s); prints the push command, never pushes | `test_sd.py` |
| `sd_analysis.py` | analysis of diagnosis S (registered, not run): majority of 5 seeds per unit; right / old wrong code / broken control per arm, parser 2 primary; the registered decision rule | `test_sd.py` |
| `test_sd.py` | tests of diagnosis S (synthetic labels; end to end on the real units with in-memory replies; 8 checks) | – |
| `gen_prepare.py` | generalization G (registered 2026-12-10): agnews / yahoo / spam 16K rows, metadata label sets, the 79 comparison and 29 count_one tasks (gold reproduced), primary set (scope all lines or users: 19 / 44 / 6) and date-scoped set, the label-list check of d1's context (list line added for spam), labelling inputs (W0–W3, seed 1001); writes the git-ignored kernel input and request list and `gen_units.json` | `gen_build.py`, `gen_analysis.py`, `test_gen.py` |
| `gen_units.json` | record of G: task ids per set, run order, window sha256, unit ids per data line, flags and sha256 (no text, no labels, no gold) | `gen_build.py`, `gen_analysis.py`, `test_gen.py` |
| `gen_build.py` | builds G's labelling kernel (`kernel_labelcheck/gl_src.py`, cap 3,600 s) and session-2 runner (ha-a + edits N0–N4 + G1–G3; cap 41,400 s; `--placeholder-codes` for the size check, `--expect-sha` before the push); prints the push command, never pushes | `gen_analysis.py`, `test_gen.py` |
| `gen_analysis.py` | G after session 1 (`codes`: registered parser, labelling gate) and after session 2 (`analyse`: HA plans executed on W0–W3, exact sign-flip on the equally weighted dataset means, GO rule on the primary set, secondary on 79, descriptive) | `gen_mde.py`, `test_gen.py` |
| `gen_mde.py` | MDE of G by resampling the S1 per-task HA − d1 differences (exact test and GO rule per simulation; `--sizes` for the primary set) | – |
| `test_gen.py` | tests of G (synthetic labels; real inputs and runner; synthetic session end to end; 7 checks) | – |
| `def_prepare.py` | DEF (registered 2026-12-10): the full-coverage replay's 11,720 requests with the definitions template of diagnosis S (same order, keys, units, seeds); writes the git-ignored kernel input and request list and `def_units.json` | `def_build.py`, `test_def.py` |
| `def_units.json` | record of DEF's inputs (sha256 and counts only) | `def_build.py`, `test_def.py` |
| `def_build.py` | builds DEF's kernel from `kernel_labelcheck/def_src.py` (cap 7,200 s; below 1 MiB; the kernel's rebuild equals the request list); prints the push command, never pushes | `test_def.py` |
| `def_sensitivity.py` | exact sensitivity of DEF's T1 (sign-flip on 25 tasks with Holm over {T1, T2}): p = 2 / 2^k for k same-direction tasks; smallest task counts by enumeration | `test_def.py` |
| `def_analysis.py` | registered analysis of DEF (`RUN = False` until approved): JSON check, pins, reproduction (61.0 / 51.0), DEF labels with parser 2, stored plans executed, T1 / T2 with Holm, three-condition decision, descriptive | `test_def.py` |
| `test_def.py` | tests of DEF (inputs against the replay; build; kernel paths against a mock server; sensitivity; decision rule; guard; reproduction; end to end; 8 checks) | – |
| `stage_diagnosis.py` | stage diagnosis of d1 traces (D / S / P / A / H detectors, fixed attribution rule; `docs/stage-diagnosis-scheme.md`); `RUN = False`, not run on real traces | `test_stage.py` |
| `test_stage.py` | tests of the stage diagnosis on synthetic traces made at run time (every branch of the rule, flags, detectors, answer dict, loader, guard; 16 checks) | – |
| `stage_validation.py` | automatic validation of the stage diagnosis (`docs/stage-diagnosis-scheme.md` §5): oracle repair (H, A, P; "needs a rerun"), error injection M1–M5 into correct runs (seed 20261211; mutants only outside the repository), per-run aggregates; pins `stage_diagnosis.py` by sha256 | – |
| `test_stage_validation.py` | 9 checks of `stage_validation.py` on synthetic traces (repairs, cross table, mutations, precision / recall counts, sha256 pin) | – |
| `stage_followup1.py` | Follow-up 1 of the stage diagnosis (`docs/stage-diagnosis-scheme.md`): registered correctness, D counterfactual on the read lines, accuracy by workflow level W0–W3 and coverage with chance levels, causes of runs without sub-calls; pins `stage_validation.py` | – |
| `test_stage_followup1.py` | 9 checks of `stage_followup1.py` on synthetic traces | – |
| `opd1_analysis.py` | scoring (registered F1) and stage diagnosis of the OOLONG-Pairs d1 runs (`docs/oolong-pairs-d1.md`, `docs/stage-diagnosis-scheme.md` "OOLONG-Pairs"); gold and questions pinned by sha256, read outside the repository | – |
| `test_opd1_analysis.py` | 7 checks of `opd1_analysis.py` on synthetic data | – |
| `deadline_guard.py` | deadline guard for d1 runners (2026-12-13): the 900 s task limit enforced inside running code blocks (checks at turn start, block start, every sub-call request and the root call; watchdog interrupt; hard stop with row and worker restart); `apply()` inserts it into a runner text | read by `cqd1_build.py` |
| `test_deadline_guard.py` | 8 checks of the guard on the ha-a runner with an in-process mock (normal runs unchanged; endless blocks stopped; hard stop through the worker; `--long`: the 900 s case) | – |
| `cqd1_prepare.py` | fixes the 19 CodeQA tasks (LongBench-v2 code tasks <= 262,144 Qwen3 tokens) and writes `cqd1_tasks.json` (`docs/codeqa-d1.md`) | – |
| `cqd1_tasks.json` | the 19 CodeQA tasks: ids, token and character counts, sha256 of context and root prompt, difficulty, length class (no text, no gold) | read by `cqd1_build.py`, `test_cqd1.py` |
| `cqd1_build.py` | builds the two CodeQA d1 kernels (k1 seeds 1-2, k2 seeds 3-4; ha-a runner + edits C1-C4 + deadline guard) | – |
| `cqd1_score.py` | CodeQA answer reading (LongBench-v2 `extract_answer`, lenient secondary) and scores, fixed before any run | – |
| `test_cqd1.py` | 4 checks of the CodeQA task list, kernels, answer reading and a mock dry run of kernel k1 | – |
| `cqd1_analysis.py` | CodeQA d1 scoring (primary, compensated, lenient; bootstrap interval over tasks) and diagnosis (coverage, segment proxy, levels W0-W3, sub-call errors by cause, largest sub-call input, H flags); written before any reply or trace was read (`docs/codeqa-d1.md` "Diagnosis details") | – |
| `test_cqd1_analysis.py` | 11 checks of `cqd1_analysis.py` on synthetic traces | – |
| `cg_prompt.py` | "Coverage gate" prompts: the paper's prompt 1a reconstructed (checked against the six line numbers of 1d), the 1d hunks, arm B2 (answer-dict and size edits), size check against `max_model_len`; `--doc` writes `docs/coverage-gate-prompts.md` (`docs/coverage-gate.md`) | read by `cg_build.py` |
| `cg_build.py` | builds the four "Coverage gate" kernels (B2 / CF x S1 16K / CodeQA; ha-a runner + edits E1-E7 (coverage gate, B2 prompt, arms) + deadline guard; CodeQA also C1-C3 of `cqd1_build.py`) | – |
| `cg_analysis.py` | "Coverage gate" analysis: reproduction of B1, T1 / T2 on the official OOLONG score (exact sign-flip for continuous differences) with Holm, GO rule, descriptive (gate, cost, stage diagnosis with the existing tools), sensitivity; committed with `RUN = False`; run once on 2026-12-15 in the run version (`RUN = True`, now committed) → `outputs/cg_analysis.json` (`results/coverage-gate.md`); `--reproduce-only`, `--cost-only`, `--sensitivity-only` read only B1 data or nothing | – |
| `test_cg.py` | 19 checks of the coverage-gate prompts, gate, decision rule, reproduction and kernels (mock dry runs) | – |
| `me_build.py` | builds the two "Map-extract pilot" kernels (arm ME at depth 1, seed 1: S1 16K and CodeQA; ha-a runner + edits M1-M7 (chunking by /tokenize, one fixed extraction request per part, REPL variable `evidence`, fixed sentence) + deadline guard; CodeQA also C1-C3 of `cqd1_build.py`) | – |
| `me_analysis.py` | "Map-extract pilot" analysis: B1 seed-1 reproduction, fixed rule (ME − B1 >= +5 on the S1 official score and >= −5 on CodeQA -> FULL), descriptive (diagnosis with the existing tools, `evidence` use, extraction and run cost); run once 2026-12-16 (committed run version, `RUN = True`; result STOP) | – |
| `me_bykind.py` | "Map-extract pilot" supplementary table (written after the registered run): S1 official / fully correct by question kind, B1 seed 1 vs ME; up / down with \|difference\| >= 0.01 | – |
| `test_me.py` | 10 checks of the map-extract chunking, fixed texts, runner patches (mock with /tokenize), ME-off equivalence, kernels and analysis | – |
| `me2_build.py` | builds the two "Map-extract pilot v2" kernels (`docs/map-extract-pilot-v2.md`): `me_build.py` (pinned by sha256) + edits V1-V7 (parts <= 4,000 tokens, extraction `max_tokens` 4,096, names `me2-…`, output folder `me2`); `--diff` prints the v1 -> v2 runner diff | – |
| `me2_analysis.py` | "Map-extract pilot v2" analysis: B1 seed-1 reproduction, configuration check, completeness (continuation sessions merged), validity (cut share <= 0.10 per benchmark, before any score), fixed rule as v1, descriptive with question kinds and v1 vs v2; `RUN = False`; `--reproduce-only`, `--cost-only` | – |
| `me2_select.py` | "Map-extract pilot v2" parameter selection (deviation): projected cut share (low / point / upper) and GPU-h of four (part size; `max_tokens`) pairs from the v1 output lengths; old and new rule; counts only | – |
| `me2_dbg.py` | "Map-extract pilot v2" parameter selection: lines and part index of the v1 S1 parts by reply class; counts only | – |
| `me2_rep.py` | "Map-extract pilot v2" parameter selection: share of repeated lines in the v1 S1 extraction replies by reply class; counts only | – |
| `test_me2.py` | 12 checks of the map-extract pilot v2: the 10 checks of `test_me.py` on the v2 kernels, P1 (parameter pair, v1 -> v2 diff, model length) and A2 (validity, configuration, continuation) | – |
| `me2_invalid_descr.py` | "Map-extract pilot v2" descriptive counts after the result INVALID (written after the validity check, not registered): validity, extraction v1 vs v2, S1 cut by part, `evidence` use, whole-run cost with B1; never reads the grade field; run once 2026-12-16 -> `outputs/me2_invalid_descr.json` | – |
| `stage_8b.py` | "8B root (descriptive)" (`docs/stage-diagnosis-scheme.md`): stage diagnosis and Follow-up 1 of the stored Qwen3-8B d1 runs beside the 4B S1 16K and Step A d1 runs on the same 40 tasks, through the pinned tools unchanged; scores, W0–W3, H flags, sub-calls; `RUN = False` until approved | – |
| `test_stage_8b.py` | 5 checks of `stage_8b.py` on synthetic rows (pins, guard, row selection, scores, H counts) | – |
| `oolong_pairs_check.py` | OOLONG-Pairs check: the 20 answer sets recomputed from the local trec_coarse 32K windows, compared with a downloaded answer file (counts only; `docs/benchmark-feasibility.md`) | – |
| `codeqa_tokens.py` | Qwen3 token counts of the 50 LongBench-v2 code-repository tasks (counts only; `docs/benchmark-feasibility.md`) | – |
| `opd1_build.py` | builds the kernel of "OOLONG-Pairs: d1 baseline at 32K" (`docs/oolong-pairs-d1.md`): the ha-a runner of version 32 with edits P1–P3 (20 queries on trec_coarse 32K window 0, d1 × seeds 1–4, cap 21,600 s); queries file and shard pinned by sha256; built runner never committed | – |

## Decomposition strategies
Pre-registration: Decomposition strategies (post hoc, descriptive; plan committed before the run). Results: decomposition-strategies.md.

| File | Purpose | Used by |
|---|---|---|
| `decomposition_analysis.py` | strategies of the depth-1 roots per run, label accuracy, count errors, errors-only answer and within-task contrasts | imported or run by `test_decomposition_analysis.py`; do not move |

## v1–v4 and replay R1
Pre-registration: v4: decision rule fixed in LOG.md; R1: none. Results: v4-truncation-sweep.md; replay-v1-event-loop.md.

| File | Purpose | Used by |
|---|---|---|
| `v4_decision.py` | applies the v4 decision rule to the v4 metrics | – |
| `oolong_pick.json` | the 5 tasks of v1 | – |
| `oolong_pick_v2.json` | the 20 tasks of v2–v4 | – |
| `build_replay_kernel.py` | assembles the replay kernel (R1) | – |
| `build_replay_spec.py` | builds the replay spec from v3 trajectories (R1) | – |
| `replay_batches.py` | replays a run's sub-call sequence against the mock server | – |
| `replay_sweep.sh` | sensitivity sweep of replay_batches.py | – |
| `check_batched_logging.py` | mock check that repeated batched calls are logged | – |
| `mock_list_prompts.py` | mock reproduction of two Step A-131K sub-call error types | – |

## Cross-experiment exploratory analyses
Pre-registration: none (post hoc; each planned in LOG.md). Results: coverage-analysis.md; mechanism-analysis.md; robustness-ci.md; power-mde-16k.md.

| File | Purpose | Used by |
|---|---|---|
| `coverage_analysis.py` | information-access analysis of trajectories | imported or run by `strategy_analysis.py`, `test_noisy_oracle.py`, `wrep_analysis.py`; do not move |
| `strategy_analysis.py` | root code strategies and sub-call label accuracy; its parse_label is the shared label parser | imported or run by `aac_analysis.py`, `csc_analysis.py`, `csc_build.py`, `csc_prepare.py`, `label_check_analysis.py`, `labelcheck_d_formats.py`, `labelcheck_prepare.py`, `m8b_analysis.py`, `margin_gold_analysis.py`, `noisy_prepare.py`, `oracle_analysis.py`, `subcall_repeat_analysis.py`, `test_csc_analysis.py`, `test_labelcheck_d_formats.py`, `test_oracle.py`, `test_subcall_repeat_analysis.py`, `wrep_analysis.py`; do not move |
| `gap3_failure_modes.py` | counts of small-model failure modes (gap 3) | – |
| `power_mde.py` | power / MDE analysis at 16K | – |
| `robustness_ci.py` | 95% intervals across finished experiments | imported or run by `test_robustness_ci.py`; do not move |
| `findings_values.py` | unrounded values for the claims ledger of docs/findings-16k-outline.md | imported or run by `robustness_ci.py`, `test_robustness_ci.py`; do not move |

## Tests (runner and tools)
Pre-registration: the section of the tested experiment. Results: –.

| File | Purpose | Used by |
|---|---|---|
| `test_aac_analysis.py` | tests of aac_analysis | – |
| `test_attr_runner.py` | tests of attr_runner | – |
| `test_b131k_runner.py` | tests of b131k_runner | – |
| `test_build_push_dir.py` | tests of build_push_dir | – |
| `test_cb.py` | tests of cb | – |
| `test_decomposition_analysis.py` | tests of decomposition_analysis | – |
| `test_cprime_limit_analysis.py` | tests of cprime_limit_analysis | – |
| `test_cprime_pilot_report.py` | tests of cprime_pilot_report | – |
| `test_cprime_runner.py` | tests of cprime_runner | imported or run by `test_rb_runner.py`, `test_rba_runner.py`; do not move |
| `test_csc_analysis.py` | tests of csc_analysis | – |
| `test_label_check_analysis.py` | tests of label_check_analysis | – |
| `test_labelcheck_d_formats.py` | tests of labelcheck_d_formats | – |
| `test_m8b_overflow_sensitivity.py` | tests of m8b_overflow_sensitivity | – |
| `test_m8b_runner.py` | tests of m8b_runner | – |
| `test_margin_gold_analysis.py` | tests of margin_gold_analysis | – |
| `test_noisy_oracle.py` | tests of the runner (kernel/run_rlm.py) | – |
| `test_oracle.py` | tests of the runner (kernel/run_rlm.py) | – |
| `test_pilot8b_report.py` | tests of pilot8b_report | – |
| `test_prepush_check.py` | tests of prepush_check | – |
| `test_r4_filter.py` | tests of the runner (kernel/run_rlm.py) | – |
| `test_rb_analysis.py` | tests of rb_analysis | imported or run by `test_rb_followup.py`; do not move |
| `test_rb_followup.py` | tests of rb_followup | – |
| `test_rb_runner.py` | tests of rb_runner | imported or run by `test_rba_runner.py`; do not move |
| `test_rb_sample_divergence.py` | tests of rb_sample_divergence | – |
| `test_rba_runner.py` | tests of rba_runner | – |
| `test_robustness_ci.py` | tests of robustness_ci | – |
| `test_rk.py` | tests of rk_prepare, rk_analysis, rk_build and the kernel template | – |
| `test_sf.py` | tests of sf_prepare, sf_analysis, sf_build and the kernel template | – |
| `test_subcall_errors.py` | tests of the runner (kernel/run_rlm.py) | – |
| `test_subcall_repeat_analysis.py` | tests of subcall_repeat_analysis | – |
| `test_wrep_runner.py` | tests of wrep_runner | – |
| `test_wrep_t2_decomposition.py` | tests of wrep_t2_decomposition | – |

## Shared / infrastructure
Pre-registration: –. Results: –.

| File | Purpose | Used by |
|---|---|---|
| `prepush_check.py` | pre-push check (docs/data-and-privacy.md); required before every push | imported or run by `test_prepush_check.py`; do not move |
| `build_push_dir.py` | builds the Kaggle push folder of the earlier registered runner variants | imported or run by `test_build_push_dir.py`, `test_rb_runner.py`, `test_rba_runner.py`; do not move |
| `mock_openai.py` | scripted OpenAI-compatible mock server for dry runs | imported or run by `b131k_mock_check.py`, `m8b_mock_check.py`, `mock_list_prompts.py`, `test_b131k_runner.py`, `test_cb.py`, `test_cprime_runner.py`, `test_label_check_analysis.py`, `test_m8b_runner.py`, `test_rb_runner.py`, `test_rba_runner.py`, `test_subcall_errors.py`; do not move |
| `oolong_inventory.py` | inventory of oolong-synth at the pinned revision (counts and ids) | – |
| `oolong_inventory.json` | the inventory, with the LFS sha256 of every shard (used to check the shards) | read by `b131k_pick.py`, `labelcheck_d_formats.py`, `subcall_repeat_analysis.py`, `test_b131k_runner.py`, `test_wrep_runner.py`, `window_pick.py`; do not move |
| `oolong_meta.py` | reads metadata columns of validation shards to pick tasks | – |
| `oolong_val_meta.json` | validation metadata (local, git-ignored) | read by `m8b_prepare.py`, `power_mde.py`, `prepush_check.py`, `stepa131k_exploratory.py`, `stepa_exploratory.py`, `test_rb_analysis.py`; do not move |
| `scan_dataset_text.py` | finds verbatim OOLONG text in project files | – |
