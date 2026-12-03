A verb lists would-be and sent loop reports, takes a grade for each, and reports whether the filing bar holds (issue: #369, part 2)

Ready: `f4a-dry-run-record` has merged. Owner decision of 2026-12-03 (D4): filing is enabled without the graded sample and grading continues on live issues, so this verb grades sent reports first: the review of the first 10 live loop issues is recorded with it once it exists, and by hand on the issues until then. Owner decision of 2026-12-04 (Q19 (b) and (c), "go with recommendation"): the owner's grade counts toward the bar and an agent's is a suggestion (criterion 2); a first graded sample of 9 is enough for a first test in review mode, and the bar's 20 are waited for before a declared dry run is dropped for good (criterion 3 reads the bar over 20). Engine only; the engine names no workflow; writes nothing to a code host.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Class-level grades by an agent over 126 would-be new issues: 26% actionable, 21% misleading or noise; under the filing rule of `f-rule-filing-rule`, 33 survive as 9 distinct issues (research note of the set, F2, F8). No person graded a body.

## Acceptance criteria

1. One verb lists the would-be and the sent reports of a workflow in the state root, newest first, with kind (new issue, comment, pre-bind), target, title, cause and grade, and shows one in full; text and `--json` forms hold the same facts.
2. A grade from `actionable`, `duplicate`, `vague`, `misleading`, `noise` can be recorded for one report, with the issue number for a duplicate; a later grade replaces the earlier and both are kept. A grade given by a caller that is not a person is stored as a suggestion and is not counted toward the bar.
3. The verb reports over the most recent graded reports (a loop parameter, 20) the share actionable and the share misleading or noise, in total and by cause class, and one word for the bar (at least 70% actionable and at most 10% misleading or noise): `met`, `not_met`, or `too_few` below the sample size.
4. Grades stay on the machine: no grade is written to a code host, an issue body or a ledger row that is exported; a source test proves the filing modules do not read the grade file.
5. The specs state the behaviour within their byte budgets, the guide `improving-workflows` says how to grade and where the bar is read, each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_operator_surface.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `engine-cli.spec.md` (CLI-B21 to CLI-B26), `caller-provenance.spec.md` (PRV-B22), `self-improvement.spec.md` (SIL-B6, SIL-B18); decision records `judges-accepted-on-labelled-error-rates`, `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why. No accepted decision record is moved by this.

## Out of scope

Using the bar to switch a workflow's filing on or off by itself (a person decides); grading by a model (`f2b-gate-judge-and-criteria.md` only withholds).

Likely files: `cli/improve.py`, a new `improve/grades.py`, `improve/params.py`, specs, the guide, tests.

Must not run beside: requests that edit `cli/improve.py` (`f5`, `f1b`, `i295b`, `i296`, `i256`). Expected lane: standard.

Order: after `f5-review-mode`, or earlier when a slot is free (it shares `cli/improve.py` only): the first 10 live loop issues wait for it.
