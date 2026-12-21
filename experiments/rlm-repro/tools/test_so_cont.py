"""Offline tests of the SO continuation kernel so-cq-a2 (tools/so_cont_build.py; deviation of 2026-12-22). No model, no
network (mock server on 127.0.0.1), no score. Prints PASS / FAIL per check and counts only (no task id, no text).
  C1  diff so-cq-a (sha256 bd2844c9...) -> so-cq-a2: exactly the three session lines (SO_SESSION, the session check,
      the phase's "only" list); every other module value of the runner equal
  C2  request bodies: the registered so-cq-a runner, given the four run ids, and the so-cq-a2 runner, called as its
      driver calls it, send byte-identical HTTP request bodies (root and sub-calls, arms B1R and SO, SO preflight
      probes included; root bodies in order, all bodies as a multiset because batched sub-calls run concurrently)
  C3  so-cq-a2 executes exactly four runs, whose run id, task, seed, depth and arm equal the four `skipped_budget` rows
      of so-cq-a (../analysis-raw/so/so-cq-a/so/results.jsonl)
  C4  merge: the 72 executed rows of so-cq-a + the 4 rows of so-cq-a2 = 76 rows, no duplicate, no missing run of the
      registered so-cq-a phase
Run (from experiments/rlm-repro): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_so_cont.py
"""
import collections, difflib, hashlib, json, os, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "third_party", "rlm"))
import so_build as sb  # noqa: E402
import so_cont_build as sc  # noqa: E402
import test_deadline_guard as tdg  # noqa: E402

LB = os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "longbench-v2", "data.json")
EARLIER = os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "so", "so-cq-a", "so", "results.jsonl")
OK_REC = '{"answer":"ok","relevant":true,"items":[{"key":"k","value":"v","where":"1"}]}'
RES = []
SCRIPT = [tdg.code("r = llm_query_batched([context[:3000], context[3000:6000]])\ns = llm_query(context[6000:9000])\n"
                   "print(len(r), len(s))"),
          tdg.code("answer['content'] = 'done'\nanswer['ready'] = True")]


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


class RawMock:
    """Records every request body as received (bytes). Root: SCRIPT by turn; sub-calls: a valid record when the
    request carries the SO regex, else free text."""

    def __init__(self):
        self.raw = []
        mock = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                data = self.rfile.read(int(self.headers["Content-Length"]))
                mock.raw.append(data)
                body = json.loads(data)
                msgs = body["messages"]
                if msgs[0]["role"] != "system":
                    guided = body.get("guided_regex") == sb.SO_REGEX or (body.get("extra_body") or {}).get("guided_regex") == sb.SO_REGEX
                    text = OK_REC if guided else "sub-reply"
                elif msgs[-1]["role"] == "assistant" and msgs[-1]["content"].startswith("Please provide a final answer"):
                    text = tdg.DEFAULT
                else:
                    text = SCRIPT[min(sum(m["role"] == "assistant" for m in msgs), len(SCRIPT) - 1)]
                out = json.dumps({"id": "x", "object": "chat.completion", "created": 0, "model": body.get("model", "m"),
                                  "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
                                  "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18}}).encode()
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)
                except OSError:
                    pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


def module(text, name):
    with tempfile.TemporaryDirectory() as tmp:
        return sb.cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(text, tmp, name)


def worker(text, mod, deadline, only=None):
    """Run the worker of a runner text as its driver does (worker_cmd of its own phase), with the dry-run data path.
    `only` replaces the phase's run list (used for the registered runner)."""
    mock = RawMock()
    tmp = tempfile.mkdtemp(prefix="socont-")
    pk = os.path.join(tmp, "run_rlm.py")
    open(pk, "w").write(text)
    mod.OUT = type(mod.OUT)(tmp)
    ph = dict(mod.PHASES[0], **({"only": only} if only is not None else {}))
    cmd = mod.worker_cmd(ph, sys.executable, pk, f"http://127.0.0.1:{mock.port}/v1", "mock", deadline)
    cmd = [cmd[0], "-I"] + cmd[1:] + ["--codeqa-json", LB]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    res = os.path.join(tmp, "so", "results.jsonl")
    rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
    return proc, rows, mock, cmd


def changed(a, b):
    return [l for l in difflib.unified_diff(a.split("\n"), b.split("\n"), n=0, lineterm="") if l[:1] in "+-"
            and not l.startswith(("---", "+++"))]


def simple_globals(m):
    out = {}
    for k, v in vars(m).items():
        if k.startswith("__") or callable(v) or type(v).__name__ == "module":
            continue
        try:
            out[k] = json.dumps(v, sort_keys=True, default=repr)
        except (TypeError, ValueError):
            out[k] = repr(v)
        if " at 0x" in out[k]:  # objects compared by identity (e.g. a threading.Lock): compare their type only
            out[k] = "object " + type(v).__name__
    return out


def main():
    base, new, ids = sc.build()
    print(f"  so-cq-a sha256 {sc.sha(base)[:16]}, so-cq-a2 sha256 {sc.sha(new)[:16]}, {len(new.encode())} bytes")
    # ---------------------------------------------------------------- C1
    d = changed(base, new)
    minus = [l[1:] for l in d if l[0] == "-"]
    plus = [l[1:] for l in d if l[0] == "+"]
    ok_c1 = sc.sha(base) == sb.EXPECTED["so-cq-a"] and len(minus) == len(plus) == 3 \
        and minus[0] == 'SO_SESSION = "so-cq-a"' and plus[0] == 'SO_SESSION = "so-cq-a2"' \
        and minus[1] == '    if session != "so-cq-a":' and plus[1] == '    if session != "so-cq-a2":' \
        and minus[2].replace(sc.OLD_ONLY, "@") == plus[2].replace('"only": ' + json.dumps(ids), "@") \
        and minus[2].count(sc.OLD_ONLY) == 1
    mb, mn = module(base, "so_cq_a"), module(new, "so_cq_a2")
    gb, gn = simple_globals(mb), simple_globals(mn)
    diff_keys = sorted(k for k in set(gb) | set(gn) if gb.get(k) != gn.get(k))
    ph_b, ph_n = dict(mb.PHASES[0]), dict(mn.PHASES[0])
    ok_c1 = ok_c1 and set(diff_keys) <= {"SO_SESSION", "M8B_SESSION", "PHASES", "OUT"} \
        and {k: v for k, v in ph_b.items() if k != "only"} == {k: v for k, v in ph_n.items() if k != "only"} \
        and (mb.KAGGLE_BUDGET_S, mb.LH_D1_ARMS) == (mn.KAGGLE_BUDGET_S, mn.LH_D1_ARMS) == (14400, ["B1R", "SO"]) \
        and ph_n["only"] == ids and set(ids) <= set(ph_b["only"])
    print(f"  C1 changed lines: {len(d)} ({len(minus)} removed, {len(plus)} added); module values differing: {diff_keys}")
    check("C1 diff: only the three session lines; all other runner values equal", ok_c1)
    # ---------------------------------------------------------------- C2
    deadline = time.time() + 10 ** 6
    p_b, rows_b, m_b, _ = worker(base, mb, deadline, only=ids)
    p_n, rows_n, m_n, cmd_n = worker(new, mn, deadline)
    roots = lambda m: [x for x in m.raw if json.loads(x)["messages"][0]["role"] == "system"]
    subs = lambda m: [x for x in m.raw if json.loads(x)["messages"][0]["role"] != "system"]
    guided = lambda m: sum(1 for x in subs(m) if "guided_regex" in json.loads(x) or "guided_regex" in (json.loads(x).get("extra_body") or {}))
    ok_c2 = p_b.returncode == 0 and p_n.returncode == 0 and len(m_b.raw) > 0 \
        and roots(m_b) == roots(m_n) and sorted(m_b.raw) == sorted(m_n.raw) \
        and collections.Counter(hashlib.sha256(x).hexdigest() for x in m_b.raw) == collections.Counter(hashlib.sha256(x).hexdigest() for x in m_n.raw)
    arms_b = collections.Counter(r.get("arm") for r in rows_b)
    print(f"  C2 request bodies: registered {len(m_b.raw)}, so-cq-a2 {len(m_n.raw)} (root {len(roots(m_n))}, sub-call "
          f"{len(subs(m_n))}, with guided_regex {guided(m_n)}); byte-identical root sequence {roots(m_b) == roots(m_n)}, "
          f"multiset {sorted(m_b.raw) == sorted(m_n.raw)}; rows {len(rows_b)} / {len(rows_n)}, arms {dict(arms_b)}")
    check("C2 request bodies byte-identical to the registered runner on the same run ids (root and sub-calls, B1R and SO)",
          ok_c2 and arms_b == {"B1R": 2, "SO": 2})
    # ---------------------------------------------------------------- C3
    earlier = [json.loads(l) for l in open(EARLIER) if l.strip()]
    key = lambda r: (r["run_id"], r.get("task_id"), r.get("seed"), r.get("depth"), r.get("arm"))
    skipped = sorted(key(r) for r in earlier if r.get("status") == "skipped_budget")
    ran = [r for r in rows_n if r.get("status") != "skipped_budget"]
    only_arg = cmd_n[cmd_n.index("--only-run-ids") + 1].split(",") if "--only-run-ids" in cmd_n else []
    ok_c3 = len(skipped) == 4 and len(rows_n) == len(ran) == 4 and sorted(key(r) for r in ran) == skipped \
        and sorted(only_arg) == sorted(x[0] for x in skipped) and all(r.get("status") == "ok" for r in ran) \
        and "--resume-glob" not in cmd_n
    print(f"  C3 runs executed {len(ran)}, rows {len(rows_n)}, skipped_budget rows of so-cq-a {len(skipped)}, "
          f"run list passed {len(only_arg)}; match {sorted(key(r) for r in ran) == skipped}")
    check("C3 so-cq-a2 runs exactly the four skipped_budget runs of so-cq-a (run id, task, seed, depth, arm)", ok_c3)
    # ---------------------------------------------------------------- C4
    kept = [r for r in earlier if r.get("status") != "skipped_budget"]
    merged = [r["run_id"] for r in kept] + [r["run_id"] for r in ran]
    ok_c4 = len(kept) == 72 and len(merged) == len(set(merged)) == 76 and set(merged) == set(ph_b["only"]) and len(ph_b["only"]) == 76
    print(f"  C4 merged rows {len(merged)} (72 + {len(ran)}), unique {len(set(merged))}, registered phase {len(ph_b['only'])}, "
          f"missing {len(set(ph_b['only']) - set(merged))}")
    check("C4 merge: 72 executed rows of so-cq-a + 4 new rows = the 76 runs of the registered phase, no duplicate", ok_c4)
    print(f"RESULT: {sum(RES)} of {len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
