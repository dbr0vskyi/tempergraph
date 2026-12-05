Two runs on one machine do not run their long commands at the same time, also the first time a command runs and also when it finishes well inside its limit, with no operator staggering them; a run alone on the machine starts every command at once and its records are unchanged (issue: #437; follow-up of #400; related #189)

Ready (2026-12-04), to launch when `g1` has landed (it builds on the machine's turn of #400). First in slot 2: it removes the by-hand staggering of code and outcome gates. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository. Decided by the owner (2026-12-05, D40, was Q31: "Yes, command first start can be waited"): criterion 2 lets a first start wait, which reverses one clause of criterion 4 of `g1` (first point below).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- The record `a-long-command-takes-a-turn-that-every-run-on-the-machine-shares` (written by the run of `g1`; it carries no status line and has no row in `docs/adr/README.md`; treat its body as accepted). It gives up its force F5 ("the first start of a command that has no record is protected") and refuses "every command takes the turn" for its constraint C2, whose source is one clause of criterion 4 of `g1`: "a command the engine does not know to be long is never made to wait". Criterion 2 below asks for what F5 gave up. The rest of C2 (a run alone is unchanged) stays and is criterion 4 below. The record's body is not edited: a superseding record, or a new record with a pointer line, states what changes and why.
- `command-turns.spec.md`: TRN-B2 (its first scenario: a command with no run in the thread's records starts without a wait while another run holds the turn), TRN-AC1, TRN-B16 (a preview waits for nothing: this stays). `commands-left-to-the-gate.spec.md`: LTG-B8 and LTG-AC8 (no row means not long; long is over `self_check_defer_share` of the seconds the command can be given), LTG-B3 and LTG-B4 (the same share decides what a preview leaves to the gate). The test `tests/test_command_turn_runs.py::test_a_run_with_no_record_of_its_command_is_not_made_to_wait` asserts the unprotected first start as intended. These behaviours are the spec's to change in this run; the accepted record `a-preview-leaves-a-command-that-cannot-finish-to-the-gate` is not.

## Measured

Branch `tg/temperspec/g1` (the landing of #400), landing review finding F1:

- A command takes the turn only when the latest row of the same command in its own thread's `command_runs.jsonl` was killed or ran over 0.8 (`self_check_defer_share`, `settings.py`) of the seconds it can be given (`run/checks.py`, `_long` and `is_long`). Every other command starts at once, whoever holds the turn.
- Recorded full-suite runs with a limit of about 1,800 s (threshold 1,440 s): thread `temperspec/i325` 1,206, 1,210, 1,262 and 1,339 s; thread `temperspec/o3` 1,381 and 1,435 s. Each thread's next suite run would start beside another run's suite. The measure in #400 itself (16 minutes alone of a 30 minute limit, 53 %) is below the share.
- The rule flips: one run inside the turn that ends under the threshold makes the next run "not long".
- The first run of a command in a thread has no row and takes no turn. A preview's command in the workspace returns before the turn is asked for: a long one is left to the gate, one that is not long starts with no turn (`run/checks.py`, the preview branch before `_preview_take`). The commands of a script unit run with a context that has no turn (`run/nodes.py`, the script unit's `CheckContext`).
- The test of criterion 1 of #400 seeds a 90 s row against a limit of 100 s, so it proves the case over the share only.
- Operator workaround named by the review, not verified: `--set run.self_check_defer_share=0.5`, at the price of previews leaving the suite to the gate.

## Acceptance criteria

1. Two fixture runs started together on one machine, each with a verification command whose recorded runs alone took between 0.5 and 0.8 of its limit, do not run those commands at the same time; neither command is killed at its limit, and no operator action and no setting comes between. The test seeds durations in that range, not a row over the limit.
2. The same holds the first time: with no record of the command in either run's thread, the two runs' commands, each taking most of its limit when run alone, do not run at the same time and neither is killed at its limit.
3. No long command of one run starts beside another run's long command by another way in: a command that a step's preview would start in the workspace and a command of a script unit either start in the machine's turn or are not started while another run holds it. A preview still never waits; a command it does not start is left to the gate.
4. A run alone on the machine is unchanged: each of its commands starts at once under the same limit, its records hold no wait, and with default settings its previews start and leave to the gate the same commands as before this change.
5. A command the spec calls short (the spec states the bound and what it is read from) starts without a wait while another run's long command holds the turn; every wait this request adds is shown, bounded and counted against no limit as the waits of #400 are (TRN-B5 to TRN-B9, TRN-B15).

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives fixture runs through `start`, nothing in the engine names a workflow, and the engine test files named below, `ruff check src tests` and `mypy` pass.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_command_turn_runs.py tests/test_command_turn_checks.py tests/test_command_turn_worker.py tests/test_commands_left_to_the_gate.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `command-turns.spec.md` (TRN-B1 to TRN-B24), `commands-left-to-the-gate.spec.md` (LTG-B1 to LTG-B8), `killed-commands.spec.md` (KIL-B9), `check-contract-and-command-runs.spec.md` (CHK-B12, CHK-B16, CHK-B17); the records named above and `observers-read-files-not-sockets`; `run/checks.py`, `run/command_turn.py`, `run/check_worker.py`, `run/nodes.py`, `settings.py`. Discovery may choose otherwise and says why.

- What takes the turn is told apart from what a preview leaves to the gate: a bound of its own for the turn (a share or a number of seconds), so that lowering it does not make previews leave more to the gate (criterion 4).
- For the first start, any of: a command with no record takes the turn (it is free for a run alone, so nothing waits there); the records of other threads of the machine for the same command are read; a repository may mark a command as long where it declares its commands. Each has a price for a short command's first start behind another run's long one; the spec says which commands are short and from what that is read (criterion 5).
- The latest row alone decides today; a rule over several rows, or one that stays "long" after a run inside the turn, ends the flip.
- A preview's workspace command asks for the turn as its at-base command already does (take it if free, else leave the command to the gate, TRN-B16); a script unit's context is given the turn.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

A stop request during a wait for the turn (#438); a token whose owner died in a live run (#439); `wait --any`, the order between waiters and the other points of #440; reuse of a passing suite (`r3-suite-reuse`, #347); a heavy command in a node of its own (#189); tests with a fixed wall-clock limit (#288); more than one turn on a machine with room for two.

Likely files: `run/checks.py`, `run/command_turn.py`, `run/check_worker.py`, `run/nodes.py` (the script unit's context), `settings.py` (if a bound is added), `command-turns.spec.md`, `commands-left-to-the-gate.spec.md`, a new engine decision record (and `docs/adr/README.md` if the run adds its row), `tests/test_command_turn_*.py`, `tests/test_commands_left_to_the_gate.py`; the version files and one change note.

Must not run beside: a request that edits the command runner or its turn (`run/checks.py`, `run/command_turn.py`, `run/check_worker.py`: `r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b`, and #438, #439, #440, which have no request file yet), `run/nodes.py` (`q3`, `e2`, `i295a`, `i295b`, #442), `settings.py` (`f9`, `i208b`, `e1`), or that adds an engine decision record or edits `docs/adr/README.md` (`h2a`, `p1`). May run beside a package-only run (`h1`, `q5`, `q6`, `q7`, `q8`) and beside `g3`. Expected lane: standard.

After it lands: the by-hand staggering of code and outcome gates ends (hand-over, "Rules added 2026-12-04"); `command_killed` pauses of two live runs and `turn_wait` records are counted over the next 10 pairs of runs and stated on #437 and #400; #400 is closed when the count shows no kill caused by another run.

Order: slot 2, first, when `g1` has landed. Not beside `h2a` (each adds an engine decision record): while one of the two is live the other slot takes its next request that shares no file (beside `g2`: `h1`; beside `h2a`: `g3`).
