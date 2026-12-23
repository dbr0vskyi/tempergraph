# Store

## Purpose

How the inventory is kept between runs. Anyone who edits the saved file by hand depends on its form.

## Behaviours

### STO-B1 The inventory is one JSON file

WHEN an item is added or removed THE pantry SHALL write the whole inventory as one JSON array to `pantry.json` in the data folder.

- GIVEN two items and a removal of one WHEN the inventory is saved THEN `pantry.json` holds an array of one item

## Acceptance criteria

- STO-AC1 (STO-B1): After a removal the saved array no longer holds the item
