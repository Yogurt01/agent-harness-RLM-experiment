"""GPU-h estimate of the label-check pilot session (PROPOSED 2026-11-19). No data read: inputs are constants with sources.

Per model: generation time = requests x mean output tokens / aggregate generation throughput at 16 requests in flight.
The setup counts both models: install once, then download and vLLM start for the 4B and again for the 8B.
Point: measured mean output tokens and the median throughput; upper: twice the mean output tokens and the lowest
session median throughput. Setup: download and vLLM start times as measured; install 366.2 s (point) and 788.8 s
(upper, the slowest install recorded, version 16). Prompt processing is
left out (about 70 input tokens per request; prefill throughput is far above the decode rate).
Sources (measured 2026-11-19 from local outputs; aggregates only):
  output tokens per single-question sub-call with gold: S1 (4B) mean 100.0 (10,476 calls, usage records of
    outputs/stepA trajectories); S3 (8B) mean 109.9 (11,522 calls without the enforced-limit text, versions 22-24);
  vLLM 5-s metric lines with 16 requests running (generation tokens/s): 4B Step A median 219.8 (149 lines);
    8B sessions 1-3 medians 167.6, 257.1, 137.9;
  setup: install 71.1 s (4B, version 7), 366.2 s ((c') pilot), 788.8 s (version 16, HANDOFF.md), download 31.4 s (4B) and 64.9 s (8B), vLLM start
    115.0 s (4B) and 160.0 s (8B) (LOG.md, versions 7 and 18).
"""
REQ = {"4b": {"gate4b": 50, "A": 747 * 5, "B": 747 * 3}, "8b": {"gate8b": 50, "C": 747 * 5}}
OUT_TOK = {"4b": 100.0, "8b": 109.9}
TPUT_POINT = {"4b": 219.8, "8b": 167.6}
TPUT_LOW = {"4b": 219.8, "8b": 137.9}
INSTALL_S, INSTALL_UP_S = 366.2, 788.8
START_S = {"4b": 31.4 + 115.0, "8b": 64.9 + 160.0}  # model download + vLLM start, per model (the 8B restart included)
SETUP_S = INSTALL_S + sum(START_S.values())
SETUP_UP_S = INSTALL_UP_S + sum(START_S.values())
CAP_S, SAVE_S, RESERVE_8B_S = 14400, 300, 6600  # kernel_labelcheck/labelcheck_src.py


def main():
    tot_p, tot_u = SETUP_S, SETUP_UP_S
    print(f"setup {SETUP_S:.0f} s (upper {SETUP_UP_S:.0f} s)")
    for mk, arms in REQ.items():
        n = sum(arms.values())
        p = n * OUT_TOK[mk] / TPUT_POINT[mk]
        u = n * 2 * OUT_TOK[mk] / TPUT_LOW[mk]
        tot_p += p
        tot_u += u
        print(f"{mk}: requests {n} ({arms}); point {p:.0f} s ({p / 3600:.2f} h), upper {u:.0f} s ({u / 3600:.2f} h)")
    up = {mk: sum(a.values()) * 2 * OUT_TOK[mk] / TPUT_LOW[mk] for mk, a in REQ.items()}
    p8 = START_S["8b"] + up["8b"]
    p4 = INSTALL_UP_S + START_S["4b"] + up["4b"]
    print(f"8B phase upper (download, vLLM restart, requests) {p8:.0f} s <= reserve {RESERVE_8B_S} s: {int(p8 <= RESERVE_8B_S)}; "
          f"4B phase upper (install, download, start, requests) {p4:.0f} s <= {CAP_S - SAVE_S - RESERVE_8B_S} s: "
          f"{int(p4 <= CAP_S - SAVE_S - RESERVE_8B_S)}")
    print(f"session: point {tot_p:.0f} s = {tot_p / 3600:.2f} GPU-h; upper {tot_u:.0f} s = {tot_u / 3600:.2f} GPU-h; "
          f"cap {CAP_S} s = {CAP_S / 3600:.1f} GPU-h")


if __name__ == "__main__":
    main()
