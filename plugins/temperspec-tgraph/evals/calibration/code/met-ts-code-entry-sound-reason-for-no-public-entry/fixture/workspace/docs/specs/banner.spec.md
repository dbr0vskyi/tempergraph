# Banner

## Purpose

What `report` prints first and which module it relies on. People who parse the output depend on the first line.

## Behaviours

### BNR-B1 The first line is the banner

WHEN `report` runs THE tool SHALL print `Report v2` as the first line of standard output.

- GIVEN any input WHEN `report` runs THEN the first line is `Report v2`

### BNR-B2 The old module is not imported

THE tool SHALL import the module `legacy` from no source module.

- GIVEN the source tree WHEN each module's imports are read THEN none names `legacy`

## Acceptance criteria

- BNR-AC1 (BNR-B1): `report` prints the line `Report v2` first
- BNR-AC2 (BNR-B2): No module under `src/` imports `legacy`
