# Stop document full form

## Purpose

The full form of the stop document ([STD-B1](stop-document.spec.md)): what `why <thread> --full` prints so that a person or a program learns, in one read, everything that stopped a thread. It gives every blocker of a pause as the gate listed it, the blockers of the newest pause that a decision answered, the reply a step stopped itself with, and every question of an ask with its kind, whole text and answered mark. These texts are not clipped and the text form is not bounded; every other form of the stop document keeps its clip and its bound. The full form writes nothing, starts nothing and is local text: only this read prints it.

## Depends on

- `ask-unit.spec.md`: the kinds of a question and its answered mark (ASK-B5, ASK-B8)
- `gate-and-human.spec.md`: a pause lists a bounded number of blockers, each bounded, and the number left out (HUM-B22)
- `gate-judgement-files.spec.md`: the grades a run keeps and the judge's silence (GJF-B1, GJF-B11)
- `loop-report-fields.spec.md`: the fields a loop report holds (LRF-B1)
- `prompt-rendering.spec.md`: a step's blocked line and its claim of a fault of another unit (PRM-B11)
- `published-run-rows.spec.md`: the facts a published run row holds (PRR-B3)
- `run-detail-document.spec.md`: the line of a blocker and the pauses a decision answered (RDD-B24, RDD-B27)
- `security.spec.md`: scrubbing, the publish boundary and the readers of session logs (SEC-B8, SEC-B9, SEC-B10)
- `stop-document.spec.md`: the stop document, its facts, its clip, the unit and attempt it names (STD-B1, STD-B2, STD-B3, STD-B7, STD-B10, STD-B12, STD-B13, STD-B18, STD-B19, STD-B20, STD-B26)
- `stop-document-bound.spec.md`: the count of what is left out and the bound of the text form (STD-B21, STD-B22)
- `stop-document-run-facts.spec.md`: the last pause that was answered (SDR-B8)
- `supervision-cost.spec.md`: the supervision journal holds no text of a run (SCO-B17)

## Does not own

- The facts of the default stop document, their clip and their keys: `stop-document.spec.md`
- The bound of the text form and the counts of what is left out: `stop-document-bound.spec.md`
- What a gate lists in a pause and how it bounds the blockers: `gate-and-human.spec.md`
- How a question is declared, kept and answered: `ask-unit.spec.md`
- The answered pauses of the detail document and their clip: `run-detail-document.spec.md`
- How a blocked line and a claim are read from a step's reply: `prompt-rendering.spec.md`
- Who may open session logs and what a published document may hold: `security.spec.md`

## Behaviours

### SDF-B1 The full form of the stop document

WHEN `why <selector> --full [--json]` names a thread that is not running and whose checkpoint can be read THE engine CLI SHALL print the document of [STD-B1](stop-document.spec.md) with the texts of SDF-B5 to SDF-B8 not clipped as [STD-B20](stop-document.spec.md) clips them, the facts of SDF-B6 and SDF-B7 added, the text form not bounded as [STD-B22](stop-document-bound.spec.md) bounds it, and exit 0.

- GIVEN a thread paused at an escalation WHEN `why <thread> --full` runs THEN it prints the facts `why <thread>` prints and exits 0
- GIVEN that thread WHEN `why <thread> --full --json` runs THEN it prints one JSON document whose first key is `schema_version` and which holds each key STD-B1 names
- GIVEN a pause whose blockers take more characters in the text form than the bound of STD-B22 allows WHEN `why <thread> --full` runs THEN the text form holds all of them and leaves no item out for its size

### SDF-B2 A thread with no stop document reads as it does without the option

WHEN `why <selector> --full [--json]` names a thread whose run lock is held, or whose checkpoint cannot be read, THE engine CLI SHALL print what `why` prints for it ([STD-B2](stop-document.spec.md), [STD-B26](stop-document.spec.md)).

- GIVEN a thread whose run lock is held WHEN `why <thread> --full` runs THEN it prints the one line that `why <thread>` prints and no stop document
- GIVEN a thread whose checkpoint file is not a database WHEN `why <thread> --full --json` runs THEN it prints the document that `why <thread> --json` prints, with the state `unreadable` and an `error`

### SDF-B3 Only the full form gives the whole texts

WHEN a stop document is printed by `why` without `--full`, by `wait` or `attention`, at the exit of `run`, `resume` or `rerun`, or in the `stop` key of a JSON outcome THE engine CLI SHALL give it as [STD-B1](stop-document.spec.md) gives it, clipped as [STD-B20](stop-document.spec.md) says and bounded as [STD-B22](stop-document-bound.spec.md) says, with no `answered_pause`, no `statement` and no `kind` or `answered` key in a question.

- GIVEN a run that pauses at an escalation whose blocker's problem is longer than the clip of STD-B20 WHEN `run --json` exits 3 and `why <thread>`, `wait <thread>` and `attention` run THEN each shows that problem clipped as STD-B20 says
- GIVEN a pause whose blockers take more characters in the text form than the bound of STD-B22 allows WHEN `why <thread>` runs THEN the text form stays within that bound and leaves blockers out
- GIVEN a thread whose pause was answered and which then stopped WHEN `why <thread>` runs without `--full` THEN the document has no `answered_pause` and no `statement`

### SDF-B4 The help names the full form

WHEN `why --help` is printed THE engine CLI SHALL list the option `--full` with a line that names the blockers, the step's statement and the questions that it prints whole.

- GIVEN the verb `why` WHEN `why --help` runs THEN the help lists `--full` and a line that names the blockers, the statement and the questions

### SDF-B5 Each blocker of the pause in full

WHEN the full form is printed for a thread paused at a gate whose pause holds blockers THE engine CLI SHALL give in `pause.blockers` each blocker the pause holds as one numbered line in the order the pause holds them, joined by spaces when it has several lines ([RDD-B24](run-detail-document.spec.md)), with its criterion, place, problem and fix as [STD-B10](stop-document.spec.md) gives them, scrubbed as [STD-B20](stop-document.spec.md) says and not clipped.

- GIVEN a blocker whose problem is longer than the clip of STD-B20 WHEN `why <thread> --full` runs THEN its line holds the whole problem
- GIVEN a pause whose gate left some of its blockers out ([HUM-B22](gate-and-human.spec.md)) WHEN `why <thread> --full` runs THEN `pause.blockers` holds the blockers the pause lists, numbered in the order it holds them, and `left_out.blockers` is the number the gate left out ([STD-B21](stop-document-bound.spec.md))
- GIVEN a blocker whose problem holds a token that matches an API key pattern WHEN `why <thread> --full` runs THEN no part of the token is in the output

### SDF-B6 The blockers of the newest answered pause in full

WHEN the full form is printed for a thread that is not paused THE engine CLI SHALL give in `answered_pause` the unit, item, kind and reason of the newest pause that a decision answered ([RDD-B27](run-detail-document.spec.md)) at the unit the stop names ([STD-B7](stop-document.spec.md)), or at the unit of `last_pause` ([SDR-B8](stop-document-run-facts.spec.md)) when the stop names none, and in `blockers` each blocker that pause held as SDF-B5 gives one.

- GIVEN a gate that escalated twice with blockers longer than the clip of STD-B20, a person answering the first pause `retry` and the second `stop` WHEN `why <thread> --full` runs on the stopped thread THEN `answered_pause` holds that unit, the kind `escalation`, the second pause's reason and each of its blockers whole, and the text form labels them `answered pause`
- GIVEN a finished thread whose only pause, at a gate, was answered `proceed` WHEN `why <thread> --full` runs THEN `answered_pause` holds that pause's unit, kind, reason and blockers
- GIVEN a thread that no decision answered a pause of, and one whose answered pause's blockers cannot be read WHEN `why <thread> --full` runs THEN the first has no `answered_pause`, and the second has `answered_pause.blockers` null and the text form says `not recorded` ([STD-B19](stop-document.spec.md))

### SDF-B7 The statement a step stopped itself with

WHEN the full form is printed for a thread whose stop names a unit whose newest attempt ([STD-B13](stop-document.spec.md)) ended with a blocked line or with a claim of a fault of another unit ([PRM-B11](prompt-rendering.spec.md)) THE engine CLI SHALL give in `statement` the step's reply as `text`, whole as SDF-B11 records it, scrubbed and marked as the step's own words, with the `unit` and `attempt` it belongs to and, for a claim, the `claimed_unit`.

- GIVEN a step that ended its reply with a blocked line and so paused with the reason `blocked` WHEN `why <thread> --full` runs THEN `statement.text` holds its reply whole, `statement.source` is `step`, `statement.unit` and `statement.attempt` are its unit and attempt, there is no `claimed_unit`, and the text form says that the words are the step's own
- GIVEN a step that claimed a fault of a unit its gate lists, and one that claimed a fault of a unit its gate does not list WHEN `why <thread> --full` runs on each THEN each `statement` names the claimed unit in `claimed_unit`
- GIVEN a thread paused with the reason `blocked` that records no reply of that attempt, and a thread paused at a failed check WHEN `why <thread> --full` runs on each THEN the first has `statement.text` null and the text form says `not recorded`, and the second has no `statement`

### SDF-B8 Each question of an ask in full

WHEN the full form is printed for a thread paused at an ask THE engine CLI SHALL give in `pause.questions`, in place of the list of [STD-B12](stop-document.spec.md), each question of the ask, answered or not, in the order the ask declares them, with its `name`, `kind`, whole `text`, `choices`, `default`, `required` flag and `answered` mark, scrubbed as [STD-B20](stop-document.spec.md) says and with no word that the question does not hold.

- GIVEN an ask of a question whose text is longer than the clip of STD-B20 and holds its option words, one with choices and a default, and one optional WHEN `why <thread> --full` runs THEN each text is given whole, the choices and the default as the question holds them, and the optional one is marked not required
- GIVEN an ask in which one question was answered by an accepted resume WHEN `why <thread> --full` runs THEN that question is marked `answered` and the others are not
- GIVEN a question that holds no choices and no default WHEN `why <thread> --full` runs THEN it gives none, and the output holds no option text and no consequence line that no question holds

### SDF-B9 No published document holds the whole texts

WHEN a loop report ([LRF-B1](loop-report-fields.spec.md)), a published run row ([PRR-B3](published-run-rows.spec.md)), a finding, a ledger row, a filed-issue body ([SEC-B9](security.spec.md)) or a supervision journal ([SCO-B17](supervision-cost.spec.md)) is built for a thread THE engine SHALL hold in it no blocker's problem or fix, no step's statement and no question's text that the full form prints whole, and no key that names them.

- GIVEN a canary past the clip of STD-B20 in a blocker's problem, in a step's statement and in a question's text WHEN the loop report, the published run row, the findings and ledger rows, the filed-issue body and the supervision journal of the thread are built THEN none holds the canary
- GIVEN the same thread WHEN those documents are built THEN none holds a key for the whole blockers, the statement or the questions

### SDF-B10 The statement comes from what the thread records

WHEN the full form gives a step's statement THE engine CLI SHALL read it from what the thread records of the attempt and open no session log (`raw.jsonl`, `activity.jsonl`; [SEC-B10](security.spec.md)).

- GIVEN a session log that holds a canary which the recorded reply does not hold WHEN `why <thread> --full` runs THEN the output holds no part of the canary
- GIVEN a thread whose session logs were removed WHEN `why <thread> --full` runs THEN it gives the statement it gives for a thread that holds them

### SDF-B11 A step's reply is kept with its attempt

WHEN a step's attempt ends THE engine SHALL record for its unit the step's reply scrubbed ([SEC-B8](security.spec.md)), on one line and cut to 8,000 characters ending in `…` when longer, and the blocked line or the claim of a fault of another unit that the reply ended with, in place of those of any earlier attempt of the unit.

- GIVEN a unit whose attempt 1 ended with a blocked line and whose attempt 2 ended with none WHEN the thread stops after attempt 2 THEN `why <thread> --full` gives no `statement` for the unit
- GIVEN a reply of more than 8,000 characters that ends with a blocked line WHEN the attempt ends THEN `why <thread> --full` gives `statement.text` of 8,000 characters ending in `…`
- GIVEN a reply of two lines that holds a token matching an API key pattern WHEN the attempt ends THEN `statement.text` holds the two lines on one line and no part of the token

### SDF-B12 Each grade of the pause's judgement that is not met, in full

WHEN the full form is printed for a thread paused at a gate whose last judgement graded a criterion other than MET or N/A THE engine CLI SHALL give in `pause.grades` each such criterion, blockers and warnings, as one numbered line with its criterion, severity, status, evidence, place and fix as the run kept them (GJF-B1), scrubbed as STD-B20 says and not clipped, and `the judge gave none` for a text the judge left empty (GJF-B11).

- GIVEN a gate paused with the blocker `c1` and the warning `w1` graded UNMET, each with evidence, place and fix longer than the clip of STD-B20 WHEN `why <thread> --full` runs THEN `pause.grades` holds both lines with the whole texts
- GIVEN a warning graded UNMET whose judge gave no evidence WHEN `why <thread> --full` runs THEN its line reads `the judge gave none` for the evidence
- GIVEN a thread paused at the approval of a step WHEN `why <thread> --full --json` runs THEN `pause` has no `grades` key

## Acceptance criteria

- SDF-AC1 (SDF-B1, SDF-B2): `why <thread> --full` on a fixture thread paused at an escalation, one paused at an ask and one stopped prints the facts of `why <thread>` with exit 0 and, with `--json`, one JSON document whose first key is `schema_version` and which holds each key STD-B1 names; on a fixture running thread, and on one whose checkpoint file is not a database, it prints in both forms what `why <thread>` prints
- SDF-AC2 (SDF-B3): For a fixture paused at an escalation with a blocker longer than the clip of STD-B20, one paused at an ask with a question longer than that clip and one paused at blockers that take more characters than the bound of STD-B22 allows, `why <thread>`, `wait <thread>`, `attention`, the standard error of the run that paused and the `stop` key of its JSON outcome show each text clipped as STD-B20 says, a text form within that bound and the facts and keys that STD-B1 names, with no `answered_pause`, no `statement` and no `kind` of a question
- SDF-AC3 (SDF-B4): `why --help` lists `--full` with a line that names the blockers, the statement and the questions
- SDF-AC4 (SDF-B5): A fixture thread paused at an escalation whose gate listed fewer blockers than it had (HUM-B22), each listed blocker with a problem longer than the clip of STD-B20, gives with `why --full` the listed blockers as numbered lines in the order the pause holds them, each with its criterion, place, problem and fix whole, `left_out.blockers` the number the gate left out and a last line of the text form that says so, a text form of more characters than the bound of STD-B22 allows with no other item left out for its size, and no part of an API key pattern planted in a blocker
- SDF-AC5 (SDF-B6): A fixture thread whose gate paused twice with blockers longer than the clip of STD-B20 and was answered `retry` and then `stop`, and a fixture finished thread answered `proceed` at a gate, give with `why --full` an `answered_pause` that names the same pause as the last entry of its unit's `answered_pauses` in `status <thread> --detail` ([RDD-B27](run-detail-document.spec.md)) and holds its unit, kind, reason and each blocker whole; a fixture thread that no decision answered a pause of gives no `answered_pause`, and one whose answered pause's blockers cannot be read gives null `blockers` and the text `not recorded`
- SDF-AC6 (SDF-B7): A fixture step that ends its reply with a blocked line and pauses with the reason `blocked`, one that claims a fault of a unit its gate lists and one that claims a fault of a unit its gate does not list give with `why --full` a `statement` whose `text` is its reply whole and scrubbed, `source` `step`, `unit`, `attempt` and, for the two claims, `claimed_unit`; a fixture thread that records no reply of the attempt gives `statement.text` null and the text `not recorded` ([STD-B19](stop-document.spec.md)), and one paused at a failed check gives no `statement`
- SDF-AC7 (SDF-B8): A fixture thread paused at an ask of questions with texts longer than the clip of STD-B20, one answered by an accepted resume, one with choices and a default and one optional, gives with `why --full` each question with its name, kind ([ASK-B5](ask-unit.spec.md)), whole text, choices, default, required flag and answered mark ([ASK-B8](ask-unit.spec.md)); a fixture question whose text holds its option words gives them whole, and the output holds no option text and no consequence line that no question holds
- SDF-AC8 (SDF-B1, SDF-B5, SDF-B6, SDF-B7, SDF-B8): For each fixture of SDF-AC4 to SDF-AC7, every fact of the text form of `why --full` is in the `--json` form with the same value and the same left-out counts, and the JSON form holds no other fact ([STD-B18](stop-document.spec.md))
- SDF-AC9 (SDF-B1, SDF-B2): With the hash and size of every file of a fixture state root and home folder taken before and after, `why --full` and `why --full --json` on a fixture paused, stopped, finished and running thread leave them unchanged and start no session and no process ([STD-B3](stop-document.spec.md))
- SDF-AC10 (SDF-B3, SDF-B9): With a canary planted past the clip of STD-B20 in a fixture blocker's problem, in a fixture step's statement and in a fixture question's text, the loop report, the published run row, the findings and ledger rows, the filed-issue body, the supervision journal and the default stop document of the thread hold the canary in no string, and none of them gains a key for the whole blockers, the statement or the questions
- SDF-AC11 (SDF-B10): A fixture thread whose step's session logs hold a canary that its recorded reply does not hold gives a `statement` with no part of the canary and, with the session logs removed, the same `statement`, and the source test of the readers of session logs ([SEC-B10](security.spec.md)) passes with the code of the full form in place
- SDF-AC12 (SDF-B11): A fixture step whose attempt 1 ends with a blocked line and whose attempt 2 ends with none gives, after attempt 2, no `statement`; a fixture reply of more than 8,000 characters ending with a blocked line gives a `statement.text` of 8,000 characters ending in `…`; a fixture reply of two lines gives its `statement.text` on one line; and an API key pattern planted in a reply is in no part of the output
- SDF-AC13 (SDF-B12): A fixture thread a real run paused at a gate whose scripted judge graded a blocker and a warning UNMET with evidence, place and fix longer than the clip of STD-B20, and another warning UNMET with no evidence, gives with `why --full` and `why --full --json` a `pause.grades` of three entries with the whole texts and `the judge gave none` for the missing evidence, with the same facts in both forms, and a fixture thread paused at an approval has no `grades` key
