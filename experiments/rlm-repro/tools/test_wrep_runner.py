"""Checks of the runner for the window-replication experiment (PROPOSED 2026-11-03): COUNTS ONLY (never prints or saves
context text, questions, labels, gold answers or prompts).

A. Constants (no data): task set "wrep40" = tools/window_pick.json task order; groups, shards and reference sha256 =
   tools/oolong_inventory.json; PHASES, cap and the bootstrap's worker command (since 2026-11-05 read from the runner's
   version-15 comment block); the trec_coarse groups unchanged.
B. With local shard copies (--shards, comma-separated; the four test shards and validation-00003): the 40 tasks load,
   every shard hash matches, each row has its group's dataset and length, the root prompt uses the dataset-neutral
   instruction (trec_coarse: the upstream one), per-dataset label-set sizes, label names all named in each window's
   header, OracleTable questions with gold per task (counts), and an existing task set (h40) loads exactly as with the
   previous runner (--old-runner; prompts, root prompts and datapoints compared in memory).
C. Scorer check on the 40 tasks, per answer type (synthetic replies built in memory from the gold value and the label
   set; only pass counts are printed): gold parses; the bare gold and "Answer: <gold>" score 1; NUMERIC gold +- 1 scores
   0.75 and +- 2 0.5625; COMPARISON: the other phrases score 0 (some RELATIVE_FREQ golds are the two-word forms "more
   common" / "less common": then the other forms score 0 and "<gold> than" scores 1); LABEL: every other label scores 0 (a wrong label
   that scores 1 is counted as a substring collision); USER: another user id of the window scores 0 (collisions counted).

Usage (from experiments/rlm-repro/):
    .venv/bin/python -I tools/test_wrep_runner.py [--shards a.parquet,b.parquet,... --old-runner <copy of run_rlm.py>]
"""
import argparse, importlib.util, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def part_a(r):
    pick = json.load(open(os.path.join(HERE, "window_pick.json")))
    inv = json.load(open(os.path.join(HERE, "oolong_inventory.json")))
    check("A1 wrep40 = window_pick.json task order (40 ids)", r.TASK_SETS["wrep40"] == pick["task_order"] and len(pick["task_order"]) == 40)
    groups = {(g["split"], g["dataset"], g["context_len"]): g for g in inv["groups"]}
    ok = all(r.OOLONG_GROUP_SHARDS[k] == [s["path"] for s in groups[k]["shards"]] for k in r.OOLONG_GROUP_SHARDS)
    check("A2 shards of every group = inventory", ok)
    ok = all(r.OOLONG_SHARD_SHA256S[p] == inv["shards"][p]["lfs_sha256"] for p in r.OOLONG_SHARD_SHA256S)
    check("A3 reference sha256 of every shard = inventory LFS sha256", ok)
    wins = {(w["dataset"]): sorted(i for v in pick["windows"] if v["dataset"] == w["dataset"] for i in v["task_ids"]) for w in pick["windows"]}
    check("A4 WREP_DATASETS = window_pick.json windows", r.WREP_DATASETS == wins)
    check("A5 every wrep task -> (test, its dataset, 16384)", all(r.TASK_GROUPS[i] == ("test", ds, 16384) for ds, v in wins.items() for i in v))
    old = {n: (name, ref) for n, (name, ref) in r.OOLONG_SHARDS.items()}
    check("A6 trec_coarse groups unchanged (3 lengths, same shards and sha256)",
          old == {16384: ("data/validation-00003-of-00009.parquet", "ad294595113adc6c2bb7bbe5ef696ebddc8f32c045d7b7e4f7fd595a7f424a67"),
                  65536: ("data/validation-00006-of-00009.parquet", "5a7464d45c5ea30aa11817412c0e0d1415b217e2f5b8a5dc495f853df6ce9f28"),
                  131072: ("data/validation-00007-of-00009.parquet", "9dc9f46b624bc977bef1cd250dd2bb7efa7ec27c75aac4d18b71c31665484f1b")}
          and all(r.TASK_GROUPS[i] == ("validation", "trec_coarse", n) for i, n in r.TASK_LENGTHS.items() if i not in r.OOLONG_IDS_WREP))
    # Since 2026-11-05 the runner's PHASES hold the H1/H2 session; version 15's phases and cap are kept there as a comment
    # block, which is evaluated here with the runner's constants and checked as before (A7-A9).
    src = open(os.path.join(HERE, "..", "kernel", "run_rlm.py")).read()
    head, tail = "# Version 15 (window replication; APPROVED 2026-11-03) used PHASES = [", "# with KAGGLE_BUDGET_S 41400."
    block = src.split(head, 1)[1].split(tail, 1)[0] if head in src and tail in src.split(head, 1)[1] else ""
    expr = "[" + "\n".join(l.lstrip()[2:] if l.lstrip().startswith("# ") else l.lstrip().lstrip("#") for l in block.splitlines())
    try:
        ph = eval(expr, vars(r))
    except Exception:
        ph = [{}]
    check("A7 PHASES (version 15, runner comment): one phase wrep/, depths 0,1, arms P,L, seeds 1-4, scored, no oracle, no run list",
          len(ph) == 1 and ph[0]["out"] == "wrep" and ph[0]["depths"] == "0,1" and ph[0]["arms"] == "P,L"
          and ph[0]["configs"] == "20000:1,20000:2,20000:3,20000:4" and ph[0]["task_set"] == "wrep40"
          and not ph[0]["no_score"] and not ph[0].get("oracle") and not ph[0].get("only") and not ph[0].get("start_guard_s"))
    check("A8 cap 41,400 s recorded in the runner comment, MAX_MODEL_LEN 32768, patches on",
          bool(block) and r.MAX_MODEL_LEN == 32768 and r.DEPTH1_PATCHES)
    cmd = r.worker_cmd(ph[0], "py", "s.py", "http://x/v1", "m", 123.0)
    check("A9 worker command: --depths 0,1 --arms P,L --task-set wrep40, no --oracle/--only-run-ids/--no-score",
          cmd[cmd.index("--depths") + 1] == "0,1" and cmd[cmd.index("--arms") + 1] == "P,L"
          and cmd[cmd.index("--task-set") + 1] == "wrep40" and not {"--oracle", "--only-run-ids", "--no-score", "--oracle-q"} & set(cmd))
    check("A10 instructions: trec_coarse upstream, other datasets neutral",
          r.question_instruction("trec_coarse") == r._QUESTION_INSTRUCTION and r.question_instruction("yahoo") == r._INSTANCE_INSTRUCTION
          and r._QUESTION_INSTRUCTION != r._INSTANCE_INSTRUCTION)
    return pick


def part_b(r, shards, old_path):
    import pyarrow.parquet as pq

    tasks = r.load_oolong_tasks(shards, r.TASK_SETS["wrep40"], oracle=True)
    info = dict(r.DATA_INFO)
    check("B1 40 tasks loaded in task-set order", [t["task_id"] for t in tasks] == [f"oolong_{i}" for i in r.TASK_SETS["wrep40"]])
    check("B2 4 shards, all sha256 match", len(info["shards"]) == 4 and all(s["sha256_matches"] for s in info["shards"]))
    check("B3 root prompts use the neutral instruction", all(t["root_prompt"].startswith(r._INSTANCE_INSTRUCTION + "\n\nQuestion: ") for t in tasks))
    print(f"     label-set sizes per dataset: {info['label_set_sizes']}")
    check("B4 label-set sizes app_reviews 2, formality 2, negation 2, yahoo 10",
          info["label_set_sizes"] == {"app_reviews": 2, "formality": 2, "negation": 2, "yahoo": 10})
    rows = {}
    for p in shards.split(","):
        for x in pq.read_table(p, columns=["id", "dataset", "context_window_id", "context_window_text",
                                           "context_window_text_with_labels"]).to_pylist():
            rows[int(x["id"])] = x
    by_win = defaultdict(list)
    for i in r.TASK_SETS["wrep40"]:
        by_win[(rows[i]["dataset"], rows[i]["context_window_id"])].append(i)
    check("B5 8 windows x 5 tasks", len(by_win) == 8 and all(len(v) == 5 for v in by_win.values()))
    hdr_ok = True
    for (ds, w), ids in by_win.items():
        x = rows[ids[0]]
        lines = x["context_window_text"].splitlines()
        first = next(k for k, l in enumerate(lines) if r.ORACLE_MARKER in l)
        header = "\n".join(lines[:first]).lower()
        labs = set(r.oracle_label_set(next(p for p in shards.split(",") if any(int(y) == ids[0] for y in
                   pq.read_table(p, columns=["id"]).column("id").to_pylist())), ds))
        hdr_ok &= all(l.lower() in header for l in labs) and all(rows[i]["context_window_text"] == x["context_window_text"] for i in ids)
    check("B6 every label name of the dataset is named in each window's header; one context per window", hdr_ok)
    q = [(len(t["oracle_table"].questions), sum(t["oracle_table"].gold.get(z) is not None for z in t["oracle_table"].questions)) for t in tasks]
    print(f"     OracleTable questions per task: min {min(a for a, _ in q)}, max {max(a for a, _ in q)}; with gold: min {min(b for _, b in q)}, max {max(b for _, b in q)}")
    check("B7 every task has OracleTable questions with gold", all(b > 0 for _, b in q))
    if old_path:
        old = load("old_runner", old_path)
        trec = [p for p in shards.split(",") if os.path.basename(p) == "validation-00003-of-00009.parquet"]
        new_t = r.load_oolong_tasks(trec[0], r.TASK_SETS["h40"], oracle=True, noisy=True)
        old_t = old.load_oolong_tasks(trec[0], old.TASK_SETS["h40"], oracle=True, noisy=True)
        same = len(new_t) == len(old_t) == 40 and all(
            a["task_id"] == b["task_id"] and a["prompt"] == b["prompt"] and a["root_prompt"] == b["root_prompt"]
            and a["datapoint"] == b["datapoint"] and a["oracle_labels"] == b["oracle_labels"]
            and a["oracle_table"].questions == b["oracle_table"].questions and a["oracle_table"].gold == b["oracle_table"].gold
            for a, b in zip(new_t, old_t))
        check("B8 h40 loads exactly as with the previous runner (prompt, root prompt, datapoint, oracle table, labels)", same)
    return tasks, rows


def part_c(r, tasks, rows, shards):
    import pyarrow.parquet as pq

    phrases = list(r.COMPARISON_PHRASES)
    stats = defaultdict(Counter)
    labels_of = {}
    for t in tasks:
        i = int(t["task_id"].split("_")[1])
        ds = rows[i]["dataset"]
        if ds not in labels_of:
            p = next(p for p in shards.split(",") if os.path.basename(p) == r.OOLONG_GROUP_SHARDS[("test", ds, 16384)][0].split("/")[1])
            labels_of[ds] = r.oracle_label_set(p, ds)
        at = t["answer_type"].replace("ANSWER_TYPE.", "")
        st = stats[at]
        st["tasks"] += 1
        dp = t["datapoint"]
        try:
            import ast
            gold = str(ast.literal_eval(dp["answer"])[0])
            st["gold_parses"] += 1
        except Exception:
            gold = dp["answer"]
        sc = lambda out: r.oolong_synth_score(dp, out)
        st["bare_gold_1"] += sc(gold) == 1.0
        st["answer_gold_1"] += sc(f"Answer: {gold}") == 1.0
        if at == "NUMERIC":
            g = int(gold)
            st["plus_minus_1_is_0.75"] += sc(f"Answer: {g + 1}") == 0.75 and sc(f"Answer: {max(g - 1, 0)}") in (0.75, 1.0 if g == 0 else 0.75)
            st["plus_2_is_0.5625"] += sc(f"Answer: {g + 2}") == 0.5625
        elif at == "COMPARISON":
            short = ["more common", "less common"]  # the two-word gold form of some RELATIVE_FREQ questions
            st["gold_is_a_phrase"] += gold in phrases
            st["gold_is_two_word_form"] += gold in short
            if gold in phrases:
                st["other_phrases_0"] += all(sc(f"Answer: {p}") == 0.0 for p in phrases if p != gold)
            elif gold in short:
                st["other_phrases_0"] += all(sc(f"Answer: {p}") == 0.0 for p in phrases + short
                                             if p not in (gold, gold + " than"))
                st["two_word_gold_with_than_1"] += sc(f"Answer: {gold} than") == 1.0
        elif at == "LABEL":
            labs = labels_of[ds]
            st["gold_in_label_set"] += gold in labs
            wrong = [l for l in labs if l != gold]
            hits = sum(sc(f"Answer: {l}") == 1.0 for l in wrong)
            st["other_labels_0"] += hits == 0
            st["tasks_with_substring_collision"] += hits > 0
        elif at == "USER":
            users = sorted({m for m in re.findall(r"User: ?(\d+)", rows[i]["context_window_text"])})
            st["gold_is_a_user_of_the_window"] += gold in users
            others = [u for u in users if u != gold]
            coll = sum(sc(f"Answer: {u}") == 1.0 for u in others)
            st["other_users_0"] += coll == 0
            st["tasks_with_user_id_collision"] += coll > 0
            st["other_user_ids_checked"] += len(others)
    for at in sorted(stats):
        print(f"     {at}: {dict(stats[at])}")
    ok = all(s["gold_parses"] == s["tasks"] == s["bare_gold_1"] == s["answer_gold_1"] for s in stats.values())
    check("C1 every gold parses; bare gold and 'Answer: <gold>' score 1", ok)
    n = stats["NUMERIC"]
    check("C2 NUMERIC: +-1 -> 0.75, +2 -> 0.5625", n["plus_minus_1_is_0.75"] == n["tasks"] == n["plus_2_is_0.5625"])
    c = stats["COMPARISON"]
    check("C3 COMPARISON: gold is a phrase or its two-word form ('more common' / 'less common'); the other phrases and forms "
          "score 0; a two-word gold followed by 'than' scores 1",
          c["gold_is_a_phrase"] + c["gold_is_two_word_form"] == c["tasks"] == c["other_phrases_0"]
          and c["two_word_gold_with_than_1"] == c["gold_is_two_word_form"])
    lab = stats["LABEL"]
    check("C4 LABEL: gold in the label set", lab["gold_in_label_set"] == lab["tasks"])
    print(f"INFO C5 LABEL tasks where a wrong label scores 1 (substring collision of label names): {lab['tasks_with_substring_collision']} of {lab['tasks']}")
    u = stats["USER"]
    check("C6 USER: gold is a user id of the window", u["gold_is_a_user_of_the_window"] == u["tasks"])
    print(f"INFO C7 USER tasks where another user id of the window scores 1: {u['tasks_with_user_id_collision']} of {u['tasks']}")
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", default="")
    ap.add_argument("--old-runner", default="")
    a = ap.parse_args()
    r = load("runner", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    part_a(r)
    if a.shards:
        tasks, rows = part_b(r, a.shards, a.old_runner)
        part_c(r, tasks, rows, a.shards)
    print(f"\n{'ALL PASS' if not FAILS else f'{len(FAILS)} FAIL'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
