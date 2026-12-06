# The fields of the loop's reports

## Purpose

A report of the loop is made of fields: the parts of an issue's title, its labels, and the fields under each heading of an issue's body or of a "seen again" comment. The loop holds one list of report fields that gives each field its section, its name and one type of a closed list, and writes only what the list declares; its list of causes gives each cause, named by the part of its code before the first `:`, its class, its side and the type of the detail that follows. This spec states the types and what each admits, that a report which would hold an undeclared field is not built and is recorded as not filed, and the six questions every report answers, with `not recorded` for what the records lack. A maintainer who cannot reach the reporter's machine depends on it to understand what went wrong and where the fix belongs, and the owner of a workflow depends on it to know that no text of a run leaves the machine.

## Depends on

- `contracts.spec.md`: a missing key is read as not recorded (CON-B1)
- `friction-filing-decisions.spec.md`: the ids a finding holds as failed (FFD-B20)
- `loop-failure-facts.spec.md`: a fact that is not held is shown as not recorded (LFF-B7)
- `loop-filing-state.spec.md`: a report that is neither sent nor kept waiting is withheld with its reason (LFS-B17)
- `loop-issue-text.spec.md`: the fixed word shown for a cause detail that is no id (LIT-B3)
- `loop-issues.spec.md`: the sections of a body (ISS-B2)
- `loop-summary-and-review-retries.spec.md`: the record the loop child writes when it ends, and its count of withheld reports (SIL-B22, SIL-B56)
- `runs-without-a-final-exit.spec.md`: what answered the pause of a finding (SIL-B37)
- `security.spec.md`: a string planted in a run's free text stays out of a report (SEC-B2)
- `self-improvement.spec.md`: the class and side of a cause (SIL-B11)

## Does not own

- The sections of a body, their order and what `## Environment`, `## Run` and `## Evidence` hold: `loop-issues.spec.md`
- What a finding holds of what failed and which records the run-log excerpt keeps: `loop-failure-facts.spec.md`
- The facts of a pause and how they are read: `runs-without-a-final-exit.spec.md`
- The list of reasons a report is withheld: `loop-filing-state.spec.md`
- What a trial's result comment holds: `improvement-proposals.spec.md`

## Behaviours

### LRF-B1 Every field of a report is declared

WHEN the loop builds the title, the labels and the body of an issue, or the text of a "seen again" comment, THE loop SHALL write only fields that the list of report fields declares, each in the section that the list gives it.

- GIVEN an issue filed for one finding WHEN each field of its title, its labels and the sections of its body is read THEN the list declares it in the section where it stands
- GIVEN a "seen again" comment WHEN each field under each of its headings is read THEN the list declares it under that heading
- GIVEN a field that the list declares under `## Run` WHEN a report would show it under `## Environment` THEN the field is undeclared in that section and the report is not built (LRF-B8)

### LRF-B2 The types are a closed list

WHEN the list of report fields gives a field its type THE loop SHALL give it one of `id`, `enum`, `number`, `flag`, `time`, `version`, `digest`, `model name`, `tool name`, `engine text` and `package text`, and no other.

- GIVEN the unit a finding names, the engine version of a run and the cost of a run WHEN the list gives them their types THEN these are `id`, `version` and `number`
- GIVEN the first line of an issue and a label that a workflow's package declares WHEN the list gives them their types THEN these are `engine text` and `package text`
- GIVEN a field that would hold the text of a request, a prompt, a step output, a judge's answer or a review remark WHEN the list is read THEN no type fits it, so the list cannot declare it (LRF-B8)

### LRF-B3 An id names what the run declares or records

WHEN the loop writes a value of type `id` THE loop SHALL write it only when it names the workflow, a unit, a criterion or a check that the run's workflow declares, a model alias that the run's workflow or settings name, an item or a session that the run's own records name, or the thread of the run or of the run it reran, in at most 64 characters of letters, digits and `_ . : + -` (a thread and a unit of a sub-workflow also hold one `/`).

- GIVEN a criterion that a gate declares and a check record that names it as failed WHEN the report is built THEN the criterion's id is written
- GIVEN a word of letters and digits that a request, a step output or a judge's answer holds and that no declaration or record of the run names WHEN the report is built THEN the word is in no field
- GIVEN a unit that the workflow declares with a name of 64 characters and one with a name of 65 WHEN the report is built THEN the first name is written and the second is left out

### LRF-B4 An enum is a word of the engine

WHEN the loop writes a value of type `enum` THE loop SHALL write it only when it is a word that the engine defines for the key of a record it wrote or that the machine it runs on reports, in at most 64 characters of letters, digits and `_ . : + -`.

- GIVEN a gate record whose verdict is `RETRY` and a machine whose architecture is `x86_64` WHEN the verdict and the architecture are written THEN both are written
- GIVEN a record whose `reason` is free text of two words and a canary WHEN the reason is written THEN it is left out

### LRF-B5 A model name or a tool name is a name an executor reported

WHEN the loop writes a value of type `model name` or `tool name` THE loop SHALL write it only when an executor reported it in a record of a session, in at most 64 characters of letters, digits and `_ . : + -`.

- GIVEN a session record whose model is `claude-opus-4-5` WHEN the model is written THEN it is written
- GIVEN a model name that holds `@` and a tool name of 65 characters WHEN each is written THEN neither is written

### LRF-B6 A number, a flag, a time, a version and a digest keep their form

WHEN the loop writes a value of type `number`, `flag`, `time`, `version` or `digest` THE loop SHALL write it only in the form of its type: a `number` as a finite number, a `flag` as `true` or `false`, a `time` as a UTC time to the second, a `version` as a string that starts with a digit and holds letters, digits and `. + - _`, and a `digest` as hexadecimal digits and `-`, each in at most 64 characters.

- GIVEN a cost, the version `0.11.0` and a fingerprint of hexadecimal digits WHEN each is written THEN each is written
- GIVEN a version that holds a space, a time given as words and a digest that holds a letter after `f` WHEN each is written THEN none is written

### LRF-B7 Engine text and package text are fixed words

WHEN the loop writes a value of type `engine text` or `package text` THE loop SHALL write it only as fixed words, the engine's own for `engine text` and the ones that the workflow's package declares for `package text`, and put no value of a run inside it.

- GIVEN the first line of an issue, its headings and the drafted remedy of its cause WHEN the body is built THEN each is the engine's fixed text
- GIVEN a package that declares the labels `triage` and `bot` WHEN its issue is built THEN the labels are written as the package declares them

### LRF-B8 A field with no declared type builds no report

WHEN the loop would write a field that the list of report fields does not declare in that section THE loop SHALL build no report for it and record it as not filed with the field's name: one `loop_result` record with op `undeclared_field` that holds the field's name, its section and the report's fingerprint and no text, and the report withheld with the reason `undeclared_field` (LFS-B17).

- GIVEN a finding whose report would hold a field the list does not declare WHEN the loop files it THEN no issue or comment is sent, nothing waits in the outbox, one `loop_result` record names the field and its section, and `improve reports` lists the report as withheld with the reason `undeclared_field`
- GIVEN such a finding in a dry run WHEN the loop child ends THEN no draft is kept, no `would_file` record is written and the `loop_result` record names the field
- GIVEN a report whose every field the list declares WHEN it is built THEN it is built and no `undeclared_field` record is written

### LRF-B9 A cause's detail has the type its code declares

WHEN the loop shows the detail of a cause, what follows the first `:` of its code, THE loop SHALL show it only when the type that the list of causes declares for that code admits it, and show the fixed word of LIT-B3 in its place otherwise.

- GIVEN the cause `judge_blocked:cites-sources` where `cites-sources` is a criterion the workflow declares WHEN its title and summary are written THEN they show `cites-sources`
- GIVEN the cause `judge_blocked:k4w7` where `k4w7` is a word of letters and digits that the workflow does not declare WHEN they are written THEN they show the fixed word in its place
- GIVEN a cause code that the list of causes lacks, with a detail WHEN they are written THEN they show the code and the fixed word

### LRF-B10 Every report answers six questions

WHEN the loop builds the body of an issue or the text of a "seen again" comment THE loop SHALL answer in it, each on a line of its own and in this order, what happened, where, against which requirement, under which conditions, what it cost and what answered it: as the last lines of `## Summary` (ISS-B2) in a body and directly after the line that says it was seen again in a comment.

- GIVEN a filed issue WHEN its `## Summary` is read THEN its last six lines answer the six questions in that order, each starting with its question
- GIVEN a "seen again" comment WHEN it is read THEN the six lines follow the line that says it was seen again and stand before `## Environment`

### LRF-B11 What happened

WHEN the loop answers what happened THE loop SHALL write the finding's cause as LRF-B9 shows it, with its class and, for each unit of the report, the verdicts that the gates of that unit gave in the finding's segment, in log order, at most the latest 20.

- GIVEN a `judge_blocked` finding of class `fault` whose unit's gates gave RETRY, RETRY and ESCALATE WHEN the answer is written THEN it shows the cause, `fault` and those verdicts in that order
- GIVEN a unit whose gates gave 25 verdicts WHEN the answer is written THEN it shows the latest 20 in log order

### LRF-B12 Where

WHEN the loop answers where THE loop SHALL write each unit of the report and, for each unit, the latest item, attempt and visit that its records in the finding's segment name.

- GIVEN a unit of a map that is in its first visit and whose latest check record in the segment names the item `item-4` and attempt 3 WHEN the answer is written THEN it shows the unit, `item-4`, 3 and 1
- GIVEN a unit that is no map unit WHEN the answer is written THEN its item reads `not recorded`

### LRF-B13 Against which requirement

WHEN the loop answers against which requirement THE loop SHALL write the id of each criterion that the finding holds as failed ([FFD-B20](friction-filing-decisions.spec.md)) and of the criterion that its cause names.

- GIVEN a `check_fail` finding that holds `failed` `cites-sources` and `states-limits` WHEN the answer is written THEN it shows `cites-sources` and `states-limits`
- GIVEN a `judge_blocked:cites-sources` finding that holds no `failed` WHEN the answer is written THEN it shows `cites-sources`

### LRF-B14 Under which conditions

WHEN the loop answers under which conditions THE loop SHALL write the engine version and the workflow version of the run, the executor with its CLI version and the model of the sessions of the report's units.

- GIVEN a run of engine 1.4.0 and workflow version 2.0.1 whose unit's sessions ran the executor `claude` at CLI 3.2.0 with the model `model-one` WHEN the answer is written THEN it shows each of them
- GIVEN a run whose records name no model WHEN the answer is written THEN the model reads `not recorded`

### LRF-B15 What it cost

WHEN the loop answers what it cost THE loop SHALL write the run's cost and the cost of the sessions of the report's units, each in USD.

- GIVEN a run that exited at 1.25 USD whose unit's sessions cost 0.40 USD WHEN the answer is written THEN it shows both

### LRF-B16 What answered it

WHEN the loop answers what answered it for a finding of a segment that ended in a pause THE loop SHALL write the decision that answered the pause, its operator reason and whether feedback was given, as [SIL-B37](runs-without-a-final-exit.spec.md) states them and with no word of the feedback.

- GIVEN a segment that paused and was answered by `retry` with the operator reason `judge_error` and a feedback text WHEN the answer is written THEN it shows `retry`, `judge_error` and that feedback was given, and no word of the text
- GIVEN a decision that gave no operator reason WHEN the answer is written THEN the reason reads `not given`

### LRF-B17 A part the records lack reads not recorded

WHEN a part of an answer rests on a fact that the report's records do not hold, or on a value that its type does not admit, THE loop SHALL write `not recorded` for that part, as [CON-B1](contracts.spec.md) and [LFF-B7](loop-failure-facts.spec.md) do for a missing fact, never zero, an empty list or nothing.

- GIVEN a finding of a segment that did not end in a pause WHEN what answered it is written THEN the decision, the reason and the feedback each read `not recorded`
- GIVEN a finding that holds no failed id and whose cause names no criterion WHEN the requirement is written THEN it reads `not recorded`
- GIVEN a run whose records hold no cost WHEN what it cost is written THEN both costs read `not recorded` and neither is 0

### LRF-B18 A cause code with no entry is a fault of the engine's side

WHEN a finding's cause code has no entry in the list of causes THE loop SHALL class the finding `fault` and attribute it to the engine's side ([SIL-B11](self-improvement.spec.md)).

- GIVEN a finding whose cause code no entry lists WHEN it is classed THEN its class is `fault` and its side is `engine`
- GIVEN a finding whose cause code has an entry WHEN it is classed THEN the entry gives its class and its side

### LRF-B19 A report for such a code answers what its records allow

WHEN the loop writes a report for a finding whose cause code has no entry in the list of causes THE loop SHALL answer each question from the records of the report's units and write `not recorded` for each part those records cannot answer, so that the report names the questions it cannot answer.

- GIVEN such a finding at a unit with gate, check and session records and no pause WHEN its report is written THEN what happened, where, the conditions and the cost are answered from them, and the requirement and what answered it read `not recorded`
- GIVEN such a finding at a unit that no record of the run names WHEN its report is written THEN the report is built and each part but the cause reads `not recorded`

### LRF-B20 The summary counts the reports withheld for an undeclared field

WHEN the loop child ends THE loop child SHALL write in its `loop_summary` record `undeclared_field`, the number of reports it withheld with that reason (LRF-B8), a report counted once however many findings it carries, and no such member when it withheld none ([SIL-B22, SIL-B56](loop-summary-and-review-retries.spec.md)).

- GIVEN a child that withholds two reports with the reason `undeclared_field` and one as `muted` WHEN it ends THEN `loop_summary` has `undeclared_field` 2 and `withheld` 3
- GIVEN a child that withholds none for that reason WHEN it ends THEN `loop_summary` has no `undeclared_field`

## Acceptance criteria

- LRF-AC1 (LRF-B1, LRF-B2): A fixture lists every field of the title, the labels and each section of a filed issue body and of a "seen again" comment with its type from the closed list, the fields of a fixture filing are exactly those listed, and a field that would hold the text of a judge's answer fits no type
- LRF-AC2 (LRF-B3, LRF-B4, LRF-B5, LRF-B6, LRF-B7): A fixture value of each type that the type does not admit (a word of letters and digits that no declaration or record names, a word with a space, a name of 65 characters, a model name with `@`, a version with a space, a time given as words, a digest with a letter after `f`, a text with a value of a run inside it) is in no report, and a value that the type admits is written
- LRF-AC3 (LRF-B3, LRF-B4, LRF-B5, LRF-B6, LRF-B7, LRF-B9): A fixture run whose request, prompts, step outputs, judge answers and review remarks carry canary strings, some of them a word of letters and digits, leaves no canary in any title, label, body or comment of the reports of each cause that files, with no model session, as [SEC-B2](security.spec.md) requires
- LRF-AC4 (LRF-B8): A fixture finding whose report would hold a field the list does not declare, and one whose report would show a declared field under another heading, each leave no issue, no comment, no outbox entry and no draft, one `loop_result` record with op `undeclared_field` that holds the field's name, its section and the fingerprint, and a withheld report with the reason `undeclared_field`, in a filing and in a dry run, and a finding whose report holds only declared fields is filed
- LRF-AC5 (LRF-B9): Against a fake code host, the title and `## Summary` of a fixture `judge_blocked` finding show a criterion that the workflow declares, show the fixed word of LIT-B3 for an undeclared word of letters and digits, and show the fixed word for the detail of a code that the list of causes lacks
- LRF-AC6 (LRF-B10, LRF-B11, LRF-B12, LRF-B13, LRF-B14, LRF-B15, LRF-B16, LRF-B17): Against a fake code host, a fixture for each cause that files leaves in its issue and in its "seen again" comment six lines in the order of LRF-B10, each answered from the fixture's records or reading `not recorded`: the cause, class and verdicts, the unit with its item, attempt and visit, the criterion ids, the versions, executor and model, the two costs, and the decision, reason and feedback; no zero and no empty list stands for a missing fact
- LRF-AC7 (LRF-B18, LRF-B19): A fixture finding of a cause code that no entry lists is classed `fault` of the `engine` side, and its issue and its comment answer each question that its fixture records allow and read `not recorded` for each part that those records cannot answer
- LRF-AC8 (LRF-B20): A fixture loop child that withholds two reports for an undeclared field and one as `muted` leaves a `loop_summary` with `undeclared_field` 2 and `withheld` 3, and one that withholds none leaves no `undeclared_field`

## Open questions

- Should a report of a segment that ended without a pause say `not recorded` for what answered it, or a word of its own such as `no pause`? Until answered: `not recorded`, as LRF-B17 states. Owner: engine owner.
