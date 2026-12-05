A run whose gaps are all findable edits of existing specs starts no writing session of discovery, keeps its hand-off, and has its spec edit checked like any other; a run that turns out larger gets the full discovery (issue: #316)

Ready (2026-12-04). Owner answer of 2026-12-04 to Q9: "go with recommendation": proportional discovery is unparked after the loop sequence (it was parked on 2026-12-01 behind #134). The owner's risk line: thinner discovery where it was needed. Criterion 3 answers it. Package only (`plugins/temperspec-tgraph`); no engine change. The lane analysis of 44 runs put discovery and its reading at 55% of all spend, with 42 of 44 runs on the full discovery. This request makes the cost of discovery follow the gaps for the runs whose gaps need no design, and keeps the full discovery for every other run.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Two are known to bear on this request: the decision record `short-discovery-visit` (it limits the short visit to gaps marked `Covered by` and rejects skipping discovery, because the plan then has no hand-off and no reading list) and `model-and-effort-per-unit` (discovery thinks at `max` because nothing downstream rechecks its facts). Both are on the base branch, so both count as accepted: a change of the first is a new record that replaces it whole, the old one gaining a pointer line only.

## Evidence of this week (2026-12-01 to 2026-12-04)

- Discovery cost 4.6 to 8.4 USD of each run that had it (8.08 USD in `frule`, 8.43 USD in `f4a`), and 11.5 USD on one run with three visits.
- The one run that had no discovery (`i196c0`) cost 3.62 USD in total.
- The measure of #134 slice 1 (`i134`, discovery form retries) over 10 runs is not finished; the owner unparked this request without waiting for it.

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

1. A run whose triage note holds only gap rows of kind `spec update` or `existing behaviour`, each sorted `Findable` and naming an existing spec, and no owner decision, starts no writing session of the full discovery; a run with any other gap row, an owner decision or a docs delivery takes the full discovery as today. The triage check holds the route to this rule with no model: a note that qualifies and routes to the full discovery fails naming the rule, and a note that does not qualify cannot take the lighter path.
2. Such a run still reaches the plan step with a hand-off in the form the task-notes rule requires (for each gap row the spec and the ids to add or reword, a reading list, what is left to the plan), its spec edit is in the specs before any test or source file that depends on it is written, and every spec it changed passes the same deterministic spec criteria (structure, budget, links, wording leads, package naming) whichever step wrote it, a failure going back to the step that wrote it.
3. A run that turns out larger gets the full discovery. A stated bound on the size of the spec edit holds for the lighter path; a run over the bound, a gap the reading finds not findable or not answered by the named spec, and a later gate that finds a gap each send the run back to triage, which routes it to the bigger flow through the existing return and route, at most once per cause; the record names the cause, and the full discovery is told what is already built and redoes none of it. The code report says which of the 4 measured runs each number of the bound would have admitted.
4. Each run records which path it took after triage and what decided it, and a command over finished runs prints, per path: runs, discovery and reading cost per run, and returns to discovery from later gates. A fixture of each of the 4 measured notes (their gap kinds, sorts and row counts, not their text) takes the path this request states for it.
5. The specs, the decision record that replaces `short-discovery-visit`, the task-notes rule, the prompts and the README state one rule, and no document still says that only covered gaps skip the writing session; the replaced record is byte-identical but for one pointer line; each new test carries the id of the spec criterion it proves; the package's tests and `ruff check` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_quick_lane_triage.py tests/test_intent_and_uncertainties.py tests/test_decision_format.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: specs `triage`, `discovery`, `discovery-short`, `read-gap`, `parallel-reading`, `plan`, `plan-rows`, `code`; decision records `short-discovery-visit`, `model-and-effort-per-unit`, `a-quick-lane-run-takes-a-bounded-spec-edit-and-the-review-unit`; `rules/task-notes.rule.md`. Discovery may choose otherwise and says why.

- Widen the short visit instead of adding a unit: `covered` becomes a value with three words (no, covered, findable), set by the triage check from the gap rows; `route_triage` sends a findable note through `read_gap` (when two or more rows) to the short visit, which writes the hand-off from the findings and still writes no document.
- The spec edit is a `docs` row of the plan, first in its phase; the code step builds it. The deterministic part of `discovery_check` that reads specs becomes a function the code gate calls on every changed spec.
- The bound reuses `checks._spec_measure` with its own limits; a first proposal from the 4 runs: 3 spec files, 110 spec lines, 9 behaviour ids, no id removed, no new spec, no decision record.
- A note with one gap row and no row to read may go straight to the plan only if the owner accepts a run with no hand-off; else it takes the short visit too.
- The path and its cause are facts of the triage check and of the gate that sends a run back.
- The way back for a run that turns out larger is the one the owner decided on 2026-12-01 for a run that leaves the quick lane (`r5-quick-escalation`): it returns to triage and takes the bigger flow, with no new mechanism, and the bigger flow knows what is built.
- The new decision record follows the decision rule: whole replacement of `short-discovery-visit`, restating what stands of it; the old record gains a pointer line only. An accepted record is never rewritten.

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

Must not run beside: any run that edits the package's `checks.py`, `specfmt.py`, `routing.py`, `outcome.json`, `prompts/triage.md` or `triage.spec.md`: `i287`, `i325`, `i307b`, `i134j`, `i83b`, `i83c`, `i203b`, `i134a`, `i134b`, `m2`, `r2-quick-limits`, `r4-code-mode`, `r5-quick-escalation`, `r6-lane-setting`, `r3-suite-reuse`; any request that adds a decision record of the package. May run beside an engine-only run. Expected lane: standard (5 criteria; a decision record, so not quick).

Order: slot 1, after `i325` and before `g1-gates-share-the-machine`.
