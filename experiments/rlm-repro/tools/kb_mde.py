"""MDE of "keyed batches with a root" (DRAFT 2026-12-02): the power model of tools/power_mde.py (unchanged, imported) for
the primary test on the 24 comparison tasks x 4 seeds, and 40 x 4 as a cross-check against the recorded 13.0 points
(results/power-mde-16k.md, D1, exact paired sign-flip test). Same data, same model (beta-binomial fit to the 4B 20K
depth-0 replicates of v2-v4, log-odds shift on every task, depth-0 noise), 2,000 simulations per cell, RNG seed of
power_mde (a fresh generator, so the 40 x 4 value differs from the recorded one by Monte Carlo error only).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/kb_mde.py
"""
import importlib.machinery, importlib.util, os, random
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def main():
    pm = load("power_mde", os.path.join(HERE, "power_mde.py"))
    g = {}
    for v in ("v2", "v3", "v4"):
        g.update(pm.configs(pm.load_scores(v), v))
    ids = sorted(g[("v3", "0", "20000", "none")])
    reps = [g[("v3", "0", "20000", "none")], g[("v4", "0", "20000", "1")], g[("v4", "0", "20000", "2")]]
    ks = [sum(r[t] == 1.0 for r in reps) for t in ids]
    _, pa, pb, _, _ = pm.fit_beta(ks, len(reps))
    post = [(pa + k, pb + len(reps) - k) for k in ks]
    fails = [[r[t] for r in reps if r[t] != 1.0] for t in ids]
    pooled = [x for f in fails for x in f] or [0.0]
    model = pm.Model(post, (pa, pb), fails, pooled)
    deltas = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.5]
    sims, perms = 2000, 999
    for N, s in ((24, 4), (40, 4)):
        rng = random.Random(pm.SEED)
        curves, ef = defaultdict(list), []
        for dl in deltas:
            res, e1, _ = pm.simulate_d1(model, N, s, dl, sims, rng, perms)
            for k, v in res.items():
                curves[k].append(v)
            ef.append(e1)
        m, se = pm.mde(curves["perm_fc"], ef, sims=sims)
        m2, _ = pm.mde(curves["sign_fc"], ef, sims=sims)
        print(f"N={N} tasks x s={s} seeds: MDE (80% power, exact paired sign-flip on fully correct) {m:.1f} points "
              f"(Monte Carlo SE {se:.1f}); exact sign test {m2:.1f}; false-positive rate {curves['perm_fc'][0]:.4f}")


if __name__ == "__main__":
    main()
