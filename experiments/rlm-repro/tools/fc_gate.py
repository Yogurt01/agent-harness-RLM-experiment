"""Full-coverage replay for answer-driven sub-calls (data collection): gates and counts ONLY (2026-11-30;
docs/gap1-go-stop-rules.md, "Full-coverage replay for answer-driven sub-calls (data collection)"). Runs once after the
kernel output is downloaded. There is no decision rule: the gates only say whether the data are usable.

SEAL: the K131 replies are sealed for a later confirmatory step. Until a confirmatory pre-registration is committed,
only this script may read them, and it computes per arm only: rows, answered requests, errors, attempts, finish reasons,
items, parsable items (tools/sf_analysis.parse_r1, as R1-keyed), the parse rate, the gate, replies whose numbered lines
differ in number from the batch, unreadable items. The parsed labels are counted as parsable or not and then discarded:
no plurality label, no accuracy, no label distribution and no policy is computed or written, for K131 or for S1 (S1's
exploratory simulation is a separate later step).
Gate per arm (S1_W0..S1_W3, K131_W0..K131_W3): every request answered and >= PARSE_MIN of its items parsable.
Inputs rebuilt with tools/fc_prepare.py; the request list and kernel input must have the sha256 of tools/fc_units.json;
rows: every key in the spec, no duplicates, only the 8 arms. The output is scanned for the label names and the questions
(a hit stops the script). Prints aggregates only.

Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/fc_gate.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --replies outputs/labelcheck/fc/labelcheck/replies.jsonl --out outputs/fc_gate.txt
Exit codes: 0 done; 2 input error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/fc_prepare.py": "5b1eee9fbbf92f7e26b4816c7245e331812431be6d67dd1eec4748d41cc4ef0d",
    "tools/rk_analysis.py": "f11c005aba125e48495503aa574c28aaf69133ddedd700f7cbf36e5d8d8478de",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
}
STATUS = ("Full-coverage replay (data collection; no decision rule): gates and counts only; the K131 replies are sealed "
          "(no label, accuracy or policy computed).")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b).hexdigest()


def counts(xs, got, labels, parse_r1, parse_label, r1_detail, gate):
    """Per arm: the gate and process counts; the parsed labels are only counted (parsable or not) and discarded."""
    c = Counter()
    fin = Counter()
    for x in xs:
        c["items"] += len(x["units"])
        r = got.get(x["key"])
        if r is None:
            continue
        c["rows"] += 1
        c[f"attempts_{r.get('attempts')}"] += 1
        if r.get("error") is not None:
            c["errors"] += 1
            continue
        c["answered"] += 1
        fin[str(r.get("finish_reason"))] += 1
        labs = parse_r1(r.get("reply"), len(x["units"]), labels, parse_label)
        c["parsable_items"] += sum(l is not None for l in labs)
        c["items_unreadable"] += sum(l is None for l in labs)
        ret, miss = r1_detail(r.get("reply"), len(x["units"]))
        c["replies_count_differs"] += ret != len(x["units"])
        c["items_missing"] += miss
    g = gate(len(xs), c["answered"], c["parsable_items"], c["items"])
    return g, dict(sorted(c.items())), dict(sorted(fin.items()))


def run(a, built=None):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    fcp = load("fc_prepare", os.path.join(HERE, "fc_prepare.py"))
    ra = load("rk_analysis", os.path.join(HERE, "rk_analysis.py"))
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    try:
        B = built if built is not None else fcp.build_all(a.shards)
    except fcp.Fail as e:
        raise Fail(str(e))
    reg = json.load(open(a.units))
    if sha(B["spec"]) != reg["spec_sha256"] or sha(B["kinput"]) != reg["kinput_sha256"]:
        raise Fail("rebuilt request list or kernel input sha256 differs from the registered one")
    keys = {x["key"]: x for x in B["req"]}
    try:
        got = ra.read_rows(a.replies, keys, set(fcp.ARMS))
    except ra.Fail as e:
        raise Fail(str(e))
    L = B["labels"]
    out = [STATUS, "", f"rows read {len(got)} of {len(B['req'])} requests", "",
           f"## Gates (every request answered and >= {int(100 * an.PARSE_MIN)}% of the items parsable) and counts"]
    passed = {}
    for arm in fcp.ARMS:
        xs = [x for x in B["req"] if x["arm"] == arm]
        g, c, fin = counts(xs, got, L, an.parse_r1, sa.parse_label, an.r1_detail, an.gate)
        passed[arm] = g["passed"]
        out.append(f"{arm}: gate {json.dumps(g, sort_keys=True)}; counts {json.dumps(c)}; finish reasons "
                   f"{json.dumps(fin)}")
    for S in fcp.SETS:
        out.append(f"{S}: every gate passed (1 = yes): {int(all(passed[f'{S}_{W}'] for W in fcp.WAYS))}")
    out += ["", "SEAL: K131 replies sealed until a confirmatory pre-registration is committed; S1 replies for the "
                "exploratory simulation (a separate step)."]
    text = "\n".join(out)
    hits = B["sra"].output_scan(text, set(L), B["questions"])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None, built=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--units", default=os.path.join(HERE, "fc_units.json"))
    ap.add_argument("--replies", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (the script runs once)", file=sys.stderr)
        return 2
    try:
        text = run(a, built)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.out, "w") as f:
        f.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
