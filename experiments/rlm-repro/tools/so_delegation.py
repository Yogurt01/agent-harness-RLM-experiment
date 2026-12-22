"""EXPLORATORY: why SO roots delegated less (results/so-delegation.md). Written after the main-part label STOP was known;
no test here is used to claim GO and the label is not changed. Offline: stored rows and trajectories only, no model
call, no network. Writes counts, shares, means and lengths only (no context, question, label name, answer, prompt,
reply or code text); texts are compared in memory.
Sets: S1 SO (so-s1-a/b) vs B1' (b1r-s12/s34) and, as a reference for run-to-run variation, B1' vs B1 (older runner,
outputs/kb, kb2; rows only); CodeQA SO vs B1R (so-cq-a, so-cq-a2, so-cq-b) and B1R vs B1 (codeqa-d1 k1/k2; rows only);
S-NIAH SO vs B1R (so-sniah). Pairs = the same task and seed.
Definitions (fixed before the counts were computed):
  turn t of a run = trajectory record with iteration t; a sub-call is "written" in turn t if a code block of turn t
  calls llm_query, llm_query_batched, rlm_query or rlm_query_batched (the runner's regex for code_mentions_llm_query;
  the first version matched "llm_query" only and was corrected before any reading, see the results file) and "completed" if a code block of turn t has an rlm_calls entry; the "first reply" of a run is
  the end of the first code block with an rlm_calls entry, and "later sub-calls" are those of code blocks after it;
  D1 equality = the root's response text of turn t is identical between the two runs of a pair;
  D3 prompt difference = message-wise comparison of the turn-1 root prompts of a pair; schema keywords in root code =
  regexes for sub_llm_records, the word relevant, and the quoted keys "items" / "where";
  D5 match = the row's final answer, stripped, equals the last completed sub-call's answer (SO: the parsed record's
  answer field; B1R: the stripped reply).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/so_delegation.py --raw ../../../analysis-raw --out outputs/so_delegation.json
"""
import argparse, collections, difflib, importlib.machinery, importlib.util, json, math, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WRITTEN = re.compile(r"\b(llm|rlm)_query(_batched)?\(")  # as code_mentions_llm_query in the runner
KEYWORDS = {"sub_llm_records": re.compile(r"sub_llm_records"), "relevant": re.compile(r"\brelevant\b"),
            "quoted_items": re.compile(r"['\"]items['\"]"), "quoted_where": re.compile(r"['\"]where['\"]")}


def mod(name):
    loader = importlib.machinery.SourceFileLoader("m_" + name.replace(".py", ""), os.path.join(HERE, name))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(m)
    return m


def runs(sa, b1, raw, key, arm):
    """{(task, seed): (row, trajectory folder)}; first row of a run kept; skipped_budget dropped."""
    out = {}
    for d in sa.RAW[key]:
        td = b1.tdir(os.path.join(raw, d))
        for l in open(sa.res(os.path.join(raw, d))):
            if l.strip():
                r = json.loads(l)
                if r.get("arm") == arm and r.get("depth") == 1 and r.get("status") not in (None, "", "skipped_budget"):
                    out.setdefault((r["task_id"], r["seed"]), (r, td))
    return out


def traj(row, td):
    """Turns (iteration records in order) from the run's trajectory; unreadable lines skipped and counted."""
    import glob
    for f in sorted(glob.glob(os.path.join(td, str(row["run_id"]), "*.jsonl"))):
        its, bad = [], 0
        for l in open(f):
            if not l.strip():
                continue
            try:
                x = json.loads(l)
            except ValueError:
                bad += 1
                continue
            if isinstance(x, dict) and "iteration" in x:
                its.append(x)
        if its:
            return its, bad
    return None, 0


def text(c):
    return c if isinstance(c, str) else json.dumps(c, sort_keys=True)


def run_facts(row, td, sb):
    its, bad = traj(row, td)
    f = {"bad_lines": bad, "readable": its is not None}
    if its is None:
        return f
    f["turns"] = len(its)
    f["responses"] = [text(it.get("response")) for it in its]
    f["codes"] = ["\n".join(cb.get("code") or "" for cb in it.get("code_blocks") or []) for it in its]
    f["prompt1"] = [(m.get("role"), text(m.get("content"))) for m in (its[0].get("prompt") or []) if isinstance(m, dict)]
    w, c = [], []
    blocks = []  # (turn, [calls])
    for t, it in enumerate(its, 1):
        cbs = it.get("code_blocks") or []
        if any(WRITTEN.search(cb.get("code") or "") for cb in cbs):
            w.append(t)
        for cb in cbs:
            calls = (cb.get("result") or {}).get("rlm_calls") or []
            blocks.append((t, calls))
            if calls:
                c.append(t)
    f["first_written"] = w[0] if w else None
    f["first_completed"] = c[0] if c else None
    idx = [i for i, (_, calls) in enumerate(blocks) if calls]
    calls_all = [x for _, calls in blocks for x in calls]
    f["completed"] = len(calls_all)
    f["later_subcalls"] = sum(len(calls) for _, calls in blocks[idx[0] + 1:]) if idx else None
    first_block = blocks[idx[0]][1] if idx else []
    recs = [sb.so_parse_local(x.get("response")) for x in first_block]
    f["first_block_all_irrelevant_or_empty"] = bool(first_block) and all(r is not None and (not r["relevant"] or not r["items"]) for r in recs)
    f["kw"] = {k: any(rx.search(code) for code in f["codes"]) for k, rx in KEYWORDS.items()}
    f["mentions_context"] = any(re.search(r"\bcontext\b", code) for code in f["codes"])
    last = calls_all[-1].get("response") if calls_all else None
    f["last_reply"] = last if isinstance(last, str) else None
    f["parsed"] = [sb.so_parse_local(x.get("response")) for x in calls_all]
    f["stdout_chars_turn1"] = sum(len((cb.get("result") or {}).get("stdout") or "") for cb in its[0].get("code_blocks") or [])
    return f


def binom_p(k, n):
    """Exact two-sided sign test on n discordant pairs (exploratory)."""
    if n == 0:
        return 1.0
    m = min(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)


def mmean(xs):
    return round(statistics.mean(xs), 3) if xs else None


def mmed(xs):
    return statistics.median(xs) if xs else None


def two_by_two(a_rows, b_rows):
    """Pairs by completed sub-call (row field subcalls_completed > 0): a yes / b yes etc."""
    keys = sorted(set(a_rows) & set(b_rows))
    c = collections.Counter()
    for k in keys:
        x = (a_rows[k].get("subcalls_completed") or 0) > 0
        y = (b_rows[k].get("subcalls_completed") or 0) > 0
        c[("a" if x else "-") + ("b" if y else "-")] += 1
    n = c["a-"] + c["-b"]
    return {"pairs": len(keys), "both": c["ab"], "only_a": c["a-"], "only_b": c["-b"], "neither": c["--"],
            "sign_p_exploratory": binom_p(c["a-"], n)}


def arm_d1(F, rows):
    n = len(rows)
    fw = [F[k].get("first_written") for k in rows]
    fc = [F[k].get("first_completed") for k in rows]
    dist = collections.Counter("never" if x is None else (str(x) if x <= 3 else "4+") for x in fc)
    return {"runs": n, "readable": sum(F[k]["readable"] for k in rows),
            "written_turn1": sum(x == 1 for x in fw), "written_turn_le2": sum(x is not None and x <= 2 for x in fw),
            "completed_turn1": sum(x == 1 for x in fc), "completed_turn_le2": sum(x is not None and x <= 2 for x in fc),
            "completed_ever": sum(x is not None for x in fc), "first_completed_turn": dict(sorted(dist.items()))}


def pair_d1(Fa, Fb, keys):
    same1 = sum(Fa[k].get("responses", [None])[:1] == Fb[k].get("responses", [None])[:1] and Fa[k]["readable"] for k in keys)
    code1 = sum(Fa[k]["readable"] and Fb[k]["readable"] and Fa[k]["codes"][:1] == Fb[k]["codes"][:1] for k in keys)
    first = collections.Counter()
    for k in keys:
        a, b = Fa[k].get("responses"), Fb[k].get("responses")
        if a is None or b is None:
            first["unreadable"] += 1
            continue
        t = next((i + 1 for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
        if t is None:
            t = "identical" if len(a) == len(b) else min(len(a), len(b)) + 1
        first[str(t) if t == "identical" or t <= 3 else "4+"] += 1
    return {"pairs": len(keys), "turn1_response_identical": same1, "turn1_code_identical": code1,
            "first_differing_turn": dict(sorted(first.items()))}


def prompt_diff(Fa, Fb, keys, sentence):
    out = collections.Counter()
    lens = collections.Counter()
    for k in keys:
        a, b = Fa[k].get("prompt1"), Fb[k].get("prompt1")
        if a is None or b is None:
            out["unreadable"] += 1
            continue
        if len(a) != len(b):
            out["message_count_differs"] += 1
            continue
        diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        if not diff:
            out["identical"] += 1
            continue
        if len(diff) != 1:
            out["several_messages_differ"] += 1
            continue
        i = diff[0]
        (ra, ta), (rb, tb) = a[i], b[i]
        ops = [op for op in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes() if op[0] != "equal"]
        ins = "".join(tb[j1:j2] for tag, _, _, j1, j2 in ops if tag == "insert")
        only_insert = all(op[0] == "insert" for op in ops)
        if only_insert and ins.strip() == sentence.strip():
            out[f"only_sentence_inserted_in_message_{i}_{rb}"] += 1
            lens[len(ins)] += 1
        else:
            out["other_difference"] += 1
    return {"pairs": len(keys), **dict(out), "inserted_chars": dict(lens)}


def d4(F, keys, arm):
    have = [k for k in keys if F[k].get("first_completed") is not None]
    later = [F[k]["later_subcalls"] for k in have]
    out = {"runs_with_subcall": len(have), "later_subcalls_mean": mmean(later), "later_subcalls_median": mmed(later),
           "runs_no_later_subcall": sum(x == 0 for x in later),
           "completed_mean": mmean([F[k]["completed"] for k in have]), "completed_median": mmed([F[k]["completed"] for k in have])}
    if arm == "SO":
        recs = [r for k in have for r in F[k]["parsed"]]
        ok = [r for r in recs if r is not None]
        out.update({"replies": len(recs), "parsed": len(ok), "relevant_false": sum(not r["relevant"] for r in ok),
                    "items_empty": sum(not r["items"] for r in ok),
                    "first_block_all_irrelevant_or_empty_runs": sum(F[k]["first_block_all_irrelevant_or_empty"] for k in have),
                    "of_them_no_later_subcall": sum(F[k]["first_block_all_irrelevant_or_empty"] and F[k]["later_subcalls"] == 0 for k in have)})
    return out


def d5(F, rows, keys, arm):
    have = [k for k in keys if F[k].get("last_reply") is not None]
    m = 0
    for k in have:
        fin = (rows[k].get("response") or "").strip()
        if arm == "SO":
            r = F[k]["parsed"][-1] if F[k]["parsed"] else None
            ref = r["answer"].strip() if r else None
        else:
            ref = F[k]["last_reply"].strip()
        m += ref is not None and fin == ref
    return {"runs_with_subcall": len(have), "final_equals_last_reply_answer": m}


def d2(Fa, Fb, ra, rb, keys):
    """Pairs where arm a (B1' / B1R) completed a sub-call and SO (b) did not."""
    sel = [k for k in keys if (ra[k].get("subcalls_completed") or 0) > 0 and (rb[k].get("subcalls_completed") or 0) == 0]
    return {"pairs": len(sel),
            "so_wrote_subcall": sum((rb[k].get("code_mentions_llm_query") or 0) > 0 for k in sel),
            "so_wrote_subcall_traj": sum(Fb[k].get("first_written") is not None for k in sel),
            "so_attempted_subcall": sum((rb[k].get("subcalls_attempted") or 0) > 0 for k in sel),
            "so_received_structured_reply": sum(Fb[k].get("first_completed") is not None for k in sel),
            "so_turns_mean": mmean([Fb[k]["turns"] for k in sel if Fb[k]["readable"]]),
            "a_turns_mean": mmean([Fa[k]["turns"] for k in sel if Fa[k]["readable"]]),
            "so_code_mentions_context": sum(Fb[k].get("mentions_context", False) for k in sel),
            "so_default_answer": sum(rb[k].get("ended_by") == "default_answer" for k in sel),
            "so_turn1_stdout_chars_mean": mmean([Fb[k]["stdout_chars_turn1"] for k in sel if Fb[k]["readable"]]),
            "a_turn1_stdout_chars_mean": mmean([Fa[k]["stdout_chars_turn1"] for k in sel if Fa[k]["readable"]]),
            "a_first_completed_turn": dict(sorted(collections.Counter(str(Fa[k].get("first_completed")) for k in sel).items()))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    sa, b1, sb = mod("so_analysis.py"), mod("b1r_analysis.py"), mod("so_build.py")
    cg = sa.load("cg_analysis.py")
    sets = {"S1": (runs(sa, b1, a.raw, "b1r", "B1R"), runs(sa, b1, a.raw, "so-s1", "SO"), "B1'"),
            "CodeQA": (runs(sa, b1, a.raw, "so-cq", "B1R"), runs(sa, b1, a.raw, "so-cq", "SO"), "B1R"),
            "S-NIAH": (runs(sa, b1, a.raw, "so-sniah", "B1R"), runs(sa, b1, a.raw, "so-sniah", "SO"), "B1R")}
    out = {}
    for bench, (A, B, name) in sets.items():
        Fa = {k: run_facts(r, td, sb) for k, (r, td) in A.items()}
        Fb = {k: run_facts(r, td, sb) for k, (r, td) in B.items()}
        ra, rb = {k: r for k, (r, _) in A.items()}, {k: r for k, (r, _) in B.items()}
        keys = sorted(set(A) & set(B))
        o = {"arms": [name, "SO"], "pairs": len(keys),
             "unreadable_lines": {name: sum(f["bad_lines"] for f in Fa.values()), "SO": sum(f["bad_lines"] for f in Fb.values())},
             "D1": {name: arm_d1(Fa, keys), "SO": arm_d1(Fb, keys), "pairs": pair_d1(Fa, Fb, keys),
                    "completed_2x2_a_vs_SO": two_by_two(ra, rb)},
             "D2": d2(Fa, Fb, ra, rb, keys),
             "D2_reverse_SO_only_pairs": two_by_two(ra, rb)["only_b"],
             "D3": {"prompt_turn1": prompt_diff(Fa, Fb, keys, sb.SO_ROOT_SENTENCE),
                    "sentence_chars": len(sb.SO_ROOT_SENTENCE),
                    "schema_keywords_in_root_code": {arm: {kw: sum(F[k].get("kw", {}).get(kw, False) for k in keys) for kw in KEYWORDS}
                                                     | {"any": sum(any(F[k].get("kw", {}).values()) for k in keys)}
                                                     for arm, F in ((name, Fa), ("SO", Fb))}},
             "D4": {name: d4(Fa, keys, "B1R"), "SO": d4(Fb, keys, "SO")}}
        if bench != "S1":
            o["D5"] = {name: d5(Fa, ra, keys, "B1R"), "SO": d5(Fb, rb, keys, "SO")}
        out[bench] = o
    # references for run-to-run variation (rows only): B1 (older runner / earlier sessions) vs B1' / B1R
    b1s, _ = cg.b1_s1()
    b1r = {k: r for k, (r, _) in sets["S1"][0].items()}
    out["S1"]["reference_B1_vs_B1prime"] = two_by_two({(t, s): r for (t, s), r in b1s.items()}, b1r)
    b1c = {}
    for d in sa.RAW["b1_cq"]:
        for rid, r in cg.codeqa_rows([sa.res(os.path.join(a.raw, d))], "lib").items():
            b1c.setdefault((r["task_id"], r["seed"]), r)
    cqb = {k: r for k, (r, _) in sets["CodeQA"][0].items()}
    out["CodeQA"]["reference_B1_vs_B1R"] = two_by_two(b1c, cqb)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
