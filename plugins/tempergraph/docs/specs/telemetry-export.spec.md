# Telemetry export

## Purpose

The `otlp` sink ([CST](central-run-stats.spec.md), [ADR `cross-machine-stats-through-opt-in-sinks`](../adr/cross-machine-stats-through-opt-in-sinks.adr.md)) exports runs as OpenTelemetry traces and metrics to any OTLP receiver, live as a run happens and from the store after the fact, so an operator can read runs in a trace browser such as Phoenix and a team can read them in a tracing backend it already runs. What a trace holds and the names it uses are in [TTM](telemetry-trace-mapping.spec.md); what text a sink may carry, and to whom, is in [TCL](telemetry-content-levels.spec.md); both use the GenAI semantic conventions where they fit and `tempergraph.*` names where they do not, under one pinned version ([research `opentelemetry-genai-conventions`](../research/opentelemetry-genai-conventions.rsrch.md), [ADR `trace-export-may-carry-text-to-the-operators-own-network`](../adr/trace-export-may-carry-text-to-the-operators-own-network.adr.md)). With no `otlp` sink nothing is exported, and an export never changes a run. What a backend itself sends to its vendor is that backend's setting, which the operator checks before use. Until the exporter is built an `otlp` sink is refused at configuration and nothing is sent to any receiver.

## Depends on

- `central-run-stats.spec.md`: central run stats, the sink settings (CST-B10), the outbox and the `stats` verb (CST-B14)
- `run-events.spec.md`: run events for observers
- `telemetry-trace-mapping.spec.md`: the names of a trace (TTM-B1)
- `telemetry-content-levels.spec.md`: the levels of text a sink may carry (TEL-B3)
- `local-observability-store.spec.md`: the records a stored thread is read from (LOS-B16)

## Does not own

- What a trace holds, its names and its limits: `telemetry-trace-mapping.spec.md`
- What text a level carries, scrubbing and the size of a text field: `telemetry-content-levels.spec.md`

## Behaviours

### TEL-B1 A thread keeps one trace

WHEN the segments of a thread are exported, by one process or several, or a thread is exported more than once, THE exporter SHALL give its trace and each of its spans the same ids each time, a segment being a start or a resume ([EVT](run-events.spec.md)).

- GIVEN a thread that paused once and was resumed in another process WHEN both segments are exported THEN both are spans of one trace
- GIVEN a thread exported twice WHEN the two requests are compared THEN each span has the same trace id and span id in both

### TEL-B12 One thread hash in the trace

WHEN the segments of one thread are exported THE exporter SHALL identify the thread in its trace by one hash that is the same for every segment and every process and is not the thread's name ([CST-B11](central-run-stats.spec.md)).

- GIVEN a thread that paused once and was resumed WHEN both segments are exported THEN its `thread` span holds one hash, the same for both, and the hash is not the thread id

### TEL-B13 A resumed segment continues the trace

WHEN a resumed segment is exported THE exporter SHALL send its `segment` span into the trace the thread already has, starting after the end of the previous segment.

- GIVEN a thread paused for 10 minutes and then resumed WHEN both segments are exported THEN the second `segment` span is in the first one's trace and starts 10 minutes after the first ends

### TEL-B4 Export never changes a run

WHEN the receiver refuses connections, does not answer within 10 seconds or rejects a request, or the exporter itself fails, THE exporter SHALL leave the run's exit code, every verdict and every result unchanged.

- GIVEN an endpoint that refuses connections WHEN a run ends THEN the run's exit code is unchanged
- GIVEN an exporter that raises WHEN a gate derives a verdict THEN the verdict is the one it derives with no sink

### TEL-B5 Semconv pin

WHEN a sink's `semconv` names a version other than the one the engine release pins THE exporter SHALL refuse to start for that run, with the refusal recorded, so the run proceeds unexported.

- GIVEN an engine release pinned to semconv version V WHEN a sink sets a different version THEN the exporter refuses to start, records it and the run proceeds unexported
- GIVEN the same release WHEN a sink sets V, or sets no `semconv`, THEN the exporter starts

### TEL-B6 Local only

WHEN a run is preflighted with an `endpoint` that is not a local receiver (TEL-B41) and `local_only` is `true` or `content` is above `none` THE engine SHALL refuse the sink before anything is sent, with a warning that names the endpoint's host and the reason `not_local`, or `unresolved` when the host does not resolve, so the run starts and exports nothing to it.

- GIVEN `local_only` at its default and an endpoint `https://otel.example.com` WHEN a run is preflighted THEN the sink is refused with reason `not_local`, the run starts and nothing is sent
- GIVEN `local_only` `false`, `content` at its default and that endpoint WHEN a run is preflighted THEN the sink is accepted
- GIVEN `local_only` `false`, `content` `messages` and that endpoint WHEN a run is preflighted THEN the sink is refused with reason `not_local`

### TEL-B41 A local receiver

WHEN the engine decides whether an endpoint is a local receiver THE engine SHALL accept it only when every address its host resolves to is loopback (`127.0.0.0/8`, `::1`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`) or carrier-grade (`100.64.0.0/10`, the range private overlay networks use), or when its host is listed in the sink's `private_hosts`.

- GIVEN endpoints on `localhost`, `10.1.2.3`, `192.168.1.5` and `100.101.102.103` WHEN each is decided THEN each is a local receiver
- GIVEN a host that resolves to one private and one public address WHEN it is decided THEN it is not a local receiver
- GIVEN a host listed in `private_hosts` that resolves to a public address WHEN it is decided THEN it is a local receiver

### TEL-B42 The address is checked at every send

WHEN a request is sent to a sink that requires a local receiver (TEL-B6) and its host, not listed in `private_hosts`, resolves at that moment to an address that is not local THE exporter SHALL send nothing to that address, drop the request's spans and record the reason `moved`.

- GIVEN a host that resolved to `10.0.0.5` at preflight and resolves to `203.0.113.7` when the next request is sent WHEN the exporter sends THEN no byte goes to `203.0.113.7` and the recorded drops show the reason `moved`

### TEL-B43 No redirect is followed

WHEN a receiver answers a request with a redirect THE exporter SHALL follow it to no address, drop the request's spans and record the reason `redirect`.

- GIVEN a loopback receiver that answers with a redirect to a public address WHEN the exporter sends THEN nothing is sent to the public address and the recorded drops show the reason `redirect`

### TEL-B52 No proxy for a local-only sink

WHEN a request is sent to a sink that requires a local receiver (TEL-B6) THE exporter SHALL connect to the resolved address directly and use no proxy that the environment or the exporter's own settings name (`HTTPS_PROXY`, `HTTP_PROXY`, `ALL_PROXY`, `OTEL_EXPORTER_OTLP_*PROXY*`), so that no proxy forwards the request to another address.

- GIVEN `HTTPS_PROXY` naming a proxy and a sink at `content` `messages` with a loopback endpoint WHEN the exporter sends THEN the connection goes to the loopback address and none goes to the proxy

### TEL-B53 Only the operator's files set a level

WHEN the engine reads `content`, `local_only` or `private_hosts` of a sink THE engine SHALL take them only from `config/sinks.json` of the home folder or the state root (CST-B10), and from no workflow package, no request or `--set` value, no environment variable and no output of a session.

- GIVEN a workflow package that declares a sink or a `content` value, and a run started with `--set content=tools` WHEN the run is preflighted THEN the sink's level, local-only setting and private hosts are those of the two files, or the defaults when they name none

### TEL-B7 Off without an `otlp` sink

WHEN no sink of kind `otlp` is configured THE exporter SHALL send no span and no metric to any receiver.

- GIVEN a run with no sink, or with only a `directory` sink WHEN it ends THEN no OTLP request leaves the machine

### TEL-B8 Endpoint

WHEN a run is exported THE exporter SHALL send it to the sink's `endpoint`, over gRPC or HTTP/protobuf.

- GIVEN a receiver that speaks OTLP over gRPC WHEN its address is the sink's `endpoint` THEN the run's data arrives there over gRPC
- GIVEN a local Phoenix and a sink with no `headers_profile` WHEN the sink's `endpoint` is `http://localhost:6006/v1/traces` THEN the run's traces arrive there over HTTP
- GIVEN a self-hosted Langfuse and a `headers_profile` holding its project key pair WHEN the sink's `endpoint` is `http://localhost:3000/api/public/otel` THEN the run's traces arrive there over HTTP, never gRPC
- GIVEN another OTLP collector, such as Jaeger or the Grafana stack WHEN the sink's `endpoint` is its OTLP/HTTP address THEN the run's traces arrive there

### TEL-B9 Header profile sent

WHEN a sink names a `headers_profile` THE exporter SHALL send the header lines of that operator file with every export request.

- GIVEN a `headers_profile` whose file holds the line `x-api-key: k-123` WHEN a run is exported THEN every request the receiver gets carries that header line

### TEL-B10 Header values are never logged

WHEN a sink uses a `headers_profile` THE engine SHALL write no header value to any log, record or error text.

- GIVEN a `headers_profile` whose file holds the planted value `k-canary-9` WHEN a run is exported, including to a receiver that rejects the key, THEN no log, record or error text holds `k-canary-9`

### TEL-B11 Signals

WHEN a run is exported THE exporter SHALL send only the signals the sink's `signals` lists, `traces`, `metrics` or both, and both when `signals` is not set.

- GIVEN `signals` set to `traces` WHEN a run is exported THEN the receiver gets spans and no metric
- GIVEN `signals` set to `metrics` WHEN a run is exported THEN the receiver gets metrics and no span
- GIVEN a sink that sets no `signals` WHEN a run is exported THEN the receiver gets spans and metrics

### TEL-B25 Token usage

WHEN a session is exported THE exporter SHALL record its tokens in the histogram `gen_ai.client.token.usage`, with `gen_ai.token.type`, the provider, the model, `tempergraph.executor` and `tempergraph.kind`.

- GIVEN a `claude` step session with input and output tokens WHEN it is exported THEN the histogram holds a measurement per `gen_ai.token.type` with `tempergraph.executor` `claude` and `tempergraph.kind` `step`

### TEL-B26 Operation duration

WHEN a session is exported THE exporter SHALL record its duration in the histogram `gen_ai.client.operation.duration`, with the same attributes as the token histogram.

- GIVEN a `claude` judge session that ran 42 s WHEN it is exported THEN the histogram holds a measurement of 42 s with `tempergraph.kind` `judge`

### TEL-B27 Estimated cost counter

WHEN a session is exported THE exporter SHALL add its estimated cost in USD to the counter `tempergraph.cost.estimated`, with the attributes workflow, executor and kind.

- GIVEN an `antigravity` step session with an estimated cost of 0.31 USD WHEN it is exported THEN `tempergraph.cost.estimated` gains 0.31 with executor `antigravity` and kind `step`

### TEL-B28 Reported cost counter

WHEN a session is exported THE exporter SHALL add its reported cost in USD to the counter `tempergraph.cost.reported` only if its executor reported one, with the attributes workflow, executor and kind.

- GIVEN a `claude` judge session that reported 0.22 USD and an `antigravity` step session that reported none WHEN they are exported THEN `tempergraph.cost.reported` gains 0.22 for executor `claude` and nothing for `antigravity`

### TEL-B29 Gate verdict counter

WHEN a gate derives a verdict THE exporter SHALL add 1 to the counter `tempergraph.gate.verdicts`, with the attributes workflow, unit and verdict.

- GIVEN two gates of one unit that derived `RETRY` and then `PROCEED` WHEN they are exported THEN `tempergraph.gate.verdicts` holds 1 for `RETRY` and 1 for `PROCEED` under that unit

### TEL-B30 Run counter

WHEN a run exits THE exporter SHALL add 1 to the counter `tempergraph.runs`, with the attributes workflow and exit reason.

- GIVEN a run that exits with reason `stopped_by_request` WHEN it is exported THEN `tempergraph.runs` gains 1 with that exit reason

### TEL-B31 Live run counter

WHEN a run starts, changes state or exits THE exporter SHALL keep the up-down counter `tempergraph.runs.live` equal to the live runs, with the attributes workflow and state.

- GIVEN two live runs of one workflow, one running and one paused WHEN the counter is read THEN it holds 1 for state `running` and 1 for state `paused`

### TEL-B32 Resource identity

WHEN a run is exported THE exporter SHALL attach the resource attributes `service.name` set to `tempergraph`, `service.version`, `tempergraph.machine_id` and `tempergraph.semconv` to every export.

- GIVEN a sink that sets no `semconv` and an engine release pinned to version V WHEN a run is exported THEN `tempergraph.semconv` is V
- GIVEN any exported run WHEN its resource is read THEN `service.name` is `tempergraph` and `service.version` and `tempergraph.machine_id` are set

### TEL-B33 User and repository on the resource

WHEN a run is exported THE exporter SHALL set the resource attributes `tempergraph.user` and `tempergraph.repo_id` as the sink's `user` and `repo` settings say ([CST](central-run-stats.spec.md)).

- GIVEN a sink that leaves `user` and `repo` at their defaults WHEN a run is exported THEN `tempergraph.user` and `tempergraph.repo_id` hold hashes, not names
- GIVEN a sink whose `user` is `none` WHEN a run is exported THEN the resource has no `tempergraph.user`

### TEL-B34 A full queue drops spans

WHEN more than 2 048 spans are waiting to be exported THE exporter SHALL drop the spans that do not fit, counting the drop with the reason `full`.

- GIVEN a receiver that answers no request WHEN a run makes 3 000 spans THEN the spans beyond the 2 048 waiting are dropped and the recorded drops show `full` with their number

### TEL-B35 Export timeout

WHEN a receiver has not answered an export request after 10 seconds THE exporter SHALL stop waiting for that request.

- GIVEN a receiver that accepts the connection and never answers WHEN a run ends THEN the exporter stops waiting for it after 10 seconds

### TEL-B44 A bound on the wall time the export adds

WHEN a run executes and ends THE exporter SHALL add to the run's wall time no more than the sink's `max_wait_s` in all, default 15 seconds.

- GIVEN a receiver that accepts connections and never answers and a run of three units WHEN the run ends THEN its wall time is at most 15 seconds longer than the same run with no sink
- GIVEN the same receiver and a sink whose `max_wait_s` is 5 WHEN the run ends THEN its wall time is at most 5 seconds longer

### TEL-B36 Unsent spans go to the outbox

WHEN a segment's spans could not be exported before the process exits THE exporter SHALL write them to the sink's outbox as OTLP JSON ([CST](central-run-stats.spec.md)).

- GIVEN an endpoint that refuses connections WHEN a run ends THEN the segment's spans are in the sink's outbox as OTLP JSON

### TEL-B37 A flush sends the outbox

WHEN the sink is flushed THE exporter SHALL send the OTLP JSON spans waiting in its outbox to the receiver.

- GIVEN spans in the sink's outbox and a receiver that is reachable again WHEN `stats flush` runs THEN the receiver gets those spans

### TEL-B45 Counts are recorded

WHEN a run ends THE exporter SHALL record for each `otlp` sink the number of spans it sent, the number it dropped for each reason word and the number it wrote to the outbox.

- GIVEN a run of 3 000 spans against a receiver that answers no request WHEN it ends THEN the record holds the spans dropped for `full` and the spans written to the outbox

### TEL-B46 A verb shows what was dropped

WHEN `stats --drops [--since <date>] [--json]` runs THE engine SHALL print, from the recorded counts, for each `otlp` sink and each run since the date the spans sent, dropped with each reason word and written to the outbox, and send and change nothing ([CST-B14](central-run-stats.spec.md)).

- GIVEN a run that dropped 952 spans for a full queue WHEN `stats --drops` runs THEN it shows 952 with the reason `full` for that run and sink
- GIVEN no `otlp` sink WHEN `stats --drops` runs THEN it says that no sink exports and exits 0

### TEL-B38 Missing extra

WHEN an `otlp` sink is configured and `tempergraph[otel]` is not installed THE engine SHALL start the run with a recorded preflight warning that gives the command `pip install 'tempergraph[otel]'` on one line, exporting nothing.

- GIVEN an `otlp` sink and an install without the `tempergraph[otel]` extra WHEN a run is preflighted THEN a warning with that command is recorded, the run starts and nothing is exported

### TEL-B39 Missing header file

WHEN the file a sink's `headers_profile` names is missing THE engine SHALL disable the sink for the run, recording that.

- GIVEN a `headers_profile` that names no existing file WHEN a run starts THEN the sink is disabled for that run and the disabling is recorded

### TEL-B40 Long values are cut

WHEN an attribute value that is not a text field of a content level is longer than 256 characters THE exporter SHALL send no more than 256 characters of it.

- GIVEN an attribute value of 300 characters that is not a text field WHEN it is exported THEN the receiver gets at most 256 characters of it

### TEL-B47 A stored thread is exported on request

WHEN `stats export <thread> [--sink <name>]` runs THE engine SHALL send the stored thread to the named `otlp` sink, or the only one, with the names of [TTM-B1](telemetry-trace-mapping.spec.md), the content rules of [TEL-B3](telemetry-content-levels.spec.md) and the refusal of TEL-B6, from the records the store still holds ([LOS-B16](local-observability-store.spec.md)), and print the number of spans sent, writing nothing to the state root.

- GIVEN a thread that finished a week ago and a receiver started today WHEN `stats export` runs for it THEN the receiver shows the thread as one trace
- GIVEN a thread whose session logs were pruned and a sink at `content` `messages` WHEN `stats export` runs THEN its session spans hold no prompt or reply and list them as missing
- GIVEN two `otlp` sinks and no `--sink` WHEN `stats export` runs THEN it exits 2, names the sinks and sends nothing

### TEL-B48 The threads of a window are exported on request

WHEN `stats export --since <date> [--sink <name>]` runs THE engine SHALL do for each thread that finished on or after the date what TEL-B47 does for one thread, and print the number of threads and spans sent.

- GIVEN 3 threads that finished after the date and 2 before it WHEN the verb runs THEN 3 threads are sent

### TEL-B49 Sink settings and their defaults

WHEN a sink of kind `otlp` is read from `config/sinks.json` THE engine SHALL read, besides the settings of [CST-B10](central-run-stats.spec.md), `endpoint`, `headers_profile`, `signals`, `semconv`, `local_only` (default `true`), `content` (`none`, `messages` or `tools`; default `none`), `private_hosts` (default empty), `conventions` (`genai` or `both`; default `genai`), `max_text_chars` (default 16 000) and `max_wait_s` (default 15).

- GIVEN an `otlp` sink that sets only `endpoint` WHEN it is read THEN `local_only` is `true`, `content` is `none` and `conventions` is `genai`

### TEL-B50 A setting that holds another value

WHEN a sink's `content` or `conventions` holds a value that TEL-B49 does not list THE engine SHALL refuse the sink with the reason `bad_setting`, so the run starts and exports nothing to it.

- GIVEN `content` set to `all` WHEN a run is preflighted THEN the sink is refused with the reason `bad_setting` and the run starts

### TEL-B51 Reason words are a closed set

WHEN the engine records why a sink was refused or why spans were dropped THE engine SHALL use one of `not_local`, `unresolved`, `bad_setting`, `moved`, `redirect` or `full`, and no other word.

- GIVEN a sink refused for a host that does not resolve WHEN the refusal is read THEN its reason is `unresolved`

## Acceptance criteria

- TEL-AC1 (TEL-B1, TEL-B12, TEL-B13, TEL-B32, TEL-B33): An in-memory exporter test gives a fixture thread exported by two processes one trace, one hash and the same span ids when exported again, with the second segment after the first, and reproduces the resource attributes these behaviours name
- TEL-AC3 (TEL-B4): A failure injected into the exporter leaves the run's exit code and every verdict unchanged
- TEL-AC4 (TEL-B25, TEL-B26, TEL-B27, TEL-B28, TEL-B29, TEL-B30, TEL-B31, TEL-B32, TEL-B33): A drift test compares every metric and resource-attribute name in these behaviours with the names a fixture run exports, and fails when either side holds a name the other lacks
- TEL-AC5 (TEL-B25, TEL-B26, TEL-B27, TEL-B28, TEL-B29, TEL-B30, TEL-B31): An in-memory metric reader over a fixture run holds each of the seven metrics with the instrument and attributes its behaviour names
- TEL-AC6 (TEL-B7, TEL-B8, TEL-B11): A stub receiver gets no request from a run with no `otlp` sink, and from a run with one gets what the sink's `endpoint` and `signals` select, over gRPC and over HTTP/protobuf
- TEL-AC7 (TEL-B9, TEL-B10): A stub receiver sees the header lines of the `headers_profile` on every request, and a header value planted there is in no log, record or error text, also when the receiver rejects the request
- TEL-AC8 (TEL-B5, TEL-B6, TEL-B41): A preflight with a `semconv` other than the engine release's pin, or with an `endpoint` that is not a local receiver under `local_only` `true` or `content` above `none`, refuses the sink with its reason word, starts the run and exports nothing, while the pinned `semconv` and a loopback, private, carrier-grade or listed endpoint are accepted; with `content` `messages` and a public endpoint nothing is sent and the refusal names the reason
- TEL-AC17 (TEL-B52, TEL-B53): With `HTTPS_PROXY` set, a stub proxy gets no byte of a request to a loopback receiver of a sink that requires a local receiver, and a package declaration or `--set content=tools` leaves a sink at the level its two files give
- TEL-AC9 (TEL-B38, TEL-B39): A run with an `otlp` sink and no `tempergraph[otel]`, or with a `headers_profile` that names a missing file, starts, exports nothing to that sink and records why, the first warning holding the install command
- TEL-AC10 (TEL-B34, TEL-B35, TEL-B44, TEL-B45): Against a receiver that answers no request, a run that makes more than 2 048 spans drops the surplus with the reason `full` and records the number, the exporter gives up on a request after 10 seconds and the run's wall time grows by at most `max_wait_s`
- TEL-AC11 (TEL-B36, TEL-B37): After a run ends against a receiver that refuses connections, its spans are in the sink's outbox as OTLP JSON, and `stats flush` sends them once the receiver is back
- TEL-AC12 (TEL-B40): An attribute value of 300 characters that is not a text field reaches the receiver as at most 256 characters
- TEL-AC13 (TEL-B42, TEL-B43): A host that resolves to a public address at send time receives no byte, and a redirect to a public address is not followed, each with its reason word in the recorded drops
- TEL-AC14 (TEL-B46): After a fixture run that dropped spans, `stats --drops` shows their number and reason word for that run and sink and changes no file
- TEL-AC15 (TEL-B47, TEL-B48): A fixture state root holding a finished thread and a receiver started afterwards gets the thread as one trace from `stats export`, and the threads of a window from `stats export --since`, with the content rules of the sink's level
- TEL-AC16 (TEL-B49, TEL-B50, TEL-B51): A sink that sets only `endpoint` takes the defaults the behaviour lists, a `content` or `conventions` value outside its set is refused with `bad_setting`, and every recorded reason is one of the six words
