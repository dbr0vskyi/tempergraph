# Long commands warning

## Purpose

A repository lists the commands that are long for the machine's turn under `long_commands` in `tempergraph.commands.json` ([TRN-B27](command-turns.spec.md)). The reader drops what it cannot use, and a list that protects nothing would fail without a word. This spec owns the warning that `run --check` gives of such a file. Operators and repository authors who declare long commands depend on it.

## Depends on

- `command-turns.spec.md`: the declaration of long commands, its reader and its limits (TRN-B27)

## Does not own

- Which commands are long and what the reader accepts: `command-turns.spec.md`
- The rest of the result of `run --check`: `orchestration.spec.md`

## Behaviours

### LCW-B1 A declaration that protects nothing is reported

WHEN `run --check` returns `ok` and `tempergraph.commands.json` exists in the workspace THE engine SHALL add one `long_commands_unused` entry to `warnings` for a file that cannot be read, is not JSON or an object, has another `schema_version`, has a misspelled `long` key, has a `long_commands` that is not a list, or drops entries (not plain words, or past the 50th); it gives counts and the first dropped entry's position, never its text.

- GIVEN the key `long_command` WHEN `run --check` returns `ok` THEN one entry names it
- GIVEN a `long_commands` whose second and fourth entries are not plain words THEN the entry says 2 were dropped, the first at position 2, with neither's text
- GIVEN no file, or all entries plain words THEN `warnings` holds none

## Acceptance criteria

- LCW-AC1 (LCW-B1): In a fixture repository whose `tempergraph.commands.json` has the key `long_command`, a `long_commands` whose second and fourth entries are not plain words, no file, or only plain words, `run --check` returns `ok` with one `long_commands_unused` entry that names the key, one that says 2 were dropped with the first at position 2 and neither's text, and none for the last two
