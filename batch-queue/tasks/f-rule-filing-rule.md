The loop files a finding only when it names a failing thing at one unit, and never a cause that records the system working (issue: #372)

Ready once `f8-no-mention-and-marker` has merged (shared file `improve/filing.py`). Engine only (`plugins/tempergraph`); the engine names no workflow. The filing hold of this repository stays until its first filing test.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On one machine's dry-run records of one workflow, 2026-12-02 (research note of the set, F2, F7, F8), graded by cause class by an agent: 126 would-be new issues, 26% actionable, 21% misleading or noise. With "a named failing thing at one unit": 41 survive, 80% actionable, 20% noise. With "the system working is not filed": 95 survive, 35% and 9%. With both: 33 survive in 9 distinct causes, all graded actionable. After a judge block on a review criterion the gate's verdict was "back" in 10 of 10 cases. An operator's answer past a check recorded as environmental is classed as a workflow fault and files by count (`improve/causes.py:195-196`, `improve/filing.py:210-214`; FFD-B7).

## Acceptance criteria

1. A finding is sent as a new issue only when its cause names a failing thing (a criterion id, a check finding id, a tool name, an error class) at one unit. A finding that does not is recorded with a reason that says so, is neither sent nor queued, and still reaches the local backlog and what reads it.
2. A cause that records the system working is not filed and is recorded as designed with its count: a trip back; a judge block after which the gate sent the run back; an operator's answer past a failure the check recorded as environmental; a spent loop budget. The rule reads cause classes, gate verdicts and reason words only, and names no workflow, unit or criterion.
3. A dry run shows the same decisions with no write, and the loop's summary counts the findings held back by each reason. A "seen again" comment on an open loop issue follows the same rule.
4. A replay test over fixture records holding one case of each class above, and one finding that names a criterion at one unit, gives exactly the filings criteria 1 and 2 say. The specs state the rule within their byte budgets (`friction-filing-decisions.spec.md`, `friction-causes.spec.md`), each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_friction_causes.py tests/test_friction_replay.py tests/test_friction_base_rate.py tests/test_answer_filing.py tests/test_loop_summary.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `friction-filing-decisions.spec.md` (FFD-B1, FFD-B7, FFD-B8, FFD-B10, FFD-B15), `friction-causes.spec.md`, `self-improvement.spec.md` (SIL-B11, SIL-B18), `engine-workflow-boundary.spec.md` (EWB-B2); decision records `the-engine-names-no-workflow` (accepted), `review-observations-are-candidates-corroborated-before-they-file`. Discovery may choose otherwise and says why.

- One rule in `filing.decide` and a new record reason; "designed" by rule in `improve/causes.py`. FFD-B7 changes for the environmental case only; FFD-B8 (`resume_no_progress`, an engine fault by count) names its failing thing by its cause and is unchanged unless discovery finds otherwise.
- A failed check counts as named once its finding carries the failed ids (`f-body-dropped-facts.md`); until then it is held back with the reason of criterion 1.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The facts in the body (`f-body-dropped-facts.md`); a judge's grade of a report (`f2b-gate-judge-and-criteria.md`); the cause allow-list an operator sets (`f5-review-mode.md`); the operator-answer causes of `i255b.md` beyond the environmental case.

Likely files: `improve/filing.py`, `improve/causes.py`, `improve/loop_summary.py` only if a count is added, two specs, tests, the version files and one change note.

Must not run beside: any request that edits `improve/filing.py` or `improve/causes.py` (`f4a`, `i196c-0`, `i196c`, `f1a`, `f8`, `f-body`, `f2a`, `f5`, `i210`, `i255b`, `i-filing-baserate`, `i-filing-cap`). May run beside a package-only run (`i134`, `i307b`) and `f-lens-end-commit`. Expected lane: quick if the sizes fit (4 criteria, 2 code files); otherwise standard.

Order: after `f8-no-mention-and-marker`; before `f-body-dropped-facts`.
