"""Inputs of the label-check pilot (PROPOSED 2026-11-19; Amendment 1 PROPOSED 2026-11-20; family "label-check pilot").

Offline pilot: single-question sub-call prompts of Step A are sent again to the sub-model (no root). This script builds,
from existing local files only (no network, no GPU):
  - the units: the unique context questions (window, question) of S1 (Step A, Qwen3-4B-Instruct-2507, trec_coarse 16K,
    outputs/stepA/results.jsonl, depth-1 rows, first executed copy per task and seed) that occur in >= 1 completed
    single-question sub-call with a gold label (the rule of tools/subcall_repeat_analysis.py, unchanged and pinned);
  - per unit the designated original sample: the FIRST such sub-call in run order (results-file order, then trajectory
    order), its prompt (verbatim, as recorded), its seed (the run's seed; sub-calls were sent with the run's seed) and
    its parsed label (tools/strategy_analysis.parse_label, as recorded; None = unparsable);
  - the 8B gate sample: per unit the first S3 (Qwen3-8B, versions 22-24) such sub-call that is not the enforced-limit
    text, for the 50 units drawn for the 8B gate;
  - the request list of the kernel. Amendment 1 (2026-11-20, before any reply): session 1 = gate4b, A, E (Qwen3-4B);
    session 2 = gate8b, C (Qwen3-8B) and D (the other-family model, key "x"). B is dropped (tools/labelcheck_templates.json
    is kept as registered but no longer read). E prompts come from tools/labelcheck_template_e.json: {proposed} = the
    unit's original label; units whose original reply is unparsable get template_no_proposed.

Outputs:
  --spec  <file>   the kernel's request list WITH DATASET TEXT (prompts). Never commit; git-ignored path
                   kernel_labelcheck/labelcheck_spec.json or a scratch folder. Deterministic bytes (sorted keys).
  --units <file>   committable: unit ids (sha256 prefixes), designated seeds, prompt sha256 prefixes, gate flags,
                   request counts and the spec's sha256. No text, no label names, no gold, no parsed labels.
Prints counts and sha256 only.

Usage (from experiments/rlm-repro/):
  .venv/bin/python -I -B tools/labelcheck_prepare.py --shards '<scratch>/shards19/data/*.parquet' \
      --spec kernel_labelcheck/labelcheck_spec.json --units tools/labelcheck_units.json
Exit codes: 0 done; 2 self-check failed or input error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # reused modules, unchanged
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
SHARD = "data/validation-00003-of-00009.parquet"
EXPECT = {"runs": 160, "tasks": 40, "units": 747, "calls_s1": 10476}  # LOG.md / outputs/subcall_repeat_analysis.txt
SEEDS_NEW = [1001, 1002, 1003, 1004, 1005]  # A and C: k = 5 new seeds, none of them a Step A seed (1-4)
N_GATE = 50
GATE_SALT = {"4b": "label-check gate 4b", "8b": "label-check gate 8b"}
SAMPLING = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "max_tokens": 1024,
            "chat_template_kwargs": {"enable_thinking": False}}  # kernel/run_rlm.py run_one sub_sampling_args
SAMPLING_X = {k: v for k, v in SAMPLING.items() if k != "chat_template_kwargs"}  # D: same sampling, no Qwen switch
SESSION = {"4b": 1, "8b": 2, "x": 2}  # Amendment 1: two Kaggle sessions


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def unit_id(window, question):
    return sha(f"{window}\x1f{question}")[:20]


def gate_pick(ids, model, n=N_GATE):
    """The n unit ids with the smallest sha256(salt + id): fixed before any reply exists."""
    return sorted(ids, key=lambda u: sha(GATE_SALT[model] + "\x1f" + u))[:n]


def fill_template(tpl, item, labels, proposed=None):
    """Fill {labels}, {item} and, when given, {proposed} (each exactly once; {proposed} must be absent otherwise).
    {item} is filled last, so text inside the item is never treated as a slot."""
    if tpl.count("{item}") != 1 or tpl.count("{labels}") != 1:
        raise Fail("template must hold {item} and {labels} exactly once")
    if tpl.count("{proposed}") != (1 if proposed is not None else 0):
        raise Fail("{proposed} must occur exactly once when a proposed label is given, else not at all")
    out = tpl.replace("{labels}", ", ".join(labels))
    if proposed is not None:
        out = out.replace("{proposed}", proposed)
    return out.replace("{item}", item)


def e_prompt(tj, item, labels, original):
    """Check E: verify the original label; an unparsable original (None) gets the variant without {proposed}."""
    if original is None:
        return fill_template(tj["template_no_proposed"], item, labels)
    return fill_template(tj["template"], item, labels, original)


def first_samples(runs, tables, rows, labels, sa, cov, limit_text=None):
    """{unit id: (window, question, gold lower, prompt, seed int, parsed label or None)} for the first single-question
    sub-call with gold per unit in run order; limit-text replies skipped. Also returns the count of such sub-calls."""
    first, n = {}, 0
    for run in runs:
        t = run["task"]
        T, wk = tables[t], rows[t]["context_window_id"]
        tr = cov.traj_lines(run["traj"])
        for it in tr[1:]:
            for cb in it.get("code_blocks") or []:
                for c in (cb.get("result") or {}).get("rlm_calls") or []:
                    p = c.get("prompt")
                    h = T.hits(T.prompt_text(p))
                    if len(h) != 1:
                        continue
                    q = T.questions[h[0]]
                    gold = T.gold.get(q)
                    if gold is None:
                        continue
                    n += 1
                    reply = c.get("response") if isinstance(c.get("response"), str) else ""
                    if limit_text is not None and reply == limit_text:
                        continue
                    if not isinstance(p, str):
                        raise Fail("a single-question prompt is not a string (cannot be re-sent verbatim)")
                    u = unit_id(wk, q)
                    if u not in first:
                        first[u] = (wk, q, gold.lower(), p, int(run["seed"]), sa.parse_label(reply.lower(), labels))
    return first, n


def build(shards, templates_path=None):
    """In-memory inputs (with dataset text and gold). Used by this script and by tools/label_check_analysis.py."""
    import pyarrow.parquet as pq
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    for rel, want in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != want:
            raise Fail(f"pinned file changed: {rel}")
    paths = sra.load_shards(shards)
    out = {"labels": None, "units": {}, "gate8b": {}}
    for S in ("S1", "S3"):
        runs = sra.read_runs(sra.SOURCES[S][0])
        tasks = sorted({x["task"] for x in runs})
        if len(runs) != EXPECT["runs"] or len(tasks) != EXPECT["tasks"]:
            raise Fail(f"{S}: {len(runs)} runs, {len(tasks)} tasks")
        ids = [int(t.split("_")[1]) for t in tasks]
        rows = {f"oolong_{x['id']}": x for x in pq.read_table(
            paths[SHARD], columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels"],
            filters=[("id", "in", ids)]).to_pylist()}
        labels = sorted(l.lower() for l in r.oracle_label_set(paths[SHARD], "trec_coarse"))
        tables = {t: r.OracleTable(rows[t]["context_window_text"], rows[t]["context_window_text_with_labels"])
                  for t in tasks}
        first, n = first_samples(runs, tables, rows, labels, sa, sa.cov, sra.LIMIT_TEXT if S == "S3" else None)
        if S == "S1":
            if n != EXPECT["calls_s1"] or len(first) != EXPECT["units"]:
                raise Fail(f"S1: {n} sub-calls with gold, {len(first)} units (expected {EXPECT['calls_s1']}, "
                           f"{EXPECT['units']})")
            out["labels"], out["units"], out["s1"] = labels, first, (runs, tasks, rows, tables)
        else:
            if labels != out["labels"]:
                raise Fail("S3 label set differs from S1")
            missing = set(gate_pick(sorted(out["units"]), "8b")) - set(first)
            if missing:
                raise Fail(f"S3 has no non-limit sample for {len(missing)} 8B gate units")
            out["gate8b"] = {u: first[u] for u in gate_pick(sorted(out["units"]), "8b")}
    if templates_path:
        out["template_e"] = json.load(open(templates_path))
        out["templates_sha256"] = sha(open(templates_path, "rb").read())
    return out


def requests(inp):
    """The kernel's request list, in kernel order: per model, gate first; within an arm, repetition-major, units in id
    order. Each request: key, session, model ("4b" / "8b" / "x"), arm, unit, rep, seed, prompt."""
    U = inp["units"]
    ids = sorted(U)
    g4 = gate_pick(ids, "4b")
    req = []
    for u in g4:
        req.append({"model": "4b", "arm": "gate4b", "unit": u, "rep": 0, "seed": U[u][4], "prompt": U[u][3]})
    for j, s in enumerate(SEEDS_NEW, 1):
        req += [{"model": "4b", "arm": "A", "unit": u, "rep": j, "seed": s, "prompt": U[u][3]} for u in ids]
    for j, s in enumerate(SEEDS_NEW, 1):
        req += [{"model": "4b", "arm": "E", "unit": u, "rep": j, "seed": s,
                 "prompt": e_prompt(inp["template_e"], U[u][1], inp["labels"], U[u][5])} for u in ids]
    G = inp["gate8b"]
    for u in sorted(G):
        req.append({"model": "8b", "arm": "gate8b", "unit": u, "rep": 0, "seed": G[u][4], "prompt": G[u][3]})
    for j, s in enumerate(SEEDS_NEW, 1):
        req += [{"model": "8b", "arm": "C", "unit": u, "rep": j, "seed": s, "prompt": U[u][3]} for u in ids]
    for j, s in enumerate(SEEDS_NEW, 1):
        req += [{"model": "x", "arm": "D", "unit": u, "rep": j, "seed": s, "prompt": U[u][3]} for u in ids]
    for x in req:
        x["key"] = f"{x['arm']}|{x['unit']}|{x['rep']}"
        x["session"] = SESSION[x["model"]]
    if len({x["key"] for x in req}) != len(req):
        raise Fail("duplicate request key")
    return req


def spec_bytes(req):
    return json.dumps({"format": "label-check spec 2 (Amendment 1)", "sampling": SAMPLING, "sampling_x": SAMPLING_X,
                       "requests": req},
                      sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def units_record(inp, req, spec_sha):
    U = inp["units"]
    ids = sorted(U)
    g4 = set(gate_pick(ids, "4b"))
    cnt = {}
    for x in req:
        k = f"session {x['session']} {x['model']} {x['arm']}"
        cnt[k] = cnt.get(k, 0) + 1
    return {
        "note": ("label-check pilot inputs (PROPOSED 2026-11-19; Amendment 1 2026-11-20); ids are sha256(window id, "
                 "question) prefixes; no text, no labels"),
        "units": [[u, U[u][4], sha(U[u][3])[:16], int(u in g4)] for u in ids],
        "gate8b": [[u, g[4], sha(g[3])[:16]] for u, g in sorted(inp["gate8b"].items())],
        "seeds_new": SEEDS_NEW, "sampling": SAMPLING, "sampling_x": SAMPLING_X,
        "e_units_without_proposed": sum(U[u][5] is None for u in ids),
        "templates_sha256": inp["templates_sha256"], "request_counts": cnt, "requests": len(req),
        "spec_sha256": spec_sha,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--templates", default=os.path.join(HERE, "labelcheck_template_e.json"))
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", required=True)
    a = ap.parse_args(argv)
    try:
        if os.path.exists(a.spec):
            raise Fail("--spec exists (refusing to overwrite)")
        inp = build(a.shards, a.templates)
        req = requests(inp)
        b = spec_bytes(req)
        rec = units_record(inp, req, sha(b))
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.spec, "wb") as f:
        f.write(b)
    with open(a.units, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    seeds = {}
    for u in rec["units"]:
        seeds[u[1]] = seeds.get(u[1], 0) + 1
    wins = {}
    for v in inp["units"].values():
        wins[v[0]] = wins.get(v[0], 0) + 1
    L = inp["labels"]
    all_named = sum(all(re.search(r"(?<![a-z0-9])" + re.escape(l) + r"(?![a-z0-9])", v[3].lower()) for l in L)
                    for v in inp["units"].values())
    print(f"units {len(rec['units'])}; per window {sorted(wins.values(), reverse=True)}; designated seeds "
          f"{dict(sorted(seeds.items()))}; designated unparsable {sum(v[5] is None for v in inp['units'].values())}; "
          f"designated prompts naming all {len(L)} labels {all_named}")
    print(f"requests {rec['requests']}: {json.dumps(rec['request_counts'], sort_keys=True)}")
    print(f"spec sha256 {rec['spec_sha256']} ({len(b)} bytes); units file {a.units} sha256 "
          f"{sha(open(a.units, 'rb').read())}; templates sha256 {rec['templates_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
