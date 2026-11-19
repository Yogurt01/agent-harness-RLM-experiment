"""Label-check pilot: analysis (PROPOSED 2026-11-19; family "label-check pilot").

Runs ONCE after the kernel output is downloaded. Prints AGGREGATES ONLY: no prompts, questions, label names, replies or
model text; labels never leave memory (output scanned for label names and questions; a hit stops the script).

Order (fixed; nothing later is computed when an earlier step fails):
  1. Inputs: units and request list rebuilt with tools/labelcheck_prepare.py (pinned files); the rebuilt spec must have
     the registered sha256 (tools/labelcheck_units.json). Replies file: every row's key in the spec, no duplicates.
  2. Validity gates (computed before anything else is read): gate4b, the 50 drawn units re-sent to Qwen3-4B with their
     ORIGINAL prompt and seed; parsed label equal to the designated Step A sample's parsed label (unparsable equals
     unparsable) in >= GATE_MIN of 50, every gate request answered. gate8b likewise for Qwen3-8B against the designated
     S3 sample. gate4b failed: the gate counts are printed, nothing else, exit 3. gate8b failed: check C counts as
     incomplete; A and B are read.
  3. Per check X in {A, B, C}: complete = every request of X answered without error (and, for C, gate8b passed); an
     incomplete check gets p = 1 in Holm and STOP ("incomplete"); the parse rate of its replies is printed. Checked
     label of a unit = the plurality of X's parsable replies when unique; a tie for the top or no parsable reply keeps
     the original label (rule fixed before any reply).
  4. Measures per check (unit level; original = designated sample's parsed label, unparsable counted wrong): accuracy
     original and checked; fixes b (original wrong -> checked correct) and breaks c (original correct -> checked
     wrong), their rates; error overlap per parsable reply: P(reply wrong | original wrong) and P(reply wrong |
     original correct); among units whose original is a parsable wrong label: share of parsable replies equal to it and
     units whose checked label equals it; unparsable replies; ties; units without a parsable reply.
  5. Primary test per check: exact McNemar (two-sided binomial on b vs c); Holm over {A, B, C} at ALPHA.
  6. Answer level (S1 depth-1 runs, the errors-only answer of commit 822da80, tools/subcall_repeat_analysis.py
     functions unchanged): each run's parsed label of a question replaced by the question's checked label where the
     check gives a unique plurality (else the run's own label kept); runs whose errors-only answer is fixed (differed
     from the gold answer, now equal) and broken (equal, now differs); the runs that differ before replacement
     (the most a check can fix) are printed. Self-check: without replacement the recorded
     counts are reproduced (S1: argmax 2 of 2, argmin 3 of 3, compare_two 12 of 29, count_one 15 of 16 runs differ).
  7. Decision per check: GO iff Holm rejects for X, b > c, and fixed - broken >= NET_RUNS_MIN at the answer level;
     otherwise STOP with the reason. GO = the check goes on to the full method experiment with a root.

Usage (from experiments/rlm-repro/; once):
  .venv/bin/python -I -B tools/label_check_analysis.py --shards '<scratch>/shards19/data/*.parquet' \
      --replies outputs/labelcheck/labelcheck/replies.jsonl --out outputs/labelcheck_analysis.txt
Exit codes: 0 done (also when gate8b failed: C STOP); 2 input or self-check error (nothing written); 3 gate4b failed
(gate counts only).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, math, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ALPHA, GATE_MIN, GATE_N, NET_RUNS_MIN = 0.05, 48, 50, 14
CHECKS = ("A", "B", "C")
RECORDED_QB = {"argmax": (2, 2), "argmin": (3, 3), "compare_two": (29, 12), "count_one": (16, 15)}  # runs, differ
STATUS = "Label-check pilot (family \"label-check pilot\"): label level, offline, no root; not an end-to-end score."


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


def mcnemar_exact(b, c):
    """Two-sided exact McNemar: binomial(b + c, 1/2), p = min(1, 2 P(X <= min(b, c))); 1 when b + c = 0."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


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


def answer_level(sra, tasks_qb, check):
    """tasks_qb: list of (kind, rule, gl, gold answer, [per-run {question: label}], {question: unit id}); check:
    {unit id: checked label} (only units whose check gives a unique plurality). Returns per kind: runs, differ before,
    fixed, broken."""
    out = {}
    for kind, rule, gl, g_ans, runs, uid in tasks_qb:
        a = out.setdefault(kind, Counter())
        for pr in runs:
            if not pr:
                continue
            before = errors_only_answer(sra, rule, gl, pr, g_ans)
            new = {q: (check[uid[q]] if uid.get(q) in check else lab) for q, lab in pr.items()}
            after = errors_only_answer(sra, rule, gl, new, g_ans)
            a["runs"] += 1
            a["differ_before"] += not before
            a["fixed"] += (not before) and after
            a["broken"] += before and not after
    return out


def decide(p_rej, b, c, net_runs, incomplete=None):
    """incomplete: None, or the reason (requests without a reply; gate8b failed for C)."""
    if incomplete:
        return "STOP", f"incomplete ({incomplete})"
    if not p_rej:
        return "STOP", "McNemar not rejected (Holm)"
    if b <= c:
        return "STOP", "rejected with breaks >= fixes (the check makes labels worse)"
    if net_runs < NET_RUNS_MIN:
        return "STOP", f"label gain detected, but answer-level net fixed runs {net_runs} < {NET_RUNS_MIN}"
    return "GO", "label gain detected and answer-level net fixed runs >= the threshold"


# ---------------------------------------------------------------- analysis
def analyse(U, refs, req, got, lab, answer_fn):
    """Steps 2-7 on in-memory inputs. U: {unit: (..., gold [2], ..., original label [5])}; refs: {gate name: {unit:
    original label}}; req: request list; got: {key: reply row}; lab(row) -> parsed label or None; answer_fn(checks) ->
    {kind: Counter(runs, differ_before, fixed, broken)}, with checks = {} giving the baseline. Returns (lines, exit code).
    gate4b failed: gate counts only, exit 3. gate8b failed: C counts as incomplete (p = 1 in Holm, STOP); A and B read."""
    out = [STATUS, ""]
    g = {}
    for name, ref in refs.items():
        regen = {}
        for u in ref:
            r = got.get(f"{name}|{u}|0")
            if r is not None and r.get("error") is None:
                regen[u] = lab(r)
        g[name] = gate(ref, regen)
    out.append("## Validity gates (original prompt and seed re-sent; parsed label equal to the original sample's)")
    for name in ("gate4b", "gate8b"):
        x = g[name]
        out.append(f"{name}: units {x['units']}, answered {x['answered']}, matches {x['matches']} "
                   f"(threshold {GATE_MIN} of {GATE_N}); passed (1 = yes) {x['passed']}")
    if not g["gate4b"]["passed"]:
        out.append("gate4b failed: by the pre-registered rule nothing else is read.")
        return out, 3
    if not g["gate8b"]["passed"]:
        out.append("gate8b failed: by the pre-registered rule check C counts as incomplete (p = 1 in Holm, STOP); "
                   "A and B are read.")
    ids = sorted(U)
    res, ps, why_inc, checks = {}, {}, {}, {}
    for X in CHECKS:
        xs = [x for x in req if x["arm"] == X]
        why_inc[X] = None
        if not all(x["key"] in got and got[x["key"]].get("error") is None for x in xs):
            why_inc[X] = "requests without a reply"
        if X == "C" and not g["gate8b"]["passed"]:
            why_inc[X] = "gate8b failed"
        reps = {u: [] for u in ids}
        for x in xs:
            r = got.get(x["key"])
            if r is not None and r.get("error") is None:
                reps[x["unit"]].append(lab(r))
        res[X] = label_measures([(U[u][2], U[u][5], reps[u]) for u in ids])
        ps[X] = mcnemar_exact(res[X]["fixes"], res[X]["breaks"]) if why_inc[X] is None else 1.0
        cl = {u: checked_label(U[u][5], reps[u]) for u in ids}
        checks[X] = {u: v[0] for u, v in cl.items() if v[1] == "plurality"}
    rej = holm(ps)
    base = answer_fn({})
    max_fix = sum(v["differ_before"] for v in base.values())
    n_runs = sum(v["runs"] for v in base.values())
    out.append("")
    out.append(f"## Checks (units {len(ids)}; Holm over {{A, B, C}} at {ALPHA}; GO needs rejection, fixes > breaks and "
               f"answer-level net fixed runs >= {NET_RUNS_MIN})")
    out.append(f"Answer level: {n_runs} S1 depth-1 runs with single-question sub-calls in rule-resolved tasks; runs whose "
               f"errors-only answer differs from gold (most runs a check can fix) {max_fix}")
    for X in CHECKS:
        r = res[X]
        tot = Counter()
        for v in answer_fn(checks[X]).values() if why_inc[X] is None else []:
            tot.update(v)
        net = tot["fixed"] - tot["broken"]
        d, why = decide(rej[X], r["fixes"], r["breaks"], net, why_inc[X])
        parse = None if not r["replies"] else round(100 * (r["replies"] - r["replies_unparsable"]) / r["replies"], 1)
        out.append(f"{X}: parse rate of replies {parse}% ({r['replies'] - r['replies_unparsable']} of {r['replies']}); "
                   f"incomplete: {why_inc[X] or 'no'}")
        out.append(f"{X}: measures {json.dumps(r, sort_keys=True)}")
        out.append(f"{X}: exact McNemar b = {r['fixes']}, c = {r['breaks']}, p = {ps[X]:.6f}; Holm rejected (1 = yes) "
                   f"{rej[X]}")
        if why_inc[X] is None:
            out.append(f"{X}: answer level fixed {tot['fixed']}, broken {tot['broken']}, net {net} of {tot['runs']} runs "
                       f"(at most {max_fix} can be fixed)")
        out.append(f"{X}: DECISION {d} ({why})")
    out.append("")
    out.append("Limits: 747 questions from 2 context windows (not independent; McNemar p-values assume independent "
               "units); one designated original sample per question (one root's wording); B has 3 replies per unit, A "
               "and C 5; label level only, offline, no root; the answer level is the errors-only upper bound, not a run "
               "score.")
    return out, 0


def qb_tasks(inp, shards, prep, sra, sa):
    """S1 rule-resolved tasks for the answer level: (kind, rule, gold lines, gold answer, per-run labels,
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
        tasks_qb.append((rule["kind"], rule, gl, g_ans, [per_run.get((t, s)) or {} for s in sra.SEEDS], uid))
    return tasks_qb


def run(a):
    prep = load("labelcheck_prepare", os.path.join(HERE, "labelcheck_prepare.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    try:
        inp = prep.build(a.shards, os.path.join(HERE, "labelcheck_templates.json"))
        req = prep.requests(inp)
    except prep.Fail as e:
        raise Fail(str(e))
    reg = json.load(open(os.path.join(HERE, "labelcheck_units.json")))
    if hashlib.sha256(prep.spec_bytes(req)).hexdigest() != reg["spec_sha256"]:
        raise Fail("rebuilt spec sha256 differs from the registered one")
    L = inp["labels"]
    keys = {x["key"]: x for x in req}
    got = {}
    for line in (open(a.replies) if not a.self_check_only else []):
        r = json.loads(line)
        if r["key"] not in keys:
            raise Fail("reply row with a key outside the spec")
        if r["key"] in got:
            raise Fail("duplicate reply key")
        got[r["key"]] = r
    if a.self_check_only:  # steps 1 and the answer-level self-check only; reads no reply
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

    def answer_fn(checks):
        if "tasks_qb" not in state:  # built only after the gates (step 6)
            state["tasks_qb"] = qb_tasks(inp, a.shards, prep, sra, sa)
            base = answer_level(sra, state["tasks_qb"], {})
            if {k: (v["runs"], v["differ_before"]) for k, v in base.items()} != RECORDED_QB:
                raise Fail("answer-level self-check: recorded errors-only counts not reproduced")
        return answer_level(sra, state["tasks_qb"], checks)

    lines, code = analyse(U, refs, req, got, lab, answer_fn)
    text = "\n".join(lines)
    hits = sra.output_scan(text, set(L), {q for T in tables.values() for q in T.questions})
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text, code


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--replies", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--self-check-only", action="store_true",
                    help="inputs and the answer-level self-check only (no reply read, nothing written)")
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
