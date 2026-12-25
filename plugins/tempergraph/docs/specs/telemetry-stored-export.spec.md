# Stored export and export reports

## Purpose

A person can send a stored thread, or the threads that finished since a date, to an `otlp` sink, and read what each segment's export sent, dropped and kept for later. Live delivery is in [TEL](telemetry-export.spec.md). Behaviours moved here from TEL keep their ids.

## Depends on

- `telemetry-export.spec.md`: the sink, its refusals (TEL-B6, TEL-B54, TEL-B62), delivery and the outbox (TEL-B36)
- `telemetry-trace-mapping.spec.md`: the names of a trace (TTM-B1) and the values a record lacks (TTM-B10)
- `telemetry-content-levels.spec.md`: the default carries no text (TEL-B3)
- `local-observability-store.spec.md`: the records a stored thread is read from (LOS-B16)
- `central-run-stats.spec.md`: the `stats` verb (CST-B14)
- `run-events.spec.md`: the envelope of a run-log record (EVT-B8)

## Does not own

- Sending, time bounds, drops, the outbox and the reason words: `telemetry-export.spec.md`
- The names and the shape of a trace: `telemetry-trace-mapping.spec.md`

## Behaviours

### TSX-B3 A refusal is recorded once

WHEN an `otlp` sink is refused or disabled for a segment THE engine SHALL record the reason word once, in that segment's `export` record for the sink.

- GIVEN a sink refused with `not_in_release` WHEN the segment ends THEN its one `export` record for the sink holds that word
- GIVEN a `sinks.json` that is refused as a whole WHEN a segment runs THEN one warning and one `export` record for the sink named `sinks.json` hold `bad_setting`, and neither holds a path

### TEL-B45 Counts are recorded

WHEN a segment of a run with an `otlp` sink ends THE exporter SHALL record for each such sink, in one `export` record of the run log ([EVT-B8](run-events.spec.md)), the number of spans it sent, the number it dropped for each reason word and the number it wrote to the outbox.

- GIVEN a run of 3 000 spans against a receiver that answers no request WHEN it ends THEN the record holds the spans dropped for `full` and the spans written to the outbox
- GIVEN a thread that paused once and was resumed WHEN both segments have ended THEN its run log holds one `export` record of each segment for the sink

### TEL-B46 A verb shows what was dropped

WHEN `stats --drops [--since <date>] [--json]` runs THE engine SHALL print, from the recorded counts, for each `otlp` sink and each run of this machine since the date the spans sent, dropped with each reason word and written to the outbox, and send and change nothing ([CST-B14](central-run-stats.spec.md)).

- GIVEN a run that dropped 952 spans for a full queue WHEN `stats --drops` runs THEN it shows 952 with the reason `full` for that run and sink
- GIVEN runs with a sink in two repositories of one machine WHEN `stats --drops` runs in one of them THEN it shows the runs of both
- GIVEN a thread whose process was killed before it exported and an outbox that holds spans of a sink that is no longer configured WHEN `stats --drops` runs THEN it names the thread in `unexported`, and the sink in `waiting` with `configured` false
- GIVEN waiting spans of a state root whose folder is gone WHEN `stats forget` runs THEN it removes them and prints their number by sink, and with `--check` prints the number and removes nothing
- GIVEN no `otlp` sink WHEN `stats --drops` runs THEN it says that no sink exports and exits 0

### TEL-B47 A stored thread is exported on request

WHEN `stats export <thread> [--sink <name>]` runs THE engine SHALL send the stored thread to the named `otlp` sink, or the only one, as [TTM-B1](telemetry-trace-mapping.spec.md), [TEL-B3](telemetry-content-levels.spec.md) and the sink's refusals ([TEL-B6, TEL-B54, TEL-B62](telemetry-export.spec.md)) say, from the records the store still holds ([LOS-B16](local-observability-store.spec.md)), also when the thread's workflow is no longer registered, writing nothing to the state root and calling no model.

- GIVEN a thread that finished a week ago and a receiver started today WHEN `stats export` runs for it THEN the receiver shows the thread as one trace
- GIVEN a paused thread WHEN `stats export` runs for it THEN the receiver shows its segments so far as one trace
- GIVEN a thread of the state root WHEN `stats export` runs for it THEN the state root is byte for byte as it was

### TEL-B48 The threads of a window are exported on request

WHEN `stats export --since <date> [--sink <name>]` runs THE engine SHALL do for each thread of the state root whose latest segment ended on or after the date (UTC), other than by a pause, what TEL-B47 does for one thread, and print the number of threads and spans sent.

- GIVEN 3 threads that finished after the date and 2 before it WHEN the verb runs THEN 3 threads are sent
- GIVEN a thread that stopped and a thread that paused, both after the date WHEN the verb runs THEN the stopped one is sent and the paused one is not

### TSX-B1 A stored export gives the live trace

WHEN a stored thread is exported THE exporter SHALL send the spans and values that a live export of the thread sends when no span is dropped, apart from values the store has pruned.

- GIVEN a thread that was exported live with no drop WHEN `stats export` sends it to the same receiver THEN each span has the same ids, name, parent, times and attributes
- GIVEN a thread whose session logs were pruned WHEN it is exported THEN the values that only those logs held are listed in `missing` and the rest is as the live export sent it

### TSX-B2 No sink to send to

WHEN `stats export` has no `otlp` sink that it can send to, or two or more are configured and no `--sink` names one, THE engine SHALL exit 2, naming the cause, and send nothing.

- GIVEN no `otlp` sink WHEN `stats export a/t` runs THEN it exits 2 and says that no `otlp` sink is configured
- GIVEN two `otlp` sinks and no `--sink` WHEN `stats export` runs THEN it exits 2 and names the sinks
- GIVEN a sink at `content` `messages`, or an install without `tempergraph[otel]` WHEN `stats export` runs THEN it exits 2 with `not_in_release`, or with `no_extra` and the install command

### TSX-B4 The result of a stored export is printed

WHEN `stats export` ends THE engine SHALL print the number of spans it sent, the number it wrote to the outbox, the number it could neither encode nor keep (`spans_failed`), the number the receiver rejected and the names that its spans list as `missing` ([TTM-B10](telemetry-trace-mapping.spec.md)).

- GIVEN a stored session with no prompt digest WHEN its thread is exported THEN the output names that attribute among the missing
- GIVEN a receiver that refuses connections WHEN `stats export` runs THEN the output shows 0 spans sent and the number written to the outbox

### TSX-B5 A failing receiver does not fail the verb

WHEN a receiver refuses, rejects or does not answer the requests of `stats export` THE engine SHALL exit 0, with the spans it neither sent nor dropped waiting in the sink's outbox ([TEL-B36](telemetry-export.spec.md)).

- GIVEN a receiver that answers no request WHEN `stats export` runs THEN it exits 0 and a later `stats flush` sends the spans once the receiver is back

## Acceptance criteria

- TSX-AC1 (TEL-B45, TSX-B3): A fixture run with an accepted sink and a refused one leaves one `export` record for each segment and sink, the first with its counts and the second with its reason word
- TSX-AC2 (TSX-B1): An in-memory exporter test sends one fixture thread live and then from the store and finds the same spans, and with its session logs pruned finds the pruned values listed in `missing`
- TSX-AC3 (TSX-B2): `stats export` with no `otlp` sink, with two and no `--sink`, with a refused sink and without the extra exits 2 naming the cause and sends nothing
- TSX-AC4 (TSX-B4, TSX-B5): `stats export` against a receiver that refuses connections prints 0 spans sent, the number written to the outbox and the missing names, exits 0 and changes nothing in the state root
- TSX-AC5 (TEL-B46): With no `otlp` sink, `stats --drops` says that no sink exports, exits 0 and changes no file
- TSX-AC6 (TEL-B47, TEL-B48): `stats export --since` leaves a paused thread out and `stats export` naming that thread sends it, both leaving the state root as it was
