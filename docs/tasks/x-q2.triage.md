# Triage: x-q2

## Task

`batch-queue/tasks/q2-not-decided-and-remarks.md` (issue #422): a check result "not decided" is defined at a gate, a judge's remarks never block, and a judge's block names the place and the owner of the defect. Engine, generic: no workflow is named in engine source, specs or tests.

## Acceptance criteria

1. A check can answer "not decided" for a finding or for its whole result, with a reason. At the gate that answer is never a pass, never spends a retry of the step and never sends the step back; the gate's record says "not decided" with the reason.
2. What the gate does with a result that is not decided is stated once for every workflow: a fact the gate's judge can read is put to the judge with the reason; a command that could not start or proved nothing takes the route of an environmental result; anything else asks a person. A check that returns today's `MAYBE` gets this behaviour with no edit.
3. A judge's answer has a remarks list beside its grades. A remark never changes the verdict, never spends a retry and never pauses a run; remarks are kept with the judgement and reach the next attempt or the next unit as notes.
4. A judge's block names the place of the defect and its owner: this step's artifact, an earlier unit's artifact, or the criterion itself. A block that names no place in the step's artifact, because the judge did not read something or could not tell, does not retry the step: the judge reads again or a person is asked.
5. The verdicts of today's fixtures for a blocker the judge could not verify, a judgement the engine could not read or had to discard, and the judge's gap flag as `m7` leaves it are unchanged.

## Intent

- Goal: a gate stops treating an undecided check or an unreadable judge as a failure of the step, so that retries are spent only on defects in the step's own artifact, and a judge's non-blocking observations have a place to go.
- In scope: a "not decided" result with a reason at the check and the gate (finding level and whole result); the gate's rule for it (judge, environmental route, person); a remarks list in the judge's answer, kept with the judgement and carried as notes; the judge's block naming place and owner of the defect, and no step retry when no place in the step's artifact is named; specs, tests with engine fixtures, and the stop document and `status` where they show the pause.
- Out of scope: the gap flag (`m7`, #412); a criterion that cannot be met (`h2a`, #402); a normalising step (`q3`); which criteria a judge is shown (`q4`); a package's judge briefs (`q5`); version numbers and change-note ids (assigned at merge); any workflow-specific name in the engine.
- Assumptions:
  - A1: `m7` has landed (its notes `plugins/tempergraph/docs/tasks/m7.*.md` exist). If wrong: the task says to stop.
  - A2: the proposed record `independent-judge-engine-verdict` is read as accepted (the base holds it, no record replaces it) and is not contradicted: the engine still derives the verdict by fixed rules, and "ask a person" is still an escalation. If wrong: an owner decision to keep or replace the record is owed.
  - A3: no spec of the repository is marked `Kind: architecture` (the capability list prints none; the only matches for the line are in rules and plans). If wrong: an Architectural behaviours section is owed.
  - A4: the "judge reads again" of criterion 4 is the existing re-read (JDG-B15 to JDG-B20), as the task's design says. If wrong: a second re-read mechanism is specified.
  - A5: "not decided" is the new name for what the engine stores as `MAYBE` / `maybe`, not a fourth value. If wrong: the check contract (CHK-B14) gains a value and every check is touched.

## Existing documents

- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`: JDG-B13 derives the verdict (a PARTIAL blocker with evidence is RETRY, an UNVERIFIABLE blocker is ESCALATE, `defect_in` can send BACK); JDG-B15 to JDG-B25 cover `unread`, `gap_unread` and the one re-read. It has no remarks list and no rule that a block must name a place in the step's artifact.
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B14 gives `MAYBE` and `maybe` as a result and a finding status, with no stated meaning at the gate; CHK-B2 (a mechanical pass is given), CHK-B18 to CHK-B22 (a run at the base, an environmental result) cover the environmental route.
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md`, `session-contract.spec.md` (SSN-B8), `contracts.spec.md` (gate fields): named by the task as bearing on the gate's record, the check's return and the fields. Not read in full in this step.
- `plugins/tempergraph/docs/adr/independent-judge-engine-verdict.adr.md`: the engine derives the verdict by fixed rules; a blocker UNVERIFIABLE escalates.
- `plugins/tempergraph/docs/tasks/m7.*.md`: the landed gap-flag change that criterion 5 keeps.
- Code: `engine/src/tempergraph/run/checks.py` and `contracts.py` hold `MAYBE`; `run/judging.py` holds `defect_in` (7 hits). No engine spec or source mentions "remark" or "not decided".

## Uncertainties

- U1 dependencies: has `h2a-unmeetable-criterion` (#402) landed? The task says to start only after it and after `m7`, and names its "the criterion cannot be met" statement as the third owner of criterion 4 (the criterion itself). No `h2a` task note or spec text was found. Shapes whether the `criterion itself` owner is built here or reused. Route: owner
- U2 terms: "not decided" versus `MAYBE` / `maybe`: is it a rename of the stored value or a reading of it at the gate (A5)? Shapes how CHK-B14 is reworded and whether the persisted check record changes. Route: docs
- U3 goal: "a command that could not start or proved nothing" (criterion 2) is not defined for the engine. How does the gate recognise a command that proved nothing (ended before it ran anything, #416) in a generic way? Shapes which behaviours CHK-B18 to CHK-B22 and the gate gain. Route: code
- U4 existing behaviour: what does the gate do today with `MAYBE` (pass, retry or ask)? Shapes what criterion 1 changes and what criterion 5 leaves. Route: code
- U5 data: where do remarks live (the judgement record, the stop document, `status`), how are they scrubbed and bounded, and how do they reach the next attempt or unit as notes? Shapes the behaviours for criterion 3. Route: code
- U6 limits: "never pauses a run" and "never spends a retry" are checked how, and what counts as "names no place in the step's artifact" when the evidence has a place of another kind? Two readers could measure criterion 4 differently. Shapes JDG-B13's rewrite. Route: docs
- U7 failures: when the judge reads again (criterion 4) and still names no place, a person is asked; which exit, stop reason and decision words apply (CON-B12, CON-B13)? Shapes the pause. Route: code
- U8 side effects: do remarks and "not decided" records change the central rows or the loop's counts (`judge_error` counts, friction causes)? Detail the plan can settle. Route: plan

## Gaps

- G1 spec gap: a check's "not decided" result and what a gate does with it (judge, environmental route, person). Owner capability `check-contract-and-command-runs.spec.md` (CHK-B14 names `MAYBE` and no meaning), with the gate's side in `gate-and-human.spec.md`. Searched `docs/specs/` for "not decided", "maybe": CHK-B14 only. Findable
- G2 spec gap: a judge's remarks list that never blocks and reaches the next attempt or unit as notes. Owner `judge-and-verdict.spec.md`. Searched `docs/specs/` and `engine/src` for "remark": nothing. Findable
- G3 spec update: a judge's block names the place and owner of the defect, and a block with no place in the step's artifact does not retry. Owner `judge-and-verdict.spec.md` (JDG-B13, JDG-B15 to JDG-B20 state RETRY on a PARTIAL blocker with evidence and say nothing of the place). Findable
- G4 existing behaviour: what the gate does with `MAYBE` today and how `defect_in` is read in `run/judging.py`. Searched `engine/src` for `MAYBE` (`run/checks.py`, `contracts.py`) and `defect_in` (`run/judging.py`); to be read and extracted into the owner specs. Owners `check-contract-and-command-runs.spec.md` and `judge-and-verdict.spec.md`. Findable

## Owner decisions

- U1: Has `h2a` (#402) landed, and if not, what does this run do?
  - Options: a) it has landed: build criterion 4 on its statement of "cannot be met"; b) it has not landed: stop and ask for a changed request; c) it has not landed: build criterion 4 for this step's artifact and an earlier unit's artifact, and leave the third owner (the criterion itself) to `h2a`
  - Default: b
  - If wrong: a wrong "stop" delays the run; a wrong "build" duplicates or conflicts with `h2a`'s change to `run/judging.py` and `judge-and-verdict.spec.md`

## Route

- Deliver: code
- Route: discovery
