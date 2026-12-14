# Triage: h2e

## Task

`batch-queue/tasks/h2e-a-repeated-block-pauses-once-and-a-judge-can-say-a-criterion-cannot-be-met.md` (issue #402; engine slice `h2e` of `h2a2`): a repeated block on one criterion pauses once and says so, a judge can say a criterion cannot be met as written (a pause, never a change), and nothing inside a run can change a criterion.

## Acceptance criteria

1. When a gate blocks on a criterion that an earlier visit of the same thread also ended blocked on, the run is not sent back for it again by itself: it pauses once, and the pause (payload, stop document, `status --detail`) says it is a repeat and names the criterion, the visits that blocked on it and what they cost. Only a block on that criterion counts. Fixtures: a visit that paused for another reason adds nothing; a criterion that passed later is forgotten; a visit's own retries are spent as before; after a person's answer the next block on it pauses again.
2. A judge can say of a criterion that it cannot be met as written, with the fact that prevents it. The statement pauses the run and shows the criterion, the fact and the question in the pause, the stop document and `status --detail`. It is never a pass and never a trip back and changes nothing: the criterion is graded as before. It is a mark of its own; the gap flag and JDG-B26 stay.
3. Nothing inside a run can change what a criterion says or whether it is graded. In a fixture, a step session, a judge, an independent reader step and the engine acting alone (retry, trip back, re-open) each try to record or apply an adjustment by every way the fixture gives them; the thread ends with every criterion as stated and no adjustment on its records. The answers `proceed`, `retry`, `back`, `rewind`, `stop` change no criterion.

## Intent

- Goal: runs stop burning budget on a criterion that keeps blocking (111.57 USD over three stopped runs), and a run can only flag that a criterion looks unreachable, with the reason, and pause; changing a criterion is done outside the run by a person or an orchestrating agent, never by the run.
- In scope: a per-criterion count of blocks over the visits of a thread and the single repeat pause with its payload, stop document and `status --detail` lines; a judge's "cannot be met as written" mark with its statement and its pause; the absence of any in-run way to change a criterion, proved by fixtures; specs in their byte budgets; one changelog note in `0.12.0.json`; a new decision record beside the accepted one only if it weakens nothing.
- Out of scope: a changed task continued as a new thread and a left-out criterion in the outcome record (`h2c`); the package half (`h2p`); what a lasting ruling does (Q60, `u1`); the gap flag and JDG-B26 (they stay); #413; #450; how an agent verifies a reason (operate skill); any name of a workflow, unit or criterion in the engine.
- Assumptions:
  - A1: "visit" means one pass of a gate over a unit within a thread, and "blocked on a criterion" is read from the judgement and check records of that visit. If wrong: the count is taken from the wrong records and the behaviours are rewritten.
  - A2: the first block on a criterion keeps today's behaviour (trip back within `loop_budget`); the repeat pause applies from the second visit that ends blocked on it. If wrong: the repeat rule changes the first trip back too.
  - A3: the mark of criterion 2 is a field beside `gap` in the judgement record, with a statement kept like `gap_statement` (the task's non-binding design). If wrong: the record shape and JDG specs are written differently.
  - A4: no spec is marked `Kind: architecture` (the capability list has no such mark), so no architectural row applies. If wrong: conflicts rows and owner decisions are added.
  - A5: criterion 3 strengthens `overrides-never-change-what-verifies-the-work` and does not conflict with it; a lasting ruling given through `resume` is not an adjustment. If wrong: owner decision on the record.

## Existing documents

- `plugins/tempergraph/docs/specs/gate-and-human.spec.md`: HUM-B15 to B17 (trips back and loop budget), HUM-B12 decisions, HUM-B8 budget pauses, HUM-B22 pause blockers; no per-criterion repeat across visits
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`: JDG-B13 verdict, JDG-B25 marks of blockers, JDG-B26 to B28 the gap flag and its statement; no mark for "cannot be met as written"
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: BUD-B8 counters, BUD-B16 same check failure twice (within a visit)
- `plugins/tempergraph/docs/specs/stop-document.spec.md` and the `stop-document-*` specs: the stop document, including the gap statement
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` and `plugins/tempergraph/docs/adr/overrides-never-change-what-verifies-the-work.adr.md` (accepted): criteria are not settings; changing the verification surface is a workflow change
- `plugins/tempergraph/docs/specs/reruns-and-feedback.spec.md` (RRN-B14, B15, B17) and record `feedback-can-be-a-lasting-ruling`: rulings stay as built
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B14 to B22), `engine-cli.spec.md` (CLI-B30), `run-outcome.spec.md` (OUT-B2, B18), `worktree-mode.spec.md`: touched by the task's list
- `plugins/tempergraph/docs/specs/repeat-classes.spec.md`: repeat classes of friction findings; related but about the improvement loop, not the run's pause

## Uncertainties

- U1 terms: what is "a criterion" across visits (its id alone, or id plus unit, gate and item of a map)? Shapes which blocks count as the same criterion. Route: code
- U2 existing behaviour: how does the new pause interact with `loop_budget`, `on_budget_spent: ask|stop` and HUM-B17 (a block repeated within the budget now pauses instead of going back; existing tests pin the spent-budget pause)? Shapes HUM-B15 to B17 and which tests change. Route: code
- U3 data: which records give "the visits that blocked on it and what they cost" (judgement, check and usage records) and how a visit's own retries are told apart? Shapes the repeat pause payload. Route: code
- U4 names: the name and fields of the new mark and its statement in the judgement record, answer format and pause payload. Shapes JDG behaviours; the task leaves it to the design. Route: code
- U5 failures: what does a pause do under conversation `never`, a run with no person, or `on_budget_spent: stop` (exit 3 or exit 5)? Shapes the repeat and mark pauses. Route: code
- U6 life cycle: "after a person's answer the next block on it pauses again" — does every answer (`retry`, `back`, `proceed`) reset the count, and does a pass later forget across a `rewind`? Shapes the count's reset rule. Route: code
- U7 limits: "every way the fixture gives them" in criterion 3 is not a list; two readers could enumerate different ways. Shapes the test and which entry points the spec names. Route: code
- U8 existing behaviour: does a judge's mark pause when the same criterion also blocks the gate under a trip back (priority between the repeat pause, the mark and `unresolved_gap`)? Shapes ordering behaviours. Route: code
- U9 names: the wording of the pause reason and the `status --detail` lines. Detail settled in the plan. Route: plan

## Gaps

- G1 spec update: a block that repeats on one criterion over the visits of a thread pauses once, with its payload. Owner: `gate-and-human.spec.md` (HUM-B15 to B17 say a gate goes back until the loop budget is spent). Searched specs for "repeat", "same criterion", "earlier visit": only BUD-B16 (a check within one visit) and `repeat-classes.spec.md` (friction classes). Findable
- G2 spec gap: a judge's statement that a criterion cannot be met as written, as a mark of its own. Owner: `judge-and-verdict.spec.md` (JDG-B26 to B28 hold the gap flag only). Searched `docs/specs/` for "cannot be met", "unreachable", "as written": nothing. Findable
- G3 spec update: the pause, stop document and `status --detail` show the repeat and the mark. Owner: `stop-document.spec.md` with `gate-and-human.spec.md` for the payload (HUM-B22). Searched for "gap_statement" and "repeat" in the stop document specs: only the gap statement. Findable
- G4 existing behaviour: no in-run actor can change a criterion or whether it is graded. Owner: `run-settings-and-overrides.spec.md` (criteria are not settings; refusal `not_a_setting`). Searched specs and code for "adjust", "adjustment", "criterion" with "change": no spec states that a step session, judge, reader step or the engine's retry, trip back or re-open cannot change a criterion. Findable
- G5 decision needed: a record beside `overrides-never-change-what-verifies-the-work` that states a run only flags and an adjustment is made outside it. Owner: `docs/adr/` (new record, pointer line in each). Searched `docs/adr/` for "adjust": nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
