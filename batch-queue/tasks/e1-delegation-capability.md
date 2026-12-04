Delegation is a capability of the executor interface with stated guarantees and conformance cases; a unit that declares it on an executor with no implementation is refused before spend (issue: #427)

Ready (2026-12-04). ENGINE (generic), `plugins/tempergraph`. Owner decisions of 2026-12-04: D1 (on an executor that offers neither native nor engine-provided delegation the run is refused before spend) and D2 (the capability in the executor interface comes after the first per-requirement reading, `q6`, and before the engine-provided form, `e2`). Source: `drafts/subagents-in-steps-and-judges.md` (request R1, the contract, the guarantees, the conformance cases).

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is ENGINE: every criterion is stated for any workflow (a unit, a gate, a check, a judge, a criterion, an artifact, a map, a route, an executor) and is proven with an engine fixture workflow that names no real workflow; a package applies the result under names of its own. Owned by the accepted record `the-engine-names-no-workflow` and `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7); the engine suite already scans the engine's source for the names that found packages declare (EWB-B3 to EWB-B5, `tests/test_engine_workflow_boundary.py`). The evidence below was measured in one workflow and is marked "Example (one workflow)"; none of its names may reach engine source, an engine spec's behaviour, an engine skill or an engine test.
Nor does a request, a workflow declaration or an engine spec's behaviour name an executor's tool, flag or product: a workflow names capabilities only (CON-B11).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: GRD-B2 (a judge's tool log that shows a call to a child discards the judgement), EXI-B1 and EXI-B25 (refuse before spend; a flag that rests on an unconfirmed fact is declared false until a probe is recorded), EXI-B11 (a conformance suite for every declared capability).

## Measured

`drafts/subagents-in-steps-and-judges.md`, findings F1 to F9 and F12 to F15:

- `subagent` is already one of the engine's capability names (CON-B11) and maps to a tool on three of four executors; no workflow in the repository declares it, and none of 3,621 recorded session journals holds a child's call.
- No capability flag says whether an executor marks a child's calls, reports a child's usage, holds a child to its parent's rules, or gives one result. A step setting for a child's model exists in the catalog and reaches nothing.
- On the one registered executor (three probes, 0.0125 USD): a child's calls are marked and its reads are held to the parent's rule; the session's cost includes the children's, while the token and turn counts the engine reads leave them out (965 against 1,515 output tokens); with children in the background a session gives several results, after the first of which the step's time limit no longer applies.
- One executor has no native form at all; one refuses the capability until a probe passes.

## Acceptance criteria

1. A workflow declares, on a unit, the kinds of child worker it may start (a brief, tools no wider than the unit's, a model tier), the bounds (at once, in total, time and cost) and the size of a child's result, in capability names only.
2. Whichever implementation runs, every child's tool calls, cost, tokens and turns are recorded, attributed to the child and its parent, counted in the attempt and in the run's cost cap, scrubbed like the parent's, and readable by the loop's session review.
3. A child is held to its unit's tools, commands and path rules or the narrower declared set; a refusal or a failure of a child is recorded as the child's, reaches the tool-access gate with that mark, and is visible to the parent; the parent's time limit covers the whole attempt and one result is given after the last child has ended.
4. An executor's own delegation is used only when it passes the interface's conformance cases for delegation and each fact it rests on has a recorded probe; the records name which implementation ran for each attempt and each child.
5. A unit that declares delegation on an executor that offers no implementation the engine accepts is refused before spend, naming the unit, the executor and the capability; it never runs alone in silence.

The eight guarantees (recorded and attributed, accounted, held, bounded, scrubbed, reviewable, visible, named) and the seven conformance cases are those of the draft's contract; criteria 2 to 4 are their observable form.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives an engine fixture workflow that names no real workflow through `start` and `resume` with a scripted check and judge (never a record written by hand), nothing in the engine names a workflow, a unit, a criterion or an artifact of a package, and the engine suite files named below, `ruff` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_preflight.py tests/test_claude_executor.py tests/test_guard_facts.py tests/test_worktree_executors.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `executor-interface.spec.md` (EXI-B1, EXI-B11, EXI-B23, EXI-B25, EXI-B26, EXI-B30), `contracts.spec.md` (CON-B11), `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6), `independence-guard.spec.md` (GRD-B1, GRD-B2, GRD-B10 to GRD-B13), `budgets-and-failures.spec.md` (BUD-B12 to BUD-B15), `caller-provenance.spec.md`, `session-review.spec.md`, `run-events.spec.md` (EVT-B21), `executor-claude-code.spec.md` (ECC-B7 to ECC-B9, ECC-B11), `executor-agent-sdk.spec.md` (EAS-B14), `executor-messages-api.spec.md` (EMA-B7), `executor-antigravity.spec.md`, `worktree-mode.spec.md`; records `the-engine-names-no-workflow` (accepted), `executors-as-capability-adapters`, `judge-isolation-per-executor`, `two-first-class-executors` (the three `proposed`). Discovery may choose otherwise and says why.

- The capability name exists; what it lacks is the declaration block (criterion 1), flags in the executor's `Capabilities` for each guarantee, and conformance cases on a recorded stand-in stream.
- Until `e2` lands the only implementation is an executor's native one, so criterion 5 refuses wherever criterion 4 is not met. With `e2`, the engine-provided form makes the refusal rare.
- On the registered executor the draft's probes are evidence for conformance cases 1, 3 and 5, for case 2 on reads only, and for case 4 with children kept in the foreground. A flag stays false until its probe is recorded (EXI-B25); the cases not yet probed are listed in the draft's open questions.
- The engine reads tokens and turns from a field that leaves children out, and stops applying the step's time limit after a first result: both are inside criteria 2 and 3.
- No judge session starts a child (GRD-B2 stands). A judge's gain is a reading before the gate (`q6`) or the engine's judged fan-out (`e2`).

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The engine-provided form and the judged fan-out (`e2`); any package's use (`q6`, `e3`); children that write; nesting.

Likely files: `contracts.py`, `executors/capabilities.py`, `executors/claude.py`, `executors/session.py`, `executors/launcher.py`, `run/guard.py`, `run/tool_access.py`, `improve/digest.py`, `settings.py`, `executor-interface.spec.md`, `contracts.spec.md`, `executor-claude-code.spec.md`; tests; the version files and one change note.

Must not run beside: a request that edits `executors/` or the executor specs (the landing of #86; `i211a`), `contracts.py` or `contracts.spec.md` (`q1`, `q2`, `q3`, `q4`), `settings.py` (`g1`, `f9`, `i208b`), `run/guard.py` (`i303`), `improve/digest.py` (`m5`, `m6`). May run beside a package-only run. Expected lane: standard. If triage finds it too large, split before launch (rule 16): `e1a` the declaration, the refusal and the flags (criteria 1 and 5), `e1b` the guarantees and the conformance cases on one executor (criteria 2 to 4).

Order: slot 1, after `h3`.
