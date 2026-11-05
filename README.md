# RLM reproduction and the depth-0 read budget

This private research repository reproduces **Recursive Language Models** (RLM; Zhang, Kraska, Khattab, arXiv:2512.24601) on small open models and looks for ways to improve it. Twelve related papers were reviewed ([paper_review/](paper_review/README.md)). A research-gap analysis ([docs/research-gap.md](docs/research-gap.md)) selected **Gap 1**, a hypothesis: the root model's per-turn read budget at depth 0 (stdout truncation, iteration cap, prompt) may change the measured recursion effect (depth 1 − depth 0) and explain part of the disagreement between RLM and SRLM (Alizadeh et al., arXiv:2603.15653). **Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED (Tripathi 2026 borderline PARTIAL; Zhou et al. 2026) ([docs/reading-list.md](docs/reading-list.md)).**

## Status (2026-10-26)
Five Kaggle runs exist: four feasibility runs (v1–v4) and a real-vLLM replay (R1) of a batching bug in the `rlm` library. Summary and per-run files: [results/README.md](results/README.md).

Reliability, to keep in mind wherever the numbers appear:
- **Depth-1 results of v2 and v3 are unreliable** (batching bug; v2 also a 300 s sub-call timeout). They are not evidence for or against recursion.
- **v1 has only 5 OOLONG tasks.** **v4 is depth 0 only**; its 2,000- and 5,000-character limits are "untested" because they almost never cut output.
- **The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.**
- No experiment yet tests Gap 1 (no read budget × depth data).

Next steps: [docs/roadmap.md](docs/roadmap.md). Phase 1 (evidence for Gap 1): [docs/phase1-evidence-plan.md](docs/phase1-evidence-plan.md). Phase 2 (candidate improvements, conditional): [docs/phase2-improvement-plan.md](docs/phase2-improvement-plan.md).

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
| `rlm-repro-backup-<date>.tar.gz` (eleven, 2026-10-22 to 2026-11-05b), `agent-harness-RLM-experiment-<date>.bundle` | backup archives of all non-regenerable experiment files (the newest, 2026-11-05b, has 2,802 entries) and git bundles; local only, list and sha256 in `HANDOFF.md` §10 | no |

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
5. Kaggle: the CLI token stays in `~/.kaggle/access_token` on the machine, never in the repository; see `HANDOFF.md` §5 and `kaggle-cli/KAGGLE_GPU_GUIDE.md`. Current quota not checked (30 GPU-h per week).

Labels used in the documents: [Src] source-supported with a locator, [Syn] synthesis, [Hyp] hypothesis, [OQ] open question, [Unv] unverified. LOG.md and HANDOFF.md use their own labels ([obs], [paper], [doc], [hyp], [assump]).
