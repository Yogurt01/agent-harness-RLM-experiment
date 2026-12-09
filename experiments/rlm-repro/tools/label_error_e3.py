"""Descriptive (post hoc, 2026-12-10): E3, systematic or random label errors (results/label-error-structure.md, section
"E3"; design fixed in that file before the run). Not pre-registered; no test, no decision. 0 GPU-h, no model or planner
call (network connections are blocked and counted). Prints aggregates only: codes g0-g5 (index in the sorted label set),
no context line, question, label name, plan, reply or answer.
Data: the 20 stored label sets of S1 (16K) and K131 (131K), each read with the registered parser ("old") and with
parser 2 (tools/parser2.py). Per data line w = the number of sets (of 20) in which its label != gold ("unknown" is wrong).
Per length and parser: lines per level (0, 1-5, 6-14, 15-20); share of all wrong items from lines with w >= 15;
consistency of the wrong outcome on those lines per gold code; Binomial(20, p) reference; the same per unit; the 13
shared in-scope lines of t17-t25 at K131.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/label_error_e3.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --out outputs/label_error_e3.txt
"""
import argparse, importlib.machinery, importlib.util, json, math, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
COMPARISON = ("compare_two", "argmax", "argmin")
LEVELS = ((0, 0, "0"), (1, 5, "1-5"), (6, 14, "6-14"), (15, 20, "15-20"))
NSETS = 20
SYS_MIN = 15
K = 6
REF_ERR = {"16K": {"old": "27.74", "p2": "19.18"}, "131K": {"old": "30.85", "p2": "21.42"}}
REF_LINES = {"16K": 776, "131K": 6364}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (checked on synthetic data)
def level_of(w):
    for lo, hi, name in LEVELS:
        if lo <= w <= hi:
            return name
    raise Fail(f"w out of range: {w}")


def outcome(code):
    """A label code (int) or None -> outcome key: 'g<i>' or 'unknown'."""
    return "unknown" if code is None else f"g{code}"


def per_item(labs, gold):
    """labs: [{item: code or None}] (one dict per set); gold {item: code} -> {item: [wrong outcome, ...]} (one entry per
    set where the item is wrong)."""
    out = {i: [] for i in gold}
    for lab in labs:
        for i, g in gold.items():
            if lab[i] != g:
                out[i].append(outcome(lab[i]))
    return out


def modal(outs):
    """(modal outcome, its count) of a non-empty list; ties by code g0..g5, then 'unknown' last."""
    c = Counter(outs)
    order = sorted(c, key=lambda o: (-c[o], o == "unknown", o))
    return order[0], c[order[0]]


def levels(wrong):
    """{level: number of items}."""
    out = Counter({name: 0 for _, _, name in LEVELS})
    for outs in wrong.values():
        out[level_of(len(outs))] += 1
    return out


def systematic_share(wrong, k=SYS_MIN):
    """(sum of w over items with w >= k, sum of w over all items)."""
    tot = sum(len(o) for o in wrong.values())
    sys_ = sum(len(o) for o in wrong.values() if len(o) >= k)
    return sys_, tot


def binom_levels(n_items, p, n=NSETS):
    """Expected items per level under Binomial(n, p) per item."""
    pm = [math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(n + 1)]
    return {name: n_items * sum(pm[lo:hi + 1]) for lo, hi, name in LEVELS}


def consistency(wrong, gold, k=SYS_MIN, ncodes=K):
    """For items with w >= k, per gold code: (items, mean c, items with c = 1, Counter of modal outcomes); key 'all' too."""
    rows = {g: [] for g in list(range(ncodes)) + ["all"]}
    for i, outs in wrong.items():
        if len(outs) < k:
            continue
        mo, m = modal(outs)
        rows[gold[i]].append((m / len(outs), mo))
        rows["all"].append((m / len(outs), mo))
    out = {}
    for g, r in rows.items():
        out[g] = (len(r), (sum(c for c, _ in r) / len(r)) if r else None, sum(c == 1 for c, _ in r), Counter(mo for _, mo in r))
    return out


# ---------------------------------------------------------------- real data
def run(a):
    p2k = load("parser2_k131", os.path.join(HERE, "parser2_k131.py"))
    p2k.block_network()
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    p2 = load("parser2", os.path.join(HERE, "parser2.py"))
    sfa, st, classify = p2.rule_modules()
    try:
        hb.check_pinned()
        B, L, Kset, rows = hb.k131(a.shards)
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    if len(L) != K or L != sorted(L) or any(l != l.lower() for l in L):
        raise Fail("label set")
    sra = B["sra"]
    order = [(f"W{w}", s) for w, s in ads.REPLY_ORDER]
    if len(order) != NSETS:
        raise Fail("number of sets")
    replies = open(os.path.join(ROOT, hb.REPLIES)).read().splitlines(True)
    import pyarrow.parquet as pq
    kinds = hb.task_kinds(rows, L, sra)
    comp131 = [t for t in sorted(rows) if kinds[t][0] in COMPARISON and kinds[t][1]]
    plans16 = [json.loads(l) for l in open(os.path.join(ROOT, an.S1_PLANS))]
    tasks16 = sorted({str(x["task_id"]) for x in plans16})
    shard = sra.load_shards(a.shards)[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
    rows16 = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
                        "task", "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks16])]).to_pylist()}
    if len(comp131) != 25:
        raise Fail("K131 comparison task count")
    out = ["Descriptive (post hoc): E3, systematic or random label errors. Codes g0-g5. No test, no decision.", ""]
    D = {}
    for name, S, R in (("16K", "S1", rows16), ("131K", "K131", rows)):
        X = B["sets"][S]
        winlab = {}
        for t, x in R.items():
            winlab.setdefault(x["context_window_id"], x["context_window_text_with_labels"])
        gold_lines = {w: [L.index(g.lower()) for d, u, q, g in sra.parse_lines(winlab[w], True)] for w in X["lines"]}
        gold_u = {}
        for w, us in X["lines"].items():
            if len(us) != len(gold_lines[w]):
                raise Fail("gold lines and units differ in number")
            for u, g in zip(us, gold_lines[w]):
                if gold_u.setdefault(u, g) != g:
                    raise Fail("a unit with two gold labels")
        if set(gold_u) != set(X["units"]):
            raise Fail("units")
        n_lines = sum(len(us) for us in X["lines"].values())
        if n_lines != REF_LINES[name]:
            raise Fail(f"{name} line count {n_lines}")
        req = {x["key"]: x for x in B["req"] if x["arm"].startswith(S + "_")}
        pat = re.compile(r'^\{"key": "' + S + r'_W[0-3]\|b\d{3}\|[1-5]"')
        lines = [l for l in replies if pat.match(l)]
        if {json.loads(l)["key"] for l in lines} != set(req) or len(lines) != len(req):
            raise Fail(f"{S} rows do not match the request list")
        old = p2k.reread(lines, req, lambda x: len(x["units"]), lambda r, n: sfa.parse_r1(r, n, L, st.parse_label))
        new = p2k.reread(lines, req, lambda x: len(x["units"]), lambda r, n: p2.parse2(r, n, L, sfa, st, classify))
        for k in order:
            if old[k] != hb.set_labels(B, S, k[0], k[1]) or set(new[k]) != set(X["units"]):
                raise Fail("old-parser re-read differs from the stored set")
        code_of = lambda lab, X=X: {u: (None if lab[u] is None else L.index(lab[u].lower())) for u in X["units"]}
        sets = {"old": [code_of(old[k]) for k in order], "p2": [code_of(new[k]) for k in order]}
        units = sorted(X["units"])
        for p in sets:
            w_ = sum(lab[u] != gold_u[u] for lab in sets[p] for u in units)
            if f"{100 * w_ / (NSETS * len(units)):.2f}" != REF_ERR[name][p]:
                raise Fail(f"{name} {p} unit-level error share differs from E2")
        line_ids = [(w, i) for w in sorted(X["lines"]) for i in range(len(X["lines"][w]))]
        unit_of = {(w, i): X["lines"][w][i] for w, i in line_ids}
        gold_l = {li: gold_u[unit_of[li]] for li in line_ids}
        D[name] = dict(X=X, R=R, sets=sets, gold_u=gold_u, gold_l=gold_l, unit_of=unit_of, units=units)
        out.append(f"## Self-checks {name}: old-parser sets = stored; parser 2 one item per unit; unit-level error shares "
                   f"old {REF_ERR[name]['old']}%, parser 2 {REF_ERR[name]['p2']}% (= E2); lines {n_lines}, units "
                   f"{len(units)}: passed")
    # ---- the 13 shared lines (K131)
    d = D["131K"]
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(comp131)}
    scope = {}
    for t in comp131:
        x = rows[t]
        ru = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        pl = sra.parse_lines(x["context_window_text_with_labels"], True)
        scope[anon[t]] = frozenset((x["context_window_id"], i) for i, (dd, u, q, g) in enumerate(pl) if sra.in_scope(ru, dd, u))
    small = [f"t{i:02d}" for i in (10, 11) + tuple(range(17, 26))]
    for tn, sc in scope.items():
        if len(sc) != (13 if tn in small else 3182):
            raise Fail(f"in-scope line count of {tn}")
    shared = scope["t17"]
    if any(scope[f"t{i}"] != shared for i in range(18, 26)) or scope["t11"] != scope["t10"] or scope["t10"] == shared:
        raise Fail("shared line sets")
    if any(li not in d["unit_of"] for li in shared):
        raise Fail("shared lines not in the K131 lines")
    out.append(f"## Self-check 131K tasks: in-scope lines t10, t11, t17-t25 = 13, others 3182; t17-t25 one set, t10-t11 "
               f"another: passed")
    # ---- measures
    for name in ("16K", "131K"):
        d = D[name]
        for p, pn in (("old", "old parser"), ("p2", "parser 2")):
            labs_l = [{li: lab[d["unit_of"][li]] for li in d["gold_l"]} for lab in d["sets"][p]]
            res = {}
            for kind, gold, labs in (("lines", d["gold_l"], labs_l), ("units", d["gold_u"], d["sets"][p])):
                wrong = per_item(labs, gold)
                lv = levels(wrong)
                s_, tot = systematic_share(wrong)
                pbar = tot / (NSETS * len(gold))
                bl = binom_levels(len(gold), pbar)
                res[kind] = (wrong, lv, s_, tot, pbar, bl)
                out.append("")
                out.append(f"## {name} {pn}, {kind} ({len(gold)}): levels of w (sets of {NSETS} wrong) | items | % | "
                           f"Binomial(20, p = {100 * pbar:.2f}%) expected items")
                for _, _, ln in LEVELS:
                    out.append(f"{name} {p} {kind} w {ln} | {lv[ln]} | {100 * lv[ln] / len(gold):.2f} | {bl[ln]:.2f}")
                out.append(f"{name} {p} {kind} systematic share (wrong items from w >= {SYS_MIN}): {s_} of {tot} = "
                           f"{100 * s_ / tot:.2f}%")
            wrong = res["lines"][0]
            cons = consistency(wrong, d["gold_l"])
            out.append(f"{name} {p} lines with w >= {SYS_MIN}, consistency of the wrong outcome | gold code | lines | mean c "
                       f"| lines with c = 1 | modal wrong outcome counts")
            for g in list(range(K)) + ["all"]:
                n_, mc, c1, mo = cons[g]
                gn = "all" if g == "all" else f"g{g}"
                out.append(f"{name} {p} cons | {gn} | {n_} | {'-' if mc is None else f'{mc:.4f}'} | {c1} | "
                           + (", ".join(f"{o} {v}" for o, v in sorted(mo.items())) if mo else "-"))
            if name == "131K":
                sh = {li: wrong[li] for li in shared}
                lv = levels(sh)
                out.append(f"131K {p} 13 shared lines (t17-t25) levels: " + ", ".join(f"w {ln}: {lv[ln]}" for _, _, ln in LEVELS)
                           + f"; w >= {SYS_MIN}: {sum(len(o) >= SYS_MIN for o in sh.values())}")
                det = sorted((d["gold_l"][li], len(o), modal(o)) for li, o in sh.items() if len(o) >= SYS_MIN)
                out.append(f"131K {p} 13 shared lines with w >= {SYS_MIN} (gold code, w, modal wrong outcome, its count): "
                           + ("; ".join(f"g{g}, {w_}, {mo}, {m}" for g, w_, (mo, m) in det) if det else "none"))
                out.append(f"131K {p} 13 shared lines, w per line (sorted): {sorted(len(o) for o in sh.values())}")
    out.append("")
    out.append(f"model or network calls made by this analysis: {p2k.CALLS['n']}")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), B["questions"])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        text = run(a)
    except Exception as e:
        if type(e).__name__ != "Fail":
            raise
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
