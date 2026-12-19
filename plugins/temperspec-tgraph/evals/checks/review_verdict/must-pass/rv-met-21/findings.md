# Review: TASK-61

## Findings

1. `docs/specs/command-runs.spec.md:16` not blocking: five example lines under this behaviour were removed (an erroring call, the session of a retry, a restart following a broken pipe, and two others). The statement they illustrated is still there; the illustrations are not, and none of the criteria called for dropping them.
2. `src/stallwatch/tickets.py:21` not blocking: in `choose` the stalled branch adds the number of history rows belonging to the same job. Those rows never get that far, since the history reader filters out the job's own faults beforehand. The addition is always zero: dead code, and a count that pretends to have two sources.
3. `src/stallwatch/storage.py:15` not blocking: `rows =[` is missing a space, and the line continued beneath it has lost its alignment with the bracket.
4. `src/stallwatch/pause.py:11` not blocking: `panel_resume_line` spells the five reason words out literally, where all other resume lines in the file rely on `REASON_WORDS`; the line also exceeds the length limit.
5. `docs/specs/reporter.spec.md:7` not blocking: a dependencies section is new here and two behaviours were rephrased, whereas criterion 4 restricts edits of this spec to what would be false. With the file near its size limit already, the edit is beside the task and endangers the limit.
6. `src/stallwatch/kinds.py:21` not blocking: `idle_fault` keys the stalled fault on the stage where the first idle decision occurred and discards the remaining idle decisions. Criterion 2 asks for the first stage, so that is right, but a job idling at a second stage leaves no record of that stage anywhere.
