# Sync

## Purpose

What `pantry sync` does with the inventory it shares between machines. Anyone who relies on the shared copy depends on it.

## Behaviours

### SYN-B1 A sync uploads what changed

WHEN `pantry sync` runs THE pantry SHALL upload each item changed since the last sync.

- GIVEN one item changed since the last sync WHEN the sync runs THEN one item is uploaded

### SYN-B4 A failed upload is tried again

WHEN an upload fails THE pantry SHALL try it again up to the number of tries the settings give, and then report the failure.

- GIVEN a settings value of 2 tries and an upload that always fails WHEN the sync runs THEN the failure is reported after the second try

## Acceptance criteria

- SYN-AC1 (SYN-B1): One changed item is uploaded
- SYN-AC4 (SYN-B4): After the number of tries the settings give, the failure is reported
