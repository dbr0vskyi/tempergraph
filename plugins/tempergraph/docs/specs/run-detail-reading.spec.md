# Run detail reading

## Purpose

The run detail document is built on demand, often beside a run that is still writing. This capability owns what building it may change and how much of the thread's run log it reads and works through, so that watching a run neither changes it nor takes work that grows faster than its log.

## Depends on

- `durability-and-resume.spec.md`: the side files a reader may change (DUR-B24)
- `run-detail-document.spec.md`: the detail document (RDD-B7)

## Does not own

- What the detail document holds: `run-detail-document.spec.md`
- How a checkpoint is opened and what of it a reader may change: `durability-and-resume.spec.md`

## Behaviours

### RDD-B6 Read-only

WHEN the detail of a live run is built 100 times THE engine SHALL leave the state root's file hashes and sizes as the run itself wrote them, a reader's side files ([DUR-B24](durability-and-resume.spec.md)) apart, with no wait on the reader in the run's timing records.

- GIVEN a live run WHEN the detail is built 100 times THEN every file of the state root but a reader's side files is as the run wrote it

### RDD-B32 The run log is read at most twice

WHEN the detail of a thread ([RDD-B7](run-detail-document.spec.md)) is built THE engine SHALL read from the thread's run log at most twice as many bytes as the log holds.

- GIVEN a paused thread whose run log holds n bytes WHEN its detail is built THEN at most 2n bytes are read from the log
- GIVEN a thread whose runner was lost WHEN its detail is built THEN at most twice the log's bytes are read

### RDD-B33 Work grows no faster than the run log

WHEN the records of a run log that add no unit, visit, attempt, session or pause are doubled in number THE engine SHALL build the thread's detail with at most twice the interpreter instructions it takes without the doubling.

- GIVEN a thread whose run log holds n such records, and the same thread with 2n of them WHEN the detail of each is built THEN the second build runs at most twice the instructions of the first

## Acceptance criteria

- RDD-AC2 (RDD-B6): Building the detail leaves the state root unchanged, a reader's side files (DUR-B24) apart, by a hash test
- RDD-AC23 (RDD-B32): Building the detail of a fixture thread whose run log was lengthened by 5 000 records, and of one whose runner was lost, reads from the run log at most twice its size, counted at the calls that read the file and not timed
- RDD-AC24 (RDD-B33): Building the detail of a fixture thread runs at most twice as many interpreter instructions when its run log was lengthened by 10 000 records that add no unit, visit, attempt, session or pause as when it was lengthened by 5 000 of them, counted and not timed
