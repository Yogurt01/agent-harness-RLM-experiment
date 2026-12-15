"""Build the two kernels of the "Map-extract pilot v2" (docs/map-extract-pilot-v2.md). v2 = v1 (tools/me_build.py,
pinned by sha256; docs/map-extract-pilot.md) with exactly two changes to the map-extract step:
  (a) parts of at most 4,000 Qwen3 tokens (v1: 12,000; same cut at line ends);
  (b) max_tokens of an extraction request = 4,096 (v1: the d1 sub-call max_tokens, 1,024; root sub-calls keep 1,024).
The pair (4,000; 4,096) was chosen before registration by the rule of docs/map-extract-pilot-v2.md, "Parameter selection
(deviation)" (tools/me2_select.py; output lengths of v1 only, no score).
Everything else is v1's: fixed prompt (sha256 937d78d7...) and sentence (cbf2837b...), library prompt for the root,
900 s guard, 600 s extraction budget, 8 concurrent requests, sampling settings, start guard 1,620 s, arm ME, run ids
(suffix _ME), d1 settings. Edits on v1's text (each anchor must occur exactly once, else the build is refused):
  V1  M1 header comment names v2;
  V2  ME_CHUNK_TOKENS = 4000;
  V3  new constant ME_MAX_TOKENS = 4096 after ME_CONCURRENCY;
  V4  me_request docstring: max_tokens = ME_MAX_TOKENS;
  V5  rec gets the count field "max_tokens" (ME_MAX_TOKENS);
  V6  me_extract passes ME_MAX_TOKENS (not args.sub_max_tokens) to me_request;
  V7  M7 comment names v2; phase output folder "me2" (v1: "me").
Kernels: me2-oolong-s1, me2-codeqa-s1 (ME_SESSION = the kernel name, cap below).
Read-only on the repository, no network, no push. Exit codes as tools/me_build.py.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/me2_build.py --kernel <name> [--data <LongBench-v2 data.json>] \\
      [--expect-sha <sha256>] [--out <new folder>] [--diff]
"""
import argparse, difflib, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ME_BUILD_SHA = "00214053fdcf14328c463382d2a180f74eef11f140cb5236e7a23bdb1e184e68"  # tools/me_build.py of 15ceba1
import me_build as mb  # noqa: E402

if mb.sha_file(os.path.join(HERE, "me_build.py")) != ME_BUILD_SHA:
    raise SystemExit("me_build.py sha256 differs from the pinned v1 value")

Fail = mb.Fail
sha, load, edit, MAX_BYTES, BASE_META = mb.sha, mb.load, mb.edit, mb.MAX_BYTES, mb.BASE_META
PROMPT, SENTENCE = mb.PROMPT, mb.SENTENCE
PROMPT_SHA256 = "937d78d7b239468be893853f6ae74abf0708ba22f008bcd3e1a72a78e85cba02"  # v1 registration
SENTENCE_SHA256 = "cbf2837b1c1d95a707842afd9cc340d788c09babd4809ac0f0ee842e63b83475"
CHUNK_TOKENS = 4000
EXTRACT_MAX_TOKENS = 4096
CONCURRENCY, BUDGET_S = 8, 600.0  # unchanged from v1
KERNELS = {"me2-oolong-s1": "oolong", "me2-codeqa-s1": "codeqa"}
V1_KERNEL = {"me2-oolong-s1": "me-oolong-s1", "me2-codeqa-s1": "me-codeqa-s1"}
CAPS = {"me2-oolong-s1": 14400, "me2-codeqa-s1": 9000}  # seconds; docs/map-extract-pilot-v2.md, Kernels
START_GUARD_S = mb.START_GUARD_S  # 1620, unchanged
EXPECTED = {  # registration values (docs/map-extract-pilot-v2.md, Kernels); a build with another sha256 is refused
    "me2-oolong-s1": "eef3cb4352d72a973099208a4022892c1bd17e54ab1a14e2c98e3c1c95379a3b",
    "me2-codeqa-s1": "37dcbd597b438a098a6fc082eec51c177ae3434deafa4ebc188d8ef0a1ee374e",
}

V_EDITS = [
    ("# Map-extract pilot (docs/map-extract-pilot.md; tools/me_build.py, edit M1).",
     "# Map-extract pilot v2 (docs/map-extract-pilot-v2.md; tools/me2_build.py on tools/me_build.py, edit M1)."),
    ("ME_CHUNK_TOKENS = 12000\n", "ME_CHUNK_TOKENS = 4000  # v2 (v1: 12000)\n"),
    ("ME_CONCURRENCY = 8\n",
     "ME_CONCURRENCY = 8\nME_MAX_TOKENS = 4096  # v2: max_tokens of an extraction request (v1: the sub-call max_tokens, 1024)\n"),
    ("max_tokens = the sub-call max_tokens, the run's seed)", "max_tokens = ME_MAX_TOKENS, the run's seed)"),
    ('rec = {"chunk_tokens_max": ME_CHUNK_TOKENS,', 'rec = {"chunk_tokens_max": ME_CHUNK_TOKENS, "max_tokens": ME_MAX_TOKENS,'),
    ("me_prompt(ctx, q, i, len(parts), s, e), args.sub_max_tokens, seed,",
     "me_prompt(ctx, q, i, len(parts), s, e), ME_MAX_TOKENS, seed,"),
]
M7_EDITS = [("# Map-extract pilot (tools/me_build.py, edit M7).", "# Map-extract pilot v2 (tools/me2_build.py, edit M7)."),
            ('[{"out": "me", ', '[{"out": "me2", ')]


def me_src():
    t = mb.me_src()
    for old, new in V_EDITS:
        t = edit(t, old, new)
    return t


def build(kernel, with_me=True):
    """The v2 kernel text; with_me=False gives the guarded base without ME (as tools/me_build.build)."""
    if sha(PROMPT) != PROMPT_SHA256 or sha(SENTENCE) != SENTENCE_SHA256:
        raise Fail(4, "fixed texts differ from v1")
    bench = KERNELS[kernel]
    t = mb.base_text(bench)
    if with_me:
        m7 = mb.M7_OOLONG if bench == "oolong" else mb.M7_CODEQA
        for old, new in M7_EDITS:
            m7 = edit(m7, old, new)
        m7 = m7.replace("__SESSION__", json.dumps(kernel)).replace("__START_GUARD__", str(START_GUARD_S)) \
            .replace("__CAP__", str(CAPS[kernel]))
        t = edit(t, mb.G1_ANCHOR, me_src() + "\n" + mb.G1_ANCHOR)
        t = edit(t, mb.M2_OLD, mb.M2_NEW, 2)
        t = edit(t, mb.M3_OLD, mb.M3_NEW)
        t = edit(t, mb.M4_OLD, mb.M4_NEW)
        t = edit(t, mb.M5_OLD, mb.M5_NEW)
        t = edit(t, mb.M6_OLD, mb.M6_NEW)
        t = edit(t, mb.M7_ANCHOR, mb.M7_ANCHOR + m7)
    t = mb.guarded(t)
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    return t


def run_ids(kernel, codeqa_ids=None, h40=None):
    return mb.run_ids(V1_KERNEL[kernel], codeqa_ids, h40)


def check_module(m, kernel, data_path=None):
    bench = KERNELS[kernel]
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, m.ME_SESSION, m.ME_ARMS) != (CAPS[kernel], ["ME"], kernel, ("ME",)):
        raise Fail(5, "session constants differ")
    ph = m.PHASES
    ids = [x["id"] for x in m.CODEQA_TASKS] if bench == "codeqa" else None
    want = run_ids(kernel, ids, m.TASK_SETS["h40"])
    if len(ph) != 1 or ph[0]["only"] != want or len(want) != (40 if bench == "oolong" else 19) or ph[0]["depths"] != "1" \
            or ph[0]["task_set"] != ("h40" if bench == "oolong" else "codeqa") or ph[0]["no_score"] != (bench == "codeqa") \
            or ph[0]["configs"] != "20000:1" or ph[0]["start_guard_s"] != START_GUARD_S or ph[0]["out"] != "me2" \
            or len(set(want)) != len(want):
        raise Fail(5, "phase differs")
    if m.MODELS != [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]:
        raise Fail(5, "model differs")
    if m.R9_ON or m.CLIENT_TIMEOUT_S != 600.0 or m.MAX_MODEL_LEN != 32768 or not m.TASK_GUARD_ON or \
            (m.GUARD_CALL_GRACE_S, m.GUARD_POKE_S, m.GUARD_HARD_GRACE_S, m.GUARD_SUBCALL_CAP) != (5.0, 0.005, 20.0, 2000):
        raise Fail(5, "d1 or guard settings differ")
    if (m.ME_CHUNK_TOKENS, m.ME_MAX_TOKENS, m.ME_CONCURRENCY, m.ME_BUDGET_S) != (CHUNK_TOKENS, EXTRACT_MAX_TOKENS,
                                                                                 CONCURRENCY, BUDGET_S) \
            or m.ME_PROMPT != PROMPT or m.ME_SENTENCE != SENTENCE or m.ME_PROMPT_SHA256 != PROMPT_SHA256 \
            or m.ME_SENTENCE_SHA256 != SENTENCE_SHA256:
        raise Fail(5, "map-extract constants differ")
    if bench == "codeqa" and data_path:
        ts = m.load_codeqa_tasks(data_path)
        if len(ts) != 19 or any(x["gold"] for x in ts):
            raise Fail(5, "load_codeqa_tasks differs")
    return want


def diff_v1(kernel):
    """Unified diff of the v1 kernel runner -> the v2 kernel runner (code only; no dataset text in either)."""
    a, b = mb.build(V1_KERNEL[kernel]).split("\n"), build(kernel).split("\n")
    return [l for l in difflib.unified_diff(a, b, "v1/run_rlm.py", "v2/run_rlm.py", n=0, lineterm="")]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel", choices=sorted(KERNELS), required=True)
    ap.add_argument("--data", default=None)
    ap.add_argument("--expect-sha", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--diff", action="store_true", help="print the v1 -> v2 diff of the runner and exit")
    a = ap.parse_args(argv)
    try:
        if a.diff:
            print("\n".join(diff_v1(a.kernel)))
            return 0
        t = build(a.kernel)
        h = sha(t)
        hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
        with tempfile.TemporaryDirectory() as tmp:
            m = hgb.load_text(t, tmp, f"me2_runner_{a.kernel.replace('-', '_')}")
            want = check_module(m, a.kernel, a.data)
        exp = a.expect_sha or EXPECTED.get(a.kernel)
        if exp and h != exp:
            raise Fail(4, f"built sha256 {h} != expected {exp}")
        meta = dict(BASE_META, id=f"bnnguynhu/rlm-{a.kernel}", title=f"RLM {a.kernel}")
        print(f"kernel {a.kernel}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {len(want)}, cap {CAPS[a.kernel]} s")
        if a.out:
            mb.write(a.out, {"run_rlm.py": t, "kernel-metadata.json": json.dumps(meta, indent=2) + "\n"})
            print(f"written; push (needs approval): ~/.local/bin/kaggle kernels push -p {a.out} "
                  f"--accelerator NvidiaTeslaT4 --timeout {CAPS[a.kernel]}")
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
