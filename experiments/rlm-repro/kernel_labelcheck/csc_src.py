#!/usr/bin/env python
"""Checker strength and confidence kernel (2026-11-23; family "checker strength and confidence").
Offline: no root, no RLM library. Based on kernel_labelcheck/labelcheck_src.py as fixed by Amendment 2 of the label-check
pilot (sha256 94f40629...): the stop of a server with its whole process tree, the GPU-memory check before every start
and after every stop, and the infrastructure-error rule are kept unchanged.

Single self-contained file (Kaggle uploads only code_file), built by tools/csc_build.py from this template:
  __HELPERS__   functions and the vLLM lock copied verbatim from kernel/run_rlm.py of a pinned commit (log, Timings,
                run, http_json, start_vllm, think_tag_count, sanity_check, stop, VLLM_LOCK);
  __PARSE__     labels_in and parse_label copied verbatim from tools/strategy_analysis.py (pinned), for the F probe;
  __SPEC_B64__  the request list (tools/csc_prepare.py --spec), zlib-compressed, base64. It holds dataset text and the
                label names: the built file is git-ignored and exists only on disk, in the archive and on Kaggle
                (private kernel), like the label-check kernel.
One session, two phases:
  1. K (Qwen3-4B-Instruct-2507, scoring only, no text generated for use): per unit, each of the 6 labels is scored as
     the WHOLE assistant reply to the designated prompt (see "K scoring"). Before the units, a scoring sanity check on
     the runner's sanity prompt (no dataset text): the reply "42" must score above "41" (result in env.json
     "k_sanity"; if it fails, no K or KP request is sent). Then KP (K-prefix, descriptive): per unit with a cut, each
     label is scored as the continuation of the designated sample's own reply cut before its label (see "KP scoring").
     The 4B phase (install included) ends at most PHASE_END_S["4b"] s after the session start.
  2. F (the strong checker): the primary model, or a registered fallback. A fallback is tried when the primary cannot
     be downloaded, started or sanity-checked (as check D of the pilot), or when it fails the F PROBE: the first
     PROBE_N F requests (fixed in the spec) are sent first; if fewer than PROBE_MIN of their replies are parsable by
     parse_label, the probe replies are moved to labelcheck/f_probe_rejected_<served>.jsonl (not analysed), the server
     is stopped (whole tree, GPU memory checked) and the next model is tried from the start. The last registered model
     is kept whatever its probe rate (its parse gate is then decided by the analysis). Before the probe, every
     designated prompt is tokenized with the served chat template; the phase stops with an error if the longest
     prompt + max_tokens exceeds the model's --max-model-len.
K scoring: messages U = [{"role": "user", "content": designated prompt}]. P = /tokenize(U, add_generation_prompt=True);
for each label L (lower case, exactly as listed in the designated prompts), T_L = /tokenize(U + [{"role": "assistant",
"content": L}], add_generation_prompt=False). P must be a proper prefix of every T_L (else the unit's row records an
error). Six /v1/completions requests per unit, one token list T_L each (temperature 0, max_tokens 1, prompt_logprobs 1;
the one generated token is ignored), with at most K_CONCURRENCY units in flight: vLLM (V0 engine on T4) computes a
full-vocabulary float32 log-softmax for every prompt position of such a request (about 73 MB for 120 tokens and a
151,936-token vocabulary), and its start-up memory profile does not include it; score(L) = the sum of the log-probabilities of the tokens T_L[len(P):], i.e.
of the label's tokens, the end-of-turn token and whatever the template appends after it: log P(the whole reply is
exactly L). No length normalization (the 6 scores are log-probabilities of 6 complete replies). The kernel stores the
6 raw scores in the spec's label order and the token counts; the analysis normalizes them over the 6 labels.
KP scoring: as K scoring, with the assistant message open (continue_final_message): P' = /tokenize(U + [assistant:
prefix], continue_final_message=True) (for an empty prefix: P of K scoring); T'_L = /tokenize(U + [assistant: prefix +
ws + L'], continue_final_message=True), where L' = L with its first letter upper case when the spec's "cap" is true.
score(L) = the sum of the log-probabilities of T'_L[len(P'):] (the white space and the label's tokens; no end-of-turn
token, because the reply goes on). P' must be a proper prefix of every T'_L (else the row records an error).
Results: OUT/labelcheck/k_scores.jsonl (K and KP rows: key, arm, unit, served, scores, n_prompt_tokens,
n_label_tokens, error, attempts),
OUT/labelcheck/replies.jsonl (F rows as in the pilot: key, model, arm, unit, rep, seed, served, reply, finish_reason,
completion_tokens, error, attempts), OUT/timings.json, OUT/env.json (gpu checks, stops, K sanity, F probe(s), selected
F model, prompt-token maximum), OUT/freeze_vllm-env.txt, OUT/vllm_<model>.log. Model output: git-ignored after the
download.
"""
import base64, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.request, zlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ALLOW = ["*.json", "*.safetensors", "*.txt", "*.model", "tokenizer*"]
ALLOW_F1 = ["config.json", "generation_config.json", "model.safetensors.index.json", "special_tokens_map.json",
            "tokenizer.json", "tokenizer_config.json", "model-*.safetensors"]  # HF format only (no params.json)
MODELS = {  # key: list of (repo, served name, revision, max_model_len, allow_patterns); later entries are fallbacks
    "4b": [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554",
            32768, ALLOW)],
    "f": [("Qwen/Qwen2.5-32B-Instruct-AWQ", "qwen2.5-32b-instruct-awq", "5c7cb76a268fc6cfbb9c4777eb24ba6e27f9ee6c",
           4096, ALLOW),
          ("stelterlab/Mistral-Small-24B-Instruct-2501-AWQ", "mistral-small-24b-instruct-2501-awq",
           "cbda099649a0188dd888d44f0e4964d8d982dc9a", 4096, ALLOW_F1)],
}
SESSIONS = {"1": ["4b", "f"]}
BUDGET_S = {"1": 28800}  # must match --timeout of the push (8 h)
PHASE_END_S = {"4b": 4800}  # the 4B phase (install included) ends at most 4,800 s after the session start
F_KEPT_S = 22000  # time kept for F after the 4B phase (checked below)
LC_SESSION = "1"
MAX_MODEL_LEN = 32768  # default of the copied start_vllm; each model passes its own value
PORT = 8000
VLLM_LOG_REQUESTS = False
THINK_TAGS = ("<think>", "</think>")
THINK_CONTROL = False  # copied sanity_check reads it; off for every model of this session
SAVE_S = 300
assert BUDGET_S["1"] - SAVE_S - PHASE_END_S["4b"] >= F_KEPT_S
CONCURRENCY = 16
K_CONCURRENCY = 2  # K and KP: at most 2 units in flight, one token list per request (see "K scoring")
CLIENT_TIMEOUT_S = 600
GPU_FREE_MIB = 1024  # a GPU counts as free when nvidia-smi reports at most this much memory used
GPU_WAIT_S = 180  # longest wait (s) for the GPU memory to be released after a stop
GPU_POLL_S = 5  # polling step (s) of that wait
STOP_GRACE_S = 30  # SIGTERM, then SIGKILL for processes still alive after this many seconds
PROBE_MIN = 0.80  # F probe: share of parsable replies needed to keep a model (the parse gate of the pilot's D)
K_SANITY = ("What is 17 + 25? Reply with only the number.", ["42", "41"])  # the runner's sanity prompt
OUT = Path(os.environ.get("RLM_OUT", "/kaggle/working"))
TMP = Path(os.environ.get("RLM_TMP", "/kaggle/temp" if Path("/kaggle").exists()
                          else os.path.join(tempfile.gettempdir(), "rlm-csc-tmp")))
SPEC_B64 = "__SPEC_B64__"

# ---- helpers copied from kernel/run_rlm.py (pinned commit; see tools/csc_build.py)
__HELPERS__
# ---- end of copied helpers

# ---- parse helpers copied from tools/strategy_analysis.py (pinned; see tools/csc_build.py)
__PARSE__
# ---- end of copied parse helpers


class InfraError(RuntimeError):
    """GPU memory not released (or not free before a start): no further model is started in this session."""


def gpu_memory_used() -> list[int]:
    """MiB used per GPU (nvidia-smi); an empty list if nvidia-smi gives nothing."""
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout
    return [int(x) for x in out.split() if x.strip().isdigit()]


def process_tree(pid: int) -> list[int]:
    """pid and all its descendants, read from /proc (parent links)."""
    children = {}
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            stat = open(f"/proc/{d}/stat").read()
            ppid = int(stat.rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        children.setdefault(ppid, []).append(int(d))
    out, todo = [], [pid]
    while todo:
        p = todo.pop()
        out.append(p)
        todo += children.get(p, [])
    return out


def alive(pid: int) -> bool:
    try:
        st = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[0]
        return st != "Z"
    except OSError:
        return False


def wait_gpu_free(what: str, env: dict) -> list[int]:
    """Wait until every GPU uses at most GPU_FREE_MIB; log the reading; InfraError after GPU_WAIT_S."""
    t0 = time.time()
    while True:
        used = gpu_memory_used()
        if used and max(used) <= GPU_FREE_MIB:
            env.setdefault("gpu_checks", []).append({"when": what, "used_mib": used, "waited_s": round(time.time() - t0, 1)})
            log(f"GPU memory {what}: {used} MiB used (free)")
            return used
        if time.time() - t0 >= GPU_WAIT_S:
            env.setdefault("gpu_checks", []).append({"when": what, "used_mib": used, "waited_s": round(time.time() - t0, 1),
                                                     "error": "not released"})
            raise InfraError(f"GPU memory not released {what}: {used} MiB used after {GPU_WAIT_S} s "
                             f"(threshold {GPU_FREE_MIB} MiB per GPU)")
        time.sleep(GPU_POLL_S)


def stop_server(proc, env: dict, what: str) -> None:
    """Stop the server with its whole process tree (workers included), then wait for the GPU memory."""
    if proc is not None:
        tree = process_tree(proc.pid)  # read before any signal, so no worker is lost to re-parenting
        for p in tree:
            try:
                os.kill(p, signal.SIGTERM)
            except OSError:
                pass
        t0 = time.time()
        while any(alive(p) for p in tree) and time.time() - t0 < STOP_GRACE_S:
            time.sleep(0.5)
        for p in tree:
            if alive(p):
                try:
                    os.kill(p, signal.SIGKILL)
                except OSError:
                    pass
        try:
            proc.wait(timeout=10)
        except Exception:
            pass
        env.setdefault("stops", []).append({"what": what, "processes": len(tree),
                                            "alive_after": sum(alive(p) for p in tree)})
    wait_gpu_free(f"after stopping {what}", env)


def load_spec() -> dict:
    return json.loads(zlib.decompress(base64.b64decode(SPEC_B64)))


# ---- K scoring
def tokenize_chat(base: str, served: str, messages: list, add_generation_prompt: bool) -> list[int]:
    r = http_json(f"{base}/tokenize", {"model": served, "messages": messages,
                                       "add_generation_prompt": add_generation_prompt}, timeout=CLIENT_TIMEOUT_S)
    return list(r["tokens"])


def tokenize_open(base: str, served: str, messages: list) -> list[int]:
    """Token ids with the final (assistant) message left open (continue_final_message)."""
    r = http_json(f"{base}/tokenize", {"model": served, "messages": messages, "add_generation_prompt": False,
                                       "continue_final_message": True}, timeout=CLIENT_TIMEOUT_S)
    return list(r["tokens"])


def kp_token_lists(base: str, served: str, req: dict, labels: list) -> tuple:
    """(len(P'), [T'_L for each label]) of KP scoring; ValueError if P' is not a proper prefix of some T'_L."""
    user = [{"role": "user", "content": req["prompt"]}]
    if req["prefix"]:
        p = tokenize_open(base, served, user + [{"role": "assistant", "content": req["prefix"]}])
    else:
        p = tokenize_chat(base, served, user, True)
    fulls = []
    for lab in labels:
        lab2 = lab[:1].upper() + lab[1:] if req["cap"] else lab
        t = tokenize_open(base, served, user + [{"role": "assistant", "content": req["prefix"] + req["ws"] + lab2}])
        if len(t) <= len(p) or t[:len(p)] != p:
            raise ValueError("the prefix tokens are not a proper prefix of prefix + label")
        fulls.append(t)
    return len(p), fulls


def label_token_lists(base: str, served: str, prompt: str, labels: list) -> tuple:
    """(len(P), [T_L for each label]); ValueError if P is not a proper prefix of some T_L."""
    user = [{"role": "user", "content": prompt}]
    p = tokenize_chat(base, served, user, True)
    fulls = []
    for lab in labels:
        t = tokenize_chat(base, served, user + [{"role": "assistant", "content": lab}], False)
        if len(t) <= len(p) or t[:len(p)] != p:
            raise ValueError("the prompt tokens are not a proper prefix of prompt + label")
        fulls.append(t)
    return len(p), fulls


def score_token_lists(base: str, served: str, n_prompt: int, fulls: list) -> list[float]:
    """Sum of the prompt log-probabilities of positions n_prompt.. of each token list (one batched request)."""
    body = {"model": served, "prompt": fulls, "max_tokens": 1, "temperature": 0, "prompt_logprobs": 1, "seed": 0}
    resp = http_json(f"{base}/v1/completions", body, timeout=CLIENT_TIMEOUT_S)
    choices = sorted(resp["choices"], key=lambda c: c["index"])
    if len(choices) != len(fulls):
        raise ValueError("one choice per label expected")
    out = []
    for c, ids in zip(choices, fulls):
        pl = c.get("prompt_logprobs")
        if not isinstance(pl, list) or len(pl) != len(ids):
            raise ValueError("prompt_logprobs missing or of the wrong length")
        s = 0.0
        for pos in range(n_prompt, len(ids)):
            d = pl[pos] or {}
            e = d.get(str(ids[pos]), d.get(ids[pos]))
            if e is None:
                raise ValueError("log-probability of a scored token missing")
            s += float(e["logprob"])
        out.append(s)
    return out


def k_row(served: str, req: dict, labels: list, base: str) -> dict:
    row = {"key": req["key"], "arm": req["arm"], "unit": req["unit"], "served": served}
    for attempt in (1, 2):  # one retry on an error
        try:
            if req["arm"] == "KP":
                n, fulls = kp_token_lists(base, served, req, labels)
            else:
                n, fulls = label_token_lists(base, served, req["prompt"], labels)
            row.update(scores=[score_token_lists(base, served, n, [t])[0] for t in fulls], n_prompt_tokens=n,
                       n_label_tokens=[len(t) - n for t in fulls], error=None, attempts=attempt)
            return row
        except Exception as e:  # recorded; the analysis counts the unit as missing
            row.update(scores=None, error=f"{type(e).__name__}: {e}"[:300], attempts=attempt)
    return row


def k_sanity(served: str, base: str) -> dict:
    q, cands = K_SANITY
    n, fulls = label_token_lists(base, served, q, cands)
    s = [score_token_lists(base, served, n, [t])[0] for t in fulls]
    out = {"scores": s, "n_prompt_tokens": n}
    if not s[0] > s[1]:
        raise RuntimeError(f"K scoring sanity check failed: {s}")
    return out


# ---- requests
def send(served: str, req: dict, sampling: dict, base: str) -> dict:
    body = {"model": served, "messages": [{"role": "user", "content": req["prompt"]}], "seed": req["seed"], **sampling}
    row = {k: req[k] for k in ("key", "model", "arm", "unit", "rep", "seed")}
    row["served"] = served
    for attempt in (1, 2):  # one retry on a transport error, same seed
        try:
            resp = http_json(f"{base}/v1/chat/completions", body, timeout=CLIENT_TIMEOUT_S)
            ch = resp["choices"][0]
            row.update(reply=ch["message"]["content"], finish_reason=ch.get("finish_reason"),
                       completion_tokens=(resp.get("usage") or {}).get("completion_tokens"), error=None,
                       attempts=attempt)
            return row
        except Exception as e:  # recorded; the analysis counts the request as missing
            row.update(reply=None, error=f"{type(e).__name__}: {e}"[:300], attempts=attempt)
    return row


def run_requests(served: str, reqs: list[dict], sampling: dict, out_path: Path, deadline: float,
                 base: str = f"http://127.0.0.1:{PORT}", labels: list | None = None, workers: int = 0) -> dict:
    """F rows (send) or, with labels, K rows (k_row); appended to out_path as they finish."""
    lock, done = threading.Lock(), {"sent": 0, "skipped_deadline": 0, "errors": 0}

    def one(req):
        if time.time() > deadline:
            with lock:
                done["skipped_deadline"] += 1
            return
        row = k_row(served, req, labels, base) if labels is not None else send(served, req, sampling, base)
        with lock:
            done["sent"] += 1
            done["errors"] += row["error"] is not None
            with open(out_path, "a") as f:
                f.write(json.dumps(row) + "\n")

    with ThreadPoolExecutor(workers or CONCURRENCY) as ex:
        list(ex.map(one, reqs))
    return done


def probe_rate(path: Path, labels: list) -> dict:
    rows = [json.loads(l) for l in open(path)] if path.exists() else []
    ok = [r for r in rows if r.get("error") is None]
    parsable = sum(parse_label((r.get("reply") or "").lower(), labels) is not None for r in ok)
    rate = parsable / len(rows) if rows else 0.0
    return {"rows": len(rows), "answered": len(ok), "parsable": parsable, "rate": round(rate, 4),
            "passed": int(bool(rows) and rate >= PROBE_MIN)}


def max_prompt_tokens(base: str, served: str, prompts: list) -> int:
    return max(len(tokenize_chat(base, served, [{"role": "user", "content": p}], True)) for p in prompts)


# ---- serving
def serve(mk: str, venv: Path, tp: int, tm, env: dict, start: int = 0):
    """Download, start and sanity-check the model of key mk, trying its registered entries from index start in order.
    Returns (process, served name, index) or (None, None, None)."""
    global THINK_CONTROL
    for i, (repo, served, revision, max_len, allow) in enumerate(MODELS[mk]):
        if i < start:
            continue
        proc = None
        wait_gpu_free(f"before starting {served}", env)  # InfraError propagates: no start
        try:
            with tm.stage(f"download:{served}") as row:
                row["revision"] = revision
                mdir = TMP / "models" / served
                run([str(venv / "bin/python"), "-c",
                     "import sys, json; from huggingface_hub import snapshot_download; "
                     "snapshot_download(sys.argv[1], local_dir=sys.argv[2], revision=sys.argv[3], "
                     "allow_patterns=json.loads(sys.argv[4]))",
                     repo, str(mdir), revision, json.dumps(allow)])
            with tm.stage(f"vllm_start:{served}"):
                proc = start_vllm(venv / "bin/python", mdir, served, tp, OUT / f"vllm_{served}.log",
                                  max_model_len=max_len)
            with tm.stage(f"sanity:{served}") as row:
                THINK_CONTROL = False
                row.update(sanity_check(served))
            env.setdefault("served", {})[mk] = served
            return proc, served, i
        except Exception as e:
            env.setdefault("model_errors", []).append(f"{mk} {served}: {type(e).__name__}: {e}"[:500])
            log(f"model {served} failed: {e}")
            shutil.rmtree(TMP / "models" / served, ignore_errors=True)
            stop_server(proc, env, served)  # InfraError propagates: no fallback start
    return None, None, None


def phase_k(spec: dict, reqs: list, venv: Path, tp: int, tm, env: dict, deadline: float, held: dict) -> None:
    """held["proc"], held["served"]: the running server, stopped by the caller (also after an exception)."""
    proc, served, _ = serve("4b", venv, tp, tm, env)
    held.update(proc=proc, served=served)
    if served is None:
        env["phases"]["4b"] = {"error": "the 4B could not be served", "listed": len(reqs)}
        return
    base = f"http://127.0.0.1:{PORT}"
    try:
        with tm.stage("k_sanity") as row:
            row.update(k_sanity(served, base))
        env["k_sanity"] = {**row, "passed": 1}
    except Exception as e:
        env["k_sanity"] = {"passed": 0, "error": f"{type(e).__name__}: {e}"[:300]}
        raise
    env["phases"]["4b"] = {}
    for arm in ("K", "KP"):  # K first: KP is descriptive
        sub = [x for x in reqs if x["arm"] == arm]
        with tm.stage(f"{arm.lower()}_scores:{served}") as row:
            row.update(run_requests(served, sub, {}, OUT / "labelcheck" / "k_scores.jsonl", deadline, base,
                                    labels=spec["labels"], workers=K_CONCURRENCY))
            row["listed"] = len(sub)
            env["phases"]["4b"][arm] = row


def phase_f(spec: dict, reqs: list, venv: Path, tp: int, tm, env: dict, deadline: float, held: dict) -> None:
    """held["proc"], held["served"]: the running server, stopped by the caller (also after an exception)."""
    base = f"http://127.0.0.1:{PORT}"
    probe_set = set(spec["probe_keys"])
    probe = [x for x in reqs if x["key"] in probe_set]
    rest = [x for x in reqs if x["key"] not in probe_set]
    replies = OUT / "labelcheck" / "replies.jsonl"
    start = 0
    while True:
        proc, served, i = serve("f", venv, tp, tm, env, start)
        held.update(proc=proc, served=served)
        if served is None:
            env["phases"]["f"] = {"error": "no registered model could be served", "listed": len(reqs)}
            return
        max_len = MODELS["f"][i][3]
        with tm.stage(f"prompt_tokens:{served}") as row:
            row["max_prompt_tokens"] = max_prompt_tokens(base, served, sorted({x["prompt"] for x in reqs}))
            env.setdefault("f_max_prompt_tokens", {})[served] = row["max_prompt_tokens"]
        if row["max_prompt_tokens"] + spec["sampling_f"]["max_tokens"] > max_len:
            env["phases"]["f"] = {"error": f"longest prompt {row['max_prompt_tokens']} tokens + max_tokens exceeds "
                                           f"{max_len}", "listed": len(reqs)}
            return
        ppath = OUT / "labelcheck" / f"f_probe_{served}.jsonl"
        with tm.stage(f"f_probe:{served}") as row:
            row.update(run_requests(served, probe, spec["sampling_f"], ppath, deadline, base))
            row.update(probe_rate(ppath, spec["labels"]))
            env.setdefault("f_probe", []).append({"served": served, **{k: row[k] for k in
                                                  ("rows", "answered", "parsable", "rate", "passed")}})
        last = i == len(MODELS["f"]) - 1
        if row["passed"] or last:
            with open(replies, "a") as f:
                f.write(ppath.read_text())
            ppath.unlink()
            env["f_selected"] = served
            with tm.stage(f"requests:{served}") as row:
                row.update(run_requests(served, rest, spec["sampling_f"], replies, deadline, base))
                row["listed"] = len(reqs)
                env["phases"]["f"] = row
            return
        ppath.rename(OUT / "labelcheck" / f"f_probe_rejected_{served}.jsonl")
        log(f"F probe failed for {served}: the next registered model is tried")
        held.update(proc=None, served=None)
        stop_server(proc, env, served)  # InfraError propagates: no fallback start
        shutil.rmtree(TMP / "models" / served, ignore_errors=True)
        start = i + 1


def bootstrap() -> int:
    t0 = time.time()
    (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    tm = Timings(OUT / "timings.json")
    spec = load_spec()
    budget = BUDGET_S[LC_SESSION]
    env = {"started": datetime.now().isoformat(), "session": LC_SESSION, "kaggle_budget_s": budget,
           "concurrency": CONCURRENCY, "requests": len(spec["requests"]), "sampling_f": spec["sampling_f"],
           "probe_n": len(spec["probe_keys"]), "probe_min": PROBE_MIN}
    with tm.stage("env"):
        gpus = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip().splitlines()
        env["gpus"] = gpus
        (OUT / "env.json").write_text(json.dumps(env, indent=2))
    tp = max(1, len(gpus))
    venv = TMP / "vllm-env"
    with tm.stage("install"):
        run([sys.executable, "-m", "pip", "install", "-q", "uv"])
        (TMP / "vllm-lock.txt").write_text(VLLM_LOCK)
        run([sys.executable, "-m", "uv", "venv", str(venv), "--python", "3.12", "-q"])
        run([sys.executable, "-m", "uv", "pip", "install", "-q", "--python", str(venv / "bin/python"),
             "-r", str(TMP / "vllm-lock.txt")])
        frz = subprocess.run([sys.executable, "-m", "uv", "pip", "freeze", "--python", str(venv / "bin/python")],
                             capture_output=True, text=True).stdout
        (OUT / "freeze_vllm-env.txt").write_text(frz)
    env["phases"] = {}
    for mk in SESSIONS[LC_SESSION]:
        reqs = [x for x in spec["requests"] if x["model"] == mk]
        deadline = t0 + PHASE_END_S[mk] if mk in PHASE_END_S else t0 + budget - SAVE_S
        held, infra = {"proc": None, "served": None}, None
        try:
            (phase_k if mk == "4b" else phase_f)(spec, reqs, venv, tp, tm, env, deadline, held)
        except InfraError as e:
            infra = e
        except Exception as e:
            env["phases"][mk] = {"error": f"{type(e).__name__}: {e}"[:500]}
            log(f"phase {mk} failed: {e}")
        proc, served = held["proc"], held["served"]
        if infra is None and proc is not None:
            try:
                stop_server(proc, env, served or mk)
            except InfraError as e:
                infra = e
        if served:
            shutil.rmtree(TMP / "models" / served, ignore_errors=True)
        if infra is not None:
            env["infra_error"] = str(infra)[:500]
            env["phases"].setdefault(mk, {"error": "infrastructure error", "listed": len(reqs)})
            log(f"INFRASTRUCTURE ERROR, no further model is started: {infra}")
            (OUT / "env.json").write_text(json.dumps(env, indent=2))
            break
        (OUT / "env.json").write_text(json.dumps(env, indent=2))
    env["finished"] = datetime.now().isoformat()
    env["total_secs"] = round(time.time() - t0, 1)
    (OUT / "env.json").write_text(json.dumps(env, indent=2))
    return 0


def main() -> int:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run-base", default="", help="local check against a mock server: send the requests of "
                   "--dry-run-model to this base URL (no install, no vLLM), write OUT/labelcheck/")
    p.add_argument("--dry-run-model", default="4b")
    p.add_argument("--dry-run-limit", type=int, default=0)
    a = p.parse_args()
    if a.dry_run_base:
        spec = load_spec()
        (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
        reqs = [x for x in spec["requests"] if x["model"] == a.dry_run_model]
        reqs = reqs[:a.dry_run_limit] if a.dry_run_limit else reqs
        served = MODELS[a.dry_run_model][0][1]
        if a.dry_run_model == "4b":
            print(json.dumps(run_requests(served, reqs, {}, OUT / "labelcheck" / "k_scores.jsonl", time.time() + 3600,
                                          a.dry_run_base, labels=spec["labels"], workers=K_CONCURRENCY)))
        else:
            print(json.dumps(run_requests(served, reqs, spec["sampling_f"], OUT / "labelcheck" / "replies.jsonl",
                                          time.time() + 3600, a.dry_run_base)))
        return 0
    return bootstrap()


if __name__ == "__main__":
    sys.exit(main())
