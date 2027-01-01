# Local observability store

## Purpose

Everything a repository's runs leave on the machine lives in one folder, the state root `<main checkout>/.tempergraph/` ([WSP](workspace-and-concurrency.spec.md)), in a fixed layout: checkpoints, run logs, the full log of every agent session on every executor, the engine's own code log, deterministic check output, hook output, batch files, the ledger and scratch. A per-user home folder, `~/.tempergraph/`, holds what spans repositories on one machine. This spec owns both layouts, the manifest that versions them, the engine's code log, retention and the `logs` and `store` verbs. One known layout means the monitor, the troubleshooter skill and a person with a shell all find a session's full log by its `session_key`, whichever executor ran it ([ADR `one-local-store-layout-with-a-manifest`](../adr/one-local-store-layout-with-a-manifest.adr.md)). Writing any of it is best effort (OVR-B4) and nothing here is published (OVR-B11). Retention is never automatic: a person decides what history to drop. Every observer, the troubleshooter and the self-improvement loop depend on this layout; release 1 deviations are kept in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md).

## Depends on

- `ask-unit.spec.md`: ask unit
- `cause-bindings.spec.md`: the file that keeps a cause's binding (BND-B8)
- `central-run-stats.spec.md`: central run stats
- `command-turns.spec.md`: the machine's turn (TRN-B1)
- `detached-runs.spec.md`: what a detached run's process writes (DTR-B9)
- `durability-and-resume.spec.md`: wait (DUR-B5)
- `engine-update.spec.md`: engine install and update
- `improvement-data.spec.md`: retention (IMD-B14)
- `live-measurements.spec.md`: what a measurement keeps (LVM-B2, LVM-B17)
- `observability-and-cost.spec.md`: logging fails safely (OBS-B3)
- `overview.spec.md`: read-only verbs call no model (OVR-B15)
- `plugin-shell.spec.md`: the ignore rule (SHL-B8)
- `reruns-and-feedback.spec.md`: reruns, rewinds and feedback
- `run-control.spec.md`: run control
- `run-events.spec.md`: common record envelope (EVT-B8); activity journal (EVT-B17)
- `run-settings-and-overrides.spec.md`: run settings and overrides
- `schedule-ticks-and-unattended-fires.spec.md`: schedule ticks and unattended fires
- `schedules.spec.md`: schedules
- `security.spec.md`: the publish boundary is a file boundary (SEC-B9)
- `self-improvement.spec.md`: self-improvement loop
- `session-digest.spec.md`: session digest
- `session-review.spec.md`: session review
- `state-and-run-migration.spec.md`: state and run migration across releases
- `supervision-cost.spec.md`: supervision cost
- `telemetry-export.spec.md`: the header files, sink keys and span outboxes of `otlp` sinks
- `thread-package-content.spec.md`: the package content a thread holds in its run folder
- `tool-host.spec.md`: tool host
- `workflow-authoring.spec.md`: workflow authoring
- `workflow-upgrade.spec.md`: workflow upgrade
- `workspace-and-concurrency.spec.md`: executor scratch stays in the state root (WSP-B5)

## Behaviours

### LOS-B7 State root top level

WHEN a state root (layout version 1) is created THE engine SHALL lay out `manifest.json` (layout version, the engine version that created it, `created_at`), `.gitignore` holding `*`, `config/` (operator config: hooks, observers, sinks, price overrides, `observe.*` settings and `settings.json`, [RST](run-settings-and-overrides.spec.md)), `checkpoints/<workflow>.sqlite` and `locks/<workflow>/<task_id>.lock` ([DUR](durability-and-resume.spec.md)), `runs/<workflow>/<task_id>/`, `batches/<batch_id>/` (batch file and batch event file, [WSP](workspace-and-concurrency.spec.md)), `ledger.jsonl`, `filing-outbox.jsonl` (issue payloads a code host refused, [SIL](self-improvement.spec.md)), `reports.jsonl` (the facts of each report the loop sent, kept waiting or withheld), `filing-bindings.json` (the target of each cause bound to an issue the loop did not open, [BND-B8](cause-bindings.spec.md)), `evals/` (eval results and what a live measurement keeps, [LVM-B2, LVM-B17](live-measurements.spec.md)), `backups/layout-<N>-<ts>/` ([MIG](state-and-run-migration.spec.md)), `upgrades/<upgrade_id>/` ([WUP](workflow-upgrade.spec.md)), `authoring/<session_id>/` (local only, [AUT](workflow-authoring.spec.md)), `engine/<YYYY-MM-DD>-<pid>.jsonl` (the code log) and `scratch/` (owner-only, removed per session, [WSP-B5](workspace-and-concurrency.spec.md)), all created owner-only (0700 for folders, 0600 for files on POSIX).

- GIVEN a new state root on POSIX WHEN its files are listed THEN folders are 0700 and files 0600

### LOS-B8 Run folder

WHEN a thread runs THE engine SHALL keep in `runs/<workflow>/<task_id>/` the run log `run.jsonl` ([OBS](observability-and-cost.spec.md), with the envelope of [EVT-B8](run-events.spec.md)); `evidence/` (request, outputs, feedback, `review/<session_key>.json` from the session reviewer and `prompts/<session_key>.txt`, a step's scrubbed prompt for the review; local only, [SEC-B9](security.spec.md), [SRV](session-review.spec.md)); `findings.json`; `loop.jsonl` (the loop's records for the thread); `engine.json` (engines and workflow versions each process ran on, [MIG](state-and-run-migration.spec.md)); `control/stop.json` only while a stop is pending ([RCT](run-control.spec.md)); `exit.json` (the last segment's exit code and reason word, [DUR-B5](durability-and-resume.spec.md)); `short-record.json` (the thread's short record, LOS-B23); `process.log` (what the thread's detached processes wrote, [DTR-B9](detached-runs.spec.md)); `lineage.json` ([RRN](reruns-and-feedback.spec.md)); `content/<workflow>/` (the package content the thread holds for its workflow and for each child workflow, [TPC](thread-package-content.spec.md)); `sessions/<session_key>/`; `checks/<unit>/<attempt>/<n>.out` (the n-th command a check ran, standard output and error together); `hooks/<event>-<seq>.<hook>.log` with `<event>-<seq>.facts.json` and `results.jsonl` beside it; and `answers/<unit>.json` ([ASK](ask-unit.spec.md)).

- GIVEN a check that ran two commands WHEN its folder is read THEN it holds `1.out` and `2.out`

### LOS-B9 Session folder

WHEN a session opens THE engine SHALL keep in `sessions/<session_key>/` `meta.json` (executor, `cli_version`, `session_id`, transcript locator, `pgid`, `started_at`, written at open and completed with `ended_at` at close), `raw.jsonl` (every line the executor's stream produced, the session's full log), `activity.jsonl` ([EVT-B17](run-events.spec.md)), `digest.json` (the model-free session digest, [SRV](session-review.spec.md)), `live.json` (removed at session end), `stderr.log`, and for `messages-api` only `tools.jsonl` (each tool the tool host ran, exit code, duration, [THS](tool-host.spec.md)) and `output/` (clipped command output per tool call).

- GIVEN a closed session WHEN its `meta.json` is read THEN it holds `ended_at`

### LOS-B1 One folder per session

WHEN a session of a unit ends THE engine SHALL have written it a folder of its own, `<unit>.<attempt>.<kind>` with the kind `step`, `retry`, `judge`, `judge_reask.<n>` or `judge_reread`, holding `meta.json` and `raw.jsonl`.

- GIVEN a unit `a` whose step was retried once and whose judge re-asked once WHEN the run ends THEN `sessions/` holds `a.1.step`, `a.1.judge`, `a.2.retry`, `a.2.judge` and `a.2.judge_reask.1`
- GIVEN a unit `a` whose judge was re-read in its first attempt WHEN the run ends THEN `sessions/` holds `a.1.judge` and `a.1.judge_reread`

### LOS-B2 Full session log on every executor

WHEN a session on any of the four executors ends THE engine SHALL have its `raw.jsonl` hold every stream line (stream-json lines for `claude` and `antigravity`, the worker's typed message records for `agent-sdk` and `messages-api`) verbatim, receive times being in the activity journal's `t`, so `stats` can reproduce the session's usage from it.

- GIVEN a finished `claude` session WHEN its `raw.jsonl` is parsed as stream-json THEN every line parses and the usage matches

### LOS-B3 Check output kept

WHEN a check that runs the test suite fails THE engine SHALL keep the suite's output in the check's command output file (capped at 16 MB, head and tail kept), its result in the `check` record and the checkpoint, and the `check` record pointing at it.

- GIVEN a failing test suite WHEN the gate routes THEN its output is in `checks/code/1/1.out` and the `check` record points at it

### LOS-B4 Ignored by git

WHEN a run starts in a repository whose own ignore file lacks the state root THE engine SHALL leave `git status` showing nothing under `.tempergraph/`, because the folder carries its own `.gitignore`; that file is not the root ignore rule of [SHL-B8](plugin-shell.spec.md).

- GIVEN a repository with no ignore rule for the state root WHEN a run starts THEN `git status` shows nothing under `.tempergraph/`

### LOS-B10 Home layout

WHEN the home folder (`TEMPERGRAPH_HOME`, default `~/.tempergraph/`) is used THE engine SHALL lay out `manifest.json`; `bin/` (the CLI shim and Windows wrapper) and `engines/` (one environment per installed release, `current.json`, `previous.json`, [UPD](engine-update.spec.md)); `registry.json` (registered workflows, dependencies and pins); `machine.json` (`machine_id`, a random UUID made once, `label`, default the host name, `created_at`); `index.json` (known state roots with path, repository name, `first_seen`, `last_run_at`, [CST](central-run-stats.spec.md)); `stats/<YYYY-MM>.jsonl` (one row per thread exit, [OBS](observability-and-cost.spec.md)); `config/` (user-level `sinks.json` and `settings.json`, a state root's config overriding it); `outbox/<sink>.jsonl` and `.state.json`, with `outbox/<sink>.key` and the span files of `outbox/<sink>.otlp/`, and `config/headers/` (the header files of `otlp` sinks, [TEL](telemetry-export.spec.md)); `improve/tickets/` ([SIL](self-improvement.spec.md)); `supervision/<host>/<session>.jsonl` ([SCO](supervision-cost.spec.md)); `schedules/<schedule_id>/` (owner-only `entry.json` and `fires.jsonl`, [SCH](schedules.spec.md)), `schedules/tick.json`, `tick.lock` and `schedules/runs.jsonl` ([TCK](schedule-ticks-and-unattended-fires.spec.md)); and `fleet/<sink>/` with `machines/<machine_id>/`, `rollup/<YYYY-MM>.json` and `synced.json` ([CST](central-run-stats.spec.md)).

- GIVEN a first run on a machine WHEN `machine.json` is read twice later THEN `machine_id` is the same

### LOS-B11 One manifest shape

WHEN either folder's `manifest.json` is written THE engine SHALL use the same shape with `kind: state_root` or `kind: home`, so one reader serves both.

- GIVEN both folders WHEN their manifests are read THEN they differ only in `kind` and values

### LOS-B12 Manifest versions

WHEN a `manifest.json` names a newer layout, or an existing state root has none THE engine SHALL serve read-only verbs by tolerant read and refuse a run with exit 2 naming the needed engine version, or write it as layout 1 at the next run and read old flat files where they are.

- GIVEN a manifest naming layout 2 WHEN a run starts THEN it exits 2 naming the needed engine version

### LOS-B6 Index is best effort

WHEN a run starts with a read-only home folder THE engine SHALL start the run, leave `index.json` unchanged and write one engine-log warning.

- GIVEN a read-only home WHEN a run starts THEN it starts and one warning is logged

### LOS-B13 Engine code log

WHEN the engine logs THE engine SHALL write JSON lines, one file per process per day, with `ts`, `level`, `logger`, `pid`, `thread_id` and `seq` (the thread and its last run-log `seq`, inside a run) and a scrubbed `msg` (exception lines carrying the type and a scrubbed traceback), at `INFO` unless `--log-level` or `TEMPERGRAPH_LOG_LEVEL` changes it, worker processes writing under their own pid tagged `worker: sdk` or `worker: api` ([ADR `in-process-executors-run-in-a-worker-process`](../adr/in-process-executors-run-in-a-worker-process.adr.md)), and read-only verbs logging only to standard error (OVR-B15).

- GIVEN `status` run with `--log-level DEBUG` WHEN it ends THEN nothing was written under `engine/`

### LOS-B14 The logs verb

WHEN `logs <selector> [--session <key>] [--kind run|raw|activity|stderr|check|hook|engine|process] [--follow] [--json]` runs THE engine SHALL print one log of the run, writing and spending nothing: with no `--kind` list the run's files with kinds and sizes; `raw`, `activity` and `stderr` need `--session <session_key>`, `check` takes `--session <unit>[.<attempt>]`, `engine` prints the thread's code-log lines, and `--follow` takes one file and ends when the thread's lock is free.

- GIVEN `logs auth-fix --kind raw` without `--session` WHEN run THEN it exits 2

### LOS-B15 The store verbs

WHEN `store usage`, `store prune` or `store export` runs THE engine SHALL for `store usage [--json]` print the size per thread, per kind and in total, the threads past the retention rule, and one warning line past 2 GB, writing nothing; for `store prune [--older-than <days>] [--keep-failed|--no-keep-failed] [--dry-run] [--json]` apply the retention rule, never touch a paused or running thread while pruning the others, and print without removing for `--dry-run`; and for `store export <selector> <path.tar.gz>` pack one run's folder after a scrub pass over every text file, leaving binary files out, refusing a path inside the state root.

- GIVEN `store prune` while one thread runs WHEN it runs THEN that thread is untouched and the others are pruned

### LOS-B16 Retention rule

WHEN `store usage` checks or `store prune` applies the retention rule THE engine SHALL keep `raw.jsonl`, `activity.jsonl`, `stderr.log`, `output/`, check output and `hooks/` for 30 days after the thread finished (a stopped or failed thread kept unless `--no-keep-failed`), supervision journals for 90 days after the session ended, evidence for 90 days after the thread finished (operator-configurable, [IMD-B14](improvement-data.spec.md)), `run.jsonl`, `meta.json`, findings and `digest.json` until the operator prunes the thread whole and at least 400 days, `engine/` for 14 days, and never prune checkpoints, the ledger, stats or `fleet/` (a copy `stats sync` rebuilds); nothing is removed automatically.

- GIVEN a failed thread finished 40 days ago WHEN `store prune` runs THEN its session logs stay

### LOS-B5 Prune keeps the record

WHEN `store prune` runs over a thread finished 40 days ago THE engine SHALL remove its session logs and check output, keep its run log, metadata, findings and checkpoint, and let `status --detail` still build with `transcript` paths marked `pruned`.

- GIVEN a thread finished 40 days ago WHEN pruned THEN `status --detail` builds with paths marked `pruned`

### LOS-B17 Capture level

WHEN a session runs THE engine SHALL capture every item of the layout on every executor by default ([ADR `own-observability-first-export-deferred`](../adr/own-observability-first-export-deferred.adr.md)), and let the operator lower it per item in the `observe` map of `settings.json` (`observe.raw = off` removing the session's `raw.jsonl` at session end, `observe.tool_inputs = off`, `observe.check_output = off` removing a check's output files after the check), the project file winning per key ([RST](run-settings-and-overrides.spec.md)), recording the lowering once per run as `capture_lowered` on `run_started`.

- GIVEN `observe.raw = off` WHEN a session ends THEN its `raw.jsonl` is gone and `run_started` lists `raw` in `capture_lowered`

### LOS-B18 Write failures stay local

WHEN the disk fills while a session log is written THE engine SHALL stop that log, write one record of the failure, and let the session go on ([OBS-B3](observability-and-cost.spec.md)).

- GIVEN a full disk during a session WHEN `raw.jsonl` fails THEN the session goes on and one failure record is written

### LOS-B19 Files every thread's runs share in the state root

WHEN a thread runs, with the hook, sink and loop processes it starts, THE engine SHALL write in the state root, outside the thread's run folder and lock files, only `ledger.jsonl`, `filing-outbox.jsonl`, `reports.jsonl`, `filing-bindings.json`, `runs/aliases.json`, its workflow's checkpoint database and write-ahead log files, `locks/repository.lock`, files in `locks/pull-request-read/`, `tickets/`, `engine/`, `scratch/`, `improve/` and `outside/`, and the lock files and temporary files beside them.

- GIVEN an existing state root and a thread that ends WHEN the top level of the state root is compared before and after THEN `ledger.jsonl` and, when a loop process filed or withheld a report, `reports.jsonl` are the only files that differ there
- GIVEN a thread started with an alias WHEN it ends THEN `runs/aliases.json` is the only file under `runs/` outside the thread's run folder that differs

### LOS-B20 Files every thread's runs share in the home folder

WHEN a thread runs, with the hook, sink and loop processes it starts, THE engine SHALL write in the home folder only `manifest.json` and `machine.json` on first use, `request_key` when it makes its first request digest, `index.json`, files in `stats/`, `supervision/`, `improve/tickets/` and `hooks/tickets/`, files in `outbox/` and `fleet/` when a sink is configured, files in `locks/command-turn/` when a run asks for the machine's turn, and the lock and temporary files beside them.

- GIVEN an existing home folder that holds `request_key` and a thread that ends with the loop off, no sink configured and no ask for the machine's turn WHEN the home folder is compared before and after THEN only `index.json` and files in `stats/` differ
- GIVEN a first run on a machine with the loop off, no sink configured and no ask for the machine's turn WHEN it ends THEN `manifest.json`, `machine.json`, `request_key`, `index.json` and files in `stats/` are the only files of the home folder it wrote
- GIVEN an existing home folder that holds `request_key` and a thread that asks for the machine's turn ([TRN-B1](command-turns.spec.md)), whether it takes the turn or its wait is spent, and ends with the loop off and no sink configured WHEN the home folder is compared before and after THEN only `index.json`, files in `stats/` and files in `locks/command-turn/` differ

### LOS-B21 The output of a detached run's processes is read with the logs verb

WHEN `logs <selector> --kind process` is given THE engine SHALL print `process.log` of the thread's run folder, the text its detached processes wrote ([DTR-B9](detached-runs.spec.md)).

- GIVEN a thread whose run was started with `--detach` and paused WHEN `logs <thread> --kind process` runs THEN it prints the outcome line the run printed at the pause and its resume command

### LOS-B22 What a measurement keeps is pruned like evidence

WHEN `store prune` applies the retention rule THE engine SHALL remove each record that a live measurement kept of a judge session or a waiting trial ([LVM-B2, LVM-B17](live-measurements.spec.md)) once it was written longer ago than evidence files are kept ([IMD-B14](improvement-data.spec.md)), leaving the result rows.

- GIVEN a record written 91 days ago and the default period WHEN pruned THEN it is removed and the result rows remain
- GIVEN a record written 89 days ago WHEN pruned THEN it remains
- GIVEN a record written 91 days ago WHEN `store prune --older-than 200` runs THEN it remains

### LOS-B23 The short record of a thread

WHEN a process of a thread ends, whatever state it leaves the thread in, THE engine SHALL write the thread's short record `short-record.json` in its run folder `runs/<workflow>/<task_id>/` (LOS-B8), as the last file it writes there: the thread's state, exit code and exit reason, its cost figures, the unit, item, visit and attempt of its newest attempt, and the kind and time of the newest record of its run log.

- GIVEN a thread that finishes WHEN its run folder is read THEN the short record holds the state `finished`, the exit code 0 and the exit reason of its last exit
- GIVEN a thread that pauses at a gate of unit `a` WHEN its process ends THEN the short record holds the state `paused` and the unit `a`
- GIVEN a thread that paused at a gate, was answered and then finished WHEN its last process ends THEN the short record holds the state `finished` and not the pause

### LOS-B24 A finished thread's run log stays closed

WHEN `attention`, or `status` given no selector or the name of a workflow, reads a thread whose short record says `finished` and was written no earlier than the last write to the thread's run log THE engine SHALL open none of that thread's run log.

- GIVEN a state root of 200 finished threads whose short records are current WHEN `attention` runs THEN no run log of those threads is opened
- GIVEN the same state root WHEN `status`, `status --short` and `status --full` run THEN no run log of those threads is opened by any of them
- GIVEN the same state root and one thread that is paused at a gate WHEN `attention` runs THEN the paused thread is read in full and its item is listed

### LOS-B26 A finished thread is answered from its short record

WHEN `attention`, or `status` printing lines, reads a thread whose short record says `finished` and was written no earlier than the last write to the thread's run log THE engine SHALL answer for that thread from the short record and read none of its checkpoint.

- GIVEN a state root of 200 finished threads whose short records are current WHEN `status --short --finished` runs THEN it prints 200 lines and reads no checkpoint of those threads
- GIVEN the same state root and one thread that is paused at a gate WHEN `attention` runs THEN the checkpoint of the paused thread is read and no checkpoint of the finished threads

### LOS-B25 A thread with no current short record is read in full

WHEN a thread's short record is missing, cannot be read, or was written earlier than the last write to the thread's run log THE engine SHALL answer for the thread from its checkpoint and its run log, and write nothing.

- GIVEN a finished thread with no short record WHEN `attention` runs THEN its checkpoint is read, its run log is opened only where its answer needs it, and the state root is unchanged
- GIVEN a finished thread whose run log was appended to after its short record was written WHEN `status` prints lines THEN its line is built from its checkpoint and its run log

### LOS-B27 A short record belongs to the run log it was built from

WHEN a process of a thread ends THE engine SHALL write the short record only if no process holds the thread and the run log is the length it was when the thread's state was read, and the record SHALL hold the length of the run log it was built from; AND WHEN a reader finds a record whose recorded length is not the run log's length now THE reader SHALL treat the record as not current (LOS-B25), whatever the files' times say.

- GIVEN a finished thread whose record time is later than its run log's because the clock went back, and a record appended to the run log since WHEN `status` prints lines THEN the line is built from the checkpoint and the run log
- GIVEN a process that took the thread after another ended and before that one wrote WHEN the first ends THEN the record the other left is not current and the thread is not listed as finished
- GIVEN a thread held by a running process WHEN a process that ended before it writes its record THEN no record is written

### LOS-B28 The records that finished threads lack are made once, by a process nobody waits for

WHEN a loop child (SIL-B22) has taken its last ticket THE engine SHALL, for each workflow of the tickets it took, write the short record of each thread of the state root whose run folder holds none, if no process holds the thread and its run log still has the length it had when the thread's state was read, and the record SHALL say the state read; a thread whose state cannot be read SHALL get a record of the state `unreadable`, which no reader takes as current and which is not tried again; the child SHALL write nothing else in any run folder, and a failure SHALL leave the thread to be read in full (LOS-B25). No reading verb writes it and no run's exit waits for it. With the loop switched off no such process runs, so a thread ended before this change keeps being read in full until a run of its workflow ends under the loop.

- GIVEN finished threads whose folders hold no short record and a loop child that took a ticket of their workflow WHEN it ends THEN each has a current record and `status --short` opens none of their run logs
- GIVEN the same threads WHEN a second child ends THEN no record is written again
- GIVEN a thread that a process holds, or whose run log grew while its state was read WHEN the child ends THEN it has no record from the child
- GIVEN a thread whose state cannot be read WHEN the child ends THEN its record says `unreadable` and a second child leaves it
- GIVEN a state root WHEN the records are made THEN every other file of every run folder is as it was, and `store prune --dry-run` plans what it planned before

### LOS-B29 The record says whether steps wait for a person

WHEN a short record is written THE engine SHALL hold in it whether the thread's finalizer left steps for a person, as a yes or no and not their text, AND WHEN a reader finds a record without that fact THE reader SHALL treat it as not current (LOS-B25).

- GIVEN a record without the fact WHEN `status` prints lines THEN the thread is read from its checkpoint and its run log

## Acceptance criteria

- LOS-AC1 (LOS-B7, LOS-B8, LOS-B9, LOS-B10, LOS-B11, LOS-B1, LOS-B2): A fixture run on each executor produces exactly the stated layout, by tree comparison, with owner-only modes on POSIX
- LOS-AC2 (LOS-B14, LOS-B15, LOS-B13): `logs`, `store usage` and `store prune --dry-run` leave the state root unchanged, by a hash test
- LOS-AC3 (LOS-B15): `store export` of a canary run contains no canary string
- LOS-AC4 (LOS-B18, LOS-B6): A failure injected into every write of this spec leaves the run's exit code unchanged
- LOS-AC5 (LOS-B3, LOS-B4, LOS-B5, LOS-B12, LOS-B16, LOS-B17): Fixtures of a failing check, a repository without an ignore rule, a 40-day-old thread, a newer manifest and each lowered capture item give the stated results
- LOS-AC6 (LOS-B19, LOS-B20): A fixture run started in a created state root and home folder changes, outside its run folder and lock files, only files that LOS-B19 and LOS-B20 name, by tree comparison before and after
- LOS-AC7 (LOS-B21, LOS-B14): `logs <thread> --kind process` on a fixture detached run that paused prints the text of its `process.log` and leaves the state root unchanged, and `logs --kind process` is one of the kinds `logs` names
- LOS-AC8 (LOS-B22, LOS-B7): On a fixture state root, `store prune` removes kept judge records and waiting-trial material written longer ago than evidence files are kept, those of an interrupted measurement among them, keeps the younger ones, those that `--older-than` protects and the result rows, and every kept file is owner-only on POSIX
- LOS-AC9 (LOS-B23): A fixture run that finishes, one that pauses at a gate and one that a person stops each leave in the run folder, as the last file its last process wrote, a short record whose state, exit code, exit reason, cost, unit, visit, attempt and newest record kind and time equal those of the thread's status row and run log, and a fixture thread that paused, was answered and finished holds the facts of its finish
- LOS-AC10 (LOS-B24, LOS-B26, LOS-B25): On a fixture state root of many finished threads with current short records and one paused thread, `attention` and `status` in the forms of `--short` and `--full` open no run log of a finished thread, `attention` and `status --short` read no checkpoint of one and list the paused thread, counted by wrapping the open and read calls; a thread whose run log was appended to after its short record, or whose short record was removed or cannot be read, is answered from its checkpoint and run log, and the state root's hash is unchanged
- LOS-AC11 (LOS-B27): A fixture finished thread whose record is later than its run log by a clock that went back and whose run log was then appended to, and a record written while another process holds the thread, are each answered from the checkpoint and run log and never listed as finished while the thread is not finished

- LOS-AC12 (LOS-B28): On a fixture state root of finished threads whose records were removed, a loop child's end writes a current record for each, a second writes none, a held thread, a thread whose log grew and an unreadable thread are each handled as the behaviour says, no other file of any run folder changes by a hash, and the prune plan is equal before and after

- LOS-AC13 (LOS-B29): A record written for a thread whose finalizer left steps holds the fact as yes, one without the fact is not current, and a reader answers such a thread from its checkpoint and log

## Open questions

- Should the state root move out of the main checkout for repositories on network drives? Until answered: it stays `<main checkout>/.tempergraph/` per [WSP](workspace-and-concurrency.spec.md); a state root outside git is release 2. Owner: owner.
