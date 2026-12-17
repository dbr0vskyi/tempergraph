# The back target a gate's check chooses

## Purpose

A gate with no judge that declares `on_fail: back` may list several back targets, and the result of its check names in `back_to` the one that a failed result goes to. The engine sends the run back there with the findings, counts the trip for that target alone, and never chooses a target for the check: a result that names a value that is not a back target of the gate, or none among several, is refused as a check that raises is refused, and the run goes to no unit ([ADR `a-gate-with-no-judge-sends-the-run-back-to-the-target-its-check-names`](../adr/a-gate-with-no-judge-sends-the-run-back-to-the-target-its-check-names.adr.md)). Authors of a model-free unit depend on it to send a failure to the earlier unit that can fix it.

## Depends on

- `budgets-and-failures.spec.md`: the loop budget kept for each unit and target, and the retry budget (BUD-B8)
- `check-contract-and-command-runs.spec.md`: a check that raises is a FAIL that spends a retry (CHK-B15)
- `gate-and-human.spec.md`: the line back and the reason of its visit (HUM-B15, HUM-B16); the loop budget that bounds the trips (HUM-B17)

## Does not own

- The numbered findings given as the reason of a visit, where the loop budget ends and what validation refuses: `gate-and-human.spec.md`
- The other fields of a check's result: `check-contract-and-command-runs.spec.md`
- A check's statement that a criterion cannot be met: `criterion-cannot-be-met.spec.md`
- The pause for a block that repeats over visits: `repeated-block-pause.spec.md`

## Behaviours

### CBT-B1 The check names where a failure goes

WHEN a gate with no judge and `on_fail: back` sends the run back after a check FAIL ([HUM-B15](gate-and-human.spec.md)) THE gate SHALL send it to the back target that the result names in `back_to`, or to the gate's one back target when the result names none.

- GIVEN a gate with the back targets `a` and `b` and a check that fails with a finding and names `b` WHEN the gate decides THEN the run goes back to `b`, the visit of `b` has the finding as its reason and no retry is spent
- GIVEN the same gate and a check that fails on one pass naming `a` and on a later pass naming `b` WHEN each failure is decided THEN the first sends the run back to `a` and the second to `b`
- GIVEN a gate that lists the one back target `a` and a check that fails with a finding and names `a`, or names none, WHEN the gate decides THEN the run goes back to `a`

### CBT-B2 A target that cannot be used is refused

WHEN a gate with no judge and `on_fail: back` meets a check FAIL that carries findings and is not marked environmental, and the result names a value that is not a back target of the gate, or names none while the gate lists several, THE engine SHALL refuse the result as it refuses a check that raises ([CHK-B15](check-contract-and-command-runs.spec.md)): record a check FAIL that is not environmental, spend a retry, keep no statement from it and send the run to no back target.

- GIVEN a gate with the back targets `a` and `b` and a check that fails with a finding and names `z`, with or without a statement that a criterion cannot be met, WHEN the gate decides THEN the run goes back to no unit, a retry is spent, the check is recorded as FAIL and the run does not pause with the reason `cannot_be_met`
- GIVEN the same gate and a check that fails with a finding and names none WHEN the gate decides THEN the run goes back to no unit and a retry is spent
- GIVEN a gate that lists the one back target `a` and a check that fails with a finding and names `z` WHEN the gate decides THEN the run goes back to no unit and a retry is spent

### CBT-B3 Each target has its own loop budget

WHEN a gate with no judge sends the run back to a target that its check names THE gate SHALL count the trip against the gate's loop budget for that target alone ([BUD-B8](budgets-and-failures.spec.md)), so that it applies its `on_budget_spent` ([HUM-B17](gate-and-human.spec.md)) for a target whose budget is spent while another target still takes its trips.

- GIVEN `loop_budget: 1`, the back targets `a` and `b` and a check that fails on one pass naming `a` and on the next naming `b`, each time with a finding of another criterion WHEN each failure is decided THEN the run goes back to `a` and then to `b`
- GIVEN the same gate and a check that fails on one pass naming `a` and on the next naming `a` again, with a finding of another criterion, and `on_budget_spent: ask` WHEN the second failure is decided THEN the run pauses with kind `budget` and goes back to no unit

## Acceptance criteria

- CBT-AC1 (CBT-B1): An engine fixture run through `run` with a script unit that lists two earlier back targets and whose check fails once with a finding that names the first, and a second run whose check names the second, sends each run back to the unit named with the finding as the reason of its visit and spends no retry; a fixture whose gate lists one back target sends the run there both when its result names that target and when it names none
- CBT-AC2 (CBT-B2): Fixtures whose check fails with a finding and names a unit the gate does not list, names none on a gate that lists two targets, or names an unlisted unit on a gate that lists one send the run back to no unit, spend one retry and record the check as FAIL, a fixture whose check names an unlisted unit and also states a criterion that cannot be met is refused the same way and pauses for no `cannot_be_met`, and a fixture whose check is marked environmental and names an unlisted unit pauses as an environmental escalation with nothing refused
- CBT-AC3 (CBT-B3): A fixture with `loop_budget` 1 and two back targets whose check names the first on one failure and the second on the next sends the run back to each, and one that names the first on two failures pauses with kind `budget` under `ask` and exits 5 under `stop`, the second failure sending the run back to no unit
