"""Build the runner of "Harness-labelled context" (registered 2026-12-04; docs/gap1-go-stop-rules.md, "Harness-labelled
context"). Local, no network, no push.

Source: the lh-a runner of Kaggle version 29 exactly as tools/lh_build.py builds it (lh_build.py and, through it,
kb_build.py, cb_build.py and version 26's kernel pinned; the built text must have the registered sha256 d46bb48d...).
The labels come from tools/hl_prepare.py (the W0 seed-1001 replies of the full-coverage replay; local, git-ignored); they
are written into the built runner as codes, one character per data line, keyed by the sha256 of the window's unlabelled
text. No context text, label name or reply is stored in this file or in the repository; the runner reads the label names
from each window's first line at run time (the fixed rule of tools/hl_prepare.label_set).
Fixed text edits on that runner (each anchor must occur exactly once, else the build is refused); no library file is
edited (CLAUDE.md rule 3):
  E1  definitions before truncation_limit:
      - HL_NAME / HL_FIELD / HL_DESCRIPTION: one data entry for the library's custom-tools section, `label_field` = the
        text " || Label: " (a string, not a function), with a description of the label field (<= 200 characters for the
        whole entry line; no label names);
      - HL_FINAL_SHA256: the system prompt the library builds for arm HL (computed at build time from the pinned library
        text); hl_check_prompt() rebuilds it at run time with build_rlm_system_prompt and aborts on a different sha256;
      - HL_CODES {window sha256: codes}; hl_label_set(); hl_label_context(text) -> (labelled text or None, row fields):
        every line holding "|| Instance:" gets HL_FIELD + its label ("unknown" for code "u"); other lines unchanged;
        refused (None) if the window is unknown, the header rule fails, the number of data lines differs from the codes,
        or a line already holds "|| Label:";
      - hl_prompt(): the REPL context of a run (unchanged for every arm but HL); one line per HL run in worker.log
        (counts only); a failed labelling raises, and the row gets status "infra_error" (edit E2).
  E2  run_one: depth 1 and arm HL -> hl_check_prompt(); custom_tools=hl_custom_tools(), orchestrator=True (the library's
      default depth-1 prompt plus its custom-tools section; no custom_system_prompt); no label_lines helper; the context
      handed to rlm.completion is hl_prompt(...); after the run a row without hl_label_ok = 1 gets status infra_error.
  E3  the remaining arm-H sites (row arm, skipped row, run-id suffix): arm HL (run ids end in _HL).
  E5  after the lh block: the hl block (HL_SESSION "hl-a", hl_session_phases()); sets M8B_SESSION, PHASES,
      KAGGLE_BUDGET_S and LH_D1_ARMS = ["lib", "HL"].
Session "hl-a": arm HL on the 40 h40 tasks x seeds 1-4 (160 runs) and the 10 d1 runs of lh-a's sample (LH_D1_SAMPLE),
each before its pair's HL run; output "hl/".
--out writes <out>/run_rlm.py and <out>/kernel-metadata.json (as tools/lh_build.py).

Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hl_build.py [hl-a] [--out <new folder>]
[--print-only] [--all]. No push without the project lead's approval.
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SHARDS = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")
REPLIES = os.path.join(ROOT, "outputs", "labelcheck", "fc", "labelcheck", "replies.jsonl")
LH_BUILD_SHA256 = "9e559b809c1f46dd414c346fad546e35f6ca4cf299cf00fcdabc4fcf9554bee5"  # registered in 7f3d022
LH_A_SHA256 = "d46bb48d7b1ad7fe243fc92767dbc35ead8c8bb9b32a572eb26183edc6d7ce9a"  # version 29
VARIANTS = ("hl-a",)
CAP_S = 34800  # 9.67 h; tools/hl_cost.py
EXPECTED: dict[str, str] = {  # registered 2026-12-04
    "hl-a": "2c24db4283da498e11210196a226cb47b45dd06125849192a49be03b647ff955",
}
HL_NAME = "label_field"
HL_FIELD = " || Label: "
HL_DESCRIPTION = ("the text ' || Label: '. Every `context` line with an Instance ends with it plus a label a sub-model "
                  "assigned to that line (may be wrong; 'unknown' if unreadable).")
TOOLS_HEADER = "\n6. Custom tools and data available in the REPL:\n"  # the library's text (rlm/utils/prompts.py)

E1_BLOCK = r'''# Harness-labelled context (registered 2026-12-04; tools/hl_build.py, edit E1). Arm HL (depth 1, sub-calls served): the
# library's default depth-1 prompt with one data entry (`label_field`) in the library's custom-tools section, and the REPL
# variable `context` = the window's text with a label field at the end of every data line. The labels are the W0
# seed-1001 replies of the full-coverage replay (tools/hl_prepare.py), stored as codes, one per data line, keyed by the
# sha256 of the window's unlabelled text; the label names are read from the window's first line at run time.
HL_NAME = __HL_NAME__
HL_FIELD = __HL_FIELD__
HL_DESCRIPTION = __HL_DESCRIPTION__
HL_FINAL_SHA256 = __HL_FINAL__
HL_CODES = __HL_CODES__
HL_UNKNOWN = "unknown"
HL_MARK = "|| Instance:"


def hl_custom_tools() -> dict:
    """custom_tools of arm HL: one data entry (a string), listed by the library in its custom-tools section."""
    return {HL_NAME: {"tool": HL_FIELD, "description": HL_DESCRIPTION}}


def hl_check_prompt() -> None:
    """The system prompt the library builds for arm HL must have the registered sha256, else the run aborts."""
    import hashlib
    from rlm.core.types import QueryMetadata
    from rlm.utils.prompts import RLM_SYSTEM_PROMPT, build_rlm_system_prompt

    msg = build_rlm_system_prompt(RLM_SYSTEM_PROMPT, QueryMetadata("x"), custom_tools=hl_custom_tools(), orchestrator=True)
    if hashlib.sha256(msg[0]["content"].encode()).hexdigest() != HL_FINAL_SHA256:
        raise RuntimeError("arm HL: final prompt differs from the registered one")


def hl_label_set(text: str):
    """Label names in header order from the window's first line (fixed rule, no gold), or None."""
    first = (text or "").split("\n", 1)[0]
    found = re.findall(r"(\d+) categories: ((?:'[^']*'(?:, )?)+)\.", first)
    if len(found) != 1:
        return None
    labs = re.findall(r"'([^']*)'", found[0][1])
    if int(found[0][0]) != len(labs) or len({l.lower() for l in labs}) != len(labs) or not all(l.strip() for l in labs):
        return None
    return labs


def hl_label_context(text: str, codes_by_sha: dict | None = None) -> tuple:
    """(labelled text or None, row fields; counts only). Code "0".."5" = index in the label set sorted case-insensitively,
    "u" = unknown."""
    import hashlib

    codes = (HL_CODES if codes_by_sha is None else codes_by_sha).get(hashlib.sha256(text.encode()).hexdigest())
    f = {"hl_label_ok": 0, "hl_lines": 0, "hl_unknown": 0}
    labs = hl_label_set(text)
    lines = text.split("\n")
    idx = [i for i, l in enumerate(lines) if HL_MARK in l]
    if codes is None:
        return None, {**f, "hl_error": "window not among the labelled windows"}
    if labs is None:
        return None, {**f, "hl_error": "label set not found by the header rule"}
    if len(idx) != len(codes) or any("|| Label:" in l for l in lines):
        return None, {**f, "hl_error": "data lines differ from the codes"}
    canon = sorted(labs, key=str.lower)
    if any(c != "u" and not (c.isdigit() and int(c) < len(canon)) for c in codes):
        return None, {**f, "hl_error": "bad code"}
    for i, c in zip(idx, codes):
        lines[i] += HL_FIELD + (HL_UNKNOWN if c == "u" else canon[int(c)])
    out = "\n".join(lines)
    return out, {"hl_label_ok": 1, "hl_lines": len(idx), "hl_unknown": codes.count("u"), "hl_context_chars": len(out)}


def hl_prompt(task: dict, depth: int, arm: str, row: dict, wlog=None) -> str:
    """The context handed to rlm.completion: unchanged except in arm HL, where it is the labelled window."""
    if not (depth == 1 and arm == "HL"):
        return task["prompt"]
    text, f = hl_label_context(task["prompt"])
    row.update(f)
    log(f"label check: data lines labelled={f['hl_lines']}, unknown={f['hl_unknown']}, ok={f['hl_label_ok']}", wlog)
    if text is None:
        raise RuntimeError("arm HL: the context could not be labelled")
    return text


'''
H1_ANCHOR = "@contextmanager\ndef truncation_limit(limit: int):\n"
E2A_OLD = ('    if depth == 1 and arm == "H":  # labelling helper (edit H2)\n'
           '        kwargs.update(custom_system_prompt=lh_system_prompt(), orchestrator=False)\n')
E2A_NEW = ('    if depth == 1 and arm == "HL":  # harness-labelled context (edit E2)\n'
           '        hl_check_prompt()\n'
           '        kwargs.update(custom_tools=hl_custom_tools(), orchestrator=True)\n')
E2B_OLD = '            label_lines_tool(depth == 1 and arm == "H") as lh_calls:  # edit H2\n'
E2B_NEW = '            label_lines_tool(False) as lh_calls:  # edit E2: no helper in arm HL\n'
E2C_OLD = '            res = rlm.completion(task["prompt"], root_prompt=task["root_prompt"])\n'
E2C_NEW = ('            res = rlm.completion(hl_prompt(task, depth, arm, row, out / "worker.log"),  # edit E2\n'
           '                                 root_prompt=task["root_prompt"])\n')
E2D_OLD = '    if depth == 1 and arm == "H":  # edit H2\n        row.update(label_lines_stats(lh_calls))\n'
E2D_NEW = ('    if depth == 1 and arm == "HL" and row.get("hl_label_ok") != 1:  # edit E2: infrastructure failure\n'
           '        row.update(status="infra_error", infra_error="arm HL: context not labelled")\n')
E3_OLD, E3_NEW, E3_COUNT = 'arm == "H"', 'arm == "HL"', 3
E5_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = lh_session_phases(LH_SESSION)\n"
E5_BLOCK = '''
# Harness-labelled context (registered 2026-12-04; tools/hl_build.py, edit E5). Replaces the lh phases: arm HL on the 40 h40
# tasks x seeds 1-4 and the 10 sampled d1 runs of lh-a (LH_D1_SAMPLE), each before its pair's HL run; output hl/.
HL_SESSION = "hl-a"


def hl_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    """(PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS) of the harness-labelled-context session."""
    if session != "hl-a":
        raise ValueError(f"unknown HL_SESSION {session!r}")
    tasks = sorted(TASK_SETS["h40"])
    sample = {(t, s) for t, s in LH_D1_SAMPLE}
    if len(sample) != 10 or not all(t in tasks and s in (1, 2, 3, 4) for t, s in sample):
        raise ValueError("LH_D1_SAMPLE is not 10 (task, seed) pairs of the h40 tasks")
    only = [f"oolong_{t}_d1_L20000_s{s}" + x for t in tasks for s in (1, 2, 3, 4)
            for x in (("", "_HL") if (t, s) in sample else ("_HL",))]
    return [{"out": "hl", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "L", "task_set": "h40",
             "no_score": False, "only": only, "reserve_s": 0}], __CAP__, ["lib", "HL"]


M8B_SESSION = HL_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = hl_session_phases(HL_SESSION)
'''


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def load_lh_build():
    path = os.path.join(HERE, "lh_build.py")
    if sha(open(path, "rb").read()) != LH_BUILD_SHA256:
        raise SystemExit("tools/lh_build.py differs from the registered file (exit 4)")
    return load("lh_build", path)


def entry_line() -> str:
    return f"- `{HL_NAME}`: {HL_DESCRIPTION}"


def final_prompt():
    """(final HL prompt, d1 prompt, section, insertion point) from the pinned library text, with the library's builder."""
    from rlm.core.types import QueryMetadata
    from rlm.environments.base_env import format_tools_for_prompt
    from rlm.utils.prompts import ORCHESTRATOR_ADDENDUM, RLM_SYSTEM_PROMPT, build_rlm_system_prompt

    if "{" in HL_DESCRIPTION or "}" in HL_DESCRIPTION or len(entry_line()) > 200:
        raise SystemExit("description with braces or entry line above 200 characters")
    tools = {HL_NAME: {"tool": HL_FIELD, "description": HL_DESCRIPTION}}
    fin = build_rlm_system_prompt(RLM_SYSTEM_PROMPT, QueryMetadata("x"), custom_tools=tools, orchestrator=True)[0]["content"]
    lib = RLM_SYSTEM_PROMPT.format(custom_tools_section="") + "\n\n" + ORCHESTRATOR_ADDENDUM
    section = TOOLS_HEADER + format_tools_for_prompt(tools)
    at = RLM_SYSTEM_PROMPT.format(custom_tools_section="\x00").index("\x00")
    if section != TOOLS_HEADER + entry_line() or fin != lib[:at] + section + lib[at:]:
        raise SystemExit("final prompt is not the d1 prompt with the custom-tools section inserted")
    return fin, lib, section, at


_CODES: dict = {}


def codes(shards=SHARDS, replies=REPLIES) -> dict:
    """{window sha256: codes} from tools/hl_prepare.py (cached per process)."""
    if not _CODES:
        hp = load("hl_prepare", os.path.join(HERE, "hl_prepare.py"))
        try:
            P = hp.prepare(shards, replies)
        except hp.Fail as e:
            raise SystemExit(f"hl_prepare: {e}")
        _CODES.update({w["sha"]: w["codes"] for w in P["windows"]})
    return dict(_CODES)


def build_text(variant: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    lh = load_lh_build()
    t = lh.build_text("lh-a")
    if sha(t) != LH_A_SHA256:
        raise SystemExit("the lh-a runner differs from version 29's kernel (exit 4)")
    fin, _, _, _ = final_prompt()
    cb = codes()
    e1 = (E1_BLOCK.replace("__HL_NAME__", json.dumps(HL_NAME)).replace("__HL_FIELD__", json.dumps(HL_FIELD))
          .replace("__HL_DESCRIPTION__", json.dumps(HL_DESCRIPTION)).replace("__HL_FINAL__", json.dumps(sha(fin)))
          .replace("__HL_CODES__", json.dumps(dict(sorted(cb.items())))))
    edits = [(H1_ANCHOR, e1 + H1_ANCHOR), (E2A_OLD, E2A_NEW), (E2B_OLD, E2B_NEW), (E2C_OLD, E2C_NEW), (E2D_OLD, E2D_NEW)]
    for old, new in edits:
        if t.count(old) != 1:
            raise ValueError(f"anchor occurs {t.count(old)} times, not once: {old[:60]!r}")
        t = t.replace(old, new)
    if t.count(E3_OLD) != E3_COUNT:
        raise ValueError(f"{E3_OLD!r} occurs {t.count(E3_OLD)} times, not {E3_COUNT}")
    t = t.replace(E3_OLD, E3_NEW)
    if t.count(E5_ANCHOR) != 1:
        raise ValueError("the lh PHASES line is not unique")
    t = t.replace(E5_ANCHOR, E5_ANCHOR + E5_BLOCK.replace("__CAP__", str(CAP_S)))
    line = '\nHL_SESSION = "hl-a"\n'
    if t.count(line) != 1:
        raise ValueError("the HL_SESSION line is not unique")
    t = t.replace(line, f'\nHL_SESSION = "{variant}"\n')
    compile(t, "run_rlm.py", "exec")
    return t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="hl-a")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        fin, lib, section, at = final_prompt()
        for v in VARIANTS:
            b = build_text(v).encode()
            print(v, sha(b), len(b), "bytes, cap", CAP_S)
        cb = codes()
        print(f"arm HL: final system prompt {len(fin)} characters, sha256 {sha(fin)}; d1 prompt {len(lib)} characters, "
              f"sha256 {sha(lib)}; section {len(section)} characters inserted at character {at}; entry line "
              f"{len(entry_line())} characters (description {len(HL_DESCRIPTION)}); codes: {len(cb)} windows, "
              f"{sum(len(c) for c in cb.values())} lines, {sum(c.count('u') for c in cb.values())} unknown")
        return 0
    data = build_text(a.variant).encode()
    h = sha(data)
    if EXPECTED.get(a.variant) != h and not a.print_only:
        print(f"sha256 {h} differs from the pinned {EXPECTED.get(a.variant)}")
        return 4
    if a.out:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}")
            return 2
        meta = load_lh_build().load_kb_build().load_cb_build().source_metadata()
        os.makedirs(a.out)
        open(os.path.join(a.out, "run_rlm.py"), "wb").write(data)
        with open(os.path.join(a.out, "kernel-metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
    print(f"variant {a.variant}: sha256 {h}, {len(data)} bytes, cap {CAP_S} s" + (f", written to {a.out}/" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
