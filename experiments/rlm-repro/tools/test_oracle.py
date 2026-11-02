"""Tests for the runner's oracle sub-calls (kernel/run_rlm.py, OracleTable and instrument_subcalls(oracle=...); PROPOSED
2026-11-02). No model, no network. Prints AGGREGATES ONLY (counts and pass/fail; no context lines, questions, labels,
prompts or replies).

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/test_oracle.py [--shard16k <validation-00003-of-00009.parquet>]
A. Routing, on a synthetic context (no dataset text): a single llm_query with one question -> its gold label, without a
   sub-model call; with two questions, no question or a question without a unique gold label -> sub-model; a batch mixing
   both -> oracle labels and sub-model replies in the input order, only the non-oracle prompts reach the sub-model, split
   into chunks of <= SUBCALL_BATCH_MAX; a batch answered entirely by the oracle makes no sub-model call; without the
   oracle the wrapper behaves as before (all prompts to the sub-model, an empty batch still passed on); records hold
   counts only; message-list prompts are read as in tools/strategy_analysis.py.
B. Equivalence with tools/strategy_analysis.py (needs --shard16k and the Step A outputs): for every completed sub-call
   of Step A (16K, depth 1), the runner's OracleTable decides "exactly one question with gold" exactly when
   strategy_analysis.questions_in finds one question with an unambiguous gold label, and returns that label.
"""
import argparse, importlib.util, json, os, sys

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


def synthetic():
    qs = [f"Synthetic test question number {i:03d} about nothing?" for i in range(60)]
    labs = ["alpha", "beta gamma", "delta"]
    ctx = "\n".join(f"Date: Jan 01, 2000 || User: {i} || Instance: {q}" for i, q in enumerate(qs))
    lab = "\n".join(f"Date: Jan 01, 2000 || User: {i} || Instance: {q} || Label: {labs[i % 3]}" for i, q in enumerate(qs))
    # question 59 appears a second time with a different label -> no gold
    ctx += f"\nDate: Jan 02, 2000 || User: 99 || Instance: {qs[59]}\nDate: Jan 02, 2000 || User: 98 || Instance: short q"
    lab += f"\nDate: Jan 02, 2000 || User: 99 || Instance: {qs[59]} || Label: alpha" \
           f"\nDate: Jan 02, 2000 || User: 98 || Instance: short q || Label: alpha"
    return qs, labs, ctx, lab


def part_a():
    from rlm.environments.local_repl import LocalREPL

    qs, labs, ctx, lab = synthetic()
    gold = {q: labs[i % 3] for i, q in enumerate(qs)}
    T = r.OracleTable(ctx, lab)
    check("table: 60 questions >= 20 chars (short one skipped)", len(T.questions) == 60, f"({len(T.questions)})")
    check("table: conflicting label -> no gold", T.gold.get(qs[59]) is None and T.gold.get(qs[0]) == "alpha")
    sent = {"single": [], "batched": []}

    def stub_single(self, prompt, model=None):
        sent["single"].append(prompt)
        return "SUB:" + str(len(sent["single"]))

    def stub_batched(self, prompts, model=None):
        sent["batched"].append(list(prompts))
        return [f"SUB[{p[-6:]}]" for p in prompts]

    o_single, o_batched = LocalREPL._llm_query, LocalREPL._llm_query_batched
    LocalREPL._llm_query, LocalREPL._llm_query_batched = stub_single, stub_batched
    try:
        with r.instrument_subcalls(block=False, split=True, oracle=T) as recs:
            out1 = LocalREPL._llm_query(None, "Classify this question: " + qs[4])
            n1 = len(sent["single"])
            out2 = LocalREPL._llm_query(None, "Two: " + qs[1] + "\n" + qs[2])
            out3 = LocalREPL._llm_query(None, "No question here at all")
            out4 = LocalREPL._llm_query(None, "Ambiguous: " + qs[59])
            out5 = LocalREPL._llm_query(None, [{"role": "user", "content": "Line: " + ctx.splitlines()[7]}])
            check("single, one question -> gold label, no sub-model call", out1 == gold[qs[4]] and n1 == 0)
            check("single, two questions -> sub-model", out2 == "SUB:1")
            check("single, no question -> sub-model", out3 == "SUB:2")
            check("single, question without gold -> sub-model", out4 == "SUB:3")
            check("single, message-list prompt with one full line -> gold label", out5 == gold[qs[7]] and len(sent["single"]) == 3)
            # batch of 50: even positions one question (oracle), odd positions two questions (sub-model): 25 to the sub-model
            prompts = [("Q: " + qs[i]) if i % 2 == 0 else ("Q2: " + qs[i] + " / " + qs[(i + 1) % 59] + f" #{i:04d}")
                       for i in range(50)]
            out6 = LocalREPL._llm_query_batched(None, prompts)
            exp = [gold[qs[i]] if i % 2 == 0 else f"SUB[{prompts[i][-6:]}]" for i in range(50)]
            check("batch, mixed -> input order kept", out6 == exp)
            check("batch, mixed -> only non-oracle prompts sent, split 20+5",
                  [len(b) for b in sent["batched"]] == [20, 5] and all(p.startswith("Q2: ") for b in sent["batched"] for p in b))
            out7 = LocalREPL._llm_query_batched(None, ["Q: " + qs[i] for i in range(10, 40)])
            check("batch, all oracle -> no sub-model call", len(sent["batched"]) == 2 and out7 == [gold[qs[i]] for i in range(10, 40)])
        rec = list(recs)
        check("records: oracle counts", [x.get("oracle") for x in rec] == [1, 0, 0, 0, 1, 25, 30]
              and [x.get("oracle_no_gold") for x in rec] == [0, 0, 0, 1, 0, 0, 0], str([x.get("oracle") for x in rec]))
        check("records: completed = sub-model replies only", [x.get("completed") for x in rec] == [0, 1, 1, 1, 0, 25, 0]
              and rec[5].get("chunks") == [20, 5] and "chunks" not in rec[6])
        dump = json.dumps(rec)
        check("records: no prompt text, no label", not any(q[:20] in dump for q in qs) and not any(l in dump for l in labs)
              and all(x["prompts"] == [] for x in rec))
        sent["batched"].clear()
        with r.instrument_subcalls(block=False, split=True) as recs2:
            out8 = LocalREPL._llm_query_batched(None, prompts)
            out9 = LocalREPL._llm_query_batched(None, [])
            out10 = LocalREPL._llm_query(None, "Classify this question: " + qs[4])
        check("no oracle: every prompt to the sub-model (20+20+10), empty batch passed on",
              [len(b) for b in sent["batched"]] == [20, 20, 10, 0] and out9 == [] and out10.startswith("SUB:")
              and all(o.startswith("SUB") for o in out8))
        check("no oracle: records have no oracle fields", not any("oracle" in x for x in recs2))
    finally:
        LocalREPL._llm_query, LocalREPL._llm_query_batched = o_single, o_batched
    check("wrappers restored", LocalREPL._llm_query is o_single and LocalREPL._llm_query_batched is o_batched)


def part_b(shard):
    import pyarrow.parquet as pq

    st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    cov = st.cov
    runs = cov.runs_of(["stepA"], "1", "lib")
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(shard, columns=["id", "dataset", "context_window_text",
                                                                          "context_window_text_with_labels"]).to_pylist()
            if x["dataset"] == "trec_coarse"}
    n = agree = single = disagree = 0
    for (task, seed), run in sorted(runs.items()):
        row = rows[task]
        T = r.OracleTable(row["context_window_text"], row["context_window_text_with_labels"])
        # strategy_analysis's own tables, built as in its main()
        qs = sorted({l.split(cov.MARKER, 1)[1].strip() for l in row["context_window_text"].splitlines() if cov.MARKER in l} - {""})
        qs = [q for q in qs if len(q) >= st.MIN_Q]
        idx = st.q_index(qs)
        traj = cov.traj_lines(run["traj"])
        for it in traj[1:]:
            for cb in it.get("code_blocks") or []:
                for c in (cb.get("result") or {}).get("rlm_calls") or []:
                    p = c.get("prompt")
                    text = cov.msg_text({"content": p}) if not isinstance(p, list) else "\n".join(cov.msg_text(x) for x in p)
                    hit = st.questions_in(text, qs, idx)
                    want = T.gold.get(qs[hit[0]]) if len(hit) == 1 else None
                    got, _ = T.answer(p)
                    n += 1
                    single += want is not None
                    if got == want:
                        agree += 1
                    else:
                        disagree += 1
    check("Step A sub-calls: runner oracle decision = strategy_analysis rule", disagree == 0 and n > 0,
          f"(runs {len(runs)}, completed sub-calls {n}, single-question with gold {single}, disagreements {disagree})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard16k")
    a = ap.parse_args()
    part_a()
    if a.shard16k:
        part_b(a.shard16k)
    print(f"{sum(RES)} passed, {len(RES) - sum(RES)} failed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
