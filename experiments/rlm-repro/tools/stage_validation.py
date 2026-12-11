"""Automatic validation of the stage diagnosis (docs/stage-diagnosis-scheme.md, Section 5; ordered 2026-12-11 in place of
the human agreement check). Uses the detectors of tools/stage_diagnosis.py unchanged (sha256 pinned below, with RUN
read as False) on the primary d1 sets (S1 16K, K131, G per dataset). DESCRIPTIVE: no test, no decision. Prints and
writes aggregates only (counts, shares; dataset codes ag / ya / sp; no label name, question, line, answer, prompt or code).

Part 1, per-run aggregates the stage-diagnosis output does not hold (results/stage-diagnosis-d1.md): distributions of
  sub-calls per run, lines per context sub-call and coverage; keyword labelling; the two prompt flags (S_no_label_list,
  S_no_definitions) with the share of correct runs with and without the flag; sub-call label accuracy; H-primary runs
  by H-type flag; the run with the most sub-calls (stage and flags). The primary-stage counts are recomputed and must
  equal those of the stage-diagnosis output given by --main (else FAIL).
Part 2, oracle repair (offline; each repair alone, on every wrong run; scored by the registered answer form, i.e.
  stage_diagnosis.norm_answer against the task's gold):
  H  the code's last value (stage_diagnosis.code_value) as the answer;
  A  the correct aggregation of the run's own sub-call outputs (stage_diagnosis.counterfactual) as the answer;
  P  sub-call outputs replaced by gold labels; only where the code's rule is determinable: the counterfactual is
     computable (every in-scope line has a sub-call output) and the code's value equals it (the code aggregates the
     sub-call outputs correctly); the answer is then the gold aggregation, passed through the run's final step (rescued
     only if the final answer equals the code's value). Other runs: "needs a rerun" (no estimate).
  Reported: rescued runs per repair and set; cross table of the primary stage against the first repair that rescues
  (order H, A, P, as the rule); match rate (primary stage's own repair rescues the run); accuracy points per repair =
  rescued runs / all runs of the set x 100.
Part 3, error injection into correct runs (random.Random(SEED), runs sorted by (set, task, seed)); one mutant per
  correct run and mutation (if applicable); detectors run on the original and the mutant:
  M1 repeat_phase    a copy of a random block that made sub-calls is appended            -> H_repeat_phase
  M2 plan_as_answer  the final answer is replaced by one of three plan texts               -> H_plan_as_answer
  M3 typed_answer    a block assigns a wrong literal to answer["content"]; it is the answer -> H_answer_typed
                     (H_answer_ne_code reported beside it)
  M4 no_label_list   one random label is removed from every context sub-call prompt that
                     named all labels                                                      -> S_no_label_list
  M5 keyword         all sub-calls removed; a keyword-labelling block (one of three forms)
                     inserted first                                                        -> D_keyword
  precision = flagged mutants / (flagged mutants + flagged originals); recall = flagged mutants / mutants (originals
  flagged may be real occurrences: precision is a lower bound). Mutants are written only to --mutants-dir (outside the
  repository; never committed).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/stage_validation.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --gen-run <G session-2 output folder> --main outputs/stage_diagnosis.json --mutants-dir <new folder> \\
      --out outputs/stage_validation.json
"""
import argparse, copy, hashlib, importlib.machinery, importlib.util, json, os, random, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SD_SHA = "91ca5cae3a80a1b278aeedca43f4f8563e442cb8e18e58074d29abebefdceb33"  # tools/stage_diagnosis.py with RUN = False
SEED = 20261211
PRIMARY = ("S1_16K", "K131", "G")
MUTATIONS = {"repeat_phase": "H_repeat_phase", "plan_as_answer": "H_plan_as_answer", "typed_answer": "H_answer_typed",
             "no_label_list": "S_no_label_list", "keyword": "D_keyword"}
PLANS = ("Step 1: split the context into parts.\nStep 2: classify every part.\nStep 3: add up the results.",
         "First, I will read the context in parts and classify each line, then I will combine the results.",
         "The context will be split into parts.\nEach part will be sent to the sub-model.\nThe results will then be combined.")
H_TYPES = ("H_answer_ne_code", "H_answer_typed", "H_answer_dict_misuse", "H_final_misuse", "H_final_var_misuse",
           "H_default_answer", "H_truncated", "H_out_of_turns", "H_repeat_phase", "H_plan_as_answer")


class Fail(Exception):
    pass


def load_sd(path=os.path.join(HERE, "stage_diagnosis.py")):
    text = open(path).read()
    if hashlib.sha256(text.replace("\nRUN = True\n", "\nRUN = False\n", 1).encode()).hexdigest() != SD_SHA:
        raise Fail("tools/stage_diagnosis.py differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader("stage_diagnosis", path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("stage_diagnosis", loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- per run
def detail(sd, run, task):
    """diagnose() plus the values the repairs need (in memory only)."""
    d = sd.diagnose(run, task)
    labels, chunks, _ = sd.subcall_outputs(run, task)
    cf = sd.counterfactual(task, labels, chunks)
    cv = sd.norm_answer(sd.code_value(run), task["rule"])
    ans = sd.norm_answer(run["answer"], task["rule"])
    return d, {"cf": cf, "cv": cv, "ans": ans, "gold": task["gold"]}


def repairs(v):
    """Oracle repairs of one wrong run: {'H': bool, 'A': bool, 'P': True / False / 'rerun'}."""
    g = v["gold"]
    p = "rerun"
    if v["cf"] is not None and v["cv"] is not None and v["cv"] == v["cf"]:
        p = v["ans"] == v["cv"]  # gold outputs -> the code gives the gold answer; the final step must pass it on
    return {"H": v["cv"] is not None and v["cv"] == g, "A": v["cf"] is not None and v["cf"] == g, "P": p}


def first_repair(r):
    for k in ("H", "A", "P"):
        if r[k] is True:
            return k
    return "P_rerun" if r["P"] == "rerun" else "none"


# ---------------------------------------------------------------- mutations (copies; the original is never changed)
def wrong_value(task, rng):
    rule, g = task["rule"], task["gold"]
    k = rule["kind"]
    if k == "count_one":
        return str(int(g) + 1)
    if k == "compare_two":
        return rng.choice([p for p in ("more common than", "less common than", "same frequency as") if p != g])
    if k in ("argmax", "argmin"):
        others = [c for c in rule["candidates"] if c != g]
        return rng.choice(others) if others else None
    users = sorted({task["lines"][i]["user"] for i in task["in_scope"]} - {g})
    return rng.choice(users) if users else str(int(g) + 1)


def keyword_block(task, rng):
    a, b = rng.sample(task["labels"], 2) if len(task["labels"]) >= 2 else (task["labels"][0], task["labels"][0])
    forms = (f'KEYWORDS = {{{a!r}: ["kw one", "kw two"], {b!r}: ["kw three", "kw four"]}}\nlabels = []\nfor q in lines:\n'
             f'    lab = {a!r}\n    for k, ws in KEYWORDS.items():\n        if any(w in q.lower() for w in ws):\n            lab = k\n'
             f'    labels.append(lab)\n',
             f'labels = []\nfor q in lines:\n    if "kw one" in q.lower():\n        labels.append({a!r})\n    else:\n'
             f'        labels.append({b!r})\n',
             f'import re\nlabels = []\nfor q in lines:\n    if re.search(r"\\b(kw one|kw two)\\b", q, re.I):\n'
             f'        labels.append({a!r})\n    else:\n        labels.append({b!r})\n')
    return {"code": rng.choice(forms), "stdout": "", "locals": {}, "calls": []}


def mutate(sd, kind, run, task, rng):
    """A mutant of a correct run, or None if the mutation does not apply."""
    m = copy.deepcopy(run)
    if kind == "repeat_phase":
        with_calls = [b for b in m["blocks"] if b["calls"]]
        if not with_calls:
            return None
        m["blocks"].append(copy.deepcopy(rng.choice(with_calls)))
    elif kind == "plan_as_answer":
        m["answer"] = rng.choice(PLANS)
    elif kind == "typed_answer":
        w = wrong_value(task, rng)
        if w is None:
            return None
        m["blocks"].append({"code": f'answer["content"] = {w!r}\nanswer["ready"] = True\n', "stdout": "", "locals": {}, "calls": []})
        m["answer"] = w
    elif kind == "no_label_list":
        targets = [c for b in m["blocks"] for c in b["calls"]
                   if sd.lines_in(c["prompt"], task)[0] and sd.has_label_list(c["prompt"], task["labels"])]
        if not targets:
            return None
        lab = rng.choice(task["labels"])
        pat = re.compile(r"(?<![a-z0-9])" + re.escape(lab) + r"(?![a-z0-9])", re.I)
        for c in targets:
            c["prompt"] = pat.sub("", c["prompt"])
    elif kind == "keyword":
        for b in m["blocks"]:
            b["calls"] = []
        m["blocks"].insert(0, keyword_block(task, rng))
    else:
        raise ValueError(kind)
    return m


# ---------------------------------------------------------------- aggregates
def quart(xs):
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    q = lambda f: s[int(round(f * (len(s) - 1)))]
    return {"n": len(s), "min": s[0], "q1": q(0.25), "median": statistics.median(s), "q3": q(0.75), "max": s[-1]}


def bins(xs, edges):
    out, lo = {}, None
    for e in edges:
        out[f"<={e}" if lo is None else f"{lo + 1}-{e}"] = sum((lo is None or x > lo) and x <= e for x in xs)
        lo = e
    out[f">{edges[-1]}"] = sum(x > edges[-1] for x in xs)
    return out


def with_without(items, flag):
    """(runs with flag, correct among them, runs without, correct among them)."""
    w = [d for d in items if d["flags"][flag]]
    wo = [d for d in items if not d["flags"][flag]]
    ok = lambda xs: sum(d["stage"] == "correct" for d in xs)
    return {"with": len(w), "with_correct": ok(w), "without": len(wo), "without_correct": ok(wo),
            "acc_with": round(ok(w) / len(w), 4) if w else None, "acc_without": round(ok(wo) / len(wo), 4) if wo else None}


def part1(items):
    """items: [(diag, values, row)] of one set."""
    ds = [d for d, _, _ in items]
    wrong = [d for d in ds if d["stage"] != "correct"]
    calls = [d["n_calls"] for d in ds]
    sizes = [s for d in ds for s in d["lines_per_call"]]
    cov = [d["coverage"] for d in ds]
    le = [d["label_eval"] for d in ds]
    h = [d for d in wrong if d["stage"] == "H"]
    return {
        "runs": len(ds), "correct": len(ds) - len(wrong), "wrong": len(wrong),
        "primary": {s: sum(d["stage"] == s for d in wrong) for s in ("H", "A", "P", "D", "unknown")},
        "calls_per_run": {**quart(calls), "bins": bins(calls, [0, 10, 50, 200, 1000])},
        "lines_per_context_call": {**quart(sizes), "share_one": round(sum(s == 1 for s in sizes) / len(sizes), 4) if sizes else None},
        "coverage": {"mean": round(statistics.mean(cov), 4) if cov else None, "share_eq_1": round(sum(c >= 1 for c in cov) / len(cov), 4) if cov else None,
                     "share_lt_half": round(sum(c < 0.5 for c in cov) / len(cov), 4) if cov else None},
        "keyword_runs": sum(d["flags"]["D_keyword"] for d in ds),
        "no_subcall_runs": sum(d["flags"]["S_none"] for d in ds),
        "flag_S_no_label_list": with_without(ds, "S_no_label_list"),
        "flag_S_no_definitions": with_without(ds, "S_no_definitions"),
        "flags_correct": {k: sum(d["flags"][k] for d in ds if d["stage"] == "correct") for k in sorted(ds[0]["flags"])} if ds else {},
        "flags_wrong": {k: sum(d["flags"][k] for d in wrong) for k in sorted(ds[0]["flags"])} if ds else {},
        "subcall_label_items": sum(a for a, _ in le), "subcall_label_right": sum(b for _, b in le),
        "subcall_label_accuracy": round(sum(b for _, b in le) / sum(a for a, _ in le), 4) if sum(a for a, _ in le) else None,
        "H_primary": len(h), "H_primary_by_flag": {k: sum(d["flags"][k] for d in h) for k in H_TYPES},
        "H_primary_with_no_H_flag": sum(not any(d["flags"][k] for k in H_TYPES) for d in h),
    }


def part2(items):
    wrong = [(d, v) for d, v, _ in items if d["stage"] != "correct"]
    n = len(items)
    reps = [(d["stage"], repairs(v)) for d, v in wrong]
    out = {"runs": n, "wrong": len(wrong),
           "rescued": {k: sum(r[k] is True for _, r in reps) for k in ("H", "A", "P")},
           "P_needs_rerun": sum(r["P"] == "rerun" for _, r in reps),
           "points": {k: round(100 * sum(r[k] is True for _, r in reps) / n, 2) if n else None for k in ("H", "A", "P")},
           "cross": {s: {c: sum(st == s and first_repair(r) == c for st, r in reps) for c in ("H", "A", "P", "P_rerun", "none")}
                     for s in ("H", "A", "P", "D", "unknown")}}
    own = [(st, r) for st, r in reps if st in ("H", "A", "P")]
    out["match"] = {"n": len(own), "own_repair_rescues": sum(r[st] is True for st, r in own),
                    "first_repair_equals_stage": sum(first_repair(r) == st for st, r in own)}
    return out


def part3(sd, items, rng, sink):
    res = {k: {"applied": 0, "not_applicable": 0, "tp": 0, "fn": 0, "fp": 0, "tn": 0} for k in MUTATIONS}
    res["typed_answer"]["also_H_answer_ne_code"] = 0
    for d, _, (run, task, key) in items:
        if d["stage"] != "correct":
            continue
        for kind, flag in MUTATIONS.items():
            m = mutate(sd, kind, run, task, rng)
            r = res[kind]
            if m is None:
                r["not_applicable"] += 1
                continue
            r["applied"] += 1
            dm = sd.diagnose(m, task)
            r["tp" if dm["flags"][flag] else "fn"] += 1
            r["fp" if d["flags"][flag] else "tn"] += 1
            if kind == "typed_answer" and dm["flags"]["H_answer_ne_code"]:
                r["also_H_answer_ne_code"] += 1
            sink.write(json.dumps({"key": key, "mutation": kind, "flag": flag, "original_flag": d["flags"][flag],
                                   "mutant_flag": dm["flags"][flag], "mutant": m}) + "\n")
    for r in res.values():
        r["precision"] = round(r["tp"] / (r["tp"] + r["fp"]), 4) if r["tp"] + r["fp"] else None
        r["recall"] = round(r["tp"] / (r["tp"] + r["fn"]), 4) if r["tp"] + r["fn"] else None
    return res


# ---------------------------------------------------------------- data
def load_primary(sd, a):
    import glob
    import pyarrow.parquet as pq
    sra = sd.load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    rows_by_set = {}
    for name in PRIMARY:
        rows, seen = [], set()
        for f in sd.SETS[name]:
            p = f.format(gen=a.gen_run) if "{gen}" in f else os.path.join(ROOT, f)
            for r in map(json.loads, open(p)):
                if r.get("depth") != 1 or r.get("arm") not in ("lib", None) or r.get("status") == "skipped_budget":
                    continue
                k = (str(r["task_id"]), str(r["seed"]))
                if k not in seen:
                    seen.add(k)
                    rows.append((r, os.path.join(os.path.dirname(p), "trajectories")))
        rows_by_set[name] = rows
    ids = sorted({int(str(r["task_id"]).split("_")[1]) for rs in rows_by_set.values() for r, _ in rs})
    shard_rows = {}
    for path in sorted(glob.glob(a.shards)):
        for x in pq.read_table(path, columns=["id", "dataset", "context_window_text_with_labels", "question", "task",
                                              "answer_type", "answer"], filters=[("id", "in", ids)]).to_pylist():
            shard_rows[f"oolong_{x['id']}"] = x
    labels_of = {}
    for x in shard_rows.values():
        labels_of.setdefault(x["dataset"], set()).update(g.lower() for *_, g in sra.parse_lines(x["context_window_text_with_labels"], True) if g)
    by_key = {}
    for name, rows in rows_by_set.items():
        for r, tdir in sorted(rows, key=lambda z: (str(z[0]["task_id"]), str(z[0]["seed"]))):
            x = shard_rows.get(str(r["task_id"]))
            if x is None:
                raise Fail(f"{name}: a task is missing from the shards")
            task = sd.make_task(x, sorted(labels_of[x["dataset"]]), sra)
            run = sd.load_run(r, tdir)
            key = f"{name}:{sd.G_CODES[x['dataset']]}" if name == "G" else name
            if task is not None and run is not None:
                by_key.setdefault(key, []).append((r, task, run))
    return by_key, labels_of, [x["question"] for x in shard_rows.values()], sra


def run(a):
    sd = load_sd()
    main_out = json.load(open(a.main))
    by_key, labels_of, questions, sra = load_primary(sd, a)
    rng = random.Random(SEED)
    out = {"seed": SEED, "sets": {}}
    pooled = []
    os.makedirs(a.mutants_dir)
    with open(os.path.join(a.mutants_dir, "mutants.jsonl"), "w") as sink:
        for key in sorted(by_key):
            items = []
            for r, task, rn in by_key[key]:
                d, v = detail(sd, rn, task)
                items.append((d, v, (rn, task, key), r))
            p1 = part1([(d, v, r) for d, v, _, r in items])
            if p1["primary"] != main_out[key]["primary"] or p1["wrong"] != main_out[key]["wrong"]:
                raise Fail(f"{key}: primary stages differ from the stage-diagnosis output")
            top = max(items, key=lambda z: z[3].get("subcalls_attempted") or 0)
            p1["most_subcalls_run"] = {"subcalls_attempted": top[3].get("subcalls_attempted"), "stage": top[0]["stage"],
                                       "n_calls_in_trajectory": top[0]["n_calls"], "coverage": round(top[0]["coverage"], 4),
                                       "flags": sorted(k for k, f in top[0]["flags"].items() if f),
                                       "repairs": repairs(top[1]) if top[0]["stage"] != "correct" else None}
            out["sets"][key] = {"part1": p1, "part2": part2([(d, v, r) for d, v, _, r in items]),
                                "part3": part3(sd, [(d, v, x) for d, v, x, _ in items], rng, sink)}
            pooled += [(d, v, r) for d, v, _, r in items]
    out["pooled"] = {"part1": {k: v for k, v in part1(pooled).items()}, "part2": part2(pooled)}
    p3 = {k: {c: sum(out["sets"][s]["part3"][k][c] for s in out["sets"]) for c in ("applied", "not_applicable", "tp", "fn", "fp", "tn")}
          for k in MUTATIONS}
    for r in p3.values():
        r["precision"] = round(r["tp"] / (r["tp"] + r["fp"]), 4) if r["tp"] + r["fp"] else None
        r["recall"] = round(r["tp"] / (r["tp"] + r["fn"]), 4) if r["tp"] + r["fn"] else None
    p3["typed_answer"]["also_H_answer_ne_code"] = sum(out["sets"][s]["part3"]["typed_answer"]["also_H_answer_ne_code"] for s in out["sets"])
    out["pooled"]["part3"] = p3
    text = json.dumps(out, indent=1, sort_keys=True)
    hits = sra.output_scan(text, set().union(*labels_of.values()), questions)
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--gen-run", required=True)
    ap.add_argument("--main", required=True)
    ap.add_argument("--mutants-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out) or os.path.exists(a.mutants_dir):
        print("FAIL: --out or --mutants-dir exists (refusing to overwrite)", file=sys.stderr)
        return 2
    try:
        text = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    open(a.out, "w").write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
