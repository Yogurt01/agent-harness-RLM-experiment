"""Harness-labelled context (registered 2026-12-04; docs/gap1-go-stop-rules.md, "Harness-labelled context"): offline preparation,
0 GPU-h. Reads the S1 rows of the full-coverage replay (Kaggle `bnnguynhu/rlm-fullcover-replay` version 1) and the local
16K shard; prints aggregates only (no context line, question, label name, reply or answer).

Label source: for every line of S1's 2 windows, the reply of batching W0 (the original procedure), seed 1001, R1-keyed
template, Qwen3-4B-Instruct-2507 (`tools/fc_prepare.py`; parsed with `tools/sf_analysis.parse_r1` and
`tools/strategy_analysis.parse_label`, as `tools/ads_s1_explore.py`). An item without a readable label is "unknown".
SEAL: only rows whose raw line starts with '{"key": "S1_' are parsed; K131 rows are skipped as raw text.

Functions used by tools/hl_build.py, tools/hl_analysis.py and tools/test_hl.py:
  label_set(text)    the label set read from the first line of a context window by the fixed rule HEADER_RULE (no gold):
                     "<n> categories: '<a>', '<b>', ...." with n equal to the number of quoted labels; None otherwise.
  prepare(shards, replies) -> dict:
    windows       [{"sha": sha256 of the window's unlabelled text, "codes": one character per data line in line order
                   ("0"-"5" = index in the sorted lower-case label set, "u" = unknown), "lines", "unknown"}];
    coverage      per window: lines, unknown, label accuracy (descriptive, against the labelled text);
    harness_only  the pipeline without a root: tools/ads_sim.b_all on the same labels (every in-scope line once, counted
                  with tools/subcall_repeat_analysis.answer_of), per question type, against the gold answer;
    _answers      {task id: the harness-only answer (normalised as answer_of) or None (tie, or a label_independent task
                  without a counting rule)}; used by tools/hl_analysis.py, never printed;
    cost          labelling cost of the W0 seed-1001 requests: requests, completion tokens, prompt characters, in all and
                  attributed per window by the share of the window's items in each request (W0 batches mix windows).
Self-checks (exit 2): pinned files; replies file sha256; 78 W0 seed-1001 requests answered; 776 units, 2 windows x 388
lines; the header rule gives the label set of the labelled lines in all 40 tasks; unlabelled and labelled data lines
align; harness-only comparison 18 of 24 (= B-all 75.0% of outputs/ads_s1_explore.txt) and count_one 1 of 12 (8.3%).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hl_prepare.py \
    --shards '../../../rlm-cache/shards19/data/*.parquet' --replies outputs/labelcheck/fc/labelcheck/replies.jsonl [--out <file>]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # as tools/ads_s1_explore.py, plus ads_sim
    "tools/ads_sim.py": "ce3ca269a26246945a74f694f7c40b79f6c35a32f72df81f1f1fed9ae7c64cf8",
    "tools/fc_prepare.py": "5b1eee9fbbf92f7e26b4816c7245e331812431be6d67dd1eec4748d41cc4ef0d",
    "tools/fc_units.json": "5ff155739e7faa42cb5593c7bf04c836f36d4a4c7d73b2e8b94fe2625af28087",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
}
REPLIES_SHA256 = "fcd7aa499ec8ff12085f5f066795bd5f264a29efa476bbe81522db8e37a100b7"  # BACKUP_MANIFEST.txt
S1_PREFIX = '{"key": "S1_'
ARM, SEED = "S1_W0", 1001
HEADER_RULE = re.compile(r"(\d+) categories: ((?:'[^']*'(?:, )?)+)\.")
MARK = "|| Instance:"
EXPECT = {"requests": 78, "units": 776, "windows": 2, "lines": 388, "tasks": 40, "comparison": (18, 24), "count_one": (1, 12)}
GROUP = {"compare_two": "comparison", "argmax": "comparison", "argmin": "comparison"}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def label_set(text):
    """Labels in header order from the window's first line, or None (rule HEADER_RULE; the stated count must match)."""
    first = (text or "").split("\n", 1)[0]
    found = HEADER_RULE.findall(first)
    if len(found) != 1:
        return None
    n, body = found[0]
    labs = re.findall(r"'([^']*)'", body)
    if int(n) != len(labs) or len({l.lower() for l in labs}) != len(labs) or not all(l.strip() for l in labs):
        return None
    return labs


def prepare(shards, replies_path):
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    if sha(open(replies_path, "rb").read()) != REPLIES_SHA256:
        raise Fail("replies file differs from the full-coverage replay's")
    fcp = load("fc_prepare", os.path.join(HERE, "fc_prepare.py"))
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    S = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    B = fcp.build_all(shards)
    L, sra, prep, X = list(B["labels"]), B["sra"], B["prep"], B["sets"]["S1"]
    keys = {x["key"]: x for x in B["req"] if x["arm"] == ARM and x["seed"] == SEED}
    lab_of, cost, seen = {}, defaultdict(Counter), set()
    for line in open(replies_path):
        if not line.startswith(S1_PREFIX):
            continue  # K131 rows: sealed, skipped as raw text
        r = json.loads(line)
        if r["key"] not in keys:
            continue
        if r["key"] in seen:
            raise Fail("duplicate row")
        seen.add(r["key"])
        x = keys[r["key"]]
        n = len(x["units"])
        labs = an.parse_r1(r.get("reply"), n, L, sa.parse_label) if r.get("error") is None else [None] * n
        for u, lab in zip(x["units"], labs):
            lab_of[u] = lab
            w = X["units"][u][0]
            cost[w]["requests"] += 1 / n
            cost[w]["completion_tokens"] += r["completion_tokens"] / n
            cost[w]["prompt_chars"] += len(x["prompt"]) / n
        c = cost["all"]
        c["requests"] += 1
        c["completion_tokens"] += r["completion_tokens"]
        c["prompt_chars"] += len(x["prompt"])
        c["errors"] += r.get("error") is not None
        c["not_stop"] += r.get("finish_reason") != "stop"
        c["mixed_windows"] += len({X["units"][u][0] for u in x["units"]}) > 1
    if len(seen) != EXPECT["requests"] or cost["all"]["errors"] or len(lab_of) != EXPECT["units"] != len(X["units"]):
        raise Fail(f"{len(seen)} W0 seed-1001 rows, {cost['all']['errors']} errors, {len(lab_of)} units")
    import pyarrow.parquet as pq
    runs1, tasks1, rows1, tables1 = B["sf"][0]["s1"]
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        sra.load_shards(shards)[prep.SHARD],
        columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels", "question", "task",
                 "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks1])]).to_pylist()}
    if len(tasks1) != EXPECT["tasks"]:
        raise Fail(f"{len(tasks1)} tasks")
    win = {}
    for t in tasks1:
        x = rows[t]
        labs = label_set(x["context_window_text"])
        if labs is None or sorted(l.lower() for l in labs) != L:
            raise Fail("the header rule does not give the label set")
        plain = [l for l in x["context_window_text"].split("\n") if MARK in l]
        lab_lines = [l for l in x["context_window_text_with_labels"].split("\n") if MARK in l]
        if len(plain) != len(lab_lines) or not all(b.startswith(a + " || Label:") for a, b in zip(plain, lab_lines)):
            raise Fail("unlabelled and labelled data lines do not align")
        win.setdefault(x["context_window_id"], (x["context_window_text"], x["context_window_text_with_labels"]))
    if len(win) != EXPECT["windows"] or sorted(win) != sorted(X["lines"]):
        raise Fail("windows")
    windows, coverage = [], []
    for k, w in enumerate(sorted(win)):
        plain, labelled = win[w]
        ids = X["lines"][w]
        gl = B["sra"].parse_lines(labelled, True)
        if len(ids) != EXPECT["lines"] or len(gl) != len(ids) or sum(MARK in l for l in plain.split("\n")) != len(ids):
            raise Fail("line count")
        codes = "".join("u" if lab_of[u] is None else str(L.index(lab_of[u])) for u in ids)
        windows.append({"sha": sha(plain), "codes": codes, "lines": len(ids), "unknown": codes.count("u")})
        ok = sum(lab_of[u] is not None and lab_of[u] == g.lower() for (d, us, q, g), u in zip(gl, ids))
        lab_n = len(ids) - codes.count("u")
        coverage.append({"window": k + 1, "lines": len(ids), "unknown": codes.count("u"),
                         "unknown_pct": round(100 * codes.count("u") / len(ids), 1),
                         "accuracy_labelled_pct": round(100 * ok / lab_n, 1), "accuracy_all_lines_pct": round(100 * ok / len(ids), 1),
                         "requests": round(cost[w]["requests"], 1), "completion_tokens": round(cost[w]["completion_tokens"]),
                         "prompt_chars": round(cost[w]["prompt_chars"])})
    # harness-only pipeline: ads_sim.b_all with one reply per unit (the W0 seed-1001 label)
    from types import SimpleNamespace
    ops = SimpleNamespace(answer_of=sra.answer_of, in_scope=sra.in_scope)
    seqs = {u: [lab] for u, lab in lab_of.items()}
    by, h_ans = defaultdict(Counter), {}
    for t in tasks1:
        x = rows[t]
        ty = str(x["task"]).split(".")[-1]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        if rule["kind"] in ("excluded", "label_independent"):
            by[ty]["tasks"] += 1
            by[ty]["not_covered"] += 1
            by["kind:" + rule["kind"]]["tasks"] += 1
            by["kind:" + rule["kind"]]["not_covered"] += 1
            continue
        gl = sra.parse_lines(x["context_window_text_with_labels"], True)
        gold = sra.answer_of(rule, [(u, lb.lower()) for d, u, q, lb in gl if sra.in_scope(rule, d, u)])
        if gold is None or gold != sra.norm_answer(x["answer"]):
            raise Fail("a rule-resolved task whose gold answer is not reproduced")
        task = {"id": t, "rule": rule, "lines": [(d, u, prep.unit_id(x["context_window_id"], q)) for d, u, q, lb in gl]}
        pred, asks, _ = S.b_all(task, seqs, ops)
        h_ans[t] = pred
        for key in (ty, "kind:" + rule["kind"], "group:" + GROUP.get(rule["kind"], rule["kind"])):
            by[key]["tasks"] += 1
            by[key]["correct"] += pred == gold
            by[key]["asks"] += asks
    comp, c1 = by["group:comparison"], by["group:count_one"]
    if (comp["correct"], comp["tasks"]) != EXPECT["comparison"] or (c1["correct"], c1["tasks"]) != EXPECT["count_one"]:
        raise Fail(f"harness-only: comparison {comp['correct']} / {comp['tasks']}, count_one {c1['correct']} / {c1['tasks']}")
    a = cost["all"]
    return {"labels_n": len(L), "windows": windows, "coverage": coverage,
            "harness_only": {k: dict(v) for k, v in sorted(by.items())},
            "cost": {"requests": a["requests"], "completion_tokens": a["completion_tokens"], "prompt_chars": a["prompt_chars"],
                     "not_stop": a["not_stop"], "requests_mixing_windows": a["mixed_windows"]},
            "_answers": h_ans,  # {task: harness-only answer (normalised) or None}; never printed
            "_scan": (set(L), {q for v in X["units"].values() for q in [v[1]]})}


def report(P):
    out = ["Harness-labelled context: offline preparation (W0 seed-1001 labels of the full-coverage replay; S1 only)", "",
           f"label set: {P['labels_n']} labels, read from each window's first line by the fixed rule (40 of 40 tasks)",
           "labelling requests (W0, seed 1001): " + json.dumps(P["cost"]), "", "## Coverage per window"]
    out += [json.dumps(c) for c in P["coverage"]]
    n = sum(c["lines"] for c in P["coverage"])
    u = sum(c["unknown"] for c in P["coverage"])
    out.append(f"both windows: lines {n}, unknown {u} ({100 * u / n:.1f}%)")
    out += ["", "## Harness-only pipeline (ads_sim.b_all on the same labels; correct = equal to the gold answer)"]
    for k, v in P["harness_only"].items():
        cov = v["tasks"] - v.get("not_covered", 0)
        pct = f" ({100 * v.get('correct', 0) / v['tasks']:.1f}% of the tasks)" if cov else ""
        out.append(f"{k}: tasks {v['tasks']}, correct {v.get('correct', 0)}{pct}, not covered {v.get('not_covered', 0)}"
                   + (f", mean in-scope lines {round(v.get('asks', 0) / cov, 1)}" if cov else ""))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--replies", default="outputs/labelcheck/fc/labelcheck/replies.jsonl")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        P = prepare(a.shards, a.replies)
        text = report(P)
        sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
        hits = sra.output_scan(text, *P["_scan"])
        if hits[0] or hits[1] or any(w["codes"] in text for w in P["windows"]):
            raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
