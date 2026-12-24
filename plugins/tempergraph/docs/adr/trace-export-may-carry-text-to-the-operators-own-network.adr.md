# Export runs as OpenTelemetry traces, and let the operator send run text to a receiver on their own machine or private network

Stands beside [`own-observability-first-export-deferred`](own-observability-first-export-deferred.adr.md), which decides that the first release defers the exporter; this record decides the exporter's design and where run text may go, and leaves that decision for the first release as it is.

## Context

This record replaces [`telemetry-export-as-otel-genai-without-content`](telemetry-export-as-otel-genai-without-content.adr.md) whole and restates what still holds. It does not replace [`own-observability-first-export-deferred`](own-observability-first-export-deferred.adr.md): that record's own revisit trigger, that the owner wants a trace browser, has come, and this record states the design the exporter is then built to.

The owner decided twice on 2026-12-23. Asked about the exporter, the owner wrote "does it make sense for us support telemetry fully for tempergraph and created workflows/future workflows so I can read traces and arize phoenix", was told the export is designed and not built, and asked for it to proceed. Asked "May traces carry prompt and reply text to a local receiver you name?", the owner answered "Allow". Both are the ground of this record and are not open.

## Current state

- [`telemetry-export.spec.md`](../specs/telemetry-export.spec.md) says that the exporter carries no prompt, output, tool input or evidence in any attribute, accepts under `local_only` only a loopback endpoint, and sends one trace for each segment of a thread.
- The sink loader refuses a sink of kind `otlp` as "designed but not in this release" in `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (lines 96-97), so nothing is exported.
- The replaced record [`telemetry-export-as-otel-genai-without-content`](telemetry-export-as-otel-genai-without-content.adr.md) decides that content capture is never on and sets aside "OTLP with content opt-in" because it breaks the publish boundary.
- [SEC-B9](../specs/security.spec.md) and [SEC-B2](../specs/security.spec.md) keep request, feedback and outputs out of filed text and ledger rows, and [CST-B5](../specs/central-run-stats.spec.md) keeps the canary out of every sink file and export.
- The store keeps each session's raw stream and an activity journal of tool input summaries on the machine, and the rendered prompt's digest is on `attempt_start` ([LOS-B2](../specs/local-observability-store.spec.md), [EVT-B17](../specs/run-events.spec.md), [EVT-B16](../specs/run-events.spec.md)).
- The pattern scrubber replaces credential-shaped values and returns a fixed word when it raises, and `head_tail` cuts a text around a marker that holds the omitted count (`plugins/tempergraph/engine/src/tempergraph/security/scrub.py`, lines 11-58, [SEC-B8](../specs/security.spec.md)).
- A local Phoenix takes OTLP over HTTP on port 6006 at `/v1/traces` and over gRPC on port 4317, binds to `127.0.0.1` by default, and converts `gen_ai.*` attributes to OpenInference at ingest from version 15.10.0 ([research note](../research/opentelemetry-genai-conventions.rsrch.md), findings F12 to F16).

## Forces

- C1 (constraint): The export is supported for every workflow and run text may go to a local receiver the operator names. Source: the owner's two decisions of 2026-12-23, quoted in `Context`.
- C2 (constraint): With no `otlp` sink nothing is exported and nothing changes. Source: [CST-B1](../specs/central-run-stats.spec.md), [TEL-B7](../specs/telemetry-export.spec.md).
- C3 (constraint): Run text never reaches an issue, a pull request, a report or a ledger row. Source: [SEC-B9](../specs/security.spec.md), [SEC-B2](../specs/security.spec.md).
- C4 (constraint): An export that fails, is slow or is refused never changes a run's exit code. Source: [TEL-B4](../specs/telemetry-export.spec.md), [OVR-B4](../specs/overview.spec.md).
- C5 (constraint): The engine names no workflow and a workflow's author declares nothing for the export. Source: [EWB-B2](../specs/engine-workflow-boundary.spec.md).
- C6 (constraint): The body of an accepted record is not edited. Source: `.claude/rules/temperspec/decision.rule.md`.
- F1: A person can read a whole run, with its text when they choose, in a trace browser.
- F2: Run text reaches no receiver the operator does not control.
- F3: Any OTLP receiver takes the export and no vendor library is needed.
- F4: Phoenix shows each span's kind, input and output.
- F5: One table holds every name, so a drift test can hold the export to it.
- F6: Text lives in as few places as possible: the store and the receiver.

## Options considered

### A. No export

How it works: keep the deferral; read runs through `status`, `events`, `logs` and the monitor only.
For: C2, C3, F2, F6. Against: C1 and F1, since the owner asked for a trace browser.

### B. Export without content

How it works: build the exporter as the replaced record designed it, spans with names, numbers and digests and never any text.
For: C2, C3, C4, F2, F3, F5, F6. Against: C1 and F1, since a span without its prompt and reply cannot be read as a run; it gives up the reason a person opens a trace browser.

### C. Content to a receiver on the operator's own machine or private network (chosen)

How it works: one trace for each thread, off unless an `otlp` sink exists; a sink's `content` is `none` by default and may be `messages` or `tools`, accepted only for a local receiver (loopback, private ranges, the carrier-grade range, hosts the operator declares), checked when configured and again when sent; text is scrubbed, cut at a bound with a marker and never written to the outbox; `conventions` may add OpenInference names for Phoenix.
For: C1, C2, C4, C5, F1, F2, F3, F4, F5, F6 in part. Against: C3 needs one stated exception in the security spec; the receiver then holds text the store holds, and the operator's network is trusted.

### D. Content to any endpoint the operator sets

How it works: `content` above `none` accepted for any endpoint, a warning for a public one.
For: C1, F1, F3, F4. Against: F2 and C3, since one typed address sends prompts and replies to a stranger; it breaks the boundary it should keep.

## Decision

We will build the OTLP export as option C. The thread is the trace. A sink's `content` is `none` unless set; `messages` and `tools` are refused unless the endpoint is a local receiver, whatever `local_only` says. Specs: [TEL](../specs/telemetry-export.spec.md), [TTM](../specs/telemetry-trace-mapping.spec.md), [TCL](../specs/telemetry-content-levels.spec.md) and the exception [SEC-B14](../specs/security.spec.md). The parameters, each a guess until measured:

- `content` `none`: no run text leaves unless the operator chooses it.
- `private_hosts` empty: only the operator can say that a host name is on their private network.
- `local_only` `true`: a remote backend is chosen on purpose.
- `conventions` `genai`: one pinned convention serves any receiver; `both` adds the OpenInference names Phoenix reads for kind, input and output, and doubles the bytes of a text field.
- `max_text_chars` 16 000: a batch of 100 text fields stays under the 4 MiB default message size of a gRPC receiver.
- `max_wait_s` 15: a run's end waits for one slow request (10 s, [TEL-B35](../specs/telemetry-export.spec.md)) and a short second one, never longer.

## Decision rationale

- C1 is met: every workflow is exported with no declaration and text goes to a local receiver the operator names.
- C2 is met: no `otlp` sink, no export. C3 is met with one stated exception in [SEC-B14](../specs/security.spec.md), limited to this sink, a level above `none` and a local receiver. C4 is met: failure, slowness and refusal change nothing. C5 is met: the specs name no workflow. C6 is met: the replaced record and the beside record gain a pointer line and nothing else.
- F1 and F4 are met by the levels and by `conventions` `both`. F2 is met by the local-receiver rule at configuration and at send time. F3 is met: names only, no vendor library. F5 is met by one table and a drift test. F6 is met in part: text also sits in the receiver, and never in the outbox, a log or a record.

## Consequences

- A person reads a thread in Phoenix with its units, attempts, sessions, checks, gates, pauses and answers; with `messages` they read each prompt and reply.
- The security spec carries a boundary with one exception, and a test plants a canary at each level.
- Harder: three specs and one table move together when the pinned conventions move.

## Risks

- A host name moves from a private to a public address after configuration. Limited by: the address check at every send and no redirect followed. Noticed by: the reason `moved` and a nonzero drop count in `stats --drops`.
- The operator's private network is not private. Limited by: `content` is `none` unless set and the operator declares private hosts themselves. Noticed by: the receiver's access log.
- Phoenix or the GenAI conventions rename an attribute. Limited by: the pinned `semconv` and the drift test. Noticed by: a receiver showing a blank kind or no text.
- A scrubber pattern misses a credential. Limited by: patterns are a floor and the receiver is local. Noticed by: the canary tests and a person reading the trace.

## Assumptions

- A1: Phoenix 15.10.0 or later reads `gen_ai.*` names but not every span kind. Check: send a fixture trace to a local Phoenix. If wrong: `conventions` `both` is unnecessary and is removed.
- A2: The defaults of `max_text_chars` and `max_wait_s` fit real runs. Check: measure the rendered prompts and flush times of ten runs. If wrong: the defaults change in the spec.
- A3: A private-range address is a receiver the operator controls. Check: ask the operator at first use in the guide. If wrong: the operator lists fewer hosts and sets `local_only`.

## Revisit when

The GenAI conventions are marked Stable in their repository.
A trace with text reaches a receiver that failed the local-receiver rule.
