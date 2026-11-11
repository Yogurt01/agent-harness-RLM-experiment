"""Tests of tools/cprime_pilot_report.py on synthetic pilot folders (no dataset text, no model text, no GPU).

G0 a folder where every condition holds gives GO (exit 0).
S1-S18 one condition broken at a time gives STOP (exit 3) naming that condition (and, where the break also hits another
   condition by definition, that one too): wrong session, wrong revision, served model, model error, sanity reply with a
   tag, control without a tag, 24-token sanity prompt, root response with a tag, sub-call response with a tag, a listed
   run missing (C3 and C7), a recorded score, bad status, a context overflow, a failed sub-call not answered by the limit,
   a failed stress prompt, stress latency at the limit, calibration fallback, a run longer than 1,320 s.
P1 think tags only in the stress replies: C2 holds (reported, not a condition).
P2 failed sub-calls that are all answered by the enforced limit: C5 holds.
V1 a pinned file with a different sha256: exit 2, the file named, no data read; V2 the pinned files as they are: GO.
T1 the cost rule for x = 0 ... 5 depth-1 runs at the limit (the others at the 4B time, depth 0 at the 4B time, so the
   ratios are floored at 1.37): f = x / 5, and k, the point estimate and GO / STOP equal tools/cprime_cost.plan() at
   f = x / 5 and the table of the pre-registration (x = 0: k 2, 14.54; 1: k 3, 21.76; 2: k 3, 28.87; 3: STOP, 36.09 > 30;
   4 and 5: STOP, no k).

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_cprime_pilot_report.py
"""
import contextlib, copy, importlib.util, io, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []
REPS = 3000


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def base(pilot):
    t4 = pilot["qwen3_4b_wall_secs_version15"]
    rows = [{"run_id": k, "status": "ok", "score": None, "wall_secs": t4[k], "root_responses_checked": 5,
             "root_responses_with_think_tag": 0, "subcall_responses_checked": 3, "subcall_responses_with_think_tag": 0,
             "context_overflow": False, "subcalls_attempted": 3, "subcalls_completed": 3, "subcalls_failed": 0,
             "subcalls_limit_blocked": 0, "iterations": 4, "root_calls_at_max_tokens": 0} for k in pilot["run_ids"]]
    env = {"served_model": "qwen3-8b", "model_errors": [], "m8b_session": "cp-pilot"}
    tim = [{"stage": "download:qwen3-8b", "revision": "b968826d9c46dd6066d109eabc6255188de91218", "secs": 78.4},
           {"stage": "sanity:qwen3-8b", "think_tags_reply": 0, "usage": {"prompt_tokens": 28},
            "think_control": {"think_tags": 1}, "secs": 1.8}]
    stress = {"completed": 20, "failed": 0, "chunk_latency_s": 195.7, "calibration": {"chars_per_token": 2.06},
              "replies_with_think_tag": 0, "metrics_available": True, "samples": 10, "metrics_max": {}, "metrics_delta": {}}
    return {"rows": rows, "env": env, "tim": tim, "stress": stress}


def write(tmp, name, s):
    d = os.path.join(tmp, name)
    os.makedirs(os.path.join(d, "cppilot"))
    os.makedirs(os.path.join(d, "cppilot_stress"))
    with open(os.path.join(d, "cppilot", "results.jsonl"), "w") as f:
        for r in s["rows"]:
            f.write(json.dumps(r) + "\n")
    json.dump(s["env"], open(os.path.join(d, "env.json"), "w"))
    json.dump(s["tim"], open(os.path.join(d, "timings.json"), "w"))
    json.dump(s["stress"], open(os.path.join(d, "cppilot_stress", "stress.json"), "w"))
    return d


def run(rep, folder):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = rep.main(["--pilot", folder, "--reps", str(REPS)])
    out = buf.getvalue()
    stops = {l.split(":")[0][5:].strip() for l in out.splitlines() if l.startswith("STOP C")}
    return code, {s.split()[0] for s in stops}, out


def main():
    rep = load("cprime_pilot_report", os.path.join(HERE, "cprime_pilot_report.py"))
    cost = load("cprime_cost", os.path.join(HERE, "cprime_cost.py"))
    pilot = json.load(open(os.path.join(HERE, "cprime_pilot.json")))
    d1 = [k for k in pilot["run_ids"] if "_d1_" in k]
    with tempfile.TemporaryDirectory() as tmp:
        code, stops, _ = run(rep, write(tmp, "go", base(pilot)))
        check(f"G0 every condition holds: GO (exit {code}, stops {sorted(stops)})", code == 0 and not stops)

        def broken(name, edit, expect):
            s = base(pilot)
            edit(s)
            code, stops, _ = run(rep, write(tmp, name.split()[0], s))
            check(f"{name}: STOP by {sorted(expect)} (got exit {code}, {sorted(stops)})", code == 3 and stops == set(expect))

        def row(s, i):
            return s["rows"][i]
        broken("S1 session", lambda s: s["env"].update(m8b_session="pilot"), {"C1"})
        broken("S2 revision", lambda s: s["tim"][0].update(revision="x"), {"C1"})
        broken("S3 served", lambda s: s["env"].update(served_model="qwen3-4b-instruct-2507"), {"C1"})
        broken("S4 model error", lambda s: s["env"].update(model_errors=["e"]), {"C1"})
        broken("S5 sanity tag", lambda s: s["tim"][1].update(think_tags_reply=1), {"C2"})
        broken("S6 control", lambda s: s["tim"][1].update(think_control={"think_tags": 0}), {"C2"})
        broken("S7 sanity tokens", lambda s: s["tim"][1].update(usage={"prompt_tokens": 24}), {"C2"})
        broken("S8 root tag", lambda s: row(s, 0).update(root_responses_with_think_tag=1), {"C2"})
        broken("S9 sub-call tag", lambda s: row(s, 2).update(subcall_responses_with_think_tag=1), {"C2"})
        broken("S10 listed run without a row", lambda s: s["rows"].pop(3), {"C3", "C7"})
        broken("S11 score", lambda s: row(s, 1).update(score=1.0), {"C3"})
        broken("S12 status", lambda s: row(s, 2).update(status="ValueError"), {"C3"})
        broken("S13 overflow", lambda s: row(s, 0).update(context_overflow=True), {"C4"})
        broken("S14 failed sub-call", lambda s: row(s, 4).update(subcalls_failed=2, subcalls_limit_blocked=1), {"C5"})
        broken("S15 stress", lambda s: s["stress"].update(failed=1, completed=19), {"C6"})
        broken("S16 stress latency", lambda s: s["stress"].update(chunk_latency_s=450.0), {"C6"})
        broken("S17 calibration fallback", lambda s: s["stress"].update(calibration={"fallback": True}), {"C6"})
        broken("S18 depth-1 run longer than 1,320 s (it also reached the limit: x = 1, C8 still GO)", lambda s: row(s, 2).update(wall_secs=1320.5), {"C7"})

        s = base(pilot)
        s["stress"]["replies_with_think_tag"] = 6
        code, stops, _ = run(rep, write(tmp, "p1", s))
        check(f"P1 think tags only in stress replies: C2 holds (exit {code})", code == 0 and not stops)
        s = base(pilot)
        s["rows"][2].update(wall_secs=921.0, status="TimeoutExceededError", subcalls_failed=150, subcalls_limit_blocked=150)
        code, stops, out = run(rep, write(tmp, "p2", s))
        check(f"P2 failed sub-calls all answered by the limit: C5 holds (stops {sorted(stops)})", "C5" not in stops)

        expect = {0: (2, 14.54, True), 1: (3, 21.76, True), 2: (3, 28.87, True), 3: (4, 36.09, False), 4: (None, None, False), 5: (None, None, False)}
        per_task = cost.mc.blocks_h40(os.path.join(HERE, ".."))
        ok, cells = True, []
        for x in range(6):
            s = base(pilot)
            for r in s["rows"]:
                if r["run_id"] in d1[:x]:
                    r.update(wall_secs=920.0, status="TimeoutExceededError", subcalls_failed=10, subcalls_limit_blocked=10)
            rows = {r["run_id"]: r for r in s["rows"]}
            xx, f, r0, r1, pl = rep.rule(cost, per_task, rows, pilot, REPS)
            ref = cost.plan(per_task, x / 5, reps=REPS)
            code, stops, _ = run(rep, write(tmp, f"t{x}", s))
            k, pt, go = expect[x]
            cells.append(f"x={x}: f {f:.1f}, k {pl['k']}, point {pl.get('point_total')}, {'GO' if code == 0 else 'STOP'}")
            ok &= xx == x and f == x / 5 and (r0, r1) == (1.37, 1.37) and pl["k"] == ref["k"] == k \
                and (pl.get("point_total") == ref.get("point_total") == pt if pt is not None else pl.get("point_total") is None) \
                and (code == 0) == go and (stops == set() if go else stops == {"C8"})
        print("   " + "; ".join(cells))
        check("T1 cost rule for x = 0 ... 5 equals cprime_cost.plan() at f = x / 5 and the pre-registered table", ok)
        keep = dict(rep.PINNED)
        rep.PINNED["tools/m8b_cost.py"] = "0" * 64
        code, stops, out = run(rep, write(tmp, "v1", base(pilot)))
        rep.PINNED = keep
        check("V1 self-check: a pinned file that differs gives exit 2, names the file, reads no data",
              code == 2 and "tools/m8b_cost.py" in out and "C1" not in out and "report" not in out)
        code, stops, _ = run(rep, write(tmp, "v2", base(pilot)))
        check("V2 with the pinned files unchanged the report runs (GO on the base folder)", code == 0)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
