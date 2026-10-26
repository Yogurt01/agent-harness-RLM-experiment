"""Offline power / minimum-detectable-effect (MDE) analysis for the 16K OOLONG setup (Qwen3-4B, depth 0).

Usage (from experiments/rlm-repro/):
    python -I tools/power_mde.py [--sims 2000] [--shard <validation-00003 parquet>] [--csv <out.csv>] [--quick]

Standard library only (plus pyarrow, optional, to read two non-text columns of the shard). 0 GPU-h, no network.

Privacy: from outputs/v*/metrics.csv only the columns run_id, task_id, depth, status, trunc_limit, seed and
score are kept (the other columns are discarded while reading). From tools/oolong_val_meta.json only the
fields needed for counts (dataset, context length, context window, answer type) are read. Output is
aggregates only; tasks appear as anonymous indices t01..t20 (sorted by task id).

Model (assumptions are listed in results/power-mde-16k.md):
- Task-level success probability p_i ~ Beta(a, b), fitted by beta-binomial maximum likelihood to the
  fully-correct counts of the independent replicates of the 4B 20K depth-0 configuration. Observed tasks use
  their posterior Beta(a + k_i, b + n - k_i), drawn afresh in every simulation; additional tasks are drawn
  from the prior [Hyp].
- Effect: additive log-odds shift delta on every task in the treated arm / cell, reported as the expected
  change in fully-correct points (100 x mean_i(q_i - p_i)) and in mean-score points.
- Score: 1 on success; on failure a draw from the task's observed non-1 replicate scores (pooled over tasks
  if the task has none).
- Runs are independent given p_i (arms diverge fully; no shared prefix between seeded runs).
"""
import argparse, csv, json, math, os, random, sys, time
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)                      # experiments/rlm-repro
OUT = os.path.join(EXP, "outputs")
REPO = os.path.dirname(os.path.dirname(EXP))
KEEP = ("run_id", "task_id", "depth", "status", "trunc_limit", "seed", "score")
SEED = 20261026

# Reference numbers copied from LOG.md (lines 223-224 v2/v3, 296-303 v4) for the cross-check.
LOG_REF = {
    ("v2", "0", "20000", "none"): (5, 25.0), ("v3", "0", "20000", "none"): (5, 25.0),
    ("v4", "0", "500", "1"): (3, 15.1), ("v4", "0", "500", "2"): (3, 16.2),
    ("v4", "0", "2000", "1"): (3, 15.0), ("v4", "0", "2000", "2"): (5, 25.2),
    ("v4", "0", "5000", "1"): (3, 15.0), ("v4", "0", "5000", "2"): (4, 20.2),
    ("v4", "0", "20000", "1"): (3, 15.0), ("v4", "0", "20000", "2"): (4, 20.2),
}
SECS_D0, SECS_D1 = 45.0, 110.0                   # LOG.md:356
SETUP_MIN = (4.0, 6.0)                           # LOG.md:356
SESSION_H = 3.0                                  # [Hyp] one setup per started 3-hour session (v4 ran 2.1 h)


# ---------------------------------------------------------------- data
def norm_id(x):
    """metrics.csv uses 'oolong_<id>', the meta file a bare integer id."""
    return "".join(ch for ch in str(x) if ch.isdigit())


def load_scores(v):
    rows = []
    with open(os.path.join(OUT, v, "metrics.csv"), newline="") as fh:
        rd = csv.reader(fh)
        hdr = next(rd)
        idx = {k: hdr.index(k) for k in KEEP if k in hdr}
        for r in rd:
            d = {k: r[i] for k, i in idx.items()}
            if "needle" in d["run_id"]:
                continue
            d["trunc_limit"] = d.get("trunc_limit") or "20000"
            d["seed"] = d.get("seed") or "none"
            d["score"] = float(d["score"]) if d["score"] not in ("", None) else 0.0
            rows.append(d)
    return rows


def configs(rows, v):
    g = defaultdict(dict)
    for r in rows:
        g[(v, r["depth"], r["trunc_limit"], r["seed"])][r["task_id"]] = r["score"]
    return g


def meta_counts(task_ids):
    """Counts from tools/oolong_val_meta.json: only dataset / length / window / type fields are touched."""
    path = os.path.join(HERE, "oolong_val_meta.json")
    data = json.load(open(path))
    recs = data if isinstance(data, list) else (list(data.values()) if isinstance(data, dict) else [])
    if recs and isinstance(recs[0], list):
        recs = [dict(zip(data.get("columns", []), r)) for r in recs]
    keys = set().union(*(set(r) for r in recs if isinstance(r, dict))) if recs else set()

    def pick(*cands):
        for c in cands:
            if c in keys:
                return c
        return None
    f_id = pick("id", "task_id")
    f_ds = pick("dataset", "task_group", "source")
    f_len = pick("context_len", "context_length", "length")
    f_win = pick("context_window_id", "window_id", "context_id")
    f_type = pick("answer_type", "task_type", "type")
    info = {"meta_fields_used": {"id": f_id, "dataset": f_ds, "length": f_len, "window": f_win, "type": f_type},
            "meta_field_names": sorted(keys), "n_records": len(recs)}
    sel = [r for r in recs if (f_ds is None or str(r.get(f_ds)) == "trec_coarse")
           and f_len is not None and str(r.get(f_len)) == "16384"]
    info["trec_coarse_16k_tasks"] = len(sel)
    if f_win:
        info["trec_coarse_16k_windows"] = len({str(r.get(f_win)) for r in sel})
        info["tasks_per_window_16k"] = sorted(Counter(str(r.get(f_win)) for r in sel).values())
    task_ids = {norm_id(t) for t in task_ids}
    used = [r for r in sel if f_id and norm_id(r.get(f_id)) in task_ids]
    info["used_tasks_found_in_meta"] = len(used)
    if f_win:
        wins = Counter(str(r.get(f_win)) for r in used)
        info["used_windows"] = len(wins)
        info["used_tasks_per_window"] = sorted(wins.values())
        info["_task_window"] = {norm_id(r.get(f_id)): str(r.get(f_win)) for r in sel}
    if f_type:
        info["used_tasks_per_type"] = dict(sorted(Counter(str(r.get(f_type)) for r in used).items()))
        info["all16k_tasks_per_type"] = dict(sorted(Counter(str(r.get(f_type)) for r in sel).items()))
    return info


def shard_windows(shard, ids):
    """Window id per task from two non-text shard columns (only if the meta file has no window field)."""
    try:
        import pyarrow.parquet as pq
    except Exception:
        return None, "pyarrow unavailable"
    names = pq.read_schema(shard).names
    cand = [c for c in ("context_window_id", "window_id") if c in names]
    lenc = [c for c in ("context_len",) if c in names]
    dsc = [c for c in ("dataset",) if c in names]
    if not cand:
        return None, "no window column; columns: " + ", ".join(n for n in names)
    t = pq.read_table(shard, columns=["id"] + cand + lenc + dsc).to_pylist()
    return {str(r["id"]): (str(r[cand[0]]), str(r.get(lenc[0])) if lenc else "", str(r.get(dsc[0])) if dsc else "")
            for r in t}, "ok"


# ---------------------------------------------------------------- statistics helpers
def betabin_logpmf(k, n, a, b):
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
            + math.lgamma(k + a) + math.lgamma(n - k + b) - math.lgamma(n + a + b)
            - (math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)))


def fit_beta(ks, n):
    best = None
    for mi in range(1, 100):
        m = mi / 100
        for li in range(-60, 121):
            kap = math.exp(li / 20)
            a, b = m * kap, (1 - m) * kap
            ll = sum(betabin_logpmf(k, n, a, b) for k in ks)
            if best is None or ll > best[0]:
                best = (ll, a, b, m, kap)
    return best


_SIGN = {}
def sign_p(npos, nneg):
    key = (npos, nneg)
    if key not in _SIGN:
        n, k = npos + nneg, min(npos, nneg)
        if n == 0:
            _SIGN[key] = 1.0
        else:
            _SIGN[key] = min(1.0, 2 * sum(math.comb(n, j) for j in range(k + 1)) / 2 ** n)
    return _SIGN[key]


_FLIP = {}
def flip_exact_p(int_diffs):
    """Exact two-sided sign-flip p-value for the sum of integer paired differences."""
    mags = tuple(sorted(abs(x) for x in int_diffs if x))
    t = abs(sum(int_diffs))
    key = Counter(mags)
    key = tuple(sorted(key.items()))
    if key not in _FLIP:
        dist = {0: 1.0}
        for m in mags:
            nd = defaultdict(float)
            for s, p in dist.items():
                nd[s + m] += p / 2
                nd[s - m] += p / 2
            dist = nd
        _FLIP[key] = sorted(dist.items())
    return sum(p for s, p in _FLIP[key] if abs(s) >= t - 1e-9)


def flip_mc_p(diffs, rng, R):
    """Monte Carlo two-sided sign-flip p-value for the sum of real paired differences (R permutations)."""
    d = [x for x in diffs if abs(x) > 1e-12]
    if not d:
        return 1.0
    tot = sum(d)
    t = abs(tot) - 1e-12
    chunks = [d[i:i + 8] for i in range(0, len(d), 8)]
    tables = []
    for ch in chunks:
        tab = [0.0] * (1 << len(ch))
        for mask in range(1 << len(ch)):
            s = 0.0
            for j, x in enumerate(ch):
                if mask >> j & 1:
                    s += x
            tab[mask] = s
        tables.append((len(ch), tab))
    ge = 0
    for _ in range(R):
        s = 0.0
        for w, tab in tables:
            s += tab[rng.getrandbits(w)]
        if abs(2 * s - tot) >= t:
            ge += 1
    return (1 + ge) / (R + 1)


def expit(x):
    return 1 / (1 + math.exp(-x)) if x > -700 else 0.0


def logit(p):
    return math.log(p / (1 - p))


# ---------------------------------------------------------------- simulation
class Model:
    def __init__(self, post, prior, fails, pooled, windows=None):
        self.post, self.prior, self.fails, self.pooled = post, prior, fails, pooled
        self.windows = windows   # list of lists of observed-task indices, for the window-resampling case

    def draw_tasks(self, rng, N, window_resample=False):
        idx = list(range(len(self.post)))
        if window_resample and self.windows:
            idx = []
            while len(idx) < min(N, len(self.post)):
                idx += rng.choice(self.windows)
            idx = idx[:min(N, len(self.post))]
        ps, fl = [], []
        for i in idx[:N]:
            a, b = self.post[i]
            ps.append(rng.betavariate(a, b))
            fl.append(self.fails[i] or self.pooled)
        while len(ps) < N:
            ps.append(rng.betavariate(*self.prior))
            fl.append(self.pooled)
        ps = [min(max(p, 1e-6), 1 - 1e-6) for p in ps]
        return ps, fl


def run_cell(rng, outcome_draw, ps, fl, s):
    """s runs per task: returns (fully-correct seed sums per task, mean-score seed sums per task, per-seed counts)."""
    N = len(ps)
    fc, sc, per_seed = [0] * N, [0.0] * N, [0] * s
    for j in range(s):
        for i in range(N):
            if rng.random() < ps[i]:
                fc[i] += 1
                sc[i] += 1.0
                per_seed[j] += 1
            else:
                sc[i] += rng.choice(fl[i])
    return fc, sc, per_seed


def simulate_d1(model, N, s, delta, sims, rng, R, window_resample=False):
    lo, hi = 3 * N / 20, 5 * N / 20                # pre-registered reference range 3-5 of 20, scaled [Hyp for N>20]
    ref_mean, thr = 4 * N / 20, 4 * N / 20         # reference mean 4.0, threshold 4 tasks (20 points), scaled
    hits = Counter()
    eff_fc = eff_sc = 0.0
    for _ in range(sims):
        ps, fl = model.draw_tasks(rng, N, window_resample)
        qs = [expit(logit(p) + delta) for p in ps]
        eff_fc += 100 * sum(q - p for q, p in zip(qs, ps)) / N
        fbar = [sum(f) / len(f) for f in fl]
        eff_sc += 100 * sum((q - p) * (1 - fb) for q, p, fb in zip(qs, ps, fbar)) / N
        fa, sa, _ = run_cell(rng, None, ps, fl, s)
        fb_, sb, per_b = run_cell(rng, None, qs, fl, s)
        d = [b - a for a, b in zip(fa, fb_)]          # integer: s x seed-averaged difference
        npos, nneg = sum(x > 0 for x in d), sum(x < 0 for x in d)
        p_sign = sign_p(npos, nneg)
        c1 = all(c < lo for c in per_b) or all(c > hi for c in per_b)
        c2 = abs(sum(per_b) / s - ref_mean) >= thr - 1e-9
        hits["rule"] += c1 and c2 and p_sign < 0.05
        hits["sign_fc"] += p_sign < 0.05
        hits["perm_fc"] += flip_exact_p(d) < 0.05
        hits["perm_score"] += flip_mc_p([(b - a) / s for a, b in zip(sa, sb)], rng, R) < 0.05
    return {k: hits[k] / sims for k in ("rule", "sign_fc", "perm_fc", "perm_score")}, eff_fc / sims, eff_sc / sims


def simulate_d2(model, N, s, delta, sims, rng, R, tau=0.0, window_resample=False):
    """2 settings x 2 depths; effect = log-odds shift delta in cell (depth 0, setting 2); test the
    difference of differences D_i = (d1S2 - d0S2) - (d1S1 - d0S1) per task (seed sums)."""
    hits = Counter()
    eff_fc = eff_sc = 0.0
    for _ in range(sims):
        ps, fl = model.draw_tasks(rng, N, window_resample)
        qs = [expit(logit(p) + delta) for p in ps]
        fbar = [sum(f) / len(f) for f in fl]
        eff_fc += 100 * sum(q - p for q, p in zip(qs, ps)) / N
        eff_sc += 100 * sum((q - p) * (1 - fb) for q, p, fb in zip(qs, ps, fbar)) / N
        if tau > 0:   # depth-1 cells: extra setting-specific task-level noise [Hyp]
            p1 = [expit(logit(p) + rng.gauss(0, tau)) for p in ps]
            p2 = [expit(logit(p) + rng.gauss(0, tau)) for p in ps]
        else:
            p1 = p2 = ps
        f00, s00, _ = run_cell(rng, None, ps, fl, s)    # depth 0, setting 1
        f02, s02, _ = run_cell(rng, None, qs, fl, s)    # depth 0, setting 2 (shifted)
        f11, s11, _ = run_cell(rng, None, p1, fl, s)    # depth 1, setting 1
        f12, s12, _ = run_cell(rng, None, p2, fl, s)    # depth 1, setting 2
        D = [(f12[i] - f02[i]) - (f11[i] - f00[i]) for i in range(N)]
        Ds = [((s12[i] - s02[i]) - (s11[i] - s00[i])) / s for i in range(N)]
        npos, nneg = sum(x > 0 for x in D), sum(x < 0 for x in D)
        hits["sign_fc"] += sign_p(npos, nneg) < 0.05
        hits["perm_fc"] += flip_exact_p(D) < 0.05
        hits["perm_score"] += flip_mc_p(Ds, rng, R) < 0.05
    return {k: hits[k] / sims for k in ("sign_fc", "perm_fc", "perm_score")}, eff_fc / sims, eff_sc / sims


def calibrate_tau(post_means, s, target=1.5, rng=None):
    """tau such that the mean per-task variance of a seed-averaged depth-1 cell = target x depth 0."""
    rng = rng or random.Random(SEED + 7)
    zs = [rng.gauss(0, 1) for _ in range(4000)]
    base = sum(p * (1 - p) / s for p in post_means) / len(post_means)

    def ratio(tau):
        tot = 0.0
        for p in post_means:
            qs = [expit(logit(p) + tau * z) for z in zs]
            m = sum(qs) / len(qs)
            v = sum((q - m) ** 2 for q in qs) / len(qs)
            tot += v + sum(q * (1 - q) for q in qs) / len(qs) / s
        return tot / len(post_means) / base
    lo, hi = 0.0, 6.0
    if ratio(hi) < target:
        return hi, ratio(hi)
    for _ in range(40):
        mid = (lo + hi) / 2
        if ratio(mid) < target:
            lo = mid
        else:
            hi = mid
    return hi, ratio(hi)


def mde(curve, effects, target=0.8, sims=2000):
    """Linear interpolation of the effect (points) at which power first reaches the target."""
    for k in range(1, len(curve)):
        if curve[k] >= target > curve[k - 1]:
            e0, e1, p0, p1 = effects[k - 1], effects[k], curve[k - 1], curve[k]
            m = e0 + (target - p0) / (p1 - p0) * (e1 - e0)
            slope = (p1 - p0) / (e1 - e0) if e1 > e0 else float("inf")
            se = math.sqrt(target * (1 - target) / sims) / slope if slope > 0 else float("nan")
            return m, se
    if curve and curve[0] >= target:
        return effects[0], 0.0
    return None, None


def gpu_hours(runs_d0, runs_d1):
    secs = runs_d0 * SECS_D0 + runs_d1 * SECS_D1
    sessions = max(1, math.ceil(secs / (SESSION_H * 3600)))
    return tuple(round((secs + sessions * m * 60) / 3600, 2) for m in SETUP_MIN)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--perms", type=int, default=999)
    ap.add_argument("--shard")
    ap.add_argument("--csv", default=os.path.join(REPO, "results", "tables", "power_mde_16k.csv"))
    ap.add_argument("--quick", action="store_true", help="few sims, for a smoke test")
    a = ap.parse_args()
    sims = 200 if a.quick else a.sims
    rng = random.Random(SEED)
    t0 = time.time()
    rep = {}

    # Step 1.1-1.2: load and cross-check
    g = {}
    for v in ("v2", "v3", "v4"):
        g.update(configs(load_scores(v), v))
    tab = {}
    with open(os.path.join(REPO, "results", "tables", "configurations_v1_v4.csv")) as fh:
        for r in csv.DictReader(fh):
            if r["tasks"] == "oolong":
                tab[(r["run"], r["depth"], r["trunc_limit"], r["seed"])] = (int(r["n_runs"]), int(r["fully_correct"]), float(r["mean_score_x100"]))
    mism = []
    for key, sc in g.items():
        if key[1] != "0":
            continue
        n, fc, ms = len(sc), sum(x == 1.0 for x in sc.values()), round(100 * sum(sc.values()) / len(sc), 1)
        if key in tab and tab[key] != (n, fc, ms):
            mism.append(("table", key, (n, fc, ms), tab[key]))
        if key in LOG_REF and LOG_REF[key] != (fc, ms):
            mism.append(("LOG", key, (fc, ms), LOG_REF[key]))
        rep.setdefault("aggregates", {})["|".join(key)] = {"n": n, "fully_correct": fc, "mean_x100": ms}
    rep["mismatches"] = mism

    # Step 1.3: score-identity of v4 configs with the same-seed 20K run
    ids = sorted(g[("v3", "0", "20000", "none")])
    anon = {t: f"t{i + 1:02d}" for i, t in enumerate(ids)}
    ident = {}
    for lim in ("500", "2000", "5000"):
        for sd in ("1", "2"):
            a_, b_ = g[("v4", "0", lim, sd)], g[("v4", "0", "20000", sd)]
            ident[f"{lim}:{sd}"] = sum(a_[t] == b_[t] for t in ids)
    rep["score_identical_to_same_seed_20k (of 20)"] = ident
    reps = [g[("v3", "0", "20000", "none")], g[("v4", "0", "20000", "1")], g[("v4", "0", "20000", "2")]]
    rep["independent_replicates_4b_20k_d0"] = len(reps)
    rep["v4_20k_s1_vs_s2_score_identical_tasks"] = sum(reps[1][t] == reps[2][t] for t in ids)

    # Step 1.4-1.5: windows and task counts
    mc = meta_counts(set(ids))
    tw = mc.pop("_task_window", None)
    if tw is None and a.shard:
        sw, status = shard_windows(a.shard, set(ids))
        mc["shard_window_status"] = status
        if sw:
            sel = {k: v for k, v in sw.items() if v[1] in ("16384", "") and v[2] in ("trec_coarse", "")}
            tw = {k: v[0] for k, v in sel.items()}
            mc["trec_coarse_16k_windows (shard)"] = len(set(tw.values()))
            mc["used_windows (shard)"] = len({tw[t] for t in ids if t in tw})
            mc["used_tasks_per_window (shard)"] = sorted(Counter(tw[t] for t in ids if t in tw).values())
    rep["meta"] = mc
    n_avail = mc.get("trec_coarse_16k_tasks", 20)

    # Step 2: heterogeneity over the independent replicates
    n_rep = len(reps)
    ks = [sum(r[t] == 1.0 for r in reps) for t in ids]
    means = [sum(r[t] for r in reps) / n_rep for t in ids]
    rep["per_task"] = {anon[t]: {"fully_correct_of_3": k, "mean_score": round(m, 3)} for t, k, m in zip(ids, ks, means)}
    rep["never/always/mixed"] = (sum(k == 0 for k in ks), sum(k == n_rep for k in ks), sum(0 < k < n_rep for k in ks))

    def var_parts(vals):     # vals[i] = list of replicate values for task i
        tm = [sum(v) / len(v) for v in vals]
        gm = sum(tm) / len(tm)
        between = sum((m - gm) ** 2 for m in tm) / (len(tm) - 1)
        within = sum(sum((x - m) ** 2 for x in v) / (len(v) - 1) for v, m in zip(vals, tm)) / len(tm)
        return round(between, 4), round(within, 4)
    rep["variance_fc (between, within)"] = var_parts([[1.0 * (r[t] == 1.0) for r in reps] for t in ids])
    rep["variance_score (between, within)"] = var_parts([[r[t] for r in reps] for t in ids])
    v2d0 = g[("v2", "0", "20000", "none")]
    rep["v2_8b_d0_secondary"] = {"fully_correct": sum(v2d0[t] == 1.0 for t in ids),
                                 "tasks_fc_in_v2_and_ever_in_4b": sum(v2d0[t] == 1.0 and k > 0 for t, k in zip(ids, ks))}

    # Step 3: model fit
    ll, pa, pb, pm, kap = fit_beta(ks, n_rep)
    rep["beta_prior"] = {"a": round(pa, 3), "b": round(pb, 3), "mean": pm, "concentration": round(kap, 3), "loglik": round(ll, 3)}
    post = [(pa + k, pb + n_rep - k) for k in ks]
    fails = [[r[t] for r in reps if r[t] != 1.0] for t in ids]
    pooled = [x for f in fails for x in f] or [0.0]
    rep["pooled_failure_score_mean"] = round(sum(pooled) / len(pooled), 4)
    windows = None
    if tw:
        wmap = defaultdict(list)
        for i, t in enumerate(ids):
            wmap[tw.get(norm_id(t), "?")].append(i)
        windows = list(wmap.values())
    model = Model(post, (pa, pb), fails, pooled, windows)
    post_means = [x / (x + y) for x, y in post]
    tau, ratio = calibrate_tau(post_means, 2)
    rep["tau_for_1.5x_depth1_variance"] = (round(tau, 3), round(ratio, 3))

    deltas = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.5]
    Ns = sorted({n for n in (20, 40, 60, 100) if n <= n_avail} | ({n_avail} if n_avail > 20 else set()))
    seeds = (2, 4)
    rows = []

    def add(design, var_case, N, s, curves, eff_fc, eff_sc, runs0, runs1):
        lo_h, hi_h = gpu_hours(runs0, runs1)
        for test, curve in curves.items():
            m_fc, se = mde(curve, eff_fc, sims=sims)
            m_sc, _ = mde(curve, eff_sc, sims=sims)
            rows.append({"design": design, "test": test, "variance_case": var_case, "n_tasks": N, "seeds": s,
                         "sims": sims, "false_positive_rate": round(curve[0], 4),
                         "fpr_mc_se": round(math.sqrt(max(curve[0] * (1 - curve[0]), 1e-9) / sims), 4),
                         "mde_fc_points": "" if m_fc is None else round(m_fc, 1),
                         "mde_mc_se_points": "" if se is None else round(se, 1),
                         "mde_meanscore_points": "" if m_sc is None else round(m_sc, 1),
                         "max_effect_tested_fc_points": round(eff_fc[-1], 1),
                         "runs_depth0": runs0, "runs_depth1": runs1, "gpu_h_low": lo_h, "gpu_h_high": hi_h,
                         "power_curve": ";".join(f"{e:.1f}:{p:.3f}" for e, p in zip(eff_fc, curve))})
        print(f"[{time.time() - t0:7.1f}s] {design} {var_case} N={N} s={s}", flush=True)

    for N in Ns:
        for s in seeds:
            curves, ef, es = defaultdict(list), [], []
            for dl in deltas:
                res, e1, e2 = simulate_d1(model, N, s, dl, sims, rng, a.perms)
                for k, v in res.items():
                    curves[k].append(v)
                ef.append(e1); es.append(e2)
            add("D1", "base", N, s, curves, ef, es, 2 * N * s, 0)
            for case, tv in (("base", 0.0), ("depth1_var_1.5x", tau)):
                curves, ef, es = defaultdict(list), [], []
                for dl in deltas:
                    res, e1, e2 = simulate_d2(model, N, s, dl, sims, rng, a.perms, tau=tv)
                    for k, v in res.items():
                        curves[k].append(v)
                    ef.append(e1); es.append(e2)
                add("D2", case, N, s, curves, ef, es, 2 * N * s, 2 * N * s)
    if windows and len(windows) > 1:   # window-level resampling sensitivity, observed tasks only
        for s in seeds:
            curves, ef, es = defaultdict(list), [], []
            for dl in deltas:
                res, e1, e2 = simulate_d1(model, 20, s, dl, sims, rng, a.perms, window_resample=True)
                for k, v in res.items():
                    curves[k].append(v)
                ef.append(e1); es.append(e2)
            add("D1", "window_resample", 20, s, curves, ef, es, 40 * s, 0)
            curves, ef, es = defaultdict(list), [], []
            for dl in deltas:
                res, e1, e2 = simulate_d2(model, 20, s, dl, sims, rng, a.perms, window_resample=True)
                for k, v in res.items():
                    curves[k].append(v)
                ef.append(e1); es.append(e2)
            add("D2", "window_resample", 20, s, curves, ef, es, 40 * s, 40 * s)

    # Negative direction: power to detect a collapse of the treated arm (log-odds shift -8), N = 20
    rep["d1_power_negative_shift_-8"] = {}
    for s in seeds:
        res, e1, _ = simulate_d1(model, 20, s, -8.0, sims, rng, a.perms)
        rep["d1_power_negative_shift_-8"][f"N=20,s={s}"] = {"effect_fc_points": round(e1, 1),
                                                           **{k: round(v, 3) for k, v in res.items()}}

    with open(a.csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    rep["csv"] = os.path.relpath(a.csv, REPO)
    rep["runtime_s"] = round(time.time() - t0, 1)
    rep["settings"] = {"sims_per_cell": sims, "perms_meanscore": a.perms, "rng_seed": SEED, "deltas_logodds": deltas,
                       "Ns": Ns, "seeds": list(seeds)}
    print(json.dumps(rep, indent=1, default=str))


if __name__ == "__main__":
    main()
