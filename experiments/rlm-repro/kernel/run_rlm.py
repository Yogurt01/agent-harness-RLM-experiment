#!/usr/bin/env python
"""RLM feasibility run on Kaggle (T4 x2): RLM(depth=0) vs RLM(depth=1), same model.

Single self-contained file because `kaggle kernels push` uploads only `code_file`.
The rlms library (alexzhang13/rlm) is installed unmodified at a pinned commit.

Modes
  (default)  bootstrap on Kaggle: two venvs (vLLM server / rlms client), model download,
             vLLM server start + sanity check (fallback model on failure), then the worker.
  --worker   run the tasks against an OpenAI-compatible endpoint (also used for local dry runs).

Everything that matters is written to OUT (default /kaggle/working):
  timings.json, env.json, freeze_*.txt, vllm_<model>.log, worker.log,
  results.jsonl (one row per run, written as soon as the run ends),
  trajectories/<task>_d<depth>/*.jsonl (RLMLogger output).
"""

import argparse
import ast
import json
import os
import random
import re
import shutil
import string
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
from contextlib import contextmanager, nullcontext
from datetime import datetime
from pathlib import Path

RLM_COMMIT = "d04208afbad29ca675ab13478c40ee8bebc84bfe"
# (HF repo, served name, revision). v1/v2: Qwen3-8B with Qwen3-4B-Instruct-2507 as fallback.
# v3: Qwen3-4B-Instruct-2507 only (no fallback, so a failure is not silently replaced by 8B).
# v1-v5 downloaded without a revision; from 2026-10-27 the revision is pinned (the one inferred for v3-v5,
# HANDOFF.md section 4). Versions 3-16 used
#     ("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554").
# Second model (PROPOSED 2026-11-06, docs/gap1-go-stop-rules.md, family "second model"): Qwen3-8B only, at the revision
# inferred for v1/v2 (HANDOFF.md section 4; still the head of main on 2026-11-05, read-only HF API), non-thinking
# (chat_template_kwargs enable_thinking false on every request, as in v1-v16; checked in sanity_check), and no
# fallback: a failure stops the session instead of serving the 4B under the 8B's label.
# Session of this runner state: ONE line per pushed file (each pre-registration lists the sha256 of the files it pushes).
#   "pilot", "main-i-of-k": the second-model experiment (Qwen3-8B), pre-registered in commit 2b3c65c. Its sessions are
#       pushed ONLY from that commit's file with that line replaced (docs/gap1-go-stop-rules.md, "Second model", runner
#       variants); this later file keeps their code but is never pushed for them.
#   "b131k": the 131K prompt effect on new windows (PROPOSED 2026-11-06; docs/gap1-go-stop-rules.md, "131K prompt effect
#       on new windows"): Qwen3-4B at depth 0, arms P' and L, as H-131K (version 10); this file as committed.
M8B_SESSION = "b131k"
MODELS_8B = [("Qwen/Qwen3-8B", "qwen3-8b", "b968826d9c46dd6066d109eabc6255188de91218")]
MODELS_4B = [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]
MODELS = MODELS_4B if M8B_SESSION == "b131k" else MODELS_8B
# v1 to P' and the oracle sub-call experiment (as Step A): 32768. Long-input pilot to the Step A-131K re-run: 65536, because the root history may exceed 32768 (12 turns x up to 20,000
# characters of REPL output at about 2.35 characters per token of OOLONG text; LOG.md "Long-input depth-0 pilot
# prepared"); the memory check of version 6 showed that 65536 starts on T4 x2 (KV cache 112,720 tokens).
# Second model: 32768. 131K prompt effect on new windows ("b131k"): 65536, as H-131K.
MAX_MODEL_LEN = 65536 if M8B_SESSION == "b131k" else 32768
PORT = 8000
KAGGLE_BUDGET_S = 37800  # must match --timeout used for the push (v2/v3: 7200; v4: 3 h; option H: 6 h; pilot: 1.5 h; Step A: 7 h; P': 4 h; long-input pilot: 2.5 h; H-131K + depth-1 pilot: 8 h; fill-in + Step A-131K: 7.25 h; Step A-131K re-run: 11.5 h, below Kaggle's 12 h limit; oracle sub-call experiment: 7 h, as Step A; noisy-oracle experiment: 5 h; window replication: 11.5 h; H1/H2: 10.5 h; second model: set from M8B_SESSION below, pilot 1.5 h, main sessions 11.5 h; 131K prompt effect on new windows: 11.5 h)
MEMCHECK_LENGTHS: list[int] = []  # after the worker: restart vLLM at these --max-model-len values (empty = skip; pilot: [65536, 131072])
MEMCHECK_RESERVE_S = 1200  # session time kept free for the memory check
REPL_TRUNCATION_CHARS = 20000  # library default, rlm/utils/parsing.py:26
# "limit:seed" pairs, run task-major so a budget cut leaves every config on the same subset of tasks.
# Empty string = v1-v3 behaviour (20000, no seed). v4 (truncation sweep, depth 0) used
# "20000:1,20000:2,500:1,500:2,2000:1,2000:2,5000:1,5000:2".
# Option H (pre-registered 2026-10-26, docs/gap1-go-stop-rules.md G1/G2): depth 0, arms P and L,
# 40 tasks x seeds 1-4 at the 20,000-character cut; per task and seed both arms run back to back.
# Option H (v5) used: SWEEP_CONFIGS "20000:1,20000:2,20000:3,20000:4", SWEEP_DEPTHS "0", SWEEP_ARMS "P,L", TASK_SET "h40".
# Depth-1 pilot (version 6; EXCLUDED from every analysis): SWEEP_CONFIGS "20000:98,20000:99", SWEEP_DEPTHS "1",
# TASK_SET "pilot_d1", NO_SCORE True, memory check at 65,536 / 131,072.
# Step A (pre-registered 2026-10-27, docs/gap1-go-stop-rules.md): depth 1, library prompt (= arm L's system prompt and
# metadata message), all patches, the 40 option-H tasks x seeds 1-4 = 160 runs, scored.
# Step A (version 7) used SWEEP_DEPTHS "1", SWEEP_ARMS "P" (ignored at depth 1), the same configs and task set.
# Arm P' ("Pc", pre-registered 2026-10-27): depth 0, arm P with the metadata message's sub-LLM sentence removed.
# Arm P' (version 8) used SWEEP_CONFIGS "20000:1,20000:2,20000:3,20000:4", SWEEP_DEPTHS "0", SWEEP_ARMS "Pc", TASK_SET "h40".
# Long-input depth-0 pilot (2026-10-27; EXCLUDED from every analysis, no scores): arm L, seed 97, 10 tasks each at
# 65,536 and 131,072 tokens (TASK_SET "pilot_long"), --max-model-len 65536.
# Long-input pilot (version 9) used SWEEP_CONFIGS "20000:97", SWEEP_DEPTHS "0", SWEEP_ARMS "L", TASK_SET "pilot_long", NO_SCORE True.
# Since version 10 the session runs PHASES (below); the SWEEP_* values are used only when PHASES is empty.
SWEEP_CONFIGS = "20000:97"
SWEEP_DEPTHS = "0"
SWEEP_ARMS = "L"  # arms apply to depth 0 only: P, L, Pc (= P'), H1, H2
TASK_SET = "pilot_long"  # "v2" = the 20 tasks of v2-v4; "h40" = those 20 + OOLONG_IDS_V5_NEW (option H, Step A, P')
NO_SCORE = True  # True only for the pilots
# Worker phases of one session, run in order against the same vLLM server; "out" is relative to OUT ("" = OUT itself);
# "reserve_s" = session time kept free for the later phases when this phase starts (a later phase gets whatever is left).
# Version 10 ran H-131K (pre-registered 2026-10-27, family "long input"; depth 0, arms Pc,L, task set "h131k", seeds 1-4,
# 5,400 s reserve) and then the depth-1 pilot at 131K (depth 1, task set "pilot_d1_131k", seed 96, no scores).
# Version 11 (pre-registered 2026-10-28): phase 1 = the 33 H-131K runs that version 10 skipped (FILL_IN_RUNS_H131K, same
# settings), output "h131k_fillin/"; phase 2 = Step A-131K: depth 1, library prompt, all patches, the 40 H-131K tasks,
# seeds 1-4, scored. Reserves from measured times x 1.3 (LOG.md "Step A at 131K and fill-in runs pre-registered").
FILL_IN_RUNS_H131K = [  # tools/h131k_fillin_runs.json
    "oolong_17000250_d0_L20000_s4_L",
    "oolong_17000251_d0_L20000_s1_Pc",
    "oolong_17000251_d0_L20000_s1_L",
    "oolong_17000251_d0_L20000_s2_Pc",
    "oolong_17000251_d0_L20000_s2_L",
    "oolong_17000251_d0_L20000_s3_Pc",
    "oolong_17000251_d0_L20000_s3_L",
    "oolong_17000251_d0_L20000_s4_Pc",
    "oolong_17000251_d0_L20000_s4_L",
    "oolong_17000253_d0_L20000_s1_Pc",
    "oolong_17000253_d0_L20000_s1_L",
    "oolong_17000253_d0_L20000_s2_Pc",
    "oolong_17000253_d0_L20000_s2_L",
    "oolong_17000253_d0_L20000_s3_Pc",
    "oolong_17000253_d0_L20000_s3_L",
    "oolong_17000253_d0_L20000_s4_Pc",
    "oolong_17000253_d0_L20000_s4_L",
    "oolong_17000254_d0_L20000_s1_Pc",
    "oolong_17000254_d0_L20000_s1_L",
    "oolong_17000254_d0_L20000_s2_Pc",
    "oolong_17000254_d0_L20000_s2_L",
    "oolong_17000254_d0_L20000_s3_Pc",
    "oolong_17000254_d0_L20000_s3_L",
    "oolong_17000254_d0_L20000_s4_Pc",
    "oolong_17000254_d0_L20000_s4_L",
    "oolong_17000255_d0_L20000_s1_Pc",
    "oolong_17000255_d0_L20000_s1_L",
    "oolong_17000255_d0_L20000_s2_Pc",
    "oolong_17000255_d0_L20000_s2_L",
    "oolong_17000255_d0_L20000_s3_Pc",
    "oolong_17000255_d0_L20000_s3_L",
    "oolong_17000255_d0_L20000_s4_Pc",
    "oolong_17000255_d0_L20000_s4_L"
]
# Version 11 used PHASES = [
#     {"out": "h131k_fillin", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "0", "arms": "Pc,L",
#      "task_set": "h131k", "no_score": False, "only": FILL_IN_RUNS_H131K, "reserve_s": 20400},
#     {"out": "", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "P", "task_set": "h131k",
#      "no_score": False, "reserve_s": 0}]
# Step A-131K re-run (pre-registered 2026-10-28, the single re-run of the data rule): exactly the 82 depth-1 runs that
# version 11 did not execute, with version 11's phase-2 settings. Only the start guard differs: no run starts within
# "start_guard_s" of the deadline, the worst observed run (3,879 s in version 11; the 900 s task timeout is checked only
# between iterations, LOG.md:150) plus a margin, rounded up (versions 1-11: task timeout + 120 s = 1,020 s).
RERUN_RUNS_STEPA131K = [  # tools/stepa131k_rerun_runs.json
    "oolong_17000233_d1_L20000_s3",
    "oolong_17000233_d1_L20000_s4",
    "oolong_17000234_d1_L20000_s1",
    "oolong_17000234_d1_L20000_s2",
    "oolong_17000234_d1_L20000_s3",
    "oolong_17000234_d1_L20000_s4",
    "oolong_17000235_d1_L20000_s1",
    "oolong_17000235_d1_L20000_s2",
    "oolong_17000235_d1_L20000_s3",
    "oolong_17000235_d1_L20000_s4",
    "oolong_17000236_d1_L20000_s1",
    "oolong_17000236_d1_L20000_s2",
    "oolong_17000236_d1_L20000_s3",
    "oolong_17000236_d1_L20000_s4",
    "oolong_17000237_d1_L20000_s1",
    "oolong_17000237_d1_L20000_s2",
    "oolong_17000237_d1_L20000_s3",
    "oolong_17000237_d1_L20000_s4",
    "oolong_17000238_d1_L20000_s1",
    "oolong_17000238_d1_L20000_s2",
    "oolong_17000238_d1_L20000_s3",
    "oolong_17000238_d1_L20000_s4",
    "oolong_17000239_d1_L20000_s1",
    "oolong_17000239_d1_L20000_s2",
    "oolong_17000239_d1_L20000_s3",
    "oolong_17000239_d1_L20000_s4",
    "oolong_17000240_d1_L20000_s1",
    "oolong_17000240_d1_L20000_s2",
    "oolong_17000240_d1_L20000_s3",
    "oolong_17000240_d1_L20000_s4",
    "oolong_17000241_d1_L20000_s1",
    "oolong_17000241_d1_L20000_s2",
    "oolong_17000241_d1_L20000_s3",
    "oolong_17000241_d1_L20000_s4",
    "oolong_17000242_d1_L20000_s1",
    "oolong_17000242_d1_L20000_s2",
    "oolong_17000242_d1_L20000_s3",
    "oolong_17000242_d1_L20000_s4",
    "oolong_17000243_d1_L20000_s1",
    "oolong_17000243_d1_L20000_s2",
    "oolong_17000243_d1_L20000_s3",
    "oolong_17000243_d1_L20000_s4",
    "oolong_17000245_d1_L20000_s1",
    "oolong_17000245_d1_L20000_s2",
    "oolong_17000245_d1_L20000_s3",
    "oolong_17000245_d1_L20000_s4",
    "oolong_17000246_d1_L20000_s1",
    "oolong_17000246_d1_L20000_s2",
    "oolong_17000246_d1_L20000_s3",
    "oolong_17000246_d1_L20000_s4",
    "oolong_17000247_d1_L20000_s1",
    "oolong_17000247_d1_L20000_s2",
    "oolong_17000247_d1_L20000_s3",
    "oolong_17000247_d1_L20000_s4",
    "oolong_17000248_d1_L20000_s1",
    "oolong_17000248_d1_L20000_s2",
    "oolong_17000248_d1_L20000_s3",
    "oolong_17000248_d1_L20000_s4",
    "oolong_17000249_d1_L20000_s1",
    "oolong_17000249_d1_L20000_s2",
    "oolong_17000249_d1_L20000_s3",
    "oolong_17000249_d1_L20000_s4",
    "oolong_17000250_d1_L20000_s1",
    "oolong_17000250_d1_L20000_s2",
    "oolong_17000250_d1_L20000_s3",
    "oolong_17000250_d1_L20000_s4",
    "oolong_17000251_d1_L20000_s1",
    "oolong_17000251_d1_L20000_s2",
    "oolong_17000251_d1_L20000_s3",
    "oolong_17000251_d1_L20000_s4",
    "oolong_17000253_d1_L20000_s1",
    "oolong_17000253_d1_L20000_s2",
    "oolong_17000253_d1_L20000_s3",
    "oolong_17000253_d1_L20000_s4",
    "oolong_17000254_d1_L20000_s1",
    "oolong_17000254_d1_L20000_s2",
    "oolong_17000254_d1_L20000_s3",
    "oolong_17000254_d1_L20000_s4",
    "oolong_17000255_d1_L20000_s1",
    "oolong_17000255_d1_L20000_s2",
    "oolong_17000255_d1_L20000_s3",
    "oolong_17000255_d1_L20000_s4"
]
# Step A-131K re-run, session 2 (amendment of 2026-10-28, docs/gap1-go-stop-rules.md; at most two re-run sessions):
# only if session 1 leaves runs unexecuted. `tools/stepa131k_rerun2_prepare.py --write` reads session 1's
# results.jsonl (run_id and status only), fills RERUN2_RUNS_STEPA131K with the ids of RERUN_RUNS_STEPA131K not
# executed there (list order kept) and sets RERUN_SESSION = 2; nothing else changes. The ids are embedded because
# session 1's output is not mounted (kernel_sources stays empty; self-attachment not verified, LOG.md:837).
RERUN_SESSION = 1
RERUN2_RUNS_STEPA131K: list[str] = []
assert RERUN_SESSION in (1, 2)
assert RERUN_SESSION == 1 or (RERUN2_RUNS_STEPA131K and RERUN2_RUNS_STEPA131K == [
    x for x in RERUN_RUNS_STEPA131K if x in set(RERUN2_RUNS_STEPA131K)]), "session 2 needs a prepared id list"
# Version 12 (Step A-131K re-run session 1) used PHASES = [
#     {"out": "", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "P", "task_set": "h131k",
#      "no_score": False, "only": RERUN_RUNS_STEPA131K if RERUN_SESSION == 1 else RERUN2_RUNS_STEPA131K,
#      "start_guard_s": 4500, "reserve_s": 0}]
# with MAX_MODEL_LEN 65536 and KAGGLE_BUDGET_S 41400.
# Oracle sub-call experiment (APPROVED 2026-11-02, docs/gap1-go-stop-rules.md, family "mechanism"; version 13): Step A
# repeated (depth 1, library prompt, all patches, the 40 option-H tasks x seeds 1-4, scored, MAX_MODEL_LEN 32768, 7 h cap,
# default start guard) with ONE runtime change, the "oracle" key: a sub-call prompt that contains exactly one context
# question is answered with that line's gold label instead of calling the sub-model (oracle_subcalls below). Version 13 used
# PHASES = [
#     {"out": "", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "P", "task_set": "h40",
#      "no_score": False, "oracle": True, "reserve_s": 0}]
# with KAGGLE_BUDGET_S 25200.
# Noisy-oracle experiment (PROPOSED 2026-11-02, docs/gap1-go-stop-rules.md, family "mechanism"; not approved): as version 13,
# but the "oracle_q" key makes the oracle answer a single-question sub-call with the gold label with probability q and
# otherwise with a wrong label (NoisyOracle below; bare label in all conditions). Two phases, q = 0.73 then q = 0.90, each
# with only the 51 Step A runs that had >= 1 completed single-question sub-call with gold (NOISY_RUNS_AFFECTED) and a
# determinism sample of 10 of the other 109 (NOISY_RUNS_SAMPLE); both lists from tools/noisy_runs.json (Step A run ids;
# the condition suffix is added here). 5 h cap; phase 1 keeps NOISY_RESERVE_S free for phase 2.
NOISY_RUNS_AFFECTED: list[str] = [
    "oolong_14000012_d1_L20000_s3",
    "oolong_14000012_d1_L20000_s4",
    "oolong_14000013_d1_L20000_s2",
    "oolong_14000013_d1_L20000_s3",
    "oolong_14000014_d1_L20000_s3",
    "oolong_14000014_d1_L20000_s4",
    "oolong_14000017_d1_L20000_s2",
    "oolong_14000017_d1_L20000_s3",
    "oolong_14000018_d1_L20000_s1",
    "oolong_14000018_d1_L20000_s2",
    "oolong_14000019_d1_L20000_s2",
    "oolong_14000019_d1_L20000_s4",
    "oolong_14000020_d1_L20000_s1",
    "oolong_14000020_d1_L20000_s2",
    "oolong_14000021_d1_L20000_s3",
    "oolong_14000023_d1_L20000_s1",
    "oolong_14000023_d1_L20000_s3",
    "oolong_14000025_d1_L20000_s4",
    "oolong_14000027_d1_L20000_s1",
    "oolong_14000027_d1_L20000_s4",
    "oolong_14000028_d1_L20000_s1",
    "oolong_14000028_d1_L20000_s2",
    "oolong_14000028_d1_L20000_s3",
    "oolong_14000029_d1_L20000_s1",
    "oolong_14000029_d1_L20000_s2",
    "oolong_14000029_d1_L20000_s3",
    "oolong_14000029_d1_L20000_s4",
    "oolong_14000031_d1_L20000_s3",
    "oolong_14000031_d1_L20000_s4",
    "oolong_14000032_d1_L20000_s1",
    "oolong_14000032_d1_L20000_s4",
    "oolong_14000033_d1_L20000_s2",
    "oolong_14000033_d1_L20000_s3",
    "oolong_14000033_d1_L20000_s4",
    "oolong_14000034_d1_L20000_s4",
    "oolong_14000035_d1_L20000_s4",
    "oolong_14000038_d1_L20000_s1",
    "oolong_14000040_d1_L20000_s2",
    "oolong_14000040_d1_L20000_s3",
    "oolong_14000045_d1_L20000_s2",
    "oolong_14000046_d1_L20000_s2",
    "oolong_14000046_d1_L20000_s3",
    "oolong_14000050_d1_L20000_s2",
    "oolong_14000052_d1_L20000_s2",
    "oolong_14000053_d1_L20000_s2",
    "oolong_14000055_d1_L20000_s2",
    "oolong_14000055_d1_L20000_s4",
    "oolong_14000056_d1_L20000_s1",
    "oolong_14000056_d1_L20000_s2",
    "oolong_14000058_d1_L20000_s3",
    "oolong_14000061_d1_L20000_s4"
]
NOISY_RUNS_SAMPLE: list[str] = [
    "oolong_14000014_d1_L20000_s2",
    "oolong_14000016_d1_L20000_s3",
    "oolong_14000019_d1_L20000_s3",
    "oolong_14000021_d1_L20000_s4",
    "oolong_14000039_d1_L20000_s2",
    "oolong_14000041_d1_L20000_s1",
    "oolong_14000049_d1_L20000_s3",
    "oolong_14000051_d1_L20000_s4",
    "oolong_14000052_d1_L20000_s3",
    "oolong_14000058_d1_L20000_s4"
]
NOISY_RESERVE_S = 7200


def noisy_suffix(q: float) -> str:
    return f"_noisy{round(100 * q):03d}"


# Version 14 (noisy-oracle experiment) used PHASES = [
#     {"out": out, "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "P", "task_set": "h40",
#      "no_score": False, "oracle": True, "oracle_q": q, "reserve_s": reserve,
#      "only": [x + noisy_suffix(q) for x in NOISY_RUNS_SAMPLE + NOISY_RUNS_AFFECTED]}
#     for out, q, reserve in (("noisy073", 0.73, NOISY_RESERVE_S), ("noisy090", 0.90, 0))]
# with KAGGLE_BUDGET_S 18000.
# Window replication (PROPOSED 2026-11-03, docs/gap1-go-stop-rules.md, family "window replication"; not approved): the
# arms of option H and Step A on 8 new 16K context windows (4 datasets x 2 windows x 5 tasks, task set "wrep40",
# tools/window_pick.json): per task and seed, depth 0 arm P, depth 0 arm L, then depth 1 (library prompt, all patches and
# error recording), seeds 1-4 = 480 runs, scored; MAX_MODEL_LEN 32768, default start guard (900 + 120 s), 11.5 h cap.
# Version 15 (window replication; APPROVED 2026-11-03) used PHASES = [
#     {"out": "wrep", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "0,1", "arms": "P,L", "task_set": "wrep40",
#      "no_score": False, "reserve_s": 0},
# ]
# with KAGGLE_BUDGET_S 41400.
# One-feature prompt variants H1 and H2 (PROPOSED 2026-11-05, docs/gap1-go-stop-rules.md, family "attribution"; not
# approved): depth 0, the 40 option-H tasks (task set "h40") x seeds 1-4, arms H1 (P plus the library's read-budget
# paragraph, h1_system_prompt below) and H2 (the library prompt without the orchestrator addendum), 320 runs, scored;
# plus a determinism sample of 10 v5 arm-P and 10 v5 arm-L runs (ATTR_RUNS_SAMPLE, tools/attr_runs.json), which must
# reproduce v5 before v5's P and L rows are reused as the controls. Per task and seed the listed runs run back to back
# in the order P, L, H1, H2. MAX_MODEL_LEN 32768, default start guard (900 + 120 s), 10.5 h cap.
ATTR_RUNS_SAMPLE: list[str] = [
    "oolong_14000021_d0_L20000_s1_P",
    "oolong_14000022_d0_L20000_s3_P",
    "oolong_14000060_d0_L20000_s3_P",
    "oolong_14000019_d0_L20000_s2_P",
    "oolong_14000046_d0_L20000_s2_P",
    "oolong_14000061_d0_L20000_s2_P",
    "oolong_14000023_d0_L20000_s4_P",
    "oolong_14000048_d0_L20000_s1_P",
    "oolong_14000035_d0_L20000_s1_P",
    "oolong_14000050_d0_L20000_s1_P",
    "oolong_14000060_d0_L20000_s3_L",
    "oolong_14000038_d0_L20000_s1_L",
    "oolong_14000025_d0_L20000_s4_L",
    "oolong_14000023_d0_L20000_s4_L",
    "oolong_14000013_d0_L20000_s3_L",
    "oolong_14000035_d0_L20000_s3_L",
    "oolong_14000033_d0_L20000_s1_L",
    "oolong_14000039_d0_L20000_s3_L",
    "oolong_14000016_d0_L20000_s1_L",
    "oolong_14000052_d0_L20000_s1_L"
]
# ATTR_RUNS_NEW and PHASES are defined after the task sets (below), because the run list is built from task set "h40".
# Depth-1 prerequisites (2026-10-26; roadmap R5/R6/R8), runtime only, no library file edited:
#  - every request sends "Connection: close", so no pooled keep-alive connection outlives the event
#    loop of an llm_query_batched call (batching bug, LOG.md "Replay R1 results");
#  - llm_query_batched calls above SUBCALL_BATCH_MAX prompts are split into chunks of at most that size
#    (guard against the hard-coded 300 s socket timeout, rlm/core/comms_utils.py:179/231);
#  - per-request seeds also on sub-calls; sub-calls counted as attempted / completed / failed;
#  - vLLM logs every received request (no --disable-log-requests; prompts cut to 80 chars).
# DEPTH1_PATCHES = False (or --unpatched / RLM_DEPTH1_PATCHES=0) reproduces the v1-v4 behaviour of the
# first two items (positive control); seeds, counting and request logging stay on.
DEPTH1_PATCHES = os.environ.get("RLM_DEPTH1_PATCHES", "1") != "0"
SUBCALL_BATCH_MAX = 20
# R9 (PROPOSED 2026-11-06, second-model experiment): sub-call timeouts, runtime only (no library file edited). The
# library's socket timeout between the REPL and the LM handler is 300 s (rlm/core/comms_utils.py:179, 205, 231; LocalREPL
# calls send_lm_request and send_lm_request_batched without a timeout, local_repl.py:272, 297); it applies to every
# chunk of a split batch (R6). The runner's OpenAI client timeout was 600 s (backend_kwargs "timeout", versions 1-16).
# Both are raised to the 900 s per-task timeout (subcall_timeouts, CLIENT_TIMEOUT_S), for every arm. A timeout acts only
# when a request takes longer, so a run in which no sub-call chunk reached 300 s and no client request reached 600 s
# behaves exactly as before; at depth 0 sub-calls are blocked before the socket, so only the client timeout applies.
# R9 is OFF for "b131k" (as H-131K: client timeout 600 s, the library's 300 s socket timeout, which depth 0 never uses).
R9_ON = M8B_SESSION != "b131k"
SUBCALL_SOCKET_TIMEOUT_S = 900
CLIENT_TIMEOUT_S = 900.0 if R9_ON else 600.0
SOCKET_TIMEOUT_RECORDED = SUBCALL_SOCKET_TIMEOUT_S if R9_ON else 300  # the value in force (library default when off)
# Thinking checks (second model): Qwen3-8B is a hybrid-thinking model. Its tokenizer marks <think> (151667) and </think>
# (151668) as non-special and vLLM runs without a reasoning parser, so a generated tag would appear in the text. Counts
# only, never the text: sanity_check (the reply and a positive control with enable_thinking true), every run
# (think_tag_counts: root responses and logged sub-call responses) and the stress batch.
THINK_TAGS = ("<think>", "</think>")
# The positive control needs a thinking template: off for "b131k" (Qwen3-4B-Instruct-2507 has no thinking mode, as in
# H-131K, whose sanity check had no control). The reply's tag check and the per-run counts stay (counts only).
THINK_CONTROL = M8B_SESSION != "b131k"
# Stress batch (second-model pilot; stress_batch): one llm_query_batched-sized chunk of 20 sub-call prompts of generated
# filler text (never dataset text), sent through the library's own handler path (LMHandler + send_lm_request_batched,
# with R9), every reply forced to the sub-call cap (min_tokens = max_tokens = 1,024: the degenerate worst case).
# Sizes in tokens: one prompt of about a whole 16K context (Step A's largest sub-call prompt: 39,346 characters, about
# 16,700 tokens) and 19 at the largest mean prompt size of a Step A batched call (6,379 characters, about 2,715 tokens);
# 67,300 prompt tokens plus 20,480 reply tokens against the 8B's 43,120-token KV cache (v1/v2 logs), so requests must wait.
STRESS_PROMPT_TOKENS = [16000] + [2700] * 19
STRESS_MIN_TOKENS = 1024
STRESS_SEED = 1
STRESS_POLL_S = 1.0
STRESS_RESERVE_S = 1200  # session time kept free for the stress phase (socket timeout 900 s + calibration and margin)
# Oracle sub-calls (PROPOSED 2026-11-02): the detection rule of tools/strategy_analysis.py (q_index / questions_in). The
# context questions of a task are the distinct texts after ORACLE_MARKER on the lines of context_window_text that contain
# it, stripped, at least ORACLE_MIN_Q characters long; a prompt contains a question if the question occurs in it as an
# exact substring (found via its first ORACLE_KEY characters). Gold = that line's label in context_window_text_with_labels
# (a question with two different labels has no gold and is not answered by the oracle).
ORACLE_MARKER = "|| Instance:"
ORACLE_MIN_Q, ORACLE_KEY = 20, 16
# Noisy oracle (PROPOSED 2026-11-02): wrong-label weights by label index, rows = gold label, positions in the sorted label set
# of the shard's trec_coarse rows (oracle_label_set; no label names here). From tools/noisy_confusion.json (written by
# tools/noisy_prepare.py from Step A's parsed single-question replies: robust by its pre-set rule, so empirical counts with
# add-one smoothing; tools/test_noisy_oracle.py checks that the two agree).
NOISY_CONFUSION: list[list[int]] = [[0, 192, 10, 9, 1, 1], [27, 0, 66, 9, 3, 45], [34, 637, 0, 16, 4, 14], [16, 51, 713, 0, 1, 3], [10, 257, 549, 5, 0, 9], [21, 106, 6, 10, 2, 0]]
VLLM_LOG_REQUESTS = True
EVENT_LOOP_TRACEBACK = "RuntimeError: Event loop is closed"

# OOLONG-synth validation, dataset=trec_coarse, context_len=16384. v1: 5 tasks stratified by answer_type
# (seed 42). v2: those 5 first, then 15 drawn with random.Random(42).sample from the other 45 (sorted by id).
OOLONG_SHARD = "data/validation-00003-of-00009.parquet"
# Pinned from 2026-10-27 (v1-v5 downloaded without a revision; v3-v5 inferred to be this one). Each shard's
# sha256 is computed at run time and written to worker.log and data_versions.json.
OOLONG_REVISION = "81d2f8d9349f6ff329d695f9be494051e9f05cb9"
OOLONG_SHARD_SHA256 = "ad294595113adc6c2bb7bbe5ef696ebddc8f32c045d7b7e4f7fd595a7f424a67"  # LFS sha256, HANDOFF.md section 4
# trec_coarse shard per context length (tools/oolong_val_meta.json) and its reference sha256: the LFS sha256 reported
# by the HF API (get_paths_info at OOLONG_REVISION, 2026-10-27; it matched local downloads). A mismatch is fatal;
# a shard with reference None would only be recorded.
OOLONG_SHARDS = {
    16384: (OOLONG_SHARD, OOLONG_SHARD_SHA256),
    65536: ("data/validation-00006-of-00009.parquet", "5a7464d45c5ea30aa11817412c0e0d1415b217e2f5b8a5dc495f853df6ce9f28"),
    131072: ("data/validation-00007-of-00009.parquet", "9dc9f46b624bc977bef1cd250dd2bb7efa7ec27c75aac4d18b71c31665484f1b"),
}
# Since 2026-11-03 (window replication): shards per (split, dataset, context length), with the reference LFS sha256 of
# every shard (HF API tree at OOLONG_REVISION, tools/oolong_inventory.json; it matched the local downloads). A group may
# span several shards; load_oolong_tasks reads the task's rows from the shards of its group and checks that each row has
# the group's dataset and length. The trec_coarse groups are the OOLONG_SHARDS entries above (unchanged).
OOLONG_SHARD_SHA256S = {name: ref for name, ref in OOLONG_SHARDS.values()}
OOLONG_SHARD_SHA256S.update({
    "data/test-00003-of-00041.parquet": "0c97fc0cf2b5a485b6db95b55aa586e067c9be07a36dbdf71a548c74f38a53b3",
    "data/test-00008-of-00041.parquet": "eb730c82d4df219a50c3e60a204fae6678702a6a74cc809cc89c889424c78f0d",
    "data/test-00016-of-00041.parquet": "05bd9ef4c89fd8cd4cf68e30bdfe231c82f2d51b60d5d5fd6ef519363b1f2cc9",
    "data/test-00020-of-00041.parquet": "2ba85a5b45605576a1c3130a65acacfb3ea917f8d931841b7816a624b4e0ec78",
})
OOLONG_GROUP_SHARDS = {("validation", "trec_coarse", n): [name] for n, (name, _) in OOLONG_SHARDS.items()}
OOLONG_GROUP_SHARDS.update({
    ("test", "negation", 16384): ["data/test-00003-of-00041.parquet"],
    ("test", "formality", 16384): ["data/test-00008-of-00041.parquet"],
    ("test", "app_reviews", 16384): ["data/test-00016-of-00041.parquet"],
    ("test", "yahoo", 16384): ["data/test-00020-of-00041.parquet"],
})
# 131K prompt effect on new windows (PROPOSED 2026-11-06): the 131,072-token test shards of the four window-replication
# datasets (negation and yahoo span two shards each); reference LFS sha256 from tools/oolong_inventory.json (they matched
# the local downloads); a mismatch is fatal.
OOLONG_SHARD_SHA256S.update({
    "data/test-00004-of-00041.parquet": "20bbd743d5b8a9b5b83d5c5bd2fd4d63b917a365b950e75a7ac94c7b494445f6",
    "data/test-00005-of-00041.parquet": "ba085c6385e86213ce6865a11306077a7ed3f41d01c4f64c0da161ac0629bdb5",
    "data/test-00009-of-00041.parquet": "063afbe3fd321c4eec4da0d740203cc98e4a007d51a81e8b71d3ae78b9a7fb30",
    "data/test-00017-of-00041.parquet": "33b1b563d84244f25ec511699da257218e32a4ffb9fb7152b7e83d3162c7cef9",
    "data/test-00021-of-00041.parquet": "d7d93e8a281ff3996a819d8292aff9cd18d64e479684771439b0841ffcdd9003",
    "data/test-00022-of-00041.parquet": "ae9300ad4656ef73902a3f2133c9044e2d8123552cc18e83722f21cb07d885f6",
})
OOLONG_GROUP_SHARDS.update({
    ("test", "app_reviews", 131072): ["data/test-00017-of-00041.parquet"],
    ("test", "formality", 131072): ["data/test-00009-of-00041.parquet"],
    ("test", "negation", 131072): ["data/test-00004-of-00041.parquet", "data/test-00005-of-00041.parquet"],
    ("test", "yahoo", 131072): ["data/test-00021-of-00041.parquet", "data/test-00022-of-00041.parquet"],
})
DATA_INFO: dict = {}
OOLONG_IDS = [14000046, 14000025, 14000016, 14000061, 14000059,
              14000055, 14000020, 14000013, 14000031, 14000029, 14000028, 14000021, 14000019,
              14000049, 14000018, 14000041, 14000014, 14000057, 14000050, 14000052]
# Option H: 20 more of the 30 remaining trec_coarse 16K tasks, random.Random(20261026).sample(sorted remaining, 20);
# the other 10 are held out for Phase 2. Ids, seed and held-out set: tools/oolong_pick_v5.json.
OOLONG_IDS_V5_NEW = [14000022, 14000053, 14000027, 14000045, 14000023, 14000038, 14000035, 14000040, 14000017,
                     14000012, 14000048, 14000042, 14000034, 14000033, 14000039, 14000060, 14000051, 14000032,
                     14000058, 14000056]
# Depth-1 pilot: random.Random(20261027).sample(h40, 6), none of the 10 held-out tasks (tools/oolong_pick_pilot_d1.json).
OOLONG_IDS_PILOT_D1 = [14000029, 14000061, 14000031, 14000019, 14000051, 14000035]
# Long-input depth-0 pilot (EXCLUDED from every analysis; later confirmatory runs at these lengths exclude these ids):
# per length, random.Random(20261027).sample(sorted trec_coarse ids of that length, 10) (tools/oolong_pick_pilot_long.json).
OOLONG_IDS_PILOT_LONG = {
    65536: [16000212, 16000206, 16000211, 16000215, 16000241, 16000249, 16000229, 16000209, 16000217, 16000204],
    131072: [17000215, 17000209, 17000214, 17000218, 17000244, 17000252, 17000232, 17000212, 17000220, 17000207],
}
# H-131K: the 40 trec_coarse 131,072-token tasks not used in the long-input pilot, sorted (tools/oolong_pick_h131k.json).
OOLONG_IDS_H131K = [i for i in range(17000206, 17000256) if i not in OOLONG_IDS_PILOT_LONG[131072]]
# Window replication (PROPOSED 2026-11-03): 40 tasks of 8 new 16K windows (test split; 4 datasets x 2 windows x 5
# tasks), drawn by tools/window_pick.py (rule in its docstring, seed 20261103; ids, windows and answer types in
# tools/window_pick.json), in its run order (round robin over the 8 windows, so a budget cut leaves them balanced).
OOLONG_IDS_WREP = [
    914090018, 914090045, 614060029, 614060047, 414040036, 414040054, 514050018, 514050049,
    914090032, 914090054, 614060015, 614060057, 414040022, 414040040, 514050028, 514050048,
    914090016, 914090061, 614060017, 614060053, 414040026, 414040037, 514050027, 514050038,
    914090013, 914090059, 614060026, 614060042, 414040018, 414040039, 514050019, 514050039,
    914090029, 914090060, 614060018, 614060051, 414040019, 414040046, 514050015, 514050052,
]
WREP_DATASETS = {  # dataset -> its 10 task ids (two windows of 5)
    "app_reviews": [914090013, 914090016, 914090018, 914090029, 914090032,
                    914090045, 914090054, 914090059, 914090060, 914090061],
    "formality": [614060015, 614060017, 614060018, 614060026, 614060029,
                  614060042, 614060047, 614060051, 614060053, 614060057],
    "negation": [414040018, 414040019, 414040022, 414040026, 414040036,
                 414040037, 414040039, 414040040, 414040046, 414040054],
    "yahoo": [514050015, 514050018, 514050019, 514050027, 514050028,
              514050038, 514050039, 514050048, 514050049, 514050052],
}
# 131K prompt effect on new windows (PROPOSED 2026-11-06): 40 tasks of the 8 test-split windows at 131,072 tokens of the
# four window-replication datasets (2 windows x 5 tasks each), drawn by tools/b131k_pick.py (rule in its docstring, seed
# 20261107; ids, windows and answer types in tools/b131k_pick.json), in its run order (round robin over the 8 windows).
OOLONG_IDS_B131K = [
    917090040, 917090050, 617060027, 617060048, 417040026, 417040067, 517050045, 517050066,
    917090043, 917090070, 617060044, 617060050, 417040031, 417040051, 517050021, 517050062,
    917090033, 917090066, 617060023, 617060052, 417040038, 417040059, 517050023, 517050053,
    917090035, 917090055, 617060039, 617060058, 417040028, 417040066, 517050041, 517050047,
    917090022, 917090053, 617060030, 617060055, 417040030, 417040065, 517050037, 517050065,
]
B131K_DATASETS = {  # dataset -> its 10 task ids (two windows of 5)
    "app_reviews": [917090022, 917090033, 917090035, 917090040, 917090043, 917090050, 917090053, 917090055, 917090066, 917090070],
    "formality": [617060023, 617060027, 617060030, 617060039, 617060044, 617060048, 617060050, 617060052, 617060055, 617060058],
    "negation": [417040026, 417040028, 417040030, 417040031, 417040038, 417040051, 417040059, 417040065, 417040066, 417040067],
    "yahoo": [517050021, 517050023, 517050037, 517050041, 517050045, 517050047, 517050053, 517050062, 517050065, 517050066],
}
TASK_SETS = {"v2": OOLONG_IDS, "h40": OOLONG_IDS + OOLONG_IDS_V5_NEW, "pilot_d1": OOLONG_IDS_PILOT_D1,
             # lengths interleaved, so a budget cut leaves both lengths with about the same number of tasks
             "pilot_long": [i for pair in zip(*OOLONG_IDS_PILOT_LONG.values()) for i in pair],
             "h131k": OOLONG_IDS_H131K, "pilot_d1_131k": OOLONG_IDS_PILOT_LONG[131072], "wrep40": OOLONG_IDS_WREP,
             # second-model pilot (EXCLUDED, no scores): 3 wrep40 tasks drawn by tools/m8b_prepare.py (tools/m8b_pilot.json)
             "pilot8b": [414040039, 414040054, 914090018], "b131k": OOLONG_IDS_B131K}
TASK_LENGTHS = {i: 16384 for i in OOLONG_IDS + OOLONG_IDS_V5_NEW + OOLONG_IDS_PILOT_D1}
TASK_LENGTHS.update({i: n for n, ids in OOLONG_IDS_PILOT_LONG.items() for i in ids})
TASK_LENGTHS.update({i: 131072 for i in OOLONG_IDS_H131K})
TASK_LENGTHS.update({i: 16384 for i in OOLONG_IDS_WREP})
TASK_LENGTHS.update({i: 131072 for i in OOLONG_IDS_B131K})
# (split, dataset, context length) of every task id
TASK_GROUPS = {i: ("validation", "trec_coarse", n) for i, n in TASK_LENGTHS.items()
               if i not in OOLONG_IDS_WREP and i not in OOLONG_IDS_B131K}
TASK_GROUPS.update({i: ("test", ds, 16384) for ds, ids in WREP_DATASETS.items() for i in ids})
TASK_GROUPS.update({i: ("test", ds, 131072) for ds, ids in B131K_DATASETS.items() for i in ids})
assert sorted(TASK_GROUPS) == sorted(TASK_LENGTHS) and sorted(OOLONG_IDS_WREP) == sorted(i for v in WREP_DATASETS.values() for i in v)
assert sorted(OOLONG_IDS_B131K) == sorted(i for v in B131K_DATASETS.values() for i in v) and len(set(OOLONG_IDS_B131K)) == 40
assert all(TASK_GROUPS[i] in OOLONG_GROUP_SHARDS for i in TASK_GROUPS)

# H1/H2 session (PROPOSED 2026-11-05; see the comment above ATTR_RUNS_SAMPLE): the 320 new run ids (= tools/attr_runs.json
# "new_runs") plus the determinism sample; the worker keeps its task-major order (per task and seed: P, L, H1, H2).
ATTR_RUNS_NEW = [f"oolong_{t}_d0_L20000_s{s}_{a}" for t in TASK_SETS["h40"] for s in (1, 2, 3, 4) for a in ("H1", "H2")]
# Version 16 (H1/H2; APPROVED 2026-11-05) used PHASES = [
#     {"out": "attr", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "0", "arms": "P,L,H1,H2", "task_set": "h40",
#      "no_score": False, "only": ATTR_RUNS_SAMPLE + ATTR_RUNS_NEW, "reserve_s": 0},
# ]
# with KAGGLE_BUDGET_S 37800 and Qwen3-4B-Instruct-2507 (MODELS above).
# Second model, Qwen3-8B at 16K (APPROVED 2026-11-06; pre-registered in commit 2b3c65c, family "second model"). Its
# sessions are pushed from THAT commit's file, whose variants differ only in the line M8B_SESSION = "..." (sha256 of
# every variant in the pre-registration); the line now sits near MODELS above and reads "b131k" in this file:
#   "pilot"        EXCLUDED from every analysis, no scores. Phase 1: the 5 pilot runs of tools/m8b_pilot.json (depth 1
#                  on the 3 drawn wrep40 tasks, P and L on the first; seed 1), output "pilot8b/", keeps STRESS_RESERVE_S
#                  free; phase 2: the stress batch (stress_batch), output "pilot8b_stress/". Cap 5,400 s.
#   "main-i-of-k"  main session i of k (k = 2 or 3, set by the pre-registered pilot -> main rule): depth 0 arms P and L
#                  and depth 1, seeds 1-4, scored, on the i-th of k contiguous ranges of task set h40 (m8b_task_ranges),
#                  output "m8b/", default start guard (900 + 120 s). Cap 41,400 s.
# 131K prompt effect on new windows ("b131k", PROPOSED 2026-11-06): depth 0, arms Pc (P') and L, seeds 1-4, the 40
# tasks of task set b131k, scored, output "b131k/", --max-model-len 65536, R9 off, default start guard (900 + 120 s),
# cap 41,400 s; everything else as H-131K (version 10).
M8B_PILOT_RUNS = [  # tools/m8b_pilot.json "run_ids"
    "oolong_414040039_d0_L20000_s1_P", "oolong_414040039_d0_L20000_s1_L", "oolong_414040039_d1_L20000_s1",
    "oolong_414040054_d1_L20000_s1", "oolong_914090018_d1_L20000_s1",
]
M8B_SESSIONS = ("pilot", "main-1-of-2", "main-2-of-2", "main-1-of-3", "main-2-of-3", "main-3-of-3", "b131k")


def m8b_task_ranges(k: int) -> list[tuple[int, int]]:
    """k contiguous ranges of the 40 h40 tasks (sizes as equal as possible, larger first): 20/20 or 14/13/13."""
    n, out, lo = len(TASK_SETS["h40"]), [], 0
    for i in range(k):
        hi = lo + n // k + (i < n % k)
        out.append((lo, hi))
        lo = hi
    return out


def m8b_session_phases(session: str) -> tuple[list[dict], int]:
    """(PHASES, KAGGLE_BUDGET_S) of a second-model session, or of the 131K prompt-effect session ("b131k")."""
    if session == "b131k":
        return [{"out": "b131k", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "0", "arms": "Pc,L",
                 "task_set": "b131k", "no_score": False, "reserve_s": 0}], 41400
    if session == "pilot":
        return [{"out": "pilot8b", "configs": "20000:1", "depths": "0,1", "arms": "P,L", "task_set": "pilot8b",
                 "no_score": True, "only": list(M8B_PILOT_RUNS), "reserve_s": STRESS_RESERVE_S},
                {"out": "pilot8b_stress", "stress": True, "configs": "", "depths": "1", "arms": "P", "task_set": "pilot8b",
                 "no_score": True, "reserve_s": 0}], 5400
    m = re.fullmatch(r"main-([1-3])-of-([23])", session)
    if not m or int(m[1]) > int(m[2]):
        raise ValueError(f"unknown M8B_SESSION {session!r}")
    lo, hi = m8b_task_ranges(int(m[2]))[int(m[1]) - 1]
    return [{"out": "m8b", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "0,1", "arms": "P,L", "task_set": "h40",
             "task_range": f"{lo}:{hi}", "no_score": False, "reserve_s": 0}], 41400


PHASES, KAGGLE_BUDGET_S = m8b_session_phases(M8B_SESSION)

OUT = Path(os.environ.get("RLM_OUT", "/kaggle/working"))
TMP = Path(os.environ.get("RLM_TMP", "/kaggle/temp" if Path("/kaggle").exists() else "/tmp/rlm-tmp"))


# --------------------------------------------------------------------------------------
# Depth-0 system prompt: paper (arXiv 2512.24601v3) Appendix C (2) "RLM with REPL (no
# sub-calls)", adapted to this library: (i) the context-metadata line is dropped because the
# library sends its own metadata user message, (ii) FINAL()/FINAL_VAR() is replaced by the
# library's `answer` dict protocol, (iii) `{custom_tools_section}` is kept because
# build_rlm_system_prompt() calls .format() on the prompt (so literal braces are doubled).
# --------------------------------------------------------------------------------------
DEPTH0_SYSTEM_PROMPT = """You are tasked with answering a query with associated context. You can access, transform, and analyze this context interactively in a REPL environment, which you are strongly encouraged to use as much as possible. You will be queried iteratively until you provide a final answer.

The REPL environment is initialized with:
1. A `context` variable that contains extremely important information about your query. You should check the content of the `context` variable to understand what you are working with. Make sure you look through it sufficiently as you answer your query.
2. The ability to use `print()` statements to view the output of your REPL code and continue your reasoning.
3. An `answer` dict initialized to `{{"content": "", "ready": False}}` that you use to submit your final answer (see below).
{custom_tools_section}

You will only be able to see truncated outputs from the REPL environment to not overflow the context window. Use these variables as buffers to build up your final answer.
Make sure to explicitly look through the entire context in REPL before answering your query. An example strategy is to first look at the context and figure out a chunking strategy, then break up the context into smart chunks, and save information to buffers.

You can use the REPL environment to help you understand your context, especially if it is huge.

When you want to execute Python code in the REPL environment, wrap it in triple backticks with 'repl' language identifier. For example, say we want to peek at the first 10000 characters of the context:
```repl
chunk = context[:10000]
print(f"First 10000 characters of context: {{chunk}}")
```

As another example, after analyzing the context and realizing we need to search for specific topics, we can use regex to find relevant sections and maintain state through buffers:
```repl
# After finding out we need to search for "magic" and "number" in the context
import re
query_terms = ["magic", "number"]
relevant_sections = []
buffers = []

# Search for sections containing our query terms
for i, chunk in enumerate(context):
    chunk_text = str(chunk).lower()
    if any(term in chunk_text for term in query_terms):
        relevant_sections.append((i, chunk))

# Process each relevant section and print findings
for section_idx, section_content in relevant_sections:
    print(f"Found relevant section {{section_idx}} containing magic/number references:")
    print(f"Content: {{section_content[:500]}}...")  # Print first 500 chars
    buffers.append(f"Section {{section_idx}}: Contains magic/number references")

print(f"Total relevant sections found: {{len(relevant_sections)}}")
print("Summary of findings:")
for buffer in buffers:
    print(f"- {{buffer}}")
```

IMPORTANT: When you are done with the iterative process, you MUST submit your final answer from inside a ```repl``` block, and only once you have completed your task:
```repl
answer["content"] = "your final answer here"
answer["ready"] = True
```
The run ends as soon as `answer["ready"]` is True and `answer["content"]` is returned to the user. Do not set it before you have completed your task.

Think step by step carefully, plan, and execute this plan immediately in your response -- do not just say "I will do this" or "I will do that". Output to the REPL environment as much as possible. Remember to explicitly answer the original query in your final answer.
"""

# --------------------------------------------------------------------------------------
# OOLONG-synth scorer, copied verbatim (logic) from the repo's
# training/environments/oolong/oolong/env.py:16-73 at RLM_COMMIT (that module imports
# verifiers/rlm_train, so it cannot be imported here).
# --------------------------------------------------------------------------------------
COMPARISON_PHRASES = ("more common than", "less common than", "same frequency as")

_QUESTION_INSTRUCTION = (  # training/environments/oolong/oolong/env.py:82-88
    "The context contains thousands of general-knowledge questions, one per "
    "line. Each line has a User ID and a question, and each question's answer "
    "falls into one of 6 categories: 'numeric value', 'entity', 'location', "
    "'description and abstract concept', 'abbreviation', 'human being'. "
    "Answer the following aggregate question."
)


# Window replication (2026-11-03): the instruction above names trec_coarse's 6 categories and question type, so tasks of
# other datasets get this dataset-neutral counterpart (same structure; the context's own 4-line header names the task's
# label set: checked by counts for every window of the task set, LOG.md 2026-11-03). trec_coarse tasks keep the upstream text.
_INSTANCE_INSTRUCTION = (
    "The context contains a short description of a labelling task followed by many data instances, one per line. "
    "Each line has a date, a User ID and an instance, and each instance's label falls into one of the categories "
    "named in the description. Answer the following aggregate question."
)


def question_instruction(dataset: str) -> str:
    return _QUESTION_INSTRUCTION if dataset == "trec_coarse" else _INSTANCE_INSTRUCTION


def _find_comparison_phrase(output: str) -> str | None:
    out_low = output.lower()
    hits = [(out_low.rfind(p), p) for p in COMPARISON_PHRASES if p in out_low]
    return max(hits)[1] if hits else None


def _attempt_answer_parse(answer: str) -> tuple[str, str]:
    cmp = _find_comparison_phrase(answer)
    if cmp is not None:
        return cmp, "high"
    if ":" not in answer:
        if len(answer) < 20:
            return answer, "low"
        return answer.split()[-1], "low"
    cand = answer.split(":")[-1].strip().replace("*", "").replace("[", "").replace("]", "")
    if len(cand) < 20:
        return cand, "vhigh"
    return cand, "med"


def oolong_synth_score(datapoint: dict, output: str) -> float:
    import dateutil.parser

    answer = str(datapoint.get("answer", ""))
    try:
        if "datetime" in answer:
            gold = datetime.strptime(answer, "[datetime.date(%Y, %m, %d)]")
        else:
            gold = ast.literal_eval(answer)[0]
    except Exception:
        gold = answer

    trimmed, _ = _attempt_answer_parse(output)
    gold_s = str(gold)

    if str(trimmed) == gold_s:
        return 1.0
    if str(trimmed).lower() == gold_s.lower():
        return 1.0

    atype = datapoint.get("answer_type", "")
    if atype == "ANSWER_TYPE.NUMERIC":
        try:
            return 0.75 ** abs(int(gold) - int(trimmed))
        except Exception:
            return 0.0
    if atype == "ANSWER_TYPE.DATE":
        try:
            return 1.0 if dateutil.parser.parse(trimmed) == gold else 0.0
        except Exception:
            return 0.0

    if gold_s and gold_s.lower() not in [p.lower() for p in COMPARISON_PHRASES]:
        if gold_s.lower() in output.lower():
            return 1.0

    return 0.0


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------
def log(msg: str, path: Path | None = None) -> None:
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    if path is not None:
        with open(path, "a") as f:
            f.write(line + "\n")


class Timings:
    def __init__(self, path: Path):
        self.path = path
        self.rows: list[dict] = []
        self.t0 = time.time()

    @contextmanager
    def stage(self, name: str):
        row = {"stage": name, "start": time.time() - self.t0, "ok": False}
        self.rows.append(row)
        log(f"=== stage {name} start")
        try:
            yield row
            row["ok"] = True
        except BaseException as e:
            row["error"] = f"{type(e).__name__}: {e}"
            raise
        finally:
            row["secs"] = round(time.time() - self.t0 - row["start"], 1)
            row["start"] = round(row["start"], 1)
            self.path.write_text(json.dumps(self.rows, indent=2))
            log(f"=== stage {name} {'ok' if row['ok'] else 'FAILED'} in {row['secs']}s")


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    log("$ " + " ".join(cmd))
    return subprocess.run(cmd, check=True, **kw)


def http_json(url: str, payload: dict | None = None, timeout: float = 30) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


# --------------------------------------------------------------------------------------
# Bootstrap (Kaggle, system python)
# --------------------------------------------------------------------------------------
VLLM_LOCK = """aiohappyeyeballs==2.6.1
aiohttp==3.12.6
aiosignal==1.3.2
airportsdata==20250523
annotated-types==0.7.0
anyio==4.9.0
astor==0.8.1
attrs==25.3.0
blake3==1.0.5
cachetools==6.0.0
certifi==2025.4.26
charset-normalizer==3.4.2
click==8.2.1
cloudpickle==3.1.1
compressed-tensors==0.9.3
cupy-cuda12x==13.4.1
deprecated==1.2.18
depyf==0.18.0
dill==0.4.0
diskcache==5.6.3
distro==1.9.0
dnspython==2.7.0
einops==0.8.1
email-validator==2.2.0
fastapi==0.115.12
fastapi-cli==0.0.7
fastrlock==0.8.3
filelock==3.18.0
frozenlist==1.6.0
fsspec==2025.5.1
gguf==0.17.0
googleapis-common-protos==1.70.0
grpcio==1.71.0
h11==0.16.0
hf-xet==1.1.2
httpcore==1.0.9
httptools==0.6.4
httpx==0.28.1
huggingface-hub==0.32.3
idna==3.10
importlib-metadata==8.0.0
interegular==0.3.3
jinja2==3.1.6
jiter==0.10.0
jsonschema==4.24.0
jsonschema-specifications==2025.4.1
lark==1.2.2
llguidance==0.7.26
llvmlite==0.44.0
lm-format-enforcer==0.10.11
markdown-it-py==3.0.0
markupsafe==3.0.2
mdurl==0.1.2
mistral-common==1.5.6
mpmath==1.3.0
msgpack==1.1.0
msgspec==0.19.0
multidict==6.4.4
nest-asyncio==1.6.0
networkx==3.5
ninja==1.11.1.4
numba==0.61.2
numpy==2.2.6
nvidia-cublas-cu12==12.4.5.8
nvidia-cuda-cupti-cu12==12.4.127
nvidia-cuda-nvrtc-cu12==12.4.127
nvidia-cuda-runtime-cu12==12.4.127
nvidia-cudnn-cu12==9.1.0.70
nvidia-cufft-cu12==11.2.1.3
nvidia-curand-cu12==10.3.5.147
nvidia-cusolver-cu12==11.6.1.9
nvidia-cusparse-cu12==12.3.1.170
nvidia-cusparselt-cu12==0.6.2
nvidia-nccl-cu12==2.21.5
nvidia-nvjitlink-cu12==12.4.127
nvidia-nvtx-cu12==12.4.127
openai==1.79.0
opencv-python-headless==4.11.0.86
opentelemetry-api==1.26.0
opentelemetry-exporter-otlp==1.26.0
opentelemetry-exporter-otlp-proto-common==1.26.0
opentelemetry-exporter-otlp-proto-grpc==1.26.0
opentelemetry-exporter-otlp-proto-http==1.26.0
opentelemetry-proto==1.26.0
opentelemetry-sdk==1.26.0
opentelemetry-semantic-conventions==0.47b0
opentelemetry-semantic-conventions-ai==0.4.9
outlines==0.1.11
outlines-core==0.1.26
packaging==25.0
partial-json-parser==0.2.1.1.post5
pillow==11.2.1
prometheus-client==0.22.0
prometheus-fastapi-instrumentator==7.1.0
propcache==0.3.1
protobuf==4.25.8
psutil==7.0.0
py-cpuinfo==9.0.0
pycountry==24.6.1
pydantic==2.11.5
pydantic-core==2.33.2
pygments==2.19.1
python-dotenv==1.1.0
python-json-logger==3.3.0
python-multipart==0.0.20
pyyaml==6.0.2
pyzmq==26.4.0
ray==2.46.0
referencing==0.36.2
regex==2024.11.6
requests==2.32.3
rich==14.0.0
rich-toolkit==0.14.7
rpds-py==0.25.1
safetensors==0.5.3
scipy==1.15.3
sentencepiece==0.2.0
setuptools==80.9.0
shellingham==1.5.4
six==1.17.0
sniffio==1.3.1
starlette==0.46.2
sympy==1.13.1
tiktoken==0.9.0
tokenizers==0.21.1
torch==2.6.0
torchaudio==2.6.0
torchvision==0.21.0
tqdm==4.67.1
transformers==4.51.3
triton==3.2.0
typer==0.16.0
typing-extensions==4.13.2
typing-inspection==0.4.1
urllib3==2.4.0
uvicorn==0.34.3
uvloop==0.21.0
vllm==0.8.5.post1
watchfiles==1.0.5
websockets==15.0.1
wrapt==1.17.2
xformers==0.0.29.post2
xgrammar==0.1.18
yarl==1.20.0
zipp==3.22.0
"""
RLM_LOCK = """annotated-types==0.8.0
anthropic==1.15.0
anyio==4.15.1
cached-property==2.0.1
certifi==2026.10.18
cffi==2.1.1
charset-normalizer==3.5.2
click==8.5.0
cryptography==50.0.2
distro==1.9.0
docstring-parser==0.18.0
filelock==4.2.4
fsspec==2026.9.0
google-auth==2.62.0
google-genai==2.31.0
h11==0.16.0
hf-xet==1.7.0
httpcore==1.0.9
httpcore2==2.14.0
httpx==0.28.1
httpx2==2.14.0
huggingface-hub==2.2.0
idna==3.20
iniconfig==2.3.1
jiter==0.17.0
markdown-it-py==4.2.0
mdurl==0.1.2
openai==3.35.1
opentelemetry-api==1.45.1
packaging==26.3
pluggy==1.7.0
portkey-ai==2.3.4
pyarrow==26.0.0
pyasn1==0.6.4
pyasn1-modules==0.4.2
pycparser==3.11
pydantic==2.14.1
pydantic-core==2.50.1
pygments==2.21.0
pytest==9.1.1
python-dateutil==2.9.0.post0
python-dotenv==1.2.4
pyyaml==6.0.3
requests==2.34.2
rich==15.0.0
rlms @ git+https://github.com/alexzhang13/rlm@d04208afbad29ca675ab13478c40ee8bebc84bfe
six==1.17.0
sniffio==1.3.1
tenacity==9.1.4
tqdm==4.70.1
truststore==0.10.5
types-requests==2.33.0.20261006
typing-extensions==4.16.0
typing-inspection==0.4.4
urllib3==2.8.0
websockets==16.1.1
"""


def own_source_path() -> Path:
    """Copy this script to TMP so the worker venv can run it (Kaggle's script path is not documented)."""
    dst = TMP / "run_rlm.py"
    src = globals().get("__file__")
    if src and Path(src).is_file():
        shutil.copy(src, dst)
    else:
        import inspect

        dst.write_text(inspect.getsource(sys.modules[__name__]))
    return dst


def start_vllm(vllm_py: Path, model_dir: Path, served: str, tp: int, log_path: Path,
               max_model_len: int = MAX_MODEL_LEN, wait_s: int = 1500):
    cmd = [
        str(vllm_py), "-m", "vllm.entrypoints.openai.api_server",
        "--model", str(model_dir), "--served-model-name", served,
        "--dtype", "half", "--tensor-parallel-size", str(tp),
        "--max-model-len", str(max_model_len), "--gpu-memory-utilization", "0.90",
        "--port", str(PORT), "--seed", "0",
    ]
    # v1-v4 ran with --disable-log-requests; per-request logging lets received / aborted / completed
    # requests be counted (HANDOFF.md section 3). The log then holds prompt prefixes (dataset text):
    # never commit it (docs/data-and-privacy.md).
    cmd += ["--max-log-len", "80"] if VLLM_LOG_REQUESTS else ["--disable-log-requests"]
    log("$ " + " ".join(cmd))
    fh = open(log_path, "w")
    proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT)
    deadline = time.time() + wait_s
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"vLLM exited with code {proc.returncode}; see {log_path.name}")
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5)
            return proc
        except Exception:
            time.sleep(5)
    proc.terminate()
    raise RuntimeError(f"vLLM did not become healthy within {wait_s} s")


def _vllm_memory_lines(log_path: Path) -> dict:
    """KV-cache and memory lines that vLLM 0.8.5 (V0) prints at start-up (see outputs/v4/vllm_*.log)."""
    info: dict = {}
    try:
        text = log_path.read_text(errors="ignore")
    except OSError:
        return info
    for pat, key in ((r"model weights take ([\d.]+)GiB", "weights_gib"),
                     (r"activation peak memory takes ([\d.]+)GiB", "activation_peak_gib"),
                     (r"reserved for KV Cache is (-?[\d.]+)GiB", "kv_cache_gib"),
                     (r"# cuda blocks: (\d+)", "gpu_blocks"),
                     (r"Maximum concurrency for (\d+) tokens per request: ([\d.]+)x", "max_concurrency")):
        m = re.findall(pat, text)
        if m:
            info[key] = m[-1]
    errs = [l.strip()[-300:] for l in text.splitlines() if re.search(r"Error|error:|larger than|exceeds|out of memory", l)]
    if errs:
        info["error_lines"] = errs[-5:]
    return info


def _gpu_memory() -> list[str]:
    try:
        q = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"],
                           capture_output=True, text=True, timeout=60)
        return q.stdout.strip().splitlines()
    except Exception as e:
        return [f"nvidia-smi failed: {type(e).__name__}"]


def _filler(n_chars: int, seed: int = 0) -> str:
    """Generated filler text (random lowercase words; no dataset text)."""
    rnd = random.Random(seed)
    words, total = [], 0
    while total < n_chars:
        w = "".join(rnd.choices(string.ascii_lowercase, k=rnd.randint(2, 9)))
        words.append(w)
        total += len(w) + 1
    return " ".join(words)[:n_chars]


def _prefill(served: str, text: str, timeout: float = 1200) -> dict:
    t0 = time.time()
    try:
        resp = http_json(f"http://127.0.0.1:{PORT}/v1/chat/completions",
                         {"model": served, "messages": [{"role": "user", "content": text}], "temperature": 0,
                          "max_tokens": 1, "chat_template_kwargs": {"enable_thinking": False}}, timeout=timeout)
        return {"ok": True, "secs": round(time.time() - t0, 2),
                "prompt_tokens": (resp.get("usage") or {}).get("prompt_tokens"), "chars": len(text)}
    except Exception as e:
        body = ""
        if hasattr(e, "read"):
            try:
                body = e.read().decode(errors="ignore")[:300]
            except Exception:
                pass
        return {"ok": False, "secs": round(time.time() - t0, 2), "chars": len(text),
                "error": f"{type(e).__name__}: {e}"[:300], "body": body}


def memory_check(vllm_py: Path, mdir: Path, served: str, tp: int, lengths: list[int]) -> list[dict]:
    """Restart vLLM at each --max-model-len; record start-up, KV cache / GPU memory, and the time of one
    prefill of generated filler text near the length (calibrated tokens per character). Failures are recorded."""
    results = []
    for L in lengths:
        r: dict = {"max_model_len": L}
        lp = OUT / f"vllm_memcheck_{L}.log"
        t0, proc = time.time(), None
        try:
            proc = start_vllm(vllm_py, mdir, served, tp, lp, max_model_len=L, wait_s=900)
            r.update(started=True, start_secs=round(time.time() - t0, 1))
        except Exception as e:
            r.update(started=False, start_secs=round(time.time() - t0, 1), error=f"{type(e).__name__}: {e}"[:300])
        r["vllm"] = _vllm_memory_lines(lp)
        r["gpu_memory_used_total_mib"] = _gpu_memory()
        if r["started"]:
            cal = _prefill(served, _filler(20000, seed=1))
            r["calibration"] = cal
            ratio = (cal.get("prompt_tokens") or 0) / cal["chars"] if cal.get("ok") and cal.get("prompt_tokens") else 0.3
            target_tokens = L - 256
            r["prefill"] = _prefill(served, _filler(int(target_tokens / ratio), seed=2))
            r["prefill"]["target_tokens"] = target_tokens
            r["gpu_memory_after_prefill_mib"] = _gpu_memory()
        stop(proc)
        results.append(r)
        log(f"memcheck {L}: started={r['started']} prefill={r.get('prefill', {}).get('ok')}")
        time.sleep(10)
    return results


def think_tag_count(text) -> int:
    return sum(str(text or "").count(t) for t in THINK_TAGS)


def sanity_check(served: str, port: int = PORT) -> dict:
    """Detect broken fp16 numerics (NaN -> empty/garbage output) before spending time on tasks. Second model: the reply
    must hold no think tag (fatal), and with THINK_CONTROL one more request with enable_thinking true must show a tag
    (positive control: tags would be visible; fatal if not). Only tag counts and usage of the control are kept."""
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    msgs = [{"role": "user", "content": "What is 17 + 25? Reply with only the number."}]
    resp = http_json(url, {"model": served, "messages": msgs, "temperature": 0, "max_tokens": 32,
                           "chat_template_kwargs": {"enable_thinking": False}}, timeout=300)
    text = resp["choices"][0]["message"]["content"] or ""
    out = {"reply": text, "usage": resp.get("usage"), "think_tags_reply": think_tag_count(text)}
    if "42" not in text:
        raise RuntimeError(f"sanity check failed (possible fp16 NaN/garbage): {text!r}")
    if out["think_tags_reply"]:
        raise RuntimeError(f"sanity check failed: {out['think_tags_reply']} think tag(s) in a non-thinking reply")
    if THINK_CONTROL:
        c = http_json(url, {"model": served, "messages": msgs, "temperature": 0, "max_tokens": 16,
                            "chat_template_kwargs": {"enable_thinking": True}}, timeout=300)
        out["think_control"] = {"think_tags": think_tag_count(c["choices"][0]["message"]["content"]), "usage": c.get("usage")}
        if not out["think_control"]["think_tags"]:
            raise RuntimeError("positive control failed: no think tag with enable_thinking true (a tag would not be visible)")
    return out


def stop(proc) -> None:
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()


def worker_phases() -> list[dict]:
    """PHASES, or one phase from the SWEEP_* settings when PHASES is empty (versions 1-9)."""
    return PHASES or [{"out": "", "configs": SWEEP_CONFIGS, "depths": SWEEP_DEPTHS, "arms": SWEEP_ARMS,
                       "task_set": TASK_SET, "no_score": NO_SCORE, "reserve_s": 0}]


def worker_cmd(ph: dict, python: str, script: str, base_url: str, served: str, deadline: float) -> list[str]:
    return [python, script, "--worker", "--base-url", base_url, "--model", served,
            "--out", str(OUT / ph["out"]) if ph["out"] else str(OUT), "--deadline", str(deadline),
            "--configs", ph["configs"], "--depths", ph["depths"], "--arms", ph["arms"],
            "--task-set", ph["task_set"]] + (["--no-score"] if ph["no_score"] else []) + \
        (["--only-run-ids", ",".join(ph["only"])] if ph.get("only") else []) + \
        (["--start-guard-s", str(ph["start_guard_s"])] if ph.get("start_guard_s") else []) + \
        (["--oracle"] if ph.get("oracle") else []) + \
        (["--oracle-q", str(ph["oracle_q"])] if ph.get("oracle_q") is not None else []) + \
        (["--task-range", ph["task_range"]] if ph.get("task_range") else []) + \
        (["--stress"] if ph.get("stress") else [])


def bootstrap() -> int:
    t_start = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    tm = Timings(OUT / "timings.json")
    env: dict = {"rlm_commit": RLM_COMMIT, "python": sys.version, "started": datetime.now().isoformat(),
                 "max_model_len": MAX_MODEL_LEN, "rerun_session": RERUN_SESSION,
                 "phase_runs": [len(ph.get("only") or []) for ph in worker_phases()],
                 "phase_oracle": [bool(ph.get("oracle")) for ph in worker_phases()],
                 "phase_oracle_q": [ph.get("oracle_q") for ph in worker_phases()],
                 "m8b_session": M8B_SESSION, "kaggle_budget_s": KAGGLE_BUDGET_S,
                 "r9": {"on": R9_ON, "subcall_socket_timeout_s": SOCKET_TIMEOUT_RECORDED, "client_timeout_s": CLIENT_TIMEOUT_S},
                 "think_control": THINK_CONTROL}

    with tm.stage("env"):
        smi = subprocess.run(["nvidia-smi"], capture_output=True, text=True)
        env["nvidia_smi"] = smi.stdout
        print(smi.stdout)
        gpus = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip().splitlines()
        env["gpus"] = gpus
        env["disk_free_gb_tmp"] = round(shutil.disk_usage(TMP).free / 1e9, 1)
        env["disk_free_gb_out"] = round(shutil.disk_usage(OUT).free / 1e9, 1)
        (OUT / "env.json").write_text(json.dumps(env, indent=2))
    tp = max(1, len(gpus))

    with tm.stage("internet"):
        urllib.request.urlopen("https://huggingface.co", timeout=20)

    vllm_env, rlm_env = TMP / "vllm-env", TMP / "rlm-env"
    with tm.stage("install"):
        run([sys.executable, "-m", "pip", "install", "-q", "uv"])
        (TMP / "vllm-lock.txt").write_text(VLLM_LOCK)
        (TMP / "rlm-lock.txt").write_text(RLM_LOCK)
        for venv, lock in ((vllm_env, "vllm-lock.txt"), (rlm_env, "rlm-lock.txt")):
            run([sys.executable, "-m", "uv", "venv", str(venv), "--python", "3.12", "-q"])
            run([sys.executable, "-m", "uv", "pip", "install", "-q", "--python", str(venv / "bin/python"),
                 "-r", str(TMP / lock)])
            frz = subprocess.run([sys.executable, "-m", "uv", "pip", "freeze", "--python", str(venv / "bin/python")],
                                 capture_output=True, text=True).stdout
            (OUT / f"freeze_{venv.name}.txt").write_text(frz)

    script = own_source_path()
    proc, served, errors = None, None, []
    for repo, name, revision in MODELS:
        try:
            with tm.stage(f"download:{name}") as row:
                row["revision"] = revision
                mdir = TMP / "models" / name
                run([str(rlm_env / "bin/python"), "-c",
                     "import sys; from huggingface_hub import snapshot_download; "
                     "snapshot_download(sys.argv[1], local_dir=sys.argv[2], revision=sys.argv[3], "
                     "allow_patterns=['*.json','*.safetensors','*.txt','*.model','tokenizer*'])",
                     repo, str(mdir), revision])
            with tm.stage(f"vllm_start:{name}"):
                proc = start_vllm(vllm_env / "bin/python", mdir, name, tp, OUT / f"vllm_{name}.log")
            with tm.stage(f"sanity:{name}") as row:
                row.update(sanity_check(name))
            served = name
            break
        except Exception as e:
            errors.append(f"{name}: {type(e).__name__}: {e}")
            log(f"model {name} failed: {e}")
            stop(proc)
            proc = None
            shutil.rmtree(TMP / "models" / name, ignore_errors=True)
    env["model_errors"] = errors
    env["served_model"] = served
    (OUT / "env.json").write_text(json.dumps(env, indent=2))
    if served is None:
        log("no model could be served; stopping")
        return 3

    try:
        reserve = MEMCHECK_RESERVE_S if MEMCHECK_LENGTHS else 0
        for ph in worker_phases():
            # a failed phase is logged and the next phase still runs
            with tm.stage("worker" + (f":{ph['out']}" if ph["out"] else "")) as row:
                remaining = KAGGLE_BUDGET_S - (time.time() - t_start) - 300 - reserve - ph["reserve_s"]  # 5 min to save
                row["deadline_in_s"] = round(remaining, 1)
                try:
                    run(worker_cmd(ph, str(rlm_env / "bin/python"), str(script), f"http://127.0.0.1:{PORT}/v1", served,
                                   time.time() + remaining), timeout=remaining + 120)
                except Exception as e:
                    row["error"] = f"{type(e).__name__}: {e}"[:500]
                    log(f"phase {ph['out'] or 'main'} failed: {row['error']}")
        if MEMCHECK_LENGTHS:
            with tm.stage("memcheck") as row:
                stop(proc)
                proc = None
                mc = memory_check(vllm_env / "bin/python", TMP / "models" / served, served, tp, MEMCHECK_LENGTHS)
                (OUT / "memcheck.json").write_text(json.dumps(mc, indent=2))
                row["lengths"] = MEMCHECK_LENGTHS
    finally:
        stop(proc)
        env["finished"] = datetime.now().isoformat()
        env["total_secs"] = round(time.time() - t_start, 1)
        (OUT / "env.json").write_text(json.dumps(env, indent=2))
    return 0


# --------------------------------------------------------------------------------------
# Worker (rlms venv)
# --------------------------------------------------------------------------------------
_SUBCALLS: list[dict] = []
_SUBCALLS_LOCK = threading.Lock()


def _n_failed(results) -> int:
    """Sub-call returns that are library error strings ("Error: ..."), counted as failed."""
    return sum(isinstance(r, str) and r.startswith("Error:") for r in results)


_SUBCALL_EXC: list[dict] = []  # exceptions seen on the sub-call path (socket to the handler, client calls, handler)


def _error_summary(events: list[dict]) -> list[dict]:
    """Aggregate error events to (where, exception type, first 200 characters of the text) with counts."""
    from collections import Counter

    c = Counter((e.get("where", ""), e.get("exc_type", ""), (e.get("text") or "")[:200]) for e in events)
    return [{"where": w, "exc_type": x, "text": s, "count": n} for (w, x, s), n in sorted(c.items())]


@contextmanager
def subcall_error_capture():
    """Since 2026-10-27: record the error of every failed sub-call (exception type and the first 200 characters of the
    error text; never the prompt). Runtime wrappers that re-raise unchanged, so the library's behaviour is not altered:
    rlm.core.comms_utils.socket_request (REPL -> handler socket), OpenAIClient.completion / .acompletion (handler ->
    server), LMRequestHandler._handle_batched / _handle_single (whole-request failures inside the handler)."""
    import rlm.core.comms_utils as cu
    import rlm.core.lm_handler as lh
    from rlm.clients.openai import OpenAIClient

    def note(where, e):
        with _SUBCALLS_LOCK:
            _SUBCALL_EXC.append({"where": where, "exc_type": type(e).__name__, "text": str(e)[:200]})

    orig = {"sock": cu.socket_request, "comp": OpenAIClient.completion, "acomp": OpenAIClient.acompletion,
            "hb": lh.LMRequestHandler._handle_batched, "hs": lh.LMRequestHandler._handle_single}

    def socket_request(*a, **k):
        try:
            return orig["sock"](*a, **k)
        except Exception as e:
            note("socket_request", e)
            raise

    def completion(self, *a, **k):
        try:
            return orig["comp"](self, *a, **k)
        except Exception as e:
            note("client.completion", e)
            raise

    async def acompletion(self, *a, **k):
        try:
            return await orig["acomp"](self, *a, **k)
        except Exception as e:
            note("client.acompletion", e)
            raise

    def handle_batched(self, *a, **k):
        try:
            return orig["hb"](self, *a, **k)
        except Exception as e:
            note("handler.batched", e)
            raise

    def handle_single(self, *a, **k):
        try:
            return orig["hs"](self, *a, **k)
        except Exception as e:
            note("handler.single", e)
            raise

    cu.socket_request = socket_request
    OpenAIClient.completion, OpenAIClient.acompletion = completion, acompletion
    lh.LMRequestHandler._handle_batched, lh.LMRequestHandler._handle_single = handle_batched, handle_single
    _SUBCALL_EXC.clear()
    try:
        yield _SUBCALL_EXC
    finally:
        cu.socket_request = orig["sock"]
        OpenAIClient.completion, OpenAIClient.acompletion = orig["comp"], orig["acomp"]
        lh.LMRequestHandler._handle_batched, lh.LMRequestHandler._handle_single = orig["hb"], orig["hs"]


def _record_errors(rec: dict, outputs: list, exc_before: int) -> None:
    """Attach to a sub-call record: the exceptions noted during the call, and the returned "Error:" strings
    (first 200 characters; these are library messages, not prompts)."""
    with _SUBCALLS_LOCK:
        new = list(_SUBCALL_EXC[exc_before:])
    errs = [o for o in outputs if isinstance(o, str) and o.startswith("Error:")]
    if errs or new:
        rec["error_strings"] = _error_summary([{"where": "returned", "text": o} for o in errs])
        rec["error_exceptions"] = _error_summary(new)


class OracleTable:
    """Context questions and gold labels of one task, for the oracle sub-call experiment (detection rule as in
    tools/strategy_analysis.py). Holds dataset text in memory only; nothing of it is written to any output."""

    def __init__(self, context: str, labelled: str):
        qs = sorted({l.split(ORACLE_MARKER, 1)[1].strip() for l in context.splitlines() if ORACLE_MARKER in l} - {""})
        self.questions = [q for q in qs if len(q) >= ORACLE_MIN_Q]
        self.idx: dict[str, list[int]] = {}
        for i, q in enumerate(self.questions):
            self.idx.setdefault(q[:ORACLE_KEY], []).append(i)
        self.gold: dict[str, str | None] = {}
        seen: dict[str, str] = {}
        for l in labelled.splitlines():
            if ORACLE_MARKER in l and "|| Label:" in l:
                q = l.split(ORACLE_MARKER, 1)[1].rsplit("|| Label:", 1)[0].strip()
                lab = l.rsplit("|| Label:", 1)[1].strip()
                if q in seen and seen[q] != lab:
                    self.gold[q] = None
                else:
                    seen[q] = lab
                    self.gold.setdefault(q, lab)

    @staticmethod
    def prompt_text(prompt) -> str:
        """Prompt as text, as tools/strategy_analysis.py reads it from a trajectory (message lists joined by lines)."""
        def msg_text(m):
            c = m.get("content") if isinstance(m, dict) else m
            if isinstance(c, str):
                return c
            try:
                return json.dumps(c)
            except (TypeError, ValueError):
                return str(c)
        return "\n".join(msg_text(x) for x in prompt) if isinstance(prompt, list) else msg_text({"content": prompt})

    def hits(self, text: str) -> list[int]:
        hit = set()
        for p in range(len(text) - ORACLE_KEY + 1):
            for i in self.idx.get(text[p:p + ORACLE_KEY], ()):
                if i not in hit and text.startswith(self.questions[i], p):
                    hit.add(i)
        return sorted(hit)

    def answer(self, prompt) -> tuple[str | None, str]:
        """(gold label, "oracle") if the prompt contains exactly one context question with a gold label;
        (None, "no_gold") if it contains exactly one without one; (None, "") otherwise."""
        h = self.hits(self.prompt_text(prompt))
        if len(h) != 1:
            return None, ""
        lab = self.gold.get(self.questions[h[0]])
        return (lab, "oracle") if lab is not None else (None, "no_gold")


class NoisyOracle:
    """OracleTable answers made noisy for one run (noisy-oracle experiment). For a prompt the table answers with a gold
    label, the reply is that label with probability q and otherwise a wrong label drawn with the gold label's row of
    NOISY_CONFUSION. Both draws come from sha256(task id, seed, question), so they are fixed per (task, question, seed): a
    repeated question gets the same answer within a run, and the correct questions at q = 0.73 are a subset of those at
    q = 0.90 (same draws). The reply is a bare label in every case. In memory only; nothing is written."""
    noisy = True

    def __init__(self, table: "OracleTable", task_id: str, seed, q: float, labels: list[str], weights: list[list[int]]):
        if not 0.0 < q < 1.0:
            raise ValueError("NoisyOracle needs 0 < q < 1")
        if len(labels) != len(weights) or any(len(w) != len(labels) or w[i] != 0 for i, w in enumerate(weights)):
            raise ValueError("NOISY_CONFUSION does not fit the label set")
        self.table, self.task_id, self.seed, self.q = table, task_id, seed, q
        self.labels, self.weights, self.li = labels, weights, {lab: i for i, lab in enumerate(labels)}

    def draws(self, question: str) -> tuple[float, float]:
        import hashlib
        d = hashlib.sha256(f"{self.task_id}\x1f{self.seed}\x1f{question}".encode()).digest()
        return int.from_bytes(d[:8], "big") / 2 ** 64, int.from_bytes(d[8:16], "big") / 2 ** 64

    def answer(self, prompt) -> tuple[str | None, str]:
        """(gold label, "oracle"), (wrong label, "oracle_wrong"), (None, "no_gold") or (None, "")."""
        t = self.table
        h = t.hits(t.prompt_text(prompt))
        if len(h) != 1:
            return None, ""
        q_text = t.questions[h[0]]
        gold = t.gold.get(q_text)
        if gold is None:
            return None, "no_gold"
        u1, u2 = self.draws(q_text)
        if u1 < self.q:
            return gold, "oracle"
        w = self.weights[self.li[gold]]
        x, acc = u2 * sum(w), 0
        for j, wj in enumerate(w):
            acc += wj
            if wj and x < acc:
                return self.labels[j], "oracle_wrong"
        return self.labels[max(j for j, wj in enumerate(w) if wj)], "oracle_wrong"


@contextmanager
def instrument_subcalls(block: bool, split: bool = False, oracle: "OracleTable | None" = None):
    """Runtime wrapper around LocalREPL's sub-LM entry points (no library file is edited).

    block=True  (depth 0): the call is refused with an error string and recorded.
    block=False (depth 1): the call goes through and is recorded with completed / failed counts.
    split=True  (depth 1, DEPTH1_PATCHES): llm_query_batched calls above SUBCALL_BATCH_MAX prompts are
                sent as consecutive chunks of at most SUBCALL_BATCH_MAX; results keep the input order.
    oracle      (depth 1, oracle sub-call experiment): a prompt with exactly one context question is answered with its
                gold label (plain label string) without calling the sub-model; the other prompts of a batch go to the
                sub-model as usual (split as above) and the results keep the input order. Records hold counts only
                ("oracle": answered by the oracle, "oracle_no_gold": one question without a gold label, sent on; with a
                NoisyOracle also "oracle_wrong": answered with a wrong label, included in "oracle").
                Oracle replies are not in the library's rlm_calls (they never reach the handler).
    rlm_query/rlm_query_batched fall back to these at max_depth=1, so they are covered too.
    """
    from rlm.environments.local_repl import LocalREPL

    orig_single, orig_batched = LocalREPL._llm_query, LocalREPL._llm_query_batched
    msg = "Error: sub-LM calls are disabled in this configuration (no sub-calls)."

    def single(self, prompt, model=None):
        rec = {"kind": "llm_query", "n": 1, "prompt_chars": len(str(prompt)), "blocked": block,
               "prompts": [str(prompt)] if block else []}
        with _SUBCALLS_LOCK:
            _SUBCALLS.append(rec)
        if block:
            return msg
        if oracle is not None:
            lab, how = oracle.answer(prompt)
            rec["oracle"], rec["oracle_no_gold"] = int(how in ("oracle", "oracle_wrong")), int(how == "no_gold")
            if getattr(oracle, "noisy", False):
                rec["oracle_wrong"] = int(how == "oracle_wrong")
            if lab is not None:
                rec["failed"] = rec["completed"] = 0
                return lab
        exc_before = len(_SUBCALL_EXC)
        out = orig_single(self, prompt, model)
        rec["failed"] = _n_failed([out])
        rec["completed"] = 1 - rec["failed"]
        _record_errors(rec, [out], exc_before)
        return out

    def batched(self, prompts, model=None):
        prompts = list(prompts)
        rec = {"kind": "llm_query_batched", "n": len(prompts),
               "prompt_chars": sum(len(str(p)) for p in prompts), "blocked": block,
               "prompts": [str(p) for p in prompts] if block else []}
        with _SUBCALLS_LOCK:
            _SUBCALLS.append(rec)
        if block:
            return [msg] * len(prompts)
        answers: dict[int, str] = {}
        if oracle is not None:
            how = []
            for i, p in enumerate(prompts):
                lab, h = oracle.answer(p)
                how.append(h)
                if lab is not None:
                    answers[i] = lab
            rec["oracle"], rec["oracle_no_gold"] = len(answers), how.count("no_gold")
            if getattr(oracle, "noisy", False):
                rec["oracle_wrong"] = how.count("oracle_wrong")
        rest = [p for i, p in enumerate(prompts) if i not in answers]
        exc_before = len(_SUBCALL_EXC)
        if not rest and answers:  # every prompt answered by the oracle (without the oracle: unchanged path)
            sub = []
        elif split and len(rest) > SUBCALL_BATCH_MAX:
            chunks = [rest[i:i + SUBCALL_BATCH_MAX] for i in range(0, len(rest), SUBCALL_BATCH_MAX)]
            sub = []
            for ch in chunks:
                sub += orig_batched(self, ch, model)
            rec["chunks"] = [len(ch) for ch in chunks]
        else:
            sub = orig_batched(self, rest, model)
        rec["failed"] = _n_failed(sub)
        rec["completed"] = len(sub) - rec["failed"]
        _record_errors(rec, sub, exc_before)
        if not answers:
            return sub
        it = iter(sub)
        return [answers[i] if i in answers else next(it) for i in range(len(prompts))]

    LocalREPL._llm_query, LocalREPL._llm_query_batched = single, batched
    _SUBCALLS.clear()
    try:
        yield _SUBCALLS
    finally:
        LocalREPL._llm_query, LocalREPL._llm_query_batched = orig_single, orig_batched


_TB_FRAME = re.compile(r'^  File "[^"]*/asyncio/[^"/]+\.py", line \d+, in \S+$')


def filter_eventloop_tracebacks(stderr: str) -> tuple[str, list[str], int]:
    """R4 rule (approved 2026-10-27): remove from REPL stderr only blocks that end with the line
    "RuntimeError: Event loop is closed" and contain only asyncio frames, i.e. a "Traceback (most recent call
    last):" header (optionally preceded by one "Exception ignored in: ..." line), then only `File ".../asyncio/..."`
    frame lines and their 4-space-indented source lines. Any other line (a frame outside asyncio, another
    message) makes the block ineligible. Returns (new stderr, removed blocks, number of event-loop tracebacks kept)."""
    lines = stderr.split("\n")
    remove, removed, kept = set(), [], 0
    for i, line in enumerate(lines):
        if line != EVENT_LOOP_TRACEBACK:
            continue
        j, frames, ok = i - 1, 0, False
        while j >= 0:
            l = lines[j]
            if l == "Traceback (most recent call last):":
                ok = frames > 0
                break
            if _TB_FRAME.match(l):
                frames += 1
            elif not (l.startswith("    ") and l.strip()):
                break
            j -= 1
        if ok and j > 0 and lines[j - 1].startswith("Exception ignored in: "):
            j -= 1
        if ok and not (set(range(j, i + 1)) & remove):
            remove |= set(range(j, i + 1))
            removed.append("\n".join(lines[j:i + 1]))
        else:
            kept += 1
    new = "\n".join(l for k, l in enumerate(lines) if k not in remove)
    return new, removed, kept


@contextmanager
def eventloop_stderr_filter(enabled: bool):
    """Runtime wrapper around LocalREPL.execute_code applying filter_eventloop_tracebacks to each code block's
    stderr, before the root model sees it and before the library counts the turn as an error. A traceback is
    removed only if no sub-call failed during that code block; every removal is logged (code-block index, size,
    sha256 prefix) and tracebacks left in place are counted."""
    import hashlib
    from rlm.environments.local_repl import LocalREPL

    orig = LocalREPL.execute_code
    events: list[dict] = []
    state = {"n": 0}

    def patched(self, code):
        before = len(_SUBCALLS)
        res = orig(self, code)
        state["n"] += 1
        stderr = res.stderr or ""
        if EVENT_LOOP_TRACEBACK in stderr:
            new_calls = _SUBCALLS[before:]
            failed = sum(r.get("failed", 0) for r in new_calls)
            batched = sum(r["kind"] == "llm_query_batched" for r in new_calls)
            new, removed, kept = filter_eventloop_tracebacks(stderr)
            if removed and failed == 0:
                res.stderr = new
                for b in removed:
                    events.append({"code_block": state["n"], "action": "removed", "chars": len(b),
                                   "sha256": hashlib.sha256(b.encode()).hexdigest()[:16], "batched_calls": batched})
            elif removed:
                kept += len(removed)
            if kept:
                events.append({"code_block": state["n"], "action": "kept", "count": kept,
                               "reason": "subcall_failed" if failed else "not_pure_asyncio", "batched_calls": batched})
        return res

    if enabled:
        LocalREPL.execute_code = patched
    try:
        yield events
    finally:
        LocalREPL.execute_code = orig


METADATA_SUBCALL_SENTENCE = " Each sub-LLM call can handle roughly ~100k tokens at once."  # rlm/utils/prompts.py:235
# Arm H1 (PROPOSED 2026-11-05): the read-budget paragraph of the library prompt (rlm/utils/prompts.py:138 at RLM_COMMIT),
# taken from the installed library at run time and checked by its sha256, so a different library text aborts the run.
H1_PARAGRAPH_START = "REPL outputs over ~20K characters are truncated"
H1_PARAGRAPH_SHA256 = "aa879f69ab0ab02a9719fdf047824e22aa2b9876104f3958223fe41dda76cb54"


def h1_system_prompt() -> str:
    """Arm H1: arm P's system prompt (DEPTH0_SYSTEM_PROMPT) with the library's read-budget paragraph appended after one
    blank line. The paragraph contains no braces, so the library's .format() call leaves it unchanged."""
    import hashlib
    from rlm.utils.prompts import RLM_SYSTEM_PROMPT

    lines = [l for l in RLM_SYSTEM_PROMPT.splitlines() if l.startswith(H1_PARAGRAPH_START)]
    if len(lines) != 1 or hashlib.sha256(lines[0].encode()).hexdigest() != H1_PARAGRAPH_SHA256:
        raise RuntimeError("arm H1: library read-budget paragraph not found or changed")
    if "{" in lines[0] or "}" in lines[0]:
        raise RuntimeError("arm H1: paragraph contains braces")
    return DEPTH0_SYSTEM_PROMPT + "\n" + lines[0] + "\n"


@contextmanager
def metadata_without_subcall_sentence(enabled: bool):
    """Arm P' (2026-10-27): remove exactly the sentence "Each sub-LLM call can handle roughly ~100k tokens at once."
    from the library's metadata user message (built by build_rlm_system_prompt, bound in rlm.core.rlm at import).
    Runtime patch only; aborts if the sentence is not found, so the patch cannot silently do nothing."""
    import rlm.core.rlm as core

    orig = core.build_rlm_system_prompt

    def patched(*a, **k):
        msgs = orig(*a, **k)
        content = msgs[1]["content"]
        if METADATA_SUBCALL_SENTENCE not in content:
            raise RuntimeError("arm P': metadata sentence not found; the patch would be a no-op")
        msgs[1] = {**msgs[1], "content": content.replace(METADATA_SUBCALL_SENTENCE, "", 1)}
        return msgs

    if enabled:
        core.build_rlm_system_prompt = patched
    try:
        yield
    finally:
        core.build_rlm_system_prompt = orig


@contextmanager
def truncation_limit(limit: int):
    """Runtime override of the per-block REPL output cap seen by the root model (no library file edited).

    rlm/core/rlm.py binds `format_iteration` at import (rlm.py:27-30) and calls it once per turn with
    the default `max_character_length=20000` (rlm.py:456, parsing.py:26). Rebinding the name in the
    `rlm.core.rlm` module makes that call use `limit`; truncation itself is still the library's code
    (head kept, then "... + [N chars...]"). Per block and turn the runner records the raw stdout length
    (`stdout_chars`), the formatted length before the cut (`block_chars`; the library cuts this one: stdout,
    stderr and the list of REPL variable names), the length after the cut (`shown_block_chars`) and whether the
    cut applied (`truncated`).
    """
    import rlm.core.rlm as core
    from rlm.utils import parsing

    orig = core.format_iteration
    seen: list[dict] = []

    def patched(iteration, max_character_length: int = limit):
        lens = [len(parsing.format_execution_result(cb.result)) for cb in iteration.code_blocks]
        msgs = orig(iteration, max_character_length=max_character_length)
        c = max_character_length
        seen.append({"stdout_chars": [len(cb.result.stdout or "") for cb in iteration.code_blocks],
                     "block_chars": lens, "truncated": [n > c for n in lens],
                     "shown_block_chars": [n if n <= c else c + len(f"... + [{n - c} chars...]") for n in lens],
                     "shown_chars": len(msgs[1]["content"]) if len(msgs) > 1 else 0})
        return msgs

    core.format_iteration = patched
    try:
        yield seen
    finally:
        core.format_iteration = orig


def is_context_overflow(error_text: str) -> bool:
    """vLLM's OpenAI server answers HTTP 400 "This model's maximum context length is N tokens. However, you
    requested M tokens (P in the messages, K in the completion)..." when prompt + max_tokens exceeds --max-model-len."""
    return "maximum context length" in error_text


@contextmanager
def root_call_log(enabled: bool):
    """Depth 0: prompt and completion tokens (vLLM usage) of every root call, and the error type of a failed call
    (with a context-overflow flag). At depth 0 sub-calls are blocked in the REPL, so every client call is a root call."""
    calls: list[dict] = []
    if not enabled:
        yield calls
        return
    from rlm.clients.openai import OpenAIClient

    orig = OpenAIClient.completion

    def patched(self, *a, **k):
        try:
            out = orig(self, *a, **k)
        except Exception as e:
            calls.append({"error": type(e).__name__, "context_overflow": is_context_overflow(str(e))})
            raise
        calls.append({"prompt_tokens": getattr(self, "last_prompt_tokens", None),
                      "completion_tokens": getattr(self, "last_completion_tokens", None)})
        return out

    OpenAIClient.completion = patched
    try:
        yield calls
    finally:
        OpenAIClient.completion = orig


def make_needle_task(seed: int = 0) -> dict:
    """examples/quickstart.py at RLM_COMMIT (README example), with a fixed seed."""
    rnd = random.Random(seed)
    secret_number = rnd.randint(100_000_000, 999_999_999)
    filler_lines = ["".join(rnd.choices(string.ascii_lowercase + " ", k=120)) for _ in range(50_000)]
    insert_at = rnd.randint(len(filler_lines) // 3, 2 * len(filler_lines) // 3)
    filler_lines.insert(insert_at, f"SECRET_NUMBER={secret_number}")
    haystack = "\n".join(filler_lines)
    prompt = (
        "The context contains ~50k lines of random text with a single line "
        "matching the pattern SECRET_NUMBER=<digits>. Find and return ONLY the "
        f"numeric value.\n\n{haystack}"
    )
    return {"task_id": "needle", "kind": "needle", "prompt": prompt, "root_prompt": None,
            "gold": str(secret_number), "context_chars": len(prompt)}


def _shard_path(shard: str, local_parquet: str | None) -> str:
    """Local file (dry runs: comma-separated paths, matched by file name) or a pinned download from the HF hub."""
    if local_parquet:
        for path in local_parquet.split(","):
            if Path(path).name == Path(shard).name:
                return path
        raise FileNotFoundError(f"no local file for {shard} in --oolong-parquet")
    from huggingface_hub import hf_hub_download

    return hf_hub_download("oolongbench/oolong-synth", shard, repo_type="dataset",
                           revision=OOLONG_REVISION, local_dir=str(TMP / "oolong"))


def oracle_label_set(path: str, dataset: str = "trec_coarse") -> list[str]:
    """Sorted distinct labels of the labelled context of every row of `dataset` in a shard (noisy oracle; window
    replication: per-dataset label sets for a later oracle arm and for sub-call accuracy). In memory only."""
    import pyarrow.parquet as pq

    labs = set()
    for r in pq.read_table(path, columns=["dataset", "context_window_text_with_labels"]).to_pylist():
        if r["dataset"] == dataset:
            for l in (r["context_window_text_with_labels"] or "").splitlines():
                if ORACLE_MARKER in l and "|| Label:" in l:
                    labs.add(l.rsplit("|| Label:", 1)[1].strip())
    return sorted(labs)


def load_oolong_tasks(local_parquet: str | None, ids: list[int] = OOLONG_IDS, oracle: bool = False,
                      noisy: bool = False) -> list[dict]:
    import hashlib
    import pyarrow.parquet as pq

    rows: dict = {}
    by_shard: dict[str, list[int]] = {}
    for oid in ids:
        for shard in OOLONG_GROUP_SHARDS[TASK_GROUPS[oid]]:
            by_shard.setdefault(shard, []).append(oid)
    DATA_INFO.update({"dataset": "oolongbench/oolong-synth", "revision": None if local_parquet else OOLONG_REVISION,
                      "local_file": bool(local_parquet), "shards": []})
    labels_by_dataset: dict[str, set] = {}
    for shard, shard_ids in by_shard.items():
        path = _shard_path(shard, local_parquet)
        expected = OOLONG_SHARD_SHA256S[shard]
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
        info = {"shard": shard, "shard_sha256": h.hexdigest(), "expected_sha256": expected,
                "sha256_matches": None if expected is None else h.hexdigest() == expected, "bytes": Path(path).stat().st_size}
        DATA_INFO["shards"].append(info)
        if info["sha256_matches"] is False:  # fatal since 2026-10-27: abort before any run
            raise RuntimeError(f"OOLONG shard {shard} sha256 {h.hexdigest()} != expected {expected}; aborting")
        rows.update({r["id"]: r for r in pq.read_table(path, filters=[("id", "in", shard_ids)]).to_pylist()})
        for ds in sorted({TASK_GROUPS[i][1] for i in shard_ids}):
            labels_by_dataset.setdefault(ds, set()).update(oracle_label_set(path, ds))
    if len(DATA_INFO["shards"]) == 1:  # single-shard runs keep the earlier top-level keys
        DATA_INFO.update(DATA_INFO["shards"][0])
    # per-dataset label sets: sizes only in the outputs (never the names)
    DATA_INFO["label_set_sizes"] = {ds: len(v) for ds, v in sorted(labels_by_dataset.items())}
    tasks = []
    for oid in ids:
        s = rows[oid]
        split, ds, length = TASK_GROUPS[oid]
        if s["dataset"] != ds or int(s["context_len"]) != length:  # fatal: the shard map must match the rows
            raise RuntimeError(f"task {oid}: row is {s['dataset']}/{s['context_len']}, expected {ds}/{length}")
        context = s.get("context_window_text") or s.get("context", "")
        tasks.append({
            "task_id": f"oolong_{oid}", "kind": "oolong", "prompt": context,
            # Same root prompt as the repo's OOLONG env (env.py:136); other datasets: question_instruction.
            "root_prompt": f"{question_instruction(ds)}\n\nQuestion: {s['question']}",
            "datapoint": {"answer": str(s["answer"]), "answer_type": s["answer_type"]},
            "gold": str(s["answer"]), "answer_type": s["answer_type"], "task": s["task"],
            "context_len_tokens": s["context_len"], "context_chars": len(context),
        })
        if oracle:  # in memory only; run_one never copies it into a row
            tasks[-1]["oracle_table"] = OracleTable(context, s["context_window_text_with_labels"])
        if noisy:
            tasks[-1]["oracle_labels"] = sorted(labels_by_dataset[ds])
    return tasks


def trajectory_stats(traj: dict | None, limit: int = REPL_TRUNCATION_CHARS) -> dict:
    from rlm.core.types import REPLResult
    from rlm.utils.parsing import format_execution_result

    st = {"iterations": 0, "code_blocks": 0, "blocks_over_trunc": 0, "iters_with_trunc": 0,
          "max_block_output_chars": 0, "blocks_with_stderr": 0, "uses_regex": False,
          "code_mentions_llm_query": 0, "logged_subcalls": 0, "ended_by": "none",
          # library error turns: any code block with non-empty stderr (rlm/core/rlm.py:520-531)
          "iters_with_stderr": 0, "blocks_with_eventloop_traceback": 0, "iters_with_eventloop_traceback": 0}
    if not traj:
        return st
    for it in traj.get("iterations", []):
        st["iterations"] += 1
        hit = False
        err_turn = loop_turn = False
        for cb in it.get("code_blocks", []):
            stderr = (cb.get("result") or {}).get("stderr") or ""
            err_turn |= bool(stderr)
            if EVENT_LOOP_TRACEBACK in stderr:
                st["blocks_with_eventloop_traceback"] += 1
                loop_turn = True
            st["code_blocks"] += 1
            code, res = cb.get("code", ""), cb.get("result", {})
            n = len(format_execution_result(REPLResult(res.get("stdout", ""), res.get("stderr", ""),
                                                       res.get("locals", {}))))
            st["max_block_output_chars"] = max(st["max_block_output_chars"], n)
            if n > limit:
                st["blocks_over_trunc"] += 1
                hit = True
            if res.get("stderr"):
                st["blocks_with_stderr"] += 1
            if re.search(r"\bimport re\b|\bre\.(search|findall|finditer|match|compile|sub|split)\(", code):
                st["uses_regex"] = True
            st["code_mentions_llm_query"] += len(re.findall(r"\b(llm|rlm)_query(_batched)?\(", code))
            st["logged_subcalls"] += len(res.get("rlm_calls", []))
            if res.get("final_answer") is not None:
                st["ended_by"] = "answer_ready"
        st["iters_with_trunc"] += int(hit)
        st["iters_with_stderr"] += int(err_turn)
        st["iters_with_eventloop_traceback"] += int(loop_turn)
    if st["ended_by"] == "none" and traj.get("iterations") and traj["iterations"][-1].get("final_answer"):
        st["ended_by"] = "default_answer"  # max_iterations exhausted -> _default_answer (rlm.py:673)
    return st


@contextmanager
def subcall_timeouts(seconds: float = SUBCALL_SOCKET_TIMEOUT_S):
    """R9: the socket timeout of every sub-call request from LocalREPL to the LM handler (library default 300 s) is
    `seconds` unless the caller passes one. Rebinds the two names in rlm.environments.local_repl, which LocalREPL looks up
    at call time (local_repl.py:16, 272, 297); the library functions themselves are unchanged and restored on exit."""
    import rlm.environments.local_repl as lr

    orig_single, orig_batched = lr.send_lm_request, lr.send_lm_request_batched

    def single(address, request, timeout=None, depth=None):
        return orig_single(address, request, timeout=seconds if timeout is None else timeout, depth=depth)

    def batched(address, prompts, model=None, timeout=None, depth=0):
        return orig_batched(address, prompts, model=model, timeout=seconds if timeout is None else timeout, depth=depth)

    lr.send_lm_request, lr.send_lm_request_batched = single, batched
    try:
        yield
    finally:
        lr.send_lm_request, lr.send_lm_request_batched = orig_single, orig_batched


def think_tag_counts(traj: dict | None) -> dict:
    """Second model: root responses and logged sub-call responses (rlm_calls) that contain a think tag. Counts only."""
    st = {"root_responses_checked": 0, "root_responses_with_think_tag": 0,
          "subcall_responses_checked": 0, "subcall_responses_with_think_tag": 0}
    for it in (traj or {}).get("iterations", []):
        if isinstance(it.get("response"), str):
            st["root_responses_checked"] += 1
            st["root_responses_with_think_tag"] += think_tag_count(it["response"]) > 0
        for cb in it.get("code_blocks") or []:
            for c in (cb.get("result") or {}).get("rlm_calls") or []:
                r = c.get("response") if isinstance(c, dict) else None
                if isinstance(r, str):
                    st["subcall_responses_checked"] += 1
                    st["subcall_responses_with_think_tag"] += think_tag_count(r) > 0
    return st


METRIC_NAMES = {"running": "vllm:num_requests_running", "waiting": "vllm:num_requests_waiting",
                "swapped": "vllm:num_requests_swapped", "kv_usage": "vllm:gpu_cache_usage_perc",
                "preemptions": "vllm:num_preemptions_total", "prompt_tokens": "vllm:prompt_tokens_total",
                "generation_tokens": "vllm:generation_tokens_total"}


def parse_metrics(text: str | None) -> dict:
    """Selected vLLM Prometheus values (summed over label sets); missing names are left out."""
    vals: dict = {}
    for line in (text or "").splitlines():
        if not line or line.startswith("#"):
            continue
        name_part, _, value = line.rpartition(" ")
        name = name_part.split("{", 1)[0].strip()
        try:
            vals[name] = vals.get(name, 0.0) + float(value)
        except ValueError:
            continue
    return {k: vals[n] for k, n in METRIC_NAMES.items() if n in vals}


def _metrics_text(base_url: str) -> str | None:
    try:
        with urllib.request.urlopen(base_url.rsplit("/v1", 1)[0] + "/metrics", timeout=5) as r:
            return r.read().decode(errors="ignore")
    except Exception:
        return None


def stress_batch(args, out: Path) -> int:
    """Second-model pilot: one chunk of len(STRESS_PROMPT_TOKENS) sub-call prompts of generated filler text (never
    dataset text), through the library's handler path (LMHandler + local_repl.send_lm_request_batched, as an
    llm_query_batched call of 20 prompts), with R9 and the sub-call sampling settings plus min_tokens = max_tokens.
    Records (stress.json): the filler calibration, target and sent sizes, the chunk latency, completed / failed counts
    with error texts (<= 200 characters), think-tag counts and reply lengths of the replies (never their text), and
    vLLM's /metrics polled every STRESS_POLL_S seconds (running, waiting, swapped, KV-cache use, preemptions, tokens)."""
    import openai
    from rlm.clients import get_client
    from rlm.core.lm_handler import LMHandler
    import rlm.environments.local_repl as lr

    out.mkdir(parents=True, exist_ok=True)
    wlog = out / "worker.log"
    rep: dict = {"prompt_tokens_target": STRESS_PROMPT_TOKENS, "min_tokens": STRESS_MIN_TOKENS,
                 "max_tokens": args.sub_max_tokens, "seed": STRESS_SEED, "batch_max_concurrent": None,
                 "subcall_socket_timeout_s": SUBCALL_SOCKET_TIMEOUT_S, "client_timeout_s": CLIENT_TIMEOUT_S}
    headers = {"Connection": "close"}
    sync = openai.OpenAI(base_url=args.base_url, api_key="EMPTY", timeout=CLIENT_TIMEOUT_S, default_headers=headers)
    cal = _filler(20000, seed=1)
    try:
        c = sync.chat.completions.create(model=args.model, messages=[{"role": "user", "content": cal}], max_tokens=1,
                                         temperature=0, extra_body={"chat_template_kwargs": {"enable_thinking": False}})
        ratio = len(cal) / max(1, c.usage.prompt_tokens)
        rep["calibration"] = {"chars": len(cal), "prompt_tokens": c.usage.prompt_tokens, "chars_per_token": round(ratio, 4)}
    except Exception as e:  # recorded; the batch is still sent, with a fixed ratio
        ratio = 3.0
        rep["calibration"] = {"chars": len(cal), "error": f"{type(e).__name__}: {e}"[:200], "chars_per_token": ratio,
                              "fallback": True}
    rep["prompt_chars_target"] = [int(n * ratio) for n in STRESS_PROMPT_TOKENS]
    prompts = [_filler(n, seed=100 + i) for i, n in enumerate(rep["prompt_chars_target"])]
    rep["prompt_chars_sent"] = [len(p) for p in prompts]
    sampling = {"temperature": 0.7, "top_p": 0.8, "max_tokens": args.sub_max_tokens, "seed": STRESS_SEED,
                "extra_body": {"top_k": 20, "chat_template_kwargs": {"enable_thinking": False},
                               "min_tokens": STRESS_MIN_TOKENS}}
    client = get_client("vllm", {"model_name": args.model, "base_url": args.base_url, "api_key": "EMPTY",
                                 "timeout": CLIENT_TIMEOUT_S, "default_headers": headers, "sampling_args": sampling})
    handler = LMHandler(client)
    rep["batch_max_concurrent"] = handler.batch_max_concurrent
    handler.start()
    samples: list[dict] = []
    done = threading.Event()
    t0 = time.time()

    def poll():
        while not done.is_set():
            samples.append({"t": round(time.time() - t0, 2), **parse_metrics(_metrics_text(args.base_url))})
            done.wait(STRESS_POLL_S)

    before = parse_metrics(_metrics_text(args.base_url))
    rep["start_utc"] = time.strftime("%m-%d %H:%M:%S", time.gmtime())
    t0 = time.time()
    th = threading.Thread(target=poll, daemon=True)
    th.start()
    try:
        with subcall_timeouts():
            resp = lr.send_lm_request_batched(handler.address, prompts, model=None, depth=1)
    finally:
        rep["chunk_latency_s"] = round(time.time() - t0, 2)
        rep["end_utc"] = time.strftime("%m-%d %H:%M:%S", time.gmtime())
        done.set()
        th.join(timeout=10)
        handler.stop()
    after = parse_metrics(_metrics_text(args.base_url))
    ok = [r for r in resp if r.success]
    replies = [r.chat_completion.response if r.chat_completion else "" for r in ok]
    rep.update(prompts=len(prompts), completed=len(ok), failed=len(resp) - len(ok),
               errors=_error_summary([{"where": "returned", "text": (r.error or "")[:200]} for r in resp if not r.success]),
               reply_chars=[len(x or "") for x in replies],
               replies_with_think_tag=sum(think_tag_count(x) > 0 for x in replies),
               metrics_available=bool(before) and bool(samples) and any(len(s) > 1 for s in samples),
               metrics_before=before, metrics_after=after,
               metrics_delta={k: round(after[k] - before[k], 3) for k in ("preemptions", "prompt_tokens", "generation_tokens")
                              if k in after and k in before},
               metrics_max={k: max((s[k] for s in samples if k in s), default=None)
                            for k in ("running", "waiting", "swapped", "kv_usage")},
               samples_with_waiting=sum((s.get("waiting") or 0) > 0 for s in samples), samples=len(samples))
    (out / "stress.json").write_text(json.dumps(rep, indent=1))
    log(f"stress: {rep['completed']}/{rep['prompts']} completed, failed {rep['failed']}, chunk {rep['chunk_latency_s']} s, "
        f"metrics max {rep['metrics_max']}, delta {rep['metrics_delta']}", wlog)
    return 0


def run_one(task: dict, depth: int, args, out: Path, limit: int = REPL_TRUNCATION_CHARS,
            seed: int | None = None, tag: str = "", arm: str = "P") -> dict:
    """One RLM run. At depth 0 the arm selects the system prompt (option H, LOG.md:529-543, 558-574):
    P = paper App. C (2) prompt adapted (DEPTH0_SYSTEM_PROMPT), orchestrator=False (as v1-v4);
    L = the library's own default prompt (RLM_SYSTEM_PROMPT + ORCHESTRATOR_ADDENDUM, orchestrator=True,
        i.e. exactly the depth-1 prompt);
    Pc = P' (2026-10-27): P with the sentence METADATA_SUBCALL_SENTENCE removed from the library's metadata user
        message (metadata_without_subcall_sentence); system prompt identical to P.
    H1 (2026-11-05): P with the library's read-budget paragraph appended (h1_system_prompt), orchestrator=False.
    H2 (2026-11-05): the library's own prompt without the orchestrator addendum (orchestrator=False, no text edits).
    In all depth-0 arms all sub-LM calls are blocked by instrument_subcalls.
    At depth 1 the arm is ignored (library default prompt, sub-calls served); with --oracle the row's arm is "oracle"
    and single-question sub-calls are answered by the task's OracleTable (instrument_subcalls)."""
    from rlm import RLM
    from rlm.logger import RLMLogger

    run_id = f"{task['task_id']}_d{depth}{tag}"
    tdir = out / "trajectories" / run_id
    logger = RLMLogger(log_dir=str(tdir))
    common_sampling = {"temperature": 0.7, "top_p": 0.8,
                       "extra_body": {"top_k": 20, "chat_template_kwargs": {"enable_thinking": False}}}
    patched = args.depth1_patches
    backend_kwargs = {"model_name": args.model, "base_url": args.base_url, "api_key": "EMPTY", "timeout": CLIENT_TIMEOUT_S}
    if patched:
        # OpenAIClient forwards extra kwargs to openai.OpenAI and openai.AsyncOpenAI (rlm/clients/openai.py:72-82);
        # RLM copies backend_kwargs into the mirrored sub-call client when only sub_sampling_args is given
        # (rlm/core/rlm.py:128-138), so sub-calls send the header too (checked against the mock server).
        backend_kwargs["default_headers"] = {"Connection": "close"}
    seed_args = {"seed": seed} if seed is not None else {}
    kwargs = dict(
        backend="vllm",
        backend_kwargs=backend_kwargs,
        environment="local",
        max_depth=1,  # library max_depth=1 == paper depth=1; depth 0 is emulated below
        max_iterations=args.max_iterations,
        max_timeout=args.task_timeout,
        logger=logger,
        sampling_args={**common_sampling, "max_tokens": args.root_max_tokens, **seed_args},
        sub_sampling_args={**common_sampling, "max_tokens": args.sub_max_tokens, **seed_args},
    )
    if depth == 0 and arm in ("P", "Pc"):  # Pc = P' (P without the metadata sub-LLM sentence; see below)
        kwargs.update(custom_system_prompt=DEPTH0_SYSTEM_PROMPT, orchestrator=False)
    elif depth == 0 and arm == "L":
        kwargs.update(orchestrator=True)  # library default prompt; no custom_system_prompt
    elif depth == 0 and arm == "H1":
        kwargs.update(custom_system_prompt=h1_system_prompt(), orchestrator=False)
    elif depth == 0 and arm == "H2":
        kwargs.update(orchestrator=False)  # library default prompt without ORCHESTRATOR_ADDENDUM
    elif depth == 0:
        raise ValueError(f"unknown arm {arm!r}")

    row = {"run_id": run_id, "task_id": task["task_id"], "kind": task["kind"], "depth": depth,
           "model": args.model, "gold": task["gold"], "context_chars": task["context_chars"],
           "answer_type": task.get("answer_type"), "status": "ok", "response": None, "score": 0.0,
           "trunc_limit": limit, "seed": seed, "depth1_patches": patched,
           "arm": arm if depth == 0 else oracle_arm(args),
           "context_len_tokens": task.get("context_len_tokens"),
           "subcall_socket_timeout_s": SOCKET_TIMEOUT_RECORDED, "client_timeout_s": CLIENT_TIMEOUT_S}
    t0 = time.time()
    oracle = task.get("oracle_table") if args.oracle and depth == 1 else None
    if oracle is not None and args.oracle_q < 1.0:
        oracle = NoisyOracle(oracle, task["task_id"], seed, args.oracle_q, task["oracle_labels"], NOISY_CONFUSION)
        row["oracle_q"] = args.oracle_q
    with instrument_subcalls(block=(depth == 0), split=patched, oracle=oracle) as calls, truncation_limit(limit) as seen, \
            eventloop_stderr_filter(patched) as stderr_events, subcall_error_capture(), \
            metadata_without_subcall_sentence(depth == 0 and arm == "Pc"), root_call_log(depth == 0) as root_calls, \
            (subcall_timeouts() if R9_ON else nullcontext()):
        rlm = RLM(**kwargs)
        try:
            res = rlm.completion(task["prompt"], root_prompt=task["root_prompt"])
            row["response"] = res.response
            row["usage"] = res.usage_summary.to_dict() if res.usage_summary else None
        except Exception as e:
            row["status"] = type(e).__name__
            row["error"] = str(e)[:2000]
            row["traceback"] = traceback.format_exc()[-4000:]
            row["response"] = getattr(e, "partial_answer", None)
        row["subcall_records"] = list(calls)
        row["turn_outputs"] = list(seen)  # per formatted turn: raw block lengths, truncated flags, shown chars
        row["stderr_filter_events"] = list(stderr_events)
        row["root_calls"] = list(root_calls)  # depth 0 only: per root call prompt / completion tokens or error
    row["eventloop_tracebacks_removed"] = sum(e["action"] == "removed" for e in row["stderr_filter_events"])
    row["eventloop_tracebacks_kept"] = sum(e.get("count", 0) for e in row["stderr_filter_events"] if e["action"] == "kept")
    row["wall_secs"] = round(time.time() - t0, 1)
    row["context_overflow"] = any(c.get("context_overflow") for c in row["root_calls"]) or \
        is_context_overflow(row.get("error") or "")
    prompt_tokens = [c["prompt_tokens"] for c in row["root_calls"] if c.get("prompt_tokens")]
    row["max_root_prompt_tokens"] = max(prompt_tokens) if prompt_tokens else None
    row["root_calls_at_max_tokens"] = sum(c.get("completion_tokens") == args.root_max_tokens for c in row["root_calls"])
    resp = row["response"] or ""
    if args.no_score:
        row["score"] = None  # depth-1 pilot: scores are not computed
    elif task["kind"] == "needle":
        row["score"] = 1.0 if task["gold"] in resp else 0.0
    else:
        row["score"] = oolong_synth_score(task["datapoint"], resp)
    row["subcalls_attempted"] = sum(c["n"] for c in row["subcall_records"])
    row["subcalls_blocked"] = sum(c["n"] for c in row["subcall_records"] if c["blocked"])
    row["subcalls_completed"] = sum(c.get("completed", 0) for c in row["subcall_records"])
    row["subcalls_failed"] = sum(c.get("failed", 0) for c in row["subcall_records"])
    if args.oracle:  # attempted = oracle + completed + failed; counts only, never prompts or labels
        row["subcalls_oracle"] = sum(c.get("oracle", 0) for c in row["subcall_records"])
        row["subcalls_oracle_no_gold"] = sum(c.get("oracle_no_gold", 0) for c in row["subcall_records"])
        if args.oracle_q < 1.0:
            row["subcalls_oracle_wrong"] = sum(c.get("oracle_wrong", 0) for c in row["subcall_records"])
    errs = [dict(e) for c in row["subcall_records"] for e in c.get("error_strings", [])]
    row["subcall_error_strings"] = _error_summary([{"where": "returned", "text": e["text"]} for e in errs for _ in range(e["count"])])
    row["subcall_error_exceptions"] = _error_summary([dict(e) for c in row["subcall_records"]
                                                      for e in c.get("error_exceptions", []) for _ in range(e["count"])])
    row.update(trajectory_stats(logger.get_trajectory(), limit))
    row.update(think_tag_counts(logger.get_trajectory()))
    return row


def oracle_arm(args) -> str:
    """Depth-1 arm label: "lib", "oracle" (q = 1) or "noisy073" etc. (noisy oracle)."""
    if not args.oracle:
        return "lib"
    return "oracle" if args.oracle_q >= 1.0 else noisy_suffix(args.oracle_q)[1:]


def resume_state(results_path: Path, resume_glob: str, wlog: Path) -> set[str]:
    """Run ids already executed (any status except skipped_budget), from this output and from earlier
    sessions' results.jsonl (e.g. a previous kernel's output attached via kernel_sources and mounted under
    /kaggle/input). Rows found only in an earlier session are copied into this session's results.jsonl
    (with "resumed_from") so that the final output is complete."""
    import glob as _glob

    def read(path):
        rows = []
        for line in open(path):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        return [r for r in rows if r.get("status") != "skipped_budget" and r.get("run_id")]

    done = {r["run_id"] for r in read(results_path)} if results_path.exists() else set()
    for path in sorted(_glob.glob(resume_glob)) if resume_glob else []:
        if Path(path).resolve() == results_path.resolve():
            continue
        new = [r for r in read(path) if r["run_id"] not in done]
        with open(results_path, "a") as f:
            for r in new:
                f.write(json.dumps({**r, "resumed_from": path}) + "\n")
        done |= {r["run_id"] for r in new}
        log(f"resume: {len(new)} finished runs copied from {path}", wlog)
    return done


def worker(args) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    wlog = out / "worker.log"
    import rlm  # noqa: F401  (fail fast if the install is broken)

    if args.stress:
        return stress_batch(args, out)

    tasks: list[dict] = []
    if "needle" in args.tasks:
        tasks.append(make_needle_task())
    if "oolong" in args.tasks:
        ids = TASK_SETS[args.task_set]
        lo, _, hi = args.task_range.partition(":")
        ids = ids[int(lo or 0): int(hi) if hi else len(ids)]
        tasks += load_oolong_tasks(args.oolong_parquet, ids, oracle=args.oracle, noisy=args.oracle and args.oracle_q < 1.0)[: args.n_oolong]
        (out / "data_versions.json").write_text(json.dumps({**DATA_INFO, "models": MODELS}, indent=2))
        for sh in DATA_INFO["shards"]:
            log(f"data: {sh['shard']} revision={DATA_INFO['revision']} sha256={sh['shard_sha256']} "
                f"matches_expected={sh['sha256_matches']} bytes={sh['bytes']}", wlog)
    log(f"{len(tasks)} tasks x depths {args.depths} x arms {args.arms}" + (" (oracle sub-calls)" if args.oracle else ""), wlog)
    if args.oracle and args.depths != [1]:
        raise ValueError("--oracle runs at depth 1 only")
    if not 0.0 < args.oracle_q <= 1.0 or (args.oracle_q < 1.0 and not args.oracle):
        raise ValueError("--oracle-q needs --oracle and 0 < q <= 1")

    configs = [(int(c.split(":")[0]), int(c.split(":")[1])) for c in args.configs.split(",") if c] \
        or [(REPL_TRUNCATION_CHARS, None)]
    results_path = out / "results.jsonl"
    done = resume_state(results_path, args.resume_glob, wlog)
    arm_tag = args.arms != ["P"]  # v1-v4 run ids carry no arm suffix
    # Task-major; per task: configs (limit, seed), then depths, then arms back to back.
    for task, (limit, seed), depth, arm in ((t, c, d, a) for t in tasks for c in configs for d in args.depths
                                            for a in (args.arms if d == 0 else ["lib"])):
        tag = (f"_L{limit}_s{seed}" if args.configs else "") + (f"_{arm}" if arm_tag and depth == 0 else "") + \
            (("_oracle" if args.oracle_q >= 1.0 else noisy_suffix(args.oracle_q)) if args.oracle else "")
        run_id = f"{task['task_id']}_d{depth}{tag}"
        if args.only_run_ids and run_id not in args.only_run_ids:
            continue
        if run_id in done:
            log(f"resume: skip {run_id} (already in the output)", wlog)
            continue
        if args.deadline and time.time() + (args.start_guard_s or args.task_timeout + 120) > args.deadline:
            row = {"run_id": run_id, "task_id": task["task_id"], "depth": depth, "trunc_limit": limit,
                   "seed": seed, "arm": arm if depth == 0 else oracle_arm(args), "status": "skipped_budget"}
        else:
            log(f"run {task['task_id']} depth={depth} limit={limit} seed={seed} arm={arm}", wlog)
            row = run_one(task, depth, args, out, limit, seed, tag, arm)
        with open(results_path, "a") as f:
            f.write(json.dumps(row) + "\n")
        log(f"done {row['run_id']}: status={row['status']} score={row.get('score')} "
            f"secs={row.get('wall_secs')} iters={row.get('iterations')} "
            f"subcalls={row.get('subcalls_attempted')} failed={row.get('subcalls_failed')} "
            + (f"oracle={row.get('subcalls_oracle')} " if args.oracle else "") +
            (f"oracle_wrong={row.get('subcalls_oracle_wrong')} " if args.oracle and args.oracle_q < 1.0 else "") +
            f"trunc_blocks={row.get('blocks_over_trunc')} "
            f"ended_by={row.get('ended_by')} overflow={row.get('context_overflow')} "
            f"max_root_prompt_tokens={row.get('max_root_prompt_tokens')}", wlog)
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--worker", action="store_true")
    p.add_argument("--base-url", default=f"http://127.0.0.1:{PORT}/v1")
    p.add_argument("--model", default=MODELS[0][1])  # served name
    p.add_argument("--out", default=str(OUT))
    p.add_argument("--deadline", type=float, default=0.0)
    p.add_argument("--tasks", default="oolong")
    p.add_argument("--depths", default="0,1")
    p.add_argument("--n-oolong", type=int, default=1000)
    p.add_argument("--task-set", default="v2", choices=sorted(TASK_SETS), help='"v2" (20 tasks), "h40" (option H), "pilot_long"')
    p.add_argument("--task-range", default="", help='slice of the task set, e.g. "0:20" (session split)')
    p.add_argument("--arms", default="P", help='depth-0 prompt arms, e.g. "P,L" (option H)')
    p.add_argument("--no-score", action="store_true", help="do not compute task scores (depth-1 pilot)")
    p.add_argument("--only-run-ids", default="", help="comma-separated run ids; all other runs are skipped (fill-in runs)")
    p.add_argument("--start-guard-s", type=float, default=0.0,
                   help="no run starts within this many seconds of the deadline (0 = task timeout + 120 s, versions 1-11)")
    p.add_argument("--resume-glob", default="/kaggle/input/*/results.jsonl",
                   help="results.jsonl of earlier sessions; their finished runs are skipped")
    p.add_argument("--oolong-parquet", default=None, help="local shard path(s), comma-separated (dry runs)")
    p.add_argument("--max-iterations", type=int, default=12)
    p.add_argument("--task-timeout", type=float, default=900.0)
    p.add_argument("--root-max-tokens", type=int, default=2048)
    p.add_argument("--sub-max-tokens", type=int, default=1024)
    p.add_argument("--configs", default="", help='truncation sweep, e.g. "2000:1,20000:2" (limit:seed)')
    p.add_argument("--oracle", action="store_true",
                   help="oracle sub-call experiment (depth 1): single-question sub-calls answered with the gold label")
    p.add_argument("--oracle-q", type=float, default=1.0,
                   help="noisy oracle (with --oracle): gold label with probability q, else a wrong label (1 = version 13)")
    p.add_argument("--stress", action="store_true",
                   help="second-model pilot: the synthetic stress batch instead of tasks (stress_batch)")
    p.add_argument("--unpatched", action="store_true",
                   help="positive control: no Connection: close, no batch splitting (v1-v4 behaviour)")
    args, _ = p.parse_known_args()  # Kaggle may append its own argv
    args.depth1_patches = DEPTH1_PATCHES and not args.unpatched
    args.tasks = args.tasks.split(",")
    args.depths = [int(d) for d in args.depths.split(",")]
    args.arms = [a for a in args.arms.split(",") if a]
    args.only_run_ids = set(x for x in args.only_run_ids.split(",") if x)
    return worker(args) if args.worker else bootstrap()


if __name__ == "__main__":
    sys.exit(main())
