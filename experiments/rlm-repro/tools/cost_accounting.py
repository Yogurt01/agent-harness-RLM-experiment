"""Descriptive cost accounting (2026-12-09; results/cost-accounting.md). Offline, 0 GPU-h, no model call. Prints aggregates
only (no prompt, reply, question or label name).
Per run, from the stored logs:
  root calls = iterations of the trajectory; root input / output tokens = the Qwen3-4B-Instruct-2507 tokenizer on each
  iteration's message list in the chat format (<|im_start|>role\\ncontent<|im_end|>\\n ... <|im_start|>assistant\\n) and on
  the response (+1 end token); this count equals vLLM's recorded usage exactly where the logs hold it (checked here on
  the runs without sub-calls, and on max_root_prompt_tokens where recorded);
  sub-calls, sub input / output tokens = the sum of the per-call usage records (rlm_calls) of the trajectory;
  time = wall_secs of the row.
HA: one planner call with vLLM's recorded planner_prompt_tokens / planner_completion_tokens; the labelling of each window
by the full-coverage replay (20 stored sets per length): requests and completion tokens recorded, prompt tokens counted
with the same tokenizer (one user message); each request attributed to windows by its share of items (as
tools/ha131_build.set_labels with_cost).
Accounting of the labelling per question: (i) not shared = the whole window per question; (ii) shared = the window once,
divided over the tasks of the HA experiment that use it. Break-even per window: q* = labelling tokens / (d1 tokens per
run - planner tokens per run), for total tokens (input + output) and for output tokens.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cost_accounting.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --tokenizer <Qwen3-4B-Instruct-2507 tokenizer.json> --out outputs/cost_accounting.txt
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SOURCES = {  # (method, length): ([results files, later overrides earlier], arm)
    ("d1", "16K"): (["outputs/kb/kb/results.jsonl", "outputs/kb2/kb2/results.jsonl"], "lib"),
    ("L0", "16K"): (["outputs/cb2/cb2/results.jsonl"], "L0"),
    ("d1", "131K"): (["outputs/stepA131k/results.jsonl", "outputs/stepA131k_rerun/results.jsonl"], "lib"),
    ("HA", "16K"): (["outputs/ha/ha/results.jsonl"], "HA"),
    ("HA", "131K"): (["outputs/ha131/ha131/results.jsonl"], "HA"),
}
MEASURES = ("root_calls", "root_in", "root_out", "sub_calls", "sub_in", "sub_out", "wall_secs")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def mean(xs):
    return sum(xs) / len(xs)


def chat_text(msgs):
    return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in msgs) + "<|im_start|>assistant\n"


def break_even(label_tokens, d1_per_run, planner_per_run):
    """q* (questions per window) at which HA's total <= d1's total; None when d1 per run <= planner per run."""
    gain = d1_per_run - planner_per_run
    return None if gain <= 0 else label_tokens / gain


def rows_of(files, arm):
    out = {}
    for f in files:
        for line in open(os.path.join(ROOT, f)):
            x = json.loads(line)
            if x.get("arm") == arm:
                out[(str(x["task_id"]), str(x["seed"]))] = (x, os.path.dirname(os.path.join(ROOT, f)))
    return out


def run_measures(x, d, ntok, checks):
    fs = glob.glob(os.path.join(d, "trajectories", x["run_id"], "*.jsonl"))
    if len(fs) != 1:
        raise Fail(f"trajectory files for one run: {len(fs)}")
    m = Counter()
    mx = 0
    for line in open(fs[0]):
        y = json.loads(line)
        if y.get("type") != "iteration":
            continue
        m["root_calls"] += 1
        p = ntok(chat_text(y["prompt"]))
        mx = max(mx, p)
        m["root_in"] += p
        m["root_out"] += ntok(y["response"] or "") + 1
        for cb in y.get("code_blocks") or []:
            for rc in (cb.get("result") or {}).get("rlm_calls") or []:
                for u in rc["usage_summary"]["model_usage_summaries"].values():
                    m["sub_calls"] += u["total_calls"]
                    m["sub_in"] += u["total_input_tokens"]
                    m["sub_out"] += u["total_output_tokens"]
    m["wall_secs"] = x["wall_secs"]
    U = list(((x.get("usage") or {}).get("model_usage_summaries") or {}).values())
    if m["sub_calls"] == 0 and U:
        checks["usage rows without sub-calls"] += 1
        checks["  root tokens equal to recorded usage"] += (U[0]["total_calls"], U[0]["total_input_tokens"],
                                                            U[0]["total_output_tokens"]) == (m["root_calls"], m["root_in"], m["root_out"])
    if isinstance(x.get("max_root_prompt_tokens"), int):
        checks["rows with max_root_prompt_tokens"] += 1
        checks["  max root prompt equal"] += mx == x["max_root_prompt_tokens"]
    checks["iterations equal"] += m["root_calls"] == x["iterations"]
    checks["sub-calls equal subcalls_attempted"] += m["sub_calls"] == x["subcalls_attempted"]
    return m


def run(a):
    from tokenizers import Tokenizer
    tk_bytes = open(a.tokenizer, "rb").read()
    tk = Tokenizer.from_str(tk_bytes.decode())
    ntok = lambda s: len(tk.encode(s, add_special_tokens=False).ids)
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    try:
        hb.check_pinned()
        B, L, Kset, rows131 = hb.k131(a.shards)
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    sra = B["sra"]
    out = [f"Cost accounting (descriptive; tokenizer sha256 {hashlib.sha256(tk_bytes).hexdigest()})", ""]
    per = {}
    for (meth, length), (files, arm) in SOURCES.items():
        rs = rows_of(files, arm)
        checks = Counter()
        ms = []
        for k, (x, d) in sorted(rs.items()):
            if meth == "HA":
                if x.get("planner_prompt_tokens") is None or x.get("planner_completion_tokens") is None:
                    raise Fail("HA row without planner tokens")
                ms.append(Counter(root_calls=1, root_in=x["planner_prompt_tokens"], root_out=x["planner_completion_tokens"],
                                  wall_secs=x["wall_secs"]))
            else:
                ms.append(run_measures(x, d, ntok, checks))
        per[(meth, length)] = (rs, ms)
        tasks = len({t for t, _ in rs})
        out.append(f"## {meth} {length}: {len(ms)} runs ({tasks} tasks); status ok {sum(x.get('status') == 'ok' for x, _ in rs.values())}"
                   + ("; checks " + json.dumps(dict(checks)) if checks else ""))
        out.append("measure | mean | median | total")
        for mm in MEASURES:
            v = [m[mm] for m in ms]
            out.append(f"{mm} | {mean(v):.1f} | {median(v):.1f} | {sum(v):.0f}")
        v = [m["root_in"] + m["root_out"] + m["sub_in"] + m["sub_out"] for m in ms]
        o = [m["root_out"] + m["sub_out"] for m in ms]
        out.append(f"all tokens (in + out) | {mean(v):.1f} | {median(v):.1f} | {sum(v):.0f}")
        out.append(f"output tokens | {mean(o):.1f} | {median(o):.1f} | {sum(o):.0f}")
        out.append("")
    # labelling of HA
    order = [(f"W{w}", s) for w, s in ads.REPLY_ORDER]
    for S, length in (("S1", "16K"), ("K131", "131K")):
        X = B["sets"][S]
        req = {x["key"]: x for x in B["req"] if x["arm"].startswith(S + "_")}
        ptok = {k: ntok(chat_text([{"role": "user", "content": x["prompt"]}])) for k, x in req.items()}
        win = sorted(X["lines"])
        sets = []
        for way, seed in order:
            lab, cost = hb.set_labels(B, S, way, seed, with_cost=True)
            pt = Counter()
            for k, x in req.items():
                if x["arm"] == f"{S}_{way}" and x["seed"] == seed:
                    for u in x["units"]:
                        pt[X["units"][u][0]] += ptok[k] / len(x["units"])
            sets.append({w: (cost[w]["requests"], pt[w], cost[w]["completion_tokens"]) for w in win})
            if cost["all"]["errors"]:
                out.append(f"{S} {way} {seed}: {cost['all']['errors']} request errors")
        rs, ms = per[("HA", length)]
        tasks_of = Counter()
        # window of each HA task
        if S == "K131":
            wt = {t: rows131[t]["context_window_id"] for t in {t for t, _ in rs}}
        else:
            import pyarrow.parquet as pq
            an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
            shard = sra.load_shards(a.shards)[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
            ids = sorted({t for t, _ in rs})
            wt = {f"oolong_{x['id']}": x["context_window_id"] for x in pq.read_table(
                shard, columns=["id", "context_window_id"], filters=[("id", "in", [int(t.split("_")[1]) for t in ids])]).to_pylist()}
        for t in wt:
            tasks_of[wt[t]] += 1
        if sorted(tasks_of) != win:
            raise Fail("HA tasks do not use exactly the labelled windows")
        planner = mean([m["root_in"] + m["root_out"] for m in ms])
        planner_o = mean([m["root_out"] for m in ms])
        d1ms = per[("d1", length)][1]
        d1_all = mean([m["root_in"] + m["root_out"] + m["sub_in"] + m["sub_out"] for m in d1ms])
        d1_o = mean([m["root_out"] + m["sub_out"] for m in d1ms])
        out.append(f"## HA labelling {length} (full-coverage replay, {len(sets)} sets; one labelling = one set; mean over the sets)")
        out.append(f"{length}: units {len(X['units'])}, lines {sum(len(X['lines'][w]) for w in win)}; requests per set "
                   f"{mean([sum(s_[w][0] for w in win) for s_ in sets]):.1f}")
        out.append("window | lines | units | HA tasks on it | requests | prompt tokens | completion tokens | all tokens | "
                   "(i) per question: calls, all tokens, output tokens | (ii) per question: calls, all tokens, output tokens | "
                   "break-even q* all tokens | q* output tokens")
        wtot = Counter()
        for j, w in enumerate(win):
            r_ = mean([s_[w][0] for s_ in sets])
            p_ = mean([s_[w][1] for s_ in sets])
            c_ = mean([s_[w][2] for s_ in sets])
            n_ = tasks_of[w]
            be = break_even(p_ + c_, d1_all, planner)
            beo = break_even(c_, d1_o, planner_o)
            nu = len({u for u in X["lines"][w]})
            out.append(f"window {j + 1} | {len(X['lines'][w])} | {nu} | {n_} | {r_:.1f} | {p_:.1f} | {c_:.1f} | {p_ + c_:.1f} | "
                       f"{1 + r_:.1f}, {planner + p_ + c_:.1f}, {planner_o + c_:.1f} | "
                       f"{1 + r_ / n_:.2f}, {planner + (p_ + c_) / n_:.1f}, {planner_o + c_ / n_:.1f} | "
                       + ("none" if be is None else f"{be:.2f}") + " | " + ("none" if beo is None else f"{beo:.2f}"))
            for k_, v_ in (("requests", r_), ("prompt", p_), ("completion", c_), ("tasks", n_)):
                wtot[k_] += v_
            wtot["un_all"] += n_ * (planner + p_ + c_)
            wtot["un_out"] += n_ * (planner_o + c_)
            wtot["un_calls"] += n_ * (1 + r_)
        nt = wtot["tasks"]
        out.append(f"{length} per question over the {nt} HA tasks: planner {planner:.1f} tokens ({planner_o:.1f} output); "
                   f"(i) not shared: calls {wtot['un_calls'] / nt:.1f}, all tokens {wtot['un_all'] / nt:.1f}, output "
                   f"{wtot['un_out'] / nt:.1f}; (ii) shared: calls {1 + wtot['requests'] / nt:.2f}, all tokens "
                   f"{planner + (wtot['prompt'] + wtot['completion']) / nt:.1f}, output {planner_o + wtot['completion'] / nt:.1f}; "
                   f"d1 per run: all tokens {d1_all:.1f}, output {d1_o:.1f}")
        out.append("")
    tm = json.load(open(os.path.join(ROOT, "outputs/labelcheck/fc/timings.json")))
    out.append(f"replay timings.json entries: {len(tm)} (phase names and seconds in the file; no per-request time)")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), B["questions"])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        text = run(a)
    except Exception as e:
        if type(e).__name__ != "Fail":
            raise
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
