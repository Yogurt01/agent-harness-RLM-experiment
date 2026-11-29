"""Inputs of "R1-keyed robustness" (DRAFT 2026-11-29; family "sub-call formats"). Offline replay with fixed prompts
(no root), Qwen3-4B-Instruct-2507, the R1-keyed format of "sub-call formats" UNCHANGED: template "r1_template" of
kernel_labelcheck/sf_templates.json (sha256 as tools/sf_units.json), tools/sf_prepare.r1_prompt, K_BATCH = 10, seeds
1001-1005, the pilot's A sampling (all pinned, not edited).

Arms (all generated, numbered batches of 10):
  P1, P2, P3  the 747 S1 units of the label-check pilot (tools/sf_prepare.build_all, unchanged) in three NEW batchings:
              units ordered by sha256(unit id + "\\x1f" + partition seed) for the partition seeds PARTITION_SEEDS (none
              equal to the original order key sha256(R1_SALT + "\\x1f" + unit id)), cut into consecutive batches of 10
              (74 x 10 + 7); 3 x 75 batches x 5 seeds = 1,125 requests.
  S2, S3      descriptive only: the units of S2 (Qwen3-4B, four datasets, version 15) and S3 (Qwen3-8B, trec_coarse,
              versions 22-24) as tools/subcall_repeat_analysis.py defines their single-question sub-calls with gold
              (enforced-limit replies of S3 skipped, as there); unit = (window, question) (S2: (dataset, window,
              question)); batched by the ORIGINAL procedure (order sha256(R1_SALT + "\\x1f" + unit id), batches of 10;
              S2 per dataset, each with its own label set); 5 seeds. Labelled by Qwen3-4B (S3's runs used Qwen3-8B).
              S3's units are exactly the 747 S1 units, so its original batching equals the R1-keyed batches of
              tools/sf_units.json and its prompts equal the 375 R1-keyed requests of version 1 (checked): S3 sends
              no request and reuses version 1's R1-keyed replies. S2: 5 x its batches requests.
Also built here (used by tools/rk_analysis.py): per source the rule-resolved tasks with per-run labels (the
construction of tools/subcall_repeat_analysis.py, section Q-b) for the answer level.

Outputs:
  --spec  <file>   the kernel's request list WITH DATASET TEXT and label names. Never commit; git-ignored path
                   kernel_labelcheck/rk_spec.json or a scratch folder. Deterministic bytes (sorted keys).
  --units <file>   committable: partition seeds, the batches of every arm as unit ids, unit and request counts, the
                   spec's, the templates' and tools/sf_units.json's sha256. No text, no label names, no gold.
Prints counts and sha256 only.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/rk_prepare.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --spec kernel_labelcheck/rk_spec.json --units tools/rk_units.json
Exit codes: 0 done; 2 self-check failed or input error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # reused files, unchanged
    "tools/sf_prepare.py": "2eb0ee1812b62abfb2b1bd18b4452aa2310e0cd4abc4a4980101278c34ddd0c3",
    "tools/sf_units.json": "870ed28240964c2b671b45e4098c9b27fa8c3ccfb4c9def79feab2048041923e",
    "tools/labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
PARTITION_SEEDS = {"P1": 1, "P2": 2, "P3": 3}
PARTITIONS = tuple(PARTITION_SEEDS)
SOURCES_D = ("S2", "S3")
SENT = ("S2",)  # S3 reuses version 1's R1-keyed replies (same prompts)
ARMS = PARTITIONS + SENT
FORMAT = "R1-keyed robustness spec 1 (DRAFT)"
EXPECT_SF = {"units": 747, "batches": 75}
EXPECT_CALLS = {"S2": 5789, "S3": 13089}  # subcall_repeat_analysis.RECORDED (single-question sub-calls with gold)


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def check_pinned():
    for rel, want in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != want:
            raise Fail(f"pinned file changed: {rel}")


def partition(ids, seed, k):
    """Unit ids ordered by sha256(id + "\\x1f" + str(seed)), cut into consecutive batches of k (the last one shorter)."""
    order = sorted(ids, key=lambda u: sha(f"{u}\x1f{seed}"))
    return [order[i:i + k] for i in range(0, len(order), k)]


def as_sets(batches):
    return sorted(tuple(sorted(b)) for b in batches)


def source_inputs(S, paths, sra, sa, r, prep):
    """Units, per-unit data and rule-resolved tasks of source S (S2 or S3), as tools/subcall_repeat_analysis.py builds
    them. Returns {"units": {unit: (dataset, question, gold lower, original parsed label or None)}, "labels": {dataset:
    sorted lower-case label list}, "tasks_qb": [...as label_check_analysis.qb_tasks...], "calls": n, "limit": n,
    "questions": set of question texts}."""
    import pyarrow.parquet as pq
    runs = sra.read_runs(sra.SOURCES[S][0])
    tasks = sorted({x["task"] for x in runs})
    if len(runs) != sra.EXPECT_RUNS or len(tasks) != sra.EXPECT_TASKS:
        raise Fail(f"{S}: {len(runs)} runs, {len(tasks)} tasks")
    ids = [int(t.split("_")[1]) for t in tasks]
    rows, labels_ds = {}, {}
    cols = ["id", "dataset", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
            "task", "answer_type", "answer"]
    for rel in sra.SHARDS[S]:
        for x in pq.read_table(paths[rel], columns=cols, filters=[("id", "in", ids)]).to_pylist():
            rows[f"oolong_{x['id']}"] = x
    if sorted(rows) != tasks:
        raise Fail(f"{S}: shards do not hold the source's tasks")
    for rel in sra.SHARDS[S]:
        for ds in sorted({x["dataset"] for x in rows.values()}):
            labels_ds.setdefault(ds, set()).update(r.oracle_label_set(paths[rel], ds))
    labs = {ds: sorted(l.lower() for l in v) for ds, v in labels_ds.items()}
    tables = {t: r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"]) for t in tasks}
    wkey = (lambda x: f"{x['dataset']}\x1f{x['context_window_id']}") if S == "S2" else (lambda x: x["context_window_id"])
    units, per_run, n, limit = {}, {}, 0, 0
    for run in runs:
        t = run["task"]
        T, L, x = tables[t], labs[rows[t]["dataset"]], rows[t]
        cs = sra.traj_calls(run["traj"], sa.cov)
        if cs is None:
            raise Fail(f"{S}: a run without a trajectory")
        pr = {}
        for c in cs:
            h = T.hits(T.prompt_text(c.get("prompt")))
            if len(h) != 1:
                continue
            q = T.questions[h[0]]
            gold = T.gold.get(q)
            if gold is None:
                continue
            n += 1
            reply = c.get("response") if isinstance(c.get("response"), str) else ""
            if reply == sra.LIMIT_TEXT:
                limit += 1
                continue
            lab = sa.parse_label(reply.lower(), L)
            u = prep.unit_id(wkey(x), q)
            if u not in units:
                units[u] = (x["dataset"], q, gold.lower(), lab)
            if q not in pr or (pr[q] is None and lab is not None):
                pr[q] = lab
        per_run[(t, run["seed"])] = pr
    if n != EXPECT_CALLS[S]:
        raise Fail(f"{S}: {n} single-question sub-calls with gold (recorded {EXPECT_CALLS[S]})")
    tasks_qb = []
    for t in tasks:
        x = rows[t]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], labs[x["dataset"]])
        if rule["kind"] in ("excluded", "label_independent"):
            continue
        gl = [(d, u_, q, lb.lower()) for d, u_, q, lb in sra.parse_lines(x["context_window_text_with_labels"], True)]
        g_ans = sra.answer_of(rule, [(u_, lb) for d, u_, q, lb in gl if sra.in_scope(rule, d, u_)])
        if g_ans is None or g_ans != sra.norm_answer(x["answer"]):
            continue
        uid = {q: prep.unit_id(wkey(x), q) for q in tables[t].questions}
        tasks_qb.append((rule["kind"], rule, gl, g_ans, [(f"{t}|{s}", per_run.get((t, s)) or {}) for s in sra.SEEDS],
                         uid))
    return {"units": units, "labels": labs, "tasks_qb": tasks_qb, "calls": n, "limit": limit,
            "questions": {q for T in tables.values() for q in T.questions}}


def source_batches(units, sfp):
    """The ORIGINAL procedure of R1-keyed (sf_prepare.r1_batches: order sha256(R1_SALT, id), batches of K_BATCH), per
    dataset (one label set per batch). Returns [(dataset, [unit ids])] in dataset order."""
    out = []
    for ds in sorted({v[0] for v in units.values()}):
        out += [(ds, b) for b in sfp.r1_batches(sorted(u for u, v in units.items() if v[0] == ds))]
    return out


def requests(sfp, tj, s1, parts, src):
    """Kernel order: P1, P2, P3, S2; within an arm repetition-major, batches in order. Each request: key, model
    "4b", arm, batch, units, rep, seed, prompt."""
    L, U = s1["labels"], s1["units"]
    req = []
    for arm in PARTITIONS:
        for j, s in enumerate(sfp.SEEDS, 1):
            req += [{"model": "4b", "arm": arm, "batch": b, "units": us, "rep": j, "seed": s,
                     "prompt": sfp.r1_prompt(tj, L, [U[u][1] for u in us])} for b, us in enumerate(parts[arm])]
    for S in SENT:
        X = src[S]
        for j, s in enumerate(sfp.SEEDS, 1):
            req += [{"model": "4b", "arm": S, "batch": b, "units": us, "rep": j, "seed": s,
                     "prompt": sfp.r1_prompt(tj, X["labels"][ds], [X["units"][u][1] for u in us])}
                    for b, (ds, us) in enumerate(X["batches"])]
    for x in req:
        x["key"] = f"{x['arm']}|b{x['batch']:03d}|{x['rep']}"
    if len({x["key"] for x in req}) != len(req):
        raise Fail("duplicate request key")
    return req


def spec_bytes(req, sampling):
    return json.dumps({"format": FORMAT, "sampling": sampling, "k_batch": 10, "requests": req},
                      sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def build_all(shards):
    """Everything the kernel spec and the analysis need. Returns a dict: sf (sf_prepare.build_all tuple), s1 (labels,
    units), parts {P: batches}, src {S: source_inputs + batches}, req, spec bytes, tsha, prep, modules."""
    check_pinned()
    sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    try:
        inp, tj, tsha, req_sf, batches_sf, b_sf, prep = sfp.build_all(shards)
    except sfp.Fail as e:
        raise Fail(str(e))
    reg = json.load(open(os.path.join(HERE, "sf_units.json")))
    if sha(b_sf) != reg["spec_sha256"] or tsha != reg["templates_sha256"] or batches_sf != reg["r1_batches"]:
        raise Fail("sub-call formats inputs differ from tools/sf_units.json")
    ids = sorted(inp["units"])
    if len(ids) != EXPECT_SF["units"] or len(batches_sf) != EXPECT_SF["batches"]:
        raise Fail("S1 units or batches differ from the sub-call formats record")
    parts = {P: partition(ids, s, sfp.K_BATCH) for P, s in PARTITION_SEEDS.items()}
    seen = [as_sets(batches_sf)]
    for P, bt in parts.items():
        if sorted(u for b in bt for u in b) != ids or [len(b) for b in bt] != [10] * 74 + [7]:
            raise Fail(f"{P}: not a partition of the 747 units into 74 x 10 + 7")
        if as_sets(bt) in seen:
            raise Fail(f"{P}: equal to an earlier batching")
        seen.append(as_sets(bt))
    paths = sra.load_shards(shards)
    src = {}
    for S in SOURCES_D:
        X = source_inputs(S, paths, sra, sa, r, prep)
        X["batches"] = source_batches(X["units"], sfp)
        src[S] = X
    if src["S3"]["labels"] != {"trec_coarse": inp["labels"]}:
        raise Fail("S3 label set differs from S1")
    if sorted(src["S3"]["units"]) != ids or [us for _, us in src["S3"]["batches"]] != batches_sf:
        raise Fail("S3 units or original batches differ from S1's (S3 could not reuse version 1's replies)")
    if [sfp.r1_prompt(tj, inp["labels"], [src["S3"]["units"][u][1] for u in us]) for us in batches_sf] \
            != [x["prompt"] for x in req_sf if x["arm"] == "R1" and x["rep"] == 1]:
        raise Fail("S3 prompts differ from version 1's R1-keyed prompts")
    s1 = {"labels": inp["labels"], "units": inp["units"]}
    req = requests(sfp, tj, s1, parts, src)
    return {"sf": (inp, tj, tsha, req_sf, batches_sf, b_sf, prep), "s1": s1, "parts": parts, "src": src, "req": req,
            "spec": spec_bytes(req, prep.SAMPLING), "tsha": tsha, "prep": prep, "sfp": sfp, "sra": sra, "sa": sa}


def units_record(B):
    cnt = {}
    for x in B["req"]:
        cnt[x["arm"]] = cnt.get(x["arm"], 0) + 1
    src = B["src"]
    return {"note": ("R1-keyed robustness inputs (DRAFT 2026-11-29); unit ids are sha256 prefixes of (window id, "
                     "question) (S2: (dataset, window id, question)); no text, no labels"),
            "partition_seeds": PARTITION_SEEDS, "order_key": "sha256(unit id + '\\x1f' + str(partition seed))",
            "batches": {**B["parts"], **{S: [us for _, us in src[S]["batches"]] for S in SENT}},
            "s3": "units and batches equal to S1's original R1-keyed batches (tools/sf_units.json); no request sent; "
                  "version 1's R1-keyed replies reused",
            "units": {"S1": len(B["s1"]["units"]), **{S: len(src[S]["units"]) for S in SOURCES_D}},
            "s3_units_also_in_s1": len(set(src["S3"]["units"]) & set(B["s1"]["units"])),
            "seeds": B["sfp"].SEEDS, "k_batch": B["sfp"].K_BATCH, "sampling": B["prep"].SAMPLING,
            "request_counts": cnt, "requests": len(B["req"]), "spec_sha256": sha(B["spec"]),
            "templates_sha256": B["tsha"], "sf_units_sha256": PINNED["tools/sf_units.json"]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", required=True)
    a = ap.parse_args(argv)
    try:
        if os.path.exists(a.spec):
            raise Fail("--spec exists (refusing to overwrite)")
        B = build_all(a.shards)
        rec = units_record(B)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.spec, "wb") as f:
        f.write(B["spec"])
    with open(a.units, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    src = B["src"]
    print(f"S1 units {rec['units']['S1']}; partitions {', '.join(PARTITIONS)}: 75 batches each (74 x 10 + 7), none "
          f"equal to the original batching or to each other")
    for S in SOURCES_D:
        sizes = sorted({len(us) for _, us in src[S]["batches"]})
        print(f"{S}: single-question sub-calls with gold {src[S]['calls']} (enforced-limit replies skipped "
              f"{src[S]['limit']}); units {rec['units'][S]}; datasets {len(src[S]['labels'])}; batches "
              f"{len(src[S]['batches'])} (sizes {sizes[0]}..{sizes[-1]}); rule-resolved tasks {len(src[S]['tasks_qb'])}")
    print(f"S3 units also in S1: {rec['s3_units_also_in_s1']}")
    print(f"requests {rec['requests']}: {json.dumps(rec['request_counts'], sort_keys=True)}")
    print(f"spec sha256 {rec['spec_sha256']} ({len(B['spec'])} bytes); templates sha256 {B['tsha']}; units file "
          f"{a.units} sha256 {sha(open(a.units, 'rb').read())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
