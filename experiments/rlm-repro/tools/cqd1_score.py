"""Answer reading and scoring of "CodeQA: d1 baseline" (docs/codeqa-d1.md "Scoring"), fixed before any run.
  official(response)  LongBench-v2's extract_answer (THUDM/LongBench main 2e00731f, pred.py lines 58-68), copied: remove
                      "*", then "The correct answer is (X)", then "The correct answer is X"; else None.
  lenient(response)   secondary reading, used only where official() gives None and reported separately (never the
                      score): (1) the whole response (without "*", stripped) is one letter A-D, optionally in parentheses
                      and followed by "." or ":"; (2) else the first "answer" followed within 20 non-alphanumeric
                      characters by a letter A-D standing alone, optionally in parentheses; (3) else exactly one distinct
                      "(X)" with X in A-D; else None.
  score(pred, gold)   1 if pred == gold else 0 (None = wrong), as LongBench's judge; compensated(pred, gold) = 0.25 for
                      None (LongBench's result.py option), reported as a secondary number.
"""
import re

LETTER = "ABCD"


def official(response):
    response = (response or "").replace("*", "")
    match = re.search(r"The correct answer is \(([A-D])\)", response)
    if match:
        return match.group(1)
    match = re.search(r"The correct answer is ([A-D])", response)
    if match:
        return match.group(1)
    return None


def lenient(response):
    r = (response or "").replace("*", "").strip()
    m = re.fullmatch(r"\(?([A-D])\)?[.:]?", r)
    if m:
        return m.group(1)
    m = re.search(r"\b[Aa]nswer\b[^A-Za-z0-9]{0,20}\(?([A-D])\)?(?![A-Za-z0-9])", r)
    if m:
        return m.group(1)
    found = set(re.findall(r"\(([A-D])\)", r))
    if len(found) == 1:
        return found.pop()
    return None


def read(response):
    """(letter or None, form): form "official", "lenient" or "none"."""
    p = official(response)
    if p is not None:
        return p, "official"
    p = lenient(response)
    return (p, "lenient") if p is not None else (None, "none")


def score(pred, gold):
    return 1.0 if pred is not None and pred == gold else 0.0


def compensated(pred, gold):
    return 0.25 if pred is None else score(pred, gold)
