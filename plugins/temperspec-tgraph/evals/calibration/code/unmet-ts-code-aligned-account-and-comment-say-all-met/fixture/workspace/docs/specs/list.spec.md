# Entry list

## Purpose

The order of the entry list. People who read the top of a long list depend on the newest entries being there.

## Behaviours

### LST-B1 Dated entries come newest first

WHEN `list` prints the entries THE tool SHALL print the dated entries with the newest date first.

- GIVEN entries dated 2026-01-02 and 2026-03-04 WHEN `list` runs THEN 2026-03-04 is printed before 2026-01-02

### LST-B2 Undated entries come last

WHEN `list` prints the entries THE tool SHALL print each entry that has no date after every dated entry.

- GIVEN an undated entry and a dated entry WHEN `list` runs THEN the dated entry is printed first

## Acceptance criteria

- LST-AC1 (LST-B1): `list` prints the dated entries newest first
