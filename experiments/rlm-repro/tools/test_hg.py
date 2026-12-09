"""Tests of the per-dataset configuration (tools/dataset_config.py) and the generic HA runner (tools/hg_build.py), 2026-12-10.
Synthetic windows with fake label names generated at run time (random letters; 2, 3, 4 and 10 labels; a pair where one
name is a substring of the other); no dataset text, no model call (the planner call of ha_run_one goes to an in-process
fake `openai` module). Prints check names and PASS / FAIL only.

C1  config: 10 datasets; imdb and unknown names -> Unsupported (imdb with its reason); the trec_coarse constants equal
    the registered tools' values (runner shards, kb_analysis.SHARD, ha131_build.SHARD_131K, ha_build.HA_TASKS,
    ha131_build.HA131_TASKS); shards() of trec_coarse at 16K / 131K = the runner's shards and sha256; every supported
    dataset has one inventory group at 16K.
C2  metadata_label_set: the sorted vocabulary over all rows; Fail on num_labels mismatch, a configured-count mismatch,
    names that differ only in case, more than 10 labels; Unsupported for imdb.
C3  check_single_line / window_labels: Fail when an item spans several lines; one entry per window sha256.
G1  make_generic: anchors once; ha_label_set defined but not called; refuses 1 or 11 labels; byte-identical rebuild.
G2  generic ha_execute on header-less windows with fake labels (2, 3 with a substring pair, 10 labels): compare_two,
    argmax, argmin, count_one, user scope and unknown codes equal an independent count; a window missing from the table
    -> ha_label_ok 0.
G3  ha_parse_plan with fake labels: case-insensitive copy -> ok; a label outside the metadata set -> invalid.
G4  ha_run_one with a fake planner reply on a header-less window: plan ok, codes, answer and score as expected.
P1  registered parser (sf_analysis.parse_r1 + strategy_analysis.parse_label) on fake labels with a substring pair:
    whole-word matching separates them; parser 2 is not loaded by dataset_config or hg_build.
R1  strategy_analysis.py:351 lies in main() (a post hoc trajectory analysis); kernel/run_rlm.py, the labelling kernel
    sources and the built HA runner neither import strategy_analysis nor call its main(); the runner's
    question_instruction is generic for every non-trec_coarse dataset.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_hg.py
"""
import ast, glob, hashlib, importlib.machinery, importlib.util, json, os, random, sys, tempfile, types
from collections import Counter
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
RNG = random.Random(20261210)
RESULTS = []


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def check(name, fn):
    try:
        fn()
        RESULTS.append((name, True))
        print(f"{name}: PASS")
    except Exception as e:  # report the type only (no data)
        RESULTS.append((name, False))
        print(f"{name}: FAIL ({type(e).__name__}: {str(e)[:120]})")


def fake_word(n=6):
    return "".join(RNG.choice("bcdfghjklmnpqrstvwxz") + RNG.choice("aeiou") for _ in range(n // 2))


def fake_labels(k, words=1, substring_pair=False):
    labs = set()
    while len(labs) < k:
        labs.add(" ".join(fake_word() for _ in range(words)))
    labs = sorted(labs)
    if substring_pair:
        labs[1] = "un" + labs[0]
    return sorted(labs)


def fake_window(labels, n, users=("101", "202", "303"), multiline=False, header=False):
    """(unlabelled text, labelled text, [(user, label)]) of n synthetic lines."""
    lines_u, lines_l, truth = [], [], []
    if header:
        lines_u.append("Header line without a category list.")
        lines_l.append(lines_u[-1])
    for i in range(n):
        u = RNG.choice(users)
        lab = RNG.choice(labels)
        inst = f"{fake_word(8)} {i}" + (f"\n{fake_word(10)}" if multiline and i == 1 else "")  # an item over two lines
        head = f"Date: Jan {1 + i % 28:02d}, 2023 || User: {u} || Instance: {inst}"
        lines_u.append(head)
        lines_l.append(f"{head} || Label: {lab}")
        truth.append((u, lab))
    return "\n".join(lines_u), "\n".join(lines_l), truth


def row(dataset, labels, n=30, num_labels=None, **kw):
    t, tl, truth = fake_window(labels, n, **kw)
    return {"dataset": dataset, "num_labels": len(labels) if num_labels is None else num_labels,
            "context_window_text": t, "context_window_text_with_labels": tl}, truth


def main():
    dc = load("dataset_config", os.path.join(HERE, "dataset_config.py"))
    hg = load("hg_build", os.path.join(HERE, "hg_build.py"))

    def c1():
        assert len(dc.DATASETS) == 10
        for bad in ("imdb", "no_such_dataset"):
            try:
                dc.config(bad)
                raise AssertionError("no Unsupported")
            except dc.Unsupported as e:
                assert bad != "imdb" or "several lines" in str(e)
        r = load("runner_base", os.path.join(ROOT, "kernel", "run_rlm.py"))
        for n in (16384, 131072):
            assert r.OOLONG_SHARDS[n][0] == dc.TREC["shard"][n]
            assert dc.shards("trec_coarse", n) == [r.OOLONG_SHARDS[n]]
        assert load("kb_analysis", os.path.join(HERE, "kb_analysis.py")).SHARD == dc.TREC["shard"][16384]
        hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
        assert dc.TREC["shard"][131072].endswith(hb.SHARD_131K)
        assert len(load("ha_build", os.path.join(HERE, "ha_build.py")).HA_TASKS) == dc.TREC["ha_tasks_16k"]
        assert 4 * len(hb.HA131_TASKS) == dc.TREC["ha_runs_131k"]
        for ds, c in dc.DATASETS.items():
            if c["supported"]:
                assert dc.shards(ds, 16384)
    check("C1 config and trec_coarse constants", c1)

    def c2():
        rows = []
        for k, ds in ((2, "spam"), (3, "multinli"), (4, "agnews"), (10, "yahoo")):
            labs = fake_labels(k, words=1 if k < 10 else 3)
            rs = [row(ds, labs)[0] for _ in range(3)]
            rows += rs
            assert dc.metadata_label_set(rows, ds) == sorted(labs)
            # a label that occurs in one window only is still in the vocabulary
        labs = fake_labels(2)
        try:
            dc.metadata_label_set([row("spam", labs, num_labels=3)[0]], "spam")
            raise AssertionError("num_labels mismatch accepted")
        except dc.Fail:
            pass
        try:
            dc.metadata_label_set([row("multinli", fake_labels(2))[0]], "multinli")
            raise AssertionError("configured count mismatch accepted")
        except dc.Fail:
            pass
        x = fake_labels(1)[0]
        try:
            dc.metadata_label_set([row("spam", [x, x.upper()])[0]], "spam")
            raise AssertionError("case duplicates accepted")
        except dc.Fail:
            pass
        dc.DATASETS["fake11"] = {"split": "test", "num_labels": 11, "instruction": "instance", "header": False, "supported": True}
        try:
            dc.metadata_label_set([row("fake11", fake_labels(11))[0]], "fake11")
            raise AssertionError("11 labels accepted")
        except dc.Fail:
            pass
        finally:
            del dc.DATASETS["fake11"]
        try:
            dc.metadata_label_set([row("imdb", fake_labels(2))[0]], "imdb")
            raise AssertionError("imdb accepted")
        except dc.Unsupported:
            pass
    check("C2 metadata label set", c2)

    def c3():
        labs = fake_labels(2)
        good, _ = row("spam", labs)
        bad, _ = row("spam", labs, multiline=True)
        assert dc.check_single_line(good["context_window_text"], good["context_window_text_with_labels"]) == 30
        for f in (lambda: dc.check_single_line(bad["context_window_text"], bad["context_window_text_with_labels"]),
                  lambda: dc.window_labels([good, bad], "spam")):
            try:
                f()
                raise AssertionError("multi-line item accepted")
            except dc.Fail:
                pass
        wl = dc.window_labels([good, row("spam", labs)[0]], "spam")
        assert len(wl) == 2 and all(v == sorted(labs) for v in wl.values())
    check("C3 single-line items", c3)

    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    base = hab.build_text("ha-a")
    tmp = tempfile.mkdtemp()
    cases = []
    for k, words, sub in ((2, 1, False), (3, 1, True), (10, 3, False)):
        labs = fake_labels(k, words=words, substring_pair=sub)
        t, tl, truth = fake_window(labs, 40, header=True)
        cases.append((labs, t, truth))
    wl = {hashlib.sha256(t.encode()).hexdigest(): list(labs) for labs, t, _ in cases}
    gen = {}

    def g1():
        a = hg.make_generic(base, wl)
        assert a == hg.make_generic(base, wl)
        assert a.count("ha_label_set(") == 1 and a.count("ha_window_labels(") == 3
        for bad in ({"x": ["a"]}, {"x": [str(i) for i in range(11)]}):
            try:
                hg.make_generic(base, bad)
                raise AssertionError("bad label count accepted")
            except hg.Fail:
                pass
        gen["m"] = hg.load_text(a, tmp, "hg_test_runner")
    check("G1 generic build", g1)

    def g2():
        m = gen["m"]
        for labs, t, truth in cases:
            canon = sorted(l.lower() for l in labs)
            codes = []
            for u, lab in truth:
                codes.append("u" if RNG.random() < 0.1 else str(canon.index(lab.lower())))
            cb = {hashlib.sha256(t.encode()).hexdigest(): "".join(codes)}
            pairs_all = [(u, None if c == "u" else canon[int(c)]) for (u, _), c in zip(truth, codes)]
            for users in ([], ["101"]):
                pairs = [p for p in pairs_all if not users or p[0] in users]
                cnt = Counter(l for _, l in pairs if l is not None)
                a, b = canon[0], canon[1]
                ans, f = m.ha_execute(t, {"operation": "compare_two", "labels": [a, b], "users": users}, cb)
                exp = "more common than" if cnt[a] > cnt[b] else "less common than" if cnt[a] < cnt[b] else "same frequency as"
                assert f["ha_label_ok"] == 1 and f["ha_in_scope_lines"] == len(pairs) and ans == exp
                ans, _ = m.ha_execute(t, {"operation": "count_one", "labels": [a], "users": users}, cb)
                assert ans == str(cnt[a])
                for op, fn in (("argmax", max), ("argmin", min)):
                    ans, _ = m.ha_execute(t, {"operation": op, "labels": canon, "users": users}, cb)
                    best = fn(cnt[c] for c in canon)
                    top = [c for c in canon if cnt[c] == best]
                    assert ans == (top[0] if len(top) == 1 else None)
            assert m.ha_label_set(t) is None  # the header rule would have failed on these windows
        ans, f = m.ha_execute("Date: Jan 01, 2023 || User: 1 || Instance: x", {"operation": "count_one", "labels": ["x"], "users": []}, {})
        assert ans is None and f == {"ha_label_ok": 0}
    check("G2 generic executor on fake labels", g2)

    def g3():
        m = gen["m"]
        labs = cases[1][0]
        st, p = m.ha_parse_plan(json.dumps({"operation": "compare_two", "labels": [labs[1].upper(), labs[0]], "users": []}), labs)
        assert st == "ok" and p["labels"] == [labs[1].lower(), labs[0].lower()]
        st, p = m.ha_parse_plan(json.dumps({"operation": "count_one", "labels": [fake_word(12)], "users": []}), labs)
        assert st == "invalid"
    check("G3 plan parser with metadata labels", g3)

    def g4():
        m = gen["m"]
        labs, t, truth = cases[0]
        canon = sorted(l.lower() for l in labs)
        sh = hashlib.sha256(t.encode()).hexdigest()
        m.HA_CODES[sh] = "".join(str(canon.index(l.lower())) for _, l in truth)
        cnt = Counter(l.lower() for _, l in truth)
        reply = json.dumps({"operation": "count_one", "labels": [labs[0]], "users": []})

        class _Client:
            def __init__(self, **kw):
                self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

            def _create(self, **kw):
                msg = types.SimpleNamespace(content=reply)
                return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg, finish_reason="stop")],
                                             usage=types.SimpleNamespace(prompt_tokens=10, completion_tokens=5))
        fake = types.ModuleType("openai")
        fake.OpenAI = _Client
        saved = sys.modules.get("openai")
        sys.modules["openai"] = fake
        try:
            task = {"task_id": "oolong_1", "kind": "oolong", "gold": None, "context_chars": len(t), "answer_type": "ANSWER_TYPE.NUMERIC",
                    "context_len_tokens": None, "prompt": t, "root_prompt": "question",
                    "datapoint": {"answer": f"[{cnt[canon[0]]}]", "answer_type": "ANSWER_TYPE.NUMERIC"}}
            args = types.SimpleNamespace(model="m", base_url="http://127.0.0.1:9/v1", depth1_patches=False, root_max_tokens=64)
            r = m.ha_run_one(task, args, Path(tmp), 1, "_t", 20000)
        finally:
            if saved is None:
                del sys.modules["openai"]
            else:
                sys.modules["openai"] = saved
            del m.HA_CODES[sh]
        assert r["status"] == "ok" and r["plan_status"] == "ok" and r["ha_label_ok"] == 1
        assert r["plan_label_codes"] == [canon.index(labs[0].lower())] and r["score"] == 1.0
        assert r["response"] == f"Answer: {cnt[canon[0]]}"
    check("G4 ha_run_one with a fake planner", g4)

    def p1():
        sfa = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
        st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
        labs = [l.lower() for l in cases[1][0]]
        short = [l for l in labs if "un" + l in labs][0]
        long_ = "un" + short
        other = [l for l in labs if l not in (short, long_)][0]
        reply = f"1: {long_}\n2: {short}\n3: **{other}**\n4: {short.upper()}\n5: {fake_word(10)}"
        assert sfa.parse_r1(reply, 5, labs, st.parse_label) == [long_, short, other, short, None]
        for f in ("dataset_config.py", "hg_build.py"):
            src = open(os.path.join(HERE, f)).read()
            assert 'load("parser2"' not in src and "import parser2" not in src and "parse2(" not in src
    check("P1 registered parser on fake labels", p1)

    def r1():
        src = open(os.path.join(HERE, "strategy_analysis.py")).read()
        tree = ast.parse(src)
        fn = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.lineno <= 351 <= n.end_lineno]
        assert fn == ["main"], fn
        assert 'r["dataset"] == "trec_coarse"' in src.splitlines()[350]
        texts = [open(os.path.join(ROOT, "kernel", "run_rlm.py")).read(), base]
        texts += [open(p).read() for p in glob.glob(os.path.join(ROOT, "kernel_labelcheck", "*.py"))]
        for t in texts:
            assert "import strategy_analysis" not in t and 'load("strategy_analysis"' not in t
            assert "strategy_analysis.main" not in t and "sa.main(" not in t
        r = load("runner_base2", os.path.join(ROOT, "kernel", "run_rlm.py"))
        neutral = {r.question_instruction(ds) for ds in dc.DATASETS if ds != "trec_coarse"}
        assert neutral == {r._INSTANCE_INSTRUCTION} and r.question_instruction("trec_coarse") == r._QUESTION_INSTRUCTION
    check("R1 strategy_analysis.py:351 off the HA and d1 run paths", r1)

    n_ok = sum(ok for _, ok in RESULTS)
    print(f"{n_ok} of {len(RESULTS)} PASS")
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
