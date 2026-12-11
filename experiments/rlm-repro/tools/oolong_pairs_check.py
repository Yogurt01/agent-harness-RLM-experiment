"""OOLONG-Pairs check (2026-12-11; docs/benchmark-feasibility.md): recompute the 20 answer sets from the local
trec_coarse 32K windows with the 20 rules (structure of the RLM paper, v1 Appendix E.1) and compare them with a
downloaded answer file (mit-oasys/oolong-pairs, data/oolong-pairs-32768.json; not committed). Prints match counts only
(label codes D E H N L A; no label name, question, line or pair).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I tools/oolong_pairs_check.py <answer file>
"""
import json, glob, sys, itertools, collections, datetime
import pyarrow.parquet as pq
import importlib.machinery, importlib.util
l = importlib.machinery.SourceFileLoader("sra", "tools/subcall_repeat_analysis.py")
sra = importlib.util.module_from_spec(importlib.util.spec_from_loader("sra", l)); l.exec_module(sra)
PREF = {"D": "desc", "E": "enti", "H": "huma", "N": "nume", "L": "loca", "A": "abbr"}
D = lambda s: datetime.date.fromisoformat(s)
# (kind, spec): sym -> (labels, date rule (code, 'after'/'before', date) or None); asym -> (condX, condY) with [(code, op, n)]
Q = {1: ("sym", "NL", None), 2: ("sym", "EH", None), 3: ("sym", "DA", None), 4: ("sym", "HL", ("H", "after", "2023-01-06")),
     5: ("sym", "EN", ("E", "before", "2023-03-15")), 6: ("sym", "LA", None), 7: ("sym", "DN", ("N", "after", "2023-02-01")),
     8: ("sym", "HD", None), 9: ("sym", "EL", ("L", "after", "2023-04-10")), 10: ("sym", "NA", ("A", "before", "2023-05-20")),
     11: ("asym", [("E", ">=", 1), ("A", ">=", 1)], [("E", "==", 1)]), 12: ("asym", [("N", ">=", 2)], [("L", ">=", 1), ("H", ">=", 1)]),
     13: ("asym", [("D", "==", 1)], [("A", ">=", 1), ("E", ">=", 1)]), 14: ("asym", [("H", ">=", 1), ("N", ">=", 1)], [("L", "==", 2)]),
     15: ("asym", [("E", ">=", 1), ("L", ">=", 1), ("A", ">=", 1)], [("N", "==", 1)]),
     16: ("asym", [("D", ">=", 1), ("H", ">=", 1)], [("E", ">=", 2), ("A", "==", 1)]),
     17: ("asym", [("N", "==", 1)], [("L", ">=", 1), ("D", ">=", 1)]),
     18: ("asym", [("A", ">=", 1), ("H", "==", 1)], [("E", ">=", 1), ("N", ">=", 1)]),
     19: ("asym", [("L", ">=", 2), ("E", ">=", 1)], [("D", "==", 1), ("A", "==", 1)]),
     20: ("asym", [("N", ">=", 1), ("H", ">=", 1)], [("L", ">=", 1), ("E", ">=", 1), ("A", "==", 1)])}
ref = {str(x["id"]): set(x["answer"]) for x in json.load(open(sys.argv[1]))}
wins = {}
for p in sorted(glob.glob("../../../rlm-cache/shards19/data/*.parquet")):
    for x in pq.read_table(p, columns=["dataset", "context_len", "context_window_id", "context_window_text_with_labels"],
                           filters=[("dataset", "=", "trec_coarse"), ("context_len", "=", 32768)]).to_pylist():
        wins.setdefault(x["context_window_id"], x["context_window_text_with_labels"])
for wi, (wid, text) in enumerate(sorted(wins.items())):
    lines = sra.parse_lines(text, True)
    code = lambda lab: next(c for c, p in PREF.items() if lab.lower().startswith(p))
    cnt, dates = collections.defaultdict(collections.Counter), collections.defaultdict(lambda: collections.defaultdict(list))
    for d, u, q, g in lines:
        c = code(g); cnt[u][c] += 1; dates[u][c].append(d)
    users = sorted(cnt, key=int)
    ok_op = {">=": lambda a, b: a >= b, "==": lambda a, b: a == b}
    res = []
    for k, (kind, a, b) in Q.items():
        if kind == "sym":
            def good(u):
                if not any(cnt[u][c] for c in a):
                    return False
                if b:
                    c, op, dt = b
                    return all((x > D(dt)) if op == "after" else (x < D(dt)) for x in dates[u][c])
                return True
            ok = [u for u in users if good(u)]
            got = {f"({x}, {y})" for x, y in itertools.combinations(ok, 2)}
        else:
            fx = lambda u: all(ok_op[o](cnt[u][c], n) for c, o, n in a)
            fy = lambda u: all(ok_op[o](cnt[u][c], n) for c, o, n in b)
            got = set()
            for x, y in itertools.combinations(users, 2):
                if (fx(x) and fy(y)) or (fx(y) and fy(x)):
                    got.add(f"({x}, {y})")
        r = ref[str(k)]
        res.append((k, len(got), len(r), got == r, len(got & r)))
    print(f"window {wi}: lines {len(lines)}, users {len(users)}, exact {sum(x[3] for x in res)} of 20")
    for k, g, r, eq, inter in res:
        if not eq:
            print(f"  q{k}: ours {g}, file {r}, common {inter}")
