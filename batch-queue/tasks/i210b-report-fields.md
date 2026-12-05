A loop report carries an environment block and a failure block that say which executor, versions and builds made the run and exactly what failed (issue: #210, slice 3)

Draft until `f2a-publish-check` has merged (the check lists every field a form may hold). Engine only (`plugins/tempergraph`); the engine names no workflow. Slice 1 (`i210.md`) is not built; slice 2 is `f-body-dropped-facts.md`.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Read on the trunk on 2026-12-02 (`improve/filing.py:292-301`, `improve/issue_context.py:106-152`): reported today are executor type and CLI version, models, the loop's judge executor, engine and workflow versions, operating system, Python version and mode. Recorded and not reported: the engine build digest and the workflow's content version and shape digest (`durability/engine_file.py`), the settings digest and overridden key names (status row and ledger), the pause kind, the tool wall share. Not recorded per run: the workflow API version, the lane or route arm as a stated field.

## Acceptance criteria

1. Every report states, under an environment heading: executor type and CLI version, model ids, aliases and effort, the loop's judge executor, engine version and build digest, the workflow package's name, version, content version and digests (as the report's form allows), the workflow API version, operating system family and architecture, Python version, improvement mode, the lane or route arm the run took, and the settings digest with the names of the overridden keys and no values. A fixture run proves each against its records.
2. Every report states, under a failure heading: unit and attempt, exit code and reason, pause kind and reason, repeat cause, the name of the unknown or refused tool, the counts and shares the filing rule used, and the cost and time of the finding's units, beside what `f-body-dropped-facts` added.
3. A fact the records do not hold is shown as not recorded. The workflow API version and the lane or arm are recorded for each run from now on; a thread started before this change shows them as not recorded and still files.
4. The blocks hold ids, enums, numbers and versions only: the canary test for free text (ISS-B10) and the publish check cover every new field, each field is on the check's list for its form, and a "seen again" comment carries the same blocks.
5. A fixture report for each cause class is checked against a list of required fields; the specs state the blocks within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_issue_context.py tests/test_loop_issues.py tests/test_filing.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `loop-issues.spec.md` (ISS-B2, ISS-B8, ISS-B10, ISS-B11, ISS-B14, ISS-B15), `security.spec.md` (SEC-B9), `run-settings-and-overrides.spec.md` (RST-B27), `engine-workflow-boundary.spec.md` (EWB-B2); decision record `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- Sources that exist: the engine file of the thread, the status row's `settings_digest` and `overridden_keys`, the `check`, `judgement`, `gate` and `pause` records. Two new values on `run_started`: the manifest's `workflow_api` and the lane or arm when the workflow declares one (a declaration, not a workflow's name).
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The metrics block with medians and the redaction level (`i210.md`); recording tool-set drift beyond unknown tools; the forms and the check themselves (`f1a`, `f2a`).

Likely files: `improve/issue_context.py`, `improve/filing.py`, `improve/publish_gate.py` (the field lists), `run/log.py` or `run/runner.py` (two values on `run_started`), specs, tests, the version files and one change note.

Must not run beside: any request that edits `improve/filing.py`, `improve/issue_context.py` or `run/runner.py`. Expected lane: standard.

Order: after `f2a-publish-check`; before the graded review of the first filings if the grades show the environment is what reports lack.
