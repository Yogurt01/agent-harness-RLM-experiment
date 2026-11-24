"""Build the runner variants of the clean depth-0 baseline (family "clean baseline"; PROPOSED 2026-11-25;
docs/gap1-go-stop-rules.md, "Clean depth-0 baseline"). Local, no network, no push.

Source: the registered runner of commit 5015be1 (experiments/rlm-repro/kernel/run_rlm.py, sha256 a54e461d0b7376de...,
read with `git show`; never the working-tree kernel/). Its session line M8B_SESSION = "b131k" keeps what v5 and Step A
used: Qwen3-4B-Instruct-2507 at cdbee75..., R9 off (client timeout 600 s, the library's 300 s socket timeout), no
thinking control, the depth-1 patches R4-R8, 12 iterations, 900 s task timeout, root / sub-call max_tokens 2,048 /
1,024, sampling, the 16K trec_coarse shard of task set h40 (validation-00003, sha256 checked, mismatch fatal), the
arm-L prompt and the scorer. The fixed text edits below (each anchor must occur exactly once, else the build is
refused); kernel/ and every registered variant stay unchanged; no library file is edited (CLAUDE.md rule 3):
  E0  MAX_MODEL_LEN 32768 (as v5 and Step A; "b131k" set 65536). The line precedes start_vllm, whose default is bound at
      definition.
  E1  definitions before truncation_limit: the arm-L0 deletion lists (L0_DELETE_TEMPLATE from the library's
      RLM_SYSTEM_PROMPT, L0_DELETE_ADDENDUM from ORCHESTRATOR_ADDENDUM: only the text tied to sub-calls; general
      advice is kept verbatim), l0_system_prompt() (applies them, checks every
      deletion occurs exactly once, the final prompt's sha256 L0_FINAL_SHA256 and that L0_FORBIDDEN finds nothing; any
      failure aborts the run), no_subcall_functions() (runtime patch: LocalREPL.setup and _restore_scaffold drop
      llm_query, llm_query_batched, rlm_query and rlm_query_batched from the REPL globals) and subcall_name_errors()
      (process counts: code blocks and iterations whose stderr holds "NameError: name '<one of the four>' is not
      defined").
  E2  run_one: arm L0 = custom_system_prompt l0_system_prompt(), orchestrator=False.
  E3  run_one: the metadata sentence removal of arm P' also for L0; no_subcall_functions for L0.
  E4  run_one: the L0 rows add subcall_name_errors() (counts only).
  E5  after `PHASES, KAGGLE_BUDGET_S = m8b_session_phases(M8B_SESSION)`: the cb block (CB_SESSION, the determinism
      samples of tools/cb_runs.json, cb_session_phases()); it sets M8B_SESSION = CB_SESSION (recorded in env.json) and
      PHASES, KAGGLE_BUDGET_S. Every constant set from M8B_SESSION above it keeps its "b131k" value.
Variants (differ ONLY in the line CB_SESSION = "..."):
  "cb-main"       the session: 10 L + 10 d1 sampled runs and the 160 L0 runs; output "cb/"; cap CAP_MAIN.
  "cb-full-d1"    the registered fallback after a failed d1 sample: all 160 d1 runs and the 160 L0 runs; output "cb2/";
                  cap 41,400 s.
  "cb-full-d1-L"  the fallback after a failed L sample: d1, L and L0 (160 each); output "cb2/"; cap 41,400 s.
One phase per session: configs "20000:1,...,20000:4", depths 0 and 1, arms "L,L0", task set h40, scored, run list as
above (the worker keeps its task-major order: per task and seed L, L0, then d1), default start guard (900 + 120 s).
The sha256 of every variant is pinned in EXPECTED; a build whose sha256 differs is refused (exit 4) unless --print-only.
--out writes <out>/run_rlm.py and <out>/kernel-metadata.json (the metadata of commit 5015be1, checked: kernel
bnnguynhu/rlm-feasibility, private, GPU T4, internet on, no sources).

Usage (from experiments/rlm-repro/): python3 -I -B tools/cb_build.py <variant> [--out <new folder>] [--print-only]
    --all prints the sha256 of every variant without writing. Push (only with the project lead's approval):
    kaggle kernels push -p <out> --accelerator NvidiaTeslaT4 --timeout <cap of the variant>
"""
import argparse, hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SOURCE_COMMIT = "5015be101417c372d85293e222232ee848f12b82"
SOURCE_SHA256 = "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241"
VARIANTS = ("cb-main", "cb-full-d1", "cb-full-d1-L")
CAP_MAIN, CAP_FULL = 28800, 41400
CAPS = {"cb-main": CAP_MAIN, "cb-full-d1": CAP_FULL, "cb-full-d1-L": CAP_FULL}
PROMPTS_SHA256 = "579c8ef220739f691d3896257b8289eec7e7b634fe473f41dea4adb83560b47e"  # rlm/utils/prompts.py at d04208a
L0_FINAL_SHA256 = "1638694f9c02a7c17491d066b3dc7aeba1ceafccfdc28553b0e50816dc566af5"  # 2,250 characters
EXPECTED: dict[str, str] = {  # pinned after the build of 2026-11-25; listed in the pre-registration
    "cb-main": "1005c3c395ea063b8c3d8574fdc66784ecf319983f35c97d1717a20146a2326e",
    "cb-full-d1": "00ce2b9d163ff7062bbd6e1d67a7bca672aa4859205de5d3f742d6ab19a2e003",
    "cb-full-d1-L": "606baf6ccd313db0ea5c6ade620e16c5a1ebcf64551a7e19a26767b14bcf90de",
}
METADATA = {"id": "bnnguynhu/rlm-feasibility", "title": "RLM Feasibility", "code_file": "run_rlm.py", "language": "python",
            "kernel_type": "script", "is_private": "true", "enable_gpu": "true", "enable_tpu": "false",
            "enable_internet": "true", "machine_shape": "NvidiaTeslaT4", "dataset_sources": [], "competition_sources": [],
            "kernel_sources": [], "model_sources": []}

E0_OLD = 'MAX_MODEL_LEN = 65536 if M8B_SESSION == "b131k" else 32768\n'
E0_NEW = ('MAX_MODEL_LEN = 32768  # clean depth-0 baseline (tools/cb_build.py, edit E0): as v5 and Step A ("b131k" set '
          '65536)\n')

E1_ANCHOR = "@contextmanager\ndef truncation_limit(limit: int):\n"
E1_BLOCK = r'''# Clean depth-0 baseline (PROPOSED 2026-11-25; docs/gap1-go-stop-rules.md, "Clean depth-0 baseline"; tools/cb_build.py,
# edit E1). Arm L0 = arm L's prompt (the library's RLM_SYSTEM_PROMPT + ORCHESTRATOR_ADDENDUM, as at depth 1) with every
# passage about sub-calls deleted (the fixed lists below; nothing is added or reworded), the metadata sentence of arm P'
# removed, and a REPL without llm_query, llm_query_batched, rlm_query and rlm_query_batched. Everything else of arm L is
# kept byte for byte. The lists are applied to the installed library's text at run time; a missing or repeated passage,
# a different final prompt (L0_FINAL_SHA256) or a remaining sub-call term (L0_FORBIDDEN) aborts the run.
L0_DELETE_TEMPLATE = (  # from RLM_SYSTEM_PROMPT (rlm/utils/prompts.py:125-143 at RLM_COMMIT), in this order
    "a Recursive Language Model (RLM): ",
    ", which has access to LLM calls as a function",
    "- `llm_query(prompt: str, model: str | None = None) -> str`: a single sub-LLM completion. Use for extraction, "
    "summarization, or Q&A over a chunk of text. Sub-LLM context window ≈ 500K chars.\n"
    "- `llm_query_batched(prompts: list[str], model=None) -> list[str]`: concurrently call several LLM calls in parallel "
    "over a list of prompts; same order out as in.\n"
    "- `rlm_query(prompt, model=None)` / `rlm_query_batched(prompts, model=None)`: recursive RLM sub-calls. Fall back to "
    "`llm_query` / `llm_query_batched` when recursion is disabled.\n",
    ", so for longer payloads slice `context` and pass slices through `llm_query` rather than `print`-ing them whole",
)
L0_DELETE_ADDENDUM = (  # from ORCHESTRATOR_ADDENDUM (rlm/utils/prompts.py:147-205): paragraph 1, two clauses of
    # paragraph 2, the sub-call parts of paragraph 3 (its general advice is kept verbatim: "Your own context window is
    # small.", the parenthesis on reading a passage directly when a keyword or regex search already pins the answer, and
    # "Long REPL stdout pollutes history the same way raw `context` does."), and paragraphs 4-6 with their separators.
    # "Aggregate the small results back in the REPL." is deleted: it closes the advice to push work into llm_query calls,
    # so its "small results" are the sub-call results.
    "As an RLM, you should act as an orchestrator, not a solver.\n\n",
    "sub-LLM / ",
    " and which sub-LLM call (if any) it issues",
    " Push every long-context operation that would not fit comfortably in your own working window \u2014 reading, "
    "summarizing, classifying, verifying, answering sub-questions, even recapping your own progress \u2014 into "
    "`llm_query` / `llm_query_batched` calls instead of pulling that text into your own message stream.",
    " \u2014 sub-LMs are for when the raw text won't fit or the question needs semantic interpretation",
    ": if you want a recap, ask `llm_query` for a 1\u20132 sentence summary and `print` only that",
    " Aggregate the small results back in the REPL.",
    "__ADDENDUM_TAIL__",
)
L0_FINAL_SHA256 = "__L0_FINAL_SHA256__"  # the final L0 system prompt (after the library's .format())
L0_FORBIDDEN = re.compile(r"llm_query|rlm_query|sub-?\s?llms?|sub-?\s?lms?\b|sub-?\s?calls?|llm calls?|recursi|\brlms?\b|"
                          r"orchestrat|delegat|batched|sub-?\s?models?", re.I)
SUBCALL_NAMES = ("llm_query", "llm_query_batched", "rlm_query", "rlm_query_batched")
SUBCALL_NAME_ERROR = re.compile(r"NameError: name '(?:llm_query|llm_query_batched|rlm_query|rlm_query_batched)' is not "
                                r"defined")


def l0_system_prompt() -> str:
    """Arm L0's system prompt, as passed to RLM(custom_system_prompt=...) with orchestrator=False (the library then
    applies .format(custom_tools_section="") as for arm L)."""
    import hashlib
    from rlm.utils.prompts import ORCHESTRATOR_ADDENDUM, RLM_SYSTEM_PROMPT

    t, a = RLM_SYSTEM_PROMPT, ORCHESTRATOR_ADDENDUM
    for part, dels in ((0, L0_DELETE_TEMPLATE), (1, L0_DELETE_ADDENDUM)):
        for old in dels:
            s = t if part == 0 else a
            if s.count(old) != 1:
                raise RuntimeError("arm L0: a passage to delete is missing or repeated")
            if part == 0:
                t = t.replace(old, "", 1)
            else:
                a = a.replace(old, "", 1)
    if "{" in a or "}" in a:
        raise RuntimeError("arm L0: braces in the addendum part")
    out = t + "\n\n" + a
    final = out.format(custom_tools_section="")
    if hashlib.sha256(final.encode()).hexdigest() != L0_FINAL_SHA256 or L0_FORBIDDEN.search(final):
        raise RuntimeError("arm L0: final prompt differs from the registered one")
    return out


@contextmanager
def no_subcall_functions(enabled: bool):
    """Arm L0: the REPL defines none of SUBCALL_NAMES (runtime patch of LocalREPL.setup and _restore_scaffold; no library
    file is edited). A name the model defines itself stays in its own namespace."""
    from rlm.environments.local_repl import LocalREPL

    orig_setup, orig_restore = LocalREPL.setup, LocalREPL._restore_scaffold

    def drop(self):
        for n in SUBCALL_NAMES:
            self.globals.pop(n, None)

    def setup(self, *a, **k):
        r = orig_setup(self, *a, **k)
        drop(self)
        return r

    def restore(self, *a, **k):
        r = orig_restore(self, *a, **k)
        drop(self)
        return r

    if enabled:
        LocalREPL.setup, LocalREPL._restore_scaffold = setup, restore
    try:
        yield
    finally:
        LocalREPL.setup, LocalREPL._restore_scaffold = orig_setup, orig_restore


def subcall_name_errors(traj: dict | None) -> dict:
    """Arm L0 process counts: REPL code blocks (and iterations) whose stderr reports a call of an undefined sub-call
    function. Counts only."""
    blocks = iters = 0
    for it in (traj or {}).get("iterations", []):
        hit = 0
        for cb in it.get("code_blocks", []):
            if SUBCALL_NAME_ERROR.search((cb.get("result") or {}).get("stderr") or ""):
                blocks += 1
                hit = 1
        iters += hit
    return {"subcall_name_error_blocks": blocks, "subcall_name_error_iters": iters}


'''

E2_OLD = "        kwargs.update(orchestrator=False)  # library default prompt without ORCHESTRATOR_ADDENDUM\n"
E2_NEW = E2_OLD + ('    elif depth == 0 and arm == "L0":  # clean depth-0 baseline (edit E2)\n'
                   "        kwargs.update(custom_system_prompt=l0_system_prompt(), orchestrator=False)\n")
E3_OLD = ('            metadata_without_subcall_sentence(depth == 0 and arm == "Pc"), root_call_log(depth == 0) as '
          'root_calls, \\\n')
E3_NEW = ('            metadata_without_subcall_sentence(depth == 0 and arm in ("Pc", "L0")), '
          'no_subcall_functions(depth == 0 and arm == "L0"), \\\n'
          "            root_call_log(depth == 0) as root_calls, \\\n")
E4_OLD = "    row.update(think_tag_counts(logger.get_trajectory()))\n"
E4_NEW = E4_OLD + ('    if depth == 0 and arm == "L0":  # edit E4: counts only\n'
                   "        row.update(subcall_name_errors(logger.get_trajectory()))\n")

E5_ANCHOR = "PHASES, KAGGLE_BUDGET_S = m8b_session_phases(M8B_SESSION)\n"
E5_BLOCK = '''
# Clean depth-0 baseline (PROPOSED 2026-11-25; docs/gap1-go-stop-rules.md, "Clean depth-0 baseline"). Built by
# tools/cb_build.py from the registered runner of commit 5015be1; the variants differ ONLY in the line CB_SESSION = "...".
# Everything of 5015be1 as set by M8B_SESSION = "b131k" above is kept except MAX_MODEL_LEN (32768, edit E0); new: arm
# L0 (edits E1-E4) and this session block. Depth 0 arms L (sampled runs only) and L0, depth 1 (sampled runs only), the
# 40 option-H tasks x seeds 1-4 at the 20,000-character cut, scored, default start guard (900 + 120 s).
CB_SESSION = "cb-main"
CB_SESSIONS = ("cb-main", "cb-full-d1", "cb-full-d1-L")
CB_SAMPLE_L = __SAMPLE_L__  # tools/cb_runs.json "determinism_sample_L"
CB_SAMPLE_D1 = __SAMPLE_D1__  # tools/cb_runs.json "determinism_sample_d1"


def cb_runs(depth: int, suffix: str = "") -> list[str]:
    """All 160 run ids of one condition of task set h40 (seeds 1-4, cut 20,000)."""
    return [f"oolong_{t}_d{depth}_L20000_s{s}{suffix}" for t in TASK_SETS["h40"] for s in (1, 2, 3, 4)]


def cb_session_phases(session: str) -> tuple[list[dict], int]:
    """(PHASES, KAGGLE_BUDGET_S) of a clean-baseline session."""
    if session == "cb-main":
        only, out, cap = list(CB_SAMPLE_L) + list(CB_SAMPLE_D1) + cb_runs(0, "_L0"), "cb", __CAP_MAIN__
    elif session == "cb-full-d1":
        only, out, cap = cb_runs(0, "_L0") + cb_runs(1), "cb2", __CAP_FULL__
    elif session == "cb-full-d1-L":
        only, out, cap = cb_runs(0, "_L") + cb_runs(0, "_L0") + cb_runs(1), "cb2", __CAP_FULL__
    else:
        raise ValueError(f"unknown CB_SESSION {session!r}")
    return [{"out": out, "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "0,1", "arms": "L,L0",
             "task_set": "h40", "no_score": False, "only": only, "reserve_s": 0}], cap


M8B_SESSION = CB_SESSION
PHASES, KAGGLE_BUDGET_S = cb_session_phases(CB_SESSION)
'''


def source_text() -> str:
    p = subprocess.run(["git", "-C", ROOT, "show", f"{SOURCE_COMMIT}:experiments/rlm-repro/kernel/run_rlm.py"],
                       capture_output=True)
    if p.returncode:
        raise SystemExit("cannot read the registered runner from git (exit 3)")
    if hashlib.sha256(p.stdout).hexdigest() != SOURCE_SHA256:
        raise SystemExit("the registered runner's sha256 differs (exit 4)")
    return p.stdout.decode()


def source_metadata() -> dict:
    p = subprocess.run(["git", "-C", ROOT, "show", f"{SOURCE_COMMIT}:experiments/rlm-repro/kernel/kernel-metadata.json"],
                       capture_output=True)
    if p.returncode or json.loads(p.stdout) != METADATA:
        raise SystemExit("kernel-metadata.json of the registered commit differs from the expected content (exit 4)")
    return METADATA


def addendum_tail() -> str:
    """Paragraphs 4-6 of ORCHESTRATOR_ADDENDUM with the separator before each, read from the pinned library file
    third_party/rlm/rlm/utils/prompts.py (d04208a; sha256 PROMPTS_SHA256), so the built runner holds the literal text;
    the runner checks every deletion again against the installed library at run time."""
    path = os.path.join(ROOT, "third_party", "rlm", "rlm", "utils", "prompts.py")
    ns: dict = {}
    src = open(path).read()
    if hashlib.sha256(src.encode()).hexdigest() != PROMPTS_SHA256:
        raise SystemExit("third_party/rlm/rlm/utils/prompts.py differs from the pinned file (exit 4)")
    start = src.index("ORCHESTRATOR_ADDENDUM = ")
    end = src.index("\n\n\n_DEFAULT_MAX_ITERATIONS")
    exec(src[start:end], ns)
    paras = ns["ORCHESTRATOR_ADDENDUM"].split("\n\n")
    if len(paras) != 6:
        raise SystemExit("ORCHESTRATOR_ADDENDUM: expected 6 paragraphs")
    return "\n\n" + "\n\n".join(paras[3:])


def block_e1(final_sha: str) -> str:
    return E1_BLOCK.replace('"__ADDENDUM_TAIL__"', repr(addendum_tail())).replace("__L0_FINAL_SHA256__", final_sha)


def block_e5() -> str:
    runs = json.load(open(os.path.join(HERE, "cb_runs.json")))
    l, d1 = runs["determinism_sample_L"], runs["determinism_sample_d1"]
    if len(l) != 10 or len(d1) != 10 or not all(x.endswith("_L") for x in l) or any("_d0_" in x for x in d1):
        raise SystemExit("tools/cb_runs.json: the samples are not 10 L + 10 d1")
    fmt = lambda xs: "[\n    " + ",\n    ".join(json.dumps(x) for x in xs) + ",\n]"
    return (E5_BLOCK.replace("__SAMPLE_L__", fmt(l)).replace("__SAMPLE_D1__", fmt(d1))
            .replace("__CAP_MAIN__", str(CAP_MAIN)).replace("__CAP_FULL__", str(CAP_FULL)))


def build_text(variant: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    t = source_text()
    for old, new in ((E0_OLD, E0_NEW), (E1_ANCHOR, block_e1(L0_FINAL_SHA256) + E1_ANCHOR), (E2_OLD, E2_NEW),
                     (E3_OLD, E3_NEW), (E4_OLD, E4_NEW), (E5_ANCHOR, E5_ANCHOR + block_e5())):
        if t.count(old) != 1:
            raise ValueError(f"anchor occurs {t.count(old)} times, not once: {old[:60]!r}")
        t = t.replace(old, new)
    line = '\nCB_SESSION = "cb-main"\n'
    if t.count(line) != 1:
        raise ValueError("the CB_SESSION line is not unique")
    return t.replace(line, f'\nCB_SESSION = "{variant}"\n')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="cb-main")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        for v in VARIANTS:
            print(v, hashlib.sha256(build_text(v).encode()).hexdigest(), "cap", CAPS[v])
        return 0
    data = build_text(a.variant).encode()
    sha = hashlib.sha256(data).hexdigest()
    if EXPECTED.get(a.variant) != sha and not a.print_only:
        print(f"sha256 {sha} differs from the pinned {EXPECTED.get(a.variant)}")
        return 4
    if a.out:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}")
            return 2
        meta = source_metadata()
        os.makedirs(a.out)
        open(os.path.join(a.out, "run_rlm.py"), "wb").write(data)
        with open(os.path.join(a.out, "kernel-metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
    print(f"variant {a.variant}: sha256 {sha}, cap {CAPS[a.variant]} s" + (f", written to {a.out}/" if a.out else ""))
    if a.out:
        print(f"push (only with the project lead's approval): kaggle kernels push -p {a.out} --accelerator NvidiaTeslaT4 "
              f"--timeout {CAPS[a.variant]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
