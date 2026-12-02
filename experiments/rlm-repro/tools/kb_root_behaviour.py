"""What the root did in "keyed batches with a root" (Kaggle versions 27 and 28; 2026-12-02).

POST HOC / DESCRIPTIVE: no test, no p-value, no decision. Written after the registered analysis (ae2a7de, STOP) on
the project lead's order of 2026-12-02. Reads the rows and trajectories of both sessions and the OOLONG shard
locally; prints AGGREGATES ONLY: no context lines, questions, label names, answers, prompts, code or model text.

Rules (structure only):
- Strategy of a run: tools/decomposition_analysis.strategy (unchanged), from the kinds of its completed sub-calls.
- Numbered batch: tools/kb_analysis.is_numbered_batch (unchanged): a completed sub-call whose prompt holds >= 2 item
  lines of context questions, >= 2 of them numbered. Its size = its item lines.
- Self-labelling in the REPL: a run without a context sub-call (iv_a or iv_b) whose code quotes >= 2 distinct labels
  of the task's label set (full label or its first word, as a string literal).
- Main strategy (first rule that applies):
    numbered_batches  >= 1 numbered batch;
    per_question      strategy i_per_question;
    passages          strategy ii_lines, ii_counts or iii_whole_context (chunks or the whole context, not numbered);
    self_labelled     self-labelling in the REPL;
    no_subcall        strategy iv_a_no_subcall;
    other             combined, or iv_b without self-labelling.
- Numbered-batch code: a code block that calls llm_query_batched and numbers items (enumerate, or a format-string
  field followed by ":", "." or ")"). The batch size may be set in an earlier block, so it is not required.
- Counting by sub-call: a completed chunk or whole-context sub-call with a "counts" reply
  (decomposition_analysis.reply_type), or a sub-call without context questions whose prompt asks "how many" or
  to count.
- Exceptions: the exception type named on the last exception line of a block's stderr (no message text).
- Abandoned batching: numbered-batch code but no numbered batch completed; cause = the exception type of the first
  block with numbered-batch code, else "failed sub-calls" if the row counts failed sub-calls, else "no exception".
- Ran out of turns: ended_by == "default_answer".
Fully correct: score == 1.0. Groups: comparison (compare_two, argmax, argmin), count_one, label_independent
(tools/subcall_repeat_analysis.scope_rule, as tools/kb_analysis.py).

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/kb_root_behaviour.py \
      --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/kb_root_behaviour.txt
Exit codes: 0 done; 2 input error or output scan hit (nothing written).
"""
import argparse, importlib.machinery, importlib.util, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SESSIONS = ("outputs/kb/kb/results.jsonl", "outputs/kb2/kb2/results.jsonl")
ARMS = (("K", "K"), ("d1", "lib"))
GROUPS = ("comparison", "count_one", "label_independent")
MAIN = ("numbered_batches", "per_question", "passages", "self_labelled", "no_subcall", "other")
NUMBERING = re.compile(r"enumerate\(|\{[^{}\n]*\}\s*[:.)]")
EXC = re.compile(r"^\s*([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt|Timeout))\b")
COUNT_ASK = re.compile(r"how many|\bcount\b|\bcounts\b|\bcounting\b", re.I)


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: tools/test_kb_root_behaviour.py)
def batching_code(code):
    return bool(code and "llm_query_batched" in code and NUMBERING.search(code))


def exception_type(stderr):
    """The exception type of the last exception line of a stderr text, or None."""
    last = None
    for line in (stderr or "").splitlines():
        m = EXC.match(line)
        if m:
            last = m.group(1).split(".")[-1]
    return last


def quoted_labels(code, labels):
    """Distinct labels quoted as string literals in code (full label or its first word), case-insensitive."""
    t, out = (code or "").lower(), set()
    for lab in labels:
        for form in {lab, lab.split()[0]}:
            if re.search(r"[\"']\s*" + re.escape(form) + r"\s*[\"']", t):
                out.add(lab)
    return out


def main_strategy(strategy, n_numbered, self_labelled):
    if n_numbered:
        return "numbered_batches"
    if strategy == "i_per_question":
        return "per_question"
    if strategy in ("ii_lines", "ii_counts", "iii_whole_context"):
        return "passages"
    if self_labelled:
        return "self_labelled"
    if strategy == "iv_a_no_subcall":
        return "no_subcall"
    return "other"


def abandon_cause(blocks, n_numbered, failed):
    """blocks: [(numbered-batch code?, exception type or None)] in order. None if not abandoned."""
    first = next((b for b in blocks if b[0]), None)
    if first is None or n_numbered:
        return None
    if first[1]:
        return first[1]
    return "failed sub-calls" if failed else "no exception"


# ---------------------------------------------------------------- analysis
def run(a):
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    da = load("decomposition_analysis", os.path.join(HERE, "decomposition_analysis.py"))
    strat = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    ka = load("kb_analysis", os.path.join(HERE, "kb_analysis.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    import pyarrow.parquet as pq
    paths = sra.load_shards(a.shards)
    rows_all = []
    for p in SESSIONS:
        rows_all += [json.loads(l) for l in open(os.path.join(ROOT, p))]
    tasks = sorted({str(d["task_id"]) for d in rows_all})
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        paths[ka.SHARD], columns=["id", "context_window_text", "context_window_text_with_labels", "task", "question",
                                  "answer_type"], filters=[("id", "in", [int(t.split("_")[1]) for t in tasks])]).to_pylist()}
    labels = sorted(l.lower() for l in r.oracle_label_set(paths[ka.SHARD], "trec_coarse"))
    kinds = {t: sra.scope_rule(rows[t]["question"], rows[t]["task"], rows[t]["answer_type"], labels)["kind"] for t in tasks}
    group = {t: "comparison" if kinds[t] in ka.COMPARISON else kinds[t] for t in tasks}
    if Counter(group.values()) != Counter({"comparison": 24, "count_one": 12, "label_independent": 4}) or len(tasks) != 40:
        raise Fail("task groups differ from the registered 24 / 12 / 4")
    ctx = {}
    for t in tasks:
        T = r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"])
        allq = {l.split(da.MARK, 1)[1].strip() for l in rows[t]["context_window_text"].splitlines() if da.MARK in l} - {""}
        ctx[t] = {"T": T, "allq": allq, "labels": labels, "nq": len(T.questions)}

    recs = {name: [] for name, _ in ARMS}
    for p in SESSIONS:
        base = os.path.dirname(os.path.join(ROOT, p))
        for line in open(os.path.join(ROOT, p)):
            d = json.loads(line)
            name = {"K": "K", "lib": "d1"}[d["arm"]]
            t = str(d["task_id"])
            traj = os.path.join(base, "trajectories", d["run_id"])
            dec = da.process_run({"task": t, "seed": str(d["seed"]), "row": d, "traj": traj}, ctx[t], sra, strat,
                                 strat.cov, False)
            T, allq = ctx[t]["T"], ctx[t]["allq"]
            tr = strat.cov.traj_lines(traj)
            blocks, sizes, codes, count_by_sub = [], [], [], 0
            for it in tr[1:]:
                for cb in it.get("code_blocks") or []:
                    code, res = cb.get("code") or "", cb.get("result") or {}
                    codes.append(code)
                    blocks.append((batching_code(code), exception_type(res.get("stderr"))))
                    for c in res.get("rlm_calls") or []:
                        pr = T.prompt_text(c.get("prompt"))
                        h = T.hits(pr)
                        if len(h) >= 2:
                            f, n = ka.is_numbered_batch(pr, T.hits, T.questions, allq, da.item_lines)
                            if f:
                                sizes.append(n)
                        elif not h and COUNT_ASK.search(pr):
                            count_by_sub += 1
            chunk_counts = sum(v for k, v in dec["reply_types"].items() if k.endswith(":counts"))
            iv = dec["strategy"].startswith("iv_")
            selfl = iv and len(quoted_labels("\n".join(codes), labels)) >= 2
            recs[name].append({
                "group": group[t], "fc": int(d["score"] == 1.0), "strategy": dec["strategy"],
                "main": main_strategy(dec["strategy"], len(sizes), selfl), "sizes": sizes,
                "batch_code": any(b[0] for b in blocks), "abandon": abandon_cause(blocks, len(sizes), d["subcalls_failed"]),
                "exc_after": sorted({b[1] for b in blocks[next((i for i, b in enumerate(blocks) if b[0]), len(blocks)):] if b[1]}),
                "exc_any": sorted({b[1] for b in blocks if b[1]}),
                "count_by_sub": int(chunk_counts > 0 or count_by_sub > 0), "out_of_turns": int(d["ended_by"] == "default_answer"),
                "failed": d["subcalls_failed"], "failed_runs": int(d["subcalls_failed"] > 0)})
    for name in recs:
        if len(recs[name]) != 160:
            raise Fail(f"arm {name}: {len(recs[name])} runs, not 160")

    def fc(rs):
        return f"{sum(x['fc'] for x in rs)}/{len(rs)}" if rs else "0/0"

    out = ["POST HOC / DESCRIPTIVE: what the root did in keyed batches with a root (versions 27 and 28); no test, no "
           "decision; strategies are chosen by the root, so every difference is confounded with the task and the arm.", ""]
    out.append("## Main strategy by arm and group: runs (fully correct / runs)")
    for name, _ in ARMS:
        for g in GROUPS + ("all",):
            rs = [x for x in recs[name] if g == "all" or x["group"] == g]
            out.append(f"{name} {g}: " + "; ".join(
                f"{m} {sum(x['main'] == m for x in rs)} (fc {fc([x for x in rs if x['main'] == m])})" for m in MAIN))
    out.append("")
    out.append("## Underlying strategies (tools/decomposition_analysis.strategy) by arm")
    for name, _ in ARMS:
        out.append(f"{name}: " + json.dumps(dict(sorted(Counter(x["strategy"] for x in recs[name]).items()))))
        out.append(f"{name} numbered_batches runs by strategy: " + json.dumps(dict(sorted(Counter(
            x["strategy"] for x in recs[name] if x["main"] == "numbered_batches").items()))))
    out.append("")
    out.append("## Batching and errors by arm (runs; fully correct / runs)")
    for name, _ in ARMS:
        rs = recs[name]
        bc = [x for x in rs if x["batch_code"]]
        sent = [x for x in rs if x["sizes"]]
        ten = [x for x in sent if 10 in x["sizes"]]
        wrong = [x for x in sent if any(s != 10 for s in x["sizes"])]
        only_wrong = [x for x in sent if 10 not in x["sizes"]]
        ab = [x for x in rs if x["abandon"]]
        cs = [x for x in rs if x["count_by_sub"]]
        out += [f"{name}: numbered-batch code {len(bc)} (fc {fc(bc)}); numbered batch sent {len(sent)} (fc {fc(sent)}); "
                f"with a batch of 10 items {len(ten)} (fc {fc(ten)}); with a batch of another size {len(wrong)} "
                f"(fc {fc(wrong)}); only other sizes {len(only_wrong)} (fc {fc(only_wrong)})",
                f"{name}: numbered batch sent without numbered-batch code (by the code rule) {sum(not x['batch_code'] for x in sent)}; "
                f"numbered-batch code and a batch sent {sum(x['batch_code'] for x in sent)}",
                f"{name}: numbered-batch code but no numbered batch completed (abandoned) {len(ab)} (fc {fc(ab)}); causes "
                + json.dumps(dict(sorted(Counter(x["abandon"] for x in ab).items()))),
                f"{name}: abandoned, by cause and actual strategy " + json.dumps(dict(sorted(Counter(
                    f"{x['abandon']} / {x['strategy']}" for x in ab).items()))),
                f"{name}: abandoned, ran out of turns {sum(x['out_of_turns'] for x in ab)}; abandoned, exception types in "
                f"the batching block or later " + json.dumps(dict(sorted(Counter(e for x in ab for e in x["exc_after"]).items()))),
                f"{name}: batch sent, exception types in the batching block or later (runs) " + json.dumps(dict(sorted(Counter(
                    e for x in sent for e in x["exc_after"]).items()))) + f"; batch sent and ran out of turns "
                f"{sum(x['out_of_turns'] for x in sent)} (fc {fc([x for x in sent if x['out_of_turns']])})",
                f"{name}: counting by sub-call {len(cs)} (fc {fc(cs)}); of these, numbered batch sent {sum(bool(x['sizes']) for x in cs)}",
                f"{name}: runs with failed sub-calls {sum(x['failed_runs'] for x in rs)}, failed sub-calls {sum(x['failed'] for x in rs)}; "
                f"of these runs: numbered batch sent {sum(bool(x['sizes']) for x in rs if x['failed'])}, numbered-batch code "
                f"{sum(x['batch_code'] for x in rs if x['failed'])}, fc {fc([x for x in rs if x['failed']])}",
                f"{name}: ran out of turns {sum(x['out_of_turns'] for x in rs)} (fc {fc([x for x in rs if x['out_of_turns']])}); "
                f"runs with any exception {sum(bool(x['exc_any']) for x in rs)}; exception types (runs) "
                + json.dumps(dict(sorted(Counter(e for x in rs for e in x["exc_any"]).items())))]
        for g in GROUPS:
            gs = [x for x in rs if x["group"] == g]
            out.append(f"{name} {g}: numbered-batch code {sum(x['batch_code'] for x in gs)}, batch sent {sum(bool(x['sizes']) for x in gs)}, "
                       f"abandoned {sum(bool(x['abandon']) for x in gs)}, counting by sub-call {sum(x['count_by_sub'] for x in gs)}, "
                       f"ran out of turns {sum(x['out_of_turns'] for x in gs)}")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(labels), {q for x in ctx.values() for q in x["T"].questions})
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
