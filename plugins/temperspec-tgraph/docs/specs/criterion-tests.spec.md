# Criterion tests

## Purpose

What the code gate asks of the tests that prove a change's acceptance criteria, so that a defect which no test could reach, because the tests run another path than the one a caller runs, does not pass the gate. A *criterion* is an acceptance criterion of the task (`AC <n>`) or of a spec (`<PREFIX>-AC<n>`). A test *carries* a criterion when its name or a comment on it holds the criterion's id, and *proves* it when it carries it and is not skipped; it is *the only proof* of a criterion when no other test in the test files that the plan's test rows name (in the quick lane, the triage note's test files) proves that criterion; where the repository's test collection can be read, a test proves a criterion only when the [traceability matrix](traceability-matrix.spec.md) lists it (TRM-B6). A *public entry point* is what a user or a caller of the system runs: a command, a start or a resume of a run, a request to a service, an exported function of a library's interface. A test is *through a public entry point* when it starts at one and reaches the code under test only by calls the system itself makes; a test that builds by hand an input the system derives itself, or a record another part of the system writes, and hands it to a function enters below the entry point. A *lead* is a sign in a test that the code check reads without judgment (CRT-B5, CRT-B6). A *flag* is the code judge's finding that a test builds by hand a record, a state, a finding or an input that the system produces itself, in a shape no producer writes (a field no producer writes, or a record no producer writes in that form), or replaces the function its criterion is about (CRT-B8). A test the change *adds or edits* has a line that the run added or changed since its own base, and with no base commit is any test of a test file the change touches. The *code report* is the document in which the code step lists, for each acceptance criterion of the task, the test it names, by the path of its file and its name, or its reason (CRT-B3); what the report says of its tests is a claim (CRT-B9). The gate's criteria `ts-code-proof` and `ts-code-tests` state CRT-B1 and CRT-B2. The owner who reads a retry's findings and the maintainers of the code step and of its judge depend on it. Part of the [overview](overview.spec.md); the unit is [code](code.spec.md).

## Depends on

- `judge-reading.spec.md`: the check evidence the code gate hands its judge (JRD-B1)
- `../../../tempergraph/docs/specs/judge-and-verdict.spec.md`: a failing blocker sends the step back, and an unmet warning passes the run on (JDG-B13)

## Does not own

- The list of changed source files and the reading budget in the check evidence: `judge-reading.spec.md`
- The proof rule for the attempt of one phase: `phase-coding.spec.md`
- What the code prompt and the phase prompt tell the session about the ids a test carries: `code.spec.md`

## Behaviours

### CRT-B1 A criterion is proved by a test that carries its id and runs

WHEN the code check runs on a change THE check SHALL fail each criterion that a test row of the plan proves (in the quick lane, each acceptance criterion of the task) when no test in the row's file (in the quick lane, in the triage note's test files) carries the criterion's id, or every test that carries it is skipped, naming the criterion.

- GIVEN a test row that proves `AC 1` and a test file in which a test that runs carries `AC 1` WHEN the code check runs THEN it makes no finding about `AC 1`
- GIVEN the same row and a test file in which the only test that carries `AC 1` is skipped WHEN the code check runs THEN it fails, naming `AC 1`
- GIVEN the same row and a test file in which no test carries `AC 1` WHEN the code check runs THEN it fails, naming `AC 1`

### CRT-B2 The judge reads each test that carries a criterion against it

WHEN the code gate briefs its judge THE code gate SHALL tell the judge to read, for each test that carries an acceptance criterion's id, the criterion in its spec, and to count as the defect a test that would pass if the criterion's result were absent, a test that asserts nothing about the criterion and a skipped test.

- GIVEN the brief of the code gate's judge WHEN a person reads it THEN it tells the judge to read, for each test that carries an acceptance criterion's id, the criterion in its spec
- GIVEN the brief WHEN a person reads it THEN it names as the defect a test that would pass if the criterion's result were absent, a test that asserts nothing about the criterion and a skipped test

### CRT-B3 A criterion names a test through a public entry point or says why none exists

WHEN the code check runs on a change THE check SHALL fail each acceptance criterion of the task for which the code report names no test and gives no reason, in one sentence, why no test through a public entry point exists, naming the criterion.

- GIVEN a code report whose row for criterion 1 names a test and whose row for criterion 2 gives one sentence that says why no test through a public entry point exists WHEN the code check runs THEN it makes no finding about the form of criterion 1 or of criterion 2
- GIVEN a code report whose row for criterion 3 names no test and gives no reason WHEN the code check runs THEN it fails, naming criterion 3
- GIVEN a plan built in phases and a code report that gives each criterion a test or a reason WHEN the code check runs THEN it makes no finding about the form of any criterion

### CRT-B4 A named test is a test that a file holds

WHEN the code report names a test for a criterion THE code check SHALL count the name only when a test file of the workspace holds a test of that name that carries the criterion's id and is not skipped.

- GIVEN a report that names a test for `AC 2` and a test file that holds a test of that name whose name or comment holds `AC 2` WHEN the code check runs THEN the name counts
- GIVEN the same report and a test file that holds no test of that name WHEN the code check runs THEN the name does not count, and the check fails criterion 2 as CRT-B3 says unless the report gives a reason for it
- GIVEN a named test that carries `AC 3` and not `AC 2` WHEN the code check runs THEN the name does not count for criterion 2

### CRT-B5 A function that the change defines and a test replaces is a lead

WHEN a test that the change adds or edits replaces, by a patch, a mock, a stub or a monkeypatch, a function, a class or a method that a source file of the change defines THE code check SHALL list the test as a lead that names the replaced name, in a finding that fails nothing.

- GIVEN a change that edits a function `parse` in a source file and adds a test that patches `parse` with a stand-in WHEN the code check runs THEN it lists the test as a lead that names `parse`, and the check does not fail for it
- GIVEN a test that patches a clock which no source file of the change defines WHEN the code check runs THEN it lists no lead for that test
- GIVEN a test that the change did not add or edit and that patches `parse` WHEN the code check runs THEN it lists no lead for that test

### CRT-B6 A file that a test writes by hand and a source file writes is a lead

WHEN a test that the change adds or edits writes by hand the content of a file that a source file of the repository also writes, and calls no function of that source file, THE code check SHALL list the test as a lead that names the file, in a finding that fails nothing.

- GIVEN a source file that writes `log.jsonl` and a test that the change adds, which writes lines into `log.jsonl` and calls nothing of that source file WHEN the code check runs THEN it lists the test as a lead that names `log.jsonl`, and the check does not fail for it
- GIVEN the same test and a call of the function that writes `log.jsonl` WHEN the code check runs THEN it lists no lead for that test
- GIVEN a test that writes a file which no source file of the repository writes WHEN the code check runs THEN it lists no lead for that test

### CRT-B7 The evidence lists the tests that prove each criterion

WHEN the code gate hands its judge the check evidence of a change ([JRD-B1](judge-reading.spec.md)) THE code gate SHALL list, for each criterion that a test proves, each test that proves it with its file, marking a test that is the only proof of its criterion and a test that is a lead.

- GIVEN a criterion proved by two tests and another criterion proved by one test WHEN the check evidence is built THEN it lists two tests for the first criterion, and the one test for the second criterion marked as the only proof
- GIVEN a test that proves a criterion and is a lead WHEN the check evidence is built THEN its entry is marked as a lead and names the replaced name or the file

### CRT-B8 The judge reads each lead and each named test against the code

WHEN the code gate briefs its judge THE code gate SHALL tell the judge to open, for each lead and each test the code report names, the code that writes what the test reads and the code of a function the test replaces, and to flag a test that the change adds or edits when no code writes the shape it reads or when it replaces the function its criterion is about.

- GIVEN the brief of the code gate's judge WHEN a person reads it THEN it tells the judge to open, for each lead and each named test, the code that writes what the test reads, and to flag a test that the change adds or edits and whose record, state, finding or input has a field, or a form, that no code writes
- GIVEN the brief WHEN a person reads it THEN it tells the judge to flag a test that replaces the function its criterion is about
- GIVEN the brief WHEN a person reads it THEN it tells the judge that a stand-in for something outside the system under change, such as a model call, a clock or a network host, and a record whose every field and form some code writes are no flag

### CRT-B9 What the code report says of its tests decides no flag

WHEN the code report says how a test enters the system or what it replaces THE code gate SHALL decide each lead and each flag from the test files and the code they call alone.

- GIVEN two code reports, one that says a test enters through a command and one that says nothing of its entry, over the same test files and code WHEN the code check runs on each THEN both give the same leads
- GIVEN the brief of the code gate's judge WHEN a person reads it THEN it says that what the code report says of its tests is a claim to check against the test files and the code they call, and decides no flag

### CRT-B10 A flag names the test, what it bypasses and the entry point

WHEN the code judge flags a test THE code gate SHALL give the flag as a finding that names the test, the record and field, the input or the function that it bypasses, and a public entry point that reaches the same code or the words that no entry point was found.

- GIVEN a test that writes a record with a field no producer writes WHEN the judge flags it THEN the finding names the test, the record and the field, and an entry point whose run writes that record
- GIVEN a test that replaces the function its criterion is about WHEN the judge flags it THEN the finding names the test, the function and an entry point that reaches that function
- GIVEN a flagged test whose code no public entry point reaches WHEN the judge flags it THEN the finding says that no entry point was found

### CRT-B11 A flag on the only proof of a criterion sends the code step back

WHEN a flagged test is the only proof of a criterion THE code gate SHALL send the run back to the code step, with the flag as the reason for its visit ([JDG-B13](../../../tempergraph/docs/specs/judge-and-verdict.spec.md)).

- GIVEN a criterion proved by one test, which the judge flags WHEN the code gate ends THEN the run goes back to the code step and the reason for its visit holds the flag
- GIVEN a test that the judge flags, that is the only proof of one criterion and one of two proofs of another WHEN the code gate ends THEN the run goes back to the code step

### CRT-B12 Any other flag is listed as an unmet warning and blocks nothing

WHEN a flagged test is not the only proof of any criterion THE code gate SHALL pass the run on, with the flag listed in its result as an unmet warning ([JDG-B13](../../../tempergraph/docs/specs/judge-and-verdict.spec.md)).

- GIVEN a criterion proved by two tests, one flagged and one through a public entry point WHEN the code gate ends THEN the run goes on, and the gate's result lists the flag as an unmet warning
- GIVEN a flagged test that proves no criterion WHEN the code gate ends THEN the run goes on, and the gate's result lists the flag as an unmet warning

### CRT-B13 The judge reads each named test to the call it starts at

WHEN the code gate briefs its judge THE code gate SHALL tell the judge to read each test the code report names, with the code it calls, down to the call it starts at, and to count a test that does not start at a public entry point as no test through one.

- GIVEN the brief of the code gate's judge WHEN a person reads it THEN it tells the judge to read each named test, with the code it calls, down to the call it starts at
- GIVEN the brief WHEN a person reads it THEN it tells the judge that a test which starts at a command, a request, a start or a resume of a run or an exported function of an interface is through a public entry point, and that a test which hands a function an input that the system derives itself is not

### CRT-B14 A criterion with no test through a public entry point and no reason that stands sends the code step back

WHEN no test that the code report names for an acceptance criterion is through a public entry point and the report gives no reason for it, or gives one that a public entry point reaching the criterion's result contradicts, THE code gate SHALL send the run back to the code step, naming the criterion and that entry point.

- GIVEN a criterion whose named test calls an internal function directly, no reason, and a command whose run reaches the criterion's result WHEN the code gate ends THEN the run goes back to the code step and the reason for its visit names the criterion and that command
- GIVEN a reason for a criterion that no command reaches its result and a command whose run reaches it WHEN the code gate ends THEN the run goes back to the code step and the reason for its visit names the criterion and that command
- GIVEN a criterion whose named test starts at a command, or whose reason says that no public entry point reaches its result and none does WHEN the code gate ends THEN the criterion is no reason to send the run back

### CRT-B16 The judge answers for each lead the evidence lists

WHEN the code gate briefs its judge THE code gate SHALL tell the judge to name, in its grade of `ts-code-realpath` or of `ts-code-flagged`, each test that the check evidence marks as a lead ([CRT-B7](criterion-tests.spec.md)), as a flag or as no flag.

- GIVEN the brief of the code gate's judge WHEN a person reads it THEN it tells the judge to name each test that the check evidence marks as a lead, as a flag or as no flag, in its grade of `ts-code-realpath` or of `ts-code-flagged`
- GIVEN the brief WHEN a person reads it THEN it asks for no answer about a test that the evidence does not mark as a lead

### CRT-B17 A test carries a criterion only by that criterion's own id

WHEN the code check looks in a test file for a test that carries a criterion THE code check SHALL count a test whose name or a comment on it holds that criterion's own id (`AC <n>` for an acceptance criterion of the task, in any letter case and with a space, an underscore or nothing between `AC` and the number; the id as written for a criterion of a spec) and no test that holds only another id, such as `AC 12` for `AC 1` or a spec criterion's id written as in the spec (`CRT-AC1`) for a task criterion.

- GIVEN a test whose name holds `ac_1` and a test whose name holds `ac_12` WHEN the code check looks for the test that carries `AC 1` THEN it counts the first and not the second
- GIVEN a test whose comment holds `CRT-AC1` and no other id WHEN the code check looks for the test that carries `AC 1` THEN it counts no test
- GIVEN a test whose name holds `crt_ac1` and no other id WHEN the code check looks for the test that carries `AC 1` THEN it counts that test, because the name holds `ac1`; a spec id written with a hyphen does not
- GIVEN a test whose comment holds both `CRT-AC1` and `AC 1` WHEN the code check looks for the test that carries `CRT-AC1` and for the test that carries `AC 1` THEN it counts that test for each

### CRT-B18 The sessions are told to start a test that carries a criterion at a public entry point

WHEN the code step or a phase session is briefed to write a test that carries a criterion's id THE workflow SHALL tell the session, in the part of its brief that tells it to write that test, to start the test at a public entry point that reaches the criterion's result, to hand it no input the system derives itself, and to give a reason instead of such a test only when no public entry point reaches that result.

- GIVEN the prompt of the code step and the prompt of a phase session WHEN each is read where it tells the session to write a test that carries a criterion's id THEN each tells the session to start the test at a public entry point that reaches the criterion's result and to hand it no input the system derives itself, and each gives as examples of an entry point a command, a start or a resume of a run, a request and an exported function of an interface, with no language or tool of one repository named
- GIVEN the same two texts WHEN each is read THEN each tells the session to give a reason instead of such a test only when no public entry point reaches the result, and says that a test below the entry point passes while the entry point is broken
- GIVEN the same two texts WHEN each is read THEN each says that other tests of the same behaviour may start lower, and neither tells the session that every test starts at a public entry point

### CRT-B19 A collected test carries a criterion by its name, inside it or directly above it

WHEN the collection can be read and the phase check or the code check looks in the file of a test row for the collected test that carries a criterion THE check SHALL count as carrying it a test whose name holds the criterion's id, or whose docstring, a comment inside it or the comment directly above its definition holds the id, and no test for an id that only the header of the file holds.

- GIVEN a collected test whose docstring holds `AC 3` and a collected test with a comment that holds `AC 4` on the line directly above its definition WHEN the check looks for the tests that carry `AC 3` and `AC 4` THEN it counts the first for `AC 3` and the second for `AC 4`
- GIVEN a file that starts with a comment holding `AC 3`, then a blank line, then collected tests none of which holds `AC 3` in its name, its docstring, a comment inside it or a comment directly above its definition WHEN the check looks for the test that carries `AC 3` THEN it counts no test

### CRT-B20 The finding of an unnamed criterion says which condition failed

WHEN the code check fails an acceptance criterion because no test the code report names counts for it and the report gives no reason (a sentence of three words or more outside the row's code spans) THE code check SHALL say in the finding which condition failed: the report has no row for the criterion; its row names no test as a `path::name` code span; or, for each test the row names, the file or the test cannot be found, the test does not carry the criterion's own id, or the test is skipped.

- GIVEN a task with criteria 1 to 3 and a code report whose rows are `AC 1` and `AC 2` WHEN the code check runs THEN the finding for `AC 3` says that the report has no row for it
- GIVEN a row for `AC 4` that names `tests/test_parse.py::test_empty` and a file whose `test_empty` carries `AC 5` and not `AC 4` WHEN the code check runs THEN the finding for `AC 4` says that the named test does not carry its id
- GIVEN the same row and a file whose `test_empty` carries `AC 4` and is skipped WHEN the code check runs THEN the finding says that the named test is skipped

## Acceptance criteria

- CRT-AC1 (CRT-B1): In a stand-in run, the code check fails naming `AC 1` for a test row that proves it when no test of the row's file carries `AC 1` and when the only test that carries it is skipped, and makes no finding about `AC 1` for a test that carries it and runs
- CRT-AC2 (CRT-B2): The code judge's brief tells the judge to read, for each test that carries an acceptance criterion's id, the criterion in its spec, and names as the defect a test that would pass if the criterion's result were absent, a test that asserts nothing about the criterion and a skipped test
- CRT-AC3 (CRT-B3): In a stand-in run, in the quick lane and on the arm that builds the plan in phases, the code check fails naming the criterion for a code report whose row names no test and gives no reason, and makes no finding about the form of a row that names a test or gives a reason
- CRT-AC4 (CRT-B4): In a stand-in run, a test that the code report names counts only when a test file holds a test of that name that carries the criterion's id and is not skipped, and a name that no test file bears out fails the criterion unless the report gives a reason
- CRT-AC5 (CRT-B5): In a stand-in run, the code check lists a lead that names the replaced function for a test that the change adds and that patches a function a source file of the change defines, lists none for a test that patches a function no source file of the change defines or for a test that the change did not add or edit, and does not fail for a lead
- CRT-AC6 (CRT-B6): In a stand-in run, the code check lists a lead that names the file for a test that the change adds, that writes by hand a file a source file of the repository writes and that calls no function of that source file, lists none when the test calls the function that writes the file or writes a file no source file writes, and does not fail for a lead
- CRT-AC7 (CRT-B7): The check evidence of a stand-in run lists each test that proves each criterion with its file, marks the one test of a criterion as its only proof, and marks a test that is a lead with the replaced name or the file
- CRT-AC8 (CRT-B8): The code judge's brief tells the judge to open, for each lead and each test the code report names, the code that writes what the test reads and the code of a function the test replaces, to flag a test that the change adds or edits and whose record, state, finding or input has a field or a form that no code writes, or that replaces the function its criterion is about, and that a stand-in for something outside the system under change and a record whose every field and form some code writes are no flag
- CRT-AC9 (CRT-B9): In a stand-in run, two code reports that differ in what they say of their tests, over the same test files and code, give the same leads, and the code judge's brief says that what the report says of its tests is a claim that decides no flag
- CRT-AC10 (CRT-B10): In a stand-in run whose judge flags a test, the finding names the test, the record and field, the input or the function it bypasses, and a public entry point that reaches the same code or says that none was found
- CRT-AC11 (CRT-B11): A stand-in run whose judge flags the only proof of a criterion goes back to the code step, and the reason for its visit holds the flag
- CRT-AC12 (CRT-B12): A stand-in run whose judge flags a test that is not the only proof of any criterion goes on with no visit back to the code step, and the code gate's result lists the flag as an unmet warning that holds no blocker
- CRT-AC13 (CRT-B13): The code judge's brief tells the judge to read each test the code report names, with the code it calls, down to the call it starts at, to count a test that does not start at a public entry point as no test through one, and that a test which starts at a command, a request, a start or a resume of a run or an exported function of an interface is through one and a test which hands a function an input the system derives itself is not
- CRT-AC14 (CRT-B14): A stand-in run whose criterion has a named test that starts below a public entry point and no reason, or a reason that a public entry point contradicts, goes back to the code step, naming the criterion and that entry point, and a run whose named test starts at a command, or whose reason stands, does not
- CRT-AC15 (CRT-B5, CRT-B6): The recorded check cases of the shapes that a lead can read, each reduced to the test and the code that writes what it reads, hold the test as it was before its fix, for which a stand-in run lists a lead, and the test through a public entry point, for which it lists none
- CRT-AC16 (CRT-B8, CRT-B10): The code judge's recorded calibration cases hold, for each of five shapes of bypassing test (a record's file written by hand where the code that writes it changes the content; a state or a finding built by hand with a field or a form no producer writes; the start of a process replaced by a stand-in whose result row is written by hand; an input handed to a function that a run derives from its own state; input lines invented in a form that a run never writes), one case whose test is flagged and one case, over the same code, whose test is through a public entry point and is not flagged
- CRT-AC17 (CRT-B16): The code judge's brief tells the judge to name each test that the check evidence marks as a lead, as a flag or as no flag, in its grade of `ts-code-realpath` or of `ts-code-flagged`, and asks for no answer about a test that the evidence does not mark as a lead
- CRT-AC18 (CRT-B17): In a stand-in run, a test that the code report names for `AC 1` counts when its name holds `ac_1` or a comment on it holds `AC 1`, and does not count when it holds only `AC 12` or only the id of a spec criterion written as in the spec; a test that holds both `AC 1` and the id of a spec criterion that a row of the plan proves counts for each
- CRT-AC19 (CRT-B18): The prompt of the code step and the prompt of a phase session each tell the session, where they tell it to write a test that carries a criterion's id, to start the test at a public entry point that reaches the criterion's result (a command, a start or a resume of a run, a request, an exported function of an interface, no language or tool of one repository named), to hand it no input the system derives itself, and to give a reason instead of such a test only when no public entry point reaches the result; each says that a test below the entry point passes while the entry point is broken and that other tests of the same behaviour may start lower, and neither tells the session that every test starts at a public entry point
- CRT-AC20 (CRT-B19): Where the collection can be read, the phase check and the code check count, for a criterion that a test row proves, a collected test of the row's file whose name, docstring, a comment inside it or comment directly above its definition holds the criterion's id, and count no test for a criterion whose id only the header of the file holds
- CRT-AC21 (CRT-B20): In a stand-in run, a code report with no row for a criterion, one whose row names no test as a `path::name` code span, one whose named test no file holds, one whose named test does not carry the criterion's own id and one whose named test is skipped each give a finding that says its own condition and none of the other four, and a row that gives a reason of one sentence gives no finding
