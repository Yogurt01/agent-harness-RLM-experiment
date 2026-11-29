"""R1-keyed robustness: analysis (DRAFT 2026-11-29; family "sub-call formats"; docs/gap1-go-stop-rules.md, "R1-keyed
robustness"). Runs ONCE after the kernel output is downloaded. Prints AGGREGATES ONLY: no prompts, questions, label
names, replies or model text; labels appear only as indices g0..g5 of the sorted S1 label set (output scanned for the
label names of S1 and S2 and for their questions; a hit stops the script).

Arms (Qwen3-4B-Instruct-2507; the R1-keyed format of "sub-call formats", unchanged: template, tools/sf_prepare.
r1_prompt, tools/sf_analysis.parse_r1, the plurality rule and the original-label rule of tools/label_check_analysis.
checked_label):
  P1, P2, P3  the 747 S1 units in three new batchings (tools/rk_prepare.py); per unit 5 item labels (one per seed).
  S2          descriptive: the S2 units, original batching per dataset, sent in this session.
  S3          descriptive: the S3 units equal the S1 units and their original batching equals version 1's R1-keyed
              batches, so version 1's R1-keyed replies are reused (no request).
Order (fixed; nothing later is computed when an earlier step fails):
  1. Inputs rebuilt with tools/rk_prepare.py (pinned files); the rebuilt spec and the templates have the sha256 of
     tools/rk_units.json. Rows: every key in the spec, no duplicates, only arms of ARMS.
  2. Self-checks: (a) the S1 answer-level baseline (50 runs, 32 differ; per kind as label_check_analysis.RECORDED_QB);
     (b) version 1's R1-keyed with the ORIGINAL batching and version 1's replies: fixed / broken 15 / 1, label accuracy
     80.6%, signed errors [22, 27, 1, -21, -33, 4]; (c) the S2 and S3 baselines reproduce the recorded runs and runs
     whose errors-only answer differs from gold per question type (outputs/subcall_repeat_analysis.txt, section 5);
     (d) gold labels through the label path fix every differing run and break none (S1, S2, S3).
  3. Gate per partition (as R1-keyed): every request answered and >= PARSE_MIN of its 3,735 items parsable.
  4. Answer level per partition (S1 depth-1 runs in rule-resolved tasks, the errors-only answer of 822da80): FIXED /
     BROKEN as in sub-call formats; exact two-sided binomial test of fixed against broken (p = 1/2), no Holm.
  5. Decision: ROBUST iff all three partitions pass their gate, the median of fixed - broken over P1-P3 is >=
     NET_MEDIAN_MIN, and every partition has p < ALPHA with fixed > broken; else NOT ROBUST (the reason printed).
  6. Descriptive (no decision): per partition label accuracy (label_check_analysis.label_measures), signed net count
     error per label index over the 747 units and the sum of its absolute values, fixed / broken / fixable by question
     group (comparison = compare_two + argmax + argmin; count_one) and by question type; units whose checked label is
     the same under all four batchings (original + P1-P3); R1-keyed reply details; S2 and S3: units, gate figures,
     label accuracy (original and checked), runs, runs whose errors-only answer differs from gold, fixed, broken, by
     question type.

Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/rk_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --replies outputs/labelcheck/rk/labelcheck/replies.jsonl --out outputs/rk_analysis.txt
  --self-check-only: step 1 (without rows) and the self-checks of step 2; reads no row of the session.
Exit codes: 0 done; 2 input or self-check error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, statistics, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # draft values; re-checked at registration
    "tools/rk_prepare.py": "348071680eac17f39082184d4691c63dec31fa331669588140658566203f9108",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "outputs/labelcheck/sf/labelcheck/replies.jsonl": "46032c60607a345f1e27cdb23b5b42acca71e61e5c44a95a36e4386eb7660764",
}
V1_REPLIES = "outputs/labelcheck/sf/labelcheck/replies.jsonl"
RECORDED_V1 = {"fixed": 15, "broken": 1, "acc": 80.6, "signed": [22, 27, 1, -21, -33, 4]}  # results/subcall-formats.md
RECORDED_QB_SRC = {  # outputs/subcall_repeat_analysis.txt, section 5: runs with single-question sub-calls, differ
    "S2": {"argmax": (3, 1), "argmin": (2, 0), "compare_two": (14, 3), "count_one": (7, 4), "most_user_label": (1, 1),
           "two_user": (1, 0)},
    "S3": {"argmin": (1, 0), "compare_two": (13, 3), "count_one": (17, 16)}}
ALPHA, NET_MEDIAN_MIN, PARSE_MIN = 0.05, 14, 0.80
COMPARISON = ("compare_two", "argmax", "argmin")
STATUS = ("R1-keyed robustness (family \"sub-call formats\"): offline replay with fixed prompts, no root; three new "
          "batchings of the S1 units; the answer level is the errors-only upper bound, not an end-to-end score.")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def pct(a, b):
    return round(100 * a / b, 1) if b else "n/a"


# ---------------------------------------------------------------- pure functions (tests: tools/test_rk.py)
def arm_labels(xs, got, labels_of, parse_r1, parse_label, r1_detail):
    """Item labels per unit of one arm's requests xs from the rows got {key: row}. Returns ({unit: [labels]}, listed,
    answered, parsable items, items, reply details)."""
    reps, det = defaultdict(list), Counter()
    answered = par = items = 0
    for x in xs:
        items += len(x["units"])
        r = got.get(x["key"])
        if r is None or r.get("error") is not None:
            continue
        answered += 1
        labs = parse_r1(r.get("reply"), len(x["units"]), labels_of(x), parse_label)
        for u, lab in zip(x["units"], labs):
            reps[u].append(lab)
        par += sum(l is not None for l in labs)
        ret, miss = r1_detail(r.get("reply"), len(x["units"]))
        det["replies"] += 1
        det["replies_returned_count_differs"] += ret != len(x["units"])
        det["items_missing"] += miss
        det["items_unreadable"] += sum(l is None for l in labs)
    return reps, len(xs), answered, par, items, det


def decide_robust(rows):
    """rows: {partition: {"passed", "fixed", "broken", "p"}} (fixed / broken / p None when the gate failed)."""
    failed = [P for P in sorted(rows) if not rows[P]["passed"]]
    if failed:
        return "NOT ROBUST", f"gate failed for {', '.join(failed)}"
    med = statistics.median(rows[P]["fixed"] - rows[P]["broken"] for P in rows)
    if med < NET_MEDIAN_MIN:
        return "NOT ROBUST", f"median of fixed - broken over the partitions {med} < {NET_MEDIAN_MIN}"
    weak = [P for P in sorted(rows) if not (rows[P]["p"] < ALPHA and rows[P]["fixed"] > rows[P]["broken"])]
    if weak:
        return "NOT ROBUST", f"no exact binomial p < {ALPHA} with fixed > broken for {', '.join(weak)}"
    return "ROBUST", (f"every gate passed, median of fixed - broken >= {NET_MEDIAN_MIN}, every partition p < {ALPHA} "
                      f"with fixed > broken")


def by_group(per_kind):
    """Fixed, broken and fixable (errors-only answer differs before) for the comparison group and count_one."""
    out = {}
    for g, kinds in (("comparison", COMPARISON), ("count_one", ("count_one",))):
        c = Counter()
        for k in kinds:
            c.update(per_kind.get(k, {}))
        out[g] = {"runs": c["runs"], "fixable": c["differ_before"], "fixed": c["fixed"], "broken": c["broken"]}
    return out


def same_share(maps, ids):
    """Units whose label is the same in every map of maps (list of {unit: label})."""
    return sum(len({m[u] for m in maps}) == 1 for u in ids)


def kind_counts(per_kind):
    """(runs, differ before) per question type with >= 1 run (answer_level lists a type with no run as 0)."""
    return {k: (v["runs"], v["differ_before"]) for k, v in per_kind.items() if v["runs"]}


# ---------------------------------------------------------------- analysis
def read_rows(path, keys, arms):
    got = {}
    for line in open(path):
        r = json.loads(line)
        if r.get("key") not in keys:
            raise Fail("row with a key outside the spec")
        if keys[r["key"]]["arm"] not in arms:
            raise Fail("row of an unknown arm")
        if r["key"] in got:
            raise Fail("duplicate row key")
        got[r["key"]] = r
    return got


def run(a):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    try:
        B = rkp.build_all(a.shards)
    except rkp.Fail as e:
        raise Fail(str(e))
    sra, sa = B["sra"], B["sa"]
    reg = json.load(open(a.units))
    if sha(B["spec"]) != reg["spec_sha256"] or B["tsha"] != reg["templates_sha256"]:
        raise Fail("rebuilt spec or templates sha256 differs from the registered one")
    inp, tj, tsha, req_sf, batches_sf, b_sf, prep = B["sf"]
    L, U = inp["labels"], inp["units"]
    ids = sorted(U)
    src = B["src"]
    tqb = {"S1": lca.qb_tasks(inp, a.shards, prep, sra, sa), "S2": src["S2"]["tasks_qb"], "S3": src["S3"]["tasks_qb"]}
    gold_idx = [L.index(U[u][2]) for u in ids]
    # ---- self-checks
    base = {S: lca.answer_level(sra, tqb[S], {}) for S in tqb}
    tb = an.totals(base["S1"])
    if kind_counts(base["S1"]) != lca.RECORDED_QB or (tb["runs"], tb["differ_before"]) != (50, 32):
        raise Fail("self-check (a): the S1 errors-only counts not reproduced")
    v1 = {u: [] for u in ids}
    keys_sf = {x["key"]: x for x in req_sf}
    for line in open(os.path.join(ROOT, V1_REPLIES)):
        r = json.loads(line)
        if r.get("arm") == "R1" and r.get("error") is None:
            x = keys_sf[r["key"]]
            for u, lab in zip(x["units"], an.parse_r1(r.get("reply"), len(x["units"]), L, sa.parse_label)):
                v1[u].append(lab)
    cl_v1 = {u: lca.checked_label(U[u][5], v1[u]) for u in ids}
    chk_v1 = {u: v[0] for u, v in cl_v1.items() if v[1] == "plurality"}
    t_v1 = an.totals(lca.answer_level(sra, tqb["S1"], chk_v1))
    acc_v1 = pct(sum(cl_v1[u][0] == U[u][2] for u in ids), len(ids))
    err_v1 = an.signed_count_error([[L.index(cl_v1[u][0])] if cl_v1[u][0] is not None else [] for u in ids], gold_idx,
                                   len(L))
    if (t_v1["fixed"], t_v1["broken"], acc_v1, err_v1) != (RECORDED_V1["fixed"], RECORDED_V1["broken"],
                                                          RECORDED_V1["acc"], RECORDED_V1["signed"]):
        raise Fail("self-check (b): version 1's R1-keyed not reproduced with the original batching")
    for S in ("S2", "S3"):
        if kind_counts(base[S]) != RECORDED_QB_SRC[S]:
            raise Fail(f"self-check (c): the {S} errors-only counts not reproduced")
    gold_units = {"S1": {u: U[u][2] for u in ids}, "S2": {u: v[2] for u, v in src["S2"]["units"].items()},
                  "S3": {u: v[2] for u, v in src["S3"]["units"].items()}}
    for S in tqb:
        g = an.totals(lca.answer_level(sra, tqb[S], gold_units[S]))
        if g["fixed"] != an.totals(base[S])["differ_before"] or g["broken"]:
            raise Fail(f"self-check (d): gold labels through the label path do not fix every {S} run")
    out = [STATUS, "", "## Self-checks",
           f"(a) S1 answer-level baseline: runs {tb['runs']}, errors-only answer differs from gold {tb['differ_before']} "
           f"(per kind as recorded): reproduced",
           f"(b) version 1's R1-keyed, original batching, version 1's replies: fixed / broken {t_v1['fixed']} / "
           f"{t_v1['broken']}, label accuracy {acc_v1}%, signed errors {err_v1}: reproduced",
           f"(c) S2 and S3 baselines per question type: reproduced; S2 runs {an.totals(base['S2'])['runs']} (differ "
           f"{an.totals(base['S2'])['differ_before']}), S3 runs {an.totals(base['S3'])['runs']} (differ "
           f"{an.totals(base['S3'])['differ_before']})",
           "(d) gold labels through the label path fix every differing run and break none (S1, S2, S3)"]
    if a.self_check_only:
        out.append(f"SELF-CHECK-ONLY: spec and templates sha256 as registered; requests {len(B['req'])}; no row of the "
                   f"session read")
        return "\n".join(out)
    # ---- rows, gates, answer level
    keys = {x["key"]: x for x in B["req"]}
    got = read_rows(a.replies, keys, set(rkp.ARMS))
    s2u = src["S2"]["units"]
    labels_of = {P: (lambda x: L) for P in rkp.PARTITIONS}
    labels_of["S2"] = lambda x: src["S2"]["labels"][s2u[x["units"][0]][0]]
    res, rows_dec, checked = {}, {}, {"original": {u: cl_v1[u][0] for u in ids}}
    for X in rkp.ARMS:
        xs = [x for x in B["req"] if x["arm"] == X]
        reps, listed, answered, par, items, det = arm_labels(xs, got, labels_of[X], an.parse_r1, sa.parse_label,
                                                             an.r1_detail)
        res[X] = {"reps": reps, "gate": an.gate(listed, answered, par, items), "detail": det}
    for P in rkp.PARTITIONS:
        R = res[P]
        cl = {u: lca.checked_label(U[u][5], R["reps"].get(u, [])) for u in ids}
        checked[P] = {u: v[0] for u, v in cl.items()}
        R["label_items"] = [(U[u][2], U[u][5], R["reps"].get(u, [])) for u in ids]
        R["err"] = an.signed_count_error([[L.index(cl[u][0])] if cl[u][0] is not None else [] for u in ids], gold_idx,
                                         len(L))
        R["acc"] = pct(sum(cl[u][0] == U[u][2] for u in ids), len(ids))
        if R["gate"]["passed"]:
            R["per"] = lca.answer_level(sra, tqb["S1"], {u: v[0] for u, v in cl.items() if v[1] == "plurality"})
            t = an.totals(R["per"])
            R["p"] = lca.binom_exact(t["fixed"], t["broken"])
            rows_dec[P] = {"passed": 1, "fixed": t["fixed"], "broken": t["broken"], "p": R["p"]}
        else:
            rows_dec[P] = {"passed": 0, "fixed": None, "broken": None, "p": None}
    dec, why = decide_robust(rows_dec)
    out += ["", f"## Gates (every request answered and >= {int(100 * PARSE_MIN)}% of the items parsable)"]
    for X in rkp.ARMS:
        out.append(f"{X}: {json.dumps(res[X]['gate'], sort_keys=True)}")
    out += ["", f"## Partitions (answer level; exact two-sided binomial test of fixed against broken, no Holm; ROBUST "
                f"needs every gate, median net >= {NET_MEDIAN_MIN} and every p < {ALPHA} with fixed > broken)",
            f"Answer level: {tb['runs']} S1 depth-1 runs in rule-resolved tasks; errors-only answer differs from gold in "
            f"{tb['differ_before']}; original batching (version 1): fixed {t_v1['fixed']}, broken {t_v1['broken']}, net "
            f"{t_v1['fixed'] - t_v1['broken']}"]
    for P in rkp.PARTITIONS:
        r = rows_dec[P]
        if r["passed"]:
            out.append(f"{P}: fixed {r['fixed']}, broken {r['broken']}, net {r['fixed'] - r['broken']} of {tb['runs']} "
                       f"runs; exact binomial p = {r['p']:.6f}")
        else:
            out.append(f"{P}: gate failed; no answer-level result")
    nets = [rows_dec[P]["fixed"] - rows_dec[P]["broken"] for P in rkp.PARTITIONS if rows_dec[P]["passed"]]
    out.append(f"median of fixed - broken over the partitions with a passed gate: "
               f"{statistics.median(nets) if nets else 'n/a'}")
    out.append(f"DECISION {dec} ({why})")
    # ---- descriptive
    out += ["", "## Descriptive (no decision; labels as indices g0..g5)"]
    for P in rkp.PARTITIONS:
        R = res[P]
        out.append(f"{P}: label accuracy {R['acc']}%; label level {json.dumps(lca.label_measures(R['label_items']), sort_keys=True)}")
        out.append(f"{P}: signed net count error per label index (747 units; judged - gold) {R['err']}; sum of absolute "
                   f"errors {sum(abs(e) for e in R['err'])}")
        if "per" in R:
            out.append(f"{P}: by question group (fixed, broken, fixable = errors-only answer differs before) "
                       + json.dumps(by_group(R["per"]), sort_keys=True))
            out.append(f"{P}: by question type " + json.dumps(
                {k: {"runs": v["runs"], "fixable": v["differ_before"], "fixed": v["fixed"], "broken": v["broken"]}
                 for k, v in sorted(R["per"].items())}))
        d = R["detail"]
        out.append(f"{P}: replies {d['replies']}; replies whose numbered lines differ in number from the batch's "
                   f"questions {d['replies_returned_count_differs']}; items not readable {d['items_unreadable']} (no "
                   f"line for the number {d['items_missing']})")
    out.append("original batching (version 1): by question group " + json.dumps(
        by_group(lca.answer_level(sra, tqb["S1"], chk_v1)), sort_keys=True) + f"; signed errors {err_v1}; sum of "
        f"absolute errors {sum(abs(e) for e in err_v1)}")
    maps = [checked["original"]] + [checked[P] for P in rkp.PARTITIONS]
    n_same = same_share(maps, ids)
    out.append(f"units whose checked label is the same under all four batchings (original, P1, P2, P3): {n_same} of "
               f"{len(ids)} ({pct(n_same, len(ids))}%)")
    # S2 (sent) and S3 (version 1's replies)
    reps_s3 = v1
    for S, reps, gate_ in (("S2", res["S2"]["reps"], res["S2"]["gate"]), ("S3", reps_s3, None)):
        Us = src[S]["units"]
        uids = sorted(Us)
        cl = {u: lca.checked_label(Us[u][3], reps.get(u, [])) for u in uids}
        per = lca.answer_level(sra, tqb[S], {u: v[0] for u, v in cl.items() if v[1] == "plurality"})
        t = an.totals(per)
        line = (f"{S} ({'sent in this session' if S == 'S2' else 'version 1 replies, labelled by Qwen3-4B; S3 runs used '
                'Qwen3-8B'}): units {len(uids)}; ")
        if gate_ is not None:
            line += f"gate {json.dumps(gate_, sort_keys=True)}; "
        line += (f"label accuracy original {pct(sum(Us[u][3] == Us[u][2] for u in uids), len(uids))}%, checked "
                 f"{pct(sum(cl[u][0] == Us[u][2] for u in uids), len(uids))}%; runs {t['runs']}, errors-only answer "
                 f"differs from gold (fixable) {t['differ_before']}; fixed {t['fixed']}, broken {t['broken']}")
        out.append(line)
        out.append(f"{S}: by question type " + json.dumps(
            {k: {"runs": v["runs"], "fixable": v["differ_before"], "fixed": v["fixed"], "broken": v["broken"]}
             for k, v in sorted(per.items())}))
        if S == "S2":
            d = res["S2"]["detail"]
            out.append(f"S2: replies {d['replies']}; replies whose numbered lines differ in number from the batch's items "
                       f"{d['replies_returned_count_differs']}; items not readable {d['items_unreadable']}")
    out += ["", "Limits: a robustness check designed after the sub-call formats result was seen; fixed prompts instead "
                "of the root's own (an upper bound); the answer level assumes exact aggregation by the root; 50 runs from "
                "36 tasks over 2 context windows (runs not independent); one model; S2's template says 'questions' for "
                "items that are not all questions; S3 mixes Qwen3-4B labels with Qwen3-8B runs."]
    text = "\n".join(out)
    labels_all = set(L) | {l for v in src["S2"]["labels"].values() for l in v}
    qs = {q for T in inp["s1"][3].values() for q in T.questions} | src["S2"]["questions"]
    hits = sra.output_scan(text, labels_all, qs)
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--units", default=os.path.join(HERE, "rk_units.json"))
    ap.add_argument("--replies", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--self-check-only", action="store_true")
    a = ap.parse_args(argv)
    if not a.self_check_only:
        if not (a.replies and a.out):
            print("FAIL: --replies and --out are required", file=sys.stderr)
            return 2
        if os.path.exists(a.out):
            print("FAIL: --out exists (the analysis runs once)", file=sys.stderr)
            return 2
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    if not a.self_check_only:
        with open(a.out, "w") as f:
            f.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
