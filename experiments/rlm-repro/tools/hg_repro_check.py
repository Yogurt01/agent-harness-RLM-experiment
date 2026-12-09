"""Reproduction check of the generic HA runner on trec_coarse (2026-12-10; offline; no model or planner call, network
blocked and counted). Prints counts only (no label name, question, plan, reply or answer).

1. Label set: the metadata label set of trec_coarse (tools/dataset_config.metadata_label_set over all trec_coarse rows of
   the length in its shard) equals, in lower case, the header set of every HA window (ha_label_set) and the label set of
   tools/ha131_build.k131.
2. 16K: the generic runner built from version 32's ha-a (tools/hg_build.make_generic) re-executes the stored plan of each
   of the 144 rows of version 32 with HA_CODES; its answers equal those of the original ha-a runner and its scores equal
   the stored row scores; comparison fully correct = 72 of 96 (results/planner-harness-executor.md, primary test).
3. 131K: the generic runner built from version 33's ha131-a re-executes the stored plans of the 156 rows on all 20
   HA_SET_CODES sets; the set scores equal the stored ha_set_scores (and the original runner's); comparison cells fully
   correct = 1,276 of 2,000 (tools/parser2_k131.py's registered reproduction).
4. Every OOLONG-synth dataset at 16K (all rows in the shards): the metadata label set is read for the 9 supported
   datasets (imdb: Unsupported); where the header rule reads a set, it equals the metadata set; every window of a
   supported dataset is single-line (dataset_config.check_single_line), and imdb has a window that is not.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/hg_repro_check.py --shards '../../../rlm-cache/shards19/data/*.parquet' \\
      --out outputs/hg_repro_check.txt
"""
import argparse, glob, importlib.machinery, importlib.util, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SEEDS = ("1", "2", "3", "4")
COMPARISON = ("compare_two", "argmax", "argmin")


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def run(a):
    import pyarrow.parquet as pq
    p2k = load("parser2_k131", os.path.join(HERE, "parser2_k131.py"))
    p2k.block_network()
    dc = load("dataset_config", os.path.join(HERE, "dataset_config.py"))
    hg = load("hg_build", os.path.join(HERE, "hg_build.py"))
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    hb = load("ha131_build", os.path.join(HERE, "ha131_build.py"))
    an = load("ha131_analysis", os.path.join(HERE, "ha131_analysis.py"))
    try:
        hb.check_pinned()
        B, L, Kset, rows131 = hb.k131(a.shards)
        t131 = hb.build_text("ha131-a", a.shards)
    except hb.Fail as e:
        raise Fail(f"ha131_build: {e}")
    t16 = hab.build_text("ha-a")
    if hab.sha(t16) != hab.EXPECTED["ha-a"] or hb.sha(t131) != hb.EXPECTED["ha131-a"]:
        raise Fail("a base runner differs from its pinned sha256")
    sra = B["sra"]
    cols = ["id", "dataset", "num_labels", "context_window_id", "context_window_text", "context_window_text_with_labels",
            "question", "task", "answer_type", "answer"]
    by_len = {}
    for length in (16384, 131072):
        path = [p for p in sorted(glob.glob(a.shards)) if p.endswith(os.path.basename(dc.TREC["shard"][length]))]
        if len(path) != 1:
            raise Fail(f"trec_coarse shard at {length}")
        by_len[length] = [r for r in pq.read_table(path[0], columns=cols, filters=[("context_len", "=", length)]).to_pylist()
                          if r["dataset"] == "trec_coarse"]
    out = ["Generic HA runner: reproduction on trec_coarse (counts only)", ""]
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        orig16 = hg.load_text(t16, tmp, "ha_a")
        orig131 = hg.load_text(t131, tmp, "ha131_a")
        # 1. label sets
        meta = {n: dc.metadata_label_set(by_len[n], "trec_coarse") for n in by_len}
        if any(sorted(l.lower() for l in v) != list(L) for v in meta.values()):
            raise Fail("the metadata label set differs from ha131_build's label set")
        plans16 = [json.loads(l) for l in open(os.path.join(ROOT, an.S1_PLANS))]
        ids16 = {int(str(x["task_id"]).split("_")[1]) for x in plans16}
        rows16 = {f"oolong_{r['id']}": r for r in by_len[16384] if r["id"] in ids16}
        if len(rows16) != dc.TREC["ha_tasks_16k"] or len(plans16) != dc.TREC["ha_runs_16k"]:
            raise Fail("16K task or run count")
        hdr = 0
        wins = {}
        for R in (rows16, rows131):
            for x in R.values():
                wins.setdefault(x["context_window_text"], x)
        for t in wins:
            h = orig16.ha_label_set(t)
            if h is None or sorted(l.lower() for l in h) != list(L):
                raise Fail("a window's header set differs from the metadata set")
            hdr += 1
        out.append(f"label set: metadata set = header set (lower case) in {hdr} of {len(wins)} HA windows; = ha131_build "
                   f"label set; {len(L)} labels")
        # 2. 16K
        wl16 = dc.window_labels(list(rows16.values()), "trec_coarse", vocab_rows=by_len[16384])
        gen16 = hg.load_text(hg.make_generic(t16, wl16), tmp, "hg16")
        same_ans = same_score = fc_comp16 = 0
        comp16 = set()
        for x in plans16:
            t = str(x["task_id"])
            r = rows16[t]
            gold = {"answer": str(r["answer"]), "answer_type": r["answer_type"]}
            plan = an.row_plan(x, L)
            ans_o = ans_g = None
            if plan is not None:
                ans_o, fo = orig16.ha_execute(r["context_window_text"], plan)
                ans_g, fg = gen16.ha_execute(r["context_window_text"], plan)
                if fg.get("ha_label_ok") != 1 or fo != fg:
                    raise Fail("16K executor fields differ")
            same_ans += ans_o == ans_g
            sc = gen16.oolong_synth_score(gold, "" if ans_g is None else f"Answer: {ans_g}")
            same_score += sc == x["score"]
            if sra.scope_rule(r["question"], r["task"], r["answer_type"], L)["kind"] in COMPARISON:
                comp16.add(t)
                fc_comp16 += sc == 1.0
        fc16 = sum(x["score"] == 1.0 for x in plans16)
        out.append(f"16K (version 32, {len(plans16)} runs): generic answers = original in {same_ans}; generic scores = stored "
                   f"row scores in {same_score}; stored fully correct {fc16} of {len(plans16)}; comparison fully correct (generic) "
                   f"{fc_comp16} of {4 * len(comp16)} (registered {dc.TREC['v32_comparison_fc'][0]} of "
                   f"{dc.TREC['v32_comparison_fc'][1]})")
        res["16K"] = (same_ans == same_score == len(plans16) and len(comp16) == dc.TREC["comparison_tasks"][16384]
                      and (fc_comp16, 4 * len(comp16)) == dc.TREC["v32_comparison_fc"])
        # 3. 131K
        by131 = {(str(x["task_id"]), str(x["seed"])): x for x in map(json.loads, open(os.path.join(ROOT, p2k.HA131_DIR, "results.jsonl")))}
        if len(by131) != dc.TREC["ha_runs_131k"]:
            raise Fail("131K run count")
        full131 = [r for r in by_len[131072] if f"oolong_{r['id']}" in rows131]
        if len(full131) != len(rows131):
            raise Fail("131K rows")
        wl131 = dc.window_labels(full131, "trec_coarse", vocab_rows=by_len[131072])
        gen131 = hg.load_text(hg.make_generic(t131, wl131), tmp, "hg131")
        if gen131.HA_SET_CODES != orig131.HA_SET_CODES or len(gen131.HA_SET_CODES) != 20:
            raise Fail("HA_SET_CODES changed")
        texts = {t: x["context_window_text"] for t, x in rows131.items()}
        gold = {t: {"answer": str(x["answer"]), "answer_type": x["answer_type"]} for t, x in rows131.items()}
        ss_g = an.set_scores_of(by131, texts, gold, L, gen131, gen131.HA_SET_CODES)
        ss_o = an.set_scores_of(by131, texts, gold, L, orig131, orig131.HA_SET_CODES)
        eq_stored = sum(ss_g[k] == x["ha_set_scores"] for k, x in by131.items())
        eq_orig = sum(ss_g[k] == ss_o[k] for k in by131)
        kinds = hb.task_kinds(rows131, L, sra)
        comp = [t for t in sorted(rows131) if kinds[t][0] in COMPARISON and kinds[t][1]]
        if len(comp) != dc.TREC["comparison_tasks"][131072]:
            raise Fail("131K comparison task count")
        cells = sum(v == 1.0 for t in comp for s in SEEDS for v in ss_g[(t, s)])
        out.append(f"131K (version 33, {len(by131)} runs x 20 sets): generic set scores = stored ha_set_scores in {eq_stored}; "
                   f"= original runner in {eq_orig}; comparison cells fully correct {cells} of {80 * len(comp)} "
                   f"(registered {dc.TREC['k131_cells_old'][0]} of {dc.TREC['k131_cells_old'][1]})")
        res["131K"] = eq_stored == eq_orig == len(by131) and (cells, 80 * len(comp)) == dc.TREC["k131_cells_old"]
        # 4. every dataset at 16K: metadata label set, header agreement, single-line windows
        rows_all = []
        for p_ in sorted(glob.glob(a.shards)):
            rows_all += pq.read_table(p_, columns=["dataset", "num_labels", "context_window_id", "context_window_text",
                                                   "context_window_text_with_labels"],
                                      filters=[("context_len", "=", 16384)]).to_pylist()
        out.append("")
        out.append("16K, all datasets | labels from metadata | header set read / = metadata set | windows single-line")
        ok4 = True
        for ds in sorted(dc.DATASETS):
            R = [r for r in rows_all if r["dataset"] == ds]
            wins = {r["context_window_id"]: r for r in R}
            try:
                labs = dc.metadata_label_set(R, ds)
                nl = str(len(labs))
            except dc.Unsupported:
                labs, nl = None, "unsupported"
            hdr = [orig16.ha_label_set(r["context_window_text"]) for r in wins.values()]
            eq = sum(h is not None and labs is not None and sorted(l.lower() for l in h) == sorted(l.lower() for l in labs) for h in hdr)
            single = 0
            for r in wins.values():
                try:
                    dc.check_single_line(r["context_window_text"], r["context_window_text_with_labels"])
                    single += 1
                except dc.Fail:
                    pass
            out.append(f"{ds} | {nl} | {sum(h is not None for h in hdr)} / {eq} of {len(wins)} | {single} of {len(wins)}")
            if dc.DATASETS[ds]["supported"]:
                ok4 &= labs is not None and single == len(wins) and eq == sum(h is not None for h in hdr)
                ok4 &= (sum(h is not None for h in hdr) == len(wins)) == dc.DATASETS[ds]["header"]
            else:
                ok4 &= single < len(wins)
        res["datasets"] = ok4
    out.append("")
    out.append("RESULT: " + ("REPRODUCED" if all(res.values()) else "NOT REPRODUCED") + f" (16K {res['16K']}, 131K {res['131K']}, datasets {res['datasets']})")
    out.append(f"model or network calls made by this check: {p2k.CALLS['n']}")
    text = "\n".join(out)
    hits = sra.output_scan(text, set(L), B["questions"])
    if hits[0] or hits[1]:
        raise Fail(f"output scan: {hits[0]} label names, {hits[1]} questions")
    return text, all(res.values())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        text, ok = run(a)
    except Exception as e:
        if type(e).__name__ != "Fail":
            raise
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
