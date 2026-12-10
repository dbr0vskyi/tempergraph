# Review: o2b

## Findings

1. `plugins/tempergraph/engine/tests/test_wait_runner_frees_lock.py:577` not blocking: CON-AC10 names five run outcomes that must not exit 124 (finished, paused, stopped, budget spent, infrastructure failure), but the new test covers only paused, finished and infrastructure failure; no stopped or budget-spent fixture run is checked
2. `plugins/tempergraph/engine/src/tempergraph/cli/main.py:283` not blocking: `--skip-stopped` given without `--any` is accepted and silently does nothing (`cmd_wait` passes it only to `wait_any`); neither WTV-B13 nor the help says what happens, and a caller who forgets `--any` gets no refusal
3. `plugins/tempergraph/docs/adr/exit-codes-as-caller-contract.adr.md:16` not blocking: the decision record lists the exit-code table (0 to 5, 127) and still has no 124 (it already lacked 6), so it no longer matches CON-B13

## Earlier review

1. `plugins/tempergraph/docs/guides/running-workflows.guide.md:47` blocking: criterion 3 names the running guide among the places that hold an exit table, and this table ("How a run ends") got no 124 row, while the skills (`run`, `operate`, `troubleshoot`) and `site/docs/cli/index.md` did. Row 5 still reads "Retries spent, timeout, loop budget or infrastructure failure" with nothing beside it that sends a timed-out `wait` to 124. The 124 text sits only in a paragraph at line 116, far from the table. Visit: built
2. `plugins/tempergraph/engine/src/tempergraph/cli/main.py:236` not blocking: `--skip-stopped` is accepted without `--any` and has no effect. WTV-B13 and the help text both say it applies to `wait --any`, but nothing refuses or reports the combination, so a caller who passes it to a single-thread `wait` is silently ignored.
3. `plugins/tempergraph/skills/run/SKILL.md:51` not blocking: row 5 still lists "timeout" among the causes of exit 5, directly above the new 124 row. The same wording is in `site/docs/cli/index.md:21`. A reader can take this as a wait's timeout. The row should say "run time limit" or similar.
4. `plugins/tempergraph/engine/tests/test_wait_verb.py:300` not blocking: in the `--skip-stopped` test, `pause_s2` reassigns `before` (the file-hash snapshot) in the middle of the wait. The no-write check for WTV-AC9 / DUR-AC3 then covers only the part of the wait after the runner frees its lock, so a write the wait made before that point would not be caught.
