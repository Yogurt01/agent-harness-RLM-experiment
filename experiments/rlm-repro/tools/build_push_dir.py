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
  second model, redesign (c') (PROPOSED 2026-11-09; not pre-registered yet):
    "cp-pilot", "cp-main-i-of-k" (k = 2, 3, 4)
                                 source "cprime": the text of tools/cprime_build.py build_text(<variant>), which reads the
                                 runner of commit 2b3c65c with git show (sha256 checked) and applies its fixed edits; the
                                 builder is loaded from this tools/ folder until the (c') pre-registration commit exists
                                 [OQ: then pin that commit]; the registered sha256 below is the guard either way.
  read budget x depth at 128K (PROPOSED 2026-11-12; not pre-registered yet):
    "rb-1-of-2", "rb-2-of-2"     source "rb": the text of tools/rb_build.py build_text(<variant>), which reads the runner
                                 of commit 5015be1 with git show (sha256 checked) and adds the session block (run lists
                                 from tools/rb_runs.json); loaded from this tools/ folder like "cprime"; registered
                                 sha256 below; Qwen3-4B, --max-model-len 65536, output rb/, cap 41,400 s.
  read budget, amendment of 2026-11-13 (depth-1 sub-call limit 5,400 s; sessions after session 1):
    "rba-1-of-2", "rba-2-of-2"   source "rba": the text of tools/rba_build.py build_text(<variant>), which starts from
                                 variant rb-1-of-2 (sha256 checked) and adds the amendment's edits (run lists from
                                 tools/rba_runs.json); registered sha256 below; output rb/, task range 0:40, cap 41,400 s.
Steps; any failure gives an exit code != 0 and no folder is left behind:
  1. the variant is in the registry; --out does not exist yet (refusing to overwrite);
  2. the registered commit exists and is an ancestor of HEAD; experiments/rlm-repro/kernel/run_rlm.py and
     kernel-metadata.json are read FROM THAT COMMIT with git show (never from the working tree); for source "cprime"
     the runner text comes from tools/cprime_build.py (itself from commit 2b3c65c) and the metadata from that commit,
     for source "rb" from tools/rb_build.py (itself from commit 5015be1) and the metadata from that commit;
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


def _cp(variant, sha, timeout, phases, download):
    return {"commit": C_COMMIT, "replace": False, "source": "cprime", "sha256": sha, "timeout": timeout, "model": M8B,
            "max_model_len": 32768, "phases": phases, "download": download}


def _cp_ranges(k):
    n, out, lo = 40, [], 0
    for i in range(k):
        hi = lo + n // k + (i < n % k)
        out.append(f"{lo}:{hi}")
        lo = hi
    return out


CP_SHA256 = {  # = tools/cprime_build.py EXPECTED (second model, redesign (c'); PROPOSED 2026-11-09)
    "cp-pilot": "038da6e04d8aad373faff1b28ccab26adb640288b843a1f6195ed988ae781d9b",
    "cp-main-1-of-2": "e4fdae2a484ee4d32022490eb273d6c45cb10eb60646f090b0d670505652fd0b",
    "cp-main-2-of-2": "8e13295d119d736b0159fd623b7348f1ebbc7223466334a47f09b4a20f9d62b3",
    "cp-main-1-of-3": "017b87e1b9940de05a361712322920130aa613890e2a7a76654285b8ae7fb327",
    "cp-main-2-of-3": "92ea294c53969233b8cf7d2da486e68964e2f1a47b7f1aa4b295a595e7f3b597",
    "cp-main-3-of-3": "4e40fb26f51158ee72d54b0f3e986a4a0026999d8d4ca5f93d5fc603066e2945",
    "cp-main-1-of-4": "ff70d7572906182f02cc4bf45e7b119f203ab002aeb5459a9179612a9aed4152",
    "cp-main-2-of-4": "88cf2565bbb95bf7af509c97718718211c95d32475eb978611f27a34203e422a",
    "cp-main-3-of-4": "6c6345af8e31952dff03c14a1b90b75c4949546d4b0f94492bf8ba112f3a8f1c",
    "cp-main-4-of-4": "9345fe34c91551683c8860ff05511003df6fb4cceb13ba8678919570518898f1",
}
RB_SHA256 = {  # = tools/rb_build.py EXPECTED (read budget x depth at 128K; PROPOSED 2026-11-12)
    "rb-1-of-2": "178bbb52002785c9660c07fddff538ab814692d6591a07e6acacdb6052ad677a",
    "rb-2-of-2": "3aa5832a223178d4560d8931897a8b7128614a9fd113a492bef85626f83b6c51",
}
for _i, _r in ((1, "0:20"), (2, "20:40")):
    _v = f"rb-{_i}-of-2"
    REGISTRY[_v] = {"commit": B_COMMIT, "replace": False, "source": "rb", "sha256": RB_SHA256[_v], "timeout": 41400,
                    "model": M4B, "max_model_len": 65536, "phases": [("rb", _r)], "download": f"outputs/rb_s{_i}"}
RBA_SHA256 = {  # = tools/rba_build.py EXPECTED (read-budget amendment of 2026-11-13: depth-1 limit 5,400 s)
    "rba-1-of-2": "d6a5f8d6041a9ac5278341cde49a920d9c1edcb5ea58bc24a46cc7961a388c43",
    "rba-2-of-2": "38562a174831f88134fcfbc65b25c989371a271a60a9f36d450ce27dd30a3c75",
}
for _i in (1, 2):
    _v = f"rba-{_i}-of-2"
    REGISTRY[_v] = {"commit": B_COMMIT, "replace": False, "source": "rba", "sha256": RBA_SHA256[_v], "timeout": 41400,
                    "model": M4B, "max_model_len": 65536, "phases": [("rb", "0:40")], "download": f"outputs/rba_s{_i}"}
REGISTRY["cp-pilot"] = _cp("cp-pilot", CP_SHA256["cp-pilot"], 7200, [("cppilot", None), ("cppilot_stress", None)], "outputs/cppilot")
for _k in (2, 3, 4):
    for _i, _r in enumerate(_cp_ranges(_k), 1):
        _v = f"cp-main-{_i}-of-{_k}"
        REGISTRY[_v] = _cp(_v, CP_SHA256[_v], 41400, [("m8b2", _r)], f"outputs/m8b2_s{_i}")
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
    if e.get("source") in ("cprime", "rb", "rba"):
        builder = {"cprime": "cprime_build", "rb": "rb_build", "rba": "rba_build"}[e["source"]]
        try:
            spec = importlib.util.spec_from_file_location(builder, os.path.join(HERE, builder + ".py"))
            cb = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cb)
            text = cb.build_text(variant)
        except (Exception, SystemExit) as ex:
            print(f"{e['source']} builder failed: {type(ex).__name__}: {ex}"[:300]); return 4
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
