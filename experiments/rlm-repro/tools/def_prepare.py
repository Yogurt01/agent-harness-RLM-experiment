"""Inputs of "Label definitions in the 4B prompt (DEF)" (registered 2026-12-10; docs/gap1-go-stop-rules.md). No model call.
The full-coverage replay's kernel input (kernel_labelcheck/fc_kinput.json, sha256 as tools/fc_units.json) with the same
units, texts, labels, R1-keyed template, 8 arms' batchings (S1_W0..W3, K131_W0..W3), seeds 1001-1005 and sampling, plus
  template_def  tools/sd_prepare.def_template of the replay's template (the definitions block of diagnosis S);
  definitions   tools/sd_prepare.defs_block of kernel_labelcheck/sd_definitions.json (sha256 965b4e40..., unchanged).
The request list = the replay's 11,720 requests in the same order and keys, with r1def_prompt in place of r1_prompt.
Writes the git-ignored kernel input and request list (dataset text, label names) and the committed record
tools/def_units.json (sha256 and counts only).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/def_prepare.py --kinput kernel_labelcheck/def_kinput.json \\
      --spec kernel_labelcheck/def_spec.json --units tools/def_units.json
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FORMAT = "def-1"
FC_KINPUT = os.path.join(ROOT, "kernel_labelcheck", "fc_kinput.json")
DEFS_PATH = os.path.join(ROOT, "kernel_labelcheck", "sd_definitions.json")
DEFS_SHA = "965b4e404503555950bb36dfb974f120db5adc660ad39d0644cabb400f3fc7ee"
SD_PREPARE_SHA = "390c2ff6c1382bc2fd8a0f1960513985393fa37fcdb2fd1720440b1591183d67"
SF_PREPARE_SHA = "2eb0ee1812b62abfb2b1bd18b4452aa2310e0cd4abc4a4980101278c34ddd0c3"
EXPECT = {"requests": 11720, "K131": 10160, "S1": 1560}


class Fail(Exception):
    pass


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load(name, path, pin=None):
    if pin is not None and sha(open(path, "rb").read()) != pin:
        raise Fail(f"{os.path.basename(path)} sha256 differs from the pinned value")
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def requests(kin, r1def_prompt):
    """The request list (the kernel's build_spec does the same): the replay's order and keys, DEF prompts."""
    tj = {"r1def_template": kin["template_def"]}
    req = []
    for W in kin["arms_order"]:
        for j, s in enumerate(kin["seeds"], 1):
            for b, idx in enumerate(kin["arms"][W]):
                req.append({"model": "4b", "arm": W, "batch": b, "units": [kin["units"][i] for i in idx], "rep": j,
                            "seed": s, "prompt": r1def_prompt(tj, kin["labels"], kin["definitions"],
                                                              [kin["texts"][i] for i in idx])})
    for x in req:
        x["key"] = f"{x['arm']}|b{x['batch']:03d}|{x['rep']}"
    return {"format": kin["format"], "sampling": kin["sampling"], "k_batch": kin["k_batch"], "requests": req}


def replay_requests(c, r1_prompt):
    """The replay's request list (kernel_labelcheck/fc_src.py build_spec), to check order, keys, units and seeds."""
    tj = {"r1_template": c["template"]}
    req = []
    for W in c["arms_order"]:
        for j, s in enumerate(c["seeds"], 1):
            for b, idx in enumerate(c["arms"][W]):
                req.append({"model": "4b", "arm": W, "batch": b, "units": [c["units"][i] for i in idx], "rep": j,
                            "seed": s, "prompt": r1_prompt(tj, c["labels"], [c["texts"][i] for i in idx])})
    for x in req:
        x["key"] = f"{x['arm']}|b{x['batch']:03d}|{x['rep']}"
    return {"format": c["format"], "sampling": c["sampling"], "k_batch": c["k_batch"], "requests": req}


def spec_bytes(spec):
    return json.dumps(spec, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def kin_bytes(kin):
    return json.dumps(kin, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def build_inputs():
    sdp = load("sd_prepare", os.path.join(HERE, "sd_prepare.py"), SD_PREPARE_SHA)
    load("sf_prepare", os.path.join(HERE, "sf_prepare.py"), SF_PREPARE_SHA)
    raw = open(FC_KINPUT, "rb").read()
    fc_rec = json.load(open(os.path.join(HERE, "fc_units.json")))
    if sha(raw) != fc_rec["kinput_sha256"]:
        raise Fail("fc_kinput.json differs from the registered replay input")
    fc = json.loads(raw)
    dj = open(DEFS_PATH, "rb").read()
    if sha(dj) != DEFS_SHA:
        raise Fail("sd_definitions.json differs from the pinned sha256")
    defs = json.loads(dj)["definitions"]
    kin = {**fc, "format": FORMAT, "template_def": sdp.def_template(fc["template"]),
           "definitions": sdp.defs_block(defs, fc["labels"])}
    spec = requests(kin, sdp.r1def_prompt)
    n = {"requests": len(spec["requests"]), "K131": sum(x["arm"].startswith("K131_") for x in spec["requests"]),
         "S1": sum(x["arm"].startswith("S1_") for x in spec["requests"])}
    if n != EXPECT:
        raise Fail(f"request counts {n} differ from {EXPECT}")
    # same order, keys, units and seeds as the replay's request list (sha256 recorded in fc_units.json)
    sfp = load("sf_prepare", os.path.join(HERE, "sf_prepare.py"), SF_PREPARE_SHA)
    fspec = replay_requests(fc, sfp.r1_prompt)
    if sha(spec_bytes(fspec)) != fc_rec["spec_sha256"]:
        raise Fail("the replay's request list cannot be rebuilt with its registered sha256")
    strip = lambda r: [(x["key"], x["arm"], x["batch"], x["rep"], x["seed"], tuple(x["units"])) for x in r["requests"]]
    if strip(fspec) != strip(spec):
        raise Fail("order, keys, units or seeds differ from the replay")
    return kin, spec, fc_rec, n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kinput", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", required=True)
    a = ap.parse_args(argv)
    for p in (a.kinput, a.spec):
        if os.path.exists(p):
            print(f"FAIL: {p} exists (refusing to overwrite)", file=sys.stderr)
            return 2
    try:
        kin, spec, fc_rec, n = build_inputs()
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    kb, sb = kin_bytes(kin), spec_bytes(spec)
    open(a.kinput, "wb").write(kb)
    open(a.spec, "wb").write(sb)
    rec = {"note": "DEF inputs (2026-12-10): the full-coverage replay's requests with the definitions template of diagnosis "
                   "S; sha256 and counts only (no text, no labels, no gold).",
           "format": FORMAT, "kinput_sha256": sha(kb), "spec_sha256": sha(sb), "request_counts": n,
           "fc_kinput_sha256": fc_rec["kinput_sha256"], "fc_spec_sha256": fc_rec["spec_sha256"],
           "definitions_sha256": DEFS_SHA, "sd_prepare_sha256": SD_PREPARE_SHA, "sf_prepare_sha256": SF_PREPARE_SHA,
           "arms_order": kin["arms_order"], "seeds": kin["seeds"], "k_batch": kin["k_batch"],
           "units": {"S1": 776, "K131": 5075}}
    with open(a.units, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"kinput {len(kb)} bytes sha256 {sha(kb)}; spec sha256 {sha(sb)}; requests {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
