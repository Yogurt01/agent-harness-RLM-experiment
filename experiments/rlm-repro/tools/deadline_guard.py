"""Per-task wall-clock guard for d1 runners (ordered by the project lead on 2026-12-13; LOG.md "Deadline guard").

Why: the library checks `max_timeout` only between turns (rlm/core/rlm.py, `_check_timeout` before each iteration), so a
code block that keeps calling sub-calls is never stopped (OOLONG-Pairs run pairs_06 seed 1: about 4.4 h, 119,486 requests;
G's d1 run of 10,477 s). From 2026-12-13 every d1 baseline runner carries this guard; earlier d1 results are unchanged.

What it does (runtime patches inside run_one only; no library file is edited; every patch is restored on exit):
  * The deadline is `--task-timeout` (900 s) after the start of `RLM.completion`; the library's own `max_timeout` is set
    to None so that one rule decides (edit G2).
  * Checks: at the start of every turn (`RLM._completion_turn`), at the start of every code block
    (`LocalREPL.execute_code`), before and after every sub-call request (`send_lm_request`, `send_lm_request_batched`
    as bound in rlm.environments.local_repl), and around the root call (`LMHandler.completion`, run in a helper thread
    and abandoned at deadline + GUARD_CALL_GRACE_S). The socket timeout of a sub-call request is bounded by the time left
    + GUARD_CALL_GRACE_S (only binds in the last GUARD_CALL_GRACE_S + 300 s of a task).
  * While a code block runs after the deadline, a watchdog thread raises TaskDeadline in the run's thread every
    GUARD_POKE_S (PyThreadState_SetAsyncExc); TaskDeadline is a BaseException, so `except Exception` in model code or in
    the library does not catch it. A bare `except:` can catch it; then the pokes go on.
  * Hard stop: if the run has not stopped GUARD_HARD_GRACE_S after the deadline (a bare `except:` loop, or a long C call
    such as time.sleep or a regex, which async exceptions cannot interrupt), the watchdog itself takes the default answer,
    appends the run's row to results.jsonl, logs it and restarts the worker process (os.execv with the same argv); the
    restarted worker skips every run already in results.jsonl (resume_state).
  * On a stop the run ends with status "timeout"; its answer is the library's default answer (`RLM._default_answer`, one
    more root call on the history up to the last finished turn, as when the turns run out); scoring follows the task's
    rule. The default answer is taken after the stop and is timed separately (guard_default_answer_s).
  * Sub-call cap GUARD_SUBCALL_CAP: recorded only (count of prompts sent and the time the cap was passed), never enforced.
Row fields (all runs): guard_on, guard_timeout_s, guard_stop (None, "turn_start", "block_start", "subcall", "poke",
"root_call", "hard"), guard_stop_lag_s (seconds from the deadline to the stop), guard_pokes, guard_default_answer_s,
guard_subcalls_sent, guard_subcall_cap, guard_cap_exceeded, guard_cap_exceeded_at_s; hard stops also
guard_worker_restarted = True and score None (scored offline).

apply(text) inserts the guard into a runner text built on kernel/run_rlm.py (edits G1-G4; each anchor must occur exactly
once, else Fail). Tests: tools/test_deadline_guard.py.
"""

G1_ANCHOR = "def run_one(task: dict, depth: int, args, out: Path, limit: int = REPL_TRUNCATION_CHARS,\n"
G2_OLD = "        max_timeout=args.task_timeout,\n"
G2_NEW = "        max_timeout=None if TASK_GUARD_ON else args.task_timeout,  # deadline guard (tools/deadline_guard.py, G2)\n"
G3_OLD = '''        rlm = RLM(**kwargs)
        try:
            res = rlm.completion(task["prompt"], root_prompt=task["root_prompt"])
            row["response"] = res.response
            row["usage"] = res.usage_summary.to_dict() if res.usage_summary else None
        except Exception as e:
'''
G3_NEW = '''        rlm = RLM(**kwargs)
        guard = TaskGuard(args.task_timeout, row, out, calls, logger, limit, t0) if TASK_GUARD_ON else None  # G3
        try:
            with guard or nullcontext():
                res = rlm.completion(task["prompt"], root_prompt=task["root_prompt"])
            row["response"] = res.response
            row["usage"] = res.usage_summary.to_dict() if res.usage_summary else None
        except TaskTimedOut as e:  # G3: stopped by the deadline guard; answer = the library's default answer
            row["status"] = "timeout"
            row["response"] = e.answer
            row["usage"] = e.usage
            row["error"] = f"deadline guard: {e.where}" + (f"; default answer failed: {e.err}" if e.err else "")
        except Exception as e:
'''
G4_OLD = '    row["eventloop_tracebacks_removed"] = sum(e["action"] == "removed" for e in row["stderr_filter_events"])\n'
G4_NEW = '    if TASK_GUARD_ON:  # G4\n        row.update(guard.fields())\n' + G4_OLD

GUARD_BLOCK = '''
# Deadline guard (tools/deadline_guard.py, edit G1; ordered 2026-12-13): the 900 s task limit is enforced inside running
# code blocks too (turn start, block start, every sub-call request, the root call, a watchdog that interrupts the block,
# and a hard stop that writes the row and restarts the worker). Runtime patches only; the library is not edited.
TASK_GUARD_ON = True
GUARD_CALL_GRACE_S = 5.0     # a root call or sub-call request in flight may end this long after the deadline
GUARD_POKE_S = 0.005         # interval of the watchdog's interrupts while a block runs after the deadline
GUARD_HARD_GRACE_S = 20.0    # no stop this long after the deadline -> hard stop (row written, worker restarted)
GUARD_SUBCALL_CAP = 2000     # recorded only (count and time passed), never enforced


class TaskDeadline(BaseException):
    """Raised in the run's thread when the task's time is over (not an Exception: `except Exception` passes it on)."""


class TaskTimedOut(BaseException):
    """Ends RLM.completion after a guard stop; carries the default answer and the usage summary."""

    def __init__(self, answer, usage, where, err=None):
        super().__init__(where)
        self.answer, self.usage, self.where, self.err = answer, usage, where, err


def _guard_async_raise(tid: int, exc) -> None:
    import ctypes
    ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(tid), ctypes.py_object(exc) if exc is not None else None)


class TaskGuard:
    def __init__(self, timeout_s, row, out, calls, logger, limit, wall0):
        self.timeout_s, self.row, self.out, self.calls = float(timeout_s), row, Path(out), calls
        self.logger, self.limit, self.wall0 = logger, limit, wall0
        self.lock = threading.Lock()
        self.done = threading.Event()
        self.in_block = self.halted = False
        self.rlm = self.handler = self.history = None
        self.stop_where = self.stop_lag = self.default_answer_s = self.cap_at = None
        self.pokes = self.sent = 0

    # ---- state
    def expired(self) -> bool:
        return time.monotonic() >= self.deadline

    def check(self, where: str) -> None:
        if self.expired():
            raise TaskDeadline(where)

    def count(self, n: int) -> None:
        self.sent += n
        if self.cap_at is None and self.sent > GUARD_SUBCALL_CAP:
            self.cap_at = round(time.monotonic() - self.t0, 1)

    def claim(self, where: str) -> bool:
        """First stop wins (the run's thread or the watchdog's hard stop); stops the interrupts."""
        with self.lock:
            if self.halted:
                return False
            self.halted, self.in_block = True, False
            self.stop_where, self.stop_lag = where, round(time.monotonic() - self.deadline, 3)
            _guard_async_raise(self.main, None)
            return True

    def fields(self) -> dict:
        return {"guard_on": True, "guard_timeout_s": self.timeout_s, "guard_stop": self.stop_where,
                "guard_stop_lag_s": self.stop_lag, "guard_pokes": self.pokes,
                "guard_default_answer_s": self.default_answer_s, "guard_subcalls_sent": self.sent,
                "guard_subcall_cap": GUARD_SUBCALL_CAP, "guard_cap_exceeded": self.cap_at is not None,
                "guard_cap_exceeded_at_s": self.cap_at}

    def default_answer(self):
        """The library's default answer on the history up to the last finished turn; (answer, usage, error)."""
        hist = list(self.history or [])
        if hist and isinstance(hist[-1], dict) and hist[-1].get("role") == "user":
            hist = hist[:-1]  # the user message of the turn that did not finish
        t = time.monotonic()
        try:
            ans = self.rlm._default_answer(hist, self.handler)
            u = self.handler.get_usage_summary()
            return ans, (u.to_dict() if u else None), None
        except Exception as e:
            return None, None, f"{type(e).__name__}: {e}"[:500]
        finally:
            self.default_answer_s = round(time.monotonic() - t, 1)

    # ---- patches
    def __enter__(self):
        import rlm.environments.local_repl as lr
        from rlm.core.lm_handler import LMHandler
        from rlm.core.rlm import RLM as _RLM
        from rlm.environments.local_repl import LocalREPL

        g = self
        g.main = threading.get_ident()
        g.t0 = time.monotonic()
        g.deadline = g.t0 + g.timeout_s
        g._orig = (_RLM._completion_turn, LocalREPL.execute_code, LMHandler.completion,
                   lr.send_lm_request, lr.send_lm_request_batched)
        o_turn, o_exec, o_root, o_single, o_batched = g._orig
        default_socket = SUBCALL_SOCKET_TIMEOUT_S if R9_ON else 300

        def turn(rlm_self, prompt, lm_handler, environment):
            g.rlm, g.handler, g.history = rlm_self, lm_handler, prompt
            try:
                g.check("turn_start")
                return o_turn(rlm_self, prompt, lm_handler, environment)
            except TaskDeadline as e:
                where = e.args[0] if e.args else "poke"
                while True:  # an interrupt may still land before the claim stops them; retry until claimed
                    try:
                        won = g.claim(where)
                        break
                    except TaskDeadline:
                        continue
                if not won:
                    while True:  # the watchdog's hard stop owns the run; it restarts the worker
                        time.sleep(1)
                ans, usage, err = g.default_answer()
                raise TaskTimedOut(ans, usage, g.stop_where, err) from None

        def block(env_self, code):
            with g.lock:
                if not g.halted and g.expired():
                    raise TaskDeadline("block_start")
                g.in_block = True
            try:
                return o_exec(env_self, code)
            finally:
                with g.lock:
                    g.in_block = False
                    _guard_async_raise(g.main, None)

        def root(h_self, prompt, model=None):
            if g.halted or threading.get_ident() != g.main:
                return o_root(h_self, prompt, model)
            box = {}

            def call():
                try:
                    box["r"] = o_root(h_self, prompt, model)
                except BaseException as e:
                    box["e"] = e

            th = threading.Thread(target=call, daemon=True)
            th.start()
            th.join(max(0.0, g.deadline - time.monotonic()) + GUARD_CALL_GRACE_S)
            if th.is_alive():
                raise TaskDeadline("root_call")
            if "e" in box:
                raise box["e"]
            return box["r"]

        def bound(timeout):
            base = default_socket if timeout is None else timeout
            return max(1.0, min(float(base), g.deadline - time.monotonic() + GUARD_CALL_GRACE_S))

        def single(address, request, timeout=None, depth=None):
            if not g.halted:
                g.check("subcall")
            g.count(1)
            r = o_single(address, request, timeout=bound(timeout), depth=depth)
            if not g.halted:
                g.check("subcall")
            return r

        def batched(address, prompts, model=None, timeout=None, depth=0):
            if not g.halted:
                g.check("subcall")
            g.count(len(prompts))
            r = o_batched(address, prompts, model=model, timeout=bound(timeout), depth=depth)
            if not g.halted:
                g.check("subcall")
            return r

        _RLM._completion_turn, LocalREPL.execute_code, LMHandler.completion = turn, block, root
        lr.send_lm_request, lr.send_lm_request_batched = single, batched
        g.thread = threading.Thread(target=g.watch, daemon=True)
        g.thread.start()
        return g

    def __exit__(self, *exc):
        import rlm.environments.local_repl as lr
        from rlm.core.lm_handler import LMHandler
        from rlm.core.rlm import RLM as _RLM
        from rlm.environments.local_repl import LocalREPL

        self.done.set()
        with self.lock:
            self.in_block = False
            _guard_async_raise(self.main, None)
        (_RLM._completion_turn, LocalREPL.execute_code, LMHandler.completion,
         lr.send_lm_request, lr.send_lm_request_batched) = self._orig
        self.thread.join(5)
        return False

    # ---- watchdog
    def watch(self) -> None:
        while not self.done.wait(max(0.0, min(0.5, self.deadline - time.monotonic()))):
            if self.expired():
                break
        hard_at = self.deadline + GUARD_HARD_GRACE_S
        while not self.done.is_set():
            with self.lock:
                if self.halted:
                    return
                if self.in_block:
                    _guard_async_raise(self.main, TaskDeadline)
                    self.pokes += 1
            if time.monotonic() >= hard_at:
                self.hard()
                return
            self.done.wait(GUARD_POKE_S)

    def hard(self) -> None:
        """No stop GUARD_HARD_GRACE_S after the deadline: default answer, row, worker restart."""
        if not self.claim("hard"):
            return
        ans, usage, err = (None, None, "no finished turn") if self.rlm is None else self.default_answer()
        row = dict(self.row)
        recs = list(self.calls)
        row.update(status="timeout", response=ans, usage=usage, score=None, subcall_records=recs,
                   error="deadline guard: hard" + (f"; default answer failed: {err}" if err else ""),
                   wall_secs=round(time.time() - self.wall0, 1), guard_worker_restarted=True,
                   subcalls_attempted=sum(c["n"] for c in recs), subcalls_completed=sum(c.get("completed", 0) for c in recs),
                   subcalls_failed=sum(c.get("failed", 0) for c in recs))
        try:
            traj = self.logger.get_trajectory() if self.logger else None
            row.update(trajectory_stats(traj, self.limit))
            row.update(think_tag_counts(traj))
        except Exception as e:
            row["guard_stats_error"] = f"{type(e).__name__}: {e}"[:300]
        row.update(self.fields())
        with open(self.out / "results.jsonl", "a") as f:
            f.write(json.dumps(row) + "\\n")
        log(f"done {row['run_id']}: status=timeout guard=hard lag={self.stop_lag} secs={row['wall_secs']} "
            f"subcalls={row['subcalls_attempted']}; restarting the worker", self.out / "worker.log")
        sys.stdout.flush()
        sys.stderr.flush()
        os.execv(sys.executable, sys.orig_argv)

'''


class Fail(Exception):
    pass


def apply(text: str) -> str:
    """Insert the guard (G1-G4) into a runner text; each anchor must occur exactly once."""
    for old, new in ((G1_ANCHOR, GUARD_BLOCK + "\n" + G1_ANCHOR), (G2_OLD, G2_NEW), (G3_OLD, G3_NEW), (G4_OLD, G4_NEW)):
        if text.count(old) != 1:
            raise Fail(f"deadline guard: anchor occurs {text.count(old)} times, not once: {old[:60]!r}")
        text = text.replace(old, new, 1)
    for name in ("import threading", "import json", "import os", "import sys", "import time", "nullcontext"):
        if name not in text:
            raise Fail(f"deadline guard: the runner lacks {name}")
    return text
