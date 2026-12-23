A step case gives the step's check and judge the files of earlier units the way a run gives them, can say that the right result is a stop, can assert on what the step said, and the cases of one unit can be run alone, so that the most expensive steps of a workflow can be measured on cases and not only the steps that read one item (owner's decision of 2026-12-23 to follow the eval practices in every workflow; issues: none filed)

Ready (2026-12-23), medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-23). Found by building step cases for a shipped workflow and confirmed at the landing review by calling the check: a plain step's case gives its `inputs` to the trial as values of the request, and a check that reads an earlier unit's ARTIFACT (a plan file, a note) gets nothing, so every trial of such a step fails one criterion on every attempt for a reason that has nothing to do with the step. Five cases written for such a step were taken out of the package for this reason and wait on a branch. The spec already says that a file an earlier unit wrote is in the case's `workspace/` with its path as the value (EVS-B10) and that a step trial has "the case's `inputs` as the values of earlier units" (EVS-B30): the gap is between values and artifacts; spec first, then code. EVS-B32 (a unit with no judge is graded by code) is specified and not built. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B10 step cases and trials, EVS-B30 a step trial runs the one step alone, EVS-B31, EVS-B32, EVS-B33 a mapped step runs its one item, EVS-B11 assertions, EVS-B16 grader order, EVS-B4, EVS-B18 the eval verbs), `step-level-trials.spec.md` and `step-trial-evidence.spec.md` (how a trial of a proposal reads step cases; nothing of them is built further here), `gate-and-human.spec.md` and `compiler-and-flow.spec.md` (a step that ends blocked or sends back to an earlier unit; the back targets of a gate), `contracts.spec.md` (artifacts and values of a unit), `engine-cli.spec.md`, the decision records `step-level-trials-run-beside-whole-run-trials-with-a-stated-strength` and `eval-graders-in-a-fixed-order-of-trust`, and the code `engine/src/tempergraph/improve/suites.py` (`StepCase`, `step_cases`, `_step_spec`: a mapped case already builds a first unit that publishes the list as a file artifact), the runner's handling of a step's blocked and upstream ends, `cli/` for `evals run`.

## Measured (2026-12-23)

- The shipped workflow holds ten step cases, all for its one mapped reading step; its code step, which takes most of a run's cost and most of its send-backs, has none that can run.
- Calling that step's plan reader with a context that holds no artifacts returns no plan: the row criterion of its check fails on every attempt in a step trial as cases are given today.
- A case cannot say that the right result is a stop: a step that ends by saying it is blocked or by sending the work back ends the trial `paused` or `failed`, and the trial offers no way back to an earlier unit because it holds none.
- `evals run --kind step` runs every unit's cases; there is no way to run one unit's.
- No assertion can read the step's own report when its path holds the generated task id, and none can read a value the step returned.

## Acceptance criteria

1. A file of an earlier unit is an artifact in the trial. A step case can name, for a file in its `workspace/`, the earlier unit and the artifact key it stands for; in the trial the step's prompt, its check and its judge read it exactly as they read that artifact in a run. A value that is no file stays a value as today, and every existing case keeps running unchanged. The spec says the form, what happens when the named unit or key does not exist in the workflow (the case is listed invalid with a reason, before any spend), and that a mapped step's case uses the same form for files other than its list.
2. Proof on a generic fixture: a workflow whose second unit's check reads the first unit's artifact file passes a step trial of the second unit when the case supplies the file, and at the base's behaviour fails it; the trial's record names the artifacts it was given.
3. A case can expect a stop. A case can say, by a closed word, that the right end of the step is to stop and ask or to send the work back to a named earlier unit; the trial then offers the step the same ways back its unit has in the workflow; it is graded `passed` when the step ended that way and its assertions hold, `failed` when the step went on or ended another way, and it is counted in the rates like any trial that reached its end (EVS-B31 restated for it). The spec lists the closed words and what the step is told (nothing more than in a run).
4. An assertion can read what the step said. Assertions may read a value the step returned by its key, and a file whose path holds the trial's task id through a stated placeholder; both are code-graded and hold no model call.
5. One unit's cases run alone. `evals run <workflow> --kind step --unit <name>` runs only that unit's cases, composes with `--role` and `--trials`, and refuses an unknown unit with exit 2 naming the units that have cases; the suite's record says which unit was selected so that a partial run is not read as the whole suite.
6. A unit with no judge is graded by code (EVS-B32 built as specified), with a test for each of its scenarios.
7. Nothing else about grading changes: the grader order, the rule that an unaccepted judge defers to a person, the figures and the cap behave as before; a test shows an existing judged step case giving the same result record as at the base except for the new fields.
8. Tests, generic and model-free, each failing at the base, with stand-in executors: the fixture of criterion 2; an invalid artifact name (listed invalid, no spend); an expected stop met, an expected stop where the step goes on, an unexpected stop in a case that expects none; a value assertion and a task-id path assertion; the unit filter with a known and an unknown unit; the no-judge unit's two scenarios; the unchanged existing case. No test starts a live model session or pins a fixed change note id.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are defined once; `eval-suites.spec.md` is at 26,918 of 30,720 bytes: stay within the limit or move the step-case behaviours to a spec of their own.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. No criterion asks for a whole-suite measurement beyond the repository's declared commands.

Version and notes: the integration branch holds the unreleased engine 0.13.0; one note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id read at the run's base, written for a user: a step case can now hand a step the files earlier steps wrote and can expect a stop, and one step's cases can be run alone; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Proposed design (not binding)

- The first unit that a mapped case already builds to publish its list becomes the general way: one script unit per earlier unit the case names, publishing the named files under their keys.
- The expected end as one field of the case beside `expect`.
- The unit filter in the reader of step cases.

## Out of scope

Putting the five waiting cases back into the shipped package (a package change after this lands, with their inputs in the new form); trials of proposals on step cases; a writing concurrent map; any workflow package; judge calibration.

Likely files: `improve/suites.py`, the command line for `evals run`, `eval-suites.spec.md` or a new spec, tests, one change note.

Must not run beside: a run that edits `improve/suites.py` or `eval-suites.spec.md`.
