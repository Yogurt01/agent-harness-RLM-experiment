"""Parser re-read confirmation (K131) (docs/gap1-go-stop-rules.md, section of the same name; registered 2026-12-09).
0 GPU-h, no model call, no planner call. Prints aggregates only (codes g0-g5; no context line, question, label name,
plan, reply or answer).

Data: the 20 stored K131 label sets of the full-coverage replay (tools/ads_sim.REPLY_ORDER; exactly the sets of the HA
131K result), the 25 comparison tasks x 4 seeds of version 33 and their STORED plans; d1 = Step A-131K versions 11/12.
Each set is read twice from the stored replies: with the registered parser (tools/sf_analysis.parse_r1 +
tools/strategy_analysis.parse_label; must equal ha131_build.set_labels and the runner's HA_SET_CODES) and with parser 2
(tools/parser2.parse2, frozen 2026-12-09). The registered executor (ha_execute of the built ha131-a runner) runs each
stored plan on each set's codes. Intention to treat: an item still unreadable stays unknown.
Order of the run (any failure: exit 2, nothing after it is computed):
  1. JSON check: every line of the replay's replies file, of version 33's results.jsonl and of its 156 trajectory files
     parses as JSON;
  2. pins (PINNED; ha131_build.check_pinned; parser2.check_deps);
  3. reproduction (before any test): HA with the registered parser = 1,276 of 2,000 comparison cells (63.8 points), and
     HA - d1 on task means = 13 up / 9 down / 3 tied; the 156 rows' ha_set_scores re-executed; else STOP (exit 2);
  4. task score = mean fully correct over 20 sets x 4 seeds (grid 1/80); T1 HA-parser2 - HA-original, T2 HA-parser2 - d1:
     exact two-sided paired sign-flip test, unit = task (25) (tools/stepa_analysis.exact_p); Holm over {T1, T2} at 0.05;
  5. DECISION GO iff (i) T1 is rejected under Holm, (ii) the mean difference of T1 is > 0, and (iii) the mean change of
     the task score is >= 0 in at least 3 of the 4 line sets of the 25 tasks (C1: tasks with exactly the same in-scope
     lines; tools/dep_unread_descr.clusters; must be 4 sets of 9, 8, 6 and 2 tasks); else STOP. T2 is reported in the
     Holm family and does not change GO / STOP;
  6. descriptive (registered, no test): unknown lines, label accuracy and signed net error per code (sum over the 20
     sets) before and after; comparison fully correct per batching W0-W3 (mean over its 5 seeds) before and after; sets
     up / down / equal; mean change per line set; count_one fully correct (of 960) before and after; model calls made
     by this analysis (any network connection is blocked and counted; expected 0).
Guard: while RUN is False the script exits 3 before reading any file. The run file differs from the registered pre-run
file only in the line `RUN = False` -> `RUN = True` (both sha256 registered).
Usage (from experiments/rlm-repro/; once, after the approval is pushed):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/parser2_k131.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --out outputs/parser2_k131.txt
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, re, socket, sys, tempfile
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
RUN = False
ALPHA = 0.05
PINNED = {  # registered 2026-12-09
    "tools/parser2.py": "142429cf3105b9dbeab114955e90ed42e15de7e5ac1013e5b6be272806b8e658",
    "tools/dep_unread_descr.py": "a82be09fc4568568ea493a55b16c8c03f65a5f52200c9c6563ebbdfde3faf77d",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/mv_analysis.py": "b7824c1127cc1efe898be7eddce207167411f41994ac9dc9d3cd63e1db9408ec",
    "tools/w0_diff_descr.py": "3cab1b175089c4996e61a1191e1716673b132cc52258f7cfeeb4f50488aaaa43",
    "tools/ha131_analysis.py": "7fa4e3988ec798425c3bb0c27a2384a8672c7de5b36a209a99b0523cbbc35d82",
    "tools/ha131_build.py": "fda8585b9ba8024be0d47c88819cb9f04ba7dbf2bf5a382f4e9add3a06b42ec6",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/ads_sim.py": "ce3ca269a26246945a74f694f7c40b79f6c35a32f72df81f1f1fed9ae7c64cf8",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
HA131_DIR = "outputs/ha131/ha131"
REF = {"ha_comp_cells": 1276, "vs_d1": (13, 9, 3)}
LINE_SETS = [9, 8, 6, 2]
TESTS = ("T1 HA-parser2 - HA-original (131K, 25 comparison)", "T2 HA-parser2 - d1 (131K, 25 comparison)")
COMPARISON = ("compare_two", "argmax", "argmin")
SEEDS = ("1", "2", "3", "4")
CALLS = {"n": 0}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


# ---------------------------------------------------------------- pure functions (tested on synthetic data)
def block_network():
    """Every new connection raises and is counted in CALLS (the analysis must make none)."""
    def refuse(self, *a, **kw):
        CALLS["n"] += 1
        raise OSError("network blocked by parser2_k131")
    socket.socket.connect = refuse
    socket.socket.connect_ex = refuse


def json_check(paths):
    """Number of lines checked over the files; Fail at the first line that is not valid JSON."""
    n = 0
    for p in paths:
        with open(p) as f:
            for i, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    json.loads(line)
                except ValueError:
                    raise Fail(f"JSON check: line {i} of {os.path.relpath(p, ROOT)} is not valid JSON")
                n += 1
    return n


def reread(lines_iter, req, n_of, parse):
    """{(way, seed): {unit: label or None}} from replay rows (json text lines already filtered to one set) with parse(reply,
    n) -> labels; error rows give None for every item."""
    out = {}
    for line in lines_iter:
        r = json.loads(line)
        x = req[r["key"]]
        n = n_of(x)
        labs = parse(r.get("reply"), n) if r.get("error") is None else [None] * n
        k = (x["arm"].split("_")[1], x["seed"])
        d = out.setdefault(k, {})
        if any(u in d for u in x["units"]):
            raise Fail("a unit twice in one set")
        d.update(zip(x["units"], labs))
    return out


def line_set_changes(groups, new_m, old_m):
    """groups: [[task]] (line sets); -> [(tasks, mean change as Fraction)] in the order given."""
    return [(len(g), sum(new_m[t] - old_m[t] for t in g) / len(g)) for g in groups]


def decide(res, holm, changes, alpha=ALPHA):
    """GO iff T1 rejected under Holm over {T1, T2}, T1 mean difference > 0, and >= 3 of the 4 line sets with mean change
    >= 0. Returns (decision, reasons, rejected)."""
    if set(res) != set(TESTS):
        raise Fail("the Holm family is exactly {T1, T2}")
    if len(changes) != 4:
        raise Fail("4 line sets required")
    rej = holm({k: v["p"] for k, v in res.items()}, alpha)
    ok = [rej[TESTS[0]], res[TESTS[0]]["effect"] > 0, sum(c >= 0 for _, c in changes) >= 3]
    why = [f"(i) T1 rejected under Holm: {ok[0]}", f"(ii) T1 mean difference > 0: {ok[1]}",
           f"(iii) line sets with mean change >= 0: {sum(c >= 0 for _, c in changes)} of 4 (need 3): {ok[2]}"]
    return ("GO" if all(ok) else "STOP"), why, rej


# ---------------------------------------------------------------- real data
def check_pinned():
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")


def run(a):
    block_network()
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    paths = [os.path.join(ROOT, hb.REPLIES), os.path.join(ROOT, HA131_DIR, "results.jsonl")] + sorted(
        glob.glob(os.path.join(ROOT, HA131_DIR, "trajectories", "*", "*.jsonl")))
    n_traj = len(paths) - 2
    if n_traj != 156:
        raise Fail(f"JSON check: {n_traj} trajectory files (156 expected)")
    n_json = json_check(paths)
    check_pinned()
    p2 = load("parser2", os.path.join(HERE, "parser2.py"))
    sfa, st, classify = p2.rule_modules()
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    mv = load("mv_analysis", os.path.join(HERE, "mv_analysis.py"))
    w0d = load("w0_diff_descr", os.path.join(HERE, "w0_diff_descr.py"))
    dud = load("dep_unread_descr", os.path.join(HERE, "dep_unread_descr.py"))
    try:
        hb.check_pinned()
        B, L, K, rows = hb.k131(a.shards)
        text_rt = hb.build_text("ha131-a", a.shards)
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    sra = B["sra"]
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "ha131_runner.py")
        open(p, "w").write(text_rt)
        hr = load("ha131_runner", p)
    X = B["sets"]["K131"]
    win = hb.k131_windows(rows)
    order = [(f"W{w}", s) for w, s in ads.REPLY_ORDER]
    req = {x["key"]: x for x in B["req"] if x["arm"].startswith("K131_")}
    pat = re.compile(r'^\{"key": "K131_W[0-3]\|b\d{3}\|[1-5]"')
    lines = [l for l in open(os.path.join(ROOT, hb.REPLIES)) if pat.match(l)]
    if {json.loads(l)["key"] for l in lines} != set(req) or len(lines) != len(req):
        raise Fail("K131 rows of the replay do not match the request list")
    old = reread(lines, req, lambda x: len(x["units"]), lambda r, n: sfa.parse_r1(r, n, L, st.parse_label))
    new = reread(lines, req, lambda x: len(x["units"]), lambda r, n: p2.parse2(r, n, L, sfa, st, classify))
    for k in order:
        if old[k] != hb.set_labels(B, "K131", k[0], k[1]) or set(new[k]) != set(X["units"]):
            raise Fail("self-check: the registered parser re-read differs from the stored set")
    codes_old = [hb.window_codes(B, "K131", old[k], win) for k in order]
    if codes_old != hr.HA_SET_CODES:
        raise Fail("self-check: re-read sets differ from the runner's HA_SET_CODES")
    codes_new = [hb.window_codes(B, "K131", new[k], win) for k in order]
    kinds = hb.task_kinds(rows, L, sra)
    t39 = [t for t in sorted(rows) if kinds[t][0] in COMPARISON + ("count_one",)]
    comp = [t for t in t39 if kinds[t][0] in COMPARISON and kinds[t][1]]
    c1 = [t for t in t39 if kinds[t][0] == "count_one"]
    by = {(str(x["task_id"]), str(x["seed"])): x for x in map(json.loads, open(os.path.join(ROOT, HA131_DIR, "results.jsonl")))}
    texts = {t: rows[t]["context_window_text"] for t in t39}
    gold = {t: {"answer": str(rows[t]["answer"]), "answer_type": rows[t]["answer_type"]} for t in t39}
    ss_old = an.set_scores_of(by, texts, gold, L, hr, codes_old)
    if len(by) != 156 or sum(ss_old[k] == x["ha_set_scores"] for k, x in by.items()) != 156:
        raise Fail("self-check: re-executed set scores differ from the rows' ha_set_scores")
    d1 = {}
    for f in an.D1_FILES:
        d1.update(sa.read(os.path.join(ROOT, f), "1", "lib")[0])
    m_old, m_d1 = mv.task_means(ss_old, comp), an.d1_task_means(d1, comp)
    cells = sum(v == 1.0 for t in comp for s in SEEDS for v in ss_old[(t, s)])
    vs = mv.compare(m_old, m_d1, comp, sa)
    if len(comp) != 25 or cells != REF["ha_comp_cells"] or (vs["up"], vs["down"], vs["tied"]) != REF["vs_d1"]:
        raise Fail(f"reproduction failed: HA-original {cells} of 2000 cells, vs d1 {vs['up']}/{vs['down']}/{vs['tied']} "
                   f"(registered 1276 = 63.8 and 13/9/3): STOP, no analysis")
    out = ["Parser re-read confirmation (K131)", "", "## Checks",
           f"JSON: {n_json} lines valid (replies file, results.jsonl, {n_traj} trajectory files); pins passed",
           f"reproduction: HA-original {cells} of 2000 cells (= {100 * cells / 2000:.4f} points); vs d1 "
           f"{vs['up']} up / {vs['down']} down / {vs['tied']} tied; 156 of 156 set scores re-executed: passed"]
    ss_new = an.set_scores_of(by, texts, gold, L, hr, codes_new)
    m_new = mv.task_means(ss_new, comp)
    res = {TESTS[0]: mv.compare(m_new, m_old, comp, sa), TESTS[1]: mv.compare(m_new, m_d1, comp, sa)}
    # line sets (C1)
    info = {}
    for t in comp:
        x = rows[t]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        pl = sra.parse_lines(x["context_window_text_with_labels"], True)
        info[t] = (x["context_window_id"], frozenset(i for i, (d, u, q, g) in enumerate(pl) if sra.in_scope(rule, d, u)))
    groups, _ = dud.clusters(info)
    groups = sorted(groups, key=lambda g: (-len(g), g[0]))
    if [len(g) for g in groups] != LINE_SETS:
        raise Fail(f"self-check: line sets {[len(g) for g in groups]} (registered {LINE_SETS})")
    changes = line_set_changes(groups, m_new, m_old)
    dec, why, rej = decide(res, lca.holm, changes)
    adj = mv.holm_adjusted({k: v["p"] for k, v in res.items()})
    out += ["", "## Tests (exact paired sign-flip, unit = task; Holm over {T1, T2} at 0.05)"]
    for k, v in res.items():
        out.append(f"{k}: {v['effect_points']:+.4f} points (= {v['effect']}); {v['up']} up / {v['down']} down / {v['tied']} "
                   f"tied; exact p = {v['p']:.6f} (unit {v['unit']}); Holm-adjusted p = {adj[k]:.6f}; Holm rejected {rej[k]}")
    out.append("line sets (tasks: mean change of the task score, points): "
               + "; ".join(f"{n} tasks: {100 * float(c):+.4f} (= {100 * c})" for n, c in changes))
    out += [f"   {w}" for w in why]
    out.append(f"DECISION {dec}")
    # descriptive
    out += ["", "## Descriptive (registered, no test)"]
    gl = {}
    for x in rows.values():
        gl.setdefault(x["context_window_id"], x["context_window_text_with_labels"])
    gold_lines = {w: [g.lower() for d, u, q, g in sra.parse_lines(gl[w], True)] for w in X["lines"]}
    for nm, labs in (("before", old), ("after", new)):
        tot = Counter()
        for k in order:
            for i, v in w0d.code_stats(labs[k], X["lines"], gold_lines, L).items():
                for f in ("net", "correct", "unknown", "gold"):
                    tot[(i, f)] += v[f]
        n = sum(tot[(i, "gold")] for i in range(len(L)))
        unk = sum(tot[(i, "unknown")] for i in range(len(L)))
        cor = sum(tot[(i, "correct")] for i in range(len(L)))
        out.append(f"{nm}: 20 sets: unknown lines {unk} of {n} ({100 * unk / n:.2f}%); label accuracy {cor} ({100 * cor / n:.2f}%); "
                   f"net error per code: " + " ".join(f"g{i} {tot[(i, 'net')]:+d}" for i in range(len(L))))
    per_old = [sum(ss_old[(t, s)][i] == 1.0 for t in comp for s in SEEDS) for i in range(len(order))]
    per_new = [sum(ss_new[(t, s)][i] == 1.0 for t in comp for s in SEEDS) for i in range(len(order))]
    for W in ("W0", "W1", "W2", "W3"):
        idx = [i for i, k in enumerate(order) if k[0] == W]
        out.append(f"batching {W} (mean over its {len(idx)} seeds, comparison fully correct of 100): before "
                   f"{sum(per_old[i] for i in idx) / len(idx):.2f}, after {sum(per_new[i] for i in idx) / len(idx):.2f}")
    out.append(f"sets (comparison of 100) up / down / equal: {sum(b > a_ for a_, b in zip(per_old, per_new))} / "
               f"{sum(b < a_ for a_, b in zip(per_old, per_new))} / {sum(b == a_ for a_, b in zip(per_old, per_new))}; "
               f"per set before {per_old}; after {per_new}")
    c1o = sum(v == 1.0 for t in c1 for s in SEEDS for v in ss_old[(t, s)])
    c1n = sum(v == 1.0 for t in c1 for s in SEEDS for v in ss_new[(t, s)])
    out.append(f"count_one fully correct (of {4 * 20 * len(c1)}): before {c1o}, after {c1n}")
    out.append(f"model or network calls made by this analysis: {CALLS['n']}")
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
    if not RUN:
        print("NOT APPROVED: RUN is False; nothing is read or computed", file=sys.stderr)
        return 3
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
