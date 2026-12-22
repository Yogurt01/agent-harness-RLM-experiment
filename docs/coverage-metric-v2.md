# Coverage measure v2: definition and pass rule (2026-12-23)

**Status: DEFINITION AND PASS RULE, committed before the measure is run on any stored run** (the mentor asked for the coverage measure to be fixed before any method is proposed; decision-log 2026-12-23). Tool: `experiments/rlm-repro/tools/coverage_v2.py`; its sha256 at this commit is recorded in `experiments/rlm-repro/LOG.md` (2026-12-23). Offline, stored runs only. Labels: [Src], [Syn], [Hyp], [OQ], [Unv].

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout). Never present them as evidence for or against recursion.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed (`docs/reading-list.md`).

## Why a new measure [Src]
The earlier measures do not count reading in a uniform way.
- **Gate coverage** (coverage gate, `cqd1_analysis.find_runs`) counts only verbatim runs of at least 200 characters. B1' sends 11,331 of its 13,988 S1 sub-calls as context pieces without such a run, and 34 B1' runs have S1 line coverage at least 0.20 above gate coverage ([cf-failure-analysis.md](../results/cf-failure-analysis.md), Conclusion, item 4).
- **S1 line coverage** depends on OOLONG's line format.
- **F4** ([structured-output-design.md](structured-output-design.md) §5) does not place repeated lines. Its seen share was lowered after its check had been seen.

## Definition
- **Normalisation T(s):**
  - light un-escape of printed Python strings: `\\` → `\`, then `\n` and `\t` → space, `\'` → `'`, `\"` → `"`;
  - lower case;
  - every run of white space → one space.
- **Units.** The context's non-empty lines after T ("line mode") if there are at least 20 of them and none holds more than 5% of the non-space characters. Otherwise ("block mode"), consecutive blocks of 200 characters of T(context). C = the units joined by one space; each unit has a span in C.
- **What counts as reading.** The texts that entered a prompt, at a check in turn t:
  - the prompts of the completed sub-calls of turns ≤ t;
  - the shown REPL output (stdout and stderr, cut at 20,000 characters, as the root sees it) of turns < t.

  At the end of a run, t is the last turn. The root's own code and reasoning do not count.
- **Alignment (repeated lines).** For each text E = T(text), every 24-character substring of E that occurs in C is placed at one position of C, and its 24 characters are marked. The position is:
  - the one that continues the previous placed substring of E, if there is one;
  - else the only position;
  - else the first position not yet used by E.

  So a text that holds a repeated part k times marks k copies. A repeated part read again in another text marks the copies it can be anchored to by unique neighbours, and otherwise the same copies as before (no double count).
- **Read unit:** at least 50% of its non-space characters are marked by any text.
- **Coverage v2** = read units / units.
- **Scanned (reported separately, never counted as read):** a code block of turns ≤ t searches the whole unsliced context (`cqd1_analysis.whole_scan`: `re.<f>(…, context)`, `context.find / .count / .split / .splitlines`, `… in context`).

The definition uses no label name, question type or benchmark field. Line or block mode is chosen from the context's own line lengths.

## Pass rule (fixed before the run)
- **R1 — synthetic traces.** 13 cases are built by `synthetic()` in the tool, seed 20261223, from a fixed word list (no dataset text). Each case has a known coverage by construction, and every case must be within **0.02** of it, with the scanned flag as built.
  - **Kinds:**
    - short reads, one line per print;
    - one large block print;
    - one sub-call per line;
    - batched sub-calls (10 lines per prompt);
    - code-only scan with no content printed (known 0, scanned);
    - the same block printed twice;
    - repeated lines read in one text;
    - a repeated copy re-read with unique neighbours;
    - a printed Python list (repr);
    - the 20,000-character output cut;
    - code-like short lines;
    - block mode (no line breaks);
    - identical filler lines with one unique line.
- **R2 — stored runs.** The 38 B1' S1 runs that had seen at least 90% of the S1 lines at their first answer ([cf-failure-analysis.md](../results/cf-failure-analysis.md) A6; the line measure of `tools/cf_failure.py`) must all have coverage v2 **≥ 0.85** at that answer.
- **PASS** iff R1 and R2. **If FAIL:**
  - the result is recorded as FAIL;
  - the definition may be revised **once**, as a recorded deviation;
  - the revision is then checked on a **new** synthetic set (another seed and new case parameters) and on R2.
- **Descriptive only (no rule):**
  - (iii) v2 against the earlier measures (gate coverage at 200 characters; S1 line coverage) at the end of the run, for CF, B2, B1' (S1), CF, B2, B1 (CodeQA), and SO and B1R (S1, CodeQA, S-NIAH);
  - v2 of correct and wrong runs for B1' (S1), B1R (CodeQA) and B1R (S-NIAH). Correct means: S1 fully correct (score 1.0), CodeQA the official reading, S-NIAH the value contained in the answer.

## Limits (known before the run)
- **Limit:** a unit shorter than 24 characters is marked only as part of a longer matched stretch; a short line printed alone is not counted.
- **Limit:** identical content read in two texts without unique neighbours is counted once (the copies cannot be told apart by content); the measure can undercount reading of repeated parts.
- **Limit:** text changed by the root before printing (reformatted, summarised, re-quoted beyond the light un-escape) is not counted.
- **Limit:** "scanned" detects whole-context searches in code only; partial scans of slices are not detected.
- **Limit:** only completed sub-calls are counted; failed requests are not.
