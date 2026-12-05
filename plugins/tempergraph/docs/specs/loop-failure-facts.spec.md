# Failure facts of the loop's findings and issues

## Purpose

A finding the loop makes of a failure, and the issue or "seen again" comment that reports it, say what failed in ids, classes and numbers, so that a person who reads the report need not open the run's records. This spec states what a finding holds of it (the error classes of an engine error, the sessions of a digest cause and the figures the cause was computed from), what an issue and a comment show of it under `## Evidence` and in the run-log excerpt (the ids a check failed, the error class, the item of a mapped unit and each criterion of a judgement with its status), which records the excerpt keeps first, and what is shown for a fact that is not held. Every value shown is an id, an enum or a number. Maintainers who triage the loop's issues depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: the criteria a check record names as failed (CHK-B26)
- `contracts.spec.md`: a missing key is read as "not recorded" (CON-B1)
- `friction-causes.spec.md`: the causes of findings and the records they are made from
- `friction-filing-decisions.spec.md`: the ids a finding holds as failed (FFD-B20)
- `judge-and-verdict.spec.md`: the status of a criterion in a judgement (JDG-B13)
- `judge-read-share.spec.md`: the finding for a judge that read little of the change (SRV-B31)
- `loop-issues.spec.md`: the run-log excerpt and what an id is (ISS-B10)
- `map-unit.spec.md`: the item of a mapped unit (MAP-B7)
- `observability-and-cost.spec.md`: the `engine_error` record (OBS-B7)
- `repeat-classes.spec.md`: the repeat class and its signals (RPC-B1)
- `self-improvement.spec.md`: the fingerprint of a finding (SIL-B2)
- `session-review.spec.md`: the session digest and the causes made from it (SRV-B11, SRV-B12)

## Does not own

- The sections of an issue's body and their order, the pattern figures on the evidence line and what an issue says was answered at a pause: `loop-issues.spec.md`
- Which findings file, and the rule that a finding must name a failing thing: `friction-filing-decisions.spec.md`
- Which records make which cause: `friction-causes.spec.md`
- What is shown for a cause whose detail is no id: `loop-issue-text.spec.md`

## Behaviours

### LFF-B1 An engine error names its error classes

WHEN the loop makes a finding `engine_error` THE loop SHALL give it `errors`: the classes that the `engine_error` records it was made from ([OBS-B7](observability-and-cost.spec.md)) name, each an id as [ISS-B10](loop-issues.spec.md) describes one, each once, in alphabetical order, at most 20, and no field when none is named.

- GIVEN a unit with one `engine_error` record that names the class `workspace_refused` WHEN the segment exits THEN the finding `engine_error` of the unit holds `errors` `workspace_refused`
- GIVEN a unit with two such records that name the classes `workspace_refused` and `ValueError` WHEN the segment exits THEN one finding `engine_error` of count 2 holds both classes
- GIVEN two segments of one thread whose errors at one unit name different classes WHEN the thread's findings are read THEN the findings have one fingerprint ([SIL-B2](self-improvement.spec.md))

### LFF-B2 A finding made from session digests names its sessions

WHEN the loop makes a finding from the digests of the segment's sessions ([SRV-B12](session-review.spec.md), [SRV-B31](judge-read-share.spec.md)) THE loop SHALL give it `sessions`: one entry for each session whose digest it was made from, at most 20, holding the session's key, and no field when no session of the segment made it.

- GIVEN a step session whose digest holds an idle span WHEN the segment exits THEN the finding `idle_burn` of its unit holds `sessions` with the key of that session
- GIVEN two sessions of one unit whose digests each hold a failed repeat WHEN the segment exits THEN one finding `tool_repeat` of count 2 holds the keys of both
- GIVEN a skill that a unit declares and that no run of it used WHEN the finding `declared_unused` is made THEN it holds no `sessions`

### LFF-B3 A judge or retry finding holds the figures of its sessions

WHEN the loop makes the finding `judge_unread_pass`, `judge_partial_read` or `retry_same_path` THE loop SHALL put in each entry of its `sessions` the numbers its cause was computed from: `changed_read` and `changed_total` of the judge's digest, or `prior_overlap` of the retry's digest ([SRV-B11](session-review.spec.md)).

- GIVEN a judge that passed every blocker after opening none of 4 changed paths WHEN the segment exits THEN the entry of `judge_unread_pass` holds `changed_read` 0 and `changed_total` 4
- GIVEN a judge that escalated after opening 1 of 10 changed paths WHEN the segment exits THEN the entry of `judge_partial_read` holds `changed_read` 1 and `changed_total` 10
- GIVEN a retry whose digest holds `prior_overlap` 0.9 WHEN the segment exits THEN the entry of `retry_same_path` holds `prior_overlap` 0.9

### LFF-B4 The evidence line names the ids that failed

WHEN the loop opens an issue or adds a "seen again" comment for a finding that holds `failed` ([FFD-B20](friction-filing-decisions.spec.md)) THE loop SHALL write its ids on the finding's line under `## Evidence`.

- GIVEN a `check_fail` finding that holds `failed` `a` and `b` WHEN its issue opens THEN its line under `## Evidence` shows `a` and `b`
- GIVEN that issue open and a later exit whose finding of the cause holds `failed` `a` and `b` WHEN it files THEN the "seen again" comment shows `a` and `b` on the finding's line under `## Evidence`
- GIVEN a `retries_spent` finding that holds `failed` `c` and `d` WHEN its issue opens THEN its line shows `c` and `d`

### LFF-B5 The evidence line names the error classes

WHEN the loop opens an issue or adds a "seen again" comment for a finding that holds `errors` (LFF-B1) THE loop SHALL write its classes on the finding's line under `## Evidence`.

- GIVEN an `engine_error` finding that holds `errors` `workspace_refused` WHEN its issue opens THEN its line under `## Evidence` shows `workspace_refused`
- GIVEN that issue open and a later exit whose finding holds `errors` `ValueError` and `workspace_refused` WHEN it files THEN the "seen again" comment shows both classes on the finding's line

### LFF-B6 The evidence line names the sessions and their figures

WHEN the loop opens an issue or adds a "seen again" comment for a finding that holds `sessions` (LFF-B2) THE loop SHALL write on the finding's line under `## Evidence` the key of each session and the numbers of its entry (LFF-B3).

- GIVEN a `judge_unread_pass` finding whose entry holds `changed_read` 0 and `changed_total` 4 WHEN its issue opens THEN its line under `## Evidence` shows the session's key, 0 and 4
- GIVEN a `retry_same_path` finding whose entry holds `prior_overlap` 0.9 WHEN its issue opens THEN its line shows the session's key and 0.9
- GIVEN an `idle_burn` finding whose entry holds a key and no figure WHEN its issue opens THEN its line shows the key and no figure

### LFF-B7 A fact that is not held is shown as not recorded

WHEN a finding lacks the `failed`, `errors` or `sessions` that FFD-B20, LFF-B1 or LFF-B2 gives its cause, or a judgement record lacks its statuses, THE loop SHALL write `not recorded` where the fact would stand, on the finding's line under `## Evidence` or on the record's line in the excerpt, never zero, an empty list or nothing ([CON-B1](contracts.spec.md)).

- GIVEN a `check_fail` finding that holds no `failed` WHEN its issue opens THEN its line under `## Evidence` shows `not recorded` for the ids that failed
- GIVEN an `engine_error` finding that holds no `errors` WHEN its "seen again" comment is written THEN its line shows `not recorded` for the error class
- GIVEN a `gap_escalation` finding, whose cause gets none of the three facts WHEN its issue opens THEN its line shows no `not recorded`

### LFF-B8 A value shown is an id, an enum or a number

WHEN the loop writes under `## Evidence` or on a line of the excerpt a value that LFF-B4 to LFF-B6, LFF-B9 or LFF-B10 name THE loop SHALL write it only when it is a number, a boolean, a status word of a judgement ([JDG-B13](judge-and-verdict.spec.md)) or an id as [ISS-B10](loop-issues.spec.md) describes one, and leave any other value out.

- GIVEN a finding whose `failed`, `errors` and `sessions` each hold a value with a space or an `@` WHEN its issue opens THEN none of those values is in the issue or in a comment
- GIVEN a `check` record whose `failed` holds a value with a space and whose `evidence` holds a canary text WHEN the excerpt is written THEN neither is in it
- GIVEN a judgement record whose status of a criterion is `N/A` WHEN the excerpt is written THEN its line shows that status

### LFF-B9 A line of the excerpt names the ids a check failed, the error class and the item of its record

WHEN the excerpt of [ISS-B10](loop-issues.spec.md) shows a record that holds the ids a check failed ([CHK-B26](check-contract-and-command-runs.spec.md)), the class of an engine error or the item of a mapped unit ([MAP-B7](map-unit.spec.md)) THE loop SHALL write them on the line of the record, as `failed`, `error` and `item`.

- GIVEN a `check` record of a unit that failed the criteria `a` and `b` WHEN the excerpt is written THEN its line holds `failed` `a` and `b`
- GIVEN an `engine_error` record that names the class `item_model` at the item `i2` WHEN the excerpt is written THEN its line holds `error` `item_model` and `item` `i2`
- GIVEN a record of the item `i3` of a mapped unit and a record of a unit with no items WHEN the excerpt is written THEN the first line holds `item` `i3` and the second holds no `item`

### LFF-B10 A judgement's line names each criterion with its status

WHEN the excerpt of [ISS-B10](loop-issues.spec.md) shows a judgement record THE loop SHALL write on its line each criterion that the judgement graded with its status ([JDG-B13](judge-and-verdict.spec.md)), the blockers first, at most 20, and how many it left out when it graded more, then the attempt and item of the record and the visit that its unit was in.

- GIVEN a judgement of the criteria `c1`, `c2` and `c3`, of which `c1` is UNMET and blocks and the others are MET, made at attempt 2 on the item `i1` while its unit was in visit 3 WHEN the excerpt is written THEN its line names `c1` UNMET, `c2` MET and `c3` MET, attempt 2, the item `i1` and visit 3
- GIVEN a judgement of 25 criteria of which 2 block WHEN the excerpt is written THEN its line names 20 criteria, the 2 blockers among them, and says 5 were left out
- GIVEN a judgement record that holds no statuses WHEN the excerpt is written THEN its line shows `not recorded` for them (LFF-B7)

### LFF-B11 The excerpt keeps the records the cause was made from

WHEN the records of the findings' units and the run's start and exit are more than the excerpt of [ISS-B10](loop-issues.spec.md) holds THE loop SHALL keep first the records their causes were made from (those that [friction-causes.spec.md](friction-causes.spec.md) names for a cause, and the records of the sessions in `sessions`), the latest of them when they alone are more than the excerpt holds, and fill the rest with the latest of the other records, in the order of the run log.

- GIVEN a unit whose failed check record is followed by 60 other records of the unit WHEN the excerpt of its `check_fail` finding is written THEN the failed check record is among its lines and the excerpt says how many records it left out
- GIVEN a unit whose blocking judgement record is preceded by 200 records and followed by 60 others WHEN the excerpt of its `judge_blocked` finding is written THEN the judgement record is among its lines
- GIVEN a finding that holds `sessions` and 60 later records of its unit WHEN the excerpt is written THEN the run-log records of its session are among its lines

### LFF-B12 The evidence line names the repeat class and the signals

WHEN the loop opens an issue or adds a "seen again" comment for a finding that holds `repeat_class` and `signals` ([RPC-B1](repeat-classes.spec.md)) THE loop SHALL write the repeat class and each signal word with its number on the finding's line under `## Evidence`.

- GIVEN a `judge_blocked:c1` finding of repeat class `avoidable` whose signals are `repeated` 2 and `repaired` 3 WHEN its issue opens THEN its line under `## Evidence` shows `avoidable`, `repeated` 2 and `repaired` 3
- GIVEN that issue open and a later exit whose finding of the cause holds `signals` `judge_unread` 1 WHEN it files THEN the "seen again" comment shows `judge_unread` 1 on the finding's line
- GIVEN a finding of a cause that holds no `repeat_class` WHEN its issue opens THEN its line shows no class and no signal word

### LFF-B13 The excerpt says how many records it left out and from which end

WHEN the excerpt of [ISS-B10](loop-issues.spec.md) leaves records out THE loop SHALL say how many it left out and that it left out the earliest first: the records that no cause was made from before any other, and a record a cause was made from only when those alone are more than the excerpt holds.

- GIVEN a unit with 200 records before its blocking judgement and 3 after it WHEN the excerpt of its `judge_blocked` finding is written THEN the judgement record is among its lines and the number says how many earliest records were left out
- GIVEN 50 failed check records of a unit and no other record WHEN the excerpt is written THEN it holds the latest 40 and says that the 10 earliest were left out
- GIVEN a failed check record followed by 60 other records of its unit WHEN the excerpt is written THEN it holds the failed check record and the latest others, and the records left out are the earliest of the others

## Acceptance criteria

- LFF-AC1 (LFF-B1): Fixture run records of a unit with one `engine_error` record that names `workspace_refused` leave a finding `engine_error` with `errors` `workspace_refused`; two records that name `workspace_refused` and `ValueError` leave one finding of count 2 holding both, once each, in alphabetical order; 25 classes leave 20; a record that names no class, or a class that holds a space or an `@`, leaves no `errors`; and two segments whose errors at one unit name different classes leave findings of one fingerprint
- LFF-AC2 (LFF-B2): Fixture digests of a step session with an idle span, of two sessions of one unit with a failed repeat each and of 21 sessions of one unit with a failed repeat each leave `idle_burn` with one key in `sessions`, `tool_repeat` of count 2 with two keys and `tool_repeat` of count 21 with 20 entries; a skill that a unit declares and no run of it used leaves `declared_unused` with no `sessions`
- LFF-AC3 (LFF-B3): A fixture judge that passed every blocker after opening none of 4 changed paths leaves `judge_unread_pass` whose entry holds `changed_read` 0 and `changed_total` 4, one that escalated after opening 1 of 10 leaves `judge_partial_read` with 1 and 10, a retry whose digest holds `prior_overlap` 0.9 leaves `retry_same_path` with 0.9, and an entry of any other cause holds a key and no figure
- LFF-AC4 (LFF-B4): Against a fake code host, the issue of a fixture `check_fail` finding that holds `failed` `a` and `b` shows both on its line under `## Evidence`, the "seen again" comment of a later exit shows both there, and the issue of a `retries_spent` finding shows its ids
- LFF-AC5 (LFF-B5): Against a fake code host, the issue of a fixture `engine_error` finding that holds `errors` shows its classes on its line under `## Evidence`, and the "seen again" comment of a later exit whose finding holds two classes shows both
- LFF-AC6 (LFF-B6): Against a fake code host, the issue of a fixture `judge_unread_pass` finding shows the session's key and its two numbers on its line under `## Evidence`, that of a `retry_same_path` finding shows the key and the overlap, and that of an `idle_burn` finding shows the key and no figure; the "seen again" comment of each holds the same
- LFF-AC7 (LFF-B7): Against a fake code host, a fixture `check_fail` finding with no `failed`, an `engine_error` finding with no `errors`, a `judge_unread_pass` finding with no `sessions` and a judgement record with no statuses each show `not recorded` where the fact would stand, in an issue and in a "seen again" comment, and never a zero or an empty list; a `gap_escalation` finding and a `declared_unused` finding show none
- LFF-AC8 (LFF-B8): Against a fake code host, a canary placed in a fixture run's failed ids, error class, session key, item and criterion status, each holding a space or an `@`, and in a check's `evidence` and `notes`, reaches no issue and no comment, and the status `N/A` of a criterion is shown
- LFF-AC9 (LFF-B9): Against a fake code host, the excerpt of a fixture run shows `failed` `a` and `b` on the line of a check record, `error` `item_model` and `item` `i2` on the line of an engine-error record of that item, `item` `i3` on the line of a record of that item and no `item` on the line of a record of a unit with no items, in an issue and in a "seen again" comment
- LFF-AC10 (LFF-B10): Against a fake code host, the excerpt of a fixture run, in an issue and in a "seen again" comment, names each of the three criteria of a judgement with its status, names 20 of 25 criteria with the 2 blockers among them and says 5 were left out, shows `not recorded` for a judgement record with no statuses, and shows the attempt, item and visit of a judgement
- LFF-AC11 (LFF-B11): Against a fake code host, in an issue and in a "seen again" comment, a fixture run log in which the failed check record of a unit, its blocking judgement record and its engine-error record are each followed by 60 other records leaves, in the excerpt of each finding, the record that made it and the count of the records left out; the run-log records of the session of a finding that holds `sessions` are kept; 50 failed check records leave the latest 40; and a unit none of whose records made its cause keeps its last 40
- LFF-AC12 (LFF-B12): Against a fake code host, the issue of a fixture `judge_blocked:c1` finding of repeat class `avoidable` with `signals` `repeated` 2 and `repaired` 3 shows the repeat class and both signal words with their numbers on its line under `## Evidence`, the "seen again" comment of a later exit shows the signals of its finding there, and the issue of a finding of a cause with no `repeat_class` shows neither
- LFF-AC13 (LFF-B13): Against a fake code host, in an issue and in a "seen again" comment, a fixture run log of 200 records of a unit before its blocking judgement record and 3 after it leaves that record, with its criteria, statuses, attempt, item and visit, in the excerpt of its finding and says how many earliest records it left out; 50 failed check records leave the latest 40 and say that the 10 earliest were left out; and a failed check record followed by 60 other records stays with the latest others while the earliest of the others are the ones left out
