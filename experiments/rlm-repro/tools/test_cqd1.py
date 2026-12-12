"""Tests of "CodeQA: d1 baseline" (docs/codeqa-d1.md): tools/cqd1_build.py, tools/cqd1_tasks.json, tools/cqd1_score.py.
Reads the local LongBench-v2 data.json (sha256 checked) and prints counts only; the mock replies hold no dataset text.
  Q1  tasks: 19 code tasks, every one <= 262,144 tokens, token sum 1,896,582 (docs/benchmark-feasibility.md), the 31 other
      code tasks all above the limit; ids unique; no gold in the file
  Q2  both kernels build twice byte-identical, compile, < 1 MiB; they differ only in the session name and seeds; the
      runner holds no question, choice or context text of the 19 tasks (checked on the text, counts only)
  Q3  answer reading on synthetic replies: official form with and without parentheses, "*" removed, lenient forms,
      no answer; score and compensated score
  Q4  mock dry run of kernel k1's worker (2 runs: first task, seeds 1 and 2): rows ok, kind codeqa, no gold, guard fields,
      data_versions.json with the pinned file sha256; every root call holds codeqa_root_prompt of the task (checked
      in memory, counts printed)
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_cqd1.py <LongBench-v2 data.json> <Qwen3 tokenizer.json>
"""
import hashlib, json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cqd1_build as cb
import cqd1_score as cs
import test_deadline_guard as tdg

RES = []


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def main():
    data_path, tok_path = sys.argv[1], sys.argv[2]
    from tokenizers import Tokenizer
    tj = json.load(open(cb.TASKS_JSON))
    data = json.load(open(data_path))
    code = [x for x in data if x["domain"] == "Code Repository Understanding"]
    tok = Tokenizer.from_file(tok_path)
    kept = {x["id"] for x in tj["tasks"]}
    other_over = all(len(tok.encode(x["context"]).ids) > 262144 for x in code if x["_id"] not in kept)
    check("Q1 19 tasks <= 262,144 tokens, sum 1,896,582, the other 31 above, ids unique, no gold field",
          len(tj["tasks"]) == 19 and len(kept) == 19 and all(x["tokens"] <= 262144 for x in tj["tasks"])
          and sum(x["tokens"] for x in tj["tasks"]) == 1896582 and other_over and len(code) == 50
          and not any("answer" in x for x in tj["tasks"]))

    t1, _ = cb.build("k1")
    t1b, _ = cb.build("k1")
    t2, _ = cb.build("k2")
    compile(t1, "k1", "exec")
    compile(t2, "k2", "exec")
    import difflib
    changed = [l for l in difflib.unified_diff(t1.splitlines(), t2.splitlines(), lineterm="", n=0)
               if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    sel = [x for x in code if x["_id"] in kept]
    leaks = sum(s.strip() in t1 for x in sel for s in (x["question"], x["choice_A"], x["choice_B"], x["choice_C"], x["choice_D"])
                if len(s.strip()) >= 12)
    leaks += sum(x["context"][i:i + 200] in t1 for x in sel for i in range(0, len(x["context"]) - 200, 50000))
    check("Q2 kernels: byte-identical rebuild, compile, < 1 MiB, differ only in session and seeds, no dataset text",
          t1 == t1b and len(t1.encode()) < 1048576 and len(changed) == 6
          and all("codeqa-k" in l or l[1:].startswith("CODEQA_SEEDS = ") for l in changed) and leaks == 0)
    print(f"  k1 {sha(t1)}, k2 {sha(t2)}, differing lines {len(changed)}, text matches {leaks}")

    cases = [("The correct answer is (B).", "B", "official"), ("**The correct answer is C**", "C", "official"),
             ("B", "B", "lenient"), ("(D).", "D", "lenient"), ("Final answer: (A)", "A", "lenient"),
             ("I pick option (C) after review.", "C", "lenient"), ("Either (A) or (B).", None, "none"),
             ("A plan: first read the files.", None, "none"), ("", None, "none"), (None, None, "none")]
    ok3 = all(cs.read(r) == (p, f) for r, p, f in cases)
    ok3 &= cs.score("B", "B") == 1 and cs.score(None, "B") == 0 and cs.compensated(None, "B") == 0.25 \
        and cs.compensated("A", "B") == 0
    check("Q3 answer reading (official, lenient, none) and scores", ok3)

    tmp = tempfile.mkdtemp(prefix="cqd1test-")
    pk = os.path.join(tmp, "k1_runner.py")
    open(pk, "w").write(t1)
    first = tj["tasks"][0]["id"]
    run_ids = [f"codeqa_{first}_d1_L20000_s1", f"codeqa_{first}_d1_L20000_s2"]
    x = next(x for x in code if x["_id"] == first)
    rp = cb.root_fn()(x)
    mock = tdg.Mock(order=["normal"])
    hits = []
    orig = mock.script_of

    def spy(msgs):
        hits.append(any(m["role"] == "user" and isinstance(m.get("content"), str) and rp in m["content"] for m in msgs))
        return orig(msgs)

    mock.script_of = spy
    out = os.path.join(tmp, "out")
    cmd = [sys.executable, "-I", pk, "--worker", "--base-url", f"http://127.0.0.1:{mock.port}/v1", "--model", "mock",
           "--out", out, "--deadline", str(time.time() + 10 ** 6), "--configs", "20000:1,20000:2", "--depths", "1",
           "--arms", "L", "--task-set", "codeqa", "--no-score", "--only-run-ids", ",".join(run_ids),
           "--codeqa-json", data_path, "--resume-glob", ""]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    res = os.path.join(out, "results.jsonl")
    rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
    dv = json.load(open(os.path.join(out, "data_versions.json"))) if os.path.exists(os.path.join(out, "data_versions.json")) else {}
    ok4 = (proc.returncode == 0 and [r["run_id"] for r in rows] == run_ids and all(r["status"] == "ok" for r in rows)
           and all(r["kind"] == "codeqa" and r["gold"] == "" and r["guard_on"] and r["guard_stop"] is None for r in rows)
           and dv.get("data_sha256") == cb.LB_SHA and dv.get("tasks") == 19 and hits and all(hits))
    print(f"  dry run: exit {proc.returncode}, rows {len(rows)}, statuses {[r['status'] for r in rows]}, "
          f"data sha256 matches {dv.get('data_sha256') == cb.LB_SHA}, root calls holding the registered root prompt "
          f"{sum(hits)} of {len(hits)}")
    check("Q4 mock dry run of kernel k1 (2 runs): ok, codeqa rows without gold, guard on, pinned data", ok4)
    print(f"{sum(RES)}/{len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
