#!/usr/bin/env python
"""Sub-call formats kernel (DRAFT 2026-11-27; family "sub-call formats").
Offline: no root, no RLM library. Based on kernel_labelcheck/csc_src.py (checker strength and confidence), which kept
the fixes of Amendment 2 of the label-check pilot: the stop of a server with its whole process tree, the GPU-memory
check before every start and after every stop, and the infrastructure-error rule are kept unchanged.

Single self-contained file (Kaggle uploads only code_file), built by tools/sf_build.py from this template:
  __HELPERS__   functions and the vLLM lock copied verbatim from kernel/run_rlm.py of a pinned commit (log, Timings,
                run, http_json, start_vllm, think_tag_count, sanity_check, stop, VLLM_LOCK);
  __PARSE__     labels_in and parse_label copied verbatim from tools/strategy_analysis.py (pinned);
  __SPEC_B64__  the request list (tools/sf_prepare.py --spec), zlib-compressed, base64. It holds dataset text and the
                label names: the built file is git-ignored and exists only on disk, in the archive and on Kaggle
                (private kernel).
One session, one model (Qwen3-4B-Instruct-2507), three arms in this order:
  1. Scoring sanity checks (no dataset text): the reply "42" must score above "41" to "What is 17 + 25? ..." (the
     K-direct check), and "yes" above "no" to "Is 17 + 25 equal to 42? ..." and "no" above "yes" to "Is 17 + 25 equal
     to 41? ..." (results in env.json "r2_sanity"). If any fails, no R2 request is sent; R3 and R1 still run.
  2. R2 (scored, no text generated for use): per (unit, label) request, the whole replies "yes" and "no" are scored
     as in K-direct: messages U = [user: prompt]; P = /tokenize(U, add_generation_prompt=True); T_c = /tokenize(U +
     [assistant: c], add_generation_prompt=False) for c in ("yes", "no"); P must be a proper prefix of each T_c (else
     the row records an error); one /v1/completions request per token list (temperature 0, max_tokens 1,
     prompt_logprobs 1); score(c) = the sum of the log-probabilities of T_c[len(P):]. At most K_CONCURRENCY requests
     in flight (the memory reason of K-direct). The R2 phase ends at most PHASE_END_S["r2"] s after the session start.
  3. R3, then R1 (generated): chat completions with the spec's sampling and each request's seed (one retry on a
     transport error, same seed), CONCURRENCY in flight, until BUDGET_S - SAVE_S.
Results: OUT/labelcheck/sf_scores.jsonl (R2 rows: key, arm, unit, label_index, served, scores [yes, no],
n_prompt_tokens, n_label_tokens, error, attempts), OUT/labelcheck/replies.jsonl (R3 and R1 rows: key, model, arm,
unit or batch, rep, seed, served, reply, finish_reason, completion_tokens, error, attempts), OUT/timings.json,
OUT/env.json (gpu checks, stops, sanity, phases), OUT/freeze_vllm-env.txt, OUT/vllm_<model>.log. Model output:
git-ignored after the download.
"""
import base64, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.request, zlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ALLOW = ["*.json", "*.safetensors", "*.txt", "*.model", "tokenizer*"]
MODELS = {  # key: list of (repo, served name, revision, max_model_len, allow_patterns)
    "4b": [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554",
            32768, ALLOW)],
}
SESSIONS = {"1": ["4b"]}
BUDGET_S = {"1": 10800}  # must match --timeout of the push (3 h)
PHASE_END_S = {"r2": 3600}  # the R2 phase (install included) ends at most 3,600 s after the session start
LC_SESSION = "1"
MAX_MODEL_LEN = 32768  # default of the copied start_vllm; the model passes its own value
PORT = 8000
VLLM_LOG_REQUESTS = False
THINK_TAGS = ("<think>", "</think>")
THINK_CONTROL = False  # copied sanity_check reads it; off (as the label-check pilot's 4B)
SAVE_S = 300
CONCURRENCY = 16
K_CONCURRENCY = 2  # R2: at most 2 requests in flight, one token list per scoring request (as K-direct)
CLIENT_TIMEOUT_S = 600
GPU_FREE_MIB = 1024  # a GPU counts as free when nvidia-smi reports at most this much memory used
GPU_WAIT_S = 180  # longest wait (s) for the GPU memory to be released after a stop
GPU_POLL_S = 5  # polling step (s) of that wait
STOP_GRACE_S = 30  # SIGTERM, then SIGKILL for processes still alive after this many seconds
K_SANITY = ("What is 17 + 25? Reply with only the number.", ["42", "41"])  # the runner's sanity prompt
YN_SANITY = [("Is 17 + 25 equal to 42? Reply with only yes or no.", 0),  # index of the candidate that must win
             ("Is 17 + 25 equal to 41? Reply with only yes or no.", 1)]
OUT = Path(os.environ.get("RLM_OUT", "/kaggle/working"))
TMP = Path(os.environ.get("RLM_TMP", "/kaggle/temp" if Path("/kaggle").exists()
                          else os.path.join(tempfile.gettempdir(), "rlm-sf-tmp")))
SPEC_B64 = "__SPEC_B64__"

# ---- helpers copied from kernel/run_rlm.py (pinned commit; see tools/sf_build.py)
__HELPERS__
# ---- end of copied helpers

# ---- parse helpers copied from tools/strategy_analysis.py (pinned; see tools/sf_build.py)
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


# ---- scoring (K-direct, unchanged except the candidates)
def tokenize_chat(base: str, served: str, messages: list, add_generation_prompt: bool) -> list[int]:
    r = http_json(f"{base}/tokenize", {"model": served, "messages": messages,
                                       "add_generation_prompt": add_generation_prompt}, timeout=CLIENT_TIMEOUT_S)
    return list(r["tokens"])


def label_token_lists(base: str, served: str, prompt: str, labels: list) -> tuple:
    """(len(P), [T_c for each candidate]); ValueError if P is not a proper prefix of some T_c."""
    user = [{"role": "user", "content": prompt}]
    p = tokenize_chat(base, served, user, True)
    fulls = []
    for lab in labels:
        t = tokenize_chat(base, served, user + [{"role": "assistant", "content": lab}], False)
        if len(t) <= len(p) or t[:len(p)] != p:
            raise ValueError("the prompt tokens are not a proper prefix of prompt + candidate")
        fulls.append(t)
    return len(p), fulls


def score_token_lists(base: str, served: str, n_prompt: int, fulls: list) -> list[float]:
    """Sum of the prompt log-probabilities of positions n_prompt.. of each token list (one batched request)."""
    body = {"model": served, "prompt": fulls, "max_tokens": 1, "temperature": 0, "prompt_logprobs": 1, "seed": 0}
    resp = http_json(f"{base}/v1/completions", body, timeout=CLIENT_TIMEOUT_S)
    choices = sorted(resp["choices"], key=lambda c: c["index"])
    if len(choices) != len(fulls):
        raise ValueError("one choice per candidate expected")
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


def r2_row(served: str, req: dict, cands: list, base: str) -> dict:
    row = {"key": req["key"], "arm": req["arm"], "unit": req["unit"], "label_index": req["label_index"],
           "served": served}
    for attempt in (1, 2):  # one retry on an error
        try:
            n, fulls = label_token_lists(base, served, req["prompt"], cands)
            row.update(scores=[score_token_lists(base, served, n, [t])[0] for t in fulls], n_prompt_tokens=n,
                       n_label_tokens=[len(t) - n for t in fulls], error=None, attempts=attempt)
            return row
        except Exception as e:  # recorded; the analysis counts the request as missing
            row.update(scores=None, error=f"{type(e).__name__}: {e}"[:300], attempts=attempt)
    return row


def scoring_sanity(served: str, base: str, cands: list) -> dict:
    """The K-direct check (42 above 41) and the two yes / no checks; RuntimeError if one fails."""
    q, nums = K_SANITY
    n, fulls = label_token_lists(base, served, q, nums)
    k = [score_token_lists(base, served, n, [t])[0] for t in fulls]
    out = {"k": k, "yn": []}
    ok = k[0] > k[1]
    for prompt, win in YN_SANITY:
        n, fulls = label_token_lists(base, served, prompt, cands)
        s = [score_token_lists(base, served, n, [t])[0] for t in fulls]
        out["yn"].append(s)
        ok = ok and s[win] > s[1 - win]
    if not ok:
        raise RuntimeError(f"scoring sanity check failed: {out}")
    return out


# ---- generation
ROW_KEYS = ("key", "model", "arm", "unit", "batch", "rep", "seed")


def send(served: str, req: dict, sampling: dict, base: str) -> dict:
    body = {"model": served, "messages": [{"role": "user", "content": req["prompt"]}], "seed": req["seed"], **sampling}
    row = {k: req[k] for k in ROW_KEYS if k in req}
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
                 base: str = f"http://127.0.0.1:{PORT}", cands: list | None = None, workers: int = 0) -> dict:
    """Generated rows (send) or, with cands, R2 rows (r2_row); appended to out_path as they finish."""
    lock, done = threading.Lock(), {"sent": 0, "skipped_deadline": 0, "errors": 0}

    def one(req):
        if time.time() > deadline:
            with lock:
                done["skipped_deadline"] += 1
            return
        row = r2_row(served, req, cands, base) if cands is not None else send(served, req, sampling, base)
        with lock:
            done["sent"] += 1
            done["errors"] += row["error"] is not None
            with open(out_path, "a") as f:
                f.write(json.dumps(row) + "\n")

    with ThreadPoolExecutor(workers or CONCURRENCY) as ex:
        list(ex.map(one, reqs))
    return done


# ---- serving
def serve(mk: str, venv: Path, tp: int, tm, env: dict, start: int = 0):
    """Download, start and sanity-check the model of key mk. Returns (process, served name, index) or (None, None,
    None)."""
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
            stop_server(proc, env, served)  # InfraError propagates
    return None, None, None


def phase_4b(spec: dict, reqs: list, venv: Path, tp: int, tm, env: dict, t0: float, end: float, held: dict) -> None:
    """R2 (after the scoring sanity checks), then R3, then R1. held["proc"], held["served"]: the running server, stopped
    by the caller (also after an exception)."""
    proc, served, _ = serve("4b", venv, tp, tm, env)
    held.update(proc=proc, served=served)
    if served is None:
        env["phases"]["4b"] = {"error": "the 4B could not be served", "listed": len(reqs)}
        return
    base = f"http://127.0.0.1:{PORT}"
    env["phases"]["4b"] = {}
    cands = spec["r2_candidates"]
    try:
        with tm.stage("r2_sanity") as row:
            row.update(scoring_sanity(served, base, cands))
        env["r2_sanity"] = {**row, "passed": 1}
    except Exception as e:  # R2 is not sent; R3 and R1 still run
        env["r2_sanity"] = {"passed": 0, "error": f"{type(e).__name__}: {e}"[:300]}
    if env["r2_sanity"]["passed"]:
        sub = [x for x in reqs if x["arm"] == "R2"]
        with tm.stage(f"r2_scores:{served}") as row:
            row.update(run_requests(served, sub, {}, OUT / "labelcheck" / "sf_scores.jsonl", t0 + PHASE_END_S["r2"],
                                    base, cands=cands, workers=K_CONCURRENCY))
            row["listed"] = len(sub)
            env["phases"]["4b"]["R2"] = row
    for arm in ("R3", "R1"):
        sub = [x for x in reqs if x["arm"] == arm]
        with tm.stage(f"{arm.lower()}_requests:{served}") as row:
            row.update(run_requests(served, sub, spec["sampling"], OUT / "labelcheck" / "replies.jsonl", end, base))
            row["listed"] = len(sub)
            env["phases"]["4b"][arm] = row
        (OUT / "env.json").write_text(json.dumps(env, indent=2))


def bootstrap() -> int:
    t0 = time.time()
    (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    tm = Timings(OUT / "timings.json")
    spec = load_spec()
    budget = BUDGET_S[LC_SESSION]
    env = {"started": datetime.now().isoformat(), "session": LC_SESSION, "kaggle_budget_s": budget,
           "concurrency": CONCURRENCY, "k_concurrency": K_CONCURRENCY, "requests": len(spec["requests"]),
           "sampling": spec["sampling"], "phase_end_s": PHASE_END_S}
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
    reqs = [x for x in spec["requests"] if x["model"] == "4b"]
    held, infra = {"proc": None, "served": None}, None
    try:
        phase_4b(spec, reqs, venv, tp, tm, env, t0, t0 + budget - SAVE_S, held)
    except InfraError as e:
        infra = e
    except Exception as e:
        env["phases"]["4b"] = {**env["phases"].get("4b", {}), "error": f"{type(e).__name__}: {e}"[:500]}
        log(f"phase 4b failed: {e}")
    proc, served = held["proc"], held["served"]
    if infra is None and proc is not None:
        try:
            stop_server(proc, env, served or "4b")
        except InfraError as e:
            infra = e
    if served:
        shutil.rmtree(TMP / "models" / served, ignore_errors=True)
    if infra is not None:
        env["infra_error"] = str(infra)[:500]
        log(f"INFRASTRUCTURE ERROR: {infra}")
    env["finished"] = datetime.now().isoformat()
    env["total_secs"] = round(time.time() - t0, 1)
    (OUT / "env.json").write_text(json.dumps(env, indent=2))
    return 0


def main() -> int:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run-base", default="", help="local check against a mock server: send the requests of "
                   "--dry-run-arm to this base URL (no install, no vLLM), write OUT/labelcheck/")
    p.add_argument("--dry-run-arm", default="R2", choices=["R2", "R3", "R1"])
    p.add_argument("--dry-run-limit", type=int, default=0)
    a = p.parse_args()
    if a.dry_run_base:
        spec = load_spec()
        (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
        reqs = [x for x in spec["requests"] if x["arm"] == a.dry_run_arm]
        reqs = reqs[:a.dry_run_limit] if a.dry_run_limit else reqs
        served = MODELS["4b"][0][1]
        if a.dry_run_arm == "R2":
            print(json.dumps(run_requests(served, reqs, {}, OUT / "labelcheck" / "sf_scores.jsonl", time.time() + 3600,
                                          a.dry_run_base, cands=spec["r2_candidates"], workers=K_CONCURRENCY)))
        else:
            print(json.dumps(run_requests(served, reqs, spec["sampling"], OUT / "labelcheck" / "replies.jsonl",
                                          time.time() + 3600, a.dry_run_base)))
        return 0
    return bootstrap()


if __name__ == "__main__":
    sys.exit(main())
