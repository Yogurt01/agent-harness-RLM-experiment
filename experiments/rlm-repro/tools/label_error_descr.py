"""Descriptive (post hoc, 2026-12-09): structure of label errors and answers (results/label-error-structure.md; design
fixed in that file before the run). Not pre-registered; no test, no decision. 0 GPU-h, no model or planner call (network
connections are blocked and counted). Prints aggregates only: codes g0-g5 (index in the sorted label set), no context
line, question, label name, plan, reply or answer.
Data: 16K = the 24 comparison tasks of version 32 (stored plans, 4 seeds) and the 20 stored S1 label sets; 131K = the 25
tested comparison tasks of version 33 (stored plans, 4 seeds) and the 20 stored K131 label sets; each set read with the
registered parser ("old") and with parser 2 (tools/parser2.py).
E1  gold gap between the compared labels (compare_two: the two named; argmax: highest and second highest gold count;
    argmin: lowest and second lowest; ties by count, then code) as % of the in-scope lines; groups <2, 2-5, 5-10, >=10;
    per group tasks and mean HA task score (old, parser 2); Spearman (average ranks) of gap and task score; median over
    task x set of |net_a - net_b| / gold gap in lines (gap 0 left out).
E2  controlled noise on the gold unit labels: e in {0, 2, 5, 10, 15, 20, 27}%; (s) symmetric, (m) empirical (S1 parser-2
    confusion, scaled to e), (b) biased to one code (each of g0-g5, averaged per seed); 50 seeds per cell; the stored
    plans run by a fast path of the registered executor (runner's ha_answer and oolong_synth_score on the plan's
    in-scope lines), verified equal to ha_execute on all 80 real sets first.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/label_error_descr.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --out outputs/label_error_descr.txt
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, math, os, random, re, sys, tempfile
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
COMPARISON = ("compare_two", "argmax", "argmin")
SEEDS = ("1", "2", "3", "4")
RATES = (0, 2, 5, 10, 15, 20, 27)
NSIM = 50
BINS = ((0, 2, "<2%"), (2, 5, "2-5%"), (5, 10, "5-10%"), (10, None, ">=10%"))
REF = {"16K": {"old": 1396, "p2": 1528}, "131K": {"old": 1276, "p2": 1220}}
K = 6


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (checked on synthetic data)
def compared_pair(kind, cand_codes, gcount):
    """(a, b) codes compared by the rule: compare_two the two named (in order); argmax the highest and second highest gold
    count; argmin the lowest and second lowest; ties by count, then code."""
    if kind == "compare_two":
        if len(cand_codes) != 2:
            raise Fail("compare_two needs 2 candidates")
        return cand_codes[0], cand_codes[1]
    if kind not in ("argmax", "argmin") or len(cand_codes) < 2:
        raise Fail("argmax / argmin need >= 2 candidates")
    sign = -1 if kind == "argmax" else 1
    o = sorted(cand_codes, key=lambda c: (sign * gcount[c], c))
    return o[0], o[1]


def gap_bin(g):
    for lo, hi, name in BINS:
        if g >= lo and (hi is None or g < hi):
            return name
    raise Fail("gap below 0")


def ranks(xs):
    """Average ranks (1-based) with ties."""
    o = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and xs[o[j + 1]] == xs[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    """Pearson correlation of average ranks; None when a variable is constant."""
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def pctl(xs, q):
    """Percentile q (0-100) with linear interpolation between order statistics (type 7)."""
    s = sorted(xs)
    h = (len(s) - 1) * q / 100
    lo = math.floor(h)
    if lo + 1 >= len(s):
        return float(s[-1])
    return s[lo] + (h - lo) * (s[lo + 1] - s[lo])


def median(xs):
    return pctl(xs, 50)


def rng_of(length, structure, target, e, seed):
    key = f"{length}|{structure}|{target}|{e}|{seed}"
    return random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:16], 16))


def confusion(items, k=K):
    """items: iterable of (gold code, label code or None) -> rows {i: Counter over 0..k-1 and 'u'}."""
    m = {i: Counter() for i in range(k)}
    for g, p in items:
        m[g]["u" if p is None else p] += 1
    return m


def scale_m(conf, e):
    """Per gold code the error probability min(1, r_i * e / rbar) (e as a share) and the number capped at 1."""
    n = sum(sum(r.values()) for r in conf.values())
    wrong = sum(sum(v for j, v in r.items() if j != i) for i, r in conf.items())
    rbar = wrong / n
    out, capped = {}, 0
    for i, r in conf.items():
        ni = sum(r.values())
        ri = (ni - r[i]) / ni if ni else 0.0
        q = ri * e / rbar if rbar else 0.0
        if q > 1:
            q, capped = 1.0, capped + 1
        out[i] = q
    return out, capped


def draw_weighted(rng, items):
    """items: [(outcome, weight > 0)] in a fixed order."""
    tot = sum(w for _, w in items)
    x = rng.random() * tot
    for o, w in items:
        x -= w
        if x < 0:
            return o
    return items[-1][0]


def inject(structure, units, gold, e, rng, conf=None, target=None, k=K):
    """{unit: code or None}: units in the given (sorted) order, gold {unit: code}, e a share in [0, 1]."""
    out = {}
    if structure == "s":
        for u in units:
            g = gold[u]
            if rng.random() < e:
                out[u] = [c for c in range(k) if c != g][rng.randrange(k - 1)]
            else:
                out[u] = g
    elif structure == "m":
        q, _ = scale_m(conf, e)
        rows = {}
        for i, r in conf.items():
            rows[i] = [(j, r[j]) for j in list(range(k)) + ["u"] if j != i and r[j] > 0]
        for u in units:
            g = gold[u]
            if rng.random() < q[g]:
                if not rows[g]:
                    raise Fail("an empty confusion row with a positive error probability")
                j = draw_weighted(rng, rows[g])
                out[u] = None if j == "u" else j
            else:
                out[u] = g
    elif structure == "b":
        n = len(units)
        n_other = sum(gold[u] != target for u in units)
        p = min(1.0, e * n / n_other) if n_other else 0.0
        for u in units:
            g = gold[u]
            out[u] = target if g != target and rng.random() < p else g
    else:
        raise Fail("structure")
    return out


def realised(lab, gold):
    return sum(lab[u] != gold[u] for u in gold) / len(gold)


# ---------------------------------------------------------------- fast executor path
class Fast:
    """Per (task, seed) of one length: the plan's in-scope line indices fixed once; answer by the runner's ha_answer on
    (user, label) pairs in line order; score by the runner's oolong_synth_score."""

    def __init__(self, hr, rows_by_ts, texts, gold, L, an, line_units, win_of):
        self.hr, self.L, self.gold = hr, L, gold
        self.cases, self.memo = [], {}
        for (t, s), x in sorted(rows_by_ts.items()):
            plan = an.row_plan(x, L)
            if plan is None:
                self.cases.append((t, s, None, None, None))
                continue
            text = texts[t]
            canon = sorted(l.lower() for l in (hr.ha_label_set(text) or []))
            if canon != L:
                raise Fail("the window's label set differs from L")
            lines = hr.ha_lines(text)
            units = line_units[win_of[t]]
            if len(lines) != len(units):
                raise Fail("line count")
            idx = [(units[i], u) for i, (d, u) in enumerate(lines) if not plan["users"] or u in plan["users"]]
            self.cases.append((t, s, plan, idx, None))

    def scores(self, lab):
        """{(task, seed): score} for {unit: code or None}."""
        out = {}
        for t, s, plan, idx, _ in self.cases:
            ans = None
            if plan is not None:
                pairs = [(u, None if lab[un] is None else self.L[lab[un]]) for un, u in idx]
                ans = self.hr.ha_answer(plan["operation"], plan["labels"], pairs)
            key = (t, ans)
            if key not in self.memo:
                self.memo[key] = self.hr.oolong_synth_score(self.gold[t], "" if ans is None else f"Answer: {ans}")
            out[(t, s)] = self.memo[key]
        return out


# ---------------------------------------------------------------- real data
def run(a):
    p2k = load("parser2_k131", os.path.join(HERE, "parser2_k131.py"))
    p2k.block_network()
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    mv = load("mv_analysis", os.path.join(HERE, "mv_analysis.py"))
    p2 = load("parser2", os.path.join(HERE, "parser2.py"))
    sfa, st, classify = p2.rule_modules()
    try:
        hb.check_pinned()
        B, L, Kset, rows = hb.k131(a.shards)
        text_rt = hb.build_text("ha131-a", a.shards)
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    if len(L) != K or L != sorted(L) or any(l != l.lower() for l in L):
        raise Fail("label set")
    sra = B["sra"]
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "ha131_runner.py")
        open(p, "w").write(text_rt)
        hr = load("ha131_runner", p)
    order = [(f"W{w}", s) for w, s in ads.REPLY_ORDER]
    replies = open(os.path.join(ROOT, hb.REPLIES)).read().splitlines(True)
    # ---- per length: tasks, rows, texts, gold, windows
    import pyarrow.parquet as pq
    kinds = hb.task_kinds(rows, L, sra)
    comp131 = [t for t in sorted(rows) if kinds[t][0] in COMPARISON and kinds[t][1]]
    by131 = {(str(x["task_id"]), str(x["seed"])): x for x in map(json.loads, open(os.path.join(ROOT, p2k.HA131_DIR, "results.jsonl")))}
    plans16 = [json.loads(l) for l in open(os.path.join(ROOT, an.S1_PLANS))]
    tasks16 = sorted({str(x["task_id"]) for x in plans16})
    shard = sra.load_shards(a.shards)[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
    rows16 = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
                        "task", "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks16])]).to_pylist()}
    by16 = {(str(x["task_id"]), str(x["seed"])): x for x in plans16}
    comp16 = [t for t in tasks16 if sra.scope_rule(rows16[t]["question"], rows16[t]["task"], rows16[t]["answer_type"], L)["kind"]
              in COMPARISON]
    if len(comp16) != 24 or len(comp131) != 25:
        raise Fail("comparison task counts")
    out = ["Descriptive (post hoc): structure of label errors and answers. Codes g0-g5. No test, no decision.", ""]
    D = {}
    for name, S, R, by, comp in (("16K", "S1", rows16, by16, comp16), ("131K", "K131", rows, by131, comp131)):
        X = B["sets"][S]
        win, winlab, win_of = {}, {}, {}
        for t, x in R.items():
            win.setdefault(x["context_window_id"], x["context_window_text"])
            winlab.setdefault(x["context_window_id"], x["context_window_text_with_labels"])
            win_of[t] = x["context_window_id"]
        if name == "16K":
            by = {k: v for k, v in by.items()}
        else:
            by = {k: v for k, v in by.items() if k[0] in comp}
        texts = {t: R[t]["context_window_text"] for t in R}
        gold = {t: {"answer": str(R[t]["answer"]), "answer_type": R[t]["answer_type"]} for t in R}
        gold_lines = {w: [L.index(g.lower()) for d, u, q, g in sra.parse_lines(winlab[w], True)] for w in X["lines"]}
        gold_u = {}
        for w, us in X["lines"].items():
            if len(us) != len(gold_lines[w]):
                raise Fail("gold lines and units differ in number")
            for u, g in zip(us, gold_lines[w]):
                if gold_u.setdefault(u, g) != g:
                    raise Fail("a unit with two gold labels")
        # sets, both parsers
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
        codes_old = [hb.window_codes(B, S, old[k], win) for k in order]
        if S == "K131" and codes_old != hr.HA_SET_CODES:
            raise Fail("K131 codes differ from HA_SET_CODES")
        codes_new = [hb.window_codes(B, S, new[k], win) for k in order]
        ss = {"old": an.set_scores_of(by, texts, gold, L, hr, codes_old),
              "p2": an.set_scores_of(by, texts, gold, L, hr, codes_new)}
        if S == "K131":
            if sum(ss["old"][k] == x["ha_set_scores"] for k, x in by.items()) != len(by) or len(by) != 100:
                raise Fail("K131 stored set scores not reproduced")
        else:
            if sum(ss["old"][k][0] == x["score"] for k, x in by.items()) != 144:
                raise Fail("S1 set 0 != version 32")
        cells = {p: sum(v == 1.0 for t in comp for s in SEEDS for v in ss[p][(t, s)]) for p in ss}
        if cells != REF[name]:
            raise Fail(f"{name} comparison cells {cells} != {REF[name]}")
        # fast path = ha_execute on all real sets
        fast = Fast(hr, {k: v for k, v in by.items() if k[0] in comp}, texts, gold, L, an, X["lines"], win_of)
        code_of = lambda lab, X=X: {u: (None if lab[u] is None else L.index(lab[u].lower())) for u in X["units"]}
        for p, sets in (("old", old), ("p2", new)):
            for i, k in enumerate(order):
                f = fast.scores(code_of(sets[k]))
                if any(f[(t, s)] != ss[p][(t, s)][i] for t in comp for s in SEEDS):
                    raise Fail("the fast path differs from ha_execute")
        D[name] = dict(X=X, R=R, comp=comp, ss=ss, old=old, new=new, gold_u=gold_u, gold_lines=gold_lines, fast=fast,
                       code_of=code_of, cells=cells, win_of=win_of)
        out.append(f"## Self-checks {name}: old-parser sets = stored; stored scores reproduced; comparison cells old "
                   f"{cells['old']}, parser 2 {cells['p2']} of {80 * len(comp)}; fast path = ha_execute on 40 sets: passed")
    # ---- E1
    out += ["", "## E1 gold gap between the compared labels (% of in-scope lines)"]
    for name in ("16K", "131K"):
        d = D[name]
        R, comp, X = d["R"], d["comp"], d["X"]
        gaps, gl_gap, pairs, inscope = {}, {}, {}, {}
        for t in comp:
            x = R[t]
            rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
            pl = sra.parse_lines(x["context_window_text_with_labels"], True)
            idx = [i for i, (dd, u, q, g) in enumerate(pl) if sra.in_scope(rule, dd, u)]
            gcount = Counter(d["gold_lines"][d["win_of"][t]][i] for i in idx)
            cc = [L.index(c.lower()) for c in rule["candidates"]]
            a_, b_ = compared_pair(rule["kind"], cc, gcount)
            gl_gap[t] = abs(gcount[a_] - gcount[b_])
            gaps[t] = 100 * gl_gap[t] / len(idx)
            pairs[t] = (a_, b_, gcount[a_], gcount[b_])
            inscope[t] = idx
        tm = {p: mv.task_means(d["ss"][p], comp) for p in ("old", "p2")}
        out.append(f"{name}: {len(comp)} tasks; gold gap (%) min {min(gaps.values()):.2f}, median {median(list(gaps.values())):.2f}, "
                   f"max {max(gaps.values()):.2f}")
        out.append(f"{name} group | tasks | HA fully correct, old parser (mean of task scores, %) | parser 2")
        for lo, hi, bn in BINS:
            ts = [t for t in comp if gap_bin(gaps[t]) == bn]
            f = lambda p: (f"{100 * float(sum(tm[p][t] for t in ts) / len(ts)):.2f}" if ts else "-")
            out.append(f"{name} {bn} | {len(ts)} | {f('old')} | {f('p2')}")
        for p, pn in (("old", "old parser"), ("p2", "parser 2")):
            rho = spearman([gaps[t] for t in comp], [float(tm[p][t]) for t in comp])
            out.append(f"{name} Spearman(gold gap, HA task score), {pn}: " + ("undefined" if rho is None else f"{rho:+.4f}"))
        zero = [t for t in comp if gl_gap[t] == 0]
        for p, pn, sets in (("old", "old parser", d["old"]), ("p2", "parser 2", d["new"])):
            ratios = []
            for k in order:
                lab = d["code_of"](sets[k])
                for t in comp:
                    if gl_gap[t] == 0:
                        continue
                    a_, b_, ga, gb = pairs[t]
                    us = X["lines"][d["win_of"][t]]
                    pc = Counter(lab[us[i]] for i in inscope[t])
                    ratios.append(abs((pc[a_] - ga) - (pc[b_] - gb)) / gl_gap[t])
            out.append(f"{name} |net_a - net_b| / gold gap, {pn}: median {median(ratios):.4f} over {len(ratios)} task x set "
                       f"cells; share >= 1: {100 * sum(r >= 1 for r in ratios) / len(ratios):.2f}%; tasks with gap 0 left out: "
                       f"{len(zero)}")
    # ---- E2
    conf = None
    d16 = D["16K"]
    items = []
    for k in order:
        lab = d16["code_of"](d16["new"][k])
        items += [(d16["gold_u"][u], lab[u]) for u in sorted(d16["X"]["units"])]
    conf = confusion(items)
    out += ["", f"## E2 controlled label noise on gold unit labels ({NSIM} seeds per cell; comparison fully correct, %)"]
    out.append(f"(m) confusion from the 20 S1 sets read by parser 2: {len(items)} items; per gold code error share "
               + ", ".join(f"g{i} {100 * (sum(r.values()) - r[i]) / sum(r.values()):.2f}%" for i, r in conf.items())
               + f"; overall {100 * sum(sum(v for j, v in r.items() if j != i) for i, r in conf.items()) / len(items):.2f}%")
    for name in ("16K", "131K"):
        d = D[name]
        units = sorted(d["X"]["units"])
        gold_u = d["gold_u"]
        n_runs = 4 * len(d["comp"])
        fc = lambda sc: 100 * sum(v == 1.0 for v in sc.values()) / n_runs
        obs_err = {}
        for p, sets in (("old", d["old"]), ("p2", d["new"])):
            w = sum(d["code_of"](sets[k])[u] != gold_u[u] for k in order for u in units)
            obs_err[p] = 100 * w / (len(order) * len(units))
        out.append(f"{name} reference (20 real sets): HA comparison old parser {100 * d['cells']['old'] / (80 * len(d['comp'])):.2f}%, "
                   f"parser 2 {100 * d['cells']['p2'] / (80 * len(d['comp'])):.2f}%; unit-level error share old {obs_err['old']:.2f}%, "
                   f"parser 2 {obs_err['p2']:.2f}%; units {len(units)}; runs {n_runs}")
        out.append(f"{name} e (%) | structure | mean | 2.5th pct | 97.5th pct | mean realised error share (%)")
        for e in RATES:
            es = e / 100
            for stc in ("s", "m", "b"):
                vals, rea = [], []
                per_t = {j: [] for j in range(K)}
                for seed in range(1, NSIM + 1):
                    if stc == "b":
                        v_j = []
                        for j in range(K):
                            lab = inject("b", units, gold_u, es, rng_of(name, "b", j, e, seed), target=j)
                            v = fc(d["fast"].scores(lab))
                            v_j.append(v)
                            per_t[j].append(v)
                            rea.append(realised(lab, gold_u))
                        vals.append(sum(v_j) / K)
                    else:
                        lab = inject(stc, units, gold_u, es, rng_of(name, stc, "-", e, seed), conf=conf)
                        vals.append(fc(d["fast"].scores(lab)))
                        rea.append(realised(lab, gold_u))
                out.append(f"{name} {e} | {stc} | {sum(vals) / len(vals):.2f} | {pctl(vals, 2.5):.2f} | {pctl(vals, 97.5):.2f} | "
                           f"{100 * sum(rea) / len(rea):.2f}")
                if stc == "b":
                    out.append(f"{name} {e} | b per target (mean) | " + ", ".join(
                        f"g{j} {sum(per_t[j]) / len(per_t[j]):.2f}" for j in range(K)))
                if stc == "m":
                    _, capped = scale_m(conf, es)
                    if capped:
                        out.append(f"{name} {e} | m: {capped} codes capped at probability 1")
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
