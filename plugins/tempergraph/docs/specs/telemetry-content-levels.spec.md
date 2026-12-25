# Telemetry content levels

## Purpose

What run text an `otlp` sink may carry beyond metadata, and how that text is cleaned, bounded and kept to one place. A sink's `content` is `none` by default and carries no text; `messages` adds each session's rendered prompt and final reply; `tools` adds the arguments and results of tool calls. A level above `none` goes only to a local receiver, which [TEL-B6](telemetry-export.spec.md) enforces. Text passes the scrubber, a credential-shaped value never leaves at any level, a text field is cut at a stated bound with a marker, and no text is written anywhere but to the receiver ([ADR `trace-export-may-carry-text-to-the-operators-own-network`](../adr/trace-export-may-carry-text-to-the-operators-own-network.adr.md)).

## Depends on

- `telemetry-export.spec.md`: the sink, its endpoint, the local-receiver rule (TEL-B6, TEL-B41) and the outbox (TEL-B36)
- `telemetry-trace-mapping.spec.md`: the rows that carry a level (TTM-B1)
- `security.spec.md`: the canary (SEC-B2), the scrubber (SEC-B8) and the stated exception (SEC-B14)
- `run-events.spec.md`: the activity journal (EVT-B17)

## Does not own

- What a local receiver is and when an endpoint is refused: `telemetry-export.spec.md`
- The names of the attributes that carry text: `telemetry-trace-mapping.spec.md`
- The scrubber's patterns: `security.spec.md`

## Behaviours

### TCL-B2 Messages

WHEN a sink sets `content` to `messages` THE exporter SHALL carry on each `session` span the rendered prompt and the final reply of the session (rows `prompt` and `reply` of [TTM-B1](telemetry-trace-mapping.spec.md)), and no tool argument or result, and no request, feedback or file except inside that prompt or reply.

- GIVEN `messages` and a receiver on loopback WHEN a run is exported THEN the receiver holds each session's prompt and reply
- GIVEN the same run WHEN a `tool` span is read THEN it holds no argument and no result

### TEL-B3 The default carries no text

WHEN an `otlp` sink leaves `content` at its default `none` THE exporter SHALL put no text of a prompt, a reply, a tool argument or result, a request, feedback or a file in any span, event, metric or resource attribute it sends, or in any outbox entry, log line, record or error text it writes.

- GIVEN the canary of [SEC-B2](security.spec.md) planted in the request, a prompt, a reply and a tool result WHEN a run is exported with `content` unset THEN no exported byte holds it
- GIVEN the same run WHEN a tool span is read THEN it holds the tool's name and no argument or result
- GIVEN a canary in every field of every record the exporter reads WHEN the run is exported with `content` unset THEN no exported byte holds it: a value that is no declared name and no closed word is sent as the fixed word `withheld`, and a decision is sent as its keyword (`answer`, `event`), or as `back:<unit>` or `rewind:<unit>` of a unit the thread holds, and as nothing after a colon

### TCL-B3 Tools

WHEN a sink sets `content` to `tools` THE exporter SHALL carry what `messages` carries and, on each `tool` span, the call's arguments and result exactly as the activity journal and the session log hold them ([EVT-B17](run-events.spec.md)), and no more than they hold.

- GIVEN `tools` and a tool input that the journal holds clipped WHEN the run is exported THEN the `tool` span holds the clipped input
- GIVEN `tools` WHEN a run is exported THEN each `tool` span holds its call's arguments and result

### TCL-B4 Text is scrubbed

WHEN text is exported at a level above `none` THE exporter SHALL pass it through the scrubber of [SEC-B8](security.spec.md) before it leaves, and send the scrubber's fixed word in its place when the scrubber raises.

- GIVEN a reply holding a token that matches an API key pattern WHEN it is exported at `messages` THEN the receiver holds the scrubber's replacement and not the token
- GIVEN a scrubber that raises WHEN a prompt is exported THEN the receiver holds the fixed word and the run's exit code is unchanged

### TCL-B5 A credential-shaped value never leaves

WHEN any attribute value of a span, event or resource holds a credential-shaped value THE exporter SHALL replace that value with the scrubber's replacement, at every level including `none`.

- GIVEN a credential-shaped value in a tool argument WHEN a run is exported at `tools` THEN the receiver holds the replacement
- GIVEN a credential-shaped value in an alias or a unit name WHEN a run is exported at `none` THEN the receiver holds the replacement

### TCL-B6 A text field is cut at a bound

WHEN a text field is longer than the sink's `max_text_chars`, default 16 000 characters, THE exporter SHALL send its first and last parts, no more than `max_text_chars` characters in all, with a marker between them that gives the number of characters left out.

- GIVEN a prompt of 20 000 characters and the default WHEN it is exported at `messages` THEN the receiver holds at most 16 000 characters, a marker among them that gives the number left out
- GIVEN a prompt of 15 000 characters WHEN it is exported THEN the receiver holds all of it and no marker

### TCL-B7 Unsent text is not written to the outbox

WHEN spans that carry text could not be sent THE exporter SHALL write them to the sink's outbox ([TEL-B36](telemetry-export.spec.md)) without the text and name the removed attributes in their `missing` attribute.

- GIVEN `tools` and a receiver that refuses connections WHEN a run ends THEN the outbox holds the run's spans, none with a prompt, a reply, an argument or a result, each listing what was removed

### TCL-B8 Text is in no log, record or error

WHEN the exporter writes a log line, a record or an error text THE engine SHALL put no exported text in it.

- GIVEN `tools` and a receiver that rejects every request WHEN a run is exported THEN no log, record or error text holds the canary

## Acceptance criteria

- TCL-AC1 (TEL-B3): With `content` unset a canary planted in the request, a prompt, a reply and a tool result of a fixture run is in no exported byte, no outbox entry and no log, record or error text the exporter writes
- TCL-AC2 (TCL-B2, TCL-B3): With `content` `messages` and then `tools` against a stub receiver on loopback, a local receiver as [TEL-B41](telemetry-export.spec.md) says, a canary planted in a prompt, a reply and a tool result reaches the receiver exactly at the level that carries it
- TCL-AC3 (TCL-B4, TCL-B5): A credential-shaped value planted in an alias reaches the receiver replaced; the reply, the tool argument and a scrubber that raises belong to the text levels, which are not built yet
- TCL-AC4 (TCL-B6): A text field of 20 000 characters reaches the receiver as at most 16 000 characters with the marker that gives the count left out, and one of 15 000 arrives whole
- TCL-AC5 (TCL-B7, TCL-B8): After a run at `tools` against a receiver that refuses connections, the outbox rows, every log, every record and every error text hold no canary

## Open questions

- Not built yet: the levels `messages` and `tools` and what goes with them (TCL-B2 to TCL-B4, TCL-B6 to TCL-B8, TCL-AC2, TCL-AC4, TCL-AC5, and TCL-AC3 beyond the alias); a sink that asks for one is refused with `not_in_release` ([TEL-B54](telemetry-export.spec.md)). Owner: engine owner.
