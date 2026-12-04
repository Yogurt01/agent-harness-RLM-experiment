"""Build the runner of "Planner + harness executor" (registered 2026-12-04; docs/gap1-go-stop-rules.md, "Planner + harness
executor"). Local, no network, no push.

Source: the lh-a runner of Kaggle version 29 exactly as tools/lh_build.py builds it (pinned; the built text must have the
registered sha256 d46bb48d...). The labels are the codes of arm HL, taken from tools/hl_build.codes() (hl_build.py pinned;
the W0 seed-1001 replies of the full-coverage replay), one character per data line, keyed by the sha256 of the window's
unlabelled text; they exist only in the built runner. No context text, label name, question or reply is stored here.
Fixed text edits on that runner (each anchor must occur exactly once, else the build is refused); no library file is
edited (CLAUDE.md rule 3):
  A1  definitions before truncation_limit:
      - HA_PLANNER_PROMPT (fixed system prompt of the planner; no label name) and its sha256;
      - HA_CODES {window sha256: codes}; ha_label_set() (the fixed first-line rule of arm HL); ha_lines() (date and user
        of every data line, as tools/subcall_repeat_analysis.parse_lines);
      - ha_parse_plan(reply, labels) -> (status, plan): status "ok", "unparsable" (no JSON object with the keys
        "operation" and "labels"; a missing "users" means [] = all lines, decision 2 of 2026-12-04),
        "invalid" (unknown operation, a label outside the label set, a wrong number of labels, a user that is not digits)
        or "other" (operation "other");
      - ha_answer() (a copy of tools/subcall_repeat_analysis.answer_of for compare_two / argmax / argmin / count_one; ties
        give None) and ha_execute(context, plan): counts the HL labels of the in-scope lines ("unknown" counts for no
        label) and returns the answer;
      - ha_run_one(): one planner call (the same server, model, sampling and seed as the root; system = the planner
        prompt, user = the task's root prompt, i.e. the question and the instruction with the label set; no context),
        the plan, the executor, the response "Answer: <answer>" ("" without a plan or on a tie), the runner's score;
        a trajectory file with one record; one line per run in worker.log (statuses only).
  A2  run_one: depth 1 and arm HA -> return ha_run_one(...) before any RLM object is made.
  A3  the six arm-H sites (row arm, skipped row and run-id suffix in the worker loop; the helper switch, row arm and helper
      fields inside run_one, which arm HA never reaches after A2): arm HA (run ids end in _HA).
  A5  after the lh block: the ha block (HA_SESSION "ha-a", HA_TASKS = the 36 tasks with a counting rule, ha_session_phases());
      sets M8B_SESSION, PHASES, KAGGLE_BUDGET_S and LH_D1_ARMS = ["HA"].
Session "ha-a": arm HA on the 36 tasks x seeds 1-4 (144 runs), output "ha/".

Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha_build.py [ha-a] [--out <new folder>]
[--print-only] [--all]. No push without the project lead's approval.
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LH_BUILD_SHA256 = "9e559b809c1f46dd414c346fad546e35f6ca4cf299cf00fcdabc4fcf9554bee5"  # registered in 7f3d022
LH_A_SHA256 = "d46bb48d7b1ad7fe243fc92767dbc35ead8c8bb9b32a572eb26183edc6d7ce9a"  # version 29
HL_BUILD_SHA256 = "8e5cb64ced3c32e95ad1f98fc583ccbe4cea65ac1f42b177c77fd570faa828ab"  # registered in 92b9a5e
VARIANTS = ("ha-a",)
CAP_S = 2400  # tools/ha_cost.py
EXPECTED: dict[str, str] = {  # registered 2026-12-04
    "ha-a": "25bb313be1a51c645b3cc61224e0fde1c5ad90f9c4c87d84a9109321a7d4d45a",
}
HA_TASKS = [14000012, 14000013, 14000014, 14000016, 14000017, 14000018, 14000019, 14000020, 14000021, 14000023, 14000025,
            14000027, 14000028, 14000029, 14000031, 14000032, 14000033, 14000034, 14000035, 14000038, 14000039, 14000040,
            14000041, 14000042, 14000045, 14000046, 14000048, 14000049, 14000050, 14000051, 14000052, 14000053, 14000055,
            14000056, 14000057, 14000058]  # h40 without the 4 label_independent tasks; checked by test_ha.py
HA_PLANNER_PROMPT = """You plan how a program will answer a question about a long list of lines. Each line has a date, a user ID, a question and one label from a fixed label set. You do not see the lines: a program will count the labels and compute the answer from your plan.

Reply with exactly one JSON object and nothing else, with these three keys:
{"operation": "...", "labels": [...], "users": [...]}

"operation" is one of:
- "compare_two": the question asks whether one label is more common than, less common than, or the same frequency as another label. "labels" = [first label, second label], in the order the question names them.
- "argmax": the question asks which of several named labels is the most common. "labels" = those labels.
- "argmin": the question asks which of several named labels is the least common. "labels" = those labels.
- "count_one": the question asks how many lines have one label. "labels" = [that label].
- "other": any other question. "labels" = [].
Copy each label exactly as it is written in the label set of the task.
"users" = the user IDs (digits only, as strings) if the question counts only the lines of some users; [] if it counts all lines."""

A1_BLOCK = r'''# Planner + harness executor (registered 2026-12-04; tools/ha_build.py, edit A1). Arm HA (depth 1 by label, no RLM object):
# one planner call of the served model (fixed prompt; the task's root prompt, no context) returns a JSON plan; code
# counts arm HL's labels (stored as codes, one per data line, keyed by the sha256 of the window's unlabelled text) and
# computes the answer.
HA_PLANNER_PROMPT = __HA_PROMPT__
HA_PLANNER_SHA256 = __HA_PROMPT_SHA__
HA_CODES = __HA_CODES__
HA_OPS = ("compare_two", "argmax", "argmin", "count_one", "other")
HA_MARK = "|| Instance:"


def ha_label_set(text: str):
    """Label names in header order from the window's first line (arm HL's fixed rule, no gold), or None."""
    first = (text or "").split("\n", 1)[0]
    found = re.findall(r"(\d+) categories: ((?:'[^']*'(?:, )?)+)\.", first)
    if len(found) != 1:
        return None
    labs = re.findall(r"'([^']*)'", found[0][1])
    if int(found[0][0]) != len(labs) or len({l.lower() for l in labs}) != len(labs) or not all(l.strip() for l in labs):
        return None
    return labs


def ha_lines(text: str) -> list:
    """(date or None, user) of every data line, in order (as tools/subcall_repeat_analysis.parse_lines)."""
    out = []
    for l in text.splitlines():
        if HA_MARK not in l:
            continue
        head = l.split(HA_MARK, 1)[0]
        f = dict(p.split(":", 1) for p in [x.strip() for x in head.split("||")] if ":" in p)
        try:
            date = datetime.strptime(f.get("Date", "").strip(), "%b %d, %Y").date()
        except ValueError:
            date = None
        out.append((date, f.get("User", "").strip()))
    return out


def ha_parse_plan(reply, labels: list) -> tuple:
    """(status, plan or None). labels: the task's label set (any case)."""
    s = reply or ""
    a, b = s.find("{"), s.rfind("}")
    try:
        p = json.loads(s[a:b + 1]) if 0 <= a < b else None
    except (json.JSONDecodeError, ValueError):
        p = None
    if not isinstance(p, dict) or not {"operation", "labels"} <= set(p):
        return "unparsable", None
    op, labs, users = p["operation"], p["labels"], p.get("users", [])  # missing "users" = all lines (decision 2)
    if not isinstance(op, str) or op not in HA_OPS or not isinstance(labs, list) or not isinstance(users, list):
        return "invalid", None
    if op == "other":
        return "other", None
    low = {l.lower(): l for l in labels}
    labs = [str(x).strip().lower() for x in labs]
    need = {"compare_two": (2, 2), "count_one": (1, 1), "argmax": (2, len(low)), "argmin": (2, len(low))}[op]
    if any(x not in low for x in labs) or len(set(labs)) != len(labs) or not need[0] <= len(labs) <= need[1]:
        return "invalid", None
    us = [re.sub(r"\D", "", str(u)) for u in users]
    if any(not u for u in us):
        return "invalid", None
    return "ok", {"operation": op, "labels": labs, "users": sorted(set(us))}


def ha_answer(op: str, cands: list, pairs: list):
    """Copy of tools/subcall_repeat_analysis.answer_of for the four operations: pairs (user, label or None)."""
    cnt = Counter(l for _, l in pairs if l is not None)
    if op == "count_one":
        return str(cnt[cands[0]])
    if op == "compare_two":
        a, b = cnt[cands[0]], cnt[cands[1]]
        return "more common than" if a > b else "less common than" if a < b else "same frequency as"
    if op in ("argmax", "argmin"):
        vals = {lab: cnt[lab] for lab in cands}
        best = (max if op == "argmax" else min)(vals.values())
        top = [lab for lab, v in vals.items() if v == best]
        return top[0] if len(top) == 1 else None
    raise ValueError(op)


def ha_execute(text: str, plan: dict, codes_by_sha: dict | None = None) -> tuple:
    """(answer or None, fields). Labels: arm HL's codes of the window ("u" = unknown, counted for no label)."""
    import hashlib

    codes = (HA_CODES if codes_by_sha is None else codes_by_sha).get(hashlib.sha256(text.encode()).hexdigest())
    labs = ha_label_set(text)
    lines = ha_lines(text)
    if codes is None or labs is None or len(lines) != len(codes):
        return None, {"ha_label_ok": 0}
    canon = sorted(l.lower() for l in labs)
    pairs = [(u, None if c == "u" else canon[int(c)]) for (d, u), c in zip(lines, codes)
             if not plan["users"] or u in plan["users"]]
    return ha_answer(plan["operation"], plan["labels"], pairs), {"ha_label_ok": 1, "ha_in_scope_lines": len(pairs)}


def ha_run_one(task: dict, args, out: Path, seed, tag: str, limit: int) -> dict:
    """One HA run: planner call, plan, executor, score. Counts and codes only in the row and the log."""
    import hashlib
    from openai import OpenAI

    run_id = f"{task['task_id']}_d1{tag}"
    row = {"run_id": run_id, "task_id": task["task_id"], "kind": task["kind"], "depth": 1, "trunc_limit": limit, "model": args.model,
           "gold": task["gold"], "context_chars": task["context_chars"], "answer_type": task.get("answer_type"),
           "status": "ok", "response": None, "score": 0.0, "seed": seed, "arm": "HA", "depth1_patches": args.depth1_patches,
           "subcalls_attempted": 0, "subcalls_completed": 0, "subcalls_failed": 0, "subcalls_blocked": 0,
           "iterations": 1, "ended_by": "answer_ready", "context_len_tokens": task.get("context_len_tokens")}
    t0 = time.time()
    if hashlib.sha256(HA_PLANNER_PROMPT.encode()).hexdigest() != HA_PLANNER_SHA256:
        raise RuntimeError("arm HA: planner prompt differs from the registered one")
    labels = ha_label_set(task["prompt"]) or []
    reply, plan, status, ans = None, None, "no_reply", None
    try:
        kw = {"default_headers": {"Connection": "close"}} if args.depth1_patches else {}
        client = OpenAI(base_url=args.base_url, api_key="EMPTY", timeout=CLIENT_TIMEOUT_S, **kw)
        r = client.chat.completions.create(
            model=args.model, messages=[{"role": "system", "content": HA_PLANNER_PROMPT},
                                        {"role": "user", "content": task["root_prompt"]}],
            temperature=0.7, top_p=0.8, max_tokens=args.root_max_tokens, **({"seed": seed} if seed is not None else {}),
            extra_body={"top_k": 20, "chat_template_kwargs": {"enable_thinking": False}})
        reply = r.choices[0].message.content
        row.update(planner_prompt_tokens=r.usage.prompt_tokens if r.usage else None,
                   planner_completion_tokens=r.usage.completion_tokens if r.usage else None,
                   planner_finish_reason=r.choices[0].finish_reason)
        status, plan = ha_parse_plan(reply, labels)
    except Exception as e:
        row["status"] = type(e).__name__
        row["error"] = str(e)[:2000]
    fields = {"ha_label_ok": int(bool(HA_CODES.get(hashlib.sha256(task["prompt"].encode()).hexdigest())))}
    if plan is not None:
        ans, fields = ha_execute(task["prompt"], plan)
    canon = sorted(l.lower() for l in labels)
    row.update(fields, plan_status=status, plan_operation=plan["operation"] if plan else None,
               plan_label_codes=[canon.index(l) for l in plan["labels"]] if plan else None,
               plan_users=plan["users"] if plan else None,
               ha_answer_status="no_plan" if plan is None else "tie" if ans is None else "ok")
    if row["ha_label_ok"] != 1 and row["status"] == "ok":
        row.update(status="infra_error", infra_error="arm HA: window not among the labelled windows")
    row["response"] = "" if ans is None else f"Answer: {ans}"
    row["score"] = oolong_synth_score(task["datapoint"], row["response"])
    row["wall_secs"] = round(time.time() - t0, 1)
    tdir = out / "trajectories" / run_id
    tdir.mkdir(parents=True, exist_ok=True)
    with open(tdir / "ha.jsonl", "w") as f:
        f.write(json.dumps({"iteration": 1, "planner_reply": reply, "plan_status": status, "plan": plan,
                            "response": row["response"]}) + "\n")
    log(f"planner check: status={row['status']} plan={status} answer={row['ha_answer_status']} "
        f"label_ok={row['ha_label_ok']}", out / "worker.log")
    return row


'''
H1_ANCHOR = "@contextmanager\ndef truncation_limit(limit: int):\n"
A2_ANCHOR = '    from rlm import RLM\n    from rlm.logger import RLMLogger\n\n    run_id = f"{task[\'task_id\']}_d{depth}{tag}"\n'
A2_INSERT = ('    if depth == 1 and arm == "HA":  # planner + harness executor (edit A2): no RLM object\n'
             '        return ha_run_one(task, args, out, seed, tag, limit)\n')
A3_OLD, A3_NEW, A3_COUNT = 'arm == "H"', 'arm == "HA"', 6
A5_ANCHOR = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = lh_session_phases(LH_SESSION)\n"
A5_BLOCK = '''
# Planner + harness executor (registered 2026-12-04; tools/ha_build.py, edit A5). Replaces the lh phases: arm HA on the 36
# tasks with a counting rule x seeds 1-4; output ha/.
HA_SESSION = "ha-a"
HA_TASKS = __TASKS__


def ha_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    """(PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS) of the planner + harness executor session."""
    if session != "ha-a":
        raise ValueError(f"unknown HA_SESSION {session!r}")
    if len(HA_TASKS) != 36 or not set(HA_TASKS) <= set(TASK_SETS["h40"]):
        raise ValueError("HA_TASKS is not 36 tasks of h40")
    only = [f"oolong_{t}_d1_L20000_s{s}_HA" for t in sorted(HA_TASKS) for s in (1, 2, 3, 4)]
    return [{"out": "ha", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "L", "task_set": "h40",
             "no_score": False, "only": only, "reserve_s": 0}], __CAP__, ["HA"]


M8B_SESSION = HA_SESSION
PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = ha_session_phases(HA_SESSION)
'''


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def load_pinned(name, digest):
    path = os.path.join(HERE, f"{name}.py")
    if sha(open(path, "rb").read()) != digest:
        raise SystemExit(f"tools/{name}.py differs from the registered file (exit 4)")
    return load(name, path)


def codes() -> dict:
    return load_pinned("hl_build", HL_BUILD_SHA256).codes()


def build_text(variant: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    t = load_pinned("lh_build", LH_BUILD_SHA256).build_text("lh-a")
    if sha(t) != LH_A_SHA256:
        raise SystemExit("the lh-a runner differs from version 29's kernel (exit 4)")
    a1 = (A1_BLOCK.replace("__HA_PROMPT__", json.dumps(HA_PLANNER_PROMPT)).replace("__HA_PROMPT_SHA__", json.dumps(sha(HA_PLANNER_PROMPT)))
          .replace("__HA_CODES__", json.dumps(dict(sorted(codes().items())))))
    for old, new in ((H1_ANCHOR, a1 + H1_ANCHOR), (A2_ANCHOR, A2_INSERT + A2_ANCHOR)):
        if t.count(old) != 1:
            raise ValueError(f"anchor occurs {t.count(old)} times, not once: {old[:60]!r}")
        t = t.replace(old, new)
    if t.count(A3_OLD) != A3_COUNT:
        raise ValueError(f"{A3_OLD!r} occurs {t.count(A3_OLD)} times, not {A3_COUNT}")
    t = t.replace(A3_OLD, A3_NEW)
    if t.count(A5_ANCHOR) != 1:
        raise ValueError("the lh PHASES line is not unique")
    t = t.replace(A5_ANCHOR, A5_ANCHOR + A5_BLOCK.replace("__TASKS__", json.dumps(HA_TASKS)).replace("__CAP__", str(CAP_S)))
    line = '\nHA_SESSION = "ha-a"\n'
    if t.count(line) != 1:
        raise ValueError("the HA_SESSION line is not unique")
    t = t.replace(line, f'\nHA_SESSION = "{variant}"\n')
    if "\nfrom collections import Counter" not in t and "\nimport collections" not in t:
        t = t.replace("\nimport traceback\n", "\nimport traceback\nfrom collections import Counter\n", 1)
    compile(t, "run_rlm.py", "exec")
    return t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="ha-a")
    ap.add_argument("--out")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        for v in VARIANTS:
            b = build_text(v).encode()
            print(v, sha(b), len(b), "bytes, cap", CAP_S)
        print(f"planner prompt {len(HA_PLANNER_PROMPT)} characters, sha256 {sha(HA_PLANNER_PROMPT)}; tasks {len(HA_TASKS)}")
        return 0
    data = build_text(a.variant).encode()
    h = sha(data)
    if EXPECTED.get(a.variant) != h and not a.print_only:
        print(f"sha256 {h} differs from the pinned {EXPECTED.get(a.variant)}")
        return 4
    if a.out:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}")
            return 2
        meta = load_pinned("lh_build", LH_BUILD_SHA256).load_kb_build().load_cb_build().source_metadata()
        os.makedirs(a.out)
        open(os.path.join(a.out, "run_rlm.py"), "wb").write(data)
        with open(os.path.join(a.out, "kernel-metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
    print(f"variant {a.variant}: sha256 {h}, {len(data)} bytes, cap {CAP_S} s" + (f", written to {a.out}/" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
