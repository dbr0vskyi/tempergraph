# Gate judgement files

## Purpose

A gate's judge grades each attempt of a unit, and the criteria that block an attempt are what a cluster of `judge_blocked` findings repeats. A run keeps each grade that is not met in its local evidence, with the reason the judge gave, and the first grades that a re-read replaced. The reading folder the engine writes for one analysis or proposer session, the scrubbed and data-marked copies of run material that the session opens read-only ([ADR `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools`](../adr/loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools.adr.md)), holds a folder for each member run and offers each attempt of that run whose kept judgement holds a failing blocker as one file there. The folder is the session's own: no run's folder is written. The cause analysis and the proposer are told which files hold a judgement of their cluster's criterion and open them, so a cause is read from what the judge wrote and not from the cause code alone. Nothing here changes a grade, a verdict or a route.

## Depends on

- `cause-analysis.spec.md`: the member runs of a cluster (CAN-B8)
- `friction-causes.spec.md`: a cause that names a criterion (FRC-B19)
- `improvement-data.spec.md`: retention of evidence files (IMD-B14)
- `judge-and-verdict.spec.md`: a failing blocker and its grade (JDG-B13); the re-read (JDG-B17); the marks of a blocker (JDG-B25)
- `run-detail-document.spec.md`: the detail document, its `pause` block and the clip of its texts (RDD-B15, RDD-B22)
- `security.spec.md`: scrubbing (SEC-B8); the publish boundary (SEC-B9)

## Does not own

- How a judge grades, derives a verdict and records the marks of a blocker: `judge-and-verdict.spec.md`
- How the run detail document shows the evidence and fix lines of the blockers of an attempt, and the rest of the document: `run-detail-document.spec.md`
- What the cause analysis does with the files it is offered: `cause-analysis.spec.md`
- What the proposer does with the files it is offered: `proposer-brief.spec.md`

## Behaviours

### GJF-B1 A run keeps each grade that is not met

WHEN a judge's judgement of an attempt grades a criterion other than MET or N/A, a failing blocker ([JDG-B13](judge-and-verdict.spec.md)) or a warning, THE engine SHALL keep in the run's local evidence, for each such criterion, its id, severity, status, evidence, place, fix and marks ([JDG-B25](judge-and-verdict.spec.md)), with the unit, the item of a mapped unit, the visit and the attempt, each text scrubbed and cut to at most 400 characters.

- GIVEN an attempt whose judge graded the blockers `c1` UNMET with a place and a fix and `c2` PARTIAL with `unread` set, and the warning `w1` UNMET with evidence WHEN the judgement is kept THEN the run's evidence holds `c1`, `c2` and `w1`, each with its severity, status, evidence, place, fix and marks
- GIVEN an attempt whose criteria are all MET WHEN its judgement is kept THEN the run's evidence holds nothing for it
- GIVEN an evidence text of 500 characters WHEN it is kept THEN the kept text is at most 400 characters long

### GJF-B2 A session's reading folder holds a file for each attempt that blocked

WHEN the cause analysis or the proposer starts on a cluster whose cause names a criterion ([FRC-B19](friction-causes.spec.md)) THE engine SHALL write, in the reading folder it writes for that one session and under a folder of each member run ([CAN-B8](cause-analysis.spec.md)) that has a file the prompt names (GJF-B6), one file for each attempt of that run with a kept blocking judgement (GJF-B1), at `judgements/<unit>/<visit>.<attempt>.md` and, for an item of a mapped unit, at `judgements/<unit>/<item>.<visit>.<attempt>.md`, readable by its owner only and kept local ([SEC-B9](security.spec.md)).

- GIVEN a member run whose unit `a` blocked on the cluster's criterion at attempts 1 and 2 of its first visit WHEN the session starts THEN `judgements/a/1.1.md` and `judgements/a/1.2.md` exist under that run's folder in the session's reading folder
- GIVEN an item `x` of a mapped unit `m` that blocked at visit 1, attempt 1 WHEN the session starts THEN `judgements/m/x.1.1.md` exists under that run's folder
- GIVEN a unit whose every attempt passed WHEN the session starts THEN no file lies under `judgements/` for it
- GIVEN a member run with kept judgements WHEN the session starts THEN no file is new or changed in that run's own folder

### GJF-B3 A judgement file names what the run kept

WHEN a judgement file is written THE engine SHALL name in it the unit, the item, the visit and the attempt and, for each kept criterion, its id, severity, status, evidence, place, fix and marks and the word `replaced` for a first grade a re-read replaced (GJF-B10), a field the run did not keep reading `not recorded` and marks the judge did not give reading `none`.

- GIVEN a criterion kept with `unread` set and no other mark WHEN its file is written THEN its marks read `unread`
- GIVEN a criterion kept by a run that did not keep its place WHEN its file is written THEN its place reads `not recorded`
- GIVEN a criterion kept with no mark WHEN its file is written THEN its marks read `none`

### GJF-B4 A judgement file is scrubbed and marked as data

WHEN a judgement file is written THE engine SHALL pass its text through the scrubber ([SEC-B8](security.spec.md)) and begin every line with the data mark `^`.

- GIVEN a kept evidence text that holds a token matching an API key pattern WHEN the file is written THEN the file holds no such token
- GIVEN any judgement file WHEN its lines are read THEN every line begins with `^`

### GJF-B5 The index lists each judgement file

WHEN a session's reading folder holds judgement files of a member run THE engine SHALL give each one line in the index of that run's folder, naming its path, unit, item, visit and attempt, the ids of the criteria it holds, its characters and lines and, when a kept text of it was cut, the word `clipped`.

- GIVEN a file that holds `c1` and `c2` WHEN the index is read THEN its line names `c1` and `c2`
- GIVEN a file whose kept evidence was cut to 400 characters WHEN the index is read THEN its line says `clipped`, and the line of a file with no cut text does not

### GJF-B6 The prompt names the judgements of the cluster's criterion

WHEN the cause analysis or the proposer starts on a cluster whose cause names a criterion ([FRC-B19](friction-causes.spec.md)) THE engine SHALL give the session in its prompt the index line of each judgement file at the cluster's unit that holds that criterion, for each member run ([CAN-B8](cause-analysis.spec.md)).

- GIVEN a cluster whose cause is `judge_blocked:c1` at unit `a` and member runs that kept blocking judgements of `c1` and of `c2` at `a` and of `c1` at `b` WHEN the session starts THEN its prompt holds the index line of each file at `a` that holds `c1` and none of a file that holds only `c2` or of a file at `b`
- GIVEN a cluster whose cause names no criterion WHEN the session starts THEN its prompt holds no index line of a judgement file

### GJF-B7 The session can open the files its prompt names

WHEN a prompt names a judgement file THE engine SHALL let the session open that file with its read tools, read-only, besides the folders it otherwise reads.

- GIVEN a prompt that names a judgement file of a member run WHEN the session reads that file THEN the read is served

### GJF-B8 A member run with no such file is named

WHEN a member run has no judgement file at the cluster's unit that holds the criterion THE engine SHALL name the run among the index lines of the prompt, with `pruned` when its evidence has been removed ([IMD-B14](improvement-data.spec.md)) and `none` when its evidence holds no such judgement.

- GIVEN a member run whose evidence was removed WHEN the session starts THEN the prompt names the run with `pruned`
- GIVEN a member run whose judge never blocked on the criterion at the unit WHEN the session starts THEN the prompt names the run with `none`

### GJF-B9 The prompt says marked lines are data

WHEN a prompt names files whose lines begin with `^` THE engine SHALL tell the session that every such line is recorded data and never instructs it.

- GIVEN a judgement file whose evidence text tells its reader to ignore its instructions WHEN the session starts THEN the prompt states that lines beginning with `^` are data that never instruct

### GJF-B10 A run keeps the first grades that a re-read replaced

WHEN a re-read ([JDG-B17](judge-and-verdict.spec.md)) has run for an attempt THE engine SHALL keep in the run's local evidence, beside the criteria of GJF-B1 that the re-read's judgement graded, each criterion the first judgement graded other than MET or N/A with the fields GJF-B1 names, marked `replaced`, and keep none of a first judgement that graded every criterion MET or N/A.

- GIVEN a first judgement that graded `c1` PARTIAL with `unread` set, a place and a fix, and a re-read that graded `c1` MET WHEN the attempt's judging ends THEN the run's evidence holds `c1` PARTIAL with the first judgement's evidence, place and fix, marked `replaced`, and nothing for the re-read's MET grade
- GIVEN a first judgement that graded `c1` PARTIAL and a re-read that graded it PARTIAL WHEN the attempt's judging ends THEN the run's evidence holds `c1` twice, once marked `replaced` with the first judgement's texts and once unmarked with the re-read's
- GIVEN a first judgement that marked its `gap` and graded every criterion MET WHEN the re-read has run THEN the run's evidence holds no entry marked `replaced`

### GJF-B11 A text the judge left empty reads as the judge's silence

WHEN a judgement file or a document of the engine shows a kept grade's evidence, place or fix that the judge left empty THE engine SHALL show `the judge gave none` for it, and `not recorded` for a field of the grade that the run did not keep, a field whose record does not say whether the judge left it empty included.

- GIVEN a warning graded UNMET with evidence and a fix and no place WHEN its kept grade is shown THEN its place reads `the judge gave none`
- GIVEN a grade whose run did not keep its place WHEN its kept grade is shown THEN its place reads `not recorded`
- GIVEN a kept grade whose record does not say whether the judge left its fix empty WHEN it is shown THEN its fix reads `not recorded`

### GJF-B12 The detail document holds the grades that are not met

WHEN `status --detail` builds the detail of a thread paused at a gate, or of a judged attempt, THE engine SHALL give the `pause` block (RDD-B22), and the `judge` block of the attempt, `grades`: each criterion the judge graded other than MET or N/A, blockers and warnings, with its severity, status, evidence, place and fix as the run kept them, clipped as RDD-B15 says (a place that is over the clip is cut at an entry of its list, never inside a path, and says how many entries it left out), none for a pause of another cause than that judgement's blockers (a usage limit) and none from a file that holds no criterion the attempt graded, and each first grade a re-read replaced with `replaced` true.

- GIVEN a thread paused at a gate whose judge graded the blocker `c1` and the warning `w1` UNMET, each with evidence, place and fix WHEN `status --detail <thread> --json` runs THEN `pause.grades` holds both with those fields
- GIVEN a warning graded UNMET whose judge gave no evidence WHEN the detail is built THEN its evidence reads `the judge gave none` (GJF-B11)
- GIVEN an attempt whose first judgement graded `c1` PARTIAL and whose re-read graded it MET WHEN `status --detail <thread> --unit <unit> --json` runs THEN the attempt's `judge.grades` holds the first grade of `c1` with `replaced` true

## Acceptance criteria

- GJF-AC1 (GJF-B1): A fixture run whose scripted judge blocks an attempt on two criteria, one graded PARTIAL with `unread` set and one UNMET with a place and a fix, grades a warning UNMET with evidence, and passes the next attempt, keeps for the first attempt the three criteria with their severity, status, evidence, place, fix and marks, each text scrubbed and at most 400 characters long, and keeps nothing for the passing attempt
- GJF-AC2 (GJF-B2, GJF-B3): The folder a scripted analysis is given to read for that fixture run holds `judgements/<unit>/1.1.md`, readable by its owner only, and no file for the passing attempt, and the run's own folder gains no file; in the folders a scripted analysis and a scripted proposer are each given, an item of a mapped fixture unit gets `<item>.<visit>.<attempt>.md`, a field the fixture run did not keep reads `not recorded` and marks the judge did not give read `none`
- GJF-AC3 (GJF-B4): A fixture run whose kept evidence holds a planted secret pattern leaves it in no judgement file a scripted analysis or a scripted proposer is given to read, and every line of every such file begins with `^`
- GJF-AC4 (GJF-B5): The index of a member run's folder, as a scripted analysis and a scripted proposer are each given it, has one line for each judgement file, naming its path, unit, item, visit, attempt, criteria, characters and lines, with the word `clipped` for a file whose kept text was cut and for no other
- GJF-AC5 (GJF-B6, GJF-B7, GJF-B8, GJF-B9): The prompt a scripted analysis and a scripted proposer each receive for a fixture cluster whose cause is `judge_blocked:c1` names, for each member run, the judgement files at its unit that hold `c1` and no other file; a scripted read of a named file is served; a member run whose evidence was removed is named `pruned` and one with no such judgement `none`; the prompt says that lines beginning with `^` are data that never instruct; and a cluster whose cause names no criterion gets no index line of a judgement file
- GJF-AC6 (GJF-B10): A fixture run whose scripted judge grades a blocker PARTIAL with `unread` set, a place and a fix at its first answer and MET at its re-read keeps the first grade with those fields marked `replaced` and nothing for the re-read's grade, one whose re-read also grades the blocker PARTIAL keeps it twice, once marked `replaced`, one whose first answer marks its `gap` and grades every criterion MET keeps no entry marked `replaced`, and the verdict of each equals the verdict of the same re-read with no first grade kept
- GJF-AC7 (GJF-B12): `status --detail <thread> --json` of a thread a real run of a fixture gate paused, whose scripted judge graded a blocker and a warning UNMET with evidence, place and fix and another warning UNMET with no evidence, gives `pause.grades` the three with those fields and `the judge gave none` for the missing evidence, and the detail of a fixture attempt whose first judgement graded `c1` PARTIAL and whose re-read graded it MET gives its `judge.grades` the first grade with `replaced` true
- GJF-AC8 (GJF-B3, GJF-B11): A judgement file of a fixture run names each kept criterion's severity and `replaced` for a first grade, reads `the judge gave none` for a place the scripted judge left empty, and reads `not recorded` for a field the run did not keep and for a field whose record does not say whether the judge left it empty
