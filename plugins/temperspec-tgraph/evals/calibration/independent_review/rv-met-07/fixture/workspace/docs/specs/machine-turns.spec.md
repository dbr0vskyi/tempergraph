# Machine turns

Part of the buildturn sample project.

## Part 1

- A name holds letters, digits and dashes only.
- The lock is released when the command ends.
- The command reads its settings from the project file.
- WHEN a turn's wait is used up THE runner SHALL start no step, charge no budget, run each command by itself in order and then run the check.
- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.
