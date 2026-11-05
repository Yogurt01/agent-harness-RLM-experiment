"""Build the Kaggle push folder of one pre-registered session (2026-11-06). Read-only on the repository, no network, no
push: it only writes a new folder and prints the push command for the project lead's approved push.

Registry (each entry fixed by its pre-registration in docs/gap1-go-stop-rules.md; never edited to fit a file):
  second model, pre-registered in commit 2b3c65c ("Second model, Qwen3-8B at 16K", runner variants table):
    "pilot"                      the committed runner as it is;
    "main-1-of-2", "main-2-of-2", "main-1-of-3", "main-2-of-3", "main-3-of-3"
                                 the committed runner with its one line  M8B_SESSION = "pilot"  replaced by
                                 M8B_SESSION = "<variant>"  (exactly one occurrence, else refused);
  131K prompt effect on new windows, pre-registered in commit 5015be1 ("131K prompt effect on new windows"):
    "b131k"                      the committed runner as it is.
Steps; any failure gives an exit code != 0 and no folder is left behind:
  1. the variant is in the registry; --out does not exist yet (refusing to overwrite);
  2. the registered commit exists and is an ancestor of HEAD; experiments/rlm-repro/kernel/run_rlm.py and
     kernel-metadata.json are read FROM THAT COMMIT with git show (never from the working tree);
  3. the one-line replacement where the variant needs it; the sha256 of the result must equal the registered sha256;
  4. the runner's constants, read by loading the built file (module level only defines constants and functions; no
     network, no rlm import): M8B_SESSION = the variant, KAGGLE_BUDGET_S = the registered --timeout, MODELS and
     MAX_MODEL_LEN as registered, the PHASES output folders (and task range) as registered;
  5. kernel-metadata.json equals the expected content exactly (kernel bnnguynhu/rlm-feasibility, code_file run_rlm.py,
     private, GPU T4, internet on, no dataset / kernel / competition / model sources, so no earlier output is mounted);
  6. the folder holds exactly run_rlm.py and kernel-metadata.json; the written runner is hashed again.
Prints the variant, commit, sha256, cap, the push command (kaggle kernels push -p <out> --accelerator NvidiaTeslaT4
--timeout <cap>) and the output folder for the download.
Exit codes: 0 built; 2 usage (unknown variant, --out exists); 3 git (commit missing or not an ancestor of HEAD, file
missing); 4 sha256 mismatch or replacement count; 5 runner constants; 6 kernel-metadata.json.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/build_push_dir.py <variant> --out <new folder>
"""
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
C_COMMIT = "2b3c65cf93ee984234ac9e7d81e82ef062f1a267"
B_COMMIT = "5015be101417c372d85293e222232ee848f12b82"
M8B = ("Qwen/Qwen3-8B", "qwen3-8b", "b968826d9c46dd6066d109eabc6255188de91218")
M4B = ("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")


def _main(i, k, sha, ranges):
    return {"commit": C_COMMIT, "replace": True, "sha256": sha, "timeout": 41400, "model": M8B, "max_model_len": 32768,
            "phases": [("m8b", ranges)], "download": f"outputs/m8b_s{i}"}


REGISTRY = {
    "pilot": {"commit": C_COMMIT, "replace": False, "timeout": 5400, "model": M8B, "max_model_len": 32768,
              "sha256": "3d207272407ffc627d14108e4862f4372be49085eece9e727c35563941c05fcf",
              "phases": [("pilot8b", None), ("pilot8b_stress", None)], "download": "outputs/pilot8b"},
    "main-1-of-2": _main(1, 2, "dc64a4d72f34ea4d11e01114e2166ff446c00511f30831a2780111a5fc40685f", "0:20"),
    "main-2-of-2": _main(2, 2, "c81831a9d4a6cc57370a59c9efa72eb59286f3bd6b4d757590ddd5be0b623b84", "20:40"),
    "main-1-of-3": _main(1, 3, "f4b86642b7f60741f72b0f58ee1b902532cccae6e651266b0c8f4e0c740322a2", "0:14"),
    "main-2-of-3": _main(2, 3, "330dee62c37ee352e612f79fed170065498c1ef126da6a4c936177b3cb7505a2", "14:27"),
    "main-3-of-3": _main(3, 3, "8e7540993dfcb7398950823097f6f68408239e4d258258278da7576b70109cae", "27:40"),
    "b131k": {"commit": B_COMMIT, "replace": False, "timeout": 41400, "model": M4B, "max_model_len": 65536,
              "sha256": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
              "phases": [("b131k", None)], "download": "outputs/b131k"},
}
METADATA = {"id": "bnnguynhu/rlm-feasibility", "title": "RLM Feasibility", "code_file": "run_rlm.py", "language": "python",
            "kernel_type": "script", "is_private": "true", "enable_gpu": "true", "enable_tpu": "false",
            "enable_internet": "true", "machine_shape": "NvidiaTeslaT4", "dataset_sources": [], "competition_sources": [],
            "kernel_sources": [], "model_sources": []}
PILOT_LINE = '\nM8B_SESSION = "pilot"\n'


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True)


def build(variant, out, registry=REGISTRY, metadata=METADATA):
    if variant not in registry:
        print(f"unknown variant {variant!r}; known: {', '.join(registry)}"); return 2
    if os.path.exists(out):
        print(f"refusing to overwrite {out}"); return 2
    e = registry[variant]
    if git("cat-file", "-e", f"{e['commit']}^{{commit}}").returncode or git("merge-base", "--is-ancestor", e["commit"], "HEAD").returncode:
        print(f"commit {e['commit'][:12]} missing or not an ancestor of HEAD"); return 3
    src = git("show", f"{e['commit']}:experiments/rlm-repro/kernel/run_rlm.py")
    meta = git("show", f"{e['commit']}:experiments/rlm-repro/kernel/kernel-metadata.json")
    if src.returncode or meta.returncode:
        print("runner or kernel-metadata.json missing in the registered commit"); return 3
    text = src.stdout.decode()
    if e["replace"]:
        if text.count(PILOT_LINE) != 1:
            print(f"the line M8B_SESSION = \"pilot\" occurs {text.count(PILOT_LINE)} times, not once"); return 4
        text = text.replace(PILOT_LINE, f'\nM8B_SESSION = "{variant}"\n')
    data = text.encode()
    sha = hashlib.sha256(data).hexdigest()
    if sha != e["sha256"]:
        print(f"sha256 {sha} differs from the registered {e['sha256']}"); return 4
    os.makedirs(out)
    try:
        path = os.path.join(out, "run_rlm.py")
        open(path, "wb").write(data)
        sys.dont_write_bytecode = True  # loading must not add a __pycache__ folder anywhere
        with tempfile.TemporaryDirectory() as tmp:  # load a copy outside the push folder
            copy = os.path.join(tmp, "run_rlm.py")
            open(copy, "wb").write(data)
            spec = importlib.util.spec_from_file_location(f"push_{variant.replace('-', '_')}", copy)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
        phases = [(p["out"], p.get("task_range")) for p in m.PHASES]
        bad = [n for n, ok in (("M8B_SESSION", m.M8B_SESSION == variant), ("KAGGLE_BUDGET_S", m.KAGGLE_BUDGET_S == e["timeout"]),
                               ("MODELS", m.MODELS == [e["model"]]), ("MAX_MODEL_LEN", m.MAX_MODEL_LEN == e["max_model_len"]),
                               ("PHASES", phases == e["phases"])) if not ok]
        if bad:
            print(f"runner constants differ from the registry: {bad}"); shutil.rmtree(out); return 5
        if json.loads(meta.stdout) != metadata:
            print("kernel-metadata.json differs from the expected content"); shutil.rmtree(out); return 6
        open(os.path.join(out, "kernel-metadata.json"), "wb").write(meta.stdout)
        if sorted(os.listdir(out)) != ["kernel-metadata.json", "run_rlm.py"] or \
                hashlib.sha256(open(path, "rb").read()).hexdigest() != e["sha256"]:
            print("push folder content check failed"); shutil.rmtree(out); return 4
    except Exception as ex:  # any unexpected error: no folder is left behind
        print(f"error: {type(ex).__name__}: {ex}"[:300]); shutil.rmtree(out, ignore_errors=True); return 5
    print(f"variant {variant}: commit {e['commit'][:12]}, runner sha256 {sha}, cap {e['timeout']} s, model {e['model'][1]}, "
          f"--max-model-len {e['max_model_len']}, phases {phases}")
    print(f"push command (only with the project lead's approval of this push): "
          f"kaggle kernels push -p {out} --accelerator NvidiaTeslaT4 --timeout {e['timeout']}")
    print(f"download after COMPLETE: kaggle kernels output bnnguynhu/rlm-feasibility -p {e['download']} -o -q")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("variant")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    return build(a.variant, a.out)


if __name__ == "__main__":
    sys.exit(main())
