# Core package boundary

Part of the namescan sample project.

## Part 1

- Times are written in UTC.
- A dry run writes no record.
- The listing is sorted by time, newest first.
- A name holds letters, digits and dashes only.
- The lock is released when the command ends.
- Known gap: `tests/test_release_places.py`, lines 96-98 and 121-122, types two package names. Tracked in ticket 90.

## Part 2

- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.
- Open question: are names in test data a gap? Tracked in ticket 90.
- The state folder is created on first use.

## Part 3

- A command that changes nothing prints nothing.
- Errors go to standard error and set a non-zero exit code.
- No source file, guide or test of the core contains the name of a package built on it.
- Times are written in UTC.
- A dry run writes no record.
