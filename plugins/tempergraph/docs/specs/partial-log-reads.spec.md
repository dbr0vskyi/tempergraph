# Partial log reads

## Purpose

`events` and `logs` print a log whole. A caller who wants only some records of a log of many megabytes names the kinds of record, the unit or the number of last lines it wants, so that a read gives what the caller asks for and no more. This spec owns the three options `--record`, `--unit` and `--last`, which add to the synopses of `events` ([EVT-B22](run-events.spec.md)) and of `logs` ([LOS-B14](local-observability-store.spec.md)); what each verb prints without them stays as those specs say.

## Depends on

- `local-observability-store.spec.md`: the logs verb and its kinds (LOS-B14)
- `run-events.spec.md`: the common record envelope (EVT-B8); the events verb (EVT-B22); follow from an offset (EVT-B3)

## Does not own

- What `events` and `logs` print with none of these options: `run-events.spec.md`, `local-observability-store.spec.md`
- The option `--since` of `events` and the option `--session` of `logs`: `run-events.spec.md`, `local-observability-store.spec.md`

## Behaviours

### PLR-B1 A log is read by kind of record

WHEN `events` ([EVT-B22](run-events.spec.md)), or `logs` with `--kind run` ([LOS-B14](local-observability-store.spec.md)), is given `--record <kind>` once or more THE engine CLI SHALL print only the run-log records ([EVT-B8](run-events.spec.md)) whose `kind` is one of the words given, in their order.

- GIVEN a run log with `gate`, `check` and `pause` records WHEN `events <thread> --record gate --record pause` runs THEN it prints the gate and pause records in order and no other
- GIVEN the same run log WHEN `events <thread>` runs without `--record` THEN it prints every record
- GIVEN a word that no record of the run log carries WHEN `events <thread> --record nosuchkind` runs THEN it prints nothing and exits 0

### PLR-B2 A log is read by unit

WHEN `events`, or `logs` with `--kind run`, is given `--unit <name>` THE engine CLI SHALL print only the records whose `unit` is that name, leaving out the records that name no unit.

- GIVEN records of units `a` and `b` and a record that names no unit WHEN `events <thread> --unit a` runs THEN it prints the records of `a` and no other
- GIVEN the same records WHEN `events <thread> --unit a --record check` runs THEN it prints the `check` records of `a`
- GIVEN a name that no record carries as its unit WHEN `events <thread> --unit nosuchunit` runs THEN it prints nothing and exits 0

### PLR-B3 A log is read from its end

WHEN `--last <n>` is given to `events`, or to `logs` with a `--kind`, THE engine CLI SHALL print only the last n records, or lines, that remain after `--since`, `--record` and `--unit` have chosen them, in their order.

- GIVEN a run log of 100 records WHEN `events <thread> --last 3` runs THEN it prints records 98 to 100
- GIVEN six `gate` records WHEN `events <thread> --record gate --last 3` runs THEN it prints the last three of them
- GIVEN a run that is still writing WHEN `events <thread> --last 3 --follow` runs THEN it prints the last three records and then each record the run writes after them

### PLR-B4 An option that does not apply is refused

WHEN `--record` or `--unit` is given to `logs` with a kind other than `run` or to `events` with `--activity`, `--last` is given to `logs` with no `--kind`, or `--last` has a value that is not a whole number above 0, THE engine CLI SHALL exit 2 naming the option, before it reads.

- GIVEN `logs <thread> --kind raw --session <key> --unit a` WHEN it runs THEN it exits 2 naming `--unit`
- GIVEN `events <thread> --last 0` WHEN it runs THEN it exits 2 naming `--last`
- GIVEN `logs <thread> --last 5` with no `--kind` WHEN it runs THEN it exits 2 naming `--last`

## Acceptance criteria

- PLR-AC1 (PLR-B1, PLR-B2, PLR-B3): On a fixture run log of records of several kinds and units, `events` and `logs --kind run` with each of the three options and with their combinations print exactly the records the options select, the last n only after the others have chosen, and with none of them print what they printed without the options; `--follow` ([EVT-B3](run-events.spec.md)) with `--record` or `--unit` prints only the matching records the run writes later
- PLR-AC2 (PLR-B3): `logs <thread> --kind check --session <unit>.<attempt> --last 3` on a fixture check output of ten lines prints its last three lines, and `logs` with each of the other kinds prints the last n lines of its file
- PLR-AC3 (PLR-B4): `--record` or `--unit` with a kind other than `run` or with `--activity`, `--last` with no `--kind`, and `--last` with 0, a negative number or a word each exit 2 naming the option and leave the state root's hash unchanged
