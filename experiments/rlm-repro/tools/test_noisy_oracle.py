"""Tests for the runner's noisy oracle (kernel/run_rlm.py, NoisyOracle, oracle_label_set, the noisy-oracle PHASES; PROPOSED
2026-11-02). No model, no network. Prints AGGREGATES ONLY (counts, shares and pass/fail; no context lines, questions,
labels, prompts or replies).

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/test_noisy_oracle.py [--shard16k <validation-00003-of-00009.parquet>]
A. NoisyOracle on a synthetic context (no dataset text): answers fixed per (task, question, seed) (repeated calls, message
   lists, new instances); different seeds give different draws; correct questions at q = 0.73 are a subset of those at
   q = 0.90 and wrong labels agree where both are wrong; correct share near q; a wrong label never equals the gold label and
   follows NOISY_CONFUSION's row; prompts without exactly one question, or without gold, are not answered; bad q or weights
   are refused. Through instrument_subcalls: answered prompts (right or wrong) never reach the sub-model, batches keep the
   input order, records count "oracle" (all answered) and "oracle_wrong"; the q = 1 OracleTable path has no "oracle_wrong".
B. Constants: NOISY_CONFUSION = tools/noisy_confusion.json, NOISY_RUNS_* = tools/noisy_runs.json; the two phases of version 14
   (q, output, reserve, 61 suffixed run ids each) and their worker commands; the 5 h cap. Since 2026-11-03 (window
   replication) these two items are read from the runner's comment "Version 14 (noisy-oracle experiment) used PHASES = [...]
   with KAGGLE_BUDGET_S 18000", evaluated with the runner's constants.
C. With --shard16k and the Step A outputs: oracle_label_set gives 6 labels, equal to tools/noisy_prepare.py's set; on every
   completed Step A sub-call the noisy oracle answers exactly when the q = 1 oracle does, with the gold label when right.
"""
import argparse, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
RES = []


def check(name, ok, info=""):
    RES.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f" {info}" if info else ""))


def synthetic(n=3000):
    labs = [f"synthlabel{i}" for i in range(6)]
    qs = [f"Synthetic test question number {i:05d} about nothing?" for i in range(n)]
    ctx = "\n".join(f"Date: Jan 01, 2000 || User: {i} || Instance: {q}" for i, q in enumerate(qs))
    lab = "\n".join(f"Date: Jan 01, 2000 || User: {i} || Instance: {q} || Label: {labs[i % 6]}" for i, q in enumerate(qs))
    ctx += f"\nDate: Jan 02, 2000 || User: 99 || Instance: {qs[5]}"
    lab += f"\nDate: Jan 02, 2000 || User: 99 || Instance: {qs[5]} || Label: {labs[0]}"  # qs[5] has two labels -> no gold
    return qs, labs, ctx, lab


def part_a():
    from rlm.environments.local_repl import LocalREPL

    qs, labs, ctx, lab = synthetic()
    T = r.OracleTable(ctx, lab)
    W = r.NOISY_CONFUSION
    N73 = r.NoisyOracle(T, "oolong_1", 1, 0.73, labs, W)
    N90 = r.NoisyOracle(T, "oolong_1", 1, 0.90, labs, W)
    good = [i for i in range(len(qs)) if i != 5]
    a73 = [N73.answer("Classify: " + qs[i]) for i in good]
    a73b = [N73.answer([{"role": "user", "content": "Q: " + qs[i]}]) for i in good]
    a73c = [r.NoisyOracle(T, "oolong_1", 1, 0.73, labs, W).answer(qs[i] + " ?") for i in good]
    check("fixed per (task, question, seed): repeated, message-list and new-instance answers equal", a73 == a73b == a73c)
    s2 = [r.NoisyOracle(T, "oolong_1", 2, 0.73, labs, W).answer(qs[i]) for i in good]
    t2 = [r.NoisyOracle(T, "oolong_2", 1, 0.73, labs, W).answer(qs[i]) for i in good]
    check("other seed / other task -> other draws", sum(x != y for x, y in zip(a73, s2)) > 100 and sum(x != y for x, y in zip(a73, t2)) > 100)
    a90 = [N90.answer(qs[i]) for i in good]
    gold = [T.gold[qs[i]] for i in good]
    right73 = {i for i, (x, h) in enumerate(a73) if h == "oracle"}
    right90 = {i for i, (x, h) in enumerate(a90) if h == "oracle"}
    both_wrong = [i for i in range(len(good)) if i not in right90]
    check("nesting: correct at 0.73 subset of correct at 0.90; same wrong label where both wrong",
          right73 <= right90 and all(a73[i] == a90[i] for i in both_wrong))
    sh73, sh90 = len(right73) / len(good), len(right90) / len(good)
    check("correct share near q (3,000 questions)", 0.70 <= sh73 <= 0.76 and 0.88 <= sh90 <= 0.92, f"({sh73:.3f}, {sh90:.3f})")
    check("answered label is gold exactly when how = oracle; wrong label never gold",
          all((x == g) == (h == "oracle") and h in ("oracle", "oracle_wrong") for (x, h), g in zip(a73, gold)))
    N01 = r.NoisyOracle(T, "oolong_1", 1, 0.01, labs, W)
    rows = {i: Counter() for i in range(6)}
    for i in good:
        x, h = N01.answer(qs[i])
        if h == "oracle_wrong":
            rows[labs.index(T.gold[qs[i]])][labs.index(x)] += 1
    tv = max(0.5 * sum(abs(rows[g][j] / sum(rows[g].values()) - W[g][j] / sum(W[g])) for j in range(6)) for g in range(6))
    check("wrong labels follow NOISY_CONFUSION rows (q = 0.01; max total variation < 0.08)",
          tv < 0.08 and all(rows[g][g] == 0 for g in range(6)), f"({tv:.3f})")
    check("no question / two questions / no gold -> not answered",
          N73.answer("nothing here") == (None, "") and N73.answer(qs[1] + qs[2]) == (None, "") and N73.answer(qs[5]) == (None, "no_gold"))
    bad = 0
    for args in ((1.0, W), (0.0, W), (0.5, W[:5]), (0.5, [[1] * 6] * 6)):
        try:
            r.NoisyOracle(T, "oolong_1", 1, args[0], labs, args[1])
        except ValueError:
            bad += 1
    check("bad q or weights refused", bad == 4)

    sent = {"single": 0, "batched": []}

    def stub_single(self, prompt, model=None):
        sent["single"] += 1
        return "SUB"

    def stub_batched(self, prompts, model=None):
        sent["batched"].append(list(prompts))
        return [f"SUB[{p[-6:]}]" for p in prompts]

    o_single, o_batched = LocalREPL._llm_query, LocalREPL._llm_query_batched
    LocalREPL._llm_query, LocalREPL._llm_query_batched = stub_single, stub_batched
    try:
        with r.instrument_subcalls(block=False, split=True, oracle=N73) as recs:
            outs = [LocalREPL._llm_query(None, "Q: " + qs[i]) for i in good[:40]]
            out_two = LocalREPL._llm_query(None, "Two: " + qs[1] + " " + qs[2])
            prompts = [("Q: " + qs[i]) if i % 2 == 0 else ("Q2: " + qs[i] + " / " + qs[i + 1] + f" #{i:04d}") for i in range(10, 60)]
            outb = LocalREPL._llm_query_batched(None, prompts)
        exp_b = [N73.answer(p)[0] if i % 2 == 0 else f"SUB[{p[-6:]}]" for i, p in zip(range(10, 60), prompts)]
        check("through instrument_subcalls: answered prompts never reach the sub-model; batch order kept; split 20+5",
              outs == [N73.answer("Q: " + qs[i])[0] for i in good[:40]] and out_two == "SUB" and sent["single"] == 1
              and outb == exp_b and [len(b) for b in sent["batched"]] == [20, 5])
        rec = list(recs)
        n_wrong_single = sum(N73.answer("Q: " + qs[i])[1] == "oracle_wrong" for i in good[:40])
        n_wrong_b = sum(N73.answer(p)[1] == "oracle_wrong" for i, p in zip(range(10, 60), prompts) if i % 2 == 0)
        check("records: oracle counts all answered, oracle_wrong the wrong ones; no labels or prompts",
              sum(x["oracle"] for x in rec[:40]) == 40 and sum(x["oracle_wrong"] for x in rec[:40]) == n_wrong_single
              and rec[40]["oracle"] == 0 and rec[41]["oracle"] == 25 and rec[41]["oracle_wrong"] == n_wrong_b
              and not any(l in json.dumps(rec) for l in labs) and all(x["prompts"] == [] for x in rec),
              f"(wrong {n_wrong_single} of 40 single, {n_wrong_b} of 25 batched)")
        with r.instrument_subcalls(block=False, split=True, oracle=T) as recs1:
            LocalREPL._llm_query(None, "Q: " + qs[0])
            LocalREPL._llm_query_batched(None, prompts)
        check("q = 1 OracleTable path: records without oracle_wrong", not any("oracle_wrong" in x for x in recs1)
              and recs1[0]["oracle"] == 1 and recs1[1]["oracle"] == 25)
    finally:
        LocalREPL._llm_query, LocalREPL._llm_query_batched = o_single, o_batched


def part_b():
    C = json.load(open(os.path.join(HERE, "noisy_confusion.json")))
    R = json.load(open(os.path.join(HERE, "noisy_runs.json")))
    check("NOISY_CONFUSION = tools/noisy_confusion.json weights", r.NOISY_CONFUSION == C["weights"])
    check("NOISY_RUNS_* = tools/noisy_runs.json", r.NOISY_RUNS_AFFECTED == R["affected"] and r.NOISY_RUNS_SAMPLE == R["determinism_sample"]
          and len(R["affected"]) == 51 and len(R["determinism_sample"]) == 10 and not set(R["affected"]) & set(R["determinism_sample"]))
    # Since 2026-11-03 the runner's PHASES hold the window-replication session; version 14's phases and cap are kept there
    # as a comment block, which is evaluated here with the runner's constants and checked as before.
    src = open(os.path.join(HERE, "..", "kernel", "run_rlm.py")).read()
    head, tail = "# Version 14 (noisy-oracle experiment) used PHASES = [", "# with KAGGLE_BUDGET_S 18000."
    block = src.split(head, 1)[1].split(tail, 1)[0] if head in src and tail in src.split(head, 1)[1] else ""
    expr = "[" + "\n".join(l.lstrip()[2:] if l.lstrip().startswith("# ") else l.lstrip().lstrip("#") for l in block.splitlines())
    try:
        ph = eval(expr, vars(r))
    except Exception:
        ph = []
    ok = (len(ph) == 2 and [p["oracle_q"] for p in ph] == [0.73, 0.90] and [p["out"] for p in ph] == ["noisy073", "noisy090"]
          and [p["reserve_s"] for p in ph] == [r.NOISY_RESERVE_S, 0] and all(p["oracle"] and p["depths"] == "1" and p["task_set"] == "h40"
                                                                             and not p["no_score"] for p in ph)
          and all(p["only"] == [x + s for x in R["determinism_sample"] + R["affected"]] for p, s in zip(ph, ("_noisy073", "_noisy090"))))
    check("version-14 PHASES (runner comment): q 0.73 then 0.90, outputs, reserve, 61 suffixed ids each", ok)
    cmds = [r.worker_cmd(p, "py", "run_rlm.py", "http://x/v1", "m", 1.0) for p in ph]
    check("worker commands carry --oracle --oracle-q and the id list",
          all("--oracle" in c and c[c.index("--oracle-q") + 1] == q and len(c[c.index("--only-run-ids") + 1].split(",")) == 61
              for c, q in zip(cmds, ("0.73", "0.9"))))
    check("version-14 cap recorded in the runner comment: KAGGLE_BUDGET_S 18000 (5 h)", bool(block))


def part_c(shard):
    import pyarrow.parquet as pq

    npre = load("noisy_prepare", os.path.join(HERE, "noisy_prepare.py"))
    cov = load("coverage_analysis", os.path.join(HERE, "coverage_analysis.py"))
    rows = [x for x in pq.read_table(shard, columns=["id", "dataset", "context_window_text", "context_window_text_with_labels"]).to_pylist()
            if x["dataset"] == "trec_coarse"]
    labels = r.oracle_label_set(shard)
    check("oracle_label_set: 6 labels, = noisy_prepare's set", len(labels) == 6 and labels == npre.label_set(x["context_window_text_with_labels"] for x in rows))
    byid = {f"oolong_{x['id']}": x for x in rows}
    runs = cov.runs_of(["stepA"], "1", "lib")
    n = agree = 0
    right = {0.73: set(), 0.90: set()}
    distinct = set()
    for (task, seed), run in sorted(runs.items()):
        T = r.OracleTable(byid[task]["context_window_text"], byid[task]["context_window_text_with_labels"])
        NO = {q: r.NoisyOracle(T, task, int(seed), q, labels, r.NOISY_CONFUSION) for q in right}
        for it in cov.traj_lines(run["traj"])[1:]:
            for cb in it.get("code_blocks") or []:
                for c in (cb.get("result") or {}).get("rlm_calls") or []:
                    p = c.get("prompt")
                    g, h = T.answer(p)
                    n += 1
                    ok = True
                    for q, N in NO.items():
                        x, hn = N.answer(p)
                        ok &= (hn in ("oracle", "oracle_wrong")) == (h == "oracle") and (hn != "oracle" or x == g)
                        if h == "oracle":
                            qi = T.hits(T.prompt_text(p))[0]
                            distinct.add((task, seed, qi))
                            if hn == "oracle":
                                right[q].add((task, seed, qi))
                    agree += ok
    sh = {q: round(len(v) / len(distinct), 3) for q, v in right.items()}
    check("Step A sub-calls: noisy oracle answers exactly when the q = 1 oracle does, gold when right", agree == n and n > 0,
          f"(completed sub-calls {n}; distinct (task, seed, question) answered {len(distinct)}; correct share at 0.73 / 0.90: {sh[0.73]} / {sh[0.90]})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard16k")
    a = ap.parse_args()
    part_a()
    part_b()
    if a.shard16k:
        part_c(a.shard16k)
    print(f"{sum(RES)} passed, {len(RES) - sum(RES)} failed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
