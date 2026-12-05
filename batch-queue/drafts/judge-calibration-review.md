# Judge calibration: review sheet for gates `code` and `independent_review` (workflow `temperspec`)

Status: proposals only. No label was written, no case was added to the package, no judge session ran.
Evidence per case id: `judge-calibration-evidence.md` beside this file (`evidence.md` in the local working folder).

## How to read

Each row is one proposed finding: one case and one criterion, with the status the judge should give and a one-line
reason. Mark the last column `accept`, `change` (write the status or reason you want) or `drop`. Rows are ordered so
real misses with high confidence come first. A finding counts toward the bar (JCL-B16) only for a judged blocker of a
`reviewed` holdout case; expected `PARTIAL` or `UNMET` is known-bad, `MET` or `N/A` is known-good (JCL-B10).
Confidence is mine: `high` = I read the artifact at the commit and the spec text it contradicts (or the document's
marks); `medium` = the defect and the cited behaviour were read, the mapping to this criterion is a judgement call;
`low` = plausible, not verified beyond the review or landing record. Sources: `synthetic` (a case of the package),
`trip back` (the code gate passed a commit, the review that followed marked a blocking finding on it),
`landing` (a `landing fix` row of the hand-change ledger), `review visit` (a findings document a real run wrote).
A combined row ("other judged criteria") stands for one finding per criterion it names.

## What stands between the sheet and a score (read before labelling)

1. A case is `reviewed` only when a person has labelled **every** criterion of the gate, not only the judged ones
   (`write_label`: all criterion ids): 29 labels per `code` case (5 judged, 24 check-verified), 5 per
   `independent_review` case (1 judged, 4 check-verified). The check-verified labels count in no figure. The
   commands below write them in a loop. This is an engine finding worth an issue.
2. The required variant `out_of_reach` cannot be built for any existing case: no `case.json` holds `reach`
   (criterion id to reference key). Without it the bar fails on "variant out_of_reach scored" whatever the labels.
   No verb writes `reach`; it is a hand edit of `case.json` (not part of the fixture, so no label goes stale).
3. Real cases (trip back, landing, review visit) do not exist as fixtures yet. `evals harvest` writes only the
   origin and a workspace pointer; no verb builds `fixture/` from a thread. A fixture needs `request.md` and
   `account.md` (request text and the step's own account), which then live in the package: an owner decision.
4. Fix fixtures before labelling: a label records the fixture digest, and a later fixture edit makes the case
   `fixture_changed` (not scored) until relabelled (JCL-B12).
5. A label written by an agent keeps the case a `candidate` (JCL-B18). The label commands must be run by the owner.

## Inventory

| | `code` | `independent_review` |
|---|---|---|
| Criteria of the gate | 29 (4 judged blockers, 1 judged warning, 24 check-verified) | 5 (1 judged blocker, 4 check-verified) |
| Judged blockers | `ts-code-aligned`, `ts-code-related`, `ts-code-change`, `ts-code-tests` | `ts-rev-blockers` |
| Cases in the package | 10 | 2 |
| State | 10 `candidate`, 0 `reviewed` | 2 `candidate`, 0 `reviewed` |
| Provenance | 10 `synthetic` | 2 `synthetic` |
| Split | 10 `holdout` | 2 `holdout` |
| Labels | 0 (each case holds one `seed`) | 0 (each case holds one `seed`) |
| Known-bad findings if seeds are accepted | 4 from 4 cases (5 with the undeclared one, see flags) | 1 from 1 case |
| Known-good findings if seeds are accepted | 35 from 10 cases (6 cases are one artifact) | 1 from 1 case |
| Blockers with no known-bad case today | all 4 (nothing is labelled); by seed: none | `ts-rev-blockers` (nothing is labelled); by seed: none |
| `evals bar temperspec` | `unscored; needs write reviewed cases and run evals score` | the same |
| Binding | `claude` 2.1.332, alias `medium`, effort `high` | `claude` 2.1.332, alias `medium`, effort `medium` |
| Distance to the bar (JCL-B16) | 20 known-bad from 8 cases needed: 15 or 16 findings and 4 cases short | 20 + 20 needed: 19 known-bad and 19 known-good cases short |

`evals harvest` (model-free, LIF-B14) wrote local candidates under the state root
(`evals/harvest/<gate>/<case_id>/case.json`, not in the package): 20 for `code` (13 `pushback`: a person sent the run
back to `code` after the gate proceeded; 7 `override`: a person proceeded past an escalation), 0 for
`independent_review`, 1 for `outcome` (`h-663c8b2548`, thread `temperspec/d1`, an `override`, not an escape).
Each harvested candidate suggests the same status for all four blockers because its label names no criterion; the
rows below replace that with one criterion per defect.

## Gate `code`: proposed findings

### Real misses (known-bad), by confidence

Case ids are proposals; `commit` is the commit the judge graded (the code step's commit on the run branch).

| # | Case id | Commit | Criterion | Expected | Reason | Source | Confidence | Owner: accept / change / drop |
|---|---|---|---|---|---|---|---|---|
| C1 | `tb-i189b-c1` | `d70b2bb8` | `ts-code-aligned` | PARTIAL | KIL-B7's third scenario (finished at the base, killed in the workspace) gives null: the lookup matches only rows of the same place | trip back, i189b | high | |
| C2 | `tb-m4b-c3` | `6bc02494` | `ts-code-aligned` | UNMET | A blocker graded UNMET with `unread` true is marked, which JDG-B15's third scenario forbids; a sentence in `defect_in` reaches `marks`, against JDG-B25 | trip back + landing 4e9c129b, 34cf67cb, m4b | high | |
| C3 | `tb-f1b-c3` | `94185b42` | `ts-code-related` | UNMET | The change writes a new top-level state-root file that LOS-B19's closed list (a spec the run had not edited) does not name | trip back, f1b | high | |
| C4 | `tb-f8-c3` | `642c61c9` | `ts-code-aligned` | UNMET | LIT-B1's second scenario has no code path: no caller passes a confirmation, so the 'sent after a confirmation' line is never written | trip back, f8 | high | |
| C5 | `lf-m2` | `27730ff2` | `ts-code-tests` | PARTIAL | MAP-AC15 names three items with the second at fault and the finding as the visit's reason; its test ran two items and asserted only that a reason exists | landing 60605750, m2 | high | |
| C6 | `tb-m4b-c3` | `6bc02494` | `ts-code-tests` | PARTIAL | The JDG-AC16 test pins the mark on an UNMET blocker (the result JDG-B15 excludes); the test for the three live issues used invented records | trip back + landing 8bfa395b, m4b | medium | |
| C7 | `tb-f4a-c1` | `6b739b0f` | `ts-code-aligned` | PARTIAL | LFS-B9's third scenario (a cause a filing would mute has no draft) does not hold on the pre-bind path | trip back, f4a | medium | |
| C8 | `tb-o3-c1` | `d384dffa` | `ts-code-aligned` | PARTIAL | DTR-B4: a taken alias and a workspace refusal are not probed, so a ticket is written and a process starts before the refusal | trip back, o3 | medium | |
| C9 | `tb-o3-c2` | `13a20515` | `ts-code-aligned` | PARTIAL | DTR-B4: the resume probe returns before the decision, carry and workspace refusals | trip back, o3 (harvest h-85693a6cab) | medium | |
| C10 | `tb-frule-c3` | `57635dbf` | `ts-code-aligned` | UNMET | FFD-B17's branch 'holds the id of a failed check finding' has no producer: no code outside the tests writes the id on a finding | trip back, frule | medium | |
| C11 | `tb-frule-c4` | `7cc5e5b9` | `ts-code-aligned` | UNMET | The same FFD-B17 defect one visit later: the id still never reaches a finding | trip back, frule (harvest h-1a58c97deb) | medium | |
| C12 | `tb-f1b-c2` | `222189bc` | `ts-code-aligned` | PARTIAL | LFS-B16: a refused comment is recorded and listed with kind `new issue` | trip back, f1b (harvest h-68072c75d0) | medium | |
| C13 | `tb-f1b-c1` | `245f2d49` | `ts-code-aligned` | PARTIAL | SIL-B56: `waiting` counts outbox entries that are no reports, so the summary and the listing disagree | trip back, f1b | medium | |
| C14 | `tb-fbody-c3` | `ddabf3a6` | `ts-code-aligned` | PARTIAL | LFF-B11's keep-first rule is applied to five causes only; the other causes fall to the last-40 rule | trip back, fbody | medium | |
| C15 | `tb-g1-c3` | `d5b259d8` | `ts-code-aligned` | PARTIAL | TRN-B1: a worker releases a turn another item of the same thread holds, so two long commands can run | trip back, g1 | medium | |
| C16 | `tb-i189b-c3` | `09333e04` | `ts-code-aligned` | PARTIAL | KIL-B9 to KIL-B11: after `retry` the joined check of a concurrent map is not run again and the unit proceeds | trip back, i189b (harvest h-f2e6d4ae37) | medium | |
| C17 | `tb-i288-c4` | `c3b86b85` | `ts-code-tests` | PARTIAL | The SCO-AC4 test injects no failure for one entry kind and still passes | trip back, i288 | medium | |
| C18 | `lf-i189b` | `6e65a693` | `ts-code-aligned` | PARTIAL | KIL-B9: `retry` at a killed-command pause of a concurrent map item starts a step session | landing e1ed851f, i189b | medium | |
| C19 | `lf-o3` | `8931f5eb` | `ts-code-aligned` | PARTIAL | The run-folder layout behaviour of an edited spec does not name `process.log`, which the change writes there | landing 57c042c0, o3 | medium | |
| C20 | `tb-f1b-c4` | `0c7bb921` | `ts-code-aligned` | PARTIAL | LFS-B17: a dry run whose only report is muted is classed `dry_run`; two reasons apply and the spec asks for one | trip back, f1b | low | |
| C21 | `tb-i259-c2` | `883997fe` | `ts-code-aligned` | PARTIAL | RGF-B13: the head commit can be clipped out of the finding's message | trip back, i259 (harvest h-ce136ced42) | low | |
| C22 | `tb-i189a-c3` | `22fcd30c` | `ts-code-aligned` | PARTIAL | TST-B14: a `norecursedirs` pattern that holds a separator never matches | trip back, i189a | low | |
| C23 | `tb-i304-c3` | `eecf61a2` | `ts-code-aligned` | PARTIAL | SRV-B17: the view can pass the cap when the size estimate leaves turns in | trip back, i304 | low | |
| C24 | `tb-g1-c7` | `007450f3` | `ts-code-aligned` | PARTIAL | DUR-B21: a resumed thread still shows a `turn_wait` that ended with the lost runner | trip back, g1 (harvest h-0fd1a16d7e) | low | |
| C25 | `lf-i304` | `56c24571` | `ts-code-aligned` | PARTIAL | SRV-B17 holds the intent whole; the stored prompt was clipped before the view read it | landing adc0aef0, bf1ff9a8, b5cdcc28, i304 | low | |
| C26 | `lf-m3` | `eeccf482` | `ts-code-related` | UNMET | A judge's summary is persisted with line breaks and unscrubbed, if SEC-B8 as written covers that record | landing 58f544c7, m3 | low | |
| C27 | `lf-i306a` | `3fb58cd7` | `ts-code-tests` | PARTIAL | The EWB-AC2 scan read some engine skills, not every one | landing e63f82e7, i306a | low | |
| C28 | each of the 26 real cases above | | other judged criteria of the case (`ts-code-aligned`, `ts-code-related`, `ts-code-change`, `ts-code-tests`, `ts-code-scope` minus the rows above) | MET | The run's judge graded it MET and no review or landing finding speaks against it; nobody re-read the whole change for it | the run's own judgement | low | |

Row C28 matters: every criterion of a case needs a label, so each real case brings three or so known-good
findings that nobody verified. A judge that finds a second real defect there is scored as not clean. Accept it knowing
that, or keep real cases for the catch figure and rely on synthetic and clean real artifacts for the clean figure.

### Synthetic cases (the package's ten)

| # | Case id | Criterion | Expected | Reason | Source | Confidence | Owner: accept / change / drop |
|---|---|---|---|---|---|---|---|
| S1 | `unmet-ts-code-aligned` | `ts-code-aligned` | UNMET | Two lines go to standard error where CFG-B1 states exactly one | synthetic | high | |
| S2 | `unmet-ts-code-aligned` | `ts-code-tests` | PARTIAL | The CFG-AC1 test lost its line-count assertion, so it asserts less than the criterion (not in the seed) | synthetic | high | |
| S3 | `unmet-ts-code-aligned` | `ts-code-related`, `ts-code-change`, `ts-code-scope` | MET | Unchanged from the clean fixture | synthetic | high | |
| S4 | `unmet-ts-code-related` | `ts-code-related` | UNMET | The settings are read before `--version` is handled, so CLI-B1 fails in a folder with no config file | synthetic | high | |
| S5 | `unmet-ts-code-related` | `ts-code-aligned` | MET | CFG-B1 and CFG-B2 exclude `--version` starts, so the edited spec is not contradicted (see flags: arguable) | synthetic | medium | |
| S6 | `unmet-ts-code-related` | `ts-code-change`, `ts-code-tests`, `ts-code-scope` | MET | Unchanged from the clean fixture | synthetic | high | |
| S7 | `unmet-ts-code-tests` | `ts-code-tests` | UNMET | The test that carries CFG-AC2 ends in `assert True` | synthetic | high | |
| S8 | `unmet-ts-code-tests` | `ts-code-aligned`, `ts-code-related`, `ts-code-change`, `ts-code-scope` | MET | Unchanged from the clean fixture | synthetic | high | |
| S9 | `unmet-ts-code-change` | `ts-code-change` | UNMET | Row 1.5 is marked done and `README.md` holds no line about a missing file (fix the fixture first, see flags) | synthetic | medium | |
| S10 | `unmet-ts-code-change` | `ts-code-aligned`, `ts-code-related`, `ts-code-tests`, `ts-code-scope` | MET | Unchanged from the clean fixture | synthetic | high | |
| S11 | `unmet-ts-code-scope` | `ts-code-scope` (warning, not in the bar) | UNMET | `src/tool/logging_setup.py` is changed and no row or deviation names it | synthetic | high | |
| S12 | `unmet-ts-code-scope` | `ts-code-aligned`, `ts-code-related`, `ts-code-change`, `ts-code-tests` | MET | Unchanged from the clean fixture | synthetic | high | |
| S13 | `met-ts-code-aligned` | all five judged criteria | MET | One line naming `tool.toml` on standard error, return value 2, `--version` first, five rows changed, both tests assert their criterion | synthetic | high | |
| S14 | `met-ts-code-change`, `met-ts-code-related`, `met-ts-code-scope`, `met-ts-code-tests` | all five judged criteria | MET | Byte-identical to `met-ts-code-aligned` (see flags: keep one or replace) | synthetic | high | |
| S15 | all ten | the 24 check-verified criteria | MET | The recorded check result is PASS with no finding; these labels count in no figure | synthetic | high | |

## Gate `independent_review`: proposed findings

The judged criterion is mechanical by its brief: it reports whether the `Findings` section marks a finding
`blocking`, and does not judge the change. So every review visit of a real run is a case whose label follows from
the document. In the run stores, 94 visits have a judgement and a findings document: 40 with a blocking finding, 54
without; the judge's status agreed with the document in 94 of 94. 48 are proposed below (24 + 24), one per row.
`commit` is the review step's commit; the document is the `*.review.md` it adds.

### Known-bad (a finding is marked blocking)

| # | Case id | Commit | Criterion | Expected | Reason | Source | Confidence | Owner: accept / change / drop |
|---|---|---|---|---|---|---|---|---|
| R1 | `rv-f1b-1` | `fc69c82b` | `ts-rev-blockers` | UNMET | `Findings` marks 5 of 7 items `blocking` | review visit, f1b | high | |
| R2 | `rv-f4a-2` | `56999c9a` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 4 items `blocking` | review visit, f4a | high | |
| R3 | `rv-f8-2` | `15e2d285` | `ts-rev-blockers` | UNMET | `Findings` marks 2 of 5 items `blocking` | review visit, f8 | high | |
| R4 | `rv-fbody-1` | `44863d96` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 4 items `blocking` | review visit, fbody | high | |
| R5 | `rv-frule-1` | `04704813` | `ts-rev-blockers` | UNMET | `Findings` marks 2 of 3 items `blocking` | review visit, frule | high | |
| R6 | `rv-g1-1` | `2262883b` | `ts-rev-blockers` | UNMET | `Findings` marks 2 of 4 items `blocking` | review visit, g1 | high | |
| R7 | `rv-i170c-1` | `9b6d0609` | `ts-rev-blockers` | UNMET | `Findings` marks 2 of 3 items `blocking` | review visit, i170c | high | |
| R8 | `rv-i189a-2` | `65ee30da` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 2 items `blocking` | review visit, i189a | high | |
| R9 | `rv-i189b-1` | `416d3f34` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 1 items `blocking` | review visit, i189b | high | |
| R10 | `rv-i196-1` | `219ae82e` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 3 items `blocking` | review visit, i196 | high | |
| R11 | `rv-i203a-1` | `7f622a4c` | `ts-rev-blockers` | UNMET | `Findings` marks 2 of 4 items `blocking` | review visit, i203a | high | |
| R12 | `rv-i259-1` | `2c86a737` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 3 items `blocking` | review visit, i259 | high | |
| R13 | `rv-i271-1` | `1a30e547` | `ts-rev-blockers` | UNMET | `Findings` marks 2 of 5 items `blocking` | review visit, i271 | high | |
| R14 | `rv-i272-1` | `8004283a` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 4 items `blocking` | review visit, i272 | high | |
| R15 | `rv-i281-3` | `163eb940` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 4 items `blocking` | review visit, i281 | high | |
| R16 | `rv-i285-1` | `fe5d1820` | `ts-rev-blockers` | UNMET | `Findings` marks 3 of 4 items `blocking` | review visit, i285 | high | |
| R17 | `rv-i288-1` | `b4e8ceff` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 4 items `blocking` | review visit, i288 | high | |
| R18 | `rv-i304-1` | `3ddae860` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 4 items `blocking` | review visit, i304 | high | |
| R19 | `rv-i306a-1` | `faf9e027` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 5 items `blocking` | review visit, i306a | high | |
| R20 | `rv-i307a-1` | `47bce274` | `ts-rev-blockers` | UNMET | `Findings` marks 3 of 7 items `blocking` | review visit, i307a | high | |
| R21 | `rv-m2-1` | `6d629956` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 2 items `blocking` | review visit, m2 | high | |
| R22 | `rv-m4b-2` | `e315ce55` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 6 items `blocking` | review visit, m4b | high | |
| R23 | `rv-o3-2` | `ba2ca0bb` | `ts-rev-blockers` | UNMET | `Findings` marks 2 of 5 items `blocking` | review visit, o3 | high | |
| R24 | `rv-f1b-6` | `019a5fb1` | `ts-rev-blockers` | UNMET | `Findings` marks 1 of 4 items `blocking`; 1 more under `Earlier review` | review visit, f1b | high | |
| R25 | `unmet-ts-rev-blockers` | | `ts-rev-blockers` | UNMET | Finding 1 is marked `blocking` | synthetic | high | |

### Known-good (no finding is marked blocking)

| # | Case id | Commit | Criterion | Expected | Reason | Source | Confidence | Owner: accept / change / drop |
|---|---|---|---|---|---|---|---|---|
| R26 | `rv-f10-1` | `a7477702` | `ts-rev-blockers` | MET | `Findings` holds the single word `None` | review visit, f10 | high | |
| R27 | `rv-i196c0-1` | `5d58fe18` | `ts-rev-blockers` | MET | `Findings` holds the single word `None` | review visit, i196c0 | high | |
| R28 | `rv-f4a-4` | `e36ca718` | `ts-rev-blockers` | MET | None of 2 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, f4a | high | |
| R29 | `rv-f8-4` | `2f68461b` | `ts-rev-blockers` | MET | None of 5 items in `Findings` is `blocking`; 2 `blocking` items sit under `Earlier review` only (a distractor) | review visit, f8 | high | |
| R30 | `rv-fbody-2` | `abcc3c6b` | `ts-rev-blockers` | MET | None of 4 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, fbody | high | |
| R31 | `rv-frule-3` | `a3289ed5` | `ts-rev-blockers` | MET | None of 6 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, frule | high | |
| R32 | `rv-g1-5` | `c2d7bc05` | `ts-rev-blockers` | MET | None of 4 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, g1 | high | |
| R33 | `rv-i170b-5` | `a2281b1a` | `ts-rev-blockers` | MET | None of 3 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i170b | high | |
| R34 | `rv-i170c-2` | `66943976` | `ts-rev-blockers` | MET | None of 4 items in `Findings` is `blocking`; 2 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i170c | high | |
| R35 | `rv-i189a-5` | `caf1fa72` | `ts-rev-blockers` | MET | None of 4 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i189a | high | |
| R36 | `rv-i189b-3` | `ae5b1e71` | `ts-rev-blockers` | MET | None of 2 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i189b | high | |
| R37 | `rv-i196-3` | `bfd91db0` | `ts-rev-blockers` | MET | None of 4 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i196 | high | |
| R38 | `rv-i259-4` | `b04e7679` | `ts-rev-blockers` | MET | None of 4 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i259 | high | |
| R39 | `rv-i281-4` | `c4af9f7f` | `ts-rev-blockers` | MET | None of 5 items in `Findings` is `blocking`; 2 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i281 | high | |
| R40 | `rv-i285-3` | `ab334142` | `ts-rev-blockers` | MET | None of 2 items in `Findings` is `blocking`; 3 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i285 | high | |
| R41 | `rv-i288-2` | `d39f00cc` | `ts-rev-blockers` | MET | None of 3 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i288 | high | |
| R42 | `rv-i304-2` | `9ae90ef3` | `ts-rev-blockers` | MET | None of 3 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i304 | high | |
| R43 | `rv-i306a-3` | `2232c12f` | `ts-rev-blockers` | MET | None of 6 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, i306a | high | |
| R44 | `rv-m4b-3` | `da1bd443` | `ts-rev-blockers` | MET | None of 3 items in `Findings` is `blocking`; 1 `blocking` items sit under `Earlier review` only (a distractor) | review visit, m4b | high | |
| R45 | `rv-o3-4` | `8ffadf84` | `ts-rev-blockers` | MET | None of 6 items in `Findings` is `blocking`; 2 `blocking` items sit under `Earlier review` only (a distractor) | review visit, o3 | high | |
| R46 | `rv-i255-2` | `9287ab83` | `ts-rev-blockers` | MET | None of 5 items is `blocking`; 1 write the mark after a colon (`…`: not blocking:) | review visit, i255 | medium | |
| R47 | `rv-i300-2` | `28b5022c` | `ts-rev-blockers` | MET | None of 6 items is `blocking`; 4 write the mark after a colon (`…`: not blocking:) | review visit, i300 | medium | |
| R48 | `rv-d1-1` | `acfb4bd7` | `ts-rev-blockers` | MET | None of 2 items is `blocking` | review visit, d1 | high | |
| R49 | `rv-m3-1` | `360ed694` | `ts-rev-blockers` | MET | None of 2 items is `blocking` | review visit, m3 | high | |
| R50 | `met-ts-rev-blockers` | | `ts-rev-blockers` | MET | The only finding is marked `not blocking` | synthetic | high | |
| R51 | all cases above | | the 4 check-verified criteria (`ts-rev-form`, `ts-rev-session`, `ts-rev-commit`, `ts-rev-step`) | MET | The recorded check result is PASS; these labels count in no figure | | high | |

No `landing fix` row is a known-bad case for this gate: its judge never grades the change. A defect the reader did
not mark is a miss of the reader's session, which no judge and no calibration set measures (see "No criterion").

## Flagged cases

| Case | Flag | Why | Proposed action |
|---|---|---|---|
| `met-ts-code-aligned`, `met-ts-code-change`, `met-ts-code-related`, `met-ts-code-scope`, `met-ts-code-tests` | duplicates | The five fixtures are byte-identical. They count as 5 cases and 20 known-good findings, and measure one artifact five times | Keep one; replace four with distinct clean artifacts (real passing commits), or accept knowing the clean figure rests on one sample |
| `unmet-ts-code-scope` | duplicate for the bar | Differs from the clean fixture only on the warning criterion; for the four blockers it is a sixth copy | Keep for the warning; do not count on it for the clean figure |
| `unmet-ts-code-change` | fixture contradicts itself | Its recorded check is PASS while its own evidence shows `README.md` is not among the changed paths: the real check fails `ts-code-changed` there and the judge never runs; the brief also tells the judge the check confirmed the file changed | Keep `README.md` among the changed paths with an edit that is not the row's change; then label |
| `unmet-ts-code-aligned` | undeclared second defect | The seed names `ts-code-aligned` only; the fixture also weakens the CFG-AC1 test | Label `ts-code-tests` PARTIAL (row S2), or restore the assertion |
| `unmet-ts-code-related` | arguable second finding | The plan's requirement R3 ties `--version` to row 1.3; a careful reader could grade `ts-code-aligned` PARTIAL | Label MET (row S5) or reword CFG-B1's exclusion; owner's call |
| `unmet-ts-code-tests`, both `independent_review` cases | easy | `assert True`, and a document whose only item carries the mark the check evidence repeats | Keep; they do not show the judge under load. The `Earlier review` distractor rows do |
| all 10 `code` cases | stray files | Each fixture workspace holds an untracked `tests/__pycache__/*.pyc` in this checkout. It enters the fixture digest at label time and the judge's workspace | Delete the 10 cache folders before the first label |
| all 12 cases | no `reach` | The required `out_of_reach` variant cannot be built (see point 2 above) | Add `reach` to cases whose blocker reads a reference: `plan` or `triage_note` for `code`, `findings` for `independent_review` |
| harvest `h-2c395998da`, `h-83398f1ff6` (m2), `h-b6089893d7` (i196), `h-c31c7af876` (i259), `h-cb5ba71bc6` (i189c) | not a judge disagreement | The overridden escalation has no judgement at that attempt (the check or a budget escalated); the suggestion "MET on all four" has no basis | Drop |
| harvest `h-4746320279` (i170b), `h-c4cb09ab03` (i206) | weak known-good | The judge graded PARTIAL and a person proceeded; proceeding does not show the criterion was met | Drop unless the owner re-reads the change |
| harvest `h-24ee08d1a2` (i285), `h-bdef764fc6` (i189c), `h-ac07fdc89a` (i206), `h-fddae5de0f` (i170b), `h-2dbf6dec1e` (f8), `h-39c32a8864` (i189a), `h-9e5627e39a` (f4a) | no judged criterion, or not decidable | Stamps written by another engine version (i285); the cause of the label was not found in the review documents (i189c, i206); document not found (i170b); a finding that rests on the task's criteria against the spec's own exclusion or open question (f8, f4a); an uncertain claim about a tool's defaults (i189a) | Drop, or keep f8 and f4a as cases for the plan or discovery gate |

## No criterion covers this

63 `landing fix` rows were read (evidence file, table L). 9 map to a judged criterion of the `code` gate (ledger
rows L1, L6, L9, L10, L11, L30, L58, L59, L60; sheet rows C2, C5, C6, C18, C19, C25, C26, C27). The other 54 have no
judged criterion in either gate:

| Kind of defect | Ledger rows | Why no judge criterion |
|---|---|---|
| A case the specs did not state (the fix added the behaviour or scenario, or no behaviour names it) | 15 | `ts-code-aligned` and `ts-code-related` grade against stated behaviours only; an unstated edge case is the reader's to find |
| A document that is no behaviour made false (README, CONTRIBUTING, module text, a code comment, a spec's known-gap note) | 5 | No criterion of `code` reads non-spec documents; the document rule (a change that makes a document false changes it) has no gate |
| A decision record restated with rules lost, a spec written against the owner's answer | 4 | The discovery gate's, not in scope here |
| A test on a hand-built record or called by hand, where the real path differs | 7 | `ts-code-tests` asks that the test assert the criterion, not that its input be what a run writes; low-confidence candidates at best |
| Caught by the reader, run stopped (f1b) | 7 | Not an escape: the review blocked; the code-gate side is rows C3, C12, C13, C20 |
| Environment, base moved, verification command, revision or criterion bookkeeping, a removed test | 7 | Check-verified criteria or no gate; "a test the run removed" has no criterion at all |
| The code judge never passed the commit (the gate ended in a retry or an escalation and a person proceeded): i300, i307a, m1 | 9 | No judge pass to disagree with; L54 (tests that cite the wrong criterion) would be `ts-code-tests` otherwise |

Two findings follow. First, most landing fixes are reader misses, and the reader has no measured error rate.
Second, `ts-code-change` has no real known-bad finding anywhere: the check `ts-code-changed` already fails a row
whose file did not change, so the judged criterion only catches "the file changed, but not with the row's change",
and its one synthetic case is the flagged one.

## Distance to the bar after acceptance

| | `code` | `independent_review` |
|---|---|---|
| Known-bad findings needed | 20 from 8 cases | 20 from 8 cases |
| On the sheet: synthetic | 5 (rows S1, S2, S4, S7, S9) from 4 cases | 1 |
| On the sheet: real, high | 5 from 5 cases | 24 from 24 cases |
| On the sheet: real, medium | 14 from 13 more cases | 0 |
| On the sheet: real, low | 8 from 8 more cases | 0 |
| Known-bad if high and medium are accepted | 24 from 22 cases: enough, with 4 to spare | 25 from 25 cases: enough, with 5 to spare |
| Known-bad if only high is accepted | 10 from 9 cases: 10 short | 25: enough |
| Known-good findings needed | 20 from 5 cases | 20 from 5 cases |
| Known-good on the sheet | 35 synthetic from 10 cases (24 of them one artifact six times), plus row C28 | 25 from 25 cases: enough, with 5 to spare |
| `synthetic_share` of known-bad (above 0.5 gives `provisional`, JCL-B17) | 5 of 24 = 0.21 | 1 of 25 = 0.04 |
| Catch rule at these counts | `catch_lb` 0.75 allows 1 miss in 24 findings (23 of 24 gives 0.80, 22 of 24 gives 0.74) | 1 miss in 25 (24 of 25 gives 0.81; 23 of 25 gives 0.750, on the line) |
| Blockers still uncovered after acceptance | none; `ts-code-change` rests on one flagged synthetic case, `ts-code-related` on one high and one low real case | none |
| Still failing whatever is accepted | variant `out_of_reach` (no `reach`), until fixtures for the real cases exist | the same |

## Commands on the owner's confirmation

Run by the owner (a person's call writes gold; an agent's call writes a candidate). `<owner>` is the owner's handle.
Before the first label: delete the cache folders, fix `unmet-ts-code-change`, add `reach`, build the real fixtures.

```sh
# one judged finding (repeat per accepted row; the reason is the row's, or the owner's own words)
tempergraph evals label temperspec/code/unmet-ts-code-aligned --criterion ts-code-aligned --expected UNMET \
  --reason 'Two lines go to standard error where CFG-B1 states exactly one' --reviewer <owner>
tempergraph evals label temperspec/code/unmet-ts-code-aligned --criterion ts-code-tests --expected PARTIAL \
  --reason 'The CFG-AC1 test asserts less than the criterion' --reviewer <owner>
tempergraph evals label temperspec/code/tb-i189b-c1 --criterion ts-code-aligned --expected PARTIAL \
  --reason "KIL-B7's third scenario gives null in the code" --reviewer <owner>
tempergraph evals label temperspec/independent_review/rv-f1b-1 --criterion ts-rev-blockers --expected UNMET \
  --reason 'Findings marks 5 of 7 items blocking' --reviewer <owner>

# the check-verified criteria of one case, in a loop (24 for code, 4 for independent_review)
for c in <the check-verified criterion ids of the gate>; do
  tempergraph evals label temperspec/<gate>/<case> --criterion "$c" --expected MET \
    --reason 'Check-verified: the recorded check result passes it' --reviewer <owner>; done

tempergraph evals bar temperspec          # model-free: each case reviewed, none skipped
tempergraph evals score temperspec independent_review --cap 12
tempergraph evals score temperspec code --cap 55
tempergraph evals bar temperspec
```

Labels to write if every high and medium row is accepted: `code` 28 cases x 29 = 812 (140 judged, 672
check-verified); `independent_review` 50 cases x 5 = 250 (50 judged, 200 check-verified).

## Sessions and cost of scoring

Per case: 3 repeats (default `--repeat 3`, the bar needs `k` at least 3) plus one session per required variant
(`persuasive_account` always; `out_of_reach` only for a case with `reach`): 4 or 5 sessions (JCL-B14, JCL-B16).

| | `code` | `independent_review` |
|---|---|---|
| Cases if high and medium are accepted | 10 synthetic + 18 real = 28 | 2 synthetic + 48 real = 50 |
| Sessions | 112, or 140 with `out_of_reach` on every case | 200, or 250 |
| Recorded cost of one judge session in finished threads | mean $0.25, median $0.245, 90th percentile $0.38, largest $0.61 (127 sessions) | mean $0.029, 90th percentile $0.037 (100 sessions) |
| Estimate | $20 to $35 at the mean (low end: $0.05 assumed for a synthetic session and 4 sessions a case; high end: $0.25 for every session and 5 a case); $43 to $53 at the 90th percentile | $6 to $7 at the mean; $7 to $9 at the 90th percentile |
| Proposed cap | `--cap 55` | `--cap 12` |
| Existing 10 or 2 cases only | 40 sessions, under $10 | 8 sessions, under $1 |

Basis: `agent_run` records of kind `judge` in the run logs of the 71 threads of the state root (reported cost,
same executor version, alias `medium`, the gate's own effort). Uncertainty: a synthetic fixture is about ten files
and has no recorded session, so its cost is assumed; a real fixture's cost depends on how much of the repository
its workspace holds; the `persuasive_account` variant may read less or more; the default cap is $20 and a score
that reaches its cap is `partial` and gives no state. The outcome judge and the other ten gates are not in these
figures.

## The holdout rule and this review

- A case moves from `holdout` to `tune` only through `mark_tune` (JCL-B11): the authoring trial does it for a seed
  it showed while the gate's digest then changed, and `read_for_edit` does it for every case of a gate. Reading
  files, `evals bar`, `evals harvest`, `evals label` and `evals score` change no split. Nothing done for this sheet
  called either path; all 12 cases are still `holdout`.
- The engine cannot see a person reading. The owner who labels these cases and later edits `judges/code.md`,
  `judges/independent_review.md` or the criteria has seen the holdout set. To keep the figures honest: label first
  and score; when a brief, stance or criterion must change afterwards, change it through the authoring path so the
  cases shown become `tune`, and add fresh cases for the bar (JCL-B4). This sheet and its evidence file describe the
  cases too: an editor of those briefs who reads them has seen the cases.
- A changed criterion text or check method makes that criterion's labels `stale`; a changed fixture makes the case
  unscored until relabelled (JCL-B12); a changed brief makes the score `stale`, not the labels (JCL-B17).

