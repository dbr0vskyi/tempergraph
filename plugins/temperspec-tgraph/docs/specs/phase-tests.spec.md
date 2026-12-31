# Phase tests

## Purpose

What a phase session is told about the tests of its test rows, and what the phase check says when a test row's file does not carry an id that its row proves, so that a phase reaches its gate with each id carried by a test that runs and with its tests written before its source. The brief states the rules of the phase check in the terms in which the check reads them and has the session test itself against them before it marks a row; the check names the row's file and every id still lacking, so that a retry writes the test that proves the id and does not name the id in a comment. The owner who waits for a phase to pass its gate and the maintainers of the phase step depend on it. Part of the [overview](overview.spec.md); the rest of the phase step is in [phase coding](phase-coding.spec.md).

## Depends on

- `phase-coding.spec.md`: the brief of a phase session and its line for the expand step (PHC-B22); a criterion that no test of a test row's file carries fails the phase check (PHC-B7, PHC-AC7)
- `criterion-tests.spec.md`: where a collected test carries an id (CRT-B19)
- `session-record-checks.spec.md`: a phase's source changed before its tests (SRC-B6)
- `kept-marks.spec.md`: a phase's marks are written in one edit after its tests pass (KMK-B9)

## Does not own

- That each criterion a test row proves is carried by a test that runs, and that a phase's source is not changed before its tests are written: `phase-coding.spec.md`
- Where a collected test carries an id: `criterion-tests.spec.md`
- How the order of a session's calls is read: `session-record-checks.spec.md`

## Behaviours

### PHT-B1 The brief has the session check its ids before it marks a row

WHEN a phase session is briefed THE workflow SHALL tell it to check, before it writes the completed marks, each id of the Proves cell of each test row it built against that row's own file, spelled as the plan writes it.

- GIVEN the brief of a phase session WHEN it is read THEN it tells the session to check, for each test row it built, every id of the row's Proves cell against the row's own file, with the id spelled as the plan writes it
- GIVEN the same brief WHEN it is read THEN it places that check before the one edit of the plan that writes the completed marks of the phase ([KMK-B9](kept-marks.spec.md))

### PHT-B2 The brief says where the phase check counts an id

WHEN a phase session is briefed THE workflow SHALL tell it that, where the collection can be read, the phase check counts an id carried in the name of a collected test of the row's own file that is not skipped, or in a comment or docstring inside that test or directly above its definition ([CRT-B19](criterion-tests.spec.md)), and counts none held in a file header, in a helper or in another file.

- GIVEN the brief of a phase session WHEN it is read THEN it says that, where the collection can be read, the phase check counts an id in the name of a collected test of the row's own file that is not skipped, in a comment or docstring inside that test and in a comment directly above its definition
- GIVEN the same brief WHEN it is read THEN it says that the phase check counts no id that stands in a file header, in a helper or in another file

### PHT-B3 The brief says what to do with an id that no test carries

WHEN a phase session is briefed THE workflow SHALL tell it, for an id of a test row it built that no test of the row's file carries, to write the test that proves the id or to leave the row unmarked and name the id and the row in its note as a deviation, and to add an id only to a test that carries it by the rule of step 3.

- GIVEN the brief of a phase session WHEN it is read THEN it tells the session to write the test that proves an id of its row when no test of the row's file carries the id
- GIVEN the same brief WHEN it is read THEN it tells the session, when it writes no such test, to leave the row unmarked and to name the id and the row in its note as a deviation
- GIVEN the same brief WHEN it is read THEN it tells the session to add an id only to a test that carries it by the rule of step 3

### PHT-B4 The brief gives the order rule in the terms of the check

WHEN a phase session is briefed THE workflow SHALL tell it, giving as the reason that the phase check reads the order of its calls, that, when the phase has a test row, no file of a code row of the phase that no earlier phase names is edited or written, not even by one line, before its first edit or write of a file of a test row of the phase, that reads and searches may come first and that a change undone later still counts ([SRC-B6](session-record-checks.spec.md)).

- GIVEN the brief of a phase session WHEN it is read THEN it says that, when the phase has a test row, no file of a code row of the phase that no earlier phase names is edited or written, not even by one line, before the session's first edit or write of a file of a test row of the phase, and gives as the reason that the phase check reads the order of the session's calls
- GIVEN the same brief WHEN it is read THEN it says that reads and searches may come first
- GIVEN the same brief WHEN it is read THEN it says that a change undone later still counts

### PHT-B5 The fix for an id that no test carries names the row's file

WHEN the phase check fails a test row because no test in the row's file carries an id of its Proves cell THE phase check SHALL give a fix that names the row's file and tells the session to write there the test that proves the id, or to leave the row unmarked, and never to name the id in a comment on a test that does not prove it.

- GIVEN row 3.1, which names `tests/test_orders.py` and proves `AC 4`, and a test file in which no test carries `AC 4` WHEN the phase check runs THEN the fix of its finding names `tests/test_orders.py` and tells the session to write there the test that proves `AC 4` or to leave row 3.1 unmarked
- GIVEN the same finding WHEN its fix is read THEN it does not tell the session to name `AC 4` in a comment on a test that does not prove it

### PHT-B6 The evidence lists every id a test row lacks

WHEN the phase check fails a test row for one or more ids of its Proves cell, as [PHC-B7](phase-coding.spec.md) says, THE phase check SHALL list in its evidence one line for that row that names the row and every such id; the line is no finding, so the attempt passes or fails as it does without the line.

- GIVEN row 3.1, which names `tests/test_orders.py` and proves `AC 4` and `AC 5`, and a test file in which no test carries either WHEN the phase check runs THEN its evidence holds one line that names row 3.1, `AC 4` and `AC 5`, and the fix of the finding for each of the two ids names `tests/test_orders.py`
- GIVEN the same row and a test file in which a test that runs carries `AC 4` and only a skipped test carries `AC 5` WHEN the phase check runs THEN the line names row 3.1 and `AC 5` only
- GIVEN a phase whose test rows have every id of their Proves cells carried by tests that run WHEN the phase check runs THEN its evidence holds no such line

## Acceptance criteria

- PHT-AC1 (PHT-B1): The brief of a phase session tells it to check, before it writes the completed marks of the phase, each id of the Proves cell of each test row it built against the row's own file, spelled as the plan writes it
- PHT-AC2 (PHT-B2): The brief of a phase session names as the places where, where the collection can be read, the phase check counts an id the name of a collected test of the row's own file that is not skipped and a comment or docstring inside that test or directly above its definition, and as the places where it counts none a file header, a helper and another file
- PHT-AC3 (PHT-B3): The brief of a phase session tells it, for an id that no test of the row's file carries, to write the test that proves the id or to leave the row unmarked and name the id and the row in its note as a deviation, and to add an id only to a test that carries it by the rule of step 3
- PHT-AC4 (PHT-B4): The brief of a phase session says that, when the phase has a test row, no file of a code row of the phase that no earlier phase names is edited or written, not even by one line, before the session's first edit or write of a file of a test row of the phase, that the phase check reads the order of the session's calls, that reads and searches may come first and that a change undone later still counts
- PHT-AC5 (PHT-B5): The fix of the phase check's finding for an id that no test in a test row's file carries names the row's file, tells the session to write the test that proves the id there or to leave the row unmarked, and does not tell it to name the id in a comment on a test that does not prove it
- PHT-AC6 (PHT-B6): A test row whose file lacks two of the ids of its Proves cell gives the phase check one evidence line that names the row and both ids and, for each id, a finding whose fix names the row's file; an id that only a skipped test carries is named by the line too, a phase whose rows have every id carried by tests that run gets no such line, and the findings and the result of each case of [PHC-AC7](phase-coding.spec.md) are those that criterion states
