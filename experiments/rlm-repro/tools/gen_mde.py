"""MDE of "Generalization G: HA against d1 on agnews, yahoo and spam (16K)" (computed 2026-12-10, before registration).
Resampling of the S1 per-task differences HA - d1 (trec_coarse, 16K; the 24 comparison tasks of the planner + harness
executor experiment): HA = version 32 (outputs/ha/ha, 4 planner seeds, one label set), d1 = versions 27/28 (outputs/kb,
outputs/kb2, arm "lib"). Offline; prints aggregates only.

Two spreads:
  A  d_t = HA_t (4 seeds) - d1_t (4 seeds), as at S1;
  B  d_t = HA_t (4 seeds) - d1_t (seeds 1-2 only), matched to G's two d1 seeds (REGISTERED MDE).
Null: the 24 values centred on their mean rounded to a whole point (so every value is a multiple of 1/100; the rounding
moves the centre by less than 0.5 point). For a shift delta (points): each simulated study draws 19, 44 and 16 tasks
(agnews, yahoo, spam) with replacement from the centred values, adds delta/100 and clips to [-1, 1]; then applies the
registered decision: exact two-sided sign-flip on T (tools/gen_analysis.statistic and signflip_p), GO iff p < 0.05,
T > 0 and the dataset mean >= 0 in at least 2 of 3. Power = share of GO; MDE = the smallest delta on the grid with power
>= 80%. Grid: 0, 5, 10, ... points until power >= 80%, then whole points inside the last step. SIMS simulations per
delta, random.Random(SEED).
Sizes: the default 19 / 44 / 16 is the intention-to-treat set (all 79 comparison tasks); the primary analysis (amended
2026-12-10: comparison tasks scoped to all lines or to users) has 19 / 44 / 6, given with --sizes agnews=19,yahoo=44,spam=6.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/gen_mde.py --shards '<glob>'
    [--sizes agnews=19,yahoo=44,spam=6]
"""
import argparse, importlib.machinery, importlib.util, json, os, random, sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SEED = 20261210
SIMS = 1000
SIZES = {"agnews": 19, "yahoo": 44, "spam": 16}
HA_FILE = "outputs/ha/ha/results.jsonl"
KB_FILES = ["outputs/kb/kb/results.jsonl", "outputs/kb2/kb2/results.jsonl"]
COMPARISON = ("compare_two", "argmax", "argmin")


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def s1_differences(shards):
    sa = load("stepa_analysis", os.path.join(HERE, "stepa_analysis.py"))
    sra = load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    dc = load("dataset_config", os.path.join(HERE, "dataset_config.py"))
    import pyarrow.parquet as pq
    paths = sra.load_shards(shards)
    rows = [x for x in pq.read_table(paths[dc.TREC["shard"][16384]], columns=[
        "id", "dataset", "num_labels", "context_len", "context_window_text_with_labels", "question", "task",
        "answer_type"]).to_pylist() if x["dataset"] == "trec_coarse" and int(x["context_len"]) == 16384]
    low = [l.lower() for l in dc.metadata_label_set(rows, "trec_coarse")]
    by = {f"oolong_{x['id']}": x for x in rows}
    ha, _ = sa.read(os.path.join(ROOT, HA_FILE), "1", "HA")
    d1 = {}
    for p in KB_FILES:
        got, _ = sa.read(os.path.join(ROOT, p), "1", "lib")
        d1.update(got)
    comp = [f"oolong_{t}" for t in sorted(hab.HA_TASKS)
            if sra.scope_rule(by[f"oolong_{t}"]["question"], by[f"oolong_{t}"]["task"], by[f"oolong_{t}"]["answer_type"],
                              low)["kind"] in COMPARISON]
    if len(comp) != 24:
        raise SystemExit(f"{len(comp)} comparison tasks, expected 24")
    fc = lambda r, t, ss: Fraction(sum(r[(t, s)]["score"] == 1.0 for s in ss), len(ss))
    A = [fc(ha, t, ["1", "2", "3", "4"]) - fc(d1, t, ["1", "2", "3", "4"]) for t in comp]
    B = [fc(ha, t, ["1", "2", "3", "4"]) - fc(d1, t, ["1", "2"]) for t in comp]
    return A, B


def power(ga, centred, delta, sims, rng, sizes=SIZES):
    go = sig = 0
    for _ in range(sims):
        d, groups = {}, {}
        for ds, n in sizes.items():
            groups[ds] = []
            for i in range(n):
                v = max(Fraction(-1), min(Fraction(1), rng.choice(centred) + Fraction(delta, 100)))
                d[(ds, i)] = v
                groups[ds].append((ds, i))
        T, vals = ga.statistic(d, groups)
        p = ga.signflip_p(vals)
        means = {ds: sum(d[t] for t in ts) / len(ts) for ds, ts in groups.items()}
        res, _ = ga.decide(T, p, means)
        go += res == "GO"
        sig += p < ga.ALPHA and T > 0
    return go / sims, sig / sims


def mde(ga, diffs, sims=SIMS, seed=SEED, sizes=SIZES):
    mean = sum(diffs) / len(diffs)
    centre = Fraction(round(100 * mean), 100)
    centred = [x - centre for x in diffs]
    curve = {}
    rng = random.Random(seed)
    delta = 0
    while True:
        curve[delta] = power(ga, centred, delta, sims, rng, sizes)
        if curve[delta][0] >= 0.8 or delta >= 100:
            break
        delta += 5
    lo = max(0, delta - 4)
    for x in range(lo, delta):
        curve[x] = power(ga, centred, x, sims, rng, sizes)
    m = min(x for x, v in curve.items() if v[0] >= 0.8) if any(v[0] >= 0.8 for v in curve.values()) else None
    sd = (sum((x - mean) ** 2 for x in diffs) / (len(diffs) - 1)) ** 0.5
    return {"mean_points": round(100 * float(mean), 2), "sd_points": round(100 * float(sd), 2),
            "centre_points": int(100 * centre), "mde_points": m,
            "curve": {str(k): {"power_go": v[0], "power_p_and_T": v[1]} for k, v in sorted(curve.items())}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--sims", type=int, default=SIMS)
    ap.add_argument("--sizes", default="")
    a = ap.parse_args(argv)
    sizes = dict(SIZES)
    if a.sizes:
        sizes = {k: int(v) for k, v in (x.split("=") for x in a.sizes.split(","))}
        if list(sizes) != list(SIZES) or min(sizes.values()) < 1:
            raise SystemExit("--sizes needs agnews, yahoo, spam in this order")
    ga = load("gen_analysis", os.path.join(HERE, "gen_analysis.py"))
    A, B = s1_differences(a.shards)
    out = {"tasks": len(A), "sizes": sizes, "sims": a.sims, "seed": SEED,
           "A_d1_4_seeds": mde(ga, A, a.sims, sizes=sizes), "B_d1_seeds_1_2_REGISTERED": mde(ga, B, a.sims, sizes=sizes)}
    print(json.dumps(out, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
