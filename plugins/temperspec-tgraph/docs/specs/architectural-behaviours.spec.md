# Architectural behaviours

## Purpose

What the workflow does with a request that asks for the opposite of what a repository's architecture rests on. A repository marks a spec *architectural* by making `Kind: architecture` the first non-blank line after the spec's title, and each behaviour of that spec is an *architectural behaviour*. A task *touches* one when meeting a criterion would change, add to or rely on the result its sentence states. A criterion *conflicts* with a behaviour, or with a decision record, when meeting it would make the behaviour's sentence, or the record's decision, false. The triage note lists the architectural behaviours the task touches, and a conflict with one of them, or with an accepted decision record, is an owner decision: the owner's answer, or its default, says whether the criterion or the existing behaviour stands. The truth ranking keeps its order: a conflict is asked of the owner before the lower source is read as the defect. A decision record that changes any part of an accepted record's decision replaces that record whole, one that only draws a boundary the accepted record did not address stands beside it, and none overrides an accepted record in part. A decision record's *pointer line* is one line directly under its title that names a spec or another decision record by its path. A document *names* a record *by its path* when a link or a code span in it holds that path, from the repository root or relative to the document's folder, and a pointer line also names it by the path written in plain text; a title in prose names none. The owner who reads a run's pull request and whoever writes a request depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `owner-questions.spec.md`: the pause that asks an owner decision (OWQ-B3) and the `Decisions` line of the hand-off (OWQ-B10)
- `conversation.spec.md`: what a step does with an owner decision under `never` (CONV-B5)
- `file-spec-index.spec.md`: the specs that own the files a plan row changes (FSI-B2, FSI-B4)

## Does not own

- The form of the triage note, its route and the owner sorting of its gaps: `triage.spec.md`
- The hand-off's other sections and the rest of the discovery check: `discovery.spec.md`
- What the capability list prints for each spec: `capability-list.spec.md`

## Behaviours

### ABH-B1 The triage note lists the architectural behaviours a task touches

WHEN the repository holds an architectural spec THE triage step SHALL write into the triage note a section `Architectural behaviours` that holds one row for each architectural behaviour the task touches, with the behaviour's id, the word `meets` or `conflicts` and one line saying why, or that holds the single word `None`.

- GIVEN an architectural spec and a task whose criteria rely on one of its behaviours and would make another one false WHEN triage writes the note THEN the section holds two rows, one that says `meets` and one that says `conflicts`, each with its behaviour's id and one line of why
- GIVEN an architectural spec and a task that touches none of its behaviours WHEN triage writes the note THEN the section holds the word `None`
- GIVEN a repository with no architectural spec WHEN triage writes the note THEN the note holds no `Architectural behaviours` section

### ABH-B2 A note with no list fails the triage check

WHEN the repository holds an architectural spec and the triage note has no section `Architectural behaviours` THE triage check SHALL fail the note and name the section.

- GIVEN an architectural spec and a note without the section WHEN the triage check runs THEN it fails and names `Architectural behaviours`
- GIVEN an architectural spec and a note whose section holds `None` WHEN the check runs THEN it does not fail for the section
- GIVEN a repository with no architectural spec and a note without the section WHEN the check runs THEN it does not fail for the section

### ABH-B3 A row for an id no architectural spec defines fails the triage check

WHEN a row of the section `Architectural behaviours` names an id that no architectural spec defines THE triage check SHALL fail the note and name the id.

- GIVEN a row that names an id that no spec defines WHEN the check runs THEN it fails and names the id
- GIVEN a row that names the id of a behaviour of a spec that carries no mark WHEN the check runs THEN it fails and names the id
- GIVEN a row that names the id of a behaviour of an architectural spec WHEN the check runs THEN it does not fail for the id

### ABH-B4 A `conflicts` row names its criterion

WHEN a row says `conflicts` THE triage step SHALL name in the row the number of each acceptance criterion that conflicts with the behaviour.

- GIVEN criterion 3, which would make a behaviour false WHEN triage writes the row of that behaviour THEN the row says `conflicts` and names criterion 3
- GIVEN criteria 2 and 5, which would each make the behaviour false WHEN triage writes its row THEN the row names criterion 2 and criterion 5

### ABH-B5 The criterion of a `conflicts` row stands as the task states it

WHEN a row says `conflicts` THE triage step SHALL keep the criterion it names in the section `Acceptance criteria` of the note in the words and under the number the task gives it, not reworded, not dropped and not marked.

- GIVEN a criterion that conflicts with a behaviour WHEN triage writes the note THEN the criteria section holds it word for word under its number, with no mark beside it, and holds every other criterion too
- GIVEN a criterion that conflicts with a behaviour and a criterion that does not WHEN triage writes the note THEN both stand under their numbers as the task gives them

### ABH-B6 A `conflicts` row is an owner decision

WHEN a row says `conflicts` THE triage step SHALL write an owner decision for it that names the behaviour's id and the criterion's number and offers two options: follow the criterion and change the behaviour in the same run, or keep the behaviour and stop for a changed request.

- GIVEN a `conflicts` row for a behaviour and criterion 3 WHEN triage writes the note THEN the gap list holds a row for the decision, sorted as an owner decision, that names the behaviour's id and criterion 3, and `Owner decisions` holds its entry with the two options
- GIVEN a section whose rows all say `meets` WHEN triage writes the note THEN no owner decision comes from the section
- GIVEN `blocking` and a `conflicts` row WHEN the run pauses THEN the pause holds a choice question for its owner decision ([OWQ-B3](owner-questions.spec.md))

### ABH-B7 The default of such a decision keeps what exists

WHEN triage writes the entry of an owner decision of ABH-B6 or ABH-B10 THE triage step SHALL make the option that keeps the behaviour or the record and stops for a changed request the default of the entry.

- GIVEN a `conflicts` row WHEN triage writes the entry of its decision THEN the default is the option that keeps the behaviour and stops
- GIVEN a criterion that conflicts with an accepted decision record WHEN triage writes the entry of its decision THEN the default is the option that keeps the record and stops

### ABH-B8 A `conflicts` row with no owner decision fails the triage check

WHEN a row says `conflicts` and no owner decision of the note names its behaviour's id THE triage check SHALL fail the note and name the id.

- GIVEN a `conflicts` row for a behaviour and a note whose owner decisions name no such id WHEN the check runs THEN it fails and names the behaviour's id
- GIVEN a `conflicts` row and an owner decision that names its id WHEN the check runs THEN it does not fail for the row
- GIVEN a row that says `meets` and no owner decision that names its id WHEN the check runs THEN it does not fail for the row

### ABH-B9 A decision record is accepted when the base branch holds it and no record replaces it

WHEN the triage step decides whether a decision record is accepted THE triage step SHALL count the record as accepted when the run's base branch holds it and no other record there replaces it (ABH-B18, ABH-B19).

- GIVEN a record on the base branch that no other record there replaces, one that another record there only names included WHEN triage decides THEN the record is accepted
- GIVEN a record on the base branch that another record there replaces WHEN triage decides THEN the record is not accepted
- GIVEN a record that a branch other than the base branch holds and the base branch does not WHEN triage decides THEN the record is not accepted

### ABH-B10 A conflict with an accepted record is an owner decision

WHEN the triage step has read an accepted decision record and a criterion conflicts with it THE triage step SHALL write an owner decision that names the record by its file name and the criterion by its number and offers two options: follow the criterion and replace the record in the same run, or keep the record and stop for a changed request.

- GIVEN an accepted record and a criterion that would make its decision false WHEN triage writes the note THEN the gap list holds a row for the decision, sorted as an owner decision, that names the record's file and the criterion's number, and `Owner decisions` holds its entry with the two options
- GIVEN a record that is not accepted and a criterion that would make its decision false WHEN triage writes the note THEN no owner decision is written for the record
- GIVEN an accepted record and a criterion that agrees with its decision WHEN triage writes the note THEN no owner decision is written for the record

### ABH-B11 Following the criterion changes what it conflicts with in the same run

WHEN the discovery step closes an owner decision of ABH-B6 or ABH-B10 on following the criterion THE discovery step SHALL change in the same run what the criterion conflicts with: the behaviour in its spec, or the accepted record by a record that replaces it whole (ABH-B17, ABH-B20).

- GIVEN a decision of ABH-B6 closed on following the criterion WHEN discovery ends THEN the architectural spec states the behaviour as the criterion needs it
- GIVEN a decision of ABH-B10 closed on following the criterion WHEN discovery ends THEN a new record replaces the accepted one whole, the accepted record gains only a pointer line to the new record, and each spec that names the accepted record is changed as ABH-B21 states

### ABH-B12 Keeping what exists ends the discovery step blocked, with nothing written

WHEN the discovery step closes an owner decision of ABH-B6 or ABH-B10 on keeping the behaviour or the record THE discovery step SHALL end blocked, asking for a changed request that names the criterion by its number and the behaviour by its id or the record by its file name, with no spec, decision record or research note written.

- GIVEN a decision of ABH-B6 answered by keeping the behaviour WHEN discovery ends THEN it ends blocked and names the criterion and the behaviour's id, and the architectural spec is as the base branch holds it
- GIVEN `never` and a decision of ABH-B6 WHEN discovery closes it on its default THEN it ends blocked in the same way, as [CONV-B5](conversation.spec.md) states
- GIVEN a decision of ABH-B10 answered by keeping the record WHEN discovery ends THEN it ends blocked and names the criterion and the record's file, and no decision record is written

### ABH-B13 The hand-off lists the state of each architectural behaviour

WHEN the triage note's section `Architectural behaviours` lists a behaviour THE discovery step SHALL give its hand-off a section `Architectural behaviours` with one line for each listed id and its state once the step's documents are written: `met` when the row says `meets` and the behaviour is as the base branch holds it, `changed` when the step changed it, `kept` when the decision on its conflict kept it.

- GIVEN a note that lists one `meets` row and one `conflicts` row whose decision followed the criterion WHEN the hand-off is written THEN its section has two lines, one with the state `met` and one with the state `changed`
- GIVEN a `conflicts` row whose decision kept the behaviour WHEN discovery ends blocked THEN the hand-off's line for the behaviour says `kept`
- GIVEN a note whose section holds `None` WHEN the hand-off is written THEN the hand-off needs no section `Architectural behaviours`

### ABH-B14 A hand-off that lost a row fails the discovery check

WHEN the triage note's section lists an id that the hand-off's section `Architectural behaviours` has no line for THE discovery check SHALL fail the hand-off and name the id.

- GIVEN a note that lists two ids and a hand-off with a line for one of them WHEN the discovery check runs THEN it fails and names the other id
- GIVEN a note that lists an id and a hand-off with no section `Architectural behaviours` WHEN the check runs THEN it fails and names the id
- GIVEN a note that lists two ids and a hand-off with a line for each WHEN the check runs THEN it does not fail for the section

### ABH-B15 A conflict is put to the owner before the lower source is read as the defect

WHEN a judge of the workflow is briefed, or a step reads the documents rule, THE workflow SHALL put into what it reads one sentence that says that a criterion that conflicts with an architectural behaviour or an accepted decision record is asked of the owner before the spec or the record is read as the defect.

- GIVEN the brief of each judge of the workflow WHEN a person reads it THEN it holds that sentence and the truth ranking in its order: the criteria, then specs and decision records, then the plan, then the code
- GIVEN the documents rule WHEN a person reads its truth ranking THEN it holds the same sentence and the same four sources in the same order

### ABH-B16 A row the check cannot read fails the triage check

WHEN the section `Architectural behaviours` holds a list item that is not in the row form of ABH-B1, or holds neither a row nor the word `None`, THE triage check SHALL fail the note, name the section and, for a list item, quote it.

- GIVEN a list item whose id is followed by a word other than `meets` or `conflicts` WHEN the check runs THEN it fails, names the section and quotes the item
- GIVEN a list item that says `conflicts` after a dash where the row form has its colon WHEN the check runs THEN it fails and quotes the item, whatever the owner decisions of the note
- GIVEN a section with a heading and no line under it WHEN the check runs THEN it fails and names the section

### ABH-B17 A decision record stands beside an accepted one or replaces it whole

WHEN the discovery step writes a decision record that changes any part of an accepted record's decision, or that only draws a boundary the accepted record did not address, THE discovery step SHALL give the new record the relation the case calls for and no other: replacing the accepted record whole for a change to any part of its decision, standing beside it for a boundary alone.

- GIVEN a new decision that only limits a case that an accepted record's decision left open WHEN discovery writes the record THEN the record stands beside the accepted record (ABH-B18)
- GIVEN a new decision that changes one of the three rules that an accepted record's decision holds WHEN discovery writes the record THEN the record replaces the accepted record whole (ABH-B19, ABH-B20)

### ABH-B18 Two records whose pointer lines name each other stand beside each other

WHEN each of two decision records has a pointer line that names the other by its path THE workflow SHALL read the two as standing beside each other, so that neither replaces the other, whatever words their `Context` holds about replacing.

- GIVEN two records on the base branch whose pointer lines name each other and whose `Context` says that one does not replace the other WHEN triage decides whether they are accepted THEN both are accepted
- GIVEN two records on the base branch whose pointer lines name each other and whose `Context` has `replaces` before a link to the other WHEN triage decides THEN both are accepted
- GIVEN a record whose pointer line names a second record that has no pointer line naming the first, and whose `Context` has `replaces` before a link to the second WHEN triage decides THEN the two do not stand beside each other and the second is not accepted

### ABH-B19 A record replaces the record its Context names after `replaces`, and no other

WHEN a sentence of a decision record's `Context` holds `replaces` or `supersedes` followed, with nothing between but spaces and, where written, the words `the record` or `the decision record`, by a link or a code span that names another record by its path, and the two records do not stand beside each other, THE workflow SHALL read the first record as replacing the named record, and not as replacing a record that its `Context` only names or one named after `neither replaces`, `nor replaces` or `never replaces` (or the same words with `supersedes`).

- GIVEN a record whose `Context` has `replaces` before a link to a record `a` and names a record `b` in another sentence WHEN triage decides whether `a` and `b` are accepted THEN `a` is not accepted and `b` is accepted
- GIVEN a record whose `Context` says that it does not replace a record `a` that it names WHEN triage decides whether `a` is accepted THEN `a` is accepted
- GIVEN a record with a table outside its `Context` that lists a record `a` as replaced WHEN triage decides whether `a` is accepted THEN `a` is accepted

### ABH-B20 A record that replaces another restates what still holds

WHEN a decision record replaces another record THE discovery step SHALL restate in the new record every part of the replaced decision that still holds, so that the new record is read without the replaced record.

- GIVEN an accepted record whose decision holds three rules and a new decision that changes one of them WHEN discovery writes the replacing record THEN the record states the changed rule and the two rules that still hold
- GIVEN a replacing record that states only the rule it changes WHEN the discovery judge reads it THEN the judge does not count the record as settling its gap

### ABH-B21 A replacement changes the specs that name the replaced record in the same run

WHEN the discovery step writes a decision record that replaces an accepted record THE discovery step SHALL change in the same run every spec that names the replaced record by its path, so that each of them states the decision as the new record gives it, names the new record and does not name the replaced record.

- GIVEN two specs that name an accepted record by a link and a new record that replaces it WHEN discovery ends THEN each spec states the decision as the new record gives it, names the new record and does not name the replaced record
- GIVEN a spec that names the replaced record and is as the base branch holds it WHEN the discovery check runs THEN the check fails and names the spec, the replaced record and the new record
- GIVEN a spec that mentions the replaced record's title with no link and no code span that names its path WHEN the discovery check runs THEN the check does not read the spec as naming the record

### ABH-B22 A spec states what is verified and a record gives the reason

WHEN a judge of the workflow is briefed, or a step reads the decision rule, THE workflow SHALL put into what it reads one sentence that says that a spec states what is verified, a decision record gives the reason for it, and a record that another record replaces is read as the reason for an earlier decision and never as a requirement.

- GIVEN the brief of each judge of the workflow WHEN a person reads it THEN it holds that sentence beside the truth ranking of ABH-B15
- GIVEN the decision rule WHEN a person reads it THEN it holds the same sentence

### ABH-B23 The plan judge is given the architecture of the files a plan changes

WHEN the plan check reads a plan whose task rows name files THE plan check SHALL give the plan judge, for each owner of those files in the file-to-spec index (FSI-B2, FSI-B4), the spec's architectural behaviours when it is marked, its `Does not own` rows and the accepted decision records it names by path, each with the rows and files it owns.

- GIVEN a row for `src/engine/run.py`, owned by a marked spec that names a record by its path WHEN the plan check runs THEN its evidence holds the row, the file, each behaviour of that spec with its sentence and the record's path
- GIVEN a row whose file no spec owns WHEN the plan check runs THEN its evidence holds nothing for that row's file

### ABH-B24 A plan row that contradicts the architecture of its file is a blocker

WHEN a plan row's change would make false an architectural behaviour, a `Does not own` row or an accepted decision record that the plan judge was given for the row's file THE plan judge SHALL grade `ts-plan-arch` unmet, naming the row, the file and the behaviour or record.

- GIVEN a row that makes an engine file name a workflow package, owned by a spec whose architectural behaviour says the engine names no workflow WHEN the plan judge grades THEN `ts-plan-arch` is unmet and names the row, the file and the behaviour
- GIVEN a plan whose rows keep every behaviour and record given WHEN the plan judge grades THEN `ts-plan-arch` is met

### ABH-B25 A plan with no architecture to check is not graded on it

WHEN no owner of a file the plan's rows name is marked architectural, holds a `Does not own` row or names an accepted decision record THE plan check SHALL record `ts-plan-arch` not applicable, with the reason.

- GIVEN a repository with no marked spec and no spec that owns a file of the plan WHEN the plan check runs THEN `ts-plan-arch` is not applicable
- GIVEN a complex plan, which has no task rows at the plan step WHEN the plan check runs THEN `ts-plan-arch` is not applicable

## Acceptance criteria

- ABH-AC1 (ABH-B1): On a repository with an architectural spec the triage note has a section `Architectural behaviours` with one row for each behaviour the task touches, each row holding the behaviour's id, `meets` or `conflicts` and one line of why, or holding the word `None`; on a repository with no architectural spec the note has no such section
- ABH-AC2 (ABH-B2, ABH-B3, ABH-B16): On a repository with an architectural spec the triage check fails a note with no such section, naming it, a row whose id no architectural spec defines, naming the id, a list item of the section that is not in the row form, quoting it, and a section that holds neither a row nor `None`; it fails neither a section that holds `None` nor, on a repository with no architectural spec, a note with no such section
- ABH-AC3 (ABH-B4, ABH-B5): A row that says `conflicts` names the number of its criterion, and that criterion stands in the note under its number in the task's own words with no mark beside it, together with every other criterion
- ABH-AC4 (ABH-B6, ABH-B7, ABH-B8): A `conflicts` row has an owner decision that names the behaviour's id and the criterion's number, with the two options and the default that keeps the behaviour, and the triage check fails a `conflicts` row that has none, naming the behaviour's id
- ABH-AC5 (ABH-B9, ABH-B10): A criterion that conflicts with a record that the base branch holds and no record there replaces has an owner decision with the two options and the default that keeps the record, and none is written for a record that another record replaces or that the base branch does not hold
- ABH-AC6 (ABH-B11, ABH-B12): A decision closed on following the criterion leaves the behaviour changed in its spec, or the record replaced whole by a new one with each spec that names it changed (ABH-B21); a decision closed on keeping, by an answer or by its default, ends the discovery step blocked with the criterion and the id or file named and no spec, decision record or research note written
- ABH-AC7 (ABH-B13, ABH-B14): The hand-off of a note that lists behaviours has a section `Architectural behaviours` with a line holding the state `met`, `changed` or `kept` for each listed id, and the discovery check fails a hand-off that has no line for a listed id, naming the id
- ABH-AC8 (ABH-B15): The documents rule and the brief of each judge hold the same sentence about a criterion that conflicts with an architectural behaviour or an accepted record, and keep the truth ranking's four sources in their order
- ABH-AC9 (ABH-B17, ABH-B20): The decision rule, the fill-in template generated from it, the triage and discovery briefs and the texts of the judges that say how a decision record is written or read each say that a new record stands beside an accepted one, each of the two carrying a pointer line that names the other, or replaces it whole and restates the parts that still hold, and that it has no third relation to it
- ABH-AC10 (ABH-B18): Two records that the base branch holds and whose pointer lines name each other are both accepted, whatever words their `Context` holds about replacing, and a record whose pointer line names a second record that has no pointer line naming it is not read as standing beside it
- ABH-AC11 (ABH-B19): A record whose `Context` has `replaces` or `supersedes` before a link to a record leaves that record not accepted and every other record its `Context` names accepted, and a record whose `Context` says that it does not replace a record, or that lists one in a table outside its `Context`, leaves that record accepted
- ABH-AC12 (ABH-B21): A run that wrote a record replacing an accepted record changes each spec that named the replaced record to name the new record and not the replaced one, and the discovery check fails a run that leaves a spec naming the replaced record, with a finding that names the spec, the replaced record and the new record
- ABH-AC13 (ABH-B22): The decision rule and the brief of each judge hold the same sentence about what a spec states, what a decision record gives and a record that another record replaces, and the briefs keep the truth ranking's four sources in their order
- ABH-AC14 (ABH-B23): The plan check's evidence holds, for a fixture row whose file a marked spec owns, the row, the file, the spec's architectural behaviours, its `Does not own` rows and the path of a decision record it names, and nothing for a row whose file no spec owns
- ABH-AC15 (ABH-B24): The plan judge's seed in which a row makes an engine file name a workflow package expects `ts-plan-arch` unmet, its seed with a plan that keeps the rule expects it met, and both are listed under the criterion's seeds
- ABH-AC16 (ABH-B25): The plan check records `ts-plan-arch` not applicable with its reason on a fixture repository with no marked spec and no owning spec, and on a complex plan
