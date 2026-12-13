# A run only flags that a criterion cannot be met, and a change to a criterion is made outside the run

Stands beside [`overrides-never-change-what-verifies-the-work`](overrides-never-change-what-verifies-the-work.adr.md), which decides that no override changes what verifies the work; this record decides the same for a run's own sessions, the engine acting alone and a person's answer at a pause, and decides where a change to a criterion is made.

Stands beside [`a-thread-continues-another-from-an-adjustment-given-at-its-start`](a-thread-continues-another-from-an-adjustment-given-at-its-start.adr.md), which builds the continuing of an adjusted task as a new run that this record leaves out.

## Context

The accepted record keeps criteria out of the settings an operator may override and says nothing of a run's own parts, which could be given a way to change a criterion: a decision at a pause that later gates are graded by, a judge's proposal that the engine applies after a sign-off, a step's request to leave one out. Each would let a run pass a gate its workflow would fail. The owner decided on 2026-12-05 that a run may only flag that a criterion cannot be met, with the fact that prevents it, and pause, and that a person or an orchestrating agent outside the run verifies the fact and adjusts the task (`batch-queue/tasks/h2e-a-repeated-block-pauses-once-and-a-judge-can-say-a-criterion-cannot-be-met.md`, which also gives the cost of three stops at a repeated block, 111.57 USD). This record does not replace the accepted one and weakens nothing it states. The rules are in [`criteria-stay-as-stated.spec.md`](../specs/criteria-stay-as-stated.spec.md), [`criterion-cannot-be-met.spec.md`](../specs/criterion-cannot-be-met.spec.md) and [`repeated-block-pause.spec.md`](../specs/repeated-block-pause.spec.md).

## Current state

- The accepted record refuses an override of criteria, checks, a judge, flow, back targets or prompts with `not_a_setting` ([`overrides-never-change-what-verifies-the-work.adr.md`](overrides-never-change-what-verifies-the-work.adr.md); RST-B5 and RST-B32 in `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`; `settings.py` lines 286-288 and 360-361 under `plugins/tempergraph/engine/src/tempergraph/`).
- A gate's criteria are frozen values read from the content a thread holds (`contracts.py` lines 91-110 and 188-203, same source folder; TPC-B2 in `plugins/tempergraph/docs/specs/thread-package-content.spec.md`).
- The engine copies a gate's criteria for one attempt only, to show a judge the selected ones or an upstream claim's own (`run/nodes.py` lines 2257-2261 and `run/judging.py` line 135, same source folder; CSL-B4 in `plugins/tempergraph/docs/specs/criterion-selection.spec.md`).
- A person's `proceed`, `retry`, `back`, `rewind` and `stop` set routes, counters, visits and feedback and no criterion (`run/gate.py` lines 704-780, same source folder; HUM-B12 in `plugins/tempergraph/docs/specs/gate-and-human.spec.md`).
- A gate sends the run back until its loop budget is spent and keeps no memory of which criterion blocked in an earlier visit (`run/gate.py` lines 492-509; HUM-B17 in the gate spec), and a judge has no way to say that a criterion cannot be met (JDG-B26 to JDG-B28 in `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`).
- No spec says that a part of a run cannot change a criterion (a search of `plugins/tempergraph/docs/specs` for "adjust" finds none).

## Forces

- C1 (constraint): No override changes what verifies the work. Source: [`overrides-never-change-what-verifies-the-work.adr.md`](overrides-never-change-what-verifies-the-work.adr.md)
- C2 (constraint): A run may only flag that a criterion cannot be met, with the fact that prevents it, and pause; it never records, proposes into effect or applies a change to a criterion. Source: the owner's decision of 2026-12-05 in `batch-queue/tasks/h2e-a-repeated-block-pauses-once-and-a-judge-can-say-a-criterion-cannot-be-met.md`
- C3 (constraint): The engine names no workflow, unit or criterion of a package. Source: EWB in `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`
- C4 (constraint): The body of an accepted record is not edited beyond a pointer line. Source: `.claude/rules/temperspec/decision.rule.md`
- F1: A passed gate means the same on every run
- F2: A criterion that keeps blocking stops costing budget and reaches a person with the reason
- F3: A person or an agent can change the task, with the change recorded outside the run
- F4: Little new machinery

## Options considered

### A. A run only flags, and an adjustment is made outside it

How it works: a run speaks of a criterion only through a judge's statement that it cannot be met as written and a pause when a block on it repeats; no session, no action of the engine and no answer at a pause changes a criterion; a person or an agent verifies the fact and changes the task, and a run on the changed task is another run.
For: C1, C2, C3, C4, F1, F2, F4. Against: F3 (each adjustment costs a new run).

### B. A decision at a pause that later gates are graded by

How it works: a person's answer at a pause records a changed criterion on the thread and every later gate grades by it.
For: F2, F3. Against: breaks C2 (the run applies the change) and gives up F1 (a recorded weakening is still a weakening, as the accepted record says).

### C. A judge's proposal applied after a sign-off

How it works: the judge writes a changed criterion, a person signs it at the pause and the engine applies it for the rest of the thread.
For: F2, F3. Against: breaks C2 (the engine applies what a session wrote) and gives up F1.

### D. Rely on the settings guard alone

How it works: the accepted record stays as it is and the parts of a run get no rule of their own.
For: F4. Against: breaks C2 (nothing forbids a part of a run to change a criterion, and no fixture can prove that none does).

## Decision

We will take option A: a run only flags a criterion it cannot satisfy, through a judge's statement and the pause for a repeated block, and nothing inside a run changes what a criterion says or whether a gate grades it, whether a session, the engine's own retry, trip back or re-open, or a person's answer; a change to a criterion is made outside the run by a person or an agent who has verified the fact.

## Decision rationale

- C1 is met: the accepted record is untouched beyond its pointer line, and this record adds the parts of a run to what it protects.
- C2 is met: the statement and the pause are flags, and no rule lets a part of a run record or apply a change.
- C3 is met: the rules name a criterion, a gate and a pause, no workflow and no unit.
- C4 is met: the accepted record gains one pointer line.
- F1 is met: no record of a thread holds a criterion other than the content's.
- F2 is met by the repeated-block pause and the judge's statement, each a pause with its reason.
- F3 is given up inside the run and met outside it, at the price of a new run for each adjustment.
- F4 is met: an absence needs no stored adjustment, only fixtures that prove it.

## Consequences

A run that meets a criterion it cannot satisfy ends at a pause that names the criterion and the fact, and a person decides. Every adjustment is a change to the task made outside the run, so no record of a thread holds an adjusted criterion. The answers `proceed`, `retry`, `back`, `rewind` and `stop` stay available at the pause and change no criterion. Continuing an adjusted task as a new run is separate work that this record does not build.

## Risks

- A judge flags a criterion that can be met, and a person is paused for nothing. Limited by: the statement changes no grade and the pause asks the person to check the fact. Noticed by: pauses with the reason `cannot_be_met` answered `retry` with the operator reason `judge_error`.
- A person changes the task outside the run and the thread in flight keeps the old criterion. Limited by: a thread keeps its content and `status` shows both versions (TPC-B2, TPC-B3). Noticed by: a row whose `registered_version` differs from its `workflow_version`.

## Assumptions

- A1: A lasting ruling given with `resume` is not an adjustment of a criterion. Check: the owner's answer to the open request on what a lasting ruling does. If wrong: the rule on a person's answer names the exception and this record is revisited.
- A2: A run's parts reach a thread's records only by a session's answer, file, value or claim, by the engine's retry, trip back or re-open, or by a person's answer. Check: a fixture in which each part tries each way (CRS-AC1 to CRS-AC3 in `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`). If wrong: a way the fixture finds is closed by a behaviour of that spec.
- A3: A thread's criteria are fixed from its start by the content it holds. Check: TPC-AC1 in `plugins/tempergraph/docs/specs/thread-package-content.spec.md`. If wrong: CRS-B1 is rewritten for the place the criteria are read from.

## Revisit when

A lasting ruling given with `resume` is allowed to stand in for an adjustment of a criterion
The stops at a repeated block, counted over 10 runs after the change, cost more than the 111.57 USD of the three stops that issue #402 names
