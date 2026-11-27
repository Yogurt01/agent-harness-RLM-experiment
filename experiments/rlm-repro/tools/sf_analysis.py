"""Sub-call formats: analysis (DRAFT 2026-11-27; family "sub-call formats"; docs/gap1-go-stop-rules.md, "Sub-call
formats (offline replay)").

Runs ONCE after the kernel output is downloaded. Prints AGGREGATES ONLY: no prompts, questions, label names, replies or
model text; labels appear only as indices into the sorted label set (output scanned for label names and questions; a
hit stops the script).

Arms (Qwen3-4B-Instruct-2507, fixed prompts of kernel_labelcheck/sf_templates.json, no root):
  R3  definitions per label, multi-class; 5 seeds; checked label = the plurality of the parsable replies when unique,
      else the original label (tools/label_check_analysis.checked_label, the pilot's rule).
  R2  symmetric binary yes / no per (unit, label c), scored: p_c = exp(s_yes) / (exp(s_yes) + exp(s_no)).
  R1  "R1-keyed": numbered batches of 10; per unit 5 item labels (one per seed); an item that is missing or not
      readable counts as unparsable; checked label as R3.
Order (fixed; nothing later is computed when an earlier step fails):
  1. Inputs rebuilt with tools/sf_prepare.py (pinned files); the rebuilt spec and the templates must have the sha256 of
     tools/sf_units.json. Output rows: every key in the spec, no duplicates, R2 rows in the scores file and R3 / R1
     rows in the replies file.
  2. Self-checks: (a) the answer-level baseline reproduces the recorded errors-only counts (50 runs, 32 differ; per
     kind as tools/label_check_analysis.RECORDED_QB); (b) the pilot's A and E are reproduced from the pilot's replies
     (fixed / broken 3 / 2 and 4 / 2; results/label-check-pilot.md); (c) gold one-hot vectors through the R2 path and
     gold labels through the label path both give 32 fixed, 0 broken (G-all's 32 / 0).
  3. Gates: R2: the kernel's scoring sanity checks passed (env.json "r2_sanity") and every R2 request scored; R3:
     every request answered and >= PARSE_MIN of the replies parsable; R1: every request answered and >= PARSE_MIN of
     the items parsable. A failed gate makes the arm incomplete (p = 1 in Holm, STOP).
  4. Answer level (S1 depth-1 runs in rule-resolved tasks, the errors-only answer of 822da80): in every run, the label
     of each question the run asked is replaced by the arm's judgement; R3 and R1: the checked label where the
     plurality is unique (else the run's own label); R2, rule per question type:
       count_one    count of the target label = sum over in-scope lines of 1[p_target > 0.5];
       compare_two  the two labels A and B counted independently: sum 1[p_A > 0.5] and sum 1[p_B > 0.5];
       argmax / argmin  the line's label = argmax_c p_c (ties: the first label in label order);
     lines the run did not ask keep the gold label, asked lines without a complete R2 vector keep the run's label.
     FIXED: errors-only answer differed from gold, now equal; BROKEN: the reverse.
  5. Test per arm: exact two-sided binomial test of fixed against broken (p = 1/2); Holm over {R1, R2, R3} at ALPHA.
  6. Decision per arm: GO iff fixed - broken >= NET_RUNS_MIN and Holm rejects (and fixed > broken); else STOP.
  7. Descriptive (no decision): label accuracy, label-level fixes and breaks; R2's argmax accuracy and the share of
     units with exactly one, none, or several p_c > 0.5; signed net count error per label index over the 747 units
     (judged count - gold count; original labels for reference); runs whose errors-only answer differs from gold
     after the arm (32 of 50 with the original labels); fixed / broken by question type. Added at registration
     (descriptive only): R2 per label index, recall and false-positive rate of 1[p_c > 0.5] against gold and the mean
     p_c for gold = c and gold != c; per compare_two label pair (A, B), recall_A - recall_B and FPR_A - FPR_B (the two
     counts' errors cancel only when both are 0); units counted for >= 2 labels and for none; ties of argmax_c p_c
     (all units, and units asked in argmax / argmin tasks); R1-keyed replies whose numbered lines differ in number
     from the batch's questions, and items not readable (and with no line for their number). Labels appear only as
     indices g0..g5 of the sorted label set.

Usage (from experiments/rlm-repro/; once, after the session):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/sf_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --scores outputs/labelcheck/sf/labelcheck/sf_scores.jsonl --replies outputs/labelcheck/sf/labelcheck/replies.jsonl \
      --env outputs/labelcheck/sf/env.json --out outputs/sf_analysis.txt
  --self-check-only: step 1 (without output rows) and the self-checks of step 2; reads no row of the session.
Exit codes: 0 done; 2 input or self-check error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, math, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # reused files, unchanged (draft values; re-checked at registration)
    "tools/sf_prepare.py": "2eb0ee1812b62abfb2b1bd18b4452aa2310e0cd4abc4a4980101278c34ddd0c3",
    "tools/labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "outputs/labelcheck/s1/labelcheck/replies.jsonl": "c1654f042a591cfcfd74ad15b6f3e894081b074e36d36be2d9f4796c31e31d42",
}
PILOT_REPLIES = "outputs/labelcheck/s1/labelcheck/replies.jsonl"
RECORDED_PILOT = {"A": (3, 2), "E": (4, 2)}  # results/label-check-pilot.md, "Primary criterion"
RECORDED_MAX_FIX = (50, 32)  # runs, errors-only answer differs from gold
ALPHA, NET_RUNS_MIN, PARSE_MIN = 0.05, 14, 0.80
ARMS = ("R1", "R2", "R3")
NAME = {"R1": "R1-keyed", "R2": "R2", "R3": "R3"}
STATUS = ("Sub-call formats (family \"sub-call formats\"): offline replay with fixed prompts, no root; the answer level "
          "is the errors-only upper bound, not an end-to-end score.")
R1_LINE = re.compile(r"^\s*(?:\*\*)?[\(\[]?(\d+)[\)\]]?(?:\*\*)?\s*[:.)\-]\s*(.*)$")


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


# ---------------------------------------------------------------- pure functions (tests: tools/test_sf.py)
def parse_r1(reply, n, labels, parse_label):
    """n item labels from a numbered reply: the first line "<i>: ..." (also "i." "i)" "i -", bold or bracketed
    numbers) for each i in 1..n, parsed with parse_label; missing or unreadable items are None."""
    out = [None] * n
    seen = set()
    for line in (reply or "").splitlines():
        m = R1_LINE.match(line)
        if not m:
            continue
        i = int(m.group(1))
        if 1 <= i <= n and i not in seen:
            seen.add(i)
            out[i - 1] = parse_label(m.group(2).lower(), labels)
    return out


def p_yes(scores):
    """softmax over {yes, no} of the two whole-reply log-probabilities: P(yes)."""
    s_yes, s_no = scores
    return 1.0 / (1.0 + math.exp(s_no - s_yes))


def argmax_label(p, labels):
    return labels[max(range(len(p)), key=lambda i: (p[i], -i))]


def answer_from_counts(rule, cnt):
    """The answer of count_one and compare_two from counts per label (the strings of
    subcall_repeat_analysis.answer_of)."""
    k, c = rule["kind"], rule["candidates"]
    if k == "count_one":
        return str(cnt.get(c[0], 0))
    if k == "compare_two":
        a, b = cnt.get(c[0], 0), cnt.get(c[1], 0)
        return "more common than" if a > b else "less common than" if a < b else "same frequency as"
    raise ValueError(k)


def r2_answer(sra, rule, gl, pr, pq, labels):
    """Errors-only answer with R2's judgement on the asked questions that have a complete vector (pq: {question:
    [p_c in label order]}); see the module docstring, step 4."""
    k = rule["kind"]
    if k in ("argmax", "argmin"):
        new = {q: (argmax_label(pq[q], labels) if q in pq else lab) for q, lab in pr.items()}
        lines = []
        for d, u, q, g in gl:
            if sra.in_scope(rule, d, u):
                p = new.get(q)
                lines.append((u, p if (p is not None and p != g) else g))
        return sra.answer_of(rule, lines)
    if k not in ("count_one", "compare_two"):
        raise Fail(f"question type {k} has no R2 rule")
    cnt = Counter()
    for d, u, q, g in gl:
        if not sra.in_scope(rule, d, u):
            continue
        if q in pq:
            for c in rule["candidates"]:
                cnt[c] += pq[q][labels.index(c)] > 0.5
        else:
            p = pr.get(q)
            cnt[p if (q in pr and p is not None and p != g) else g] += 1
    return answer_from_counts(rule, cnt)


def r2_answer_level(sra, lca, tasks_qb, pvec, labels):
    """As label_check_analysis.answer_level for R2: per kind runs, differ before, fixed, broken."""
    out = {}
    for kind, rule, gl, g_ans, runs, uid in tasks_qb:
        a = out.setdefault(kind, Counter())
        for _, pr in runs:
            if not pr:
                continue
            before = lca.errors_only_answer(sra, rule, gl, pr, g_ans)
            pq = {q: pvec[uid[q]] for q in pr if uid.get(q) in pvec}
            after = r2_answer(sra, rule, gl, pr, pq, labels) == g_ans
            a["runs"] += 1
            a["differ_before"] += not before
            a["fixed"] += (not before) and after
            a["broken"] += before and not after
    return out


def r1_detail(reply, n):
    """(numbered lines returned, items 1..n with no line) of one R1-keyed reply; a returned line may carry a number
    outside 1..n or repeat a number."""
    nums = [int(m.group(1)) for line in (reply or "").splitlines() for m in [R1_LINE.match(line)] if m]
    return len(nums), sum(i not in set(nums) for i in range(1, n + 1))


def r2_rates(pvec, gold, n_labels):
    """Per label index c over the units with a complete vector: recall and false-positive rate of 1[p_c > 0.5]
    against gold (fractions), and the mean p_c for gold = c and gold != c. gold: {unit: gold label index}."""
    out = []
    for c in range(n_labels):
        pos = [pvec[u][c] for u in pvec if gold[u] == c]
        neg = [pvec[u][c] for u in pvec if gold[u] != c]
        out.append({"gold_units": len(pos), "recall": sum(p > 0.5 for p in pos) / len(pos) if pos else None,
                    "fpr": sum(p > 0.5 for p in neg) / len(neg) if neg else None,
                    "mean_p_gold_c": sum(pos) / len(pos) if pos else None,
                    "mean_p_gold_not_c": sum(neg) / len(neg) if neg else None})
    return out


def pair_gaps(rates, pairs):
    """pairs: {(index A, index B): tasks}. Per pair: tasks, recall_A - recall_B and FPR_A - FPR_B (points); errors of
    the two counts cancel only when both gaps are 0."""
    out = {}
    for (i, j), n in sorted(pairs.items()):
        ri, rj, fi, fj = rates[i]["recall"], rates[j]["recall"], rates[i]["fpr"], rates[j]["fpr"]
        out[f"g{i} vs g{j}"] = {"tasks": n,
                                "recall_gap_points": None if ri is None or rj is None else round(100 * (ri - rj), 1),
                                "fpr_gap_points": None if fi is None or fj is None else round(100 * (fi - fj), 1)}
    return out


def tied_max(p):
    """1 if the largest p_c is shared by two or more labels (argmax broken by the label order)."""
    return int(sum(x == max(p) for x in p) >= 2)


def gate(listed, answered, parsable_items, items, need_parse=True):
    """complete = every request answered; parse gate on items (replies or R1 items)."""
    rate = parsable_items / items if items else 0.0
    ok = listed > 0 and answered == listed and (not need_parse or rate >= PARSE_MIN)
    return {"listed": listed, "answered": answered, "items": items, "parsable_items": parsable_items,
            "parse_rate_pct": round(100 * rate, 1), "passed": int(ok)}


def signed_count_error(judged, gold, n_labels):
    """judged: per unit a list of label indices counted (one for a label, several or none for R2); gold: per unit the
    gold index. Returns the signed error per label index (judged count - gold count)."""
    err = [0] * n_labels
    for js, g in zip(judged, gold):
        for j in js:
            err[j] += 1
        err[g] -= 1
    return err


def totals(per_kind):
    t = Counter()
    for v in per_kind.values():
        t.update(v)
    return t


# ---------------------------------------------------------------- analysis
def read_rows(paths, keys, arms):
    got = {}
    for path in paths:
        for line in open(path):
            r = json.loads(line)
            if r.get("key") not in keys:
                raise Fail("row with a key outside the spec")
            if keys[r["key"]]["arm"] not in arms:
                raise Fail("row of an arm in the wrong file")
            if r["key"] in got:
                raise Fail("duplicate row key")
            got[r["key"]] = r
    return got


def pilot_check(sra, sa, lca, tasks_qb, U, labels):
    """(A fixed, A broken), (E fixed, E broken) from the pilot's session-1 replies."""
    reps = {"A": {u: [] for u in U}, "E": {u: [] for u in U}}
    for line in open(os.path.join(ROOT, PILOT_REPLIES)):
        r = json.loads(line)
        if r.get("arm") in reps and r.get("error") is None:
            reps[r["arm"]][r["unit"]].append(sa.parse_label((r.get("reply") or "").lower(), labels))
    out = {}
    for X, by in reps.items():
        chk = {u: v[0] for u in U for v in [lca.checked_label(U[u][5], by[u])] if v[1] == "plurality"}
        t = totals(lca.answer_level(sra, tasks_qb, chk))
        out[X] = (t["fixed"], t["broken"])
    return out


def run(a):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    try:
        inp, tj, tsha, req, batches, b, prep = sfp.build_all(a.shards, a.templates)
    except sfp.Fail as e:
        raise Fail(str(e))
    reg = json.load(open(a.units))
    if sha(b) != reg["spec_sha256"] or tsha != reg["templates_sha256"]:
        raise Fail("rebuilt spec or templates sha256 differs from the registered one")
    L, U = inp["labels"], inp["units"]
    ids = sorted(U)
    tasks_qb = lca.qb_tasks(inp, a.shards, prep, sra, sa)
    base = lca.answer_level(sra, tasks_qb, {})
    tb = totals(base)
    if {k: (v["runs"], v["differ_before"]) for k, v in base.items()} != lca.RECORDED_QB \
            or (tb["runs"], tb["differ_before"]) != RECORDED_MAX_FIX:
        raise Fail("self-check (a): recorded errors-only counts not reproduced")
    pil = pilot_check(sra, sa, lca, tasks_qb, U, L)
    if pil != RECORDED_PILOT:
        raise Fail("self-check (b): the pilot's A and E not reproduced")
    gold_vec = {u: [1.0 if lab == U[u][2] else 0.0 for lab in L] for u in ids}
    g2 = totals(r2_answer_level(sra, lca, tasks_qb, gold_vec, L))
    g1 = totals(lca.answer_level(sra, tasks_qb, {u: U[u][2] for u in ids}))
    if (g2["fixed"], g2["broken"]) != (32, 0) or (g1["fixed"], g1["broken"]) != (32, 0):
        raise Fail("self-check (c): gold through the R2 path or the label path does not give 32 / 0")
    out = [STATUS, "", "## Self-checks",
           f"(a) answer-level baseline: runs {tb['runs']}, errors-only answer differs from gold {tb['differ_before']} "
           f"(per kind as recorded): reproduced",
           f"(b) pilot A fixed / broken {pil['A'][0]} / {pil['A'][1]}, E {pil['E'][0]} / {pil['E'][1]}: reproduced",
           f"(c) gold through the R2 path {g2['fixed']} / {g2['broken']} and the label path {g1['fixed']} / "
           f"{g1['broken']}: as G-all"]
    if a.self_check_only:
        out.append(f"SELF-CHECK-ONLY: spec and templates sha256 as registered; units {len(U)}; requests {len(req)}; "
                   f"no row of the session read")
        return "\n".join(out)
    keys = {x["key"]: x for x in req}
    got = read_rows([a.scores], keys, {"R2"})
    got.update(read_rows([a.replies], keys, {"R3", "R1"}))
    env = json.load(open(a.env))
    ok = lambda r: r is not None and r.get("error") is None
    # ---- per arm judgements and gates
    g, why, checks, label_items, judged_idx = {}, {}, {}, {}, {}
    reps = {X: {u: [] for u in ids} for X in ("R3", "R1")}
    xs = [x for x in req if x["arm"] == "R3"]
    rows = [got.get(x["key"]) for x in xs]
    for x, r in zip(xs, rows):
        if ok(r):
            reps["R3"][x["unit"]].append(sa.parse_label((r.get("reply") or "").lower(), L))
    par = sum(l is not None for v in reps["R3"].values() for l in v)
    g["R3"] = gate(len(xs), sum(ok(r) for r in rows), par, sum(ok(r) for r in rows))
    xs = [x for x in req if x["arm"] == "R1"]
    rows = [got.get(x["key"]) for x in xs]
    r1d = Counter()
    for x, r in zip(xs, rows):
        if ok(r):
            labs = parse_r1(r.get("reply"), len(x["units"]), L, sa.parse_label)
            for u, lab in zip(x["units"], labs):
                reps["R1"][u].append(lab)
            ret, miss = r1_detail(r.get("reply"), len(x["units"]))
            r1d["replies"] += 1
            r1d["replies_returned_count_differs"] += ret != len(x["units"])
            r1d["items"] += len(x["units"])
            r1d["items_missing"] += miss
            r1d["items_unreadable"] += sum(l is None for l in labs)
    items = sum(len(x["units"]) for x in xs)
    par = sum(l is not None for v in reps["R1"].values() for l in v)
    g["R1"] = gate(len(xs), sum(ok(r) for r in rows), par, items)
    xs = [x for x in req if x["arm"] == "R2"]
    rows = {x["key"]: got.get(x["key"]) for x in xs}
    scored = sum(ok(r) and isinstance(r.get("scores"), list) for r in rows.values())
    san = int((env.get("r2_sanity") or {}).get("passed", 0) == 1)
    g["R2"] = {**gate(len(xs), scored, 0, 0, need_parse=False), "sanity_passed": san}
    g["R2"]["passed"] = int(g["R2"]["passed"] and san)
    pvec = {}
    for u in ids:
        rs = [rows.get(f"R2|{u}|{i}") for i in range(len(L))]
        if all(ok(r) and isinstance(r.get("scores"), list) for r in rs):
            pvec[u] = [p_yes(r["scores"]) for r in rs]
    for X in ARMS:
        why[X] = None if g[X]["passed"] else "gate failed"
    for X in ("R3", "R1"):
        cl = {u: lca.checked_label(U[u][5], reps[X][u]) for u in ids}
        checks[X] = {u: v[0] for u, v in cl.items() if v[1] == "plurality"}
        label_items[X] = [(U[u][2], U[u][5], reps[X][u]) for u in ids]
        judged_idx[X] = [[L.index(cl[u][0])] if cl[u][0] is not None else [] for u in ids]
    judged_idx["R2"] = [[i for i, p in enumerate(pvec[u]) if p > 0.5] if u in pvec else [] for u in ids]
    judged_idx["original"] = [[L.index(U[u][5])] if U[u][5] is not None else [] for u in ids]
    gold_idx = [L.index(U[u][2]) for u in ids]
    # ---- answer level, tests, decisions
    per = {"R3": lca.answer_level(sra, tasks_qb, checks["R3"]) if why["R3"] is None else {},
           "R1": lca.answer_level(sra, tasks_qb, checks["R1"]) if why["R1"] is None else {},
           "R2": r2_answer_level(sra, lca, tasks_qb, pvec, L) if why["R2"] is None else {}}
    tot = {X: totals(per[X]) for X in ARMS}
    ps = {X: lca.binom_exact(tot[X]["fixed"], tot[X]["broken"]) if why[X] is None else 1.0 for X in ARMS}
    rej = lca.holm(ps, ALPHA)
    out += ["", "## Gates"]
    for X in ARMS:
        out.append(f"{NAME[X]}: {json.dumps(g[X], sort_keys=True)}")
    out += ["", f"## Arms (primary: answer level; Holm over {{R1-keyed, R2, R3}} at {ALPHA}; GO needs fixed - broken >= "
                f"{NET_RUNS_MIN} and the binomial test rejected)",
            f"Answer level: {tb['runs']} S1 depth-1 runs in rule-resolved tasks; errors-only answer differs from gold in "
            f"{tb['differ_before']} (most runs an arm can fix)"]
    for X in ARMS:
        t = tot[X]
        if why[X] is None:
            out.append(f"{NAME[X]}: answer level fixed {t['fixed']}, broken {t['broken']}, net {t['fixed'] - t['broken']} "
                       f"of {t['runs']} runs; errors-only answer differs from gold after the arm in "
                       f"{t['differ_before'] - t['fixed'] + t['broken']} runs")
            out.append(f"{NAME[X]}: by question type " + json.dumps(
                {k: {"runs": v["runs"], "fixed": v["fixed"], "broken": v["broken"]} for k, v in sorted(per[X].items())}))
        out.append(f"{NAME[X]}: exact binomial test p = {ps[X]:.6f}; Holm rejected (1 = yes) {rej[X]}")
        d, reason = lca.decide(rej[X], t["fixed"], t["broken"], why[X])
        out.append(f"{NAME[X]}: DECISION {d} ({reason})")
    out += ["", "## Descriptive (no decision)"]
    for X in ("R3", "R1"):
        out.append(f"{NAME[X]}: label level {json.dumps(lca.label_measures(label_items[X]), sort_keys=True)}")
    if pvec:
        am = [argmax_label(pvec[u], L) for u in ids if u in pvec]
        gd = [U[u][2] for u in ids if u in pvec]
        n_pos = Counter(min(len(judged_idx["R2"][i]), 2) for i, u in enumerate(ids) if u in pvec)
        bin_ok = sum((pvec[u][i] > 0.5) == (L[i] == U[u][2]) for u in pvec for i in range(len(L)))
        out.append(f"R2: units with a complete vector {len(pvec)} of {len(ids)}; argmax accuracy "
                   f"{pct(sum(x == y for x, y in zip(am, gd)), len(am))}%; units with 0 / 1 / >= 2 labels above 0.5 "
                   f"{n_pos[0]} / {n_pos[1]} / {n_pos[2]}; binary decisions correct {pct(bin_ok, len(pvec) * len(L))}%")
    out.append(f"R1-keyed: replies {r1d['replies']}; replies whose numbered lines differ in number from the batch's "
               f"questions {r1d['replies_returned_count_differs']}; items {r1d['items']}, of which not readable "
               f"{r1d['items_unreadable']} (no line for the number {r1d['items_missing']})")
    if pvec:
        gidx = {u: L.index(U[u][2]) for u in ids}
        rates = r2_rates(pvec, gidx, len(L))
        rd = lambda v, k=1: None if v is None else round(v, k)
        out.append("R2 per label index (threshold 0.5; recall and false-positive rate in %, mean p_c): " + json.dumps(
            {f"g{c}": {"gold_units": r["gold_units"], "recall_pct": rd(None if r["recall"] is None else 100 * r["recall"]),
                       "fpr_pct": rd(None if r["fpr"] is None else 100 * r["fpr"]),
                       "mean_p_gold_c": rd(r["mean_p_gold_c"], 4), "mean_p_gold_not_c": rd(r["mean_p_gold_not_c"], 4)}
             for c, r in enumerate(rates)}))
        pairs = Counter((L.index(rule["candidates"][0]), L.index(rule["candidates"][1]))
                        for kind, rule, *_ in tasks_qb if kind == "compare_two")
        out.append("R2 compare_two label pairs (A vs B as the task names them; errors cancel only when both gaps are 0): "
                   + json.dumps(pair_gaps(rates, pairs)))
        am_units = {uid[q] for kind, rule, gl_, g_, runs, uid in tasks_qb if kind in ("argmax", "argmin")
                    for _, pr in runs for q in pr if uid.get(q) in pvec}
        out.append(f"R2 ties of argmax_c p_c (broken by the label order): units {sum(tied_max(pvec[u]) for u in pvec)} of "
                   f"{len(pvec)}; units asked in argmax / argmin tasks {sum(tied_max(pvec[u]) for u in am_units)} of "
                   f"{len(am_units)}; units counted for >= 2 labels {n_pos[2]}, for none (every p_c <= 0.5) {n_pos[0]}")
    for X in ("original", "R3", "R1", "R2"):
        out.append(f"signed net count error per label index ({NAME.get(X, X)}; 747 units; judged - gold): "
                   f"{signed_count_error(judged_idx[X], gold_idx, len(L))}")
    out += ["", "Limits: fixed prompts instead of the root's own prompts (an upper bound for an intervention the root "
                "would have to use itself); the answer level assumes exact aggregation by the root (errors-only upper "
                "bound); 50 runs from 36 tasks over 2 context windows; post hoc motivation."]
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), {q for T in inp["s1"][3].values() for q in T.questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--templates", default=os.path.join(ROOT, "kernel_labelcheck", "sf_templates.json"))
    ap.add_argument("--units", default=os.path.join(HERE, "sf_units.json"))
    ap.add_argument("--scores", default="")
    ap.add_argument("--replies", default="")
    ap.add_argument("--env", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--self-check-only", action="store_true")
    a = ap.parse_args(argv)
    if not a.self_check_only:
        if not (a.scores and a.replies and a.env and a.out):
            print("FAIL: --scores, --replies, --env and --out are required", file=sys.stderr)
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
