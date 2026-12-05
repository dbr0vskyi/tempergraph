temperspec: a phase item whose plan row is at fault goes back to the step that owns the row, with the finding, without spending the item's retries and pausing (issue: #392)

Ready (2026-12-03), with one open point for discovery: whether the package can do this alone. Slot 2. It closes the third group of machine-filed #384 and the judge's side of #203 item 3. Area: the package `plugins/temperspec-tgraph`; an engine change only if discovery shows the package cannot, and then stated in general terms with an engine fixture.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. MAP-B11 (`map-unit.spec.md`) refuses a line back from a map item for a stated reason (a trip back from one item would reset its siblings): a criterion that cannot be met without changing MAP-B11 is such a conflict, and changing it needs a decision record the owner accepts.

## Measured

Engine 0.11.0, temperspec 0.7.0, one machine's records on 2026-12-03:

- 38 gate records block on `ts-phs-change` at `phase`, all PARTIAL, in 23 of 46 runs with a phase judgement (364 judgements). In a reading of the 38, about 9 are a row that is wrong or cannot be built as written; the judge names the plan (`defect_in: phases`) in 6 raw answers.
- The gate's answer is RETRY; the phase step may not edit the plan; the run pauses on `retry_budget`: threads `o3` (attempts 1 and 2 PARTIAL on `ts-phs-change`, attempt 3 check FAIL `ts-phs-rows`, pause), `i271`, `i259`.
- `phase` is a map with no line back (`workflow/temperspec/__init__.py`, unit `phase`; MAP-B11); the lines back are the code step's, which is the join after the last phase (PHC-B11 to PHC-B14). The `expand` gate has `back_targets` `plan` and `discovery`.

## Acceptance criteria

1. When the gate of a phase item places the defect in the plan's row, or the phase session reports that a row cannot be built as written, the item's retries are not spent on it and the step that owns the row receives the finding in the judge's or the session's own words.
2. Phases already built and committed are kept: after the row is corrected, only the corrected row's phase and the phases after it are built.
3. Where the run cannot route it, it pauses once, at the first such finding, with the row, the finding and the decisions offered.
4. The package's tests hold three cases as a run records them: a row for a criterion that already exists, a row whose clause needs a later phase's code, a row whose change is already present. Each new test carries the id it proves.
5. `phase-coding.spec.md` and the phase judge's brief say when a finding belongs to the plan and not to the phase; the package suite and `ruff check` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_phase_coding.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`. If the engine changes: `cd plugins/tempergraph/engine && python -m pytest tests/test_map.py` with each new test file, `ruff check src tests` and `mypy` in that folder.

## Proposed design (not binding)

Checked: `map-unit.spec.md` (MAP-B10, MAP-B11), `phase-coding.spec.md` (PHC-B1 to PHC-B14), `judge-and-verdict.spec.md` (`defect_in`, `no_change`); decision record `the-engine-names-no-workflow`. Discovery may choose otherwise and says why.

- Package only: a row finding with `defect_in` is graded `no_change` for the phase, the map ends early with the finding recorded, and the join's line back to `expand` carries it (PHC-B11). The retry of `expand` changes only the faulted row; passed items are kept by MAP-B10.
- Or the item's pause offers "back to expand" as a decision (the shape of #197).
- Engine route, only with the owner's word: a map item may hand a defect to the unit its items come from; the map stops, keeps its passed items and resumes at the first changed item.

## Out of scope

A judge that grades from search output (#393); the preventive plan and expand checks (`i203b`); a row whose result is "no difference from the base" (#203, last comment).

Likely files: `workflow/temperspec/__init__.py`, `workflow/temperspec/checks.py`, `workflow/temperspec/routing.py`, `judges/phase.md`, `prompts/phase.md`, `prompts/expand.md`, `docs/specs/phase-coding.spec.md`, `tests/test_phase_coding.py`; the version files and one change note.

Must not run beside: a request that edits the package's `workflow/temperspec/__init__.py`, `checks.py`, `judges/phase.md` or `phase-coding.spec.md` (`i325`, `i307b`, `i134j`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`, `m1`). May run beside an engine-only run unless discovery takes the engine route. Expected lane: standard.

After it lands: `ts-phs-change` blocks with `defect_in: phases` that end in a pause are counted over the next 10 runs that reach `phase` and stated on #384.

Order: slot 2, after `f10`.
