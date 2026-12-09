"""Diagnosis S (registered 2026-12-10; docs/gap1-go-stop-rules.md, "Diagnosis S: systematic label errors"): analysis of
the kernel's replies. A DIAGNOSIS, NOT A METHOD: the units were chosen with gold labels. Descriptive; no test.
Offline, no network (every new connection is refused and counted). Written and registered BEFORE any reply exists.

Inputs: --replies (OUT/labelcheck/replies.jsonl of the kernel), --spec (kernel_labelcheck/sd_spec.json, sha256 as in
tools/sd_units.json), --shards (gold labels and the 20 stored parser-2 sets, rebuilt by tools/sd_prepare.parser2_sets).
Output (--out, refuses to overwrite): aggregates only, gold codes g0-g5 (index in the sorted lower-case label set),
"u" = no label; no label name, no question, no reply text.

Per arm (a 4B; d 4B + definitions; b 8B; c 8B + definitions) and per parser (parser 2 = PRIMARY, as in the selection;
the registered parser sf_analysis.parse_r1 + strategy_analysis.parse_label = secondary), for S1, K131 and pooled:
  unit outcome     majority of the 5 seeds: the code given by >= 3 seeds; no majority -> "none" (never right);
                   an error row or a missing row gives "u" for its units at that seed;
  sys_right        % of systematic units whose majority equals gold;
  sys_old          % of systematic units whose majority equals the OLD WRONG CODE = the most frequent non-gold outcome
                   over the 20 stored sets (u included; ties -> the first in the order g0..g5, u);
  pair_g2_g1       sys_right among systematic units with gold g2 and old wrong code g1;
  ctrl_broken      % of control units whose majority differs from gold (no majority counts as broken);
  stability        mean over units of (count of the modal outcome over the 5 seeds) / 5, and % of units with 5 of 5
                   seeds equal; for systematic and control units separately;
  per gold code    sys_right, sys_old and ctrl_broken per gold code g0-g5;
  completeness     requests answered without error, per arm.
Decision (registered; parser 2, pooled S1 + K131; descriptive):
  fixes(X)   sys_right(X) >= 50% and ctrl_broken(X) <= 5%;
  INCOMPLETE if any arm has < 95% of its requests answered without error -> report, no decision;
  else METHOD_4B_DEFINITIONS if fixes(d);
  else CASCADE if fixes(b) or fixes(c) (design a cascade that chooses items without gold);
  else CEILING if every arm has sys_right < 30% (ceiling from items or gold labels; stop the label-improvement
       direction);
  else NO_DECISION (an arm in 30-50%, or >= 50% with more than 5% of control units broken: report, no decision).
  Flag BATCH_CONTEXT (independent of the decision) if sys_right(a) >= 50%: the errors depend on the batch context;
  revisit E3.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/sd_analysis.py --replies <OUT>/labelcheck/replies.jsonl \\
      --spec kernel_labelcheck/sd_spec.json --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/sd_analysis.txt
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ["a", "d", "b", "c"]
SEEDS = (1001, 1002, 1003, 1004, 1005)
SETS = ("S1", "K131")
FIX_SYS, FIX_CTRL, CEIL, COMPLETE = 50.0, 5.0, 30.0, 95.0
CODES = ["g0", "g1", "g2", "g3", "g4", "g5", "u"]


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def code(c):
    return "u" if c is None else f"g{c}"


# ---------------------------------------------------------------- pure functions (tests: tools/test_sd.py)
def majority(outcomes):
    """outcomes: 5 codes -> the code given by >= 3, else "none"."""
    c, n = Counter(outcomes).most_common(1)[0]
    return c if n >= 3 else "none"


def old_wrong(stored, gold):
    """stored: 20 codes (g0..g5 / u), gold code -> the most frequent non-gold outcome (ties: order of CODES)."""
    cnt = Counter(x for x in stored if x != gold)
    if not cnt:
        return None
    top = max(cnt.values())
    return next(c for c in CODES if cnt.get(c) == top)


def pct(n, d):
    return None if d == 0 else round(100 * n / d, 2)


def measures(labels, gold, old, groups):
    """labels {unit: [5 codes]}; gold {unit: code}; old {unit: old wrong code}; groups {"systematic": [...],
    "control": [...]} -> dict of the measures."""
    sys_, ctrl = groups["systematic"], groups["control"]
    maj = {u: majority(labels[u]) for u in sys_ + ctrl}
    right = [u for u in sys_ if maj[u] == gold[u]]
    oldw = [u for u in sys_ if maj[u] == old[u]]
    pair = [u for u in sys_ if gold[u] == "g2" and old[u] == "g1"]
    broken = [u for u in ctrl if maj[u] != gold[u]]

    def stab(us):
        if not us:
            return {"mean_agreement": None, "all5_pct": None}
        m = [Counter(labels[u]).most_common(1)[0][1] for u in us]
        return {"mean_agreement": round(sum(m) / (5 * len(m)), 4), "all5_pct": pct(sum(x == 5 for x in m), len(m))}

    per = {}
    for g in CODES[:6]:
        s = [u for u in sys_ if gold[u] == g]
        c = [u for u in ctrl if gold[u] == g]
        per[g] = {"sys_n": len(s), "sys_right_pct": pct(sum(maj[u] == g for u in s), len(s)),
                  "sys_old_pct": pct(sum(maj[u] == old[u] for u in s), len(s)), "ctrl_n": len(c),
                  "ctrl_broken_pct": pct(sum(maj[u] != g for u in c), len(c))}
    return {"sys_n": len(sys_), "ctrl_n": len(ctrl), "sys_right_pct": pct(len(right), len(sys_)),
            "sys_old_pct": pct(len(oldw), len(sys_)), "pair_g2_g1_n": len(pair),
            "pair_g2_g1_right_pct": pct(sum(maj[u] == gold[u] for u in pair), len(pair)),
            "ctrl_broken_pct": pct(len(broken), len(ctrl)), "stability_sys": stab(sys_),
            "stability_ctrl": stab(ctrl), "per_gold": per}


def fixes(m):
    return m["sys_right_pct"] >= FIX_SYS and m["ctrl_broken_pct"] <= FIX_CTRL


def decide(pooled, answered_pct):
    """pooled {arm: measures (parser 2, S1 + K131)}; answered_pct {arm: %} -> (decision, flags)."""
    flags = ["BATCH_CONTEXT"] if pooled["a"]["sys_right_pct"] >= FIX_SYS else []
    if any(answered_pct[x] < COMPLETE for x in ARMS):
        return "INCOMPLETE", flags
    if fixes(pooled["d"]):
        return "METHOD_4B_DEFINITIONS", flags
    if fixes(pooled["b"]) or fixes(pooled["c"]):
        return "CASCADE", flags
    if all(pooled[x]["sys_right_pct"] < CEIL for x in ARMS):
        return "CEILING", flags
    return "NO_DECISION", flags


def arm_labels(rows, req, parse):
    """rows: reply rows of one arm; req {key: request}; parse(reply, n) -> n codes -> {unit: [5 codes]} (u for missing
    or error rows)."""
    seeds = {}
    for r in rows:
        x = req[r["key"]]
        n = len(x["units"])
        labs = parse(r["reply"], n) if r.get("error") is None and r.get("reply") is not None else [None] * n
        d = seeds.setdefault(x["seed"], {})
        for u, c in zip(x["units"], labs):
            if u in d:
                raise Fail("a unit twice for one seed")
            d[u] = code(c)
    units = {u for x in req.values() for u in x["units"]}
    return {u: [seeds.get(s, {}).get(u, "u") for s in SEEDS] for u in units}


# ---------------------------------------------------------------- real data
def run(a):
    p2k = load("parser2_k131", os.path.join(HERE, "parser2_k131.py"))
    p2k.block_network()
    sdp = load("sd_prepare", os.path.join(HERE, "sd_prepare.py"))
    rec = json.load(open(os.path.join(HERE, "sd_units.json")))
    sb = open(a.spec, "rb").read()
    if hashlib.sha256(sb).hexdigest() != rec["spec_sha256"]:
        raise Fail("request list differs from tools/sd_units.json")
    spec = json.loads(sb)["requests"]
    sets, gold_i, _, L, _ = sdp.parser2_sets(a.shards)
    groups = {}
    for S in SETS:
        sys_, pool, ctrl = sdp.select(sdp.wrong_counts(sets[S], gold_i[S]))
        if {"systematic": sys_, "control": ctrl} != rec["groups"][S]:
            raise Fail(f"{S} groups differ from tools/sd_units.json")
        groups[S] = {"systematic": sys_, "control": ctrl}
    gold = {u: code(c) for S in SETS for u, c in gold_i[S].items()}
    old = {u: old_wrong([code(s[u]) for s in sets[S]], gold[u]) for S in SETS for u in groups[S]["systematic"]}
    p2 = load("parser2", os.path.join(HERE, "parser2.py"))
    sfa, st, classify = p2.rule_modules()
    idx = lambda lab: None if lab is None else L.index(lab.lower())
    parsers = {"parser2": lambda r, n: [idx(x) for x in p2.parse2(r, n, L, sfa, st, classify)],
               "registered": lambda r, n: [idx(x) for x in sfa.parse_r1(r, n, L, st.parse_label)]}
    rows = [json.loads(l) for l in open(a.replies)]
    keys = {x["key"] for x in spec}
    if any(r["key"] not in keys for r in rows) or len({r["key"] for r in rows}) != len(rows):
        raise Fail("reply rows with a key outside the request list, or twice")
    out = {"note": "Diagnosis S (a diagnosis; units chosen with gold labels). Aggregates only; codes g0-g5, u.",
           "rows": len(rows), "requests": len(spec), "answered": {}, "parsers": {}}
    for x in ARMS:
        rq = [q for q in spec if q["arm"] == x]
        ok = {r["key"] for r in rows if r["key"].startswith(x + "|") and r.get("error") is None and r.get("reply") is not None}
        out["answered"][x] = {"listed": len(rq), "answered": len(ok), "pct": pct(len(ok), len(rq)),
                              "finish_length": sum(r.get("finish_reason") == "length" for r in rows if r["key"].startswith(x + "|"))}
    for pn, parse in parsers.items():
        res = {}
        for x in ARMS:
            req = {q["key"]: q for q in spec if q["arm"] == x}
            labs = arm_labels([r for r in rows if r["key"] in req], req, parse)
            res[x] = {S: measures(labs, gold, old, groups[S]) for S in SETS}
            res[x]["pooled"] = measures(labs, gold, old, {g: groups["S1"][g] + groups["K131"][g] for g in ("systematic", "control")})
        out["parsers"][pn] = res
    pooled = {x: out["parsers"]["parser2"][x]["pooled"] for x in ARMS}
    dec, flags = decide(pooled, {x: out["answered"][x]["pct"] for x in ARMS})
    out["decision"] = {"parser": "parser2", "basis": "pooled S1 + K131", "fixes": {x: fixes(pooled[x]) for x in ARMS},
                       "result": dec, "flags": flags}
    if p2k.CALLS["n"]:
        raise Fail("a network call was attempted")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--replies", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists (refusing to overwrite)", file=sys.stderr)
        return 2
    try:
        out = run(a)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"DECISION {out['decision']['result']} flags {out['decision']['flags']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
