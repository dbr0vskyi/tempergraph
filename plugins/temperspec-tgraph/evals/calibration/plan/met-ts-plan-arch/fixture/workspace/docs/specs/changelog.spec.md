# Changelog package

## Purpose

What the changelog package writes: one entry per merged change, in the order its declaration states. Readers of the changelog depend on it.

## Depends on

- `engine-boundary.spec.md`: a capability the package needs is a declaration it makes (EBD-B2)

## Behaviours

### CHL-B1 Each merged change is an entry

WHEN the package runs over a list of merged changes THE package SHALL write one entry for each change.

- GIVEN three merged changes WHEN the package runs THEN the changelog holds three entries

### CHL-B2 Entries are sorted by date, newest first

WHEN the package writes the changelog THE package SHALL list the entries by their merge date, the newest first, by declaring the sort key `date` to the engine (EBD-B2).

- GIVEN changes merged on 1 March and 3 March WHEN the package runs THEN the entry of 3 March comes first

## Acceptance criteria

- CHL-AC1 (CHL-B1): A run over three merged changes writes three entries
- CHL-AC2 (CHL-B2): A run over changes merged on two dates lists the later one first
