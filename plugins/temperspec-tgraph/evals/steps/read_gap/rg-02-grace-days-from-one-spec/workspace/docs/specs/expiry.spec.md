# Expiry

## Purpose

When an item of the pantry is called expired or expiring soon. People who read the list to decide what to cook first depend on it.

## Behaviours

### EXP-B1 An item past its date is expired

WHEN the list is shown THE pantry SHALL mark an item whose expiry date is before today as `expired`.

- GIVEN an item that expired yesterday WHEN the list is shown THEN it is marked `expired`

### EXP-B2 An item close to its date is expiring soon

WHEN the list is shown THE pantry SHALL mark an item whose expiry date is today or within the next 3 days as `soon`, and no other item.

- GIVEN an item that expires in 3 days WHEN the list is shown THEN it is marked `soon`
- GIVEN an item that expires in 4 days WHEN the list is shown THEN it carries no mark

## Acceptance criteria

- EXP-AC1 (EXP-B1): An item that expired yesterday is marked `expired`
- EXP-AC2 (EXP-B2): The marks `soon` and none follow the window of 3 days
