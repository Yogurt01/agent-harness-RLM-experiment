"""Tests of tools/parser2.py (frozen 2026-12-09) and tools/parser2_k131.py (registered, not run). SYNTHETIC data only:
the label names are random strings generated at run time (no real label name, no dataset text, no reply is read; the
replay's K131 rows are never opened). Prints PASS / FAIL lines only.
  P1 registered path: "<i>: <label>" (full name or first word) is read as by sf_analysis.parse_r1 + parse_label.
  P2 class (c) accepted: a label part that is a prefix, suffix or inner substring of exactly one label (case, punctuation
     ignored), or contains exactly one label name after normalising, gives that label.
  P3 refused: two or more labels matched (d), none (e), no line for the number (a), empty part (b), error row (None
     reply) -> unknown; only the FIRST line with the number counts (as parse_r1).
  P4 parse2 = an independent re-implementation of the rule on 3,000 random replies (random fake labels, random
     fragments, numbering, punctuation, case).
  P5 parser2.check_deps passes; a changed pin fails.
  K1 guard: parser2_k131.main exits 3 with RUN False before reading anything (a nonexistent shard path is given).
  K2 decide: GO only with (i) T1 rejected under Holm over {T1, T2}, (ii) mean difference > 0, (iii) >= 3 of 4 line sets
     with mean change >= 0; each condition alone failing gives STOP; another family or not 4 line sets refused.
  K3 line_set_changes, reread (error row -> unknown; a unit twice refused), json_check (a bad line refused).
  K4 block_network: a connection attempt raises and is counted.
  K5 the run file differs from the pre-run file only in the RUN line; the pin of tools/parser2.py equals its sha256.
Run (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_parser2.py
"""
import contextlib, hashlib, importlib.machinery, importlib.util, io, json, os, random, re, socket, string, sys, tempfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
RES = []


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name)


def raises(f, exc_name="Fail"):
    try:
        f()
    except Exception as e:
        return type(e).__name__ == exc_name
    return False


p2 = load("parser2", os.path.join(HERE, "parser2.py"))
pk = load("parser2_k131", os.path.join(HERE, "parser2_k131.py"))
lca = load("label_check_analysis", os.path.join(HERE, "label_check_analysis.py"))
sfa, st, classify = p2.rule_modules()
rng = random.Random(20261209)


def word(n):
    return "".join(rng.choice(string.ascii_lowercase) for _ in range(n))


# fake label set: distinct random words; one 4-word label (as the real set's shape, not its content)
while True:
    L = sorted([word(7), word(6) + " " + word(5) + " " + word(4) + " " + word(6), word(5), word(6) + " " + word(5),
                word(8), word(7) + " " + word(5)])
    firsts = [l.split()[0] for l in L]
    if len(set(firsts)) == 6 and not any(a != b and (a in b) for a in L for b in L):
        break
P = lambda reply, n=1: p2.parse2(reply, n, L, sfa, st, classify)
long = next(l for l in L if len(l.split()) == 4)
short = next(l for l in L if len(l.split()) == 1)

# P1
check("P1 registered path: full name and first word read; multi-item numbering",
      P("1: " + L[0]) == [L[0]] and P("1: " + long.split()[0]) == [long]
      and P("1: " + short + "\n2: " + long, 2) == [short, long])

# P2
tail = " ".join(long.split()[2:])
mid = " ".join(long.split()[1:3])
check("P2 class (c): suffix, inner substring and prefix fragments of one label; punctuation and case ignored",
      P("1: " + tail.upper() + "!") == [long] and P("1: **" + mid + "**") == [long]
      and P("1: " + short[:4]) == ([short] if sum(short[:4] in x for x in L) == 1 else [None]))

# P3
two = L[0] + " / " + L[2]
check("P3 refused: two labels (d), none (e), no line (a), empty part (b), error row, first numbered line counts",
      P("1: " + two) == [None] and P("1: zzzzqqq") == [None] and P("2: " + L[0]) == [None]
      and P("1: ...") == [None] and P(None) == [None] and P("1: zzzzqqq\n1: " + L[0]) == [None])


# P4 independent re-implementation
def ref(reply, n):
    base = sfa.parse_r1(reply, n, L, st.parse_label)
    out = []
    for i, b in enumerate(base, 1):
        if b is not None:
            out.append(b)
            continue
        part = None
        for line in (reply or "").splitlines():
            m = sfa.R1_LINE.match(line)
            if m and int(m.group(1)) == i:
                part = m.group(2)
                break
        nz = lambda s: " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())
        if part is None or not nz(part):
            out.append(None)
            continue
        hits = [l for l in L if nz(l) in nz(part) or nz(part) in nz(l)]
        out.append(hits[0] if len(hits) == 1 else None)
    return out


ok = True
for _ in range(3000):
    n = rng.randint(1, 4)
    ls = []
    for i in range(1, n + 1):
        if rng.random() < 0.1:
            continue
        lab = rng.choice(L)
        ws = lab.split()
        frag = rng.choice([lab, " ".join(ws[rng.randrange(len(ws)):]), " ".join(ws[:rng.randint(1, len(ws))]),
                           lab[rng.randrange(len(lab)):], word(4), lab + " or " + rng.choice(L), ""])
        frag = rng.choice([frag, frag.upper(), "**" + frag + "**", frag + "."])
        ls.append(f"{rng.choice(['', '**'])}{i}{rng.choice([':', '.', ')'])} {frag}")
    rng.shuffle(ls)
    reply = "\n".join(ls)
    if P(reply, n) != ref(reply, n):
        ok = False
        break
check("P4 parse2 = independent re-implementation on 3,000 random synthetic replies", ok)

# P5
saved = dict(p2.DEPS)
p2.DEPS["sf_analysis.py"] = "0" * 64
bad = raises(p2.check_deps)
p2.DEPS.clear()
p2.DEPS.update(saved)
check("P5 check_deps passes; a changed pin fails", bad and p2.check_deps() is None)

# K1
with contextlib.redirect_stderr(io.StringIO()):
    g = pk.main(["--shards", "/nonexistent/*.parquet"])
check("K1 guard: RUN False -> exit 3, nothing read", pk.RUN is False and g == 3)

# K2
res = lambda e, p: {k: {"effect": Fraction(x), "p": y} for k, x, y in zip(pk.TESTS, e, p)}
ch_ok = [(9, Fraction(1)), (8, Fraction(0)), (6, Fraction(1, 2)), (2, Fraction(-1))]
ch_bad = [(9, Fraction(1)), (8, Fraction(-1, 80)), (6, Fraction(1, 2)), (2, Fraction(-1))]
D = lambda r, c: pk.decide(r, lca.holm, c)[0]
check("K2 decide: three conditions; each failing alone -> STOP; family and 4 line sets enforced",
      D(res([5, 1], [0.001, 0.5]), ch_ok) == "GO" and D(res([5, 1], [0.03, 0.5]), ch_ok) == "STOP"
      and D(res([5, 1], [0.03, 0.01]), ch_ok) == "GO" and D(res([-5, 1], [0.001, 0.5]), ch_ok) == "STOP"
      and D(res([5, 1], [0.001, 0.5]), ch_bad) == "STOP"
      and raises(lambda: pk.decide({**res([5, 1], [0.001, 0.5]), "T3": {"effect": Fraction(1), "p": 0.5}}, lca.holm, ch_ok))
      and raises(lambda: pk.decide(res([5, 1], [0.001, 0.5]), lca.holm, ch_ok[:3])))

# K3
nm = {"a": Fraction(1), "b": Fraction(1, 2), "c": Fraction(0)}
om = {"a": Fraction(1, 2), "b": Fraction(1, 2), "c": Fraction(1, 4)}
lsc = pk.line_set_changes([["a", "b"], ["c"]], nm, om)
req = {"K|b000|1": {"arm": "K131_W0", "seed": 1001, "units": ["u1", "u2"]},
       "K|b001|1": {"arm": "K131_W0", "seed": 1001, "units": ["u3"]}}
rows = [json.dumps({"key": "K|b000|1", "reply": "1: " + L[0] + "\n2: " + L[1], "error": None}),
        json.dumps({"key": "K|b001|1", "reply": None, "error": "X"})]
rr = pk.reread(rows, req, lambda x: len(x["units"]), lambda r, n: P(r, n))
tmp = tempfile.mkdtemp(prefix="p2-test-")
good, badf = os.path.join(tmp, "g.jsonl"), os.path.join(tmp, "b.jsonl")
open(good, "w").write('{"a": 1}\n\n{"b": 2}\n')
open(badf, "w").write('{"a": 1}\n{"b": \n')
check("K3 line_set_changes, reread (error row -> unknown; unit twice refused), json_check",
      lsc == [(2, Fraction(1, 4)), (1, Fraction(-1, 4))]
      and rr == {("W0", 1001): {"u1": L[0], "u2": L[1], "u3": None}}
      and raises(lambda: pk.reread(rows + rows[:1], req, lambda x: len(x["units"]), lambda r, n: P(r, n)))
      and pk.json_check([good]) == 2 and raises(lambda: pk.json_check([good, badf])))
for f in (good, badf):
    os.remove(f)
os.rmdir(tmp)

# K4
orig = (socket.socket.connect, socket.socket.connect_ex)
pk.block_network()
s = socket.socket()
try:
    s.connect(("127.0.0.1", 9))
    blocked = False
except OSError:
    blocked = True
s.close()
socket.socket.connect, socket.socket.connect_ex = orig
check("K4 block_network: a connection attempt raises and is counted", blocked and pk.CALLS["n"] == 1)

# K5
src = open(os.path.join(HERE, "parser2_k131.py")).read()
run_src = src.replace("\nRUN = False\n", "\nRUN = True\n", 1)
diff = [(x, y) for x, y in zip(src.splitlines(), run_src.splitlines()) if x != y]
p2sha = hashlib.sha256(open(os.path.join(HERE, "parser2.py"), "rb").read()).hexdigest()
check("K5 run file differs only in the RUN line; pin of tools/parser2.py = its sha256",
      src.count("\nRUN = False\n") == 1 and diff == [("RUN = False", "RUN = True")]
      and pk.PINNED["tools/parser2.py"] == p2sha)

print(f"{sum(RES)} of {len(RES)} PASS")
sys.exit(0 if all(RES) else 1)
