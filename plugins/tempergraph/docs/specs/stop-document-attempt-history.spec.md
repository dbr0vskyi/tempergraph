# Stop document attempt history

## Purpose

What the stop document says of why the stopping unit has more than one attempt and whether its failure repeats, beside the check and the judgement of its newest attempt ([STD-B13](stop-document.spec.md)): the verdict its gate gave that attempt and where the gate routed, the cause of a repeat, and one entry for each attempt before it in the same visit.

## Depends on

- `check-contract-and-command-runs.spec.md`: the criteria a check failed (CHK-B26)
- `run-detail-document.spec.md`: an attempt's gate, route target and repeat cause (RDD-B9)
- `stop-document.spec.md`: the newest attempt of the unit (STD-B13)
- `stop-document-bound.spec.md`: what is left out is counted (STD-B21)

## Does not own

- The check and the judgement of the newest attempt: `stop-document.spec.md`
- The detail document's retry history and trip back: `run-detail-document.spec.md`
- How a retry budget is spent and when the same failure escalates: `budgets-and-failures.spec.md`

## Behaviours

### SDH-B1 The gate verdict and where it routed

WHEN the newest attempt of the unit the stop names ([STD-B13](stop-document.spec.md)) has a gate record THE stop document SHALL give in `attempt.gate` the verdict and the route target that the detail document gives that attempt ([RDD-B9](run-detail-document.spec.md)), and say `no gate verdict recorded` in the text form and hold null in the JSON form when it has none.

- GIVEN an attempt whose gate retried the unit WHEN built THEN `attempt.gate` holds the verdict `RETRY` and that unit as the route target
- GIVEN a newest attempt that has no gate record WHEN built THEN `attempt.gate` is null and the text says `no gate verdict recorded`

### SDH-B2 The repeat cause

WHEN the gate verdict of the newest attempt is RETRY THE stop document SHALL give in `attempt.repeat_cause` the cause that the detail document gives that attempt (`blocker:<id>`, `check:FAIL` or `retry`, [RDD-B9](run-detail-document.spec.md)), and null for any other verdict.

- GIVEN a newest attempt judged with the blockers `c3` and `c5` and retried by its gate WHEN built THEN `attempt.repeat_cause` is `blocker:c3`
- GIVEN a newest attempt whose check FAILed and whose gate retried it with no blocker WHEN built THEN `attempt.repeat_cause` is `check:FAIL`
- GIVEN a newest attempt whose gate escalated WHEN built THEN `attempt.repeat_cause` is null

### SDH-B3 The attempts before the newest

WHEN the visit and item of the newest attempt hold attempts before it THE stop document SHALL give in `attempt.earlier` the two attempts directly before it, newest first, each with its `number`, `check` result, `failed` criterion ids ([CHK-B26](check-contract-and-command-runs.spec.md)), `met` count of `total` criteria and `gate` verdict, a part it lacks as not recorded, and count the older ones as [STD-B21](stop-document-bound.spec.md) says.

- GIVEN a visit whose attempts 1 to 4 all failed WHEN built THEN `attempt.number` is 4, `attempt.earlier` holds attempts 3 and 2 in that order and `left_out.earlier` is 1
- GIVEN an earlier attempt whose check FAILed `c1`, which was judged 3 of 5 met and whose gate said RETRY WHEN built THEN its entry holds the result `FAIL`, the id `c1`, `met` 3, `total` 5 and the verdict `RETRY`
- GIVEN an earlier attempt that ended before its check ran WHEN built THEN its entry shows the check result and the counts as not recorded

## Acceptance criteria

- SDH-AC1 (SDH-B1, SDH-B2): A thread a real run of an engine fixture workflow stopped at a spent retry budget gives, in both forms, `attempt.gate` with the verdict and route target and `attempt.repeat_cause` that `status <thread> --detail` gives for the unit's newest attempt; a fixture attempt whose gate escalated gives a null `repeat_cause`, and a fixture attempt with no gate record gives a null `attempt.gate` and the text `no gate verdict recorded`
- SDH-AC2 (SDH-B3): A thread a real run stopped on the fourth attempt of a unit gives, in both forms, `attempt.earlier` with attempts 3 and 2, each with the check result, failed ids, met count and gate verdict that `status <thread> --detail` gives for that attempt, and `left_out.earlier` 1; a fixture earlier attempt that ended before its check ran shows its check result and counts as not recorded
