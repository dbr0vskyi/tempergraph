# Summary

## Purpose

What the summary line of `count` says. Scripts that read the line depend on its form.

## Behaviours

### SUM-B1 The summary line gives the number of records

WHEN `count` ends THE tool SHALL print one line that reads `<n> records`, where `<n>` is the number of records read.

- GIVEN a file of three records WHEN `count` runs THEN the line is `3 records`
- GIVEN an empty file WHEN `count` runs THEN the line is `0 records`

## Acceptance criteria

- SUM-AC1 (SUM-B1): The summary line of `count` reads `<n> records` with the number of records
