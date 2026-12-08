The aggregate verb refuses an unwritable output path and a float schema version with a stated reason, its tests carry their ids, and the pause of a killed command names the limit it was given and where it came from (issues: #487, #502; related #462, #450)

Ready (2026-12-09), light. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan: `run-statistics-aggregate.spec.md` (RSA-B2, RSA-B8, RSA-B18, RSA-AC12); `command-limit-from-recorded-durations.spec.md` (CLRD-B4, CLRD-B6, CLRD-B7, CLRD-AC4, CLRD-AC6); the killed-command entries are KIL-B4, KIL-B6 and KIL-B7.

## Measured

- `cli/aggregate_cli.py` (line 69): `_write(_path(env, a.out), data)` has no `OSError` handling (`_write` is at line 36). Every other refusal of the verb writes `tempergraph: refused: <reason>` and exits 2 (`ExitCode.USAGE`); a path under a file or a full disk raised `FileExistsError` and the verb exited 1 with `internal error` (landing review of `ss4`, finding 4, reproduced).
- `observe/published_rows.py`: `SCHEMA_VERSIONS = (1,)` (line 45) and `_read_row` (line 116) tests `row.get("schema_version") not in SCHEMA_VERSIONS` and then for a bool; `1.0 in (1,)` is true, so a float `1.0` is read as version 1 (finding 6, reproduced).
- `tests/test_aggregate_verb.py`, the commit-id test (line 163 comment `AC 3`, `test_ac3_commit_that_is_not_hexadecimal_is_refused`) carries no `RSA-AC12` or `RSA-B18`; the clock test of that file patches `time` and not `datetime.now`, so it does not prove RSA-B2 as the old test did (finding 7).
- `run/checks.py` `killed_commands` (lines 772 to 783): the pause entry carries `prefix`, `cwd`, `at_base`, `limit_s`, `elapsed_s`, `last_finished_s`, `output_path`, `waited_s`, `overlapped`, `reported_failure`. The gate's limit and where the limit was read from (configured or learned) are only in the run row and the check record (`gate_limit_s`, `limit_read_from_s`, `longer_limits`, line 712), not in the entry a person reads at the pause (review of `g4b`, finding 3).
- `tests/test_check_time_limit.py` sets `<unit>.check_timeout_s` (lines 40 and 41) and `tests/test_command_limit_from_recorded_durations.py` covers the learned limit; no test sets both, and none covers a learned limit after a wait for the turn (finding 7).

## Acceptance criteria

1. `aggregate --out <path>` with a path that cannot be written (a path under a file, a folder that cannot be created) exits 2 with one line `tempergraph: refused: <reason>`, writes no file and prints no traceback; the spec states it as a behaviour with its acceptance id, and the verb stays read-only otherwise.
2. A row whose `schema_version` is a float such as `1.0` (and `true`) is refused as a version the reader does not know, like a string; an integer 1 is read as before; a change note states the change from the old script.
3. The two test-id gaps are closed: the commit-id test carries `RSA-AC12` and `RSA-B18`, and the clock test also makes the date read from `datetime.now` differ, so it fails if the build reads the clock.
4. The pause entry of a killed command names the limit it was given (the gate's limit and the seconds the command got) and where that limit was read from (`configured` or `learned`), as numbers and a word only, with no argument text; `why` and `status` show them unchanged in form.
5. A fixture with an explicit `<unit>.check_timeout_s` and a recorded duration shows the limit the command is given (the stated floor behaviour) and its origin, and a second fixture shows a learned limit after the command waited for the machine's turn (the wait is not counted against it, TRN-B5).

The specs state the behaviour within their byte budgets, each new test carries the id it proves, and the engine test files named below, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a short human `line` and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_aggregate_verb.py tests/test_check_time_limit.py tests/test_command_limit_from_recorded_durations.py tests/test_command_limit_reading.py tests/test_spec_budget.py tests/test_spec_form.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked on trunk: `cli/aggregate_cli.py`, `observe/published_rows.py`, `run/checks.py` (`_entries`, `killed_commands`); discovery may choose otherwise and says why.

- Catch `OSError` around the write, name the reason class and the path, return `ExitCode.USAGE`.
- Compare the type of `schema_version` (`type(v) is int`) before the membership test.
- Add `gate_limit_s` and `limit_read_from` to the keys of the entry, from the run row that already holds them.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Needs a design decision, named here and left on #502: a recorded duration that ages out (a window or a count of runs) and how a one-off slow solo run is kept from raising a workflow's limits for good; how the overlap flag sees a slowdown by step sessions. The old script's equality with the float form is changed on purpose by criterion 2 only. Nothing else of the aggregate's groups or figures changes.

Likely files: `cli/aggregate_cli.py`, `observe/published_rows.py`, `run/checks.py`, `observe/detail.py` (only if `why` reads the entry), `run-statistics-aggregate.spec.md`, `command-limit-from-recorded-durations.spec.md`, the killed-command spec that holds KIL-B4, engine tests; the version files and one change note.

Must not run beside: a request that edits `run/checks.py` or `run/command_turn.py` (`g5`, `r3-suite-reuse`, `a2`, `i303`, `i211a`, `i255b`, #438, #439), `command-limit-from-recorded-durations.spec.md` (`g4b` follow-ups), `observe/published_rows.py` (`ss1` to `ss3`). May run beside a package-only run and `q1` to `q6`, `o1b` and `o2` (`q2` edits `run/checks.py`: not beside `q2`). Cost class: light.

After it lands: #487 is closed; #502 stays open for the recorded duration that ages out.
