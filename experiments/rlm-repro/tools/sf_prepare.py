"""Inputs of "sub-call formats" (DRAFT 2026-11-27; family "sub-call formats"). Offline replay with fixed prompts (no
root): the label-check pilot's 747 S1 units (tools/labelcheck_prepare.py, pinned and unchanged) are labelled again by
Qwen3-4B-Instruct-2507 in three formats:
  R3  multi-class prompt with a short definition per label (kernel_labelcheck/sf_templates.json "r3_template");
      seeds 1001-1005; sampling of the pilot's A (tools/labelcheck_prepare.SAMPLING).
  R2  one symmetric binary prompt per (unit, label) ("r2_template": does this question belong to label c? yes / no);
      scored, not generated: the kernel scores the whole replies "yes" and "no" (K-direct scoring of
      kernel_labelcheck/csc_src.py with two candidates).
  R1  "R1-keyed": batches of K_BATCH = 10 numbered questions per call ("r1_template"), one fixed batching for every
      seed: units ordered by sha256(R1_SALT, unit id), cut into consecutive batches (the last one shorter); seeds
      1001-1005; the pilot's A sampling.
The templates file holds the label names and definitions: it is git-ignored (never committed); its sha256 is recorded.
Slots are filled once each; the question text ({item} / {items}) is filled last, so text inside a question is never
treated as a slot.
Outputs:
  --spec  <file>   the kernel's request list WITH DATASET TEXT and label names. Never commit; git-ignored path
                   kernel_labelcheck/sf_spec.json or a scratch folder. Deterministic bytes (sorted keys).
  --units <file>   committable: unit ids (checked equal to the pilot's record), the R1 batches as unit ids, request
                   counts, the spec's and the templates' sha256. No text, no label names, no gold, no labels.
Prints counts and sha256 only.

Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/sf_prepare.py --shards '../../../rlm-cache/shards19/data/*.parquet' \
      --spec kernel_labelcheck/sf_spec.json --units tools/sf_units.json
Exit codes: 0 done; 2 self-check failed or input error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PINNED = {"labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
          "labelcheck_units.json": "c6c5f29cc6366d89130ba8863ab82021503f504a3e0885c92a59d42ca138fabb",
          "strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e"}
TEMPLATES = os.path.join(HERE, "..", "kernel_labelcheck", "sf_templates.json")
SEEDS = [1001, 1002, 1003, 1004, 1005]  # as the pilot's A, C, D and E
K_BATCH = 10
R1_SALT = "sub-call formats R1 order"
R2_CANDIDATES = ["yes", "no"]
FORMAT = "sub-call formats spec 1 (DRAFT)"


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
    for f, want in PINNED.items():
        if sha(open(os.path.join(HERE, f), "rb").read()) != want:
            raise Fail(f"pinned file changed: {f}")


def fill(tpl, slots, last):
    """slots: {name: (value, expected count)}; last: (name, value), filled after the others (exactly once)."""
    for name, (_, n) in list(slots.items()) + [(last[0], (None, 1))]:
        if tpl.count("{" + name + "}") != n:
            raise Fail(f"template slot {{{name}}} must occur {n} time(s)")
    out = tpl
    for name, (value, _) in slots.items():
        out = out.replace("{" + name + "}", value)
    return out.replace("{" + last[0] + "}", last[1])


def check_templates(tj, labels):
    if sorted(tj.get("definitions", {})) != sorted(labels):
        raise Fail("the templates' definitions do not cover exactly the label set")
    for k in ("r3_template", "r2_template", "r1_template"):
        if not isinstance(tj.get(k), str):
            raise Fail(f"template {k} missing")


def r3_prompt(tj, labels, item):
    defs = "\n".join(f"- {l}: {tj['definitions'][l]}" for l in labels)
    return fill(tj["r3_template"], {"definitions": (defs, 1)}, ("item", item))


def r2_prompt(tj, labels, item, label):
    return fill(tj["r2_template"], {"labels": (", ".join(labels), 1), "label": (label, 1)}, ("item", item))


def r1_prompt(tj, labels, items):
    text = "\n".join(f"{i}. {q}" for i, q in enumerate(items, 1))
    return fill(tj["r1_template"], {"labels": (", ".join(labels), 1), "k": (str(len(items)), 2)}, ("items", text))


def r1_batches(ids, k=K_BATCH):
    """Unit ids ordered by sha256(R1_SALT, id), cut into consecutive batches of k (the last one shorter)."""
    order = sorted(ids, key=lambda u: sha(R1_SALT + "\x1f" + u))
    return [order[i:i + k] for i in range(0, len(order), k)]


def requests(units, labels, tj):
    """units: {unit id: (window, question, ...)}. Kernel order: R2 (units in id order, labels in label order), R3
    (repetition-major, units in id order), R1 (repetition-major, batches in order). Each request: key, model "4b", arm,
    rep, seed (R3, R1), prompt; R2: unit, label_index; R3: unit; R1: batch, units."""
    ids = sorted(units)
    req = [{"model": "4b", "arm": "R2", "unit": u, "rep": 0, "label_index": i,
            "prompt": r2_prompt(tj, labels, units[u][1], lab)} for u in ids for i, lab in enumerate(labels)]
    for j, s in enumerate(SEEDS, 1):
        req += [{"model": "4b", "arm": "R3", "unit": u, "rep": j, "seed": s,
                 "prompt": r3_prompt(tj, labels, units[u][1])} for u in ids]
    batches = r1_batches(ids)
    for j, s in enumerate(SEEDS, 1):
        req += [{"model": "4b", "arm": "R1", "batch": b, "units": us, "rep": j, "seed": s,
                 "prompt": r1_prompt(tj, labels, [units[u][1] for u in us])} for b, us in enumerate(batches)]
    for x in req:
        x["key"] = (f"R2|{x['unit']}|{x['label_index']}" if x["arm"] == "R2" else
                    f"R3|{x['unit']}|{x['rep']}" if x["arm"] == "R3" else f"R1|b{x['batch']:03d}|{x['rep']}")
    if len({x["key"] for x in req}) != len(req):
        raise Fail("duplicate request key")
    return req, batches


def spec_bytes(req, labels, sampling):
    return json.dumps({"format": FORMAT, "labels": list(labels), "sampling": sampling, "r2_candidates": R2_CANDIDATES,
                       "k_batch": K_BATCH, "requests": req},
                      sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def units_record(units, req, batches, spec_sha, templates_sha, pilot, sampling):
    ids = sorted(units)
    if [u[0] for u in pilot["units"]] != ids:
        raise Fail("units differ from the pilot's record (tools/labelcheck_units.json)")
    cnt = {}
    for x in req:
        cnt[x["arm"]] = cnt.get(x["arm"], 0) + 1
    return {"note": ("sub-call formats inputs (DRAFT 2026-11-27); the label-check pilot's units; ids are sha256(window "
                     "id, question) prefixes; no text, no labels"),
            "units": ids, "r1_batches": batches, "k_batch": K_BATCH, "seeds": SEEDS, "sampling": sampling,
            "request_counts": cnt, "requests": len(req), "spec_sha256": spec_sha, "templates_sha256": templates_sha}


def build_all(shards, templates=TEMPLATES):
    """(inputs of tools/labelcheck_prepare.build, templates json, its sha256, requests, batches, spec bytes)."""
    check_pinned()
    prep = load("labelcheck_prepare", os.path.join(HERE, "labelcheck_prepare.py"))
    try:
        inp = prep.build(shards)
    except prep.Fail as e:
        raise Fail(str(e))
    raw = open(templates, "rb").read()
    tj = json.loads(raw)
    check_templates(tj, inp["labels"])
    req, batches = requests(inp["units"], inp["labels"], tj)
    return inp, tj, sha(raw), req, batches, spec_bytes(req, inp["labels"], prep.SAMPLING), prep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--templates", default=TEMPLATES)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", required=True)
    a = ap.parse_args(argv)
    try:
        if os.path.exists(a.spec):
            raise Fail("--spec exists (refusing to overwrite)")
        inp, tj, tsha, req, batches, b, prep = build_all(a.shards, a.templates)
        rec = units_record(inp["units"], req, batches, sha(b), tsha,
                           json.load(open(os.path.join(HERE, "labelcheck_units.json"))), prep.SAMPLING)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.spec, "wb") as f:
        f.write(b)
    with open(a.units, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    sizes = sorted({len(x) for x in batches})
    print(f"units {len(rec['units'])} (equal to the pilot's record); labels {len(inp['labels'])}; R1 batches "
          f"{len(batches)} (sizes {sizes}); requests {rec['requests']}: {json.dumps(rec['request_counts'], sort_keys=True)}")
    print(f"spec sha256 {rec['spec_sha256']} ({len(b)} bytes); templates sha256 {tsha}; units file {a.units} sha256 "
          f"{sha(open(a.units, 'rb').read())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
