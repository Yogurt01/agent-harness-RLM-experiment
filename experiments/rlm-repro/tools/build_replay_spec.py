"""Build the replay spec for the real-vLLM event-loop replay from saved v3 trajectories (local, read-only).

For each run, the turns that made sub-calls, in order, with:
  - gap_before: generation time of that turn (iteration_time minus code execution time), i.e. how long
    pooled connections sat idle before the turn's first sub-call (0 for the first replayed turn);
  - batches: the exact batch sizes, in order, from the runner's subcall_records (consecutive single
    llm_query calls grouped as ["single", n]);
  - prompts: the turn's logged prompts in logged order, cycled to fill the attempted count (prompts of
    failed calls were not logged, so they are approximated by the same turn's logged prompts).
Per-turn attempted counts come from the v3 analysis in LOG.md (TURN_ATTEMPTS). 14000049's turn 7
(388 sequential single calls, 819 s in v3) is shortened to its first SINGLES_CAP calls.

Usage: python tools/build_replay_spec.py outputs/v3 kernel_replay/replay_spec.json
"""

import json
import sys
from itertools import cycle, islice
from pathlib import Path

TURN_ATTEMPTS = {"oolong_14000057_d1": {3: 388}, "oolong_14000020_d1": {3: 20, 4: 20, 5: 388},
                 "oolong_14000049_d1": {6: 388, 7: 388}}
SINGLES_CAP = 40


def main() -> None:
    d, out = Path(sys.argv[1]), Path(sys.argv[2])
    rows = {r["run_id"]: r for r in map(json.loads, open(d / "results.jsonl"))}
    spec = {}
    for rid, attempts in TURN_ATTEMPTS.items():
        recs = list(rows[rid]["subcall_records"])
        assert sum(r["n"] for r in recs) == sum(attempts.values()) == rows[rid]["subcalls_attempted"], rid
        its = [json.loads(x) for x in open(next((d / "trajectories" / rid).glob("*.jsonl")))][1:]
        turns = []
        for turn, want in attempts.items():
            it = its[turn - 1]
            batches, got = [], 0
            while got < want:
                r = recs.pop(0)
                kind = "single" if r["kind"] == "llm_query" else "batched"
                if kind == "single" and batches and batches[-1][0] == "single":
                    batches[-1][1] += 1
                else:
                    batches.append([kind, r["n"]])
                got += r["n"]
            assert got == want, (rid, turn, got, want)
            if batches[-1][0] == "single" and batches[-1][1] > SINGLES_CAP:
                batches[-1][1] = SINGLES_CAP
            attempted = sum(n for _, n in batches)
            calls = [c for cb in it["code_blocks"] for c in cb["result"].get("rlm_calls", [])]
            gen = it["iteration_time"] - sum(cb["result"].get("execution_time") or 0 for cb in it["code_blocks"])
            turns.append({"turn": turn, "gap_before": round(gen, 1) if turns else 0.0, "batches": batches,
                          "attempted": attempted, "attempted_in_v3": want, "logged_in_v3": len(calls),
                          "prompts": list(islice(cycle(str(c["prompt"]) for c in calls), attempted))})
        assert not recs, (rid, len(recs))
        spec[rid] = turns
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(spec))
    for rid, turns in spec.items():
        for t in turns:
            sizes = [f"{k[0]}{n}" for k, n in t["batches"]]
            print(f"{rid} turn {t['turn']}: gap_before {t['gap_before']} s, {len(t['batches'])} groups {sizes[:4]}{'…' if len(sizes) > 4 else ''}, "
                  f"replayed {t['attempted']} (v3 attempted {t['attempted_in_v3']}, logged {t['logged_in_v3']}), "
                  f"prompt chars median {sorted(map(len, t['prompts']))[len(t['prompts']) // 2]}")
    print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
