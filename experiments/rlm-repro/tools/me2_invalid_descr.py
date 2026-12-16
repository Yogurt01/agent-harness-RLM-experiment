"""Map-extract pilot v2: descriptive counts after the result INVALID (docs/map-extract-pilot-v2.md, "Validity": no
FULL / STOP decision; descriptive measures labelled as from an invalid run). Written after the validity check
(2026-12-16), not registered. It never reads the field holding a run's grade and does not compute any accuracy: the
order of 2026-12-16 forbids grading after INVALID. The registered tool tools/me2_analysis.py is not run (RUN stays
False), and the diagnosis W0-W3 / coverage / H flags is not computed (its per-run follow-up classifies runs by their
graded outcome).
Counts only, no text: validity (cut share per benchmark, as tools/me2_analysis.validity); extraction records per run;
S1 cut replies by part index; runs whose root code names `evidence`; whole-run cost (root sub-calls, tokens, time);
v1 against v2; B1 seed 1 cost.
Run (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/me2_invalid_descr.py --out outputs/me2_invalid_descr.json
"""
import argparse, collections, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me2_analysis as m2a  # noqa: E402

RAW = os.path.join(HERE, "..", "..", "..", "..", "analysis-raw")
V2 = {"S1": os.path.join(RAW, "me2", "oolong-s1", "me2"), "CodeQA": os.path.join(RAW, "me2", "codeqa-s1", "me2")}
V1 = {"S1": os.path.join(RAW, "me", "oolong-s1", "me"), "CodeQA": os.path.join(RAW, "me", "codeqa-s1", "me")}
CQD1_K1 = os.path.join(RAW, "codeqa-d1", "k1")


def jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def by_part(rows):
    """S1: replies, cut replies and completion tokens by part index (1..n)."""
    n, cut, tok = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    for r in rows:
        for i, p in enumerate((r.get("map_extract") or {}).get("per_part") or []):
            n[i + 1] += 1
            cut[i + 1] += p.get("finish") == "length"
            tok[i + 1].append(p.get("completion_tokens") or 0)
    return {str(k): {"replies": n[k], "cut": cut[k], "completion_tokens_median": statistics.median(tok[k])} for k in sorted(n)}


def ext(ma, rows, tdir):
    e = ma.extraction_cost(rows)
    e["none_share"] = round(e["none"] / e["ok"], 4) if e["ok"] else None
    e["cut_share"] = round(e["finish_length"] / e["ok"], 4) if e["ok"] else None
    e["completion_tokens_per_reply"] = round(e["completion_tokens"] / e["ok"], 1) if e["ok"] else None
    e["evidence_use"] = ma.evidence_use(rows, tdir)
    return e


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit("--out exists")
    ma = m2a.load_pinned("me_analysis.py")
    can = ma.load("cg_analysis.py")
    v2 = {b: jsonl(os.path.join(V2[b], "results.jsonl")) for b in V2}
    v1 = {b: jsonl(os.path.join(V1[b], "results.jsonl")) for b in V1}
    out = {"validity": m2a.validity(v2["S1"], v2["CodeQA"]), "config_ok": m2a.config_ok(v2["S1"] + v2["CodeQA"])}
    out["result"] = "INVALID" if not out["validity"]["valid"] else "VALID (run tools/me2_analysis.py)"
    td = lambda d: os.path.join(d, "trajectories")
    out["extraction"] = {f"{v}_{b}": ext(ma, rows[b], td((V1 if v == "ME1" else V2)[b]))
                         for v, rows in (("ME1", v1), ("ME2", v2)) for b in ("S1", "CodeQA")}
    out["s1_by_part"] = {"ME1": by_part(v1["S1"]), "ME2": by_part(v2["S1"])}
    b1, _tasks = ma.s1_rows_b1(can)
    kb_dirs = [os.path.join(HERE, "..", os.path.dirname(p), "trajectories") for p in can.B1_S1_FILES]
    b1_tdir = ma.linked_tdir([(k, list(b1.values())) for k in kb_dirs])
    b1c = ma.cq_rows([os.path.join(CQD1_K1, "codeqa_d1", "results.jsonl")], "lib", can)
    k1_tdir = os.path.join(CQD1_K1, "codeqa_d1", "trajectories")
    out["cost"] = {"B1_S1": ma.whole_cost(list(b1.values()), b1_tdir, can),
                   "ME1_S1": ma.whole_cost(v1["S1"], td(V1["S1"]), can),
                   "ME2_S1": ma.whole_cost(v2["S1"], td(V2["S1"]), can),
                   "B1_CodeQA": ma.whole_cost(list(b1c.values()), k1_tdir, can),
                   "ME1_CodeQA": ma.whole_cost(v1["CodeQA"], td(V1["CodeQA"]), can),
                   "ME2_CodeQA": ma.whole_cost(v2["CodeQA"], td(V2["CodeQA"]), can)}
    out["runs"] = {f"ME2_{b}": {"rows": len(v2[b]), "status": dict(collections.Counter(r.get("status") for r in v2[b])),
                                "ended_by": dict(collections.Counter(r.get("ended_by") for r in v2[b])),
                                "guard_stops": sum(bool(r.get("guard_stop")) for r in v2[b])} for b in v2}
    text = json.dumps(out, indent=1, sort_keys=True)
    open(a.out, "w").write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
