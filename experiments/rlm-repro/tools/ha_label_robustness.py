"""Planner + harness executor: robustness across label sets (POST HOC, descriptive; project lead's order of 2026-12-04,
after the result of version 32). 0 GPU-h. Prints aggregates only (no context line, question, label name, plan, reply or
answer).

For each of the 20 stored S1 label sets of the full-coverage replay (Kaggle `bnnguynhu/rlm-fullcover-replay` version 1;
batchings W0-W3 x seeds 1001-1005, R1-keyed template, Qwen3-4B-Instruct-2507; one reply item per line; parsed as
tools/hl_prepare.py: tools/sf_analysis.parse_r1 with tools/strategy_analysis.parse_label; an unreadable item is "unknown",
counted for no label), the executor of the registered HA runner (tools/ha_build.py, `ha_execute`) is applied to the plan
that version 32's planner gave for the same (task, seed) (row fields plan_operation, plan_label_codes, plan_users), and
the answer "Answer: <answer>" is scored by the runner's scorer. Per set: fully correct on the 24 comparison tasks (96
runs) and on the 12 count_one tasks (48 runs); HA - d1 on the comparison tasks (d1 = versions 27/28, 47 of 96) with the
exact sign-flip test per task (tools/stepa_analysis.compare; descriptive, no Holm); unknown lines; label accuracy on all
lines (against the labelled text; descriptive). Summary over the 20 sets: min / median / max; sets with HA - d1 >= 18.3
points (the registered MDE of the primary test).
SEAL: only rows whose raw line starts with '{"key": "S1_' are parsed; K131 rows are skipped as raw text.
Self-checks (exit 2): pinned files; replies sha256; every set gives one reply item to each of the 776 S1 units; the W0
seed-1001 codes equal tools/hl_build.codes(); with the W0 seed-1001 set the executor reproduces version 32's score in
144 of 144 runs (72 of 96 comparison, 4 of 48 count_one).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha_label_robustness.py \
    --shards '../../../rlm-cache/shards19/data/*.parquet' [--out outputs/ha_label_robustness.txt]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, statistics, sys, tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {
    "tools/hl_prepare.py": "374b4db77733f55f2d5e217e90433cdd6f7bf1edc16f7aefc68c625a501ba9b0",
    "tools/hl_build.py": "8e5cb64ced3c32e95ad1f98fc583ccbe4cea65ac1f42b177c77fd570faa828ab",
    "tools/ha_build.py": "e789ec78ee1339a164d716b9af3b56902437cbb7a059ef836d4939304828278d",
    "tools/ha_analysis.py": "23f542a4ebed0eb5ae93486335f84ea25c490b81a3f80c6bcbda2ad2e7c752a0",
    "tools/fc_prepare.py": "5b1eee9fbbf92f7e26b4816c7245e331812431be6d67dd1eec4748d41cc4ef0d",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
REPLIES = "outputs/labelcheck/fc/labelcheck/replies.jsonl"
REPLIES_SHA256 = "fcd7aa499ec8ff12085f5f066795bd5f264a29efa476bbe81522db8e37a100b7"
HA_ROWS = "outputs/ha/ha/results.jsonl"
S1_PREFIX = '{"key": "S1_'
WAYS = ("W0", "W1", "W2", "W3")
SEEDS = (1001, 1002, 1003, 1004, 1005)
MDE = 18.3
MARK = "|| Instance:"


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def run(a):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    if sha(open(os.path.join(ROOT, REPLIES), "rb").read()) != REPLIES_SHA256:
        raise Fail("replies file differs from the full-coverage replay's")
    fcp = load("fc_prepare", os.path.join(HERE, "fc_prepare.py"))
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    hlb = load("hl_build", os.path.join(HERE, "hl_build.py"))
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    han = load("ha_analysis", os.path.join(HERE, "ha_analysis.py"))
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "ha_runner.py")
        open(p, "w").write(hab.build_text("ha-a"))
        hr = load("ha_runner", p)
    B = fcp.build_all(a.shards)
    L, sra, X = list(B["labels"]), B["sra"], B["sets"]["S1"]
    req = {x["key"]: x for x in B["req"] if x["arm"].startswith("S1_")}
    lab = {(W, s): {} for W in WAYS for s in SEEDS}
    for line in open(os.path.join(ROOT, REPLIES)):
        if not line.startswith(S1_PREFIX):
            continue  # K131 rows: sealed, skipped as raw text
        r = json.loads(line)
        x = req.get(r["key"])
        if x is None:
            continue
        k = (x["arm"].split("_")[1], x["seed"])
        n = len(x["units"])
        labs = an.parse_r1(r.get("reply"), n, L, st.parse_label) if r.get("error") is None else [None] * n
        for u, lb in zip(x["units"], labs):
            if u in lab[k]:
                raise Fail("a unit labelled twice in one set")
            lab[k][u] = lb
    if any(len(v) != 776 or set(v) != set(X["units"]) for v in lab.values()):
        raise Fail("a set without exactly one reply item per S1 unit")
    import pyarrow.parquet as pq
    paths = sra.load_shards(a.shards)
    ha_rows = [json.loads(l) for l in open(os.path.join(ROOT, HA_ROWS))]
    tasks = sorted({str(x["task_id"]) for x in ha_rows})
    shard = paths[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
                        "task", "answer_type", "answer"], filters=[("id", "in", [int(t.split("_")[1]) for t in tasks])]).to_pylist()}
    win = {}
    for t in tasks:
        win.setdefault(rows[t]["context_window_id"], (rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"]))
    if sorted(win) != sorted(X["lines"]):
        raise Fail("windows")
    gold_lines = {w: [g.lower() for d, u, q, g in sra.parse_lines(win[w][1], True)] for w in win}
    codes = {}
    for k, lb in lab.items():
        codes[k] = {sha(win[w][0]): "".join("u" if lb[u] is None else str(L.index(lb[u])) for u in X["lines"][w]) for w in sorted(win)}
    if codes[("W0", 1001)] != hlb.codes():
        raise Fail("the W0 seed-1001 codes differ from arm HL's")
    rules = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], L) for t in tasks}
    comp = [t for t in tasks if rules[t]["kind"] in ("compare_two", "argmax", "argmin")]
    c1 = [t for t in tasks if rules[t]["kind"] == "count_one"]
    d1 = {}
    for p in han.KB_FILES:
        d1.update(sa.read(os.path.join(ROOT, p), "1", "lib")[0])
    fc = lambda rr, ts: sum(rr[(t, s)]["score"] == 1.0 for t in ts for s in sa.SEEDS)
    out = ["Planner + harness executor: robustness across label sets (POST HOC, descriptive; no Holm, no decision)",
           f"plans: version 32 ({len(ha_rows)} runs); d1: versions 27/28, comparison {fc(d1, comp)} of {4 * len(comp)}; "
           f"tasks: comparison {len(comp)}, count_one {len(c1)}", ""]
    res = []
    for k in sorted(codes):
        got = {}
        for x in ha_rows:
            t = str(x["task_id"])
            plan = {"operation": x["plan_operation"], "labels": [L[i] for i in x["plan_label_codes"]], "users": x["plan_users"]}
            ans, f = hr.ha_execute(rows[t]["context_window_text"], plan, codes[k])
            if f.get("ha_label_ok") != 1:
                raise Fail("a window without codes")
            sc = hr.oolong_synth_score({"answer": str(rows[t]["answer"]), "answer_type": rows[t]["answer_type"]},
                                       "" if ans is None else f"Answer: {ans}")
            got[(t, str(x["seed"]))] = {"score": sc}
            if k == ("W0", 1001) and sc != x["score"]:
                raise Fail("the W0 seed-1001 set does not reproduce a version 32 score")
        v = sa.compare(d1, got, comp)
        dd = fc(got, comp) - fc(d1, comp)
        unk = sum(c.count("u") for c in codes[k].values())
        acc = sum(lab[k][u] is not None and lab[k][u] == g for w in sorted(win) for u, g in zip(X["lines"][w], gold_lines[w]))
        res.append({"set": f"{k[0]} s{k[1]}", "comp": fc(got, comp), "c1": fc(got, c1), "diff": 100 * dd / (4 * len(comp)),
                    "dd": dd, "up": v["tasks_up"], "down": v["tasks_down"], "tied": v["tasks_tied"], "p": v["p_exact"],
                    "unknown": unk, "acc": 100 * acc / 776})
    w0 = next(r for r in res if r["set"] == "W0 s1001")
    if (w0["comp"], w0["c1"]) != (72, 4):
        raise Fail("the W0 seed-1001 set does not give 72 of 96 and 4 of 48")
    out.append("self-checks: every set gives one reply item to each of 776 units; W0 s1001 codes = arm HL's; W0 s1001 "
               "reproduces version 32's score in 144 of 144 runs (72 / 96, 4 / 48): passed")
    out.append("")
    out.append("set | comparison fully correct /96 | count_one /48 | HA - d1 comparison (points, = runs) | up / down / tied | "
               "exact p | unknown lines /776 | label accuracy all lines %")
    for r in res:
        out.append(f"{r['set']} | {r['comp']} | {r['c1']} | {r['diff']:+.4f} ({r['dd']:+d}) | {r['up']} / {r['down']} / "
                   f"{r['tied']} | {r['p']:.6f} | {r['unknown']} | {r['acc']:.1f}")
    out.append("")
    for key, name in (("comp", "comparison fully correct /96"), ("c1", "count_one /48"), ("diff", "HA - d1 points"),
                      ("p", "exact p"), ("unknown", "unknown lines"), ("acc", "label accuracy %")):
        xs = [r[key] for r in res]
        fmt = (lambda z: f"{z:.6f}") if key == "p" else (lambda z: f"{z:+.4f}") if key == "diff" else (lambda z: f"{z:g}")
        out.append(f"{name}: min {fmt(min(xs))}, median {fmt(statistics.median(xs))}, max {fmt(max(xs))}")
    out.append(f"sets with HA - d1 >= {MDE} points (the primary test's MDE): {sum(r['diff'] >= MDE for r in res)} of {len(res)}; "
               f"sets with exact p < 0.05 (descriptive): {sum(r['p'] < 0.05 for r in res)} of {len(res)}; "
               f"sets with HA above d1: {sum(r['dd'] > 0 for r in res)} of {len(res)}")
    by_way = {W: [r["comp"] for r in res if r["set"].startswith(W)] for W in WAYS}
    out.append("comparison fully correct by batching (seeds 1001-1005): " + json.dumps(by_way))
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
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
