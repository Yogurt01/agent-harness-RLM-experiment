"""Build the two kernels of "CodeQA: d1 baseline" (docs/codeqa-d1.md; registered 2026-12-13).
Read-only on the repository, no network, no push: writes one new folder per kernel (outside the repository) with
run_rlm.py and kernel-metadata.json, and prints the push command for a push that needs the project lead's approval.

Base: the ha-a runner of version 32 (tools/ha_build.build_text, sha256 pinned there), the runner of the OOLONG-Pairs d1
baseline; d1 settings unchanged (library prompt RLM_SYSTEM_PROMPT + ORCHESTRATOR_ADDENDUM, depth 1, 12 turns, 900 s per
task, root max_tokens 2,048, sub-call max_tokens 1,024, temperature 0.7 / top_p 0.8 / top_k 20, 20,000-character REPL
cut, Qwen3-4B-Instruct-2507 at cdbee75, max_model_len 32,768), plus the deadline guard (tools/deadline_guard.apply,
edits G1-G4). Fixed text edits (each anchor must occur exactly once, else the build is refused; no library file and no
registered tool is edited):
  C1  after the TASK_GROUPS asserts: the LongBench-v2 source (repo, revision, data.json sha256), the 19 tasks of
      tools/cqd1_tasks.json (ids, token counts, context and root-prompt sha256; no dataset text), codeqa_root_prompt()
      (ROOT_FN_SRC) and load_codeqa_tasks(): pinned download (or a local file in dry runs), sha256 checks of the file,
      of every context and every root prompt (fatal on any mismatch); gold is not loaded (scored offline);
  C2  worker: task set "codeqa" loads these tasks instead of OOLONG rows;
  C3  argparse: --codeqa-json (local data.json for dry runs);
  C4  after the ha phases line: session "codeqa-k1" (seeds 1-2) or "codeqa-k2" (seeds 3-4): one phase codeqa_d1 (arm
      "lib" = d1; the 19 tasks x 2 seeds = 38 runs, task-major), no_score, cap CAP_S.
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or checks.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cqd1_build.py --kernel k1|k2 --data <LongBench-v2 data.json> \\
      [--expect-sha <sha256>] --out <new folder>
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LB_REPO = "zai-org/LongBench-v2"
LB_REVISION = "2b48e494f2c7a2f0af81aae178e05c7e1dde0fe9"  # main on 2026-12-13 (last commit 2024-12-20)
LB_FILE = "data.json"
LB_SHA = "15d61c22d92c96900b3c4948b6aeea218d3214b676a65df48e7b8555604c7fe2"  # = the Hub's LFS id
TASKS_JSON = os.path.join(HERE, "cqd1_tasks.json")
CAP_S = 39600  # 11 h: 38 runs x (900 s + 30 s guard + default answer) + start-up still fit
MAX_BYTES = 1048576
KERNELS = {"k1": (1, 2), "k2": (3, 4)}
BASE_META = {"code_file": "run_rlm.py", "language": "python", "kernel_type": "script", "is_private": "true",
             "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
             "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}
# LongBench-v2's 0-shot template (THUDM/LongBench main 2e00731f, prompts/0shot.txt, filled as in pred.py) without its
# document part: the repository is the REPL context, the root prompt is the question, the four choices and the format line.
ROOT_FN_SRC = '''
def codeqa_root_prompt(x: dict) -> str:
    """Root prompt of a CodeQA task (LongBench-v2 0-shot template without the document; filled as in its pred.py)."""
    return ("What is the correct answer to this question: " + x["question"].strip() + "\\nChoices:\\n"
            + "(A) " + x["choice_A"].strip() + "\\n(B) " + x["choice_B"].strip() + "\\n(C) " + x["choice_C"].strip()
            + "\\n(D) " + x["choice_D"].strip() + "\\n\\n"
            + 'Format your response as follows: "The correct answer is (insert answer here)".')
'''
C1_ANCHOR = "assert all(TASK_GROUPS[i] in OOLONG_GROUP_SHARDS for i in TASK_GROUPS)\n"
C2_OLD = '    if "oolong" in args.tasks:\n        ids = TASK_SETS[args.task_set]\n'
C2_NEW = ('    if args.task_set == "codeqa":  # CodeQA d1 baseline (tools/cqd1_build.py, edit C2)\n'
          '        tasks += load_codeqa_tasks(args.codeqa_json)\n'
          '        (out / "data_versions.json").write_text(json.dumps({**DATA_INFO, "models": MODELS}, indent=2))\n'
          '        log(f"data: {LB_REPO} revision={DATA_INFO[\'revision\']} sha256_matches={DATA_INFO[\'sha256_matches\']} '
          'tasks={len(tasks)}", wlog)\n'
          '    elif "oolong" in args.tasks:\n        ids = TASK_SETS[args.task_set]\n')
C3_OLD = '    p.add_argument("--oolong-parquet", default=None, help="local shard path(s), comma-separated (dry runs)")\n'
C3_NEW = C3_OLD + '    p.add_argument("--codeqa-json", default=None, help="local LongBench-v2 data.json (dry runs; edit C3)")\n'
C4_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = ha_session_phases(HA_SESSION)\n"
C1_BLOCK = '''
# CodeQA d1 baseline (docs/codeqa-d1.md; tools/cqd1_build.py, edit C1): LongBench-v2 "Code Repository Understanding"
# tasks with <= 262,144 Qwen3 tokens (no truncation). Ids and sha256 only; the text is read from the pinned data.json.
LB_REPO = __LB_REPO__
LB_REVISION = __LB_REVISION__
LB_FILE = __LB_FILE__
LB_SHA256 = __LB_SHA__
CODEQA_TASKS = __TASKS__
TASK_SETS["codeqa"] = []  # tasks come from load_codeqa_tasks (edit C2)
__ROOT_FN__

def load_codeqa_tasks(local_json: str | None) -> list[dict]:
    """The registered CodeQA tasks; fatal on any sha256 mismatch (file, context, root prompt). Gold is not loaded."""
    import hashlib as _h
    if local_json:
        path = local_json
    else:
        from huggingface_hub import hf_hub_download
        path = hf_hub_download(LB_REPO, LB_FILE, repo_type="dataset", revision=LB_REVISION, local_dir=str(TMP / "longbench"))
    h = _h.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    if h.hexdigest() != LB_SHA256:
        raise RuntimeError(f"LongBench-v2 data.json sha256 {h.hexdigest()} != expected {LB_SHA256}; aborting")
    want = {t["id"] for t in CODEQA_TASKS}
    rows = {x["_id"]: x for x in json.load(open(path)) if x["_id"] in want}
    tasks = []
    for t in CODEQA_TASKS:
        x = rows.get(t["id"])
        if x is None or x["domain"] != "Code Repository Understanding":
            raise RuntimeError(f"CodeQA task {t['id']}: missing or not a code task")
        ctx, rp = x["context"], codeqa_root_prompt(x)
        if _h.sha256(ctx.encode()).hexdigest() != t["context_sha256"] or \\
                _h.sha256(rp.encode()).hexdigest() != t["root_prompt_sha256"]:
            raise RuntimeError(f"CodeQA task {t['id']}: context or root prompt sha256 differs; aborting")
        tasks.append({"task_id": f"codeqa_{t['id']}", "kind": "codeqa", "prompt": ctx, "root_prompt": rp,
                      "datapoint": {"answer": "", "answer_type": "MC"}, "gold": "", "answer_type": "MC", "task": "CODEQA",
                      "context_len_tokens": t["tokens"], "context_chars": len(ctx)})
    DATA_INFO.update({"dataset": LB_REPO, "revision": None if local_json else LB_REVISION, "local_file": bool(local_json),
                      "data_sha256": h.hexdigest(), "sha256_matches": True, "tasks": len(tasks)})
    return tasks

'''
C4_BLOCK = '''
# CodeQA d1 baseline (tools/cqd1_build.py, edit C4). Replaces the ha phases: d1 (arm "lib") on the 19 tasks x the kernel's
# two seeds, task-major; scores are computed offline (accuracy, docs/codeqa-d1.md).
CODEQA_SESSION = __SESSION__
CODEQA_SEEDS = __SEEDS__


def codeqa_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != __SESSION__:
        raise ValueError(f"unknown CODEQA_SESSION {session!r}")
    only = [f"codeqa_{t['id']}_d1_L20000_s{s}" for t in CODEQA_TASKS for s in CODEQA_SEEDS]
    return [{"out": "codeqa_d1", "configs": ",".join(f"20000:{s}" for s in CODEQA_SEEDS), "depths": "1", "arms": "L",
             "task_set": "codeqa", "no_score": True, "only": only, "reserve_s": 0}], __CAP__, ["lib"]


M8B_SESSION = CODEQA_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = codeqa_session_phases(CODEQA_SESSION)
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


def root_fn():
    ns = {}
    exec(ROOT_FN_SRC, ns)
    return ns["codeqa_root_prompt"]


def read_tasks():
    t = json.load(open(TASKS_JSON))
    if (t["source"]["repo"], t["source"]["revision"], t["source"]["sha256"]) != (LB_REPO, LB_REVISION, LB_SHA) or \
            t["root_fn_sha256"] != sha(ROOT_FN_SRC) or len(t["tasks"]) != 19:
        raise Fail(5, "tools/cqd1_tasks.json does not match the builder (source, root prompt function or 19 tasks)")
    return [{k: x[k] for k in ("id", "tokens", "context_sha256", "root_prompt_sha256")} for x in t["tasks"]]


def build(kernel):
    import deadline_guard as dg
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    t = hab.build_text("ha-a")
    if sha(t) != hab.EXPECTED["ha-a"]:
        raise Fail(4, "the ha-a runner differs from version 32's kernel")
    tasks = read_tasks()
    session = f"codeqa-{kernel}"
    c1 = (C1_BLOCK.replace("__LB_REPO__", json.dumps(LB_REPO)).replace("__LB_REVISION__", json.dumps(LB_REVISION))
          .replace("__LB_FILE__", json.dumps(LB_FILE)).replace("__LB_SHA__", json.dumps(LB_SHA))
          .replace("__TASKS__", json.dumps(tasks)).replace("__ROOT_FN__", ROOT_FN_SRC))
    c4 = (C4_BLOCK.replace("__SESSION__", json.dumps(session)).replace("__SEEDS__", json.dumps(list(KERNELS[kernel])))
          .replace("__CAP__", str(CAP_S)))
    for old, new in ((C1_ANCHOR, C1_ANCHOR + c1), (C2_OLD, C2_NEW), (C3_OLD, C3_NEW), (C4_ANCHOR, C4_ANCHOR + c4)):
        if t.count(old) != 1:
            raise Fail(5, f"anchor occurs {t.count(old)} times, not once: {old[:50]!r}")
        t = t.replace(old, new, 1)
    try:
        t = dg.apply(t)
    except dg.Fail as e:
        raise Fail(5, str(e))
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    return t, tasks


def check_module(m, kernel, tasks, data_path):
    seeds = KERNELS[kernel]
    only = [f"codeqa_{x['id']}_d1_L20000_s{s}" for x in tasks for s in seeds]
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, [p["out"] for p in m.PHASES]) != (CAP_S, ["lib"], ["codeqa_d1"]):
        raise Fail(5, "session constants differ")
    ph = m.PHASES[0]
    if ph["only"] != only or len(only) != 38 or ph["task_set"] != "codeqa" or not ph["no_score"] or ph["depths"] != "1" \
            or ph["configs"] != ",".join(f"20000:{s}" for s in seeds):
        raise Fail(5, "phase differs")
    if m.MODELS != [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]:
        raise Fail(5, "model differs")
    if m.R9_ON or m.CLIENT_TIMEOUT_S != 600.0 or m.MAX_MODEL_LEN != 32768 or not m.TASK_GUARD_ON or \
            (m.GUARD_CALL_GRACE_S, m.GUARD_POKE_S, m.GUARD_HARD_GRACE_S, m.GUARD_SUBCALL_CAP) != (5.0, 0.005, 20.0, 2000):
        raise Fail(5, "d1 or guard settings differ")
    if data_path:
        ts = m.load_codeqa_tasks(data_path)
        if [x["task_id"] for x in ts] != [f"codeqa_{x['id']}" for x in tasks] or any(x["gold"] for x in ts):
            raise Fail(5, "load_codeqa_tasks differs")
        return len(ts)
    return None


def write(out, files):
    if os.path.exists(out):
        raise Fail(2, "--out exists (refusing to overwrite)")
    tmp = tempfile.mkdtemp(prefix="cqd1-build-", dir=os.path.dirname(os.path.abspath(out)) or ".")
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
    ap.add_argument("--data", required=True, help="local LongBench-v2 data.json (checked by sha256; read for the checks)")
    ap.add_argument("--expect-sha", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    sys.path.insert(0, HERE)
    try:
        t, tasks = build(a.kernel)
        h = sha(t)
        hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
        with tempfile.TemporaryDirectory() as tmp:
            m = hgb.load_text(t, tmp, f"cqd1_runner_{a.kernel}")
            n = check_module(m, a.kernel, tasks, a.data)
        if a.expect_sha and h != a.expect_sha:
            raise Fail(4, f"built sha256 {h} != expected {a.expect_sha}")
        meta = dict(BASE_META, id=f"bnnguynhu/rlm-codeqa-d1-{a.kernel}", title=f"RLM CodeQA d1 {a.kernel}")
        print(f"kernel {a.kernel}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {38}, tasks checked {n}, cap {CAP_S} s")
        if a.out:
            write(a.out, {"run_rlm.py": t, "kernel-metadata.json": json.dumps(meta, indent=2) + "\n"})
            print(f"written; push (needs approval): ~/.local/bin/kaggle kernels push -p {a.out}")
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
