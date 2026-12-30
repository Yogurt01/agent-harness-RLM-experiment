"""Build the kernels of PS (prompt sensitivity; registration docs/ps.md).

The PS runner = the approved mi-neu-a runner of tools/mi_build.py (run_rlm.py sha256 c4818001..., built and checked
here) + four edits; nothing else changes (tools/test_ps.py D1):
  P1  MI_TEXTS gets "NEUB": NEU_B_TEXT (a second neutral text, length within 5% of NEU_TEXT, no instruction word);
      _mi_texts_sha and MI_TEXTS_SHA256 cover [MI, NEU, MI_SEP, NEUB];
  P2  CG_ARMS gets "NEUB" (row label, run-id suffix and passive coverage records as B1R and NEU);
  P3  task set ps40: the shard sha256 values and groups of imdb, metaphors, multinli at 16K, PS_DATASETS, OOLONG_IDS_PS
      (tools/ps_tasks.json), TASK_SETS["ps40"], TASK_LENGTHS, TASK_GROUPS, assertions;
  P4  the session block (edit M5 of tools/mi_build.py) with the PS session: one phase, explicit run list, cap, arms.
Arms: B1R (B1', no insertion), NEU (NEU-A = NEU_TEXT, unchanged), NEUB (NEU-B). With MI_ON = False the arms NEU and
NEUB send exactly B1R's requests (tools/test_ps.py D2).
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or checks.
Read-only on the repository, no network, no push.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ps_build.py --kernel <ps-a|ps-b> [--out <new folder>]
"""
import argparse, hashlib, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cg_build as cb  # noqa: E402
import mi_build as mb  # noqa: E402

MI_BUILD_SHA = "6a2f4c85cf35356d4002dd62db5155610db9e2252d6d49095353f4a93d354d10"  # tools/mi_build.py as committed (builds the approved mi-neu-a runner)
Fail, sha, edit, MAX_BYTES, BASE_META = cb.Fail, cb.sha, cb.edit, cb.MAX_BYTES, cb.BASE_META
BASE_KERNEL = "mi-neu-a"

# ------------------------------------------------------------------ NEU-B (fixed before any run)
NEU_B_TEXT = ("[Harness note] The harness places this paragraph here as a constant string, identical across the session. "
              "It is bookkeeping text only: it names no data, no tool and no goal. The wording was fixed in advance and is "
              "not related to the material around it. The model, the sampling settings and the context window are the same "
              "as in a session without this paragraph.")


def texts_sha():
    return sha(json.dumps([mb.MI_TEXT, mb.NEU_TEXT, mb.MI_SEP, NEU_B_TEXT]))


# ------------------------------------------------------------------ task set (tools/ps_tasks.json)
TASKS_JSON = os.path.join(HERE, "ps_tasks.json")
PS_SHARDS = {  # LFS sha256 at the pinned revision (tools/oolong_inventory.json)
    "imdb": ("data/test-00011-of-00041.parquet", "478fb239a8233a0e85a9c8bad5ae3c99046f9557f1a2d4a006df8ca59e6decba"),
    "metaphors": ("data/test-00001-of-00041.parquet", "fe741b6fe149eab954ef95ef92b51015bd77cb047bbd77270538944e373fd0e3"),
    "multinli": ("data/test-00024-of-00041.parquet", "582c630afc2b64f3f48d84925eaf6948c6fe9f035b089e4bdfe10b57f7dd13f8"),
}


def ps_tasks():
    d = json.load(open(TASKS_JSON))
    ids = d["ps40"]
    if len(ids) != 40 or len(set(ids)) != 40 or sha(json.dumps(ids)) != d["ps40_sha256"] or \
            sorted(ids) != sorted(i for v in d["picks"].values() for i in v) or \
            {k: len(v) for k, v in d["picks"].items()} != {"imdb": 14, "metaphors": 13, "multinli": 13}:
        raise Fail(5, "tools/ps_tasks.json is inconsistent")
    return ids, d["picks"]


# ------------------------------------------------------------------ edits
def p1(t):
    new = {"MI": mb.MI_TEXT, "NEU": mb.NEU_TEXT, "NEUB": NEU_B_TEXT}
    t = edit(t, "MI_TEXTS = " + json.dumps({"MI": mb.MI_TEXT, "NEU": mb.NEU_TEXT}) + "\n", "MI_TEXTS = " + json.dumps(new) + "\n")
    t = edit(t, "MI_TEXTS_SHA256 = " + json.dumps(mb.texts_sha()) + "\n", "MI_TEXTS_SHA256 = " + json.dumps(texts_sha()) + "\n")
    return edit(t, '    return _h.sha256(json.dumps([MI_TEXTS["MI"], MI_TEXTS["NEU"], MI_SEP]).encode()).hexdigest()\n',
                '    return _h.sha256(json.dumps([MI_TEXTS["MI"], MI_TEXTS["NEU"], MI_SEP, MI_TEXTS["NEUB"]]).encode()).hexdigest()  # PS, P1\n')


P2_OLD = mb.M2_NEW
P2_NEW = 'CG_ARMS = ("B2", "CF", "B1R", "MI", "NEU", "NEUB")  # B1 re-run (tools/b1r_build.py, R1); arms MI, NEU (tools/mi_build.py, M2); NEUB (tools/ps_build.py, P2)\n'
P3_ANCHOR = "assert all(TASK_GROUPS[i] in OOLONG_GROUP_SHARDS for i in TASK_GROUPS)\n"


def p3_block(ids, picks):
    return ("# PS (prompt sensitivity; docs/ps.md; tools/ps_build.py, edit P3): task set ps40 = 40 OOLONG-synth test tasks at\n"
            "# 16K of imdb, metaphors, multinli (tools/ps_prepare.py: strata 14 / 13 / 13, random.Random(20261230)); shard\n"
            "# reference LFS sha256 from tools/oolong_inventory.json (a mismatch is fatal).\n"
            "OOLONG_SHARD_SHA256S.update({\n"
            + "".join(f"    {json.dumps(n)}: {json.dumps(h)},\n" for n, h in PS_SHARDS.values()) +
            "})\nOOLONG_GROUP_SHARDS.update({\n"
            + "".join(f'    ("test", {json.dumps(ds)}, 16384): [{json.dumps(n)}],\n' for ds, (n, _) in PS_SHARDS.items()) +
            "})\nPS_DATASETS = " + json.dumps(picks) + "\n"
            "OOLONG_IDS_PS = " + json.dumps(ids) + "  # run order (tools/ps_tasks.json, ps40)\n"
            'TASK_SETS["ps40"] = OOLONG_IDS_PS\n'
            "TASK_LENGTHS.update({i: 16384 for i in OOLONG_IDS_PS})\n"
            'TASK_GROUPS.update({i: ("test", ds, 16384) for ds, v in PS_DATASETS.items() for i in v})\n'
            "assert sorted(OOLONG_IDS_PS) == sorted(i for v in PS_DATASETS.values() for i in v) and len(set(OOLONG_IDS_PS)) == 40\n"
            "assert all(TASK_GROUPS[i] in OOLONG_GROUP_SHARDS for i in OOLONG_IDS_PS) and sorted(TASK_GROUPS) == sorted(TASK_LENGTHS)\n")


# ------------------------------------------------------------------ kernels
ARMS = ["B1R", "NEU", "NEUB"]
DET_POS = (0, 20)
CAP_S = 40000
# name: (main seed, determinism seed)
KERNELS = {"ps-a": (1, 2), "ps-b": (2, 1)}
# registered sha256 of run_rlm.py (docs/ps.md; values = check K1 of outputs/ps_test.txt)
EXPECTED = {
    "ps-a": "f1df4669ba6bd478b2e0288090911a2fdb584b65b3f7ec808069595a0ac97da2",
    "ps-b": "0fddfe8f66cf4ab79a7ab6e0039e4c551eb8179128a919de80c965954608e4bd",
}


def run_ids(kernel, ids):
    s, d = KERNELS[kernel]
    return [f"oolong_{t}_d1_L20000_s{s}_{a}" for t in ids for a in ARMS] + [f"oolong_{ids[i]}_d1_L20000_s{d}_B1R" for i in DET_POS]


P4_BLOCK = '''
# PS (prompt sensitivity; docs/ps.md; tools/ps_build.py, edit P4, replacing the MI session of edit M5). One phase: the
# arms B1R, NEU, NEUB at depth 1 on task set ps40 at the kernel's seed (task-major; per task and seed the arms back to
# back), plus the B1R determinism re-runs of the other seed at task positions 0 and 20. Explicit run list.
MI_SESSION = __SESSION__


def mi_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != __SESSION__:
        raise ValueError(f"unknown MI_SESSION {session!r}")
    return [__PHASE__], __CAP__, __ARMS__


M8B_SESSION = MI_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = mi_session_phases(MI_SESSION)
'''


def phase(kernel, ids):
    return ('{"out": "ps", "configs": "20000:1,20000:2", "depths": "1", "arms": "L", "task_set": "ps40", '
            '"no_score": False, "only": ' + json.dumps(run_ids(kernel, ids)) + ', "reserve_s": 0}')


def mi_block(kernel):
    """The M5 block of the base kernel exactly as tools/mi_build.py inserts it."""
    _, bench, arms, seeds, det, cap = mb.KERNELS[kernel]
    all_arms = arms + (["B1R"] if det else [])
    return mb.M5_BLOCK.replace("__SESSION__", json.dumps(kernel)).replace("__PHASE__", mb.phase(kernel)) \
        .replace("__CAP__", str(cap)).replace("__ARMS__", json.dumps(all_arms))


def p4_block(kernel, ids):
    return P4_BLOCK.replace("__SESSION__", json.dumps(kernel)).replace("__PHASE__", phase(kernel, ids)) \
        .replace("__CAP__", str(CAP_S)).replace("__ARMS__", json.dumps(ARMS))


def base(on=True):
    if sha(open(os.path.join(HERE, "mi_build.py"), "rb").read()) != MI_BUILD_SHA:
        raise Fail(4, "tools/mi_build.py differs from the pinned version")
    t = mb.build(BASE_KERNEL, on=on)
    if on and sha(t) != mb.EXPECTED[BASE_KERNEL]:
        raise Fail(4, "the mi-neu-a runner differs from its registered sha256")
    return t


def build(kernel, on=True):
    if len(NEU_B_TEXT) > mb.MI_MAX_CHARS or abs(len(NEU_B_TEXT) / len(mb.NEU_TEXT) - 1) > mb.NEU_TOL:
        raise Fail(5, "NEU_B_TEXT length out of bounds")
    ids, picks = ps_tasks()
    t = base(on)
    t = p1(t)
    t = edit(t, P2_OLD, P2_NEW)
    t = edit(t, P3_ANCHOR, P3_ANCHOR + p3_block(ids, picks))
    t = edit(t, mi_block(BASE_KERNEL), p4_block(kernel, ids))
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    return t


def check_module(m, kernel):
    ids, picks = ps_tasks()
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, m.MI_SESSION, m.CG_ARMS, m.CG_B2_PROMPT_ARMS, m.B1R_LIBRARY_PROMPT) != \
            (CAP_S, ARMS, kernel, ("B2", "CF", "B1R", "MI", "NEU", "NEUB"), ("B2", "CF"), True):
        raise Fail(5, "session constants differ")
    if (m.MI_TEXTS, m.MI_SEP, m.MI_TEXTS_SHA256) != ({"MI": mb.MI_TEXT, "NEU": mb.NEU_TEXT, "NEUB": NEU_B_TEXT}, mb.MI_SEP, texts_sha()) \
            or m._mi_texts_sha() != texts_sha() or not m.MI_ON:
        raise Fail(5, "texts differ")
    if list(m.TASK_SETS["ps40"]) != ids or m.PS_DATASETS != picks or \
            any(m.TASK_GROUPS[i] != ("test", ds, 16384) for ds, v in picks.items() for i in v) or \
            any(m.OOLONG_SHARD_SHA256S[n] != h for n, h in PS_SHARDS.values()):
        raise Fail(5, "task set differs")
    want = run_ids(kernel, ids)
    ph = m.PHASES
    if len(ph) != 1 or ph[0]["only"] != want or len(set(want)) != 122 or ph[0]["depths"] != "1" or ph[0]["no_score"] \
            or ph[0]["configs"] != "20000:1,20000:2" or ph[0]["task_set"] != "ps40" or ph[0]["out"] != "ps":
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
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    try:
        t = build(a.kernel)
        h = sha(t)
        hgb = cb.load("hg_build", os.path.join(HERE, "hg_build.py"))
        with tempfile.TemporaryDirectory() as tmp:
            want = check_module(hgb.load_text(t, tmp, f"ps_runner_{a.kernel.replace('-', '_')}"), a.kernel)
        exp = EXPECTED.get(a.kernel)
        if exp and h != exp:
            raise Fail(4, f"built sha256 {h} != expected {exp}")
        print(f"kernel {a.kernel}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {len(want)}, cap {CAP_S} s")
        if a.out:
            if not exp:
                raise Fail(5, f"kernel {a.kernel} not registered (no sha256): no kernel folder is written")
            meta = dict(BASE_META, id=f"bnnguynhu/rlm-{a.kernel}", title=f"RLM {a.kernel}")
            cb.write(a.out, {"run_rlm.py": t, "kernel-metadata.json": json.dumps(meta, indent=2) + "\n"})
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
