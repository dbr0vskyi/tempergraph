# Judge places

## Purpose

What the evidence of the code gate gives its judge for the places a grade rests on besides the changed source files, so that no blocking grade rests only on a place that nobody opened. A *place* is a file that a task row names ([PRW-B1](plan-rows.spec.md)), a test that the evidence lists under `Criterion tests` ([CRT-B7](criterion-tests.spec.md)) or a related spec whose statement says that it names a file, module or identifier the run touched, or that the check could not decide ([FSI-B11](file-spec-index.spec.md)); a related spec whose statement says that it names none is *settled by the check* and is no place. Each place has a *name*, a path and the lines to open (for a file of a row, the lines that the change touched in it; for a test, the lines of the test; for a related spec, the lines of the behaviours that name what the run touched), and belongs to one of three *kinds*: files of rows, tests and related specs. The *budget* of a kind is a number of places: the first that many places of the kind, in the kind's order, lie within the budget, and the other places of the kind lie *beyond the budget*. A *reader* is a read-only session of the gate that reads one place before the judge starts and reports what it read ([RDR-B1](../../../tempergraph/docs/specs/gate-readers.spec.md)). The judge of the code gate, the owner who reads its escalation and the maintainers of its brief depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `plan-rows.spec.md`: the task row and its file (PRW-B1)
- `criterion-tests.spec.md`: the tests that the evidence lists under `Criterion tests` (CRT-B7)
- `file-spec-index.spec.md`: the statement of each related spec, its form when it is long and the count of those left out (FSI-B11, FSI-B12, FSI-B13)
- `judge-reading.spec.md`: the changed source files and their budget (JRD-B1, JRD-B2), the grade of a file beyond it (JRD-B4), the check's finding as the line behind a grade (JRD-B7) and the mark of a place the judge did not open (JRD-B9)
- `../../../tempergraph/docs/specs/gate-readers.spec.md`: a gate's readers, the order of their sessions and the judge's, what a reader is given, the results and the reasons an item was not read, the cut of the evidence in the judge's prompt and its marker, and the verdict that no reader changes (RDR-B1, RDR-B5, RDR-B8, RDR-B10, RDR-B11, RDR-B12, RDR-B13)
- `../../../tempergraph/docs/specs/judge-unopened-places.spec.md`: the pause when every failing blocker rests on a place the judge did not open (JUO-B5)
- `../../../tempergraph/docs/specs/judge-and-verdict.spec.md`: a blocker graded UNVERIFIABLE is an unresolved gap (JDG-B13)

## Does not own

- The list of changed source files, their reading budget and the grade of a source file beyond it: `judge-reading.spec.md`
- What the statement of a related spec holds and the count of related specs left out: `file-spec-index.spec.md`
- The order of a gate's readers and its judge, the heading and the reasons of the results, and the verdict that a reader neither passes nor fails: `../../../tempergraph/docs/specs/gate-readers.spec.md`
- The size at which the engine cuts the evidence in the judge's prompt and the marker that names the characters it left out: `../../../tempergraph/docs/specs/gate-readers.spec.md`
- The pause for a failing blocker that rests on a place the judge did not open, and its one re-read: `../../../tempergraph/docs/specs/judge-unopened-places.spec.md`

## Behaviours

### JPL-B1 The judge is given each place with its name, path and lines

WHEN the code gate hands its judge the check evidence of a change THE code gate SHALL give the judge, with that evidence, each place of the change grouped by kind, the places of a kind in an order that the evidence states, each with its name, its path and the lines to open.

- GIVEN a change with 3 files that task rows name ([PRW-B1](plan-rows.spec.md)), 2 tests listed under `Criterion tests` ([CRT-B7](criterion-tests.spec.md)) and 4 related specs of which 1 names a touched file WHEN the code gate hands its judge the check evidence THEN the judge is given 3 places of files of rows, 2 of tests and 1 of related specs, each with a name, its path and the lines to open
- GIVEN a related spec whose statement ([FSI-B11](file-spec-index.spec.md)) says that it names no file, module or identifier the run touched WHEN the code gate hands its judge the check evidence THEN the judge is given no place for that spec
- GIVEN a related spec whose statement says that the check could not decide WHEN the code gate hands its judge the check evidence THEN the judge is given a place for that spec, for the whole spec, marked for a reader
- GIVEN a change with no file that a task row names, no test under `Criterion tests` and no related spec that names a touched file, module or identifier WHEN the code gate hands its judge the check evidence THEN the judge is told that the change has no place

### JPL-B2 The evidence states a budget for each kind

WHEN the code gate hands its judge the check evidence of a change THE code gate SHALL state, for each kind of place, a budget of one place for every stated number of changed source lines, rounded up, within a stated floor and a stated ceiling.

- GIVEN a stated rule of one place for every 100 changed source lines, within a floor of 5 and a ceiling of 30, and a change of 620 changed source lines WHEN the code gate hands its judge the check evidence THEN the evidence states a budget of 7 places for each kind
- GIVEN the same rule and changes of 120 and of 5,000 changed source lines WHEN the code gate hands its judge the check evidence THEN the budgets it states are 5 and 30
- GIVEN a change whose changed source lines are not counted WHEN the code gate hands its judge the check evidence THEN the evidence says why and states the floor as the budget of each kind

### JPL-B3 The evidence marks who reads each place

WHEN the code gate hands its judge the check evidence of a change THE code gate SHALL mark each place for a reader, for the judge or for nobody: for a reader, each place that lies beyond the budget of its kind and each place that is a related spec, in the order of the evidence, up to the number of places that the gate's readers take; for nobody, each place beyond the budget that gets no reader; for the judge, every other place.

- GIVEN 6 places of files of rows with a budget of 4, 3 places of related specs with a budget of 5, 4 places of tests with a budget of 6 and readers that take 8 places WHEN the code gate hands its judge the check evidence THEN the last 2 places of files of rows and the 3 places of related specs are marked for a reader and every other place for the judge
- GIVEN 7 places beyond the budgets of their kinds and readers that take 5 places WHEN the code gate hands its judge the check evidence THEN the first 5 in the order of the evidence are marked for a reader and the other 2 for nobody
- GIVEN a test that lies within the budget of tests WHEN the code gate hands its judge the check evidence THEN it is marked for the judge

### JPL-B4 Each place marked for a reader has a reader of its own

WHEN the code gate's readers are due THE code gate SHALL start one read-only session for each place marked for a reader and none for any other place, before its judge's session ([RDR-B5](../../../tempergraph/docs/specs/gate-readers.spec.md)).

- GIVEN two places marked for a reader WHEN the readers are due THEN two read-only sessions start, and the judge's session starts after the second has ended
- GIVEN no place marked for a reader WHEN the readers are due THEN no session of a reader starts and the judge's input holds no `Reader results`

### JPL-B5 A reader is given its place and what to compare there

WHEN a reader starts for a place THE code gate SHALL give it, in the text of its item ([RDR-B8](../../../tempergraph/docs/specs/gate-readers.spec.md)), the place's path and the lines to open and, for a file of a row, the row's text, for a test, the ids of the criteria it carries, and for a related spec, the ids of the behaviours that name a touched file, module or identifier with the touched names they hold.

- GIVEN a related spec whose statement says that one of its behaviours names the touched file `src/a.py` WHEN the reader of that spec starts THEN its prompt holds the spec's path, the lines and the id of that behaviour, and `src/a.py`
- GIVEN a place that is a file of a row WHEN its reader starts THEN its prompt holds the file's path, the lines that the change touched in it and the row's text
- GIVEN a place that is a test that carries two criteria WHEN its reader starts THEN its prompt holds the test's path, its lines and the ids of the two criteria

### JPL-B6 A reader is asked to report what it read and to grade nothing

WHEN a reader starts for a place THE code gate SHALL ask it, in the instruction of the gate's readers, to report what it read at the lines it was given, with the numbers of the lines it read, and to state no grade.

- GIVEN the instruction of the gate's readers WHEN it is read THEN it asks the reader to report what it read at the lines given, with the numbers of the lines it read
- GIVEN the same instruction WHEN it is read THEN it asks the reader to state no grade

### JPL-B7 A reader's result stands under the name of its place

WHEN the readers of the code gate have ended THE code gate SHALL show its judge the result of each reader, or the reason its place was not read ([RDR-B10](../../../tempergraph/docs/specs/gate-readers.spec.md), [RDR-B12](../../../tempergraph/docs/specs/gate-readers.spec.md)), under the name that the evidence lists for that place.

- GIVEN two places named `a` and `b` marked for a reader WHEN the readers have ended THEN the judge's input holds under `Reader results` two results, each under its place's name
- GIVEN a reader of the place `b` that timed out WHEN the judge's input is built THEN `b` is named with the reason `timed_out` and the result of the place `a` stands

### JPL-B8 A related spec that the check states names nothing is graded from the statement

WHEN the statement of a related spec says that it names no file, module or identifier the run touched THE code gate SHALL tell its judge to grade `ts-code-related` for that spec from the statement, quoting it as the line behind the grade, as [JRD-B7](judge-reading.spec.md) says of a finding of the check, and neither to open the spec to find that out nor to mark it unread.

- GIVEN the brief of the code gate's judge WHEN it is read THEN it tells the judge to grade `ts-code-related` for a related spec that the evidence states names nothing from that statement, quoting it, and neither to open the spec nor to mark it unread
- GIVEN a judge that opens the behaviours listed for each related spec that names a touched file and grades `ts-code-related` MET quoting the statement for each other related spec WHEN the gate decides THEN no grade is marked unread, no re-read runs and the gate does not pause

### JPL-B9 A place that a reader read is graded from the reader's result

WHEN the judge's input holds a reader's result for a place THE code gate SHALL tell its judge to take that result as its reading of the place wherever its brief asks it to read the place, quoting the line it relied on, to open the place itself only when it doubts the report, and never to mark the place unread.

- GIVEN the brief of the code gate's judge WHEN it is read THEN it tells the judge not to open a place whose reader result it holds unless it doubts the report, and, when it doubts, to open the place
- GIVEN a judge that grades `ts-code-tests` MET quoting a line of a reader's report on a test and opens no file of that test WHEN the gate decides THEN no grade is marked unread and the gate does not pause
- GIVEN a test that carries an acceptance criterion and whose reader's result the judge's input holds WHEN the judge follows its brief THEN the result is its reading of the test for the rule that tells it to read each such test ([CRT-B2](criterion-tests.spec.md))

### JPL-B10 A place marked for the judge is opened before a grade rests on it

WHEN the evidence marks a place for the judge, or marks it for a reader and the judge's input holds no result for it, and the place lies within the budget of its kind THE code gate SHALL tell its judge to open it with the read tool before it ends its answer with a grade that rests on it.

- GIVEN a test marked for the judge WHEN the judge follows its brief THEN it opens the test with the read tool before it grades `ts-code-tests`
- GIVEN a related spec within the budget of related specs, marked for a reader whose reader timed out WHEN the judge follows its brief THEN it opens the spec itself before it grades `ts-code-related`
- GIVEN a place beyond the budget of its kind that the evidence marks for nobody WHEN the judge follows its brief THEN it is not asked to open that place, and JPL-B11 gives the grade that rests on it

### JPL-B11 A place that nobody read is named and nothing rests on it

WHEN a place beyond the budget of its kind has no reader's result in the judge's input, or the evidence says that it left out related specs, THE code gate SHALL tell its judge to grade UNVERIFIABLE, as [JRD-B4](judge-reading.spec.md) says of a source file and [JDG-B13](../../../tempergraph/docs/specs/judge-and-verdict.spec.md) reads it, naming the place and its reason or the number left out, any criterion that rests on them, and never to mark them unread.

- GIVEN a test beyond the budget of tests that the evidence marks for nobody, or whose reader timed out WHEN the judge follows its brief THEN it grades UNVERIFIABLE a criterion that rests only on that test, naming the test and its reason, and does not mark the test unread
- GIVEN evidence that says 3 related specs were left out WHEN the judge follows its brief THEN it grades UNVERIFIABLE `ts-code-related`, naming the number 3, unless it names the place of a defect it found
- GIVEN a criterion that rests only on places that have a reader's result or that the judge opened WHEN the judge grades it THEN the places that nobody read do not limit that grade

### JPL-B12 The places document keeps the whole statement of each related spec

WHEN the change has a place THE code check SHALL write the places document `.tempergraph/places/code.md` and give in it the whole statement of each related spec whose statement the evidence gives: everything the statement says, with the touched names of each behaviour it lists and no number of names in their place ([FSI-B13](file-spec-index.spec.md)).

- GIVEN a change with a place and a related spec whose touched names would make its statement longer than 4,000 characters WHEN the code check writes the places document THEN the document gives for that spec the id, the lines and the touched names of each behaviour it lists, though the statement in the evidence gives a number of names
- GIVEN a change with a place and so many related specs that the evidence is longer than the engine shows the judge ([RDR-B11](../../../tempergraph/docs/specs/gate-readers.spec.md)) WHEN the code check writes the places document THEN the document gives the whole statement of every related spec whose statement the evidence gives
- GIVEN a change with no place WHEN the code check runs THEN it writes no places document and the evidence says that the change has no place

### JPL-B13 The judge grades from the whole statement and never from a cut one

WHEN the evidence that the judge reads holds the engine's marker of omitted characters ([RDR-B11](../../../tempergraph/docs/specs/gate-readers.spec.md)) or a statement that gives a number of names in place of its names ([FSI-B13](file-spec-index.spec.md)) THE code gate SHALL tell its judge to grade `ts-code-related` for each related spec from the whole statement kept in the places document `.tempergraph/places/code.md` (JPL-B12) and never from a cut one.

- GIVEN the brief of the code gate's judge WHEN it is read THEN it names `.tempergraph/places/code.md` as the file that keeps the whole statement of each related spec and tells the judge to open it when the evidence it reads holds the marker of omitted characters or a statement that gives a number of names in place of its names
- GIVEN the same brief WHEN it is read THEN it tells the judge to grade `ts-code-related` for each related spec from the whole statement and never from a cut one, quoting a line of the whole statement behind the grade
- GIVEN evidence that holds no marker of omitted characters and no statement that gives a number of names WHEN the judge follows its brief THEN it grades each related spec from the statement the evidence gives, as JPL-B8 says

### JPL-B14 The judge reads every behaviour the statement lists and the others that concern the changed code

WHEN the code gate briefs its judge THE code gate SHALL tell it to read, in each related spec that the check does not settle, every behaviour that the whole statement lists and every other behaviour that concerns the changed code, that is, whose result the changed code produces or changes.

- GIVEN the brief of the code gate's judge WHEN it is read THEN it tells the judge to open each behaviour that the whole statement of a related spec lists
- GIVEN the same brief WHEN it is read THEN it tells the judge to read, besides the listed behaviours, each other behaviour of the spec that concerns the changed code, and says that its reading of the spec is not limited to the listed behaviours
- GIVEN a related spec whose statement says that it names none WHEN the judge follows its brief THEN it grades `ts-code-related` for that spec from the statement and does not open the spec, as JPL-B8 says

## Acceptance criteria

- JPL-AC1 (JPL-B1): In a fixture run of the package through its public run entry, with a scripted step answer and a scripted judge, a change with two files that task rows name, a test under `Criterion tests`, a related spec that names a changed source file and a related spec that names none gives the judge's input a place of each of the three kinds, grouped by kind and, within a kind, in the order that the evidence states, each with a name, its path and the lines to open, and no place for the related spec stated to name nothing
- JPL-AC2 (JPL-B2): The check evidence of fixture changes of different sizes states for each kind a budget equal to the changed source lines divided by the stated number of lines for one place, rounded up, within the stated floor and ceiling, and, when the lines are not counted, says why and states the floor as the budget
- JPL-AC3 (JPL-B3): In a fixture run whose places call for more readers than the gate's readers take, the evidence marks for a reader the first places that the gate's readers take, in its own order, for nobody each other place beyond the budget of its kind, and for the judge every other place
- JPL-AC4 (JPL-B4, JPL-B7): In a fixture run with scripted reader and judge answers, each place marked for a reader starts a read-only session before the judge's session, the judge's input holds each reader's result under the name of its place, a reader that times out is named under `Reader results` with the reason `timed_out`, and the verdict of the gate is the judge's alone with no retry, infra try or loop count spent by a reader ([RDR-B13](../../../tempergraph/docs/specs/gate-readers.spec.md)), and a fixture run with no place marked for a reader starts no reader and gives the judge no `Reader results`
- JPL-AC5 (JPL-B5, JPL-B6): The prompt of the reader of each kind of place in a fixture run holds the place's path and lines and, as its kind asks, the row's text, the ids of the criteria the test carries, or the ids of the behaviours and the touched names of the related spec, and asks for a report of what the reader read at those lines, with line numbers, and for no grade
- JPL-AC6 (JPL-B8): The brief of the code gate's judge tells it to grade `ts-code-related` for a related spec that the evidence states names nothing from that statement, quoted as the line behind the grade, and neither to open the spec nor to mark it unread, and a fixture run whose scripted judge opens the listed behaviours of the related specs that name a changed source file and grades the criterion MET quoting the statement for each other related spec ends PROCEED with no `judge_reread` and no pause
- JPL-AC7 (JPL-B9): The brief of the code gate's judge tells it to take a reader's result for a place as its reading of the place, quoting the line it relied on, to open the place itself only when it doubts the report and never to mark it unread, and a fixture run whose scripted judge grades from a reader's result and opens no file of that place ends with no `judge_reread` and no pause
- JPL-AC8 (JPL-B10): The brief of the code gate's judge tells it to open with the read tool, before it ends its answer with a grade that rests on it, each place within the budget of its kind that the evidence marks for the judge, or marks for a reader and gives no result, and a fixture run whose scripted judge grades PARTIAL, marked unread, a place marked for it that it did not open, ends in the pause `unread_place` after one re-read, as [JUO-B5](../../../tempergraph/docs/specs/judge-unopened-places.spec.md) says
- JPL-AC9 (JPL-B11): The brief of the code gate's judge tells it to grade UNVERIFIABLE, naming the place and its reason, a criterion that rests on a place beyond the budget with no reader's result or on related specs the evidence says it left out, and never to mark them unread, and the judge's input of a fixture run whose reader of a place beyond the budget timed out names that place with the reason `timed_out`
- JPL-AC10 (JPL-B12): The code check of a fixture change that has a place and a related spec whose touched names make its statement longer than 4,000 characters writes the places document `.tempergraph/places/code.md` with, for that spec, the id, the lines and the touched names of each behaviour it lists and with the whole statement of every other related spec whose statement the evidence gives, and the code check of a fixture change with no place writes no places document
- JPL-AC11 (JPL-B13): The brief of the code gate's judge names `.tempergraph/places/code.md` as the file that keeps the whole statement of each related spec, tells the judge to open it when the evidence it reads holds the marker of omitted characters or a statement that gives a number of names in place of its names, and tells it to grade `ts-code-related` for each related spec from the whole statement and never from a cut one, and the prompt of the judge in a fixture run holds that text
- JPL-AC12 (JPL-B14): The brief of the code gate's judge tells it to open each behaviour that the whole statement of a related spec lists, to read besides them each other behaviour of that spec that concerns the changed code, and says that its reading of a related spec the check does not settle is not limited to the listed behaviours, and the prompt of the judge in a fixture run holds that text
