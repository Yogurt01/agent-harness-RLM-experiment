"""GPU-h estimate of "Full-coverage replay for answer-driven sub-calls (data collection)" (2026-11-30), from the
MEASURED times of version 1 of bnnguynhu/rlm-voting-131k (same model, server settings, kernel base, R1-keyed template,
sampling and concurrency). Reads timings and env fields only (no reply text). Kaggle counts a session's wall-clock hours
as GPU-h.

Model:
  fixed     vt version 1's fixed cost: the start of its first generated phase (install, model download, vLLM start, the
            runner's sanity check) + its end after the last phase (model stop, GPU check, files);
  requests  n x vt version 1's measured time per request (W0-W3: 9,900 requests at CONCURRENCY 16). Upper bound: x UPPER
            (longer replies, retries).
Cap: CAP_S, the kernel's BUDGET_S (--timeout of the push).

Usage (from experiments/rlm-repro/): python3 -I -B tools/fc_cost.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
VT = os.path.join(HERE, "..", "outputs", "labelcheck", "vt")
UPPER, CAP_S = 3.0, 14400
STAGE = "{}_requests:qwen3-4b-instruct-2507"


def main():
    env = json.load(open(os.path.join(VT, "env.json")))
    tm = {r["stage"]: r for r in json.load(open(os.path.join(VT, "timings.json")))}
    ws = [tm[STAGE.format(w)] for w in ("w0", "w1", "w2", "w3")]
    end = env["total_secs"] - (ws[-1]["start"] + ws[-1]["secs"])
    fixed = ws[0]["start"] + end
    per_req = sum(w["secs"] for w in ws) / sum(w["listed"] for w in ws)
    rec = json.load(open(os.path.join(HERE, "fc_units.json")))
    n = rec["requests"]
    point = fixed + n * per_req
    upper = fixed + UPPER * n * per_req
    print(f"vt version 1: fixed {fixed:.1f} s (first generated phase at {ws[0]['start']:.1f} s, plus the end {end:.1f} s); "
          f"W0-W3 {sum(w['secs'] for w in ws):.1f} s for {sum(w['listed'] for w in ws)} requests = {per_req:.4f} s per "
          f"request")
    print(f"requests {n}: {json.dumps(rec['request_counts'], sort_keys=True)}; point {n * per_req:.0f} s, upper "
          f"{UPPER * n * per_req:.0f} s (x {UPPER:g})")
    print(f"session: point {point:.0f} s = {point / 3600:.2f} GPU-h; upper {upper:.0f} s = {upper / 3600:.2f} GPU-h; cap "
          f"{CAP_S} s = {CAP_S / 3600:.2f} GPU-h ({CAP_S / upper:.2f} x the upper bound)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
