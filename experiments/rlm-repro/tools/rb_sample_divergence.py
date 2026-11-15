"""Post-hoc, EXPLORATORY diagnosis of the sampled reference runs that differ from their references in the read-budget
experiment (LOG.md, "Sample divergence diagnosis planned (post-hoc, exploratory; written before computing)"). No test,
no p-value, no confirmatory claim; the registered determinism rule of tools/rb_analysis.py is unchanged.

Reads (process fields and hashes only): from the results files run_id, depth, arm, status, wall_secs, iterations,
subcalls_attempted and, of subcall_records, only "kind" and "n"; never "score", "gold", "response", "prompts" or any
other field. From the trajectories: per iteration the iteration number, timestamp and iteration_time, the sha256 of the
root response, and per sub-call (rlm_calls, in order) the sha256 of its reply and of its prompt. Prints AGGREGATES only:
sample numbers (#01-#16 = the order of tools/rb_runs.json, half 1 then half 2), counts, times, ratios, positions and
equal / different flags; never a hash value, a run id, a task id or any text.

Definitions:
  copies       new = first executed copy in outputs/rb_s1/rb/results.jsonl, then outputs/rba_s1/rb/results.jsonl;
               reference = first executed copy in the reference files of tools/rb_runs.json.
  differing    a sampled run whose (iterations, subcalls_attempted) or root-response hashes differ between the copies
               (the procedural check of 2026-11-15 found #05 and #14); the script recomputes which ones differ.
  times        seconds since the run's logger start (metadata line "timestamp"); end of iteration i = its "timestamp";
               start = end - iteration_time. The library's 900 s check measures from RLM.completion, which starts a
               fraction of a second later [doc].
  sub-calls    rlm_calls of each iteration in order; kind and batch size come from subcall_records expanded in order
               (one entry per prompt; their total must equal the number of rlm_calls, else "not mapped").
  first_root   the first iteration whose root-response hash differs (compared over the common iterations).
  first_reply  the first sub-call (in iterations up to and including first_root, or all common iterations if none)
               whose reply hash differs: iteration, position in the iteration, global position, kind, batch size,
               and whether its prompt hash is equal.
Reading rules (fixed before computing):
  R1 "timing boundary (library 900 s check)": root responses equal up to the last iteration of the shorter copy, and the
     shorter copy stopped by the timeout (status TimeoutExceededError);
  R2 "first difference in a sub-call reply": a sub-call reply differs before (or in) the iteration where the root
     response first differs;
  R3 "first difference in a root call": the root response differs while every earlier reply is equal;
  the rules are applied in the order R1, R2, R3 (the first that holds is printed; first_reply is printed in every case);
  any deeper cause (for example vLLM nondeterminism under batching) is [hyp].
Also: wall_secs ratio new / reference for every executed sampled run; the number of reference runs (160 d1 of Step
A-131K, 160 L of H-131K) with wall_secs > 900 by status; the sampled d1 runs whose reference wall_secs > 900.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/rb_sample_divergence.py [--out outputs/rb_sample_divergence.txt]
"""
import argparse, hashlib, json, os, sys
from collections import Counter
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
NEW_FILES = ("outputs/rb_s1/rb/results.jsonl", "outputs/rba_s1/rb/results.jsonl")
KEEP = ("run_id", "depth", "arm", "status", "wall_secs", "iterations", "subcalls_attempted")


def sha(s):
    return hashlib.sha256(str(s).encode()).hexdigest()


def rows(paths, root=ROOT):
    """First executed copy per run id; only the KEEP fields and subcall_records' kind and n are kept."""
    out = {}
    for p in paths:
        full = os.path.join(root, p)
        for line in open(full):
            d = json.loads(line)
            if d.get("status") in (None, "", "skipped_budget") or d.get("run_id") in out:
                continue
            r = {k: d.get(k) for k in KEEP}
            r["calls"] = [(c.get("kind"), c.get("n")) for c in d.get("subcall_records") or []]
            r["path"] = full
            out[d["run_id"]] = r
    return out


def trajectory(results_path, run_id):
    """[(iteration, start_s, end_s, root_hash, [(reply_hash, prompt_hash)])] or None."""
    tdir = os.path.join(os.path.dirname(results_path), "trajectories", run_id)
    if not os.path.isdir(tdir):
        return None
    meta, its = None, []
    for fn in sorted(os.listdir(tdir)):
        for line in open(os.path.join(tdir, fn)):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(d, dict) and d.get("type") == "metadata":
                meta = d
            elif isinstance(d, dict) and "iteration" in d:
                its.append(d)
    if not its:
        return None
    t0 = datetime.fromisoformat(meta["timestamp"]) if meta and meta.get("timestamp") else None
    out = []
    for it in sorted(its, key=lambda x: x["iteration"]):
        end = (datetime.fromisoformat(it["timestamp"]) - t0).total_seconds() if t0 and it.get("timestamp") else None
        start = end - it["iteration_time"] if end is not None and it.get("iteration_time") is not None else None
        calls = [(sha(c.get("response")), sha(c.get("prompt"))) for b in it.get("code_blocks") or []
                 for c in ((b.get("result") or {}).get("rlm_calls") or [])]
        out.append((it["iteration"], start, end, sha(it.get("response")), calls))
    return out


def expand(calls):
    """subcall_records (kind, n) -> one (kind, batch size) per prompt."""
    return [(k, n) for k, n in calls for _ in range(n or 0)]


def pair(new, ref, tn, tr):
    """Diagnosis of one sampled run (new copy, reference copy)."""
    common = min(len(tn), len(tr))
    first_root = next((i + 1 for i in range(common) if tn[i][3] != tr[i][3]), None)
    upto = first_root if first_root else common
    kinds_n, kinds_r = expand(new["calls"]), expand(ref["calls"])
    n_calls = sum(len(x[4]) for x in tn)
    mapped = len(kinds_n) == n_calls and len(kinds_r) == sum(len(x[4]) for x in tr)
    first_reply, gpos = None, 0
    for i in range(upto):
        a, b = tn[i][4], tr[i][4]
        for j in range(max(len(a), len(b))):
            if j >= len(a) or j >= len(b) or a[j][0] != b[j][0]:
                kind, size = (kinds_n[gpos + j] if mapped and gpos + j < len(kinds_n) else ("not mapped", None))
                first_reply = {"iteration": i + 1, "position_in_iteration": j + 1, "global_position": gpos + j + 1,
                               "kind": kind, "batch_size": size,
                               "prompt_equal": (j < len(a) and j < len(b) and a[j][1] == b[j][1]),
                               "replies_in_iteration_new_ref": (len(a), len(b))}
                break
        if first_reply:
            break
        gpos += len(a)
    replies_equal_before = [all(x[0] == y[0] for x, y in zip(tn[i][4], tr[i][4])) and len(tn[i][4]) == len(tr[i][4])
                            for i in range((first_root or common + 1) - 1)]
    short_new = len(tn) < len(tr)
    shorter, longer = (new, ref) if short_new else (ref, new)
    t_short, t_long = (tn, tr) if short_new else (tr, tn)
    if first_root is None and len(tn) != len(tr) and shorter["status"] == "TimeoutExceededError":
        reading = "R1 timing boundary (library 900 s check)"
    elif first_reply and (first_root is None or first_reply["iteration"] <= first_root):
        reading = "R2 first difference in a sub-call reply"
    elif first_root:
        reading = "R3 first difference in a root call"
    else:
        reading = "no difference in root responses or replies over the common iterations"
    nxt = len(t_short) + 1
    return {
        "status_new_ref": (new["status"], ref["status"]), "wall_secs_new_ref": (new["wall_secs"], ref["wall_secs"]),
        "iterations_new_ref": (len(tn), len(tr)), "subcalls_new_ref": (new["subcalls_attempted"], ref["subcalls_attempted"]),
        "first_root_difference_iteration": first_root, "common_iterations": common,
        "replies_equal_per_iteration_before_first_root": replies_equal_before, "first_reply_difference": first_reply,
        "kinds_mapped": mapped,
        "iteration_times_new": [(i, round(s, 1) if s is not None else "not recorded", round(e, 1) if e is not None else "not recorded") for i, s, e, _, _ in tn],
        "iteration_times_ref": [(i, round(s, 1) if s is not None else "not recorded", round(e, 1) if e is not None else "not recorded") for i, s, e, _, _ in tr],
        "shorter_copy": "new" if short_new else ("reference" if len(tn) > len(tr) else "equal length"),
        f"end_of_iteration_{nxt - 1}_in_shorter_copy_s": round(t_short[-1][2], 1) if t_short[-1][2] is not None else "not recorded",
        f"start_of_iteration_{nxt}_in_longer_copy_s": (round(t_long[nxt - 1][1], 1) if len(t_long) >= nxt and t_long[nxt - 1][1] is not None else "none"),
        "reading": reading}


def analyse(root=ROOT):
    runs = json.load(open(os.path.join(HERE, "rb_runs.json")))
    sample = [x for h in ("1", "2") for x in runs["halves"][h]["determinism_sample"]]
    new = rows(NEW_FILES, root)
    refL = rows(runs["reference_files"]["L"], root)
    refD = rows(runs["reference_files"]["d1"], root)
    ref = {**refL, **refD}
    lines, diffs = [], []
    lines.append("== executed sampled runs: wall_secs ratio new / reference (process fields only)")
    for i, rid in enumerate(sample, 1):
        if rid not in new:
            lines.append(f"#{i:02d} ({'L' if rid.endswith('_L') else 'd1'}): not executed yet")
            continue
        n, r = new[rid], ref[rid]
        tn, tr = trajectory(n["path"], rid), trajectory(r["path"], rid)
        differs = (n["iterations"], n["subcalls_attempted"]) != (r["iterations"], r["subcalls_attempted"]) or \
            tn is None or tr is None or [x[3] for x in tn] != [x[3] for x in tr]
        ratio = round(n["wall_secs"] / r["wall_secs"], 3) if r["wall_secs"] else None
        lines.append(f"#{i:02d} ({'L' if rid.endswith('_L') else 'd1'}): {'DIFFERS' if differs else 'equal root responses'}; "
                     f"wall new {n['wall_secs']} s / ref {r['wall_secs']} s = {ratio}")
        if differs:
            diffs.append((i, rid, n, r, tn, tr))
    eq = [l for l in lines if "equal root responses" in l]
    rat = [float(l.rsplit("= ", 1)[1]) for l in eq]
    lines.append(f"ratios of the {len(eq)} runs with equal root responses: min {min(rat) if rat else None}, "
                 f"median {sorted(rat)[len(rat) // 2] if rat else None}, max {max(rat) if rat else None}")
    lines.append("== differing sampled runs")
    for i, rid, n, r, tn, tr in diffs:
        res = pair(n, r, tn, tr) if tn and tr else {"reading": "trajectory missing"}
        lines.append(f"#{i:02d} (d1)" if "_d1_" in rid else f"#{i:02d} (L)")
        for k, v in res.items():
            lines.append(f"  {k}: {v}")
    lines.append("== clock sensitivity of the references (wall_secs > 900 s, by status)")
    for name, R in (("d1 references (Step A-131K)", refD), ("L references (H-131K)", refL)):
        over = Counter(x["status"] for x in R.values() if (x["wall_secs"] or 0) > 900)
        lines.append(f"{name}: {len(R)} runs; > 900 s: {sum(over.values())} {dict(over)}")
    d1s = [(i, rid) for i, rid in enumerate(sample, 1) if "_d1_" in rid]
    lines.append("sampled d1 runs with reference wall_secs > 900 s: " +
                 (", ".join(f"#{i:02d} ({ref[rid]['wall_secs']} s, {ref[rid]['status']})" for i, rid in d1s if (ref[rid]["wall_secs"] or 0) > 900) or "none")
                 + f" (of {len(d1s)})")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    text = "\n".join(["Sample divergence diagnosis (post-hoc, exploratory; no test, no p-value; aggregates only)"] + analyse()) + "\n"
    if a.out:
        if os.path.exists(a.out):
            print(f"refusing to overwrite {a.out}"); return 2
        open(a.out, "w").write(text)
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
