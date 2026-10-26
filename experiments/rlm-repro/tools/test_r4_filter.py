"""Unit tests for the R4 stderr filter in kernel/run_rlm.py (synthetic stderr strings; no model, no network).

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/test_r4_filter.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

PURE = """Exception ignored in: <function _SelectorTransport.__del__ at 0x7f0000000000>
Traceback (most recent call last):
  File "/usr/lib/python3.12/asyncio/selector_events.py", line 873, in __del__
    self.close()
  File "/usr/lib/python3.12/asyncio/selector_events.py", line 864, in close
    self._loop.call_soon(self._call_connection_lost, None)
  File "/usr/lib/python3.12/asyncio/base_events.py", line 795, in call_soon
    self._check_closed()
  File "/usr/lib/python3.12/asyncio/base_events.py", line 541, in _check_closed
    raise RuntimeError('Event loop is closed')
RuntimeError: Event loop is closed"""
MIXED = """Traceback (most recent call last):
  File "<string>", line 3, in <module>
  File "/usr/lib/python3.12/asyncio/base_events.py", line 541, in _check_closed
    raise RuntimeError('Event loop is closed')
RuntimeError: Event loop is closed"""
REAL = """Traceback (most recent call last):
  File "<string>", line 2, in <module>
NameError: name 'foo' is not defined"""
OTHER = """Traceback (most recent call last):
  File "/usr/lib/python3.12/asyncio/base_events.py", line 541, in _check_closed
    raise RuntimeError('something else')
RuntimeError: something else"""
FRAGMENT = """  File "/usr/lib/python3.12/asyncio/base_events.py", line 541, in _check_closed
    raise RuntimeError('Event loop is closed')
RuntimeError: Event loop is closed"""

f = r.filter_eventloop_tracebacks
cases = [
    ("pure block (with 'Exception ignored in' header) -> removed", PURE + "\n", "", 1, 0),
    ("pure block without header -> removed", PURE.split("\n", 1)[1], "", 1, 0),
    ("two pure blocks -> both removed", PURE + "\n" + PURE + "\n", "", 2, 0),
    ("mixed frames (user code + asyncio) -> kept", MIXED, MIXED, 0, 1),
    ("real error only -> unchanged", REAL, REAL, 0, 0),
    ("other asyncio RuntimeError -> unchanged", OTHER, OTHER, 0, 0),
    ("message line without traceback -> kept", "RuntimeError: Event loop is closed", "RuntimeError: Event loop is closed", 0, 1),
    ("fragment without header -> kept", FRAGMENT, FRAGMENT, 0, 1),
    ("real error + separate pure block -> only the pure block removed, real error kept", REAL + "\n" + PURE, REAL, 1, 0),
    ("unrelated stderr -> unchanged", "warning: something\n", "warning: something\n", 0, 0),
]
fails = 0
for name, inp, exp_out, exp_removed, exp_kept in cases:
    out, removed, kept = f(inp)
    ok = out == exp_out and len(removed) == exp_removed and kept == exp_kept
    fails += not ok
    print(("PASS" if ok else "FAIL"), name, "" if ok else f"-> out={out!r} removed={len(removed)} kept={kept}")

# Wrapper: removal only when no sub-call failed during the code block; events logged.
from rlm.core.types import REPLResult
from rlm.environments.local_repl import LocalREPL

orig = LocalREPL.execute_code
for failed, exp_action in ((0, "removed"), (1, "kept")):
    def fake(self, code, failed=failed):
        r._SUBCALLS.append({"kind": "llm_query_batched", "n": 2, "failed": failed, "completed": 2 - failed})
        return REPLResult(stdout="", stderr=PURE + "\n", locals={})
    LocalREPL.execute_code = fake
    r._SUBCALLS.clear()
    with r.eventloop_stderr_filter(True) as events:
        res = LocalREPL.execute_code(None, "x = 1")
    ok = events and events[0]["action"] == exp_action and ((res.stderr == "") == (exp_action == "removed"))
    fails += not ok
    print(("PASS" if ok else "FAIL"), f"wrapper, failed sub-calls={failed} -> {exp_action}", events)
    LocalREPL.execute_code = orig
with r.eventloop_stderr_filter(False) as events:
    pass
ok = LocalREPL.execute_code is orig and events == []
fails += not ok
print(("PASS" if ok else "FAIL"), "wrapper disabled -> library method untouched")
print(f"{len(cases) + 3 - fails} passed, {fails} failed")
sys.exit(1 if fails else 0)
