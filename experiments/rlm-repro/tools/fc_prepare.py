"""Inputs of "Full-coverage replay for answer-driven sub-calls (data collection)" (2026-11-30; docs/gap1-go-stop-rules.md).
Offline replay with fixed prompts (no root), Qwen3-4B-Instruct-2507, the R1-keyed format UNCHANGED: template
"r1_template" of kernel_labelcheck/sf_templates.json (sha256 as tools/sf_units.json), tools/sf_prepare.r1_prompt,
tools/sf_analysis.parse_r1 (used by tools/fc_gate.py), K_BATCH = 10, seeds 1001-1005, the pilot's A sampling (all pinned).

Units: EVERY distinct (window, question) of the context windows of two sets, from the labelled context lines
(tools/subcall_repeat_analysis.parse_lines); unit id = tools/labelcheck_prepare.unit_id(window id, question):
  S1    the 2 trec_coarse windows at 16K of Step A's 40 tasks (tools/labelcheck_prepare.build): 776 units, 776 lines;
  K131  the 2 trec_coarse windows at 131,072 tokens of the 40 H-131K tasks (the tasks of tools/vt_prepare.SETS):
        5,075 units, 6,364 lines (a question can occur on several lines; each line maps to its unit).
Batchings per set (as tools/vt_prepare.batchings): W0 the original R1-keyed procedure (tools/sf_prepare.r1_batches),
W1-W3 the robustness procedure (tools/rk_prepare.partition, seeds 1-3); batches of 10, the last one shorter.
Requests: arms S1_W0..S1_W3 then K131_W0..K131_W3; within an arm repetition-major (seeds in order), batches in order.
Self-checks (stop on failure; nothing written): pinned files; the templates' sha256 as R1-keyed; the label set of every
window's shard equals S1's; every unit once in each batching of its set and the four batchings different; every line of
the 4 windows maps to a unit of the list; the earlier units (S1's 747 of tools/sf_units.json, the 4,944 of
tools/vt_units.json) are among the units with the same question text (S1: as tools/sf_prepare's inputs; K131: as the
git-ignored kernel_labelcheck/vt_kinput.json, checked by its registered sha256).

Outputs:
  --spec   <file>  the registered request list WITH DATASET TEXT and label names (never commit; git-ignored
                   kernel_labelcheck/fc_spec.json). Its sha256 is the registered request-list sha256.
  --kinput <file>  the compact kernel input (every unit's question once, the label list, the template, the 8 arms'
                   batches as unit indices, seeds, sampling); git-ignored kernel_labelcheck/fc_kinput.json.
  --units  <file>  committable: per set the window ids, the unit ids, the line -> unit map (unit ids in line order per
                   window), the batchings as unit ids, counts, and the sha256 of the spec, the kernel input, the templates
                   and the records reused. No text, no label names, no gold.
Prints counts and sha256 only.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/fc_prepare.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --spec kernel_labelcheck/fc_spec.json --kinput kernel_labelcheck/fc_kinput.json --units tools/fc_units.json
Exit codes: 0 done; 2 self-check failed or input error (nothing written).
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PINNED = {  # reused files, unchanged
    "tools/sf_prepare.py": "2eb0ee1812b62abfb2b1bd18b4452aa2310e0cd4abc4a4980101278c34ddd0c3",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/sf_units.json": "870ed28240964c2b671b45e4098c9b27fa8c3ccfb4c9def79feab2048041923e",
    "tools/labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
    "tools/rk_prepare.py": "348071680eac17f39082184d4691c63dec31fa331669588140658566203f9108",
    "tools/vt_prepare.py": "8c64bdafd68c6c672e942386d226e9b4405740a884b1e2be2c1396b16a7bea58",
    "tools/vt_units.json": "d0ddc9c8cd1f7a862674015270f71d2caecee465dbc5ad2241ffb8d98262437f",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
TEMPLATES_SHA = "e118faccc24acfbd3a7021bd21253cb65401a588f25c1d38c2a3a1817ff1ef0f"  # R1-keyed (tools/sf_units.json)
VT_KINPUT = ("kernel_labelcheck/vt_kinput.json", "c6bbc30a124efa996cd1f5e206698ffeb8a8835b9dedc26e86db3b40991ca358")
SETS = ("S1", "K131")
WAYS = ("W0", "W1", "W2", "W3")
ARMS = tuple(f"{S}_{W}" for S in SETS for W in WAYS)
FORMAT = "full-coverage replay spec 1"
EXPECT = {"units": {"S1": 776, "K131": 5075}, "lines": {"S1": 776, "K131": 6364}, "windows": {"S1": 2, "K131": 2},
          "batches": {"S1": 78, "K131": 508}}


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


# ---------------------------------------------------------------- pure functions (tests: tools/test_fc.py)
def window_units(windows, parse_lines, unit_id):
    """windows: {window id: labelled context text}. Returns (units {id: (window, question)}, lines {window id: [unit
    ids in line order]}). Every line maps to the unit of its (window, question)."""
    units, lines = {}, {}
    for w in sorted(windows):
        ids = []
        for d, u, q, lab in parse_lines(windows[w], True):
            uid = unit_id(w, q)
            if uid in units and units[uid] != (w, q):
                raise Fail("unit id collision")
            units[uid] = (w, q)
            ids.append(uid)
        lines[w] = ids
    return units, lines


def check_lines(units, lines):
    """Every line maps to a unit of the list; every unit occurs on a line."""
    on_lines = {u for ids in lines.values() for u in ids}
    if any(u not in units for u in on_lines):
        raise Fail("a line maps to no unit")
    if set(units) != on_lines:
        raise Fail("a unit on no line")


def requests(sfp, tj, labels, sets):
    """sets: {S: {"units": {id: (window, question)}, "ways": {W: batches}}}. Kernel order: ARMS."""
    req = []
    for S in SETS:
        X = sets[S]
        for W in WAYS:
            arm = f"{S}_{W}"
            for j, s in enumerate(sfp.SEEDS, 1):
                req += [{"model": "4b", "arm": arm, "batch": b, "units": us, "rep": j, "seed": s,
                         "prompt": sfp.r1_prompt(tj, labels, [X["units"][u][1] for u in us])}
                        for b, us in enumerate(X["ways"][W])]
    for x in req:
        x["key"] = f"{x['arm']}|b{x['batch']:03d}|{x['rep']}"
    if len({x["key"] for x in req}) != len(req):
        raise Fail("duplicate request key")
    return req


def spec_bytes(req, sampling, k_batch=10):
    return serialise({"format": FORMAT, "sampling": sampling, "k_batch": k_batch, "requests": req})


def kernel_input(tj, labels, sets, sfp, sampling):
    """Every unit's question once (unit order: S1's sorted ids, then K131's), the arms' batches as unit indices."""
    ids = [u for S in SETS for u in sorted(sets[S]["units"])]
    if len(set(ids)) != len(ids):
        raise Fail("a unit in both sets")
    pos = {u: i for i, u in enumerate(ids)}
    text = {u: v[1] for S in SETS for u, v in sets[S]["units"].items()}
    return {"format": FORMAT, "sampling": sampling, "k_batch": sfp.K_BATCH, "seeds": list(sfp.SEEDS),
            "labels": list(labels), "template": tj["r1_template"], "units": ids, "texts": [text[u] for u in ids],
            "arms_order": list(ARMS),
            "arms": {f"{S}_{W}": [[pos[u] for u in b] for b in sets[S]["ways"][W]] for S in SETS for W in WAYS}}


# ---------------------------------------------------------------- inputs
def build_all(shards, sf=None):
    check_pinned()
    sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"))
    rkp = load("rk_prepare", os.path.join(HERE, "rk_prepare.py"))
    vtp = load("vt_prepare", os.path.join(HERE, "vt_prepare.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    r = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
    import pyarrow.parquet as pq
    if sf is None:
        try:
            sf = sfp.build_all(shards)
        except sfp.Fail as e:
            raise Fail(str(e))
    inp, tj, tsha, req_sf, batches_sf, b_sf, prep = sf
    if tsha != TEMPLATES_SHA:
        raise Fail("templates sha256 differs from R1-keyed's")
    L = inp["labels"]
    runs1, tasks1, rows1, tables1 = inp["s1"]
    win = {"S1": {rows1[t]["context_window_id"]: rows1[t]["context_window_text_with_labels"] for t in tasks1}}
    tasks_k = sorted({x["task"] for files, cut in vtp.SETS.values() for x in vtp.read_d1(files, cut)})
    rows_k, where = {}, {}
    for p in sorted(glob.glob(shards)):
        for x in pq.read_table(p, columns=["id", "dataset", "context_window_id", "context_window_text_with_labels"],
                               filters=[("id", "in", [int(t.split("_")[1]) for t in tasks_k])]).to_pylist():
            rows_k[f"oolong_{x['id']}"] = x
            where[f"oolong_{x['id']}"] = p
    if sorted(rows_k) != tasks_k or {x["dataset"] for x in rows_k.values()} != {"trec_coarse"}:
        raise Fail("131K tasks not found in the shards or not trec_coarse")
    for p in sorted(set(where.values())):
        if sorted(l.lower() for l in r.oracle_label_set(p, "trec_coarse")) != list(L):
            raise Fail("the label set differs from S1's")
    win["K131"] = {x["context_window_id"]: x["context_window_text_with_labels"] for x in rows_k.values()}
    sets = {}
    for S in SETS:
        if len(win[S]) != EXPECT["windows"][S]:
            raise Fail(f"{S}: {len(win[S])} windows")
        units, lines = window_units(win[S], sra.parse_lines, prep.unit_id)
        check_lines(units, lines)
        n_lines = sum(len(v) for v in lines.values())
        if len(units) != EXPECT["units"][S] or n_lines != EXPECT["lines"][S]:
            raise Fail(f"{S}: {len(units)} units, {n_lines} lines")
        ids = sorted(units)
        try:
            ways = vtp.batchings(ids, sfp, rkp)
        except vtp.Fail as e:
            raise Fail(f"{S}: {e}")
        if any(len(ways[W]) != EXPECT["batches"][S] for W in WAYS):
            raise Fail(f"{S}: batch counts")
        sets[S] = {"units": units, "lines": lines, "ways": ways}
    # the earlier units are among the units, with the same question text
    U1 = inp["units"]
    if any(u not in sets["S1"]["units"] or sets["S1"]["units"][u][1] != U1[u][1] for u in U1):
        raise Fail("S1's 747 earlier units are not all among the units with the same text")
    kin_path, kin_sha = VT_KINPUT
    raw = open(os.path.join(ROOT, kin_path), "rb").read()
    if sha(raw) != kin_sha:
        raise Fail("vt kernel input sha256 differs from the registered one")
    vk = json.loads(raw)
    if sorted(vk["units"]) != json.load(open(os.path.join(HERE, "vt_units.json")))["units"] or any(
            u not in sets["K131"]["units"] or sets["K131"]["units"][u][1] != t for u, t in zip(vk["units"], vk["texts"])):
        raise Fail("the 4,944 earlier 131K units are not all among the units with the same text")
    req = requests(sfp, tj, L, sets)
    kin = kernel_input(tj, L, sets, sfp, prep.SAMPLING)
    return {"sf": sf, "labels": L, "sets": sets, "req": req, "spec": spec_bytes(req, prep.SAMPLING, sfp.K_BATCH),
            "kinput": serialise(kin), "tsha": tsha, "earlier": {"S1": len(U1), "K131": len(vk["units"])},
            "questions": {v[1] for S in SETS for v in sets[S]["units"].values()}, "sfp": sfp, "prep": prep, "sra": sra}


def units_record(B):
    cnt = {}
    for x in B["req"]:
        cnt[x["arm"]] = cnt.get(x["arm"], 0) + 1
    sets = {}
    for S in SETS:
        X = B["sets"][S]
        sets[S] = {"windows": sorted(X["lines"]), "units": sorted(X["units"]), "n_units": len(X["units"]),
                   "lines": {str(w): X["lines"][w] for w in sorted(X["lines"])},
                   "n_lines": sum(len(v) for v in X["lines"].values()), "batches": X["ways"],
                   "n_batches": {W: len(X["ways"][W]) for W in WAYS}, "earlier_units_included": B["earlier"][S]}
    return {"note": ("Full-coverage replay inputs (2026-11-30); unit ids are sha256 prefixes of (window id, question); "
                     "no text, no labels"), "sets": sets,
            "order_keys": {"W0": "sha256(R1_SALT + '\\x1f' + unit id) (tools/sf_prepare.r1_batches)",
                           "W1-W3": "sha256(unit id + '\\x1f' + str(seed)), seeds 1, 2, 3 (tools/rk_prepare.partition)"},
            "seeds": B["sfp"].SEEDS, "k_batch": B["sfp"].K_BATCH, "sampling": B["prep"].SAMPLING,
            "request_counts": cnt, "requests": len(B["req"]), "spec_sha256": sha(B["spec"]),
            "kinput_sha256": sha(B["kinput"]), "templates_sha256": B["tsha"],
            "reused_records_sha256": {k: PINNED[k] for k in ("tools/sf_units.json", "tools/vt_units.json")}}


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
    for S in SETS:
        X = rec["sets"][S]
        print(f"{S}: windows {len(X['windows'])}; lines {X['n_lines']}, every line mapped to a unit; units {X['n_units']} "
              f"(earlier units included {X['earlier_units_included']}); batches per way {json.dumps(X['n_batches'])}")
    print(f"requests {rec['requests']}: {json.dumps(rec['request_counts'], sort_keys=True)}")
    print(f"spec (request list) sha256 {rec['spec_sha256']} ({len(B['spec'])} bytes); kernel input sha256 "
          f"{rec['kinput_sha256']} ({len(B['kinput'])} bytes); templates sha256 {B['tsha']}; units file sha256 "
          f"{sha(open(a.units, 'rb').read())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
