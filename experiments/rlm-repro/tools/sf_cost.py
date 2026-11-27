"""GPU-h estimate of the "sub-call formats" session (DRAFT 2026-11-27), from measured times of earlier sessions on the
same model and server settings (Qwen3-4B-Instruct-2507, vLLM on 2 x T4). Reads timings and completion-token counts
only (no reply text). Kaggle counts a session's wall-clock hours as GPU-h (checker strength: 4,961.5 s = 1.38 GPU-h).

Model:
  overhead   install + model download + vLLM start + sanity: the larger of the label-check session 1 and the checker-
             strength session (both on this model).
  R2         K-direct's measured time per scored candidate (k_scores: 747 units x 6 labels, K_CONCURRENCY 2) times the
             number of R2 scorings (requests x 2 candidates). Upper bound: x UPPER_SCORING.
  R3         the pilot's session-1 time per completion token (all its requests) times the tokens of its arm A (same
             model, sampling, seeds and number of requests; R3's prompts are longer by the definitions). Upper bound:
             x UPPER_GEN.
  R1-keyed   requests x TOKENS_PER_ITEM x items per request x the same time per token. Upper bound: x UPPER_GEN.
Cap: CAP_S, the kernel's BUDGET_S (--timeout of the push).

Usage (from experiments/rlm-repro/): python3 -I -B tools/sf_cost.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "outputs", "labelcheck")
UPPER_SCORING, UPPER_GEN, TOKENS_PER_ITEM, CAP_S = 2.0, 3.0, 10, 10800


def stages(path):
    return {r["stage"]: r for r in json.load(open(path))}


def main():
    s1, csc = stages(os.path.join(OUT, "s1", "timings.json")), stages(os.path.join(OUT, "csc", "timings.json"))
    pre = lambda t: next(v["start"] for k, v in t.items() if k.startswith("sanity:")) + \
        next(v["secs"] for k, v in t.items() if k.startswith("sanity:"))
    overhead = max(pre(s1), pre(csc))
    k = csc["k_scores:qwen3-4b-instruct-2507"]
    per_candidate = k["secs"] / (k["listed"] * 6)
    tok = {"A": 0, "all": 0}
    for line in open(os.path.join(OUT, "s1", "labelcheck", "replies.jsonl")):
        r = json.loads(line)
        n = r.get("completion_tokens") or 0
        tok["all"] += n
        tok["A"] += n if r.get("arm") == "A" else 0
    per_token = s1["requests:qwen3-4b-instruct-2507"]["secs"] / tok["all"]
    rec = json.load(open(os.path.join(HERE, "sf_units.json")))
    n = rec["request_counts"]
    items = sum(len(b) for b in rec["r1_batches"]) / len(rec["r1_batches"])
    point = {"R2": n["R2"] * 2 * per_candidate, "R3": tok["A"] * per_token * n["R3"] / 3735,
             "R1": n["R1"] * TOKENS_PER_ITEM * items * per_token}
    upper = {"R2": point["R2"] * UPPER_SCORING, "R3": point["R3"] * UPPER_GEN, "R1": point["R1"] * UPPER_GEN}
    tp, tu = overhead + sum(point.values()), overhead + sum(upper.values())
    print(f"inputs: overhead {overhead:.1f} s; K-direct {per_candidate:.4f} s per scored candidate; pilot session 1 "
          f"{1000 * per_token:.2f} ms per completion token; arm A {tok['A']} tokens")
    print(f"requests: {json.dumps(n, sort_keys=True)}; R2 scorings {n['R2'] * 2}; R1 items per request {items:.2f}")
    for X in ("R2", "R3", "R1"):
        print(f"{X}: point {point[X]:.0f} s, upper {upper[X]:.0f} s")
    print(f"session: point {tp:.0f} s = {tp / 3600:.2f} GPU-h; upper {tu:.0f} s = {tu / 3600:.2f} GPU-h; cap {CAP_S} s = "
          f"{CAP_S / 3600:.2f} GPU-h ({CAP_S / tu:.2f} x the upper bound)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
