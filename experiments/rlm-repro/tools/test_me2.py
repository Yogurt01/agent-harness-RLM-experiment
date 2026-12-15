"""Tests of the "Map-extract pilot v2" (docs/map-extract-pilot-v2.md): the checks of tools/test_me.py (v1) run on the v2
kernels of tools/me2_build.py (parts <= 4,000 tokens, extraction max_tokens 4,096), plus P1 (parameter pair) and A2
(validity, configuration and continuation of tools/me2_analysis.py). Chunking, fixed texts, the runner patches, kernels,
analysis. No model, no network (mock server on 127.0.0.1 with /tokenize counted by the local Qwen3 tokenizer); synthetic
contexts made at run time; real stored rows are read only for the reproduction and real contexts only for counts.
Prints PASS / FAIL per check and counts only (no dataset text).
  C1  chunking on synthetic contexts (Qwen3 tokenizer and a word counter; limits 40 / 300 / 12,000): parts are
      consecutive, start at 0, end at len(context), join back to the context (no character lost or repeated), every
      part <= the limit by the counter, a part ends at a line end unless its first line alone exceeds the limit,
      every part but the last is maximal (the next line end would not fit); empty context -> no part (limits 40 / 300 /
      4,000 in v2)
  C2  chunking on 2 real S1 contexts and 1 CodeQA context (counts only): same properties at 4,000 tokens
  F1  fixed texts: prompt and sentence sha256 as built into the kernels; the prompt has only the fields QUESTION, PART,
      PARTS, START, END, LINE_START, LINE_END, TEXT; no benchmark-specific word in either text; one-pass filling (a
      question containing a field name stays literal); two different tasks give the same fixed skeleton
  E1  in-process run (arm ME, mock): extraction requests (one per part, max_tokens 4,096, other sub-call settings, seed)
      all before the first
      root request; `evidence` exists in the REPL at the first turn (list of ((start, end), reply) of the expected
      length, spanning the context); the sentence is appended once to the first user message; row field map_extract
      (parts, calls, ok, none, tokens, injected, sentence, chunk_tokens_max 4,000, max_tokens 4,096) and the raw file
      out/map_extract/<run_id>.json
  E2  extraction errors (mock): HTTP 400 "maximum context length" on one part -> error counted, prompt_too_long 1,
      evidence None for that part; finish_reason "length" counted; budget 0 -> every part skipped_budget, 0 calls
  B1  ME off (arm L at depth 1 = d1): the ME runner gives the same row (without wall_secs and guard_* fields) and the
      same request bodies (sha256 multiset) as the same runner built without the ME edits, for a run that answers and
      one that runs out of turns; no /tokenize request, no map_extract field; patches restored
  K1  two kernels: identical rebuild, compile, < 1 MiB, check_module passes, no dataset text; push command has the T4
      accelerator and --timeout = the cap
  K2  mock dry run me2-oolong-s1 (2 tasks, worker subprocess): rows ok, arm ME, run ids, 4 parts each, evidence files,
      guard on
  K3  mock dry run me2-codeqa-s1 (1 task): row ok, parts = offline count, no gold in the row
  P1  parameter pair (4,000; 4,096): builder constants and kernel modules; the v1 -> v2 runner diff has exactly the
      registered changed lines (19 / 21 lines: names, output folder me2, CodeQA cap 9,000 s, the two constants) (root sub-calls keep args.sub_max_tokens); on every S1 and CodeQA context, every part
      <= 4,000 tokens and the largest extraction prompt + 4,096 <= 32,768 (max_model_len); 4 parts in every S1 task
  A1  analysis: reproduction of B1 seed 1 by tools/me2_analysis.py (S1 official 39.590, fully correct 37.5 = 15 / 40;
      CodeQA 31.58 = 6 / 19); decision rule boundaries; RUN = False exits 3; evidence use and extraction cost on
      synthetic rows
  A2  validity (cut share 0.10 valid, above invalid, per benchmark; no reply -> invalid), configuration check
      (4,000 / 4,096), continuation merge (first session first, skipped_budget rows replaced, first row kept)
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_me2.py <LongBench-v2 data.json> <CodeQA d1 k1> <tokenizer.json>
"""
import glob, hashlib, json, os, random, re, subprocess, sys, tempfile, threading, time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "third_party", "rlm"))
import me_analysis as ma
import me_build as mb
import me2_build as m2
import me2_analysis as m2a
import test_deadline_guard as tdg

SHARDS = sorted(glob.glob(os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data", "*.parquet")))
RES = []
EXTRACT_HEAD = "You will see one part of a long context"


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


class Mock:
    """OpenAI-compatible mock with /tokenize. Extraction requests (single user message starting with EXTRACT_HEAD):
    reply NONE for part 1, a fixed line otherwise; `fail_part` -> HTTP 400 with a context-length message; `length_part`
    -> finish_reason "length". Root requests: scripts of tools/test_deadline_guard (script_of). Other requests
    (root sub-calls): "sub-reply"."""

    def __init__(self, count, script_of=None):
        self.events, self.bodies, self.fail_part, self.length_part = [], [], None, None
        self.count, self.script_of = count, script_of
        mock = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def reply(self, code, obj):
                out = json.dumps(obj).encode()
                try:
                    self.send_response(code)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)
                except OSError:
                    pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path.endswith("/tokenize"):
                    mock.events.append(("tokenize", time.monotonic()))
                    return self.reply(200, {"count": mock.count(body["prompt"]), "tokens": [], "max_model_len": 32768})
                mock.bodies.append(hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest())
                msgs = body["messages"]
                finish, text = "stop", "sub-reply"
                if len(msgs) == 1 and msgs[0]["content"].startswith(EXTRACT_HEAD):
                    part = int(re.search(r"\nPart (\d+) of (\d+):", msgs[0]["content"]).group(1))
                    mock.events.append(("extract", time.monotonic(), part, {k: body.get(k) for k in
                                        ("max_tokens", "temperature", "top_p", "top_k", "seed", "chat_template_kwargs")}))
                    if part == mock.fail_part:
                        return self.reply(400, {"object": "error", "message": "This model's maximum context length is "
                                                "32768 tokens. However, you requested 40000 tokens.", "code": 400})
                    text = "NONE" if part == 1 else f"line {part}: a detail"
                    if part == mock.length_part:
                        finish = "length"
                elif msgs[0]["role"] == "system":
                    mock.events.append(("root", time.monotonic(), msgs))
                    if msgs[-1]["role"] == "assistant" and msgs[-1]["content"].startswith("Please provide a final answer"):
                        text = tdg.DEFAULT
                    else:
                        name = mock.script_of(msgs)
                        turns = tdg.SCRIPTS[name][1]
                        text = turns[min(sum(m["role"] == "assistant" for m in msgs), len(turns) - 1)]
                else:
                    time.sleep(0.01)
                self.reply(200, {"id": "x", "object": "chat.completion", "created": 0, "model": body.get("model", "m"),
                                 "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                                              "finish_reason": finish}],
                                 "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


tdg.SCRIPTS["me_probe"] = (0, [tdg.code("print('EVID', len(evidence), type(evidence).__name__, "
                                        "all(isinstance(x, tuple) and len(x) == 2 for x in evidence))\n"
                                        "print('SPAN', evidence[0][0][0], evidence[-1][0][1])"),
                               tdg.code("answer['content'] = 'final'\nanswer['ready'] = True")])


def me_ns():
    ns = {"json": json, "time": time, "contextmanager": contextmanager}
    exec(m2.me_src(), ns)
    return ns


def synth(n_lines, rng, long_line=None):
    words = ["alpha", "beta", "gamma", "delta", "x1", "y22", "zz", "42", "q", "omega", "-", "::"]
    lines = [" ".join(rng.choice(words) for _ in range(rng.randint(0, 30))) for _ in range(n_lines)]
    if long_line is not None:
        lines.insert(n_lines // 2, " ".join(rng.choice(words) for _ in range(long_line)))
    return "\n".join(lines) + ("\n" if rng.random() < 0.5 else "")


def chunk_ok(ctx, parts, count, limit):
    if not ctx:
        return parts == []
    ok = parts[0][0] == 0 and parts[-1][1] == len(ctx) and "".join(ctx[s:e] for s, e, _ in parts) == ctx
    ok &= all(parts[i][1] == parts[i + 1][0] for i in range(len(parts) - 1))
    ends = [i + 1 for i, ch in enumerate(ctx) if ch == "\n"] + ([len(ctx)] if not ctx.endswith("\n") else [])
    for i, (s, e, c) in enumerate(parts):
        ok &= c == count(ctx[s:e]) and c <= limit and e > s
        nxt = next(x for x in ends if x >= e)
        if nxt != e:  # ends inside a line: allowed only when the line from s does not fit
            first = next(x for x in ends if x > s)
            ok &= count(ctx[s:first]) > limit
        elif i < len(parts) - 1:  # maximal: the next line end does not fit
            nn = next((x for x in ends if x > e), None)
            ok &= nn is None or count(ctx[s:nn]) > limit
    return ok


def load_runner(text, tmp, name):
    return mb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(text, tmp, name)


def task(ctx, rp, tid="t_me"):
    return {"task_id": tid, "kind": "oolong", "prompt": ctx, "root_prompt": rp,
            "datapoint": {"answer": "", "answer_type": ""}, "gold": "", "answer_type": "", "task": "",
            "context_len_tokens": 1000, "context_chars": len(ctx)}


def main():
    data_path, k1, tok_path = sys.argv[1], sys.argv[2], sys.argv[3]
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(tok_path)
    qcount = lambda t: len(tok.encode(t, add_special_tokens=False).ids)
    wcount = lambda t: len(t.split())
    ns = me_ns()
    # ---------------------------------------------------------------- chunking
    rng, ok1, n1 = random.Random(20261216), True, 0
    for lim in (40, 300, 4000):
        for cnt in (qcount, wcount):
            for long_line in (None, 3 * lim):
                ctx = synth(rng.randint(5, 400), rng, long_line if lim < 4000 else None)
                parts = ns["me_chunks"](ctx, cnt, lim)
                ok1 &= chunk_ok(ctx, parts, cnt, lim)
                n1 += 1
    ok1 &= ns["me_chunks"]("", qcount, 40) == []
    one = ns["me_chunks"]("no newline at all " * 30, qcount, 40)
    ok1 &= chunk_ok("no newline at all " * 30, one, qcount, 40) and len(one) > 1
    check(f"C1 chunking on {n1 + 2} synthetic contexts: complete, no loss, <= limit, line ends, maximal", ok1)
    import pyarrow.parquet as pq
    h40 = None
    texts = {k: m2.build(k) for k in m2.KERNELS}
    with tempfile.TemporaryDirectory() as tmp:
        h40 = list(load_runner(texts["me2-oolong-s1"], tmp, "me_check").TASK_SETS["h40"])
    s1ctx = {}
    for p in SHARDS:
        for x in pq.read_table(p, columns=["id", "context_window_text", "question"], filters=[("id", "in", h40)]).to_pylist():
            s1ctx[x["id"]] = (x["context_window_text"], x["question"])
    data = {x["_id"]: x for x in json.load(open(data_path))}
    cq_ids = ma.load("cg_analysis.py").cq_task_ids()
    reals = [s1ctx[h40[0]][0], s1ctx[h40[1]][0], data[cq_ids[0]]["context"]]
    rparts = [ns["me_chunks"](c, qcount) for c in reals]
    check("C2 chunking on 2 real S1 and 1 CodeQA context at 4,000 tokens: same properties",
          all(chunk_ok(c, p, qcount, 4000) for c, p in zip(reals, rparts)))
    print(f"  parts {[len(p) for p in rparts]}, max part tokens {max(c for p in rparts for _, _, c in p)}")
    # ---------------------------------------------------------------- fixed texts
    fields = set(re.findall(r"<<([A-Z_]+)>>", mb.PROMPT))
    banned = ["oolong", "codeqa", "longbench", "label", "repository", "code", "trec", "choice", "correct answer",
              "count", "frequen", "dataset", "user", "instance"]
    low = (mb.PROMPT + " " + mb.SENTENCE).lower()
    filled = ns["me_fill"](mb.PROMPT, {"QUESTION": "Q <<TEXT>>", "PART": 1, "PARTS": 2, "START": 0, "END": 5,
                                       "LINE_START": 1, "LINE_END": 1, "TEXT": "abcde"})
    sk = lambda p: re.sub(r"Question:\n.*?\n\nPart \d+ of \d+: characters \d+ to \d+ \(lines \d+ to \d+\)", "Q",
                          re.sub(r"<part>\n.*\n</part>", "<part></part>", p, flags=re.S), flags=re.S)
    pa = ns["me_prompt"](reals[0], "first question?", 0, 2, 0, rparts[0][0][1])
    pb = ns["me_prompt"](reals[2], "another task (A) (B)", 1, len(rparts[2]), rparts[2][1][0], rparts[2][1][1])
    m = load_runner(texts["me2-codeqa-s1"], tempfile.mkdtemp(), "me_fixed")
    ok_f = (fields == {"QUESTION", "PART", "PARTS", "START", "END", "LINE_START", "LINE_END", "TEXT"}
            and not [w for w in banned if w in low] and "Q <<TEXT>>" in filled and filled.count("abcde") == 1
            and sk(pa) == sk(pb) and m.ME_PROMPT_SHA256 == mb.sha(mb.PROMPT) and m.ME_SENTENCE_SHA256 == mb.sha(mb.SENTENCE)
            and "<<" not in pa)
    check("F1 fixed prompt and sentence: fields only, no benchmark-specific word, one-pass fill, same skeleton, sha256", ok_f)
    print(f"  prompt sha256 {mb.sha(mb.PROMPT)[:12]}, sentence sha256 {mb.sha(mb.SENTENCE)[:12]}")
    # ---------------------------------------------------------------- in-process runs (ME and ME off)
    ctx = synth(1500, random.Random(7))
    with tempfile.TemporaryDirectory() as tmp:
        mod = load_runner(texts["me2-oolong-s1"], tmp, "me_runner_e1")
        mock = Mock(qcount, script_of=lambda msgs: "me_probe")
        args = tdg.args_for(mock.port, 60)
        out = Path(tmp) / "out"
        out.mkdir()
        import rlm.core.rlm as core
        before = (core.get_environment, core.build_rlm_system_prompt)
        row = mod.run_one(task(ctx, "SCRIPT:me_probe. Answer."), 1, args, out, 20000, 1, "_L20000_s1_ME", "ME")
        after = (core.get_environment, core.build_rlm_system_prompt)
        want_parts = ns["me_chunks"](ctx, qcount)
        ext = [e for e in mock.events if e[0] == "extract"]
        roots = [e for e in mock.events if e[0] == "root"]
        mx = row.get("map_extract") or {}
        repl2 = json.dumps(roots[1][2]) if len(roots) > 1 else ""
        raw = Path(out) / "map_extract" / f"{row['run_id']}.json"
        ev = json.loads(raw.read_text())["evidence"] if raw.exists() else []
        ok_e1 = (row["status"] == "ok" and row["arm"] == "ME" and row["response"] == "final"
                 and len(ext) == len(want_parts) > 1 and max(e[1] for e in ext) < roots[0][1]
                 and all(e[3] == {"max_tokens": 4096, "temperature": 0.7, "top_p": 0.8, "top_k": 20, "seed": 1,
                                  "chat_template_kwargs": {"enable_thinking": False}} for e in ext)
                 and roots[0][2][1]["content"].endswith("\n\n" + mb.SENTENCE)
                 and all(m_[1]["content"].count(mb.SENTENCE) == 1 for _, _, m_ in roots)
                 and f"EVID {len(want_parts)} list True" in repl2 and f"SPAN 0 {len(ctx)}" in repl2
                 and mx.get("parts") == len(want_parts) and mx.get("calls") == len(want_parts) and mx.get("ok") == len(want_parts)
                 and mx.get("none") == 1 and mx.get("evidence_injected") == 1 and mx.get("sentence_added") == 1
                 and mx.get("covered_chars") == len(ctx) and mx.get("errors") == {} and before == after
                 and mx.get("chunk_tokens_max") == 4000 and mx.get("max_tokens") == 4096
                 and [tuple(x[:2]) for x in ev] == [(s, e) for s, e, _ in want_parts] and ev[0][2] == "NONE"
                 and "a detail" not in json.dumps(row))
        print(f"  parts {len(want_parts)}, extraction requests {len(ext)}, root requests {len(roots)}, "
              f"map_extract keys {sorted(k for k in mx if k not in ('per_part', 'part_tokens'))}")
        check("E1 ME run: extraction before the first turn, `evidence` in the REPL, sentence once, row record, raw file", ok_e1)
        # errors, length, budget
        mock.fail_part, mock.length_part = 2, 3
        ev2, rec2 = mod.me_extract(task(ctx, "q"), args, 1, out, "err_run")
        mock.fail_part = mock.length_part = None
        old_budget = mod.ME_BUDGET_S
        mod.ME_BUDGET_S = 0.0
        ev3, rec3 = mod.me_extract(task(ctx, "q"), args, 1, out, "budget_run")
        mod.ME_BUDGET_S = old_budget
        ok_e2 = (len(want_parts) >= 3 and rec2["errors"] == {"HTTP400": 1} and rec2["prompt_too_long"] == 1 and ev2[1][1] is None
                 and rec2["finish_length"] == 1 and rec2["ok"] == len(want_parts) - 1 and ev2[2][1] is not None
                 and rec3["calls"] == 0 and rec3["errors"] == {"skipped_budget": len(want_parts)} and all(t is None for _, t in ev3))
        check("E2 extraction errors: context-length error counted, length counted, budget 0 skips every part", ok_e2)
        # ME off: same behaviour as the runner without ME edits
        base = load_runner(m2.build("me2-oolong-s1", with_me=False), tmp, "me_base")
        drop = lambda r: {k: v for k, v in r.items() if k != "wall_secs" and not k.startswith("guard_")}
        ok_b = True
        for name in ("normal", "outofturns"):
            rows, bodies = [], []
            for mm in (mod, base):
                mk = Mock(qcount, script_of=lambda msgs, n=name: n)
                o = Path(tmp) / f"b_{name}_{mm.__name__}"
                o.mkdir()
                r = mm.run_one(task(ctx, f"SCRIPT:{name}. Answer.", tid=f"t_{name}"), 1, tdg.args_for(mk.port, 60), o, 20000, 1,
                               "_L20000_s1", "L")
                rows.append(drop(r))
                bodies.append((sorted(mk.bodies), [e for e in mk.events if e[0] in ("tokenize", "extract")]))
            ok_b &= rows[0] == rows[1] and bodies[0][0] == bodies[1][0] and bodies[0][1] == [] and "map_extract" not in rows[0]
            ok_b &= rows[0]["arm"] == "lib"
        check("B1 ME off (arm L, depth 1): same row and request bodies as the runner without ME; no extraction", ok_b)
    # ---------------------------------------------------------------- kernels
    again = {k: m2.build(k) for k in m2.KERNELS}
    leaks = 0
    cqs = [data[t] for t in cq_ids]
    for t in texts.values():
        leaks += sum(c[i:i + 200] in t for c, _ in s1ctx.values() for i in range(0, len(c) - 200, 9000))
        leaks += sum(q.strip() in t for _, q in s1ctx.values() if len(q.strip()) >= 12)
        leaks += sum(x["context"][i:i + 200] in t for x in cqs for i in range(0, len(x["context"]) - 200, 90000))
        leaks += sum(x[k].strip() in t for x in cqs for k in ("question", "choice_A", "choice_B", "choice_C", "choice_D")
                     if len(x[k].strip()) >= 12)
    ok_k1 = all(texts[k] == again[k] for k in texts) and all(len(t.encode()) < mb.MAX_BYTES for t in texts.values()) and leaks == 0
    for k, t in texts.items():
        compile(t, k, "exec")
        with tempfile.TemporaryDirectory() as tmp:
            ok_k1 &= len(m2.check_module(load_runner(t, tmp, f"km_{k.replace('-', '_')}"), k, data_path if "codeqa" in k else None)) \
                == (40 if "oolong" in k else 19)
        print(f"  {k}: sha256 {hashlib.sha256(t.encode()).hexdigest()}, {len(t.encode())} bytes, cap {m2.CAPS[k]} s")
    with tempfile.TemporaryDirectory() as tmp:
        pr = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "me2_build.py"), "--kernel", "me2-oolong-s1",
                             "--out", os.path.join(tmp, "k")], capture_output=True, text=True)
        meta = json.load(open(os.path.join(tmp, "k", "kernel-metadata.json"))) if pr.returncode == 0 else {}
        ok_k1 &= (f"--accelerator NvidiaTeslaT4 --timeout {m2.CAPS['me2-oolong-s1']}" in pr.stdout
                  and meta.get("machine_shape") == "NvidiaTeslaT4" and meta.get("is_private") == "true"
                  and meta.get("id") == "bnnguynhu/rlm-me2-oolong-s1")
    check("K1 two kernels: identical rebuild, compile, < 1 MiB, check_module, no dataset text, push flags", ok_k1)
    print(f"  dataset text matches {leaks}")

    def dry(kernel, ids, extra):
        keys = {}

        def spy(msgs):
            k = hashlib.sha256(json.dumps(msgs[:2], sort_keys=True).encode()).hexdigest()
            keys.setdefault(k, "me_probe")
            return keys[k]
        mock = Mock(qcount, script_of=spy)
        tmp = tempfile.mkdtemp(prefix="metest-")
        pk = os.path.join(tmp, "run_rlm.py")
        open(pk, "w").write(texts[kernel])
        out = os.path.join(tmp, "out")
        cmd = [sys.executable, "-I", pk, "--worker", "--base-url", f"http://127.0.0.1:{mock.port}/v1", "--model", "mock",
               "--out", out, "--deadline", str(time.time() + 10 ** 6), "--configs", "20000:1", "--depths", "1",
               "--arms", "L", "--only-run-ids", ",".join(ids), "--resume-glob", ""] + extra
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        res = os.path.join(out, "results.jsonl")
        rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
        if proc.returncode or len(rows) != len(ids):
            print(proc.stderr[-3000:])
        files = sorted(os.listdir(os.path.join(out, "map_extract"))) if os.path.isdir(os.path.join(out, "map_extract")) else []
        evs = [len(json.load(open(os.path.join(out, "map_extract", f)))["evidence"]) for f in files]
        return proc, rows, evs, mock

    ids = [f"oolong_{h40[0]}_d1_L20000_s1_ME", f"oolong_{h40[1]}_d1_L20000_s1_ME"]
    proc, rows, evs, mk = dry("me2-oolong-s1", ids, ["--task-set", "h40", "--oolong-parquet", ",".join(SHARDS)])
    mxs = [r.get("map_extract") or {} for r in rows]
    ok_k2 = (proc.returncode == 0 and [r["run_id"] for r in rows] == ids and all(r["status"] == "ok" and r["arm"] == "ME" for r in rows)
             and [x.get("parts") for x in mxs] == [len(rparts[0]), len(rparts[1])] == [4, 4] and evs == [4, 4]
             and all(x.get("evidence_injected") == 1 and x.get("sentence_added") == 1 for x in mxs)
             and all(r["guard_on"] for r in rows) and all(r["score"] is not None for r in rows))
    check("K2 dry run me2-oolong-s1: rows ok, arm ME, 4 parts each, evidence files, guard on, scored", ok_k2)
    ids = [f"codeqa_{cq_ids[0]}_d1_L20000_s1_ME"]
    proc, rows, evs, mk = dry("me2-codeqa-s1", ids, ["--task-set", "codeqa", "--no-score", "--codeqa-json", data_path])
    mx = (rows[0].get("map_extract") or {}) if rows else {}
    ok_k3 = (proc.returncode == 0 and len(rows) == 1 and rows[0]["status"] == "ok" and rows[0]["gold"] == "" and rows[0]["arm"] == "ME"
             and mx.get("parts") == len(rparts[2]) and evs == [len(rparts[2])] and rows[0]["score"] is None)
    check("K3 dry run me2-codeqa-s1: row ok, parts = offline count, no gold", ok_k3)
    print(f"  CodeQA task parts {mx.get('parts')}, extraction secs {mx.get('secs')}")
    # ---------------------------------------------------------------- analysis
    pr = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "me2_analysis.py"), "--reproduce-only", "--cqd1", k1,
                         "--data", data_path], capture_output=True, text=True)
    rep = json.loads(pr.stdout) if pr.returncode == 0 else {}
    r_ok = (rep.get("ok") is True and rep["S1"]["official_mean"] == 39.59 and rep["S1"]["fc_runs"] == 15
            and rep["S1"]["fc_points"] == 37.5 and rep["CodeQA"]["correct"] == 6 and rep["CodeQA"]["acc_points"] == 31.58)
    rules = [ma.rule(5.0, -5.0)["decision"], ma.rule(4.999, 10)["decision"], ma.rule(20, -5.01)["decision"],
             ma.rule(-1, 0)["decision"]]
    g = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "me2_analysis.py"), "--out", os.path.join(tempfile.mkdtemp(), "x")],
                       capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as tmp:
        for rid, code_ in (("a", "x = evidence[0]"), ("b", "y = len(context)"), ("c", "my_evidence = 1")):
            os.makedirs(os.path.join(tmp, rid))
            open(os.path.join(tmp, rid, "t.jsonl"), "w").write(json.dumps({"code_blocks": [{"code": code_}]}) + "\n")
        eu = ma.evidence_use([{"run_id": "a"}, {"run_id": "b"}, {"run_id": "c"}], tmp)
    ec = ma.extraction_cost([{"map_extract": {"parts": 2, "calls": 2, "ok": 1, "none": 1, "errors": {"HTTP400": 1},
                                              "prompt_too_long": 1, "finish_length": 0, "prompt_tokens": 10, "completion_tokens": 3,
                                              "secs": 4.0, "covered_chars": 9, "context_chars": 9, "evidence_injected": 1,
                                              "sentence_added": 1, "chunk_error": None}}, {}])
    ok_a = (r_ok and rules == ["FULL", "STOP", "STOP", "STOP"] and g.returncode == 3 and "NOT APPROVED" in g.stderr
            and eu["runs_using_evidence"] == 1 and ec["parts"] == 2 and ec["errors"] == {"HTTP400": 1}
            and ec["runs_with_record"] == 1 and ec["parts_full_coverage"] == 1)
    check("A1 analysis: B1 seed 1 reproduced (39.590, 37.5 = 15/40; 31.58 = 6/19), rule boundaries, RUN = False exits 3", ok_a)
    # ---------------------------------------------------------------- parameter pair (v2)
    want_diff = {"-ME_CHUNK_TOKENS = 12000", "+ME_CHUNK_TOKENS = 4000  # v2 (v1: 12000)",
                 "+ME_MAX_TOKENS = 4096  # v2: max_tokens of an extraction request (v1: the sub-call max_tokens, 1024)"}
    ok_p = (m2.CHUNK_TOKENS, m2.EXTRACT_MAX_TOKENS, m2a.CHUNK_TOKENS, m2a.EXTRACT_MAX_TOKENS) == (4000, 4096, 4000, 4096)
    ok_p &= (ns["ME_CHUNK_TOKENS"], ns["ME_MAX_TOKENS"], ns["ME_CONCURRENCY"], ns["ME_BUDGET_S"]) == (4000, 4096, 8, 600.0)
    for k in m2.KERNELS:
        d = m2.diff_v1(k)
        changed = [l for l in d if l[:1] in "+-" and not l.startswith(("---", "+++"))]
        ok_p &= want_diff <= set(changed) and len(changed) == {"me2-oolong-s1": 19, "me2-codeqa-s1": 21}[k]
        ok_p &= all(("me2" in l or "v2" in l or "ME_MAX_TOKENS" in l or l.rstrip().endswith(f"{m2.CAPS[k]}, [\"ME\"]"))
                    for l in changed if l.startswith("+"))
        ok_p &= texts[k].count("args.sub_max_tokens") == mb.build(m2.V1_KERNEL[k]).count("args.sub_max_tokens") - 1
    s1_all = [c for c, _ in s1ctx.values()]
    cq_all = [data[t]["context"] for t in cq_ids]
    mx_prompt, n_s1 = 0, []
    for c, q in [(c, "q") for c in s1_all] + [(c, "q") for c in cq_all]:
        ps = ns["me_chunks"](c, qcount)
        ok_p &= chunk_ok(c, ps, qcount, 4000)
        if c in s1_all:
            n_s1.append(len(ps))
        mx_prompt = max(mx_prompt, max(qcount(ns["me_prompt"](c, q, i, len(ps), s, e)) for i, (s, e, _) in enumerate(ps)))
    ok_p &= mx_prompt + 4096 <= 32768 and set(n_s1) == {4} and len(n_s1) == len(set(h40))
    check("P1 parameter pair (4,000; 4,096): constants, v1 -> v2 diff, parts <= 4,000 on all contexts, prompt + 4,096 <= 32,768", ok_p)
    print(f"  S1 contexts {len(n_s1)} (parts {sorted(set(n_s1))}), CodeQA contexts {len(cq_all)}, largest prompt without the "
          f"question {mx_prompt} tokens")
    # ---------------------------------------------------------------- validity, configuration, continuation (v2)
    rec = lambda ok, cut: {"map_extract": {"ok": ok, "finish_length": cut, "chunk_tokens_max": 4000, "max_tokens": 4096}}
    v_a = m2a.validity([rec(100, 10)], [rec(50, 5)])
    v_b = m2a.validity([rec(1000, 101)], [rec(50, 0)])
    v_c = m2a.validity([rec(10, 0)], [rec(1000, 101)])
    v_d = m2a.validity([rec(0, 0)], [rec(10, 0)])
    cfg = (m2a.config_ok([rec(1, 0)]), m2a.config_ok([{"map_extract": {"chunk_tokens_max": 4000, "max_tokens": 2048}}]),
           m2a.config_ok([{"map_extract": {"chunk_tokens_max": 12000, "max_tokens": 4096}}]), m2a.config_ok([{}]))
    with tempfile.TemporaryDirectory() as tmp:
        for d, rows_ in (("s1", [{"run_id": "r1", "status": "ok", "n": 1}, {"run_id": "r2", "status": "skipped_budget", "n": 1}]),
                         ("s2", [{"run_id": "r2", "status": "ok", "n": 2}, {"run_id": "r1", "status": "ok", "n": 2}])):
            os.makedirs(os.path.join(tmp, d, "trajectories", rows_[0]["run_id"]))
            open(os.path.join(tmp, d, "results.jsonl"), "w").write("".join(json.dumps(r) + "\n" for r in rows_))
        load_rows = lambda p: {r["run_id"]: r for r in map(json.loads, open(p)) if r["status"] != "skipped_budget"}
        rows_m, td = m2a.merged(ma, [os.path.join(tmp, "s1"), os.path.join(tmp, "s2")], load_rows)
        ok_m = ({k: v["n"] for k, v in rows_m.items()} == {"r1": 1, "r2": 2} and sorted(os.listdir(td)) == ["r1", "r2"]
                and os.path.realpath(os.path.join(td, "r2")).startswith(os.path.realpath(os.path.join(tmp, "s2"))))
    ok_a2 = (v_a["valid"] and v_a["S1"]["cut_share"] == 0.1 and not v_b["valid"] and not v_b["S1"]["valid"] and v_b["CodeQA"]["valid"]
             and not v_c["valid"] and not v_c["CodeQA"]["valid"] and not v_d["valid"] and cfg == (True, False, False, False) and ok_m)
    check("A2 validity per benchmark (<= 0.10), configuration 4,000 / 4,096, continuation merge", ok_a2)
    print(f"{sum(RES)}/{len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
