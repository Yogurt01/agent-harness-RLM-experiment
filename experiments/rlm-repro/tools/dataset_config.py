"""Per-dataset configuration of the planner + harness executor (HA) and d1 pipeline (2026-12-10; offline, no model call).

Why: the HA runner of versions 32 / 33 reads the label set from the window's first line ("N categories: '...'"), a header
form that only trec_coarse, yahoo and agnews have (results/dataset-feasibility.md). This module gives the label set from
the dataset's metadata instead, and holds the constants that the trec_coarse experiments fixed in their tools.

Label set from metadata. The OOLONG-synth shards carry the label metadata `num_labels` per row but no label-name column.
The label set of a dataset is therefore its label vocabulary: the distinct labels of the labelled context of every row
of that dataset and context length in the given shards (the rule of the runner's `oracle_label_set`, used since the
window replication of 2026-11-03), checked against `num_labels` of every row and against this file's label count. It is
the same for every window and task of the dataset; no line-level label reaches HA. It exists only in memory and in a
built runner (never committed: label names are dataset content).

Parser: the registered one (`tools/sf_analysis.parse_r1` + `tools/strategy_analysis.parse_label`; whole-word matching,
so a label that is a substring of another inside a word is not matched). Parser 2 is not used.

Not supported: imdb. Its items span several lines, so the item marker count and the labelled parse differ (1 of 2
windows at 16K), and line labels cannot be aligned with items without a new item splitter.

The trec_coarse constants below are copies of values fixed in registered tools; tools/test_hg.py checks that they equal
those tools' values. The registered tools themselves are not changed (their sha256 are pinned by registrations).
No label name, question or context text appears in this file.
"""
import hashlib, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = "|| Instance:"
LABEL_MARK = "|| Label:"
MAX_LABELS = 10  # one-digit codes (0-9) in HA_CODES / HA_SET_CODES

DATASETS = {
    # instruction: the runner's question_instruction ("question" = the upstream trec_coarse text, "instance" = the
    # dataset-neutral counterpart of 2026-11-03); header: whether ha_label_set's header rule reads the label set (16K).
    "trec_coarse": {"split": "validation", "num_labels": 6, "instruction": "question", "header": True, "supported": True},
    "agnews": {"split": "test", "num_labels": 4, "instruction": "instance", "header": True, "supported": True},
    "app_reviews": {"split": "test", "num_labels": 2, "instruction": "instance", "header": False, "supported": True},
    "formality": {"split": "test", "num_labels": 2, "instruction": "instance", "header": False, "supported": True},
    "imdb": {"split": "test", "num_labels": 2, "instruction": "instance", "header": False, "supported": False,
             "reason": "items span several lines: the item marker count and the labelled parse differ (1 of 2 windows at "
                       "16K), so line labels cannot be aligned with items without a new item splitter"},
    "metaphors": {"split": "test", "num_labels": 2, "instruction": "instance", "header": False, "supported": True},
    "multinli": {"split": "test", "num_labels": 3, "instruction": "instance", "header": False, "supported": True},
    "negation": {"split": "test", "num_labels": 2, "instruction": "instance", "header": False, "supported": True},
    "spam": {"split": "validation", "num_labels": 2, "instruction": "instance", "header": False, "supported": True},
    "yahoo": {"split": "test", "num_labels": 10, "instruction": "instance", "header": True, "supported": True},
}

# Constants of the trec_coarse experiments (copies; checked against the registered tools by tools/test_hg.py).
TREC = {
    "shard": {16384: "data/validation-00003-of-00009.parquet", 131072: "data/validation-00007-of-00009.parquet"},
    "ha_tasks_16k": 36,            # tools/ha_build.HA_TASKS (version 32)
    "ha_runs_16k": 144,            # version 32
    "ha_runs_131k": 156,           # version 33 (tools/ha131_build.HA131_TASKS x 4 seeds)
    "comparison_tasks": {16384: 24, 131072: 25},
    "v32_comparison_fc": (72, 96),   # results/planner-harness-executor.md (primary test, HA fully correct)
    "k131_cells_old": (1276, 2000),  # tools/parser2_k131.py reproduction (registered)
    "s1_cells_old": (1396, 1920),    # results/label-error-structure.md self-check
}


class Unsupported(Exception):
    pass


class Fail(Exception):
    pass


def config(dataset: str) -> dict:
    """The dataset's configuration; Unsupported for imdb or an unknown dataset."""
    if dataset not in DATASETS:
        raise Unsupported(f"unknown dataset {dataset!r}")
    c = DATASETS[dataset]
    if not c["supported"]:
        raise Unsupported(f"{dataset}: {c['reason']}")
    return c


def shards(dataset: str, length: int, inventory_path: str = os.path.join(HERE, "oolong_inventory.json")) -> list:
    """[(shard path, LFS sha256)] of (split, dataset, length) from tools/oolong_inventory.json (HF tree at the pinned
    revision)."""
    c = config(dataset)
    inv = json.load(open(inventory_path))
    g = [x for x in inv["groups"] if (x["split"], x["dataset"], x["context_len"]) == (c["split"], dataset, length)]
    if len(g) != 1:
        raise Fail(f"{dataset} {length}: {len(g)} inventory groups")
    return [(s["path"], s["lfs_sha256"]) for s in g[0]["shards"]]


def labelled_labels(text_with_labels: str) -> list:
    """Labels of the labelled data lines, in order (the rule of the runner's oracle_label_set)."""
    return [l.rsplit(LABEL_MARK, 1)[1].strip() for l in (text_with_labels or "").splitlines()
            if MARK in l and LABEL_MARK in l]


def metadata_label_set(rows: list, dataset: str) -> list:
    """Sorted label vocabulary of `dataset` over all given rows of that dataset (dicts with dataset, num_labels,
    context_window_text_with_labels); checked against num_labels of every row and DATASETS. Raises Fail or Unsupported."""
    c = config(dataset)
    own = [r for r in rows if r["dataset"] == dataset]
    if not own:
        raise Fail(f"{dataset}: no rows")
    labs = set()
    for r in own:
        labs.update(labelled_labels(r["context_window_text_with_labels"]))
    out = sorted(labs)
    if any(not l.strip() for l in out):
        raise Fail(f"{dataset}: an empty label name")
    if len({l.lower() for l in out}) != len(out):
        raise Fail(f"{dataset}: label names differ only in case")
    if {r["num_labels"] for r in own} != {len(out)} or len(out) != c["num_labels"]:
        raise Fail(f"{dataset}: {len(out)} labels against num_labels {sorted({r['num_labels'] for r in own})} and "
                   f"{c['num_labels']} configured")
    if len(out) > MAX_LABELS:
        raise Fail(f"{dataset}: more than {MAX_LABELS} labels (one-digit codes)")
    return out


def check_single_line(text: str, text_with_labels: str) -> int:
    """Number of items; Fail when the item marker count of the unlabelled text differs from the labelled parse (items
    that span several lines)."""
    n = sum(MARK in l for l in (text or "").splitlines())
    m = len(labelled_labels(text_with_labels))
    if n != m or n == 0:
        raise Fail(f"item count {n} by marker against {m} labelled lines")
    return n


def window_labels(rows: list, dataset: str, vocab_rows: list | None = None) -> dict:
    """{sha256 of the window's unlabelled text: metadata label set} for every window of `dataset` in rows. vocab_rows:
    the rows that define the vocabulary (default: rows); every window must be single-line."""
    labs = metadata_label_set(vocab_rows if vocab_rows is not None else rows, dataset)
    out = {}
    for r in rows:
        if r["dataset"] != dataset:
            continue
        check_single_line(r["context_window_text"], r["context_window_text_with_labels"])
        out[hashlib.sha256(r["context_window_text"].encode()).hexdigest()] = list(labs)
    return out
