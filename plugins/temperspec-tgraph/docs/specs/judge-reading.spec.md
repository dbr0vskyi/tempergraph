# Judge reading

## Purpose

What each judge of the temperspec workflow is told to read and to cite before it grades. The code gate hands its judge the list of changed source files and a reading budget sized to the change, so that the judge reads the code before it grades alignment ([code](code.spec.md)); every judge is asked for the line behind a MET, so that a grade rests on a file it read and not on search fragments. A grade that fails for want of a reading is marked and never graded UNMET, and an UNMET grade names where the defect is, so that a step is not sent back for what its judge did not open. The judge of the code gate, the outcome judge and the judge of the review gate are also told when to state that a criterion cannot be met as written, and that the statement changes no grade. The judge of the review gate grades one criterion, whether the findings document records for each acceptance criterion of the task the file and line where the review examined it ([review findings](review-findings.spec.md)), and is asked nothing of blocking findings or of the step the run goes back to ([review blockers](review-verdict.spec.md)); no case holds a label of a person for that criterion, so the judge is unscored until a person labels cases and scores it, outside a run. The judge of the code gate is also handed the base-proof line of the code check and told that it is a fact of the check, that a file it counts not verified is left to the landing review and lowers no grade, and that it advises no base run inside the run. The owner who reads an escalation and the maintainers of the judge briefs depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `../../../tempergraph/docs/specs/judge-and-verdict.spec.md`: how a judge marks a grade that rests on a place it did not open (JDG-B16), when the engine re-reads a marked judgement (JDG-B17) and the verdict that a failing grade derives (JDG-B13)
- `../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md`: the statement a judge may put in a criterion's row and the grade it leaves as it is (CNM-B1, CNM-B4)
- `gap-finding-check.spec.md`: what the check of a gap's reading settles before its judge (GFC-B2 to GFC-B6)
- `judge-places.spec.md`: the places that the code gate's evidence gives as settled by the check or as read by a reader (JPL-B8, JPL-B9)
- `outcome-gate.spec.md`: the facts no step can change that pause the outcome gate (OGT-B13)
- `proving-tests-at-the-base.spec.md`: the `Base proof:` line of the code check's evidence, a file counted `not verified` in it (PTB-B21) and the landing review that its proof is left to (PTB-B8)
- `regeneration.spec.md`: which changed files were written by the regeneration unit alone (RGN-B13)
- `review-findings.spec.md`: the section `Examined` of the findings document (RVF-B9)
- `review-verdict.spec.md`: who decides whether a blocking finding remains (RBV-B4)

## Does not own

- What the judge opens of the files of rows, the tests and the related specs that the evidence lists as places, and the reader's result that stands for a reading of a place: `judge-places.spec.md`

## Behaviours

### JRD-B1 Every changed source file is listed

WHEN the code gate hands its judge the check evidence of a change THE code gate SHALL list every source file the change touched (any file other than a Markdown document and any file that [RGN-B13](regeneration.spec.md) leaves out of the changed paths) with the lines it changed (lines added plus lines removed since the run's base), the file with the most changed lines first.

- GIVEN a change that touches source files of 120, 80 and 30 changed lines, one Markdown document and one file that only the regeneration unit's commit changed WHEN the code gate hands its judge the check evidence THEN the evidence lists the three source files in the order of 120, 80 and 30 lines, each with its count, and does not list the document or the file the regeneration wrote
- GIVEN a change that touches 40 source files WHEN the judge's prompt is built THEN the prompt names all 40 files
- GIVEN a change that touches only Markdown documents WHEN the code gate hands its judge the check evidence THEN the evidence says the change has no source file

### JRD-B2 The reading budget grows with the change

WHEN the code gate hands its judge the check evidence of a change THE code gate SHALL state a reading budget of one source file to read for every 50 changed source lines, rounded up, within a floor of 10 files and a ceiling of 50.

- GIVEN a change of 2,100 changed source lines WHEN the code gate hands its judge the check evidence THEN the evidence states 2,100 changed source lines and a reading budget of 42 files
- GIVEN a change of 2,101 changed source lines WHEN the code gate hands its judge the check evidence THEN the reading budget is 43 files
- GIVEN a change of 120 changed source lines WHEN the code gate hands its judge the check evidence THEN the reading budget is 10 files
- GIVEN a change of 5,000 changed source lines WHEN the code gate hands its judge the check evidence THEN the reading budget is 50 files

### JRD-B3 The judge reads the listed files before it grades alignment

WHEN the code gate briefs its judge THE code gate SHALL tell the judge to read each source file the evidence lists (the file itself, not only search results from it), in the listed order, up to the reading budget, before it grades an alignment criterion.

- GIVEN a change that touches 12 source files and a reading budget of 12 files WHEN the judge reads its brief and the evidence THEN they tell it to read all 12 files, the file with the most changed lines first, before it grades `ts-code-aligned` or `ts-code-related`
- GIVEN a change that touches 80 source files and a reading budget of 10 files WHEN the judge reads its brief and the evidence THEN they tell it to read the first 10 files of the list before it grades `ts-code-aligned` or `ts-code-related`

### JRD-B4 A file left unread is named, and nothing rests on it

WHEN the evidence lists more source files than the reading budget covers THE code gate SHALL tell its judge to grade UNVERIFIABLE, naming the files it did not read, any alignment criterion that rests on one of them.

- GIVEN a change that touches 80 source files and a reading budget of 10 files WHEN the judge has read the first 10 files of the list THEN its brief has told it to grade UNVERIFIABLE, naming the 70 files it did not read, an alignment criterion whose result depends on one of them
- GIVEN the same change WHEN the judge grades an alignment criterion that rests only on files it read THEN the unread files do not limit that grade

### JRD-B5 A MET carries its quoted line

WHEN a judge of the workflow is briefed THE workflow SHALL ask the judge to quote, behind every criterion it grades MET, the line it relied on, with its path and line number.

- GIVEN the brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge WHEN each text is read THEN each asks the judge to quote the line, with its path and line number, behind every MET

### JRD-B6 Search lines alone are PARTIAL

WHEN a judge of the workflow is briefed THE workflow SHALL tell the judge to grade a criterion PARTIAL, not MET, when the only evidence it saw for the criterion is lines printed by a search.

- GIVEN the brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge WHEN each text is read THEN each tells the judge to grade PARTIAL, not MET, a criterion whose only evidence is lines a search printed
- GIVEN a judge that found a line with a search and then read the file around that line WHEN it grades the criterion MET THEN it quotes that line from the file it read

### JRD-B7 A criterion the check verified is graded from its finding

WHEN a judge of the workflow is briefed THE workflow SHALL tell the judge to grade a criterion the gate's check verified from the check's finding, quoting that finding as the line behind its MET, and never to grade it UNVERIFIABLE because the judge cannot run the check.

- GIVEN the brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge WHEN each text is read THEN each says that a check-verified criterion is graded from the check's finding and is not UNVERIFIABLE for want of running it

### JRD-B8 A file a row names is opened before the row is graded

WHEN a judge of the workflow is briefed THE workflow SHALL tell the judge to open with the read tool the file that a row or a criterion names before it grades that row or criterion, unless the code gate's evidence gives the place as settled by the check or as read by a reader ([JPL-B8](judge-places.spec.md), [JPL-B9](judge-places.spec.md)), and that lines a search printed are not a reading of the file.

- GIVEN the brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge WHEN each text is read THEN each tells the judge to open with the read tool the file a row or a criterion names before grading it, and says that lines a search printed are not a reading of that file

### JRD-B9 A grade that fails for want of a reading is marked

WHEN a judge of the workflow is briefed THE workflow SHALL tell the judge to mark, as [JDG-B16](../../../tempergraph/docs/specs/judge-and-verdict.spec.md) says, a grade that fails only because the judge did not open a place it could open, with the path and lines to open as the finding's `fix`, and, for the code gate's judge, never to mark a file that the reading budget leaves unread (JRD-B4).

- GIVEN the brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge WHEN each text is read THEN each tells the judge to mark a grade that fails only for want of a reading, with the path and lines to open as its `fix`
- GIVEN the brief of the code gate's judge WHEN it is read THEN it tells the judge to grade a file beyond the reading budget UNVERIFIABLE, naming the file, and not to mark it

### JRD-B10 An UNMET grade names where the defect is

WHEN a judge of the workflow is briefed THE workflow SHALL tell the judge to grade a criterion UNMET only when the finding's `place` names where in the work under review the defect is, as a path with its lines or as a part of a document.

- GIVEN the brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge WHEN each text is read THEN each tells the judge to grade UNMET only a criterion whose finding names in `place` where in the work under review the defect is
- GIVEN a judge that opened a document and found that a part it must hold is missing WHEN it grades the criterion UNMET as its brief tells it THEN the finding's `place` names the document and the part where the missing text belongs
- GIVEN a judge that can name no place of the work under review where a criterion fails WHEN it grades that criterion THEN the grade is not UNMET

### JRD-B11 A grade that rests on what the judge did not open or could not tell is not UNMET

WHEN a judge of the workflow is briefed THE workflow SHALL tell the judge to grade PARTIAL or UNVERIFIABLE, and never UNMET, a criterion that is not MET only because the judge did not open a place it could open or could not tell what a place holds.

- GIVEN the brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge WHEN each text is read THEN each tells the judge to grade PARTIAL or UNVERIFIABLE, never UNMET, a criterion that is not MET only because the judge did not open a place or could not tell what it holds
- GIVEN the same texts WHEN each is read THEN each leaves UNMET to a criterion whose defect the judge saw in a place it opened, as JRD-B10 says

### JRD-B12 One unopened place marks every grade that rests on it

WHEN a judge of the workflow is briefed THE workflow SHALL tell the judge, when one place it did not open decides the grades of two or more criteria, to mark each of those grades with the path and lines of that place, so that no failing grade that rests on the place is left unmarked.

- GIVEN the brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge WHEN each text is read THEN each tells the judge to mark every grade that rests on one place it did not open, each with that place's path and lines as its `fix`
- GIVEN two blocking criteria whose grades both rest on one file the judge did not open WHEN the judge follows its brief THEN it marks both grades with that file's path and lines, and the engine re-reads the judgement once ([JDG-B17](../../../tempergraph/docs/specs/judge-and-verdict.spec.md))
- GIVEN two blocking criteria of which one rests on a file the judge did not open and the other on a file it opened and found a defect in WHEN the judge follows its brief THEN it marks the first grade with the unopened file's path and lines and grades the second UNMET, naming the place of its defect

### JRD-B13 A statement that a criterion cannot be met is for a fact no step can change

WHEN the judge of the code gate, the outcome judge or the judge of the review gate is briefed THE workflow SHALL tell the judge to state, with the fact, that a criterion it found cannot be met as written only when a fact that no output of any step of the run can change keeps the criterion from being met as it is stated, and never for a defect a step could fix or for a place the judge did not open.

- GIVEN the briefs of the judges of the code gate and of the review gate and the stance of the outcome judge WHEN each text is read THEN each tells the judge to state that a criterion cannot be met as written ([CNM-B1](../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md)), with the fact, only for a fact no output of any step of the run can change, such as a spec that the base branch changed after the run started ([OGT-B13](outcome-gate.spec.md))
- GIVEN the same texts WHEN each is read THEN each tells the judge to grade a defect that a step could fix UNMET with the place of the defect, as JRD-B10 says, and not to state it
- GIVEN the same texts WHEN each is read THEN each tells the judge to mark a grade that rests on a place it did not open, as JRD-B9 and JRD-B11 say, and not to state it

### JRD-B14 A statement changes no grade

WHEN the judge of the code gate, the outcome judge or the judge of the review gate is briefed THE workflow SHALL tell the judge to grade each criterion as it would without a statement that a criterion cannot be met as written ([CNM-B4](../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md)).

- GIVEN the briefs of the judges of the code gate and of the review gate and the stance of the outcome judge WHEN each text is read THEN each tells the judge that a statement changes no grade and that a defect it found is graded UNMET with its place beside the statement

### JRD-B16 The code gate hands its judge the base-proof line

WHEN the code gate hands its judge the check evidence of a run whose code check asked for base runs THE code gate SHALL include in that evidence the `Base proof:` line of the code check ([PTB-B21](proving-tests-at-the-base.spec.md)), as the code check gave it.

- GIVEN a code check whose evidence holds `Base proof: 1 fail without the change, 0 pass, 1 not verified` WHEN the code gate hands its judge the check evidence THEN the evidence holds that line
- GIVEN a run whose code check asked for no base run WHEN the code gate hands its judge the check evidence THEN the evidence holds no `Base proof:` line

### JRD-B17 A base-proof line is a fact of the check

WHEN the judge of the code gate is briefed THE workflow SHALL tell the judge that a `Base proof:` line of its check evidence states what the base runs of the code check showed, a fact of the check and not a `maybe` finding, and that a proving test file counted `not verified` has no base run that shows it fails without the change.

- GIVEN the brief of the judge of the code gate WHEN it is read THEN it tells the judge that a `Base proof:` line is a fact of the check and not a `maybe` finding, and that a file counted `not verified` has no base run showing that it fails without the change
- GIVEN the same brief WHEN it is read THEN it says that a pass of `ts-code-without` does not show that a file counted `not verified` fails without the change

### JRD-B18 A file counted not verified is left to the landing review and lowers no grade

WHEN the judge of the code gate is briefed THE workflow SHALL tell the judge that a proving test file its check evidence counts `not verified` is left to the landing review ([PTB-B8](proving-tests-at-the-base.spec.md)) and lowers no grade of `ts-code-without`, which the judge takes from the check's result (JRD-B7).

- GIVEN the brief of the judge of the code gate WHEN it is read THEN it tells the judge that a file counted `not verified` is left to the landing review and lowers no grade of `ts-code-without`
- GIVEN the same brief WHEN it is read THEN it tells the judge to take the grade of `ts-code-without` from the check's result

### JRD-B19 The judge advises no base run inside the run

WHEN the judge of the code gate is briefed THE workflow SHALL tell the judge to advise no base run of a proving test file inside the run.

- GIVEN the brief of the judge of the code gate WHEN it is read THEN it tells the judge to advise no base run of a proving test file inside the run
- GIVEN a fixture run whose code check counts one file `not verified` WHEN the judge's input is read THEN it holds the file in the `Base proof:` line and no sentence that advises a base run inside the run

### JRD-B20 The judge of the review gate grades the record of what was examined

WHEN the judge of the review gate is briefed THE workflow SHALL tell it to read the section `Examined` of the findings document ([RVF-B9](review-findings.spec.md)) against the task's numbered acceptance criteria and to grade `ts-rev-examined` MET only when each criterion has an item that names a file and a line holding what the criterion is about and says what the reader read there, PARTIAL when some criteria have such an item and others have none, and UNMET when none has.

- GIVEN the brief of the judge of the review gate WHEN it is read THEN it tells the judge to grade `ts-rev-examined` MET only when each numbered acceptance criterion has an item of `Examined` that names a file and a line holding what the criterion is about and says what the reader read there
- GIVEN the same brief WHEN it is read THEN it tells the judge to grade the criterion PARTIAL when some criteria have such an item and others have none, and UNMET when none has
- GIVEN a findings document with no section `Examined` WHEN the judge follows its brief THEN it grades `ts-rev-examined` UNMET and names the document and the section that is missing as the `place`

### JRD-B21 The judge opens the file of each item before it counts the item

WHEN the judge of the review gate is briefed THE workflow SHALL tell it to open with the read tool the file that an item of `Examined` names before it counts the item toward `ts-rev-examined`, and to count no item whose file it cannot open.

- GIVEN the brief of the judge of the review gate WHEN it is read THEN it tells the judge to open the file of each item of `Examined` with the read tool before it counts the item
- GIVEN an item that names a file the judge cannot open WHEN the judge follows its brief THEN it counts no such item, so that a criterion whose only item it is has none

### JRD-B22 The judge of the review gate is asked nothing of blocking findings or of a step

WHEN the judge of the review gate is briefed THE workflow SHALL ask it to grade no criterion about blocking findings, which the verdict unit decides ([RBV-B4](review-verdict.spec.md)), and to name no step the run goes back to.

- GIVEN the brief of the judge of the review gate WHEN it is read THEN it holds no instruction to grade `ts-rev-blockers`, to list blocking findings or to name a step
- GIVEN the same brief WHEN it is read THEN it tells the judge that `ts-rev-examined` is the criterion it grades from the findings document and that it takes each criterion the check verified from the check's finding, as JRD-B7 says

### JRD-B23 The judge of a gap's reading is told what the check settled

WHEN the judge of the reading of a gap is briefed THE workflow SHALL tell it that the check has settled that each cited file exists, that each cited range and id is in its file and that no existing file is listed as not read (GFC-B2 to GFC-B6), and that it decides whether the cited lines say what the finding claims and whether the finding answers the gap.

- GIVEN the brief of the judge of the reading of a gap WHEN it is read THEN it says that the check has settled the existence of each cited file, the range and the ids of each citation and the unread places that could be opened
- GIVEN the same brief WHEN it is read THEN it says that the judge decides whether the cited lines say what the finding claims and whether the finding answers the gap, and keeps the instruction to mark a grade that fails only for a place the judge did not open (JRD-B9)

### JRD-B24 The judge counts the edited specs and listed files it has read before it answers

WHEN the code gate briefs its judge THE code gate SHALL tell the judge, before it ends its answer, to count how many of the edited specs and of the listed source files up to the reading budget it has read, a reader's result that the judge holds for a listed source file counting as a reading of that file ([JPL-B9](judge-places.spec.md)), and to read each one it has not read.

- GIVEN the brief of the code gate's judge WHEN it is read THEN it gives the reason for the count: a PARTIAL for a file the judge did not read sends the code step back, or the run into a pause, with nothing for the step to repair ([JDG-B13](../../../tempergraph/docs/specs/judge-and-verdict.spec.md))
- GIVEN 2 edited specs, a change that touches 80 source files with a reading budget of 10 files, and a judge that has read 1 of the specs and 9 of the first 10 files WHEN it follows its brief THEN it reads the other spec and the tenth file before it ends its answer, counts none of the other 70 files, and grades a criterion that rests on one of them as JRD-B4 says
- GIVEN, in the rare case that a listed file within the reading budget is also a place that a reader read, a file whose reader's result the judge's input holds, and another within it of which the judge saw only lines a search printed WHEN the judge counts what it has read THEN it counts the first as read and not the second (JPL-B9, JRD-B8)

## Acceptance criteria

- JRD-AC1 (JRD-B1): The check evidence of the code gate for a change that touches source files of 120, 80 and 30 changed lines, one Markdown document and one file that only the regeneration unit's commit changed lists exactly the three source files, in the order of 120, 80 and 30 lines, each with its count, and states 230 changed source lines
- JRD-AC2 (JRD-B1): The judge's prompt for a change that touches 40 source files names all 40
- JRD-AC3 (JRD-B2): The check evidence for changes of 120, 2,100, 2,101 and 5,000 changed source lines states reading budgets of 10, 42, 43 and 50 files
- JRD-AC4 (JRD-B3): The code judge's brief tells the judge to read each source file the evidence lists (the file itself, not only search results from it), up to the reading budget, before it grades `ts-code-aligned` or `ts-code-related`
- JRD-AC5 (JRD-B4): The code judge's brief tells the judge to grade UNVERIFIABLE, naming the files it did not read, an alignment criterion that rests on a listed file beyond the reading budget
- JRD-AC6 (JRD-B5): The brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge asks for the quoted line, with its path and line number, behind every MET
- JRD-AC7 (JRD-B6): The brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge tells the judge to grade PARTIAL, not MET, a criterion whose only evidence is lines a search printed
- JRD-AC8 (JRD-B7): The brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge says that a criterion the gate's check verified is graded from the check's finding, quoted as the line behind its MET, and never UNVERIFIABLE because the judge cannot run the check
- JRD-AC9 (JRD-B8): The brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge tells the judge to open with the read tool the file that a row or a criterion names before it grades that row or criterion, and says that lines a search printed are not a reading of the file
- JRD-AC10 (JRD-B9): The brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge tells the judge to mark a grade that fails only because the judge did not open a place it could open, with the path and lines to open as the finding's `fix`, and the brief of the code gate's judge tells it not to mark a file the reading budget leaves unread
- JRD-AC11 (JRD-B10): The brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge tells the judge to grade a criterion UNMET only when the finding's `place` names where in the work under review the defect is, as a path with its lines or as a part of a document
- JRD-AC12 (JRD-B11): The brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge tells the judge to grade PARTIAL or UNVERIFIABLE, and never UNMET, a criterion that is not MET only because the judge did not open a place it could open or could not tell what a place holds
- JRD-AC13 (JRD-B12): The brief of each step judge, the judges of reading sessions included, and the stance of the outcome judge tells the judge to mark every grade that rests on one place it did not open, each with that place's path and lines as its `fix`
- JRD-AC14 (JRD-B12): In a stand-in run of the package whose judge answers two blocking criteria of a gate PARTIAL, each marked `unread` with the path and lines of the same file, the judgement is re-read once and, when the re-read grades both MET, the step is not retried
- JRD-AC15 (JRD-B13): The briefs of the judges of the code gate and of the review gate and the stance of the outcome judge each tell the judge to state that a criterion cannot be met as written, with the fact, only for a fact no output of any step of the run can change, and never for a defect a step could fix or for a place the judge did not open
- JRD-AC16 (JRD-B14): The same three texts each tell the judge that a statement changes no grade and that a defect it found is graded UNMET with its place
- JRD-AC18 (JRD-B16): The check evidence that the code gate hands its judge in a fixture run whose code check asked for base runs holds the `Base proof:` line of the code check as the code check gave it, and holds none in a fixture run whose code check asked for no base run
- JRD-AC19 (JRD-B17): The brief of the judge of the code gate tells the judge that a `Base proof:` line of the check evidence is a fact of the check and not a `maybe` finding, that a proving test file counted `not verified` has no base run showing that it fails without the change, and that a pass of `ts-code-without` does not show it
- JRD-AC20 (JRD-B18): The brief of the judge of the code gate tells the judge that a proving test file the check evidence counts `not verified` is left to the landing review and lowers no grade of `ts-code-without`, and that the judge takes that grade from the check's result
- JRD-AC21 (JRD-B19): The brief of the judge of the code gate tells the judge to advise no base run of a proving test file inside the run, and the judge's input of a fixture run whose code check counts a file `not verified` holds the file in the `Base proof:` line and no sentence that advises a base run inside the run
- JRD-AC22 (JRD-B20): The brief of the judge of the review gate tells the judge to read the section `Examined` against the task's numbered acceptance criteria and to grade `ts-rev-examined` MET only when each criterion has an item that names a file and a line holding what the criterion is about and says what the reader read there, PARTIAL when some have and others have none and UNMET when none has, and the scale that the criterion declares gives the same three meanings
- JRD-AC23 (JRD-B21): The brief of the judge of the review gate tells the judge to open with the read tool the file that each item of `Examined` names before it counts the item, and to count no item whose file it cannot open
- JRD-AC24 (JRD-B22): The brief of the judge of the review gate holds no instruction to grade `ts-rev-blockers`, to list blocking findings or to name a step, and tells the judge to take each criterion the check verified from the check's finding
- JRD-AC25 (JRD-B23): The brief that the judge of the reading of a gap is given in a fixture run tells the judge that the check has settled the existence of each cited file, the range and the ids of each citation and the unread places that could be opened, and that the judge decides whether the cited lines say what the finding claims and whether the finding answers the gap
- JRD-AC26 (JRD-B24): The brief of the code gate's judge tells the judge, before it ends its answer, to count how many of the edited specs and of the listed source files up to the reading budget it has read, to count a reader's result it holds for a listed source file as reading that file and to read each one it has not read, and gives the reason that a PARTIAL for a file the judge did not read sends the code step back, or the run into a pause, with nothing for the step to repair, and the prompt of the judge in a fixture run holds that text
