"""Answer-driven sub-calls: task-level policy simulator (2026-11-30; written and tested on SYNTHETIC data before any real
reply was simulated). Goal (the mentor's direction of 2026-11-30): what the root needs from its sub-calls to answer
correctly with the fewest sub-calls. This module is a library: it holds no loader for real replies (the loader of the
full-coverage replay is a separate, later step; the 131K replies are sealed, docs/gap1-go-stop-rules.md, "Full-coverage
replay for answer-driven sub-calls (data collection)"). It prints and stores aggregates only.

Inputs (built by the caller):
  task     {"id", "rule" (as tools/subcall_repeat_analysis.scope_rule: kind, candidates, scope), "lines": [(date, user,
           unit id)] for EVERY line of the task's window, "gold": the gold answer string}; the policies use the task's
           in-scope lines (scope from date and user, which need no label: `in_scope(rule, date, user)`);
  seqs     {unit id: [20 labels or None]}: the R1-keyed replies of a unit in the fixed order REPLY_ORDER (index 0 = the
           first ask = batching W0, seed 1001; then W1-W3 with seed 1001; then seeds 1002-1005, each over W0-W3); None =
           an unreadable reply (it costs an ask, gives no label; a line without a label counts for no label);
  ops      answer_of(rule, [(user, label or None)]) and in_scope(rule, date, user) (tools/subcall_repeat_analysis).
Policies (cost = asks of a question; calls = ceil(asks / K_BATCH)); "comparison" = compare_two, argmax, argmin:
  B-all   every in-scope line asked once, duplicates not merged: the m-th line of a unit takes the unit's reply m
          (cyclic beyond 20, counted in `cycled`);
  P0      every distinct in-scope question asked once (reply 0); its label goes to all its lines;
  P1      (comparison) as P0 in a random order; stop as soon as the lines not yet asked cannot change the answer
          (compare_two |a - b| > r; argmax leader - every other > r; argmin every other - lowest > r; r = in-scope lines
          of questions not yet asked); its answer always equals P0's (only the cost differs); count_one: = P0;
  P2      (comparison) as P1 but, after at least n0 questions, stop when the one-sided exact binomial p of the leading
          side over the lines labelled A or B is < alpha (compare_two: A, B = the candidates; argmax: the two candidates
          with the most lines; argmin: the two with the fewest); the answer from the lines labelled so far; if every
          question is asked: = P0; count_one: = P0;
  P3      P0, then the questions with a label important for the answer are asked k more times (replies 1..k):
          compare_two A or B; argmax the candidates ranked first and second (ties included); argmin last and second last;
          count_one the target label; label = unique plurality of the parsable replies 0..k, a tie keeps the first label;
  P4      P2, then P3's re-asking on the questions asked by P2 (importance from P2's counts).
Random orders: ORDERS orders per task, from random.Random(f"{ORDER_SALT}|{task id}|{i}") shuffling the sorted unit ids.
Grid: ALPHAS x N0S for P2; x KS for P4.
"""
import math, random
from collections import Counter

K_BATCH = 10
SEEDS = (1001, 1002, 1003, 1004, 1005)
WAYS = (0, 1, 2, 3)
REPLY_ORDER = [(0, 1001), (1, 1001), (2, 1001), (3, 1001)] + [(w, s) for s in SEEDS[1:] for w in WAYS]
ORDERS = 200
ORDER_SALT = "answer-driven sub-calls orders 2026-11-30"
ALPHAS = (0.2, 0.1, 0.05, 0.01)
N0S = (20, 50)
KS = (2, 4)
COMPARISON = ("compare_two", "argmax", "argmin")


class Fail(Exception):
    pass


def group(kind):
    return "comparison" if kind in COMPARISON else "count_one" if kind == "count_one" else "other"


def calls(asks):
    return math.ceil(asks / K_BATCH)


def reply_seqs(replies, units):
    """replies: {(unit, way, seed): label or None}. Returns {unit: [label or None] in REPLY_ORDER}; a missing reply is
    an input error."""
    out = {}
    for u in units:
        try:
            out[u] = [replies[(u, w, s)] for w, s in REPLY_ORDER]
        except KeyError:
            raise Fail("a reply is missing for a unit")
    return out


def binom_one_sided(k, n):
    """P(X >= k) for X ~ Binomial(n, 1/2); 1 when n = 0."""
    if n == 0:
        return 1.0
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n


def orders(task_id, unit_ids, n=ORDERS):
    base = sorted(unit_ids)
    out = []
    for i in range(n):
        o = list(base)
        random.Random(f"{ORDER_SALT}|{task_id}|{i}").shuffle(o)
        out.append(o)
    return out


# ---------------------------------------------------------------- task state
def inscope(task, ops):
    return [(u, unit) for d, u, unit in task["lines"] if ops.in_scope(task["rule"], d, u)]


def answer(task, lines, label_of, ops):
    """Answer from the labels of the given (user, unit) lines (a unit without a label counts for no label)."""
    return ops.answer_of(task["rule"], [(u, label_of.get(unit)) for u, unit in lines])


def line_counts(lines, label_of):
    return Counter(label_of[unit] for _, unit in lines if label_of.get(unit) is not None)


def pair(rule, cnt):
    """The two labels whose counts the stop rules compare: compare_two the candidates; argmax the two candidates with the
    most lines; argmin the two with the fewest (ties broken by the candidates' order)."""
    c = list(rule["candidates"])
    if rule["kind"] == "compare_two":
        return c[0], c[1]
    rank = sorted(c, key=lambda l: (-cnt[l], c.index(l)) if rule["kind"] == "argmax" else (cnt[l], c.index(l)))
    return rank[0], rank[1]


def safe(rule, cnt, remaining):
    """True when `remaining` more lines, whatever their labels, cannot change the answer."""
    k, c = rule["kind"], rule["candidates"]
    if k == "compare_two":
        return abs(cnt[c[0]] - cnt[c[1]]) > remaining
    if k == "argmax":
        lead = max(c, key=lambda l: cnt[l])
        return all(cnt[lead] - cnt[o] > remaining for o in c if o != lead)
    if k == "argmin":
        low = min(c, key=lambda l: cnt[l])
        return all(cnt[o] - cnt[low] > remaining for o in c if o != low)
    return False


def important(rule, label_of, lines):
    """Units whose current label matters for the answer (see P3 in the module docstring)."""
    k, c = rule["kind"], list(rule["candidates"])
    cnt = line_counts(lines, label_of)
    if k == "compare_two":
        keep = set(c)
    elif k in ("argmax", "argmin"):
        vals = sorted((cnt[l] for l in c), reverse=(k == "argmax"))
        cut = vals[1] if len(vals) > 1 else vals[0]
        keep = {l for l in c if (cnt[l] >= cut if k == "argmax" else cnt[l] <= cut)}
    elif k == "count_one":
        keep = {c[0]}
    else:
        keep = set()
    return sorted({unit for _, unit in lines if label_of.get(unit) in keep})


def reask(seqs, units, label_of, k):
    """New labels after asking each unit k more times (replies 1..k): unique plurality of the parsable replies 0..k, a
    tie keeps the first label."""
    out = dict(label_of)
    for unit in units:
        labs = [x for x in seqs[unit][:k + 1] if x is not None]
        top = Counter(labs).most_common()
        if top and (len(top) == 1 or top[0][1] > top[1][1]):
            out[unit] = top[0][0]
    return out


# ---------------------------------------------------------------- policies: (answer, asks, extra)
def b_all(task, seqs, ops):
    lines = inscope(task, ops)
    occ, labs, cycled = Counter(), [], 0
    for u, unit in lines:
        m = occ[unit]
        occ[unit] += 1
        cycled += m >= len(seqs[unit])
        labs.append((u, seqs[unit][m % len(seqs[unit])]))
    return ops.answer_of(task["rule"], labs), len(lines), {"cycled": cycled}


def p0(task, seqs, ops):
    lines = inscope(task, ops)
    units = sorted({unit for _, unit in lines})
    label_of = {unit: seqs[unit][0] for unit in units}
    return answer(task, lines, label_of, ops), len(units), {"label_of": label_of, "asked": units}


def _sequential(task, seqs, ops, order, stop):
    """Ask in `order` (the task's in-scope units); `stop(rule, cnt, remaining, asked)` is checked after each ask."""
    lines = inscope(task, ops)
    per_unit = Counter(unit for _, unit in lines)
    label_of, asked, remaining = {}, [], len(lines)
    for unit in order:
        if unit not in per_unit:
            continue
        label_of[unit] = seqs[unit][0]
        asked.append(unit)
        remaining -= per_unit[unit]
        if stop(task["rule"], line_counts(lines, label_of), remaining, len(asked)):
            break
    seen = set(asked)
    return answer(task, [(u, unit) for u, unit in lines if unit in seen], label_of, ops), len(asked), \
        {"label_of": label_of, "asked": asked}


def p1(task, seqs, ops, order):
    if group(task["rule"]["kind"]) != "comparison":
        return p0(task, seqs, ops)
    return _sequential(task, seqs, ops, order, lambda rule, cnt, rem, n: safe(rule, cnt, rem))


def p2(task, seqs, ops, order, alpha, n0):
    if group(task["rule"]["kind"]) != "comparison":
        return p0(task, seqs, ops)

    def stop(rule, cnt, rem, n):
        if rem == 0:
            return True
        if n < n0:
            return False
        a, b = pair(rule, cnt)
        return binom_one_sided(max(cnt[a], cnt[b]), cnt[a] + cnt[b]) < alpha

    return _sequential(task, seqs, ops, order, stop)


def p3(task, seqs, ops, k, base=None):
    lines = inscope(task, ops)
    ans0, asks0, ex = base if base is not None else p0(task, seqs, ops)
    asked = set(ex["asked"])
    alines = [(u, unit) for u, unit in lines if unit in asked]
    imp = important(task["rule"], ex["label_of"], alines)
    label_of = reask(seqs, imp, ex["label_of"], k)
    return answer(task, alines, label_of, ops), asks0 + k * len(imp), {"label_of": label_of, "reasked": len(imp)}


def p4(task, seqs, ops, order, alpha, n0, k):
    return p3(task, seqs, ops, k, base=p2(task, seqs, ops, order, alpha, n0))


# ---------------------------------------------------------------- simulation and report
def policy_names():
    names = ["B-all", "P0", "P1"] + [f"P2 a={a} n0={n}" for a in ALPHAS for n in N0S] + [f"P3 k={k}" for k in KS]
    return names + [f"P4 a={a} n0={n} k={k}" for a in ALPHAS for n in N0S for k in KS]


def simulate(tasks, seqs, ops, n_orders=ORDERS):
    """Per task and policy: correct share over the orders (1/0 for order-free policies), mean asks, mean calls."""
    res = {}
    for t in tasks:
        units = sorted({unit for _, unit in inscope(t, ops)})
        ords = orders(t["id"], units, n_orders)
        row = {}

        def put(name, outs):
            row[name] = {"correct": sum(a == t["gold"] for a, _, _ in outs) / len(outs),
                         "asks": sum(n for _, n, _ in outs) / len(outs),
                         "calls": sum(calls(n) for _, n, _ in outs) / len(outs)}

        put("B-all", [b_all(t, seqs, ops)])
        base0 = p0(t, seqs, ops)
        put("P0", [base0])
        put("P1", [p1(t, seqs, ops, o) for o in ords])
        for a in ALPHAS:
            for n in N0S:
                outs2 = [p2(t, seqs, ops, o, a, n) for o in ords]
                put(f"P2 a={a} n0={n}", outs2)
                for k in KS:
                    put(f"P4 a={a} n0={n} k={k}", [p3(t, seqs, ops, k, base=b) for b in outs2])
        for k in KS:
            put(f"P3 k={k}", [p3(t, seqs, ops, k, base=base0)])
        res[t["id"]] = {"group": group(t["rule"]["kind"]), "policies": row}
    return res


def summarise(res):
    """Per group and policy: tasks, correct share (task x order), mean asks, mean calls, asks relative to B-all."""
    out = {}
    for g in ("comparison", "count_one"):
        ts = [v["policies"] for v in res.values() if v["group"] == g]
        if not ts:
            continue
        ball = sum(t["B-all"]["asks"] for t in ts)
        out[g] = {}
        for name in policy_names():
            asks = sum(t[name]["asks"] for t in ts)
            out[g][name] = {"tasks": len(ts), "correct_pct": round(100 * sum(t[name]["correct"] for t in ts) / len(ts), 1),
                            "mean_asks": round(asks / len(ts), 1),
                            "mean_calls": round(sum(t[name]["calls"] for t in ts) / len(ts), 1),
                            "asks_vs_ball": round(asks / ball, 3) if ball else None}
    return out


def report(summary, title):
    lines = [title, "group | policy | tasks | correct % (task x order) | mean asks | mean calls | asks / B-all"]
    for g, rows in summary.items():
        for name, r in rows.items():
            lines.append(f"{g} | {name} | {r['tasks']} | {r['correct_pct']} | {r['mean_asks']} | {r['mean_calls']} | "
                         f"{r['asks_vs_ball']}")
    return "\n".join(lines)


def self_check(tasks, seqs, ops, n_orders=ORDERS):
    """P1 gives P0's answer on every task and order; gold replies give the gold answer under P0 on every task."""
    for t in tasks:
        a0 = p0(t, seqs, ops)[0]
        units = sorted({unit for _, unit in inscope(t, ops)})
        for o in orders(t["id"], units, n_orders):
            if p1(t, seqs, ops, o)[0] != a0:
                raise Fail(f"P1 differs from P0 on task {t['id']}")
    return True
