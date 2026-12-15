# The loop's seen-again comment

## Purpose

A later sighting of a cause that an open loop issue holds is shown by one comment of the loop on that issue, marked by a hidden line and edited in place at each sighting to hold the number of sightings, the thread of the latest one and the units seen, with the run's environment, run and steps once. A maintainer who opens the issue reads one current comment in place of a pile of long repeats, and the issue's comment count does not grow with the recurrences of its cause. Maintainers who triage the loop's issues depend on it.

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

### SAC-B1 A sighting of a cause whose open issue holds no such comment adds one

WHEN a finding that has passed the hold ([HLF-B1](loop-held-findings.spec.md)) would add a "seen again" comment to an open loop issue ([ISS-B7](loop-issues.spec.md)) that holds no comment carrying the hidden line `<!-- tempergraph:seen_again=<cause key> -->` of its cause THE loop SHALL add one comment that carries that line, the number 1 as its count of sightings, the thread of the sighting and the units of its findings.

- GIVEN an open loop issue of a cause and no comment that carries the line WHEN a finding of the cause files THEN the issue gets one comment with the line, the count 1, the sighting's thread and its units
- GIVEN an open loop issue with three older comments of the loop that carry no such line WHEN a finding of its cause files THEN one comment is added, with the count 1

### SAC-B2 A later sighting edits that comment

WHEN a finding that has passed the hold would add a "seen again" comment to an open loop issue that holds the comment of SAC-B1 for its cause THE loop SHALL edit that comment in place to hold its count plus one, the thread of this sighting and each unit seen at any sighting once, and add no comment.

- GIVEN a comment of SAC-B1 with the count 2 and the units `a` and `b` WHEN a sighting of thread `t` at unit `c` files THEN the issue still holds that one comment, with the count 3, thread `t` and the units `a`, `b` and `c`
- GIVEN five sightings of one cause on one open issue WHEN the fifth files THEN the issue holds one comment of the loop for the cause, with the count 5
- GIVEN a sighting at a unit that the comment lists WHEN it files THEN the count rises by one and the unit is listed once

### SAC-B3 The comment holds the run's context once

WHEN the loop adds or edits the comment of a cause THE loop SHALL write in it the sections `## Environment`, `## Run`, `## Steps to reproduce`, `## Run log` and `## Evidence` of a "seen again" comment ([ISS-B8, ISS-B11, ISS-B12](loop-issues.spec.md)) once, as the latest sighting reads them.

- GIVEN a comment edited at five sightings WHEN it is read THEN each of the five sections is in it once and `## Run` shows the thread of the fifth
- GIVEN a sighting whose run log differs from the last one's WHEN it edits the comment THEN `## Run log` shows the new run's lines and none of the earlier run's

### SAC-B4 Only the comment with the cause's hidden line is changed

WHEN the loop writes the comment of a cause THE loop SHALL change no comment except the one that carries the hidden line of that cause, and neither close nor edit the issue.

- GIVEN an open loop issue with three older comments of the loop, a person's comment and a body WHEN a finding of its cause files THEN one comment is added and the older comments, the person's comment and the body are unchanged and the issue stays open
- GIVEN that issue WHEN the next sighting files THEN only the added comment changes

### SAC-B5 A failed edit adds no comment

WHEN the code host refuses the edit of the comment of a cause or cannot be reached THE loop SHALL add no comment and keep the edit waiting as it keeps a refused write ([SIL-B19](self-improvement.spec.md)).

- GIVEN a code host that refuses the edit WHEN a sighting files THEN the issue still holds one comment of the loop for the cause and the edit waits in the outbox
- GIVEN that edit waiting and a host that accepts it WHEN the next filing delivers it THEN the comment is edited, none is added and the entry has left the outbox

### SAC-B6 An edit does not count toward the day's bound of comments

WHEN the loop edits the comment of a cause THE loop SHALL not count the edit toward the bound of "seen again" comments a day ([ISS-B13](loop-issues.spec.md)), which applies to a comment that the loop adds.

- GIVEN an open loop issue whose comment of SAC-B1 was added today WHEN four more sightings file in the same UTC day THEN each edits the comment, no `comment_capped` record is written and the count is 5
- GIVEN an open loop issue that holds no comment carrying the line, on which the loop commented today WHEN a finding of its cause files THEN no comment is added and one `comment_capped` record holds the issue's number

## Acceptance criteria

- SAC-AC1 (SAC-B1, SAC-B4): Against a fake code host, an open loop issue with older comments of the loop and a person's comment, none carrying the hidden line, gets one comment with the line, the count 1, the sighting's thread and its units at the first sighting that files, and no older comment, no person's comment and not the issue's body is edited and the issue is not closed
- SAC-AC2 (SAC-B2, SAC-B3): Against a fake code host, five fixture sightings of one cause on one open issue leave one comment of the loop for it, with the count 5, the thread of the fifth, every unit once and each of the five sections once as the fifth sighting reads it
- SAC-AC3 (SAC-B5): Against a fake code host that refuses edits, a sighting of a cause that has its comment adds no comment and leaves the edit in the outbox, and the next filing against a host that accepts edits the comment and leaves the issue with one comment of the loop for the cause
- SAC-AC4 (SAC-B6): Against a fake code host, five fixture sightings in one UTC day write no `comment_capped` record, and a sighting on an open issue with no comment carrying the line, on which the loop commented the same day, adds no comment and writes one `comment_capped` record that holds the issue's number
