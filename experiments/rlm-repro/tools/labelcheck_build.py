"""Build the label-check kernel folder of one session (PROPOSED 2026-11-19; Amendment 1 PROPOSED 2026-11-20; family
"label-check pilot"). Read-only on the
repository, no network, no push: writes one new folder and prints the push command for the project lead's approved
push.

Steps; any failure gives an exit code != 0 and no folder is left behind:
  1. --session is 1, 2 or 3 (Amendment 2: session 3 = D only); --out does not exist yet;
  2. kernel/run_rlm.py is read FROM COMMIT 5015be1 with git show (its last change; sha256 checked) and the helpers
     HELPERS plus the constant VLLM_LOCK are copied verbatim (ast source segments) into the template
     kernel_labelcheck/labelcheck_src.py (sha256 checked against SRC_SHA);
  3. the spec (tools/labelcheck_prepare.py --spec) must have the sha256 recorded in tools/labelcheck_units.json; it is
     embedded zlib-compressed and base64-encoded (dataset text: the built file is never committed);
  4. the one line  LC_SESSION = "1"  is set to the session (exactly one occurrence); the built file must compile,
     and its constants are checked (sessions, budgets, concurrency, the registered model revisions);
  5. kernel-metadata.json: new private kernel bnnguynhu/rlm-label-check, GPU T4, internet on, no sources mounted.
Prints the sha256 of the built kernel, the cap and the push command
  kaggle kernels push -p <out> --accelerator NvidiaTeslaT4 --timeout <10800 for sessions 1 and 3, 18000 for 2>
Exit codes: 0 built; 2 usage; 3 git; 4 sha256 mismatch; 5 constants or compile.

Usage (from experiments/rlm-repro/):
  .venv/bin/python -I tools/labelcheck_build.py --session <1|2|3> --spec <spec> --out <new folder>
"""
import argparse, ast, base64, hashlib, json, os, shutil, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RUNNER_COMMIT = "5015be101417c372d85293e222232ee848f12b82"
RUNNER_SHA = "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241"
SRC_SHA = "94f406297a6337fee3c3a38154c827ea24393fe889e95999ddb8540e7f864375"  # the template, pre-registered
HELPERS = ["log", "Timings", "run", "http_json", "start_vllm", "think_tag_count", "sanity_check", "stop"]
CONSTS = ["VLLM_LOCK"]
TIMEOUT = {"1": 10800, "2": 18000, "3": 10800}
REVISIONS = ["cdbee75f17c01a7cc42f958dc650907174af0554", "b968826d9c46dd6066d109eabc6255188de91218",
             "c170c708c41dac9275d15a8fff4eca08d52bab71", "470b1fba1ae01581f270116362ee4aa1b97f4c84"]
METADATA = {"id": "bnnguynhu/rlm-label-check", "title": "RLM Label Check", "code_file": "labelcheck_vllm.py",
            "language": "python", "kernel_type": "script", "is_private": "true", "enable_gpu": "true",
            "enable_tpu": "false", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
            "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}


class Fail(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def runner_text():
    try:
        t = subprocess.run(["git", "-C", ROOT, "show", f"{RUNNER_COMMIT}:experiments/rlm-repro/kernel/run_rlm.py"],
                           capture_output=True, check=True).stdout
    except subprocess.CalledProcessError as e:
        raise Fail(3, f"git show failed: {e}")
    if sha(t) != RUNNER_SHA:
        raise Fail(4, "runner sha256 differs from the pinned value")
    return t.decode()


def extract(text, names, consts):
    """Verbatim source segments of top-level functions / classes and assignments, in the requested order."""
    tree = ast.parse(text)
    seg = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            start = node.lineno if not node.decorator_list else node.decorator_list[0].lineno
            lines = text.splitlines()[start - 1:node.end_lineno]
            seg[node.name] = "\n".join(lines)
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in consts:
            seg[node.targets[0].id] = ast.get_source_segment(text, node)
    missing = [n for n in consts + names if n not in seg]
    if missing:
        raise Fail(5, f"helpers not found in the runner: {missing}")
    return "\n\n\n".join(seg[n] for n in consts + names)


def build(spec_path, units_path, src_path, session="1"):
    src = open(src_path).read()
    if sha(src) != SRC_SHA:
        raise Fail(4, "kernel template sha256 differs from the registered value")
    spec = open(spec_path, "rb").read()
    want = json.load(open(units_path))["spec_sha256"]
    if sha(spec) != want:
        raise Fail(4, "spec sha256 differs from tools/labelcheck_units.json")
    helpers = extract(runner_text(), HELPERS, CONSTS)
    if session not in TIMEOUT:
        raise Fail(2, "session must be 1, 2 or 3")
    if src.count("__HELPERS__") != 2 or src.count('"__SPEC_B64__"') != 1:  # docstring mention + slot; one spec slot
        raise Fail(5, "template placeholders")
    if src.count('\nLC_SESSION = "1"\n') != 1:
        raise Fail(5, "the session line must occur exactly once")
    src = src.replace('\nLC_SESSION = "1"\n', f'\nLC_SESSION = "{session}"\n')
    head, tail = src.rsplit("__HELPERS__", 1)
    out = head + helpers + tail
    out = out.replace('"__SPEC_B64__"', '"' + base64.b64encode(zlib.compress(spec, 9)).decode() + '"')
    try:
        compile(out, "labelcheck_vllm.py", "exec")
    except SyntaxError as e:
        raise Fail(5, f"built kernel does not compile: {e}")
    tree = ast.parse(out)
    consts = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
              and len(n.targets) == 1 and getattr(n.targets[0], "id", None) in
              ("SESSIONS", "BUDGET_S", "PHASE_END_S", "D_KEPT_S", "LC_SESSION", "CONCURRENCY", "GPU_FREE_MIB",
               "GPU_WAIT_S")}
    want = {"SESSIONS": {"1": ["4b"], "2": ["8b", "x"], "3": ["x"]}, "BUDGET_S": TIMEOUT, "GPU_FREE_MIB": 1024,
            "GPU_WAIT_S": 180, "PHASE_END_S": {"8b": 8500}, "D_KEPT_S": 7000,
            "LC_SESSION": session, "CONCURRENCY": 16}
    if consts != want:
        raise Fail(5, f"kernel constants differ: {consts}")
    models = next(ast.get_source_segment(out, n) for n in tree.body if isinstance(n, ast.Assign)
                  and getattr(n.targets[0], "id", None) == "MODELS")
    if any(models.count(r) != 1 for r in REVISIONS):
        raise Fail(5, "kernel model revisions differ from the registered ones")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True, choices=sorted(TIMEOUT))
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", default=os.path.join(HERE, "labelcheck_units.json"))
    ap.add_argument("--src", default=os.path.join(HERE, "..", "kernel_labelcheck", "labelcheck_src.py"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (refusing to overwrite)", file=sys.stderr)
        return 2
    try:
        text = build(a.spec, a.units, a.src, a.session)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code
    tmp = tempfile.mkdtemp(prefix="labelcheck-build-", dir=os.path.dirname(os.path.abspath(a.out)) or ".")
    try:
        with open(os.path.join(tmp, "labelcheck_vllm.py"), "w") as f:
            f.write(text)
        with open(os.path.join(tmp, "kernel-metadata.json"), "w") as f:
            json.dump(METADATA, f, indent=2)
            f.write("\n")
        os.rename(tmp, a.out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    k = open(os.path.join(a.out, "labelcheck_vllm.py"), "rb").read()
    print(f"session {a.session}: kernel {a.out}/labelcheck_vllm.py sha256 {sha(k)} ({len(k)} bytes); runner "
          f"{RUNNER_COMMIT[:7]}; cap {TIMEOUT[a.session]} s")
    print(f"push (only with the project lead's approval): kaggle kernels push -p {a.out} --accelerator NvidiaTeslaT4 "
          f"--timeout {TIMEOUT[a.session]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
