"""Label-check pilot, post hoc (exploratory): formats of D's unparsable replies (planned 2026-11-23, LOG.md "Label-check
pilot: plan of the D reply format check"; family "label-check pilot", the registered decision is unchanged: D stays
STOP).

Reads the session-3 replies (check D, Mistral-7B-Instruct-v0.3) and the label set of the shard. Prints COUNTS ONLY: no
reply text, label names, prompts or questions (the output is scanned for label names; a hit stops the script). No
accuracy and no answer-level figure is computed.

Groups of the replies that tools/strategy_analysis.parse_label cannot parse (fixed order, the first match wins):
  F1 empty           the reply is empty after stripping white space
  F2 length          finish reason "length" (the reply hit max_tokens)
  F3 several, short  parse_label's word match finds >= 2 labels and the reply has <= SHORT_WORDS words
  F4 several, long   parse_label's word match finds >= 2 labels and the reply has > SHORT_WORDS words
  F5 variant         no label found by parse_label's word match; the variant match below finds exactly one label
  F6 variants        no label found by the word match; the variant match finds >= 2 labels
  F7 refusal or question  no label found by either match; the reply matches REFUSAL or contains "?"
  F8 other           everything else
parse_label lower-cases the reply first, so a difference in upper / lower case alone never makes a reply unparsable.

Variant match (fixed): the lower-cased reply with every character outside a-z replaced by a space, split into tokens.
A token t maps to the label whose first word is w (all 6 first words are distinct, as are their 3-letter prefixes;
checked) by the first rule that holds:
  V1 word        t == w (the word was joined to other characters, e.g. by "_" or digits, so the word match missed it)
  V2 plural      t == w + "s", w + "es", or w[:-1] + "ies" when w ends in "y"
  V3 short form  3 <= len(t) <= 4 and w starts with t
  V4 derived     t != w, len(t) >= 6 and t and w share their first k letters, k = min(len(w), max(5, len(w) - 2))
F5 is counted per kind (the lowest rule number among the reply's matching tokens).

Relaxed parser (one descriptive number): parse_label; if it gives no label and the reply falls in F5, the one label of
the variant match. Relaxed parse rate = (parsable by parse_label + F5) / listed D replies.

Self-checks (stop on failure): 3,735 D rows, unique keys, no error, served model mistral-7b-instruct-v0.3 on every
row, 2,371 parsable by parse_label (as recorded in outputs/labelcheck_analysis.txt, line 6).
Exit 0 = counts printed; 2 = input or self-check error.
"""
import argparse, glob, hashlib, importlib.machinery, importlib.util, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SHARD = "data/validation-00003-of-00009.parquet"
SHORT_WORDS = 20
REFUSAL = re.compile(r"\b(?:sorry|cannot|can't|can not|unable|not possible|impossible|need more|more context|"
                     r"more information|please provide|could you|clarify|unclear|ambiguous)\b")
EXPECT = {"rows": 3735, "parsable": 2371, "served": "mistral-7b-instruct-v0.3"}
GROUPS = ["F1 empty", "F2 length", "F3 several labels, short", "F4 several labels, with explanation",
          "F5 one label as a variant", "F6 several variants", "F7 refusal or question", "F8 other"]
KINDS = ["V1 word joined to other characters", "V2 plural", "V3 short form", "V4 derived form"]


class Fail(Exception):
    pass


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


def first_words(labels):
    fw = {lab: lab.split()[0] for lab in labels}
    if len(set(fw.values())) != len(labels) or len({w[:3] for w in fw.values()}) != len(labels):
        raise Fail("label first words or their 3-letter prefixes are not distinct")
    return fw


def token_kind(t, w):
    """Rule number (1-4) by which token t maps to first word w, else 0."""
    if t == w:
        return 1
    if t in (w + "s", w + "es") or (w.endswith("y") and t == w[:-1] + "ies"):
        return 2
    if 3 <= len(t) <= 4 and w.startswith(t):
        return 3
    k = min(len(w), max(5, len(w) - 2))
    if len(t) >= 6 and t[:k] == w[:k]:
        return 4
    return 0


def variant_match(reply, labels):
    """{label: lowest rule number} over the tokens of the reply."""
    fw = first_words(labels)
    out = {}
    for t in re.sub(r"[^a-z]", " ", reply.lower()).split():
        for lab, w in fw.items():
            k = token_kind(t, w)
            if k and (lab not in out or k < out[lab]):
                out[lab] = k
    return out


def classify(reply, finish_reason, labels, sa):
    """(group index 0-7, variant kind 1-4 or 0) of a reply that parse_label cannot parse."""
    r = (reply or "").lower()
    if not r.strip():
        return 0, 0
    if finish_reason == "length":
        return 1, 0
    exact = sa.labels_in(r, labels)
    if len(exact) >= 2:
        return (2 if len(r.split()) <= SHORT_WORDS else 3), 0
    var = variant_match(r, labels)
    if len(var) == 1:
        return 4, next(iter(var.values()))
    if len(var) >= 2:
        return 5, 0
    if REFUSAL.search(r) or "?" in r:
        return 6, 0
    return 7, 0


def relaxed_parse(reply, finish_reason, labels, sa):
    """parse_label; else the single label of the variant match when the reply falls in F5; else None."""
    r = (reply or "").lower()
    lab = sa.parse_label(r, labels)
    if lab is not None:
        return lab
    if classify(r, finish_reason, labels, sa)[0] != 4:
        return None
    return next(iter(variant_match(r, labels)))


def count(rows, labels, sa, expect=EXPECT):
    keys = [r["key"] for r in rows]
    if len(rows) != expect["rows"] or len(set(keys)) != len(keys):
        raise Fail(f"{len(rows)} rows, {len(set(keys))} unique keys")
    if any(r.get("arm") != "D" or r.get("error") is not None or r.get("served") != expect["served"] for r in rows):
        raise Fail("a row is not a D reply of the expected served model, or has an error")
    groups, kinds = Counter(), Counter()
    parsable = relaxed = 0
    for r in rows:
        reply = r.get("reply") or ""
        if sa.parse_label(reply.lower(), labels) is not None:
            parsable += 1
            relaxed += 1
            continue
        g, k = classify(reply, r.get("finish_reason"), labels, sa)
        groups[g] += 1
        kinds[k] += g == 4
        relaxed += relaxed_parse(reply, r.get("finish_reason"), labels, sa) is not None
    if parsable != expect["parsable"]:
        raise Fail(f"parsable by parse_label {parsable}, recorded {expect['parsable']}")
    if relaxed != parsable + groups[4]:
        raise Fail("relaxed parser and group F5 disagree")
    return {"rows": len(rows), "parsable": parsable, "unparsable": len(rows) - parsable, "groups": groups,
            "kinds": kinds, "relaxed": relaxed}


def report(c):
    n, u = c["rows"], c["unparsable"]
    pct = lambda a, b: f"{100 * a / b:.1f}%" if b else "n/a"
    lines = ["Label-check pilot, post hoc (exploratory): formats of D's unparsable replies (Mistral-7B-Instruct-v0.3, "
             "session 3). Counts only; the registered decision is unchanged (D: STOP, gate D failed).",
             f"D replies listed {n}; parsable by parse_label {c['parsable']} ({pct(c['parsable'], n)}); unparsable {u}",
             "Groups of the unparsable replies (fixed order, first match wins):"]
    for i, g in enumerate(GROUPS):
        lines.append(f"  {g}: {c['groups'][i]} ({pct(c['groups'][i], u)} of unparsable)")
    lines.append("  F5 by variant kind: " + "; ".join(f"{k} {c['kinds'][i + 1]}" for i, k in enumerate(KINDS)))
    lines.append(f"Relaxed parser (parse_label, else a single label by the variant match): parsable {c['relaxed']} of "
                 f"{n} ({pct(c['relaxed'], n)}); no accuracy or answer-level figure computed")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", required=True, help="glob of the 19 OOLONG shards (the one used is checked)")
    ap.add_argument("--replies", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
        runner = load("runner", os.path.join(ROOT, "kernel", "run_rlm.py"))
        inv = json.load(open(os.path.join(HERE, "oolong_inventory.json")))
        paths = {"data/" + os.path.basename(p): p for p in glob.glob(a.shards)}
        if SHARD not in paths:
            raise Fail(f"shard missing: {SHARD}")
        b = open(paths[SHARD], "rb").read()
        if len(b) != inv["shards"][SHARD]["size"] or hashlib.sha256(b).hexdigest() != inv["shards"][SHARD]["lfs_sha256"]:
            raise Fail(f"shard size or sha256 differs: {SHARD}")
        labels = sorted(l.lower() for l in runner.oracle_label_set(paths[SHARD], "trec_coarse"))
        rows = [json.loads(line) for line in open(a.replies)]
        text = report(count(rows, labels, sa))
        t = text.lower()
        if any(re.search(r"(?<![a-z0-9])" + re.escape(l) + r"(?![a-z0-9])", t) for l in labels):
            raise Fail("output scan: a label name in the output")
    except Fail as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    open(a.out, "w").write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
