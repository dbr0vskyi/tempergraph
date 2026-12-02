A discovery session holds its documents against what its judge grades before it ends, and a retry after the judge changes only what the blockers name (issue: #134, slice 2)

Ready after measurement (2026-12-02): not launched before slice 1 (`i134.md`) is measured over 10 runs that reach discovery. Owner decision of 2026-12-02 (recorded on #134): after that measure this slice is next, and the split into passes (`i134a.md`, `i134b.md`) stays parked behind it. Before launch, the figures under "Measured" are taken again and the cost of `retry: judge` at discovery per run is written there (the draft's own mark was 0.50 USD a run; a figure under it is reported to the owner with the launch). Area: the package `plugins/temperspec-tgraph` only; no engine file. This file was `i-discovery-selfcheck.md` (2026-11-27, trunk at `7fd52537`); its criteria 1 and 2 (the check preview at discovery) are now `i134.md`, and the rest is restated below as the need. Related and not the same: #224 (method skills piloted in discovery), #181 (a retry that breaks a criterion met before).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

- Unit `discovery`, 46 threads, 2026-11-25 to 12-01: `retry: judge` 43.24 USD against `retry: check` 49.44 USD (figures and method in `i134.md`). To measure again after slice 1.
- The judge of `discovery` grades four criteria the check cannot (`ts-dis-gaps`, `ts-dis-behaviour`, `ts-dis-general`, `ts-dis-scope`, in `docs/specs/discovery.spec.md`). `prompts/discovery.md` does not tell the session to hold its documents against them before it ends.
- After a judged RETRY the engine opens a fresh session with the same template, the blockers (criterion, place, problem, fix), the previous report and the changed paths (engine spec `prompt-rendering`, PRM-B9). The template tells that session to do the whole step: read the rules, read the triage note and close every gap. Nothing tells it that the gaps the judge did not fault are done.

## Acceptance criteria

1. Before it ends, a first discovery attempt holds its documents against every criterion its judge grades, and its hand-off says for each what was checked and where (a path and a behaviour id or a line), or that it does not apply. The gate's check fails a hand-off of a task with gaps that lacks this.
2. A judged criterion cannot be added without its place in the session's instructions: a package test holds the two together and fails when one is missing.
3. A retry after a judge verdict changes only what the blockers name. A document the retry changed that no blocker names reaches the judge as a lead, and the judge treats it as a scope defect unless the hand-off says why the change was needed; the judge still grades every listed criterion again. A package test with a scripted session proves the lead for one such document and its absence for a named one.
4. A fixture run with a scripted executor proves the path end to end: a first attempt whose judge fails one criterion on one document is followed by a retry that is given the blocker and the narrow task, and the run passes the gate at the second attempt.
5. No `ts-dis-*` criterion is dropped or lowered, but for one stated change: on a retry after the judge, the criterion that every rule file is opened holds only for a rule file a blocker names, and a test proves both cases. The step's effort, model and time limit, the judge's effort and model and the default attempt cap are as on the trunk, and a test asserts it. The package's specs state the behaviour within their budgets, each new test carries the id of the spec criterion it proves, and the package's tests pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running a command outside `tempergraph.commands.json`.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_session_record_checks.py tests/test_intent_and_uncertainties.py tests/test_temperspec_generated.py` and `cd plugins/temperspec-tgraph && ruff check workflow/temperspec tests`; add each test file the run creates.

## Proposed design (not binding)

Not checked at drafting; discovery reads them: engine `prompt-rendering.spec.md` (PRM-B5, PRM-B9), `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7) and decision record `the-engine-names-no-workflow` (accepted); package `docs/specs/discovery.spec.md`, `discovery-short.spec.md`, `session-record-checks.spec.md`, decision record `model-and-effort-per-unit`. An accepted record is never rewritten: a pointer or a superseding record, or ask the owner. Discovery may choose otherwise and says why. The design of the first draft, kept:

- `prompts/discovery.md` holds a self-check list, one item for each criterion the judge grades, each in the judge's own terms: what a defect is and where to look. The hand-off of a first attempt has a section with one entry per item; `discovery_check` fails a hand-off without it under a criterion id of its own.
- `prompts/discovery.md` has a part for a retry after the judge: the blockers above are the whole task; open only the documents and gap rows they name; change nothing else; do not read the rule files again except the one a blocker names; do not rewrite the hand-off, only amend the rows that changed.
- `discovery_check` reports, as a lead for the judge, each document the retry changed that no blocker of the previous verdict names. `ts-dis-ruleread` holds for a first attempt and, on a retry after the judge, only for a rule file a blocker names.
- `judges/discovery.md` says that on a retry it grades every listed criterion again, and that a document changed outside the blockers is a scope defect unless the hand-off says why.
- `docs/specs/discovery.spec.md` states the behaviours and its criteria list carries the new ids; `discovery-short` changes only where it would be false.

## Out of scope

- The effort level of discovery and the default attempt cap: the owner's decisions.
- Splitting the discovery gate into two passes (`i134a.md`); the `code` gate (`i134b.md`).
- An engine change. If a criterion cannot be met in the package, the run stops and says which, and the need is written as a request of its own.
- The short visit `discovery_short` gaining a self-check of its own, and the reading sessions before discovery.
- A retry after a check FAIL: `i134.md`.

Likely files: `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (`discovery_check`), `prompts/discovery.md`, `judges/discovery.md`, `docs/specs/discovery.spec.md`, `outcome.json`, `tests/` (the discovery tests and one fixture run); the version files and one change note.

Must not run beside: any run that edits the package's `checks.py`, `outcome.json` or `prompts/discovery.md` (the list of `i134.md`). May run beside engine-only requests.
