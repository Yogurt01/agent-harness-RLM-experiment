"""Assemble kernel_replay/replay_vllm.py (single file) from replay_vllm_src.py + lock files + replay spec."""
import base64
import zlib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = (root / "kernel_replay/replay_vllm_src.py").read_text()
spec = (root / "kernel_replay/replay_spec.json").read_bytes()
for name in ("vllm-lock.txt", "rlm-lock.txt"):
    assert '"""' not in (root / "kernel" / name).read_text()
out = (src.replace("__VLLM_LOCK__", (root / "kernel/vllm-lock.txt").read_text())
          .replace("__RLM_LOCK__", (root / "kernel/rlm-lock.txt").read_text())
          .replace("__SPEC_B64__", base64.b64encode(zlib.compress(spec, 9)).decode()))
(root / "kernel_replay/replay_vllm.py").write_text(out)
print("kernel_replay/replay_vllm.py", len(out), "bytes")
