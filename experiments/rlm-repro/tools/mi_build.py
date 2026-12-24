"""Build the kernels of "Missing-information plan" (arm MI, control arm NEU; design docs/mi-design.md, DRAFT
registration docs/mi.md; NOT APPROVED, no kernel is pushed).

Arm MI = B1' (the library prompt in the B1 re-run runner) + one change: the root's first turn message (turn 1 only)
gets one fixed paragraph, MI_TEXT, asking the root to begin its reply with a short plan of the information the answer
depends on, whether each piece is known or missing, and where in the context it may be. The text names no benchmark, no
reading strategy and no sub-call; how the root gets a missing piece is left to the root. Arm NEU = B1' + NEU_TEXT at
the same position: a neutral paragraph of the same length (within 5%) with no instruction (descriptive control for the
effect of any added text; results/so-delegation.md). Every depth-1 run also records the vLLM usage of every model call
(root and sub-calls; the compute budget of docs/mi-design.md §4); the meter reads the responses only.

Bases (pinned by sha256 through tools/so_build.base_text; no library file and no registered tool is edited):
  OO  the b1r-s12 runner text, for OOLONG S1 and S-NIAH kernels;
  CQ  the cg-b2-codeqa runner text + edits R1-R3 of tools/b1r_build.py (arm B1R = the library prompt), for CodeQA.
Edits (each anchor must occur exactly once, else the build is refused):
  M1  before run_one: the MI block (MI_SRC: texts, mi_turn1, usage_meter);
  M2  CG_ARMS gets "MI" and "NEU" (row label, run-id suffix and passive coverage records as B1R; library prompt kept);
  M3  run_one: mi_turn1(arm) and usage_meter(depth == 1) entered after coverage_gate;
  M4  run_one: the row gets "mi" (arm text, texts sha256, insertions) and "usage_live" (counts only);
  M5  after the session line: the MI session block (MI_SESSION, mi_session_phases): phases, arms, cap;
  N1, N2 (S-NIAH kernels) as in tools/so_build.py.
With MI_ON = False (test variant) arms MI and NEU send exactly B1''s requests (tools/test_mi.py D2).
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or checks.
Read-only on the repository, no network, no push.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/mi_build.py --kernel <name> [--sniah-spec <spec.json>] [--out <new folder>]
"""
import argparse, hashlib, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cg_build as cb  # noqa: E402
import so_build as sb  # noqa: E402

SO_BUILD_SHA = "a836b8c8aaf45db489e061c37008f903b1477ea934b64276320789a7fdbe16d4"  # tools/so_build.py as committed (base_text, sniah_spec, N1-N2, anchors)
Fail, sha, edit, MAX_BYTES, BASE_META = cb.Fail, cb.sha, cb.edit, cb.MAX_BYTES, cb.BASE_META

# ------------------------------------------------------------------ the texts (fixed before any run)
MI_TEXT = ("[Harness note] Before you run anything in the REPL, begin your reply with a short plan of at most 6 lines: "
           "the pieces of information that the answer to the query depends on, and for each piece whether you already know "
           "it or it is still missing, and where in the context it may be. Keep the plan in mind in later turns; how you "
           "get each missing piece is up to you.")
NEU_TEXT = ("[Harness note] This note is a fixed block of text that the harness adds at this position in every run of the "
            "session. It carries no task content and no request of any kind. Its length and its position are the same in "
            "all runs, so that the turn message differs from the default one only by this block; the model, the context "
            "and the settings are unchanged.")
MI_SEP = "\n\n"
MI_MAX_CHARS = 400  # bound on each added text (tools/test_mi.py L1)
NEU_TOL = 0.05  # NEU length within 5% of MI (tools/test_mi.py L2)
INSTRUCTION_WORDS = ("please", "must", "should", "need", "needs", "list", "plan", "before", "begin", "start", "write",
                     "answer", "missing", "information", "read", "look", "check", "make sure", "remember", "keep", "use",
                     "try", "decide", "step", "query", "you", "your", "do", "don't", "avoid", "consider", "ensure", "call",
                     "delegate", "sub", "llm", "print", "find", "search", "verify", "split", "chunk", "loop")


def texts_sha():
    return sha(json.dumps([MI_TEXT, NEU_TEXT, MI_SEP]))


MI_SRC = r'''
# Missing-information plan (docs/mi.md, DRAFT; tools/mi_build.py, edit M1). Arm MI at depth 1 = B1' + MI_TEXT appended
# to the root's turn-1 message; arm NEU = B1' + NEU_TEXT at the same position (neutral control). Task-agnostic: the same
# text for every benchmark. Every depth-1 run records the vLLM usage of every model call (usage_meter; counts only).
MI_ON = True
MI_TEXTS = {"MI": __MI__, "NEU": __NEU__}
MI_SEP = __SEP__
MI_TEXTS_SHA256 = __TEXTS_SHA__
import contextvars as _mi_cv
_MI_ROLE = _mi_cv.ContextVar("mi_role", default="sub")


def _mi_texts_sha() -> str:
    import hashlib as _h
    return _h.sha256(json.dumps([MI_TEXTS["MI"], MI_TEXTS["NEU"], MI_SEP]).encode()).hexdigest()


@contextmanager
def mi_turn1(arm):
    """Runtime patch (no library file edited), arms MI and NEU only: build_user_prompt (bound in rlm.core.rlm) appends
    the arm's text to the turn-1 user message (iteration 0). Later turns are unchanged (the turn-1 message stays in the
    history, as in B1')."""
    if not (MI_ON and arm in MI_TEXTS):
        yield None
        return
    if _mi_texts_sha() != MI_TEXTS_SHA256:
        raise RuntimeError("missing-information plan: texts sha256 differs; aborting")
    import rlm.core.rlm as core
    o_build = core.build_user_prompt
    rec = {"arm_text": arm, "texts_sha256": MI_TEXTS_SHA256, "inserted": 0, "added_chars": len(MI_SEP + MI_TEXTS[arm])}

    def build(*a, **k):
        msg = o_build(*a, **k)
        it = a[1] if len(a) > 1 else k.get("iteration", 0)
        if it == 0:
            if not isinstance(msg, dict) or not isinstance(msg.get("content"), str):
                raise RuntimeError("missing-information plan: turn-1 message not found")
            rec["inserted"] += 1
            return {**msg, "content": msg["content"] + MI_SEP + MI_TEXTS[arm]}
        return msg

    core.build_user_prompt = build
    try:
        yield rec
    finally:
        core.build_user_prompt = o_build


@contextmanager
def usage_meter(active: bool):
    """Runtime patch (no library file edited): OpenAIClient.completion / .acompletion mark the call as root (chat
    messages starting with a system message) or sub; OpenAIClient._track_cost adds the response's usage (prompt and
    completion tokens, as reported by vLLM) to the run's counts. Reads responses only; request bodies are unchanged."""
    if not active:
        yield None
        return
    from rlm.clients.openai import OpenAIClient
    o_c, o_a, o_t = OpenAIClient.completion, OpenAIClient.acompletion, OpenAIClient._track_cost
    rec = {k: 0 for k in ("root_calls", "root_in", "root_out", "sub_calls", "sub_in", "sub_out", "no_usage", "total")}
    lock = threading.Lock()

    def role(prompt):
        return "root" if isinstance(prompt, list) and prompt and isinstance(prompt[0], dict) and prompt[0].get("role") == "system" else "sub"

    def completion(self, prompt, *a, **k):
        tok = _MI_ROLE.set(role(prompt))
        try:
            return o_c(self, prompt, *a, **k)
        finally:
            _MI_ROLE.reset(tok)

    async def acompletion(self, prompt, *a, **k):
        tok = _MI_ROLE.set(role(prompt))
        try:
            return await o_a(self, prompt, *a, **k)
        finally:
            _MI_ROLE.reset(tok)

    def track(self, response, model):
        u = getattr(response, "usage", None)
        r = _MI_ROLE.get()
        with lock:
            if u is None:
                rec["no_usage"] += 1
            else:
                rec[r + "_calls"] += 1
                rec[r + "_in"] += getattr(u, "prompt_tokens", 0) or 0
                rec[r + "_out"] += getattr(u, "completion_tokens", 0) or 0
                rec["total"] += (getattr(u, "prompt_tokens", 0) or 0) + (getattr(u, "completion_tokens", 0) or 0)
        return o_t(self, response, model)

    OpenAIClient.completion, OpenAIClient.acompletion, OpenAIClient._track_cost = completion, acompletion, track
    try:
        yield rec
    finally:
        OpenAIClient.completion, OpenAIClient.acompletion, OpenAIClient._track_cost = o_c, o_a, o_t

'''

M2_OLD = 'CG_ARMS = ("B2", "CF", "B1R")  # B1 re-run (tools/b1r_build.py, R1)\n'
M2_NEW = 'CG_ARMS = ("B2", "CF", "B1R", "MI", "NEU")  # B1 re-run (tools/b1r_build.py, R1); arms MI, NEU (tools/mi_build.py, M2)\n'
M3_OLD = sb.S4_OLD
M3_NEW = ('            coverage_gate(task["prompt"] if depth == 1 and arm in CG_ARMS else None, arm == "CF") as cg, \\\n'
          '            mi_turn1(arm if depth == 1 else None) as mi, usage_meter(depth == 1) as um:  # H2; E5; M3\n')
M4_OLD = sb.S5_OLD
M4_NEW = M4_OLD + ('        if mi is not None:  # missing-information plan (M4)\n            row["mi"] = dict(mi)\n'
                   '        if um is not None:\n            row["usage_live"] = dict(um)\n')
M5_ANCHOR = sb.S7_ANCHOR
M5_BLOCK = '''
# Missing-information plan (tools/mi_build.py, edit M5). Replaces the session phases: the kernel's arms at depth 1 on its
# benchmark x seeds, task-major (per task and seed the arms back to back), plus the fixed B1R determinism sample.
MI_SESSION = __SESSION__


def mi_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != __SESSION__:
        raise ValueError(f"unknown MI_SESSION {session!r}")
    return [__PHASE__], __CAP__, __ARMS__


M8B_SESSION = MI_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = mi_session_phases(MI_SESSION)
'''

# ------------------------------------------------------------------ kernels
# name: (base, benchmark, arms, seeds, determinism sample (task positions), cap seconds)
KERNELS = {
    "mi-pilot-s1": ("OO", "s1", ["MI"], (1,), (0, 20), 14400),
    "mi-pilot-cq": ("CQ", "cq", ["MI"], (1,), (0,), 25200),
    "mi-s1-a": ("OO", "s1", ["MI"], (1, 2), (0, 20), 21600),
    "mi-s1-b": ("OO", "s1", ["MI"], (3, 4), (0, 20), 21600),
    "mi-cq-a": ("CQ", "cq", ["MI"], (1, 2), (0,), 32400),
    "mi-cq-b": ("CQ", "cq", ["MI"], (3, 4), (0,), 32400),
    "mi-sniah": ("OO", "sniah", ["MI"], (1,), (0, 25), 21600),
    "mi-neu-a": ("OO", "s1", ["NEU"], (1, 2), (), 21600),
    "mi-neu-b": ("OO", "s1", ["NEU"], (3, 4), (), 21600),
}
# registered sha256 of run_rlm.py (docs/mi.md): pilot (2026-12-23); main part and NEU (approved 2026-12-24 after the VALID
# pilot; values = check K1 of outputs/mi_test.txt)
EXPECTED = {
    "mi-pilot-s1": "efe5086584605d14b00a2738c922d28184425043b9d7528d9e0bd1da0f0b9eae",
    "mi-pilot-cq": "0b580820f3e1d367d7c1836f09f49914d307c5209d2eb7364359500be880d9c2",
    "mi-s1-a": "4b175b2cff9c48c100ea4a3485c0b7c5632aae2179ae8b103710b003df65be6a",
    "mi-s1-b": "e37a9452417b929a7cf9bf5699c9aa2071918ec39e8520c1e1578aad234b8f24",
    "mi-cq-a": "d0e38bfb413bddd9031007f617b8ee1dced42ecabe60f8a06d2a17f4105d28ad",
    "mi-cq-b": "5ebd2d4fd0b8ca50ce6cd2725e30d4484e8e7764f31ee7335258ed2e084b4145",
    "mi-sniah": "edb44dad05366cc948fae330d964e0d124514527b3bad521798c1d491e67fb17",
    "mi-neu-a": "c481800175bc76e2b6e04dba948a466975b5a688b92cfb04132517598fd622c3",
    "mi-neu-b": "ce4165673b6606b55d297158f561999198bed0524d8c41e738051c0daf7856dd",
}
PRE = {"s1": "oolong_", "cq": "codeqa_", "sniah": "sniah_"}
IDS = {"s1": 'TASK_SETS["h40"]', "cq": "[t['id'] for t in CODEQA_TASKS]", "sniah": "[f\"{t['index']:02d}\" for t in SNIAH_SPEC]"}
TASK_SET = {"s1": "h40", "cq": "codeqa", "sniah": "sniah"}


def mi_src(on=True):
    src = (MI_SRC.replace("__MI__", json.dumps(MI_TEXT)).replace("__NEU__", json.dumps(NEU_TEXT))
           .replace("__SEP__", json.dumps(MI_SEP)).replace("__TEXTS_SHA__", json.dumps(texts_sha())))
    return src if on else src.replace("MI_ON = True\n", "MI_ON = False\n", 1)


def run_ids(kernel, ids):
    _, bench, arms, seeds, det, _ = KERNELS[kernel]
    p = PRE[bench]
    return [f"{p}{t}_d1_L20000_s{s}_{a}" for t in ids for s in seeds for a in arms] + \
        [f"{p}{ids[i]}_d1_L20000_s{s}_B1R" for i in det for s in seeds]


def phase(kernel):
    _, bench, arms, seeds, det, _ = KERNELS[kernel]
    p, ids = PRE[bench], IDS[bench]
    only = (f'[f"{p}{{t}}_d1_L20000_s{{s}}_{{a}}" for t in {ids} for s in {seeds!r} for a in {arms!r}] + '
            f'[f"{p}{{({ids})[i]}}_d1_L20000_s{{s}}_B1R" for i in {det!r} for s in {seeds!r}]')
    return ('{"out": "mi", "configs": ' + json.dumps(",".join(f"20000:{s}" for s in seeds)) + ', "depths": "1", "arms": "L", '
            '"task_set": ' + json.dumps(TASK_SET[bench]) + ', "no_score": ' + ("False" if bench == "s1" else "True")
            + ', "only": ' + only + ', "reserve_s": 0}')


def build(kernel, on=True, sniah_path=None):
    base, bench, arms, seeds, det, cap = KERNELS[kernel]
    if sha(open(os.path.join(HERE, "so_build.py"), "rb").read()) != SO_BUILD_SHA:
        raise Fail(4, "tools/so_build.py differs from the pinned version")
    t = sb.base_text(base)
    t = edit(t, cb.G1_ANCHOR, mi_src(on) + "\n" + cb.G1_ANCHOR)
    t = edit(t, M2_OLD, M2_NEW)
    t = edit(t, M3_OLD, M3_NEW)
    t = edit(t, M4_OLD, M4_NEW)
    if bench == "sniah":
        spec, meta = sb.sniah_spec(sniah_path or sb.SNIAH_SPEC_DEFAULT)
        t = edit(t, sb.N1_ANCHOR, sb.N1_ANCHOR + sb.N1_BLOCK.replace("__RULER__", meta["ruler_commit"][:12]).replace("__SPEC__", json.dumps(spec)))
        t = edit(t, sb.N2_OLD, sb.N2_NEW)
    all_arms = arms + (["B1R"] if det else [])
    t = edit(t, M5_ANCHOR, M5_ANCHOR + M5_BLOCK.replace("__SESSION__", json.dumps(kernel)).replace("__PHASE__", phase(kernel))
             .replace("__CAP__", str(cap)).replace("__ARMS__", json.dumps(all_arms)))
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    return t


def check_module(m, kernel):
    _, bench, arms, seeds, det, cap = KERNELS[kernel]
    all_arms = arms + (["B1R"] if det else [])
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, m.MI_SESSION, m.CG_ARMS, m.CG_B2_PROMPT_ARMS, m.B1R_LIBRARY_PROMPT) != \
            (cap, all_arms, kernel, ("B2", "CF", "B1R", "MI", "NEU"), ("B2", "CF"), True):
        raise Fail(5, "session constants differ")
    if (m.MI_TEXTS, m.MI_SEP, m.MI_TEXTS_SHA256) != ({"MI": MI_TEXT, "NEU": NEU_TEXT}, MI_SEP, texts_sha()) or \
            m._mi_texts_sha() != texts_sha():
        raise Fail(5, "MI constants differ")
    ids = {"s1": lambda: m.TASK_SETS["h40"], "cq": lambda: [x["id"] for x in m.CODEQA_TASKS],
           "sniah": lambda: [f"{x['index']:02d}" for x in m.SNIAH_SPEC]}[bench]()
    want = run_ids(kernel, list(ids))
    n = {"s1": 40, "cq": 19, "sniah": 50}[bench] * len(seeds) * len(arms) + len(det) * len(seeds)
    ph = m.PHASES
    if len(ph) != 1 or ph[0]["only"] != want or len(want) != n or len(set(want)) != n or ph[0]["depths"] != "1" \
            or ph[0]["no_score"] != (bench != "s1") or ph[0]["configs"] != ",".join(f"20000:{s}" for s in seeds) \
            or ph[0]["task_set"] != TASK_SET[bench]:
        raise Fail(5, "phase differs")
    if m.MODELS != [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]:
        raise Fail(5, "model differs")
    if m.R9_ON or m.CLIENT_TIMEOUT_S != 600.0 or m.MAX_MODEL_LEN != 32768 or not m.TASK_GUARD_ON or \
            (m.GUARD_CALL_GRACE_S, m.GUARD_POKE_S, m.GUARD_HARD_GRACE_S, m.GUARD_SUBCALL_CAP) != (5.0, 0.005, 20.0, 2000):
        raise Fail(5, "d1 or guard settings differ")
    return want


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel", choices=sorted(KERNELS), required=True)
    ap.add_argument("--sniah-spec", default=None, help="raw S-NIAH spec (S-NIAH kernel; outside the repository)")
    ap.add_argument("--expect-sha", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    try:
        t = build(a.kernel, sniah_path=a.sniah_spec)
        h = sha(t)
        hgb = cb.load("hg_build", os.path.join(HERE, "hg_build.py"))
        with tempfile.TemporaryDirectory() as tmp:
            want = check_module(hgb.load_text(t, tmp, f"mi_runner_{a.kernel.replace('-', '_')}"), a.kernel)
        exp = a.expect_sha or EXPECTED.get(a.kernel)
        if exp and h != exp:
            raise Fail(4, f"built sha256 {h} != expected {exp}")
        cap = KERNELS[a.kernel][5]
        print(f"kernel {a.kernel}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {len(want)}, cap {cap} s")
        if a.out:
            if a.kernel not in EXPECTED:
                raise Fail(5, f"kernel {a.kernel} not approved (no registered sha256): no kernel folder is written")
            if a.expect_sha and a.expect_sha != EXPECTED[a.kernel]:
                raise Fail(4, "--expect-sha differs from the registered sha256")
            meta = dict(BASE_META, id=f"bnnguynhu/rlm-{a.kernel}", title=f"RLM {a.kernel}")
            cb.write(a.out, {"run_rlm.py": t, "kernel-metadata.json": json.dumps(meta, indent=2) + "\n"})
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
