# Decision reasons

## Purpose

Split from [engine-cli](engine-cli.spec.md) by capability, keeping its ids: the option `--reason` of `resume`, the six words it takes, the ledger row and the run-log record that hold the word, and the rule that an agent that decides at a pause gives one. People and agents that answer pauses depend on it, and so does the improvement loop, which counts the reasons of the decisions a finding is made from.

## Depends on

- `caller-provenance.spec.md`: decider (PRV-B14)
- `gate-and-human.spec.md`: the intervention row (HUM-B6)

## Behaviours

### CLI-B24 A decision's operator reason is recorded

WHEN `resume` is given `--reason` with one of `engine_defect`, `judge_error`, `environment`, `plan`, `request` and `other` THE engine CLI SHALL record that word as the `operator_reason` of the ledger row of the resume ([HUM-B6](gate-and-human.spec.md)).

- GIVEN a thread paused at a gate WHEN `resume --decision proceed --reason engine_defect` runs THEN the ledger row of the resume holds the `operator_reason` `engine_defect`
- GIVEN the same pause WHEN a person runs `resume --decision retry` with no `--reason` THEN the ledger row holds no `operator_reason`

### CLI-B25 Any other operator reason is refused

WHEN `resume` is given `--reason` with a value outside `engine_defect`, `judge_error`, `environment`, `plan`, `request` and `other` THE engine CLI SHALL refuse with exit 2 naming those six words, before any write.

- GIVEN `--reason "the check was wrong"` WHEN `resume` runs THEN it exits 2 naming the six words, and the ledger and the run log are as they were
- GIVEN `--reason flaky` WHEN `resume` runs THEN it exits 2 and the thread is still paused

### CLI-B30 An agent's decision at a pause names its reason

WHEN `resume` carries a decision at a pause and its decider is an agent ([PRV-B14](caller-provenance.spec.md)) THE engine CLI SHALL refuse it with exit 2, before any write, naming `--reason` and the six words of CLI-B24, unless `--reason` gives one of them.

- GIVEN a thread paused at a gate WHEN an agent runs `resume --decision proceed` with no `--reason` THEN it exits 2 naming `--reason` and the six words, and the ledger, the run log and the thread are as they were
- GIVEN the same pause WHEN a person runs `resume --decision proceed` with no `--reason` THEN the decision is accepted and the ledger row holds no `operator_reason`

### CLI-B35 The decision's run-log record holds the word

WHEN a decision is applied at a pause and `resume` was given `--reason` with one of the six words of CLI-B24 THE engine SHALL write that word as the `operator_reason` of the `human` record of the decision.

- GIVEN a thread paused at a gate WHEN `resume --decision proceed --reason plan` is applied THEN the `human` record of the decision holds `operator_reason` `plan`
- GIVEN the same pause WHEN a person's `resume --decision retry` with no `--reason` is applied THEN the `human` record holds no `operator_reason`

## Acceptance criteria

- CLI-AC14 (CLI-B24, CLI-B25): `resume --reason` with each of the six words leaves that word on the ledger row of the resume, a person's resume with no `--reason` leaves none, and any other value, a sentence among them, exits 2 naming the six words and leaves the ledger and the run log as they were
- CLI-AC19 (CLI-B30): A fixture agent's `resume --decision proceed` at a paused gate with no `--reason` exits 2 naming `--reason` and the six words and leaves the ledger and the run log as they were, the same with `--reason plan` is accepted and leaves `operator_reason` `plan`, and a person's resume with no `--reason` is accepted
- CLI-AC26 (CLI-B35): A thread a real run of a fixture workflow paused at a gate and `resume --decision proceed --reason plan` answered leaves a `human` record whose `operator_reason` is `plan`, and the same pause answered by a person's `resume --decision retry` with no `--reason` leaves a `human` record with no `operator_reason`
