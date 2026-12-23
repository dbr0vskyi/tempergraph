# Release notes

## Purpose

What a release note says. Readers of a release depend on each new option being announced.

## Behaviours

### NTE-B1 A new option is announced

WHEN a version adds an option THE notes file of that version SHALL hold an entry with an `id`, a `group` and a one-sentence `line` that names the option, and `notes show VERSION` SHALL print each entry as its id, a space and its line.

- GIVEN version 1.4.0 that adds `--since` WHEN `notes show 1.4.0` runs THEN a printed entry names `--since`

## Acceptance criteria

- NTE-AC1 (NTE-B1): `notes show 1.4.0` lists an entry that announces the `--since` option
