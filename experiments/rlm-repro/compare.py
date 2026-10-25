"""Post-hoc metrics for a Kaggle output folder (same definitions for every run version).

Usage:
  python compare.py outputs/v2 --shard <oolong validation-00003 parquet> --tokenizer <Qwen3 tokenizer.json>
                    [--csv outputs/v2/metrics.csv] [--digest outputs/v2/digest.md] [--ids 14000046,...]

Per run: score, turns, ran out of turns, sub-calls made / with input text, "Label:" search,
20K stdout-limit hits, context overflow, and tokens counted from the trajectory text with the
Qwen3 tokenizer (message contents only, no chat-template tokens -> slight undercount).
"""

import argparse
import csv
import importlib.util
import json
import re
from pathlib import Path

TRUNC = 20000  # rlm/utils/parsing.py:26

# A string literal that starts with "label" (optionally "label:") used as a search target:
# `'Label:' in line`, `line.split('Label:')`, `.find("label:")`, `"label: abbreviation" in line`, ...
def _search_target(word: str) -> re.Pattern:
    """A string literal starting with `word` used as a search target, e.g. `'Label:' in line`,
    `line.split('Label:')`, `.find("label:")`, `"label: abbreviation" in line`."""
    lit = rf"""r?['"]\s*{word}\b[^'"\n]*['"]"""
    return re.compile(
        rf"{lit}\s+(not\s+)?in\b|\.(split|find|rfind|index|count|startswith|endswith)\(\s*{lit}"
        rf"|re\.(search|findall|finditer|match|compile|split)\(\s*{lit}",
        re.IGNORECASE,
    )


LABEL_SEARCH = _search_target("label")
ANSWER_SEARCH = _search_target("answer")  # the context has no "Answer:" annotations either


def load_rows(d: Path) -> list[dict]:
    return [json.loads(line) for line in open(d / "results.jsonl")]


def load_iters(d: Path, run_id: str) -> list[dict]:
    files = sorted((d / "trajectories" / run_id).glob("*.jsonl"))
    if not files:
        return []
    out = []
    for line in open(files[0]):
        rec = json.loads(line)
        if rec.get("type") != "metadata":
            out.append(rec)
    return out


def oolong_questions(shard: str) -> dict[int, list[str]]:
    """id -> question texts of the data lines in that task's context (the 'input text')."""
    import pyarrow.parquet as pq

    out = {}
    for r in pq.read_table(shard, columns=["id", "context_window_text"]).to_pylist():
        qs = []
        for line in (r["context_window_text"] or "").splitlines():
            if "|| Instance:" in line:
                q = line.split("|| Instance:", 1)[1].strip()
                if len(q) >= 15:
                    qs.append(q)
        out[r["id"]] = qs
    return out


def needle_lines() -> list[str]:
    spec = importlib.util.spec_from_file_location("runner", Path(__file__).parent / "kernel" / "run_rlm.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    t = mod.make_needle_task()
    return [ln for ln in t["prompt"].splitlines()[2:] if len(ln) >= 60]


def contains_input(prompt: str, pieces: list[str]) -> bool:
    return any(p in prompt for p in pieces)


def metrics(d: Path, row: dict, questions: dict, needle: list[str] | None, tok) -> dict:
    run_id = row["run_id"]
    iters = load_iters(d, run_id)
    m = {"run_id": run_id, "task_id": row["task_id"], "depth": row["depth"], "status": row.get("status"),
         "trunc_limit": row.get("trunc_limit", TRUNC), "seed": row.get("seed"),
         "score": row.get("score", 0.0), "answer_type": row.get("answer_type"), "gold": row.get("gold"),
         "response": (row.get("response") or "")[:120]}
    if row.get("status") == "skipped_budget":
        m["skipped"] = True
        return m
    pieces = needle if row["task_id"] == "needle" else questions.get(int(row["task_id"].split("_")[1]), [])

    turns = len(iters)  # root LM calls, incl. the extra _default_answer call
    ended_default = bool(iters) and not iters[-1].get("code_blocks") and iters[-1].get("final_answer") is not None \
        and not any(cb.get("result", {}).get("final_answer") for it in iters for cb in it.get("code_blocks", []))
    sub_prompts, sub_pairs, label_hits, answer_hits = [], [], 0, 0
    # exact formatted-output lengths were measured in the runner (format_execution_result)
    trunc_blocks, max_out = row.get("blocks_over_trunc", 0), row.get("max_block_output_chars", 0)
    for it in iters:
        for cb in it.get("code_blocks", []):
            res = cb.get("result", {})
            if LABEL_SEARCH.search(cb.get("code", "")):
                label_hits += 1
            if ANSWER_SEARCH.search(cb.get("code", "")):
                answer_hits += 1
            for c in res.get("rlm_calls", []):
                sub_prompts.append(str(c.get("prompt")))
                sub_pairs.append((str(c.get("prompt")), str(c.get("response"))))
    for rec in row.get("subcall_records", []):  # depth 0: blocked calls are not in the trajectory
        if rec.get("blocked"):
            sub_prompts += rec.get("prompts", []) or [""] * rec["n"]

    m.update({
        "turns": turns,
        "ran_out_of_turns": ended_default,
        "subcalls": len(sub_prompts),
        "subcalls_blocked": row.get("subcalls_blocked", 0),
        "subcalls_with_input": sum(contains_input(p, pieces) for p in sub_prompts),
        "label_search_blocks": label_hits,
        "label_search": label_hits > 0,
        "answer_search": answer_hits > 0,
        "trunc_blocks": trunc_blocks,
        "hit_20k_limit": trunc_blocks > 0,
        "max_block_out_chars": max_out,
        "context_overflow": "maximum context length" in (row.get("error") or ""),
        "timed_out": row.get("status") == "TimeoutExceededError",
        "error": (row.get("error") or "")[:160],
        "secs": row.get("wall_secs"),
    })
    # characters printed per turn (formatted REPL output before truncation) and shown to the model
    turns_out = row.get("turn_outputs")
    if turns_out is None:  # v1-v3: reconstruct from the trajectory
        from rlm.core.types import REPLResult
        from rlm.utils.parsing import format_execution_result

        lim = m["trunc_limit"]
        turns_out = []
        for it in iters:
            if not it.get("code_blocks"):
                continue
            lens = [len(format_execution_result(REPLResult(cb["result"].get("stdout", ""), cb["result"].get("stderr", ""),
                                                           cb["result"].get("locals", {})))) for cb in it["code_blocks"]]
            turns_out.append({"block_chars": lens, "truncated": [n > lim for n in lens]})
    printed = [sum(t["block_chars"]) for t in turns_out]
    m.update({
        "turns_with_output": len(turns_out),
        "turns_truncated": sum(any(t["truncated"]) for t in turns_out),
        "blocks_truncated": sum(sum(t["truncated"]) for t in turns_out),
        "mean_chars_printed_per_turn": round(sum(printed) / len(printed), 1) if printed else 0,
        "max_chars_printed_turn": max(printed) if printed else 0,
        "mean_chars_shown_per_turn": round(sum(t.get("shown_chars", 0) for t in turns_out) / len(turns_out), 1)
        if turns_out and "shown_chars" in turns_out[0] else None,
    })
    if tok is not None:
        enc = lambda s: len(tok.encode(s or "").ids)  # noqa: E731
        root_in = sum(enc(msg.get("content", "")) for it in iters for msg in (it.get("prompt") or []))
        root_out = sum(enc(it.get("response")) for it in iters if it.get("code_blocks") or it.get("response"))
        m.update({"tok_root_in": root_in, "tok_root_out": root_out,
                  "tok_sub_in": sum(enc(p) for p, _ in sub_pairs),
                  "tok_sub_out": sum(enc(r) for _, r in sub_pairs)})
    return m


def summarize(ms: list[dict], ids: list[str] | None = None) -> str:
    lines = []
    keys = sorted({(m["depth"], m.get("trunc_limit") or TRUNC, m.get("seed") or 0) for m in ms})
    for depth, lim, seed in keys:
        g = [m for m in ms if (m["depth"], m.get("trunc_limit") or TRUNC, m.get("seed") or 0) == (depth, lim, seed)
             and not m.get("skipped") and (ids is None or m["task_id"] in ids)]
        if not g:
            continue
        n = len(g)
        mean = 100 * sum(m["score"] for m in g) / n
        exact = sum(m["score"] == 1.0 for m in g)
        lines.append(
            f"depth {depth} limit {lim} seed {seed}: n={n} mean={mean:.1f} exact={exact}/{n} "
            f"turns={sum(m['turns'] for m in g) / n:.1f} ran_out={sum(m['ran_out_of_turns'] for m in g)} "
            f"timeouts={sum(m['timed_out'] for m in g)} runs_truncated={sum(m['turns_truncated'] > 0 for m in g)} "
            f"turns_truncated={sum(m['turns_truncated'] for m in g)} "
            f"chars/turn={sum(m['mean_chars_printed_per_turn'] for m in g) / n:.0f} "
            f"subcalls={sum(m['subcalls'] for m in g)} with_input={sum(m['subcalls_with_input'] for m in g)} "
            f"label_search_runs={sum(m['label_search'] for m in g)} answer_search_runs={sum(m['answer_search'] for m in g)} "
            f"overflow={sum(m['context_overflow'] for m in g)} errors={sum(m['status'] != 'ok' for m in g)}"
            + (f" tokens root_in={sum(m['tok_root_in'] for m in g)} root_out={sum(m['tok_root_out'] for m in g)}"
               f" sub_in={sum(m['tok_sub_in'] for m in g)} sub_out={sum(m['tok_sub_out'] for m in g)}"
               if "tok_root_in" in g[0] else ""))
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--shard", required=True)
    ap.add_argument("--tokenizer")
    ap.add_argument("--csv")
    ap.add_argument("--ids", help="comma-separated task_ids for a subset summary")
    a = ap.parse_args()
    d = Path(a.dir)
    tok = None
    if a.tokenizer:
        from tokenizers import Tokenizer

        tok = Tokenizer.from_file(a.tokenizer)
    rows = load_rows(d)
    questions = oolong_questions(a.shard)
    needle = needle_lines() if any(r["task_id"] == "needle" for r in rows) else None
    ms = [metrics(d, r, questions, needle, tok) for r in rows]
    if a.csv:
        keys = sorted({k for m in ms for k in m}, key=lambda k: list(ms[0]).index(k) if k in ms[0] else 99)
        with open(a.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(ms)
    print(summarize(ms))
    if a.ids:
        print("subset:", a.ids)
        print(summarize(ms, a.ids.split(",")))
