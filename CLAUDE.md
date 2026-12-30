# Conventions for agents working in this repository

Read first, in this order: `README.md`, `docs/additional-information.md`, `docs/research-gap.md`, `experiments/rlm-repro/HANDOFF.md`, `experiments/rlm-repro/LOG.md`, `paper_review/*.md`. If two files contradict each other, report it; do not choose silently.

## Hard rules
1. **Never move, rename, edit or delete `rlm-repro-backup-2026-10-22.tar.gz`** (or its copy in the parent folder). Do not delete anything without the project lead's explicit approval.
2. **Backups.** `experiments/rlm-repro/BACKUP_MANIFEST.txt` holds sha256 for every non-regenerable experiment file, with paths relative to `experiments/rlm-repro/`. Verify with `cd experiments/rlm-repro && sha256sum -c BACKUP_MANIFEST.txt`. After editing any listed file (e.g. LOG.md, HANDOFF.md), regenerate it with the command in its header. Never edit `BACKUP_MANIFEST-2026-10-22.txt`.
3. **Upstream code.** `third_party/rlm` and `third_party/rlm-minimal` are clones pinned to d04208a and 973f8d4. Do not edit them; they are git-ignored; re-clone per `README.md`. Changes to library behaviour go into the runner as runtime patches (as in v4), never into the library.
4. **Privacy and remote.** The repository is public (made public by the project lead, 2026-12-31). Its only remote is the GitHub repository created by the project lead (decision of 2026-11-05, `docs/decision-log.md`); never add another remote. Push only the branch `main`, and only when the project lead asks for that push. Before every push, run the pre-push check of `docs/data-and-privacy.md` ("Pre-push check") over every commit the push would send (`origin/main..main`; on the first push, all commits); any hit blocks the push. Never make the repository public without first revisiting `docs/data-and-privacy.md`, including its list "Before any public release", and `docs/decision-log.md` (decision of 2026-10-26: files with dataset text are not committed, so `kernel_replay/replay_vllm.py` and `replay_spec.json` exist only on disk and in the archive). Never stage files with verbatim OOLONG text (`docs/data-and-privacy.md`; all ignored in `.gitignore`), anything under `outputs/*/trajectories/`, PDFs, parquet files or archives. No credentials, tokens, home paths or e-mail addresses in any committed file; the Kaggle username `bnnguynhu` is allowed. The Kaggle token stays in `~/.kaggle/access_token`; never print, copy or commit it.
5. **No dataset content in documents:** results and docs hold aggregates only, never dataset text, gold answers, model responses or prompts from the dataset.
6. **Kaggle.** No push without the project lead's approval for that push. Estimate GPU-hours before asking; the quota is 30 GPU-h per week.
7. **Moves.** Use `git mv` for tracked files. Do not move a `.venv` (absolute paths); rebuild it from `experiments/rlm-repro/local-env-lock.txt`. After any move, update the references (HANDOFF.md commands, relative paths in `compare.py` and `tools/`, the manifest) and append a dated note to LOG.md.
8. **Commits.** Commit only when asked. Commit messages: one short line (under about 60 characters), no author or attribution text: no `Co-Authored-By` trailer, no "Generated with …" line. Do not change the commit author or rewrite existing commits.
9. **Legacy folder.** `rlm-repro/` at the repository root contains only an old `.venv` (with absolute paths) and caches left by the 2026-10-26 restructure. Agents must not use it (the working environment is `experiments/rlm-repro/.venv`) and must not delete it; only the project lead may remove it.
10. **Unreliable depth-1 results.** The depth-1 results of v2 and v3 are unreliable (batching bug; v2 also a 300 s sub-call timeout). Never present them, or any depth-1 − depth-0 difference built on them, as evidence for or against recursion.

## Reliability statements (repeat them wherever the numbers appear)
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). Never present them as evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) (`docs/reading-list.md`). Do not claim novelty.

## Numbers and labels
- Copy numbers from `LOG.md`, `HANDOFF.md` and `outputs/*/metrics.csv`. If a number is recomputed, cross-check it with LOG.md and report any mismatch. Never invent numbers, links or file contents.
- Label statements: **[Src]** (with file and line or section), **[Syn]**, **[Hyp]**, **[OQ]**, **[Unv]**.
- LOG.md is a historical record: keep past entries verbatim and append dated corrections. HANDOFF.md is updated in place.
- Gap numbering: Gap 1 = C1, Gap 2 = C4, Gap 3 = C7 (`docs/research-gap.md` §4).

## Writing
English, clean Markdown, document voice (no "I", "you"). Relative links between files; check them before committing.
