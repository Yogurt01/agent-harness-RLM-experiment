"""Tests of "Missing-information plan" (arms MI and NEU; tools/mi_build.py; DRAFT registration docs/mi.md). No model, no
network (mock server on 127.0.0.1 from tools/test_so.py). Prints PASS / FAIL per check and counts only.
  D1  diff B1' runner -> MI kernels: exactly the lines of edits M1-M5 (OOLONG, CodeQA) and N1-N2 (S-NIAH); CodeQA base
      = cg-b2-codeqa + R1-R3 only
  D2  MI_ON = False: arms MI and NEU send the same request bodies as arm B1R of b1r-s12 (sha256 multiset, root and
      sub-calls)
  D3  MI on (arm MI, then arm NEU): every root body = the B1' body except that the turn-1 user message ends with
      MI_SEP + the arm's text; sub-call bodies = B1''s (multiset); rows ok with mi.inserted = 1
  U1  usage meter: per run, root / sub-call counts and token sums equal the mock's bodies and usage; no request changed
  G1  generality: no benchmark name, S1 label name, question-kind word or task-specific term in MI_TEXT or NEU_TEXT
      (automatic scan, the term list of tools/test_so.py G1)
  G2  no reading or delegation instruction in MI_TEXT (no word of a fixed list: read, sub, llm, delegate, chunk, ...)
  L1  bounded length: each added text <= MI_MAX_CHARS characters and <= 100 Qwen3 tokens
  L2  NEU_TEXT: length within 5% of MI_TEXT, no instruction word (INSTRUCTION_WORDS, word boundaries), no question mark
  K1  nine kernels: identical rebuild, compile, < 1 MiB, check_module, same-base kernels differ only in session lines,
      no S1 or CodeQA dataset text; run lists include the B1R determinism sample
  N1  S-NIAH loader in the MI kernel: 50 tasks with every sha256 check
  B1  offline budget counter (tools/mi_budget.py): calibration in outputs/mi_budget.json within 2% (median ratio)
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_mi.py
"""
import collections, glob, hashlib, json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "third_party", "rlm"))
import b1r_build as bb  # noqa: E402
import cg_build as cb  # noqa: E402
import mi_build as mb  # noqa: E402
import so_build as sb  # noqa: E402
import test_so as ts  # noqa: E402
import test_deadline_guard as tdg  # noqa: E402

RES = []
NO_READ_WORDS = ("read", "reading", "sub", "sub-call", "subcall", "llm", "llm_query", "delegate", "chunk", "chunks", "batch",
                 "every", "whole", "entire", "all lines", "more", "scan", "print", "split", "loop", "coverage")


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


def words(s):
    return re.findall(r"[a-z_'-]+", s.lower())


def has_word(text, w):
    return re.search(r"(?<![a-z_])" + re.escape(w) + r"(?![a-z_])", text.lower()) is not None


def main():
    oo, cq0, cq = sb.base_text("OO"), cb.build("cg-b2-codeqa"), sb.base_text("CQ")
    texts = {k: mb.build(k) for k in mb.KERNELS}
    # ---------------------------------------------------------------- D1
    src_lines = set(mb.mi_src().split("\n"))

    def m5_lines(k):
        _, _, arms, _, det, cap = mb.KERNELS[k]
        all_arms = arms + (["B1R"] if det else [])
        return set(mb.M5_BLOCK.replace("__SESSION__", json.dumps(k)).replace("__PHASE__", mb.phase(k))
                   .replace("__CAP__", str(cap)).replace("__ARMS__", json.dumps(all_arms)).split("\n"))

    m_new = {x for y in (mb.M2_NEW, mb.M3_NEW, mb.M4_NEW) for x in y.split("\n")}
    want_minus = {x.rstrip("\n") for x in (mb.M2_OLD, mb.M3_OLD)}

    def account(base, k, extra=frozenset()):
        d = ts.changed(base, texts[k])
        minus = {l[1:] for l in d if l[0] == "-"}
        plus = [l[1:] for l in d if l[0] == "+"]
        return minus == want_minus and all(l in src_lines | m5_lines(k) | m_new | set(extra) for l in plus), len(d)

    ok_oo, n_oo = account(oo, "mi-s1-a")
    ok_neu, _ = account(oo, "mi-neu-a")
    meta_n = json.load(open(sb.SNIAH_JSON))
    n1 = set(sb.N1_BLOCK.replace("__RULER__", meta_n["ruler_commit"][:12]).split("\n")) | set(sb.N2_NEW.split("\n"))
    d_n = ts.changed(oo, texts["mi-sniah"])
    ok_n = {l[1:] for l in d_n if l[0] == "-"} == want_minus | {sb.N2_OLD.split("\n")[0]} \
        and all(l[1:] in src_lines | m5_lines("mi-sniah") | n1 | m_new or l[1:].startswith("SNIAH_SPEC = [") for l in d_n if l[0] == "+")
    ok_cq, n_cq = account(cq, "mi-cq-a")
    d_r = ts.changed(cq0, cq)
    ok_r = len([l for l in d_r if l[0] == "-"]) == 3 and len([l for l in d_r if l[0] == "+"]) == 5
    print(f"  D1 changed lines: B1' -> mi-s1-a {n_oo}, B1' -> mi-sniah {len(d_n)}, CQ base -> mi-cq-a {n_cq}, cg-b2-codeqa -> CQ base {len(d_r)}")
    check("D1 diff: only edits M1-M5 (+ N1-N2 for S-NIAH); CodeQA base = cg-b2-codeqa + R1-R3", ok_oo and ok_neu and ok_n and ok_cq and ok_r)
    # ---------------------------------------------------------------- D2, D3, U1: mock dry runs
    tdg.SCRIPTS["deleg"] = (0, [tdg.code("r = llm_query_batched([context[:3000], context[3000:6000]])\nprint(len(r))"),
                                tdg.code("s = llm_query(context[:500])\nprint(len(s))"),
                                tdg.code("answer['content'] = 'done'\nanswer['ready'] = True")])
    with tempfile.TemporaryDirectory() as tmp:
        h40 = list(cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(texts["mi-s1-a"], tmp, "mi_h40").TASK_SETS["h40"])
    t1, t2 = h40[0], h40[1]
    ids = lambda arm: [f"oolong_{t}_d1_L20000_s1_{arm}" for t in (t1, t2)]
    order = ["normal", "deleg"]
    p_b, rows_b, m_b, _ = ts.dry(bb.build("b1r-s12"), ids("B1R"), order)
    off = mb.build("mi-s1-a", on=False)
    p_o1, rows_o1, m_o1, _ = ts.dry(off, ids("MI"), order)
    p_o2, rows_o2, m_o2, _ = ts.dry(mb.build("mi-neu-a", on=False), ids("NEU"), order)
    ok_d2 = all(p.returncode == 0 for p in (p_b, p_o1, p_o2)) and len(rows_b) == len(rows_o1) == len(rows_o2) == 2 \
        and collections.Counter(m_b.log) == collections.Counter(m_o1.log) == collections.Counter(m_o2.log) \
        and all("mi" not in r for r in rows_o1 + rows_o2)
    print(f"  D2 requests B1R {len(m_b.log)}, MI-off {len(m_o1.log)}, NEU-off {len(m_o2.log)}")
    check("D2 MI_ON = False: arms MI and NEU send the same request bodies as arm B1R (root and sub-calls)", ok_d2)

    def split(m):
        return [b for b in m.bodies if b["messages"][0]["role"] == "system"], [b for b in m.bodies if b["messages"][0]["role"] != "system"]

    roots_b, subs_b = split(m_b)
    canon = lambda b: hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest()
    ok_d3, ok_u1, info = True, True, []
    for arm, kern in (("MI", "mi-s1-a"), ("NEU", "mi-neu-a")):
        add = mb.MI_SEP + {"MI": mb.MI_TEXT, "NEU": mb.NEU_TEXT}[arm]
        p, rows, m, _ = ts.dry(texts[kern], ids(arm), order)
        roots, subs = split(m)
        good = p.returncode == 0 and len(rows) == 2 and len(roots) == len(roots_b) and \
            collections.Counter(map(canon, subs)) == collections.Counter(map(canon, subs_b))
        for a, b in zip(roots, roots_b):
            ma, mb_ = a["messages"], b["messages"]
            if len(ma) != len(mb_) or {k: v for k, v in a.items() if k != "messages"} != {k: v for k, v in b.items() if k != "messages"}:
                good = False
                continue
            n_diff = 0
            for x, y in zip(ma, mb_):
                if x == y:
                    continue
                n_diff += 1
                # the only change: the turn-1 user message (third message) ends with the added text
                good &= x["role"] == y["role"] == "user" and x["content"] == y["content"] + add and ma.index(x) == 2
            good &= n_diff == 1
        good &= all(r["status"] == "ok" and r["arm"] == arm and r.get("mi", {}).get("inserted") == 1
                    and r["mi"]["added_chars"] == len(add) for r in rows)
        ok_d3 &= good
        # U1: the meter's counts against the mock (prompt 11, completion 7 tokens per call)
        for r in rows:
            u = r.get("usage_live") or {}
            mine = [b for b in m.bodies]  # all bodies of the two runs
            ok_u1 &= u.get("no_usage") == 0 and u.get("total") == u.get("root_in", 0) + u.get("root_out", 0) + u.get("sub_in", 0) + u.get("sub_out", 0) \
                and u.get("root_in") == 11 * u.get("root_calls", -1) and u.get("sub_in") == 11 * u.get("sub_calls", -1) \
                and u.get("root_out") == 7 * u.get("root_calls", -1) and u.get("sub_out") == 7 * u.get("sub_calls", -1)
        ok_u1 &= sum((r.get("usage_live") or {}).get("root_calls", 0) for r in rows) == len(roots) \
            and sum((r.get("usage_live") or {}).get("sub_calls", 0) for r in rows) == len(subs) \
            and [r["usage_live"]["sub_calls"] for r in rows] == [r["subcalls_completed"] for r in rows]
        info.append(f"{arm}: root bodies {len(roots)}, sub bodies {len(subs)}, meter root/sub "
                    f"{[(r['usage_live']['root_calls'], r['usage_live']['sub_calls']) for r in rows]}")
    print("  D3/U1 " + "; ".join(info))
    check("D3 MI and NEU on: only the turn-1 user message changes (ends with the arm's text); sub-calls = B1'; rows ok", ok_d3)
    check("U1 usage meter: root / sub-call counts and token sums equal the mock's bodies and usage", ok_u1)
    # ---------------------------------------------------------------- G1, G2
    import pyarrow.parquet as pq
    sra = cb.load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    labels, s1ctx = set(), []
    for p in ts.SHARDS:
        for x in pq.read_table(p, columns=["id", "context_window_text", "context_window_text_with_labels", "question"],
                               filters=[("id", "in", h40)]).to_pylist():
            labels |= {lab for *_, lab in sra.parse_lines(x["context_window_text_with_labels"], True) if lab}
            s1ctx.append((x["context_window_text"], x["question"]))
    terms = ["oolong", "codeqa", "longbench", "niah", "ruler", "needle", "haystack", "magic", "trec", "label", "category",
             "categories", "question type", "count", "frequent", "most common", "least common", "comparison", "numeric", "user",
             "date", "instance", "choice", "option", "multiple", "repository", "code", "function", "class ", "file",
             "(a)", "(b)", "a)", "b)", "letter"]
    blob = json.dumps([mb.MI_TEXT, mb.NEU_TEXT]).lower()
    hits = [t for t in terms if t in blob] + [l for l in labels if len(l) >= 3 and re.search(r"\b" + re.escape(l.lower()) + r"\b", blob)]
    print(f"  G1 terms scanned {len(terms)}, S1 label names {len(labels)}; hits {len(hits)}")
    check("G1 generality: no benchmark, label, question-kind or task-specific string in MI_TEXT or NEU_TEXT", not hits and labels)
    g2 = [w for w in NO_READ_WORDS if has_word(mb.MI_TEXT, w)]
    print(f"  G2 reading / delegation words in MI_TEXT: {len(g2)}")
    check("G2 MI_TEXT names no reading or delegation strategy", not g2)
    # ---------------------------------------------------------------- L1, L2
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "qwen3-tokenizer", "tokenizer.json"))
    lens = {a: (len(mb.MI_SEP + t), len(tok.encode(mb.MI_SEP + t, add_special_tokens=False).ids)) for a, t in (("MI", mb.MI_TEXT), ("NEU", mb.NEU_TEXT))}
    print(f"  L1 added chars / tokens: {lens}")
    check("L1 bounded: each added text <= MI_MAX_CHARS characters and <= 100 tokens", all(c <= mb.MI_MAX_CHARS and k <= 100 for c, k in lens.values()))
    ratio = len(mb.NEU_TEXT) / len(mb.MI_TEXT)
    instr = [w for w in mb.INSTRUCTION_WORDS if has_word(mb.NEU_TEXT, w)]
    print(f"  L2 NEU / MI length {ratio:.4f}; instruction words in NEU {len(instr)}")
    check("L2 NEU_TEXT: length within 5% of MI_TEXT, no instruction word, no question", abs(ratio - 1) <= mb.NEU_TOL and not instr and "?" not in mb.NEU_TEXT)
    # ---------------------------------------------------------------- K1
    again = {k: mb.build(k) for k in mb.KERNELS}
    leaks = sum(c[i:i + 200] in t for t in texts.values() for c, _ in s1ctx for i in range(0, len(c) - 200, 9000)) \
        + sum(q.strip() in t for t in texts.values() for _, q in s1ctx if len(q.strip()) >= 12)
    if os.path.exists(ts.LB):
        cqd = {x["_id"]: x["context"] for x in json.load(open(ts.LB))}
        for t in json.load(open(os.path.join(HERE, "cqd1_tasks.json")))["tasks"]:
            c = cqd[t["id"]]
            leaks += sum(c[i:i + 200] in tx for tx in texts.values() for i in range(0, len(c) - 200, len(c) // 5 + 1))
        del cqd
    ok_k1 = all(texts[k] == again[k] and len(texts[k].encode()) < mb.MAX_BYTES for k in texts) and leaks == 0
    for k, t in texts.items():
        with tempfile.TemporaryDirectory() as tmp:
            want = mb.check_module(cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(t, tmp, f"k_{k.replace('-', '_')}"), k)
        det = mb.KERNELS[k][4]
        ok_k1 &= len(want) > 0 and sum(w.endswith("_B1R") for w in want) == len(det) * len(mb.KERNELS[k][3])
        print(f"  {k}: sha256 {hashlib.sha256(t.encode()).hexdigest()}, {len(t.encode())} bytes, runs {len(want)}")
    sess = ("MI_SESSION =", "if session !=", "return [{", "configs", "\"only\"")
    for a_, b_ in (("mi-s1-a", "mi-s1-b"), ("mi-pilot-s1", "mi-s1-a"), ("mi-cq-a", "mi-cq-b"), ("mi-pilot-cq", "mi-cq-a"),
                   ("mi-neu-a", "mi-neu-b"), ("mi-s1-a", "mi-neu-a")):
        d = ts.changed(texts[a_], texts[b_])
        ok_k1 &= bool(d) and all(any(x in l for x in sess) for l in d)
    print(f"  dataset text matches {leaks}")
    check("K1 nine kernels: rebuild, compile, < 1 MiB, check_module, same-base kernels differ only in session lines, no dataset text", ok_k1)
    # ---------------------------------------------------------------- N1
    with tempfile.TemporaryDirectory() as tmp:
        m = cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(texts["mi-sniah"], tmp, "mi_sniah")
        tsk = m.load_sniah_tasks()
        ok_n1 = len(tsk) == 50 and [t["task_id"] for t in tsk] == [f"sniah_{x['index']:02d}" for x in meta_n["tasks"]]
    check("N1 S-NIAH loader in the MI kernel: 50 tasks with all sha256 checks", ok_n1)
    # ---------------------------------------------------------------- B1
    bj = os.path.join(HERE, "..", "outputs", "mi_budget.json")
    c = json.load(open(bj))["calibration_no_subcall_runs"] if os.path.exists(bj) else {}
    ok_b1 = c.get("runs", 0) >= 100 and abs(c["ratio_in"]["median"] - 1) <= 0.02 and abs(c["ratio_out"]["median"] - 1) <= 0.02
    print(f"  B1 calibration runs {c.get('runs')}, median ratio in {c.get('ratio_in', {}).get('median')}, out {c.get('ratio_out', {}).get('median')}")
    check("B1 offline budget counter: median ratio to the library's exact totals within 2% (runs without sub-calls)", ok_b1)
    print(f"{sum(RES)} / {len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
