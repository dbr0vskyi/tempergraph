"""The traceability matrix's collection (spec `traceability-matrix.spec.md`, RCM-B10, RCM-B11): the tests that the
repository's declared collection commands list, read through the check context."""

from __future__ import annotations

import json
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

COMMANDS_FILE = "tempergraph.commands.json"
_LINE = re.compile(r"^(?P<path>[^\s:][^\s]*?)::(?P<rest>\S.*)$")
_CD = re.compile(r"^cd\s+([A-Za-z0-9_./-]+)\s*&&\s*")


class Collected(NamedTuple):
    """One collected test: its file relative to the repository and its name."""
    file: str
    name: str


@dataclass
class Collection:
    """What the collection commands listed. `reason` is empty when the collection can be read (TRM-B7); `seconds` is
    the time the commands ran, a collection that could not be read included (TRM-B13)."""
    tests: list[Collected] = field(default_factory=list)
    seconds: float = 0.0
    reason: str = ""


def declared(workdir: Path) -> list[str]:
    """The `collect_commands` of the repository's commands file; a missing or invalid file declares none."""
    try:
        doc = json.loads((workdir / COMMANDS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    got = doc.get("collect_commands") if isinstance(doc, dict) else None
    if not isinstance(got, list):
        return []
    return list(dict.fromkeys(" ".join(c.split()) for c in got if isinstance(c, str) and c.strip()))


def parse_lines(text: str, workdir: Path, folder: str = "") -> list[Collected]:
    """RCM-B11: each line `path::name` is a test; the file is relative to `folder`, the name has no bracketed tail and
    no part before a further `::`. An absolute path or a path that is no file of the repository is no test."""
    root = workdir.resolve()
    found: list[Collected] = []
    for raw in text.splitlines():
        m = _LINE.match(raw.strip())
        if m is None:
            continue
        path = m.group("path")
        if path.startswith("/") or ".." in path.split("/"):
            continue
        rel = posixpath.normpath(posixpath.join(folder, path)) if folder else posixpath.normpath(path)
        target = (workdir / rel).resolve()
        if not target.is_file() or not target.is_relative_to(root):
            continue
        name = m.group("rest").split("[", 1)[0].rsplit("::", 1)[-1].strip()
        if name:
            found.append(Collected(rel, name))
    return found


def _output(run: Any) -> str:
    try:
        return Path(run.output_path).read_text(encoding="utf-8", errors="replace") if run.output_path else run.tail
    except OSError:
        return str(run.tail or "")


def read_collection(ctx: Any, quick: bool = False) -> Collection:
    """Run each declared collection command through the check context under the check's own limit and read the
    tests its lines list. Runs nothing on the quick lane (TRM-B8)."""
    if quick:
        return Collection(reason="the run is on the quick lane")
    commands = declared(ctx.workdir)
    if not commands:
        return Collection(reason="no collection command is declared")
    out = Collection()
    seen: set[Collected] = set()
    for text in commands:
        run = ctx.run(text)
        out.seconds += float(run.duration_s or 0)
        why = _failure(text, run)
        if why:
            out.tests, out.reason = [], why
            return out
        m = _CD.match(text)
        for test in parse_lines(_output(run), ctx.workdir, m.group(1) if m else ""):
            if test not in seen:
                seen.add(test)
                out.tests.append(test)
    if not out.tests:
        out.reason = "the collection commands printed no line of the form path::name"
    return out


def _failure(text: str, run: Any) -> str:
    if run.left_to_gate:
        return f"the collection command `{text}` is left to the gate"
    if run.not_started:
        refused = run.extra.get("refused")
        return f"the collection command `{text}` was refused ({refused})" if refused \
            else f"the collection command `{text}` did not start"
    if run.timed_out:
        return f"the collection command `{text}` timed out"
    if run.exit_code != 0:
        return f"the collection command `{text}` exited with code {run.exit_code}"
    return ""
