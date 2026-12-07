# Observability

Part of the hooktime sample project.

## Part 1

- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.
| 7.4 | The detail view of a 4 000-record log is built in under 250 ms | tests/test_details.py |
- The state folder is created on first use.

## Part 2

- A command that changes nothing prints nothing.
