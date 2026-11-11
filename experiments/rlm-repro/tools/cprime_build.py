"""Build the runner variants of the second-model redesign (c'): Qwen3-8B at 16K with an enforced task limit
(docs/gap1-go-stop-rules.md, "Second model, redesign (c')"; PROPOSED 2026-11-09). Local, no network, no push.

Source: the registered runner of the second-model experiment, read with `git show` from commit 2b3c65c
(experiments/rlm-repro/kernel/run_rlm.py, sha256 3d207272407ffc62..., variant "pilot"); never the working-tree kernel/.
The (c') runner = that file with the exact text edits below (each anchor must occur exactly once, else the build is
refused); the variants differ ONLY in the line CP_SESSION = "...". kernel/ and every registered variant stay unchanged.

Edits (runtime patches inside the runner; no library file is edited, CLAUDE.md rule 3):
  E1 after the line `PHASES, KAGGLE_BUDGET_S = m8b_session_phases(M8B_SESSION)`: the (c') block (CP_SESSION, the pilot
     run list of tools/cprime_pilot.json, task set "cppilot", sessions and phases, TASK_LIMIT_ON, the fixed limit text,
     enforced_task_limit()); it then sets M8B_SESSION = CP_SESSION (recorded in env.json as before) and PHASES,
     KAGGLE_BUDGET_S from cp_session_phases(). The old m8b definitions above stay in the file unused.
  E2 run_one: the context list gains enforced_task_limit(t0 + task timeout) at depth 1 (None at depth 0, where every
     sub-call is blocked anyway); at depth 1 it gates sub-calls and makes the library's timeout check use the runner's
     clock of the run.
  E3 run_one: two row fields after "subcalls_failed": subcalls_limit_blocked (counts only) and task_limit_enforced_s.
Variants: "cp-pilot" (the default written by --variant cp-pilot), "cp-main-1-of-2", "cp-main-2-of-2",
"cp-main-1-of-3", "cp-main-2-of-3", "cp-main-3-of-3", "cp-main-1-of-4" ... "cp-main-4-of-4". The sha256 of every variant is pinned in EXPECTED; a build whose
sha256 differs is refused (exit 4) unless --print-only.

Usage (from experiments/rlm-repro/): python3 -I tools/cprime_build.py <variant> --out <new folder> [--print-only]
    writes <out>/run_rlm.py and prints its sha256; --all prints the sha256 of every variant without writing.
"""
import argparse, hashlib, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SOURCE_COMMIT = "2b3c65cf93ee984234ac9e7d81e82ef062f1a267"
SOURCE_SHA256 = "3d207272407ffc627d14108e4862f4372be49085eece9e727c35563941c05fcf"
VARIANTS = ("cp-pilot", "cp-main-1-of-2", "cp-main-2-of-2", "cp-main-1-of-3", "cp-main-2-of-3", "cp-main-3-of-3",
            "cp-main-1-of-4", "cp-main-2-of-4", "cp-main-3-of-4", "cp-main-4-of-4")
EXPECTED: dict[str, str] = {  # pinned after the build of 2026-11-10; listed in the pre-registration
    "cp-pilot": "038da6e04d8aad373faff1b28ccab26adb640288b843a1f6195ed988ae781d9b",
    "cp-main-1-of-2": "e4fdae2a484ee4d32022490eb273d6c45cb10eb60646f090b0d670505652fd0b",
    "cp-main-2-of-2": "8e13295d119d736b0159fd623b7348f1ebbc7223466334a47f09b4a20f9d62b3",
    "cp-main-1-of-3": "017b87e1b9940de05a361712322920130aa613890e2a7a76654285b8ae7fb327",
    "cp-main-2-of-3": "92ea294c53969233b8cf7d2da486e68964e2f1a47b7f1aa4b295a595e7f3b597",
    "cp-main-3-of-3": "4e40fb26f51158ee72d54b0f3e986a4a0026999d8d4ca5f93d5fc603066e2945",
    "cp-main-1-of-4": "ff70d7572906182f02cc4bf45e7b119f203ab002aeb5459a9179612a9aed4152",
    "cp-main-2-of-4": "88cf2565bbb95bf7af509c97718718211c95d32475eb978611f27a34203e422a",
    "cp-main-3-of-4": "6c6345af8e31952dff03c14a1b90b75c4949546d4b0f94492bf8ba112f3a8f1c",
    "cp-main-4-of-4": "9345fe34c91551683c8860ff05511003df6fb4cceb13ba8678919570518898f1",
}

ANCHOR_E1 = "PHASES, KAGGLE_BUDGET_S = m8b_session_phases(M8B_SESSION)\n"
BLOCK_E1 = '''
# Second model, redesign (c') (PROPOSED 2026-11-09; docs/gap1-go-stop-rules.md, "Second model, redesign (c')"; not
# approved). Built by tools/cprime_build.py from the registered runner of commit 2b3c65c; the variants differ ONLY in
# the line CP_SESSION = "...". Everything of 2b3c65c is kept (model, h40, seeds, arms P / L / d1, prompts, read
# budget, max_tokens, the 900 s task timeout, R9, scorer, data rules) except:
#  - the enforced task limit (enforced_task_limit): at depth 1, once a run is past its task timeout (900 s, counted
#    from the runner's own start of the run, the clock of wall_secs), every sub-call request that reaches the LM
#    handler (llm_query, llm_query_batched, and each prompt of a batch when it is about to be sent) is answered at once
#    with TASK_LIMIT_TEXT, without calling the server. The running iteration then ends and the library's own check
#    before the next iteration (rlm/core/rlm.py:363, RLM._check_timeout) stops the run (TimeoutExceededError, counted
#    with its recorded score as before); that check is made on the same runner clock (it starts a fraction of a second
#    later in the library), so no further iteration starts after the limit. Requests already sent finish. Counts only:
#    subcalls_limit_blocked per run;
#  - the sessions below: the pilot of tools/cprime_pilot.json (7 runs) with the stress batch, cap 7,200 s; main
#    sessions over k = 2, 3 or 4 contiguous ranges of h40 (set by the pilot rule), output "m8b2/"; start guard 1,320 s in every phase (900 s + about one root call and one
#    sub-call after the limit + 120 s).
CP_SESSION = "cp-pilot"
CP_PILOT_RUNS = [  # tools/cprime_pilot.json "run_ids"
    "oolong_414040039_d0_L20000_s1_P", "oolong_414040039_d0_L20000_s1_L", "oolong_414040039_d1_L20000_s1",
    "oolong_414040054_d1_L20000_s1", "oolong_914090018_d1_L20000_s1", "oolong_614060047_d1_L20000_s1",
    "oolong_914090054_d1_L20000_s1",
]
TASK_SETS["cppilot"] = [414040039, 414040054, 914090018, 614060047, 914090054]
CP_SESSIONS = ("cp-pilot", "cp-main-1-of-2", "cp-main-2-of-2", "cp-main-1-of-3", "cp-main-2-of-3", "cp-main-3-of-3",
               "cp-main-1-of-4", "cp-main-2-of-4", "cp-main-3-of-4", "cp-main-4-of-4")
CP_START_GUARD_S = 1320
TASK_LIMIT_ON = True
TASK_LIMIT_TEXT = "Error: task time limit reached; this sub-call was not sent."


def cp_session_phases(session: str) -> tuple[list[dict], int]:
    """(PHASES, KAGGLE_BUDGET_S) of a (c') session."""
    if session == "cp-pilot":
        return [{"out": "cppilot", "configs": "20000:1", "depths": "0,1", "arms": "P,L", "task_set": "cppilot",
                 "no_score": True, "only": list(CP_PILOT_RUNS), "reserve_s": STRESS_RESERVE_S,
                 "start_guard_s": CP_START_GUARD_S},
                {"out": "cppilot_stress", "stress": True, "configs": "", "depths": "1", "arms": "P", "task_set": "cppilot",
                 "no_score": True, "reserve_s": 0}], 7200
    m = re.fullmatch(r"cp-main-([1-4])-of-([234])", session)
    if not m or int(m[1]) > int(m[2]):
        raise ValueError(f"unknown CP_SESSION {session!r}")
    lo, hi = m8b_task_ranges(int(m[2]))[int(m[1]) - 1]
    return [{"out": "m8b2", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "0,1", "arms": "P,L", "task_set": "h40",
             "task_range": f"{lo}:{hi}", "no_score": False, "reserve_s": 0, "start_guard_s": CP_START_GUARD_S}], 41400


@contextmanager
def enforced_task_limit(deadline: float | None):
    """(c') Runtime patch, sub-calls only: after `deadline` (epoch seconds) every sub-call that reaches the LM handler gets
    TASK_LIMIT_TEXT at once, without a server call. The REPL reaches the handler only through its socket
    (LMRequestHandler._handle_single / _handle_batched), while root calls use LMHandler.completion directly, so a
    thread-local flag set inside those two methods limits the gate to sub-calls. In a batch the gate is checked per
    prompt, when the prompt is about to be sent (after the handler's semaphore). A request whose prompts were all
    gated reports zero usage (no server call happened). The library's check before each iteration (RLM._check_timeout,
    rlm/core/rlm.py:492) is made on the runner's clock: when more than max_timeout has passed since the runner started
    the run (deadline - max_timeout), it is called with that elapsed time, so it raises TimeoutExceededError with the
    library's own message and partial answer; otherwise it runs unchanged. Yields {"blocked": n}; deadline None = no
    patch at all."""
    counts = {"blocked": 0}
    if deadline is None:
        yield counts
        return
    import rlm.core.lm_handler as lh
    import rlm.core.rlm as rc
    from rlm.core.types import ModelUsageSummary

    local = threading.local()
    lock = threading.Lock()
    orig = {"get": lh.LMHandler.get_client, "hs": lh.LMRequestHandler._handle_single,
            "hb": lh.LMRequestHandler._handle_batched, "ct": rc.RLM._check_timeout}

    def gated() -> bool:
        if time.time() < deadline:
            local.sent = getattr(local, "sent", 0) + 1
            return False
        with lock:
            counts["blocked"] += 1
        return True

    class _Gate:
        def __init__(self, client):
            self._client = client

        def __getattr__(self, name):
            return getattr(self._client, name)

        def completion(self, prompt, *a, **k):
            return TASK_LIMIT_TEXT if gated() else self._client.completion(prompt, *a, **k)

        async def acompletion(self, prompt, *a, **k):
            return TASK_LIMIT_TEXT if gated() else await self._client.acompletion(prompt, *a, **k)

        def get_last_usage(self):
            if not getattr(local, "sent", 0):
                return ModelUsageSummary(total_calls=0, total_input_tokens=0, total_output_tokens=0)
            return self._client.get_last_usage()

    def get_client(self, model=None, depth=0):
        c = orig["get"](self, model, depth)
        return _Gate(c) if getattr(local, "sub", False) else c

    def wrap(name):
        def handler(self, *a, **k):
            local.sub, local.sent = True, 0
            try:
                return orig[name](self, *a, **k)
            finally:
                local.sub = False
        return handler

    def check_timeout(self, iteration, time_start):
        if self.max_timeout is not None:
            elapsed = time.time() - (deadline - self.max_timeout)  # the runner's clock of the run
            if elapsed > self.max_timeout:
                return orig["ct"](self, iteration, time.perf_counter() - elapsed)
        return orig["ct"](self, iteration, time_start)

    lh.LMHandler.get_client = get_client
    lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched = wrap("hs"), wrap("hb")
    rc.RLM._check_timeout = check_timeout
    try:
        yield counts
    finally:
        lh.LMHandler.get_client = orig["get"]
        lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched = orig["hs"], orig["hb"]
        rc.RLM._check_timeout = orig["ct"]


M8B_SESSION = CP_SESSION
PHASES, KAGGLE_BUDGET_S = cp_session_phases(CP_SESSION)
'''
ANCHOR_E2 = "            subcall_timeouts():\n        rlm = RLM(**kwargs)\n"
NEW_E2 = ("            subcall_timeouts(), \\\n"
          "            enforced_task_limit(t0 + args.task_timeout if depth == 1 and TASK_LIMIT_ON else None) as limit_counts:\n"
          "        rlm = RLM(**kwargs)\n")
ANCHOR_E3 = '    row["subcalls_failed"] = sum(c.get("failed", 0) for c in row["subcall_records"])\n'
NEW_E3 = ANCHOR_E3 + (
    '    row["subcalls_limit_blocked"] = limit_counts["blocked"]  # (c\'): answered by the enforced limit (also in failed)\n'
    '    row["task_limit_enforced_s"] = args.task_timeout if depth == 1 and TASK_LIMIT_ON else None\n')


def source_text() -> str:
    p = subprocess.run(["git", "-C", ROOT, "show", f"{SOURCE_COMMIT}:experiments/rlm-repro/kernel/run_rlm.py"],
                       capture_output=True)
    if p.returncode:
        raise SystemExit("cannot read the registered runner from git (exit 3)")
    if hashlib.sha256(p.stdout).hexdigest() != SOURCE_SHA256:
        raise SystemExit("the registered runner's sha256 differs (exit 4)")
    return p.stdout.decode()


def build_text(variant: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    t = source_text()
    for anchor in (ANCHOR_E1, ANCHOR_E2, ANCHOR_E3):
        if t.count(anchor) != 1:
            raise ValueError(f"anchor occurs {t.count(anchor)} times, not once: {anchor[:50]!r}")
    if "from contextlib import contextmanager" not in t and "import contextlib" not in t:
        raise ValueError("the runner does not import contextmanager")
    t = t.replace(ANCHOR_E1, ANCHOR_E1 + BLOCK_E1)
    t = t.replace(ANCHOR_E2, NEW_E2).replace(ANCHOR_E3, NEW_E3)
    line = '\nCP_SESSION = "cp-pilot"\n'
    if t.count(line) != 1:
        raise ValueError("the CP_SESSION line is not unique")
    return t.replace(line, f'\nCP_SESSION = "{variant}"\n')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="cp-pilot")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        for v in VARIANTS:
            print(v, hashlib.sha256(build_text(v).encode()).hexdigest())
        return 0
    data = build_text(a.variant).encode()
    sha = hashlib.sha256(data).hexdigest()
    if EXPECTED and EXPECTED.get(a.variant) != sha and not a.print_only:
        print(f"sha256 {sha} differs from the pinned {EXPECTED.get(a.variant)}"); return 4
    if a.out:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}"); return 2
        os.makedirs(a.out)
        open(os.path.join(a.out, "run_rlm.py"), "wb").write(data)
    print(f"variant {a.variant}: sha256 {sha}" + (f", written to {a.out}/run_rlm.py" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
