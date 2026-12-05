A gate's time limit follows what its commands are known to take: a command that is merely long, with no other run on the machine, is not ended, the limit is not raised by hand as a suite grows, a command that never returns is still ended, and a person can read before a run how close each gate's commands are to its limit (issue: #450, part 2 of 2; related #400, #437, #288, #415)

Ready (2026-12-05), to launch when `g4a-gate-limit-settable-and-reported` and `g2` have landed. Slot 2, after `g2`. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository. Part 1 (`g4a`) makes the limit settable at every gate and makes a kill readable; this part removes the hand that sets it.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- The engine record `overrides-never-change-what-verifies-the-work` (treat its body as accepted). Its Decision (line 16) puts "limits, budgets and caps" on the settable side and "Criteria, checks" on the other; its assumption A1 (line 38) is that a setting "cannot make a failing gate pass". It speaks of a person's or a file's override, not of a value the engine derives from a run's own records. Criterion 4 below keeps A1 for a derived limit: more seconds never pass a command that fails, and a command ended at any limit pauses the gate (KIL-B4). Point for discovery, and for the owner if discovery finds the record refuses it: a run whose change makes a command slower is given more seconds by its own earlier rows. The record's body is not edited.
- `commands-left-to-the-gate.spec.md` LTG-B8, LTG-B3: a command is long when its latest run took more than `self_check_defer_share` of the seconds it can be given. When the seconds given follow the recorded duration, that share no longer tells a long command from a short one; `g2` (landed before this starts) may have given the machine's turn a bound of its own. The spec says what "long" is read from once the limit follows durations; previews leave the same commands to the gate as before for a command whose limit did not move.
- `command-turns.spec.md` TRN-B5 (a wait counts against no limit), `killed-commands.spec.md` KIL-B7 (the last finished duration), KIL-B9 (the run alone), `check-contract-and-command-runs.spec.md` CHK-B12, CHK-B16, and the behaviours `g4a` added for the settable limit and the facts of a kill. These are the specs' to change in this run.
- The package record `a-failing-command-the-change-did-not-cause-is-environmental` ("A suite that takes more than half of [the check's limit] cannot be compared"): a limit for the whole check that follows one run of a command still leaves no room for the run at the base. Discovery says whether the limit followed is the command's or the check's and what that means for a second run of the same command in one check; the package's record is not edited here.

## Measured

- The engine suite alone: 1,634.66 s on 2026-12-04 (5,176 passed, 22 skipped); earlier runs 1,206 to 1,435 s; it grows with every landing. Declared limit of the gate that ran it: 1,800 s for the whole check.
- Thread `temperspec/h2a` (#402): the suite was ended at 1,800 s three times in one visit, twice at the gate with no other run on the machine, the second after an operator's `retry` on an idle machine.
- Stop-gap in the `temperspec` package: 3,600 s on its code gate (commit `2849b00a`), a number chosen by hand; nothing compares a gate's limit with the recorded durations of the commands it bounds.
- The thread's `command_runs.jsonl` holds for each run `limit_s`, `duration_s` and `outcome`; the engine reads the latest row only, to call a command long (`run/checks.py`, `is_long`), and reads no other thread's rows.

## Acceptance criteria

1. A command whose finished runs with no other run on the machine are recorded at 0.9 of its gate's declared limit, and one recorded over it, is not ended when it next runs alone for its recorded duration plus the margin the spec states: the run finishes and the gate decides on its real result, with no operator action and no setting between. The tests seed the durations and use limits of seconds.
2. The limit does not have to be raised by hand as a command grows: over a series of fixture runs in which each finished run of the command takes a stated share longer than the one before, within the margin, none is ended at a limit, and no file and no setting is changed between them.
3. A command that never returns is still ended: the seconds the engine gives a command beyond its gate's declared limit never exceed a bound the spec states and an operator can lower, a fixture command that hangs is ended at that bound with its process tree, and a command with no finished run recorded has the declared limit.
4. A run does not loosen what verifies it, and a slower command is seen. A run ended at its limit and a run that waited or ran while another run's command held the machine's turn raise no later limit; a fixture command that fails still fails the gate with the longer limit; when a command is given more seconds than its gate's declared limit, the command's row and the check's record hold both numbers and what the longer one was read from. A spec states how this agrees with the record `overrides-never-change-what-verifies-the-work`.
5. Before a run starts, a person can read for each gate that runs commands the limit in force and the longest recorded duration of the commands it runs on this machine, and is told when the second is above a stated share of the first; a fixture with a seeded duration above the share shows the notice, and one below it shows none.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives fixture runs through `start`, the tests use no suite of real duration, nothing in the engine names a workflow, and the engine test files named below, `ruff check src tests` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_command_killed.py tests/test_checks.py tests/test_settings.py tests/test_commands_left_to_the_gate.py tests/test_command_turn_checks.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked on trunk: `run/checks.py` (`is_long`, `store_rows`, the deadline of a check), `settings.py`, the specs and records named above. Discovery may choose otherwise and says why.

- The seconds given: the larger of the declared limit and the longest (or a high share of the latest few) finished durations recorded alone, times a margin, under a ceiling that is a run setting; for the command, with the check's deadline moved by the same seconds, or for the whole check.
- Which rows count: the thread's own; or the rows of every thread of the machine for the same command and folder, so a first run in a new thread already knows the duration (the state root is per machine; other threads' rows are read as files, record `observers-read-files-not-sockets`).
- "Alone" read from the facts `g4a` records for a run (whether another run's command held or waited for the turn).
- The reading of criterion 5 in `run --check` and `config show`, beside the limit's source.
- With this in place, a kill with no other run on the machine means a command well past what it took before: whether such a pause still needs a person the first time (criterion 2 of #450) is counted after the landing, not built here.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Making the limit settable and the facts of a kill (`g4a`); long commands of two runs side by side (`g2`, #437); a run that continues without a person after a kill (counted after this lands; a request of its own if the count asks for it); the package's own limits and its record (a package request); making a suite shorter (#288); reuse of a passing suite (`r3-suite-reuse`); recurring killed commands in the repeat rule (#415).

Likely files: `run/checks.py`, `run/check_worker.py`, `run/nodes.py` (the run alone), `settings.py`, the verbs that print resolved settings, `killed-commands.spec.md`, `commands-left-to-the-gate.spec.md`, `check-contract-and-command-runs.spec.md` or the spec `g4a` added, `run-settings-and-overrides.spec.md`, engine tests; perhaps an engine decision record with its row in `docs/adr/README.md`; the version files and one change note.

Must not run beside: `g4a`, `g2`; a request that edits the command runner (`run/checks.py`, `run/check_worker.py`: `r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b`, #438, #439, #440), `run/nodes.py` (`q3`, `e2`, `i295a`, `i295b`, #442), `settings.py` (`f9`, `i208b`, `e1`), the check contract spec (`q1`, `q2`, `q3`, `q4`, `e1`); if it writes a decision record, a run that adds an engine decision record (`h2a`, `p1`, `j1a`). May run beside a package-only run (`d3`, `h1`, `q5`, `q6`, `q7`, `q8`), `m7`, `j1b`, `j1c`, `m5` and `m6`. Expected lane: standard.

After it lands: the operator's by-hand value for the outcome gate is dropped; `command_killed` pauses with no other run on the machine, and commands given more than their declared limit, are counted over the next 10 runs that change the engine and stated on #450; #450 is closed when the count shows no kill of a command that was merely long.

Order: slot 2, after `g2`. Not first, because `g4a` already lets a person give a long command its time; after `g2`, because both change what `run/checks.py` reads from a command's recorded runs (what is long, what waits), and this request states its rule on the rule `g2` leaves.
