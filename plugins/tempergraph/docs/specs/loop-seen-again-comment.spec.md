# The loop's seen-again comment

## Purpose

A later sighting of a fault is shown on the open issue that holds it, a loop issue or another, by one running comment of the loop there, edited in place to hold since when the fault was seen, how often, in which versions and units, with the run's environment, run and steps once. No sighting is held back by a count. The loop knows the comment as its own by a record it keeps in the machine's state root and writes its figures from that record. Maintainers who triage the issues the loop writes on depend on it.

## Depends on

- `loop-held-findings.spec.md`: a finding that has passed the hold (HLF-B1)
- `loop-issues.spec.md`: the issue a finding goes to (ISS-B7); the sections of a "seen again" comment (ISS-B8, ISS-B11, ISS-B12)
- `cause-bindings.spec.md`: the open target of a bound cause (BND-B3)
- `cause-prebinding.spec.md`: the open issue a cause is sent to (PBD-B4)
- `loop-event-reports.spec.md`: the findings of one report (OEV-B4) and a following finding named on its report's issue (OEV-B8)
- `self-improvement.spec.md`: a write the code host refused waits in the outbox (SIL-B19)

## Does not own

- Which issue a finding goes to, the sections and fields of a comment, and the delivery and age of a waiting entry: `loop-issues.spec.md`
- The first line of a comment and what it never holds: `loop-issue-text.spec.md`
- The sentences about the causes that a named duplicate sent to an issue: `cause-bindings.spec.md`
- The sentence about the causes that a bind line sent to an issue: `cause-prebinding.spec.md`
- The comment that carries an analysis result: `loop-analysis-result.spec.md`
- What a dry run keeps of a write: `loop-filing-state.spec.md`

## Behaviours

### SAC-B1 A sighting on an issue without the loop's comment adds one

WHEN a report's findings that have passed the hold ([HLF-B1](loop-held-findings.spec.md)) are sighted on an open issue (ISS-B7, BND-B3, PBD-B4, OEV-B8) that holds no running comment of the loop's own (SAC-B8) THE loop SHALL add one comment that carries `<!-- tempergraph:seen_again=<cause key> -->` of the report's cause, counts this sighting and each waiting one (SAC-B11) and holds their versions, units and causes, this sighting's thread and, as since when, the time of the first of them.

- GIVEN an open loop issue of a cause and no comment of the loop on it WHEN a finding of the cause files THEN the issue gets one comment with the line, since when, the count 1, the sighting's thread, its engine and workflow versions, its units and its causes
- GIVEN an open issue a person opened, the target of a bound cause, that holds no comment of the loop WHEN a finding of the cause files THEN it gets that comment

### SAC-B2 A later sighting edits that comment

WHEN findings that have passed the hold are sighted on an open issue that holds the loop's own running comment (SAC-B8) THE loop SHALL edit that comment in place to hold the recorded count (SAC-B7) plus one for each report ([OEV-B4](loop-event-reports.spec.md)) of these findings and each waiting sighting (SAC-B11) not yet in it, the thread of this sighting, each unit, version and cause seen at any sighting once and the same since when, and add no comment.

- GIVEN a comment with the count 2, the units `a` and `b` and the version `1` WHEN a sighting of thread `t` at unit `c` of version `2` files THEN the issue still holds that one comment, with the count 3, thread `t`, the units `a`, `b` and `c`, the versions `1` and `2` and the same since when
- GIVEN two causes of separate events that are sighted on one issue WHEN both file THEN one comment of the loop holds both, with the count 2 and no second comment
- GIVEN a report of three findings of one event WHEN it files on an issue whose comment has the count 2 THEN the count is 3

### SAC-B3 The comment holds the run's context once

WHEN the loop adds or edits the running comment THE loop SHALL write in it the sections `## Environment`, `## Run`, `## Steps to reproduce`, `## Run log` and `## Evidence` of a "seen again" comment ([ISS-B8, ISS-B11, ISS-B12](loop-issues.spec.md)) once, as the latest sighting reads them, naming no following finding (OEV-B8) but that sighting's.

- GIVEN a comment edited at five sightings WHEN it is read THEN each of the five sections is in it once and `## Run` shows the thread of the fifth
- GIVEN a sighting whose run log differs from the last one's WHEN it edits the comment THEN `## Run log` shows the new run's lines and none of the earlier run's
- GIVEN a comment that names a finding which followed in one report WHEN a sighting of a report with no following finding edits it THEN it names no following finding and still lists that finding's cause

### SAC-B4 Only the loop's own running comment is changed

WHEN the loop writes the running comment of an issue THE loop SHALL change no comment except that one (SAC-B8), and neither close nor edit the issue.

- GIVEN an open loop issue with three older comments of the loop, a person's comment and a body WHEN a finding files THEN one comment is added and the older comments, the person's comment and the body are unchanged and the issue stays open
- GIVEN that issue WHEN the next sighting files THEN only the added comment changes

### SAC-B5 A failed edit adds no comment

WHEN the code host refuses the edit of the running comment or cannot be reached THE loop SHALL add no comment and keep the edit waiting as it keeps a refused write ([SIL-B19](self-improvement.spec.md)).

- GIVEN a code host that refuses the edit WHEN a sighting files THEN the issue still holds one running comment of the loop and the edit waits in the outbox
- GIVEN that edit waiting and a host that accepts it WHEN the next filing delivers it THEN the comment is edited, none is added and the entry has left the outbox

### SAC-B7 The loop records the comment it writes

WHEN the loop adds or edits the running comment of an issue, at a sighting or by delivering a waiting entry, THE loop SHALL record in the machine's state root the comment's id, a digest of the text the host returned for it, else of the text it sent, the repository, the issue, since when, the count, the versions, the units and causes it wrote in it and, for each cause a named duplicate (BND-B3) or a bind line (PBD-B4) sent there, its workflow and units, which of the two sent it and the number of a named duplicate's closed issue.

- GIVEN an open issue with no comment of the loop WHEN a finding files THEN the comment is added and the record holds its id, the issue, since when, the count 1, the versions, the units and the cause of the finding
- GIVEN a first comment that the code host refused and that waits in the outbox WHEN the next filing delivers it THEN the record holds that comment, and the next sighting edits it and adds none
- GIVEN a cause that a named duplicate sends to the issue WHEN its sighting is written THEN the record holds, beside the cause, its workflow and units, that a named duplicate sent it and the closed issue's number

### SAC-B8 Only the comment the loop recorded is its own

WHEN the loop looks for its running comment on an open issue THE loop SHALL take as its own only the comment that its record names for that repository and issue, whatever cause it was made under, and that is among the issue's comments, and no other comment, whoever wrote it and whatever it says.

- GIVEN an open issue with a person's comment and a bot's comment that each copy the hidden line, a `Sightings: 9` line and a unit that is not the loop's WHEN a finding files THEN both are unchanged and one comment is added, with the count 1 and without that unit
- GIVEN a record made under a cause key that names the issue and its comment WHEN a finding of another cause is sighted on the issue THEN that comment is edited
- GIVEN a recorded comment that is not among the issue's comments, or one that another machine added and this state root holds no record of, WHEN a finding files THEN one comment is added, with the count 1, and the other comment is unchanged

### SAC-B9 The figures come from the loop's record

WHEN the loop writes the running comment THE loop SHALL take since when, the count, the versions, the units, the causes and what SAC-B7 records of each cause from its record of that comment, the waiting sightings (SAC-B11) and this sighting alone, counting each sighting once, never from the text of a comment on the code host.

- GIVEN the loop's comment with the count 2 and the units `a` and `b`, edited on the host to read `Sightings: 9` and the unit `x` WHEN a sighting of thread `t` at unit `c` files THEN the new running comment (SAC-B12) holds the count 3, thread `t` and the units `a`, `b` and `c`, and not the unit `x`
- GIVEN the same comment edited on the host to hold no count line WHEN a sighting files THEN the new comment's count is 3

### SAC-B10 A waiting edit never lowers the count a comment shows

WHEN the loop delivers a waiting edit of a running comment and the count that the comment shows on the code host, read for this comparison only, is above the count the edit holds THE loop SHALL drop the entry and send nothing.

- GIVEN an edit with the count 3 waiting and the comment since edited to show the count 5 WHEN the entry is delivered THEN nothing is sent, the comment still shows 5, no comment is added and the entry has left the outbox
- GIVEN an edit with the count 4 waiting and the comment showing 4 WHEN the entry is delivered THEN the edit is delivered and the entry has left the outbox
- GIVEN an edit waiting and a code host that cannot be reached when the comment is read WHEN the entry is delivered THEN the entry stays in the outbox, as SAC-B5 keeps a refused edit

### SAC-B11 A sighting that waits is counted by the next

WHEN a sighting is made while a write of the issue's running comment waits in the outbox THE loop SHALL count the waiting sightings in what it writes and leave one running comment on the issue.

- GIVEN a refused edit that waits with the count 2 WHEN a third sighting files and the host accepts THEN the comment shows the count 3 and, after the waiting entry is delivered or dropped, still 3
- GIVEN a refused first comment that waits WHEN a second sighting files THEN the issue ends with one running comment that shows the count 2
- GIVEN a comment with the count 2 and a sighting at unit `c` whose edit the host refused and that waits WHEN a sighting at unit `d` files and the host accepts its edit THEN the comment shows the count 4, the recorded 2 with the waiting and the new sighting, and names both `c` and `d`

### SAC-B12 A comment that is no longer what the loop wrote is left alone

WHEN the loop would edit its running comment and the comment's text on the host no longer has the digest the loop recorded when it wrote it (SAC-B7), or the record holds no digest THE loop SHALL change that comment in no way, add one comment as SAC-B1 says, carrying on the figures of the record, and record the new comment as the running one with its digest; a comment whose text still has the digest is edited as SAC-B2 says, so that a sighting costs one write in each case.

- GIVEN a running comment that a person appended a line to WHEN a sighting files THEN that comment is unchanged, one comment is added with the count of the record plus one, and the next sighting edits the added comment
- GIVEN a record made before this version, which holds no digest, and a comment of the loop WHEN a sighting files THEN the comment is unchanged and one is added
- GIVEN a running comment whose text is unchanged and a host that gives it with other line ends WHEN a sighting files THEN it is edited
- GIVEN a host that keeps the text it is sent with changes (escaped characters, a cut) and returns the changed text WHEN two sightings file THEN the second edits the comment and adds none
- GIVEN a waiting edit whose comment was changed by a person since WHEN it is delivered THEN it is sent as an added comment and the changed comment is unchanged

## Acceptance criteria

- SAC-AC1 (SAC-B1, SAC-B4): Against a fake code host, an open loop issue with older comments of the loop and a person's comment, none carrying the hidden line, and a person's issue that a cause is bound to each get one comment with the line, since when, the count 1, the thread, the versions, the units and the causes at the first sighting, and no older comment, person's comment or issue body is edited and no issue is closed
- SAC-AC2 (SAC-B2, SAC-B3): Against a fake code host, five fixture sightings of two causes on one open issue leave one comment of the loop, with the count 5, the thread of the fifth, every unit, version and cause once, the same since when, each of the five sections once as the fifth reads it and only the fifth's following findings, and a later report of three findings of one event adds one to the count
- SAC-AC3 (SAC-B5): Against a fake code host that refuses edits, a sighting on an issue that has the comment adds no comment and leaves the edit in the outbox, and the next filing against a host that accepts edits the comment and leaves one running comment
- SAC-AC5 (SAC-B7): Against a fake code host, the comment that a first sighting adds, the one that a waiting entry delivers at a later filing and the one that a second sighting edits are each recorded in the state root with the comment's id, the repository, the issue, since when, the count, the versions, the units and the causes written in it, and for a cause a named duplicate or a bind line sent there its workflow and units, which of the two and a named duplicate's closed issue number
- SAC-AC6 (SAC-B8, SAC-B4, SAC-B9): Against a fake code host, an open issue with a person's and a bot's comment that copy the hidden line, and one with a comment carrying the line that no record names, get one added comment with the count 1 and none of the others is edited, a record made under another cause key of the issue has its comment edited, a recorded comment that is gone is replaced by one added comment, and a canary word in the foreign comments is in no comment, outbox entry or record of the loop
- SAC-AC7 (SAC-B9, SAC-B12): Against a fake code host whose copy of the loop's comment was edited to read another count, another unit or another closed issue, or to hold no count, the comment is left as the person made it and the added comment holds the figures, causes and closed issues of the loop's record, with this sighting and those that wait, and nothing of the edited text, a canary word planted in it included
- SAC-AC8 (SAC-B10, SAC-B5): Against a fake code host that refuses one edit and takes a later sighting's edit, the first edit delivered afterwards leaves the count as the later edit made it, adds no comment and leaves the outbox; an edit of the same count as the comment shows is delivered; and an edit whose comment cannot be read stays in the outbox
- SAC-AC9 (SAC-B11): Against a fake code host that refuses a write, of the first comment or of a later edit, then accepts, two or three fixture sightings leave one running comment whose count is the number of sightings, after the outbox is delivered
- SAC-AC10 (SAC-B12): Against a fake code host, a running comment a person appended to, one of a record with no digest, one with other line ends and a waiting edit of a comment that a person changed are left alone, edited, edited and added as a comment in turn, the added comment is then the one edited, and each sighting is one write
