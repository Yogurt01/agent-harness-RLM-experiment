"""Compute budget of the stored B1' runs, counted offline from the trajectories (design input for docs/mi-design.md §4).

Budget of a run = tokens in + tokens out of every model call of the run: the root's calls (one per turn; the default
answer call when the run ended by default) and every completed sub-call. The stored usage totals cannot be used: the
library gives every completion of a batched call the usage of the batch's last call (rlm/core/lm_handler.py), so the
sub-call figures are inflated and the root is not separable (results/b1r-rerun.md, cost section).

Counting: the Qwen3 tokenizer (../analysis-raw/qwen3-tokenizer/tokenizer.json) over the chat template of the model
(<|im_start|>role\\ncontent<|im_end|>\\n per message, then <|im_start|>assistant\\n); a completion = its text + 1 (end
token). Calibration: in runs without any sub-call, the library's handler total (root calls + default answer) is exact;
the offline count is compared with it (ratio reported). The default answer call (not in the trajectory) is estimated
as the last turn's prompt + its reply + the library's final-answer message + the run's response.

Sets: B1' S1 (b1r-s12, b1r-s34; 160 runs), B1R CodeQA and B1R S-NIAH (the B1R runs of the SO kernels; 76 and 50),
and SO's three sets for comparison. Aggregates only (no text); output --out (refused if it exists).
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/mi_budget.py --raw ../../../analysis-raw \\
      --tokenizer ../../../analysis-raw/qwen3-tokenizer/tokenizer.json --out outputs/mi_budget.json
"""
import argparse, glob, json, os, statistics, sys
import importlib.machinery, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FINAL_MSG_CHARS = 120  # the library's "Please provide a final answer ..." message, about this length (estimate only)


def mod(name):
    p = os.path.join(HERE, name)
    l = importlib.machinery.SourceFileLoader(name[:-3], p)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name[:-3], l))
    l.exec_module(m)
    return m


class Count:
    def __init__(self, path):
        from tokenizers import Tokenizer
        self.tok = Tokenizer.from_file(path)

    def n(self, s):
        return len(self.tok.encode(s, add_special_tokens=False).ids) if s else 0

    def msgs(self, ms):
        if isinstance(ms, str):
            ms = [{"role": "user", "content": ms}]
        t = 0
        for m in ms:
            c = m.get("content") if isinstance(m, dict) else str(m)
            t += 3 + self.n(m.get("role", "user") if isinstance(m, dict) else "user") + self.n(c if isinstance(c, str) else json.dumps(c))
        return t + 3  # <|im_start|>assistant\n

    def out(self, s):
        return self.n(s if isinstance(s, str) else "") + 1


def run_budget(cnt, row, tdir):
    files = glob.glob(os.path.join(tdir, row["run_id"], "*.jsonl"))
    if not files:
        return None
    try:
        it = [json.loads(l) for l in open(files[0]) if l.strip()]
    except ValueError:  # a cut trajectory (hard stop): not counted, as in tools/coverage_v2.py
        return None
    it = [x for x in it if x.get("type") == "iteration"]
    r_in = r_out = s_in = s_out = subs = 0
    for x in it:
        r_in += cnt.msgs(x.get("prompt") or [])
        r_out += cnt.out(x.get("response"))
        for b in x.get("code_blocks") or []:
            for c in (b.get("result") or {}).get("rlm_calls") or []:
                subs += 1
                s_in += cnt.msgs(c.get("prompt") or "")
                s_out += cnt.out(c.get("response"))
    d_in = d_out = 0
    if row.get("ended_by") == "default_answer" or row.get("status") == "timeout":
        if it:
            d_in = cnt.msgs(it[-1].get("prompt") or []) + cnt.out(it[-1].get("response")) + 3 + FINAL_MSG_CHARS // 4
        d_out = cnt.out(row.get("response"))
    return {"root_in": r_in, "root_out": r_out, "sub_in": s_in, "sub_out": s_out, "default_in": d_in, "default_out": d_out,
            "subcalls": subs, "turns": len(it), "total": r_in + r_out + s_in + s_out + d_in + d_out,
            "wall_secs": row.get("wall_secs")}


def summ(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return None
    q = lambda p: v[min(len(v) - 1, int(p * len(v)))]
    return {"n": len(v), "mean": round(statistics.mean(v), 1), "median": round(statistics.median(v), 1),
            "p75": q(0.75), "p90": q(0.90), "max": v[-1], "sum": round(sum(v), 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    cv = mod("coverage_v2.py")
    cf = cv.mod("cf_failure.py")
    sa, b1 = cv.mod("so_analysis.py"), cv.mod("b1r_analysis.py")
    sets = {"B1R_S1": cf.rows_of(a.raw, "B1R_S1"),
            "B1R_CQ": cv.so_rows(sa, b1, a.raw, "so-cq", "B1R"), "B1R_SN": cv.so_rows(sa, b1, a.raw, "so-sniah", "B1R"),
            "SO_S1": cv.so_rows(sa, b1, a.raw, "so-s1", "SO"), "SO_CQ": cv.so_rows(sa, b1, a.raw, "so-cq", "SO"),
            "SO_SN": cv.so_rows(sa, b1, a.raw, "so-sniah", "SO")}
    cnt = Count(a.tokenizer)
    out = {"note": "tokens counted offline with the Qwen3 tokenizer; aggregates only", "sets": {}}
    calib = []
    per_set = {}
    for name, rows in sets.items():
        per = per_set[name] = []
        for rid, (row, td) in sorted(rows.items()):
            b = run_budget(cnt, row, td)
            if b is None:
                continue
            b["score"] = row.get("score")
            b["task"], b["seed"] = row.get("task_id"), row.get("seed")
            per.append(b)
            us = ((row.get("usage") or {}).get("model_usage_summaries") or {})
            if b["subcalls"] == 0 and len(us) == 1:
                u = next(iter(us.values()))
                if u.get("total_input_tokens"):
                    calib.append(((b["root_in"] + b["default_in"]) / u["total_input_tokens"],
                                  (b["root_out"] + b["default_out"]) / max(1, u["total_output_tokens"])))
        out["sets"][name] = {
            "runs": len(rows), "counted": len(per),
            "total": summ([b["total"] for b in per]),
            "root_in": summ([b["root_in"] for b in per]), "root_out": summ([b["root_out"] for b in per]),
            "sub_in": summ([b["sub_in"] for b in per]), "sub_out": summ([b["sub_out"] for b in per]),
            "default_in_out": summ([b["default_in"] + b["default_out"] for b in per]),
            "runs_with_subcalls": sum(b["subcalls"] > 0 for b in per),
            "total_no_subcall_runs": summ([b["total"] for b in per if b["subcalls"] == 0]),
            "total_subcall_runs": summ([b["total"] for b in per if b["subcalls"] > 0]),
            "wall_secs": summ([b["wall_secs"] for b in per]),
            "share_over_mean": round(sum(b["total"] > statistics.mean(x["total"] for x in per) for b in per) / len(per), 4) if per else None,
            "share_over_median": round(sum(b["total"] > statistics.median(x["total"] for x in per) for b in per) / len(per), 4) if per else None,
        }
    # design figures (S1): budget-ceiling score (a run counts only if its total <= b) at fixed B1' percentiles, and the
    # per-task SD of a prompt-text change (SO - B1', per task the mean over 4 seeds) for the MDE
    s1 = {n: {(b["task"], b["seed"]): b for b in per_set[n]} for n in ("B1R_S1", "SO_S1")}
    tot = sorted(b["total"] for b in s1["B1R_S1"].values())
    pct = {"p50": statistics.median(tot), "p75": tot[int(0.75 * len(tot))], "p90": tot[int(0.90 * len(tot))], "max": tot[-1]}
    out["s1_ceiling"] = {"b_star_tokens": pct, "official_score": {
        n: {k: round(100 * statistics.mean((b["score"] or 0) * (b["total"] <= v) for b in s1[n].values()), 3)
            for k, v in [("none", float("inf"))] + list(pct.items())} for n in s1},
        "mean_total_ratio_SO_over_B1R": round(statistics.mean(b["total"] for b in s1["SO_S1"].values())
                                              / statistics.mean(b["total"] for b in s1["B1R_S1"].values()), 4)}
    tasks = sorted({k[0] for k in s1["B1R_S1"]})
    for lab, cap in (("none", float("inf")), ("p90", pct["p90"])):
        d = [statistics.mean(((s1["SO_S1"][(t, s)]["score"] or 0) * (s1["SO_S1"][(t, s)]["total"] <= cap))
                             - ((s1["B1R_S1"][(t, s)]["score"] or 0) * (s1["B1R_S1"][(t, s)]["total"] <= cap)) for s in (1, 2, 3, 4))
             for t in tasks]
        out["s1_ceiling"][f"sd_task_SO_minus_B1R_{lab}"] = round(statistics.stdev(d), 4)
        out["s1_ceiling"][f"mde_points_80pct_{lab}"] = round(100 * 2.8 * statistics.stdev(d) / len(d) ** 0.5, 2)
    out["calibration_no_subcall_runs"] = {
        "runs": len(calib),
        "ratio_in": summ([round(x, 4) for x, _ in calib]), "ratio_out": summ([round(y, 4) for _, y in calib])}
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps({k: (v["total"]["mean"], v["total"]["median"]) for k, v in out["sets"].items() if v["total"]}))
    print(json.dumps(out["calibration_no_subcall_runs"]))


if __name__ == "__main__":
    main()
