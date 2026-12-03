"""Build the runner of "Helper compliance pilot" (registered 2026-12-03; docs/gap1-go-stop-rules.md, "Helper
compliance pilot"). Local, no network, no push.

Source: the lh-a runner of Kaggle version 29 exactly as tools/lh_build.py builds it (lh_build.py and, through it,
kb_build.py, cb_build.py and version 26's kernel pinned; the built text must have the registered sha256 d46bb48d...).
Fixed text edits on that runner (each anchor must occur exactly once, else the build is refused); no library file is
edited (CLAUDE.md rule 3):
  C1  definitions before truncation_limit:
      - HC_DESCRIPTION: the entry of label_lines in the library's custom-tools section (signature, what it does, when to
        use it, the priority over the packing advice, one example with invented items and labels; no label names);
      - HC_FINAL_SHA256: the system prompt the library builds for arm H2 (computed at build time from the pinned library
        text); hc_check_prompt() rebuilds it at run time with the library's build_rlm_system_prompt and aborts on a
        different sha256;
      - hc_custom_tools(): {"label_lines": {"tool": <placeholder>, "description": HC_DESCRIPTION}} for RLM(custom_tools=...),
        so the library lists the helper in its custom-tools section, directly after the list of REPL functions;
      - hc_tool(on, wlog): runtime wrapper of LocalREPL.setup: after the library's setup (which puts the placeholder from
        custom_tools into the REPL globals) it binds label_lines (lh_build's make_label_lines, unchanged) to that REPL's own
        llm_query_batched and writes one line to worker.log (not to the prompt): whether the placeholder came through
        custom_tools and whether the REPL namespace holds the bound helper;
      - hc_presence_fields(): row fields label_lines_present / label_lines_repls; a run whose REPL lacks the bound helper
        gets status "infra_error" (infrastructure failure).
  C2  run_one: depth 1 and arm H2 -> hc_check_prompt(); custom_tools=hc_custom_tools(), orchestrator=True (the library's
      default depth-1 prompt plus its custom-tools section; no custom_system_prompt, so the paragraph of arm H is gone);
      hc_tool in place of label_lines_tool; the row gets the label_lines_* counts and the presence fields.
  C3  the remaining arm-H sites (row arm, skipped row, run-id suffix): arm H2 (run ids end in _H2).
  C5  after the lh block: the hc block (HC_SESSION "hc-p", HC_TASKS = the 24 comparison tasks, hc_session_phases());
      sets M8B_SESSION, PHASES, KAGGLE_BUDGET_S and LH_D1_ARMS = ["H2"].
Session "hc-p": arm H2 only, the 24 comparison tasks x seed 1 (24 runs), output "hc/". No d1 runs: d1 is the seed-1 d1
runs of versions 27/28 (descriptive only).
--out writes <out>/run_rlm.py and <out>/kernel-metadata.json (as tools/lh_build.py).

Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hc_build.py [hc-p] [--out <new folder>]
[--print-only] [--all]. No push without the project lead's approval.
"""
import argparse, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LH_BUILD_SHA256 = "9e559b809c1f46dd414c346fad546e35f6ca4cf299cf00fcdabc4fcf9554bee5"  # registered in 7f3d022
LH_A_SHA256 = "d46bb48d7b1ad7fe243fc92767dbc35ead8c8bb9b32a572eb26183edc6d7ce9a"  # version 29
VARIANTS = ("hc-p",)
CAP_S = 6000  # 1.67 h; tools/hc_cost.py
EXPECTED: dict[str, str] = {  # registered 2026-12-03
    "hc-p": "aab7beb2f147db76e510dc9df6b967718bf5f89325a36e37f8e84635cb4f2780",
}
HC_TASKS = [14000012, 14000013, 14000014, 14000023, 14000025, 14000027, 14000028, 14000029, 14000031, 14000032, 14000033,
            14000034, 14000038, 14000039, 14000040, 14000041, 14000042, 14000045, 14000046, 14000048, 14000049, 14000050,
            14000051, 14000052]  # the comparison tasks (compare_two, argmax, argmin) of h40; checked by test_hc.py
HC_CORE = ("`label_lines(items: list[str], labels: list[str]) -> list[str | None]` returns one label per item (None if "
           "unreadable), via numbered sub-LLM batches of 10. When the answer depends on the labels of many lines, use it, "
           "then count in code.")
HC_PRIORITY = "For this labelling it replaces the advice below to pack prompts close to capacity."
HC_EXAMPLE = ("Example: `label_lines([\"a red apple\", \"a city bus\", \"a ripe pear\"], [\"fruit\", \"vehicle\"])` returns "
              "`[\"fruit\", \"vehicle\", \"fruit\"]`.")
HC_DESCRIPTION = HC_CORE + " " + HC_PRIORITY + " " + HC_EXAMPLE
TOOLS_HEADER = "\n6. Custom tools and data available in the REPL:\n"  # the library's text (rlm/utils/prompts.py)

C1_BLOCK = r'''# Helper compliance pilot (registered 2026-12-03; tools/hc_build.py, edit C1). Arm H2 (depth 1, sub-calls served): the
# library's default depth-1 prompt with label_lines registered through the library's custom_tools (its entry is in the
# custom-tools section right after the list of REPL functions); hc_tool binds the helper per REPL and logs its presence.
HC_DESCRIPTION = __HC_DESCRIPTION__
HC_FINAL_SHA256 = __HC_FINAL__
_HC_PRESENCE: list = []


def _hc_unbound(*args, **kwargs):
    raise RuntimeError("label_lines is not bound to this REPL")


def hc_custom_tools() -> dict:
    """custom_tools of arm H2: the placeholder is replaced per REPL by hc_tool."""
    return {"label_lines": {"tool": _hc_unbound, "description": HC_DESCRIPTION}}


def hc_check_prompt() -> None:
    """The system prompt the library builds for arm H2 must have the registered sha256, else the run aborts."""
    import hashlib
    from rlm.core.types import QueryMetadata
    from rlm.utils.prompts import RLM_SYSTEM_PROMPT, build_rlm_system_prompt

    msg = build_rlm_system_prompt(RLM_SYSTEM_PROMPT, QueryMetadata("x"), custom_tools=hc_custom_tools(), orchestrator=True)
    if hashlib.sha256(msg[0]["content"].encode()).hexdigest() != HC_FINAL_SHA256:
        raise RuntimeError("arm H2: final prompt differs from the registered one")


@contextmanager
def hc_tool(on: bool, wlog=None):
    """Runtime wrapper of LocalREPL.setup (no library file is edited): with on=True every REPL created inside gets the
    bound label_lines in place of the custom_tools placeholder, and one presence line is written to worker.log."""
    if not on:
        yield None
        return
    from rlm.environments.local_repl import LocalREPL

    orig = LocalREPL.setup

    def setup(self):
        orig(self)
        listed = int(self.globals.get("label_lines") is _hc_unbound)
        f = make_label_lines(lambda prompts: self._llm_query_batched(prompts))
        f.hc_bound = True
        self.globals["label_lines"] = f
        ns = {**self.globals, **self.locals}
        ok = int(listed == 1 and getattr(ns.get("label_lines"), "hc_bound", False) is True)
        _HC_PRESENCE.append(ok)
        log(f"helper check: label_lines listed through custom_tools={listed}, bound in the REPL namespace={ok}", wlog)

    LocalREPL.setup = setup
    _LH_CALLS.clear()
    _HC_PRESENCE.clear()
    try:
        yield _LH_CALLS
    finally:
        LocalREPL.setup = orig


def hc_presence_fields(presence=None) -> dict:
    """Row fields of arm H2 (counts only); a REPL without the bound helper is an infrastructure failure."""
    p = _HC_PRESENCE if presence is None else presence
    ok = bool(p) and all(p)
    out = {"label_lines_present": int(ok), "label_lines_repls": len(p)}
    if not ok:
        out.update(status="infra_error", infra_error="label_lines missing from the REPL namespace")
    return out


'''
H1_ANCHOR = "@contextmanager\ndef truncation_limit(limit: int):\n"
C2A_OLD = ('    if depth == 1 and arm == "H":  # labelling helper (edit H2)\n'
           '        kwargs.update(custom_system_prompt=lh_system_prompt(), orchestrator=False)\n')
C2A_NEW = ('    if depth == 1 and arm == "H2":  # helper compliance pilot (edit C2)\n'
           '        hc_check_prompt()\n'
           '        kwargs.update(custom_tools=hc_custom_tools(), orchestrator=True)\n')
C2B_OLD = '            label_lines_tool(depth == 1 and arm == "H") as lh_calls:  # edit H2\n'
C2B_NEW = '            hc_tool(depth == 1 and arm == "H2", out / "worker.log") as lh_calls:  # edit C2\n'
C2C_OLD = '    if depth == 1 and arm == "H":  # edit H2\n        row.update(label_lines_stats(lh_calls))\n'
C2C_NEW = ('    if depth == 1 and arm == "H2":  # edit C2\n        row.update(label_lines_stats(lh_calls))\n'
           '        row.update(hc_presence_fields())\n')
C3_OLD, C3_NEW, C3_COUNT = 'arm == "H"', 'arm == "H2"', 3
C5_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = lh_session_phases(LH_SESSION)\n"
C5_BLOCK = '''
# Helper compliance pilot (registered 2026-12-03; tools/hc_build.py, edit C5). Replaces the lh phases: arm H2 only, the 24
# comparison tasks x seed 1, output hc/.
HC_SESSION = "hc-p"
HC_TASKS = __TASKS__


def hc_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    """(PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS) of the helper compliance pilot."""
    if session != "hc-p":
        raise ValueError(f"unknown HC_SESSION {session!r}")
    if len(HC_TASKS) != 24 or not set(HC_TASKS) <= set(TASK_SETS["h40"]):
        raise ValueError("HC_TASKS is not 24 tasks of h40")
    only = [f"oolong_{t}_d1_L20000_s1_H2" for t in sorted(HC_TASKS)]
    return [{"out": "hc", "configs": "20000:1", "depths": "1", "arms": "L", "task_set": "h40", "no_score": False,
             "only": only, "reserve_s": 0}], __CAP__, ["H2"]


M8B_SESSION = HC_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = hc_session_phases(HC_SESSION)
'''


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load_lh_build():
    path = os.path.join(HERE, "lh_build.py")
    if sha(open(path, "rb").read()) != LH_BUILD_SHA256:
        raise SystemExit("tools/lh_build.py differs from the registered file (exit 4)")
    spec = importlib.util.spec_from_file_location("lh_build", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def final_prompt():
    """(final H2 prompt, d1 prompt, section) from the pinned library text, with the library's own builder."""
    from rlm.core.types import QueryMetadata
    from rlm.environments.base_env import format_tools_for_prompt
    from rlm.utils.prompts import ORCHESTRATOR_ADDENDUM, RLM_SYSTEM_PROMPT, build_rlm_system_prompt

    if "{" in HC_DESCRIPTION or "}" in HC_DESCRIPTION:
        raise SystemExit("description with braces")
    tools = {"label_lines": {"tool": len, "description": HC_DESCRIPTION}}
    fin = build_rlm_system_prompt(RLM_SYSTEM_PROMPT, QueryMetadata("x"), custom_tools=tools, orchestrator=True)[0]["content"]
    lib = RLM_SYSTEM_PROMPT.format(custom_tools_section="") + "\n\n" + ORCHESTRATOR_ADDENDUM
    section = TOOLS_HEADER + format_tools_for_prompt(tools)
    at = RLM_SYSTEM_PROMPT.format(custom_tools_section="\x00").index("\x00")
    if section != TOOLS_HEADER + "- `label_lines`: " + HC_DESCRIPTION or fin != lib[:at] + section + lib[at:]:
        raise SystemExit("final prompt is not the d1 prompt with the custom-tools section inserted")
    return fin, lib, section, at


def build_text(variant: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    lh = load_lh_build()
    t = lh.build_text("lh-a")
    if sha(t) != LH_A_SHA256:
        raise SystemExit("the lh-a runner differs from version 29's kernel (exit 4)")
    fin, _, _, _ = final_prompt()
    c1 = C1_BLOCK.replace("__HC_DESCRIPTION__", json.dumps(HC_DESCRIPTION)).replace("__HC_FINAL__", json.dumps(sha(fin)))
    edits = [(H1_ANCHOR, c1 + H1_ANCHOR), (C2A_OLD, C2A_NEW), (C2B_OLD, C2B_NEW), (C2C_OLD, C2C_NEW)]
    for old, new in edits:
        if t.count(old) != 1:
            raise ValueError(f"anchor occurs {t.count(old)} times, not once: {old[:60]!r}")
        t = t.replace(old, new)
    if t.count(C3_OLD) != C3_COUNT:
        raise ValueError(f"{C3_OLD!r} occurs {t.count(C3_OLD)} times, not {C3_COUNT}")
    t = t.replace(C3_OLD, C3_NEW)
    if t.count(C5_ANCHOR) != 1:
        raise ValueError("the lh PHASES line is not unique")
    t = t.replace(C5_ANCHOR, C5_ANCHOR + C5_BLOCK.replace("__TASKS__", json.dumps(HC_TASKS)).replace("__CAP__", str(CAP_S)))
    line = '\nHC_SESSION = "hc-p"\n'
    if t.count(line) != 1:
        raise ValueError("the HC_SESSION line is not unique")
    t = t.replace(line, f'\nHC_SESSION = "{variant}"\n')
    compile(t, "run_rlm.py", "exec")
    return t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="hc-p")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        fin, lib, section, at = final_prompt()
        for v in VARIANTS:
            b = build_text(v).encode()
            print(v, sha(b), len(b), "bytes, cap", CAP_S)
        print(f"arm H2: final system prompt {len(fin)} characters, sha256 {sha(fin)}; d1 prompt {len(lib)} characters, "
              f"sha256 {sha(lib)}; section {len(section)} characters inserted at character {at}; description "
              f"{len(HC_DESCRIPTION)} (core {len(HC_CORE)}, priority {len(HC_PRIORITY)}, example {len(HC_EXAMPLE)})")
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
