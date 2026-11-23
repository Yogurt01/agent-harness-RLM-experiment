"""Margin-targeted gold checks (planned 2026-11-23; family "margin-targeted gold checks"; offline, no GPU).

Question: on the 50 S1 depth-1 runs of the label-check pilot's answer level (errors-only answer of commit 822da80), can a
rule that chooses which single-question labels a perfect (gold) checker checks, from observable information only, fix
at least NET_MIN = 14 more runs than it breaks with at most BUDGET = 3,066 checks (the checks of G-named)?

Observable information of a run: its parsed labels (one per question it asked in a single-question sub-call), the labels
named by the task question (rule candidates), the task kind, and the in-scope lines (dates and users are in the context
without labels). Never the gold labels, the gold answer or whether the run's answer is right.

Observed counts of a run: over the in-scope lines whose question the run asked with a parsable label, the number of
lines per parsed label. Observed margin k(run) = tools/subcall_repeat_analysis.k_min applied to these observed lines
instead of the gold ones: the fewest single-label changes that can change the run's observed answer (compare_two
max(1, ceil(|nA - nB| / 2)); argmax / argmin max(1, ceil(gap to the next candidate / 2)); count_one 1, because every
relevant error changes a count).

Rules (each fixed before it is run; runs taken in order; a run's selected labels are checked together; the order stops
at the first run whose checks no longer fit the budget). M1 is the only primary rule (it alone decides GO / STOP); M2
and M3 are descriptive (M3 is a sensitivity analysis of the count_one runs, whose observed margin is always 1):
  M1 margin, whole run:      order by (k, number of the run's labels, sha256(ORDER_SALT, run)); check every label.
  M2 margin, named labels:   same order key with the number of selected labels; check only the labels whose parsed
                             value is a candidate. Labels of a candidate's lines parsed as another label (misses) are
                             NOT checked.
  M3 margin, count_one last: as M1, but every count_one run comes after the runs of the other kinds.
Controls: R random, the first N labels of a global order of all (run, question) pairs by sha256(RANDOM_SALT, run, unit),
at the same N as each rule (descriptive). O gold-chosen reference (uses gold; descriptive): in each run whose
errors-only answer differs from gold, check exactly the run's relevant wrong labels on in-scope lines (relevance rule of
822da80); runs ordered by that number (ascending), then sha256. Correcting all of them makes the answer equal gold
(checked), so O fixes runs in the cheapest possible order among checkers that correct every relevant error of a run.

Measures: per rule the curve (cumulative checks, runs fixed, broken, net) after each run; at the budget: checks, fixed,
broken, net, by task kind; the checks needed to reach net >= 14 on the full order (descriptive); R at the same checks
(for M1 also printed as its own line: M1 against R at M1's checks, descriptive); O's curve and the checks it needs for
14 fixed runs.
Decision (M1 only; no statistical test: the checker is gold): GO if M1's net >= NET_MIN at its budget end point; else
STOP. M2, M3, R and O are printed in full and decide nothing.

Inputs and self-checks (stop on failure): tools/labelcheck_prepare.build (spec sha256 as registered) and
tools/label_check_analysis.qb_tasks (pinned sha256); the recorded errors-only counts (RECORDED_QB) and the pilot's G
results (G-all 9,251 checks, 32 fixed, 0 broken; G-named 3,066, 7, 1; G-random 3,066, 6, 0;
outputs/labelcheck_analysis.txt lines 32-34) reproduced. No reply of the pilot is read. Output: aggregates only, scanned
for label names and questions. Exit 0 = done; 2 = input or self-check error.
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
NET_MIN, BUDGET = 14, 3066
ORDER_SALT, RANDOM_SALT = "margin-gold order", "margin-gold random"
RULES = ("M1", "M2", "M3")
PRIMARY = "M1"
KINDS = ("argmax", "argmin", "compare_two", "count_one")
PINNED = {"label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
          "labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
          "subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
          "strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e"}
RECORDED_G = {"G-all": (9251, 32, 0), "G-named": (3066, 7, 1), "G-random": (3066, 6, 0)}
GRID = (500, 1000, 1500, 2000, 2500, 3000, BUDGET, 4000, 5000, 6000, 7000, 8000, 9000)


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


# ---------------------------------------------------------------- per-run items
def items_of(tasks_qb):
    """One item per run with at least one single-question label (the 50 runs of the pilot's answer level)."""
    out = []
    for kind, rule, gl, g_ans, runs, uid in tasks_qb:
        if kind not in KINDS:
            raise Fail(f"unexpected kind {kind}")
        gold_of = {q: lab for _, _, q, lab in gl}
        for key, pr in runs:
            if pr:
                out.append({"key": key, "kind": kind, "rule": rule, "gl": gl, "g_ans": g_ans, "pr": pr, "uid": uid,
                            "gold_of": gold_of})
    return out


def observed_k(sra, it):
    """k_min on the observed lines: in-scope lines whose question the run asked with a parsable label."""
    lines = [(u, it["pr"][q]) for d, u, q, _ in it["gl"]
             if sra.in_scope(it["rule"], d, u) and it["pr"].get(q) is not None]
    return sra.k_min(it["rule"], lines)


def select(rule_name, it):
    if rule_name in ("M1", "M3"):
        return set(it["pr"])
    return {q for q, p in it["pr"].items() if p is not None and p in it["rule"]["candidates"]}


def order(sra, rule_name, items):
    def key(it):
        k = (observed_k(sra, it), len(select(rule_name, it)), sha(f"{ORDER_SALT}\x1f{it['key']}"))
        return ((it["kind"] == "count_one",) + k) if rule_name == "M3" else k
    return sorted(items, key=key)


def effect(lca, sra, it, sel):
    """(fixed, broken) of one run when the questions in sel get their gold label."""
    new = {q: (it["gold_of"].get(q, p) if q in sel else p) for q, p in it["pr"].items()}
    before = lca.errors_only_answer(sra, it["rule"], it["gl"], it["pr"], it["g_ans"])
    after = lca.errors_only_answer(sra, it["rule"], it["gl"], new, it["g_ans"])
    return int((not before) and after), int(before and not after)


def curve(lca, sra, seq):
    """seq: [(item, selected questions)] in order -> list of points (checks, fixed, broken, kind, run fixed, run
    broken, run checks) after each run."""
    pts, c, f, b = [], 0, 0, 0
    for it, sel in seq:
        fx, br = effect(lca, sra, it, sel)
        c, f, b = c + len(sel), f + fx, b + br
        pts.append({"checks": c, "fixed": f, "broken": b, "kind": it["kind"], "dfix": fx, "dbrk": br,
                    "dchk": len(sel)})
    return pts


def at_budget(pts, budget=BUDGET):
    """Points taken in order until the first that exceeds the budget."""
    taken = []
    for p in pts:
        if p["checks"] > budget:
            break
        taken.append(p)
    return taken


def summary(pts, budget=BUDGET, net_min=NET_MIN):
    taken = at_budget(pts, budget)
    end = taken[-1] if taken else {"checks": 0, "fixed": 0, "broken": 0}
    by = {k: Counter() for k in KINDS}
    for p in taken:
        a = by[p["kind"]]
        a["runs"] += 1
        a["checks"] += p["dchk"]
        a["fixed"] += p["dfix"]
        a["broken"] += p["dbrk"]
    need = next((p["checks"] for p in pts if p["fixed"] - p["broken"] >= net_min), None)
    net = end["fixed"] - end["broken"]
    return {"runs": len(taken), "checks": end["checks"], "fixed": end["fixed"], "broken": end["broken"], "net": net,
            "by_kind": by, "checks_to_net_min": need, "decision": "GO" if net >= net_min else "STOP"}


def rule_curve(lca, sra, rule_name, items):
    return curve(lca, sra, [(it, select(rule_name, it)) for it in order(sra, rule_name, items)])


# ---------------------------------------------------------------- controls
def random_effect(lca, sra, items, n):
    """R: the first n (run, question) pairs of the global sha256 order get their gold label."""
    pairs = sorted(((it["key"], q, it["uid"].get(q, q)) for it in items for q in it["pr"]),
                   key=lambda x: sha(f"{RANDOM_SALT}\x1f{x[0]}\x1f{x[2]}"))
    chosen = {}
    for k, q, _ in pairs[:n]:
        chosen.setdefault(k, set()).add(q)
    f = b = 0
    for it in items:
        fx, br = effect(lca, sra, it, chosen.get(it["key"], set()))
        f, b = f + fx, b + br
    return {"checks": min(n, len(pairs)), "fixed": f, "broken": b, "net": f - b}


def oracle_wrong(sra, it):
    """O: the run's relevant wrong labels on in-scope lines (uses gold)."""
    insc = {q for d, u, q, _ in it["gl"] if sra.in_scope(it["rule"], d, u)}
    return {q for q, p in it["pr"].items() if q in insc and p is not None and p != it["gold_of"].get(q, p)
            and sra.relevant(it["rule"], it["gold_of"][q], p)}


def oracle_curve(lca, sra, items):
    seq = []
    for it in items:
        before = lca.errors_only_answer(sra, it["rule"], it["gl"], it["pr"], it["g_ans"])
        if before:
            continue
        sel = oracle_wrong(sra, it)
        if effect(lca, sra, it, sel) != (1, 0):
            raise Fail("O: correcting every relevant wrong label did not fix a run")
        seq.append((len(sel), sha(f"{ORDER_SALT}\x1f{it['key']}"), it, sel))
    seq.sort(key=lambda x: (x[0], x[1]))
    return curve(lca, sra, [(it, sel) for _, _, it, sel in seq])


# ---------------------------------------------------------------- report
def analyse(lca, sra, tasks_qb, budget=BUDGET, net_min=NET_MIN):
    items = items_of(tasks_qb)
    out = ["Margin-targeted gold checks (family \"margin-targeted gold checks\"): offline, gold checker, the 50 S1 "
           "depth-1 runs of the label-check pilot's answer level; errors-only upper bound, not a run score.",
           f"Runs {len(items)}; single-question labels {sum(len(it['pr']) for it in items)}; runs whose errors-only "
           f"answer differs from gold {sum(1 - lca.errors_only_answer(sra, it['rule'], it['gl'], it['pr'], it['g_ans']) for it in items)}; "
           f"budget {budget} checks; GO needs net fixed runs >= {net_min} at the budget end point", ""]
    res = {}
    for r in RULES:
        pts = rule_curve(lca, sra, r, items)
        s = summary(pts, budget, net_min)
        res[r] = (pts, s)
        rnd = random_effect(lca, sra, items, s["checks"])
        out.append(f"{r}: at the budget: runs checked {s['runs']}, checks {s['checks']}, fixed {s['fixed']}, broken "
                   f"{s['broken']}, net {s['net']}; checks to reach net {net_min} on the full order: "
                   f"{s['checks_to_net_min'] if s['checks_to_net_min'] is not None else 'not reached'}; random at "
                   f"{rnd['checks']} checks: fixed {rnd['fixed']}, broken {rnd['broken']}, net {rnd['net']}")
        out.append(f"{r}: by kind at the budget: " + "; ".join(
            f"{k} runs {s['by_kind'][k]['runs']}, checks {s['by_kind'][k]['checks']}, fixed {s['by_kind'][k]['fixed']}, "
            f"broken {s['by_kind'][k]['broken']}" for k in KINDS))
        out.append(f"{r}: curve (checks:fixed/broken after each run): " + " ".join(
            f"{p['checks']}:{p['fixed']}/{p['broken']}" for p in pts))
        if r == PRIMARY:
            out.append(f"{r} against R at the same checks (descriptive): {r} fixed {s['fixed']}, broken {s['broken']}, "
                       f"net {s['net']}; R fixed {rnd['fixed']}, broken {rnd['broken']}, net {rnd['net']} "
                       f"({s['checks']} checks each)")
            out.append(f"{r}: DECISION {s['decision']} (primary rule; net {s['net']} "
                       f"{'>=' if s['net'] >= net_min else '<'} {net_min} with {s['checks']} <= {budget} checks)")
        else:
            out.append(f"{r}: descriptive, no decision (net {s['net']} with {s['checks']} <= {budget} checks)")
    opts = oracle_curve(lca, sra, items)
    need = next((p["checks"] for p in opts if p["fixed"] >= net_min), None)
    ob = Counter()
    for p in opts:
        ob[p["kind"]] += p["dchk"]
    out += ["", f"O (gold-chosen reference, descriptive): differing runs {len(opts)}; checks to fix all "
                f"{opts[-1]['checks'] if opts else 0}; checks to fix {net_min} runs: "
                f"{need if need is not None else 'not reached'}; checks by kind (all differing runs): "
                + "; ".join(f"{k} {ob[k]}" for k in KINDS),
            "O: curve (checks:fixed): " + " ".join(f"{p['checks']}:{p['fixed']}" for p in opts),
            "R (random, descriptive) on a grid: " + " ".join(
                f"{x['checks']}:{x['fixed']}/{x['broken']}" for x in (random_effect(lca, sra, items, n) for n in GRID)),
            "",
            "Limits: errors-only upper bound (assumes the root aggregates exactly); 50 runs from 36 tasks over 2 context "
            "windows; the rules were written after the pilot's G results were seen (post hoc motivation); only M1 decides "
            "(one primary rule, fixed before the run, so no choice among rules can make GO easier); M2, M3, R and O "
            "are descriptive; no statistical test."]
    return "\n".join(out) + "\n", res


def self_check(lca, sra, tasks_qb):
    base = lca.answer_level(sra, tasks_qb, {})
    if {k: (v["runs"], v["differ_before"]) for k, v in base.items()} != lca.RECORDED_QB:
        raise Fail("recorded errors-only counts not reproduced")
    g = lca.g_checker(sra, tasks_qb)
    if {p: (v["checks"], v["fixed"], v["broken"]) for p, v in g.items()} != RECORDED_G:
        raise Fail("the pilot's G results not reproduced")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (the analysis runs once)", file=sys.stderr)
        return 2
    try:
        for f, want in PINNED.items():
            if hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest() != want:
                raise Fail(f"pinned file changed: {f}")
        lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
        prep = load("labelcheck_prepare", os.path.join(HERE, "labelcheck_prepare.py"))
        sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
        sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
        try:
            inp = prep.build(a.shards, os.path.join(HERE, "labelcheck_template_e.json"))
            req = prep.requests(inp)
        except prep.Fail as e:
            raise Fail(str(e))
        reg = json.load(open(os.path.join(HERE, "labelcheck_units.json")))
        if hashlib.sha256(prep.spec_bytes(req)).hexdigest() != reg["spec_sha256"]:
            raise Fail("rebuilt spec sha256 differs from the registered one")
        tasks_qb = lca.qb_tasks(inp, a.shards, prep, sra, sa)
        self_check(lca, sra, tasks_qb)
        text, _ = analyse(lca, sra, tasks_qb)
        qs = {q for T in inp["s1"][3].values() for q in T.questions}
        hits = sra.output_scan(text, set(inp["labels"]), qs)
        if hits[0] or hits[1]:
            raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.out, "w") as f:
        f.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
