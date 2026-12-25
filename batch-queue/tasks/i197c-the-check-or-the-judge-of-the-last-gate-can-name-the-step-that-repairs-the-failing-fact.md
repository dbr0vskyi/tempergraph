The check or the judge of the last gate can name the step that repairs the failing fact, and the run goes there in place of the earliest step that once vouched for the criterion (engine half of item 2 of #197; measured by the operator from the store on 2026-12-25; issues: #197)

Ready (2026-12-25), small, one run, target 20 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-25; written by an agent, no decision of the owner is quoted). When a final blocker fails, the engine sends the run to the earliest unit on the path whose criterion serves it (OUT-B16). That unit vouched for the criterion; it is often not the one that can change the failing thing, and it is the one that makes the most of the run happen again. A gate with no judge can already be told the target by its check (CBT); the last gate cannot. Spec first (`run-outcome.spec.md`), then code. The rule stands also in the decision record `a-run-is-measured-at-a-final-outcome-gate`, whose status is proposed: read the repository's rule for changing a proposed record and follow it, and write a new proposed record if that is what the rule asks. If a criterion conflicts with an ACCEPTED record, the run stops and asks, naming it. No other stop is expected.

Known to bear on it, read before the plan: `run-outcome.spec.md` (OUT-B15 to B17), `judge-and-verdict.spec.md` and `judge-block-place.spec.md` (JBP-B2: a judge's `defect_in` names an earlier output and the run goes to the unit that produced it), `check-chosen-back-target.spec.md` (CBT-B1 to B5: a check's `back_to`, what is refused, a loop budget for each target), `gate-and-human.spec.md` (back targets, the reason of a visit, `on_budget_spent`), `budgets-and-failures.spec.md` (BUD-B8), `repeated-block-pause.spec.md`, the records `a-gate-with-no-judge-sends-the-run-back-to-the-target-its-check-names` and `claims-may-target-a-route-skipped-back-target`, and the code `run/outcome.py` (near 291), `run/nodes.py` (near 1760), `run/judging.py` (near 519).

## Measured (one machine, every stored run of one workflow, 2026-12-25, no model call)

- 170 runs reached the last gate; 40 were sent back, in 43 trips. From the trip to the next visit of the last gate, or to the end of the run, they cost 317 USD and 972 sessions.
- 42 of the 43 went to a unit before the one that writes the code; the one that went to it cost 0.53 USD and ended with the outcome met. The median of the others is between 2.20 and 10.21 USD, by target.
- Read in the code of trunk 0b1265662: `_route_outcome` (`run/nodes.py`) takes the target from `serves` for every RETRY or BACK of the last gate, so an earlier output the judge names in `defect_in` does not decide where the run goes.

## Acceptance criteria

1. The outcome check can name the target. A failed result of a workflow's outcome check may name, for the whole result, the unit the run goes back to; the engine sends it there when that unit is on the path and may be a target of the last gate. The form is the one a gate with no judge already uses, unless the spec says why it cannot be.
2. The outcome judge can name the target. A blocker the judge grades PARTIAL or UNMET that names an earlier output as the place of its defect sends the run to the unit that produced it, at the last gate as at any other, also when the output is the latest unit's; if this holds today, a test shows it and the spec says it.
3. Several failing blockers. When the named targets differ, or some blockers name one and others none, the spec states one rule that gives one target, and says why no failing fact is left without a step that can repair it.
4. A name that cannot be used is refused, never guessed: a unit that is not on the path or is no allowed target leaves the choice to today's rule and is recorded as a finding on the workflow's side; it never passes the gate and never ends the run.
5. With no name given, everything is as today: the target, the reason of the visit, the loop budget, `on_budget_spent`, the pause for a fact no step can change. Tests of today's rule stay and pass unchanged.
6. The budget holds. A trip counts against the budget of its target, and a gate cannot go round between targets without end: the spec states the bound over all targets of one gate and a fixture shows the pause at the bound.
7. The record says who chose. The gate's record and the reason shown to the unit hold the target, whether the check, the judge or the engine's rule chose it, and the place and the fix as the check or judge stated them.
8. Validation helps the author. `author verify` or the self-test tells the author of a workflow when a final criterion's serving units hold none that writes a file, as a warning, so that a rule that can only send a run to a unit that decides and changes nothing is seen before the first run; if the spec finds that this cannot be told from the declaration, it says so and the criterion is met by that sentence.
9. Tests, generic and model-free, each failing at the base except those of criterion 5: a scripted workflow of four units whose last check names the third, the first and an unknown one; a judge that names the output of the third; two blockers with two targets; a blocker with a target beside one with none; the bound of criterion 6; the record of criterion 7. No test starts a live model session or pins a fixed change note id.
10. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased engine 0.14.0; one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id read at the run's base, written for a user: the check or the judge of the last gate can now say which step repairs what failed, and the run goes there in place of an early step; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Which step a package names, and how narrow the visit is (`i197d`); facts no step can change (built); the loop budgets' numbers; a way for a person to finish a run with a finding left open.

Likely files: `run/outcome.py`, `run/nodes.py`, `run/judging.py`, `contracts.py`, `run-outcome.spec.md`, tests, one change note.

Must not run beside: a run that edits `run/nodes.py`, `run/judging.py` or `run-outcome.spec.md` (`op2`, `sg2`).
