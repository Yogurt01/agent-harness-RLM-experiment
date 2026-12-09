"""Build the kernel folder of "Diagnosis S: systematic label errors" (registered 2026-12-10). A DIAGNOSIS, NOT A METHOD.
Read-only on the repository, no network, no push: writes one new folder and prints the push command for a push that
needs the project lead's approval. Follows tools/fc_build.py (full-coverage replay) except the template, the prompt
functions (r1def_prompt added from tools/sd_prepare.py), the second model, the arms, the metadata and the cap.

Steps; any failure gives an exit code != 0 and no folder is left behind:
  1. --out does not exist yet;
  2. kernel/run_rlm.py is read FROM COMMIT 5015be1 with git show (sha256 checked) and the helpers HELPERS plus the
     constant VLLM_LOCK are copied verbatim (ast source segments) into the template kernel_labelcheck/sd_src.py (sha256
     checked against SRC_SHA); fill and r1_prompt are copied verbatim from tools/sf_prepare.py and r1def_prompt from
     tools/sd_prepare.py (sha256 of both checked); the cap TIMEOUT fills __CAP__;
  3. the kernel input (tools/sd_prepare.py --kinput) and the request list (--spec) must have the sha256 recorded in
     tools/sd_units.json; the kernel input is zlib-compressed and base64-encoded, and the request-list sha256 becomes
     SPEC_SHA256;
  4. the built file must compile, be below MAX_BYTES (1 MiB), have the checked constants (session, models, budget,
     arms, concurrency, GPU checks, the registered model revisions and lengths), and its own load_spec must rebuild
     exactly the registered request list (the bytes of --spec);
  5. kernel-metadata.json: new private kernel bnnguynhu/rlm-diagnosis-s, GPU T4, internet on, no sources mounted.
Prints the sha256 and size of the built kernel, the cap and the push command
  kaggle kernels push -p <out> --accelerator NvidiaTeslaT4 --timeout <TIMEOUT>
Exit codes: 0 built; 2 usage; 3 git; 4 sha256 mismatch; 5 constants, size, rebuild or compile.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I tools/sd_build.py --kinput kernel_labelcheck/sd_kinput.json \\
      --spec kernel_labelcheck/sd_spec.json --out <new folder outside the repository>
"""
import argparse, ast, base64, hashlib, importlib.machinery, importlib.util, json, os, re, shutil, subprocess, sys
import tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RUNNER_COMMIT = "5015be101417c372d85293e222232ee848f12b82"
RUNNER_SHA = "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241"
SF_PREPARE_SHA = "2eb0ee1812b62abfb2b1bd18b4452aa2310e0cd4abc4a4980101278c34ddd0c3"
SRC_SHA = "1d6e9eee45102e3732c694d14ff8e6dcd8e372dc79f1a271897e594eddf1bfd0"  # kernel_labelcheck/sd_src.py
SD_PREPARE_SHA = "390c2ff6c1382bc2fd8a0f1960513985393fa37fcdb2fd1720440b1591183d67"  # tools/sd_prepare.py
HELPERS = ["log", "Timings", "run", "http_json", "start_vllm", "think_tag_count", "sanity_check", "stop"]
CONSTS = ["VLLM_LOCK"]
PROMPT_FNS = ["fill", "r1_prompt"]
SD_PROMPT_FNS = ["r1def_prompt"]
TIMEOUT = 7200  # cap: about 5 x the point estimate of about 1,500 s
MAX_BYTES = 1048576
REVISIONS = {"cdbee75f17c01a7cc42f958dc650907174af0554": 32768, "b968826d9c46dd6066d109eabc6255188de91218": 32768}
METADATA = {"id": "bnnguynhu/rlm-diagnosis-s", "title": "RLM Diagnosis S", "code_file": "sd_vllm.py",
            "language": "python", "kernel_type": "script", "is_private": "true", "enable_gpu": "true",
            "enable_tpu": "false", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
            "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}
WANT = {"SESSIONS": {"1": ["4b", "8b"]}, "BUDGET_S": {"1": TIMEOUT}, "LC_SESSION": "1",
        "ARMS": ["a", "d", "b", "c"], "ARM_MODEL": {"a": "4b", "d": "4b", "b": "8b", "c": "8b"},
        "CONCURRENCY": 16, "GPU_FREE_MIB": 1024, "GPU_WAIT_S": 180, "SAVE_S": 300}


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


def sf_prepare_text(path=os.path.join(HERE, "sf_prepare.py")):
    t = open(path, "rb").read()
    if sha(t) != SF_PREPARE_SHA:
        raise Fail(4, "tools/sf_prepare.py sha256 differs from the pinned value")
    return t.decode()


def extract(text, names, consts=()):
    """Verbatim source segments of top-level functions / classes and assignments, in the requested order."""
    consts = list(consts)
    tree = ast.parse(text)
    seg = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            start = node.lineno if not node.decorator_list else node.decorator_list[0].lineno
            seg[node.name] = "\n".join(text.splitlines()[start - 1:node.end_lineno])
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in consts:
            seg[node.targets[0].id] = ast.get_source_segment(text, node)
    missing = [n for n in consts + names if n not in seg]
    if missing:
        raise Fail(5, f"functions not found: {missing}")
    return "\n\n\n".join(seg[n] for n in consts + names)


def load_built(text):
    """The built kernel as a module (written to a temporary file that is deleted)."""
    d = tempfile.mkdtemp(prefix="sd-check-")
    try:
        p = os.path.join(d, "sd_vllm.py")
        with open(p, "w") as f:
            f.write(text)
        loader = importlib.machinery.SourceFileLoader("sd_vllm_check", p)
        m = importlib.util.module_from_spec(importlib.util.spec_from_loader("sd_vllm_check", loader))
        loader.exec_module(m)
        return m
    finally:
        shutil.rmtree(d, ignore_errors=True)


def sd_prepare_text(path=os.path.join(HERE, "sd_prepare.py")):
    t = open(path, "rb").read()
    if sha(t) != SD_PREPARE_SHA:
        raise Fail(4, "tools/sd_prepare.py sha256 differs from the pinned value")
    return t.decode()


def build(kinput_path, spec_path, units_path, src_path, src_sha=SRC_SHA, sfp_path=os.path.join(HERE, "sf_prepare.py")):
    src = open(src_path).read()
    if sha(src) != src_sha:
        raise Fail(4, "kernel template sha256 differs from the registered value")
    rec = json.load(open(units_path))
    kin, spec = open(kinput_path, "rb").read(), open(spec_path, "rb").read()
    if sha(kin) != rec["kinput_sha256"]:
        raise Fail(4, "kernel input sha256 differs from the units record")
    if sha(spec) != rec["spec_sha256"]:
        raise Fail(4, "request-list sha256 differs from the units record")
    if src.count("__HELPERS__") != 2 or src.count("__PROMPT_FNS__") != 2 or src.count("__CAP__") != 1 \
            or src.count('"__SPEC_B64__"') != 1 or src.count('"__SPEC_SHA__"') != 1:
        raise Fail(5, "template placeholders")
    helpers = extract(runner_text(), HELPERS, CONSTS)
    fns = extract(sf_prepare_text(sfp_path), PROMPT_FNS) + "\n\n\n" + extract(sd_prepare_text(), SD_PROMPT_FNS)
    head, tail = src.rsplit("__HELPERS__", 1)
    out = head + helpers + tail
    head, tail = out.rsplit("__PROMPT_FNS__", 1)
    out = (head + fns + tail).replace("__CAP__", str(TIMEOUT))
    out = out.replace('"__SPEC_B64__"', '"' + base64.b64encode(zlib.compress(kin, 9)).decode() + '"')
    out = out.replace('"__SPEC_SHA__"', '"' + sha(spec) + '"')
    try:
        compile(out, "sd_vllm.py", "exec")
    except SyntaxError as e:
        raise Fail(5, f"built kernel does not compile: {e}")
    if len(out.encode()) >= MAX_BYTES:
        raise Fail(5, f"built kernel has {len(out.encode())} bytes (limit {MAX_BYTES})")
    tree = ast.parse(out)
    consts = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
              and len(n.targets) == 1 and getattr(n.targets[0], "id", None) in WANT}
    if consts != WANT:
        raise Fail(5, f"kernel constants differ: {consts}")
    models = next(ast.get_source_segment(out, n) for n in tree.body if isinstance(n, ast.Assign)
                  and getattr(n.targets[0], "id", None) == "MODELS")
    for rev, max_len in REVISIONS.items():
        if models.count(rev) != 1 or not re.search(r'"' + rev + r'",\s*' + str(max_len) + r",", models):
            raise Fail(5, "kernel model revisions or lengths differ from the registered ones")
    k = load_built(out)
    try:
        rebuilt = k.spec_bytes(k.load_spec())
    except RuntimeError as e:
        raise Fail(5, f"the kernel's rebuild fails: {e}")
    if rebuilt != spec:
        raise Fail(5, "the kernel's rebuilt request list differs from the registered bytes")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kinput", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", default=os.path.join(HERE, "sd_units.json"))
    ap.add_argument("--src", default=os.path.join(HERE, "..", "kernel_labelcheck", "sd_src.py"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (refusing to overwrite)", file=sys.stderr)
        return 2
    try:
        text = build(a.kinput, a.spec, a.units, a.src)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code
    tmp = tempfile.mkdtemp(prefix="sd-build-", dir=os.path.dirname(os.path.abspath(a.out)) or ".")
    try:
        with open(os.path.join(tmp, "sd_vllm.py"), "w") as f:
            f.write(text)
        with open(os.path.join(tmp, "kernel-metadata.json"), "w") as f:
            json.dump(METADATA, f, indent=2)
            f.write("\n")
        os.rename(tmp, a.out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    k = open(os.path.join(a.out, "sd_vllm.py"), "rb").read()
    print(f"kernel {a.out}/sd_vllm.py sha256 {sha(k)} ({len(k)} bytes, limit {MAX_BYTES}); runner {RUNNER_COMMIT[:7]}; "
          f"cap {TIMEOUT} s; the kernel's rebuild equals the registered request list")
    print(f"push (only with the project lead's approval): kaggle kernels push -p {a.out} --accelerator NvidiaTeslaT4 "
          f"--timeout {TIMEOUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
