# One report for one event

## Purpose

Several findings of one run often record one event: a check fails, the step is sent back, the budget is spent and the run pauses. This spec states which findings are of one event, which of them leads and how the others are named, so that a reader triages one report while every finding, its fingerprint and its counts stay as they are. Maintainers who triage the loop's issues depend on it.

## Depends on

- `run-events.spec.md`: the records of the run log and their order (EVT-B8, EVT-B9)
- `loop-issues.spec.md`: where a finding goes and the mute (ISS-B3 to ISS-B7)
- `loop-cause-identity.spec.md`: the failing thing of a finding and the issue it matches (CID-B1, CID-B3)
- `cause-bindings.spec.md`: the target of a bound cause, where it takes a sighting and the mute that a closed one gives (BND-B1, BND-B3, BND-B5)
- `cause-prebinding.spec.md`: the one open issue that a cause is sent to (PBD-B4)
- `judge-fault-findings.spec.md`: the named findings and the catch-all finding of a pause (JFF-B11)
- `friction-causes.spec.md`: the trip back (FRC-B1)
- `loop-seen-again-comment.spec.md`: the sighting on an issue's running comment (SAC-B2)

## Does not own

- Which findings a run's records give and their classes: `friction-causes.spec.md`
- Whether a finding files at all, before it is grouped: `friction-filing-decisions.spec.md`
- The sections of a report's body and its labels: `loop-issues.spec.md`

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

### OEV-B4 One report for one event

WHEN findings of one filing that would file and join no earlier report (OEV-B5) share an event, directly or through other such findings, and have one side, one workflow and one target repository THE loop SHALL file them as one report, one issue or one comment, unless OEV-B13 publishes none.

- GIVEN a unit that paused on its spent retry budget after its check failed, with findings of the failure, of the spent budget and of the pause that would each file, WHEN the loop files THEN one report is made
- GIVEN an engine-side and a workflow-side finding of one pause WHEN they file THEN two reports are made, one in each repository, and a finding of the pause that is held or recorded only keeps its own result and is named in neither
- GIVEN an outcome finding and a check failure of one run WHEN they file THEN each is its own report

### OEV-B5 A later finding of a reported event joins its issue

WHEN a later filing of a thread would file a finding of an event that an earlier report of the thread covered, the finding's cause being read as neither muted (ISS-B3, BND-B5) nor bound to an open target (BND-B1) and that report having its side, workflow and target repository and an open issue, THE loop SHALL add its sighting to that issue (the earliest such report's, if several), whatever other open issue the cause has, and open none for it.

- GIVEN a report of a pause's findings and an open issue WHEN a later exit of the thread files a finding made from that pause THEN that issue takes the sighting and no issue opens
- GIVEN that issue closed, or the cause of the later finding muted or bound to an open target, WHEN the later finding files THEN it is matched and filed as any finding is
- GIVEN a report of a workflow-side finding of a pause WHEN a later exit files an engine-side finding of that pause THEN it does not go to the workflow-side report's issue

### OEV-B6 The order of the leading finding

WHEN a group of findings is filed THE loop SHALL file it under its leading finding, the first by the rank of its cause code: 1 `check_fail`, `judge_blocked`, `environmental`; 2 `judge_unread_place`, `judge_unverifiable`, `judge_repeated_block`, `judge_flip`, `tool_access` or a code read from one session's record or digest; 3 `trip_back` ([FRC-B1](friction-causes.spec.md)); 4 `retries_spent`, `loop_budget_spent`, `retry_burst`, `attempt_cap`; 5 every other code.

- GIVEN a group of a failing check, a trip back, a spent retry budget and a pause's finding WHEN filed THEN the report is under the check's cause
- GIVEN a group of `tool_access`, a spent retry budget and `check_repeat` WHEN filed THEN the report is under `tool_access`
- GIVEN a group of a trip back, a spent loop budget and `check_repeat` WHEN filed THEN the report is under the trip back

### OEV-B7 Equals are led by a tracked cause

WHEN two findings of a group share its first rank (OEV-B6) THE loop SHALL lead with one whose cause has an open issue, else with the first in the text order of cause, failing thing and unit.

- GIVEN two failing checks of one pause, one with an open issue WHEN filed THEN that one leads
- GIVEN two failing checks of one pause with no issue WHEN filed THEN the first in text order leads

### OEV-B8 The others are named as what followed

WHEN a report holds a group THE loop SHALL name in its `## Summary`, and in its sighting on the running comment (SAC-B2), each following finding it records `grouped` as having followed from the leading one, with its cause, unit and count, in ids, enums and numbers only.

- GIVEN a report under a failing check that also holds a trip back and a pause finding WHEN its body is read THEN `## Summary` names both as followed from the check, with their units and counts
- GIVEN a run whose records hold a canary in free text WHEN the report is made THEN no line that names a following finding holds it

### OEV-B9 Only the leading cause claims the issue

WHEN a report is filed THE loop SHALL write into its issue no hidden fingerprint or cause line of a following finding whose cause differs from the leading finding's.

- GIVEN an issue of a check failure that names a trip back WHEN a later run holds the trip back and no check failure THEN its sighting does not go to that issue

### OEV-B10 Findings and counts stay

WHEN a group is filed THE loop SHALL keep each finding, its fingerprint and every count unchanged and record each following finding `grouped` with the report's URL, whatever open issue or target its own cause has, or `muted` when its own cause is muted (ISS-B3, [BND-B5](cause-bindings.spec.md)).

- GIVEN a report of four findings WHEN the thread's findings and counts are read THEN all four stand with their own fingerprints, counts and results
- GIVEN a group whose following finding has a muted cause WHEN it files THEN that finding is recorded `muted` and the report does not name it

### OEV-B11 The issue a group goes to

WHEN a group is filed THE loop SHALL decide where it goes as it would for its leading finding alone (ISS-B3 to ISS-B7, CID-B3), with the issues of both findings of JFF-B11 matched for it when the leading finding is one of the two.

- GIVEN an open issue of a leading check failure and another of a trip back of its group WHEN the group files THEN the first takes the sighting and the second gets none
- GIVEN no issue of the leading cause and an open issue of the pause's catch-all cause WHEN a group of a named finding and that catch-all finding files THEN that issue takes the sighting
- GIVEN a leading check failure whose issue was closed as completed and an open issue of a trip back of its group WHEN the group files THEN a new issue opens that names the closed one as a possible regression

### OEV-B12 A muted leader gives way to another failure

WHEN the leading finding's cause is muted (ISS-B3, BND-B5) and the group holds another finding of the first two ranks of OEV-B6 that is not muted THE loop SHALL record the leading finding `muted` and lead with the first such finding in that order.

- GIVEN a group of two failing checks, the first closed as not planned 5 days ago WHEN it files THEN the second leads the report and the first is recorded `muted`
- GIVEN a group of `judge_blocked:c1`, muted, and `judge_blocked:c2`, not muted, WHEN it files THEN the report is under `c2`

### OEV-B13 A muted cause holds what followed it

WHEN the leading finding's cause is muted and the group holds no other finding of the first two ranks of OEV-B6 that is not muted THE loop SHALL publish no report and record every finding of the group `muted`, each with the issue that mutes its own cause or, where none does, with the one that mutes the leading cause.

- GIVEN a group of a failing check whose issue closed as not planned 5 days ago, its trip back and its pause finding WHEN it files THEN nothing is opened or commented and all three are recorded `muted`

### OEV-B14 A finding that leads or stands alone is routed on its own

WHEN a finding that would file neither follows another in a report (OEV-B10) nor joins an earlier one (OEV-B5) THE loop SHALL route it on its own, by the open and closed issues, the binding and the pre-bind of its own cause ([ISS-B3 to ISS-B7](loop-issues.spec.md), [BND-B3](cause-bindings.spec.md), [PBD-B4](cause-prebinding.spec.md)).

- GIVEN a following finding whose cause was last closed as completed WHEN its report files THEN no issue opens for that cause and the finding is recorded `grouped`
- GIVEN a following finding whose cause is bound to an open target, under a leading finding with an open issue of its own, WHEN they file THEN the target gets no comment
- GIVEN a finding that shares no event with another and whose cause was last closed as completed WHEN it files THEN a new issue opens for its cause

## Acceptance criteria

- OEV-AC1 (OEV-B1, OEV-B2, OEV-B3): Over fixture run logs, the events of a retry, a trip back, a pause and an exit with no pause are each told by their record number, a finding takes the events that ended its attempts, the send-backs of a spent budget are one event with its pause, a finding of a passed attempt takes none from it, and a repaired failure and a later pause at another unit are two events
- OEV-AC2 (OEV-B4, OEV-B6, OEV-B10): Against a fake code host, a fixture run with one pause and four findings (a failing check, a trip back, a spent budget and one more finding of the pause) opens one issue under the check's cause, records the other three `grouped` with its URL, and leaves the four fingerprints and counts as they are
- OEV-AC3 (OEV-B4): Against a fake code host, an engine-side and a workflow-side finding of one pause open one issue each in their repositories, a held finding of the pause is named in neither, and a finding made from no attempt, pause or exit is filed alone
- OEV-AC4 (OEV-B5): Against a fake code host, a finding of a pause that files at the thread's later exit, after the pause's report opened an open issue, adds its sighting there and opens none, an engine-side finding of the pause does not go to a workflow-side report's issue, one whose cause is muted or bound to an open target is filed as any finding is, and one whose events two reports covered goes to the earlier one's issue
- OEV-AC5 (OEV-B7, OEV-B11): Against a fake code host, of two failing checks of one pause the one with an open issue leads, with no issue the first in text order leads, a group takes the issue of its leading cause over one of a following cause that JFF-B11 does not name, takes the catch-all cause's open issue when a named finding leads and has none, and opens a new issue when the leading check's issue was closed as completed
- OEV-AC6 (OEV-B8, OEV-B9): Against a fake code host, the report of a failing check with a trip back and a pause finding names both as followed from it under `## Summary` with their units and counts and holds no hidden line of either, no canary of the run's free text is in those lines, and a later sighting of the trip back alone goes to another issue
- OEV-AC7 (OEV-B10, OEV-B12, OEV-B13): Against a fake code host, a muted leading check gives way to a second failing check that is not muted and is recorded `muted`, as a muted blocking criterion gives way to a second one, with no second one the whole group is recorded `muted` and nothing is published, and a muted following cause is recorded `muted` and not named
- OEV-AC8 (OEV-B6): Over fixture groups, a failing check leads a trip back, a spent budget and a pause finding, a refused tool leads a spent budget and `check_repeat`, and a trip back leads a spent budget and `check_repeat`
- OEV-AC9 (OEV-B14): Against a fake code host, a following finding whose cause was last closed as completed opens no issue, one whose cause is bound to an open target or has a candidate by line puts no sighting on that issue, and a finding that shares no event with another is filed by those rules
