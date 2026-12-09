"""Generic HA runner (2026-12-10; offline; not pushed, not registered): the label set from the dataset's metadata
(tools/dataset_config.py) instead of the window's header line. Local, no network, no push.

Source: a built HA runner text (version 32's ha-a from tools/ha_build.py, or version 33's ha131-a from
tools/ha131_build.py; both pinned there). Fixed text edits (each anchor must occur exactly once, else the build is
refused); no library file and no registered tool is edited (CLAUDE.md rule 3):
  G1  before `def ha_lines(`: HA_WINDOW_LABELS {sha256 of the window's unlabelled text: label names} and
      ha_window_labels(text) (a lookup; no header rule, no fallback);
  G2  ha_execute: `labs = ha_label_set(text)` -> `labs = ha_window_labels(text)`;
  G3  ha_run_one: `labels = ha_label_set(task["prompt"]) or []` -> `labels = ha_window_labels(task["prompt"]) or []`.
After G1-G3, ha_label_set is defined but never called (checked). Everything else (planner prompt, plan parser, executor,
codes = index in the sorted lower-case label set, scorer) is unchanged, so on trec_coarse, where the metadata label set
equals the header set, the generic runner gives the same answers (tools/hg_repro_check.py).
The built text holds label names (dataset content): write it only outside the repository; never commit it.
Imported by tools/test_hg.py and tools/hg_repro_check.py; no command-line use.
"""
import importlib.machinery, importlib.util, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
G1_ANCHOR = "def ha_lines(text: str) -> list:\n"
G1_BLOCK = '''HA_WINDOW_LABELS = __LABELS__  # generic HA (tools/hg_build.py, edit G1): metadata label set per window sha256


def ha_window_labels(text: str):
    """Label names of the window from the dataset's metadata (HA_WINDOW_LABELS), or None; no header rule."""
    import hashlib

    return HA_WINDOW_LABELS.get(hashlib.sha256((text or "").encode()).hexdigest())


'''
G2_OLD, G2_NEW = "    labs = ha_label_set(text)\n", "    labs = ha_window_labels(text)\n"
G3_OLD = '    labels = ha_label_set(task["prompt"]) or []\n'
G3_NEW = '    labels = ha_window_labels(task["prompt"]) or []\n'


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def make_generic(text: str, window_labels: dict) -> str:
    """The HA runner text with edits G1-G3; window_labels {window sha256: [label names]} (at most 10 each)."""
    if any(not isinstance(v, list) or not 2 <= len(v) <= 10 for v in window_labels.values()):
        raise Fail("each window needs 2-10 labels")
    g1 = G1_BLOCK.replace("__LABELS__", json.dumps(dict(sorted(window_labels.items()))))
    for old, new in ((G1_ANCHOR, g1 + G1_ANCHOR), (G2_OLD, G2_NEW), (G3_OLD, G3_NEW)):
        if text.count(old) != 1:
            raise Fail(f"anchor occurs {text.count(old)} times, not once: {old[:50]!r}")
        text = text.replace(old, new, 1)
    if text.count("ha_label_set(") != 1:
        raise Fail("ha_label_set is still called after G2-G3")
    compile(text, "run_rlm.py", "exec")
    return text


def load_text(text: str, tmpdir: str, name: str = "hg_runner"):
    """Load a runner text as a module (from a file in tmpdir)."""
    p = os.path.join(tmpdir, f"{name}.py")
    open(p, "w").write(text)
    return load(name, p)
