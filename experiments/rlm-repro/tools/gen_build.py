"""Build the two kernels of "Generalization G: HA against d1 on agnews, yahoo and spam (16K)" (registered 2026-12-10).
Read-only on the repository, no network, no push: each target writes one new folder (outside the repository) and prints
the push command for a push that needs the project lead's approval.

Target "labelling" (session 1): kernel_labelcheck/gl_src.py (sha256 GL_SRC_SHA) filled as tools/fc_build.py fills
fc_src.py (helpers from kernel/run_rlm.py of commit 5015be1, fill and r1_prompt from tools/sf_prepare.py; tools/fc_build.py
imported, sha256 pinned); kernel input and request list from tools/gen_prepare.py, sha256 as in tools/gen_units.json;
checks: compiles, < 1 MiB, constants, the kernel's load_spec rebuilds the registered request list. Private kernel
bnnguynhu/rlm-gen-labelling, cap LABEL_CAP_S.

Target "runner" (session 2: d1 and the HA planner): the ha-a runner of version 32 (tools/ha_build.build_text, pinned
there) with the generic label lookup (tools/hg_build.make_generic, edits G1-G3; the metadata label set of the six G
windows) and these fixed text edits (each anchor must occur exactly once, else the build is refused; no library file
and no registered tool is edited):
  N0  HA_CODES = the W0 codes of session 1 (tools/gen_analysis.py codes; one character per data line, keyed by the
      window sha256), from --codes; --placeholder-codes builds with "u" codes for the size check only (refused for a
      push: the folder gets no kernel-metadata.json);
  N1  after the TASK_GROUPS asserts: the agnews and spam shard groups (tools/dataset_config.shards, LFS sha256 of
      tools/oolong_inventory.json), the 108 task ids with their groups, TASK_SETS "gen_cmp" (79 comparison tasks, round
      robin over the datasets) and "gen_all" (gen_cmp, then the 29 count_one tasks), GEN_LIST_LINES (the list line of
      every dataset whose context lacks the label list: spam), gen_list_line() and gen_planner_user();
  N2  question_instruction: for a dataset in GEN_LIST_LINES, _INSTANCE_INSTRUCTION + "\\n" + its list line (d1 and HA
      share the root prompt);
  N3  ha_run_one: the planner's user message = gen_planner_user(root prompt, metadata labels): the root prompt plus
      "\\n\\n" + the list line, unless the root prompt already holds it;
  N4  after the ha phases line: session "gen-a": phase gen_ha (arm HA, the 108 tasks x planner seeds 1-4), then gen_d1_s1
      and gen_d1_s2 (arm "lib" = d1, the 79 comparison tasks, seed 1, then seed 2); cap RUNNER_CAP_S.
The built runner holds label names (dataset content): it is written only outside the repository and never committed.
Rule for session 2 (registered): after session 1, the runner is built with the real W0 codes; its sha256 is recorded in
LOG.md and committed before session 2 is pushed; just before the push it is built again with --expect-sha <that sha256>,
which refuses (exit 4, no folder) a runner with another sha256.
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or rebuild.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/gen_build.py labelling --kinput kernel_labelcheck/gl_kinput.json \\
      --spec kernel_labelcheck/gl_spec.json --out <new folder>
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/gen_build.py runner --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      (--codes kernel_labelcheck/gen_codes.json [--expect-sha <recorded sha256>] | --placeholder-codes) --out <new folder>
"""
import argparse, ast, base64, hashlib, importlib.machinery, importlib.util, json, os, re, shutil, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_X = os.path.join(HERE, "..")
FC_BUILD_SHA = "ad02d7f23c52eb4a6a0b0d564715f824e26931497c1b6839299e3b7cb067e4b6"
GL_SRC_SHA = "3e41f4c0341a2beb3a8196b723380a19629be396346c9e60563ffe96c2577647"
GEN_PREPARE_SHA = "2cd403542e31b81f042844d0bc62e73fa22c58a91fda2e7be91b3e612f442a6d"
LABEL_CAP_S = 3600
RUNNER_CAP_S = 41400
MAX_BYTES = 1048576
GL_ARMS = [f"{d}_W{j}" for d in ("agnews", "yahoo", "spam") for j in range(4)]
GL_METADATA = {"id": "bnnguynhu/rlm-gen-labelling", "title": "RLM Gen Labelling", "code_file": "gl_vllm.py",
               "language": "python", "kernel_type": "script", "is_private": "true", "enable_gpu": "true",
               "enable_tpu": "false", "enable_internet": "true", "machine_shape": "NvidiaTeslaT4",
               "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}
RUNNER_METADATA = {**GL_METADATA, "id": "bnnguynhu/rlm-gen-16k", "title": "RLM Gen 16K", "code_file": "run_rlm.py"}
SPLIT = {"agnews": "test", "yahoo": "test", "spam": "validation"}

N0_RE = re.compile(r"^HA_CODES = .*$", re.M)
N1_ANCHOR = "assert all(TASK_GROUPS[i] in OOLONG_GROUP_SHARDS for i in TASK_GROUPS)\n"
N2_OLD = '    return _QUESTION_INSTRUCTION if dataset == "trec_coarse" else _INSTANCE_INSTRUCTION\n'
N2_NEW = ('    if dataset in GEN_LIST_LINES:  # generalization G (tools/gen_build.py, edit N2): the label list line\n'
          '        return _INSTANCE_INSTRUCTION + "\\n" + GEN_LIST_LINES[dataset]\n' + N2_OLD)
N3_OLD = '{"role": "user", "content": task["root_prompt"]}'
N3_NEW = '{"role": "user", "content": gen_planner_user(task["root_prompt"], labels)}'
N4_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = ha_session_phases(HA_SESSION)\n"
N1_BLOCK = '''
# Generalization G (registered 2026-12-10; tools/gen_build.py, edit N1): agnews (test) and spam (validation) shard groups
# at 16K (yahoo's exists), the 108 tasks (79 comparison + 29 count_one; fixed rule of tools/gen_prepare.py), task sets
# gen_cmp and gen_all, and the label list line of every dataset whose context lacks the list.
OOLONG_SHARD_SHA256S.update(__SHARD_SHA__)
OOLONG_GROUP_SHARDS.update(__GROUPS__)
GEN_TASKS = __TASKS__
TASK_SETS["gen_cmp"] = __CMP__
TASK_SETS["gen_all"] = __CMP__ + __C1__
for _ds, _kinds in GEN_TASKS.items():
    for _i in _kinds["comparison"] + _kinds["count_one"]:
        TASK_LENGTHS[_i] = 16384
        TASK_GROUPS[_i] = (__SPLIT__[_ds], _ds, 16384)
assert len(TASK_SETS["gen_cmp"]) == 79 and len(set(TASK_SETS["gen_all"])) == 108
assert all(TASK_GROUPS[i] in OOLONG_GROUP_SHARDS for i in TASK_SETS["gen_all"])
GEN_LIST_LINES = __LIST_LINES__


def gen_list_line(labels: list) -> str:
    """The label list line (tools/gen_prepare.list_line)."""
    return f"The label of each instance is one of {len(labels)} categories: " + ", ".join(f"'{l}'" for l in labels) + "."


def gen_planner_user(root_prompt: str, labels: list) -> str:
    """The planner's user message (edit N3): the root prompt plus the metadata label list line, unless it holds it."""
    if not labels:
        return root_prompt
    line = gen_list_line(labels)
    return root_prompt if line in root_prompt else root_prompt + "\\n\\n" + line

'''
N4_BLOCK = '''
# Generalization G (registered 2026-12-10; tools/gen_build.py, edit N4). Replaces the ha phases: arm HA on the 108 tasks x
# planner seeds 1-4 (gen_ha), then d1 (arm "lib") on the 79 comparison tasks, seed 1 (gen_d1_s1), then seed 2 (gen_d1_s2).
GEN_SESSION = "gen-a"


def gen_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    """(PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS) of the generalization session."""
    if session != "gen-a":
        raise ValueError(f"unknown GEN_SESSION {session!r}")
    cmp_, all_ = TASK_SETS["gen_cmp"], TASK_SETS["gen_all"]
    ha = [f"oolong_{t}_d1_L20000_s{s}_HA" for t in all_ for s in (1, 2, 3, 4)]
    d1 = {s: [f"oolong_{t}_d1_L20000_s{s}" for t in cmp_] for s in (1, 2)}
    common = {"depths": "1", "arms": "L", "no_score": False, "reserve_s": 0}
    return [{"out": "gen_ha", "configs": "20000:1,20000:2,20000:3,20000:4", "task_set": "gen_all", "only": ha, **common},
            {"out": "gen_d1_s1", "configs": "20000:1", "task_set": "gen_cmp", "only": d1[1], **common},
            {"out": "gen_d1_s2", "configs": "20000:2", "task_set": "gen_cmp", "only": d1[2], **common}], __CAP__, ["lib", "HA"]


M8B_SESSION = GEN_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = gen_session_phases(GEN_SESSION)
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


def load_pinned(name, digest):
    path = os.path.join(HERE, f"{name}.py")
    if sha(open(path, "rb").read()) != digest:
        raise Fail(4, f"tools/{name}.py differs from the pinned sha256")
    return load(name, path)


# ---------------------------------------------------------------- labelling kernel
def build_labelling(kinput_path, spec_path, record_path, src_path, src_sha=GL_SRC_SHA):
    fb = load_pinned("fc_build", FC_BUILD_SHA)
    src = open(src_path).read()
    if sha(src) != src_sha:
        raise Fail(4, "kernel template sha256 differs from the registered value")
    rec = json.load(open(record_path))
    kin, spec = open(kinput_path, "rb").read(), open(spec_path, "rb").read()
    if sha(kin) != rec["kinput_sha256"] or sha(spec) != rec["spec_sha256"]:
        raise Fail(4, "kernel input or request-list sha256 differs from tools/gen_units.json")
    if src.count("__HELPERS__") != 2 or src.count("__PROMPT_FNS__") != 2 or src.count("__CAP__") != 1 \
            or src.count('"__SPEC_B64__"') != 1 or src.count('"__SPEC_SHA__"') != 1:
        raise Fail(5, "template placeholders")
    try:
        helpers = fb.extract(fb.runner_text(), fb.HELPERS, fb.CONSTS)
        fns = fb.extract(fb.sf_prepare_text(), fb.PROMPT_FNS)
    except fb.Fail as e:
        raise Fail(e.code, str(e))
    head, tail = src.rsplit("__HELPERS__", 1)
    out = head + helpers + tail
    head, tail = out.rsplit("__PROMPT_FNS__", 1)
    out = (head + fns + tail).replace("__CAP__", str(LABEL_CAP_S))
    out = out.replace('"__SPEC_B64__"', '"' + base64.b64encode(zlib.compress(kin, 9)).decode() + '"')
    out = out.replace('"__SPEC_SHA__"', '"' + sha(spec) + '"')
    try:
        compile(out, "gl_vllm.py", "exec")
    except SyntaxError as e:
        raise Fail(5, f"built kernel does not compile: {e}")
    if len(out.encode()) >= MAX_BYTES:
        raise Fail(5, f"built kernel has {len(out.encode())} bytes (limit {MAX_BYTES})")
    tree = ast.parse(out)
    want = {**fb.WANT, "BUDGET_S": {"1": LABEL_CAP_S}, "ARMS": GL_ARMS}
    consts = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
              and len(n.targets) == 1 and getattr(n.targets[0], "id", None) in want}
    if consts != want:
        raise Fail(5, f"kernel constants differ: {consts}")
    k = fb.load_built(out)
    try:
        rebuilt = k.spec_bytes(k.load_spec())
    except RuntimeError as e:
        raise Fail(5, f"the kernel's rebuild fails: {e}")
    if rebuilt != spec:
        raise Fail(5, "the kernel's rebuilt request list differs from the registered bytes")
    return out


# ---------------------------------------------------------------- runner (session 2)
def runner_inputs(shards):
    gp = load_pinned("gen_prepare", GEN_PREPARE_SHA)
    rec = json.load(open(os.path.join(HERE, "gen_units.json")))
    try:
        _, _, rec2, labels, list_lines = gp.build_inputs(shards)
        wl = gp.window_labels_by_sha(shards)
    except gp.Fail as e:
        raise Fail(5, f"gen_prepare: {e}")
    for k in ("tasks", "comparison_order", "count_one_order", "list_in_context", "windows"):
        if rec2[k] != rec[k]:
            raise Fail(4, f"gen_prepare gives another {k} than tools/gen_units.json")
    return gp, rec, labels, list_lines, wl


def build_runner(shards, codes):
    """codes: {window sha256: code string} or None (placeholder "u" codes; size check only)."""
    gp, rec, labels, list_lines, wl = runner_inputs(shards)
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    hgb = load("hg_build", os.path.join(HERE, "hg_build.py"))
    dc = load("dataset_config", os.path.join(HERE, "dataset_config.py"))
    if codes is None:
        codes = {s: "u" * len(v["line_units"]) for s, v in rec["windows"].items()}
    if set(codes) != set(rec["windows"]) or any(len(codes[s]) != len(rec["windows"][s]["line_units"])
                                                or not re.fullmatch(r"[0-9u]*", codes[s]) for s in codes):
        raise Fail(5, "codes: not one character per data line of the six windows")
    if set(wl) != set(rec["windows"]):
        raise Fail(5, "window label sets: windows differ")
    t = hab.build_text("ha-a")
    if sha(t) != hab.EXPECTED["ha-a"]:
        raise Fail(4, "the ha-a runner differs from version 32's kernel")
    if len(N0_RE.findall(t)) != 1:
        raise Fail(5, "the HA_CODES line is not unique")
    t = N0_RE.sub(lambda m: "HA_CODES = " + json.dumps(dict(sorted(codes.items()))) + "  # generalization G (edit N0)", t)
    sh = {ds: dc.shards(ds, 16384) for ds in ("agnews", "spam")}
    n1 = (N1_BLOCK.replace("__SHARD_SHA__", json.dumps({p: h for v in sh.values() for p, h in v}))
          .replace("__GROUPS__", "{" + ", ".join(f"({SPLIT[ds]!r}, {ds!r}, 16384): {json.dumps([p for p, _ in v])}"
                                                 for ds, v in sh.items()).replace("'", '"') + "}")
          .replace("__TASKS__", json.dumps(rec["tasks"])).replace("__CMP__", json.dumps(rec["comparison_order"]))
          .replace("__C1__", json.dumps(rec["count_one_order"])).replace("__SPLIT__", json.dumps(SPLIT))
          .replace("__LIST_LINES__", json.dumps({ds: list_lines[ds] for ds in rec["list_line_added_to_d1"]})))
    for old, new in ((N1_ANCHOR, N1_ANCHOR + n1), (N2_OLD, N2_NEW), (N3_OLD, N3_NEW),
                     (N4_ANCHOR, N4_ANCHOR + N4_BLOCK.replace("__CAP__", str(RUNNER_CAP_S)))):
        if t.count(old) != 1:
            raise Fail(5, f"anchor occurs {t.count(old)} times, not once: {old[:50]!r}")
        t = t.replace(old, new, 1)
    try:
        t = hgb.make_generic(t, wl)
    except hgb.Fail as e:
        raise Fail(5, f"make_generic: {e}")
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    with tempfile.TemporaryDirectory() as tmp:
        m = hgb.load_text(t, tmp, "gen_runner")
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, [p["out"] for p in m.PHASES]) != (RUNNER_CAP_S, ["lib", "HA"],
                                                                           ["gen_ha", "gen_d1_s1", "gen_d1_s2"]):
        raise Fail(5, "runner session constants differ")
    if [len(p["only"]) for p in m.PHASES] != [432, 79, 79] or m.MODELS != hab_models(m):
        raise Fail(5, "runner phases differ")
    for ds in labels:
        if m.gen_list_line(labels[ds]) != gp.list_line(labels[ds]):
            raise Fail(5, "the runner's list line differs from tools/gen_prepare.list_line")
    return t


def hab_models(m):
    return [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]


def write(out, files):
    if os.path.exists(out):
        raise Fail(2, "--out exists (refusing to overwrite)")
    tmp = tempfile.mkdtemp(prefix="gen-build-", dir=os.path.dirname(os.path.abspath(out)) or ".")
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
    ap.add_argument("target", choices=("labelling", "runner"))
    ap.add_argument("--kinput")
    ap.add_argument("--spec")
    ap.add_argument("--record", default=os.path.join(HERE, "gen_units.json"))
    ap.add_argument("--src", default=os.path.join(ROOT_X, "kernel_labelcheck", "gl_src.py"))
    ap.add_argument("--shards")
    ap.add_argument("--codes")
    ap.add_argument("--placeholder-codes", action="store_true")
    ap.add_argument("--expect-sha", default="", help="runner: refuse unless the built run_rlm.py has this sha256")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        if a.target == "labelling":
            if not (a.kinput and a.spec):
                raise Fail(2, "labelling needs --kinput and --spec")
            text = build_labelling(a.kinput, a.spec, a.record, a.src)
            meta = json.dumps(GL_METADATA, indent=2) + "\n"
            write(a.out, {"gl_vllm.py": text, "kernel-metadata.json": meta})
            name, cap = "gl_vllm.py", LABEL_CAP_S
        else:
            if not a.shards or bool(a.codes) == a.placeholder_codes:
                raise Fail(2, "runner needs --shards and exactly one of --codes / --placeholder-codes")
            codes = None if a.placeholder_codes else json.load(open(a.codes))["W0"]
            text = build_runner(a.shards, codes)
            if a.expect_sha and sha(text.encode()) != a.expect_sha:
                raise Fail(4, f"built runner sha256 {sha(text.encode())} differs from --expect-sha")
            files = {"run_rlm.py": text}
            if not a.placeholder_codes:
                files["kernel-metadata.json"] = json.dumps(RUNNER_METADATA, indent=2) + "\n"
            write(a.out, files)
            name, cap = "run_rlm.py", RUNNER_CAP_S
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code
    k = open(os.path.join(a.out, name), "rb").read()
    print(f"{a.target}: {a.out}/{name} sha256 {sha(k)} ({len(k)} bytes, limit {MAX_BYTES}); cap {cap} s"
          + ("; PLACEHOLDER codes: size check only, no kernel-metadata.json, not for a push" if a.placeholder_codes else ""))
    if a.target == "labelling" or not a.placeholder_codes:
        print(f"push (only with the project lead's approval): kaggle kernels push -p {a.out} --accelerator NvidiaTeslaT4 "
              f"--timeout {cap}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
