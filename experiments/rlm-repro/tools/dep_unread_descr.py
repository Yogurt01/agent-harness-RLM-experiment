"""Descriptive (post hoc, 2026-12-09): task dependence (C1) and unreadable labels of S1 (C2) (results/
majority-labels-harness.md, "Descriptive (post hoc): task dependence and unreadable labels"). Not pre-registered; no
test, no decision, no p recomputed. 0 GPU-h, no model call. Prints aggregates only: codes g0-g5 (index in the sorted
label set), no context line, question, label name or reply text.

C1  the comparison and count_one tasks of 16K (version 32's 36 tasks) and 131K (the 39 h131k tasks with a counting rule):
    each task's in-scope lines = (window, the data lines in scope of its rule: all lines, a user set, a month, a date
    range; tools/subcall_repeat_analysis.in_scope). Per length: number of distinct scopes and of distinct line sets;
    clusters = tasks with exactly the same line set (size of the set, number of tasks, kinds); components = tasks linked
    when their line sets share a line (same window). For the registered tests (16K: 24 comparison tasks; 131K: 25):
    clusters and components among those tasks.
C2  S1 (16K) only, the 20 stored label sets of the full-coverage replay (rows of the S1 arms only: every other row is
    skipped by its key prefix and never parsed). Each item that the registered parser (tools/sf_analysis.parse_r1 with
    tools/strategy_analysis.parse_label) leaves unreadable is put in exactly one class by a fixed rule:
      error  the request has an error (no reply);
      (a)    no reply line for the item's number (the first line matching sf_analysis.R1_LINE with that number, as
             parse_r1);
      (b)    that line has an empty label part (after normalising);
      (c)    the label part matches exactly one label, (d) two or more labels, (e) no label; "matches" = after
             normalising both (lower case, every non-alphanumeric character -> space, spaces collapsed), the label is a
             substring of the part or the part is a substring of the label (prefix, suffix and inner substring included).
    Per gold code: items, unreadable items, items per class; for (c): the share whose matched code equals gold. Word
    count of each label name by code; the most frequent class of the unreadable g1 items.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/dep_unread_descr.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --out outputs/dep_unread_descr.txt
"""
import argparse, importlib.machinery, importlib.util, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
COMPARISON = ("compare_two", "argmax", "argmin")
CLASSES = ("error", "a", "b", "c", "d", "e")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions
def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).split())


def classify(reply, error, i, labels, r1_line):
    """(class, matched label or None) of unreadable item i (1-based) of a reply."""
    if error is not None:
        return "error", None
    part = None
    for line in (reply or "").splitlines():
        m = r1_line.match(line)
        if m and int(m.group(1)) == i:
            part = m.group(2)
            break
    if part is None:
        return "a", None
    p = norm(part)
    if not p:
        return "b", None
    hits = [lab for lab in labels if norm(lab) in p or p in norm(lab)]
    if len(hits) == 1:
        return "c", hits[0]
    return ("d" if hits else "e"), None


def clusters(tasks):
    """tasks: {task: (window, frozenset of line indices)} -> (exact clusters [[tasks]], components [[tasks]])."""
    by = {}
    for t, key in sorted(tasks.items()):
        by.setdefault(key, []).append(t)
    keys = list(by)
    parent = list(range(len(keys)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if keys[i][0] == keys[j][0] and keys[i][1] & keys[j][1]:
                parent[find(i)] = find(j)
    comp = {}
    for i, k in enumerate(keys):
        comp.setdefault(find(i), []).extend(by[k])
    return list(by.values()), [sorted(v) for v in comp.values()]


# ---------------------------------------------------------------- real data
def run(a):
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    sfa = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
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
        shard, columns=["id", "context_window_id", "context_window_text_with_labels", "question", "task", "answer_type"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks16])]).to_pylist()}
    out = ["Descriptive (post hoc): task dependence (C1) and unreadable labels of S1 (C2). Codes g0-g5.", ""]
    # C1
    kinds131 = hb.task_kinds(rows, L, sra)
    sets = {"16K": (rows16, [t for t in tasks16]), "131K": (rows, [t for t in sorted(rows) if kinds131[t][0] in COMPARISON
                                                                   + ("count_one",)])}
    for name, (R, ts) in sets.items():
        info, kinds, tested = {}, {}, []
        for t in ts:
            x = R[t]
            rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
            kinds[t] = rule["kind"]
            lines = sra.parse_lines(x["context_window_text_with_labels"], True)
            info[t] = (x["context_window_id"], frozenset(i for i, (d, u, q, g) in enumerate(lines) if sra.in_scope(rule, d, u)),
                       rule["scope"][0], rule["scope"])
            if rule["kind"] in COMPARISON and (name == "16K" or kinds131[t][1]):
                tested.append(t)
        if any(kinds[t] not in COMPARISON + ("count_one",) for t in ts):
            raise Fail(f"{name}: a task without a counting rule")
        want = 24 if name == "16K" else 25
        if len(tested) != want:
            raise Fail(f"{name}: {len(tested)} tested comparison tasks")
        cl, co = clusters({t: info[t][:2] for t in ts})
        scopes = {(info[t][0], info[t][3]) for t in ts}
        out.append(f"## C1 {name}: {len(ts)} tasks ({sum(kinds[t] in COMPARISON for t in ts)} comparison, "
                   f"{sum(kinds[t] == 'count_one' for t in ts)} count_one); {len({info[t][0] for t in ts})} windows; "
                   f"{len(scopes)} distinct (window, scope); {len(cl)} distinct line sets; {len(co)} components")
        out.append(f"{name} scope types (tasks): " + json.dumps(dict(sorted(Counter(info[t][2] for t in ts).items()))))
        for c in sorted(cl, key=lambda c: (-len(c), sorted(c)[0])):
            t0 = c[0]
            k = Counter(kinds[t] for t in c)
            out.append(f"   cluster: {len(info[t0][1])} lines, scope {info[t0][2]}, {len(c)} tasks "
                       f"({', '.join(f'{v} {kk}' for kk, v in sorted(k.items()))}; {sum(t in tested for t in c)} tested)")
        tcl, tco = clusters({t: info[t][:2] for t in tested})
        out.append(f"{name} registered test ({len(tested)} comparison tasks): {len(tcl)} distinct line sets "
                   f"(tasks per set: {sorted((len(c) for c in tcl), reverse=True)}); {len(tco)} components "
                   f"(tasks per component: {sorted((len(c) for c in tco), reverse=True)})")
        out.append("")
    # C2
    X = B["sets"]["S1"]
    wl = {}
    for x in rows16.values():
        wl.setdefault(x["context_window_id"], x["context_window_text_with_labels"])
    gold_u = {}
    for w, us in X["lines"].items():
        for u, (d, uu, q, g) in zip(us, sra.parse_lines(wl[w], True)):
            gold_u[u] = g.lower()
    req = {x["key"]: x for x in B["req"] if x["arm"].startswith("S1_")}
    pat = re.compile(r'^\{"key": "S1_W[0-3]\|b\d{3}\|[1-5]"')
    seen, items = set(), Counter()
    per = {i: Counter() for i in range(len(L))}
    cmatch = {i: Counter() for i in range(len(L))}
    for line in open(os.path.join(ROOT, hb.REPLIES)):
        if not pat.match(line):
            continue
        r = json.loads(line)
        x = req.get(r["key"])
        if x is None or r["key"] in seen:
            raise Fail("unknown or duplicate S1 row")
        seen.add(r["key"])
        n = len(x["units"])
        labs = sfa.parse_r1(r.get("reply"), n, L, st.parse_label) if r.get("error") is None else [None] * n
        for i, (u, lb) in enumerate(zip(x["units"], labs), 1):
            gi = L.index(gold_u[u])
            per[gi]["items"] += 1
            if lb is not None:
                continue
            per[gi]["unreadable"] += 1
            cls, hit = classify(r.get("reply"), r.get("error"), i, L, sfa.R1_LINE)
            per[gi][cls] += 1
            if cls == "c":
                cmatch[gi][L.index(hit)] += 1
    if seen != set(req):
        raise Fail(f"S1 rows: {len(seen)} of {len(req)}")
    out.append(f"## C2 S1 (16K), 20 stored label sets ({len(seen)} requests; K131 rows not parsed)")
    out.append("label name word count by code: " + ", ".join(f"g{i} {len(l.split())}" for i, l in enumerate(L)))
    out.append("gold code | items | unreadable (share) | error | a no line | b empty | c one label | d two or more | e none | "
               "c: matched code = gold | c: matched codes")
    tot = Counter()
    for i in range(len(L)):
        p = per[i]
        tot.update(p)
        cm = cmatch[i]
        out.append(f"g{i} | {p['items']} | {p['unreadable']} ({100 * p['unreadable'] / p['items']:.2f}%) | "
                   + " | ".join(str(p[c]) for c in CLASSES)
                   + f" | {cm[i]} of {p['c']}" + (f" ({100 * cm[i] / p['c']:.2f}%)" if p["c"] else "")
                   + " | " + (", ".join(f"g{j} {v}" for j, v in sorted(cm.items())) or "-"))
    tc = sum(cmatch[i][i] for i in range(len(L)))
    out.append(f"all | {tot['items']} | {tot['unreadable']} ({100 * tot['unreadable'] / tot['items']:.2f}%) | "
               + " | ".join(str(tot[c]) for c in CLASSES) + f" | {tc} of {tot['c']}"
               + (f" ({100 * tc / tot['c']:.2f}%)" if tot["c"] else ""))
    g1 = per[1]
    top = max(CLASSES, key=lambda c: (g1[c], c))
    out.append(f"g1 unreadable items: most frequent class {top} ({g1[top]} of {g1['unreadable']})")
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
