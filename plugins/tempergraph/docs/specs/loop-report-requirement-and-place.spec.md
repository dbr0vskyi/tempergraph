# The requirement and the place that a loop report names

## Purpose

A loop report answers against which requirement a finding blocked and where. Beyond ids, those two answers can show the text that a workflow declares for a criterion and the place of a blocking finding, the path of a tracked file with a line. Both belong to the run's own project, so they are written only in a report that goes to the repository the run worked in; a report to any other repository, an upstream one included, holds `withheld` where the text or the path would stand, and for a path its line and a digest of it too (decision records [`loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`](../adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md) and [`a-report-to-the-runs-own-repository-may-hold-the-path-of-a-finding`](../adr/a-report-to-the-runs-own-repository-may-hold-the-path-of-a-finding.adr.md)). A maintainer in the run's own tracker depends on it to open the file at the line and to read the requirement as its owner worded it, and the owner of a project depends on it to know that no path of the project reaches another tracker.

## Depends on

- `contracts.spec.md`: the text a workflow declares for a criterion (CON-B7)
- `judge-block-place.spec.md`: the place of a blocker that a judgement record holds (JBP-B6)
- `loop-failure-facts.spec.md`: the number of characters a text needs for its digest to be shown (LFF-B16)
- `loop-report-fields.spec.md`: the answers to where and to the requirement (LRF-B12, LRF-B13); `not recorded` for a part the records lack (LRF-B17)
- `loop-report-gate.spec.md`: the check of the values of a built report (LRG-B2)
- `loop-summary-and-review-retries.spec.md`: a report to a repository other than the run's own (SIL-B57)

## Does not own

- The closed list of field types and the order of the six answers: `loop-report-fields.spec.md`
- What the judgement record holds of a place: `judge-block-place.spec.md`
- What the gate refuses in a value, a credential shape included: `loop-report-gate.spec.md`
- How a workflow declares a criterion and its text: `contracts.spec.md`
- When a repository counts as the run's own: `loop-summary-and-review-retries.spec.md`

## Behaviours

### LRRP-B1 A criterion's declared text follows its id in a report to the run's own repository

WHEN the loop answers against which requirement ([LRF-B13](loop-report-fields.spec.md)) and the run's workflow declares a text for a criterion that the answer names ([CON-B7](contracts.spec.md)) THE loop SHALL write that text, as `package text`, after the criterion's id when the report goes to the repository the run worked in ([SIL-B57](loop-summary-and-review-retries.spec.md)), and `withheld` in its place when it goes to another repository; the text is written as one line, each blank or control character one space and a backtick, `<`, `>`, `[` and `]` written as `'`, `(`, `)`, `(` and `)`, so that no declared text makes markup in the report.

- GIVEN a criterion that the workflow declares with the text `states every limit` and a report to the repository the run worked in WHEN the answer is written THEN it shows the criterion's id and that text
- GIVEN the same criterion and a report to another repository WHEN the answer is written THEN it shows the id and `withheld` for the text
- GIVEN a criterion whose declared text holds a line break, a heading marker, a backtick and a link in brackets WHEN the answer is written in a report to the repository the run worked in THEN it shows the text on one line with none of those markup characters
- GIVEN a criterion that the workflow declares with no text, which a `check_fail` finding holds as failed WHEN the answer is written THEN its text reads `not recorded` ([LRF-B17](loop-report-fields.spec.md))

### LRRP-B2 A path is a tracked file's name from a judgement's record

WHEN the loop writes a value of type `path` THE loop SHALL write only a path that the `places` of a `judgement` record of the report's units holds ([JBP-B6](judge-block-place.spec.md)), in at most 200 characters and only in a report to the repository the run worked in, and write no path that a judge's text, a check's finding or any other record of the run holds.

- GIVEN a record whose `places` holds `src/a.py` and a report to the repository the run worked in WHEN the loop writes `src/a.py` as a `path` THEN it is admitted
- GIVEN a built report to another repository that holds `src/a.py` in a field WHEN the loop would send it THEN nothing is sent and the report is withheld with the reason `refused_value` ([LRG-B2](loop-report-gate.spec.md))
- GIVEN a judge's place that is no entry of any `places`, a check finding whose place is `docs/b.md` and a tracked path of 201 characters WHEN the report is built THEN none of them is in any field

### LRRP-B3 The place of a blocker is a path with a line in a report to the run's own repository

WHEN the loop answers where ([LRF-B12](loop-report-fields.spec.md)) for a criterion that its answer to the requirement names and the latest `judgement` record of the finding's segment that blocked on it holds a place for it ([JBP-B6](judge-block-place.spec.md)) THE loop SHALL write the place as a `path` and its line when the report goes to the repository the run worked in ([SIL-B57](loop-summary-and-review-retries.spec.md)).

- GIVEN a record whose `places` holds under `c1` the path `src/a.py` and the line 12, and a report to the repository the run worked in WHEN the answer is written THEN it shows `c1`, the path `src/a.py` and the line 12
- GIVEN a unit whose first judgement placed `c1` at `src/a.py` line 12 and whose later judgement placed it at `src/b.py` line 7, both blocking on `c1`, and a report to the repository the run worked in WHEN the answer is written THEN it shows `src/b.py` and the line 7
- GIVEN a blocker whose place is no entry of `places`, or a record written before `places` was kept WHEN the answer is written THEN the place reads `not recorded` ([LRF-B17](loop-report-fields.spec.md))

### LRRP-B4 The place of a blocker is withheld in a report to another repository

WHEN the loop answers where for a criterion whose place a record holds (LRRP-B3) and the report goes to a repository other than the run's own ([SIL-B57](loop-summary-and-review-retries.spec.md)), whatever a text of the run says of its repository, THE loop SHALL write `withheld` where the path would stand, the line and the `path digest` (LRRP-B5), and no part of the path.

- GIVEN a record whose `places` holds `src/a.py` and the line 12 under `c1`, and a report to another repository WHEN the answer is written THEN it shows `c1`, `withheld`, the line 12 and a `path digest`, and no `src/a.py`
- GIVEN a report to another repository, a request and a judge's text that name the run's own repository WHEN the answer is written THEN the path reads `withheld`
- GIVEN a run whose repository cannot be read WHEN its report is built THEN the path reads `withheld`

### LRRP-B5 A path digest is shown for a path of the length that a digest needs

WHEN the loop writes the `path digest` of a place THE loop SHALL write the digest that the `judgement` record holds for the path ([JBP-B6](judge-block-place.spec.md)) when the path has at least as many characters as [LFF-B16](loop-failure-facts.spec.md) asks of a finding's text, and `too short` in its place for a shorter path.

- GIVEN a path of 40 characters WHEN a report to another repository is built THEN `path digest` holds the 16 hexadecimal digits of the record
- GIVEN a path of 39 characters WHEN a report to another repository is built THEN `path digest` reads `too short` and the line is still written

## Acceptance criteria

- LRRP-AC1 (LRRP-B1): Against a fake code host, the six lines of a fixture `judge_blocked` finding and of a `check_fail` finding show after the id of a criterion that the workflow declares with a text that text in a report to the repository the run worked in and `withheld` in a report to another repository, and `not recorded` for a criterion declared with no text, and a declared text with a line break, a backtick or a bracket shows on one line without them
- LRRP-AC2 (LRRP-B2): A fixture report to the repository the run worked in writes a path that a `judgement` record's `places` holds; a built report to another repository that holds a path in a field is not sent and is withheld with the reason `refused_value`; and a judge's place that is no entry of `places`, a check finding's place and a path of 201 characters are in no field of a report
- LRRP-AC3 (LRRP-B3, LRRP-B4, LRRP-B5): Against a fake code host, in an issue and in a "seen again" comment, a fixture `judge_blocked` finding whose latest blocking judgement's record holds a path and the line 12 for its criterion shows the path and the line in a report to the repository the run worked in, shows the place of the later of two blocking judgements, and shows `withheld`, the line and a `path digest` of 16 hexadecimal digits for a path of 40 characters or `too short` for one of 39 in a report to another repository, also when a request and a judge's text name the run's repository and for a run whose repository cannot be read, and `not recorded` for a blocker with no entry in `places` and for a record written without `places`; and a canary in the file name of the tracked path is in no title, label, body or comment of the report to another repository

## Open questions

- What makes a package a published one, so that the texts it declares may go to another repository? Until answered: no package is, and the text of a criterion is written only in a report to the repository the run worked in (LRRP-B1). Owner: owner.
