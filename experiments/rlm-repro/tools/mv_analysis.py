"""Majority labels in the harness (offline) (docs/gap1-go-stop-rules.md, section of the same name; REGISTERED 2026-12-09).
0 GPU-h. Prints aggregates only (no context line, question, label name, plan, reply or answer).

Arm V4: each unit's label = the plurality label over the 4 batchings W0-W3 at seed 1001 of the full-coverage replay
(REPLY_ORDER indices 0-3), counting only readable labels ("unknown" is not a vote); a tie for the top count, or no readable
label, gives "unknown" (counted for no label, as in the registered executor). The registered HA executor (`ha_execute` of
the built ha131-a runner; byte-identical to version 32's) runs the planner's stored plan of each (task, seed) on the V4
labels: version 33's plans at 131K (`outputs/ha131/ha131/results.jsonl`), version 32's at 16K (`outputs/ha/ha/results.jsonl`).
Nothing is sent to a model.

Task scores (fully correct): V4 = mean over the 4 planner seeds (one label set); HA = mean over 20 sets x 4 seeds (as
registered at 131K; post hoc at 16K); d1 = mean over 4 seeds (Step A-131K versions 11/12; versions 27/28 at 16K).
Tests (exact two-sided sign-flip, task as unit, integers on the common grid; tools/stepa_analysis.exact_p):
  T1 (primary) V4 - HA, 131K, 25 comparison tasks;  T2 (secondary) V4 - d1, 131K, 25.  Holm over {T1, T2} at 0.05
  (tools/label_check_analysis.holm).  DECISION: GO iff T1 is rejected under Holm with V4 above HA; else STOP.
  T3 V4 - HA, 16K, 24 comparison tasks; T4 V4 - d1, 16K, 24: descriptive only (p printed, no Holm, no decision).
Descriptive: per length, for V4 and each input set (W0-W3 seed 1001): unknown lines and label accuracy on all lines
(against the labelled text), comparison and count_one fully correct; V4 unit counts (ties, all unknown); the labelling cost
of the 4 input sets (requests, completion tokens per window) against one set.
Self-checks (exit 2, before any V4 value): pinned files (and ha131_build.check_pinned); the V4 inputs are REPLY_ORDER 0-3;
the 20 K131 sets rebuilt = the runner's HA_SET_CODES; the plans re-executed on them = the rows' ha_set_scores in 156 of
156; gold lines = unit lines per window (both lengths; counts only); HA comparison 1,276 of 2,000 cells (63.8 points); d1 131K 51 of 100; S1 with version 32's plans: total 1,396 over the
20 sets, set 0 = version 32 in 144 of 144; d1 16K 47 of 96.
DRAFT guard: while DRAFT is True the script exits 3 unless --self-check-only (no V4 value is computed). The registered run
file differs from the registered pre-run file only in the line `DRAFT = True` -> `DRAFT = False` (both sha256 registered).
Usage (from experiments/rlm-repro/; once, after the approval is pushed):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/mv_analysis.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --out outputs/mv_analysis.txt      [--self-check-only]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys, tempfile
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DRAFT = False
ALPHA = 0.05
PINNED = {  # registered 2026-12-09
    "tools/ha131_analysis.py": "7fa4e3988ec798425c3bb0c27a2384a8672c7de5b36a209a99b0523cbbc35d82",
    "tools/ha131_build.py": "fda8585b9ba8024be0d47c88819cb9f04ba7dbf2bf5a382f4e9add3a06b42ec6",
    "tools/ha_build.py": "e789ec78ee1339a164d716b9af3b56902437cbb7a059ef836d4939304828278d",
    "tools/ha_analysis.py": "23f542a4ebed0eb5ae93486335f84ea25c490b81a3f80c6bcbda2ad2e7c752a0",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/kb_analysis.py": "8323e605bf014120a30557809b260efcfcbc363e5ca103cb94a5ee783471e37f",
    "tools/ads_sim.py": "ce3ca269a26246945a74f694f7c40b79f6c35a32f72df81f1f1fed9ae7c64cf8",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
HA131_ROWS = "outputs/ha131/ha131/results.jsonl"
V4_INPUTS = ((0, 1001), (1, 1001), (2, 1001), (3, 1001))
REF = {"ha131_comp_cells": 1276, "d1_131_comp": 51, "s1_total": 1396, "s1_same": 144, "d1_16_comp": 47}
TESTS = ("T1 V4 - HA (131K, 25 comparison)", "T2 V4 - d1 (131K, 25 comparison)")
DESCRIPTIVE = ("T3 V4 - HA (16K, 24 comparison)", "T4 V4 - d1 (16K, 24 comparison)")
COMPARISON = ("compare_two", "argmax", "argmin")
SEEDS = ("1", "2", "3", "4")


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
def majority(labels):
    """Plurality over the readable labels (None = unreadable / unknown, not a vote); a tie for the top count or no readable
    label gives None."""
    c = Counter(x for x in labels if x is not None)
    if not c:
        return None
    top = c.most_common()
    if len(top) > 1 and top[0][1] == top[1][1]:
        return None
    return top[0][0]


def majority_set(sets):
    """[{unit: label or None}] (same units) -> ({unit: majority}, {"ties": n, "all_unknown": n, "unknown": n})."""
    units = set(sets[0])
    if any(set(s) != units for s in sets):
        raise Fail("the input sets do not cover the same units")
    out, st = {}, Counter()
    for u in sorted(units):
        xs = [s[u] for s in sets]
        m = majority(xs)
        out[u] = m
        if all(x is None for x in xs):
            st["all_unknown"] += 1
        elif m is None:
            st["ties"] += 1
        st["unknown"] += m is None
    return out, {k: st[k] for k in ("ties", "all_unknown", "unknown")}


def line_measures(lab_of, lines, gold):
    """(unknown lines, correct lines, lines): lab_of {unit: label or None}; lines {window: [unit per line]}; gold {window:
    [gold label per line, lower case]}."""
    unk = cor = n = 0
    for w in sorted(lines):
        if len(lines[w]) != len(gold[w]):
            raise Fail("gold lines and units differ in number")
        for u, g in zip(lines[w], gold[w]):
            lb = lab_of[u]
            n += 1
            unk += lb is None
            cor += lb is not None and lb.lower() == g
    return unk, cor, n


def describe(name, lines, gold_lines, sets4, v4lab, st, ss, v4s, comp, c1, costs):
    """Descriptive lines for one length: V4 unit counts; per input set and V4: unknown lines, label accuracy on all lines,
    comparison and count_one fully correct; labelling cost of the 4 input sets (costs: set_labels(..., with_cost=True)[1])."""
    fc = lambda sc, ts, k: sum(sc[(t, s)][k] == 1.0 for t in ts for s in SEEDS)
    out = [f"{name} V4 units: {json.dumps(st)} of {len(v4lab)} units",
           f"{name} label set | unknown lines | correct lines (label accuracy, all lines) | comparison fully correct "
           f"/{4 * len(comp)} | count_one /{4 * len(c1)}"]
    for i, (w, s) in enumerate(V4_INPUTS):
        unk, cor, n = line_measures(sets4[i], lines, gold_lines)
        out.append(f"W{w} s{s} | {unk} of {n} ({100 * unk / n:.2f}%) | {cor} ({100 * cor / n:.2f}%) | "
                   f"{fc(ss, comp, i)} | {fc(ss, c1, i)}")
    unk, cor, n = line_measures(v4lab, lines, gold_lines)
    out.append(f"V4 | {unk} of {n} ({100 * unk / n:.2f}%) | {cor} ({100 * cor / n:.2f}%) | {fc(v4s, comp, 0)} | {fc(v4s, c1, 0)}")
    req = err = 0.0
    per_win = {}
    for c in costs:
        for win_id, cc in c.items():
            if win_id == "all":
                req += cc["requests"]
                err += cc["errors"]
            else:
                pw = per_win.setdefault(win_id, Counter())
                pw["requests"] += cc["requests"]
                pw["completion_tokens"] += cc["completion_tokens"]
    out.append(f"{name} labelling cost of the 4 input sets: {int(req)} requests ({int(err)} errors); per window: "
               + "; ".join(f"window {j + 1} {per_win[wid]['requests']:.1f} requests, {per_win[wid]['completion_tokens']:.1f} "
                           f"completion tokens" for j, wid in enumerate(sorted(per_win))) + "; one set = these / 4")
    return out


def task_means(scores, tasks, seeds=SEEDS):
    """{(task, seed): [scores of the sets]} -> {task: Fraction}: mean of fully correct over seeds x sets."""
    out = {}
    for t in tasks:
        v = [sc == 1.0 for s in seeds for sc in scores[(t, s)]]
        out[t] = Fraction(sum(v), len(v))
    return out


def compare(x_m, y_m, tasks, sa):
    """x - y on task means: effect (points, unrounded Fraction and float), up / down / tied, exact p on the common grid."""
    diffs = [x_m[t] - y_m[t] for t in tasks]
    den = 1
    for d in diffs:
        den = den * d.denominator // __import__("math").gcd(den, d.denominator)
    D = [int(d * den) for d in diffs]
    if any(Fraction(v, den) != d for v, d in zip(D, diffs)):
        raise Fail("differences are not on the common grid")
    eff = 100 * sum(diffs) / len(diffs)
    return {"effect": eff, "effect_points": float(eff), "up": sum(v > 0 for v in D), "down": sum(v < 0 for v in D),
            "tied": sum(v == 0 for v in D), "p": sa.exact_p(D), "unit": f"1/{den}", "tasks": len(tasks)}


def holm_adjusted(ps):
    """{name: p} -> {name: Holm-adjusted p} (step-down, monotone)."""
    order = sorted(ps, key=lambda k: (ps[k], k))
    out, run, m = {}, 0.0, len(ps)
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


def decide(res, holm, alpha=ALPHA):
    """(decision, reason, rejected) from {T1, T2: compare() result}: GO iff T1 is rejected under Holm over {T1, T2} with
    V4 above HA."""
    if set(res) != set(TESTS):
        raise Fail("the Holm family is exactly {T1, T2}")
    rej = holm({k: v["p"] for k, v in res.items()}, alpha)
    t1 = res[TESTS[0]]
    if not rej[TESTS[0]]:
        return "STOP", "T1 not rejected under Holm over {T1, T2}", rej
    if t1["effect"] <= 0:
        return "STOP", "T1 rejected under Holm with V4 not above HA", rej
    return "GO", "T1 rejected under Holm over {T1, T2} with V4 above HA", rej


def check_refs(got):
    """Self-check of the recorded numbers; got: the same keys as REF."""
    bad = [k for k in REF if got.get(k) != REF[k]]
    if bad:
        raise Fail("self-check: recorded numbers not reproduced: " + ", ".join(f"{k} {got.get(k)} != {REF[k]}" for k in bad))


# ---------------------------------------------------------------- real data
def check_pinned():
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")


def run(a, self_check_only):
    check_pinned()
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
    han = load("ha_analysis", os.path.join(HERE, "ha_analysis.py"))
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    try:
        hb.check_pinned()
        B, L, K, rows = hb.k131(a.shards)
        text_rt = hb.build_text("ha131-a", a.shards)
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    if tuple(ads.REPLY_ORDER[:4]) != V4_INPUTS:
        raise Fail("self-check: REPLY_ORDER 0-3 are not W0-W3 seed 1001")
    sra = B["sra"]
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "ha131_runner.py")
        open(p, "w").write(text_rt)
        hr = load("ha131_runner", p)
    got = {}
    # 131K
    win131 = hb.k131_windows(rows)
    sets131 = [hb.set_labels(B, "K131", f"W{w}", s) for w, s in ads.REPLY_ORDER]
    codes131 = [hb.window_codes(B, "K131", lab, win131) for lab in sets131]
    if hr.HA_SET_CODES != codes131:
        raise Fail("self-check: the 20 K131 sets rebuilt differ from the runner's HA_SET_CODES")
    kinds = hb.task_kinds(rows, L, sra)
    t39 = [t for t in sorted(rows) if kinds[t][0] in COMPARISON + ("count_one",)]
    comp25 = [t for t in t39 if kinds[t][0] in COMPARISON and kinds[t][1]]
    c1_131 = [t for t in t39 if kinds[t][0] == "count_one"]
    ha_rows = [json.loads(l) for l in open(os.path.join(ROOT, HA131_ROWS))]
    by131 = {(str(x["task_id"]), str(x["seed"])): x for x in ha_rows}
    texts = {t: rows[t]["context_window_text"] for t in t39}
    gold = {t: {"answer": str(rows[t]["answer"]), "answer_type": rows[t]["answer_type"]} for t in t39}
    ss131 = an.set_scores_of(by131, texts, gold, L, hr, codes131)
    if sum(ss131[k] == x["ha_set_scores"] for k, x in by131.items()) != len(by131) or len(by131) != 156:
        raise Fail("self-check: re-executed set scores differ from the rows' ha_set_scores")
    got["ha131_comp_cells"] = sum(v == 1.0 for t in comp25 for s in SEEDS for v in ss131[(t, s)])
    d1_131 = {}
    for f in an.D1_FILES:
        d1_131.update(sa.read(os.path.join(ROOT, f), "1", "lib")[0])
    got["d1_131_comp"] = sum(d1_131[(t, s)]["score"] == 1.0 for t in comp25 for s in SEEDS)
    # 16K
    import pyarrow.parquet as pq
    plans = [json.loads(l) for l in open(os.path.join(ROOT, an.S1_PLANS))]
    tasks16 = sorted({str(x["task_id"]) for x in plans})
    shard = sra.load_shards(a.shards)[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
    rows16 = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
                        "task", "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks16])]).to_pylist()}
    win16, win16_lab = {}, {}
    for t in tasks16:
        win16.setdefault(rows16[t]["context_window_id"], rows16[t]["context_window_text"])
        win16_lab.setdefault(rows16[t]["context_window_id"], rows16[t]["context_window_text_with_labels"])
    sets16 = [hb.set_labels(B, "S1", f"W{w}", s) for w, s in ads.REPLY_ORDER]
    codes16 = [hb.window_codes(B, "S1", lab, win16) for lab in sets16]
    by16 = {(str(x["task_id"]), str(x["seed"])): x for x in plans}
    texts16 = {t: rows16[t]["context_window_text"] for t in tasks16}
    gold16 = {t: {"answer": str(rows16[t]["answer"]), "answer_type": rows16[t]["answer_type"]} for t in tasks16}
    ss16 = an.set_scores_of(by16, texts16, gold16, L, hr, codes16)
    rules16 = {t: sra.scope_rule(rows16[t]["question"], rows16[t]["task"], rows16[t]["answer_type"], L) for t in tasks16}
    comp24 = [t for t in tasks16 if rules16[t]["kind"] in COMPARISON]
    c1_16 = [t for t in tasks16 if rules16[t]["kind"] == "count_one"]
    got["s1_total"] = sum(v == 1.0 for t in comp24 for s in SEEDS for v in ss16[(t, s)])
    got["s1_same"] = sum(ss16[k][0] == x["score"] for k, x in by16.items())
    d1_16 = {}
    for f in han.KB_FILES:
        d1_16.update(sa.read(os.path.join(ROOT, f), "1", "lib")[0])
    got["d1_16_comp"] = sum(d1_16[(t, s)]["score"] == 1.0 for t in comp24 for s in SEEDS)
    X131, X16 = B["sets"]["K131"], B["sets"]["S1"]
    win131_lab = {}
    for t in sorted(rows):
        win131_lab.setdefault(rows[t]["context_window_id"], rows[t]["context_window_text_with_labels"])
    gold131_lines = {w: [g.lower() for d, u, q, g in sra.parse_lines(win131_lab[w], True)] for w in sorted(win131)}
    gold16_lines = {w: [g.lower() for d, u, q, g in sra.parse_lines(win16_lab[w], True)] for w in sorted(win16)}
    nlines = {"131K": [(len(X131["lines"][w]), len(gold131_lines[w])) for w in sorted(win131)],
              "16K": [(len(X16["lines"][w]), len(gold16_lines[w])) for w in sorted(win16)]}
    if any(a_ != b_ for v in nlines.values() for a_, b_ in v):
        raise Fail("self-check: gold lines and unit lines differ in number")
    check_refs(got)
    out = ["Majority labels in the harness (offline): V4 against HA (20-set mean) and d1", "", "## Self-checks",
           f"K131: 20 sets rebuilt = the runner's HA_SET_CODES; 156 of 156 rows' set scores re-executed; HA comparison "
           f"{got['ha131_comp_cells']} of 2000 cells (= 63.8 points); d1 {got['d1_131_comp']} of 100",
           f"S1: version 32's plans on the 20 sets: total {got['s1_total']}; set 0 = version 32 in {got['s1_same']} of "
           f"{len(by16)}; d1 (versions 27/28) {got['d1_16_comp']} of 96; V4 inputs = REPLY_ORDER 0-3 (W0-W3 seed 1001); "
           f"gold lines = unit lines per window ({json.dumps({k: [a_ for a_, _ in v] for k, v in nlines.items()})}): passed"]
    if self_check_only:
        return "\n".join(out)
    # V4
    v4lab131, st131 = majority_set(sets131[:4])
    v4lab16, st16 = majority_set(sets16[:4])
    v4s131 = an.set_scores_of(by131, texts, gold, L, hr, [hb.window_codes(B, "K131", v4lab131, win131)])
    v4s16 = an.set_scores_of(by16, texts16, gold16, L, hr, [hb.window_codes(B, "S1", v4lab16, win16)])
    m = {"v4_131": task_means(v4s131, comp25), "ha_131": task_means(ss131, comp25),
         "d1_131": an.d1_task_means(d1_131, comp25), "v4_16": task_means(v4s16, comp24),
         "ha_16": task_means(ss16, comp24), "d1_16": an.d1_task_means(d1_16, comp24)}
    res = {TESTS[0]: compare(m["v4_131"], m["ha_131"], comp25, sa), TESTS[1]: compare(m["v4_131"], m["d1_131"], comp25, sa)}
    desc = {DESCRIPTIVE[0]: compare(m["v4_16"], m["ha_16"], comp24, sa), DESCRIPTIVE[1]: compare(m["v4_16"], m["d1_16"], comp24, sa)}
    dec, why, rej = decide(res, lca.holm)
    adj = holm_adjusted({k: v["p"] for k, v in res.items()})
    out += ["", "## Tests (exact sign-flip per task; Holm over {T1, T2} at 0.05)"]
    for k, v in res.items():
        out.append(f"{k}: {v['effect_points']:+.4f} points (= {v['effect']}); {v['up']} up / {v['down']} down / {v['tied']} "
                   f"tied; exact p = {v['p']:.6f} (unit {v['unit']}); Holm-adjusted p = {adj[k]:.6f}; Holm rejected {rej[k]}")
    out.append(f"DECISION {dec} ({why})")
    out += ["", "## Descriptive (no Holm, no decision)"]
    for k, v in desc.items():
        out.append(f"{k}: {v['effect_points']:+.4f} points (= {v['effect']}); {v['up']} / {v['down']} / {v['tied']}; "
                   f"exact p = {v['p']:.6f} (unit {v['unit']})")
    for name, X, gl, sets, v4lab, st, ss, v4s, comp, c1 in (
            ("131K", X131, gold131_lines, sets131, v4lab131, st131, ss131, v4s131, comp25, c1_131),
            ("16K", X16, gold16_lines, sets16, v4lab16, st16, ss16, v4s16, comp24, c1_16)):
        costs = [hb.set_labels(B, "K131" if name == "131K" else "S1", f"W{w}", s, with_cost=True)[1] for w, s in V4_INPUTS]
        out += describe(name, X["lines"], gl, sets[:4], v4lab, st, ss, v4s, comp, c1, costs)
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), B["questions"])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out")
    ap.add_argument("--self-check-only", action="store_true")
    a = ap.parse_args(argv)
    if DRAFT and not a.self_check_only:
        print("DRAFT: not registered; no result is computed (use --self-check-only)", file=sys.stderr)
        return 3
    try:
        text = run(a, a.self_check_only)
    except Exception as e:  # Fail of this module or of the loaded tools (ha131_analysis, ha131_build)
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
