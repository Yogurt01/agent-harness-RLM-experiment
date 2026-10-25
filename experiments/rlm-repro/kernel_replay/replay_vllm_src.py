#!/usr/bin/env python
"""Real-vLLM replay of the v3 unlogged sub-calls ("Event loop is closed"), rlms @ d04208a unmodified.

Single self-contained file (Kaggle uploads only code_file). Built by tools/build_replay_kernel.py from
kernel_replay/replay_vllm_src.py, which embeds the v1-v4 lock files and kernel_replay/replay_spec.json.

Bootstrap (Kaggle): same two locked venvs and vLLM server arguments as v3, except that per-request logging
is ON (no --disable-log-requests), Qwen3-4B-Instruct-2507 on T4x2. Worker: for rep in 1..REPS replay the
three runs' sub-call sequences with the library's own LMHandler + LocalREPL + OpenAIClient, then one pass
with the workaround default_headers={"Connection": "close"}. Results: OUT/replay_results.jsonl (one row per
replayed turn, written immediately), OUT/vllm.log, OUT/timings.json, OUT/env.json, OUT/freeze_*.txt.
"""

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path

MODEL_REPO, SERVED = "Qwen/Qwen3-4B-Instruct-2507", "qwen3-4b-instruct-2507"
PORT = 8000
KAGGLE_BUDGET_S = 3600  # must match --timeout of the push
REPS = 3
RUN_ORDER = ["oolong_14000057_d1", "oolong_14000020_d1", "oolong_14000049_d1"]
# v3 sub-call sampling (run_rlm.py sub_sampling_args), no per-request seed (v3 had none)
SUB_SAMPLING = {"temperature": 0.7, "top_p": 0.8, "max_tokens": 1024,
                "extra_body": {"top_k": 20, "chat_template_kwargs": {"enable_thinking": False}}}
WORKAROUND_KWARGS = {"default_headers": {"Connection": "close"}}

OUT = Path(os.environ.get("RLM_OUT", "/kaggle/working"))
TMP = Path(os.environ.get("RLM_TMP", "/kaggle/temp" if Path("/kaggle").exists() else "/tmp/rlm-replay-tmp"))

VLLM_LOCK = """__VLLM_LOCK__"""
RLM_LOCK = """__RLM_LOCK__"""
SPEC_B64 = "__SPEC_B64__"


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def run(cmd: list[str], **kw) -> None:
    log("$ " + " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


# ----------------------------------------------------------------------------- bootstrap (system python)
def bootstrap() -> int:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    timings, env = [], {"started": datetime.now().isoformat(), "python": sys.version}

    def stage(name, fn):
        s = time.time()
        log(f"=== {name}")
        try:
            r = fn()
            timings.append({"stage": name, "secs": round(time.time() - s, 1), "ok": True})
            return r
        except Exception as e:
            timings.append({"stage": name, "secs": round(time.time() - s, 1), "ok": False, "error": repr(e)})
            raise
        finally:
            (OUT / "timings.json").write_text(json.dumps(timings, indent=2))

    def env_stage():
        env["gpus"] = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip().splitlines()
        (OUT / "env.json").write_text(json.dumps(env, indent=2))

    stage("env", env_stage)
    stage("internet", lambda: urllib.request.urlopen("https://huggingface.co", timeout=20))
    vllm_env, rlm_env = TMP / "vllm-env", TMP / "rlm-env"

    def install():
        run([sys.executable, "-m", "pip", "install", "-q", "uv"])
        for venv, lock in ((vllm_env, VLLM_LOCK), (rlm_env, RLM_LOCK)):
            lf = TMP / f"{venv.name}-lock.txt"
            lf.write_text(lock)
            run([sys.executable, "-m", "uv", "venv", str(venv), "--python", "3.12", "-q"])
            run([sys.executable, "-m", "uv", "pip", "install", "-q", "--python", str(venv / "bin/python"), "-r", str(lf)])
            (OUT / f"freeze_{venv.name}.txt").write_text(subprocess.run(
                [sys.executable, "-m", "uv", "pip", "freeze", "--python", str(venv / "bin/python")],
                capture_output=True, text=True).stdout)

    stage("install", install)
    mdir = TMP / "models" / SERVED
    stage("download", lambda: run([str(rlm_env / "bin/python"), "-c",
                                   "import sys; from huggingface_hub import snapshot_download; "
                                   "snapshot_download(sys.argv[1], local_dir=sys.argv[2], allow_patterns="
                                   "['*.json','*.safetensors','*.txt','*.model','tokenizer*'])", MODEL_REPO, str(mdir)]))
    vlog = OUT / "vllm.log"

    def start():
        cmd = [str(vllm_env / "bin/python"), "-m", "vllm.entrypoints.openai.api_server", "--model", str(mdir),
               "--served-model-name", SERVED, "--dtype", "half", "--tensor-parallel-size", str(max(1, len(env["gpus"]))),
               "--max-model-len", "32768", "--gpu-memory-utilization", "0.90", "--port", str(PORT), "--seed", "0",
               "--max-log-len", "80"]  # v3 args minus --disable-log-requests (per-request logging ON)
        log("$ " + " ".join(cmd))
        proc = subprocess.Popen(cmd, stdout=open(vlog, "w"), stderr=subprocess.STDOUT)
        deadline = time.time() + 1500
        while time.time() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"vLLM exited {proc.returncode}")
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5)
                return proc
            except Exception:
                time.sleep(5)
        raise RuntimeError("vLLM not healthy in 1500 s")

    proc = stage("vllm_start", start)
    try:
        script = TMP / "replay_vllm.py"
        shutil.copy(__file__, script)
        remaining = KAGGLE_BUDGET_S - (time.time() - t0) - 240
        stage("replay", lambda: run([str(rlm_env / "bin/python"), str(script), "--worker",
                                     "--base-url", f"http://127.0.0.1:{PORT}/v1", "--model", SERVED,
                                     "--vllm-log", str(vlog), "--out", str(OUT)], timeout=remaining))
    finally:
        proc.terminate()
        env["total_secs"] = round(time.time() - t0, 1)
        (OUT / "env.json").write_text(json.dumps(env, indent=2))
    return 0


# ----------------------------------------------------------------------------- worker (rlms venv)
def count_log(path: str | None, start: int) -> tuple[dict, int]:
    """Count per-request log lines written since byte offset `start` (patterns unverified for v0.8.5)."""
    if not path or not Path(path).exists():
        return {}, start
    with open(path, "rb") as f:
        f.seek(start)
        chunk = f.read().decode("utf-8", "replace")
        end = f.tell()
    return {"Received request": chunk.count("Received request"), "Added request": chunk.count("Added request"),
            "POST 200": len(re.findall(r'POST /v1/chat/completions HTTP/1\.1" 200', chunk))}, end


def replay(rid: str, turns: list[dict], rep: int, workaround: bool, args, out_path: Path) -> None:
    from rlm.clients.openai import OpenAIClient
    from rlm.core.lm_handler import LMHandler
    from rlm.environments.local_repl import LocalREPL

    kw = WORKAROUND_KWARGS if workaround else {}
    client = OpenAIClient(api_key="EMPTY", model_name=args.model, base_url=args.base_url,
                          sampling_args=SUB_SAMPLING, timeout=600.0, **kw)
    handler = LMHandler(client)  # library defaults: batch_max_concurrent=16
    handler.start()
    env = LocalREPL(lm_handler_address=(handler.host, handler.port), context_payload="replay", depth=1)
    offset = Path(args.vllm_log).stat().st_size if args.vllm_log and Path(args.vllm_log).exists() else 0
    try:
        for t in turns:
            if t["gap_before"]:
                time.sleep(t["gap_before"])
            _, offset = count_log(args.vllm_log, offset)
            groups, i = [], 0
            for kind, n in t["batches"]:
                groups.append([kind, t["prompts"][i:i + n]])
                i += n
            env.locals["replay_groups"] = groups
            code = ("res = []\n"
                    "for kind, ps in replay_groups:\n"
                    "    res += llm_query_batched(ps) if kind == 'batched' else [llm_query(p) for p in ps]\n")
            t0 = time.time()
            r = env.execute_code(code)
            res = env.locals.get("res", [])
            errs = Counter(o[:80] for o in res if isinstance(o, str) and o.startswith("Error"))
            counts, offset = count_log(args.vllm_log, offset)
            row = {"run_id": rid, "turn": t["turn"], "rep": rep, "workaround": workaround,
                   "attempted": len(res), "errors": sum(errs.values()), "logged": len(r.rlm_calls),
                   "error_kinds": dict(errs), "secs": round(time.time() - t0, 1), "stderr": r.stderr[-300:],
                   "vllm_log_counts": counts, "v3_attempted": t["attempted_in_v3"], "v3_logged": t["logged_in_v3"]}
            with open(out_path, "a") as f:
                f.write(json.dumps(row) + "\n")
            log(f"{rid} turn {t['turn']} rep {rep} workaround={workaround}: attempted {row['attempted']} "
                f"errors {row['errors']} logged {row['logged']} vllm {counts} {row['secs']} s")
    finally:
        handler.stop()


def worker(args) -> int:
    spec = json.loads(zlib.decompress(base64.b64decode(SPEC_B64)))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    out_path = out / "replay_results.jsonl"
    for rep in range(1, args.reps + 1):
        for rid in RUN_ORDER:
            replay(rid, spec[rid], rep, False, args, out_path)
    for rid in RUN_ORDER:
        replay(rid, spec[rid], 0, True, args, out_path)
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--worker", action="store_true")
    p.add_argument("--base-url", default=f"http://127.0.0.1:{PORT}/v1")
    p.add_argument("--model", default=SERVED)
    p.add_argument("--vllm-log", default=None)
    p.add_argument("--out", default=str(OUT))
    p.add_argument("--reps", type=int, default=REPS)
    a, _ = p.parse_known_args()
    return worker(a) if a.worker else bootstrap()


if __name__ == "__main__":
    sys.exit(main())
