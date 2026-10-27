# RLM feasibility check: hand-off (2026-10-22)

Scope: does the official RLM code (alexzhang13/rlm; Zhang, Kraska, Khattab, arXiv 2512.24601) run on Kaggle, and what does a small experiment show compared with the paper? Full record, with every command, number and correction: `LOG.md`. Labels: [obs] observed in our runs or files; [paper] from the PDFs; [hyp] hypothesis.

## 1. What was done
| Run | What | Key numbers | Reliable? |
|---|---|---|---|
| v1 (2026-10-19) | Qwen3-8B, T4×2, README needle task + 5 OOLONG trec_coarse tasks @16K, depth 0 vs 1 | OOLONG 40.0 vs 40.0 (2/5 each); needle 0 vs 0 (depth 0 overflowed the 32K window); 0.24 GPU-h | Runs and depth-0 results: yes. Depth 1 used only single `llm_query` calls (not hit by the batching bug), but N = 5, so no comparison is meaningful. |
| v2 (2026-10-19) | Qwen3-8B, 20 OOLONG tasks @16K, depth 0 vs 1 | depth 0: 25.0 (5/20); depth 1: 30.0 (6/20); 1.21 GPU-h | Depth 0: yes. **Depth 1: unreliable** — batching bug / 300 s client timeout (14000021 lost 448 of 776 sub-calls). |
| v3 (2026-10-19/20) | Qwen3-4B-Instruct-2507, same 20 tasks, depth 0 vs 1 | depth 0: 25.0 (5/20); depth 1: 29.5 (5/20); 0.92 GPU-h | Depth 0: yes. **Depth 1: unreliable** — batching bug (14000020, 14000049, 14000057 lost 44–48% of their batched sub-calls; 561 in total). |
| v4 (2026-10-21) | Qwen3-4B, depth 0 only, stdout cut 500 / 2,000 / 5,000 / 20,000 chars × seeds 1–2, 20 tasks | fully correct 3,3 / 3,5 / 3,4 / 3,4 of 20; pre-registered rule: **no effect detected at 500; 2,000 and 5,000 untested** (cut output in 2 and 0 tasks); 2.12 GPU-h | Yes (depth 0, no sub-calls). Detectable effects ≥ ~15–20 points only. Seeded runs were deterministic. |
| Replay R1 (2026-10-22) | real vLLM 0.8.5 + same client stack; v3's sub-call sequences ×3, then `Connection: close` | errors 188/188/188 (v3 188), 190/190/190 (v3 190), 183/175/187 (v3 183); with `Connection: close`: 0 errors, all logged; 0.40 GPU-h | Yes for the mechanism. Error counts in range except one (175 vs 182–188). Prediction "failed calls never reach the server" was wrong: 78% were received and aborted. |
| v5 = option H (2026-10-26/27) | Qwen3-4B, depth 0, prompt P (paper App. C (2)) vs L (library prompt, sub-calls blocked), 40 OOLONG tasks @16K × seeds 1–4, pre-registered (c404924, 880bfc0) | 320/320 runs ok; fully correct (seed-averaged) P 25.0, L 41.9 points; L − P +16.9 points, 21 tasks up / 4 down / 15 tied, exact p = 0.000328 → **effect detected** (G2, single confirmatory test); mean score +16.6, p = 0.000355; 4.92 GPU-h | Yes (depth 0 only). Shows a depth-0 prompt effect for this model at 16K; it does not show which prompt feature matters (bundle), anything at depth 1, or the read-budget part (truncation, cap). |
| Pilot d1 (2026-10-27; excluded from every analysis) | Qwen3-4B, depth 1, library prompt, all patches (R5, R6, R8, R4 filter), 6 of the 40 option-H tasks × seeds 98, 99, no scores; then memory check | 12/12 runs ok; 95.5 s mean, 490.1 s max per run; sub-calls 14,102 attempted = completed = logged, 0 failed (one batch of 14,011 prompts sent as 701 chunks); vLLM 14,156 received = completed, 0 aborted; 0 event-loop tracebacks, no other stderr; memory check: 65,536 starts (KV cache 7.74 GiB/GPU = 112,720 tokens; one 65,455-token prefill 76.3 s), 131,072 refused at 0.90 utilisation; 0.44 GPU-h | Yes for the mechanism and costs; no task scores by design |
| Step A (2026-10-27) | Qwen3-4B, depth 1, library prompt (= v5 arm L), all patches, the 40 v5 tasks × seeds 1–4, pre-registered (c441fea) | 160/160 runs ok; d1 38.1 vs. d0(L) 41.9 points; **Δ_L = −3.8, exact p = 0.373 → not detected** (Holm); G3 passed (31 tasks); exploratory Δ_P +13.1 (p = 0.010); 12,360 of 12,380 sub-calls completed (20 failed in one batch, cause [Unv]); 3.96 GPU-h | Yes for this setting (Qwen3-4B, 16K, one read budget); not detected ≠ no effect |
| Arm P' (2026-10-27) | Qwen3-4B, depth 0, arm P without the metadata sentence "Each sub-LLM call can handle roughly ~100k tokens at once.", the 40 v5 tasks × seeds 1–4, pre-registered (0b417bd) | 160/160 runs ok; P' 26.9 vs. P 25.0 points; **P' − P = +1.9, exact p = 0.788 → not detected** (Holm over three); exploratory 95% CI [−6.9, +10.6], L − P' +15.0 (p = 0.020), Δ_P' +11.2 (p = 0.089); P' 3.72 turns and 684.7 characters per turn (P 4.64, 401.8); 0 failed sub-calls; about 2.40 GPU-h | Yes for this setting; the sentence does not explain the L − P gap at ≥ ~13 points; P stays the baseline (the prompt as implemented) |
**All depth-1 results from v2 and v3 are unreliable because of the batching bug** (and, in v2, the fixed 300 s client socket timeout). Their scores and any depth-1 minus depth-0 difference are unknown, not bounded.

## 2. Established, not established, open
Established [obs]:
- The library (rlms @ d04208a, unmodified) runs on Kaggle T4×2 with vLLM 0.8.5.post1 (V0 engine, fp16) for Qwen3-8B and Qwen3-4B-Instruct-2507.
- Library defaults have been 30 iterations and a 20,000-character stdout cut since 2025-12-26; the "~20K" prompt sentence and the "Turn i/max" display arrived on 2026-05-24, after all paper versions.
- Neither public implementation (rlm, rlm-minimal) passes "constant-size metadata" of stdout as Zhang v2/v3 §2 describes; both cut by characters (20,000 / 100,000).
- Batching bug: `LMHandler._handle_batched` runs each batch in a new event loop while `OpenAIClient` reuses one `AsyncOpenAI` pool → "Event loop is closed" for calls on stale keep-alive connections; such calls are returned as error strings and not logged. In the real-vLLM replay, 1,303 of 1,679 failed calls (78%) were received by vLLM and then aborted and 376 (22%) were never received; none completed. Reproduced locally (mock) and on real vLLM; `default_headers={"Connection": "close"}` removes it in the replay. No upstream fix or report as of 2026-10-22.
- At 16K, depth 0, Qwen3-4B: a 500-char cut had no detectable effect (pre-registered rule; 20K seed noise: 3, 4, 5 of 20, 4–5 task flips).
- Paper numbers checked: Fig. 3a and Table 1 values as quoted (v3); Table 1 depth labels are relabelled from v1/v2 "RLM"/"no sub-calls" with identical values and costs [paper].
- Memory check (2026-10-27, Kaggle version 6): Qwen3-4B on T4 ×2 at `--gpu-memory-utilization 0.90` starts at `--max-model-len 65536` (KV cache 112,720 tokens; one 65K-token prefill about 76 s) and refuses 131,072. [Syn]: the RLM path keeps the input in the REPL, so the 131K limit affects only a base-model baseline (whole input in one request), not RLM runs on long inputs; G4 still needs a depth-0 check of whether realistic cuts (2,000 / 5,000 / 20,000 characters) bind at a longer input length (later).
Not established:
- Any reliable depth-1 result or depth-1 minus depth-0 effect at 16K (v2/v3 depth 1 unreliable).
- Whether the read budget (cut length, iteration cap, depth-0 prompt) changes the measured recursion effect (gap 1): no budget × depth data exist.
- Which code, commit, truncation and iteration cap produced Zhang's Table 1 or Alizadeh's replication.
- Exact cause of 14000049's run-to-run variation (175–187) [hyp: latency-dependent connection expiry]; v2's 60 later losses (not replayed).
Open:
- Table 1, GPT-5 OOLONG depth 1: 56.5 (v1/v2) vs 56.0 (v3) — two hypotheses, unresolved: (a) transcription/table edit (same cost; unchanged "28.4%" text; 56.5 in v3's depth-2 row) vs (b) changed scoring (v1/v2 state numeric partial credit, v3 does not; v3 Figure 9 shows 28/50 correct = 56.0). Settled only by the authors' scoring statement, per-task scores, an erratum, or the evaluation code.
- Option H (depth-0 prompt bundle P vs L): **run as v5 (2026-10-26/27): effect detected** (L − P +16.9 points, exact p = 0.000328; see the v5 row in §1). The one-feature variants H1 (P + read-budget sentence) and H2 (L without orchestrator addendum): not run; they are the pre-planned follow-up to attribute the effect (`docs/gap1-go-stop-rules.md` G2). Arm P' (2026-10-27) ruled out the metadata sub-LLM sentence as the explanation at ≥ ~13 points (`results/pclean.md`).

## 3. Before re-running depth 1
- With `Connection: close`, 1 of 6 replay turns (14000020 turn 5) still printed an asyncio traceback ending in "RuntimeError: Event loop is closed" to stderr, with no failed calls. In a real RLM run that stderr would be shown to the root model and counted as an error turn by the library (`format_execution_result` includes stderr; `_check_iteration_limits` treats stderr as an error) [hyp, from code].
- Checks before any depth-1 run:
  1. Pass `default_headers={"Connection": "close"}` in `backend_kwargs`; confirm the mirrored sub-call client (created by `sub_sampling_args`) inherits it.
  2. Local mock dry run of `kernel/run_rlm.py` at depth 1 with a scripted multi-batch loop (`tools/mock_openai.py` with `MOCK_KEEPALIVE=1 MOCK_IDLE_TIMEOUT=5`): logged = attempted, no "Error:" strings.
  3. Measure how often the asyncio traceback reaches `REPLResult.stderr`; decide (and pre-register) whether to filter it in the runner or accept it.
  4. Guard against the fixed 300 s client socket timeout (`comms_utils.py:179/231`): split batches above ~20 prompts.
  5. Run vLLM without `--disable-log-requests` so received / aborted / completed requests can be counted; use per-request seeds.

## 4. Pinned versions and accounts
| Item | Value |
|---|---|
| rlm (library) | https://github.com/alexzhang13/rlm @ `d04208afbad29ca675ab13478c40ee8bebc84bfe` (2026-09-24; upstream main unchanged as of 2026-10-22); PyPI `rlms` 0.1.3 |
| rlm-minimal | https://github.com/alexzhang13/rlm-minimal @ `973f8d4acf3af2c86dc170af91607bf8b0c4d0ea` (2026-01-06) |
| Server env (Kaggle) | Python 3.12 venv: vllm 0.8.5.post1, torch 2.6.0, transformers 4.51.3, openai 1.79.0 (`kernel/vllm-lock.txt`, resolved with `--exclude-newer 2025-06-01`) |
| Client env (Kaggle) | Python 3.12 venv: rlms @ d04208a, openai 3.35.1, httpx 0.28.1 (`kernel/rlm-lock.txt`) |
| Local env | Python 3.12.3, uv 0.12.5, `.venv` with rlms @ d04208a (from `../../third_party/rlm`), same openai/httpx/httpcore/anyio versions as Kaggle; full package list in `local-env-lock.txt` (rebuilt 2026-10-26 with identical versions) |
| Kaggle image | Python 3.13.15 system; T4 ×2; vLLM V0 engine, XFormers |
| Models | `Qwen/Qwen3-8B` @ `b968826d9c46dd6066d109eabc6255188de91218` (main since 2025-07-26; used in v1, v2); `Qwen/Qwen3-4B-Instruct-2507` @ `cdbee75f17c01a7cc42f958dc650907174af0554` (main since 2025-09-17; used in v3, v4, R1). Determined from the HF commit history (read-only API, 2026-10-22): no commits after these dates, so `snapshot_download` (no revision given) resolved to them; the local HF cache `refs/main` for Qwen3-4B-Instruct-2507 also points to `cdbee75`. Not recorded in the kernel logs; assumes no force-push. v5 (option H, 2026-10-26) used the same 4B revision, inferred the same way: no later commit on main (read-only HF API, 2026-10-26 18:42 UTC, after the run). **From 2026-10-27 the runner pins it** (`MODELS` revision → `snapshot_download(revision=…)`). |
| Data | `oolongbench/oolong-synth`, `data/validation-00003-of-00009.parquet` (trec_coarse @16,384), LFS sha256 `ad294595113adc6c2bb7bbe5ef696ebddc8f32c045d7b7e4f7fd595a7f424a67`, 773,810 bytes. Dataset revision: `f0d59eaf0febf130664cfceb710436c8e3216b2b` (2026-06-20) for v1, v2 (downloaded before 2026-10-19 14:50 UTC); `81d2f8d9349f6ff329d695f9be494051e9f05cb9` (2026-10-19 14:50 UTC, README-only change adding `license: mit`) for v3, v4 and local analysis. The shard is byte-identical in both revisions (same LFS sha256). 20 task ids in `kernel/run_rlm.py`. v5: `81d2f8d9…`, inferred (no later commit, HF API 2026-10-26 18:42 UTC); its shard hash was not logged. **From 2026-10-27 the runner pins `OOLONG_REVISION = 81d2f8d9…` in `hf_hub_download` and writes the shard sha256 (expected `ad294595…`) to `worker.log` and `data_versions.json`.** |
| Kaggle kernels | `bnnguynhu/rlm-feasibility` versions 1 (v1), 2 (v2), 3 (v3), 4 (v4), 5 (v5 = option H, pushed 2026-10-26 20:03:25 +07), 6 (depth-1 pilot and memory check, pushed 2026-10-27 01:54:47 +07), 7 (Step A, pushed 2026-10-27 02:48:51 +07), 8 (arm P', pushed 2026-10-27 12:11:55 +07); `bnnguynhu/rlm-eventloop-replay` version 1 (R1). All private. |
| Kaggle CLI / account | kaggle 2.2.4, user `bnnguynhu`, token in `~/.kaggle/access_token` (outside the repo; never copied) |
| GPU quota used | 4.89 of 30 GPU-h in the week ending 2026-10-24: v1 0.24, v2 1.21, v3 0.92, v4 2.12, R1 0.40. Week ending 2026-10-31: 11.73 of 30 GPU-h as of 2026-10-27 (`kaggle quota`; v5 4.92, pilot 0.44, Step A 3.96, P' about 2.40). |
| Papers | Zhang et al. arXiv 2512.24601 v1 (2025-12-31), v2 (2026-01-28), v3 (2026-05-11); Alizadeh et al. arXiv 2603.15653 v1 (2026-03-07) |

## 5. How to resume
Paths below are relative to `experiments/rlm-repro/` unless stated otherwise (layout since the 2026-10-26 restructure; see LOG.md, "Restructure: path changes").
1. Rebuild the local environment. Clone the upstream code from the repository root into `third_party/` (git-ignored), then build the venv from `experiments/rlm-repro/`:
   ```
   git clone https://github.com/alexzhang13/rlm third_party/rlm && git -C third_party/rlm checkout d04208afbad29ca675ab13478c40ee8bebc84bfe
   git clone https://github.com/alexzhang13/rlm-minimal third_party/rlm-minimal && git -C third_party/rlm-minimal checkout 973f8d4acf3af2c86dc170af91607bf8b0c4d0ea
   uv venv .venv --python 3.12
   grep -v -e '^rlms' -e '^#' local-env-lock.txt > /tmp/constraints.txt
   VIRTUAL_ENV=$PWD/.venv uv pip install -r /tmp/constraints.txt ../../third_party/rlm
   ```
   (`local-env-lock.txt` pins every package of the original environment; installing `third_party/rlm` refreshes its ignored `rlms.egg-info/`, tracked files stay unchanged.)
2. Sanity checks: `env -i PATH=$PATH HOME=$HOME PYTHONDONTWRITEBYTECODE=1 ../../experiments/rlm-repro/.venv/bin/python -m pytest -q -p no:cacheprovider --ignore=tests/test_docker_repl_persistent.py --ignore=tests/test_docker_repl_robustness.py` inside `third_party/rlm/` (expected 354 passed, 7 skipped).
3. Re-download analysis inputs to a scratch folder: the OOLONG shard `data/validation-00003-of-00009.parquet` and `tokenizer.json` for Qwen/Qwen3-8B and Qwen/Qwen3-4B-Instruct-2507 (`huggingface_hub.hf_hub_download`).
4. Reproduce the numbers from saved outputs: `compare.py outputs/vN --shard … --tokenizer … --csv …`; `tools/v4_decision.py outputs/v4/metrics.csv --v3 outputs/v3/metrics.csv`; `tools/gap3_failure_modes.py --shard … outputs/v1 outputs/v2 outputs/v3 outputs/v4`; replay checks with `tools/replay_batches.py` / `tools/replay_sweep.sh` against `tools/mock_openai.py`.
5. Kaggle: authenticate the CLI on the machine (`~/.kaggle/access_token`, never in the repo); edit `kernel/run_rlm.py` (`MODELS`, `SWEEP_CONFIGS`, `SWEEP_DEPTHS`, `KAGGLE_BUDGET_S`) or rebuild `kernel_replay/replay_vllm.py` with `tools/build_replay_spec.py` + `tools/build_replay_kernel.py`; dry-run locally against the mock; then `kaggle kernels push -p <folder> --accelerator NvidiaTeslaT4 --timeout <s>`, `status`, `logs`, `output`. Kaggle uploads only the `code_file`. Live logs may be empty while running (seen in R1); use `kaggle quota` to confirm GPU use.
Next two candidate steps (not run; estimates from observed per-run times). **Before any depth-1 re-run (step A, or any F/G/I-type run), the `Connection: close` stderr traceback (section 3) must be resolved, i.e. measured, and either filtered in the runner or accepted under a pre-registered rule.**
| Step | What | Size | GPU-h (estimate) |
|---|---|---|---|
| A. Bug-free depth 1 at 16K | Qwen3-4B, same 20 tasks, depth 1, seeds 1–2, with `Connection: close` and the checks in section 3; depth 0 reused from v4 (20K, seeds 1–2) | 40 runs (~110 s/run) | ~1.3–1.6 |
| B. Option H1 | depth 0, P + the read-budget sentence vs P, seeds 1–2 (v4 20K runs as control or re-run in-session) | 40 runs (+40 control) | ~0.5–0.8 (~1.1–1.6 with an in-session control) |
What each says about gap 1 (read budget × depth as a hidden variable in the recursion effect):
- A tests: the recursion effect (depth 1 − depth 0) at **one** read-budget setting (20,000-char cut, 12-turn cap shown as "Turn i/12", P prompt at depth 0, library prompt at depth 1), free of the batching bug. A does not test: whether that effect changes with the budget (no budget variation), other input lengths, or a prompt-matched comparison (depth 0 and depth 1 use different system prompts, so prompt and recursion are confounded).
- B tests: whether **telling** the depth-0 root about its read budget and the print rule moves the depth-0 score by ≥ 20 points at 16K, and its printing behaviour (bare-expression rate, chars per turn, turns). B does not test: the actual read limit (still 20,000 chars, not reached at 16K), anything at depth 1, the budget × depth interaction, or the papers' settings; a null result (most likely) means "no effect ≥ 20 points detected".
- Neither A nor B alone tests gap 1. A gap-1 test needs the recursion effect measured at ≥ 2 budget settings at both depths (A at the baseline budget plus the same budget change applied at depth 0 and depth 1), ideally at input lengths where the cut actually binds.

## 6. Files under `experiments/rlm-repro/` (was `rlm-repro/` until 2026-10-26; sizes as of 2026-10-22)
"Not regenerable" = produced by Kaggle runs or by hand; the Kaggle kernels may still serve the latest version's output, but older versions' outputs were not retrievable by version (`kernels pull …/4` returned 403).
| Path | Size | Purpose | Regenerable? |
|---|---|---|---|
| `LOG.md` | 108 KB | full lab log: plans, commands, results, corrections | no (authored) |
| `HANDOFF.md` | – | this file | no (authored) |
| `BACKUP_MANIFEST.txt` | ~48 KB | sha256 of all non-regenerable/authored files (section 10) | yes (re-run the command in its header) |
| `BACKUP_MANIFEST-2026-10-22.txt` | ~48 KB | the original 2026-10-22 manifest, byte-identical to the copy inside the archive (sha256 `7b1e0ae67ea07486`) | no (keep) |
| `local-env-lock.txt` | 2 KB | package list of the local `.venv` (`uv pip freeze`, rlms line replaced by the pinned git URL) | keep |
| `compare.py` | 12 KB | per-run metrics, summaries (all versions) | source |
| `kernel/run_rlm.py` | 53 KB | Kaggle runner. Current state (2026-10-27, sha256 `8b945c37c28f6035`; Step A ran with `fa666e03954c5f10`, the pilot with `cd8b66b67562a40e`): v4 plus the depth-1 prerequisites R5 (`Connection: close`), R6 (batches above 20 prompts split into chunks of ≤ 20), R8 (seeds on sub-calls, attempted / completed / failed sub-call counts, vLLM request logging) and the **R4 filter** (approved 2026-10-27), runtime patches only, `--unpatched` switch; option H support (arms P/L, 40-task set, resume; v5 ran with `d38636dc29bcf5e3`); revisions pinned and shard sha256 checked (**mismatch fatal**); `--no-score`; memory check after the worker; since 2026-10-27 the error type and text (≤ 200 characters, never the prompt) of every failed sub-call are recorded. Arm P' (`Pc`: P without the metadata sub-LLM sentence). Bootstrap set to **arm P'** (pre-registered 2026-10-27: depth 0, 40 tasks × seeds 1–4, 4 h cap), which ran as version 8; Step A ran as version 7; the pilot (version 6) is excluded from every analysis. See LOG.md "G3 and R4 rule frozen; depth-1 pilot prepared" | source |
| `outputs/v4/run_rlm_v4.py` | 34 KB | the v4 runner as pushed (sha256 `b3fc27182f04a9a5`), preserved before the 2026-10-26 changes | **no** (keep) |
| `kernel/kernel-metadata.json` | 4 KB | `bnnguynhu/rlm-feasibility` settings | source |
| `kernel/vllm-lock.txt`, `kernel/rlm-lock.txt` | 4 KB each | pinned dependency locks (embedded in the runners) | keep (the rlm lock was resolved without a date cut-off, so a re-resolve may differ) |
| `kernel/__pycache__/`, `__pycache__/` | 52 KB, 28 KB | Python bytecode caches | yes |
| `kernel_replay/replay_vllm_src.py` | 12 KB | replay kernel source template | source |
| `kernel_replay/replay_vllm.py` | 48 KB | the pushed replay kernel (sha256 `9385d7eb68fb56c6`) | yes (`tools/build_replay_kernel.py`), keep as pushed |
| `kernel_replay/replay_spec.json` | 288 KB | replay sequences built from v3 trajectories | yes (`tools/build_replay_spec.py outputs/v3 …`) |
| `kernel_replay/kernel-metadata.json` | 4 KB | `bnnguynhu/rlm-eventloop-replay` settings | source |
| `tools/*.py`, `tools/replay_sweep.sh` | ~61 KB | analysis, mock server, replay, spec/kernel builders, decision rule, OOLONG metadata, power analysis (`power_mde.py`), option H analysis (`h_analysis.py`, pre-registered, sha256 `16f84fc4b06f64e9`; `h_exploratory.py`), R4 filter tests (`test_r4_filter.py`), sub-call error tests (`test_subcall_errors.py`), Step A analysis (`stepa_analysis.py`, pre-registered; `stepa_exploratory.py`), P' analysis (`pclean_analysis.py`, pre-registered; `pclean_exploratory.py`) | source |
| `tools/oolong_val_meta.json` | 628 KB | metadata columns of the 1,300 OOLONG validation rows | yes (`tools/oolong_meta.py`, if the dataset is unchanged) |
| `tools/oolong_pick.json`, `tools/oolong_pick_v2.json`, `tools/oolong_pick_v5.json`, `tools/oolong_pick_pilot_d1.json` | 4 KB | chosen task ids (v1, v2–v4; option H: 40 tasks and 10 held out, seed 20261026; depth-1 pilot: 6 tasks, seed 20261027; ids only) | yes (seeded), keep |
| `outputs/v1/` | 224 MB | v1 Kaggle outputs: results, trajectories (needle trajectories 73 MB and 153 MB), logs, env, freezes; `run_rlm_v1.py` copy; derived `metrics.csv`, `digest.md` | **no** (derived files: yes) |
| `outputs/v2/`, `outputs/v3/` | 27 MB each | v2/v3 Kaggle outputs (+ `run_rlm_v2.py`, `run_rlm_v3.py` copies; derived `metrics.csv`) | **no** (derived: yes) |
| `outputs/v4/` | 94 MB | v4 Kaggle outputs (160 runs); derived `metrics.csv`, `summary.txt`, `decision.txt` | **no** (derived: yes) |
| `outputs/replay_v1/` | 4 MB | replay R1 outputs incl. `vllm.log` (per-request lines) and `replay_results.jsonl` | **no** |
| `outputs/v5/`, `outputs/v5_kernel.log` | 208 MB | v5 (option H) Kaggle outputs: `results.jsonl` (320 runs), trajectories, `vllm_qwen3-4b-instruct-2507.log` (per-request logging: prompt prefixes = dataset text), env, timings, freezes, logs; `results.jsonl`, trajectories and the vLLM log are git-ignored | **no** |
| `outputs/pilot_d1/`, `outputs/pilot_d1_kernel.log` | 26 MB | depth-1 pilot (excluded from every analysis) and memory check: `results.jsonl` (12 runs, no scores), trajectories, vLLM logs (main and `vllm_memcheck_*`), `memcheck.json`, `data_versions.json`, env, timings, freezes, logs; `results.jsonl`, trajectories and vLLM logs are git-ignored; in the 2026-10-27b archive | **no** |
| `outputs/stepA/`, `outputs/stepA_kernel.log` | 147 MB | Step A outputs: `results.jsonl` (160 runs), trajectories, vLLM log, `data_versions.json`, env, timings, freezes, logs; `results.jsonl`, trajectories and the vLLM log are git-ignored; in the 2026-10-27b archive | **no** |
| `outputs/pclean/`, `outputs/pclean_kernel.log` | 92 MB | arm P' outputs: `results.jsonl` (160 runs), trajectories, vLLM log, `data_versions.json`, env, timings, freezes, logs; `results.jsonl`, trajectories and the vLLM log are git-ignored; in the 2026-10-27c archive | **no** |
| `outputs/v*_kernel.log`, `outputs/replay_kernel.log`, `outputs/logs_last.txt` | 12–60 KB | Kaggle kernel logs | **no** |
| `outputs/*_live.log`, `outputs/status_*.txt` | ≤ 1 KB | polling leftovers (live logs empty, last status lines) | trivial |
| `outputs/gap3_failure_modes.txt` | 2 KB | gap-3 failure-mode counts | yes (`tools/gap3_failure_modes.py`) |
| `outputs/replay_sweep.txt` | 4 KB | local replay sensitivity sweep | yes, partly (random-latency settings are stochastic) |
| `../../third_party/rlm/` (was `rlm-repro/rlm/`) | 15 MB | upstream library clone at d04208a (git-ignored) | yes (clone + checkout) |
| `../../third_party/rlm-minimal/` (was `rlm-repro/rlm-minimal/`) | 1.7 MB | upstream rlm-minimal clone at 973f8d4 (git-ignored) | yes (clone + checkout) |
| `.venv/` | 392 MB | local Python environment (rebuilt here 2026-10-26; the old one remains in the git-ignored legacy folder `rlm-repro/.venv` at the repository root) | yes (section 5) |
Outside this folder: OOLONG shard and tokenizers (session scratch, re-downloadable); paper PDFs in `raw_papers/` at the repository root (git-ignored, re-downloadable from arXiv).

## 7. Credential scan (2026-10-22) [obs]
- Exact-match search of every file under `rlm-repro/` (including `.venv`, `rlm`, `rlm-minimal`, `LOG.md`, all outputs and logs) for the machine's Kaggle access token and the GitHub CLI token: **0 files**. The tokens were read from their stores and matched without being printed or written anywhere.
- Pattern search (Kaggle `KGAT_` tokens, legacy `kaggle.json` keys, `KAGGLE_KEY=`, `KAGGLE_API_TOKEN=`, `hf_…`, `sk-…`, `sk-ant-…`, GitHub `ghp_/gho_/ghs_/ghu_/ghr_…`, `github_pat_…`, AWS `AKIA…`, Google `AIza…`, Slack `xox…`, `Bearer …`, private-key headers): 0 hits in project files; the only private-key headers are inside third-party packages in `.venv` (4 parser strings in cryptography/google-auth, 1 published tornado test key).
- Identifiers that are not secrets: the Kaggle username `bnnguynhu` appears in 8 files (LOG.md, kernel metadata, status files). The account email and local home path appear nowhere.

## 8. Data in the outputs, license, and where to keep it
Verbatim OOLONG text, found with `tools/scan_dataset_text.py` against the shard on 2026-10-22 [obs]:
| File(s) | What it contains |
|---|---|
| `outputs/v1/trajectories/` (10 of 12 files: the OOLONG runs), `outputs/v2/trajectories/` (40/40), `outputs/v3/trajectories/` (40/40), `outputs/v4/trajectories/` (160/160) | the **complete context of each task** (~388 lines per file, because the library serializes the REPL's `context` variable into every logged step's `locals`), the task's question, model prints and sub-call prompts. Together they hold both full context windows used by the 20 tasks (776 distinct context lines). |
| `outputs/v1/digest.md` | 20 context lines, 21 single questions (printed REPL output and sub-call prompts), 12 gold answers (`gold=`) |
| `outputs/v1/results.jsonl`, `outputs/v1/metrics.csv` | gold answers for 10 OOLONG runs (+ 2 needle runs, whose "gold" is a generated number), model responses |
| `outputs/v2/results.jsonl`, `outputs/v2/metrics.csv`, `outputs/v3/results.jsonl`, `outputs/v3/metrics.csv` | gold answers for 40 runs each, model responses (`metrics.csv` keeps the first 120 characters) |
| `outputs/v4/results.jsonl`, `outputs/v4/metrics.csv` | gold answers for 160 runs each, model responses |
| `outputs/replay_v1/vllm.log` | 78 single questions inside logged request prompts (each prompt logged up to 80 characters) |
| `kernel_replay/replay_spec.json` | 417 single questions (the replayed sub-call prompts) |
| `kernel_replay/replay_vllm.py` | the same spec embedded zlib-compressed + base64 (not visible to a text search) |
| `tools/oolong_val_meta.json` | question, gold answer, type and length for all 1,300 validation rows (both trec_coarse and spam) |
No dataset text in: `LOG.md`, `HANDOFF.md`, `BACKUP_MANIFEST.txt`, kernel logs (`outputs/*_kernel.log`, `rlm-feasibility*.log`, `worker.log`), the v1–v4 vLLM logs (run with `--disable-log-requests`), `summary.txt`, `decision.txt`, `gap3_failure_modes.txt`, `replay_sweep.txt`, `replay_results.jsonl`, code and lock files. (Code files mention the word "gold" only as an identifier.) The v1 needle trajectories contain generated random text, not dataset text.
License [obs]: the dataset card of `oolongbench/oolong-synth` declares `license: mit` (card metadata and tag `license:mit`), added in the 2026-10-19 README commit `81d2f8d9349f6ff329d695f9be494051e9f05cb9`; the earlier card (`f0d59eaf0febf130664cfceb710436c8e3216b2b`) had no license field. The card does not state the licenses of the upstream sources (e.g. the TREC question-classification questions behind trec_coarse) [not verified].
Recommendation [hyp]:
- Keep the repository **private**: it would contain benchmark contexts and gold answers of a public benchmark's validation split (contamination risk if published), upstream source terms are unverified, and it names the Kaggle account. MIT allows redistribution with the copyright and permission notice, so a later public release is possible after adding the dataset's MIT notice and attribution (Oolong, arXiv 2511.02817) and checking the TREC source terms.
- Since 2026-10-26 every file in the table above is git-ignored (repository root `.gitignore`) and none is committed; see section 9.
- **Do not publish if the repo becomes public** (remove or redact first): every file in the table above — all `outputs/*/trajectories/`, `outputs/v1/digest.md`, `outputs/v1–v4/results.jsonl`, `outputs/v1–v4/metrics.csv`, `outputs/replay_v1/vllm.log`, `kernel_replay/replay_spec.json`, `kernel_replay/replay_vllm.py`, `tools/oolong_val_meta.json`. Publishable as-is: code, lock files, `LOG.md`, `HANDOFF.md`, `BACKUP_MANIFEST.txt`, summaries, decisions, timings/env/freeze files, kernel logs, `replay_results.jsonl`.
- Large outputs: keep all trajectories (≈ 370 MB, incl. the 73 MB and 153 MB needle files) **outside git** — the private archive (section 10) plus, if needed, a private Kaggle dataset or private release asset — with paths and sha256 in `BACKUP_MANIFEST.txt`. Git LFS is an alternative only for a private repo (GitHub LFS free quota 1 GB storage / 1 GB bandwidth per month [not verified for this account]).

## 9. Proposed commit (superseded 2026-10-26)
**Superseded:** the repository root `.gitignore` now excludes every file listed in section 8 (all files with verbatim OOLONG text), not only the trajectories and `vllm.log`, so none of them is committed even to the private repository (decision recorded in `docs/decision-log.md` at the repository root). Consequence: `kernel_replay/replay_vllm.py` (the kernel as pushed) and `kernel_replay/replay_spec.json` exist only on disk and in the archive (section 10). The original proposal is kept below for the record.

Original proposal (2026-10-22). Commit (private repo): `LOG.md`, `HANDOFF.md`, `BACKUP_MANIFEST.txt`, `compare.py`, `kernel/` (without `__pycache__`), `kernel_replay/`, `tools/` (without `oolong_val_meta.json`), and `outputs/` except `*/trajectories/` and `replay_v1/vllm.log`. The excluded files stay in the archive (section 10); `tools/oolong_val_meta.json` can also be regenerated with `tools/oolong_meta.py`. Files that contain dataset text but stay in the private repo (results, metrics, digest, replay spec/kernel) are listed in section 8 and must be removed before any public release.
Proposed `.gitignore`:
```
.venv/
rlm/
rlm-minimal/
__pycache__/
*.pyc
outputs/*_live.log
outputs/*/trajectories/
outputs/replay_v1/vllm.log
tools/oolong_val_meta.json
```
Draft one-line commit message: `Add RLM feasibility runs v1-v4, real-vLLM event-loop replay, analysis tools and logs`

## 10. Backup of non-regenerable files
**Status (corrected 2026-10-26):** the archive **was created**: `rlm-repro-backup-2026-10-22.tar.gz` (188,120,994 bytes, sha256 `948b04b02d48681510487700790f2a36478fc810025d16f66b3d08b3f325cede`, 2026-10-22 16:20 +07) sits at the repository root (git-ignored); an identical second copy (same sha256) is in the parent folder of the repository. It holds **343 entries = 342 manifest entries + `BACKUP_MANIFEST.txt`**, its file list equals the manifest's path list, and its `BACKUP_MANIFEST.txt` is byte-identical to `BACKUP_MANIFEST-2026-10-22.txt`. Verified 2026-10-26: `sha256sum -c` of the 2026-10-22 manifest gave 342 OK both before and after the restructure. The "(Not run: no archive was created.)" sentence at the end of this section is outdated and kept only as the original text.

**Second archive (2026-10-27) [obs]:** `rlm-repro-backup-2026-10-27.tar.gz` at the repository root (git-ignored), 241,567,440 bytes, sha256 `0ab9a74c47a83f8229a5698f82c1fc9b29dde2bbbc1a032531d533f030eae464`, created with the command below (run from `experiments/rlm-repro/`, written to `../../rlm-repro-backup-2026-10-27.tar.gz`). It holds **679 entries = 678 manifest entries + `BACKUP_MANIFEST.txt`**, including all v5 (option H) outputs; its file list equals the manifest's path list plus the manifest, and an extracted copy passed `sha256sum -c BACKUP_MANIFEST.txt` (678 OK). The archived manifest is the version current when the archive was made; LOG.md and HANDOFF.md were edited afterwards to record the archive, so their archived copies predate that note. The 2026-10-22 archive was not touched (sha256 unchanged). Only one copy of the new archive exists (this disk).

**Third archive (2026-10-27b) [obs]:** `rlm-repro-backup-2026-10-27b.tar.gz` at the repository root (git-ignored), 277,637,414 bytes, sha256 `efe2ff36a788b5b3485a81c53737a58566473e85c4c8c770005ca6344f7aff58`, same command pattern (run from `experiments/rlm-repro/`). **879 entries = 878 manifest entries + `BACKUP_MANIFEST.txt`**, including the depth-1 pilot and Step A outputs; its list equals the manifest's path list plus the manifest; an extracted copy passed `sha256sum -c` (878 OK). LOG.md and HANDOFF.md were edited afterwards to record it, so their archived copies predate this note. The 2026-10-22 and 2026-10-27 archives were not touched (sha256 unchanged). One copy only (this disk).

**Fourth archive (2026-10-27c) [obs]:** `rlm-repro-backup-2026-10-27c.tar.gz` at the repository root (git-ignored), 302,393,729 bytes, sha256 `1b7c00519d4eb82199fe4954762b24bd283d0ec83a9b18ffa715c47e2777c912`, same command pattern (run from `experiments/rlm-repro/`). **1,051 entries = 1,050 manifest entries + `BACKUP_MANIFEST.txt`**, including the arm P' outputs; its list equals the manifest's path list plus the manifest; an extracted copy passed `sha256sum -c` (1,050 OK). LOG.md and HANDOFF.md were edited afterwards to record it, so their archived copies predate this note. The 2026-10-22, 2026-10-27 and 2026-10-27b archives were not touched (sha256 unchanged). One copy only (this disk).

`BACKUP_MANIFEST.txt` lists sha256 for every authored or Kaggle-produced file (LOG.md, HANDOFF.md, compare.py, kernel/, kernel_replay/, tools/, all of outputs/; **342 files** on 2026-10-22, ≈ 392 MB; caches, `.venv`, upstream clones and the manifest itself excluded). Since 2026-10-26 it also lists `BACKUP_MANIFEST-2026-10-22.txt` and `local-env-lock.txt` (344 entries). Verify in place: `cd experiments/rlm-repro && sha256sum -c BACKUP_MANIFEST.txt`. Regenerate it (command in its header comments) after editing any listed file, e.g. LOG.md or HANDOFF.md. The archive matches the 2026-10-22 manifest: `sha256sum -c BACKUP_MANIFEST-2026-10-22.txt` inside an extracted copy.
Checked on 2026-10-22 without running tar [obs]: the manifest does not list itself; every line has the `sha256  path` format; no path contains whitespace, glob or shell characters, a leading `-`, or sha256sum's escape backslash; no duplicates; every path exists; the manifest's path list equals the `find` list it was built from; and the earlier `$(…)` command would expand to exactly 342 paths. That command therefore works today, but it would break on a future file name with spaces or glob characters. Safer form (GNU tar 1.35; `--verbatim-files-from` stops names starting with `-` being read as options):
```
cd rlm-repro && tar -czf ../rlm-repro-backup-2026-10-22.tar.gz --verbatim-files-from -T <(printf '%s\n' BACKUP_MANIFEST.txt; grep -v '^#' BACKUP_MANIFEST.txt | cut -c67-)
```
Run it from the folder that contains `rlm-repro/`; the archive is written next to `rlm-repro/`, outside the repo. (Since 2026-10-26 the folder is `experiments/rlm-repro/`. A new archive needs a new date in its name and must not overwrite the 2026-10-22 archive.) Expected `tar -tzf ../rlm-repro-backup-2026-10-22.tar.gz | wc -l` (still from inside `rlm-repro/`) → **343** (342 manifest entries + `BACKUP_MANIFEST.txt`; only files are listed, no directory entries, because only file paths are passed). After extracting elsewhere: `sha256sum -c BACKUP_MANIFEST.txt` inside the extracted `rlm-repro` copy. (Not run: no archive was created.)
