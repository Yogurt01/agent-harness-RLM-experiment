"""Parser 2 for batched label replies (frozen 2026-12-09 for the pre-registration "Parser re-read confirmation (K131)",
docs/gap1-go-stop-rules.md). Designed POST HOC on S1 (16K), the development data (tools/dep_unread_descr.py, C2); the
rule below is exactly the one run on S1 as tools/parser2_draft.py (renamed to this file; parse2 unchanged).

Rule (fixed): label of item i = the registered parser's label (tools/sf_analysis.parse_r1 with
tools/strategy_analysis.parse_label); if that is unreadable and the item's line falls in class (c) of
tools/dep_unread_descr.classify (the first line numbered i, as parse_r1; after normalising both - lower case, every
non-alphanumeric character -> space, spaces collapsed - the label part and exactly one label name are substrings of one
another: prefix, suffix or inner substring), the label = that one label; else unknown. An error row gives unknown for
every item (the caller passes no reply).
The modules the rule uses are pinned (DEPS, sha256 checked by check_deps()).

Module use: parse2(reply, n, labels, sfa, st, classify) -> [label or None] * n.
Script use (S1 only, the development evaluation that was run before the freeze; never reads K131 rows): prints, over the
20 stored S1 sets, unknown lines, label accuracy and net error per code before and after, and HA fully correct with
version 32's plans. Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/parser2.py --shards '../../../rlm-cache/shards19/data/*.parquet'
"""
import argparse, importlib.machinery, importlib.util, json, os, re, sys, tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
COMPARISON = ("compare_two", "argmax", "argmin")
SEEDS = ("1", "2", "3", "4")


DEPS = {  # the modules the rule uses (frozen 2026-12-09)
    "sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "dep_unread_descr.py": "a82be09fc4568568ea493a55b16c8c03f65a5f52200c9c6563ebbdfde3faf77d",
}


class Fail(Exception):
    pass


def check_deps():
    import hashlib
    for rel, h in DEPS.items():
        if hashlib.sha256(open(os.path.join(HERE, rel), "rb").read()).hexdigest() != h:
            raise Fail(f"parser dependency changed: tools/{rel}")


def rule_modules():
    """(sfa, st, classify) of the pinned modules."""
    check_deps()
    return (load("sf_analysis", os.path.join(HERE, "sf_analysis.py")), load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py")),
            load("dep_unread_descr", os.path.join(HERE, "dep_unread_descr.py")).classify)


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def parse2(reply, n, labels, sfa, st, classify):
    labs = sfa.parse_r1(reply, n, labels, st.parse_label)
    out = []
    for i, lb in enumerate(labs, 1):
        if lb is None:
            cls, hit = classify(reply, None, i, labels, sfa.R1_LINE)
            lb = hit if cls == "c" else None
        out.append(lb)
    return out


def run(a):
    check_deps()
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    sfa = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    dud = load("dep_unread_descr", os.path.join(HERE, "dep_unread_descr.py"))
    w0d = load("w0_diff_descr", os.path.join(HERE, "w0_diff_descr.py"))
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    hb.check_pinned()
    B, L, K, rows = hb.k131(a.shards)
    sra = B["sra"]
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "r.py")
        open(p, "w").write(hb.build_text("ha131-a", a.shards))
        hr = load("ha131_runner", p)
    import pyarrow.parquet as pq
    plans = [json.loads(l) for l in open(os.path.join(ROOT, an.S1_PLANS))]
    tasks16 = sorted({str(x["task_id"]) for x in plans})
    shard = sra.load_shards(a.shards)[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
    rows16 = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
                        "task", "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks16])]).to_pylist()}
    win, wl = {}, {}
    for t in tasks16:
        win.setdefault(rows16[t]["context_window_id"], rows16[t]["context_window_text"])
        wl.setdefault(rows16[t]["context_window_id"], rows16[t]["context_window_text_with_labels"])
    X = B["sets"]["S1"]
    gold_lines = {w: [g.lower() for d, u, q, g in sra.parse_lines(wl[w], True)] for w in X["lines"]}
    req = {x["key"]: x for x in B["req"] if x["arm"].startswith("S1_")}
    pat = re.compile(r'^\{"key": "S1_W[0-3]\|b\d{3}\|[1-5]"')
    old, new = {}, {}
    for line in open(os.path.join(ROOT, hb.REPLIES)):
        if not pat.match(line):
            continue
        r = json.loads(line)
        x = req[r["key"]]
        n = len(x["units"])
        k = (x["arm"].split("_")[1], x["seed"])
        if r.get("error") is None:
            o = sfa.parse_r1(r.get("reply"), n, L, st.parse_label)
            nw = parse2(r.get("reply"), n, L, sfa, st, dud.classify)
        else:
            o = nw = [None] * n
        old.setdefault(k, {}).update(zip(x["units"], o))
        new.setdefault(k, {}).update(zip(x["units"], nw))
    order = [(f"W{w}", s) for w, s in ads.REPLY_ORDER]
    for k in order:
        if old[k] != hb.set_labels(B, "S1", k[0], k[1]):
            raise Fail("self-check: the registered parser rebuilt here differs from set_labels")
    by16 = {(str(x["task_id"]), str(x["seed"])): x for x in plans}
    texts = {t: rows16[t]["context_window_text"] for t in tasks16}
    gold = {t: {"answer": str(rows16[t]["answer"]), "answer_type": rows16[t]["answer_type"]} for t in tasks16}
    rules = {t: sra.scope_rule(rows16[t]["question"], rows16[t]["task"], rows16[t]["answer_type"], L) for t in tasks16}
    comp = [t for t in tasks16 if rules[t]["kind"] in COMPARISON]
    c1 = [t for t in tasks16 if rules[t]["kind"] == "count_one"]
    out = ["Parser 2 (post hoc on S1, the development data)", ""]
    sc = {}
    for nm, labs in (("before", old), ("after", new)):
        codes = [hb.window_codes(B, "S1", labs[k], win) for k in order]
        ss = an.set_scores_of(by16, texts, gold, L, hr, codes)
        sc[nm] = ss
        fcomp = sum(v == 1.0 for t in comp for s in SEEDS for v in ss[(t, s)])
        fc1 = sum(v == 1.0 for t in c1 for s in SEEDS for v in ss[(t, s)])
        per_set = [sum(ss[(t, s)][i] == 1.0 for t in comp for s in SEEDS) for i in range(len(order))]
        tot = Counter()
        for k in order:
            cs = w0d.code_stats(labs[k], X["lines"], gold_lines, L)
            for i, v in cs.items():
                tot[(i, "net")] += v["net"]
                tot[(i, "correct")] += v["correct"]
                tot[(i, "unknown")] += v["unknown"]
                tot[(i, "gold")] += v["gold"]
        n = sum(tot[(i, "gold")] for i in range(len(L)))
        unk = sum(tot[(i, "unknown")] for i in range(len(L)))
        cor = sum(tot[(i, "correct")] for i in range(len(L)))
        out.append(f"## {nm}: 20 sets: unknown {unk} of {n} ({100 * unk / n:.2f}%); label accuracy {cor} ({100 * cor / n:.2f}%); "
                   f"HA comparison fully correct {fcomp} of {4 * len(comp) * 20} ({100 * fcomp / (80 * len(comp)):.4f}); "
                   f"count_one {fc1} of {4 * len(c1) * 20}")
        out.append(f"{nm}: net error per code, sum over 20 sets: " + " ".join(f"g{i} {tot[(i, 'net')]:+d}" for i in range(len(L))))
        out.append(f"{nm}: comparison fully correct per set (of {4 * len(comp)}), REPLY_ORDER: {per_set}")
        for j, k in enumerate(order[:4]):
            u, c_, nn = 0, 0, 0
            cs = w0d.code_stats(labs[k], X["lines"], gold_lines, L)
            u = sum(v["unknown"] for v in cs.values())
            c_ = sum(v["correct"] for v in cs.values())
            nn = sum(v["gold"] for v in cs.values())
            out.append(f"   {k[0]} s{k[1]}: unknown {u} ({100 * u / nn:.2f}%), accuracy {c_} ({100 * c_ / nn:.2f}%), net "
                       + " ".join(f"g{i} {v['net']:+d}" for i, v in cs.items()))
    if sum(v == 1.0 for t in comp for s in SEEDS for v in sc["before"][(t, s)]) != 1396:
        raise Fail("self-check: before total differs from 1,396")
    ch = Counter()
    for t in comp:
        b = sum(v == 1.0 for s in SEEDS for v in sc["before"][(t, s)])
        af = sum(v == 1.0 for s in SEEDS for v in sc["after"][(t, s)])
        ch["up" if af > b else "down" if af < b else "same"] += 1
    out.append(f"comparison tasks with a higher / lower / equal 20-set score after: {ch['up']} / {ch['down']} / {ch['same']}")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), B["questions"])
    if hits[0] or hits[1]:
        raise Fail("output scan")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    a = ap.parse_args(argv)
    try:
        print(run(a))
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
