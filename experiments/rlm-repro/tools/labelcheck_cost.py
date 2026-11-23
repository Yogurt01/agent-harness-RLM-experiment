"""GPU-h estimate of the label-check pilot sessions (PROPOSED 2026-11-19; Amendment 1 PROPOSED 2026-11-20). No data
read: inputs are constants with sources.

Per model: generation time = requests x mean output tokens / aggregate generation throughput at 16 requests in flight.
Point: measured mean output tokens and the median throughput; upper: twice the mean output tokens and the lowest
session median throughput. Each session installs once; each model adds its download and vLLM start. Install 366.2 s
(point) and 788.8 s (upper, the slowest install recorded, version 16). Prompt processing is left out (about 70 input
tokens per request for A, C and D, about 100 for E; prefill throughput is far above the decode rate).
The other-family model (D) has no measurement on this setup: its tokens and throughput are taken from Qwen3-8B (a model
of similar size), and its upper bound adds one failed attempt of the primary (download and start) before the fallback.
Sources (measured 2026-11-19 from local outputs; aggregates only):
  output tokens per single-question sub-call with gold: S1 (4B) mean 100.0 (10,476 calls, usage records of
    outputs/stepA trajectories); S3 (8B) mean 109.9 (11,522 calls without the enforced-limit text, versions 22-24);
  vLLM 5-s metric lines with 16 requests running (generation tokens/s): 4B Step A median 219.8 (149 lines);
    8B sessions 1-3 medians 167.6, 257.1, 137.9;
  setup: install 71.1 s (4B, version 7), 366.2 s ((c') pilot), 788.8 s (version 16, HANDOFF.md), download 31.4 s
    (4B) and 64.9 s (8B), vLLM start 115.0 s (4B) and 160.0 s (8B) (LOG.md, versions 7 and 18).
"""
SESSIONS = {"1": {"4b": {"gate4b": 50, "A": 747 * 5, "E": 747 * 5}},
            "2": {"8b": {"gate8b": 50, "C": 747 * 5}, "x": {"D": 747 * 5}},
            "3": {"x": {"D": 747 * 5}}}  # Amendment 2: D again, alone
OUT_TOK = {"4b": 100.0, "8b": 109.9, "x": 109.9}
TPUT_POINT = {"4b": 219.8, "8b": 167.6, "x": 167.6}
TPUT_LOW = {"4b": 219.8, "8b": 137.9, "x": 137.9}
INSTALL_S, INSTALL_UP_S = 366.2, 788.8
START_S = {"4b": 31.4 + 115.0, "8b": 64.9 + 160.0, "x": 64.9 + 160.0}  # model download + vLLM start
FALLBACK_UP_S = {"x": 64.9 + 160.0}  # one failed attempt of the primary before the fallback (upper only)
CAP_S = {"1": 10800, "2": 18000, "3": 10800}
SAVE_S, PHASE_END_S, D_KEPT_S = 300, {"8b": 8500}, 7000  # kernel_labelcheck/labelcheck_src.py


def main():
    tp = tu = 0
    for s, models in SESSIONS.items():
        p, u = INSTALL_S, INSTALL_UP_S
        phase_up = {}
        for mk, arms in models.items():
            n = sum(arms.values())
            gp = n * OUT_TOK[mk] / TPUT_POINT[mk]
            gu = n * 2 * OUT_TOK[mk] / TPUT_LOW[mk]
            p += START_S[mk] + gp
            phase_up[mk] = START_S[mk] + FALLBACK_UP_S.get(mk, 0) + gu
            u += phase_up[mk]
            print(f"session {s} {mk}: requests {n} ({arms}); generation point {gp:.0f} s, upper {gu:.0f} s; "
                  f"phase upper with download and start {phase_up[mk]:.0f} s")
        if "8b" in phase_up and "x" in phase_up:
            first = INSTALL_UP_S + phase_up["8b"]
            left = CAP_S[s] - SAVE_S - PHASE_END_S["8b"]
            checks = {"8B phase upper with install <= 8B phase end": first <= PHASE_END_S["8b"],
                      "time left for D >= time kept for D": left >= D_KEPT_S,
                      "D phase upper <= time kept for D": phase_up["x"] <= D_KEPT_S}
            print(f"session {s}: 8B phase upper with install {first:.0f} s, phase end {PHASE_END_S['8b']} s; time left "
                  f"for D {left} s, kept {D_KEPT_S} s; D phase upper {phase_up['x']:.0f} s")
            for name, ok in checks.items():
                print(f"session {s}: check {name}: {int(ok)}")
                if not ok:
                    raise SystemExit(f"cost check failed: {name}")
        print(f"session {s}: point {p:.0f} s = {p / 3600:.2f} GPU-h; upper {u:.0f} s = {u / 3600:.2f} GPU-h; cap "
              f"{CAP_S[s]} s = {CAP_S[s] / 3600:.1f} h; upper <= cap - save: {int(u <= CAP_S[s] - SAVE_S)}")
        if u > CAP_S[s] - SAVE_S:
            raise SystemExit(f"cost check failed: session {s} upper above its cap")
        tp, tu = tp + p, tu + u
    print(f"all sessions: point {tp / 3600:.2f} GPU-h; upper {tu / 3600:.2f} GPU-h; caps {sum(CAP_S.values()) / 3600:.1f} h")


if __name__ == "__main__":
    main()
