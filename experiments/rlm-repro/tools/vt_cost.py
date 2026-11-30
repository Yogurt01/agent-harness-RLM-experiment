"""GPU-h estimate of "Cross-partition voting on 131K data" (2026-11-30), from the MEASURED times of version 1 of
bnnguynhu/rlm-r1keyed-robustness (same model, server settings, kernel base, R1-keyed template, sampling and concurrency).
Reads timings and env fields only (no reply text). Kaggle counts a session's wall-clock hours as GPU-h.

Model:
  fixed     rk version 1's fixed cost: the start of its first generated phase (install, model download, vLLM start, the
            runner's sanity check) minus its R2 diagnosis (not in this kernel) + its end after the last phase (model
            stop, GPU check, files);
  requests  n x rk version 1's measured R1-keyed time per request (P1-P3: 1,125 requests at CONCURRENCY 16). Upper
            bound: x UPPER (longer replies, retries).
Cap: CAP_S, the kernel's BUDGET_S (--timeout of the push).

Usage (from experiments/rlm-repro/): python3 -I -B tools/vt_cost.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RK = os.path.join(HERE, "..", "outputs", "labelcheck", "rk")
UPPER, CAP_S = 3.0, 10800
STAGE = "{}_requests:qwen3-4b-instruct-2507"


def main():
    env = json.load(open(os.path.join(RK, "env.json")))
    tm = {r["stage"]: r for r in json.load(open(os.path.join(RK, "timings.json")))}
    ps = [tm[STAGE.format(p)] for p in ("p1", "p2", "p3")]
    last = tm[STAGE.format("s2")]
    end = env["total_secs"] - (last["start"] + last["secs"])
    fixed = ps[0]["start"] - tm["r2_diag"]["secs"] + end
    per_req = sum(p["secs"] for p in ps) / sum(p["listed"] for p in ps)
    n = json.load(open(os.path.join(HERE, "vt_units.json")))["requests"]
    point = fixed + n * per_req
    upper = fixed + UPPER * n * per_req
    print(f"rk version 1: fixed {fixed:.1f} s (first generated phase at {ps[0]['start']:.1f} s, minus the R2 diagnosis "
          f"{tm['r2_diag']['secs']:.1f} s, plus the end {end:.1f} s); P1-P3 {sum(p['secs'] for p in ps):.1f} s for "
          f"{sum(p['listed'] for p in ps)} requests = {per_req:.4f} s per request")
    print(f"requests {n}: point {n * per_req:.0f} s, upper {UPPER * n * per_req:.0f} s (x {UPPER:g})")
    print(f"session: point {point:.0f} s = {point / 3600:.2f} GPU-h; upper {upper:.0f} s = {upper / 3600:.2f} GPU-h; cap "
          f"{CAP_S} s = {CAP_S / 3600:.2f} GPU-h ({CAP_S / upper:.2f} x the upper bound)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
