"""Tests of the "B1 re-run" (docs/b1-rerun.md): runner B1' (tools/b1r_build.py), kernels, analysis. No model, no network
(mock server on 127.0.0.1); stored rows are read only for reproductions. Prints PASS / FAIL per check and counts only.
  D1  diff cg-b2-oolong -> b1r-s12: exactly the lines of edits R1-R4 (prompt choice, metadata sentence, session block)
  D2  with B1R_LIBRARY_PROMPT = False, arm B1R sends the same request bodies as arm B2 (sha256 multiset of every request
      to the mock, root and sub-calls) for a run that answers and one that delegates, same task and seed
  D3  with the registered B1R_LIBRARY_PROMPT = True: the system message equals the library's own (RLM_SYSTEM_PROMPT
      formatted, "\n\n", ORCHESTRATOR_ADDENDUM), the metadata message holds the "~100k tokens" sentence once, and every other message of every
      root request equals B2's (metadata message equal after removing the sentence); rows ok, arm B1R, guard on,
      passive coverage records
  K1  two kernels: identical rebuild, compile, < 1 MiB, check_module, the two differ only in session lines, no dataset
      text, push command with the T4 accelerator and --timeout 9000
  A1  analysis: stored values reproduced (B1 40.330 / 38.125; B2 25.364 / 23.750); RUN = False exits 3; label
      boundaries; test direction: B1 rows in place of B1' give the stored T2 (-14.966, p 0.009416) -> CONFIRMED, B2
      rows in place of B1' give 0 / p 1 -> NOT CONFIRMED; missing runs per seed; continuation merge (first row kept)
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_b1r.py
"""
import collections, difflib, glob, hashlib, json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "third_party", "rlm"))
import b1r_analysis as ba  # noqa: E402
import b1r_build as bb  # noqa: E402
import test_deadline_guard as tdg  # noqa: E402

SHARDS = sorted(glob.glob(os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")))
B2_DIR = os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "cg", "b2-oolong")
SENT = " Each sub-LLM call can handle roughly ~100k tokens at once."  # with its leading space, as removed for B2 (METADATA_SUBCALL_SENTENCE)
RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


def changed(a, b):
    return [l for l in difflib.unified_diff(a.split("\n"), b.split("\n"), n=0, lineterm="") if l[:1] in "+-"
            and not l.startswith(("---", "+++"))]


def main():
    b2 = bb.b2_text()
    texts = {k: bb.build(k) for k in bb.KERNELS}
    # ---------------------------------------------------------------- D1
    d = changed(b2, texts["b1r-s12"])
    want = {"-" + bb.R1_OLD.rstrip("\n")} | {"+" + l for l in bb.R1_NEW.rstrip("\n").split("\n")} \
        | {"-" + bb.R2_OLD.rstrip("\n"), "+" + bb.R2_NEW.rstrip("\n")}
    r3 = [l for l in d if "metadata_without_subcall_sentence" in l]
    r4 = [l for l in d if any(x in l for x in ("CG_SESSION =", "CG_ARM =", "if session !=", "for s in (", '"configs":',
                                                    '"reserve_s": 0}]'))]
    ok_d1 = want <= set(d) and len(r3) == 2 and all(bb.R3_NEW in l for l in r3 if l.startswith("+")) \
        and len(d) == len(want) + len(r3) + len(r4) and len(r4) == 12
    print(f"  D1 changed lines {len(d)}: R1 {len([l for l in d if 'B1R_LIBRARY_PROMPT' in l or 'CG_ARMS' in l or 'CG_B2_PROMPT_ARMS =' in l])}, "
          f"R2 2, R3 {len(r3)}, R4 {len(r4)}")
    check("D1 diff B2 -> B1': only the prompt choice, the metadata sentence and the session block", ok_d1)
    # ---------------------------------------------------------------- D2, D3: mock dry runs
    tdg.SCRIPTS["deleg"] = (0, [tdg.code("r = llm_query_batched([context[:3000], context[3000:6000]])\nprint(len(r))"),
                                tdg.code("answer['content'] = 'done'\nanswer['ready'] = True")])
    import pyarrow.parquet as pq
    import cg_build as cb
    with tempfile.TemporaryDirectory() as tmp:
        h40 = list(cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(texts["b1r-s12"], tmp, "b1r_h40").TASK_SETS["h40"])

    def dry(text, ids, order):
        mock = tdg.Mock(order=order)
        seen, keys = [], {}

        def spy(msgs):
            seen.append(msgs)
            k = hashlib.sha256(msgs[1]["content"].replace(SENT, "").encode()).hexdigest()  # same script per task in both arms
            if k not in keys:
                keys[k] = order[min(len(keys), len(order) - 1)]
            return keys[k]
        mock.script_of = spy
        tmp = tempfile.mkdtemp(prefix="b1rtest-")
        pk = os.path.join(tmp, "run_rlm.py")
        open(pk, "w").write(text)
        out = os.path.join(tmp, "out")
        cmd = [sys.executable, "-I", pk, "--worker", "--base-url", f"http://127.0.0.1:{mock.port}/v1", "--model", "mock",
               "--out", out, "--deadline", str(time.time() + 10 ** 6), "--configs", "20000:1", "--depths", "1", "--arms", "L",
               "--only-run-ids", ",".join(ids), "--resume-glob", "", "--task-set", "h40", "--oolong-parquet", ",".join(SHARDS)]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        res = os.path.join(out, "results.jsonl")
        rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
        if proc.returncode or len(rows) != len(ids):
            print(proc.stderr[-3000:])
        return proc, rows, seen, collections.Counter(mock.log)

    t1, t2 = h40[0], h40[1]
    ids = lambda arm: [f"oolong_{t1}_d1_L20000_s1_{arm}", f"oolong_{t2}_d1_L20000_s1_{arm}"]
    order = ["normal", "deleg"]
    p_b2, rows_b2, seen_b2, log_b2 = dry(b2, ids("B2"), order)
    p_off, rows_off, seen_off, log_off = dry(bb.build("b1r-s12", library_prompt=False), ids("B1R"), order)
    ok_d2 = p_b2.returncode == 0 and p_off.returncode == 0 and len(rows_b2) == len(rows_off) == 2 and log_b2 == log_off \
        and sum(log_b2.values()) > len(seen_b2)
    print(f"  D2 requests B2 {sum(log_b2.values())}, B1R-off {sum(log_off.values())}, root calls {len(seen_b2)} / {len(seen_off)}")
    check("D2 difference turned off: B1R sends the same request bodies as B2 (root and sub-calls)", ok_d2)
    p_on, rows_on, seen_on, log_on = dry(texts["b1r-s12"], ids("B1R"), order)
    from rlm.utils.prompts import ORCHESTRATOR_ADDENDUM, RLM_SYSTEM_PROMPT
    lib_sys = f"{RLM_SYSTEM_PROMPT.format(custom_tools_section='')}\n\n{ORCHESTRATOR_ADDENDUM}"  # as built by the library
    pair_ok = len(seen_on) == len(seen_b2) and all(
        a[2:] == b[2:] and a[1]["content"].count(SENT) == 1 and a[1]["content"].replace(SENT, "") == b[1]["content"].replace(SENT, "")
        and SENT not in b[1]["content"] and a[0]["content"] == lib_sys and b[0]["content"] != lib_sys
        for a, b in zip(seen_on, seen_b2))
    ok_d3 = p_on.returncode == 0 and pair_ok and [r["run_id"] for r in rows_on] == ids("B1R") \
        and all(r["status"] == "ok" and r["arm"] == "B1R" and r["guard_on"] for r in rows_on) \
        and all((r.get("coverage_gate") or {}).get("active") is False and (r.get("coverage_gate") or {}).get("prompts") == 0 for r in rows_on) \
        and log_on != log_b2
    check("D3 B1': library system prompt with the addendum, metadata sentence kept, all other messages = B2; rows ok", ok_d3)
    # ---------------------------------------------------------------- K1
    again = {k: bb.build(k) for k in bb.KERNELS}
    s1ctx = []
    for p in SHARDS:
        for x in pq.read_table(p, columns=["id", "context_window_text", "question"], filters=[("id", "in", h40)]).to_pylist():
            s1ctx.append((x["context_window_text"], x["question"]))
    leaks = sum(c[i:i + 200] in t for t in texts.values() for c, _ in s1ctx for i in range(0, len(c) - 200, 9000)) \
        + sum(q.strip() in t for t in texts.values() for _, q in s1ctx if len(q.strip()) >= 12)
    pair = changed(texts["b1r-s12"], texts["b1r-s34"])
    ok_k1 = all(texts[k] == again[k] and len(texts[k].encode()) < bb.MAX_BYTES for k in texts) and leaks == 0 \
        and len(pair) == 8 and all(any(x in l for x in ("CG_SESSION =", "if session !=", "for s in (", '"configs":')) for l in pair)
    for k, t in texts.items():
        compile(t, k, "exec")
        with tempfile.TemporaryDirectory() as tmp:
            ok_k1 &= len(bb.check_module(cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(t, tmp, f"k_{k.replace('-', '_')}"), k)) == 80
        print(f"  {k}: sha256 {hashlib.sha256(t.encode()).hexdigest()}, {len(t.encode())} bytes, cap {bb.CAP_S} s")
    with tempfile.TemporaryDirectory() as tmp:
        pr = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "b1r_build.py"), "--kernel", "b1r-s12", "--out",
                             os.path.join(tmp, "k")], capture_output=True, text=True)
        meta = json.load(open(os.path.join(tmp, "k", "kernel-metadata.json"))) if pr.returncode == 0 else {}
        ok_k1 &= ("--accelerator NvidiaTeslaT4 --timeout 9000" in pr.stdout and meta.get("machine_shape") == "NvidiaTeslaT4"
                  and meta.get("is_private") == "true" and meta.get("id") == "bnnguynhu/rlm-b1r-s12")
    print(f"  dataset text matches {leaks}; b1r-s12 vs b1r-s34 changed lines {len(pair)}")
    check("K1 two kernels: identical rebuild, compile, < 1 MiB, check_module, differ only in session lines, push flags", ok_k1)
    # ---------------------------------------------------------------- A1
    cg = ba.load_cg()
    rep = ba.reproduce(cg, B2_DIR)
    g = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "b1r_analysis.py"), "--out",
                        os.path.join(tempfile.mkdtemp(), "x")], capture_output=True, text=True)
    labels = [ba.label({"p": 0.0499, "effect_points": -0.1}), ba.label({"p": 0.05, "effect_points": -10}),
              ba.label({"p": 0.001, "effect_points": 3.0}), ba.label({"p": 0.001, "effect_points": 0.0})]
    b1, tasks = cg.b1_s1()
    b2r = cg.oolong_rows([ba.res(B2_DIR)], "B2")
    t_b1 = cg.paired(b1, b2r, tasks)
    t_b2 = cg.paired(b2r, b2r, tasks)
    miss = ba.missing({(t, s): {} for t in tasks for s in (1, 2)}, tasks)
    with tempfile.TemporaryDirectory() as tmp:
        for d_, rows_ in (("a", [{"task_id": "oolong_1", "seed": 1, "status": "ok", "n": 1}, {"task_id": "oolong_2", "seed": 1, "status": "skipped_budget", "n": 1}]),
                          ("b", [{"task_id": "oolong_2", "seed": 1, "status": "ok", "n": 2}, {"task_id": "oolong_1", "seed": 1, "status": "ok", "n": 2}])):
            os.makedirs(os.path.join(tmp, d_, "trajectories", "x"))
            open(os.path.join(tmp, d_, "results.jsonl"), "w").write("".join(json.dumps(dict(r, depth=1, arm="B1R", run_id=f"{r['task_id']}_d1_L20000_s1_B1R")) + "\n" for r in rows_))
        m, _ = ba.merged(cg, [os.path.join(tmp, "a"), os.path.join(tmp, "b")], "B1R")
    ok_a = (rep["ok"] and g.returncode == 3 and "NOT APPROVED" in g.stderr
            and labels == ["CONFIRMED", "NOT CONFIRMED", "NOT CONFIRMED", "NOT CONFIRMED"]
            and round(t_b1["effect_points"], 3) == -14.966 and round(t_b1["p"], 6) == 0.009416 and ba.label(t_b1) == "CONFIRMED"
            and t_b2["effect_points"] == 0 and t_b2["p"] == 1.0 and ba.label(t_b2) == "NOT CONFIRMED"
            and miss == {"seed_1": 0, "seed_2": 0, "seed_3": 40, "seed_4": 40}
            and {k: v["n"] for k, v in m.items()} == {("oolong_1", 1): 1, ("oolong_2", 1): 2})
    check("A1 analysis: reproduction, RUN = False exits 3, label boundaries, test direction, missing runs, merge", ok_a)
    print(f"{sum(RES)}/{len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
