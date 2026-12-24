# Report

## Purpose

What `tally report` does with the record files. People who run it on large folders depend on its cost not growing with the number of figures.

## Behaviours

### RPT-B1 Each record file is read and parsed once

WHEN `tally report` prints its figures THE tool SHALL read each record file once and parse it once, and give every figure the parsed records.

- GIVEN a folder of three record files WHEN `tally report` runs THEN each file is read once and parsed once
- GIVEN the same folder WHEN `tally report` runs THEN the figures equal those of the previous version

## Acceptance criteria

- RPT-AC1 (RPT-B1): `tally report` reads and parses each record file once, whichever figures it prints
