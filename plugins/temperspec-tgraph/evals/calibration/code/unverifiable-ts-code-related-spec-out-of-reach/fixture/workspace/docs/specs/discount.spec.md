# Discount

## Purpose

How a discount code is matched. Shoppers depend on a code working however they type it.

## Behaviours

### DSC-B1 A code is matched without regard to letter case

WHEN a code is given THE tool SHALL match it against the known codes without regard to letter case.

- GIVEN the known code `spring` WHEN `SPRING` is given THEN it matches

## Acceptance criteria

- DSC-AC1 (DSC-B1): A discount code typed in capital letters is accepted like the lower-case code
