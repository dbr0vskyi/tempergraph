# Judge behaviour counted from run records

## Purpose

How each judge behaves, counted from the records of the runs already made, at no model cost: for each criterion of each judged gate, how often it was graded and with which statuses, and how often its grade shows one of six faults (an unsure grade, a pause for an unread place, a status a re-read changed, a flip, an answer recorded as a judge's error, a pass that a later gate or a person failed). The rows are read with `report --judges`, and the loop report shows the three criteria of a workflow with the largest fault share. Every figure carries its count and its denominator, and a figure with too few cases shows no percentage. The rows are a count from runs and not a calibration: a judge is graded against a person's labels by [JCL](judge-calibration.spec.md) and [FBK](feedback-and-judge-reliability.spec.md), and nothing here changes what they say of it. People who tune the gates of a workflow and the improvement loop depend on it.

## Depends on

- `contracts.spec.md`: a fact that is missing is not recorded, never zero (CON-B1)
- `criterion-selection.spec.md`: a criterion the check decided (CSL-B5)
- `decision-reasons.spec.md`: the operator reason of a decision (CLI-B24)
- `gate-judgement-files.spec.md`: the place and fix a run keeps for a grade (GJF-B1)
- `improvement-data.spec.md`: a threshold is a named parameter with provenance (IMD-B23); the loop report and its `not enough runs` (IMD-B22, IMD-B27, IMD-B30)
- `judge-and-verdict.spec.md`: the judgement that gives the verdict (JDG-B19); the re-read and its record (JDG-B17, JDG-B23)
- `judge-calibration.spec.md`: the acceptance bar (JCL-B16)
- `judge-unopened-places.spec.md`: the files a grade cites (JUO-B1); the pause for an unread place (JUO-B5)
- `observability-and-cost.spec.md`: the model-free `report` and its window (OBS-B15)

## Does not own

- Grading a judge against a person's labels, its figures and its bar: `judge-calibration.spec.md`
- A gate's reliability from labels, per binding: `feedback-and-judge-reliability.spec.md`
- Which grades and first grades a run keeps: `gate-judgement-files.spec.md`
- Findings made from a judge's faults and how they file: `judge-fault-findings.spec.md`
- The rest of the loop report: `improvement-data.spec.md`
- The rest of the `report` verb: `observability-and-cost.spec.md`

## Behaviours

### JBC-B1 One row for each judged gate and criterion

WHEN `report --judges <workflow> [window]` runs THE engine CLI SHALL print one row for each criterion of each judged gate of the workflow that a judge graded inside the window, naming the gate's unit and the criterion's id, counted from the run logs of the state root alone.

- GIVEN run logs whose judgements of gate `a` graded `c1` and `c2` and whose judgements of gate `b` graded `c1` WHEN `report --judges w` runs THEN it prints the rows `a` `c1`, `a` `c2` and `b` `c1`
- GIVEN a criterion that only a gate's check decided ([CSL-B5](criterion-selection.spec.md)) WHEN the report runs THEN no row names it
- GIVEN a workflow with no judgement inside the window WHEN the report runs THEN it prints the window and no row and exits 0

### JBC-B2 A row says how often the criterion was graded and with which statuses

WHEN a row is printed THE engine CLI SHALL give how many judgements inside the window graded the criterion and, for each of the statuses MET, UNMET, PARTIAL, UNVERIFIABLE and N/A, how many gave it, taking from each attempt the judgement that gave its verdict ([JDG-B19](judge-and-verdict.spec.md)).

- GIVEN five judgements of gate `a` that graded `c1` MET, MET, UNMET, PARTIAL and N/A WHEN its row is read THEN it holds 5 graded and MET 2, UNMET 1, PARTIAL 1, UNVERIFIABLE 0 and N/A 1
- GIVEN an attempt whose first judgement graded `c1` PARTIAL and whose re-read graded it MET WHEN the row is read THEN the attempt counts once, as MET

### JBC-B3 A row says how often the grade was unsure

WHEN a row is printed THE engine CLI SHALL give its unsure grades: how many of the judgements that graded the criterion graded it UNVERIFIABLE or PARTIAL, out of the judgements that graded it.

- GIVEN 10 judgements that graded `c1`, two of them UNVERIFIABLE and one PARTIAL WHEN its row is read THEN its unsure grades are 3 of 10
- GIVEN 4 judgements that graded `c1` MET, MET, UNMET and N/A WHEN its row is read THEN its unsure grades are 0 of 4

### JBC-B4 A row says how often the criterion paused a run for an unread place

WHEN a gate paused a run with the reason `unread_place` ([JUO-B5](judge-unopened-places.spec.md)) and listed a criterion among its blockers THE engine CLI SHALL count one pause for an unread place in that criterion's row, out of the judgements that graded it.

- GIVEN a pause with the reason `unread_place` that lists the blockers `c1` and `c2` WHEN the rows are read THEN the rows of `c1` and of `c2` each count one such pause and no other row counts it
- GIVEN a pause with the reason `no_place` that lists `c1` WHEN the row of `c1` is read THEN it counts no pause for an unread place

### JBC-B5 A row says how often a re-read changed the status

WHEN a judgement was re-read ([JDG-B17](judge-and-verdict.spec.md)) THE engine CLI SHALL count, for each criterion that its first judgement graded, one re-read in the criterion's row and one change when the re-read gave the criterion another status, out of the re-reads whose first judgement graded it.

- GIVEN a re-read whose first judgement graded `c1` PARTIAL and `c2` MET and whose re-read graded both MET WHEN the rows are read THEN `c1` counts one change out of one re-read and `c2` counts none out of one
- GIVEN judgements that were not re-read WHEN the rows are read THEN they are in no re-read count

### JBC-B6 A row says how often a non-met grade was followed by a met one with nothing changed

WHEN a judge graded a criterion UNMET, PARTIAL or UNVERIFIABLE citing a file (JUO-B1), graded it MET at the next attempt of the same unit and item, and no file the first grade cites changed between the two attempts THE engine CLI SHALL count one flip in the criterion's row, out of the non-met grades of it that cite a file and that a next attempt followed.

- GIVEN `c1` graded PARTIAL at attempt 1 with `src/a.py` in its kept place ([GJF-B1](gate-judgement-files.spec.md)) and MET at attempt 2, the file identical at both attempts WHEN the row is read THEN it counts one flip out of one
- GIVEN the same grades and `src/a.py` changed between the attempts WHEN the row is read THEN it counts no flip out of one
- GIVEN a non-met grade that cites no file and a MET grade at the next attempt WHEN the row is read THEN it counts no flip and the grade is not in the denominator

### JBC-B7 A row says how often the answer at a pause it caused was a judge's error

WHEN a decision answered a pause whose failing blockers include a criterion THE engine CLI SHALL count one answer in the criterion's row and, when the decision's operator reason is `judge_error` ([CLI-B24](decision-reasons.spec.md)), one judge-error answer, out of the answers, a decision with no operator reason counting in the denominator as `not given`.

- GIVEN three pauses caused by blockers on `c1`, answered with the reasons `judge_error`, `plan` and none WHEN its row is read THEN it counts one judge-error answer out of three answers, one of them `not given`
- GIVEN a pause on `c1` that no decision has answered WHEN the row is read THEN it is in neither count

### JBC-B8 A row says how often a met grade was contradicted

WHEN a criterion graded MET at a gate was failed by a later gate or by a person ([OBS-B15](observability-and-cost.spec.md)) THE engine CLI SHALL count one contradicted grade in the criterion's row, out of the MET grades of it, and count no defect that no record of the state root holds.

- GIVEN `c1` graded MET at gate `a` and graded UNMET at a later gate `b` of the same thread WHEN the row of `a` `c1` is read THEN it counts one contradicted grade
- GIVEN a state root with no later gate that graded `c1` and no record of a defect found after a pass WHEN the row is read THEN it counts none contradicted, out of its MET grades

### JBC-B9 Every figure carries its count and its denominator

WHEN a figure of a row is printed THE engine CLI SHALL give its count and its denominator and, only when the denominator is at least `judge_counts.min_cases`, its rate as a percentage, and otherwise the words `too few cases` and no percentage.

- GIVEN a figure of 3 out of 9 and `judge_counts.min_cases` 10 WHEN it is printed THEN it shows 3 of 9 and `too few cases` and no percentage
- GIVEN a figure of 3 out of 10 WHEN it is printed THEN it shows 3 of 10 and 30%
- GIVEN a figure of 0 out of 0 WHEN it is printed THEN it shows 0 of 0 and `too few cases`

### JBC-B10 A row's fault share counts each faulted judgement once

WHEN a row is printed THE engine CLI SHALL give its fault share: the judgements in which at least one figure of JBC-B3 to JBC-B8 counts the criterion's grade, each once, out of the judgements that graded the criterion.

- GIVEN a row of 12 graded judgements of which 3 are counted by at least one figure WHEN it is printed THEN its fault share is 3 of 12, 25%
- GIVEN one judgement that two figures count WHEN the share is made THEN the judgement counts once
- GIVEN a row of 9 graded judgements and the minimum 10 WHEN it is printed THEN its fault share shows `too few cases` and no percentage

### JBC-B11 The window is stated and the threshold is a named parameter

WHEN `report --judges` runs with a window word of `report` ([OBS-B15](observability-and-cost.spec.md)) or with none THE engine CLI SHALL count the judgements recorded inside that window, `30d` when none is given, and print the window and the parameter `judge_counts.min_cases`, its default 10, with its value and provenance ([IMD-B23](improvement-data.spec.md)).

- GIVEN `report --judges w 7d` WHEN it runs THEN a judgement recorded 8 days before is in no row and the output names the window `7d`
- GIVEN `report --judges w` with no window WHEN it runs THEN the output names the window `30d` and holds `judge_counts.min_cases` 10 with its provenance
- GIVEN `report --judges w all` WHEN it runs THEN every judgement of the state root is counted

### JBC-B12 The rows are labelled a count from runs

WHEN `report --judges` prints rows, or `report --loop` prints the line of JBC-B14, THE engine CLI SHALL label them `count from runs, not a calibration` in the text and in the JSON.

- GIVEN `report --judges w` and `report --judges w --json` WHEN they run THEN the text and the JSON each hold that label
- GIVEN `report --loop` and `report --loop --json` on a state root with judgements WHEN they run THEN the line of each workflow's judged criteria holds that label

### JBC-B13 A count from runs leaves the acceptance bar unchanged

WHEN rows are counted or printed THE engine SHALL leave what `evals bar` reads of a judge ([JCL-B16](judge-calibration.spec.md)) as it was, so that `evals bar` prints the same grade and figures for every judge before and after.

- GIVEN a fixture judge with labelled calibration cases WHEN `evals bar` runs, then `report --judges` runs, then `evals bar` runs a second time THEN both prints are equal
- GIVEN a gate with no labelled case WHEN `report --judges` prints rows for it THEN `evals bar` still grades it as it did

### JBC-B14 The loop report shows the three criteria with the largest fault share

WHEN `report --loop` prints a workflow THE engine CLI SHALL give its entry up to three rows of its judged criteria with the largest fault share among the rows whose graded count is at least `judge_counts.min_cases` (JBC-B10), each as gate, criterion id, faulted judgements and graded judgements, on one line each in the text and as `judge_faults` in the JSON, and `not enough runs` with the number of rows and of rows that reach the minimum when none does.

- GIVEN a workflow with four such rows WHEN `report --loop` runs THEN the entry names the three with the largest share, in order, each with its two counts
- GIVEN a workflow whose every row has fewer graded judgements than the minimum WHEN `report --loop --json` runs THEN `judge_faults` has no row, `not_derived` `not enough runs` and the two numbers of rows

### JBC-B15 A fact a record lacks is counted as not recorded

WHEN a judgement record lacks the fact a figure needs ([CON-B1](contracts.spec.md)) THE engine CLI SHALL leave that judgement out of the figure's denominator and count it under `not recorded` in the figure, so that a missing fact is counted as neither a fault nor a sound grade.

- GIVEN 10 re-reads of which 4 records hold no `first` statuses ([JDG-B23](judge-and-verdict.spec.md)) and 6 hold them WHEN the re-read figure is printed THEN its denominator is 6 and it shows 4 not recorded
- GIVEN a flip whose attempts record no changed files WHEN the flip figure is printed THEN the grade is under `not recorded` and in no flip count

### JBC-B16 The rows print no text of a run and ask nothing of a model or a code host

WHEN `report --judges` runs THE engine CLI SHALL print only ids, words of fixed lists, numbers and times, never a text a judge or a step wrote, and make no model call and no request to a code host.

- GIVEN a code host that raises on any call and judgements whose evidence, place and fix hold a canary word WHEN `report --judges w` runs, with and without `--json`, THEN the host received no call and no canary is in any line
- GIVEN a stand-in executor that raises when started WHEN the report runs THEN no session started

### JBC-B17 A store of 5,000 judgements reads within 5 seconds

WHEN `report --judges` reads a state root that holds 5,000 `judgement` records THE engine CLI SHALL print the rows within 5 seconds.

- GIVEN a fixture state root of 5,000 `judgement` records over four gates WHEN `report --judges w` runs THEN it ends within 5 seconds
- GIVEN the same state root WHEN `report --judges w --json` runs THEN it ends within 5 seconds

### JBC-B18 Rows are printed by fault share, the largest first

WHEN `report --judges` prints rows THE engine CLI SHALL print first the rows whose graded count is at least `judge_counts.min_cases`, by fault share (JBC-B10), the largest first and equal shares by the larger number of faulted judgements, then the other rows by their number of faulted judgements, the larger first.

- GIVEN a row of 12 graded with 3 faulted judgements and a row of 20 graded with 10 WHEN the rows are printed THEN the second comes first with 50% and the first follows with 25%
- GIVEN a row of 5 graded with 5 faulted judgements WHEN the rows are printed THEN it comes after both, with `too few cases` and no share
- GIVEN two rows of 20 graded with 5 faulted judgements and of 40 graded with 10 WHEN the rows are printed THEN the second comes first

## Acceptance criteria

- JBC-AC1 (JBC-B1, JBC-B2, JBC-B3, JBC-B11): `report --judges w` over a fixture state root whose run logs hold judgements of two gates prints one row for each gate and criterion with the graded count, the count of each status and the unsure grades as a hand count gives them, leaves out a criterion that only a check decided, names the window `30d` and `judge_counts.min_cases` 10 with its provenance when none is given, leaves out a judgement 8 days old under `7d`, and counts an attempt whose re-read changed a status once, as the re-read's
- JBC-AC2 (JBC-B4, JBC-B5): The rows of that fixture count a pause with the reason `unread_place` once in the row of each blocker it lists and none for a pause with the reason `no_place`, and count for a re-read whose first judgement graded `c1` PARTIAL and whose re-read graded it MET one change out of one re-read, and none for a judgement that was not re-read
- JBC-AC3 (JBC-B6): The rows of that fixture count a flip for a PARTIAL grade citing a file that is identical at the next attempt's MET grade, count none and keep the grade in the denominator when the file changed between the attempts, and leave a grade that cites no file out of the denominator
- JBC-AC4 (JBC-B7, JBC-B8): The rows of that fixture count three answers of one criterion's pauses with one judge-error answer and one `not given`, count no unanswered pause, count a MET grade failed by a later gate of the same thread as contradicted, and count none when the state root holds no such record
- JBC-AC5 (JBC-B9, JBC-B10, JBC-B18): The rows of that fixture show 3 of 9 as `too few cases` with no percentage and 3 of 10 as 30% under the minimum 10, give a row of 20 graded with 10 faulted judgements 50% before a row of 12 with 3 faulted judgements at 25%, put a row of 5 after both with no share, break a tie of shares by the larger number of faulted judgements, and count a judgement that two figures count once
- JBC-AC6 (JBC-B12, JBC-B13): `report --judges w` and `report --loop` hold `count from runs, not a calibration` in their text and their JSON, and `evals bar` over fixture labelled cases prints the same grade and figures before and after `report --judges` runs
- JBC-AC7 (JBC-B14): `report --loop` over a fixture workflow with four rows that reach the minimum names the three with the largest share in order, each with its two counts, as one line each and as `judge_faults`, and over a workflow with no such row gives `not enough runs` with the two numbers of rows in the text and in the JSON
- JBC-AC8 (JBC-B15): The re-read figure over fixture records of which some hold no first statuses has a denominator of the records that hold them and shows the others under `not recorded`, and a flip whose attempts record no changed files is under `not recorded` and in no flip count
- JBC-AC9 (JBC-B16, JBC-B17): `report --judges w`, with and without `--json`, over fixture judgements whose evidence, place and fix hold a canary word makes no call to a code host that raises on any call, starts no session and prints no canary, and over a fixture state root of 5,000 `judgement` records ends within 5 seconds
