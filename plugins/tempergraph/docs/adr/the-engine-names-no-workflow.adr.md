# The engine names no workflow, and takes a workflow's request as a general capability

| | |
|---|---|
| Status | accepted |
| Date | 2026-11-21 |
| Authors | Claude (build session for the owner) |
| Supersedes | — |

## Context

OVR-B10 says the engine core never names a workflow. Building the first real workflow packages showed where that rule was thinner than it read:

- The source scan and the skill scans compared against a typed list of names. The list was already wrong: it missed one example and named a workflow that does not exist.
- The engine's test suite named the packages it loaded, and held one example's own scenarios.
- The engine's live-check list held one workflow's rows.
- Building a workflow package produces requests to the engine: a missing capability, a fix, an extension. Nothing said in what form such a request may land. The risk is an engine that grows a branch per workflow and stops being usable for the next one.
- The rule spoke of names, and only its scans and this record held it. A package's setting name then reached the engine's command line and status document, and no rule that a run reads said it could not: a run finds its rules through the capability list, which indexes specs and no decision record.

The owner's rulings: on 2026-11-21, workflows may ask for engine changes, extensions and fixes, and the engine still knows nothing about any specific workflow; on 2026-11-30, the boundary is an engine spec with behaviours and criteria of its own, and a test fails when the engine's source holds a setting name that a package declares.

## Current state

- The contract is one line, OVR-B10 in [overview.spec.md](../specs/overview.spec.md), which names [engine-workflow-boundary.spec.md](../specs/engine-workflow-boundary.spec.md) as its owner.
- That spec states what the engine may know of a package (EWB-B1), the identifiers it holds none of (EWB-B2), the checks (EWB-B3 to EWB-B5) and the approaches the engine follows and avoids (EWB-B6, EWB-B7), and its open questions list the kinds of identifier that no test checks yet.
- The suite finds the packages of the repository by `plugins/*/tempergraph.json` and loads each one (`plugins/tempergraph/engine/tests/test_workflow_packages.py`).
- The scan for package and workflow names reads the names from the packages found, never from a typed list (`plugins/tempergraph/engine/tests/conftest.py`, `workflow_names`).
- A run finds the spec that owns a rule through the capability list, which holds one entry for each spec and none for a decision record (CAPL-B1).

## Forces

- C1 (constraint): A workflow may ask for an engine change, an extension or a fix. Source: the owner's ruling of 2026-11-21, in Context
- C2 (constraint): The engine's suite finds packages and loads them, and names none. Source: `plugins/tempergraph/engine/tests/test_workflow_packages.py`
- C3 (constraint): A run reads the rules it must follow from specs. Source: CAPL-B1
- F1: The engine stays usable by the next workflow
- F2: A request costs little thought to make
- F3: What real workflows find lacking reaches the engine

## Options considered

### A request lands only as a general capability, and its rules are an engine spec (chosen)

How it works: a package states its need in its own docs; the engine takes the need as a mechanism that reads declarations, stated without the workflow as behaviours and criteria of [engine-workflow-boundary.spec.md](../specs/engine-workflow-boundary.spec.md) and proved on a fixture workflow; this record keeps the reasons.
For: the next workflow can use it (F1), the limits real workflows find reach the engine (F3), and a run reads the rule (C3). Against: a request must be generalised first (F2).

### A request lands only as a general capability, and its rules stay in this record

How it works: the rules stay here as numbered points, with a one-line contract in the overview and a name scan as a criterion of the workflow-model spec.
For: no new spec (F2). Against: breaks C3, because a run does not read a record, and the rule stayed at names.

### Workflow-specific hooks inside the engine, behind a name check

How it works: the engine tests the name of the workflow and runs a branch written for it.
For: the quickest way to serve the first workflow (F2). Against: every workflow adds a branch (F1), and the engine can no longer be tested without the workflows (breaks C2).

### Freeze the engine, and let workflows work around every limit

How it works: the engine takes no request, and each package carries its own workaround.
For: the engine stays small. Against: breaks C1, and the limits found by real workflows never reach the engine (F3).

## Decision

We will keep every workflow outside the engine and let a workflow's request into the engine only as a capability any workflow can use. The rules of that boundary are behaviours and criteria of [engine-workflow-boundary.spec.md](../specs/engine-workflow-boundary.spec.md), and this record keeps the reasons. A package states what it needs or works around in its own docs first (its README's limits, its specs or a decision record), in its own words; the engine change is then stated without the workflow, and the package uses it through `tempergraph.api`, its manifests or its settings, like any other package.

Three rules of this decision are stated by no spec and stay here: no row of an engine plan names a workflow package or its workflow; a package's live checks are listed in its own `docs/plans/`, and the engine's list holds one row for every package's own list; an engine spec may use a workflow as an illustration in a scenario, and no behaviour or acceptance criterion holds only for a named workflow.

## Decision rationale

- C1: met. A request is taken, as a general capability.
- C2: met. The suite finds packages and names none; EWB-B3 states it.
- C3: met. The rules are in a spec that the capability list indexes.
- F1: met. A mechanism that reads declarations serves the next workflow (EWB-B6), and a need only one workflow could use stays in its package (EWB-B7).
- F2: given up in part. A request must be generalised before it lands, which costs a little thought; that cost is the price of F1.
- F3: met. A limit found by a workflow becomes a capability for all of them.

## Consequences

- A run that edits the engine meets the rule in a spec it finds in the capability list, and a failing check stops a package's setting name from entering the engine's source (EWB-B4).
- `plugins/tempergraph/engine/tests/test_workflow_packages.py` finds, loads and tests every package, and what one workflow does on its own paths is tested in that package's `tests/` (TST-B14).
- A request already taken as a general capability: a step's claim about an earlier step is judged by a session of its own, and the capability names no workflow (JDG-B9).
- A request costs a little more thought, because it must be generalised first (F2).
- A package that declares a name the engine's source also uses must rename it, because the check fails (EWB-B2).
- Limits a package has found and the engine has not answered stay listed in the package's README until an engine change, stated generally, removes them.

## Risks

- A kind of identifier with no check lets a package's identifier into the engine unnoticed. Limited by: the open questions of the spec name each such kind with its place and its issue. Noticed by: a run or a review that reads the spec, and the suite for names and setting names (EWB-AC2, EWB-AC3).
- A package declares a name that the engine's source uses for its own purpose, and the suite fails although nothing was copied. Limited by: the failure names the file, the line and the setting, so the package can rename its setting. Noticed by: the failing check (EWB-AC3).

## Assumptions

- A1: A run reads the capability list before it decides where a rule goes. Check: the triage notes and hand-offs of recent runs cite specs and no decision record. If wrong: the rules go unread in the spec too, and a breach is found only at review.
- A2: Five kinds of identifier cover what a package declares. Check: compare PKG-B13 and PKG-B17 with the kinds of EWB-B2. If wrong: a kind outside the five enters the engine unchecked.

## Revisit when

Issue #308 is closed
Issue #309 is closed
Issue #310 is closed
Issue #311 is closed
A run finds in the engine's source an identifier that a package declares while the suite passes
