"""Build the four kernels of "Coverage gate" (docs/coverage-gate.md): arms B2 (the paper's Qwen3-8B prompt 1d, adapted
to the pinned library's `answer` dict; tools/cg_prompt.py) and CF (B2 + the coverage gate) on OOLONG S1 16K and CodeQA.
Read-only on the repository, no network, no push: writes one new folder per kernel (outside the repository) with
run_rlm.py and kernel-metadata.json, and prints the push command for a push that needs the project lead's approval.

Base: the ha-a runner of version 32 (tools/ha_build.build_text, sha256 pinned there), the runner of the OOLONG-Pairs and
CodeQA d1 baselines; d1 settings unchanged (depth 1, 12 turns, 900 s per task, root max_tokens 2,048, sub-call max_tokens
1,024, temperature 0.7 / top_p 0.8 / top_k 20, 20,000-character REPL cut, Qwen3-4B-Instruct-2507 at cdbee75,
max_model_len 32,768), plus the deadline guard (tools/deadline_guard.apply, G1-G4). CodeQA kernels first apply edits
C1-C3 of tools/cqd1_build.py (pinned by sha256; the CodeQA loader with its sha256 checks). Fixed text edits (each anchor
must occur exactly the stated number of times, else the build is refused; no library file and no registered tool is
edited):
  E1  before run_one: the coverage-gate block (GATE_SRC: CG_ARMS, the B2 template and its sha256, cg_system_prompt,
      the coverage functions, CoverageGate, coverage_gate);
  E2  run_one: depth 1 and arm B2 / CF -> custom_system_prompt=cg_system_prompt(task), orchestrator=False;
  E3  run_one and the worker's skipped row (2 sites): the row's arm is B2 / CF;
  E4  worker: run ids of B2 / CF carry the suffix _B2 / _CF;
  E5  run_one: the metadata sentence "Each sub-LLM call can handle roughly ~100k tokens at once." is removed for B2 / CF
      (the arm P' patch, metadata_without_subcall_sentence) and coverage_gate(context, active = arm CF) is entered after
      truncation_limit (so the gate wraps the cut REPL output and the turn);
  E6  run_one: the row gets "coverage_gate" (records of the gate; numbers and actions only);
  E7  after the ha phases line: session block (CG_SESSION, cg_session_phases): one phase, the arm on its benchmark,
      4 seeds, task-major, cap CAP_S.
Kernels (differ only in CG_SESSION and, for CodeQA, edits C1-C3): cg-b2-oolong, cg-cf-oolong, cg-b2-codeqa, cg-cf-codeqa.
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or checks.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cg_build.py --kernel <name> [--data <LongBench-v2 data.json>] \\
      [--expect-sha <sha256>] [--out <new folder>]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CAP_S = 39600  # 11 h
MAX_BYTES = 1048576
CQD1_BUILD_SHA = "099d0862fd950dfcf0adf1479e6f30feab10bca2074641d33ba5a39b9897cfdb"
CG_PROMPT_SHA = "2f094ee31bdc494f9ee15f88cb8f0d371df1f323c093d6fed85a4689c19d86e8"
KERNELS = {"cg-b2-oolong": ("B2", "oolong"), "cg-cf-oolong": ("CF", "oolong"),
           "cg-b2-codeqa": ("B2", "codeqa"), "cg-cf-codeqa": ("CF", "codeqa")}
PUSH_ORDER = ["cg-b2-oolong", "cg-cf-oolong", "cg-b2-codeqa", "cg-cf-codeqa"]
EXPECTED: dict[str, str] = {  # registration values (2026-12-14); a build with another sha256 is refused
    "cg-b2-oolong": "0a403aebfc7ce851f7512592e88b984daa68388def491eab9f1989690cecf224",
    "cg-cf-oolong": "4b3e0d7e1d396bf0dabe0ec83e2613dc89cc13848a849579512ba85838660564",
    "cg-b2-codeqa": "fbb3fe4e2799ddba1042dfa2fe0984a098650c03b5260d9e9b4281e07a880f6f",
    "cg-cf-codeqa": "c1c4c0025e4cf246bd407e20f5c7832d4cf982d7331a09579a1948e10b9f00e6",
}
SEEDS = (1, 2, 3, 4)
BASE_META = {"code_file": "run_rlm.py", "language": "python", "kernel_type": "script", "is_private": "true",
             "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
             "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}

# ------------------------------------------------------------------ E1: the coverage gate (runner code)
GATE_SRC = r'''
# Coverage gate (docs/coverage-gate.md; tools/cg_build.py, edit E1). Arms B2 and CF at depth 1. B2: the paper's
# Qwen3-8B prompt 1d (arXiv 2512.24601v3, App. C.1, CC BY 4.0) with the answer submitted through the library's `answer`
# dict (tools/cg_prompt.py). CF: B2 + the coverage gate. Task-agnostic: the gate reads only the context string, the
# completed sub-call prompts and the REPL output shown to the root; no benchmark-specific text or rule.
CG_ARMS = ("B2", "CF")
CG_TEMPLATE = __TEMPLATE__
CG_TEMPLATE_SHA256 = __TEMPLATE_SHA__
CG_THRESHOLD = 0.90  # fixed before any run
CG_MAX_PROMPTS = 2  # per run; afterwards the answer is accepted
CG_MIN_RUN, CG_K, CG_MAX_CANDS, CG_TRUNC = 200, 50, 256, 20000  # as tools/cqd1_analysis.py (find_runs, shown_output)
CG_GAPS = 5
CG_NOTE = ("Coverage check by the harness: your answer has not been accepted yet. So far {pct:.1f}% of the characters of "
           "`context` ({seen} of {total}) have appeared in a sub-LLM prompt or in REPL output you have seen. Largest "
           "unseen character ranges: {ranges}. If the answer depends on the whole context, process the remaining parts "
           "before answering. If it does not, confirm the answer by setting answer[\"ready\"] = True again.")


def cg_system_prompt(task: dict) -> str:
    """B2's system prompt for this task: the template with the paper's context line filled from the library's
    QueryMetadata (type, total length, chunk lengths); the library then applies .format(custom_tools_section=...)."""
    import hashlib as _h
    from rlm.core.types import QueryMetadata
    if _h.sha256(CG_TEMPLATE.encode()).hexdigest() != CG_TEMPLATE_SHA256:
        raise RuntimeError("coverage gate: B2 template sha256 differs; aborting")
    q = QueryMetadata(task["prompt"])
    return (CG_TEMPLATE.replace("{context_type}", str(q.context_type))
            .replace("{context_total_length}", str(q.context_total_length))
            .replace("{context_lengths}", str(q.context_lengths)))


def _cg_ext_right(a, i, b, j):
    n, step = 0, 1024
    while step:
        while a[i + n:i + n + step] == b[j + n:j + n + step] and i + n + step <= len(a) and j + n + step <= len(b):
            n += step
        step //= 2
    return n


def _cg_ext_left(a, i, b, j):
    n = 0
    while n < i and n < j and a[i - n - 1] == b[j - n - 1]:
        n += 1
    return n


def cg_find_runs(ctx, texts, min_run=CG_MIN_RUN):
    """Context intervals [s, e) of >= min_run characters that occur verbatim in one of the texts (tools/cqd1_analysis.py
    find_runs, copied): every context position is scanned against aligned K-windows of the texts joined by NUL."""
    import bisect
    texts = [t or "" for t in texts]
    if not any(len(t) >= min_run for t in texts):
        return []
    T = "\x00".join(texts)
    starts, pos = [], 0
    for t in texts:
        starts.append(pos)
        pos += len(t) + 1
    idx = {}
    for q in range(0, len(T) - CG_K + 1, CG_K):
        w = T[q:q + CG_K]
        if "\x00" not in w:
            idx.setdefault(w, []).append(q)
    out, i, N = [], 0, len(ctx)
    while i <= N - CG_K:
        cands = idx.get(ctx[i:i + CG_K])
        if not cands:
            i += 1
            continue
        best = i + 1
        for q in cands[:CG_MAX_CANDS]:
            r = CG_K + _cg_ext_right(ctx, i + CG_K, T, q + CG_K)
            l = _cg_ext_left(ctx, i, T, q)
            if l + r >= min_run:
                out.append((i - l, i + r, bisect.bisect_right(starts, q) - 1))
                best = max(best, i + r)
        i = best if best > i + 1 else i + 1
    return out


def _cg_mark(n, intervals):
    cov = bytearray(n)
    for s, e, *_ in intervals:
        cov[s:e] = b"\x01" * (e - s)
    return cov


def cg_text(p) -> str:
    """A sub-call prompt as text (string, chat messages or dict), as tools/cqd1_analysis.prompt_text."""
    if isinstance(p, str):
        return p
    if isinstance(p, list):
        return "\n".join(m.get("content") if isinstance(m, dict) and isinstance(m.get("content"), str)
                         else json.dumps(m) for m in p)
    if isinstance(p, dict) and isinstance(p.get("content"), str):
        return p["content"]
    return json.dumps(p)


def cg_shown(result) -> str:
    """A block's output as the root sees it (stdout and stderr as the library formats them, cut at CG_TRUNC)."""
    s = ""
    if getattr(result, "stdout", None):
        s += "\n" + result.stdout
    if getattr(result, "stderr", None):
        s += "\n" + result.stderr
    return s[:CG_TRUNC]


def cg_coverage(ctx, prompts, outputs):
    """Shares of context characters in a verbatim run of >= CG_MIN_RUN characters of a completed sub-call prompt
    (cov_sub), of a shown REPL output (cov_out), of either (cov_any); the largest uncovered ranges (at most CG_GAPS,
    largest first, ties by position)."""
    n = len(ctx)
    ca = _cg_mark(n, cg_find_runs(ctx, prompts))
    cb = _cg_mark(n, cg_find_runs(ctx, outputs))
    cu = bytearray(x | y for x, y in zip(ca, cb))
    gaps, s = [], None
    for i, v in enumerate(cu + b"\x01"):
        if not v and s is None:
            s = i
        elif v and s is not None:
            gaps.append((s, i))
            s = None
    gaps = sorted(gaps, key=lambda g: (g[0] - g[1], g[0]))[:CG_GAPS]
    d = n or 1
    return {"cov_sub": ca.count(1) / d, "cov_out": cb.count(1) / d, "cov_any": cu.count(1) / d, "seen": cu.count(1),
            "total": n, "gaps": gaps}


def cg_note(cv) -> str:
    ranges = ", ".join(f"context[{a}:{b}]" for a, b in cv["gaps"]) or "none"
    return CG_NOTE.format(pct=100 * cv["cov_any"], seen=cv["seen"], total=cv["total"], ranges=ranges)


class CoverageGate:
    """Per run. After every turn: collects the completed sub-call prompts of the turn; if a block submitted an answer
    (REPLResult.final_answer), measures coverage over the prompts so far and the REPL output of EARLIER turns (the output
    the root had seen when it answered). Active (CF): coverage < CG_THRESHOLD, fewer than CG_MAX_PROMPTS prompts so far
    and not the last turn -> the answer is not accepted (final_answer cleared, answer["ready"] reset to False) and the
    fixed note is appended to the next prompt; else accepted. Passive (B2): coverage recorded, answer accepted.
    Records numbers and actions only (no text); answer contents are compared in memory and never stored."""

    def __init__(self, ctx: str, active: bool):
        self.ctx, self.active = ctx, active
        self.prompts, self.outputs, self.turns, self.prompted = [], [], 0, 0
        self.checks, self.contents, self.note, self.errors, self.secs = [], [], None, 0, 0.0

    def after_turn(self, rlm_self, it, env):
        self.turns += 1
        for b in it.code_blocks:
            for c in getattr(b.result, "rlm_calls", None) or []:
                if getattr(c, "error", None) is None:
                    self.prompts.append(cg_text(c.prompt))
        final = next((b.result.final_answer for b in it.code_blocks
                      if getattr(b.result, "final_answer", None) is not None), None)
        if final is not None:
            t = time.monotonic()
            try:
                cv = cg_coverage(self.ctx, self.prompts, self.outputs)
            except Exception:
                cv = None
                self.errors += 1
            last = self.turns >= rlm_self.max_iterations
            if cv is None:
                action = "accepted_error"
            elif not self.active:
                action = "passive"
            elif cv["cov_any"] >= CG_THRESHOLD:
                action = "accepted"
            elif self.prompted >= CG_MAX_PROMPTS:
                action = "accepted_cap"
            elif last:
                action = "accepted_last_turn"
            else:
                action = "prompted"
            rec = {"turn": self.turns, "action": action}
            if cv is not None:
                rec.update({k: round(cv[k], 4) for k in ("cov_sub", "cov_out", "cov_any")})
            if action == "prompted":
                self.prompted += 1
                for b in it.code_blocks:
                    b.result.final_answer = None
                ans = getattr(env, "locals", {}).get("answer")
                if isinstance(ans, dict):
                    dict.__setitem__(ans, "ready", False)
                self.note = cg_note(cv)
                rec["gaps"] = len(cv["gaps"])
            self.secs += time.monotonic() - t
            rec["secs"] = round(time.monotonic() - t, 2)
            self.checks.append(rec)
            self.contents.append(str(final).strip())
        for b in it.code_blocks:
            self.outputs.append(cg_shown(b.result))
        return it

    def record(self) -> dict:
        t = time.monotonic()
        try:
            end = cg_coverage(self.ctx, self.prompts, self.outputs)
            end = {k: round(end[k], 4) for k in ("cov_sub", "cov_out", "cov_any")}
        except Exception:
            end, self.errors = None, self.errors + 1
        idx = [i for i, c in enumerate(self.checks) if c["action"] == "prompted"]
        after = [self.checks[i + 1].get("cov_any") if i + 1 < len(self.checks) else (end or {}).get("cov_any") for i in idx]
        changed = [self.contents[i + 1] != self.contents[i] if i + 1 < len(self.checks) else None for i in idx]
        return {"active": self.active, "threshold": CG_THRESHOLD, "max_prompts": CG_MAX_PROMPTS, "turns": self.turns,
                "checks": self.checks, "prompts": len(idx), "cov_before_prompt": [self.checks[i].get("cov_any") for i in idx],
                "cov_after_prompt": after, "answer_changed_after_prompt": changed, "end": end, "errors": self.errors,
                "secs": round(self.secs + time.monotonic() - t, 2)}


@contextmanager
def coverage_gate(ctx, active: bool):
    """Runtime patch (no library file edited): wraps RLM._completion_turn (the gate after each turn) and the
    format_iteration bound in rlm.core.rlm (appends the note, as one user message, after the turn's formatted output)."""
    if ctx is None:
        yield None
        return
    import rlm.core.rlm as core
    from rlm.core.rlm import RLM as _R
    g = CoverageGate(ctx, active)
    o_turn, o_fmt = _R._completion_turn, core.format_iteration

    def turn(rlm_self, prompt, lm_handler, environment):
        return g.after_turn(rlm_self, o_turn(rlm_self, prompt, lm_handler, environment), environment)

    def fmt(iteration, *a, **k):
        msgs = o_fmt(iteration, *a, **k)
        if g.note is not None:
            msgs = list(msgs) + [{"role": "user", "content": g.note}]
            g.note = None
        return msgs

    _R._completion_turn, core.format_iteration = turn, fmt
    try:
        yield g
    finally:
        _R._completion_turn, core.format_iteration = o_turn, o_fmt

'''

G1_ANCHOR = "def run_one(task: dict, depth: int, args, out: Path, limit: int = REPL_TRUNCATION_CHARS,\n"
E2_OLD = '        kwargs.update(custom_system_prompt=lh_system_prompt(), orchestrator=False)\n'
E2_NEW = E2_OLD + ('    if depth == 1 and arm in CG_ARMS:  # coverage gate (tools/cg_build.py, E2)\n'
                   '        kwargs.update(custom_system_prompt=cg_system_prompt(task), orchestrator=False)\n')
E3_OLD = 'arm if depth == 0 or arm == "HA" else oracle_arm(args)'
E3_NEW = 'arm if depth == 0 or arm == "HA" or arm in CG_ARMS else oracle_arm(args)'
E4_OLD = '(f"_{arm}" if (arm_tag and depth == 0) or arm == "HA" else "")'
E4_NEW = '(f"_{arm}" if (arm_tag and depth == 0) or arm == "HA" or arm in CG_ARMS else "")'
E5_OLD1 = 'metadata_without_subcall_sentence(depth == 0 and arm in ("Pc", "L0"))'
E5_NEW1 = 'metadata_without_subcall_sentence((depth == 0 and arm in ("Pc", "L0")) or (depth == 1 and arm in CG_ARMS))'
E5_OLD2 = '            label_lines_tool(depth == 1 and arm == "HA") as lh_calls:  # edit H2\n'
E5_NEW2 = ('            label_lines_tool(depth == 1 and arm == "HA") as lh_calls, \\\n'
           '            coverage_gate(task["prompt"] if depth == 1 and arm in CG_ARMS else None, arm == "CF") as cg:  # H2; E5\n')
E6_OLD = '        row["root_calls"] = list(root_calls)  # depth 0 only: per root call prompt / completion tokens or error\n'
E6_NEW = E6_OLD + '        if cg is not None:  # coverage gate (E6)\n            row["coverage_gate"] = cg.record()\n'
E7_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = ha_session_phases(HA_SESSION)\n"
E7_OOLONG = '''
# Coverage gate (tools/cg_build.py, edit E7). Replaces the ha phases: one arm at depth 1 on S1 16K (task set h40, the
# 40 option-H tasks) x seeds 1-4, task-major; scored in the kernel (oolong_synth_score), as the d1 baseline.
CG_SESSION = __SESSION__
CG_ARM = __ARM__


def cg_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != __SESSION__:
        raise ValueError(f"unknown CG_SESSION {session!r}")
    only = [f"oolong_{t}_d1_L20000_s{s}_{CG_ARM}" for t in TASK_SETS["h40"] for s in (1, 2, 3, 4)]
    return [{"out": f"cg_{CG_ARM.lower()}", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "L",
             "task_set": "h40", "no_score": False, "only": only, "reserve_s": 0}], __CAP__, [CG_ARM]


M8B_SESSION = CG_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = cg_session_phases(CG_SESSION)
'''
E7_CODEQA = '''
# Coverage gate (tools/cg_build.py, edit E7). Replaces the ha phases: one arm at depth 1 on the 19 CodeQA tasks x seeds
# 1-4, task-major; scored offline (tools/cqd1_score.py), as the CodeQA d1 baseline.
CG_SESSION = __SESSION__
CG_ARM = __ARM__


def cg_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != __SESSION__:
        raise ValueError(f"unknown CG_SESSION {session!r}")
    only = [f"codeqa_{t['id']}_d1_L20000_s{s}_{CG_ARM}" for t in CODEQA_TASKS for s in (1, 2, 3, 4)]
    return [{"out": f"cg_{CG_ARM.lower()}", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "L",
             "task_set": "codeqa", "no_score": True, "only": only, "reserve_s": 0}], __CAP__, [CG_ARM]


M8B_SESSION = CG_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = cg_session_phases(CG_SESSION)
'''


class Fail(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def sha_file(p):
    return sha(open(p, "rb").read())


def load(name, path, pin=None):
    if pin is not None and sha_file(path) != pin:
        raise Fail(4, f"{os.path.basename(path)} sha256 differs from the pinned value")
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def gate_src():
    cp = load("cg_prompt", os.path.join(HERE, "cg_prompt.py"), CG_PROMPT_SHA)
    tpl = cp.b2_template()
    return GATE_SRC.replace("__TEMPLATE__", json.dumps(tpl)).replace("__TEMPLATE_SHA__", json.dumps(sha(tpl))), tpl


def edit(t, old, new, times=1):
    if t.count(old) != times:
        raise Fail(5, f"anchor occurs {t.count(old)} times, not {times}: {old[:60]!r}")
    return t.replace(old, new)


def build(kernel):
    import deadline_guard as dg
    arm, bench = KERNELS[kernel]
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    t = hab.build_text("ha-a")
    if sha(t) != hab.EXPECTED["ha-a"]:
        raise Fail(4, "the ha-a runner differs from version 32's kernel")
    if bench == "codeqa":
        cb = load("cqd1_build", os.path.join(HERE, "cqd1_build.py"), CQD1_BUILD_SHA)
        tasks = cb.read_tasks()
        c1 = (cb.C1_BLOCK.replace("__LB_REPO__", json.dumps(cb.LB_REPO)).replace("__LB_REVISION__", json.dumps(cb.LB_REVISION))
              .replace("__LB_FILE__", json.dumps(cb.LB_FILE)).replace("__LB_SHA__", json.dumps(cb.LB_SHA))
              .replace("__TASKS__", json.dumps(tasks)).replace("__ROOT_FN__", cb.ROOT_FN_SRC))
        for old, new in ((cb.C1_ANCHOR, cb.C1_ANCHOR + c1), (cb.C2_OLD, cb.C2_NEW), (cb.C3_OLD, cb.C3_NEW)):
            t = edit(t, old, new)
    src, _ = gate_src()
    e7 = (E7_OOLONG if bench == "oolong" else E7_CODEQA).replace("__SESSION__", json.dumps(kernel)) \
        .replace("__ARM__", json.dumps(arm)).replace("__CAP__", str(CAP_S))
    t = edit(t, G1_ANCHOR, src + "\n" + G1_ANCHOR)
    t = edit(t, E2_OLD, E2_NEW)
    t = edit(t, E3_OLD, E3_NEW, 2)
    t = edit(t, E4_OLD, E4_NEW)
    t = edit(t, E5_OLD1, E5_NEW1)
    t = edit(t, E5_OLD2, E5_NEW2)
    t = edit(t, E6_OLD, E6_NEW)
    t = edit(t, E7_ANCHOR, E7_ANCHOR + e7)
    try:
        t = dg.apply(t)
    except dg.Fail as e:
        raise Fail(5, str(e))
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    return t


def run_ids(kernel, codeqa_ids=None, h40=None):
    arm, bench = KERNELS[kernel]
    if bench == "oolong":
        return [f"oolong_{t}_d1_L20000_s{s}_{arm}" for t in h40 for s in SEEDS]
    return [f"codeqa_{t}_d1_L20000_s{s}_{arm}" for t in codeqa_ids for s in SEEDS]


def check_module(m, kernel, data_path=None):
    arm, bench = KERNELS[kernel]
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, m.CG_SESSION, m.CG_ARMS) != (CAP_S, [arm], kernel, ("B2", "CF")):
        raise Fail(5, "session constants differ")
    ph = m.PHASES
    ids = [x["id"] for x in m.CODEQA_TASKS] if bench == "codeqa" else None
    want = run_ids(kernel, ids, m.TASK_SETS["h40"])
    if len(ph) != 1 or ph[0]["only"] != want or len(want) != (160 if bench == "oolong" else 76) or ph[0]["depths"] != "1" \
            or ph[0]["task_set"] != ("h40" if bench == "oolong" else "codeqa") or ph[0]["no_score"] != (bench == "codeqa") \
            or ph[0]["configs"] != "20000:1,20000:2,20000:3,20000:4" or len(set(want)) != len(want):
        raise Fail(5, "phase differs")
    if m.MODELS != [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]:
        raise Fail(5, "model differs")
    if m.R9_ON or m.CLIENT_TIMEOUT_S != 600.0 or m.MAX_MODEL_LEN != 32768 or not m.TASK_GUARD_ON or \
            (m.GUARD_CALL_GRACE_S, m.GUARD_POKE_S, m.GUARD_HARD_GRACE_S, m.GUARD_SUBCALL_CAP) != (5.0, 0.005, 20.0, 2000):
        raise Fail(5, "d1 or guard settings differ")
    if (m.CG_THRESHOLD, m.CG_MAX_PROMPTS, m.CG_MIN_RUN, m.CG_K, m.CG_TRUNC, m.CG_GAPS) != (0.90, 2, 200, 50, 20000, 5):
        raise Fail(5, "gate constants differ")
    _, tpl = gate_src()
    if m.CG_TEMPLATE != tpl or m.CG_TEMPLATE_SHA256 != sha(tpl):
        raise Fail(5, "B2 template differs")
    if bench == "codeqa" and data_path:
        ts = m.load_codeqa_tasks(data_path)
        if len(ts) != 19 or any(x["gold"] for x in ts):
            raise Fail(5, "load_codeqa_tasks differs")
    return want


def write(out, files):
    if os.path.exists(out):
        raise Fail(2, "--out exists (refusing to overwrite)")
    tmp = tempfile.mkdtemp(prefix="cg-build-", dir=os.path.dirname(os.path.abspath(out)) or ".")
    try:
        for name, content in files.items():
            with open(os.path.join(tmp, name), "w") as f:
                f.write(content)
        os.rename(tmp, out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel", choices=sorted(KERNELS), required=True)
    ap.add_argument("--data", default=None, help="local LongBench-v2 data.json (CodeQA kernels; read for the checks)")
    ap.add_argument("--expect-sha", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    sys.path.insert(0, HERE)
    try:
        t = build(a.kernel)
        h = sha(t)
        hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
        with tempfile.TemporaryDirectory() as tmp:
            m = hgb.load_text(t, tmp, f"cg_runner_{a.kernel.replace('-', '_')}")
            want = check_module(m, a.kernel, a.data)
        exp = a.expect_sha or EXPECTED.get(a.kernel)
        if exp and h != exp:
            raise Fail(4, f"built sha256 {h} != expected {exp}")
        meta = dict(BASE_META, id=f"bnnguynhu/rlm-{a.kernel}", title=f"RLM {a.kernel}")
        print(f"kernel {a.kernel}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {len(want)}, cap {CAP_S} s")
        if a.out:
            write(a.out, {"run_rlm.py": t, "kernel-metadata.json": json.dumps(meta, indent=2) + "\n"})
            print(f"written; push (needs approval): ~/.local/bin/kaggle kernels push -p {a.out} "
                  f"--accelerator NvidiaTeslaT4 --timeout {CAP_S}")
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
