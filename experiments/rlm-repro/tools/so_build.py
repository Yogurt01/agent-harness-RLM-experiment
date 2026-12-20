"""Build the kernels of "Structured sub-call replies" (arm SO; docs/structured-output-design.md, registration
docs/structured-output.md). Arm SO = B1' (the library prompt in the B1 re-run runner, tools/b1r_build.py) + one change:
every sub-call of the root (llm_query / llm_query_batched) gets a fixed reply format: a fixed format instruction is
appended to the prompt, the reply is constrained by vLLM's guided decoding (guided_regex, xgrammar backend) to one
compact JSON record of bounded length, the harness parses it (one retry on a format failure), and the root receives a
short fixed rendering (answer line + at most 6 "- key: value [where]" lines); the parsed records are appended to the
REPL list `sub_llm_records`, and one fixed sentence in the root's metadata message describes the format. Everything
else is B1' (library prompt + orchestrator addendum, metadata sentence kept, deadline guard 900 s, 12 turns, sampling,
sub-call max_tokens 1,024, seeds, tasks, passive coverage records).

Bases (each pinned by sha256; no library file and no registered tool is edited):
  OO  the b1r-s12 runner text (tools/b1r_build.build, sha256 20dd9d2b...), for OOLONG S1 and S-NIAH kernels;
  CQ  the cg-b2-codeqa runner text (tools/cg_build.build, sha256 fbb3fe4e...) + edits R1-R3 of tools/b1r_build.py
      (arm B1R = the library prompt), for CodeQA kernels.
Edits (each anchor must occur exactly once, else the build is refused):
  S1  before run_one: the SO block (SO_SRC: constants, regex, texts, parse / render, structured_subcalls, so_preflight);
  S2  CG_ARMS gets "SO" (row label, run-id suffix and passive coverage records as B1R; SO keeps the library prompt);
  S3  run_one: sub_sampling_args pass through so_sub_sampling (adds guided_regex for arm SO only);
  S4  run_one: structured_subcalls(depth == 1 and arm SO, sub max_tokens) entered after coverage_gate;
  S5  run_one: the row gets "structured" (counts only);
  S6  worker: so_preflight before the first run (two guided probe requests; fatal if the format is not enforced);
  S7  after the session line: the SO session block (SO_SESSION, so_session_phases): phases, arms, cap;
  N1  (S-NIAH kernels) after the TASK_GROUPS asserts: the S-NIAH block (spec, load_sniah_tasks; sha256 checks);
  N2  (S-NIAH kernels) worker: task set "sniah" loads these tasks.
With SO_ON = False (test variant) arm SO sends exactly B1''s requests (tools/test_so.py D2).
Exit codes: 0 built; 2 usage; 4 sha256 mismatch; 5 anchors, constants, size or checks.
Read-only on the repository, no network, no push.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/so_build.py --kernel <name> [--sniah-spec <spec.json>] \\
      [--expect-sha <sha256>] [--out <new folder>]
"""
import argparse, hashlib, json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import b1r_build as bb  # noqa: E402
import cg_build as cb  # noqa: E402

B1R_BUILD_SHA = "724e657f71fec8c97ace4b5b5f22ccb5fe9f47314af24151f25a4838f6b9b0b5"  # tools/b1r_build.py as committed
CG_BUILD_SHA = "090b8c9482467aae9f021a0bdb68370841f774569a9c1d405d897b3246b06b6e"  # tools/cg_build.py as committed
OO_SHA = "20dd9d2b5a2209dec7de6e9119551a32abbdccf31e98d29489eac4b3ca84d56b"  # b1r-s12 (registered, run)
CQ_B2_SHA = "fbb3fe4e2799ddba1042dfa2fe0984a098650c03b5260d9e9b4281e07a880f6f"  # cg-b2-codeqa (registered, run)
SNIAH_JSON = os.path.join(HERE, "sniah_tasks.json")
SNIAH_SPEC_DEFAULT = os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "sniah", "spec.json")
Fail, sha, edit, MAX_BYTES, BASE_META = cb.Fail, cb.sha, cb.edit, cb.MAX_BYTES, cb.BASE_META

# ------------------------------------------------------------------ the format (fixed before any run)
SO_A, SO_K, SO_V, SO_W, SO_N = 160, 24, 56, 16, 6  # answer, key, value, where: max characters; items: max count
SO_MAX_ATTEMPTS = 2  # one retry after a format failure
SUB_MAX_TOKENS = 1024  # B1''s sub-call max_tokens (unchanged)


def so_regex(a=SO_A, k=SO_K, v=SO_V, w=SO_W, n=SO_N):
    """The record as a regex (compact JSON, fixed key order; strings of printable ASCII without '"' and '\\')."""
    def s(m):
        return '"[ !#-\\[\\]-~]{0,%d}"' % m
    item = '\\{"key":' + s(k) + ',"value":' + s(v) + ',"where":' + s(w) + '\\}'
    return '\\{"answer":' + s(a) + ',"relevant":(true|false),"items":\\[(' + item + '(,' + item + '){0,%d})?\\]\\}' % (n - 1)


def so_max_chars(a=SO_A, k=SO_K, v=SO_V, w=SO_W, n=SO_N):
    """Longest string the regex accepts (each character is ASCII, so it bounds the number of tokens)."""
    item = len('{"key":""') + k + len(',"value":""') + v + len(',"where":""') + w + len('}')
    return len('{"answer":""') + a + len(',"relevant":false') + len(',"items":[') + n * item + (n - 1) + len(']}')


SO_REGEX = so_regex()
SO_SCHEMA = {  # documentation of the record (the request uses SO_REGEX; tools/test_so.py G2 checks they agree)
    "type": "object", "additionalProperties": False, "required": ["answer", "relevant", "items"],
    "properties": {
        "answer": {"type": "string", "maxLength": SO_A, "description": "the answer to the request"},
        "relevant": {"type": "boolean", "description": "the text given contains information the request needs"},
        "items": {"type": "array", "maxItems": SO_N, "items": {
            "type": "object", "additionalProperties": False, "required": ["key", "value", "where"],
            "properties": {"key": {"type": "string", "maxLength": SO_K}, "value": {"type": "string", "maxLength": SO_V},
                           "where": {"type": "string", "maxLength": SO_W, "description": "position in the text given"}}}}}}
SO_SUFFIX = (
    "\n\n[Reply format, set by the harness] Reply with one JSON object and nothing else, in this form: "
    '{"answer":"...","relevant":true,"items":[{"key":"...","value":"...","where":"..."}]}. '
    f"answer: your answer to the request above, at most {SO_A} characters. "
    "relevant: true if the text above contains information that the request needs, else false. "
    f"items: at most {SO_N} details that the answer rests on, each with key (at most {SO_K} characters), value (at most "
    f"{SO_V}) and where (the position in the text above, for example a line number; at most {SO_W}). "
    "Use plain ASCII characters, without double quotes or backslashes inside the strings.")
SO_RETRY = "\n\n[Harness] The previous reply was not in the required format. Reply again, in the format above."
SO_ROOT_SENTENCE = (
    "The harness fixes the format of sub-LLM replies: llm_query and llm_query_batched return the sub-LLM's answer "
    f"(at most {SO_A} characters), then at most {SO_N} lines \"- key: value [where]\" with the details the answer rests "
    "on; each reply is also appended, as a dict with the keys answer, relevant and items, to the REPL list "
    "`sub_llm_records`.")
SO_INVALID = "Error: the sub-LLM reply was not in the required format."
SO_PROBES = ("What is 2 + 3?", "Write one short sentence about the weather.")  # S6: the second has no suffix

_SO_RE_LOCAL = re.compile(SO_REGEX)


def so_parse_local(reply):
    """Host copy of the runner's so_parse (tools/test_so.py P3 checks that both agree)."""
    if not isinstance(reply, str) or not _SO_RE_LOCAL.fullmatch(reply.strip()):
        return None
    try:
        d = json.loads(reply.strip())
    except ValueError:
        return None
    return {"answer": d["answer"], "relevant": d["relevant"],
            "items": [{"key": x["key"], "value": x["value"], "where": x["where"]} for x in d["items"]]}


def so_render_local(rec):
    """Host copy of the runner's so_render."""
    return "\n".join([rec["answer"]] + [f"- {x['key']}: {x['value']}" + (f" [{x['where']}]" if x["where"] else "")
                                        for x in rec["items"]])


SO_SRC = r'''
# Structured sub-call replies (docs/structured-output.md; tools/so_build.py, edit S1). Arm SO at depth 1 = B1' + a fixed
# reply format for every sub-call of the root. Task-agnostic: the texts, the record and the rules are the same for every
# benchmark; the harness reads only the reply string and the prompt it appends to.
SO_ON = True
SO_ARMS = ("SO",)
SO_A, SO_K, SO_V, SO_W, SO_N = __AKVWN__
SO_MAX_ATTEMPTS = __ATTEMPTS__
SO_REGEX = __REGEX__
SO_SUFFIX = __SUFFIX__
SO_RETRY = __RETRY__
SO_ROOT_SENTENCE = __SENTENCE__
SO_INVALID = __INVALID__
SO_PROBES = __PROBES__
SO_TEXTS_SHA256 = __TEXTS_SHA__
_SO_RE = re.compile(SO_REGEX)


def _so_texts_sha() -> str:
    import hashlib as _h
    return _h.sha256(json.dumps([SO_REGEX, SO_SUFFIX, SO_RETRY, SO_ROOT_SENTENCE, SO_INVALID, list(SO_PROBES)]).encode()).hexdigest()


def so_sub_sampling(sampling: dict, active: bool) -> dict:
    """Sub-call sampling args; arm SO adds guided_regex (vLLM guided decoding) to the request body. Copies, never mutates."""
    if not (active and SO_ON):
        return sampling
    out = dict(sampling)
    out["extra_body"] = {**(sampling.get("extra_body") or {}), "guided_regex": SO_REGEX}
    return out


def so_prompt(prompt, retry: bool = False):
    """The prompt with the format instruction (and the retry note) appended; str or chat messages, else unchanged."""
    add = SO_SUFFIX + (SO_RETRY if retry else "")
    if isinstance(prompt, str):
        return prompt + add, True
    if isinstance(prompt, list) and prompt and isinstance(prompt[-1], dict) and isinstance(prompt[-1].get("content"), str):
        return list(prompt[:-1]) + [{**prompt[-1], "content": prompt[-1]["content"] + add}], True
    return prompt, False


def so_parse(reply):
    """The record of a reply, or None if the reply is not exactly one record of the fixed form."""
    if not isinstance(reply, str) or not _SO_RE.fullmatch(reply.strip()):
        return None
    try:
        d = json.loads(reply.strip())
    except ValueError:
        return None
    return {"answer": d["answer"], "relevant": d["relevant"],
            "items": [{"key": x["key"], "value": x["value"], "where": x["where"]} for x in d["items"]]}


def so_render(rec: dict) -> str:
    """What the root receives: the answer, then one line per item."""
    return "\n".join([rec["answer"]] + [f"- {x['key']}: {x['value']}" + (f" [{x['where']}]" if x["where"] else "")
                                        for x in rec["items"]])


class StructuredSubcalls:
    """Per run: counts only (no prompt, reply or record text is stored in the row)."""

    def __init__(self, max_tokens: int):
        self.max_tokens = max_tokens
        self.c = Counter()
        self.items = Counter()
        self.max = Counter()
        self.records = None

    def _tokens(self, env, n0, outs):
        """Completions of this request (library records) and record-like replies that are not records (cut at
        max_tokens or over a limit: they start as a record but do not match it). The library gives every completion
        of a batched call the usage of the batch's last call (rlm/core/lm_handler.py), so usage_at_max_tokens is exact
        for single calls only."""
        for cc in env._pending_llm_calls[n0:]:
            us = getattr(getattr(cc, "usage_summary", None), "model_usage_summaries", None) or {}
            out = sum(getattr(u, "total_output_tokens", 0) or 0 for u in us.values())
            self.c["completions"] += 1
            self.c["usage_at_max_tokens"] += out >= self.max_tokens
            self.max["output_tokens"] = max(self.max["output_tokens"], out)
        for o in outs:
            self.c["cut_or_overlong"] += isinstance(o, str) and o.strip().startswith('{"answer":') and so_parse(o) is None

    def _finish(self, env, outs):
        """outs: final reply strings in order -> rendered replies (records appended to sub_llm_records)."""
        res = []
        for o in outs:
            rec = so_parse(o)
            if rec is None:
                if isinstance(o, str) and o.startswith("Error:"):
                    self.c["request_errors"] += 1
                    res.append(o)
                else:
                    self.c["invalid_final"] += 1
                    res.append(SO_INVALID)
                continue
            self.c["valid"] += 1
            self.items[len(rec["items"])] += 1
            self.c["relevant_true" if rec["relevant"] else "relevant_false"] += 1
            r = so_render(rec)
            self.max["reply_chars"] = max(self.max["reply_chars"], len(o.strip()))
            self.max["rendered_chars"] = max(self.max["rendered_chars"], len(r))
            if isinstance(self.records, list):
                self.records.append(rec)
            res.append(r)
        return res

    def call(self, env, prompts, send):
        """send(list of prompts) -> list of reply strings (the instrumented library call)."""
        self.c["calls"] += len(prompts)
        ps = []
        for p in prompts:
            q, ok = so_prompt(p)
            self.c["prompt_not_text"] += not ok
            ps.append(q)
        n0 = len(env._pending_llm_calls)
        outs = list(send(ps))
        self.c["requests"] += len(ps)
        self._tokens(env, n0, outs)
        bad = [i for i, o in enumerate(outs) if so_parse(o) is None and not (isinstance(o, str) and o.startswith("Error:"))]
        self.c["valid_first"] += len(outs) - len(bad) - sum(isinstance(o, str) and o.startswith("Error:") for o in outs)
        for attempt in range(2, SO_MAX_ATTEMPTS + 1):
            if not bad:
                break
            self.c["retried"] += len(bad)
            n0 = len(env._pending_llm_calls)
            again = list(send([so_prompt(prompts[i], retry=True)[0] for i in bad]))
            self.c["requests"] += len(bad)
            self._tokens(env, n0, again)
            for i, o in zip(bad, again):
                outs[i] = o
            bad = [i for i in bad if so_parse(outs[i]) is None and not (isinstance(outs[i], str) and outs[i].startswith("Error:"))]
        return self._finish(env, outs)

    def record(self) -> dict:
        c = self.c
        return {"active": True, "max_tokens": self.max_tokens, "texts_sha256": SO_TEXTS_SHA256,
                **{k: c[k] for k in ("calls", "requests", "completions", "cut_or_overlong", "usage_at_max_tokens",
                                     "valid_first", "retried", "valid",
                                     "invalid_final", "request_errors", "prompt_not_text", "relevant_true", "relevant_false")},
                "items_hist": {str(k): self.items[k] for k in sorted(self.items)},
                "max_output_tokens": self.max["output_tokens"], "max_reply_chars": self.max["reply_chars"],
                "max_rendered_chars": self.max["rendered_chars"]}


@contextmanager
def structured_subcalls(active: bool, max_tokens: int):
    """Runtime patches (no library file edited), arm SO only: LocalREPL._llm_query / _llm_query_batched (as instrumented
    by instrument_subcalls, entered earlier) route through StructuredSubcalls; LocalREPL.setup adds the REPL list
    sub_llm_records; build_rlm_system_prompt (bound in rlm.core.rlm) appends SO_ROOT_SENTENCE to the metadata message."""
    if not (active and SO_ON):
        yield None
        return
    if _so_texts_sha() != SO_TEXTS_SHA256:
        raise RuntimeError("structured sub-calls: texts sha256 differs; aborting")
    import rlm.core.rlm as core
    from rlm.environments.local_repl import LocalREPL
    s = StructuredSubcalls(max_tokens)
    o_single, o_batched, o_setup, o_build = LocalREPL._llm_query, LocalREPL._llm_query_batched, LocalREPL.setup, core.build_rlm_system_prompt

    def single(self, prompt, model=None):
        return s.call(self, [prompt], lambda ps: [o_single(self, ps[0], model)])[0]

    def batched(self, prompts, model=None):
        return s.call(self, list(prompts), lambda ps: o_batched(self, ps, model))

    def setup(self, *a, **k):
        r = o_setup(self, *a, **k)
        s.records = []
        self.locals["sub_llm_records"] = s.records
        return r

    def build(*a, **k):
        msgs = o_build(*a, **k)
        if len(msgs) < 2 or not isinstance(msgs[1].get("content"), str):
            raise RuntimeError("structured sub-calls: metadata message not found")
        msgs[1] = {**msgs[1], "content": msgs[1]["content"] + "\n\n" + SO_ROOT_SENTENCE}
        return msgs

    LocalREPL._llm_query, LocalREPL._llm_query_batched, LocalREPL.setup = single, batched, setup
    core.build_rlm_system_prompt = build
    try:
        yield s
    finally:
        LocalREPL._llm_query, LocalREPL._llm_query_batched, LocalREPL.setup = o_single, o_batched, o_setup
        core.build_rlm_system_prompt = o_build


def so_preflight(args, out: Path, wlog: Path) -> None:
    """Edit S6: before the first SO run, two guided requests with the sub-call settings: (1) a probe with the format
    instruction, (2) a probe without it. Both replies must be one record of the fixed form, ended by the model (finish
    reason "stop"), so the server enforces the format. Fatal otherwise (no run starts). Result: out/so_preflight.json."""
    if not (SO_ON and 1 in args.depths and any(a in SO_ARMS for a in LH_D1_ARMS)):
        return
    res = {"texts_sha256": _so_texts_sha(), "ok": False, "probes": []}
    try:
        for i, p in enumerate(SO_PROBES):
            body = {"model": args.model, "messages": [{"role": "user", "content": so_prompt(p)[0] if i == 0 else p}],
                    "temperature": 0.7, "top_p": 0.8, "max_tokens": args.sub_max_tokens, "seed": 1,
                    "top_k": 20, "chat_template_kwargs": {"enable_thinking": False}, "guided_regex": SO_REGEX}
            t = time.time()
            r = http_json(args.base_url.rstrip("/") + "/chat/completions", body, timeout=600)
            ch = (r.get("choices") or [{}])[0]
            txt = (ch.get("message") or {}).get("content")
            res["probes"].append({"valid": so_parse(txt) is not None, "finish": ch.get("finish_reason"),
                                  "chars": len(txt or ""), "secs": round(time.time() - t, 2),
                                  "completion_tokens": (r.get("usage") or {}).get("completion_tokens")})
        res["ok"] = res["texts_sha256"] == SO_TEXTS_SHA256 and all(x["valid"] and x["finish"] == "stop" for x in res["probes"])
    except Exception as e:
        res["error"] = f"{type(e).__name__}: {str(e)[:300]}"
    (out / "so_preflight.json").write_text(json.dumps(res, indent=2))
    log(f"SO preflight: ok={res['ok']} probes={[(x['valid'], x['finish']) for x in res['probes']]}", wlog)
    if not res["ok"]:
        raise RuntimeError("SO preflight failed: the reply format is not enforced; no run starts")

'''

S2_OLD = 'CG_ARMS = ("B2", "CF", "B1R")  # B1 re-run (tools/b1r_build.py, R1)\n'
S2_NEW = 'CG_ARMS = ("B2", "CF", "B1R", "SO")  # B1 re-run (tools/b1r_build.py, R1); arm SO (tools/so_build.py, S2)\n'
S3_OLD = '        sub_sampling_args={**common_sampling, "max_tokens": args.sub_max_tokens, **seed_args},\n'
S3_NEW = ('        sub_sampling_args=so_sub_sampling({**common_sampling, "max_tokens": args.sub_max_tokens, **seed_args},\n'
          '                                          depth == 1 and arm in SO_ARMS),  # structured sub-calls (S3)\n')
S4_OLD = '            coverage_gate(task["prompt"] if depth == 1 and arm in CG_ARMS else None, arm == "CF") as cg:  # H2; E5\n'
S4_NEW = ('            coverage_gate(task["prompt"] if depth == 1 and arm in CG_ARMS else None, arm == "CF") as cg, \\\n'
          '            structured_subcalls(depth == 1 and arm in SO_ARMS, args.sub_max_tokens) as so:  # H2; E5; S4\n')
S5_OLD = '        if cg is not None:  # coverage gate (E6)\n            row["coverage_gate"] = cg.record()\n'
S5_NEW = S5_OLD + '        if so is not None:  # structured sub-calls (S5)\n            row["structured"] = so.record()\n'
S6_OLD = '    configs = [(int(c.split(":")[0]), int(c.split(":")[1])) for c in args.configs.split(",") if c] \\\n'
S6_NEW = '    so_preflight(args, out, wlog)  # structured sub-calls (S6)\n' + S6_OLD
S7_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = cg_session_phases(CG_SESSION)\n"
S7_BLOCK = '''
# Structured sub-call replies (tools/so_build.py, edit S7). Replaces the session phases: the kernel's arms at depth 1 on
# its benchmark x seeds, task-major (per task and seed the arms back to back).
SO_SESSION = __SESSION__


def so_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    if session != __SESSION__:
        raise ValueError(f"unknown SO_SESSION {session!r}")
    return [__PHASE__], __CAP__, __ARMS__


M8B_SESSION = SO_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = so_session_phases(SO_SESSION)
'''
N1_ANCHOR = "assert all(TASK_GROUPS[i] in OOLONG_GROUP_SHARDS for i in TASK_GROUPS)\n"
N1_BLOCK = '''
# S-NIAH held-out benchmark (docs/structured-output.md; tools/so_build.py, edit N1): RULER niah_single_1 (commit
# __RULER__), noise haystack, max_seq_length 16,384, 50 samples, random_seed 42, Qwen3 tokenizer; regenerated here from
# its parameters and checked against the sha256 of every context and root prompt (fatal on any mismatch). Scored offline.
SNIAH_HAY = "The grass is green. The sky is blue. The sun is yellow. Here we go. There and back again."
SNIAH_PRE = ("A special magic number is hidden within the following text. Make sure to memorize it. I will quiz you about "
             "the number afterwards.")
SNIAH_SPEC = __SPEC__
TASK_SETS["sniah"] = []  # tasks come from load_sniah_tasks (edit N2)


def load_sniah_tasks() -> list[dict]:
    import hashlib as _h
    tasks = []
    for t in SNIAH_SPEC:
        lines = [SNIAH_HAY] * t["n_lines"]
        lines[t["line"]] = f"One of the special magic numbers for {t['k']} is: {t['v']}."
        ctx = "\\n".join(lines)
        rp = SNIAH_PRE + "\\n" + f"What is the special magic number for {t['k']} mentioned in the provided text?"
        if _h.sha256(ctx.encode()).hexdigest() != t["context_sha256"] or _h.sha256(rp.encode()).hexdigest() != t["root_prompt_sha256"]:
            raise RuntimeError(f"S-NIAH task {t['index']}: context or root prompt sha256 differs; aborting")
        tasks.append({"task_id": f"sniah_{t['index']:02d}", "kind": "sniah", "prompt": ctx, "root_prompt": rp,
                      "datapoint": {"answer": "", "answer_type": "NIAH"}, "gold": "", "answer_type": "NIAH", "task": "SNIAH",
                      "context_len_tokens": t["tokens"], "context_chars": len(ctx)})
    DATA_INFO.update({"dataset": "RULER niah_single_1 (regenerated)", "tasks": len(tasks), "sha256_matches": True})
    return tasks

'''
N2_OLD = '    if "oolong" in args.tasks:\n        ids = TASK_SETS[args.task_set]\n'
N2_NEW = ('    if args.task_set == "sniah":  # S-NIAH held-out (tools/so_build.py, edit N2)\n'
          '        tasks += load_sniah_tasks()\n'
          '        (out / "data_versions.json").write_text(json.dumps({**DATA_INFO, "models": MODELS}, indent=2))\n'
          '        log(f"data: S-NIAH tasks={len(tasks)} sha256_matches={DATA_INFO[\'sha256_matches\']}", wlog)\n'
          '    elif "oolong" in args.tasks:\n        ids = TASK_SETS[args.task_set]\n')

# ------------------------------------------------------------------ kernels
# name: (base, benchmark, arms, seeds, cap seconds)
KERNELS = {
    "so-pilot-s1": ("OO", "s1", ["SO"], (1,), 14400),
    "so-pilot-cq": ("CQ", "cq", ["SO"], (1,), 9000),
    "so-s1-a": ("OO", "s1", ["SO"], (1, 2), 21600),
    "so-s1-b": ("OO", "s1", ["SO"], (3, 4), 21600),
    "so-cq-a": ("CQ", "cq", ["B1R", "SO"], (1, 2), 14400),
    "so-cq-b": ("CQ", "cq", ["B1R", "SO"], (3, 4), 14400),
    "so-sniah": ("OO", "sniah", ["B1R", "SO"], (1,), 21600),
}
EXPECTED = {  # registered values (docs/structured-output.md; outputs/so_test.txt K1); a build with another sha256 is refused
    "so-pilot-s1": "f6a430d5f0d05f423766c113856bc9f9bf9b34de0c78c25882e3fb9df81148c6",
    "so-pilot-cq": "26551ef25fb820ea78fc0e7e6ebbddda5db97592fe563ded8f7e65f7ade08a35",
    "so-s1-a": "f1e288030517850fcf7314c103a399cbb8b84b4b1d10ee9227b3860d46b7848c",
    "so-s1-b": "0c4ce15542e7d589de061ccee54252f819e902ed8bca14a0ecf83c49f80486e8",
    "so-cq-a": "bd2844c9c4748d3495b22d6f85a649004929f1b117317a6ab147e6b47eb4d53a",
    "so-cq-b": "c17ae41b61980de38850ed2b3bd85ae44cf7bb34527f69a98d9c3e39f964bde7",
    "so-sniah": "d6523d26a603b193a54eb07fa9ce265844e127abb7c5c14a24cae786229a8b85",
}


def base_text(base):
    if sha(open(os.path.join(HERE, "b1r_build.py"), "rb").read()) != B1R_BUILD_SHA or \
            sha(open(os.path.join(HERE, "cg_build.py"), "rb").read()) != CG_BUILD_SHA:
        raise Fail(4, "tools/b1r_build.py or tools/cg_build.py differs from the pinned version")
    if base == "OO":
        t = bb.build("b1r-s12")
        if sha(t) != OO_SHA:
            raise Fail(4, "the b1r-s12 runner differs from its registered sha256")
        return t
    t = cb.build("cg-b2-codeqa")
    if sha(t) != CQ_B2_SHA:
        raise Fail(4, "the cg-b2-codeqa runner differs from its registered sha256")
    t = edit(t, bb.R1_OLD, bb.R1_NEW)
    t = edit(t, bb.R2_OLD, bb.R2_NEW)
    return edit(t, bb.R3_OLD, bb.R3_NEW)


def texts_sha():
    return sha(json.dumps([SO_REGEX, SO_SUFFIX, SO_RETRY, SO_ROOT_SENTENCE, SO_INVALID, list(SO_PROBES)]))


def so_src(on=True):
    src = (SO_SRC.replace("__AKVWN__", repr((SO_A, SO_K, SO_V, SO_W, SO_N))).replace("__ATTEMPTS__", str(SO_MAX_ATTEMPTS))
           .replace("__REGEX__", json.dumps(SO_REGEX)).replace("__SUFFIX__", json.dumps(SO_SUFFIX))
           .replace("__RETRY__", json.dumps(SO_RETRY)).replace("__SENTENCE__", json.dumps(SO_ROOT_SENTENCE))
           .replace("__INVALID__", json.dumps(SO_INVALID)).replace("__PROBES__", repr(SO_PROBES))
           .replace("__TEXTS_SHA__", json.dumps(texts_sha())))
    return src if on else src.replace("SO_ON = True\n", "SO_ON = False\n", 1)


def run_ids(kernel, ids):
    _, bench, arms, seeds, _ = KERNELS[kernel]
    pre = {"s1": "oolong_", "cq": "codeqa_", "sniah": "sniah_"}[bench]
    return [f"{pre}{t}_d1_L20000_s{s}_{a}" for t in ids for s in seeds for a in arms]


def phase(kernel):
    _, bench, arms, seeds, _ = KERNELS[kernel]
    ids = {"s1": 'TASK_SETS["h40"]', "cq": "[t['id'] for t in CODEQA_TASKS]",
           "sniah": "[f\"{t['index']:02d}\" for t in SNIAH_SPEC]"}[bench]
    pre = {"s1": "oolong_", "cq": "codeqa_", "sniah": "sniah_"}[bench]
    only = f'[f"{pre}{{t}}_d1_L20000_s{{s}}_{{a}}" for t in {ids} for s in {seeds!r} for a in {arms!r}]'
    return ('{"out": "so", "configs": ' + json.dumps(",".join(f"20000:{s}" for s in seeds)) + ', "depths": "1", "arms": "L", '
            '"task_set": ' + json.dumps({"s1": "h40", "cq": "codeqa", "sniah": "sniah"}[bench]) + ', "no_score": '
            + ("False" if bench == "s1" else "True") + ', "only": ' + only + ', "reserve_s": 0}')


def sniah_spec(path):
    """Kernel spec of the 50 S-NIAH tasks: committed sha256 (tools/sniah_tasks.json) + the raw generation parameters
    (key, value, needle line; outside the repository)."""
    meta = json.load(open(SNIAH_JSON))
    raw = {x["index"]: x for x in json.load(open(path))}
    spec = []
    for t in meta["tasks"]:
        x = raw.get(t["index"])
        if x is None or x["context_sha256"] != t["context_sha256"] or x["n_lines"] != t["n_lines"]:
            raise Fail(4, f"S-NIAH spec differs from tools/sniah_tasks.json for task {t['index']}")
        spec.append({"index": t["index"], "n_lines": t["n_lines"], "line": x["needle_line"], "k": x["key"], "v": x["value"],
                     "context_sha256": t["context_sha256"], "root_prompt_sha256": t["root_prompt_sha256"], "tokens": t["tokens"]})
    return spec, meta


def build(kernel, on=True, sniah_path=None):
    base, bench, arms, seeds, cap = KERNELS[kernel]
    t = base_text(base)
    t = edit(t, cb.G1_ANCHOR, so_src(on) + "\n" + cb.G1_ANCHOR)
    t = edit(t, S2_OLD, S2_NEW)
    t = edit(t, S3_OLD, S3_NEW)
    t = edit(t, S4_OLD, S4_NEW)
    t = edit(t, S5_OLD, S5_NEW)
    t = edit(t, S6_OLD, S6_NEW)
    if bench == "sniah":
        spec, meta = sniah_spec(sniah_path or SNIAH_SPEC_DEFAULT)
        t = edit(t, N1_ANCHOR, N1_ANCHOR + N1_BLOCK.replace("__RULER__", meta["ruler_commit"][:12]).replace("__SPEC__", json.dumps(spec)))
        t = edit(t, N2_OLD, N2_NEW)
    t = edit(t, S7_ANCHOR, S7_ANCHOR + S7_BLOCK.replace("__SESSION__", json.dumps(kernel)).replace("__PHASE__", phase(kernel))
             .replace("__CAP__", str(cap)).replace("__ARMS__", json.dumps(arms)))
    compile(t, "run_rlm.py", "exec")
    if len(t.encode()) >= MAX_BYTES:
        raise Fail(5, f"built runner has {len(t.encode())} bytes (limit {MAX_BYTES})")
    return t


def check_module(m, kernel):
    _, bench, arms, seeds, cap = KERNELS[kernel]
    if (m.KAGGLE_BUDGET_S, m.LH_D1_ARMS, m.SO_SESSION, m.CG_ARMS, m.SO_ARMS, m.CG_B2_PROMPT_ARMS, m.B1R_LIBRARY_PROMPT) != \
            (cap, arms, kernel, ("B2", "CF", "B1R", "SO"), ("SO",), ("B2", "CF"), True):
        raise Fail(5, "session constants differ")
    if (m.SO_A, m.SO_K, m.SO_V, m.SO_W, m.SO_N, m.SO_MAX_ATTEMPTS, m.SO_REGEX, m.SO_SUFFIX, m.SO_RETRY, m.SO_ROOT_SENTENCE,
            m.SO_INVALID, tuple(m.SO_PROBES), m.SO_TEXTS_SHA256) != \
            (SO_A, SO_K, SO_V, SO_W, SO_N, SO_MAX_ATTEMPTS, SO_REGEX, SO_SUFFIX, SO_RETRY, SO_ROOT_SENTENCE, SO_INVALID, SO_PROBES,
             texts_sha()) or m._so_texts_sha() != texts_sha():
        raise Fail(5, "SO constants differ")
    ids = {"s1": lambda: m.TASK_SETS["h40"], "cq": lambda: [x["id"] for x in m.CODEQA_TASKS],
           "sniah": lambda: [f"{x['index']:02d}" for x in m.SNIAH_SPEC]}[bench]()
    want = run_ids(kernel, ids)
    n = {"s1": 40, "cq": 19, "sniah": 50}[bench] * len(seeds) * len(arms)
    ph = m.PHASES
    if len(ph) != 1 or ph[0]["only"] != want or len(want) != n or len(set(want)) != n or ph[0]["depths"] != "1" \
            or ph[0]["no_score"] != (bench != "s1") or ph[0]["configs"] != ",".join(f"20000:{s}" for s in seeds) \
            or ph[0]["task_set"] != {"s1": "h40", "cq": "codeqa", "sniah": "sniah"}[bench]:
        raise Fail(5, "phase differs")
    if m.MODELS != [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554")]:
        raise Fail(5, "model differs")
    if m.R9_ON or m.CLIENT_TIMEOUT_S != 600.0 or m.MAX_MODEL_LEN != 32768 or not m.TASK_GUARD_ON or \
            (m.GUARD_CALL_GRACE_S, m.GUARD_POKE_S, m.GUARD_HARD_GRACE_S, m.GUARD_SUBCALL_CAP) != (5.0, 0.005, 20.0, 2000):
        raise Fail(5, "d1 or guard settings differ")
    if "xgrammar==0.1.18" not in m.VLLM_LOCK or "vllm==0.8.5.post1" not in m.VLLM_LOCK:
        raise Fail(5, "vLLM environment differs (xgrammar 0.1.18 / vLLM 0.8.5.post1 expected)")
    return want


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel", choices=sorted(KERNELS), required=True)
    ap.add_argument("--sniah-spec", default=None, help="raw S-NIAH spec (S-NIAH kernel; outside the repository)")
    ap.add_argument("--expect-sha", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    try:
        t = build(a.kernel, sniah_path=a.sniah_spec)
        h = sha(t)
        hgb = cb.load("hg_build", os.path.join(HERE, "hg_build.py"))
        with tempfile.TemporaryDirectory() as tmp:
            want = check_module(hgb.load_text(t, tmp, f"so_runner_{a.kernel.replace('-', '_')}"), a.kernel)
        exp = a.expect_sha or EXPECTED.get(a.kernel)
        if exp and h != exp:
            raise Fail(4, f"built sha256 {h} != expected {exp}")
        cap = KERNELS[a.kernel][4]
        meta = dict(BASE_META, id=f"bnnguynhu/rlm-{a.kernel}", title=f"RLM {a.kernel}")
        print(f"kernel {a.kernel}: run_rlm.py sha256 {h}, {len(t.encode())} bytes, runs {len(want)}, cap {cap} s")
        if a.out:
            cb.write(a.out, {"run_rlm.py": t, "kernel-metadata.json": json.dumps(meta, indent=2) + "\n"})
            print(f"written; push (needs approval): ~/.local/bin/kaggle kernels push -p {a.out} "
                  f"--accelerator NvidiaTeslaT4 --timeout {cap}")
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
