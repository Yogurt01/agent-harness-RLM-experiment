"""Coverage measure v2 (docs/coverage-metric-v2.md): which parts of the context entered a prompt of the root (through
shown REPL output) or of a sub-call. General for every benchmark; offline, stored runs only. Writes aggregates only (no
context, question, label name, answer, prompt, reply or code text).

Definition (fixed in docs/coverage-metric-v2.md before any count):
  T(s)      = light un-escape (\\\\ -> \\, then \\n, \\t -> space, \\' -> ', \\" -> "), lower case, whitespace runs -> one space.
  units     = the context's non-empty lines after T ("line mode") if there are >= LINE_MIN_UNITS of them and none holds more
              than LINE_MAX_SHARE of the non-space characters; otherwise consecutive blocks of BLOCK characters of T(context)
              ("block mode"). C = the units joined by one space; each unit has a span in C.
  texts     = at a check in turn t: the prompts of the completed sub-calls of turns <= t and the shown output (stdout and
              stderr, cut at 20,000 characters, tools/cf_failure.shown) of turns < t. End of run: t = last turn.
  alignment = per text E = T(text): every K-character substring of E that occurs in C is placed at one position of C: the
              position that continues the previous placed substring of E if there is one, else the only position, else
              the first position not yet used by E. The K characters at that position are marked. A text that holds a
              repeated part k times marks k copies; a part re-read in another text marks the same copies again (no
              double count).
  read unit = a unit with >= READ_SHARE of its non-space characters marked by any text.
  coverage  = read units / units.
  scanned   = a code block of turns <= t searches the whole unsliced context (tools/cqd1_analysis.whole_scan); reported
              separately, never counted as read.
Pass rule (registered in docs/coverage-metric-v2.md and committed before the run): R1 every synthetic case within
TOL of its known coverage, and its scanned flag as built; R2 the 38 B1' runs of results/cf-failure-analysis.md A6 (S1 line
coverage >= 0.90 at the first answer) all have coverage >= 0.85 at that answer.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/coverage_v2.py --shards '<glob>' --data <LongBench data.json> \\
      --raw ../../../analysis-raw --out outputs/coverage_v2.json [--synthetic-only]
"""
import argparse, bisect, collections, itertools, glob, hashlib, importlib.machinery, importlib.util, json, os, random, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
K, READ_SHARE, BLOCK, LINE_MIN_UNITS, LINE_MAX_SHARE = 24, 0.5, 200, 20, 0.05
# Revision v2.1 (2026-12-23, the one revision allowed after the registered v2.0 FAILED R2; deviation in
# docs/coverage-metric-v2.md): a unit is read when at least READ_MIN_CHARS of its non-space characters (all of them if it
# has fewer) are marked. v2.0 (READ_SHARE of the unit) is kept for the record (--version 2.0).
READ_MIN_CHARS = 20
VERSION = "2.1"
SYN_SEED_B = 20261224
TOL, R2_MIN, R2_LINE, R2_RUNS = 0.02, 0.85, 0.90, 38
SYN_SEED = 20261223
TRUNC = 20000


def mod(name):
    loader = importlib.machinery.SourceFileLoader("m_" + name.replace(".py", "").replace("/", "_"), os.path.join(HERE, name))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(m)
    return m


# ------------------------------------------------------------------ the measure
_WS = re.compile(r"\s+")


def T(s):
    s = (s or "").replace("\\\\", "\\").replace("\\n", " ").replace("\\t", " ").replace("\\'", "'").replace('\\"', '"')
    return _WS.sub(" ", s.lower()).strip()


def nonspace(s):
    return len(s) - s.count(" ")


class Ctx:
    """Units, the joined text C, unit spans and the K-substring index of one context."""

    def __init__(self, ctx):
        lines = [u for u in (T(x) for x in (ctx or "").split("\n")) if u]
        tot = sum(nonspace(u) for u in lines) or 1
        if len(lines) >= LINE_MIN_UNITS and max(nonspace(u) for u in lines) <= LINE_MAX_SHARE * tot:
            self.mode, units = "line", lines
            self.C = " ".join(units)
            self.spans, p = [], 0
            for u in units:
                self.spans.append((p, p + len(u)))
                p += len(u) + 1
        else:
            self.mode = "block"
            self.C = T(ctx)
            self.spans = [(i, min(i + BLOCK, len(self.C))) for i in range(0, len(self.C), BLOCK)]
        self.ns = [nonspace(self.C[a:b]) for a, b in self.spans]
        self.nsmask = int.from_bytes(bytes(ch != " " for ch in self.C), "big")
        self.idx = collections.defaultdict(list)
        for i in range(len(self.C) - K + 1):
            self.idx[self.C[i:i + K]].append(i)

    def mark(self, texts):
        m = bytearray(len(self.C))
        for t in texts:
            E = T(t)
            used, prev = set(), None
            for i in range(len(E) - K + 1):
                pos = self.idx.get(E[i:i + K])
                if not pos:
                    prev = None
                    continue
                p = None
                if prev is not None:
                    j = bisect.bisect_left(pos, prev + 1)
                    if j < len(pos) and pos[j] == prev + 1:
                        p = prev + 1
                if p is None:
                    if len(pos) == 1:
                        p = pos[0]
                    else:
                        p = next((x for x in pos if x not in used), pos[0])
                used.add(p)
                m[p:p + K] = b"\x01" * K
                prev = p
        return m

    def coverage(self, texts, version=None):
        n = len(self.C)
        m = (int.from_bytes(bytes(self.mark(texts)), "big") & self.nsmask).to_bytes(n, "big") if n else b""
        cs = [0, *itertools.accumulate(m)]
        v = version or VERSION
        need = (lambda k: READ_SHARE * k) if v == "2.0" else (lambda k: min(READ_MIN_CHARS, k))
        read = sum(1 for (a, b), k in zip(self.spans, self.ns) if k and cs[b] - cs[a] >= need(k))
        units = sum(1 for k in self.ns if k)
        tot = sum(self.ns)
        return {"coverage": read / units if units else 0.0, "units": units, "read": read, "mode": self.mode,
                "char_share": (cs[-1] / tot) if tot else 0.0}  # reporting only (not the measure)


def shown(b):
    s = ""
    if b.get("stdout"):
        s += "\n" + b["stdout"]
    if b.get("stderr"):
        s += "\n" + b["stderr"]
    return s[:TRUNC]


def texts_at(turns, t):
    prompts = [c["prompt"] for u in turns[:t] for b in u["blocks"] for c in b["calls"]]
    outputs = [shown(b) for u in turns[:t - 1] for b in u["blocks"]]
    return prompts, outputs


def measure(cx, turns, t, ca, version=None):
    p, o = texts_at(turns, t)
    r = cx.coverage(p + o, version)
    r["scanned"] = any(ca.whole_scan(b["code"]) for u in turns[:t] for b in u["blocks"])
    return r


# ------------------------------------------------------------------ R1: synthetic traces with known coverage
WORDS = ("amber basin cedar delta ember fjord grove harbor island jetty kettle lagoon meadow nectar orchid pebble quarry "
         "raven summit thicket upland valley willow yonder zephyr anchor bramble copper dune falcon granite hollow ivory "
         "juniper kestrel lantern marble nimbus oyster prairie quill ridge saffron tundra umber violet walnut").split()


def syn_lines(rng, n, kind):
    if kind == "record":
        return [f"entry {i:05d} | {' '.join(rng.choice(WORDS) for _ in range(8))} | value {rng.randint(0, 99999)}" for i in range(n)]
    if kind == "code":
        out = []
        for i in range(n):
            r = rng.random()
            out.append("}" if r < 0.1 else f"    v{i}_{rng.choice(WORDS)} = {rng.choice(WORDS)}_{rng.randint(0, 999)}({rng.choice(WORDS)})")
        return out
    raise ValueError(kind)


def turn(blocks):
    return {"blocks": blocks, "final": None}


def blk(stdout="", calls=(), code="print(x)"):
    return {"code": code, "stdout": stdout, "stderr": "", "calls": [{"prompt": p, "reply": "", "out_tok": 0} for p in calls], "content": None}


def synthetic(seed=SYN_SEED):
    """Cases (context, turns, check turn, known coverage, scanned flag). Known = share of units placed in a prompt or a
    shown output by construction (whole units only)."""
    rng = random.Random(seed)
    cases = {}
    L = syn_lines(rng, 200, "record")
    ctx = "\n".join(L)
    # 1. short reads: one line per print, lines 0..59, over three turns
    t1 = [turn([blk("\n".join([L[i]])) for i in range(0, 20)]), turn([blk(L[i]) for i in range(20, 40)]),
          turn([blk(L[i]) for i in range(40, 60)]), turn([])]
    cases["short_line_prints"] = (ctx, t1, 4, 60 / 200, False)
    # 2. one large block print of lines 30..149
    cases["large_block_print"] = (ctx, [turn([blk("\n".join(L[30:150]))]), turn([])], 2, 120 / 200, False)
    # 3. one sub-call per line, lines 100..149, with an instruction around each line
    calls = [f"Classify the following record. Record: {L[i]} Answer briefly." for i in range(100, 150)]
    cases["subcall_per_line"] = (ctx, [turn([blk("", calls)]), turn([])], 1, 50 / 200, False)
    # 4. batched sub-calls: 10 lines per prompt, lines 0..179, in two blocks
    b1 = [f"Here are records:\n" + "\n".join(L[i:i + 10]) + "\nList the values." for i in range(0, 90, 10)]
    b2 = [f"Records:\n" + "\n".join(L[i:i + 10]) for i in range(90, 180, 10)]
    cases["batched_subcalls"] = (ctx, [turn([blk("", b1), blk("", b2)]), turn([])], 1, 180 / 200, False)
    # 5. code-only scan: regex over the whole context, only a count printed
    cases["code_only_scan"] = (ctx, [turn([blk("37", code="import re\nn = len(re.findall(r'entry', context))\nprint(n)")]), turn([])],
                               2, 0.0, True)
    # 6. a block printed twice (no double count) and a context with a repeated block read in one text
    cases["same_block_twice"] = (ctx, [turn([blk("\n".join(L[0:40]))]), turn([blk("\n".join(L[0:40]))]), turn([])], 3, 40 / 200, False)
    R = L[:100] + L[:20] + L[120:200]  # lines 100..119 repeat lines 0..19
    cases["repeated_lines_one_text"] = ("\n".join(R), [turn([blk("\n".join(R[0:140]))]), turn([])], 2, 140 / 200, False)
    # the repeated copy (lines 100..119) re-read with unique neighbours in a second text: lines 95..124
    cases["repeated_lines_anchored"] = ("\n".join(R), [turn([blk("\n".join(R[0:20]))]), turn([blk("\n".join(R[95:125]))]), turn([])],
                                        3, 50 / 200, False)
    # 7. a printed Python list of lines (repr), lines 60..89
    cases["repr_list_print"] = (ctx, [turn([blk(repr(L[60:90]))]), turn([])], 2, 30 / 200, False)
    # 8. shown-output cut: a print of 600 lines, only the first 20,000 characters are shown
    L2 = syn_lines(rng, 600, "record")
    s = "\n" + "\n".join(L2)
    shown_lines = sum(1 for i in range(600) if len("\n" + "\n".join(L2[:i + 1])) <= TRUNC)
    cases["output_cut_20000"] = ("\n".join(L2), [turn([blk("\n".join(L2))]), turn([])], 2, shown_lines / 600, False)
    # 9. code context with short lines: lines 0..79 of 200 printed
    C2 = syn_lines(rng, 200, "code")
    cases["code_lines_block"] = ("\n".join(C2), [turn([blk("\n".join(C2[0:80]))]), turn([])], 2, 80 / 200, False)
    # 10. block mode: a context without line breaks (one 20,000-character line), characters 0..4,999 printed
    one = " ".join(rng.choice(WORDS) for _ in range(4000))
    T1 = T(one)
    cut = (5000 // BLOCK) * BLOCK
    cases["block_mode_no_lines"] = (one, [turn([blk(T1[:cut])]), turn([])], 2,
                                    (cut // BLOCK) / ((len(T1) + BLOCK - 1) // BLOCK), False)
    # 11. identical filler lines and one unique line (S-NIAH-like): print the unique line and 50 filler lines
    F = ["the quick brown fox jumps over a lazy dog near the river bank"] * 300
    F[250] = "one unique marker line with the number 4417 inside it"
    cases["identical_filler_lines"] = ("\n".join(F), [turn([blk("\n".join(F[0:50]) + "\n" + F[250])]), turn([])], 2, 51 / 300, False)
    return cases


def synthetic_b(seed=SYN_SEED_B):
    """The NEW synthetic set for the revision v2.1 (other seed, other sizes and ranges, and partial-line cases)."""
    rng = random.Random(seed)
    cases = {}
    L = syn_lines(rng, 250, "record")
    ctx = "\n".join(L)
    cases["short_line_prints"] = (ctx, [turn([blk(L[i]) for i in range(10, 45)]), turn([blk(L[i]) for i in range(200, 215)]), turn([])],
                                  3, 50 / 250, False)
    cases["large_block_print"] = (ctx, [turn([blk("\n".join(L[5:180]))]), turn([])], 2, 175 / 250, False)
    calls = [f"Question about this item: {L[i]}. Reply with one word." for i in range(40, 110)]
    cases["subcall_per_line"] = (ctx, [turn([blk("", calls)]), turn([])], 1, 70 / 250, False)
    b = [f"Items {i}:\n" + "\n".join(L[i:i + 25]) for i in range(0, 250, 25)][:6]
    cases["batched_subcalls"] = (ctx, [turn([blk("", b)]), turn([])], 1, 150 / 250, False)
    cases["code_only_scan"] = (ctx, [turn([blk("", code="hits = [l for l in context.split('\\n') if 'value 7' in l]\nx = len(hits)")]),
                                     turn([blk("done")]), turn([])], 3, 0.0, True)
    # partial lines: the part after the first "|" of each line (more than 20 non-space characters) for lines 0..99
    part = ["|".join(x.split("|")[1:]) for x in L]
    cases["partial_line_subcalls"] = (ctx, [turn([blk("", [f"Label: {part[i]}" for i in range(0, 100)])]), turn([])], 1, 100 / 250, False)
    # fragments shorter than READ_MIN_CHARS non-space characters are not reading: the last 3 characters of each line
    cases["tiny_fragments_not_read"] = (ctx, [turn([blk("\n".join(x[-3:] for x in L))]), turn([])], 2, 0.0, False)
    R = L[:60] + L[:30] + L[90:250]  # lines 60..89 repeat lines 0..29
    cases["repeated_lines_one_text"] = ("\n".join(R), [turn([blk("\n".join(R[0:100]))]), turn([])], 2, 100 / 250, False)
    cases["same_block_twice"] = (ctx, [turn([blk("\n".join(L[100:130]))]), turn([blk("\n".join(L[100:130]))]), turn([])], 3, 30 / 250, False)
    cases["repr_list_print"] = (ctx, [turn([blk(repr(L[150:190]))]), turn([])], 2, 40 / 250, False)
    L2 = syn_lines(rng, 800, "record")
    shown_lines = sum(1 for i in range(800) if len("\n" + "\n".join(L2[:i + 1])) <= TRUNC)
    cases["output_cut_20000"] = ("\n".join(L2), [turn([blk("\n".join(L2[100:]))]), turn([])], 2,
                                 sum(1 for i in range(100, 800) if len("\n" + "\n".join(L2[100:i + 1])) <= TRUNC) / 800, False)
    C2 = syn_lines(rng, 300, "code")
    cases["code_lines_block"] = ("\n".join(C2), [turn([blk("\n".join(C2[150:300]))]), turn([])], 2, 150 / 300, False)
    one = " ".join(rng.choice(WORDS) for _ in range(3000))
    T1 = T(one)
    a0, a1 = 10 * BLOCK, 40 * BLOCK
    cases["block_mode_no_lines"] = (one, [turn([blk(T1[a0:a1])]), turn([])], 2, 30 / ((len(T1) + BLOCK - 1) // BLOCK), False)
    F = ["all quiet along the northern road this evening as before"] * 400
    F[17] = "a single distinct sentence carrying the code 9031 here"
    cases["identical_filler_lines"] = ("\n".join(F), [turn([blk("\n".join(F[0:120]))]), turn([])], 2, 120 / 400, False)
    return cases


def r1(ca, cases=None, version=None):
    out, ok = {}, True
    for name, (ctx, turns, t, known, scan) in (cases or synthetic()).items():
        m = measure(Ctx(ctx), turns, t, ca, version)
        err = abs(m["coverage"] - known)
        good = err <= TOL and m["scanned"] == scan
        ok &= good
        out[name] = {"known": round(known, 4), "v2": round(m["coverage"], 4), "abs_err": round(err, 4), "mode": m["mode"],
                     "scanned": m["scanned"], "scanned_expected": scan, "pass": good}
    return {"cases": out, "n": len(out), "pass": ok}


# ------------------------------------------------------------------ stored runs
def so_rows(sa, b1, raw, key, arm):
    out = {}
    for d in sa.RAW[key]:
        td = b1.tdir(os.path.join(raw, d))
        for l in open(sa.res(os.path.join(raw, d))):
            if l.strip():
                r = json.loads(l)
                if r.get("arm") == arm and r.get("depth") == 1 and r.get("status") not in (None, "", "skipped_budget"):
                    out.setdefault(r["run_id"], (r, td))
    return out


def summ(xs):
    xs = [x for x in xs if x is not None]
    return {"n": len(xs), "mean": round(statistics.mean(xs), 4) if xs else None,
            "median": round(statistics.median(xs), 4) if xs else None}


def analyse(a, ca, cf, sra, sa, b1, sc):
    import pyarrow.parquet as pq
    out = {"version": VERSION, "r1_new_set": r1(ca, synthetic_b()), "r1_first_set": r1(ca, synthetic())}
    out["r1"] = out["r1_new_set"]
    # contexts
    s1_ids = set()
    sets = {k: cf.rows_of(a.raw, k) for k in ("B1R_S1", "B2_S1", "CF_S1", "B1_CQ", "B2_CQ", "CF_CQ")}
    sets.update({"SO_S1": so_rows(sa, b1, a.raw, "so-s1", "SO"), "SO_CQ": so_rows(sa, b1, a.raw, "so-cq", "SO"),
                 "B1R_CQ": so_rows(sa, b1, a.raw, "so-cq", "B1R"), "SO_SN": so_rows(sa, b1, a.raw, "so-sniah", "SO"),
                 "B1R_SN": so_rows(sa, b1, a.raw, "so-sniah", "B1R")})
    for name, rows in sets.items():
        if name.endswith("_S1"):
            s1_ids |= {int(r["task_id"].split("_")[1]) for r, _ in rows.values()}
    ctxs = {}
    for path in sorted(glob.glob(a.shards)):
        for x in pq.read_table(path, columns=["id", "context_window_text"], filters=[("id", "in", sorted(s1_ids))]).to_pylist():
            ctxs[f"oolong_{x['id']}"] = x["context_window_text"]
    cq_ids = {r["task_id"].split("_", 1)[1] for n, rows in sets.items() if n.endswith("_CQ") for r, _ in rows.values()}
    data = json.load(open(a.data))
    gold = {}
    for x in data:
        if x["_id"] in cq_ids:
            ctxs["codeqa_" + x["_id"]] = x["context"]
            gold[x["_id"]] = x["answer"]
    del data
    spec = json.load(open(a.sniah_spec))
    meta = {t["index"]: t for t in json.load(open(os.path.join(HERE, "sniah_tasks.json")))["tasks"]}
    hay = "The grass is green. The sky is blue. The sun is yellow. Here we go. There and back again."  # tools/so_build.py N1
    sn_value = {}
    for x in spec:
        lines = [hay] * x["n_lines"]
        lines[x["needle_line"]] = f"One of the special magic numbers for {x['key']} is: {x['value']}."
        c = "\n".join(lines)
        if hashlib.sha256(c.encode()).hexdigest() != meta[x["index"]]["context_sha256"]:
            raise SystemExit("S-NIAH context sha256 differs")
        ctxs[f"sniah_{x['index']:02d}"] = c
        sn_value[f"sniah_{x['index']:02d}"] = x["value"]
    # per run: v2 at the end of the run and at the first answer; old measures
    per = {}
    cache = {}
    order = sorted(((name, rid) for name, rows in sets.items() for rid in rows), key=lambda x: sets[x[0]][x[1]][0]["task_id"])
    for name, rid in order:
        row, td = sets[name][rid]
        tid = row["task_id"]
        if tid not in cache:
            cache.clear()
            ctx = ctxs[tid]
            lines = None
            if tid.startswith("oolong_"):
                lines = collections.Counter(cf.norm(q) for _, _, q, _ in sra.parse_lines(ctx, False) if len(cf.norm(q)) >= cf.MIN_TEXT)
            cache[tid] = (Ctx(ctx), cf.Cov(ca, ctx, lines))
        cx, cov = cache[tid]
        try:
            turns = cf.turns_of(row, td)
        except (ValueError, cf.Fail):
            turns = None
        if not turns:
            per[(name, rid)] = None
            continue
        T_ = len(turns)
        rec = {"end": measure(cx, turns, T_, ca)}
        p, o = texts_at(turns, T_)
        rec["gate_end"] = cov.gate(p, o)["cov_any"]
        rec["line_end"] = cov.line_share(cov.line_set(p + o)) if cov.lines is not None else None
        ch = cf.checks_of(row, turns)
        if ch:
            t = ch[0]["turn"]
            rec["first"] = measure(cx, turns, t, ca)
            p1, o1 = texts_at(turns, t)
            rec["line_first"] = cov.line_share(cov.line_set(p1 + o1)) if cov.lines is not None else None
        # correctness (descriptive)
        if tid.startswith("oolong_"):
            rec["correct"] = row.get("score") == 1.0
        elif tid.startswith("codeqa_"):
            rec["correct"] = row.get("status") in ("ok", "timeout") and sc.score(sc.official(row.get("response")), gold[tid.split("_", 1)[1]]) == 1
        else:
            rec["correct"] = sa.sniah_score(row.get("response"), sn_value[tid]) == 100.0
        per[(name, rid)] = rec
    # R2
    b1 = [v for (n, _), v in per.items() if n == "B1R_S1" and v and v.get("first") and (v.get("line_first") or 0) >= R2_LINE]
    r2 = {"runs": len(b1), "v2_min": round(min(v["first"]["coverage"] for v in b1), 4) if b1 else None,
          "v2_ge_0.85": sum(v["first"]["coverage"] >= R2_MIN for v in b1)}
    r2["pass"] = r2["runs"] == R2_RUNS and r2["v2_ge_0.85"] == R2_RUNS
    out["r2"] = r2
    out["pass"] = out["r1"]["pass"] and r2["pass"]
    # (iii) descriptive comparison with the old measures, end of run
    comp = {}
    for name in sets:
        vs = [v for (n, _), v in per.items() if n == name and v]
        if not vs:
            continue
        e = [v["end"]["coverage"] for v in vs]
        g = [v["gate_end"] for v in vs]
        c = {"runs": len(sets[name]), "readable": len(vs), "char_share_end": summ([v["end"]["char_share"] for v in vs]), "mode": dict(collections.Counter(v["end"]["mode"] for v in vs)),
             "v2_end": summ(e), "gate_end": summ(g), "mean_abs_v2_minus_gate": round(statistics.mean(abs(x - y) for x, y in zip(e, g)), 4),
             "v2_ge_0.90": sum(x >= 0.90 for x in e), "gate_ge_0.90": sum(x >= 0.90 for x in g),
             "scanned_runs": sum(v["end"]["scanned"] for v in vs),
             "scanned_runs_v2_lt_0.50": sum(v["end"]["scanned"] and v["end"]["coverage"] < 0.5 for v in vs)}
        ln = [(v["end"]["coverage"], v["line_end"]) for v in vs if v.get("line_end") is not None]
        if ln:
            c["line_end"] = summ([y for _, y in ln])
            c["mean_abs_v2_minus_line"] = round(statistics.mean(abs(x - y) for x, y in ln), 4)
            c["line_ge_0.90"] = sum(y >= 0.90 for _, y in ln)
        comp[name] = c
    out["comparison"] = comp
    # descriptive: correct vs wrong (B1' S1, B1R CodeQA, B1R S-NIAH)
    cw = {}
    for name in ("B1R_S1", "B1R_CQ", "B1R_SN"):
        vs = [v for (n, _), v in per.items() if n == name and v]
        cw[name] = {k: {"v2_end": summ([v["end"]["coverage"] for v in vs if v["correct"] == want]),
                        "scanned": sum(v["end"]["scanned"] for v in vs if v["correct"] == want)}
                    for k, want in (("correct", True), ("wrong", False))}
    out["correct_vs_wrong"] = cw
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards")
    ap.add_argument("--data")
    ap.add_argument("--raw")
    ap.add_argument("--sniah-spec", default=os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "sniah", "spec.json"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--synthetic-only", action="store_true")
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    cf = mod("cf_failure.py")
    ca = cf.load("cqd1_analysis.py")
    if a.synthetic_only:
        out = {"r1": r1(ca, synthetic_b())}
    else:
        sa, b1 = mod("so_analysis.py"), mod("b1r_analysis.py")
        out = analyse(a, ca, cf, cf.load("subcall_repeat_analysis.py"), sa, b1, cf.load("cqd1_score.py"))
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"r1_pass": out["r1"]["pass"], "r2": out.get("r2"), "pass": out.get("pass")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
