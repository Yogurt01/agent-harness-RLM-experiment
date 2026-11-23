"""GPU-h estimate of the "checker strength and confidence" session (2026-11-23). No data read: inputs are constants with
sources. Every figure is an estimate [Hyp]; the F throughputs have no measurement on this setup.

Phases: install once; 4B download and start; K scoring; K-prefix scoring; F: download, start, prompt tokenization,
probe, requests. Point: the primary (Qwen2.5-32B-Instruct-AWQ) passes the probe. Upper: the larger of two paths,
(a) the primary passes the probe and runs every F request at its low rate, and (b) the primary fails the probe (probe
at its low rate), is stopped (grace + GPU wait) and the fallback (Mistral-Small-24B-Instruct-2501-AWQ) runs every F
request at its low rate; download and start at their upper times in both.
Sources (local outputs; aggregates only):
  install 366.2 s point ((c') pilot), 788.8 s upper (version 16); label-check session 1: 4B download 69.4 s, vLLM start
    124.2 s, 7,520 requests in 1,204.4 s (6.24 requests/s with 16 in flight) (outputs/labelcheck/s1/timings.json);
  label-check session 3: Mistral-7B download 125.2 s (about 14.5 GB, about 116 MB/s) (outputs/labelcheck/s3/timings.json);
  output tokens per reply: 109.9 (Qwen3-8B, S3 single-question sub-calls, tools/labelcheck_cost.py); D's Mistral-7B
    replies had a mean of 42.6 (outputs/labelcheck/s3, counts only), so 109.9 is the larger of the two measured means;
  model sizes (Hugging Face metadata, 2026-11-23): Qwen2.5-32B AWQ 19.33 GB, Mistral-Small-24B AWQ 14.23 GB;
  K-prefix: 743 cuts; prefix length median 94, 95th percentile 301, maximum 1,329 characters (tools/csc_prepare.py).
K and K-prefix: 4,482 and 4,458 scoring requests (one token list each, 1 generated token, at most 2 units in flight);
  point = the label-check session-1 request rate (a request there also generated about 94 tokens); upper = twice that
  (0.64 s per request with 2 in flight).
F throughput (aggregate generation tokens/s with 16 in flight) [Hyp, no measurement]: AWQ 4-bit runs on T4 (compute
  capability 7.5) only through vLLM's plain "awq" kernels (awq_marlin and gptq_marlin need 8.0); Mistral-7B in fp16
  reached a median of 251.0 tokens/s in label-check session 3. Point 90 (Qwen2.5-32B) and 120 (Mistral-Small-24B);
  upper (low) 40 and 50.
"""
INSTALL_S, INSTALL_UP_S = 366.2, 788.8
K4B_START_S = 69.4 + 124.2
K_REQS, KP_REQS, S1_RATE = 747 * 6, 743 * 6, 7520 / 1204.4
F_REQS, PROBE_N = 747 * 5, 100
OUT_TOK, OUT_TOK_UP = 109.9, 2 * 109.9
MODELS = {"primary": {"name": "Qwen2.5-32B-Instruct-AWQ", "gb": 19.33, "tput": 90.0, "tput_low": 40.0},
          "fallback": {"name": "Mistral-Small-24B-Instruct-2501-AWQ", "gb": 14.23, "tput": 120.0, "tput_low": 50.0}}
DL_MBS, DL_MBS_LOW = 116.0, 50.0
START_S, START_UP_S = 300.0, 900.0
STOP_UP_S = 30 + 180  # SIGTERM grace + longest GPU-memory wait (kernel constants)
CAP_S, SAVE_S, PHASE_END_4B, F_KEPT_S = 28800, 300, 4800, 22000  # kernel_labelcheck/csc_src.py


def gen_s(n, tok, tput):
    return n * tok / tput


def setup_up(m):
    return m["gb"] * 1000 / DL_MBS_LOW + START_UP_S


def main():
    k_point, k_up = K_REQS / S1_RATE, 2 * K_REQS / S1_RATE
    kp_point, kp_up = KP_REQS / S1_RATE, 2 * KP_REQS / S1_RATE
    p4 = INSTALL_S + K4B_START_S + k_point + kp_point
    u4 = INSTALL_UP_S + 2 * K4B_START_S + k_up + kp_up
    P, F = MODELS["primary"], MODELS["fallback"]
    f_point = P["gb"] * 1000 / DL_MBS + START_S + gen_s(F_REQS, OUT_TOK, P["tput"])
    path_a = setup_up(P) + gen_s(F_REQS, OUT_TOK_UP, P["tput_low"])
    path_b = (setup_up(P) + gen_s(PROBE_N, OUT_TOK_UP, P["tput_low"]) + STOP_UP_S + setup_up(F)
              + gen_s(F_REQS, OUT_TOK_UP, F["tput_low"]))
    f_up = max(path_a, path_b)
    print(f"4B phase (install, download, start, K {K_REQS} and K-prefix {KP_REQS} scoring requests): point {p4:.0f} s "
          f"(K {k_point:.0f}, K-prefix {kp_point:.0f}), upper {u4:.0f} s (K {k_up:.0f}, K-prefix {kp_up:.0f}); phase end "
          f"{PHASE_END_4B} s")
    print(f"F phase ({F_REQS} requests): point {f_point:.0f} s ({P['name']} passes the probe; generation "
          f"{gen_s(F_REQS, OUT_TOK, P['tput']):.0f} s); upper {f_up:.0f} s = max(primary at {P['tput_low']:.0f} "
          f"tokens/s: {path_a:.0f} s; primary fails the probe, {F['name']} at {F['tput_low']:.0f} tokens/s: "
          f"{path_b:.0f} s); time kept {F_KEPT_S} s")
    tp, tu = p4 + f_point, u4 + f_up
    checks = {"4B phase upper <= its phase end": u4 <= PHASE_END_4B,
              "time left for F >= time kept for F": CAP_S - SAVE_S - PHASE_END_4B >= F_KEPT_S,
              "F phase upper <= time kept for F": f_up <= F_KEPT_S,
              "session upper <= cap - save": tu <= CAP_S - SAVE_S}
    for name, ok in checks.items():
        print(f"check {name}: {int(ok)}")
    print(f"session: point {tp:.0f} s = {tp / 3600:.2f} GPU-h; upper {tu:.0f} s = {tu / 3600:.2f} GPU-h; cap {CAP_S} s = "
          f"{CAP_S / 3600:.1f} h")
    if not all(checks.values()):
        raise SystemExit("cost check failed")


if __name__ == "__main__":
    main()
