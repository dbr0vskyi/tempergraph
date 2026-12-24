# Command turns for short commands

## Purpose

A repository declares a long command by its first words ([TRN-B27](command-turns.spec.md)), and a command that names a few test files begins with the same words as the whole suite. Measured on 14 threads over four days, 139 of 178 turns taken were commands that ran under 10 minutes and they waited 45.5 hours behind one-hour suites. This spec owns which declared commands are short, so that they take no turn: what a thread's records and a declared form show, the slots that bound short commands beside the turn, how a short command's wait is recorded and left to the gate by a preview, the closed word that tells why a command took or did not take the turn, the key of a command's stored run, taken when it starts, and the two run settings. The whole-suite commands take the turn as before. The reasons are in [ADR `a-short-command-takes-a-slot-and-not-the-machines-turn`](../adr/a-short-command-takes-a-slot-and-not-the-machines-turn.adr.md).

## Depends on

- `command-turns.spec.md`: long commands (TRN-B25, TRN-B27), the wait and its bound (TRN-B6, TRN-B7), a spent wait (TRN-B8, TRN-B9), the record of a wait (TRN-B15), the preview (TRN-B16)
- `command-run-reuse.spec.md`: the key of a stored run (CRR-B1)
- `check-contract-and-command-runs.spec.md`: the repository's command declaration (CHK-B11), reuse (CHK-B13), the check's commands (CRR-B5)
- `command-limit-from-recorded-durations.spec.md`: the seconds a share is read against (CLRD-B9)
- `run-settings-and-overrides.spec.md`: layers and refusals (RST-B22, RST-B32)

## Does not own

- Which commands are long, the order of waiting runs, and who holds the turn: `command-turns.spec.md`, `command-turn-queue.spec.md`
- What `status`, `why` and `events` print of a wait: `durability-and-resume.spec.md`, `stop-document.spec.md`, `run-events.spec.md`

## Behaviours

### TRS-B1 A declared command that names a path and that the thread's records show short is short

WHEN a command begins with a prefix under `long_commands`, the words after the longest such prefix name at least one path that exists in the workspace (a word that starts with `-` is an option and the word after it its value, so neither names a path), and the thread's `command_runs.jsonl` holds a run of the same command (KIL-B7) none of which was killed or ended at its limit and the longest of which took at most `command_turn_short_share` times the seconds it can be given (TRN-B25) THE engine SHALL call it short and start it without the machine's turn; a run that finished with any exit code, a failure within the threshold included, counts; a command that is a listed prefix alone, or a listed prefix followed by options alone, names no path, is the whole suite and is long whatever its records say.

- GIVEN `make test` under `long_commands`, a share of 0.25, 100 s that `make test unit` can be given, an existing file `unit` and a record of it of 20 s WHEN it is about to start while another run holds the turn THEN it starts at once, and `make test`, `make test -q` and `make test -q -x` with a failed record of 2 s each wait
- GIVEN `make test unit -q` and a failed record of 2 s WHEN it is about to start THEN it is short, and with a second record of 60 s or one killed at its limit it is long

### TRS-B2 A declared command that names only declared test files is short

WHEN a command begins with a prefix under `long_commands`, no record of it exists, and its words are an entry of `test_file_commands` in `tempergraph.commands.json` (with the same leading `cd <folder> &&`) followed by one to `command_turn_short_files` words that are each a plain relative path of a file of the workspace, with or without a `::` suffix, THE engine SHALL call it short; a word that is an option, a folder, a path outside the workspace or a file that is not there makes it long, and a record that shows it long makes it long (TRS-B1).

- GIVEN the entry `python -m pytest`, two existing files and `command_turn_short_files` 2 WHEN `python -m pytest a.py b.py` is about to start THEN it is short, and with a third file, with `-x`, with a folder or with a file that does not exist it is long
- GIVEN that command and a record of 400 s of the 1,000 s it can be given WHEN it is about to start THEN it is long

### TRS-B3 Short commands run in a bounded number of slots

WHEN a short command is about to start THE engine SHALL start it only while fewer than `command_turn_short_slots` short commands of other runs hold a slot, holding one slot until the command ends or its run is gone, and a command of a run that already holds a slot waits for none.

- GIVEN two other runs that hold a slot and `command_turn_short_slots` 2 WHEN a short command asks THEN it waits, and starts within 5 seconds after one of them ends
- GIVEN one other run that holds a slot, a slot count of 1 and a short command of a run that holds a slot itself WHEN it asks THEN it starts without a wait
- GIVEN a run whose slot is held and whose runner was killed WHEN another short command asks THEN it starts within 5 seconds

### TRS-B4 A wait for a slot is recorded and bounded like a wait for the turn

WHEN a short command finds no free slot THE engine SHALL write the `turn_wait` records of TRN-B15 for it, count the seconds it waited against no limit (TRN-B5), and end the wait at `command_turn_wait_s` seconds as TRN-B7 ends a wait, returning its run not started and marked `turn_spent`, with the same pause (TRN-B9).

- GIVEN no free slot and `command_turn_wait_s` 2 WHEN a short command asks THEN its records are `waiting` and `spent`, its run is marked `turn_spent` and no process started
- GIVEN a free slot WHEN a short command asks THEN no `turn_wait` record is written

### TRS-B5 A preview starts a short command only in a free slot

WHEN the check preview is about to start a short command THE preview SHALL start it only if a slot is free, and otherwise leave it to the gate without a wait ([TRN-B16](command-turns.spec.md)).

- GIVEN no free slot WHEN a preview asks for a short command THEN it is marked `left_to_gate`, no process starts and no `turn_wait` record is written
- GIVEN a free slot WHEN a preview asks THEN it starts

### TRS-B6 A command says why it took or did not take the turn

WHEN a command is about to start and the repository declares it long or the thread has a record of it THE engine SHALL give its run, its `turn_wait` records and its entry in the `check` record's `commands` the word `turn` (`why` in the wait records), one of `declared` (long by its declaration), `recorded_long`, `recorded_short` or `listed_files` (short, TRS-B1 and TRS-B2), with `waited_s` in the entry when it waited, and give none to any other command.

- GIVEN a declared command with no record and no form that waits and is spent WHEN the log is read THEN its records and its run hold `declared`
- GIVEN a command with no declaration and no record WHEN its run is read THEN it holds no `turn`

### TRS-B7 The key of a stored run names the tree the command ran on

WHEN a command that asked for reuse starts after a wait THE engine SHALL take its key (CRR-B1) again at the start, store the run under that key, and mark the run and its entry `tree_moved` when the key differs from the one taken at the ask, so that the command runs on the tree as it is then and no key names a tree it did not run on.

- GIVEN a command that waits for the turn and a file changed during the wait WHEN it ends THEN the stored key is that of the tree after the change, the run and its entry are marked `tree_moved`, and a later call on the first tree does not find the row
- GIVEN a wait during which nothing changed WHEN it ends THEN no `tree_moved` is written

### TRS-B8 The bounds are run settings

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the keys `command_turn_short_files`, a whole number from 1 to 1,000, default 40, and `command_turn_short_slots`, a whole number from 1 to 16, default 2, which a settings file or a profile sets and the flag layer overrides ([RST-B22](run-settings-and-overrides.spec.md)); a value outside the range is refused `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md)).

- GIVEN no layer sets them WHEN a run starts THEN they are 40 and 2
- GIVEN `--set run.command_turn_short_slots=0` or `=17` WHEN it is validated THEN it is refused, and 1 and 16 are accepted

## Acceptance criteria

- TRS-AC1 (TRS-B1): A fixture command under a declared prefix with a recorded run within the share starts at once while another run holds the turn, with no `turn_wait` record, one with no record waits, one recorded over the share or killed waits, a command that is the prefix alone, or the prefix with options alone (`-q`, `-q -x`), waits whatever its records say, including a failed record of 2 s, and one that names an existing file starts after such a record, and a command recorded short that then runs past the share waits at its next start
- TRS-AC2 (TRS-B2): A fixture repository whose file lists a form starts a command that names only existing files of it, within `command_turn_short_files`, at once beside a holder, and takes the turn for one with an option, a folder, a missing file, a path outside the workspace or too many files, for one a record shows long, and for a file with no form
- TRS-AC3 (TRS-B3, TRS-B5): With two other runs holding slots a fixture short command waits and starts when one ends, a command of its own run's slot never waits, a slot of a gone run is free within 5 seconds, a slot is freed when the command ends, and a preview leaves the command to the gate while no slot is free and starts it after
- TRS-AC4 (TRS-B4): A fixture short command with no free slot and `command_turn_wait_s` 2 writes `waiting` and `spent`, returns a run marked `turn_spent` that started no process, and writes no record when a slot is free
- TRS-AC5 (TRS-B6): The runs, the wait records and the check entries of fixture commands hold the closed word for each of the four ways and none for a command nothing declares or records, and the entry holds `waited_s` only for a command that waited
- TRS-AC6 (TRS-B7): A fixture command that waits while a test changes a file stores its run under the key of the changed tree, marks it `tree_moved`, and a fixture wait with no change leaves no mark
- TRS-AC7 (TRS-B8): The two keys hold 40 and 2 by default, refuse 0 and one more than their top, and accept 1 and their top
