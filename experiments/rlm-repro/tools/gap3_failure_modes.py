"""Count small-model failure modes (gap 3) across run folders, from saved trajectories only.

Usage: python tools/gap3_failure_modes.py --shard <oolong validation-00003 parquet> outputs/v1 outputs/v2 outputs/v3 outputs/v4

Definitions (sub-call = a logged llm_query/llm_query_batched completion at depth 1):
- label/answer search: compare.py LABEL_SEARCH / ANSWER_SEARCH (string literal used as a search target).
- with input: prompt contains >=1 question text from the task's context (needle: >=1 haystack line),
  compared after lowercasing and dropping non-alphanumerics (questions are often reformatted, e.g. "BPH ?" -> "BPH?").
- instructed: prompt asks for a category/label (regex INSTR).
- bare input: with input but not instructed (e.g. the question alone -> the sub-model answers it).
- missing input: no input text, but the prompt refers to data it does not contain (regex REFERS).
- verbose reply: reply to an instructed single-question OOLONG prompt that is not exactly one label
  (or exactly "yes"/"no" when the prompt asks a yes/no question).
- failed sub-calls: attempted (runner instrumentation) minus logged (errors/timeouts are not logged).
- code as answer: final response starts with a ```repl block (default answer after the turn cap).
"""

import argparse
import importlib.util
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("compare", ROOT / "compare.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

LABELS = {"numeric value", "entity", "location", "description and abstract concept", "abbreviation", "human being"}
INSTR = re.compile(r"classif|categor|\blabel|one of (the|these)|answer type|type of answer|is the answer|most likely", re.I)
REFERS = re.compile(r"\bcontext\b|the following|\blines?\b|\btext\b|\bdata\b|\bquestions\b|\bdocument", re.I)


def squash(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def norm(s: str) -> str:
    return re.sub(r"[\s\"'`*.:]+", " ", s or "").strip().lower()


def oolong_questions_all(shard: str) -> dict[int, list[str]]:
    """Like compare.oolong_questions but keeps short questions (matching is done on squashed text)."""
    import pyarrow.parquet as pq

    out = {}
    for r in pq.read_table(shard, columns=["id", "context_window_text"]).to_pylist():
        out[r["id"]] = [ln.split("|| Instance:", 1)[1].strip() for ln in (r["context_window_text"] or "").splitlines()
                        if "|| Instance:" in ln]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--shard", required=True)
    a = ap.parse_args()
    questions_raw = oolong_questions_all(a.shard)
    needle = None
    agg = defaultdict(lambda: defaultdict(int))
    examples = defaultdict(list)
    for d in map(Path, a.dirs):
        for row in C.load_rows(d):
            if row.get("status") == "skipped_budget":
                continue
            key = (d.name, row["depth"])
            g = agg[key]
            g["runs"] += 1
            if row["task_id"] == "needle":
                needle = needle or C.needle_lines()
                pieces = [squash(x) for x in needle]
            else:
                pieces = [q for q in (squash(x) for x in questions_raw[int(row["task_id"].split("_")[1])]) if len(q) >= 6]
            iters = C.load_iters(d, row["run_id"])
            codes = [cb.get("code", "") for it in iters for cb in it.get("code_blocks", [])]
            calls = [c for it in iters for cb in it.get("code_blocks", []) for c in cb.get("result", {}).get("rlm_calls", [])]
            label = any(C.LABEL_SEARCH.search(c) for c in codes)
            answer = any(C.ANSWER_SEARCH.search(c) for c in codes)
            g["runs_label_search"] += label
            g["runs_label_or_answer_search"] += label or answer
            n_bare = n_missing = n_verbose = n_instr_single = 0
            for c in calls:
                p, r = str(c.get("prompt")), str(c.get("response"))
                ps = squash(p)
                has_in = any(q in ps for q in pieces)
                instr = bool(INSTR.search(p))
                if has_in and not instr:
                    n_bare += 1
                if not has_in and REFERS.search(p):
                    n_missing += 1
                    if len(examples[("missing", d.name)]) < 2:
                        examples[("missing", d.name)].append(f"{row['run_id']}: {p[:110]!r}")
                n_in = sum(q in ps for q in pieces)
                if row["task_id"] != "needle" and instr and n_in == 1:
                    n_instr_single += 1
                    yes_no = re.search(r"\byes\b", p, re.I) and re.search(r"\bno\b", p, re.I)
                    if not (norm(r) in LABELS or (yes_no and norm(r) in {"yes", "no"})):
                        n_verbose += 1
                        if len(examples[("verbose", d.name)]) < 2:
                            examples[("verbose", d.name)].append(f"{row['run_id']}: {r[:110]!r}")
            g["subcalls_logged"] += len(calls)
            g["subcalls_attempted"] += row.get("subcalls_attempted", 0) or 0
            g["subcalls_failed"] += max(0, (row.get("subcalls_attempted", 0) or 0) - len(calls)) if row["depth"] == 1 else 0
            g["runs_with_subcalls"] += bool(calls)
            g["prompts_bare_input"] += n_bare
            g["runs_bare_input"] += n_bare > 0
            g["prompts_missing_input"] += n_missing
            g["runs_missing_input"] += n_missing > 0
            g["instructed_single_q_prompts"] += n_instr_single
            g["verbose_replies"] += n_verbose
            g["runs_verbose"] += n_verbose > 0
            g["runs_failed_subcalls"] += (row["depth"] == 1 and (row.get("subcalls_attempted", 0) or 0) > len(calls))
            g["runs_code_as_answer"] += (row.get("response") or "").lstrip().startswith("```")
            g["runs_timeout"] += row.get("status") == "TimeoutExceededError"
            g["runs_overflow"] += "maximum context length" in (row.get("error") or "")
            g["runs_ran_out"] += row.get("ended_by") == "default_answer"
    cols = ["runs", "runs_label_search", "runs_label_or_answer_search", "runs_with_subcalls", "subcalls_attempted",
            "subcalls_logged", "subcalls_failed", "runs_failed_subcalls", "prompts_bare_input", "runs_bare_input",
            "prompts_missing_input", "runs_missing_input", "instructed_single_q_prompts", "verbose_replies",
            "runs_verbose", "runs_code_as_answer", "runs_ran_out", "runs_timeout", "runs_overflow"]
    print("| version | depth | " + " | ".join(cols) + " |")
    print("|" + "---|" * (len(cols) + 2))
    for (v, depth), g in sorted(agg.items()):
        print(f"| {v} | {depth} | " + " | ".join(str(g[c]) for c in cols) + " |")
    for k, ex in sorted(examples.items()):
        print(k, ex)


if __name__ == "__main__":
    main()
