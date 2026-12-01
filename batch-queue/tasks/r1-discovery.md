PARKED 2026-12-01: after #134

A run whose gaps are all findable edits of existing specs starts no writing session of discovery, keeps its hand-off, and has its spec edit checked like any other (issue: #316)

Draft of 2026-12-01, not yet ordered. Package only (`plugins/temperspec-tgraph`); no engine change. The lane analysis of 44 runs put discovery and its reading at 55% of all spend, with 42 of 44 runs on the full discovery. This request makes the cost of discovery follow the gaps for the runs whose gaps need no design, and keeps the full discovery for every other run.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Two are known to bear on this request: the decision record `short-discovery-visit` (it limits the short visit to gaps marked `Covered by` and rejects skipping discovery, because the plan then has no hand-off and no reading list) and `model-and-effort-per-unit` (discovery thinks at `max` because nothing downstream rechecks its facts).

Measured, trunk at `b02c34c8` (paths under `plugins/temperspec-tgraph`; 44 threads of this machine, 2026-11-25 to 11-30):

- The route today: the triage model writes the route word; `checks.triage_check` (`workflow/temperspec/checks.py:788-840`, `ts-tri-route`) accepts `plan` only with no gap row and no row that says `Blocks` or `Shapes`, else `discovery`. `routing.route_triage` (`workflow/temperspec/routing.py:50`) sends `discovery` to the short visit only when `covered` is `yes` (every gap row `Covered by`, verified by `ts-tri-covered`), else to `read_gap` and the writing session.
- First routes: full discovery 42, plan 1 (`i295r`, no gap), quick 1 (`i288`).
- The writing session: first session median 6.47 USD and 26 min (min 3.29, max 9.42 USD). Its correlation with gap rows is 0.56, with spec lines changed 0.23.
- Notes of the 42 full-discovery runs: 37 hold at least one `spec gap` row (18 of those created no new spec file); 8 hold a decision or owner row; 39 sort every row `Findable`.
- Runs whose rows are all `spec update` or `existing behaviour`, findable, with no row that blocks or shapes: 3 of 42 (`i285`, `i21b`, `i189a`); 4 when such rows are allowed and none goes to the owner (`i197a`). Their discovery and reading cost 5.97 to 17.08 USD and 22 to 65 min a run.
- What discovery wrote in those 4: 1, 6, 9 and 6 behaviours; 14, 69, 109 and 83 spec lines in 1 to 3 existing specs; no new spec, no decision record; an open question with a default in 3 of 4; behaviours the task did not ask for in 4 of 4 (1 to 6). Only `i285` is inside the quick lane's spec bounds (2 behaviour ids, 30 lines).
- The short visit: taken once (`i189a`, second triage visit), 0.59 USD, 1.8 min, 3 sessions; the plan gate then sent the run to the full discovery (3.05 USD).
- Returns to discovery from later gates: 6 in 5 of 42 runs (code 3, outcome 2, plan 1).
- Retries of the writing session: 26 sessions in 19 runs, 86.06 USD (#134 owns these; not this request).
- A run routed `plan` has no hand-off; `i295r` planned so for 1.28 USD (median of the others 1.27 USD).

## Acceptance criteria

1. A run whose triage note holds only gap rows of kind `spec update` or `existing behaviour`, each sorted `Findable` and naming an existing spec, and no owner decision, starts no writing session of the full discovery. A run with any other gap row, an owner decision, or a docs delivery takes the full discovery as today.
2. Such a run still reaches the plan step with a hand-off in the form the task-notes rule requires: for each gap row the spec and the ids to add or reword, a reading list, and what is left to the plan. Reading sessions run for it under the rule that starts them today.
3. The spec edit such a run needs is in the specs before any test or source file that depends on it is written, and the run's plan names it.
4. Every spec the run changed passes the same deterministic spec criteria (structure, budget, links, wording leads, package naming) whichever step wrote it, and a failure goes back to the step that wrote it.
5. A stated bound on the size of the spec edit holds for such a run; the request's design proposes the numbers and the code report says which of the 4 measured runs each number would have admitted. A run over the bound, a gap the reading finds not findable or not answered by the named spec, and a later gate that finds a gap each send the run to the full discovery, at most once per cause, and the record names the cause.
6. The triage check holds the route to this rule deterministically: a note that qualifies and routes to the full discovery fails naming the rule, and a note that does not qualify cannot take the lighter path.
7. Each run records which path it took after triage and what decided it, and a command over finished runs prints, per path: runs, discovery and reading cost per run, and returns to discovery from later gates.
8. The run on a fixture of each of the 4 measured notes (their gap kinds, sorts and row counts, not their text) takes the path this request states for it, proved by tests that carry the ids of the spec criteria.
9. The specs, the decision record that replaces or revises `short-discovery-visit`, the task-notes rule, the prompts and the README state one rule; no document still says that only covered gaps skip the writing session.
10. The package's own tests, `ruff check` and `mypy` pass; each new test carries the id of the spec criterion it proves; the package version follows the repository's version rules.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; no criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: specs `triage`, `discovery`, `discovery-short`, `read-gap`, `parallel-reading`, `plan`, `plan-rows`, `code`; decision records `short-discovery-visit`, `model-and-effort-per-unit`, `a-quick-lane-run-takes-a-bounded-spec-edit-and-the-review-unit`; `rules/task-notes.rule.md`. Discovery may choose otherwise and says why.

- Widen the short visit instead of adding a unit: `covered` becomes a value with three words (no, covered, findable), set by the triage check from the gap rows; `route_triage` sends a findable note through `read_gap` (when two or more rows) to the short visit, which writes the hand-off from the findings and still writes no document.
- The spec edit is a `docs` row of the plan, first in its phase; the code step builds it. The deterministic part of `discovery_check` that reads specs becomes a function the code gate calls on every changed spec.
- The bound reuses `checks._spec_measure` with its own limits; a first proposal from the 4 runs: 3 spec files, 110 spec lines, 9 behaviour ids, no id removed, no new spec, no decision record.
- A note with one gap row and no row to read may go straight to the plan only if the owner accepts a run with no hand-off; else it takes the short visit too.
- The path and its cause are facts of the triage check and of the gate that sends a run back.

## Out of scope

- Retries of the writing session and the split of its gate (#134, `i134a`, `i134b`).
- The effort of the writing session and any change to the full discovery's prompt or criteria.
- The quick lane's limits (#83) and the lane setting (#318).
- Notes with a `spec gap` row (37 of 42 runs): a later slice, after the measures of criterion 7 exist for at least 5 runs.
- Any engine change.

## Later slices

- A bounded writing visit for notes with one `spec gap` row and no decision (12 of 42 runs), if the first slice's returns stay under the threshold below.
- Revert rule to state in the spec's open questions: 2 of the first 5 runs on the lighter path returning to discovery, or more than 30% over 10.

Likely files: `workflow/temperspec/routing.py`, `checks.py`, `specfmt.py`, `__init__.py`; `prompts/triage.md`, `discovery_short.md`, `plan.md`, `code.md`; `judges/discovery_short.md`; `rules/task-notes.rule.md`; `docs/specs/triage.spec.md`, `discovery-short.spec.md`, `plan.spec.md`, `code.spec.md`; one decision record; `outcome.json`, the diagram and the stamp; `evals/checks/`, `tests/`; the plugin manifest and one change note.

Order: after the lane setting request (`r6-lane-setting.md`) if that one runs, and after or with the #134 slices, which the same history values higher (86 USD against 12 to 37 USD). Not beside any run that edits the package's `checks.py`, `specfmt.py`, `routing.py` or `outcome.json`: `i307a`, `i83b`, `i83c`, `i203b`, `i134a`, `i134b`, `r4-code-mode.md`, `r6-lane-setting.md`. Expected lane: full.
