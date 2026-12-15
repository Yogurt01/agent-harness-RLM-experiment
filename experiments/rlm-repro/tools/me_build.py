"""Build the two kernels of the "Map-extract pilot" (docs/map-extract-pilot.md): arm ME = d1 (library prompt, guard,
root sub-calls) + a harness step before the root's first turn that scans the whole context part by part with the served
model and stores the replies in the REPL variable `evidence`. Seed 1 only: OOLONG S1 16K (40 runs), CodeQA (19 runs).
Read-only on the repository, no network, no push: writes one new folder per kernel (outside the repository) with
run_rlm.py and kernel-metadata.json, and prints the push command for a push that needs the project lead's approval.

Base: the ha-a runner of version 32 (tools/ha_build.build_text, sha256 pinned there), the runner of the d1 baselines
(OOLONG-Pairs, CodeQA d1, coverage gate); d1 settings unchanged (library prompt RLM_SYSTEM_PROMPT +
ORCHESTRATOR_ADDENDUM, depth 1, 12 turns, 900 s per task with the deadline guard, root max_tokens 2,048, sub-call
max_tokens 1,024, temperature 0.7 / top_p 0.8 / top_k 20, thinking off, 20,000-character REPL cut,
Qwen3-4B-Instruct-2507 at cdbee75, max_model_len 32,768), plus the deadline guard (tools/deadline_guard.apply, G1-G4).
The CodeQA kernel first applies edits C1-C3 of tools/cqd1_build.py (pinned by sha256; the CodeQA loader with its sha256
checks). Fixed text edits (each anchor must occur exactly the stated number of times, else the build is refused; no
library file and no registered tool is edited):
  M1  before run_one: the map-extract block (ME_SRC: constants, the fixed prompt and sentence with their sha256,
      me_chunks, me_request, me_extract, map_extract_patches);
  M2  run_one and the worker's skipped row (2 sites): the row's arm is ME;
  M3  worker: run ids of ME carry the suffix _ME;
  M4  run_one, before t0: me_extract(...) for depth 1 and arm ME (outside the root's 900 s guard; own budget ME_BUDGET_S);
  M5  run_one: map_extract_patches(me) is entered with the other patches (REPL variable `evidence`, sentence);
  M6  run_one: the row gets "map_extract" (counts only; no text);
  M7  after the ha phases line: session block (ME_SESSION, me_session_phases): one phase, arm ME on its benchmark,
      seed 1, task-major, start guard ME_START_GUARD_S, cap.
Kernels: me-oolong-s1, me-codeqa-s1.
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or checks.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/me_build.py --kernel <name> [--data <LongBench-v2 data.json>] \\
      [--expect-sha <sha256>] [--out <new folder>]
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_BYTES = 1048576
CQD1_BUILD_SHA = "099d0862fd950dfcf0adf1479e6f30feab10bca2074641d33ba5a39b9897cfdb"
KERNELS = {"me-oolong-s1": "oolong", "me-codeqa-s1": "codeqa"}
CAPS = {"me-oolong-s1": 14400, "me-codeqa-s1": 12600}  # seconds; docs/map-extract-pilot.md, Kernels
START_GUARD_S = 1620  # 900 s root + 120 s margin (versions 1-11) + ME_BUDGET_S 600 s
EXPECTED: dict[str, str] = {  # registration values (2026-12-16); a build with another sha256 is refused
    "me-oolong-s1": "7d25e1138d9de6acf58adbd240a3ef2a159335a76e74c0f7bdea7835cdb6b5c9",
    "me-codeqa-s1": "ebfac5edfe68aba872e684f5f06c77481036183783496171e0657de034694ae1",
}
BASE_META = {"code_file": "run_rlm.py", "language": "python", "kernel_type": "script", "is_private": "true",
             "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
             "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}

# ------------------------------------------------------------------ fixed texts (task-agnostic)
PROMPT = ("You will see one part of a long context and a question about the whole context.\n\n"
          "Question:\n<<QUESTION>>\n\n"
          "Part <<PART>> of <<PARTS>>: characters <<START>> to <<END>> (lines <<LINE_START>> to <<LINE_END>>) of the "
          "context.\n<part>\n<<TEXT>>\n</part>\n\n"
          "List every detail in this part that is needed to answer the question, one detail per line, each with its "
          "position (line number or character range in the context). If nothing in this part is relevant, reply NONE.")
SENTENCE = ("The harness has already scanned the whole context: its findings for each consecutive part of `context` are "
            "in the REPL variable `evidence`, a list of ((start_char, end_char), findings) pairs (findings is None if "
            "the scan of that part failed).")

# ------------------------------------------------------------------ M1: map-extract (runner code)
ME_SRC = r'''
# Map-extract pilot (docs/map-extract-pilot.md; tools/me_build.py, edit M1). Arm ME at depth 1. Before the root's first
# turn the harness splits `context` into consecutive parts of at most ME_CHUNK_TOKENS Qwen3 tokens (counted by the
# server's /tokenize; no overlap; a part ends at a line end when one fits, else inside an over-long line), sends one
# request per part to the served model with ONE fixed prompt (the task's root prompt + the part + a fixed request; no
# benchmark-specific text) and stores the replies in the REPL variable `evidence` = [((start, end), reply or None)].
# One fixed sentence is appended to the root's first user message. Everything else as d1. Rows hold counts only.
ME_ARMS = ("ME",)
ME_CHUNK_TOKENS = 12000
ME_CONCURRENCY = 8
ME_BUDGET_S = 600.0  # whole extraction step per run (chunking + requests); outside the root's 900 s guard
ME_PROMPT = __PROMPT__
ME_PROMPT_SHA256 = __PROMPT_SHA__
ME_SENTENCE = __SENTENCE__
ME_SENTENCE_SHA256 = __SENTENCE_SHA__


def me_count_http(base_url: str, model: str):
    """Token counter of the served model (vLLM POST /tokenize, no special tokens); counts its calls."""
    root = base_url.rsplit("/v1", 1)[0]

    def count(text: str) -> int:
        count.calls += 1
        return int(http_json(root + "/tokenize", {"model": model, "prompt": text, "add_special_tokens": False},
                             timeout=120)["count"])
    count.calls = 0
    return count


def me_chunks(ctx: str, count, max_tokens: int = ME_CHUNK_TOKENS) -> list:
    """[(start, end, tokens)]: consecutive, non-overlapping parts covering ctx; every part was counted <= max_tokens.
    A part ends at the latest line end that fits (exponential then binary search over line ends); if not even the first
    line fits, it ends inside that line at the latest character that fits (binary search; at least one character)."""
    n = len(ctx)
    ends = [i + 1 for i, ch in enumerate(ctx) if ch == "\n"]
    if not ends or ends[-1] != n:
        ends.append(n)
    out, s, k = [], 0, 0
    while s < n:
        while ends[k] <= s:
            k += 1
        c = count(ctx[s:ends[k]])
        if c > max_tokens:
            lo, hi, best, bc = s + 1, ends[k] - 1, s + 1, None
            while lo <= hi:
                mid = (lo + hi) // 2
                cm = count(ctx[s:mid])
                if cm <= max_tokens:
                    best, bc, lo = mid, cm, mid + 1
                else:
                    hi = mid - 1
            e, ce = best, (bc if bc is not None else count(ctx[s:best]))
        else:
            lo, lc, step, hi = k, c, 1, len(ends)
            while lo + step < len(ends):
                cj = count(ctx[s:ends[lo + step]])
                if cj <= max_tokens:
                    lo, lc, step = lo + step, cj, step * 2
                else:
                    hi = lo + step
                    break
            while hi - lo > 1:
                mid = (lo + hi) // 2
                cm = count(ctx[s:ends[mid]])
                if cm <= max_tokens:
                    lo, lc = mid, cm
                else:
                    hi = mid
            e, ce = ends[lo], lc
        out.append((s, e, ce))
        s = e
    return out


def me_fill(template: str, values: dict) -> str:
    """One pass over the template's <<NAME>> fields (inserted text is never scanned again)."""
    import re as _re
    return _re.sub(r"<<([A-Z_]+)>>", lambda m: str(values[m.group(1)]), template)


def me_prompt(ctx: str, question: str, i: int, parts: int, s: int, e: int) -> str:
    return me_fill(ME_PROMPT, {"QUESTION": question, "PART": i + 1, "PARTS": parts, "START": s, "END": e,
                               "LINE_START": ctx.count("\n", 0, s) + 1,
                               "LINE_END": ctx.count("\n", 0, max(s, e - 1)) + 1, "TEXT": ctx[s:e]})


def me_request(base_url: str, model: str, prompt: str, max_tokens: int, seed, timeout: float) -> dict:
    """One extraction request with the sub-call settings of d1 (temperature 0.7, top_p 0.8, top_k 20, thinking off,
    max_tokens = the sub-call max_tokens, the run's seed). Returns the reply and counts; errors by type only."""
    import urllib.error
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens,
               "temperature": 0.7, "top_p": 0.8, "top_k": 20, "chat_template_kwargs": {"enable_thinking": False}}
    if seed is not None:
        payload["seed"] = seed
    req = urllib.request.Request(base_url + "/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer EMPTY"})
    t = time.time()
    r = {"text": None, "finish": None, "prompt_tokens": None, "completion_tokens": None, "error": None,
         "prompt_too_long": False}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as h:
            body = json.loads(h.read())
        ch, u = body["choices"][0], body.get("usage") or {}
        r.update(text=ch["message"].get("content") or "", finish=ch.get("finish_reason"),
                 prompt_tokens=u.get("prompt_tokens"), completion_tokens=u.get("completion_tokens"))
    except urllib.error.HTTPError as e:
        try:
            b = e.read().decode("utf-8", "replace")
        except Exception:
            b = ""
        r.update(error=f"HTTP{e.code}", prompt_too_long="maximum context length" in b)
    except Exception as e:
        r.update(error=type(e).__name__)
    r["secs"] = round(time.time() - t, 2)
    return r


def me_is_none(text) -> bool:
    return isinstance(text, str) and text.strip().rstrip(".").strip().upper() == "NONE"


def me_extract(task: dict, args, seed, out, run_id: str):
    """The extraction step of one run: (evidence, record). The replies are written to out/map_extract/<run_id>.json
    (raw output, never committed); the record holds counts only."""
    import concurrent.futures as _cf
    import hashlib as _h
    for txt, want in ((ME_PROMPT, ME_PROMPT_SHA256), (ME_SENTENCE, ME_SENTENCE_SHA256)):
        if _h.sha256(txt.encode()).hexdigest() != want:
            raise RuntimeError("map-extract: fixed text sha256 differs; aborting")
    t0 = time.time()
    ctx, q = task["prompt"] or "", task.get("root_prompt") or ""
    count = me_count_http(args.base_url, args.model)
    rec = {"chunk_tokens_max": ME_CHUNK_TOKENS, "concurrency": ME_CONCURRENCY, "budget_s": ME_BUDGET_S,
           "chunk_error": None}
    try:
        parts = me_chunks(ctx, count)
    except Exception as e:
        parts, rec["chunk_error"] = [], type(e).__name__
    rec.update(parts=len(parts), part_tokens=[c for _, _, c in parts], tokenize_calls=count.calls,
               chunk_secs=round(time.time() - t0, 2),
               covered_chars=sum(e - s for s, e, _ in parts), context_chars=len(ctx))

    def one(i):
        s, e, _ = parts[i]
        left = ME_BUDGET_S - (time.time() - t0)
        if left <= 0:
            return {"text": None, "finish": None, "prompt_tokens": None, "completion_tokens": None,
                    "error": "skipped_budget", "prompt_too_long": False, "secs": 0.0}
        return me_request(args.base_url, args.model, me_prompt(ctx, q, i, len(parts), s, e), args.sub_max_tokens, seed,
                          min(CLIENT_TIMEOUT_S, max(left, 1.0)))
    res = []
    if parts:
        with _cf.ThreadPoolExecutor(ME_CONCURRENCY) as ex:
            res = list(ex.map(one, range(len(parts))))
    evidence = [((s, e), r["text"] if r["error"] is None else None) for (s, e, _), r in zip(parts, res)]
    errs = {}
    for r in res:
        if r["error"] is not None:
            errs[r["error"]] = errs.get(r["error"], 0) + 1
    rec.update(calls=sum(r["error"] != "skipped_budget" for r in res), ok=sum(r["error"] is None for r in res),
               none=sum(r["error"] is None and me_is_none(r["text"]) for r in res), errors=errs,
               prompt_too_long=sum(r["prompt_too_long"] for r in res),
               finish_length=sum(r["finish"] == "length" for r in res),
               prompt_tokens=sum(r["prompt_tokens"] or 0 for r in res),
               completion_tokens=sum(r["completion_tokens"] or 0 for r in res),
               reply_chars=sum(len(r["text"] or "") for r in res),
               per_part=[{k: r[k] for k in ("prompt_tokens", "completion_tokens", "finish", "error", "prompt_too_long",
                                             "secs")} | {"none": me_is_none(r["text"])} for r in res],
               secs=round(time.time() - t0, 2), evidence_injected=0, sentence_added=0)
    d = Path(out) / "map_extract"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{run_id}.json").write_text(json.dumps({"run_id": run_id, "evidence": [[s, e, t] for (s, e), t in evidence]}))
    return evidence, rec


@contextmanager
def map_extract_patches(me):
    """Runtime patch (no library file edited): the environment created by RLM._spawn_completion_context
    (get_environment bound in rlm.core.rlm) gets `evidence` before the first turn; the library's metadata user message
    (build_rlm_system_prompt bound in rlm.core.rlm) gets ME_SENTENCE appended after one blank line."""
    if me is None:
        yield
        return
    import copy as _copy
    import rlm.core.rlm as core
    evidence, rec = me
    o_env, o_sys = core.get_environment, core.build_rlm_system_prompt

    def env(*a, **k):
        e = o_env(*a, **k)
        e.locals["evidence"] = _copy.deepcopy(evidence)
        rec["evidence_injected"] += 1
        return e

    def sysp(*a, **k):
        msgs = o_sys(*a, **k)
        if not isinstance(msgs[1].get("content"), str):
            raise RuntimeError("map-extract: metadata message is not text")
        msgs[1] = {**msgs[1], "content": msgs[1]["content"] + "\n\n" + ME_SENTENCE}
        rec["sentence_added"] += 1
        return msgs
    core.get_environment, core.build_rlm_system_prompt = env, sysp
    try:
        yield
    finally:
        core.get_environment, core.build_rlm_system_prompt = o_env, o_sys

'''

G1_ANCHOR = "def run_one(task: dict, depth: int, args, out: Path, limit: int = REPL_TRUNCATION_CHARS,\n"
M2_OLD = 'arm if depth == 0 or arm == "HA" else oracle_arm(args)'
M2_NEW = 'arm if depth == 0 or arm == "HA" or arm in ME_ARMS else oracle_arm(args)'
M3_OLD = '(f"_{arm}" if (arm_tag and depth == 0) or arm == "HA" else "")'
M3_NEW = '(f"_{arm}" if (arm_tag and depth == 0) or arm == "HA" or arm in ME_ARMS else "")'
M4_OLD = '    t0 = time.time()\n    oracle = task.get("oracle_table") if args.oracle and depth == 1 else None\n'
M4_NEW = ('    me = me_extract(task, args, seed, out, run_id) if depth == 1 and arm in ME_ARMS else None  # map-extract (M4)\n'
          + M4_OLD)
M5_OLD = '            label_lines_tool(depth == 1 and arm == "HA") as lh_calls:  # edit H2\n'
M5_NEW = ('            label_lines_tool(depth == 1 and arm == "HA") as lh_calls, \\\n'
          '            map_extract_patches(me):  # H2; M5\n')
M6_OLD = '        row["root_calls"] = list(root_calls)  # depth 0 only: per root call prompt / completion tokens or error\n'
M6_NEW = M6_OLD + '        if me is not None:  # map-extract (M6): counts only\n            row["map_extract"] = me[1]\n'
M7_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = ha_session_phases(HA_SESSION)\n"
M7_OOLONG = '''
# Map-extract pilot (tools/me_build.py, edit M7). Replaces the ha phases: arm ME at depth 1 on S1 16K (task set h40, the
# 40 option-H tasks) x seed 1; scored in the kernel (oolong_synth_score), as the d1 baseline.
ME_SESSION = __SESSION__


def me_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != __SESSION__:
        raise ValueError(f"unknown ME_SESSION {session!r}")
    only = [f"oolong_{t}_d1_L20000_s1_ME" for t in TASK_SETS["h40"]]
    return [{"out": "me", "configs": "20000:1", "depths": "1", "arms": "L", "task_set": "h40", "no_score": False,
             "only": only, "start_guard_s": __START_GUARD__, "reserve_s": 0}], __CAP__, ["ME"]


M8B_SESSION = ME_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = me_session_phases(ME_SESSION)
'''
M7_CODEQA = '''
# Map-extract pilot (tools/me_build.py, edit M7). Replaces the ha phases: arm ME at depth 1 on the 19 CodeQA tasks x
# seed 1; scored offline (tools/cqd1_score.py), as the CodeQA d1 baseline.
ME_SESSION = __SESSION__


def me_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != __SESSION__:
        raise ValueError(f"unknown ME_SESSION {session!r}")
    only = [f"codeqa_{t['id']}_d1_L20000_s1_ME" for t in CODEQA_TASKS]
    return [{"out": "me", "configs": "20000:1", "depths": "1", "arms": "L", "task_set": "codeqa", "no_score": True,
             "only": only, "start_guard_s": __START_GUARD__, "reserve_s": 0}], __CAP__, ["ME"]


M8B_SESSION = ME_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = me_session_phases(ME_SESSION)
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


def me_src():
    return (ME_SRC.replace("__PROMPT__", json.dumps(PROMPT)).replace("__PROMPT_SHA__", json.dumps(sha(PROMPT)))
            .replace("__SENTENCE__", json.dumps(SENTENCE)).replace("__SENTENCE_SHA__", json.dumps(sha(SENTENCE))))


def edit(t, old, new, times=1):
    if t.count(old) != times:
        raise Fail(5, f"anchor occurs {t.count(old)} times, not {times}: {old[:60]!r}")
    return t.replace(old, new)


def base_text(bench):
    """The d1 runner without ME: ha-a (+ C1-C3 for CodeQA), before the deadline guard."""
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
    return t


def guarded(t):
    import deadline_guard as dg
    try:
        return dg.apply(t)
    except dg.Fail as e:
        raise Fail(5, str(e))


def build(kernel, with_me=True):
    """The kernel text; with_me=False gives the same base with the guard and no ME edit (used by the tests)."""
    bench = KERNELS[kernel]
    t = base_text(bench)
    if with_me:
        m7 = (M7_OOLONG if bench == "oolong" else M7_CODEQA).replace("__SESSION__", json.dumps(kernel)) \
            .replace("__START_GUARD__", str(START_GUARD_S)).replace("__CAP__", str(CAPS[kernel]))
        t = edit(t, G1_ANCHOR, me_src() + "\n" + G1_ANCHOR)
        t = edit(t, M2_OLD, M2_NEW, 2)
        t = edit(t, M3_OLD, M3_NEW)
        t = edit(t, M4_OLD, M4_NEW)
        t = edit(t, M5_OLD, M5_NEW)
        t = edit(t, M6_OLD, M6_NEW)
        t = edit(t, M7_ANCHOR, M7_ANCHOR + m7)
    t = guarded(t)
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    return t


def run_ids(kernel, codeqa_ids=None, h40=None):
    if KERNELS[kernel] == "oolong":
        return [f"oolong_{t}_d1_L20000_s1_ME" for t in h40]
    return [f"codeqa_{t}_d1_L20000_s1_ME" for t in codeqa_ids]


def check_module(m, kernel, data_path=None):
    bench = KERNELS[kernel]
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, m.ME_SESSION, m.ME_ARMS) != (CAPS[kernel], ["ME"], kernel, ("ME",)):
        raise Fail(5, "session constants differ")
    ph = m.PHASES
    ids = [x["id"] for x in m.CODEQA_TASKS] if bench == "codeqa" else None
    want = run_ids(kernel, ids, m.TASK_SETS["h40"])
    if len(ph) != 1 or ph[0]["only"] != want or len(want) != (40 if bench == "oolong" else 19) or ph[0]["depths"] != "1" \
            or ph[0]["task_set"] != ("h40" if bench == "oolong" else "codeqa") or ph[0]["no_score"] != (bench == "codeqa") \
            or ph[0]["configs"] != "20000:1" or ph[0]["start_guard_s"] != START_GUARD_S or len(set(want)) != len(want):
        raise Fail(5, "phase differs")
    if m.MODELS != [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]:
        raise Fail(5, "model differs")
    if m.R9_ON or m.CLIENT_TIMEOUT_S != 600.0 or m.MAX_MODEL_LEN != 32768 or not m.TASK_GUARD_ON or \
            (m.GUARD_CALL_GRACE_S, m.GUARD_POKE_S, m.GUARD_HARD_GRACE_S, m.GUARD_SUBCALL_CAP) != (5.0, 0.005, 20.0, 2000):
        raise Fail(5, "d1 or guard settings differ")
    if (m.ME_CHUNK_TOKENS, m.ME_CONCURRENCY, m.ME_BUDGET_S) != (12000, 8, 600.0) or m.ME_PROMPT != PROMPT \
            or m.ME_SENTENCE != SENTENCE or m.ME_PROMPT_SHA256 != sha(PROMPT) or m.ME_SENTENCE_SHA256 != sha(SENTENCE):
        raise Fail(5, "map-extract constants differ")
    if bench == "codeqa" and data_path:
        ts = m.load_codeqa_tasks(data_path)
        if len(ts) != 19 or any(x["gold"] for x in ts):
            raise Fail(5, "load_codeqa_tasks differs")
    return want


def write(out, files):
    if os.path.exists(out):
        raise Fail(2, "--out exists (refusing to overwrite)")
    tmp = tempfile.mkdtemp(prefix="me-build-", dir=os.path.dirname(os.path.abspath(out)) or ".")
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
    ap.add_argument("--data", default=None, help="local LongBench-v2 data.json (CodeQA kernel; read for the checks)")
    ap.add_argument("--expect-sha", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    sys.path.insert(0, HERE)
    try:
        t = build(a.kernel)
        h = sha(t)
        hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
        with tempfile.TemporaryDirectory() as tmp:
            m = hgb.load_text(t, tmp, f"me_runner_{a.kernel.replace('-', '_')}")
            want = check_module(m, a.kernel, a.data)
        exp = a.expect_sha or EXPECTED.get(a.kernel)
        if exp and h != exp:
            raise Fail(4, f"built sha256 {h} != expected {exp}")
        meta = dict(BASE_META, id=f"bnnguynhu/rlm-{a.kernel}", title=f"RLM {a.kernel}")
        print(f"kernel {a.kernel}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {len(want)}, cap {CAPS[a.kernel]} s")
        if a.out:
            write(a.out, {"run_rlm.py": t, "kernel-metadata.json": json.dumps(meta, indent=2) + "\n"})
            print(f"written; push (needs approval): ~/.local/bin/kaggle kernels push -p {a.out} "
                  f"--accelerator NvidiaTeslaT4 --timeout {CAPS[a.kernel]}")
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
