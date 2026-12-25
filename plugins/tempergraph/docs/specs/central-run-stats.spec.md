# Central run stats

## Purpose

How run numbers from every repository and every machine end up in one place a person can read, without a tempergraph server: a machine index of state roots, so one machine's runs are listed together; sinks, opt-in destinations to which each machine pushes metadata-only rows; a fleet copy in each machine's home folder, `~/.tempergraph/fleet/`, into which every machine pulls the rows of all the others; and an aggregate reader, `stats`, that totals them. A folder every machine can write is enough for a small team, and one writer per file is what makes a synced folder safe ([ADR `cross-machine-stats-through-opt-in-sinks`](../adr/cross-machine-stats-through-opt-in-sinks.adr.md)). A sink carries numbers, names from fixed lists and hashes, never request text, outputs, commands or paths (OVR-B11), except the text that [SEC-B14](security.spec.md) states for an `otlp` sink; hashing by default means a shared sink shows "repo 3f2a…" until the operator opts into names. Pushing is best effort and never changes a run (OVR-B4). With no sink configured nothing leaves the machine ([OBS](observability-and-cost.spec.md)). A sink is the aggregate the improvement data names ([IMD](improvement-data.spec.md)); what crosses follows IMD and CST-B11, whichever is stricter. Operators, teams sharing a sink, the orchestration supervisor and the monitor depend on these rows; release 1 build notes are kept in [research `rationale-carried-from-the-engine-specs`](../research/rationale-carried-from-the-engine-specs.rsrch.md).

## Depends on

- `contracts.spec.md`: exit codes (CON-B13)
- `engine-cli.spec.md`: an unhandled error (CLI-B19)
- `improvement-data.spec.md`: keyed request digests (IMD-B16)
- `local-observability-store.spec.md`: home layout (LOS-B10)
- `orchestration.spec.md`: orchestration of runs
- `overview.spec.md`: read-only verbs call no model (OVR-B15)
- `run-events.spec.md`: councils, contests, workspaces, grants, rulings, stops and exits (EVT-B15)
- `schedule-ticks-and-unattended-fires.spec.md`: schedule ticks and unattended fires
- `security.spec.md`: canary (SEC-B2)
- `supervision-cost.spec.md`: supervision cost
- `supervision-metrics.spec.md`: supervision metrics
- `telemetry-export.spec.md`: telemetry export
- `thread-continuation.spec.md`: the criteria a start left out (CTN-B7)

## Does not own

- The other settings, the refusals and the waiting spans of an `otlp` sink: `telemetry-export.spec.md`

## Behaviours

### CST-B8 Machine index

WHEN a run starts THE engine SHALL write, best effort, one entry per state root seen on this machine in `~/.tempergraph/index.json` ([LOS-B10](local-observability-store.spec.md), schema version 1) with path, repository name, `repo_id`, `first_seen` and `last_run_at`, under a lock taken with exclusive create, skipping the update and recording it when the lock is not had in 2 s; `status --all-roots`, `attention --all-roots` and `stats` read it and show an entry whose path is gone as `missing`.

- GIVEN an index entry whose folder was deleted WHEN `status --all-roots` runs THEN it shows `missing` and the entry stays until `stats forget` removes it (CST-B17)

### CST-B17 Gone state roots leave the machine index

WHEN `stats forget` runs without `--check` THE engine SHALL remove from the machine index every entry whose path is gone (shown `missing`, CST-B8) and no other entry; no other verb and no run removes an entry.

- GIVEN an index of two entries, the folder of one deleted WHEN `stats forget` runs THEN the index lists only the entry whose folder exists
- GIVEN an index whose entries all have folders WHEN `stats forget` runs THEN the index is as it was

### CST-B18 Their rows leave the stats of the month

WHEN `stats forget` removes an entry from the machine index THE engine SHALL remove from the stats of the month in which it runs (UTC) every run row and session row whose `state_root` is that entry's path, except a row an outbox still lists (CST-B12), and change no other row.

- GIVEN this month's stats holding two rows of a deleted root and one row of an existing root WHEN `stats forget` runs THEN only the row of the existing root remains
- GIVEN a row of a deleted root that an outbox still lists WHEN `stats forget` runs THEN the row stays
- GIVEN last month's stats holding a row of a deleted root WHEN `stats forget` runs THEN that row stays

### CST-B19 What was or would be removed is printed

WHEN `stats forget` runs THE engine SHALL print each state root it removes with the number of rows it removes for that root; with `--check` it prints the roots and rows it would remove.

- GIVEN a deleted root with three rows in this month's stats WHEN `stats forget` runs THEN it prints that root with 3
- GIVEN the same state WHEN `stats forget --check` runs THEN it prints that root with 3

### CST-B20 A check changes nothing

WHEN `stats forget --check` runs THE engine SHALL change no file.

- GIVEN a deleted root with three rows in this month's stats WHEN `stats forget --check` runs THEN the index and every stats file are as they were
- GIVEN the same state WHEN `stats forget` runs next THEN the root and its three rows are removed

### CST-B21 An index in use is left alone

WHEN `stats forget` without `--check` does not get the index lock of CST-B8 in 2 s THE engine SHALL refuse with exit 2 ([CON-B13](contracts.spec.md)), saying that the index is in use and changing no file.

- GIVEN another process holding the index lock for longer than 2 s WHEN `stats forget` runs THEN it exits 2, says that the index is in use, and the index and the stats are as they were
- GIVEN the same lock WHEN `stats forget --check` runs THEN it prints what it would remove

### CST-B22 An entry leaves the index after its rows leave the stats

WHEN `stats forget` fails before the rows of a gone root (CST-B18) have left the stats THE engine SHALL leave that root's entry in the machine index.

- GIVEN a deleted root with rows in this month's stats and a stats file that cannot be replaced WHEN `stats forget` runs THEN it exits 1 ([CLI-B19](engine-cli.spec.md)) and the index still lists the root
- GIVEN the same state with the stats file replaceable WHEN `stats forget` runs next THEN the root leaves the index and its rows leave the stats

### CST-B23 A row appended while it runs is kept

WHEN a row of a state root that has a folder is appended to the stats of the month while `stats forget` runs THE engine SHALL keep that row.

- GIVEN `stats forget` running on this month's stats WHEN a run of a root with a folder appends a row to them before the verb ends THEN the row is in the stats when the verb ends
- GIVEN the same stats also hold rows of a deleted root WHEN the verb ends THEN those rows are not in the stats

### CST-B24 The verb takes no month

WHEN `stats forget` is given `--month` THE engine SHALL refuse with exit 2 ([CON-B13](contracts.spec.md)), saying that the verb takes no month and changing no file.

- GIVEN a deleted root with rows in this month's stats WHEN `stats forget` runs with `--month` naming this month THEN it exits 2, says that the verb takes no month, and the index and every stats file are as they were
- GIVEN the same state WHEN `stats forget --check` runs with `--month` naming an earlier month THEN it exits 2 and prints no root
- GIVEN the same state WHEN `stats forget` runs without `--month` THEN the root and its rows are removed

### CST-B9 Rows

WHEN a row is built THE engine SHALL build a `run` row at every `run_exit` ([EVT-B15](run-events.spec.md)) by the same function as the stats row and the ledger row, with `row_id` (UUID), `schema_version`, `machine_id`, `user`, `repo_id`, `workflow`, `workflow_version`, `thread_hash`, `segment`, `alias`, `ticket`, `origin`, `parent` and `schedule_id` (hashed like `thread_hash`, [TCK](schedule-ticks-and-unattended-fires.spec.md)), executors and models used, exit code and reason, `units_run`, `repeats` by cause, `gate_verdicts` counts, `escapes`, tokens by kind, `reported_cost_usd`, `estimated_cost_usd`, completeness flag, `wall_s`, `agent_s`, `person_wait_s` and the supervision fields `touches_undesigned`, `touches_by_decider`, `agent_own_rescues`, `level`, `level_by` and `callers_unknown` ([SUP](supervision-metrics.spec.md)); a `heartbeat` (one file replaced atomically, at `run_started`, `pause` and `run_exit` and at most every 60 s while a thread is alive) with `machine_id`, `label`, `at` and the running and paused threads (`repo_id`, `workflow`, `alias`, `state`, current unit, attempt, `estimated_cost_usd` so far, `waiting_for_person_s`, `waiting_on`); a `supervision` row when a thread's supervision cost closes ([SCO](supervision-cost.spec.md)) with `row_id`, `thread_hash`, `workflow`, `workflow_version`, marginal and turn tokens and estimated cost by category, hashed host sessions with their hosts and models, reported session figures and completeness; and, opt-in, a `session` row per `agent_run` with `row_id`, `thread_hash`, `unit`, `kind`, executor, alias, model, tokens, costs, `duration_s`, `outcome` and `tool_calls` count; field names follow the per-user stats rows so one reader serves both.

- GIVEN a run exit WHEN its `run` row and stats row are compared THEN their figures are equal

### CST-B25 The count of criteria left out is in the rows

WHEN a thread whose start left criteria out ([CTN-B7](thread-continuation.spec.md)) ends a segment THE engine SHALL add `criteria_left_out`, the number of those criteria, as a number to its `run` row, stats row and ledger row, built by the function of CST-B9, and to the row delivered to a sink, and add no such field for a thread that left none out.

- GIVEN a run whose start left out two criteria WHEN it exits THEN its `run` row, stats row and ledger row hold `criteria_left_out` 2, and the row delivered to a sink holds the number and no label or reason
- GIVEN a run whose start only changed a criterion WHEN it exits THEN its rows hold no `criteria_left_out`

### CST-B26 `stats` totals the criteria left out

WHEN `stats` totals the rows of a group THE engine SHALL show `criteria_left_out` for the group, the sum of its rows' counts, a row without the field counting 0.

- GIVEN a group of three rows holding the counts 2 and 1 and no field WHEN `stats` totals it THEN `criteria_left_out` is 3
- GIVEN a group none of whose rows holds the field WHEN `stats` totals it THEN `criteria_left_out` is 0

### CST-B10 Sinks configured

WHEN `config/sinks.json` of the home folder or the state root lists sinks, a state-root entry replacing a home one of its name, THE engine SHALL read each sink's `name` (a slug), `kind` (`directory`, or `otlp`, with the settings of [TEL-B49](telemetry-export.spec.md)), `user` (`name`, `hash` by default, or `none`), `repo` (`name` or `hash` by default) and, for a `directory` sink, its `path` (a folder every machine can write) and `include` (by default `run`, `heartbeat`, `supervision`).

- GIVEN a sink `team` in the home file and another `team` in the state root's WHEN a run ends THEN the state root's entry is the one used
- GIVEN no `sinks.json` WHEN a run ends THEN no sink gets anything

### CST-B27 A file the engine cannot use

WHEN `sinks.json` cannot be read, or holds no `sinks` list, two entries of one name, a name that is no slug, an unknown `kind`, or a `directory` entry without `path` or with a value its settings do not take, THE engine SHALL refuse every sink.

- GIVEN two sinks named `team` WHEN `stats` runs THEN it exits 2
- GIVEN the same file WHEN a run ends THEN no row is queued for any sink and the run's exit code is unchanged
- GIVEN a `directory` sink without `path` WHEN `stats flush` runs THEN it exits 2

### CST-B28 A refused `otlp` sink leaves the others

WHEN an `otlp` entry is refused or disabled for a reason that CST-B27 does not list THE engine SHALL leave every other sink in force, in a run and in the `stats` verbs.

- GIVEN a directory sink and an `otlp` sink at a public endpoint WHEN a run ends and `stats flush` runs THEN the directory sink gets the rows

### CST-B29 Rows go to folders only

WHEN rows or heartbeats are queued, delivered or synced THE engine SHALL leave every `otlp` sink out.

- GIVEN an `otlp` sink and a directory sink WHEN a run ends and `stats flush` runs THEN the directory sink gets the rows and no row is queued for the `otlp` sink
- GIVEN an `otlp` sink WHEN `stats sync` runs THEN nothing is copied for it

### CST-B30 A source that is no folder

WHEN `stats --source` names a sink that is not a configured `directory` sink THE engine SHALL exit 2, saying so.

- GIVEN an `otlp` sink `obs` WHEN `stats --source obs` runs THEN it exits 2

### CST-B31 A failing `otlp` sink is warned about

WHEN sending to an `otlp` sink has failed for 7 days THE engine SHALL show in `status` the warning line of CST-B12 for that sink.

- GIVEN an `otlp` sink whose receiver has refused every send for 8 days WHEN `status` runs THEN it shows one warning line for that sink

### CST-B32 The key of an `otlp` sink

WHEN a thread, user or repository is hashed for an `otlp` sink THE engine SHALL hash it as CST-B11 hashes a row's, with a secret key of that sink on this machine, made once and kept owner-only as the sink's `.key` file in the home folder's `outbox/`.

- GIVEN two processes of one machine WHEN each hashes one thread for the sink THEN the hashes are the same
- GIVEN two machines with a sink of one name WHEN each hashes one thread THEN the hashes differ
- GIVEN a run with an `otlp` sink WHEN it is exported THEN no exported byte holds the key

### CST-B11 Identity and privacy

WHEN a row is delivered to a sink THE engine SHALL identify the machine by the random UUID of `machine.json` (never a host name, MAC or serial), hash with one secret key per sink shared by every machine writing to it (kept in `<path>/sink.json`, created owner-only where the share allows by the first machine that writes, and the same key for the request digests of [IMD-B16](improvement-data.spec.md)), set `user` to the HMAC-SHA256 of the operator's git `user.email` (or the git user name only when the operator sets `name`), `repo_id` to the HMAC of the origin URL with scheme, credentials and `.git` removed (or `folder:<name>` without an origin), `thread_hash` to the HMAC of the thread id, keep `ticket` only with `sink.tickets = true`, keep `alias` only when it matches `[a-z0-9-]{1,40}`, and drop every free-text field, the row's `label` included; the local stats row keeps `thread_id`, `repo` and `state_root` in plain text because it never leaves the machine.

- GIVEN alias `fix canary now` WHEN a row is delivered THEN the alias is dropped
- GIVEN task id `PROJ-1-canary` WHEN a row is delivered THEN only `thread_hash` carries it, and `ticket` only with `sink.tickets`

### CST-B12 Delivery through the outbox

WHEN a row is due for a sink THE engine SHALL append a reference to the local row (`row_id`, month, state root, never the row) to `~/.tempergraph/outbox/<sink>.jsonl`, and a detached flusher started at `run_exit` (or `TEMPERGRAPH_FLUSHER=inline|off`), or `stats flush`, SHALL build the sink row with the key at delivery, append it inside `machines/<machine_id>/` only (`machine.json` with label, engine version and `first_seen`, `runs/<YYYY-MM>.jsonl`, `sessions/<YYYY-MM>.jsonl`, `supervision/<YYYY-MM>.jsonl`, `heartbeat.json` replaced atomically), remove the reference only after the write returns, treat a missing sink path as `unreachable` creating nothing there, and keep a failing sink's outbox, `status` showing one warning line after 7 days of failures.

- GIVEN a sink path that does not exist WHEN the flusher runs THEN nothing is created there and the outbox is kept

### CST-B13 Sync to the home folder

WHEN a flush or `stats sync` runs for a directory sink THE engine SHALL copy new bytes of every other machine's files into `~/.tempergraph/fleet/<sink>/machines/` (append-only files by offset, `heartbeat.json` whole), add this machine's own rows, de-duplicate by `row_id`, rebuild `rollup/<YYYY-MM>.json` and record the sync in `synced.json`; an offline machine keeps its last copy and says when it was synced, and the fleet copy is a cache whose deletion loses nothing the sink holds.

- GIVEN the fleet copy deleted WHEN `stats sync` runs THEN it is rebuilt from the sink

### CST-B14 Aggregate reader

WHEN `stats [--source <sink> | --local] [--sync] [--month YYYY-MM | --since <date>] [--by machine|user|repo|workflow|version|executor|model|ticket|exit|month|parent|schedule|level|decider|host] [--projection] [--live] [--json]` runs THE engine SHALL read, read-only and model-free (OVR-B15), the home folder (this machine's rows plus the fleet copy of every directory sink) with no `--source`, this machine only with `--local`, the sink folder directly with `--source`, pulling first with `--sync`; keep reported and estimated cost apart with the completeness flag, a total with any incomplete row being a lower bound that says so ([ADR `cost-when-executor-reports-tokens-only`](../adr/cost-when-executor-reports-tokens-only.adr.md)); group `--by machine` by label and the first 8 characters of `machine_id`; and drop a repeated `row_id`, skip and count under `unknown_schema` a row of a newer major schema, and keep twice and list in `duplicate_row_ids` with a warning a repeated `row_id` whose content differs.

- GIVEN a fixture with every row delivered twice WHEN totalled THEN each run counts once
- GIVEN two rows with one `row_id` and different exit codes WHEN read THEN both are shown and listed in `duplicate_row_ids`

### CST-B15 Projection

WHEN `stats --projection` runs THE engine SHALL add per workflow (and version with `--by version`) the median and 90th percentile of estimated cost per finished run, falling back to the reported cost for a run with no estimate, with the sample size, marking a projection over fewer than 5 runs `thin`; the orchestration supervisor reads it ([ORC](orchestration.spec.md)).

- GIVEN 3 finished runs of a workflow WHEN projected THEN the projection is marked `thin` with count 3

### CST-B16 Live view

WHEN `stats --live` runs THE engine SHALL list live runs on every machine from the heartbeats, mark a beat `stale` when it is older than 5 minutes and lists a running thread (a paused thread has no process to beat for it), and add the beat's age to a paused wait.

- GIVEN a beat 6 minutes old listing only paused threads WHEN read THEN it is not stale

### CST-B1 Nothing leaves by default

WHEN a run ends with no sink configured THE engine SHALL leave the outbox empty and write nothing outside the state root and `~/.tempergraph/`.

- GIVEN no sink WHEN a run ends THEN no file is created outside the state root and home folder

### CST-B2 Two machines, one folder

WHEN machines A and B, both configured with the same directory sink, each finish 3 runs THE engine SHALL show, by `stats --source team --by machine` on either, 3 runs for each with cost totals equal to the sum of their local stats rows.

- GIVEN 3 runs on each of A and B WHEN `stats --source team --by machine` runs THEN each shows 3 runs

### CST-B3 Offline machine

WHEN a laptop whose sink folder was unreachable for two days reconnects and a run ends THE flusher SHALL deliver every outbox row once in order, and a reader SHALL count each run once.

- GIVEN two days of queued rows WHEN delivered THEN each run is counted once

### CST-B4 Live across machines

WHEN `stats --source team --live` runs on machine A while a run has been paused for a person on machine B for 40 minutes THE engine SHALL list the run with its workflow, alias, state `paused` and waiting time, and no repository name when the sink hashes names.

- GIVEN a hashing sink WHEN the live run is listed THEN no repository name appears

### CST-B5 No text

WHEN runs complete under the canary test ([SEC-B2](security.spec.md)) with a sink of every kind at its default content level and every row included THE engine SHALL keep the canary out of every sink file, outbox row and export, the one exception being the text that [SEC-B14](security.spec.md) states.

- GIVEN request text or a tool input `echo canary` WHEN rows are delivered THEN neither appears
- GIVEN an `otlp` sink at the content level `tools` whose receiver is on loopback WHEN spans are sent THEN the canary is in no sink file and no outbox row

### CST-B7 Global numbers at home

WHEN `stats --by machine` runs on machine A, offline since its last sync an hour ago, while A and B share a directory sink THE engine SHALL read `~/.tempergraph/fleet/team/`, show both machines up to that sync and mark B's figures `synced 1 h ago`, and after A reconnects and syncs show B's newer runs with no sink read at query time.

- GIVEN A offline for an hour WHEN `stats --by machine` runs THEN B's figures are marked `synced 1 h ago`

### CST-B6 Sink failure is safe

WHEN a sink's write raises at a run's end THE engine SHALL keep the exit code the run would have had and the row in the outbox.

- GIVEN a raising sink WHEN a run ends THEN its exit code is unchanged and the row stays queued

## Acceptance criteria

- CST-AC1 (CST-B1, CST-B2, CST-B3, CST-B4, CST-B5, CST-B6, CST-B7, CST-B11, CST-B12, CST-B13): The behaviours pass with two simulated machines (two home folders) writing to one temporary folder
- CST-AC2 (CST-B9, CST-B14): Cost totals from `stats --source` equal the sum of the local stats rows of each machine for a fixture month
- CST-AC3 (CST-B14): Readers de-duplicate a fixture with every row delivered twice
- CST-AC4 (CST-B1): A test with no sink configured asserts no file is created outside the state root and home folder
- CST-AC5 (CST-B8, CST-B10, CST-B15, CST-B16, CST-B27): The index marks a gone path `missing`, a duplicate sink name is refused, a thin projection is marked, and a stale beat is marked only when it lists a running thread
- CST-AC6 (CST-B17): After `stats forget` on a fixture whose index lists one state root with a folder and one without, the index lists only the root with a folder
- CST-AC7 (CST-B18): After `stats forget` on a fixture whose stats of the current month hold rows of a root with a folder and of a root without one, the rows left in those stats are those of the root with a folder and any row an outbox still lists
- CST-AC8 (CST-B18): `stats forget` leaves the stats of an earlier month as they were
- CST-AC9 (CST-B19, CST-B20): `stats forget --check` on a fixture whose index lists a root without a folder that has rows in the current month's stats prints that root with its row count and leaves the index and every stats file byte for byte as they were, and `stats forget` then prints the same root and count
- CST-AC10 (CST-B21): With the index lock held by another process for more than 2 s, `stats forget` exits 2, says that the index is in use and changes no file
- CST-AC11 (CST-B22): With a stats file of the current month that `stats forget` cannot replace, the verb exits 1 and the index still lists the root whose rows that file holds
- CST-AC12 (CST-B22): After that failure, with the file replaceable, `stats forget` removes the root from the index and its rows from the stats
- CST-AC13 (CST-B23): A row of a root with a folder, appended to the current month's stats while `stats forget` runs, is in the stats when the verb ends
- CST-AC14 (CST-B24): `stats forget` given `--month`, with or without `--check`, exits 2, says that the verb takes no month and leaves the index and every stats file as they were
- CST-AC15 (CST-B25, CST-B26): A fixture run through `run` and `resume` with a scripted judge, started with two left-out entries, leaves `criteria_left_out` 2 in its `run` row, stats row and ledger row, equal in the three, and in a sink row as a number with no label or reason, a run that left none out leaves the field in none, and `stats` over both shows `criteria_left_out` 2 for the two runs
- CST-AC16 (CST-B27, CST-B28): A `sinks.json` with two entries of one name, or with a `directory` entry without `path`, has every sink refused, and one with a refused `otlp` entry still delivers to its other sinks
- CST-AC17 (CST-B29, CST-B30): With an `otlp` sink and a directory sink, a run's end, `stats flush` and `stats sync` queue and copy rows for the directory sink only, and `stats --source` naming the `otlp` sink exits 2
- CST-AC18 (CST-B31): After 7 days of failed sends to an `otlp` sink, `status` shows one warning line for it
- CST-AC19 (CST-B32): Two processes of one home folder give one thread one hash for an `otlp` sink, two home folders give different ones, and the key is in no exported byte

## Open questions

- Is a shared folder enough for the owner's machines, or is there a backend the owner already runs (which would make OTLP the main sink)? Owner: owner.
- Should a team sink also accept rows from CI runners, whose `machine_id` changes every job? The design suggests a fixed `machine.json` in the CI cache. Owner: owner.
