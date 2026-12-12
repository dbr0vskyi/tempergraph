A judge is shown only the criteria that apply to the route and the artifact at hand, selected by declared conditions before it starts, and the selection is recorded (issue: #424)

Ready (2026-12-04). ENGINE (generic), `plugins/tempergraph`. Owner decisions of 2026-12-04: G4 (at most 5 criteria of its own per judge) and the accepted rules `jdg-selected-before-judging` and `jdg-not-shown-the-checks-criteria` of `drafts/gate-design-guidance.md`. It starts when `q2-not-decided-and-remarks` has landed (both edit the judge's prompt and the verdict's derivation).

Note of 2026-12-12 (start of the run): `q2` has landed, and so have the changes that edit the judge since (trunk `287ad243d`, engine 0.12.0 unreleased): judge remarks and a block's place and owner (`q2`), the re-read on the engine's count of what the judge opened and the `unread_place` pause (`j2b`), a digest and character count per blocker in the judgement record (`l2`), and a gate's normalising step (`q3`). Facts under "Measured" date from 2026-12-04 and are measured again at discovery on the base; line numbers have moved; a criterion already met on the base is shown met by a test, not built again. A criterion that is not shown to a judge is recorded as not selected, never as met; the calibration cases and scores of a gate whose shown criteria change are named in the report (a reviewed case stays reviewed only for the criteria it was labelled on). The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` with a human `line` of at most 25 words, a `group` and a `kind` the version check accepts; its id is assigned at merge. A change to an existing assertion is listed in the report with its reason.

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is ENGINE: every criterion is stated for any workflow (a unit, a gate, a check, a judge, a criterion, an artifact, a map, a route, an executor) and is proven with an engine fixture workflow that names no real workflow; a package applies the result under names of its own. Owned by the accepted record `the-engine-names-no-workflow` and `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7); the engine suite already scans the engine's source for the names that found packages declare (EWB-B3 to EWB-B5, `tests/test_engine_workflow_boundary.py`). The evidence below was measured in one workflow and is marked "Example (one workflow)"; none of its names may reach engine source, an engine spec's behaviour, an engine skill or an engine test.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: JDG-B12 (the prompt numbers the gate's criteria, a `mechanical` one shown with the check's finding) and JDG-B13 (a criterion not reported, or "not applicable" without a reason, is UNMET).

## Measured

Example (one workflow), 69 threads (`drafts/gate-design-evidence.md`, section 3):

- One judge is shown 27 criteria (median; 1 to 29) of which 5 are its own, and answers "not applicable" to 11 per judgement (median) over 118 judgements. Another is shown 21 to decide 4.
- In 3 judgements a judge graded five criteria that could not apply on the route as unmet or unverifiable and blocked the step on all five at once; two ended in an operator's `proceed` with reason `judge_error`.
- A judge's answer must hold every criterion of the gate: one that is not reported is UNMET (JDG-B13), so today the only way to leave a criterion out is to answer "not applicable" with a reason.

## Acceptance criteria

1. A criterion may declare the conditions under which it applies, over facts the run has recorded: the route taken, a declared value, a property of the artifact at hand. A criterion with no condition always applies.
2. Before a judge starts, a program selects the criteria that apply; the judge is shown and asked to grade only those. What the gate's check decided reaches the judge as evidence and is not asked again as a criterion.
3. A criterion that was not selected neither passes nor blocks: it is not read as "not reported", and the judgement's record lists it as not selected with the condition that excluded it.
4. A condition that cannot be evaluated, because its fact is missing, selects the criterion and is recorded, so a criterion is never dropped by a fault. The selection is the same on every executor.
5. The share of "not applicable" answers per criterion is visible over a period of runs, so a missing condition can be found; an engine fixture gate whose criteria apply on two different routes shows each route's judge only its own.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives an engine fixture workflow that names no real workflow through `start` and `resume` with a scripted check and judge (never a record written by hand), nothing in the engine names a workflow, a unit, a criterion or an artifact of a package, and the engine suite files named below, `ruff` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_gate_back.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `judge-and-verdict.spec.md` (JDG-B6, JDG-B11 to JDG-B13), `check-contract-and-command-runs.spec.md` (CHK-B2, CHK-B3 "Not applicable"), `run-outcome.spec.md` (a criterion's fields; how a run's outcome counts a criterion no gate graded), `contracts.spec.md` (routing declarations, CON-B9), `complexity-routing.spec.md` (arms); records `independent-judge-engine-verdict`, `overrides-never-change-what-verifies-the-work`, `outcome-revisions-are-grader-changes-and-verifiers-climb-a-ladder` (the three `proposed`). Discovery may choose otherwise and says why.

- A condition is workflow content that a package declares, read before the run; it is not a setting or an override, so `overrides-never-change-what-verifies-the-work` is not touched as its subject reads. Discovery confirms and says so in the hand-off.
- A condition is data over recorded facts (a route's name, a value's choice), not a callable, so the audit can read it (`q1`) and the selection is the same at a resume.
- The outcome gate of a run: a criterion not selected on this run's path is, for the run's outcome, not applicable with the recorded condition as its reason; discovery says what OUT counts it as.
- Criterion 2's second sentence is the accepted rule `jdg-not-shown-the-checks-criteria`: it changes how JDG-B12 treats a `mechanical` criterion (shown with the check's finding today).

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

A package's conditions (`q5`); the limit of 5 as an audit rule (`q1`); a result that is not decided and remarks (`q2`).

Likely files: `run/judging.py`, `contracts.py`, `run/outcome.py`, `judge-and-verdict.spec.md`, `run-outcome.spec.md`, `contracts.spec.md`, a report that counts "not applicable" answers; tests; the version files and one change note.

Must not run beside: a request that edits `run/judging.py` or `judge-and-verdict.spec.md` (`h2a`, `m7`, `q2`, `i303`, `i204b`), `contracts.py` or `run-outcome.spec.md` (`q1`, `q2`, `q3`, `e1`). May run beside a package-only run and a loop reporting request that edits none of these. Expected lane: standard.

After it lands: none of its own; `q5` states the "not applicable" answers per judgement before and after.

Order: slot 1, after `q2`.
