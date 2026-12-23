# Hand-off: tel1

## Problem

Any workflow's runs are to be readable as OpenTelemetry traces in a trace browser such as Arize Phoenix, with prompt and reply text only when the operator allows it for a receiver on their own machine or private network. The design said "never with content", exported one trace per segment and had no stored export, no wall-time bound and no verb for drops. The task is documents only (route `discovery-only`): specs, one decision record, research, one guide section and one change note; no source file changes.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md` (TTM-B1 the one table, TEL-B14 the thread as one trace, TTM-B2, TEL-B15, TTM-B3, TEL-B16, TEL-B17, TEL-B18, TEL-B19, TEL-B20, TEL-B21, TEL-B22, TTM-B5, TEL-B23, TTM-B6, TTM-B7, TEL-B24, TEL-B2, TTM-B8), with `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B1)
- G2: `plugins/tempergraph/docs/specs/telemetry-content-levels.spec.md` (TEL-B3 moved here and reworded as the default level, TCL-B2, TCL-B3), with `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B49, TEL-B50)
- G3: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B6 rewritten, TEL-B41, TEL-B42, TEL-B43, TEL-B51)
- G4: `plugins/tempergraph/docs/specs/security.spec.md` (SEC-B14, SEC-AC12) and `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B5 narrowed to the default level, one Purpose clause)
- G5: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B47, TEL-B48) and `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md` (TTM-B10)
- G6: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B4 widened, TEL-B34, TEL-B44, TEL-B45, TEL-B46)
- G7: `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B38 now names the one-line command)
- G8: `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md` (TEL-B18 which executors give more and that the requests inside a session are not visible, TEL-B17, TTM-B11 the export is one way)
- G9: `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md` (F12 to F21, conclusions 2, 4, 6 to 9, three new open questions)
- G10: `plugins/tempergraph/docs/adr/trace-export-may-carry-text-to-the-operators-own-network.adr.md` (new; replaces the "never with content" record), with a pointer line in `plugins/tempergraph/docs/adr/telemetry-export-as-otel-genai-without-content.adr.md` and one in `plugins/tempergraph/docs/adr/own-observability-first-export-deferred.adr.md`
- G11: `plugins/tempergraph/docs/specs/telemetry-content-levels.spec.md` (TCL-B4, TCL-B5, TCL-B6, TCL-B7, TCL-B8) and `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B40 limited to attributes that are not text fields)
- G12: `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md` (TTM-B1 last column, TTM-B9 the `conventions` setting)
- G13: `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md` (TEL-B16 alias, declared and applied effort, dated model, prompt digest and workflow version on the session; TTM-B5 the brief and criteria digests)

## Uncertainties closed

- U1: Answered: criteria 1 and 2 of the task say the thread is the trace (`plugins/tempergraph/docs/tasks/tel1.triage.md`, criteria 1 and 2), and the run log is one log with numbered segments (`plugins/tempergraph/docs/specs/run-events.spec.md`, EVT-B2 lines 64-68 and EVT-B9 lines 58-62). A resumed thread is therefore one trace: TEL-B14 (one root, one `segment` child for each process), TEL-B1 (the same ids across processes and repeats), TEL-B12 (one hash for the thread) and TEL-B13 (a resumed segment continues the trace) are the old segment-per-trace rules reworded, as the task's assumption A2 says.
- U2: Assumed: `local_only` stays one boolean (default `true`) and the new `content` is a second setting; both use the one set of local receivers of TEL-B41, so a private endpoint passes at the default level, `local_only` `false` lifts the rule only at `content` `none`, and a level above `none` is refused for any other endpoint whatever `local_only` says (TEL-B6). If wrong: the default level would accept only loopback and a second set would be needed, so TEL-B6 and TEL-B41 split and the guide step 4 changes.
- U3: Answered: read in public sources on 2026-12-23 and recorded in `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md` (F12 to F19, F21): Phoenix needs `openinference.span.kind`, `input.value` and `output.value`, and from 15.10.0 converts GenAI names but names no span kind; the GenAI conventions are Development, have moved to their own repository, and state no size limit. The choice is both conventions under the setting `conventions`, default `genai` (TTM-B9, research conclusion 7).
- U4: Answered: the records hold each term. `plugins/tempergraph/docs/specs/run-events.spec.md` EVT-B12 (lines 84-89: `unit_entered` with visit and `entered_from`, session kinds, `check`, `judgement` with a status for each criterion, `reread`, `brief_digest` and `criteria_digest`), EVT-B16 (line 113: `prompt_digest`, `session_key`), EVT-B8 (line 54: segment, attempt), EVT-B13 (line 93: `pause`), EVT-B14 (line 101: `outcome`); `plugins/tempergraph/docs/specs/gate-and-human.spec.md` HUM-B19 (line 182: what an answer records); `plugins/tempergraph/docs/specs/observability-and-cost.spec.md` (lines 178 and 193: `agent_run` of kind `reader`). The thread as the trace is defined by TEL-B14; the spans for attempt, answer, outcome and criterion results are TTM-B3, TTM-B6, TTM-B7 and TTM-B5.
- U5: Assumed: no file tabulates what an older record lacks, so TTM-B10 states the rule and the kinds of value that may be absent (the alias, either effort, the dated model, a digest, text that retention removed), and the marker is the span attribute `tempergraph.missing`, a list of the attribute names the record lacked. If wrong: only the example list in TTM-B10 and the attribute name in the table row `missing` change.
- U6: Assumed: the verbs are `stats export <thread>` and `stats export --since <date>` (TEL-B47, TEL-B48) and `stats --drops` (TEL-B46), hosted by `stats`, which is already a reserved verb word (CLI-B2) and read-only except flush, sync and forget (`plugins/tempergraph/docs/specs/engine-cli.spec.md`, CLI-B8 line 135); a new verb word would also stop a request that starts with it. TEL-B47 writes nothing to the state root so CLI-B8 holds for it. If wrong: a different name changes TEL-B46 to TEL-B48 and the guide steps 5 and 6.
- U9: Answered: `.claude/rules/temperspec/spec.rule.md` (lines 98-100) caps a spec at 400 lines and 30,720 bytes and `plugins/tempergraph/engine/tests/test_spec_budget.py` enforces it; the base TEL held 285 lines and 21,029 bytes, so the new content did not fit one file. The split is by capability: TEL (delivery, local receiver, bound, drops, stored export, metrics), TTM (the one table and the trace's shape, with the moved ids TEL-B2 and TEL-B14 to TEL-B24) and TCL (levels, scrubbing, bound, where text may be kept).

## Changed documents

- `plugins/tempergraph/docs/specs/telemetry-export.spec.md`: rewritten; TEL-B1, TEL-B4, TEL-B6, TEL-B12, TEL-B13, TEL-B34, TEL-B38, TEL-B40 reworded; TEL-B41 to TEL-B51 new; TEL-B2 and TEL-B14 to TEL-B24 moved to the mapping spec; TEL-B3 moved to the content-levels spec; the canary criterion moved to TCL-AC1; the open question about the first backend removed because the owner named Phoenix
- `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md`: new (TTM; defines the moved TEL ids next to its own)
- `plugins/tempergraph/docs/specs/telemetry-content-levels.spec.md`: new (TCL)
- `plugins/tempergraph/docs/specs/security.spec.md`: SEC-B14, SEC-AC12 and two Depends on rows
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md`: CST-B5 narrowed to the default content level with a second scenario; one clause of the Purpose (edited outside a behaviour, because it said a sink never carries text)
- `plugins/tempergraph/docs/adr/trace-export-may-carry-text-to-the-operators-own-network.adr.md`: new, replaces the "never with content" record whole, stands beside the deferral record
- `plugins/tempergraph/docs/adr/telemetry-export-as-otel-genai-without-content.adr.md`: one pointer line under the title, nothing else
- `plugins/tempergraph/docs/adr/own-observability-first-export-deferred.adr.md`: one pointer line under the title, nothing else
- `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md`: extended with the Phoenix, OpenInference, content and licence findings, three conclusions rewritten, three open questions added
- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: one section, "Read a run as a trace"
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`: one note, E0.13.0-10 (next free id at the base), a data file the task names
- `plugins/tempergraph/docs/specs/README.md`, `plugins/tempergraph/docs/adr/README.md`, `plugins/tempergraph/docs/research/README.md`: index lines edited by hand, because this step has no shell to run a generator

## Decisions

- The owner's two decisions of 2026-12-23 (support the export for every workflow; allow prompt and reply text to a local receiver the operator names) are the ground of the decision record and are not open; the triage note lists no owner decision (`Owner decisions: None`), so none was asked and none took a default.
- The new record replaces `telemetry-export-as-otel-genai-without-content` whole and, with its pointer line, stands beside the accepted `own-observability-first-export-deferred`, which keeps what it decided for the first release and gains only a pointer line. The only spec that named the replaced record, TEL, now names the new one.
- Content levels are `none` (default), `messages` and `tools`; a level above `none` is accepted only for a local receiver (loopback, private ranges, the carrier-grade range, hosts the operator lists), checked at configuration and at every send, with no redirect followed.
- The OpenInference names are carried under the setting `conventions`: `genai` by default, `both` for Phoenix.
- The leads of the record-pair check that name `own-observability-first-export-deferred` (two other records name it with no pointer line each way) predate this run; the task lets that record gain one pointer paragraph and nothing else, so no pointer line was added to them.
- Parameters and defaults: `content` `none`, `private_hosts` empty, `local_only` `true`, `conventions` `genai`, `max_text_chars` 16 000, `max_wait_s` 15; the one sentence of why for each is in the decision record.

## Architectural behaviours

- EWB-B2: met. The new and changed specs name no workflow package and no identifier a package declares; examples use `a` and `b`, and the executor names are the engine's own.
- EWB-B6: met. Every workflow is exported by one mechanism with no declaration by its author (TEL-B7 off without a sink, TTM-B1 one table for all).

## Inferred behaviours

- TEL-B43: no redirect is followed; the claim that text goes only to a local receiver (SEC-B14) would fail through a redirect, so it follows from TEL-B42 and SEC-B14 and from no criterion.
- TEL-B50 and TEL-B51: a refusal for a setting outside its set and the closed set of reason words; criterion 3 asks for "a closed reason word" and TEL-B5 and TEL-B38 already refuse and record in the same way.
- TCL-B7 and TCL-B8: unsent spans reach the outbox without text, and no log, record or error holds exported text; they follow from criterion 8 ("it appears there and nowhere else") and TEL-B10, which does the same for header values.
- TTM-B3 and TTM-B8: the attempt span and the order of its children; read in `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B8, EVT-B12) and from criterion 2, which names attempts and their order and nesting.
- TTM-B2: the segment span's attributes; carried over from the old TEL-B14 (exit code and exit reason) with the drop count of TEL-B34.

## Open questions

- Should `conventions` default to `both`, so that Phoenix needs no extra setting? Options: a) `genai`; b) `both`. Until answered: `genai`.
- Should the stored export live under a verb of its own (for example `trace`) and not under `stats`? Options: a) `stats export`; b) a new verb word, which would also stop a request that starts with that word (CLI-B2). Until answered: `stats export`.

## Left to the plan

- U7: the numbers. `max_text_chars` 16 000 and `max_wait_s` 15 are guesses chosen against the 4 MiB default message size of a gRPC receiver and the 10 s request timeout; measure ten real runs (rendered prompt sizes, flush times) and change the spec if a number does not fit. The queue of 2 048 spans and the 10 s timeout are unchanged.
- U8: how a send-time check is made: resolving the host for each request, every address of a name having to be local, an IPv4-mapped IPv6 address read as its IPv4 address, and a host in `private_hosts` skipping the check. The spec states the closed reason words (TEL-B51).
- U10: the metric behaviours TEL-B25 to TEL-B31 and the resource behaviours TEL-B32 and TEL-B33 are unchanged; metrics and bringing a person's notes made in the trace browser back as evidence about a judge are named as later work and not designed here.
- How one trace is made across processes: deterministic trace and span ids from the thread hash and the sink's key, the `thread` span sent again at the end of each segment with its end moved, and what a receiver does with a repeated span id (A1 and A2 of the decision record).
- Record fields the table needs that no reading session found: the effort a session ran with and the dated model id; add them to the session records in the first slice, and until then TTM-B10 names them as missing.
- The `answer` span's link to the gate that paused: a link across segments, written when the resumed process starts.
- Cases no criterion asks for: `stats export` of a paused or running thread (the thread span ends where the latest segment ends, TEL-B14); of a window with no threads; with no `otlp` sink (exit 2 naming it); two `stats export` calls at once or beside a live export (same ids); a `content` level lowered after text was sent (not recallable; the guide may say so); two `otlp` sinks on one run.
- Build list (criterion 11). Source places: `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (accept kind `otlp`, the new settings), a new exporter module beside it as an in-process observer (`plugins/tempergraph/docs/specs/run-events.spec.md`, line 224), `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (`stats export`, `stats --drops`), `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` (the local-receiver refusal and the missing-extra warning), `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (reuse `scrub` and `head_tail`), `plugins/tempergraph/engine/pyproject.toml` (the `otel` extra), `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (session records for effort and dated model). Optional libraries, each Apache-2.0 at 1.46.2 (research F21): `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http`, `opentelemetry-exporter-otlp-proto-grpc`; Phoenix is a receiver the operator runs under the Elastic License 2.0 and is no dependency. Tests: one for each criterion of TTM, TCL and TEL (an in-memory exporter, a drift test over the table, a stub receiver on loopback, the three canary tests of criterion 8, preflight tests for each range, an outbox test, a wall-time test). Slices in order: 1 traces without content (TTM, TEL delivery); 2 content levels and the local-receiver rule (TCL, TEL-B6, TEL-B41 to TEL-B43, SEC-B14); 3 export of stored threads and `stats --drops` (TEL-B46 to TEL-B48, TTM-B10).

## Reach

- `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (lines 84-112, 441-446): refuses kind `otlp` today and delivers outboxes; read in this step (lines 84-112).
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 11-58): `scrub`, `head_tail` and the fixed words; read in this step.
- `plugins/tempergraph/engine/src/tempergraph/executors/preflight.py` (lines 79-190) and `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 764-828): where preflight runs; as a reading session read them, not read again here.
- `plugins/tempergraph/engine/src/tempergraph/observe/report.py` (lines 101-165, line 20), `plugins/tempergraph/engine/src/tempergraph/audit/history.py` (lines 243-284), `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 341-410) and `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` (lines 26-29): each reads the same records and holds its own copy of the session kinds; the stored export would be a fourth reader; as a reading session read them.
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 512-516, 858-872, 2483-2484): where `attempt_start`, the step record and the re-read session are written; as a reading session read them.

## Reading list

- `plugins/tempergraph/docs/specs/telemetry-trace-mapping.spec.md` (TTM-B1 table, TEL-B14 to TEL-B24, TTM-B2 to TTM-B11): the names and shape the exporter must produce
- `plugins/tempergraph/docs/specs/telemetry-content-levels.spec.md` (TEL-B3, TCL-B2 to TCL-B8): levels, scrubbing, bound, outbox
- `plugins/tempergraph/docs/specs/telemetry-export.spec.md` (TEL-B1, TEL-B4, TEL-B6, TEL-B12, TEL-B13, TEL-B41 to TEL-B51): delivery, local receiver, bound, drops, stored export
- `plugins/tempergraph/docs/specs/security.spec.md` (SEC-B14, SEC-B8, SEC-B2, SEC-AC12): the stated exception and the canary tests
- `plugins/tempergraph/docs/specs/central-run-stats.spec.md` (CST-B5, CST-B10, CST-B12, CST-B14): sinks, outbox and the `stats` verb the new options join
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B8, EVT-B12, EVT-B13, EVT-B14, EVT-B16, EVT-B17): the records every span reads
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B1, LOS-B2, LOS-B16, LOS-B17): what a stored thread still holds
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B2, CLI-B8): reserved verb words and the read-only list that `stats export` must fit
- `plugins/tempergraph/docs/adr/trace-export-may-carry-text-to-the-operators-own-network.adr.md` (Decision, Assumptions): the parameters, their defaults and why
- `plugins/tempergraph/docs/research/opentelemetry-genai-conventions.rsrch.md` (F12 to F21, open questions): the facts the mapping rests on
- `plugins/tempergraph/engine/src/tempergraph/observe/sinks.py` (lines 84-112): where the `otlp` kind is refused and sink settings are read
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (lines 11-58): the scrubber and the cutter the text rules reuse
- `plugins/tempergraph/docs/guides/running-workflows.guide.md` (section "Read a run as a trace"): the steps a person follows; keep it true when the build lands
