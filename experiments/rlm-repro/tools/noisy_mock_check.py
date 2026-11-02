"""Check of the noisy-oracle mock dry run (2026-11-02). Prints AGGREGATES ONLY (counts and pass/fail; no context lines,
questions, labels, prompts or replies).

The dry run: tools/mock_openai.py with MOCK_SCRIPT=oracle MOCK_ECHO=1 MOCK_LOG=<log>, and the bootstrap's own worker
commands for the two noisy-oracle phases (kernel/run_rlm.py worker_cmd(PHASES[i], ...)) with a local shard and
--task-range 0:3, plus a control run without --oracle / --oracle-q on the same Step A run ids. Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/noisy_mock_check.py --noisy073-out <dir> --noisy090-out <dir> --control-out <dir> \
        --mock-log <log> --shard16k <validation-00003-of-00009.parquet> --task-range 0:3
Checks:
 1. each phase executed exactly its listed run ids of those tasks (suffix _noisy073 / _noisy090), nothing else;
 2. per run: runner counts (subcalls_oracle, subcalls_oracle_wrong, subcalls_oracle_no_gold, subcalls_completed,
    attempted) equal the counts recomputed here with the runner's NoisyOracle; arm and oracle_q fields;
 3. replies (trajectory REPL locals): every answered prompt got the NoisyOracle label (gold or wrong), every other prompt
    the sub-model's echo, in input order; the mock root's own order check is True;
 4. across conditions: per (task, seed), the questions answered correctly at 0.73 are a subset of those at 0.90;
 5. the mock server received exactly the non-oracle sub-calls (both phases + control);
 6. control: no oracle fields, 51 of 51 sub-calls to the sub-model, arm "lib";
 7. leak check: outside trajectories/ each label name occurs as often in each noisy output as in the control output, and
    no context question occurs; nothing in the mock request log.
"""
import argparse, glob, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


omc = load("oracle_mock_check", os.path.join(HERE, "oracle_mock_check.py"))
r = omc.r
RES = []


def check(name, ok, info=""):
    RES.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f" {info}" if info else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--noisy073-out", required=True)
    ap.add_argument("--noisy090-out", required=True)
    ap.add_argument("--control-out", required=True)
    ap.add_argument("--mock-log", required=True)
    ap.add_argument("--shard16k", required=True)
    ap.add_argument("--task-range", default="0:3")
    a = ap.parse_args()
    import pyarrow.parquet as pq

    shard = {f"oolong_{x['id']}": x for x in pq.read_table(a.shard16k, columns=["id", "dataset", "context_window_text",
                                                                               "context_window_text_with_labels"]).to_pylist()}
    labels_all = r.oracle_label_set(a.shard16k)
    lo, hi = (int(x) for x in a.task_range.split(":"))
    tasks = {f"oolong_{i}" for i in r.TASK_SETS["h40"][lo:hi]}
    listed = [x for x in r.NOISY_RUNS_SAMPLE + r.NOISY_RUNS_AFFECTED if x.split("_d1_")[0] in tasks]
    C = omc.rows_of(a.control_out)
    questions, correct_sets, exp_sub = set(), {}, 0
    tot = {"runs": 0, "answered": 0, "wrong": 0, "replies": 0, "replies_ok": 0}
    bad_counts = bad_root = 0
    ids_ok = True
    for out, q, suf in ((a.noisy073_out, 0.73, "_noisy073"), (a.noisy090_out, 0.90, "_noisy090")):
        O = omc.rows_of(out)
        ids_ok &= sorted(x["run_id"] for x in O) == sorted(x + suf for x in listed)
        for row in O:
            s = shard[row["task_id"]]
            T = r.OracleTable(s["context_window_text"], s["context_window_text_with_labels"])
            questions |= set(T.questions)
            N = r.NoisyOracle(T, row["task_id"], row["seed"], q, labels_all, r.NOISY_CONFUSION)
            single, mixed, other = omc.mock_prompts(s["context_window_text"])
            ans = [N.answer(p) for p in single + mixed + [other]]
            n_ans = sum(h in ("oracle", "oracle_wrong") for _, h in ans)
            n_wr = sum(h == "oracle_wrong" for _, h in ans)
            n_ng = sum(h == "no_gold" for _, h in ans)
            tot["runs"] += 1; tot["answered"] += n_ans; tot["wrong"] += n_wr
            exp_sub += 51 - n_ans
            ok = (row["arm"] == suf[1:] and row["run_id"].endswith(suf) and row.get("oracle_q") == q and row["status"] == "ok"
                  and row.get("subcalls_attempted") == 51 and row.get("subcalls_oracle") == n_ans
                  and row.get("subcalls_oracle_wrong") == n_wr and row.get("subcalls_oracle_no_gold") == n_ng
                  and row.get("subcalls_completed") == 51 - n_ans and row.get("subcalls_failed") == 0)
            bad_counts += not ok
            traj = [json.loads(l) for f in glob.glob(os.path.join(out, "trajectories", row["run_id"], "*.jsonl")) for l in open(f)]
            res = traj[1]["code_blocks"][0]["result"]
            got = omc.local(res["locals"]["single"]) + omc.local(res["locals"]["out"])
            for p, (lab, h), g in zip(single + mixed, ans, got):
                tot["replies"] += 1
                tot["replies_ok"] += g == (lab if h in ("oracle", "oracle_wrong") else "sub-answer:" + p)
            correct_sets[(row["task_id"], row["seed"], q)] = {i for i, (lab, h) in enumerate(ans) if h == "oracle"}
            line = [l for l in res["stdout"].splitlines() if l.startswith("ORACLETURN")]
            parts = line[0].split() if line else []
            bad_root += not (bool(parts) and parts[parts.index("order_ok") + 1] == "True"
                             and parts[parts.index("other_from_sub_model") + 1] == "True")
    check("1. each phase executed exactly its listed run ids of these tasks", ids_ok, f"({len(listed)} per phase)")
    check("2. per-run counts = recomputed with NoisyOracle (arm, suffix, oracle_q)", bad_counts == 0 and tot["runs"] == 2 * len(listed),
          f"(runs {tot['runs']}; answered {tot['answered']} of {51 * tot['runs']}, wrong {tot['wrong']})")
    check("3. replies: NoisyOracle label for answered prompts, echo otherwise, input order kept; mock root check True",
          tot["replies_ok"] == tot["replies"] and bad_root == 0, f"({tot['replies_ok']} of {tot['replies']})")
    nest = [correct_sets[(t, s, 0.73)] <= correct_sets[(t, s, 0.90)] for (t, s, q) in correct_sets if q == 0.73]
    check("4. correct at 0.73 subset of correct at 0.90 (same task and seed)", all(nest) and len(nest) == len(listed))
    req = [json.loads(l) for l in open(a.mock_log)]
    n_sub = sum(x["kind"] == "sub" for x in req)
    check("5. mock server received only non-oracle sub-calls", n_sub == exp_sub + 51 * len(C),
          f"({n_sub} = {exp_sub} noisy + {51 * len(C)} control)")
    okc = (sorted(x["run_id"] for x in C) == sorted(listed) and
           all(x["arm"] == "lib" and "subcalls_oracle" not in x and "oracle_q" not in x and x.get("subcalls_completed") == 51 for x in C))
    check("6. control: listed Step A ids, no oracle fields, 51 of 51 to the sub-model, arm lib", okc)

    def counts(files):
        txt = "".join(open(f, errors="replace").read() for f in files)
        return {lab: txt.count(lab) for lab in labels_all}, sum(q in txt for q in questions)
    lc, qc = counts(omc.flat_files(a.control_out))
    for name, out in (("noisy073", a.noisy073_out), ("noisy090", a.noisy090_out)):
        ln, qn = counts(omc.flat_files(out))
        check(f"7. {name}: label names outside trajectories = control; no context question", ln == lc and qn == 0 and qc == 0,
              f"(label-name occurrences {sum(ln.values())} vs {sum(lc.values())}, from the mock's fixed final answer)")
    lm, qm = counts([a.mock_log])
    check("7. mock request log: no label name, no question", sum(lm.values()) == 0 and qm == 0)
    print(f"{sum(RES)} passed, {len(RES) - sum(RES)} failed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
