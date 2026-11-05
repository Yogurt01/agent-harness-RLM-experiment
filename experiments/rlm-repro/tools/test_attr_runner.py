"""Checks of the runner for the one-feature prompt variants H1 and H2 (family "attribution"; PROPOSED 2026-11-05).
COUNTS AND HASHES ONLY: never prints prompts beyond their sha256 prefix and length, and never reads dataset text.

A. Constants (no data): PHASES (one phase "attr/", depth 0, arms P,L,H1,H2, seeds 1-4, task set h40, scored, no oracle),
   its run list = tools/attr_runs.json (320 new ids + the determinism sample of 10 P and 10 L), cap 37,800 s,
   MAX_MODEL_LEN 32768, the bootstrap's worker command; the worker's run order for the listed ids (simulated with the
   worker's own loop expression: per task and seed P, L, H1, H2); the sample ids exist in the v5 results as ok runs
   (run_id and status fields only).
B. Prompts (installed library rlms @ d04208a): the final system prompts built by build_rlm_system_prompt; P and L equal
   the v5 hashes (prefixes 25241076648a8d40 and 64ba1c0e5543f4f4); H1 = P's final prompt + "\\n" + the read-budget
   paragraph + "\\n"; H2 = L's final prompt without "\\n\\n" + ORCHESTRATOR_ADDENDUM; the metadata user message is
   the same in all four arms; h1_system_prompt aborts if the library paragraph is changed.

Usage (from experiments/rlm-repro/): .venv/bin/python -I tools/test_attr_runner.py [--v5 outputs/v5/results.jsonl]
"""
import argparse, hashlib, importlib.util, json, os, sys, types

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def runner():
    spec = importlib.util.spec_from_file_location("run_rlm", os.path.join(HERE, "..", "kernel", "run_rlm.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def part_a(r, v5):
    R = json.load(open(os.path.join(HERE, "attr_runs.json")))
    ph = r.PHASES
    check("A1 PHASES: one phase attr/, depth 0, arms P,L,H1,H2, seeds 1-4, task set h40, scored, no oracle, no start guard",
          len(ph) == 1 and ph[0]["out"] == "attr" and ph[0]["depths"] == "0" and ph[0]["arms"] == "P,L,H1,H2"
          and ph[0]["configs"] == "20000:1,20000:2,20000:3,20000:4" and ph[0]["task_set"] == "h40"
          and not ph[0]["no_score"] and not ph[0].get("oracle") and ph[0].get("oracle_q") is None
          and not ph[0].get("start_guard_s") and ph[0]["reserve_s"] == 0)
    check("A2 run list = tools/attr_runs.json (20 sample + 320 new, no duplicates)",
          ph[0]["only"] == R["determinism_sample"] + R["new_runs"] and r.ATTR_RUNS_SAMPLE == R["determinism_sample"]
          and r.ATTR_RUNS_NEW == R["new_runs"] and len(set(ph[0]["only"])) == 340
          and sum(x.endswith("_P") for x in R["determinism_sample"]) == 10 and sum(x.endswith("_L") for x in R["determinism_sample"]) == 10)
    check("A3 cap 37,800 s, MAX_MODEL_LEN 32768, patches on", r.KAGGLE_BUDGET_S == 37800 and r.MAX_MODEL_LEN == 32768 and r.DEPTH1_PATCHES)
    cmd = r.worker_cmd(ph[0], "py", "s.py", "http://x/v1", "m", 123.0)
    check("A4 worker command: --depths 0 --arms P,L,H1,H2 --task-set h40 --only-run-ids (340), no --oracle/--no-score",
          cmd[cmd.index("--depths") + 1] == "0" and cmd[cmd.index("--arms") + 1] == "P,L,H1,H2"
          and cmd[cmd.index("--task-set") + 1] == "h40" and len(cmd[cmd.index("--only-run-ids") + 1].split(",")) == 340
          and not {"--oracle", "--no-score", "--oracle-q", "--start-guard-s"} & set(cmd))
    # the worker's loop and run-id expression (worker() in the runner), applied to the task ids without loading data
    arms, configs, only = ph[0]["arms"].split(","), [(20000, s) for s in (1, 2, 3, 4)], set(ph[0]["only"])
    order = []
    for t in r.TASK_SETS["h40"]:
        for limit, seed in configs:
            for arm in arms:
                rid = f"oolong_{t}_d0_L{limit}_s{seed}_{arm}"
                if rid in only:
                    order.append(rid)
    pos = {x: i for i, x in enumerate(order)}
    ok_order = len(order) == 340 and all(
        pos[f"oolong_{t}_d0_L20000_s{s}_H1"] + 1 == pos[f"oolong_{t}_d0_L20000_s{s}_H2"] for t in r.TASK_SETS["h40"] for s in (1, 2, 3, 4))
    ok_order = ok_order and all(pos[x] < pos[x.rsplit("_", 1)[0] + "_H1"] for x in R["determinism_sample"])
    check("A5 run order: task-major, per task and seed the sampled P/L first, then H1, H2 back to back", ok_order)
    src = open(os.path.join(HERE, "..", "kernel", "run_rlm.py")).read()
    check("A6 worker loop unchanged (arms only at depth 0; arm suffix when arms != ['P'])",
          'for a in (args.arms if d == 0 else ["lib"])' in src and 'arm_tag = args.arms != ["P"]' in src
          and '(f"_{arm}" if arm_tag and depth == 0 else "")' in src)
    if v5:
        st = {}
        for line in open(v5):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            st.setdefault(d.get("run_id"), d.get("status"))
        check("A7 every sampled id is an ok run of v5 (run_id and status only)", all(st.get(x) == "ok" for x in R["determinism_sample"]))
        check("A8 no new id (H1/H2) exists in v5", not any(x in st for x in R["new_runs"]))
    else:
        print("SKIP A7/A8 (no --v5)")


def part_b(r):
    from rlm.utils import prompts as lp
    md = types.SimpleNamespace(context_type="str", context_total_length=12345)
    build = lambda sp, orch: lp.build_rlm_system_prompt(sp, md, root_prompt="q", orchestrator=orch)
    P, L = build(r.DEPTH0_SYSTEM_PROMPT, False), build(lp.RLM_SYSTEM_PROMPT, True)
    H1, H2 = build(r.h1_system_prompt(), False), build(lp.RLM_SYSTEM_PROMPT, False)
    para = [l for l in lp.RLM_SYSTEM_PROMPT.splitlines() if l.startswith(r.H1_PARAGRAPH_START)]
    for name, m in (("P", P), ("L", L), ("H1", H1), ("H2", H2)):
        print(f"   {name}: system prompt sha256 {h(m[0]['content'])}, {len(m[0]['content'])} characters")
    check("B1 P and L final system prompts = v5 (sha256 prefixes 25241076648a8d40, 64ba1c0e5543f4f4)",
          h(P[0]["content"]) == "25241076648a8d40" and h(L[0]["content"]) == "64ba1c0e5543f4f4")
    check("B2 H1 = P + newline + the library read-budget paragraph (sha256 as pinned) + newline",
          len(para) == 1 and hashlib.sha256(para[0].encode()).hexdigest() == r.H1_PARAGRAPH_SHA256
          and H1[0]["content"] == P[0]["content"] + "\n" + para[0] + "\n")
    check("B3 H2 = L without the orchestrator addendum", L[0]["content"] == H2[0]["content"] + "\n\n" + lp.ORCHESTRATOR_ADDENDUM
          and lp.ORCHESTRATOR_ADDENDUM not in H2[0]["content"])
    check("B4 metadata user message identical in all four arms", P[1] == L[1] == H1[1] == H2[1])
    orig = lp.RLM_SYSTEM_PROMPT
    try:
        lp.RLM_SYSTEM_PROMPT = orig.replace(r.H1_PARAGRAPH_START, r.H1_PARAGRAPH_START + " (changed)")
        try:
            r.h1_system_prompt()
            aborted = False
        except RuntimeError:
            aborted = True
    finally:
        lp.RLM_SYSTEM_PROMPT = orig
    check("B5 h1_system_prompt aborts when the library paragraph changes", aborted and r.h1_system_prompt() == r.DEPTH0_SYSTEM_PROMPT + "\n" + para[0] + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v5", default=None)
    a = ap.parse_args()
    r = runner()
    part_a(r, a.v5)
    part_b(r)
    print(f"{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
