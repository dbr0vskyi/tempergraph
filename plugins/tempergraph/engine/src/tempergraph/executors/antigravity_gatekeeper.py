"""The Antigravity gatekeeper: the PreToolUse hook of an isolated `agy` session (AGK-B1 to AGK-B10).

A standalone process that `agy` starts before a tool call and gives the call, a JSON object, on its standard input.
It denies a call whose name the session's allow-list does not hold, a never-granted tool, a call it cannot read and
any failure of its own; it answers nothing for any other call; and it appends one line, the tool's name and the
decision word, to a decision log that holds no other content of the call. Every answer is exit code 0, with the one
JSON deny object on standard output or nothing at all; the module writes nothing to standard error.

Run as `python -m tempergraph.executors.antigravity_gatekeeper --allow-list <file> --log <file>`. The file after
`--allow-list` is a UTF-8 JSON array of tool names in list names; the file after `--log` is appended to.

The module loads only the standard library at its top. The engine's tables of tool pairs and never-granted tools are
imported inside the guarded decision, so that a failure to load them is a deny like any other failure.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
from collections.abc import Sequence
from typing import Any

REASON = "The Antigravity gatekeeper denied this tool call."
NO_NAME = "-"
MAX_NAME = 128  # characters; a tool's name is far shorter, and the name is the only call text the log holds


def _argument(argv: Sequence[str], flag: str) -> str | None:
    """The value that follows the first `flag` in `argv`, or None when the flag or its value is missing."""
    for index, item in enumerate(argv):
        if item == flag:
            return argv[index + 1] if index + 1 < len(argv) else None
    return None


def _call_name(raw: bytes) -> str | None:
    """The name a hook call carries, or None when the call cannot be read (AGK-B4)."""
    try:
        call = json.loads(raw.decode("utf-8"))
    except ValueError:  # not UTF-8 and not JSON (a UnicodeDecodeError is a ValueError)
        return None
    if not isinstance(call, dict):
        return None
    tool_call = call.get("toolCall")
    if not isinstance(tool_call, dict):
        return None
    name = tool_call.get("name")
    if not isinstance(name, str) or not name or name == NO_NAME or len(name) > MAX_NAME:
        return None
    if any(char.isspace() or not char.isprintable() for char in name):
        return None
    return name


def _allow_list(path: str | None) -> list[str]:
    """The entries of the allow-list file; any failure to read it raises (AGK-B5)."""
    if path is None:
        raise ValueError("no allow-list given")
    with open(path, "rb") as handle:
        entries = json.loads(handle.read().decode("utf-8"))
    if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):
        raise ValueError("the allow-list is not an array of strings")
    return entries


def _permits(name: str, entries: list[str]) -> bool:
    """Whether the allow-list lets a call by `name` through: never a never-granted name (AGK-B3), otherwise a name
    that is an entry, or the step name paired with an entry (AGK-B1). An entry matches by equality only."""
    tables = importlib.import_module("tempergraph.executors.capabilities")
    for key in tables.ANTIGRAVITY_NEVER_GRANTED:
        if name == key or (key.endswith("*") and name.startswith(key[:-1])):
            return False
    if name in entries:
        return True
    for list_name, step_name in tables.ANTIGRAVITY_TOOL_PAIRS:
        if step_name == name and list_name in entries:
            return True
    return False


def _append(path: str | None, line: bytes) -> None:
    """Append one whole line with one write on a descriptor opened for appending; any failure raises (AGK-B8)."""
    if path is None:
        raise ValueError("no log given")
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        if os.write(fd, line) != len(line):
            raise OSError("the log line was not written whole")
    finally:
        os.close(fd)


def main(argv: Sequence[str] | None = None, stdin: Any = None, stdout: Any = None) -> int:
    """Decide the hook call on standard input; always returns 0, the answer being the deny object or nothing."""
    args = list(sys.argv[1:] if argv is None else argv)
    name = NO_NAME
    allowed = False
    logged = False
    try:
        raw = (sys.stdin if stdin is None else stdin).buffer.read()
        found = _call_name(raw)
        if found is not None:
            name = found
        entries = _allow_list(_argument(args, "--allow-list"))
        allowed = found is not None and _permits(found, entries)
        _append(_argument(args, "--log"), f"{name} {'allow' if allowed else 'deny'}\n".encode())
        logged = True
    except BaseException as error:
        if isinstance(error, KeyboardInterrupt):
            raise
        allowed = False
        if not logged:
            _record_deny(args, name)
    if not allowed:
        _answer_deny(sys.stdout if stdout is None else stdout)
    return 0


def _record_deny(args: Sequence[str], name: str) -> None:
    """After a failure, the deny is logged when the log can be written; a failure to log it changes nothing."""
    try:
        _append(_argument(args, "--log"), f"{name} deny\n".encode())
    except BaseException as error:
        if isinstance(error, KeyboardInterrupt):
            raise


def _answer_deny(out: Any) -> None:
    try:
        out.write(json.dumps({"decision": "deny", "reason": REASON}))
        out.flush()
    except BaseException as error:
        if isinstance(error, KeyboardInterrupt):
            raise


if __name__ == "__main__":
    sys.exit(main())
