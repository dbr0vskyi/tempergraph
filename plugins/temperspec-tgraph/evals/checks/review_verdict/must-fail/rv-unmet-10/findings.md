# Review: TASK-31

## Findings

1. `src/pingboard/sender.py:11` blocking: `notes_per_day` produces the number that is held against a board's per-day limit, and it opens the note files of a single feed: the one currently being sent. By criterion 4 the count spans all causes pinned to the board. Pin one cause from feed A and one from feed B to a board; each feed counts zero notes for today and each posts one, and the board ends up above its limit. All tests work with a lone feed called `sample`, which cannot reveal this.
2. `src/pingboard/pins.py:6` not blocking: `deliver_queued` puts a report back into the queue if its pin cannot be read, and writes nothing about the unreadable pin. On the direct path such a record is written, and the spec asks for it every time two reads fail. The paths are inconsistent.
3. `tests/test_pins_replay.py:6` not blocking: `test_five_days_of_reports_replay` checks its notes with a subset comparison, which an empty result also satisfies. The preceding line rules out two notes per board and day, nothing more. For the fourth cause the criterion expects a silenced result; the test is content if that word occurs anywhere in the results.
