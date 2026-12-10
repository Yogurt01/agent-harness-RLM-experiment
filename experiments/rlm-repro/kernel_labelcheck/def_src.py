#!/usr/bin/env python
"""Label definitions in the 4B prompt (DEF) at 131K: kernel (registered 2026-12-10; family "planner + harness
executor"; docs/gap1-go-stop-rules.md, "Label definitions in the 4B prompt (DEF)"). Offline labelling: no root, no planner,
no RLM library. Copied from kernel_labelcheck/fc_src.py (full-coverage replay, version 1 of bnnguynhu/rlm-fullcover-replay):
the server start and stop, GPU-memory checks, infrastructure-error rule, generation path and the rebuild of the requests
from a compact input are kept; the requests are the replay's (same 8 arms, batchings, seeds, sampling); the changes are
  (i) the prompt: the R1-keyed template with the definitions block (r1def_prompt of tools/sd_prepare.py, the definitions
      of diagnosis S, sha256 965b4e40...) in place of the R1-keyed template;
  (ii) each reply row also records prompt_tokens (usage);
  (iii) after the generation, a tokenize phase (no generation): vLLM's /tokenize endpoint counts, for every request, the
      chat tokens of the DEF prompt and of the original R1-keyed prompt (r1_prompt, the replay's template), written as
      counts only to OUT/labelcheck/tokens.jsonl (key, def_prompt_tokens, r1_prompt_tokens, error); descriptive.
Single self-contained file (Kaggle uploads only code_file), built by tools/def_build.py from this template:
  __HELPERS__     functions and the vLLM lock copied verbatim from kernel/run_rlm.py of a pinned commit;
  __PROMPT_FNS__  fill and r1_prompt from tools/sf_prepare.py, r1def_prompt from tools/sd_prepare.py (pinned sha256);
  __SPEC_B64__    the kernel input (tools/def_prepare.py --kinput): the replay's units, texts, labels, template and 8 arms'
                  batches, plus the definitions template and block; zlib, base64. It holds dataset text and label names:
                  the built file is git-ignored and exists only on disk, in the archive and on Kaggle (private kernel);
  __SPEC_SHA__    the registered sha256 of the request list (tools/def_prepare.py --spec).
One session, one model (Qwen3-4B-Instruct-2507): S1_W0..S1_W3, then K131_W0..K131_W3, then the tokenize phase.
Results: OUT/labelcheck/replies.jsonl (rows: key, model, arm, batch, rep, seed, served, reply, finish_reason,
prompt_tokens, completion_tokens, error, attempts), OUT/labelcheck/tokens.jsonl, OUT/timings.json, OUT/env.json,
OUT/freeze_vllm-env.txt, OUT/vllm_<model>.log. Model output: git-ignored after the download.
"""
import base64, hashlib, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.request, zlib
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
BUDGET_S = {"1": __CAP__}  # must match --timeout of the push
LC_SESSION = "1"
ARMS = ["S1_W0", "S1_W1", "S1_W2", "S1_W3", "K131_W0", "K131_W1", "K131_W2", "K131_W3"]  # sending order
MAX_MODEL_LEN = 32768  # default of the copied start_vllm; the model passes its own value
PORT = 8000
VLLM_LOG_REQUESTS = False
THINK_TAGS = ("<think>", "</think>")
THINK_CONTROL = False  # copied sanity_check reads it; off (as the label-check pilot's 4B)
SAVE_S = 300
CONCURRENCY = 16
CLIENT_TIMEOUT_S = 600
GPU_FREE_MIB = 1024  # a GPU counts as free when nvidia-smi reports at most this much memory used
GPU_WAIT_S = 180  # longest wait (s) for the GPU memory to be released after a stop
GPU_POLL_S = 5  # polling step (s) of that wait
STOP_GRACE_S = 30  # SIGTERM, then SIGKILL for processes still alive after this many seconds
OUT = Path(os.environ.get("RLM_OUT", "/kaggle/working"))
TMP = Path(os.environ.get("RLM_TMP", "/kaggle/temp" if Path("/kaggle").exists()
                          else os.path.join(tempfile.gettempdir(), "rlm-def-tmp")))
SPEC_B64 = "__SPEC_B64__"
SPEC_SHA256 = "__SPEC_SHA__"  # the registered request list (tools/fc_units.json spec_sha256)

# ---- helpers copied from kernel/run_rlm.py (pinned commit; see tools/fc_build.py)
__HELPERS__
# ---- end of copied helpers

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


class Fail(Exception):
    """Raised by the copied fill (a template slot that does not occur as expected)."""


# ---- prompt functions copied from tools/sf_prepare.py (pinned; see tools/fc_build.py)
__PROMPT_FNS__
# ---- end of copied prompt functions


def build_spec(c: dict) -> dict:
    """The request list from the compact kernel input, in the order of tools/def_prepare.requests."""
    tj = {"r1def_template": c["template_def"]}
    req = []
    for W in c["arms_order"]:
        for j, s in enumerate(c["seeds"], 1):
            for b, idx in enumerate(c["arms"][W]):
                req.append({"model": "4b", "arm": W, "batch": b, "units": [c["units"][i] for i in idx], "rep": j,
                            "seed": s, "prompt": r1def_prompt(tj, c["labels"], c["definitions"],
                                                              [c["texts"][i] for i in idx])})
    for x in req:
        x["key"] = f"{x['arm']}|b{x['batch']:03d}|{x['rep']}"
    return {"format": c["format"], "sampling": c["sampling"], "k_batch": c["k_batch"], "requests": req}


def spec_bytes(spec: dict) -> bytes:
    """Serialisation of tools/def_prepare.spec_bytes (sorted keys, ASCII, no spaces)."""
    return json.dumps(spec, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def load_spec() -> dict:
    """The registered request list, rebuilt and checked against SPEC_SHA256 (RuntimeError if it differs)."""
    spec = build_spec(json.loads(zlib.decompress(base64.b64decode(SPEC_B64))))
    if hashlib.sha256(spec_bytes(spec)).hexdigest() != SPEC_SHA256:
        raise RuntimeError("the rebuilt request list differs from the registered one")
    return spec


def kernel_file() -> dict:
    """sha256 and size of this file as run (None if it cannot be read)."""
    for p in (globals().get("__file__"), sys.argv[0] if sys.argv else None):
        try:
            b = open(p, "rb").read()
            return {"path": str(p), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
        except Exception:
            continue
    return {"path": None, "bytes": None, "sha256": None}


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
                       prompt_tokens=(resp.get("usage") or {}).get("prompt_tokens"),
                       completion_tokens=(resp.get("usage") or {}).get("completion_tokens"), error=None,
                       attempts=attempt)
            return row
        except Exception as e:  # recorded; the analysis counts the request as missing
            row.update(reply=None, error=f"{type(e).__name__}: {e}"[:300], attempts=attempt)
    return row


def run_requests(served: str, reqs: list[dict], sampling: dict, out_path: Path, deadline: float,
                 base: str = f"http://127.0.0.1:{PORT}") -> dict:
    """Generated rows (send), appended to out_path as they finish; requests not started by the deadline are skipped."""
    lock, done = threading.Lock(), {"sent": 0, "skipped_deadline": 0, "errors": 0}

    def one(req):
        if time.time() > deadline:
            with lock:
                done["skipped_deadline"] += 1
            return
        row = send(served, req, sampling, base)
        with lock:
            done["sent"] += 1
            done["errors"] += row["error"] is not None
            with open(out_path, "a") as f:
                f.write(json.dumps(row) + "\n")

    with ThreadPoolExecutor(CONCURRENCY) as ex:
        list(ex.map(one, reqs))
    return done


def original_prompts() -> dict:
    """key -> the original R1-keyed prompt of the same batch (the replay's template), for the token count only."""
    c = json.loads(zlib.decompress(base64.b64decode(SPEC_B64)))
    tj = {"r1_template": c["template"]}
    out = {}
    for W in c["arms_order"]:
        for j, s in enumerate(c["seeds"], 1):
            for b, idx in enumerate(c["arms"][W]):
                out[f"{W}|b{b:03d}|{j}"] = r1_prompt(tj, c["labels"], [c["texts"][i] for i in idx])
    return out


def count_tokens(served: str, reqs: list[dict], out_path: Path, deadline: float,
                 base: str = f"http://127.0.0.1:{PORT}") -> dict:
    """Chat-token counts of the DEF prompt and of the original prompt per request (vLLM /tokenize; no generation)."""
    orig = original_prompts()
    lock, done = threading.Lock(), {"counted": 0, "skipped_deadline": 0, "errors": 0}

    def n_tok(prompt):
        r = http_json(f"{base}/tokenize", {"model": served, "messages": [{"role": "user", "content": prompt}],
                                           "add_generation_prompt": True}, timeout=CLIENT_TIMEOUT_S)
        return int(r["count"])

    def one(req):
        if time.time() > deadline:
            with lock:
                done["skipped_deadline"] += 1
            return
        row = {"key": req["key"]}
        try:
            row.update(def_prompt_tokens=n_tok(req["prompt"]), r1_prompt_tokens=n_tok(orig[req["key"]]), error=None)
        except Exception as e:
            row.update(def_prompt_tokens=None, r1_prompt_tokens=None, error=f"{type(e).__name__}: {e}"[:300])
        with lock:
            done["counted"] += 1
            done["errors"] += row["error"] is not None
            with open(out_path, "a") as f:
                f.write(json.dumps(row) + "\n")

    with ThreadPoolExecutor(CONCURRENCY) as ex:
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



def phase_4b(spec: dict, reqs: list, venv: Path, tp: int, tm, env: dict, end: float, held: dict) -> None:
    """The arms in ARMS order. held["proc"], held["served"]: the running server, stopped by the caller (also after an
    exception)."""
    proc, served, _ = serve("4b", venv, tp, tm, env)
    held.update(proc=proc, served=served)
    if served is None:
        env["phases"]["4b"] = {"error": "the 4B could not be served", "listed": len(reqs)}
        return
    base = f"http://127.0.0.1:{PORT}"
    env["phases"]["4b"] = {}
    (OUT / "env.json").write_text(json.dumps(env, indent=2))
    for arm in ARMS:
        sub = [x for x in reqs if x["arm"] == arm]
        with tm.stage(f"{arm.lower()}_requests:{served}") as row:
            row.update(run_requests(served, sub, spec["sampling"], OUT / "labelcheck" / "replies.jsonl", end, base))
            row["listed"] = len(sub)
            env["phases"]["4b"][arm] = row
        (OUT / "env.json").write_text(json.dumps(env, indent=2))
    with tm.stage(f"tokenize:{served}") as row:
        row.update(count_tokens(served, reqs, OUT / "labelcheck" / "tokens.jsonl", end, base))
        env["phases"]["4b"]["tokenize"] = row
    (OUT / "env.json").write_text(json.dumps(env, indent=2))




def bootstrap() -> int:
    t0 = time.time()
    (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    tm = Timings(OUT / "timings.json")
    spec = load_spec()
    budget = BUDGET_S[LC_SESSION]
    env = {"started": datetime.now().isoformat(), "session": LC_SESSION, "kaggle_budget_s": budget,
           "concurrency": CONCURRENCY, "requests": len(spec["requests"]), "sampling": spec["sampling"],
           "kernel_file": kernel_file(), "spec_sha256": hashlib.sha256(spec_bytes(spec)).hexdigest()}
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
        phase_4b(spec, reqs, venv, tp, tm, env, t0 + budget - SAVE_S, held)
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
    p.add_argument("--dry-run-arm", default="S1_W0", choices=ARMS)
    p.add_argument("--dry-run-limit", type=int, default=0)
    a = p.parse_args()
    if a.dry_run_base:
        spec = load_spec()
        (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
        reqs = [x for x in spec["requests"] if x["arm"] == a.dry_run_arm]
        reqs = reqs[:a.dry_run_limit] if a.dry_run_limit else reqs
        served = MODELS["4b"][0][1]
        print(json.dumps(run_requests(served, reqs, spec["sampling"], OUT / "labelcheck" / "replies.jsonl",
                                      time.time() + 3600, a.dry_run_base)))
        return 0
    return bootstrap()


if __name__ == "__main__":
    sys.exit(main())
