"""Build the runner variants of the amended read-budget sessions (docs/gap1-go-stop-rules.md, "Amendment (2026-11-13):
enforced depth-1 limit and data rules after session 1"). Local, no network, no push.

Source: the registered variant rb-1-of-2 (tools/rb_build.py build_text("rb-1-of-2"), itself from the runner of commit
5015be1; sha256 178bbb52002785c9... checked here). The amended runner = that text with three exact edits (each anchor must
occur exactly once, else the build is refused); the variants differ ONLY in the line RBA_SESSION = "...". No library or
kernel file is edited (CLAUDE.md rule 3).
  E1 after the line `PHASES, KAGGLE_BUDGET_S = rb_session_phases(RB_SESSION)`: the amendment block (RBA_SESSION, the run
     lists of tools/rba_runs.json, DEPTH1_LIMIT_S = 5400, depth1_subcall_limit(), rba_session_phases()); it then sets
     M8B_SESSION = RBA_SESSION (recorded in env.json) and PHASES, KAGGLE_BUDGET_S = rba_session_phases(RBA_SESSION).
  E2 run_one: the context list gains depth1_subcall_limit(t0 + DEPTH1_LIMIT_S) at depth 1 (None at depth 0: no patch).
     t0 is the assignment that also gives wall_secs.
  E3 run_one: two row fields after "subcalls_failed": subcalls_limit_blocked (count) and depth1_limit_s (5400 at depth 1,
     None at depth 0).
The limit gates sub-calls only. The library's own timeout (max_timeout = the 900 s task timeout, checked by
RLM._check_timeout between iterations on the library's clock) is NOT patched: it acts exactly as in the reference runs.
Variants: "rba-1-of-2", "rba-2-of-2" (from tools/rba_runs.json); sha256 pinned in EXPECTED; a build whose sha256 differs is
refused (exit 4) unless --print-only.

Usage (from experiments/rlm-repro/): python3 -I tools/rba_build.py <variant> --out <new folder> [--print-only] | --all
"""
import argparse, hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_VARIANT, BASE_SHA256 = "rb-1-of-2", "178bbb52002785c9660c07fddff538ab814692d6591a07e6acacdb6052ad677a"
EXPECTED: dict[str, str] = {  # pinned after the build of 2026-11-13; listed in the amendment
    "rba-1-of-2": "d6a5f8d6041a9ac5278341cde49a920d9c1edcb5ea58bc24a46cc7961a388c43",
    "rba-2-of-2": "38562a174831f88134fcfbc65b25c989371a271a60a9f36d450ce27dd30a3c75",
}


def variants():
    return tuple(s["name"] for s in json.load(open(os.path.join(HERE, "rba_runs.json")))["sessions"])


ANCHOR_E1 = "PHASES, KAGGLE_BUDGET_S = rb_session_phases(RB_SESSION)\n"
BLOCK_E1 = '''
# Amendment (2026-11-13; docs/gap1-go-stop-rules.md, "Amendment (2026-11-13): enforced depth-1 limit and data rules after
# session 1"). Built by tools/rba_build.py from variant rb-1-of-2; the variants differ ONLY in the line RBA_SESSION = "...".
# Everything of rb-1-of-2 is kept (model, 65536, R9 off, shard, prompts, patches, cuts, the 900 s task timeout and the
# library's own check of it, scorer) except:
#  - the depth-1 sub-call limit (depth1_subcall_limit): at depth 1, once a run is past DEPTH1_LIMIT_S = 5,400 s on the
#    runner's clock of the run (the clock of wall_secs), every sub-call request that reaches the LM handler (llm_query,
#    llm_query_batched, and each prompt of a batch when it is about to be sent) is answered at once with
#    DEPTH1_LIMIT_TEXT, without calling the server. Requests already sent finish. The library's timeout and its check
#    between iterations are not touched. Depth 0: no patch. Counts only: subcalls_limit_blocked per run;
#  - the sessions: the runs without a row after session 1, in the registered order, split as in tools/rba_runs.json;
#    task range 0:40 (the run list selects the runs); start guard 6,000 s; output "rb/".
RBA_SESSION = "__FIRST__"
RBA_RUNS = __RUNS__
RBA_SESSIONS = tuple(RBA_RUNS)
RBA_START_GUARD_S = 6000
DEPTH1_LIMIT_S = 5400
DEPTH1_LIMIT_TEXT = "Error: depth-1 time limit reached; this sub-call was not sent."


def rba_session_phases(session: str) -> tuple[list[dict], int]:
    """(PHASES, KAGGLE_BUDGET_S) of an amended read-budget session."""
    if session not in RBA_RUNS:
        raise ValueError(f"unknown RBA_SESSION {session!r}")
    return [{"out": "rb", "configs": "2000:1,2000:2,2000:3,2000:4,20000:1,20000:2,20000:3,20000:4", "depths": "0,1",
             "arms": "L", "task_set": "h131k", "task_range": "0:40", "no_score": False, "only": list(RBA_RUNS[session]),
             "reserve_s": 0, "start_guard_s": RBA_START_GUARD_S}], 41400


@contextmanager
def depth1_subcall_limit(deadline: float | None):
    """Runtime patch, sub-calls only: after `deadline` (epoch seconds) every sub-call that reaches the LM handler gets
    DEPTH1_LIMIT_TEXT at once, without a server call. The REPL reaches the handler only through its socket
    (LMRequestHandler._handle_single / _handle_batched), while root calls use LMHandler.completion directly, so a
    thread-local flag set inside those two methods limits the gate to sub-calls. In a batch the gate is checked per
    prompt, when the prompt is about to be sent (after the handler's semaphore). A request whose prompts were all gated
    reports zero usage. RLM._check_timeout is not patched. Yields {"blocked": n}; deadline None = no patch at all."""
    counts = {"blocked": 0}
    if deadline is None:
        yield counts
        return
    import rlm.core.lm_handler as lh
    from rlm.core.types import ModelUsageSummary

    local = threading.local()
    lock = threading.Lock()
    orig = {"get": lh.LMHandler.get_client, "hs": lh.LMRequestHandler._handle_single,
            "hb": lh.LMRequestHandler._handle_batched}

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
            return DEPTH1_LIMIT_TEXT if gated() else self._client.completion(prompt, *a, **k)

        async def acompletion(self, prompt, *a, **k):
            return DEPTH1_LIMIT_TEXT if gated() else await self._client.acompletion(prompt, *a, **k)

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

    lh.LMHandler.get_client = get_client
    lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched = wrap("hs"), wrap("hb")
    try:
        yield counts
    finally:
        lh.LMHandler.get_client = orig["get"]
        lh.LMRequestHandler._handle_single, lh.LMRequestHandler._handle_batched = orig["hs"], orig["hb"]


M8B_SESSION = RBA_SESSION
PHASES, KAGGLE_BUDGET_S = rba_session_phases(RBA_SESSION)
'''
ANCHOR_E2 = "            (subcall_timeouts() if R9_ON else nullcontext()):\n        rlm = RLM(**kwargs)\n"
NEW_E2 = ("            (subcall_timeouts() if R9_ON else nullcontext()), \\\n"
          "            depth1_subcall_limit(t0 + DEPTH1_LIMIT_S if depth == 1 else None) as limit_counts:\n"
          "        rlm = RLM(**kwargs)\n")
ANCHOR_E3 = '    row["subcalls_failed"] = sum(c.get("failed", 0) for c in row["subcall_records"])\n'
NEW_E3 = ANCHOR_E3 + (
    '    row["subcalls_limit_blocked"] = limit_counts["blocked"]  # amendment: answered by the depth-1 limit (also in failed)\n'
    '    row["depth1_limit_s"] = DEPTH1_LIMIT_S if depth == 1 else None\n')


def base_text() -> str:
    spec = importlib.util.spec_from_file_location("rb_build", os.path.join(HERE, "rb_build.py"))
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    t = rb.build_text(BASE_VARIANT)
    if hashlib.sha256(t.encode()).hexdigest() != BASE_SHA256:
        raise SystemExit("the registered variant rb-1-of-2 differs (exit 4)")
    return t


def block() -> str:
    sess = json.load(open(os.path.join(HERE, "rba_runs.json")))["sessions"]
    runs = "{\n" + "".join(f"    {json.dumps(s['name'])}: [\n" + "".join(f"        {json.dumps(x)},\n" for x in s["run_ids"]) + "    ],\n"
                           for s in sess) + "}"
    return BLOCK_E1.replace("__FIRST__", sess[0]["name"]).replace("__RUNS__", runs)


def build_text(variant: str) -> str:
    vs = variants()
    if variant not in vs:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(vs)}")
    t = base_text()
    for anchor in (ANCHOR_E1, ANCHOR_E2, ANCHOR_E3):
        if t.count(anchor) != 1:
            raise ValueError(f"anchor occurs {t.count(anchor)} times, not once: {anchor[:50]!r}")
    for need in ("from contextlib import contextmanager", "\nimport threading\n", "\nimport time\n"):
        if need not in t:
            raise ValueError(f"the runner lacks {need.strip()!r}")
    b = block()
    t = t.replace(ANCHOR_E1, ANCHOR_E1 + b).replace(ANCHOR_E2, NEW_E2).replace(ANCHOR_E3, NEW_E3)
    line = f'\nRBA_SESSION = "{vs[0]}"\n'
    if t.count(line) != 1:
        raise ValueError("the RBA_SESSION line is not unique")
    return t.replace(line, f'\nRBA_SESSION = "{variant}"\n')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        for v in variants():
            print(v, hashlib.sha256(build_text(v).encode()).hexdigest())
        return 0
    data = build_text(a.variant).encode()
    sha = hashlib.sha256(data).hexdigest()
    if EXPECTED.get(a.variant) != sha and not a.print_only:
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
