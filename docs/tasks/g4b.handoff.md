# Hand-off: g4b

## Problem

A gate's check gives each command the seconds that remain of one limit that a person declares or sets, so a command that is merely long, a suite that grew with the code, is killed and the gate pauses until a person raises the limit by hand. The task makes the seconds a command is given follow the durations the engine recorded for it, under a ceiling an operator lowers, records both numbers and the source of the longer one, and lets a person read before a run how close each gate's commands are to the limit.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/command-limit-from-recorded-durations.spec.md` (CLRD-B1, CLRD-B2, CLRD-B3, CLRD-B4, CLRD-B5): the seconds follow the recorded duration with a margin, under a ceiling that is a run setting, the check's limit moves with them and a preview gives none beyond the gate's limit. A new spec, because `check-time-limit.spec.md` would have passed 30 KB with the rules, and `check-contract-and-command-runs.spec.md` (15 bytes of room), `run-settings-and-overrides.spec.md` (39 bytes), `killed-commands.spec.md` and `command-turns.spec.md` (under 900 bytes each) could not hold them; `check-time-limit.spec.md` points to it (CLIM-B7)
- G2: the same new spec (CLRD-B6, CLRD-B7): the row holds the gate's `unit`, `gate_limit_s` and `limit_read_from_s` beside `limit_s`, and the `check` record holds `longer_limits`; KIL-B2 is not edited, for lack of room
- G3: the same new spec (CLRD-B2): only runs that finished alone give a recorded duration, so a run ended at its limit, a run that waited and a run that overlapped another run's hold of the turn raise no later limit
- G4: the same new spec (CLRD-B10, CLRD-B3): `run --check` and `config show` print each gate's limit in force, the longest recorded duration of its commands and a notice above `self_check_defer_share` (LTG-B4) of the limit
- G5: the same new spec (CLRD-B9) states what the shares are read against, and `commands-left-to-the-gate.spec.md` (LTG-B8) and `command-turns.spec.md` (TRN-B25) name it in place; LTG-B1's `limit_s` of a preview needs no change, because a preview gives no seconds beyond the gate's limit (CLRD-B5)
- G6: the same new spec (CLRD-B8 and its Purpose) states how the seconds beyond the gate's limit agree with the record `overrides-never-change-what-verifies-the-work`, which is not edited; `plugins/tempergraph/docs/adr/a-gate-limit-follows-the-recorded-durations-of-its-commands.adr.md` holds the reasons
- G7: no new existing-behaviour spec: LTG-B8 (latest run, heavy) and TRN-B25 (longest run, long) already state the two readings that the code makes (`run/checks.py` lines 510-541), and CHK-B10, CHK-B12, CHK-B16 and TRN-B5 state the deadline of a check; CLRD-B1 and CLRD-B4 state how the seconds given beyond that limit relate to them; the one rule no spec stated, that a row with neither `waited_s` nor `overlapped` reads as a run alone, is a scenario of CLRD-B2

## Uncertainties closed

- U1: Answered: the seconds are the command's own, not the check's. A check is a callable, so the commands it asks for are known only when it calls `run` (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 149-207), a command's seconds are the smaller of its own limit and what remains of one deadline (lines 182 and 243), that deadline is set once at the check's start (line 747) and a wait already moves it (lines 333-335, and `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` lines 208-212). A second run of the same command in one check, the run at the base (`checks.py` lines 217-269), is a separate start: a finished run leaves its row before its call returns (KIL-B22, `checks.py` lines 205-206 and 267-268), so the second start is given seconds from rows that include the first, and the check's limit moves again (CLRD-B4, second scenario). A limit for the whole check was set aside in the decision record
- U2: Answered: every thread of the workflow in the repository's state root, not the thread's own file only. The state root is the main checkout's `.tempergraph` folder, shared by the repository's threads and not by the machine (`plugins/tempergraph/engine/src/tempergraph/store/layout.py` lines 37-45), a thread's rows are at `runs/<workflow>/<task id>/command_runs.jsonl` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1985-1986), the engine reads one such file today (`checks.py` lines 482-499), and `run --check` creates no thread (`plugins/tempergraph/engine/src/tempergraph/cli/main.py` lines 645-724), so criterion 5 and the first run of a new thread can only read the rows of other threads. The rows of another workflow's threads are not read (open question 2)
- U3: Assumed: the margin is 1.25 (the reciprocal of the default of `self_check_defer_share`, 0.8, LTG-B4), the ceiling is the run setting `check_timeout_ceiling`, a multiple of the gate's limit from 1 to 4 with default 2, the notice share is `self_check_defer_share`, and the basis is the longest recorded duration. No document states them; the nearest values are the shares of LTG-B4 and TRN-B26. If wrong: the numbers of CLRD-B1, CLRD-B3 and CLRD-B10 change with their tests, no stored row depends on them, and a margin that needs tuning by operators becomes a setting
- U4: Answered: a run is alone when its row holds `waited_s` 0 and `overlapped` false, which every row's run holds for every command that ran (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 116-127; `checks.py` lines 191-198, 248-255 and 624-631) as KIL-B18 and KIL-B19 define them; a row that holds neither reads as a run alone (`checks.py` lines 593-594, tested for the read of an old document in `plugins/tempergraph/engine/tests/test_killed_command_facts.py` lines 243-248); CLRD-B2 states both
- U5: Answered: both shares are read against the gate's limit, never the seconds given. The seconds given are 1.25 times the recorded duration whenever they pass the limit, so a share below 0.8 would call every such command long and heavy, and a share above it none (`checks.py` lines 520-541 read the recorded run against `share * limit`); CLRD-B9 states the reading, LTG-B8 and TRN-B25 name it, and a preview gives no seconds beyond the gate's limit (CLRD-B5), so it leaves the same commands to the gate as before
- U6: Answered: a `retry` runs the command alone with the seconds CLRD-B1 gives it (KIL-B9 names it; `nodes.py` line 1809 passes the gate's limit today and `checks.py` lines 597-624 takes it as the limit); a resume reads the gate's limit in force (CLIM-B6, CLIM-B7, `settings.py` lines 942-943, tested in `plugins/tempergraph/engine/tests/test_check_time_limit.py` lines 295-308) and the seconds beyond it are computed at each start; a changed declared limit follows RST-B26, the workflow layers following the content resumed on; a limit a person sets is the floor whether it is larger or smaller than the recorded duration, and a person who needs no second beyond it sets the ceiling to 1 (CLRD-B3, third scenario)
- U7: Answered: the record is silent on a value the engine derives from a run's own rows; it puts limits, budgets and caps on the settable side and criteria, checks, the judge, flow and prompts on the other, and its assumption that an override cannot make a failing gate pass holds because a command that fails fails at every limit and one ended at its seconds pauses the gate (`plugins/tempergraph/docs/adr/overrides-never-change-what-verifies-the-work.adr.md` lines 14-16, 38 and 43; CLRD-B8). Assumption A2 of the note holds, so no owner decision is needed and the record is not edited
- U8: Answered: the longest. Criterion 5 names "the longest recorded duration", TRN-B25 reads the longest run (`checks.py` lines 532-541, tested in `plugins/tempergraph/engine/tests/test_long_command_rule.py` lines 58-68), and criterion 2's series grows, so the latest and the longest agree there; LTG-B8 keeps its reading of the latest run for heavy (`checks.py` lines 520-529, tested at lines 17-32)

## Changed documents

- `plugins/tempergraph/docs/specs/command-limit-from-recorded-durations.spec.md`: new
- `plugins/tempergraph/docs/adr/a-gate-limit-follows-the-recorded-durations-of-its-commands.adr.md`: new
- `plugins/tempergraph/docs/specs/check-time-limit.spec.md`: CLIM-B7 says a command is given more only as CLRD-B1 says; a `Depends on` row and a `Does not own` row
- `plugins/tempergraph/docs/specs/killed-commands.spec.md`: KIL-B9 says the run alone is given more only as CLRD-B1 says; a `Depends on` row
- `plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md`: LTG-B8 reads the gate's limit and names CLRD-B9; a `Depends on` row
- `plugins/tempergraph/docs/specs/command-turns.spec.md`: TRN-B25 names CLRD-B9; a `Depends on` row
- `plugins/tempergraph/docs/specs/README.md`: one line for the new spec
- `plugins/tempergraph/docs/adr/README.md`: one row for the new record
- `docs/tasks/g4b.handoff.md`: this note

## Decisions

- The triage note lists no owner decision (`Owner decisions` holds `None`), so none is answered or taken by default
- The criteria's "declared limit" is read as the gate's limit in force, the value `check_timeout_s` resolves to on any layer (CLIM-B7): a limit that a person sets is the floor of every command's seconds, as one that a workflow declares is
- The seconds beyond the gate's limit are the command's own and the check's limit moves with them (U1)
- The rows read are those of every thread of the workflow in the repository's state root (U2)
- The margin is 1.25, the ceiling `check_timeout_ceiling` is a multiple of the gate's limit from 1 to 4 with default 2, the notice share is `self_check_defer_share` and the basis is the longest run that finished alone (U3, U8)
- The shares of heavy and long are read against the gate's limit (U5)
- A longer limit is on the settable side of the override record and needs no change to it (U7)

## Inferred behaviours

- CLRD-B2: the rows of every thread of the workflow in the state root, and that a row with neither fact counts, are read in `plugins/tempergraph/engine/src/tempergraph/store/layout.py` (lines 37-45), `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1985-1986) and `checks.py` (lines 482-499 and 593-594, tested in `tests/test_killed_command_facts.py` lines 243-248); the task asks for the recorded duration and "this machine", not for this scope
- CLRD-B4: a limit moved by the seconds given follows the wait of TRN-B5, read in `checks.py` (lines 333-342) and `check_worker.py` (lines 208-212), and the design the task proposes ("the check's deadline moved by the same seconds")
- CLRD-B5: read in `checks.py` (lines 183-189 and 352-363) with LTG-B3 and CHK-B17; the task says previews leave the same commands to the gate as before
- CLRD-B6: the `unit` of the row is needed by criterion 5 for "each gate"; a preview's killed row already holds `unit` in `checks.py` (lines 271-275)
- CLRD-B9: the task asks that the spec say what "long" is read from; the rule follows from the arithmetic of U5

## Open questions

- The margin and the ceiling: a) a margin of 1.25 and a default ceiling of 2; b) a margin of 1.5 and a default ceiling of 2; c) a margin of 1.25 and a default ceiling of 3. Until answered: a (the plan does not wait for the answer)
- The rows read: a) every thread of the workflow; b) every thread of every workflow in the state root; c) the thread's own, which leaves a first run in a new thread and `run --check` with nothing to read. Until answered: a
- The basis: a) the longest run that finished alone; b) the longest of the latest runs, which needs a time on each row. Under a one slow run that no overlap explains keeps its command's seconds raised. Until answered: a

## Left to the plan

- U9: the format and the place of the reading before a run in `run --check` and `config show` (the members of the document and the text of the notice), and that it changes no exit code
- How the parent of the check worker learns the seconds a command was given, so that the worker is ended 30 s after the moved limit (CLRD-B4); today the parent knows `check_timeout_s` and the waits it is told of
- The order inside a start: the seconds are read before `min_start_s` is tested (`checks.py` lines 168 and 224), so that the test meets the moved limit
- The cost of reading the `command_runs.jsonl` of every thread at each command start (an index or a cache), a row cut short by an append in progress, an unreadable file, and rows of threads removed by hand
- The new key `check_timeout_ceiling`: its catalog entry, its row in `config show` and in `settings_resolved`, the `Gate` default, the outcome gate, and the guides that list the keys
- A row's `unit` for a script's command (null) and for a map item's command (the map unit)
- Whether the pause entry (KIL-B6) and the detail line (KIL-B21) show the gate's limit and the source: no criterion asks, and `killed-commands.spec.md` has about 0.7 KB of room
- KIL-B12's scenario and KIL-AC7 and KIL-AC8 state `limit_s` equal to the gate's limit for fixtures with no recorded run; they stay true under CLRD-B1 and were not edited. CHK-B12 and CHK-B16 were not edited for lack of room: CLRD-B1 and CLRD-B4 state the seconds beyond the limit as TRN-B5 states a wait, and the plan may add a pointer there with a compression elsewhere
- Existing tests that assert `limit_s` equal to the gate's limit (`tests/test_check_time_limit.py`, `tests/test_command_killed.py`) need fixtures with no recorded run longer than 0.8 of the limit, and rows written before this change hold no `unit`, so the reading shows nothing for them
- The package record that says a suite over half the check's limit cannot be compared with its run at the base: with CLRD-B4 the run at the base is given seconds of its own, and that record and the package's own limit are a package request

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 74 and 108): the preview prints `limit_s` and runs the worker under `check_timeout_s` or 1800, which CLRD-B5 keeps
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 27, 31-66, 124-149 and 171-230): the worker's limit, the context document with the shares and the waits that extend the wall-clock limit
- `plugins/tempergraph/engine/src/tempergraph/run/outcome.py` (lines 86-104 and 176): the outcome gate's limit and its 1800 default
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 675-678): prints `limit_s`, `waited_s` and `overlapped` of a pause entry
- `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 31 and 81-85): `waited_s` and `held_by_other`, the source of the facts that CLRD-B2 reads
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 341-343): reads the two shares into the check context
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 459-461) and `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 162 and 1029): the range of the gate's limit
- `plugins/tempergraph/engine/src/tempergraph/api.py` (line 154): the `Gate` default of 1800

## Reading list

- `plugins/tempergraph/docs/specs/command-limit-from-recorded-durations.spec.md` (CLRD-B1 to CLRD-B10, CLRD-AC1 to CLRD-AC9): the behaviours the plan implements
- `plugins/tempergraph/docs/adr/a-gate-limit-follows-the-recorded-durations-of-its-commands.adr.md` (Decision, Options considered, Assumptions): the reasons, the numbers and the options set aside
- `plugins/tempergraph/docs/specs/check-time-limit.spec.md` (CLIM-B1, CLIM-B5, CLIM-B7): the gate's limit and the limit a check, a preview and a run alone run under
- `plugins/tempergraph/docs/specs/killed-commands.spec.md` (KIL-B2, KIL-B7, KIL-B9, KIL-B12, KIL-B18, KIL-B19, KIL-B22): the row, its facts and the run alone
- `plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md` (LTG-B1, LTG-B3, LTG-B4, LTG-B8): heavy, the share and what a preview leaves
- `plugins/tempergraph/docs/specs/command-turns.spec.md` (TRN-B5, TRN-B25, TRN-B26): long, the share and a wait that counts against no limit
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B10, CHK-B12, CHK-B16, CHK-B17, CHK-B18): a command's limit, the worker, the preview and the run at the base
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` (RST-B9, RST-B22, RST-B26, RST-B31, RST-B32): layers, resume, `config show` and refusals before spend
- `plugins/tempergraph/docs/adr/overrides-never-change-what-verifies-the-work.adr.md` (lines 14-16, 38, 43): the record that CLRD-B8 agrees with; not edited
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 113-137, 149-269, 284-307, 320-342, 482-541, 555-569, 580-643, 671-693, 743-761): the seconds of a command, the deadline, the rows and their readers, the run alone
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 27, 124-149, 171-230): the worker's limit and how waits move it
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1215-1247, 1699-1735, 1793-1815, 1962-1986): the `check` record, the run alone and the store path
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 94-130 and 199-244): the fields of a run and the limit given to the process
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 186-246, 738-758 and 942-968): the catalog and where the gate's limit is resolved
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 645-724 and 1321-1371): `run --check` and `config show`
- `plugins/tempergraph/engine/src/tempergraph/store/layout.py` (lines 37-66 and 123-124): the state root and the run folder
- `plugins/tempergraph/engine/tests/test_check_time_limit.py` (lines 253-270, 295-309, 351-410): fixtures of limits of seconds, the preview and the run alone
- `plugins/tempergraph/engine/tests/test_long_command_rule.py` (lines 17-32 and 58-68): the heavy and long readings
- `plugins/tempergraph/engine/tests/test_killed_command_facts.py` (lines 232-248): rows with and without the facts
