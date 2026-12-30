"""Tests of PS (prompt sensitivity; tools/ps_build.py, tools/ps_prepare.py, tools/ps_analysis.py; registration
docs/ps.md). No model, no network (mock server on 127.0.0.1 from tools/test_so.py). Prints PASS / FAIL per check and
counts only (no dataset text, label name, question or id list).
  D1   diff approved mi-neu-a runner -> ps-a: exactly the lines of edits P1-P4; base rebuilds to its registered sha256;
       ps-a and ps-b differ only in session lines
  D2   MI_ON = False: arms NEU and NEUB send the request bodies of arm B1R (PS runner, ps40 tasks); the PS runner's B1R
       sends the bodies of b1r-s12's B1R (h40 tasks)
  D3   MI_ON = True: every root body = B1R's except that the turn-1 user message ends with MI_SEP + the arm's text;
       sub-call bodies = B1R's (multiset); rows ok with mi.inserted = 1; B1R rows without an mi field
  L2b  NEU-B: length within 5% of NEU-A, no INSTRUCTION_WORDS word (word boundaries), no question mark, <= MI_MAX_CHARS
       characters and <= 100 Qwen3 tokens, no sentence shared with NEU-A
  G1b  no benchmark, label (S1 and ps40 datasets), question-kind or task-specific term in NEU-B
  T1   task list: 40 ids = tools/ps_tasks.json, sha256 as recorded; the rule re-run on the shard metadata gives the same
       draw; strata 14 / 13 / 13; all from the 16K rows of the three datasets; no id in another runner task set or in
       any other tools/*.json; recorded stored-file scan 0 hits (contents and names)
  N1   the PS loader loads the 40 tasks from the local shards with every sha256 check
  K1   ps-a, ps-b: identical rebuild, compile, < 1 MiB, check_module (122 runs), registered sha256 when recorded, no
       dataset text
  A1   tools/ps_analysis.analyse on synthetic kernels: CONFIRMED, NOT CONFIRMED (null and reversed), INCOMPLETE,
       INVALID (determinism, status, insertion); RUN = False refuses a real run
Run: env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_ps.py
"""
import collections, glob, hashlib, json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "third_party", "rlm"))
import b1r_build as bb  # noqa: E402
import cg_build as cb  # noqa: E402
import mi_build as mb  # noqa: E402
import ps_build as pb  # noqa: E402
import ps_prepare as pp  # noqa: E402
import test_so as ts  # noqa: E402
import test_deadline_guard as tdg  # noqa: E402

RES = []
SHARD_DIR = os.path.join(HERE, "..", "..", "..", "..", "rlm-cache", "shards19", "data")


def check(name, ok):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, flush=True)


def has_word(text, w):
    return re.search(r"(?<![a-z_])" + re.escape(w) + r"(?![a-z_])", text.lower()) is not None


def dry(text, ids, order, task_set):
    mock = ts.Mock(order)
    tmp = tempfile.mkdtemp(prefix="pstest-")
    pk = os.path.join(tmp, "run_rlm.py")
    open(pk, "w").write(text)
    out = os.path.join(tmp, "out")
    cmd = [sys.executable, "-I", pk, "--worker", "--base-url", f"http://127.0.0.1:{mock.port}/v1", "--model", "mock",
           "--out", out, "--deadline", str(time.time() + 10 ** 6), "--configs", "20000:1", "--depths", "1", "--arms", "L",
           "--only-run-ids", ",".join(ids), "--resume-glob", "", "--task-set", task_set, "--oolong-parquet", ",".join(ts.SHARDS)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    res = os.path.join(out, "results.jsonl")
    rows = [json.loads(l) for l in open(res)] if os.path.exists(res) else []
    return proc, rows, mock


def load_mod(text, name):
    tmp = tempfile.mkdtemp(prefix="psmod-")
    return cb.load("hg_build", os.path.join(HERE, "hg_build.py")).load_text(text, tmp, name)


def json_ints(x):
    if isinstance(x, bool):
        return set()
    if isinstance(x, int):
        return {x}
    if isinstance(x, str) and x.isdigit():
        return {int(x)}
    if isinstance(x, dict):
        return set().union(*(json_ints(k) | json_ints(v) for k, v in x.items())) if x else set()
    if isinstance(x, list):
        return set().union(*(json_ints(v) for v in x)) if x else set()
    return set()


def synth_kernels(ids, mode):
    """Synthetic rows for A1. B1R: 3 completed sub-calls; NEU / NEUB per mode."""
    ks = {}
    for name, (s, d) in pb.KERNELS.items():
        want = pb.run_ids(name, ids)
        rows = {}
        for i in want:
            arm, seed, t = i.rsplit("_", 1)[1], int(i.split("_s")[1].split("_")[0]), ids.index(int(i.split("_")[1]))
            subs = 3
            if arm == "NEU" and mode == "confirmed" and t < 30:
                subs = 0
            if arm == "NEU" and mode == "reversed":
                subs = 3
            if arm == "B1R" and mode == "reversed":
                subs = 0
            r = {"run_id": i, "status": "ok", "subcalls_completed": subs, "score": 0.5, "wall_secs": 10.0,
                 "response": f"resp-{i}"}
            if arm in ("NEU", "NEUB"):
                r["mi"] = {"inserted": 1}
            rows[i] = (r, None)
        ks[name] = {"want": want, "seeds": (s, d), "rows": rows, "dup": 0, "tasks": ids,
                    "pre": {"sha_all_true": True, "pulled_source_sha_ok": True}}
    return ks


def main():
    ids, picks = pb.ps_tasks()
    base = pb.base()
    texts = {k: pb.build(k) for k in pb.KERNELS}
    # ---------------------------------------------------------------- D1
    d = ts.changed(base, texts["ps-a"])
    minus = [l[1:] for l in d if l[0] == "-"]
    plus = [l[1:] for l in d if l[0] == "+"]
    old_ok = {"MI_TEXTS = " + json.dumps({"MI": mb.MI_TEXT, "NEU": mb.NEU_TEXT}), "MI_TEXTS_SHA256 = " + json.dumps(mb.texts_sha()),
              '    return _h.sha256(json.dumps([MI_TEXTS["MI"], MI_TEXTS["NEU"], MI_SEP]).encode()).hexdigest()',
              pb.P2_OLD.rstrip("\n")} | set(pb.mi_block(pb.BASE_KERNEL).split("\n"))
    p1_new = set(pb.p1(base).split("\n")) - set(base.split("\n"))
    new_ok = p1_new | {pb.P2_NEW.rstrip("\n")} | set(pb.p3_block(ids, picks).split("\n")) | set(pb.p4_block("ps-a", ids).split("\n"))
    ok_d1 = hashlib.sha256(base.encode()).hexdigest() == mb.EXPECTED["mi-neu-a"] and len(p1_new) == 3 \
        and all(l in old_ok for l in minus) and all(l in new_ok for l in plus) \
        and sum(l.startswith("MI_TEXTS") for l in minus) == 2 and any(l.startswith("CG_ARMS") for l in minus)
    dab = ts.changed(texts["ps-a"], texts["ps-b"])
    sess = ("MI_SESSION =", "if session !=", "return [{")
    ok_d1 &= bool(dab) and all(any(x in l for x in sess) for l in dab)
    print(f"  D1 changed lines mi-neu-a -> ps-a: {len(minus)} removed, {len(plus)} added; ps-a -> ps-b {len(dab)}")
    check("D1 diff: only edits P1-P4 on the approved mi-neu-a runner; ps-a and ps-b differ only in session lines", ok_d1)
    # ---------------------------------------------------------------- D2
    tdg.SCRIPTS["deleg"] = (0, [tdg.code("r = llm_query_batched([context[:3000], context[3000:6000]])\nprint(len(r))"),
                                tdg.code("s = llm_query(context[:500])\nprint(len(s))"),
                                tdg.code("answer['content'] = 'done'\nanswer['ready'] = True")])
    order = ["normal", "deleg"]
    t1, t2 = ids[0], ids[1]
    pid = lambda arm, a=t1, b=t2: [f"oolong_{t}_d1_L20000_s1_{arm}" for t in (a, b)]
    off = pb.build("ps-a", on=False)
    runs = {arm: dry(off, pid(arm), order, "ps40") for arm in pb.ARMS}
    ok_d2 = all(p.returncode == 0 and len(r) == 2 for p, r, _ in runs.values()) and \
        collections.Counter(runs["B1R"][2].log) == collections.Counter(runs["NEU"][2].log) == collections.Counter(runs["NEUB"][2].log) \
        and all("mi" not in r for arm in ("NEU", "NEUB") for r in runs[arm][1])
    h40 = list(load_mod(texts["ps-a"], "ps_h40").TASK_SETS["h40"])[:2]
    p_b, rows_b, m_b, _ = ts.dry(bb.build("b1r-s12"), pid("B1R", *h40), order)
    p_p, rows_p, m_p = dry(texts["ps-a"], pid("B1R", *h40), order, "h40")
    ok_d2 &= p_b.returncode == 0 and p_p.returncode == 0 and len(rows_b) == len(rows_p) == 2 \
        and collections.Counter(m_b.log) == collections.Counter(m_p.log)
    print(f"  D2 requests (ps40) B1R {len(runs['B1R'][2].log)}, NEU-off {len(runs['NEU'][2].log)}, NEUB-off {len(runs['NEUB'][2].log)}; "
          f"(h40) b1r-s12 {len(m_b.log)}, PS B1R {len(m_p.log)}")
    check("D2 MI_ON = False: NEU and NEUB send B1R's bodies; the PS runner's B1R sends b1r-s12's B1R bodies", ok_d2)
    # ---------------------------------------------------------------- D3
    on = {arm: dry(texts["ps-a"], pid(arm), order, "ps40") for arm in pb.ARMS}

    def split(m):
        return [b for b in m.bodies if b["messages"][0]["role"] == "system"], [b for b in m.bodies if b["messages"][0]["role"] != "system"]

    canon = lambda b: hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest()
    roots_b, subs_b = split(on["B1R"][2])
    ok_d3 = on["B1R"][0].returncode == 0 and len(on["B1R"][1]) == 2 and all(r["status"] == "ok" and "mi" not in r for r in on["B1R"][1])
    info = []
    for arm, txt in (("NEU", mb.NEU_TEXT), ("NEUB", pb.NEU_B_TEXT)):
        add = mb.MI_SEP + txt
        p, rows, m = on[arm]
        roots, subs = split(m)
        good = p.returncode == 0 and len(rows) == 2 and len(roots) == len(roots_b) and \
            collections.Counter(map(canon, subs)) == collections.Counter(map(canon, subs_b))
        for a, b in zip(roots, roots_b):
            ma, mb_ = a["messages"], b["messages"]
            if len(ma) != len(mb_) or {k: v for k, v in a.items() if k != "messages"} != {k: v for k, v in b.items() if k != "messages"}:
                good = False
                continue
            n_diff = 0
            for j, (x, y) in enumerate(zip(ma, mb_)):
                if x == y:
                    continue
                n_diff += 1
                good &= x["role"] == y["role"] == "user" and x["content"] == y["content"] + add and j == 2
            good &= n_diff == 1
        good &= all(r["status"] == "ok" and r["arm"] == arm and r.get("mi", {}).get("inserted") == 1
                    and r["mi"]["added_chars"] == len(add) and r["mi"]["arm_text"] == arm for r in rows)
        ok_d3 &= good
        info.append(f"{arm}: root bodies {len(roots)}, sub bodies {len(subs)}")
    print("  D3 " + "; ".join(info) + f"; B1R root bodies {len(roots_b)}")
    check("D3 NEU and NEUB on: only the turn-1 user message changes (ends with the arm's text); sub-calls = B1R's; rows ok", ok_d3)
    # ---------------------------------------------------------------- L2b, G1b
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(os.path.join(HERE, "..", "..", "..", "..", "analysis-raw", "qwen3-tokenizer", "tokenizer.json"))
    nb = pb.NEU_B_TEXT
    ratio = len(nb) / len(mb.NEU_TEXT)
    n_tok = len(tok.encode(mb.MI_SEP + nb, add_special_tokens=False).ids)
    instr = [w for w in mb.INSTRUCTION_WORDS if has_word(nb, w)]
    sent = lambda s: {x.strip().rstrip(".").lower() for x in re.split(r"(?<=\.)\s+", s) if x.strip()}
    shared = (sent(nb) & sent(mb.NEU_TEXT)) - {"[harness note]"}
    print(f"  L2b NEU-B chars {len(nb)}, NEU-A chars {len(mb.NEU_TEXT)}, ratio {ratio:.4f}, tokens {n_tok}, "
          f"instruction words {len(instr)}, shared sentences {len(shared)}")
    check("L2b NEU-B: length within 5% of NEU-A, no instruction word, no question, bounded, no sentence of NEU-A",
          abs(ratio - 1) <= mb.NEU_TOL and not instr and "?" not in nb and len(mb.MI_SEP + nb) <= mb.MI_MAX_CHARS
          and n_tok <= 100 and not shared and nb != mb.NEU_TEXT)
    import pyarrow.parquet as pq
    sra = cb.load("subcall_repeat_analysis", os.path.join(HERE, "subcall_repeat_analysis.py"))
    labels, ctx = set(), []
    for p in ts.SHARDS:
        for x in pq.read_table(p, columns=["id", "context_window_text", "context_window_text_with_labels", "question"],
                               filters=[("id", "in", h40 + list(load_mod(texts["ps-a"], "ps_h40b").TASK_SETS["h40"]) + ids)]).to_pylist():
            labels |= {lab for *_, lab in sra.parse_lines(x["context_window_text_with_labels"], True) if lab}
            if x["id"] in ids:
                ctx.append((x["context_window_text"], x["question"]))
    terms = ["oolong", "codeqa", "longbench", "niah", "ruler", "needle", "haystack", "magic", "trec", "label", "category",
             "categories", "question type", "count", "frequent", "most common", "least common", "comparison", "numeric", "user",
             "date", "instance", "choice", "option", "multiple", "repository", "code", "function", "class ", "file",
             "(a)", "(b)", "a)", "b)", "letter", "review", "sentiment", "metaphor", "entailment", "imdb", "multinli"]
    blob = nb.lower()
    hits = [t for t in terms if t in blob] + [l for l in labels if len(l) >= 3 and re.search(r"\b" + re.escape(l.lower()) + r"\b", blob)]
    print(f"  G1b terms {len(terms)}, label names {len(labels)}; hits {len(hits)}")
    check("G1b generality: no benchmark, label, question-kind or task-specific string in NEU-B", not hits and labels)
    # ---------------------------------------------------------------- T1
    d_t = json.load(open(pb.TASKS_JSON))
    rows = pp.read_rows(SHARD_DIR)
    picks2, order2 = pp.draw(rows)
    pool = {ds: {r["id"] for r in rows[ds]} for ds in pp.DATASETS}
    mod = load_mod(texts["ps-a"], "ps_t1")
    other_sets = set().union(*(set(v) for k, v in mod.TASK_SETS.items() if k != "ps40"))
    other_json = set()
    for p in sorted(glob.glob(os.path.join(HERE, "*.json"))):
        if os.path.basename(p) != "ps_tasks.json":
            other_json |= json_ints(json.load(open(p)))
    sc = d_t["scan"]
    ok_t1 = ids == d_t["ps40"] == order2 and picks == d_t["picks"] == picks2 and len(ids) == len(set(ids)) == 40 \
        and hashlib.sha256(json.dumps(ids).encode()).hexdigest() == d_t["ps40_sha256"] \
        and {k: len(v) for k, v in picks.items()} == {"imdb": 14, "metaphors": 13, "multinli": 13} \
        and all(set(picks[ds]) <= pool[ds] for ds in pp.DATASETS) and not set(ids) & other_sets and not set(ids) & other_json \
        and sc["hits"] == 0 and sc["name_hits"] == 0 and sc["files"] > 0
    print(f"  T1 ids {len(ids)}, sha256 {d_t['ps40_sha256'][:16]}…, strata {[len(picks[k]) for k in sorted(picks)]}; overlap with "
          f"other task sets {len(set(ids) & other_sets)}, with other tools json {len(set(ids) & other_json)}; scan files {sc['files']}, "
          f"hits {sc['hits']}, name hits {sc['name_hits']}")
    check("T1 task list: recorded draw reproduced, strata 14/13/13, from the 16K rows, no overlap with used tasks, scan clean", ok_t1)
    # ---------------------------------------------------------------- N1
    mod.DATA_INFO.clear()
    tsk = mod.load_oolong_tasks(",".join(ts.SHARDS), ids)
    ok_n1 = [t["task_id"] for t in tsk] == [f"oolong_{i}" for i in ids] and all(t["context_len_tokens"] == 16384 for t in tsk) \
        and len(mod.DATA_INFO["shards"]) == 3 and all(s["sha256_matches"] is True for s in mod.DATA_INFO["shards"])
    print(f"  N1 tasks {len(tsk)}, shards {len(mod.DATA_INFO['shards'])}")
    check("N1 PS loader: 40 tasks from the local shards with every sha256 check", ok_n1)
    del tsk
    # ---------------------------------------------------------------- K1
    again = {k: pb.build(k) for k in pb.KERNELS}
    leaks = sum(c[i:i + 200] in t for t in texts.values() for c, _ in ctx for i in range(0, max(len(c) - 200, 1), 9000)) \
        + sum(q.strip() in t for t in texts.values() for _, q in ctx if len(q.strip()) >= 12)
    ok_k1 = all(texts[k] == again[k] and len(texts[k].encode()) < pb.MAX_BYTES for k in texts) and leaks == 0 and len(ctx) == 40
    for k, t in texts.items():
        want = pb.check_module(load_mod(t, f"k_{k.replace('-', '_')}"), k)
        h = hashlib.sha256(t.encode()).hexdigest()
        ok_k1 &= len(want) == 122 and sum(w.endswith("_B1R") for w in want) == 42 and (not pb.EXPECTED or pb.EXPECTED.get(k) == h)
        print(f"  {k}: sha256 {h}, {len(t.encode())} bytes, runs {len(want)}")
    print(f"  dataset text matches {leaks}; registered sha256 recorded: {bool(pb.EXPECTED)}")
    check("K1 ps-a, ps-b: rebuild, compile, < 1 MiB, check_module (122 runs), registered sha256, no dataset text", ok_k1)
    # ---------------------------------------------------------------- A1
    pa = cb.load("ps_analysis", os.path.join(HERE, "ps_analysis.py"))
    cg = pa.load("cg_analysis.py")
    inf = lambda r, td: {"budget": 1000, "src": "offline"}
    res = {}
    res["confirmed"] = pa.analyse(cg, synth_kernels(ids, "confirmed"), inf)["label"]
    res["null"] = pa.analyse(cg, synth_kernels(ids, "null"), inf)["label"]
    rev = pa.analyse(cg, synth_kernels(ids, "reversed"), inf)
    res["reversed"] = rev["label"]
    k = synth_kernels(ids, "confirmed")
    k["ps-a"]["rows"].pop(k["ps-a"]["want"][5])
    res["incomplete"] = pa.analyse(cg, k, inf)["label"]
    k = synth_kernels(ids, "confirmed")
    for i in [x for x in k["ps-b"]["want"] if x.endswith("_s1_B1R")][:2]:
        k["ps-b"]["rows"][i][0]["response"] = "other"
    res["det"] = pa.analyse(cg, k, inf)["label"]
    k = synth_kernels(ids, "confirmed")
    for i in k["ps-a"]["want"][:13]:
        k["ps-a"]["rows"][i][0]["status"] = "BadRequestError"
    res["status"] = pa.analyse(cg, k, inf)["label"]
    k = synth_kernels(ids, "confirmed")
    k["ps-a"]["rows"][[x for x in k["ps-a"]["want"] if x.endswith("_NEUB")][0]][0]["mi"] = {"inserted": 0}
    res["insert"] = pa.analyse(cg, k, inf)["label"]
    refused = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "ps_analysis.py"), "--raw", "x", "--tokenizer", "x",
                              "--out", os.path.join(tempfile.mkdtemp(), "o.json")], capture_output=True).returncode
    ok_a1 = res == {"confirmed": "CONFIRMED", "null": "NOT CONFIRMED", "reversed": "NOT CONFIRMED", "incomplete": "INCOMPLETE",
                    "det": "INVALID", "status": "INVALID", "insert": "INVALID"} and rev["primary_neu_a_minus_b1r"]["p"] < 0.05 \
        and refused == 3 and pa.RUN is False
    print(f"  A1 labels {res}; reversed p {rev['primary_neu_a_minus_b1r']['p']:.3g}; RUN=False exit {refused}")
    check("A1 analysis on synthetic kernels: CONFIRMED, NOT CONFIRMED, INCOMPLETE, INVALID; RUN = False refuses", ok_a1)
    print(f"{sum(RES)} / {len(RES)} PASS")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
