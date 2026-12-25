# Filings of one cause at overlapping times

## Purpose

Two filings on one machine can send findings of one cause at the same time, and each would open the cause's issue. This spec states how they leave one issue for it. A hold on a cause keeps two filings to one issue only when both look for it in one place, one that waits too long does not go on without it, and each reads the issues after it holds; ICAP-B17, OVL-B1 and OVL-B2 ask for all three. Maintainers who triage the loop's issues depend on it.

## Depends on

- `loop-issues.spec.md`: one issue per cause (ISS-B7); the delivery of a waiting create (ISS-B16, ISS-B17)
- `loop-seen-again-comment.spec.md`: the running comment of the loop's own on an issue (SAC-B8)
- `loop-event-reports.spec.md`: which findings are routed on their own (OEV-B14)
- Outside: the code host's list of a repository's issues

## Does not own

- The daily cap on new issues and how two filings share it: `loop-issue-cap.spec.md`
- The running comment and the count it shows: `loop-seen-again-comment.spec.md`
- Which issue a cause goes to: `loop-issues.spec.md`

## Behaviours

### ICAP-B17 Overlapping filings of one cause leave one issue

WHEN two filings on one machine send findings of one cause key ([ISS-B7](loop-issues.spec.md)) to one repository at overlapping times THE loop SHALL leave one issue for the cause, with at most one running comment of each state root on it ([SAC-B8](loop-seen-again-comment.spec.md)), however long the earlier one takes and whatever their state roots and engine home folders, with a cap in force for both, for one or for neither.

- GIVEN a cap of 5, no issue of the cause open and two filings of it, the second begun before the first has ended and holding the cause within its wait, WHEN both end THEN the code host holds one new issue for the cause and one comment on it
- GIVEN no cap and a filing whose wait for the cause runs out after the earlier one has read the issues and before it has opened the cause's issue WHEN both have ended THEN the code host holds one issue for the cause and the later one's sighting waits (OVL-B1)
- GIVEN two filings of one cause with engine home folders of their own, the second begun before the first has ended, WHEN both end THEN the code host holds one new issue for the cause

### OVL-B1 A cause that cannot be held waits

WHEN a filing cannot hold, within its wait, a cause of its findings routed on their own (OEV-B14) or of a waiting create it delivers THE loop SHALL send nothing to the code host for that cause, keep its sightings waiting in the outbox with the note `cause_held` and go on with its other causes.

- GIVEN a cause held past a filing's wait and a finding of another cause WHEN the filing runs THEN the first waits with `cause_held` and the second is sent
- GIVEN that entry WHEN a later filing that can hold the cause delivers it THEN it goes as [ISS-B16 and ISS-B17](loop-issues.spec.md) say

### OVL-B2 Issues are read after the cause is held

WHEN a filing holds causes of a repository THE loop SHALL read that repository's issues after it holds them and decide a cause on no list read before that cause was held.

- GIVEN a filing that read the issues before it could hold a cause WHEN it holds the cause THEN it reads the issues again before it decides it

### OVL-B3 Two causes on one issue share one running comment

WHEN a filing writes or edits the running comment of an issue (SAC-B2) THE loop SHALL hold, after the holds of its causes (OVL-B1) and in the order of the repository names, one hold for each repository of its writes before it reads the comment's record, and keep it until the comment is written and recorded, and write the record of the comments (SAC-B7) under a lock of its own, so that two filings of different causes on one open issue leave one running comment; a repository's hold that is not got within its wait is not waited for again, and the filing goes on. The hold is that of the repository and not of the issue, since the issue is known only after the decision; a hold is kept on one machine and not across machines or state roots.

- GIVEN two processes that each sight a different cause on one open issue at one moment WHEN both end THEN the issue holds one running comment of the loop
- GIVEN a finding with key ids and one of the same cause with none, filed at one moment by two processes WHEN both end THEN one issue holds both (the hold of a cause with key ids is also taken on its cause without them)
- GIVEN a waiting edit or added comment, or a waiting create of a cause with key ids, in the outbox WHEN a filing delivers it THEN it takes the repository's hold, and a waiting keyed create also the hold of its cause without key ids
- GIVEN two filings on different repositories WHEN both run THEN neither waits for the other's hold

## Acceptance criteria

- ICAP-AC17 (ICAP-B17): Against a memory code host, two overlapping filings of one cause, the second begun before the first has ended and holding the cause within its wait, leave one new issue and one comment on it under a cap, under no cap and with a cap on one side only, also with engine home folders of their own, and two overlapping filings of two causes leave one new issue for each and no comment
- OVL-AC1 (OVL-B1, OVL-B2, ICAP-B17): Against a memory code host, when the earlier filing has read the issues, the later one's wait runs out and only then the earlier one opens the cause's issue, the host holds one issue for the cause, the later filing keeps its sighting waiting with the note `cause_held`, sends its other cause, and reads the issues after its holds, and a later filing delivers the sighting to that issue
- OVL-AC2 (OVL-B1): Against a memory code host, a filing that cannot hold the cause of a waiting create it would deliver sends nothing for that cause, leaves the entry in the outbox with the note `cause_held` and sends its other causes
- OVL-AC3 (OVL-B3): With two real processes and a memory code host kept in one file, two causes sighted at once on one open issue leave one running comment
- OVL-AC4 (OVL-B3, CID-B3): With two real processes, a finding with key ids and one of the same cause with none filed at once open one issue
- OVL-AC5 (OVL-B3): A filing that delivers a waiting edit and a waiting keyed create takes the repository's hold and the holds of the keyed cause and of its plain key
