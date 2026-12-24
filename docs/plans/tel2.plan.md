---
task: tel2
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/telemetry-export.spec.md, plugins/tempergraph/docs/specs/telemetry-stored-export.spec.md, plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md, plugins/tempergraph/docs/specs/telemetry-content-levels.spec.md, plugins/tempergraph/docs/specs/central-run-stats.spec.md, plugins/tempergraph/docs/specs/run-events.spec.md, plugins/tempergraph/docs/specs/security.spec.md, plugins/tempergraph/docs/specs/local-observability-store.spec.md]
---

# Plan: traces without text to a loopback OpenTelemetry receiver

## 0. Hand-off

- Triage note: `docs/tasks/tel2.triage.md`; discovery hand-off: `docs/tasks/tel2.handoff.md`
- Specs read: the eight above (specs live in `plugins/tempergraph/docs/specs/`)
- Why this design: one pure builder turns the stored records into spans, and both the live export and `stats export` use it, so the two give the same trace (TSX-B1). The exporter is not built on the observer interface: its queue of 1 000 would lie before the 2 048 of TEL-B34, its drops could not reach the counts of TEL-B45, and it sees only the records of one log instance. The engine sends with its own transports, so no library reads proxy or header variables (TEL-B53, TEL-B55).
- Extra files opened beyond the reading list: `run/nodes.py`, `contracts.py`, `run/log.py`, `executors/launcher.py`, `executors/standins.py`, `executors/capabilities.py`, `run/outcome_record.py`, `observe/rows.py` (record fields and times the reading list does not give); `tempergraph.commands.json`, `tempergraph.regenerations.json` (commands); `test_sinks.py` and `test_suite_isolation.py` (pinned behaviour); the `in-process-observers-and-wider-hook-events` record (review note); `local-observability-store.spec.md` LOS-B10 (review note).

### Modules (under `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/`, a new package)

- `config.py`: `OtlpSink` (header values with `repr=False`), reading, refusal, header files, address rules.
- `names.py`: the table of TTM-B1 as data, the only place a span, event or attribute name is written; the pinned `semconv` `1.41.0` (research F12; settles U7).
- `spans.py`: records to spans; no optional import.
- `wire.py`: spans to OTLP JSON and protobuf; the two transports; `missing_extra()` and `transport(sink)`, the two seams tests replace. Optional packages are imported inside functions only.
- `delivery.py`: batches, outbox, flush, sink key.
- `export.py`: the live exporter of one segment and the `export` record.
- `verbs.py`: `stats export` and `stats --drops`.

### Reading a sink

- `observe/sinks.py`: `load` returns `directory` sinks only, so rows, heartbeats, sync, `--source` and `--live` leave `otlp` out unchanged (CST-B29, CST-B30); `rows.py`, `supervision_cost.py` and `forget.py` need no change. A new `otlp_entries(home, root)` gives the merged raw entries. The CST-B27 errors stay; `_sink` no longer raises for `otlp`. The `--source` message says no `directory` sink of that name is configured.
- One reason word per sink, the first that applies: `bad_setting` (TEL-B50, TEL-B5, a `user`, `repo` or `signals` value outside its set); `not_in_release` (TEL-B54: `local_only` or `private_hosts` present, `content` above `none`, `metrics` in `signals`); `unresolved` or `not_in_release` (TEL-B62); `no_extra` (TEL-B38); `no_headers` (TEL-B39, TEL-B59). `not_local` stays in the closed set and nothing produces it: TEL-B62 decides first, whatever TEL-B6 says (review note on TEL-B6's scenarios; no spec edit). `max_text_chars` is checked as a positive integer and has no other effect (A3).
- Addresses (TEL-B62, TEL-B55): every address of the host must be loopback, an IPv4-mapped IPv6 address read as IPv4. No port in the `endpoint` means 80 for `http`, 443 for `https`, 4317 for `grpc` and `grpcs`. The lookup at preflight is bounded by `max_wait_s` (at most 5 s, then `unresolved`) and its time counts against TEL-B44. Each request resolves again and connects to a loopback address only; with none left the request fails and its spans are kept.
- The key (CST-B32) is `outbox/<sink>.key`, mode 0600, made whole in a temporary file and linked into place, so of two processes one wins and the other reads it. A key that cannot be made or read disables the sink with `failed`. The key and outbox of a removed or renamed sink stay on disk; `stats flush` reports the outbox as `no longer configured` and keeps it.

### Spans from records

- Input: the thread's `run.jsonl`, `sessions/<key>/activity.jsonl` and `meta.json`, and the sink's key and settings. No checkpoint and no current settings or binding file are read, so nothing a record lacks is filled in from today's configuration. A half-written last line is skipped.
- Ids: `trace_id` is the 32 hex of `sinks.digest(key, "trace" + thread id + ts of the first run_started)`; `span_id` is 16 hex of the digest of the same facts and a path: `thread`, `segment/<n>`, `unit/<n>/<unit>/<visit>`, `attempt/<n>/<unit>/<visit>/<item>/<attempt>`, `session/<seq of attempt_start>`, `request/<session>/<i>`, `tool/<session>/<i>`, `check/<seq>`, `gate/<seq>`, `answer/<seq>`, the parts joined by NUL. The thread hash is `digest(key, thread id)` (TEL-B12).
- A segment is one `run_started`; with no `run_exit` (a killed process) it ends at its last record and lists exit code and reason as missing. The thread span runs from the first segment's start to the last closed segment's end and is sent again, with the same id, at each segment's end.
- A unit span is one per segment and visit (`unit_entered`; a visit continued in a later segment keeps its number and `entered_from`). A record with `child` names its unit `<child>/<unit>` everywhere. An attempt's number comes from the session keys; a unit with no session counts its gates. A session with no unit hangs under its segment. Items of a map give one attempt span each.
- A session is one `attempt_start` with its `agent_run` (infra retries share a key, so pair them in order). Request model: `session_opened.model`. Response model: the `usage.by_model` key of the requested family (the most output tokens among several), else missing. Declared effort: `agent_run.effort`, else `attempt_start.ladder.effort`; applied effort: `agent_run.effort` when `applied_options` holds `effort`, else missing. Outcome word: the one `rows.session_rows` gives, shared as a function.
- Provider (TEL-B24): `gcp.gemini` for `antigravity`; else the cloud name of a `provider` on the `agent_run` (`bedrock` `aws.bedrock`, `vertex` `gcp.vertex_ai`, `foundry` `azure.ai.inference`), else `anthropic`.
- Request rows (TEL-B17): one per entry of a `requests` list on the `agent_run` (`input_tokens`, `output_tokens`, `finish_reasons`, `start`, `end`), absent entry values listed as missing. No executor of this engine records it (there is no `messages-api` adapter), so fixtures supply it for TTM-AC1 and TTM-AC3, nothing new is written to the run log, and the mapping spec says so (Docs to update).
- Tools: `tool_started` and `tool_finished` lines paired by `call_id`; a try begins where the line number `n` starts again. Start and end are that try's `attempt_start` time plus `t`, clamped into the session; an unfinished call ends with the session and lists `tempergraph.tool.ok` as missing. With no journal and a non-empty `agent_run.tools`, no tool span is made and the session lists `gen_ai.tool.name` as missing.
- Check: start is its `ts` less `duration_s`. Gate: start is its judgement's `ts` (else its own); verdict is the record's `verdict`, else its `token`; route target through `events.route_unit`; met counts the judgement statuses `MET` or `N/A`, total counts all. Verdict event: the judgement's confidence and the verdict (no judge: score missing). Criterion events and the two digests go on the judge's session, and on the re-read session for the ids in `reread`.
- Pause events on the segment. Answer span: a `human` record of a resumed segment, from the segment's start to the record, wait since the unit's last `pause`, a link to the last `gate` of that unit before the pause (none: no link). The decision word drops an `answer:` value and keeps `rewind:<unit>` and `back:<unit>`.
- Outcome event from the latest `outcome` record: verdict, met counts `outcome_record.PASSED`, total all criteria.
- A parent ends no earlier than its children. Each span is closed or open: a session, tool, check, gate and attempt close at the attempt's gate (or the segment's end); a unit at a gate whose token is not `RETRY`, at its next entry or at the segment's end; segment and thread at the segment's end.
- `missing` lists every table attribute of the row that the records do not hold, except `tempergraph.cost.reported_usd` of a session whose executor reported none, and no OpenInference duplicate. `tempergraph.spans_dropped` is the count of this sink for this segment (live: at build; stored: from its `export` record; no record: missing).
- Every attribute value and span name passes `security.scrub.scrub` (TCL-B5) and then is cut to 256 characters (TEL-B40). Ids, trace id and span id are not rewritten. No record field that holds text (`evidence`, `notes`, `resume`, `question`, `label`, `request`, `last_text`, `input_summary`, `gap_statement`, `remarks`) is read into a span.
- Resource: `service.name`, `service.version`, `tempergraph.machine_id`, `tempergraph.semconv`, and `tempergraph.user` and `tempergraph.repo_id` as `sinks._who` and `_repo_id` give them for the sink's `user` and `repo`.

### Delivery and the live exporter

- One request holds at most 100 spans. HTTP uses `http.client` to the resolved loopback address, with the endpoint's host as `Host` and TLS name, the path of TEL-B58, no proxy and no redirect; a status other than 2xx, or a partial success with rejected spans, is a rejection. gRPC uses a channel to `ipv4:<ip>:<port>` or `ipv6:[<ip>]:<port>` with `grpc.enable_http_proxy` 0, the host as authority and TLS name, header names in lower case. Each request waits at most 10 s (TEL-B35). Errors are kept as the exception's type name only: no message, header value or span text is logged.
- `_drive` in `run/runner.py` makes a `LiveExport` for each segment after the lock is held and sets it on the `RunLog` as `log.export`; `RunLog._write` calls `log.export.on_record(kind)`, which only sets a flag and never raises. A feeder thread rebuilds spans on `gate`, `unit_entered`, `pause` and `run_exit`, and queues each closed span once. Each sink has its own sender thread and its own queue: spans queued or in flight are at most 2 048, the rest are dropped `full` (TEL-B34). A batch that fails goes to the outbox at once.
- At the end of `_drive` (`finally`, after `hub.close()`), `close()` does the final build on the run's own thread, then drains all sinks at once, each until its own deadline of `max_wait_s` less the preflight time and a tenth kept for writing; so two sinks add the larger bound, not the sum (TEL-B44). What is queued or in flight at the deadline goes to the outbox. A span that raises while built or encoded is dropped `failed` (TEL-B57), and no error leaves the exporter (TEL-B4).
- `close()` then writes one record per sink, `log.write("export", sink=, sent=, dropped={word: n}, outbox=, reason=)`, also for a refused or disabled sink (TEL-B45, TSX-B3). This record is the "recorded" warning of TEL-B38: the word is written nowhere else in the run's files (review note).
- Warnings: `_drive` puts `<word>: sink '<name>': <cause, the host for an address>` in the outcome's warnings; `_start` keeps them first, before the workspace and preflight warnings, and `resume` already appends to them. The `no_extra` line ends with `<shlex.quote(sys.executable)> -m pip install 'tempergraph[otel]'`.
- Outbox: the folder `outbox/<sink>.otlp/`, one file per request (OTLP JSON, at most 100 spans, mode 0600, written whole and renamed), so no append races a flush and no row reference is mixed with spans. `flush` takes `sinks._locked`, sends the files in name order, removes each accepted one, goes on after a rejection and stops at a failed connection or timeout (TEL-B60). A batch a receiver rejects for good stays and is sent at every flush. A refused or disabled sink's files stay; `stats flush` reports `delivered`, `kept` (spans) and the reason word for it. A failed send writes the sink's `.state.json`, so `status` warns after 7 days (CST-B31); success removes it. No size bound (hand-off's open question, answer a).
- `stats flush` sends `otlp` outboxes. So does the detached flusher when rows start it; no flusher is started for spans alone, and the in-process mode (`TEMPERGRAPH_FLUSHER=inline`) skips spans, so a run waits for them only within `max_wait_s` (U8). Spans a killed process held are rebuilt by `stats export`.

### Stored export and drops

- `stats export <thread> | --since <date> [--sink <name>]`, `stats --drops [--since <date>]`. In `cli/observe_cli.py` the additions are one block after the last `stats` argument (`thread`, `--sink`, `--drops`) and one branch after `home = home_path()` that hands over to `verbs.py`; the only existing lines edited are the `choices` and `help` of `action`. Nothing is reordered or reformatted.
- The thread is resolved as other verbs resolve a selector. Exit 2: an unknown thread; both or neither of thread and `--since`; no `otlp` sink; two and no `--sink`; `--sink` that names no `otlp` sink (a `directory` one included); a refused or disabled sink, with its word (and the command for `no_extra`) (TSX-B2, A4).
- It sends batch by batch with no queue, so it drops nothing for `full` (TSX-B1). Each request waits at most 10 s. At the first failed connection or timeout it stops trying and writes all that is left, of later threads too, to the outbox; a rejected batch goes to the outbox and the next is sent. Exit 0 (TSX-B5). It writes only in the home folder.
- A thread whose lock is held (`is_held`, which creates nothing) gives its closed spans only, so no open `thread` or `segment` span is sent and the live export later sends them under the same ids (U6).
- `--since`: threads of the state root whose latest segment has a `run_exit` with exit code other than 3 and a date on or after it. None: 0 threads, exit 0. A thread that cannot be read is listed as `unread` and the rest are sent.
- Output: `schema_version`, `sink`, `threads`, `spans_sent`, `spans_queued`, `missing` (sorted names), `unread`.
- `--drops` reads the `export` records of the current state root and of every root of the machine index, and prints one row per sink, root and thread: sent, dropped by word, written to the outbox, reason words. With no `otlp` sink in any of those files and no record it says that no sink exports. Exit 0, writes nothing.

### Other lines settled

- Not built here, as candidate issues only: a flush dropping a directory-outbox line whose local row is missing, and the unlocked append to a directory outbox. The span outbox has neither.
- The `resume` path attaches the export warnings only; its other preflight warnings stay as they are.
- A managed install does not take the extra (`install/bootstrap.py`, `install/update.py` unchanged): the warning and the guide give the command, and say an update needs it again.
- A carried thread shows as a second trace on another machine (CST-B32).
- An `otlp` entry that was refused before is used after the upgrade: the guide and the change note say so.
- Review notes: the repeated scenarios of TEL-B55 and the reworded lines of TEL-B6, TEL-B42, TEL-B52 need no code and no edit here. The observers record stays true of observers, which are still loaded by name only; the exporter is not one, so no row contradicts it. LOS-B10 gains the new home files (Docs to update).
- Reach: `rows.py`, `supervision_cost.py` and `forget.py` need no change (above); `cli/main.py` needs none (`stats` is already listed, and `stats export` writes no state root, so CLI-B8 stays true).

### Tests

- Fixtures are run logs written by the test or runs with stand-in executors; names are the tests' own. No host but loopback, no live session, no pinned change note id.
- Mapping tests read the builder's spans (the in-memory exporter) and need no extra. Delivery tests use a stub receiver on loopback (HTTP and gRPC) and `pytest.importorskip` with a reason. **Every criterion id that a test row proves is also carried by at least one test that runs without the extra**, through `wire.transport` and `wire.missing_extra` replaced by a recording, refusing or hanging transport: whether the extra is installed where the gate runs was not checked.
- `test_sinks.py` lines 191-193 assert that an `otlp` entry makes `stats` exit 2: that assertion changes to the refusal of CST-B28. Before any other signature change, search the tests for code that pins it (the extras list of `pyproject.toml`, the CI file's install line).

### Not built, for the report

Metrics (TEL-B25 to TEL-B31, TEL-AC4 for metric names, TEL-AC5); the text levels (TCL-B2 to TCL-B4, TCL-B6 to TCL-B8); the local-receiver rule and the rules of its sends (TEL-B6, TEL-B41 to TEL-B43, TEL-B52, TEL-AC13, TEL-AC18, TEL-AC23), with TEL-B62 and TEL-B55 as the loopback limit until then. Each goes to the next slices of the trace export, and `not_in_release` is removed for levels and local settings in `config.py` by the slice that builds them. TCL-B5 is built (A1). No executor records model requests.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A thread's records give one trace with the table's spans, events and attributes, in their order and nesting, with the same ids in every process and export; a value a record lacks is listed in `missing` | TEL-B1, TEL-B2, TEL-B12 to TEL-B24, TTM-B2, TTM-B3, TTM-B5 to TTM-B8, TTM-B10, TTM-AC2 to TTM-AC6, TEL-AC1 |
| R2 | AC 1 | An export carries the resource attributes, with hashes made with the sink's own key on this machine | TEL-B32, TEL-B33, CST-B32, CST-AC19, TEL-AC1 |
| R3 | AC 2 | Every name of a trace comes from one table, the OpenInference names only with `conventions` `both`, and a drift test holds export and table to each other at both values | TTM-B1, TTM-B9, TTM-AC1 |
| R4 | AC 3 | With no `otlp` sink nothing is sent; an `otlp` sink is read with its defaults, a bad value refuses it alone, rows and heartbeats leave it out, and its level comes only from the two files | TEL-B7, TEL-B11, TEL-B49 to TEL-B51, TEL-B53, CST-B10, CST-B27 to CST-B30, TEL-AC16, TEL-AC17, CST-AC16, CST-AC17 |
| R5 | AC 3 | The endpoint's scheme picks gRPC or HTTP/protobuf, the header lines of the profile go with every request, connections stay on loopback, and no header value is in a log, record or error | TEL-B8 to TEL-B10, TEL-B55, TEL-B58, TEL-B59, TEL-AC6, TEL-AC7, TEL-AC19 |
| R6 | AC 4 | At the default level no text is in any exported byte, outbox file, log or error; a credential-shaped value is replaced and a value is cut at 256 characters | TEL-B3, TCL-B5, TEL-B40, TCL-AC1, TCL-AC3, TEL-AC12 |
| R7 | AC 4 | A text level, a local-receiver setting, `metrics`, another `semconv` or a host beyond loopback refuses the sink with its reason word, and nothing is sent to it | TEL-B5, TEL-B54, TEL-B62, TEL-AC8, TSX-B2 |
| R8 | AC 5 | A failing exporter, a silent receiver, a missing package or header file changes no exit code or verdict, adds at most `max_wait_s`, drops the surplus beyond 2 048 with a count, accounts for every span and records the reason once; a sink alone starts the export | TEL-B4, TEL-B34, TEL-B35, TEL-B38, TEL-B39, TEL-B44, TEL-B56, TEL-B57, TSX-B3, TEL-AC3, TEL-AC9, TEL-AC10, TEL-AC20, TEL-AC21, TSX-AC1 |
| R9 | AC 6 | Unsent spans wait in the sink's outbox until a flush gets them accepted, each segment's counts are recorded, `stats --drops` shows them and changes nothing, and `status` warns after 7 days | TEL-B36, TEL-B37, TEL-B45, TEL-B46, TEL-B60, CST-B31, TEL-AC11, TEL-AC14, CST-AC18 |
| R10 | AC 7 | `stats export` sends a stored thread or a window as the live trace, writes nothing to the state root, calls no model, prints what it sent, queued and lacks, and exits 2 with no sink to send to; a receiver's deletion changes nothing | TEL-B47, TEL-B48, TSX-B1, TSX-B2, TSX-B4, TSX-B5, TTM-B11, TEL-AC15, TSX-AC2 to TSX-AC4, TTM-AC7 |
| R11 | AC 8 | Without the optional packages the engine installs and every verb behaves as with them, apart from sending, and the first warning of a run with an `otlp` sink gives the install command | TEL-B38, TEL-B61, TEL-AC9, TEL-AC22 |
| R12 | AC 8 | The extra `otel` of `pyproject.toml` holds `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http` and `opentelemetry-exporter-otlp-proto-grpc`, each `>=1.46.2,<2` (research F21) | TEL-B38, TEL-B61 |
| R13 | AC 9 | The guide section "Read a run as a trace" gives the sink, the commands, what arrives and what does not yet, with a receiver on the same machine | TEL-B8, TEL-B47, TEL-B48, TEL-B54, TEL-B59, TEL-B62 |
| R14 | AC 10 | Each acceptance criterion behind AC 1 to AC 8 has a generic, model-free test that fails at the base, on loopback only; tests of the real wire skip with a reason without the extra, and CI's suite installs it | TEL-AC1, TEL-AC3, TTM-AC1, TCL-AC1, TSX-AC1, CST-AC16 |
| R15 | AC 11 | What is built is marked in the specs, the code report lists each behaviour not built with the slice that will build it, and one `added` change note says what a user can and cannot do yet | TEL-B54, TEL-B62, TEL-B17 |

## 2. Phases

### Phase 1: Sink settings and refusals

Goal: an `otlp` entry is read into settings with its defaults or one reason word, the sink's key is made, and directory sinks, rows, heartbeats and the `stats` verbs behave as if the entry were not there (R4, R7; `observe/sinks.py`, `telemetry/config.py`, the key in `telemetry/delivery.py`, `test_sinks.py`).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R4, R7 | `plugins/tempergraph/engine/tests/test_telemetry_config.py` | TEL-AC16, TEL-AC8, TEL-AC17, AC 3, AC 4 | New file, no extra needed: a sink with only `endpoint` takes every default of TEL-B49; a bad value, `headers_profile` `../other` and an `endpoint` with no scheme or host give `bad_setting`, as does another `semconv`, while `1.41.0` is accepted; `local_only`, `private_hosts`, `content` above `none` and `metrics` give `not_in_release`, `content` `none` and `max_text_chars` are accepted; with the resolver replaced, a public or `10.1.2.3` address gives `not_in_release`, an unresolved host `unresolved`, a slow lookup `unresolved` within `max_wait_s`; a missing extra gives `no_extra`; header files are read from the home `config/headers/` only (comments and blanks skipped, a line with no colon or a missing file is `no_headers`, an empty file is used); a planted header value is in no repr or error; only the two `sinks.json` files set a level (no package, `--set` or environment value); every reason is a word of TEL-B51 | ✓ 2026-12-24 | |
| 1.2 | test | R2, R4 | `plugins/tempergraph/engine/tests/test_telemetry_config.py` | CST-AC19, AC 1 | The sink key: two processes of one home folder hash one thread alike, two home folders differ, `outbox/<sink>.key` is mode 0600 and made once when two make it at once, and a key that cannot be made or read gives `failed` | ✓ 2026-12-24 | |
| 1.3 | test | R4 | `plugins/tempergraph/engine/tests/test_sinks.py` | CST-AC16, CST-AC17, AC 3 | Replace the assertion of `test_config_errors_exit_2` that an `otlp` entry makes `stats` exit 2: with a refused `otlp` entry beside a directory sink a run's end, `stats flush` and `stats sync` queue and copy rows for the directory sink only and queue none for the `otlp` sink; `stats --source` naming the `otlp` sink exits 2; two entries of one name, a name that is no slug (also on an `otlp` entry), an unknown `kind` and a `directory` entry without `path` still refuse every sink | ✓ 2026-12-24 | |
| 1.4 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/__init__.py` | | New package with a docstring only; it imports no optional package | ✓ 2026-12-24 | |
| 1.8 | code | R11 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/wire.py` | | New file with `missing_extra()` alone at first: whether the three optional packages can be found, importing none of them at module level | ✓ 2026-12-24 | |
| 1.5 | code | R4, R5, R7, R11 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/config.py` | | `OtlpSink` (header values with `repr=False`) read from a raw entry with the defaults of TEL-B49; one reason word per sink in the order of the hand-off (`bad_setting`, `not_in_release`, `unresolved` or `not_in_release` by address, `no_extra` through `wire.missing_extra()`, imported inside the function, `no_headers`); header files of `config/headers/` in the home folder; address rules (every address loopback, an IPv4-mapped IPv6 read as IPv4, default ports 80, 443 and 4317, lookup bounded by `max_wait_s` and at most 5 s, its time returned); `not_local` stays in the closed set of words | ✓ 2026-12-24 | |
| 1.6 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/delivery.py` | | The sink key of CST-B32: `outbox/<sink>.key`, mode 0600, written whole to a temporary file and linked into place so the loser of two processes reads the winner's; a key that cannot be made or read is reported so the sink is disabled with `failed` | ✓ 2026-12-24 | |
| 1.7 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` | | `load` checks every entry as CST-B27 says (slug and duplicate names of `otlp` entries too) and returns `directory` sinks only; `_sink` no longer raises for `otlp`; new `otlp_entries(home, root)` gives the merged raw `otlp` entries; the `--source` message of `rows_for` and `live` says that no `directory` sink of that name is configured | ✓ 2026-12-24 | |

### Phase 2: Spans from records

Goal: a stored or written fixture thread gives exactly the trace of the mapping table, with deterministic ids, resource attributes, `missing` names, scrubbed and bounded values and no text (R1, R2, R3, R6; `telemetry/names.py`, `telemetry/spans.py`).
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R1 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | TTM-AC2, TEL-AC1, AC 1 | New file, no extra needed: helpers that write a fixture thread (`run.jsonl`, `activity.jsonl`, `meta.json`, own names) for later test files to import; a thread paused once gives one trace, two segments, unit visits and attempts in order and nesting, the second segment after the first, parents ending no earlier than children, the same ids and one thread hash (not the thread id) from two processes and from a second build, a half-written last line skipped, a killed segment ending at its last record with exit code and reason in `missing`, and a child unit named `<child>/<unit>` | ✓ 2026-12-24 | |
| 2.2 | test | R2 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | TEL-AC1, AC 1 | Resource attributes `service.name`, `service.version`, `tempergraph.machine_id`, `tempergraph.semconv` (`1.41.0`), and `tempergraph.user` and `tempergraph.repo_id` hashed by default, named or left out as the sink's `user` and `repo` say | ✓ 2026-12-24 | |
| 2.3 | test | R1 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | TTM-AC3, AC 1 | Fixture sessions of each executor (step, judge, re-read, reader, infra retry, map items): agent name, provider including a cloud provider and `gcp.gemini`, requested and dated model, tokens, both efforts, costs (reported only when reported), outcome word, `request` spans from a `requests` list on the record and none for agent sessions, `tool` spans paired by `call_id` with restarted tries, clamped times, an unfinished call, and no tool span with `gen_ai.tool.name` in `missing` where the journal is gone | ✓ 2026-12-24 | |
| 2.4 | test | R1 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | TTM-AC4, TTM-AC5, AC 1 | `check`, `gate`, the `verdict` event, one `criterion` event per criterion with the two digests (the re-read session holding those of `reread`), route target, met and total, the `pause` event, the `answer` span with decision word (no `answer:` value, `rewind:` and `back:` kept), wait and link (none without a gate), and the `outcome` event, absent when the gate was not reached | ✓ 2026-12-24 | |
| 2.5 | test | R1 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | TTM-AC6, AC 1 | A stored session with no prompt digest gives a span without it that lists it in `missing`; a session holding every value has no `missing`; a session with no reported cost does not list it; `tempergraph.spans_dropped` follows the given count and is missing without one | ✓ 2026-12-24 | |
| 2.6 | test | R3 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | TTM-AC1, AC 2 | Drift test at `genai` and `both`: every span, event and attribute name of the table of TTM-B1 (read from the spec file) against the names the fixture runs export, failing when either side has a name the other lacks; no `openinference` or `llm` name at `genai`; no row marked `messages` or `tools` | ✓ 2026-12-24 | |
| 2.7 | test | R6 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | TCL-AC1, TCL-AC3, TEL-AC12, AC 4 | A canary in every text field of the fixture records and journal is in no built span or resource; a credential-shaped alias and unit name arrive as the scrubber's replacement in attributes and span names; a 300-character value is cut to at most 256; ids are not rewritten | ✓ 2026-12-24 | |
| 2.8 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/names.py` | | The table of TTM-B1 as data, the only place a span, event or attribute name is written, with the OpenInference names marked for `both`, and the pinned `semconv` `1.41.0` | ✓ 2026-12-24 | |
| 2.9 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` | | Move the outcome word of `session_rows` into a function `session_outcome(record)` that `session_rows` calls, its result unchanged, for the spans to use | ✓ 2026-12-24 | |
| 2.10 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/spans.py` | | The pure builder from a thread's records, the sink's key and settings and a dropped count: span model, ids of the hand-off, thread, segment, unit, attempt and session spans with parents, times and closed or open state, the thread hash | ✓ 2026-12-24 | |
| 2.11 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/spans.py` | | Session values (provider, models, tokens, efforts, costs, outcome) and `request` and `tool` spans as the hand-off says, using `rows.session_outcome` | ✓ 2026-12-24 | |
| 2.12 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/spans.py` | | `check`, `gate`, `verdict`, `criterion`, `pause`, `answer` and `outcome` spans and events as the hand-off says | ✓ 2026-12-24 | |
| 2.13 | code | R1, R2, R6 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/spans.py` | | Resource attributes through `sinks._who` and `_repo_id`, the `missing` lists, every value and span name through `security.scrub.scrub` then cut to 256 characters, no text field of a record read | ✓ 2026-12-24 | |

### Phase 3: Wire and outbox

Goal: spans reach a loopback receiver over HTTP/protobuf or gRPC with the profile's header lines, and what is not accepted waits in the span outbox until a flush delivers it (R5, R9, R11; `telemetry/wire.py`, `telemetry/delivery.py`, `observe/sinks.py` flush).
Weight: heavy (many-tests)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R5 | `plugins/tempergraph/engine/tests/test_telemetry_delivery.py` | TEL-AC6, TEL-AC7, AC 3 | New file: a stub receiver on loopback (HTTP, and gRPC under `pytest.importorskip` with a reason) and recording, refusing and hanging transports set on `wire.transport` and `wire.missing_extra`, for later test files to import; built spans handed to delivery (no run) arrive in batches of at most 100, by the transport the scheme names, at a path with `/v1/traces` added once, with the header lines on every request (lower-case names on gRPC) and a planted header value in no log, record or error also when rejected; each id is carried by a test that runs without the extra | ✓ 2026-12-24 | |
| 3.2 | test | R5 | `plugins/tempergraph/engine/tests/test_telemetry_delivery.py` | TEL-AC19, AC 3 | With `HTTPS_PROXY` naming a stub proxy no byte reaches it; a redirect to a public address is not followed; a host that resolves to `10.0.0.5` at send gets no byte and its spans are kept; a status other than 2xx and a partial success with rejected spans are rejections; a silent receiver is given up on after 10 s (the bound shortened in the test); each also through a test that needs no extra | ✓ 2026-12-24 | |
| 3.3 | test | R9 | `plugins/tempergraph/engine/tests/test_telemetry_delivery.py` | TEL-AC11, CST-AC18, AC 6 | A failed batch is written to `outbox/<sink>.otlp/` as OTLP JSON, mode 0600; `stats flush` sends it once the receiver is back, keeps what was not accepted, goes on after a rejection, stops at a failed connection, reports a refused, disabled or removed sink's files as kept; the in-process flusher mode sends no spans; 8 days of failures give one `status` warning line and success removes it | ✓ 2026-12-24 | |
| 3.4 | code | R3, R5, R11 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/wire.py` | | Spans to OTLP JSON with the standard library only (so an outbox and the replaced transports need no extra) and to protobuf inside functions; `missing_extra()` and `transport(sink)` | ✓ 2026-12-24 | |
| 3.5 | code | R5, R7 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/wire.py` | | The HTTP transport (`http.client` to the resolved loopback address with the endpoint's host as `Host` and TLS name, path of TEL-B58, no proxy, no redirect) and the gRPC transport (channel to the `ipv4:` or `ipv6:` address, `grpc.enable_http_proxy` 0, host as authority, lower-case header names), resolving again at each request, 10 s per request, errors kept as the exception's type name only | ✓ 2026-12-24 | |
| 3.6 | code | R5, R9 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/delivery.py` | | Batches of at most 100 spans, the outbox folder of one whole file per request, and the flush under `sinks._locked` in name order that removes only accepted files, stops at a failed connection or timeout, writes or removes `outbox/<sink>.state.json`, and reports `delivered`, `kept` and the reason word (`no longer configured` for an unknown sink) | ✓ 2026-12-24 | |
| 3.7 | code | R9 | `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` | | `flush` takes a keyword `spans` (default true) and adds the result of each `outbox/<sink>.otlp/` to `sinks` through the delivery flush, imported inside the function; `start_flusher` passes false in the in-process mode and starts no flusher for spans alone | ✓ 2026-12-24 | |

### Phase 4: Live export of a run

Goal: a segment with an accepted sink exports itself within the time and queue bounds, accounts for every span, writes its `export` records and warnings, and no failure changes the run (R4, R6, R8, R9; `telemetry/export.py`, `run/runner.py`, `run/log.py`).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | test | R8 | `plugins/tempergraph/engine/tests/test_telemetry_live.py` | TEL-AC3, TEL-AC10, TEL-AC21, AC 5 | New file, runs with stand-in executors, transports replaced as in 3.1: a transport and a span build that raise leave exit code and verdicts as with no sink (the failed span counted `failed`); against a hanging receiver a run of more than 2 048 spans drops the surplus as `full`, spans in the outbox and dropped add up to all, and the added wall time stays within `max_wait_s`, also with two sinks | ✓ 2026-12-24 | |
| 4.2 | test | R4, R8, R9 | `plugins/tempergraph/engine/tests/test_telemetry_live.py` | TEL-AC20, TEL-AC6, TSX-AC1, TEL-AC9, AC 5 | A run with no `otlp` sink sends no request; one sink and no `observe.observers` sends the trace, spans and no metric; an accepted and a refused sink leave one `export` record each per segment (counts, or the reason word), also across a pause and resume; a run with no extra or a missing header file starts, sends nothing and records why, its first warning holding the `-m pip install 'tempergraph[otel]'` command (also on `resume`) | ✓ 2026-12-24 | |
| 4.3 | test | R2, R6, R7 | `plugins/tempergraph/engine/tests/test_telemetry_live.py` | TCL-AC1, CST-AC19, TEL-AC8, TEL-AC11, AC 4 | A canary in the request, a prompt, a reply and a tool result of a fixture run is in no exported byte, outbox file, log, record or error text also when the receiver rejects; the key is in no exported byte; a refused sink's run starts and sends nothing; a run against a refusing receiver leaves its spans in the outbox and `stats flush` delivers them | ✓ 2026-12-24 | |
| 4.4 | code | R8, R9, R11 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/export.py` | | `LiveExport` of one segment: a feeder thread that rebuilds on `gate`, `unit_entered`, `pause` and `run_exit` and queues each closed span once, one sender thread and a queue of at most 2 048 per sink (`full` beyond), a failed batch to the outbox at once, `close()` with the final build, the drain of all sinks to `max_wait_s` less preflight time and a tenth, the rest to the outbox, `failed` for a span that raises, one `export` record per sink (`sent`, `dropped`, `outbox`, `reason`), and the warning lines; no error leaves it | ✓ 2026-12-24 | |
| 4.5 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/run/log.py` | | `RunLog` holds `export` (default none; `ChildLog` reads the parent's) and `_write` calls `export.on_record(kind)` after a record is appended, without letting anything raise | ✓ 2026-12-24 | |
| 4.6 | code | R4, R8, R11 | `plugins/tempergraph/engine/src/tempergraph/run/runner.py` | | `_drive` makes the `LiveExport` after the lock is held, sets it on the log, closes it in `finally` after `hub.close()` and puts the warnings in the outcome; `_start` keeps them first, before the workspace and preflight warnings; `resume` appends after them; no signature changes | ✓ 2026-12-24 | |

### Phase 5: Stored export and drops

Goal: `stats export` sends one thread or a window as the live trace and `stats --drops` shows the recorded counts, both leaving the state root as it was (R10, R9; `telemetry/verbs.py`, `cli/observe_cli.py`).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 5.1 | test | R10 | `plugins/tempergraph/engine/tests/test_telemetry_verbs.py` | TEL-AC15, TSX-AC2, TTM-AC7, AC 7 | New file: a finished thread sent by `stats export` to a receiver started afterwards is one trace with no text; `--since` sends finished, stopped and failed threads of the window and not paused ones, lists an unreadable one as `unread`, and gives 0 threads for an empty window; live and stored spans are the same, pruned session logs give `missing` names; a running thread sends closed spans only; a trace deleted at the receiver leaves `status` and records as they were | ✓ 2026-12-24 | |
| 5.2 | test | R10, R7 | `plugins/tempergraph/engine/tests/test_telemetry_verbs.py` | TSX-AC3, TSX-AC4, AC 7 | Exit 2 naming the cause and no byte sent for no `otlp` sink, two and no `--sink`, `--sink` naming a directory sink, a refused sink, no extra (with the command), an unknown thread, and both or neither of thread and `--since`; a refusing or silent receiver prints 0 sent, the number queued and the `missing` names, exits 0, stops trying after the first failed connection, and leaves the state root byte for byte | ✓ 2026-12-24 | |
| 5.3 | test | R9 | `plugins/tempergraph/engine/tests/test_telemetry_verbs.py` | TEL-AC14, AC 6 | `stats --drops` shows sent, dropped by word, outbox and reason per sink, root and thread from the current root and the indexed roots, honours `--since`, says that no sink exports when there is none, exits 0 and changes no file | ✓ 2026-12-24 | |
| 5.4 | code | R10 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/verbs.py` | | `stats export`: thread or window and sink resolution with the exit 2 causes, batch by batch with no queue, the outbox at failure, closed spans only for a held lock (`is_held`), and the output `schema_version`, `sink`, `threads`, `spans_sent`, `spans_queued`, `missing`, `unread` | ✓ 2026-12-24 | |
| 5.5 | code | R9 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/verbs.py` | | `stats --drops`: the rows from the `export` records of every state root, read only | ✓ 2026-12-24 | |
| 5.6 | code | R9, R10 | `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` | | Add `export` to the `choices` and `help` of `action`; one block after the last `stats` argument (`thread`, `--sink`, `--drops`) and one branch after `home = home_path()` that hands over to `verbs.py`; nothing reordered or reformatted | ✓ 2026-12-24 | |
| 5.7 | code | R10 | `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/spans.py` | | An `export` record moves no segment's end, and so not the thread's end: the live export writes it after its last build, and without this a stored export gives other times than the live one (TSX-B1); every other record extends its segment as before, and no signature changes | ✓ 2026-12-24 | |

### Phase 6: Extra, CI and documents

Goal: the `otel` extra is declared and installed by CI's suite job, the guide and the marked documents say what this release does, and one change note of kind `added` (`data/changelog/0.13.0.json`, next free id at the base, `line` within 25 words and 200 characters) says what a user can do and not yet (R11, R12, R13, R14, R15; `pyproject.toml`, `.github/workflows/ci.yml` line 71 only).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 6.1 | test | R11, R12 | `plugins/tempergraph/engine/tests/test_telemetry_extra.py` | TEL-AC22, AC 8 | New file: with the extra absent (the seam, and a blocked `opentelemetry` and `grpc` import) `list`, `stats`, `stats flush` and a run with an `otlp` sink exit as with it and waiting spans stay; `pyproject.toml` declares `otel` with the three packages, each `>=1.46.2,<2`, and the core dependencies hold none | ✓ 2026-12-24 | |
| 6.2 | test | R14 | `plugins/tempergraph/engine/tests/test_telemetry_extra.py` | AC 10 | The suite job of `.github/workflows/ci.yml` installs `'.[dev,otel]'` | ✓ 2026-12-24 | |
| 6.3 | test | R13 | `plugins/tempergraph/engine/tests/test_telemetry_extra.py` | AC 9 | The guide section "Read a run as a trace" does not say it is not built; it shows a loopback sink, `grpc://localhost:4317`, `config/headers/`, `stats export`, `stats --drops`, `not_in_release` and the install command, and every address in its sink examples is loopback | ✓ 2026-12-24 | |
| 6.4 | test | R15 | `plugins/tempergraph/engine/tests/test_telemetry_extra.py` | AC 11 | `0.13.0.json` holds an `added` entry about the `otlp` sink, found by its text and not its id, with a `line` within 25 words and 200 characters saying what is not yet; the trace-export specs hold their `Not built yet:` lines, the mapping spec's naming `request` spans | ✓ 2026-12-24 | |
| 6.5 | chore | R12 | `plugins/tempergraph/engine/pyproject.toml` | | Add the extra `otel` with `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http` and `opentelemetry-exporter-otlp-proto-grpc`, each `>=1.46.2,<2` | ✓ 2026-12-24 | |
| 6.6 | chore | R14 | `.github/workflows/ci.yml` | | Line 71 only: the suite job installs `'.[dev,otel]'` | ✓ 2026-12-24 | |
| 6.7 | docs | R13 | `plugins/tempergraph/docs/guides/running-workflows.guide.md` | | Rewrite "Read a run as a trace" for what is built: a loopback receiver (`grpc://localhost:4317` for gRPC), the header file in `config/headers/`, `stats export`, `stats --drops`, what arrives and that no text, metrics or private-network receiver do, `not_in_release`, the managed install's command (again after an update) and that an `otlp` entry refused before is now used | ✓ 2026-12-24 | |
| 6.8 | docs | R15 | `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md` | | Add under a new `## Open questions` a `Not built yet:` line: no executor of this release records its model requests, so a run's trace holds no `request` span (TEL-B17) | ✓ 2026-12-24 | |
| 6.9 | docs | R2, R9 | `plugins/tempergraph/docs/specs/local-observability-store.spec.md` | | LOS-B10's home layout names `config/headers/`, `outbox/<sink>.key` and `outbox/<sink>.otlp/` | ✓ 2026-12-24 | |
| 6.10 | docs | R3 | `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md` | | Remove the open question on the pinned version and state that the engine pins 1.41.0 (F12) | ✓ 2026-12-24 | |
| 6.11 | chore | R15 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` | | One entry of kind `added` with the next free id at the base, `line` within 25 words and 200 characters: a user can send a run or a stored thread as a trace without text to a loopback receiver, not yet text, metrics or other hosts; its note says an `otlp` entry refused before is now used | ✓ 2026-12-24 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `cd site && python -m pytest`
- `python .github/check-versions.py --base origin/main --head HEAD`

The first command runs every engine test, so every test that carries an id of a spec this run edits or globs the spec folder, and every workflow package's own tests; the site's tests are run because the site renders the guide.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_telemetry_trace.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_telemetry_delivery.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_telemetry_live.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_telemetry_live.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_telemetry_verbs.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 7 | `plugins/tempergraph/engine/tests/test_telemetry_verbs.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 8 | `plugins/tempergraph/engine/tests/test_telemetry_extra.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 9 | `plugins/tempergraph/engine/tests/test_telemetry_extra.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 10 | `plugins/tempergraph/engine/tests/test_telemetry_extra.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 11 | `plugins/tempergraph/engine/tests/test_telemetry_extra.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: the section says the export is not built, shows a level that carries text, a `local_only` refusal and a private-network receiver, none of which this release has; it needs the loopback receiver (`grpc://localhost:4317` for gRPC), the header file in `config/headers/`, `stats export`, `stats --drops`, `not_in_release`, the managed install's command and that an `otlp` entry refused before is now used.
- `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md`: gains under Open questions a `Not built yet:` line: no executor of this release records its model requests, so a run's trace holds no `request` span (TEL-B17).
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: LOS-B10's home layout lacks `config/headers/`, `outbox/<sink>.key` and `outbox/<sink>.otlp/`.
- `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md`: its open question on the version the engine pins is answered by this build (1.41.0).
