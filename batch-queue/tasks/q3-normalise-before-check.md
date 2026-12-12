A gate may declare a normalising step that repairs declared kinds of pure form in an artifact before the check runs, records what it changed and never changes meaning (issue: #423)

Ready (2026-12-04). ENGINE (generic), `plugins/tempergraph`. Owner decision of 2026-12-04: G1 (a check may be preceded by a recorded normalising step that repairs pure form in place; the check stays one that writes no state).

Note of 2026-12-12 (start of the run): trunk is `cbc780f08`, engine 0.12.0 unreleased. Since this request was written the engine gained "not decided" check results, judge remarks, the unopened-place rule, stored results that survive named paths, and the map fix; facts under "Measured" are measured again at discovery on the base, and line numbers have moved. Seen again on 2026-12-10 to 2026-12-12, each costing an operator's answer or several paid attempts: a plan table's rows written with six cells where the header has seven, so a completed mark was read as missing (three attempts, then a pause); a test that carried its spec id and not the task's criterion mark (a repeated check failure, then a pause); a report row that named no test. These are the kind of pure form the request is about; whether each is a declared kind of repair is for the plan to state. The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` with a human `line` of at most 25 words, a `group` and a `kind` the version check accepts; its id is assigned at merge. A change to an existing assertion is listed in the report with its reason.

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is ENGINE: every criterion is stated for any workflow (a unit, a gate, a check, a judge, a criterion, an artifact, a map, a route, an executor) and is proven with an engine fixture workflow that names no real workflow; a package applies the result under names of its own. Owned by the accepted record `the-engine-names-no-workflow` and `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7); the engine suite already scans the engine's source for the names that found packages declare (EWB-B3 to EWB-B5, `tests/test_engine_workflow_boundary.py`). The evidence below was measured in one workflow and is marked "Example (one workflow)"; none of its names may reach engine source, an engine spec's behaviour, an engine skill or an engine test.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: a gate's check is "a model-free callable that writes no state" (`contracts.spec.md`, the gate's fields; `check-contract-and-command-runs.spec.md`, Purpose: no write to run state, the same answer for the same workspace). The decision keeps that: the repair is a step of its own before the check.

## Measured

Example (one workflow), 69 threads (`drafts/gate-design-evidence.md`, section 2.3):

- 112 of 223 check fires changed nothing of what the artifact says; their retries cost 35.59 USD of 78.79 USD.
- In about 10 fires the check's message held the exact text of the fix (a line to add; a declared value the check had computed), and a model session was started to type it: 0.2 USD at a small step, 2.6 to 6.3 USD at the largest.
- 47 form-only fires were a mark, a prefix word or a literal label in prose.
- One package already runs a program after the session and before its gate (its record `a-removal-runs-after-the-session-and-before-its-gate`); nothing in the engine says what such a program may change, and none records what it changed.

## Acceptance criteria

1. A gate may declare a normalising step that runs after the unit's session and before the gate's check. A workflow declares which kinds of repair it makes; a gate that declares none behaves as today.
2. A repair changes form only and never meaning: it is limited to the kinds the workflow declared, and a change outside them is not applied and is reported as a finding.
3. Each run of the normalising step records what it changed (the artifact, the place, the kind), a second run on its own result changes nothing, and the check, the judge and every later unit read the same repaired artifact.
4. The check then judges the fact on the repaired artifact and still writes no state; what was not repaired stays a finding of the check; no model session is started for a form that was repaired.
5. The step's own preview of its check reports what would be repaired and changes nothing, and the number of repairs per declared kind is visible for a thread and over a period of runs.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives an engine fixture workflow that names no real workflow through `start` and `resume` with a scripted check and judge (never a record written by hand), nothing in the engine names a workflow, a unit, a criterion or an artifact of a package, and the engine suite files named below, `ruff` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_gate_back.py tests/test_check_repeat.py tests/test_commands_left_to_the_gate.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `contracts.spec.md` (the gate's and the step's fields; a step's `after` programs), `check-contract-and-command-runs.spec.md` (Purpose, CHK-B14, CHK-B17, CHK-B7, CHK-AC6), `session-contract.spec.md`, `script-units-and-hybrid-steps.spec.md`, `workspace-and-concurrency.spec.md` (writers in a concurrent map), OVR-B7 ("pure"); records `a-step-previews-its-own-check-in-the-attempt`, `checks-get-a-context-and-an-engine-command-runner` (both `proposed`). Discovery may choose otherwise and says why.

- The engine already runs a step's declared `after` programs between the session and the gate. Discovery says whether a normalising step is a declared kind of such a program with three added guarantees (declared kinds, a record, idempotence), or a field of the gate. Either serves the criteria.
- "Never changes meaning" has to be something a program can hold. One shape: the workflow declares each kind with a pure function from the artifact to the artifact and a function that extracts what the check and the judge read; the engine refuses a repair after which that extract differs. Another: a fixed list of engine kinds (whitespace, a label's letter case, an equivalent spelling of a path, a line whose exact text is given).
- The repair is part of the attempt's work: it is committed where the step's work is committed, so a resume, a rerun and the judge's changed-paths view see it.
- A check may hand the normalising step nothing: the check stays pure and does not return a patch (the option the owner did not choose).

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Which repairs any package declares (`q5` for one workflow); a result that is not decided (`q2`); levels on a check's findings beyond what exists.

Likely files: `contracts.py`, `run/nodes.py`, `run/gate.py`, `run/selfcheck.py`, `run/events.py`, `contracts.spec.md`, `check-contract-and-command-runs.spec.md`, a report that counts repairs; tests; the version files and one change note.

Must not run beside: a request that edits `run/gate.py` (`g1`, `h2a`, `m7`, `q2`, `r3-suite-reuse`, `a2`, `i287`), `run/nodes.py` (`i287`, `i303`, `i295a`, `i295b`, `e2`), `contracts.py`, `contracts.spec.md` or `check-contract-and-command-runs.spec.md` (`q1`, `q2`, `q4`, `e1`). May run beside a package-only run and a loop reporting request that edits none of these. Expected lane: standard.

After it lands: none of its own; the package request that declares repairs states the form-only fires before and after.

Order: slot 1, after `q4`.
