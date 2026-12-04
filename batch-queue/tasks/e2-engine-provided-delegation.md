The engine provides delegation itself, by one granted call inside a session and by a judged fan-out before a gate, so every executor has it (issue: #428)

DRAFT (2026-12-04): not launched until its open questions are answered. ENGINE (generic), `plugins/tempergraph`. Owner decision of 2026-12-04: D2 (the engine-provided form follows the capability in the executor interface, `e1`). Source: `drafts/subagents-in-steps-and-judges.md` (request R2; "The polyfill", forms (a) and (b)). It starts when `e1` has landed.

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is ENGINE: every criterion is stated for any workflow (a unit, a gate, a check, a judge, a criterion, an artifact, a map, a route, an executor) and is proven with an engine fixture workflow that names no real workflow; a package applies the result under names of its own. Owned by the accepted record `the-engine-names-no-workflow` and `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7); the engine suite already scans the engine's source for the names that found packages declare (EWB-B3 to EWB-B5, `tests/test_engine_workflow_boundary.py`). The evidence below was measured in one workflow and is marked "Example (one workflow)"; none of its names may reach engine source, an engine spec's behaviour, an engine skill or an engine test.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: the caller rule (an engine session calls no mutating verb but the granted one, `caller-provenance.spec.md`), EXI-B23 (one launch site), CHK-B17 (the check preview, the only granted command today), GRD-B1 to GRD-B13 (a judge's views and reach), MAP-B11, and "a gate has one judge session" (record `new-node-kinds-keep-the-gated-unit`, status `proposed`).

## Open questions

1. May a gate's judgement be given by several judge-shaped readers that the engine starts and joins into one verdict, in the engine's general form? The draft keeps one verdict and starts no child from a judge's session (GRD-B2 stands). Recommended: state it after `q6` has shown, with a package's map, what an item should hold; until then criterion 5 waits.
2. May children of the engine-provided form write in a first version (a tree of its own for each, joined as a concurrent map's writers are), or are they read-only until a use needs writing? Recommended: read-only.
3. What is the calling tool's own time limit on each executor for the call that waits for children? Known: 600 s where the engine owns the tool loop.

## Measured

`drafts/subagents-in-steps-and-judges.md`, findings F9, F14 and F15:

- Every executor can run one declared command; only one has a native form with evidence behind it, and that evidence is partial.
- The engine already grants a session one engine command by ticket (the check preview): random, bound to thread, unit, item and attempt, granted with no shell declared, limited per attempt, one record per call.
- Fan-out exists for steps as a concurrent map; a gate has one judge session and there is no join of verdicts.

## Acceptance criteria (draft)

1. A session of a unit that declares delegation can ask the engine, by one granted call, to run a list of tasks as child workers of declared kinds, on any executor that can run one declared command or tool, with no shell declared.
2. The children run at the same time up to the declared bound, each as a recorded session of the engine with its own budget reservation, and the parent learns each child's state and where its result is within the time limit of the calling tool.
3. A call that names an undeclared kind, passes a bound or would pass the cost cap is refused with the reason and starts nothing.
4. A parent that ends, is stopped or times out leaves no child running, and each such child is recorded with how it ended.
5. Fan-out whose parts are known before a session starts, a gate's judgement by requirement included, runs as items the engine starts and joins, and a gate still gives one verdict (open question 1).

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives an engine fixture workflow that names no real workflow through `start` and `resume` with a scripted check and judge (never a record written by hand), nothing in the engine names a workflow, a unit, a criterion or an artifact of a package, and the engine suite files named below, `ruff` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_map_concurrent.py tests/test_preflight.py tests/test_guard_facts.py tests/test_commands_left_to_the_gate.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `check-contract-and-command-runs.spec.md` (CHK-B17), `caller-provenance.spec.md` (the `engine_session_caller` refusal), `executor-interface.spec.md` (EXI-B23), `budgets-and-failures.spec.md` (BUD-B12 to BUD-B15), `map-unit.spec.md` (MAP-B9 to MAP-B12), `council-unit.spec.md`, `independence-guard.spec.md`, `tool-host.spec.md`, `workspace-and-concurrency.spec.md`; `run/selfcheck.py`. Discovery may choose otherwise and says why.

- The granted call in the shape of the check preview, with two verbs under one ticket (start and return at once; wait up to a stated time and report which children ended), because tool time limits differ by executor. Results are files the engine writes where the parent may read, one line of state per child on the call's output.
- Where the engine owns the tool loop, the same contract as an engine tool and not a command.
- The caller rule gets this ticket verb as its second exception.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

A native form (`e1`); any package's use (`e3`); children that write and nesting (open question 2).

Likely files: `run/selfcheck.py` or a module beside it, `run/nodes.py`, `run/reserve.py`, `run/mapping.py`, `executors/launcher.py`, `provenance.py`, `check-contract-and-command-runs.spec.md`, `caller-provenance.spec.md`, `map-unit.spec.md`, a new spec; tests; the version files and one change note.

Must not run beside: a request that edits `run/nodes.py` (`q3`, `i287`, `i303`, `i295a`, `i295b`), `run/mapping.py` or `map-unit.spec.md` (`m2` on its engine route), `executors/` (`e1`, the landing of #86), `caller-provenance.spec.md`. Expected lane: standard; two runs are likely (the granted call; the judged fan-out), so it is split before launch (rule 16) once the questions are answered.

Order: slot 1, after `e1`.
