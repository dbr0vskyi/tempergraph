# Wait verb

## Purpose

What the `wait` verb takes and what it prints when it ends. A wait names threads, gives up after a timeout and ends with one document, in JSON or with `--text` as text, that says why it ended, holds the stop document of each named thread that is not running, names the threads that still run and says of each stop whether it came before the wait began. A thread is not running when it is paused, finished, stopped or unfinished; a thread whose run lock is held is running.

## Depends on

- `durability-and-resume.spec.md`: when a wait ends, with which exit code and row (DUR-B5, DUR-B16); the state of a thread whose run lock is held (DUR-B9); a wait writes nothing (DUR-B4)
- `stop-document.spec.md`: the stop document of a thread that is not running, and none for one that runs (STD-B1, STD-B2)
- `engine-cli.spec.md`: a name that selects no thread (CLI-B29)

## Does not own

- When a wait ends on the state of a thread, with which exit code and row, and that it writes nothing: `durability-and-resume.spec.md`
- What a stop document holds and its two forms: `stop-document.spec.md`
- The size bound of the text form of a stop document: `stop-document-bound.spec.md`
- The help text of `wait`: `cli-help.spec.md`

## Behaviours

### WTV-B1 The JSON document of a wait

WHEN `wait` ends and `--text` is not given THE engine CLI SHALL print one JSON document that holds `schema_version` 1, the `state`, `exit_code` and `row` that [DUR-B5, DUR-B16](durability-and-resume.spec.md) give, `reason`, `threads` and `stops`, and with `--any` also `thread_id`, `reason` being `state` when a named thread is not running, `verdict` when a wait of one thread saw a new gate verdict and `timeout` when the timeout passed.

- GIVEN `wait` of one thread that pauses WHEN it ends THEN the document holds `reason` `state`, `state` `paused` and `exit_code` 3
- GIVEN `wait --timeout 5` of one thread that stays running WHEN 5 s pass THEN the document holds `reason` `timeout`, `state` `running` and `exit_code` 124
- GIVEN `wait` of one running thread that records a new gate verdict WHEN it ends THEN the document holds `reason` `verdict` and `exit_code` 0

### WTV-B2 The stop document of every named thread that is not running

WHEN a wait ends THE engine CLI SHALL give in `stops` the stop document of each named thread that is not running when it ends, as `why --json` prints it ([STD-B1](stop-document.spec.md)), in the order the threads were named, and none for a thread that is running ([STD-B2](stop-document.spec.md)).

- GIVEN `wait --any` naming a running, a paused and a finished thread in that order WHEN it ends THEN `stops` holds the document of the paused thread and then that of the finished thread, each equal to what `why --json` prints for it
- GIVEN `wait --timeout 5` of one thread that stays running WHEN 5 s pass THEN `stops` is empty

### WTV-B3 The threads that still run are named

WHEN a wait ends THE engine CLI SHALL give in `threads` each named thread once, in the order named, with its `thread_id` and its `state` when the wait ended, so that the threads that still run are the entries whose `state` is `running`.

- GIVEN `wait --any` naming a running and a paused thread WHEN it ends THEN `threads` lists both in the order named, the running one with state `running` and the paused one with state `paused`
- GIVEN `wait --any --timeout 5` over two threads that stay running WHEN 5 s pass THEN `threads` lists both with state `running`
- GIVEN a thread named twice WHEN `wait --any` ends THEN `threads` lists it once

### WTV-B4 Each stop says whether it came before the wait

WHEN a wait ends THE engine CLI SHALL give `stopped_before_wait` in the `threads` entry of each named thread that is not running, true when the thread was not running at the wait's first poll and false when it was running then, and give none in the entry of a thread that is running.

- GIVEN a thread that paused before `wait` began WHEN `wait` ends THEN its entry holds `stopped_before_wait` true
- GIVEN a thread that was running when `wait` began and paused while it waited WHEN `wait` ends THEN its entry holds `stopped_before_wait` false
- GIVEN two named threads that finished before `wait --any` began WHEN it runs THEN it ends at its first poll with the exit code of the first named, `stops` holds both documents and both entries hold `stopped_before_wait` true

### WTV-B5 A pause that a resume is answering ends no wait

WHEN `wait` names a paused thread whose run lock is held, as while a `resume` answers its pause, THE engine CLI SHALL keep waiting and not end on the pause that its checkpoint still holds ([DUR-B9](durability-and-resume.spec.md)).

- GIVEN a paused thread whose run lock a `resume` holds WHEN `wait --timeout 5` runs THEN it exits 124 after 5 s with state `running` and `stops` empty
- GIVEN that thread WHEN the resumed run pauses at a later gate and releases its lock THEN the wait exits 3 with the document of the later pause and `stopped_before_wait` false

### WTV-B6 The first line of the text form

WHEN `wait --text` ends THE engine CLI SHALL begin its output with one line that starts with the `reason` word and a colon and, for `timeout`, holds the timeout in seconds.

- GIVEN `wait --text --timeout 5` of one thread that stays running WHEN 5 s pass THEN the first line starts with `timeout:` and holds 5
- GIVEN `wait --text` of one thread that pauses WHEN it ends THEN the first line starts with `state:`
- GIVEN `wait --text` of one running thread that records a new gate verdict WHEN it ends THEN the first line starts with `verdict:`

### WTV-B7 The text form names the threads that still run

WHEN `wait --text` ends and a named thread still runs THE engine CLI SHALL print as its second line `running:` followed by the ids of the named threads that still run, in the order named.

- GIVEN `wait --text --any --timeout 5` over two threads that stay running WHEN 5 s pass THEN the second line is `running:` followed by both ids in the order named
- GIVEN `wait --text` of one thread that finished WHEN it ends THEN no line starts with `running:`

### WTV-B8 The text form holds the stop documents

WHEN `wait --text` ends THE engine CLI SHALL print, for each named thread that is not running, in the order named, the line `stopped_before_wait: true` or `stopped_before_wait: false` and then the text form of its stop document as `why` prints it ([STD-B1](stop-document.spec.md)).

- GIVEN `wait --text --any` naming a running, a paused and a finished thread in that order WHEN it ends THEN the output holds the text of the paused thread's document and then that of the finished thread's, each equal to what `why` prints for it and each after its `stopped_before_wait` line
- GIVEN `wait --text --timeout 5` of one thread that stays running WHEN 5 s pass THEN the output holds no stop document

### WTV-B9 The default timeout

WHEN `wait` is given no `--timeout` THE engine CLI SHALL give up waiting after 3,600 seconds, as [DUR-B5, DUR-B16](durability-and-resume.spec.md) give for the timeout.

- GIVEN a thread that stays running WHEN `wait` runs with no `--timeout` and 3,599 seconds pass THEN it is still waiting
- GIVEN that thread WHEN 3,600 seconds have passed THEN it exits 124 with `reason` `timeout`

### WTV-B10 A negative timeout is refused

WHEN `wait` is given a `--timeout` below 0 THE engine CLI SHALL exit 2 before it reads any thread, saying that the timeout must not be negative.

- GIVEN a paused thread WHEN `wait <thread> --timeout -5` runs THEN it exits 2, prints no document and its message says the timeout must not be negative
- GIVEN that thread WHEN `wait <thread> --timeout 5` runs THEN it exits 3

### WTV-B12 A timeout of 0 waits with no time limit

WHEN `wait` is given a `--timeout` of 0 THE engine CLI SHALL keep waiting until a named thread ends the wait as [DUR-B5, DUR-B16](durability-and-resume.spec.md) give, however long that takes.

- GIVEN a thread that stays running WHEN `wait <thread> --timeout 0` has waited longer than the default of 3,600 seconds THEN it is still waiting
- GIVEN that wait WHEN the thread pauses THEN it exits 3 with `reason` `state`
- GIVEN a paused thread WHEN `wait <thread> --timeout 0` runs THEN it exits 3 at its first poll

### WTV-B11 A name that selects no thread, or several

WHEN a name given to `wait` selects no thread, or more than one, THE engine CLI SHALL refuse the whole call with exit 2, reading no named thread, waiting on none and printing no document, a `<workflow>/<task id>` of a thread that does not exist selecting none ([CLI-B29](engine-cli.spec.md)).

- GIVEN no thread `w/nope` WHEN `wait w/nope --timeout 5` runs THEN it exits 2 at once and prints no document
- GIVEN a paused thread `w/t-1` and no thread `w/nope` WHEN `wait --any w/t-1 w/nope` runs THEN it exits 2 and prints no document
- GIVEN a workflow `w` with two threads WHEN `wait w` runs THEN it exits 2

### WTV-B13 `--skip-stopped` leaves out the threads that stopped before the wait began

WHEN `wait --any` is given `--skip-stopped` THE engine CLI SHALL watch only the named threads that were running at the wait's first poll, or every named thread when none was.

- GIVEN a finished thread and a running thread, named in that order WHEN `wait --any --skip-stopped` runs and the running thread pauses THEN it exits 3 with that thread's row and `thread_id`, `stops` holds both documents and the finished thread's `threads` entry holds `stopped_before_wait` true
- GIVEN the same two threads, the second staying running WHEN `wait --any --skip-stopped --timeout 5` runs THEN it exits 124 after 5 s with `reason` `timeout`
- GIVEN two finished threads WHEN `wait --any --skip-stopped` runs THEN it ends at its first poll with the exit code of the first named and both `threads` entries hold `stopped_before_wait` true

## Acceptance criteria

- WTV-AC1 (WTV-B1, WTV-B2, WTV-B3, WTV-B4): `wait --any` over a fixture running thread, a fixture paused thread and a fixture finished thread, named in that order, the last two stopped before the wait began, ends at its first poll with the exit code and `thread_id` of the paused thread, `reason` `state`, `stops` holding the two documents in the order named, each equal to the `why --json` document of its thread, and `threads` listing the three in the order named with `stopped_before_wait` true in the two entries that are not running and none in the running one; with the hash and size of every file of the state root and the home folder taken before and after, none changed ([DUR-B4](durability-and-resume.spec.md))
- WTV-AC2 (WTV-B3, WTV-B4): `wait --any` over two fixture running threads of which the first pauses after the wait began exits with the first thread's exit code, `stops` holds its document alone, its `threads` entry holds `stopped_before_wait` false and the other entry holds state `running` and no `stopped_before_wait`
- WTV-AC3 (WTV-B1, WTV-B2, WTV-B3): `wait --timeout 5` over a fixture running thread and `wait --any --timeout 5` over two of them exit 124 after 5 s with `reason` `timeout`, `state` `running`, `stops` empty and each named thread in `threads` with state `running`, and `wait` of a fixture running thread whose gate verdict changes ends with `reason` `verdict`, exit 0 and `stops` empty
- WTV-AC4 (WTV-B5): `wait --timeout 5` over a fixture paused thread whose run lock a `resume` holds exits 124 with state `running` and `stops` empty, and a `wait` begun while that lock is held exits 3 once the resumed run has paused at a later gate and released the lock, with the document of the later pause and `stopped_before_wait` false
- WTV-AC5 (WTV-B6, WTV-B7, WTV-B8): `wait --text --any` over the fixture threads of WTV-AC1 begins with a line that starts `state:`, continues with `running:` and the id of the running thread, and then holds, for the paused and the finished thread in the order named, a `stopped_before_wait: true` line and the text `why` prints for it; `wait --text --any --timeout 5` over two fixture running threads begins with a line that starts `timeout:` and holds 5, continues with `running:` and both ids and holds no stop document
- WTV-AC6 (WTV-B9, WTV-B10): `wait` with no `--timeout` over a fixture running thread is still waiting after 3,599 seconds and exits 124 with `reason` `timeout` at 3,600, and `--timeout -5` exits 2 before any thread is read, with a message that says the timeout must not be negative
- WTV-AC7 (WTV-B11): `wait` of a thread that does not exist, `wait --any` of a fixture paused thread and one that does not exist, and `wait` of a workflow that holds two fixture threads each exit 2 at once and print no document
- WTV-AC8 (WTV-B12): `wait --timeout 0` over a fixture thread that stays running is still waiting after 3,601 seconds on a fake clock and exits 3 with `reason` `state` once the thread pauses, and over a fixture paused thread exits 3 at its first poll
- WTV-AC9 (WTV-B13): `wait --any --skip-stopped` over a fixture finished thread and a fixture running thread that pauses after the wait began ends on that pause with the exit code and `thread_id` of the second thread, `stops` holding both documents and the finished thread's `threads` entry holding `stopped_before_wait` true; over the same finished thread and a fixture running thread that stays running it exits 124 after 5 s with `reason` `timeout`; over two fixture finished threads it ends at its first poll with the exit code of the first named; each of the three leaves the hash and size of every file of the state root unchanged ([DUR-B4](durability-and-resume.spec.md))
