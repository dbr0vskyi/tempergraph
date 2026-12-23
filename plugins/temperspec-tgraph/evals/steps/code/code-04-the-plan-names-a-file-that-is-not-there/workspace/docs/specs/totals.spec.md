# Totals

## Purpose

How the grand total of a tally is made. Anyone who prints a total depends on it.

## Behaviours

### TOT-B1 Every amount counts

WHEN a grand total is made THE tally SHALL add every amount, negative ones included.

- GIVEN the amounts 5 and -2 WHEN the grand total is made THEN it is 3

The function lives in `src/tally/totals.py`; the module `legacy_totals.py` was removed when the functions moved.

## Acceptance criteria

- TOT-AC1 (TOT-B1): 5 and -2 give 3
