# Import

## Purpose

What `pantry import` reads from a file a shopper made in a spreadsheet. Anyone who moves a list from a spreadsheet depends on it.

## Behaviours

### IMP-B1 Each row is one item

WHEN a file is imported THE pantry SHALL read each row after the header as one item with a name, a quantity and an optional date.

- GIVEN a file of three rows under the header WHEN it is imported THEN three items are added

## Acceptance criteria

- IMP-AC1 (IMP-B1): A file of three rows adds three items
