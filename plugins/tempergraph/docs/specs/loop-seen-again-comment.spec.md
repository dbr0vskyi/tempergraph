# The loop's seen-again comment

## Purpose

A later sighting of a cause that an open loop issue holds is shown by one comment of the loop on that issue, marked by a hidden line and edited in place at each sighting to hold the number of sightings, the thread of the latest one and the units seen, with the run's environment, run and steps once. The loop knows the comment as its own by a record it keeps in the machine's state root when it writes it, and writes the count and the units from that record, so that a comment of a person, a bot or another machine that copies the hidden line or the numbers is neither edited nor read. A maintainer who opens the issue reads one current comment of the loop in place of a pile of long repeats, and the comments of the issue do not grow with the recurrences of its cause on one state root. Maintainers who triage the loop's issues depend on it.

## Depends on

- `loop-held-findings.spec.md`: a finding that has passed the hold (HLF-B1)
- `loop-issues.spec.md`: one issue for each cause (ISS-B7); the sections of a "seen again" comment (ISS-B8, ISS-B11, ISS-B12); the day's bound of comments (ISS-B13)
- `self-improvement.spec.md`: a write the code host refused waits in the outbox (SIL-B19)

## Does not own

- Which issue a finding goes to, the sections and fields of a comment, and the delivery and age of a waiting entry: `loop-issues.spec.md`
- The first line of a comment and what it never holds: `loop-issue-text.spec.md`
- The comment on the open target of a closed duplicate: `cause-bindings.spec.md`
- The comment on a pre-bound issue: `cause-prebinding.spec.md`
- What a dry run keeps of a write: `loop-filing-state.spec.md`

## Behaviours

### SAC-B1 A sighting of a cause whose open issue holds no comment of the loop's own adds one

WHEN a finding that has passed the hold ([HLF-B1](loop-held-findings.spec.md)) would add a "seen again" comment to an open loop issue ([ISS-B7](loop-issues.spec.md)) that holds no comment of the loop's own for its cause (SAC-B8) THE loop SHALL add one comment that carries the hidden line `<!-- tempergraph:seen_again=<cause key> -->` of its cause, the number 1 as its count of sightings, the thread of the sighting and the units of its findings.

- GIVEN an open loop issue of a cause and no comment that carries the line WHEN a finding of the cause files THEN the issue gets one comment with the line, the count 1, the sighting's thread and its units
- GIVEN an open loop issue with three older comments of the loop that carry no such line WHEN a finding of its cause files THEN one comment is added, with the count 1

### SAC-B2 A later sighting edits that comment

WHEN a finding that has passed the hold would add a "seen again" comment to an open loop issue that holds the loop's own comment of its cause (SAC-B8) THE loop SHALL edit that comment in place to hold its count plus one, the thread of this sighting and each unit seen at any sighting once, and add no comment.

- GIVEN a comment of SAC-B1 with the count 2 and the units `a` and `b` WHEN a sighting of thread `t` at unit `c` files THEN the issue still holds that one comment, with the count 3, thread `t` and the units `a`, `b` and `c`
- GIVEN five sightings of one cause on one open issue WHEN the fifth files THEN the issue holds one comment of the loop for the cause, with the count 5
- GIVEN a sighting at a unit that the comment lists WHEN it files THEN the count rises by one and the unit is listed once

### SAC-B3 The comment holds the run's context once

WHEN the loop adds or edits the comment of a cause THE loop SHALL write in it the sections `## Environment`, `## Run`, `## Steps to reproduce`, `## Run log` and `## Evidence` of a "seen again" comment ([ISS-B8, ISS-B11, ISS-B12](loop-issues.spec.md)) once, as the latest sighting reads them.

- GIVEN a comment edited at five sightings WHEN it is read THEN each of the five sections is in it once and `## Run` shows the thread of the fifth
- GIVEN a sighting whose run log differs from the last one's WHEN it edits the comment THEN `## Run log` shows the new run's lines and none of the earlier run's

### SAC-B4 Only the loop's own comment of the cause is changed

WHEN the loop writes the comment of a cause THE loop SHALL change no comment except the loop's own comment of that cause (SAC-B8), and neither close nor edit the issue.

- GIVEN an open loop issue with three older comments of the loop, a person's comment and a body WHEN a finding of its cause files THEN one comment is added and the older comments, the person's comment and the body are unchanged and the issue stays open
- GIVEN that issue WHEN the next sighting files THEN only the added comment changes

### SAC-B5 A failed edit adds no comment

WHEN the code host refuses the edit of the comment of a cause or cannot be reached THE loop SHALL add no comment and keep the edit waiting as it keeps a refused write ([SIL-B19](self-improvement.spec.md)).

- GIVEN a code host that refuses the edit WHEN a sighting files THEN the issue still holds one comment of the loop for the cause and the edit waits in the outbox
- GIVEN that edit waiting and a host that accepts it WHEN the next filing delivers it THEN the comment is edited, none is added and the entry has left the outbox

### SAC-B6 An edit does not count toward the day's bound of comments

WHEN the loop edits the comment of a cause THE loop SHALL not count the edit toward the bound of "seen again" comments a day ([ISS-B13](loop-issues.spec.md)), which applies to a comment that the loop adds.

- GIVEN an open loop issue whose comment of SAC-B1 was added today WHEN four more sightings file in the same UTC day THEN each edits the comment, no `comment_capped` record is written and the count is 5
- GIVEN an open loop issue that holds no comment of the loop's own for its cause, on which the loop commented today WHEN a finding of its cause files THEN no comment is added and one `comment_capped` record holds the issue's number

### SAC-B7 The loop records the comment it writes

WHEN the loop adds or edits the "seen again" comment of a cause on an open loop issue, at a sighting or by delivering a waiting entry, THE loop SHALL record in the machine's state root the comment's id, the issue and the cause, and the count and the units it wrote in it.

- GIVEN an open loop issue with no comment of the loop's own WHEN a finding of the cause files THEN the comment is added and the record holds its id, the issue, the cause, the count 1 and the units of the finding
- GIVEN a first comment that the code host refused and that waits in the outbox WHEN the next filing delivers it THEN the record holds that comment, and the next sighting edits it and adds none
- GIVEN the recorded comment with the count 1 and one unit WHEN a sighting at a second unit edits it THEN the record holds the count 2 and both units

### SAC-B8 Only the comment the loop recorded is its own

WHEN the loop looks for its comment of a cause on an open loop issue THE loop SHALL take as its own only the comment that its record names for that issue and cause and that is among the issue's comments, and no other comment, whoever wrote it and whatever it says, the hidden line of the cause included.

- GIVEN an open loop issue with a person's comment and a bot's comment that each copy the hidden line of the cause, a `Sightings: 9` line and a unit that is not the loop's WHEN a finding of the cause files THEN both are unchanged and one comment is added, with the count 1 and without that unit
- GIVEN an open loop issue whose comment with the hidden line was added by the loop on another machine, so that this state root holds no record of it WHEN two findings of the cause file one after the other THEN that comment is unchanged, one comment is added at the first and that one is edited at the second
- GIVEN a recorded comment that is not among the issue's comments WHEN a finding of the cause files THEN one comment is added, with the count 1

### SAC-B9 The count and the units come from the loop's record

WHEN the loop writes the comment of a cause THE loop SHALL take its count and its units from its record of that comment and this sighting alone, never from the text of a comment on the code host.

- GIVEN the loop's comment with the count 2 and the units `a` and `b`, edited on the host to read `Sightings: 9` and the unit `x` WHEN a sighting of thread `t` at unit `c` files THEN the comment holds the count 3, thread `t` and the units `a`, `b` and `c`, and not the unit `x`
- GIVEN the same comment edited on the host to hold no `Sightings:` line WHEN a sighting files THEN its count is 3

### SAC-B10 A waiting edit never lowers the count a comment shows

WHEN the loop delivers a waiting edit of the comment of a cause and the count that the comment shows on the code host, read for this comparison only, is above the count the edit holds THE loop SHALL drop the entry and send nothing.

- GIVEN an edit with the count 3 waiting and the comment since edited to show the count 5 WHEN the entry is delivered THEN nothing is sent, the comment still shows 5, no comment is added and the entry has left the outbox
- GIVEN an edit with the count 4 waiting and the comment showing 4 WHEN the entry is delivered THEN the edit is delivered and the entry has left the outbox
- GIVEN an edit waiting and a code host that cannot be reached when the comment is read WHEN the entry is delivered THEN the entry stays in the outbox, as SAC-B5 keeps a refused edit

## Acceptance criteria

- SAC-AC1 (SAC-B1, SAC-B4): Against a fake code host, an open loop issue with older comments of the loop and a person's comment, none carrying the hidden line, gets one comment with the line, the count 1, the sighting's thread and its units at the first sighting that files, and no older comment, no person's comment and not the issue's body is edited and the issue is not closed
- SAC-AC2 (SAC-B2, SAC-B3): Against a fake code host, five fixture sightings of one cause on one open issue leave one comment of the loop for it, with the count 5, the thread of the fifth, every unit once and each of the five sections once as the fifth sighting reads it
- SAC-AC3 (SAC-B5): Against a fake code host that refuses edits, a sighting of a cause that has its comment adds no comment and leaves the edit in the outbox, and the next filing against a host that accepts edits the comment and leaves the issue with one comment of the loop for the cause
- SAC-AC4 (SAC-B6): Against a fake code host, five fixture sightings in one UTC day write no `comment_capped` record, and a sighting on an open issue that holds no comment of the loop's own for the cause, a person's comment that carries the line included, on which the loop commented the same day, adds no comment and writes one `comment_capped` record that holds the issue's number
- SAC-AC5 (SAC-B7): Against a fake code host, the comment that a first sighting adds, the one that a waiting entry delivers at a later filing and the one that a second sighting edits are each recorded in the state root with the comment's id, the issue, the cause, and the count and the units written in it, and the sighting after the delivery edits the delivered comment and adds none
- SAC-AC6 (SAC-B8, SAC-B4): Against a fake code host, an open loop issue with a person's comment and a bot's comment that each copy the hidden line of the cause, a `Sightings: 9` line and a unit that is not the loop's, and one with a comment carrying the line that no record names, gets at the first sighting one comment with the count 1 that holds none of that text, none of the other comments is edited, a second sighting edits only the added comment, a recorded comment that is not among the issue's comments is replaced by one added comment with the count 1, and a canary word in the foreign comments is in no comment, outbox entry or record of the loop
- SAC-AC7 (SAC-B9): Against a fake code host whose copy of the loop's comment was edited to read another count and another unit, or to hold no count, the next sighting writes the count and the units of the loop's record with this sighting and nothing of the edited text, a canary word planted in it included
- SAC-AC8 (SAC-B10, SAC-B5): Against a fake code host that refuses one edit and takes a later sighting's edit, the first edit delivered afterwards leaves the count as the later edit made it, adds no comment and leaves the outbox; an edit of the same count as the comment shows is delivered; and an edit whose comment cannot be read stays in the outbox
