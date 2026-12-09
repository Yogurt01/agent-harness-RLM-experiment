"""Feasibility check of the HA pipeline on the other OOLONG-synth datasets (2026-12-09; check only, no model call; not
committed with results unless ordered). Offline. Reads the local
shards only (all 10 OOLONG-synth datasets have their 16K rows in the 19 local shards). Prints aggregates only: dataset
identifiers, counts, word counts of label names (never the names), task / answer-type schema values; no context line,
question, label name or answer.
Per dataset at context_len 16384:
  rows (questions), windows; num_labels; windows whose header gives a label set by the HA rule (ha_label_set of the built ha-a runner)
  with that many labels; word count of each label name (sorted); label pairs where one normalised name is a substring of
  the other (parser 2's unique-match rule can then not separate them) and pairs with the same first word (the registered
  parse_label also accepts the first word); data lines per window by the HA marker (ha_lines) and by the labelled parse
  (subcall_repeat_analysis.parse_lines with labels), and windows where the two counts agree; gold labels outside the
  header set; task x answer type counts; scope_rule kinds; for counting kinds (compare_two, argmax, argmin, count_one),
  the tasks whose gold answer is reproduced by answer_of on the gold labels (as hb.task_kinds).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/dataset_feasibility.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --out outputs/dataset_feasibility.txt
"""
import argparse, glob, importlib.machinery, importlib.util, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
COUNTING = ("compare_two", "argmax", "argmin", "count_one")
LENGTH = 16384


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).split())


def label_pairs(labels):
    """(pairs where one normalised name is a substring of the other, pairs with the same first word)."""
    n = [norm(l) for l in labels]
    sub = same = 0
    for i in range(len(n)):
        for j in range(i + 1, len(n)):
            sub += n[i] in n[j] or n[j] in n[i]
            same += n[i].split()[:1] == n[j].split()[:1]
    return sub, same


def summary(xs):
    s = sorted(xs)
    return f"min {s[0]}, median {s[len(s) // 2]}, max {s[-1]}"


def run(a):
    import pyarrow.parquet as pq
    import tempfile
    hb0 = load("ha_build", os.path.join(HERE, "ha_build.py"))
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "ha_runner.py")
        open(p, "w").write(hb0.build_text("ha-a"))
        hab = load("ha_runner", p)  # version 32's built runner: ha_label_set, ha_lines
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    rows = []
    for p in sorted(glob.glob(a.shards)):
        rows += pq.read_table(p, filters=[("context_len", "=", LENGTH)]).to_pylist()
    by = {}
    for x in rows:
        by.setdefault(x["dataset"], []).append(x)
    out = [f"Dataset feasibility at {LENGTH} tokens (local shards; {len(by)} datasets; no model call)", ""]
    all_labels, questions = set(), set()
    for ds in sorted(by):
        R = by[ds]
        wins = {}
        for x in R:
            wins.setdefault(x["context_window_id"], (x["context_window_text"], x["context_window_text_with_labels"]))
        nl = Counter(x["num_labels"] for x in R)
        hdr_ok, line_eq, ha_n, out_of_set = 0, 0, [], 0
        labsets = set()
        for w, (t, tl) in wins.items():
            labs = hab.ha_label_set(t)
            if labs is not None and len(labs) in nl:
                hdr_ok += 1
                labsets.add(tuple(sorted(l.lower() for l in labs)))
            n_ha = len(hab.ha_lines(t))
            pl = sra.parse_lines(tl, True)
            ha_n.append(n_ha)
            line_eq += len(pl) == n_ha
            if labs:
                ls = {l.lower() for l in labs}
                out_of_set += sum(g.lower() not in ls for d, u, q, g in pl)
        src = "header"
        if len(labsets) == 1:
            L = sorted(labsets.pop())
        else:
            # fallback for the check only: the gold labels of the labelled lines (not available to HA at run time)
            src = "gold lines (header rule failed)"
            L = sorted({g.lower() for w, (t, tl) in wins.items() for d, u, q, g in sra.parse_lines(tl, True)})
            first = [t.split("\n", 1)[0] for t, tl in wins.values()]
            out.append(f"{ds} header probe (first line of each window): contains 'categories:' {sum('categories:' in f for f in first)}"
                       f" of {len(first)}; single-quoted strings {sorted(len(re.findall(chr(39) + '[^' + chr(39) + ']*' + chr(39), f)) for f in first)}; "
                       f"contains 'label' {sum('label' in f.lower() for f in first)}; digits naming the label count "
                       f"{sum(str(k) in f for f in first for k in nl)}")
        all_labels |= set(L)
        questions |= {x["question"] for x in R}
        sub, same = label_pairs(L)
        kinds, repro = Counter(), Counter()
        for x in R:
            ru = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
            kinds[ru["kind"]] += 1
            if ru["kind"] in COUNTING:
                gl = sra.parse_lines(x["context_window_text_with_labels"], True)
                g = sra.answer_of(ru, [(u, lb.lower()) for d, u, q, lb in gl if sra.in_scope(ru, d, u)])
                repro[ru["kind"]] += g is not None and g == sra.norm_answer(x["answer"])
        tt = Counter((x["task"].replace("TASK_TYPE.", ""), x["answer_type"].replace("ANSWER_TYPE.", "")) for x in R)
        out.append(f"## {ds}: {len(R)} questions, {len(wins)} windows; num_labels {dict(nl)}; header label set read in "
                   f"{hdr_ok} of {len(wins)} windows")
        out.append(f"{ds} label set from {src}: {len(L)} labels")
        out.append(f"{ds} label name word counts (sorted): {sorted(len(l.split()) for l in L)}; pairs: substring {sub}, same "
                   f"first word {same}")
        out.append(f"{ds} data lines per window (HA marker): {summary(ha_n)}; labelled parse = marker count in {line_eq} of "
                   f"{len(wins)} windows; gold labels outside the header set: {out_of_set}")
        out.append(f"{ds} task x answer type: " + "; ".join(f"{k[0]}/{k[1]} {v}" for k, v in sorted(tt.items())))
        out.append(f"{ds} scope_rule kinds: " + json.dumps(dict(sorted(kinds.items())))
                   + "; gold reproduced: " + json.dumps({k: f"{repro[k]} of {kinds[k]}" for k in COUNTING if kinds[k]}))
        out.append("")
    text = "\n".join(out)
    masked = text
    for ds in by:
        masked = re.sub(r"(?<![a-z0-9_])" + re.escape(ds) + r"(?![a-z0-9_])", "DATASET", masked)
    hits = sra.output_scan(masked, all_labels, questions)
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
    except Exception as e:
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
