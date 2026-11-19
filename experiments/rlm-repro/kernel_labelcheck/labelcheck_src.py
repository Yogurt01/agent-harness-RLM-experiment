#!/usr/bin/env python
"""Label-check pilot kernel (PROPOSED 2026-11-19; family "label-check pilot"). Offline: re-sends stored
single-question sub-call prompts to the sub-model through vLLM's OpenAI server; no root, no RLM library.

Single self-contained file (Kaggle uploads only code_file), built by tools/labelcheck_build.py from this template:
  __HELPERS__   functions and the vLLM lock copied verbatim from kernel/run_rlm.py of a pinned commit (log, Timings,
                run, http_json, start_vllm, think_tag_count, sanity_check, stop, VLLM_LOCK);
  __SPEC_B64__  the request list (tools/labelcheck_prepare.py --spec), zlib-compressed, base64. It holds dataset text:
                the built file is git-ignored and exists only on disk, in the archive and on Kaggle (private kernel),
                like kernel_replay/replay_vllm.py.
Bootstrap (Kaggle T4 x2): the vLLM venv from the lock, then per model in order (Qwen3-4B-Instruct-2507, Qwen3-8B, both
at the revisions of every earlier run): download, start the server with the runner's arguments (--dtype half,
tensor parallel = number of GPUs, --max-model-len 32768, --gpu-memory-utilization 0.90, --seed 0; request logging OFF,
so the vLLM log holds no prompt text), sanity check (8B also the think-tag control request, as in (c')), then that
model's requests in spec order with at most CONCURRENCY in flight (the library's batch_max_concurrent), each with the
sub-call sampling of Step A and the request's seed. Results: OUT/labelcheck/replies.jsonl (one row per request:
key, arm, unit, rep, seed, reply, finish_reason, completion_tokens, error), OUT/timings.json, OUT/env.json,
OUT/freeze_vllm-env.txt, OUT/vllm_<model>.log. The replies are model output: git-ignored after the download.
"""
import base64, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.request, zlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

MODELS = {  # key: (repo, served name, revision)
    "4b": ("Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554"),
    "8b": ("Qwen/Qwen3-8B", "qwen3-8b", "b968826d9c46dd6066d109eabc6255188de91218"),
}
MODEL_ORDER = ["4b", "8b"]
MAX_MODEL_LEN = 32768
PORT = 8000
VLLM_LOG_REQUESTS = False
THINK_TAGS = ("<think>", "</think>")
THINK_CONTROL = False  # set per model before sanity_check (4B: off, as "b131k"; 8B: on, as (c'))
KAGGLE_BUDGET_S = 14400  # must match --timeout of the push (4 h cap)
RESERVE_8B_S = 6600  # kept for the 8B phase: upper 6,033 s of requests + 224.9 s download and restart, + margin
SAVE_S = 300
CONCURRENCY = 16
CLIENT_TIMEOUT_S = 600
OUT = Path(os.environ.get("RLM_OUT", "/kaggle/working"))
TMP = Path(os.environ.get("RLM_TMP", "/kaggle/temp" if Path("/kaggle").exists()
                          else os.path.join(tempfile.gettempdir(), "rlm-labelcheck-tmp")))
SPEC_B64 = "__SPEC_B64__"

# ---- helpers copied from kernel/run_rlm.py (pinned commit; see tools/labelcheck_build.py)
__HELPERS__
# ---- end of copied helpers


def load_spec() -> dict:
    return json.loads(zlib.decompress(base64.b64decode(SPEC_B64)))


def send(served: str, req: dict, sampling: dict, base: str) -> dict:
    body = {"model": served, "messages": [{"role": "user", "content": req["prompt"]}], "seed": req["seed"], **sampling}
    row = {k: req[k] for k in ("key", "model", "arm", "unit", "rep", "seed")}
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


def bootstrap() -> int:
    global THINK_CONTROL
    t0 = time.time()
    (OUT / "labelcheck").mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    tm = Timings(OUT / "timings.json")
    spec = load_spec()
    env = {"started": datetime.now().isoformat(), "kaggle_budget_s": KAGGLE_BUDGET_S, "max_model_len": MAX_MODEL_LEN,
           "concurrency": CONCURRENCY, "requests": len(spec["requests"]), "sampling": spec["sampling"]}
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
    for mk in MODEL_ORDER:
        repo, served, revision = MODELS[mk]
        reqs = [x for x in spec["requests"] if x["model"] == mk]
        reserve = RESERVE_8B_S if mk == "4b" else 0
        deadline = t0 + KAGGLE_BUDGET_S - SAVE_S - reserve
        proc = None
        try:
            with tm.stage(f"download:{served}") as row:
                row["revision"] = revision
                mdir = TMP / "models" / served
                run([str(venv / "bin/python"), "-c",
                     "import sys; from huggingface_hub import snapshot_download; "
                     "snapshot_download(sys.argv[1], local_dir=sys.argv[2], revision=sys.argv[3], "
                     "allow_patterns=['*.json','*.safetensors','*.txt','*.model','tokenizer*'])",
                     repo, str(mdir), revision])
            with tm.stage(f"vllm_start:{served}"):
                proc = start_vllm(venv / "bin/python", mdir, served, tp, OUT / f"vllm_{served}.log")
            with tm.stage(f"sanity:{served}") as row:
                THINK_CONTROL = mk == "8b"
                row.update(sanity_check(served))
            with tm.stage(f"requests:{served}") as row:
                row.update(run_requests(served, reqs, spec["sampling"], out_path, deadline))
                row["listed"] = len(reqs)
                env["phases"][mk] = row
        except Exception as e:
            env["phases"][mk] = {"error": f"{type(e).__name__}: {e}"[:500]}
            log(f"phase {mk} failed: {e}")
        finally:
            stop(proc)
            shutil.rmtree(TMP / "models" / served, ignore_errors=True)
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
        print(json.dumps(run_requests(MODELS[a.dry_run_model][1], reqs, spec["sampling"],
                                      OUT / "labelcheck" / "replies.jsonl", time.time() + 3600, a.dry_run_base)))
        return 0
    return bootstrap()


if __name__ == "__main__":
    sys.exit(main())
