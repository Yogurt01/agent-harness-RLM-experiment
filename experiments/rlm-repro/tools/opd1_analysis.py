"""Analysis of "OOLONG-Pairs: d1 baseline at 32K" (docs/oolong-pairs-d1.md) and its stage diagnosis
(docs/stage-diagnosis-scheme.md, "OOLONG-Pairs"). Offline, descriptive: no test, no decision. Prints and writes
aggregates only (counts, means; question ids 01-20; no label name, question, line, pair, answer, prompt or code).

Scoring (the registration's rule, unchanged): answer text = the row's `response`; pairs = every match of
PAIR_RE (secondary: LOOSE_RE), IDs read as integers, stored unordered (min, max), equal IDs dropped, duplicates once;
gold = the gold file's pairs read the same way; precision, recall, F1 (0 if no pair parsed or no overlap); a run
without a row, with an error status or without a response counts F1 = 0 (intention to treat) and is counted
separately. Task score = mean F1 over seeds; benchmark score = mean over queries.

Stage diagnosis (detectors of tools/stage_diagnosis.py unchanged, pinned through tools/stage_followup1.py):
  task = window 0 (every line in scope; the 6 labels), a pseudo rule (kind "pairs") so that the single-answer parts of
  diagnose() stay inert; used: coverage, D_* and S_* flags, per-line sub-call labels (P accuracy), the H flags
  H_answer_typed, H_answer_dict_misuse, H_default_answer, H_truncated, H_out_of_turns, H_repeat_phase, H_final_*.
  Pair forms of two H flags: H_plan_as_answer_pairs (code fence, "llm_query" or a plan marker at the start, or >= 3
  non-empty lines and no pair parsed) and H_answer_ne_code_pairs (the code's last value holds >= 1 pair and its pair
  set differs from the answer's).
  D counterfactual: gold labels on the run's read set (tools/stage_followup1.read_set), pairs built by the query's
  rule from those lines only, F1 against gold. A counterfactual: the run's own per-line sub-call labels
  (stage_diagnosis.subcall_outputs), pairs by the rule from the labelled lines only, F1; "not computable" if no line
  has a per-line label. Workflow level W0-W3 (tools/stage_followup1.level). Flags compared between runs with
  F1 >= 0.5 and F1 < 0.5. The pair builder must reproduce the gold file on the gold labels of window 0 (20 of 20),
  else FAIL.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/opd1_analysis.py --run <download folder> --gold <oolong-pairs-32768.json> \\
      --questions <questions.json> --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/opd1_analysis.json
"""
import argparse, collections, glob, hashlib, importlib.machinery, importlib.util, itertools, json, os, re, statistics, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
FU_SHA = "4c79c70a5770f9422351f6644254e4aecd40fd895e6bec71fba7425f060ea8ef"  # tools/stage_followup1.py
GOLD_SHA = "22842670c332bd357eabcacde621e1807d0d8c832bd90b3f29eb4b8578f61cb6"
QUESTIONS_SHA = "9d147c25ce727d09d35470ef267db59b3877132429b8b0269a46d941f252cada"
CONTEXT_SHA = "4d761ff162fc69b1f1a182a46bfb56b5704f1e8d622b4dc645ed5ead865ce619"
SOURCE_ID = 15000200
SEEDS = (1, 2, 3, 4)
QIDS = [f"{i:02d}" for i in range(1, 21)]
PAIR_RE = re.compile(r"\(\s*(\d+)\s*,\s*(\d+)\s*\)")
LOOSE_RE = re.compile(r"(\d+)\s*,\s*(\d+)")
PREF = {"D": "desc", "E": "enti", "H": "huma", "N": "nume", "L": "loca", "A": "abbr"}
D = date.fromisoformat
# The 20 rules (tools/oolong_pairs_check.py): sym -> (codes, date rule or None); asym -> (conditions X, conditions Y)
Q = {1: ("sym", "NL", None), 2: ("sym", "EH", None), 3: ("sym", "DA", None), 4: ("sym", "HL", ("H", "after", "2023-01-06")),
     5: ("sym", "EN", ("E", "before", "2023-03-15")), 6: ("sym", "LA", None), 7: ("sym", "DN", ("N", "after", "2023-02-01")),
     8: ("sym", "HD", None), 9: ("sym", "EL", ("L", "after", "2023-04-10")), 10: ("sym", "NA", ("A", "before", "2023-05-20")),
     11: ("asym", [("E", ">=", 1), ("A", ">=", 1)], [("E", "==", 1)]), 12: ("asym", [("N", ">=", 2)], [("L", ">=", 1), ("H", ">=", 1)]),
     13: ("asym", [("D", "==", 1)], [("A", ">=", 1), ("E", ">=", 1)]), 14: ("asym", [("H", ">=", 1), ("N", ">=", 1)], [("L", "==", 2)]),
     15: ("asym", [("E", ">=", 1), ("L", ">=", 1), ("A", ">=", 1)], [("N", "==", 1)]),
     16: ("asym", [("D", ">=", 1), ("H", ">=", 1)], [("E", ">=", 2), ("A", "==", 1)]),
     17: ("asym", [("N", "==", 1)], [("L", ">=", 1), ("D", ">=", 1)]),
     18: ("asym", [("A", ">=", 1), ("H", "==", 1)], [("E", ">=", 1), ("N", ">=", 1)]),
     19: ("asym", [("L", ">=", 2), ("E", ">=", 1)], [("D", "==", 1), ("A", "==", 1)]),
     20: ("asym", [("N", ">=", 1), ("H", ">=", 1)], [("L", ">=", 1), ("E", ">=", 1), ("A", "==", 1)])}
OPS = {">=": lambda a, b: a >= b, "==": lambda a, b: a == b}
H_KEEP = ("H_answer_typed", "H_answer_dict_misuse", "H_default_answer", "H_truncated", "H_out_of_turns", "H_repeat_phase",
          "H_final_misuse", "H_final_var_misuse")
FLAGS = ("D_coverage_lt_1", "D_keyword", "S_none", "S_per_line", "S_repeats", "S_no_label_list", "S_no_definitions",
         "P_wrong_in_scope", "P_not_evaluable") + H_KEEP + ("H_plan_as_answer_pairs", "H_answer_ne_code_pairs")


class Fail(Exception):
    pass


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load_fu(path=os.path.join(HERE, "stage_followup1.py")):
    if sha_file(path) != FU_SHA:
        raise Fail("tools/stage_followup1.py differs from the pinned version")
    loader = importlib.machinery.SourceFileLoader("stage_followup1", path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("stage_followup1", loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- scoring
def parse_pairs(text, loose=False):
    out = set()
    for a, b in (LOOSE_RE if loose else PAIR_RE).findall(text or ""):
        x, y = int(a), int(b)
        if x != y:
            out.add((min(x, y), max(x, y)))
    return out


def prf(pred, gold):
    inter = len(pred & gold)
    if not pred or not inter:
        return 0.0, (inter / len(pred) if pred else 0.0), 0.0
    p, r = inter / len(pred), inter / len(gold)
    return 2 * p * r / (p + r), p, r


def code_of(label):
    lab = (label or "").lower()
    return next((c for c, p in PREF.items() if lab.startswith(p)), None)


def build_pairs(q, triples):
    """Pairs of the query's rule from (user, date, code) triples (only those lines)."""
    cnt, dates = collections.defaultdict(collections.Counter), collections.defaultdict(lambda: collections.defaultdict(list))
    for u, d, c in triples:
        if c is None:
            continue
        cnt[u][c] += 1
        dates[u][c].append(d)
    users = sorted(cnt, key=int)
    kind, a, b = Q[q]
    got = set()
    if kind == "sym":
        def good(u):
            if not any(cnt[u][c] for c in a):
                return False
            if b:
                c, op, dt = b
                return all(x is not None and ((x > D(dt)) if op == "after" else (x < D(dt))) for x in dates[u][c])
            return True
        ok = [u for u in users if good(u)]
        got = {(int(x), int(y)) for x, y in itertools.combinations(ok, 2)}
    else:
        fx = lambda u: all(OPS[o](cnt[u][c], n) for c, o, n in a)
        fy = lambda u: all(OPS[o](cnt[u][c], n) for c, o, n in b)
        for x, y in itertools.combinations(users, 2):
            if (fx(x) and fy(y)) or (fx(y) and fy(x)):
                got.add((int(x), int(y)))
    return {(min(p), max(p)) for p in got}


# ---------------------------------------------------------------- diagnosis
def pairs_flags(sd, run, d):
    f = {k: d["flags"][k] for k in FLAGS if k in d["flags"]}
    ans = run["answer"] or ""
    parsed = parse_pairs(ans)
    f["H_plan_as_answer_pairs"] = ("```" in ans or "llm_query" in ans or bool(re.match(r"\s*(step\s*1\b|1\.\s|first[,:]? )", ans, re.I))
                                   or (sum(1 for l in ans.splitlines() if l.strip()) >= 3 and not parsed))
    cv = parse_pairs(sd.code_value(run) or "")
    f["H_answer_ne_code_pairs"] = bool(cv) and cv != parsed
    return f


def make_task(sd, lines_lab):
    lines, by_text = [], {}
    for i, (d, u, q, g) in enumerate(lines_lab):
        lines.append({"text": sd.norm_text(q), "user": u, "date": d, "gold": (g or "").lower()})
        by_text.setdefault(sd.norm_text(q), []).append(i)
    labels = sorted({x["gold"] for x in lines if x["gold"]})
    return {"labels": labels, "rule": {"kind": "pairs", "candidates": [], "scope": ("all",)}, "lines": lines,
            "by_text": by_text, "in_scope": list(range(len(lines))), "gold": None}


def diag_run(sd, fu, run, task, q, gold_pairs):
    d = sd.diagnose(run, task)
    flags = pairs_flags(sd, run, d)
    read = fu.read_set(sd, run, task, d["flags"]["D_keyword"])
    trip = [(task["lines"][i]["user"], task["lines"][i]["date"], code_of(task["lines"][i]["gold"])) for i in sorted(read)]
    d_f1 = prf(build_pairs(q, trip), gold_pairs)[0] if trip else 0.0
    labels, _, _ = sd.subcall_outputs(run, task)
    if labels:
        trip_a = [(task["lines"][i]["user"], task["lines"][i]["date"], code_of(l)) for i, l in labels.items()]
        a_f1 = prf(build_pairs(q, trip_a), gold_pairs)[0]
    else:
        a_f1 = None
    le = d["label_eval"]
    return {"flags": flags, "level": fu.level(d), "coverage": d["coverage"], "read_lines": len(read), "d_f1": d_f1,
            "a_f1": a_f1, "label_eval": le, "n_calls": d["n_calls"]}


# ---------------------------------------------------------------- aggregation
def stats(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "mean": round(statistics.mean(xs), 4), "median": round(statistics.median(xs), 4),
            "min": round(min(xs), 4), "max": round(max(xs), 4)}


def run(a):
    import pyarrow.parquet as pq
    fu = load_fu()
    sv = fu.load_sv()
    sd = sv.load_sd()
    sra = sd.load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    if sha_file(a.gold) != GOLD_SHA or sha_file(a.questions) != QUESTIONS_SHA:
        raise Fail("gold or questions file differs from the registered sha256")
    gold = {int(x["id"]): parse_pairs("\n".join(x["answer"])) for x in json.load(open(a.gold))}
    questions = [x["question"] for x in json.load(open(a.questions))]
    row = None
    for p in sorted(glob.glob(a.shards)):
        r = pq.read_table(p, columns=["id", "context_window_text", "context_window_text_with_labels"],
                          filters=[("id", "=", SOURCE_ID)]).to_pylist()
        if r:
            row = r[0]
    if row is None or hashlib.sha256(row["context_window_text"].encode()).hexdigest() != CONTEXT_SHA:
        raise Fail("window 0 not found or its sha256 differs")
    lines_lab = sra.parse_lines(row["context_window_text_with_labels"], True)
    task = make_task(sd, lines_lab)
    trip_gold = [(x["user"], x["date"], code_of(x["gold"])) for x in task["lines"]]
    if any(build_pairs(q, trip_gold) != gold[q] for q in Q):
        raise Fail("the pair builder does not reproduce the gold file on window 0")
    # rows
    rows = {}
    bad = 0
    for l in open(os.path.join(a.run, "pairs_d1", "results.jsonl")):
        try:
            r = json.loads(l)
        except ValueError:
            bad += 1
            continue
        rows.setdefault(r["run_id"], r)
    tdir = os.path.join(a.run, "pairs_d1", "trajectories")
    per = []
    for qid in QIDS:
        for s in SEEDS:
            rid = f"pairs_{qid}_d1_L20000_s{s}"
            r = rows.get(rid)
            rec = {"q": qid, "seed": s, "has_row": r is not None}
            if r is None or r.get("status") == "skipped_budget":
                rec.update({"f1": 0.0, "executed": False})
                per.append(rec)
                continue
            g = gold[int(qid)]
            f1, p, rc = prf(parse_pairs(r.get("response")), g)
            f1l = prf(parse_pairs(r.get("response"), loose=True), g)[0]
            us = ((r.get("usage") or {}).get("model_usage_summaries") or {})
            rec.update({"executed": True, "status": r.get("status"), "ended_by": r.get("ended_by"), "f1": f1, "p": p, "r": rc,
                        "f1_loose": f1l, "pred_n": len(parse_pairs(r.get("response"))), "gold_n": len(g),
                        "no_response": not r.get("response"),
                        "subcalls_attempted": r.get("subcalls_attempted"), "subcalls_completed": r.get("subcalls_completed"),
                        "calls": sum(v.get("total_calls", 0) for v in us.values()) if us else None,
                        "in_tok": sum(v.get("total_input_tokens", 0) for v in us.values()) if us else None,
                        "out_tok": sum(v.get("total_output_tokens", 0) for v in us.values()) if us else None,
                        "wall": r.get("wall_secs"), "iterations": r.get("iterations")})
            rn = sd.load_run(r, tdir)
            if rn is not None:
                rec.update(diag_run(sd, fu, rn, task, int(qid), g))
                rec["cause"] = fu.no_subcall_cause(r, rn) if rec["flags"]["S_none"] else None
            per.append(rec)
    ex = [x for x in per if x["executed"]]
    dg = [x for x in ex if "flags" in x]
    out = {"bad_json_rows": bad, "rows": len(rows), "executed": len(ex), "planned": len(per),
           "not_started": sum(not x["has_row"] for x in per),
           "status": dict(collections.Counter(str(x["status"]) for x in ex)),
           "ended_by": dict(collections.Counter(str(x["ended_by"]) for x in ex)),
           "f1_executed": stats([x["f1"] for x in ex]), "f1_itt_80": round(sum(x["f1"] for x in per) / len(per), 4),
           "f1_loose_executed": stats([x["f1_loose"] for x in ex]),
           "precision": stats([x["p"] for x in ex]), "recall": stats([x["r"] for x in ex]),
           "f1_zero": sum(x["f1"] == 0 for x in ex), "f1_one": sum(x["f1"] == 1 for x in ex),
           "no_pair_parsed": sum(x["pred_n"] == 0 for x in ex), "no_response": sum(x["no_response"] for x in ex),
           "by_question": {q: {**stats([x["f1"] for x in ex if x["q"] == q]), "gold_pairs": len(gold[int(q)]),
                               "pred_pairs_mean": round(statistics.mean([x["pred_n"] for x in ex if x["q"] == q]), 1)}
                           for q in QIDS if any(x["q"] == q for x in ex)},
           "by_seed": {str(s): stats([x["f1"] for x in ex if x["seed"] == s]) for s in SEEDS},
           "cost": {k: stats([x[k] for x in ex]) for k in ("subcalls_attempted", "subcalls_completed", "calls", "in_tok", "out_tok", "wall", "iterations")},
           "diagnosed": len(dg)}
    hi = [x for x in dg if x["f1"] >= 0.5]
    lo = [x for x in dg if x["f1"] < 0.5]
    out["flags_by_f1_group"] = {f: {"f1_ge_half": sum(x["flags"][f] for x in hi), "f1_lt_half": sum(x["flags"][f] for x in lo)} for f in FLAGS}
    out["f1_groups"] = {"f1_ge_half": len(hi), "f1_lt_half": len(lo)}
    out["levels"] = {w: {"runs": sum(x["level"] == w for x in dg), "f1": stats([x["f1"] for x in dg if x["level"] == w])}
                     for w in ("W0", "W1", "W2", "W3")}
    out["coverage"] = stats([x["coverage"] for x in dg])
    out["read_lines"] = stats([x["read_lines"] for x in dg])
    le = [x["label_eval"] for x in dg]
    out["subcall_label_items"], out["subcall_label_right"] = sum(a for a, _ in le), sum(b for _, b in le)
    out["subcall_label_accuracy"] = round(out["subcall_label_right"] / out["subcall_label_items"], 4) if out["subcall_label_items"] else None
    out["d_counterfactual"] = {"f1": stats([x["d_f1"] for x in dg]), "f1_minus_run": stats([x["d_f1"] - x["f1"] for x in dg]),
                               "runs_d_f1_ge_half": sum(x["d_f1"] >= 0.5 for x in dg),
                               "runs_lt_half_with_d_f1_ge_half": sum(x["f1"] < 0.5 and x["d_f1"] >= 0.5 for x in dg)}
    ac = [x for x in dg if x["a_f1"] is not None]
    out["a_counterfactual"] = {"computable": len(ac), "f1": stats([x["a_f1"] for x in ac]),
                               "f1_minus_run": stats([x["a_f1"] - x["f1"] for x in ac]),
                               "runs_lt_half_with_a_f1_ge_half": sum(x["f1"] < 0.5 and x["a_f1"] >= 0.5 for x in ac)}
    out["no_subcall"] = {"runs": sum(x["flags"]["S_none"] for x in dg),
                         "causes": dict(collections.Counter(x["cause"] for x in dg if x["cause"]))}
    out["never_written_share"] = round(sum(x.get("cause") == "never_written" for x in dg) / len(dg), 4) if dg else None
    text = json.dumps(out, indent=1, sort_keys=True)
    hits = sra.output_scan(text, set(task["labels"]), questions)
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("--run", "--gold", "--questions", "--shards", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (refusing to overwrite)", file=sys.stderr)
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
