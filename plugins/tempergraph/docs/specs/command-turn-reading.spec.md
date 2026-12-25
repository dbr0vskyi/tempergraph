# Command turn reading

## Purpose

Who holds the machine's turn for long commands and which runs wait for it, read in one call. The turn belongs to the machine and not to a repository, so the read names each run's thread and state root. This spec owns that reading; who takes the turn, in which order and for how long are the rules of the specs named under `Does not own`.

## Depends on

- `command-turn-queue.spec.md`: the order of the runs that wait and their places (TRQ-B1, TRQ-B6)
- `command-turns.spec.md`: the machine's turn (TRN-B1)
- `durability-and-resume.spec.md`: the instant a wait began on a thread's row (DUR-B21)
- `engine-cli.spec.md`: read-only verbs (CLI-B8); machine output (CLI-B15)

## Does not own

- Who takes the turn: `command-turns.spec.md`
- The order in which the runs that wait take the turn, and the place and the holder that a waiting thread's own row and records hold: `command-turn-queue.spec.md`
- How long a hold lasts and when it ends: `command-turn-holds.spec.md`
- The line of `status` that names a thread's wait for the turn: `status-lines.spec.md`

## Behaviours

### TRR-B1 The run that holds the turn

WHEN `status --turn` is given THE engine CLI SHALL print the run that holds the machine's turn ([TRN-B1](command-turns.spec.md)), with its thread id and state root, the declared prefix of the command it took the turn for and the instant it took it, or print that no run holds the turn.

- GIVEN a run `w/h` whose long command took the turn at a known instant WHEN `status --turn` runs THEN it prints `w/h`, its state root, the declared prefix of that command and that instant
- GIVEN no run holds the turn WHEN `status --turn` runs THEN it prints that no run holds the turn and exits 0

### TRR-B2 The runs that wait, in order

WHEN `status --turn` is given and runs wait for the turn THE engine CLI SHALL print each of them in the order of their places ([TRQ-B1](command-turn-queue.spec.md)), with its place, its thread id and state root, the declared prefix of its waiting command and the instant its oldest open wait began ([DUR-B21](durability-and-resume.spec.md)).

- GIVEN a holder and three runs `a`, `b` and `c` that asked for the turn in that order WHEN `status --turn` runs THEN it prints `a` at place 1, `b` at place 2 and `c` at place 3, each with its prefix and the instant its wait began
- GIVEN a waiting run whose runner was lost WHEN `status --turn` runs THEN that run is not printed ([TRQ-B6](command-turn-queue.spec.md))

### TRR-B3 The JSON document of the turn

WHEN `status --turn --json` is given THE engine CLI SHALL print one JSON document with `schema_version` ([CLI-B15](engine-cli.spec.md)), `holder` (null when no run holds the turn) and `waiting`, holding the facts of TRR-B1 and TRR-B2 under the names `thread_id`, `state_root`, `prefix`, `since` and, for a waiting run, `place`.

- GIVEN the holder and the three runs of TRR-B2 WHEN `status --turn --json` runs THEN the document's first key is `schema_version`, `holder` names `w/h` and `waiting` holds three objects with `place` 1, 2 and 3 in that order
- GIVEN a command whose arguments hold a canary word WHEN the document is printed THEN no key holds the arguments of any command

### TRR-B4 The read changes nothing

WHEN `status --turn` reads the turn THE engine CLI SHALL change no file of the home folder or of the state root ([CLI-B8](engine-cli.spec.md)), create no lock file, take no turn and start no process, whoever holds the turn.

- GIVEN a holder and two waiting runs WHEN `status --turn` runs THEN every file under `locks/command-turn/` of the home folder keeps its hash and no file is created there

### TRR-B5 The turn is read alone

WHEN `--turn` is given with a selector or with an option of `status` other than `--json` THE engine CLI SHALL exit 2 naming `--turn` and that selector or option, before it reads anything.

- GIVEN `--turn` and a thread WHEN `status <thread> --turn` runs THEN it exits 2 naming the selector and `--turn`
- GIVEN `--turn` and `--short` WHEN `status` runs THEN it exits 2 naming both
- GIVEN `--turn` and `--json` WHEN `status` runs THEN it prints the JSON document of the turn

## Acceptance criteria

- TRR-AC1 (TRR-B1, TRR-B2): On a fixture home folder whose turn file names a live fixture run as holder and whose queue holds three fixture runs that asked in order, `status --turn` prints the holder with its prefix and the instant it took the turn and the three runs at places 1, 2 and 3 with their prefixes and wait starts, and on a home folder with no turn file it prints that no run holds the turn and exits 0
- TRR-AC2 (TRR-B3): `status --turn --json` of the same fixture prints one document whose first key is `schema_version`, whose `holder` and `waiting` hold the same facts as the text form, and none of whose keys holds the arguments of a command
- TRR-AC3 (TRR-B4): With the hash and size of every file of the fixture home folder and state root taken before and after, `status --turn` leaves them unchanged and creates no file
- TRR-AC4 (TRR-B5): `status --turn` with a selector, and with each of `--short`, `--full`, `--detail`, `--all-roots` and `--finished`, exits 2 naming `--turn` and that selector or option, and with `--json` prints the JSON document
