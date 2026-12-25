# A cause named by what failed

## Purpose

A finding often records which check, criterion or standard failed, and two such failures at one place are two faults. This spec states which of those ids join a finding's cause, its key ids, what that does to the cause, and how issues, mutes and bindings made without key ids meet the new causes, so that no fault that is already tracked gets a second issue. Maintainers who triage and close the loop's issues depend on it.

## Depends on

- `self-improvement.spec.md`: the fingerprint (SIL-B2)
- `loop-issues.spec.md`: the cause line, the match to an issue and the mute (ISS-B3, ISS-B7)
- `cause-bindings.spec.md`: the binding a closed issue gives its cause (BND-B1)
- `improvement-proposals.spec.md`: the clusters of the backlog (PRP-B12)
- `artifact-lens.spec.md`: the finding of a corroborated observation (ALN-B34)

## Does not own

- What a finding records of a failed check: `friction-filing-decisions.spec.md`
- Whether a finding names a failing thing and so may file: `friction-filing-decisions.spec.md`
- One finding for each failed criterion of a check: `check-failure-findings.spec.md`
- Which findings of one event make one report: `loop-event-reports.spec.md`
- The comment an issue keeps of its sightings: `loop-seen-again-comment.spec.md`

## Behaviours

### CID-B1 The key ids of a finding

WHEN the loop takes the cause of a finding THE loop SHALL take as its key ids, in text order, the ids of criteria, checks and standards it holds as failed by a check, named by a decision or a pause or cited by an artifact observation ([ALN-B34](artifact-lens.spec.md)), a cited standard's id being its file with the text of the cited line, and take none when there is no such id or its cause already names each.

- GIVEN a `check_fail:<unit>` finding whose failed id is `a` WHEN its key ids are taken THEN they are `a`, and a finding of a cause `judge_blocked:c1` that holds `c1` has none
- GIVEN observations of one category citing two lines of one standard file that differ in text WHEN their key ids are taken THEN they differ, and the same line moved to another line number keeps its key id

### CID-B2 Different key ids are different causes

WHEN a finding has key ids THE loop SHALL take its cause key from side, workflow, cause and key ids, so that it has its own count, mute and binding, its fingerprint staying as SIL-B2 makes it.

- GIVEN `check_fail:<unit>` findings of failed `a` in one run and of failed `b` in another, with no issue of either WHEN they file THEN two issues open
- GIVEN the issue of failed `a` closed as not planned 5 days ago WHEN a finding of failed `b` files THEN it is not muted
- GIVEN a finding with no key id WHEN it files THEN its cause and its issue are those of its side, workflow and cause

### CID-B3 The issue of a finding with key ids

WHEN the loop looks for the open issue, or else the closed one, of a finding with key ids ([ISS-B7](loop-issues.spec.md)) THE loop SHALL take, whatever their ages and close times, the first of these: one that holds its fingerprint line and no cause line but its own or that of its cause without key ids; one that holds its cause line; one that holds that line of its cause without key ids.

- GIVEN an open issue that holds only the line of a cause WHEN a finding of that cause with key ids files at another unit THEN that issue takes the sighting and no issue opens
- GIVEN an open issue of failed `a` and a finding of the same unit with failed `b` WHEN it files THEN it does not go to that issue, although the issue holds the finding's fingerprint line
- GIVEN the issue of the cause without key ids closed as not planned 10 days ago, or as a duplicate naming an open issue WHEN the finding files THEN it is recorded `muted`, or the named issue takes the sighting (BND-B1)

### CID-B4 A count takes only records of the same key ids

WHEN the loop counts findings, their runs, requests or machines, or judge answers about them, to decide whether a finding files or is held THE loop SHALL count only those that hold the same key ids as that finding, or none.

- GIVEN three runs whose records of one fingerprint hold the key ids `a`, `b` and `b` WHEN a finding of `a` is counted THEN one run is counted
- GIVEN two runs of records with no key id and one that holds `a` WHEN a finding of `a` is counted THEN three runs are counted
- GIVEN an answer of the friction judge about a finding of `b` and one about a finding of `a`, both of one fingerprint WHEN the answers for a finding of `a` are counted THEN one answer is counted

### CID-B5 No issue is closed or rewritten

WHEN a finding with key ids files THE loop SHALL leave the body and the state of an issue made without key ids unchanged.

- GIVEN an open issue made for a cause without key ids WHEN findings of that cause with two different key ids file into it THEN its body and state are unchanged and its running comment holds the sightings

### CID-B6 Clusters keep key ids apart

WHEN the loop clusters findings (PRP-B12) THE loop SHALL take a finding's key ids as part of its leading cause.

- GIVEN findings of failed `a` and failed `b` of one cause at one unit WHEN clusters are listed THEN there are two clusters

### CID-B7 A proposal made without key ids counts

WHEN the loop looks for the latest proposal of a cluster that has key ids and none of its own exists THE loop SHALL take the latest proposal of the same side, workflow, unit and cause without key ids as its latest one.

- GIVEN a proposal rejected for a cluster without key ids WHEN the cluster of the same cause with key ids is looked at THEN that rejected proposal is its latest one

### CID-B8 The title tells causes that differ by key ids apart

WHEN the loop writes the title of an issue for a finding that has key ids THE loop SHALL end the title with ` (` and the ids, in text order and separated by `, `, and `)`, each shown as the `id` type admits it and else as `~` and the first 8 characters of the id's digest, and, when the ids are longer than 60 characters, only the ids that fit followed by `+` and the number left out and the first 8 characters of the digest of all the ids, so that two causes with different key ids never have one title.

- GIVEN two findings of `check_fail:<unit>` of failed `a` and failed `b` WHEN they file THEN the titles end ` (a)` and ` (b)`
- GIVEN two failed ids that the type does not admit, or two lists of ids that are cut at the same place WHEN they file THEN the two titles differ
- GIVEN a finding with no key id WHEN it files THEN its title is as before, and an issue already open keeps its title
- GIVEN two creates of causes with key ids `a, b` and `a, c` kept waiting by a cap WHEN they are delivered THEN each is titled as a direct filing titles it, and a create queued before this version, with no ids in its title, keeps its title as it was read

## Acceptance criteria

- CID-AC1 (CID-B1, CID-B2): Against a fake code host, findings of one cause and unit with failed `a` and failed `b`, of separate runs, open two issues and each mutes alone, a finding whose cause names the one criterion it holds has no key id, observations citing two standard lines of different text open two issues, and a finding with no key id files under its side, workflow and cause alone
- CID-AC2 (CID-B3): Against a fake code host, an open issue of a cause without key ids takes the sighting of a finding of that cause with key ids at any unit and no issue opens, an issue of other key ids does not take it although it holds the fingerprint line, and an issue that holds the fingerprint line is taken before one that holds only the finding's cause line
- CID-AC3 (CID-B3): Against a fake code host, a finding with key ids is `muted` when the issue of its cause without key ids was closed as not planned 10 days ago with no named duplicate, and, when that issue was closed as a duplicate that names an open issue, goes to the named issue although a binding kept for the cause without key ids names another, its own binding kept under its own cause key ([BND-B8](cause-bindings.spec.md))
- CID-AC4 (CID-B4): Over fixture ledger rows, judge answers and a thread's findings, the pattern rule's count, the hold's count of the runs that saw a finding, the count of judge answers and the count of a thread's findings take those with the same key ids and those with none, and not those with others
- CID-AC5 (CID-B5): Against a fake code host that records its calls, filing findings with key ids makes no close, reopen or body edit of an issue made without them
- CID-AC6 (CID-B6, CID-B7): `improve backlog` over fixture findings of failed `a` and `b` of one cause at one unit lists two clusters, and a rejected proposal of the cluster without key ids counts as the latest proposal of each that has none of its own
- CID-AC6 (CID-B8): Over fixture findings of each kind of key id (a failed id, a criterion, a check id, a standard, several ids, ids the type refuses, ids cut at the same place) the title ends with the ids as CID-B7 says, no two findings with different key ids have one title, a finding with no key id keeps its title, and no title holds `@`
