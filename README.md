# RLM reproduction and the depth-0 read budget

This private research repository reproduces **Recursive Language Models** (RLM; Zhang, Kraska, Khattab, arXiv:2512.24601) on small open models and looks for ways to improve it. Twelve related papers were reviewed ([paper_review/](paper_review/README.md)). A research-gap analysis ([docs/research-gap.md](docs/research-gap.md)) selected **Gap 1**, a hypothesis: the root model's per-turn read budget at depth 0 (stdout truncation, iteration cap, prompt) may change the measured recursion effect (depth 1 − depth 0) and explain part of the disagreement between RLM and SRLM (Alizadeh et al., arXiv:2603.15653). **Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](docs/reading-list.md)).**

## Status (2026-11-18)
All planned experiments are finished and recorded: Phase 1 at 16K and 131K (Qwen3-4B), the read budget × depth experiment at 128K (versions 19–21; exploratory only, because the determinism sample failed) and the second model (c') with Qwen3-8B (versions 22–24; T1 and T2 not detected). No Kaggle session is running and no Kaggle push is approved. The next stage is a method phase, for which **no design exists**: the mentor's suggestions of 2026-11-18 are recorded in [docs/decision-log.md](docs/decision-log.md) (row of 2026-11-18) and are **not adopted as the plan**; the project lead evaluates them before any design.

The current state of every run and experiment: [results/README.md](results/README.md), [results/phase1-summary.md](results/phase1-summary.md) and [experiments/rlm-repro/HANDOFF.md](experiments/rlm-repro/HANDOFF.md) ("Notes for the next agent" and §1–§2).

Reliability, to keep in mind wherever the numbers appear:
- **Depth-1 results of v2 and v3 are unreliable** (batching bug; v2 also a 300 s sub-call timeout). They are not evidence for or against recursion.
- **v1 has only 5 OOLONG tasks.** **v4 is depth 0 only**; its 2,000- and 5,000-character limits are "untested" because they almost never cut output.
- **The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.**

## Structure
| Path | Contents | In git |
|---|---|---|
| `README.md`, `CLAUDE.md` | this overview; conventions for coding agents | yes |
| `docs/` | research gap, Gap 1 rationale, Phase 1 and 2 plans, roadmap, open issues, reading list, data and privacy, glossary, decision log, and the earlier evidence note `additional-information.md` | yes |
| `paper_review/` | twelve paper reviews and an index | yes |
| `results/` | per-run summaries and small aggregate tables | yes |
| `experiments/rlm-repro/` | the experiment: `LOG.md` (full lab log), `HANDOFF.md` (resume guide), `compare.py`, `kernel/` (Kaggle runner), `kernel_replay/` (replay kernel), `tools/`, `outputs/` (Kaggle outputs), `BACKUP_MANIFEST.txt`, `local-env-lock.txt` | code, logs and summaries yes; trajectories and files with dataset text no |
| `third_party/rlm`, `third_party/rlm-minimal` | upstream clones at d04208a and 973f8d4 | no (re-clone below) |
| `raw_papers/` | PDFs of the reviewed papers; [raw_papers/README.md](raw_papers/README.md) lists them | README only |
| `kaggle-cli/` | `KAGGLE_GPU_GUIDE.md` (how Kaggle GPU runs are set up here) | guide only |
| `rlm-repro/` | legacy folder with the old `.venv` (absolute paths) and caches; safe to delete by the project lead | no |
| `rlm-repro-backup-2026-10-22.tar.gz`, `rlm-repro-backup-2026-11-15.tar.gz`, `rlm-repro-backup-2026-11-18.tar.gz` | backup archives of all non-regenerable experiment files (the newest, 2026-11-18, has 3,782 entries); local only, sizes, sha256 and copies in `HANDOFF.md` §10; no git bundles since 2026-11-16 | no |

What is kept out of git and why: [docs/data-and-privacy.md](docs/data-and-privacy.md).

## How to resume
0. Clone the private GitHub repository (`https://github.com/Yogurt01/agent-harness-RLM-experiment.git`; also in `HANDOFF.md` §4) and work from its root. The remote holds committed files only, so the git-ignored outputs (trajectories, `results.jsonl`, files with dataset text) are restored from the newest backup archive, without overwriting the clone's tracked files:
   ```bash
   git clone https://github.com/Yogurt01/agent-harness-RLM-experiment.git agent-harness-RLM-experiment && cd agent-harness-RLM-experiment
   mkdir ../restore-archive && tar -xzf <path>/rlm-repro-backup-<date>.tar.gz -C ../restore-archive
   cp -rn ../restore-archive/. experiments/rlm-repro/    # -n keeps the clone's tracked files
   ```
   Step 3 below then verifies every file against the clone's manifest.
1. Re-clone the upstream code at the pinned commits (from the repository root):
   ```bash
   git clone https://github.com/alexzhang13/rlm third_party/rlm && git -C third_party/rlm checkout d04208afbad29ca675ab13478c40ee8bebc84bfe
   git clone https://github.com/alexzhang13/rlm-minimal third_party/rlm-minimal && git -C third_party/rlm-minimal checkout 973f8d4acf3af2c86dc170af91607bf8b0c4d0ea
   ```
2. Rebuild the local environment and run the checks: [experiments/rlm-repro/HANDOFF.md](experiments/rlm-repro/HANDOFF.md) §5 (Python 3.12 venv from `local-env-lock.txt`; expected 354 passed, 7 skipped in the library tests).
3. Verify the experiment files: `cd experiments/rlm-repro && sha256sum -c BACKUP_MANIFEST.txt`.
4. Read [docs/roadmap.md](docs/roadmap.md) and [docs/open-issues.md](docs/open-issues.md); the prerequisites before any depth-1 re-run are in [docs/phase1-evidence-plan.md](docs/phase1-evidence-plan.md) §6.
5. Kaggle: the CLI token stays in `~/.kaggle/access_token` on the machine, never in the repository; see `HANDOFF.md` §5 and `kaggle-cli/KAGGLE_GPU_GUIDE.md`. Quota: 13.86 of 30 GPU-h used in the week ending 2026-11-21, after version 24 (`HANDOFF.md` §4, "GPU quota used"); 30 GPU-h per week, reset Saturday 00:00 UTC.

Labels used in the documents: [Src] source-supported with a locator, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified. LOG.md and HANDOFF.md use their own labels ([obs], [paper], [doc], [hyp], [assump]).
