"""Inputs of "checker strength and confidence" (2026-11-23; family "checker strength and confidence"). Reuses the label-check pilot's units (tools/labelcheck_prepare.py, pinned and unchanged): the 747 S1
context questions, each with its designated prompt (re-sent verbatim) and original parsed label.

Builds, from local files only (no network, no GPU):
  - K requests (Qwen3-4B-Instruct-2507, scoring only): one per unit; the kernel scores each of the 6 labels as the whole
    assistant reply to the designated prompt (see kernel_labelcheck/csc_src.py, "K scoring");
  - KP requests (K-prefix, descriptive): one per unit whose original label is parsable and whose cut is found (rule
    below); the kernel scores each label as the continuation of the designated sample's own reply, cut just before the
    place where tools/strategy_analysis.parse_label finds the chosen label;
  - F requests (the strong checker): the designated prompt, seeds 1001-1005, the sampling of the pilot's check D
    (temperature 0.7, top_p 0.8, top_k 20, max_tokens 1,024, no chat_template_kwargs);
  - the probe list of F: the first PROBE_N F requests in kernel order (rep 1, units in id order).
K-prefix cut (fixed): the designated sample's reply r (the first single-question sub-call of the unit in run order, as
in tools/labelcheck_prepare.first_samples; its prompt and parsed label are checked equal to the unit's). On the
lower-cased reply, the step of parse_label that chose the label gives the position:
  step 1 (exactly one label found): the first whole-word match of the label or of its first word;
  step 2 (exactly one label in bold): the first such match inside the first **bold** span that holds the label;
  step 3 (exactly one label after "category / answer / label / classification" + "is", ":", "=" or "-"): the label
          word of the first such match.
prefix = r[:position] with its trailing white space removed; ws = that white space (scored with the label); cap = the
reply's character at the position is upper case (then every label is scored with its first letter upper case). No cut
(the unit gets no KP request) when the original is unparsable, the reply's lower-cased length differs from its length,
or the position cannot be found.
Outputs:
  --spec  <file>   the kernel's request list WITH DATASET TEXT (prompts, label names). Never commit; git-ignored path
                   kernel_labelcheck/csc_spec.json or a scratch folder. Deterministic bytes (sorted keys).
  --units <file>   committable: unit ids, designated-prompt sha256 prefixes (checked equal to the pilot's record),
                   request counts and the spec's sha256. No text, no label names, no gold, no parsed labels.
Prints counts and sha256 only.

Usage (from experiments/rlm-repro/):
  .venv/bin/python -I -B tools/csc_prepare.py --shards '<scratch>/shards19/data/*.parquet' \
      --spec kernel_labelcheck/csc_spec.json --units tools/csc_units.json
Exit codes: 0 done; 2 self-check failed or input error (nothing written).
"""
import argparse, hashlib, importlib.machinery, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PINNED = {"labelcheck_prepare.py": "773d5035544a14cdd968b49d7b3ad6163a5bc71be193007519029bf339cc7563",
          "labelcheck_units.json": "c6c5f29cc6366d89130ba8863ab82021503f504a3e0885c92a59d42ca138fabb",
          "strategy_analysis.py": "aef765f4dde34702f7d1d489ae19703e44e8ea1d1c511ac0a5bc9825317f274e"}
SEEDS_F = [1001, 1002, 1003, 1004, 1005]  # as A, C, D and E of the pilot
SAMPLING_F = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "max_tokens": 1024}  # the pilot's sampling_x (check D)
PROBE_N = 100
FORMAT = "checker strength and confidence spec 2"


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def check_pinned():
    for f, want in PINNED.items():
        if sha(open(os.path.join(HERE, f), "rb").read()) != want:
            raise Fail(f"pinned file changed: {f}")


INTRO = r"\b(?:category|answer|label|classification)\b\s*(?:is|:|=|-)\s*[\"'*`]*\s*"  # parse_label's step 3


def first_words(lab):
    return [lab] if lab.split()[0] == lab else [lab, lab.split()[0]]


def first_match(text, lab):
    """Start of the first whole-word match of the label or of its first word (labels_in's pattern), else None."""
    pos = [m.start() for w in first_words(lab) for m in [re.search(r"\b" + re.escape(w) + r"\b", text)] if m]
    return min(pos) if pos else None


def kp_cut(reply, labels, chosen, sa):
    """(prefix, ws, cap) of the K-prefix cut, or None (see the module docstring)."""
    if chosen is None or reply is None or len(reply.lower()) != len(reply):
        return None
    r = reply.lower()
    if sa.parse_label(r, labels) != chosen:
        return None
    pos = None
    if len(sa.labels_in(r, labels)) == 1:
        pos = first_match(r, chosen)
    else:
        bold = set().union(*[sa.labels_in(b, labels) for b in re.findall(r"\*\*(.+?)\*\*", r)] or [set()])
        if len(bold) == 1:
            for m in re.finditer(r"\*\*(.+?)\*\*", r):
                p = first_match(m.group(1), chosen)
                if p is not None:
                    pos = m.start(1) + p
                    break
        else:
            hits = [m.end() - len(w) for w in first_words(chosen)
                    for m in [re.search(INTRO + re.escape(w) + r"\b", r)] if m]
            pos = min(hits) if hits else None
    if pos is None:
        return None
    head = reply[:pos]
    prefix = head.rstrip()
    return prefix, head[len(prefix):], reply[pos].isupper()


def designated_replies(inp, sa, prep):
    """{unit: reply} of the designated sample (first single-question sub-call with gold per unit, run order); its prompt
    and parsed label must equal the unit's."""
    runs, tasks, rows, tables = inp["s1"]
    out = {}
    for run in runs:
        T, wk = tables[run["task"]], rows[run["task"]]["context_window_id"]
        for it in sa.cov.traj_lines(run["traj"])[1:]:
            for cb in it.get("code_blocks") or []:
                for c in (cb.get("result") or {}).get("rlm_calls") or []:
                    h = T.hits(T.prompt_text(c.get("prompt")))
                    if len(h) != 1 or T.gold.get(T.questions[h[0]]) is None:
                        continue
                    u = prep.unit_id(wk, T.questions[h[0]])
                    if u not in out:
                        out[u] = (c.get("prompt"), c.get("response") if isinstance(c.get("response"), str) else "")
    U, labels = inp["units"], inp["labels"]
    if sorted(out) != sorted(U):
        raise Fail("designated replies: units differ")
    for u, (p, r) in out.items():
        if p != U[u][3] or sa.parse_label(r.lower(), labels) != U[u][5]:
            raise Fail("designated replies: prompt or parsed label differs from the unit's")
    return {u: r for u, (p, r) in out.items()}


def requests(units, cuts=None):
    """units: {unit id: (window, question, gold, prompt, seed, original label)}; cuts: {unit: (prefix, ws, cap)}.
    Kernel order: K (units in id order), KP (units with a cut, id order), then F repetition-major (rep 1..5), units in
    id order. Each request: key, model ("4b" / "f"), arm, unit, rep, seed (F only), prompt, and for KP prefix, ws, cap."""
    ids = sorted(units)
    cuts = cuts or {}
    req = [{"model": "4b", "arm": "K", "unit": u, "rep": 0, "prompt": units[u][3]} for u in ids]
    req += [{"model": "4b", "arm": "KP", "unit": u, "rep": 0, "prompt": units[u][3], "prefix": cuts[u][0],
             "ws": cuts[u][1], "cap": cuts[u][2]} for u in ids if u in cuts]
    for j, s in enumerate(SEEDS_F, 1):
        req += [{"model": "f", "arm": "F", "unit": u, "rep": j, "seed": s, "prompt": units[u][3]} for u in ids]
    for x in req:
        x["key"] = f"{x['arm']}|{x['unit']}|{x['rep']}"
    if len({x["key"] for x in req}) != len(req):
        raise Fail("duplicate request key")
    return req


def probe_keys(req, n=PROBE_N):
    return [x["key"] for x in req if x["arm"] == "F"][:n]


def spec_bytes(req, labels):
    """labels: the lower-cased label set in sorted order; K scores are reported in this order."""
    return json.dumps({"format": FORMAT, "labels": list(labels), "sampling_f": SAMPLING_F,
                       "probe_keys": probe_keys(req), "requests": req},
                      sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def build_requests(inp, prep, sa):
    """The request list of the session (with the K-prefix cuts) and the cut counts."""
    reps = designated_replies(inp, sa, prep)
    cuts = {}
    for u in sorted(inp["units"]):
        c = kp_cut(reps[u], inp["labels"], inp["units"][u][5], sa)
        if c is not None:
            cuts[u] = c
    return requests(inp["units"], cuts), {"parsable": sum(v[5] is not None for v in inp["units"].values()),
                                         "cut": len(cuts), "cap": sum(c[2] for c in cuts.values()),
                                         "empty_prefix": sum(c[0] == "" for c in cuts.values())}


def units_record(units, req, spec_sha, pilot, cut_counts=None):
    ids = sorted(units)
    rec_units = [[u, sha(units[u][3])[:16]] for u in ids]
    if [[u[0], u[2]] for u in pilot["units"]] != rec_units:
        raise Fail("units or designated prompts differ from the pilot's record (tools/labelcheck_units.json)")
    cnt = {}
    for x in req:
        cnt[f"{x['model']} {x['arm']}"] = cnt.get(f"{x['model']} {x['arm']}", 0) + 1
    return {"note": ("checker strength and confidence inputs (2026-11-23); the label-check pilot's units; ids are "
                     "sha256(window id, question) prefixes; no text, no labels"),
            "units": rec_units, "seeds_f": SEEDS_F, "sampling_f": SAMPLING_F, "probe_n": PROBE_N,
            "kp_cut_counts": cut_counts,
            "request_counts": cnt, "requests": len(req), "spec_sha256": spec_sha}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--units", required=True)
    a = ap.parse_args(argv)
    try:
        if os.path.exists(a.spec):
            raise Fail("--spec exists (refusing to overwrite)")
        check_pinned()
        prep = load("labelcheck_prepare", os.path.join(HERE, "labelcheck_prepare.py"))
        sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
        try:
            inp = prep.build(a.shards)
        except prep.Fail as e:
            raise Fail(str(e))
        req, cc = build_requests(inp, prep, sa)
        b = spec_bytes(req, inp["labels"])
        rec = units_record(inp["units"], req, sha(b), json.load(open(os.path.join(HERE, "labelcheck_units.json"))),
                           cc)
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    with open(a.spec, "wb") as f:
        f.write(b)
    with open(a.units, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"K-prefix cuts: {json.dumps(cc, sort_keys=True)}")
    print(f"units {len(rec['units'])} (equal to the pilot's record); labels {len(inp['labels'])}; requests "
          f"{rec['requests']}: {json.dumps(rec['request_counts'], sort_keys=True)}; probe {PROBE_N}")
    print(f"spec sha256 {rec['spec_sha256']} ({len(b)} bytes); units file {a.units} sha256 "
          f"{sha(open(a.units, 'rb').read())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
