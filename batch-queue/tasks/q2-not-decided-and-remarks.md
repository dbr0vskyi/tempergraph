A check result "not decided" is defined at a gate, a judge's remarks never block, and a judge's block names the place and the owner of the defect (issue: #422)

Ready (2026-12-04). ENGINE (generic), `plugins/tempergraph`. Owner decisions of 2026-12-04: G7 (a check's "maybe" is "not decided": not a pass, not the step's failure) and G8 (a separate remarks list; a remark never blocks). It starts when `h2a-unmeetable-criterion` (#402) and `m7-gap-flag-escalation` (#412) have landed.

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is ENGINE: every criterion is stated for any workflow (a unit, a gate, a check, a judge, a criterion, an artifact, a map, a route, an executor) and is proven with an engine fixture workflow that names no real workflow; a package applies the result under names of its own. Owned by the accepted record `the-engine-names-no-workflow` and `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7); the engine suite already scans the engine's source for the names that found packages declare (EWB-B3 to EWB-B5, `tests/test_engine_workflow_boundary.py`). The evidence below was measured in one workflow and is marked "Example (one workflow)"; none of its names may reach engine source, an engine spec's behaviour, an engine skill or an engine test.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: JDG-B13 (a blocker graded PARTIAL with evidence is RETRY; a blocker UNVERIFIABLE is an unresolved gap), CHK-B14 and CHK-B2 (`MAYBE` exists as a result and has no stated meaning at the gate), the record `independent-judge-engine-verdict` (status `proposed`: the engine derives the verdict by fixed rules).

## Measured

Example (one workflow), 69 threads (`drafts/gate-design-evidence.md`, sections 3 and 5):

- `MAYBE` is a check result and `maybe` a finding status (CHK-B14); no behaviour says what the gate does with it. A verification command that ended before it ran anything, with the same exit code on the run's result and at its base, was read as "fails the same at the base" and offered `proceed` (#416).
- 68 of 269 blocker records (25 %, estimated) say the judge did not read or open something; the step was retried with nothing named as wrong. 14 judge blocks cleared at the next judgement although the retry wrote nothing.
- A judge blocked three attempts in a row with a different open point each time; two of the three fixes begin "Optionally". 15 fixes offer a way out that is not a fix ("or amend the row"). A remark has no place in the answer except a failed criterion.
- 10 of 46 blocks of one criterion could not say whether the step's artifact or an earlier artifact was wrong.
- 19 of 158 operator answers carry the reason `judge_error`.

## Acceptance criteria

1. A check can answer "not decided" for a finding or for its whole result, with a reason. At the gate that answer is never a pass, never spends a retry of the step and never sends the step back; the gate's record says "not decided" with the reason.
2. What the gate does with a result that is not decided is stated once for every workflow: a fact the gate's judge can read is put to the judge with the reason; a command that could not start or proved nothing takes the route of an environmental result; anything else asks a person. A check that returns today's `MAYBE` gets this behaviour with no edit.
3. A judge's answer has a remarks list beside its grades. A remark never changes the verdict, never spends a retry and never pauses a run; remarks are kept with the judgement and reach the next attempt or the next unit as notes.
4. A judge's block names the place of the defect and its owner: this step's artifact, an earlier unit's artifact, or the criterion itself. A block that names no place in the step's artifact, because the judge did not read something or could not tell, does not retry the step: the judge reads again or a person is asked.
5. The verdicts of today's fixtures for a blocker the judge could not verify, a judgement the engine could not read or had to discard, and the judge's gap flag as `m7` leaves it are unchanged.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives an engine fixture workflow that names no real workflow through `start` and `resume` with a scripted check and judge (never a record written by hand), nothing in the engine names a workflow, a unit, a criterion or an artifact of a package, and the engine suite files named below, `ruff` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_judge_reread.py tests/test_gate_back.py tests/test_check_repeat.py tests/test_check_at_base.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `judge-and-verdict.spec.md` (JDG-B1, JDG-B11 to JDG-B13, JDG-B15 to JDG-B25), `check-contract-and-command-runs.spec.md` (CHK-B1 to CHK-B3, CHK-B14, CHK-B15, CHK-B18 to CHK-B22), `session-contract.spec.md` (SSN-B8), `gate-and-human.spec.md`, `contracts.spec.md` (the gate's fields); record `independent-judge-engine-verdict` (`proposed`); #412 with `tasks/m7-gap-flag-escalation.md`, #416, #402 with `tasks/h2a-unmeetable-criterion.md`. Discovery may choose otherwise and says why.

- `m7` and this request both change how a gate treats what a judge flags. They do not contradict when built in this order: `m7` first decides the gap flag (a judgement with nothing unmet goes on; a real gap asks a person, its criterion 3). This request leaves the gap flag as `m7` leaves it (criterion 5) and adds what `m7` puts out of scope: "a criterion a judge grades PARTIAL as an optional remark". If `m7` has not landed when this starts, stop.
- `h2a` adds "the criterion cannot be met as written" as a statement of a judge (its criterion 2). The third owner of criterion 4 is that statement; this request does not build it again.
- JDG-B13 today retries on a PARTIAL blocker with evidence. Criterion 4 changes that for one case only: evidence that names no place in the step's artifact. The marks `unread` and `gap_unread` and the one re-read (JDG-B15 to JDG-B20) are the existing route for "read again".
- Criterion 2: the environmental result exists (CHK-B18 to CHK-B22). #416 is the case where two equal exit codes were read as two equal results; the fixture is a command that fails the same way in both places before it runs anything.
- A remark differs from severity `warning`: a warning is a criterion that may go unmet; a remark is no criterion.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The gap flag (`m7`, #412); a criterion that cannot be met (`h2a`, #402); a normalising step (`q3`); which criteria a judge is shown (`q4`); a package's judge briefs (`q5`).

Likely files: `run/judging.py`, `run/gate.py`, `run/checks.py`, `contracts.py`, the stop document and `status` (the pause block), `judge-and-verdict.spec.md`, `check-contract-and-command-runs.spec.md`, `gate-and-human.spec.md`; tests; the version files and one change note.

Must not run beside: a request that edits `run/gate.py` (`g1`, `h2a`, `m7`, `q3`, `r3-suite-reuse`, `a2`, `i287`), `run/judging.py` or `judge-and-verdict.spec.md` (`h2a`, `m7`, `q4`, `i303`, `i204b`), `check-contract-and-command-runs.spec.md` or `contracts.py` (`q3`, `q4`, `q1`, `e1`), the stop document or `status` (`o1b`, `o1c`, `o2`, `i295b`), `gate-and-human.spec.md` (`a1`, `a2`, `i211a`). May run beside a package-only run and a loop reporting request that edits none of these (`f9`, `m5`, `m6`). Expected lane: standard.

After it lands: operator answers with reason `judge_error`, and judge blocks whose evidence names no place in the artifact, are counted over the next 10 runs against 19 of 158 and 68 of 269, and stated on #422.

Order: slot 1, after `q6`; after `h2a` and `m7` have landed.
