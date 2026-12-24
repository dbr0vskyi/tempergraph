# First attempt count of a gap's reading

## Purpose

How many gap readings of a thread pass the check of their gate at their first attempt and how many fail it, counted from the thread's run log alone with no model call, so that a change to the reading step or to its check is measured on the threads a person names. A *gap's reading*, *the check* and *a finding* are those of [gap-finding-check.spec.md](gap-finding-check.spec.md). An *entry* is one time the run enters the reading step, a return to it from a later step being another entry. The maintainers of the reading step depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `gap-finding-check.spec.md`: the check of the gate of a gap's reading, whose results are counted (GFC-B7)
- `../../../tempergraph/docs/specs/run-events.spec.md`: the records of a check and of an entry, and the verb that prints a thread's records (EVT-B12, EVT-B22)

## Does not own

- Which findings the check fails and what it names: `gap-finding-check.spec.md`
- The loop's finding of a unit whose check fails on the first try in most of its visits, computed over many runs: `../../../tempergraph/docs/specs/loop-cost-rules.spec.md`

## Behaviours

### RFA-B1 A reading's first attempt is its first check after an entry

WHEN the checks of the readings of a thread's gaps are counted ([GFC-B7](gap-finding-check.spec.md)) THE count SHALL take as the first attempt of a gap's reading its first check after each entry of the run into the reading step, a later check of that reading before the next entry being a retry ([EVT-B12](../../../tempergraph/docs/specs/run-events.spec.md)).

- GIVEN a reading whose first check failed and whose second check passed WHEN the thread is counted THEN the reading has one first attempt, a failed one, and its second check is a retry
- GIVEN a reading whose retries were spent and a rewind to the reading step after which the reading is checked again WHEN the thread is counted THEN that check is a first attempt of its own
- GIVEN a pause on a reading answered with a retry WHEN the reading is checked again THEN that check is a retry

### RFA-B2 The count of a thread is printed from its run log with no model call

WHEN the command line that the package documents for the first-attempt count is run with the name of a thread THE command line SHALL print how many gap readings passed and how many failed at their first attempt and how many checks of gap readings passed and how many failed over every attempt, counted from the thread's run log alone with no model session and no write ([EVT-B22](../../../tempergraph/docs/specs/run-events.spec.md)).

- GIVEN a thread whose reading of one gap failed and then passed its check and whose reading of another gap passed at once WHEN the command line is run with its name THEN it prints 1 passed and 1 failed at the first attempt and 2 passed and 1 failed over every attempt
- GIVEN a thread whose run log holds no check of a gap's reading WHEN the command line is run with its name THEN it prints 0 for each of the four counts

## Acceptance criteria

- RFA-AC1 (RFA-B1): In the run log of a fixture run in which one gap's reading fails its check and passes at the second attempt, another passes at its first, and after a rewind to the reading step the first gap's reading fails once more, the count finds three first attempts, one passed and two failed, and counts no retry among them
- RFA-AC2 (RFA-B2): For the same fixture thread the documented command line prints 1 passed and 2 failed at the first attempt and 2 passed and 2 failed over every attempt, starts no model session and leaves the state root unchanged, and for a thread whose run log holds no check of a gap's reading it prints 0 for each count
