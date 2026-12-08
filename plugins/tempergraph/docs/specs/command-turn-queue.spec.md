# Command turn queue

## Purpose

Several runs on one machine can ask for the machine's turn ([TRN-B1](command-turns.spec.md)) while another run holds it. A run waits for the turn from the moment a command of it asks for a turn that another run holds or waits for until that command takes the turn or its wait ends, and the runs that wait, in the order of their places, are the queue. This spec owns the order in which waiting runs take the turn, the place each of them holds, what the record of a wait says of its place and of the run it waits for, and how a run that stops waiting or is gone leaves its place. The reasons for the design are in [ADR `the-turn-goes-to-the-longest-waiter-and-a-wait-ends-when-it-stalls`](../adr/the-turn-goes-to-the-longest-waiter-and-a-wait-ends-when-it-stalls.adr.md).

## Depends on

- `command-turns.spec.md`: the machine's turn (TRN-B1), a freed turn (TRN-B3), the bound of a wait (TRN-B7), the retry of a spent wait (TRN-B14), the record of a wait (TRN-B15), the preview (TRN-B16)
- `workspace-and-concurrency.spec.md`: the run lock (WSP-B9)

## Does not own

- Who holds the turn, when it is freed, what a wait costs and when a wait is spent: `command-turns.spec.md`
- What `status` and `wait` print of a wait: `durability-and-resume.spec.md`
- What `why` prints of a wait: `stop-document.spec.md`

## Behaviours

### TRQ-B1 The turn goes to the run that has waited longest

WHEN the turn is free and one or more runs wait for it THE engine SHALL give it to the run whose wait began first and to no other command, the check preview's included, so that runs take the turn in the order in which they asked.

- GIVEN a run whose command holds the turn, and three other runs `a`, `b` and `c` that ask for it in that order, WHEN the holder's command ends THEN `a`'s command starts within 5 seconds ([TRN-B3](command-turns.spec.md)), `b`'s starts only after `a`'s has ended and `c`'s only after `b`'s
- GIVEN the turn free and run `a` waiting for it WHEN a check preview asks for a long command THEN the preview leaves the command to the gate ([TRN-B16](command-turns.spec.md)) and `a`'s command starts
- GIVEN the turn free and no run waiting WHEN a long command asks for it THEN it starts without a wait

### TRQ-B2 A run holds one place however many of its commands wait

WHEN several commands of one run wait for the turn at once THE engine SHALL give the run one place, that of its earliest wait that has not ended, so that each run behind it counts it once among the runs ahead.

- GIVEN a holder, run `a` with two commands that wait and run `b` that asks after both WHEN `b` waits THEN `b`'s place is 2 and one run is ahead of it
- GIVEN run `a` whose first wait ended while its second command still waits and run `b` that asked between the two asks WHEN the turn is freed THEN `b`'s command starts before `a`'s

### TRQ-B3 The record of a wait tells its place and what it waits for

WHEN a command begins to wait for the turn ([TRN-B15](command-turns.spec.md)) THE engine SHALL give its `waiting` record `place`, the run's place as a whole number from 1 where 1 takes the turn next, `ahead`, the number of runs that wait ahead of it, and, while a run holds the turn, `holder`, that run's thread id, and `holder_prefix`, the declared prefix of the command it took the turn for.

- GIVEN a holder with the thread id `h` that took the turn for the prefix `make test` and runs `a` and `b` that ask in that order WHEN the run log of `b` is read THEN its `waiting` record holds `place` 2, `ahead` 1, `holder` `h` and `holder_prefix` `make test`
- GIVEN the same holder WHEN the run log of `a` is read THEN its `waiting` record holds `place` 1 and `ahead` 0

### TRQ-B4 A change of place is recorded

WHEN the place of a command that waits for the turn changes THE engine SHALL write within 5 seconds a `turn_wait` record with `state` `moved`, `waiting_seq`, the `seq` of the wait's `waiting` record, its new `place` and `ahead`, and the `holder` and `holder_prefix` of the run that holds the turn then.

- GIVEN a holder and runs `a`, `b` and `c` that wait in that order WHEN `a` takes the turn THEN the run log of `c` holds a `moved` record with `place` 2, `ahead` 1 and `a`'s thread id as `holder`, and that of `b` one with `place` 1 and `ahead` 0
- GIVEN a wait whose place does not change WHEN its run log is read THEN it holds no `moved` record

### TRQ-B5 A run leaves the queue when its last wait ends

WHEN the last wait of a run for the turn ends, because its command took the turn, its wait was spent ([TRN-B7](command-turns.spec.md)) or its check's worker was ended, THE engine SHALL take the run out of the queue, so that each run behind it has one run less ahead and a later wait of the run takes a place after every run that waits then.

- GIVEN runs `a`, `b` and `c` that wait in that order WHEN the check's worker of `a`'s waiting command is ended while `a`'s run lives THEN within 5 seconds `b`'s place is 1 and `c`'s is 2
- GIVEN a run whose wait was spent and paused the gate, and runs `b` and `c` that asked since WHEN `retry` ([TRN-B14](command-turns.spec.md)) is answered and its command asks for the turn THEN its place is 3 and 2 runs are ahead of it

### TRQ-B6 A waiting run that is gone leaves the queue

WHEN a run that waits for the turn is gone, because it ended, was stopped or lost its runner and so does not hold its run lock ([WSP-B9](workspace-and-concurrency.spec.md)), THE engine SHALL take it out of the queue within 5 seconds, so that the runs behind it do not wait for it and the first of them takes a free turn within 5 seconds of its being free.

- GIVEN a holder and runs `a` and `b` that wait in that order WHEN the runner of `a` is killed while the holder's command runs THEN within 5 seconds `b`'s place is 1, and `b`'s command starts within 5 seconds after the holder's command ends
- GIVEN the same runs WHEN `a` is stopped before the holder's command ends THEN `b`'s command starts within 5 seconds after that end

## Acceptance criteria

- TRQ-AC1 (TRQ-B1): Three fixture runs that ask for a long command in the order `a`, `b`, `c` while a fourth fixture run's command holds the turn take it in that order after the holder's command ends, `a`'s command starting within 5 seconds of that end, in every repetition of the fixture; a fixture preview that asks for a long command while the turn is free and `a` waits leaves it to the gate and starts no process; and a fixture command that asks while the turn is free and no run waits starts without a wait
- TRQ-AC2 (TRQ-B2): A fixture run with two long commands that wait for another run's command counts once among the runs ahead of a fixture run that asked after both, whose `waiting` record holds `place` 2 and `ahead` 1, and a fixture run whose first wait ended while its second command waits holds the place of the second, after a run that asked between the two
- TRQ-AC3 (TRQ-B3): The `waiting` records of three fixture runs that ask in order behind a holder hold `place` 1, 2 and 3 and `ahead` 0, 1 and 2, each with the holder's thread id as `holder` and its declared prefix as `holder_prefix`, and no key of them holds the argument text of a command
- TRQ-AC4 (TRQ-B4): When the first of three fixture runs that wait takes the turn, the run log of the third holds within 5 seconds a record `moved` whose `waiting_seq` is the `seq` of its `waiting` record, with `place` 2, `ahead` 1 and the first run's thread id as `holder`, and a fixture wait whose place does not change holds no `moved` record
- TRQ-AC5 (TRQ-B5): When the check's worker of the first of three fixture runs that wait is ended while its run lives, the second holds `place` 1 and the third `place` 2 within 5 seconds, and a fixture run whose spent wait was retried asks for the turn behind two runs that waited meanwhile and gets `place` 3
- TRQ-AC6 (TRQ-B6): When the runner of the first of two fixture runs that wait is killed, and in another case when the first is stopped, while a holder's command runs, the second holds `place` 1 within 5 seconds and its command starts within 5 seconds after the holder's command ends
