"""Build the kernel folder of "R1-keyed robustness" (DRAFT 2026-11-29). Read-only on the repository, no network, no
push: writes one new folder and prints the push command for the project lead's approved push. Follows
tools/sf_build.py (sub-call formats), unchanged except the template (no parse helpers), the metadata, the cap and the
checked constants.

Steps; any failure gives an exit code != 0 and no folder is left behind:
  1. --out does not exist yet;
  2. kernel/run_rlm.py is read FROM COMMIT 5015be1 with git show (sha256 checked) and the helpers HELPERS plus the
     constant VLLM_LOCK are copied verbatim (ast source segments) into the template kernel_labelcheck/rk_src.py
     (sha256 checked against SRC_SHA); the cap TIMEOUT fills __CAP__;
  3. the spec (tools/rk_prepare.py --spec) must have the sha256 recorded in tools/rk_units.json; Amendment 1
     (2026-11-29): it is embedded in compact form (compact_spec: every distinct prompt once, requests refer to it by
     index), checked to expand back to the registered bytes, then zlib-compressed and base64-encoded, with the
     registered sha256 as SPEC_SHA256 (the kernel checks its expansion against it); dataset text: the built file is
     never committed;
  4. the built file must compile, and its constants are checked (session, budget, arms, concurrency, GPU checks, the
     diagnosis settings, the registered model revision and length);
  5. kernel-metadata.json: new private kernel bnnguynhu/rlm-r1keyed-robustness, GPU T4 (as rlm-subcall-formats),
     internet on, no sources mounted.
Prints the sha256 of the built kernel, the cap and the push command
  kaggle kernels push -p <out> --accelerator NvidiaTeslaT4 --timeout <TIMEOUT>
Exit codes: 0 built; 2 usage; 3 git; 4 sha256 mismatch; 5 constants or compile.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I tools/rk_build.py --spec kernel_labelcheck/rk_spec.json --out <new folder outside the repository>
"""
import argparse, ast, base64, hashlib, json, os, re, shutil, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RUNNER_COMMIT = "5015be101417c372d85293e222232ee848f12b82"
RUNNER_SHA = "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241"
SRC_SHA = "57ec36aa6749df79d90ce9ca20c130dbb0da56de01e0564e9d8dfe472aac7c68"  # the template (Amendment 1, 2026-11-29)
HELPERS = ["log", "Timings", "run", "http_json", "start_vllm", "think_tag_count", "sanity_check", "stop"]
CONSTS = ["VLLM_LOCK"]
TIMEOUT = 3600
REVISIONS = {"cdbee75f17c01a7cc42f958dc650907174af0554": 32768}
METADATA = {"id": "bnnguynhu/rlm-r1keyed-robustness", "title": "RLM R1keyed Robustness", "code_file": "rk_vllm.py",
            "language": "python", "kernel_type": "script", "is_private": "true", "enable_gpu": "true",
            "enable_tpu": "false", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
            "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}
WANT = {"SESSIONS": {"1": ["4b"]}, "BUDGET_S": {"1": TIMEOUT}, "LC_SESSION": "1", "ARMS": ["P1", "P2", "P3", "S2"],
        "CONCURRENCY": 16, "GPU_FREE_MIB": 1024, "GPU_WAIT_S": 180, "DIAG_MAX_TOKENS": 8, "DIAG_TOP": 10}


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


def serialise(obj):
    """tools/rk_prepare.spec_bytes's serialisation."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def compact_spec(spec_b):
    """Amendment 1: the spec with every distinct prompt stored once ("texts", in order of first use) and each request's
    "prompt" replaced by "prompt_ref"; refused unless expanding it gives back exactly spec_b."""
    spec = json.loads(spec_b)
    texts, ref = [], {}
    reqs = []
    for r in spec["requests"]:
        p = r["prompt"]
        if p not in ref:
            ref[p] = len(texts)
            texts.append(p)
        reqs.append({**{k: v for k, v in r.items() if k != "prompt"}, "prompt_ref": ref[p]})
    compact = {**{k: v for k, v in spec.items() if k != "requests"}, "requests": reqs, "texts": texts}
    back = {**{k: v for k, v in compact.items() if k != "texts"},
            "requests": [{**{k: v for k, v in r.items() if k != "prompt_ref"}, "prompt": texts[r["prompt_ref"]]}
                         for r in reqs]}
    if serialise(back) != spec_b:
        raise Fail(5, "the compact spec does not expand to the registered spec")
    return serialise(compact)


def build(spec_path, units_path, src_path, src_sha=SRC_SHA):
    src = open(src_path).read()
    if sha(src) != src_sha:
        raise Fail(4, "kernel template sha256 differs from the registered value")
    spec = open(spec_path, "rb").read()
    if sha(spec) != json.load(open(units_path))["spec_sha256"]:
        raise Fail(4, "spec sha256 differs from the units record")
    if src.count("__HELPERS__") != 2 or src.count("__CAP__") != 1 or src.count('"__SPEC_B64__"') != 1:
        raise Fail(5, "template placeholders")
    if src.count('"__SPEC_SHA__"') != 1:
        raise Fail(5, "template placeholders")
    helpers = extract(runner_text(), HELPERS, CONSTS)
    head, tail = src.rsplit("__HELPERS__", 1)
    out = (head + helpers + tail).replace("__CAP__", str(TIMEOUT))
    compact = compact_spec(spec)
    out = out.replace('"__SPEC_B64__"', '"' + base64.b64encode(zlib.compress(compact, 9)).decode() + '"')
    out = out.replace('"__SPEC_SHA__"', '"' + sha(spec) + '"')
    try:
        compile(out, "rk_vllm.py", "exec")
    except SyntaxError as e:
        raise Fail(5, f"built kernel does not compile: {e}")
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
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", default=os.path.join(HERE, "rk_units.json"))
    ap.add_argument("--src", default=os.path.join(HERE, "..", "kernel_labelcheck", "rk_src.py"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (refusing to overwrite)", file=sys.stderr)
        return 2
    try:
        text = build(a.spec, a.units, a.src)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code
    tmp = tempfile.mkdtemp(prefix="rk-build-", dir=os.path.dirname(os.path.abspath(a.out)) or ".")
    try:
        with open(os.path.join(tmp, "rk_vllm.py"), "w") as f:
            f.write(text)
        with open(os.path.join(tmp, "kernel-metadata.json"), "w") as f:
            json.dump(METADATA, f, indent=2)
            f.write("\n")
        os.rename(tmp, a.out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    k = open(os.path.join(a.out, "rk_vllm.py"), "rb").read()
    print(f"kernel {a.out}/rk_vllm.py sha256 {sha(k)} ({len(k)} bytes); runner {RUNNER_COMMIT[:7]}; cap {TIMEOUT} s")
    print(f"push (only with the project lead's approval): kaggle kernels push -p {a.out} --accelerator NvidiaTeslaT4 "
          f"--timeout {TIMEOUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
