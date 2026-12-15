# Triage: e2a

## Task

`batch-queue/tasks/e2a-a-gate-runs-read-only-sessions-between-its-check-and-its-judge.md` (issue #428, owner question Q55): an engine capability, stated for any workflow. A gate may declare read-only sessions, one per item, that run after its check passed and before its judge and hand their results to the judge as evidence.

## Acceptance criteria

1. A gate may declare read-only sessions of a kind that any executor can run: one per declared item, the items read from a published value as a map's are (a bound, refused before any session when the list cannot be read, repeats an id or is too long), each with its own budget and time limit. They run after the gate's check passed and before its judge; a gate that declares none is byte for byte as on the base: its judge prompt, digests, run-log records, state and ledger rows, proven by an existing test unchanged. The report states the declaration's name and the heading under which a judge receives the results, as the paused run needs them to resume.
2. A reader has no write tool and the tool rules of a judge's view set ([GRD](independence-guard.spec.md)); a call outside them discards that reader's result and lists its item as not read. Each result reaches the judge in its evidence, marked as what a reader session reported (data, not instruction), with the item it read; the judge's prompt names every item not read. A reader that failed or timed out neither passes nor fails the gate; the gate's verdict is the judge's alone.
3. Each reader is a recorded session with its own cost, tokens, time and outcome, and the sum is in the unit's cost, in the run's cost and in the cost cap's count; a drained run or a resume after the readers ended starts no finished reader again for that attempt. The spec does not say how readers are scheduled; what is observable is that every reader has ended, with a result or a reason, before the judge's session starts.
4. A failed CHECK returns to the unit's step as today and starts no reader; the unit keeps its self-check and its criteria set; a retry of the step after a judgement reads again. MUST-FAIL with scripted check and judge through `start` and `resume`: a fixture gate with three items, one of which times out, hands the judge two results and the name of the third; a failed check starts none.

## Intent

- Goal: a gate's judge grades from files it was actually shown, so a judge no longer returns PARTIAL only because it did not open the files its grades rest on, and the paused run `q6a` can resume on the capability.
- In scope: a gate-level declaration of read-only reader sessions, one per item; item list reading with the map's bounds; per-reader budget and time limit; the result block in the judge's evidence; items not read named in the judge's prompt; cost and recording of readers; resume without re-running finished readers; a new spec `gate-readers.spec.md`; one change note in `0.12.1.json`; an engine fixture proof that names no workflow.
- Out of scope: children that write; a call a step makes to start children; a native form of delegation (`e1`); any package's use of readers (`q6a` resumes after this lands); a reader's grade as a verdict; a fifth node or a second verdict per gate; a judge starting a subagent (GRD-B2 stands).
- Assumptions:
  - A1: the decision record `new-node-kinds-keep-the-gated-unit` still holds: readers run inside the gate's existing nodes, give no verdict, and add no node. If wrong: the compiler and unit-kind specs change and the owner must be asked (the task says to stop).
  - A2: a reader's view set is derived as a judge's is (GRD-B1), with write views removed entirely. If wrong: the tool rules of GRD change and GRD-B1 is edited.
  - A3: a gate that declares no readers is unchanged because the declaration is optional and the new block is rendered only when readers ran. If wrong: existing digests change and the base tests fail.
  - A4: the changed existing tests are only ones that pin the list of keys a gate may declare. If wrong: an assertion changes and is a finding.

## Existing documents

- `plugins/tempergraph/docs/specs/independence-guard.spec.md`: GRD-B1 derives a judge's view set, GRD-B2 discards a judgement on a call outside it (a subagent included); nothing about a reader session.
- `plugins/tempergraph/docs/specs/map-unit.spec.md`: MAP-B7 to MAP-B10, MAP-B19, MAP-B20 state item lists, bounds, refusal before any item starts, item budgets and concurrency, for a map only.
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` and `plugins/tempergraph/docs/specs/gate-and-human.spec.md`: a gate has one judge and one verdict; both are near the 30,720-byte limit, so a pointer line at most.
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B14 gives the judge a check's evidence as taken; says nothing of sessions between check and judge.
- `plugins/tempergraph/docs/adr/new-node-kinds-keep-the-gated-unit.adr.md`: a kind changes only what runs inside the unit's four nodes; one verdict path. The base holds it and nothing replaces it. No criterion contradicts it (a reader gives no verdict, and no node is added), so no owner decision is needed.
- `plugins/tempergraph/docs/specs/observability-and-cost.spec.md`: unit, run and cost-cap totals (readers' cost must join them).
- No spec named `gate-readers` exists; no research note covers readers.

## Architectural behaviours

- EWB-B2: meets. The declaration and its heading live in the engine as generic names and no workflow identifier is held.
- EWB-B6: meets. The need of a paused workflow becomes a mechanism any workflow can use, proven with an engine fixture.
- EWB-B7: meets. The need is not specific to one workflow: any gate may use readers.

## Uncertainties

- U1 names: the name of the declaration and the heading under which the judge receives results are not given, and the paused run depends on them. Shapes the spec's behaviours and the report. Route: code
- U2 limits: the default and the bounds of a reader's budget, time limit and item count, and of one result's size, are not given (the judge's evidence cut is 4,000 characters today). Shapes the declaration's validation behaviours. Route: code
- U3 life cycle: which attempt "that attempt" means for a finished reader after a drain or a resume, and what a retry after a judgement reads again (all items or only unread ones). Shapes the resume and retry behaviours. Route: code
- U4 data: what a reader is asked and what a result is (the files the engine writes, where they live, how an item's text reaches the reader). Shapes the evidence behaviours. Route: docs
- U5 failures: when every reader fails or times out, whether the judge still runs and what its prompt then says; and how a reader with an outside call differs from one that timed out in the record. Shapes the failure behaviours. Route: docs
- U6 existing behaviour: how a reader's view set is derived when the gate has no step calls to derive from (a reader reads before the judge, GRD-B1 derives from the step's calls). Shapes how the tool rules are stated. Route: code
- U7 dependencies: whether the check's reuse of command runs and the self-check are affected when readers run between check and judge ("the step loses its self-check" in the paused run). Shapes the claim that the unit keeps its self-check. Route: code
- U8 terms: "a kind that any executor can run" and "scheduled" are not defined; whether the readers run sequentially or concurrently is left open by criterion 3. Detail the plan can settle. Route: plan
- U9 side effects: the calibration seeds and judge criteria set keyed by unit name must stay unchanged; which existing tests pin them. Detail the plan can settle. Route: plan

## Gaps

- G1 spec gap: a gate's read-only readers (declaration, item list, order before the judge, result evidence, not-read items, failure neutrality, recording, resume). Owner: a new spec `plugins/tempergraph/docs/specs/gate-readers.spec.md` (the task names it); searched the capability list and `plugins/tempergraph/docs/specs/` for "reader", "read-only session", "between check and judge": nothing. Findable
- G2 spec update: a reader's tool rules as a judge's view set. Owner: `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B1, GRD-B2) states a judge's views only; a pointer line at most, the rule is stated in the new spec. Findable
- G3 spec update: readers' cost and tokens counted in unit, run and cost-cap totals. Owner: `plugins/tempergraph/docs/specs/observability-and-cost.spec.md`; searched for "reader": nothing. Findable
- G4 existing behaviour: the judge's evidence rendering (check result and evidence cut to 4,000 characters, labelled as the engine's own run), found in `run/judging.py` `render_judge`; no spec states the layout. Owner: `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (pointer line only, near its limit). Findable
- G5 existing behaviour: reading a published value as a list of items with a bound and refusal before any session, today only for a map, in `run/mapping.py`. Owner: `plugins/tempergraph/docs/specs/map-unit.spec.md` (MAP-B7, MAP-B8 state it for a map only); the new spec cites them. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
