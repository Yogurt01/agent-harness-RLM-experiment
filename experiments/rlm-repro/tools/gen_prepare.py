"""Generalization G, 16K (registered 2026-12-10; docs/gap1-go-stop-rules.md, "Generalization G: HA against d1 on agnews,
yahoo and spam (16K)"): fixed inputs. Offline, no model call, no network. Prints counts only.

Rows: the 16K rows of agnews (test), yahoo (test) and spam (validation) from their shards (tools/dataset_config.shards;
size and LFS sha256 checked against tools/oolong_inventory.json).
Label set per dataset: tools/dataset_config.metadata_label_set over the dataset's 16K rows (sorted; codes = index in the
sorted lower-case set).
Tasks (one fixed rule for both arms): scope_rule (tools/subcall_repeat_analysis.py) on question, task and answer type;
kept iff the counting rule (answer_of) on the gold labels of the labelled window reproduces the gold answer.
  comparison  compare_two, argmax, argmin (expected 19, 44, 16 = 79);
  count_one   (expected 12, 5, 12 = 29; HA only, descriptive).
  Run order: round robin over agnews, yahoo, spam (ids sorted inside a dataset); comparison tasks first, then count_one.
  Primary set (amended 2026-12-10, before any run): the comparison tasks whose scope (scope_rule) is all lines or users;
  HA's plan has no date scope, so the comparison tasks scoped by month or date range go to the intention-to-treat set
  only (record keys primary_comparison and date_scoped_comparison).
Label list in d1's context: a dataset "has the list" iff the header rule of the HA runners (ha_label_set, copied from
the built ha-a runner) reads, in EVERY window of the dataset, exactly its metadata label set (case ignored). For each
dataset without it, LIST_LINE(dataset) = "The label of each instance is one of <n> categories: '<l1>', ..., '<ln>'."
(metadata order; the form the header rule reads; checked) is appended to d1's instruction (tools/gen_build.py, edit N2).
The planner gets the same LIST_LINE for every dataset (edit N3), unless its user message already holds it.
Labelling (session 1): units = distinct (window, instance) per dataset (tools/fc_prepare.window_units), every data line
mapped to its unit; 4 batchings W0-W3 per dataset (tools/vt_prepare.batchings: W0 the sha256 order with the R1 salt,
W1-W3 the robustness partitions, seeds 1-3); R1-keyed prompt (template of the replay input, sha256 checked) with the
dataset's label list, k = 10, sampling seed 1001, the replay's sampling. Arms "<dataset>_W<j>", order agnews, yahoo,
spam, W0..W3.
Outputs: --kinput (compact kernel input; dataset text and label names; git-ignored), --spec (request list;
git-ignored) and --record (tools/gen_units.json: ids, counts, window sha256, unit ids per line, flags and sha256; no
text, no label names, no gold).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/gen_prepare.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --kinput kernel_labelcheck/gl_kinput.json --spec kernel_labelcheck/gl_spec.json --record tools/gen_units.json
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DATASETS = ("agnews", "yahoo", "spam")
LENGTH = 16384
COMPARISON = ("compare_two", "argmax", "argmin")
EXPECT = {"comparison": {"agnews": 19, "yahoo": 44, "spam": 16}, "count_one": {"agnews": 12, "yahoo": 5, "spam": 12}}
SEEDS = [1001]
FORMAT = "gl-1"
FC_KINPUT = os.path.join(ROOT, "kernel_labelcheck", "fc_kinput.json")
WREP_YAHOO = [514050015, 514050018, 514050019, 514050027, 514050028, 514050038, 514050039, 514050048, 514050049,
              514050052]  # d1 ran these in the window replication (version 15); sensitivity analysis drops them


class Fail(Exception):
    pass


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: tools/test_gen.py)
def list_line(labels):
    if any("'" in l for l in labels):
        raise Fail("a label name with a quote")
    return f"The label of each instance is one of {len(labels)} categories: " + ", ".join(f"'{l}'" for l in labels) + "."


def round_robin(lists):
    out, i = [], 0
    while any(i < len(x) for x in lists):
        out += [x[i] for x in lists if i < len(x)]
        i += 1
    return out


def unit_id(window, item):
    return sha(f"{window}\x1f{item}")[:20]


def requests(kin, r1_prompt):
    """The request list from the compact kernel input (the kernel's build_spec does the same)."""
    tj = {"r1_template": kin["template"]}
    req = []
    for arm in kin["arms_order"]:
        ds = arm.rsplit("_", 1)[0]
        for j, s in enumerate(kin["seeds"], 1):
            for b, idx in enumerate(kin["arms"][arm]):
                req.append({"model": "4b", "arm": arm, "batch": b, "units": [kin["units"][i] for i in idx], "rep": j,
                            "seed": s, "prompt": r1_prompt(tj, kin["labels"][ds], [kin["texts"][i] for i in idx]),
                            "key": f"{arm}|b{b:03d}|{j}"})
    return {"format": kin["format"], "sampling": kin["sampling"], "k_batch": kin["k_batch"], "requests": req}


def spec_bytes(spec):
    return json.dumps(spec, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def line_codes(line_units, unit_label, labels):
    """Codes of one window: index of the unit's label in the sorted lower-case set, "u" for no label."""
    canon = sorted(l.lower() for l in labels)
    return "".join("u" if unit_label.get(u) is None else str(canon.index(unit_label[u].lower())) for u in line_units)


# ---------------------------------------------------------------- real data
def read_rows(pattern):
    import pyarrow.parquet as pq
    dc = load("dataset_config", os.path.join(HERE, "dataset_config.py"))
    inv = json.load(open(os.path.join(HERE, "oolong_inventory.json")))
    local = {"data/" + os.path.basename(p): p for p in glob.glob(pattern)}
    rows, shards = {}, {}
    cols = ["id", "dataset", "num_labels", "context_len", "context_window_id", "context_window_text",
            "context_window_text_with_labels", "question", "task", "answer_type", "answer"]
    for ds in DATASETS:
        shards[ds] = dc.shards(ds, LENGTH)
        R = []
        for rel, ref in shards[ds]:
            if rel not in local:
                raise Fail(f"shard missing: {rel}")
            b = open(local[rel], "rb").read()
            if sha(b) != ref or len(b) != inv["shards"][rel]["size"]:
                raise Fail(f"shard sha256 or size differs: {rel}")
            R += [r for r in pq.read_table(local[rel], columns=cols).to_pylist()
                  if r["dataset"] == ds and int(r["context_len"]) == LENGTH]
        rows[ds] = R
    return rows, shards, dc


def header_rule():
    """ha_label_set of the built ha-a runner (tools/ha_build.py, pinned there)."""
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
    with tempfile.TemporaryDirectory() as tmp:
        return hgb.load_text(hab.build_text("ha-a"), tmp, "ha_a_runner").ha_label_set


def build_inputs(pattern):
    rows, shards, dc = read_rows(pattern)
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    fcp = load("fc_prepare", os.path.join(HERE, "fc_prepare.py"))
    sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
    rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
    vtp = load("vt_prepare", os.path.join(HERE, "vt_prepare.py"))
    hdr = header_rule()
    raw = open(FC_KINPUT, "rb").read()
    if sha(raw) != json.load(open(os.path.join(HERE, "fc_units.json")))["kinput_sha256"]:
        raise Fail("fc_kinput.json differs from the registered replay input")
    fc = json.loads(raw)
    labels, tasks, has_list, lines, windows, units_all, arms = {}, {}, {}, {}, {}, {}, {}
    win_sha, list_lines, scopes = {}, {}, {}
    for ds in DATASETS:
        R = rows[ds]
        L = dc.metadata_label_set(R, ds)
        labels[ds] = L
        low = [l.lower() for l in L]
        kinds = {"comparison": [], "count_one": []}
        scope = {}
        for r in R:
            ru = sra.scope_rule(r["question"], r["task"], r["answer_type"], low)
            if ru["kind"] not in COMPARISON + ("count_one",):
                continue
            pl = sra.parse_lines(r["context_window_text_with_labels"], True)
            g = sra.answer_of(ru, [(u, lb.lower()) for d, u, q, lb in pl if sra.in_scope(ru, d, u)])
            if g is not None and g == sra.norm_answer(r["answer"]):
                scope[int(r["id"])] = ru["scope"][0]
                kinds["comparison" if ru["kind"] in COMPARISON else "count_one"].append(int(r["id"]))
        tasks[ds] = {k: sorted(v) for k, v in kinds.items()}
        scopes[ds] = scope
        for k in kinds:
            if len(tasks[ds][k]) != EXPECT[k][ds]:
                raise Fail(f"{ds} {k}: {len(tasks[ds][k])} tasks, expected {EXPECT[k][ds]}")
        wins = {}
        for r in R:
            wins.setdefault(r["context_window_id"], r)
        windows[ds] = {w: r["context_window_text_with_labels"] for w, r in wins.items()}
        for r in wins.values():
            dc.check_single_line(r["context_window_text"], r["context_window_text_with_labels"])
        got = [hdr(r["context_window_text"]) for r in wins.values()]
        has_list[ds] = all(x is not None and sorted(l.lower() for l in x) == sorted(low) for x in got)
        ll = list_line(L)
        if hdr(ll) != L:
            raise Fail(f"{ds}: the list line is not read back by the header rule")
        list_lines[ds] = ll
        units, ln = fcp.window_units(windows[ds], sra.parse_lines, unit_id)
        fcp.check_lines(units, ln)
        for w, r in wins.items():
            if sum("|| Instance:" in l for l in r["context_window_text"].splitlines()) != len(ln[w]):
                raise Fail(f"{ds}: data lines of the unlabelled text differ from the labelled parse")
            win_sha[sha(r["context_window_text"])] = (ds, w)
        lines[ds] = ln
        units_all[ds] = units
        ways = vtp.batchings(sorted(units), sfp, rkp)
        for W in ("W0", "W1", "W2", "W3"):
            arms[f"{ds}_{W}"] = ways[W]
    ids = [u for ds in DATASETS for u in sorted(units_all[ds])]
    if len(set(ids)) != len(ids):
        raise Fail("a unit id in two datasets")
    pos = {u: i for i, u in enumerate(ids)}
    text = {u: v[1] for ds in DATASETS for u, v in units_all[ds].items()}
    order = [f"{ds}_{W}" for ds in DATASETS for W in ("W0", "W1", "W2", "W3")]
    kin = {"format": FORMAT, "sampling": fc["sampling"], "k_batch": sfp.K_BATCH, "seeds": SEEDS, "labels": labels,
           "template": fc["template"], "units": ids, "texts": [text[u] for u in ids], "arms_order": order,
           "arms": {a: [[pos[u] for u in b] for b in arms[a]] for a in order}}
    spec = requests(kin, sfp.r1_prompt)
    cmp_order = round_robin([tasks[ds]["comparison"] for ds in DATASETS])
    c1_order = round_robin([tasks[ds]["count_one"] for ds in DATASETS])
    rec = {"note": "Generalization G inputs (2026-12-10). Ids, counts, window sha256 and unit ids per data line; no text, "
                   "no label names, no gold.",
           "length": LENGTH, "datasets": list(DATASETS),
           "shards": {ds: [list(x) for x in shards[ds]] for ds in DATASETS},
           "label_counts": {ds: len(labels[ds]) for ds in DATASETS},
           "tasks": tasks, "comparison_order": cmp_order, "count_one_order": c1_order,
           "wrep_yahoo_d1_seen": WREP_YAHOO,
           "primary_comparison": {ds: [i for i in tasks[ds]["comparison"] if scopes[ds][i] in ("all", "users")]
                                  for ds in DATASETS},
           "date_scoped_comparison": {ds: [i for i in tasks[ds]["comparison"] if scopes[ds][i] in ("month", "range")]
                                      for ds in DATASETS},
           "list_in_context": has_list, "list_line_added_to_d1": [ds for ds in DATASETS if not has_list[ds]],
           "list_line_sha256": {ds: sha(list_lines[ds]) for ds in DATASETS},
           "windows": {s: {"dataset": ds, "window": w, "line_units": lines[ds][w]} for s, (ds, w) in sorted(win_sha.items())},
           "units": {ds: len(units_all[ds]) for ds in DATASETS},
           "lines": {ds: sum(len(v) for v in lines[ds].values()) for ds in DATASETS},
           "batches": {a: len(arms[a]) for a in order}, "seeds": SEEDS, "requests": len(spec["requests"])}
    rec["wrep_yahoo_in_comparison"] = sorted(set(WREP_YAHOO) & set(tasks["yahoo"]["comparison"]))
    rec["wrep_yahoo_in_count_one"] = sorted(set(WREP_YAHOO) & set(tasks["yahoo"]["count_one"]))
    return kin, spec, rec, labels, list_lines


def window_labels_by_sha(pattern):
    """{window sha256: metadata label set} for the G windows (for the runner build; label names: never written to the
    repository)."""
    rows, _, dc = read_rows(pattern)
    out = {}
    for ds in DATASETS:
        out.update(dc.window_labels(rows[ds], ds))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--kinput", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--record", required=True)
    a = ap.parse_args(argv)
    for p in (a.kinput, a.spec):
        if os.path.exists(p):
            print(f"FAIL: {p} exists (refusing to overwrite)", file=sys.stderr)
            return 2
    try:
        kin, spec, rec, _, _ = build_inputs(a.shards)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    kb = json.dumps(kin, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
    sb = spec_bytes(spec)
    open(a.kinput, "wb").write(kb)
    open(a.spec, "wb").write(sb)
    rec.update(kinput_sha256=sha(kb), spec_sha256=sha(sb))
    with open(a.record, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"tasks comparison {[len(rec['tasks'][d]['comparison']) for d in DATASETS]} count_one "
          f"{[len(rec['tasks'][d]['count_one']) for d in DATASETS]}; list in context {rec['list_in_context']}; list line "
          f"added to d1 for {rec['list_line_added_to_d1']}; window-replication yahoo tasks among comparison "
          f"{len(rec['wrep_yahoo_in_comparison'])}, count_one {len(rec['wrep_yahoo_in_count_one'])}; units {rec['units']}; lines {rec['lines']}; requests "
          f"{rec['requests']}; kinput {len(kb)} bytes sha256 {sha(kb)}; spec sha256 {sha(sb)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
