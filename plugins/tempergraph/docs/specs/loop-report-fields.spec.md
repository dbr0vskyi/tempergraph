# The fields of the loop's reports

## Purpose

A report of the loop is made of fields: the parts of an issue's title, its labels, and the fields under each heading of an issue's body or of a "seen again" comment. The loop holds one list of report fields that gives each field its section, its name and one type of a closed list, and writes only what the list declares; its list of causes gives each cause, named by the part of its code before the first `:`, its class, its side and the type of the detail that follows. This spec states the types and what each admits, each from a closed list of names that the engine, the workflow or an executor gives, that a report which would hold an undeclared field is not built and is recorded as not filed, and the six questions every report answers, with `not recorded` for what the records lack. A maintainer who cannot reach the reporter's machine depends on it to understand what went wrong and where the fix belongs, and the owner of a workflow depends on it to know that no text of a run leaves the machine.

## Depends on

- `contracts.spec.md`: a missing key is read as not recorded (CON-B1); the decisions of a person (CON-B12)
- `durability-and-resume.spec.md`: the alias a person gives a thread (DUR-B8)
- `friction-filing-decisions.spec.md`: the ids a finding holds as failed (FFD-B20)
- `loop-failure-facts.spec.md`: a fact that is not held is shown as not recorded (LFF-B7)
- `loop-filing-state.spec.md`: a report that is neither sent nor kept waiting is withheld with its reason (LFS-B17)
- `loop-issue-text.spec.md`: the fixed word shown for a cause detail that is no id (LIT-B3)
- `loop-issues.spec.md`: the sections of a body (ISS-B2)
- `post-pass-defect-records.spec.md`: the finding of a defect record (PPD-B17)
- `loop-remedy-rules.spec.md`: the fixed words of the remedy line (LRR-B1)
- `loop-summary-and-review-retries.spec.md`: the record the loop child writes when it ends, and its count of withheld reports (SIL-B22, SIL-B56)
- `runs-without-a-final-exit.spec.md`: what answered the pause of a finding (SIL-B37)
- `security.spec.md`: a string planted in a run's free text stays out of a report (SEC-B2)
- `self-improvement.spec.md`: the class and side of a cause (SIL-B11); the view catalog of an executor (SIL-B4)

## Does not own

- The sections of a body, their order and what `## Environment`, `## Run` and `## Evidence` hold: `loop-issues.spec.md`
- What a finding holds of what failed and which records the run-log excerpt keeps: `loop-failure-facts.spec.md`
- The facts of a pause and how they are read: `runs-without-a-final-exit.spec.md`
- The list of reasons a report is withheld: `loop-filing-state.spec.md`
- What the loop refuses in a value, a credential shape included, and the report it withholds for it: `loop-report-gate.spec.md`
- What a trial's result comment holds: `improvement-proposals.spec.md`
- Which decisions a person can give at a pause: `contracts.spec.md`
- How a workflow declares a criterion and its text: `contracts.spec.md`
- What the type `path` admits, the text of a criterion and the place of a blocker that a report shows, and when it shows them: `loop-report-requirement-and-place.spec.md`

## Behaviours

### LRF-B1 Every field of a report is declared

WHEN the loop builds the title, the labels and the body of an issue, or the text of a "seen again" comment, THE loop SHALL write only fields that the list of report fields declares, each in the section that the list gives it and holding a value of the type that the list gives it.

- GIVEN an issue filed for one finding and a "seen again" comment WHEN each field of its title, its labels and the sections of its body, or under each heading of the comment, is read THEN the list declares it in the section where it stands
- GIVEN the operating system of the machine and its release WHEN `## Environment` is written THEN the system's name is one field of type `enum` and its release another of type `version`
- GIVEN a field that the list declares under `## Run` WHEN a report would show it under `## Environment` THEN the field is undeclared in that section and the report is not built (LRF-B8)

### LRF-B2 The types are a closed list

WHEN the list of report fields gives a field its type THE loop SHALL give it one of `id`, `enum`, `number`, `flag`, `time`, `version`, `digest`, `path`, `model name`, `tool name`, `engine text` and `package text`, and no other.

- GIVEN the unit a finding names, the engine version of a run and the cost of a run WHEN the list gives them their types THEN these are `id`, `version` and `number`
- GIVEN the first line of an issue and a label that a workflow's package declares WHEN the list gives them their types THEN these are `engine text` and `package text`
- GIVEN a field that would hold the text of a request, a prompt, a step output, a judge's answer or a review remark WHEN the list is read THEN no type fits it, so the list cannot declare it (LRF-B8)

### LRF-B3 An id names what the workflow declares or the engine assigns

WHEN the loop builds a report that shows a value of type `id` THE loop SHALL write it only when it names the workflow, a unit, an arm of a route or switch, an output, a criterion, a check, a setting or a model alias that the run's workflow declares or the run's settings name, or the run's thread, the thread it reran, the machine or a session by the name that LRF-B21 gives it, or a thread or session that a finding across runs names as the engine recorded it, in at most 64 characters of letters, digits and `_ . : + -` (a thread and a sub-workflow's unit also hold one `/`).

- GIVEN a criterion that a gate declares and a check record that names it as failed, an output that a unit declares and a setting that a flag gave a value WHEN the report is built THEN the criterion's id is written, the output's name where a judgement names it and the setting's key
- GIVEN an item, a failed id, a blocker, an output that no unit declares or another word of letters and digits that only a record, a request, a step output or a judge's answer holds, and that no declaration of the workflow and no assignment of the engine names WHEN the report is built THEN the word is in no field of the report, and a finding that holds it as a failed id keeps it ([FFD-B20](friction-filing-decisions.spec.md))
- GIVEN a unit that the workflow declares with a name of 64 characters and one with a name of 65 WHEN the report is built THEN the first name is written and the second is left out

### LRF-B4 An enum is a word of a closed list that the engine or the workflow gives

WHEN the loop writes a value of type `enum` THE loop SHALL write it only when it is a word of the closed list that the engine defines for that field, a choice that the run's workflow declares for a setting, or, for the name of the operating system and the architecture, a word that the machine it runs on reports, in at most 64 characters of letters, digits and `_ . : + -`.

- GIVEN a gate record whose verdict is `RETRY`, a machine whose architecture is `x86_64` and a setting whose choices `one` and `two` its workflow declares, set to `one`, WHEN each is written THEN all three are written
- GIVEN a decision whose operator reason is a single word of letters and digits that no closed list of the engine holds WHEN what answered it is written THEN the word is in no report and the reason reads `not recorded` (LRF-B17)
- GIVEN a record whose `reason` is free text of two words and a canary WHEN the reason is written THEN it is left out

### LRF-B5 A model name is a name an executor reported for a session

WHEN the loop writes a value of type `model name` THE loop SHALL write it only when an executor reported it when it opened a session of the run, in at most 64 characters of letters, digits and `_ . : + -`, and write no `model` that any other record of the run holds.

- GIVEN a session record whose model is `claude-opus-4-5` WHEN the model is written THEN it is written
- GIVEN a record that opens no session and holds a `model` of one word of letters and digits WHEN the report is built THEN the word is in no report
- GIVEN a model name that holds `@` and a model name of 65 characters WHEN each is written THEN neither is written

### LRF-B6 A number, a flag, a time, a version and a digest keep their form

WHEN the loop writes a value of type `number`, `flag`, `time`, `version` or `digest` THE loop SHALL write it only in the form of its type: a `number` as a finite number, a `flag` as `true` or `false`, a `time` as a UTC time to the second, a `version` as a string that starts with a digit and holds letters, digits and `. + - _`, and a `digest` as hexadecimal digits and `-`, each in at most 64 characters.

- GIVEN a cost, the version `0.11.0` and a fingerprint of hexadecimal digits WHEN each is written THEN each is written
- GIVEN a version that holds a space, a time given as words and a digest that holds a letter after `f` WHEN each is written THEN none is written

### LRF-B7 Engine text and package text are fixed words

WHEN the loop writes a value of type `engine text` or `package text` THE loop SHALL write it only as fixed words, the engine's own for `engine text` and the ones that the workflow's package declares for `package text`, and put no value of a run inside it.

- GIVEN the first line of an issue, its headings and the fixed words of the rule of its remedy line ([LRR-B1](loop-remedy-rules.spec.md)) WHEN the body is built THEN each is the engine's fixed text
- GIVEN a package that declares the labels `triage` and `bot` WHEN its issue is built THEN the labels are written as the package declares them

### LRF-B8 A field with no declared type builds no report

WHEN the loop has built a report THE loop SHALL read the fields that the built report holds, whichever code wrote them, before it sends the report, keeps it waiting or keeps a draft, and for a field that the list of report fields does not declare in its section withhold it with the reason `undeclared_field` (LFS-B17) and record one `loop_result` record with op `undeclared_field` that holds the field's name, its section and the report's fingerprint and no text.

- GIVEN a built report that holds a field the list does not declare, put there by any writer, whatever its value (a credential-shaped word included) WHEN the loop files it THEN no issue or comment is sent, nothing waits in the outbox, one `loop_result` record names the field and its section, and `improve reports` lists the report as withheld with the reason `undeclared_field`
- GIVEN such a report in a dry run WHEN the loop child ends THEN no draft is kept, no `would_file` record is written and the `loop_result` record names the field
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

WHEN the loop answers what happened THE loop SHALL write the finding's cause as LRF-B9 shows it, with its class and, for each unit of the report, the verdict that each `gate` record of that unit holds in the finding's segment, in log order, at most the latest 20.

- GIVEN a `judge_blocked` finding of class `fault` whose unit's gate records hold the verdicts RETRY, RETRY and ESCALATE WHEN the answer is written THEN it shows the cause, `fault` and those verdicts in that order
- GIVEN a unit whose gate records hold 25 verdicts WHEN the answer is written THEN it shows the latest 20 in log order
- GIVEN a unit whose records hold a failed check and a judgement with its statuses and no `gate` record WHEN the answer is written THEN its verdicts read `not recorded` (LRF-B17)

### LRF-B12 Where

WHEN the loop answers where THE loop SHALL write each unit of the report and, for each unit, the latest attempt and visit that its records in the finding's segment name and its latest item when that item is an id (LRF-B3).

- GIVEN a unit of a map that is in its first visit and whose latest check record in the segment names attempt 3 and the item `chapter-7`, which no declaration of the workflow names WHEN the answer is written THEN it shows the unit, `not recorded` for the item, attempt 3 and visit 1
- GIVEN a unit that is no map unit WHEN the answer is written THEN its item reads `not recorded`

### LRF-B13 Against which requirement

WHEN the loop answers against which requirement THE loop SHALL write the id of each criterion that the finding holds as failed ([FFD-B20](friction-filing-decisions.spec.md)) and of the criterion that its cause names, each only when it is an id (LRF-B3).

- GIVEN a `check_fail` finding that holds `failed` `cites-sources` and `states-limits`, two criteria that the workflow declares WHEN the answer is written THEN it shows `cites-sources` and `states-limits`
- GIVEN a `judge_blocked:cites-sources` finding, or a `defect:<kind>:cites-sources` finding, that holds no `failed` WHEN the answer is written THEN it shows `cites-sources`
- GIVEN a `judge_blocked` finding whose cause names a word of letters and digits that is no criterion of the workflow and holds no `failed`, or a `check_fail` finding whose `failed` ids no declaration names WHEN the answer is written THEN the requirement reads `not recorded`

### LRF-B14 Under which conditions

WHEN the loop answers under which conditions THE loop SHALL write the engine version and the workflow version of the run, the executor with its CLI version and the model of the sessions of the report's units.

- GIVEN a run of engine 1.4.0 and workflow version 2.0.1 whose unit's sessions ran the executor `claude` at CLI 3.2.0 with the model `model-one` WHEN the answer is written THEN it shows each of them
- GIVEN a run whose records name no model WHEN the answer is written THEN the model reads `not recorded`

### LRF-B15 What it cost

WHEN the loop answers what it cost THE loop SHALL write the run's cost and the cost of the sessions of the report's units, each in USD.

- GIVEN a run that exited at 1.25 USD whose unit's sessions cost 0.40 USD WHEN the answer is written THEN it shows both
- GIVEN a run whose cost holds a reported and an estimated figure WHEN the answer is written THEN each figure is written in USD with its word and no raw structure is shown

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

### LRF-B21 A thread, the machine and a session are written by the name the engine assigned

WHEN the loop writes a thread, the machine or a session as an `id` THE loop SHALL write the name that the engine assigned to it, which for a thread is its thread id and never an alias that a person gave it ([DUR-B8](durability-and-resume.spec.md)), for the machine its machine id, and for a session its name only when that name holds no item of the run.

- GIVEN a thread started with an alias of one word WHEN a report of its findings is built THEN the thread is written by its id and the alias is in no field
- GIVEN a session of a unit that is no map unit WHEN the report is built THEN the session is written by its name
- GIVEN a session of a unit of a map, whose name holds the item that the unit ran on WHEN the report is built THEN the session's name is in no field

### LRF-B22 A tool name is a tool the engine maps, or a tool or a command prefix the workflow gives a unit

WHEN the loop writes a value of type `tool name` THE loop SHALL write it only when it names a tool or a capability that the view catalog of the run's executor maps ([SIL-B4](self-improvement.spec.md)) or that the run's workflow grants to a unit, or a command prefix that the run's workflow declares for a unit, in at most 64 characters of letters, digits and `_ . : + -` (the words of a prefix joined by single spaces), and write no name that only a call of a model holds.

- GIVEN a capability that the view catalog maps, a capability that a unit of the workflow grants and a command prefix of two words that a unit declares WHEN each is written THEN all three are written
- GIVEN a cause `unknown_tool_name` whose tool a session called and no view catalog maps and no unit grants WHEN its title and `## Summary` are written THEN the fixed word of LIT-B3 stands where the name would
- GIVEN a tool name of 65 characters WHEN it is written THEN it is left out

### LRF-B23 A word that the engine writes is in the closed list of its field

WHEN a record of a run holds, in a field of type `enum`, a word that the engine itself writes there, such as a way a unit was entered or a decision ([CON-B12](contracts.spec.md)), THE loop SHALL write that word in a report, followed by `:` and a unit that LRF-B3 admits when the engine writes one.

- GIVEN a unit that a join entered and a unit entered by a trip back from the declared unit `a` WHEN the lines of the run log are written THEN they show `entered_from` `join` and `entered_from` `back:a`
- GIVEN a pause that an `event` decision answered WHEN what answered it is written THEN the decision reads `event`
- GIVEN a word that the engine does not write there, followed by `:` and a declared unit WHEN the line is written THEN the word is in no report

### LRF-B24 A report of a defect record names no check and no judge that did not fail it

WHEN the loop builds a report of a finding of a defect record ([PPD-B17](post-pass-defect-records.spec.md)) that holds no failed id THE loop SHALL write no line that says a check failed it or a judge blocked it.

- GIVEN such a finding at a unit with no failed check and no block WHEN its issue and its "seen again" comment are read THEN neither holds a line that names a judge's block or a failed check, and the requirement line names the criterion

## Acceptance criteria

- LRF-AC1 (LRF-B1, LRF-B2): A fixture lists every field of the title, the labels and each section of a filed issue body and of a "seen again" comment with its type from the closed list, the fields of a fixture filing are exactly those listed, each value that it writes is admitted by the type of its field (the operating system's name and its release being two fields), and a field that would hold the text of a judge's answer fits no type
- LRF-AC2 (LRF-B3, LRF-B4, LRF-B5, LRF-B6, LRF-B7): A fixture value of each type that the type does not admit (a word of letters and digits that no declaration of the workflow and no assignment of the engine names, a word with a space, a name of 65 characters, a model name with `@`, a version with a space, a time given as words, a digest with a letter after `f`, a text with a value of a run inside it) is in no report, and a value that the type admits is written
- LRF-AC3 (LRF-B3, LRF-B4, LRF-B5, LRF-B6, LRF-B7, LRF-B9): A fixture run whose request, prompts, step outputs, judge answers, review remarks and the facts of statements that a criterion cannot be met, stated by a check or by a judge, carry canary strings, some of them a word of letters and digits, leaves no canary in any title, label, body or comment of the reports of each cause that files, with no model session, as [SEC-B2](security.spec.md) requires
- LRF-AC4 (LRF-B8): A fixture finding whose built report holds a field the list does not declare, put there by a writer of the fixture, once with a credential-shaped word as its value, and one whose built report shows a declared field under another heading, each leave no issue, no comment, no outbox entry and no draft, one `loop_result` record with op `undeclared_field` that holds the field's name, its section and the fingerprint, and a withheld report with the reason `undeclared_field`, in a filing and in a dry run, and a finding whose report holds only declared fields is filed
- LRF-AC5 (LRF-B9): Against a fake code host, the title and `## Summary` of a fixture `judge_blocked` finding show a criterion that the workflow declares, show the fixed word of LIT-B3 for an undeclared word of letters and digits, and show the fixed word for the detail of a code that the list of causes lacks
- LRF-AC6 (LRF-B10, LRF-B11, LRF-B12, LRF-B13, LRF-B14, LRF-B15, LRF-B16, LRF-B17): Against a fake code host, a fixture run log written in the keys an engine run writes (a check with its result, a judgement with its statuses, a gate with its verdict), for each cause that files, leaves in its issue and in its "seen again" comment six lines in the order of LRF-B10, each answered from the fixture's records or reading `not recorded`: the cause, class and the verdicts of the unit's `gate` records, the unit with its attempt and visit and `not recorded` for an item no declaration names, the declared criterion ids, the versions, executor and model, the two costs, and the decision, reason and feedback; a unit with a check and a judgement and no `gate` record reads `not recorded` for its verdicts; no zero and no empty list stands for a missing fact
- LRF-AC7 (LRF-B18, LRF-B19): A fixture finding of a cause code that no entry lists is classed `fault` of the `engine` side, and its issue and its comment answer each question that its fixture records allow and read `not recorded` for each part that those records cannot answer
- LRF-AC8 (LRF-B20): A fixture loop child that withholds two reports for an undeclared field and one as `muted` leaves a `loop_summary` with `undeclared_field` 2 and `withheld` 3, and one that withholds none leaves no `undeclared_field`
- LRF-AC9 (LRF-B4, LRF-B5, LRF-B22): For each `enum`, `model name` and `tool name` field of the list, a fixture whose records hold in that field's position a single word of letters and digits that no closed list holds leaves the word in no report and still files the report, and a word that its closed list holds, or that an executor reported for a model, is written there
- LRF-AC10 (LRF-B3, LRF-B21): A fixture run whose records hold a canary word as an item, as a failed id and as a blocker that no declaration names, in the name of a session of a map unit that holds the item and as the alias of its thread leaves each canary in no report and the failed id in the findings the run leaves, and a criterion that the workflow declares, the thread's id and the name of a session of a unit that is no map unit are written
- LRF-AC11 (LRF-B23): A check that reads the engine's own definition of each word it writes for the way a unit is entered and for a decision finds each word in the closed list of its field and fails for a word that the list lacks; a fixture run log in which a unit was entered by a join, by a rerun and by a trip back from a declared unit, and a fixture ledger in which pauses were answered by an `event`, an `answer` and an applied deadline, show each of those words in the report
- LRF-AC12 (LRF-B3): Against a fake code host, the name of an output that a unit declares, named by a judgement's `defect_in`, is written in a report, and the name of an output that no unit declares is in no report
- LRF-AC13 (LRF-B24, LRF-B13, LRF-B15): Against a fake code host, the issue of a fixture `defect:<kind>:<criterion>` finding with no judge block names the criterion as its requirement, holds no line of a judge's block or a failed check, and shows its run cost as figures in USD with their words and no raw structure

## Open questions

- Should a report of a segment that ended without a pause say `not recorded` for what answered it, or a word of its own such as `no pause`? Until answered: `not recorded`, as LRF-B17 states. Owner: engine owner.
