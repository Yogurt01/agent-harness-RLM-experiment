"""Check of the oracle sub-call mock dry run (2026-11-02). Prints AGGREGATES ONLY (counts and pass/fail; no context
lines, questions, labels, prompts or replies).

The dry run: tools/mock_openai.py with MOCK_SCRIPT=oracle MOCK_ECHO=1 MOCK_LOG=<log>, and the bootstrap's own worker
command for the oracle phase (kernel/run_rlm.py worker_cmd(PHASES[0], ...)) with a local shard and --task-range 0:2, once
as is (oracle output) and once without --oracle (control output). Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/oracle_mock_check.py --oracle-out <dir> --control-out <dir> --mock-log <log> \
        --shard16k <validation-00003-of-00009.parquet>
Checks:
 1. per run: the mock root's 51 sub-calls (5 llm_query with one question, 45 batched prompts with one or two context
    lines, 1 llm_query without a question): runner counts (subcalls_oracle, subcalls_completed, attempted) equal the counts
    recomputed here with the runner's OracleTable; arm "oracle", run id suffix "_oracle";
 2. replies (trajectory REPL locals): every oracle-answered prompt got its line's gold label, every other prompt the
    sub-model's (echo) reply, in the input order; the mock root's own order check is True;
 3. the mock server received exactly the non-oracle sub-calls (oracle run + control run);
 4. control: no oracle fields, all 51 sub-calls completed by the sub-model, arm "lib";
 5. leak check: in every output file outside trajectories/ (results.jsonl, worker.log, data_versions.json, ...) and in
    the mock request log, each label name occurs as often in the oracle run as in the control run, and no context
    question occurs; trajectories (git-ignored, never committed) are expected to hold the oracle replies in the REPL
    locals and are only counted.
"""
import argparse, ast, glob, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
RES = []


def check(name, ok, info=""):
    RES.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f" {info}" if info else ""))


def mock_prompts(ctx):
    """The prompts of MOCK_SCRIPT=oracle, rebuilt from the context (same code as the mock root's REPL block)."""
    lines = [l for l in ctx.splitlines() if "|| Instance:" in l]
    single = ["Classify this question into one category. Question: " + lines[i].split("|| Instance:", 1)[1].strip() for i in range(5)]
    mixed = [("Classify these two lines:\n" + lines[i] + "\n" + lines[i + 100]) if i % 3 == 0 else ("Classify this line: " + lines[i])
             for i in range(5, 50)]
    return single, mixed, "Summarize: no context question in this prompt"


def rows_of(out):
    return [json.loads(l) for l in open(os.path.join(out, "results.jsonl"))]


def local(v):
    return v if not isinstance(v, str) else ast.literal_eval(v)


def flat_files(out):
    return [f for f in glob.glob(os.path.join(out, "**", "*"), recursive=True)
            if os.path.isfile(f) and os.sep + "trajectories" + os.sep not in f]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oracle-out", required=True)
    ap.add_argument("--control-out", required=True)
    ap.add_argument("--mock-log", required=True)
    ap.add_argument("--shard16k", required=True)
    a = ap.parse_args()
    import pyarrow.parquet as pq

    shard = {f"oolong_{x['id']}": x for x in pq.read_table(a.shard16k, columns=["id", "dataset", "context_window_text",
                                                                               "context_window_text_with_labels"]).to_pylist()}
    O, C = rows_of(a.oracle_out), rows_of(a.control_out)
    labels, questions = set(), set()
    exp_sub_oracle = bad1 = bad2 = 0
    tot = {"oracle": 0, "sub": 0, "no_gold": 0, "runs": 0, "replies_ok": 0, "replies": 0, "traj_label_values": 0}
    for row in O:
        s = shard[row["task_id"]]
        T = r.OracleTable(s["context_window_text"], s["context_window_text_with_labels"])
        labels |= {v for v in T.gold.values() if v}
        questions |= set(T.questions)
        single, mixed, other = mock_prompts(s["context_window_text"])
        ans = [T.answer(p) for p in single + mixed + [other]]
        n_or = sum(h == "oracle" for _, h in ans)
        n_ng = sum(h == "no_gold" for _, h in ans)
        tot["runs"] += 1; tot["oracle"] += n_or; tot["sub"] += 51 - n_or; tot["no_gold"] += n_ng
        exp_sub_oracle += 51 - n_or
        ok1 = (row["arm"] == "oracle" and row["run_id"].endswith("_oracle") and row["status"] == "ok"
               and row.get("subcalls_attempted") == 51 and row.get("subcalls_oracle") == n_or
               and row.get("subcalls_oracle_no_gold") == n_ng and row.get("subcalls_completed") == 51 - n_or
               and row.get("subcalls_failed") == 0)
        bad1 += not ok1
        if not ok1:
            print("FAIL counts", row["run_id"][-14:])
        traj = [json.loads(l) for f in glob.glob(os.path.join(a.oracle_out, "trajectories", row["run_id"], "*.jsonl")) for l in open(f)]
        res = traj[1]["code_blocks"][0]["result"]
        got_single, got_out = local(res["locals"]["single"]), local(res["locals"]["out"])
        for p, (lab, h), g in zip(single + mixed, ans, got_single + got_out):
            tot["replies"] += 1
            want = lab if h == "oracle" else "sub-answer:" + p
            tot["replies_ok"] += g == want
            tot["traj_label_values"] += h == "oracle"
        line = [l for l in res["stdout"].splitlines() if l.startswith("ORACLETURN")]
        parts = line[0].split() if line else []
        ok2 = bool(parts) and parts[parts.index("sub_model_replies") + 1] == str(50 - sum(h == "oracle" for _, h in ans[:50])) \
            and parts[parts.index("order_ok") + 1] == "True" and parts[parts.index("other_from_sub_model") + 1] == "True"
        bad2 += not ok2
        if not ok2:
            print("FAIL mock root check", row["run_id"][-14:])
    check("1. per-run counts = recomputed (8 runs, arm oracle, suffix _oracle)", bad1 == 0 and tot["runs"] == 8,
          f"(sub-calls per run 51; oracle-answered {tot['oracle']} of {51 * tot['runs']}, to the sub-model {tot['sub']}, "
          f"one question without gold {tot['no_gold']})")
    check("2. replies: gold label for oracle prompts, sub-model echo otherwise, input order kept; mock root check True",
          tot["replies_ok"] == tot["replies"] and bad2 == 0, f"({tot['replies_ok']} of {tot['replies']})")
    req = [json.loads(l) for l in open(a.mock_log)]
    n_sub = sum(x["kind"] == "sub" for x in req)
    check("3. mock server received only non-oracle sub-calls", n_sub == exp_sub_oracle + 51 * len(C),
          f"({n_sub} sub-call requests = {exp_sub_oracle} oracle run + {51 * len(C)} control)")
    okc = all(x["arm"] == "lib" and not x["run_id"].endswith("_oracle") and "subcalls_oracle" not in x
              and x.get("subcalls_completed") == 51 for x in C)
    check("4. control: no oracle fields, 51 of 51 to the sub-model, arm lib", okc and len(C) == 8)
    # 5. leak check
    def counts(files):
        txt = "".join(open(f, errors="replace").read() for f in files)
        return {lab: txt.count(lab) for lab in sorted(labels)}, sum(q in txt for q in questions)
    lo, qo = counts(flat_files(a.oracle_out))
    lc, qc = counts(flat_files(a.control_out))
    check("5a. label names outside trajectories: oracle run = control run", lo == lc,
          f"(files {len(flat_files(a.oracle_out))} vs {len(flat_files(a.control_out))}; "
          f"total label-name occurrences {sum(lo.values())} vs {sum(lc.values())}, from the mock's fixed final answer)")
    check("5b. no context question outside trajectories", qo == 0 and qc == 0, f"({qo}, {qc})")
    lm, qm = counts([a.mock_log])
    check("5c. mock request log: no label name, no question", sum(lm.values()) == 0 and qm == 0)
    print(f"info: oracle replies held in the oracle run's trajectory locals (git-ignored, expected): {tot['traj_label_values']}")
    print(f"{sum(RES)} passed, {len(RES) - sum(RES)} failed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
