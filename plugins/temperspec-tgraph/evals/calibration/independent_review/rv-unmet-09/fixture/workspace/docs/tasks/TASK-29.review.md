# Review: TASK-29

## Findings

1. `src/jobclock/runs.py:11` blocking: `previous_duration` accepts a completed row only if its `from_base` flag is the same as that of the killed run. A completed run at the base and a kill in the workspace, which is the third example under the spec's "workspace or base" wording, should report the base run's time. Here the lookup comes back empty, and the pause claims there is no completed run on record. That is a wrong statement to the person and a miss of criterion 3, which wants the time of the most recent completed run of that command in the job. The single test for this keeps the completed run and the kill in one place, so the mixed case is never tried.
