"""Checker strength and confidence: analysis (2026-11-23; family "checker strength and confidence").

Runs ONCE after the kernel output is downloaded. Prints AGGREGATES ONLY: no prompts, questions, label names, replies or
model text (the output is scanned for label names and questions; a hit stops the script). Reuses, unchanged and
pinned: tools/label_check_analysis.py (checked label, label measures, answer level, binomial test, gate of D, G),
tools/margin_gold_analysis.py (observed margin, whole-run curves, R, O), tools/labelcheck_prepare.py (units),
tools/subcall_repeat_analysis.py and tools/strategy_analysis.py.

Order (fixed; nothing later is computed when an earlier step fails):
  1. Inputs: units rebuilt with tools/labelcheck_prepare.py; the request list rebuilt with tools/csc_prepare.py must
     have the registered spec sha256 (tools/csc_units.json). Replies and scores files: every row's key in the spec, no
     duplicates. Self-checks: the recorded errors-only counts (RECORDED_QB), the pilot's G results and the recorded M1
     result of the margin-targeted gold checks (26 runs, 2,944 checks, 17 fixed, 0 broken) are reproduced.
  2. F (primary decision 1). Gate F: every F request answered without error, one served model (a registered one), and
     >= F_PARSE_MIN of the replies parsable (the gate of the pilot's D). Checked label: the unique plurality of the
     parsable replies, else the original label (the pilot's rule). Answer level as in the pilot. GO iff the gate passes,
     fixed - broken >= NET_MIN, the exact two-sided binomial test of fixed against broken rejects at ALPHA (one check,
     no Holm) and fixed > broken; else STOP with the reason. Descriptive: parse rate, label-level measures (accuracy,
     fixes, breaks, McNemar p), important errors corrected and introduced; whether the checked labels' accuracy reaches
     90% (descriptive).
  3. Gate K (decided by the project lead on 2026-11-23): the kernel's scoring sanity check passed (env.json
     "k_sanity"); every K request answered with 6 finite scores and no error; P a proper prefix of T_L for every label
     (a prefix failure is recorded as an error, counted separately). If the gate fails, K is not read (nor K-prefix):
     nothing below that uses K is computed; F is read. The share of units whose top label equals the original label is
     printed as a descriptive number (no threshold).
  4. K1 (primary decision 2; gold checker): every (run, question) pair of the 50 runs is ordered by its question's
     confidence margin (p1 - p2 of the normalized probabilities; smallest first), ties by sha256(SALT_K1, run, unit);
     the first BUDGET pairs get their gold label. GO iff fixed - broken >= NET_MIN at BUDGET checks; else STOP.
  5. Descriptive, deciding nothing: K2 (whole-run checks; runs ordered by the observed margin k of M1, then by the
     run's expected error rate under K, largest first, then sha256); W (whole runs in a sha256 order, stop at the first
     run that does not fit; draw 0 and the distribution over W_DRAWS draws, at M1's and at K1's checks); R (pairs at
     random, tools/margin_gold_analysis.random_effect); O (gold-chosen reference); K1's curve; checks to net >= 14 per
     rule; AUROC of the confidence margin for "original label correct" (747 units) and of K's probability of the
     original label (units with a parsable original label); accuracy of K's top label. K-prefix (descriptive only):
     the same probabilities from the KP rows (scored at the cut of the designated sample's own reply); AUROCs and the
     K1 order and curve with the K-prefix margin (questions without a K-prefix score last).
--self-check-only: step 1 without any reply or score (nothing written).
Exit codes: 0 done; 2 input or self-check error (nothing written).

Usage (from experiments/rlm-repro/; once, after the download):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/csc_analysis.py --shards '<scratch>/shards19/data/*.parquet' \
      --replies outputs/labelcheck/csc/labelcheck/replies.jsonl --scores outputs/labelcheck/csc/labelcheck/k_scores.jsonl \
      --env outputs/labelcheck/csc/env.json --out outputs/csc_analysis.txt
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, math, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
NET_MIN, BUDGET, ALPHA, F_PARSE_MIN, F_ACC_REF = 14, 3066, 0.05, 0.80, 90.0
SALT_K1, SALT_K2, SALT_W, W_DRAWS = "csc K1 order", "csc K2 order", "csc whole-run random", 1000
KINDS = ("argmax", "argmin", "compare_two", "count_one")
F_MODELS = ("qwen2.5-32b-instruct-awq", "mistral-small-24b-instruct-2501-awq")  # primary, fallback
BARE_LABEL = "65 of the pilot's 3,735 A replies (1.7%) were exactly a label"
RECORDED_M1 = {"runs": 26, "checks": 2944, "fixed": 17, "broken": 0}  # outputs/margin_gold_analysis.txt, line 4
GRID = (500, 1000, 1500, 2000, 2500, 2944, 3000, BUDGET, 4000, 5000, 6000, 7000, 8000, 9000)
PINNED = {"label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
          "margin_gold_analysis.py": "5d8cfd4e964ea82e2a876acf2d61dc4782d8d887f827e8e84686313ba0dd949e",
          "labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
          "subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
          "strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
          "csc_prepare.py": "50ffaaf3e1c8df093d07dadee43265e72508acbfe206248a03c16131bd9e02b2"}
STATUS = ("Checker strength and confidence (family \"checker strength and confidence\"): offline, no root; the answer "
          "level is the errors-only upper bound, not an end-to-end score; K1 uses a gold checker.")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


# ---------------------------------------------------------------- F
def f_decide(incomplete, fixed, broken, p):
    if incomplete:
        return "STOP", f"incomplete ({incomplete})"
    if fixed - broken < NET_MIN:
        return "STOP", f"answer-level net fixed runs {fixed - broken} < {NET_MIN}"
    if p > ALPHA:
        return "STOP", f"binomial test of fixed against broken not rejected (p = {p:.6f} > {ALPHA})"
    if fixed <= broken:
        return "STOP", "fixed <= broken"
    return "GO", "net fixed runs >= the threshold and the binomial test rejected with fixed > broken"


def f_part(lca, U, req, got, lab, answer_fn):
    """Lines of the F part. U: {unit: (..., gold [2], ..., original [5])}; got: {key: row}; lab(row) -> label or None;
    answer_fn(checks) -> {kind: Counter}."""
    xs = [x for x in req if x["arm"] == "F"]
    rows = [got[x["key"]] for x in xs if x["key"] in got and got[x["key"]].get("error") is None]
    served = sorted({r.get("served") for r in rows})
    g = lca.d_gate(len(xs), len(rows), sum(lab(r) is not None for r in rows))
    out = ["## F: strong checker (primary decision 1)",
           f"gate F (every request answered, parse rate >= {int(100 * F_PARSE_MIN)}%): listed {g['listed']}, answered "
           f"{g['answered']}, parsable {g['parsable']} ({g['parse_rate_pct']}%); passed (1 = yes) {g['passed']}",
           f"F served model(s): {', '.join(str(s) for s in served) if served else 'none'}"]
    incomplete = None
    if not g["passed"]:
        incomplete = "gate F failed"
    elif len(served) != 1 or served[0] not in F_MODELS:
        incomplete = "not exactly one registered served model"
    ids = sorted(U)
    reps = {u: [] for u in ids}
    for x in xs:
        r = got.get(x["key"])
        if r is not None and r.get("error") is None:
            reps[x["unit"]].append(lab(r))
    meas = lca.label_measures([(U[u][2], U[u][5], reps[u]) for u in ids])
    out.append(f"F: label level (descriptive) {json.dumps(meas, sort_keys=True)}")
    plur = {u: c for u, c in ((u, lca.checked_label(U[u][5], reps[u])) for u in ids) if c[1] == "plurality"}
    pacc = sum(c[0] == U[u][2] for u, c in plur.items())
    out.append(f"F: accuracy of the checked labels {meas['acc_checked_pct']}% (>= {F_ACC_REF}%: "
               f"{'yes' if (meas['acc_checked_pct'] or 0) >= F_ACC_REF else 'no'}); accuracy of F's unique plurality "
               f"where it exists {pacc} of {len(plur)}"
               f"{f' ({100 * pacc / len(plur):.1f}%)' if plur else ''} (descriptive)")
    res = {"incomplete": incomplete, "gate": g}
    if incomplete is None:
        cl = {u: lca.checked_label(U[u][5], reps[u]) for u in ids}
        tot = Counter()
        for v in answer_fn({u: c[0] for u, c in cl.items() if c[1] == "plurality"}).values():
            tot.update(v)
        p = lca.binom_exact(tot["fixed"], tot["broken"])
        out.append(f"F: answer level fixed {tot['fixed']}, broken {tot['broken']}, net {tot['fixed'] - tot['broken']} of "
                   f"{tot['runs']} runs; important errors corrected {tot['important_fixed']}, introduced "
                   f"{tot['important_broken']}")
        out.append(f"F: exact two-sided binomial test of fixed against broken p = {p:.6f} (level {ALPHA}, no Holm)")
        d, why = f_decide(None, tot["fixed"], tot["broken"], p)
        res.update(fixed=tot["fixed"], broken=tot["broken"], p=p)
    else:
        d, why = f_decide(incomplete, 0, 0, 1.0)
    out.append(f"F: DECISION {d} ({why})")
    res["decision"] = d
    return out, res


# ---------------------------------------------------------------- K
def normalize(scores):
    m = max(scores)
    e = [math.exp(s - m) for s in scores]
    z = sum(e)
    return [x / z for x in e]


def valid(r, labels):
    sc = r.get("scores") if r else None
    return (r is not None and r.get("error") is None and isinstance(sc, list) and len(sc) == len(labels)
            and all(isinstance(x, (int, float)) and math.isfinite(x) for x in sc))


def k_table(rows, ids, labels, partial=False):
    """{unit: {"p": {label: prob}, "top": label, "margin": p1 - p2}}. Without partial: (None, reason) when a unit of
    ids lacks a valid row; with partial: the units of ids with a valid row."""
    by = {r["unit"]: r for r in rows}
    tab = {}
    for u in ids:
        r = by.get(u)
        if not valid(r, labels):
            if partial:
                continue
            return None, "a unit without 6 finite scores and no error"
        p = normalize(r["scores"])
        srt = sorted(range(len(p)), key=lambda i: (-p[i], i))
        tab[u] = {"p": dict(zip(labels, p)), "top": labels[srt[0]], "margin": p[srt[0]] - p[srt[1]]}
    return tab, None


def k_gate(sanity, rows, ids, labels):
    """Gate K: scoring sanity check passed, every unit with a valid row, no prefix failure."""
    by = {r["unit"]: r for r in rows}
    errors = [by[u].get("error") for u in ids if u in by and by[u].get("error")]
    prefix = sum("prefix" in e for e in errors)
    answered = sum(valid(by.get(u), labels) for u in ids)
    ok = int(bool(sanity) and answered == len(ids) and prefix == 0)
    return {"sanity": int(bool(sanity)), "listed": len(ids), "answered": answered, "errors": len(errors),
            "prefix_failures": prefix, "passed": ok}


def agreement(tab, orig):
    """Descriptive: units (with a parsable original label and a score) whose top label equals the original label."""
    base = [u for u in orig if orig[u] is not None and u in tab]
    agree = sum(tab[u]["top"] == orig[u] for u in base)
    return agree, len(base)


def auroc(pos, neg):
    """P(score of a class-1 item > score of a class-0 item), ties 1/2 (Mann-Whitney); None when a class is empty."""
    if not pos or not neg:
        return None
    allv = sorted([(v, 1) for v in pos] + [(v, 0) for v in neg])
    rank_sum, i = 0.0, 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        avg = (i + 1 + j) / 2
        rank_sum += avg * sum(1 for k in range(i, j) if allv[k][1] == 1)
        i = j
    return (rank_sum - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def unit_of(it, q):
    u = it["uid"].get(q)
    if u is None:
        raise Fail("a run's question has no unit id")
    return u


def k1_order(items, tab, missing_last=False):
    """Pairs by their question's margin (smallest first), ties by sha256; with missing_last, questions without a score
    come after all others (else a missing score stops the analysis)."""
    pairs = [(it["key"], q, unit_of(it, q)) for it in items for q in it["pr"]]
    for _, _, u in pairs:
        if u not in tab and not missing_last:
            raise Fail("a run's question has no K score")
    return sorted(pairs, key=lambda x: (tab[x[2]]["margin"] if x[2] in tab else math.inf,
                                        sha(f"{SALT_K1}\x1f{x[0]}\x1f{x[2]}")))


def pair_curve(mg, lca, sra, items, pairs):
    """After each check of the ordered (run, question, unit) pairs: (fixed, broken) totals, and the per-run states."""
    by = {it["key"]: it for it in items}
    sel = {k: set() for k in by}
    state = {k: (0, 0) for k in by}
    f = b = 0
    curve = []
    for key, q, _ in pairs:
        sel[key].add(q)
        fx, br = mg.effect(lca, sra, by[key], sel[key])
        f, b = f + fx - state[key][0], b + br - state[key][1]
        state[key] = (fx, br)
        curve.append((f, b))
    return curve


def pair_summary(mg, lca, sra, items, pairs, budget=BUDGET, net_min=NET_MIN):
    curve = pair_curve(mg, lca, sra, items, pairs)
    n = min(budget, len(pairs))
    f, b = curve[n - 1] if n else (0, 0)
    by = {it["key"]: it for it in items}
    sel = {}
    for key, q, _ in pairs[:n]:
        sel.setdefault(key, set()).add(q)
    kind = {k: Counter() for k in KINDS}
    for key, s in sel.items():
        fx, br = mg.effect(lca, sra, by[key], s)
        a = kind[by[key]["kind"]]
        a["runs"] += 1
        a["checks"] += len(s)
        a["fixed"] += fx
        a["broken"] += br
    need = next((i + 1 for i, (x, y) in enumerate(curve) if x - y >= net_min), None)
    return {"checks": n, "fixed": f, "broken": b, "net": f - b, "by_kind": kind, "checks_to_net_min": need,
            "decision": "GO" if f - b >= net_min else "STOP", "curve": curve}


def run_error_rate(it, tab):
    """Mean over the run's labels of 1 - K's probability of the run's own parsed label (unparsable: 1)."""
    vals = []
    for q, p in it["pr"].items():
        u = unit_of(it, q)
        vals.append(1.0 if p is None else 1.0 - tab[u]["p"].get(p, 0.0))
    return sum(vals) / len(vals)


def k2_order(mg, sra, items, tab):
    return sorted(items, key=lambda it: (mg.observed_k(sra, it), -run_error_rate(it, tab),
                                         sha(f"{SALT_K2}\x1f{it['key']}")))


def whole_runs(lca, sra, mg, items):
    """Per run: (key, number of labels, differs from gold). A whole-run gold check fixes a differing run, never breaks."""
    out = []
    for it in items:
        fx, br = mg.effect(lca, sra, it, set(it["pr"]))
        if br:
            raise Fail("a whole-run gold check broke a run")
        out.append((it["key"], len(it["pr"]), fx))
    return out


def w_at(runs, n, draw):
    """W: runs in the order sha256(SALT_W, draw, run); whole runs until the first that does not fit n checks."""
    c = f = taken = 0
    for key, size, fx in sorted(runs, key=lambda r: sha(f"{SALT_W}\x1f{draw}\x1f{r[0]}")):
        if c + size > n:
            break
        c, f, taken = c + size, f + fx, taken + 1
    return {"runs": taken, "checks": c, "fixed": f, "broken": 0, "net": f}


def w_dist(runs, n, draws=W_DRAWS):
    nets = sorted(w_at(runs, n, d)["net"] for d in range(draws))
    q = lambda x: nets[min(len(nets) - 1, max(0, math.ceil(x * len(nets)) - 1))]
    return {"mean": round(sum(nets) / len(nets), 2), "p05": q(0.05), "p50": q(0.50), "p95": q(0.95),
            "share_net_ge_14": round(sum(v >= NET_MIN for v in nets) / len(nets), 3),
            "share_net_ge_17": round(sum(v >= 17 for v in nets) / len(nets), 3)}


def aurocs(tab, U):
    """AUROC of the margin for 'original label correct' (units in tab) and of p(original label) (those with a parsable
    original label)."""
    ids = sorted(tab)
    correct = {u: U[u][5] is not None and U[u][5] == U[u][2] for u in ids}
    a_m = auroc([tab[u]["margin"] for u in ids if correct[u]], [tab[u]["margin"] for u in ids if not correct[u]])
    base = [u for u in ids if U[u][5] is not None]
    a_p = auroc([tab[u]["p"][U[u][5]] for u in base if correct[u]],
                [tab[u]["p"][U[u][5]] for u in base if not correct[u]])
    return a_m, a_p, len(ids), sum(correct.values()), len(base)


def fmt(x):
    return "n/a" if x is None else f"{x:.3f}"


def kp_part(mg, lca, sra, items, U, labels, kprows):
    """K-prefix (descriptive only)."""
    ids = sorted(U)
    tab, _ = k_table(kprows, ids, labels, partial=True)
    errs = [r.get("error") for r in kprows if r.get("error")]
    out = ["## K-prefix (descriptive only, no decision): scored at the cut of the designated sample's own reply",
           f"KP: listed {len(kprows)} rows; scored {len(tab)} units; errors {len(errs)} (prefix failures "
           f"{sum('prefix' in e for e in errs)})"]
    if not tab:
        return out
    a_m, a_p, n, nc, nb = aurocs(tab, U)
    ag, nag = agreement(tab, {u: U[u][5] for u in ids})
    out.append(f"KP: units {n}, original label correct {nc}; AUROC of the margin {fmt(a_m)}; AUROC of p(original label) "
               f"(units {nb}) {fmt(a_p)}; top label equal to the original label {ag} of {nag}")
    s = pair_summary(mg, lca, sra, items, k1_order(items, tab, missing_last=True))
    out.append(f"KP-K1 (K1's order with the K-prefix margin; questions without a K-prefix score last): at the budget "
               f"checks {s['checks']}, fixed {s['fixed']}, broken {s['broken']}, net {s['net']}; checks to reach net "
               f"{NET_MIN}: {s['checks_to_net_min'] if s['checks_to_net_min'] is not None else 'not reached'}")
    out.append("KP-K1: curve (checks:fixed/broken) " + " ".join(
        f"{n}:{s['curve'][n - 1][0]}/{s['curve'][n - 1][1]}" for n in GRID if n <= len(s["curve"])))
    return out


def k_part(mg, lca, sra, items, U, labels, krows, runs_w, sanity=True):
    ids = sorted(U)
    out = ["## K: confidence of the sub-model (gate, then primary decision 2: K1)"]
    kr = [r for r in krows if r.get("arm", "K") == "K"]
    g = k_gate(sanity, kr, ids, labels)
    out.append(f"gate K (scoring sanity check passed, every K request answered with 6 finite scores, no prefix failure): "
               f"sanity {g['sanity']}; listed {g['listed']}, answered {g['answered']}, errors {g['errors']} (prefix "
               f"failures {g['prefix_failures']}); passed (1 = yes) {g['passed']}")
    if not g["passed"]:
        out.append("K: gate K failed; by the pre-registered rule K (and K-prefix) is not read.")
        out.append("K1: DECISION STOP (gate K failed: K not read)")
        return out, {"decision": "STOP", "read": False, "gate": g}
    tab, _ = k_table(kr, ids, labels)
    ag, nag = agreement(tab, {u: U[u][5] for u in ids})
    out.append(f"K (descriptive, no threshold): top label equal to the original label {ag} of {nag} "
               f"({100 * ag / nag:.1f}%); K scores a bare-label reply, which the 4B rarely writes ({BARE_LABEL}), so "
               f"this agreement is not expected to be high")
    a_m, a_p, n, nc, nb = aurocs(tab, U)
    top_acc = sum(tab[u]["top"] == U[u][2] for u in ids)
    out.append(f"K (descriptive): units {n}, original label correct {nc}; AUROC of the confidence margin for 'original "
               f"label correct' {fmt(a_m)}; AUROC of K's probability of the original label (units {nb}) {fmt(a_p)}; "
               f"K's top label equal to gold {top_acc} of {len(ids)} ({100 * top_acc / len(ids):.1f}%)")
    pairs = k1_order(items, tab)
    s = pair_summary(mg, lca, sra, items, pairs)
    rnd = mg.random_effect(lca, sra, items, s["checks"])
    w0 = w_at(runs_w, s["checks"], 0)
    out.append(f"K1: at the budget: checks {s['checks']}, fixed {s['fixed']}, broken {s['broken']}, net {s['net']}; "
               f"checks to reach net {NET_MIN} on the full order: "
               f"{s['checks_to_net_min'] if s['checks_to_net_min'] is not None else 'not reached'}")
    out.append("K1: by kind at the budget: " + "; ".join(
        f"{k} runs touched {s['by_kind'][k]['runs']}, checks {s['by_kind'][k]['checks']}, fixed "
        f"{s['by_kind'][k]['fixed']}, broken {s['by_kind'][k]['broken']}" for k in KINDS))
    out.append("K1: curve (checks:fixed/broken) " + " ".join(
        f"{n}:{s['curve'][n - 1][0]}/{s['curve'][n - 1][1]}" for n in GRID if n <= len(s["curve"])))
    out.append(f"K1 against the controls at {s['checks']} checks (descriptive): R fixed {rnd['fixed']}, broken "
               f"{rnd['broken']}; W (draw 0) runs {w0['runs']}, checks {w0['checks']}, fixed {w0['fixed']}")
    out.append(f"K1: DECISION {s['decision']} (primary decision 2; net {s['net']} "
               f"{'>=' if s['net'] >= NET_MIN else '<'} {NET_MIN} with {s['checks']} <= {BUDGET} checks)")
    pts = mg.curve(lca, sra, [(it, set(it["pr"])) for it in k2_order(mg, sra, items, tab)])
    s2 = mg.summary(pts, BUDGET, NET_MIN)
    out.append(f"K2 (descriptive, no decision; whole runs by observed margin, then K's expected error rate): runs "
               f"checked {s2['runs']}, checks {s2['checks']}, fixed {s2['fixed']}, broken {s2['broken']}, net "
               f"{s2['net']}; checks to reach net {NET_MIN}: "
               f"{s2['checks_to_net_min'] if s2['checks_to_net_min'] is not None else 'not reached'}")
    out.append("K2: by kind at the budget: " + "; ".join(
        f"{k} runs {s2['by_kind'][k]['runs']}, checks {s2['by_kind'][k]['checks']}, fixed {s2['by_kind'][k]['fixed']}"
        for k in KINDS))
    out += [""] + kp_part(mg, lca, sra, items, U, labels, [r for r in krows if r.get("arm") == "KP"])
    return out, {"decision": s["decision"], "read": True, "gate": g, "k1": s, "k2": s2, "auroc": (a_m, a_p)}


def controls(mg, lca, sra, items, runs_w):
    out = ["## Controls (descriptive, no decision)"]
    for n in (RECORDED_M1["checks"], BUDGET):
        w0, d = w_at(runs_w, n, 0), w_dist(runs_w, n)
        r = mg.random_effect(lca, sra, items, n)
        out.append(f"at {n} checks: W draw 0 runs {w0['runs']}, checks {w0['checks']}, fixed {w0['fixed']}; W over "
                   f"{W_DRAWS} draws net mean {d['mean']}, 5th / 50th / 95th percentile {d['p05']} / {d['p50']} / "
                   f"{d['p95']}, share with net >= {NET_MIN} {d['share_net_ge_14']}, share with net >= 17 (M1's net) "
                   f"{d['share_net_ge_17']}; R fixed {r['fixed']}, broken {r['broken']}")
    opts = mg.oracle_curve(lca, sra, items)
    need = next((p["checks"] for p in opts if p["fixed"] >= NET_MIN), None)
    out.append(f"O (gold-chosen reference): checks to fix {NET_MIN} runs "
               f"{need if need is not None else 'not reached'}; to fix all {len(opts)} "
               f"{opts[-1]['checks'] if opts else 0}")
    return out


# ---------------------------------------------------------------- run
def self_check(mg, lca, sra, tasks_qb, items):
    base = lca.answer_level(sra, tasks_qb, {})
    if {k: (v["runs"], v["differ_before"]) for k, v in base.items()} != lca.RECORDED_QB:
        raise Fail("recorded errors-only counts not reproduced")
    g = lca.g_checker(sra, tasks_qb)
    if {p: (v["checks"], v["fixed"], v["broken"]) for p, v in g.items()} != mg.RECORDED_G:
        raise Fail("the pilot's G results not reproduced")
    s = mg.summary(mg.rule_curve(lca, sra, "M1", items))
    if {k: s[k] for k in RECORDED_M1} != RECORDED_M1:
        raise Fail("the recorded M1 result not reproduced")


def analyse(mg, lca, sra, U, labels, req, got, krows, lab, answer_fn, tasks_qb, sanity=True):
    items = mg.items_of(tasks_qb)
    runs_w = whole_runs(lca, sra, mg, items)
    out = [STATUS, f"units {len(U)}; answer-level runs {len(items)}, of which differ from gold "
                   f"{sum(r[2] for r in runs_w)}; budget {BUDGET} checks; GO needs net fixed runs >= {NET_MIN}", ""]
    fl, fres = f_part(lca, U, req, got, lab, answer_fn)
    kl, kres = k_part(mg, lca, sra, items, U, labels, krows, runs_w, sanity)
    out += fl + [""] + kl + [""] + controls(mg, lca, sra, items, runs_w) + [""]
    out.append("Limits: errors-only upper bound (assumes the root aggregates exactly); 50 runs from 36 tasks over 2 "
               "context windows; the confidence is computed on the designated prompt, not on each run's prompt; post "
               "hoc motivation (after the G and M1 results); F is a 4-bit quantized model of the Qwen line, like the "
               "sub-model (another generation and size), with the repetition penalty 1.05 of its generation config; "
               "two primary decisions (F and K1), each reported on its own; K1 uses a gold checker; K-prefix uses the "
               "model's own explanation, so it is not a signal available before the model answers.")
    return out, {"F": fres, "K": kres}


def run(a):
    for f, want in PINNED.items():
        if hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest() != want:
            raise Fail(f"pinned file changed: {f}")
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    mg = load("margin_gold_analysis", os.path.join(HERE, "margin_gold_analysis.py"))
    prep = load("labelcheck_prepare", os.path.join(HERE, "labelcheck_prepare.py"))
    cp = load("csc_prepare", os.path.join(HERE, "csc_prepare.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    try:
        inp = prep.build(a.shards)
    except prep.Fail as e:
        raise Fail(str(e))
    req, _ = cp.build_requests(inp, prep, sa)
    if hashlib.sha256(cp.spec_bytes(req, inp["labels"])).hexdigest() != \
            json.load(open(os.path.join(HERE, "csc_units.json")))["spec_sha256"]:
        raise Fail("rebuilt spec sha256 differs from the registered one")
    keys = {x["key"]: x for x in req}
    got, krows = {}, []
    if a.self_check_only:  # inputs and self-checks only: no reply or score is read
        tasks_qb = lca.qb_tasks(inp, a.shards, prep, sra, sa)
        items = mg.items_of(tasks_qb)
        self_check(mg, lca, sra, tasks_qb, items)
        return (f"self-check only: spec sha256 as registered; units {len(inp['units'])}; requests {len(req)}; recorded "
                f"errors-only counts, the pilot's G results and the M1 result reproduced; runs {len(items)}\n")
    for path, arms in ((a.replies, ("F",)), (a.scores, ("K", "KP"))):
        seen = set()
        for line in open(path):
            r = json.loads(line)
            if r["key"] not in keys or keys[r["key"]]["arm"] not in arms:
                raise Fail(f"a row with a key outside the spec's {'/'.join(arms)} requests")
            if r["key"] in seen:
                raise Fail("duplicate key")
            seen.add(r["key"])
            (got.__setitem__(r["key"], r) if arms == ("F",) else krows.append(r))
    L = inp["labels"]
    tasks_qb = lca.qb_tasks(inp, a.shards, prep, sra, sa)
    items = mg.items_of(tasks_qb)
    self_check(mg, lca, sra, tasks_qb, items)
    lab = lambda r: sa.parse_label((r.get("reply") or "").lower(), L)
    sanity = (json.load(open(a.env)).get("k_sanity") or {}).get("passed") == 1
    lines, _ = analyse(mg, lca, sra, inp["units"], L, req, got, krows, lab,
                       lambda checks: lca.answer_level(sra, tasks_qb, checks), tasks_qb, sanity)
    text = "\n".join(lines) + "\n"
    hits = sra.output_scan(text, set(L), {q for T in inp["s1"][3].values() for q in T.questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--replies", default="")
    ap.add_argument("--scores", default="")
    ap.add_argument("--env", default="", help="the kernel's env.json (K scoring sanity check)")
    ap.add_argument("--out", default="")
    ap.add_argument("--self-check-only", action="store_true",
                    help="inputs and self-checks only (no reply or score read, nothing written)")
    a = ap.parse_args(argv)
    if a.self_check_only:
        try:
            sys.stdout.write(run(a))
        except Fail as e:
            print(f"FAIL: {e}", file=sys.stderr)
            return 2
        return 0
    if not (a.replies and a.scores and a.env and a.out):
        print("FAIL: --replies, --scores, --env and --out are required", file=sys.stderr)
        return 2
    if os.path.exists(a.out):
        print("FAIL: --out exists (the analysis runs once)", file=sys.stderr)
        return 2
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.out, "w") as f:
        f.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
