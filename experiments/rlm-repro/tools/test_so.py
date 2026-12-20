"""Tests of "Structured sub-call replies" (arm SO; tools/so_build.py, tools/so_analysis.py). No model, no network (mock
server on 127.0.0.1); stored rows are read only for the leak scan and A2. Prints PASS / FAIL per check and counts only.
  D1  diff B1' runner -> SO kernels: exactly the lines of edits S1-S7 (OOLONG, CodeQA) and N1-N2 (S-NIAH); CodeQA base
      = cg-b2-codeqa + R1-R3 only
  D2  SO_ON = False: arm SO sends the same request bodies as arm B1R of b1r-s12 (sha256 multiset, root and sub-calls)
  D3  SO on: every sub-call body carries guided_regex = SO_REGEX and the prompt ends with SO_SUFFIX; root bodies carry
      no guided_regex; system message = B1''s; metadata message = B1''s + blank line + SO_ROOT_SENTENCE; rows ok with
      "structured" counts; preflight file written with ok = True
  P1  parse rules on the mock: valid first, valid after the one retry, invalid twice (free text; over-long answer) ->
      SO_INVALID, request error passed through without retry, cut reply counted; counts and rendered replies exact;
      sub_llm_records holds the valid records
  P2  preflight: a server that ignores guided_regex -> worker fails before the first run, so_preflight.json ok = False,
      no row written
  P3  the runner's so_parse / so_render equal the host copies on fixed cases
  G1  generality: no benchmark name, S1 label name, question-kind word or task-specific term in any SO text, the regex
      or the schema (automatic scan)
  G2  length bound: the regex's maximum width = so_max_chars() < SUB_MAX_TOKENS; boundary strings accepted / refused;
      schema limits = constants
  K1  seven kernels: identical rebuild, compile, < 1 MiB, check_module, kernels of one base differ only in session lines,
      no S1 or CodeQA dataset text
  N1  S-NIAH loader: 50 tasks rebuilt with every sha256 check; a changed value is refused
  A1  analysis: RUN = False exits 3; label boundaries; S-NIAH score; bootstrap CI fixed; validity thresholds; F4 on
      synthetic contexts
  A2  analysis end to end with RUN = True on synthetic SO kernels (copies of the stored B1' / B1 rows under the SO and
      B1R arms, fake S-NIAH rows, in a temporary folder): pilot VALID, B1' reproduced, effect 0, label STOP
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_so.py
"""
import collections, difflib, glob, hashlib, json, os, re, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "third_party", "rlm"))
import b1r_build as bb  # noqa: E402
import cg_build as cb  # noqa: E402
import so_analysis as sa  # noqa: E402
import so_build as sb  # noqa: E402
import test_deadline_guard as tdg  # noqa: E402

SHARDS = sorted(glob.glob(os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")))
LB = os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "longbench-v2", "data.json")
RES = []
OK_REC = '{"answer":"ok","relevant":true,"items":[{"key":"k","value":"v","where":"1"}]}'


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


def changed(a, b):
    return [l for l in difflib.unified_diff(a.split("\n"), b.split("\n"), n=0, lineterm="") if l[:1] in "+-"
            and not l.startswith(("---", "+++"))]


class Mock:
    """Root replies from tdg.SCRIPTS (per task, as test_b1r); sub-call replies by markers in the prompt."""

    def __init__(self, order, enforce=True):
        self.log, self.bodies, self.order, self.keys, self.enforce = [], [], order, {}, enforce
        mock = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                mock.log.append(hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest())
                mock.bodies.append(body)
                msgs = body["messages"]
                status, toks = 200, 7
                if msgs[0]["role"] != "system":
                    text, status, toks = mock.sub(body)
                elif msgs[-1]["role"] == "assistant" and msgs[-1]["content"].startswith("Please provide a final answer"):
                    text = tdg.DEFAULT
                else:
                    _, turns = tdg.SCRIPTS[mock.script_of(msgs)]
                    text = turns[min(sum(m["role"] == "assistant" for m in msgs), len(turns) - 1)]
                if status != 200:
                    out = json.dumps({"error": {"message": "bad request (mock)", "type": "BadRequestError", "code": 400}}).encode()
                else:
                    out = json.dumps({"id": "x", "object": "chat.completion", "created": 0, "model": body.get("model", "m"),
                                      "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                                                   "finish_reason": "stop"}],
                                      "usage": {"prompt_tokens": 11, "completion_tokens": toks, "total_tokens": 11 + toks}}).encode()
                try:
                    self.send_response(status)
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

    def script_of(self, msgs):
        k = hashlib.sha256(msgs[1]["content"].replace(bb_sent(), "").split("\n\n" + sb.SO_ROOT_SENTENCE)[0].encode()).hexdigest()
        if k not in self.keys:
            self.keys[k] = self.order[min(len(self.keys), len(self.order) - 1)]
        return self.keys[k]

    def sub(self, body):
        p = body["messages"][-1]["content"]
        guided = body.get("guided_regex") == sb.SO_REGEX or (body.get("extra_body") or {}).get("guided_regex") == sb.SO_REGEX
        retry = sb.SO_RETRY in p
        if "MARK_ERR" in p:
            return "", 400, 0
        if not guided or not self.enforce:
            return "sub-reply", 200, 7
        if "MARK_BAD" in p:
            return "free text, not a record", 200, 9
        if "MARK_LONG" in p:
            return '{"answer":"' + "x" * (sb.SO_A + 1) + '","relevant":true,"items":[]}', 200, 60
        if "MARK_RETRY" in p and not retry:
            return "free text first", 200, 5
        if "MARK_CUT" in p and not retry:
            return OK_REC[:50], 200, sb.SUB_MAX_TOKENS
        return OK_REC, 200, 20


def bb_sent():
    return " Each sub-LLM call can handle roughly ~100k tokens at once."


def dry(text, ids, order, enforce=True):
    mock = Mock(order, enforce)
    tmp = tempfile.mkdtemp(prefix="sotest-")
    pk = os.path.join(tmp, "run_rlm.py")
    open(pk, "w").write(text)
    out = os.path.join(tmp, "out")
    cmd = [sys.executable, "-I", pk, "--worker", "--base-url", f"http://127.0.0.1:{mock.port}/v1", "--model", "mock",
           "--out", out, "--deadline", str(time.time() + 10 ** 6), "--configs", "20000:1", "--depths", "1", "--arms", "L",
           "--only-run-ids", ",".join(ids), "--resume-glob", "", "--task-set", "h40", "--oolong-parquet", ",".join(SHARDS)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    res = os.path.join(out, "results.jsonl")
    rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
    return proc, rows, mock, out


def a2():
    """A2: so_analysis.analyse end to end on synthetic SO kernels built from stored rows (temporary folder)."""
    import shutil
    R = os.path.join(HERE, "..", "..", "..", "..", "analysis-raw")
    F = tempfile.mkdtemp(prefix="so-a2-")
    for k in ("b1r-s12", "b1r-s34", "codeqa-d1/k1", "codeqa-d1/k2"):
        os.makedirs(os.path.dirname(os.path.join(F, k)), exist_ok=True); os.symlink(os.path.join(R, k), os.path.join(F, k))
    def rows(ds, arm):
        out = []
        for d in ds:
            p = (glob.glob(os.path.join(R, d, "*", "results.jsonl")) or [os.path.join(R, d, "results.jsonl")])[0]
            out += [json.loads(l) for l in open(p) if l.strip()]
        return [r for r in out if r.get("depth") == 1 and r.get("arm") == arm]
    st = {"active": True, "calls": 10, "completions": 10, "cut_or_overlong": 0, "usage_at_max_tokens": 0, "invalid_final": 0, "request_errors": 0, "retried": 0}
    def write(d, rs):
        os.makedirs(os.path.join(F, d), exist_ok=True)
        with open(os.path.join(F, d, "results.jsonl"), "w") as f:
            for r in rs: f.write(json.dumps(r) + "\n")
        json.dump({"ok": True}, open(os.path.join(F, d, "so_preflight.json"), "w"))
    def re_arm(r, arm, src):
        r = dict(r, arm=arm, structured=st); r["run_id"] = r["run_id"][: -len(src)] + "_" + arm if src else r["run_id"] + "_" + arm; return r
    b = rows(["b1r-s12", "b1r-s34"], "B1R")
    write("so/so-s1-a", [re_arm(r, "SO", "_B1R") for r in b if r["seed"] in (1, 2)]); write("so/so-s1-b", [re_arm(r, "SO", "_B1R") for r in b if r["seed"] in (3, 4)])
    c = rows(["codeqa-d1/k1", "codeqa-d1/k2"], "lib")
    for d, ss in (("so/so-cq-a", (1, 2)), ("so/so-cq-b", (3, 4))):
        write(d, [re_arm(r, a, "") for r in c if r["seed"] in ss for a in ("SO", "B1R")])
    spec = json.load(open(os.path.join(R, "sniah", "spec.json")))
    write("so/so-sniah", [{"run_id": f"sniah_{x['index']:02d}_d1_L20000_s1_{a}", "task_id": f"sniah_{x['index']:02d}", "seed": 1, "depth": 1, "arm": a,
                           "status": "ok", "wall_secs": 50, "structured": st, "response": "the number is " + (x["value"] if i % 3 else "0")} for i, x in enumerate(spec) for a in ("SO", "B1R")])
    write("so/so-pilot-s1", [re_arm(r, "SO", "_B1R") for r in b if r["seed"] == 1]); write("so/so-pilot-cq", [re_arm(r, "SO", "") for r in c if r["seed"] == 1])
    class A:
        data, raw, sniah_spec = os.path.join(R, "longbench-v2", "data.json"), F, os.path.join(R, "sniah", "spec.json")
    sa.RUN = True
    try:
        p, m = sa.analyse(A, True), sa.analyse(A, False)
    finally:
        sa.RUN = False
        for k in ("b1r-s12", "b1r-s34", "codeqa-d1/k1", "codeqa-d1/k2"):
            os.unlink(os.path.join(F, k))  # the links only; the stored folders are not touched
        shutil.rmtree(F)
    print(f"  A2 pilot {p['label']}; main {m['label']}, complete {m['complete']}, B1' reproduced {m['b1r_reproduced']}, "
          f"valid {m['valid']}, effect {m['primary']['effect_points']}, CodeQA diff {m['cq']['diff']}, S-NIAH diff {m['sniah']['diff']}")
    return p["label"] == "VALID" and m["label"] == "STOP" and m["complete"] and m["b1r_reproduced"] and m["valid"] \
        and m["primary"]["effect_points"] == 0 and m["cq"]["diff"] == 0 and m["sniah"]["diff"] == 0


def main():
    oo = sb.base_text("OO")
    cq0 = cb.build("cg-b2-codeqa")
    cq = sb.base_text("CQ")
    texts = {k: sb.build(k) for k in sb.KERNELS}
    # ---------------------------------------------------------------- D1
    src_lines = set(sb.so_src().split("\n"))

    def s7_lines(k):
        _, _, arms, _, cap = sb.KERNELS[k]
        return set(sb.S7_BLOCK.replace("__SESSION__", json.dumps(k)).replace("__PHASE__", sb.phase(k))
                   .replace("__CAP__", str(cap)).replace("__ARMS__", json.dumps(arms)).split("\n"))

    def account(base, k, extra=frozenset()):
        d = changed(base, texts[k])
        minus = {l[1:] for l in d if l[0] == "-"}
        plus = [l[1:] for l in d if l[0] == "+"]
        want_minus = {x.rstrip("\n") for x in (sb.S2_OLD, sb.S3_OLD, sb.S4_OLD)}
        allowed = src_lines | s7_lines(k) | set(extra) | {x for y in (sb.S2_NEW, sb.S3_NEW, sb.S4_NEW, sb.S5_NEW, sb.S6_NEW) for x in y.split("\n")}
        return minus == want_minus and all(l in allowed for l in plus), len(d)

    ok_oo, n_oo = account(oo, "so-s1-a")
    meta_n = json.load(open(sb.SNIAH_JSON))
    n1 = set(sb.N1_BLOCK.replace("__RULER__", meta_n["ruler_commit"][:12]).split("\n")) | set(sb.N2_NEW.split("\n"))
    s_new = {x for y in (sb.S2_NEW, sb.S3_NEW, sb.S4_NEW, sb.S5_NEW, sb.S6_NEW) for x in y.split("\n")}
    d_n = changed(oo, texts["so-sniah"])
    ok_n = {l[1:] for l in d_n if l[0] == "-"} == {x.rstrip("\n") for x in (sb.S2_OLD, sb.S3_OLD, sb.S4_OLD)} | {sb.N2_OLD.split("\n")[0]} \
        and all(l[1:] in src_lines | s7_lines("so-sniah") | n1 | s_new or l[1:].startswith("SNIAH_SPEC = [") for l in d_n if l[0] == "+")
    ok_cq, n_cq = account(cq, "so-cq-a")
    d_r = changed(cq0, cq)
    r_minus = [l[1:] for l in d_r if l[0] == "-"]
    r_plus = [l[1:] for l in d_r if l[0] == "+"]
    ok_r = len(r_minus) == 3 and len(r_plus) == 5 and bb.R1_OLD.rstrip("\n") in r_minus and bb.R2_OLD.rstrip("\n") in r_minus \
        and any(bb.R3_OLD in l for l in r_minus) and all(l in r_plus for l in bb.R1_NEW.rstrip("\n").split("\n")) \
        and bb.R2_NEW.rstrip("\n") in r_plus and any(bb.R3_NEW in l for l in r_plus)
    print(f"  D1 changed lines: B1' -> so-s1-a {n_oo}, B1' -> so-sniah {len(d_n)}, CQ base -> so-cq-a {n_cq}, cg-b2-codeqa -> CQ base {len(d_r)}")
    check("D1 diff: only edits S1-S7 (+ N1-N2 for S-NIAH); CodeQA base = cg-b2-codeqa + R1-R3", ok_oo and ok_n and ok_cq and ok_r)
    # ---------------------------------------------------------------- D2, D3, P1, P2: mock dry runs
    tdg.SCRIPTS["deleg"] = (0, [tdg.code("r = llm_query_batched([context[:3000], context[3000:6000]])\nprint(len(r))"),
                                tdg.code("answer['content'] = 'done'\nanswer['ready'] = True")])
    tdg.SCRIPTS["fmt"] = (0, [tdg.code('r = llm_query_batched(["MARK_OK a", "MARK_RETRY b", "MARK_BAD c", "MARK_LONG d", '
                                       '"MARK_ERR e", "MARK_CUT f"])\ns = llm_query("MARK_OK g")\n'
                                       'print("OUT" + repr([r, s, len(sub_llm_records), sub_llm_records[0]]))'),
                              tdg.code("answer['content'] = 'done'\nanswer['ready'] = True")])
    import pyarrow.parquet as pq
    with tempfile.TemporaryDirectory() as tmp:
        h40 = list(cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(texts["so-s1-a"], tmp, "so_h40").TASK_SETS["h40"])
    t1, t2, t3 = h40[0], h40[1], h40[2]
    ids = lambda arm, ts=(t1, t2): [f"oolong_{t}_d1_L20000_s1_{arm}" for t in ts]
    order = ["normal", "deleg"]
    b1r = bb.build("b1r-s12")
    p_b, rows_b, m_b, _ = dry(b1r, ids("B1R"), order)
    p_off, rows_off, m_off, _ = dry(sb.build("so-s1-a", on=False), ids("SO"), order)
    ok_d2 = p_b.returncode == 0 and p_off.returncode == 0 and len(rows_b) == len(rows_off) == 2 \
        and collections.Counter(m_b.log) == collections.Counter(m_off.log) and all("structured" not in r for r in rows_off)
    print(f"  D2 requests B1R {len(m_b.log)}, SO-off {len(m_off.log)}")
    check("D2 SO_ON = False: arm SO sends the same request bodies as arm B1R (root and sub-calls)", ok_d2)
    p_on, rows_on, m_on, out_on = dry(texts["so-s1-a"], ids("SO"), order)
    subs = [b for b in m_on.bodies if b["messages"][0]["role"] != "system"]
    roots = [b for b in m_on.bodies if b["messages"][0]["role"] == "system"]
    roots_b = [b for b in m_b.bodies if b["messages"][0]["role"] == "system"]
    probes = [b for b in subs if "guided_regex" in b and b.get("seed") == 1 and b["messages"][0]["content"].startswith(sb.SO_PROBES)]
    calls = [b for b in subs if b not in probes]
    pf = json.load(open(os.path.join(out_on, "so_preflight.json"))) if os.path.exists(os.path.join(out_on, "so_preflight.json")) else {}
    ok_d3 = p_on.returncode == 0 and len(rows_on) == 2 and len(probes) == 2 and pf.get("ok") is True \
        and all(b.get("guided_regex") == sb.SO_REGEX and b["messages"][-1]["content"].endswith(sb.SO_SUFFIX) for b in calls) \
        and len(calls) == 8 and all("guided_regex" not in b for b in roots) and len(roots) == len(roots_b) \
        and all(a["messages"][0] == b["messages"][0] and a["messages"][1]["content"] == b["messages"][1]["content"] + "\n\n" + sb.SO_ROOT_SENTENCE
                for a, b in zip(roots, roots_b)) \
        and all(r["status"] == "ok" and r["arm"] == "SO" and r["structured"]["active"] for r in rows_on) \
        and [r["structured"]["calls"] for r in rows_on] == [r["subcalls_attempted"] for r in rows_b] == [6, 2] \
        and [r["structured"]["valid"] for r in rows_on] == [6, 2] and [r["subcalls_attempted"] for r in rows_on] == [6, 2]
    print(f"  D3 sub-call bodies {len(calls)} (+ {len(probes)} preflight probes), root bodies {len(roots)}; preflight ok {pf.get('ok')}")
    check("D3 SO on: guided_regex and suffix on sub-calls only; system = B1'; metadata + sentence; rows and preflight ok", ok_d3)
    p_f, rows_f, m_f, out_f = dry(texts["so-s1-a"], ids("SO", (t3,)), ["fmt"])
    st = rows_f[0]["structured"] if rows_f else {}
    want = {"calls": 7, "requests": 11, "completions": 10, "cut_or_overlong": 3, "valid_first": 2, "retried": 4, "valid": 4,
            "invalid_final": 2, "request_errors": 1, "prompt_not_text": 0, "relevant_true": 4, "relevant_false": 0}
    so_out = None
    for f in glob.glob(os.path.join(out_f, "trajectories", "*", "*.jsonl")):
        for l in open(f):
            x = json.loads(l)
            for b in x.get("code_blocks") or []:
                s = (b.get("result") or {}).get("stdout") or ""
                if s.startswith("OUT"):
                    so_out = eval(s[3:].strip(), {"__builtins__": {}})
    rend = sb.so_render_local(sb.so_parse_local(OK_REC))
    ok_p1 = p_f.returncode == 0 and all(st.get(k) == v for k, v in want.items()) and st.get("items_hist") == {"1": 4} \
        and so_out is not None and so_out[0][0] == rend and so_out[0][1] == rend and so_out[0][2] == sb.SO_INVALID \
        and so_out[0][3] == sb.SO_INVALID and so_out[0][4].startswith("Error:") and so_out[0][5] == rend and so_out[1] == rend \
        and so_out[2] == 4 and so_out[3] == sb.so_parse_local(OK_REC) \
        and sum(sb.SO_RETRY in b["messages"][-1]["content"] for b in m_f.bodies) == 4
    print(f"  P1 structured counts: {', '.join(f'{k} {st.get(k)}' for k in want)}")
    check("P1 parse rules: valid, one retry, invalid -> fixed error string, request error passed, cut counted, records", ok_p1)
    p_x, rows_x, m_x, out_x = dry(texts["so-s1-a"], ids("SO", (t1,)), ["normal"], enforce=False)
    pfx = json.load(open(os.path.join(out_x, "so_preflight.json"))) if os.path.exists(os.path.join(out_x, "so_preflight.json")) else {}
    ok_p2 = p_x.returncode != 0 and pfx.get("ok") is False and not rows_x and len(m_x.bodies) == 2
    check("P2 preflight: a server that ignores the format -> no run starts, so_preflight.json ok = False", ok_p2)
    # ---------------------------------------------------------------- P3
    with tempfile.TemporaryDirectory() as tmp:
        mod = cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(texts["so-s1-a"], tmp, "so_mod")
    cases = [OK_REC, " " + OK_REC + "\n", '{"answer":"","relevant":false,"items":[]}', "free", "", None, 3,
             '{"answer": "a","relevant":true,"items":[]}', '{"relevant":true,"answer":"a","items":[]}',
             '{"answer":"' + "a" * sb.SO_A + '","relevant":false,"items":[' + ",".join(['{"key":"' + "k" * sb.SO_K + '","value":"'
                                                                                     + "v" * sb.SO_V + '","where":"' + "w" * sb.SO_W + '"}'] * sb.SO_N) + "]}",
             '{"answer":"a","relevant":true,"items":[{"key":"k","value":"v","where":""}]}']
    ok_p3 = all(mod.so_parse(c) == sb.so_parse_local(c) for c in cases) and \
        all(mod.so_render(r) == sb.so_render_local(r) for r in (sb.so_parse_local(c) for c in cases) if r) and \
        sum(sb.so_parse_local(c) is not None for c in cases) == 5
    check("P3 runner so_parse / so_render = host copies on fixed cases", ok_p3)
    # ---------------------------------------------------------------- G1
    sra = cb.load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    labels, s1ctx = set(), []
    for p in SHARDS:
        for x in pq.read_table(p, columns=["id", "context_window_text", "context_window_text_with_labels", "question"],
                               filters=[("id", "in", h40)]).to_pylist():
            labels |= {lab for *_, lab in sra.parse_lines(x["context_window_text_with_labels"], True) if lab}
            s1ctx.append((x["context_window_text"], x["question"]))
    terms = ["oolong", "codeqa", "longbench", "niah", "ruler", "needle", "haystack", "magic", "trec", "label", "category",
             "categories", "question type", "count", "frequent", "most common", "least common", "comparison", "numeric", "user",
             "date", "instance", "choice", "option", "multiple", "repository", "code", "function", "class ", "file",
             "(a)", "(b)", "a)", "b)", "letter"]
    blob = json.dumps([sb.SO_SUFFIX, sb.SO_RETRY, sb.SO_ROOT_SENTENCE, sb.SO_INVALID, list(sb.SO_PROBES), sb.SO_REGEX, sb.SO_SCHEMA]).lower()
    hits = [t for t in terms if t in blob] + [l for l in labels if len(l) >= 3 and re.search(r"\b" + re.escape(l.lower()) + r"\b", blob)]
    print(f"  G1 terms scanned {len(terms)}, S1 label names {len(labels)}; hits {len(hits)}")
    check("G1 generality: no benchmark, label, question-kind or task-specific string in the SO texts, regex or schema", not hits and labels)
    # ---------------------------------------------------------------- G2
    try:
        import re._parser as srep
    except ImportError:
        import sre_parse as srep
    width = srep.parse(sb.SO_REGEX).getwidth()[1]
    rx = re.compile(sb.SO_REGEX)
    mx = cases[9]
    bad = [mx.replace('"answer":"', '"answer":"a', 1), '{"answer":"a","relevant":true,"items":[' + ",".join(['{"key":"k","value":"v","where":"w"}'] * (sb.SO_N + 1)) + "]}",
           '{"answer":"a\\"b","relevant":true,"items":[]}', '{"answer":"\u00e9","relevant":true,"items":[]}',
           '{"answer":"a","relevant":"yes","items":[]}', '{"answer":"a","relevant":true}']
    sch = sb.SO_SCHEMA["properties"]
    ok_g2 = width == sb.so_max_chars() == len(mx) and width + 1 < sb.SUB_MAX_TOKENS and rx.fullmatch(mx) \
        and not any(rx.fullmatch(b) for b in bad) and (sch["answer"]["maxLength"], sch["items"]["maxItems"],
                                                         sch["items"]["items"]["properties"]["key"]["maxLength"],
                                                         sch["items"]["items"]["properties"]["value"]["maxLength"],
                                                         sch["items"]["items"]["properties"]["where"]["maxLength"]) == (sb.SO_A, sb.SO_N, sb.SO_K, sb.SO_V, sb.SO_W)
    print(f"  G2 regex max width {width} characters (= so_max_chars {sb.so_max_chars()}); bound with stop token {width + 1} < {sb.SUB_MAX_TOKENS}")
    check("G2 length bound and boundary strings; schema limits = constants", ok_g2)
    # ---------------------------------------------------------------- K1
    again = {k: sb.build(k) for k in sb.KERNELS}
    leaks = sum(c[i:i + 200] in t for t in texts.values() for c, _ in s1ctx for i in range(0, len(c) - 200, 9000)) \
        + sum(q.strip() in t for t in texts.values() for _, q in s1ctx if len(q.strip()) >= 12)
    if os.path.exists(LB):
        cqd = {x["_id"]: x["context"] for x in json.load(open(LB))}
        for t in json.load(open(os.path.join(HERE, "cqd1_tasks.json")))["tasks"]:
            c = cqd[t["id"]]
            leaks += sum(c[i:i + 200] in tx for tx in texts.values() for i in range(0, len(c) - 200, len(c) // 5 + 1))
    ok_k1 = all(texts[k] == again[k] and len(texts[k].encode()) < sb.MAX_BYTES for k in texts) and leaks == 0
    for k, t in texts.items():
        compile(t, k, "exec")
        with tempfile.TemporaryDirectory() as tmp:
            ok_k1 &= len(sb.check_module(cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(t, tmp, f"k_{k.replace('-', '_')}"), k)) > 0
        print(f"  {k}: sha256 {hashlib.sha256(t.encode()).hexdigest()}, {len(t.encode())} bytes")
    sess = ("SO_SESSION =", "if session !=", "return [{", "configs", "\"only\"")
    pairs = [("so-s1-a", "so-s1-b"), ("so-pilot-s1", "so-s1-a"), ("so-cq-a", "so-cq-b"), ("so-pilot-cq", "so-cq-a")]
    for a_, b_ in pairs:
        d = changed(texts[a_], texts[b_])
        ok_k1 &= bool(d) and all(any(x in l for x in sess) for l in d)
    if os.path.exists(LB):
        del cqd
    print(f"  dataset text matches {leaks}")
    check("K1 seven kernels: rebuild, compile, < 1 MiB, check_module, same-base kernels differ only in session lines, no dataset text", ok_k1)
    # ---------------------------------------------------------------- N1
    with tempfile.TemporaryDirectory() as tmp:
        m = cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(texts["so-sniah"], tmp, "so_sniah")
        ts = m.load_sniah_tasks()
        meta = json.load(open(sb.SNIAH_JSON))
        ok_n1 = len(ts) == 50 and [t["task_id"] for t in ts] == [f"sniah_{x['index']:02d}" for x in meta["tasks"]] \
            and all(t["context_chars"] == x["chars"] and t["context_len_tokens"] == x["tokens"] for t, x in zip(ts, meta["tasks"]))
        m.SNIAH_SPEC[0] = dict(m.SNIAH_SPEC[0], v=str(int(m.SNIAH_SPEC[0]["v"]) + 1))
        try:
            m.load_sniah_tasks()
            ok_n1 = False
        except RuntimeError:
            pass
    check("N1 S-NIAH loader: 50 tasks with all sha256 checks; a changed value is refused", ok_n1)
    # ---------------------------------------------------------------- A1
    with tempfile.TemporaryDirectory() as tmp:
        g = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "so_analysis.py"), "--data", "x", "--raw", "x",
                            "--out", os.path.join(tmp, "x")], capture_output=True, text=True)
        g2 = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "so_analysis.py"), "--pilot", "--data", "x", "--raw", "x",
                             "--out", os.path.join(tmp, "y")], capture_output=True, text=True)
    base = {"complete": True, "valid": True, "primary": {"p": 0.04, "effect_points": 1.0}, "cq": {"diff": -5.0}, "sniah": {"diff": -4.0}}
    labs = [sa.label(base), sa.label(dict(base, primary={"p": 0.05, "effect_points": 9})), sa.label(dict(base, primary={"p": 0.001, "effect_points": -3})),
            sa.label(dict(base, cq={"diff": -5.01})), sa.label(dict(base, sniah={"diff": -4.01})), sa.label(dict(base, valid=False)),
            sa.label(dict(base, complete=False))]
    rows = {f"r{i}": {"status": "ok", "wall_secs": 10, "structured": {"calls": 100, "completions": 100, "cut_or_overlong": 1, "invalid_final": 2}} for i in range(3)}
    v_ok = sa.validity(rows, list(rows), [5.0])
    v_bad = sa.validity({k: dict(r, structured=dict(r["structured"], cut_or_overlong=2)) for k, r in rows.items()}, list(rows), [5.0])
    v_slow = sa.validity(rows, list(rows), [4.9])
    rw = __import__("random").Random(5)
    ctx = "\n".join(" ".join("".join(rw.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rw.randint(3, 9))) for _ in range(9))
                    + " || " + " ".join("".join(rw.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rw.randint(3, 9))) for _ in range(5))
                    for i in range(40))
    lines = ctx.split("\n")
    cov_all = sa.unit_coverage(ctx, ["\n".join(lines)])["coverage"]
    cov_half = sa.unit_coverage(ctx, ["\n".join(lines[:20])])["coverage"]
    cov_part = sa.unit_coverage(ctx, [l.split(" || ", 1)[0] for l in lines])["coverage"]
    cov_short = sa.unit_coverage(ctx, [l[:15] for l in lines])["coverage"]
    fb = sa.unit_coverage("ab\ncd\n" * 30, ["ab cd ab cd ab cd ab cd ab cd ab cd"])
    ok_a = g.returncode == 3 and g2.returncode == 3 and "NOT APPROVED" in g.stderr \
        and labs == ["GO", "STOP", "STOP", "STOP", "STOP", "INVALID", "INCOMPLETE"] \
        and sa.sniah_score("The number is 1234567.", "1234567") == 100.0 and sa.sniah_score("none", "1234567") == 0.0 \
        and v_ok["ok"] and not v_bad["ok"] and not v_slow["ok"] \
        and cov_all == 1.0 and abs(cov_half - 0.5) < 0.05 and cov_part == 1.0 and cov_short == 0.0 and fb["fallback"] is True
    print(f"  A1 labels {labs}; F4 synthetic: all {cov_all}, half {cov_half:.3f}, part of each line {cov_part}, short pieces {cov_short}, fallback {fb['fallback']}")
    check("A1 analysis: RUN = False exits 3, label boundaries, S-NIAH score, validity thresholds, F4 on synthetic contexts", ok_a)
    del texts, again, s1ctx, labels, mod, m_b, m_off, m_on, m_f, m_x
    __import__("gc").collect()
    check("A2 analysis end to end on synthetic SO kernels: pilot VALID, B1' reproduced, label STOP", a2())
    print(f"{sum(RES)}/{len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
