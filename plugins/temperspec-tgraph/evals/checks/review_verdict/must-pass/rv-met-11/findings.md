# Review: TASK-29

## Findings

1. `src/jobclock/pause.py:16` not blocking: the default of `killed_limit` is a literal `3`. The settings catalog has that number as well, and so does the job context. Nothing links the three. Today the runner passes the value at each call, so behaviour is correct.
2. `src/jobclock/steps.py:16` not blocking: `run_each_single` executes the killed commands back to back in the main process and allows each the check's full time limit. Between commands it never looks for a stop request, which means a stop takes effect only after the last one. What a stop should do at that point is not in the spec.

## Earlier review

1. `src/jobclock/steps.py:21` blocking: when the joined check of a parallel batch has a command killed, `finish_batch` asks the person and leaves the batch flagged as complete. The retry that follows enters the single-run path with that flag set: the killed command is run on its own, and the joined check is then skipped. The batch moves on with a check that has never passed, while criterion 4 expects single runs followed by the check. A killed joined check does not occur in the tests of the change. Visit: built
2. `src/jobclock/runs.py:16` not blocking: `run_single` stores a row for each completed run, also for exit codes that the settings mark as never reusable. Reading a stored row does not consult that setting. A later check may thus reuse a result that was supposed to be off limits; the setting and the rule "store every run" pull in different directions.
3. `src/jobclock/runs.py:21` not blocking: `restore_command` puts a command back together from the stored argument list. That list went through scrubbing first. A masked secret or a folder placeholder in it means the single run is a different command from the killed one, and if restoring fails outright the command is dropped without a word.
