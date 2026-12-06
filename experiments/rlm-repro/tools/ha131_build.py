"""Build the runner of "Planner + harness executor: replication at 131K" (registered 2026-12-07; docs/gap1-go-stop-rules.md,
"Planner + harness executor: replication at 131K"). Local, no network, no push.

Source: the registered ha-a runner of version 32, exactly as tools/ha_build.py builds it (pinned; the built text must have
the registered sha256 25bb313b...). The planner prompt, the plan parser, the executor (ha_execute, ha_answer) and the
scorer are unchanged. Three text edits (each anchor must occur exactly once, else the build is refused):
  K1  the line `HA_CODES = {...}` is replaced by `HA_SET_CODES = [...]`: the codes of the 2 K131 windows for each of the
      20 K131 label sets of the full-coverage replay, in tools/ads_sim.REPLY_ORDER (index 0 = batching W0 seed 1001, then
      W1-W3 seed 1001, then seeds 1002-1005 each over W0-W3); one character per data line, "0"-"5" = index in the sorted
      label set, "u" = unknown (counted for no label); keyed by the sha256 of the window's unlabelled text; repeated
      questions of a window share their unit's label (as P0). `HA_CODES = HA_SET_CODES[0]` follows (the row's own
      response and score use set 0, as before; the analysis uses the 20 set scores).
  K2  the ha block of edit A5 is replaced by the ha131 block: HA_SESSION "ha131-a", the 39 h131k tasks with a counting
      rule (HA131_TASKS), task set "h131k", output "ha131/", cap CAP_S.
  K3  in ha_run_one, the executor also runs on each of the 20 sets with the same plan: row fields `ha_set_scores` (20
      scores of oolong_synth_score, REPLY_ORDER) and `ha_set_status` (20 characters: "o" answer, "t" tie, "n" no plan),
      `ha_sets_label_ok` (1 iff every set has codes for the window; else ha_label_ok = 0 -> infra_error); the log line adds
      `sets_full=<number of sets with score 1.0>`.
Usage history of the 20 K131 sets (usage_history(); recomputed from the shard): see docs/gap1-go-stop-rules.md.
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ha131_build.py [ha131-a]
[--out <new folder>] [--print-only] --shards '../../../rlm-cache/shards19/data/*.parquet'.
No push without the project lead's approval.
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
HA_BUILD_SHA256 = "e789ec78ee1339a164d716b9af3b56902437cbb7a059ef836d4939304828278d"  # registered in 713efc6
HA_A_SHA256 = "25bb313be1a51c645b3cc61224e0fde1c5ad90f9c4c87d84a9109321a7d4d45a"  # version 32
PINNED = {
    "tools/fc_prepare.py": "5b1eee9fbbf92f7e26b4816c7245e331812431be6d67dd1eec4748d41cc4ef0d",
    "tools/ads_sim.py": "ce3ca269a26246945a74f694f7c40b79f6c35a32f72df81f1f1fed9ae7c64cf8",
    "tools/sf_analysis.py": "a6a0a172e9a3715fc7825973f257bd1e23b2091f4d0b1d2e222b9a3b98b8ecfb",
    "tools/strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e",
    "tools/subcall_repeat_analysis.py": "b645c726e5c94898d23dbd03a3b11b0a24405d0bbfba522f8d58ac00f0a36ae2",
}
REPLIES = "outputs/labelcheck/fc/labelcheck/replies.jsonl"
REPLIES_SHA256 = "fcd7aa499ec8ff12085f5f066795bd5f264a29efa476bbe81522db8e37a100b7"
SHARD_131K = "validation-00007-of-00009.parquet"
VARIANTS = ("ha131-a",)
CAP_S = 2400  # tools/ha131_cost.py
EXPECTED: dict[str, str] = {  # pinned at registration, 2026-12-07
    "ha131-a": "a154f2c93e8892ff766bd5708293a1db02efd7e7645d9f54c2ef2a7451db1674",
}
HA131_TASKS = [17000206, 17000208, 17000210, 17000211, 17000213, 17000216, 17000217, 17000219, 17000221, 17000222,
               17000223, 17000224, 17000225, 17000226, 17000227, 17000229, 17000230, 17000231, 17000233, 17000234,
               17000235, 17000236, 17000237, 17000238, 17000239, 17000240, 17000241, 17000242, 17000243, 17000245,
               17000246, 17000247, 17000248, 17000249, 17000250, 17000251, 17000253, 17000254, 17000255]  # the 39 h131k tasks with a counting rule; checked by test_ha131.py
K2_START = "# Planner + harness executor (registered 2026-12-04; tools/ha_build.py, edit A5)."
K2_END = "PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS = ha_session_phases(HA_SESSION)\n"
K2_BLOCK = '''# Planner + harness executor: replication at 131K (registered 2026-12-07; tools/ha131_build.py, edit K2). Arm HA on the
# 39 131K tasks with a counting rule x seeds 1-4; executor on each of the 20 K131 label sets; output ha131/.
HA_SESSION = "ha131-a"
HA_TASKS = __TASKS__


def ha_session_phases(session: str) -> tuple[list[dict], int, list[str]]:
    """(PHASES, KAGGLE_BUDGET_S, LH_D1_ARMS) of the planner + harness executor session at 131K."""
    if session != "ha131-a":
        raise ValueError(f"unknown HA_SESSION {session!r}")
    if len(HA_TASKS) != __N__ or not set(HA_TASKS) <= set(TASK_SETS["h131k"]):
        raise ValueError("HA_TASKS is not the registered 131K task list")
    only = [f"oolong_{t}_d1_L20000_s{s}_HA" for t in sorted(HA_TASKS) for s in (1, 2, 3, 4)]
    return [{"out": "ha131", "configs": "20000:1,20000:2,20000:3,20000:4", "depths": "1", "arms": "L", "task_set": "h131k",
             "no_score": False, "only": only, "reserve_s": 0}], __CAP__, ["HA"]


M8B_SESSION = HA_SESSION
'''
K1_TAIL = ("\nHA_CODES = HA_SET_CODES[0]  # registered 2026-12-07 (tools/ha131_build.py, edit K1): the row's own response uses "
           "set 0 (W0 seed 1001); ha_set_scores holds all 20")
K3_A_OLD = '''    if row["ha_label_ok"] != 1 and row["status"] == "ok":
        row.update(status="infra_error", infra_error="arm HA: window not among the labelled windows")
'''
K3_A_NEW = '''    # edit K3 (tools/ha131_build.py, registered 2026-12-07): the same plan on each of the 20 K131 label sets
    wsha = hashlib.sha256(task["prompt"].encode()).hexdigest()
    row["ha_sets_label_ok"] = int(all(wsha in c for c in HA_SET_CODES))
    if row["ha_sets_label_ok"] != 1:
        row["ha_label_ok"] = 0
    set_ans = [ha_execute(task["prompt"], plan, c)[0] if plan is not None and row["ha_sets_label_ok"] == 1 else None
               for c in HA_SET_CODES]
''' + K3_A_OLD
K3_B_OLD = '''    row["score"] = oolong_synth_score(task["datapoint"], row["response"])
    row["wall_secs"] = round(time.time() - t0, 1)
    tdir = out / "trajectories" / run_id
'''
K3_B_NEW = '''    row["score"] = oolong_synth_score(task["datapoint"], row["response"])
    row["ha_set_scores"] = [oolong_synth_score(task["datapoint"], "" if a is None else f"Answer: {a}") for a in set_ans]
    row["ha_set_status"] = "".join("n" if plan is None else "t" if a is None else "o" for a in set_ans)
    row["wall_secs"] = round(time.time() - t0, 1)
    tdir = out / "trajectories" / run_id
'''
K3_C_OLD = '''f"label_ok={row['ha_label_ok']}", out / "worker.log")'''
K3_C_NEW = '''f"label_ok={row['ha_label_ok']} sets_full={sum(x == 1.0 for x in row['ha_set_scores'])}", out / "worker.log")'''


class Fail(Exception):
    pass


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def check_pinned():
    for rel, h in PINNED.items():
        if sha(open(os.path.join(ROOT, rel), "rb").read()) != h:
            raise Fail(f"pinned file changed: {rel}")
    if sha(open(os.path.join(HERE, "ha_build.py"), "rb").read()) != HA_BUILD_SHA256:
        raise Fail("tools/ha_build.py differs from the registered file")
    if sha(open(os.path.join(ROOT, REPLIES), "rb").read()) != REPLIES_SHA256:
        raise Fail("replies file differs from the full-coverage replay's")


_B = {}


def build_all(shards):
    if shards not in _B:
        _B[shards] = load("fc_prepare", os.path.join(HERE, "fc_prepare.py")).build_all(shards)
    return _B[shards]


def k131(shards):
    """(B, L, K, rows): fc_prepare's sets, the label set, the K131 set, the shard rows of the 131K tasks."""
    B = build_all(shards)
    import pyarrow.parquet as pq
    path = next(p for p in sorted(glob.glob(shards)) if os.path.basename(p) == SHARD_131K)
    ids = load("runner_base", os.path.join(ROOT, "kernel", "run_rlm.py")).TASK_SETS["h131k"]
    rows = {f"oolong_{x['id']}": x for x in pq.read_table(
        path, columns=["id", "context_window_id", "context_window_text", "context_window_text_with_labels", "question",
                       "task", "answer_type", "answer"], filters=[("id", "in", list(ids))]).to_pylist()}
    return B, list(B["labels"]), B["sets"]["K131"], rows


def task_kinds(rows, L, sra):
    """{task: (kind, gold reproduced by answer_of on the gold labels)}."""
    out = {}
    for t, x in sorted(rows.items()):
        ru = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        ok = None
        if ru["kind"] not in ("excluded", "label_independent"):
            gl = sra.parse_lines(x["context_window_text_with_labels"], True)
            g = sra.answer_of(ru, [(u, lb.lower()) for d, u, q, lb in gl if sra.in_scope(ru, d, u)])
            ok = g is not None and g == sra.norm_answer(x["answer"])
        out[t] = (ru["kind"], ok)
    return out


def counting_tasks(kinds):
    """Tasks with a counting rule (compare_two, argmax, argmin, count_one), sorted by id."""
    return sorted(int(t.split("_")[1]) for t, (k, _) in kinds.items() if k in ("compare_two", "argmax", "argmin", "count_one"))


def usage_history(rows, L, sra, prep, ads):
    """({(way, seed): [uses]} in REPLY_ORDER, m_max): B-all of tools/ads_k131_confirm.py gave the m-th in-scope line of a
    unit reply m - 1; m_max = the largest number of in-scope lines of one unit in the 37 simulated tasks (gold
    reproduced). W0 seed 1003 = index m_max was proposed in the draft of 2026-12-04 before the switch to the 20-set mean."""
    kinds = task_kinds(rows, L, sra)
    m_max = 0
    for t, (k, ok) in kinds.items():
        if not ok:
            continue
        x = rows[t]
        ru = sra.scope_rule(x["question"], x["task"], x["answer_type"], L)
        occ = Counter(prep.unit_id(x["context_window_id"], q) for d, u, q, lb in
                      sra.parse_lines(x["context_window_text_with_labels"], True) if sra.in_scope(ru, d, u))
        m_max = max(m_max, max(occ.values()))
    hist = {}
    for i, (w, s) in enumerate(ads.REPLY_ORDER):
        uses = ["gates (fc_gate: parse counts)"]
        if i == 0:
            uses.append("first ask: P0 / P1 / P2 / B-all labels (P0 = 19 of 25 comparison tasks)")
        elif i < m_max:
            uses.append(f"B-all label of line {i + 1} of a repeated unit")
        if 1 <= i <= max(ads.KS):
            uses.append("P3 / P4 re-ask vote")
        if i == m_max:
            uses.append("proposed as the single set in the draft of 2026-12-04")
        hist[(f"W{w}", s)] = uses
    return hist, m_max


def set_labels(B, S, way, seed, with_cost=False):
    """{unit: label or None} of set (S in "S1" / "K131", batching way "W0"-"W3", seed): only the replay rows of that set are
    parsed (raw-line prefix check; every other row is skipped as raw text). with_cost: also {window: Counter} of requests,
    completion tokens and prompt characters, attributed by the window's share of each request's items."""
    an = load("sf_analysis", os.path.join(HERE, "sf_analysis.py"))
    st = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
    L, X = list(B["labels"]), B["sets"][S]
    arm = f"{S}_{way}"
    req = {x["key"]: x for x in B["req"] if x["arm"] == arm and x["seed"] == seed}
    rep = {x["rep"] for x in req.values()}
    if len(rep) != 1:
        raise Fail("a set maps to several reps")
    pat = re.compile(r'^\{"key": "' + re.escape(arm) + r'\|b\d{3}\|' + str(rep.pop()) + r'"')
    lab_of, cost = {}, {}
    for line in open(os.path.join(ROOT, REPLIES)):
        if not pat.match(line):
            continue
        r = json.loads(line)
        x = req.get(r["key"])
        if x is None or any(u in lab_of for u in x["units"]):
            raise Fail("unknown or duplicate row of a set")
        n = len(x["units"])
        labs = an.parse_r1(r.get("reply"), n, L, st.parse_label) if r.get("error") is None else [None] * n
        lab_of.update(zip(x["units"], labs))
        if with_cost:
            for u in x["units"]:
                c = cost.setdefault(X["units"][u][0], Counter())
                c["requests"] += 1 / n
                c["completion_tokens"] += (r.get("completion_tokens") or 0) / n
                c["prompt_chars"] += len(x["prompt"]) / n
            cost.setdefault("all", Counter())["requests"] += 1
            cost["all"]["errors"] += r.get("error") is not None
    if set(lab_of) != set(X["units"]):
        raise Fail(f"set {S} {way} {seed} does not give one reply item to each unit")
    return (lab_of, cost) if with_cost else lab_of


def window_codes(B, S, lab_of, win):
    """{window sha256: codes} for the windows {window id: unlabelled text} of set S."""
    L, X = list(B["labels"]), B["sets"][S]
    if sorted(win) != sorted(X["lines"]):
        raise Fail("windows")
    out = {}
    for w in sorted(win):
        if sum("|| Instance:" in l for l in win[w].splitlines()) != len(X["lines"][w]):
            raise Fail("line count")
        out[sha(win[w])] = "".join("u" if lab_of[u] is None else str(L.index(lab_of[u])) for u in X["lines"][w])
    return out


def all_codes(B, S, win):
    """[codes of each of the 20 sets of S] in REPLY_ORDER."""
    ads = load("ads_sim", os.path.join(HERE, "ads_sim.py"))
    return [window_codes(B, S, set_labels(B, S, f"W{w}", s), win) for w, s in ads.REPLY_ORDER]


def k131_windows(rows):
    win = {}
    for x in rows.values():
        win.setdefault(x["context_window_id"], x["context_window_text"])
    return win


def build_text(variant: str, shards: str) -> str:
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}")
    hab = load("ha_build", os.path.join(HERE, "ha_build.py"))
    check_pinned()
    t = hab.build_text("ha-a")
    if sha(t) != HA_A_SHA256:
        raise Fail("the ha-a runner differs from version 32's kernel")
    lines = [l for l in t.split("\n") if l.startswith("HA_CODES = ")]
    if len(lines) != 1:
        raise Fail("the HA_CODES line is not unique")
    B, L, K, rows = k131(shards)
    sets = all_codes(B, "K131", k131_windows(rows))
    if len(sets) != 20 or any(len(c) != 2 for c in sets):
        raise Fail("20 sets x 2 windows expected")
    t = t.replace(lines[0], "HA_SET_CODES = " + json.dumps([dict(sorted(c.items())) for c in sets]) + K1_TAIL, 1)
    i, j = t.find(K2_START), t.find(K2_END)
    if t.count(K2_START) != 1 or t.count(K2_END) != 1 or not 0 <= i < j:
        raise Fail("the ha block of edit A5 is not unique")
    block = K2_BLOCK.replace("__TASKS__", json.dumps(HA131_TASKS)).replace("__N__", str(len(HA131_TASKS))).replace("__CAP__", str(CAP_S))
    t = t[:i] + block + t[j:]
    for old, new in ((K3_A_OLD, K3_A_NEW), (K3_B_OLD, K3_B_NEW), (K3_C_OLD, K3_C_NEW)):
        if t.count(old) != 1:
            raise Fail("an anchor of edit K3 is not unique")
        t = t.replace(old, new, 1)
    compile(t, "run_rlm.py", "exec")
    return t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", default="ha131-a")
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out")
    ap.add_argument("--print-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        data = build_text(a.variant, a.shards).encode()
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    h = sha(data)
    if EXPECTED.get(a.variant) != h and not a.print_only:
        print(f"sha256 {h} differs from the pinned {EXPECTED.get(a.variant)}")
        return 4
    if a.out:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}")
            return 2
        meta = load("lh_build", os.path.join(HERE, "lh_build.py")).load_kb_build().load_cb_build().source_metadata()
        os.makedirs(a.out)
        open(os.path.join(a.out, "run_rlm.py"), "wb").write(data)
        with open(os.path.join(a.out, "kernel-metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
    print(f"variant {a.variant}: sha256 {h}, {len(data)} bytes, cap {CAP_S} s, tasks {len(HA131_TASKS)}"
          + (f", written to {a.out}/" if a.out else ""))
    return 0 if len(data) < 2 ** 20 else 3


if __name__ == "__main__":
    sys.exit(main())
