"""Build the kernel of "OOLONG-Pairs: d1 baseline at 32K" (docs/oolong-pairs-d1.md; registered 2026-12-11).
Read-only on the repository, no network, no push: writes one new folder (outside the repository) with run_rlm.py and
kernel-metadata.json, and prints the push command for a push that needs the project lead's approval.

Base: the ha-a runner of version 32 (tools/ha_build.build_text, sha256 pinned there), the runner whose d1 arm ran in
G session 2; its d1 settings are unchanged (library prompt RLM_SYSTEM_PROMPT + ORCHESTRATOR_ADDENDUM, depth 1, 12
turns, 900 s per task, root max_tokens 2,048, sub-call max_tokens 1,024, temperature 0.7 / top_p 0.8 / top_k 20,
20,000-character REPL cut, Qwen3-4B-Instruct-2507 at cdbee75). Fixed text edits (each anchor must occur exactly once,
else the build is refused; no library file and no registered tool is edited):
  P1  after the TASK_GROUPS asserts: the trec_coarse 32K group (shard validation-00006, LFS sha256 already pinned in the
      runner), the source task PAIRS_SOURCE_ID (an OOLONG row of window 0 at 32K: its context is the window), the
      window's sha256, the 20 questions (PAIRS_QUESTIONS, from --questions, sha256 pinned) and pairs_tasks(): 20 tasks
      "pairs_01".."pairs_20" with the source row's context and the d1 root prompt of trec_coarse tasks
      (question_instruction("trec_coarse") + "\\n\\nQuestion: " + question); gold is scored offline (no_score);
  P2  worker: for task set "pairs", the loaded source task is replaced by pairs_tasks(it);
  P3  after the ha phases line: session "pairs-a": one phase pairs_d1 (arm "lib" = d1; the 20 tasks x seeds 1-4,
      task-major), no_score, cap CAP_S.
The built runner holds the questions (label names): it is written only outside the repository and never committed.
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or checks.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/opd1_build.py --questions <questions.json> \\
      --shards '../../../rlm-cache/shards19/data/*.parquet' [--expect-sha <sha256>] --out <new folder>
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
QUESTIONS_SHA = "9d147c25ce727d09d35470ef267db59b3877132429b8b0269a46d941f252cada"  # mit-oasys/oolong-pairs questions.json
CONTEXT_SHA = "4d761ff162fc69b1f1a182a46bfb56b5704f1e8d622b4dc645ed5ead865ce619"  # trec_coarse 32K window id 0
SOURCE_ID = 15000200  # smallest OOLONG id of window 0 at 32K (validation-00006-of-00009)
SHARD = "data/validation-00006-of-00009.parquet"
SHARD_SHA = "5a7464d45c5ea30aa11817412c0e0d1415b217e2f5b8a5dc495f853df6ce9f28"
CAP_S = 21600
MAX_BYTES = 1048576
SEEDS = (1, 2, 3, 4)
METADATA = {"id": "bnnguynhu/rlm-oolong-pairs-d1", "title": "RLM OOLONG Pairs d1", "code_file": "run_rlm.py",
            "language": "python", "kernel_type": "script", "is_private": "true", "enable_gpu": "true",
            "enable_tpu": "false", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
            "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}
P1_ANCHOR = "assert all(TASK_GROUPS[i] in OOLONG_GROUP_SHARDS for i in TASK_GROUPS)\n"
P2_OLD = ("        tasks += load_oolong_tasks(args.oolong_parquet, ids, oracle=args.oracle, "
          "noisy=args.oracle and args.oracle_q < 1.0)[: args.n_oolong]\n")
P2_NEW = P2_OLD + ('        if args.task_set == "pairs":  # OOLONG-Pairs (tools/opd1_build.py, edit P2)\n'
                   '            tasks = [t for t in tasks if t["kind"] != "oolong"] + '
                   'pairs_tasks(next(t for t in tasks if t["task_id"] == f"oolong_{PAIRS_SOURCE_ID}"))\n')
P3_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = ha_session_phases(HA_SESSION)\n"
P1_BLOCK = '''
# OOLONG-Pairs d1 baseline (docs/oolong-pairs-d1.md; tools/opd1_build.py, edit P1): the trec_coarse 32K group, the source
# row of window 0 (its context is the window), the 20 questions and the 20 tasks. Gold pairs are scored offline.
OOLONG_GROUP_SHARDS[("validation", "trec_coarse", 32768)] = [__SHARD__]
assert OOLONG_SHARD_SHA256S[__SHARD__] == __SHARD_SHA__
PAIRS_SOURCE_ID = __SOURCE_ID__
PAIRS_CONTEXT_SHA256 = __CONTEXT_SHA__
TASK_LENGTHS[PAIRS_SOURCE_ID] = 32768
TASK_GROUPS[PAIRS_SOURCE_ID] = ("validation", "trec_coarse", 32768)
TASK_SETS["pairs"] = [PAIRS_SOURCE_ID]
PAIRS_QUESTIONS = __QUESTIONS__


def pairs_tasks(base: dict) -> list[dict]:
    """The 20 OOLONG-Pairs tasks on the source row's context (edit P1); refuses another context."""
    import hashlib as _h
    if _h.sha256(base["prompt"].encode()).hexdigest() != PAIRS_CONTEXT_SHA256:
        raise RuntimeError("OOLONG-Pairs: the source context is not window 0 at 32K")
    out = []
    for qid, q in PAIRS_QUESTIONS.items():
        t = {k: v for k, v in base.items() if k not in ("oracle_table", "oracle_labels")}
        t.update({"task_id": f"pairs_{qid}", "root_prompt": f"{question_instruction('trec_coarse')}\\n\\nQuestion: {q}",
                  "datapoint": {"answer": "", "answer_type": "PAIRS"}, "gold": f"pairs:{qid}", "answer_type": "PAIRS",
                  "task": "OOLONG_PAIRS"})
        out.append(t)
    return out

'''
P3_BLOCK = '''
# OOLONG-Pairs d1 baseline (tools/opd1_build.py, edit P3). Replaces the ha phases: d1 (arm "lib") on the 20 tasks x
# seeds 1-4, task-major; scores are computed offline (F1, docs/oolong-pairs-d1.md).
PAIRS_SESSION = "pairs-a"


def pairs_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != "pairs-a":
        raise ValueError(f"unknown PAIRS_SESSION {session!r}")
    only = [f"pairs_{q}_d1_L20000_s{s}" for q in PAIRS_QUESTIONS for s in (1, 2, 3, 4)]
    return [{"out": "pairs_d1", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "L",
             "task_set": "pairs", "no_score": True, "only": only, "reserve_s": 0}], __CAP__, ["lib"]


M8B_SESSION = PAIRS_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = pairs_session_phases(PAIRS_SESSION)
'''


class Fail(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def read_questions(path):
    raw = open(path, "rb").read()
    if sha(raw) != QUESTIONS_SHA:
        raise Fail(4, "questions file sha256 differs from the registered one")
    q = json.loads(raw)
    out = {f"{int(x['id']):02d}": x["question"] for x in q}
    if sorted(out) != [f"{i:02d}" for i in range(1, 21)]:
        raise Fail(5, "questions: not ids 1-20")
    return dict(sorted(out.items()))


def source_context(shards):
    """The source row's context from the local shard (checks id, group and window sha256)."""
    import pyarrow.parquet as pq
    paths = [p for p in glob.glob(shards) if p.endswith(os.path.basename(SHARD))]
    if len(paths) != 1:
        raise Fail(5, "the 32K shard is not among --shards")
    rows = pq.read_table(paths[0], columns=["id", "dataset", "context_len", "context_window_id", "context_window_text"],
                         filters=[("id", "=", SOURCE_ID)]).to_pylist()
    if len(rows) != 1 or rows[0]["dataset"] != "trec_coarse" or rows[0]["context_len"] != 32768 \
            or str(rows[0]["context_window_id"]) != "0" or sha(rows[0]["context_window_text"]) != CONTEXT_SHA:
        raise Fail(5, "the source row is not trec_coarse window 0 at 32K with the registered sha256")
    return rows[0]["context_window_text"], sha(open(paths[0], "rb").read())


def build(questions_path, shards):
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
    t = hab.build_text("ha-a")
    if sha(t) != hab.EXPECTED["ha-a"]:
        raise Fail(4, "the ha-a runner differs from version 32's kernel")
    qs = read_questions(questions_path)
    ctx, shard_sha = source_context(shards)
    if shard_sha != SHARD_SHA:
        raise Fail(4, "the local 32K shard differs from the pinned LFS sha256")
    p1 = (P1_BLOCK.replace("__SHARD__", json.dumps(SHARD)).replace("__SHARD_SHA__", json.dumps(SHARD_SHA))
          .replace("__SOURCE_ID__", str(SOURCE_ID)).replace("__CONTEXT_SHA__", json.dumps(CONTEXT_SHA))
          .replace("__QUESTIONS__", json.dumps(qs, ensure_ascii=False)))
    for old, new in ((P1_ANCHOR, P1_ANCHOR + p1), (P2_OLD, P2_NEW), (P3_ANCHOR, P3_ANCHOR + P3_BLOCK.replace("__CAP__", str(CAP_S)))):
        if t.count(old) != 1:
            raise Fail(5, f"anchor occurs {t.count(old)} times, not once: {old[:50]!r}")
        t = t.replace(old, new, 1)
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    with tempfile.TemporaryDirectory() as tmp:
        m = hgb.load_text(t, tmp, "opd1_runner")
    check_module(m, qs, ctx)
    return t


def check_module(m, qs, ctx):
    only = [f"pairs_{q}_d1_L20000_s{s}" for q in qs for s in SEEDS]
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, [p["out"] for p in m.PHASES]) != (CAP_S, ["lib"], ["pairs_d1"]):
        raise Fail(5, "session constants differ")
    ph = m.PHASES[0]
    if ph["only"] != only or ph["task_set"] != "pairs" or not ph["no_score"] or ph["depths"] != "1":
        raise Fail(5, "phase differs")
    if m.MODELS != [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]:
        raise Fail(5, "model differs")
    if m.PAIRS_QUESTIONS != qs or m.TASK_SETS["pairs"] != [SOURCE_ID] or m.R9_ON or m.CLIENT_TIMEOUT_S != 600.0:
        raise Fail(5, "questions, task set or d1 settings differ")
    base = {"task_id": f"oolong_{SOURCE_ID}", "kind": "oolong", "prompt": ctx, "root_prompt": "x",
            "datapoint": {}, "gold": "", "answer_type": "", "task": "", "context_len_tokens": 32768, "context_chars": len(ctx)}
    ts = m.pairs_tasks(base)
    if [x["task_id"] for x in ts] != [f"pairs_{q}" for q in qs] or any(x["prompt"] != ctx for x in ts) or \
            any(x["root_prompt"] != m.question_instruction("trec_coarse") + "\n\nQuestion: " + qs[x["task_id"][6:]] for x in ts):
        raise Fail(5, "pairs_tasks differs")
    try:
        m.pairs_tasks({**base, "prompt": ctx + " "})
        raise Fail(5, "pairs_tasks accepts another context")
    except RuntimeError:
        pass


def write(out, files):
    if os.path.exists(out):
        raise Fail(2, "--out exists (refusing to overwrite)")
    tmp = tempfile.mkdtemp(prefix="opd1-build-", dir=os.path.dirname(os.path.abspath(out)) or ".")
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
    ap.add_argument("--questions", required=True)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--expect-sha", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        text = build(a.questions, a.shards)
        h = sha(text)
        if a.expect_sha and h != a.expect_sha:
            raise Fail(4, f"built run_rlm.py has sha256 {h}, expected {a.expect_sha}")
        write(a.out, {"run_rlm.py": text, "kernel-metadata.json": json.dumps(METADATA, indent=2) + "\n"})
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code
    print(f"kernel run_rlm.py sha256 {h} ({len(text.encode())} bytes, limit {MAX_BYTES}); cap {CAP_S} s; "
          f"phase pairs_d1: 20 tasks x 4 seeds = 80 d1 runs")
    print(f"push (only with the project lead's approval): kaggle kernels push -p {a.out} --accelerator NvidiaTeslaT4 --timeout {CAP_S}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
