"""Preparation of the noisy-oracle experiment (docs/gap1-go-stop-rules.md, "Noisy-oracle dose-response experiment";
PROPOSED 2026-11-02). Reads Step A (16K, depth 1) only; no noisy-oracle data exist. Prints and writes AGGREGATES ONLY:
label indices (positions in the sorted label set), counts and run ids; never label names, questions, prompts or replies.

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/noisy_prepare.py --stepa outputs/stepA/results.jsonl --shard16k <validation-00003-of-00009.parquet> [--write]
With --write: tools/noisy_confusion.json and tools/noisy_runs.json (refuses to overwrite either).

1. Label set: the distinct labels of the labelled context of every trec_coarse row of the shard, sorted; must equal the
   label set of the 40 option-H tasks (the runner rebuilds it the same way at run time and maps indices to labels).
2. Confusion pattern of the sub-model (rule fixed in this docstring before the counts were computed): every completed
   Step A single-question sub-call with a gold label (the runner's OracleTable, as in the oracle run) whose reply parses
   to a label (tools/strategy_analysis.parse_label) counts as (gold index, parsed index). The empirical pattern is
   ROBUST if, for EVERY gold label, the wrong parsed replies (parsed != gold) (i) number >= 30, (ii) come from >= 5
   different runs, and (iii) no single run contributes more than 50% of them. If robust, the wrong label for gold i is
   drawn with probability proportional to (count(i, j) + 1) over j != i (add-one smoothing, so every other label stays
   possible); otherwise, for every gold label, uniformly from the other labels. One decision for all rows.
3. Runs (cost-saving rule): the 51 Step A runs with >= 1 completed single-question sub-call with gold ("affected"), plus
   10 of the other 109 runs drawn with random.Random(20261102).sample from their sorted (task, seed) list ("determinism
   sample"). Run ids are the Step A ids; the runner adds the condition suffix.
"""
import argparse, importlib.util, json, os, random, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261102
N_SAMPLE = 10
MIN_WRONG, MIN_RUNS, MAX_RUN_SHARE = 30, 5, 0.5


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def label_set(labelled_texts):
    labs = set()
    for t in labelled_texts:
        for l in (t or "").splitlines():
            if "|| Instance:" in l and "|| Label:" in l:
                labs.add(l.rsplit("|| Label:", 1)[1].strip())
    return sorted(labs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stepa", required=True)
    ap.add_argument("--shard16k", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    import pyarrow.parquet as pq

    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    shard = [x for x in pq.read_table(a.shard16k, columns=["id", "dataset", "context_window_text",
                                                           "context_window_text_with_labels"]).to_pylist()
             if x["dataset"] == "trec_coarse"]
    rows = {f"oolong_{x['id']}": x for x in shard}
    labels = label_set(x["context_window_text_with_labels"] for x in shard)
    task_ids = [f"oolong_{i}" for i in r.TASK_SETS["h40"]]
    labels40 = label_set(rows[t]["context_window_text_with_labels"] for t in task_ids)
    assert labels == labels40, "label set of the shard differs from that of the 40 tasks"
    li = {lab: i for i, lab in enumerate(labels)}

    base = os.path.dirname(os.path.abspath(a.stepa))
    tables, runs, seen = {}, {}, set()
    pairs = Counter()                       # (gold idx, parsed idx) -> count
    wrong_by_run = defaultdict(Counter)     # gold idx -> run -> wrong count
    n_single = n_unparsable = 0
    no_traj = 0
    for line in open(a.stepa):
        d = json.loads(line)
        k = (str(d["task_id"]), str(d["seed"]))
        if str(d.get("depth")) != "1" or d.get("arm") != "lib" or k[1] not in ("1", "2", "3", "4") or k in seen:
            continue
        if d.get("status") in (None, "", "skipped_budget"):
            continue
        seen.add(k)
        if k[0] not in tables:
            x = rows[k[0]]
            tables[k[0]] = r.OracleTable(x["context_window_text"], x["context_window_text_with_labels"])
        tdir = os.path.join(base, "trajectories", d["run_id"])
        n, found = 0, False
        for fn in (os.listdir(tdir) if os.path.isdir(tdir) else []):
            for l in open(os.path.join(tdir, fn)):
                try:
                    it = json.loads(l)
                except json.JSONDecodeError:
                    continue
                if not isinstance(it, dict) or "iteration" not in it:
                    continue
                found = True
                for cb in it.get("code_blocks") or []:
                    for c in (cb.get("result") or {}).get("rlm_calls") or []:
                        gold, how = tables[k[0]].answer(c.get("prompt"))
                        if how != "oracle":
                            continue
                        n += 1
                        n_single += 1
                        reply = c.get("response") if isinstance(c.get("response"), str) else ""
                        p = st.parse_label(reply, labels)
                        if p is None:
                            n_unparsable += 1
                            continue
                        pairs[(li[gold], li[p])] += 1
                        if p != gold:
                            wrong_by_run[li[gold]][d["run_id"]] += 1
        if not found:
            no_traj += 1
            continue
        runs[k] = (d["run_id"], n)

    K = len(labels)
    rows_info, robust = [], True
    for i in range(K):
        w = wrong_by_run[i]
        tot = sum(w.values())
        share = max(w.values()) / tot if tot else None
        ok = tot >= MIN_WRONG and len(w) >= MIN_RUNS and share is not None and share <= MAX_RUN_SHARE
        robust &= ok
        n_i = sum(pairs[(i, j)] for j in range(K))
        rows_info.append({"gold_index": i, "parsed_replies": n_i, "correct_pct": round(100 * pairs[(i, i)] / n_i, 1) if n_i else None,
                          "wrong": tot, "wrong_runs": len(w), "max_run_share": round(share, 3) if share is not None else None,
                          "criteria_met": ok})
    if robust:
        weights = [[0 if j == i else pairs[(i, j)] + 1 for j in range(K)] for i in range(K)]
    else:
        weights = [[0 if j == i else 1 for j in range(K)] for i in range(K)]
    parsed = sum(pairs.values())
    correct = sum(pairs[(i, i)] for i in range(K))
    affected = sorted(k for k, (_, n) in runs.items() if n > 0)
    others = sorted(k for k, (_, n) in runs.items() if n == 0)
    sample = sorted(random.Random(SEED).sample(others, N_SAMPLE))
    report = {
        "label_set_size": K, "stepA_runs": len(runs), "runs_without_trajectory": no_traj,
        "single_question_subcalls_with_gold": n_single, "unparsable": n_unparsable, "parsed": parsed,
        "accuracy_pct_among_parsed": round(100 * correct / parsed, 1) if parsed else None,
        "rule": {"min_wrong": MIN_WRONG, "min_runs": MIN_RUNS, "max_run_share": MAX_RUN_SHARE},
        "per_gold_label": rows_info, "robust": robust,
        "wrong_label_distribution": "empirical (add-one smoothed)" if robust else "uniform over the other labels",
        "pair_counts": [[pairs[(i, j)] for j in range(K)] for i in range(K)],
        "weights": weights,
        "affected_runs": len(affected), "other_runs": len(others), "determinism_sample": len(sample),
        "affected_tasks": len({t for t, _ in affected}),
    }
    print(json.dumps(report, indent=1))
    if a.write:
        conf_p, runs_p = os.path.join(HERE, "noisy_confusion.json"), os.path.join(HERE, "noisy_runs.json")
        for p in (conf_p, runs_p):
            if os.path.exists(p):
                sys.exit(f"refusing to overwrite {os.path.basename(p)}")
        with open(conf_p, "w") as f:
            json.dump({"note": "noisy-oracle wrong-label weights by label index (sorted label set of the shard's "
                               "trec_coarse rows); written by tools/noisy_prepare.py from Step A; no label names",
                       **{k: report[k] for k in ("label_set_size", "single_question_subcalls_with_gold", "unparsable",
                                                 "parsed", "accuracy_pct_among_parsed", "rule", "per_gold_label",
                                                 "robust", "wrong_label_distribution", "pair_counts", "weights")}},
                      f, indent=1)
        with open(runs_p, "w") as f:
            json.dump({"note": "noisy-oracle runs (Step A run ids; the runner adds the condition suffix): the Step A "
                               "runs with >= 1 completed single-question sub-call with gold, and a determinism sample "
                               f"of {N_SAMPLE} of the other runs (random.Random({SEED}).sample of their sorted "
                               "(task, seed) list); written by tools/noisy_prepare.py",
                       "affected": [runs[k][0] for k in affected], "determinism_sample": [runs[k][0] for k in sample]},
                      f, indent=1)
        print("written:", os.path.basename(conf_p), os.path.basename(runs_p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
