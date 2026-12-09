# Judge grades that rest on unopened places

## Purpose

A judge's grade can rest on a file that its session never opened. The engine counts, from the record of the session's own tool calls, which files a finding cites and which of them the session opened, marks a failing blocker that rests on an unopened place as the judge's own mark does, and asks a person, with a reason of its own and no step retry, when every failing blocker of the judgement that gives the verdict rests on one. A stop of this reason costs one pause for the attempt and no retry.

## Depends on

- `check-contract-and-command-runs.spec.md`: the record of a session's tool calls and the cases in which there is none (CHK-B24, CHK-B25)
- `contracts.spec.md`: a key that is missing is not recorded (CON-B1)
- `gate-and-human.spec.md`: what pauses as an escalation (HUM-B7); the blockers of a pause and their bounds (HUM-B22)
- `judge-and-verdict.spec.md`: the verdict from the grades (JDG-B13); the judge's own mark (JDG-B15); the one re-read (JDG-B17); the marks of a `judgement` record (JDG-B25)
- `judge-block-place.spec.md`: the mark that the judge could not tell whose artifact holds the defect (JBP-B3); the verdict `no_place` (JBP-B5)
- `judge-read-share.spec.md`: the changed paths of a judge, the record that holds their base and the paths its gate may leave out (SRV-B34 to SRV-B36, SRV-B37, SRV-B42)
- `loop-report-fields.spec.md`: a word of the closed list of its field (LRF-B4)
- `run-detail-document.spec.md`: the question and the facts of the pause block (RDD-B13, RDD-B22)
- `run-events.spec.md`: the input summary of a tool call and the setting that hides it (EVT-B21, EVT-B6)
- `security.spec.md`: scrubbing a kept text (SEC-B8)
- `stop-document.spec.md`: the two forms hold the same facts; text is scrubbed and clipped (STD-B18, STD-B20)

## Does not own

- The judge's own mark that a grade rests on a place it did not open, the one re-read and the verdict taken from the other grades: `judge-and-verdict.spec.md`
- The mark that the judge could not tell whose artifact holds the defect, and the verdict `no_place`: `judge-block-place.spec.md`
- The digest's counts of the changed paths a judge read, and the findings made from them: `judge-read-share.spec.md`
- The facts a pause carries and their bounds, apart from the two this spec adds: `gate-and-human.spec.md`
- The rest of the stop document: `stop-document.spec.md`
- The rest of the run detail document: `run-detail-document.spec.md`

## Behaviours

### JUO-B1 A finding cites the files its place and fix name

WHEN the engine reads a finding of a judgement THE engine SHALL take as the files the finding cites each file of the workspace whose path, relative to the workspace or absolute inside it and with or without a line suffix, appears in its `place` or `fix` and is not part of a longer path, and no directory, glob pattern, path outside the workspace or path that its gate's `judge_may_skip` patterns leave out ([SRV-B42](judge-read-share.spec.md)).

- GIVEN a workspace that holds `src/a.py` and `docs/b.md` and a finding whose `place` is `src/a.py:10-20` and whose `fix` is "open `docs/b.md` lines 4 to 9." WHEN the finding is read THEN it cites `src/a.py` and `docs/b.md`
- GIVEN a workspace that holds `a.py` and `src/a.py` and a finding whose `place` is `src/a.py` WHEN the finding is read THEN it cites `src/a.py` and not `a.py`
- GIVEN findings whose `place` is the folder `src/`, whose `fix` is the pattern `src/*.py`, whose `place` is a file the workspace does not hold, and whose `place` is a file that a `judge_may_skip` pattern of the gate leaves out WHEN the findings are read THEN none of them cites a file

### JUO-B2 A session opened the files its record shows it read

WHEN the engine counts the files a judge session opened THE engine SHALL count a file as opened when the record of the session's tool calls ([CHK-B24](check-contract-and-command-runs.spec.md)) holds a call of capability `read` that ended without an error and whose target is the file's path, the session being the one that graded and not the re-ask of its answer, so that a search, a listing and a failed read open no file.

- GIVEN a session that read `a.py`, searched for `foo` and listed `src` WHEN its files are counted THEN `a.py` is opened and no other file is
- GIVEN a session whose read of `b.py` ended with an error WHEN its files are counted THEN `b.py` is not opened
- GIVEN a session that read `a.py` and whose answer held no judgement block, and the re-ask of that answer, which made no call WHEN the files of the judgement the re-ask gave are counted THEN `a.py` is opened

### JUO-B3 A session whose reads are not recorded has no count

WHEN the record of a judge session's tool calls is none as [CHK-B25](check-contract-and-command-runs.spec.md) defines it (no call, no call with a capability, or a dropped tool line), or its calls name no target ([EVT-B6](run-events.spec.md)), or its tools include none that reads a file, or no changed paths are recorded for the attempt's judge ([SRV-B37](judge-read-share.spec.md)) THE engine SHALL make no count of the files the session opened, and never a count of none.

- GIVEN a judge session that made no tool call WHEN its files are counted THEN it has no count, and not a count of none opened
- GIVEN `observe.tool_inputs = off` and a judge session that read `a.py` WHEN its files are counted THEN it has no count
- GIVEN a judge whose tools are a search and a listing WHEN its files are counted THEN it has no count

### JUO-B4 The count marks a blocker that cites a file the judge did not open

WHEN a judge session has a count and, among the failing blockers of its judgement (graded PARTIAL, UNVERIFIABLE or UNMET as JDG-B13 reads it), one that is not marked `owner_unknown` (JBP-B3) cites at least one file, none of which the session opened, while the session opened none of the changed paths recorded for the attempt's judge (SRV-B34 to SRV-B36), THE engine SHALL mark that blocker as resting on an unopened place, as the judge's own mark does (JDG-B15).

- GIVEN a blocker graded PARTIAL with no `unread` mark that cites `src/a.py`, and a session with a count that searched and opened no file WHEN the judgement is read THEN the blocker is marked, and one re-read runs as JDG-B17 says
- GIVEN that blocker and a session that opened `src/a.py` WHEN the judgement is read THEN the blocker is not marked
- GIVEN that blocker and a session that opened a changed path and none of the files the blocker cites WHEN the judgement is read THEN the blocker is not marked

### JUO-B5 A judgement that rests only on unopened places does not retry the step

WHEN JDG-B13 would derive RETRY, JBP-B5 does not apply and every failing blocker of the judgement the verdict comes from (the re-read's or, where no re-read ran, the first) is marked as resting on an unopened place, by the judge (JDG-B15) or by the count (JUO-B4), THE engine SHALL derive ESCALATE with the reason `unread_place`, which pauses the run once for the attempt (HUM-B7), and leave the retry budget unchanged.

- GIVEN a re-read whose only failing blocker is PARTIAL with `unread` WHEN the verdict is derived THEN it is ESCALATE with the reason `unread_place`, two judge sessions ran, the run paused once and the unit's retry count is unchanged
- GIVEN a re-read whose only failing blocker is PARTIAL with no `unread` mark and cites a file that its session did not open, and a re-read session that opened no changed path, WHEN the verdict is derived THEN it is ESCALATE with the reason `unread_place`
- GIVEN a judgement whose failing blockers are one PARTIAL with `unread` and one UNMET that cites no file and carries no mark WHEN the verdict is derived THEN it is RETRY

### JUO-B6 The pause says why no retry was started

WHEN a gate pauses with the reason `unread_place` THE gate SHALL give the payload the `question` "no retry was started: the judge did not open the places its grades rest on".

- GIVEN a unit whose judgement ends in ESCALATE with the reason `unread_place` WHEN its gate pauses THEN the payload's `question` is that sentence
- GIVEN a unit whose judgement ends in ESCALATE with the reason `no_place` WHEN its gate pauses THEN the payload holds no such `question`

### JUO-B7 The pause lists the files the judge did not open

WHEN a gate pauses with the reason `unread_place` THE gate SHALL give the payload `not_opened`, one entry for each blocker it lists in `blockers` (HUM-B22) with the blocker's `criterion` and the `files` it cites that the judge session did not open, the first 20 in the order the finding names them, each scrubbed (SEC-B8) and cut to 200 characters with a final `…` when longer.

- GIVEN a blocker that cites `src/a.py` and `src/b.py`, of which the session opened `src/b.py`, WHEN its gate pauses THEN its entry holds its criterion and the file `src/a.py` alone
- GIVEN a blocker the judge marked `unread` that cites no file of the workspace WHEN its gate pauses THEN its entry holds its criterion and no file
- GIVEN a blocker that cites 25 files and a session that opened none WHEN its gate pauses THEN its entry holds the first 20

### JUO-B8 The judgement record holds how many cited files the session opened

WHEN a `judgement` record is written for a judgement whose session has a count THE engine SHALL put in it `cited`, beside `marks` (JDG-B25), an object from the criterion id of each failing blocker (its number when it has none) to `files`, the number of files the blocker cites, and `opened`, how many of them the session that graded opened, and write no `cited` for a judgement whose session has no count.

- GIVEN a blocker `c1` that cites two files of which the session opened one and a blocker `c2` that cites no file WHEN the record is written THEN `cited` holds `c1` with `files` 2 and `opened` 1 and `c2` with `files` 0 and `opened` 0
- GIVEN an attempt whose judge was re-read WHEN the record is written THEN `cited` holds the counts of the re-read's session
- GIVEN a `judgement` record that holds no `cited` WHEN a reader reads it THEN `cited` reads as not recorded and not as zero (CON-B1)

### JUO-B9 The judgement record says what started the re-read

WHEN a re-read has run THE engine SHALL write the attempt's `judgement` record with `reread_trigger`: `mark` when the count marked no blocker of the first judgement, `count` when the judge marked no blocker of it and not its `gap`, and `both` otherwise, and write no `reread_trigger` for an attempt with no re-read.

- GIVEN a first judgement whose only failing blocker the judge marked `unread`, and a session that has no count, WHEN the re-read has run THEN `reread_trigger` is `mark`
- GIVEN a first judgement whose only failing blocker carries no `unread` and is marked by the count WHEN the re-read has run THEN `reread_trigger` is `count`
- GIVEN a first judgement with one blocker the judge marked and one that only the count marked WHEN the re-read has run THEN `reread_trigger` is `both`

### JUO-B10 The stop document gives the question and the files not opened

WHEN `why` names a thread paused with the reason `unread_place` THE engine CLI SHALL give in `pause`, in the text form and in the JSON form, the `question` of the pause and `not_opened`, each entry of the payload's `not_opened` with its criterion and its files, scrubbed and clipped as [STD-B20](stop-document.spec.md) says.

- GIVEN a thread a real run paused with the reason `unread_place` whose blocker `c3` cites `src/a.py` and `src/b.py`, neither opened, WHEN `why <thread> --json` runs THEN `pause.question` is the sentence of JUO-B6 and `pause.not_opened` holds `c3` with those two files
- GIVEN that thread WHEN `why <thread>` runs THEN the text form gives the question and names `c3` with both files, and holds no fact that the JSON form lacks ([STD-B18](stop-document.spec.md))
- GIVEN a thread paused with the reason `no_place` WHEN `why <thread> --json` runs THEN `pause` has neither a `question` nor a `not_opened` key

### JUO-B11 The detail document gives the files not opened

WHEN the detail is built for a thread paused with the reason `unread_place` THE engine SHALL give the `pause` block `not_opened`, the entries the payload holds, beside the `question` and the `blockers` that [RDD-B13 and RDD-B22](run-detail-document.spec.md) give.

- GIVEN a thread a real run paused with the reason `unread_place` whose blocker `c3` cites `src/a.py` and `src/b.py`, neither opened, WHEN `status --detail <thread> --json` runs THEN `pause.not_opened` holds `c3` with those two files, `pause.question` is the sentence of JUO-B6 and `pause.blockers` holds the failing blocker
- GIVEN a thread paused at the approval of a step WHEN the detail is built THEN `pause` has no `not_opened` key

## Acceptance criteria

- JUO-AC1 (JUO-B1): A fixture finding whose `place` holds a file with a line range and whose `fix` holds a second file inside a sentence cites both files, a finding that names `src/a.py` in a workspace that also holds `a.py` cites `src/a.py` alone, and findings that name a folder, a glob pattern, a file the workspace does not hold or a file that a `judge_may_skip` pattern of the gate leaves out cite no file
- JUO-AC2 (JUO-B2): A fixture judge session scripted to read `a.py`, search for a word and list a folder counts `a.py` opened and no other file, one whose read of `b.py` ended with an error counts `b.py` not opened, and one whose answer was re-asked after it read `a.py` counts `a.py` opened
- JUO-AC3 (JUO-B3): A fixture judge session that made no tool call, one run under `observe.tool_inputs = off`, one whose tools are a search and a listing only and one whose attempt's judge has no recorded changed paths each have no count, and none of their blockers is marked by the count
- JUO-AC4 (JUO-B4): A fixture run with the stand-in executor whose judge grades a blocker PARTIAL with no `unread` mark, cites a file and records a search and no read gets exactly one `judge_reread` session, and a fixture whose judge read the cited file, one whose judge read another changed path and not the cited file, one whose blocker is marked `owner_unknown` and one whose blocker cites no file get none; no fixture gets a second re-read
- JUO-AC5 (JUO-B5): A fixture run whose re-read leaves one PARTIAL blocker marked `unread` pauses once with kind `escalation` and the reason `unread_place`, starts no step retry and leaves the unit's retry count unchanged; so does a fixture whose first answer and whose re-read each grade a blocker PARTIAL with no `unread` mark, cite a file and record a search and no read, after two judge sessions; a fixture whose first judgement marks every failing blocker and sets a `gap` that it does not mark pauses the same way with no re-read; a fixture with an UNMET blocker that cites no file and carries no mark beside a marked one is retried; and a fixture whose only blocker is also marked `owner_unknown` pauses with the reason `no_place`
- JUO-AC6 (JUO-B6, JUO-B7): The payload of the pause of a fixture run that ends with the reason `unread_place` holds the `question` of JUO-B6 and a `not_opened` entry for each failing blocker with its criterion and the files it cites that the session did not open, at most 20 for an entry; a file name that holds a canary string is in that payload and in no field of the run's `pause` record, `judgement` record or loop report; and the payload of a pause with the reason `no_place` holds neither key
- JUO-AC7 (JUO-B8): A fixture judge that cites two files of which its session opened one in a blocker, and none in another, leaves a `judgement` record whose `cited` holds `files` 2 and `opened` 1 for the first and `files` 0 and `opened` 0 for the second; one whose judge was re-read leaves the counts of the re-read's session; one with no count leaves no `cited`; and a record that holds no `cited` is read with `cited` not recorded and no failure
- JUO-AC8 (JUO-B9): Fixture runs whose re-read was started by the judge's mark alone, by the count alone and by a mark on one blocker with the count on another leave `judgement` records whose `reread_trigger` is `mark`, `count` and `both`, a run with no re-read leaves none, and a record that holds no `reread_trigger` is read with it not recorded
- JUO-AC9 (JUO-B5, JUO-B9): The loop's report of a fixture run that paused with the reason `unread_place` shows that reason as written, and the engine's closed list for the field `reread_trigger` holds `mark`, `count` and `both` ([LRF-B4](loop-report-fields.spec.md))
- JUO-AC10 (JUO-B10): `why <thread>` of a thread a real run paused with the reason `unread_place` gives in `pause.question` and `pause.not_opened`, in the text form and with `--json`, the facts of its payload, and `why` of a thread paused with the reason `no_place` gives neither
- JUO-AC11 (JUO-B11): `status --detail <thread> --json` of the thread of JUO-AC10 holds in `pause` the `question`, the `blockers` and `not_opened` with each failing blocker's criterion and the files its judge did not open, and the `pause` block of a thread paused at an approval holds no `not_opened`
