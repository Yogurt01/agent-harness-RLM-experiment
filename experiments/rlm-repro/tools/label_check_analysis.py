"""Label-check pilot: analysis (PROPOSED 2026-11-19; Amendment 1 PROPOSED 2026-11-20; family "label-check pilot").

Runs ONCE after the kernel output of both sessions is downloaded. Prints AGGREGATES ONLY: no prompts, questions, label
names, replies or model text; labels never leave memory (output scanned for label names and questions; a hit stops
the script).

Checks after Amendment 1 (2026-11-20, before any reply): A same prompt, Qwen3-4B, seeds 1001-1005 (majority voting,
the baseline); C Qwen3-8B, same prompt and seeds; D other-family model (Mistral-7B-Instruct-v0.3, or the registered
fallback OLMo-2-1124-7B-Instruct), same prompt and seeds; E Qwen3-4B verifies the original label (template of
tools/labelcheck_template_e.json), seeds 1001-1005. B is dropped. G: offline gold checker, descriptive.

Order (fixed; nothing later is computed when an earlier step fails):
  1. Inputs: units and request list rebuilt with tools/labelcheck_prepare.py (pinned files); the rebuilt spec must have
     the registered sha256 (tools/labelcheck_units.json). Replies files: every row's key in the spec, no duplicates.
  2. Validity gates (computed before anything else is read): gate4b, the 50 drawn units re-sent to Qwen3-4B with their
     ORIGINAL prompt and seed; parsed label equal to the designated Step A sample's parsed label (unparsable equals
     unparsable) in >= GATE_MIN of 50, every gate request answered. gate8b likewise for Qwen3-8B against the designated
     S3 sample. gate D: every D request answered and >= D_PARSE_MIN of D's replies parsable. gate4b failed: the gate
     counts are printed, nothing else, exit 3. gate8b failed: C counts as incomplete. gate D failed: D counts as
     incomplete. The other checks are read.
  3. Per check X in {A, C, D, E}: complete = every request of X answered without error (and its gate passed); the
     parse rate of its replies is printed. Checked label of a unit = the plurality of X's parsable replies when unique;
     a tie for the top or no parsable reply keeps the original label (rule fixed before any reply).
  4. Label level (descriptive): accuracy original and checked; fixes (original wrong -> checked correct) and breaks
     (original correct -> checked wrong) with their rates and the exact McNemar p (no Holm, not a decision input);
     error overlap per parsable reply; repeats of the original wrong label; unparsable replies; ties.
  5. Answer level (S1 depth-1 runs in rule-resolved tasks, the errors-only answer of commit 822da80, the functions of
     tools/subcall_repeat_analysis.py unchanged): each run's parsed label of a question replaced by the question's
     checked label where the check gives a unique plurality (else the run's own label kept); runs FIXED (errors-only
     answer differed from the gold answer, now equal) and BROKEN (equal, now differs); "important errors" at the line
     level, with the relevance rule of 822da80 (the gold or the parsed label among the labels the question names):
     relevant errors corrected and relevant errors introduced. Self-check: without replacement the recorded counts are
     reproduced (S1: argmax 2 of 2, argmin 3 of 3, compare_two 12 of 29, count_one 15 of 16 runs differ).
  6. Primary test per check: exact two-sided binomial test of fixed against broken (p = 1/2); Holm over {A, C, D, E}
     at ALPHA; an incomplete check enters Holm with p = 1.
  7. Decision per check: GO iff fixed - broken >= NET_RUNS_MIN, Holm rejects, and fixed > broken; otherwise STOP with
     the reason. GO = the check goes on to the full method experiment with a root.
  8. G (offline gold checker, descriptive, no test): on the same runs, the checked labels are set to gold under three
     selection rules that use observable information only: G-all (every single-question label of the run), G-named
     (only labels whose parsed label is one the task question names), G-random (as many labels per run as G-named,
     drawn by sha256); number of checks, runs fixed and broken.

Usage (from experiments/rlm-repro/; once, after both sessions):
  .venv/bin/python -I -B tools/label_check_analysis.py --shards '<scratch>/shards19/data/*.parquet' \
      --replies outputs/labelcheck/s1/labelcheck/replies.jsonl outputs/labelcheck/s2/labelcheck/replies.jsonl \
      --out outputs/labelcheck_analysis.txt
Exit codes: 0 done; 2 input or self-check error (nothing written); 3 gate4b failed (gate counts only).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, math, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ALPHA, GATE_MIN, GATE_N, NET_RUNS_MIN, D_PARSE_MIN = 0.05, 48, 50, 14, 0.80
CHECKS = ("A", "C", "D", "E")
G_SALT = "label-check G-random"
RECORDED_QB = {"argmax": (2, 2), "argmin": (3, 3), "compare_two": (29, 12), "count_one": (16, 15)}  # runs, differ
STATUS = ("Label-check pilot (family \"label-check pilot\", Amendment 1): offline, no root; the answer level is the "
          "errors-only upper bound, not an end-to-end score.")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: test_label_check_analysis.py)
def checked_label(orig, replies):
    """Plurality of the parsable replies (None = unparsable) when unique; else the original label. Returns (label,
    how) with how in {"plurality", "tie", "none"}."""
    cnt = Counter(r for r in replies if r is not None)
    if not cnt:
        return orig, "none"
    top = cnt.most_common()
    if len(top) > 1 and top[0][1] == top[1][1]:
        return orig, "tie"
    return top[0][0], "plurality"


def gate(orig, regen):
    """orig, regen: {unit: label or None}. Matches = equal parsed labels (None == None counts); passes iff every
    unit has a re-sent reply and matches >= GATE_MIN."""
    missing = [u for u in orig if u not in regen]
    match = sum(u in regen and regen[u] == orig[u] for u in orig)
    return {"units": len(orig), "answered": len(orig) - len(missing), "matches": match,
            "passed": int(not missing and len(orig) == GATE_N and match >= GATE_MIN)}


def d_gate(listed, answered, parsable):
    """Gate of D (no earlier runs to compare with): every request answered and >= D_PARSE_MIN of the replies
    parsable."""
    rate = parsable / answered if answered else 0.0
    return {"listed": listed, "answered": answered, "parsable": parsable, "parse_rate_pct": round(100 * rate, 1),
            "passed": int(listed > 0 and answered == listed and rate >= D_PARSE_MIN)}


def binom_exact(b, c):
    """Two-sided exact binomial test of b against c with p = 1/2 (= exact McNemar): min(1, 2 P(X <= min(b, c)));
    1 when b + c = 0."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


mcnemar_exact = binom_exact


def holm(ps, alpha=ALPHA):
    """{name: p} -> {name: rejected 0/1}; step-down, stops at the first non-rejection."""
    order = sorted(ps, key=lambda k: (ps[k], k))
    rej, m = {k: 0 for k in ps}, len(ps)
    for i, k in enumerate(order):
        if ps[k] <= alpha / (m - i):
            rej[k] = 1
        else:
            break
    return rej


def label_measures(items):
    """items: list of (gold, original label or None, [reply labels or None]). Unit-level measures of one check."""
    m = Counter()
    rw_ow = rw_oc = n_ow = n_oc = same_wrong = n_pw = 0
    for gold, orig, reps in items:
        chk, how = checked_label(orig, reps)
        m["units"] += 1
        m[f"checked_{how}"] += 1
        oc, cc = orig == gold, chk == gold
        m["orig_correct"] += oc
        m["checked_correct"] += cc
        m["fixes"] += (not oc) and cc
        m["breaks"] += oc and not cc
        m["replies"] += len(reps)
        m["replies_unparsable"] += sum(r is None for r in reps)
        parsed = [r for r in reps if r is not None]
        if oc:
            n_oc += len(parsed)
            rw_oc += sum(r != gold for r in parsed)
        else:
            n_ow += len(parsed)
            rw_ow += sum(r != gold for r in parsed)
        if orig is not None and not oc:
            m["orig_parsable_wrong"] += 1
            n_pw += len(parsed)
            same_wrong += sum(r == orig for r in parsed)
            m["checked_equals_orig_wrong"] += chk == orig
    m["orig_wrong"] = m["units"] - m["orig_correct"]
    pc = lambda a, b: round(100 * a / b, 1) if b else None
    return {**dict(m),
            "acc_orig_pct": pc(m["orig_correct"], m["units"]), "acc_checked_pct": pc(m["checked_correct"], m["units"]),
            "fix_rate_pct": pc(m["fixes"], m["orig_wrong"]), "break_rate_pct": pc(m["breaks"], m["orig_correct"]),
            "mcnemar_p_descriptive": round(binom_exact(m["fixes"], m["breaks"]), 6),
            "p_reply_wrong_given_orig_wrong_pct": pc(rw_ow, n_ow),
            "p_reply_wrong_given_orig_correct_pct": pc(rw_oc, n_oc),
            "replies_repeating_orig_wrong_label_pct": pc(same_wrong, n_pw),
            "replies_unparsable_pct": pc(m["replies_unparsable"], m["replies"])}


def errors_only_answer(sra, rule, gl, pr, gold_ans):
    """gl: (date, user, question, gold lower) lines; pr: {question: label or None}. Equal to the gold answer or not
    (commit 822da80 definition: gold labels on in-scope lines except the run's wrong parsed labels)."""
    lines = []
    for d, u, q, lab in gl:
        if sra.in_scope(rule, d, u):
            p = pr.get(q)
            lines.append((u, p if (p is not None and p != lab) else lab))
    return sra.answer_of(rule, lines) == gold_ans


def important_changes(sra, rule, gl, before, after):
    """Line level, in-scope lines only: relevant errors corrected and relevant errors introduced (relevance rule of
    822da80: the gold label or the wrong label among the labels the question names)."""
    fixed = broken = 0
    for d, u, q, lab in gl:
        if q not in before or not sra.in_scope(rule, d, u):
            continue
        p, n = before[q], after.get(q)
        b_err, a_err = p is not None and p != lab, n is not None and n != lab
        fixed += b_err and sra.relevant(rule, lab, p) and not a_err
        broken += (not b_err) and a_err and sra.relevant(rule, lab, n)
    return fixed, broken


def answer_level(sra, tasks_qb, check):
    """tasks_qb: list of (kind, rule, gl, gold answer, [(run key, {question: label})], {question: unit id}); check:
    {unit id: checked label} (only units whose check gives a unique plurality). Returns per kind: runs, differ before,
    fixed, broken, important errors fixed and introduced."""
    out = {}
    for kind, rule, gl, g_ans, runs, uid in tasks_qb:
        a = out.setdefault(kind, Counter())
        for _, pr in runs:
            if not pr:
                continue
            before = errors_only_answer(sra, rule, gl, pr, g_ans)
            new = {q: (check[uid[q]] if uid.get(q) in check else lab) for q, lab in pr.items()}
            after = errors_only_answer(sra, rule, gl, new, g_ans)
            a["runs"] += 1
            a["differ_before"] += not before
            a["fixed"] += (not before) and after
            a["broken"] += before and not after
            f, b = important_changes(sra, rule, gl, pr, new)
            a["important_fixed"] += f
            a["important_broken"] += b
    return out


def g_select(rule, pr, uid, run_key, policy):
    """The questions a gold checker checks in one run, from observable information only."""
    named = [q for q, p in pr.items() if p is not None and p in rule["candidates"]]
    if policy == "G-all":
        return set(pr)
    if policy == "G-named":
        return set(named)
    order = sorted(pr, key=lambda q: hashlib.sha256(f"{G_SALT}\x1f{run_key}\x1f{uid.get(q, q)}".encode()).hexdigest())
    return set(order[:len(named)])


def g_checker(sra, tasks_qb):
    """G (descriptive): per policy, checks made, runs, runs whose errors-only answer differs before, fixed, broken."""
    out = {}
    for policy in ("G-all", "G-named", "G-random"):
        a = out.setdefault(policy, Counter())
        for kind, rule, gl, g_ans, runs, uid in tasks_qb:
            gold_of = {q: lab for _, _, q, lab in gl}
            for key, pr in runs:
                if not pr:
                    continue
                sel = g_select(rule, pr, uid, key, policy)
                new = {q: (gold_of.get(q, p) if q in sel else p) for q, p in pr.items()}
                before = errors_only_answer(sra, rule, gl, pr, g_ans)
                after = errors_only_answer(sra, rule, gl, new, g_ans)
                a["runs"] += 1
                a["checks"] += len(sel)
                a["labels"] += len(pr)
                a["differ_before"] += not before
                a["fixed"] += (not before) and after
                a["broken"] += before and not after
    return out


def decide(p_rej, fixed, broken, incomplete=None):
    """Amendment 1: GO iff net fixed runs >= NET_RUNS_MIN, Holm rejects the binomial test, and fixed > broken."""
    if incomplete:
        return "STOP", f"incomplete ({incomplete})"
    net = fixed - broken
    if net < NET_RUNS_MIN:
        return "STOP", f"answer-level net fixed runs {net} < {NET_RUNS_MIN}"
    if not p_rej:
        return "STOP", "binomial test of fixed against broken not rejected (Holm)"
    if fixed <= broken:
        return "STOP", "fixed <= broken"
    return "GO", "net fixed runs >= the threshold and the binomial test rejected with fixed > broken"


# ---------------------------------------------------------------- analysis
def analyse(U, refs, req, got, lab, answer_fn, g_fn=None):
    """Steps 2-8 on in-memory inputs. U: {unit: (..., gold [2], ..., original label [5])}; refs: {gate name: {unit:
    original label}}; req: request list; got: {key: reply row}; lab(row) -> parsed label or None; answer_fn(checks) ->
    {kind: Counter(...)}, with checks = {} giving the baseline; g_fn() -> G counts or None. Returns (lines, exit code)."""
    out = [STATUS, ""]
    g = {}
    for name, ref in refs.items():
        regen = {}
        for u in ref:
            r = got.get(f"{name}|{u}|0")
            if r is not None and r.get("error") is None:
                regen[u] = lab(r)
        g[name] = gate(ref, regen)
    xs_d = [x for x in req if x["arm"] == "D"]
    rows_d = [got[x["key"]] for x in xs_d if x["key"] in got and got[x["key"]].get("error") is None]
    g["gateD"] = d_gate(len(xs_d), len(rows_d), sum(lab(r) is not None for r in rows_d))
    out.append("## Validity gates")
    for name in ("gate4b", "gate8b"):
        x = g[name]
        out.append(f"{name} (original prompt and seed re-sent): units {x['units']}, answered {x['answered']}, matches "
                   f"{x['matches']} (threshold {GATE_MIN} of {GATE_N}); passed (1 = yes) {x['passed']}")
    x = g["gateD"]
    out.append(f"gateD (every request answered, parse rate >= {int(100 * D_PARSE_MIN)}%): listed {x['listed']}, "
               f"answered {x['answered']}, parsable {x['parsable']} ({x['parse_rate_pct']}%); passed (1 = yes) "
               f"{x['passed']}")
    served = sorted({r.get("served") for r in rows_d if r.get("served")})
    out.append(f"D served model(s): {', '.join(served) if served else 'none'}")
    if not g["gate4b"]["passed"]:
        out.append("gate4b failed: by the pre-registered rule nothing else is read.")
        return out, 3
    ids = sorted(U)
    res, ps, why_inc, checks = {}, {}, {}, {}
    for X in CHECKS:
        xs = [x for x in req if x["arm"] == X]
        why_inc[X] = None
        if not xs or not all(x["key"] in got and got[x["key"]].get("error") is None for x in xs):
            why_inc[X] = "requests without a reply"
        if X == "C" and not g["gate8b"]["passed"]:
            why_inc[X] = "gate8b failed"
        if X == "D" and not g["gateD"]["passed"]:
            why_inc[X] = "gate D failed"
        reps = {u: [] for u in ids}
        for x in xs:
            r = got.get(x["key"])
            if r is not None and r.get("error") is None:
                reps[x["unit"]].append(lab(r))
        res[X] = label_measures([(U[u][2], U[u][5], reps[u]) for u in ids])
        cl = {u: checked_label(U[u][5], reps[u]) for u in ids}
        checks[X] = {u: v[0] for u, v in cl.items() if v[1] == "plurality"}
    base = answer_fn({})
    max_fix = sum(v["differ_before"] for v in base.values())
    n_runs = sum(v["runs"] for v in base.values())
    tots = {}
    for X in CHECKS:
        tot = Counter()
        for v in (answer_fn(checks[X]).values() if why_inc[X] is None else []):
            tot.update(v)
        tots[X] = tot
        ps[X] = binom_exact(tot["fixed"], tot["broken"]) if why_inc[X] is None else 1.0
    rej = holm(ps)
    out.append("")
    out.append(f"## Checks (primary: answer level; Holm over {{A, C, D, E}} at {ALPHA}; GO needs fixed - broken >= "
               f"{NET_RUNS_MIN}, the binomial test rejected and fixed > broken)")
    out.append(f"Answer level: {n_runs} S1 depth-1 runs with single-question sub-calls in rule-resolved tasks; runs whose "
               f"errors-only answer differs from gold (most runs a check can fix) {max_fix}")
    for X in CHECKS:
        r, tot = res[X], tots[X]
        parse = None if not r["replies"] else round(100 * (r["replies"] - r["replies_unparsable"]) / r["replies"], 1)
        out.append(f"{X}: parse rate of replies {parse}% ({r['replies'] - r['replies_unparsable']} of {r['replies']}); "
                   f"incomplete: {why_inc[X] or 'no'}")
        out.append(f"{X}: label level (descriptive) {json.dumps(r, sort_keys=True)}")
        if why_inc[X] is None:
            out.append(f"{X}: answer level fixed {tot['fixed']}, broken {tot['broken']}, net "
                       f"{tot['fixed'] - tot['broken']} of {tot['runs']} runs (at most {max_fix} can be fixed); "
                       f"important errors corrected {tot['important_fixed']}, introduced {tot['important_broken']}")
        out.append(f"{X}: exact binomial test of fixed against broken p = {ps[X]:.6f}; Holm rejected (1 = yes) {rej[X]}")
        d, why = decide(rej[X], tot["fixed"], tot["broken"], why_inc[X])
        out.append(f"{X}: DECISION {d} ({why})")
    if g_fn is not None:
        out.append("")
        out.append("## G: offline gold checker (descriptive, no test; selection from observable information only)")
        for policy, a in g_fn().items():
            out.append(f"{policy}: runs {a['runs']}, single-question labels {a['labels']}, checks {a['checks']}; runs "
                       f"whose errors-only answer differs from gold {a['differ_before']}; fixed {a['fixed']}, broken "
                       f"{a['broken']}")
    out.append("")
    out.append("Limits: 747 questions from 2 context windows; the 50 runs come from 36 tasks over the same 2 windows, so "
               "runs are not independent and the binomial p-values are approximate; one designated original sample per "
               "question (one root's wording); A, C, D and E have 5 replies per unit; offline, no root; the answer level "
               "is the errors-only upper bound, not a run score.")
    return out, 0


def qb_tasks(inp, shards, prep, sra, sa):
    """S1 rule-resolved tasks for the answer level: (kind, rule, gold lines, gold answer, [(run key, per-run labels)],
    question -> unit id), with the per-run labels built as tools/subcall_repeat_analysis.py builds them."""
    L = inp["labels"]
    import pyarrow.parquet as pq
    runs, tasks, rows0, tables = inp["s1"]
    paths = sra.load_shards(shards)
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        paths[prep.SHARD], columns=["id", "dataset", "context_window_id", "context_window_text_with_labels", "question",
                                    "task", "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks])]).to_pylist()}
    per_run = {}
    for run_ in runs:
        t = run_["task"]
        T = tables[t]
        pr = {}
        for it in sa.cov.traj_lines(run_["traj"])[1:]:
            for cb in it.get("code_blocks") or []:
                for c in (cb.get("result") or {}).get("rlm_calls") or []:
                    h = T.hits(T.prompt_text(c.get("prompt")))
                    if len(h) != 1 or T.gold.get(T.questions[h[0]]) is None:
                        continue
                    q = T.questions[h[0]]
                    lb = sa.parse_label((c.get("response") if isinstance(c.get("response"), str) else "").lower(), L)
                    if q not in pr or (pr[q] is None and lb is not None):
                        pr[q] = lb
        per_run[(t, run_["seed"])] = pr
    tasks_qb = []
    for t in tasks:
        x = rows[t]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        if rule["kind"] in ("excluded", "label_independent"):
            continue
        gl = [(d, u, q, lb.lower()) for d, u, q, lb in sra.parse_lines(x["context_window_text_with_labels"], True)]
        insc = [(u, lb) for d, u, q, lb in gl if sra.in_scope(rule, d, u)]
        g_ans = sra.answer_of(rule, insc)
        if g_ans is None or g_ans != sra.norm_answer(x["answer"]):
            continue  # S1: none (gold reproduced 36 of 36)
        uid = {q: prep.unit_id(x["context_window_id"], q) for q in tables[t].questions}
        tasks_qb.append((rule["kind"], rule, gl, g_ans,
                         [(f"{t}|{s}", per_run.get((t, s)) or {}) for s in sra.SEEDS], uid))
    return tasks_qb


def run(a):
    prep = load("labelcheck_prepare", os.path.join(HERE, "labelcheck_prepare.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    try:
        inp = prep.build(a.shards, os.path.join(HERE, "labelcheck_template_e.json"))
        req = prep.requests(inp)
    except prep.Fail as e:
        raise Fail(str(e))
    reg = json.load(open(os.path.join(HERE, "labelcheck_units.json")))
    if hashlib.sha256(prep.spec_bytes(req)).hexdigest() != reg["spec_sha256"]:
        raise Fail("rebuilt spec sha256 differs from the registered one")
    L = inp["labels"]
    keys = {x["key"]: x for x in req}
    got = {}
    for path in ([] if a.self_check_only else a.replies):
        for line in open(path):
            r = json.loads(line)
            if r["key"] not in keys:
                raise Fail("reply row with a key outside the spec")
            if r["key"] in got:
                raise Fail("duplicate reply key")
            got[r["key"]] = r
    if a.self_check_only:  # step 1 and the answer-level self-check only; reads no reply, computes no G
        base = answer_level(sra, qb_tasks(inp, a.shards, prep, sra, sa), {})
        ok = {k: (v["runs"], v["differ_before"]) for k, v in base.items()} == RECORDED_QB
        if not ok:
            raise Fail("answer-level self-check: recorded errors-only counts not reproduced")
        return (f"self-check only: spec sha256 as registered; units {len(inp['units'])}; requests {len(req)}; "
                f"answer-level baseline reproduces the recorded errors-only counts (1 = yes) {int(ok)}; runs "
                f"{sum(v['runs'] for v in base.values())}, of which errors-only answer differs from gold (most runs a "
                f"check can fix) {sum(v['differ_before'] for v in base.values())}"), 0
    lab = lambda r: sa.parse_label((r.get("reply") or "").lower(), L) if r and r.get("error") is None else "MISSING"
    U, G8 = inp["units"], inp["gate8b"]
    refs = {"gate4b": {u: U[u][5] for u in prep.gate_pick(sorted(U), "4b")}, "gate8b": {u: v[5] for u, v in G8.items()}}
    tables = inp["s1"][3]
    state = {}

    def tasks():
        if "tasks_qb" not in state:  # built only after the gates
            state["tasks_qb"] = qb_tasks(inp, a.shards, prep, sra, sa)
            base = answer_level(sra, state["tasks_qb"], {})
            if {k: (v["runs"], v["differ_before"]) for k, v in base.items()} != RECORDED_QB:
                raise Fail("answer-level self-check: recorded errors-only counts not reproduced")
        return state["tasks_qb"]

    lines, code = analyse(U, refs, req, got, lab, lambda checks: answer_level(sra, tasks(), checks),
                          lambda: g_checker(sra, tasks()))
    text = "\n".join(lines)
    hits = sra.output_scan(text, set(L), {q for T in tables.values() for q in T.questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text, code


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--replies", nargs="+", default=[])
    ap.add_argument("--out", default="")
    ap.add_argument("--self-check-only", action="store_true",
                    help="inputs and the answer-level self-check only (no reply read, no G, nothing written)")
    a = ap.parse_args(argv)
    if a.self_check_only:
        try:
            text, code = run(a)
        except Fail as e:
            print(f"FAIL: {e}", file=sys.stderr)
            return 2
        print(text)
        return code
    if not a.replies or not a.out:
        print("FAIL: --replies and --out are required", file=sys.stderr)
        return 2
    if os.path.exists(a.out):
        print("FAIL: --out exists (the analysis runs once)", file=sys.stderr)
        return 2
    try:
        text, code = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.out, "w") as f:
        f.write(text + "\n")
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
