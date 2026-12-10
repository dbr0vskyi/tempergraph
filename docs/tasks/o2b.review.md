# Review: o2b

## Findings

1. `plugins/tempergraph/engine/tests/test_wait_runner_frees_lock.py:111` not blocking: the test that carries CON-AC10 covers only a run that pauses, finishes or fails for infrastructure; CON-AC10 also names a run that is stopped and one that spends its budget, and no test shows that those two end with a code other than 124
2. `plugins/tempergraph/engine/src/tempergraph/cli/main.py:1177` not blocking: `--skip-stopped` given without `--any` is accepted and does nothing (only the `wait_any` branch reads it); there is no refusal, and the help and WTV-B13 do not say it needs `--any`
3. `plugins/tempergraph/docs/adr/exit-codes-as-caller-contract.adr.md:16` not blocking: the decision record still lists the exit-code table without 124, while CON-B13 now holds 124 for a wait's timeout

## Earlier review

1. `plugins/tempergraph/engine/tests/test_wait_runner_frees_lock.py:577` not blocking: CON-AC10 names five run outcomes that must not exit 124 (finished, paused, stopped, budget spent, infrastructure failure), but the new test covers only paused, finished and infrastructure failure; no stopped or budget-spent fixture run is checked
2. `plugins/tempergraph/engine/src/tempergraph/cli/main.py:283` not blocking: `--skip-stopped` given without `--any` is accepted and silently does nothing (`cmd_wait` passes it only to `wait_any`); neither WTV-B13 nor the help says what happens, and a caller who forgets `--any` gets no refusal
3. `plugins/tempergraph/docs/adr/exit-codes-as-caller-contract.adr.md:16` not blocking: the decision record lists the exit-code table (0 to 5, 127) and still has no 124 (it already lacked 6), so it no longer matches CON-B13
