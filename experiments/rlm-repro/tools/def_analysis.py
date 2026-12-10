"""Registered analysis of "Label definitions in the 4B prompt (DEF) at 131K" (docs/gap1-go-stop-rules.md, section of the
same name; registered in 2622e35). 0 GPU-h, no model call, no planner call (every new network connection is refused and
counted). Prints aggregates only: codes g0-g5, counts, shares and points; no context line, question, label name, plan,
reply or answer.

Data: the DEF kernel's output folder (--def-out: labelcheck/replies.jsonl, labelcheck/tokens.jsonl, env.json,
timings.json), the full-coverage replay (the 20 original sets per window set, tools/ha131_build.REPLIES), the stored plans
of version 33 (131K, 25 comparison tasks x 4 seeds) and version 32 (16K), d1 of Step A-131K (versions 11/12) and of
versions 27/28 (16K).
Order of the run (any failure: exit 2, nothing after it is computed):
  1. JSON check: every line of the DEF replies and tokens files, env.json, timings.json, the replay's replies file,
     version 33's results.jsonl and its 156 trajectory files, and version 32's results.jsonl parses as JSON;
  2. pins: PINNED (sha256 of parser 2, the definitions file, the stored plans of versions 32 and 33, the request record and
     list of DEF and the modules used); parser2.check_deps; the kernel that ran (env.json kernel_file) has the registered
     sha256; the DEF rows' keys are keys of the registered request list, once each;
  3. reproduction (before any test): HA-original with the registered parser = 1,276 of 2,000 comparison cells (63.8) and
     with parser 2 = 1,220 (61.0); d1 = 51 of 100 (51.0); 16K: registered parser 1,396 of 1,920, parser 2 1,528, d1 47 of
     96; else STOP (exit 2), no analysis;
  4. INCOMPLETE: fewer than 95% of the 10,160 K131 requests answered without error -> no decision (exit 0, no test);
  5. DEF labels read with parser 2 (intention to treat: unreadable items, error rows and missing rows are unknown); the
     registered executor (ha_execute of the built ha131-a runner) runs each stored plan on each of the 20 DEF sets; task
     score = mean fully correct over 20 sets x 4 seeds; T1 HA-DEF - HA-original (both parser 2), T2 HA-DEF - d1: exact
     two-sided paired sign-flip, unit = task (25; tools/stepa_analysis.exact_p); Holm over {T1, T2} at 0.05;
  6. DECISION GO iff (i) T1 rejected under Holm, (ii) T1's mean difference > 0, (iii) mean change >= 0 in at least 3 of
     the 4 C1 line sets (9, 8, 6, 2 tasks; tools/dep_unread_descr.clusters); else STOP. T2 does not change GO / STOP;
  7. descriptive (no test unless stated): per window set (131K, 16K) and parser: unknown lines, label accuracy, signed net
     error per code (sums over the 20 sets), E3-type share (lines wrong in >= 15 of 20 sets); per batching W0-W3
     comparison fully correct (mean of its 5 seeds); sets up / down / equal; per line set mean change; HA-DEF read with
     the registered parser against HA-original (registered parser); prompt and completion tokens per call, the tokenize
     counts (definitions prompt against the original prompt), seconds per request against the replay; 16K: HA-DEF,
     HA-original (parser 2) and d1 on S1's 24 comparison tasks (exact p, no Holm, no decision); count_one fully correct.
Guard: while RUN is False the script exits 3 before reading any file. The run file differs from the registered pre-run
file only in the line `RUN = False` -> `RUN = True` (both sha256 recorded).
Usage (from experiments/rlm-repro/; once, after the approval and the run):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/def_analysis.py --def-out <DEF output folder> \\
      --shards '../../../rlm-cache/shards19/data/*.parquet' --out outputs/def_analysis.txt
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, re, statistics, sys, tempfile
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
RUN = False
ALPHA = 0.05
KERNEL_SHA = "b06f494dc6b4015528f99cda7e2a6f083cc2b2937f182c29ce009cbb96960751"
PINNED = {  # registered with this file, 2026-12-10
    "tools/parser2.py": "142429cf3105b9dbeab114955e90ed42e15de7e5ac1013e5b6be272806b8e658",
    "kernel_labelcheck/sd_definitions.json": "965b4e404503555950bb36dfb974f120db5adc660ad39d0644cabb400f3fc7ee",
    "outputs/ha131/ha131/results.jsonl": "1aade5c0aeecf9fb979eb1173a0c81cf1d7fba8cbb01357afa241f75a2fb6511",
    "outputs/ha/ha/results.jsonl": "714ef7e9d622ec4e3729256070cfe3f6e0d1cb1bd68f1542eb9b36a4317c28c3",
    "outputs/labelcheck/fc/labelcheck/replies.jsonl": "fcd7aa499ec8ff12085f5f066795bd5f264a29efa476bbe81522db8e37a100b7",
    "outputs/labelcheck/fc/timings.json": "f87db5656af9831ea4271d8c9fe3db326b79e158dd34e40d694edd04f2847c0a",
    "tools/def_units.json": "e55ed258183e5c15263f27a6ce1dfb0e5b548a81ea3fbde367db6c27e5e61fe8",
    "kernel_labelcheck/def_spec.json": "034f9a615a4c5c39650fc61b3d804576d764d80330e5af8a9d6fad468bbbf879",
    "tools/parser2_k131.py": "1fd0da9b87dba8c878a477c2c1af09d982121edeb0cfe218499880703d147e44",
    "tools/mv_analysis.py": "b7824c1127cc1efe898be7eddce207167411f41994ac9dc9d3cd63e1db9408ec",
    "tools/ha_analysis.py": "23f542a4ebed0eb5ae93486335f84ea25c490b81a3f80c6bcbda2ad2e7c752a0",
    "tools/kb_analysis.py": "8323e605bf014120a30557809b260efcfcbc363e5ca103cb94a5ee783471e37f",
    "tools/dep_unread_descr.py": "a82be09fc4568568ea493a55b16c8c03f65a5f52200c9c6563ebbdfde3faf77d",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/w0_diff_descr.py": "3cab1b175089c4996e61a1191e1716673b132cc52258f7cfeeb4f50488aaaa43",
    "tools/ha131_analysis.py": "7fa4e3988ec798425c3bb0c27a2384a8672c7de5b36a209a99b0523cbbc35d82",
    "tools/ha131_build.py": "fda8585b9ba8024be0d47c88819cb9f04ba7dbf2bf5a382f4e9add3a06b42ec6",
    "tools/stepa_analysis.py": "8f9993b9696bb75b2d519326a267e0d8620a22d5171b5424f0269e57d5f0a487",
    "tools/label_check_analysis.py": "25e054ebdba6605a328df7617abe3307d9d5565229723e49b8470158d27634b2",
    "tools/ads_sim.py": "ce3ca269a26246945a74f694f7c40b79f6c35a32f72df81f1f1fed9ae7c64cf8",
    "kernel/run_rlm.py": "a54e461d0b7376dea4a17b0f63679344bc5e1f4b34575e00a1023fd237479241",
}
REF = {"k131_reg": 1276, "k131_p2": 1220, "d1_131": 51, "s1_reg": 1396, "s1_p2": 1528, "d1_16": 47}
TESTS = ("T1 HA-DEF - HA-original (parser 2; 131K, 25 comparison)", "T2 HA-DEF - d1 (131K, 25 comparison)")
LINE_SETS = [9, 8, 6, 2]
COMPLETE = 0.95
SYS_MIN = 15
COMPARISON = ("compare_two", "argmax", "argmin")
SEEDS = ("1", "2", "3", "4")
CALLS = {"n": 0}


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def block_network():
    import socket

    def refuse(self, *a, **kw):
        CALLS["n"] += 1
        raise OSError("network blocked by def_analysis")
    socket.socket.connect = refuse
    socket.socket.connect_ex = refuse


# ---------------------------------------------------------------- pure functions (tests: tools/test_def.py)
def json_check(paths):
    n = 0
    for p in paths:
        with open(p) as f:
            for i, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    json.loads(line)
                except ValueError:
                    raise Fail(f"JSON check: line {i} of {os.path.basename(p)} is not valid JSON")
                n += 1
    return n


def answered_share(rows, keys):
    """Share of the listed keys with a row without error (a missing row counts as not answered)."""
    ok = {r["key"] for r in rows if r.get("error") is None and r.get("reply") is not None}
    return sum(k in ok for k in keys) / len(keys)


def full_sets(sets, units):
    """{(way, seed): {unit: label}} completed with None for every unit without a row (intention to treat)."""
    return {k: {**{u: None for u in units}, **v} for k, v in sets.items()}


def line_set_changes(groups, new_m, old_m):
    return [(len(g), sum(new_m[t] - old_m[t] for t in g) / len(g)) for g in groups]


def decide(res, holm, changes, alpha=ALPHA):
    """GO iff T1 rejected under Holm over {T1, T2}, T1 mean difference > 0, and >= 3 of the 4 line sets with mean change
    >= 0. Returns (decision, reasons, rejected)."""
    if set(res) != set(TESTS):
        raise Fail("the Holm family is exactly {T1, T2}")
    if len(changes) != 4:
        raise Fail("4 line sets required")
    rej = holm({k: v["p"] for k, v in res.items()}, alpha)
    up = sum(c >= 0 for _, c in changes)
    ok = [rej[TESTS[0]], res[TESTS[0]]["effect"] > 0, up >= 3]
    why = [f"(i) T1 rejected under Holm: {ok[0]}", f"(ii) T1 mean difference > 0: {ok[1]}",
           f"(iii) line sets with mean change >= 0: {up} of 4 (need 3): {ok[2]}"]
    return ("GO" if all(ok) else "STOP"), why, rej


def wrong_counts(sets, lines, gold):
    """Per line (window, index): number of sets whose label differs from gold (unknown counts as wrong)."""
    out = Counter()
    for lab in sets:
        for w in lines:
            for i, (u, g) in enumerate(zip(lines[w], gold[w])):
                lb = lab[u]
                out[(w, i)] += lb is None or lb.lower() != g
    return out


def label_summary(sets, lines, gold, L, w0d):
    tot = Counter()
    for lab in sets:
        for i, v in w0d.code_stats(lab, lines, gold, L).items():
            for f in ("net", "correct", "unknown", "gold"):
                tot[(i, f)] += v[f]
    n = sum(tot[(i, "gold")] for i in range(len(L)))
    unk = sum(tot[(i, "unknown")] for i in range(len(L)))
    cor = sum(tot[(i, "correct")] for i in range(len(L)))
    w = wrong_counts(sets, lines, gold)
    n_lines = sum(len(v) for v in lines.values())
    sysn = sum(c >= SYS_MIN for c in w.values())
    return (f"unknown lines {unk} of {n} ({100 * unk / n:.2f}%); label accuracy {cor} ({100 * cor / n:.2f}%); net error per "
            f"code: " + " ".join(f"g{i} {tot[(i, 'net')]:+d}" for i in range(len(L)))
            + f"; lines wrong in >= {SYS_MIN} of {len(sets)} sets: {sysn} of {n_lines} ({100 * sysn / n_lines:.2f}%)")


def token_summary(def_rows, tok_rows, replay_rows, prefix):
    """Means per call (rows whose key starts with prefix): DEF prompt / completion tokens, tokenize counts (definitions
    against original prompt), the replay's completion tokens."""
    def mean(xs):
        xs = [x for x in xs if x is not None]
        return (round(statistics.mean(xs), 2), len(xs)) if xs else (None, 0)
    d = [r for r in def_rows if r["key"].startswith(prefix)]
    t = [r for r in tok_rows if r["key"].startswith(prefix) and r.get("error") is None]
    rp = [r for r in replay_rows if r["key"].startswith(prefix)]
    dp, dc = mean(r.get("prompt_tokens") for r in d), mean(r.get("completion_tokens") for r in d)
    tdef, tr1 = mean(r["def_prompt_tokens"] for r in t), mean(r["r1_prompt_tokens"] for r in t)
    rc = mean(r.get("completion_tokens") for r in rp)
    ratio = None if not tdef[0] or not tr1[0] else round(tdef[0] / tr1[0], 3)
    return (f"{prefix}: DEF prompt tokens per call {dp[0]} (n {dp[1]}), completion {dc[0]} (n {dc[1]}); tokenize: "
            f"definitions prompt {tdef[0]} against original prompt {tr1[0]} (n {tdef[1]}; ratio {ratio}; "
            f"tokenize errors {sum(1 for r in tok_rows if r['key'].startswith(prefix) and r.get('error') is not None)}); "
            f"replay completion tokens per call {rc[0]} (n {rc[1]})")


def secs_per_request(timings, prefix):
    rows = [x for x in timings if x.get("stage", "").lower().startswith(prefix.lower() + "_w") and x.get("sent")]
    return None if not rows else round(sum(x["secs"] for x in rows) / sum(x["sent"] for x in rows), 4)


# ---------------------------------------------------------------- real data
def check_pinned():
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")


def setup(shards):
    """Modules, replay data, runner, tasks and the reproduced original sets (131K and 16K)."""
    M = {n: load(n, os.path.join(HERE, f"{n}.py")) for n in (
        "parser2", "ha131_build", "ha131_analysis", "stepa_analysis", "label_check_analysis", "ads_sim", "mv_analysis",
        "w0_diff_descr", "dep_unread_descr", "ha_analysis", "kb_analysis", "parser2_k131")}
    p2, hb, an, sa, mv = M["parser2"], M["ha131_build"], M["ha131_analysis"], M["stepa_analysis"], M["mv_analysis"]
    try:
        p2.check_deps()
        hb.check_pinned()
        B, L, K, rows = hb.k131(shards)
        text_rt = hb.build_text("ha131-a", shards)
    except Exception as e:
        raise Fail(f"setup: {type(e).__name__}: {e}")
    sfa, st, classify = p2.rule_modules()
    sra = B["sra"]
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "ha131_runner.py")
        open(p, "w").write(text_rt)
        hr = load("ha131_runner", p)
    order = [(f"W{w}", s) for w, s in M["ads_sim"].REPLY_ORDER]
    parsers = {"registered": lambda r, n: sfa.parse_r1(r, n, L, st.parse_label),
               "parser2": lambda r, n: p2.parse2(r, n, L, sfa, st, classify)}
    E = {"M": M, "B": B, "L": L, "rows": rows, "sra": sra, "hr": hr, "order": order, "parsers": parsers}
    # 131K tasks
    kinds = hb.task_kinds(rows, L, sra)
    t39 = [t for t in sorted(rows) if kinds[t][0] in COMPARISON + ("count_one",)]
    E["comp"] = [t for t in t39 if kinds[t][0] in COMPARISON and kinds[t][1]]
    E["c1"] = [t for t in t39 if kinds[t][0] == "count_one"]
    E["by131"] = {(str(x["task_id"]), str(x["seed"])): x for x in map(json.loads, open(os.path.join(ROOT, M["parser2_k131"].HA131_DIR, "results.jsonl")))}
    E["texts131"] = {t: rows[t]["context_window_text"] for t in t39}
    E["gold131"] = {t: {"answer": str(rows[t]["answer"]), "answer_type": rows[t]["answer_type"]} for t in t39}
    E["win131"] = hb.k131_windows(rows)
    d1 = {}
    for f in an.D1_FILES:
        d1.update(sa.read(os.path.join(ROOT, f), "1", "lib")[0])
    E["m_d1_131"] = an.d1_task_means(d1, E["comp"])
    E["d1_131_cells"] = sum(d1[(t, s)]["score"] == 1.0 for t in E["comp"] for s in SEEDS)
    # 16K tasks (as tools/mv_analysis.run)
    import pyarrow.parquet as pq
    plans = [json.loads(l) for l in open(os.path.join(ROOT, an.S1_PLANS))]
    tasks16 = sorted({str(x["task_id"]) for x in plans})
    shard = sra.load_shards(shards)[M["kb_analysis"].SHARD]
    rows16 = {f"oolong_{x['id']}": x for x in pq.read_table(
        shard, columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
                        "task", "answer_type", "answer"],
        filters=[("id", "in", [int(t.split("_")[1]) for t in tasks16])]).to_pylist()}
    E["win16"], win16_lab = {}, {}
    for t in tasks16:
        E["win16"].setdefault(rows16[t]["context_window_id"], rows16[t]["context_window_text"])
        win16_lab.setdefault(rows16[t]["context_window_id"], rows16[t]["context_window_text_with_labels"])
    E["by16"] = {(str(x["task_id"]), str(x["seed"])): x for x in plans}
    E["texts16"] = {t: rows16[t]["context_window_text"] for t in tasks16}
    E["gold16"] = {t: {"answer": str(rows16[t]["answer"]), "answer_type": rows16[t]["answer_type"]} for t in tasks16}
    rules16 = {t: sra.scope_rule(rows16[t]["question"], rows16[t]["task"], rows16[t]["answer_type"], L) for t in tasks16}
    E["comp16"] = [t for t in tasks16 if rules16[t]["kind"] in COMPARISON]
    E["c1_16"] = [t for t in tasks16 if rules16[t]["kind"] == "count_one"]
    d1_16 = {}
    for f in M["ha_analysis"].KB_FILES:
        d1_16.update(sa.read(os.path.join(ROOT, f), "1", "lib")[0])
    E["m_d1_16"] = an.d1_task_means(d1_16, E["comp16"])
    E["d1_16_cells"] = sum(d1_16[(t, s)]["score"] == 1.0 for t in E["comp16"] for s in SEEDS)
    win131_lab = {}
    for t in sorted(rows):
        win131_lab.setdefault(rows[t]["context_window_id"], rows[t]["context_window_text_with_labels"])
    E["gold_lines"] = {"K131": {w: [g.lower() for d, u, q, g in sra.parse_lines(win131_lab[w], True)] for w in sorted(E["win131"])},
                       "S1": {w: [g.lower() for d, u, q, g in sra.parse_lines(win16_lab[w], True)] for w in sorted(E["win16"])}}
    # C1 line sets of the 25 comparison tasks
    info = {}
    for t in E["comp"]:
        x = rows[t]
        rule = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        pl = sra.parse_lines(x["context_window_text_with_labels"], True)
        info[t] = (x["context_window_id"], frozenset(i for i, (d, u, q, g) in enumerate(pl) if sra.in_scope(rule, d, u)))
    groups, _ = M["dep_unread_descr"].clusters(info)
    E["groups"] = sorted(groups, key=lambda g: (-len(g), g[0]))
    if [len(g) for g in E["groups"]] != LINE_SETS:
        raise Fail(f"self-check: line sets {[len(g) for g in E['groups']]} (registered {LINE_SETS})")
    return E


def read_sets(E, S, lines_iter, parser):
    """The 20 sets of S (REPLY_ORDER) from reply rows (json text) keyed as the replay, read with the named parser."""
    B, M = E["B"], E["M"]
    req = {x["key"]: x for x in B["req"] if x["arm"].startswith(S + "_")}
    lines = [l for l in lines_iter if json.loads(l)["key"] in req]
    sets = M["parser2_k131"].reread(lines, req, lambda x: len(x["units"]), E["parsers"][parser])
    full = full_sets({k: sets.get(k, {}) for k in E["order"]}, B["sets"][S]["units"])
    return [full[k] for k in E["order"]]


def scores(E, S, sets):
    hb, an = E["M"]["ha131_build"], E["M"]["ha131_analysis"]
    if S == "K131":
        codes = [hb.window_codes(E["B"], "K131", lab, E["win131"]) for lab in sets]
        return an.set_scores_of(E["by131"], E["texts131"], E["gold131"], E["L"], E["hr"], codes)
    codes = [hb.window_codes(E["B"], "S1", lab, E["win16"]) for lab in sets]
    return an.set_scores_of(E["by16"], E["texts16"], E["gold16"], E["L"], E["hr"], codes)


def cells(ss, tasks):
    return sum(v == 1.0 for t in tasks for s in SEEDS for v in ss[(t, s)])


def reproduce(E):
    """Original sets read with both parsers, set scores and the registered reproduction counts (Fail if they differ)."""
    replay = open(os.path.join(ROOT, E["M"]["ha131_build"].REPLIES)).read().splitlines()
    O = {}
    for S in ("K131", "S1"):
        for p in ("registered", "parser2"):
            sets = read_sets(E, S, replay, p)
            O[(S, p)] = (sets, scores(E, S, sets))
    hb = E["M"]["ha131_build"]
    if O[("K131", "registered")][0] != [hb.set_labels(E["B"], "K131", w, s) for w, s in E["order"]]:
        raise Fail("self-check: the registered re-read differs from the stored K131 sets")
    got = {"k131_reg": cells(O[("K131", "registered")][1], E["comp"]), "k131_p2": cells(O[("K131", "parser2")][1], E["comp"]),
           "d1_131": E["d1_131_cells"], "s1_reg": cells(O[("S1", "registered")][1], E["comp16"]),
           "s1_p2": cells(O[("S1", "parser2")][1], E["comp16"]), "d1_16": E["d1_16_cells"]}
    if got != REF:
        raise Fail(f"reproduction failed: {got} (registered {REF}): STOP, no analysis")
    return O, got, replay


def run(a):
    block_network()
    d = a.def_out
    paths = {"replies": os.path.join(d, "labelcheck", "replies.jsonl"), "tokens": os.path.join(d, "labelcheck", "tokens.jsonl"),
             "env": os.path.join(d, "env.json"), "timings": os.path.join(d, "timings.json")}
    p2k = load("parser2_k131", os.path.join(HERE, "parser2_k131.py"))
    traj = sorted(glob.glob(os.path.join(ROOT, p2k.HA131_DIR, "trajectories", "*", "*.jsonl")))
    if len(traj) != 156:
        raise Fail(f"JSON check: {len(traj)} trajectory files (156 expected)")
    n_json = json_check([paths["replies"], paths["tokens"], os.path.join(ROOT, "outputs/labelcheck/fc/labelcheck/replies.jsonl"),
                         os.path.join(ROOT, p2k.HA131_DIR, "results.jsonl"), os.path.join(ROOT, "outputs/ha/ha/results.jsonl")] + traj)
    env, timings = json.load(open(paths["env"])), json.load(open(paths["timings"]))
    n_json += 2
    check_pinned()
    if (env.get("kernel_file") or {}).get("sha256") != KERNEL_SHA:
        raise Fail("the kernel that ran does not have the registered sha256")
    spec = json.load(open(os.path.join(ROOT, "kernel_labelcheck", "def_spec.json")))
    keys = [x["key"] for x in spec["requests"]]
    keyset = set(keys)
    rows = [json.loads(l) for l in open(paths["replies"]) if l.strip()]
    if any(r["key"] not in keyset for r in rows) or len({r["key"] for r in rows}) != len(rows):
        raise Fail("DEF rows with a key outside the request list, or twice")
    E = setup(a.shards)
    req = {x["key"]: x for x in E["B"]["req"]}
    if any(tuple(req[x["key"]]["units"]) != tuple(x["units"]) for x in spec["requests"]):
        raise Fail("DEF request units differ from the replay's")
    O, got, replay = reproduce(E)
    out = ["Label definitions in the 4B prompt (DEF) at 131K", "", "## Checks",
           f"JSON: {n_json} lines and files valid; pins passed; kernel sha256 as registered; {len(rows)} DEF rows, keys in "
           f"the request list once each",
           f"reproduction: HA-original 131K registered parser {got['k131_reg']} of 2000 ({got['k131_reg'] / 20:.4f}), parser 2 "
           f"{got['k131_p2']} ({got['k131_p2'] / 20:.4f}); d1 {got['d1_131']} of 100; 16K registered {got['s1_reg']} of 1920, "
           f"parser 2 {got['s1_p2']}, d1 {got['d1_16']} of 96: passed"]
    k131_keys = [k for k in keys if k.startswith("K131_")]
    share = answered_share(rows, k131_keys)
    out.append(f"K131 requests answered without error: {100 * share:.2f}% of {len(k131_keys)} (rule: >= 95%)")
    if share < COMPLETE:
        out.append("RESULT INCOMPLETE: fewer than 95% of the K131 requests answered; no decision, no test")
        return "\n".join(out)
    M, sa, mv, lca = E["M"], E["M"]["stepa_analysis"], E["M"]["mv_analysis"], E["M"]["label_check_analysis"]
    dlines = open(paths["replies"]).read().splitlines()
    N = {}
    for S in ("K131", "S1"):
        for p in ("registered", "parser2"):
            sets = read_sets(E, S, dlines, p)
            N[(S, p)] = (sets, scores(E, S, sets))
    comp = E["comp"]
    m_new = mv.task_means(N[("K131", "parser2")][1], comp)
    m_old = mv.task_means(O[("K131", "parser2")][1], comp)
    res = {TESTS[0]: mv.compare(m_new, m_old, comp, sa), TESTS[1]: mv.compare(m_new, E["m_d1_131"], comp, sa)}
    changes = line_set_changes(E["groups"], m_new, m_old)
    dec, why, rej = decide(res, lca.holm, changes)
    adj = mv.holm_adjusted({k: v["p"] for k, v in res.items()})
    out += ["", "## Tests (exact paired sign-flip, unit = task; Holm over {T1, T2} at 0.05)",
            f"HA-DEF (parser 2) {100 * float(sum(m_new.values()) / len(comp)):.4f}; HA-original (parser 2) "
            f"{100 * float(sum(m_old.values()) / len(comp)):.4f}; d1 {100 * float(sum(E['m_d1_131'].values()) / len(comp)):.4f}"]
    for k, v in res.items():
        out.append(f"{k}: {v['effect_points']:+.4f} points (= {v['effect']}); {v['up']} up / {v['down']} down / {v['tied']} "
                   f"tied; exact p = {v['p']:.6f} (unit {v['unit']}); Holm-adjusted p = {adj[k]:.6f}; Holm rejected {rej[k]}")
    out.append("line sets (tasks: mean change of the task score, points): "
               + "; ".join(f"{n} tasks: {100 * float(c):+.4f}" for n, c in changes))
    out += [f"   {w}" for w in why]
    out.append(f"DECISION {dec}")
    # descriptive
    out += ["", "## Descriptive (registered, no decision)"]
    w0d = M["w0_diff_descr"]
    for S in ("K131", "S1"):
        X = E["B"]["sets"][S]
        for p in ("parser2", "registered"):
            out.append(f"{S} labels, {p}: original: " + label_summary(O[(S, p)][0], X["lines"], E["gold_lines"][S], E["L"], w0d))
            out.append(f"{S} labels, {p}: DEF: " + label_summary(N[(S, p)][0], X["lines"], E["gold_lines"][S], E["L"], w0d))
    ss_new, ss_old = N[("K131", "parser2")][1], O[("K131", "parser2")][1]
    per_new = [sum(ss_new[(t, s)][i] == 1.0 for t in comp for s in SEEDS) for i in range(len(E["order"]))]
    per_old = [sum(ss_old[(t, s)][i] == 1.0 for t in comp for s in SEEDS) for i in range(len(E["order"]))]
    for W in ("W0", "W1", "W2", "W3"):
        idx = [i for i, k in enumerate(E["order"]) if k[0] == W]
        out.append(f"131K batching {W} (parser 2; mean of its {len(idx)} seeds, comparison fully correct of 100): original "
                   f"{sum(per_old[i] for i in idx) / len(idx):.2f}, DEF {sum(per_new[i] for i in idx) / len(idx):.2f}")
    out.append(f"131K sets (comparison of 100) up / down / equal: {sum(b > a_ for a_, b in zip(per_old, per_new))} / "
               f"{sum(b < a_ for a_, b in zip(per_old, per_new))} / {sum(b == a_ for a_, b in zip(per_old, per_new))}")
    r_new = mv.task_means(N[("K131", "registered")][1], comp)
    r_old = mv.task_means(O[("K131", "registered")][1], comp)
    v = mv.compare(r_new, r_old, comp, sa)
    out.append(f"registered parser, 131K: HA-DEF {100 * float(sum(r_new.values()) / len(comp)):.4f} against HA-original "
               f"{100 * float(sum(r_old.values()) / len(comp)):.4f}: {v['effect_points']:+.4f} points; {v['up']} / {v['down']} / "
               f"{v['tied']}; exact p = {v['p']:.6f} (no Holm, no decision)")
    c16 = E["comp16"]
    n16, o16 = mv.task_means(N[("S1", "parser2")][1], c16), mv.task_means(O[("S1", "parser2")][1], c16)
    v1, v2 = mv.compare(n16, o16, c16, sa), mv.compare(n16, E["m_d1_16"], c16, sa)
    out.append(f"16K (S1, 24 comparison, parser 2; descriptive only): HA-DEF {100 * float(sum(n16.values()) / len(c16)):.4f}, "
               f"HA-original {100 * float(sum(o16.values()) / len(c16)):.4f}, d1 {100 * float(sum(E['m_d1_16'].values()) / len(c16)):.4f}; "
               f"HA-DEF - HA-original {v1['effect_points']:+.4f} ({v1['up']} / {v1['down']} / {v1['tied']}; exact p {v1['p']:.6f}); "
               f"HA-DEF - d1 {v2['effect_points']:+.4f} ({v2['up']} / {v2['down']} / {v2['tied']}; exact p {v2['p']:.6f})")
    for S, c1 in (("K131", E["c1"]), ("S1", E["c1_16"])):
        o, n = cells(O[(S, "parser2")][1], c1), cells(N[(S, "parser2")][1], c1)
        out.append(f"{S} count_one fully correct (parser 2, of {4 * 20 * len(c1)}): original {o}, DEF {n}")
    tok = [json.loads(l) for l in open(paths["tokens"]) if l.strip()]
    rrows = [json.loads(l) for l in replay]
    rt = json.load(open(os.path.join(ROOT, "outputs/labelcheck/fc/timings.json")))
    for S in ("K131", "S1"):
        out.append("tokens " + token_summary(rows, tok, rrows, S + "_"))
        out.append(f"seconds per request {S}: DEF {secs_per_request(timings, S)}, replay {secs_per_request(rt, S)}")
    out.append(f"model or network calls made by this analysis: {CALLS['n']}")
    text = "\n".join(out)
    hits = E["sra"].output_scan(text, set(E["L"]), E["B"]["questions"])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--def-out", required=True)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if not RUN:
        print("NOT APPROVED: RUN is False; nothing is read or computed", file=sys.stderr)
        return 3
    if a.out and os.path.exists(a.out):
        print("FAIL: output exists", file=sys.stderr)
        return 2
    try:
        text = run(a)
    except Exception as e:  # Fail of this file or of a loaded module
        if type(e).__name__ != "Fail":
            raise
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
