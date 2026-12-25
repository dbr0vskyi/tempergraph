# One report for one event

## Purpose

Several findings of one run often record one event: a check fails, the step is sent back, the budget is spent and the run pauses. This spec states which findings are of one event, which of them leads and how the others are named, so that a reader triages one report while every finding, its fingerprint and its counts stay as they are. It also states, once, the questions that decide where a finding goes and their order; each question after the event is answered by the spec that owns it. Maintainers who triage the loop's issues depend on it.

## Depends on

- `run-events.spec.md`: the records of the run log and their order (EVT-B8, EVT-B9)
- `loop-issues.spec.md`: the issue of a cause, the mute and the new issue (ISS-B3, ISS-B4, ISS-B5, ISS-B7)
- `loop-cause-identity.spec.md`: the key ids of a finding (CID-B1)
- `cause-bindings.spec.md`: the duplicate that a closed issue names and where it sends a cause (BND-B1, BND-B3, BND-B5)
- `cause-prebinding.spec.md`: the person's issue that a cause is sent to (PBD-B4)
- `friction-causes.spec.md`: the trip back (FRC-B1)
- `loop-seen-again-comment.spec.md`: the sighting on an issue's running comment (SAC-B2)

## Does not own

- Which findings a run's records give and their classes: `friction-causes.spec.md`
- Whether a finding files at all, before it is grouped: `friction-filing-decisions.spec.md`
- The sections of a report's body and its labels: `loop-issues.spec.md`
- How a create that waits is delivered: `loop-issues.spec.md`

## Behaviours

### OEV-B1 The events of a segment

WHEN the loop groups the findings of a segment of a thread THE loop SHALL take as the segment's events its send-backs (a `gate` record whose verdict is `RETRY` or `BACK`), its pauses (a `pause` record, one with the `run_exit` record that ends the segment with it) and an exit that no pause record precedes in the segment (a `run_exit` record), each known by the record's `seq` ([EVT-B8](run-events.spec.md)).

- GIVEN a segment with a `RETRY` gate record at one unit, a `BACK` gate record at another and a pause that ends it WHEN its findings are grouped THEN it has three events
- GIVEN a segment that exits 4 with no pause record WHEN its findings are grouped THEN its exit is an event

### OEV-B2 A finding's events

WHEN the loop makes a finding from records of attempts, of a pause or of an exit THE loop SHALL take as the finding's events those pauses and exits and the send-back, pause or exit that ended each of those attempts, and no event for an attempt that its gate passed.

- GIVEN a check that fails on an attempt which its gate sends back WHEN the finding of the failure is grouped THEN its event is that send-back
- GIVEN a finding made from a session of an attempt that its gate passed WHEN it is grouped THEN that attempt gives it no event

### OEV-B3 A spent budget is one event with its send-backs

WHEN a segment pauses or ends because a retry budget or a loop budget is spent THE loop SHALL take that pause or exit as one event with the send-backs of the visit that spent the budget.

- GIVEN a unit whose check failed on each of two attempts and then paused on its spent retry budget WHEN its findings are grouped THEN both check failures, the send-backs, the spent budget and the pause are of one event
- GIVEN a check failure that a retry repaired and a later pause at another unit WHEN they are grouped THEN they are of two events

### OEV-B15 The questions that decide where a finding goes

WHEN the loop decides where a finding that would file goes THE loop SHALL take the first of these that answers it: an earlier report of its event (OEV-B5), then, for the cause of its report (OEV-B11), an open issue (ISS-B7), the duplicate named on the cause's closed issue (BND-B1, BND-B3, BND-B5), a mute (ISS-B3), a person's issue (PBD-B4) and, last, a new issue (ISS-B4, ISS-B5).

- GIVEN a cause with an open issue and an earlier issue closed as not planned 5 days ago WHEN it files THEN the open issue takes the sighting and nothing is muted
- GIVEN a cause whose issue, closed as not planned 5 days ago, names an open issue as its duplicate, and another open issue that holds its bind line WHEN it files THEN the named issue takes the sighting, nothing is muted and the issue with the bind line gets no comment
- GIVEN a cause whose issue, closed as not planned 5 days ago, names no other issue, and an open issue that holds its bind line WHEN it files THEN that issue gets no comment and no issue opens

### OEV-B4 One report for one event

WHEN findings of one filing that would file and follow no earlier report (OEV-B5) share an event, directly or through other such findings, and have the same side, workflow and target repository THE loop SHALL take them as one report, which makes at most one issue or one comment.

- GIVEN a unit that paused on its spent retry budget after its check failed, with findings of the failure, of the spent budget and of the pause that would each file, WHEN the loop files THEN one report is made
- GIVEN an engine-side and a workflow-side finding of one pause WHEN they file THEN two reports are made, one in each repository, and a finding of the pause that is held or recorded only keeps its own result and is named in neither
- GIVEN an outcome finding and a check failure of one run WHEN they file THEN each is its own report

### OEV-B5 A later finding of a reported event follows its report

WHEN a finding that would file is of an event that an earlier report of its thread covered, on an open issue or waiting in the outbox, of the finding's side, workflow and target repository THE loop SHALL make it follow that report (OEV-B10), the earliest such if several, and open no issue for it.

- GIVEN a report of a pause's findings on an open issue WHEN a later exit of the thread files a finding made from that pause, whose cause has another open issue or an open target, THEN the report's issue takes its sighting and neither of the others does
- GIVEN a report of a pause whose create waits in the outbox WHEN a later exit of the thread files another finding of that pause and the host then accepts THEN one issue names both and no second one opens
- GIVEN a report of a workflow-side finding of a pause WHEN a later exit files an engine-side finding of that pause THEN it does not follow that report

### OEV-B6 The order of the leading finding

WHEN a group of findings is filed THE loop SHALL file it under its leading finding, the first by the rank of its cause code: 1 `check_fail`, `judge_blocked`, `environmental`; 2 `judge_unread_place`, `judge_unverifiable`, `judge_repeated_block`, `judge_flip`, `tool_access` or a code read from one session's record or digest; 3 `trip_back` ([FRC-B1](friction-causes.spec.md)); 4 `retries_spent`, `loop_budget_spent`, `retry_burst`, `attempt_cap`; 5 every other code.

- GIVEN a group of a failing check, a trip back, a spent retry budget and a pause's finding WHEN filed THEN the report is under the check's cause
- GIVEN a group of `tool_access`, a spent retry budget and `check_repeat` WHEN filed THEN the report is under `tool_access`
- GIVEN a group of a trip back, a spent loop budget and `check_repeat` WHEN filed THEN the report is under the trip back

### OEV-B7 Equals are led by a tracked cause

WHEN two or more findings of a group share its first rank (OEV-B6) THE loop SHALL lead with the first, in the text order of cause, key ids (CID-B1) and unit, of those whose cause has an open issue (ISS-B7), and of all of them when none has one.

- GIVEN two failing checks of one pause, one with an open issue WHEN filed THEN that one leads
- GIVEN two failing checks of one pause with no issue WHEN filed THEN the first in text order leads
- GIVEN two failing checks of one pause that each have an open issue WHEN filed THEN the first in text order leads and the report goes to its issue

### OEV-B8 The others are named as what followed

WHEN the loop records a following finding `grouped` THE loop SHALL name it in what it writes for that report, under `## Summary` of an issue it opens and else in its sighting on the running comment (SAC-B2), as having followed from the leading finding, with its cause, unit and count, in ids, enums and numbers only.

- GIVEN a report under a failing check that also holds a trip back and a pause finding WHEN its body is read THEN `## Summary` names both as followed from the check, with their units and counts
- GIVEN a run whose records hold a canary in free text WHEN the report is made THEN no line that names a following finding holds it

### OEV-B9 Only the leading cause claims the issue

WHEN a report is filed THE loop SHALL write into its issue no hidden fingerprint or cause line of a following finding whose cause differs from the leading finding's.

- GIVEN an issue of a check failure that names a trip back WHEN a later run holds the trip back and no check failure THEN its sighting does not go to that issue

### OEV-B10 Findings and counts stay

WHEN a finding follows in a report (OEV-B4, OEV-B5) that ISS-B3 does not mute THE loop SHALL keep it, its fingerprint and every count unchanged and record it `grouped` with the report's URL where it has one, whatever open issue or target its own cause has, or `muted` when a report of its cause alone would stop at the mute question of OEV-B15.

- GIVEN a report of four findings WHEN the thread's findings and counts are read THEN all four stand with their own fingerprints, counts and results
- GIVEN a group whose following finding has a muted cause WHEN it files THEN that finding is recorded `muted` and the report does not name it

### OEV-B11 The cause of a report

WHEN a report holds a group THE loop SHALL take the cause of its leading finding, as OEV-B6, OEV-B7 and OEV-B12 settle it, as the report's cause, which the questions of OEV-B15 ask about.

- GIVEN an open issue of a leading check failure and another of a trip back of its group WHEN the group files THEN the first takes the sighting and the second gets none
- GIVEN a leading check failure whose issue was closed as completed and an open issue of a trip back of its group WHEN the group files THEN a new issue opens that names the closed one as a possible regression

### OEV-B12 A muted leader gives way to another failure

WHEN a filing makes a report whose leading finding's cause is muted (ISS-B3) and that holds another finding of the first two ranks of OEV-B6 that is not muted THE loop SHALL record the leading finding `muted` and lead with the first such finding in that order.

- GIVEN a group of two failing checks, the first closed as not planned 5 days ago WHEN it files THEN the second leads the report and the first is recorded `muted`
- GIVEN a group of `judge_blocked:c1`, muted, and `judge_blocked:c2`, not muted, WHEN it files THEN the report is under `c2`

### OEV-B13 A muted cause holds what followed it

WHEN ISS-B3 mutes a report that holds a group THE loop SHALL record every finding of the group `muted`, each with the issue that mutes its own cause or, where none does, with the one that mutes the report's cause.

- GIVEN a group of a failing check whose issue closed as not planned 5 days ago, its trip back and its pause finding WHEN it files THEN nothing is opened or commented and all three are recorded `muted`

### OEV-B14 A finding that leads or stands alone is routed on its own

WHEN a finding that would file neither follows in a report (OEV-B10) nor belongs to a group that ISS-B3 mutes (OEV-B13) THE loop SHALL route it on its own, by the questions of OEV-B15 for its own cause.

- GIVEN a following finding whose cause was last closed as completed WHEN its report files THEN no issue opens for that cause and the finding is recorded `grouped`
- GIVEN a following finding whose cause is bound to an open target, under a leading finding with an open issue of its own, WHEN they file THEN the target gets no comment
- GIVEN a finding that shares no event with another and whose cause was last closed as completed WHEN it files THEN a new issue opens for its cause

### OEV-B16 A dry run groups as a filing does

WHEN the loop runs dry (SIL-B6) and a report holds following findings THE loop SHALL record each following finding `grouped` with the leading finding's fingerprint, as a filing does, and give it no draft and no `would_file` record of its own.

- GIVEN a pause of four findings whose group has a leading check failure WHEN the loop runs dry THEN the leading finding has one `would_file` record and a draft, and the other three are recorded `grouped`
- GIVEN the same findings WHEN a filing then runs THEN each finding has the same op as in the dry run, the leading one `filed` where the dry run said `would_file`

### OEV-B17 No finding ends without a record

WHEN the report of a group stops (the report gate refuses what it would write, or the binding of its cause cannot be read) THE loop SHALL file the group's following findings as a report of their own, the next in the order of OEV-B6 and OEV-B7 leading, and record the leading finding with the reason it stopped, so that every finding of the filing has a record; and WHEN the gate refuses a value that only a following finding brings THE loop SHALL leave that finding out of the report, record it with the gate's reason and file the rest.

- GIVEN a group whose leading cause has a binding that cannot be read and a following trip back WHEN it files THEN the leader is recorded `binding_unreadable` and the trip back opens an issue of its own
- GIVEN two groups of one filing whose leading finding has one cause WHEN they file THEN they are one report and each finding has one result, a leader that stops and a cause that is capped, unread or refused giving a result to every finding of its cause
- GIVEN a group of three whose second finding brings a value the gate refuses WHEN it files THEN one issue opens that names the third, and the second is recorded with the gate's reason

### OEV-B18 A failure of the first two ranks is not a consequence

WHEN a report holds a following finding of rank 1 or 2 (OEV-B6), a failure of its own, THE loop SHALL name it in its issue's `## Summary` and in the running comment under `Failed at the same time`, with its cause, its key ids (CID-B1) and its unit and count, and in the running comment with the number of sightings it was in, and name only findings of ranks 3 to 5 under `Followed from this`; such a failure gets an issue of its own when it is seen without the leading finding, so it comes up by itself once the leading one is fixed. This reading of criterion 1 was decided by the operating agent; the owner has not decided it.

- GIVEN a report under a failing check that holds a second failing check and a trip back WHEN it files THEN `## Summary` names the second check, with its ids, under `Failed at the same time` and the trip back under `Followed from this`
- GIVEN that report on two sightings WHEN the running comment is read THEN it lists the second check with its sightings, 2, and the first sighting's count of the comment is unchanged
- GIVEN the second check seen alone at a later exit WHEN it files THEN it opens an issue of its own

## Acceptance criteria

- OEV-AC1 (OEV-B1, OEV-B2, OEV-B3): Over fixture run logs, the events of a retry, a trip back, a pause and an exit with no pause are each told by their record number, a finding takes the events that ended its attempts, the send-backs of a spent budget are one event with its pause, a finding of a passed attempt takes none from it, and a repaired failure and a later pause at another unit are two events
- OEV-AC2 (OEV-B4, OEV-B6, OEV-B10): Against a fake code host, a fixture run with one pause and four findings (a failing check, a trip back, a spent budget and one more finding of the pause) opens one issue under the check's cause, records the other three `grouped` with its URL, and leaves the four fingerprints and counts as they are
- OEV-AC3 (OEV-B2, OEV-B4): Against a fake code host, an engine-side and a workflow-side finding of one pause open one issue each in their repositories, a held finding of the pause is named in neither, and a finding made from no attempt, pause or exit is filed alone
- OEV-AC4 (OEV-B5, OEV-B10, OEV-B14): Against a fake code host, a finding of a pause that files at the thread's later exit adds its sighting to the open issue of the pause's report and opens none, also when its cause has another open issue or an open target; one whose report's create waits is named on the issue once that opens, with no second issue; an engine-side finding does not follow a workflow-side report; one whose report's issue is closed is routed on its own; one of a muted cause is recorded `muted`; and one whose events two reports covered follows the earlier one
- OEV-AC5 (OEV-B7, OEV-B11): Against a fake code host, of two failing checks of one pause the one with an open issue leads, with no issue the first in text order leads, with an open issue for each the first in text order leads, a group takes the issue of its leading cause over one of a following cause, and opens a new issue when the leading check's issue was closed as completed and names no duplicate
- OEV-AC6 (OEV-B8, OEV-B9): Against a fake code host, the report of a failing check with a trip back and a pause finding names both as followed from it under `## Summary` with their units and counts and holds no hidden line of either, no canary of the run's free text is in those lines, and a later sighting of the trip back alone goes to another issue
- OEV-AC7 (OEV-B10, OEV-B12, OEV-B13): Against a fake code host, a muted leading check gives way to a second failing check that is not muted and is recorded `muted`, as a muted blocking criterion gives way to a second one, with no second one the whole group is recorded `muted` and nothing is published, and a muted following cause is recorded `muted` and not named
- OEV-AC8 (OEV-B6): Over fixture groups, a failing check leads a trip back, a spent budget and a pause finding, a refused tool leads a spent budget and `check_repeat`, and a trip back leads a spent budget and `check_repeat`
- OEV-AC9 (OEV-B14): Against a fake code host, a following finding whose cause was last closed as completed opens no issue, one whose cause is bound to an open target or has a candidate by line puts no sighting on that issue, a member of a muted group opens none, and a finding that shares no event with another is filed by the questions of OEV-B15
- OEV-AC10 (OEV-B15): Against a fake code host, a cause with an open issue takes it over an earlier close as not planned; a closed issue that names an open duplicate sends the sighting there, with no mute and no comment on a person's issue that holds the bind line; and a muted cause with such a person's issue writes on nothing and opens nothing
- OEV-AC11 (OEV-B16): Against a fake code host, the dry run of a pause with four findings records the leading finding `would_file` with one draft and the three following `grouped`, writes nothing, and a filing of the same findings records the same ops with `filed` for the leader
- OEV-AC12 (OEV-B17): Against a fake code host, a group whose leading binding cannot be read gives every finding a record and the trip back an issue of its own, and a following value the gate refuses is recorded with the gate's reason while the leader and the other follower file
- OEV-AC13 (OEV-B18): Against a fake code host, a report of a failing check, a second failing check and a trip back names the second check under `Failed at the same time` with its ids and the trip back under `Followed from this`, the running comment counts the second check's sightings, and the second check seen alone opens an issue
- OEV-AC14 (OEV-B17): Over generated groups with a fixed seed (several events, shared causes, stops, mutes, open issues and caps), every finding of a filing has exactly one result
