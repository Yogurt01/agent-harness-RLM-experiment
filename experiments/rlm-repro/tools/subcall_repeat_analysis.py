"""Repeated questions and error relevance in depth-1 single-question sub-calls (2026-11-18).

Post-hoc and exploratory; descriptive only; no test and no confirmatory claim.

Plan: LOG.md, "Sub-call repeat and error-relevance analysis planned" (approved by the project lead 2026-11-18 with
adjustments). Reads existing outputs and the OOLONG shards locally; prints AGGREGATES ONLY: no context lines,
questions, label names, answers, prompts or model text. Labels appear only as indices into each dataset's sorted label
set; tasks only as anonymous indices t01-t40 (sorted task ids of each source).

Sources (depth-1 rows, arm "lib", first executed copy per (task, seed)):
  S1 outputs/stepA/results.jsonl                         Qwen3-4B-Instruct-2507, trec_coarse 16K (version 7)
  S2 outputs/wrep/wrep/results.jsonl                     Qwen3-4B-Instruct-2507, four datasets 16K (version 15)
  S3 outputs/m8b2_s{1,2,3}/m8b2/results.jsonl            Qwen3-8B, trec_coarse 16K (versions 22-24)
Shards: validation-00003-of-00009 (S1, S3); test-00003/-00008/-00016/-00020-of-00041 (S2); sha256 and size checked
against tools/oolong_inventory.json.

Definitions
- Single-question sub-call: a completed sub-call whose prompt contains exactly one context question with a gold label
  (kernel/run_rlm.py OracleTable, the rule of tools/strategy_analysis.py). The runner's enforced-limit text (S3) is
  not a sub-model reply: excluded from every new measure and counted (the recorded self-check counts it as unparsable).
- Parsed label: tools/strategy_analysis.parse_label on the lower-cased reply against the dataset's lower-cased label
  set (kernel/run_rlm.py oracle_label_set; S2: union over the four test shards per dataset), as recorded.
- Sample: one distinct (prompt sha256, seed) per question (question = window + question text). Sub-calls are sampled
  with the run's seed, so repeats of a (prompt, seed) collapse to the first in run order (results-file order, then
  trajectory order); collapsed calls and groups whose parsed labels differ are counted.
- Q-a, same-prompt subset (reported first; closest to controlled resampling): per question, the prompt sent under the
  most distinct seeds (ties: smallest sha256), one sample per seed. Measures 2-3 on questions with >= 2 such seeds,
  measure 4 on questions with >= 3.
- Q-a, approximation with prompt variation: all samples of a question.
  Measure 2 agreement: questions with >= 2 parsable samples; mean pairwise agreement; share all agree.
  Measure 3 repeated errors: questions with >= 2 parsable samples and >= 1 wrong: a wrong label occurring >= 2 times;
    all wrong samples with one label; more than half of the parsable samples wrong ("systematic").
  Measure 4 plurality vote vs one answer: questions with >= 3 parsable samples: single-answer accuracy (mean within the
    question, then over questions); plurality over all parsable samples (correct / wrong / tie; accuracy with ties
    wrong and with ties broken by the first sample); vote of 3 at matched size (every 3-subset, or 200 drawn with
    random.Random(20261118) when there are more than 200), averaged within the question.
- Q-b scope rule (per task; fixed from masked question skeletons before any gold label was read; LOG.md): candidate
  labels named in the question and the instances in scope (all; the users named; a month of any year; an inclusive
  date range). Kinds: count_one (NUMERIC_ONE_CLASS), compare_two (RELATIVE_FREQ, COMPARISON), argmax / argmin
  (MOST_FREQ / LEAST_FREQ, LABEL; one listed option = label-independent), two_user (RELATIVE_FREQ, USER, one label),
  most_user_label (MOST_FREQ, USER, one label), label_independent (USER answers without a label; REPRESENTED_N_TIMES;
  one listed option), excluded (before/after-date comparisons; counts over periods; anything unresolved).
  Gold reproduction: the answer computed from the labelled context with the rule must equal the shard's answer; tasks
  where it does not are excluded from Q-b and listed by index.
- Relevant error (line level, per d1 run of the task): a line in scope whose question has a parsed label in the run
  that differs from the gold label, with the gold or the parsed label among the candidate labels. Errors-only answer:
  gold labels on every in-scope line except the run's wrong parsed labels. k_min: count_one 1; compare_two
  ceil(|nA - nB| / 2) (1 if equal); argmax / argmin ceil(gap / 2) to the next candidate (1 if 0); two_user and
  most_user_label the gap in the label's count between the two users (1 if 0).
- Implied aggregate (section 5.5): runs that cover >= 90% of the task's in-scope questions; the rule's answer from the
  parsed labels of the covered in-scope lines only (no imputation).

Usage (from experiments/rlm-repro/; the analysis runs once):
  .venv/bin/python -I -B tools/subcall_repeat_analysis.py --shards '<scratch>/shards19/data/*.parquet' \
      --out outputs/subcall_repeat_analysis.txt
  --scope-check prints the scope rule per task without reading any gold label (for the hand check).
Exit codes: 0 done; 2 self-check failed or input error (nothing written).
"""
import argparse, ast, glob, hashlib, importlib.util, itertools, json, math, os, random, re, statistics, sys
from collections import Counter, defaultdict
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")  # experiments/rlm-repro: pinned code and the runner
DATA_ROOT = ROOT  # results files (tests point it at synthetic data)
EXPECT_RUNS, EXPECT_TASKS = 160, 40
PINNED = {  # reused modules, unchanged
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
SHARDS = {"S1": ["data/validation-00003-of-00009.parquet"],
          "S2": ["data/test-00003-of-00041.parquet", "data/test-00008-of-00041.parquet",
                 "data/test-00016-of-00041.parquet", "data/test-00020-of-00041.parquet"],
          "S3": ["data/validation-00003-of-00009.parquet"]}
SOURCES = {"S1": (["outputs/stepA/results.jsonl"], "Qwen3-4B, trec_coarse 16K (Step A, version 7)"),
           "S2": (["outputs/wrep/wrep/results.jsonl"], "Qwen3-4B, app_reviews / formality / negation / yahoo 16K (version 15)"),
           "S3": ([f"outputs/m8b2_s{i}/m8b2/results.jsonl" for i in (1, 2, 3)], "Qwen3-8B, trec_coarse 16K (versions 22-24)")}
RECORDED = {  # single-question sub-calls with gold, parsable, correct (correct None: check the rounded percentage)
    "S1": (10476, 9992, None, 72.0), "S2": (5789, 5756, 4361, 75.8), "S3": (13089, 7903, 6181, 78.2)}
LIMIT_TEXT = "Error: task time limit reached; this sub-call was not sent."  # tools/cprime_build.py TASK_LIMIT_TEXT
LIMIT_RECORDED_S3 = 1567  # LOG.md, "Correction: 8B parse rate includes enforced-limit replies"
SEEDS = ("1", "2", "3", "4")
STATUS = "Post-hoc and exploratory; descriptive only; no test and no confirmatory claim."
QA_LIMIT = ("Approximation with prompt variation: the samples of a question come from different runs, tasks, seeds and "
            "prompt wordings, from roots that chose to delegate; not a controlled repeated-sampling experiment.")
SP_NOTE = ("Same-prompt subset: one identical prompt per question under different run seeds (closest to controlled "
           "resampling); the questions are still those the roots chose to send.")
IMPLIED = ("Implied aggregate: exact aggregation of the sub-model's parsed labels, ignoring the root's own code; not a "
           "run score and not an end-to-end result.")
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]
VOTE3_MAX, VOTE3_SEED, COVER = 200, 20261118, 0.9


class Fail(Exception):
    pass


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def pct(a, b, nd=1):
    return round(100 * a / b, nd) if b else None


# ---------------------------------------------------------------- pure functions (tested in test_subcall_repeat_analysis.py)
def collapse(calls):
    """calls: list of (question key, prompt hash, seed, parsed label or None) in run order. Returns (samples, collapsed
    call count, groups whose parsed labels differ). samples: {question key: [(prompt hash, seed, parsed label)]}."""
    first, labs = {}, defaultdict(set)
    for q, ph, seed, lab in calls:
        labs[(q, ph, seed)].add(lab)
        first.setdefault((q, ph, seed), lab)
    samples = defaultdict(list)
    for (q, ph, seed), lab in first.items():
        samples[q].append((ph, seed, lab))
    return dict(samples), len(calls) - len(first), sum(len(v) > 1 for v in labs.values())


def same_prompt(samples_q):
    """The samples of one question that share the prompt sent under the most distinct seeds (ties: smallest hash)."""
    by = defaultdict(dict)
    for ph, seed, lab in samples_q:
        by[ph].setdefault(seed, lab)
    if not by:
        return []
    ph = min(by, key=lambda h: (-len(by[h]), h))
    return [(ph, s, by[ph][s]) for s in sorted(by[ph])]


def agreement(labels):
    """Mean pairwise agreement and whether all agree, over parsable labels (needs >= 2)."""
    pairs = list(itertools.combinations(labels, 2))
    return sum(a == b for a, b in pairs) / len(pairs), len(set(labels)) == 1


def repeated_errors(labels, gold):
    """(a wrong label occurs >= 2 times, all wrong samples carry one label, more than half wrong); needs >= 1 wrong."""
    wrong = [l for l in labels if l != gold]
    c = Counter(wrong)
    return max(c.values()) >= 2, len(c) == 1, len(wrong) > len(labels) / 2


def plurality(labels):
    """('label', winner) or ('tie', tied labels sorted)."""
    c = Counter(labels).most_common()
    top = [l for l, n in c if n == c[0][1]]
    return ("label", top[0]) if len(top) == 1 else ("tie", sorted(top))


def vote_of_3(labels, gold, rng):
    """Mean accuracy of the plurality of 3 over every 3-subset (or VOTE3_MAX drawn subsets); ties count wrong."""
    n = len(labels)
    if math.comb(n, 3) <= VOTE3_MAX:
        subs = list(itertools.combinations(range(n), 3))
    else:
        subs = [tuple(sorted(rng.sample(range(n), 3))) for _ in range(VOTE3_MAX)]
    ok = 0
    for s in subs:
        k, w = plurality([labels[i] for i in s])
        ok += k == "label" and w == gold
    return ok / len(subs)


def find_labels(text, labels):
    """Labels named in text (whole words, case-insensitive, longest first, non-overlapping), in order of first position."""
    t, hits, taken = text.lower(), [], []
    for lab in sorted(labels, key=len, reverse=True):
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(lab.lower()) + r"(?![a-z0-9])", t):
            if not any(m.start() < e and s < m.end() for s, e in taken):
                taken.append((m.start(), m.end()))
                hits.append((m.start(), lab.lower()))
    out = []
    for _, lab in sorted(hits):
        if lab not in out:
            out.append(lab)
    return out


DATE_RX = r"([A-Z][a-z]{2} \d{1,2}, \d{4})"


def scope_rule(question, task, answer_type, labels):
    """Scope rule of one task from its question (masked check in LOG.md). Returns a dict with kind, candidates, scope."""
    q = question
    named = find_labels(q, labels)
    rule = {"kind": None, "candidates": named, "scope": ("all",), "reason": ""}
    if re.search(r"\bbefore \d{4}-\d{2}-\d{2}", q):
        return {**rule, "kind": "excluded", "reason": "before/after date comparison (count or share not stated)"}
    if re.match(r"\s*For how many\b", q):
        return {**rule, "kind": "excluded", "reason": "count over periods"}
    if task == "TASK_TYPE.REPRESENTED_N_TIMES":
        return {**rule, "kind": "label_independent", "reason": "dates represented n times"}
    m_users = re.search(r"user IDs ([\d,\s]*\d)", q)
    m_month = re.search(r"\boccur in (" + "|".join(m.capitalize() for m in MONTHS) + r")\b", q)
    m_range = re.search(r"\bbetween " + DATE_RX + r" and " + DATE_RX + r", inclusive", q)
    if m_users:
        rule["scope"] = ("users", tuple(sorted(re.findall(r"\d+", m_users.group(1)))))
    elif m_month:
        rule["scope"] = ("month", MONTHS.index(m_month.group(1).lower()) + 1)
    elif m_range:
        d1, d2 = (datetime.strptime(x, "%b %d, %Y").date() for x in m_range.groups())
        rule["scope"] = ("range", d1.isoformat(), d2.isoformat())
    if answer_type == "ANSWER_TYPE.USER":
        pair = re.search(r"\bUser (\d+) or User (\d+)", q)
        if not named:
            return {**rule, "kind": "label_independent", "reason": "user answer without a label"}
        if len(named) != 1:
            return {**rule, "kind": "excluded", "reason": "user answer with several labels"}
        if pair:
            return {**rule, "kind": "two_user", "scope": ("users", tuple(sorted(pair.groups())))}
        if task == "TASK_TYPE.MOST_FREQ":
            return {**rule, "kind": "most_user_label"}
        return {**rule, "kind": "excluded", "reason": "user answer of another type"}
    if task == "TASK_TYPE.NUMERIC_ONE_CLASS" and answer_type == "ANSWER_TYPE.NUMERIC":
        return {**rule, "kind": "count_one"} if len(named) == 1 else {**rule, "kind": "excluded", "reason": "label not resolved"}
    if task == "TASK_TYPE.RELATIVE_FREQ" and answer_type == "ANSWER_TYPE.COMPARISON":
        return {**rule, "kind": "compare_two"} if len(named) == 2 else {**rule, "kind": "excluded", "reason": "labels not resolved"}
    if task in ("TASK_TYPE.MOST_FREQ", "TASK_TYPE.LEAST_FREQ") and answer_type == "ANSWER_TYPE.LABEL":
        if len(named) == 1:
            return {**rule, "kind": "label_independent", "reason": "one listed option"}
        if len(named) >= 2:
            return {**rule, "kind": "argmax" if task == "TASK_TYPE.MOST_FREQ" else "argmin"}
        return {**rule, "kind": "excluded", "reason": "options not resolved"}
    return {**rule, "kind": "excluded", "reason": "type not covered"}


def in_scope(rule, date, user):
    s = rule["scope"]
    if s[0] == "users":
        return user in s[1]
    if s[0] == "month":
        return date is not None and date.month == s[1]
    if s[0] == "range":
        return date is not None and s[1] <= date.isoformat() <= s[2]
    return True


def answer_of(rule, lines):
    """Answer of the rule from (user, label) pairs of the in-scope lines (label None = not counted). Returns a string,
    or None for a tie. Comparison phrases and labels lower-case; users as their digits; counts as digits."""
    k, c = rule["kind"], rule["candidates"]
    cnt = Counter(l for _, l in lines if l is not None)
    if k == "count_one":
        return str(cnt[c[0]])
    if k == "compare_two":
        a, b = cnt[c[0]], cnt[c[1]]
        return "more common than" if a > b else "less common than" if a < b else "same frequency as"
    if k in ("argmax", "argmin"):
        vals = {lab: cnt[lab] for lab in c}
        best = (max if k == "argmax" else min)(vals.values())
        top = [lab for lab, v in vals.items() if v == best]
        return top[0] if len(top) == 1 else None
    if k in ("two_user", "most_user_label"):
        per = Counter(u for u, l in lines if l == c[0])
        users = list(rule["scope"][1]) if k == "two_user" else sorted({u for u, _ in lines})
        vals = {u: per[u] for u in users}
        best = max(vals.values()) if vals else 0
        top = [u for u, v in vals.items() if v == best]
        return top[0] if len(top) == 1 else None
    raise ValueError(k)


def k_min(rule, lines):
    """Minimum number of single-line label changes that can change the gold answer (lines: gold (user, label))."""
    k, c = rule["kind"], rule["candidates"]
    cnt = Counter(l for _, l in lines)
    if k == "count_one":
        return 1
    if k == "compare_two":
        d = abs(cnt[c[0]] - cnt[c[1]])
        return max(1, math.ceil(d / 2))
    if k in ("argmax", "argmin"):
        v = sorted(cnt[lab] for lab in c)
        gap = v[-1] - v[-2] if k == "argmax" else v[1] - v[0]
        return max(1, math.ceil(gap / 2))
    if k in ("two_user", "most_user_label"):
        per = Counter(u for u, l in lines if l == c[0])
        users = list(rule["scope"][1]) if k == "two_user" else sorted({u for u, _ in lines})
        v = sorted((per[u] for u in users), reverse=True) + [0]
        return max(1, v[0] - v[1])
    raise ValueError(k)


def relevant(rule, gold, pred):
    return gold in rule["candidates"] or pred in rule["candidates"]


def norm_answer(raw):
    """The shard's answer field as compared with answer_of (the scorer's parse: literal_eval(answer)[0])."""
    try:
        g = ast.literal_eval(str(raw))[0]
    except Exception:
        g = raw
    return str(g).strip().lower()


def output_scan(text, labels, questions):
    """Number of label names (whole word, case-insensitive) and question texts found in the output text."""
    t = text.lower()
    lab = sum(bool(re.search(r"(?<![a-z0-9])" + re.escape(l.lower()) + r"(?![a-z0-9])", t)) for l in labels)
    return lab, sum(q in text for q in questions)


def dist(xs):
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    return {"n": len(s), "median": statistics.median(s), "p10": s[int(0.1 * (len(s) - 1))],
            "p90": s[int(0.9 * (len(s) - 1))], "max": s[-1]}


# ---------------------------------------------------------------- data
def read_runs(files):
    runs, seen = [], set()
    for f in files:
        base = os.path.dirname(f)
        for line in open(os.path.join(DATA_ROOT, f)):
            d = json.loads(line)
            k = (str(d["task_id"]), str(d["seed"]))
            if d.get("depth") != 1 or d.get("arm") != "lib" or k[1] not in SEEDS or k in seen \
                    or d.get("status") in (None, "", "skipped_budget"):
                continue
            seen.add(k)
            runs.append({"task": k[0], "seed": k[1], "run_id": d["run_id"],
                         "traj": os.path.join(DATA_ROOT, base, "trajectories", d["run_id"])})
    return runs


def traj_calls(path, cov):
    tr = cov.traj_lines(path)
    if not any(isinstance(x, dict) and "iteration" in x for x in tr):
        return None
    return [c for it in tr[1:] for cb in it.get("code_blocks") or [] for c in (cb.get("result") or {}).get("rlm_calls") or []]


def parse_lines(text, labelled):
    """(date, user, question, label or None) for every data line."""
    out = []
    for l in text.splitlines():
        if "|| Instance:" not in l:
            continue
        head, rest = l.split("|| Instance:", 1)
        lab = None
        if labelled:
            if "|| Label:" not in rest:
                continue
            rest, lab = rest.rsplit("|| Label:", 1)
            lab = lab.strip()
        f = dict(p.split(":", 1) for p in [x.strip() for x in head.split("||")] if ":" in p)
        try:
            date = datetime.strptime(f.get("Date", "").strip(), "%b %d, %Y").date()
        except ValueError:
            date = None
        out.append((date, f.get("User", "").strip(), rest.strip(), lab))
    return out


def load_shards(pattern):
    inv = json.load(open(os.path.join(HERE, "oolong_inventory.json")))
    paths = {}
    for p in sorted(glob.glob(pattern)):
        rel = "data/" + os.path.basename(p)
        paths[rel] = p
    need = sorted({s for v in SHARDS.values() for s in v})
    for rel in need:
        if rel not in paths:
            raise Fail(f"shard missing: {rel}")
        b = open(paths[rel], "rb").read()
        if len(b) != inv["shards"][rel]["size"] or hashlib.sha256(b).hexdigest() != inv["shards"][rel]["lfs_sha256"]:
            raise Fail(f"shard size or sha256 differs: {rel}")
    return paths


# ---------------------------------------------------------------- analysis
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out")
    ap.add_argument("--scope-check", action="store_true")
    a = ap.parse_args(argv)
    try:
        for rel, h in PINNED.items():
            if sha(os.path.join(ROOT, rel)) != h:
                raise Fail(f"pinned module differs: {rel}")
        if not a.scope_check:
            if not a.out:
                raise Fail("--out is required")
            if os.path.exists(a.out):
                raise Fail("--out exists: the analysis runs once")
        text = run(a)
    except Fail as e:
        print(f"SELF-CHECK FAILED: {e}; nothing written")
        return 2
    print(text)
    if a.out:
        with open(a.out, "w") as f:
            f.write(text + "\n")
    return 0


def run(a):
    import pyarrow.parquet as pq
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    cov = sa.cov
    shard_paths = load_shards(a.shards)
    out = [STATUS, ""]
    all_labels, all_questions = set(), set()
    srcs = {}
    for S, (files, desc) in SOURCES.items():
        runs = read_runs(files)
        tasks = sorted({x["task"] for x in runs})
        if len(runs) != EXPECT_RUNS or len(tasks) != EXPECT_TASKS:
            raise Fail(f"{S}: {len(runs)} depth-1 runs, {len(tasks)} tasks (expected {EXPECT_RUNS}, {EXPECT_TASKS})")
        ids = [int(t.split("_")[1]) for t in tasks]
        rows, labels_ds = {}, defaultdict(set)
        for rel in SHARDS[S]:
            p = shard_paths[rel]
            cols = ["id", "dataset", "context_window_id", "context_window_text", "question", "task", "task_group",
                    "answer_type"] + ([] if a.scope_check else ["context_window_text_with_labels", "answer"])
            for x in pq.read_table(p, columns=cols, filters=[("id", "in", ids)]).to_pylist():
                rows[f"oolong_{x['id']}"] = x
        for rel in SHARDS[S]:
            for ds in sorted({x["dataset"] for x in rows.values()}):
                labels_ds[ds].update(r.oracle_label_set(shard_paths[rel], ds))
        if sorted(rows) != tasks:
            raise Fail(f"{S}: shards do not hold the source's tasks")
        anon = {t: f"t{i:02d}" for i, t in enumerate(tasks, 1)}
        srcs[S] = (runs, tasks, rows, {ds: sorted(l.lower() for l in v) for ds, v in labels_ds.items()}, anon, desc)
        for v in labels_ds.values():
            all_labels |= {l.lower() for l in v}
    # ---- scope rules (no gold)
    rules = {}
    for S, (runs, tasks, rows, labs, anon, desc) in srcs.items():
        for t in tasks:
            x = rows[t]
            rules[(S, t)] = scope_rule(x["question"], x["task"], x["answer_type"], labs[x["dataset"]])
    if a.scope_check:
        out.append("SCOPE CHECK (no gold label read): task | dataset | group | type | answer type | rule | candidates | "
                   "scope | in-scope lines | in-scope questions (>= 20 chars) | reason")
        for S, (runs, tasks, rows, labs, anon, desc) in srcs.items():
            if S == "S3":
                same = int(tasks == srcs["S1"][1])  # printed as 0/1: never print a bool (two labels are bool words)
                out.append(f"S3: task set equal to S1 (1 = yes): {same}; rules equal to S1 (1 = yes): "
                           f"{int(same == 1 and all(rules[('S3', t)] == rules[('S1', t)] for t in tasks))}")
                continue
            out.append(f"-- {S}: {desc}")
            kinds = Counter()
            for t in tasks:
                x, rule = rows[t], rules[(S, t)]
                lines = parse_lines(x["context_window_text"], False)
                insc = [l for l in lines if in_scope(rule, l[0], l[1])]
                qs = {l[2] for l in insc if len(l[2]) >= 20}
                sc = rule["scope"][0] + (f" ({len(rule['scope'][1])} users)" if rule["scope"][0] == "users" else "")
                kinds[rule["kind"]] += 1
                out.append(f"{anon[t]} | {x['dataset']} | {x['task_group']} | {x['task'].split('.')[-1]} | "
                           f"{x['answer_type'].split('.')[-1]} | {rule['kind']} | {len(rule['candidates'])} | {sc} | "
                           f"{len(insc)} of {len(lines)} | {len(qs)} | {rule['reason']}")
            out.append(f"{S} rules: {dict(sorted(kinds.items()))}")
        text = "\n".join(out)
        lab_hits, q_hits = output_scan(text, all_labels, set())
        if lab_hits:
            raise Fail(f"output scan: {lab_hits} label names")
        return text
    # ---- per source: calls, samples, recorded self-check
    rng = random.Random(VOTE3_SEED)
    res = {}
    for S, (runs, tasks, rows, labs, anon, desc) in srcs.items():
        tables = {t: r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"]) for t in tasks}
        for T in tables.values():
            all_questions.update(T.questions)
        rec = [0, 0, 0]  # with gold, parsable, correct (recorded way: limit text counted, unparsable)
        limit, calls, per_run, no_traj, reply_conflict = 0, [], {}, 0, 0
        for run in runs:
            t = run["task"]
            T, L = tables[t], labs[rows[t]["dataset"]]
            wk = (rows[t]["dataset"], rows[t]["context_window_id"])
            cs = traj_calls(run["traj"], cov)
            if cs is None:
                no_traj += 1
                continue
            pr = {}
            for c in cs:
                h = T.hits(T.prompt_text(c.get("prompt")))
                if len(h) != 1:
                    continue
                qtext = T.questions[h[0]]
                gold = T.gold.get(qtext)
                if gold is None:
                    continue
                reply = c.get("response") if isinstance(c.get("response"), str) else ""
                lab = sa.parse_label(reply.lower(), L)
                rec[0] += 1; rec[1] += lab is not None; rec[2] += lab is not None and lab == gold.lower()
                if reply == LIMIT_TEXT:
                    limit += 1
                    continue
                ph = hashlib.sha256(T.prompt_text(c.get("prompt")).encode()).hexdigest()
                calls.append(((wk, qtext), ph, run["seed"], lab, gold.lower()))
                if qtext in pr:
                    if pr[qtext] is None and lab is not None:
                        pr[qtext] = lab
                    elif lab is not None and pr[qtext] != lab:
                        reply_conflict += 1
                else:
                    pr[qtext] = lab
            per_run[(t, run["seed"])] = pr
        want = RECORDED[S]
        if no_traj or rec[0] != want[0] or rec[1] != want[1] or (want[2] is not None and rec[2] != want[2]) \
                or pct(rec[2], rec[1]) != want[3] or (S == "S3" and limit != LIMIT_RECORDED_S3) or (S != "S3" and limit):
            raise Fail(f"{S}: recorded sub-call counts not reproduced")
        gold_of = {k: g for k, _, _, _, g in calls}
        samples, collapsed, differ = collapse([(k, ph, s, lab) for k, ph, s, lab, _ in calls])
        res[S] = {"rec": rec, "limit": limit, "calls": len(calls), "calls_kl": [(k, lab) for k, _, _, lab, _ in calls],
                  "samples": samples, "collapsed": collapsed,
                  "differ": differ, "gold": gold_of, "per_run": per_run, "tables": tables, "reply_conflict": reply_conflict}

    # ---- self-check block
    out.append("## Self-checks (recorded values reproduced; otherwise exit 2)")
    for S in srcs:
        rec, R = res[S]["rec"], res[S]
        line = (f"{S}: single-question sub-calls with gold {rec[0]}, parsable {rec[1]} ({pct(rec[1], rec[0])}%), "
                f"accuracy among parsable {pct(rec[2], rec[1])}% (recorded {RECORDED[S][3]}%)")
        if S == "S3":
            line += (f"; enforced-limit replies {R['limit']}; parsable without them {rec[1]} of {rec[0] - R['limit']} "
                     f"({pct(rec[1], rec[0] - R['limit'])}%)")
        out.append(line)
        out.append(f"   sub-model calls used {R['calls']}; samples {sum(len(v) for v in R['samples'].values())}; collapsed "
                   f"repeats {R['collapsed']}; collapsed groups with differing parsed labels {R['differ']}; "
                   f"questions {len(R['samples'])}; run-question pairs with differing parsed labels in one run {R['reply_conflict']}")
    out.append("")

    # ---- Q-a
    def qa_block(S, subset):
        R = res[S]
        items = []
        for k, smp in R["samples"].items():
            use = same_prompt(smp) if subset else smp
            items.append((k, [lab for _, _, lab in use], R["gold"][k]))
        return items

    def qa_measures(items, min_seeds, with_vote, rng):
        o = {}
        base = [(k, labs, g) for k, labs, g in items if len(labs) >= min_seeds]
        o["questions"] = len(base)
        par = [(k, [l for l in labs if l is not None], g) for k, labs, g in base]
        p2 = [x for x in par if len(x[1]) >= 2]
        ag = [agreement(l) for _, l, _ in p2]
        o["m2_questions_ge2_parsable"] = len(p2)
        o["m2_mean_pairwise_agreement_pct"] = pct(sum(x[0] for x in ag), len(ag))
        o["m2_all_agree_pct"] = pct(sum(x[1] for x in ag), len(ag))
        p3e = [(l, g) for _, l, g in p2 if any(x != g for x in l)]
        re_ = [repeated_errors(l, g) for l, g in p3e]
        o["m3_questions_with_error"] = len(p3e)
        o["m3_wrong_label_repeated_pct"] = pct(sum(x[0] for x in re_), len(re_))
        o["m3_all_wrong_same_label_pct"] = pct(sum(x[1] for x in re_), len(re_))
        o["m3_majority_wrong_pct"] = pct(sum(x[2] for x in re_), len(re_))
        if with_vote:
            p3 = [x for x in par if len(x[1]) >= 3]
            o["m4_questions_ge3_parsable"] = len(p3)
            if p3:
                single = [sum(l == g for l in labs) / len(labs) for _, labs, g in p3]
                votes = [plurality(labs) for _, labs, _ in p3]
                o["m4_single_answer_accuracy_pct"] = pct(sum(single), len(single))
                o["m4_plurality_correct"] = sum(k == "label" and w == g for (k, w), (_, _, g) in zip(votes, p3))
                o["m4_plurality_wrong"] = sum(k == "label" and w != g for (k, w), (_, _, g) in zip(votes, p3))
                o["m4_plurality_tie"] = sum(k == "tie" for k, _ in votes)
                o["m4_plurality_accuracy_ties_wrong_pct"] = pct(o["m4_plurality_correct"], len(p3))
                tb = sum((w if k == "label" else labs[0]) == g for (k, w), (_, labs, g) in zip(votes, p3))
                o["m4_plurality_accuracy_ties_first_sample_pct"] = pct(tb, len(p3))
                o["m4_vote_of_3_accuracy_pct"] = pct(sum(vote_of_3(labs, g, rng) for _, labs, g in p3), len(p3))
                o["m4_questions_single_lt_50_but_plurality_correct"] = sum(
                    s < 0.5 and k == "label" and w == g for s, (k, w), (_, _, g) in zip(single, votes, p3))
                o["m4_questions_single_gt_50_but_plurality_wrong"] = sum(
                    s > 0.5 and not (k == "label" and w == g) for s, (k, w), (_, _, g) in zip(single, votes, p3))
        return o

    out.append("## Q-a (1) Same-prompt subset (reported first)")
    out.append(SP_NOTE)
    for S in srcs:
        items = qa_block(S, True)
        n2 = sum(len(l) >= 2 for _, l, _ in items)
        n3 = sum(len(l) >= 3 for _, l, _ in items)
        out.append(f"{S}: questions with one prompt under >= 2 seeds {n2}, >= 3 seeds {n3}")
        if n2:
            out.append(f"   >= 2 seeds (measures 2-3): {json.dumps(qa_measures(items, 2, False, rng))}")
        if n3:
            out.append(f"   >= 3 seeds (measures 2-4): {json.dumps(qa_measures(items, 3, True, rng))}")
    out.append("")
    out.append("## Q-a (2) Approximation with prompt variation (all samples)")
    for S in srcs:
        items = qa_block(S, False)
        out.append(QA_LIMIT)
        R = res[S]
        ns = [len(v) for v in R["samples"].values()]
        nseed = [len({s for _, s, _ in v}) for v in R["samples"].values()]
        nph = [len({p for p, _, _ in v}) for v in R["samples"].values()]
        out.append(f"{S} coverage: questions {len(ns)}; samples per question {json.dumps(dist(ns))}; distinct seeds "
                   f"{json.dumps(dict(sorted(Counter(nseed).items())))}; distinct prompts per question {json.dumps(dist(nph))}")
        out.append(f"{S} all samples: {json.dumps(qa_measures(items, 1, True, rng))}")
        for lo, hi in ((3, 5), (6, 10), (11, 10 ** 9)):
            sub = [(k, l, g) for k, l, g in items if lo <= len([x for x in l if x is not None]) <= hi]
            out.append(f"{S} parsable samples {lo}-{hi if hi < 10 ** 9 else 'max'}: {json.dumps(qa_measures(sub, 1, True, rng))}")
        L = srcs[S][3]
        for ds, labs in sorted(L.items()):
            for gi, gl in enumerate(labs):
                sub = [(k, l, g) for k, l, g in items if k[0][0] == ds and g == gl]
                if sub:
                    m = qa_measures(sub, 1, True, rng)
                    out.append(f"{S} {ds} gold g{gi}: questions {m['questions']}, agreement {m['m2_mean_pairwise_agreement_pct']}%, "
                               f"majority wrong {m['m3_majority_wrong_pct']}% of {m['m3_questions_with_error']} with an error, "
                               f"single {m.get('m4_single_answer_accuracy_pct')}% vs plurality (ties wrong) "
                               f"{m.get('m4_plurality_accuracy_ties_wrong_pct')}% on {m.get('m4_questions_ge3_parsable')}")
        if S == "S2":
            for ds in sorted(L):
                sub = [(k, l, g) for k, l, g in items if k[0][0] == ds]
                out.append(f"S2 {ds}: {json.dumps(qa_measures(sub, 1, True, rng))}")
    # S1 vs S3 on the same questions (>= 3 parsable in both)
    out.append(QA_LIMIT)
    i1 = {k: (l, g) for k, l, g in qa_block("S1", False) if sum(x is not None for x in l) >= 3}
    i3 = {k: (l, g) for k, l, g in qa_block("S3", False) if sum(x is not None for x in l) >= 3}
    both = sorted(set(i1) & set(i3))
    for S, I in (("S1", i1), ("S3", i3)):
        m = qa_measures([(k, I[k][0], I[k][1]) for k in both], 1, True, rng)
        out.append(f"same questions in S1 and S3 (>= 3 parsable in both: {len(both)}), {S}: {json.dumps(m)}")
    out.append("")

    # ---- Q-b
    out.append("## Q-b Error relevance (line level, per depth-1 run of the task)")
    qb_rows, implied_rows, excluded, repro = [], [], [], {}
    for S, (runs, tasks, rows, labs, anon, desc) in srcs.items():
        for t in tasks:
            rule, x = rules[(S, t)], rows[t]
            if rule["kind"] in ("excluded", "label_independent"):
                continue
            gl = parse_lines(x["context_window_text_with_labels"], True)
            insc = [l for l in gl if in_scope(rule, l[0], l[1])]
            g_ans = answer_of(rule, [(u, lab.lower()) for _, u, _, lab in insc])
            ok = g_ans is not None and g_ans == norm_answer(x["answer"])
            repro[(S, t)] = ok
            if not ok:
                excluded.append(f"{S} {anon[t]}")
    for S, (runs, tasks, rows, labs, anon, desc) in srcs.items():
        out.append(f"-- {S} rules: {json.dumps(dict(sorted(Counter(rules[(S, t)]['kind'] for t in tasks).items())))}; "
                   f"gold reproduced {sum(repro.get((S, t), False) for t in tasks)} of {sum((S, t) in repro for t in tasks)} "
                   f"rule-resolved tasks")
    out.append(f"tasks excluded from Q-b because the rule does not reproduce the shard's answer: {excluded or 'none'}")
    agg = defaultdict(lambda: Counter())
    kmins = defaultdict(list)
    for S, (runs, tasks, rows, labs, anon, desc) in srcs.items():
        R = res[S]
        for t in tasks:
            rule, x = rules[(S, t)], rows[t]
            kind = rule["kind"]
            if kind == "label_independent":
                key = (S, "label_independent")
                for seed in SEEDS:
                    pr = R["per_run"].get((t, seed)) or {}
                    for _, _, q, lab in parse_lines(x["context_window_text_with_labels"], True):
                        p = pr.get(q)
                        if p is not None and p != lab.lower():
                            agg[key]["errors"] += 1
                continue
            if kind == "excluded" or not repro.get((S, t)):
                continue
            T = R["tables"][t]
            gl = [(d, u, q, lab.lower()) for d, u, q, lab in parse_lines(x["context_window_text_with_labels"], True)]
            insc = [l for l in gl if in_scope(rule, l[0], l[1])]
            gold_pairs = [(u, lab) for _, u, _, lab in insc]
            g_ans = answer_of(rule, gold_pairs)
            km = k_min(rule, gold_pairs)
            key = (S, kind)
            kmins[key].append(km)
            matchable = set(T.questions)
            in_q = {q for _, _, q, _ in insc if q in matchable and T.gold.get(q) is not None}
            for seed in SEEDS:
                pr = R["per_run"].get((t, seed)) or {}
                asked_in = {q for q in in_q if q in pr}
                if not pr:
                    continue  # run without single-question sub-calls
                a = agg[key]
                a["runs"] += 1
                rel = irr_scope = irr_label = 0
                errs_only = []
                for d, u, q, lab in gl:
                    p = pr.get(q)
                    inside = in_scope(rule, d, u)
                    if p is not None and p != lab:
                        if not inside:
                            irr_scope += 1
                        elif relevant(rule, lab, p):
                            rel += 1
                        else:
                            irr_label += 1
                    if inside:
                        errs_only.append((u, p if (p is not None and p != lab) else lab))
                a["errors"] += rel + irr_scope + irr_label
                a["relevant"] += rel
                a["irrelevant_out_of_scope"] += irr_scope
                a["irrelevant_label"] += irr_label
                a["runs_with_relevant_error"] += rel > 0
                a["runs_relevant_ge_kmin"] += rel >= km
                a["runs_errors_only_answer_changed"] += answer_of(rule, errs_only) != g_ans
                qb_rows.append((S, kind, rel, km))
                if in_q and len(asked_in) / len(in_q) >= COVER:
                    cov_lines = [(u, pr[q]) for _, u, q, _ in insc if q in pr]
                    missing = sum(q not in pr for _, _, q, _ in insc)
                    unpars = sum(q in pr and pr[q] is None for _, _, q, _ in insc)
                    imp = answer_of(rule, cov_lines)
                    implied_rows.append((S, kind, imp == g_ans, imp is None, missing, unpars, len(insc)))
    out.append("Relevant: wrong parsed label on an in-scope line with the gold or parsed label among the candidates. "
               "k_min: fewest single-line changes that can change the gold answer. Errors-only answer: gold labels "
               "except the run's wrong parsed labels.")
    for key in sorted(agg):
        a = agg[key]
        if key[1] == "label_independent":
            out.append(f"{key[0]} label_independent: tasks whose answer no labelling error can change; "
                       f"wrong parsed labels on their windows' lines {a['errors']} (all irrelevant)")
            continue
        out.append(f"{key[0]} {key[1]}: tasks {len(kmins[key])}; runs with single-question sub-calls {a['runs']}; "
                   f"errors {a['errors']}: relevant {a['relevant']} ({pct(a['relevant'], a['errors'])}%), "
                   f"irrelevant out of scope {a['irrelevant_out_of_scope']}, irrelevant label {a['irrelevant_label']}; "
                   f"runs with >= 1 relevant error {a['runs_with_relevant_error']}; runs with relevant errors >= k_min "
                   f"{a['runs_relevant_ge_kmin']}; runs whose errors-only answer differs from gold "
                   f"{a['runs_errors_only_answer_changed']}; k_min per task {json.dumps(dist(kmins[key]))}")
    rel_by_run = defaultdict(list)
    for S, kind, rel, km in qb_rows:
        rel_by_run[(S, kind)].append(rel)
    for key in sorted(rel_by_run):
        out.append(f"{key[0]} {key[1]}: relevant errors per run {json.dumps(dist(rel_by_run[key]))}")
    out.append("")
    out.append("## 5.5 Implied aggregate")
    out.append(IMPLIED)
    out.append(f"runs covering >= {int(COVER * 100)}% of the task's in-scope questions; answer from the parsed labels of "
               f"the covered in-scope lines only (no imputation)")
    by = defaultdict(list)
    for row in implied_rows:
        by[(row[0], row[1])].append(row)
    for key in sorted(by):
        rs = by[key]
        out.append(IMPLIED)
        out.append(f"{key[0]} {key[1]}: runs {len(rs)}; implied answer equals gold {sum(x[2] for x in rs)}; tie {sum(x[3] for x in rs)}; "
                   f"in-scope lines missing {sum(x[4] for x in rs)} and unparsable {sum(x[5] for x in rs)} of {sum(x[6] for x in rs)}")
    out.append(IMPLIED)
    out.append(f"all: runs {len(implied_rows)}; implied answer equals gold {sum(x[2] for x in implied_rows)}")
    out.append("")

    # ---- confusion matrices
    out.append("## Confusion matrices (rows gold-label index, columns parsed-label index, last column unparsable; "
               "sub-model calls without the enforced-limit text)")
    for S, (runs, tasks, rows, labs, anon, desc) in srcs.items():
        R = res[S]
        for ds, L in sorted(labs.items()):
            for level in ("calls", "samples"):
                M = [[0] * (len(L) + 1) for _ in L]
                if level == "samples":
                    src = [(k, lab) for k, v in R["samples"].items() for _, _, lab in v]
                else:
                    src = R["calls_kl"]
                for k, lab in src:
                    if k[0][0] != ds:
                        continue
                    gi = L.index(R["gold"][k])
                    M[gi][L.index(lab) if lab is not None else len(L)] += 1
                if not any(map(sum, M)):
                    continue
                accs = [pct(row[i], sum(row[:-1])) for i, row in enumerate(M)]
                out.append(f"{S} {ds} ({level}): " + "; ".join(f"g{i}: {row}" for i, row in enumerate(M))
                           + f" | per-label accuracy among parsable %: {accs}")
    text = "\n".join(out)
    lab_hits, q_hits = output_scan(text, all_labels, all_questions)
    if lab_hits or q_hits:
        raise Fail(f"output scan: {lab_hits} label names, {q_hits} question texts")
    return text


if __name__ == "__main__":
    sys.exit(main())
