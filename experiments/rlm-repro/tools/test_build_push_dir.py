"""Tests of tools/build_push_dir.py (no network, no push; folders in a temporary directory).

P1 every registered variant builds: exit 0, exactly run_rlm.py and kernel-metadata.json, the registered sha256, the
   metadata of the registered commit, the push command with the variant's --timeout.
Refusals (exit code, and no folder left behind): N1 unknown variant (2); N2 --out exists (2, the folder untouched);
N3 a commit that is not in the repository (3); N4 a registered sha256 that does not match (4); N5 the right sha256 but the
wrong commit, where the runner has no M8B_SESSION line (4); N6 a registered --timeout that differs from KAGGLE_BUDGET_S
(5); N7 a registered model that differs (5); N8 a registered output folder that differs (5); N9 an expected
kernel-metadata.json that differs (6); N10 no replacement where one is needed (4).
Second model, redesign (c') (added 2026-11-09; source "cprime", tools/cprime_build.py): P1 covers its 10 variants;
N11 a cp variant whose registered sha256 differs (4); N12 a cp variant whose registered --timeout differs (5); N13 a cp
main variant whose registered task range differs (5).
Read budget x depth at 128K (added 2026-11-12; source "rb", tools/rb_build.py): P1 covers its 2 variants; N14 an rb
variant whose registered sha256 differs (4); N15 an rb variant whose registered model differs (5); N16 an rb variant
whose registered task range differs (5).
Read-budget amendment (added 2026-11-13; source "rba", tools/rba_build.py): P1 covers its 2 variants; N17 an rba variant
whose registered sha256 differs (4); N18 an rba variant whose registered task range differs (5).

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_build_push_dir.py
"""
import contextlib, copy, hashlib, importlib.util, io, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    spec = importlib.util.spec_from_file_location("build_push_dir", os.path.join(HERE, "build_push_dir.py"))
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)

    def run(variant, out, registry=None, metadata=None):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = b.build(variant, out, registry or b.REGISTRY, metadata or b.METADATA)
        return code, buf.getvalue()

    with tempfile.TemporaryDirectory() as tmp:
        ok = True
        for v, e in b.REGISTRY.items():
            out = os.path.join(tmp, v)
            code, text = run(v, out)
            files = sorted(os.listdir(out)) if os.path.isdir(out) else []
            ok &= (code == 0 and files == ["kernel-metadata.json", "run_rlm.py"]
                   and hashlib.sha256(open(os.path.join(out, "run_rlm.py"), "rb").read()).hexdigest() == e["sha256"]
                   and json.load(open(os.path.join(out, "kernel-metadata.json"))) == b.METADATA
                   and f"--accelerator NvidiaTeslaT4 --timeout {e['timeout']}" in text)
        check(f"P1 all {len(b.REGISTRY)} variants (7 registered + 10 of the (c') redesign + 2 of the read-budget experiment "
          "+ 2 of its amendment) build with the registered sha256, two files, metadata and --timeout", ok and len(b.REGISTRY) == 21)

        def refused(name, variant, expect, registry=None, metadata=None, out=None):
            out = out or os.path.join(tmp, "x_" + name.split()[0])
            code, _ = run(variant, out, registry, metadata)
            check(f"{name}: exit {expect}, no folder left", code == expect and not os.path.exists(out))

        refused("N1 unknown variant", "main-4-of-3", 2)
        existing = os.path.join(tmp, "exists")
        os.makedirs(existing)
        open(os.path.join(existing, "keep.txt"), "w").write("x")
        code, _ = run("pilot", existing)
        check("N2 --out exists: exit 2, folder untouched", code == 2 and os.listdir(existing) == ["keep.txt"])

        def reg(variant, **changes):
            r = copy.deepcopy(b.REGISTRY)
            r[variant].update(changes)
            return r
        refused("N3 unknown commit", "pilot", 3, reg("pilot", commit="0" * 40))
        refused("N4 registered sha256 differs", "b131k", 4, reg("b131k", sha256="0" * 64))
        refused("N5 right sha256, wrong commit (version-16 runner)", "pilot", 4,
                reg("pilot", commit="66c839a8431e8720587eb91d8470da4e9681eb02"))
        refused("N6 registered --timeout differs", "main-1-of-2", 5, reg("main-1-of-2", timeout=37800))
        refused("N7 registered model differs", "b131k", 5, reg("b131k", model=b.M8B))
        refused("N8 registered output folder differs", "main-2-of-3", 5, reg("main-2-of-3", phases=[("m8b", "0:14")]))
        refused("N9 expected kernel-metadata.json differs", "pilot", 6, None, {**b.METADATA, "enable_internet": "false"})
        refused("N10 no replacement where one is needed", "main-1-of-2", 4, reg("main-1-of-2", replace=False))
        refused("N11 cp variant, registered sha256 differs", "cp-pilot", 4, reg("cp-pilot", sha256="0" * 64))
        refused("N12 cp variant, registered --timeout differs", "cp-pilot", 5, reg("cp-pilot", timeout=5400))
        refused("N13 cp main variant, registered task range differs", "cp-main-2-of-4", 5, reg("cp-main-2-of-4", phases=[("m8b2", "0:10")]))
        refused("N14 rb variant, registered sha256 differs", "rb-1-of-2", 4, reg("rb-1-of-2", sha256="0" * 64))
        refused("N15 rb variant, registered model differs", "rb-2-of-2", 5, reg("rb-2-of-2", model=b.M8B))
        refused("N16 rb variant, registered task range differs", "rb-2-of-2", 5, reg("rb-2-of-2", phases=[("rb", "0:20")]))
        refused("N17 rba variant, registered sha256 differs", "rba-1-of-2", 4, reg("rba-1-of-2", sha256="0" * 64))
        refused("N18 rba variant, registered task range differs", "rba-2-of-2", 5, reg("rba-2-of-2", phases=[("rb", "20:40")]))
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
