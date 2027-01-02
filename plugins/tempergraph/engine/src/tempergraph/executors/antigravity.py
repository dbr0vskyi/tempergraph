"""Reading the output lines of `agy` into session events (EAG-B13, EAG-B17 to EAG-B31).

Every mapping the table of shapes (`tests/fixtures/agy/README.md`) rests on is a constant below, one for each row, so a
probe that corrects a row corrects one constant. Nothing here starts a process or reads the environment.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from tempergraph.contracts import ErrorKind, Event, InfraCause, Usage
from tempergraph.executors.capabilities import ANTIGRAVITY, ANTIGRAVITY_TOOL_PAIRS
from tempergraph.executors.summary import capability_of
from tempergraph.security.scrub import clip, scrub

# -- the mappings -------------------------------------------------------------------------------

EVENT_INIT, EVENT_STEP, EVENT_RESULT = "init", "step_update", "result"
STEP_TOOL, STEP_TEXT = "tool", "agent_response"
STEPS_WITHOUT_EVENT = frozenset({"user_input", "finish"})  # read, and nothing is pushed
STATE_STARTED, STATE_FINISHED, STATE_FAILED = "ACTIVE", "DONE", "ERROR"
STATUS_OK, STATUS_ERROR = "SUCCESS", "ERROR"
KNOWN_STATUSES = frozenset({STATUS_OK, STATUS_ERROR})
SUBAGENT_KEY = "subagent_info"
USAGE_KEYS = {"input_tokens": "input_tokens", "output_tokens": "output_tokens", "thinking_tokens": "thinking_tokens",
              "cache_read_tokens": "cache_read_tokens"}
TOTAL_KEY = "total_tokens"
TURNS_KEY = "num_turns"
# the one tool-name table: the stream's spelling to the init list's spelling (EAG-B19); a name in neither is unchanged
TOOL_NAMES = {step: listed for listed, step in ANTIGRAVITY_TOOL_PAIRS}  # AGT-B3: the declaration holds the one mapping
CLIP = 200  # EAG-B22

# the closed list of unknown-line reasons (EAG-B30)
UNKNOWN_REASONS = ("not_json", "not_an_object", "no_type", "unknown_type", "unknown_step", "unknown_state",
                   "unknown_status", "field_wrong_type")


@dataclass(frozen=True)
class UnknownLine:
    """A line that was not fully read: the reason and the length in bytes, never the text."""

    reason: str
    length: int


@dataclass
class Reading:
    events: list[Event] = field(default_factory=list)
    unknown: list[UnknownLine] = field(default_factory=list)

    @property
    def counts(self) -> dict[str, int]:
        out = dict.fromkeys(UNKNOWN_REASONS, 0)
        for u in self.unknown:
            out[u.reason] += 1
        return out


def tool_name(name: str) -> str:
    return TOOL_NAMES.get(name, name)


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _text(v: Any, wrong: list[str]) -> str | None:
    """A string field, scrubbed; null when absent; null and a note when of another type."""
    if v is None:
        return None
    if isinstance(v, str):
        return scrub(v)
    wrong.append("type")
    return None


# -- reading ------------------------------------------------------------------------------------


def read_line(line: bytes) -> Reading:
    """One line to its events and unknown-line records; raises nothing for any bytes."""
    out = Reading()
    try:
        _read(line, out)
    except Exception:  # the last resort: a line the reading above did not foresee is recorded, not guessed
        out.events.clear()
        out.unknown[:] = [UnknownLine("field_wrong_type", len(line))]
    return out


def read_stream(lines: Iterable[bytes]) -> Reading:
    out = Reading()
    for ln in lines:
        one = read_line(ln)
        out.events.extend(one.events)
        out.unknown.extend(one.unknown)
    return out


def read_decision_log(text: str) -> list[Event]:
    """The text of the gatekeeper's decision log to one `denied` event for each `deny` line (EAG-B5).

    A line is `<name> <word>`; the name is given as EAG-B19 gives a tool name. An `allow` line, a blank line and a line
    of any other form give no event. The function takes text: it starts no process and reads no file.
    """
    events: list[Event] = []
    for line in text.split("\n"):
        name, _, word = line.rpartition(" ")
        if word == "deny" and name and " " not in name:
            events.append(Event(kind="denied", data={"action": None, "display_name": None, "name": tool_name(name)}))
    return events


def parse_line(line: bytes, workdir: Path | None = None) -> list[Event]:
    """The launcher's form: the events of one line; the unknown-line records are dropped (use `read_line`)."""
    return read_line(line).events


def _read(line: bytes, out: Reading) -> None:
    n = len(line)

    def note(reason: str) -> None:
        out.unknown.append(UnknownLine(reason, n))

    try:
        msg = json.loads(line)
    except (ValueError, RecursionError):
        return note("not_json")
    if not isinstance(msg, dict):
        return note("not_an_object")
    name = msg.get("event")
    if name is None and "status" in msg:
        return _result(msg, msg, out, n)  # the plain JSON form of one call (EAG-B23)
    if not isinstance(name, str):
        return note("no_type")
    payload = msg.get(name)
    if name == EVENT_INIT:
        if not isinstance(payload, dict):
            return note("field_wrong_type")
        return _init(msg, payload, out, n)
    if name == EVENT_STEP:
        if not isinstance(payload, dict):
            return note("field_wrong_type")
        return _step(payload, out, n)
    if name == EVENT_RESULT:
        if not isinstance(payload, dict):
            return note("field_wrong_type")
        return _result(msg, payload, out, n)
    note("unknown_type")


def _session_id(v: Any, wrong: list[str]) -> str | None:
    if v is None or v == "":
        return None
    if isinstance(v, str):
        return v
    wrong.append("type")
    return None


def _init(msg: Mapping[str, Any], init: Mapping[str, Any], out: Reading, n: int) -> None:
    wrong: list[str] = []
    tools_raw = init.get("tools")
    tools: list[str] = []
    if tools_raw is not None and not isinstance(tools_raw, list):
        wrong.append("type")
    for t in tools_raw if isinstance(tools_raw, list) else []:
        if isinstance(t, str):
            tools.append(tool_name(t))
        else:
            wrong.append("type")
    out.events.append(Event(kind="session_started", data={
        "session_id": _session_id(msg.get("conversation_id"), wrong), "model": _text(init.get("model"), wrong),
        "tools": tools, "cwd": _text(init.get("cwd"), wrong),
        "permission_mode": _text(init.get("permission_mode"), wrong)}))
    if wrong:
        out.unknown.append(UnknownLine("field_wrong_type", n))


def _step(step: Mapping[str, Any], out: Reading, n: int) -> None:
    kind = step.get("step_type")
    if not isinstance(kind, str):
        out.unknown.append(UnknownLine("field_wrong_type", n))
        return
    if kind in STEPS_WITHOUT_EVENT:
        return
    if kind == STEP_TEXT:
        delta = step.get("text_delta")
        if delta is None:
            return
        if not isinstance(delta, str):
            out.unknown.append(UnknownLine("field_wrong_type", n))
            return
        last = (delta.strip().splitlines() or [""])[-1]
        out.events.append(Event(kind="model_delta", data={"chars": len(delta)}))
        out.events.append(Event(kind="text", data={"last_line": clip(last, CLIP)}))
        return
    if kind != STEP_TOOL:
        out.unknown.append(UnknownLine("unknown_step", n))
        return
    info = step.get("tool_info")
    raw_name = step.get("tool_name")
    if raw_name is None and isinstance(info, dict):
        raw_name = info.get("name")
    index, state = step.get("step_index"), step.get("state")
    if not isinstance(raw_name, str) or not _is_int(index) or not isinstance(state, str):
        out.unknown.append(UnknownLine("field_wrong_type", n))
        return
    if state not in (STATE_STARTED, STATE_FINISHED, STATE_FAILED):
        out.unknown.append(UnknownLine("unknown_state", n))
        return
    name = tool_name(raw_name)
    call_id = f"step-{index}"
    if state == STATE_STARTED:
        out.events.append(Event(kind="tool_started", data={
            "name": name, "call_id": call_id, "capability": capability_of(ANTIGRAVITY, name),
            "subagent": SUBAGENT_KEY in step}))
        return
    data: dict[str, Any] = {"call_id": call_id, "ok": state == STATE_FINISHED}
    if state == STATE_FAILED:
        err = info.get("error") if isinstance(info, dict) else None
        kind_ = err.get("type") if isinstance(err, dict) else None
        data["error_kind"] = scrub(kind_) if isinstance(kind_, str) else None
    out.events.append(Event(kind="tool_finished", data=data))


def _usage(raw: Any, wrong: list[str]) -> tuple[Usage, int | None]:
    if raw is None:
        return Usage(), None
    if not isinstance(raw, dict):
        wrong.append("type")
        return Usage(), None

    def fig(key: str) -> int | None:
        v = raw.get(key)
        if v is None:
            return None
        if _is_int(v):
            return int(v)
        wrong.append("type")
        return None

    return Usage(input_tokens=fig(USAGE_KEYS["input_tokens"]), output_tokens=fig(USAGE_KEYS["output_tokens"]),
                 thinking_tokens=fig(USAGE_KEYS["thinking_tokens"]),
                 cache_read_tokens=fig(USAGE_KEYS["cache_read_tokens"])), fig(TOTAL_KEY)


# (display name, action word) of a soft denial to the engine's tool name (EAG-B32); one row observed (scenario 5)
SOFT_DENIAL_TOOLS: dict[tuple[str, str], str] = {("Bash", "command"): "run_command"}


def _result(msg: Mapping[str, Any], res: Mapping[str, Any], out: Reading, n: int) -> None:
    status = res.get("status")
    if not isinstance(status, str):
        out.unknown.append(UnknownLine("field_wrong_type", n))
        return
    wrong: list[str] = []
    usage, total = _usage(res.get("usage"), wrong)
    turns = res.get(TURNS_KEY)
    if turns is not None and not _is_int(turns):
        wrong.append("type")
        turns = None
    usage.turns = turns
    err = res.get("error")
    if isinstance(err, dict):
        err = err.get("message")
    denied: list[Event] = []
    actions = res.get("denied_actions")
    if actions is not None and not isinstance(actions, list):
        wrong.append("type")
    for a in actions if isinstance(actions, list) else []:
        if not isinstance(a, dict):
            wrong.append("type")
            continue
        display = _text(a.get("display_name"), wrong)
        action = _text(a.get("action"), wrong)
        name = SOFT_DENIAL_TOOLS.get((display, action), display) if display and action else display
        denied.append(Event(kind="denied", data={"action": action, "display_name": display, "name": name or ""}))
    out.events.extend(denied)
    out.events.append(Event(kind="result", data={
        "ok": status == STATUS_OK, "status": status, "text": _text(res.get("response"), wrong) or "",
        "session_id": _session_id(res.get("conversation_id", msg.get("conversation_id")), wrong),
        "error": _text(err, wrong), "finished_reason": _text(res.get("finished_reason"), wrong),
        "usage": usage, "total_tokens": total, "usage_cumulative": True}))
    if status not in KNOWN_STATUSES:
        out.unknown.append(UnknownLine("unknown_status", n))
    if wrong:
        out.unknown.append(UnknownLine("field_wrong_type", n))


# -- the outcome of a session (AGO-B1 to AGO-B19, EAG-B6, EAG-B14) -------------------------------------
#
# A pure function of what the parser read, the exit code, the first line of the error output and the reason the engine
# stopped the process. The rows of `SHAPE_ROWS` are the exit codes and error lines of the table of shapes
# (`tests/fixtures/agy/README.md`, second table); a probe that corrects a row corrects its entry here.

STOP_REASONS = frozenset({"timeout", "idle", "signal", "stop"})  # the launcher's `KillReason`
STATUS_TIMEOUT = "TIMEOUT"  # assumed (AGO-B15)
STATUSES_STOPPED = frozenset({"CANCELED", "CANCELLED", "INTERRUPTED"})  # assumed (AGO-B16)
FINISHED_ERROR = "error"
EXIT_OK, EXIT_ERROR, EXIT_USAGE = 0, 1, 2
ERROR_PREFIX = "error: "  # the tool's own prefix on its error output
LINE_LIMIT = 10_000  # characters of an error line read at all; the carried line is clipped to `CLIP`
PLACEHOLDER = re.compile(r"<[a-z-]+>")  # in a wording: any text without a line break

WORDING_INVALID_FLAG = "flags provided but not defined: -<flag>"  # AGO-B11, the error output
WORDING_UNKNOWN_CONVERSATION = 'conversation "<id>" not found'  # AGO-B8, the text of an error result
WORDING_UNKNOWN_MODEL = ('invalid model selection (--model "<model>" --effort "<level>"): model <model> is not '
                         'recognized as a known model or custom model in settings')  # AGO-B9
WORDING_SIGN_IN = "authentication required: not signed in"  # AGO-B17, assumed
WORDING_QUOTA = "Individual quota reached."  # AGO-B18: the first line of the result's text begins with it
QUOTA_STATUS = "RESOURCE_EXHAUSTED"  # AGO-B18: the `status` of the structured error line
QUOTA_CODE = 429  # AGO-B18: its `error_code`
STRUCTURED_PREFIX = "AGY_ERROR:"  # the tool's structured error line on its error output
RESET = re.compile(r"Resets in (?=\d)(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?(?![0-9A-Za-z])")  # AGU-B1
NOTICE = ('jetski: no output produced — a tool required the "<permission>" permission that headless mode cannot '
          'prompt for, so it was auto-denied. Add an allow-rule under permissions.allow in settings.json '
          '(e.g. <permission>(<target>)). Alternatively, re-run with --dangerously-skip-permissions to auto-approve '
          'all tools.')  # the notice of a soft denial: carried, never read (AGO-B5)

# the closed list of class words (AGO-B3), each with the one reason that gives it
CLASSES: dict[str, str] = {
    "success": "exit 0, status SUCCESS, no denied event and no failed tool call (AGO-B6)",
    "tool_failed": "a tool call ended in ERROR in a session that ended SUCCESS, with no denied event (AGO-B7)",
    "rule_denied": "exit 0, status SUCCESS, no denied event and a failed call of a capability outside the declared "
                   "ones (AGO-B20)",
    "soft_denial": "exit 0, status SUCCESS and a denied event: a call the tool refused for want of a permission (EAG-B6)",
    "unknown_conversation": "an error result whose text is the tool's wording for a conversation it does not hold (AGO-B8)",
    "unknown_model": "an error result whose text is the tool's wording for a model it does not know (AGO-B9)",
    "unlisted_error": "an error result whose text is none of the listed wordings (AGO-B10)",
    "sign_in_expired": "an error result with the assumed sign-in wording (AGO-B17)",
    "allowance_spent": "an error result whose text begins with the observed quota wording and a structured error line "
                       "of the status RESOURCE_EXHAUSTED or the code 429 (AGO-B18)",
    "invalid_invocation": "exit 2, no line and the tool's usage wording: the engine called it wrongly (AGO-B11)",
    "not_stream_output": "exit 0 and every line not JSON: an output format the tool does not know (AGO-B12)",
    "no_result": "an `init` line and no `result` line, the engine having stopped nothing (EAG-B14)",
    "no_output": "no line at all (EAG-B14)",
    "engine_stop": "the engine stopped the process and no `result` line came (AGO-B13)",
    "tool_stop": "the tool's own status CANCELED, CANCELLED or INTERRUPTED, assumed (AGO-B16)",
    "tool_timeout": "the tool's own status TIMEOUT, assumed (AGO-B15)",
    "unrecognised": "a combination of lines, exit code and status that no other word names (AGO-B14)",
    "workspace_changed": "the workspace of a read-only step differed between the start and the end of the session "
                         "(AGO-B22)",
}
ASSUMED_CLASSES = frozenset({"tool_timeout", "tool_stop", "sign_in_expired"})  # AGO-B19


@dataclass(frozen=True)
class ShapeRow:
    """One row of the table of exit codes and error lines (`exit_code` and `wording` are none for `-`)."""

    key: str
    exit_code: int | None
    wording: str | None
    result_status: str | None
    class_word: str
    observed: bool


SHAPE_ROWS: tuple[ShapeRow, ...] = (
    ShapeRow("exit_success", 0, None, "SUCCESS", "success", True),
    ShapeRow("exit_soft_denial", 0, NOTICE, "SUCCESS", "soft_denial", True),
    ShapeRow("exit_soft_denial_tool_done", 0, NOTICE, "SUCCESS", "soft_denial", False),
    ShapeRow("exit_tool_error", 0, None, "SUCCESS", "tool_failed", True),
    ShapeRow("exit_rule_denied", 0, None, "SUCCESS", "rule_denied", True),
    ShapeRow("exit_unknown_conversation", 1, ERROR_PREFIX + WORDING_UNKNOWN_CONVERSATION, "ERROR",
             "unknown_conversation", True),
    ShapeRow("exit_unknown_model", 1, ERROR_PREFIX + WORDING_UNKNOWN_MODEL, "ERROR", "unknown_model", True),
    ShapeRow("exit_unlisted_error", 1, ERROR_PREFIX + "<message>", "ERROR", "unlisted_error", False),
    ShapeRow("exit_invalid_flag", 2, WORDING_INVALID_FLAG, None, "invalid_invocation", True),
    ShapeRow("exit_plain_text", 0, None, None, "not_stream_output", True),
    ShapeRow("exit_no_result", 0, None, None, "no_result", True),
    ShapeRow("exit_no_output", 1, None, None, "no_output", False),
    ShapeRow("exit_timeout", 124, None, STATUS_TIMEOUT, "tool_timeout", False),
    ShapeRow("exit_killed", 137, None, None, "engine_stop", False),
    ShapeRow("exit_interrupted", 130, None, "INTERRUPTED", "tool_stop", False),
    ShapeRow("exit_sign_in", 1, WORDING_SIGN_IN, "ERROR", "sign_in_expired", False),
    ShapeRow("exit_quota", None, ERROR_PREFIX + WORDING_QUOTA + " Please upgrade your subscription to increase your "
             "limits. Resets in <duration>.", "ERROR", "allowance_spent", True),
    ShapeRow("exit_unrecognised", None, None, None, "unrecognised", False),
    ShapeRow("exit_workspace_changed", 0, None, "SUCCESS", "workspace_changed", False),
)


def _wording(text: str) -> re.Pattern[str]:
    return re.compile("[^\n]*".join(re.escape(part) for part in PLACEHOLDER.split(text)))


_INVALID_FLAG = _wording(WORDING_INVALID_FLAG)
_UNKNOWN_CONVERSATION = _wording(WORDING_UNKNOWN_CONVERSATION)
_UNKNOWN_MODEL = _wording(WORDING_UNKNOWN_MODEL)


@dataclass(frozen=True)
class Outcome:
    """What one `agy` session was (AGO-B1, AGO-B2): the marks a session result takes, and one class word."""

    ok: bool
    infra_cause: InfraCause | None
    error_kind: ErrorKind | None
    partial: bool
    timed_out: bool
    usage_limit: bool
    usage_limit_resets_at: float | None
    denied: tuple[str, ...]
    failed_calls: tuple[tuple[str, str | None], ...]  # the tool name and the error type of each failed call
    exit_code: int | None
    status: str | None
    error_line: str | None  # scrubbed and clipped
    class_word: str
    assumed: bool  # the shape was never observed (AGO-B19)


def _make(class_word: str, code: int | None, status: str | None, line: str | None, *, ok: bool = False,
          infra: InfraCause | None = None, kind: ErrorKind | None = None, partial: bool = False,
          timed_out: bool = False, usage_limit: bool = False, denied: tuple[str, ...] = (),
          failed: tuple[tuple[str, str | None], ...] = (), resets_at: float | None = None) -> Outcome:
    return Outcome(ok=ok, infra_cause=infra, error_kind=kind, partial=partial, timed_out=timed_out,
                   usage_limit=usage_limit and not ok, usage_limit_resets_at=resets_at, denied=denied,
                   failed_calls=failed, exit_code=code, status=status, error_line=line, class_word=class_word,
                   assumed=class_word in ASSUMED_CLASSES)


def _line_text(value: Any) -> str | None:
    """The error line as text (bytes decoded with replacement), read up to `LINE_LIMIT`; none when empty."""
    if isinstance(value, (bytes, bytearray)):
        value = bytes(value[:LINE_LIMIT * 4]).decode("utf-8", "replace")
    if not isinstance(value, str):
        return None
    value = value[:LINE_LIMIT]
    return value if value.strip() else None


def _first_line(text: Any) -> str:
    return text.split("\n", 1)[0].rstrip("\r") if isinstance(text, str) else ""


def _quota_structured(value: Any) -> bool:
    """Whether the structured error line (`AGY_ERROR: <json>`) has the quota status or code; never raises (AGO-B4)."""
    try:
        text = _line_text(value)
        if text is None or not text.startswith(STRUCTURED_PREFIX):
            return False
        body = json.loads(text[len(STRUCTURED_PREFIX):])
        if not isinstance(body, dict):
            return False
        code = body.get("error_code")
        return body.get("status") == QUOTA_STATUS or (
            isinstance(code, int) and not isinstance(code, bool) and code == QUOTA_CODE)
    except Exception:
        return False


def _reset_seconds(first: str) -> int | None:
    """The duration after `Resets in` of the first line, in seconds, or none (AGU-B1)."""
    found = RESET.search(first)
    if found is None or not any(found.groups()):
        return None
    hours, minutes, seconds = (int(part) if part else 0 for part in found.groups())
    return hours * 3600 + minutes * 60 + seconds


def _without_prefix(text: str) -> str:
    """The line without an opening `error: ` of any letter case (AGO-B23)."""
    return text[len(ERROR_PREFIX):] if text[:len(ERROR_PREFIX)].lower() == ERROR_PREFIX else text


def classify_outcome(reading: Reading, exit_code: Any, first_error_line: Any,
                     stop_reason: str | None = None, capabilities: Iterable[str] | None = None, *,
                     structured_error_line: Any = None, ended_at: float | None = None) -> Outcome:
    """The outcome of a session; the error line decides no mark (AGO-B5) and nothing here raises (AGO-B4).

    `stop_reason` is the launcher's `KillReason` when the engine stopped the process (AGO-B13). `capabilities` is the
    declared set when known (none: not given, even an empty set is given); only then can a failed call be `rule_denied`
    (AGO-B20). `structured_error_line` is the tool's `AGY_ERROR:` line of the error output, which with the result's
    text names a spent usage allowance (AGO-B18); `ended_at` is the instant the process ended, from which its reset is
    counted (AGU-B1; none: a null reset instant). The function reads no clock.
    """
    code = exit_code if isinstance(exit_code, int) and not isinstance(exit_code, bool) else None
    text = _line_text(first_error_line)
    line = clip(text, CLIP) if text is not None else None
    try:
        return _classify(reading, code, text, line, stop_reason if stop_reason in STOP_REASONS else None,
                         None if capabilities is None else frozenset(capabilities),
                         _quota_structured(structured_error_line),
                         ended_at if isinstance(ended_at, (int, float)) and not isinstance(ended_at, bool) else None)
    except Exception:  # the last resort: an input the reading above did not foresee is named, not guessed
        return _make("unrecognised", code, None, line, kind="unknown")


def workspace_changed(outcome: Outcome) -> Outcome:
    """AGO-B22: the outcome of a read-only session whose workspace differed: not ok, `error_kind` `unknown`, no infra
    cause, the class `workspace_changed`; `partial`, `timed_out`, `usage_limit` and the denied names stay."""
    return replace(outcome, ok=False, infra_cause=None, error_kind="unknown", class_word="workspace_changed",
                   assumed=False)


def _undeclared(failed: Iterable[tuple[str, str | None]], declared: frozenset[str]) -> tuple[str, ...]:
    """The tool names of failed calls whose capability a table maps and the declared set lacks (AGO-B20)."""
    out: list[str] = []
    declared = frozenset(c.partition(":")[0] for c in declared)  # `mcp:<server>/<tool>` counts as the family `mcp`
    for name, _ in failed:
        cap = capability_of(ANTIGRAVITY, name)
        if cap is not None and cap.partition(":")[0] not in declared and name not in out:
            out.append(name)
    return tuple(out)


def _classify(reading: Reading, code: int | None, text: str | None, line: str | None, stop: str | None,
              declared: frozenset[str] | None = None, quota_line: bool = False,
              ended_at: float | None = None) -> Outcome:
    events, unknown = reading.events, reading.unknown
    results = [e for e in events if e.kind == "result"]
    denied = tuple(str(e.data.get("name", "")) for e in events if e.kind == "denied")
    names: dict[str, str] = {}
    failed: list[tuple[str, str | None]] = []
    for e in events:
        if e.kind == "tool_started":
            names[str(e.data.get("call_id", ""))] = str(e.data.get("name", ""))
        elif e.kind == "tool_finished" and e.data.get("ok") is False:
            kind = e.data.get("error_kind")
            failed.append((names.get(str(e.data.get("call_id", "")), ""), kind if isinstance(kind, str) else None))
    res = results[-1].data if results else {}
    status = res.get("status") if isinstance(res.get("status"), str) else None
    carry: dict[str, Any] = {"denied": denied, "failed": tuple(failed)}

    def unrecognised() -> Outcome:  # AGO-B14
        return _make("unrecognised", code, status, line, kind="unknown", **carry)

    if len(results) > 1:
        return unrecognised()
    if not results:
        if stop is not None:  # AGO-B13: the stop itself is carried by `timed_out` and `partial`
            return _make("engine_stop", code, None, line, partial=True, timed_out=stop == "timeout", **carry)
        if not events and not unknown:
            if code == EXIT_USAGE and text is not None and _INVALID_FLAG.fullmatch(_without_prefix(_first_line(text))):
                return _make("invalid_invocation", code, None, line, kind="unknown", **carry)  # AGO-B11
            if code == EXIT_USAGE:
                return unrecognised()
            return _make("no_output", code, None, line, infra=InfraCause.NO_OUTPUT, **carry)
        if code == EXIT_OK and not events and all(u.reason == "not_json" for u in unknown):
            return _make("not_stream_output", code, None, line, kind="unknown", **carry)  # AGO-B12
        if any(e.kind == "session_started" for e in events):
            return _make("no_result", code, None, line, infra=InfraCause.NO_RESULT, **carry)
        return unrecognised()
    if status == STATUS_TIMEOUT:  # AGO-B15
        return _make("tool_timeout", code, status, line, timed_out=True, **carry)
    if status in STATUSES_STOPPED:  # AGO-B16
        return _make("tool_stop", code, status, line, partial=True, kind="unknown", **carry)
    if status == STATUS_ERROR:
        first = _first_line(res.get("error"))
        if quota_line and res.get("finished_reason") == FINISHED_ERROR and first.startswith(WORDING_QUOTA):
            seconds = _reset_seconds(first)  # AGO-B18, whatever the exit code; AGU-B1
            resets = None if seconds is None or ended_at is None else ended_at + seconds
            return _make("allowance_spent", code, status, line, kind="model", usage_limit=True, resets_at=resets,
                         **carry)
        if code != EXIT_ERROR or res.get("finished_reason") != FINISHED_ERROR:
            return unrecognised()
        if first == WORDING_SIGN_IN:  # AGO-B17: the one kind the error text changes
            return _make("sign_in_expired", code, status, line, kind="auth", **carry)
        word = ("unknown_conversation" if _UNKNOWN_CONVERSATION.fullmatch(first)
                else "unknown_model" if _UNKNOWN_MODEL.fullmatch(first) else "unlisted_error")
        return _make(word, code, status, line, kind="model", **carry)  # AGO-B8, AGO-B9, AGO-B10, EAG-B14
    if status == STATUS_OK and code == EXIT_OK:
        if denied:  # EAG-B6
            return _make("soft_denial", code, status, line, kind="denied", **carry)
        undeclared = _undeclared(failed, declared) if declared is not None and failed else ()
        if undeclared:  # AGO-B20
            return _make("rule_denied", code, status, line, ok=True, denied=undeclared, failed=tuple(failed))
        if failed:  # AGO-B7
            return _make("tool_failed", code, status, line, ok=True, **carry)
        return _make("success", code, status, line, ok=True, **carry)  # AGO-B6
    return unrecognised()
