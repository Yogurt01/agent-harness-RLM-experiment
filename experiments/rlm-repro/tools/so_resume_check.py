"""Offline check of the runner's resume mechanism for an SO continuation kernel (no model, no GPU, no score).

The runner text is not changed: `resume_state`, `so_session_phases` and `CODEQA_TASKS` are taken verbatim (ast) from
the registered `run_rlm.py` (sha256 checked) and executed against a copy of the earlier kernel's `results.jsonl`,
placed under a temporary stand-in for `/kaggle/input` in several layouts. The worker's default `--resume-glob`
(`/kaggle/input/*/results.jsonl`; the driver passes no other value) is rebased onto that stand-in. The selection
loop of the worker (skip a run id that is in `done`) is reproduced from the same text: a run is executed iff its id
is in the phase's `only` list and not in `done`.

Output: counts and task positions (order of the runner's `CODEQA_TASKS`) only; no task id, no reply, no score.

Usage (from experiments/rlm-repro):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/so_resume_check.py --runner <run_rlm.py> \\
      --earlier <earlier kernel output>/so/results.jsonl --out <path>
"""
import argparse
import ast
import glob
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

RUNNER_SHA = "bd2844c9c4748d3495b22d6f85a649004929f1b117317a6ab147e6b47eb4d53a"  # so-cq-a, EXPECTED in so_build.py
NAMES = ("CODEQA_TASKS", "so_session_phases", "resume_state")
# Layouts of an attached source under /kaggle/input. "earlier/so/results.jsonl" is where the SO kernels write
# (worker --out = OUT / "so"); the flat layout is what the default glob matches.
LAYOUTS = {
    "kernel output, classic mount: input/<slug>/so/results.jsonl": "rlm-so-cq-a/so/results.jsonl",
    "kernel output, nested mount: input/notebooks/<owner>/<slug>/so/results.jsonl": "notebooks/owner/rlm-so-cq-a/so/results.jsonl",
    "flat: input/<slug>/results.jsonl": "rlm-so-cq-a/results.jsonl",
}


def extract(src):
    tree = ast.parse(src)
    keep = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in NAMES:
            keep.append(node)
        elif isinstance(node, ast.Assign) and any(getattr(t, "id", None) in NAMES for t in node.targets):
            keep.append(node)
    found = {getattr(n, "name", None) or n.targets[0].id for n in keep}
    if found != set(NAMES):
        raise SystemExit(f"FAIL: not found in runner: {sorted(set(NAMES) - found)}")
    ns = {"json": json, "Path": Path, "log": lambda *a, **k: None}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "run_rlm.py", "exec"), ns)
    return ns


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runner", required=True)
    ap.add_argument("--earlier", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    raw = open(a.runner, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != RUNNER_SHA:
        print(f"FAIL: runner sha256 {sha} != {RUNNER_SHA}", file=sys.stderr)
        return 4
    ns = extract(raw.decode())
    phases, cap, arms = ns["so_session_phases"]("so-cq-a")
    only = phases[0]["only"]
    pos = {t["id"]: i for i, t in enumerate(ns["CODEQA_TASKS"])}
    earlier = [json.loads(l) for l in open(a.earlier) if l.strip()]
    executed = {r["run_id"] for r in earlier if r.get("status") != "skipped_budget"}
    missing = [i for i in only if i not in executed]

    def where(ids):
        return sorted({(pos[i.split("_")[1]], int(i.rsplit("_", 2)[1][1:]), i.rsplit("_", 1)[1]) for i in ids})

    out = {"runner_sha256": sha, "phase_runs": len(only), "cap_s": cap, "arms": arms,
           "earlier_rows": len(earlier), "earlier_executed": len(executed), "earlier_missing": len(missing),
           "earlier_missing_where": where(missing), "default_resume_glob": "/kaggle/input/*/results.jsonl", "layouts": {}}
    for name, rel in LAYOUTS.items():
        tmp = Path(tempfile.mkdtemp())
        try:
            inp, work = tmp / "input", tmp / "working" / "so"
            (inp / rel).parent.mkdir(parents=True)
            work.mkdir(parents=True)
            shutil.copy(a.earlier, inp / rel)
            res = work / "results.jsonl"
            done = ns["resume_state"](res, str(inp / "*" / "results.jsonl"), tmp / "worker.log")
            to_run = [i for i in only if i not in done]
            copied = [json.loads(l) for l in open(res) if l.strip()] if res.exists() else []
            merged = [r["run_id"] for r in copied] + to_run  # this session's output after its runs
            out["layouts"][name] = {
                "glob_matches": len(glob.glob(str(inp / "*" / "results.jsonl"))),
                "rows_copied": len(copied), "runs_to_execute": len(to_run),
                "runs_to_execute_where": where(to_run) if len(to_run) <= 8 else f"{len(to_run)} runs, first {where(to_run[:1])}",
                "only_missing_runs": sorted(to_run) == sorted(missing),
                "merged_rows": len(merged), "merged_unique": len(set(merged)), "merged_covers_phase": set(merged) == set(only),
                "pass": sorted(to_run) == sorted(missing) and len(merged) == len(set(merged)) == len(only)}
        finally:
            shutil.rmtree(tmp)
    out["pass_with_registered_layout"] = out["layouts"][next(iter(LAYOUTS))]["pass"]
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: (v["pass"] if k == "layouts" else v) for k, v in out.items() if k in ("pass_with_registered_layout",)}))
    for k, v in out["layouts"].items():
        print(k, "->", {x: v[x] for x in ("glob_matches", "rows_copied", "runs_to_execute", "pass")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
