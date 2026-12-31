# Data and privacy

**As of 2026-10-26; remote rules updated 2026-11-05.** Based on `HANDOFF.md` §7–8 ([HANDOFF.md](../experiments/rlm-repro/HANDOFF.md)) and the decisions of 2026-10-26 ([decision-log.md](decision-log.md)). Labels: [Src] source with locator, [Hyp] hypothesis, [Unv] unverified.

## Rules
1. **The repository is public** (made public by the project lead, 2026-12-31). Its only remote is the GitHub repository created by the project lead (decision of 2026-11-05, [decision-log.md](decision-log.md)). Only `main` is pushed, only when the project lead asks for that push, and only after the pre-push check below; no other remote is added. The remote holds committed files only, so rules 2–6 apply to it unchanged. The repository must not be made public without revisiting this file (including "Before any public release" below) and the decision of 2026-10-26 on files with dataset text.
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
- **Backup archives on the local machine (since 2026-11-16):** two `rlm-repro-backup-<date>.tar.gz` at the repository root (git-ignored): 2026-10-22 (343 entries; kept by rule 1, with an identical copy in the parent folder) and 2026-11-15 (3,138 entries = 3,137 manifest entries + the manifest; an identical copy is in the parent folder). The ten archives of 2026-10-27 to 2026-11-05b were deleted on 2026-11-16 with the project lead's approval, because the 2026-11-15 archive covers them. Sizes, entry counts and sha256: `HANDOFF.md` §10. [Src] `HANDOFF.md` §10
- **Off-site copy:** on an external drive kept by the project lead. [Src] project lead (2026-11-05); which archives it holds is not recorded here [Unv].
- **Git bundles:** none since 2026-11-16 (all deleted with the project lead's approval; they held committed history only, which is on the private remote and in the local `.git`). [Src] `HANDOFF.md` §10
- **The GitHub remote** (public since 2026-12-31) holds committed files only; none of the files in the table above. [Src] rule 1
- The files themselves under `experiments/rlm-repro/` on the local disk.
- Older Kaggle kernel versions' outputs could not be re-downloaded by version (`kaggle kernels pull …/4` returned 403). [Src] `HANDOFF.md` §6

## Pre-push check (before every push)
Run over **every commit the push would send**: `git rev-list origin/main..main` (on the first push, `git rev-list main`). Check every version of every file changed in those commits, not only the tip, and the commit messages:
1. **Dataset text**, with the criteria of `experiments/rlm-repro/tools/scan_dataset_text.py` (full context lines of at least 40 characters, instance texts of at least 20 characters, the first 80 characters of task questions, `"gold"` / `gold=` fields that carry a value) against all local OOLONG shards.
2. **Personal data and secrets:** absolute home-directory paths and the local user name, e-mail addresses, the token patterns of `HANDOFF.md` §7, and an exact match of the machine's Kaggle token (read from its store, never printed).
3. **Size:** no file over 50 MB.
4. **File types and paths:** no `*.pdf`, `*.parquet`, archives (`*.tar.gz`, `*.tgz`, `*.tar`, `*.zip`), `*.bundle`, nothing under `trajectories/`, no `results.jsonl`, `metrics.csv`, `digest.md`, `replay_spec.json`, `replay_vllm.py` or `oolong_val_meta.json`.
5. **Remote and ref:** `git remote -v` shows only the project's GitHub repository; only `main` is pushed.
Hits are reported as commit, path and type, never with the matched value; **any hit blocks the push**. **Tooling:** `experiments/rlm-repro/tools/prepush_check.py` (read-only, no network; tests in `experiments/rlm-repro/tools/test_prepush_check.py`). From the repository root: `experiments/rlm-repro/.venv/bin/python -I -B experiments/rlm-repro/tools/prepush_check.py --shards '<folder with the local OOLONG shards>/*.parquet'`, where the folder holds the **19** local, sha256-checked shards of every task set so far (since 2026-11-06; the check prints the number of shards read, which must be 19): validation 00001, 00003, 00006, 00007 and test 00001, 00003, 00004, 00005, 00008, 00009, 00011, 00016, 00017, 00020, 00021, 00022, 00024, 00028, 00029 (`-of-00009` / `-of-00041`), that is the 13 scanned before 2026-11-06 plus the 6 shards at 131,072 tokens of the 131K prompt-effect experiment (test 00004, 00005, 00009, 00017, 00021, 00022) (default range `origin/main..main`, or every commit of `main` before the first push; positive control `experiments/rlm-repro/outputs/v5/results.jsonl`, a git-ignored file with dataset text). Exit 0 = PASS, 1 = a blocking finding, 2 = error (no shard found, no commit or no blob read, positive control missing, not ignored or not flagged); **only PASS allows a push**. A token assignment with an obvious placeholder value is reported as NOTE and does not block (the known one: `kaggle-cli/KAGGLE_GPU_GUIDE.md`, written by the project author; removed from `HEAD` on 2026-12-31 (author keeps a copy elsewhere); remains in history). The Kaggle token is read into memory only and never printed, logged or written.

## Before any public release
Items to review, from the read-only audit of 2026-11-05 (counts of tracked files as of that date). The repository was made public on 2026-12-31; the status of each item after the safety scan of that date is given in brackets.
1. `paper_review/ABS-RLM.md`: review of a paywalled book chapter (Springer, IFIP AICT 793) that reproduces the numbers of its Tables 1–5 and short quotes; the other reviews in `paper_review/` also quote their papers. **[Done 2026-12-31 for ABS-RLM.md:** rewritten as a short note in our own words, with no table, no per-table numbers and no quote; full citation with DOI kept. The other reviews were not re-checked (open).**]**
2. `docs/reading-list.md`: the notes on abstracts copied from Google Scholar by the project lead (4 places); confirm that no abstract text is reproduced. **[Done 2026-12-31:** checked; no abstract text is reproduced (the quoted strings are titles only), so nothing was replaced.**]**
3. `kaggle-cli/KAGGLE_GPU_GUIDE.md`: source and license not recorded. **[Done 2026-12-31:** written by the project author; removed from HEAD on 2026-12-31 (author keeps a copy elsewhere); remains in history.**]**
4. The Kaggle username `bnnguynhu` (25 files) and the kernel slugs. **[Kept:** allowed by `CLAUDE.md` rule 4; 93 files on 2026-12-31.**]**
5. Notes on the mentor, the mentor's reviews and the reports ("mentor" in 22 files, "Report 0…" in 5), and references to the project lead's literature vault (15 files). **[Done 2026-12-31:** no proper name of the supervisor occurs; the passages that rendered the supervisor's private replies were replaced by one-sentence summaries ("supervisor feedback (YYYY-MM-DD): …") in `decision-log.md`, `gap1-go-stop-rules.md`, `gap1-next-steps-draft.md` and `experiments/rlm-repro/HANDOFF.md`, and, by a one-time exception to the append-only rule approved by the project lead, by a fixed redaction string in 11 places of `LOG.md`; every decision and date is kept in `decision-log.md`. Earlier versions remain in git history. Vault references are kept.**]**
6. The author e-mail address in the metadata of every commit (it appears in no file). History is not rewritten (`CLAUDE.md` rule 8); later commits can use a no-reply address. **[Checked 2026-12-31:** all 295 commits of `main` carry the author and committer address `@localhost.invalid`; no personal address appears in the metadata.**]**
7. Dataset license: add the MIT notice and attribution of Oolong (arXiv:2511.02817) and check the TREC source terms (License above); every file in the table above stays excluded. **[Partly done 2026-12-31:** [NOTICE](../NOTICE) and the README's Data section give the attribution and licenses of OOLONG, LongBench v2 and RULER; the copyright holder and year of Oolong's MIT license and the TREC terms of use were not verified [Unv] (open); the files in the table above stay excluded.**]**

## Safety scan of 2026-12-31 (after the repository was made public)
- **Scope:** the pre-push check (`tools/prepush_check.py`) over every commit of `main` (range `main`, 295 commits, 2,088 blobs), and the tree of `HEAD`.
- **Result:** one blocking finding and one note; the `HEAD` tree is clean apart from the note.
  - **Finding:** "gold field with a value" in `experiments/rlm-repro/tools/test_ads_sim.py`, introduced in commit `6978423` (2026-11-30), three places. This is the incident recorded in `experiments/rlm-repro/LOG.md` on 2026-11-30 (the commit reached the remote because the check and the push were joined by ";").
  - **Check (2026-12-31):** the three values were compared with the 566 distinct answers of the 19 local OOLONG shards, printing booleans only. None equals an OOLONG answer. One is a generic comparison phrase of OOLONG's answer format; the other two are one or two characters long. They are synthetic values written for the test, as recorded on 2026-11-30.
  - **Fixed:** commit `6714bcf` (2026-11-30) derives the synthetic answers at run time; the file in `HEAD` has no match.
  - **Decision (project lead, 2026-12-31):** commit `6978423` is kept; git history is not rewritten and nothing is force-pushed.
  - **Note:** `kaggle-cli/KAGGLE_GPU_GUIDE.md` (since `6b3e5fc`) has a `KAGGLE_KEY` assignment with an obvious placeholder value; it does not block.
- **Limit:** the dataset-text detector compares with the OOLONG shards only; CodeQA (LongBench v2) and RULER text are not compared.

## Checks before every commit
1. `git status` / `git diff --cached --name-only`: no path from the table above, nothing under `outputs/*/trajectories/`, no `*.pdf`, `*.parquet` or `*.tar.gz`.
2. Credential scan: exact match of the machine's real Kaggle and GitHub tokens (read from their stores, never printed) plus the pattern list of `HANDOFF.md` §7.
3. Absolute home-directory paths and e-mail addresses: none in staged files.
4. `tools/scan_dataset_text.py` (against the OOLONG shard) over the staged files: no context lines, questions or gold fields.
