A job that is resumed again and again without progress is reported once per resume. Report it once per job.

Acceptance criteria:
1. Three resumes of a job without a new commit produce a single `stalled` fault
2. The fault carries the stage of the first idle resume
3. Every resume's pause text shows the five reason words
4. The reporter's spec is edited only where it would otherwise be false
