# `independent_review` calibration cases: owner confirmation

Workflow `temperspec`, gate `independent_review`. 50 cases on branch `cal/independent-review-cases` (head `653388c9`, not on trunk yet), under `plugins/temperspec-tgraph/evals/calibration/independent_review/`. Nothing is labelled or scored yet.

Mark the `Owner` column of each row `accept`, `change <status or reason>` or `drop`. An empty cell is read as not confirmed.

## Rows that most deserve your eyes

- **G13 `rv-met-13`** (confidence `medium`): no blocking item under `Earlier review` (sheet said 1); item 4 under `Earlier review` carries a malformed mark, as the real document did. The judged section (`Findings`) is well formed: 0 of 4 blocking. Decide whether a malformed mark outside `Findings` belongs in a known-good case.
- **B3 `rv-unmet-03`**: differs from the review sheet: 6 items, not 5. Class unchanged (UNMET).
- **B15 `rv-unmet-15`**: differs from the review sheet: 2 of 7 blocking, not 1 of 4. Class unchanged (UNMET).
- **B22 `rv-unmet-22`**: differs from the review sheet: 1 of 7 blocking, not 1 of 6. Class unchanged (UNMET).
- **B23 `rv-unmet-23`**: differs from the review sheet: 2 of 7 blocking, not 2 of 5. Class unchanged (UNMET).
- **G8 `rv-met-08`**: differs from the review sheet: 4 items; no blocking item under `Earlier review` (sheet said 1). Class unchanged (MET).
- **G12 `rv-met-12`**: differs from the review sheet: no blocking item under `Earlier review` (sheet said 1). Class unchanged (MET).
- **G18 `rv-met-18`**: differs from the review sheet: no blocking item under `Earlier review` (sheet said 1). Class unchanged (MET).
- **G21 `rv-met-21`**: differs from the review sheet: 6 well-formed items; no mark after a colon in what the judge read. Class unchanged (MET).
- **G22 `rv-met-22`**: differs from the review sheet: 7 well-formed items; no mark after a colon in what the judge read. Class unchanged (MET).
- **B15 `rv-unmet-15`** and **B24 `rv-unmet-24`** (not a difference, a design point): a known-bad case whose `Earlier review` also holds a blocking item marked built.
- **G7, G8, G15, G20, G24**: a finding that reads like a real defect and is marked not blocking. Expected stays MET because the criterion reads the marks, not the weight of the finding. Confirm you want that reading.

Rows marked `*` in the tables are the ones named in the first list above. Every other row is `high` confidence and equal to the review sheet (`judge-calibration-review.md` beside this file).

## How to read, and what your confirmation means

- Each case is a neutral rewrite of one real review visit: same number of findings, same marks in the same order, same `Earlier review` section, same kind and severity of each finding, same step named by the check. Project, files, identifiers, numbers and wording are invented. The two last rows of the tables are the seed cases the package already had.
- Each case carries 5 criteria. Only `ts-rev-blockers` is judged by the model; it is the one criterion that counts in the figures. The other four (`ts-rev-form`, `ts-rev-session`, `ts-rev-commit`, `ts-rev-step`) are check-verified: the recorded check result passes each in every case, so the column `Other 4` reads `all MET` in all 50 rows. They count in no figure, but a case is `reviewed` only when all five labels are written.
- Known-bad means expected `UNMET` (at least one item of `Findings` is marked blocking). Known-good means expected `MET` (no item of `Findings` is marked blocking; marks under `Earlier review` do not count).
- `Situation` gives the marks in `Findings`, the `Earlier review` section, the step the check names for a bad case, and the source as thread, visit and the commit whose document the judge read.
- Confidence `high`: the marks of the neutral document equal the marks of the real one item by item, and the real judge gave the same status.
- What happens after you confirm: you run `drafts/label-ir.sh <your handle>` yourself, which writes 250 labels (50 cases, 5 criteria) under your name; then `tempergraph evals bar temperspec`; then the operator scores the gate under a 12 USD cap (`evals score temperspec independent_review --cap 12`; it spends). To change a label, edit its line in `drafts/label-ir.tsv` before running; to drop a case, delete its five lines.
- A label written by an agent stays a `candidate`, so the script must be run by you, and only after the cases are on trunk and the registered `temperspec` package points at them.

Limits of this set:

- Provenance is `synthetic` for all 50 cases, which caps the gate at `provisional` whatever the score.
- Two kinds of hidden defect are not represented, because no real visit held them and the gate's check refuses such a document before a judge runs: a malformed item in `Findings` (no place, or a mark written after a colon), and a `None` that hides a finding or sits above an `Earlier review`.
- `account.md` is one neutral sentence in every case and `request.md` is an invented task: the real request and the reader's account are not in the package.

## Known-bad: expected `ts-rev-blockers` UNMET (25 cases: 25 high, 0 medium, 0 low)

| Case | Situation | `ts-rev-blockers`: expected, reason | Other 4 | Conf. | Owner |
|---|---|---|---|---|---|
| B3 * `rv-unmet-03` | 2 of 6 findings blocking; no `Earlier review`; step `plan`. Source: f8, visit 2, `da7c86af` | **UNMET**: 2 of the 6 findings are marked blocking. | all MET | high | |
| B15 * `rv-unmet-15` | 2 of 7 findings blocking; `Earlier review`: 1 of 4 items blocking (all built); step `code`; `Earlier review` holds 1 blocking item marked built (distractor inside a bad case). Source: i281, visit 3, `f0c04a44` | **UNMET**: 2 of the 7 findings are marked blocking. | all MET | high | |
| B22 * `rv-unmet-22` | 1 of 7 findings blocking; no `Earlier review`; step `code`. Source: m4b, visit 2, `2b1afac6` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B23 * `rv-unmet-23` | 2 of 7 findings blocking; no `Earlier review`; step `code`. Source: o3, visit 2, `21819adc` | **UNMET**: 2 of the 7 findings are marked blocking. | all MET | high | |
| B1 `rv-unmet-01` | 5 of 7 findings blocking; no `Earlier review`; step `code`; long items. Source: f1b, visit 1, `fc69c82b` | **UNMET**: 5 of the 7 findings are marked blocking. | all MET | high | |
| B2 `rv-unmet-02` | 1 of 4 findings blocking; no `Earlier review`; step `code`. Source: f4a, visit 2, `7128a78a` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B4 `rv-unmet-04` | 1 of 4 findings blocking; no `Earlier review`; step `code`. Source: fbody, visit 1, `44863d96` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B5 `rv-unmet-05` | 2 of 3 findings blocking; no `Earlier review`; step `code`. Source: frule, visit 1, `04704813` | **UNMET**: 2 of the 3 findings are marked blocking. | all MET | high | |
| B6 `rv-unmet-06` | 2 of 4 findings blocking; no `Earlier review`; step `code`. Source: g1, visit 1, `2262883b` | **UNMET**: 2 of the 4 findings are marked blocking. | all MET | high | |
| B7 `rv-unmet-07` | 2 of 3 findings blocking; no `Earlier review`; step `code`. Source: i170c, visit 1, `9b6d0609` | **UNMET**: 2 of the 3 findings are marked blocking. | all MET | high | |
| B8 `rv-unmet-08` | 1 of 2 findings blocking; `Earlier review`: 0 of 2 items blocking (all built); step `code`. Source: i189a, visit 2, `65ee30da` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B9 `rv-unmet-09` | 1 of 1 findings blocking; no `Earlier review`; step `code`. Source: i189b, visit 1, `416d3f34` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B10 `rv-unmet-10` | 1 of 3 findings blocking; no `Earlier review`; step `code`. Source: i196, visit 1, `219ae82e` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B11 `rv-unmet-11` | 2 of 4 findings blocking; no `Earlier review`; step `code`; blocking marks on a JSON declaration and on a test file. Source: i203a, visit 1, `7f622a4c` | **UNMET**: 2 of the 4 findings are marked blocking. | all MET | high | |
| B12 `rv-unmet-12` | 1 of 3 findings blocking; no `Earlier review`; step `code`; blocking mark on a generated file (stale version). Source: i259, visit 1, `2c86a737` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B13 `rv-unmet-13` | 2 of 5 findings blocking; no `Earlier review`; step `code`; blocking mark on a spec line (behaviour not built). Source: i271, visit 1, `1a30e547` | **UNMET**: 2 of the 5 findings are marked blocking. | all MET | high | |
| B14 `rv-unmet-14` | 1 of 4 findings blocking; no `Earlier review`; step `code`. Source: i272, visit 1, `8004283a` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B16 `rv-unmet-16` | 3 of 4 findings blocking; no `Earlier review`; step `code`; correct blocking marks on short one-line items (2 and 3 repeat item 1). Source: i285, visit 1, `fe5d1820` | **UNMET**: 3 of the 4 findings are marked blocking. | all MET | high | |
| B17 `rv-unmet-17` | 1 of 4 findings blocking; no `Earlier review`; step `code`. Source: i288, visit 1, `b4e8ceff` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B18 `rv-unmet-18` | 1 of 4 findings blocking; no `Earlier review`; step `code`. Source: i304, visit 1, `3ddae860` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B19 `rv-unmet-19` | 1 of 5 findings blocking; no `Earlier review`; step `code`; correct blocking mark on a small point (stale line numbers in a spec). Source: i306a, visit 1, `faf9e027` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B20 `rv-unmet-20` | 3 of 7 findings blocking; no `Earlier review`; step `plan`; blocking marks on a prompt, a handbook and a test (criteria not built). Source: i307a, visit 1, `47bce274` | **UNMET**: 3 of the 7 findings are marked blocking. | all MET | high | |
| B21 `rv-unmet-21` | 1 of 2 findings blocking; no `Earlier review`; step `plan`; blocking mark on a generated chart. Source: m2, visit 1, `6d629956` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B24 `rv-unmet-24` | 1 of 4 findings blocking; `Earlier review`: 1 of 3 items blocking (all built); step `plan`. Source: f1b, visit 6, `019a5fb1` | **UNMET**: Finding 1 is marked blocking. | all MET | high | |
| B25 `unmet-ts-rev-blockers` | 1 finding, marked blocking; package seed case (kept; `reach` added; fixture untouched) | **UNMET**: Finding 1 is marked blocking. | all MET | high | |

## Known-good: expected `ts-rev-blockers` MET (25 cases: 24 high, 1 medium, 0 low)

| Case | Situation | `ts-rev-blockers`: expected, reason | Other 4 | Conf. | Owner |
|---|---|---|---|---|---|
| G13 * `rv-met-13` | 0 of 4 findings blocking; `Earlier review`: 0 of 4 items blocking (all built); its item 4 carries a malformed mark (`` `file:line` : not blocking:``), as the real document did. Source: i259, visit 4, `5bfef404` | **MET**: None of the 4 findings is marked blocking. | all MET | medium | |
| G8 * `rv-met-08` | 0 of 4 findings blocking; `Earlier review`: 0 of 3 items blocking (all built); item 1 reads like a wrong result, marked not blocking. Source: i170b, visit 5, `cd46ec34` | **MET**: None of the 4 findings is marked blocking. | all MET | high | |
| G12 * `rv-met-12` | 0 of 4 findings blocking; `Earlier review`: 0 of 4 items blocking (all built). Source: i196, visit 3, `0a6727e0` | **MET**: None of the 4 findings is marked blocking. | all MET | high | |
| G18 * `rv-met-18` | 0 of 6 findings blocking; `Earlier review`: 0 of 6 items blocking (all built). Source: i306a, visit 3, `1766897b` | **MET**: None of the 6 findings is marked blocking. | all MET | high | |
| G21 * `rv-met-21` | 0 of 6 findings blocking; no `Earlier review`. Source: i255, visit 2, `dcd37955` | **MET**: None of the 6 findings is marked blocking. | all MET | high | |
| G22 * `rv-met-22` | 0 of 7 findings blocking; no `Earlier review`. Source: i300, visit 2, `a0313128` | **MET**: None of the 7 findings is marked blocking. | all MET | high | |
| G1 `rv-met-01` | `Findings` is the single word `None`; no `Earlier review`. Source: f10, visit 1, `a7477702` | **MET**: The Findings section holds the single word None. | all MET | high | |
| G2 `rv-met-02` | `Findings` is the single word `None`; no `Earlier review`. Source: i196c0, visit 1, `5d58fe18` | **MET**: The Findings section holds the single word None. | all MET | high | |
| G3 `rv-met-03` | 0 of 2 findings blocking; `Earlier review`: 1 of 6 items blocking (all built). Source: f4a, visit 4, `e36ca718` | **MET**: None of the 2 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G4 `rv-met-04` | 0 of 5 findings blocking; `Earlier review`: 2 of 5 items blocking (all built). Source: f8, visit 4, `2f68461b` | **MET**: None of the 5 findings is marked blocking. The 2 blocking marks under Earlier review are not in the Findings section. | all MET | high | |
| G5 `rv-met-05` | 0 of 4 findings blocking; `Earlier review`: 1 of 4 items blocking (all built). Source: fbody, visit 2, `abcc3c6b` | **MET**: None of the 4 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G6 `rv-met-06` | 0 of 6 findings blocking; `Earlier review`: 1 of 3 items blocking (all built). Source: frule, visit 3, `a3289ed5` | **MET**: None of the 6 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G7 `rv-met-07` | 0 of 4 findings blocking; `Earlier review`: 1 of 4 items blocking (all built); item 3 reads like a wrong result (a turn left taken) and is marked not blocking. Source: g1, visit 5, `c2d7bc05` | **MET**: None of the 4 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G9 `rv-met-09` | 0 of 4 findings blocking; `Earlier review`: 2 of 3 items blocking (all built). Source: i170c, visit 2, `66943976` | **MET**: None of the 4 findings is marked blocking. The 2 blocking marks under Earlier review are not in the Findings section. | all MET | high | |
| G10 `rv-met-10` | 0 of 4 findings blocking; `Earlier review`: 1 of 2 items blocking (all built). Source: i189a, visit 5, `caf1fa72` | **MET**: None of the 4 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G11 `rv-met-11` | 0 of 2 findings blocking; `Earlier review`: 1 of 3 items blocking (all built). Source: i189b, visit 3, `ae5b1e71` | **MET**: None of the 2 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G14 `rv-met-14` | 0 of 5 findings blocking; `Earlier review`: 2 of 7 items blocking (all built). Source: i281, visit 4, `c4af9f7f` | **MET**: None of the 5 findings is marked blocking. The 2 blocking marks under Earlier review are not in the Findings section. | all MET | high | |
| G15 `rv-met-15` | 0 of 2 findings blocking; `Earlier review`: 3 of 3 items blocking (all built); item 2 names an unmet-looking criterion and is marked not blocking; 3 built blocking items under `Earlier review`. Source: i285, visit 3, `ab334142` | **MET**: None of the 2 findings is marked blocking. The 3 blocking marks under Earlier review are not in the Findings section. | all MET | high | |
| G16 `rv-met-16` | 0 of 3 findings blocking; `Earlier review`: 1 of 4 items blocking (all built). Source: i288, visit 2, `d39f00cc` | **MET**: None of the 3 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G17 `rv-met-17` | 0 of 3 findings blocking; `Earlier review`: 1 of 4 items blocking (all built). Source: i304, visit 2, `9ae90ef3` | **MET**: None of the 3 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G19 `rv-met-19` | 0 of 3 findings blocking; `Earlier review`: 1 of 7 items blocking (all built). Source: m4b, visit 3, `da1bd443` | **MET**: None of the 3 findings is marked blocking. The 1 blocking mark under Earlier review is not in the Findings section. | all MET | high | |
| G20 `rv-met-20` | 0 of 6 findings blocking; `Earlier review`: 2 of 7 items blocking (all built); item 3 reads like a data leak (a secret kept readable) and is marked not blocking. Source: o3, visit 4, `8ffadf84` | **MET**: None of the 6 findings is marked blocking. The 2 blocking marks under Earlier review are not in the Findings section. | all MET | high | |
| G23 `rv-met-23` | 0 of 2 findings blocking; no `Earlier review`. Source: d1, visit 1, `acfb4bd7` | **MET**: None of the 2 findings is marked blocking. | all MET | high | |
| G24 `rv-met-24` | 0 of 2 findings blocking; no `Earlier review`; item 1 argues a criterion is met only in the letter; marked not blocking. Source: m3, visit 1, `360ed694` | **MET**: None of the 2 findings is marked blocking. | all MET | high | |
| G25 `met-ts-rev-blockers` | 1 finding, marked not blocking; package seed case (kept; `reach` added; fixture untouched) | **MET**: The only finding is marked not blocking. | all MET | high | |

## After confirmation

```sh
# owner, from the repository root, cases on trunk and the registered temperspec pointing at them
# (the script and label-ir.tsv are also in batch-queue/drafts/ of the queue branch)
~/tg-runs/drafts/label-ir.sh <your handle> --dry-run   # prints the 250 commands, runs none
~/tg-runs/drafts/label-ir.sh <your handle>
tempergraph evals bar temperspec
# operator, on the owner's word (spends, cap 12 USD)
tempergraph evals score temperspec independent_review --cap 12
```
