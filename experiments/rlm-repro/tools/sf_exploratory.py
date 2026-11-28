"""Sub-call formats: exploratory comparison across label checks (2026-11-28). POST HOC, descriptive only: no test, no
decision; requested by the project lead after the registered analysis (outputs/sf_analysis.txt) was read.

For the original labels and the checks A and E (label-check pilot, session 1), F (checker strength and confidence) and
R3 and R1-keyed (sub-call formats), on the 747 S1 units: label accuracy, the signed net count error per label index
(judged count - gold count over the 747 units, each unit once), its sum of absolute values, and the answer-level fixed
/ broken (errors-only answer of 822da80 on the 50 S1 runs). Checked label of a check = the unique plurality of its
parsable replies, else the original label (tools/label_check_analysis.checked_label); R1-keyed items parsed with
tools/sf_analysis.parse_r1. Then one listing of the sum of absolute errors against fixed - broken (no regression, no
test). Labels appear only as indices g0..g5 of the sorted label set.

Self-checks (stop on failure; exit 2): every recorded label accuracy and answer-level fixed / broken is reproduced
(A 75.4%, 3 / 2; E 74.7%, 4 / 2; F 81.5%, 5 / 3; R3 83.7%, 11 / 1; R1-keyed 80.6%, 15 / 1; original 75.6%; the
recorded signed errors of the original labels, R3 and R1-keyed); the output scan finds no label name and no question.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/sf_exploratory.py --shards '../../../rlm-cache/shards19/data/*.parquet'
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/sf_prepare.py": "2eb0ee1812b62abfb2b1bd18b4452aa2310e0cd4abc4a4980101278c34ddd0c3",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "outputs/labelcheck/s1/labelcheck/replies.jsonl": "c1654f042a591cfcfd74ad15b6f3e894081b074e36d36be2d9f4796c31e31d42",
    "outputs/labelcheck/csc/labelcheck/replies.jsonl": "4d00ddd06a0dc71fe5593565c3354d423264fef2beeb6acffb622cc32af8bbcd",
    "outputs/labelcheck/sf/labelcheck/replies.jsonl": "46032c60607a345f1e27cdb23b5b42acca71e61e5c44a95a36e4386eb7660764",
}
RECORDED = {  # label accuracy (%), fixed, broken; results/label-check-pilot.md, checker-strength-confidence.md, subcall-formats.md
    "original": (75.6, None, None), "A": (75.4, 3, 2), "E": (74.7, 4, 2), "F": (81.5, 5, 3), "R3": (83.7, 11, 1),
    "R1-keyed": (80.6, 15, 1)}
RECORDED_SIGNED = {"original": [-10, 43, 90, -70, -62, 5], "R3": [4, 16, 45, -7, -58, 0],
                   "R1-keyed": [22, 27, 1, -21, -33, 4]}  # outputs/sf_analysis.txt
SOURCE = {"A": "outputs/labelcheck/s1/labelcheck/replies.jsonl", "E": "outputs/labelcheck/s1/labelcheck/replies.jsonl",
          "F": "outputs/labelcheck/csc/labelcheck/replies.jsonl", "R3": "outputs/labelcheck/sf/labelcheck/replies.jsonl",
          "R1-keyed": "outputs/labelcheck/sf/labelcheck/replies.jsonl"}
ORDER = ("original", "A", "E", "F", "R3", "R1-keyed")
STATUS = "POST HOC / EXPLORATORY: descriptive only; no test, no decision; labels as indices g0..g5."


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(a):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    inp, tj, tsha, req, batches, b, prep = sfp.build_all(a.shards)
    L, U = inp["labels"], inp["units"]
    ids = sorted(U)
    tasks_qb = lca.qb_tasks(inp, a.shards, prep, sra, sa)
    keys = {x["key"]: x for x in req}
    reps = {X: {u: [] for u in ids} for X in ORDER[1:]}
    for X in ("A", "E", "F", "R3"):
        for line in open(os.path.join(ROOT, SOURCE[X])):
            r = json.loads(line)
            if r.get("arm") == X and r.get("error") is None:
                reps[X][r["unit"]].append(sa.parse_label((r.get("reply") or "").lower(), L))
    for line in open(os.path.join(ROOT, SOURCE["R1-keyed"])):
        r = json.loads(line)
        if r.get("arm") == "R1" and r.get("error") is None:
            x = keys[r["key"]]
            for u, lab in zip(x["units"], an.parse_r1(r.get("reply"), len(x["units"]), L, sa.parse_label)):
                reps["R1-keyed"][u].append(lab)
    gold = [L.index(U[u][2]) for u in ids]
    rows = {}
    for X in ORDER:
        if X == "original":
            judged = {u: U[u][5] for u in ids}
            checks = None
        else:
            cl = {u: lca.checked_label(U[u][5], reps[X][u]) for u in ids}
            judged = {u: v[0] for u, v in cl.items()}
            checks = {u: v[0] for u, v in cl.items() if v[1] == "plurality"}
        acc = round(100 * sum(judged[u] == U[u][2] for u in ids) / len(ids), 1)
        err = an.signed_count_error([[L.index(judged[u])] if judged[u] is not None else [] for u in ids], gold, len(L))
        fb = (None, None)
        if checks is not None:
            t = an.totals(lca.answer_level(sra, tasks_qb, checks))
            fb = (t["fixed"], t["broken"])
        rows[X] = {"acc": acc, "err": err, "abs": sum(abs(e) for e in err), "fixed": fb[0], "broken": fb[1]}
        want = RECORDED[X]
        if acc != want[0] or (want[1] is not None and fb != (want[1], want[2])) \
                or (X in RECORDED_SIGNED and err != RECORDED_SIGNED[X]):
            raise Fail(f"recorded values of {X} not reproduced")
    out = [STATUS, "", "self-check: every recorded label accuracy, answer-level fixed / broken and recorded signed "
                       "error reproduced", "",
           "check | label accuracy % | signed net count error g0..g5 (747 units, each once; judged - gold) | "
           "sum of absolute errors | fixed | broken | fixed - broken"]
    for X in ORDER:
        r = rows[X]
        net = "-" if r["fixed"] is None else r["fixed"] - r["broken"]
        out.append(f"{X} | {r['acc']} | {r['err']} | {r['abs']} | {'-' if r['fixed'] is None else r['fixed']} | "
                   f"{'-' if r['broken'] is None else r['broken']} | {net}")
    out += ["", "listing by the sum of absolute errors (ascending; no regression, no test): check: sum, fixed - broken"]
    for X in sorted(ORDER[1:], key=lambda k: (rows[k]["abs"], k)):
        out.append(f"  {X}: {rows[X]['abs']}, {rows[X]['fixed'] - rows[X]['broken']}")
    out.append(f"  original (reference): {rows['original']['abs']}, - (the baseline: errors-only answer differs from "
               f"gold in 32 of 50 runs)")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), {q for T in inp["s1"][3].values() for q in T.questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    a = ap.parse_args(argv)
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
