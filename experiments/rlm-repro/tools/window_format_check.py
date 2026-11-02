"""Format check of candidate OOLONG-synth context windows for the runner (2026-11-03): COUNTS ONLY.

For every row of the given local shards (sha256 checked by the caller) at the given context lengths, per (split, dataset,
context length, window id): characters of the context, "|| Instance:" lines, labelled lines ("|| Label:" in
context_window_text_with_labels), distinct labels (a count, never the names), the num_labels column, the questions the
runner's OracleTable finds and how many of them have a gold label, and, per pair of windows of the same group, the shared
distinct instances (hashed in memory). Never prints or saves text, labels, questions or answers.

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/window_format_check.py --lengths 8192,16384,32768 <shard.parquet> ...
"""
import argparse, hashlib, importlib.util, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lengths", required=True)
    ap.add_argument("shards", nargs="+")
    a = ap.parse_args()
    import pyarrow.parquet as pq

    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    lengths = {int(x) for x in a.lengths.split(",")}
    win, inst = {}, {}
    for p in a.shards:
        split = os.path.basename(p).split("-")[0]
        t = pq.read_table(p, columns=["id", "dataset", "context_len", "context_window_id", "num_labels",
                                      "context_window_text", "context_window_text_with_labels"])
        for x in t.to_pylist():
            if int(x["context_len"]) not in lengths:
                continue
            k = (split, x["dataset"], int(x["context_len"]), int(x["context_window_id"]))
            if k in win:
                win[k]["tasks"] += 1
                continue
            text, lab = x["context_window_text"] or "", x["context_window_text_with_labels"] or ""
            labels, n_lab, hs, n_inst = set(), 0, set(), 0
            for ln in text.splitlines():
                if "|| Instance:" in ln:
                    n_inst += 1
                    hs.add(hashlib.sha256(ln.split("|| Instance:", 1)[1].strip().encode()).hexdigest())
            for ln in lab.splitlines():
                if "|| Instance:" in ln and "|| Label:" in ln:
                    n_lab += 1
                    labels.add(ln.rsplit("|| Label:", 1)[1].strip())
            T = r.OracleTable(text, lab)
            with_gold = sum(T.gold.get(q) is not None for q in T.questions) if hasattr(T, "gold") else None
            win[k] = {"split": split, "dataset": x["dataset"], "context_len": k[2], "window_id": k[3], "tasks": 1,
                      "context_chars": len(text), "instance_lines": n_inst, "distinct_instances": len(hs),
                      "labelled_lines": n_lab, "distinct_labels": len(labels), "num_labels_column": x["num_labels"],
                      "oracle_questions": len(T.questions), "oracle_questions_with_gold": with_gold}
            inst[k] = hs
    groups = defaultdict(list)
    for k in sorted(win):
        groups[k[:3]].append(k)
    pairs = [{"group": "/".join(map(str, g)), "windows": [k[3] for k in ks],
              "shared_distinct_instances": len(inst[ks[0]] & inst[ks[1]]) if len(ks) == 2 else None}
             for g, ks in sorted(groups.items())]
    print(json.dumps({"windows": [win[k] for k in sorted(win)], "within_group_overlap": pairs}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
