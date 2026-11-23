# Margin-targeted gold checks (offline, 0 GPU-h, 2026-11-23)

**Status: GO for M1 (family "margin-targeted gold checks").** The registered rule is: "**GO** if, at M1's budget end point (≤ 3,066 checks), M1's fixed − broken **≥ 14 runs**. **STOP** otherwise." The script printed "M1: DECISION GO (primary rule; net 17 >= 14 with 2944 <= 3066 checks)". The registered meaning of GO is: "a margin-targeted check is worth a design with a real (non-gold) checker. It is not evidence that such a checker would work." M2, M3, R and O are descriptive and decide nothing. The checker is gold and the answer level is the errors-only upper bound, so this is not a run score. [Src] `experiments/rlm-repro/outputs/margin_gold_analysis.txt`, lines 4 and 8; [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Margin-targeted gold checks", "Decision rule"

**Read with the section "Reading" below:** the 26 runs that M1 checked differ from gold at the same rate as all 50 runs (65% against 64%). The observed margin did not put the differing runs first. The GO comes from the number of whole runs that fit in the budget, not from the targeting. [Syn]

**Reliability statements (from CLAUDE.md):**
- Depth-1 results of v2 and v3 are **unreliable** (batching bug; v2 also a 300 s timeout); none of them is used here.
- v1 has only 5 tasks. v4 is depth 0 only; its 2,000- and 5,000-character limits were "untested" because they almost never cut output.
- The Table 1 cell GPT-5, OOLONG, depth 1 (56.5 in v1/v2, 56.0 in v3) is unexplained.
- Gap 1 is a hypothesis. Novelty is not claimed. Citation search (2026-10-26): no pre-emption found in the sources searched; one PARTIAL entry (SRLM, the paper that motivated Gap 1) and two entries unresolved at the time, both read in full on 2026-11-05 and classified RELATED ([docs/reading-list.md](../docs/reading-list.md)).

Labels: [Src] source with locator, [Syn], [Hyp], [OQ], [Unv]. No dataset text, gold answers, labels or label names, model responses or prompts from the dataset appear here. Paths in backticks are relative to `experiments/rlm-repro/` unless stated otherwise.

## Design [Src]
- **Pre-registration:** [docs/gap1-go-stop-rules.md](../docs/gap1-go-stop-rules.md), "Margin-targeted gold checks". Proposed in `08d94d8`, approved in `ada5d80` (offline, no GPU). The motivation is post hoc: the rules were written after the G results of the [label-check pilot](label-check-pilot.md).
- **Units:** the 50 S1 depth-1 runs of the label-check pilot's answer level, with the errors-only answer of `822da80`. They hold 9,251 single-question labels; 32 runs differ from gold (argmax 2 of 2, argmin 3 of 3, compare_two 12 of 29, count_one 15 of 16).
- **Checker:** gold. A checked label takes its gold label.
- **Observed margin k:** `k_min` applied to the run's own parsed labels on the in-scope lines it asked about. For count_one it is always 1.
- **M1 (primary):** runs ordered by k, then by fewer labels, then by sha256. Every label of a run is checked. The order stops at the first run that does not fit 3,066 checks. M1 never breaks a run.
- **Descriptive only:**
  - **M2:** the same order, checking only the labels parsed as a candidate.
  - **M3:** M1 with every count_one run last (sensitivity analysis).
  - **R:** random (run, question) pairs by sha256, at each rule's checks and on a grid.
  - **O:** a gold-chosen reference that checks only the relevant wrong labels of the 32 differing runs.

## Run [Src]
- **Command:** the registered command, run once at 2026-11-23 20:00:59 +07; exit 0; stderr empty. Files: `outputs/margin_gold_analysis.txt`, with `.stdout` (identical), `.stderr`, `.exit` and `.when`.
- **Checked before the run:**
  - the script's sha256 equals the registered `5d8cfd4e…`;
  - the 19 OOLONG shards in the scratch folder match `tools/oolong_inventory.json` (size and sha256).
- **Self-checks (passed):**
  - the four pinned tools are unchanged;
  - the rebuilt spec sha256 equals the registered one;
  - the recorded errors-only counts are reproduced;
  - the pilot's G results are reproduced (G-all 9,251 / 32 / 0; G-named 3,066 / 7 / 1; G-random 3,066 / 6 / 0);
  - the output scan found no label name and no question.
- **Cost:** 0 GPU-h.

## Primary rule M1 [Src]
| | Runs checked | Checks | Fixed | Broken | Net | Decision |
|---|---|---|---|---|---|---|
| M1 at the budget end point | 26 | 2,944 | 17 | 0 | 17 | **GO** (net 17 ≥ 14; 2,944 ≤ 3,066) |
| R at the same checks (descriptive) | – | 2,944 | 5 | 1 | 4 | – |

The next run in the order would bring the total to 3,318 checks, more than the budget, so the order stops at 2,944. Net 14 is first reached at 1,822 checks.

## Descriptive: M2, M3, R and O at the budget and by task kind [Src]
| Rule | Runs checked | Checks | Fixed | Broken | Net | Checks to net ≥ 14 (full order) | R at the same checks (fixed / broken) |
|---|---|---|---|---|---|---|---|
| M1 (primary) | 26 | 2,944 | 17 | 0 | 17 | 1,822 | 5 / 1 |
| M2 | 50 | 3,066 | 7 | 1 | 6 | not reached (the full order is 3,066 checks) | 5 / 1 |
| M3 | 30 | 2,764 | 17 | 0 | 17 | 1,191 | 5 / 1 |
| O (uses gold) | 32 differing runs | 989 for all 32 | 32 | 0 | 32 | 48 (for 14 runs fixed) | – |

**By task kind at the budget** (runs checked / checks / fixed / broken):

| Rule | argmax | argmin | compare_two | count_one |
|---|---|---|---|---|
| M1 | 1 / 13 / 1 / 0 | 0 / 0 / 0 / 0 | 15 / 182 / 6 / 0 | 10 / 2,749 / 10 / 0 |
| M2 | 2 / 24 / 2 / 0 | 3 / 919 / 3 / 0 | 29 / 1,296 / 1 / 1 | 16 / 827 / 1 / 0 |
| M3 | 2 / 26 / 2 / 0 | 3 / 922 / 3 / 0 | 25 / 1,816 / 12 / 0 | 0 / 0 / 0 / 0 |
| O, checks over all 32 differing runs | 7 | 219 | 214 | 549 |

**R on a grid** (checks: fixed / broken): 500: 2 / 0; 1,000: 2 / 0; 1,500: 3 / 0; 2,000 to 4,000: 5 / 1; 5,000: 9 / 1; 6,000: 12 / 1; 7,000: 14 / 1; 8,000: 18 / 1; 9,000: 25 / 0.

## Cross-check [Src]
An independent scratch script recomputed the main figures and agreed on every one. It built the runs, the scope rules and the errors-only answer itself, and it was written from the registered text, not from `tools/margin_gold_analysis.py`. Like the pilot's cross-check, it shares only `parse_label` with the registered tools.

| Item | Registered output | Cross-check |
|---|---|---|
| Runs, labels, differing runs | 50, 9,251, 32 | 50, 9,251, 32 |
| M1 run order | – | same order (sha256 of the joined run keys equals the order of the registered functions); M1 curve identical point by point |
| M1 at the budget end point | 26 runs, 2,944 checks, 17 fixed, 0 broken, GO | same |
| M1 by kind (runs / checks / fixed) | argmax 1 / 13 / 1; argmin 0; compare_two 15 / 182 / 6; count_one 10 / 2,749 / 10 | same |
| M1 checks to net 14 | 1,822 | 1,822 |
| R at 2,944 checks; at 3,066 | 5 / 1; 5 / 1 | 5 / 1; 5 / 1 |
| O checks for 14 runs; for all 32 | 48; 989 | 48; 989 |

## Reading [Syn]
- **The margin did not concentrate the differing runs.**
  - A whole-run gold check fixes every differing run it reaches and breaks none. So M1's fixed count is the number of differing runs among those checked: 17 of 26 (65%).
  - That is the same share as among all 50 runs: 32 (64%).
  - By kind: compare_two 6 of 15 checked (40%) against 12 of 29 overall (41%); count_one 10 of 10 against 15 of 16.
- **Why M1 reached GO:**
  - The tie-break by fewer labels puts small runs first, so 26 whole runs fit in 2,944 checks.
  - With 64% of runs differing, that is enough for 17 fixes.
- **The comparison with R does not isolate the margin.**
  - R spreads the same checks over single labels of all runs, and a partial check rarely fixes a run.
  - So M1 against R mixes two effects: checking whole runs, and the margin order.
  - Whether a random order of whole runs, with the same budget, would also reach 14 was not registered and was not computed [OQ]. From the share of differing runs alone, a similar count is plausible [Hyp].
- **M3 reaches the same net (17), but without count_one.**
  - It checks 30 of the 34 runs of the other kinds and fixes all 17 of their differing runs.
  - Again this is the budget covering nearly all of them, not a selection.
- **M2 checks exactly the labels of G-named** (the same 3,066 labels in all 50 runs). It therefore reproduces G-named (7 fixed, 1 broken).
- **The gold-chosen reference shows how far the targeting falls short.**
  - O needs 48 checks for 14 runs, against 1,822 for M1 on its full order.
  - Most of M1's checks go to labels that are already right.

## Limits
- **Upper bound:** the checker is perfect and the errors-only answer assumes that the root aggregates exactly. No real checker in the pilot came close (A, C, D and E all STOP).
- **Not independent units:** 50 runs from 36 tasks over 2 context windows. The share of differing runs (64%; count_one 15 of 16) is a property of this sample and drives the result.
- **Post hoc motivation:** the rules were written after the pilot's G results were seen.
- **One primary rule:** only M1 decides, so the decision does not depend on choosing among rules. The descriptive rules are reported in full.
- **Few runs per kind:** compare_two holds 29 of 50 runs; argmax and argmin hold 5 together.
- **Partial observed counts:** k uses only the lines a run asked about.
- **No statistical test:** the outcome is a count against a threshold.
- **The randomisation is a single draw:** R uses one sha256 order.
- **A whole-run check is expensive:** a real checker would need about 2,944 label checks to reach 17 fixes in this sample, about 173 per fixed run.

## Verbatim output [Src]
`experiments/rlm-repro/outputs/margin_gold_analysis.txt` (aggregates only; run keys and labels are not printed):
```
Margin-targeted gold checks (family "margin-targeted gold checks"): offline, gold checker, the 50 S1 depth-1 runs of the label-check pilot's answer level; errors-only upper bound, not a run score.
Runs 50; single-question labels 9251; runs whose errors-only answer differs from gold 32; budget 3066 checks; GO needs net fixed runs >= 14 at the budget end point

M1: at the budget: runs checked 26, checks 2944, fixed 17, broken 0, net 17; checks to reach net 14 on the full order: 1822; random at 2944 checks: fixed 5, broken 1, net 4
M1: by kind at the budget: argmax runs 1, checks 13, fixed 1, broken 0; argmin runs 0, checks 0, fixed 0, broken 0; compare_two runs 15, checks 182, fixed 6, broken 0; count_one runs 10, checks 2749, fixed 10, broken 0
M1: curve (checks:fixed/broken after each run): 4:0/0 13:0/0 26:1/0 39:1/0 52:2/0 65:3/0 78:3/0 91:4/0 104:5/0 117:5/0 130:5/0 143:5/0 156:6/0 169:7/0 182:7/0 195:7/0 208:8/0 232:9/0 330:10/0 703:11/0 1076:12/0 1449:13/0 1822:14/0 2196:15/0 2570:16/0 2944:17/0 3318:17/0 3692:18/0 4066:19/0 4440:20/0 4814:21/0 5188:22/0 5198:22/0 5211:23/0 5224:23/0 5597:24/0 5610:25/0 5623:26/0 5636:27/0 5811:28/0 6184:29/0 6558:30/0 6636:30/0 7010:31/0 7383:32/0 7757:32/0 8130:32/0 8503:32/0 8877:32/0 9251:32/0
M1 against R at the same checks (descriptive): M1 fixed 17, broken 0, net 17; R fixed 5, broken 1, net 4 (2944 checks each)
M1: DECISION GO (primary rule; net 17 >= 14 with 2944 <= 3066 checks)
M2: at the budget: runs checked 50, checks 3066, fixed 7, broken 1, net 6; checks to reach net 14 on the full order: not reached; random at 3066 checks: fixed 5, broken 1, net 4
M2: by kind at the budget: argmax runs 2, checks 24, fixed 2, broken 0; argmin runs 3, checks 919, fixed 3, broken 0; compare_two runs 29, checks 1296, fixed 1, broken 1; count_one runs 16, checks 827, fixed 1, broken 0
M2: curve (checks:fixed/broken after each run): 0:0/0 0:0/0 1:0/0 2:0/0 4:0/0 6:0/0 8:0/0 11:0/0 14:0/0 17:0/0 20:0/0 24:0/0 28:0/0 32:0/0 37:0/0 42:0/0 48:0/0 60:1/0 76:1/0 108:1/0 142:1/0 177:1/0 213:1/0 252:1/0 301:1/0 362:1/0 424:1/0 507:2/0 595:2/0 687:2/0 781:2/0 887:2/0 890:2/0 896:2/0 908:3/0 1281:4/0 1287:4/0 1293:5/0 1302:5/0 1336:5/0 1510:6/0 1882:7/0 1922:7/0 2015:7/0 2038:7/0 2147:7/1 2319:7/1 2573:7/1 2692:7/1 3066:7/1
M2: descriptive, no decision (net 6 with 3066 <= 3066 checks)
M3: at the budget: runs checked 30, checks 2764, fixed 17, broken 0, net 17; checks to reach net 14 on the full order: 1191; random at 2764 checks: fixed 5, broken 1, net 4
M3: by kind at the budget: argmax runs 2, checks 26, fixed 2, broken 0; argmin runs 3, checks 922, fixed 3, broken 0; compare_two runs 25, checks 1816, fixed 12, broken 0; count_one runs 0, checks 0, fixed 0, broken 0
M3: curve (checks:fixed/broken after each run): 4:0/0 13:0/0 26:0/0 39:1/0 52:2/0 65:2/0 78:3/0 91:4/0 104:4/0 117:4/0 130:4/0 143:5/0 156:6/0 169:6/0 182:6/0 195:7/0 205:7/0 218:8/0 231:8/0 604:9/0 617:10/0 630:11/0 643:12/0 818:13/0 1191:14/0 1565:15/0 1643:15/0 2017:16/0 2390:17/0 2764:17/0 3137:17/0 3510:17/0 3884:17/0 4258:17/0 4271:18/0 4295:19/0 4393:20/0 4766:21/0 5139:22/0 5512:23/0 5885:24/0 6259:25/0 6633:26/0 7007:27/0 7381:27/0 7755:28/0 8129:29/0 8503:30/0 8877:31/0 9251:32/0
M3: descriptive, no decision (net 17 with 2764 <= 3066 checks)

O (gold-chosen reference, descriptive): differing runs 32; checks to fix all 989; checks to fix 14 runs: 48; checks by kind (all differing runs): argmax 7; argmin 219; compare_two 214; count_one 549
O: curve (checks:fixed): 1:1 2:2 4:3 6:4 9:5 12:6 15:7 18:8 22:9 26:10 30:11 35:12 40:13 48:14 58:15 71:16 95:17 122:18 150:19 184:20 223:21 264:22 310:23 367:24 427:25 495:26 566:27 643:28 721:29 806:30 894:31 989:32
R (random, descriptive) on a grid: 500:2/0 1000:2/0 1500:3/0 2000:5/1 2500:5/1 3000:5/1 3066:5/1 4000:5/1 5000:9/1 6000:12/1 7000:14/1 8000:18/1 9000:25/0

Limits: errors-only upper bound (assumes the root aggregates exactly); 50 runs from 36 tasks over 2 context windows; the rules were written after the pilot's G results were seen (post hoc motivation); only M1 decides (one primary rule, fixed before the run, so no choice among rules can make GO easier); M2, M3, R and O are descriptive; no statistical test.
```

## Data rules
The script reads the S1 trajectories and the shards locally, as `tools/label_check_analysis.py` does. It reads no pilot reply. Its output holds aggregates only and was scanned for label names and questions. No dataset text, gold label, label name, question or model response is committed.
