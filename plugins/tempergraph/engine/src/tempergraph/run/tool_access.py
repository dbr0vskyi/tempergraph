"""Which tools an attempt could not reach, their refusal class and the grant that fixes each (RST-B28, RST-B29, RST-B30, TSA-B7).

A name the step did not declare is `undeclared_tool` and a declared name the session never started is
`missing_at_start`. Any other refused name is classed from the session's own call record (the first call of
that name that did not succeed): `outside_workspace` or `inside_workspace` for a path target, `command` for a
shell call with the longest declared prefix or `undeclared`, `unclassified` where the record cannot tell. An entry
holds `path_class` or `prefix`, never the path or the command line.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from tempergraph.contracts import Capabilities, StepSpec
from tempergraph.executors.capabilities import tool_names
from tempergraph.executors.summary import OUTSIDE


def capability_of(caps: Capabilities, name: str) -> str | None:
    """The engine capability an executor tool name stands for, `mcp:<server>/<tool>` included."""
    for cap, names in caps.tool_map.items():
        if "*" not in cap and name in names:
            return cap
    for tmpl in caps.tool_map.get("mcp:*", ()):
        pattern = re.escape(tmpl).replace(r"\{server\}", r"(?P<server>[^_/()]+)").replace(r"\{tool\}", r"(?P<tool>.+)")
        m = re.fullmatch(pattern, name)
        if m:
            return f"mcp:{m.group('server')}/{m.group('tool')}"
    if name in caps.tool_map.get("skill:*", ()):
        return "skill:*"
    return None


_PATH_CAPABILITIES = ("read", "edit", "write", "list")  # a call of any other capability names no path


def _prefix_of(line: str, prefixes: Sequence[str]) -> str:
    """The longest declared prefix the command line starts with at whole words, else `undeclared`."""
    words = line.split()
    best = ""
    for p in prefixes:
        pw = p.split()
        if pw and words[:len(pw)] == pw and len(p) > len(best):
            best = p
    return best or "undeclared"


def _classed(name: str, cap: str | None, calls: Sequence[dict[str, Any]] | None,
             prefixes: Sequence[str]) -> dict[str, Any]:
    """The class facts of a refused name from the first call of that name that did not succeed (HUM-B24, HUM-B25).

    The entry holds a class, `path_class` or `prefix`, and never the path or the command line itself.
    """
    call = next((c for c in calls or () if c.get("name") == name and c.get("ok") is not True), None)
    unclassified: dict[str, Any] = {"class": "unclassified",
                                    "fix": "retry with --feedback naming the permitted way, or stop"}
    if call is None:
        return unclassified
    target, capability = call.get("target"), call.get("capability")
    if capability == "shell" or cap == "shell":
        prefix = _prefix_of(target, prefixes) if isinstance(target, str) and target.strip() else "undeclared"
        fix = ("retry with --feedback to use a declared command, or stop" if prefix != "undeclared"
               else "--decision retry --allow-command <unit>=<command prefix> (or retry with --feedback)")
        return {"class": "command", "prefix": prefix, "fix": fix}
    if capability not in _PATH_CAPABILITIES or not isinstance(target, str) or not target:
        return unclassified
    if capability == "list" and any(ch in target for ch in "*?["):
        return unclassified
    if target == OUTSIDE:
        return {"class": "outside_workspace", "path_class": "outside",
                "fix": "retry with --feedback naming a path inside the workspace, or stop"}
    return {"class": "inside_workspace", "path_class": "inside",
            "fix": "retry with --feedback naming the permitted way, or stop"}


def refused(unit: str, step: StepSpec, caps: Capabilities, denied: Sequence[str],
            tools_at_start: Sequence[str], calls: Sequence[dict[str, Any]] | None = None,
            prefixes: Sequence[str] = ()) -> list[dict[str, Any]]:
    """One entry per refused or missing name: `{name, capability, class, fix}` and `path_class` or `prefix`."""
    out: list[dict[str, Any]] = []
    declared = set(step.tools)
    for name in dict.fromkeys(denied):
        cap = capability_of(caps, name)
        if cap is None or cap == "skill:*" or cap == "shell" or cap in declared:
            out.append({"name": name, "capability": cap, **_classed(name, cap, calls, prefixes)})
        else:
            out.append({"name": name, "capability": cap, "class": "undeclared_tool",
                        "fix": f"--decision retry --grant {unit}={cap}"})
    if tools_at_start:
        start = set(tools_at_start)
        for cap in step.tools:
            names = tool_names(caps, cap)
            if not names or cap.startswith("skill:") and "Skill" in start or set(names) & start:
                continue
            host = (f"configure the MCP server {cap[4:].split('/', 1)[0]!r} on this machine, then "
                    if cap.startswith("mcp:") else "")
            out.append({"name": names[0], "capability": cap, "class": "missing_at_start",
                        "fix": f"{host}--decision retry"})
    return out
