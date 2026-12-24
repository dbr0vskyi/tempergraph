"""The one table of names of a trace (TTM-B1): no span, event or attribute name is written anywhere else.

`ROWS` is the table as data. A row marked with a `level` belongs to the text levels, which this release does not send.
"""

from __future__ import annotations

from dataclasses import dataclass

from tempergraph.observe.telemetry.config import SEMCONV as SEMCONV  # the pinned version of the GenAI names

# resource attributes (TEL-B32, TEL-B33); the table of TTM-B1 is of spans and events only
SERVICE_NAME = "service.name"
SERVICE_VERSION = "service.version"
MACHINE_ID = "tempergraph.machine_id"
SEMCONV_USED = "tempergraph.semconv"
USER = "tempergraph.user"
REPO_ID = "tempergraph.repo_id"

# GenAI names
OPERATION = "gen_ai.operation.name"
WORKFLOW_NAME = "gen_ai.workflow.name"
AGENT_NAME = "gen_ai.agent.name"
PROVIDER = "gen_ai.provider.name"
REQUEST_MODEL = "gen_ai.request.model"
RESPONSE_MODEL = "gen_ai.response.model"
INPUT_TOKENS = "gen_ai.usage.input_tokens"
OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
CACHE_READ_TOKENS = "gen_ai.usage.cache_read.input_tokens"
CACHE_WRITE_TOKENS = "gen_ai.usage.cache_creation.input_tokens"
FINISH_REASONS = "gen_ai.response.finish_reasons"
TOOL_NAME = "gen_ai.tool.name"
SCORE_VALUE = "gen_ai.evaluation.score.value"
SCORE_LABEL = "gen_ai.evaluation.score.label"
EVALUATION_NAME = "gen_ai.evaluation.name"
INPUT_MESSAGES = "gen_ai.input.messages"
OUTPUT_MESSAGES = "gen_ai.output.messages"
TOOL_ARGUMENTS = "gen_ai.tool.call.arguments"
TOOL_RESULT = "gen_ai.tool.call.result"

# the engine's own names
THREAD_HASH = "tempergraph.thread_hash"
WORKFLOW_VERSION = "tempergraph.workflow.version"
ORIGIN = "tempergraph.origin"
SEGMENT = "tempergraph.segment"
EXIT_CODE = "tempergraph.exit_code"
EXIT_REASON = "tempergraph.exit_reason"
SPANS_DROPPED = "tempergraph.spans_dropped"
UNIT = "tempergraph.unit"
VISIT = "tempergraph.visit"
ENTERED_FROM = "tempergraph.entered_from"
ATTEMPT = "tempergraph.attempt"
ALIAS = "tempergraph.alias"
EFFORT_DECLARED = "tempergraph.effort.declared"
EFFORT_APPLIED = "tempergraph.effort.applied"
EXECUTOR = "tempergraph.executor"
CLI_VERSION = "tempergraph.cli_version"
COST_ESTIMATED = "tempergraph.cost.estimated_usd"
COST_REPORTED = "tempergraph.cost.reported_usd"
PROMPT_DIGEST = "tempergraph.prompt_digest"
OUTCOME = "tempergraph.outcome"
BRIEF_DIGEST = "tempergraph.brief_digest"
CRITERIA_DIGEST = "tempergraph.criteria_digest"
CAPABILITY = "tempergraph.tool.capability"
TOOL_OK = "tempergraph.tool.ok"
CHECK_RESULT = "tempergraph.check.result"
CHECK_ENVIRONMENTAL = "tempergraph.check.environmental"
CHECK_FAILED = "tempergraph.check.failed"
VERDICT = "tempergraph.verdict"
ROUTE_TARGET = "tempergraph.route_target"
MET = "tempergraph.criteria.met"
TOTAL = "tempergraph.criteria.total"
PAUSE_KIND = "tempergraph.pause.kind"
DECISIONS = "tempergraph.decisions"
DECISION = "tempergraph.decision"
WAIT_S = "tempergraph.wait_s"
OUTCOME_VERDICT = "tempergraph.outcome.verdict"
MISSING = "tempergraph.missing"

# OpenInference names, sent only with `conventions` `both` (TTM-B9)
OI_KIND = "openinference.span.kind"
OI_MODEL = "llm.model_name"
OI_PROVIDER = "llm.provider"
OI_PROMPT_TOKENS = "llm.token_count.prompt"
OI_COMPLETION_TOKENS = "llm.token_count.completion"
OI_TOOL_NAME = "tool.name"
OI_INPUT = "input.value"
OI_INPUT_TYPE = "input.mime_type"
OI_OUTPUT = "output.value"
OI_OUTPUT_TYPE = "output.mime_type"

# event names
EVALUATION_EVENT = "gen_ai.evaluation.result"
PAUSE_EVENT = "tempergraph.pause"
OUTCOME_EVENT = "tempergraph.outcome"


@dataclass(frozen=True, kw_only=True)
class Row:
    """One row of the table: the span's name with its placeholders, or the event's name, and its attributes."""

    name: str = ""  # empty for a row that is attributes on another span
    kind: str = "INTERNAL"
    event: bool = False
    operation: str = ""  # the value of `gen_ai.operation.name`
    attributes: tuple[str, ...] = ()
    level: str = ""  # `messages` or `tools`: not sent at the default `content`
    openinference: str = ""  # the value of `openinference.span.kind`
    both: tuple[str, ...] = ()  # the further OpenInference names


_LLM = (OI_MODEL, OI_PROMPT_TOKENS, OI_COMPLETION_TOKENS)

ROWS: dict[str, Row] = {
    "thread": Row(name="invoke_workflow {workflow}", operation="invoke_workflow", openinference="CHAIN",
                  attributes=(OPERATION, WORKFLOW_NAME, THREAD_HASH, WORKFLOW_VERSION, ORIGIN)),
    "segment": Row(name="segment {n}", openinference="CHAIN",
                   attributes=(SEGMENT, EXIT_CODE, EXIT_REASON, SPANS_DROPPED)),
    "unit": Row(name="unit {name}", openinference="CHAIN", attributes=(UNIT, VISIT, ENTERED_FROM)),
    "attempt": Row(name="attempt {n}", openinference="CHAIN", attributes=(ATTEMPT,)),
    "session": Row(
        name="invoke_agent {kind}", operation="invoke_agent", openinference="AGENT", both=(OI_PROVIDER, *_LLM),
        attributes=(OPERATION, AGENT_NAME, PROVIDER, REQUEST_MODEL, RESPONSE_MODEL, INPUT_TOKENS, OUTPUT_TOKENS,
                    CACHE_READ_TOKENS, CACHE_WRITE_TOKENS, ALIAS, EFFORT_DECLARED, EFFORT_APPLIED, EXECUTOR,
                    CLI_VERSION, COST_ESTIMATED, COST_REPORTED, PROMPT_DIGEST, WORKFLOW_VERSION, OUTCOME,
                    BRIEF_DIGEST, CRITERIA_DIGEST)),
    "request": Row(name="chat {model}", kind="CLIENT", operation="chat", openinference="LLM", both=_LLM,
                   attributes=(OPERATION, INPUT_TOKENS, OUTPUT_TOKENS, FINISH_REASONS)),
    "tool": Row(name="execute_tool {name}", operation="execute_tool", openinference="TOOL", both=(OI_TOOL_NAME,),
                attributes=(OPERATION, TOOL_NAME, CAPABILITY, TOOL_OK)),
    "check": Row(name="check {unit}", openinference="EVALUATOR",
                 attributes=(CHECK_RESULT, CHECK_ENVIRONMENTAL, CHECK_FAILED)),
    "gate": Row(name="gate {unit}", openinference="EVALUATOR", attributes=(VERDICT, ROUTE_TARGET, MET, TOTAL)),
    "verdict": Row(name=EVALUATION_EVENT, event=True, attributes=(SCORE_VALUE, SCORE_LABEL)),
    "criterion": Row(name=EVALUATION_EVENT, event=True, attributes=(EVALUATION_NAME, SCORE_LABEL)),
    "pause": Row(name=PAUSE_EVENT, event=True, attributes=(PAUSE_KIND, DECISIONS)),
    "answer": Row(name="answer {unit}", openinference="CHAIN", attributes=(DECISION, WAIT_S)),
    "outcome": Row(name=OUTCOME_EVENT, event=True, attributes=(OUTCOME_VERDICT, MET, TOTAL)),
    "missing": Row(attributes=(MISSING,)),
    "prompt": Row(level="messages", attributes=(INPUT_MESSAGES,), both=(OI_INPUT, OI_INPUT_TYPE)),
    "reply": Row(level="messages", attributes=(OUTPUT_MESSAGES,), both=(OI_OUTPUT, OI_OUTPUT_TYPE)),
    "arguments": Row(level="tools", attributes=(TOOL_ARGUMENTS,), both=(OI_INPUT, OI_INPUT_TYPE)),
    "result": Row(level="tools", attributes=(TOOL_RESULT,), both=(OI_OUTPUT, OI_OUTPUT_TYPE)),
}
