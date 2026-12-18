"""Reading the output lines of `agy` into session events (EAG-B13, EAG-B17 to EAG-B31).

Every mapping the table of shapes (`tests/fixtures/agy/README.md`) rests on is a constant below, one for each row, so a
probe that corrects a row corrects one constant. Nothing here starts a process or reads the environment.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph.contracts import Event, Usage
from tempergraph.executors.capabilities import ANTIGRAVITY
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
TOOL_NAMES = {"read_file": "view_file", "write_file": "write_to_file", "run_command": "run_command"}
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
        denied.append(Event(kind="denied", data={"action": _text(a.get("action"), wrong), "display_name": display,
                                                 "name": display or ""}))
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
