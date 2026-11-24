"""Run lists of the clean depth-0 baseline (family "clean baseline"; PROPOSED 2026-11-25; docs/gap1-go-stop-rules.md,
"Clean depth-0 baseline"). Local, no network; reads only run_id, depth, arm, seed and status of the Step A and v5 rows
(no score, no response).

Rule (fixed before the draw):
  - the 160 Step A runs (outputs/stepA/results.jsonl; depth 1, arm "lib", seeds 1-4) sorted by
    sha256("clean-baseline sample d1" + "\\x1f" + run id); the first 10 are the d1 determinism sample;
  - the 160 v5 arm-L runs (outputs/v5/results.jsonl; depth 0, arm "L", seeds 1-4) sorted by
    sha256("clean-baseline sample L" + "\\x1f" + run id); the first 10 are the L determinism sample;
  - every listed source run must exist once with status "ok" (else the script refuses).
The 160 new L0 run ids are built in the runner (task set h40 x seeds 1-4, arm suffix "_L0").
Writes tools/cb_runs.json (ids only) and prints its sha256; refuses to overwrite.

Usage (from experiments/rlm-repro/): python3 -I -B tools/cb_prepare.py --out tools/cb_runs.json
"""
import argparse, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SALT_D1, SALT_L = "clean-baseline sample d1", "clean-baseline sample L"
N_SAMPLE = 10
SEEDS = ("1", "2", "3", "4")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def ids(path, depth, arm):
    out = {}
    for line in open(path):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if str(d.get("depth")) == depth and str(d.get("arm")) == arm and str(d.get("seed")) in SEEDS:
            out.setdefault(d["run_id"], []).append(d.get("status"))
    return out


def draw(runs, salt):
    if len(runs) != 160 or any(v != ["ok"] for v in runs.values()):
        raise SystemExit("source rows: expected 160 runs, each once with status ok")
    return sorted(runs, key=lambda r: sha(f"{salt}\x1f{r}"))[:N_SAMPLE]


def build():
    d1 = ids(os.path.join(ROOT, "outputs", "stepA", "results.jsonl"), "1", "lib")
    l5 = ids(os.path.join(ROOT, "outputs", "v5", "results.jsonl"), "0", "L")
    s_d1, s_l = draw(d1, SALT_D1), draw(l5, SALT_L)
    return {"note": ("clean depth-0 baseline run lists (2026-11-25); ids only; samples drawn by sha256 (tools/cb_prepare.py "
                     "docstring)"),
            "determinism_sample_d1": s_d1, "determinism_sample_L": s_l,
            "source_d1": "outputs/stepA/results.jsonl (Kaggle version 7)", "source_L": "outputs/v5/results.jsonl (version 5)",
            "n_source": {"d1": len(d1), "L": len(l5)}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("refusing to overwrite", a.out)
        return 2
    rec = build()
    with open(a.out, "w") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(f"d1 sample {len(rec['determinism_sample_d1'])}, L sample {len(rec['determinism_sample_L'])}; "
          f"{a.out} sha256 {hashlib.sha256(open(a.out, 'rb').read()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
