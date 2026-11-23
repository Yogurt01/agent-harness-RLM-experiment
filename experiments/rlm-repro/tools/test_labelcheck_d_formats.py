"""Tests of tools/labelcheck_d_formats.py on synthetic labels and replies (no dataset text). Run:
env -u VIRTUAL_ENV .venv/bin/python -I -B tools/test_labelcheck_d_formats.py (from experiments/rlm-repro/)."""
import importlib.machinery, importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(mod)
    return mod


df = load("labelcheck_d_formats", os.path.join(HERE, "labelcheck_d_formats.py"))
sa = load("strategy_analysis", os.path.join(HERE, "strategy_analysis.py"))
LABELS = sorted(["alpha", "bravo charlie", "delta", "foxtrot hotel india", "mercy", "sierra tango"])
LONG = ("the item could be read as alpha because of its wording but it could also be delta if one looks at what is "
        "being asked in the end")
results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")


def cls(reply, fr="stop"):
    return df.classify(reply, fr, LABELS, sa)


# T1 groups in their fixed order
check("T1a empty", cls("") == (0, 0) and cls("  \n") == (0, 0))
check("T1b length before label checks", cls("alpha delta", "length") == (1, 0))
check("T1c several labels, short", cls("alpha or delta") == (2, 0))
check("T1d several labels, with explanation", len(LONG.split()) > df.SHORT_WORDS and cls(LONG) == (3, 0))
check("T1e several variants", cls("alphas and deltas") == (5, 0))
check("T1f refusal", cls("I cannot tell from this text") == (6, 0))
check("T1g question", cls("which one do you mean?") == (6, 0))
check("T1h other", cls("zzz qqq") == (7, 0))
# T2 variant kinds
check("T2a joined word (V1)", sa.parse_label("label_alpha", LABELS) is None and cls("label_alpha") == (4, 1))
check("T2b plural (V2)", cls("alphas") == (4, 2) and cls("mercies") == (4, 2) and cls("foxtrotes") == (4, 2))
check("T2c short form (V3)", cls("alp") == (4, 3) and cls("SIER") == (4, 3))
check("T2d derived form (V4)", cls("deltaic") == (4, 4))
check("T2e no match", df.token_kind("foxes", "foxtrot") == 0 and df.token_kind("al", "alpha") == 0
      and df.token_kind("bravura", "bravo") == 0)
check("T2f lowest kind wins", df.variant_match("alphas alp", LABELS) == {"alpha": 2})
# T3 relaxed parser
check("T3a parsable kept", df.relaxed_parse("Delta.", "stop", LABELS, sa) == "delta")
check("T3b F5 rescued", df.relaxed_parse("alphas", "stop", LABELS, sa) == "alpha")
check("T3c F3 / F6 / F7 / length not rescued",
      all(df.relaxed_parse(r, fr, LABELS, sa) is None for r, fr in
          [("alpha or delta", "stop"), ("alphas deltas", "stop"), ("sorry", "stop"), ("alphas", "length")]))
# T4 counting, self-checks and output
rows = [{"key": f"D|u{i}|1", "arm": "D", "error": None, "served": "m", "finish_reason": "stop", "reply": r}
        for i, r in enumerate(["alpha", "**delta** not alpha", "", "alphas", "alpha or delta", "sorry", "zzz"])]
exp = {"rows": 7, "parsable": 2, "served": "m"}
c = df.count(rows, LABELS, sa, exp)
check("T4a counts", c["parsable"] == 2 and c["unparsable"] == 5 and c["relaxed"] == 3
      and [c["groups"][i] for i in range(8)] == [1, 0, 1, 0, 1, 0, 1, 1] and c["kinds"][2] == 1)
text = df.report(c)
check("T4b report has counts and no label name",
      "F5 one label as a variant: 1 (20.0% of unparsable)" in text and "parsable 3 of 7 (42.9%)" in text
      and not any(l in text.lower() for l in ["alpha", "bravo", "delta", "foxtrot", "mercy", "sierra"]))


def fails(f):
    try:
        f()
    except df.Fail:
        return True
    return False


check("T4c parsable count differs from the record", fails(lambda: df.count(rows, LABELS, sa, dict(exp, parsable=3))))
check("T4d wrong served model or error row", fails(lambda: df.count(rows, LABELS, sa, dict(exp, served="x")))
      and fails(lambda: df.count(rows[:-1] + [dict(rows[-1], error="e")], LABELS, sa, exp)))
check("T4e duplicate key", fails(lambda: df.count(rows[:-1] + [dict(rows[-1], key=rows[0]["key"])], LABELS, sa, exp)))
check("T4f first words must be distinct", fails(lambda: df.first_words(["alpha", "alpine"])))

bad = [n for n, ok in results if not ok]
print(f"{len(results) - len(bad)} of {len(results)} PASS")
sys.exit(1 if bad else 0)
