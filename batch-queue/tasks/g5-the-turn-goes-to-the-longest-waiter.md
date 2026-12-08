When several runs wait for the machine's turn, it goes to the one that has waited longest, a waiting run can see its place, and the bound of a wait fits the length of the queue (issue: #440; related #438, #439, #484, #486, #502)

Ready (2026-12-07), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- The accepted record `a-command-takes-the-machines-turn-only-when-known-or-declared-long` (it replaces `a-long-command-takes-a-turn-that-every-run-on-the-machine-shares` whole). Its force C1 forbids a socket and a daemon; C3 says a wait is bounded, counts against no limit, pauses the gate without spending a kill retry, and a gone holder frees the turn. A queue kept in files is within C1; the bound of C3 stays. Neither record is rewritten: a new record or a pointer line only.
- `command-turns.spec.md`: TRN-B4 (a holder that is gone frees the turn), TRN-B5, TRN-B6 (the bound is a run setting), TRN-B7 to TRN-B9 (a wait ends at its bound; a spent wait pauses `machine_busy`), TRN-B15 and TRN-B24 (the `turn_wait` record).

## Measured

- How the next holder is chosen today: nobody chooses. `run/command_turn.py`, `acquire` (lines 117 to 138), polls `try_acquire` (lines 94 to 114) every half second; `try_acquire` takes a short exclusive lock on `turn.lock`, and if the turn file `turn.json` shows no live holder (`_held`, lines 53 to 62) it writes the caller as holder. The first waiter whose poll falls after a release wins. A waiter that joined later can pass one that has waited for hours. No file records who waits.
- The wait is bounded by `run.command_turn_wait_s` (default 3,600 s; `run/nodes.py` line 153, `run/checks.py` line 117); `CheckContext._take` (`run/checks.py`, lines 409 to 435) spends it and, when spent, ends the waits of the check and the gate pauses `machine_busy` (TRN-B9).
- 2026-12-06 (times UTC), with five runs live: thread `temperspec/g4b` waited from about 05:31 to 08:28 for a suite and was passed twice by runs that joined the wait later. Thread `temperspec/l1` waited 3,600 s and then 7,200 s and paused `machine_busy` both times. Threads `temperspec/q7b`, `temperspec/g4b` and `temperspec/l1` each paused `machine_busy` at least once. The operator raised `run.command_turn_wait_s` to 10,800 and 14,400 per thread, and held one run at its pause to shorten the queue.
- A suite takes 30 to 60 minutes, and a failing one is run again at the base commit, so one gate can hold the turn for two suites. A queue of four holds the turn for hours; a fixed 3,600 s cannot fit it.
- Issue #440 (comment of 2026-12-06, with the correction that the times are UTC) proposes a queue by earliest wait start and a bound that grows with the queue.

## Acceptance criteria

1. When several runs wait, the turn goes to the one that has waited longest: three real runs started together (a fixture) take the turn in the order they asked, over enough repetitions to rule out chance.
2. A waiter that dies or is stopped gives up its place and does not block the others. The death of a holder is #439: out of scope unless the same change settles it, and the request says which.
3. A run that waits can see its place and what it waits for (the holder's thread id and command prefix, how many are ahead) in `why` and `status` and in the `turn_wait` record, as ids and numbers only.
4. The bound of a wait fits a queue: with N runs waiting, a run that is still moving up the queue is not paused `machine_busy` merely because a fixed number of seconds passed, and a hung holder still cannot block everyone forever. The request does not prescribe the rule; the spec states it.
5. One run alone, and two runs whose commands are not long, behave exactly as today: the existing turn tests pass unchanged.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and drives fixture runs through `start`, the tests use no suite of real duration, and the engine test files named below, `ruff check src tests` and `mypy` pass.

The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_command_turn_overlap.py tests/test_command_turn_declared.py tests/test_command_turn_worker.py tests/test_command_turn_runs.py tests/test_command_turn_checks.py tests/test_command_turn_text.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked on trunk: `run/command_turn.py`, `run/checks.py` (`_take`), `run/gate.py` (the `machine_busy` pause), `observe/detail.py`; discovery may choose otherwise and says why.

- A waiter writes its place (thread id, a start time of the wait, its run lock) in a file of the same folder, under the same short lock; the turn goes to the earliest live entry; an entry whose run lock is not held is dropped.
- The bound counts the seconds since the waiter last moved up, or grows with the number ahead; the spec states which, and keeps one ceiling an operator can lower.
- The `turn_wait` record gains the place and the holder's ids and numbers; `why` and `status` read them.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The death of a holder (#439) unless the same change settles it; a spent wait that charges or starts a session (TRN-B19, TRN-B20 stay); what is long (#437 and its record); making a suite shorter (#288); the limit of a gate (#450).

Likely files: `run/command_turn.py`, `run/checks.py`, `run/check_worker.py`, `run/nodes.py` (the wait text), `run/gate.py`, `observe/detail.py` and the verbs that print `why` and `status`, `settings.py` (if the bound's setting changes), `command-turns.spec.md`, perhaps an engine decision record with its row in `docs/adr/README.md`, engine tests; the version files and one change note.

Must not run beside: a request that edits `run/command_turn.py` or `command-turns.spec.md`, `run/checks.py` or `run/check_worker.py` (`r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b`, #438, #439), `settings.py`; if it writes a decision record, a run that adds an engine decision record. May run beside a package-only run and `t1`. Cost class: standard.

After it lands: the number of `machine_busy` pauses and of passed-over waiters is counted over the next 10 runs that change the engine and stated on #440; #440 is closed when the count shows none passed over.

Order: slot 1, after `t1`.
