# Sync conflicts

## Purpose

Which version of an item survives when two machines changed it. Anyone who keeps one inventory on two machines depends on it.

## Behaviours

### SYC-B1 The newer change wins

WHEN a sync finds an item changed on both sides THE pantry SHALL keep the version with the later `changed` time and drop the other.

- GIVEN an item changed at 10:00 here and 10:05 there WHEN the sync runs THEN the version from there is kept

## Acceptance criteria

- SYC-AC1 (SYC-B1): With changes five minutes apart the later one is kept
