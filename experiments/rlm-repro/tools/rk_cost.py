"""GPU-h estimate of "R1-keyed robustness" (DRAFT 2026-11-29), from the MEASURED times of version 1 of
bnnguynhu/rlm-subcall-formats (same model, server settings, kernel base, template, sampling and concurrency). Reads
timings and env fields only (no reply text). Kaggle counts a session's wall-clock hours as GPU-h.

Model:
  fixed      version 1's measured fixed cost: the start of its first generated phase (install, model download, vLLM
             start, the runner's sanity check, the scoring sanity check) + its end after the last phase (model stop,
             GPU check, files);
  diagnosis  DIAG_S (6 greedy completions of at most 8 tokens and about 40 tokenize / detokenize / scoring calls on
             arithmetic prompts; version 1's scoring sanity check, 6 scorings, took 0.7 s);
  requests   n x version 1's measured R1-keyed time per request (66.7 s for 375 requests at CONCURRENCY 16). Upper
             bound: x UPPER (longer S2 items, retries).
Cap: CAP_S, the kernel's BUDGET_S (--timeout of the push).

Usage (from experiments/rlm-repro/): python3 -I -B tools/rk_cost.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
V1 = os.path.join(HERE, "..", "outputs", "labelcheck", "sf")
UPPER, DIAG_S, CAP_S = 3.0, 30.0, 3600


def main():
    env = json.load(open(os.path.join(V1, "env.json")))
    tm = {r["stage"]: r for r in json.load(open(os.path.join(V1, "timings.json")))}
    r3, r1 = tm["r3_requests:qwen3-4b-instruct-2507"], tm["r1_requests:qwen3-4b-instruct-2507"]
    fixed = r3["start"] + (env["total_secs"] - (r1["start"] + r1["secs"]))
    per_req = r1["secs"] / r1["listed"]
    n = json.load(open(os.path.join(HERE, "rk_units.json")))["request_counts"]
    total = sum(n.values())
    point = fixed + DIAG_S + total * per_req
    upper = fixed + DIAG_S + UPPER * total * per_req
    print(f"version 1: fixed {fixed:.1f} s (first generated phase at {r3['start']:.1f} s, end after the last phase "
          f"{env['total_secs'] - (r1['start'] + r1['secs']):.1f} s); R1-keyed {r1['secs']} s for {r1['listed']} "
          f"requests = {per_req:.4f} s per request")
    print(f"requests {total}: {json.dumps(n, sort_keys=True)}; diagnosis {DIAG_S:.0f} s")
    for arm in sorted(n):
        print(f"{arm}: point {n[arm] * per_req:.0f} s, upper {UPPER * n[arm] * per_req:.0f} s")
    print(f"session: point {point:.0f} s = {point / 3600:.2f} GPU-h; upper {upper:.0f} s = {upper / 3600:.2f} GPU-h; cap "
          f"{CAP_S} s = {CAP_S / 3600:.2f} GPU-h ({CAP_S / upper:.2f} x the upper bound)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
