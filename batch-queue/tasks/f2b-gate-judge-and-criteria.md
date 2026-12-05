A judge in the loop's own flow grades whether a report that passed the check can be acted on, and may only withhold; a package and an operator add criteria by declaration (issue: #368, slice 2)

Owner decision of 2026-12-03 (D10, was Q2): "we should analyze if issue is potentially fixable, then fill, if not and it's completely locally, we can omit"; criterion 1 holds the judge's part of it. Owner decision of 2026-12-04 (Q19 (a), "go with recommendation"): a workflow package and an operator may add publish-gate criteria, and an added criterion may withhold a report or require a field, never loosen: none removes a built-in criterion or admits what the check refused (criterion 4; no longer an open point). Draft until `f2a-publish-check` has merged and the first 10 live loop issues have been reviewed and graded (owner decision of 2026-12-03, D4: filing is enabled without the graded sample; their grades say what this judge must withhold). Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Decision record (2026-12-04): `d2-loop-reporting-record` (#399) runs first and writes the record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, which states the owner's decision this request builds. Once it has merged, this request follows that record, and where it rewrites a behaviour that carries the mark "changes with request <id>" naming this request, it removes the mark.

## Measured

The friction judge, a comparable session with no tools, cost a median of 0.032 USD and at most 0.079 USD a session over 25 sessions (research note of the set, F10); a report is 4 to 8 KB. The judge's cost per report is an estimate, not measured. Class-level grading of 126 would-be new issues: 26% actionable (F2).

## Acceptance criteria

1. A report that passed the check is graded by one judge session with no tools, given only that report and the criteria: it names the failing thing; it names the unit and the record that shows the failure; it states the environment; it has one subject; it is not the system working; its remedy follows from what it shows; its cause can be fixed as written, in the engine, the workflow or the repository, and is not of one machine only (owner decision of 2026-12-03, D10). For that last criterion the judge answers "fixable", "local" or "cannot tell" and cites the field of the report its answer rests on; "local", "cannot tell" and an answer with no citation are recorded and not filed. The judge's answer is stored as criterion ids and statuses, none of its text.
2. The judge only withholds. A report with an unmet criterion that the builder can serve is rebuilt once and checked and judged again; otherwise it is recorded as not filed with a reason that names the criterion, kept on the machine and counted in the loop's summary. No answer of the judge sends a report the check refused or adds text to a report.
3. A judge session that fails, exceeds its limit or its money cap leaves the report waiting for the next filing pass and sends nothing; the run's exit code and records are unchanged; the spend is recorded for each report and counts under the loop's caps.
4. A workflow package, in its declaration, and an operator, in settings, can each add a criterion or a pattern that withholds a report or requires a field; none can remove a built-in criterion or admit what the check refused. A fixture shows each applied, and one shows a loosening declaration refused at load. The engine names no workflow.
5. The behaviour is stated in the engine's specs within their byte budgets, the guide `improving-workflows` says how to declare a criterion, each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_child.py tests/test_loop_summary.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `independence-guard.spec.md` (GRD-B12, GRD-B14), `self-improvement.spec.md` (SIL-B36), `engine-workflow-boundary.spec.md` (EWB-B1, EWB-B6), `security.spec.md` (SEC-B9); decision records `the-engine-names-no-workflow` (accepted), `review-observations-are-candidates-corroborated-before-they-file`, `the-loop-thinks-at-max-effort-on-the-medium-tier`, `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools`. Discovery may choose otherwise and says why.

- Launched as the friction judge is (`improve/child.py:521-526`), with the registry and executor passed in; declared criteria in the `improvement` block of the package's engine manifest and a machine-scope setting.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The deterministic part of fixable-or-local, read from records before a report is built (`m4-polish-or-avoidable-repeat`, criterion 4): this judge decides only what those records leave open. The deterministic check (`f2a`), which also scans the cause sentence that a report may hold since the owner decision of 2026-12-03 (D3); who writes that sentence (#278); grading by a person (`f4b-report-grades.md`).

Likely files: `improve/publish_gate.py`, `improve/child.py`, `package/manifest.py`, `settings.py`, specs, the guide, tests, the version files and one change note.

Must not run beside: requests that edit `improve/child.py` or `improve/publish_gate.py` (`f1b`, `f5`, `i301b`, `i255b`, `i228a`), `settings.py` (`i208b`). Expected lane: standard.

Order: after the review of the first 10 live loop issues.
