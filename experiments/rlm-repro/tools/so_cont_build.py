"""Continuation kernel so-cq-a2 of "Structured sub-call replies" (deviation of 2026-12-22, docs/structured-output.md).

Built from the registered so-cq-a runner (tools/so_build.py, sha256 checked against EXPECTED["so-cq-a"]) by replacing
exactly three lines of its session block (edit S7), nothing else:
  C1  SO_SESSION = "so-cq-a"            -> "so-cq-a2"
  C2  if session != "so-cq-a":          -> "so-cq-a2"
  C3  the phase's "only" list (76 runs) -> an explicit list of the runs left `skipped_budget` by so-cq-a
      (CodeQA task position CONT_POS of CODEQA_TASKS, seeds CONT_SEEDS, arms CONT_ARMS); configs, depth, arms,
      task set, no_score, reserve and the cap (14,400 s) are unchanged.
The runner already executes only the ids of its phase's "only" list (--only-run-ids). No resume source is attached
(kernel_sources and dataset_sources empty). Nothing that reaches a request changes.

Usage (from experiments/rlm-repro):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/so_cont_build.py [--out ../../../kaggle-push/rlm-so-cq-a2]
Read-only on the repository, no network, no push.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import so_build as sb  # noqa: E402

KERNEL, BASE = "so-cq-a2", "so-cq-a"
CONT_POS, CONT_SEEDS, CONT_ARMS = 18, (1, 2), ("B1R", "SO")
CAP = 14400
EXPECTED = "27c4f6c221bc92077283296631b22ca9d8b739e639b853f3c7fbd4ccb90fceba"  # registered (docs/structured-output.md, Deviations 2026-12-22)
META = dict(sb.BASE_META, id=f"bnnguynhu/rlm-{KERNEL}", title=f"RLM {KERNEL}")
OLD_ONLY = "\"only\": [f\"codeqa_{t}_d1_L20000_s{s}_{a}\" for t in [t['id'] for t in CODEQA_TASKS] for s in (1, 2) for a in ['B1R', 'SO']]"


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def cont_ids(tasks):
    """Run ids of the continuation, in the worker's order (task, seed, arm)."""
    t = tasks[CONT_POS]["id"]
    return [f"codeqa_{t}_d1_L20000_s{s}_{a}" for s in CONT_SEEDS for a in CONT_ARMS]


def replace_once(t, old, new):
    if t.count(old) != 1:
        raise sb.Fail(4, f"anchor found {t.count(old)} times")
    return t.replace(old, new)


def build():
    base = sb.build(BASE)
    if sha(base) != sb.EXPECTED[BASE]:
        raise sb.Fail(4, "the so-cq-a runner differs from its registered sha256")
    import ast
    tasks = None
    for node in ast.parse(base).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "CODEQA_TASKS":
            tasks = ast.literal_eval(node.value)
    ids = cont_ids(tasks)
    t = replace_once(base, f'SO_SESSION = "{BASE}"\n', f'SO_SESSION = "{KERNEL}"\n')
    t = replace_once(t, f'    if session != "{BASE}":\n', f'    if session != "{KERNEL}":\n')
    t = replace_once(t, OLD_ONLY, '"only": ' + json.dumps(ids))
    if f"}}], {CAP}, " + json.dumps(list(CONT_ARMS)) not in t:
        raise sb.Fail(4, "cap or arms of the session block differ")
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= sb.MAX_BYTES:
        raise sb.Fail(5, f"built runner has {len(t.encode())} bytes (limit {sb.MAX_BYTES})")
    return base, t, ids


def folder_sha(files):
    """sha256 of the push folder: over the lines "<sha256>  <name>" of its files in name order (as sha256sum prints)."""
    return sha("".join(f"{sha(files[n])}  {n}\n" for n in sorted(files)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--expect-sha", default=None)
    a = ap.parse_args(argv)
    try:
        _, t, ids = build()
        h = sha(t)
        exp = a.expect_sha or EXPECTED
        if exp and h != exp:
            raise sb.Fail(4, f"built sha256 {h} != expected {exp}")
        files = {"run_rlm.py": t, "kernel-metadata.json": json.dumps(META, indent=2) + "\n"}
        print(f"kernel {KERNEL}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {len(ids)}, cap {CAP} s; "
              f"folder sha256 {folder_sha(files)}")
        if a.out:
            if a.out and not exp:
                raise sb.Fail(4, "no expected sha256: a push folder is written only for a registered build")
            sb.cb.write(a.out, files)
            print(f"written; push (needs approval): ~/.local/bin/kaggle kernels push -p {a.out} "
                  f"--accelerator NvidiaTeslaT4 --timeout {CAP}")
        return 0
    except sb.Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
