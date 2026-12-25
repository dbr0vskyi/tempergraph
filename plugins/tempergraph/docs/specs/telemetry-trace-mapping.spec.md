# Telemetry trace mapping

## Purpose

What the trace of a run shows and the one table of names it uses: the thread as one trace, and in it the segments, unit visits, attempts, sessions, tool calls, checks, gates, pauses, answers and outcome in the order and nesting they ran, so a person can read the run in a trace browser. The table gives each part its OpenTelemetry GenAI name under the one pinned version, and the OpenInference names that Phoenix reads for a span's kind, input and output; it is the only place a name lives, and a drift test holds the export to it ([ADR `trace-export-may-carry-text-to-the-operators-own-network`](../adr/trace-export-may-carry-text-to-the-operators-own-network.adr.md), [research `opentelemetry-genai-conventions`](../research/opentelemetry-genai-conventions.rsrch.md)). It also says what a trace cannot show. Behaviours moved here from [TEL](telemetry-export.spec.md) keep their ids.

## Depends on

- `telemetry-export.spec.md`: the sink and the pinned `semconv` (TEL-B5)
- `run-events.spec.md`: the records a span reads (EVT-B12, EVT-B14, EVT-B17)
- `observability-and-cost.spec.md`: estimated and reported cost

## Does not own

- Sending, timeouts, drops and the outbox: `telemetry-export.spec.md`
- The export of stored threads: `telemetry-stored-export.spec.md`
- Metrics and resource attributes: `telemetry-export.spec.md`
- Which rows marked with a level are sent, to whom, scrubbed and cut: `telemetry-content-levels.spec.md`

## Behaviours

### TTM-B1 One table of names

WHEN a run is exported THE exporter SHALL name every span, event and span attribute of its trace as the table of this behaviour names it and by no other name, the GenAI names being those of the version that [TEL-B5](telemetry-export.spec.md) pins.

| Row | Span or event | Kind | Attributes | Level | With `conventions` `both` |
|---|---|---|---|---|---|
| `thread` | `invoke_workflow {workflow}` | INTERNAL | `gen_ai.operation.name`, `gen_ai.workflow.name`, `tempergraph.thread_hash`, `tempergraph.workflow.version`, `tempergraph.origin` | - | `openinference.span.kind` CHAIN |
| `segment` | `segment {n}` | INTERNAL | `tempergraph.segment`, `tempergraph.exit_code`, `tempergraph.exit_reason`, `tempergraph.spans_dropped` | - | `openinference.span.kind` CHAIN |
| `unit` | `unit {name}` | INTERNAL | `tempergraph.unit`, `tempergraph.visit`, `tempergraph.entered_from` | - | `openinference.span.kind` CHAIN |
| `attempt` | `attempt {n}` | INTERNAL | `tempergraph.attempt` | - | `openinference.span.kind` CHAIN |
| `session` | `invoke_agent {kind}` | INTERNAL | `gen_ai.operation.name`, `gen_ai.agent.name` (`{workflow}.{unit}.{kind}`), `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens`, `gen_ai.usage.cache_creation.input_tokens`, `tempergraph.alias`, `tempergraph.effort.declared`, `tempergraph.effort.applied`, `tempergraph.executor`, `tempergraph.cli_version`, `tempergraph.cost.estimated_usd`, `tempergraph.cost.reported_usd`, `tempergraph.prompt_digest`, `tempergraph.workflow.version`, `tempergraph.outcome`, `tempergraph.brief_digest`, `tempergraph.criteria_digest` | - | `openinference.span.kind` AGENT, `llm.model_name`, `llm.provider`, `llm.token_count.prompt`, `llm.token_count.completion` |
| `request` | `chat {model}` | CLIENT | `gen_ai.operation.name`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.response.finish_reasons` | - | `openinference.span.kind` LLM, `llm.model_name`, `llm.token_count.prompt`, `llm.token_count.completion` |
| `tool` | `execute_tool {name}` | INTERNAL | `gen_ai.operation.name`, `gen_ai.tool.name`, `tempergraph.tool.capability`, `tempergraph.tool.ok` | - | `openinference.span.kind` TOOL, `tool.name` |
| `check` | `check {unit}` | INTERNAL | `tempergraph.check.result`, `tempergraph.check.environmental`, `tempergraph.check.failed` | - | `openinference.span.kind` EVALUATOR |
| `gate` | `gate {unit}` | INTERNAL | `tempergraph.verdict`, `tempergraph.route_target`, `tempergraph.criteria.met`, `tempergraph.criteria.total` | - | `openinference.span.kind` EVALUATOR |
| `verdict` | event `gen_ai.evaluation.result` on `gate` | - | `gen_ai.evaluation.score.value`, `gen_ai.evaluation.score.label` | - | none |
| `criterion` | event `gen_ai.evaluation.result` on a judge `session` | - | `gen_ai.evaluation.name`, `gen_ai.evaluation.score.label` | - | none |
| `pause` | event `tempergraph.pause` on `segment` | - | `tempergraph.pause.kind`, `tempergraph.decisions` | - | none |
| `answer` | `answer {unit}` | INTERNAL | `tempergraph.decision`, `tempergraph.wait_s`, and a link to the `gate` that paused | - | `openinference.span.kind` CHAIN |
| `outcome` | event `tempergraph.outcome` on `thread` | - | `tempergraph.outcome.verdict`, `tempergraph.criteria.met`, `tempergraph.criteria.total` | - | none |
| `missing` | attribute on any span | - | `tempergraph.missing` | - | none |
| `prompt` | attribute on `session` | - | `gen_ai.input.messages` | messages | `input.value`, `input.mime_type` |
| `reply` | attribute on `session` | - | `gen_ai.output.messages` | messages | `output.value`, `output.mime_type` |
| `arguments` | attribute on `tool` | - | `gen_ai.tool.call.arguments` | tools | `input.value`, `input.mime_type` |
| `result` | attribute on `tool` | - | `gen_ai.tool.call.result` | tools | `output.value`, `output.mime_type` |

- GIVEN a fixture run that made one tool call WHEN it is exported THEN every span, event and attribute the receiver holds is a name of the table and every row the run's records can fill is held
- GIVEN a sink at the default `content` WHEN a run is exported THEN no row marked `messages` or `tools` is held
- GIVEN the pinned `semconv` WHEN the table is read THEN each GenAI name in it is a name of that version

### TEL-B14 A thread is one trace

WHEN a thread is exported THE exporter SHALL send one trace for it, whose root is the `thread` row and whose children are one `segment` row for each process that started or resumed it, however many times the thread paused.

- GIVEN a thread that paused once and was resumed WHEN both segments are exported THEN the receiver holds one trace with one `thread` span and two `segment` spans
- GIVEN a thread that never paused WHEN it is exported THEN the receiver holds one trace with one `segment` span
- GIVEN a thread whose first segment is exported WHEN its second segment is exported afterwards THEN the `thread` span ends where the second segment ends

### TTM-B2 Segment span

WHEN a segment is exported THE exporter SHALL send its `segment` row with the segment's number, its exit code, its exit reason and the number of spans dropped for it ([EVT-B12](run-events.spec.md)).

- GIVEN the second segment of a thread, ended with exit code 0 WHEN it is exported THEN its `segment` span holds number 1 and exit code 0

### TEL-B15 Unit span

WHEN a unit visit is exported THE exporter SHALL send its `unit` row as a child of its segment, with the unit's name, the visit's number and where the visit was entered from.

- GIVEN the second visit of unit `b`, entered by a trip back from unit `a` WHEN it is exported THEN its `unit` span is for unit `b`, visit 2, entered from `back:a`

### TTM-B3 Attempt span

WHEN an attempt of a unit visit is exported THE exporter SHALL send its `attempt` row as a child of the visit's `unit` span, holding as its children the attempt's sessions, check and gate in the order they ran.

- GIVEN a visit whose first attempt was retried once WHEN it is exported THEN its `unit` span holds two `attempt` spans, the second starting after the first ends
- GIVEN an attempt with a step, a check, a judge and a gate WHEN it is exported THEN its `attempt` span holds them in that order

### TEL-B16 Session span

WHEN a session of any kind is exported THE exporter SHALL send its `session` row as a child of its attempt, named by the session's kind, with its agent name, provider, requested and dated model, token counts, executor, CLI version, estimated cost, reported cost only when the executor reported one, alias, declared and applied effort, prompt digest, workflow version and outcome.

- GIVEN the judge session of unit `b` in workflow `a` on `claude` WHEN it is exported THEN its `session` span is named by kind `judge`, with agent name `a.b.judge` and executor `claude`
- GIVEN an attempt whose judge ran a re-read and whose gate had a reader WHEN it is exported THEN its `attempt` span holds a `session` of kind `judge_reread` and one of kind `reader`

### TEL-B17 Model request span

WHEN a model request of a `messages-api` session is exported THE exporter SHALL send its `request` row as a child of the session, with its token counts and finish reasons.

- GIVEN a `messages-api` step session that made two model requests WHEN it is exported THEN the session holds two `request` spans of kind CLIENT

### TEL-B18 An agent session is one span

WHEN a session on `claude`, `agent-sdk` or `antigravity` is exported THE exporter SHALL send it as one `session` span with a `tool` span for each tool call and no `request` span, so the requests inside the session are not visible.

- GIVEN a `claude` step session that made 12 model requests WHEN it is exported THEN the trace holds one `session` span for it and no `request` span
- GIVEN a `messages-api` session WHEN it is exported THEN each of its model requests has a `request` span, and no other executor gives that detail

### TEL-B19 Tool span

WHEN a tool call is exported THE exporter SHALL send its `tool` row as a child of its session, with the tool's name, its capability, whether it succeeded and the times it started and ended as the activity journal holds them ([EVT-B17](run-events.spec.md)), and no argument or result unless the sink's level carries them.

- GIVEN a shell call that succeeded and took 3 s WHEN it is exported THEN its `tool` span has capability `shell`, success true, a duration of 3 s and holds neither the command nor its output at the default `content`

### TEL-B20 Check span

WHEN a check is exported THE exporter SHALL send its `check` row as a child of its attempt, with the check's result, whether it was environmental and the ids of the criteria it failed.

- GIVEN a check that fails because a tool is missing on the machine WHEN it is exported THEN its `check` span has result `FAIL` and environmental true
- GIVEN a check that failed two criteria WHEN it is exported THEN its `check` span lists those two ids

### TEL-B21 Gate span

WHEN a gate is exported THE exporter SHALL send its `gate` row as a child of its attempt, with the verdict, the unit the run was routed to, and the criteria met and in total.

- GIVEN a gate that derived `PROCEED` with 4 of 4 criteria met and routed to unit `b` WHEN it is exported THEN its `gate` span has verdict `PROCEED`, route target `b`, met 4 and total 4

### TEL-B22 Gate evaluation event

WHEN a gate is exported THE exporter SHALL add to its span one `verdict` event with the judge's confidence as the score and the verdict as the label.

- GIVEN a gate whose judge reported confidence 0.85 and whose verdict is `RETRY` WHEN it is exported THEN its span holds one `verdict` event with score 0.85 and label `RETRY`

### TTM-B5 Criterion results

WHEN a judgement is exported THE exporter SHALL add to the judge's `session` span one `criterion` event for each criterion the judgement lists, with the criterion's id and status, and set the span's brief digest and criteria digest.

- GIVEN a judgement of 4 criteria, 3 met WHEN it is exported THEN the judge's span holds 4 `criterion` events, 3 with the label for met
- GIVEN a judge that re-read two criteria WHEN it is exported THEN the re-read session holds one `criterion` event for each of those two

### TEL-B23 Pause event

WHEN a run pauses THE exporter SHALL add the `pause` event to its `segment` span, with the pause kind and the decisions that answer it.

- GIVEN a run that pauses at a gate for a person WHEN its segment is exported THEN the `segment` span holds one `pause` event with the pause kind and the decision words

### TTM-B6 Answer span

WHEN a resume that carries a decision is exported THE exporter SHALL send an `answer` row as the first child of the resumed segment, linked to the `gate` that paused, with the decision word and the seconds the run waited.

- GIVEN a pause answered 600 s later by the decision `retry` WHEN the resumed segment is exported THEN its first child is an `answer` span with decision `retry` and wait 600, linked to the gate that paused
- GIVEN a run paused by `--pause-before` and resumed with `--decision proceed`, which writes no `human` record WHEN the resumed segment is exported THEN its first child is an `answer` span with decision `proceed` and the seconds the run waited, and with `--decision stop` followed by a resume the span says `stop`

### TTM-B7 Outcome event

WHEN the outcome gate of a thread was reached ([EVT-B14](run-events.spec.md)) THE exporter SHALL add the `outcome` event to the `thread` span, with the outcome's verdict and the criteria met and in total.

- GIVEN a thread that reached the outcome gate with 5 of 6 criteria met WHEN it is exported THEN its `thread` span holds one `outcome` event with met 5 and total 6
- GIVEN a thread that never reached the outcome gate WHEN it is exported THEN its `thread` span holds no `outcome` event

### TEL-B24 Provider names

WHEN a session is exported THE exporter SHALL set its provider to `anthropic` for `claude`, `agent-sdk` and `messages-api`, to the cloud provider's name when the executor's binding routes through one, and to `gcp.gemini` for `antigravity`.

- GIVEN an `antigravity` session WHEN it is exported THEN its provider is `gcp.gemini`
- GIVEN a `messages-api` session whose binding routes through a cloud provider WHEN it is exported THEN its provider is that provider's name

### TEL-B2 Mixed executors

WHEN a run mixes executors THE exporter SHALL describe each session by its own executor: its provider, its estimated cost, and its reported cost only when that executor reported a cost ([OBS](observability-and-cost.spec.md)).

- GIVEN a step on `antigravity` and its judge on `claude` WHEN exported THEN the step's span has provider `gcp.gemini`, an estimated cost and no reported cost, and the judge's span has both costs

### TTM-B8 Real order and nesting

WHEN a thread is exported THE exporter SHALL give each span the start and end of what it covers and the parent the table's rows give it, so that the receiver shows the thread in the order it ran. A record belongs to the session of its own segment: a session whose process was killed keeps no figure of the session a resume starts again under the same key.

- GIVEN two units that ran one after the other WHEN exported THEN the second `unit` span starts after the first ends
- GIVEN a session that made two tool calls WHEN exported THEN its two `tool` spans lie inside the session's start and end

### TTM-B9 The conventions setting

WHEN a sink sets `conventions` THE exporter SHALL put the names of the table's last column on a span if and only if the value is `both`, the default being `genai`.

- GIVEN `conventions` unset WHEN a run is exported THEN no span holds an `openinference.span.kind`
- GIVEN `conventions` `both` WHEN a run is exported THEN each `session` span holds `openinference.span.kind` AGENT and each `tool` span holds TOOL

### TTM-B10 Missing values are named

WHEN a stored record lacks a value the table gives a span, as an older record may lack the alias, either effort, the dated model, a digest or text that retention removed, THE exporter SHALL leave the attribute out and list its name in the span's `missing` attribute.

- GIVEN a stored session with no prompt digest WHEN it is exported THEN its span has no prompt digest and lists it in `missing`
- GIVEN a stored session that holds every value WHEN it is exported THEN its span has no `missing` attribute

### TTM-B11 The export is one way

WHEN a trace is changed or deleted in a receiver THE engine SHALL leave every run record, status and verdict as it was, and read nothing back from a receiver.

- GIVEN a thread whose trace was deleted in the receiver WHEN `status` runs for it THEN its status is the one its records give

## Acceptance criteria

- TTM-AC1 (TTM-B1, TTM-B9): A drift test compares every span, event and attribute name of the table with the names a fixture run exports at each `conventions` value, and fails when either side holds a name the other lacks
- TTM-AC2 (TEL-B14, TTM-B2, TEL-B15, TTM-B3, TTM-B8): An in-memory exporter test over a fixture thread that paused once reproduces one trace with its segments, unit visits and attempts in their order and nesting
- TTM-AC3 (TEL-B16, TEL-B17, TEL-B18, TEL-B19, TEL-B24, TEL-B2): An in-memory exporter test over a fixture run on each executor reproduces the `session`, `request` and `tool` spans and the provider and cost attributes these behaviours name
- TTM-AC4 (TEL-B20, TEL-B21, TEL-B22, TTM-B5): An in-memory exporter test reproduces the `check`, `gate`, `verdict` and one `criterion` event for each criterion of a fixture judgement
- TTM-AC5 (TEL-B23, TTM-B6, TTM-B7): An in-memory exporter test over a fixture thread paused and answered reproduces the `pause` event, the `answer` span with its link and the `outcome` event
- TTM-AC6 (TTM-B10): A fixture stored session with no prompt digest exports a span without it that lists it in `missing`
- TTM-AC7 (TTM-B11): A receiver that deletes a trace leaves the thread's status and records as they were

## Open questions

- Not built yet: no executor of this release records its model requests, so a run's trace holds no `request` span (TEL-B17). Owner: engine owner.
