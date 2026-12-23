# Triage: tel1

## Task

`batch-queue/tasks/tel1-runs-can-be-read-as-traces-in-a-trace-browser-with-content-when-the-operator-allows-it.md`: specify, with no source change, how any workflow's runs are exported as OpenTelemetry traces readable in a trace browser such as Arize Phoenix, with prompt and reply text only when the operator allows it for a local or private-network receiver.

## Acceptance criteria

1. One export for every workflow. With the `otlp` sink configured by the operator, every run of every workflow, shipped or created later, is exported as one trace with no declaration by the workflow's author; with no such sink nothing is exported and nothing changes (off by default).
2. What a trace holds, so a person can read a run: the thread as the trace; each unit visit, attempt, session (step, judge, re-read, reader), check, gate verdict, pause and answer, and the final outcome as spans or events in their real order and nesting; on each session its executor, alias, dated model id, declared and applied effort, token counts, cost, duration, the tool calls with their names and durations, the digest of its prompt, and the workflow version; on each judgement one evaluation result per criterion with its status and the brief and criteria digests; on each check its result and failed criteria. The spec gives the mapping as one table that is the only place the names live.
3. Content, only when allowed and only locally. A sink has a content level whose default carries no text of a prompt, a reply, a tool argument or result, a request, feedback or a file (as the design said before). The operator may set a level that carries the rendered prompt and the final reply of each session, and a further level that also carries tool arguments and results as the engine's records hold them. Either level is accepted only for a receiver on the same machine or a private network address (the spec names the ranges, the carrier-grade range that private overlay networks use among them, and a list of hosts the operator declares private); for any other endpoint the configuration is refused before anything is sent, with a closed reason word. Text passes the engine's scrubber before it leaves; a credential-shaped value is never exported at any level; each text field has a stated size bound and a marker when cut.
4. Readable in Phoenix and not tied to it. The mapping table has, for each span kind and attribute, the OpenTelemetry GenAI name under one pinned version and what Phoenix needs to show the span with its kind, input and output; where one set of attributes cannot serve both, the spec states the choice (one convention, or both under a named setting) with its reason from the research note. Any OTLP receiver can take the export; no vendor's library is required.
5. Honest limits. The spec says what the trace cannot show: for an executor that runs a whole session in an outside tool, the session is one span with its tool calls and the requests inside it are not visible; which executors give more; and that the export is one way and the run's own records stay the source of truth.
6. Runs already stored. A person can export one stored thread, or the threads of a window, after the fact from the records the store holds, with the same mapping and the same content rules, so that a receiver started today can show last week's runs; the spec states what an older record lacks and how the span says so.
7. Never in the way of a run. An export that fails, is slow or is refused never fails a run, never changes a verdict, and adds at most a stated bound to a run's wall time; what was dropped is counted and shown by a reading verb. The exporter and its libraries are an optional extra: without it the engine behaves as today and says in one line how to add it.
8. The boundary is restated, not blurred. The security spec's rule that no run text leaves the engine's files gains one stated exception, limited to this sink at a content level above the default and to the receivers of criterion 3. The acceptance criteria describe the tests the build must have: with the default level a canary planted in the request, a prompt, a reply and a tool result appears in no exported byte; with content allowed to a local receiver it appears there and nowhere else; with content set and a public endpoint nothing is sent and the refusal names the reason.
9. Records and form. One new decision record, status `proposed`, replaces the "never with content" decision, quotes the owner's two decisions, and lists the options considered (no export; export without content; content to a named local receiver; content anywhere) with what each gives up; the accepted record that deferred export gains one pointer paragraph and nothing else. Every changed or new behaviour has an acceptance criterion a test can decide; every parameter has a name, a default and one sentence of why; the specs pass the repository's spec-form checks; each spec stays within 30,720 bytes and 400 lines; every id is defined once.
10. A person can follow it. One short guide section (in the guide that covers running and observing workflows) says, in the order a person does it: start a trace browser on their own machine bound to the loopback or a private address, name it as a sink, choose the content level, export a stored thread, and where to look; and what is not sent by default. It names Phoenix as the example and gives no command that opens a port to the public network.
11. What the build will need is listed, not done: the source places, the optional libraries with their licences, the tests, and the order of slices (traces without content; content levels and the local-receiver rule; export of stored threads), as a short list in the run's report. Named as later work and not designed here: metrics, and bringing a person's notes made in the trace browser back as evidence about a judge.

## Intent

- Goal: an operator who runs any tempergraph workflow can read its runs as traces in a local trace browser such as Phoenix, with prompt and reply text visible only when they chose it for a receiver on their own machine or private network, and the design says so in specs and records before anything is built.
- In scope: edits to `telemetry-export.spec.md` (and a split or companion spec if the size limit requires), `central-run-stats.spec.md` and `security.spec.md`; one new proposed decision record and one pointer paragraph in the accepted deferral record; one research note on Phoenix and the OpenTelemetry GenAI conventions with sources and dates; one guide section; the generated indexes; one change note in the 0.13.0 changelog; the build list in the run's report.
- Out of scope: any source file; building the exporter; metrics and dashboards (the existing metric behaviours stay as they are); hosting a trace browser; reading anything back from a trace browser; the statistics sinks' own rows; a live trace browser or model session.
- Assumptions:
  - A1: the owner's two decisions named in the task (support export; allow content to a named local receiver) are final, so the accepted record `own-observability-first-export-deferred` is not a conflict to ask about: the new record replaces the "never with content" decision, and the old one gains a pointer paragraph only. If wrong: the run would have had to stop and ask; the records and TEL-B3 would be rewritten.
  - A2: the criteria win over the existing TEL rows they contradict (TEL-B1 one trace per segment, TEL-B3 no content, TEL-B6 loopback-only), by the truth ranking; those rows are reworded. If wrong: the old rows stay and criteria 1 to 3 are narrowed.
  - A3: the proposed records `telemetry-export-as-otel-genai-without-content` and `cross-machine-stats-through-opt-in-sinks` are not accepted, so changing or replacing them needs no owner decision. If wrong: an owner decision per record.
  - A4: the guide that covers running and observing workflows is `plugins/tempergraph/docs/guides/running-workflows.guide.md`. If wrong: the section moves to another guide.
  - A5: the changelog note is edited at `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`; it is a data file the task itself names, not a source change. If wrong: the note moves.

## Existing documents

- `plugins/tempergraph/docs/specs/telemetry-export.spec.md`: TEL-B1..B40 cover the `otlp` sink: one trace per segment, no content (TEL-B3), loopback-only under `local_only` (TEL-B6), spans (TEL-B16 session span), metrics, outbox, 256-character cut (TEL-B40). It says nothing about content levels, private-network ranges, export of stored threads, evaluation per criterion, a wall-time bound or a reading verb for drops. It is 286 lines, so 114 lines remain.
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md`: sinks, nothing leaves by default, identity hashing, the canary over every sink (line 179).
- `plugins/tempergraph/docs/specs/run-events.spec.md`: what an observer is given.
- `plugins/tempergraph/docs/specs/observability-and-cost.spec.md`: cost and observability the spans read.
- `plugins/tempergraph/docs/specs/security.spec.md`: SEC-B2 canary, SEC-B8 scrubbing (text persisted or published), SEC-B9 publish boundary; SEC-AC2, SEC-AC7.
- `plugins/tempergraph/docs/adr/telemetry-export-as-otel-genai-without-content.adr.md` (proposed): the "never with content" decision this run replaces.
- `plugins/tempergraph/docs/adr/cross-machine-stats-through-opt-in-sinks.adr.md` (proposed): the sinks design.
- `plugins/tempergraph/docs/adr/own-observability-first-export-deferred.adr.md` (accepted): deferred export; gains a pointer paragraph.
- `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md`: the conventions the spec cites; the task asks for Phoenix and content facts on top.
- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: the guide for operating runs.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (architectural): the engine names no workflow.

## Architectural behaviours

- EWB-B2: meets. The export specs name no workflow and hold no identifier a package declares.
- EWB-B6: meets. The need to read any workflow's runs is written as a mechanism every workflow gets with no author declaration (criterion 1).

## Uncertainties

- U1 existing behaviour: TEL-B1 makes one trace per segment, linked on resume (TEL-B12, TEL-B13), while criteria 1 and 2 say one trace per run and the thread as the trace. Does a resumed thread become one trace across pauses, or stay linked traces under one thread identity? Shapes which of TEL-B1, TEL-B12 to TEL-B14 are rewritten. Route: docs
- U2 existing behaviour: TEL-B6 accepts only loopback under `local_only`; criterion 3 adds private ranges and an operator host list. How do `local_only` and the new content-level rule relate (one setting or two, and does a private endpoint at the default level pass)? Shapes the endpoint rules. Route: docs
- U3 terms: which span kinds and attribute names Phoenix needs (OpenInference) and how far it reads the GenAI conventions, and the GenAI conventions' current status and content carriage and size limits. Shapes the mapping table and whether both conventions are emitted (G12). Route: source
- U4 terms: "the thread as the trace", "attempt", "re-read", "reader", "answer" and "evaluation result per criterion" are named in the task; which of them the records hold and the spec defines. Shapes the span list of the mapping table. Route: code
- U5 data: what older stored records lack (for example effort, alias, digests, model id) and the exact marker a span carries for it (criterion 6). Shapes the stored-export behaviours. Route: code
- U6 names: the verb and options that export a stored thread or a window, and the reading verb that shows drops (criteria 6, 7). Shapes the command behaviours; the existing verbs may host them. Route: code
- U7 limits: the bound a run's wall time may grow by, the size bound of each text field and the cut marker (criteria 3, 7; G6, G11). The numbers are parameters with a default and one sentence of why. Detail of the numbers. Route: plan
- U8 failures: the closed reason words of a refusal, and what holds when a host's name resolves to a public address at send time after a private one at configuration time. Detail of the refusal; the re-check is in the proposed design. Route: plan
- U9 limits: how the specs fit the 30,720 bytes and 400 lines when 114 lines remain in `telemetry-export.spec.md`; a split by capability (spans mapping, content levels, stored export) may be needed. Shapes which spec files exist. Route: docs
- U10 scope: the existing metrics behaviours (TEL-B25 to TEL-B31) stay while criterion 11 names metrics as later work. Which stay as they are is taken as unchanged. Detail. Route: plan

## Gaps

- G1 spec update: the thread as one trace and the span set (units, attempts, sessions of every kind, checks, gates, pauses, answers, outcome, per-criterion evaluation results) with the single mapping table. Owner `plugins/tempergraph/docs/specs/telemetry-export.spec.md`; it states segment traces (TEL-B1) and gate-level evaluation only in part. Searched the spec for "per criterion", "attempt", "re-read", "reader", "answer": no span for each. Findable
- G2 spec gap: sink content levels and what each carries (rendered prompt and final reply; tool arguments and results). Owner `telemetry-export.spec.md`. Searched `docs/specs/` for "content level", "rendered prompt": nothing. Findable
- G3 spec gap: the local-receiver rule (loopback, private ranges, carrier-grade range, operator host list, check at configuration and at send time, closed reason word). Owner `telemetry-export.spec.md`, replacing the loopback-only TEL-B6. Searched for "private network", "100.64": nothing. Findable
- G4 spec update: the security boundary exception and the canary over content levels. Owner `plugins/tempergraph/docs/specs/security.spec.md` (SEC-B9, SEC-B8); the sink canary of `central-run-stats.spec.md` also changes. TEL-B3 and SEC-B9 state "no run text leaves" and are reworded. Searched `security.spec.md` and `central-run-stats.spec.md` for "exception", "content": only the no-text rule. Findable
- G5 spec gap: export of stored threads and windows after the fact with the same mapping and rules, and the marker for what an older record lacks. Owner `telemetry-export.spec.md`. Searched `docs/specs/` for "stored thread", "backfill": nothing. Findable
- G6 spec gap: a run is never held back by the export: a wall-time bound and a reading verb for dropped spans. Owner `telemetry-export.spec.md`; TEL-B4, TEL-B34 to TEL-B36 cover failure, drops and outbox in part, the count is on the segment span only. Searched the spec for "wall time", "bound", "dropped": no bound on wall time and no verb. Findable
- G7 spec update: the optional extra and its one-line instruction. TEL-B38 gives a warning; whether it says how to add the extra is not stated. Owner `telemetry-export.spec.md`. Searched the spec for "pip install", "tempergraph[otel]": only the name in TEL-AC9. Findable
- G8 spec gap: honest limits, including what an outside-tool session cannot show, which executors give more, and the one-way export. Owner `telemetry-export.spec.md`; TEL-B18 states the single span only. Searched the spec for "one way", "source of truth", "not visible": nothing. Findable
- G9 research needed: Phoenix OTLP endpoints, OpenInference attributes, GenAI conventions status and content carriage, with versions and dates. Owner the research note `opentelemetry-genai-conventions.rsrch.md` or a new note. Searched the research note for "Phoenix", "OpenInference": no attribute facts. Findable
- G10 decision needed: the new decision record replacing "never with content", with four options. Owner `telemetry-export-as-otel-genai-without-content.adr.md` and the deferral record. Searched `docs/adr/` for "content": the proposed record decides never with content; no record holds the owner's two decisions. The task fixes the decision. Findable
- G11 spec gap: text scrubbing before export, credential-shaped values never exported at any level, and a size bound per text field with a marker when cut. Owner `telemetry-export.spec.md` (with SEC-B8 for the scrubber). TEL-B40 cuts attribute values at 256 characters with no marker and no scrubber rule; text fields at content levels need their own bound. Searched the spec for "scrub", "credential", "marker", "truncat": nothing. Findable
- G12 spec gap: the Phoenix needs (OpenInference span kind, input and output attributes) in the mapping table beside the GenAI names under one pinned version, and the choice between one convention and both under a named setting, with its reason. Owner `telemetry-export.spec.md` (TEL-B5 pins `semconv`). Searched the spec for "OpenInference", "openinference.span.kind", "input.value": nothing; "Phoenix" appears only in a scenario of TEL-B6. Findable
- G13 spec update: session attributes for alias, declared and applied effort, dated model id, prompt digest and workflow version. Owner `telemetry-export.spec.md`; TEL-B16 lists the model, usage, executor, CLI version, cost and outcome, and none of these. Searched the spec for "effort", "alias", "digest": nothing. Findable

## Owner decisions

None

## Route

- Deliver: docs
- Route: discovery-only
