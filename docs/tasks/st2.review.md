# Review: st2

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:800` blocking: missing result (criterion 9). An `infra_failed` row now makes a regression suite `incomplete`, and `test_step_case_expected_end.py` asserts it, but no spec behaviour or criterion states it. EVS-B31 only says the row is counted in no rate or figure, and EVS-B16 names only `needs_person` as leaving a suite `incomplete`.
2. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:319` blocking: wrong result. A script unit's binding holds the declared `spec.version`, the `run` argv and the `call` reference, not the content digest (`full_version`). Editing the script file or the callable's body without raising the version leaves the binding unchanged, so `evals report` reads the old `passed` rows as current instead of `stale`. No spec line states what a script unit's binding holds (criterion 9).
3. `plugins/tempergraph/engine/src/tempergraph/run/nodes.py:845` blocking: wrong result. A contest unit is accepted for a step case, and each of its slots runs through this line under the same unit name, so `observer.returned` holds whatever the last slot to finish returned (nondeterministic with `concurrency` above 1). `_contest_judge` never sets it to the winner's values, so a `value` assertion (STC-B13) can grade a candidate that was not picked.
4. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:524` not blocking: an `escalation_offer` pause was graded before (its `pause_kind` is `budget`) and is now `paused` for a case with no `expect_end`. An existing judged case can therefore leave the rates, and its regression suite can go from `failed` (exit 1) to `incomplete` (exit 0). STC-B12 supports the new reading, but criterion 7 asks that grading behave as before, and the change note does not name this case.
5. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:517` not blocking: `_NO_END` omits `unparsed`, so in a case with `expect_end` `back:a` a judge reply that cannot be read, on an upstream claim or a verdict, is graded `failed` by code, although the judge failed and not the step. This follows the list in STC-B12.
6. `plugins/tempergraph/docs/specs/eval-step-cases.spec.md:130` not blocking: for a unit whose gate has `approval`, a case with no `expect_end` whose verdict is PROCEED stops at the approval pause and is recorded `paused` (STC-B12, EVS-B31), while EVS-B32 and EVS-B30 say PROCEED with holding assertions passes. Such a unit's case can never be `passed` without expecting an end, and the two readings are not reconciled.
7. `plugins/tempergraph/engine/src/tempergraph/run/nodes.py:2292` not blocking: `_declared_files` does not use `_stood_for`, so the stand-in units declare no files. An earlier unit's artifact that the step edits stays in the judge's changed paths in a trial and is left out in a run, against "read as in a run" (STC-B1).
8. `plugins/tempergraph/docs/specs/eval-step-cases.spec.md:186` not blocking: the criteria EVS-AC15 to EVS-AC17 are retired and restated as STC-AC14 to STC-AC16, although the repository's document rules say an id is never renumbered and a moved one keeps its id.

## Examined


1. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:165` `case_artifacts` refuses an unknown or later unit, a key that is no file, a path outside the workspace and the wrong shape for a mapped unit
2. `plugins/tempergraph/engine/tests/test_step_case_artifacts.py:122` the check reads the first unit's file given in `artifacts` and the row names it; the test at line 133 shows the same path in `inputs` failing
3. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:568` an expected end is graded by code, `blocked` by the pause reason and `back:` by where the gate sent the work
4. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:79` a `value` assertion reads what was returned, and line 88 puts the task id into `{task_id}`; finding 3 is the contest case
5. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:676` the unit filter narrows the valid and invalid cases and refuses a unit with none, naming those that have cases
6. `plugins/tempergraph/engine/src/tempergraph/improve/suites.py:573` a unit with no judge is `passed` or `failed` by code with no judge state read
7. `plugins/tempergraph/engine/tests/test_step_case_no_judge.py:117` the test that pins the result row of a judged case with no new field
8. `plugins/tempergraph/engine/tests/test_eval_unit_filter.py:77` the unit filter test with the record naming the unit; the tests use stand-in executors
9. `plugins/tempergraph/docs/specs/eval-step-cases.spec.md:171` the acceptance criteria of the new spec, which hold none for the suite status of finding 1 or the binding of finding 2
