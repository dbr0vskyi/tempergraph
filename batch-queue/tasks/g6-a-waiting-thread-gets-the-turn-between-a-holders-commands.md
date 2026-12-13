A run that waits for the machine's turn takes it as soon as the holder's last live command has ended, also when a command of the holder ended with its session or its worker and its hold was never given up, and a hold that could not be given up is recorded (issue: #439; related #400, #437, #440)

Ready (2026-12-13), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `command-turns.spec.md`: TRN-B1 (a long command starts only in the turn), TRN-B3 (the turn is freed when its last command ends, within 5 seconds), TRN-B4 (a holder that is gone frees the turn), TRN-B16 (a preview takes the turn only when free, holds it until its command ends), TRN-B17, TRN-B18 (the commands of one run share its turn). `command-turn-queue.spec.md`: TRQ-B1 (the turn goes to the run that has waited longest), TRQ-B5, TRQ-B6. `check-contract-and-command-runs.spec.md`: CHK-B17 (the check preview and its ticket), CHK-B15 (a worker ended at its limit).
- Decision records `the-turn-goes-to-the-longest-waiter-and-a-wait-ends-when-it-stalls` (it says the death of a holder, issue 439, is not settled there; its constraint C3 says a gone holder frees the turn and every wait ends in finite time) and `a-long-command-takes-a-turn-that-every-run-on-the-machine-shares`. No conflict is known: TRN-B3 and TRQ-B1 already promise what is missing; the gap is a hold that no command stands behind while the holder's run lives, which TRN-B4 (decided by the run lock) does not see.
- Safety stays: at most one long command at a time on the machine across runs, as today. Nothing here may start a long command of another run while a live long command of the holding run runs.

## Measured

Base: trunk `40f9abb05`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/run/`. Two threads of one workflow on one machine, 2026-12-12, called A and B (record sequence numbers of their run logs; times UTC). B set `run.command_turn_wait_s` to 14400.

- B asked for its first suite of the `code` unit at 16:32:58 (`turn_wait` `waiting`, seq 266): `place` 1, `ahead` 0, `holder` A. It was not served for 14400.001 s; the wait ended `spent` at 20:32:58 (seq 267) and the gate paused `machine_busy`. The queue held B alone, at place 1, the whole time (issue #439, comment of 2026-12-12).
- In that span A ended its suite at 16:39:46 (check record seq 362), 17:50:09 (371) and 19:32:20 (381), and A had no command at all from 16:39:46 to 17:09:51, from 17:50:09 to 18:50:58 and from 19:32:20 to 19:59:11 (step sessions and judges only). A started 3 suites in the span (about 17:10, 18:51 and 19:59), each 2,300 to 2,550 s, and every one of A's suite rows has `waited_s` 0.0: A never waited, B was never given a turn between them. A wrote no `turn_wait` record.
- The issue's comment shows the turn file with A as holder, 4 tokens and a `since` of 324 minutes at about 20:22, that is a start at about 14:58, which is the minute the first check preview of A's `code` unit began its third command (the full suite). A's step session of that attempt ended at 15:17:33; the output of that preview command stops at 15:17:24 and no stored run row exists for it. The same holds for the third command of 3 more of A's 6 previews of the `code` unit (4 of 6, each ending within 6 seconds before its step session ended: 17:09:09 against 17:09:14 for the second). The previews of A's `discovery` unit hold no such command.
- Not verified: which 4 tokens the turn file held (the file is not kept), and that the processes of those commands ended. The link between the unreleased previews and the held turn is the match of times and counts above.
- B's second wait (retry, `waiting` seq 296 at 22:08:56) ended `taken` at 22:41:54 (seq 297, `waited_s` 1,977.772), 8 s before A's check record (seq 477, 22:42:02) and 108 s before A's pause at 22:43:30. A's segment 3 had started at 21:54:55, a new runner. So the records show the turn passing at the end of a command in a runner that began after the leak, not at A's pause.
- In the source: `command_turn.py` near line 53 (`_held`) decides a hold only by the holder's run lock; near line 130 (`_step`) a command of the holder's own thread joins whatever the queue holds and adds its token; a token leaves only through `release` (near line 320), which a preview's worker calls in `check_worker.py` near line 188 after its commands, and which a worker ended by a signal never reaches. `nodes.py` near line 797 closes the preview ticket with its attempt and releases no token. `checks.py` near line 483 (`_preview_take`) takes the turn for a preview's long command with a token the worker made.
- Existing capability: none frees such a hold. `command_turn_wait_s` only ends the waiter's wait. No spec behaviour or verb covers a hold left by a command that ended with its session; issue #439 states the same need for a dead owner and criterion 1 of #439 is not built.

## Acceptance criteria

1. A run that waits for the turn takes it within 5 seconds after the last long command of the holding run that is still alive has ended, whether or not the holder's run is alive, and whether or not the command that ended gave up its hold (TRN-B3, TRQ-B1). A fixture holds the turn for run A by a long command of a check preview whose worker is ended with a signal before the command finishes, leaves A's runner alive with no command for a while, and shows that run B's long command, waiting at place 1, starts within 5 seconds after the end of A's last live command, and that a long command that A asks for meanwhile queues behind B.
2. A preview that ends with its step session leaves the turn free: when the session of an attempt ends and the preview's command was still running, the turn is free within 5 seconds (or the command is still running and holds it until the process ends, as TRN-B16 says), so that A's gate command of the same attempt starts in the turn like any other command and B is served between them if it waits. A fixture shows both orders: a preview command that ended with its session, and one that is still alive after it.
3. A hold that cannot be given up is not dropped silently: when a command's end finds the turn's file locked for longer than the engine waits for it, either the hold is given up at the next look of any run or the run log of the holder writes a record that names the thread and the command's declared prefix, never its arguments, and `status --detail` of a waiting run shows that its holder holds the turn with no live command. A fixture holds the file's lock beyond that wait and shows one of the two.
4. Every other behaviour of the turn is as on the base: the order of the queue and the places (TRQ-B1 to TRQ-B6), the sharing of the turn among the items of one run (TRN-B18), a holder that is gone (TRN-B4), the wait and its bound (TRN-B5 to TRN-B8), the preview that leaves a command to the gate when another run holds (TRN-B16), and at most one long command at a time across runs; proven by the existing tests unchanged. Tests that change: an existing assertion may change only where it pinned that a hold given by a command that ended with its worker or session stays in the turn file until its run ends, or pinned that a preview's ticket closes without a release; each such assertion is listed in the report with the criterion of this request that replaces it; a change to any other existing assertion is a finding.

The specs state the behaviour within their byte budgets (`command-turns.spec.md` is near its budget; a split is allowed where the budget check says so), each new test carries the id of the spec criterion it proves, and the engine test files named below, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note, with a human `line` of at most 25 words and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_command_turn.py tests/test_command_turn_queue.py tests/test_command_turn_queue_runs.py tests/test_command_turn_worker.py tests/test_command_turn_overlap.py tests/test_command_turn_checks.py tests/test_command_turn_gate.py tests/test_command_turn_runs.py tests/test_command_turn_status.py tests/test_contract_tables.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- A hold names the process that took it, and a look at the turn leaves out the holds whose process no longer exists, so a hold with no process behind it never outlives its command; or the engine gives up the preview's token where it closes the ticket after every session (the proposal of issue #439).
- A release that finds the file locked is retried at the next look or written as a record.
- The queue's rule of service (TRQ-B1) and the sharing among a run's items (TRN-B18) are not touched.

## Out of scope

- A holder whose live command runs longer than `command_turn_wait_s` (decided: the waiter is paused, F9 of the decision record).
- Giving a waiter the turn ahead of a second live command of the same run (TRN-B18 shares the turn among a run's items by decision).
- A bound for the wait that ends sooner, and the value an operator sets for it.
- A command of a repository that is not long.

Likely files: `engine/src/tempergraph/run/command_turn.py`, `run/check_worker.py`, `run/checks.py`, `run/nodes.py` (the preview ticket's close, near line 797), `durability/status.py` (criterion 3), `docs/specs/command-turns.spec.md`, `command-turn-queue.spec.md`, tests beside them, one change note.

Must not run beside a run that edits `run/command_turn.py`, `run/check_worker.py` or the preview's ticket in `run/nodes.py`. May run beside a package-only run and beside a run that edits `improve/`.
