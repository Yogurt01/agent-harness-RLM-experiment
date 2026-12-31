# Recursive Language Models with a small root: a reproduction and findings

This repository reproduces Recursive Language Models (RLM; Zhang, Kraska and Khattab, [arXiv:2512.24601](https://arxiv.org/abs/2512.24601)) with a small open model, `Qwen/Qwen3-4B-Instruct-2507` at revision `cdbee75f17c01a7cc42f958dc650907174af0554`, used as both the root and the sub-model.
It also holds a findings paper in progress. The paper asks why a small root does not split work well in a general RLM harness, and whether general harness changes help at a matched compute budget.
No novelty is claimed.

## Status (2026-12-31)
- A findings paper is in progress, targeting AITI 2027 ([paper/](paper/main.tex)).
- The confirmatory experiment on prompt sensitivity (PS) ended NOT CONFIRMED (registration [docs/ps.md](docs/ps.md); result [results/ps.md](results/ps.md)).
- Method development has stopped. Only confirmatory or robustness runs follow ([docs/decision-log.md](docs/decision-log.md), 2026-12-28).

## Key findings (registered tests)
All tests are exact two-sided paired sign-flip tests with the task as the unit. Differences are in points. A test that does not reject means that no effect of at least the minimum detectable effect (MDE) was detected. It does not mean that there is no effect.

| Experiment | Contrast (benchmark) | Difference | p | Label | Result file |
|---|---|---|---|---|---|
| Prompt at depth 0 | library prompt − paper prompt (OOLONG 16K, fully correct) | +16.9 | 0.000328 | detected | [v5-option-h.md](results/v5-option-h.md) |
| Recursion | depth 1 − depth 0, same prompt (OOLONG 16K, fully correct) | −3.8 | 0.373 | not detected | [stepA-depth1.md](results/stepA-depth1.md) |
| Paper-style prompt (B2) | B2 − B1′ (OOLONG 16K) | −14.965 | 0.0085 | CONFIRMED (B2 worse) | [b1r-rerun.md](results/b1r-rerun.md) |
| Coverage gate (CF) | CF − B2 (OOLONG 16K) | +3.083 | 0.2147 (Holm) | STOP | [coverage-gate.md](results/coverage-gate.md) |
| Structured sub-call replies (SO) | SO − B1′ (OOLONG 16K) | −0.161 | 0.9794 | STOP | [structured-output.md](results/structured-output.md) |
| Missing-information plan (MI) | MI − B1′ (OOLONG 16K, ceiling score) | −2.007 | 0.7154 | STOP | [mi.md](results/mi.md) |
| Planner + harness executor (HA) | HA − depth 1 (OOLONG 16K, comparison tasks, fully correct) | +26.04 | 0.041624 (Holm 0.047134) | GO, task-specific | [planner-harness-executor.md](results/planner-harness-executor.md) |
| HA at 131K | HA − depth 1 (OOLONG 131K, comparison tasks) | +12.80 | 0.227936 (Holm 0.350552) | STOP, task-specific | [planner-harness-executor-131k.md](results/planner-harness-executor-131k.md) |
| HA on new datasets | HA − depth 1 (agnews, yahoo, spam at 16K, 69 tasks) | +45.36 | < 0.0000005 | GO, task-specific | [generalization-16k.md](results/generalization-16k.md) |
| Label definitions (DEF) | HA with definitions − HA (OOLONG 131K) | +18.2 | 0.003906 (Holm 0.004105) | GO, task-specific | [def-labels-k131.md](results/def-labels-k131.md) |
| Prompt sensitivity (PS) | NEU-A − B1′, share of runs without a completed sub-call (imdb, metaphors, multinli at 16K, 40 new tasks; a share, not points) | −0.0125 | 1.0 | NOT CONFIRMED | [ps.md](results/ps.md) |

Notes:
- B1′ is the library prompt in the newer runner. B2 is the paper's prompt with answer submission adapted to the library.
- CF, SO and MI are general changes: they work on any task. HA and DEF are task-specific: the harness counts, or supplies label definitions, for label-aggregation tasks.
- The MDE is about 13 points at 40 tasks × 4 seeds ([power-mde-16k.md](results/power-mde-16k.md)) and about 16.1 points for MI ([mi.md](results/mi.md)).
- Every experiment, with its label, is listed in [docs/experiment-matrix.md](docs/experiment-matrix.md).

### Exploratory findings (post hoc; not tests)
These analyses were planned after the results above were known. They decide nothing. Source: [results/why-stop.md](results/why-stop.md).
- **Small effects.** Every general-harness contrast lies within ±3.9 points, below half of its MDE (6.3 to 18.8 points).
- **Sensitivity to added prompt text.** On S1, every prompt change, including a neutral text, flipped the root's delegation in 73 to 83 of 160 paired runs, mostly away from delegation. Under the same prompt, 0 of 160 pairs flipped. The registered PS test on 40 new tasks of three other OOLONG datasets did not confirm that the neutral text lowers delegation (share of runs without a completed sub-call 0.825 against 0.8375 for B1′; p = 1.0; [results/ps.md](results/ps.md)). Delegation is sensitive to prompt text, but the direction of the change was not stable across texts and datasets. No claim is made that added text lowers delegation.
- **Room left.** Making every non-delegating run delegate, at the best seed's quality, adds about 4.0 points. Gold sub-call replies add 12.5 fully correct points. Runs that read at least 90% of the context scored 5.5 points lower within the same tasks.

### Reliability notes
- Depth-1 results of v2 and v3 are unreliable (a batching bug; v2 also had a 300 s sub-call timeout). They are not evidence for or against recursion.
- v1 has only 5 OOLONG tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits are "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 ([docs/research-gap.md](docs/research-gap.md)) is a hypothesis. Novelty is not claimed.

## Method discipline
- Each experiment is registered in a commit before its runs. The registration fixes the arms, the single test, the decision rule, and the INVALID and INCOMPLETE rules.
- Approval is a separate commit, recorded in [docs/decision-log.md](docs/decision-log.md).
- The analysis script is committed with its run switch off and is run once.
- Before any score is read, the runner hash, row counts, status and preflight checks are verified.
- Labels:
  - GO or CONFIRMED needs every registered condition.
  - STOP or NOT CONFIRMED is given otherwise.
  - INVALID is given when a validity rule fails, such as determinism or an error rate.
  - INCOMPLETE is given when runs are missing.
- Deviations are recorded with their reason.
- Analyses planned after a result are labelled exploratory.
- Every idea, run or not, is listed in [docs/experiment-ledger.md](docs/experiment-ledger.md). The matrix of benchmarks and interventions is [docs/experiment-matrix.md](docs/experiment-matrix.md).

## Repository layout
| Path | Role |
|---|---|
| [docs/](docs/) | registrations, designs, the decision log, the experiment ledger and matrix, data and privacy rules |
| [results/](results/README.md) | one file per experiment: aggregate results, checks and limits |
| [experiments/rlm-repro/](experiments/rlm-repro/HANDOFF.md) | the experiment: `LOG.md` (lab log), `HANDOFF.md` (resume guide), `kernel/` (Kaggle runner), `BACKUP_MANIFEST.txt`, `local-env-lock.txt` |
| [experiments/rlm-repro/tools/](experiments/rlm-repro/tools/) | builders, tests and analysis scripts for every registered experiment |
| [paper/](paper/main.tex) | LaTeX source of the findings paper |
| [paper_review/](paper_review/README.md) | reviews of related papers |
| `third_party/` | not in the repository: clones of the RLM library at pinned commits (see below) |

Run outputs, trajectories and files with dataset text are not in the repository ([docs/data-and-privacy.md](docs/data-and-privacy.md)).

## Reproducing
Environment used:
- Kaggle notebooks with 2 × NVIDIA T4 GPUs (tensor parallelism 2), fp16, 32,768-token window.
- vLLM 0.8.5.post1.
- The RLM library [alexzhang13/rlm](https://github.com/alexzhang13/rlm) at commit `d04208afbad29ca675ab13478c40ee8bebc84bfe`, unmodified. Changes are runtime patches in the runner.
- Model `Qwen/Qwen3-4B-Instruct-2507`, revision `cdbee75f17c01a7cc42f958dc650907174af0554`.
- Locally: Python 3.12 and `uv`.

A Kaggle account with GPU quota is required. Kaggle gives about 30 GPU-hours per week. One PS kernel is estimated at 4.1 to 8.3 GPU-hours ([docs/ps.md](docs/ps.md)).

Set up the local environment from the repository root:
```bash
git clone https://github.com/alexzhang13/rlm third_party/rlm
git -C third_party/rlm checkout d04208afbad29ca675ab13478c40ee8bebc84bfe
cd experiments/rlm-repro
uv venv .venv --python 3.12
grep -v -e '^rlms' -e '^#' local-env-lock.txt > /tmp/constraints.txt
VIRTUAL_ENV=$PWD/.venv uv pip install -r /tmp/constraints.txt ../../third_party/rlm
```

Test and build a kernel, using PS as the example (from `experiments/rlm-repro/`):
```bash
env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_ps.py
env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ps_build.py --kernel ps-a --out ../../../kaggle-push/rlm-ps-a
```
- `test_ps.py` expects two folders next to the repository folder: `rlm-cache/shards19/data/` with the OOLONG parquet shards, and `analysis-raw/qwen3-tokenizer/tokenizer.json`.
- `ps_build.py` prints the sha256 of the built `run_rlm.py`. It writes the folder only if the sha256 equals the registered value.
- The kernel downloads the model and the data itself. No Kaggle dataset is attached.

To run the kernel on your own account, set `id` in `kernel-metadata.json` to your Kaggle username, then push:
```bash
kaggle kernels push -p ../../../kaggle-push/rlm-ps-a --accelerator NvidiaTeslaT4 --timeout 40000
```
Keep the Kaggle token in the CLI's own credential store, never in the repository.

More detail: [experiments/rlm-repro/HANDOFF.md](experiments/rlm-repro/HANDOFF.md) §4–§5.

## Data
The repository contains no dataset files and no dataset text. Results hold aggregates only.

| Benchmark | Source | Notes |
|---|---|---|
| OOLONG (S1 and PS) | Hugging Face `oolongbench/oolong-synth`, revision `81d2f8d9349f6ff329d695f9be494051e9f05cb9` | MIT license on the dataset card. The licenses of the upstream sources are not stated there. |
| CodeQA | Hugging Face `zai-org/LongBench-v2` (= `THUDM/LongBench-v2`), revision `2b48e494f2c7a2f0af81aae178e05c7e1dde0fe9`, code-repository tasks | Apache-2.0 |
| S-NIAH | `niah_single_1`, generated with [NVIDIA/RULER](https://github.com/NVIDIA/RULER) at commit `db43f92ff634bbce1c33d1fb15858aec4bba509a` | Apache-2.0 |

Sources: [docs/data-and-privacy.md](docs/data-and-privacy.md), [docs/benchmark-feasibility.md](docs/benchmark-feasibility.md) and [docs/codeqa-d1.md](docs/codeqa-d1.md).

Users must follow the license and terms of each dataset and of its upstream sources.

Attribution and licenses are collected in [NOTICE](NOTICE):
- OOLONG is used under the MIT license declared on its dataset card (Bertsch et al., arXiv:2511.02817).
- trec_coarse comes from the TREC question-classification data, which has its own terms of use. These terms were not checked for this project; check them before use.
- LongBench v2 and RULER are used under the Apache License 2.0.

## References
- Zhang, Kraska, Khattab. Recursive Language Models. arXiv:2512.24601, 2025.
- A. Bertsch, A. Pratapa, T. Mitamura, G. Neubig, M. R. Gormley. Oolong: Evaluating Long Context Reasoning and Aggregation Capabilities. COLM 2026. arXiv:2511.02817.
- Y. Bai et al. LongBench v2: Towards Deeper Understanding and Reasoning on Realistic Long-Context Multitasks. ACL 2025. arXiv:2412.15204.
- Hsieh et al. RULER: What's the Real Context Size of Your Long-Context Language Models? COLM 2024. arXiv:2404.06654.
- Qwen Team. Qwen3 Technical Report. arXiv:2505.09388, 2025.
- W. Kwon et al. Efficient Memory Management for Large Language Model Serving with PagedAttention (vLLM). SOSP 2023.
- H. Joshi, P. Shethia, J. Dao, M. S. Lam. SLIDERS: Evidence Synthesis with Autonomous Database Reconciliation for Systematic Reviews. NeurIPS 2026. arXiv:2604.22294.
- E. Lumer, S. Sen, K. Paul, V. K. Subbiah. Recursive Agent Harnesses. arXiv:2606.13643, 2026.
- Tripathi. Async Budgeted Sandbox Runtime for Recursive Language Models: Improving Reliability, Cost Stability, and Safety (ABS-RLM). AIAI 2026, IFIP AICT 793.

The full list, with the other related work, is in [paper/refs.bib](paper/refs.bib).

## License
[TBD by project lead]

## Contact
GitHub: [Yogurt01](https://github.com/Yogurt01)
