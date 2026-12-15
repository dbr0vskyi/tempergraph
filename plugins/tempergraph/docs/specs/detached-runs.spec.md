# Detached runs

## Purpose

A detached run is a run that `run` or `resume` starts with `--detach`: its own process goes on in a session of its own, so the run outlives the command, its shell and its session, and the command returns once the run has started. This spec owns when that command returns and what it prints, which refusals it makes itself, what the run's process takes from the command (engine, environment, settings, caller) and what the process wrote that stays readable. Every other verb treats a detached run as any other, because the run lock and the run's records, not a process id, say whether it is alive.

## Depends on

- `caller-provenance.spec.md`: a person at a terminal (PRV-B1); a relayed decision (PRV-B4); a declared kind that the signals contradict (PRV-B5); the caller block (PRV-B16)
- `decision-reasons.spec.md`: an agent's decision at a pause names its reason (CLI-B30)
- `durability-and-resume.spec.md`: a fresh run never merges (DUR-B1); wait (DUR-B5); one process per thread (DUR-B10)
- `engine-cli.spec.md`: the attention list (CLI-B6); machine output (CLI-B15)
- `local-observability-store.spec.md`: the run folder (LOS-B8); reading a detached run's output (LOS-B21)
- `run-control.spec.md`: stop of a thread that is not live (RCT-B3)
- `run-events.spec.md`: run started (EVT-B10)
- `runs-without-a-final-exit.spec.md`: a lost runner is a final exit (SIL-B29)
- `security.spec.md`: detached children get a ticket and re-validate (SEC-B6); scrubbing (SEC-B8)
- `workspace-and-concurrency.spec.md`: workspace and run lock (WSP-B9)

## Does not own

- What a foreground `run` and `resume` print, and the options they take: `engine-cli.spec.md`
- How the caller, the decider and the relay of a call are found: `caller-provenance.spec.md`
- When a run is a lost runner and how it is handed to the loop: `runs-without-a-final-exit.spec.md`
- What the `why` verb prints for a thread that is not running: `stop-document.spec.md`
- The detached starts of the schedule tick: `schedule-ticks-and-unattended-fires.spec.md`
- The settings a run resolves and how a thread keeps them: `run-settings-and-overrides.spec.md`

## Behaviours

### DTR-B1 A detached start returns once the run has started

WHEN `run` or `resume` is given `--detach` and the run starts THE engine CLI SHALL return with exit 0 once the run's process has written the `run_started` record of its segment ([EVT-B10](run-events.spec.md)).

- GIVEN a valid request WHEN `run <workflow> <request> --detach` returns while the run's first unit is in progress THEN it exited 0, `status <thread>` shows the thread running and `wait <thread>` waits for it ([DUR-B5](durability-and-resume.spec.md))
- GIVEN a thread paused at a gate WHEN `resume <workflow> <thread> --decision proceed --detach` returns THEN the newest segment of the thread holds a `run_started` record

### DTR-B2 The run outlives its caller

WHEN the command that started a detached run, its shell or its session ends THE engine SHALL keep the run going until it pauses, stops, fails or finishes.

- GIVEN a detached run in progress WHEN the process group of the command and its session are killed THEN the run goes on and `wait <thread>` later exits with the run's own exit code
- GIVEN a detached run in progress WHEN the shell that started it exits and the run reaches a gate THEN `wait <thread>` exits 3

### DTR-B3 The report of a detached start

WHEN a detached start returns with exit 0 THE engine CLI SHALL name the thread, the wait command `tempergraph wait <thread>` and the reads `tempergraph status <thread> --detail` and `tempergraph logs <thread> --kind process`, with `--json` as one JSON document on standard output holding `schema_version`, `thread_id`, `detached` true, `wait` and `read`, and otherwise as lines on standard error.

- GIVEN `run <workflow> <request> --detach --json` WHEN it returns THEN standard output holds one JSON document whose first key is `schema_version` and whose `wait` is `tempergraph wait <thread>` ([CLI-B15](engine-cli.spec.md))
- GIVEN `resume <workflow> <thread> --decision proceed --detach` WHEN it returns THEN standard output is empty and standard error names the thread, the wait command and both reads

### DTR-B4 A refused start is refused by the command

WHEN `run` or `resume` is given `--detach` and the same call without it would be refused with exit 2 at the moment it is given THE engine CLI SHALL refuse it with that exit code and message, spend nothing, write no ticket or record and start no process.

- GIVEN a thread that already exists WHEN `run <workflow> <request> --task-id <id> --detach` names it THEN it exits 2 with the message of the same call without `--detach` ([DUR-B1](durability-and-resume.spec.md)) and no process starts
- GIVEN a thread paused at a gate and an agent as the caller WHEN `resume --decision proceed --detach` carries no `--reason` THEN it exits 2 naming `--reason` and its six words ([CLI-B30](decision-reasons.spec.md)) and the ledger, the run log and the thread are as they were
- GIVEN a thread whose run is alive WHEN `resume --detach` names it THEN it exits 2 as [DUR-B10](durability-and-resume.spec.md) says

### DTR-B5 A process that ends before the run has started

WHEN the run's process ends before it has written the `run_started` record THE engine CLI SHALL print what the process wrote on standard error and exit with the code the process ended with, in place of the detached report.

- GIVEN two `run --detach` commands for one new thread given at the same moment WHEN both return THEN one exits 0 with the detached report, the other exits 2 with a refusal that `run` gives, and the thread has one run
- GIVEN a thread paused before a unit by an operator's breakpoint WHEN `resume --decision stop --detach` returns THEN it exits 4 and prints the outcome line of the stop

### DTR-B6 A process that cannot be started

WHEN the run's process cannot be started THE engine CLI SHALL exit 5 with the reason `launch_failed`.

- GIVEN an operating system that refuses to create a process WHEN `run <workflow> <request> --detach` runs THEN it exits 5 with the reason `launch_failed` and `status` lists no thread for the request

### DTR-B7 The process runs as its command would have

WHEN a detached run's process starts THE engine SHALL run it as the command that started it would have: with the request, inputs, feedback, decision, answers and settings that command resolved, passed through a hand-off ticket and never on a command line ([SEC-B6](security.spec.md)), on the same engine, in the same working directory and with the same environment.

- GIVEN `run --check <workflow> <request> --set <key>=<value>` that prints the `settings_digest` D WHEN the same request and `--set` are given to `run --detach` THEN the `run_started` record holds `settings_digest` D and the thread's evidence holds the request
- GIVEN a command on engine version V WHEN its detached run starts THEN the `run_started` record holds `engine_version` V
- GIVEN a command whose environment holds `TMPDIR` set to a folder WHEN a check command of the detached run lists its environment THEN it lists that `TMPDIR`

### DTR-B8 The caller is the command's

WHEN a detached run's process writes the `run_started` record of its segment THE engine SHALL write in it the `caller` block of the command that started the run ([PRV-B16](caller-provenance.spec.md)), `decided_by` and `relay` included, and not one classified from the process's own signals.

- GIVEN a person at a terminal WHEN `run <workflow> <request> --detach` runs THEN the `run_started` record's caller is `person` with confidence `observed`, though the run's process has no terminal ([PRV-B1](caller-provenance.spec.md))
- GIVEN a thread paused at a gate and an agent whose session holds a person turn after the pause that names the decision WHEN `resume --decision proceed --relayed --detach` runs THEN the `human` record holds `decided_by` `person` and `relay` `turn_named` ([PRV-B4](caller-provenance.spec.md))

### DTR-B9 What the process writes is kept

WHEN a detached run's process writes to standard output or standard error THE engine SHALL keep the text, scrubbed ([SEC-B8](security.spec.md)), in `process.log` of the thread's run folder ([LOS-B8](local-observability-store.spec.md)), each later detached process of the thread adding to it.

- GIVEN a detached run that pauses WHEN `logs <thread> --kind process` runs THEN it prints the one-line outcome the run prints at a pause and its resume command ([LOS-B21](local-observability-store.spec.md))
- GIVEN a thread whose detached run paused and was resumed detached WHEN `process.log` is read THEN it holds the text of the first process before the text of the second
- GIVEN a detached run whose standard error holds a string that matches an API key pattern WHEN `process.log` is read THEN the string is replaced

### DTR-B10 A detached run is an ordinary run for the other verbs

WHEN a detached run is waited for, read, stopped or started a second time THE engine SHALL answer from its run lock ([WSP-B9](workspace-and-concurrency.spec.md)) and its records alone, as it does for a run started in the foreground.

- GIVEN a detached run that is alive WHEN `resume` or `run --detach` names its thread THEN it exits 2 as [DUR-B10](durability-and-resume.spec.md) says
- GIVEN a detached run that pauses at a gate WHEN `wait <thread>` runs THEN it exits 3 and `attention` lists the pause ([CLI-B6](engine-cli.spec.md))
- GIVEN a detached run whose process was killed after it started WHEN `handover` runs THEN the thread is recorded as a lost runner with exit 5 and the reason `runner_lost` ([SIL-B29](runs-without-a-final-exit.spec.md)), and `stop` names it with exit 2 ([RCT-B3](run-control.spec.md))

### DTR-B11 A ticket's caller is checked against the process's own signals

WHEN a detached run's process reads a ticket whose caller block names another kind, confidence, host, host session, calling application or schedule than the process's own environment gives, the terminal signal alone being taken from the block, THE engine SHALL refuse the ticket with exit 2 and the reason `caller_conflict`, and write no record ([SEC-B6](security.spec.md)).

- GIVEN a thread paused at a gate and an agent host's tool call WHEN a ticket written by hand names a person at a terminal as the caller of `resume --decision proceed` and the process is started with it THEN the process exits 2 with `caller_conflict`, as `--caller person` is refused there ([PRV-B5](caller-provenance.spec.md)), and the thread holds no `human` record of the call
- GIVEN the ticket `resume --detach` wrote in that tool call WHEN its process reads it THEN the run goes on with the command's caller block

## Acceptance criteria

- DTR-AC1 (DTR-B1, DTR-B2): A fixture `run --detach` returns with exit 0 while its run is in progress; after the process group and the session of the command are killed the run finishes and `wait` on its thread exits 0 ([DUR-B5](durability-and-resume.spec.md)); a fixture `resume --detach` of a paused thread does the same
- DTR-AC2 (DTR-B3): The report of a fixture `run --detach --json` is one JSON document on standard output whose first key is `schema_version` ([CLI-B15](engine-cli.spec.md)) and which holds the thread, `tempergraph wait <thread>` and the two reads, and the report of a fixture `resume --detach` without `--json` leaves standard output empty and names the same three on standard error
- DTR-AC3 (DTR-B4): A fixture `run --detach` of an existing thread, of an unknown workflow and of an empty request, and a fixture `resume --detach` of a running thread ([DUR-B10](durability-and-resume.spec.md)) and of an agent's decision with no `--reason` ([CLI-B30](decision-reasons.spec.md)), each give the exit code and message of the same call without `--detach` and leave no ticket, no record and no process
- DTR-AC4 (DTR-B5, DTR-B6): Two fixture `run --detach` commands for one new thread given at the same moment return one detached report and one exit 2, a fixture `resume --decision stop --detach` at an operator breakpoint exits 4 with its outcome line, and a fixture start that the operating system refuses exits 5 with the reason `launch_failed` and leaves no thread
- DTR-AC5 (DTR-B7, DTR-B8): The `run_started` record of a fixture detached run holds the `engine_version`, the `settings_digest` and the `caller` block of the command that started it, `decided_by` and `relay` included ([PRV-B16](caller-provenance.spec.md)) and a check command of the run lists the environment variable the command set
- DTR-AC6 (DTR-B9): After a fixture detached run that paused, one that was stopped, one that failed and one that finished, `logs <thread> --kind process` prints the outcome line the run printed ([LOS-B21](local-observability-store.spec.md)), the text of a second detached process of one thread follows the first, and an API key pattern in the process's standard error is replaced
- DTR-AC7 (DTR-B10): A second start of a fixture detached run that is alive exits 2, `wait` on one that pauses exits 3 and `attention` lists the pause ([CLI-B6](engine-cli.spec.md)), and for one whose process was killed after its start `handover` records a lost runner ([SIL-B29](runs-without-a-final-exit.spec.md)) and `stop` exits 2 ([RCT-B3](run-control.spec.md))
- DTR-AC8 (DTR-B11): A fixture ticket that names a person at a terminal, another confidence, another host session or another kind than the environment of the process gives is refused with exit 2 and `caller_conflict` and leaves the paused thread's records as they were ([PRV-B5](caller-provenance.spec.md)), and the ticket of the same call with the block its command would write is run
