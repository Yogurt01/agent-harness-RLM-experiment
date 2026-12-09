"""Diagnosis S (registered 2026-12-10; docs/gap1-go-stop-rules.md, "Diagnosis S: systematic label errors"): inputs of
the kernel. A DIAGNOSIS, NOT A METHOD: the units are chosen with gold labels. Offline, no model call, no network.

Units (unit = (window, question) of the full-coverage replay; tools/fc_prepare.build_all):
  systematic  units whose label, read with parser 2 (tools/parser2.py), differs from gold ("unknown" counts as wrong) in
              >= 15 of the 20 stored sets (REPLY_ORDER W0-W3 x seeds 1001-1005); S1 (16K) and K131 (131K) separately;
              expected 87 and 742 (results/label-error-structure.md, E3);
  control     random.Random(CONTROL_SEED).sample(sorted units right in 20 of 20 sets, n systematic), per set (S1 / K131);
              pools of 485 and 3,111.
Batches: the 1,658 units (both groups and both sets MIXED) in sorted id order, shuffled with
random.Random(SHUFFLE_SEED), cut into consecutive batches of k = 10 (166 batches, the last of 8). Every arm uses these
batches.
Arms (sending order a, d, b, c; one Kaggle session: the 4B server, then the 8B server), seeds 1001-1005, the replay's
sampling, label list and R1-keyed template (tools/fc_prepare kernel input, sha256 checked):
  a  Qwen3-4B-Instruct-2507, R1-keyed
  d  Qwen3-4B-Instruct-2507, R1-keyed with definitions
  b  Qwen3-8B, R1-keyed
  c  Qwen3-8B, R1-keyed with definitions
R1-keyed with definitions = the R1-keyed template with the block "Category definitions:\\n{definitions}" inserted after
the label sentence; {definitions} = one line "- <label>: <sentence>" per label in label order, from the git-ignored
kernel_labelcheck/sd_definitions.json (sha256 pinned in DEFS_SHA).
Outputs: --kinput (compact kernel input: texts, labels, templates, definitions, batches, arms, seeds, sampling; dataset
text and label names; git-ignored), --spec (the full request list; git-ignored; its sha256 is registered) and --units
(tools/sd_units.json: unit ids per group, counts and sha256; no text, no labels, no gold).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/sd_prepare.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --kinput kernel_labelcheck/sd_kinput.json --spec kernel_labelcheck/sd_spec.json --units tools/sd_units.json
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
CONTROL_SEED = 20261210
SHUFFLE_SEED = 20261211
K_BATCH = 10
SEEDS = (1001, 1002, 1003, 1004, 1005)
SYS_MIN = 15
NSETS = 20
ARMS = {"a": ("4b", "r1"), "d": ("4b", "r1def"), "b": ("8b", "r1"), "c": ("8b", "r1def")}
ARMS_ORDER = ["a", "d", "b", "c"]
EXPECT = {"S1": {"systematic": 87, "pool": 485}, "K131": {"systematic": 742, "pool": 3111}}
REF_ERR_P2 = {"S1": "19.18", "K131": "21.42"}  # E3 / E2 unit-level error shares, parser 2
DEFS_PATH = os.path.join(ROOT, "kernel_labelcheck", "sd_definitions.json")
DEFS_SHA = "965b4e404503555950bb36dfb974f120db5adc660ad39d0644cabb400f3fc7ee"
FC_KINPUT = os.path.join(ROOT, "kernel_labelcheck", "fc_kinput.json")
DEF_ANCHOR = ".\n\n{items}"
DEF_BLOCK = ".\n\nCategory definitions:\n{definitions}\n\n{items}"
FORMAT = "sd-1"


class Fail(Exception):
    pass


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


# ---------------------------------------------------------------- pure functions (tests: tools/test_sd.py)
def def_template(r1_template):
    """The R1-keyed template with the definitions block (the anchor must occur exactly once)."""
    if r1_template.count(DEF_ANCHOR) != 1 or "{definitions}" in r1_template:
        raise Fail("definitions anchor")
    return r1_template.replace(DEF_ANCHOR, DEF_BLOCK, 1)


def defs_block(defs, labels):
    if sorted(defs) != sorted(labels):
        raise Fail("the definitions do not cover exactly the label set")
    return "\n".join(f"- {l}: {defs[l]}" for l in labels)


def r1def_prompt(tj, labels, defs_text, items):
    text = "\n".join(f"{i}. {q}" for i, q in enumerate(items, 1))
    return fill(tj["r1def_template"], {"labels": (", ".join(labels), 1), "k": (str(len(items)), 2),
                                       "definitions": (defs_text, 1)}, ("items", text))


def fill(tpl, slots, last):  # same as tools/sf_prepare.fill (the kernel uses sf_prepare's copy)
    for name, (_, n) in list(slots.items()) + [(last[0], (None, 1))]:
        if tpl.count("{" + name + "}") != n:
            raise Fail(f"template slot {{{name}}} must occur {n} time(s)")
    out = tpl
    for name, (value, _) in slots.items():
        out = out.replace("{" + name + "}", value)
    return out.replace("{" + last[0] + "}", last[1])


def wrong_counts(sets, gold):
    """sets: [{unit: label code or None}]; gold {unit: code} -> {unit: number of sets with label != gold}."""
    return {u: sum(s[u] != g for s in sets) for u, g in gold.items()}


def select(w, n_sets=NSETS, k=SYS_MIN, seed=CONTROL_SEED):
    """(systematic sorted, pool sorted, control sorted): w {unit: wrong count}."""
    sys_ = sorted(u for u, x in w.items() if x >= k)
    pool = sorted(u for u, x in w.items() if x == 0)
    if len(pool) < len(sys_):
        raise Fail("control pool smaller than the systematic set")
    return sys_, pool, sorted(random.Random(seed).sample(pool, len(sys_)))


def batches(units, k=K_BATCH, seed=SHUFFLE_SEED):
    order = sorted(units)
    random.Random(seed).shuffle(order)
    return [order[i:i + k] for i in range(0, len(order), k)]


def requests(kin, r1_prompt):
    """The request list from the compact kernel input (the kernel's build_spec does the same)."""
    tj = {"r1_template": kin["template"], "r1def_template": kin["template_def"]}
    req = []
    for arm in kin["arms_order"]:
        model, tpl = kin["arms"][arm]
        for j, s in enumerate(kin["seeds"], 1):
            for b, idx in enumerate(kin["batches"]):
                items = [kin["texts"][i] for i in idx]
                p = (r1_prompt(tj, kin["labels"], items) if tpl == "r1"
                     else r1def_prompt(tj, kin["labels"], kin["definitions"], items))
                req.append({"model": model, "arm": arm, "batch": b, "units": [kin["units"][i] for i in idx], "rep": j,
                            "seed": s, "prompt": p, "key": f"{arm}|b{b:03d}|{j}"})
    return {"format": kin["format"], "sampling": kin["sampling"], "k_batch": kin["k_batch"], "requests": req}


def spec_bytes(spec):
    return json.dumps(spec, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


# ---------------------------------------------------------------- real data
def parser2_sets(shards):
    """({S: [20 sets {unit: code or None}]}, {S: gold {unit: code}}, {S: {unit: question}}, labels)."""
    p2k = load("parser2_k131", os.path.join(HERE, "parser2_k131.py"))
    p2k.block_network()
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    p2 = load("parser2", os.path.join(HERE, "parser2.py"))
    sfa, st, classify = p2.rule_modules()
    try:
        hb.check_pinned()
        B, L, Kset, rows = hb.k131(shards)
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    sra = B["sra"]
    order = [(f"W{w}", s) for w, s in ads.REPLY_ORDER]
    replies = open(os.path.join(ROOT, hb.REPLIES)).read().splitlines(True)
    import pyarrow.parquet as pq
    plans16 = [json.loads(l) for l in open(os.path.join(ROOT, an.S1_PLANS))]
    tasks16 = sorted({str(x["task_id"]) for x in plans16})
    shard = sra.load_shards(shards)[load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD]
    rows16 = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text_with_labels"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks16])]).to_pylist()}
    sets, gold, texts = {}, {}, {}
    for S, R in (("S1", rows16), ("K131", rows)):
        X = B["sets"][S]
        winlab = {}
        for x in R.values():
            winlab.setdefault(x["context_window_id"], x["context_window_text_with_labels"])
        g = {}
        for w, us in X["lines"].items():
            gl = [L.index(lb.lower()) for d, u, q, lb in sra.parse_lines(winlab[w], True)]
            if len(gl) != len(us):
                raise Fail("gold lines and units differ in number")
            for u, c in zip(us, gl):
                if g.setdefault(u, c) != c:
                    raise Fail("a unit with two gold labels")
        req = {x["key"]: x for x in B["req"] if x["arm"].startswith(S + "_")}
        pat = re.compile(r'^\{"key": "' + S + r'_W[0-3]\|b\d{3}\|[1-5]"')
        lines = [l for l in replies if pat.match(l)]
        if {json.loads(l)["key"] for l in lines} != set(req) or len(lines) != len(req):
            raise Fail(f"{S} rows do not match the request list")
        new = p2k.reread(lines, req, lambda x: len(x["units"]), lambda r, n: p2.parse2(r, n, L, sfa, st, classify))
        code = lambda lab: {u: (None if lab[u] is None else L.index(lab[u].lower())) for u in X["units"]}
        sets[S] = [code(new[k]) for k in order]
        if any(set(s) != set(X["units"]) for s in sets[S]) or len(sets[S]) != NSETS:
            raise Fail("parser 2 sets")
        gold[S] = g
        texts[S] = {u: v[1] for u, v in X["units"].items()}
        err = sum(s[u] != g[u] for s in sets[S] for u in g) / (NSETS * len(g))
        if f"{100 * err:.2f}" != REF_ERR_P2[S]:
            raise Fail(f"{S} parser-2 unit error share differs from E3")
    if p2k.CALLS["n"]:
        raise Fail("a network call was attempted")
    return sets, gold, texts, list(L), B


def build_inputs(shards):
    sets, gold, texts, L, B = parser2_sets(shards)
    groups = {}
    for S in ("S1", "K131"):
        sys_, pool, ctrl = select(wrong_counts(sets[S], gold[S]))
        if (len(sys_), len(pool)) != (EXPECT[S]["systematic"], EXPECT[S]["pool"]):
            raise Fail(f"{S}: {len(sys_)} systematic / {len(pool)} pool units differ from E3")
        groups[S] = {"systematic": sys_, "control": ctrl}
    allu = [u for S in groups for g in groups[S].values() for u in g]
    if len(set(allu)) != len(allu):
        raise Fail("a unit in two groups")
    raw = open(FC_KINPUT, "rb").read()
    fc_rec = json.load(open(os.path.join(HERE, "fc_units.json")))
    if sha(raw) != fc_rec["kinput_sha256"]:
        raise Fail("fc_kinput.json differs from the registered replay input")
    fc = json.loads(raw)
    if [l.lower() for l in fc["labels"]] != L:
        raise Fail("the replay label list differs")
    fctext = dict(zip(fc["units"], fc["texts"]))
    text = {u: t for S in texts for u, t in texts[S].items()}
    if any(fctext[u] != text[u] for u in allu):
        raise Fail("unit text differs from the replay input")
    dj = open(DEFS_PATH, "rb").read()
    if sha(dj) != DEFS_SHA:
        raise Fail("sd_definitions.json differs from the pinned sha256")
    defs = json.loads(dj)["definitions"]
    bs = batches(allu)
    units = sorted(allu)
    pos = {u: i for i, u in enumerate(units)}
    kin = {"format": FORMAT, "sampling": fc["sampling"], "k_batch": K_BATCH, "seeds": list(SEEDS), "labels": fc["labels"],
           "template": fc["template"], "template_def": def_template(fc["template"]),
           "definitions": defs_block(defs, fc["labels"]), "units": units, "texts": [text[u] for u in units],
           "batches": [[pos[u] for u in b] for b in bs], "arms_order": ARMS_ORDER,
           "arms": {a: list(v) for a, v in ARMS.items()}}
    sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
    spec = requests(kin, sfp.r1_prompt)
    return kin, spec, groups, bs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--kinput", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", required=True)
    a = ap.parse_args(argv)
    for p in (a.kinput, a.spec):
        if os.path.exists(p):
            print(f"FAIL: {p} exists (refusing to overwrite)", file=sys.stderr)
            return 2
    try:
        kin, spec, groups, bs = build_inputs(a.shards)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    kb = json.dumps(kin, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
    sb = spec_bytes(spec)
    open(a.kinput, "wb").write(kb)
    open(a.spec, "wb").write(sb)
    rec = {"note": "Diagnosis S inputs (2026-12-10); unit ids are sha256 prefixes of (window id, question); no text, no "
                   "labels, no gold. A diagnosis: units chosen with gold labels.",
           "control_seed": CONTROL_SEED, "shuffle_seed": SHUFFLE_SEED, "k_batch": K_BATCH, "seeds": list(SEEDS),
           "arms": {a_: list(v) for a_, v in ARMS.items()}, "arms_order": ARMS_ORDER,
           "groups": {S: {g: v for g, v in d.items()} for S, d in groups.items()},
           "counts": {S: {g: len(v) for g, v in d.items()} for S, d in groups.items()},
           "batches": len(bs), "requests": len(spec["requests"]),
           "request_counts": {x: sum(r["arm"] == x for r in spec["requests"]) for x in ARMS_ORDER},
           "definitions_sha256": DEFS_SHA, "kinput_sha256": sha(kb), "spec_sha256": sha(sb)}
    with open(a.units, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"units S1 {rec['counts']['S1']}, K131 {rec['counts']['K131']}; batches {len(bs)}; requests {len(spec['requests'])} "
          f"{rec['request_counts']}; kinput {len(kb)} bytes sha256 {sha(kb)}; spec sha256 {sha(sb)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
