"""Build the two kernels of the "B1 re-run" (docs/b1-rerun.md): arm B1R = B1's prompt (the library's RLM_SYSTEM_PROMPT +
ORCHESTRATOR_ADDENDUM, metadata message with the sentence "Each sub-LLM call can handle roughly ~100k tokens at once."),
run in the current runner of the coverage gate's arm B2 (kernel cg-b2-oolong, sha256 0a403aeb..., built by
tools/cg_build.py, pinned below): deadline guard 900 s, timeouts, sampling, tasks, seeds, turns and the passive
coverage records unchanged.
Edits on the cg-b2-oolong text (each anchor must occur exactly the stated number of times, else the build is refused):
  R1  CG_ARMS gets "B1R" (so B1R takes B2's row label, run-id suffix and passive coverage records) and two constants:
      B1R_LIBRARY_PROMPT = True and CG_B2_PROMPT_ARMS = the arms that get B2's prompt (B2, CF; B1R only if
      B1R_LIBRARY_PROMPT is False);
  R2  run_one (E2 of cg_build): the B2 system prompt (cg_system_prompt, orchestrator=False) only for CG_B2_PROMPT_ARMS;
      B1R keeps the library's default (no custom prompt, orchestrator=True by the library's default);
  R3  run_one (E5 of cg_build): the metadata sentence is removed only for CG_B2_PROMPT_ARMS; B1R keeps it;
  R4  session block (E7 of cg_build): session name, CG_ARM = "B1R", seeds of the kernel, configs, cap 9,000 s.
With B1R_LIBRARY_PROMPT = False, arm B1R runs exactly as arm B2 (tools/test_b1r.py D2: same request bodies).
Kernels: b1r-s12 (seeds 1-2, 80 runs), b1r-s34 (seeds 3-4, 80 runs). Read-only on the repository, no network, no push.
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or checks.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/b1r_build.py --kernel <name> [--expect-sha <sha256>] [--out <new folder>]
"""
import argparse, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cg_build as cb  # noqa: E402

CG_BUILD_SHA = "090b8c9482467aae9f021a0bdb68370841f774569a9c1d405d897b3246b06b6e"  # tools/cg_build.py as committed
B2_KERNEL = "cg-b2-oolong"
B2_SHA = "0a403aebfc7ce851f7512592e88b984daa68388def491eab9f1989690cecf224"  # registration of the coverage gate
CAP_S = 9000
KERNELS = {"b1r-s12": (1, 2), "b1r-s34": (3, 4)}
EXPECTED = {  # registration values (docs/b1-rerun.md); a build with another sha256 is refused
    "b1r-s12": "20dd9d2b5a2209dec7de6e9119551a32abbdccf31e98d29489eac4b3ca84d56b",
    "b1r-s34": "6d1df86155b27090c64d8aff2b5de4765777b92ee788f16358608b6c19f6d49d",
}
Fail, sha, edit, MAX_BYTES, BASE_META = cb.Fail, cb.sha, cb.edit, cb.MAX_BYTES, cb.BASE_META

R1_OLD = 'CG_ARMS = ("B2", "CF")\n'
R1_NEW = ('CG_ARMS = ("B2", "CF", "B1R")  # B1 re-run (tools/b1r_build.py, R1)\n'
          'B1R_LIBRARY_PROMPT = True  # B1R: library prompt + orchestrator addendum + metadata sentence, as B1\n'
          'CG_B2_PROMPT_ARMS = ("B2", "CF") + (() if B1R_LIBRARY_PROMPT else ("B1R",))\n')
R2_OLD = '    if depth == 1 and arm in CG_ARMS:  # coverage gate (tools/cg_build.py, E2)\n'
R2_NEW = '    if depth == 1 and arm in CG_B2_PROMPT_ARMS:  # coverage gate (tools/cg_build.py, E2); B1R: R2\n'
R3_OLD = 'metadata_without_subcall_sentence((depth == 0 and arm in ("Pc", "L0")) or (depth == 1 and arm in CG_ARMS))'
R3_NEW = 'metadata_without_subcall_sentence((depth == 0 and arm in ("Pc", "L0")) or (depth == 1 and arm in CG_B2_PROMPT_ARMS))'


def r4_edits(kernel):
    s = KERNELS[kernel]
    return [('CG_SESSION = "cg-b2-oolong"\n', f'CG_SESSION = {json.dumps(kernel)}\n', 1),
            ('CG_ARM = "B2"\n', 'CG_ARM = "B1R"\n', 1),
            ('    if session != "cg-b2-oolong":\n', f'    if session != {json.dumps(kernel)}:\n', 1),
            ('for t in TASK_SETS["h40"] for s in (1, 2, 3, 4)]\n    return [{"out": f"cg_{CG_ARM.lower()}", '
             '"configs": "20000:1,20000:2,20000:3,20000:4",',
             f'for t in TASK_SETS["h40"] for s in {s}]\n    return [{{"out": f"cg_{{CG_ARM.lower()}}", '
             f'"configs": "20000:{s[0]},20000:{s[1]}",', 1),
            ('"only": only, "reserve_s": 0}], 39600, [CG_ARM]\n', f'"only": only, "reserve_s": 0}}], {CAP_S}, [CG_ARM]\n', 1)]


def b2_text():
    t = cb.build(B2_KERNEL)
    if sha(t) != B2_SHA:
        raise Fail(4, "the cg-b2-oolong runner differs from the coverage gate's registered sha256")
    return t


def build(kernel, library_prompt=True):
    """The B1' kernel text; library_prompt=False gives the test variant in which B1R gets B2's prompt and metadata."""
    t = b2_text()
    t = edit(t, R1_OLD, R1_NEW if library_prompt else R1_NEW.replace("B1R_LIBRARY_PROMPT = True", "B1R_LIBRARY_PROMPT = False"))
    t = edit(t, R2_OLD, R2_NEW)
    t = edit(t, R3_OLD, R3_NEW)
    for old, new, n in r4_edits(kernel):
        t = edit(t, old, new, n)
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    return t


def run_ids(kernel, h40):
    return [f"oolong_{t}_d1_L20000_s{s}_B1R" for t in h40 for s in KERNELS[kernel]]


def check_module(m, kernel):
    s = KERNELS[kernel]
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, m.CG_SESSION, m.CG_ARMS, m.CG_ARM, m.B1R_LIBRARY_PROMPT, m.CG_B2_PROMPT_ARMS) != \
            (CAP_S, ["B1R"], kernel, ("B2", "CF", "B1R"), "B1R", True, ("B2", "CF")):
        raise Fail(5, "session constants differ")
    ph = m.PHASES
    want = run_ids(kernel, m.TASK_SETS["h40"])
    if len(ph) != 1 or ph[0]["only"] != want or len(want) != 80 or ph[0]["depths"] != "1" or ph[0]["task_set"] != "h40" \
            or ph[0]["no_score"] is not False or ph[0]["configs"] != f"20000:{s[0]},20000:{s[1]}" or len(set(want)) != 80 \
            or ph[0]["out"] != "cg_b1r":
        raise Fail(5, "phase differs")
    if m.MODELS != [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]:
        raise Fail(5, "model differs")
    if m.R9_ON or m.CLIENT_TIMEOUT_S != 600.0 or m.MAX_MODEL_LEN != 32768 or not m.TASK_GUARD_ON or \
            (m.GUARD_CALL_GRACE_S, m.GUARD_POKE_S, m.GUARD_HARD_GRACE_S, m.GUARD_SUBCALL_CAP) != (5.0, 0.005, 20.0, 2000):
        raise Fail(5, "d1 or guard settings differ")
    return want


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel", choices=sorted(KERNELS), required=True)
    ap.add_argument("--expect-sha", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    try:
        if cb.sha_file(os.path.join(HERE, "cg_build.py")) != CG_BUILD_SHA:
            raise Fail(4, "tools/cg_build.py differs from the pinned version")
        t = build(a.kernel)
        h = sha(t)
        hgb = cb.load("hg_build", os.path.join(HERE, "hg_build.py"))
        with tempfile.TemporaryDirectory() as tmp:
            want = check_module(hgb.load_text(t, tmp, f"b1r_runner_{a.kernel.replace('-', '_')}"), a.kernel)
        exp = a.expect_sha or EXPECTED.get(a.kernel)
        if exp and h != exp:
            raise Fail(4, f"built sha256 {h} != expected {exp}")
        meta = dict(BASE_META, id=f"bnnguynhu/rlm-{a.kernel}", title=f"RLM {a.kernel}")
        print(f"kernel {a.kernel}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {len(want)}, cap {CAP_S} s")
        if a.out:
            cb.write(a.out, {"run_rlm.py": t, "kernel-metadata.json": json.dumps(meta, indent=2) + "\n"})
            print(f"written; push (needs approval): ~/.local/bin/kaggle kernels push -p {a.out} "
                  f"--accelerator NvidiaTeslaT4 --timeout {CAP_S}")
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
