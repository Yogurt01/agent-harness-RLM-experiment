"""Build the runner variants of the read-budget x depth experiment at 128K (family "read budget";
docs/gap1-go-stop-rules.md, "Read budget x depth at 128K", PROPOSED 2026-11-12). Local, no network, no push.

Source: the registered runner of the 131K prompt-effect pre-registration, read with `git show` from commit 5015be1
(experiments/rlm-repro/kernel/run_rlm.py, sha256 a54e461d0b7376de..., variant "b131k"); never the working-tree kernel/.
At import that file sets M8B_SESSION = "b131k", which fixes everything H-131K and Step A-131K used: Qwen3-4B-Instruct-2507
at cdbee75..., --max-model-len 65536, R9 off (client timeout 600 s, the library's 300 s socket timeout), no thinking
control, the pinned 131K trec_coarse shard (validation-00007-of-00009, sha256 checked, mismatch fatal), 12 iterations,
900 s task timeout (checked by the library between iterations only, as in Step A-131K), root / sub-call max_tokens 2,048 /
1,024, depth-1 patches R4-R8 (all of Step A-131K), the depth-0 arm L prompt, scorer and data rules.
The rb runner = that file with ONE text edit (the anchor must occur exactly once, else the build is refused); the
variants differ ONLY in the line RB_SESSION = "...". kernel/ and every registered variant stay unchanged. No library
behaviour is changed (CLAUDE.md rule 3): the edit only sets the session's phases.

Edit E1, after the line `PHASES, KAGGLE_BUDGET_S = m8b_session_phases(M8B_SESSION)`: the rb block (RB_SESSION, the
determinism sample of tools/rb_runs.json, rb_new_runs(), rb_session_phases()); it then sets M8B_SESSION = RB_SESSION
(recorded in env.json "m8b_session") and PHASES, KAGGLE_BUDGET_S = rb_session_phases(RB_SESSION). Every constant set from
M8B_SESSION above the anchor (MODELS, MAX_MODEL_LEN, R9_ON, CLIENT_TIMEOUT_S, THINK_CONTROL) keeps its "b131k" value.
One phase per session: output "rb/", configs "2000:1,...,2000:4,20000:1,...,20000:4", depths 0 and 1, arm L, task set
h131k, task range 0:20 (rb-1-of-2) or 20:40 (rb-2-of-2), run list = the half's 4 L + 4 d1 sample ids followed by its 160
new ids (the worker keeps its task-major order: per task, cut and seed, depth 0 then depth 1), scored, start guard
4,500 s (as version 12), cap 41,400 s.
Variants: "rb-1-of-2" (the default), "rb-2-of-2". The sha256 of every variant is pinned in EXPECTED; a build whose sha256
differs is refused (exit 4) unless --print-only.

Usage (from experiments/rlm-repro/): python3 -I tools/rb_build.py <variant> --out <new folder> [--print-only]
    writes <out>/run_rlm.py and prints its sha256; --all prints the sha256 of every variant without writing.
"""
import argparse, hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SOURCE_COMMIT = "5015be101417c372d85293e222232ee848f12b82"
SOURCE_SHA256 = "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241"
VARIANTS = ("rb-1-of-2", "rb-2-of-2")
EXPECTED: dict[str, str] = {  # pinned after the build of 2026-11-12; listed in the pre-registration
    "rb-1-of-2": "178bbb52002785c9660c07fddff538ab814692d6591a07e6acacdb6052ad677a",
    "rb-2-of-2": "3aa5832a223178d4560d8931897a8b7128614a9fd113a492bef85626f83b6c51",
}

ANCHOR_E1 = "PHASES, KAGGLE_BUDGET_S = m8b_session_phases(M8B_SESSION)\n"
BLOCK_E1 = '''
# Read budget x depth at 128K (PROPOSED 2026-11-12; docs/gap1-go-stop-rules.md, "Read budget x depth at 128K"; not
# approved). Built by tools/rb_build.py from the registered runner of commit 5015be1; the variants differ ONLY in the
# line RB_SESSION = "...". Everything of 5015be1 as set by M8B_SESSION = "b131k" above is kept (Qwen3-4B, 65536, R9 off,
# shard, prompts, patches, task timeout, scorer); only the session's phase is new: arm L at depth 0 (L-2k) and depth 1
# (d1-2k) at the 2,000-character cut on half of the 40 H-131K tasks, seeds 1-4, plus 4 L and 4 d1 reference runs at
# 20,000 of the same half (determinism sample, tools/rb_runs.json, drawn by tools/rb_prepare.py); start guard 4,500 s.
RB_SESSION = "rb-1-of-2"
RB_SESSIONS = ("rb-1-of-2", "rb-2-of-2")
RB_SAMPLE_RUNS = {  # tools/rb_runs.json "halves" -> "determinism_sample"
    1: __SAMPLE_1__,
    2: __SAMPLE_2__,
}
RB_START_GUARD_S = 4500


def rb_new_runs(lo: int, hi: int) -> list[str]:
    """The 160 new run ids of tasks lo:hi of h131k (cut 2,000; seeds 1-4; arm L at depth 0, depth 1)."""
    return [f"oolong_{t}_d{d}_L2000_s{s}" + ("_L" if d == 0 else "")
            for t in TASK_SETS["h131k"][lo:hi] for s in (1, 2, 3, 4) for d in (0, 1)]


def rb_session_phases(session: str) -> tuple[list[dict], int]:
    """(PHASES, KAGGLE_BUDGET_S) of a read-budget session."""
    if session not in RB_SESSIONS:
        raise ValueError(f"unknown RB_SESSION {session!r}")
    i = RB_SESSIONS.index(session) + 1
    lo, hi = (0, 20) if i == 1 else (20, 40)
    return [{"out": "rb", "configs": "2000:1,2000:2,2000:3,2000:4,20000:1,20000:2,20000:3,20000:4", "depths": "0,1",
             "arms": "L", "task_set": "h131k", "task_range": f"{lo}:{hi}", "no_score": False,
             "only": list(RB_SAMPLE_RUNS[i]) + rb_new_runs(lo, hi), "reserve_s": 0, "start_guard_s": RB_START_GUARD_S}], 41400


M8B_SESSION = RB_SESSION
PHASES, KAGGLE_BUDGET_S = rb_session_phases(RB_SESSION)
'''


def source_text() -> str:
    p = subprocess.run(["git", "-C", ROOT, "show", f"{SOURCE_COMMIT}:experiments/rlm-repro/kernel/run_rlm.py"],
                       capture_output=True)
    if p.returncode:
        raise SystemExit("cannot read the registered runner from git (exit 3)")
    if hashlib.sha256(p.stdout).hexdigest() != SOURCE_SHA256:
        raise SystemExit("the registered runner's sha256 differs (exit 4)")
    return p.stdout.decode()


def block() -> str:
    runs = json.load(open(os.path.join(HERE, "rb_runs.json")))["halves"]
    b = BLOCK_E1
    for h in ("1", "2"):
        s = runs[h]["determinism_sample"]
        if len(s) != 8 or sum(x.endswith("_L") for x in s) != 4:
            raise ValueError(f"tools/rb_runs.json half {h}: the sample is not 4 L + 4 d1")
        b = b.replace(f"__SAMPLE_{h}__", "[\n        " + ",\n        ".join(json.dumps(x) for x in s) + ",\n    ]")
    return b


def build_text(variant: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    t = source_text()
    if t.count(ANCHOR_E1) != 1:
        raise ValueError(f"anchor occurs {t.count(ANCHOR_E1)} times, not once: {ANCHOR_E1[:50]!r}")
    t = t.replace(ANCHOR_E1, ANCHOR_E1 + block())
    line = '\nRB_SESSION = "rb-1-of-2"\n'
    if t.count(line) != 1:
        raise ValueError("the RB_SESSION line is not unique")
    return t.replace(line, f'\nRB_SESSION = "{variant}"\n')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="rb-1-of-2")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        for v in VARIANTS:
            print(v, hashlib.sha256(build_text(v).encode()).hexdigest())
        return 0
    data = build_text(a.variant).encode()
    sha = hashlib.sha256(data).hexdigest()
    if EXPECTED.get(a.variant) != sha and not a.print_only:
        print(f"sha256 {sha} differs from the pinned {EXPECTED.get(a.variant)}"); return 4
    if a.out:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}"); return 2
        os.makedirs(a.out)
        open(os.path.join(a.out, "run_rlm.py"), "wb").write(data)
    print(f"variant {a.variant}: sha256 {sha}" + (f", written to {a.out}/run_rlm.py" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
