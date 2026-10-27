# Data and privacy

**As of 2026-10-26.** Based on `HANDOFF.md` §7–8 ([HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)) and the decisions of 2026-10-26 ([decision-log.md](decision-log.md)). Labels: [Src] source with locator, [Hyp] hypothesis, [Unv] unverified.

## Rules
1. **The repository stays private** and has **no remote**. It must not get a remote or be made public without revisiting this file and the decision of 2026-10-26 on files with dataset text.
2. **Files with verbatim OOLONG text are never committed** (table below). They are listed in the root `.gitignore`.
3. **Large outputs** (`experiments/rlm-repro/outputs/*/trajectories/`, about 370 MB) stay out of git. They are kept on disk, in the backup archive, and listed with sha256 in `experiments/rlm-repro/BACKUP_MANIFEST.txt`.
4. **Third-party material** is not committed: the PDFs in `raw_papers/` (listed in [raw_papers/README.md](../raw_papers/README.md)), `kaggle-cli/README.md` (a copy of Kaggle's CLI documentation), and the upstream clones in `third_party/`.
5. **No credentials, tokens, home paths or e-mail addresses** in any committed file. The Kaggle username `bnnguynhu` is allowed. The Kaggle API token lives in `~/.kaggle/access_token` on the local machine only and is never copied, printed or committed. The kernels need no secrets (public model, local vLLM server, placeholder API key). [Src] `HANDOFF.md` §4; `LOG.md:726-729`
6. **No dataset content in documents:** `results/` and `docs/` hold aggregates only, never dataset text, gold answers, model responses or prompts from the dataset.

## Files with verbatim OOLONG text (never committed) [Src] `HANDOFF.md` §8
Found with `tools/scan_dataset_text.py` against the shard on 2026-10-22. Paths relative to `experiments/rlm-repro/`.

| File(s) | Contents |
|---|---|
| `outputs/v1/trajectories/` (10 of 12 files: the OOLONG runs), `outputs/v2/trajectories/` (40/40), `outputs/v3/trajectories/` (40/40), `outputs/v4/trajectories/` (160/160) | the complete context of each task (the library serialises the REPL's `context` variable into every logged step), the question, model prints and sub-call prompts |
| `outputs/v1/digest.md` | context lines, single questions, gold answers |
| `outputs/v1/results.jsonl`, `outputs/v1/metrics.csv` | gold answers and model responses |
| `outputs/v2/`, `outputs/v3/` and `outputs/v4/` `results.jsonl` and `metrics.csv` | gold answers and model responses (`metrics.csv` keeps the first 120 characters) |
| `outputs/replay_v1/vllm.log` | 78 single questions inside logged request prompts |
| `kernel_replay/replay_spec.json` | 417 single questions (replayed sub-call prompts) |
| `kernel_replay/replay_vllm.py` | the same spec embedded zlib-compressed and base64-encoded (invisible to a text search) |
| `tools/oolong_val_meta.json` | question, gold answer, type and length for all 1,300 validation rows |

**Consequence:** `kernel_replay/replay_vllm.py` (the replay kernel exactly as pushed to Kaggle) and `replay_spec.json` exist only on disk and in the archive. `replay_spec.json` and `oolong_val_meta.json` can be regenerated (`tools/build_replay_spec.py`, `tools/oolong_meta.py`); the derived `metrics.csv` files can be regenerated with `compare.py` from the trajectories and the shard. [Src] `HANDOFF.md` §6

**No dataset text** in: `LOG.md`, `HANDOFF.md`, `BACKUP_MANIFEST.txt`, kernel logs, the v1–v4 vLLM logs (run with `--disable-log-requests`), `summary.txt`, `decision.txt`, `gap3_failure_modes.txt`, `replay_sweep.txt`, `replay_results.jsonl`, code and lock files. The v1 needle trajectories hold generated random text. [Src] `HANDOFF.md` §8 (rescanned before each commit, see below)

## License [Src] `HANDOFF.md` §8
- The dataset card of `oolongbench/oolong-synth` declares `license: mit`, added in the README-only commit `81d2f8d9349f6ff329d695f9be494051e9f05cb9` (2026-10-19); the earlier revision `f0d59eaf…` had no license field.
- The card does not state the licenses of the upstream sources (for example the TREC question-classification questions behind trec_coarse). [Unv]
- A later public release is possible only after adding the dataset's MIT notice and attribution (Oolong, arXiv:2511.02817), checking the TREC source terms, and removing every file in the table above. [Hyp] recommendation in `HANDOFF.md` §8

## Where the excluded data lives
- `rlm-repro-backup-2026-10-22.tar.gz` at the repository root (git-ignored; 343 entries = 342 manifest entries + the manifest), plus an identical copy in the parent folder. [Src] `HANDOFF.md` §10
- `rlm-repro-backup-2026-10-27.tar.gz` at the repository root (git-ignored; 679 entries incl. the v5 outputs; one copy only). [Src] `HANDOFF.md` §10
- `rlm-repro-backup-2026-10-27b.tar.gz` at the repository root (git-ignored; 879 entries incl. the depth-1 pilot and Step A outputs; one copy only). [Src] `HANDOFF.md` §10
- The files themselves under `experiments/rlm-repro/` on the local disk.
- Older Kaggle kernel versions' outputs could not be re-downloaded by version (`kaggle kernels pull …/4` returned 403). [Src] `HANDOFF.md` §6

## Checks before every commit
1. `git status` / `git diff --cached --name-only`: no path from the table above, nothing under `outputs/*/trajectories/`, no `*.pdf`, `*.parquet` or `*.tar.gz`.
2. Credential scan: exact match of the machine's real Kaggle and GitHub tokens (read from their stores, never printed) plus the pattern list of `HANDOFF.md` §7.
3. Absolute home-directory paths and e-mail addresses: none in staged files.
4. `tools/scan_dataset_text.py` (against the OOLONG shard) over the staged files: no context lines, questions or gold fields.
