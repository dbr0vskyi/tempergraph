# Findings that name a judge's gate and criterion

## Purpose

A judge's repeatable faults become findings of the loop that name the gate and the criterion: a pause for an unread place, a grade that could not be verified, a blocker that repeats across visits and a flip. Each has a cause made of a fault word and a criterion id, so that one fingerprint serves every thread of a workflow, and each is decided by the program: no model answer is asked and none can set the finding aside. A repeated block's finding holds what the records show of the repeat and no verdict on whose fault it is, and its cluster shows the counts. A named finding and the finding of its pause's catch-all cause are of one event, so that the two are reported as one. No text a judge wrote reaches any of them. Workflow owners, who read the findings and the issues of the loop, and the improvement loop depend on it.

## Depends on

- `decision-reasons.spec.md`: the operator reason of a decision (CLI-B24)
- `friction-causes.spec.md`: a cause reads no text of a finding (FRC-B18)
- `friction-filing-decisions.spec.md`: a finding decided by the pattern rule alone (FFD-B7); the failing thing a finding names (FFD-B17); the ids a finding holds (FFD-B20)
- `improvement-proposals.spec.md`: the clusters of the backlog (PRP-B12)
- `judge-and-verdict.spec.md`: a blocker graded UNVERIFIABLE (JDG-B13); the digest of a blocker's evidence (JDG-B29)
- `judge-behaviour-counts.spec.md`: a flip (JBC-B6)
- `judge-unopened-places.spec.md`: the files a grade cites (JUO-B1); the pause for an unread place (JUO-B5)
- `loop-issue-cap.spec.md`: the daily cap on new issues (ICAP-B3)
- `loop-issues.spec.md`: the issue of a named or catch-all cause (ISS-B7)
- `loop-cause-identity.spec.md`: the key id of a cause (CID-B1)
- `loop-event-reports.spec.md`: the events of a finding (OEV-B1); the order of the leading finding (OEV-B6)
- `repeated-block-pause.spec.md`: the pause for a repeated block and what it names (RBP-B1, RBP-B5)
- `security.spec.md`: what leaves the state root (SEC-B9)
- `self-improvement.spec.md`: the fingerprint (SIL-B2); the pattern rule (SIL-B3); class and side (SIL-B11)

## Does not own

- How any other finding is judged and filed, and the records of that decision: `friction-filing-decisions.spec.md`
- The causes of every other pause and of a judge block: `friction-causes.spec.md`
- What an issue or a comment holds, and the rule of one issue for one cause: `loop-issues.spec.md`
- The pause for a repeated block and its payload: `repeated-block-pause.spec.md`
- Counting a judge's faults from the run records: `judge-behaviour-counts.spec.md`

## Behaviours

### JFF-B1 A pause for a judge's grade is a finding of its gate and criterion

WHEN a gate pauses a run for an unread place (JUO-B5), for a blocker graded UNVERIFIABLE (JDG-B13) or for a repeated block (RBP-B1) THE loop SHALL make, for each criterion the pause names, a finding on the gate's unit whose cause is `judge_unread_place:<criterion id>`, `judge_unverifiable:<criterion id>` or `judge_repeated_block:<criterion id>`, class `fault` (SIL-B11), side `workflow`, a count of the pauses and `failed` holding the criterion id (FFD-B20).

- GIVEN a pause with the reason `unread_place` whose blockers are `c1` and `c2` WHEN the segment exits THEN the findings of the gate's unit hold `judge_unread_place:c1` and `judge_unread_place:c2`, each of class `fault` with count 1 and `failed` of its criterion
- GIVEN a pause with the reason `unresolved_gap` whose blockers are `c1` graded UNVERIFIABLE and `c2` graded UNMET WHEN the segment exits THEN the findings hold `judge_unverifiable:c1` and none for `c2`
- GIVEN a pause with the reason `block_repeat` that names `c1` as repeating and lists `c2`, blocked for the first time ([RBP-B5](repeated-block-pause.spec.md)) WHEN the segment exits THEN the findings hold `judge_repeated_block:c1` and none for `c2`

### JFF-B2 A flip is a finding of its gate and criterion

WHEN a segment holds a flip of a criterion (JBC-B6) THE loop SHALL make a finding on the gate's unit with the cause `judge_flip:<criterion id>`, class `fault`, side `workflow`, a count of the flips and `failed` holding the criterion id.

- GIVEN `c1` graded PARTIAL citing `src/a.py` at attempt 1 and MET at attempt 2 with the file identical WHEN the segment exits THEN the findings of the gate's unit hold `judge_flip:c1` with count 1
- GIVEN the same grades and `src/a.py` changed between the attempts WHEN the segment exits THEN no finding has the cause `judge_flip`

### JFF-B3 One fingerprint serves every thread

WHEN two threads of one workflow make a finding of the same cause of JFF-B1 or JFF-B2 at the same gate's unit THE loop SHALL give both one fingerprint (SIL-B2), the cause holding the fault word and the criterion id and no value of a thread, visit, attempt, count or text.

- GIVEN two threads of workflow `w` that each paused for an unread place on `c1` at gate `a` WHEN their findings are made THEN both hold `judge_unread_place:c1` at `a` and one fingerprint
- GIVEN pauses for an unread place on `c1` and on `c2` at gate `a` and on `c1` at gate `b` WHEN their findings are made THEN the three fingerprints differ
- GIVEN the same pause at visit 1 and at visit 2 WHEN the findings are made THEN their fingerprints are equal

### JFF-B4 The program decides these findings alone

WHEN a finding of a cause of JFF-B1 or JFF-B2 would file THE loop SHALL decide it by the pattern rule (SIL-B3) on its fingerprint alone, as FFD-B7 does for a retry that passed unchanged, ask the friction judge nothing about it and let no answer set it aside, and file it only as a finding that names a failing thing (FFD-B17).

- GIVEN `judge_unread_place:c1` findings at one gate in three runs under three distinct requests in 30 days WHEN filing runs THEN one issue is filed and no friction judge session was asked about them
- GIVEN the same findings in two runs WHEN filing runs THEN none is filed and each is recorded `below_count`
- GIVEN a friction judge that would answer not attributed WHEN filing runs for the three-run case THEN its prompt lists none of these findings and the issue is filed

### JFF-B5 A repeated block's finding says whether the evidence repeated

WHEN the loop makes a finding `judge_repeated_block:<criterion id>` THE loop SHALL give it `repeat_facts.text`, the count of its repeats by whether the blocker's evidence digest (JDG-B29) on the visit that paused is `same` as on the earlier visit it repeats, `different` or `not recorded`.

- GIVEN a repeat whose blocker holds the same evidence digest on both visits WHEN the finding is made THEN `repeat_facts.text` holds `same` 1
- GIVEN a repeat whose two digests differ, and one whose earlier visit holds no digest WHEN the finding is made THEN `text` holds `different` 1 and `not recorded` 1

### JFF-B6 A repeated block's finding says whether the files it cites changed

WHEN the loop makes a finding `judge_repeated_block:<criterion id>` THE loop SHALL give it `repeat_facts.files`, the count of its repeats by whether a file the blocker cites (JUO-B1) `changed` between the two visits, `unchanged` or `not recorded`.

- GIVEN a repeat whose blocker cites `src/a.py`, changed between the two visits WHEN the finding is made THEN `repeat_facts.files` holds `changed` 1
- GIVEN a repeat whose cited files are identical on both visits WHEN the finding is made THEN `files` holds `unchanged` 1
- GIVEN a repeat whose blocker cites no file WHEN the finding is made THEN `files` holds `not recorded` 1

### JFF-B7 A repeated block's finding says how the pause was answered

WHEN a pause that a finding `judge_repeated_block:<criterion id>` counts was answered by a decision THE loop SHALL give the finding `repeat_facts.answers`, the count of its repeats by the operator reason of the decision (CLI-B24), `not given` for a decision with none and `not answered` for a pause no decision has answered.

- GIVEN four repeats, answered with `request`, `judge_error` and no reason and not answered WHEN the finding is made THEN `repeat_facts.answers` holds `request` 1, `judge_error` 1, `not given` 1 and `not answered` 1
- GIVEN a repeat answered with `plan` WHEN the finding is made THEN `answers` holds `plan` 1

### JFF-B8 A repeated block's finding names no side at fault

WHEN the loop makes a finding `judge_repeated_block:<criterion id>` THE loop SHALL give its `repeat_facts` the members `text`, `files` and `answers` and no member that says whether the criterion, the judge, the step or the request is at fault.

- GIVEN such a finding WHEN its document is read THEN `repeat_facts` holds `text`, `files` and `answers` alone
- GIVEN a repeat answered with `judge_error` WHEN the finding is made THEN it holds that word under `answers` and no member that says the judge is at fault

### JFF-B9 A cluster of repeated blocks shows the counts of the facts

WHEN `improve backlog` lists a cluster whose leading cause is `judge_repeated_block:<criterion id>` THE engine SHALL give it `repeat_facts`, beside the counts of PRP-B12, as the sums of the `text`, `files` and `answers` counts of its findings.

- GIVEN two findings of one cluster whose `text` counts are `same` 2 and `same` 1 with `different` 1 WHEN `improve backlog --json` runs THEN the cluster's `repeat_facts.text` holds `same` 3 and `different` 1
- GIVEN a cluster of another cause WHEN `improve backlog --json` lists it THEN it holds no `repeat_facts`

### JFF-B10 A pause for a judge's grades keeps its catch-all finding

WHEN a gate pauses a run with the reason `unresolved_gap`, `unread_place` or `block_repeat` THE loop SHALL make a finding on the gate's unit with the cause `gap_escalation` for the first reason and `escalation:<reason>` for the others, class `fault`, side `workflow`, naming no criterion, and make it also when JFF-B1 makes findings for that pause.

- GIVEN a pause with the reason `unread_place` WHEN the segment exits THEN the findings of the gate's unit hold `escalation:unread_place` of class `fault` and `judge_unread_place:c1` for the criterion the pause names
- GIVEN a pause with the reason `unresolved_gap` WHEN the segment exits THEN the findings hold `gap_escalation`
- GIVEN a pause with the reason `block_repeat` WHEN the segment exits THEN the findings hold `escalation:block_repeat`

### JFF-B11 A pause's named finding and its catch-all are of one event

WHEN one pause gives a finding of JFF-B1 and the catch-all finding (JFF-B10) at a gate's unit THE loop SHALL take the two as findings of one event ([OEV-B1](loop-event-reports.spec.md)).

- GIVEN an unread-place pause whose findings `judge_unread_place:c1` and `escalation:unread_place` both file WHEN filing runs THEN one report is made, under `c1`
- GIVEN the report of that pause's catch-all finding on an open issue WHEN a later exit files the named finding of the pause THEN that issue takes its sighting

### JFF-B13 A named cause and its catch-all share an issue

WHEN the loop looks for the issue ([ISS-B7](loop-issues.spec.md)) of a named cause of JFF-B1, or of the catch-all cause of the same pause reason (JFF-B10), THE loop SHALL take an issue of the other of the two at that unit as its own too, the catch-all cause being the one whose key id ([CID-B1](loop-cause-identity.spec.md)) is the named criterion alone, or that has none.

- GIVEN an open issue of the catch-all of a thread's pause for `c1` at gate `a` WHEN the named finding of `c1` of another thread files at `a` THEN that issue takes its sighting and no issue opens
- GIVEN an open issue of a catch-all whose key id is `c2` WHEN the named finding of `c1` files THEN that issue does not take it
- GIVEN the issue of a named cause of `c1` closed as not planned 5 days ago WHEN the catch-all finding of `c1` of another thread files THEN it is recorded `muted`

### JFF-B12 No text of a judge reaches these findings or what is made from them

WHEN the loop makes a finding of a cause of JFF-B1 or JFF-B2, or writes an issue, a comment, a report or a cluster from one, THE loop SHALL put in them only ids, words, counts and digests, so that no evidence, fix, reason, summary or free-form place a judge wrote reaches any of them (FRC-B18, SEC-B9); the one place they may show is a path that the record's `places` holds, written as LRRP-B3 and LRRP-B4 say, so as a path only in a report to the run's own repository.

- GIVEN a judge whose evidence, fix, summary and free-form place each hold a canary word and whose gate pauses for an unread place WHEN the findings, the issue and comment filed for them in the run's own repository and in another, `report --loop` and `improve backlog` are built THEN no canary is in any of them
- GIVEN a record whose `places` holds `src/a.py` under `c1` WHEN the issue of its finding is written for the run's own repository and for another THEN the first shows `src/a.py` and the second shows `withheld` and no part of the path
- GIVEN a repeat whose blocker cites a file whose name holds a canary word WHEN its finding is made THEN `repeat_facts` holds the words `changed` or `unchanged` and no part of the name

## Acceptance criteria

- JFF-AC1 (JFF-B1, JFF-B2): A fixture run whose scripted judge pauses its gate for an unread place on two criteria, one with a blocker graded UNVERIFIABLE beside another graded UNMET, and a repeated block on one criterion beside one blocked for the first time, makes findings of class `fault` and side `workflow` with the causes of the criteria that pause names, count 1 and `failed` of each criterion, and none for the others; a fixture whose criterion is graded PARTIAL and then MET with the cited file identical makes `judge_flip:c1`, and one whose file changed makes none
- JFF-AC2 (JFF-B3): The findings of two fixture threads of one workflow that paused for an unread place on one criterion at one gate hold one fingerprint, those on another criterion or at another gate hold other fingerprints, and the same pause at two visits gives equal fingerprints
- JFF-AC3 (JFF-B4): Against a fake code host, fixture `judge_unread_place:c1` findings at one gate of three runs under three distinct requests file one issue with no friction judge session asked about them, the same findings of two runs file none and are recorded `below_count`, a friction judge that would answer not attributed changes neither, and findings of five criteria that pass the rule file no more issues in a day than the cap of ICAP-B3 allows
- JFF-AC4 (JFF-B5, JFF-B6, JFF-B7, JFF-B8): The `repeat_facts` of fixture `judge_repeated_block:c1` findings hold the counts of `same`, `different` and `not recorded` for the evidence digest, of `changed`, `unchanged` and `not recorded` for the cited files and of each operator reason, `not given` and `not answered` for the answers, and hold no other member
- JFF-AC5 (JFF-B9): `improve backlog --json` over fixture findings of one cluster holds `repeat_facts` with the sums of their counts, and holds none for a cluster of another cause
- JFF-AC6 (JFF-B10, JFF-B11, JFF-B13): Fixture pauses with the reasons `unresolved_gap`, `unread_place` and `block_repeat` make `gap_escalation`, `escalation:unread_place` and `escalation:block_repeat` beside the named findings, and against a fake code host, with no finding of the pause ranking above the named one ([OEV-B6](loop-event-reports.spec.md)), a named finding comments on an open issue that holds the fingerprint of its catch-all finding, whose key id is the named criterion alone or that has none, and opens no second issue (JFF-B13), is recorded `muted` when that issue was closed as not planned 10 days before with no named duplicate, and opens one issue with its own lines when none exists
- JFF-AC7 (JFF-B12): Against a fake code host, a fixture run whose judge's evidence, fix, summary and free-form place hold a canary word and whose gate pauses for an unread place, and one whose repeat cites a file named by a canary word, leave no canary in any finding, issue body, comment, `report --loop` output or `improve backlog` output, filed to the run's own repository and to another; a path held by `places` shows in the issue to the run's own repository only
- JFF-AC8 (JFF-B13): Against a fake code host, a named and a catch-all finding of one pause reason, of separate threads at one unit, where the catch-all's key id is the named criterion alone or it has none, share the issue of either, which takes the other's sighting while open and mutes it when closed as not planned 5 days before with no named duplicate, and each opens an issue of its own when the catch-all's key id is another criterion

## Open questions

- The proposer and the cause analysis of a cluster of a cause of JFF-B1 or JFF-B2 are given no judge text and no judgement file (judgement files go to `judge_blocked:` clusters only, GJF-B6). Not built here. Owner: engine owner.
