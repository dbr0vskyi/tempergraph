# Triage: tel2

## Task

Source: `batch-queue/tasks/tel2-a-run-and-a-stored-thread-can-be-sent-as-one-trace-without-text-to-an-opentelemetry-receiver.md`. A run, live or afterwards from the store, can be sent as one trace without any text to an OpenTelemetry receiver the operator names (engine only, `plugins/tempergraph`; first build slice of the trace export).

The task's start note: the landed design (`telemetry-export.spec.md`, `telemetry-trace-mapping.spec.md`, `telemetry-content-levels.spec.md`, SEC-B14, the record `trace-export-may-carry-text-to-the-operators-own-network`, `plugins/tempergraph/docs/tasks/tel1.handoff.md`) is the specification. A behaviour that cannot be built as written is changed in the same change (spec first) and named in the report with why. The run stops to ask only if a change would alter what the owner decided about what may leave the machine. Trunk already records the effort a session was sent and the dated model ids of a judge's sessions: use what exists. Additions to `cli/observe_cli.py` stay in one place, with no reordering or reformatting.

## Acceptance criteria

1. One trace per thread, from the records. The spans, events and attributes of a thread are produced from its records exactly as the mapping table says (TTM-B1 to TTM-B11, TEL-B14 to TEL-B24): segments, unit visits, attempts, sessions, requests, tools, checks, gates, verdicts, criteria, pauses, answers and the outcome, in their order and nesting, with deterministic ids so that two processes and a repeated export give the same trace (TEL-AC1, TTM-AC2 to TTM-AC5). A field a stored record lacks is named in `missing` and never invented (TTM-AC6).
2. The names cannot drift. A test compares every span, event and attribute name of the table with what a fixture run exports, for each value of `conventions`, and fails when either side holds a name the other lacks (TTM-AC1).
3. Off by default, one sink to switch it on. With no `otlp` sink nothing is sent (TEL-AC6, first half); a sink that sets only `endpoint` takes the defaults the spec lists (TEL-AC16); the sink's `endpoint` selects the receiver over HTTP/protobuf and over gRPC as the spec says (TEL-AC6); header lines come from the `headers_profile` and a header value is in no log, record or error text (TEL-AC7).
4. No text leaves. With `content` unset, a canary planted in the request, a prompt, a reply and a tool result of a fixture run is in no exported byte, no outbox row, no log and no error text (TCL-AC1); an attribute that is not a text field is bounded as TEL-B40 says (TEL-AC12). A sink that asks for a level that carries text, or sets a setting of the later slice (`local_only`, `private_hosts`), is refused at preflight with a closed reason word that says the level is not available in this engine, and is never silently treated as off or as on; the report names the word and where the next slice removes it.
5. Never in the way of a run. A failure injected into the exporter, a receiver that answers nothing, a missing optional package or a missing header file leaves the run's exit code, every verdict and the run's wall time within the bound the spec states: the run starts, exports nothing to that sink and records why once (TEL-AC3, TEL-AC9, TEL-AC10); the surplus beyond the queue is dropped with its reason word and counted.
6. Nothing is lost silently. Spans that could not be sent are in the sink's outbox and `stats flush` sends them when the receiver is back (TEL-AC11); `stats --drops` shows the number and reason word of dropped spans per run and sink and changes no file (TEL-AC14).
7. A stored thread can be sent afterwards. `stats export <thread>` sends a finished, paused or stopped thread of the store as the same trace a live export would have given, and `stats export --since <window>` the threads of a window (TEL-AC15, TEL-B47, TEL-B48); it writes nothing to the thread, needs no model call, says what it sent and what it left out as `missing`, and exits 2 naming the cause when no `otlp` sink is configured. Deleting a trace at the receiver changes nothing in the store (TTM-AC7).
8. The optional packages stay optional. The engine installs and every existing verb works without them; they come with the extra the spec names; a run with an `otlp` sink and no extra says in its first warning how to install it (TEL-AC9). `pyproject.toml` pins them as the spec or the research note says.
9. A person can follow the guide. The guide section "Read a run as a trace" is true for what this slice builds: the sink to write, the command that sends stored threads, what arrives and what does not yet (no text), and a receiver on the same machine as the example; it opens no public port and names no address other than loopback.
10. Tests, generic and model-free, each failing at the base: one for each acceptance criterion of the specs named in criteria 1 to 8 above, with an in-memory exporter for the mapping and a stub receiver on loopback for delivery; the canary test of criterion 4; a wall-time test for criterion 5. No test reaches a host other than loopback, starts a live model session or pins a fixed change note id; tests that need the optional packages are skipped with a stated reason where they are absent, and the repository's CI installs the extra so that they run there (the change to the CI file is part of this task if it is needed).
11. Every behaviour built is marked as built where the repository marks it, every behaviour of the trace-export specs NOT built by this slice (metrics, the levels with text, the local-receiver rule, the proxy and redirect rules) is listed in the report with the slice that will build it, and the change note says in plain words what a user can do now and what not yet.

The task also states, outside the numbered list: the fails-on-the-base proof is made at the landing review and no criterion asks a step to run a test at the base or a whole-suite measurement beyond the declared commands; one change note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id read at the run's base, written for a user, its `line` within 25 words and 200 characters; verify with the engine's commands of `tempergraph.commands.json` and `python .github/check-versions.py --base origin/main --head HEAD`.

## Intent

- Goal: a person can read the runs of any workflow, present or future, in a trace browser, while no run text leaves the machine and no run is changed by the export
- In scope: the `otlp` sink for traces without text, live and from the store; the mapping of records to spans; delivery over HTTP/protobuf and gRPC with header profile, bounds, drops, outbox and flush; `stats export` and `stats --drops`; the `otel` extra and its install in CI; the guide section; spec corrections; tests and the change note
- Out of scope: the levels `messages` and `tools` and everything that guards them (local-receiver rule, address check at send, redirect and proxy rules); metrics; reading notes back from a trace browser; a receiver's own set-up; any workflow package; any change of what a run decides
- Assumptions:
  - A1: the rule that a credential-shaped attribute value is replaced at every level, `none` included (TCL-B5), is built in this slice, because it guards what a text-free trace sends. If wrong: the slice holds one rule the next slice was to build
  - A2: "marked as built where the repository marks it" means the specs: statements that the export is not built are rewritten, and each behaviour left unbuilt gets a `Not built yet:` line under `## Open questions`, as other specs do. If wrong: the marks are moved
  - A3: `max_text_chars` is read and accepted with no effect in this slice (it is not one of the two later settings criterion 4 names), and `content` `none` written out is accepted. If wrong: the sink is refused for it instead
  - A4: a refused sink makes `stats export` for it send nothing and exit 2 with the same reason word. If wrong: only the verb's refusal changes

## Existing documents

- `plugins/tempergraph/docs/specs/telemetry-export.spec.md`: sink, delivery, bounds, drops, outbox, stored export, reason words, metrics; also the local-receiver, redirect and proxy rules of the later slice
- `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md`: the one table of names and the shape of a trace
- `plugins/tempergraph/docs/specs/telemetry-content-levels.spec.md`: the default carries no text (TEL-B3), credential values (TCL-B5), text levels
- `plugins/tempergraph/docs/specs/security.spec.md`: SEC-B14 and SEC-AC12, the one exception for run text; SEC-B12, where judge credential profiles lie
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md`: sinks (CST-B10, says `otlp` is deferred), identity and the sink key (CST-B11), outbox (CST-B12), sync, `stats` (CST-B14), no text (CST-B5)
- `plugins/tempergraph/docs/specs/run-events.spec.md`: the records a span reads, in-process observers (EVT-B23)
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: what a stored thread still holds
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: reserved verb words (CLI-B2), read-only verbs (CLI-B8)
- `plugins/tempergraph/docs/adr/trace-export-may-carry-text-to-the-operators-own-network.adr.md`: the design, the parameters and their defaults
- `plugins/tempergraph/docs/adr/in-process-observers-and-wider-hook-events.adr.md`: observers are enabled by name in operator config only; names TEL and CST as observers
- `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md`: Phoenix, the packages and versions (F21), the open question of the pinned version
- `plugins/tempergraph/docs/tasks/tel1.handoff.md`: what was left to the plan, the build list, reach and reading list
- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: section "Read a run as a trace", which says the export is not built

## Architectural behaviours

- EWB-B1: meets. The export reads only run records and operator configuration; no package declares anything for it
- EWB-B2: meets. No engine source or test names a package, unit or criterion of a package; fixtures are made by the tests
- EWB-B6: meets. One mechanism exports every workflow with no work by its author

## Uncertainties

- U1 limits: this slice does not build the local-receiver rule, yet `local_only` defaults to `true` (TEL-B6, TEL-B49); is a sink whose endpoint is a public host then accepted and sent the text-free trace? Shapes which endpoints a sink accepts and how TEL-B6 is marked. Route: owner
- U2 scope: metrics are not built, yet a sink with no `signals` asks for both (TEL-B11); what does a sink get that lists `metrics` only or both? Shapes TEL-B11 and whether a sink is refused; the start note lets the run correct the spec, since nothing more leaves the machine. Route: docs
- U3 scope: which threads does `stats export --since` send: only those that finished on or after the date (TEL-B48), or also paused and stopped ones, which criterion 7 names for a single thread; and which exits count as finished? Shapes TEL-B48. Route: docs
- U4 failures: what does `stats export` do and exit with when the receiver refuses or does not answer, given that it writes nothing to the state root (TEL-B47) while unsent spans go to the outbox (TEL-B36)? Shapes TEL-B47 and TEL-B36. Route: docs
- U5 existing behaviour: which stored records hold each value of the table (effort sent, dated model, request finish reasons, tool start and end, pause, the gate an answer links to), and does a live observer see all of them that a stored export reads? Shapes which values are exported and which are `missing`. Route: code
- U6 life cycle: what does `stats export` of a running thread send, and how does a live export beside it end? Detail of the thread span's end. Route: plan
- U7 data: which semconv version is pinned, and how are the three optional packages bounded in `pyproject.toml`? Detail; the research note leaves the first to this build. Route: plan
- U8 side effects: do the detached flusher and `stats flush` both send `otlp` outboxes, and what of spans held by a process that is killed? Detail of delivery within TEL-B36 and TEL-B37. Route: plan

## Gaps

- G1 spec update: reading an `otlp` sink. `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B10) says the kind is deferred and asks for `path`; TEL's Purpose says the sink is refused. Searched the specs for "other sinks", "kind other than", "refused entry" and "skip them in a run": only CST-B10's two sinks of one name; no behaviour says that one refused `otlp` entry leaves the other sinks in force (today any bad entry fails the whole list, `observe/sinks.py` lines 96-116). Owner spec: central run stats. Findable
- G2 spec update: refusing what this engine does not build. `plugins/tempergraph/docs/specs/telemetry-export.spec.md`: TEL-B51 allows six reason words, none for a level or setting not available in this engine (criterion 4), another semconv pin, a missing extra or header file, or spans the exporter failed to send. The refusal also changes behaviours, not only the words: TEL-B6 and TEL-AC8 accept a sink with `local_only` `false`, TEL-B49 reads `local_only` (default `true`) and `private_hosts`, and TEL-B53 takes their values from the operator's files, while criterion 4 refuses a sink that sets either; discovery changes them for this slice. Owner spec: telemetry export. Findable
- G3 spec update: how the `endpoint` chooses gRPC or HTTP/protobuf. Searched the specs for "protobuf", "gRPC" and "protocol": TEL-B8 says "over gRPC or HTTP/protobuf" and states no rule, and TEL-B49 lists no protocol setting. Owner spec: telemetry export. Findable
- G4 existing behaviour: what a sink with no folder does in the machinery that treats every sink as a folder: row references queued at a run's end, flush, sync, heartbeat, `stats --source`, the warning after 7 days of failures (`observe/sinks.py`). Searched the specs for "otlp" and read CST-B10 to CST-B16: CST-B12 to CST-B16 state the folder case only. Owner spec: central run stats. Findable
- G5 spec update: the outbox of spans. Searched the telemetry specs and CST for "outbox": TEL-B36 puts OTLP JSON in the sink's outbox while CST-B12 says an outbox holds a reference and never the row; no behaviour says what stays or is removed after a failed or partial flush, or how large it may grow. Owner spec: telemetry export (CST-B12 for the outbox). Findable
- G6 spec update: the records of an export: a refusal or warning recorded once, and the span counts of TEL-B45 that `stats --drops` reads. Searched `run-events.spec.md` for `otlp`, `export` and the telemetry specs' links: TEL states that they are recorded, no record kind holds them. Owner spec: run events. Findable
- G7 spec update: `stats export` with no `otlp` sink exits 2 naming the cause (criterion 7), and it says what it left out as `missing`. Searched the specs for "stats export": only `telemetry-export.spec.md` names it; TEL-B47 states only the case of two sinks and prints only the number of spans. Owner spec: telemetry export. Findable
- G8 spec update: the secret key of an `otlp` sink. CST-B11 hashes with one key per sink, shared by every machine writing to it and kept in `<path>/sink.json`, and TEL-B12 and TEL-B33 rest on it for the thread, user and repository hashes (`tempergraph.thread_hash`, TTM-B1's table). An `otlp` sink has an `endpoint` and no `path`, and `observe/sinks.py` lines 126-147 read and make the key under `sink.path`. Searched the specs for "sink.json" and "sink key": only the folder case (CST-B11) and its use for request digests (IMD-B16). No behaviour says where the key of a pathless sink is created, kept and shared so that the hashes, and any id derived from them, are the same across processes and repeated exports (criterion 1; TEL-B1, TEL-B12), or what it is across machines. Owner spec: central run stats. Findable
- G9 spec update: the engine without the extra. Searched the specs for "tempergraph[", "extra" and "not installed": for this extra only TEL-B38 and TEL-AC9 speak, for a run with an `otlp` sink. No behaviour says that the engine installs and every existing verb works without the optional packages (criterion 8), or what `stats export` does and exits with when they are absent. Owner spec: telemetry export. Findable
- G10 spec update: what switches the live export on. Criterion 3 says one sink switches it on. `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B23) names TEL as an example of an in-process observer, loads only the observers that `observe.observers` names and enables none by default; `tel1.handoff.md` builds the exporter as such an observer, while TEL-AC6 and the guide's example ask for a sink only. Searched the telemetry specs for "observer" and "observe.observers": no behaviour says that a sink alone starts the live export, or that the operator must also name an observer. The same rule settles how EVT-B23's queue of 1 000 records and activity lines per observer relates to TEL-B34's 2 048 waiting spans: if the exporter is an observer they are two bounds in series, and no behaviour says how a drop at the first is counted for `stats --drops`. Owner specs: run events (EVT-B23) and telemetry export. Findable
- G11 spec update: the `headers_profile` file. TEL-B9 and TEL-B39 speak of "that operator file" and of its being missing. Searched `plugins/tempergraph` for "headers_profile", "header profile", "config/headers" and "config/credentials": no document says in which folder the file lies, what a line of it looks like or how the name resolves to it; SEC-B12's `<home>/config/credentials/<profile>` covers judge credentials only. Criteria 3 and 5 depend on it. Owner spec: telemetry export. Findable

## Owner decisions

- U1: Until the local-receiver rule is built, may an `otlp` sink send the text-free trace (names, numbers, digests) to whatever endpoint you write in `config/sinks.json`, a public host included?
  - Options: a) yes, any endpoint you name, and the guide and report say that `local_only` is not enforced yet; b) no, this slice also refuses every endpoint that is not on the loopback address
  - Default: a
  - If wrong: run metadata reaches a public receiver that the operator typed, with no `local_only` guard, and what was sent cannot be taken back

## Route

- Deliver: code
- Route: discovery
