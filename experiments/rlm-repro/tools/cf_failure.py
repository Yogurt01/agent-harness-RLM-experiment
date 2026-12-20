"""EXPLORATORY analysis: why the coverage gate (CF) failed (results/cf-failure-analysis.md, "Definitions", written
before any count). Offline: stored runs only, no model call, no network. Writes aggregates and task codes only (no
context, question, label name, answer, prompt, reply or code); every answer content is compared or scored in memory.

Sets: CF / B2 on S1 and CodeQA (coverage gate kernels), B1' on S1 (b1r-s12 + b1r-s34, same runner), B1 on CodeQA
(CodeQA d1 kernels k1 / k2). Before any count the tool checks that
  (1) the recomputed gate coverage equals every stored B2 / CF check (cov_sub, cov_out, cov_any at 4 decimals);
  (2) the content of the last accepted check scores as the stored row (S1 score; CodeQA official reading of the
      stored response), and consecutive check contents reproduce the stored answer_changed_after_prompt;
and reports the agreement counts (a mismatch is reported, not hidden).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cf_failure.py --shards '<shards glob>' --data <LongBench data.json> \\
      --raw ../../../analysis-raw --out outputs/cf_failure.json
"""
import argparse, ast, bisect, collections, glob, hashlib, importlib.machinery, importlib.util, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = {
    "cg_analysis.py": "bc88397d7a5713df50d1f4897c325a24eb2665f4b9818d120251ea0dff4800b6",
    "cqd1_analysis.py": "aba05de1301b32a548139815f93b4e5d64910aa804dc22667595042ff3258daa",
    "cqd1_score.py": "ff90ca1df29122b471937f19788ca05f7873558840bec88c4ed2c48b105f02ee",
    "subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "../kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",  # oolong_synth_score
}
MAX_TURNS, THRESHOLD, TRUNC = 12, 0.90, 20000
NEW = 0.01  # A2: "newly covers" threshold (share of context characters or lines)
MIN_TEXT = 8  # S1 line texts shorter than this are not matched (stage_diagnosis.MIN_TEXT)
SUB_MAX_TOKENS = 1024  # A7: a reply with this many output tokens was cut
HIGH_COV = 0.80  # A5
SAMPLE = 20  # A7 fixed sample: first run ids in sorted order
ERR_RE = re.compile(r"Traceback|^\w+(Error|Exception)\b", re.M)
SETS = {  # name: (raw folder(s), arm, bench)
    "CF_S1": (["cg/cf-oolong"], "CF", "S1"), "B2_S1": (["cg/b2-oolong"], "B2", "S1"),
    "B1R_S1": (["b1r-s12", "b1r-s34"], "B1R", "S1"),
    "CF_CQ": (["cg/cf-codeqa"], "CF", "CQ"), "B2_CQ": (["cg/b2-codeqa"], "B2", "CQ"),
    "B1_CQ": (["codeqa-d1/k1", "codeqa-d1/k2"], "lib", "CQ"),
}


class Fail(Exception):
    pass


def load(rel):
    path = os.path.normpath(os.path.join(HERE, rel))
    if hashlib.sha256(open(path, "rb").read()).hexdigest() != PINS[rel]:
        raise Fail(f"{rel} differs from the pinned version")
    name = os.path.basename(rel)[:-3]
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ------------------------------------------------------------------ text helpers
def norm(s):
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def text_of(p):
    if isinstance(p, str):
        return p
    if isinstance(p, list):
        return "\n".join(m.get("content") if isinstance(m, dict) and isinstance(m.get("content"), str) else json.dumps(m)
                         for m in p)
    if isinstance(p, dict) and isinstance(p.get("content"), str):
        return p["content"]
    return json.dumps(p)


def shown(b):
    s = ""
    if b["stdout"]:
        s += "\n" + b["stdout"]
    if b["stderr"]:
        s += "\n" + b["stderr"]
    return s[:TRUNC]


def out_tokens(c):
    us = (c.get("usage_summary") or {}).get("model_usage_summaries") or {}
    v = [x.get("total_output_tokens") for x in us.values() if isinstance(x, dict)]
    v = [x for x in v if isinstance(x, int)]
    return sum(v) if v else None


def uses_context(code):
    try:
        tree = ast.parse(code or "")
    except SyntaxError:
        return bool(re.search(r"\bcontext\b", code or ""))
    return any(isinstance(n, ast.Name) and n.id == "context" for n in ast.walk(tree))


def errored(b):
    return bool(ERR_RE.search(b["stderr"] or ""))


# ------------------------------------------------------------------ runs
def results_path(d):
    return (glob.glob(os.path.join(d, "*", "results.jsonl")) or [os.path.join(d, "results.jsonl")])[0]


def traj_dir(d):
    return (glob.glob(os.path.join(d, "*", "trajectories")) or [os.path.join(d, "trajectories")])[0]


def rows_of(raw, name):
    dirs, arm, bench = SETS[name]
    out = {}
    for d in dirs:
        d = os.path.join(raw, d)
        for l in open(results_path(d)):
            if not l.strip():
                continue
            r = json.loads(l)
            if r.get("arm") != arm or r.get("depth") != 1 or r.get("status") in (None, "", "skipped_budget"):
                continue
            if r["run_id"] not in out:
                out[r["run_id"]] = (r, traj_dir(d))
    return out


def turns_of(row, tdir):
    """Turns 1..T: blocks (code, stdout, stderr, calls (prompt, reply, output tokens), answer content) and the logged
    final answer; the trailing default-answer record is dropped."""
    for f in sorted(glob.glob(os.path.join(tdir, str(row["run_id"]), "*.jsonl"))):
        its = [x for x in (json.loads(l) for l in open(f) if l.strip()) if isinstance(x, dict) and "iteration" in x]
        if not its:
            continue
        if row.get("ended_by") == "default_answer" and not its[-1].get("code_blocks"):
            its = its[:-1]
        turns = []
        for k, it in enumerate(its):
            if it.get("iteration") != k + 1:
                raise Fail("trajectory iterations are not 1..T")
            blocks = []
            for cb in it.get("code_blocks") or []:
                res = cb.get("result") or {}
                ans = (res.get("locals") or {}).get("answer")
                blocks.append({"code": cb.get("code") or "", "stdout": res.get("stdout") or "", "stderr": res.get("stderr") or "",
                               "calls": [{"prompt": text_of(c.get("prompt")),
                                          "reply": c.get("response") if isinstance(c.get("response"), str) else "",
                                          "out_tok": out_tokens(c)} for c in res.get("rlm_calls") or []],
                               "content": ans.get("content") if isinstance(ans, dict) else None})
            turns.append({"blocks": blocks, "final": it.get("final_answer")})
        return turns
    return None


def content_at(turns, t):
    """The submitted content: the logged final answer if set (accepted checks), else the answer content of the last
    block (prompted checks, whose final answer the gate cleared)."""
    if turns[t - 1]["final"] is not None:
        return str(turns[t - 1]["final"]).strip()
    bs = turns[t - 1]["blocks"]
    for b in reversed(bs):
        if b["content"] is not None:
            return str(b["content"]).strip()
    return None


# ------------------------------------------------------------------ coverage
class Cov:
    """Gate coverage (characters, runs >= min_run) and S1 line coverage of one context."""

    def __init__(self, ca, ctx, lines=None):
        self.ca, self.ctx, self.n = ca, ctx, len(ctx) or 1
        self.lines = lines  # S1: {normalised text: count of lines}, texts >= MIN_TEXT

    def char_mask(self, texts, min_run=200):
        return self.ca.mark(len(self.ctx), self.ca.find_runs(self.ctx, texts, min_run))

    def gate(self, prompts, outputs):
        a, b = self.char_mask(prompts), self.char_mask(outputs)
        u = bytes(x | y for x, y in zip(a, b))
        return {"cov_sub": round(a.count(1) / self.n, 4), "cov_out": round(b.count(1) / self.n, 4),
                "cov_any": round(u.count(1) / self.n, 4)}

    def line_set(self, texts):
        if self.lines is None:
            return set()
        ns = [norm(t) for t in texts if t]
        return {s for s in self.lines if any(s in x for x in ns)}

    def line_share(self, seen):
        tot = sum(self.lines.values()) if self.lines else 0
        return (sum(self.lines[s] for s in seen) / tot) if tot else None


def check_cov(cov, turns, t):
    prompts = [c["prompt"] for u in turns[:t] for b in u["blocks"] for c in b["calls"]]
    outputs = [shown(b) for u in turns[:t - 1] for b in u["blocks"]]
    return cov.gate(prompts, outputs), prompts, outputs


# ------------------------------------------------------------------ per run
def checks_of(row, turns):
    g = row.get("coverage_gate")
    if g:
        return [dict(c) for c in g["checks"]]
    return [{"turn": k + 1, "action": "none"} for k, u in enumerate(turns) if u["final"] is not None][:1]


def a2_code(cov, turns, t, prompted_content):
    """A2 code and outcome of the turn after a prompt at turn t (definitions in the results file)."""
    if t + 1 > len(turns):
        return "vi", "no_turn"
    nxt = turns[t]
    before_prompts = [c["prompt"] for u in turns[:t] for b in u["blocks"] for c in b["calls"]]
    before_out = [shown(b) for u in turns[:t] for b in u["blocks"]]
    seen_c = bytes(x | y for x, y in zip(cov.char_mask(before_prompts), cov.char_mask(before_out)))
    seen_l = cov.line_set(before_prompts + before_out)
    calls = [c["prompt"] for b in nxt["blocks"] for c in b["calls"]]
    outs = [shown(b) for b in nxt["blocks"]]

    def new_share(texts):
        if not texts:
            return 0.0
        m = cov.char_mask(texts)
        c = sum(1 for x, y in zip(m, seen_c) if x and not y) / cov.n
        if cov.lines is not None:
            c = max(c, cov.line_share(cov.line_set(texts) - seen_l) or 0.0)
        return c
    content = content_at(turns, t + 1)
    if calls:
        code = "iii" if new_share(calls) >= NEW else "iv"
    elif nxt["blocks"] and all(errored(b) for b in nxt["blocks"]):
        code = "v"
    elif any(uses_context(b["code"]) for b in nxt["blocks"]) or new_share(outs) >= NEW:
        code = "ii"
    else:
        code = None
    return code, content


def score_s1(R, row, content):
    return R.oolong_synth_score({"answer": row["gold"], "answer_type": row["answer_type"]}, content or "")


def score_cq(sc, gold, content):
    return sc.score(sc.official(content or ""), gold)


# ------------------------------------------------------------------ main analysis
def dist(xs):
    return dict(sorted(collections.Counter(xs).items()))


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs), 4) if xs else None


def analyse(a):
    cg, ca, sc, sra = load("cg_analysis.py"), load("cqd1_analysis.py"), load("cqd1_score.py"), load("subcall_repeat_analysis.py")
    R = load("../kernel/run_rlm.py")
    import pyarrow.parquet as pq
    sets = {k: rows_of(a.raw, k) for k in SETS}
    # contexts
    ids = sorted({int(r["task_id"].split("_")[1]) for k in ("CF_S1", "B2_S1", "B1R_S1") for r, _ in sets[k].values()})
    shard = {}
    for path in sorted(glob.glob(a.shards)):
        for x in pq.read_table(path, columns=["id", "context_window_text", "context_window_text_with_labels", "question"],
                               filters=[("id", "in", ids)]).to_pylist():
            shard[f"oolong_{x['id']}"] = x
    data = {x["_id"]: x for x in json.load(open(a.data))}
    s1_tasks = sorted({r["task_id"] for r, _ in sets["CF_S1"].values()})
    cq_tasks = sorted({r["task_id"] for r, _ in sets["CF_CQ"].values()})
    code = {t: f"S{i + 1:02d}" for i, t in enumerate(s1_tasks)} | {t: f"C{i + 1:02d}" for i, t in enumerate(cq_tasks)}
    covs, labels, questions = {}, set(), []
    for t in s1_tasks:
        x = shard[t]
        lines = collections.Counter(norm(q) for _, _, q, _ in sra.parse_lines(x["context_window_text"], False) if len(norm(q)) >= MIN_TEXT)
        labels |= {lab for *_, lab in sra.parse_lines(x["context_window_text_with_labels"], True) if lab}
        questions.append(x["question"])
        covs[t] = Cov(ca, x["context_window_text"], lines)
    for t in cq_tasks:
        covs[t] = Cov(ca, data[t.split("_", 1)[1]]["context"])
    gold_cq = {t: data[t.split("_", 1)[1]]["answer"] for t in cq_tasks}
    for k in sets:
        for r, _ in sets[k].values():
            if r.get("context_chars") is not None and r["context_chars"] != len(covs[r["task_id"]].ctx):
                raise Fail("context length differs from the row")

    def score(r, content):
        if r["task_id"].startswith("oolong_"):
            return score_s1(R, r, content)
        return score_cq(sc, gold_cq[r["task_id"]], content)

    out = {"exploratory": True, "sets": {k: len(v) for k, v in sets.items()}, "checks": {}, "A1": {}, "A2": {}, "A3": {},
           "A4": {}, "A5": {}, "A6": {}, "A7": {}}
    runinfo = {}
    for name, rows in sets.items():
        bench = SETS[name][2]
        chk = collections.Counter()
        info = {}
        for rid, (r, tdir) in sorted(rows.items()):
            turns = turns_of(r, tdir)
            if turns is None:
                chk["no_trajectory"] += 1
                continue
            cov = covs[r["task_id"]]
            checks = checks_of(r, turns)
            for c in checks:
                g, _, _ = check_cov(cov, turns, c["turn"])
                c["re"] = g
                c["content"] = content_at(turns, c["turn"])
                if "cov_any" in c:
                    chk["cov_equal" if all(c[k] == g[k] for k in g) else "cov_differs"] += 1
            # stored changed flags
            gr = r.get("coverage_gate")
            if gr:
                idx = [i for i, c in enumerate(checks) if c["action"] == "prompted"]
                mine = [checks[i + 1]["content"] != checks[i]["content"] if i + 1 < len(checks) else None for i in idx]
                chk["changed_equal" if mine == gr["answer_changed_after_prompt"] else "changed_differs"] += 1
            # final content scores as the row
            if r.get("ended_by") == "answer_ready" and checks:
                s = score(r, checks[-1]["content"])
                stored = r.get("score") if bench == "S1" else score_cq(sc, gold_cq[r["task_id"]], r.get("response"))
                chk["score_equal" if s == stored else "score_differs"] += 1
            info[rid] = {"row": r, "turns": turns, "checks": checks}
        out["checks"][name] = dict(chk)
        runinfo[name] = info

    def final_score(r):
        if r["task_id"].startswith("oolong_"):
            return r.get("score") or 0.0
        return score_cq(sc, gold_cq[r["task_id"]], r.get("response")) if r.get("status") in ("ok", "timeout") else 0.0

    # ---------------- A1, A2, A3, A4 (CF)
    for name in ("CF_S1", "CF_CQ"):
        bench = SETS[name][2]
        info = runinfo[name]
        t1, t2, left, runs_le2 = [], [], [], 0
        codes, outcome, cross = collections.Counter(), collections.Counter(), collections.Counter()
        last_turn_next = 0
        a3 = collections.Counter()
        first_vs_final, gain = collections.Counter(), []
        for rid, x in info.items():
            r, turns, checks = x["row"], x["turns"], x["checks"]
            pr = [c for c in checks if c["action"] == "prompted"]
            if pr:
                t1.append(pr[0]["turn"])
            if len(pr) > 1:
                t2.append(pr[1]["turn"])
            left += [MAX_TURNS - c["turn"] for c in pr]
            runs_le2 += any(MAX_TURNS - c["turn"] <= 2 for c in pr)
            for c in pr:
                t = c["turn"]
                cd, nxt_content = a2_code(covs[r["task_id"]], turns, t, c["content"])
                if cd == "vi":
                    oc = "no_turn"
                else:
                    sub = t + 1 in [k["turn"] for k in checks]
                    oc = ("same" if nxt_content == c["content"] else "changed") if sub else "no_submission"
                    if cd is None:
                        cd = "i" if oc == "same" else "vii"
                    last_turn_next += (t + 1 == MAX_TURNS)
                codes[cd] += 1
                outcome[oc] += 1
                cross[f"{cd}|{oc}"] += 1
            # A3: changed answers after prompts
            for i, c in enumerate(checks):
                if c["action"] == "prompted" and i + 1 < len(checks) and checks[i + 1]["content"] != c["content"]:
                    b, f = score(r, c["content"]), score(r, checks[i + 1]["content"])
                    a3["better" if f > b else "worse" if f < b else "same_score"] += 1
            if checks:
                f0, fn = score(r, checks[0]["content"]), final_score(r)
                first_vs_final["final_better" if fn > f0 else "final_worse" if fn < f0 else "same"] += 1
                gain.append(fn - f0)
        # run-level aggregates of the same codes (added after the first counts were read; for the ranking only)
        rl = collections.Counter()
        for rid, x in info.items():
            r, turns, checks = x["row"], x["turns"], x["checks"]
            pr = [c for c in checks if c["action"] == "prompted"]
            if not pr:
                continue
            cds = [a2_code(covs[r["task_id"]], turns, c["turn"], c["content"])[0] for c in pr]
            rl["prompted"] += 1
            rl["no_iii_after_any_prompt"] += "iii" not in cds
            rl["no_subcall_after_any_prompt"] += not any(cd in ("iii", "iv") for cd in cds)
            ch = (r.get("coverage_gate") or {}).get("answer_changed_after_prompt") or []
            rl["answer_never_changed"] += not any(ch)
            rl["accepted_cap_unchanged"] += any(c["action"] == "accepted_cap" for c in checks) and not any(ch)
            rl["any_prompt_le2_left"] += any(MAX_TURNS - c["turn"] <= 2 for c in pr)
            rl["default_answer_after_prompt"] += r.get("ended_by") == "default_answer"
            rl["final_cov_ge_0.90"] += ((r.get("coverage_gate") or {}).get("end") or {}).get("cov_any", 0) >= THRESHOLD
            f0, fn = score(r, checks[0]["content"]), final_score(r)
            rl["final_better_than_first"] += fn > f0
            rl["final_worse_than_first"] += fn < f0
        out.setdefault("runs_summary", {})[name] = dict(rl)
        out["A1"][name] = {"runs_prompted": len(t1), "prompts": len(left), "turn_first_prompt": dist(t1),
                           "turn_second_prompt": dist(t2), "turns_left_after_prompt": dist(left),
                           "prompts_le2_left": sum(x <= 2 for x in left), "runs_with_prompt_le2_left": runs_le2}
        out["A2"][name] = {"codes": dict(sorted(codes.items(), key=lambda kv: str(kv[0]))), "outcome": dict(outcome),
                           "code_by_outcome": dict(sorted(cross.items())), "next_turn_is_turn_12": last_turn_next}
        # first-answer counterfactual (gate off) over all runs with a check; runs without a check keep their final score
        rs = [x["row"] for x in info.values()]
        f0_all = [score(x["row"], x["checks"][0]["content"]) if x["checks"] else final_score(x["row"]) for x in info.values()]
        out["A3"][name] = {"changed_after_prompt": dict(a3), "runs_with_check": sum(bool(x["checks"]) for x in info.values()),
                           "first_vs_final": dict(first_vs_final), "final_minus_first_points": round(100 * sum(gain) / len(rs), 3),
                           "mean_first_answer_points": round(100 * statistics.mean(f0_all), 3),
                           "mean_final_points": round(100 * statistics.mean(final_score(r) for r in rs), 3)}
    # CF first answer vs B2 (same task, seed): same turn and same content
    for cf, b2 in (("CF_S1", "B2_S1"), ("CF_CQ", "B2_CQ")):
        same, n = collections.Counter(), 0
        for rid, x in runinfo[cf].items():
            y = runinfo[b2].get(rid[:-3] + "_B2")
            if y is None or not x["checks"] or not y["checks"]:
                same["no_pair_check"] += 1
                continue
            same["same_turn_same_content" if (x["checks"][0]["turn"], x["checks"][0]["content"]) ==
                 (y["checks"][0]["turn"], y["checks"][0]["content"]) else "differs"] += 1
        out["A3"][f"{cf}_first_check_vs_{b2}"] = dict(same)
    # A4: default answers
    for name, twin in (("CF_S1", "B2_S1"), ("CF_CQ", "B2_CQ"), ("B2_S1", None), ("B2_CQ", None)):
        c, tw = collections.Counter(), collections.Counter()
        for rid, x in runinfo[name].items():
            r = x["row"]
            if r.get("ended_by") != "default_answer":
                continue
            pr = sum(k["action"] == "prompted" for k in x["checks"])
            if r.get("guard_stop") or r.get("status") == "timeout":
                c["a_guard_or_timeout"] += 1
            elif pr and len(x["turns"]) >= MAX_TURNS:
                c["b_out_of_turns_after_prompt"] += 1
            else:
                c["c_other"] += 1
                c[f"c_other_prompts_{pr}_checks_{len(x['checks'])}"] += 1
            if twin:
                y = runinfo[twin].get(rid[:-3] + "_B2")
                tw["twin_default" if y and y["row"].get("ended_by") == "default_answer" else "twin_answered"] += 1
            c[f"prompts_{pr}"] += 1
        out["A4"][name] = dict(sorted(c.items())) | ({"B2_twin": dict(tw)} if twin else {})
    # A5: CodeQA runs reading almost all of the code
    for name in ("CF_CQ", "B2_CQ", "B1_CQ"):
        recs = []
        for rid, x in runinfo[name].items():
            r, turns = x["row"], x["turns"]
            cv = covs[r["task_id"]]
            prompts = [c["prompt"] for u in turns for b in u["blocks"] for c in b["calls"]]
            outputs = [shown(b) for u in turns for b in u["blocks"]]
            end = cv.gate(prompts, outputs)["cov_any"]
            if end < HIGH_COV:
                continue
            calls = [c for u in turns for b in u["blocks"] for c in b["calls"]]
            idx = ca.ctx_index(cv.ctx)
            ctx_calls = [ca.has_run(cv.ctx, idx, c["prompt"]) for c in calls]
            synth = 0
            for k, c in enumerate(calls):
                if ctx_calls[k]:
                    continue
                earlier = [d["reply"] for d in calls[:k] if len(d["reply"]) >= 100]
                if earlier and ca.find_runs(c["prompt"], earlier, 100):
                    synth += 1
            letters = [sc.read(c["reply"])[0] for c in calls]
            letters = [l for l in letters if l]
            ans = sc.read(r.get("response") or "")[0]
            pr = [k for k in x["checks"] if k["action"] == "prompted"]
            gr = r.get("coverage_gate") or {}
            recs.append({"ctx_calls": sum(ctx_calls), "synth": synth, "has_letter": bool(letters),
                         "ans_eq_last_letter": bool(letters) and ans == letters[-1], "ans_none": ans is None,
                         "correct": final_score(r) == 1.0, "first_cov": x["checks"][0]["re"]["cov_any"] if x["checks"] else None,
                         "prompted": bool(pr), "changed": any(gr.get("answer_changed_after_prompt") or []),
                         "default": r.get("ended_by") == "default_answer"})
        n = len(recs)
        out["A5"][name] = {"runs_end_cov_ge_0.80": n, "of_runs": len(runinfo[name]),
                           "correct": sum(x["correct"] for x in recs),
                           "with_synthesis_subcall": sum(x["synth"] > 0 for x in recs),
                           "with_subcall_letter": sum(x["has_letter"] for x in recs),
                           "answer_eq_last_subcall_letter": sum(x["ans_eq_last_letter"] for x in recs),
                           "answer_unreadable": sum(x["ans_none"] for x in recs),
                           "default_answer": sum(x["default"] for x in recs),
                           "prompted": sum(x["prompted"] for x in recs), "answer_changed_after_prompt": sum(x["changed"] for x in recs),
                           "first_check_cov_ge_0.80": sum((x["first_cov"] or 0) >= HIGH_COV for x in recs),
                           "ctx_calls_median": statistics.median([x["ctx_calls"] for x in recs]) if recs else None}
    # A6: trigger on B1' (S1) and B1 (CodeQA) beside B2
    for name in ("B1R_S1", "B2_S1", "CF_S1", "B1_CQ", "B2_CQ", "CF_CQ"):
        cv_at, left, trig, lines_at, answered = [], [], 0, [], 0
        for rid, x in runinfo[name].items():
            if not x["checks"]:
                continue
            answered += 1
            c = x["checks"][0]
            cv_at.append(c["re"]["cov_any"])
            left.append(MAX_TURNS - c["turn"])
            trig += c["re"]["cov_any"] < THRESHOLD and c["turn"] < MAX_TURNS
            if SETS[name][2] == "S1":
                cov = covs[x["row"]["task_id"]]
                _, p, o = check_cov(cov, x["turns"], c["turn"])
                lines_at.append(cov.line_share(cov.line_set(p + o)))
        out["A6"][name] = {"runs": len(runinfo[name]), "answered": answered, "would_prompt": trig,
                           "cov_at_first_check_mean": mean(cv_at), "cov_at_first_check_median": statistics.median(cv_at) if cv_at else None,
                           "cov_ge_0.90": sum(v >= THRESHOLD for v in cv_at), "turns_left_at_first_check": dist(left),
                           "line_cov_at_first_check_mean": mean(lines_at), "line_cov_ge_0.90": sum((v or 0) >= THRESHOLD for v in lines_at)}
    # A7: what the measure counts (fixed sample + all CF runs)
    for name in ("CF_S1", "CF_CQ", "B1R_S1"):
        per = {}
        for rid, x in sorted(runinfo[name].items()):
            r, turns = x["row"], x["turns"]
            cv = covs[r["task_id"]]
            calls = [c for u in turns for b in u["blocks"] for c in b["calls"]]
            prompts = [c["prompt"] for c in calls]
            outputs = [shown(b) for u in turns for b in u["blocks"]]
            g200 = cv.gate(prompts, outputs)["cov_any"]
            m100 = bytes(p | q for p, q in zip(cv.char_mask(prompts, 100), cv.char_mask(outputs, 100)))
            g100 = m100.count(1) / cv.n
            line = cv.line_share(cv.line_set(prompts + outputs)) if cv.lines is not None else None
            scan = any(ca.whole_scan(b["code"]) for u in turns for b in u["blocks"])
            runs = ca.find_runs(cv.ctx, prompts, 200)
            per_prompt = collections.Counter()
            for s, e, i in runs:
                per_prompt[i] += e - s
            cut = sum(1 for i, c in enumerate(calls) if per_prompt[i] / cv.n >= 0.01 and (c["out_tok"] or 0) >= SUB_MAX_TOKENS)
            short = sum(1 for i, c in enumerate(calls) if not per_prompt[i] and cv.lines is not None and cv.line_set([c["prompt"]]))
            per[rid] = {"g200": g200, "g100": round(g100, 4), "line": line, "scan": scan, "cut_calls": cut,
                        "short_ctx_calls": short, "calls": len(calls),
                        "rnc_line": line is not None and line - g200 >= 0.20, "rnc_100": g100 - g200 >= 0.05,
                        "rnc_scan": scan and g200 < THRESHOLD, "cnp_cut": cut > 0}
        sample = sorted(per)[:SAMPLE]

        def summ(keys):
            xs = [per[k] for k in keys]
            return {"runs": len(xs), "read_not_counted_line_ge_0.20": sum(x["rnc_line"] for x in xs),
                    "read_not_counted_runs100": sum(x["rnc_100"] for x in xs),
                    "read_not_counted_whole_scan": sum(x["rnc_scan"] for x in xs),
                    "read_not_counted_any": sum(x["rnc_line"] or x["rnc_100"] or x["rnc_scan"] for x in xs),
                    "counted_not_processed_cut_reply": sum(x["cnp_cut"] for x in xs),
                    "gate_cov_mean": mean([x["g200"] for x in xs]), "cov_runs100_mean": mean([x["g100"] for x in xs]),
                    "line_cov_mean": mean([x["line"] for x in xs]), "whole_scan_runs": sum(x["scan"] for x in xs),
                    "runs_with_short_ctx_calls": sum(x["short_ctx_calls"] > 0 for x in xs),
                    "short_ctx_calls": sum(x["short_ctx_calls"] for x in xs), "calls": sum(x["calls"] for x in xs)}
        rc = lambda k: f"{code[per_task[k]]}s{per_seed[k]}"
        per_task = {k: runinfo[name][k]["row"]["task_id"] for k in per}
        per_seed = {k: runinfo[name][k]["row"]["seed"] for k in per}
        out["A7"][name] = {"sample": summ(sample), "all": summ(list(per)),
                           "sample_runs": {rc(k): {f: per[k][f] for f in ("rnc_line", "rnc_100", "rnc_scan", "cnp_cut")} | {
                               "gate": per[k]["g200"], "line": None if per[k]["line"] is None else round(per[k]["line"], 4)}
                               for k in sample} if name != "B1R_S1" else None}
    text = json.dumps(out, sort_keys=True)
    hits = sra.output_scan(text, labels, questions)
    if hits[0] or hits[1]:
        raise Fail("output scan: label names or questions in the output")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        if os.path.exists(a.out):
            raise Fail("--out exists")
        out = analyse(a)
        open(a.out, "w").write(json.dumps(out, indent=1, sort_keys=True) + "\n")
        print("written", a.out)
        return 0
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
