"""Cross-partition voting on 131K data: analysis (2026-11-30; family "sub-call formats"; docs/gap1-go-stop-rules.md,
"Cross-partition voting on 131K data"). Runs ONCE after the kernel output is downloaded. Prints AGGREGATES ONLY: no
prompts, questions, label names, replies or model text; labels appear only as indices g0..g5 of the sorted label set
(the output is scanned for the label names and for the questions of S1 and of the 131K windows; a hit stops the script).

Inputs: tools/vt_prepare.py (the 4,944 units of the 131K run sets A131 and RB, their rule-resolved tasks, the four
batchings W0-W3 and the 9,900 requests; the rebuilt request list must have the sha256 of tools/vt_units.json); the
session's replies (rows keyed as the requests).
Order (fixed; nothing later is computed when an earlier step fails):
  1. Inputs rebuilt (pinned files); request-list and kernel-input sha256 as registered. Rows: every key in the spec, no
     duplicates, only the arms W0-W3.
  2. Self-checks: (a) S1 with the replies of "sub-call formats" version 1 (original batching) and of "R1-keyed
     robustness" version 1 (P1-P3): each batching alone gives fixed / broken 15 / 1, 10 / 3, 16 / 2, 15 / 2 and A20
     (unique plurality of the 20 replies, else the original label) gives 16 / 1; (b) 131K errors-only baseline:
     A131 20 fixable runs (comparison 13, count_one 7), RB 18 (14, 4); (c) gold labels through the label path fix every
     differing run and break none (A131, RB).
  3. Gate per batching (as R1-keyed): every request answered and >= PARSE_MIN of its 24,720 items parsable.
  4. A20 labels: the unique plurality of a unit's 20 parsable replies (W0-W3 x 5 seeds), else the original label
     (tools/label_check_analysis.checked_label); a plurality replaces the run's label (label_check_analysis.
     answer_level). Answer level: the errors-only answer of 822da80 on the rule-resolved tasks.
  5. Decision on A131 (primary): GO iff every gate passes, fixed - broken >= NET_MIN, the exact two-sided binomial p
     (p = 1/2, label_check_analysis.binom_exact) < ALPHA and fixed > broken; else STOP (the reason printed).
  6. Descriptive (no decision): RB with the same rule; each batching alone (A131 and RB); by question group (comparison =
     compare_two + argmax + argmin; count_one) and type; label accuracy (original, each batching, A20); signed net count
     error per label index over the 4,944 units and its absolute sum; units with the same checked label under all four
     batchings; label accuracy (original, A20) on the units whose question text equals one of S1's 747 units and on the
     others.

Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/vt_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --replies outputs/labelcheck/vt/labelcheck/replies.jsonl --out outputs/vt_analysis.txt
  --self-check-only: steps 1 (without rows) and 2; reads no row of the session.
Exit codes: 0 done; 2 input or self-check error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/vt_prepare.py": "8c64bdafd68c6c672e942386d226e9b4405740a884b1e2be2c1396b16a7bea58",
    "tools/rk_prepare.py": "348071680eac17f39082184d4691c63dec31fa331669588140658566203f9108",
    "tools/rk_analysis.py": "f11c005aba125e48495503aa574c28aaf69133ddedd700f7cbf36e5d8d8478de",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "outputs/labelcheck/sf/labelcheck/replies.jsonl": "46032c60607a345f1e27cdb23b5b42acca71e61e5c44a95a36e4386eb7660764",
    "outputs/labelcheck/rk/labelcheck/replies.jsonl": "9281ec1fa05ad296e2ef9964f605ae46cb15b3a6c51ea0000b85c8ae33be33e4",
}
SF_REPLIES = "outputs/labelcheck/sf/labelcheck/replies.jsonl"
RK_REPLIES = "outputs/labelcheck/rk/labelcheck/replies.jsonl"
ALPHA, NET_MIN, PARSE_MIN = 0.05, 9, 0.80
PRIMARY, SETS = "A131", ("A131", "RB")
EXPECT_S1 = {"orig": (15, 1), "P1": (10, 3), "P2": (16, 2), "P3": (15, 2), "A20": (16, 1)}
EXPECT_FIX = {"A131": {"comparison": 13, "count_one": 7}, "RB": {"comparison": 14, "count_one": 4}}
STATUS = ("Cross-partition voting on 131K data (family \"sub-call formats\"): offline replay with fixed prompts, no root; "
          "the answer level is the errors-only upper bound, not an end-to-end score.")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pct(a, b):
    return round(100 * a / b, 1) if b else "n/a"


# ---------------------------------------------------------------- pure functions (tests: tools/test_vt.py)
def vote(orig, rep_lists, checked_label):
    """(label, how) of the pooled replies of several batchings (unique plurality, else the original label)."""
    return checked_label(orig, [x for reps in rep_lists for x in reps])


def decide(gates, fixed, broken, p):
    """gates: {way: 1/0}. GO iff every gate passed, fixed - broken >= NET_MIN, p < ALPHA and fixed > broken."""
    failed = [W for W in sorted(gates) if not gates[W]]
    if failed:
        return "STOP", f"gate failed for {', '.join(failed)}"
    if fixed - broken < NET_MIN:
        return "STOP", f"fixed - broken {fixed - broken} < {NET_MIN}"
    if not p < ALPHA:
        return "STOP", f"exact binomial p {p:.6f} >= {ALPHA}"
    if not fixed > broken:
        return "STOP", "fixed <= broken"
    return "GO", f"every gate passed, fixed - broken >= {NET_MIN}, p < {ALPHA} with fixed > broken"


def group_fixable(per, COMPARISON=("compare_two", "argmax", "argmin")):
    out = {"comparison": 0, "count_one": 0}
    for k, v in per.items():
        if k in COMPARISON:
            out["comparison"] += v["differ_before"]
        elif k == "count_one":
            out["count_one"] += v["differ_before"]
    return out


# ---------------------------------------------------------------- analysis
def run(a, built=None):
    """built: optional (rk_prepare.build_all, vt_prepare.build_all) results (tests)."""
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
    vtp = load("vt_prepare", os.path.join(HERE, "vt_prepare.py"))
    ra = load("rk_analysis", os.path.join(HERE, "rk_analysis.py"))
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    try:
        RB_, VB = built if built is not None else (None, None)
        if RB_ is None:
            RB_ = rkp.build_all(a.shards)
        if VB is None:
            VB = vtp.build_all(a.shards, sf=RB_["sf"])
    except (rkp.Fail, vtp.Fail) as e:
        raise Fail(str(e))
    sra, sa = RB_["sra"], RB_["sa"]
    reg = json.load(open(a.units))
    if sha(VB["spec"]) != reg["spec_sha256"] or sha(VB["kinput"]) != reg["kinput_sha256"] \
            or VB["tsha"] != reg["templates_sha256"]:
        raise Fail("rebuilt request list, kernel input or templates sha256 differs from the registered one")
    inp, tj, tsha, req_sf, batches_sf, b_sf, prep = RB_["sf"]
    L, U1 = inp["labels"], inp["units"]
    ids1 = sorted(U1)
    tq1 = lca.qb_tasks(inp, a.shards, prep, sra, sa)
    # ---- self-check (a): S1
    keys_sf = {x["key"]: x for x in req_sf}
    s1reps = {"orig": {u: [] for u in ids1}, **{P: {u: [] for u in ids1} for P in rkp.PARTITIONS}}
    for line in open(os.path.join(ROOT, SF_REPLIES)):
        r = json.loads(line)
        if r.get("arm") == "R1" and r.get("error") is None:
            x = keys_sf[r["key"]]
            for u, lab in zip(x["units"], an.parse_r1(r.get("reply"), len(x["units"]), L, sa.parse_label)):
                s1reps["orig"][u].append(lab)
    keys_rk = {x["key"]: x for x in RB_["req"]}
    for line in open(os.path.join(ROOT, RK_REPLIES)):
        r = json.loads(line)
        x = keys_rk[r["key"]]
        if x["arm"] in rkp.PARTITIONS and r.get("error") is None:
            for u, lab in zip(x["units"], an.parse_r1(r.get("reply"), len(x["units"]), L, sa.parse_label)):
                s1reps[x["arm"]][u].append(lab)

    def s1_total(ways):
        chk = {}
        for u in ids1:
            lab, how = vote(U1[u][5], [s1reps[w][u] for w in ways], lca.checked_label)
            if how == "plurality":
                chk[u] = lab
        t = an.totals(lca.answer_level(sra, tq1, chk))
        return t["fixed"], t["broken"]

    got_s1 = {w: s1_total([w]) for w in s1reps}
    got_s1["A20"] = s1_total(list(s1reps))
    if got_s1 != EXPECT_S1:
        raise Fail(f"self-check (a): S1 not reproduced: {got_s1}")
    # ---- self-check (b), (c): 131K baselines and gold
    U = VB["units"]
    ids = sorted(U)
    sets = VB["sets"]
    base = {S: lca.answer_level(sra, sets[S]["tasks_qb"], {}) for S in SETS}
    for S in SETS:
        if group_fixable(base[S]) != EXPECT_FIX[S]:
            raise Fail(f"self-check (b): {S} fixable runs not reproduced: {group_fixable(base[S])}")
        g = an.totals(lca.answer_level(sra, sets[S]["tasks_qb"], {u: U[u][2] for u in ids}))
        if g["fixed"] != an.totals(base[S])["differ_before"] or g["broken"]:
            raise Fail(f"self-check (c): gold labels do not fix every {S} run")
    tb = {S: an.totals(base[S]) for S in SETS}
    out = [STATUS, "", "## Self-checks",
           f"(a) S1 with the recorded replies: original batching {got_s1['orig'][0]} / {got_s1['orig'][1]}, P1 "
           f"{got_s1['P1'][0]} / {got_s1['P1'][1]}, P2 {got_s1['P2'][0]} / {got_s1['P2'][1]}, P3 {got_s1['P3'][0]} / "
           f"{got_s1['P3'][1]}, A20 {got_s1['A20'][0]} / {got_s1['A20'][1]}: reproduced",
           f"(b) 131K errors-only baseline: A131 runs {tb['A131']['runs']}, fixable {tb['A131']['differ_before']} "
           f"{json.dumps(group_fixable(base['A131']), sort_keys=True)}; RB runs {tb['RB']['runs']}, fixable "
           f"{tb['RB']['differ_before']} {json.dumps(group_fixable(base['RB']), sort_keys=True)}: reproduced",
           "(c) gold labels through the label path fix every differing run and break none (A131, RB)"]
    if a.self_check_only:
        out.append(f"SELF-CHECK-ONLY: request list and kernel input sha256 as registered; requests {len(VB['req'])}; "
                   f"no row of the session read")
        return "\n".join(out)
    # ---- rows and gates
    keys = {x["key"]: x for x in VB["req"]}
    try:
        got = ra.read_rows(a.replies, keys, set(vtp.WAYS))
    except ra.Fail as e:
        raise Fail(str(e))
    reps, gates, dets = {}, {}, {}
    for W in vtp.WAYS:
        xs = [x for x in VB["req"] if x["arm"] == W]
        rp, listed, answered, par, items, det = ra.arm_labels(xs, got, lambda x: L, an.parse_r1, sa.parse_label,
                                                              an.r1_detail)
        reps[W], gates[W], dets[W] = rp, an.gate(listed, answered, par, items), det
    out += ["", f"## Gates (every request answered and >= {int(100 * PARSE_MIN)}% of the items parsable)"]
    for W in vtp.WAYS:
        out.append(f"{W}: {json.dumps(gates[W], sort_keys=True)}")
    gold_idx = [L.index(U[u][2]) for u in ids]

    def labels_of(ways):
        cl = {u: vote(U[u][3], [reps[w].get(u, []) for w in ways], lca.checked_label) for u in ids}
        return {u: v[0] for u, v in cl.items()}, {u: v[0] for u, v in cl.items() if v[1] == "plurality"}

    def level(chk, S):
        per = lca.answer_level(sra, sets[S]["tasks_qb"], chk)
        t = an.totals(per)
        return per, t, lca.binom_exact(t["fixed"], t["broken"])

    lab20, chk20 = labels_of(vtp.WAYS)
    per, t, p = level(chk20, PRIMARY)
    dec, why = decide({W: gates[W]["passed"] for W in vtp.WAYS}, t["fixed"], t["broken"], p)
    out += ["", f"## Decision (A131, A20; GO needs every gate, fixed - broken >= {NET_MIN} and an exact two-sided "
                f"binomial p < {ALPHA} with fixed > broken)",
            f"A131: {tb['A131']['runs']} runs with single-question sub-calls in rule-resolved tasks; errors-only answer "
            f"differs from gold in {tb['A131']['differ_before']}",
            f"A131 A20: fixed {t['fixed']}, broken {t['broken']}, net {t['fixed'] - t['broken']}, unchanged "
            f"{t['runs'] - t['fixed'] - t['broken']} of {t['runs']} runs; exact two-sided p = {p:.6f}",
            f"DECISION {dec} ({why})"]
    # ---- descriptive
    out += ["", "## Descriptive (no decision; labels as indices g0..g5)"]
    variants = [("A20", lab20, chk20)] + [(W,) + labels_of([W]) for W in vtp.WAYS]
    for name, lab, chk in variants:
        for S in SETS:
            per_, t_, p_ = level(chk, S)
            out.append(f"{S} {name}: fixed {t_['fixed']}, broken {t_['broken']}, net {t_['fixed'] - t_['broken']} of "
                       f"{t_['runs']} runs; exact two-sided p = {p_:.6f}; by question group "
                       f"{json.dumps(ra.by_group(per_), sort_keys=True)}")
            if name == "A20":
                out.append(f"{S} {name}: by question type " + json.dumps(
                    {k: {"runs": v["runs"], "fixable": v["differ_before"], "fixed": v["fixed"], "broken": v["broken"]}
                     for k, v in sorted(per_.items()) if v["runs"]}))
    orig_lab = {u: U[u][3] for u in ids}
    for name, lab in [("original", orig_lab)] + [(n, l) for n, l, _ in variants]:
        err = an.signed_count_error([[L.index(lab[u])] if lab[u] is not None else [] for u in ids], gold_idx, len(L))
        out.append(f"{name}: label accuracy {pct(sum(lab[u] == U[u][2] for u in ids), len(ids))}% of {len(ids)} units; "
                   f"signed net count error per label index (judged - gold) {err}; sum of absolute errors "
                   f"{sum(abs(e) for e in err)}")
    out.append(f"A20: units with a unique plurality {len(chk20)} of {len(ids)}")
    for W in vtp.WAYS:
        d = dets[W]
        out.append(f"{W}: replies {d['replies']}; replies whose numbered lines differ in number from the batch's "
                   f"questions {d['replies_returned_count_differs']}; items not readable {d['items_unreadable']} (no "
                   f"line for the number {d['items_missing']})")
    n_same = ra.same_share([labels_of([W])[0] for W in vtp.WAYS], ids)
    out.append(f"units whose checked label is the same under all four batchings (W0-W3): {n_same} of {len(ids)} "
               f"({pct(n_same, len(ids))}%)")
    s1_texts = {U1[u][1] for u in ids1}
    for name, sel in (("question text equal to one of S1's 747 units", [u for u in ids if U[u][1] in s1_texts]),
                      ("other units", [u for u in ids if U[u][1] not in s1_texts])):
        out.append(f"{name}: units {len(sel)}; label accuracy original "
                   f"{pct(sum(orig_lab[u] == U[u][2] for u in sel), len(sel))}%, A20 "
                   f"{pct(sum(lab20[u] == U[u][2] for u in sel), len(sel))}%")
    out += ["", "Limits: designed after the exploratory result on S1 was seen; 606 of S1's 694 question texts recur in "
                "the 131K windows (labels not fully independent); another setting (131,072 tokens, max-model-len "
                "65,536; Step A-131K over two sessions; read budget with a 2,000-character cut); fixed prompts instead of "
                "the root's own (an offline upper bound); the answer level assumes exact aggregation by the root; runs "
                "not independent; one model."]
    text = "\n".join(out)
    qs = {q for T in inp["s1"][3].values() for q in T.questions} | VB["questions"]
    hits = sra.output_scan(text, set(L), qs)
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None, built=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--units", default=os.path.join(HERE, "vt_units.json"))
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
        text = run(a, built)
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
