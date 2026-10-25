# Decision log

Decisions in date order. Locators refer to [LOG.md](../experiments/rlm-repro/LOG.md) and [HANDOFF.md](../experiments/rlm-repro/HANDOFF.md). "Approved" means approved by the project lead.

| Date | Decision | Reason | Source |
|---|---|---|---|
| not recorded | Select candidate gap C1 (Gap 1) over C4 (Gap 2) and C7 (Gap 3) | Cheaper, prerequisite for reading any recursion result, doubles as the reproduction step | [research-gap.md](research-gap.md) §6; [gap1-rationale.md](gap1-rationale.md) |
| 2026-10-19 | Feasibility setup approved: Qwen3-8B fp16 on Kaggle T4 ×2 (fallback Qwen3-4B-Instruct-2507), non-thinking, temperature 0.7 / top_p 0.8 / top_k 20; depth 1 = library `max_depth=1`; depth 0 = paper App. C (2) prompt with `llm_query` blocked at runtime; `max_iterations=12`; library 20,000-character cut unpatched; no library file edited | Run the official code unmodified on free hardware | `LOG.md:17-24` |
| 2026-10-19 | vLLM and rlms in two separate venvs; vLLM 0.8.5 | Joint resolution pulled transformers 5.x; Qwen3 needs vLLM ≥ 0.8.5, whose V0 engine supports T4 | `LOG.md:26-29` |
| 2026-10-19 | v2 approved: 20 OOLONG tasks at 16K (v1's 5 + 15 sampled with seed 42), needle task dropped | More tasks for a paired comparison | `LOG.md:109-115` |
| 2026-10-19 | v3 approved: Qwen3-4B-Instruct-2507, same 20 tasks, no fallback | Compare a second, faster model on the same tasks | `LOG.md:186-191` |
| 2026-10-21 | v4 approved: depth-0 truncation sweep 500 / 2,000 / 5,000 / 20,000 × seeds 1–2, with a decision rule fixed before the run | 2,000 and 5,000 were expected to cut almost nothing at 16K, so 500 was added | `LOG.md:256-275, 329` |
| 2026-10-22 | Gap 1 redefined: read budget at depth 0 as a hidden variable in Δ, not input length | The earlier interpretation answered a different question | `LOG.md:374-375` |
| 2026-10-22 | Depth-1 results of v2 and v3 declared unreliable; depth-1 claims withdrawn | Batching bug and 300 s timeout | `LOG.md:499-517` |
| 2026-10-22 | Option H recommended as the first Gap 1 experiment (pre-registered, not run) | Acts on every depth-0 run; unaffected by the batching bug; cheapest | `LOG.md:477-483, 529-543` |
| 2026-10-22 | Replay R1 approved, with the 14000020 "confirmed" range tightened to 186–192 before the push; max 1 push | Test the batching-bug mechanism on real vLLM | `LOG.md:731-732` |
| 2026-10-22 | No upstream issue opened about the batching bug | – (not recorded) | `LOG.md:556` |
| 2026-10-26 | Restructure the project into one private git repository (`git init -b main`, no remote): `experiments/rlm-repro/` (moved with `outputs/`), `third_party/` (upstream clones, ignored), `docs/`, `paper_review/`, `results/` | One navigable structure; clones and large data out of git | Phase A approval; `LOG.md`, "Restructure: path changes" |
| 2026-10-26 | Do not move the old `.venv` (absolute paths); rebuild it at `experiments/rlm-repro/.venv` from a freeze of the old one | Moving breaks the venv | `LOG.md`, "Restructure: path changes" |
| 2026-10-26 | Keep past LOG.md entries verbatim; append dated notes for path changes and corrections; update HANDOFF.md in place | LOG.md is the historical record; HANDOFF.md is the resume guide | Phase A approval (Q4) |
| 2026-10-26 | Keep the original manifest as `BACKUP_MANIFEST-2026-10-22.txt`; regenerate `BACKUP_MANIFEST.txt` | Preserve the dated manifest that matches the archive | Phase A approval (Q7) |
| 2026-10-26 | **Do not commit any file with verbatim OOLONG text** (the full list of `HANDOFF.md` §8), not even to the private repository; this supersedes the commit proposal of `HANDOFF.md` §9, which would have committed results, metrics, the digest and the replay spec and kernel | Privacy rule of the project lead (Phase E rule) | Phase A approval (contradiction 8) |
| 2026-10-26 | Consequence of the previous decision: `kernel_replay/replay_vllm.py` (the kernel as pushed) and `replay_spec.json` exist **only on disk and in the backup archive**. **The repository must not get a remote or be made public without revisiting this decision** | Those files are needed to reproduce R1 exactly | Phase A approval; [data-and-privacy.md](data-and-privacy.md) |
| 2026-10-26 | `kaggle-cli/README.md` (copy of Kaggle's CLI documentation) is git-ignored; `KAGGLE_GPU_GUIDE.md` is committed | Third-party material; source and license not recorded | Phase A approval (Q5) |
| 2026-10-26 | Gap numbering fixed: Gap 1 = C1, Gap 2 = C4, Gap 3 = C7 (the "Gap 3" of LOG.md is C7) | Align the mentor report, LOG.md and research-gap.md | Phase A approval (Q6) |
| 2026-10-26 | The lock file written from `uv pip freeze` replaces the local `file://` path of rlms by the pinned git URL | No home paths in committed files | `LOG.md`, "Restructure: path changes" |
| 2026-10-26 | Rewrite `research-gap.md` in document voice, remove the dead links to external notes, update it to the runs actually made; keep the original text in the first commit | The original predates the runs and pointed to notes outside the repository | Second gate instructions |
