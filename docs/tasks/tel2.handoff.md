# Hand-off: tel2

## Problem

The trace export is designed in the specs and not built: an `otlp` entry in `sinks.json` makes the engine refuse every sink. This slice builds traces without text, sent live and from the store, to a receiver the operator names on the same machine.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B10, CST-B28) and the Purpose of `plugins/tempergraph/docs/specs/telemetry-export.spec.md`
- G2: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B54, TEL-B62, TEL-B51, TEL-B50, TEL-B49, TEL-B5, TEL-B11, TEL-AC8, TEL-AC16); TEL-B6 stays the local-receiver refusal, listed as not built, and TEL-B62 decides first
- G3: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B8, TEL-B58)
- G4: `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B27 to CST-B31)
- G5: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B36, TEL-B60); a size bound is an open question below
- G6: `plugins/tempergraph/docs/specs/telemetry-stored-export.spec.md` (TEL-B45, TSX-B3), which holds the `export` record; `run-events.spec.md` names it as its owner
- G7: `plugins/tempergraph/docs/specs/telemetry-stored-export.spec.md` (TSX-B2, TSX-B4)
- G8: `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B32) and `telemetry-export.spec.md` (TEL-B1, TEL-B12)
- G9: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B61, TEL-B38) and `telemetry-stored-export.spec.md` (TSX-B2)
- G10: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B56, TEL-B57) and `run-events.spec.md` (EVT-B23)
- G11: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B59, TEL-B39, TEL-B50)

## Uncertainties closed

- U1: Owner: b: an `otlp` sink is accepted only for an endpoint on the loopback address, every other one is refused at preflight with `not_in_release` (TEL-B62), and the exporter connects to no other address (TEL-B55). Given by the operating agent while the owner is away; the owner reviews it at the landing.
- U2: Assumed: a sink with no `signals` gets the spans and no metric (TEL-B11, TEL-B49), and one that lists `metrics` is refused `not_in_release` (TEL-B54). If wrong: such a sink is accepted with a warning and sent spans only, and TEL-B54 drops `signals`.
- U3: Assumed: `stats export --since` sends the threads of the state root whose latest segment ended on or after the date (UTC) other than by a pause, so stopped and failed threads count as finished, as LOS-B16 counts them, and paused ones do not; naming a paused thread sends it (TEL-B47, TEL-B48). If wrong: TEL-B48 takes paused threads too.
- U4: Assumed: spans a receiver does not take wait in the sink's outbox as a live run's do, the outbox being in the home folder and not in the thread, and the verb exits 0 as `stats flush` does, printing what it sent and queued (TEL-B36, TSX-B4, TSX-B5). If wrong: the verb exits non-zero or queues nothing.
- U5: Answered: effort sent is on a judge's `agent_run` only (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 532-547) and on `attempt_start` as `ladder.effort` (lines 796-807). Dated model ids are the keys of `usage.by_model` on an `agent_run`; tool starts and ends are in the activity journal (`run/log.py` lines 431-479); a pause is its own record (`nodes.py` lines 2783-2800). A `gate` holds no attempt or judgement sequence (lines 2753-2757) and `human` no gate reference or wait (lines 2821-2824), so the link and the wait come from record order and times. No executor records per-request data, so finish reasons are `missing`. A live observer sees only what its own run-log instance writes (`run/log.py` lines 174-200): `run/runner.py` writes `task`, `human` and `answers` records without observers (lines 988-989, 1248-1250, 1630-1632, 1662-1663), and earlier segments are not replayed, so a live export reads the store to match a stored one (TSX-B1). TTM-B10 names what a record lacks.

## Changed documents

- `plugins/tempergraph/docs/specs/telemetry-stored-export.spec.md`: new; TEL-B45 to TEL-B48 moved here from TEL, since TEL would pass the size limit
- `plugins/tempergraph/docs/specs/telemetry-export.spec.md`: amended
- `plugins/tempergraph/docs/specs/telemetry-content-levels.spec.md`: TEL-B3, TCL-AC1, what is not built
- `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md`: the owner of stored export
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md`: CST-B10 amended, CST-B27 to CST-B32 new
- `plugins/tempergraph/docs/specs/run-events.spec.md`: EVT-B23 no longer gives TEL and CST as examples of observers
- `plugins/tempergraph/docs/specs/security.spec.md`: what of SEC-B14 is not built
- `plugins/tempergraph/docs/specs/README.md`: the new spec's line
- `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md`: conclusion 6 names TEL-B6 as the refusal of a receiver that is not local

## Decisions

- U1: answered b
- The endpoint's scheme names the transport: `grpc` and `grpcs` for gRPC, `http` and `https` for HTTP/protobuf (TEL-B8)
- An `otlp` sink has its own key on each machine (CST-B32), so hashes and ids are stable on one machine and differ between machines
- The loopback limit of U1 is a rule of its own (TEL-B62, TEL-B55) and leaves the local-receiver rule (TEL-B6, TEL-B41 to TEL-B43, TEL-B52) as designed and not built; where both would refuse, the word is `not_in_release`
- A sink alone switches the export on (TEL-B56), with no name in `observe.observers`, which goes on naming what is loaded from the entry-point group. Whether the exporter is built on that observer interface, as a consequence line of ADR `in-process-observers-and-wider-hook-events` foresees, is left to the plan; the record's decision stands either way, so no record is written
- The header file of a profile is in `config/headers/` of the home folder only (TEL-B59), so no repository decides what secrets are sent
- The `export` record is defined in TSX: `run-events.spec.md` has no room left under its size limit

## Architectural behaviours

- EWB-B1: met. The export reads only run records and the operator's `sinks.json` and header files; a package declares nothing for it (TEL-B53)
- EWB-B2: met. No rule written here names a package, a unit or a criterion of one
- EWB-B6: met. One sink exports every workflow with no work by its author

## Inferred behaviours

- CST-B27: read in `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (lines 73-116) and tested by `plugins/tempergraph/engine/tests/test_sinks.py` (lines 184-190)
- CST-B28: today any bad entry refuses all sinks (`observe/sinks.py` lines 109-116); the rule follows from the task's criterion 5, which asks that the sink alone export nothing
- CST-B29: today a flush, a sync and a queued row treat every sink as a folder (`observe/sinks.py` lines 271-287, 371-450)
- CST-B30: tested for an unknown name (`tests/test_sinks.py` line 195); an `otlp` sink is the same case
- CST-B31: the warning of CST-B12
- CST-B32, TEL-B1 and TEL-B12 (`on one machine`): CST-B11 keeps a sink's key under its `path` (`observe/sinks.py` lines 126-147), which an `otlp` sink lacks
- TEL-B46 (`of this machine`): `stats` reads this machine's data (CST-B14)
- TEL-B55: the sending side of U1; without it a proxy, a redirect or a name that resolves anew could take a trace off the machine
- TEL-B58: research note F10 and F18, and the Langfuse example of TEL-B8
- TEL-B59: the folder is like that of credential profiles (SEC-B12); the line form is an HTTP header line
- TEL-B60: CST-B12 removes a queued item only after the write returns
- TSX-B5: the choice of U4, after `stats flush`, which exits 0 with entries still waiting (`cli/observe_cli.py` lines 405-410)

## Open questions

- Should a thread carried to another machine keep one trace? a) no, it shows there as a second trace (CST-B32); b) yes, the key travels with the thread. Until answered: a
- Should the managed installer take the `otel` extra, so that an update keeps it? a) no, the `no_extra` warning gives the command for the engine's Python (TEL-B38); b) yes, an install option. Until answered: a
- Should the outbox of an `otlp` sink have a size bound? a) no, as for rows (CST-B12); b) yes, dropping the oldest spans with `full`. Until answered: a

## Left to the plan

- What `stats export` of a running thread sends, and how a live export beside it ends the thread's span (U6)
- How `stats export` stays within the 2 048 waiting spans of TEL-B34 so that it drops none (TSX-B1), and how long it tries a receiver that does not answer
- The pinned semconv version and the bounds of the three optional packages in `pyproject.toml` (U7; research note F21)
- Whether the detached flusher sends `otlp` outboxes as `stats flush` does, and what of spans held by a killed process (U8)
- A flush must tell the spans of an `otlp` outbox from row references: it drops a line whose local row is missing (`observe/sinks.py` lines 391-397), which also disagrees with CST-B12 for rows (a candidate issue)
- A line appended to an outbox while a flush rewrites it is lost: `append_jsonl` takes no lock (`docs.py` lines 44-53; `observe/sinks.py` lines 415-421)
- A batch a receiver rejects for good stays queued and is sent at every flush
- Two processes making one sink's `.key` at once; the outbox and key of a removed or renamed sink
- The waiting spans of a refused or disabled sink, and what `stats flush` says of them
- An `otlp` entry that was refused before is used after the upgrade; the guide and the change note say so
- `resume` computes preflight warnings and does not attach them (`run/runner.py` lines 1213-1215 against 1443-1449), so TEL-B38 needs work there
- The `segment` row's dropped count for a segment with no `export` record (TTM-B2), and `tool` spans where the activity journal was pruned
- Whether `max_wait_s` bounds each of two `otlp` sinks or their sum (TEL-B44)
- If the exporter is built on the observer interface, its queue of 1 000 items lies before the 2 048 waiting spans of TEL-B34, and what that first queue drops must still reach the counts of TEL-B45 (TEL-B57)
- How addresses are compared at preflight and at send (every address of a name, an IPv4-mapped IPv6 address read as its IPv4 address), and which port an `endpoint` that names none connects to (TEL-B62, TEL-B55)
- A flush keeps all that is not accepted or dropped (TEL-B60), so it hands spans to the sender without filling the queue of TEL-B34
- `stats export --sink` naming a directory sink; a window with no thread; a thread of a window that cannot be read
- gRPC carries header names in lower case
- A managed install: `pip` adds the extra to the engine's environment, and an update builds a new one without it (`install/update.py` lines 395-408, `install/environment.py` lines 126-150)
- CI installs `'.[dev]'` only (`.github/workflows/ci.yml` lines 36 and 71), and `tests/test_sinks.py` lines 184-195 assert that an `otlp` entry makes `stats` exit 2
- The guide: a receiver on the same machine only, `grpc://localhost:4317` for gRPC, the install command of a managed install, the word `not_in_release` and the header file
- The report names what is not built: metrics (TEL-B25 to TEL-B31), the text levels (TCL-B2 to TCL-B4, TCL-B6 to TCL-B8), the local-receiver rule and its sends (TEL-B6, TEL-B41 to TEL-B43, TEL-B52), with TEL-B62 and TEL-B55 as the loopback limit that stands until then
- One change note of kind `added` (`data/changelog/0.13.0.json`), and additions to `cli/observe_cli.py` in one place, as the task states

## Reach

- `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` (lines 327-332): queues rows for every sink and starts the flusher
- `plugins/tempergraph/engine/src/tempergraph/observe/supervision_cost.py` (lines 744-762): queues supervision rows for the sinks that take them
- `plugins/tempergraph/engine/src/tempergraph/observe/forget.py` (lines 30-45): reads `row_id` from every outbox line
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 532-547, 796-807, 2575-2594, 2753-2757, 2783-2824): writes the records a trace is built from
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 476-494, 634-635, 988-989, 1248-1250, 1630-1663): starts and closes the observers and writes records of its own
- `plugins/tempergraph/engine/src/tempergraph/docs.py` (lines 44-53): appends to the outboxes
- `plugins/tempergraph/engine/src/tempergraph/install/bootstrap.py` (line 24): the extras a managed install takes
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 39, 61): lists `stats` among the verbs

## Reading list

- `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (all): the sink, its refusals and delivery
- `plugins/tempergraph/docs/specs/telemetry-stored-export.spec.md` (all): stored export, the `export` record, `stats --drops`
- `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md` (TTM-B1 to TTM-B11, TEL-B14 to TEL-B24): the names and shape of a trace
- `plugins/tempergraph/docs/specs/telemetry-content-levels.spec.md` (TEL-B3, TCL-B5): no text, and credential values
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B10, CST-B12, CST-B27 to CST-B32): sinks, outbox and key
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B8, EVT-B12 to EVT-B17, EVT-B23): the records and the observers
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B10, LOS-B16, LOS-B20): what a stored thread still holds
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B8): read-only verbs
- `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md` (F10, F18, F21): receiver paths and packages
- `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (lines 56-147, 271-305, 371-465, 543-573): sinks, key, outbox, flush, heartbeat
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 63-81, 387-426): the `stats` parser and command
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 373-395, 446-495, 634-635, 1007, 1213-1215): observers and preflight warnings
- `plugins/tempergraph/engine/src/tempergraph/run/events.py` (lines 188-292): the observer protocol and hub
- `plugins/tempergraph/engine/src/tempergraph/run/log.py` (lines 174-200, 431-448): records, heartbeat and activity journal
- `plugins/tempergraph/docs/guides/running-workflows.guide.md` (lines 159-177): the section criterion 9 rewrites
- `plugins/tempergraph/engine/pyproject.toml` (lines 38-60): dependencies and extras
- `.github/workflows/ci.yml` (lines 36, 71): the install CI runs
- `plugins/tempergraph/engine/tests/test_sinks.py` (lines 184-195): assertions that change
