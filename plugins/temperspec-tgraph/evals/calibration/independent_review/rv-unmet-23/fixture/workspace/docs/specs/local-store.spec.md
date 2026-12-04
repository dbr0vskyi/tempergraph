# Local store

Part of the bgstart sample project.

## Part 1

- A name holds letters, digits and dashes only.
- The lock is released when the command ends.
- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- The job folder holds the job log, the lock, the holder record and the checkpoint.
- Each record is one line of JSON with a time and a kind.

## Part 2

- A missing file is treated as an empty one.
