# Telemetry export

## Purpose

The `otlp` sink ([CST](central-run-stats.spec.md), [ADR `cross-machine-stats-through-opt-in-sinks`](../adr/cross-machine-stats-through-opt-in-sinks.adr.md)) exports runs as OpenTelemetry traces and metrics to any OTLP receiver, live as a run happens and from the store after the fact, so an operator can read runs in a trace browser such as Phoenix and a team can read them in a tracing backend it already runs. What a trace holds and the names it uses are in [TTM](telemetry-trace-mapping.spec.md); what text a sink may carry, and to whom, is in [TCL](telemetry-content-levels.spec.md); both use the GenAI semantic conventions where they fit and `tempergraph.*` names where they do not, under one pinned version ([research `opentelemetry-genai-conventions`](../research/opentelemetry-genai-conventions.rsrch.md), [ADR `trace-export-may-carry-text-to-the-operators-own-network`](../adr/trace-export-may-carry-text-to-the-operators-own-network.adr.md)). With no `otlp` sink nothing is exported, and an export never changes a run. What a backend itself sends to its vendor is that backend's setting, which the operator checks before use. Sending a stored thread, the record of each export and `stats --drops` are in [TSX](telemetry-stored-export.spec.md).

## Depends on

- `central-run-stats.spec.md`: central run stats, the sink settings (CST-B10), the outbox and the sink's key (CST-B32)
- `run-events.spec.md`: run events for observers
- `telemetry-stored-export.spec.md`: `stats --drops` and stored export (TEL-B46 to TEL-B48)

## Does not own

- What a trace holds, its names and its limits: `telemetry-trace-mapping.spec.md`
- What text a level carries, scrubbing and the size of a text field: `telemetry-content-levels.spec.md`
- Sending a stored thread, what an export records and `stats --drops`: `telemetry-stored-export.spec.md`

## Behaviours

### TEL-B1 A thread keeps one trace

WHEN the segments of a thread are exported on one machine, by one process or several, or a thread is exported there more than once, THE exporter SHALL give its trace and each of its spans the same ids each time, a segment being a start or a resume ([EVT](run-events.spec.md)).

- GIVEN a thread that paused once and was resumed in another process WHEN both segments are exported THEN both are spans of one trace
- GIVEN a thread exported twice WHEN the two requests are compared THEN each span has the same trace id and span id in both

### TEL-B12 One thread hash in the trace

WHEN the segments of one thread are exported THE exporter SHALL identify the thread in its trace by one hash that is the same for every segment and every process of one machine and is not the thread's name ([CST-B11, CST-B32](central-run-stats.spec.md)).

- GIVEN a thread that paused once and was resumed WHEN both segments are exported THEN its `thread` span holds one hash, the same for both, and the hash is not the thread id

### TEL-B13 A resumed segment continues the trace

WHEN a resumed segment is exported THE exporter SHALL send its `segment` span into the trace the thread already has, starting after the end of the previous segment.

- GIVEN a thread paused for 10 minutes and then resumed WHEN both segments are exported THEN the second `segment` span is in the first one's trace and starts 10 minutes after the first ends

### TEL-B4 Export never changes a run

WHEN the receiver refuses connections, does not answer within 10 seconds or rejects a request, or the exporter itself fails, THE exporter SHALL leave the run's exit code, every verdict and every result unchanged.

- GIVEN an endpoint that refuses connections WHEN a run ends THEN the run's exit code is unchanged
- GIVEN an exporter that raises WHEN a gate derives a verdict THEN the verdict is the one it derives with no sink

### TEL-B5 Semconv pin

WHEN a sink's `semconv` names a version other than the one the engine release pins THE exporter SHALL refuse to start for that run with the reason `bad_setting`, with the refusal recorded, so the run proceeds unexported.

- GIVEN an engine release pinned to semconv version V WHEN a sink sets a different version THEN the exporter refuses to start, records it and the run proceeds unexported
- GIVEN the same release WHEN a sink sets V, or sets no `semconv`, THEN the exporter starts

### TEL-B6 Local only

WHEN a run is preflighted with a sink whose `local_only` is `true` or whose `content` is above `none`, and whose `endpoint` is not a local receiver (TEL-B41), THE engine SHALL refuse the sink, with a warning that names the host and the reason `not_local`, or `unresolved` when the host does not resolve, so the run starts and sends nothing to it.

- GIVEN a sink that sets only an `endpoint` on a public host WHEN a run is preflighted THEN it is refused with `not_local` and the run starts
- GIVEN `content` `messages`, `local_only` `false` and a public endpoint WHEN a run is preflighted THEN the sink is refused with `not_local`
- GIVEN `local_only` `false`, `content` `none` and a public endpoint WHEN a run is preflighted THEN the sink is accepted once the local-receiver rule is built; until then [TEL-B62](telemetry-export.spec.md) refuses any endpoint beyond loopback with `not_in_release`

### TEL-B41 A local receiver

WHEN the engine decides whether an endpoint is a local receiver THE engine SHALL accept it only when every address its host resolves to is loopback (`127.0.0.0/8`, `::1`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`) or carrier-grade (`100.64.0.0/10`, the range private overlay networks use), or when its host is listed in the sink's `private_hosts`.

- GIVEN endpoints on `localhost`, `10.1.2.3`, `192.168.1.5` and `100.101.102.103` WHEN each is decided THEN each is a local receiver
- GIVEN a host that resolves to one private and one public address WHEN it is decided THEN it is not a local receiver
- GIVEN a host listed in `private_hosts` that resolves to a public address WHEN it is decided THEN it is a local receiver

### TEL-B42 The address is checked at every send

WHEN a request is sent to a sink whose `local_only` is `true` or whose `content` is above `none`, and its host, not listed in `private_hosts`, resolves at that moment to an address that is not local, THE exporter SHALL send nothing to that address, drop the request's spans and record the reason `moved`.

- GIVEN a host that resolved to `10.0.0.5` at preflight and resolves to `203.0.113.7` when the next request is sent WHEN the exporter sends THEN no byte goes to `203.0.113.7` and the recorded drops show the reason `moved`

### TEL-B43 No redirect is followed

WHEN a receiver answers a request with a redirect THE exporter SHALL follow it to no address, drop the request's spans and record the reason `redirect`.

- GIVEN a loopback receiver that answers with a redirect to a public address WHEN the exporter sends THEN nothing is sent to the public address and the recorded drops show the reason `redirect`

### TEL-B52 No proxy for a local-only sink

WHEN a request is sent to a sink whose `local_only` is `true` or whose `content` is above `none` THE exporter SHALL connect to the resolved address directly and use no proxy that the environment or the exporter's own settings name (`HTTPS_PROXY`, `HTTP_PROXY`, `ALL_PROXY`, `OTEL_EXPORTER_OTLP_*PROXY*`), so that no proxy forwards the request to another address.

- GIVEN `HTTPS_PROXY` naming a proxy and a sink at `content` `messages` with a loopback endpoint WHEN the exporter sends THEN the connection goes to the loopback address and none goes to the proxy

### TEL-B53 Only the operator's files set a level

WHEN the engine reads `content`, `local_only` or `private_hosts` of a sink THE engine SHALL take them only from `config/sinks.json` of the home folder or the state root (CST-B10), and from no workflow package, no request or `--set` value, no environment variable and no output of a session.

- GIVEN a workflow package that declares a sink or a `content` value, and a run started with `--set content=tools` WHEN the run is preflighted THEN the sink's level, local-only setting and private hosts are those of the two files, or the defaults when they name none

### TEL-B7 Off without an `otlp` sink

WHEN no sink of kind `otlp` is configured THE exporter SHALL send no span and no metric to any receiver.

- GIVEN a run with no sink, or with only a `directory` sink WHEN it ends THEN no OTLP request leaves the machine

### TEL-B8 Endpoint

WHEN a run is exported THE exporter SHALL send it to the sink's `endpoint` over the transport the endpoint's scheme names: gRPC for `grpc` and `grpcs`, HTTP/protobuf for `http` and `https`, with TLS for `grpcs` and `https`.

- GIVEN a receiver that speaks OTLP over gRPC WHEN the sink's `endpoint` is `grpc://localhost:4317` THEN the run's traces arrive there over gRPC
- GIVEN a local Phoenix and a sink with no `headers_profile` WHEN the sink's `endpoint` is `http://localhost:6006/v1/traces` THEN the run's traces arrive there over HTTP
- GIVEN a self-hosted Langfuse and a `headers_profile` holding its project key pair WHEN the sink's `endpoint` is `http://localhost:3000/api/public/otel` THEN the run's traces arrive there over HTTP, never gRPC

### TEL-B9 Header profile sent

WHEN a sink names a `headers_profile` THE exporter SHALL send the header lines of that operator file with every export request.

- GIVEN a `headers_profile` whose file holds the line `x-api-key: k-123` WHEN a run is exported THEN every request the receiver gets carries that header line

### TEL-B10 Header values are never logged

WHEN a sink uses a `headers_profile` THE engine SHALL write no header value to any log, record or error text.

- GIVEN a `headers_profile` whose file holds the planted value `k-canary-9` WHEN a run is exported, including to a receiver that rejects the key, THEN no log, record or error text holds `k-canary-9`

### TEL-B11 Signals

WHEN a run is exported to a sink whose `signals` is unset or lists only `traces` THE exporter SHALL send it the run's spans and no metric.

- GIVEN a sink that sets no `signals` WHEN a run is exported THEN the receiver gets spans and no metric
- GIVEN `signals` set to `traces` WHEN a run is exported THEN the receiver gets spans and no metric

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
- GIVEN a receiver that answers every request WHEN 3 000 spans close at one gate THEN the exporter waits for room while the run goes on and drops none

### TEL-B35 Export timeout

WHEN a receiver has not answered an export request after 10 seconds THE exporter SHALL stop waiting for that request.

- GIVEN a receiver that accepts the connection and never answers WHEN a run ends THEN the exporter stops waiting for it after 10 seconds

### TEL-B44 A bound on the wall time the export adds

WHEN a run executes and ends THE exporter SHALL add to the run's wall time no more than the sink's `max_wait_s` in all, default 15 seconds.

- GIVEN a receiver that accepts connections and never answers and a run of three units WHEN the run ends THEN its wall time is at most 15 seconds longer than the same run with no sink
- GIVEN the same receiver and a sink whose `max_wait_s` is 5 WHEN the run ends THEN its wall time is at most 5 seconds longer

### TEL-B36 Unsent spans go to the outbox

WHEN spans of a segment or of a stored export are neither sent nor dropped before the process exits THE exporter SHALL write them to the sink's outbox as OTLP JSON ([CST](central-run-stats.spec.md)).

- GIVEN an endpoint that refuses connections WHEN a run ends THEN the segment's spans are in the sink's outbox as OTLP JSON
- GIVEN the same endpoint WHEN `stats export` sends a stored thread THEN its spans are in the sink's outbox

### TEL-B37 A flush sends the outbox

WHEN the sink is flushed THE exporter SHALL send the OTLP JSON spans waiting in its outbox to the receiver.

- GIVEN spans in the sink's outbox and a receiver that is reachable again WHEN `stats flush` runs THEN the receiver gets those spans

### TEL-B38 Missing extra

WHEN an `otlp` sink is configured and `tempergraph[otel]` is not installed THE engine SHALL start the run with a recorded `no_extra` warning that gives on one line a command running `pip install 'tempergraph[otel]'` with the engine's own Python, exporting nothing.

- GIVEN an `otlp` sink and an install without the `tempergraph[otel]` extra WHEN a run is preflighted THEN the sink is disabled, that warning is recorded and the run starts
- GIVEN an engine installed in an environment of its own WHEN the warning is written THEN its command runs that environment's Python with `-m pip install 'tempergraph[otel]'`

### TEL-B39 Missing or unusable header file

WHEN the file a sink's `headers_profile` names is missing, cannot be read or holds a line that is not a header line, a comment or blank THE engine SHALL disable the sink for the run with the reason `no_headers`.

- GIVEN a `headers_profile` that names no existing file WHEN a run starts THEN the sink is disabled for that run and the reason is recorded
- GIVEN a file holding the line `x-api-key k-123`, with no colon, WHEN a run starts THEN the sink is disabled with `no_headers`
- GIVEN an empty file WHEN a run starts THEN the sink is used with no header of its own

### TEL-B40 Long values are cut

WHEN an attribute value that is not a text field of a content level is longer than 256 characters THE exporter SHALL send no more than 256 characters of it.

- GIVEN an attribute value of 300 characters that is not a text field WHEN it is exported THEN the receiver gets at most 256 characters of it

### TEL-B49 Sink settings and their defaults

WHEN a sink of kind `otlp` is read from `config/sinks.json` THE engine SHALL read, besides the settings of [CST-B10](central-run-stats.spec.md), `endpoint`, `headers_profile`, `signals` (default `traces`), `semconv`, `local_only` (default `true`), `content` (`none`, `messages` or `tools`; default `none`), `private_hosts` (default empty), `conventions` (`genai` or `both`; default `genai`), `max_text_chars` (default 16 000) and `max_wait_s` (default 15).

- GIVEN an `otlp` sink that sets only `endpoint` WHEN it is read THEN `signals` is `traces`, `local_only` is `true`, `content` is `none` and `conventions` is `genai`

### TEL-B50 A setting that holds another value

WHEN a setting of an `otlp` sink holds a value it does not take, or its `endpoint` is not a URL with a host and the scheme `grpc`, `grpcs`, `http` or `https`, THE engine SHALL refuse the sink with `bad_setting`, so the run starts and sends nothing to it.

- GIVEN `content` set to `all` WHEN a run is preflighted THEN the sink is refused with the reason `bad_setting` and the run starts
- GIVEN the `endpoint` `localhost:6006`, with no scheme, WHEN a run is preflighted THEN the sink is refused with `bad_setting`
- GIVEN a `headers_profile` of `../other` WHEN a run is preflighted THEN the sink is refused with `bad_setting`

### TEL-B51 Reason words are a closed set

WHEN the engine records why a sink was refused or disabled or why spans were dropped THE engine SHALL use one of `not_local`, `unresolved`, `bad_setting`, `not_in_release`, `no_extra`, `no_headers`, `moved`, `redirect`, `full`, `failed` or `rejected`, and no other word.

- GIVEN a sink refused for a host that does not resolve WHEN the refusal is read THEN its reason is `unresolved`
- GIVEN spans that an error inside the exporter left unsent and unsaved WHEN the drops are read THEN their reason is `failed`

### TEL-B54 Refused as not in the release

WHEN an `otlp` sink sets `content` to `messages` or `tools`, sets `local_only` or `private_hosts`, or lists `metrics` in `signals` THE engine SHALL refuse it with the reason `not_in_release`, so the run starts and sends nothing to it.

- GIVEN a loopback sink with `content` `messages` WHEN a run is preflighted THEN it is refused with `not_in_release`
- GIVEN `local_only` written out as `true` WHEN a run is preflighted THEN the sink is refused with `not_in_release`
- GIVEN `content` written out as `none` WHEN a run is preflighted THEN the sink is accepted

### TEL-B62 Only a loopback endpoint is accepted

WHEN a run is preflighted with an `otlp` sink whose `endpoint` host does not resolve only to loopback addresses (`127.0.0.0/8`, `::1`) THE engine SHALL refuse the sink, whatever TEL-B6 decides, with a warning naming the host and the reason `not_in_release`, or `unresolved` when the host does not resolve, so the run starts and sends nothing to it.

- GIVEN an endpoint on `localhost` WHEN a run is preflighted THEN the sink is accepted
- GIVEN an endpoint on a public host, or on `10.1.2.3`, which TEL-B41 counts as local, WHEN a run is preflighted THEN the sink is refused with `not_in_release`, the run starts and no byte is sent to it
- GIVEN a host that does not resolve WHEN a run is preflighted THEN the sink is refused with `unresolved`

### TEL-B55 Connections stay on loopback

WHEN the exporter sends a request to a sink that TEL-B62 accepts THE exporter SHALL connect only to a loopback address of the endpoint's host, at the endpoint's port.

- GIVEN `HTTPS_PROXY` naming a proxy WHEN the exporter sends to `https://localhost:6006` THEN the connection goes to port 6006 on loopback and the proxy gets no byte
- GIVEN a host that resolved to `127.0.0.1` at preflight and resolves to `10.0.0.5` when the next request is sent WHEN the exporter sends THEN no byte goes to `10.0.0.5`

### TEL-B56 A sink alone starts the export

WHEN a segment of a run has an `otlp` sink that is neither refused nor disabled THE engine SHALL export the segment to it, whether or not `observe.observers` ([EVT-B23](run-events.spec.md)) names an observer.

- GIVEN one `otlp` sink and no `observe.observers` WHEN a run ends THEN its receiver holds the run's trace

### TEL-B57 Every span is accounted for

WHEN a segment with an `otlp` sink that is neither refused nor disabled ends THE exporter SHALL have sent, written to the sink's outbox or counted as dropped every span of the segment.

- GIVEN a run of 3 000 spans against a receiver that answers no request WHEN it ends THEN the spans in the outbox and the spans counted as dropped add up to 3 000
- GIVEN an exporter that raises on one span WHEN the segment ends THEN that span is counted as dropped with `failed`

### TEL-B58 The path of an HTTP endpoint

WHEN a sink's `endpoint` has the scheme `http` or `https` THE exporter SHALL send the traces to that URL, with `/v1/traces` added to its path unless the path already ends with it.

- GIVEN the `endpoint` `http://localhost:6006/v1/traces` WHEN a run is exported THEN the requests go to that URL
- GIVEN the `endpoint` `http://localhost:3000/api/public/otel` WHEN a run is exported THEN the requests go to its path followed by `/v1/traces`

### TEL-B59 The file of a header profile

WHEN a sink names a `headers_profile` THE engine SHALL read its header lines from the file of that name (letters, digits, `_` and `-`) in `config/headers/` of the home folder, one `Name: value` a line, skipping blank lines and lines that start with `#`.

- GIVEN a file `phoenix` holding a `#` line, a blank line and `x-api-key: k-123` WHEN it is read THEN the one header line is `x-api-key: k-123`
- GIVEN a file of the name in the state root only WHEN a run starts THEN the sink is disabled with `no_headers`

### TEL-B60 A flush removes only what was accepted

WHEN a flush of an `otlp` sink ends THE exporter SHALL keep in the sink's outbox, for a later flush, every span that the receiver did not accept, apart from the spans that TEL-B42 or TEL-B43 drops and the spans a `partial_success` answer rejects, which are dropped with the reason `rejected`.

- GIVEN 300 waiting spans and a receiver that accepts 100 of them before it stops answering WHEN `stats flush` ends THEN 200 spans still wait
- GIVEN a receiver that answers every request with an error WHEN `stats flush` ends THEN all the spans still wait
- GIVEN a receiver that takes a request and answers `partial_success` with 1 rejected span WHEN it is sent THEN the request is not sent again, the rest count as sent and the rejected one as dropped with the reason `rejected` (OTLP forbids sending such a request again)

### TEL-B61 The engine without the extra

WHEN `tempergraph[otel]` is not installed THE engine SHALL behave in every verb as it does when that extra is installed, apart from sending to an `otlp` sink.

- GIVEN no `otlp` sink and no extra WHEN a run executes THEN its exit code and files are those of a run with the extra
- GIVEN spans waiting in an outbox and no extra WHEN `stats flush` runs THEN they stay waiting

## Acceptance criteria

- TEL-AC1 (TEL-B1, TEL-B12, TEL-B13, TEL-B32, TEL-B33): An in-memory exporter test gives a fixture thread exported by two processes one trace, one hash and the same span ids when exported again, with the second segment after the first, and reproduces the resource attributes these behaviours name
- TEL-AC3 (TEL-B4): A failure injected into the exporter leaves the run's exit code and every verdict unchanged
- TEL-AC4 (TEL-B25, TEL-B26, TEL-B27, TEL-B28, TEL-B29, TEL-B30, TEL-B31, TEL-B32, TEL-B33): A drift test compares every metric and resource-attribute name in these behaviours with the names a fixture run exports, and fails when either side holds a name the other lacks
- TEL-AC5 (TEL-B25, TEL-B26, TEL-B27, TEL-B28, TEL-B29, TEL-B30, TEL-B31): An in-memory metric reader over a fixture run holds each of the seven metrics with the instrument and attributes its behaviour names
- TEL-AC6 (TEL-B7, TEL-B8, TEL-B11, TEL-B58): A stub receiver gets no request from a run with no `otlp` sink, and from a run with one gets its spans and no metric, over gRPC or HTTP/protobuf as the endpoint's scheme names, an HTTP request arriving at a path ending in `/v1/traces`
- TEL-AC7 (TEL-B9, TEL-B10, TEL-B59): A stub receiver sees the header lines of the file in `config/headers/` on every request, and a header value planted there is in no log, record or error text, also when the receiver rejects the request
- TEL-AC8 (TEL-B5, TEL-B54, TEL-B62): A preflight with a `semconv` other than the release's pin, a setting that TEL-B54 lists or an endpoint beyond loopback refuses the sink with its reason word, starts the run and sends nothing to it, while the pinned `semconv` and a loopback endpoint are accepted
- TEL-AC23 (TEL-B6): A preflight refuses with `not_local` a sink with a public endpoint whose `local_only` is `true` or whose `content` is above `none`, starts the run and sends nothing to it, and accepts a sink with a public endpoint, `local_only` `false` and `content` `none`
- TEL-AC17 (TEL-B52, TEL-B53): With `HTTPS_PROXY` set, a stub proxy gets no byte of a request to a loopback receiver of a sink that requires a local receiver, and a package declaration or `--set content=tools` leaves a sink at the level its two files give
- TEL-AC9 (TEL-B38, TEL-B39): A run with an `otlp` sink and no `tempergraph[otel]`, or with a `headers_profile` whose file is missing or unusable, starts, sends nothing to that sink and records why, the first warning holding the install command
- TEL-AC10 (TEL-B34, TEL-B35, TEL-B44): Against a receiver that answers no request, a run that makes more than 2 048 spans drops the surplus with the reason `full`, the exporter gives up on a request after 10 seconds and the run's wall time grows by at most `max_wait_s`
- TEL-AC11 (TEL-B36, TEL-B37, TEL-B60): After a run ends against a receiver that refuses connections, its spans are in the sink's outbox as OTLP JSON, and `stats flush` sends them once the receiver is back, keeping those the receiver did not accept
- TEL-AC12 (TEL-B40): An attribute value of 300 characters that is not a text field reaches the receiver as at most 256 characters
- TEL-AC13 (TEL-B42, TEL-B43): A host that resolves to a public address at send time receives no byte, and a redirect to a public address is not followed, each with its reason word in the recorded drops
- TEL-AC14 (TEL-B46): After a fixture run that dropped spans, `stats --drops` shows their number and reason word for that run and sink and changes no file
- TEL-AC15 (TEL-B47, TEL-B48): A fixture state root holding a finished thread and a receiver started afterwards gets the thread as one trace from `stats export`, and the threads of a window from `stats export --since`, with no text in either
- TEL-AC16 (TEL-B49, TEL-B50, TEL-B51): A sink that sets only `endpoint` takes the defaults the behaviour lists; a value outside its set and an `endpoint` with no host or another scheme are refused with `bad_setting`; every recorded reason is one of the words of TEL-B51
- TEL-AC18 (TEL-B41): A loopback, private, carrier-grade and listed host are each decided as a local receiver, and a host that resolves to a public address is not
- TEL-AC19 (TEL-B55): With `HTTPS_PROXY` naming a stub proxy, and with a loopback receiver that redirects to a public address, no byte reaches the proxy and no connection is made to that address
- TEL-AC20 (TEL-B56): A run with an `otlp` sink and no `observe.observers` sends its spans to a stub receiver
- TEL-AC21 (TEL-B57): After a run of more than 2 048 spans against a receiver that answers no request, every span of the segment is in the outbox or counted as dropped with a reason word
- TEL-AC22 (TEL-B61): With `tempergraph[otel]` absent, `list`, `stats`, `stats flush` and a run with an `otlp` sink exit as they do with it, and `stats flush` keeps the waiting spans

## Open questions

- Not built yet: metrics (TEL-B25 to TEL-B31, TEL-AC5, and TEL-AC4 for the metric names); a `signals` that lists `metrics` is refused `not_in_release` meanwhile. Owner: engine owner.
- Not built yet: the local-receiver rule and the rules for its sends (TEL-B6, TEL-B41 to TEL-B43, TEL-B52, TEL-AC13, TEL-AC18, TEL-AC23); meanwhile only a loopback endpoint is accepted (TEL-B62) and every connection stays on loopback (TEL-B55), and both rules go when it is built. A sink may come from the repository's own `sinks.json`, which a step that runs in place can write: that has to be settled before an endpoint that is not loopback is allowed. Owner: engine owner.
