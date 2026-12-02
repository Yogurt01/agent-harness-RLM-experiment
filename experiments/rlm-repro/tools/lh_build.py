"""Build the runner of "Labelling helper in the REPL" (option A; drafted and registered 2026-12-02;
docs/gap1-go-stop-rules.md, "Labelling helper in the REPL"). Local, no network, no push.

Source: the cb-full-d1 runner of version 26 exactly as tools/cb_build.py builds it (cb_build.py pinned, unchanged; the
built text must have the sha256 of the pushed version-26 kernel), as tools/kb_build.py does; so every line of the
depth-1 arm "lib" (d1) is the one that produced version 26's and versions 27/28's d1 runs. Fixed text edits (each anchor
must occur exactly once, else the build is refused); no library file is edited (CLAUDE.md rule 3):
  H1  definitions before truncation_limit:
      - LH_GUIDANCE (the paragraph of arm H, no label names), LH_FINAL_SHA256 (the final system prompt, computed at build
        time from the pinned library text) and lh_system_prompt(): the depth-1 prompt of arm "lib" followed by "\n\n" +
        the paragraph, passed as custom_system_prompt with orchestrator=False (as kb_build's kb_system_prompt); at run
        time the final prompt must start with the library's own depth-1 prompt + "\n\n" and have the registered sha256,
        else the run aborts. The library's custom-tools mechanism is NOT used, so the library prompt stays byte for byte
        (it would insert a tools section into it).
      - label_lines (make_label_lines): the R1-keyed format of the sub-call formats replay (template LH_R1_TEMPLATE =
        kernel_labelcheck/sf_templates.json "r1_template", no label names; items "i. text"; parser = sf_analysis.parse_r1
        with strategy_analysis.parse_label, copied), the root's labels in place of the label set. Duplicates are merged
        before sending (first occurrence order); batches of LH_BATCH = 10; one llm_query_batched call of the REPL (so the
        sub-calls are recorded, split and timed exactly as the root's own); one label per item, None if unreadable.
      - label_lines_tool(on): runtime wrapper of LocalREPL.setup adding the global "label_lines" (a global, so a root
        assignment to the name does not persist, as for llm_query_batched); per-call records (counts only).
  H2  run_one: depth 1 and arm H -> custom_system_prompt=lh_system_prompt(), orchestrator=False; label_lines_tool is
      entered with the other runtime wrappers (on only for arm H); the row gets label_lines_* counts (arm H only).
  H3  run_one and the skipped-row of the worker: the row's arm is H at depth 1 for arm H (d1 keeps "lib").
  H4  worker: the depth-1 arms come from LH_D1_ARMS (set by the lh block H5 to ["lib", "H"]); run ids of arm H carry
      the suffix _H; d1's run ids are version 26's.
  H5  after the cb block: the lh block (LH_SESSION, LH_TASKS, LH_D1_SAMPLE, lh_session_phases()); sets M8B_SESSION,
      PHASES, KAGGLE_BUDGET_S and LH_D1_ARMS.
Session "lh-a" (option A, chosen by the project lead on 2026-12-02): arm H on the 40 option-H tasks x seeds 1-4 (160
runs) plus 10 d1 runs of the sampled (task, seed) pairs LH_D1_SAMPLE (session-drift check, descriptive only), output
"lh/". The worker's order is task, seed, arm, so a sampled d1 run comes right before the H run of its pair. H is compared
with the d1 runs of versions 27/28 (another session).
LH_D1_SAMPLE = lh_sample(question types): question types in sorted order; within a type the 4 x tasks (task, seed) pairs
ordered by sha256(LH_SALT + "\x1f" + task id + "\x1f" + seed); the first 2 per type, the second from another task when
the type has one (5 types x 2 = 10 pairs). Checked against the shard by tools/test_lh.py.
--out writes <out>/run_rlm.py and <out>/kernel-metadata.json (the metadata of commit 5015be1, as tools/cb_build.py).

Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/lh_build.py <variant> [--out <new
folder>] [--print-only]; --all prints the sha256 and size of every variant. No push without the project lead's approval.
"""
import argparse, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KB_BUILD_SHA256 = "ebe4b4d47c4e7c1b3962104bcc8fb1c9c0d4bb494e36bafdc2bc07e9fc30e9c8"  # registered in 9955c6b
VARIANTS = ("lh-a",)
LH_SALT = "labelling helper d1 sample"
LH_D1_SAMPLE = [  # lh_sample() of the question types (tools/subcall_repeat_analysis.scope_rule; checked by test_lh.py):
    # argmax, argmin, compare_two, count_one, label_independent: 2 (task, seed) pairs each
    [14000023, 1], [14000023, 2], [14000038, 2], [14000012, 1], [14000033, 4], [14000013, 2], [14000058, 2],
    [14000021, 2], [14000060, 4], [14000022, 3]]
CAP_S = 41400  # 11.5 h, as cb-full-d1 and kb
EXPECTED: dict[str, str] = {  # registered 2026-12-02
    "lh-a": "d46bb48d7b1ad7fe243fc92767dbc35ead8c8bb9b32a572eb26183edc6d7ce9a",
}
LH_BATCH = 10
LH_R1_TEMPLATE = ("Classify each of the {k} numbered questions below into exactly one of these categories: {labels}.\n\n"
                  "{items}\n\nReply with exactly {k} lines, one per question, each in the form \"<number>: <category>\", "
                  "and nothing else.")
LH_GUIDANCE = ("The REPL has a helper `label_lines(items, labels)`: given a list of strings and a list of labels, it returns "
               "one label per item (None if unreadable), via numbered sub-LLM batches of 10. When the answer depends on "
               "the labels of many lines, use it, then count in code. For this labelling it replaces the advice above to "
               "pack prompts close to capacity.")

H1_BLOCK = r'''# Labelling helper in the REPL (registered 2026-12-02; docs/gap1-go-stop-rules.md, "Labelling helper in the REPL";
# tools/lh_build.py, edit H1). Arm H (depth 1, sub-calls served) = the depth-1 prompt of arm "lib", byte for byte,
# followed by one paragraph, and the REPL global label_lines. Nothing of the library prompt is deleted or reworded.
LH_GUIDANCE = __LH_GUIDANCE__
LH_FINAL_SHA256 = __LH_FINAL__
LH_BATCH = __LH_BATCH__
LH_R1_TEMPLATE = __LH_TEMPLATE__
_LH_R1_LINE = re.compile(r"^\s*(?:\*\*)?[\(\[]?(\d+)[\)\]]?(?:\*\*)?\s*[:.)\-]\s*(.*)$")
_LH_CALLS: list = []


def lh_system_prompt() -> str:
    """custom_system_prompt of arm H (orchestrator=False): the library's RLM_SYSTEM_PROMPT, "\n\n",
    ORCHESTRATOR_ADDENDUM and "\n\n" + LH_GUIDANCE, braces of the added parts escaped for the library's .format();
    the final prompt must start with the library's own depth-1 prompt and have the registered sha256."""
    import hashlib
    from rlm.utils.prompts import ORCHESTRATOR_ADDENDUM, RLM_SYSTEM_PROMPT

    esc = lambda s: s.replace("{", "{{").replace("}", "}}")
    out = RLM_SYSTEM_PROMPT + "\n\n" + esc(ORCHESTRATOR_ADDENDUM) + "\n\n" + esc(LH_GUIDANCE)
    final = out.format(custom_tools_section="")
    lib = RLM_SYSTEM_PROMPT.format(custom_tools_section="") + "\n\n" + ORCHESTRATOR_ADDENDUM
    if not final.startswith(lib + "\n\n") or hashlib.sha256(final.encode()).hexdigest() != LH_FINAL_SHA256:
        raise RuntimeError("arm H: final prompt differs from the registered one")
    return out


def lh_labels_in(text: str, labels: list) -> set:
    """tools/strategy_analysis.labels_in (copied)."""
    return {lab for lab in labels for w in {lab, lab.split()[0]} if re.search(r"\b" + re.escape(w) + r"\b", text)}


def lh_parse_label(reply: str, labels: list):
    """tools/strategy_analysis.parse_label (copied): exactly one label in the reply; else exactly one inside **bold**;
    else exactly one right after "category / answer / label / classification" followed by ":", "=", "-" or "is"."""
    r = reply.lower()
    found = lh_labels_in(r, labels)
    if len(found) == 1:
        return found.pop()
    bold = set().union(*[lh_labels_in(b, labels) for b in re.findall(r"\*\*(.+?)\*\*", r)] or [set()])
    if len(bold) == 1:
        return bold.pop()
    intro = {lab for lab in labels for w in {lab, lab.split()[0]}
             if re.search(r"\b(?:category|answer|label|classification)\b\s*(?:is|:|=|-)\s*[\"'*`]*\s*" + re.escape(w) + r"\b", r)}
    return intro.pop() if len(intro) == 1 else None


def lh_parse_r1(reply: str, n: int, labels: list) -> list:
    """tools/sf_analysis.parse_r1 (copied) with lh_parse_label: the first line "<i>: ..." for each i in 1..n."""
    out = [None] * n
    seen = set()
    for line in (reply or "").splitlines():
        m = _LH_R1_LINE.match(line)
        if not m:
            continue
        i = int(m.group(1))
        if 1 <= i <= n and i not in seen:
            seen.add(i)
            out[i - 1] = lh_parse_label(m.group(2).lower(), labels)
    return out


def lh_r1_prompt(labels: list, items: list) -> str:
    """tools/sf_prepare.r1_prompt with LH_R1_TEMPLATE: items "i. text" (each run of white space inside an item,
    line breaks included, becomes one space, so that every item stays on its numbered line)."""
    text = "\n".join(f"{i}. " + " ".join(str(q).split()) for i, q in enumerate(items, 1))
    return (LH_R1_TEMPLATE.replace("{labels}", ", ".join(labels)).replace("{k}", str(len(items)))
            .replace("{items}", text))


def make_label_lines(batched):
    """label_lines(items, labels) -> list of label or None, one per item. batched: the REPL's llm_query_batched."""

    def label_lines(items, labels):
        rec = {"items": 0, "unique": 0, "batches": 0, "none_unique": 0, "none_items": 0, "error_replies": 0,
               "refused": 0}
        _LH_CALLS.append(rec)
        if isinstance(items, (str, bytes)) or not isinstance(items, (list, tuple)):
            rec["refused"] = 1
            raise TypeError("label_lines: items must be a list of strings")
        if isinstance(labels, (str, bytes)) or not isinstance(labels, (list, tuple)) or not labels:
            rec["refused"] = 1
            raise TypeError("label_lines: labels must be a non-empty list of strings")
        names = [" ".join(str(x).split()) for x in labels]
        low = [x.lower() for x in names]
        if any(not x for x in names) or len(set(low)) != len(low):
            rec["refused"] = 1
            raise ValueError("label_lines: labels must be distinct non-empty strings")
        items = [str(x) for x in items]
        uniq = list(dict.fromkeys(items))
        batches = [uniq[i:i + LH_BATCH] for i in range(0, len(uniq), LH_BATCH)]
        rec.update(items=len(items), unique=len(uniq), batches=len(batches))
        replies = batched([lh_r1_prompt(names, b) for b in batches]) if batches else []
        lab_of = {}
        for b, rep in zip(batches, replies):
            rep = rep if isinstance(rep, str) else ""
            rec["error_replies"] += rep.startswith("Error")
            for q, g in zip(b, lh_parse_r1(rep, len(b), low)):
                lab_of[q] = names[low.index(g)] if g is not None else None
        out = [lab_of.get(q) for q in items]
        rec["none_unique"] = sum(lab_of.get(q) is None for q in uniq)
        rec["none_items"] = sum(x is None for x in out)
        return out

    return label_lines


@contextmanager
def label_lines_tool(on: bool):
    """Runtime wrapper of LocalREPL.setup (no library file is edited): with on=True every REPL created inside gets the
    global label_lines bound to its own llm_query_batched (looked up at call time, so instrument_subcalls applies)."""
    if not on:
        yield None
        return
    from rlm.environments.local_repl import LocalREPL

    orig = LocalREPL.setup

    def setup(self):
        orig(self)
        self.globals["label_lines"] = make_label_lines(lambda prompts: self._llm_query_batched(prompts))

    LocalREPL.setup = setup
    _LH_CALLS.clear()
    try:
        yield _LH_CALLS
    finally:
        LocalREPL.setup = orig


def label_lines_stats(calls: list) -> dict:
    """Row fields of arm H (counts only)."""
    keys = ("items", "unique", "batches", "none_unique", "none_items", "error_replies", "refused")
    out = {"label_lines_calls": len(calls)}
    out.update({f"label_lines_{k}": sum(c[k] for c in calls) for k in keys})
    return out


'''
H1_ANCHOR = "@contextmanager\ndef truncation_limit(limit: int):\n"
H2A_OLD = '    elif depth == 0:\n        raise ValueError(f"unknown arm {arm!r}")\n'
H2A_NEW = H2A_OLD + ('    if depth == 1 and arm == "H":  # labelling helper (edit H2)\n'
                     '        kwargs.update(custom_system_prompt=lh_system_prompt(), orchestrator=False)\n')
H2B_OLD = "(subcall_timeouts() if R9_ON else nullcontext()):\n"
H2B_NEW = ("(subcall_timeouts() if R9_ON else nullcontext()), \\\n"
           "            label_lines_tool(depth == 1 and arm == \"H\") as lh_calls:  # edit H2\n")
H2C_OLD = "    row.update(think_tag_counts(logger.get_trajectory()))\n"
H2C_NEW = H2C_OLD + ('    if depth == 1 and arm == "H":  # edit H2\n'
                     '        row.update(label_lines_stats(lh_calls))\n')
H3A_OLD = '           "arm": arm if depth == 0 else oracle_arm(args),\n'
H3A_NEW = '           "arm": arm if depth == 0 or arm == "H" else oracle_arm(args),  # edit H3\n'
H3B_OLD = '"seed": seed, "arm": arm if depth == 0 else oracle_arm(args), "status": "skipped_budget"}'
H3B_NEW = '"seed": seed, "arm": arm if depth == 0 or arm == "H" else oracle_arm(args), "status": "skipped_budget"}'
H4A_OLD = 'for a in (args.arms if d == 0 else ["lib"])):'
H4A_NEW = 'for a in (args.arms if d == 0 else LH_D1_ARMS)):  # edit H4'
H4B_OLD = '(f"_{arm}" if arm_tag and depth == 0 else "")'
H4B_NEW = '(f"_{arm}" if (arm_tag and depth == 0) or arm == "H" else "")'
H5_ANCHOR = "PHASES, KAGGLE_BUDGET_S = cb_session_phases(CB_SESSION)\n"
H5_BLOCK = '''
# Labelling helper in the REPL (registered 2026-12-02; tools/lh_build.py, edit H5). Everything of the cb-full-d1 runner
# above is kept; this block replaces its phases: depth 1 only, 20,000-character cut, scored, default start guard.
# Option A: arm H on the 40 option-H tasks x seeds 1-4, plus d1 ("lib", version 26's prompt) on the 10 sampled pairs.
LH_SESSION = "lh-a"
LH_D1_SAMPLE = __SAMPLE__


def lh_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    """(PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS) of the labelling-helper session."""
    if session != "lh-a":
        raise ValueError(f"unknown LH_SESSION {session!r}")
    tasks = sorted(TASK_SETS["h40"])
    sample = {(t, s) for t, s in LH_D1_SAMPLE}
    if len(sample) != 10 or not all(t in tasks and s in (1, 2, 3, 4) for t, s in sample):
        raise ValueError("LH_D1_SAMPLE is not 10 (task, seed) pairs of the h40 tasks")
    only = [f"oolong_{t}_d1_L20000_s{s}" + x for t in tasks for s in (1, 2, 3, 4)
            for x in (("", "_H") if (t, s) in sample else ("_H",))]
    return [{"out": "lh", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "L", "task_set": "h40",
             "no_score": False, "only": only, "reserve_s": 0}], __CAP__, ["lib", "H"]


M8B_SESSION = LH_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = lh_session_phases(LH_SESSION)
'''


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def lh_sample(kinds: dict) -> list:
    """kinds: {task id: question type}. Question types in sorted order; within a type its (task, seed) pairs ordered by
    sha256(LH_SALT + "\x1f" + task + "\x1f" + seed); per type the first pair, then the next pair of another task if the
    type has one (else the next pair). Returns 2 pairs per type as [task, seed] lists."""
    out = []
    for k in sorted(set(kinds.values())):
        pairs = sorted(((t, s) for t in kinds if kinds[t] == k for s in (1, 2, 3, 4)),
                       key=lambda p: sha(f"{LH_SALT}\x1f{p[0]}\x1f{p[1]}"))
        first = pairs[0]
        second = next((p for p in pairs[1:] if p[0] != first[0]), pairs[1])
        out += [list(first), list(second)]
    return out


def load_kb_build():
    path = os.path.join(HERE, "kb_build.py")
    if sha(open(path, "rb").read()) != KB_BUILD_SHA256:
        raise SystemExit("tools/kb_build.py differs from the registered file (exit 4)")
    spec = importlib.util.spec_from_file_location("kb_build", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def final_prompt(rlm_prompt, addendum):
    """The final system prompt of arm H, as lh_system_prompt computes it."""
    if "{" in LH_GUIDANCE or "}" in LH_GUIDANCE:
        raise SystemExit("guidance with braces")
    esc = lambda s: s.replace("{", "{{").replace("}", "}}")
    out = (rlm_prompt + "\n\n" + esc(addendum) + "\n\n" + esc(LH_GUIDANCE)).format(custom_tools_section="")
    lib = rlm_prompt.format(custom_tools_section="") + "\n\n" + addendum
    if not out.startswith(lib + "\n\n") or out[len(lib) + 2:] != LH_GUIDANCE:
        raise SystemExit("final prompt is not the depth-1 prompt plus the guidance")
    return out, lib


def build_text(variant: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    kb = load_kb_build()
    cbb = kb.load_cb_build()
    t = cbb.build_text("cb-full-d1")
    if sha(t) != kb.CB_FULL_D1_SHA256:
        raise SystemExit("the cb-full-d1 runner differs from version 26's kernel (exit 4)")
    fin, _ = final_prompt(*kb.library_prompts(cbb))
    h1 = (H1_BLOCK.replace("__LH_GUIDANCE__", json.dumps(LH_GUIDANCE)).replace("__LH_FINAL__", json.dumps(sha(fin)))
          .replace("__LH_BATCH__", str(LH_BATCH)).replace("__LH_TEMPLATE__", json.dumps(LH_R1_TEMPLATE)))
    edits = [(H1_ANCHOR, h1 + H1_ANCHOR), (H2A_OLD, H2A_NEW), (H2B_OLD, H2B_NEW), (H2C_OLD, H2C_NEW),
             (H3A_OLD, H3A_NEW), (H3B_OLD, H3B_NEW), (H4A_OLD, H4A_NEW), (H4B_OLD, H4B_NEW),
             (H5_ANCHOR, H5_ANCHOR + H5_BLOCK.replace("__CAP__", str(CAP_S))
              .replace("__SAMPLE__", json.dumps(LH_D1_SAMPLE)))]
    for old, new in edits:
        if t.count(old) != 1:
            raise ValueError(f"anchor occurs {t.count(old)} times, not once: {old[:60]!r}")
        t = t.replace(old, new)
    line = '\nLH_SESSION = "lh-a"\n'
    if t.count(line) != 1:
        raise ValueError("the LH_SESSION line is not unique")
    t = t.replace(line, f'\nLH_SESSION = "{variant}"\n')
    compile(t, "run_rlm.py", "exec")
    return t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="lh-a")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    kb = load_kb_build()
    if a.all:
        fin, lib = final_prompt(*kb.library_prompts(kb.load_cb_build()))
        for v in VARIANTS:
            b = build_text(v).encode()
            print(v, sha(b), len(b), "bytes, cap", CAP_S)
        print(f"arm H: final system prompt {len(fin)} characters, sha256 {sha(fin)}; d1 part {len(lib)} characters; "
              f"guidance {len(LH_GUIDANCE)} characters, sha256 {sha(LH_GUIDANCE)}")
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
        meta = kb.load_cb_build().source_metadata()
        os.makedirs(a.out)
        open(os.path.join(a.out, "run_rlm.py"), "wb").write(data)
        with open(os.path.join(a.out, "kernel-metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
    print(f"variant {a.variant}: sha256 {h}, {len(data)} bytes, cap {CAP_S} s" + (f", written to {a.out}/" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
