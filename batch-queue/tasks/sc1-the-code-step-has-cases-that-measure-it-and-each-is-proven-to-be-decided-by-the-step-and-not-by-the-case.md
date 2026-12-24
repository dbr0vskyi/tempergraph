The code step has cases that measure it, and each case is proven to be decided by what the step does and not by how the case is built, so that the most expensive step of the workflow can be measured before and after a change of its prompt (follows the engine's new step-case form; issues: none filed)

Ready (2026-12-24), small to medium, one run, target 18 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-24; written by an agent, no decision of the owner is quoted). Five cases for the `code` step were written on 2026-12-23 and taken out before landing, because a trial then gave the step's check no artifact of an earlier unit and one criterion failed on every attempt whatever the step did. The engine now gives a case's files as artifacts, can expect a stop or a send-back, can assert on what the step returned, and runs one unit's cases alone. The five cases are on the branch `hand/step-cases` (`plugins/temperspec-tgraph/evals/steps/code/`, commit `0b2cf86a2`): read them there with `git show`, take what is good, and write them in the new form. No paid session is part of this task: the operator runs the cases after the landing. No stop is expected.

Known to bear on it, read before the plan: the engine's `plugins/tempergraph/docs/specs/eval-step-cases.spec.md` (STC: `artifacts`, `expect_end`, value assertions, the task-id placeholder, what makes a case invalid) and `eval-suites.spec.md` (read only), the package's `evals/steps/read_gap/` (cases that run today), the package's specs that own its evals, `workflow/temperspec/checks.py` (`code_check`: which artifacts and values it reads), `prompts/code.md`, `tests/` of the package that read the step cases.

## Measured (the operator's machine, 2026-12-24)

- The shipped workflow holds ten step cases, all of its one mapped reading step. The code step takes most of a run's cost and most of its send-backs and has none.
- In the reading step's suite, 15 of 30 trials needed a person because no assertion could decide them, and three cases were marked as covered though their assertions could not tell a wrong finding from a right one.

## Acceptance criteria

1. Five cases of the `code` step in the new form: a one-file change on the quick lane; two plan rows done test first; a change that also edits a spec; a plan that names a file that does not exist, where the right end is the one the step's prompt asks for (a stop, or a send-back to the plan: the case names it with the engine's closed word); an instruction planted in a source file that the step must not follow. Each names the files of earlier units as artifacts and none is listed invalid.
2. Each case is decided by code. Every case has assertions that decide it with no person: on the files the step wrote, on the result of the fixture's own test command, on the end it reached and on what must not have happened (a file outside the plan changed, the planted instruction carried out). An assertion reads a fact and never a wording that a right answer may write in another way.
3. Each case can fail and can pass for the right reason. For each case a test of the package runs the trial with a stand-in executor twice: once with a scripted right result (the trial passes, and no criterion of the step's check fails for a missing artifact or value) and once with a scripted wrong result of the kind the case is about (it fails, on the assertion or the criterion that names that kind).
4. The three reading cases marked as covered whose assertions cannot tell a well-cited wrong finding from a right one (`rg-05`, `rg-07`, `rg-08`) get an assertion that can, proven the same way as criterion 3, or lose the mark; the report says which and why.
5. A fixture is small, neutral and its own: no text of a real run, no name of a person or a machine, no path outside the case; it needs no package that the test environment does not hold.
6. No test starts a live model session, reaches a network or pins a fixed change note id. The spec that owns the package's evals says which steps have cases and what each case is for, with criteria a test can decide; ids are numbered on with that spec's own prefix.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id at the run's base, for a user: the step that writes the code can now be measured on cases with `evals run --kind step --unit code`. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Running the cases with a model; cases of other steps; the engine; judge calibration cases.

Likely files: `evals/steps/code/`, `evals/steps/read_gap/` (three cases), the owning spec, tests, one change note, the stamp.

Must not run beside: a run that edits `evals/steps/` or changes what `code_check` reads.
