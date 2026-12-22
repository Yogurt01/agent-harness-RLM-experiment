# Coverage measure v2: validation and comparison (2026-12-23)

Definition and pass rule: [coverage-metric-v2.md](../docs/coverage-metric-v2.md) (version 2.0 registered in `10d69fe`; revision 2.1, the one revision allowed, registered in `180a389` and `00f59b7` before its run).
Tool: `experiments/rlm-repro/tools/coverage_v2.py` (sha256 `3569b872…`).
Outputs:
- `experiments/rlm-repro/outputs/coverage_v2_attempt1.json` (version 2.0, sha256 `9d0aec2b…`);
- `experiments/rlm-repro/outputs/coverage_v2.json` (version 2.1, sha256 `4da33c9b…`).

Offline; 0 GPU-h. Aggregates only.

Reliability statements:
- The depth-1 results of v2 and v3 are unreliable (batching bug; v2 also a 300 s timeout). They are not used here.
- v1 has only 5 tasks.
- v4 is depth 0 only.
- The Table 1 cell GPT-5, OOLONG, depth 1 is unexplained.
- Gap 1 is a hypothesis; novelty is not claimed.

## 1. Definition in brief [Src: docs/coverage-metric-v2.md]
- **Units:** the context is split into lines, or into 200-character blocks if it has fewer than 20 non-empty lines or one line holds more than 5% of the characters. Text is normalised (un-escaped, lower case, whitespace collapsed).
- **Read:** a unit is read when its content entered a prompt, either the root's prompt through shown output (cut at 20,000 characters) or a completed sub-call prompt.
  - Marks come from aligning 24-character substrings with a continuity rule. A repeated line counts once per position it covers, not once per copy.
  - **Version 2.0:** a unit was read when ≥ 50% of its non-space characters were marked.
  - **Version 2.1:** a unit is read when ≥ 20 of its non-space characters (all of them if it has fewer) are marked.
- **Scanned:** code that went over the context without putting it into a prompt. This is recorded separately and is not read.
- **Coverage:** read units / units, at the end of the run or at the first answer check.

## 2. Validation [obs]

| Check | Version 2.0 (registered) | Version 2.1 (revision) |
|---|---|---|
| R1 synthetic, tolerance 0.02 | first set (seed 20261223, 13 cases): 13/13, max error 0.0017 | **new set** (seed 20261224, 14 cases): **14/14, max error 0.0012**; first set: 13/13, max 0.0017 |
| R2: 38 B1' runs with line coverage ≥ 0.90 at the first answer, all ≥ 0.85 | **18/38**, minimum 0.5102 → **FAIL** | **38/38**, minimum 0.9107 → **PASS** |
| Overall | **FAIL** | **PASS** |

- **R1 case kinds:** short-line prints, a large block print, one sub-call per line, batched sub-calls, a code-only scan, the same block twice, repeated lines in one text, repeated lines with anchors, a printed Python list (repr), the 20,000-character output cut, code lines, block mode, and identical filler lines.
  - The new set adds two partial-line cases: the part of each line after its first field, sent to sub-calls (read); and 3-character fragments of every line (not read).
  - The only non-zero errors come from the output-cut case (the cut falls inside a line).
- **Why 2.0 failed:** in the 38 runs, most lines entered prompts in part. Lines by marked share: 0 → 452; < 0.25 → 5; 0.25–0.5 → 3,381; 0.5–0.75 → 6,611; ≥ 0.75 → 4,447. The 50% threshold did not count partly sent lines as read.
- **Limit:** the 2.1 threshold was chosen after the 2.0 R2 result was seen on the same 38 runs. R2 therefore does not test 2.1 independently; the new synthetic set does.
- **Procedure note:** before the full run, the new synthetic set was run once with the committed 2.1 tool (`--synthetic-only`, output in a scratch folder). The full run repeated it with the same result (deterministic).

## 3. Comparison with the earlier measures (descriptive) [obs]
End of run, readable runs only.
- "gate" = the coverage-gate measure (200-character runs; `tools/cf_failure.py`).
- "line" = the S1 line measure (question text per line).
- "char" = share of non-space characters marked (reporting only).

| Set | Runs | v2 mean / median | gate mean / median | |v2 − gate| mean | line mean | |v2 − line| mean | char mean | v2 ≥ 0.90 / gate ≥ 0.90 | Scanned runs (v2 < 0.5) |
|---|---|---|---|---|---|---|---|---|---|
| S1 B1' | 160 | 0.2941 / 0.0485 | 0.0939 / 0.0638 | 0.2155 | 0.2865 | 0.0281 | 0.2159 | 41 / 7 | 81 (61) |
| S1 B2 | 160 | 0.1169 / 0.0204 | 0.0616 / 0.0 | 0.0652 | 0.1159 | 0.0058 | 0.1050 | 15 / 6 | 97 (86) |
| S1 CF | 160 | 0.1567 / 0.0383 | 0.0794 / 0.0246 | 0.0889 | 0.1535 | 0.0089 | 0.1422 | 18 / 7 | 104 (89) |
| S1 SO | 160 | 0.2366 / 0.0459 | 0.0757 / 0.0638 | 0.1766 | 0.2329 | 0.0192 | 0.1765 | 30 / 3 | 92 (79) |
| CodeQA B1 | 76 | 0.1107 / 0.0056 | 0.1227 / 0.0048 | 0.0138 | – | – | 0.1107 | 5 / 5 | 14 (13) |
| CodeQA B2 | 76 | 0.4423 / 0.0621 | 0.4664 / 0.0891 | 0.0245 | – | – | 0.4419 | 31 / 34 | 9 (8) |
| CodeQA CF | 75 of 76 | 0.5661 / 0.9289 | 0.5919 / 1.0 | 0.0261 | – | – | 0.5659 | 39 / 42 | 9 (4) |
| CodeQA B1R (SO kernels) | 76 | 0.1107 / 0.0056 | 0.1227 / 0.0048 | 0.0138 | – | – | 0.1107 | 5 / 5 | 14 (13) |
| CodeQA SO | 75 of 76 | 0.0483 / 0.0013 | 0.0625 / 0.0022 | 0.0165 | – | – | 0.0476 | 1 / 1 | 17 (17) |
| S-NIAH B1R | 50 | 0.2041 / 0.0185 | 0.9994 / 0.999 | 0.7953 | – | – | 0.2039 | 8 / 50 | 31 (28) |
| S-NIAH SO | 50 | 0.1519 / 0.0178 | 0.9594 / 0.999 | 0.8074 | – | – | 0.1518 | 6 / 48 | 25 (24) |

- **S1:** v2 agrees with the line measure (mean absolute difference 0.006–0.028). It is well above the gate measure for B1' and SO: the gate measure needs 200-character runs, which partly sent lines do not give.
- **CodeQA:** v2 is close to the gate measure (0.014–0.026).
- **S-NIAH:** the gate measure is near 1 in almost every run (50 of 50 B1R runs ≥ 0.90), while v2 is 0.20 / 0.15 on average. The context is one repeated filler sentence plus one needle line. Any printed stretch of filler matches the gate measure's 200-character runs everywhere in the context; v2 counts each position once. **[Syn]** The earlier measure cannot be used on contexts with repeated content; v2 can.
- **Same runs twice:** CodeQA B1 (`codeqa-d1`) and CodeQA B1R (run again in the SO kernels) give identical values. The 76 paired runs (task, seed) have identical responses in 76 of 76 pairs (the same prompt and seed reproduce the run; compare the 0-of-236 same-prompt result in [so-delegation.md](so-delegation.md)).
- **Readable runs:** 1 CodeQA CF run and 1 CodeQA SO run had no readable trajectory and are left out.

## 4. v2 in correct and wrong runs (descriptive) [obs]

| Set | Correct: n, v2 mean / median, scanned | Wrong: n, v2 mean / median, scanned |
|---|---|---|
| S1 B1' (score = 1) | 61, 0.2047 / 0.0485, 30 | 99, 0.3492 / 0.0510, 51 |
| CodeQA B1R | 27, 0.1435 / 0.0014, 5 | 49, 0.0927 / 0.0063, 9 |
| S-NIAH B1R | 18, 0.1542 / 0.0260, 15 | 32, 0.2321 / 0.0163, 16 |

- **S1:** "correct" means a fully correct answer (score 1.0). Partial-credit answers count as wrong here.
- In no benchmark is coverage clearly higher in the correct runs. On S1 and S-NIAH the mean is higher in the wrong runs, and the medians are close in all three.
- **[Hyp]** Coverage alone does not separate correct from wrong runs. What the root does with what it read (aggregation, label errors, the answer step) matters at least as much, as in [cf-failure-analysis.md](cf-failure-analysis.md) and [stage-diagnosis-d1.md](stage-diagnosis-d1.md).
- **[OQ]** Whether the information a question needs (rather than all units) was read is not measured. That is the target of the MI design.

## 5. Limits
- **Fixed parameters:** units shorter than 24 characters are matched only inside longer texts. Identical content in two texts without anchors is counted once. Reformatted content (for example parsed fields printed in another form) is not counted. Partial scans by code are not separated from full scans. Only completed sub-calls count.
- **Revision bias:** 2.1 was chosen after seeing 2.0 fail R2 on the same 38 runs (deviation). With a 20-character threshold, a long line counts as read when part of it entered a prompt; the character share is reported beside the measure for this reason.
- **Scope:** coverage measures access, not use. A unit may be read and ignored.
- **Descriptive only:** sections 3 and 4 are descriptive and post hoc; no test was registered for them.
