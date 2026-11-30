"""Inputs of "Cross-partition voting on 131K data" (2026-11-30; family "sub-call formats"; docs/gap1-go-stop-rules.md).
Offline replay with fixed prompts (no root), Qwen3-4B-Instruct-2507, the R1-keyed format UNCHANGED: template
"r1_template" of kernel_labelcheck/sf_templates.json (sha256 as tools/sf_units.json), tools/sf_prepare.r1_prompt,
K_BATCH = 10, seeds 1001-1005, the pilot's A sampling (all pinned, not edited).

Units: the (window, question) pairs of the single-question sub-calls with a gold label (detection as
tools/label_check_analysis.qb_tasks; replies equal to the depth-1 limit text of tools/rba_build.py skipped and counted) of
two run sets at 131,072 tokens on the same 40 H-131K tasks (2 windows):
  A131  Step A-131K, versions 11-12 (outputs/stepA131k + outputs/stepA131k_rerun; cut 20,000 characters);
  RB    read budget x depth, versions 19-21 (outputs/rb_s1, rba_s1, rba_s2; the runs at cut 2,000 characters; the 8
        reference runs at 20,000 are not part of RB).
The original label of a unit = the parsed label of its first single-question sub-call in run order (A131's runs first).
Batchings (4 ways, batches of 10, the last one shorter; the same batching for every seed):
  W0  the ORIGINAL procedure of R1-keyed (tools/sf_prepare.r1_batches: order sha256(R1_SALT + "\\x1f" + unit id));
  W1, W2, W3  the procedure of "R1-keyed robustness" (tools/rk_prepare.partition: order sha256(unit id + "\\x1f" + seed))
        with partition seeds 1, 2, 3.
Requests: W0, W1, W2, W3; within a way repetition-major (seeds in order), batches in order; 4 x 495 x 5 = 9,900.
Also built (used by tools/vt_analysis.py): per run set the rule-resolved tasks with per-run labels (the construction of
tools/label_check_analysis.qb_tasks).

Outputs:
  --spec   <file>  the registered request list WITH DATASET TEXT and label names (never commit; git-ignored
                   kernel_labelcheck/vt_spec.json). Its sha256 is the registered request-list sha256.
  --kinput <file>  the kernel input in compact form (every unit's question once, the label list, the template, the 4
                   batchings as unit indices, seeds, sampling); dataset text and label names: git-ignored
                   kernel_labelcheck/vt_kinput.json. The kernel rebuilds the requests from it.
  --units  <file>  committable: unit ids, the batchings as unit ids, counts, sha256 of the spec, the kernel input, the
                   templates and tools/sf_units.json. No text, no label names, no gold.
Prints counts and sha256 only.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/vt_prepare.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --spec kernel_labelcheck/vt_spec.json --kinput kernel_labelcheck/vt_kinput.json --units tools/vt_units.json
Exit codes: 0 done; 2 self-check failed or input error (nothing written).
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # reused files, unchanged
    "tools/sf_prepare.py": "2eb0ee1812b62abfb2b1bd18b4452aa2310e0cd4abc4a4980101278c34ddd0c3",
    "tools/sf_units.json": "870ed28240964c2b671b45e4098c9b27fa8c3ccfb4c9def79feab2048041923e",
    "tools/labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/rk_prepare.py": "348071680eac17f39082184d4691c63dec31fa331669588140658566203f9108",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
SETS = {"A131": (["outputs/stepA131k/results.jsonl", "outputs/stepA131k_rerun/results.jsonl"], 20000),
        "RB": (["outputs/rb_s1/rb/results.jsonl", "outputs/rba_s1/rb/results.jsonl", "outputs/rba_s2/rb/results.jsonl"],
               2000)}
DEPTH1_LIMIT_TEXT = "Error: depth-1 time limit reached; this sub-call was not sent."  # tools/rba_build.py
WAY_SEEDS = {"W1": 1, "W2": 2, "W3": 3}
WAYS = ("W0", "W1", "W2", "W3")
FORMAT = "cross-partition voting 131K spec 1"
EXPECT = {"units": 4944, "tasks": 40, "windows": 2, "batches": 495, "requests": 9900,
          "runs": {"A131": 160, "RB": 160}, "calls": {"A131": 67943, "RB": 41892}, "limit": {"A131": 0, "RB": 1}}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def serialise(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def check_pinned():
    for rel, want in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != want:
            raise Fail(f"pinned file changed: {rel}")


# ---------------------------------------------------------------- pure functions (tests: tools/test_vt.py)
def batchings(ids, sfp, rkp):
    """The four batchings of the unit ids: W0 by the original procedure, W1-W3 by the robustness procedure."""
    ways = {"W0": sfp.r1_batches(ids, sfp.K_BATCH)}
    for W, s in WAY_SEEDS.items():
        ways[W] = rkp.partition(ids, s, sfp.K_BATCH)
    seen = []
    for W in WAYS:
        bt = ways[W]
        if sorted(u for b in bt for u in b) != sorted(ids) or any(len(b) != sfp.K_BATCH for b in bt[:-1]) \
                or not 0 < len(bt[-1]) <= sfp.K_BATCH:
            raise Fail(f"{W}: not a partition of the units into batches of {sfp.K_BATCH}")
        if rkp.as_sets(bt) in seen:
            raise Fail(f"{W}: equal to another batching")
        seen.append(rkp.as_sets(bt))
    return ways


def requests(sfp, tj, labels, units, ways):
    """units: {unit id: (window, question, ...)}. Kernel order: W0..W3, repetition-major, batches in order."""
    req = []
    for W in WAYS:
        for j, s in enumerate(sfp.SEEDS, 1):
            req += [{"model": "4b", "arm": W, "batch": b, "units": us, "rep": j, "seed": s,
                     "prompt": sfp.r1_prompt(tj, labels, [units[u][1] for u in us])} for b, us in enumerate(ways[W])]
    for x in req:
        x["key"] = f"{x['arm']}|b{x['batch']:03d}|{x['rep']}"
    if len({x["key"] for x in req}) != len(req):
        raise Fail("duplicate request key")
    return req


def spec_bytes(req, sampling, k_batch=10):
    return serialise({"format": FORMAT, "sampling": sampling, "k_batch": k_batch, "requests": req})


def kernel_input(tj, labels, units, ways, sfp, sampling):
    """Compact kernel input: every unit's question once (unit order = sorted ids), the batchings as unit indices."""
    ids = sorted(units)
    pos = {u: i for i, u in enumerate(ids)}
    return {"format": FORMAT, "sampling": sampling, "k_batch": sfp.K_BATCH, "seeds": list(sfp.SEEDS),
            "labels": list(labels), "template": tj["r1_template"], "units": ids, "texts": [units[u][1] for u in ids],
            "ways_order": list(WAYS), "ways": {W: [[pos[u] for u in b] for b in ways[W]] for W in WAYS}}


def read_d1(files, cut):
    """Executed depth-1 library-prompt runs at the given cut, unique by run id, in file order."""
    runs, seen = [], set()
    for f in files:
        for line in open(os.path.join(ROOT, f)):
            d = json.loads(line)
            if d.get("depth") != 1 or d.get("arm") != "lib" or d.get("status") in (None, "", "skipped_budget") \
                    or d.get("trunc_limit") != cut:
                continue
            if d["run_id"] in seen:
                raise Fail("duplicate run id")
            seen.add(d["run_id"])
            runs.append({"task": str(d["task_id"]), "seed": str(d["seed"]), "run_id": d["run_id"],
                         "traj": os.path.join(ROOT, os.path.dirname(f), "trajectories", d["run_id"])})
    return runs


def collect(shards, labels, sra, sa, r, prep):
    """Units of both run sets and per set the rule-resolved tasks. Returns (units {id: (window, question, gold lower,
    original label)}, sets {S: {"runs", "calls", "limit", "tasks_qb"}}, questions of the windows)."""
    import pyarrow.parquet as pq
    runs = {S: read_d1(files, cut) for S, (files, cut) in SETS.items()}
    tasks = sorted({x["task"] for v in runs.values() for x in v})
    if len(tasks) != EXPECT["tasks"]:
        raise Fail(f"{len(tasks)} tasks")
    rows, where = {}, {}
    cols = ["id", "dataset", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
            "task", "answer_type", "answer"]
    for p in sorted(glob.glob(shards)):
        for x in pq.read_table(p, columns=cols, filters=[("id", "in", [int(t.split("_")[1]) for t in tasks])]).to_pylist():
            if f"oolong_{x['id']}" in rows:
                raise Fail("a task found in two shards")
            rows[f"oolong_{x['id']}"] = x
            where[f"oolong_{x['id']}"] = p
    if sorted(rows) != tasks or {x["dataset"] for x in rows.values()} != {"trec_coarse"}:
        raise Fail("tasks not found in the shards or not trec_coarse")
    for p in sorted(set(where.values())):
        if sorted(l.lower() for l in r.oracle_label_set(p, "trec_coarse")) != list(labels):
            raise Fail("the label set differs from S1's")
    if len({x["context_window_id"] for x in rows.values()}) != EXPECT["windows"]:
        raise Fail("windows")
    tables = {t: r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"]) for t in tasks}
    units, sets = {}, {}
    for S in SETS:
        per_run, n, limit = {}, 0, 0
        for run_ in runs[S]:
            t = run_["task"]
            T, wk = tables[t], rows[t]["context_window_id"]
            pr = {}
            for it in sa.cov.traj_lines(run_["traj"])[1:]:
                for cb in it.get("code_blocks") or []:
                    for c in (cb.get("result") or {}).get("rlm_calls") or []:
                        h = T.hits(T.prompt_text(c.get("prompt")))
                        if len(h) != 1 or T.gold.get(T.questions[h[0]]) is None:
                            continue
                        resp = c.get("response") if isinstance(c.get("response"), str) else ""
                        if resp == DEPTH1_LIMIT_TEXT:
                            limit += 1
                            continue
                        q = T.questions[h[0]]
                        n += 1
                        lb = sa.parse_label(resp.lower(), labels)
                        u = prep.unit_id(wk, q)
                        if u not in units:
                            units[u] = (wk, q, T.gold[q].lower(), lb)
                        if q not in pr or (pr[q] is None and lb is not None):
                            pr[q] = lb
            per_run[run_["run_id"]] = (t, pr)
        tasks_qb = []
        for t in tasks:
            x = rows[t]
            rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], labels)
            if rule["kind"] in ("excluded", "label_independent"):
                continue
            gl = [(d, u_, q, lb.lower()) for d, u_, q, lb in sra.parse_lines(x["context_window_text_with_labels"], True)]
            g_ans = sra.answer_of(rule, [(u_, lb) for d, u_, q, lb in gl if sra.in_scope(rule, d, u_)])
            if g_ans is None or g_ans != sra.norm_answer(x["answer"]):
                continue
            uid = {q: prep.unit_id(x["context_window_id"], q) for q in tables[t].questions}
            tasks_qb.append((rule["kind"], rule, gl, g_ans,
                             [(rid, pr) for rid, (tt, pr) in per_run.items() if tt == t], uid))
        if len(runs[S]) != EXPECT["runs"][S] or n != EXPECT["calls"][S] or limit != EXPECT["limit"][S]:
            raise Fail(f"{S}: {len(runs[S])} runs, {n} single-question sub-calls with gold, {limit} limit replies")
        sets[S] = {"runs": len(runs[S]), "calls": n, "limit": limit, "tasks_qb": tasks_qb}
    if len(units) != EXPECT["units"]:
        raise Fail(f"{len(units)} units")
    return units, sets, {q for T in tables.values() for q in T.questions}


def build_all(shards, sf=None):
    """Everything the spec, the kernel input and the analysis need. sf: a prebuilt tools/sf_prepare.build_all tuple."""
    check_pinned()
    sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
    rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    if sf is None:
        try:
            sf = sfp.build_all(shards)
        except sfp.Fail as e:
            raise Fail(str(e))
    inp, tj, tsha, req_sf, batches_sf, b_sf, prep = sf
    reg = json.load(open(os.path.join(HERE, "sf_units.json")))
    if sha(b_sf) != reg["spec_sha256"] or tsha != reg["templates_sha256"]:
        raise Fail("sub-call formats inputs differ from tools/sf_units.json")
    L = inp["labels"]
    units, sets, questions = collect(shards, L, sra, sa, r, prep)
    ids = sorted(units)
    ways = batchings(ids, sfp, rkp)
    if any(len(ways[W]) != EXPECT["batches"] for W in WAYS):
        raise Fail("batch counts")
    req = requests(sfp, tj, L, units, ways)
    if len(req) != EXPECT["requests"]:
        raise Fail("request count")
    kin = kernel_input(tj, L, units, ways, sfp, prep.SAMPLING)
    return {"sf": sf, "labels": L, "units": units, "sets": sets, "ways": ways, "req": req, "questions": questions,
            "spec": spec_bytes(req, prep.SAMPLING, sfp.K_BATCH), "kinput": serialise(kin), "tsha": tsha, "prep": prep,
            "sfp": sfp, "rkp": rkp, "sra": sra, "sa": sa}


def units_record(B):
    cnt = {}
    for x in B["req"]:
        cnt[x["arm"]] = cnt.get(x["arm"], 0) + 1
    return {"note": ("Cross-partition voting on 131K data inputs (2026-11-30); unit ids are sha256 prefixes of (window "
                     "id, question); no text, no labels"),
            "units": sorted(B["units"]), "n_units": len(B["units"]), "way_seeds": WAY_SEEDS,
            "order_keys": {"W0": "sha256(R1_SALT + '\\x1f' + unit id) (tools/sf_prepare.r1_batches)",
                           "W1-W3": "sha256(unit id + '\\x1f' + str(seed)) (tools/rk_prepare.partition)"},
            "batches": B["ways"], "sets": {S: {k: v for k, v in X.items() if k != "tasks_qb"} | {
                "rule_resolved_tasks": len(X["tasks_qb"])} for S, X in B["sets"].items()},
            "seeds": B["sfp"].SEEDS, "k_batch": B["sfp"].K_BATCH, "sampling": B["prep"].SAMPLING,
            "request_counts": cnt, "requests": len(B["req"]), "spec_sha256": sha(B["spec"]),
            "kinput_sha256": sha(B["kinput"]), "templates_sha256": B["tsha"],
            "sf_units_sha256": PINNED["tools/sf_units.json"]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--kinput", required=True)
    ap.add_argument("--units", required=True)
    a = ap.parse_args(argv)
    try:
        for p in (a.spec, a.kinput):
            if os.path.exists(p):
                raise Fail(f"{p} exists (refusing to overwrite)")
        B = build_all(a.shards)
        rec = units_record(B)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.spec, "wb") as f:
        f.write(B["spec"])
    with open(a.kinput, "wb") as f:
        f.write(B["kinput"])
    with open(a.units, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    for S, X in B["sets"].items():
        print(f"{S}: depth-1 runs {X['runs']}; single-question sub-calls with gold {X['calls']} (depth-1 limit replies "
              f"skipped {X['limit']}); rule-resolved tasks {len(X['tasks_qb'])}")
    print(f"units {rec['n_units']}; batchings {', '.join(WAYS)}: {EXPECT['batches']} batches each, all different")
    print(f"requests {rec['requests']}: {json.dumps(rec['request_counts'], sort_keys=True)}")
    print(f"spec (request list) sha256 {rec['spec_sha256']} ({len(B['spec'])} bytes); kernel input sha256 "
          f"{rec['kinput_sha256']} ({len(B['kinput'])} bytes); templates sha256 {B['tsha']}; units file {a.units} "
          f"sha256 {sha(open(a.units, 'rb').read())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
