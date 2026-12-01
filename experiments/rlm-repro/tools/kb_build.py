"""Build the runner variants of "keyed batches with a root" (DRAFT 2026-11-28, revised 2026-11-29 and 2026-12-02;
docs/gap1-go-stop-rules.md, "Keyed batches with a root"). Local, no network, no push. Revision of 2026-12-02: arms K and
d1 (arm "lib", re-run in the same session, interleaved with K per (task, seed)); arm C removed.

Source: the cb-full-d1 runner of version 26 exactly as tools/cb_build.py builds it (cb_build.py pinned, unchanged; the
built text must have the sha256 of the pushed version-26 kernel, CB_FULL_D1_SHA256), so every line of the depth-1 arm
"lib" is the one that produced version 26's d1 runs. Fixed text edits (each anchor must occur exactly once, else the
build is refused); no library file is edited (CLAUDE.md rule 3):
  K1  definitions before truncation_limit: KB_GUIDANCE (the guidance paragraph of K, no label names), KB_FINAL_SHA256
      (the final system prompt, computed at build time from the pinned library text) and kb_system_prompt(arm): the
      depth-1 prompt of arm "lib" (RLM_SYSTEM_PROMPT formatted, then "\n\n" + ORCHESTRATOR_ADDENDUM, as the library's
      build_rlm_system_prompt does with orchestrator=True) followed by "\n\n" + the arm's guidance; passed as
      custom_system_prompt with orchestrator=False (braces escaped for the library's .format()). At run time the final
      prompt must start with the library's own depth-1 prompt + "\n\n" and have the registered sha256, else the run
      aborts.
  K2  run_one: depth 1 and arm K -> custom_system_prompt=kb_system_prompt("K"), orchestrator=False.
  K3  run_one and the skipped-row of the worker: the row's arm is K at depth 1 for arm K (else as before, so d1 keeps
      the row arm of version 26).
  K4  worker: the depth-1 arms come from KB_D1_ARMS (set by the kb block K5 to ["lib", "K"]; module level, so the
      worker reads the session's value); run ids of arm K carry the suffix _K, d1's run ids are version 26's. The
      worker's loop order is task, seed, depth, arm, so d1 then K run next to each other in every (task, seed).
  K5  after the cb block: the kb block (KB_SESSION, KB_HALVES, kb_session_phases()); it sets M8B_SESSION = KB_SESSION
      (recorded in env.json), PHASES, KAGGLE_BUDGET_S and KB_D1_ARMS.
Sessions interleave the arms (revision of 2026-11-29): the 40 option-H tasks are split into two halves of 20 by
kb_halves (stratified by question type, order sha256(KB_SALT + "\x1f" + task id)); each session runs BOTH arms on its
half. Variants (differ ONLY in the line KB_SESSION = "..."):
  "kb-1"  arms d1 and K on the half KB_HALVES["kb-1"]: 20 tasks x seeds 1-4 x 2 arms = 160 depth-1 runs (cut 20,000)
          with run ids ..._s<seed> (d1) and ..._s<seed>_K; output "kb/"; cap CAP_S.
  "kb-2"  likewise on KB_HALVES["kb-2"]; output "kb2/"; cap CAP_S.
--out writes <out>/run_rlm.py and <out>/kernel-metadata.json (the metadata of commit 5015be1, as tools/cb_build.py).

Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/kb_build.py <variant> [--out <new
folder>] [--print-only]; --all prints the sha256 of every variant. Push (only with the project lead's approval):
    kaggle kernels push -p <out> --accelerator NvidiaTeslaT4 --timeout <CAP_S>
"""
import argparse, hashlib, importlib.util, json, os, sys, textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CB_BUILD_SHA256 = "4b28684f3a0ee01a450646868eebef9ec6b31208f2e883738437d80a48de713f"
CB_FULL_D1_SHA256 = "00ce2b9d163ff7062bbd6e1d67a7bca672aa4859205de5d3f742d6ab19a2e003"  # version 26 (LOG.md)
VARIANTS = ("kb-1", "kb-2")
CAP_S = 41400  # 11.5 h, as cb-full-d1
EXPECTED: dict[str, str] = {  # draft values of 2026-12-02; re-checked at registration
    "kb-1": "0bccc2b7666fdffcd880b670c9767556d603a234cbfe9f52a38b8ec114dd31cc",
    "kb-2": "57175e5d8ec00af84be6b180f07502ee579e77ef1e422a0991223e367ff8b1e9",
}
KB_SALT = "keyed batches halves"
KB_HALVES = {  # kb_halves of the 40 option-H tasks (question types by tools/subcall_repeat_analysis.scope_rule; checked
    # by tools/kb_analysis.py and tools/test_kb.py against the shard): 20 tasks each; kb-1: argmax 1, argmin 1,
    # compare_two 10, count_one 6, label_independent 2; kb-2: argmin 1, compare_two 11, count_one 6, label_independent 2
    "kb-1": [14000017, 14000018, 14000019, 14000023, 14000027, 14000029, 14000031, 14000033, 14000034, 14000035,
             14000038, 14000042, 14000046, 14000048, 14000049, 14000051, 14000053, 14000056, 14000059, 14000061],
    "kb-2": [14000012, 14000013, 14000014, 14000016, 14000020, 14000021, 14000022, 14000025, 14000028, 14000032,
             14000039, 14000040, 14000041, 14000045, 14000050, 14000052, 14000055, 14000057, 14000058, 14000060],
}
KB_GUIDANCE = {
    "K": ("When the answer depends on the labels of many lines of the context, do not label the lines yourself and do "
          "not ask a sub-LLM to count. Send the lines to `llm_query_batched` in numbered batches of 10: each prompt "
          "lists 10 items, numbered 1 to 10, and asks for exactly one label per item, one line each, in the form "
          "`<number>: <label>`, and nothing else. Parse the labels from the replies with code, keep one label per line, "
          "and compute every count or comparison yourself in the REPL from those labels. For this labelling, these small "
          "numbered prompts replace the advice above to pack each prompt close to capacity."),
}

K1_ANCHOR = "@contextmanager\ndef truncation_limit(limit: int):\n"
K1_BLOCK = r'''# Keyed batches with a root (DRAFT 2026-11-28; docs/gap1-go-stop-rules.md, "Keyed batches with a root";
# tools/kb_build.py, edit K1). Arm K (depth 1, sub-calls served) = the depth-1 prompt of arm "lib", byte for byte,
# followed by one guidance paragraph. Nothing of the library prompt is deleted or reworded.
KB_GUIDANCE = __KB_GUIDANCE__
KB_FINAL_SHA256 = __KB_FINAL__


def kb_system_prompt(arm: str) -> str:
    """custom_system_prompt of arm K (orchestrator=False): the library's RLM_SYSTEM_PROMPT, "\n\n",
    ORCHESTRATOR_ADDENDUM and "\n\n" + the guidance, braces of the added parts escaped for the library's .format();
    the final prompt must start with the library's own depth-1 prompt and have the registered sha256."""
    import hashlib
    from rlm.utils.prompts import ORCHESTRATOR_ADDENDUM, RLM_SYSTEM_PROMPT

    esc = lambda s: s.replace("{", "{{").replace("}", "}}")
    out = RLM_SYSTEM_PROMPT + "\n\n" + esc(ORCHESTRATOR_ADDENDUM) + "\n\n" + esc(KB_GUIDANCE[arm])
    final = out.format(custom_tools_section="")
    lib = RLM_SYSTEM_PROMPT.format(custom_tools_section="") + "\n\n" + ORCHESTRATOR_ADDENDUM
    if not final.startswith(lib + "\n\n") or hashlib.sha256(final.encode()).hexdigest() != KB_FINAL_SHA256[arm]:
        raise RuntimeError(f"arm {arm}: final prompt differs from the registered one")
    return out


'''
K2_OLD = '    elif depth == 0:\n        raise ValueError(f"unknown arm {arm!r}")\n'
K2_NEW = K2_OLD + ('    if depth == 1 and arm == "K":  # keyed batches (edit K2)\n'
                   '        kwargs.update(custom_system_prompt=kb_system_prompt(arm), orchestrator=False)\n')
K3A_OLD = '           "arm": arm if depth == 0 else oracle_arm(args),\n'
K3A_NEW = '           "arm": arm if depth == 0 or arm == "K" else oracle_arm(args),  # edit K3\n'
K3B_OLD = '"seed": seed, "arm": arm if depth == 0 else oracle_arm(args), "status": "skipped_budget"}'
K3B_NEW = '"seed": seed, "arm": arm if depth == 0 or arm == "K" else oracle_arm(args), "status": "skipped_budget"}'
K4A_OLD = 'for a in (args.arms if d == 0 else ["lib"])):'
K4A_NEW = 'for a in (args.arms if d == 0 else KB_D1_ARMS)):  # edit K4'
K4B_OLD = '(f"_{arm}" if arm_tag and depth == 0 else "")'
K4B_NEW = '(f"_{arm}" if (arm_tag and depth == 0) or arm == "K" else "")'
K5_ANCHOR = "PHASES, KAGGLE_BUDGET_S = cb_session_phases(CB_SESSION)\n"
K5_BLOCK = '''
# Keyed batches with a root (DRAFT 2026-12-02; tools/kb_build.py, edit K5). The variants differ ONLY in the line
# KB_SESSION = "...". Everything of the cb-full-d1 runner above is kept; this block replaces its phases: depth 1 only,
# arms d1 ("lib", version 26's prompt) and K on the session's half of the 40 option-H tasks x seeds 1-4 at the
# 20,000-character cut, d1 then K in every (task, seed), scored, default start guard (900 + 120 s).
KB_SESSION = "kb-1"
KB_HALVES = __HALVES__


def kb_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    """(PHASES, KAGGLE_BUDGET_S, KB_D1_ARMS) of a keyed-batches session: d1 and K on the session's half."""
    if session not in KB_HALVES:
        raise ValueError(f"unknown KB_SESSION {session!r}")
    if sorted(KB_HALVES["kb-1"] + KB_HALVES["kb-2"]) != sorted(TASK_SETS["h40"]):
        raise ValueError("the halves are not a partition of the h40 tasks")
    only = [f"oolong_{t}_d1_L20000_s{s}" + suffix for t in KB_HALVES[session] for s in (1, 2, 3, 4)
            for suffix in ("", "_K")]
    return [{"out": {"kb-1": "kb", "kb-2": "kb2"}[session], "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1",
             "arms": "L", "task_set": "h40", "no_score": False, "only": only, "reserve_s": 0}], __CAP__, ["lib", "K"]


M8B_SESSION = KB_SESSION
PHASES, KAGGLE_BUDGET_S, KB_D1_ARMS = kb_session_phases(KB_SESSION)
'''


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def kb_halves(kinds: dict) -> dict:
    """kinds: {task id: question type}. Joint order: question types in sorted order, within a type the tasks by
    sha256(KB_SALT + "\x1f" + str(task id)); task i of the joint order goes to half i % 2 (kb-1, kb-2), so the
    alternation continues across types. Returns {"kb-1": sorted ids, "kb-2": sorted ids}."""
    order = [t for k in sorted(set(kinds.values()))
             for t in sorted((t for t in kinds if kinds[t] == k), key=lambda t: sha(f"{KB_SALT}\x1f{t}"))]
    return {"kb-1": sorted(order[0::2]), "kb-2": sorted(order[1::2])}


def load_cb_build():
    path = os.path.join(HERE, "cb_build.py")
    if sha(open(path, "rb").read()) != CB_BUILD_SHA256:
        raise SystemExit("tools/cb_build.py differs from the pinned file (exit 4)")
    spec = importlib.util.spec_from_file_location("cb_build", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def library_prompts(cbb):
    """RLM_SYSTEM_PROMPT and ORCHESTRATOR_ADDENDUM from the pinned third_party/rlm/rlm/utils/prompts.py (d04208a)."""
    path = os.path.join(ROOT, "third_party", "rlm", "rlm", "utils", "prompts.py")
    src = open(path).read()
    if sha(src) != cbb.PROMPTS_SHA256:
        raise SystemExit("third_party/rlm/rlm/utils/prompts.py differs from the pinned file (exit 4)")
    start = src.index("\nRLM_SYSTEM_PROMPT = ")
    end = src.index("\n\n\n_DEFAULT_MAX_ITERATIONS")
    ns = {"textwrap": textwrap}
    exec(src[start:end], ns)
    return ns["RLM_SYSTEM_PROMPT"], ns["ORCHESTRATOR_ADDENDUM"]


def final_prompts(rlm_prompt, addendum):
    """The final system prompt of each arm, as kb_system_prompt computes it."""
    esc = lambda s: s.replace("{", "{{").replace("}", "}}")
    out = {}
    for arm, g in KB_GUIDANCE.items():
        if "{" in g or "}" in g:
            raise SystemExit("guidance with braces")
        out[arm] = (rlm_prompt + "\n\n" + esc(addendum) + "\n\n" + esc(g)).format(custom_tools_section="")
        lib = rlm_prompt.format(custom_tools_section="") + "\n\n" + addendum
        if not out[arm].startswith(lib + "\n\n") or out[arm][len(lib) + 2:] != g:
            raise SystemExit("final prompt is not the depth-1 prompt plus the guidance")
    return out


def build_text(variant: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    cbb = load_cb_build()
    t = cbb.build_text("cb-full-d1")
    if sha(t) != CB_FULL_D1_SHA256:
        raise SystemExit("the cb-full-d1 runner differs from version 26's kernel (exit 4)")
    finals = final_prompts(*library_prompts(cbb))
    k1 = (K1_BLOCK.replace("__KB_GUIDANCE__", json.dumps(KB_GUIDANCE, indent=4))
          .replace("__KB_FINAL__", json.dumps({a: sha(p) for a, p in finals.items()}, indent=4)))
    edits = [(K1_ANCHOR, k1 + K1_ANCHOR), (K2_OLD, K2_NEW), (K3A_OLD, K3A_NEW),
             (K3B_OLD, K3B_NEW), (K4A_OLD, K4A_NEW), (K4B_OLD, K4B_NEW),
             (K5_ANCHOR, K5_ANCHOR + K5_BLOCK.replace("__CAP__", str(CAP_S)).replace("__HALVES__", json.dumps(KB_HALVES)))]
    for old, new in edits:
        if t.count(old) != 1:
            raise ValueError(f"anchor occurs {t.count(old)} times, not once: {old[:60]!r}")
        t = t.replace(old, new)
    line = '\nKB_SESSION = "kb-1"\n'
    if t.count(line) != 1:
        raise ValueError("the KB_SESSION line is not unique")
    t = t.replace(line, f'\nKB_SESSION = "{variant}"\n')
    compile(t, "run_rlm.py", "exec")
    return t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="kb-1")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    cbb = load_cb_build()
    if a.all:
        finals = final_prompts(*library_prompts(cbb))
        for v in VARIANTS:
            print(v, sha(build_text(v)), "cap", CAP_S)
        for arm, p in finals.items():
            print(f"arm {arm}: final system prompt {len(p)} characters, sha256 {sha(p)}; guidance {len(KB_GUIDANCE[arm])} "
                  f"characters, sha256 {sha(KB_GUIDANCE[arm])}")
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
        meta = cbb.source_metadata()
        os.makedirs(a.out)
        open(os.path.join(a.out, "run_rlm.py"), "wb").write(data)
        with open(os.path.join(a.out, "kernel-metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
    print(f"variant {a.variant}: sha256 {h}, cap {CAP_S} s" + (f", written to {a.out}/" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
