"""Checks of the runner for the 131K prompt-effect experiment on new windows (session "b131k"; PROPOSED 2026-11-06).
COUNTS, IDS AND HASHES ONLY: never prints prompts, context text, questions, labels or replies.

A. Constants (no data): session "b131k"; MODELS = Qwen3-4B-Instruct-2507 at cdbee75 only; --max-model-len 65536 (also
   the default of start_vllm); R9 off (client timeout 600 s, the library's 300 s socket timeout recorded); no positive
   thinking control; the phase (depth 0, arms Pc and L, seeds 1-4, task set b131k, scored, no run list, oracle, stress,
   task range or start guard), cap 41,400 s and worker command; the task set and its datasets = tools/b131k_pick.json;
   no b131k task in another task set; shard groups and reference sha256 = tools/oolong_inventory.json; every group and
   shard hash of the second-model runner unchanged; A6 the worker's run order (320 runs, per task and seed P' then L).
A7. The second-model runner variants are rebuilt from commit 2b3c65c (one-line replacement) with the pre-registered
   sha256; this file is not one of them.
B. Equivalence with the H-131K runner (commit f5652cb, sha256 caac362ea7d05c1d..., version 10):
   B1 the 40 H-131K tasks load identically (prompt, root prompt, datapoint, gold) from the local 131K trec_coarse shard;
   B2 against the same scripted mock (tools/mock_openai.py, MOCK_SCRIPT=long, MOCK_MAX_MODEL_LEN=65536), the two runners
      send byte-identical request bodies (sha256 of the canonical JSON of every request) and record identical runs
      (response, iterations, score, sub-call attempts, per-turn stdout lengths) for 2 H-131K tasks x seed 1 x P', L;
   B3 the root-prompt instruction for app_reviews, formality, negation, yahoo and trec_coarse equals the window
      replication's runner (commit eebcffa, sha256 b306e293f7301e47...).
C. Data (local sha256-checked 131K test shards): the 40 b131k tasks load in the task-set order, each with its group's
   dataset and length; the 6 shard hashes match; every root prompt starts with its dataset's instruction.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/test_b131k_runner.py --shard131k <validation-00007>
    --test-shards <test-00004>,<test-00005>,<test-00009>,<test-00017>,<test-00021>,<test-00022>
"""
import argparse, hashlib, importlib.util, json, os, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FAILS = []
C_COMMIT = "2b3c65c"
C_VARIANTS = {"pilot": "3d207272407ffc627d14108e4862f4372be49085eece9e727c35563941c05fcf",
              "main-1-of-2": "dc64a4d72f34ea4d11e01114e2166ff446c00511f30831a2780111a5fc40685f",
              "main-2-of-2": "c81831a9d4a6cc57370a59c9efa72eb59286f3bd6b4d757590ddd5be0b623b84",
              "main-1-of-3": "f4b86642b7f60741f72b0f58ee1b902532cccae6e651266b0c8f4e0c740322a2",
              "main-2-of-3": "330dee62c37ee352e612f79fed170065498c1ef126da6a4c936177b3cb7505a2",
              "main-3-of-3": "8e7540993dfcb7398950823097f6f68408239e4d258258278da7576b70109cae"}
V10 = ("f5652cb", "caac362ea7d05c1d")
V15 = ("eebcffa", "b306e293f7301e47")
BODY_MOCK = r'''
import hashlib, importlib.util, io, json, os, sys
from http.server import ThreadingHTTPServer
spec = importlib.util.spec_from_file_location("mock_openai", sys.argv[3])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
class B(m.H):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        with open(os.environ["BODY_LOG"], "a") as f:
            f.write(hashlib.sha256(json.dumps(json.loads(body), sort_keys=True).encode()).hexdigest() + "\n")
        self.rfile = io.BytesIO(body)
        super().do_POST()
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), B).serve_forever()
'''


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def git_file(commit, tmp, tag):
    src = subprocess.run(["git", "show", f"{commit}:experiments/rlm-repro/kernel/run_rlm.py"], capture_output=True,
                         cwd=ROOT, check=True).stdout
    path = os.path.join(tmp, f"run_rlm_{tag}.py")
    open(path, "wb").write(src)
    return path, hashlib.sha256(src).hexdigest()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def worker_ids(r, ph):
    ids = r.TASK_SETS[ph["task_set"]]
    configs = [(int(c.split(":")[0]), int(c.split(":")[1])) for c in ph["configs"].split(",") if c]
    arms = ph["arms"].split(",")
    return [f"oolong_{t}_d0_L{lim}_s{s}_{a}" for t in ids for lim, s in configs for a in arms]


def part_a(r, tmp):
    pick = json.load(open(os.path.join(HERE, "b131k_pick.json")))
    inv = json.load(open(os.path.join(HERE, "oolong_inventory.json")))
    check("A1 session b131k: MODELS = Qwen3-4B-Instruct-2507 at cdbee75 only; --max-model-len 65536 (start_vllm default too)",
          r.M8B_SESSION == "b131k" and r.MODELS == [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507",
                                                     "cdbee75f17c01a7cc42f958dc650907174af0554")]
          and r.MAX_MODEL_LEN == 65536 and r.start_vllm.__defaults__[0] == 65536)
    check("A2 R9 off (client 600 s, socket 300 s recorded) and no positive thinking control",
          r.R9_ON is False and r.CLIENT_TIMEOUT_S == 600.0 and r.SOCKET_TIMEOUT_RECORDED == 300 and r.THINK_CONTROL is False)
    ph = r.PHASES
    cmd = r.worker_cmd(ph[0], "py", "s.py", "http://x/v1", "qwen3-4b-instruct-2507", 1.0)
    check("A3 one phase b131k/: depth 0, arms Pc,L, seeds 1-4, task set b131k, scored, no run list / oracle / stress / "
          "task range / start guard; cap 41,400 s; worker command without --no-score, --oracle, --stress, --only-run-ids",
          len(ph) == 1 and ph[0] == {"out": "b131k", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "0",
                                     "arms": "Pc,L", "task_set": "b131k", "no_score": False, "reserve_s": 0}
          and r.KAGGLE_BUDGET_S == 41400 and not {"--no-score", "--oracle", "--stress", "--only-run-ids", "--task-range",
                                                 "--start-guard-s"} & set(cmd)
          and cmd[cmd.index("--arms") + 1] == "Pc,L" and cmd[cmd.index("--task-set") + 1] == "b131k")
    by_ds = {}
    for w in pick["windows"]:
        by_ds.setdefault(w["dataset"], []).extend(w["task_ids"])
    others = {i for k, v in r.TASK_SETS.items() if k != "b131k" for i in v}
    check("A4 task set = tools/b131k_pick.json (40 ids, run order), datasets as drawn, none in another task set",
          r.TASK_SETS["b131k"] == pick["task_order"] and {k: sorted(v) for k, v in by_ds.items()} == r.B131K_DATASETS
          and not set(r.TASK_SETS["b131k"]) & others)
    grp = {g["dataset"]: g for g in inv["groups"] if g["context_len"] == 131072 and g["dataset"] in by_ds}
    ok = all(r.OOLONG_GROUP_SHARDS[("test", ds, 131072)] == [s["path"] for s in g["shards"]]
             and all(r.OOLONG_SHARD_SHA256S[s["path"]] == s["lfs_sha256"] for s in g["shards"]) for ds, g in grp.items())
    ok &= all(r.TASK_GROUPS[i] == ("test", ds, 131072) and r.TASK_LENGTHS[i] == 131072 for ds, v in by_ds.items() for i in v)
    cpath, _ = git_file(C_COMMIT, tmp, "c")
    c = load("run_rlm_c", cpath)
    ok &= all(r.OOLONG_GROUP_SHARDS.get(k) == v for k, v in c.OOLONG_GROUP_SHARDS.items())
    ok &= all(r.OOLONG_SHARD_SHA256S.get(k) == v for k, v in c.OOLONG_SHARD_SHA256S.items())
    ok &= all(r.TASK_GROUPS.get(i) == g for i, g in c.TASK_GROUPS.items()) and all(r.TASK_SETS.get(k) == v for k, v in c.TASK_SETS.items())
    check("A5 groups and reference sha256 of the 4 new 131K groups = the inventory (negation and yahoo span 2 shards); every "
          "group, shard hash, task group and task set of the second-model runner unchanged", ok and len(grp) == 4)
    ids = worker_ids(r, ph[0])
    check("A6 run order (worker loop): 320 runs, per task and seed P' then L, tasks in the drawn order",
          len(ids) == 320 == len(set(ids)) and ids[:2] == [f"oolong_{pick['task_order'][0]}_d0_L20000_s1_Pc",
                                                           f"oolong_{pick['task_order'][0]}_d0_L20000_s1_L"])
    src = open(cpath).read()
    hashes = {s: hashlib.sha256(src.replace('\nM8B_SESSION = "pilot"\n', f'\nM8B_SESSION = "{s}"\n').encode()).hexdigest()
              for s in C_VARIANTS}
    own = hashlib.sha256(open(os.path.join(ROOT, "kernel", "run_rlm.py"), "rb").read()).hexdigest()
    check("A7 the six second-model variants rebuilt from commit 2b3c65c have the pre-registered sha256; this file is none of them",
          hashes == C_VARIANTS and src.count('\nM8B_SESSION = "pilot"\n') == 1 and own not in C_VARIANTS.values())


def run_worker(runner_path, port, out, shard, extra):
    return subprocess.run([sys.executable, "-I", runner_path, "--worker", "--base-url", f"http://127.0.0.1:{port}/v1",
                           "--model", "qwen3-4b-instruct-2507", "--out", out, "--configs", "20000:1", "--depths", "0",
                           "--arms", "Pc,L", "--task-set", "h131k", "--task-range", "0:2", "--oolong-parquet", shard,
                           "--resume-glob", ""] + extra, capture_output=True, text=True, timeout=1800).returncode


def part_b(r, tmp, shard131k):
    v10, h10 = git_file(V10[0], tmp, "v10")
    check("B0 H-131K runner from git: sha256 caac362ea7d05c1d...", h10.startswith(V10[1]))
    old = load("run_rlm_v10", v10)
    key = lambda t: (t["task_id"], t["prompt"], t["root_prompt"], json.dumps(t["datapoint"], sort_keys=True, default=str), str(t["gold"]))
    a = [key(t) for t in r.load_oolong_tasks(shard131k, r.TASK_SETS["h131k"])]
    b = [key(t) for t in old.load_oolong_tasks(shard131k, old.TASK_SETS["h131k"])]
    check("B1 the 40 H-131K tasks load identically with the H-131K runner", len(a) == 40 and a == b)
    mock = os.path.join(tmp, "body_mock.py")
    open(mock, "w").write(BODY_MOCK)
    res = {}
    for tag, path in (("v10", v10), ("b", os.path.join(ROOT, "kernel", "run_rlm.py"))):
        port, log = free_port(), os.path.join(tmp, f"bodies_{tag}.txt")
        env = {**os.environ, "BODY_LOG": log, "MOCK_SCRIPT": "long", "MOCK_MAX_MODEL_LEN": "65536"}
        p = subprocess.Popen([sys.executable, "-I", mock, str(port), os.path.join(tmp, "seen.json"), os.path.join(HERE, "mock_openai.py")], env=env)
        try:
            for _ in range(50):
                try:
                    socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                    break
                except OSError:
                    time.sleep(0.1)
            code = run_worker(path, port, os.path.join(tmp, f"out_{tag}"), shard131k, [])
        finally:
            p.terminate()
            p.wait(10)
        rows = [json.loads(l) for l in open(os.path.join(tmp, f"out_{tag}", "results.jsonl"))]
        res[tag] = (code, open(log).read().split(), rows)
    sig = lambda x: (x["run_id"], x["response"], x["iterations"], x["score"], x["subcalls_attempted"],
                     json.dumps([t.get("stdout_chars") for t in x.get("turn_outputs") or []]), x["status"])
    (c1, b1, r1), (c2, b2, r2) = res["v10"], res["b"]
    check("B2 same mock, 2 H-131K tasks x seed 1 x P', L: byte-identical request bodies and identical runs with both runners",
          c1 == c2 == 0 and len(b1) > 0 and b1 == b2 and len(r1) == len(r2) == 4 and [sig(x) for x in r1] == [sig(x) for x in r2])
    print(f"  (requests compared: {len(b1)}; runs: {len(r1)})")
    v15, h15 = git_file(V15[0], tmp, "v15")
    w = load("run_rlm_v15", v15)
    check("B3 root-prompt instruction for the four datasets and trec_coarse = the window replication's runner (b306e293...)",
          h15.startswith(V15[1]) and all(r.question_instruction(ds) == w.question_instruction(ds)
                                         for ds in ("app_reviews", "formality", "negation", "yahoo", "trec_coarse")))


def part_c(r, test_shards):
    tasks = r.load_oolong_tasks(test_shards, r.TASK_SETS["b131k"])
    ds_of = {i: ds for ds, v in r.B131K_DATASETS.items() for i in v}
    sh = r.DATA_INFO.get("shards", [])
    check("C1 the 40 b131k tasks load in order; 6 shard hashes match; every root prompt starts with its dataset's instruction",
          [t["task_id"] for t in tasks] == [f"oolong_{i}" for i in r.TASK_SETS["b131k"]] and len(sh) == 6
          and all(s["sha256_matches"] for s in sh)
          and all(t["root_prompt"].startswith(r.question_instruction(ds_of[int(t["task_id"].split("_")[1])])) for t in tasks))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard131k", required=True)
    ap.add_argument("--test-shards", required=True)
    a = ap.parse_args()
    r = load("run_rlm", os.path.join(ROOT, "kernel", "run_rlm.py"))
    with tempfile.TemporaryDirectory() as tmp:
        part_a(r, tmp)
        part_b(r, tmp, a.shard131k)
        part_c(r, a.test_shards)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
