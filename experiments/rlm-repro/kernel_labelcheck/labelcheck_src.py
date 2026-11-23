#!/usr/bin/env python
"""Label-check pilot kernel (PROPOSED 2026-11-19; Amendments 1 (2026-11-20) and 2 (2026-11-23); family "label-check
pilot").
Offline: re-sends stored single-question sub-call prompts (and the check-E prompts) to a model through vLLM's OpenAI
server; no root, no RLM library.

Single self-contained file (Kaggle uploads only code_file), built by tools/labelcheck_build.py from this template:
  __HELPERS__   functions and the vLLM lock copied verbatim from kernel/run_rlm.py of a pinned commit (log, Timings,
                run, http_json, start_vllm, think_tag_count, sanity_check, stop, VLLM_LOCK);
  __SPEC_B64__  the request list (tools/labelcheck_prepare.py --spec), zlib-compressed, base64. It holds dataset text:
                the built file is git-ignored and exists only on disk, in the archive and on Kaggle (private kernel),
                like kernel_replay/replay_vllm.py.
  LC_SESSION    the one line  LC_SESSION = "1"  is replaced by the builder for sessions 2 and 3 (exactly one
                occurrence).
Sessions (Amendment 1): session 1 = Qwen3-4B-Instruct-2507 (gate4b, A, E); session 2 = Qwen3-8B (gate8b, C), then the
other-family model (D): Mistral-7B-Instruct-v0.3, or, only if it cannot be downloaded, started or sanity-checked, the
registered fallback OLMo-2-1124-7B-Instruct; every reply row records the served model. Session 2: the 8B phase
(install included) ends at most 8,500 s after the start, which keeps at least 7,000 s for D within the 5 h cap.
Amendment 2: session 3 = D only (the spec of session 2, the same seeds and rules). A server is stopped with its whole
process tree (the tensor-parallel workers included; the tree is read from /proc before any signal), and the next server
starts only when every GPU uses at most GPU_FREE_MIB MiB (nvidia-smi); the check is made and logged before every start.
If the memory is not released within GPU_WAIT_S, the session records an infrastructure error and starts no further
model.
Bootstrap (Kaggle T4 x2): the vLLM venv from the lock, then per model of the session: download (weights in the HF
sharded format only), start the server with the runner's arguments (--dtype half, tensor parallel = number of GPUs,
the model's --max-model-len, --gpu-memory-utilization 0.90, --seed 0; request logging OFF, so the vLLM log holds no
prompt text), sanity check (8B also the think-tag control request, as in (c')), then that model's requests in spec
order with at most CONCURRENCY in flight (the library's batch_max_concurrent), each with the sub-call sampling of
Step A and the request's seed (the other-family model without the Qwen-only chat_template_kwargs). Results:
OUT/labelcheck/replies.jsonl (one row per request: key, session, model, served, arm, unit, rep, seed, reply,
finish_reason, completion_tokens, error), OUT/timings.json, OUT/env.json, OUT/freeze_vllm-env.txt,
OUT/vllm_<model>.log. The replies are model output: git-ignored after the download.
"""
import base64, json, os, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.request, zlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ALLOW = ["*.json", "*.safetensors", "*.txt", "*.model", "tokenizer*"]
ALLOW_SHARDED = ["*.json", "model-*.safetensors", "*.txt", "*.model", "tokenizer*"]  # skips consolidated.safetensors
MODELS = {  # key: list of (repo, served name, revision, max_model_len, allow_patterns); later entries are fallbacks
    "4b": [("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554",
            32768, ALLOW)],
    "8b": [("Qwen/Qwen3-8B", "qwen3-8b", "b968826d9c46dd6066d109eabc6255188de91218", 32768, ALLOW)],
    "x": [("mistralai/Mistral-7B-Instruct-v0.3", "mistral-7b-instruct-v0.3", "c170c708c41dac9275d15a8fff4eca08d52bab71",
           32768, ALLOW_SHARDED),
          ("allenai/OLMo-2-1124-7B-Instruct", "olmo-2-1124-7b-instruct", "470b1fba1ae01581f270116362ee4aa1b97f4c84",
           4096, ALLOW)],
}
SESSIONS = {"1": ["4b"], "2": ["8b", "x"], "3": ["x"]}
BUDGET_S = {"1": 10800, "2": 18000, "3": 10800}  # must match --timeout of the session's push (3 h, 5 h, 3 h)
PHASE_END_S = {"8b": 8500}  # session 2: the 8B phase (install included) ends at most 8,500 s after the session start
D_KEPT_S = 7000  # session 2: time kept for D after the 8B phase (checked below)
LC_SESSION = "1"
MAX_MODEL_LEN = 32768  # default of the copied start_vllm; each model passes its own value
PORT = 8000
VLLM_LOG_REQUESTS = False
THINK_TAGS = ("<think>", "</think>")
THINK_CONTROL = False  # set per model before sanity_check (4B: off, as "b131k"; 8B: on, as (c'); x: off)
SAVE_S = 300
assert BUDGET_S["2"] - SAVE_S - PHASE_END_S["8b"] >= D_KEPT_S
CONCURRENCY = 16
CLIENT_TIMEOUT_S = 600
GPU_FREE_MIB = 1024  # a GPU counts as free when nvidia-smi reports at most this much memory used
GPU_WAIT_S = 180  # longest wait (s) for the GPU memory to be released after a stop
GPU_POLL_S = 5  # polling step (s) of that wait
STOP_GRACE_S = 30  # SIGTERM, then SIGKILL for processes still alive after this many seconds
OUT = Path(os.environ.get("RLM_OUT", "/kaggle/working"))
TMP = Path(os.environ.get("RLM_TMP", "/kaggle/temp" if Path("/kaggle").exists()
                          else os.path.join(tempfile.gettempdir(), "rlm-labelcheck-tmp")))
SPEC_B64 = "__SPEC_B64__"

# ---- helpers copied from kernel/run_rlm.py (pinned commit; see tools/labelcheck_build.py)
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


def load_spec() -> dict:
    return json.loads(zlib.decompress(base64.b64decode(SPEC_B64)))


def sampling_for(spec: dict, mk: str) -> dict:
    return spec["sampling_x"] if mk == "x" else spec["sampling"]


def send(served: str, req: dict, sampling: dict, base: str) -> dict:
    body = {"model": served, "messages": [{"role": "user", "content": req["prompt"]}], "seed": req["seed"], **sampling}
    row = {k: req[k] for k in ("key", "session", "model", "arm", "unit", "rep", "seed")}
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
                 base: str = f"http://127.0.0.1:{PORT}") -> dict:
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


def serve(mk: str, venv: Path, tp: int, tm, env: dict):
    """Download, start and sanity-check the model of key mk, trying its registered fallbacks in order. Returns
    (process, served name) or (None, None)."""
    global THINK_CONTROL
    for repo, served, revision, max_len, allow in MODELS[mk]:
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
                THINK_CONTROL = mk == "8b"
                row.update(sanity_check(served))
            env.setdefault("served", {})[mk] = served
            return proc, served
        except Exception as e:
            env.setdefault("model_errors", []).append(f"{mk} {served}: {type(e).__name__}: {e}"[:500])
            log(f"model {served} failed: {e}")
            shutil.rmtree(TMP / "models" / served, ignore_errors=True)
            stop_server(proc, env, served)  # InfraError propagates: no fallback start
    return None, None


def bootstrap() -> int:
    t0 = time.time()
    (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    tm = Timings(OUT / "timings.json")
    spec = load_spec()
    budget = BUDGET_S[LC_SESSION]
    env = {"started": datetime.now().isoformat(), "session": LC_SESSION, "kaggle_budget_s": budget,
           "concurrency": CONCURRENCY, "requests": sum(x["model"] in SESSIONS[LC_SESSION] for x in spec["requests"]),
           "sampling": spec["sampling"], "sampling_x": spec["sampling_x"]}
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
    out_path = OUT / "labelcheck" / "replies.jsonl"
    env["phases"] = {}
    for mk in SESSIONS[LC_SESSION]:
        reqs = [x for x in spec["requests"] if x["model"] == mk]
        deadline = t0 + PHASE_END_S[mk] if mk in PHASE_END_S else t0 + budget - SAVE_S
        proc, served, infra = None, None, None
        try:
            proc, served = serve(mk, venv, tp, tm, env)
            if served is None:
                env["phases"][mk] = {"error": "no registered model could be served", "listed": len(reqs)}
            else:
                with tm.stage(f"requests:{served}") as row:
                    row.update(run_requests(served, reqs, sampling_for(spec, mk), out_path, deadline))
                    row["listed"] = len(reqs)
                    env["phases"][mk] = row
        except InfraError as e:
            infra = e
        except Exception as e:
            env["phases"][mk] = {"error": f"{type(e).__name__}: {e}"[:500]}
            log(f"phase {mk} failed: {e}")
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
    p.add_argument("--dry-run-base", default="", help="local check against tools/mock_openai.py: send the requests of "
                   "--dry-run-model to this base URL (no install, no vLLM), write OUT/labelcheck/replies.jsonl")
    p.add_argument("--dry-run-model", default="4b")
    p.add_argument("--dry-run-limit", type=int, default=0)
    a = p.parse_args()
    if a.dry_run_base:
        spec = load_spec()
        (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
        reqs = [x for x in spec["requests"] if x["model"] == a.dry_run_model]
        reqs = reqs[:a.dry_run_limit] if a.dry_run_limit else reqs
        print(json.dumps(run_requests(MODELS[a.dry_run_model][0][1], reqs, sampling_for(spec, a.dry_run_model),
                                      OUT / "labelcheck" / "replies.jsonl", time.time() + 3600, a.dry_run_base)))
        return 0
    return bootstrap()


if __name__ == "__main__":
    sys.exit(main())
