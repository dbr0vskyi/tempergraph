# Judge places

## Purpose

What the evidence of the code gate gives its judge for the places a grade rests on besides the changed source files, so that no blocking grade rests only on a place that nobody opened. A *place* is a file that a task row names ([PRW-B1](plan-rows.spec.md)), a test that the evidence lists under `Criterion tests` ([CRT-B7](criterion-tests.spec.md)) or a related spec whose statement says that it names a file, module or identifier the run touched ([FSI-B11](file-spec-index.spec.md)); a related spec whose statement says that it names none is *settled by the check* and is no place. Each place has a *name*, a path and the lines to open, and belongs to one of three *kinds*: files of rows, tests and related specs. The *budget* of a kind is the number of its first places, in the kind's order, that lie within it; the other places of the kind lie *beyond the budget*. A *reader* is a read-only session of the gate that reads one place before the judge starts and reports what it read ([RDR-B1](../../../tempergraph/docs/specs/gate-readers.spec.md)). The judge of the code gate, the owner who reads its escalation and the maintainers of its brief depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `plan-rows.spec.md`: the task row and its file (PRW-B1)
- `criterion-tests.spec.md`: the tests that the evidence lists under `Criterion tests` (CRT-B7)
- `file-spec-index.spec.md`: the statement of each related spec and the count of those left out (FSI-B11, FSI-B12)
- `judge-reading.spec.md`: the changed source files and their budget (JRD-B1, JRD-B2), the grade of a file beyond it (JRD-B4), the check's finding as the line behind a grade (JRD-B7) and the mark of a place the judge did not open (JRD-B9)
- `../../../tempergraph/docs/specs/gate-readers.spec.md`: a gate's readers, the order of their sessions and the judge's, what a reader is given, the results and the reasons an item was not read, and the verdict that no reader changes (RDR-B1, RDR-B5, RDR-B8, RDR-B10, RDR-B12, RDR-B13)
- `../../../tempergraph/docs/specs/judge-unopened-places.spec.md`: the pause when every failing blocker rests on a place the judge did not open (JUO-B5)
- `../../../tempergraph/docs/specs/judge-and-verdict.spec.md`: a blocker graded UNVERIFIABLE is an unresolved gap (JDG-B13)

## Does not own

- The list of changed source files, their reading budget and the grade of a source file beyond it: `judge-reading.spec.md`
- What the statement of a related spec holds and the count of related specs left out: `file-spec-index.spec.md`
- The order of a gate's readers and its judge, the heading and the reasons of the results, and the verdict that a reader neither passes nor fails: `../../../tempergraph/docs/specs/gate-readers.spec.md`
- The pause for a failing blocker that rests on a place the judge did not open, and its one re-read: `../../../tempergraph/docs/specs/judge-unopened-places.spec.md`

## Behaviours

### JPL-B1 The judge is given each place with its name, path and lines

WHEN the code gate hands its judge the check evidence of a change THE code gate SHALL give the judge, with that evidence, each place of the change, kind by kind with the places of a kind in an order that is stated, each with its name, its path and the lines to open.

- GIVEN a change with 14 files that task rows name ([PRW-B1](plan-rows.spec.md)), 9 tests listed under `Criterion tests` ([CRT-B7](criterion-tests.spec.md)) and 12 related specs of which 6 name a touched file WHEN the code gate hands its judge the check evidence THEN the judge is given 14 places of files of rows, 9 of tests and 6 of related specs, each with a name, its path and the lines to open
- GIVEN a related spec whose statement ([FSI-B11](file-spec-index.spec.md)) says that it names no file, module or identifier the run touched WHEN the places are built THEN the judge is given no place for that spec
- GIVEN a change with no file that a task row names, no test under `Criterion tests` and no related spec that names a touched file, module or identifier WHEN the places are built THEN the judge is told that the change has no place

### JPL-B2 The evidence states a budget for each kind

WHEN the code gate hands its judge the check evidence of a change THE code gate SHALL state, for each kind of place, a budget of one place for every stated number of changed source lines, rounded up, within a stated floor and a stated ceiling.

- GIVEN a stated rule of one place for every 100 changed source lines, within a floor of 5 and a ceiling of 30, and a change of 620 changed source lines WHEN the code gate hands its judge the check evidence THEN the evidence states a budget of 7 places for each kind
- GIVEN the same rule and changes of 120 and of 5,000 changed source lines WHEN the code gate hands its judge the check evidence THEN the budgets it states are 5 and 30
- GIVEN a change whose changed source lines are not counted WHEN the code gate hands its judge the check evidence THEN the evidence says why and states the floor as the budget of each kind

### JPL-B3 The evidence marks who reads each place

WHEN the code gate hands its judge the check evidence of a change THE code gate SHALL mark for a reader each place that lies beyond the budget of its kind and each place that is a related spec, taking them in the order of the evidence up to the number of places that the gate's readers take, mark for nobody each place beyond the budget that gets no reader, and mark every other place for the judge.

- GIVEN 14 places of files of rows with a budget of 10, 6 places of related specs with a budget of 8, 9 places of tests with a budget of 10 and readers that take 20 places WHEN the evidence is built THEN the last 4 places of files of rows and the 6 places of related specs are marked for a reader and every other place for the judge
- GIVEN 25 places beyond the budgets of their kinds and readers that take 20 places WHEN the evidence is built THEN the first 20 in the order of the evidence are marked for a reader and the other 5 for nobody
- GIVEN a test that lies within the budget of tests WHEN the evidence is built THEN it is marked for the judge

### JPL-B4 Each place marked for a reader has a reader of its own

WHEN the code gate's readers are due THE code gate SHALL start one read-only session for each place marked for a reader and none for any other place, before its judge's session ([RDR-B5](../../../tempergraph/docs/specs/gate-readers.spec.md)).

- GIVEN three places marked for a reader WHEN the readers are due THEN three read-only sessions start, and the judge's session starts after the third has ended
- GIVEN no place marked for a reader WHEN the readers are due THEN no session of a reader starts and the judge's input holds no `Reader results`

### JPL-B5 A reader is given its place and what to compare there

WHEN a reader starts for a place THE code gate SHALL give it, as [RDR-B8](../../../tempergraph/docs/specs/gate-readers.spec.md) says a reader is given its place, the place's path and the lines to open and, for a file of a row, the row's text, for a test, the ids of the criteria it carries, and for a related spec, the ids of the behaviours that name a touched file, module or identifier with the touched names they hold.

- GIVEN a related spec whose statement says that one of its behaviours names the touched file `src/a.py` WHEN the reader of that spec starts THEN its prompt holds the spec's path, the lines and the id of that behaviour, and `src/a.py`
- GIVEN a place that is a file of a row WHEN its reader starts THEN its prompt holds the file's path, the lines that the change touched in it and the row's text
- GIVEN a place that is a test that carries two criteria WHEN its reader starts THEN its prompt holds the test's path, its lines and the ids of the two criteria

### JPL-B6 A reader is asked to report what it read and to grade nothing

WHEN a reader starts for a place THE code gate SHALL ask it, in the instruction of the gate's readers, to report what it read at the lines it was given, with the numbers of the lines it read, and to state no grade.

- GIVEN the instruction of the gate's readers WHEN it is read THEN it asks for what the reader read at the lines given, with line numbers, and asks for no grade
- GIVEN a reader whose report states a grade WHEN the gate decides THEN the verdict comes from the judge's judgement alone ([RDR-B13](../../../tempergraph/docs/specs/gate-readers.spec.md))

### JPL-B7 A reader's result is given under its place's name

WHEN the readers of the code gate have ended THE code gate SHALL give its judge, under the name that the evidence lists for each place, the result of the place's reader or the reason that the place was not read ([RDR-B10](../../../tempergraph/docs/specs/gate-readers.spec.md), [RDR-B12](../../../tempergraph/docs/specs/gate-readers.spec.md)).

- GIVEN three places named `a`, `b` and `c` marked for a reader WHEN the readers have ended THEN the judge's input holds under `Reader results` three results, each under its place's name
- GIVEN a reader of the place `b` that timed out WHEN the judge's input is built THEN `b` is named with the reason `timed_out` and the results of the other two places stand

### JPL-B8 A related spec that the check states names nothing is graded from the statement

WHEN the statement of a related spec says that it names no file, module or identifier the run touched THE code gate SHALL tell its judge to grade `ts-code-related` for that spec from the statement, quoting it as the line behind the grade, as [JRD-B7](judge-reading.spec.md) says of a finding of the check, and neither to open the spec to find that out nor to mark it unread.

- GIVEN the brief of the code gate's judge WHEN it is read THEN it tells the judge to grade `ts-code-related` for a related spec that the evidence states names nothing from that statement, quoting it, and neither to open the spec nor to mark it unread
- GIVEN a judge that opens the behaviours listed for each related spec that names a touched file and grades `ts-code-related` MET quoting the statement for each other related spec WHEN the gate decides THEN no grade is marked unread, no judge session re-reads and the gate does not pause

### JPL-B9 A place that a reader read is graded from the reader's result

WHEN the judge's input holds a reader's result for a place THE code gate SHALL tell its judge to take that result as its reading of the place, quoting the line it relied on, to open the place itself only when it doubts the report, and never to mark the place unread.

- GIVEN the brief of the code gate's judge WHEN it is read THEN it tells the judge not to open a place whose reader result it holds unless it doubts the report, and, when it doubts, to open the place
- GIVEN a judge that grades `ts-code-tests` MET quoting a line of a reader's report on a test and opens no file of that test WHEN the gate decides THEN no grade is marked unread and the gate does not pause

### JPL-B10 A place marked for the judge is opened before a grade rests on it

WHEN the evidence marks a place for the judge, or marks it for a reader and the judge's input holds no result for it, and the place lies within the budget of its kind THE code gate SHALL tell its judge to open it with the read tool before it ends its answer with a grade that rests on it.

- GIVEN a test marked for the judge WHEN the judge follows its brief THEN it opens the test with the read tool before it grades `ts-code-tests`
- GIVEN a related spec within the budget of related specs, marked for a reader whose reader timed out WHEN the judge follows its brief THEN it opens the spec itself before it grades `ts-code-related`
- GIVEN a judge whose only failing grade is PARTIAL, marked unread, for a place marked for the judge that it did not open, and a re-read in which that grade is marked unread as well WHEN the verdict is derived THEN the run pauses with the reason `unread_place` as [JUO-B5](../../../tempergraph/docs/specs/judge-unopened-places.spec.md) says

### JPL-B11 A place that nobody read is named and nothing rests on it

WHEN a place beyond the budget of its kind has no reader's result in the judge's input, or the evidence says that it left out related specs, THE code gate SHALL tell its judge to grade UNVERIFIABLE, as [JRD-B4](judge-reading.spec.md) says of a source file and [JDG-B13](../../../tempergraph/docs/specs/judge-and-verdict.spec.md) reads it, naming the place and its reason or the number left out, any criterion that rests on them, and never to mark them unread.

- GIVEN a test beyond the budget of tests that the evidence marks for nobody, or whose reader timed out WHEN the judge follows its brief THEN it grades UNVERIFIABLE a criterion that rests only on that test, naming the test and its reason, and does not mark the test unread
- GIVEN evidence that says 5 related specs were left out WHEN the judge follows its brief THEN it grades UNVERIFIABLE `ts-code-related`, naming the number 5, unless it names the place of a defect it found
- GIVEN a criterion that rests only on places that have a reader's result or that the judge opened WHEN the judge grades it THEN the places that nobody read do not limit that grade

## Acceptance criteria

- JPL-AC1 (JPL-B1): In a fixture run of the package through its public run entry, with a scripted step answer and a scripted judge, a change with 14 files that task rows name, 9 tests under `Criterion tests` and 12 related specs of which 6 name a changed source file gives the judge's input 14, 9 and 6 places of the three kinds, each with a name, its path and the lines to open, and no place for the 6 related specs stated to name nothing
- JPL-AC2 (JPL-B2): The check evidence of fixture changes of different sizes states for each kind a budget equal to the changed source lines divided by the stated number of lines for one place, rounded up, within the stated floor and ceiling, and states the floor as the budget when the lines are not counted
- JPL-AC3 (JPL-B3): In a fixture run whose places call for more readers than the gate's readers take, the evidence marks for a reader the first places that the gate's readers take, in its own order, for nobody each other place beyond the budget of its kind, and for the judge every other place
- JPL-AC4 (JPL-B4, JPL-B7): In a fixture run with scripted reader and judge answers, three places marked for a reader start three read-only sessions before the judge's session, the judge's input holds the three results under the names of the places, a reader that times out is named under `Reader results` with the reason `timed_out`, and the verdict of the gate is the judge's alone with no retry, infra try or loop count spent by a reader ([RDR-B13](../../../tempergraph/docs/specs/gate-readers.spec.md))
- JPL-AC5 (JPL-B5, JPL-B6): The prompt of the reader of each kind of place in a fixture run holds the place's path and lines and, as its kind asks, the row's text, the ids of the criteria the test carries, or the ids of the behaviours and the touched names of the related spec, and asks for a report of what the reader read at those lines, with line numbers, and for no grade
- JPL-AC6 (JPL-B8): The brief of the code gate's judge tells it to grade `ts-code-related` for a related spec that the evidence states names nothing from that statement, quoted as the line behind the grade, and neither to open the spec nor to mark it unread, and a fixture run whose scripted judge opens the listed behaviours of the related specs that name a changed source file and grades the criterion MET quoting the statement for each other related spec ends PROCEED with no `judge_reread` and no pause
- JPL-AC7 (JPL-B9): The brief of the code gate's judge tells it to take a reader's result for a place as its reading of the place, quoting the line it relied on, to open the place itself only when it doubts the report and never to mark it unread, and a fixture run whose scripted judge grades from a reader's result and opens no file of that place ends with no `judge_reread` and no pause
- JPL-AC8 (JPL-B10): The brief of the code gate's judge tells it to open with the read tool each place that the evidence marks for it, and each place marked for a reader that has no result, before it ends its answer with a grade that rests on it, and a fixture run whose scripted judge grades PARTIAL, marked unread, a place marked for it that it did not open, ends in the pause `unread_place` after one re-read
- JPL-AC9 (JPL-B11): The brief of the code gate's judge tells it to grade UNVERIFIABLE, naming the place and its reason, a criterion that rests on a place beyond the budget with no reader's result or on related specs the evidence says it left out, and never to mark them unread, and the judge's input of a fixture run whose reader of a place beyond the budget timed out names that place with the reason `timed_out`
