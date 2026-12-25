# A cause named by what failed

## Purpose

A finding often records which check, criterion or standard failed, and two such failures at one place are two faults. This spec states what a finding's failing thing is, how it joins the finding's cause, and how issues, mutes and bindings made without it meet the new causes, so that no fault that is already tracked gets a second issue. Maintainers who triage and close the loop's issues depend on it.

## Depends on

- `self-improvement.spec.md`: the fingerprint and the rule that counts runs (SIL-B2, SIL-B3)
- `loop-issues.spec.md`: the cause line, the match to an issue and the mute (ISS-B3, ISS-B7)
- `cause-bindings.spec.md`: the binding a closed issue gives its cause (BND-B1)
- `improvement-proposals.spec.md`: the clusters of the backlog (PRP-B12)
- `artifact-lens.spec.md`: the finding of a corroborated observation (ALN-B34)
- `loop-event-reports.spec.md`: which findings are routed on their own (OEV-B14)

## Does not own

- What a finding records of a failed check: `friction-filing-decisions.spec.md`
- One finding for each failed criterion of a check: `check-failure-findings.spec.md`
- Which findings of one event make one report: `loop-event-reports.spec.md`
- The comment an issue keeps of its sightings: `loop-seen-again-comment.spec.md`

## Behaviours

### CID-B1 The failing thing of a finding

WHEN a finding holds ids of what failed, as a failed check, a criterion that a decision or a pause names, or the criterion or standard an artifact observation cites ([ALN-B34](artifact-lens.spec.md)), THE loop SHALL take those ids, in text order, as its failing thing, and none when no such id is held or the cause code already names each.

- GIVEN a `check_fail:<unit>` finding whose failed id is `a` WHEN its failing thing is taken THEN it is `a`, and a finding of a cause `judge_blocked:c1` that holds `c1` has none
- GIVEN observations of one category citing two lines of one standard file that differ in text WHEN their failing things are taken THEN they differ, and the same line moved to another line number keeps its failing thing

### CID-B2 Different failing things are different causes

WHEN a finding has a failing thing THE loop SHALL treat it as a cause of its own, keyed by side, workflow, cause code and failing thing, with its own count, mute and binding and, where it is routed on its own (OEV-B14), its own issue, its fingerprint staying as SIL-B2 makes it.

- GIVEN `check_fail:<unit>` findings of failed `a` in one run and of failed `b` in another, with no issue of either WHEN they file THEN two issues open
- GIVEN the issue of failed `a` closed as not planned 5 days ago WHEN a finding of failed `b` files THEN it is not muted
- GIVEN a finding with no failing thing WHEN it files THEN its cause and its issue are those of its side, workflow and cause code

### CID-B3 The issue of a finding with a failing thing

WHEN the loop looks for the open or closed issue of a finding with a failing thing ([ISS-B7](loop-issues.spec.md)) THE loop SHALL take the first of these: one that holds its fingerprint line and no cause line but its own or that of its cause code alone; one that holds its cause line; one that holds that line of its cause code alone.

- GIVEN an open issue that holds only the line of the cause code WHEN a finding of that code with a failing thing files at another unit THEN that issue takes the sighting and no issue opens
- GIVEN an open issue of failed `a` and a finding of the same unit with failed `b` WHEN it files THEN it does not go to that issue, although the issue holds the finding's fingerprint line
- GIVEN the issue of the cause code alone closed as not planned 10 days ago, or as a duplicate naming an open issue WHEN the finding files THEN it is recorded `muted`, or the named issue takes the sighting (BND-B1)

### CID-B4 Runs are counted for one failing thing

WHEN a finding would file by a rule that counts the runs, requests or machines of its fingerprint (SIL-B3) THE loop SHALL count the records of that fingerprint that name the same failing thing or name none.

- GIVEN three runs whose records of one fingerprint name `a`, `b` and `b` WHEN a finding of `a` is counted THEN one run is counted
- GIVEN two runs of records with no failing thing and one that names `a` WHEN a finding of `a` is counted THEN three runs are counted

### CID-B5 No issue is closed or rewritten

WHEN a finding with a failing thing files THE loop SHALL close, reopen and rewrite no issue body that was made without a failing thing.

- GIVEN an open issue of a cause code alone WHEN findings of two failing things file into it THEN its body and state are unchanged and its running comment holds the sighting

### CID-B6 Clusters keep failing things apart

WHEN the loop clusters findings (PRP-B12) THE loop SHALL take a finding's failing thing as part of its leading cause.

- GIVEN findings of failed `a` and failed `b` of one cause code at one unit WHEN clusters are listed THEN there are two clusters

### CID-B7 A proposal of the cause code counts for its failing things

WHEN the loop looks for the latest proposal of a cluster that has a failing thing and none of its own exists THE loop SHALL take the latest proposal of the same side, workflow, unit and cause code without a failing thing as its latest one.

- GIVEN a proposal rejected for a cluster without a failing thing WHEN the cluster of the same cause code with a failing thing is looked at THEN that rejected proposal is its latest one

## Acceptance criteria

- CID-AC1 (CID-B1, CID-B2): Against a fake code host, findings of one cause code and unit with failed `a` and failed `b`, of separate runs, open two issues and each mutes alone, a finding whose cause code names its criterion keeps the key of its code, observations citing two standard lines open two issues, and a finding with no failing thing keeps the key and issue it had
- CID-AC2 (CID-B3): Against a fake code host, an open issue of the cause code alone takes the sighting of a finding with a failing thing at any unit and no issue opens, an issue of another failing thing does not take it although it holds the fingerprint line, and an issue that holds the fingerprint line is taken before one that holds only the finding's cause line
- CID-AC3 (CID-B3): Against a fake code host, a finding with a failing thing is `muted` when the issue of its cause code alone was closed as not planned 10 days ago, and, when that issue was closed as a duplicate that names an open issue, goes to the named issue although a binding kept under the older key names another, its own binding kept under its own cause key
- CID-AC4 (CID-B4): Over fixture ledger rows, a rule that counts runs counts those of the same failing thing and those that name none, and not those of another
- CID-AC5 (CID-B5): Against a fake code host that records its calls, filing findings with failing things makes no close, reopen or body edit of an issue made without one
- CID-AC6 (CID-B6, CID-B7): `improve backlog` over fixture findings of failed `a` and `b` lists two clusters, and a rejected proposal of the cluster without a failing thing counts as the latest proposal of each
