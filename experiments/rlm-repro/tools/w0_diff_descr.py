"""Descriptive (post hoc, 2026-12-09): why the batching W0 differs from W1-W3 at 131K (results/majority-labels-harness.md,
"Descriptive (post hoc): why W0 differs"). Not pre-registered; no test, no decision. 0 GPU-h, no model call.
Prints aggregates only: label codes g0-g5 (index in the sorted label set), tasks as t01-t25 (comparison tasks of the
131K analysis in id order), no context line, question, label name, plan, reply or gold answer.

A1  batching procedures of S1 (16K) and K131 (131K): sort key, batch size, windows per batch, line-order neighbours in
    one batch, units with the same question text in the other window in the same batch, merged repeated lines.
A2  per batching W0-W3 at seed 1001 (and per length): signed net error per code (predicted lines - gold lines over both
    windows; "unknown" counts for no code), label accuracy per gold code, unknown share per gold code.
A3  131K, 25 comparison tasks: gold gap between the compared labels (compare_two: |a - b| in scope; argmax: gold leader -
    runner-up among the candidates; argmin: runner-up - gold lowest), predicted margin per set (positive = the gold
    order with that gap, 0 for "same frequency" = correct order; see margin()), and HA's score per set (the rows'
    ha_set_scores, REPLY_ORDER 0-3; equal at the 4 seeds); for the tasks where W0 is right and W1-W3 are wrong: net error
    (in scope) on the gold answer side and on the competitor, pooled per code.
A3b the user-scoped comparison tasks grouped by their in-scope lines: per set right / wrong / unknown lines; each unit
    whose label differs between W0-W3 s1001 (anonymous): gold code, status per set, and W0's status at seeds 1001-1005.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/w0_diff_descr.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --out outputs/w0_diff_descr.txt
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
WAYS = ("W0", "W1", "W2", "W3")
SEED = 1001
COMPARISON = ("compare_two", "argmax", "argmin")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


# ---------------------------------------------------------------- pure functions
def batching_stats(batches, lines, qtext):
    """batches [[unit]]; lines {window: [unit per line]}; qtext {unit: question}. Counts only."""
    bof = {u: i for i, b in enumerate(batches) for u in b}
    win_of = {u: w for w, us in lines.items() for u in us}
    multi = sum(len({win_of[u] for u in b}) > 1 for b in batches)
    nb = adj = 0
    for w, us in lines.items():
        seq = _first_occ(us)
        for a, b in zip(seq, seq[1:]):
            nb += 1
            adj += bof[a] == bof[b]
    byq = {}
    for u, q in qtext.items():
        byq.setdefault(q, []).append(u)
    pairs = [(x, y) for us in byq.values() if len(us) > 1 for i, x in enumerate(us) for y in us[i + 1:]]
    same = sum(bof[x] == bof[y] for x, y in pairs)
    merged = sum(len(us) for us in lines.values()) - len({u for us in lines.values() for u in us})
    sizes = Counter(len(b) for b in batches)
    return {"batches": len(batches), "sizes": dict(sorted(sizes.items())), "batches_two_windows": multi,
            "neighbour_pairs": nb, "neighbours_same_batch": adj, "same_text_pairs": len(pairs),
            "same_text_same_batch": same, "merged_lines": merged}


def _first_occ(us):
    seen, out = set(), []
    for u in us:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def code_stats(lab_of, lines, gold, L):
    """Per code: gold lines, predicted lines, net (pred - gold), correct lines, unknown lines (by gold code)."""
    g, p, c, unk = Counter(), Counter(), Counter(), Counter()
    for w in lines:
        for u, gl in zip(lines[w], gold[w]):
            gi = L.index(gl)
            g[gi] += 1
            lb = lab_of[u]
            if lb is None:
                unk[gi] += 1
            else:
                p[L.index(lb.lower())] += 1
                c[gi] += lb.lower() == gl
    return {i: {"gold": g[i], "pred": p[i], "net": p[i] - g[i], "correct": c[i], "unknown": unk[i]} for i in range(len(L))}


def pair_of(rule, gcnt):
    """(gold answer side, competitor) as candidate labels, and the gold gap; compare_two: (first, second) ordered so that
    side 0 has the larger gold count (equal: candidates' order)."""
    k, c = rule["kind"], rule["candidates"]
    if k == "compare_two":
        a, b = c[0], c[1]
        if gcnt[b] > gcnt[a]:
            a, b = b, a
        return a, b, gcnt[a] - gcnt[b]
    v = sorted(c, key=lambda lab: (gcnt[lab], c.index(lab)), reverse=(k == "argmax"))
    if k == "argmax":
        return v[0], v[1], gcnt[v[0]] - gcnt[v[1]]
    return v[0], v[1], gcnt[v[1]] - gcnt[v[0]]


def margin(rule, gcnt, pcnt):
    """Predicted margin in the gold order: compare_two / argmax: pred(gold side) - max pred(other candidates);
    argmin: min pred(other candidates) - pred(gold side); compare_two with a gold tie: -|a - b|."""
    k, c = rule["kind"], rule["candidates"]
    side, comp, gap = pair_of(rule, gcnt)
    others = [x for x in c if x != side]
    if k == "compare_two" and gap == 0:
        return -abs(pcnt[c[0]] - pcnt[c[1]])
    if k == "argmin":
        return min(pcnt[x] for x in others) - pcnt[side]
    return pcnt[side] - max(pcnt[x] for x in others)


# ---------------------------------------------------------------- real data
def run(a):
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    mv = load("mv_analysis", os.path.join(HERE, "mv_analysis.py"))
    mv.check_pinned()
    try:
        hb.check_pinned()
        B, L, K, rows = hb.k131(a.shards)
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    sra = B["sra"]
    import pyarrow.parquet as pq
    plans = [json.loads(l) for l in open(os.path.join(ROOT, an.S1_PLANS))]
    tasks16 = sorted({str(x["task_id"]) for x in plans})
    shard = sra.load_shards(a.shards)[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
    rows16 = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text_with_labels"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks16])]).to_pylist()}
    wl = {"K131": {}, "S1": {}}
    for x in rows.values():
        wl["K131"].setdefault(x["context_window_id"], x["context_window_text_with_labels"])
    for x in rows16.values():
        wl["S1"].setdefault(x["context_window_id"], x["context_window_text_with_labels"])
    out = ["Descriptive (post hoc): why W0 differs. Codes g0-g5 = index in the sorted label set; tasks t01-t25.", ""]
    sets = {}
    for S, name in (("S1", "16K"), ("K131", "131K")):
        X = B["sets"][S]
        if sorted(wl[S]) != sorted(X["lines"]):
            raise Fail(f"{S}: windows")
        gold = {w: [lb.lower() for d, u, q, lb in sra.parse_lines(wl[S][w], True)] for w in X["lines"]}
        if any(len(gold[w]) != len(X["lines"][w]) for w in gold):
            raise Fail(f"{S}: gold lines")
        # one gold label per unit?
        gu = {}
        for w in X["lines"]:
            for u, g in zip(X["lines"][w], gold[w]):
                gu.setdefault(u, set()).add(g)
        mixed = sum(len(v) > 1 for v in gu.values())
        qtext = {u: v[1] for u, v in X["units"].items()}
        out.append(f"## A1 {name}: {len(X['units'])} units, {sum(len(v) for v in X['lines'].values())} lines, "
                   f"{len(X['lines'])} windows; units whose lines carry more than one gold code: {mixed}")
        for W in WAYS:
            st = batching_stats(X["ways"][W], X["lines"], qtext)
            out.append(f"{name} {W}: {json.dumps(st)}")
        out.append("")
        sets[S] = {W: hb.set_labels(B, S, W, SEED) for W in WAYS}
        out.append(f"## A2 {name}, seed {SEED}: per code: gold lines | predicted lines | net (pred - gold) | label accuracy "
                   f"| unknown share (by gold code)")
        for W in WAYS:
            cs = code_stats(sets[S][W], X["lines"], gold, L)
            out.append(f"{name} {W}: " + "; ".join(
                f"g{i} {v['gold']} | {v['pred']} | {v['net']:+d} | {100 * v['correct'] / v['gold']:.2f}% | "
                f"{100 * v['unknown'] / v['gold']:.2f}%" for i, v in cs.items()))
        out.append("")
    # A3
    X = B["sets"]["K131"]
    kinds = hb.task_kinds(rows, L, sra)
    comp25 = [t for t in sorted(rows) if kinds[t][0] in COMPARISON and kinds[t][1]]
    if len(comp25) != 25:
        raise Fail("comparison tasks")
    ha_rows = [json.loads(l) for l in open(os.path.join(ROOT, mv.HA131_ROWS))]
    by = {(str(x["task_id"]), str(x["seed"])): x for x in ha_rows}
    unit_of_line = {}
    out.append("## A3 131K, 25 comparison tasks: kind | scope | in-scope lines | gold gap | per set W0-W3 s1001: predicted "
               "margin in the gold order, HA fully correct (1/0, same at the 4 seeds)")
    pooled, focus = {}, []
    for j, t in enumerate(comp25, 1):
        x = rows[t]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        w = x["context_window_id"]
        gl = sra.parse_lines(x["context_window_text_with_labels"], True)
        units = X["lines"][w]
        ins = [(u, g.lower()) for (d, us, q, g), u in zip(gl, units) if sra.in_scope(rule, d, us)]
        gcnt = Counter(g for _, g in ins)
        side, comp, gap = pair_of(rule, gcnt)
        cells, right = [], []
        for i, W in enumerate(WAYS):
            lab = sets["K131"][W]
            pcnt = Counter(lab[u].lower() for u, _ in ins if lab[u] is not None)
            sc = {by[(t, s)]["ha_set_scores"][i] for s in ("1", "2", "3", "4")}
            if len(sc) != 1:
                raise Fail("set score differs between seeds")
            ok = sc.pop() == 1.0
            right.append(ok)
            cells.append(f"{margin(rule, gcnt, pcnt):+d} {int(ok)}")
        sc_kind = rule["scope"][0]
        out.append(f"t{j:02d} | {rule['kind']} | {sc_kind} | {len(ins)} | {gap} | " + " | ".join(cells))
        if right[0] and not any(right[1:]):
            focus.append(f"t{j:02d}")
            rows_err = []
            for W in WAYS:
                lab = sets["K131"][W]
                pcnt = Counter(lab[u].lower() for u, _ in ins if lab[u] is not None)
                unk = sum(lab[u] is None for u, _ in ins)
                rows_err.append(f"{W} side {pcnt[side] - gcnt[side]:+d}, competitor {pcnt[comp] - gcnt[comp]:+d}, "
                                f"unknown {unk}")
                if W != "W0":
                    for role, lb in (("side", side), ("competitor", comp)):
                        pooled.setdefault((L.index(lb), role), []).append(pcnt[lb] - gcnt[lb])
            out.append(f"   t{j:02d} net error in scope (pred - gold): " + "; ".join(rows_err))
    out.append(f"tasks with W0 right and W1-W3 wrong: {len(focus)} ({', '.join(focus)})")
    out.append("pooled over those tasks and W1-W3 (code, role: n cells, sum of net errors): " + "; ".join(
        f"g{c} {r}: {len(v)}, {sum(v):+d}" for (c, r), v in sorted(pooled.items())))
    # A3b: user-scoped tasks grouped by their in-scope units; units whose label differs between the 4 sets
    groups = {}
    for j, t in enumerate(comp25, 1):
        x = rows[t]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        if rule["scope"][0] != "users":
            continue
        gl = sra.parse_lines(x["context_window_text_with_labels"], True)
        ins = tuple((u, g.lower()) for (d, us, q, g), u in zip(gl, X["lines"][x["context_window_id"]])
                    if sra.in_scope(rule, d, us))
        groups.setdefault(ins, []).append(f"t{j:02d}")
    st = lambda lb, g: "unknown" if lb is None else ("right" if lb.lower() == g else f"wrong g{L.index(lb.lower())}")
    w0s = {s: hb.set_labels(B, "K131", "W0", s) for s in (1001, 1002, 1003, 1004, 1005)}
    out.append("## A3b 131K user-scoped comparison tasks grouped by their in-scope lines (units anonymous)")
    for k, (ins, ts) in enumerate(sorted(groups.items(), key=lambda kv: kv[1]), 1):
        units = sorted({u for u, _ in ins}, key=lambda u: [v for v, _ in ins].index(u))
        out.append(f"group {k}: tasks {', '.join(ts)}; {len(ins)} lines, {len(units)} units")
        for W in WAYS:
            c = Counter(st(sets["K131"][W][u], g).split(" ")[0] for u, g in ins)
            out.append(f"   {W} s{SEED}: right {c['right']}, wrong {c['wrong']}, unknown {c['unknown']}")
        n = 0
        for u in units:
            g = next(g for v, g in ins if v == u)
            row = [st(sets["K131"][W][u], g) for W in WAYS]
            if len(set(row)) > 1:
                n += 1
                out.append(f"   unit {n} (gold g{L.index(g)}): W0-W3 s{SEED} " + " / ".join(row)
                           + "; W0 at seeds 1001-1005 " + " / ".join(st(w0s[s][u], g) for s in sorted(w0s)))
        out.append(f"   units whose label differs between W0-W3 s{SEED}: {n}")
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
